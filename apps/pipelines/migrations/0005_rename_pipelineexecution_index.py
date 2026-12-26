"""Rename the PipelineExecution index to fit Django's 30-character index-name limit.

``idx_pipeline_exec_tenant_pipeline`` is 33 characters; Django 5.2's system
check ``models.E034`` rejects it and blocks ``manage.py migrate``. The index
purpose is unchanged; only the name is shortened.
"""

from __future__ import annotations

from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [
        ("pipelines", "0004_pipelineexecution"),
    ]

    operations = [
        migrations.RenameIndex(
            model_name="pipelineexecution",
            old_name="idx_pipeline_exec_tenant_pipeline",
            new_name="idx_pipe_exec_tenant_pipeline",
        ),
    ]
