"""Governance REST API endpoints."""

from __future__ import annotations

import logging
from typing import Any

import httpx
from ninja.errors import HttpError

from admin.common.messages import get_message
from apps.core.api_utils import auth_guard
from apps.core.config import get_settings
from apps.core.lib.tenant_quotas import (
    QuotaTier,
    ResourceType,
    get_quota_manager,
    get_usage_stats,
    set_tenant_tier,
)
from apps.core.middleware import get_tenant_id
from apps.governance.api_base import governance_router
from apps.governance.schemas import (
    GovernanceSearchResult,
    LineageEdge,
    LineageNode,
    LineageResponse,
    QuotaTierInfo,
    QuotaUsageStatus,
    SchemaField,
    SchemaResponse,
    SearchResponse,
    SetTierRequest,
)

logger = logging.getLogger(__name__)
settings = get_settings()

DATAHUB_SEARCH_QUERY = """
query search($input: SearchInput!) {
  search(input: $input) {
    total
    searchResults {
      entity {
        urn
        type
        ... on Dataset {
          name
          description
          platform { name }
          tags { tags { tag { name } } }
        }
      }
    }
  }
}
"""

DATAHUB_LINEAGE_QUERY = """
query lineage($urn: String!, $direction: LineageDirection!, $depth: Int!) {
  entity(urn: $urn) {
    urn
    ... on Dataset { name }
  }
  lineage(input: { urn: $urn, direction: $direction, depth: $depth }) {
    relationships {
      entity {
        urn
        type
        ... on Dataset {
          name
          platform { name }
        }
      }
      type
    }
  }
}
"""


async def _datahub_graphql(query: str, variables: dict[str, Any]) -> dict[str, Any]:
    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.post(
            f"{settings.datahub_gms_url}/api/graphql",
            json={"query": query, "variables": variables},
        )
        response.raise_for_status()
        data = response.json()

    if "errors" in data:
        logger.error("DataHub GraphQL errors: %s", data["errors"])
        raise HttpError(500, get_message("ERR_DATAHUB_QUERY_FAILED"))

    return data.get("data", {})


def _quota_usage_for_tenant(tenant_id: str) -> QuotaUsageStatus:
    manager = get_quota_manager()
    tier = manager.get_tenant_tier(tenant_id)
    policy = manager.get_policy(tenant_id)
    usage_map = {s.resource.value: s for s in get_usage_stats(tenant_id)}

    jobs_limit = policy.get_limit(ResourceType.JOBS_PER_DAY)
    artifacts_limit = policy.get_limit(ResourceType.TOTAL_STORAGE_MB)
    sources_limit = policy.get_limit(ResourceType.WORKFLOWS_PER_DAY)
    concurrent_limit = policy.get_limit(ResourceType.JOBS_CONCURRENT)

    jobs_usage = usage_map.get(ResourceType.JOBS_PER_DAY.value)
    artifacts_usage = usage_map.get(ResourceType.TOTAL_STORAGE_MB.value)
    sources_usage = usage_map.get(ResourceType.WORKFLOWS_PER_DAY.value)
    concurrent_usage = usage_map.get(ResourceType.JOBS_CONCURRENT.value)

    jobs_cap = int(jobs_limit.limit) if jobs_limit else 0
    jobs_now = int(jobs_usage.current_usage) if jobs_usage else 0
    artifacts_cap_mb = float(artifacts_limit.limit) if artifacts_limit else 0.0
    artifacts_now_mb = float(artifacts_usage.current_usage) if artifacts_usage else 0.0
    sources_cap = int(sources_limit.limit) if sources_limit else 0
    sources_now = int(sources_usage.current_usage) if sources_usage else 0
    concurrent_cap = int(concurrent_limit.limit) if concurrent_limit else 0
    concurrent_now = int(concurrent_usage.current_usage) if concurrent_usage else 0

    return QuotaUsageStatus(
        tenant_id=tenant_id,
        tier=tier.value,
        jobs_today=jobs_now,
        jobs_limit=jobs_cap,
        jobs_remaining=max(0, jobs_cap - jobs_now),
        artifacts_gb=round(artifacts_now_mb / 1024.0, 3),
        artifacts_limit_gb=round(artifacts_cap_mb / 1024.0, 3),
        sources_count=sources_now,
        sources_limit=sources_cap,
        concurrent_jobs=concurrent_now,
        concurrent_limit=concurrent_cap,
    )


def _policy_limit(policy, resource: ResourceType) -> float:
    limit_cfg = policy.get_limit(resource)
    if not limit_cfg:
        return 0.0
    return float(limit_cfg.limit)


