"""REST API (Django Ninja) for the dataset versioning control plane.

Tenant-scoped surface over :mod:`apps.versioning`: datasets, refs (branch/tag/
hash with fast-forward semantics), snapshots (list/get/verify), release
manifests (draft -> released -> merged, immutable once released) and pipeline
runs (trigger / get / resume / backfill). Every endpoint scopes queries with
``for_tenant`` from the caller's ``X-Tenant-ID`` header (required, fail-closed)
and returns 404 for anything outside that tenant — never another tenant's data.

Validation is real (Ninja schemas + domain validators) and every domain failure
maps to an explicit 4xx/5xx with a message that says what went wrong — there
are no silent fallbacks in this surface.
"""

from __future__ import annotations

import functools
import uuid
from typing import Any

from django.db import IntegrityError
from ninja import Query, Router
from ninja.errors import HttpError

from apps.core.security.auth import require_permission
from apps.versioning import refs as refs_api
from apps.versioning import runner as runner_api
from apps.versioning.errors import (
    DatasetConflictError,
    InvalidSnapshotContent,
    ManifestConflictError,
    ManifestImmutableError,
    ManifestNotFound,
    ManifestStateError,
    NonFastForwardError,
    RefBoundToReleasedManifestError,
    RefConflictError,
    RefNotFound,
    RefTypeError,
    RunFailedError,
    RunNotFound,
    SnapshotConflictError,
    SnapshotCorruptError,
    SnapshotNotFound,
    SpecConflictError,
    SpecNotFound,
    StoreError,
    StoreRootMissing,
    UnbornRefError,
    VersioningError,
)
from apps.versioning.models import (
    Dataset,
    DatasetRef,
    DatasetSnapshot,
    PipelineRun,
    ReleaseManifest,
)
from apps.versioning.schemas import (
    BackfillIn,
    DatasetIn,
    DatasetOut,
    DatasetUpdateIn,
    ManifestIn,
    ManifestOut,
    RefIn,
    RefMoveIn,
    RefMoveOut,
    RefOut,
    RunOut,
    RunTriggerIn,
    SnapshotOut,
    SnapshotVerifyOut,
)
from apps.versioning.specs import SpecRegistry
from apps.versioning.store import SnapshotStore

versioning_router = Router(tags=["versioning"], auth=require_permission("read:*"))

_WRITE_AUTH = require_permission("write:versioning")

_NOT_FOUND = (
    ManifestNotFound,
    RefNotFound,
    RunNotFound,
    SnapshotNotFound,
    SpecNotFound,
)
_CONFLICT = (
    DatasetConflictError,
    ManifestConflictError,
    ManifestImmutableError,
    ManifestStateError,
    NonFastForwardError,
    RefBoundToReleasedManifestError,
    RefConflictError,
    SnapshotConflictError,
    SpecConflictError,
)
_UNPROCESSABLE = (RunFailedError, UnbornRefError, RefTypeError)


def _tenant_id(request) -> str:
    """The caller's tenant from the ``X-Tenant-ID`` header (required, fail-closed)."""
    tenant_id = (request.headers.get("X-Tenant-ID") or "").strip()
    if not tenant_id:
        raise HttpError(400, "X-Tenant-ID header is required")
    return tenant_id


def _to_http_error(exc: Exception) -> HttpError:
    if isinstance(exc, (StoreRootMissing, SnapshotCorruptError)):
        return HttpError(500, f"snapshot store failure: {exc}")
    if isinstance(exc, InvalidSnapshotContent):
        return HttpError(400, str(exc))
    if isinstance(exc, _NOT_FOUND):
        return HttpError(404, str(exc))
    if isinstance(exc, StoreError):
        return HttpError(500, str(exc))
    if isinstance(exc, _CONFLICT) or isinstance(exc, IntegrityError):
        return HttpError(409, str(exc))
    if isinstance(exc, _UNPROCESSABLE):
        return HttpError(422, str(exc))
    return HttpError(400, str(exc))


def _map_errors(func):
    """Translate domain failures raised inside a route to HTTP errors."""

    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except VersioningError as exc:
            raise _to_http_error(exc) from exc
        except IntegrityError as exc:
            raise _to_http_error(exc) from exc

    return wrapper


def _dataset_or_404(tenant_id: str, name: str) -> Dataset:
    dataset = Dataset.objects.for_tenant(tenant_id).filter(name=name).first()
    if dataset is None:
        raise HttpError(404, f"dataset {name!r} does not exist in this tenant")
    return dataset


