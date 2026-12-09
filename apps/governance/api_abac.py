"""ABAC policy endpoints (GOV-F-012)."""

from __future__ import annotations

from ninja.errors import HttpError

from apps.core.api_utils import auth_guard
from apps.core.middleware import get_tenant_id
from apps.governance.api_base import governance_router
from apps.governance.schemas import (
    ABACEvaluateRequest,
    ABACEvaluateResponse,
    ABACPolicyCreateRequest,
    ABACPolicyItem,
    ABACPolicyUpdateRequest,
)

# ---------------------------------------------------------------------------
# ABAC Policies (GOV-F-012)
# ---------------------------------------------------------------------------


def _abac_policy_to_item(p) -> ABACPolicyItem:
    return ABACPolicyItem(
        id=str(p.id),
        name=p.name,
        description=p.description,
        status=p.status,
        subject_attributes=p.subject_attributes or {},
        resource_attributes=p.resource_attributes or {},
        environment_attributes=p.environment_attributes or {},
        decision=p.decision,
        priority=p.priority,
    )


@governance_router.get(
    "/abac-policies",
    response=list[ABACPolicyItem],
    auth=auth_guard,
)
def list_abac_policies(request):
    """List all ABAC policies for the current tenant."""
    from apps.governance.abac import ABACPolicy

    tenant_id = get_tenant_id(request)
    policies = ABACPolicy.objects.filter(tenant_id=tenant_id)
    return [_abac_policy_to_item(p) for p in policies]


@governance_router.post(
    "/abac-policies",
    response=ABACPolicyItem,
    auth=auth_guard,
)
def create_abac_policy(request, payload: ABACPolicyCreateRequest):
    """Create a new ABAC policy."""
    from apps.governance.abac import ABACPolicy

    tenant_id = get_tenant_id(request)
    policy = ABACPolicy.objects.create(
        tenant_id=tenant_id,
        name=payload.name,
        description=payload.description,
        subject_attributes=payload.subject_attributes,
        resource_attributes=payload.resource_attributes,
        environment_attributes=payload.environment_attributes,
        decision=payload.decision,
        priority=payload.priority,
        status=payload.status,
    )
    return _abac_policy_to_item(policy)


@governance_router.get(
    "/abac-policies/{policy_id}",
    response=ABACPolicyItem,
    auth=auth_guard,
)
def get_abac_policy(request, policy_id: str):
    """Retrieve a single ABAC policy by ID."""
    from apps.governance.abac import ABACPolicy

    tenant_id = get_tenant_id(request)
    try:
        p = ABACPolicy.objects.get(id=policy_id, tenant_id=tenant_id)
    except ABACPolicy.DoesNotExist:
        raise HttpError(404, "ABAC policy not found")
    return _abac_policy_to_item(p)


@governance_router.put(
    "/abac-policies/{policy_id}",
    response=ABACPolicyItem,
    auth=auth_guard,
)
def update_abac_policy(request, policy_id: str, payload: ABACPolicyUpdateRequest):
    """Update an ABAC policy."""
    from apps.governance.abac import ABACPolicy

    tenant_id = get_tenant_id(request)
    try:
        policy = ABACPolicy.objects.get(id=policy_id, tenant_id=tenant_id)
    except ABACPolicy.DoesNotExist:
        raise HttpError(404, "ABAC policy not found")

    for field_name, value in payload.dict(exclude_unset=True).items():
        setattr(policy, field_name, value)
    policy.save()
    return _abac_policy_to_item(policy)


@governance_router.delete(
    "/abac-policies/{policy_id}",
    response=dict[str, str],
    auth=auth_guard,
)
def delete_abac_policy(request, policy_id: str):
    """Delete an ABAC policy."""
    from apps.governance.abac import ABACPolicy

    tenant_id = get_tenant_id(request)
    try:
        policy = ABACPolicy.objects.get(id=policy_id, tenant_id=tenant_id)
    except ABACPolicy.DoesNotExist:
        raise HttpError(404, "ABAC policy not found")
    policy.delete()
    return {"id": policy_id, "status": "deleted"}


@governance_router.post(
    "/abac/evaluate",
    response=ABACEvaluateResponse,
    auth=auth_guard,
)
def abac_evaluate(request, payload: ABACEvaluateRequest):
    """Evaluate ABAC policies against a request context.

    Uses deny-overrides combining algorithm: any matching DENY policy
    produces a final DENY, regardless of ALLOW policies.
    """
    from apps.governance.abac import evaluate_abac

    tenant_id = get_tenant_id(request)
    decision = evaluate_abac(
        tenant_id=tenant_id,
        subject=payload.subject,
        resource=payload.resource,
        environment=payload.environment,
    )
    return ABACEvaluateResponse(
        decision=decision.value,
        subject=payload.subject,
        resource=payload.resource,
    )
