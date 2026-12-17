"""Governed DuckDB query execution — RLS row filters + column masking.

The DuckDB twin of ``apps.core.lib.trino.TrinoClient.execute_with_governance``:
reads against the analytical DuckDB store are validated read-only, gated by the
AEGIS enforcement point (``apps.governance.enforcement``), narrowed by
row-level-security filters, and redacted by column masks before results leave
the engine.  This closes the DuckDB half of the RLS/masking gap (v4.1 deep-dive
Part C, C4/C6).

Enforcement order for :meth:`DuckDBGovernedClient.execute_with_governance`:

1. **SQL guard** — read-only denylist (same semantics as the Trino client; both
   are covered by parity tests so they cannot drift).
2. **Policy decision** — one audited AEGIS decision per referenced table via the
   enforcement gate, with the result columns supplied as column context.  DENY
   raises :class:`~apps.governance.enforcement.AccessDeniedError` before any row
   is returned.  MASK decisions carry per-column directives.
3. **RLS injection** — active ``RowSecurityPolicy`` / ``SecurityPolicy`` filters
   (``user_match`` / ``role_based`` / ``custom_sql``) are pushed into each
   referenced table source (``FROM orders`` becomes
   ``FROM (SELECT * FROM orders WHERE ...) AS orders``) so they see every
   column of the source table; a wrap-around ``WHERE`` on the projected result
   would fail whenever the filter column is not projected.
4. **Execution** — under the system row cap (a user ``LIMIT`` can never exceed it).
5. **Column masking** — per cell, most specific first: row-aware cell-security
   (the gate's cell policies, ``$viewer.*`` row conditions included) → gate
   directives (classification/cell) → ``ColumnMaskPolicy`` → ``ColumnMask`` →
   table-level ``requires_masking``.  DENY suppresses the cell (NULL); MASK
   applies the decision's spec through the single masking vocabulary
   (``apps.governance.masking``).  One structured audit record summarises the
   masking applied.

Fail-closed contract: identifiers are strictly validated (never silently
sanitised), unknown policy/mask kinds raise, the policy store raising
``PolicyStoreError`` aborts the query, and no policy grant means DENY.

Policy lookup is injected (``QueryPolicySource``) so the engine is unit-testable
against a real in-memory DuckDB without the ORM; the default source reads the
governance models.

GOV-F-003 / GOV-F-004 / GOV-F-006 / GOV-F-007
"""

from __future__ import annotations

import logging
import re
import time
from collections.abc import Callable, Mapping, Sequence
from typing import Any, Protocol

from apps.core.config import get_settings
from apps.core.lib.trino import QueryResult
from apps.governance.enforcement import (
    AccessAction,
    AccessRequest,
    AuditRecord,
    ColumnDirective,
    Effect,
    EnforcementGate,
    PolicyStoreError,
    ResourceRef,
    Viewer,
)
from apps.governance.result_masking import (
    MaskingSummary,
    apply_result_masking,
    select_active_column_masks,
)

logger = logging.getLogger(__name__)

__all__ = [
    "DjangoQueryPolicySource",
    "DuckDBGovernedClient",
    "MaskingSummary",
    "QueryPolicySource",
    "apply_result_masking",
    "apply_row_cap",
    "build_rls_filter_clause",
    "extract_table_references",
    "inject_row_filters",
    "select_active_column_masks",
    "validate_readonly_sql",
]

_ALLOWED_SQL_PREFIXES = ("SELECT", "WITH", "SHOW", "DESCRIBE", "EXPLAIN")

_FORBIDDEN_SQL_KEYWORDS = (
    "DROP ",
    "CREATE ",
    "ALTER ",
    "TRUNCATE ",
    "RENAME ",
    "DELETE ",
    "INSERT ",
    "UPDATE ",
    "MERGE ",
    "UPSERT ",
    "GRANT ",
    "REVOKE ",
    "SET ",
    "RESET ",
    "CALL ",
    "EXECUTE ",
    "PREPARE ",
    "DEALLOCATE ",
    "UNION ",
    "INTO OUTFILE",
    "INTO DUMPFILE",
    "LOAD_FILE(",
    "BENCHMARK(",
    "SLEEP(",
    "WAITFOR DELAY",
    "PG_SLEEP(",
    "DBMS_PIPE.RECEIVE_MESSAGE(",
)

