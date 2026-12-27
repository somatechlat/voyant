"""Export access-control API endpoints (Phase 1.6 · VOY-F-086)."""

from __future__ import annotations

from typing import Any

from ninja import Body
from ninja.errors import HttpError

from apps.core.api_utils import auth_guard
from apps.core.middleware import get_tenant_id
from apps.governance.api_base import governance_router
from apps.governance.export_service import (
    ExportDenied,
    ExportNotFound,
    ExportRefused,
    create_export,
    read_derived_artifact,
    read_export_artifact,
    register_derived_artifact,
    reimport_export,
    serialize_artifact,
)

__all__ = [
    "create_export_endpoint",
    "get_derived_artifact",
    "get_export_artifact",
    "register_derived_artifact_endpoint",
    "reimport_export_endpoint",
]


def _principal(request) -> tuple[list[str], str]:
    auth = getattr(request, "auth", None)
    return list(getattr(auth, "roles", None) or []), str(getattr(auth, "user_id", "") or "")


def _handle(exc: Exception) -> HttpError:
    if isinstance(exc, ExportNotFound):
        return HttpError(404, f"{exc.code}: {exc}")
    if isinstance(exc, ExportDenied):
        return HttpError(403, f"{exc.code}: {exc}")
    if isinstance(exc, ExportRefused):
        return HttpError(400, f"{exc.code}: {exc}")
    return HttpError(500, str(exc))


@governance_router.post("/exports", auth=auth_guard)
def create_export_endpoint(request, payload: dict[str, Any] = Body(...)):
    tenant_id = get_tenant_id(request)
    roles, actor = _principal(request)
    rows = payload.get("rows")
    if not isinstance(rows, list) or not all(isinstance(row, dict) for row in rows):
        raise HttpError(400, "rows must be a list of objects")
    columns = payload.get("columns") or []
    if not isinstance(columns, list):
        raise HttpError(400, "columns must be a list")
    try:
        artifact = create_export(
            tenant_id,
            table_name=str(payload.get("table_name", "")),
            columns=[str(col) for col in columns],
            rows=rows,
            actor=actor,
            roles=roles,
            format=str(payload.get("format", "json")),
            source_resource_type=str(payload.get("source_resource_type", "table")),
            source_resource_id=str(payload.get("source_resource_id", "")),
        )
    except (ExportDenied, ExportNotFound, ExportRefused) as exc:
        raise _handle(exc) from exc
    return serialize_artifact(artifact, include_content=True)


@governance_router.post("/exports/reimport", auth=auth_guard)
def reimport_export_endpoint(request, payload: dict[str, Any] = Body(...)):
    tenant_id = get_tenant_id(request)
    roles, actor = _principal(request)
    content = payload.get("content")
    if not isinstance(content, str) or not content:
        raise HttpError(400, "content is required")
    try:
        artifact, rows = reimport_export(
            tenant_id,
            content=content,
            format=str(payload.get("format", "json")),
            actor=actor,
            roles=roles,
        )
    except (ExportDenied, ExportNotFound, ExportRefused) as exc:
        raise _handle(exc) from exc
    body = serialize_artifact(artifact)
    body["rows"] = rows
    return body


@governance_router.get("/exports/{export_id}", auth=auth_guard)
def get_export_artifact(request, export_id: str):
    tenant_id = get_tenant_id(request)
    roles, actor = _principal(request)
    try:
        artifact = read_export_artifact(tenant_id, export_id, actor=actor, roles=roles)
    except (ExportDenied, ExportNotFound, ExportRefused) as exc:
        raise _handle(exc) from exc
    return serialize_artifact(artifact, include_content=True)


@governance_router.post("/derived-artifacts", auth=auth_guard)
def register_derived_artifact_endpoint(request, payload: dict[str, Any] = Body(...)):
    tenant_id = get_tenant_id(request)
    roles, actor = _principal(request)
    try:
        artifact = register_derived_artifact(
            tenant_id,
            artifact_kind=str(payload.get("artifact_kind", "")),
            name=str(payload.get("name", "")),
            source_resource_type=str(payload.get("source_resource_type", "")),
            source_resource_id=str(payload.get("source_resource_id", "")),
            content=str(payload.get("content", "")),
            actor=actor,
            roles=roles,
        )
    except (ExportDenied, ExportNotFound, ExportRefused) as exc:
        raise _handle(exc) from exc
    return serialize_artifact(artifact)


@governance_router.get("/derived-artifacts/{artifact_id}", auth=auth_guard)
def get_derived_artifact(request, artifact_id: str):
    tenant_id = get_tenant_id(request)
    roles, actor = _principal(request)
    try:
        artifact = read_derived_artifact(tenant_id, artifact_id, actor=actor, roles=roles)
    except (ExportDenied, ExportNotFound, ExportRefused) as exc:
        raise _handle(exc) from exc
    return serialize_artifact(artifact, include_content=True)