@governance_router.get("/search", response=SearchResponse, auth=auth_guard)
async def search_metadata(request, query: str, types: str | None = None, limit: int = 10):
    try:
        data = await _datahub_graphql(
            DATAHUB_SEARCH_QUERY,
            {"input": {"type": "DATASET", "query": query, "start": 0, "count": limit}},
        )
        search_data = data.get("search", {})
        results: list[GovernanceSearchResult] = []

        for item in search_data.get("searchResults", []):
            entity = item.get("entity", {})
            tags = [t["tag"]["name"] for t in entity.get("tags", {}).get("tags", [])]
            results.append(
                GovernanceSearchResult(
                    urn=entity.get("urn", ""),
                    name=entity.get("name", ""),
                    type=entity.get("type", "DATASET"),
                    description=entity.get("description"),
                    platform=(entity.get("platform") or {}).get("name"),
                    tags=tags,
                )
            )

        return SearchResponse(results=results, total=search_data.get("total", 0))
    except HttpError:
        raise
    except Exception as exc:
        logger.exception("Search failed")
        raise HttpError(500, get_message("ERR_SYSTEM", error=str(exc))) from exc


@governance_router.get("/lineage/{urn}", response=LineageResponse, auth=auth_guard)
async def get_lineage(request, urn: str, direction: str = "both", depth: int = 3):
    try:
        nodes = [
            LineageNode(urn=urn, name=urn.split(",")[1] if "," in urn else urn, type="dataset")
        ]
        edges: list[LineageEdge] = []
        directions = ["UPSTREAM", "DOWNSTREAM"] if direction == "both" else [direction.upper()]

        for dir_enum in directions:
            data = await _datahub_graphql(
                DATAHUB_LINEAGE_QUERY,
                {"urn": urn, "direction": dir_enum, "depth": min(depth, 10)},
            )
            for rel in data.get("lineage", {}).get("relationships", []):
                entity = rel.get("entity", {})
                node_urn = entity.get("urn", "")
                nodes.append(
                    LineageNode(
                        urn=node_urn,
                        name=entity.get("name", node_urn),
                        type=entity.get("type", "dataset").lower(),
                        platform=(entity.get("platform") or {}).get("name"),
                    )
                )
                if dir_enum == "UPSTREAM":
                    edges.append(
                        LineageEdge(
                            source=node_urn,
                            target=urn,
                            type=rel.get("type", "PRODUCES"),
                        )
                    )
                else:
                    edges.append(
                        LineageEdge(
                            source=urn,
                            target=node_urn,
                            type=rel.get("type", "PRODUCES"),
                        )
                    )

        unique_nodes: list[LineageNode] = []
        seen = set()
        for node in nodes:
            if node.urn not in seen:
                seen.add(node.urn)
                unique_nodes.append(node)

        return LineageResponse(nodes=unique_nodes, edges=edges)
    except HttpError:
        raise
    except Exception as exc:
        logger.exception("Lineage failed")
        raise HttpError(500, get_message("ERR_SYSTEM", error=str(exc))) from exc


@governance_router.get("/schema/{urn}", response=SchemaResponse, auth=auth_guard)
async def get_schema(request, urn: str):
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(
                f"{settings.datahub_gms_url}/aspects/{urn}?aspect=schemaMetadata"
            )
        if response.status_code == 404:
            raise HttpError(404, get_message("ERR_SCHEMA_NOT_FOUND"))
        response.raise_for_status()

        schema_data = response.json().get("value", {}).get("schemaMetadata", {})
        fields = [
            SchemaField(
                name=field.get("fieldPath", ""),
                type=field.get("nativeDataType", "unknown"),
                nullable=field.get("nullable", True),
                description=field.get("description"),
            )
            for field in schema_data.get("fields", [])
        ]
        return SchemaResponse(urn=urn, fields=fields)
    except HttpError:
        raise
    except httpx.HTTPError as exc:
        logger.error("DataHub request failed: %s", exc)
        raise HttpError(503, get_message("ERR_DATAHUB_UNAVAILABLE")) from exc


@governance_router.get("/quotas/tiers", response=list[QuotaTierInfo], auth=auth_guard)
def list_quota_tiers(request):
    manager = get_quota_manager()
    tiers: list[QuotaTierInfo] = []
    for tier in QuotaTier:
        policy = manager.policies.get(tier)
        if not policy:
            continue
        tiers.append(
            QuotaTierInfo(
                tier_id=tier.value,
                name=tier.value,
                max_jobs_per_day=int(_policy_limit(policy, ResourceType.JOBS_PER_DAY)),
                max_artifacts_gb=round(
                    _policy_limit(policy, ResourceType.TOTAL_STORAGE_MB) / 1024.0, 3
                ),
                max_sources=int(_policy_limit(policy, ResourceType.WORKFLOWS_PER_DAY)),
                max_concurrent_jobs=int(_policy_limit(policy, ResourceType.JOBS_CONCURRENT)),
            )
        )
    return tiers


