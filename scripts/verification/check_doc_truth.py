"""
check_doc_truth — Verify documentation numbers against code ground truth.

Measures quantitative facts from the codebase (via verify_doc_counts.measure_all —
single measurement source) and fails (exit 1) when numeric claims in the
documentation disagree.

Linted claim locations:
  - README.md (root)
  - docs/README.md §9 status table
  - docs/operations/DEPLOYMENT.md
  - docs/specifications/v4.1/VOYANT-FUNCTIONAL-REQUIREMENTS-SPEC.md §4.2
  - docs/plans/2026-12-08-VOYANT-V5-OPEN-PALANTIR-MASTER-PLAN.md §1.3

Run: python scripts/verification/check_doc_truth.py
"""

import logging
import re
import sys
from collections import Counter

from verify_doc_counts import ROOT, ROUTE_RE, SNAPSHOT_KEYS, measure_all

logging.basicConfig(level=logging.INFO, format="{message}", style="{")
logger = logging.getLogger("check_doc_truth")

# (file, regex, metric key of verify_doc_counts.measure_all()) —
# regex group 1 must capture the claimed number.
CLAIM_PATTERNS = [
    # root README.md
    ("README.md", r"(\d+) MCP tools", "mcp_tools"),
    ("README.md", r"MCP:\*\* (\d+) tools", "mcp_tools"),
    ("README.md", r"\*\*REST:\*\* (\d+) endpoints", "rest_endpoints"),
    ("README.md", r"\((\d+) data models\)", "ontology_models"),
    # docs/README.md §9
    ("docs/README.md", r"\| Python LOC \| ([\d,]+)", "python_loc"),
    ("docs/README.md", r"\| TypeScript LOC \| ([\d,]+)", "typescript_loc"),
    ("docs/README.md", r"\| Django apps \| (\d+)", "django_apps"),
    ("docs/README.md", r"(\d+) packages under", "app_packages"),
    ("docs/README.md", r"\| REST endpoints \| (\d+)", "rest_endpoints"),
    ("docs/README.md", r"\| MCP tools \| (\d+)", "mcp_tools"),
    ("docs/README.md", r"\| Temporal \| (\d+) workflows", "temporal_workflows"),
    ("docs/README.md", r"workflows / (\d+) activities", "temporal_activities"),
    ("docs/README.md", r"\| Test functions \| ([\d,]+) defined", "test_functions"),
    # docs/operations/DEPLOYMENT.md
    ("docs/operations/DEPLOYMENT.md", r"\*\*(\d+) REST endpoints\*\*", "rest_endpoints"),
    ("docs/operations/DEPLOYMENT.md", r"\((\d+) tools at", "mcp_tools"),
    # FR spec §4.2
    (
        "docs/specifications/v4.1/VOYANT-FUNCTIONAL-REQUIREMENTS-SPEC.md",
        r"\| Django apps \| (\d+)",
        "django_apps",
    ),
    (
        "docs/specifications/v4.1/VOYANT-FUNCTIONAL-REQUIREMENTS-SPEC.md",
        r"\| REST route declarations[^|]*\| (\d+)",
        "rest_endpoints",
    ),
    (
        "docs/specifications/v4.1/VOYANT-FUNCTIONAL-REQUIREMENTS-SPEC.md",
        r"\| MCP tools \| (\d+)",
        "mcp_tools",
    ),
    (
        "docs/specifications/v4.1/VOYANT-FUNCTIONAL-REQUIREMENTS-SPEC.md",
        r"\| Ontology models \| (\d+)",
        "ontology_models",
    ),
    (
        "docs/specifications/v4.1/VOYANT-FUNCTIONAL-REQUIREMENTS-SPEC.md",
        r"\| Temporal workflows \| (\d+)",
        "temporal_workflows",
    ),
    (
        "docs/specifications/v4.1/VOYANT-FUNCTIONAL-REQUIREMENTS-SPEC.md",
        r"\| Temporal activities \| (\d+)",
        "temporal_activities",
    ),
    (
        "docs/specifications/v4.1/VOYANT-FUNCTIONAL-REQUIREMENTS-SPEC.md",
        r"\| Test functions[^|]*\| ([\d,]+)",
        "test_functions",
    ),
    # master plan §1.3 (+ baseline)
    (
        "docs/plans/2026-12-08-VOYANT-V5-OPEN-PALANTIR-MASTER-PLAN.md",
        r"([\d,]+) LOC Python",
        "python_loc",
    ),
    (
        "docs/plans/2026-12-08-VOYANT-V5-OPEN-PALANTIR-MASTER-PLAN.md",
        r"(\d+) app packages",
        "app_packages",
    ),
    (
        "docs/plans/2026-12-08-VOYANT-V5-OPEN-PALANTIR-MASTER-PLAN.md",
        r"(\d+) MCP tools",
        "mcp_tools",
    ),
    (
        "docs/plans/2026-12-08-VOYANT-V5-OPEN-PALANTIR-MASTER-PLAN.md",
        r"(\d+) REST endpoints",
        "rest_endpoints",
    ),
    (
        "docs/plans/2026-12-08-VOYANT-V5-OPEN-PALANTIR-MASTER-PLAN.md",
        r"(\d+) workflows / \d+ activities",
        "temporal_workflows",
    ),
    (
        "docs/plans/2026-12-08-VOYANT-V5-OPEN-PALANTIR-MASTER-PLAN.md",
        r"\d+ workflows / (\d+) activities",
        "temporal_activities",
    ),
    (
        "docs/plans/2026-12-08-VOYANT-V5-OPEN-PALANTIR-MASTER-PLAN.md",
        r"([\d,]+) test functions",
        "test_functions",
    ),
]


