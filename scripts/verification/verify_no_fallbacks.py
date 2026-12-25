"""Verification Script for the No-Fallback Law (VOY-ARCH-LAW-00 · PLAN-GOV-09)

Law: no fakes, no bypasses, no fallbacks — only real code. When something does
not work it FAILS loudly, receipted, fail-closed. Exactly ONE production path
per concern; a second path that lets work continue when the real path failed is
a defect, not resilience.

Classes FORBIDDEN by the law (this gate scans for them):

1. ``tenant-fallback`` — a missing tenant/realm is silently replaced by a
   shared value (``or "default"`` · ``default_tenant_id``). The request must be
   REFUSED with a named reason instead.
2. ``system-actor-fallback`` — a missing actor id is silently replaced by
   ``"system"`` at the sink (``actor or "system"``). Callers must name their
   actor explicitly at the source; a masked missing actor forges receipts.
3. ``swallow`` — an exception body of ``pass``/``continue`` (Python) or an
   empty ``catch`` (TypeScript): the failure disappears. Convert to fail-closed
   or to an honest state (named error surface, receipted refusal).
4. ``dead-defensiveness`` — ``except ImportError: pass`` around a REQUIRED
   dependency: a broken install silently degrades instead of failing at boot.
5. ``dev-bypass`` — ``continue_on_error``-class switches and dev-mode branches
   that route around the production path.

Explicitly OUT of scope (honest states — the law keeps these; ARCH §7.1):

- honest emptiness: ``spec-only · gap`` · ``—`` · ``unavailable`` · ``unknown``
- bounded, receipted ``RetryPolicy`` retries on the SAME path (contractual)
- named error handling that surfaces or receipts the failure (that is
  fail-closed, not a swallow)

Allowlist: ``scripts/verification/no_fallbacks_allowlist.json`` — every entry
REQUIRES a human-reviewable ``reason`` and is lead-approved. The allowlist may
hold honest states only; it is never a place to park unreviewed code.
Entry shape::

    {"pattern": "swallow", "file": "apps/versioning/runner.py",
     "line": 156, "reason": "existence check where an unborn ref is a
     legitimate state (first commit) — documented at the site; the ref itself
     is never invented"}

Exit 0 = clean, 1 = violations remain, 2 = gate configuration error.
"""

from __future__ import annotations

import ast
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PY_ROOTS = [ROOT / "apps", ROOT / "voyant_project"]
TS_ROOTS = [ROOT / "dashboard" / "src"]
ALLOWLIST_PATH = ROOT / "scripts" / "verification" / "no_fallbacks_allowlist.json"

# --- pattern classes -------------------------------------------------------

TENANT_FALLBACK_PY = re.compile(
    r"""or\s+["']default["']"""
    r"""|default_tenant_id"""
    # getattr fallback ONLY when the default is a non-empty string: an empty
    # default feeding a refusal is the fail-closed shape (tenant_binding.py).
    r"""|getattr\([^,]+,\s*["']tenant_id["']\s*,\s*["'][^"']+["']"""
    # direct assignment/annotation of a "default" tenant/realm value
    # (e.g. `context.tenant_id = "default"` — a hidden fallback the `or` form
    # cannot see; found by P0-A's review at apps/graphql/views.py:83).
    # The optional type annotation covers typed signature defaults
    # (`realm: str = "default"` — found at P0-D's review, capsule_registry).
    # The annotation class excludes commas: `def f(tenant_id: str,
    # tier: str = "default")` must NOT cross parameters — a named
    # rate-limit tier is not a tenant/realm identity.
    r"""|\b\w*(?:tenant|realm)\w*\s*(?::[^=,\n]+)?=\s*["']default["']"""
)
TENANT_FALLBACK_TS = re.compile(r"""\?\?\s*["']default["']|\|\|\s*["']default["']|default_tenant""")
SYSTEM_ACTOR = re.compile(r"""or\s+["']system["']|\?\?\s*["']system["']""")
DEAD_DEFENSIVENESS = re.compile(r"except\s+ImportError\s*:")
DEV_BYPASS = re.compile(r"continue_on_error|CONTINUE_ON_ERROR|skip_on_error|SKIP_ON_ERROR")
SWALLOW_BODY = {"pass", "continue"}
TS_CATCH_EMPTY = re.compile(r"catch\s*(?:\([^)]*\))?\s*\{\s*\}", re.MULTILINE)


def _docstring_spans(tree: ast.AST) -> list[tuple[int, int]]:
    """Line spans (1-based, inclusive) of module/class/function docstrings."""
    spans: list[tuple[int, int]] = []

    def visit(node: ast.AST) -> None:
        body = getattr(node, "body", None)
        if isinstance(body, list) and body:
            first = body[0]
            if (
                isinstance(first, ast.Expr)
                and isinstance(first.value, ast.Constant)
                and isinstance(first.value.value, str)
            ):
                spans.append((first.lineno, first.end_lineno or first.lineno))
        for child in ast.iter_child_nodes(node):
            visit(child)

    visit(tree)
    return spans


def _in_spans(lineno: int, spans: list[tuple[int, int]]) -> bool:
    return any(lo <= lineno <= hi for lo, hi in spans)


