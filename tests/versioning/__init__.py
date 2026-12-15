"""Tests for apps.versioning (run via tests/versioning/run_isolated.py).

DB-backed modules (test_models, test_refs, test_runner, test_lineage_bridge,
test_api) run against an isolated sqlite database — never the shared Postgres.
DB-free modules (test_store, test_specs) can also run directly:

    .venv/bin/python -m unittest tests.versioning.test_store tests.versioning.test_specs
"""
