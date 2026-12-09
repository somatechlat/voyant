"""Django-Ninja request/response schemas for the governance API."""

from __future__ import annotations

from typing import Any

from ninja import Field, Schema


class GovernanceSearchResult(Schema):
    urn: str
    name: str
    type: str
    description: str | None = None
    platform: str | None = None
    tags: list[str] = Field(default_factory=list)


class SearchResponse(Schema):
    results: list[GovernanceSearchResult]
    total: int


class LineageNode(Schema):
    urn: str
    name: str
    type: str
    platform: str | None = None


class LineageEdge(Schema):
    source: str
    target: str
    type: str


class LineageResponse(Schema):
    nodes: list[LineageNode]
    edges: list[LineageEdge]


class SchemaField(Schema):
    name: str
    type: str
    nullable: bool = True
    description: str | None = None


class SchemaResponse(Schema):
    urn: str
    fields: list[SchemaField]


class QuotaTierInfo(Schema):
    tier_id: str
    name: str
    max_jobs_per_day: int
    max_artifacts_gb: float
    max_sources: int
    max_concurrent_jobs: int


class QuotaUsageStatus(Schema):
    tenant_id: str
    tier: str
    jobs_today: int
    jobs_limit: int
    jobs_remaining: int
    artifacts_gb: float
    artifacts_limit_gb: float
    sources_count: int
    sources_limit: int
    concurrent_jobs: int
    concurrent_limit: int


class SetTierRequest(Schema):
    tier: str


# ---------------------------------------------------------------------------
# RLS Check & Policies (GOV-F-003)
# ---------------------------------------------------------------------------


class RLSCheckRequest(Schema):
    """Request body for the RLS query-check endpoint."""

    sql: str = Field(..., description="The SQL query to validate against RLS policies")
    user_id: str | None = Field(None, description="User ID to evaluate policies for")
    user_roles: list[str] = Field(
        default_factory=list, description="Roles of the requesting user"
    )


class RLSCheckResponse(Schema):
    """Response for the RLS query-check endpoint."""

    allowed: bool
    applied_policies: int = 0
    injected_filters: list[str] = Field(default_factory=list)
    modified_sql: str | None = None
    reason: str | None = None


class RLSPolicyItem(Schema):
    id: str
    name: str
    table_name: str
    column_name: str = ""
    filter_type: str
    filter_config: dict[str, Any] = Field(default_factory=dict)
    applies_to_roles: list[str] = Field(default_factory=list)
    status: str


# ---------------------------------------------------------------------------
# Column Masking (GOV-F-004)
# ---------------------------------------------------------------------------


class ColumnMaskItem(Schema):
    id: str
    name: str
    table_name: str
    column_name: str
    mask_type: str
    mask_config: dict[str, Any] = Field(default_factory=dict)
    applies_to_roles: list[str] = Field(default_factory=list)
    exempt_roles: list[str] = Field(default_factory=list)
    status: str


# ---------------------------------------------------------------------------
# SecurityPolicy CRUD (GOV-F-006)
# ---------------------------------------------------------------------------


class SecurityPolicyItem(Schema):
    id: str
    name: str
    description: str = ""
    status: str
    table_name: str
    column_name: str = ""
    filter_expression: str
    roles: list[str] = Field(default_factory=list)


class SecurityPolicyCreateRequest(Schema):
    name: str
    description: str = ""
    table_name: str
    column_name: str = ""
    filter_expression: str
    roles: list[str] = Field(default_factory=list)
    status: str = "active"


class SecurityPolicyUpdateRequest(Schema):
    name: str | None = None
    description: str | None = None
    table_name: str | None = None
    column_name: str | None = None
    filter_expression: str | None = None
    roles: list[str] | None = None
    status: str | None = None


# ---------------------------------------------------------------------------
# ColumnMask CRUD (GOV-F-007)
# ---------------------------------------------------------------------------


class ColumnMaskDefItem(Schema):
    id: str
    name: str
    description: str = ""
    status: str
    table_name: str
    column_name: str
    mask_type: str
    mask_config: dict[str, Any] = Field(default_factory=dict)
    roles: list[str] = Field(default_factory=list)
    exempt_roles: list[str] = Field(default_factory=list)


class ColumnMaskCreateRequest(Schema):
    name: str
    description: str = ""
    table_name: str
    column_name: str
    mask_type: str  # null / hash / partial / redact
    mask_config: dict[str, Any] = Field(default_factory=dict)
    roles: list[str] = Field(default_factory=list)
    exempt_roles: list[str] = Field(default_factory=list)
    status: str = "active"


class ColumnMaskUpdateRequest(Schema):
    name: str | None = None
    description: str | None = None
    table_name: str | None = None
    column_name: str | None = None
    mask_type: str | None = None
    mask_config: dict[str, Any] | None = None
    roles: list[str] | None = None
    exempt_roles: list[str] | None = None
    status: str | None = None


# ---------------------------------------------------------------------------
# Catalog Browser (GOV-F-008)
# ---------------------------------------------------------------------------


class CatalogColumnItem(Schema):
    name: str
    type: str
    nullable: bool = True
    description: str | None = None


