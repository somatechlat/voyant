"""
Capsule Export Service.

Exports Capsule bundles in the somaAgent01 ``capsule-v2`` core shape
(spec_version ``capsule-v2``: soul / brain / hands / memory_pointer / body /
governance / neuromodulator_state) so bundles round-trip with somaAgent01.
Voyant-specific fields travel in the documented ``voyant_extensions`` block.
"""

from __future__ import annotations

import hashlib
import json
import logging
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from apps.capsules.models import Capsule, CapsuleInstance

logger = logging.getLogger(__name__)


@dataclass
class CapsuleSoulExport:
    system_prompt: str
    personality_traits: dict
    neuromodulator_baseline: dict


@dataclass
class CapsuleBrainExport:
    """capsule-v2 brain: model bindings + IQ knobs."""

    chat_model: dict
    image_model: dict
    voice_model: dict
    browser_model: dict
    iq_knobs: dict


@dataclass
class CapsuleHandsExport:
    """capsule-v2 hands: tool registry + tool policy."""

    tool_registry: dict
    tool_policy: dict


@dataclass
class CapsuleMemoryPointerExport:
    """capsule-v2 memory pointer (reference, not payload)."""

    tenant: str
    namespace: str
    recall_limit: int
    similarity_threshold: float


@dataclass
class CapsuleBodyExport:
    """capsule-v2 body: resource limits only (capabilities live in hands)."""

    resource_limits: dict


@dataclass
class CapsuleGovernanceExport:
    constitution_ref: dict
    registry_signature: str | None
    certified_at: str | None


@dataclass
class CapsuleVoyantExtensionsExport:
    """Voyant extension block — outside the somaAgent01 capsule-v2 core."""

    capsule_type: str
    execution_graph: list
    parameters_schema: dict
    rbac_rules: dict
    output_formats: list
    capabilities_whitelist: list


@dataclass
class CapsuleExport:
    spec_version: str
    id: str
    name: str
    version: str
    tenant: str
    description: str
    status: str
    parent_id: str | None
    soul: CapsuleSoulExport
    brain: CapsuleBrainExport
    hands: CapsuleHandsExport
    memory_pointer: CapsuleMemoryPointerExport
    body: CapsuleBodyExport
    governance: CapsuleGovernanceExport
    neuromodulator_state: dict
    voyant_extensions: CapsuleVoyantExtensionsExport
    created_at: str
    updated_at: str


@dataclass
class CapsuleInstanceExport:
    id: str
    session_id: str
    state: dict
    status: str
    started_at: str
    completed_at: str | None


@dataclass
class CapsuleBundleExport:
    export_version: str = "capsule-v2"
    exported_at: str = ""
    export_checksum: str = ""
    capsule: CapsuleExport | None = None
    instances: list = field(default_factory=list)


def export_capsule(
    capsule_id: UUID,
    include_instances: bool = True,
) -> dict:
    """Export a complete Capsule bundle."""
    capsule = Capsule.objects.select_related("constitution", "parent").get(id=capsule_id)

    logger.info(
        "Exporting Capsule %s:%s (tenant=%s)",
        capsule.name,
        capsule.version,
        capsule.tenant_id,
    )

    bundle = CapsuleBundleExport(
        export_version="capsule-v2",
        exported_at=datetime.now(UTC).isoformat(),
        capsule=_export_capsule_core(capsule),
    )

    if include_instances:
        bundle.instances = _export_instances(capsule)

    export_dict = _bundle_to_dict(bundle)
    export_dict["export_checksum"] = _compute_checksum(export_dict)

    logger.info(
        "Capsule export complete: %s:%s, checksum=%s",
        capsule.name,
        capsule.version,
        export_dict["export_checksum"][:16],
    )
    return export_dict


def export_tenant_capsules(tenant_id: str) -> dict:
    """Export all active capsules for a tenant."""
    # VOY-ARCH-LAW-00 §7 (no fallbacks): an absent tenant is REFUSED with a
    # named reason — an export is never labeled with an invented tenant.
    if not (tenant_id or "").strip():
        raise ValueError(
            "Export requested with no tenant claim (tenant_id); "
            "refusing to export capsules into an unclaimed tenant"
        )
    capsules = Capsule.objects.filter(tenant_id=tenant_id, status=Capsule.STATUS_ACTIVE)
    exports = []
    for capsule in capsules:
        try:
            exports.append(export_capsule(capsule.id, include_instances=False))
        except Exception as e:
            logger.error("Failed to export capsule %s: %s", capsule.id, e)

    export = {
        "tenant_export_version": "capsule-v2",
        "tenant": tenant_id,
        "exported_at": datetime.now(UTC).isoformat(),
        "capsule_count": len(exports),
        "capsules": exports,
    }
    export["export_checksum"] = _compute_checksum(export)
    return export


