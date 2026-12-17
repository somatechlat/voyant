"""[R3] AC-03-901/-902 — SQL Console restatement + typed cards (annex `03-sql-search.md`).

Only the ACs the annex places in column 1 of an AC table are registrable
(``annex_ac_cells``): AC-03-901 and AC-03-902. AC-03-001…-015 sit in the telemetry
tables (column 2) and are outside the registry's doc-truth parser — see the
milestone report for that boundary.

AC-03-901 is the G-12 buffer-restatement law (PLAN-M2-03) and is live: the executed +
receipted query is always the exact buffer text the human approves. AC-03-902
(typed cards + deep link) is forward — `spec-only · gap`.
"""

from __future__ import annotations

import pytest

from tests.ac_registry.ac_support import read_source

VIEW_SQL = read_source("dashboard/src/views/view-sql.ts")
VIEW_SEARCH = read_source("dashboard/src/views/view-search.ts")

# ── AC-03-901 (live) — G-12 buffer restatement gate (PLAN-M2-03) ───────────
# "As-you-type previews render from read-only preview execution only; the executed +
# receipted query is always the restated buffer text the human approves (G-12), never
# the preview fragment."


def test_ac_03_901_executed_query_is_the_rested_buffer_text() -> None:
    """AC-03-901 (G-12 · PLAN-M2-03): the executed query is the exact buffer text, never a preview fragment."""
    # The run path captures the buffer once and executes exactly that text.
    assert "const bufferText = this.sql;" in VIEW_SQL
    assert "api.post('/sql/query', { sql: bufferText" in VIEW_SQL
    # History/receipt records the same buffer text that ran.
    assert "{ sql: bufferText, time: elapsed" in VIEW_SQL


def test_ac_03_901_no_preview_fragment_is_ever_executed() -> None:
    """AC-03-901: read-only preview execution never becomes the executed/receipted query."""
    # There is no separate preview-execution call distinct from the buffer run.
    sql_calls = [seg for seg in VIEW_SQL.split("api.post(") if "'/sql/query'" in seg]
    assert len(sql_calls) == 1, "AC-03-901: more than one /sql/query execution path"
    # The restatement gate comment binds the law explicitly.
    assert (
        "G-12" in VIEW_SQL
        and "restated buffer" in VIEW_SQL.lower()
        or "restatement" in VIEW_SQL.lower()
    )


# ── AC-03-902 (spec-only · gap) ─────────────────────────────────────────────
# "Typed cards render type + provenance + deep link per row and switch 1:1 with the
# table view; a row without a verified type renders `unknown` — never a fabricated
# card."
@pytest.mark.xfail(
    strict=True,
    reason=(
        "spec-only · gap: typed-card + deep-link surfaces are forward — 03-4 deep-link query params are "
        "unimplemented in the Router and there is no verified-type card backend; a row without a verified "
        "type renders `unknown` (honesty enforced in view-search) but the typed-card/deep-link feature "
        "itself is `spec-only`"
    ),
)
def test_ac_03_902_typed_cards_with_provenance_and_deep_link() -> None:
    """AC-03-902: typed cards render type + provenance + deep link per row and switch 1:1 with the table."""
    assert "provenance" in VIEW_SEARCH and "deep link" in VIEW_SEARCH.lower()
    assert "deep-link restore" in VIEW_SEARCH  # live deep-link restore (not `spec-only · gap`)


def test_ac_03_902_unverified_type_renders_unknown_not_fabricated() -> None:
    """AC-03-902 (honesty sub-law): a row without a verified type renders `unknown`, never a fabricated card."""
    assert "UNKNOWN_VALUE" in VIEW_SEARCH
    assert "data-unknown=" in VIEW_SEARCH
