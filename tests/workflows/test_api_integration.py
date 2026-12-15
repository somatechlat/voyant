"""Database integration tests for workflow API helpers and models."""

import uuid

import pytest
from django.utils import timezone

from apps.workflows.api import ArtifactInfo
from apps.workflows.models import Artifact, Job, PresetJob

# ---------------------------------------------------------------------------
# Database Integration Tests for API Helpers
# ---------------------------------------------------------------------------


@pytest.mark.django_db
class TestJobModelAPIIntegration:
    """Integration tests between Job model and API response helpers."""

    def test_create_and_retrieve_job(self):
        """Job can be created and retrieved from the database."""
        job = Job.objects.create(
            tenant_id="t1",
            job_type="ingest",
            source_id="src-1",
            parameters={"mode": "full", "tables": ["users"]},
        )
        retrieved = Job.objects.get(id=job.id)
        assert retrieved.job_type == "ingest"
        assert retrieved.source_id == "src-1"
        assert retrieved.parameters == {"mode": "full", "tables": ["users"]}

    def test_job_lifecycle_queued_to_completed(self):
        """Job can transition through its full lifecycle."""
        job = Job.objects.create(
            tenant_id="t1", job_type="profile", source_id="src-1"
        )
        assert job.status == "queued"

        # Transition to running
        job.status = "running"
        job.started_at = timezone.now()
        job.progress = 50
        job.save(update_fields=["status", "started_at", "progress"])

        job.refresh_from_db()
        assert job.status == "running"
        assert job.started_at is not None
        assert job.progress == 50

        # Transition to completed
        job.status = "completed"
        job.completed_at = timezone.now()
        job.progress = 100
        job.result_summary = {"rows_profiled": 5000}
        job.save(update_fields=["status", "completed_at", "progress", "result_summary"])

        job.refresh_from_db()
        assert job.status == "completed"
        assert job.completed_at is not None
        assert job.progress == 100
        assert job.result_summary == {"rows_profiled": 5000}

    def test_job_lifecycle_queued_to_failed(self):
        """Job can transition from queued to failed with error message."""
        job = Job.objects.create(
            tenant_id="t1", job_type="ingest", source_id="src-1"
        )
        job.status = "failed"
        job.error_message = "Connection refused by source"
        job.save(update_fields=["status", "error_message"])

        job.refresh_from_db()
        assert job.status == "failed"
        assert job.error_message == "Connection refused by source"

    def test_job_lifecycle_queued_to_cancelled(self):
        """Job can be cancelled."""
        job = Job.objects.create(
            tenant_id="t1", job_type="ingest", source_id="src-1"
        )
        job.status = "cancelled"
        job.save(update_fields=["status"])

        job.refresh_from_db()
        assert job.status == "cancelled"

    def test_multiple_jobs_for_same_tenant(self):
        """Multiple jobs can exist for the same tenant."""
        for i in range(5):
            Job.objects.create(
                tenant_id="t1", job_type="ingest", source_id=f"src-{i}"
            )

        jobs = Job.objects.filter(tenant_id="t1")
        assert jobs.count() == 5

    def test_job_filter_by_status(self):
        """Jobs can be filtered by status."""
        Job.objects.create(tenant_id="t1", job_type="ingest", status="queued")
        Job.objects.create(tenant_id="t1", job_type="ingest", status="running")
        Job.objects.create(tenant_id="t1", job_type="ingest", status="completed")
        Job.objects.create(tenant_id="t1", job_type="ingest", status="queued")

        queued = Job.objects.filter(status="queued")
        assert queued.count() == 2

        running = Job.objects.filter(status="running")
        assert running.count() == 1

    def test_job_filter_by_job_type(self):
        """Jobs can be filtered by job_type."""
        Job.objects.create(tenant_id="t1", job_type="ingest", status="queued")
        Job.objects.create(tenant_id="t1", job_type="profile", status="queued")
        Job.objects.create(tenant_id="t1", job_type="ingest", status="queued")

        ingest_jobs = Job.objects.filter(job_type="ingest")
        assert ingest_jobs.count() == 2

        profile_jobs = Job.objects.filter(job_type="profile")
        assert profile_jobs.count() == 1


@pytest.mark.django_db
class TestPresetJobAPIIntegration:
    """Integration tests between PresetJob model and API."""

    def test_create_and_execute_preset_job(self):
        """PresetJob can be created with running status for execution."""
        preset = PresetJob.objects.create(
            tenant_id="t1",
            preset_name="quality.data_profiling",
            source_id="src-1",
            parameters={"table": "users", "sample_size": 10000},
            status="running",
        )
        assert preset.status == "running"
        assert preset.parameters["table"] == "users"

    def test_preset_job_lifecycle(self):
        """PresetJob can transition through its lifecycle."""
        preset = PresetJob.objects.create(
            tenant_id="t1",
            preset_name="quality.data_checks",
            source_id="src-1",
            parameters={"table": "orders", "checks": ["nulls"]},
        )
        assert preset.status == "queued"

        preset.status = "running"
        preset.save(update_fields=["status"])
        preset.refresh_from_db()
        assert preset.status == "running"

        preset.status = "completed"
        preset.save(update_fields=["status"])
        preset.refresh_from_db()
        assert preset.status == "completed"


@pytest.mark.django_db
class TestArtifactAPIIntegration:
    """Integration tests between Artifact model and API response helpers."""

    def test_create_multiple_artifacts_for_job(self):
        """Multiple artifacts can be associated with a single job."""
        job_id = str(uuid.uuid4())
        Artifact.objects.create(
            tenant_id="t1",
            artifact_id=f"{job_id}-profile",
            job_id=job_id,
            artifact_type="profile",
            format="json",
            storage_path=f"/artifacts/{job_id}/profile.json",
            size_bytes=4096,
        )
        Artifact.objects.create(
            tenant_id="t1",
            artifact_id=f"{job_id}-chart",
            job_id=job_id,
            artifact_type="chart",
            format="png",
            storage_path=f"/artifacts/{job_id}/chart.png",
            size_bytes=20480,
        )

        artifacts = Artifact.objects.filter(job_id=job_id).order_by("-created_at")
        assert artifacts.count() == 2
        assert artifacts[0].artifact_type == "chart"
        assert artifacts[1].artifact_type == "profile"

    def test_artifact_to_artifact_info_mapping(self):
        """Artifact model fields map correctly to ArtifactInfo schema."""
        artifact = Artifact.objects.create(
            tenant_id="t1",
            artifact_id="art-map-test",
            job_id="j1",
            artifact_type="report",
            format="pdf",
            storage_path="/reports/report.pdf",
            size_bytes=102400,
        )
        info = ArtifactInfo(
            artifact_id=artifact.artifact_id,
            job_id=artifact.job_id,
            artifact_type=artifact.artifact_type,
            format=artifact.format,
            storage_path=artifact.storage_path,
            size_bytes=artifact.size_bytes,
            created_at=artifact.created_at.isoformat(),
        )
        assert info.artifact_id == "art-map-test"
        assert info.job_id == "j1"
        assert info.artifact_type == "report"
        assert info.format == "pdf"
        assert info.size_bytes == 102400
