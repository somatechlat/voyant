"""Dataset versioning control-plane models (M2 first slice).

Five record types, all tenant-scoped (``TenantModel``) and strict — no
null-but-required semantics, no silent defaults over bad input:

* :class:`Dataset`       — a named, versioned table within a tenant.
* :class:`DatasetRef`    — a branch/tag/hash-style pointer at a snapshot.
* :class:`DatasetSnapshot` — one immutable content-hashed snapshot of a dataset.
* :class:`ReleaseManifest` — an immutable-on-release binding of snapshots +
  git SHA + ontology version (reproducibility guarantee).
* :class:`PipelineRun`   — one execution of a transform spec with declared I/O
  bindings (input/output snapshots + spec hash + git SHA), checkpointable and
  resumable.

Every model validates its fields in :meth:`save` and enforces tenant scoping
through ``objects.for_tenant(...)`` querysets. Uniqueness (dataset name per
tenant, ref name per dataset, snapshot hash per dataset, manifest name per
tenant) is pre-checked for a typed error and backstopped by DB constraints.

Release manifests are immutable once released: mutating protected fields or
skipping the ``draft -> released -> merged`` transitions raises. The guard lives
in :meth:`save` — ``QuerySet.update()`` bypasses it and is not supported for
manifests.

``ReleaseManifest`` and ``PipelineRun`` live in :mod:`apps.versioning.models_release`
(file focus) and are re-exported here so ``apps.versioning.models`` remains the
single import site for the model set.
"""

from __future__ import annotations

from django.db import models

from apps.core.models import TenantModel, UUIDModel
from apps.versioning.errors import (
    DatasetConflictError,
    InvalidVersioningRequest,
    RefConflictError,
    SnapshotConflictError,
)
from apps.versioning.model_support import (
    APP_LABEL,
    MAX_ACTOR_LENGTH,
    MAX_NAME_LENGTH,
    MAX_REF_NAME_LENGTH,
    MAX_URI_LENGTH,
    VersioningManager,
)
from apps.versioning.models_release import (
    MANIFEST_PROTECTED_FIELDS,
    RUN_STATUS_CHOICES,
    RUN_STATUS_TRANSITIONS,
    PipelineRun,
    ReleaseManifest,
)
from apps.versioning.validators import (
    validate_dataset_name,
    validate_ref_name,
    validate_sha256_hex,
)

__all__ = [
    "APP_LABEL",
    "MANIFEST_PROTECTED_FIELDS",
    "RUN_STATUS_CHOICES",
    "RUN_STATUS_TRANSITIONS",
    "Dataset",
    "DatasetRef",
    "DatasetSnapshot",
    "PipelineRun",
    "ReleaseManifest",
    "VersioningManager",
]

class Dataset(TenantModel, UUIDModel):
    """A named, versioned dataset within one tenant."""

    name = models.CharField(
        max_length=MAX_NAME_LENGTH,
        help_text="Dataset name, unique per tenant; forms the lineage URN 'dataset:<name>'",
    )
    description = models.TextField(
        blank=True,
        default="",
        help_text="Human-readable description of the dataset",
    )

    objects = VersioningManager()

    class Meta:  # type: ignore[reportIncompatibleVariableOverride]
        app_label = APP_LABEL
        db_table = "voyant_versioning_dataset"
        verbose_name = "Dataset"
        verbose_name_plural = "Datasets"
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(
                fields=["tenant_id", "name"], name="uniq_versioning_dataset_tenant_name"
            ),
        ]

    def validate(self) -> None:
        validate_dataset_name(self.name)
        if not isinstance(self.description, str):
            raise InvalidVersioningRequest("dataset description must be a string")

    def save(self, *args, **kwargs) -> None:
        self.validate()
        existing = (
            Dataset.objects.for_tenant(self.tenant_id)
            .filter(name=self.name)
            .exclude(pk=self.pk)
            .first()
        )
        if existing is not None:
            raise DatasetConflictError(
                f"dataset {self.name!r} already exists in tenant {self.tenant_id!r}"
            )
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return f"{self.tenant_id}/{self.name}"


