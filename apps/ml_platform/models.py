"""
ML Platform — Django ORM Models.

MLflow-compatible models for experiment tracking, model registry,
and model serving. Part of Voyant v4.0 Phase 3.
"""

from __future__ import annotations

from django.db import models

from apps.core.models import TenantModel, UUIDModel


class Experiment(TenantModel, UUIDModel):
    """MLflow-compatible experiment for tracking ML runs."""

    name = models.CharField(max_length=255, db_index=True)
    description = models.TextField(blank=True, default="")
    tags = models.JSONField(default=dict, blank=True)
    artifact_location = models.CharField(max_length=512, blank=True)

    class Meta(TenantModel.Meta, UUIDModel.Meta):
        db_table = "ml_experiment"
        unique_together = [("tenant_id", "name")]

    def __str__(self) -> str:
        return f"Experiment({self.name})"


class Run(TenantModel, UUIDModel):
    """Individual ML experiment run."""

    STATUS_RUNNING = "running"
    STATUS_FINISHED = "finished"
    STATUS_FAILED = "failed"
    STATUS_KILLED = "killed"
    STATUS_CHOICES = [
        (STATUS_RUNNING, "Running"),
        (STATUS_FINISHED, "Finished"),
        (STATUS_FAILED, "Failed"),
        (STATUS_KILLED, "Killed"),
    ]

    experiment = models.ForeignKey(Experiment, on_delete=models.CASCADE, related_name="runs")
    name = models.CharField(max_length=255, blank=True)
    status = models.CharField(
        max_length=20, choices=STATUS_CHOICES, default=STATUS_RUNNING, db_index=True
    )
    params = models.JSONField(default=dict, blank=True, help_text="Hyperparameters")
    metrics = models.JSONField(default=dict, blank=True, help_text="Evaluation metrics")
    tags = models.JSONField(default=dict, blank=True)

    started_at = models.DateTimeField(auto_now_add=True)
    ended_at = models.DateTimeField(null=True, blank=True)

    class Meta(TenantModel.Meta, UUIDModel.Meta):
        db_table = "ml_run"
        indexes = [
            models.Index(fields=["experiment_id", "status"]),
            models.Index(fields=["tenant_id", "-started_at"]),
        ]

    def __str__(self) -> str:
        return f"Run({self.name or self.id} [{self.status}])"


class RunArtifact(UUIDModel):
    """File artifact produced by a run."""

    run = models.ForeignKey(Run, on_delete=models.CASCADE, related_name="artifacts")
    name = models.CharField(max_length=255)
    artifact_type = models.CharField(
        max_length=50,
        choices=[
            ("model", "Model"),
            ("dataset", "Dataset"),
            ("image", "Image"),
            ("metric", "Metric"),
            ("log", "Log"),
            ("other", "Other"),
        ],
    )
    storage_path = models.CharField(max_length=512)
    size_bytes = models.BigIntegerField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:  # type: ignore[reportIncompatibleVariableOverride]
        db_table = "ml_run_artifact"

    def __str__(self) -> str:
        return f"Artifact({self.name} [{self.artifact_type}])"


class RegisteredModel(TenantModel, UUIDModel):
    """Model registry entry."""

    name = models.CharField(max_length=255, db_index=True)
    description = models.TextField(blank=True, default="")
    tags = models.JSONField(default=dict, blank=True)

    class Meta(TenantModel.Meta, UUIDModel.Meta):
        db_table = "ml_registered_model"
        unique_together = [("tenant_id", "name")]

    def __str__(self) -> str:
        return f"Model({self.name})"


class ModelVersion(TenantModel, UUIDModel):
    """Versioned model in the registry."""

    STAGE_NONE = "none"
    STAGE_STAGING = "staging"
    STAGE_PRODUCTION = "production"
    STAGE_ARCHIVED = "archived"
    STAGE_CHOICES = [
        (STAGE_NONE, "None"),
        (STAGE_STAGING, "Staging"),
        (STAGE_PRODUCTION, "Production"),
        (STAGE_ARCHIVED, "Archived"),
    ]

    registered_model = models.ForeignKey(
        RegisteredModel, on_delete=models.CASCADE, related_name="versions"
    )
    version = models.PositiveIntegerField()
    stage = models.CharField(
        max_length=20, choices=STAGE_CHOICES, default=STAGE_NONE, db_index=True
    )
    status = models.CharField(max_length=20, default="ready")
    run = models.ForeignKey(Run, on_delete=models.SET_NULL, null=True, blank=True)
    storage_path = models.CharField(max_length=512, blank=True)
    metrics = models.JSONField(default=dict, blank=True)
    description = models.TextField(blank=True, default="")

    class Meta(TenantModel.Meta, UUIDModel.Meta):
        db_table = "ml_model_version"
        unique_together = [("registered_model_id", "version")]

    def __str__(self) -> str:
        return f"ModelVersion({self.registered_model.name} v{self.version} [{self.stage}])"


