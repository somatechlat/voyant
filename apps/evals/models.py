"""CRUCIBLE (10) — Eval engine Django ORM models.

Entity map (Palantir AIP Evals analog, CRUCIBLE(10) / F12):

* :class:`EvalSuite`     — a named collection of test cases + evaluator configs.
* :class:`EvalTestCase`  — one input + expected output pair (a suite row).
* :class:`Evaluator`     — one evaluator configuration bound to a suite
  (registry key + validated params), i.e. an "evaluation function" instance.
* :class:`EvalRun`       — one execution of a suite against a target.
* :class:`EvalMetric`    — one score: per case *or* aggregate over a run.
* :class:`EvalGateBinding` — the CRUCIBLE suites attached to an agent for the
  activation eval gate (PLAN-M3-02 · AC-07-006).

All models inherit ``TenantModel`` (realm + tenant_id, RBAC-scoped managers)
and ``UUIDModel`` per apps/core/models.py conventions.
"""

from __future__ import annotations

from django.db import models

from apps.core.models import TenantModel, UUIDModel


class EvalSuite(TenantModel, UUIDModel):
    """A suite: test cases + evaluator configurations, versioned by content."""

    name = models.CharField(
        max_length=200,
        help_text="Suite name, unique within a tenant",
    )
    description = models.TextField(blank=True, default="")
    tags = models.JSONField(
        default=list,
        blank=True,
        help_text='Free-form tags, e.g. ["regression", "agent-copilot"]',
    )
    metadata = models.JSONField(default=dict, blank=True)

    class Meta(TenantModel.Meta, UUIDModel.Meta):
        db_table = "eval_suite"
        constraints = [
            models.UniqueConstraint(
                fields=["tenant_id", "name"], name="uniq_eval_suite_tenant_name"
            ),
        ]
        indexes = [
            models.Index(fields=["tenant_id", "name"], name="idx_eval_suite_tenant_name"),
        ]

    def __str__(self) -> str:
        return f"EvalSuite({self.name} [{self.tenant_id}])"


class EvalTestCase(TenantModel, UUIDModel):
    """One test case: the input handed to the target and the expected result."""

    suite = models.ForeignKey(EvalSuite, on_delete=models.CASCADE, related_name="test_cases")
    name = models.CharField(
        max_length=200,
        help_text="Case name, unique within its suite",
    )
    input = models.JSONField(help_text="Arbitrary structured input handed to the target function")
    expected = models.JSONField(
        help_text="Expected output (text, number, or structured JSON value)"
    )
    order = models.IntegerField(default=0, help_text="Execution order within the suite")
    metadata = models.JSONField(default=dict, blank=True)

    class Meta(TenantModel.Meta, UUIDModel.Meta):
        db_table = "eval_test_case"
        constraints = [
            models.UniqueConstraint(fields=["suite", "name"], name="uniq_eval_case_suite_name"),
        ]
        indexes = [
            models.Index(fields=["suite", "order"], name="idx_eval_case_suite_order"),
        ]

    def __str__(self) -> str:
        return f"EvalTestCase({self.suite_id}:{self.name})"


class Evaluator(TenantModel, UUIDModel):
    """An evaluator configuration (registry key + params) bound to a suite."""

    suite = models.ForeignKey(EvalSuite, on_delete=models.CASCADE, related_name="evaluators")
    key = models.CharField(
        max_length=64,
        help_text="Evaluator registry key (e.g. 'exact_match', 'llm_judge')",
    )
    label = models.CharField(
        max_length=200,
        help_text="Human-readable label, unique within its suite",
    )
    params = models.JSONField(
        default=dict,
        blank=True,
        help_text="Evaluator params, validated against the registry contract",
    )
    order = models.IntegerField(default=0, help_text="Evaluation order within the suite")

    class Meta(TenantModel.Meta, UUIDModel.Meta):
        db_table = "eval_evaluator"
        constraints = [
            models.UniqueConstraint(
                fields=["suite", "label"], name="uniq_eval_evaluator_suite_label"
            ),
        ]

    def __str__(self) -> str:
        return f"Evaluator({self.key} '{self.label}' on suite {self.suite_id})"


