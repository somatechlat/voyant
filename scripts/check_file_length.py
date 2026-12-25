#!/usr/bin/env python3
"""File-length gate: no authored source file may exceed 650 lines.

Enforces the project rule that every file stays at or under ``MAX_LINES`` lines so
modules stay focused and reviewable. Run from CI/pre-commit:

    python3 scripts/check_file_length.py

Exit codes:
    0  every non-exempt file is <= MAX_LINES
    1  at least one non-exempt file is too long (listed on stdout)

Two exemption classes are allowed because splitting them would *break* the thing
they represent (not improve it). Exempt files are still printed, under their own
manifest, so nothing is silently ignored:

* ``**/migrations/*.py`` — Django migrations are a linear historical record; the
  migration graph must not be cut into pieces.
* ``infra/standalone/config/**`` — third-party tool config (SearXNG, ...) whose
  format is fixed upstream.

Generated/vendored trees (node_modules, dist, __pycache__, .venv, backups, ...)
are never scanned at all.
"""

from __future__ import annotations

import sys
from pathlib import Path

MAX_LINES = 650

ROOTS = [
    "apps",
    "voyant_project",
    "tests",
    "infra",
    "scripts",
    "dashboard/src",
    "security",
    "tools",
    "cli",
    "sdk",
]

EXTENSIONS = {".py", ".yml", ".yaml", ".sh", ".ts", ".tsx", ".js", ".toml"}

# Directory names that are never scanned (generated / vendored / transient).
NEVER_SCAN = {
    "node_modules",
    "__pycache__",
    ".venv",
    "dist",
    "build",
    ".git",
    ".mypy_cache",
    "backups",
    ".pytest_cache",
    "coverage",
    ".next",
    ".vite",
}

# Path fragments that are exempt from the limit (still reported).
EXEMPT_FRAGMENTS = (
    "/migrations/",  # Django migration graph
    "infra/standalone/config/",  # vendored third-party config
)


def is_exempt(rel: str) -> bool:
    return any(frag in rel for frag in EXEMPT_FRAGMENTS)


def iter_files():
    for root in ROOTS:
        base = Path(root)
        if not base.exists():
            continue
        for p in base.rglob("*"):
            if not p.is_file() or p.suffix not in EXTENSIONS:
                continue
            if any(part in NEVER_SCAN for part in p.parts):
                continue
            yield p


def main() -> int:
    violations: list[tuple[str, int]] = []
    exempt_too_long: list[tuple[str, int]] = []

    for p in iter_files():
        rel = p.as_posix()
        try:
            n = sum(1 for _ in p.open("rb"))
        except OSError as exc:  # unreadable file is a real failure, not a skip
            print(f"ERROR  cannot read {rel}: {exc}")
            return 1
        if n <= MAX_LINES:
            continue
        if is_exempt(rel):
            exempt_too_long.append((rel, n))
        else:
            violations.append((rel, n))

    if violations:
        print(f"FAIL: {len(violations)} file(s) exceed {MAX_LINES} lines\n")
        for rel, n in sorted(violations, key=lambda x: -x[1]):
            print(f"  {n:>6}  {rel}")
        print("\nSplit these files so each stays under the limit.")

    if exempt_too_long:
        print(f"\nExempt manifest (over {MAX_LINES} but must not be split):")
        for rel, n in sorted(exempt_too_long, key=lambda x: -x[1]):
            print(f"  {n:>6}  {rel}")

    if violations:
        return 1
    print(f"OK: every non-exempt file is <= {MAX_LINES} lines")
    return 0


if __name__ == "__main__":
    sys.exit(main())