class DatasetSnapshot(TenantModel, UUIDModel):
    """One immutable, content-hashed snapshot of a dataset."""

    dataset = models.ForeignKey(
        Dataset,
        on_delete=models.CASCADE,
        related_name="snapshots",
        help_text="Dataset this snapshot belongs to",
    )
    content_hash = models.CharField(
        max_length=64,
        db_index=True,
        help_text="sha256 hex of the snapshot's canonical content (sorted rows)",
    )
    parent_snapshot = models.ForeignKey(
        "self",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="children",
        help_text="Previous snapshot of the dataset (lineage within the dataset)",
    )
    ref_name = models.CharField(
        max_length=MAX_REF_NAME_LENGTH,
        help_text="Ref (branch/tag/hash) this snapshot was created under",
    )
    created_by = models.CharField(
        max_length=MAX_ACTOR_LENGTH,
        help_text="Actor (user or service) that created the snapshot",
    )
    row_count = models.BigIntegerField(help_text="Rows in the snapshot")
    byte_size = models.BigIntegerField(help_text="Size of the stored snapshot file in bytes")
    storage_uri = models.CharField(
        max_length=MAX_URI_LENGTH,
        help_text="Where the snapshot bytes live (file:// URI in this slice)",
    )

    objects = VersioningManager()

    class Meta:  # type: ignore[reportIncompatibleVariableOverride]
        app_label = APP_LABEL
        db_table = "voyant_versioning_snapshot"
        verbose_name = "Dataset Snapshot"
        verbose_name_plural = "Dataset Snapshots"
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["tenant_id", "dataset", "content_hash"],
                name="uniq_versioning_snapshot_tenant_dataset_hash",
            ),
        ]

    def validate(self) -> None:
        validate_sha256_hex(self.content_hash)
        validate_ref_name(self.ref_name)
        if not isinstance(self.created_by, str) or not self.created_by.strip():
            raise InvalidVersioningRequest("snapshot created_by must be a non-empty string")
        if not isinstance(self.row_count, int) or self.row_count < 0:
            raise InvalidVersioningRequest("snapshot row_count must be a non-negative integer")
        if not isinstance(self.byte_size, int) or self.byte_size < 0:
            raise InvalidVersioningRequest("snapshot byte_size must be a non-negative integer")
        if not isinstance(self.storage_uri, str) or not self.storage_uri.startswith("file://"):
            raise InvalidVersioningRequest(
                f"snapshot storage_uri {self.storage_uri!r} must be a file:// URI "
                "(object-store backends are out of scope in this slice)"
            )

    def save(self, *args, **kwargs) -> None:
        self.validate()
        existing = (
            DatasetSnapshot.objects.for_tenant(self.tenant_id)
            .filter(dataset=self.dataset, content_hash=self.content_hash)
            .exclude(pk=self.pk)
            .first()
        )
        if existing is not None:
            raise SnapshotConflictError(
                f"snapshot {self.content_hash} already recorded for dataset "
                f"{self.dataset.name!r} in tenant {self.tenant_id!r}"
            )
        super().save(*args, **kwargs)

    @classmethod
    def record(
        cls,
        *,
        tenant_id: str,
        dataset: Dataset,
        content_hash: str,
        ref_name: str,
        created_by: str,
        row_count: int,
        byte_size: int,
        storage_uri: str,
        parent_snapshot: DatasetSnapshot | None = None,
    ) -> tuple[DatasetSnapshot, bool]:
        """Idempotently record a stored snapshot; returns ``(snapshot, created)``."""
        existing = (
            cls.objects.for_tenant(tenant_id)
            .filter(dataset=dataset, content_hash=content_hash)
            .first()
        )
        if existing is not None:
            return existing, False
        snapshot = cls(
            tenant_id=tenant_id,
            realm=dataset.realm,
            dataset=dataset,
            content_hash=content_hash,
            parent_snapshot=parent_snapshot,
            ref_name=ref_name,
            created_by=created_by,
            row_count=row_count,
            byte_size=byte_size,
            storage_uri=storage_uri,
        )
        snapshot.save()
        return snapshot, True

    def __str__(self) -> str:
        return f"{self.dataset.name}@{self.content_hash[:12]}"


class DatasetRef(TenantModel, UUIDModel):
    """A branch/tag/hash-style pointer at a dataset snapshot."""

    class RefType(models.TextChoices):
        BRANCH = "branch", "Branch"
        TAG = "tag", "Tag"
        HASH = "hash", "Hash"

    dataset = models.ForeignKey(
        Dataset,
        on_delete=models.CASCADE,
        related_name="refs",
        help_text="Dataset this ref points into",
    )
    name = models.CharField(
        max_length=MAX_REF_NAME_LENGTH,
        help_text="Ref name, unique per (tenant, dataset); single path-safe token",
    )
    ref_type = models.CharField(
        max_length=16,
        choices=RefType.choices,
        help_text="branch (moves fast-forward), tag and hash (immutable)",
    )
    head_snapshot = models.ForeignKey(
        DatasetSnapshot,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="+",
        help_text="Snapshot the ref currently points at (null = unborn branch)",
    )
    created_by = models.CharField(
        max_length=MAX_ACTOR_LENGTH,
        help_text="Actor that created the ref",
    )

    objects = VersioningManager()

    class Meta:  # type: ignore[reportIncompatibleVariableOverride]
        app_label = APP_LABEL
        db_table = "voyant_versioning_ref"
        verbose_name = "Dataset Ref"
        verbose_name_plural = "Dataset Refs"
        ordering = ["dataset", "name"]
        constraints = [
            models.UniqueConstraint(
                fields=["tenant_id", "dataset", "name"],
                name="uniq_versioning_ref_tenant_dataset_name",
            ),
        ]

    def validate(self) -> None:
        validate_ref_name(self.name)
        if self.ref_type not in self.RefType.values:
            raise InvalidVersioningRequest(
                f"ref_type {self.ref_type!r} must be one of {self.RefType.values!r}"
            )
        if self.ref_type == self.RefType.HASH:
            validate_sha256_hex(self.name, what="hash-style ref name")
            if self.head_snapshot is None:
                raise InvalidVersioningRequest("a hash-style ref must carry its head snapshot")
            if self.head_snapshot.content_hash != self.name:
                raise InvalidVersioningRequest(
                    f"hash-style ref {self.name!r} must point at the snapshot with the "
                    "same content hash"
                )
        if self.ref_type == self.RefType.TAG and self.head_snapshot is None:
            raise InvalidVersioningRequest("a tag ref must carry its head snapshot")
        if not isinstance(self.created_by, str) or not self.created_by.strip():
            raise InvalidVersioningRequest("ref created_by must be a non-empty string")

    def save(self, *args, **kwargs) -> None:
        self.validate()
        existing = (
            DatasetRef.objects.for_tenant(self.tenant_id)
            .filter(dataset=self.dataset, name=self.name)
            .exclude(pk=self.pk)
            .first()
        )
        if existing is not None:
            raise RefConflictError(
                f"ref {self.name!r} already exists on dataset {self.dataset.name!r} "
                f"in tenant {self.tenant_id!r}"
            )
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return f"{self.dataset.name}/{self.name} ({self.ref_type})"



__all__ = sorted(set(__all__))
