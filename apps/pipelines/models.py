"""Pipeline Builder — Django ORM models.

Provides Pipeline and PipelineStep models for building and scheduling
multi-step data pipelines, and PipelineExecution rows for real DAG runs
(executed by apps.pipelines.engine, VOY-F-048).
"""

from __future__ import annotations

import uuid

from django.db import models

from apps.core.models import TenantModel, UUIDModel


class Pipeline(TenantModel, UUIDModel):
    """
    A reusable data pipeline definition.

    Pipelines are composed of ordered steps and can be scheduled for
    recurring execution via cron expressions.
    """

    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        ACTIVE = "active", "Active"
        PAUSED = "paused", "Paused"
        ARCHIVED = "archived", "Archived"

    name = models.CharField(
        max_length=255,
        help_text="Pipeline name (unique per tenant)",
    )
    description = models.TextField(
        blank=True,
        default="",
        help_text="Human-readable description",
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.DRAFT,
        db_index=True,
        help_text="Pipeline lifecycle status",
    )
    schedule = models.CharField(
        max_length=128,
        blank=True,
        default="",
        help_text="Cron expression for scheduled execution (empty = manual only)",
    )
    schedule_timezone = models.CharField(
        max_length=64,
        default="UTC",
        help_text="Timezone for the schedule expression",
    )
    config = models.JSONField(
        default=dict,
        blank=True,
        help_text="Global pipeline configuration (default params, retry policy, etc.)",
    )
    version = models.PositiveIntegerField(
        default=1,
        help_text="Auto-incrementing version for pipeline changes",
    )
    deleted_at = models.DateTimeField(
        null=True,
        blank=True,
        db_index=True,
        help_text="Soft-deletion timestamp (null = active)",
    )

    class Meta(TenantModel.Meta, UUIDModel.Meta):  # type: ignore[reportIncompatibleVariableOverride]
        db_table = "voyant_pipeline"
        constraints = [
            models.UniqueConstraint(
                fields=["tenant_id", "name"],
                condition=models.Q(deleted_at__isnull=True),
                name="uq_pipeline_name_active",
            ),
        ]
        indexes = [
            models.Index(fields=["tenant_id", "status"], name="idx_pipe_tenant_status"),
            models.Index(fields=["tenant_id", "-created_at"], name="idx_pipe_tenant_created"),
        ]

    def __str__(self) -> str:
        return f"Pipeline({self.name} [{self.status}])"


class PipelineStep(UUIDModel):
    """
    An individual step within a pipeline.

    Steps define the type of operation (ingest, transform, quality check,
    export, etc.) and its configuration. Steps execute in order.
    """

    class StepType(models.TextChoices):
        INGEST = "ingest", "Ingest"
        TRANSFORM = "transform", "Transform"
        QUALITY_CHECK = "quality_check", "Quality Check"
        PROFILE = "profile", "Profile"
        EXPORT = "export", "Export"
        SCRAPE = "scrape", "Scrape"
        SQL_QUERY = "sql_query", "SQL Query"
        CUSTOM = "custom", "Custom"

    pipeline = models.ForeignKey(
        Pipeline,
        on_delete=models.CASCADE,
        related_name="steps",
        help_text="Parent pipeline",
    )
    step_type = models.CharField(
        max_length=32,
        choices=StepType.choices,
        help_text="Type of operation this step performs",
    )
    name = models.CharField(
        max_length=255,
        blank=True,
        default="",
        help_text="Human-readable step name",
    )
    order = models.PositiveIntegerField(
        default=0,
        help_text="Execution order (lower runs first)",
    )
    config = models.JSONField(
        default=dict,
        blank=True,
        help_text="Step-specific configuration (parameters, selectors, queries, etc.)",
    )
    retry_count = models.PositiveIntegerField(
        default=0,
        help_text="Number of retries on failure",
    )
    timeout_seconds = models.PositiveIntegerField(
        default=300,
        help_text="Maximum execution time in seconds",
    )
    depends_on = models.ManyToManyField(
        "self",
        blank=True,
        symmetrical=False,
        related_name="dependents",
        help_text="Steps that must complete before this one starts",
    )

    class Meta(UUIDModel.Meta):  # type: ignore[reportIncompatibleVariableOverride]
        db_table = "voyant_pipeline_step"
        ordering = ["order"]
        indexes = [
            models.Index(fields=["pipeline_id", "order"], name="idx_step_pipeline_order"),
        ]

    def __str__(self) -> str:
        label = self.name or f"Step {self.order}"
        return f"{self.pipeline.name}::{label} ({self.step_type})"


class PipelineExecution(TenantModel, UUIDModel):
    """One real execution of a Pipeline DAG (VOY-F-048).

    States: ``running`` -> ``succeeded`` | ``failed``. A failed run carries the
    error text and a failure receipt; there is no silent partial-success state.
    """

    class Status(models.TextChoices):
        RUNNING = "running", "Running"
        SUCCEEDED = "succeeded", "Succeeded"
        FAILED = "failed", "Failed"

    run_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    pipeline = models.ForeignKey(
        Pipeline,
        on_delete=models.CASCADE,
        related_name="executions",
        help_text="Executed pipeline",
    )
    status = models.CharField(
        max_length=16,
        choices=Status.choices,
        default=Status.RUNNING,
        db_index=True,
        help_text="Execution status",
    )
    created_by = models.CharField(
        max_length=255,
        help_text="Authenticated actor that triggered the run",
    )
    execution_order = models.JSONField(
        default=list,
        blank=True,
        help_text="Step ids in validated topological execution order",
    )
    step_results = models.JSONField(
        default=list,
        blank=True,
        help_text="Per-step summary: [{step_id, name, step_type, rows}] or {.., error}",
    )
    started_at = models.DateTimeField(null=True, blank=True)
    finished_at = models.DateTimeField(null=True, blank=True)
    error = models.TextField(null=True, blank=True, default=None)

    class Meta(TenantModel.Meta, UUIDModel.Meta):  # type: ignore[reportIncompatibleVariableOverride]
        db_table = "voyant_pipeline_execution"
        ordering = ["-created_at"]
        indexes = [
            models.Index(
                fields=["tenant_id", "pipeline_id", "-created_at"],
                name="idx_pipeline_exec_tenant_pipeline",
            ),
        ]

    def __str__(self) -> str:
        return f"PipelineExecution({self.pipeline_id} [{self.status}])"
