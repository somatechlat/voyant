"""Caller identity and attempt-audit layer of the MCP gateway (auth/audit surface).

Extracted from :mod:`apps.mcp.gateway` (house ≤650 rule; the split is a pure
code move — behavior unchanged, zero call-site changes: ``gateway`` re-exports
every name here). This module holds the *who and what was recorded* half of
the gateway contract:

* **Typed errors** — :class:`CallerResolutionError` (identity fail-closed) and
  :class:`UnknownToolError` (catalog miss).
* **Caller identity** — the explicit, auditable :class:`Caller` and the
  fail-closed :func:`resolve_caller` (never anonymous-allow).
* **Attempt audit** — one immutable ``AuditLog`` row per attempt
  (:func:`_record_attempt`, the ``DjangoAuditSink`` pattern), the distinct
  policy-gap case (:func:`_record_policy_gap`) and unresolved identities
  (:func:`audit_unresolved_identity`).
* **Lineage emission** — the one edge per call
  (:func:`_emit_invocation_lineage`, ``apps.lineage.emitter.emit_edge``).

The invoke/tool-call machinery stays in :mod:`apps.mcp.gateway`, which builds
on these primitives.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

from apps.core.models import AuditLog
from apps.core.security.auth import User
from apps.governance.enforcement import CLASSIFICATION_RANKS, AccessDecision, Viewer
from apps.lineage.emitter import emit_edge
from apps.lineage.urns import NodeSpec
from apps.mcp.discovery import TOOL_RESOURCE_TYPE, tool_required_permission

__all__ = [
    "IDENTITY_AUDIT_ACTION",
    "INVOKE_AUDIT_ACTION",
    "POLICY_GAP_AUDIT_ACTION",
    "Caller",
    "CallerResolutionError",
    "UnknownToolError",
    "audit_unresolved_identity",
    "resolve_caller",
]

INVOKE_AUDIT_ACTION = "mcp.tool.invoke"
POLICY_GAP_AUDIT_ACTION = "mcp.tool.policy_unresolvable"
IDENTITY_AUDIT_ACTION = "mcp.gateway.identity_unresolved"

#: Lineage node identifiers must be path-safe (``apps.lineage.urns``); the exact
#: identity is preserved on the node (``name`` / metadata) — only the URN token
#: is transliterated.
_URN_UNSAFE_RE = re.compile(r"[^A-Za-z0-9._:-]")
_URN_MAX_IDENTIFIER = 400


class CallerResolutionError(PermissionError):
    """The caller's identity could not be resolved — denied, never anonymous."""


class UnknownToolError(LookupError):
    """The requested tool is not registered in the MCP catalog."""


# ---------------------------------------------------------------------------
# Caller identity
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Caller:
    """An explicit, auditable caller identity for one gateway surface.

    ``permissions`` use the AEGIS/auth vocabulary (``execute:tool:<name>``,
    wildcard ``*``); ``markings`` are the CBAC classification levels the caller
    holds, ranked for ABAC conditions via the gate's ``CLASSIFICATION_RANKS``.
    Empty subject or tenant is rejected: an unauditable identity must not exist.
    """

    tenant_id: str
    subject: str
    #: The caller's STATED realm claim (VOY-ARCH-LAW-00: never invented).
    #: Honest empty at construction; ``invoke_tool`` refuses a blank realm
    #: BEFORE dispatch (fail-closed, pre-execution) and ``resolve_caller``
    #: only ever produces a caller carrying the verified realm claim.
    realm: str = ""
    roles: tuple[str, ...] = ()
    permissions: tuple[str, ...] = ()
    markings: tuple[str, ...] = ()
    session_id: str = ""

    def __post_init__(self) -> None:
        if not self.subject:
            raise ValueError("Caller subject is required: an empty identity cannot be audited.")
        if not self.tenant_id:
            raise ValueError("Caller tenant_id is required: gateway calls must be tenant-scoped.")
        if not isinstance(self.markings, tuple):
            object.__setattr__(self, "markings", tuple(self.markings))
        if not isinstance(self.roles, tuple):
            object.__setattr__(self, "roles", tuple(self.roles))
        if not isinstance(self.permissions, tuple):
            object.__setattr__(self, "permissions", tuple(self.permissions))

    @property
    def session_key(self) -> str:
        """Lineage session identity: explicit session id, else the subject."""
        return self.session_id or self.subject

    @property
    def clearance_level(self) -> int:
        """Highest lattice rank of the held markings (``-1`` when none/unknown).

        Uses the gate's ``CLASSIFICATION_RANKS``; unknown markings never rank up
        (fail-closed, mirroring the CBAC clearance check)."""
        return max((CLASSIFICATION_RANKS.get(mark, -1) for mark in self.markings), default=-1)

    def marking_context(self) -> dict[str, Any]:
        """Audit payload: what the caller's marks/roles were at decision time."""
        return {
            "markings": list(self.markings),
            "clearance_level": self.clearance_level,
            "roles": list(self.roles),
        }

    def to_viewer(self) -> Viewer:
        """Map to the AEGIS ``Viewer`` (subject/action/resource gate input)."""
        return Viewer(
            user_id=self.subject,
            roles=self.roles,
            permissions=self.permissions,
            clearances=self.markings,
            attributes={
                "tenant_id": self.tenant_id,
                "markings": list(self.markings),
                "session_id": self.session_id,
                "clearance_level": self.clearance_level,
            },
        )


