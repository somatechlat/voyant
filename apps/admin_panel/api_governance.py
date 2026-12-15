"""
Admin panel endpoints — governance & capsules.

Extracted from api.py (650-line structural split — definitions moved
byte-verbatim; only module-level glue differs).
"""

from __future__ import annotations

from ninja.errors import HttpError

from apps.admin_panel.api_base import admin_router
from apps.admin_panel.schemas import (
    CapsuleActionRequest,
    CapsuleListItem,
    ContractListItem,
    PolicyListItem,
    QuotaInfo,
)

# ── Governance ───────────────────────────────────────────────────────────────


@admin_router.get("/governance/policies", response=list[PolicyListItem])
def list_policies(request, tenant_id: str | None = None):
    """List all governance policies."""
    from apps.governance.models import Policy

    qs = Policy.objects.all()
    if tenant_id:
        qs = qs.filter(tenant_id=tenant_id)

    return [
        PolicyListItem(
            id=str(p.id),
            name=p.name,
            policy_type=p.policy_type,
            status=p.status,
            enforcement_level=p.enforcement_level,
            tenant_id=p.tenant_id,
            created_at=p.created_at.isoformat(),
        )
        for p in qs.order_by("-created_at")
    ]


@admin_router.get("/governance/contracts", response=list[ContractListItem])
def list_contracts(request, tenant_id: str | None = None):
    """List all data contracts."""
    from apps.governance.models import DataContract

    qs = DataContract.objects.all()
    if tenant_id:
        qs = qs.filter(tenant_id=tenant_id)

    return [
        ContractListItem(
            id=str(c.id),
            name=c.name,
            dataset_urn=c.dataset_urn,
            status=c.status,
            version=c.version,
            tenant_id=c.tenant_id,
            created_at=c.created_at.isoformat(),
        )
        for c in qs.order_by("-created_at")
    ]


@admin_router.get("/governance/quotas", response=list[QuotaInfo])
def list_quotas(request):
    """List quota usage for all tenants."""
    from apps.core.lib.tenant_quotas import (
        ResourceType,
        get_quota_manager,
        get_usage_stats,
    )

    manager = get_quota_manager()
    from apps.workflows.models import Job

    tenant_ids = list(Job.objects.values_list("tenant_id", flat=True).distinct()[:50])

    result = []
    for tid in tenant_ids:
        tier = manager.get_tenant_tier(tid)
        policy = manager.get_policy(tid)
        usage_map = {s.resource.value: s for s in get_usage_stats(tid)}

        jobs_limit = policy.get_limit(ResourceType.JOBS_PER_DAY)
        artifacts_limit = policy.get_limit(ResourceType.TOTAL_STORAGE_MB)
        sources_limit = policy.get_limit(ResourceType.WORKFLOWS_PER_DAY)

        class _DefaultUsage:
            current_usage = 0
        _default = _DefaultUsage()

        result.append(
            QuotaInfo(
                tenant_id=tid,
                tier=tier.value,
                jobs_today=int(
                    usage_map.get(
                        ResourceType.JOBS_PER_DAY.value,
                        _default,
                    ).current_usage  # type: ignore[attr-defined]
                ),
                jobs_limit=int(jobs_limit.limit) if jobs_limit else 0,
                artifacts_gb=round(
                    float(
                        usage_map.get(
                            ResourceType.TOTAL_STORAGE_MB.value,
                            _default,
                        ).current_usage  # type: ignore[attr-defined]
                    )
                    / 1024,
                    3,
                ),
                artifacts_limit_gb=(
                    round(float(artifacts_limit.limit) / 1024, 3)
                    if artifacts_limit
                    else 0
                ),
                sources_count=int(
                    usage_map.get(
                        ResourceType.WORKFLOWS_PER_DAY.value,
                        _default,
                    ).current_usage  # type: ignore[attr-defined]
                ),
                sources_limit=int(sources_limit.limit) if sources_limit else 0,
            )
        )

    return result


# ── Capsules ─────────────────────────────────────────────────────────────────


@admin_router.get("/capsules", response=list[CapsuleListItem])
def list_capsules(request, status: str | None = None):
    """List all capsules across tenants."""
    from apps.capsules.models import Capsule

    qs = Capsule.objects.all()
    if status:
        qs = qs.filter(status=status)

    return [
        CapsuleListItem(
            id=str(c.id),
            name=c.name,
            version=c.version,
            status=c.status,
            capsule_type=c.capsule_type,
            tenant_id=c.tenant_id,
            install_count=c.install_count,
            execution_count=c.execution_count,
            created_at=c.created_at.isoformat(),
        )
        for c in qs.order_by("-created_at")
    ]


@admin_router.post("/capsules/{capsule_id}/activate")
def activate_capsule(request, capsule_id: str):
    """Activate a certified capsule."""
    from apps.capsules.models import Capsule
    from apps.capsules.services.capsule_core import activate_capsule

    capsule = Capsule.objects.filter(id=capsule_id).first()
    if not capsule:
        raise HttpError(404, "Capsule not found")
    result = activate_capsule(capsule)
    return {"id": str(result.id), "status": result.status}


@admin_router.post("/capsules/{capsule_id}/suspend")
def suspend_capsule(request, capsule_id: str, payload: CapsuleActionRequest):
    """Suspend a capsule."""
    from apps.capsules.models import Capsule
    from apps.capsules.services.capsule_core import suspend_capsule

    capsule = Capsule.objects.filter(id=capsule_id).first()
    if not capsule:
        raise HttpError(404, "Capsule not found")
    result = suspend_capsule(capsule, payload.reason)
    return {"id": str(result.id), "status": result.status}


@admin_router.post("/capsules/{capsule_id}/archive")
def archive_capsule(request, capsule_id: str):
    """Archive a capsule."""
    from apps.capsules.models import Capsule
    from apps.capsules.services.capsule_core import archive_capsule

    capsule = Capsule.objects.filter(id=capsule_id).first()
    if not capsule:
        raise HttpError(404, "Capsule not found")
    result = archive_capsule(capsule)
    return {"id": str(result.id), "status": result.status}
