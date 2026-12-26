"""Flow YAML versioning for compiled Kestra flows (Phase 1.2 slice 6).

Every engine sync records the compiled flow YAML when its content or its
enabled/published flags change. Versions are append-only rows keyed
``(schedule, seq)``; ``published`` is True only for the version materialized
by the human-approved enable grant (publish stays human-only).

No secrets: the flow YAML carries only the Kestra secret NAME, never a value.
"""

from __future__ import annotations

import hashlib
from typing import Any

from django.db import IntegrityError, transaction

__all__ = ["record_flow_version"]


def record_flow_version(
    schedule: Any,
    *,
    yaml_source: str,
    namespace: str,
    flow_id: str,
    kestra_revision: int | None,
    enabled: bool,
    published: bool,
    actor: str = "",
    approval_request_id: str = "",
) -> Any | None:
    """Append a flow version row when the compiled artifact changed.

    Returns the new ``ScheduleFlowVersion`` row, or ``None`` when the latest
    row already carries the same YAML hash and flags (a no-op re-sync never
    creates noise versions).
    """
    from apps.scraper.models import ScheduleFlowVersion

    digest = hashlib.sha256(yaml_source.encode("utf-8")).hexdigest()
    for attempt in range(2):
        try:
            with transaction.atomic():
                latest = (
                    ScheduleFlowVersion.objects.filter(schedule=schedule).order_by("-seq").first()
                )
                if (
                    latest is not None
                    and latest.sha256 == digest
                    and latest.enabled == enabled
                    and latest.published == published
                ):
                    return None
                seq = 1 if latest is None else latest.seq + 1
                return ScheduleFlowVersion.objects.create(
                    schedule=schedule,
                    tenant_id=schedule.tenant_id,
                    realm=schedule.realm,
                    namespace=namespace,
                    flow_id=flow_id,
                    seq=seq,
                    kestra_revision=kestra_revision,
                    yaml=yaml_source,
                    sha256=digest,
                    enabled=enabled,
                    published=published,
                    actor=actor,
                    approval_request_id=approval_request_id,
                )
        except IntegrityError:
            if attempt == 1:
                raise
    return None
