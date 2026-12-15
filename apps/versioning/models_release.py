"""Release manifest and pipeline run models (lifecycle + reproducibility).

Kept in a sibling module to ``models.py`` purely for file focus — every model
is registered under the same app (``versioning``) and re-exported from
``apps.versioning.models``.
"""

from __future__ import annotations

import uuid

from django.db import models

from apps.core.models import TenantModel, UUIDModel
from apps.versioning.errors import (
    InvalidVersioningRequest,
    ManifestConflictError,
    ManifestImmutableError,
    ManifestStateError,
    RunStateError,
)
from apps.versioning.model_support import (
    APP_LABEL,
    MAX_ACTOR_LENGTH,
    MAX_NAME_LENGTH,
    VersioningManager,
    validate_snapshot_bindings,
)
from apps.versioning.validators import (
    REF_NAME_RE,
    validate_dataset_name,
    validate_git_sha,
    validate_ref_name,
    validate_sha256_hex,
)

MANIFEST_PROTECTED_FIELDS = (
    "name",
    "dataset_snapshots",
    "git_sha",
    "ontology_version",
    "created_by",
    "notes",
)

RUN_STATUS_CHOICES = [
    ("pending", "Pending"),
    ("running", "Running"),
    ("succeeded", "Succeeded"),
    ("failed", "Failed"),
    ("killed", "Killed"),
]

RUN_STATUS_TRANSITIONS = {
    "pending": {"running"},
    "running": {"succeeded", "failed", "killed"},
    "killed": {"running"},
    "succeeded": set(),
    "failed": set(),
}


