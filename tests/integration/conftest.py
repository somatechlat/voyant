"""
Integration test conftest — real DB, real services.

Provides fixtures for tests that need PostgreSQL, Redis, Temporal, etc.
Tests skip gracefully when services are unavailable.
"""

import os
from pathlib import Path

import pytest

# ---------------------------------------------------------------------------
# Database isolation for this suite (must run before the first DB fixture)
# ---------------------------------------------------------------------------
from django.conf import settings as _django_settings
from django.db import connections as _django_connections


def _isolate_database() -> None:
    """Point this suite at its own test database with live-stack credentials.

    Two pre-existing environment issues must be neutralized before the first
    DB fixture runs:

    1. The suite-wide ``[tool.pytest.ini_options] env`` entries in
       pyproject.toml hardcode ``voyant:voyant`` credentials, but the test
       stack on this machine was initialized from
       ``infra/standalone/secrets`` (the same files tests/conftest.py reads).
       The hardcoded credentials are rejected by the live Postgres.
    2. The default test database name (``test_voyant``) is shared with other
       suites run in parallel; concurrent create/drop collides.

    This suite therefore runs on its own test database
    (``test_voyant_integration``) using the secrets-based credentials,
    mirroring tests/conftest.py. The settings are applied here, at collection
    time — before django_db_setup creates any connection — and pushed into any
    connection wrapper that was already built.
    """
    secrets_dir = (
        Path(__file__).resolve().parents[2] / "infra" / "standalone" / "secrets"
    )
    password_file = secrets_dir / "postgres_password"
    password = password_file.read_text().strip() if password_file.is_file() else ""

    database = {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": "voyant",
        "USER": "voyant",
        "PASSWORD": password,
        "HOST": "localhost",
        "PORT": "45432",
        "TEST": {"NAME": "test_voyant_integration"},
    }
    _django_settings.DATABASES = {
        **getattr(_django_settings, "DATABASES", {}),
        "default": database,
    }
    for conn in _django_connections.all():
        # Merge, don't clobber: Django's normalized TEST dict carries defaults
        # (MIRROR, CHARSET, ...) that must survive.
        test_cfg = {**conn.settings_dict.get("TEST", {}), **database["TEST"]}
        conn.settings_dict.update({**database, "TEST": test_cfg})


_isolate_database()


def _service_available(host: str, port: int, timeout: float = 1.0) -> bool:
    """Check if a TCP service is reachable."""
    import socket
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except (OSError, ConnectionRefusedError):
        return False


@pytest.fixture(scope="session")
def postgres_available():
    """Check if PostgreSQL is reachable."""
    host = os.environ.get("VOYANT_DB_HOST", "localhost")
    port = int(os.environ.get("VOYANT_DB_PORT", "45432"))
    return _service_available(host, port)


@pytest.fixture(scope="session")
def redis_available():
    """Check if Redis is reachable."""
    host = os.environ.get("VOYANT_REDIS_HOST", "localhost")
    port = int(os.environ.get("VOYANT_REDIS_PORT", "45379"))
    return _service_available(host, port)


@pytest.fixture(scope="session")
def temporal_available():
    """Check if Temporal is reachable."""
    host = os.environ.get("VOYANT_TEMPORAL_HOST", "localhost")
    port = int(os.environ.get("VOYANT_TEMPORAL_PORT", "45233"))
    return _service_available(host, port)


@pytest.fixture(scope="session")
def milvus_available():
    """Check if Milvus is reachable."""
    host = os.environ.get("VOYANT_MILVUS_HOST", "localhost")
    port = int(os.environ.get("VOYANT_MILVUS_PORT", "45195"))
    return _service_available(host, port)


@pytest.fixture
def skip_without_postgres(postgres_available):
    if not postgres_available:
        pytest.skip("PostgreSQL not available")


@pytest.fixture
def skip_without_redis(redis_available):
    if not redis_available:
        pytest.skip("Redis not available")


# ── Voyant analytics fixtures (real DuckDB, real Temporal activity env) ────────


@pytest.fixture()
def duckdb_path(tmp_path):
    """Path to an isolated test DuckDB database file."""
    return str(tmp_path / "test_analytics.duckdb")


@pytest.fixture()
def activity_env():
    """ActivityEnvironment for running Temporal activities outside a worker."""
    from temporalio.testing import ActivityEnvironment

    return ActivityEnvironment()


@pytest.fixture()
def ingest_activities(monkeypatch, duckdb_path):
    """IngestActivities wired to the isolated test DuckDB database."""
    from apps.worker.activities.ingest_activities import IngestActivities

    activities = IngestActivities()
    monkeypatch.setattr(activities.settings, "duckdb_path", duckdb_path)
    return activities
