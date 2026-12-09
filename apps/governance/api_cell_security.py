"""Cell-level security endpoints (GOV-F-011)."""

from __future__ import annotations

from ninja.errors import HttpError

from apps.core.api_utils import auth_guard
from apps.core.middleware import get_tenant_id
from apps.governance.api_base import governance_router
from apps.governance.schemas import (
    CellAccessCheckRequest,
    CellAccessCheckResponse,
    CellSecurityPolicyCreateRequest,
    CellSecurityPolicyItem,
    CellSecurityPolicyUpdateRequest,
)

# ---------------------------------------------------------------------------
# Cell-Level Security (GOV-F-011)
# ---------------------------------------------------------------------------


def _cell_policy_to_item(p) -> CellSecurityPolicyItem:
    return CellSecurityPolicyItem(
        id=str(p.id),
        name=p.name,
        description=p.description,
        status=p.status,
        table_name=p.table_name,
        column_name=p.column_name,
        row_condition=p.row_condition or {},
        viewer_condition=p.viewer_condition or {},
        decision=p.decision,
        mask_value=p.mask_value,
        priority=p.priority,
    )


@governance_router.get(
    "/cell-security-policies",
    response=list[CellSecurityPolicyItem],
    auth=auth_guard,
)
def list_cell_security_policies(request):
    """List all cell-level security policies for the current tenant."""
    from apps.governance.cell_security import CellSecurityPolicy

    tenant_id = get_tenant_id(request)
    policies = CellSecurityPolicy.objects.filter(tenant_id=tenant_id)
    return [_cell_policy_to_item(p) for p in policies]


@governance_router.post(
    "/cell-security-policies",
    response=CellSecurityPolicyItem,
    auth=auth_guard,
)
def create_cell_security_policy(request, payload: CellSecurityPolicyCreateRequest):
    """Create a new cell-level security policy."""
    from apps.governance.cell_security import CellSecurityPolicy

    tenant_id = get_tenant_id(request)
    policy = CellSecurityPolicy.objects.create(
        tenant_id=tenant_id,
        name=payload.name,
        description=payload.description,
        table_name=payload.table_name,
        column_name=payload.column_name,
        row_condition=payload.row_condition,
        viewer_condition=payload.viewer_condition,
        decision=payload.decision,
        mask_value=payload.mask_value,
        priority=payload.priority,
        status=payload.status,
    )
    return _cell_policy_to_item(policy)


@governance_router.get(
    "/cell-security-policies/{policy_id}",
    response=CellSecurityPolicyItem,
    auth=auth_guard,
)
def get_cell_security_policy(request, policy_id: str):
    """Retrieve a single cell-level security policy by ID."""
    from apps.governance.cell_security import CellSecurityPolicy

    tenant_id = get_tenant_id(request)
    try:
        p = CellSecurityPolicy.objects.get(id=policy_id, tenant_id=tenant_id)
    except CellSecurityPolicy.DoesNotExist:
        raise HttpError(404, "Cell security policy not found")
    return _cell_policy_to_item(p)


@governance_router.put(
    "/cell-security-policies/{policy_id}",
    response=CellSecurityPolicyItem,
    auth=auth_guard,
)
def update_cell_security_policy(
    request, policy_id: str, payload: CellSecurityPolicyUpdateRequest
):
    """Update a cell-level security policy."""
    from apps.governance.cell_security import CellSecurityPolicy

    tenant_id = get_tenant_id(request)
    try:
        policy = CellSecurityPolicy.objects.get(id=policy_id, tenant_id=tenant_id)
    except CellSecurityPolicy.DoesNotExist:
        raise HttpError(404, "Cell security policy not found")

    for field_name, value in payload.dict(exclude_unset=True).items():
        setattr(policy, field_name, value)
    policy.save()
    return _cell_policy_to_item(policy)


@governance_router.delete(
    "/cell-security-policies/{policy_id}",
    response=dict[str, str],
    auth=auth_guard,
)
def delete_cell_security_policy(request, policy_id: str):
    """Delete a cell-level security policy."""
    from apps.governance.cell_security import CellSecurityPolicy

    tenant_id = get_tenant_id(request)
    try:
        policy = CellSecurityPolicy.objects.get(id=policy_id, tenant_id=tenant_id)
    except CellSecurityPolicy.DoesNotExist:
        raise HttpError(404, "Cell security policy not found")
    policy.delete()
    return {"id": policy_id, "status": "deleted"}


@governance_router.post(
    "/cell-security/check",
    response=CellAccessCheckResponse,
    auth=auth_guard,
)
def cell_access_check(request, payload: CellAccessCheckRequest):
    """Evaluate cell-level access for a specific table/column/row combination."""
    from apps.governance.cell_security import CellAccessDecision, CellSecurityEngine

    tenant_id = get_tenant_id(request)
    engine = CellSecurityEngine(tenant_id=tenant_id)
    decision = engine.evaluate_cell_access(
        user=payload.user_attributes,
        table=payload.table_name,
        column=payload.column_name,
        row_data=payload.row_data,
    )

    matching_policy = None
    if decision != CellAccessDecision.ALLOW:
        from apps.governance.cell_security import CellSecurityPolicy

        policy = CellSecurityPolicy.objects.filter(
            table_name=payload.table_name,
            column_name=payload.column_name,
            status="active",
            tenant_id=tenant_id,
        ).first()
        if policy:
            matching_policy = policy.name

    return CellAccessCheckResponse(
        decision=decision.value,
        policy_name=matching_policy,
        table_name=payload.table_name,
        column_name=payload.column_name,
    )
