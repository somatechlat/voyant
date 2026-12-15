"""Ref catalog: branch/tag/hash pointers into dataset snapshots.

Branch semantics (Git-like, fail-closed):

* A **branch** moves forward only via new snapshots. :func:`move_ref` checks
  fast-forward: the new head must descend from the current head (its
  ``parent_snapshot`` chain). A non-fast-forward update raises
  :class:`NonFastForwardError` unless ``force=True`` is passed explicitly —
  and then the returned :class:`RefUpdate` records ``forced=True`` so the
  caller/audit trail never misses it.
* A **tag** and a **hash** ref are immutable: moving them raises
  :class:`RefTypeError`. A hash ref's name *is* the snapshot content hash.
* :func:`delete_ref` refuses to delete a ref that a **released** (or merged)
  release manifest binds — releases are reproducible, so the refs they were
  cut from cannot vanish.

Every function takes ``tenant_id`` explicitly and queries through
``for_tenant``: cross-tenant access is a plain "not found", never a leak.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from apps.versioning.errors import (
    InvalidVersioningRequest,
    NonFastForwardError,
    RefBoundToReleasedManifestError,
    RefConflictError,
    RefNotFound,
    RefTypeError,
    UnbornRefError,
)
from apps.versioning.models import (
    Dataset,
    DatasetRef,
    DatasetSnapshot,
    ReleaseManifest,
)
from apps.versioning.validators import validate_ref_name

#: How far back the fast-forward ancestry walk is willing to go before calling
#: the chain broken (snapshot parents are data, so bound the traversal).
MAX_ANCESTRY_DEPTH = 10_000


@dataclass(frozen=True)
class RefUpdate:
    """The audited outcome of a ref move: what moved, by whom, and how.

    ``forced`` is ``True`` exactly when a non-fast-forward update was applied
    under explicit ``force=True``; ``audit`` carries the full record (previous
    head, new head, actor, forced reason) so callers can persist it.
    """

    ref: DatasetRef
    previous_head_hash: str | None
    new_head_hash: str
    forced: bool
    audit: dict[str, Any] = field(default_factory=dict)


def _get_dataset(tenant_id: str, dataset_name: str) -> Dataset:
    dataset = (
        Dataset.objects.for_tenant(tenant_id).filter(name=dataset_name).first()
    )
    if dataset is None:
        raise RefNotFound(
            f"dataset {dataset_name!r} does not exist in tenant {tenant_id!r}"
        )
    return dataset


def _get_ref(tenant_id: str, dataset_name: str, name: str) -> DatasetRef:
    validate_ref_name(name)
    dataset = _get_dataset(tenant_id, dataset_name)
    ref = (
        DatasetRef.objects.for_tenant(tenant_id)
        .filter(dataset=dataset, name=name)
        .first()
    )
    if ref is None:
        raise RefNotFound(
            f"ref {name!r} does not exist on dataset {dataset_name!r} "
            f"in tenant {tenant_id!r}"
        )
    return ref


def is_ancestor(
    ancestor: DatasetSnapshot | None, descendant: DatasetSnapshot | None
) -> bool:
    """True when ``ancestor`` is on ``descendant``'s ``parent_snapshot`` chain."""
    if ancestor is None or descendant is None:
        return False
    current: DatasetSnapshot | None = descendant
    for _ in range(MAX_ANCESTRY_DEPTH):
        if current is None:
            return False
        if current.pk == ancestor.pk:
            return True
        current = current.parent_snapshot
    raise InvalidVersioningRequest(
        f"snapshot ancestry chain from {descendant.content_hash} exceeds "
        f"{MAX_ANCESTRY_DEPTH} links — refusing to walk it further"
    )


def create_ref(
    *,
    tenant_id: str,
    dataset_name: str,
    name: str,
    ref_type: str,
    created_by: str,
    head_snapshot: DatasetSnapshot | None = None,
) -> DatasetRef:
    """Create a ref on a dataset, optionally pointing at an initial snapshot.

    Branches may be created unborn (``head_snapshot=None``); tags and hash refs
    must carry their head snapshot (fail-closed).
    """
    dataset = _get_dataset(tenant_id, dataset_name)
    if head_snapshot is not None and head_snapshot.dataset_id != dataset.pk:
        raise InvalidVersioningRequest(
            f"snapshot {head_snapshot.content_hash} belongs to dataset "
            f"{head_snapshot.dataset.name!r}, not {dataset_name!r}"
        )
    existing = (
        DatasetRef.objects.for_tenant(tenant_id)
        .filter(dataset=dataset, name=name)
        .first()
    )
    if existing is not None:
        raise RefConflictError(
            f"ref {name!r} already exists on dataset {dataset_name!r} "
            f"in tenant {tenant_id!r}"
        )
    ref = DatasetRef(
        tenant_id=tenant_id,
        realm=dataset.realm,
        dataset=dataset,
        name=name,
        ref_type=ref_type,
        head_snapshot=head_snapshot,
        created_by=created_by,
    )
    ref.save()
    return ref


def create_branch(
    *,
    tenant_id: str,
    dataset_name: str,
    name: str,
    created_by: str,
    initial_snapshot: DatasetSnapshot | None = None,
) -> DatasetRef:
    """Create a branch ref (optionally seeded with an initial snapshot)."""
    return create_ref(
        tenant_id=tenant_id,
        dataset_name=dataset_name,
        name=name,
        ref_type=DatasetRef.RefType.BRANCH,
        created_by=created_by,
        head_snapshot=initial_snapshot,
    )


