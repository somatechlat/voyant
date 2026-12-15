"""Unit tests for apps.core.lib.duckdb_governance — guard, RLS and masking.

Real in-memory DuckDB for every execution-path assertion (RLS filters are
verified against real rows, not just string-built SQL).  The SQL guard is
covered by parity tests against ``TrinoClient._validate_sql`` / ``_apply_limit``
so the two engines cannot drift apart silently.
"""

from types import SimpleNamespace

import duckdb
import pytest

from apps.core.lib.duckdb_governance import (
    DjangoQueryPolicySource,
    apply_row_cap,
    build_rls_filter_clause,
    extract_table_references,
    inject_row_filters,
    validate_readonly_sql,
)
from apps.core.lib.trino import QueryResult, TrinoClient
from apps.governance.enforcement import EnforcementGate, PolicyBundle, PolicyStoreError, Viewer
from apps.governance.masking import MaskSpec
from apps.governance.result_masking import apply_result_masking, select_active_column_masks

# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

SQL_CASES = [
    "SELECT 1 AS x",
    "WITH t AS (SELECT 1) SELECT * FROM t",
    "SHOW TABLES",
    "DESCRIBE orders",
    "EXPLAIN SELECT 1",
    "select id from users",
    "SeLeCt * FROM users",
    "INSERT INTO t VALUES (1)",
    "DELETE FROM t WHERE id = 1",
    "DROP TABLE t",
    "UPDATE t SET a = 1",
    "TRUNCATE TABLE t",
    "CREATE TABLE t (id INT)",
    "GRANT ALL ON t TO user",
    "REVOKE ALL ON t FROM user",
    "",
    "   ",
    "SELECT 1; DROP TABLE t",
    "SELECT 1;",
    "-- comment\nDROP TABLE t",
    "SELECT 1 /* not a comment */ FROM t",
    "SELECT * FROM t -- ; DROP TABLE u",
]


def _outcome(fn, sql):
    """None if *fn* accepts *sql*, else the exception type it raised."""
    try:
        fn(sql)
    except ValueError as exc:
        return type(exc)
    return None


@pytest.fixture
def trino():
    return TrinoClient.__new__(TrinoClient)


@pytest.fixture
def conn():
    connection = duckdb.connect(":memory:")
    connection.execute(
        "CREATE TABLE orders (id INTEGER, tenant_id VARCHAR, region VARCHAR, "
        "owner VARCHAR, email VARCHAR, salary INTEGER)"
    )
    connection.executemany(
        "INSERT INTO orders VALUES (?, ?, ?, ?, ?, ?)",
        [
            (1, "u1", "emea", "u1", "a@x.io", 100),
            (2, "u1", "apac", "u2", "b@x.io", 200),
            (3, "u2", "emea", "u1", "c@x.io", 300),
        ],
    )
    yield connection
    connection.close()


def row_policy(**overrides):
    base = dict(
        name="rls-1",
        table_name="orders",
        filter_type="user_match",
        filter_config={"column": "tenant_id"},
        custom_sql="",
        applies_to_roles=[],
        applies_to_users=[],
    )
    base.update(overrides)
    return SimpleNamespace(**base)


def security_policy(**overrides):
    base = dict(name="sec-1", table_name="orders", roles=[], filter_expression="region = 'emea'")
    base.update(overrides)
    return SimpleNamespace(**base)


def column_mask(**overrides):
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