_IDENTIFIER_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")

_SQL_NAME = r'(?:[A-Za-z_][A-Za-z0-9_]*|"[^"]+")'
_QUALIFIED_NAME = rf"{_SQL_NAME}(?:\.{_SQL_NAME})*"
#: Tokens that can follow a table reference without being an alias.
_FOLLOW_KEYWORDS = (
    "WHERE|JOIN|INNER|LEFT|RIGHT|FULL|CROSS|NATURAL|ON|USING|GROUP|ORDER|"
    "LIMIT|HAVING|WINDOW|QUALIFY|UNION|EXCEPT|INTERSECT|FETCH|OFFSET|"
    "ASOF|SEMI|ANTI|SET|SELECT|PIVOT|UNPIVOT|TABLESAMPLE"
)
#: ``FROM``/``JOIN`` table references with their optional alias.  One regex for
#: extraction and rewriting so the two can never disagree about which tokens
#: are table sources.
_TABLE_REF_RE = re.compile(
    rf"\b(?P<keyword>FROM|JOIN)\s+(?P<name>{_QUALIFIED_NAME})"
    rf"(?P<alias>\s+AS\s+(?P<alias_as>{_SQL_NAME})"
    rf"|\s+(?!(?:{_FOLLOW_KEYWORDS})\b)(?P<alias_bare>{_SQL_NAME}))?",
    re.IGNORECASE,
)


# ---------------------------------------------------------------------------
# SQL guard (twin of TrinoClient._validate_sql / _apply_limit)
# ---------------------------------------------------------------------------


def validate_readonly_sql(sql: str) -> None:
    """Reject anything that is not a single read-only statement.

    Mirrors ``TrinoClient._validate_sql`` (parity-tested): comment stripping
    before keyword checks, semicolons blocked except a single trailing one,
    prefix allowlist plus keyword denylist.
    """
    semicolon_body = sql.rstrip().rstrip(";")
    if ";" in semicolon_body:
        raise ValueError("Multi-statement queries are not allowed (semicolon detected).")

    stripped = re.sub(r"--[^\n]*", "", sql)
    stripped = re.sub(r"/\*.*?\*/", "", stripped, flags=re.DOTALL)
    sql_upper = stripped.strip().upper()

    if not sql_upper.startswith(_ALLOWED_SQL_PREFIXES):
        raise ValueError(
            "Invalid query type. Only SELECT, WITH, SHOW, DESCRIBE, and EXPLAIN are allowed."
        )

    for keyword in _FORBIDDEN_SQL_KEYWORDS:
        if keyword in sql_upper:
            raise ValueError(f"Forbidden SQL keyword detected: '{keyword.strip()}'")


def apply_row_cap(sql: str, limit: int) -> str:
    """Wrap *sql* so no user ``LIMIT`` can exceed the system cap."""
    stripped = re.sub(r"--[^\n]*", "", sql)
    stripped = re.sub(r"/\*.*?\*/", "", stripped, flags=re.DOTALL).strip()
    if stripped.upper().startswith(("SHOW", "DESCRIBE", "EXPLAIN")):
        return sql
    return f"SELECT * FROM ({sql}) AS _q LIMIT {limit}"


def extract_table_references(sql: str) -> list[str]:
    """Best-effort extraction of referenced table names (FROM/JOIN targets).

    Qualified names are reduced to their last part; comma-separated FROM lists
    are rejected by :func:`inject_row_filters` (see there) rather than parsed.
    """
    stripped = re.sub(r"--[^\n]*", "", sql)
    stripped = re.sub(r"/\*.*?\*/", "", stripped, flags=re.DOTALL)
    tables: list[str] = []
    for match in _TABLE_REF_RE.finditer(stripped):
        name = match.group("name")
        if name.upper() in ("AS", "SELECT", "VALUES", "DUAL"):
            continue
        tables.append(_bare_name(name))
    return sorted(set(tables))


