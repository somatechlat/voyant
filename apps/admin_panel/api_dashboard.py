"""
Admin panel endpoints — dashboard & system overview.

Extracted from api.py (650-line structural split — definitions moved
byte-verbatim; only module-level glue differs).
"""

from __future__ import annotations

import time
from datetime import UTC, datetime

from apps.admin_panel.api_base import (
    _BOOT_TIME,
    _check_kafka,
    _check_milvus,
    _check_minio,
    _check_postgres,
    _check_redis,
    _check_temporal,
    _check_trino,
    _check_vault,
    admin_router,
)
from apps.admin_panel.schemas import DashboardStats, ServiceHealth, SystemOverview
from apps.core.config import get_settings
from apps.core.lib.circuit_breaker import _circuit_breakers

settings = get_settings()


# ── Dashboard ────────────────────────────────────────────────────────────────


@admin_router.get("/dashboard", response=SystemOverview)
def get_dashboard(request):
    """System overview with health, stats, and service status."""
    from apps.core.models import AuditLog
    from apps.discovery.models import Source
    from apps.workflows.models import Job

    # Job stats
    jobs = Job.objects.all()
    total = jobs.count()
    running = jobs.filter(status="running").count()
    queued = jobs.filter(status="queued").count()
    failed = jobs.filter(status="failed").count()
    completed = jobs.filter(status="completed").count()

    # Source stats
    sources = Source.objects.all()
    total_sources = sources.count()
    active_sources = sources.filter(status="connected").count()

    # Artifact count
    from apps.workflows.models import Artifact

    total_artifacts = Artifact.objects.count()

    # Capsule count
    from apps.capsules.models import Capsule

    total_capsules = Capsule.objects.count()

    # Tenant stats
    tenant_ids = set(Job.objects.values_list("tenant_id", flat=True).distinct())
    total_tenants = len(tenant_ids)
    day_ago = datetime.now(UTC)
    active_tenants = (
        Job.objects.filter(created_at__gte=day_ago)
        .values("tenant_id")
        .distinct()
        .count()
    )

    # Audit stats
    audit_24h = AuditLog.objects.filter(created_at__gte=day_ago).count()
    violations = AuditLog.objects.filter(
        created_at__gte=day_ago,
        action__contains="policy",
        outcome="denied",
    ).count()

    # Service health (map circuit breaker states to frontend-expected health status)
    _cb_state_to_status = {
        "closed": "healthy",
        "half_open": "degraded",
        "open": "down",
    }
    services = []
    for name, cb in _circuit_breakers.items():
        cb_state = cb.get_state().value
        services.append(
            ServiceHealth(
                name=name,
                status=_cb_state_to_status.get(cb_state, "unknown"),
                circuit_breaker_state=cb_state,
            )
        )

    # Infrastructure health
    infra_checks = {
        "postgres": _check_postgres,
        "redis": _check_redis,
        "vault": _check_vault,
        "temporal": _check_temporal,
        "minio": _check_minio,
        "kafka": _check_kafka,
        "milvus": _check_milvus,
        "trino": _check_trino,
    }
    for name, check_fn in infra_checks.items():
        try:
            ok, detail = check_fn()
            services.append(
                ServiceHealth(
                    name=name,
                    status="healthy" if ok else "down",
                    details=detail,
                )
            )
        except Exception as exc:
            services.append(
                ServiceHealth(
                    name=name,
                    status="down",
                    details=str(exc),
                )
            )

    return SystemOverview(
        version="3.0.0",
        env=settings.env,
        debug=settings.debug,
        uptime_seconds=int(time.time() - _BOOT_TIME),
        services=services,
        stats=DashboardStats(
            total_jobs=total,
            jobs_running=running,
            jobs_queued=queued,
            jobs_failed=failed,
            jobs_completed=completed,
            total_sources=total_sources,
            sources_active=active_sources,
            total_artifacts=total_artifacts,
            total_capsules=total_capsules,
            total_tenants=total_tenants,
            active_tenants=active_tenants,
            audit_events_24h=audit_24h,
            policy_violations_24h=violations,
        ),
    )
