"""CRUCIBLE (10) — Eval engine REST API (Django Ninja).

Surface: create suites / test cases / evaluator configurations, trigger
synchronous runs against registered targets, and read runs + metrics.

Tenant isolation: every query is scoped by ``get_tenant_id(request)``
(the ``X-Tenant-ID`` request header, falling back to the request-context
tenant) — a suite/run/metric of another tenant is a 404, never a leak.

Registration (integrator, NOT edited here): in ``apps/core/api.py``::

    from apps.evals.api import evals_router
    api.add_router("/evals", evals_router, tags=["evals"])

and ``"apps.evals"`` in ``INSTALLED_APPS`` (``voyant_project/settings.py``).
"""

from __future__ import annotations

import logging
import uuid
from typing import Any

from django.db import IntegrityError, transaction
from ninja import Router
from ninja.errors import HttpError

from apps.core.middleware import get_current_user as get_context_user
from apps.core.middleware import get_tenant_id
from apps.core.security.auth import require_permission
from apps.evals.errors import (
    EvalError,
    EvalExecutionError,
    EvalRunError,
    UnknownTargetError,
)
from apps.evals.models import EvalMetric, EvalRun, EvalSuite, EvalTestCase, Evaluator
from apps.evals.ranking import rank_suite_runs
from apps.evals.registry import get_evaluator, list_evaluators
from apps.evals.regression_gate import evaluate_regression
from apps.evals.runner import SuiteRunner
from apps.evals.targets import get_target, list_targets

logger = logging.getLogger(__name__)

evals_router = Router(tags=["evals"], auth=require_permission("read:*"))


# ── Serialization ──────────────────────────────────────────────────────────


def _serialize_suite(suite: EvalSuite) -> dict[str, Any]:
    return {
        "id": str(suite.id),
        "name": suite.name,
        "description": suite.description,
        "tags": suite.tags,
        "metadata": suite.metadata,
        "tenant_id": suite.tenant_id,
        "test_case_count": suite.test_cases.count(),
        "evaluator_count": suite.evaluators.count(),
        "created_at": suite.created_at.isoformat(),
        "updated_at": suite.updated_at.isoformat(),
    }


def _serialize_case(case: EvalTestCase) -> dict[str, Any]:
    return {
        "id": str(case.id),
        "suite_id": str(case.suite_id),
        "name": case.name,
        "input": case.input,
        "expected": case.expected,
        "order": case.order,
        "metadata": case.metadata,
        "created_at": case.created_at.isoformat(),
    }


def _serialize_evaluator(evaluator: Evaluator) -> dict[str, Any]:
    return {
        "id": str(evaluator.id),
        "suite_id": str(evaluator.suite_id),
        "key": evaluator.key,
        "label": evaluator.label,
        "params": evaluator.params,
        "order": evaluator.order,
        "created_at": evaluator.created_at.isoformat(),
    }


def _serialize_run(run: EvalRun) -> dict[str, Any]:
    return {
        "id": str(run.id),
        "suite_id": str(run.suite_id),
        "status": run.status,
        "target_label": run.target_label,
        "triggered_by": run.triggered_by,
        "config": run.config,
        "summary": run.summary,
        "error": run.error,
        "started_at": run.started_at.isoformat(),
        "finished_at": run.finished_at.isoformat() if run.finished_at else None,
    }


def _serialize_metric(metric: EvalMetric) -> dict[str, Any]:
    case = metric.test_case if metric.test_case_id else None
    return {
        "id": str(metric.id),
        "run_id": str(metric.run_id),
        "test_case_id": str(metric.test_case_id) if metric.test_case_id else None,
        "case_name": case.name if case else None,
        "case_input": case.input if case else None,
        "case_expected": case.expected if case else None,
        "evaluator_key": metric.evaluator_key,
        "evaluator_label": metric.evaluator_label,
        "scope": metric.scope,
        "score": metric.score,
        "passed": metric.passed,
        "output": metric.output,
        "details": metric.details,
    }


# ── Lookup helpers (tenant-scoped, fail-closed) ─────────────────────────────


def _parse_uuid(raw: str, what: str) -> uuid.UUID:
    try:
        return uuid.UUID(raw)
    except (ValueError, AttributeError) as exc:
        raise HttpError(400, f"invalid {what} id {raw!r}") from exc