def _bare_name(name: str) -> str:
    """Last part of a (possibly qualified) SQL name, quotes removed."""
    return name.split(".")[-1].strip('"')


def _validate_identifier(name: str, *, context: str) -> str:
    """Fail closed on any identifier that is not a plain SQL name."""
    if not _IDENTIFIER_RE.match(name):
        raise ValueError(
            f"Invalid identifier for {context}: {name!r}. "
            "Only alphanumeric characters and underscores are allowed."
        )
    return name


def _quote_literal(value: str) -> str:
    """Escape a string literal for safe SQL embedding."""
    return value.replace("'", "''")


# ---------------------------------------------------------------------------
# RLS row-filter injection (GOV-F-003 / GOV-F-006)
# ---------------------------------------------------------------------------


def _policy_applies(policy: Any, user_id: str, user_roles: Sequence[str]) -> bool:
    """True if the policy targets the current user/roles (mirrors the Trino path)."""
    applies_to_roles: list[str] = getattr(policy, "applies_to_roles", []) or []
    applies_to_users: list[str] = getattr(policy, "applies_to_users", []) or []

    if not applies_to_roles and not applies_to_users:
        return True

    if applies_to_users and user_id in applies_to_users:
        return True

    return bool(applies_to_roles) and any(r in applies_to_roles for r in user_roles)


def build_rls_filter_clause(policy: Any, user_id: str, user_roles: Sequence[str]) -> str:
    """Build the WHERE fragment for one ``RowSecurityPolicy``.

    Unlike the Trino helper this never sanitises identifiers by stripping
    characters: a malformed identifier raises instead of quietly producing a
    different filter.  An unknown or empty ``custom_sql`` policy raises too — a
    row filter that silently becomes "no filter" is an open door.
    """
    filter_type: str = getattr(policy, "filter_type", "") or ""
    config: dict[str, Any] = getattr(policy, "filter_config", {}) or {}

    if filter_type == "user_match":
        column = config.get("column") or getattr(policy, "column_name", None) or "tenant_id"
        safe_column = _validate_identifier(str(column), context="user_match filter")
        return f"{safe_column} = '{_quote_literal(user_id)}'"

    if filter_type == "role_based":
        column = config.get("column") or getattr(policy, "column_name", None) or "role"
        safe_column = _validate_identifier(str(column), context="role_based filter")
        role_map: dict[str, list[str]] = config.get("role_map", {}) or {}
        allowed_values: set[str] = set()
        for role in user_roles:
            values = role_map.get(role, [])
            if "*" in values:
                return ""  # policy explicitly unrestricted for this role
            for value in values:
                if not isinstance(value, str):
                    raise ValueError(
                        f"role_map values must be strings, got {value!r} in policy "
                        f"{getattr(policy, 'name', '?')!r}"
                    )
                allowed_values.add(value)
        if not allowed_values:
            return "1 = 0"  # no mapped role → deny all rows
        escaped = ", ".join(f"'{_quote_literal(v)}'" for v in sorted(allowed_values))
        return f"{safe_column} IN ({escaped})"

    if filter_type == "custom_sql":
        raw_sql = (getattr(policy, "custom_sql", "") or "").strip()
        if not raw_sql:
            raise ValueError(
                f"custom_sql policy {getattr(policy, 'name', '?')!r} has an empty filter; "
                "refusing to treat it as unrestricted."
            )
        return raw_sql

    raise ValueError(
        f"Unknown row-filter type {filter_type!r} in policy "
        f"{getattr(policy, 'name', '?')!r}; refusing to guess a filter."
    )


