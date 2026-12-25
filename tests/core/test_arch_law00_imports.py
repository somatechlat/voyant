"""
VOY-ARCH-LAW-00 (NO-FALLBACK law — docs/architecture/2026-12-16-SYSTEM-ARCHITECTURE.md
§7) on the dependency-import surface, lane P0-B.

Contract under test:
- every REQUIRED dependency (requirements.txt) is imported UNCONDITIONALLY —
  a broken install must fail at import/boot, never degrade behind
  ``except ImportError`` (dead defensiveness);
- real second paths are deleted (pickle-after-joblib · _NoOpTracer · the
  onnxruntime ``ort = None`` probe);
- the secrets chain is backend-aware fail-closed: under ``secrets_backend='vault'``
  a SECRET_KEY missing from Vault is a BOOT FAILURE with a named error — env
  values never stand in silently;
- prophet AND the R bridge (pyRserve) stay DESIGNED-FORWARD (no screen spec
  claims them live; pyRserve is additionally numpy-1.x-only and can NEVER ship
  alongside the numpy>=2.0,<3.0 ABI anchor): their availability probes gate
  only honest unavailable states.
"""

from __future__ import annotations

import ast
import importlib
import importlib.util
import re
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]

# (repo-relative file, dependency root that must be imported at MODULE level).
# None = no third-party dependency import is required in the module itself
# (settings registers the channels app; forecast_primitives and r_bridge hold
# honest designed-forward probes at USE time).
UNCONDITIONAL_IMPORT_SITES = [
    ("voyant_project/settings.py", None),
    ("apps/core/config.py", "hvac"),
    ("apps/core/lib/secrets.py", "hvac"),
    ("apps/core/lib/secrets.py", "cryptography"),
    ("apps/core/lib/events.py", "confluent_kafka"),
    ("apps/core/lib/trino.py", "trino"),
    ("apps/core/lib/r_bridge.py", None),
    ("apps/mcp/tools_scraper_ops_export.py", "openpyxl"),
    ("apps/ml_platform/serving.py", "joblib"),
    ("apps/ml_platform/serving.py", "onnxruntime"),
    ("apps/ml_platform/serving.py", "minio"),
    ("apps/workflows/api.py", "minio"),
    ("apps/core/lib/skywalking.py", "opentelemetry"),
    ("apps/analysis/lib/anomaly_detection.py", "sklearn"),
    ("apps/analysis/lib/ml_primitives.py", "sklearn"),
    ("apps/analysis/lib/nlp_primitives.py", "nltk"),
    ("apps/analysis/lib/forecast_primitives.py", None),
]

_IMPORT_ERROR_NAMES = {"ImportError", "ModuleNotFoundError"}


def _parse(rel_path: str) -> ast.Module:
    return ast.parse((REPO_ROOT / rel_path).read_text(encoding="utf-8"))


def _import_error_handlers(tree: ast.Module) -> list[int]:
    lines = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Try):
            for handler in node.handlers:
                names: list[str] = []
                if isinstance(handler.type, ast.Name):
                    names = [handler.type.id]
                elif isinstance(handler.type, ast.Tuple):
                    names = [e.id for e in handler.type.elts if isinstance(e, ast.Name)]
                if _IMPORT_ERROR_NAMES & set(names):
                    lines.append(handler.lineno)
    return lines


def _module_level_import_roots(tree: ast.Module) -> set[str]:
    """Import roots bound by MODULE-LEVEL statements (fail at import/boot)."""
    roots: set[str] = set()
    for node in tree.body:
        if isinstance(node, ast.Import):
            roots.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            roots.add(node.module.split(".")[0])
    return roots


