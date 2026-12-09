# Removal migration: PipelineRun was a dead model (runs are executed and
# tracked by the Temporal worker, not by Django ORM rows). Its REST surface and
# GraphQL type were removed in the 2026-12-08 hard cleanup.

from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ("pipelines", "0002_remove_pipelinesteprun"),
    ]

    operations = [
        migrations.RemoveIndex(
            model_name="pipelinerun",
            name="idx_run_pipeline_created",
        ),
        migrations.RemoveIndex(
            model_name="pipelinerun",
            name="idx_run_tenant_status",
        ),
        migrations.DeleteModel(
            name="PipelineRun",
        ),
    ]
