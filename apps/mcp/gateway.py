"""Permission-gated MCP gateway: caller resolution, filtered discovery, gated
invocation, audit and lineage per call (master plan §3.6 / M3.b).

One policy, three gates (§3.5): every permission decision in this module is an
``apps.governance.enforcement.EnforcementGate`` decision (the AEGIS deny-
overrides gate) — the gateway only models the request (``execute`` on
``tool:<name>`` via :func:`apps.mcp.discovery.tool_access_request`), routes the
verdict, and records what happened.

Contract:

* **Identity (fail-closed).** :func:`resolve_caller` builds the explicit
  :class:`Caller` from the request/auth context (JWT ``User`` — the shape
  ``apps.core.security.auth`` and the routers use — plus the platform's
  ``X-Tenant-ID`` header convention from ``apps.lineage.api``).  Anything that
  cannot be resolved — anonymous, missing/blank tenant header, cross-tenant
  identity — raises :class:`CallerResolutionError` (never anonymous-allow).
  Service callers construct :class:`Caller` directly with their own grants.
* **Discovery.** :func:`discover_tools` returns only the tools the caller may
  execute, as a real MCP ``tools/list`` payload (name / description /
  inputSchema) in deterministic name order.  Unpermitted tools are invisible —
  not listed-but-disabled.  A tool whose policy state cannot be resolved
  (``PolicyStoreError``) is invisible and audited distinctly
  (``mcp.tool.policy_unresolvable``).
* **Invocation.** :func:`invoke_tool` — unknown tool → clear typed error; gate
  DENY → structured :class:`InvokeResult` (no result payload — zero
  handler-output leakage) + audit record; ALLOW → execute the registered handler
  with validated arguments (``tenant_id`` force-bound to the caller's tenant;
  cross-tenant arguments denied before execution), one lineage event per call,
  and an audit attempt record.  Handler exceptions surface as structured errors
  with a failed audit record and a failure-marked lineage event — never
  swallowed.
* **Audit.** Every attempt writes an immutable ``AuditLog`` row (the
  ``apps.governance.enforcement_audit.DjangoAuditSink`` pattern) tenant-scoped
  to the caller, carrying actor, tool, reasons, policy refs and the caller's
  marking context.  The gate's own decision record is persisted through
  ``DjangoAuditSink`` on every invocation decision.

Lineage envelope (``apps.lineage.emitter.emit_edge``, the real emit API): one
edge per call, ``action:mcp-tool.<name>`` → ``app:mcp-session.<session>``
(inferred ``uses``) whose edge ``metadata`` carries the job-facet fields
``session`` / ``tool`` / ``actor`` / ``outcome`` / ``call_id`` (the §3.4
``job.facets.agent`` analog).  Edge facts are idempotent on
``(tenant, source, target, type)`` — repeated calls re-emit and bump
``emission_count``, matching the emitter's contract.  A denied call emits **no**
lineage event (the tool never ran); a failed handler emits the edge marked
``outcome="failed"``.
"""

from __future__ import annotations

import logging
import re
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any
from uuid import uuid4

from asgiref.sync import async_to_sync
from ninja import Router, Schema
from ninja.errors import HttpError

from apps.core.models import AuditLog
from apps.core.security.auth import User, require_permission
from apps.governance.enforcement import (
    CLASSIFICATION_RANKS,
    AccessDecision,
    DjangoAuditSink,
    EnforcementGate,
    PolicyStoreError,
    Viewer,
)
from apps.lineage.emitter import emit_edge
from apps.lineage.urns import NodeSpec
from apps.mcp.discovery import (
    TOOL_RESOURCE_TYPE,
    ToolRegistry,
    filter_permitted,
    serialize_tools,
    tool_access_request,
    tool_required_permission,
)

__all__ = [
    "IDENTITY_AUDIT_ACTION",
    "INVOKE_AUDIT_ACTION",
    "POLICY_GAP_AUDIT_ACTION",
    "Caller",
    "CallerResolutionError",
    "InvokeResult",
    "UnknownToolError",
    "audit_unresolved_identity",
    "discover_tools",
    "invoke_tool",
    "mcp_gateway_router",
    "resolve_caller",
]

logger = logging.getLogger(__name__)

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


