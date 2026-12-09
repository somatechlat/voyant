"""Column masking endpoints (GOV-F-004)."""

from __future__ import annotations

from typing import Any

from apps.core.api_utils import auth_guard
from apps.core.middleware import get_tenant_id
from apps.governance.api_base import governance_router
from apps.governance.schemas import ColumnMaskItem

# ---------------------------------------------------------------------------
# Column Masking (GOV-F-004)
# ---------------------------------------------------------------------------


@governance_router.get("/column-masks", auth=auth_guard)
def list_column_masks(request):
    """List all column masking policies."""
    from apps.governance.models import ColumnMaskPolicy

    tenant_id = get_tenant_id(request)
    masks = ColumnMaskPolicy.objects.filter(tenant_id=tenant_id, status="active")
    return [
        {
            "id": str(m.id),
            "name": m.name,
            "table_name": m.table_name,
            "column_name": m.column_name,
            "mask_type": m.mask_type,
            "mask_config": m.mask_config,
            "applies_to_roles": m.applies_to_roles,
            "exempt_roles": m.exempt_roles,
        }
        for m in masks
    ]


@governance_router.post("/column-masks", auth=auth_guard)
def create_column_mask(request, payload: dict[str, Any]):
    """Create a new column masking policy."""
    from apps.governance.models import ColumnMaskPolicy

    tenant_id = get_tenant_id(request)
    mask = ColumnMaskPolicy.objects.create(
        tenant_id=tenant_id,
        name=payload.get("name", ""),
        table_name=payload.get("table_name", ""),
        column_name=payload.get("column_name", ""),
        mask_type=payload.get("mask_type", "full"),
        mask_config=payload.get("mask_config", {}),
        applies_to_roles=payload.get("applies_to_roles", []),
        exempt_roles=payload.get("exempt_roles", []),
    )
    return {"id": str(mask.id), "name": mask.name, "status": "created"}


@governance_router.get("/masks", response=list[ColumnMaskItem], auth=auth_guard)
def list_masks(request):
    """List all column masking policies for the current tenant."""
    from apps.governance.models import ColumnMaskPolicy

    tenant_id = get_tenant_id(request)
    masks = ColumnMaskPolicy.objects.filter(tenant_id=tenant_id, status="active")
    return [
        ColumnMaskItem(
            id=str(m.id),
            name=m.name,
            table_name=m.table_name,
            column_name=m.column_name,
            mask_type=m.mask_type,
            mask_config=m.mask_config or {},
            applies_to_roles=m.applies_to_roles or [],
            exempt_roles=m.exempt_roles or [],
            status=m.status,
        )
        for m in masks
    ]
