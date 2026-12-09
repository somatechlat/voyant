"""Ontology API — request/response Ninja schemas.

Schema classes moved verbatim from apps/ontology/api.py.
"""

from __future__ import annotations

from typing import Any

from ninja import Schema

# ── Schemas ──────────────────────────────────────────────────────────────────


class ObjectTypeOut(Schema):
    id: str
    name: str
    description: str
    version: int
    property_count: int = 0
    instance_count: int = 0
    tenant_id: str
    created_at: str


class PropertyOut(Schema):
    id: str
    name: str
    property_type: str
    required: bool
    default_value: Any = None
    validation_rules: Any = None
    metadata: dict[str, Any] = {}


class InterfaceOut(Schema):
    id: str
    name: str
    description: str
    version: int
    required_properties: list[dict] = []
    optional_properties: list[dict] = []
    implementing_count: int = 0
    tenant_id: str


class StructTypeOut(Schema):
    id: str
    name: str
    description: str
    version: int
    fields: list[dict] = []
    tenant_id: str


class SharedPropertyOut(Schema):
    id: str
    name: str
    property_type: str
    description: str
    used_by_count: int = 0
    tenant_id: str


class ValueTypeOut(Schema):
    id: str
    name: str
    base_type: str
    version: int
    constraints: dict = {}
    is_system: bool = False
    tenant_id: str


class ActionTypeOut(Schema):
    id: str
    name: str
    description: str
    status: str
    version: int
    target_object_type: str | None = None
    parameters: list[dict] = []
    rules: list[dict] = []
    side_effects: list[dict] = []
    undoable: bool = False
    tenant_id: str


class FunctionOut(Schema):
    id: str
    name: str
    description: str
    status: str
    version: int
    language: str
    entry_point: str
    attached_to_type: str | None = None
    attached_to_action: str | None = None
    tenant_id: str


class ObjectOut(Schema):
    id: str
    object_type: str
    properties: dict[str, Any] = {}
    version: int
    tenant_id: str


class LinkOut(Schema):
    id: str
    link_type: str
    source_object: str
    target_object: str
    properties: dict[str, Any] = {}
    tenant_id: str


class CreateObjectTypeIn(Schema):
    name: str
    description: str = ""
    properties: list[dict[str, Any]] = []


class CreateInterfaceIn(Schema):
    name: str
    description: str = ""
    required_properties: list[dict] = []
    optional_properties: list[dict] = []


class CreateStructTypeIn(Schema):
    name: str
    description: str = ""
    fields: list[dict] = []


class CreateSharedPropertyIn(Schema):
    name: str
    property_type: str
    description: str = ""
    default_value: Any = None
    validation_rules: Any = None


class CreateValueTypeIn(Schema):
    name: str
    base_type: str
    description: str = ""
    constraints: dict = {}


class CreateActionTypeIn(Schema):
    name: str
    description: str = ""
    target_object_type_id: str | None = None
    parameters: list[dict] = []
    rules: list[dict] = []
    side_effects: list[dict] = []
    undoable: bool = False
    required_permission: str = ""


class CreateFunctionIn(Schema):
    name: str
    description: str = ""
    language: str = "python"
    source_code: str = ""
    entry_point: str = "handler"
    input_schema: dict = {}
    output_schema: dict = {}
    attached_to_type_id: str | None = None
    attached_to_action_id: str | None = None
    timeout_seconds: int = 30
    memory_limit_mb: int = 128


class UpdateObjectTypeIn(Schema):
    name: str | None = None
    description: str | None = None
    properties: list[dict[str, Any]] | None = None


class UpdateInterfaceIn(Schema):
    name: str | None = None
    description: str | None = None
    required_properties: list[dict] | None = None
    optional_properties: list[dict] | None = None


class UpdateStructTypeIn(Schema):
    name: str | None = None
    description: str | None = None
    fields: list[dict] | None = None