class ModelEndpoint(TenantModel, UUIDModel):
    """Real-time model serving endpoint."""

    STATUS_ACTIVE = "active"
    STATUS_INACTIVE = "inactive"
    STATUS_CHOICES = [
        (STATUS_ACTIVE, "Active"),
        (STATUS_INACTIVE, "Inactive"),
    ]

    name = models.CharField(max_length=255, db_index=True)
    model_version = models.ForeignKey(
        ModelVersion, on_delete=models.SET_NULL, null=True, blank=True
    )
    status = models.CharField(
        max_length=20, choices=STATUS_CHOICES, default=STATUS_INACTIVE, db_index=True
    )
    config = models.JSONField(
        default=dict,
        blank=True,
        help_text='Endpoint config: {"timeout_ms": 5000, "max_batch_size": 32}',
    )
    endpoint_path = models.CharField(max_length=255, blank=True)
    invocation_count = models.PositiveIntegerField(default=0)
    avg_latency_ms = models.FloatField(default=0.0)

    class Meta(TenantModel.Meta, UUIDModel.Meta):
        db_table = "ml_model_endpoint"

    def __str__(self) -> str:
        return f"Endpoint({self.name} [{self.status}])"


class AgentDefinition(TenantModel, UUIDModel):
    """AI agent definition with prompt, model, tools, and guardrails."""

    name = models.CharField(max_length=255, db_index=True)
    description = models.TextField(blank=True, default="")
    status = models.CharField(
        max_length=20,
        choices=[("draft", "Draft"), ("active", "Active"), ("archived", "Archived")],
        default="draft",
        db_index=True,
    )

    system_prompt = models.TextField(help_text="System prompt for the agent")
    model_provider = models.CharField(
        max_length=100,
        blank=True,
        default="",
        help_text=(
            "Governed LLM provider id (screen 18 config, /v1/llm/providers); "
            "empty = no configurado — never a brand or seeded default (D-02)"
        ),
    )
    model_name = models.CharField(
        max_length=255,
        blank=True,
        default="",
        help_text=(
            "Governed model id (screen 18 config, /v1/llm/models); empty = "
            "no configurado — never a brand or seeded default (D-02)"
        ),
    )
    temperature = models.FloatField(default=0.1)
    max_tokens = models.IntegerField(default=4096)

    tools = models.JSONField(
        default=list,
        blank=True,
        help_text='List of allowed MCP tools: ["voyant.sql", "voyant.search", ...]',
    )
    guardrails = models.JSONField(
        default=dict,
        blank=True,
        help_text='Safety rules: {"max_queries_per_session": 50, "blocked_tables": [], "require_approval": false}',
    )
    metadata = models.JSONField(default=dict, blank=True)
    activation_approval_id = models.CharField(
        max_length=64,
        blank=True,
        default="",
        help_text=(
            "ApprovalRequest id consumed by the current activation grant "
            "(07 G-03 — activation is a human approval item after the CRUCIBLE "
            "gate); empty while never granted. A grant is consumed exactly "
            "once: re-activating after a deactivation opens a NEW approval item."
        ),
    )

    class Meta(TenantModel.Meta, UUIDModel.Meta):
        db_table = "ml_agent_definition"
        unique_together = [("tenant_id", "name")]

    def __str__(self) -> str:
        return f"Agent({self.name} [{self.status}])"


