"""
GDPR Deletion Activities: Temporal activities for GDPR right-to-erasure.

Each activity handles deletion of user data within a specific domain and
is registered with the Temporal worker for orchestrated execution by the
GDPRDeletionWorkflow.
"""

from __future__ import annotations

import hashlib
import json
import logging
import uuid
from datetime import UTC, datetime
from typing import Any

from temporalio import activity

logger = logging.getLogger(__name__)


class GDPRDeletionActivities:
    """Activities for GDPR Article 17 right-to-erasure."""

    # ── Ontology entities ──────────────────────────────────────────────

    @activity.defn(name="delete_ontology_objects")
    def delete_ontology_objects(self, params: dict[str, Any]) -> dict[str, Any]:
        """Delete ontology entities created by the user.

        Covers the ontology models that carry user attribution
        (``created_by``): ``ValueType`` and ``Function``. ``Object``/``Link``
        rows have no user-attribution field (data-model gap — see report) and
        cannot be erased per-user.
        """
        from apps.ontology.models import Function, ValueType

        tenant_id = params["tenant_id"]
        user_id = params["user_id"]

        value_types = ValueType.objects.filter(
            tenant_id=tenant_id, created_by=user_id
        )
        functions = Function.objects.filter(tenant_id=tenant_id, created_by=user_id)
        vt_count = value_types.count()
        fn_count = functions.count()
        value_types.delete()
        functions.delete()

        count = vt_count + fn_count
        logger.info("Deleted %d ontology entities for user=%s", count, user_id)
        return {
            "domain": "ontology",
            "deleted_count": count,
            "value_types": vt_count,
            "functions": fn_count,
        }

    # ── Scraper jobs ────────────────────────────────────────────────────

    @activity.defn(name="delete_scraper_jobs")
    def delete_scraper_jobs(self, params: dict[str, Any]) -> dict[str, Any]:
        """Delete all scraper/workflow jobs initiated by the user.

        Covers workflow ``Job`` rows attributable to the user via
        ``parameters.user_id``. ``ScrapeJob`` rows carry no user attribution
        (see report: data-model gap) and therefore cannot be erased per-user.
        """
        from apps.workflows.models import Job

        tenant_id = params["tenant_id"]
        user_id = params["user_id"]

        # Jobs are linked via soma_session_id or stored metadata; also
        # remove jobs whose parameters reference this user.
        jobs = Job.objects.filter(tenant_id=tenant_id, parameters__user_id=user_id)
        count = jobs.count()
        jobs.delete()

        logger.info("Deleted %d scraper/workflow jobs for user=%s", count, user_id)
        return {"domain": "scraper", "deleted_count": count}

    # ── ML artifacts ───────────────────────────────────────────────────

    @activity.defn(name="delete_ml_runs")
    def delete_ml_runs(self, params: dict[str, Any]) -> dict[str, Any]:
        """Delete artifacts attributable to the user.

        Covers workflow ``Artifact`` rows whose ``job_id`` points at a job
        initiated by the user (``Job.parameters.user_id``). MLflow-compatible
        ``ml_platform.Run``/``RunArtifact`` rows carry no user-attribution
        field (data-model gap — see report) and cannot be erased per-user.

        Must run BEFORE ``delete_scraper_jobs``: the job row is the attribution
        link for artifacts, so deleting jobs first orphans their artifacts.
        """
        from apps.workflows.models import Artifact, Job

        tenant_id = params["tenant_id"]
        user_id = params["user_id"]

        user_job_ids = [
            str(jid)
            for jid in Job.objects.filter(
                tenant_id=tenant_id, parameters__user_id=user_id
            ).values_list("id", flat=True)
        ]

        artifacts = Artifact.objects.filter(
            tenant_id=tenant_id, job_id__in=user_job_ids
        )
        count = artifacts.count()
        artifacts.delete()

        logger.info("Deleted %d artifacts for user=%s", count, user_id)
        return {"domain": "ml", "deleted_count": count, "artifacts": count}

    # ── Audit log anonymization ─────────────────────────────────────────

    @activity.defn(name="anonymize_audit_logs")
    def anonymize_audit_logs(self, params: dict[str, Any]) -> dict[str, Any]:
        """Anonymize PII in audit log entries rather than deleting them.

        Audit logs are retained for compliance; the ``actor``, ``ip_address``
        and ``user_agent`` fields are replaced with a deterministic hash so
        aggregate analytics still work. The ``details`` JSON is retained
        as-is (no PII contract on it — see report).
        """
        from apps.core.models import AuditLog

        tenant_id = params["tenant_id"]
        user_id = params["user_id"]
        anon_hash = hashlib.sha256(f"gdpr-anon:{user_id}".encode()).hexdigest()[:16]
        anon_label = f"gdpr-anon-{anon_hash}"

        logs = AuditLog.objects.filter(tenant_id=tenant_id, actor=user_id)
        count = logs.count()
        logs.update(
            actor=anon_label, ip_address="0.0.0.0", user_agent="gdpr-redacted"
        )

        logger.info("Anonymized %d audit log entries for user=%s", count, user_id)
        return {"domain": "audit", "anonymized_count": count}

    # ── Verification ────────────────────────────────────────────────────

    @activity.defn(name="verify_deletion")
    def verify_deletion(self, params: dict[str, Any]) -> dict[str, Any]:
        """Verify no residual user data remains in the tracked tables.

        Checks exactly the attributions the deletion activities rely on:
        ontology ``created_by``, workflow ``Job.parameters.user_id`` and
        audit ``actor``. Limitations are reported explicitly instead of
        being presented as verified:

        - MLflow ``ml_platform.Run``/``RunArtifact`` rows carry no user
          attribution at all (data-model gap — see report).
        - Artifact erasure is complete by construction inside
          ``delete_ml_runs``; post-hoc residual detection is impossible
          because its attribution link (the job row) is erased afterwards by
          ``delete_scraper_jobs``.
        """
        from apps.core.models import AuditLog
        from apps.ontology.models import Function, ValueType
        from apps.workflows.models import Job

        tenant_id = params["tenant_id"]
        user_id = params["user_id"]
        residuals: list[str] = []

        if ValueType.objects.filter(tenant_id=tenant_id, created_by=user_id).exists():
            residuals.append("ontology_value_types")
        if Function.objects.filter(tenant_id=tenant_id, created_by=user_id).exists():
            residuals.append("ontology_functions")
        if Job.objects.filter(tenant_id=tenant_id, parameters__user_id=user_id).exists():
            residuals.append("jobs")
        if AuditLog.objects.filter(tenant_id=tenant_id, actor=user_id).exists():
            residuals.append("audit_logs (not anonymized)")

        complete = len(residuals) == 0
        return {
            "complete": complete,
            "residuals": residuals,
            "unverified_domains": {
                "ml_runs": (
                    "ml_platform.Run/RunArtifact rows have no user-attribution "
                    "field; per-user erasure is impossible until the data model "
                    "gains one."
                ),
                "artifacts": (
                    "Artifact erasure is complete by construction in "
                    "delete_ml_runs; post-hoc residual detection is impossible "
                    "because the attribution link (job row) is erased by "
                    "delete_scraper_jobs."
                ),
            },
            "reason": (
                "All verifiable user data removed or anonymized; "
                "see unverified_domains"
                if complete
                else f"Residuals found: {residuals}"
            ),
        }

    # ── Certificate generation ──────────────────────────────────────────

    @activity.defn(name="generate_deletion_cert")
    def generate_deletion_cert(self, params: dict[str, Any]) -> dict[str, Any]:
        """Generate a JSON deletion certificate."""
        report = params["deletion_report"]
        now = datetime.now(UTC)

        certificate = {
            "certificate_id": str(uuid.uuid4()),
            "type": "gdpr_deletion_certificate",
            "version": "1.0",
            "issued_at": now.isoformat(),
            "subject": {
                "tenant_id": report["tenant_id"],
                "user_id": report["user_id"],
            },
            "deletion_summary": report.get("domains", {}),
            "verification": report.get("verification", {}),
            "verified": report.get("verified", False),
            "integrity_hash": None,
        }
        # Compute integrity hash (exclude the hash field itself)
        cert_copy = {k: v for k, v in certificate.items() if k != "integrity_hash"}
        certificate["integrity_hash"] = hashlib.sha256(
            json.dumps(cert_copy, sort_keys=True, default=str).encode()
        ).hexdigest()

        logger.info("Generated deletion certificate %s", certificate["certificate_id"])
        return certificate

    # ── Store certificate in MinIO ──────────────────────────────────────

    @activity.defn(name="store_certificate")
    def store_certificate(self, params: dict[str, Any]) -> dict[str, Any]:
        """Store the deletion certificate in MinIO via artifact_store.

        Fail-closed (RULES §14): a deletion certificate that cannot be
        persisted raises, so the workflow fails instead of returning a
        certificate path that does not exist.
        """
        import io

        from minio import Minio

        from apps.core.config import get_settings

        tenant_id = params["tenant_id"]
        user_id = params["user_id"]
        certificate = params["certificate"]
        certificate_id = certificate.get("certificate_id", str(uuid.uuid4()))

        settings = get_settings()
        storage_path = f"gdpr-certificates/{tenant_id}/{user_id}/{certificate_id}.json"

        from apps.core.lib.transport import minio_client_kwargs

        client = Minio(
            settings.minio_endpoint,
            access_key=settings.minio_access_key,
            secret_key=settings.minio_secret_key,
            **minio_client_kwargs(),
        )
        data = json.dumps(certificate, indent=2, default=str).encode()
        client.put_object(
            settings.minio_bucket_name,
            storage_path,
            io.BytesIO(data),
            length=len(data),
            content_type="application/json",
        )
        logger.info("Stored GDPR certificate at %s", storage_path)

        return {"storage_path": storage_path, "certificate_id": certificate_id}
