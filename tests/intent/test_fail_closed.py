"""Fail-closed behaviour of the intent engine.

(a) resolve_schema surfaces database errors instead of silently returning an
    empty schema.
(b) _parse_plan never fabricates a confidence (no 0.5/0.3 defaults): a missing
    or malformed confidence fails, and a malformed LLM response raises instead
    of yielding a made-up plan.
"""

from __future__ import annotations

import json
from unittest.mock import patch

import pytest
from django.db import DatabaseError

from apps.intent.engine import (
    IntentEngine,
    IntentPlan,
    IntentType,
    LLMProviderConfig,
    reset_failover_chain,
)

# ── (a) resolve_schema must not swallow DB errors ──────────────────────────


class TestResolveSchemaFailClosed:
    def test_db_error_propagates(self, monkeypatch):
        """A database failure while loading the ontology must surface, never
        degrade into an empty schema that blinds the planner silently."""

        def raise_db_error(*args, **kwargs):
            raise DatabaseError("simulated database outage")

        monkeypatch.setattr(
            "apps.ontology.models.ObjectType.objects.filter", raise_db_error
        )
        engine = IntentEngine()
        with pytest.raises(DatabaseError, match="simulated database outage"):
            engine.resolve_schema("tenant-abc-123")

    def test_generate_plan_surfaces_schema_db_error(
        self, engine, tenant_id, monkeypatch
    ):
        """generate_plan propagates the schema failure — it does not proceed to
        plan against a fabricated empty ontology."""

        def raise_db_error(*args, **kwargs):
            raise DatabaseError("simulated database outage")

        monkeypatch.setattr(
            "apps.ontology.models.ObjectType.objects.filter", raise_db_error
        )
        with pytest.raises(DatabaseError, match="simulated database outage"):
            engine.generate_plan("show all data sources", tenant_id)

    @pytest.mark.django_db
    def test_genuinely_empty_ontology_is_a_real_empty_result(self, tenant_id):
        """No swallowed error here: a tenant without ontology types legitimately
        resolves to an empty schema — distinct from the failure path above."""
        engine = IntentEngine()
        schema = engine.resolve_schema(tenant_id)
        assert schema == {"object_types": [], "link_types": []}


# ── (b) _parse_plan must never fabricate confidence ────────────────────────


def _plan_json(**overrides) -> str:
    payload = {
        "intent_type": "query",
        "confidence": 0.87,
        "steps": [{"tool": "voyant.sources.list", "params": {}}],
        "assumptions": ["real assumption"],
    }
    payload.update(overrides)
    return json.dumps(payload)


class TestParsePlanRequiresRealConfidence:
    def test_real_confidence_is_used_verbatim(self):
        plan = IntentEngine()._parse_plan(_plan_json(), IntentType.QUERY)
        assert plan.confidence == 0.87
        assert plan.status == "ok"

    def test_zero_confidence_is_a_real_value(self):
        plan = IntentEngine()._parse_plan(
            _plan_json(confidence=0.0), IntentType.QUERY
        )
        assert plan.confidence == 0.0

    def test_missing_confidence_raises(self):
        content = _plan_json()
        content = json.dumps(
            {k: v for k, v in json.loads(content).items() if k != "confidence"}
        )
        with pytest.raises(ValueError, match="confidence"):
            IntentEngine()._parse_plan(content, IntentType.QUERY)

    def test_no_fabricated_default_confidence(self):
        """Regression: the old code substituted a fabricated 0.5 default for a
        missing confidence. That must fail instead."""
        with pytest.raises(ValueError):
            IntentEngine()._parse_plan(
                json.dumps({"intent_type": "query", "steps": []}),
                IntentType.QUERY,
            )

    def test_non_numeric_confidence_raises(self):
        with pytest.raises(ValueError, match="confidence"):
            IntentEngine()._parse_plan(
                _plan_json(confidence="high"), IntentType.QUERY
            )

    def test_boolean_confidence_raises(self):
        with pytest.raises(ValueError, match="confidence"):
            IntentEngine()._parse_plan(
                _plan_json(confidence=True), IntentType.QUERY
            )

    def test_out_of_range_confidence_raises(self):
        for bad in (1.5, -0.1):
            with pytest.raises(ValueError, match=r"\[0\.0, 1\.0\]"):
                IntentEngine()._parse_plan(
                    _plan_json(confidence=bad), IntentType.QUERY
                )


class TestParsePlanRejectsMalformedResponses:
    def test_invalid_json_raises(self):
        """Regression: the old code returned a fabricated confidence=0.3 plan on
        a parse failure. That must raise instead."""
        with pytest.raises(ValueError):
            IntentEngine()._parse_plan("definitely not JSON", IntentType.QUERY)

    def test_non_object_json_raises(self):
        with pytest.raises(ValueError, match="JSON object"):
            IntentEngine()._parse_plan("[1, 2, 3]", IntentType.QUERY)

    def test_missing_steps_raises(self):
        content = json.dumps({"intent_type": "query", "confidence": 0.5})
        with pytest.raises(ValueError, match="steps"):
            IntentEngine()._parse_plan(content, IntentType.QUERY)

    def test_steps_not_a_list_raises(self):
        with pytest.raises(ValueError, match="steps"):
            IntentEngine()._parse_plan(
                _plan_json(steps={"tool": "x"}), IntentType.QUERY
            )

    def test_assumptions_not_a_list_raises(self):
        with pytest.raises(ValueError, match="assumptions"):
            IntentEngine()._parse_plan(
                _plan_json(assumptions="nope"), IntentType.QUERY
            )

    def test_unknown_intent_type_raises(self):
        with pytest.raises(ValueError):
            IntentEngine()._parse_plan(
                _plan_json(intent_type="definitely-not-a-type"), IntentType.QUERY
            )

    def test_no_intent_plan_object_is_fabricated_on_failure(self):
        """A malformed response yields no plan at all — nothing is invented."""
        engine = IntentEngine()
        with pytest.raises(ValueError):
            engine._parse_plan("not JSON", IntentType.QUERY)
        # No state was cached or fabricated as a side effect.
        assert engine._plan_cache == {}


class TestFailClosedEndToEnd:
    def test_bad_llm_output_fails_closed_to_unavailable_plan(self, engine, tenant_id):
        """When every candidate's response fails to parse, the engine reports an
        explicit unavailable plan (confidence 0.0, no steps) — it never returns a
        fabricated low-confidence plan."""
        reset_failover_chain()
        chain = [
            LLMProviderConfig(
                name="p1", api_url="", api_key="test-key", model="m", priority=0
            )
        ]

        def bad_provider(provider_cfg, user_message, intent_type):
            return engine._parse_plan("this is not JSON", intent_type)

        with patch("apps.intent.engine.get_failover_chain", return_value=chain):
            engine._call_single_provider = bad_provider
            plan = engine._call_llm("show sources", IntentType.QUERY, {}, tenant_id)

        assert isinstance(plan, IntentPlan)
        assert plan.status == "unavailable"
        assert plan.confidence == 0.0
        assert plan.steps == []
        assert plan.error