def _reject_comma_joins(sql: str, stripped: str) -> None:
    """Fail closed on comma-separated FROM lists.

    ``FROM a, b`` never surfaces ``b`` to ``FROM``/``JOIN`` tokenisation, so a
    row filter for ``b`` could not be placed — the query is rejected instead of
    silently running unfiltered.
    """
    for match in _TABLE_REF_RE.finditer(stripped):
        if stripped[match.end() :].lstrip().startswith(","):
            raise ValueError(
                "Comma-separated table references are not supported in the "
                f"governed path (near {match.group('name')!r}); use explicit JOINs."
            )
    if re.search(rf"\bFROM\s*\([\s\S]*?\)\s*,\s*{_SQL_NAME}", stripped):
        raise ValueError(
            "Comma-separated table references after a derived table are not "
            "supported in the governed path; use explicit JOINs."
        )


def _push_filters(sql: str, filters: Mapping[str, Sequence[str]]) -> str:
    """Rewrite each table source as a filtered subquery.

    The filter becomes ``FROM (SELECT * FROM <name> WHERE ...) AS <alias>`` so
    it sees every column of the source table (a wrap-around ``WHERE`` on the
    projected result would fail whenever the filter column is not projected).
    Explicit aliases are preserved; without one the bare table name is reused.
    """
    counts = dict.fromkeys(filters, 0)

    def replace(match: re.Match[str]) -> str:
        name = match.group("name")
        clauses = filters.get(_bare_name(name))
        if not clauses:
            return match.group(0)
        counts[_bare_name(name)] += 1
        combined = " AND ".join(f"({c})" for c in clauses)
        alias = match.group("alias_as") or match.group("alias_bare") or _bare_name(name)
        return f"{match.group('keyword')} (SELECT * FROM {name} WHERE {combined}) AS {alias}"

    rewritten = _TABLE_REF_RE.sub(replace, sql)
    missing = [name for name, count in counts.items() if count == 0]
    if missing:
        raise ValueError(f"row filters could not be placed for table(s): {missing}")
    return rewritten


def inject_row_filters(
    sql: str,
    row_policies: Sequence[Any],
    security_policies: Sequence[Any],
    user_id: str,
    user_roles: Sequence[str],
) -> str:
    """Return *sql* with every applicable RLS filter pushed into its tables.

    Filters attach to the source tables (``user_match`` / ``role_based`` /
    ``custom_sql`` and ``SecurityPolicy.filter_expression``), combined with AND
    per table and applied before projection — the semantics of engine-level
    row-level security.  Statements whose table layout cannot be rewritten
    safely (comma joins) raise instead of running unfiltered.
    """
    stripped = re.sub(r"--[^\n]*", "", sql)
    stripped = re.sub(r"/\*.*?\*/", "", stripped, flags=re.DOTALL)
    referenced = set(extract_table_references(sql))
    filters: dict[str, list[str]] = {}

    for policy in row_policies:
        table = _bare_name(str(policy.table_name))
        if table not in referenced:
            continue
        if not _policy_applies(policy, user_id, user_roles):
            continue
        clause = build_rls_filter_clause(policy, user_id, user_roles)
        if clause:
            filters.setdefault(table, []).append(clause)

    for policy in security_policies:
        table = _bare_name(str(policy.table_name))
        if policy.table_name != "*" and table not in referenced:
            continue
        policy_roles: list[str] = getattr(policy, "roles", []) or []
        if policy_roles and not any(r in policy_roles for r in user_roles):
            continue
        expression = (getattr(policy, "filter_expression", "") or "").strip()
        if not expression:
            raise ValueError(
                f"SecurityPolicy {getattr(policy, 'name', '?')!r} has an empty "
                "filter_expression; refusing to treat it as unrestricted."
            )
        targets = [table] if policy.table_name != "*" else sorted(referenced)
        for target in targets:
            filters.setdefault(target, []).append(expression)

    if not filters:
        return sql

    _reject_comma_joins(sql, stripped)
    return _push_filters(stripped, filters)


# Column masking is implemented in apps.governance.result_masking and
# re-exported here (see __all__) — one applicator shared by query engines.

# ---------------------------------------------------------------------------
# Policy lookup (injected; ORM-backed by default)
# ---------------------------------------------------------------------------


