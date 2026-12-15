"""Example transform callables — real SQL over declared inputs.

These are the reference implementations of the transform contract in
:mod:`apps.versioning.specs`: each callable receives the run's DuckDB
connection (one view per **declared** input, named after the dataset) and
returns exactly its **declared** outputs as ``output dataset -> SQL SELECT``.
They are ordinary importable functions — specs reference them as
``apps.versioning.example_transforms:<name>`` — and they are exercised
end-to-end by the versioning test suite.
"""

from __future__ import annotations

from collections.abc import Mapping

import duckdb


def order_totals(conn: duckdb.DuckDBPyConnection) -> Mapping[str, str]:
    """Sum ``orders.amount`` per ``orders.region`` → dataset ``order_totals``."""
    return {
        "order_totals": (
            "SELECT region, SUM(amount) AS total "
            "FROM orders GROUP BY region"
        )
    }


def order_status_counts(conn: duckdb.DuckDBPyConnection) -> Mapping[str, str]:
    """Count and sum ``orders`` per ``orders.status`` → ``order_status_counts``."""
    return {
        "order_status_counts": (
            "SELECT status, COUNT(*) AS orders, SUM(amount) AS total "
            "FROM orders GROUP BY status"
        )
    }


def order_breakdown(conn: duckdb.DuckDBPyConnection) -> Mapping[str, str]:
    """Two declared outputs from one input: per-region totals and a grand total."""
    return {
        "region_totals": (
            "SELECT region, SUM(amount) AS total "
            "FROM orders GROUP BY region"
        ),
        "grand_total": "SELECT SUM(amount) AS grand_total FROM orders",
    }
