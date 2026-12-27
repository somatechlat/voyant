"""Permission-gated MCP gateway: caller resolution, filtered discovery, gated
invocation, audit and lineage per call (master plan §3.6 / M3.b).

Module split (house ≤650 rule; pure code move, behavior unchanged): the caller
identity, attempt-audit and lineage-emission primitives live in the sibling
:mod:`apps.mcp.gateway_identity` and are re-exported here — every public name
below resolves from this module exactly as before.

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
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any
from uuid import uuid4

from asgiref.sync import async_to_sync
from ninja import Router, Schema
from ninja.errors import HttpError

from apps.core.security.auth import require_permission
from apps.governance.enforcement import (
    AccessDecision,
    DjangoAuditSink,
    EnforcementGate,
    PolicyStoreError,
)
from apps.mcp.caller_context import use_caller
from apps.mcp.discovery import (
    ToolRegistry,
    filter_permitted,
    serialize_tools,
    tool_access_request,
    tool_required_permission,
)
from apps.mcp.gateway_identity import (
    IDENTITY_AUDIT_ACTION,
    INVOKE_AUDIT_ACTION,
    POLICY_GAP_AUDIT_ACTION,
    Caller,
    CallerResolutionError,
    UnknownToolError,
    _emit_invocation_lineage,
    _record_attempt,
    _record_policy_gap,
    audit_unresolved_identity,
    resolve_caller,
)
from apps.mcp.marking_gate import MARKING_DENIED, gate_mcp_result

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
    receipt_id: str = field(default="")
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
            "receipt_id": self.receipt_id,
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


def invoke_tool(
    caller: Caller, tool_name: str, arguments: Mapping[str, Any] | None = None
) -> InvokeResult:
    """Execute *tool_name* for *caller* behind the AEGIS gate and the limits gate.

    Unknown tool → :class:`UnknownToolError` (clear error, audited).  Cross-tenant
    arguments → denied before execution.  Gate DENY → structured denial result +
    audit record, no execution.  Unresolvable policy (``PolicyStoreError``) →
    denied, distinct audit.  Spend/rate/guardrail limits exceeded (PLAN-M3-03)
    → denied fail-closed with a denial receipt (``receipt_id``), zero result
    leakage, no execution.  Otherwise the handler runs with validated arguments
    (``tenant_id`` bound to the caller's tenant), one lineage event is emitted and
    the attempt audited.
    """
    if not isinstance(caller, Caller):
        raise CallerResolutionError(
            "invoke_tool requires an explicit Caller: unresolvable identity is denied"
        )
    if not (caller.realm or "").strip():
        # VOY-ARCH-LAW-00: identity completeness is validated BEFORE dispatch.
        # A caller with no realm claim never reaches the gate or the handler —
        # fail-closed pre-execution, so a refusal can never surface AFTER side
        # effects ran (a retry would double-execute). The realm is never
        # invented; the source states it (resolve_caller reads the verified
        # claim).
        raise CallerResolutionError(
            "invoke_tool requires a realm-scoped Caller: the identity carries "
            "no realm claim (a realm is never invented)"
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

    # PLAN-M3-03: the ONE limits gate (spend · rate · guardrail). Over-quota is
    # fail-closed DENY with a denial receipt and zero result leakage — the tool
    # never runs. Alarm-only paths (/alerting) never block anything.
    from apps.agent_ops.limits_gate import evaluate_limits

    limits = evaluate_limits(
        caller.tenant_id,
        agent_id=caller.subject,
        tool_name=tool_name,
        arguments=args,
    )
    if not limits.allowed:
        reasons = (limits.reason,)
        policy_refs = (f"agent_ops:{limits.code}",)
        audit = _record_attempt(
            caller,
            tool_name=tool_name,
            action=INVOKE_AUDIT_ACTION,
            status="denied",
            outcome="denied",
            required_permission=request.permission,
            reasons=reasons,
            policy_refs=policy_refs,
            decision=decision,
        )
        return InvokeResult(
            tool=tool_name,
            status="denied",
            outcome="denied",
            required_permission=request.permission,
            reasons=reasons,
            policy_refs=policy_refs,
            receipt_id=limits.receipt_id,
            audit_id=str(audit.pk),
        )

    call_id = uuid4().hex
    if "tenant_id" in tool.fn_metadata.arg_model.model_fields:
        args["tenant_id"] = caller.tenant_id
    if "actor" in tool.fn_metadata.arg_model.model_fields:
        # VOY-ARCH-LAW-00: the actor of any receipt-writing path is force-bound
        # to the CALLER's subject exactly like tenant_id — the source states it,
        # the tool never receives a caller-chosen identity (no spoofing, no sink
        # invention).
        args["actor"] = caller.subject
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
        with use_caller(caller):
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

    # ADR-006: the shared marking gate filters every tool result before it
    # reaches the caller (fail-closed; a denied single result never leaks the
    # payload and emits no lineage edge).
    gated_result = gate_mcp_result(caller, handler_result)
    if gated_result is MARKING_DENIED:
        reasons = ("marking gate denied: caller clearance does not dominate the resource marking",)
        audit = _record_attempt(
            caller,
            tool_name=tool_name,
            action=INVOKE_AUDIT_ACTION,
            status="denied",
            outcome="denied",
            required_permission=request.permission,
            reasons=reasons,
            policy_refs=decision.policy_refs,
            decision=decision,
        )
        return InvokeResult(
            tool=tool_name,
            status="denied",
            outcome="denied",
            required_permission=request.permission,
            reasons=reasons,
            policy_refs=decision.policy_refs,
            audit_id=str(audit.pk),
        )
    handler_result = gated_result

    try:
        _emit_invocation_lineage(caller, tool_name, "success", call_id)
    except Exception as exc:
        reasons = (
            f"lineage emission failed after execution: {type(exc).__name__}: {exc}"
            " — the tool's side effects already ran; a blind retry re-executes them",
        )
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