class QueryPolicySource(Protocol):
    """Where the query-layer RLS/masking policies come from."""

    def row_security_policies(self, tenant_id: str) -> Sequence[Any]: ...

    def security_policies(self, tenant_id: str) -> Sequence[Any]: ...

    def column_mask_policies(self, tenant_id: str) -> Sequence[Any]: ...

    def column_masks(self, tenant_id: str) -> Sequence[Any]: ...


class DjangoQueryPolicySource:
    """Reads the governance models.  Store failures raise — never "no policies"."""

    def _fetch(self, model_name: str, tenant_id: str) -> list[Any]:
        try:
            from apps.governance import models as governance_models

            model = getattr(governance_models, model_name)
            return list(model.objects.filter(tenant_id=tenant_id, status="active"))
        except Exception as exc:
            raise PolicyStoreError(
                f"governance policy store unavailable reading {model_name} for tenant {tenant_id!r}"
            ) from exc

    def row_security_policies(self, tenant_id: str) -> Sequence[Any]:
        return self._fetch("RowSecurityPolicy", tenant_id)

    def security_policies(self, tenant_id: str) -> Sequence[Any]:
        return self._fetch("SecurityPolicy", tenant_id)

    def column_mask_policies(self, tenant_id: str) -> Sequence[Any]:
        return self._fetch("ColumnMaskPolicy", tenant_id)

    def column_masks(self, tenant_id: str) -> Sequence[Any]:
        return self._fetch("ColumnMask", tenant_id)


# ---------------------------------------------------------------------------
# Governed DuckDB client
# ---------------------------------------------------------------------------


