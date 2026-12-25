"""
Pydantic schemas for Capsule validation.

ISO/IEC 29148 compliant input/output contracts.
"""

from __future__ import annotations

from enum import StrEnum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator


class CapsuleStatus(StrEnum):
    DRAFT = "draft"
    CERTIFIED = "certified"
    ACTIVE = "active"
    ARCHIVED = "archived"
    SUSPENDED = "suspended"


class CapsuleInstanceStatus(StrEnum):
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    TERMINATED = "terminated"


class StepRetryPolicy(BaseModel):
    max_attempts: int = Field(default=3, ge=1, le=10)
    backoff_seconds: int = Field(default=5, ge=1, le=300)


class ExecutionStep(BaseModel):
    step_id: str = Field(..., min_length=1, max_length=128)
    action: str = Field(..., min_length=1, max_length=256)
    condition: str | None = None
    params: dict[str, Any] = Field(default_factory=dict)
    inputs: dict[str, str] = Field(default_factory=dict)
    outputs: dict[str, str] = Field(default_factory=dict)
    retry_policy: StepRetryPolicy = Field(default_factory=StepRetryPolicy)
    timeout_seconds: int = Field(default=60, ge=1, le=3600)

    @field_validator("step_id")
    @classmethod
    def validate_step_id(cls, v: str) -> str:
        if not v.replace("_", "").replace("-", "").isalnum():
            raise ValueError("step_id must be alphanumeric with _ or - only")
        return v


class ParameterSchema(BaseModel):
    type: str = Field(..., pattern=r"^(string|integer|number|boolean|array|object|daterange)$")
    required: bool = Field(default=False)
    default: Any = None
    description: str = Field(default="")
    options: list[Any] | None = None


class RoleCaps(BaseModel):
    max_breadth: int | None = Field(default=None, ge=1, le=100)
    max_depth: int | None = Field(default=None, ge=1, le=10)
    allowed_actions: list[str] | None = None
    blocked_actions: list[str] | None = None


class AdminOverrideRule(BaseModel):
    audited: bool = True
    requires_justification: bool = True


class CapsuleRBAC(BaseModel):
    required_permission: str = Field(..., min_length=1)
    viewer_blocked: bool = True
    analyst_caps: RoleCaps | None = None
    engineer_caps: RoleCaps | None = None
    admin_override: AdminOverrideRule | None = None


class CapsuleSoul(BaseModel):
    system_prompt: str = Field(default="")
    personality_traits: dict[str, float] = Field(default_factory=dict)
    neuromodulator_baseline: dict[str, float] = Field(default_factory=dict)


class CapsuleBrain(BaseModel):
    """somaAgent01 capsule-v2 brain: model bindings + IQ knobs."""

    chat_model: dict[str, Any] = Field(default_factory=dict)
    image_model: dict[str, Any] = Field(default_factory=dict)
    voice_model: dict[str, Any] = Field(default_factory=dict)
    browser_model: dict[str, Any] = Field(default_factory=dict)
    iq_knobs: dict[str, Any] = Field(default_factory=dict)


class CapsuleHands(BaseModel):
    """somaAgent01 capsule-v2 hands: tool registry + tool policy."""

    tool_registry: dict[str, Any] = Field(default_factory=dict)
    tool_policy: dict[str, Any] = Field(default_factory=dict)


class CapsuleMemoryPointer(BaseModel):
    """somaAgent01 capsule-v2 memory pointer (reference, not payload).

    ``tenant`` defaults to honest empty — a memory tenant is never invented
    (VOY-ARCH-LAW-00 §7). Export resolves an un-named memory tenant to the
    capsule's own verified tenant claim and REFUSES a capsule whose tenant is
    unset; an empty value here is an honest "not stated", never ``"default"``.
    """

    tenant: str = Field(default="")
    namespace: str = Field(default="")
    recall_limit: int = Field(default=10, ge=0)
    similarity_threshold: float = Field(default=0.7, ge=0.0, le=1.0)


