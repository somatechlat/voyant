"""Scheduling models — extracted from ``models.py`` for the ≤650 rule.

The PKG-W1 scheduling block (``ScrapeSchedule`` + its exactly-once firing
ledger ``ScheduleFiring``) lives here; ``models.py`` re-exports both so every
``from apps.scraper.models import ...`` caller is unaffected. Extraction is
presentation-only (RFP-CL-004 pattern — see ``apps/governance/models_*``):
table names, fields and migration state are byte-identical to what
``models.py`` carried.
"""

from __future__ import annotations

from django.db import models

from apps.core.models import TenantModel, UUIDModel


class ScrapeSchedule(UUIDModel, TenantModel):
    """Cron-based scheduling configuration for a scrape task.

    Enables recurring execution of ScrapeJobs on a defined schedule.

    Trigger-enable contract (VOY-19-013 · AC-19-015): flows are created
    ``disabled: true`` — fail-closed at the MODEL layer (``enabled`` defaults
    False, so every creation path is disabled; the API create path forces it
    too); enabling is a human-only approval item in the ONE approvals queue
    (O-11) and only an approved, human-decided grant is applied — recorded in
    ``enable_approval_id``. The PKG-W1 runner
    (``apps.scraper.scheduler``) refuses to fire a schedule whose enable is
    not granted (fail-closed + denial receipt).
    """

    task = models.ForeignKey(
        "scraper.ScrapeJob",
        on_delete=models.CASCADE,
        related_name="schedules",
    )
    cron_expr = models.CharField(
        max_length=128,
        help_text="Cron expression (e.g., '0 8 * * *' for daily at 8am)",
    )
    timezone = models.CharField(
        max_length=64,
        default="UTC",
        help_text="Timezone for cron schedule (e.g., 'America/New_York')",
    )
    enabled = models.BooleanField(
        default=False,
        db_index=True,
        help_text=(
            "Whether this schedule is active — defaults False (fail-closed: "
            "flows are created `disabled: true`, VOY-19-013); only a granted "
            "human approval enables it"
        ),
    )
    enable_approval_id = models.CharField(
        max_length=64,
        blank=True,
        default="",
        help_text=(
            "ApprovalRequest id consumed by the current enable grant "
            "(VOY-19-013 — trigger-enable is a human approval item); empty "
            "while never granted. A grant is consumed exactly once: "
            "re-enabling after a pause opens a NEW approval item."
        ),
    )
    sla_minutes = models.PositiveIntegerField(
        default=90,
        help_text=(
            "SLA threshold in minutes (screen 19 default 90): a firing/run that "
            "runs longer routes one breach alert to the shared inbox + a receipt"
        ),
    )

    class Meta:  # type: ignore[reportIncompatibleVariableOverride]
        db_table = "voyant_scrape_schedule"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["enabled", "-created_at"]),
        ]

    def __str__(self):
        return f"ScrapeSchedule({self.id}) cron={self.cron_expr} enabled={self.enabled}"


class ScheduleFiring(UUIDModel, TenantModel):
    """Exactly-once firing ledger of the PKG-W1 scheduler runner.

    One row claims one trigger slot (``schedule`` + ``due_at``) of one stored
    cron schedule before its job is executed. The unique constraint is the
    exactly-once backstop: two runners reaching the same slot concurrently
    produce one claim (the loser executes nothing and writes no receipt), so
    the ledger can never double-fire. The slot stays claimed even when the
    firing is denied or fails — a refused slot never re-fires.
    """

    class Status(models.TextChoices):
        PENDING = "pending", "Pending (claimed, not yet executed)"
        EXECUTED = "executed", "Executed"
        DENIED = "denied", "Denied (fail-closed, no approval grant)"
        FAILED = "failed", "Failed (executor raised)"

    schedule = models.ForeignKey(
        ScrapeSchedule,
        on_delete=models.CASCADE,
        related_name="firings",
    )
    due_at = models.DateTimeField(
        help_text="Trigger slot claimed (the cron fire time, UTC, minute precision)",
    )
    status = models.CharField(
        max_length=16,
        choices=Status.choices,
        default=Status.PENDING,
        db_index=True,
    )
    receipt_id = models.CharField(
        max_length=64,
        blank=True,
        default="",
        help_text="Receipt written for this firing (the ledger row, screen 15)",
    )
    run_id = models.CharField(
        max_length=64,
        blank=True,
        default="",
        help_text="ScrapeRun record created for this firing (verified run record)",
    )
    error = models.TextField(
        blank=True,
        default="",
        help_text="Failure reason when status is 'failed'",
    )

    class Meta:  # type: ignore[reportIncompatibleVariableOverride]
        db_table = "voyant_schedule_firing"
        ordering = ["-due_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["schedule", "due_at"],
                name="uniq_schedule_firing_slot",
            ),
        ]
        indexes = [
            models.Index(fields=["tenant_id", "status", "-due_at"]),
        ]

    def __str__(self):
        return f"ScheduleFiring({self.schedule_id} due={self.due_at} status={self.status})"


class ScheduleFlowVersion(UUIDModel, TenantModel):
    """Versioned Kestra flow YAML of one schedule (Phase 1.2 slice 6).

    Every engine sync records the compiled flow YAML when its content or its
    enabled/published flags change, with a monotonically increasing ``seq`` per
    schedule. ``published`` is True only for the version materialized by the
    human-approved enable grant (publish stays human-only); a disabled sync is
    a draft revision. Rows are append-only evidence.
    """

    schedule = models.ForeignKey(
        ScrapeSchedule,
        on_delete=models.CASCADE,
        related_name="flow_versions",
    )
    namespace = models.CharField(max_length=255)
    flow_id = models.CharField(max_length=128)
    seq = models.PositiveIntegerField(help_text="Per-schedule version number (1, 2, 3…)")
    kestra_revision = models.IntegerField(null=True, blank=True)
    yaml = models.TextField(help_text="Compiled Kestra flow YAML (no secrets)")
    sha256 = models.CharField(max_length=64)
    enabled = models.BooleanField(default=False)
    published = models.BooleanField(default=False)
    actor = models.CharField(max_length=128, blank=True, default="")
    approval_request_id = models.CharField(max_length=64, blank=True, default="")

    class Meta:  # type: ignore[reportIncompatibleVariableOverride]
        db_table = "voyant_schedule_flow_version"
        ordering = ["-seq"]
        constraints = [
            models.UniqueConstraint(
                fields=["schedule", "seq"],
                name="uniq_flow_version_seq",
            ),
        ]
        indexes = [
            models.Index(fields=["tenant_id", "schedule", "-seq"]),
        ]

    def __str__(self):
        return f"ScheduleFlowVersion({self.schedule_id} seq={self.seq} published={self.published})"
