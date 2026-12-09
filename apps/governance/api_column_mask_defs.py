"""ColumnMask CRUD endpoints (GOV-F-007)."""

from __future__ import annotations

from ninja.errors import HttpError

from apps.core.api_utils import auth_guard
from apps.core.middleware import get_tenant_id
from apps.governance.api_base import governance_router
from apps.governance.schemas import (
    ColumnMaskCreateRequest,
    ColumnMaskDefItem,
    ColumnMaskUpdateRequest,
)

# ---------------------------------------------------------------------------
# ColumnMask CRUD (GOV-F-007)
# ---------------------------------------------------------------------------


@governance_router.get(
    "/column-mask-defs",
    response=list[ColumnMaskDefItem],
    auth=auth_guard,
)
def list_column_mask_defs(request):
    """List all ColumnMask entries for the current tenant."""
    from apps.governance.models import ColumnMask

    tenant_id = get_tenant_id(request)
    masks = ColumnMask.objects.filter(tenant_id=tenant_id)
    return [
        ColumnMaskDefItem(
            id=str(m.id),
            name=m.name,
            description=m.description,
            status=m.status,
            table_name=m.table_name,
            column_name=m.column_name,
            mask_type=m.mask_type,
            mask_config=m.mask_config or {},
            roles=m.roles or [],
            exempt_roles=m.exempt_roles or [],
        )
        for m in masks
    ]


@governance_router.post(
    "/column-mask-defs",
    response=ColumnMaskDefItem,
    auth=auth_guard,
)
def create_column_mask_def(request, payload: ColumnMaskCreateRequest):
    """Create a new ColumnMask."""
    from apps.governance.models import ColumnMask

    tenant_id = get_tenant_id(request)
    mask = ColumnMask.objects.create(
        tenant_id=tenant_id,
        name=payload.name,
        description=payload.description,
        table_name=payload.table_name,
        column_name=payload.column_name,
        mask_type=payload.mask_type,
        mask_config=payload.mask_config,
        roles=payload.roles,
        exempt_roles=payload.exempt_roles,
        status=payload.status,
    )
    return ColumnMaskDefItem(
        id=str(mask.id),
        name=mask.name,
        description=mask.description,
        status=mask.status,
        table_name=mask.table_name,
        column_name=mask.column_name,
        mask_type=mask.mask_type,
        mask_config=mask.mask_config or {},
        roles=mask.roles or [],
        exempt_roles=mask.exempt_roles or [],
    )


@governance_router.get(
    "/column-mask-defs/{mask_id}",
    response=ColumnMaskDefItem,
    auth=auth_guard,
)
def get_column_mask_def(request, mask_id: str):
    """Retrieve a single ColumnMask by ID."""
    from apps.governance.models import ColumnMask

    tenant_id = get_tenant_id(request)
    try:
        m = ColumnMask.objects.get(id=mask_id, tenant_id=tenant_id)
    except ColumnMask.DoesNotExist:
        raise HttpError(404, "Column mask not found")
    return ColumnMaskDefItem(
        id=str(m.id),
        name=m.name,
        description=m.description,
        status=m.status,
        table_name=m.table_name,
        column_name=m.column_name,
        mask_type=m.mask_type,
        mask_config=m.mask_config or {},
        roles=m.roles or [],
        exempt_roles=m.exempt_roles or [],
    )


@governance_router.put(
    "/column-mask-defs/{mask_id}",
    response=ColumnMaskDefItem,
    auth=auth_guard,
)
def update_column_mask_def(request, mask_id: str, payload: ColumnMaskUpdateRequest):
    """Update a ColumnMask."""
    from apps.governance.models import ColumnMask

    tenant_id = get_tenant_id(request)
    try:
        mask = ColumnMask.objects.get(id=mask_id, tenant_id=tenant_id)
    except ColumnMask.DoesNotExist:
        raise HttpError(404, "Column mask not found")

    update_fields = payload.dict(exclude_unset=True)
    for field_name, value in update_fields.items():
        setattr(mask, field_name, value)
    mask.save()

    return ColumnMaskDefItem(
        id=str(mask.id),
        name=mask.name,
        description=mask.description,
        status=mask.status,
        table_name=mask.table_name,
        column_name=mask.column_name,
        mask_type=mask.mask_type,
        mask_config=mask.mask_config or {},
        roles=mask.roles or [],
        exempt_roles=mask.exempt_roles or [],
    )


@governance_router.delete(
    "/column-mask-defs/{mask_id}",
    response=dict[str, str],
    auth=auth_guard,
)
def delete_column_mask_def(request, mask_id: str):
    """Delete a ColumnMask."""
    from apps.governance.models import ColumnMask

    tenant_id = get_tenant_id(request)
    try:
        mask = ColumnMask.objects.get(id=mask_id, tenant_id=tenant_id)
    except ColumnMask.DoesNotExist:
        raise HttpError(404, "Column mask not found")
    mask.delete()
    return {"id": mask_id, "status": "deleted"}
