"""Lock: dependency pin hygiene gate must stay green.

Four silent gate breakages in one day (unpinned CI ruff, django-ninja
internals drift, unpinned numpy vs pyarrow ABI, a removed docker-py kwarg)
all traced to the same disease: floating third-party versions against code
that touches library internals. The policy is bounded ranges in
``requirements.txt`` + no bare ``pip install <gate-tool>`` in workflows, and
it is enforced by ``scripts/verification/verify_deps_pins.py``.

This test runs the gate inside the pytest lane so the policy cannot regress
silently between CI stages.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path

_GATE = Path(__file__).resolve().parents[2] / "scripts" / "verification" / "verify_deps_pins.py"


def _gate():
    """Load the gate by file path — no package-import fragility."""
    spec = importlib.util.spec_from_file_location("verify_deps_pins", _GATE)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_dependency_pins_are_bounded_and_workflows_pinned():
    assert _gate().main() == 0


def test_monitored_set_covers_the_four_proven_breakages():
    """The deps that actually broke must stay on the monitored list."""
    monitored = {name.lower() for name in _gate().BOUNDED_REQUIRED}
    assert {"ruff", "django-ninja", "numpy", "pyarrow", "docker"} <= monitored