class DuckDBGovernedClient:
    """Validated, read-only, policy-gated DuckDB client.

    The caller owns the connection lifecycle (:meth:`close`).  An injected
    ``connection`` (e.g. ``duckdb.connect(":memory:")``) is used as-is and never
    closed by the client.

    ``gate_factory`` builds the per-query enforcement gate (one gate per query
    so decisions always see current policies).  It defaults to a logging-audit
    gate backed by :class:`DjangoQueryPolicySource` policies.
    """

    def __init__(
        self,
        db_path: str | None = None,
        *,
        connection: Any = None,
        policy_source: QueryPolicySource | None = None,
        gate_factory: Callable[[str], EnforcementGate] | None = None,
        audit_sink: Any = None,
        max_rows: int | None = None,
    ) -> None:
        self._db_path = db_path
        self._connection = connection
        self._owns_connection = connection is None
        self._policy_source = (
            policy_source if policy_source is not None else DjangoQueryPolicySource()
        )
        self._gate_factory = gate_factory
        self._audit_sink = audit_sink
        self._max_rows = max_rows

    # ------------------------------------------------------------------
    # Connection handling
    # ------------------------------------------------------------------

    def _get_connection(self) -> Any:
        if self._connection is None:
            import duckdb

            path = self._db_path or get_settings().duckdb_path
            self._connection = duckdb.connect(path)
            logger.info("DuckDB connection established: %s", path)
        return self._connection

    def close(self) -> None:
        """Close the connection if this client opened it."""
        if self._connection is not None and self._owns_connection:
            self._connection.close()
            self._connection = None
            logger.info("DuckDB connection closed.")

    def _row_cap(self) -> int:
        if self._max_rows is not None:
            return self._max_rows
        return get_settings().max_query_rows

    # ------------------------------------------------------------------
    # Execution
    # ------------------------------------------------------------------

    def execute(
        self,
        sql: str,
        limit: int | None = None,
        parameters: Sequence[Any] | Mapping[str, Any] | None = None,
    ) -> QueryResult:
        """Execute a validated read-only query under the system row cap."""
        start = time.time()
        cap = self._row_cap()
        limit = min(limit or cap, cap)

        validate_readonly_sql(sql)
        capped_sql = apply_row_cap(sql, limit)

        cursor = self._get_connection().execute(capped_sql, _duckdb_parameters(parameters))
        columns = [desc[0] for desc in cursor.description] if cursor.description else []
        rows = [list(row) for row in cursor.fetchall()]

        return QueryResult(
            columns=columns,
            rows=rows,
            row_count=len(rows),
            truncated=len(rows) >= limit,
            execution_time_ms=int((time.time() - start) * 1000),
            query_id=None,
        )

    def execute_with_governance(
        self,
        sql: str,
        *,
        tenant_id: str,
        viewer: Viewer,
        action: AccessAction = AccessAction.READ,
        required_permission: str | None = None,
        limit: int | None = None,
        parameters: Sequence[Any] | Mapping[str, Any] | None = None,
    ) -> QueryResult:
        """Execute *sql* under the full governance stack (see module docstring).

        Raises
        ------
        AccessDeniedError
            If the AEGIS gate denies the read (RBAC / ABAC / classification /
            cell security).
        PolicyStoreError
            If a policy store cannot be read (fail-closed).
        ValueError
            If the SQL or a policy definition is invalid.
        """
        validate_readonly_sql(sql)
        tables = extract_table_references(sql)
        gate = self._build_gate(tenant_id)

        directives: dict[str, ColumnDirective] = {}
        mask_all_columns = False
        if tables:
            columns = self._preview_columns(sql, parameters)
            for table in sorted(tables):
                decision = gate.check(
                    AccessRequest(
                        viewer=viewer,
                        resource=ResourceRef("table", table),
                        action=action,
                        required_permission=required_permission,
                        columns=columns,
                    )
                )
                mask_all_columns = mask_all_columns or decision.mask_all_columns
                _merge_directives(directives, decision.column_directives)

        effective_sql = inject_row_filters(
            sql,
            self._policy_source.row_security_policies(tenant_id),
            self._policy_source.security_policies(tenant_id),
            viewer.user_id,
            viewer.roles,
        )
        result = self.execute(effective_sql, limit=limit, parameters=parameters)

        masked, summary = apply_result_masking(
            result,
            viewer=viewer,
            tables=tables,
            gate=gate,
            directives=directives,
            mask_all_columns=mask_all_columns,
            column_mask_specs=select_active_column_masks(
                self._policy_source.column_mask_policies(tenant_id),
                self._policy_source.column_masks(tenant_id),
                tables,
                viewer.roles,
            ),
        )
        gate.emit(
            AuditRecord.create(
                actor=viewer.user_id,
                tenant_id=tenant_id,
                action="data.masking",
                resource_type="table",
                resource_id=", ".join(tables) or "unscoped",
                decision=(
                    Effect.MASK.value
                    if summary.masked_cells or summary.suppressed_cells
                    else Effect.ALLOW.value
                ),
                outcome="success",
                reasons=[summary.as_reason()],
            )
        )
        return masked

    # ------------------------------------------------------------------
    # Internals
    # ------------------------------------------------------------------

    def _build_gate(self, tenant_id: str) -> EnforcementGate:
        if self._gate_factory is not None:
            return self._gate_factory(tenant_id)
        return EnforcementGate(tenant_id=tenant_id, audit_sink=self._audit_sink)

    def _preview_columns(
        self,
        sql: str,
        parameters: Sequence[Any] | Mapping[str, Any] | None,
    ) -> tuple[str, ...]:
        """Result-column names via a zero-row execution of *sql* (schema only)."""
        cursor = self._get_connection().execute(
            f"SELECT * FROM ({sql}) AS _gov_cols LIMIT 0",
            _duckdb_parameters(parameters),
        )
        if not cursor.description:
            return ()
        return tuple(desc[0] for desc in cursor.description)


def _merge_directives(
    target: dict[str, ColumnDirective], directives: Sequence[ColumnDirective]
) -> None:
    """Merge per-table directives; DENY (suppression) is the most protective."""
    for directive in directives:
        current = target.get(directive.column)
        if current is None or (current.effect is Effect.MASK and directive.effect is Effect.DENY):
            target[directive.column] = directive


def _duckdb_parameters(
    parameters: Sequence[Any] | Mapping[str, Any] | None,
) -> Sequence[Any] | Mapping[str, Any]:
    """duckdb's execute() takes no parameters argument when none are supplied."""
    return parameters if parameters is not None else []