def _snapshot_or_404(tenant_id: str, content_hash: str) -> DatasetSnapshot:
    snapshot = (
        DatasetSnapshot.objects.for_tenant(tenant_id)
        .filter(content_hash=content_hash)
        .select_related("dataset", "parent_snapshot")
        .first()
    )
    if snapshot is None:
        raise HttpError(404, f"snapshot {content_hash!r} does not exist in this tenant")
    return snapshot


def _run_or_404(tenant_id: str, run_id: str) -> PipelineRun:
    try:
        parsed = uuid.UUID(run_id)
    except (TypeError, ValueError) as exc:
        raise HttpError(400, f"run_id {run_id!r} is not a valid UUID") from exc
    run = (
        PipelineRun.objects.for_tenant(tenant_id)
        .filter(run_id=parsed)
        .select_related("backfill_of")
        .first()
    )
    if run is None:
        raise HttpError(404, f"run {run_id!r} does not exist in this tenant")
    return run


def _dataset_out(dataset: Dataset) -> dict[str, Any]:
    return {
        "id": str(dataset.pk),
        "name": dataset.name,
        "description": dataset.description,
        "created_at": dataset.created_at,
        "updated_at": dataset.updated_at,
    }


def _snapshot_out(snapshot: DatasetSnapshot) -> dict[str, Any]:
    return {
        "dataset": snapshot.dataset.name,
        "content_hash": snapshot.content_hash,
        "ref_name": snapshot.ref_name,
        "parent_hash": (
            snapshot.parent_snapshot.content_hash if snapshot.parent_snapshot else None
        ),
        "row_count": snapshot.row_count,
        "byte_size": snapshot.byte_size,
        "storage_uri": snapshot.storage_uri,
        "created_by": snapshot.created_by,
        "created_at": snapshot.created_at,
    }


def _ref_out(ref: DatasetRef) -> dict[str, Any]:
    return {
        "dataset": ref.dataset.name,
        "name": ref.name,
        "ref_type": ref.ref_type,
        "head_snapshot_hash": (
            ref.head_snapshot.content_hash if ref.head_snapshot else None
        ),
        "created_by": ref.created_by,
        "created_at": ref.created_at,
    }


def _manifest_out(manifest: ReleaseManifest) -> dict[str, Any]:
    return {
        "id": str(manifest.pk),
        "name": manifest.name,
        "status": manifest.status,
        "dataset_snapshots": manifest.dataset_snapshots,
        "git_sha": manifest.git_sha,
        "ontology_version": manifest.ontology_version,
        "notes": manifest.notes,
        "created_by": manifest.created_by,
        "created_at": manifest.created_at,
        "updated_at": manifest.updated_at,
    }


def _run_out(run: PipelineRun) -> dict[str, Any]:
    return {
        "id": str(run.pk),
        "run_id": str(run.run_id),
        "spec_name": run.spec_name,
        "spec_hash": run.spec_hash,
        "status": run.status,
        "input_snapshots": run.input_snapshots,
        "output_snapshots": run.output_snapshots,
        "attempts": run.attempts,
        "git_sha": run.git_sha,
        "started_at": run.started_at,
        "finished_at": run.finished_at,
        "error": run.error,
        "checkpoint": run.checkpoint,
        "backfill_of": str(run.backfill_of.run_id) if run.backfill_of else None,
        "created_by": run.created_by,
        "created_at": run.created_at,
    }


# ── Datasets ─────────────────────────────────────────────────────────────────


@versioning_router.post("/datasets", response=DatasetOut, auth=_WRITE_AUTH)
@_map_errors
def create_dataset(request, payload: DatasetIn):
    """Register a dataset in the caller's tenant."""
    tenant_id = _tenant_id(request)
    dataset = Dataset(
        tenant_id=tenant_id,
        name=payload.name,
        description=payload.description,
    )
    dataset.save()
    return _dataset_out(dataset)


@versioning_router.get("/datasets", response=list[DatasetOut])
@_map_errors
def list_datasets(request):
    """List the caller's tenant's datasets."""
    return [
        _dataset_out(d) for d in Dataset.objects.for_tenant(_tenant_id(request)).order_by("name")
    ]


@versioning_router.get("/datasets/{name}", response=DatasetOut)
@_map_errors
def get_dataset(request, name: str):
    """Dataset detail; 404 outside the caller's tenant."""
    return _dataset_out(_dataset_or_404(_tenant_id(request), name))