class AgentEvaluation(TenantModel, UUIDModel):
    """Test cases and scores for evaluating agent quality."""

    agent = models.ForeignKey(AgentDefinition, on_delete=models.CASCADE, related_name="evaluations")
    name = models.CharField(max_length=255)
    status = models.CharField(
        max_length=20,
        choices=[
            ("pending", "Pending"),
            ("running", "Running"),
            ("completed", "Completed"),
        ],
        default="pending",
        db_index=True,
    )

    test_cases = models.JSONField(
        default=list,
        blank=True,
        help_text='[{"input": "query", "expected": "answer", "tools_used": ["voyant.sql"]}]',
    )
    results = models.JSONField(
        default=list,
        blank=True,
        help_text='[{"input": "...", "output": "...", "score": 0.95, "judge_notes": "..."}]',
    )
    overall_score = models.FloatField(null=True, blank=True, help_text="0.0-1.0 aggregate score")
    judge_model = models.CharField(
        max_length=255,
        blank=True,
        default="",
        help_text=(
            "Governed judge model id (screen 18 config, /v1/llm/models); empty "
            "= falls back to the governed active config — never a brand or "
            "seeded default (D-02)"
        ),
    )
    run_count = models.PositiveIntegerField(default=0)
    passed_count = models.PositiveIntegerField(default=0)

    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta(TenantModel.Meta, UUIDModel.Meta):
        db_table = "ml_agent_evaluation"

    def __str__(self) -> str:
        return f"Eval({self.name} [{self.status}] score={self.overall_score})"


# ── Serving Metrics Models ─────────────────────────────────────────────────


class ServingMetric(UUIDModel):
    """
    Aggregated serving performance metrics for a deployed model.

    Stored in per-minute time buckets. Tracks latency percentiles,
    throughput, error rate, and request count.
    """

    deployment = models.ForeignKey(
        ModelEndpoint,
        on_delete=models.CASCADE,
        related_name="serving_metrics",
    )
    timestamp = models.DateTimeField(
        db_index=True,
        help_text="Start of the aggregation bucket (minute granularity)",
    )
    latency_p50 = models.FloatField(
        default=0.0,
        help_text="Median latency in milliseconds",
    )
    latency_p95 = models.FloatField(
        default=0.0,
        help_text="95th percentile latency in milliseconds",
    )
    latency_p99 = models.FloatField(
        default=0.0,
        help_text="99th percentile latency in milliseconds",
    )
    throughput_rps = models.FloatField(
        default=0.0,
        help_text="Requests per second in this bucket",
    )
    error_rate = models.FloatField(
        default=0.0,
        help_text="Fraction of requests that errored (0.0–1.0)",
    )
    request_count = models.PositiveIntegerField(
        default=0,
        help_text="Total requests in this bucket",
    )

    class Meta:  # type: ignore[reportIncompatibleVariableOverride]
        db_table = "ml_serving_metric"
        ordering = ["-timestamp"]
        indexes = [
            models.Index(
                fields=["deployment", "-timestamp"],
                name="idx_serving_deploy_time",
            ),
        ]

    def __str__(self) -> str:
        return (
            f"ServingMetric({self.deployment_id} @ {self.timestamp} rps={self.throughput_rps:.1f})"
        )


# ── Model-to-ontology binding (Phase 1.5 · VOY-F-069) ──────────────────────


class ModelBinding(TenantModel, UUIDModel):
    """Governed binding of a deployed model version to an ontology object property.

    A binding names the model version, the ontology object type and target
    property, the feature group that feeds the model, and the mapping from
    model input fields to feature names. Materialization writes predictions
    into ``Object.properties[target_property]`` with receipts, lineage and
    markings (VOY-F-069.01/.02). At most one active binding exists per
    ``(tenant, object_type, target_property)``.
    """

    STATUS_PENDING = "pending"
    STATUS_ACTIVE = "active"
    STATUS_ARCHIVED = "archived"
    STATUS_CHOICES = [
        (STATUS_PENDING, "Pending"),
        (STATUS_ACTIVE, "Active"),
        (STATUS_ARCHIVED, "Archived"),
    ]

    model_version = models.ForeignKey(
        ModelVersion,
        on_delete=models.PROTECT,
        related_name="bindings",
    )
    object_type = models.ForeignKey(
        "ontology.ObjectType",
        on_delete=models.PROTECT,
        related_name="model_bindings",
    )
    target_property = models.CharField(max_length=128)
    feature_group = models.ForeignKey(
        "features.FeatureGroup",
        on_delete=models.PROTECT,
        related_name="model_bindings",
    )
    entity_key_property = models.CharField(max_length=128)
    input_mapping = models.JSONField(
        default=dict,
        blank=True,
        help_text='Model input field -> feature name: {"tenure": "tenure_months"}',
    )
    status = models.CharField(
        max_length=16, choices=STATUS_CHOICES, default=STATUS_ACTIVE, db_index=True
    )
    approval_request_id = models.CharField(max_length=64, blank=True, default="")
    created_by = models.CharField(max_length=256, blank=True, default="")
    activated_at = models.DateTimeField(null=True, blank=True)

    class Meta(TenantModel.Meta, UUIDModel.Meta):
        db_table = "ml_model_binding"
        constraints = [
            models.UniqueConstraint(
                fields=["tenant_id", "object_type", "target_property"],
                condition=models.Q(status="active"),
                name="uq_ml_binding_active_per_target",
            )
        ]

    def __str__(self) -> str:
        return (
            f"ModelBinding({self.object_type_id}.{self.target_property} <- {self.model_version_id})"
        )


