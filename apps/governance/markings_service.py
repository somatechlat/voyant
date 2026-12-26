"""Marking service: attach, propagation, clearance, declassification, gates.

One policy decision path answers identically at every gate (SQL, REST
serialization, GraphQL, MCP tools, search, LLM context, export). Every denial
and every declassification attempt writes an immutable audit record (the
``DeclassificationAudit`` row for declassification + the shared receipt ledger).

Fail-closed rules (ADR-006 · VOY-ARCH-LAW-00):
* an unknown level/compartment is a validation error (never defaulted);
* a narrowing override that widens is refused;
* undeclared inputs propagate to the scope-max marking and are audited;
* declassification needs an active rule, a matching source marking, a role
  held at call time, and (when required) a non-empty reason.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Any

from apps.governance.marking_lattice import Marking, MarkingError, default_lattice
from apps.governance.models_receipts import Receipt
from apps.governance.receipts import ReceiptLedger

__all__ = [
    "CLEARANCE_ROLES",
    "GATES",
    "MarkingDenied",
    "MarkingWidening",
    "apply_gate",
    "attach_marking",
    "clearance_from_roles",
    "declassify",
    "delete_marking",
    "effective_marking",
    "gate_decision",
    "join_derivation",
]

#: Role -> clearance (level, compartments) map. A principal gets the join of
#: the clearances of the roles it holds; unknown/missing roles grant nothing
#: (least clearance — never a guessed level).
CLEARANCE_ROLES: dict[str, tuple[str, tuple[str, ...]]] = {
    "unclassified-reader": ("UNCLASSIFIED", ()),
    "confidential-reader": ("CONFIDENTIAL", ()),
    "secret-reader": ("SECRET", ()),
    "eu-personal-reader": ("UNCLASSIFIED", ("EU-PERSONAL",)),
    "confidential-eu-reader": ("CONFIDENTIAL", ("EU-PERSONAL",)),
    "secret-eu-reader": ("SECRET", ("EU-PERSONAL",)),
}

#: Every read gate shares this one decision function (ADR-006 decision 6).
GATES = ("sql", "rest", "graphql", "mcp", "search", "llm", "export")


class MarkingDenied(Exception):
    """Access or declassification was denied (fail-closed, audited)."""

    def __init__(self, code: str, message: str, receipt_id: str = "", audit_id: str = ""):
        self.code = code
        self.receipt_id = receipt_id
        self.audit_id = audit_id
        super().__init__(message)


class MarkingWidening(MarkingError):
    """A narrowing override tried to widen an inherited marking."""


def _lattice():
    return default_lattice()


def _audit_denial(
    tenant_id: str,
    *,
    action: str,
    actor: str,
    details: dict[str, Any],
    resource_type: str,
    resource_id: str,
) -> str:
    receipt = ReceiptLedger.write(
        tenant_id,
        kind=Receipt.Kind.DENIAL,
        action=action,
        actor=actor or "unknown",
        actor_lane=Receipt.Lane.SYSTEM,
        resource_type=resource_type,
        resource_id=resource_id,
        outcome=Receipt.Outcome.DENIED,
        details=details,
        undo={"undoable": False},
    )
    return str(receipt.id)


def effective_marking(tenant_id: str, resource_type: str, resource_id: str) -> Marking:
    """The stored marking of a resource, or the lattice least marking."""
    from apps.governance.models_markings import MarkingAttachment

    row = MarkingAttachment.objects.filter(
        tenant_id=tenant_id, resource_type=resource_type, resource_id=str(resource_id)
    ).first()
    if row is None:
        return _lattice().least()
    try:
        return _lattice().parse(row.level, row.compartments)
    except MarkingError:
        # Unknown stored marking: refuse silently defaulting — fail closed as
        # the most restrictive marking so no gate ever treats it as open.
        return _lattice().greatest()


def attach_marking(
    tenant_id: str,
    *,
    resource_type: str,
    resource_id: str,
    level: str,
    compartments: Iterable[str] | None = None,
    actor: str = "system:marking-service",
    parent: Mapping[str, Any] | None = None,
) -> Any:
    """Attach or update a marking; property/instance overrides only narrow."""
    from apps.governance.models_markings import MarkingAttachment

    lattice = _lattice()
    try:
        marking = lattice.parse(level, compartments)
    except MarkingError as exc:
        raise MarkingError(str(exc)) from exc
    if resource_type in ("property", "object_instance") and parent is not None:
        try:
            inherited = lattice.parse_dict(dict(parent))
            lattice.validate_narrowing(inherited, marking)
        except MarkingError as exc:
            receipt_id = _audit_denial(
                tenant_id,
                action="marking.override_widen_denied",
                actor=actor,
                details={
                    "code": "widen_override",
                    "resource_type": resource_type,
                    "resource_id": str(resource_id),
                    "marking": marking.as_dict(),
                    "parent": dict(parent),
                    "message": str(exc),
                },
                resource_type="MarkingAttachment",
                resource_id=str(resource_id),
            )
            raise MarkingWidening(f"{exc} (denial receipt {receipt_id})") from exc
    row, created = MarkingAttachment.objects.update_or_create(
        tenant_id=tenant_id,
        resource_type=resource_type,
        resource_id=str(resource_id),
        defaults={
            "level": marking.level,
            "compartments": sorted(marking.compartments),
            "updated_by": actor,
        },
    )
    ReceiptLedger.write(
        tenant_id,
        kind=Receipt.Kind.MUTATION,
        action="marking.attached",
        actor=actor,
        actor_lane=Receipt.Lane.SYSTEM,
        resource_type="MarkingAttachment",
        resource_id=str(resource_id),
        outcome=Receipt.Outcome.SUCCESS,
        before=None if created else {"marking": parent},
        after={
            "resource_type": resource_type,
            "resource_id": str(resource_id),
            **marking.as_dict(),
        },
        details={"created": created},
        undo={"undoable": False},
    )
    return row


def delete_marking(
    tenant_id: str, *, resource_type: str, resource_id: str, actor: str = ""
) -> bool:
    from apps.governance.models_markings import MarkingAttachment

    deleted, _ = MarkingAttachment.objects.filter(
        tenant_id=tenant_id, resource_type=resource_type, resource_id=str(resource_id)
    ).delete()
    if deleted:
        ReceiptLedger.write(
            tenant_id,
            kind=Receipt.Kind.MUTATION,
            action="marking.detached",
            actor=actor,
            actor_lane=Receipt.Lane.SYSTEM,
            resource_type="MarkingAttachment",
            resource_id=str(resource_id),
            outcome=Receipt.Outcome.SUCCESS,
            before={"resource_type": resource_type},
            after=None,
            undo={"undoable": False},
        )
    return bool(deleted)


def join_derivation(
    tenant_id: str,
    *,
    inputs: Iterable[Marking | Mapping[str, Any] | None],
    scope_max: Marking | None = None,
    actor: str = "system:marking-service",
    correlation_id: str = "",
    derivation_id: str = "",
) -> Marking:
    """Derived marking = join of all inputs; undeclared input -> scope-max.

    ``None`` in ``inputs`` means an undeclared input consumed by the
    derivation: the result receives ``scope_max`` (default the lattice
    greatest marking) and the anomaly is receipted — fail-closed.
    """
    lattice = _lattice()
    scope = scope_max or lattice.greatest()
    parsed: list[Marking] = []
    undeclared = 0
    for item in inputs:
        if item is None:
            undeclared += 1
            parsed.append(scope)
        elif isinstance(item, Marking):
            parsed.append(item)
        else:
            parsed.append(lattice.parse_dict(dict(item)))
    result = lattice.join_all(parsed)
    if undeclared:
        receipt = ReceiptLedger.write(
            tenant_id,
            kind=Receipt.Kind.MUTATION,
            action="marking.undeclared_input",
            actor=actor,
            actor_lane=Receipt.Lane.SYSTEM,
            resource_type="MarkingDerivation",
            resource_id=derivation_id or correlation_id or "unknown",
            outcome=Receipt.Outcome.FAILURE,
            details={
                "undeclared_inputs": undeclared,
                "scope_max": scope.as_dict(),
                "derived_marking": result.as_dict(),
                "correlation_id": correlation_id,
            },
            undo={"undoable": False},
        )
        del receipt
    return result


def clearance_from_roles(roles: Iterable[str]) -> Marking:
    """Caller clearance = join of the clearances of the roles held."""
    lattice = _lattice()
    markings: list[Marking] = []
    for role in roles:
        spec = CLEARANCE_ROLES.get(role)
        if spec is not None:
            markings.append(lattice.parse(spec[0], spec[1]))
    return lattice.join_all(markings)


def gate_decision(
    tenant_id: str,
    *,
    gate: str,
    marking: Marking,
    roles: Iterable[str],
    actor: str = "",
    resource_type: str = "",
    resource_id: str = "",
    correlation_id: str = "",
) -> bool:
    """One shared decision for every gate; denials write a denial receipt."""
    if gate not in GATES:
        raise ValueError(f"unknown gate {gate!r}")
    clearance = clearance_from_roles(roles)
    if _lattice().allows(clearance, marking):
        return True
    _audit_denial(
        tenant_id,
        action="marking.access_denied",
        actor=actor,
        details={
            "code": "missing_clearance",
            "gate": gate,
            "marking": marking.as_dict(),
            "clearance": clearance.as_dict(),
            "correlation_id": correlation_id,
            "message": "access denied: caller clearance does not dominate the marking",
        },
        resource_type=resource_type or "MarkingGate",
        resource_id=resource_id or gate,
    )
    return False


def apply_gate(
    tenant_id: str,
    *,
    gate: str,
    records: Iterable[Mapping[str, Any]],
    roles: Iterable[str],
    actor: str = "",
    correlation_id: str = "",
) -> list[dict[str, Any]]:
    """Filter rows carrying a ``marking`` dict through the shared decision."""
    lattice = _lattice()
    allowed: list[dict[str, Any]] = []
    for record in records:
        raw = record.get("marking") or {}
        marking = lattice.parse_dict(dict(raw))
        if gate_decision(
            tenant_id,
            gate=gate,
            marking=marking,
            roles=roles,
            actor=actor,
            resource_type=str(record.get("resource_type", "")),
            resource_id=str(record.get("resource_id", "")),
            correlation_id=correlation_id,
        ):
            allowed.append({k: v for k, v in record.items() if k != "marking"})
    return allowed


def declassify(
    tenant_id: str,
    *,
    rule_id: str,
    resource_type: str,
    resource_id: str,
    actor: str,
    roles: Iterable[str],
    reason: str = "",
    correlation_id: str = "",
    realm: str = "",
) -> Any:
    """Lower one artifact's marking under an explicit rule; audit every attempt."""
    from apps.governance.models_markings import (
        DeclassificationAudit,
        DeclassificationRule,
        MarkingAttachment,
    )

    lattice = _lattice()
    role_set = set(roles)
    current = effective_marking(tenant_id, resource_type, resource_id)
    rule = DeclassificationRule.objects.filter(id=rule_id, tenant_id=tenant_id).first()

    code = ""
    message = ""
    if rule is None or not rule.active:
        code, message = "rule_not_found", f"declassification rule {rule_id} is not active"
    else:
        try:
            source = lattice.parse(rule.from_level, rule.from_compartments)
            target = lattice.parse(rule.to_level, rule.to_compartments)
        except MarkingError as exc:
            code, message = "invalid_rule", str(exc)
        else:
            if code == "":
                if current != source:
                    code, message = (
                        "source_mismatch",
                        f"artifact marking {current.as_dict()} does not match rule from "
                        f"{source.as_dict()}",
                    )
                elif not (role_set & set(rule.roles or [])):
                    code, message = (
                        "role_required",
                        f"declassification requires one of roles {sorted(rule.roles or [])}",
                    )
                elif rule.reason_required and not (reason or "").strip():
                    code, message = "reason_required", "declassification requires a reason"

    if code:
        audit = DeclassificationAudit.objects.create(
            tenant_id=tenant_id,
            realm=(rule.realm if rule is not None else realm),
            rule_id=str(rule.id) if rule is not None else "",
            resource_type=resource_type,
            resource_id=str(resource_id),
            actor=actor,
            actor_roles=sorted(role_set),
            reason=reason,
            before=current.as_dict(),
            after={},
            correlation_id=correlation_id,
            decision=DeclassificationAudit.Decision.DENIED,
            code=code,
        )
        receipt = ReceiptLedger.write(
            tenant_id,
            kind=Receipt.Kind.DENIAL,
            action="marking.declassification_denied",
            actor=actor,
            actor_lane=Receipt.Lane.USER,
            resource_type="MarkingAttachment",
            resource_id=str(resource_id),
            outcome=Receipt.Outcome.DENIED,
            details={
                "code": code,
                "message": message,
                "rule_id": str(rule.id) if rule is not None else "",
                "correlation_id": correlation_id,
                "audit_id": str(audit.id),
            },
            undo={"undoable": False},
        )
        raise MarkingDenied(code, message, receipt_id=str(receipt.id), audit_id=str(audit.id))

    row, _ = MarkingAttachment.objects.update_or_create(
        tenant_id=tenant_id,
        resource_type=resource_type,
        resource_id=str(resource_id),
        defaults={
            "level": target.level,
            "compartments": sorted(target.compartments),
            "updated_by": actor,
        },
    )
    audit = DeclassificationAudit.objects.create(
        tenant_id=tenant_id,
        realm=(rule.realm if rule is not None else realm),
        rule_id=str(rule.id),
        resource_type=resource_type,
        resource_id=str(resource_id),
        actor=actor,
        actor_roles=sorted(role_set),
        reason=reason,
        before=current.as_dict(),
        after=target.as_dict(),
        correlation_id=correlation_id,
        decision=DeclassificationAudit.Decision.GRANTED,
        code="granted",
    )
    ReceiptLedger.write(
        tenant_id,
        kind=Receipt.Kind.MUTATION,
        action="marking.declassified",
        actor=actor,
        actor_lane=Receipt.Lane.USER,
        resource_type="MarkingAttachment",
        resource_id=str(resource_id),
        outcome=Receipt.Outcome.SUCCESS,
        before=current.as_dict(),
        after=target.as_dict(),
        details={
            "rule_id": str(rule.id),
            "reason": reason,
            "correlation_id": correlation_id,
            "audit_id": str(audit.id),
        },
        undo={"undoable": False},
    )
    return row