def resolve_caller(request: Any, auth: Any, *, markings: tuple[str, ...] = (), session_id: str = "") -> Caller:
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
        raise CallerResolutionError("X-Tenant-ID header is required to scope every MCP gateway call")
    if auth.tenant_id and auth.tenant_id != tenant_id:
        raise CallerResolutionError(
            f"cross-tenant identity: authenticated tenant {auth.tenant_id!r} does not match "
            f"X-Tenant-ID {tenant_id!r}"
        )
    if not auth.user_id:
        raise CallerResolutionError("authenticated identity has no subject claim")
    return Caller(
        tenant_id=tenant_id,
        subject=auth.user_id,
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


# ---------------------------------------------------------------------------
# Invocation results
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class InvokeResult:
    """Structured outcome of one gateway invocation: ``result`` carries handler
    output only on ``status="allowed"`` — denied/error responses hold no tool
    result data by construction (zero leakage)."""

    tool: str
    status: str  # "allowed" | "denied" | "error"
    outcome: str  # "success" | "failure" | "denied" (AuditLog vocabulary)
    result: Any = None
    required_permission: str = ""
    reasons: tuple[str, ...] = ()
    policy_refs: tuple[str, ...] = ()
    error_type: str = ""
    error_message: str = ""
    audit_id: str = field(default="")

    @property
    def allowed(self) -> bool:
        return self.status == "allowed"

    def as_dict(self) -> dict[str, Any]:
        return {
            "tool": self.tool,
            "status": self.status,
            "outcome": self.outcome,
            "result": self.result,
            "required_permission": self.required_permission,
            "reasons": list(self.reasons),
            "policy_refs": list(self.policy_refs),
            "error_type": self.error_type,
            "error_message": self.error_message,
            "audit_id": self.audit_id,
        }


def _failed_invocation(
    caller: Caller,
    *,
    tool_name: str,
    request: Any,
    decision: AccessDecision,
    call_id: str,
    error_type: str,
    error_message: str,
) -> InvokeResult:
    """A permitted call that failed: error result + failed audit + failure-marked lineage event."""
    reasons = (f"tool execution failed: {error_type}: {error_message}",)
    try:
        _emit_invocation_lineage(caller, tool_name, "failed", call_id)
    except Exception as exc:  # surfaced below, never swallowed
        reasons = (*reasons, f"lineage emission failed: {type(exc).__name__}: {exc}")
    audit = _record_attempt(
        caller,
        tool_name=tool_name,
        action=INVOKE_AUDIT_ACTION,
        status="error",
        outcome="failure",
        required_permission=request.permission,
        reasons=reasons,
        policy_refs=decision.policy_refs,
        decision=decision,
        error={"type": error_type, "message": error_message},
    )
    return InvokeResult(
        tool=tool_name,
        status="error",
        outcome="failure",
        result=None,
        required_permission=request.permission,
        reasons=reasons,
        policy_refs=decision.policy_refs,
        error_type=error_type,
        error_message=error_message,
        audit_id=str(audit.pk),
    )


def invoke_tool(caller: Caller, tool_name: str, arguments: Mapping[str, Any] | None = None) -> InvokeResult:
    """Execute *tool_name* for *caller* behind the AEGIS gate.

    Unknown tool → :class:`UnknownToolError` (clear error, audited).  Cross-tenant
    arguments → denied before execution.  Gate DENY → structured denial result +
    audit record, no execution.  Unresolvable policy (``PolicyStoreError``) →
    denied, distinct audit.  Otherwise the handler runs with validated arguments
    (``tenant_id`` bound to the caller's tenant), one lineage event is emitted and
    the attempt audited.
    """
    if not isinstance(caller, Caller):
        raise CallerResolutionError(
            "invoke_tool requires an explicit Caller: unresolvable identity is denied"
        )
    if arguments is None:
        arguments = {}
    if not isinstance(arguments, Mapping):
        raise TypeError("invoke_tool arguments must be a mapping of tool argument names to values")
    registry = ToolRegistry()
    tool = registry.raw(tool_name)
    required_permission = tool_required_permission(tool_name)
    if tool is None:
        message = f"unknown MCP tool {tool_name!r}: not registered in the tool catalog"
        _record_attempt(
            caller,
            tool_name=tool_name,
            action=INVOKE_AUDIT_ACTION,
            status="error",
            outcome="failure",
            required_permission=required_permission,
            reasons=(message,),
            error={"type": "UnknownToolError", "message": message},
        )
        raise UnknownToolError(message)

    args = dict(arguments)
    requested_tenant = args.get("tenant_id")
    if requested_tenant is not None and requested_tenant != caller.tenant_id:
        reasons = (
            f"cross-tenant tool invocation denied: argument tenant_id {requested_tenant!r} "
            f"does not match caller tenant {caller.tenant_id!r}",
        )
        audit = _record_attempt(
            caller,
            tool_name=tool_name,
            action=INVOKE_AUDIT_ACTION,
            status="denied",
            outcome="denied",
            required_permission=required_permission,
            reasons=reasons,
        )
        return InvokeResult(
            tool=tool_name,
            status="denied",
            outcome="denied",
            required_permission=required_permission,
            reasons=reasons,
            audit_id=str(audit.pk),
        )

    request = tool_access_request(caller.to_viewer(), tool_name)
    gate = EnforcementGate(tenant_id=caller.tenant_id, audit_sink=DjangoAuditSink())
    try:
        decision = gate.decide(request)
    except PolicyStoreError as exc:
        reasons = (f"policy state unresolvable — fail-closed denial: {exc}",)
        audit = _record_policy_gap(caller, tool_name, reasons[0])
        return InvokeResult(
            tool=tool_name,
            status="denied",
            outcome="denied",
            required_permission=request.permission,
            reasons=reasons,
            error_type="PolicyStoreError",
            error_message=str(exc),
            audit_id=str(audit.pk),
        )
    if not decision.allowed:
        audit = _record_attempt(
            caller,
            tool_name=tool_name,
            action=INVOKE_AUDIT_ACTION,
            status="denied",
            outcome="denied",
            required_permission=request.permission,
            reasons=decision.reasons,
            policy_refs=decision.policy_refs,
            decision=decision,
        )
        return InvokeResult(
            tool=tool_name,
            status="denied",
            outcome="denied",
            required_permission=request.permission,
            reasons=decision.reasons,
            policy_refs=decision.policy_refs,
            audit_id=str(audit.pk),
        )

    call_id = uuid4().hex
    if "tenant_id" in tool.fn_metadata.arg_model.model_fields:
        args["tenant_id"] = caller.tenant_id
    try:
        validated = tool.fn_metadata.arg_model.model_validate(tool.fn_metadata.pre_parse_json(args))
        call_kwargs = validated.model_dump_one_level()
    except Exception as exc:
        return _failed_invocation(
            caller,
            tool_name=tool_name,
            request=request,
            decision=decision,
            call_id=call_id,
            error_type=type(exc).__name__,
            error_message=f"argument validation failed: {exc}",
        )
    try:
        if tool.is_async:
            handler_result = async_to_sync(tool.fn)(**call_kwargs)
        else:
            handler_result = tool.fn(**call_kwargs)
    except Exception as exc:
        return _failed_invocation(
            caller,
            tool_name=tool_name,
            request=request,
            decision=decision,
            call_id=call_id,
            error_type=type(exc).__name__,
            error_message=str(exc),
        )

    try:
        _emit_invocation_lineage(caller, tool_name, "success", call_id)
    except Exception as exc:
        reasons = (f"lineage emission failed after execution: {type(exc).__name__}: {exc}",)
        audit = _record_attempt(
            caller,
            tool_name=tool_name,
            action=INVOKE_AUDIT_ACTION,
            status="error",
            outcome="failure",
            required_permission=request.permission,
            reasons=reasons,
            policy_refs=decision.policy_refs,
            decision=decision,
            error={"type": type(exc).__name__, "message": str(exc)},
        )
        return InvokeResult(
            tool=tool_name,
            status="error",
            outcome="failure",
            required_permission=request.permission,
            reasons=reasons,
            policy_refs=decision.policy_refs,
            error_type=type(exc).__name__,
            error_message=str(exc),
            audit_id=str(audit.pk),
        )

    audit = _record_attempt(
        caller,
        tool_name=tool_name,
        action=INVOKE_AUDIT_ACTION,
        status="allowed",
        outcome="success",
        required_permission=request.permission,
        reasons=("tool executed",),
        policy_refs=decision.policy_refs,
        decision=decision,
    )
    return InvokeResult(
        tool=tool_name,
        status="allowed",
        outcome="success",
        result=handler_result,
        required_permission=request.permission,
        policy_refs=decision.policy_refs,
        audit_id=str(audit.pk),
    )


# ---------------------------------------------------------------------------
# Discovery
# ---------------------------------------------------------------------------


def discover_tools(caller: Caller) -> list[dict[str, Any]]:
    """MCP ``tools/list`` payload: only the tools *caller* may execute.

    Unpermitted tools and tools with unresolvable policy state are invisible
    (the latter audited as ``mcp.tool.policy_unresolvable``); order by name.
    """
    if not isinstance(caller, Caller):
        raise CallerResolutionError(
            "discover_tools requires an explicit Caller: unresolvable identity is denied"
        )
    outcome = filter_permitted(caller.to_viewer(), caller.tenant_id)
    for tool_name in outcome.policy_gaps:
        _record_policy_gap(
            caller,
            tool_name,
            "policy state unresolvable — tool is invisible (fail-closed default deny)",
        )
    return serialize_tools(outcome.tools)


# ---------------------------------------------------------------------------
# HTTP surface (mounted by apps.core.api: api.add_router("/mcp-gateway", ...))
# ---------------------------------------------------------------------------

mcp_gateway_router = Router(tags=["mcp-gateway"], auth=require_permission("read:*"))


class ToolCallIn(Schema):
    name: str
    arguments: dict[str, Any] = {}


def _caller_or_http_error(request: Any) -> Caller:
    try:
        return resolve_caller(request, request.auth)
    except CallerResolutionError as exc:
        audit_unresolved_identity(str(exc))
        raise HttpError(403, f"MCP gateway: caller identity could not be resolved — {exc}") from exc


@mcp_gateway_router.get("/tools/list")
def tools_list(request) -> dict[str, Any]:
    """Permission-filtered MCP discovery for this caller."""
    return {"tools": discover_tools(_caller_or_http_error(request))}


@mcp_gateway_router.post("/tools/call")
def tools_call(request, payload: ToolCallIn) -> dict[str, Any]:
    """Permission-gated MCP tool invocation for this caller."""
    result = invoke_tool(_caller_or_http_error(request), payload.name, payload.arguments)
    return result.as_dict()
