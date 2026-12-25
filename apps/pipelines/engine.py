"""Pipeline execution engine — runs a Pipeline DAG step by step (VOY-F-048).

Real execution, fail-closed:

* The DAG is validated with :func:`apps.pipelines.validator.validate_dag`
  before any step runs (cycle / missing-endpoint errors refuse the run).
* Each step receives the output of its upstream step(s). A step with several
  upstream steps must name ``config.input_step``; the engine never guesses.
* ``transform`` steps run the registered :class:`TransformRegistry` transform.
  An unknown transform is a named error (never a silent pass-through).
* ``sql_query`` steps run read-only SQL through the governed Trino client
  (RLS + column masking enforced on the query path).
* Any other step type is refused with a named ``UnsupportedStepType`` error.
* Every attempt is recorded; retries are bounded by ``step.retry_count``.
* Every execution writes a forward-only receipt (success or failure). A failed
  run is persisted as ``failed`` with its error, then the error propagates.
"""

from __future__ import annotations

from typing import Any

from django.utils import timezone

from apps.governance.models_receipts import Receipt
from apps.governance.receipts import ReceiptLedger
from apps.pipelines.models import Pipeline, PipelineExecution, PipelineStep
from apps.pipelines.transforms import TransformRegistry
from apps.pipelines.validator import validate_dag


class PipelineEngineError(Exception):
    """Base class for pipeline engine failures (always a named refusal)."""


class PipelineActorRequiredError(PipelineEngineError):
    """The caller did not state an authenticated actor."""


class PipelineDAGInvalidError(PipelineEngineError):
    """The pipeline DAG failed validation before execution."""


class UnsupportedStepTypeError(PipelineEngineError):
    """No real executor exists for this step type."""


class StepExecutionError(PipelineEngineError):
    """A step failed after its bounded retries."""


