# tests/conftest.py
import os
from pathlib import Path

# DJANGO_SETTINGS_MODULE must be set before any Django or ninja imports
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "voyant_project.settings")

import pytest

# ---------------------------------------------------------------------------
# Read secrets from infra/standalone/secrets/ files (NO hardcoded credentials)
# ---------------------------------------------------------------------------
_secrets_dir = Path(__file__).resolve().parent.parent / "infra" / "standalone" / "secrets"


def _read_secret(name: str, default: str = "") -> str:
    """Read a secret from the secrets directory."""
    p = _secrets_dir / name
    if p.is_file():
        try:
            return p.read_text().strip() or default
        except OSError:
            pass
    return default


def _rewrite_host(url: str, host: str = "localhost") -> str:
    """Rewrite Docker-internal hostnames to localhost for host-side tests."""
    import re

    return re.sub(r"voyant_\w+", host, url)


# 1. Force environment variables for host-to-Docker integration
# These MUST be set before any Django or apps imports
os.environ["VOYANT_ENV"] = "local"

_HostSide = _secrets_dir.is_dir()

_pg_password = _read_secret("postgres_password", "")
if _HostSide:
    _pg_url = f"postgresql://voyant:{_pg_password}@localhost:45432/voyant"
    os.environ["VOYANT_DATABASE_URL"] = _pg_url
    # The unprefixed DATABASE_URL is what Settings.database_url reads (alias) and
    # what voyant_project.settings uses to build DATABASES. pyproject.toml's
    # pytest-env hardcodes DATABASE_URL=...voyant:voyant@... which the live
    # Postgres (initialized from infra/standalone/secrets) rejects. Overriding it
    # here — at module import, before any connection is built — makes every suite
    # use the one real credential source. No fallback: a wrong password fails.
    os.environ["DATABASE_URL"] = _pg_url
    _redis_password = _read_secret("redis_password", "")
    os.environ["VOYANT_REDIS_URL"] = f"redis://:{_redis_password}@localhost:45379/0"
    # Transport security — same verified TLS as production (GDPR/LOPDP). The
    # generated internal CA is the trust anchor for Postgres and SpiceDB.
    # Fail-closed: without the CA material, settings import raises with an
    # explicit error instead of silently downgrading the transport.
    _ca_cert = _secrets_dir / "tls" / "ca" / "ca.crt"
    if _ca_cert.is_file():
        os.environ["VOYANT_SECURITY_DATABASE_SSL_REQUIRE"] = "true"
        os.environ["VOYANT_SECURITY_DATABASE_SSL_ROOT_CERT"] = str(_ca_cert)
        os.environ["VOYANT_SPICEDB_TLS"] = "true"
        os.environ["VOYANT_SPICEDB_CA_CERT"] = str(_ca_cert)
        # Kafka runs every listener as mTLS, MinIO and Milvus serve TLS-only:
        # point the clients at the internal CA + client certificate exactly as
        # the compose stack does (fail-closed — see apps/core/lib/transport.py).
        os.environ["KAFKA_SECURITY_PROTOCOL"] = "SSL"
        os.environ["KAFKA_SSL_CA_CERT"] = str(_ca_cert)
        os.environ["KAFKA_SSL_CLIENT_CERT"] = str(_secrets_dir / "tls" / "app-kafka" / "client.crt")
        os.environ["KAFKA_SSL_CLIENT_KEY"] = str(_secrets_dir / "tls" / "app-kafka" / "client.key")
        os.environ["MINIO_SECURE"] = "true"
        os.environ["MINIO_CA_CERT"] = str(_ca_cert)
        os.environ["MINIO_ENDPOINT"] = "localhost:45900"
        os.environ["MILVUS_URI"] = "https://localhost:19530"
        os.environ["MILVUS_CA_CERT"] = str(_ca_cert)
        os.environ["MILVUS_SERVER_NAME"] = "localhost"
    os.environ["VOYANT_KEYCLOAK_URL"] = "http://localhost:45180"
    os.environ["VOYANT_TEMPORAL_HOST"] = "localhost:45233"
    os.environ["TEMPORAL_HOST"] = "localhost:45233"
    os.environ["VOYANT_SPICEDB_ENDPOINT"] = "localhost:50051"
    # Kafka publishes EXTERNAL on host 45092 (advertised localhost:45092). The
    # producer reads settings.kafka_bootstrap_servers (VOYANT_ prefixed); the
    # consumer fixture reads KAFKA_BOOTSTRAP_SERVERS. Point both at the real host
    # port so emit+consume land on the same broker as the running stack.
    os.environ["VOYANT_KAFKA_BOOTSTRAP_SERVERS"] = "localhost:45092"
    os.environ["KAFKA_BOOTSTRAP_SERVERS"] = "localhost:45092"