@pytest.mark.parametrize(
    "rel_path,dep", UNCONDITIONAL_IMPORT_SITES, ids=[p for p, _ in UNCONDITIONAL_IMPORT_SITES]
)
def test_no_import_error_guard_and_dep_is_module_level(rel_path, dep):
    """The unconditional import path is the ONLY path: no except ImportError."""
    tree = _parse(rel_path)
    assert _import_error_handlers(tree) == [], (
        f"{rel_path} guards a REQUIRED dependency behind except ImportError — "
        "a broken install must fail at import/boot (VOY-ARCH-LAW-00 §7)"
    )
    if dep is not None:
        assert dep in _module_level_import_roots(tree), (
            f"{rel_path} must import {dep} at module level so a broken install "
            "fails at import/boot (VOY-ARCH-LAW-00 §7)"
        )


@pytest.mark.parametrize(
    "rel_path,dep", UNCONDITIONAL_IMPORT_SITES, ids=[p for p, _ in UNCONDITIONAL_IMPORT_SITES]
)
def test_module_imports_cleanly_with_deps_installed(rel_path, dep):
    """Import smoke: the unconditional imports resolve in a healthy install."""
    module_name = rel_path.removesuffix(".py").replace("/", ".")
    assert importlib.import_module(module_name) is not None


def test_channels_registered_unconditionally():
    """channels is REQUIRED — registration never probes/optionalizes it."""
    from voyant_project.settings import INSTALLED_APPS

    assert "channels" in INSTALLED_APPS


def test_degradation_flags_and_noop_tracer_are_deleted():
    assert not hasattr(
        importlib.import_module("apps.analysis.lib.anomaly_detection"), "SKLEARN_AVAILABLE"
    )
    assert not hasattr(
        importlib.import_module("apps.analysis.lib.ml_primitives"), "SKLEARN_AVAILABLE"
    )
    assert not hasattr(
        importlib.import_module("apps.analysis.lib.nlp_primitives"), "NLTK_AVAILABLE"
    )
    sw = importlib.import_module("apps.core.lib.skywalking")
    assert not hasattr(sw, "_NoOpTracer")
    assert not hasattr(sw, "_NoOpSpan")


# ---------------------------------------------------------------------------
# Secrets chain — backend-aware fail-closed (apps/core/config.py)
# ---------------------------------------------------------------------------


class _FakeKvV2:
    """Vault KV v2 read surface. Absent key -> real hvac InvalidPath."""

    def __init__(self, values: dict):
        self._values = values
        self.reads: list[str] = []

    def read_secret_version(self, path, mount_point):
        self.reads.append(path)
        if path not in self._values:
            from hvac.exceptions import InvalidPath

            raise InvalidPath()
        value = self._values[path]
        if isinstance(value, Exception):
            raise value
        return {"data": {"data": {"value": value}}}


class _FakeVaultClient:
    def __init__(self, values: dict, authenticated: bool = True):
        self.secrets = SimpleNamespace(kv=SimpleNamespace(v2=_FakeKvV2(values)))
        self._authenticated = authenticated

    def is_authenticated(self):
        return self._authenticated


def _vault_settings(monkeypatch, backend: str = "vault"):
    from apps.core import config

    monkeypatch.setattr(config.Settings, "SECRET_KEYS", {"alpha", "beta"})
    return config.Settings.model_construct(
        secrets_backend=backend,
        secrets_vault_url="http://vault.test:8200",
        secrets_vault_token="test-token",
        secrets_vault_mount_point="kv",
    )


def _install_fake_vault(monkeypatch, values: dict, authenticated: bool = True):
    from apps.core import config

    client = _FakeVaultClient(values, authenticated=authenticated)
    monkeypatch.setattr(config.hvac, "Client", lambda **_kwargs: client)
    return client


def test_vault_backend_missing_key_fails_boot_with_named_error(monkeypatch):
    from apps.core.config import _resolve_vault_secrets

    settings = _vault_settings(monkeypatch)
    _install_fake_vault(monkeypatch, {"alpha": "a-value"})  # beta missing

    with pytest.raises(ValueError) as exc_info:
        _resolve_vault_secrets(settings)
    message = str(exc_info.value)
    assert "SECURITY VIOLATION" in message
    assert "beta" in message
    assert "alpha" not in message  # only the missing key is named