class BindingRevision(TenantModel, UUIDModel):
    """One requested re-binding of a ModelBinding to a new model version.

    Human-approved only: the revision carries its approval item id and is
    applied only after an approved, human-decided request (REJECT-SELF
    enforced by the shared decision gate). Each applied revision is the audit
    trail of the change (VOY-F-069 acceptance b).
    """

    STATUS_PENDING = "pending"
    STATUS_APPLIED = "applied"
    STATUS_REJECTED = "rejected"
    STATUS_EXPIRED = "expired"
    STATUS_CHOICES = [
        (STATUS_PENDING, "Pending"),
        (STATUS_APPLIED, "Applied"),
        (STATUS_REJECTED, "Rejected"),
        (STATUS_EXPIRED, "Expired"),
    ]

    binding = models.ForeignKey(ModelBinding, on_delete=models.CASCADE, related_name="revisions")
    from_model_version = models.ForeignKey(
        ModelVersion, on_delete=models.PROTECT, related_name="rebind_from"
    )
    to_model_version = models.ForeignKey(
        ModelVersion, on_delete=models.PROTECT, related_name="rebind_to"
    )
    approval_request_id = models.CharField(max_length=64, db_index=True)
    requester_id = models.CharField(max_length=256, blank=True, default="")
    approver_id = models.CharField(max_length=256, blank=True, default="")
    reason = models.TextField(blank=True, default="")
    status = models.CharField(
        max_length=16, choices=STATUS_CHOICES, default=STATUS_PENDING, db_index=True
    )
    applied_at = models.DateTimeField(null=True, blank=True)

    class Meta(TenantModel.Meta, UUIDModel.Meta):
        db_table = "ml_binding_revision"
        ordering = ["created_at"]

    def __str__(self) -> str:
        return f"BindingRevision({self.binding_id} {self.from_model_version_id}->{self.to_model_version_id} [{self.status}])"


class PredictionValue(TenantModel, UUIDModel):
    """One materialized prediction written onto an ontology object property.

    Carries the model version, computed-at timestamp, lineage run id, the
    marking derived from the inputs (Phase 1.3) and the prior property value
    so an undo can restore the object to its pre-materialization state.
    """

    binding = models.ForeignKey(
        ModelBinding, on_delete=models.PROTECT, related_name="prediction_values"
    )
    object = models.ForeignKey(
        "ontology.Object", on_delete=models.CASCADE, related_name="prediction_values"
    )
    property_name = models.CharField(max_length=128)
    value = models.JSONField(null=True)
    model_version = models.ForeignKey(
        ModelVersion, on_delete=models.PROTECT, related_name="prediction_values"
    )
    computed_at = models.DateTimeField(db_index=True)
    lineage_run_id = models.CharField(max_length=64, db_index=True)
    previous_value = models.JSONField(null=True, blank=True)
    had_previous_value = models.BooleanField(default=False)
    marking_level = models.CharField(max_length=64, default="UNCLASSIFIED")
    marking_compartments = models.JSONField(default=list, blank=True)
    undone_by_run_id = models.CharField(max_length=64, blank=True, default="")

    class Meta(TenantModel.Meta, UUIDModel.Meta):
        db_table = "ml_prediction_value"
        indexes = [
            models.Index(
                fields=["tenant_id", "object", "property_name", "-computed_at"],
                name="idx_predvalue_obj_prop_time",
            ),
            models.Index(
                fields=["tenant_id", "binding", "lineage_run_id"],
                name="idx_predvalue_binding_run",
            ),
        ]

    def __str__(self) -> str:
        return f"PredictionValue({self.object_id}.{self.property_name} <- {self.model_version_id})"
