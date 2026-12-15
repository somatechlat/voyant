"""
verify_doc_counts — CI lint for documentation numerical truth.

Measures actual counts from the codebase and compares them against an
authoritative config file (scripts/verification/doc_counts.json).  Fails
(exit 1) when any count drifts, preventing stale documentation from merging.

Measured quantities:
  - python_loc         physical lines in *.py (excl. migrations/, __pycache__/,
                       .venv/, node_modules/) — matches `wc -l` semantics
                       [SNAPSHOT: reported, not hard-pinned — see SNAPSHOT_KEYS]
  - typescript_loc     physical lines in dashboard/src/**/*.ts
                       [SNAPSHOT: reported, not hard-pinned]
  - rest_endpoints     Ninja route decorators (@*router.<verb>( across apps/)
  - mcp_tools          @mcp_app.tool registrations in apps/mcp/
  - django_apps        apps.* in INSTALLED_APPS
  - app_packages       subdirectories of apps/ (excl. __pycache__/hidden)
  - temporal_workflows  @workflow.defn decorators in apps/
  - temporal_activities @activity.defn decorators in apps/
  - test_functions     `def test_` / `async def test_` in tests/ + apps/
  - ontology_models    model classes in apps/ontology/models.py
                       (classes not inheriting a TextChoices enum)
  - openapi_paths      paths in docs/api/openapi.json

NOT measured here (each doc that quotes one states its own reproducing
command — PD-3/REPORT-honesty):
  - pytest-collected test count (`python3 -m pytest --collect-only -q`) —
    depends on the installed test environment, so it is deliberately not
    pinned in doc_counts.json.

Usage:
    python scripts/verification/verify_doc_counts.py          # normal check
    python scripts/verification/verify_doc_counts.py --update  # refresh config
    python scripts/verification/verify_doc_counts.py --dry-run # print only

Exit codes:
    0  All counts match (or --update wrote new values)
    1  One or more counts disagree
    2  Config file missing (run with --update first)
"""

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CONFIG_PATH = Path(__file__).resolve().parent / "doc_counts.json"

# Path parts excluded from every file walk (bytecode, migrations, vendored code).
SKIP_PARTS = {"__pycache__", "migrations", ".venv", "node_modules"}

# Snapshot metrics: measured and reported, but NOT hard-pinned. Line counts
# change on every code commit, so pinning them would fail CI on unrelated
# changes; docs cite them as "measured <date>" snapshots that this script
# reproduces. Structural counts (apps, routes, tools, models, workflows,
# activities, test functions, OpenAPI paths) ARE hard gates.
SNAPSHOT_KEYS = {"python_loc", "typescript_loc"}

# \w* (not \w+) so bare `@router.get(...)` is also captured. Anchored to the
# line start so mentions inside docstrings are not counted as declarations.
ROUTE_RE = re.compile(r"^\s*@(\w*router)\.(get|post|put|delete|patch)\(", re.MULTILINE)
MCP_TOOL_RE = re.compile(r"^\s*@mcp_app\.tool\b", re.MULTILINE)
APP_RE = re.compile(r'"(apps\.\w+)"')
TEST_FN_RE = re.compile(r"^\s*(async\s+)?def test_", re.MULTILINE)
WORKFLOW_DEFN_RE = re.compile(r"^\s*@workflow\.defn", re.MULTILINE)
ACTIVITY_DEFN_RE = re.compile(r"^\s*@activity\.defn", re.MULTILINE)
MODEL_CLASS_RE = re.compile(r"^class\s+\w+\(([^)]*)\)", re.MULTILINE)


# ── Measurement ─────────────────────────────────────────────────────────────


def _py_files(*roots: str):
    """Yield *.py files under the given repo-relative roots, minus SKIP_PARTS."""
    for root in roots:
        for path in sorted((ROOT / root).rglob("*.py")):
            if SKIP_PARTS & set(path.parts):
                continue
            yield path


def _count_lines(paths) -> int:
    """Physical lines, byte-exact `wc -l` semantics (raw newline count)."""
    total = 0
    for path in paths:
        total += path.read_bytes().count(b"\n")
    return total


def count_python_loc() -> int:
    """Physical lines of every *.py file in the repo (excl. SKIP_PARTS)."""
    return _count_lines(_py_files("."))


def count_typescript_loc() -> int:
    """Physical lines of dashboard/src/**/*.ts."""
    src = ROOT / "dashboard" / "src"
    if not src.exists():
        raise FileNotFoundError(f"dashboard/src not found: {src}")
    return _count_lines(
        p for p in sorted(src.rglob("*.ts")) if not SKIP_PARTS & set(p.parts)
    )


def count_endpoints() -> int:
    """Count Ninja route decorators across all apps/ Python files."""
    total = 0
    for path in _py_files("apps"):
        total += len(ROUTE_RE.findall(path.read_text(encoding="utf-8")))
    return total


def count_mcp_tools() -> int:
    """Count @mcp_app.tool registrations in apps/mcp/."""
    total = 0
    for path in sorted((ROOT / "apps" / "mcp").glob("*.py")):
        total += len(MCP_TOOL_RE.findall(path.read_text(encoding="utf-8")))
    return total


