"""
Capsule Import Service.

Imports Capsule bundles from backup or transfer. Accepts the somaAgent01
``capsule-v2`` core shape (soul / brain / hands / memory_pointer / body /
governance / neuromodulator_state + ``voyant_extensions``) and legacy
Voyant 1.0.0 bundles (mapped into the same fields on import).
"""

from __future__ import annotations

import logging
from datetime import UTC, datetime

from django.db import transaction

from apps.capsules.models import Capsule
from apps.capsules.services.capsule_export import verify_export_checksum

logger = logging.getLogger(__name__)


class ImportResult:
    """Result of a capsule import operation."""

    def __init__(
        self,
        success: bool,
        capsule: Capsule | None = None,
        error: str | None = None,
        warnings: list | None = None,
    ):
        self.success = success
        self.capsule = capsule
        self.error = error
        self.warnings = warnings or []

    def __repr__(self) -> str:
        if self.success:
            return f"ImportResult(success=True, capsule={self.capsule})"
        return f"ImportResult(success=False, error={self.error})"


def import_capsule(
    export_data: dict,
    target_tenant_id: str | None = None,
    target_realm: str = "",
    version_suffix: str = ".imported",
    skip_checksum: bool = False,
) -> ImportResult:
    """Import a Capsule from an export bundle.

    Creates a new Capsule in DRAFT status. Must be re-certified before activation.
    """
    warnings: list[str] = []

    if not skip_checksum:
        if not verify_export_checksum(export_data):
            return ImportResult(
                success=False,
                error="Export checksum verification failed. Data may be corrupted.",
            )

    capsule_data = export_data.get("capsule")
    if not capsule_data:
        return ImportResult(success=False, error="No capsule data in export bundle")

    # Tenant identity (VOY-ARCH-LAW-00 §7 — no fallbacks): the import lands in
    # the caller's target tenant, else the bundle's own stated tenant claim.
    # When neither states one the import is REFUSED with a named reason — a
    # capsule is never imported into an invented "default" tenant. Resolved
    # before the transaction so the refusal can never be softened by the
    # error channel below.
    tenant_id = (target_tenant_id or "").strip() or (capsule_data.get("tenant") or "").strip()
    if not tenant_id:
        return ImportResult(
            success=False,
            error=(
                "Capsule bundle states no tenant and no target tenant was given "
                "(tenant_id); refusing to import into an unclaimed tenant"
            ),
        )

    logger.info(
        "Importing Capsule %s:%s",
        capsule_data.get("name"),
        capsule_data.get("version"),
    )

    # Realm identity (VOY-ARCH-LAW-00 §7 — no fallbacks): the import lands in
    # the caller's stated target realm, else the bundle's own stated realm
    # claim. When neither states one the row carries an honest empty realm
    # (unclaimed, matching the TenantModel honest-empty contract) — a realm is
    # NEVER invented as "default".
    realm_id = (target_realm or "").strip() or (capsule_data.get("realm") or "").strip()

    try:
        with transaction.atomic():
            new_version = capsule_data.get("version", "1.0.0") + version_suffix

            # Resolve version conflict
            if Capsule.objects.filter(
                name=capsule_data.get("name"),
                version=new_version,
                tenant_id=tenant_id,
            ).exists():
                new_version = f"{new_version}.{datetime.now(UTC).strftime('%Y%m%d%H%M%S')}"
                warnings.append(f"Version conflict resolved: using {new_version}")

            soul = capsule_data.get("soul", {})
            body = capsule_data.get("body", {})
            brain = capsule_data.get("brain", {})
            hands = capsule_data.get("hands", {})
            memory_pointer = capsule_data.get("memory_pointer", {})
            ext = capsule_data.get("voyant_extensions")

            if ext is None:
                # Legacy Voyant 1.0.0 bundle: extensions lived inside body.
                warnings.append(
                    "Legacy 1.0.0 bundle: body fields mapped to capsule-v2 + voyant_extensions"
                )
                ext = {
                    "capsule_type": body.get("capsule_type", "voyant.intelligence_recipe"),
                    "execution_graph": body.get("execution_graph", []),
                    "parameters_schema": body.get("parameters", {}),
                    "rbac_rules": body.get("rbac", {}),
                    "output_formats": body.get("output_formats", ["pdf", "markdown"]),
                    "capabilities_whitelist": body.get("capabilities_whitelist", []),
                }

            # Validate imported realm matches target realm for non-public capsules
            import_realm = capsule_data.get("realm", realm_id)
            if import_realm != realm_id:
                warnings.append(
                    f"Imported capsule realm '{import_realm}' migrated to target realm '{realm_id}'"
                )

            new_capsule = Capsule.objects.create(
                name=capsule_data.get("name"),
                version=new_version,
                tenant_id=tenant_id,
                realm=realm_id,
                description=capsule_data.get("description", ""),
                status=Capsule.STATUS_DRAFT,
                system_prompt=soul.get("system_prompt", ""),
                personality_traits=soul.get("personality_traits", {}),
                neuromodulator_baseline=soul.get("neuromodulator_baseline", {}),
                # capsule-v2 core
                brain=brain,
                tool_policy=hands.get("tool_policy", {}),
                memory_pointer=memory_pointer,
                neuromodulator_state=capsule_data.get("neuromodulator_state", {}),
                # Voyant extensions
                capsule_type=ext.get("capsule_type", "voyant.intelligence_recipe"),
                execution_graph=ext.get("execution_graph", []),
                parameters_schema=ext.get("parameters_schema", {}),
                output_formats=ext.get("output_formats", ["pdf", "markdown"]),
                rbac_rules=ext.get("rbac_rules", {}),
                capabilities_whitelist=ext.get("capabilities_whitelist", []),
                resource_limits=body.get("resource_limits", {}),
                constitution=None,
                constitution_ref={},
                registry_signature=None,
                certified_at=None,
            )

            logger.info(
                "Created imported capsule: %s:%s (id=%s, status=DRAFT)",
                new_capsule.name,
                new_capsule.version,
                new_capsule.id,
            )

            return ImportResult(success=True, capsule=new_capsule, warnings=warnings)

    except Exception as e:
        logger.error("Capsule import failed: %s", str(e))
        return ImportResult(success=False, error=str(e), warnings=warnings)


