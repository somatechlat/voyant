"""End-to-end tests for the governed DuckDB path on a real in-memory DuckDB.

Every assertion runs ``DuckDBGovernedClient.execute_with_governance`` against
real rows: the AEGIS gate decision, RLS injection, column masking and audit
emission are verified as one pipeline, exactly as a production query flows.
"""

from types import SimpleNamespace

import duckdb
import pytest

from apps.core.lib.duckdb_governance import DuckDBGovernedClient
from apps.governance.enforcement import (
    AccessDeniedError,
    Effect,
    EnforcementGate,
    PolicyBundle,
    PolicyStoreError,
    Viewer,
)
from apps.governance.result_masking import MaskingSummary

# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


class StubPolicySource:
    """QueryPolicySource returning injected policy-shaped objects."""

    def __init__(
        self,
        row_policies=(),
        security_policies=(),
        column_mask_policies=(),
        column_masks=(),
    ):
        self._row = row_policies
        self._security = security_policies
        self._mask_policies = column_mask_policies
        self._masks = column_masks
        self.calls: list[str] = []

    def row_security_policies(self, tenant_id):
        self.calls.append("row_security_policies")
        return self._row

    def security_policies(self, tenant_id):
        self.calls.append("security_policies")
        return self._security

    def column_mask_policies(self, tenant_id):
        self.calls.append("column_mask_policies")
        return self._mask_policies

    def column_masks(self, tenant_id):
        self.calls.append("column_masks")
        return self._masks


class FailingPolicySource(StubPolicySource):
    def row_security_policies(self, tenant_id):
        raise PolicyStoreError("policy store down")


class RecordingSink:
    def __init__(self):
        self.records = []

    def emit(self, record):
        self.records.append(record)


def classification(**overrides):
    base = dict(
        name="cls-1",
        target_type="table",
        target_name="orders",
        level="internal",
        requires_masking=False,
    )
    base.update(overrides)
    return SimpleNamespace(**base)


def cell_policy(**overrides):
    base = dict(
        name="cell-1",
        table_name="orders",
        column_name="salary",
        row_condition={},
        viewer_condition={},
        decision="mask",
        mask_value="***",
        priority=100,
    )
    base.update(overrides)
    return SimpleNamespace(**base)


def mask_column(**overrides):
    base = dict(
        name="mask-1",
        table_name="orders",
        column_name="email",
        mask_type="redact",
        mask_config={},
        exempt_roles=[],
        applies_to_roles=[],
    )
    base.update(overrides)
    return SimpleNamespace(**base)


def viewer(**overrides):
    base = dict(
        user_id="u1",
        roles=("analyst",),
        permissions=("read:table:orders",),
        clearances=(),
    )
    base.update(overrides)
    return Viewer(**base)


@pytest.fixture
def conn():
    connection = duckdb.connect(":memory:")
    connection.execute(
        "CREATE TABLE orders (id INTEGER, tenant_id VARCHAR, owner VARCHAR, "
        "email VARCHAR, salary INTEGER)"
    )
    connection.executemany(
        "INSERT INTO orders VALUES (?, ?, ?, ?, ?)",
        [
            (1, "u1", "u1", "a@x.io", 100),
            (2, "u1", "u2", "b@x.io", 200),
            (3, "u2", "u1", "c@x.io", 300),
        ],
    )
    yield connection
    connection.close()


def make_client(conn, source=None, bundle=None, sink=None, max_rows=None):
    sink = sink if sink is not None else RecordingSink()
    gate = EnforcementGate(tenant_id="t1", bundle=bundle or PolicyBundle(), audit_sink=sink)
    client = DuckDBGovernedClient(
        connection=conn,
        policy_source=source if source is not None else StubPolicySource(),
        gate_factory=lambda tenant_id: gate,
        max_rows=max_rows,
    )
    return client, sink


# ---------------------------------------------------------------------------
# Pipeline basics
# ---------------------------------------------------------------------------


class TestExecuteBasics:
    def test_execute_returns_columns_and_rows(self, conn):
        client, _ = make_client(conn)
        result = client.execute("SELECT id, email FROM orders ORDER BY id")
        assert result.columns == ["id", "email"]
        assert result.rows == [[1, "a@x.io"], [2, "b@x.io"], [3, "c@x.io"]]
        assert result.row_count == 3

    def test_execute_enforces_row_cap(self, conn):
        client, _ = make_client(conn, max_rows=2)
        result = client.execute("SELECT id FROM orders")
        assert result.row_count == 2
        assert result.truncated is True

    def test_user_limit_cannot_exceed_cap(self, conn):
        client, _ = make_client(conn, max_rows=2)
        result = client.execute("SELECT id FROM orders LIMIT 500")
        assert result.row_count == 2

    def test_write_statements_rejected(self, conn):
        client, _ = make_client(conn)
        with pytest.raises(ValueError, match="Invalid query type"):
            client.execute("DELETE FROM orders")


