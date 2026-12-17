from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("ml_platform", "0004_remove_driftreport"),
    ]

    operations = [
        migrations.AddField(
            model_name="agentdefinition",
            name="activation_approval_id",
            field=models.CharField(
                blank=True,
                default="",
                help_text=(
                    "ApprovalRequest id consumed by the current activation grant "
                    "(07 G-03 — activation is a human approval item after the "
                    "CRUCIBLE gate); empty while never granted. A grant is "
                    "consumed exactly once: re-activating after a deactivation "
                    "opens a NEW approval item."
                ),
                max_length=64,
            ),
        ),
    ]