def test_vault_backend_empty_value_key_fails_boot_with_named_error(monkeypatch):
    """A Vault entry with no value is a masked absence — env must not stand in."""
    from apps.core.config import _resolve_vault_secrets

    settings = _vault_settings(monkeypatch)
    _install_fake_vault(monkeypatch, {"alpha": "a-value", "beta": ""})

    with pytest.raises(ValueError) as exc_info:
        _resolve_vault_secrets(settings)
    assert "beta" in str(exc_info.value)


def test_vault_backend_all_keys_present_returns_overrides(monkeypatch):
    """Load-order contract: Vault values win when present."""
    from apps.core.config import _resolve_vault_secrets

    settings = _vault_settings(monkeypatch)
    _install_fake_vault(monkeypatch, {"alpha": "a-value", "beta": "b-value"})

    assert _resolve_vault_secrets(settings) == {"alpha": "a-value", "beta": "b-value"}


def test_non_vault_backend_never_consults_vault(monkeypatch):
    """k8s/local/env: Vault is not the source for SECRET_KEYS (documented site)."""
    from apps.core.config import _resolve_vault_secrets

    settings = _vault_settings(monkeypatch, backend="k8s")

    def _bomb(**_kwargs):
        raise AssertionError("Vault must not be consulted outside the vault backend")

    monkeypatch.setattr("apps.core.config.hvac.Client", _bomb)
    assert _resolve_vault_secrets(settings) == {}


def test_real_vault_error_fails_boot_naming_the_key(monkeypatch):
    """Per-key Vault errors are BOOT FAILURES under the vault backend — the
    declared single source of truth is unreadable, so no env value stands in
    (VOY-ARCH-LAW-00 §7.2). Supersedes the pre-law "warning + env stands in"
    contract (lead ruling 2026-12-17): a warning is not failure."""
    from apps.core.config import _resolve_vault_secrets

    settings = _vault_settings(monkeypatch)
    _install_fake_vault(monkeypatch, {"alpha": RuntimeError("network down"), "beta": "b-value"})

    with pytest.raises(ValueError, match="SECRET_KEY 'alpha'") as excinfo:
        _resolve_vault_secrets(settings)
    assert isinstance(excinfo.value.__cause__, RuntimeError)


def test_vault_auth_failure_fails_boot_never_downgrading_to_env(monkeypatch):
    """Vault authentication failure is a BOOT FAILURE under the vault backend —
    never a quiet ``return {}`` downgrade to env values (VOY-ARCH-LAW-00 §7.2)."""
    from apps.core.config import _resolve_vault_secrets

    settings = _vault_settings(monkeypatch)
    _install_fake_vault(monkeypatch, {"alpha": "a", "beta": "b"}, authenticated=False)

    with pytest.raises(ValueError, match="authentication failed"):
        _resolve_vault_secrets(settings)


async def test_file_secrets_encryption_is_mandatory_when_key_configured(tmp_path):
    """'secrets will not be encrypted' is FORBIDDEN — ciphertext or nothing."""
    from apps.core.lib.secrets import FileSecretsBackend

    secret_file = tmp_path / "secrets.json"
    backend = FileSecretsBackend(path=str(secret_file), encrypt_key="unit-test-encryption-key")
    assert backend._fernet is not None

    assert await backend.set("api_key", "super-secret-value") is True
    assert "super-secret-value" not in secret_file.read_text()
    assert await backend.get("api_key") == "super-secret-value"


# ---------------------------------------------------------------------------
# Model serving — one loader per format (apps/ml_platform/serving.py)
# ---------------------------------------------------------------------------


def test_joblib_artifacts_load_only_through_joblib(monkeypatch):
    import io

    import joblib as real_joblib

    from apps.ml_platform import serving

    def _forbidden(*_args, **_kwargs):
        raise AssertionError("FORBIDDEN: pickle.loads ran for a joblib artifact")

    monkeypatch.setattr(serving.pickle, "loads", _forbidden)

    buf = io.BytesIO()
    real_joblib.dump({"weights": [1.0, 2.0]}, buf)
    assert serving._deserialize_model(buf.getvalue(), "joblib") == {"weights": [1.0, 2.0]}


