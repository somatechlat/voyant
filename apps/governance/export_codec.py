"""Export file codec: body serialization, policy stamp and parsing (Phase 1.6).

The stamp (tenant, actor, policies applied, markings, timestamp, hash) is
written inside every exported file:
* JSON — the document is ``{"policy_metadata": stamp, "rows": [...]}``;
* JSONL — the first line is ``{"_voyant_policy": stamp}``;
* CSV — the first line is ``# _voyant_policy: <stamp json>``.

The hash is computed over the serialized body bytes, so it survives the round
trip through any of the three formats.
"""

from __future__ import annotations

import csv
import io
import json
from collections.abc import Mapping, Sequence
from typing import Any

from apps.governance.export_common import EXPORT_FORMATS, ExportRefused, sha256_hex

__all__ = [
    "build_content",
    "parse_content",
    "to_body",
]

_STAMP_PREFIX = "# _voyant_policy: "


def to_body(rows: Sequence[Mapping[str, Any]], columns: Sequence[str], fmt: str) -> str:
    """Serialize only the row body of an export (the stamped hash subject)."""
    if fmt == "json":
        return json.dumps({"rows": list(rows)}, sort_keys=True, separators=(",", ":"), default=str)
    if fmt == "jsonl":
        return "".join(
            json.dumps(dict(row), sort_keys=True, separators=(",", ":"), default=str) + "\n"
            for row in rows
        )
    if fmt == "csv":
        buffer = io.StringIO()
        writer = csv.DictWriter(buffer, fieldnames=list(columns), extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow({col: "" if row.get(col) is None else row.get(col) for col in columns})
        return buffer.getvalue()
    raise ExportRefused("unknown_format", f"unknown export format {fmt!r}")


def build_content(
    rows: Sequence[Mapping[str, Any]],
    columns: Sequence[str],
    stamp_base: Mapping[str, Any],
    fmt: str,
) -> tuple[str, str, dict[str, Any]]:
    """Return ``(content, content_hash, stamp)`` for one export."""
    body = to_body(rows, columns, fmt)
    digest = sha256_hex(body)
    stamp = dict(stamp_base)
    stamp["content_hash"] = digest
    if fmt == "json":
        content = json.dumps(
            {"policy_metadata": stamp, "rows": list(rows)},
            sort_keys=True,
            separators=(",", ":"),
            default=str,
        )
    elif fmt == "jsonl":
        content = (
            json.dumps(
                {"_voyant_policy": stamp}, sort_keys=True, separators=(",", ":"), default=str
            )
            + "\n"
            + body
        )
    else:
        content = (
            _STAMP_PREFIX
            + json.dumps(stamp, sort_keys=True, separators=(",", ":"), default=str)
            + "\n"
            + body
        )
    return content, digest, stamp


def parse_content(content: str, fmt: str) -> tuple[dict[str, Any], list[dict[str, Any]], list[str]]:
    """Read ``(stamp, rows, columns)`` back from an exported file."""
    if fmt not in EXPORT_FORMATS:
        raise ExportRefused("unknown_format", f"unknown export format {fmt!r}")
    if fmt == "json":
        data = json.loads(content)
        stamp = data.get("policy_metadata")
        if not isinstance(stamp, dict):
            raise ExportRefused("stamp_missing", "export has no policy metadata stamp")
        rows = [dict(row) for row in (data.get("rows") or [])]
        columns = sorted({key for row in rows for key in row})
        return stamp, rows, columns
    if fmt == "jsonl":
        lines = [line for line in content.splitlines() if line.strip()]
        if not lines:
            raise ExportRefused("stamp_missing", "export has no policy metadata stamp")
        first = json.loads(lines[0])
        stamp = first.get("_voyant_policy")
        if not isinstance(stamp, dict):
            raise ExportRefused("stamp_missing", "export has no policy metadata stamp")
        rows = [dict(json.loads(line)) for line in lines[1:]]
        columns = sorted({key for row in rows for key in row})
        return stamp, rows, columns
    lines = content.splitlines(keepends=True)
    if not lines or not lines[0].startswith(_STAMP_PREFIX):
        raise ExportRefused("stamp_missing", "export has no policy metadata stamp")
    stamp = json.loads(lines[0][len(_STAMP_PREFIX) :].strip())
    reader = csv.DictReader(io.StringIO("".join(lines[1:])))
    columns = list(reader.fieldnames or [])
    rows = [dict(row) for row in reader]
    return stamp, rows, columns