def resolve_caller(
    request: Any, auth: Any, *, markings: tuple[str, ...] = (), session_id: str = ""
) -> Caller:
    """Build the :class:`Caller` from the request/auth context (fail-closed).

    ``auth`` is the identity the Ninja auth layer resolved (``request.auth`` —
    the ``apps.core.security.auth.User`` shape); ``request`` supplies the
    ``X-Tenant-ID`` header convention.  Cross-tenant identities (authenticated
    tenant disagreeing with the stated tenant) are refused.
    """
    if not isinstance(auth, User):
        raise CallerResolutionError(
            "no authenticated identity: the MCP gateway never resolves an anonymous caller"
        )
    headers = getattr(request, "headers", None)
    tenant_id = (headers.get("X-Tenant-ID") or "").strip() if headers is not None else ""
    if not tenant_id:
        raise CallerResolutionError(
            "X-Tenant-ID header is required to scope every MCP gateway call"
        )
    if auth.tenant_id and auth.tenant_id != tenant_id:
        raise CallerResolutionError(
            f"cross-tenant identity: authenticated tenant {auth.tenant_id!r} does not match "
            f"X-Tenant-ID {tenant_id!r}"
        )
    if not auth.user_id:
        raise CallerResolutionError("authenticated identity has no subject claim")
    realm = (getattr(auth, "realm", "") or "").strip()
    if not realm:
        # VOY-ARCH-LAW-00: the realm claim is part of the verified identity.
        # A token with no resolvable realm never reaches the gateway — a realm
        # is never invented and lineage/audit facts are never keyed to an
        # unclaimed realm.
        raise CallerResolutionError(
            "authenticated identity has no realm claim: MCP gateway calls must be realm-scoped"
        )
    return Caller(
        tenant_id=tenant_id,
        subject=auth.user_id,
        realm=realm,
        roles=tuple(auth.roles),
        permissions=tuple(auth.permissions),
        markings=tuple(markings),
        session_id=session_id,
    )


# ---------------------------------------------------------------------------
# Audit trail (the apps.governance.enforcement_audit DjangoAuditSink pattern)
# ---------------------------------------------------------------------------


def _record_attempt(
    caller: Caller,
    *,
    tool_name: str,
    action: str,
    status: str,
    outcome: str,
    required_permission: str,
    reasons: tuple[str, ...],
    policy_refs: tuple[str, ...] = (),
    decision: AccessDecision | None = None,
    error: dict[str, str] | None = None,
) -> AuditLog:
    """Write one immutable, tenant-scoped attempt record and return the row."""
    details: dict[str, Any] = {
        "tool": tool_name,
        "status": status,
        "required_permission": required_permission,
        "reasons": list(reasons),
        "policy_refs": list(policy_refs),
        "marking_context": caller.marking_context(),
        "session": caller.session_key,
    }
    if decision is not None and decision.audit is not None:
        details["decision"] = decision.audit.to_dict()
    if error is not None:
        details["error"] = error
    return AuditLog.objects.create(
        actor=caller.subject,
        action=action,
        resource_type=TOOL_RESOURCE_TYPE,
        resource_id=tool_name,
        outcome=outcome,
        details=details,
        tenant_id=caller.tenant_id,
    )


def _record_policy_gap(caller: Caller, tool_name: str, reason: str) -> AuditLog:
    """Audit the distinct 'policy state unresolvable' case (fail-closed deny)."""
    return _record_attempt(
        caller,
        tool_name=tool_name,
        action=POLICY_GAP_AUDIT_ACTION,
        status="denied",
        outcome="denied",
        required_permission=tool_required_permission(tool_name),
        reasons=(reason,),
    )


def audit_unresolved_identity(reason: str) -> AuditLog:
    """Audit a caller identity that could not be resolved (denied attempts)."""
    return AuditLog.objects.create(
        actor="unresolved",
        action=IDENTITY_AUDIT_ACTION,
        resource_type="identity",
        resource_id="mcp_gateway",
        outcome="denied",
        details={"reason": reason, "surface": "mcp_gateway"},
        tenant_id="unknown",
    )


# ---------------------------------------------------------------------------
# Lineage (apps.lineage.emitter — computed lineage, one event per call)
# ---------------------------------------------------------------------------


def _urn_identifier(value: str) -> str:
    ident = _URN_UNSAFE_RE.sub("_", value)[:_URN_MAX_IDENTIFIER]
    if not ident or not (ident[0].isalnum() or ident[0] == "_"):
        ident = f"x{ident}"
    return ident


def _emit_invocation_lineage(caller: Caller, tool_name: str, outcome: str, call_id: str) -> None:
    """Emit the one lineage edge for this call (``uses``: session uses the tool)."""
    session_key = caller.session_key
    emit_edge(
        tenant_id=caller.tenant_id,
        realm=caller.realm,
        source=NodeSpec(
            urn=f"action:mcp-tool.{_urn_identifier(tool_name)}",
            name=tool_name,
            description="MCP tool executed through the Voyant gateway",
        ),
        target=NodeSpec(
            urn=f"app:mcp-session.{_urn_identifier(session_key)}",
            name=session_key,
            metadata={"actor": caller.subject, "surface": "mcp_gateway"},
        ),
        origin="apps.mcp.gateway.invoke_tool",
        metadata={
            "session": session_key,
            "tool": tool_name,
            "actor": caller.subject,
            "outcome": outcome,
            "call_id": call_id,
        },
    )
