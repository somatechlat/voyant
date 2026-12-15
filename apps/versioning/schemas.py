"""Django Ninja request/response schemas for the versioning REST API.

Strict input validation with clear 4xx errors: every field a handler relies on
is typed here, and unknown fields are rejected by the schema layer before any
domain code runs.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from ninja import Schema


class DatasetIn(Schema):
    """Create a dataset."""

    name: str
    description: str = ""


class DatasetUpdateIn(Schema):
    """Update a dataset's description (name is identity, never rewritten)."""

    description: str


class DatasetOut(Schema):
    """A registered dataset."""

    id: str
    name: str
    description: str
    created_at: datetime
    updated_at: datetime


class ContentIn(Schema):
    """Canonical tabular content: explicit columns and row tuples."""

    columns: list[str]
    rows: list[list[Any]]


class SnapshotOut(Schema):
    """A stored, content-hashed dataset snapshot."""

    dataset: str
    content_hash: str
    ref_name: str
    parent_hash: str | None
    row_count: int
    byte_size: int
    storage_uri: str
    created_by: str
    created_at: datetime


class SnapshotVerifyOut(Schema):
    """Result of recomputing a snapshot's canonical hash from stored bytes."""

    content_hash: str
    verified: bool
    row_count: int
    byte_size: int
    storage_uri: str


class RefIn(Schema):
    """Create a branch/tag/hash ref, optionally seeding an initial snapshot."""

    dataset: str
    name: str
    ref_type: Literal["branch", "tag", "hash"]
    created_by: str
    initial_content: ContentIn | None = None
    head_snapshot_hash: str | None = None


class RefOut(Schema):
    """A ref catalog entry."""

    dataset: str
    name: str
    ref_type: str
    head_snapshot_hash: str | None
    created_by: str
    created_at: datetime


class RefMoveIn(Schema):
    """Move a branch to a new head snapshot (fast-forward unless forced)."""

    snapshot_hash: str
    actor: str
    force: bool = False


class RefMoveOut(Schema):
    """The audited outcome of a ref move."""

    dataset: str
    ref: str
    previous_head_hash: str | None
    new_head_hash: str
    forced: bool
    audit: dict[str, Any]


class ManifestEntryIn(Schema):
    """One snapshot binding: a ref to resolve, or an explicit snapshot hash."""

    dataset: str
    ref: str | None = None
    snapshot_hash: str | None = None


class ManifestIn(Schema):
    """Create a draft release manifest."""

    name: str
    created_by: str
    entries: list[ManifestEntryIn]
    git_sha: str = ""
    ontology_version: str = ""
    notes: str = ""


class ManifestOut(Schema):
    """A release manifest."""

    id: str
    name: str
    status: str
    dataset_snapshots: list[dict[str, Any]]
    git_sha: str
    ontology_version: str
    notes: str
    created_by: str
    created_at: datetime
    updated_at: datetime


class RunTriggerIn(Schema):
    """Trigger a pipeline run: spec name + input ref map (+ output branch map)."""

    spec_name: str
    created_by: str
    input_refs: dict[str, str] = {}
    output_refs: dict[str, str] | None = None


class RunOut(Schema):
    """A pipeline run record (declared I/O snapshot bindings + status)."""

    id: str
    run_id: str
    spec_name: str
    spec_hash: str
    status: str
    input_snapshots: list[dict[str, Any]]
    output_snapshots: list[dict[str, Any]]
    attempts: list[dict[str, Any]]
    git_sha: str
    started_at: datetime | None
    finished_at: datetime | None
    error: str | None
    checkpoint: dict[str, Any] | None
    backfill_of: str | None
    created_by: str
    created_at: datetime


class BackfillIn(Schema):
    """Create backfill child runs for an explicit ref map list or a date range."""

    created_by: str
    ref_maps: list[dict[str, str]] | None = None
    date_range: list[str] | None = None
    ref_template: str = "{date}"


class ErrorOut(Schema):
    """Error payload (fail-closed: every failure states what went wrong)."""

    detail: str