else:
    # Running inside a Docker container — use Docker service hostnames.
    # VOYANT_DATABASE_URL and VOYANT_REDIS_URL are already set by
    # _resolve_docker_secrets() in config.py (reads /run/secrets/*_FILE).
    # Only set if not already present (Docker secrets take precedence).
    os.environ.setdefault("VOYANT_KEYCLOAK_URL", "http://voyant_keycloak:8080")
    os.environ.setdefault("VOYANT_TEMPORAL_HOST", "voyant_temporal:7233")
    os.environ.setdefault("TEMPORAL_HOST", "voyant_temporal:7233")
    os.environ.setdefault("VOYANT_SPICEDB_ENDPOINT", "voyant_spicedb:50051")

os.environ["VOYANT_KEYCLOAK_REALM"] = "voyant"
os.environ["KEYCLOAK_REALM"] = "voyant"
os.environ["VOYANT_KEYCLOAK_CLIENT_ID"] = "voyant-api"
os.environ["KEYCLOAK_CLIENT_ID"] = "voyant-api"
if _HostSide:
    _spicedb_key = _read_secret("spicedb_grpc_preshared_key")
    os.environ.setdefault("VOYANT_SPICEDB_GRPC_PRESHARED_KEY", _spicedb_key)
else:
    # In Docker, read from the mounted secret file directly.
    _docker_secret = Path("/run/secrets/spicedb_grpc_preshared_key")
    if _docker_secret.is_file():
        os.environ.setdefault(
            "VOYANT_SPICEDB_GRPC_PRESHARED_KEY", _docker_secret.read_text().strip()
        )

_secret_key = _read_secret("secret_key")
if not _secret_key:
    _secret_key = "test-secret-key-for-testing-only-min-50-chars-long-django-security"
os.environ["VOYANT_SECRET_KEY"] = _secret_key
os.environ["VOYANT_ALLOWED_HOSTS"] = '["*"]'  # Must be valid JSON for Pydantic list[str]
os.environ["VOYANT_DEBUG"] = "false"
# NOTE: the former VOYANT_SECURITY_ENABLED=false knob is gone — the switch no
# longer exists (VOY-ARCH-LAW-00): auth enforcement and security headers are
# unconditional in every environment. Tests authenticate with real signed
# tokens or assert the named refusal.

# 2. Reset Settings and Service Singletons
from apps.core.config import get_settings  # noqa: E402

get_settings.cache_clear()

# Warm up settings and force overrides if necessary
# If Pydantic still fails to parse from env, we set manually
# Re-fetch to get fresh instance with env vars
s = get_settings()
# In Docker, secrets resolve to DATABASE_URL (not VOYANT_DATABASE_URL)
s.database_url = os.environ.get("VOYANT_DATABASE_URL") or os.environ.get("DATABASE_URL", "")
s.redis_url = os.environ.get("VOYANT_REDIS_URL") or os.environ.get("REDIS_URL", "")
s.keycloak_url = os.environ.get("VOYANT_KEYCLOAK_URL") or os.environ.get("KEYCLOAK_URL", "")
s.keycloak_realm = os.environ.get("VOYANT_KEYCLOAK_REALM", "voyant")
s.temporal_host = os.environ["VOYANT_TEMPORAL_HOST"]
s.spicedb_endpoint = os.environ["VOYANT_SPICEDB_ENDPOINT"]
s.spicedb_grpc_preshared_key = os.environ.get("VOYANT_SPICEDB_GRPC_PRESHARED_KEY", "")
s.allowed_hosts = ["*"]

import apps.core.security.auth  # noqa: E402

apps.core.security.auth._auth = None

import apps.core.security.policy  # noqa: E402

# policy module has a singleton instance 'spicedb'
from apps.core.security.policy import SpiceDBClient  # noqa: E402

apps.core.security.policy.spicedb = SpiceDBClient()

import apps.core.lib.temporal_client  # noqa: E402

apps.core.lib.temporal_client._client = None