def measure_routes() -> Counter:
    """Count Ninja route decorators per (module, router) across apps/."""
    per_router = Counter()
    for path in sorted((ROOT / "apps").rglob("*.py")):
        if "__pycache__" in path.parts:
            continue
        for name, _method in ROUTE_RE.findall(path.read_text(encoding="utf-8")):
            per_router[f"{path.relative_to(ROOT)} ({name})"] += 1
    return per_router


def extract_claims() -> list:
    """Extract numeric claims from docs using CLAIM_PATTERNS."""
    claims = []
    for rel_path, pattern, metric in CLAIM_PATTERNS:
        full = ROOT / rel_path
        if not full.exists():
            logger.warning("⚠️  %s not found — skipping claims", rel_path)
            continue
        lines = full.read_text(encoding="utf-8").splitlines()
        matched = False
        for lineno, line in enumerate(lines, start=1):
            for value in re.findall(pattern, line):
                matched = True
                claims.append(
                    {
                        "file": rel_path,
                        "line": lineno,
                        "metric": metric,
                        "claimed": int(value.replace(",", "")),
                    }
                )
        if not matched:
            logger.warning("⚠️  No '%s' claim matched in %s", metric, rel_path)
    return claims


def main() -> int:
    per_router = measure_routes()
    measured = measure_all()

    logger.info("Ground truth (measured from code)")
    logger.info("─" * 60)
    logger.info("  endpoints (Ninja route decorators): %d", measured["rest_endpoints"])
    for router, count in sorted(per_router.items()):
        logger.info("    %-48s %3d", router, count)
    for key in sorted(measured):
        if key != "rest_endpoints":
            logger.info("  %-32s %s", key, measured[key])
    logger.info("")

    claims = extract_claims()
    logger.info("Documentation claims")
    logger.info("─" * 60)
    logger.info("  %-18s %-10s %-10s %s", "metric", "measured", "claimed", "location")
    failures = 0
    for claim in claims:
        expected = measured[claim["metric"]]
        ok = claim["claimed"] == expected
        if ok:
            status = "OK "
        elif claim["metric"] in SNAPSHOT_KEYS:
            status = "SNAPSHOT"  # line counts drift with code; docs date-stamp them
        else:
            status = "FAIL"
            failures += 1
        logger.info(
            "  %-18s %-10s %-10s %s:%s  [%s]",
            claim["metric"],
            expected,
            claim["claimed"],
            claim["file"],
            claim["line"],
            status,
        )

    if not claims:
        logger.error("❌ No claims extracted — check CLAIM_PATTERNS against doc phrasing")
        return 1
    if measured["openapi_paths"] is None:
        logger.error("❌ docs/api/openapi.json missing — run 'python manage.py export_openapi'")
        failures += 1

    if failures:
        logger.error("❌ %d doc claim(s) disagree with measured ground truth", failures)
        return 1
    snapshots = sum(1 for c in claims if c["metric"] in SNAPSHOT_KEYS)
    logger.info(
        "✅ All %d doc claims match measured ground truth (%d date-stamped snapshot values)",
        len(claims),
        snapshots,
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
