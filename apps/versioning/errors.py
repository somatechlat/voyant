"""Typed failures for the dataset versioning control plane.

Every failure mode in ``apps.versioning`` is an exception in this hierarchy —
never a silent default, never a swallowed error (project law: fail-closed).
API layers map these onto HTTP statuses; callers in Python catch the specific
type they can handle and let everything else propagate.
"""

from __future__ import annotations


class VersioningError(Exception):
    """Base class for every versioning failure."""


# ── Request / validation ─────────────────────────────────────────────────────


class InvalidVersioningRequest(VersioningError):
    """A caller-provided value is malformed, incomplete or inconsistent."""


class DatasetConflictError(VersioningError):
    """A dataset with this name already exists in the tenant."""


class SnapshotConflictError(VersioningError):
    """A snapshot with this content hash already exists for the dataset."""


# ── Snapshot store ───────────────────────────────────────────────────────────


class StoreError(VersioningError):
    """Base class for snapshot store failures."""


class StoreRootMissing(StoreError):
    """The configured snapshot store root does not exist (fail-closed)."""


class InvalidSnapshotContent(StoreError):
    """Snapshot content cannot be canonically hashed (bad types/shapes)."""


class SnapshotNotFound(StoreError):
    """No snapshot file exists for the requested content hash."""


class SnapshotCorruptError(StoreError):
    """A stored snapshot no longer matches its content hash or is unreadable."""


# ── Refs ─────────────────────────────────────────────────────────────────────


class RefError(VersioningError):
    """Base class for ref catalog failures."""


class RefNotFound(RefError):
    """The requested ref does not exist in the tenant/dataset scope."""


class RefConflictError(RefError):
    """A ref with this name already exists."""


class UnbornRefError(RefError):
    """The ref exists but has no head snapshot yet."""


class RefTypeError(RefError):
    """Operation invalid for this ref type (e.g. moving a tag or hash ref)."""


class NonFastForwardError(RefError):
    """Branch update is not a fast-forward and ``force`` was not given."""


class RefBoundToReleasedManifestError(RefError):
    """Ref deletion refused: a released manifest binds this ref."""


# ── Release manifests ────────────────────────────────────────────────────────


class ManifestError(VersioningError):
    """Base class for release manifest failures."""


class ManifestNotFound(ManifestError):
    """The requested release manifest does not exist in the caller's tenant."""


class ManifestConflictError(ManifestError):
    """A release manifest with this name already exists."""


class ManifestImmutableError(ManifestError):
    """A released manifest cannot be modified (reproducibility guarantee)."""


class ManifestStateError(ManifestError):
    """Illegal manifest status transition."""


# ── Transform specs ──────────────────────────────────────────────────────────


class SpecError(VersioningError):
    """Base class for transform spec failures."""


class SpecValidationError(SpecError):
    """A transform spec declaration is malformed."""


class SpecNotFound(SpecError):
    """No transform spec is registered under the requested name."""


class SpecConflictError(SpecError):
    """A different spec is already registered under this name."""


class TransformResolutionError(SpecError):
    """The ``module:function`` transform path cannot be resolved to a callable."""


class UndeclaredIOError(SpecError):
    """A transform produced (or missed) outputs outside its declared I/O."""


# ── Runs ─────────────────────────────────────────────────────────────────────


class RunError(VersioningError):
    """Base class for pipeline run failures."""


class RunNotFound(RunError):
    """The requested pipeline run does not exist in the caller's tenant."""


class RunStateError(RunError):
    """Illegal pipeline run status transition or lifecycle operation."""


class RunFailedError(RunError):
    """A run exhausted its attempts and failed; the run row records the errors."""

    def __init__(self, message: str, *, run_id: str) -> None:
        super().__init__(message)
        self.run_id = run_id


class RunInterrupted(VersioningError):
    """The run was interrupted (kill semantics): resumable from its checkpoint.

    Raised by test kill hooks and by real interruption handling. It is never
    swallowed by the runner: the run is persisted as ``killed`` and this
    exception propagates to the caller.
    """
