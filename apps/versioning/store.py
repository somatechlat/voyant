"""Content-addressed snapshot store on the local filesystem.

Snapshots are **canonical content**: a column schema plus rows, hashed with
sha256 over a deterministic serialization (stable column order, rows sorted,
values normalized per column kind, ``json`` with sorted keys and fixed
separators). The same logical content always produces the same hash, no matter
which process wrote it or in which row order it arrived.

Physical format: one DuckDB database file per snapshot
``<root>/<hash[:2]>/<hash>.duckdb`` holding a single table (``snapshot``), so
the pipeline runner can ``ATTACH`` a snapshot read-only and query it as a
table. Writes stage into a temp file inside the store root and publish with an
atomic ``os.replace`` — concurrent readers only ever see complete files.

The store root is read from ``VOYANT_VERSIONING_STORE_ROOT`` (default:
``<repo>/artifacts/versioning-store``) and must already exist: a missing root
is a configuration error, not something to silently create (fail-closed).
MinIO/S3 backends are out of scope for this slice — only ``file://`` storage
URIs are produced and accepted.

Supported cell values (strict, no silent coercion): ``None``, ``bool``,
``int`` (signed 64-bit), ``float`` (finite) and ``str``. Each column must be
homogeneous in kind (ints and floats may mix — the column becomes
``double``); anything else raises :class:`InvalidSnapshotContent`.
"""

from __future__ import annotations

import hashlib
import json
import os
import uuid
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

import duckdb

from apps.versioning.errors import (
    InvalidSnapshotContent,
    SnapshotCorruptError,
    SnapshotNotFound,
    StoreError,
    StoreRootMissing,
)
from apps.versioning.validators import validate_dataset_name, validate_sha256_hex

#: Name of the table every snapshot file carries.
SNAPSHOT_TABLE = "snapshot"

#: Version tag inside the canonical serialization (hash domain separation).
CANONICAL_FORMAT_VERSION = 1

#: Env knob for the store root (lead wires config; read directly here).
STORE_ROOT_ENV = "VOYANT_VERSIONING_STORE_ROOT"

#: Default root when the env knob is unset: repo-local, must pre-exist.
DEFAULT_STORE_ROOT = Path(__file__).resolve().parents[2] / "artifacts" / "versioning-store"

_INT64_MIN = -(2**63)
_INT64_MAX = 2**63 - 1

ColumnKind = Literal["string", "bigint", "double", "boolean"]

_DUCKDB_TYPES: dict[str, str] = {
    "string": "VARCHAR",
    "bigint": "BIGINT",
    "double": "DOUBLE",
    "boolean": "BOOLEAN",
}

#: Snapshot identity + integrity facts derived from canonical content.
Row = tuple[Any, ...]


@dataclass(frozen=True)
class CanonicalContent:
    """The deterministic serialization of a snapshot's logical content."""

    content_hash: str
    columns: tuple[str, ...]
    kinds: tuple[str, ...]
    rows: tuple[Row, ...]

    @property
    def row_count(self) -> int:
        return len(self.rows)


@dataclass(frozen=True)
class SnapshotRecord:
    """A snapshot as stored: hash, shape, size and where the bytes live."""

    content_hash: str
    columns: tuple[str, ...]
    row_count: int
    byte_size: int
    storage_uri: str
    path: Path


def _column_kind(name: str, values: Sequence[Any]) -> str:
    """Derive the single storage kind of one column from its values."""
    non_null = [v for v in values if v is not None]
    if not non_null:
        return "string"
    bools = [v for v in non_null if isinstance(v, bool)]
    if len(bools) == len(non_null):
        return "boolean"
    if bools:
        raise InvalidSnapshotContent(
            f"column {name!r} mixes booleans with other value kinds"
        )
    if all(isinstance(v, int) for v in non_null):
        for v in non_null:
            if not (_INT64_MIN <= v <= _INT64_MAX):
                raise InvalidSnapshotContent(
                    f"column {name!r} holds integer {v} outside signed 64-bit range"
                )
        return "bigint"
    if all(isinstance(v, (int, float)) for v in non_null):
        return "double"
    if all(isinstance(v, str) for v in non_null):
        return "string"
    raise InvalidSnapshotContent(
        f"column {name!r} mixes incompatible value kinds "
        "(supported: None, bool, int, float, str; columns must be homogeneous)"
    )