def create_tag(
    *,
    tenant_id: str,
    dataset_name: str,
    name: str,
    snapshot: DatasetSnapshot,
    created_by: str,
) -> DatasetRef:
    """Create an immutable tag ref pointing at ``snapshot``."""
    return create_ref(
        tenant_id=tenant_id,
        dataset_name=dataset_name,
        name=name,
        ref_type=DatasetRef.RefType.TAG,
        created_by=created_by,
        head_snapshot=snapshot,
    )


def create_hash_ref(
    *,
    tenant_id: str,
    dataset_name: str,
    snapshot: DatasetSnapshot,
    created_by: str,
) -> DatasetRef:
    """Create an immutable hash-style ref: its name is the snapshot content hash."""
    return create_ref(
        tenant_id=tenant_id,
        dataset_name=dataset_name,
        name=snapshot.content_hash,
        ref_type=DatasetRef.RefType.HASH,
        created_by=created_by,
        head_snapshot=snapshot,
    )


def resolve_ref(tenant_id: str, dataset_name: str, name: str) -> DatasetSnapshot:
    """Resolve a ref to its head snapshot (fail-closed on unborn branches)."""
    ref = _get_ref(tenant_id, dataset_name, name)
    if ref.head_snapshot is None:
        raise UnbornRefError(
            f"ref {name!r} on dataset {dataset_name!r} has no head snapshot yet"
        )
    return ref.head_snapshot


def list_refs(
    tenant_id: str, dataset_name: str, ref_type: str | None = None
) -> list[DatasetRef]:
    """List a dataset's refs in the caller's tenant (optionally by type)."""
    dataset = _get_dataset(tenant_id, dataset_name)
    qs = DatasetRef.objects.for_tenant(tenant_id).filter(dataset=dataset)
    if ref_type is not None:
        if ref_type not in DatasetRef.RefType.values:
            raise InvalidVersioningRequest(
                f"ref_type {ref_type!r} must be one of {DatasetRef.RefType.values!r}"
            )
        qs = qs.filter(ref_type=ref_type)
    return list(qs.order_by("name"))


def move_ref(
    *,
    tenant_id: str,
    dataset_name: str,
    name: str,
    new_snapshot: DatasetSnapshot,
    actor: str,
    force: bool = False,
) -> RefUpdate:
    """Move a branch to a new head snapshot, fast-forward only.

    Non-fast-forward moves raise :class:`NonFastForwardError` unless
    ``force=True``; a forced move is applied and returned with ``forced=True``
    in the audited :class:`RefUpdate`. Tags and hash refs never move.
    """
    ref = _get_ref(tenant_id, dataset_name, name)
    if ref.ref_type != DatasetRef.RefType.BRANCH:
        raise RefTypeError(
            f"ref {name!r} on dataset {dataset_name!r} is a {ref.ref_type!r} ref; "
            "only branch refs move — tags and hash refs are immutable"
        )
    if new_snapshot.dataset_id != ref.dataset_id:
        raise InvalidVersioningRequest(
            f"snapshot {new_snapshot.content_hash} belongs to a different dataset "
            f"than ref {name!r}"
        )
    previous = ref.head_snapshot
    if previous is not None and previous.pk == new_snapshot.pk:
        return RefUpdate(
            ref=ref,
            previous_head_hash=previous.content_hash,
            new_head_hash=new_snapshot.content_hash,
            forced=False,
            audit={
                "kind": "no-op",
                "dataset": dataset_name,
                "ref": name,
                "head": new_snapshot.content_hash,
                "actor": actor,
            },
        )
    fast_forward = previous is None or is_ancestor(previous, new_snapshot)
    if not fast_forward and not force:
        raise NonFastForwardError(
            f"moving ref {name!r} on dataset {dataset_name!r} from "
            f"{previous.content_hash if previous else None} to "
            f"{new_snapshot.content_hash} is not a fast-forward; pass force=True "
            "explicitly to override (the override is audited)"
        )
    ref.head_snapshot = new_snapshot
    ref.save()
    forced = not fast_forward
    return RefUpdate(
        ref=ref,
        previous_head_hash=previous.content_hash if previous else None,
        new_head_hash=new_snapshot.content_hash,
        forced=forced,
        audit={
            "kind": "forced-move" if forced else "fast-forward",
            "dataset": dataset_name,
            "ref": name,
            "previous_head": previous.content_hash if previous else None,
            "new_head": new_snapshot.content_hash,
            "actor": actor,
            "forced": forced,
        },
    )


def delete_ref(tenant_id: str, dataset_name: str, name: str, *, actor: str) -> None:
    """Delete a ref; refuse when a released manifest binds it (fail-closed)."""
    ref = _get_ref(tenant_id, dataset_name, name)
    for manifest in ReleaseManifest.objects.for_tenant(tenant_id).filter(
        status__in=[ReleaseManifest.Status.RELEASED, ReleaseManifest.Status.MERGED]
    ):
        for entry in manifest.dataset_snapshots:
            if entry.get("dataset") == dataset_name and entry.get("ref") == name:
                raise RefBoundToReleasedManifestError(
                    f"ref {name!r} on dataset {dataset_name!r} cannot be deleted: "
                    f"released manifest {manifest.name!r} binds it (releases are "
                    "reproducible — the refs they were cut from must survive)"
                )
    ref.delete()