class EvalRun(TenantModel, UUIDModel):
    """One execution of a suite's cases against a target function/agent."""

    class Status(models.TextChoices):
        RUNNING = "running", "Running"
        COMPLETED = "completed", "Completed"
        FAILED = "failed", "Failed"

    suite = models.ForeignKey(EvalSuite, on_delete=models.CASCADE, related_name="runs")
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.RUNNING,
        db_index=True,
    )
    target_label = models.CharField(
        max_length=255,
        help_text="Name of the target function/agent executed for each case",
    )
    triggered_by = models.CharField(max_length=255, blank=True, default="")
    config = models.JSONField(
        default=dict,
        blank=True,
        help_text="Run configuration (target params, experiment knobs)",
    )
    summary = models.JSONField(
        default=dict,
        blank=True,
        help_text="Aggregate metrics written when the run completes",
    )
    error = models.TextField(
        blank=True,
        default="",
        help_text="Failure text when status == 'failed' (never silently empty)",
    )
    started_at = models.DateTimeField(auto_now_add=True)
    finished_at = models.DateTimeField(null=True, blank=True)

    class Meta(TenantModel.Meta, UUIDModel.Meta):
        db_table = "eval_run"
        indexes = [
            models.Index(fields=["suite", "-started_at"], name="idx_eval_run_suite_started"),
            models.Index(fields=["tenant_id", "status"], name="idx_eval_run_tenant_status"),
        ]

    def __str__(self) -> str:
        return f"EvalRun({self.id} suite={self.suite_id} [{self.status}])"


class EvalMetric(TenantModel, UUIDModel):
    """One score: scoped to a single test case or aggregated over a run."""

    class Scope(models.TextChoices):
        CASE = "case", "Per-case"
        AGGREGATE = "aggregate", "Aggregate"

    run = models.ForeignKey(EvalRun, on_delete=models.CASCADE, related_name="metrics")
    test_case = models.ForeignKey(
        EvalTestCase,
        on_delete=models.CASCADE,
        related_name="metrics",
        null=True,
        blank=True,
        help_text="Set for per-case metrics; NULL for aggregate metrics",
    )
    evaluator_key = models.CharField(max_length=64, db_index=True)
    evaluator_label = models.CharField(max_length=200)
    scope = models.CharField(
        max_length=20,
        choices=Scope.choices,
        default=Scope.CASE,
        db_index=True,
    )
    score = models.FloatField(
        null=True,
        blank=True,
        help_text="Score in [0, 1]; mean score for aggregate metrics",
    )
    passed = models.BooleanField(
        null=True,
        blank=True,
        help_text="Binary verdict for per-case metrics; NULL for aggregates",
    )
    output = models.JSONField(
        null=True,
        blank=True,
        help_text=(
            "The target output this per-case metric scored (NULL for aggregates "
            "and for metrics persisted before this field existed) — the actual "
            "side of the eval gate's per-case diff (AC-07-006)"
        ),
    )
    details = models.JSONField(
        default=dict,
        blank=True,
        help_text="Evaluator details (per-case) or aggregate statistics",
    )

    class Meta(TenantModel.Meta, UUIDModel.Meta):
        db_table = "eval_metric"
        indexes = [
            models.Index(
                fields=["run", "scope", "evaluator_key"],
                name="idx_eval_metric_run_scope_key",
            ),
            models.Index(fields=["run", "test_case"], name="idx_eval_metric_run_case"),
        ]

    def __str__(self) -> str:
        return (
            f"EvalMetric({self.evaluator_key} [{self.scope}] "
            f"score={self.score} on run {self.run_id})"
        )


class EvalGateBinding(TenantModel, UUIDModel):
    """One CRUCIBLE suite attached to an agent for the activation eval gate.

    The binding says: agent *agent_id* may not activate until *suite* reports
    pass on the target build — i.e. an :class:`EvalRun` of this suite with
    ``target_label`` equal to *target_label* (the name of the agent target
    executed per case).  Gate truth lives here per the 08 ownership note
    (O-04); ``apps.evals.gate`` is the ONE gate that reads these rows
    (PLAN-M3-02 · AC-07-006).
    """

    suite = models.ForeignKey(EvalSuite, on_delete=models.CASCADE, related_name="gate_bindings")
    agent_id = models.CharField(
        max_length=128,
        db_index=True,
        help_text="The agent this suite gates (apps.ml_platform AgentDefinition id)",
    )
    target_label = models.CharField(
        max_length=255,
        help_text=(
            "EvalRun.target_label the gate accepts as evidence for this agent's "
            "target build — the name of the agent target executed per case"
        ),
    )

    class Meta(TenantModel.Meta, UUIDModel.Meta):
        db_table = "eval_gate_binding"
        constraints = [
            models.UniqueConstraint(
                fields=["tenant_id", "agent_id", "suite"],
                name="uniq_eval_gate_binding_agent_suite",
            ),
        ]
        indexes = [
            models.Index(fields=["tenant_id", "agent_id"], name="idx_eval_gate_binding_agent"),
        ]

    def __str__(self) -> str:
        return (
            f"EvalGateBinding(agent={self.agent_id} suite={self.suite_id} "
            f"target={self.target_label!r})"
        )