def count_django_apps() -> int:
    """Count installed Voyant apps (apps.*) in settings INSTALLED_APPS."""
    text = (ROOT / "voyant_project" / "settings.py").read_text(encoding="utf-8")
    return len(set(APP_RE.findall(text)))


def count_app_packages() -> int:
    """Count app packages (subdirectories of apps/, excl. __pycache__/hidden)."""
    apps_dir = ROOT / "apps"
    return sum(
        1
        for p in apps_dir.iterdir()
        if p.is_dir() and not p.name.startswith((".", "_"))
    )


def count_temporal_workflows() -> int:
    """Count @workflow.defn decorators in apps/."""
    total = 0
    for path in _py_files("apps"):
        total += len(WORKFLOW_DEFN_RE.findall(path.read_text(encoding="utf-8")))
    return total


def count_temporal_activities() -> int:
    """Count @activity.defn decorators in apps/."""
    total = 0
    for path in _py_files("apps"):
        total += len(ACTIVITY_DEFN_RE.findall(path.read_text(encoding="utf-8")))
    return total


def count_test_functions() -> int:
    """Count `def test_` / `async def test_` functions in tests/ + apps/."""
    total = 0
    for path in _py_files("tests", "apps"):
        total += len(TEST_FN_RE.findall(path.read_text(encoding="utf-8")))
    return total


def count_ontology_models() -> int:
    """Count model classes in apps/ontology/models*.py (excl. TextChoices enums).

    The ontology models live in models_{core,schema,catalog}.py; models.py is a
    re-exporting facade after the 650-line split. Count across the whole
    models*.py family so the metric tracks the code wherever it lives.
    """
    total = 0
    for path in sorted((ROOT / "apps" / "ontology").glob("models*.py")):
        text = path.read_text(encoding="utf-8")
        total += sum(
            1 for bases in MODEL_CLASS_RE.findall(text) if "TextChoices" not in bases
        )
    return total


def count_openapi_paths() -> int | None:
    """Count paths in docs/api/openapi.json (None if file missing)."""
    path = ROOT / "docs" / "api" / "openapi.json"
    if not path.exists():
        return None
    with path.open(encoding="utf-8") as fh:
        return len(json.load(fh).get("paths", {}))


# ── Config I/O ──────────────────────────────────────────────────────────────


def load_config() -> dict | None:
    """Load doc_counts.json or return None."""
    if not CONFIG_PATH.exists():
        return None
    with CONFIG_PATH.open(encoding="utf-8") as fh:
        return json.load(fh)


def write_config(measured: dict) -> None:
    """Write measured counts to doc_counts.json."""
    CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
    with CONFIG_PATH.open("w", encoding="utf-8") as fh:
        json.dump(measured, fh, indent=2, sort_keys=True)
        fh.write("\n")


# ── Main ────────────────────────────────────────────────────────────────────


def measure_all() -> dict:
    """Measure every tracked quantity from the codebase."""
    return {
        "app_packages": count_app_packages(),
        "django_apps": count_django_apps(),
        "mcp_tools": count_mcp_tools(),
        "ontology_models": count_ontology_models(),
        "openapi_paths": count_openapi_paths(),
        "python_loc": count_python_loc(),
        "rest_endpoints": count_endpoints(),
        "temporal_activities": count_temporal_activities(),
        "temporal_workflows": count_temporal_workflows(),
        "test_functions": count_test_functions(),
        "typescript_loc": count_typescript_loc(),
    }


def main() -> int:
    dry_run = "--dry-run" in sys.argv
    update = "--update" in sys.argv

    measured = measure_all()

    print("Ground truth (measured from code)")
    print("─" * 50)
    for key, value in measured.items():
        print(f"  {key:20s} {value}")

    if update:
        write_config(measured)
        print(f"\n✅ Wrote {CONFIG_PATH}")
        return 0

    if dry_run:
        print("\n(dry-run — no comparison)")
        return 0

    config = load_config()
    if config is None:
        print(f"\n❌ Config file not found: {CONFIG_PATH}")
        print("   Run with --update to create it from current code.")
        return 2

    print("\nComparison (measured vs expected)")
    print("─" * 50)
    failures = 0
    for key, expected in sorted(config.items()):
        actual = measured.get(key)
        if actual is None:
            print(f"  {key:20s} {'N/A':>8s} vs {expected:>8d}  [SKIP — file missing]")
            continue
        ok = actual == expected
        if key in SNAPSHOT_KEYS:
            status = "OK " if ok else "SNAPSHOT"
        else:
            status = "OK " if ok else "FAIL"
            if not ok:
                failures += 1
        print(f"  {key:20s} {actual:>8d} vs {expected:>8d}  [{status}]")

    if failures:
        print(f"\n❌ {failures} count(s) disagree — run with --update to accept new values")
        return 1

    print(f"\n✅ All pinned counts match ground truth ({len(SNAPSHOT_KEYS)} snapshot metrics reported)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
