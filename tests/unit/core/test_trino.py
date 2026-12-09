"""
Unit tests for apps.core.lib.trino — SQL validation.

Real TrinoClient validation logic. No Trino server needed for validation.
"""

from types import SimpleNamespace

import pytest

from apps.core.lib.trino import QueryResult, TrinoClient


@pytest.fixture
def trino():
    client = TrinoClient.__new__(TrinoClient)
    return client


class TestSQLValidation:
    def test_select_allowed(self, trino):
        trino._validate_sql("SELECT 1 AS x")

    def test_with_cte_allowed(self, trino):
        trino._validate_sql("WITH t AS (SELECT 1) SELECT * FROM t")

    def test_show_allowed(self, trino):
        trino._validate_sql("SHOW TABLES")

    def test_describe_allowed(self, trino):
        trino._validate_sql("DESCRIBE orders")

    def test_explain_allowed(self, trino):
        trino._validate_sql("EXPLAIN SELECT 1")

    def test_lowercase_select_allowed(self, trino):
        trino._validate_sql("select id from users")

    def test_mixed_case_allowed(self, trino):
        trino._validate_sql("SeLeCt * FROM users")

    def test_insert_blocked(self, trino):
        with pytest.raises(ValueError, match="Invalid query type"):
            trino._validate_sql("INSERT INTO t VALUES (1)")

    def test_delete_blocked(self, trino):
        with pytest.raises(ValueError, match="Invalid query type"):
            trino._validate_sql("DELETE FROM t WHERE id = 1")

    def test_drop_blocked(self, trino):
        with pytest.raises(ValueError, match="Invalid query type"):
            trino._validate_sql("DROP TABLE t")

    def test_update_blocked(self, trino):
        with pytest.raises(ValueError, match="Invalid query type"):
            trino._validate_sql("UPDATE t SET a = 1")

    def test_truncate_blocked(self, trino):
        with pytest.raises(ValueError, match="Invalid query type"):
            trino._validate_sql("TRUNCATE TABLE t")

    def test_create_table_blocked(self, trino):
        with pytest.raises(ValueError, match="Invalid query type"):
            trino._validate_sql("CREATE TABLE t (id INT)")

    def test_grant_blocked(self, trino):
        with pytest.raises(ValueError, match="Invalid query type"):
            trino._validate_sql("GRANT ALL ON t TO user")

    def test_revoke_blocked(self, trino):
        with pytest.raises(ValueError, match="Invalid query type"):
            trino._validate_sql("REVOKE ALL ON t FROM user")

    def test_empty_query_blocked(self, trino):
        with pytest.raises(ValueError):
            trino._validate_sql("")

    def test_whitespace_only_blocked(self, trino):
        with pytest.raises(ValueError):
            trino._validate_sql("   ")


class TestQueryResult:
    def test_query_result_dataclass(self):
        result = QueryResult(
            columns=["id", "name"],
            rows=[[1, "a"], [2, "b"]],
            row_count=2,
            truncated=False,
            execution_time_ms=15,
            query_id="q-123",
        )
        assert result.row_count == 2
        assert result.columns == ["id", "name"]
        assert result.truncated is False


class TestApplyLimit:
    """The system row cap must be authoritative (GOV row cap)."""

    def test_wraps_query_without_limit(self, trino):
        out = trino._apply_limit("SELECT * FROM t", 100)
        assert out == "SELECT * FROM (SELECT * FROM t) AS _q LIMIT 100"

    def test_user_limit_cannot_defeat_cap(self, trino):
        out = trino._apply_limit("SELECT * FROM t LIMIT 999999999", 100)
        assert out == (
            "SELECT * FROM (SELECT * FROM t LIMIT 999999999) AS _q LIMIT 100"
        )

    def test_commented_limit_cannot_defeat_cap(self, trino):
        out = trino._apply_limit("SELECT * FROM t -- LIMIT 5", 100)
        assert out.endswith("LIMIT 100")

    def test_metadata_statements_pass_through(self, trino):
        for stmt in ("SHOW TABLES FROM s", "DESCRIBE t", "EXPLAIN SELECT 1"):
            assert trino._apply_limit(stmt, 100) == stmt


