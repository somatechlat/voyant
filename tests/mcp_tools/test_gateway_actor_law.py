"""VOY-ARCH-LAW-00 actor law at the MCP dispatch seam (wave P0, lead follow-up).

The gateway force-binds ``actor`` to the caller's subject exactly like
``tenant_id``: a receipt-writing tool can never receive a caller-chosen
identity (no spoofing), and a call that reaches the executor with an empty
actor fails loudly — it is never absorbed into a tool error payload.
"""

from __future__ import annotations

import uuid

import pytest

from apps.mcp.gateway import invoke_tool
from apps.mcp.tools_ontology import tool_ontology_actions_execute
from apps.ontology.action_executor import ActionExecutor
from apps.ontology.action_handlers import ActorRequiredError
from apps.ontology.action_results import ActionResult
from tests.mcp_tools.test_gateway_common import build_callers, unique_tenant

pytestmark = pytest.mark.django_db


def test_direct_tool_call_with_empty_actor_fails_loudly():
    """An unnamed actor raises at the executor and is NOT absorbed as error payload."""
    with pytest.raises(ActorRequiredError):
        tool_ontology_actions_execute(
            str(uuid.uuid4()),
            str(uuid.uuid4()),
            {},
            tenant_id="tenant-law00-direct",
            actor="",
        )


def test_gateway_force_binds_actor_to_caller_subject(monkeypatch):
    """The gateway injects caller.subject — a spoofed actor argument is ignored."""
    tenant = unique_tenant()
    callers = build_callers(tenant)
    captured: dict = {}

    def fake_execute(self, tenant_id, action_type_id, object_id, params, *, actor=""):
        captured["actor"] = actor
        captured["tenant_id"] = tenant_id
        return ActionResult(success=True, object_id=object_id)

    monkeypatch.setattr(ActionExecutor, "execute", fake_execute)

    caller = callers["admin"]
    result = invoke_tool(
        caller,
        "voyant.ontology.actions.execute",
        {
            "action_type_id": str(uuid.uuid4()),
            "object_id": str(uuid.uuid4()),
            "params": {},
            "actor": "spoofed-identity",
        },
    )

    assert result.status == "allowed" and result.outcome == "success", result
    # Force-bound: the tool ran under the CALLER's subject, never the spoofed value.
    assert captured["actor"] == caller.subject
    assert captured["actor"] != "spoofed-identity"
    assert captured["tenant_id"] == caller.tenant_id


# ---------------------------------------------------------------------------
# Realm law at the dispatch seam (lead follow-up — P0-F blast radius §C.3)
# ---------------------------------------------------------------------------


def test_invoke_tool_refuses_a_realmless_caller_before_any_dispatch(monkeypatch):
    """Identity completeness is validated BEFORE dispatch (VOY-ARCH-LAW-00):

    a caller with no realm claim never reaches the gate or the handler —
    fail-closed pre-execution, so a refusal can never surface after side
    effects ran (a retry would double-execute)."""
    tenant = unique_tenant()
    callers = build_callers(tenant)
    caller = callers["admin"]

    # A realm-less identity (only constructible directly — resolve_caller
    # never produces one).
    from dataclasses import replace

    realmless = replace(caller, realm="")

    def bomb(*_args, **_kwargs):
        raise AssertionError("the handler must never run for a realm-less caller")

    monkeypatch.setattr(ActionExecutor, "execute", bomb)

    from apps.mcp.gateway import CallerResolutionError

    with pytest.raises(CallerResolutionError, match="realm"):
        invoke_tool(realmless, "voyant.ontology.actions.execute", {"action_type_id": "a"})


def test_resolve_caller_carries_the_verified_realm_claim():
    """The gateway Caller carries the token's realm claim — never invented."""
    from types import SimpleNamespace

    from apps.core.security.auth import User
    from apps.mcp.gateway_identity import resolve_caller

    auth = User(
        user_id="user-1",
        email="u1@example.com",
        username="u1",
        tenant_id="tenant-a",
        realm="voyant",
        roles=["voyant-analyst"],
        permissions=[],
        token="jwt",
    )
    request = SimpleNamespace(headers={"X-Tenant-ID": "tenant-a"})
    caller = resolve_caller(request, auth)
    assert caller.realm == "voyant"


def test_resolve_caller_refuses_an_identity_with_no_realm_claim():
    from types import SimpleNamespace

    from apps.core.security.auth import User
    from apps.mcp.gateway_identity import CallerResolutionError, resolve_caller

    auth = User(
        user_id="user-1",
        email="u1@example.com",
        username="u1",
        tenant_id="tenant-a",
        realm="",
        roles=[],
        permissions=[],
        token="jwt",
    )
    request = SimpleNamespace(headers={"X-Tenant-ID": "tenant-a"})
    with pytest.raises(CallerResolutionError, match="realm claim"):
        resolve_caller(request, auth)
