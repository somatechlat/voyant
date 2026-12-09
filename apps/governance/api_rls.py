"""Row-Level Security endpoints (GOV-F-003)."""

from __future__ import annotations

from typing import Any

from apps.core.api_utils import auth_guard
from apps.core.middleware import get_tenant_id
from apps.governance.api_base import governance_router
from apps.governance.schemas import RLSCheckRequest, RLSCheckResponse, RLSPolicyItem

# ---------------------------------------------------------------------------
# Row-Level Security (GOV-F-003)
# ---------------------------------------------------------------------------


@governance_router.get("/row-security-policies", auth=auth_guard)
def list_row_security_policies(request):
    """List all row-level security policies."""
    from apps.governance.models import RowSecurityPolicy

    tenant_id = get_tenant_id(request)
    policies = RowSecurityPolicy.objects.filter(tenant_id=tenant_id, status="active")
    return [
        {
            "id": str(p.id),
            "name": p.name,
            "table_name": p.table_name,
            "column_name": p.column_name,
            "filter_type": p.filter_type,
            "filter_config": p.filter_config,
            "applies_to_roles": p.applies_to_roles,
            "status": p.status,
        }
        for p in policies
    ]


@governance_router.post("/row-security-policies", auth=auth_guard)
def create_row_security_policy(request, payload: dict[str, Any]):
    """Create a new row-level security policy."""
    from apps.governance.models import RowSecurityPolicy

    tenant_id = get_tenant_id(request)
    policy = RowSecurityPolicy.objects.create(
        tenant_id=tenant_id,
        name=payload.get("name", ""),
        table_name=payload.get("table_name", ""),
        column_name=payload.get("column_name", ""),
        filter_type=payload.get("filter_type", "user_match"),
        filter_config=payload.get("filter_config", {}),
        applies_to_roles=payload.get("applies_to_roles", []),
    )
    return {"id": str(policy.id), "name": policy.name, "status": "created"}


# ---------------------------------------------------------------------------
# RLS Check & Policies (GOV-F-003)
# ---------------------------------------------------------------------------


@governance_router.post("/rls/check", response=RLSCheckResponse, auth=auth_guard)
def rls_check(request, payload: RLSCheckRequest):
    """Check if a query is allowed under current RLS policies.

    Evaluates active ``RowSecurityPolicy`` entries for the tenant and returns
    whether the query would be allowed and what filters would be injected.
    """
    from apps.core.lib.trino import TrinoClient
    from apps.governance.models import RowSecurityPolicy

    tenant_id = get_tenant_id(request)
    policies = list(
        RowSecurityPolicy.objects.filter(tenant_id=tenant_id, status="active")
    )

    if not policies:
        return RLSCheckResponse(allowed=True, applied_policies=0)

    # Check which policies would apply
    referenced_tables = TrinoClient._extract_table_references(payload.sql)
    applied = 0
    filters: list[str] = []
    for p in policies:
        if p.table_name not in referenced_tables:
            continue
        if not TrinoClient._policy_applies(p, payload.user_id, payload.user_roles):
            continue
        clause = TrinoClient._build_filter_clause(
            p,
            tenant_id,
            payload.user_id,
            payload.user_roles,
        )
        if clause:
            applied += 1
            filters.append(f"{p.name}: {clause}")

    # Build the modified SQL with RLS filters (dry-run)
    modified_sql = None
    if applied > 0:
        # Simulate filter injection via a temp instance
        temp_client = TrinoClient.__new__(TrinoClient)
        modified_sql = temp_client._inject_rls_filters(
            payload.sql,
            tenant_id,
            payload.user_id,
            payload.user_roles,
            RowSecurityPolicy,
        )

    return RLSCheckResponse(
        allowed=True,
        applied_policies=applied,
        injected_filters=filters,
        modified_sql=modified_sql,
        reason=(
            f"{applied} RLS filter(s) would be applied"
            if applied
            else "No RLS filters apply"
        ),
    )


@governance_router.get("/rls/policies", response=list[RLSPolicyItem], auth=auth_guard)
def list_rls_policies(request):
    """List all row-level security policies for the current tenant."""
    from apps.governance.models import RowSecurityPolicy

    tenant_id = get_tenant_id(request)
    policies = RowSecurityPolicy.objects.filter(tenant_id=tenant_id, status="active")
    return [
        RLSPolicyItem(
            id=str(p.id),
            name=p.name,
            table_name=p.table_name,
            column_name=p.column_name or "",
            filter_type=p.filter_type,
            filter_config=p.filter_config or {},
            applies_to_roles=p.applies_to_roles or [],
            status=p.status,
        )
        for p in policies
    ]