@versioning_router.patch("/datasets/{name}", response=DatasetOut, auth=_WRITE_AUTH)
@_map_errors
def update_dataset(request, name: str, payload: DatasetUpdateIn):
    """Update a dataset's description (identity fields are immutable)."""
    tenant_id = _tenant_id(request)
    dataset = _dataset_or_404(tenant_id, name)
    dataset.description = payload.description
    dataset.save()
    return _dataset_out(dataset)


@versioning_router.delete("/datasets/{name}", auth=_WRITE_AUTH)
@_map_errors
def delete_dataset(request, name: str):
    """Delete an empty dataset; refuse when snapshots or refs exist (fail-closed)."""
    tenant_id = _tenant_id(request)
    dataset = _dataset_or_404(tenant_id, name)
    if dataset.snapshots.exists() or dataset.refs.exists():
        raise HttpError(
            409,
            f"dataset {name!r} still has snapshots or refs; versioned history is "
            "never deleted through this endpoint",
        )
    dataset.delete()
    return {"deleted": name}


# ── Refs ─────────────────────────────────────────────────────────────────────


@versioning_router.post("/refs", response=RefOut, auth=_WRITE_AUTH)
@_map_errors
def create_ref(request, payload: RefIn):
    """Create a branch/tag/hash ref, optionally seeding an initial snapshot.

    ``initial_content`` writes a new snapshot first (its content hash decides a
    hash-ref's name); ``head_snapshot_hash`` points at an existing snapshot of
    the dataset. Exactly one of the two, or neither for an unborn branch.
    """
    tenant_id = _tenant_id(request)
    if payload.initial_content is not None and payload.head_snapshot_hash is not None:
        raise HttpError(
            400, "give either initial_content or head_snapshot_hash, not both"
        )
    head: DatasetSnapshot | None = None
    if payload.head_snapshot_hash is not None:
        head = _snapshot_or_404(tenant_id, payload.head_snapshot_hash)
        if head.dataset.name != payload.dataset:
            raise HttpError(404, f"snapshot {payload.head_snapshot_hash!r} is not in dataset {payload.dataset!r}")
    if payload.initial_content is not None:
        dataset = _dataset_or_404(tenant_id, payload.dataset)
        store = SnapshotStore()
        record = store.write(
            payload.dataset, payload.initial_content.columns, payload.initial_content.rows
        )
        head, _ = DatasetSnapshot.record(
            tenant_id=tenant_id,
            dataset=dataset,
            content_hash=record.content_hash,
            ref_name=payload.name,
            created_by=payload.created_by,
            row_count=record.row_count,
            byte_size=record.byte_size,
            storage_uri=record.storage_uri,
        )
    if payload.ref_type == "hash":
        if head is None:
            raise HttpError(
                400, "a hash-style ref needs initial_content or head_snapshot_hash"
            )
        if payload.name != head.content_hash:
            raise HttpError(
                400,
                f"hash-style ref name {payload.name!r} must equal the snapshot "
                f"content hash {head.content_hash!r}",
            )
    if payload.ref_type in ("tag", "hash") and head is None:
        raise HttpError(400, f"a {payload.ref_type} ref needs a head snapshot")
    ref = refs_api.create_ref(
        tenant_id=tenant_id,
        dataset_name=payload.dataset,
        name=payload.name,
        ref_type=payload.ref_type,
        created_by=payload.created_by,
        head_snapshot=head,
    )
    return _ref_out(ref)


@versioning_router.get("/refs", response=list[RefOut])
@_map_errors
def list_refs(request, dataset: str = Query(..., description="Dataset name")):
    """List a dataset's refs in the caller's tenant."""
    tenant_id = _tenant_id(request)
    _dataset_or_404(tenant_id, dataset)
    return [_ref_out(r) for r in refs_api.list_refs(tenant_id, dataset)]


@versioning_router.get("/refs/{name}", response=SnapshotOut)
@_map_errors
def resolve_ref(request, name: str, dataset: str = Query(..., description="Dataset name")):
    """Resolve a ref to its head snapshot (404 cross-tenant / unborn)."""
    tenant_id = _tenant_id(request)
    snapshot = refs_api.resolve_ref(tenant_id, dataset, name)
    return _snapshot_out(snapshot)


