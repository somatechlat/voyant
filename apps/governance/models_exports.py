"""Export and derived-artifact models (Phase 1.6 · VOY-F-086).

Every export and every derived copy (cache, embedding, report) is one
``ExportArtifact`` row: the source it came from, the policy metadata stamp
carried by the file, its derived marking and a content hash. Export files and
derived artifacts are governed resources — reading one asks the shared marking
decision, so a copy never bypasses the source policy.
"""

from __future__ import annotations

from django.db import models

from apps.core.models import TenantModel, UUIDModel


class ExportArtifact(TenantModel, UUIDModel):
    """One exported file or derived artifact with its policy stamp and marking."""

    class ArtifactKind(models.TextChoices):
        EXPORT = "export", "Export"
        REIMPORT = "reimport", "Re-imported export"
        CACHE = "cache", "Cache"
        EMBEDDING = "embedding", "Embedding"
        REPORT = "report", "Report"

    artifact_kind = models.CharField(max_length=16, choices=ArtifactKind.choices)
    name = models.CharField(max_length=255, blank=True, default="")
    source_resource_type = models.CharField(max_length=64)
    source_resource_id = models.CharField(max_length=512)
    format = models.CharField(max_length=16, default="raw")
    content = models.TextField(blank=True, default="")
    content_hash = models.CharField(max_length=64, blank=True, default="")
    row_count = models.IntegerField(default=0)
    marking_level = models.CharField(max_length=64)
    marking_compartments = models.JSONField(default=list, blank=True)
    policy_stamp = models.JSONField(default=dict)
    actor = models.CharField(max_length=128, blank=True, default="")

    class Meta:  # type: ignore[reportIncompatibleVariableOverride]
        db_table = "voyant_export_artifact"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["tenant_id", "artifact_kind", "-created_at"]),
            models.Index(fields=["tenant_id", "source_resource_type", "source_resource_id"]),
        ]

    def __str__(self) -> str:
        return f"ExportArtifact({self.artifact_kind}:{self.name}={self.marking_level})"
