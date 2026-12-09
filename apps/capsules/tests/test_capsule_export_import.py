"""
Capsule Export/Import Tests.

Tests the somaAgent01 capsule-v2 bundle serialization (core + voyant_extensions)
and checksum integrity.
"""

from __future__ import annotations

import pytest

from apps.capsules.models import Capsule
from apps.capsules.services.capsule_export import (
    _compute_checksum,
    export_capsule,
    verify_export_checksum,
)
from apps.capsules.services.capsule_import import import_capsule


class TestExportChecksum:
    def test_checksum_computation(self):
        data = {"capsule": {"name": "test", "version": "1.0.0"}}
        checksum = _compute_checksum(data)
        # Should be deterministic
        assert _compute_checksum(data) == checksum
        # Should be a hex string
        assert len(checksum) == 64

    def test_checksum_verification(self):
        data: dict[str, object] = {"capsule": {"name": "test", "version": "1.0.0"}}
        checksum = _compute_checksum(data)
        data["export_checksum"] = checksum
        assert verify_export_checksum(data) is True

    def test_checksum_tampered(self):
        data: dict[str, object] = {"capsule": {"name": "test", "version": "1.0.0"}}
        checksum = _compute_checksum(data)
        data["export_checksum"] = checksum
        data["capsule"]["name"] = "tampered"  # type: ignore[index]
        assert verify_export_checksum(data) is False

    def test_checksum_missing(self):
        data = {"capsule": {"name": "test", "version": "1.0.0"}}
        assert verify_export_checksum(data) is False


def _make_capsule(**kwargs) -> Capsule:
    """Persist a real Capsule with capsule-v2 core + Voyant extensions populated."""
    defaults = {
        "name": "v2-capsule",
        "version": "1.0.0",
        "tenant_id": "default",
        "realm": "default",
        "status": Capsule.STATUS_ACTIVE,
        "system_prompt": "You are a governed analyst.",
        "personality_traits": {"rigor": 0.9},
        "neuromodulator_baseline": {"dopamine": 0.5},
        "brain": {
            "chat_model": {"provider": "litellm", "model": "voyant-default"},
            "iq_knobs": {"depth": 3},
        },
        "tool_policy": {"allow": ["voyant.search"], "deny": ["voyant.sql.write"]},
        "memory_pointer": {
            "tenant": "default",
            "namespace": "agent_test_memory",
            "recall_limit": 5,
            "similarity_threshold": 0.5,
        },
        "neuromodulator_state": {"dopamine": 0.7},
        "capsule_type": "voyant.intelligence_recipe",
        "execution_graph": [{"step_id": "s1", "action": "search"}],
        "parameters_schema": {"q": {"type": "string", "required": True}},
        "rbac_rules": {"required_permission": "execute:research"},
        "output_formats": ["pdf"],
        "capabilities_whitelist": ["voyant.search"],
        "resource_limits": {"max_steps": 10},
    }
    defaults.update(kwargs)
    return Capsule.objects.create(**defaults)


@pytest.mark.django_db
class TestCapsuleV2Export:
    def test_export_emits_capsule_v2_core(self):
        capsule = _make_capsule()
        bundle = export_capsule(capsule.id)

        assert bundle["export_version"] == "capsule-v2"
        core = bundle["capsule"]
        assert core["spec_version"] == "capsule-v2"
        # v2 core sections, matching somaAgent01's capsule-v2 export shape
        for key in (
            "soul",
            "brain",
            "hands",
            "memory_pointer",
            "body",
            "governance",
            "neuromodulator_state",
            "voyant_extensions",
        ):
            assert key in core, f"missing capsule-v2 section: {key}"

        # v2 body carries resource limits only
        assert core["body"] == {"resource_limits": {"max_steps": 10}}
        # brain / hands / memory_pointer round-trip their content
        assert core["brain"]["iq_knobs"] == {"depth": 3}
        assert core["hands"]["tool_policy"] == {
            "allow": ["voyant.search"],
            "deny": ["voyant.sql.write"],
        }
        assert core["memory_pointer"]["namespace"] == "agent_test_memory"
        assert core["memory_pointer"]["recall_limit"] == 5
        # Extensions are namespaced OUT of the v2 core
        ext = core["voyant_extensions"]
        assert ext["execution_graph"] == [{"step_id": "s1", "action": "search"}]
        assert ext["rbac_rules"] == {"required_permission": "execute:research"}
        assert "execution_graph" not in core["body"]
        assert verify_export_checksum(bundle) is True


@pytest.mark.django_db
class TestCapsuleV2RoundTrip:
    def test_export_import_round_trip(self):
        original = _make_capsule(name="round-trip")
        bundle = export_capsule(original.id, include_instances=False)
        core = bundle["capsule"]

        result = import_capsule(bundle, version_suffix=".rt")
        assert result.success, result.error
        imported = result.capsule

        assert imported.name == original.name
        assert imported.status == Capsule.STATUS_DRAFT
        # capsule-v2 core round-trips exactly as exported (export normalizes
        # the v2 shape — e.g. brain always carries all five model slots)
        assert imported.brain == core["brain"]
        assert imported.tool_policy == core["hands"]["tool_policy"]
        assert imported.memory_pointer == core["memory_pointer"]
        assert imported.neuromodulator_state == core["neuromodulator_state"]
        assert imported.system_prompt == core["soul"]["system_prompt"]
        assert imported.resource_limits == core["body"]["resource_limits"]
        # Voyant extensions round-trip exactly
        ext = core["voyant_extensions"]
        assert imported.execution_graph == ext["execution_graph"]
        assert imported.parameters_schema == ext["parameters_schema"]
        assert imported.rbac_rules == ext["rbac_rules"]
        assert imported.output_formats == ext["output_formats"]
        assert imported.capabilities_whitelist == ext["capabilities_whitelist"]

    def test_legacy_bundle_maps_into_v2_fields(self):
        legacy = {
            "capsule": {
                "name": "legacy-capsule",
                "version": "1.0.0",
                "tenant": "default",
                "description": "pre-v2 bundle",
                "status": "active",
                "soul": {"system_prompt": "old"},
                "body": {
                    "capsule_type": "voyant.intelligence_recipe",
                    "execution_graph": [{"step_id": "s1", "action": "search"}],
                    "parameters": {"q": {"type": "string"}},
                    "rbac": {"required_permission": "execute:research"},
                    "output_formats": ["markdown"],
                    "capabilities_whitelist": ["voyant.search"],
                    "resource_limits": {"max_steps": 3},
                },
            },
        }

        result = import_capsule(legacy, skip_checksum=True)
        assert result.success, result.error
        assert any("Legacy 1.0.0" in w for w in result.warnings)
        imported = result.capsule
        assert imported.execution_graph == [{"step_id": "s1", "action": "search"}]
        assert imported.parameters_schema == {"q": {"type": "string"}}
        assert imported.rbac_rules == {"required_permission": "execute:research"}
        assert imported.resource_limits == {"max_steps": 3}
        # v2 core defaults in place
        assert imported.brain == {}
        assert imported.tool_policy == {}
        assert imported.memory_pointer == {}