def _step_graph(steps: list[PipelineStep]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    steps_data = [
        {
            "id": str(s.id),
            "step_type": s.step_type,
            "name": s.name,
            "config": s.config,
        }
        for s in steps
    ]
    edges: list[dict[str, Any]] = []
    for s in steps:
        for dep in s.depends_on.all():
            edges.append({"source": str(dep.id), "target": str(s.id)})
    return steps_data, edges


def _resolve_transform_name(step: PipelineStep) -> str:
    config = step.config or {}
    name = config.get("transform_type") or config.get("transform") or step.step_type
    return str(name)


def _resolve_input_rows(
    step: PipelineStep,
    step_id: str,
    predecessors: list[str],
    outputs: dict[str, Any],
) -> Any:
    config = step.config or {}
    if predecessors:
        if len(predecessors) == 1:
            return outputs[predecessors[0]]
        named = config.get("input_step")
        if named is not None and str(named) in predecessors:
            return outputs[str(named)]
        raise StepExecutionError(
            f"step {step_id!r} has {len(predecessors)} upstream steps; "
            "set config.input_step to name the input explicitly"
        )
    return config.get("input_rows", [])


def _run_sql_query(step: PipelineStep, *, actor: str, tenant_id: str, user_roles: list[str]):
    config = step.config or {}
    sql = config.get("sql") or config.get("query")
    if not isinstance(sql, str) or not sql.strip():
        raise StepExecutionError("sql_query step requires a non-empty config.sql")
    limit = config.get("limit", 1000)
    if not isinstance(limit, int) or isinstance(limit, bool) or limit < 1 or limit > 10000:
        raise StepExecutionError("sql_query step config.limit must be an integer 1..10000")

    from apps.sql.api import get_trino_client

    client = get_trino_client()
    result = client.execute_with_governance(
        sql,
        tenant_id=tenant_id,
        user_id=actor,
        user_roles=user_roles,
        limit=limit,
    )
    return [dict(zip(result.columns, row, strict=False)) for row in result.rows]


def _execute_step(
    step: PipelineStep,
    *,
    input_data: Any,
    context: dict[str, Any],
    actor: str,
    tenant_id: str,
    user_roles: list[str],
) -> Any:
    step_type = step.step_type
    if step_type == "sql_query":
        sql = (step.config or {}).get("sql") or (step.config or {}).get("query")
        if isinstance(sql, str) and sql.strip():
            return _run_sql_query(step, actor=actor, tenant_id=tenant_id, user_roles=user_roles)
        raise StepExecutionError("sql_query step requires a non-empty config.sql")

    transform_name = _resolve_transform_name(step)
    transform = TransformRegistry.get(transform_name)
    if transform is not None:
        return transform.execute(input_data, step.config or {}, context)

    if step_type == "transform":
        raise StepExecutionError(f"unknown transform type: {transform_name!r}")
    raise UnsupportedStepTypeError(
        f"step type {step_type!r} has no real executor yet; "
        "supported step types are registered transforms and 'sql_query'"
    )


def run_pipeline(
    pipeline: Pipeline,
    *,
    actor: str,
    tenant_id: str,
    user_roles: list[str] | None = None,
) -> PipelineExecution:
    """Execute *pipeline* for *tenant_id* as *actor*; return the execution row."""
    if not isinstance(actor, str) or not actor.strip():
        raise PipelineActorRequiredError("pipeline run requires an authenticated actor")
    if pipeline.tenant_id != tenant_id:
        raise PipelineEngineError(
            f"pipeline {pipeline.id} belongs to another tenant; refusing to run"
        )

    steps = list(
        PipelineStep.objects.filter(pipeline=pipeline)
        .prefetch_related("depends_on")
        .order_by("order")
    )
    steps_data, edges = _step_graph(steps)
    validation = validate_dag(steps_data, edges)
    if not validation.valid:
        messages = "; ".join(e.message for e in validation.errors)
        raise PipelineDAGInvalidError(f"pipeline DAG is invalid: {messages}")

    order = list(validation.execution_order)
    execution = PipelineExecution.objects.create(
        tenant_id=tenant_id,
        pipeline=pipeline,
        status=PipelineExecution.Status.RUNNING,
        created_by=actor,
        execution_order=order,
        started_at=timezone.now(),
    )

    steps_by_id = {str(s.id): s for s in steps}
    predecessors: dict[str, list[str]] = {sid: [] for sid in steps_by_id}
    for edge in edges:
        predecessors[edge["target"]].append(edge["source"])

    outputs: dict[str, Any] = {}
    results: list[dict[str, Any]] = []
    context: dict[str, Any] = {"run_id": str(execution.run_id), "actor": actor}
    roles = list(user_roles or [])

    try:
        for step_id in order:
            step = steps_by_id[step_id]
            input_data = _resolve_input_rows(step, step_id, predecessors[step_id], outputs)
            attempts = step.retry_count + 1
            last_error: Exception | None = None
            step_output: Any = None
            for _attempt in range(attempts):
                try:
                    step_output = _execute_step(
                        step,
                        input_data=input_data,
                        context=context,
                        actor=actor,
                        tenant_id=tenant_id,
                        user_roles=roles,
                    )
                    last_error = None
                    break
                except UnsupportedStepTypeError:
                    raise
                except Exception as exc:  # noqa: BLE001 - recorded, then re-raised below
                    last_error = exc
            if last_error is not None:
                raise StepExecutionError(
                    f"step {step_id!r} ({step.step_type}) failed after "
                    f"{attempts} attempt(s): {last_error}"
                ) from last_error
            outputs[step_id] = step_output
            results.append(
                {
                    "step_id": step_id,
                    "name": step.name,
                    "step_type": step.step_type,
                    "rows": len(step_output) if isinstance(step_output, list) else None,
                }
            )
    except PipelineEngineError as exc:
        execution.status = PipelineExecution.Status.FAILED
        execution.error = str(exc)
        execution.step_results = results
        execution.finished_at = timezone.now()
        execution.save(
            update_fields=["status", "error", "step_results", "finished_at", "updated_at"]
        )
        ReceiptLedger.write(
            tenant_id,
            action="pipeline.run",
            actor=actor,
            resource_type="pipeline",
            resource_id=str(pipeline.id),
            outcome=Receipt.Outcome.FAILURE,
            after={"run_id": str(execution.run_id), "status": execution.status},
            details={"error": str(exc), "steps_completed": len(results)},
        )
        raise

    execution.status = PipelineExecution.Status.SUCCEEDED
    execution.step_results = results
    execution.finished_at = timezone.now()
    execution.save(update_fields=["status", "step_results", "finished_at", "updated_at"])
    ReceiptLedger.write(
        tenant_id,
        action="pipeline.run",
        actor=actor,
        resource_type="pipeline",
        resource_id=str(pipeline.id),
        outcome=Receipt.Outcome.SUCCESS,
        after={"run_id": str(execution.run_id), "status": execution.status},
        details={"steps_completed": len(results)},
    )
    return execution
