"""Data classification endpoints (GOV-F-005)."""

from __future__ import annotations

from typing import Any

from apps.core.api_utils import auth_guard
from apps.core.middleware import get_tenant_id
from apps.governance.api_base import governance_router

# ---------------------------------------------------------------------------
# Data Classification (GOV-F-005)
# ---------------------------------------------------------------------------


@governance_router.get("/classifications", auth=auth_guard)
def list_classifications(request):
    """List all data classifications."""
    from apps.governance.models import DataClassification

    tenant_id = get_tenant_id(request)
    classifications = DataClassification.objects.filter(tenant_id=tenant_id)
    return [
        {
            "id": str(c.id),
            "name": c.name,
            "level": c.level,
            "target_type": c.target_type,
            "target_name": c.target_name,
            "requires_encryption": c.requires_encryption,
            "requires_masking": c.requires_masking,
            "retention_days": c.retention_days,
        }
        for c in classifications
    ]


@governance_router.post("/classifications", auth=auth_guard)
def create_classification(request, payload: dict[str, Any]):
    """Create a new data classification tag."""
    from apps.governance.models import DataClassification

    tenant_id = get_tenant_id(request)
    classification = DataClassification.objects.create(
        tenant_id=tenant_id,
        name=payload.get("name", ""),
        level=payload.get("level", "internal"),
        target_type=payload.get("target_type", "table"),
        target_name=payload.get("target_name", ""),
        requires_encryption=payload.get("requires_encryption", False),
        requires_masking=payload.get("requires_masking", False),
        retention_days=payload.get("retention_days"),
    )
    return {
        "id": str(classification.id),
        "name": classification.name,
        "status": "created",
    }