def _get_suite(tenant_id: str, suite_id: str) -> EvalSuite:
    pk = _parse_uuid(suite_id, "suite")
    suite = EvalSuite.objects.filter(tenant_id=tenant_id, id=pk).first()
    if suite is None:
        raise HttpError(404, "Eval suite not found")
    return suite


def _require_str(payload: dict[str, Any], key: str) -> str:
    value = payload.get(key)
    if not isinstance(value, str) or not value.strip():
        raise HttpError(400, f"{key} is required and must be a non-empty string")
    return value.strip()


def _require_user_realm(user: Any, surface: str) -> str:
    """Resolve the verified realm claim of the request principal — fail-closed.

    VOY-ARCH-LAW-00 §7 (no fallbacks): a realm is never invented. The API
    passes the verified realm claim of the authenticated principal (mirroring
    the capsule surface's ``_require_tenant_identity``); a missing claim is a
    broken identity claim and is REFUSED with a named reason — it is never
    substituted with a shared ``"default"`` realm.
    """
    realm = (getattr(user, "realm", "") or "").strip()
    if not realm:
        raise HttpError(
            403,
            f"{surface}: authenticated token has no realm claim; "
            "refusing to stamp eval rows on an unclaimed realm",
        )
    return realm


# ── Suites ─────────────────────────────────────────────────────────────────


@evals_router.get("/suites")
def list_suites(request):
    """List eval suites for the caller's tenant."""
    tenant_id = get_tenant_id(request)
    suites = EvalSuite.objects.filter(tenant_id=tenant_id).order_by("-created_at")[:200]
    return [_serialize_suite(s) for s in suites]


@evals_router.post("/suites", auth=require_permission("write:evals"))
def create_suite(request, payload: dict[str, Any]):
    """Create an eval suite.

    Body: name (required), description, tags (list of str), metadata (dict).
    """
    tenant_id = get_tenant_id(request)
    name = _require_str(payload, "name")
    tags = payload.get("tags", [])
    metadata = payload.get("metadata", {})
    if not isinstance(tags, list) or not all(isinstance(t, str) for t in tags):
        raise HttpError(400, "tags must be a list of strings")
    if not isinstance(metadata, dict):
        raise HttpError(400, "metadata must be an object")
    user = get_context_user()
    # Realm identity (VOY-ARCH-LAW-00 §7 — no fallbacks): resolved before the
    # transaction so the refusal can never be softened by the error channel.
    realm = _require_user_realm(user, "create_suite")
    try:
        with transaction.atomic():
            suite = EvalSuite.objects.create(
                tenant_id=tenant_id,
                realm=realm,
                name=name,
                description=str(payload.get("description", "")),
                tags=tags,
                metadata=metadata,
            )
    except IntegrityError as exc:
        raise HttpError(409, f"eval suite {name!r} already exists in this tenant") from exc
    return _serialize_suite(suite)


@evals_router.get("/suites/{suite_id}")
def get_suite(request, suite_id: str):
    """Suite detail including test cases and evaluator configurations."""
    suite = _get_suite(get_tenant_id(request), suite_id)
    return {
        **_serialize_suite(suite),
        "test_cases": [_serialize_case(c) for c in suite.test_cases.order_by("order", "name")],
        "evaluators": [
            _serialize_evaluator(e) for e in suite.evaluators.order_by("order", "label")
        ],
    }


# ── Test cases ─────────────────────────────────────────────────────────────


@evals_router.post("/suites/{suite_id}/cases", auth=require_permission("write:evals"))
def create_case(request, suite_id: str, payload: dict[str, Any]):
    """Add a test case to a suite.

    Body: name (required), input (required, any JSON), expected (required, any
    JSON), order (int), metadata (dict).
    """
    suite = _get_suite(get_tenant_id(request), suite_id)
    if "input" not in payload:
        raise HttpError(400, "input is required")
    if "expected" not in payload:
        raise HttpError(400, "expected is required")
    name = _require_str(payload, "name")
    order = payload.get("order", 0)
    if isinstance(order, bool) or not isinstance(order, int):
        raise HttpError(400, "order must be an integer")
    try:
        with transaction.atomic():
            case = EvalTestCase.objects.create(
                tenant_id=suite.tenant_id,
                realm=suite.realm,
                suite=suite,
                name=name,
                input=payload["input"],
                expected=payload["expected"],
                order=order,
                metadata=payload.get("metadata", {}),
            )
    except IntegrityError as exc:
        raise HttpError(409, f"test case {name!r} already exists in this suite") from exc
    return _serialize_case(case)