@versioning_router.post("/refs/{name}/move", response=RefMoveOut, auth=_WRITE_AUTH)
@_map_errors
def move_ref(
    request, name: str, payload: RefMoveIn, dataset: str = Query(..., description="Dataset name")
):
    """Move a branch to a snapshot; non-fast-forward requires explicit force."""
    tenant_id = _tenant_id(request)
    snapshot = _snapshot_or_404(tenant_id, payload.snapshot_hash)
    if snapshot.dataset.name != dataset:
        raise HttpError(404, f"snapshot {payload.snapshot_hash!r} is not in dataset {dataset!r}")
    update = refs_api.move_ref(
        tenant_id=tenant_id,
        dataset_name=dataset,
        name=name,
        new_snapshot=snapshot,
        actor=payload.actor,
        force=payload.force,
    )
    return {
        "dataset": dataset,
        "ref": name,
        "previous_head_hash": update.previous_head_hash,
        "new_head_hash": update.new_head_hash,
        "forced": update.forced,
        "audit": update.audit,
    }


@versioning_router.delete("/refs/{name}", auth=_WRITE_AUTH)
@_map_errors
def delete_ref(request, name: str, dataset: str = Query(..., description="Dataset name")):
    """Delete a ref; refuse when a released manifest binds it."""
    tenant_id = _tenant_id(request)
    _dataset_or_404(tenant_id, dataset)
    refs_api.delete_ref(tenant_id, dataset, name, actor="api")
    return {"deleted": name}


# ── Snapshots ────────────────────────────────────────────────────────────────


@versioning_router.get("/snapshots", response=list[SnapshotOut])
@_map_errors
def list_snapshots(request, dataset: str = Query(..., description="Dataset name")):
    """List a dataset's snapshots in the caller's tenant."""
    tenant_id = _tenant_id(request)
    _dataset_or_404(tenant_id, dataset)
    snapshots = (
        DatasetSnapshot.objects.for_tenant(tenant_id)
        .filter(dataset__name=dataset)
        .select_related("dataset", "parent_snapshot")
        .order_by("-created_at")
    )
    return [_snapshot_out(s) for s in snapshots]


@versioning_router.get("/snapshots/{content_hash}", response=SnapshotOut)
@_map_errors
def get_snapshot(request, content_hash: str):
    """Snapshot detail; 404 outside the caller's tenant."""
    return _snapshot_out(_snapshot_or_404(_tenant_id(request), content_hash))


@versioning_router.post("/snapshots/{content_hash}/verify", response=SnapshotVerifyOut)
@_map_errors
def verify_snapshot(request, content_hash: str):
    """Recompute the snapshot's canonical hash from its stored bytes (fail-closed)."""
    tenant_id = _tenant_id(request)
    _snapshot_or_404(tenant_id, content_hash)
    record = SnapshotStore().verify(content_hash)
    return {
        "content_hash": record.content_hash,
        "verified": True,
        "row_count": record.row_count,
        "byte_size": record.byte_size,
        "storage_uri": record.storage_uri,
    }


# ── Release manifests ────────────────────────────────────────────────────────


def _manifest_bindings(tenant_id: str, payload: ManifestIn) -> list[dict[str, Any]]:
    bindings: list[dict[str, Any]] = []
    for entry in payload.entries:
        if (entry.ref is None) == (entry.snapshot_hash is None):
            raise HttpError(
                400,
                f"manifest entry for {entry.dataset!r} needs exactly one of "
                "ref or snapshot_hash",
            )
        if entry.ref is not None:
            snapshot = refs_api.resolve_ref(tenant_id, entry.dataset, entry.ref)
            bindings.append(
                {
                    "dataset": entry.dataset,
                    "snapshot_hash": snapshot.content_hash,
                    "ref": entry.ref,
                }
            )
        else:
            snapshot = _snapshot_or_404(tenant_id, entry.snapshot_hash)
            if snapshot.dataset.name != entry.dataset:
                raise HttpError(
                    404,
                    f"snapshot {entry.snapshot_hash!r} is not in dataset {entry.dataset!r}",
                )
            bindings.append(
                {"dataset": entry.dataset, "snapshot_hash": entry.snapshot_hash, "ref": None}
            )
    return bindings


@versioning_router.post("/manifests", response=ManifestOut, auth=_WRITE_AUTH)
@_map_errors
def create_manifest(request, payload: ManifestIn):
    """Create a draft release manifest binding snapshots (+ git SHA + ontology)."""
    tenant_id = _tenant_id(request)
    manifest = ReleaseManifest(
        tenant_id=tenant_id,
        name=payload.name,
        dataset_snapshots=_manifest_bindings(tenant_id, payload),
        git_sha=payload.git_sha,
        ontology_version=payload.ontology_version,
        created_by=payload.created_by,
        notes=payload.notes,
        status=ReleaseManifest.Status.DRAFT,
    )
    manifest.save()
    return _manifest_out(manifest)