def _database_config(test_name: str | None = None) -> dict:
    """Build the Django ``default`` DB config from the real, secrets-based creds.

    Single source of truth for test-database credentials (RULES §13). The real
    Postgres password lives in ``infra/standalone/secrets/postgres_password``;
    ``pyproject.toml``'s pytest-env hardcodes fake ``voyant:voyant`` credentials
    that the live database rejects. No fallback: a wrong password fails loudly.
    """
    if _HostSide:
        _url = os.environ.get("VOYANT_DATABASE_URL", "")
        if _url and "://" in _url:
            import urllib.parse

            _p = urllib.parse.urlparse(_url)
            _host = _p.hostname or "localhost"
            _port = str(_p.port or 45432)
            _password = _p.password or ""
            _name = (_p.path or "/voyant").lstrip("/") or "voyant"
            _user = _p.username or "voyant"
        else:
            _host, _port = "localhost", "45432"
            _password, _name, _user = _pg_password, "voyant", "voyant"
    else:
        _host, _port = "voyant_postgres", "5432"
        _password, _name, _user = _pg_password, "voyant", "voyant"
    # Verified TLS to the real Postgres — identical to production transport
    # (server cert is SAN'd for voyant_postgres/localhost; the internal CA is
    # the trust anchor). Fail-closed: missing CA material is an explicit
    # error, never a silent downgrade to an unverified connection.
    _root_cert = (
        str(_secrets_dir / "tls" / "ca" / "ca.crt") if _HostSide else "/run/secrets/internal_ca"
    )
    if not Path(_root_cert).is_file():
        raise RuntimeError(
            f"Database CA bundle missing at {_root_cert!r} — generate the "
            "internal TLS material (infra/standalone/gen-internal-tls.sh) or "
            "run inside the compose stack. Refusing unverified connections."
        )
    return {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": _name,
        "USER": _user,
        "PASSWORD": _password,
        "HOST": _host,
        "PORT": _port,
        "OPTIONS": {
            "sslmode": "verify-full",
            "sslrootcert": _root_cert,
        },
        "TEST": {"NAME": test_name or "test_voyant"},
    }


# Apply the real DB credentials at IMPORT time — before pytest-django's session-
# scoped django_db_setup runs create_test_db. Function-scoped fixtures run too
# late for create_test_db; setting settings.DATABASES here means every suite's
# test DB is created with the real password, not pyproject's fake one.
from django.conf import settings as _django_settings  # noqa: E402
from django.db import connections as _django_connections  # noqa: E402

_default_db = _database_config()
_django_settings.DATABASES = {
    **getattr(_django_settings, "DATABASES", {}),
    "default": _default_db,
}
for _conn in _django_connections.all():
    _test_cfg = {**_conn.settings_dict.get("TEST", {}), **_default_db["TEST"]}
    _conn.settings_dict.update({**_default_db, "TEST": _test_cfg})


@pytest.fixture(autouse=True)
def force_settings_isolation(settings):
    """
    Ensure each test gets isolated settings and respects our overrides.
    """
    settings.SECRET_KEY = os.environ["VOYANT_SECRET_KEY"]

    # Re-apply the shared real-credential DB config per test, preserving any
    # per-suite TEST.NAME isolation (e.g. tests/integration/conftest.py sets
    # TEST.NAME=test_voyant_integration to avoid create/drop collisions).
    _prev_test = settings.DATABASES.get("default", {}).get("TEST", {})
    _db = _database_config()
    _db["TEST"] = {**_db["TEST"], **dict(_prev_test)}
    settings.DATABASES = {**settings.DATABASES, "default": _db}


# ---------------------------------------------------------------------------
# VOY-ARCH-LAW-00 test posture: TLS transport + real-token authentication
# ---------------------------------------------------------------------------
# Same doctrine as the transport-security env block above: the test suite runs
# with PRODUCTION posture. SECURE_SSL_REDIRECT / SESSION_COOKIE_SECURE /
# CSRF_COOKIE_SECURE are unconditional in every environment, so test requests
# speak TLS (TlsTestClient) — nothing is disabled; the redirect gate runs and
# passes on a genuinely secure request (a plain-HTTP request is still
# redirected: tests/security/test_no_dev_bypass.py). Auth enforcement is
# likewise unconditional: tests authenticate with REAL RS256 tokens through
# the real KeycloakAuth.validate_token (tests/auth_support.py) or assert the
# named 401/403 refusal. There is no bypass mode to fall back on.
from tests.auth_support import (  # noqa: E402
    TlsTestClient,
    TokenSession,
    install_tls_transport,
    jwks_patched,
)

install_tls_transport()


@pytest.fixture
def client():
    """Django test client over TLS — the production transport (VOY-ARCH-LAW-00)."""
    return TlsTestClient()


@pytest.fixture
def signed_token_env():
    """Real RS256 tokens validated by the real gate (see tests/auth_support.py).

    The only stand-in is the JWKS document (the external IdP boundary) — the
    fixture pattern of tests/unit/core/test_tenant_no_fallback.py. For
    unittest-style TestCase classes (no fixture injection) use
    ``with jwks_patched(): TokenSession()`` in ``setUp`` instead.
    """
    with jwks_patched():
        session = TokenSession()
        yield session
        session.unbind()
