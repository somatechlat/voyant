"""Scheduled-job execution body — the ONE per-firing executor.

Kestra v2.1.2 is the ONE trigger engine (VOY-ARCH-LAW-00, Phase 1.2 atomic
flip): a compiled schedule flow fires its trigger and calls
``POST /v1/internal/kestra/scrape-start`` (SERVICE auth route,
``apps/scraper/api_kestra_callback.py``). The callback claims the
``(schedule, slot)`` row in the ``ScheduleFiring`` ledger (unique constraint =
exactly once per slot), checks the human-approved enable grant
(``service.is_enable_granted``) and calls :func:`execute_scheduled_job`.

The in-repo ``SchedulerRunner.tick`` is gone. Nothing in this module computes
cron slots or decides when a schedule is due — that is Kestra's trigger. This
module keeps only what the callback needs to run one already-claimed firing:

* the stored job is the single source of truth for URLs, selectors, options;
* one ``ScrapeRun`` row is created per firing (trigger attribution);
* the job body dispatches through the shared pure-execution path (Temporal
  ``ScrapeWorkflow``, ``apps.scraper.api_core._start_scrape_workflow`` — the
  same path ``POST /v1/scrape/start`` uses);
* a URL-less job fails closed with a terminal ``failed`` run (never a run
  stuck ``running``).
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from django.utils import timezone as tz

__all__ = [
    "execute_scheduled_job",
]


def execute_scheduled_job(
    tenant_id: str,
    schedule,
    firing,
    *,
    dispatch: Callable[..., Any] | None = None,
) -> dict[str, Any]:
    """Execute the stored job of one firing — the callback's executor.

    Creates the per-run record (``ScrapeRun`` — a verified run record, the
    source-of-truth for trigger attribution) and dispatches the stored job
    through the SAME pure-execution path the API uses (Temporal
    ``ScrapeWorkflow``, workflow id ``scrape-<run id>``). The dispatch is
    asynchronous by design — like ``POST /v1/scrape/start``, a successful
    dispatch leaves the run row ``running``; completion bookkeeping is the
    workflow's, never faked here (``finalize_job`` transitions the run to its
    terminal state exactly once).

    Identity law — the two ids are DIFFERENT things and travel separately:
    ``job_id`` is the stored ``ScrapeJob`` PK (``schedule.task.job_id`` — every
    activity-side bookkeeping row keys on it) and ``run_id`` is the per-firing
    ``ScrapeRun`` PK. A run id is never dispatched as a job id (that seam once
    broke every Temporal bookkeeping write: artifact FK IntegrityError loops,
    silent 0-row job updates, runs stuck ``running``).

    ``dispatch`` is injectable so the executor's own bookkeeping is testable
    without a live workflow server; production uses
    ``apps.scraper.api_core._start_scrape_workflow``.
    """
    if dispatch is None:
        from apps.scraper.api_core import _start_scrape_workflow

        dispatch = _start_scrape_workflow

    from apps.scraper.models import ScrapeRun

    job = schedule.task
    urls = list(job.urls or [])
    run = ScrapeRun.objects.create(
        task=job,
        tenant_id=tenant_id,
        status=ScrapeRun.Status.RUNNING,
        trace_id=f"schedule-{schedule.id}:{firing.due_at.isoformat()}",
        started_at=tz.now(),
    )
    try:
        if not urls:
            # The workflow would fail as non-retryable and finalize_job would
            # never run — the run would be stuck `running` forever. Refuse
            # here instead so the run reaches a terminal state exactly once.
            raise ValueError(
                "scheduled job has no URLs — nothing to execute "
                "(run recorded failed; the slot stays claimed)"
            )
        dispatch(
            job_id=str(job.job_id),
            run_id=str(run.id),
            urls=urls,
            selectors=job.selectors,
            options=dict(job.options or {}),
            tenant_id=tenant_id,
        )
    except Exception:
        run.status = ScrapeRun.Status.FAILED
        run.completed_at = tz.now()
        run.duration_ms = 0
        run.save(update_fields=["status", "completed_at", "duration_ms", "updated_at"])
        raise
    return {
        "run_id": str(run.id),
        "job_id": str(job.job_id),
        "dispatch": "temporal.scrape_workflow",
        "urls": urls,
    }
