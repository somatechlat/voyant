import uuid

import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("pipelines", "0003_remove_pipelinerun"),
    ]

    operations = [
        migrations.CreateModel(
            name="PipelineExecution",
            fields=[
                (
                    "created_at",
                    models.DateTimeField(
                        auto_now_add=True,
                        db_index=True,
                        help_text="Timestamp when the record was created",
                    ),
                ),
                (
                    "updated_at",
                    models.DateTimeField(
                        auto_now=True,
                        db_index=True,
                        help_text="Timestamp when the record was last updated",
                    ),
                ),
                (
                    "realm",
                    models.CharField(
                        db_index=True,
                        default="default",
                        help_text="Realm identifier for RBAC realm isolation",
                        max_length=64,
                    ),
                ),
                (
                    "tenant_id",
                    models.CharField(
                        db_index=True,
                        help_text="Tenant identifier for multi-tenancy isolation",
                        max_length=128,
                    ),
                ),
                (
                    "id",
                    models.UUIDField(
                        default=uuid.uuid4,
                        editable=False,
                        help_text="Unique identifier (UUID)",
                        primary_key=True,
                        serialize=False,
                    ),
                ),
                ("run_id", models.UUIDField(default=uuid.uuid4, editable=False, unique=True)),
                (
                    "status",
                    models.CharField(
                        choices=[
                            ("running", "Running"),
                            ("succeeded", "Succeeded"),
                            ("failed", "Failed"),
                        ],
                        db_index=True,
                        default="running",
                        help_text="Execution status",
                        max_length=16,
                    ),
                ),
                (
                    "created_by",
                    models.CharField(
                        help_text="Authenticated actor that triggered the run", max_length=255
                    ),
                ),
                (
                    "execution_order",
                    models.JSONField(
                        blank=True,
                        default=list,
                        help_text="Step ids in validated topological execution order",
                    ),
                ),
                (
                    "step_results",
                    models.JSONField(
                        blank=True,
                        default=list,
                        help_text="Per-step summary: [{step_id, name, step_type, rows}] or {.., error}",
                    ),
                ),
                ("started_at", models.DateTimeField(blank=True, null=True)),
                ("finished_at", models.DateTimeField(blank=True, null=True)),
                ("error", models.TextField(blank=True, default=None, null=True)),
                (
                    "pipeline",
                    models.ForeignKey(
                        help_text="Executed pipeline",
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="executions",
                        to="pipelines.pipeline",
                    ),
                ),
            ],
            options={
                "db_table": "voyant_pipeline_execution",
                "ordering": ["-created_at"],
                "abstract": False,
            },
        ),
        migrations.AddIndex(
            model_name="pipelineexecution",
            index=models.Index(
                fields=["tenant_id", "pipeline_id", "-created_at"],
                name="idx_pipeline_exec_tenant_pipeline",
            ),
        ),
    ]