def _normalize_cell(name: str, value: Any, kind: str, row_index: int) -> Any:
    """Validate one cell against its column kind and return the canonical value."""
    if value is None:
        return None
    if kind == "string":
        if not isinstance(value, str):
            raise InvalidSnapshotContent(
                f"row {row_index} column {name!r}: expected str, got {type(value).__name__}"
            )
        return value
    if kind == "boolean":
        if not isinstance(value, bool):
            raise InvalidSnapshotContent(
                f"row {row_index} column {name!r}: expected bool, got {type(value).__name__}"
            )
        return value
    if kind == "bigint":
        if isinstance(value, bool) or not isinstance(value, int):
            raise InvalidSnapshotContent(
                f"row {row_index} column {name!r}: expected int, got {type(value).__name__}"
            )
        return value
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise InvalidSnapshotContent(
            f"row {row_index} column {name!r}: expected number, got {type(value).__name__}"
        )
    normalized = float(value)
    if normalized != normalized or normalized in (float("inf"), float("-inf")):
        raise InvalidSnapshotContent(
            f"row {row_index} column {name!r}: non-finite floats are not storable"
        )
    return normalized


def canonicalize(columns: Sequence[str], rows: Sequence[Sequence[Any]]) -> CanonicalContent:
    """Build the deterministic serialization and content hash of a snapshot.

    Rows are sorted by their canonical JSON encoding so the hash is independent
    of input order; values are normalized per derived column kind so the hash is
    identical before and after a DuckDB round-trip.
    """
    if isinstance(columns, (str, bytes)) or not isinstance(columns, Sequence):
        raise InvalidSnapshotContent("columns must be a sequence of column names")
    normalized_columns: list[str] = []
    for col in columns:
        if not isinstance(col, str) or not col:
            raise InvalidSnapshotContent(f"column names must be non-empty strings, got {col!r}")
        normalized_columns.append(col)
    if not normalized_columns:
        raise InvalidSnapshotContent("a snapshot needs at least one column")
    if len(set(normalized_columns)) != len(normalized_columns):
        raise InvalidSnapshotContent(f"duplicate column names in {normalized_columns!r}")
    if isinstance(rows, (str, bytes)) or not isinstance(rows, Sequence):
        raise InvalidSnapshotContent("rows must be a sequence of row sequences")

    for index, row in enumerate(rows):
        if isinstance(row, (str, bytes)) or not isinstance(row, Sequence):
            raise InvalidSnapshotContent(f"row {index} must be a sequence of cells")
        if len(row) != len(normalized_columns):
            raise InvalidSnapshotContent(
                f"row {index} has {len(row)} cells but {len(normalized_columns)} columns "
                "were declared"
            )

    kinds = tuple(
        _column_kind(name, [row[i] for row in rows]) for i, name in enumerate(normalized_columns)
    )
    normalized_rows = [
        tuple(
            _normalize_cell(name, row[i], kinds[i], index)
            for i, name in enumerate(normalized_columns)
        )
        for index, row in enumerate(rows)
    ]
    row_payloads = [
        json.dumps(list(row), ensure_ascii=False, separators=(",", ":"), allow_nan=False)
        for row in normalized_rows
    ]
    ordered_rows = [
        json.loads(payload) for payload in sorted(row_payloads)
    ]
    payload = json.dumps(
        {
            "format": CANONICAL_FORMAT_VERSION,
            "columns": [
                {"name": name, "kind": kind} for name, kind in zip(normalized_columns, kinds)
            ],
            "rows": ordered_rows,
        },
        sort_keys=True,
        ensure_ascii=False,
        separators=(",", ":"),
        allow_nan=False,
    )
    content_hash = hashlib.sha256(payload.encode("utf-8")).hexdigest()
    return CanonicalContent(
        content_hash=content_hash,
        columns=tuple(normalized_columns),
        kinds=kinds,
        rows=tuple(tuple(row) for row in ordered_rows),
    )