class _StubPolicyManager:
    def __init__(self, policies):
        self._policies = policies
        self.last_filter = None

    def filter(self, **kwargs):
        self.last_filter = kwargs
        return list(self._policies)


class _StubPolicyModel:
    """Stand-in for a governance policy model (no DB needed)."""

    def __init__(self, policies):
        self.objects = _StubPolicyManager(policies)


def _policy(**overrides):
    base = dict(
        table_name="orders",
        filter_type="user_match",
        filter_config={"column": "customer_id"},
        column_name=None,
        custom_sql="",
        applies_to_roles=[],
        applies_to_users=[],
    )
    base.update(overrides)
    return SimpleNamespace(**base)


def _mask(**overrides):
    base = dict(
        column_name="email",
        mask_type="redact",
        mask_config={},
        exempt_roles=[],
        applies_to_roles=[],
    )
    base.update(overrides)
    return SimpleNamespace(**base)


class TestRlsFilterInjection:
    """Row-level security filters must be injected into user SQL (GOV-F-003)."""

    def test_user_match_filter_is_injected(self, trino):
        model = _StubPolicyModel([_policy()])
        out = trino._inject_rls_filters(
            "SELECT * FROM orders", "t1", "u1", [], model
        )
        assert out == (
            "SELECT * FROM (SELECT * FROM orders) AS _rls_base "
            "WHERE (customer_id = 'u1')"
        )

    def test_unrelated_table_not_injected(self, trino):
        model = _StubPolicyModel([_policy(table_name="other")])
        out = trino._inject_rls_filters(
            "SELECT * FROM orders", "t1", "u1", [], model
        )
        assert out == "SELECT * FROM orders"

    def test_policy_for_other_user_not_applied(self, trino):
        model = _StubPolicyModel([_policy(applies_to_users=["u2"])])
        out = trino._inject_rls_filters(
            "SELECT * FROM orders", "t1", "u1", [], model
        )
        assert out == "SELECT * FROM orders"

    def test_role_based_deny_all_when_role_unmapped(self, trino):
        model = _StubPolicyModel(
            [
                _policy(
                    filter_type="role_based",
                    filter_config={"column": "region", "role_map": {"ops": ["*"]}},
                )
            ]
        )
        out = trino._inject_rls_filters(
            "SELECT * FROM orders", "t1", "u1", ["analyst"], model
        )
        assert "WHERE (1 = 0)" in out

    def test_custom_sql_filter_is_injected(self, trino):
        model = _StubPolicyModel(
            [_policy(filter_type="custom_sql", custom_sql="region = 'us'")]
        )
        out = trino._inject_rls_filters(
            "SELECT * FROM orders", "t1", "u1", [], model
        )
        assert "WHERE (region = 'us')" in out


class TestColumnMasking:
    """Column masking must be applied to result sets (GOV-F-004)."""

    def _result(self):
        return QueryResult(
            columns=["id", "email"],
            rows=[[1, "a@b.c"], [2, "d@e.f"]],
            row_count=2,
            truncated=False,
            execution_time_ms=1,
        )

    def test_mask_applied_to_result_column(self, trino):
        model = _StubPolicyModel([_mask()])
        out = trino._apply_column_masks(self._result(), "t1", [], model)
        assert out.rows == [[1, "[REDACTED]"], [2, "[REDACTED]"]]

    def test_exempt_roles_skip_mask(self, trino):
        model = _StubPolicyModel([_mask(exempt_roles=["admin"])])
        out = trino._apply_column_masks(self._result(), "t1", ["admin"], model)
        assert out.rows == [[1, "a@b.c"], [2, "d@e.f"]]

    def test_hash_mask_is_deterministic(self, trino):
        model = _StubPolicyModel([_mask(mask_type="hash")])
        out = trino._apply_column_masks(self._result(), "t1", [], model)
        masked = out.rows[0][1]
        assert masked != "a@b.c"
        assert len(masked) == 16
        # Same input value always yields the same hash
        out2 = trino._apply_column_masks(self._result(), "t1", [], model)
        assert out2.rows[0][1] == masked