def test_joblib_load_failure_raises_and_never_reinterprets_via_pickle(monkeypatch):
    from apps.ml_platform import serving

    class _Boom(Exception):
        pass

    pickle_calls: list[int] = []

    def _boom(*_args, **_kwargs):
        raise _Boom("joblib load failed")

    def _forbidden(*_args, **_kwargs):
        pickle_calls.append(1)
        raise AssertionError("FORBIDDEN: pickle fallback reinterpreted a joblib artifact")

    monkeypatch.setattr(serving.joblib, "load", _boom)
    monkeypatch.setattr(serving.pickle, "loads", _forbidden)

    with pytest.raises(_Boom):
        serving._deserialize_model(b"whatever", "joblib")
    assert pickle_calls == []


def test_onnx_artifacts_fail_through_the_real_onnxruntime():
    from apps.ml_platform import serving

    with pytest.raises(Exception) as exc_info:
        serving._deserialize_model(b"not-an-onnx-model", "onnx")
    assert "onnxruntime" in type(exc_info.value).__module__


def test_onnx_prediction_uses_onnx_engine_only():
    """No probe, no fall-through: an onnx model never reaches the sklearn path."""
    from apps.ml_platform import serving

    class _Session:
        def get_inputs(self):
            return [SimpleNamespace(name="x")]

        def run(self, _outputs, feeds):
            assert feeds == {"x": [1.0, 2.0]}
            return [[0.5, 0.5]]

        def predict(self, *_args, **_kwargs):
            raise AssertionError("FORBIDDEN: sklearn path ran for an onnx model")

    assert serving._run_prediction(_Session(), [1.0, 2.0], "onnx") == [0.5, 0.5]


# ---------------------------------------------------------------------------
# Remaining required-dep sites
# ---------------------------------------------------------------------------


def test_r_bridge_binds_no_pyrserve_at_module_level_and_probes_at_use():
    """pyRserve is designed-forward: NO bare top-level import in the touched
    set, the dead _ensure_dependency probe stays deleted, and the honest
    capability probe gates every use (named VYNT-6010)."""
    from apps.core.lib import r_bridge

    assert not hasattr(r_bridge.REngine, "_ensure_dependency")
    assert hasattr(r_bridge, "_require_pyrserve")
    for rel_path, _dep in UNCONDITIONAL_IMPORT_SITES:
        assert "pyRserve" not in _module_level_import_roots(_parse(rel_path)), (
            f"{rel_path} must not import pyRserve at module level — it is a "
            "designed-forward capability probed at USE time (VOY-ARCH-LAW-00 §7)"
        )


# ---------------------------------------------------------------------------
# R bridge — DESIGNED-FORWARD honest state (VYNT-6010).
#
# Adjudication evidence (lead-verified 2026-12-17): pyRserve is numpy-1.x-only
# (rtypes.py uses np.string_, removed in NumPy 2.0) while the repo's NumPy ABI
# anchor is numpy>=2.0,<3.0 (requirements.txt, PLAN-VV-07) — pyRserve can NEVER
# be a required dependency. No screen spec claims R/Rserve/ANOVA/Kruskal.
# ---------------------------------------------------------------------------


class _FailingImportLoader:
    """Makes `import pyRserve` fail by raising the simulated install failure."""

    def __init__(self, exc: BaseException):
        self._exc = exc

    def create_module(self, spec):
        return None

    def exec_module(self, module):
        raise self._exc


class _FailingImportFinder:
    def __init__(self, exc: BaseException):
        self._loader = _FailingImportLoader(exc)

    def find_spec(self, fullname, path=None, target=None):
        if fullname == "pyRserve":
            return importlib.util.spec_from_loader(fullname, self._loader)
        return None