@governance_router.get("/quotas/usage", response=QuotaUsageStatus, auth=auth_guard)
def get_quota_usage(request):
    return _quota_usage_for_tenant(get_tenant_id(request))


@governance_router.get("/quotas/limits", response=QuotaUsageStatus, auth=auth_guard)
def get_quota_limits(request):
    return _quota_usage_for_tenant(get_tenant_id(request))


@governance_router.post("/quotas/set-tier", response=dict[str, str], auth=auth_guard)
def update_quota_tier(request, payload: SetTierRequest):
    tenant_id = get_tenant_id(request)
    try:
        tier = QuotaTier(payload.tier)
    except ValueError as exc:
        raise HttpError(400, get_message("ERR_INVALID_TIER", tier=payload.tier)) from exc
    set_tenant_tier(tenant_id, tier)
    return {"tenant_id": tenant_id, "tier": tier.value, "status": "updated"}


# ---------------------------------------------------------------------------
# Sibling section modules: their endpoints register on governance_router at
# import time and are re-exported here so original import paths keep working.
# ---------------------------------------------------------------------------


from apps.governance.api_abac import (  # noqa: E402, F401
    _abac_policy_to_item,
    abac_evaluate,
    create_abac_policy,
    delete_abac_policy,
    get_abac_policy,
    list_abac_policies,
    update_abac_policy,
)
from apps.governance.api_catalog import browse_catalog  # noqa: E402, F401
from apps.governance.api_cell_security import (  # noqa: E402, F401
    _cell_policy_to_item,
    cell_access_check,
    create_cell_security_policy,
    delete_cell_security_policy,
    get_cell_security_policy,
    list_cell_security_policies,
    update_cell_security_policy,
)
from apps.governance.api_classifications import (  # noqa: E402, F401
    create_classification,
    list_classifications,
)
from apps.governance.api_column_mask_defs import (  # noqa: E402, F401
    create_column_mask_def,
    delete_column_mask_def,
    get_column_mask_def,
    list_column_mask_defs,
    update_column_mask_def,
)
from apps.governance.api_exports import (  # noqa: E402, F401
    create_export_endpoint,
    get_derived_artifact,
    get_export_artifact,
    register_derived_artifact_endpoint,
    reimport_export_endpoint,
)
from apps.governance.api_gdpr import gdpr_delete, gdpr_status  # noqa: E402, F401
from apps.governance.api_lineage_graph import get_lineage_graph  # noqa: E402, F401
from apps.governance.api_markings import (  # noqa: E402, F401
    attach_marking_endpoint,
    check_gate,
    create_declassification_rule,
    declassify_endpoint,
    delete_marking_endpoint,
    filter_gate,
    get_lattice,
    join_endpoint,
    list_marking_attachments,
    list_rules,
)
from apps.governance.api_masks import (  # noqa: E402, F401
    create_column_mask,
    list_column_masks,
    list_masks,
)
from apps.governance.api_rls import (  # noqa: E402, F401
    create_row_security_policy,
    list_rls_policies,
    list_row_security_policies,
    rls_check,
)
from apps.governance.api_security_policies import (  # noqa: E402, F401
    create_security_policy,
    delete_security_policy,
    get_security_policy,
    list_security_policies,
    update_security_policy,
)
from apps.governance.schemas import (  # noqa: E402, F401
    ABACEvaluateRequest,
    ABACEvaluateResponse,
    ABACPolicyCreateRequest,
    ABACPolicyItem,
    ABACPolicyUpdateRequest,
    CatalogColumnItem,
    CatalogDatabaseItem,
    CatalogResponse,
    CatalogTableItem,
    CellAccessCheckRequest,
    CellAccessCheckResponse,
    CellSecurityPolicyCreateRequest,
    CellSecurityPolicyItem,
    CellSecurityPolicyUpdateRequest,
    ColumnMaskCreateRequest,
    ColumnMaskDefItem,
    ColumnMaskItem,  # noqa: E402, F401
    ColumnMaskUpdateRequest,
    GDPRDeleteRequest,
    GDPRDeleteResponse,
    GDPRStatusResponse,
    LineageGraphEdge,
    LineageGraphNode,
    LineageGraphResponse,
    RLSCheckRequest,
    RLSCheckResponse,
    RLSPolicyItem,
    SecurityPolicyCreateRequest,
    SecurityPolicyItem,
    SecurityPolicyUpdateRequest,
)
