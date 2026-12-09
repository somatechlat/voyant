"""SecurityPolicy CRUD endpoints (GOV-F-006)."""

from __future__ import annotations

from ninja.errors import HttpError

from apps.core.api_utils import auth_guard
from apps.core.middleware import get_tenant_id
from apps.governance.api_base import governance_router
from apps.governance.schemas import (
    SecurityPolicyCreateRequest,
    SecurityPolicyItem,
    SecurityPolicyUpdateRequest,
)

# ---------------------------------------------------------------------------
# SecurityPolicy CRUD (GOV-F-006)
# ---------------------------------------------------------------------------


@governance_router.get(
    "/security-policies",
    response=list[SecurityPolicyItem],
    auth=auth_guard,
)
def list_security_policies(request):
    """List all SecurityPolicy entries for the current tenant."""
    from apps.governance.models import SecurityPolicy

    tenant_id = get_tenant_id(request)
    policies = SecurityPolicy.objects.filter(tenant_id=tenant_id)
    return [
        SecurityPolicyItem(
            id=str(p.id),
            name=p.name,
            description=p.description,
            status=p.status,
            table_name=p.table_name,
            column_name=p.column_name or "",
            filter_expression=p.filter_expression,
            roles=p.roles or [],
        )
        for p in policies
    ]


@governance_router.post(
    "/security-policies",
    response=SecurityPolicyItem,
    auth=auth_guard,
)
def create_security_policy(request, payload: SecurityPolicyCreateRequest):
    """Create a new SecurityPolicy."""
    from apps.governance.models import SecurityPolicy

    tenant_id = get_tenant_id(request)
    policy = SecurityPolicy.objects.create(
        tenant_id=tenant_id,
        name=payload.name,
        description=payload.description,
        table_name=payload.table_name,
        column_name=payload.column_name,
        filter_expression=payload.filter_expression,
        roles=payload.roles,
        status=payload.status,
    )
    return SecurityPolicyItem(
        id=str(policy.id),
        name=policy.name,
        description=policy.description,
        status=policy.status,
        table_name=policy.table_name,
        column_name=policy.column_name or "",
        filter_expression=policy.filter_expression,
        roles=policy.roles or [],
    )


@governance_router.get(
    "/security-policies/{policy_id}",
    response=SecurityPolicyItem,
    auth=auth_guard,
)
def get_security_policy(request, policy_id: str):
    """Retrieve a single SecurityPolicy by ID."""
    from apps.governance.models import SecurityPolicy

    tenant_id = get_tenant_id(request)
    try:
        p = SecurityPolicy.objects.get(id=policy_id, tenant_id=tenant_id)
    except SecurityPolicy.DoesNotExist:
        raise HttpError(404, "Security policy not found")
    return SecurityPolicyItem(
        id=str(p.id),
        name=p.name,
        description=p.description,
        status=p.status,
        table_name=p.table_name,
        column_name=p.column_name or "",
        filter_expression=p.filter_expression,
        roles=p.roles or [],
    )


@governance_router.put(
    "/security-policies/{policy_id}",
    response=SecurityPolicyItem,
    auth=auth_guard,
)
def update_security_policy(
    request, policy_id: str, payload: SecurityPolicyUpdateRequest
):
    """Update a SecurityPolicy."""
    from apps.governance.models import SecurityPolicy

    tenant_id = get_tenant_id(request)
    try:
        policy = SecurityPolicy.objects.get(id=policy_id, tenant_id=tenant_id)
    except SecurityPolicy.DoesNotExist:
        raise HttpError(404, "Security policy not found")

    update_fields = payload.dict(exclude_unset=True)
    for field_name, value in update_fields.items():
        setattr(policy, field_name, value)
    policy.save()

    return SecurityPolicyItem(
        id=str(policy.id),
        name=policy.name,
        description=policy.description,
        status=policy.status,
        table_name=policy.table_name,
        column_name=policy.column_name or "",
        filter_expression=policy.filter_expression,
        roles=policy.roles or [],
    )


@governance_router.delete(
    "/security-policies/{policy_id}",
    response=dict[str, str],
    auth=auth_guard,
)
def delete_security_policy(request, policy_id: str):
    """Delete a SecurityPolicy."""
    from apps.governance.models import SecurityPolicy

    tenant_id = get_tenant_id(request)
    try:
        policy = SecurityPolicy.objects.get(id=policy_id, tenant_id=tenant_id)
    except SecurityPolicy.DoesNotExist:
        raise HttpError(404, "Security policy not found")
    policy.delete()
    return {"id": policy_id, "status": "deleted"}