class TestGovernedExecution:
    def test_allows_and_returns_raw_rows(self, conn):
        client, sink = make_client(conn)
        result = client.execute_with_governance(
            "SELECT id FROM orders ORDER BY id", tenant_id="t1", viewer=viewer()
        )
        assert result.rows == [[1], [2], [3]]
        assert [r.decision for r in sink.records if r.action == "read"] == ["allow"]

    def test_permission_denied_raises_before_any_row(self, conn):
        source = StubPolicySource()
        client, sink = make_client(conn, source=source)
        with pytest.raises(AccessDeniedError):
            client.execute_with_governance(
                "SELECT id FROM orders",
                tenant_id="t1",
                viewer=viewer(permissions=()),
            )
        # Denial happens before any query policy is consulted or any data row
        # is fetched (the column preview is a zero-row LIMIT 0).
        assert source.calls == []
        assert all(r.decision == "deny" for r in sink.records)

    def test_wildcard_permission_grants(self, conn):
        client, _ = make_client(conn)
        result = client.execute_with_governance(
            "SELECT id FROM orders", tenant_id="t1", viewer=viewer(permissions=("*",))
        )
        assert result.row_count == 3

    def test_unknown_table_still_denied_without_permission(self, conn):
        client, _ = make_client(conn)
        with pytest.raises(AccessDeniedError):
            client.execute_with_governance(
                "SELECT id FROM orders",
                tenant_id="t1",
                viewer=viewer(permissions=("read:table:users",)),
            )


# ---------------------------------------------------------------------------
# RLS through the full pipeline
# ---------------------------------------------------------------------------


class TestGovernedRLS:
    def test_user_match_policy_filters_rows(self, conn):
        policy = SimpleNamespace(
            name="rls-1",
            table_name="orders",
            filter_type="user_match",
            filter_config={"column": "tenant_id"},
            custom_sql="",
            applies_to_roles=[],
            applies_to_users=[],
        )
        client, _ = make_client(conn, source=StubPolicySource(row_policies=[policy]))
        result = client.execute_with_governance(
            "SELECT id FROM orders ORDER BY id", tenant_id="t1", viewer=viewer()
        )
        assert result.rows == [[1], [2]]

    def test_security_policy_filter_expression(self, conn):
        policy = SimpleNamespace(
            name="sec-1", table_name="orders", roles=[], filter_expression="owner = 'u1'"
        )
        client, _ = make_client(conn, source=StubPolicySource(security_policies=[policy]))
        result = client.execute_with_governance(
            "SELECT id FROM orders ORDER BY id", tenant_id="t1", viewer=viewer()
        )
        assert result.rows == [[1], [3]]

    def test_rls_combines_with_row_cap(self, conn):
        policy = SimpleNamespace(
            name="rls-1",
            table_name="orders",
            filter_type="user_match",
            filter_config={"column": "tenant_id"},
            custom_sql="",
            applies_to_roles=[],
            applies_to_users=[],
        )
        client, _ = make_client(
            conn, source=StubPolicySource(row_policies=[policy]), max_rows=1
        )
        result = client.execute_with_governance(
            "SELECT id FROM orders ORDER BY id", tenant_id="t1", viewer=viewer()
        )
        assert result.rows == [[1]]


# ---------------------------------------------------------------------------
# Masking through the full pipeline
# ---------------------------------------------------------------------------