class SnapshotStore:
    """Content-addressed snapshot storage rooted at a local directory."""

    def __init__(self, root: str | os.PathLike[str] | None = None) -> None:
        self._root = self._resolve_root(root)

    @staticmethod
    def _resolve_root(root: str | os.PathLike[str] | None) -> Path:
        if root is not None:
            candidate = Path(root)
        else:
            env_value = os.environ.get(STORE_ROOT_ENV, "").strip()
            candidate = Path(env_value) if env_value else DEFAULT_STORE_ROOT
        if not candidate.is_dir():
            raise StoreRootMissing(
                f"snapshot store root {str(candidate)!r} does not exist or is not a "
                f"directory; create it or point {STORE_ROOT_ENV} at an existing "
                "directory (the store never creates its root implicitly)"
            )
        return candidate.resolve()

    @property
    def root(self) -> Path:
        return self._root

    def path_for(self, content_hash: str) -> Path:
        digest = validate_sha256_hex(content_hash)
        return self._root / digest[:2] / f"{digest}.duckdb"

    def uri_for(self, content_hash: str) -> str:
        return f"file://{self.path_for(content_hash)}"

    def write(
        self, dataset: str, columns: Sequence[str], rows: Sequence[Sequence[Any]]
    ) -> SnapshotRecord:
        """Store a snapshot and return its record.

        Idempotent on content: writing identical content again verifies and
        returns the existing record. Publication is an atomic rename — readers
        never observe a partially written snapshot.
        """
        validate_dataset_name(dataset)
        canonical = canonicalize(columns, rows)
        final_path = self.path_for(canonical.content_hash)
        if final_path.exists():
            return self.verify(canonical.content_hash)
        final_path.parent.mkdir(parents=True, exist_ok=True)
        staging_dir = self._root / ".staging"
        staging_dir.mkdir(exist_ok=True)
        tmp_path = staging_dir / f"{uuid.uuid4().hex}.duckdb"
        coldefs = ", ".join(
            f'"{name}" {_DUCKDB_TYPES[kind]}'
            for name, kind in zip(canonical.columns, canonical.kinds)
        )
        placeholders = ", ".join("?" for _ in canonical.columns)
        try:
            con = duckdb.connect(str(tmp_path))
            try:
                con.execute(f'CREATE TABLE "{SNAPSHOT_TABLE}" ({coldefs})')
                con.executemany(
                    f'INSERT INTO "{SNAPSHOT_TABLE}" VALUES ({placeholders})',
                    list(canonical.rows),
                )
            finally:
                con.close()
            fd = os.open(tmp_path, os.O_RDONLY)
            try:
                os.fsync(fd)
            finally:
                os.close(fd)
            os.replace(tmp_path, final_path)
        except (duckdb.Error, OSError) as exc:
            raise StoreError(
                f"failed to materialize snapshot {canonical.content_hash} for dataset "
                f"{dataset!r} under {self._root}: {exc}"
            ) from exc
        finally:
            if tmp_path.exists():
                tmp_path.unlink()
        return self.verify(canonical.content_hash)

    def get(self, content_hash: str) -> Path:
        """Return the stored file path for ``content_hash`` (fail-closed)."""
        path = self.path_for(content_hash)
        if not path.is_file():
            raise SnapshotNotFound(f"no snapshot stored for content hash {content_hash}")
        return path

    def read(self, content_hash: str) -> tuple[tuple[str, ...], list[Row]]:
        """Read a snapshot's (columns, rows) from its DuckDB file."""
        path = self.get(content_hash)
        try:
            con = duckdb.connect(str(path), read_only=True)
            try:
                rows = con.execute(f'SELECT * FROM "{SNAPSHOT_TABLE}"').fetchall()
                description = con.description
            finally:
                con.close()
        except duckdb.Error as exc:
            raise SnapshotCorruptError(
                f"snapshot {content_hash} at {path} is unreadable: {exc}"
            ) from exc
        if description is None:
            raise SnapshotCorruptError(f"snapshot {content_hash} at {path} has no table")
        columns = tuple(item[0] for item in description)
        return columns, [tuple(row) for row in rows]

    def verify(self, content_hash: str) -> SnapshotRecord:
        """Recompute the canonical hash of the stored content; raise on mismatch.

        Returns the verified record. Raises :class:`SnapshotCorruptError` when
        the file is unreadable or its recomputed hash no longer matches, and
        :class:`SnapshotNotFound` when it is absent.
        """
        path = self.get(content_hash)
        columns, rows = self.read(content_hash)
        recomputed = canonicalize(columns, rows)
        if recomputed.content_hash != content_hash:
            raise SnapshotCorruptError(
                f"snapshot at {path} recomputes to {recomputed.content_hash} but claims "
                f"{content_hash} — stored content has been altered"
            )
        return SnapshotRecord(
            content_hash=content_hash,
            columns=columns,
            row_count=len(rows),
            byte_size=path.stat().st_size,
            storage_uri=f"file://{path}",
            path=path,
        )

    def attach(self, con: duckdb.DuckDBPyConnection, content_hash: str, alias: str) -> str:
        """Attach a snapshot read-only onto ``con`` and return its table relation.

        The caller gets ``<alias>."snapshot"`` — create views over it under the
        dataset names a transform declares.
        """
        if not alias or not alias.replace("_", "a").isalnum() or alias[0].isdigit():
            raise InvalidSnapshotContent(
                f"attach alias {alias!r} must be a simple SQL identifier"
            )
        path = self.get(content_hash)
        escaped = str(path).replace("'", "''")
        con.execute(f"ATTACH '{escaped}' AS \"{alias}\" (READ_ONLY)")
        return f'"{alias}"."{SNAPSHOT_TABLE}"'