class ReleaseManifest(TenantModel, UUIDModel):
    """A reproducible release: dataset snapshots + git SHA + ontology version.

    ``dataset_snapshots`` is a JSON list of binding entries
    ``{"dataset": str, "snapshot_hash": str, "ref": str | None}`` — the ``ref``
    key records which ref the release was cut from (used by the ref catalog to
    refuse deleting a ref a **released** manifest binds).

    A released manifest is immutable: mutating protected fields raises
    :class:`ManifestImmutableError`, and status only moves
    ``draft -> released -> merged`` (via :meth:`release` / :meth:`merge`). The
    guard lives in :meth:`save`; ``QuerySet.update()`` bypasses it and is not
    supported for manifests.
    """

    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        RELEASED = "released", "Released"
        MERGED = "merged", "Merged"

    name = models.CharField(
        max_length=MAX_NAME_LENGTH,
        help_text="Manifest name, unique per tenant; single path-safe token",
    )
    dataset_snapshots = models.JSONField(
        default=list,
        help_text=(
            "Snapshot bindings: list of {dataset, snapshot_hash, ref?} — every "
            "entry resolves to one immutable snapshot"
        ),
    )
    git_sha = models.CharField(
        max_length=64,
        blank=True,
        default="",
        help_text="git SHA of the code the release binds (empty = not recorded, never faked)",
    )
    ontology_version = models.CharField(
        max_length=64,
        blank=True,
        default="",
        help_text="Ontology version the release binds (empty = not recorded)",
    )
    created_by = models.CharField(
        max_length=MAX_ACTOR_LENGTH,
        help_text="Actor that created the manifest",
    )
    notes = models.TextField(
        blank=True,
        default="",
        help_text="Free-form release notes (frozen once released)",
    )
    status = models.CharField(
        max_length=16,
        choices=Status.choices,
        default=Status.DRAFT,
        help_text="Lifecycle state: draft -> released -> merged",
    )

    objects = VersioningManager()

    _ALLOWED_TRANSITIONS = {
        Status.DRAFT: {Status.DRAFT, Status.RELEASED},
        Status.RELEASED: {Status.RELEASED, Status.MERGED},
        Status.MERGED: {Status.MERGED},
    }

    class Meta:  # type: ignore[reportIncompatibleVariableOverride]
        app_label = APP_LABEL
        db_table = "voyant_versioning_manifest"
        verbose_name = "Release Manifest"
        verbose_name_plural = "Release Manifests"
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["tenant_id", "name"], name="uniq_versioning_manifest_tenant_name"
            ),
        ]

    def validate(self) -> None:
        if not isinstance(self.name, str) or not self.name.strip():
            raise InvalidVersioningRequest("manifest name must be a non-empty string")
        if len(self.name) > MAX_NAME_LENGTH or not REF_NAME_RE.match(self.name):
            raise InvalidVersioningRequest(
                f"manifest name {self.name!r} must be a single path-safe token of at "
                f"most {MAX_NAME_LENGTH} characters (letters, digits, '_', '.', '-')"
            )
        validate_git_sha(self.git_sha)
        if not isinstance(self.ontology_version, str):
            raise InvalidVersioningRequest("ontology_version must be a string")
        if not isinstance(self.notes, str):
            raise InvalidVersioningRequest("manifest notes must be a string")
        if not isinstance(self.created_by, str) or not self.created_by.strip():
            raise InvalidVersioningRequest("manifest created_by must be a non-empty string")
        if self.status not in self.Status.values:
            raise InvalidVersioningRequest(
                f"manifest status {self.status!r} must be one of {self.Status.values!r}"
            )
        self._validate_bindings(self.dataset_snapshots)

    @staticmethod
    def _validate_bindings(bindings: object) -> None:
        if not isinstance(bindings, list) or not bindings:
            raise InvalidVersioningRequest(
                "manifest dataset_snapshots must be a non-empty list of "
                "{dataset, snapshot_hash, ref?} entries"
            )
        seen: set[tuple[str, str]] = set()
        for entry in bindings:
            if not isinstance(entry, dict):
                raise InvalidVersioningRequest(
                    "each manifest binding must be a {dataset, snapshot_hash, ref?} dict"
                )
            unknown = set(entry) - {"dataset", "snapshot_hash", "ref"}
            missing = {"dataset", "snapshot_hash"} - set(entry)
            if unknown or missing:
                raise InvalidVersioningRequest(
                    f"manifest binding {entry!r} has unknown keys {sorted(unknown)!r} "
                    f"or missing keys {sorted(missing)!r}"
                )
            dataset = validate_dataset_name(entry["dataset"])
            digest = validate_sha256_hex(entry["snapshot_hash"], what="binding snapshot_hash")
            ref = entry.get("ref")
            if ref is not None:
                validate_ref_name(ref)
            key = (dataset, digest)
            if key in seen:
                raise InvalidVersioningRequest(
                    f"manifest binds snapshot {digest} of dataset {dataset!r} twice"
                )
            seen.add(key)

    def release(self) -> None:
        """Move draft -> released; the manifest becomes immutable."""
        if self.status != self.Status.DRAFT:
            raise ManifestStateError(
                f"manifest {self.name!r} is {self.status!r}; only a draft can be released"
            )
        self.status = self.Status.RELEASED
        self.save()

    def merge(self) -> None:
        """Move released -> merged (the release joined the main line)."""
        if self.status != self.Status.RELEASED:
            raise ManifestStateError(
                f"manifest {self.name!r} is {self.status!r}; only a released manifest "
                "can be merged"
            )
        self.status = self.Status.MERGED
        self.save()

    def save(self, *args, **kwargs) -> None:
        self.validate()
        existing = (
            ReleaseManifest.objects.for_tenant(self.tenant_id)
            .filter(name=self.name)
            .exclude(pk=self.pk)
            .first()
        )
        if existing is not None:
            raise ManifestConflictError(
                f"release manifest {self.name!r} already exists in tenant "
                f"{self.tenant_id!r}"
            )
        if self._state.adding:
            if self.status != self.Status.DRAFT:
                raise ManifestStateError(
                    "a new release manifest must start as 'draft'; transitions go "
                    "through release()/merge()"
                )
        else:
            current = type(self)._base_manager.filter(pk=self.pk).first()
            if current is None:
                raise ManifestStateError(
                    f"manifest {self.pk} disappeared before save — refusing to recreate it"
                )
            if self.status not in self._ALLOWED_TRANSITIONS[current.status]:
                raise ManifestStateError(
                    f"manifest status transition {current.status!r} -> {self.status!r} "
                    "is not allowed (draft -> released -> merged)"
                )
            if current.status != self.Status.DRAFT:
                changed = [
                    f for f in MANIFEST_PROTECTED_FIELDS
                    if getattr(current, f) != getattr(self, f)
                ]
                if changed:
                    raise ManifestImmutableError(
                        f"released manifest {self.name!r} is immutable; fields "
                        f"{changed!r} were modified"
                    )
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return f"{self.name} ({self.status})"