def scan_python(path: Path) -> list[dict]:
    source = path.read_text(encoding="utf-8", errors="ignore")
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return [
            {
                "pattern": "gate-config",
                "file": str(path.relative_to(ROOT)),
                "line": 0,
                "detail": "file does not parse — fix the syntax before the gate can certify it",
            }
        ]
    doc_spans = _docstring_spans(tree)
    findings: list[dict] = []

    lines = source.splitlines()
    in_block_comment = False  # noqa: F841 — Python has no block comments; kept for symmetry
    for i, raw in enumerate(lines, start=1):
        if _in_spans(i, doc_spans):
            continue
        code = raw.split("#", 1)[0]  # strip trailing comments
        if not code.strip():
            continue
        rel = str(path.relative_to(ROOT))

        def hit(pattern: str, detail: str) -> None:
            findings.append({"pattern": pattern, "file": rel, "line": i, "detail": detail})

        if TENANT_FALLBACK_PY.search(code):
            hit("tenant-fallback", code.strip())
        if SYSTEM_ACTOR.search(code):
            hit("system-actor-fallback", code.strip())
        if DEAD_DEFENSIVENESS.search(code):
            hit("dead-defensiveness", code.strip())
        if DEV_BYPASS.search(code):
            hit("dev-bypass", code.strip())

        # swallow: bare `except...:` whose next non-blank line is pass/continue
        m = re.match(r"\s*except[^:]*:\s*$", code)
        if m:
            for j in range(i, min(i + 3, len(lines))):
                nxt = lines[j].split("#", 1)[0].strip()
                if not nxt:
                    continue
                if nxt in SWALLOW_BODY:
                    hit("swallow", f"{code.strip()} -> {nxt}")
                break
    return findings


def scan_ts(path: Path) -> list[dict]:
    source = path.read_text(encoding="utf-8", errors="ignore")
    findings: list[dict] = []
    rel = str(path.relative_to(ROOT))
    lines = source.splitlines()

    for i, raw in enumerate(lines, start=1):
        stripped = raw.strip()
        if stripped.startswith("//") or stripped.startswith("*") or stripped.startswith("/*"):
            continue
        code = raw.split("//", 1)[0]

        def hit(pattern: str, detail: str) -> None:
            findings.append({"pattern": pattern, "file": rel, "line": i, "detail": detail})

        if TENANT_FALLBACK_TS.search(code):
            hit("tenant-fallback", code.strip())
        if SYSTEM_ACTOR.search(code):
            hit("system-actor-fallback", code.strip())
        if DEV_BYPASS.search(code):
            hit("dev-bypass", code.strip())

    for m in TS_CATCH_EMPTY.finditer(source):
        line = source[: m.start()].count("\n") + 1
        findings.append(
            {
                "pattern": "swallow",
                "file": rel,
                "line": line,
                "detail": "empty catch block — surface or receipt the failure",
            }
        )
    return findings


def load_allowlist() -> set[tuple[str, str, int]] | None:
    if not ALLOWLIST_PATH.exists():
        return set()
    try:
        entries = json.loads(ALLOWLIST_PATH.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        print(f"GATE CONFIG ERROR: allowlist is not valid JSON: {exc}")
        return None
    keys: set[tuple[str, str, int]] = set()
    for e in entries:
        missing = {"pattern", "file", "line", "reason"} - set(e)
        if missing:
            print(
                f"GATE CONFIG ERROR: allowlist entry missing {sorted(missing)} "
                f"(every entry needs pattern/file/line/reason — a reason is the law)"
            )
            return None
        if not str(e["reason"]).strip():
            print(
                f"GATE CONFIG ERROR: allowlist entry {e['file']}:{e['line']} has an "
                "empty reason — honest states are documented, never implied"
            )
            return None
        keys.add((e["pattern"], e["file"], int(e["line"])))
    return keys


def main() -> int:
    allow = load_allowlist()
    if allow is None:
        return 2

    findings: list[dict] = []
    for root in PY_ROOTS:
        for path in sorted(root.rglob("*.py")):
            if "tests" in path.parts or "migrations" in path.parts:
                continue
            findings.extend(scan_python(path))
    for root in TS_ROOTS:
        for path in sorted(root.rglob("*.ts")):
            if ".test." in path.name or "e2e" in path.parts:
                continue
            findings.extend(scan_ts(path))

    violations = [f for f in findings if (f["pattern"], f["file"], f["line"]) not in allow]
    allowed = len(findings) - len(violations)

    print("verify_no_fallbacks — VOY-ARCH-LAW-00 (PLAN-GOV-09)")
    print(
        f"  scanned: apps/ + voyant_project/ (.py) + dashboard/src (.ts) · "
        f"{len(findings)} findings · {allowed} allowlisted · {len(violations)} violations"
    )
    if violations:
        print()
        by_pattern: dict[str, list[dict]] = {}
        for v in violations:
            by_pattern.setdefault(v["pattern"], []).append(v)
        for pattern in sorted(by_pattern):
            print(f"[{pattern}] ×{len(by_pattern[pattern])}")
            for v in by_pattern[pattern]:
                print(f"  {v['file']}:{v['line']}: {v['detail'][:120]}")
        print()
        print(
            "FAIL — every violation is removed (fail-closed fix + a test asserting the "
            "failure now fails) or allowlisted with a lead-reviewed reason. "
            "Honest states (spec-only · gap / — / unavailable / bounded receipted retries) "
            "are not violations and never enter this list."
        )
        return 1
    print("OK — zero fallback-class findings outside the reviewed honest-state allowlist")
    return 0


if __name__ == "__main__":
    sys.exit(main())
