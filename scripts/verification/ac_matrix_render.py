"""AC matrix rendering — the markdown half of ``run_ac_matrix.py``.

Split from the runner per the house rule (``scripts/check_file_length.py``:
every file ≤ 650 lines). Pure presentation: given the measured registry, render
``docs/rfp/RFP-AC-MATRIX.md``. No measurement logic lives here — statuses and
integrity rules stay in ``run_ac_matrix.py`` (the two share the registry JSON
as their contract).
"""

from __future__ import annotations

import re

MATRIX_NOTE = (
    "Generated file — edit `scripts/verification/ac_registry.json` or the tests, "
    "then re-run `--write`; never hand-edit. Split by milestone if this file ever "
    "exceeds 650 lines (house rule)."
)

STATUS_GLYPH = {
    "pass": "pass",
    "fail": "FAIL",
    "not-implemented": "not-implemented",
    "spec-only-gap": "spec-only · gap",
    "milestone-deferred": "not-implemented · milestone",
    "not-measured": "not-measured",
}

_MD_RAW_PIPE = re.compile(r"(?<!\\)\|")


def _md_cell(text: str) -> str:
    """Escape raw ``|`` for the matrix table.

    The annex ``\\|`` escapes of verbatim cells pass through untouched (they
    already render as a literal pipe); a raw ``|`` would corrupt the table
    row (registry ``notes`` legitimately contain raw pipes).
    """
    return _MD_RAW_PIPE.sub(r"\\|", text)


def _row(ac: dict) -> str:
    tests = "<br>".join(f"`{n.split('::')[-1]}`" for n in ac["tests"])
    if ac.get("named_gate"):
        tests += f"<br>gate: `{ac['named_gate']}`"
    gap = ac["gap_reason"] or ""
    notes = ac["notes"]
    tail = f"{gap} {notes}".strip()
    return (
        f"| {ac['id']} | {STATUS_GLYPH.get(ac['status'] or 'unmeasured', ac['status'])} "
        f"| {_md_cell(ac['obligation'])} | {tests} | {_md_cell(tail)} |"
    )


def render_matrix(registry: dict) -> str:
    lines: list[str] = [
        "# RFP Acceptance-Criteria Matrix (AC → test harness)",
        "",
        f"<!-- {MATRIX_NOTE} -->",
        "",
        "**[R3] gate suite — PLAN-VV-01/06.** One row per acceptance criterion of the",
        "registered screens. The **Acceptance criterion** column quotes the annex AC",
        "register cell verbatim (binding truth — `docs/design/screens/*.md` §13/§14;",
        "never paraphrased). Each row lists the pytest nodes in `tests/ac_registry/`",
        "that measure it and the honest measured status of the last",
        "`run_ac_matrix.py --write` run. Where an AC names its own verification gate",
        "(registry `named_gate`, e.g. AC-00-008 → `scripts/verification/check_design_tokens.py`),",
        "that gate is the measurement authority: its findings keep the AC `FAIL` even",
        "if every node is green.",
        "",
        "**Statuses** (honest — an unmet AC never reports green):",
        "",
        "| Status | Meaning |",
        "|---|---|",
        "| `pass` | every registered node measured green |",
        "| `FAIL` | at least one registered node measured red |",
        "| `not-implemented` | no registered node resolved (test absent) |",
        "| `spec-only · gap` | feature is spec-only/absent per the annex/RFP gap markers; remaining tests are xfail with a `spec-only · gap` reason — **never** reports pass |",
        "| `not-implemented · milestone` | the criterion is owed at the screen's milestone (`docs/rfp/RFP-TR-TRACEABILITY.md` screen table: 09 → M1 · 10 → M5 · 11 → M7) but its surface does not ship yet; remaining tests are xfail with a `not-implemented · milestone …` reason — **never** reports pass |",
        "| `not-measured` | a registered node errored on transient DB contention (e.g. another agent's `ObjectInUse`); measurement inconclusive — **never** reports pass and never FAILs (logged `transient:`) |",
        "",
        "**Gap policy.** Tests may only be skipped/xfail-marked with an explicit",
        "`spec-only · gap` reason quoting the annex's own gap marker, or a",
        "`not-implemented · milestone …` reason naming the milestone that owes the",
        "unshipped surface; any other skip is an integrity violation and aborts the",
        "run (exit 2). A gap/deferred-declared AC whose tests all pass is also an",
        "integrity error: the gap is likely closed and the AC must be reclassified.",
        'Browser-render clauses ("renders", "without overflow",',
        '"visible focus") are asserted as the strongest executable form in the pytest',
        "harness; the residual closes in the Playwright lane (PLAN-VV-02) — the Notes",
        "column discloses it per row.",
        "",
        "**Milestones** per `docs/rfp/RFP-TR-TRACEABILITY.md` §3 screen table (and",
        "PLAN §9): screen 00 → M0 (PKG-F); screens 02/03/04/05 → M2 (PKG-D); screens",
        "09/13/14/15 → M1 (PKG-G); screen 10 → M5 (PKG-O); screen 11 → M7 (PKG-X).",
        "",
        "**Measure:** `.venv/bin/python scripts/verification/run_ac_matrix.py --write`",
        "(registry + this file refresh). **Gate (M7):** `--gate` exits 1 until every",
        "AC is `pass`.",
        "",
    ]
    for screen in registry["screens"]:
        lines.append(f"## Screen {screen['screen']} — {screen['title']} ({screen['milestone']})")
        lines.append("")
        lines.append(
            f"AC register: `{screen['ac_source']}` ({screen['ac_section']}) · "
            f"RFP rows: `{screen['rfp_source']}`"
        )
        lines.append("")
        lines.append(
            "| AC | Status | Acceptance criterion (verbatim annex cell) | Tests | Gap reason / notes |"
        )
        lines.append("|---|---|---|---|---|")
        lines.extend(_row(ac) for ac in screen["acs"])
        lines.append("")
    counts: dict[str, int] = {}
    for screen in registry["screens"]:
        for ac in screen["acs"]:
            counts[ac["status"] or "unmeasured"] = counts.get(ac["status"] or "unmeasured", 0) + 1
    lines.append("## Coverage summary (last measured run)")
    lines.append("")
    lines.append("| Status | ACs |")
    lines.append("|---|---|")
    for key in (
        "pass",
        "fail",
        "not-implemented",
        "spec-only-gap",
        "milestone-deferred",
        "not-measured",
        "unmeasured",
    ):
        if key in counts:
            lines.append(f"| {STATUS_GLYPH.get(key, key)} | {counts[key]} |")
    lines.append("")
    return "\n".join(lines)