def import_tenant_capsules(
    export_data: dict,
    target_tenant_id: str | None = None,
    target_realm: str = "",
) -> dict:
    """Import all capsules from a tenant export bundle."""
    result = {
        "successful_imports": [],
        "failed_imports": [],
        "success_count": 0,
        "failure_count": 0,
    }

    if not verify_export_checksum(export_data):
        result["failed_imports"].append({"error": "Tenant export checksum verification failed"})
        result["failure_count"] = 1
        return result

    # Tenant identity (VOY-ARCH-LAW-00 §7 — no fallbacks): the bundle lands in
    # the caller's target tenant, else the export bundle's own stated tenant.
    # When neither states one the import FAILS with a named reason — capsules
    # are never imported into an invented "default" tenant.
    tenant_id = (target_tenant_id or "").strip() or (export_data.get("tenant") or "").strip()
    if not tenant_id:
        result["failed_imports"].append(
            {
                "error": (
                    "Tenant export bundle states no tenant and no target tenant "
                    "was given (tenant_id); refusing to import into an unclaimed tenant"
                )
            }
        )
        result["failure_count"] = 1
        return result
    capsules = export_data.get("capsules", [])

    logger.info("Importing %d capsules for tenant: %s", len(capsules), tenant_id)

    for capsule_export in capsules:
        import_result = import_capsule(
            capsule_export,
            target_tenant_id=tenant_id,
            target_realm=target_realm,
            skip_checksum=True,
        )

        if import_result.success and import_result.capsule:
            result["successful_imports"].append(
                {
                    "name": import_result.capsule.name,
                    "version": import_result.capsule.version,
                    "id": str(import_result.capsule.id),
                }
            )
            result["success_count"] += 1
        else:
            result["failed_imports"].append(
                {"error": import_result.error, "warnings": import_result.warnings}
            )
            result["failure_count"] += 1

    logger.info(
        "Tenant import complete: %d succeeded, %d failed",
        result["success_count"],
        result["failure_count"],
    )
    return result