def mask_policy(**overrides):
    base = dict(
        name="pol-1",
        table_name="orders",
        column_name="email",
        mask_type="hash",
        mask_config={},
        exempt_roles=[],
        applies_to_roles=[],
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


def run_rls(conn, sql, row_policies, security_policies, user_id="u1", roles=()):
    effective = inject_row_filters(sql, row_policies, security_policies, user_id, roles)
    return {tuple(row) for row in conn.execute(effective).fetchall()}


# ---------------------------------------------------------------------------
# SQL guard parity with the Trino client (drift tripwire)
# ---------------------------------------------------------------------------


class TestSQLGuardParity:
    @pytest.mark.parametrize("sql", SQL_CASES)
    def test_validate_matches_trino(self, trino, sql):
        assert _outcome(validate_readonly_sql, sql) == _outcome(trino._validate_sql, sql), (
            f"validation drift on {sql!r}"
        )

    @pytest.mark.parametrize("sql", SQL_CASES)
    def test_row_cap_matches_trino(self, trino, sql):
        assert apply_row_cap(sql, 50) == trino._apply_limit(sql, 50)

    def test_row_cap_wraps_user_limit(self):
        assert apply_row_cap("SELECT * FROM t LIMIT 999", 5) == (
            "SELECT * FROM (SELECT * FROM t LIMIT 999) AS _q LIMIT 5"
        )

    def test_row_cap_leaves_metadata_statements(self):
        assert apply_row_cap("SHOW TABLES", 5) == "SHOW TABLES"


class TestTableReferences:
    def test_from_and_join(self):
        assert extract_table_references(
            "SELECT * FROM orders JOIN users ON users.id = orders.uid"
        ) == ["orders", "users"]

    def test_comments_ignored(self):
        assert extract_table_references("-- FROM ghosts\nSELECT * FROM orders") == ["orders"]

    def test_qualified_names_are_unqualified(self):
        assert extract_table_references("SELECT * FROM main.orders") == ["orders"]


# ---------------------------------------------------------------------------
# RLS row filters (real DuckDB rows)
# ---------------------------------------------------------------------------


class TestRowFilterClauses:
    def test_user_match(self):
        assert build_rls_filter_clause(row_policy(), "u1", ()) == "tenant_id = 'u1'"

    def test_user_match_escapes_quotes(self):
        clause = build_rls_filter_clause(row_policy(), "o'brien", ())
        assert clause == "tenant_id = 'o''brien'"

    def test_role_based_maps_roles(self):
        policy = row_policy(
            filter_type="role_based",
            filter_config={"column": "region", "role_map": {"analyst": ["emea", "apac"]}},
        )
        assert build_rls_filter_clause(policy, "u1", ["analyst"]) == "region IN ('apac', 'emea')"

    def test_role_based_star_is_unrestricted(self):
        policy = row_policy(
            filter_type="role_based",
            filter_config={"column": "region", "role_map": {"admin": ["*"]}},
        )
        assert build_rls_filter_clause(policy, "u1", ["admin"]) == ""

    def test_role_based_unmapped_role_denies_all_rows(self):
        policy = row_policy(
            filter_type="role_based",
            filter_config={"column": "region", "role_map": {"analyst": ["emea"]}},
        )
        assert build_rls_filter_clause(policy, "u1", ["intern"]) == "1 = 0"

    def test_custom_sql(self):
        policy = row_policy(filter_type="custom_sql", custom_sql="owner = 'u1'")
        assert build_rls_filter_clause(policy, "u1", ()) == "owner = 'u1'"

    def test_malformed_identifier_raises(self):
        policy = row_policy(filter_config={"column": "tenant_id; DROP TABLE orders"})
        with pytest.raises(ValueError, match="Invalid identifier"):
            build_rls_filter_clause(policy, "u1", ())

    def test_empty_custom_sql_raises(self):
        policy = row_policy(filter_type="custom_sql", custom_sql="   ")
        with pytest.raises(ValueError, match="empty filter"):
            build_rls_filter_clause(policy, "u1", ())

    def test_unknown_filter_type_raises(self):
        policy = row_policy(filter_type="guess_my_filter")
        with pytest.raises(ValueError, match="Unknown row-filter type"):
            build_rls_filter_clause(policy, "u1", ())

    def test_non_string_role_map_value_raises(self):
        policy = row_policy(
            filter_type="role_based",
            filter_config={"column": "region", "role_map": {"analyst": [1, 2]}},
        )
        with pytest.raises(ValueError, match="must be strings"):
            build_rls_filter_clause(policy, "u1", ["analyst"])

    def test_empty_security_policy_expression_raises(self):
        policy = security_policy(filter_expression="  ")
        with pytest.raises(ValueError, match="filter_expression"):
            inject_row_filters("SELECT * FROM orders", [], [policy], "u1", ())


class TestRowFilterInjection:
    def test_no_policies_is_passthrough(self):
        assert inject_row_filters("SELECT * FROM orders", [], [], "u1", ()) == (
            "SELECT * FROM orders"
        )

    def test_user_match_filters_rows(self, conn):
        assert run_rls(conn, "SELECT id FROM orders", [row_policy()], []) == {(1,), (2,)}

    def test_policy_for_other_table_not_applied(self, conn):
        policy = row_policy(table_name="users")
        assert run_rls(conn, "SELECT id FROM orders", [policy], []) == {(1,), (2,), (3,)}

    def test_applies_to_users_scopes_policy(self, conn):
        own = row_policy(name="own", applies_to_users=["u1"])
        assert run_rls(conn, "SELECT id FROM orders", [own], [], user_id="u1") == {(1,), (2,)}
        assert run_rls(conn, "SELECT id FROM orders", [own], [], user_id="u9") == {
            (1,),
            (2,),
            (3,),
        }

    def test_applies_to_roles_scopes_policy(self, conn):
        policy = row_policy(
            name="role-scoped",
            filter_type="role_based",
            filter_config={"column": "region", "role_map": {"analyst": ["emea"]}},
            applies_to_roles=["analyst"],
        )
        assert run_rls(conn, "SELECT id FROM orders", [policy], [], roles=["analyst"]) == {
            (1,),
            (3,),
        }
        assert run_rls(conn, "SELECT id FROM orders", [policy], [], roles=["intern"]) == {
            (1,),
            (2,),
            (3,),
        }

    def test_multiple_policies_combine_with_and(self, conn):
        second = row_policy(
            name="rls-2", filter_type="custom_sql", custom_sql="region = 'emea'"
        )
        assert run_rls(conn, "SELECT id FROM orders", [row_policy(), second], []) == {(1,)}

    def test_security_policy_filter_expression(self, conn):
        assert run_rls(conn, "SELECT id FROM orders", [], [security_policy()]) == {(1,), (3,)}

    def test_security_policy_role_scoping(self, conn):
        policy = security_policy(roles=["admin"])
        assert run_rls(conn, "SELECT id FROM orders", [], [policy], roles=["analyst"]) == {
            (1,),
            (2,),
            (3,),
        }

    def test_security_policy_star_table(self, conn):
        policy = security_policy(table_name="*", filter_expression="owner = 'u1'")
        assert run_rls(conn, "SELECT id FROM orders", [], [policy]) == {(1,), (3,)}

    def test_pushdown_preserves_bare_alias(self, conn):
        effective = inject_row_filters(
            "SELECT o.id FROM orders o ORDER BY o.id", [row_policy()], [], "u1", ()
        )
        assert "FROM (SELECT * FROM orders WHERE (tenant_id = 'u1')) AS o" in effective
        assert {tuple(r) for r in conn.execute(effective).fetchall()} == {(1,), (2,)}

    def test_pushdown_preserves_explicit_alias(self, conn):
        effective = inject_row_filters(
            "SELECT t.id FROM orders AS t", [row_policy()], [], "u1", ()
        )
        assert "FROM (SELECT * FROM orders WHERE (tenant_id = 'u1')) AS t" in effective

    def test_join_sources_each_get_their_filter(self, conn):
        policy_users = row_policy(
            name="rls-users", table_name="users", filter_config={"column": "tenant_id"}
        )
        effective = inject_row_filters(
            "SELECT id FROM orders JOIN users ON users.id = orders.id",
            [row_policy(), policy_users],
            [],
            "u1",
            (),
        )
        assert effective.count("SELECT * FROM") == 2

    def test_comma_join_rejected(self):
        with pytest.raises(ValueError, match="Comma-separated"):
            inject_row_filters("SELECT * FROM orders, users", [row_policy()], [], "u1", ())

    def test_aliased_comma_join_rejected(self):
        with pytest.raises(ValueError, match="Comma-separated"):
            inject_row_filters(
                "SELECT * FROM orders o, users u", [row_policy()], [], "u1", ()
            )

    def test_comma_join_without_policies_is_unchanged(self):
        sql = "SELECT * FROM orders, users"
        assert inject_row_filters(sql, [], [], "u1", ()) == sql


# ---------------------------------------------------------------------------
# Column masking (real result rows)
# ---------------------------------------------------------------------------


class TestColumnMaskSelection:
    def test_column_mask_policy_wins_over_column_mask(self):
        specs = select_active_column_masks(
            [mask_policy()], [column_mask()], ["orders"], ["analyst"]
        )
        assert specs["email"].mask_type == "hash"

    def test_column_mask_used_when_no_policy(self):
        specs = select_active_column_masks([], [column_mask()], ["orders"], ["analyst"])
        assert specs["email"].mask_type == "redact"

    def test_exempt_roles_skip_mask(self):
        specs = select_active_column_masks(
            [], [column_mask(exempt_roles=["auditor"])], ["orders"], ["auditor"]
        )
        assert specs == {}

    def test_applies_to_roles_scopes_mask(self):
        specs = select_active_column_masks(
            [], [column_mask(applies_to_roles=["analyst"])], ["orders"], ["intern"]
        )
        assert specs == {}

    def test_other_table_skipped(self):
        specs = select_active_column_masks(
            [], [column_mask(table_name="users")], ["orders"], ["analyst"]
        )
        assert specs == {}

    def test_star_table_applies_everywhere(self):
        specs = select_active_column_masks(
            [], [column_mask(table_name="*")], ["orders", "users"], ["analyst"]
        )
        assert specs["email"].mask_type == "redact"

    def test_unknown_mask_type_raises(self):
        with pytest.raises(ValueError, match="Unknown mask_type"):
            select_active_column_masks([], [column_mask(mask_type="scramble")], ["orders"], [])


class TestResultMasking:
    def _result(self):
        return QueryResult(
            columns=["id", "email"],
            rows=[[1, "a@x.io"], [2, "b@x.io"]],
            row_count=2,
            truncated=False,
            execution_time_ms=1,
            query_id=None,
        )

    def _gate(self, cell_policies=()):
        return EnforcementGate(
            tenant_id="t1",
            bundle=PolicyBundle(cell_policies=tuple(cell_policies)),
            audit_sink=None,
        )

    def test_column_mask_redacts(self):
        masked, summary = apply_result_masking(
            self._result(),
            viewer=Viewer(user_id="u1"),
            tables=["orders"],
            gate=self._gate(),
            directives={},
            mask_all_columns=False,
            column_mask_specs={"email": MaskSpec("redact")},
        )
        assert masked.rows == [[1, "[REDACTED]"], [2, "[REDACTED]"]]
        assert summary.masked_cells == 2
        assert summary.suppressed_cells == 0

    def test_mask_types_apply(self):
        for spec, expected in [
            (MaskSpec("hash"), 16),
            (MaskSpec("null"), None),
            (MaskSpec("full", {"mask_char": "#"}), 6),
        ]:
            masked, _ = apply_result_masking(
                self._result(),
                viewer=Viewer(user_id="u1"),
                tables=["orders"],
                gate=self._gate(),
                directives={},
                mask_all_columns=False,
                column_mask_specs={"email": spec},
            )
            cell = masked.rows[0][1]
            if expected is None:
                assert cell is None
            elif expected == 16:
                assert isinstance(cell, str) and len(cell) == 16
            else:
                assert cell == "######"

    def test_mask_all_columns_redacts_everything(self):
        masked, summary = apply_result_masking(
            self._result(),
            viewer=Viewer(user_id="u1"),
            tables=["orders"],
            gate=self._gate(),
            directives={},
            mask_all_columns=True,
            column_mask_specs={},
        )
        assert masked.rows == [["[REDACTED]", "[REDACTED]"]] * 2
        assert summary.masked_cells == 4

    def test_no_masks_leaves_values_raw(self):
        raw = self._result()
        masked, summary = apply_result_masking(
            raw,
            viewer=Viewer(user_id="u1"),
            tables=["orders"],
            gate=self._gate(),
            directives={},
            mask_all_columns=False,
            column_mask_specs={},
        )
        assert masked.rows == raw.rows
        assert summary.masked_cells == 0
        assert summary.suppressed_cells == 0

    def test_cell_policy_row_condition_masks_only_matching_rows(self):
        # Salary rows: (1, u1, 100), (2, u1, 200), (3, u2, 300) in the fixture table.
        result = QueryResult(
            columns=["id", "salary"],
            rows=[[1, 100], [2, 200], [3, 300]],
            row_count=3,
            truncated=False,
            execution_time_ms=1,
            query_id=None,
        )
        policy = cell_policy(row_condition={"salary": 200}, mask_value="[x]")
        masked, summary = apply_result_masking(
            result,
            viewer=Viewer(user_id="u1"),
            tables=["orders"],
            gate=self._gate([policy]),
            directives={},
            mask_all_columns=False,
            column_mask_specs={},
        )
        assert masked.rows == [[1, 100], [2, "[x]"], [3, 300]]
        assert summary.masked_cells == 1

    def test_cell_policy_viewer_reference_scopes_per_viewer(self):
        result = QueryResult(
            columns=["id", "owner"],
            rows=[[1, "u1"], [2, "u2"]],
            row_count=2,
            truncated=False,
            execution_time_ms=1,
            query_id=None,
        )
        policy = cell_policy(column_name="owner", row_condition={"owner": "$viewer.id"},
                            mask_value="[x]")
        own = apply_result_masking(
            result,
            viewer=Viewer(user_id="u1"),
            tables=["orders"],
            gate=self._gate([policy]),
            directives={},
            mask_all_columns=False,
            column_mask_specs={},
        )[0]
        other = apply_result_masking(
            result,
            viewer=Viewer(user_id="u9"),
            tables=["orders"],
            gate=self._gate([policy]),
            directives={},
            mask_all_columns=False,
            column_mask_specs={},
        )[0]
        assert own.rows == [[1, "[x]"], [2, "u2"]]
        assert other.rows == result.rows

    def test_cell_policy_allow_keeps_value_raw(self):
        result = QueryResult(
            columns=["id", "salary"],
            rows=[[1, 100]],
            row_count=1,
            truncated=False,
            execution_time_ms=1,
            query_id=None,
        )
        policy = cell_policy(decision="allow", mask_value="***")
        masked, summary = apply_result_masking(
            result,
            viewer=Viewer(user_id="u1"),
            tables=["orders"],
            gate=self._gate([policy]),
            directives={},
            mask_all_columns=True,  # cell policy is authoritative over the blanket default
            column_mask_specs={},
        )
        # Salary keeps its raw value (explicit cell allow); id is still covered
        # by the blanket requires_masking default.
        assert masked.rows == [["[REDACTED]", 100]]
        assert summary.masked_cells == 1

    def test_cell_policy_deny_nulls_cell_not_row(self):
        result = QueryResult(
            columns=["id", "salary"],
            rows=[[1, 100], [2, 200]],
            row_count=2,
            truncated=False,
            execution_time_ms=1,
            query_id=None,
        )
        policy = cell_policy(row_condition={"id": 2}, decision="deny")
        masked, summary = apply_result_masking(
            result,
            viewer=Viewer(user_id="u1"),
            tables=["orders"],
            gate=self._gate([policy]),
            directives={},
            mask_all_columns=False,
            column_mask_specs={},
        )
        assert masked.rows == [[1, 100], [2, None]]
        assert summary.suppressed_cells == 1

    def test_cell_policy_wins_over_column_mask(self):
        result = QueryResult(
            columns=["id", "salary"],
            rows=[[1, 100]],
            row_count=1,
            truncated=False,
            execution_time_ms=1,
            query_id=None,
        )
        policy = cell_policy(decision="allow")
        masked, _ = apply_result_masking(
            result,
            viewer=Viewer(user_id="u1"),
            tables=["orders"],
            gate=self._gate([policy]),
            directives={},
            mask_all_columns=False,
            column_mask_specs={"salary": MaskSpec("redact")},
        )
        assert masked.rows == [[1, 100]]


# ---------------------------------------------------------------------------
# Policy source fail-closed behaviour
# ---------------------------------------------------------------------------


class TestDjangoQueryPolicySource:
    @pytest.mark.parametrize(
        "method",
        [
            "row_security_policies",
            "security_policies",
            "column_mask_policies",
            "column_masks",
        ],
    )
    def test_store_failure_raises_policy_store_error(self, monkeypatch, method):
        from apps.governance import models as governance_models

        model_name = {
            "row_security_policies": "RowSecurityPolicy",
            "security_policies": "SecurityPolicy",
            "column_mask_policies": "ColumnMaskPolicy",
            "column_masks": "ColumnMask",
        }[method]

        class ExplodingManager:
            def filter(self, **kwargs):
                raise OSError("policy store down")

        monkeypatch.setattr(
            getattr(governance_models, model_name), "objects", ExplodingManager()
        )
        with pytest.raises(PolicyStoreError) as excinfo:
            getattr(DjangoQueryPolicySource(), method)("t1")
        assert isinstance(excinfo.value.__cause__, OSError)