class TestGovernedMasking:
    def test_column_mask_redacts_before_results_return(self, conn):
        client, sink = make_client(conn, source=StubPolicySource(column_masks=[mask_column()]))
        result = client.execute_with_governance(
            "SELECT id, email FROM orders ORDER BY id", tenant_id="t1", viewer=viewer()
        )
        assert result.rows == [[1, "[REDACTED]"], [2, "[REDACTED]"], [3, "[REDACTED]"]]
        masking_records = [r for r in sink.records if r.action == "data.masking"]
        assert len(masking_records) == 1
        assert masking_records[0].decision == Effect.MASK.value
        assert "masked_cells=3" in masking_records[0].reasons[0]

    def test_classification_requires_masking_redacts_all(self, conn):
        bundle = PolicyBundle(
            classifications=(classification(requires_masking=True),)
        )
        client, _ = make_client(
            conn,
            bundle=bundle,
        )
        result = client.execute_with_governance(
            "SELECT id, salary FROM orders ORDER BY id",
            tenant_id="t1",
            viewer=viewer(clearances=("internal",)),
        )
        assert result.rows == [["[REDACTED]", "[REDACTED]"]] * 3

    def test_classification_deny_blocks_query(self, conn):
        bundle = PolicyBundle(classifications=(classification(level="restricted"),))
        client, _ = make_client(conn, bundle=bundle)
        with pytest.raises(AccessDeniedError):
            client.execute_with_governance(
                "SELECT id FROM orders",
                tenant_id="t1",
                viewer=viewer(clearances=("internal",)),
            )

    def test_cell_policy_masks_only_matching_rows(self, conn):
        policy = cell_policy(row_condition={"owner": "$viewer.id"}, mask_value="[x]")
        bundle = PolicyBundle(cell_policies=(policy,))
        client, _ = make_client(conn, bundle=bundle)
        result = client.execute_with_governance(
            "SELECT id, owner, salary FROM orders ORDER BY id", tenant_id="t1", viewer=viewer()
        )
        assert result.rows == [[1, "u1", "[x]"], [2, "u2", 200], [3, "u1", "[x]"]]

    def test_cell_policy_unprojected_row_condition_masks_cannot_verify(self, conn):
        # The row_condition references `owner`, which this projection does not
        # return, so the row cannot be verified and the protective effect
        # applies to every row (fail-closed, never a raw value).
        policy = cell_policy(row_condition={"owner": "$viewer.id"}, mask_value="[x]")
        bundle = PolicyBundle(cell_policies=(policy,))
        client, _ = make_client(conn, bundle=bundle)
        result = client.execute_with_governance(
            "SELECT id, salary FROM orders ORDER BY id", tenant_id="t1", viewer=viewer()
        )
        assert result.rows == [[1, "[x]"], [2, "[x]"], [3, "[x]"]]

    def test_cell_policy_deny_nulls_cell_keeps_row(self, conn):
        policy = cell_policy(row_condition={"id": 2}, decision="deny")
        bundle = PolicyBundle(cell_policies=(policy,))
        client, _ = make_client(conn, bundle=bundle)
        result = client.execute_with_governance(
            "SELECT id, salary FROM orders ORDER BY id", tenant_id="t1", viewer=viewer()
        )
        assert result.rows == [[1, 100], [2, None], [3, 300]]

    def test_no_masking_emits_allow_summary(self, conn):
        client, sink = make_client(conn)
        client.execute_with_governance(
            "SELECT id FROM orders", tenant_id="t1", viewer=viewer()
        )
        masking_records = [r for r in sink.records if r.action == "data.masking"]
        assert len(masking_records) == 1
        assert masking_records[0].decision == Effect.ALLOW.value
        assert masking_records[0].reasons == ("rows=3 masked_cells=0 suppressed_cells=0",)


# ---------------------------------------------------------------------------
# Fail-closed behaviour
# ---------------------------------------------------------------------------


class TestFailClosed:
    def test_policy_source_failure_propagates(self, conn):
        client, _ = make_client(conn, source=FailingPolicySource())
        with pytest.raises(PolicyStoreError):
            client.execute_with_governance(
                "SELECT id FROM orders", tenant_id="t1", viewer=viewer()
            )

    def test_invalid_policy_identifier_raises(self, conn):
        policy = SimpleNamespace(
            name="rls-bad",
            table_name="orders",
            filter_type="user_match",
            filter_config={"column": "tenant_id; DROP TABLE orders"},
            custom_sql="",
            applies_to_roles=[],
            applies_to_users=[],
        )
        client, _ = make_client(conn, source=StubPolicySource(row_policies=[policy]))
        with pytest.raises(ValueError, match="Invalid identifier"):
            client.execute_with_governance(
                "SELECT id FROM orders", tenant_id="t1", viewer=viewer()
            )

    def test_masking_summary_shape(self):
        summary = MaskingSummary(rows=3, masked_cells=2, suppressed_cells=1)
        assert summary.as_reason() == "rows=3 masked_cells=2 suppressed_cells=1"
