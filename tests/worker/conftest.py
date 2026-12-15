"""Shared fixtures for the ingest_activities test modules."""

from __future__ import annotations

import pytest
from temporalio.testing import ActivityEnvironment

from apps.worker.activities.ingest_activities import IngestActivities

from .ingest_activities_support import EXTRA_ROWS, SAMPLE_ROWS, _write_csv


@pytest.fixture(scope="module")
def activities():
    """Real IngestActivities instance."""
    return IngestActivities()


@pytest.fixture()
def duckdb_path(tmp_path):
    """Path to a temporary DuckDB file (created on first write)."""
    return str(tmp_path / "ingest_test.duckdb")


@pytest.fixture()
def env():
    """ActivityEnvironment for testing activities outside a Temporal worker."""
    return ActivityEnvironment()


@pytest.fixture()
def sample_csv(tmp_path):
    return _write_csv(tmp_path / "sample.csv", SAMPLE_ROWS)


@pytest.fixture()
def extra_csv(tmp_path):
    return _write_csv(tmp_path / "extra.csv", EXTRA_ROWS)