class UpdateSharedPropertyIn(Schema):
    name: str | None = None
    property_type: str | None = None
    description: str | None = None
    default_value: Any = None
    validation_rules: Any = None


class UpdateValueTypeIn(Schema):
    name: str | None = None
    description: str | None = None
    base_type: str | None = None
    constraints: dict | None = None


class UpdateActionTypeIn(Schema):
    name: str | None = None
    description: str | None = None
    status: str | None = None
    target_object_type_id: str | None = None
    parameters: list[dict] | None = None
    rules: list[dict] | None = None
    side_effects: list[dict] | None = None
    undoable: bool | None = None
    required_permission: str | None = None


class UpdateFunctionIn(Schema):
    name: str | None = None
    description: str | None = None
    status: str | None = None
    language: str | None = None
    source_code: str | None = None
    entry_point: str | None = None
    input_schema: dict | None = None
    output_schema: dict | None = None
    attached_to_type_id: str | None = None
    attached_to_action_id: str | None = None
    timeout_seconds: int | None = None
    memory_limit_mb: int | None = None


class CreateObjectIn(Schema):
    object_type_id: str
    properties: dict[str, Any] = {}


class UpdateObjectIn(Schema):
    properties: dict[str, Any]
    version: int | None = None


class BatchCreateIn(Schema):
    object_type_id: str
    items: list[dict[str, Any]]


class UpsertIn(Schema):
    object_type_id: str
    key_property: str
    items: list[dict[str, Any]]


class CreateLinkTypeIn(Schema):
    name: str
    source_object_type_id: str
    target_object_type_id: str
    cardinality: str = "one_to_many"
    description: str = ""
    properties_schema: dict | None = None
    inverse_name: str = ""


class UpdateLinkTypeIn(Schema):
    name: str | None = None
    description: str | None = None
    properties_schema: dict | None = None
    inverse_name: str | None = None


class CreateLinkIn(Schema):
    link_type_id: str
    source_object_id: str
    target_object_id: str
    properties: dict[str, Any] = {}


class TraverseIn(Schema):
    link_type_name: str | None = None
    direction: str = "outgoing"
    max_depth: int = 1


class PIIDetectionOut(Schema):
    column: str
    pii_type: str
    confidence: float
    method: str


class PIIDetectIn(Schema):
    dataset_columns: list[str]
    sample_data: dict[str, list[Any]]
    dataset_urn: str = ""


class QualityScoreOut(Schema):
    id: str
    dataset_id: str
    overall: float
    completeness: float
    uniqueness: float
    timeliness: float
    consistency: float
    accuracy: float
    computed_at: str
    tenant_id: str


class QualityReportOut(Schema):
    dataset_id: str
    score: dict[str, float]
    row_count: int
    column_count: int
    columns: list[dict[str, Any]]


class ComputeQualityIn(Schema):
    columns: list[str]
    rows: list[list[Any]]
    key_columns: list[str] = []
    column_types: dict[str, str] = {}
    value_ranges: dict[str, list[float]] = {}  # [min, max]
    expected_update_hours: float = 24.0


class AggregationIn(Schema):
    """Request body for an aggregation query against an object type."""

    group_by: list[str] = []
    aggregations: list[dict[str, Any]] = []
    filter: dict[str, Any] | None = None
    having: dict[str, Any] | None = None
    sort: list[dict[str, str]] | None = None
    limit: int = 1000


class InterfaceQueryIn(Schema):
    """Request body for a cross-type interface query."""

    filter: dict[str, Any] | None = None
    sort: list[dict[str, str]] | None = None
    limit: int = 100
    cursor: dict[str, Any] | None = None
    select: list[str] | None = None


class ObjectTypeGroupIn(Schema):
    name: str
    description: str = ""
    color: str = "#6B7280"
    icon: str = ""
    order: int = 0


class ObjectTypeGroupOut(Schema):
    id: str
    name: str
    description: str
    color: str
    icon: str
    order: int
    object_type_count: int
    created_at: str
    updated_at: str
