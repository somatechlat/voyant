"""Permission-filtered MCP tool discovery over the registered tool catalog.

This module adapts the real MCP tool registry (the ``django_mcp`` ``FastMCP``
instance populated by the ``apps.mcp.tools_*`` modules at app-ready — see
``apps.core.apps.CoreConfig.ready``) into the gateway's discovery pipeline:

* :class:`ToolRegistry` — read-only adapter over the FastMCP tool manager: the
  registered tool's name, docstring-derived description and generated JSON
  Schema (``Tool.parameters``) for every candidate tool.
* :func:`tool_access_request` — models tool *execution* for the AEGIS gate as
  ``AccessAction.EXECUTE`` on ``ResourceRef("tool", <name>)``.  The gate derives
  the required permission ``execute:tool:<name>`` from that request
  (``AccessRequest.permission``: ``<action>:<resource_type>:<resource_id>`` —
  the same format as ``read:table:orders`` in
  ``apps.governance.enforcement_types``).  There is no second decision path:
  every visibility check is one ``EnforcementGate.decide`` call.
* :func:`filter_permitted` — the filter pipeline.  A tool is visible only when
  the gate's decision is not a DENY (deny-overrides: any layer denying hides
  the tool).  A tool whose policy state cannot be resolved at all
  (:class:`apps.governance.enforcement.PolicyStoreError`) is *invisible* and is
  reported in :attr:`DiscoveryOutcome.policy_gaps` so the caller can audit the
  "unresolvable policy" case distinctly — it never falls back to "no policies".
* :func:`serialize_tools` — stable MCP ``tools/list`` serialization
  (``name`` / ``description`` / ``inputSchema``), deterministic ordering.

Fail-closed contract: no resolvable policy grant → invisible; policy-store
failure → invisible + ``policy_gaps`` entry (the gateway audits it), and the
``PolicyStoreError`` itself is never swallowed here.  The AEGIS gate exposes no
batch decision API, so the pipeline calls ``decide`` per tool while reusing one
gate instance — one policy-bundle load per discovery call, which is the gate's
real batching point.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any

from django_mcp import mcp_app

from apps.governance.enforcement import (
    AccessAction,
    AccessDecision,
    AccessRequest,
    EnforcementGate,
    PolicyStoreError,
    ResourceRef,
    Viewer,
)

__all__ = [
    "TOOL_ACTION",
    "TOOL_RESOURCE_TYPE",
    "DiscoveryOutcome",
    "ToolRegistry",
    "ToolSpec",
    "filter_permitted",
    "serialize_tools",
    "tool_access_request",
    "tool_required_permission",
]

logger = logging.getLogger(__name__)

#: Tool execution is modeled in the AEGIS gate as ``execute`` on a ``tool``.
TOOL_RESOURCE_TYPE = "tool"
TOOL_ACTION = AccessAction.EXECUTE


def tool_required_permission(tool_name: str) -> str:
    """The permission the gate requires for executing *tool_name*.

    Mirrors ``AccessRequest.permission`` (``<action>:<type>:<id>``); asserted
    equal to the real derivation by the test suite.
    """
    return f"{TOOL_ACTION.value}:{TOOL_RESOURCE_TYPE}:{tool_name}"


def tool_access_request(
    viewer: Viewer, tool_name: str, *, environment: dict[str, Any] | None = None
) -> AccessRequest:
    """Build the gate request for executing *tool_name* as *viewer*.

    ``required_permission`` is left unset so the gate derives
    ``execute:tool:<name>`` itself (``AccessRequest.permission``).
    """
    return AccessRequest(
        viewer=viewer,
        resource=ResourceRef(resource_type=TOOL_RESOURCE_TYPE, resource_id=tool_name),
        action=TOOL_ACTION,
        environment=dict(environment or {"surface": "mcp_gateway"}),
    )


@dataclass(frozen=True)
class ToolSpec:
    """One registered tool as the discovery surface exposes it."""

    name: str
    description: str
    input_schema: dict[str, Any] = field(default_factory=dict)

    @property
    def required_permission(self) -> str:
        return tool_required_permission(self.name)

    def to_mcp_tool(self) -> dict[str, Any]:
        """MCP ``tools/list`` entry: name, description, inputSchema."""
        return {
            "name": self.name,
            "description": self.description,
            "inputSchema": self.input_schema,
        }


class ToolRegistry:
    """Read-only adapter over the real FastMCP tool registry.

    ``django_mcp.mcp_app`` is the process-wide ``FastMCP`` instance whose
    ``ToolManager`` the ``apps.mcp.tools_*`` modules populate with
    ``@mcp_app.tool`` at app-ready.  ``ToolManager`` is FastMCP's public
    registry API (``get_tool`` / ``list_tools``); only the attribute that holds
    it is private, so an explicit manager can be injected at construction.
    """

    def __init__(self, tool_manager: Any | None = None) -> None:
        self._tool_manager_override = tool_manager

    @property
    def _manager(self) -> Any:
        if self._tool_manager_override is not None:
            return self._tool_manager_override
        return mcp_app._tool_manager

    def raw(self, tool_name: str) -> Any | None:
        """The registered ``mcp.server.fastmcp.tools.Tool`` (fn + schema) or None."""
        return self._manager.get_tool(tool_name)

    def get(self, tool_name: str) -> ToolSpec | None:
        """The :class:`ToolSpec` for *tool_name*, or ``None`` when unregistered."""
        tool = self.raw(tool_name)
        if tool is None:
            return None
        return ToolSpec(
            name=tool.name,
            description=tool.description or "",
            input_schema=dict(tool.parameters),
        )

    def specs(self) -> list[ToolSpec]:
        """Every registered tool as a :class:`ToolSpec`, ordered by name.

        Ordering is deterministic (sorted on ``name``) so discovery output is
        stable across processes and registry insertion order never leaks.
        """
        specs = [
            ToolSpec(
                name=tool.name,
                description=tool.description or "",
                input_schema=dict(tool.parameters),
            )
            for tool in self._manager.list_tools()
        ]
        specs.sort(key=lambda spec: spec.name)
        return specs


@dataclass(frozen=True)
class DiscoveryOutcome:
    """Result of the filter pipeline: visible tools + unresolvable policies.

    ``tools`` holds only tools the viewer may execute (deterministic name
    order).  ``policy_gaps`` holds tool names whose policy state could not be
    resolved — those tools are invisible *and* must be audited distinctly by
    the caller (the gateway writes ``mcp.tool.policy_unresolvable`` records).
    """

    tools: tuple[ToolSpec, ...] = ()
    policy_gaps: tuple[str, ...] = ()


def filter_permitted(
    viewer: Viewer,
    tenant_id: str,
    *,
    registry: ToolRegistry | None = None,
    gate: EnforcementGate | None = None,
) -> DiscoveryOutcome:
    """Return the tools *viewer* may execute; everything else is invisible.

    Every candidate tool goes through the AEGIS gate (deny-overrides: any
    applicable policy denying → invisible).  A tool whose policy state cannot
    be resolved (``PolicyStoreError``) is invisible and lands in
    ``policy_gaps``; the store error itself is re-raised only when it escapes
    the per-tool check (it does not — it is reported, not swallowed).
    """
    if not tenant_id:
        raise ValueError("discovery requires a non-empty tenant_id (fail-closed)")
    resolved_registry = registry if registry is not None else ToolRegistry()
    resolved_gate = gate if gate is not None else EnforcementGate(tenant_id=tenant_id)

    visible: list[ToolSpec] = []
    gaps: list[str] = []
    for spec in resolved_registry.specs():
        request = tool_access_request(viewer, spec.name)
        try:
            decision: AccessDecision = resolved_gate.decide(request)
        except PolicyStoreError as exc:
            logger.warning(
                "mcp discovery: policy state unresolvable for tool %r (tenant %s): %s — tool is invisible",
                spec.name,
                tenant_id,
                exc,
            )
            gaps.append(spec.name)
            continue
        if decision.allowed:
            visible.append(spec)
    return DiscoveryOutcome(tools=tuple(visible), policy_gaps=tuple(gaps))


def serialize_tools(specs: tuple[ToolSpec, ...] | list[ToolSpec]) -> list[dict[str, Any]]:
    """Serialize *specs* to the MCP ``tools/list`` shape, preserving order."""
    return [spec.to_mcp_tool() for spec in specs]