@evals_router.get("/suites/{suite_id}/cases")
def list_cases(request, suite_id: str):
    """List a suite's test cases in execution order."""
    suite = _get_suite(get_tenant_id(request), suite_id)
    return [_serialize_case(c) for c in suite.test_cases.order_by("order", "name")]


# ── Evaluator configurations ───────────────────────────────────────────────


@evals_router.get("/evaluators")
def list_evaluator_types(request):
    """The registered evaluator library (built-ins + custom registrations)."""
    return [{"key": spec.key, "description": spec.description} for spec in list_evaluators()]


@evals_router.get("/targets")
def list_target_types(request):
    """Registered run targets (e.g. 'llm_completion', agent callbacks)."""
    return [{"name": name} for name in list_targets()]


@evals_router.post("/suites/{suite_id}/evaluators", auth=require_permission("write:evals"))
def create_evaluator(request, suite_id: str, payload: dict[str, Any]):
    """Bind an evaluator configuration to a suite.

    Body: key (registry key, required), label (defaults to key), params (dict,
    validated against the evaluator's contract at creation time), order (int).
    """
    suite = _get_suite(get_tenant_id(request), suite_id)
    key = _require_str(payload, "key")
    try:
        spec = get_evaluator(key)
        params = spec.validate_params(dict(payload.get("params", {})))
    except EvalError as exc:
        raise HttpError(400, f"invalid evaluator configuration: {exc}") from exc
    label = payload.get("label") or key
    if not isinstance(label, str) or not label.strip():
        raise HttpError(400, "label must be a non-empty string")
    order = payload.get("order", 0)
    if isinstance(order, bool) or not isinstance(order, int):
        raise HttpError(400, "order must be an integer")
    try:
        with transaction.atomic():
            evaluator = Evaluator.objects.create(
                tenant_id=suite.tenant_id,
                realm=suite.realm,
                suite=suite,
                key=key,
                label=label.strip(),
                params=params,
                order=order,
            )
    except IntegrityError as exc:
        raise HttpError(409, f"evaluator label {label!r} already exists in this suite") from exc
    return _serialize_evaluator(evaluator)


# ── Runs ───────────────────────────────────────────────────────────────────


@evals_router.post("/suites/{suite_id}/runs", auth=require_permission("write:evals"))
def trigger_run(request, suite_id: str, payload: dict[str, Any]):
    """Execute a suite against a registered target (synchronous).

    Body: target (registry name, required — e.g. 'llm_completion'), config
    (dict, optional run configuration), triggered_by (str, optional).

    Returns the completed run with its aggregate summary. If execution fails,
    the run is persisted with status 'failed' and the endpoint returns 422 with
    the run id and error — failures are never returned as success.
    """
    tenant_id = get_tenant_id(request)
    suite = _get_suite(tenant_id, suite_id)
    target_name = _require_str(payload, "target")
    try:
        target_fn = get_target(target_name)
    except UnknownTargetError as exc:
        raise HttpError(400, str(exc)) from exc

    user = get_context_user()
    config = payload.get("config", {})
    if not isinstance(config, dict):
        raise HttpError(400, "config must be an object")
    runner = SuiteRunner(target_fn)
    # Realm identity (VOY-ARCH-LAW-00 §7 — no fallbacks): the verified realm
    # claim of the principal, resolved before the run so the refusal is the
    # API's named 403 and never a "default" invention.
    realm = _require_user_realm(user, "run_suite")
    try:
        run = runner.run(
            suite,
            target_label=target_name,
            tenant_id=tenant_id,
            realm=realm,
            triggered_by=str(payload.get("triggered_by") or (user.user_id if user else "system")),
            config=config,
        )
    except EvalExecutionError as exc:
        raise HttpError(422, f"eval run failed: {exc}") from exc
    except EvalRunError as exc:
        raise HttpError(422, f"eval run cannot start: {exc}") from exc
    return {**_serialize_run(run), "metrics": [_serialize_metric(m) for m in _case_metrics(run)]}