def verify_export_checksum(export_data: dict) -> bool:
    """Verify the integrity of an export bundle."""
    stored = export_data.get("export_checksum", "")
    computed = _compute_checksum(export_data)
    return stored == computed


def _export_capsule_core(capsule: Capsule) -> CapsuleExport:
    """Export core Capsule data in the somaAgent01 capsule-v2 shape."""
    # VOY-ARCH-LAW-00 §7 (no fallbacks): a capsule with no tenant claim is a
    # broken identity — the export FAILS loudly with a named error. It is
    # never exported into an invented "default" tenant.
    if not (capsule.tenant_id or "").strip():
        raise ValueError(
            f"Capsule {capsule.id} has no tenant claim (tenant_id); "
            "refusing to export a capsule into an unclaimed tenant"
        )
    mp = capsule.memory_pointer or {}
    brain = capsule.brain or {}
    return CapsuleExport(
        spec_version="capsule-v2",
        id=str(capsule.id),
        name=capsule.name,
        version=capsule.version,
        tenant=capsule.tenant_id,
        description=capsule.description,
        status=capsule.status,
        parent_id=str(capsule.parent.id) if capsule.parent else None,
        soul=CapsuleSoulExport(
            system_prompt=capsule.system_prompt,
            personality_traits=capsule.personality_traits,
            neuromodulator_baseline=capsule.neuromodulator_baseline,
        ),
        brain=CapsuleBrainExport(
            chat_model=brain.get("chat_model", {}),
            image_model=brain.get("image_model", {}),
            voice_model=brain.get("voice_model", {}),
            browser_model=brain.get("browser_model", {}),
            iq_knobs=brain.get("iq_knobs", {}),
        ),
        hands=CapsuleHandsExport(
            tool_registry={
                c.name: {
                    "name": c.name,
                    "description": c.description,
                    "schema": c.schema,
                    "config": c.config,
                }
                for c in capsule.capabilities.filter(is_enabled=True)
            },
            tool_policy=capsule.tool_policy,
        ),
        memory_pointer=CapsuleMemoryPointerExport(
            # The memory pointer's tenant is its own stated claim, else the
            # capsule's verified tenant claim — never an invented "default"
            # tenant (VOY-ARCH-LAW-00 §7; the capsule tenant is non-empty by
            # the refusal guard above).
            tenant=mp.get("tenant") or capsule.tenant_id,
            namespace=mp.get("namespace", f"agent_{str(capsule.id)[:8]}_chat_history"),
            recall_limit=mp.get("recall_limit", 10),
            similarity_threshold=mp.get("similarity_threshold", 0.7),
        ),
        body=CapsuleBodyExport(
            resource_limits=capsule.resource_limits,
        ),
        governance=CapsuleGovernanceExport(
            constitution_ref=capsule.constitution_ref,
            registry_signature=capsule.registry_signature,
            certified_at=(capsule.certified_at.isoformat() if capsule.certified_at else None),
        ),
        neuromodulator_state=capsule.neuromodulator_state,
        voyant_extensions=CapsuleVoyantExtensionsExport(
            capsule_type=capsule.capsule_type,
            execution_graph=capsule.execution_graph,
            parameters_schema=capsule.parameters_schema,
            rbac_rules=capsule.rbac_rules,
            output_formats=capsule.output_formats,
            capabilities_whitelist=capsule.capabilities_whitelist,
        ),
        created_at=capsule.created_at.isoformat() if capsule.created_at else "",
        updated_at=capsule.updated_at.isoformat() if capsule.updated_at else "",
    )


def _export_instances(capsule: Capsule) -> list:
    instances = CapsuleInstance.objects.filter(capsule=capsule)
    return [
        {
            "id": str(inst.id),
            "session_id": inst.session_id,
            "state": inst.state,
            "status": inst.status,
            "started_at": inst.started_at.isoformat() if inst.started_at else "",
            "completed_at": (inst.completed_at.isoformat() if inst.completed_at else None),
        }
        for inst in instances
    ]


def _bundle_to_dict(bundle: CapsuleBundleExport) -> dict:
    def convert(obj: Any) -> Any:
        if hasattr(obj, "__dataclass_fields__"):
            return {k: convert(v) for k, v in asdict(obj).items()}
        if isinstance(obj, list):
            return [convert(item) for item in obj]
        if isinstance(obj, dict):
            return {k: convert(v) for k, v in obj.items()}
        return obj

    return convert(bundle)


def _compute_checksum(data: dict) -> str:
    data_copy = {k: v for k, v in data.items() if k != "export_checksum"}
    json_bytes = json.dumps(data_copy, sort_keys=True, default=str).encode("utf-8")
    return hashlib.sha256(json_bytes).hexdigest()
