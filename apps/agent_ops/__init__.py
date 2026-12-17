"""Agent Ops (24-agent-ops) — the governed control plane for what agents spend,
call and are allowed to do.

This module owns the ONE limits enforcement core (PLAN-M3-03):

* :mod:`apps.agent_ops.models` — the ONE limit policy object (VOY-24-002/003/014,
  AC-12-015 "never a divergent copy"), the metered spend ledger (O-07: the ONE
  agent/LLM-dimension spend truth) and the rate token buckets;
* :mod:`apps.agent_ops.limits_gate` — the ONE limits gate consulted at the ONE
  MCP dispatch point (``apps.mcp.gateway.invoke_tool``): spend, rate and
  guardrail limits fail closed with a DENIAL receipt when exceeded;
* :mod:`apps.agent_ops.tool_classes` — the per-tool risk class resolution
  (09 §133 read / write / destructive · 24 §5 destructive · delete · secrets).

The Agent Ops *UI* and its REST policy editor remain `spec-only · gap`
(docs/design/screens/24-agent-ops.md §10) — only the enforcement core ships.
"""