class PipelineRun(TenantModel, UUIDModel):
    """One execution of a transform spec with declared I/O snapshot bindings."""

    run_id = models.UUIDField(
        default=uuid.uuid4,
        unique=True,
        editable=False,
        help_text="External run identity (UUID, unique)",
    )
    spec_name = models.CharField(
        max_length=MAX_NAME_LENGTH,
        help_text="Name of the executed transform spec",
    )
    spec_hash = models.CharField(
        max_length=64,
        help_text="sha256 of the canonicalized spec declaration",
    )
    created_by = models.CharField(
        max_length=MAX_ACTOR_LENGTH,
        help_text="Actor (user or service) that triggered the run",
    )
    status = models.CharField(
        max_length=16,
        default="pending",
        choices=RUN_STATUS_CHOICES,
        help_text=(
            "pending -> running -> succeeded | failed | killed "
            "(killed -> running on resume)"
        ),
    )
    input_snapshots = models.JSONField(
        default=list,
        help_text="Declared inputs bound at run creation: [{dataset, snapshot_hash}]",
    )
    output_snapshots = models.JSONField(
        default=list,
        help_text="Declared outputs captured at run completion: [{dataset, snapshot_hash}]",
    )
    attempts = models.JSONField(
        default=list,
        help_text="Per-attempt records: [{attempt, started_at, finished_at, status, error}]",
    )
    git_sha = models.CharField(
        max_length=64,
        blank=True,
        default="",
        help_text="git SHA recorded from env GIT_SHA (empty = not recorded, never faked)",
    )
    started_at = models.DateTimeField(null=True, blank=True, help_text="When execution began")
    finished_at = models.DateTimeField(null=True, blank=True, help_text="When execution ended")
    error = models.TextField(
        null=True,
        blank=True,
        default=None,
        help_text="Failure detail for failed/killed runs",
    )
    checkpoint = models.JSONField(
        null=True,
        blank=True,
        default=None,
        help_text=(
            "Resume state at phase boundaries: "
            "{phase: inputs-loaded|transform-done, saved_outputs: [dataset]}"
        ),
    )
    backfill_of = models.ForeignKey(
        "self",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="backfill_runs",
        help_text="Parent run this backfill child was created for",
    )

    objects = VersioningManager()

    class Meta:  # type: ignore[reportIncompatibleVariableOverride]
        app_label = APP_LABEL
        db_table = "voyant_versioning_run"
        verbose_name = "Pipeline Run"
        verbose_name_plural = "Pipeline Runs"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["tenant_id", "status"], name="idx_versioning_run_status"),
        ]

    def validate(self) -> None:
        if not isinstance(self.spec_name, str) or not self.spec_name.strip():
            raise InvalidVersioningRequest("run spec_name must be a non-empty string")
        if not isinstance(self.created_by, str) or not self.created_by.strip():
            raise InvalidVersioningRequest("run created_by must be a non-empty string")
        validate_sha256_hex(self.spec_hash, what="run spec_hash")
        validate_git_sha(self.git_sha)
        if self.status not in dict(RUN_STATUS_CHOICES):
            raise InvalidVersioningRequest(
                f"run status {self.status!r} must be one of "
                f"{sorted(dict(RUN_STATUS_CHOICES))!r}"
            )
        validate_snapshot_bindings(self.input_snapshots, "run input_snapshots")
        validate_snapshot_bindings(self.output_snapshots, "run output_snapshots")
        if not isinstance(self.attempts, list):
            raise InvalidVersioningRequest("run attempts must be a list")
        if self.error is not None and not isinstance(self.error, str):
            raise InvalidVersioningRequest("run error must be a string or null")
        if self.checkpoint is not None and not isinstance(self.checkpoint, dict):
            raise InvalidVersioningRequest("run checkpoint must be a dict or null")

    def save(self, *args, **kwargs) -> None:
        self.validate()
        super().save(*args, **kwargs)

    def transition_to(self, status: str) -> None:
        """Move the run's status; illegal lifecycle moves raise :class:`RunStateError`."""
        allowed = RUN_STATUS_TRANSITIONS.get(self.status, set())
        if status not in allowed:
            raise RunStateError(
                f"run {self.run_id} cannot move {self.status!r} -> {status!r}; "
                f"allowed from here: {sorted(allowed)!r}"
            )
        self.status = status

    def __str__(self) -> str:
        return f"{self.spec_name} [{self.status}] {self.run_id}"