class CatalogTableItem(Schema):
    name: str
    column_count: int = 0
    columns: list[CatalogColumnItem] = Field(default_factory=list)


class CatalogDatabaseItem(Schema):
    name: str
    table_count: int = 0
    tables: list[CatalogTableItem] = Field(default_factory=list)


class CatalogResponse(Schema):
    databases: list[CatalogDatabaseItem]


# ---------------------------------------------------------------------------
# Lineage Graph (GOV-F-009)
# ---------------------------------------------------------------------------


class LineageGraphNode(Schema):
    id: str
    type: str
    name: str


class LineageGraphEdge(Schema):
    source: str
    target: str
    type: str


class LineageGraphResponse(Schema):
    nodes: list[LineageGraphNode]
    edges: list[LineageGraphEdge]
    stats: dict[str, int]


# ---------------------------------------------------------------------------
# GDPR Right-to-Deletion (GOV-F-010)
# ---------------------------------------------------------------------------


class GDPRDeleteRequest(Schema):
    """Request to trigger GDPR right-to-deletion."""

    user_id: str = Field(..., description="User ID whose data should be erased")


class GDPRDeleteResponse(Schema):
    """Response after triggering GDPR deletion workflow."""

    workflow_id: str
    tenant_id: str
    user_id: str
    status: str
    message: str


class GDPRStatusResponse(Schema):
    """Status of an in-progress GDPR deletion workflow."""

    workflow_id: str
    status: str
    result: dict[str, Any] | None = None
    error: str | None = None


# ---------------------------------------------------------------------------
# Cell-Level Security (GOV-F-011)
# ---------------------------------------------------------------------------


class CellSecurityPolicyItem(Schema):
    id: str
    name: str
    description: str = ""
    status: str
    table_name: str
    column_name: str
    row_condition: dict[str, Any] = Field(default_factory=dict)
    viewer_condition: dict[str, Any] = Field(default_factory=dict)
    decision: str
    mask_value: str = "***"
    priority: int = 100


class CellSecurityPolicyCreateRequest(Schema):
    name: str
    description: str = ""
    table_name: str
    column_name: str
    row_condition: dict[str, Any] = Field(default_factory=dict)
    viewer_condition: dict[str, Any] = Field(default_factory=dict)
    decision: str = "mask"
    mask_value: str = "***"
    priority: int = 100
    status: str = "active"


class CellSecurityPolicyUpdateRequest(Schema):
    name: str | None = None
    description: str | None = None
    table_name: str | None = None
    column_name: str | None = None
    row_condition: dict[str, Any] | None = None
    viewer_condition: dict[str, Any] | None = None
    decision: str | None = None
    mask_value: str | None = None
    priority: int | None = None
    status: str | None = None


class CellAccessCheckRequest(Schema):
    """Request to evaluate cell-level access."""
    table_name: str = Field(..., description="Table name")
    column_name: str = Field(..., description="Column name")
    row_data: dict[str, Any] = Field(
        default_factory=dict, description="Row data for condition evaluation"
    )
    user_attributes: dict[str, Any] = Field(
        default_factory=dict,
        description="Viewer attributes (id, roles, department, etc.)",
    )


class CellAccessCheckResponse(Schema):
    """Response for cell-level access check."""
    decision: str
    policy_name: str | None = None
    table_name: str
    column_name: str


# ---------------------------------------------------------------------------
# ABAC Policies (GOV-F-012)
# ---------------------------------------------------------------------------


class ABACPolicyItem(Schema):
    id: str
    name: str
    description: str = ""
    status: str
    subject_attributes: dict[str, Any] = Field(default_factory=dict)
    resource_attributes: dict[str, Any] = Field(default_factory=dict)
    environment_attributes: dict[str, Any] = Field(default_factory=dict)
    decision: str
    priority: int = 100


class ABACPolicyCreateRequest(Schema):
    name: str
    description: str = ""
    subject_attributes: dict[str, Any] = Field(default_factory=dict)
    resource_attributes: dict[str, Any] = Field(default_factory=dict)
    environment_attributes: dict[str, Any] = Field(default_factory=dict)
    decision: str = "deny"
    priority: int = 100
    status: str = "active"


class ABACPolicyUpdateRequest(Schema):
    name: str | None = None
    description: str | None = None
    subject_attributes: dict[str, Any] | None = None
    resource_attributes: dict[str, Any] | None = None
    environment_attributes: dict[str, Any] | None = None
    decision: str | None = None
    priority: int | None = None
    status: str | None = None


class ABACEvaluateRequest(Schema):
    """Request to evaluate ABAC policies."""
    subject: dict[str, Any] = Field(
        default_factory=dict,
        description="Subject attributes (id, roles, department, etc.)",
    )
    resource: dict[str, Any] = Field(
        default_factory=dict,
        description="Resource attributes (type, classification, etc.)",
    )
    environment: dict[str, Any] = Field(
        default_factory=dict,
        description="Environment attributes (ip_address, time, etc.)",
    )


class ABACEvaluateResponse(Schema):
    """Response for ABAC evaluation."""
    decision: str
    subject: dict[str, Any] = Field(default_factory=dict)
    resource: dict[str, Any] = Field(default_factory=dict)
