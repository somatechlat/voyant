"""Marking lattice API endpoints (ADR-006 · Phase 1.3)."""

from __future__ import annotations

from typing import Any

from ninja import Body
from ninja.errors import HttpError

from apps.core.api_utils import auth_guard
from apps.core.middleware import get_tenant_id
from apps.governance.api_base import governance_router
from apps.governance.marking_lattice import MarkingError, default_lattice
from apps.governance.markings_service import (
    MarkingDenied,
    MarkingWidening,
    apply_gate,
    attach_marking,
    declassify,
    delete_marking,
    gate_decision,
    join_derivation,
)
from apps.governance.models import Receipt  # noqa: F401  (kept for import parity)

__all__ = [
    "attach_marking_endpoint",
    "check_gate",
    "create_declassification_rule",
    "declassify_endpoint",
    "delete_marking_endpoint",
    "get_lattice",
    "join_endpoint",
    "list_marking_attachments",
    "list_rules",
]


def _actor(request) -> str:
    return getattr(request.auth, "user_id", None) or "unknown-principal"


def _realm(request) -> str:
    return getattr(request.auth, "realm", "")


@governance_router.get("/markings/lattice", auth=auth_guard)
def get_lattice(request):
    lattice = default_lattice()
    return {
        "levels": list(lattice.levels),
        "compartments": sorted(lattice.compartments),
        "least": lattice.least().as_dict(),
        "greatest": lattice.greatest().as_dict(),
    }


@governance_router.get("/markings/attachments", auth=auth_guard)
def list_marking_attachments(request, resource_type: str | None = None):
    from apps.governance.models_markings import MarkingAttachment

    tenant_id = get_tenant_id(request)
    qs = MarkingAttachment.objects.filter(tenant_id=tenant_id)
    if resource_type:
        qs = qs.filter(resource_type=resource_type)
    return [
        {
            "id": str(row.id),
            "resource_type": row.resource_type,
            "resource_id": row.resource_id,
            "level": row.level,
            "compartments": list(row.compartments or []),
            "updated_by": row.updated_by,
        }
        for row in qs[:500]
    ]


@governance_router.post("/markings/attachments", auth=auth_guard)
def attach_marking_endpoint(request, payload: dict[str, Any] = Body(...)):
    tenant_id = get_tenant_id(request)
    resource_type = str(payload.get("resource_type", ""))
    resource_id = str(payload.get("resource_id", ""))
    if not resource_type or not resource_id:
        raise HttpError(400, "resource_type and resource_id are required")
    try:
        row = attach_marking(
            tenant_id,
            resource_type=resource_type,
            resource_id=resource_id,
            level=str(payload.get("level", "")),
            compartments=payload.get("compartments") or [],
            actor=_actor(request),
            parent=payload.get("parent"),
        )
    except MarkingWidening as exc:
        raise HttpError(422, str(exc)) from exc
    except MarkingError as exc:
        raise HttpError(400, str(exc)) from exc
    return {
        "id": str(row.id),
        "resource_type": row.resource_type,
        "resource_id": row.resource_id,
        "level": row.level,
        "compartments": list(row.compartments or []),
        "status": "attached",
    }


@governance_router.delete("/markings/attachments", auth=auth_guard)
def delete_marking_endpoint(request, resource_type: str, resource_id: str):
    tenant_id = get_tenant_id(request)
    deleted = delete_marking(
        tenant_id, resource_type=resource_type, resource_id=resource_id, actor=_actor(request)
    )
    return {"deleted": deleted}


@governance_router.get("/markings/rules", auth=auth_guard)
def list_rules(request):
    from apps.governance.models_markings import DeclassificationRule

    tenant_id = get_tenant_id(request)
    return [
        {
            "id": str(rule.id),
            "name": rule.name,
            "from": {"level": rule.from_level, "compartments": list(rule.from_compartments or [])},
            "to": {"level": rule.to_level, "compartments": list(rule.to_compartments or [])},
            "roles": list(rule.roles or []),
            "reason_required": rule.reason_required,
            "audit_required": rule.audit_required,
            "active": rule.active,
        }
        for rule in DeclassificationRule.objects.filter(tenant_id=tenant_id)[:200]
    ]