@pytest.fixture
def broken_pyrserve(monkeypatch):
    """Make `import pyRserve` fail with a given real-world failure shape."""

    def _break(exc: BaseException) -> None:
        monkeypatch.delitem(sys.modules, "pyRserve", raising=False)
        monkeypatch.setattr(sys, "meta_path", [_FailingImportFinder(exc), *sys.meta_path])

    return _break


_R_FAILURE_SHAPES = {
    "ImportError-shape": ImportError("No module named 'pyRserve'"),
    "numpy2-AttributeError-shape": AttributeError(
        "`np.string_` was removed in the NumPy 2.0 release. Use `np.bytes_` instead."
    ),
}

_R_USES = [
    ("connect", ()),
    ("disconnect", ()),
    ("eval", ("1+1",)),
    ("assign", ("x", 1.0)),
    ("is_healthy", ()),
]


@pytest.mark.parametrize("shape_name", list(_R_FAILURE_SHAPES))
@pytest.mark.parametrize("method,args", _R_USES, ids=[m for m, _ in _R_USES])
def test_every_rengine_use_fails_loudly_with_named_vynt6010(
    method, args, shape_name, broken_pyrserve
):
    """No silent degradation, no substitute engine, no pretended connection:
    connect() and EVERY method raises the named honest unavailable state when
    pyRserve cannot load FOR ANY REASON."""
    from apps.core.lib import r_bridge
    from apps.core.lib.errors import SystemError

    broken_pyrserve(_R_FAILURE_SHAPES[shape_name])

    engine = r_bridge.REngine()
    with pytest.raises(SystemError) as exc_info:
        getattr(engine, method)(*args)
    err = exc_info.value
    assert err.code == "VYNT-6010"
    assert err.message == (
        "R engine unavailable — pyRserve is incompatible with NumPy 2.x; "
        "R-backed computation is designed-forward"
    )
    assert isinstance(err.__cause__, type(_R_FAILURE_SHAPES[shape_name]))


def test_requirements_never_pins_pyrserve_and_records_the_incompatibility():
    """pyRserve can NEVER be required alongside the numpy>=2 anchor — the
    incompatibility must be recorded where dependency policy lives."""
    text = (REPO_ROOT / "requirements.txt").read_text(encoding="utf-8")
    active = [
        ln.strip() for ln in text.splitlines() if ln.strip() and not ln.strip().startswith("#")
    ]
    assert not any(re.match(r"(?i)^pyrserve\b", ln) for ln in active), (
        "requirements.txt must not pin pyRserve — it is numpy-1.x-only and "
        "import-crashes under the numpy>=2.0,<3.0 ABI anchor (measured 2026-12-17)"
    )
    lowered = text.lower()
    assert "pyrserve is numpy-1.x-only" in lowered
    assert "np.string_" in text
    assert "measured 2026-12-17" in lowered
    assert "designed-forward" in lowered


def test_events_binds_confluent_kafka_at_module_level():
    from apps.core.lib import events

    assert events.Producer is __import__("confluent_kafka").Producer


def test_forecast_prophet_flag_is_an_honest_capability_probe():
    """prophet is designed-forward: the flag mirrors reality and gates only an
    honest unavailable state (spec evidence in the module docstring)."""
    from apps.analysis.lib import forecast_primitives as fp

    assert fp.PROPHET_AVAILABLE == (importlib.util.find_spec("prophet") is not None)


def test_forecast_absent_prophet_is_a_named_unavailable_state(monkeypatch):
    from apps.analysis.lib import forecast_primitives as fp
    from apps.core.lib.errors import AnalysisError

    monkeypatch.setattr(fp, "PROPHET_AVAILABLE", False)
    with pytest.raises(AnalysisError) as exc_info:
        fp.ForecastPrimitives().forecast_prophet(["2024-01-01"], [1.0], periods=3)
    assert exc_info.value.code == "VYNT-7010"
    assert "Prophet" in exc_info.value.message
