"""VOY-ARCH-LAW-00 actor law at the intent-engine dispatch seam (wave P0).

The intent engine is a genuinely system-initiated dispatch: its actor is
stated at the SOURCE (``SYSTEM_ACTOR = "system:intent-engine"``, the repo's
system-actor receipt pattern) and never invented at a sink.
"""

from __future__ import annotations

import uuid

from apps.intent.engine_tool_prefix import SYSTEM_ACTOR, _handle_ontology
from apps.ontology.action_executor import ActionExecutor
from apps.ontology.action_results import ActionResult


def test_intent_dispatch_states_the_system_actor_at_the_source(monkeypatch):
    captured: dict = {}

    def fake_execute(self, tenant_id, action_type_id, object_id, params, *, actor=""):
        captured["actor"] = actor
        return ActionResult(success=True, object_id=object_id)

    monkeypatch.setattr(ActionExecutor, "execute", fake_execute)

    result = _handle_ontology(
        "voyant.ontology.actions.execute",
        {
            "action_type_id": str(uuid.uuid4()),
            "object_id": str(uuid.uuid4()),
            "params": {},
        },
        "tenant-law00-intent",
    )

    assert result["success"] is True
    assert captured["actor"] == SYSTEM_ACTOR == "system:intent-engine"