@versioning_router.get("/manifests", response=list[ManifestOut])
@_map_errors
def list_manifests(request):
    """List the caller's tenant's release manifests."""
    manifests = (
        ReleaseManifest.objects.for_tenant(_tenant_id(request))
        .order_by("-created_at")
    )
    return [_manifest_out(m) for m in manifests]


@versioning_router.get("/manifests/{name}", response=ManifestOut)
@_map_errors
def get_manifest(request, name: str):
    """Manifest detail; 404 outside the caller's tenant."""
    manifest = (
        ReleaseManifest.objects.for_tenant(_tenant_id(request)).filter(name=name).first()
    )
    if manifest is None:
        raise HttpError(404, f"release manifest {name!r} does not exist in this tenant")
    return _manifest_out(manifest)


@versioning_router.post("/manifests/{name}/release", response=ManifestOut, auth=_WRITE_AUTH)
@_map_errors
def release_manifest(request, name: str):
    """Release a draft manifest — it becomes immutable."""
    manifest = (
        ReleaseManifest.objects.for_tenant(_tenant_id(request)).filter(name=name).first()
    )
    if manifest is None:
        raise HttpError(404, f"release manifest {name!r} does not exist in this tenant")
    manifest.release()
    return _manifest_out(manifest)


@versioning_router.post("/manifests/{name}/merge", response=ManifestOut, auth=_WRITE_AUTH)
@_map_errors
def merge_manifest(request, name: str):
    """Mark a released manifest merged (released -> merged)."""
    manifest = (
        ReleaseManifest.objects.for_tenant(_tenant_id(request)).filter(name=name).first()
    )
    if manifest is None:
        raise HttpError(404, f"release manifest {name!r} does not exist in this tenant")
    manifest.merge()
    return _manifest_out(manifest)


# ── Pipeline runs ────────────────────────────────────────────────────────────


@versioning_router.post("/runs", response=RunOut, auth=_WRITE_AUTH)
@_map_errors
def trigger_run(request, payload: RunTriggerIn):
    """Trigger a run of a registered spec with an input ref map (executes now)."""
    tenant_id = _tenant_id(request)
    registry = SpecRegistry.from_env()
    spec = registry.get(payload.spec_name)
    store = SnapshotStore()
    run = runner_api.create_run(
        tenant_id=tenant_id,
        spec=spec,
        created_by=payload.created_by,
        store=store,
        input_refs=payload.input_refs,
        output_refs=payload.output_refs,
    )
    run = runner_api.execute_run(run, store=store, registry=registry)
    return _run_out(run)


@versioning_router.get("/runs", response=list[RunOut])
@_map_errors
def list_runs(request):
    """List the caller's tenant's pipeline runs (newest first)."""
    runs = PipelineRun.objects.for_tenant(_tenant_id(request)).select_related("backfill_of")
    return [_run_out(r) for r in runs]


@versioning_router.get("/runs/{run_id}", response=RunOut)
@_map_errors
def get_run(request, run_id: str):
    """Run detail; 404 outside the caller's tenant."""
    return _run_out(_run_or_404(_tenant_id(request), run_id))


@versioning_router.post("/runs/{run_id}/resume", response=RunOut, auth=_WRITE_AUTH)
@_map_errors
def resume_run(request, run_id: str):
    """Resume a killed run from its checkpoint (identical output hashes)."""
    tenant_id = _tenant_id(request)
    run = _run_or_404(tenant_id, run_id)
    run = runner_api.resume_run(
        tenant_id=tenant_id,
        run_id=run.run_id,
        store=SnapshotStore(),
        registry=SpecRegistry.from_env(),
    )
    return _run_out(run)


@versioning_router.post("/runs/{run_id}/backfill", response=list[RunOut], auth=_WRITE_AUTH)
@_map_errors
def backfill_run(request, run_id: str, payload: BackfillIn):
    """Create pending backfill children of a run (ref list or date range)."""
    tenant_id = _tenant_id(request)
    parent = _run_or_404(tenant_id, run_id)
    spec = SpecRegistry.from_env().get(parent.spec_name)
    date_range: tuple[str, str] | None = None
    if payload.date_range is not None:
        if len(payload.date_range) != 2:
            raise HttpError(400, "date_range must be exactly two ISO dates (YYYY-MM-DD)")
        date_range = (payload.date_range[0], payload.date_range[1])
    children = runner_api.create_backfill_runs(
        tenant_id=tenant_id,
        spec=spec,
        backfill_of=parent,
        created_by=payload.created_by,
        store=SnapshotStore(),
        ref_maps=payload.ref_maps,
        date_range=date_range,
        ref_template=payload.ref_template,
    )
    return [_run_out(c) for c in children]
