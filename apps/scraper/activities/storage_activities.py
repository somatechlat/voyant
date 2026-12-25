"""Temporal activities for artifact persistence and job finalization."""

import hashlib
import logging
from datetime import UTC, datetime
from typing import Any

from temporalio import activity

logger = logging.getLogger(__name__)


class TenantRequiredError(ValueError):
    """A storage activity was invoked without a tenant identity.

    Fail-closed (VOY-ARCH-LAW-00): artifact storage is tenant-scoped; an
    activity with no stated tenant FAILS loudly and is never stored under a
    default or shared tenant.
    """


class StorageActivities:
    """Artifact storage and job lifecycle activities."""

    @staticmethod
    def _load_models():
        """Lazy-load Django models to avoid import-time DB access."""
        from apps.scraper.models import ScrapeArtifact, ScrapeJob, ScrapeRun

        return ScrapeJob, ScrapeArtifact, ScrapeRun

    @staticmethod
    def _heartbeat_safe(message: str) -> None:
        """Emit Temporal heartbeat only when running inside activity context."""
        try:
            activity.heartbeat(message)
        except RuntimeError:
            return

    @activity.defn(name="store_artifact")
    def store_artifact(self, params: dict[str, Any]) -> dict[str, Any]:
        """
        Store extracted scrape data as a JSON artifact in MinIO.

        Creates or updates a ScrapeArtifact ORM record keyed by content hash
        to ensure idempotent storage regardless of retry count.

        Args:
            params:
                - job_id (str): Parent job ID — the ``ScrapeJob`` PK (the
                  ``ScrapeArtifact.job`` FK key). Never a run id.
                - run_id (str): Per-firing ``ScrapeRun`` PK to transition to a
                  terminal state exactly once (scheduler path; empty on the
                  API path, which has no run record).
                - tenant_id (str): REQUIRED tenant ID for partitioning. A
                  missing/blank tenant raises ``TenantRequiredError`` — the
                  activity fails, it is never stored under a default tenant.
                - url (str): Original source URL.
                - data (dict): Extracted data to persist.

        Returns:
            Dict with artifact_id, storage_path, content_hash, size_bytes, url.
        """
        from apps.core.lib.artifact_store import store_artifact

        _, ScrapeArtifact, _ = self._load_models()
        job_id = params.get("job_id")
        tenant_id = (params.get("tenant_id") or "").strip()
        if not tenant_id:
            raise TenantRequiredError(
                "store_artifact requires params['tenant_id']: artifact storage "
                "is tenant-scoped and refuses to store without a stated tenant"
            )
        url = params.get("url", "")
        data = params.get("data", {})

        self._heartbeat_safe(f"Storing artifact for {url}")

        ref = store_artifact(
            content=data,
            artifact_type="scrape_json",
            metadata={"job_id": job_id, "tenant_id": tenant_id, "source_url": url},
        )
        content_hash = hashlib.sha256(str(ref.hash).encode("utf-8")).hexdigest()
        artifact_id = f"scrape-{job_id}-{content_hash[:12]}"
        storage_path = ref.hash

        ScrapeArtifact.objects.update_or_create(
            artifact_id=artifact_id,
            defaults={
                "job_id": job_id,
                "artifact_type": ScrapeArtifact.ArtifactType.JSON,
                "format": "json",
                "storage_path": storage_path,
                "content_hash": ref.hash,
                "size_bytes": ref.size_bytes,
                "source_url": url,
                "metadata": {"artifact_ref": ref.to_dict()},
            },
        )

        return {
            "artifact_id": artifact_id,
            "storage_path": storage_path,
            "content_hash": ref.hash,
            "size_bytes": ref.size_bytes,
            "url": url,
        }

    @activity.defn(name="finalize_job")
    def finalize_job(self, params: dict[str, Any]) -> dict[str, Any]:
        """
        Finalize a scrape job by updating its ORM status and recording metrics.

        Sets the ``ScrapeJob`` status to 'succeeded' if zero errors occurred,
        'partial' otherwise, and — when a per-firing ``ScrapeRun`` is in play
        (scheduler path) — transitions that run to its terminal state. Both
        writes are idempotent and the run transition happens EXACTLY ONCE:
        the status filter refuses to rewrite an already-terminal run, so
        activity retries can never double-transition it.

        Args:
            params:
                - job_id (str): Job ID to finalize — the ``ScrapeJob`` PK.
                - run_id (str): Per-firing ``ScrapeRun`` PK to complete
                  (optional; empty on the API path). A non-empty unknown
                  run_id is bookkeeping corruption and fails loudly.
                - pages_fetched (int): Total pages successfully fetched.
                - bytes_processed (int): Total bytes processed.
                - artifact_count (int): Total artifacts created.
                - error_count (int): Total errors encountered.

        Returns:
            Summary dict with final status and all metrics.
        """
        job_id = params.get("job_id")
        run_id = params.get("run_id", "")
        pages_fetched = params.get("pages_fetched", 0)
        bytes_processed = params.get("bytes_processed", 0)
        artifact_count = params.get("artifact_count", 0)
        error_count = params.get("error_count", 0)

        self._heartbeat_safe(f"Finalizing job {job_id}")
        status = "succeeded" if error_count == 0 else "partial"

        ScrapeJob, _, ScrapeRun = self._load_models()
        ScrapeJob.objects.filter(job_id=job_id).update(
            status=status,
            pages_fetched=pages_fetched,
            bytes_processed=bytes_processed,
            artifact_count=artifact_count,
            error_count=error_count,
            finished_at=datetime.now(UTC),
        )
        run_summary = self._complete_run(ScrapeRun, run_id, error_count)

        return {
            "job_id": job_id,
            "status": status,
            "pages_fetched": pages_fetched,
            "bytes_processed": bytes_processed,
            "artifact_count": artifact_count,
            "error_count": error_count,
            "finished_at": datetime.now(UTC).isoformat(),
            **run_summary,
        }

    @staticmethod
    def _complete_run(run_model, run_id: str, error_count: int) -> dict[str, Any]:
        """Transition the per-firing ``ScrapeRun`` to a terminal state — once.

        Terminal mapping: zero errors → ``succeeded``; any error → ``failed``
        (``ScrapeRun`` has no 'partial' state). The ``status__in`` filter is the
        exactly-once guard: an already-terminal run is never rewritten, so a
        retried activity lands on the idempotent branch instead of
        double-transitioning (or moving time backwards). An empty ``run_id``
        (API path — no run record) is a no-op; a non-empty unknown ``run_id``
        is bookkeeping corruption and fails loudly, never silently.
        """
        if not run_id:
            return {"run_id": "", "run_status": ""}
        run = run_model.objects.filter(id=run_id).first()
        if run is None:
            raise ValueError(
                f"finalize_job: ScrapeRun {run_id} not found — the run/job id "
                "identity seam is broken (a run id may have been dispatched as "
                "a job id)"
            )
        now = datetime.now(UTC)
        duration_ms = (
            max(int((now - run.started_at).total_seconds() * 1000), 0) if run.started_at else 0
        )
        terminal = run_model.Status.SUCCEEDED if error_count == 0 else run_model.Status.FAILED
        updated = run_model.objects.filter(
            id=run_id,
            status__in=[run_model.Status.QUEUED, run_model.Status.RUNNING],
        ).update(
            status=terminal,
            completed_at=now,
            duration_ms=duration_ms,
        )
        run.refresh_from_db()
        return {
            "run_id": run_id,
            "run_status": run.status,
            "run_transitioned": bool(updated),
        }