class CapsuleBody(BaseModel):
    """Voyant extension body — fields below marked 'Voyant extension' are
    outside the somaAgent01 capsule-v2 core (v2 body carries resource_limits only)."""

    capsule_type: str = Field(
        default="voyant.intelligence_recipe",
        description="Voyant extension: capsule recipe type",
    )
    capabilities_whitelist: list[str] = Field(default_factory=list)
    resource_limits: dict[str, Any] = Field(default_factory=dict)
    json_schema: dict[str, Any] = Field(default_factory=dict)
    config: dict[str, Any] = Field(default_factory=dict)
    execution_graph: list[ExecutionStep] = Field(
        default_factory=list,
        description="Voyant extension: ordered execution steps",
    )
    parameters: dict[str, ParameterSchema] = Field(
        default_factory=dict,
        description="Voyant extension: run parameter declarations",
    )
    rbac: CapsuleRBAC = Field(
        default_factory=lambda: CapsuleRBAC(required_permission="execute:research"),
        description="Voyant extension: execution permission requirement",
    )
    output_formats: list[str] = Field(
        default_factory=lambda: ["pdf", "markdown"],
        description="Voyant extension: permitted output formats",
    )
    triggers: list[dict[str, Any]] = Field(default_factory=list)

    @field_validator("output_formats")
    @classmethod
    def validate_output_formats(cls, v: list[str]) -> list[str]:
        allowed = {"pdf", "xlsx", "csv", "markdown", "parquet", "json"}
        invalid = set(v) - allowed
        if invalid:
            raise ValueError(f"Invalid output formats: {invalid}. Allowed: {allowed}")
        return v


class CapsuleGovernance(BaseModel):
    constitution_ref: dict[str, Any] = Field(default_factory=dict)
    registry_signature: str | None = None
    certified_at: str | None = None


class CapsuleCreateRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    version: str = Field(default="1.0.0", max_length=50)
    description: str = Field(default="", max_length=5000)
    soul: CapsuleSoul = Field(default_factory=CapsuleSoul)
    brain: CapsuleBrain = Field(default_factory=CapsuleBrain)
    hands: CapsuleHands = Field(default_factory=CapsuleHands)
    memory_pointer: CapsuleMemoryPointer = Field(default_factory=CapsuleMemoryPointer)
    neuromodulator_state: dict[str, Any] = Field(default_factory=dict)
    body: CapsuleBody = Field(default_factory=CapsuleBody)

    model_config = ConfigDict(extra="forbid")


class CapsuleUpdateRequest(BaseModel):
    description: str | None = None
    soul: CapsuleSoul | None = None
    brain: CapsuleBrain | None = None
    hands: CapsuleHands | None = None
    memory_pointer: CapsuleMemoryPointer | None = None
    neuromodulator_state: dict[str, Any] | None = None
    body: CapsuleBody | None = None

    model_config = ConfigDict(extra="forbid")


class CapsuleRunRequest(BaseModel):
    installation_id: str = Field(..., min_length=1)
    parameter_values: dict[str, Any] = Field(default_factory=dict)
    tenant_id: str | None = None

    model_config = ConfigDict(extra="forbid")


class CapsuleInstallRequest(BaseModel):
    capsule_id: str = Field(..., min_length=1)
    parameter_overrides: dict[str, Any] = Field(default_factory=dict)
    tenant_id: str | None = None

    model_config = ConfigDict(extra="forbid")


class CapsuleResponse(BaseModel):
    id: str
    name: str
    version: str
    description: str
    status: str
    capsule_type: str
    created_at: str
    updated_at: str


class CapsuleInstanceResponse(BaseModel):
    id: str
    capsule_id: str
    capsule_name: str
    status: str
    job_urn: str
    triggered_by: str
    started_at: str
    completed_at: str | None = None


class CapsuleExecutionResult(BaseModel):
    job_urn: str
    status: str
    dispatch_type: str
    message: str


class CapsuleDiscoverResponse(BaseModel):
    id: str
    name: str
    version: str
    description: str
    capsule_type: str
    parameters: dict[str, ParameterSchema]
    rbac: CapsuleRBAC
    install_count: int


class ImportResult(BaseModel):
    success: bool
    capsule_id: str | None = None
    error: str | None = None
    warnings: list[str] = Field(default_factory=list)