@evals_router.get("/runs")
def list_runs(request, suite_id: str | None = None):
    """List eval runs for the caller's tenant, newest first."""
    tenant_id = get_tenant_id(request)
    qs = EvalRun.objects.filter(tenant_id=tenant_id)
    if suite_id:
        qs = qs.filter(suite_id=_parse_uuid(suite_id, "suite"))
    return [_serialize_run(r) for r in qs.order_by("-started_at")[:200]]


@evals_router.get("/runs/{run_id}")
def get_run(request, run_id: str):
    """Run detail: status, error, and aggregate summary."""
    tenant_id = get_tenant_id(request)
    pk = _parse_uuid(run_id, "run")
    run = EvalRun.objects.filter(tenant_id=tenant_id, id=pk).first()
    if run is None:
        raise HttpError(404, "Eval run not found")
    return _serialize_run(run)


def _case_metrics(run: EvalRun) -> list[EvalMetric]:
    return list(
        run.metrics.filter(scope=EvalMetric.Scope.CASE)
        .select_related("test_case")
        .order_by("created_at")
    )


@evals_router.get("/runs/{run_id}/metrics")
def list_metrics(request, run_id: str, scope: str | None = None):
    """Metrics of a run (per-case and aggregate), optionally filtered by scope."""
    tenant_id = get_tenant_id(request)
    pk = _parse_uuid(run_id, "run")
    run = EvalRun.objects.filter(tenant_id=tenant_id, id=pk).first()
    if run is None:
        raise HttpError(404, "Eval run not found")
    qs = run.metrics.all()
    if scope is not None:
        if scope not in (EvalMetric.Scope.CASE, EvalMetric.Scope.AGGREGATE):
            raise HttpError(400, f"scope must be 'case' or 'aggregate', got {scope!r}")
        qs = qs.filter(scope=scope)
    return [_serialize_metric(m) for m in qs.select_related("test_case").order_by("created_at")]


@evals_router.get("/runs/{run_id}/regression")
def get_regression(
    request,
    run_id: str,
    baseline_run_id: str | None = None,
    threshold: float | None = None,
    max_drop: float | None = None,
):
    """Regression gate of a run: fails with a named reason below threshold/drop.

    Quality is the run's mean per-case score. ``threshold`` and ``max_drop``
    fall back to the suite's ``metadata.regression`` mapping when omitted; a
    ``baseline_run_id`` compares the run to a baseline run's mean score.
    """
    tenant_id = get_tenant_id(request)
    pk = _parse_uuid(run_id, "run")
    run = EvalRun.objects.filter(tenant_id=tenant_id, id=pk).select_related("suite").first()
    if run is None:
        raise HttpError(404, "Eval run not found")
    baseline = None
    if baseline_run_id:
        b_pk = _parse_uuid(baseline_run_id, "baseline run")
        baseline = EvalRun.objects.filter(tenant_id=tenant_id, id=b_pk).first()
        if baseline is None:
            raise HttpError(404, "Baseline eval run not found")
    try:
        verdict = evaluate_regression(
            run, baseline_run=baseline, threshold=threshold, max_drop=max_drop
        )
    except EvalRunError as exc:
        raise HttpError(400, str(exc)) from exc
    return {
        "run_id": str(run.id),
        "suite_id": str(run.suite_id),
        "baseline_run_id": str(baseline.id) if baseline else None,
        **verdict.as_dict(),
    }


@evals_router.get("/suites/{suite_id}/ranking")
def ranking(request, suite_id: str, metric: str = "pass_rate", order: str = "desc"):
    """Grid-search ranking of a suite's completed runs with per-case breakdowns."""
    tenant_id = get_tenant_id(request)
    suite = _get_suite(tenant_id, suite_id)
    try:
        entries = rank_suite_runs(tenant_id, suite.id, metric=metric, order=order)
    except ValueError as exc:
        raise HttpError(400, str(exc)) from exc
    return {
        "suite_id": str(suite.id),
        "suite_name": suite.name,
        "metric": metric,
        "order": order,
        "entries": entries,
    }