@governance_router.post("/markings/rules", auth=auth_guard)
def create_declassification_rule(request, payload: dict[str, Any] = Body(...)):
    from apps.governance.models_markings import DeclassificationRule

    tenant_id = get_tenant_id(request)
    lattice = default_lattice()
    try:
        lattice.parse(str(payload.get("from_level", "")), payload.get("from_compartments") or [])
        lattice.parse(str(payload.get("to_level", "")), payload.get("to_compartments") or [])
    except MarkingError as exc:
        raise HttpError(400, str(exc)) from exc
    roles = list(payload.get("roles") or [])
    if not roles:
        raise HttpError(400, "roles are required on a declassification rule")
    rule = DeclassificationRule.objects.create(
        tenant_id=tenant_id,
        realm=_realm(request),
        name=str(payload.get("name", "")),
        from_level=str(payload["from_level"]),
        from_compartments=list(payload.get("from_compartments") or []),
        to_level=str(payload["to_level"]),
        to_compartments=list(payload.get("to_compartments") or []),
        roles=roles,
        reason_required=bool(payload.get("reason_required", True)),
        audit_required=bool(payload.get("audit_required", True)),
        active=bool(payload.get("active", True)),
    )
    return {"id": str(rule.id), "status": "created"}


@governance_router.post("/markings/declassify", auth=auth_guard)
def declassify_endpoint(request, payload: dict[str, Any] = Body(...)):
    tenant_id = get_tenant_id(request)
    roles = payload.get("roles")
    if roles is None:
        roles = list(getattr(request.auth, "roles", []) or [])
    try:
        row = declassify(
            tenant_id,
            rule_id=str(payload.get("rule_id", "")),
            resource_type=str(payload.get("resource_type", "")),
            resource_id=str(payload.get("resource_id", "")),
            actor=_actor(request),
            roles=roles,
            reason=str(payload.get("reason", "")),
            correlation_id=str(payload.get("correlation_id", "")),
            realm=_realm(request),
        )
    except MarkingDenied as exc:
        raise HttpError(403, f"{exc.code}: {exc} (receipt {exc.receipt_id})") from exc
    return {
        "resource_type": row.resource_type,
        "resource_id": row.resource_id,
        "level": row.level,
        "compartments": list(row.compartments or []),
        "status": "declassified",
    }


@governance_router.post("/markings/gate-check", auth=auth_guard)
def check_gate(request, payload: dict[str, Any] = Body(...)):
    tenant_id = get_tenant_id(request)
    lattice = default_lattice()
    try:
        marking = lattice.parse_dict(payload.get("marking") or {})
        allowed = gate_decision(
            tenant_id,
            gate=str(payload.get("gate", "rest")),
            marking=marking,
            roles=payload.get("roles") or [],
            actor=_actor(request),
            resource_type=str(payload.get("resource_type", "")),
            resource_id=str(payload.get("resource_id", "")),
            correlation_id=str(payload.get("correlation_id", "")),
        )
    except MarkingError as exc:
        raise HttpError(400, str(exc)) from exc
    except ValueError as exc:
        raise HttpError(400, str(exc)) from exc
    return {"allowed": allowed}


@governance_router.post("/markings/filter", auth=auth_guard)
def filter_gate(request, payload: dict[str, Any] = Body(...)):
    tenant_id = get_tenant_id(request)
    try:
        rows = apply_gate(
            tenant_id,
            gate=str(payload.get("gate", "rest")),
            records=payload.get("records") or [],
            roles=payload.get("roles") or [],
            actor=_actor(request),
            correlation_id=str(payload.get("correlation_id", "")),
            realm=_realm(request),
        )
    except (MarkingError, ValueError) as exc:
        raise HttpError(400, str(exc)) from exc
    return {"rows": rows}


@governance_router.post("/markings/join", auth=auth_guard)
def join_endpoint(request, payload: dict[str, Any] = Body(...)):
    tenant_id = get_tenant_id(request)
    lattice = default_lattice()
    scope_max = payload.get("scope_max")
    try:
        derived = join_derivation(
            tenant_id,
            inputs=payload.get("inputs") or [],
            scope_max=lattice.parse_dict(scope_max) if scope_max else None,
            actor=_actor(request),
            correlation_id=str(payload.get("correlation_id", "")),
            derivation_id=str(payload.get("derivation_id", "")),
        )
    except MarkingError as exc:
        raise HttpError(400, str(exc)) from exc
    return derived.as_dict()
