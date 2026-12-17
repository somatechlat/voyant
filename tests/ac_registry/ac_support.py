"""Shared source readers for the [R3] acceptance-criteria tests (PLAN-VV-01).

The tests in ``tests/ac_registry`` bind each annex acceptance criterion
(``AC-*`` rows of ``docs/design/screens/*.md`` §13/§14 — the AC registers are the
spec of record) to the working tree. These helpers only read sources and the
design-token SSOT; they never write, and they never stand in for the
documented behavior being measured.

Generated trees (``dashboard/src/styles/generated/``) are excluded from source
scans by default: they are machine output, not authored surfaces — the named
gate ``scripts/verification/check_design_tokens.py`` checks the projection
structurally against the SSOT instead.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DASHBOARD_SRC = ROOT / "dashboard" / "src"
TOKENS_JSON = ROOT / "docs" / "design" / "tokens" / "voyant-tokens.json"
GENERATED_CSS = DASHBOARD_SRC / "styles" / "generated" / "tokens.css"

AC_ROW_RE = re.compile(r"^\|\s*(AC-\d{2}-\d{3})\s*\|(.*)\|\s*$")
AC_ID_TOKEN = r"AC-(?:\d{2}[A-Z]?|AG)-\d{3}"
AC_CELL_RE = re.compile(rf"^({AC_ID_TOKEN})(?:\s+(.*))?$")
_UNESCAPED_PIPE = re.compile(r"(?<!\\)\|")


def split_table_row(line: str) -> list[str]:
    """Split one markdown table row into cells on UNESCAPED pipes only.

    ``\\|`` is literal cell content (the corpus writes e.g. ``approve\\|reject``
    inside a cell), never a column boundary — a naive ``split("|")`` mangles
    such cells into phantom columns and phantom ACs. The ``\\|`` bytes are kept
    verbatim (they are what the annexes write, and they render correctly in
    the generated markdown matrix).
    """
    body = line.strip()
    if body.startswith("|"):
        body = body[1:]
    if body.endswith("|") and not body.endswith("\\|"):
        body = body[:-1]
    return [c.strip() for c in _UNESCAPED_PIPE.split(body)]


def read_source(rel: str) -> str:
    """Read one repo-relative source file as text."""
    return (ROOT / rel).read_text(encoding="utf-8")


def dashboard_texts(
    suffixes: tuple[str, ...] = (".ts", ".css"), *, include_generated: bool = False
) -> dict[str, str]:
    """Map of repo-relative path -> text for dashboard sources."""
    out: dict[str, str] = {}
    for path in sorted(DASHBOARD_SRC.rglob("*")):
        if not path.is_file() or path.suffix not in suffixes:
            continue
        if not include_generated and "generated" in path.parts:
            continue
        out[path.relative_to(ROOT).as_posix()] = path.read_text(encoding="utf-8")
    return out


def concat_dashboard(
    suffixes: tuple[str, ...] = (".ts", ".css"), *, include_generated: bool = False
) -> str:
    """Concatenated dashboard source text (see :func:`dashboard_texts`)."""
    return "\n".join(dashboard_texts(suffixes, include_generated=include_generated).values())


def concat_named(*needles: str) -> str:
    """Concatenated dashboard sources whose path mentions any of *needles*.

    Used where an AC names a surface ("shell nav or palette", "agent rail")
    rather than a file: the console is being restructured, so the tests must
    follow the surface, not one agent's file layout.
    """
    wanted = [n.lower() for n in needles]
    return "\n".join(
        text for rel, text in dashboard_texts().items() if any(n in rel.lower() for n in wanted)
    )


def apps_texts(suffixes: tuple[str, ...] = (".py",)) -> dict[str, str]:
    """Map of repo-relative path -> text for backend sources under ``apps/``.

    Mirror of :func:`dashboard_texts` for the server tree — the AC registry's
    route/endpoint probes must see the real registered routes (route paths ship
    WITHOUT a ``/v1`` prefix and WITHOUT the HTTP-verb prefix, so probes match
    the registered path bytes, e.g. ``/metrics/{job_id}``).
    """
    out: dict[str, str] = {}
    for path in sorted((ROOT / "apps").rglob("*")):
        if not path.is_file() or path.suffix not in suffixes:
            continue
        out[path.relative_to(ROOT).as_posix()] = path.read_text(encoding="utf-8")
    return out


def concat_apps(suffixes: tuple[str, ...] = (".py",)) -> str:
    """Concatenated backend source text (see :func:`apps_texts`)."""
    return "\n".join(apps_texts(suffixes).values())


def main_ts_routes() -> tuple[str, ...]:
    """The live route table of ``dashboard/src/main.ts`` (``/`` redirect excluded)."""
    text = read_source("dashboard/src/main.ts")
    body = text.split("router.setRoutes([", 1)[1].split("]);", 1)[0]
    return tuple(p for p in re.findall(r"path:\s*'([^']+)'", body) if p != "/")


def shortcut_blocks(text: str) -> list[str]:
    """Bodies of ``registerShortcut({ … })`` calls, in source order.

    Slices to the closing ``});`` at the registration site; shortcut actions
    in this codebase do not nest further ``})`` sequences at that column.
    """
    blocks: list[str] = []
    for match in re.finditer(r"registerShortcut\(\{", text):
        tail = text[match.end() :]
        end = tail.find("\n    });")
        blocks.append(tail if end == -1 else tail[:end])
    return blocks


def has_shortcut(text: str, key: str, modifiers: tuple[str, ...] = ()) -> bool:
    """True when a ``registerShortcut`` block binds *key* with exactly *modifiers*."""
    for block in shortcut_blocks(text):
        if not re.search(rf"key:\s*['\"]{re.escape(key)}['\"]", block):
            continue
        match = re.search(r"modifiers:\s*\[([^\]]*)\]", block)
        held = set(re.findall(r"['\"](\w+)['\"]", match.group(1))) if match else set()
        if held == set(modifiers):
            return True
    return False


def catch_blocks(text: str) -> list[str]:
    """Exact bodies of every ``catch``/on-error handler in *text* (brace-matched).

    Handles ``catch {``, ``catch (e) {`` and ``.catch(() => {`` forms.

    AC-13-002 measurement basis — "never a silent empty list"
    ========================================================
    (spec of record for the detector in
    ``tests/ac_registry/test_ac13_auth.py::test_ac_13_002_mismatch_never_renders_a_silent_empty_list``,
    extended 2026-12-16 to cover keyword-less swallows, ``.catch(() => …)``
    fall-backs and inner per-item swallows.)

    The law being measured: a sync/auth error (the JWT↔``X-Tenant-ID`` mismatch
    class, ``apps/core/security/tenant_binding.py``) must never render as an
    empty list — it renders the hard-denial / ``unavailable`` state instead.
    **Empty-with-honest-error is NOT silent**: a handler that clears/empties a
    list *and* flips an explicit error/unavailable/denial/unverified state in
    the same block (or promise chain) satisfies the law.

    Catch shapes the detector examines (each is caught by this extractor or by
    the node's own arrow scan):

    1. *Keyword-less swallow catches* — ``catch { … }`` with no binding.
       Brace-matched here. A body that assigns ``X = []`` without an error
       state violates the law; a body that ``return``\\ s data-shaped emptiness
       (``[]``/``{}``/``''``) is examined and must either flip an error state
       or be recorded as a documented exclusion.
    2. *``.catch(() => …)`` fall-backs* — expression-bodied promise fall-backs
       (no braces) are **not** returned by this extractor (they are not brace
       blocks); the node scans them directly. Any fall-back value is examined:
       a data-shaped empty (``[]``/``''``) violates unless paired with an error
       state; sentinel/object fall-backs (``null``/``{}``/``({})``) are
       left-alone **only** with a recorded exclusion naming the consumer guard
       or the honest sentinel role.
    3. *Inner per-item swallows* — a no-op/return-sentinel catch inside a
       ``map``/``forEach``/``for`` body (cheap lexical-proximity check) that
       drops work per item without a per-item error mark. Examined; left-alone
       only with a recorded exclusion (e.g. per-item JSON tolerance that drops
       no row).

    Documented exclusions — every examined-but-left-alone catch is recorded,
    one entry each with its verified reason, in ``AC13_002_LEFT_ALONE`` in
    ``test_ac13_auth.py``; the node fails on an unrecorded exclusion and on a
    stale one. Out of the examined population entirely: comment-only / boolean
    / null-sentinel swallows with no data-shaped assignment or return (they
    cannot render an empty list; their stale-state honesty is the feed-state
    criteria's law) and errors outside the sync/auth class called out by the
    AC (e.g. localStorage parse tolerance is not a sync error).

    Scope: ``dashboard_texts()`` only — the console corpus. A repo-wide
    detector is not cheap (backend catch semantics differ) and is out of scope
    by the round brief.
    """
    blocks: list[str] = []
    # Three exact handler shapes only: ``catch {``, ``catch (e) {`` and
    # ``.catch(() => {`` (arrow block body). An expression-bodied
    # ``.catch(() => x)`` is NOT a brace block — it must never over-match to
    # the next ``{`` later in the file (that would fabricate a block).
    for match in re.finditer(
        r"catch\s*\{|catch\s*\([^)]*\)\s*\{|\.catch\s*\(\s*\([^)]*\)\s*=>\s*\{", text
    ):
        depth = 0
        for index in range(match.end() - 1, min(len(text), match.end() + 2000)):
            char = text[index]
            if char == "{":
                depth += 1
            elif char == "}":
                depth -= 1
                if depth == 0:
                    blocks.append(text[match.start() : index + 1])
                    break
    return blocks


def annex_ac_cells(source_rel: str) -> dict[str, list[str]]:
    """Verbatim cells of one annex AC register table, keyed by AC id.

    Rows are ``| AC-xx-nnn | cell | … | cell |``; the returned list is the
    stripped cell text in table order. AC text is binding truth — the registry
    and the tests quote it and never paraphrase it.

    Legacy column-1 shape (older callers): only rows whose **first** cell
    carries the AC id are seen. The column-agnostic parser is
    :func:`annex_ac_records` — the registry and its doc-truth use that one.
    """
    out: dict[str, list[str]] = {}
    for line in read_source(source_rel).splitlines():
        match = AC_ROW_RE.match(line)
        if match:
            out[match.group(1)] = split_table_row(line)[1:]
    return out


def annex_ac_records(source_rel: str) -> dict[str, dict]:
    """Every annex AC table row, keyed by AC id — column-agnostic parser.

    Annexes state ACs in more than one table shape (binding truth, never
    paraphrased here):

    * register shape — ``| AC-nn-NNN | criterion |`` (or ``| AC | Requirement |
      Verifiable behavior |``): id in column 1;
    * event/telemetry shape — ``| `voyant.ui.*` event | AC-nn-NNN criterion |``:
      id + criterion in column 2, the event name in column 1 (04-ontology,
      03-sql-search, 05-pipelines-versioning telemetry tables);
    * requirement shape — ``| VOY-nn-NNN | requirement | AC-nn-NNN |`` and
      ``| VOY-nn-NNN | requirement | AC-nn-NNN | verifiable behavior |``:
      id in column 3 (04-ontology 9xx register).

    Returns per id::

        {"rows": [{"cells": [...], "id_col": k, "inline": str}, ...],
         "obligation": str,               # the criterion cell, verbatim
         "obligation_context": str | None,  # col-1 partner cell (event/VOY id)
         "obligation_alt": str | None,    # criterion of a second row shape
         "obligation_alt_context": str | None,
         "features": str | None,          # requirement cell when one exists
         "shape": "event" | "register" | "requirement"}

    Selection is deterministic and never paraphrases: the event shape wins
    (its criterion rides inside the AC cell — the pair (col-1 cell, AC cell) is
    recorded as ``obligation_context`` + ``obligation``), then the register
    shape (``obligation`` = last cell after the id, ``features`` = the
    Requirement cell), then the requirement shape (``obligation`` = the
    verifiable-behavior cell when present, else the requirement cell). An AC
    stated in a second row shape (e.g. AC-04-901…903 in both the VOY table and
    the telemetry table) records that criterion as ``obligation_alt`` +
    ``obligation_alt_context`` — binding text is never dropped. Cell splitting
    honors escaped pipes (``approve\\|reject`` is one cell).
    """
    out: dict[str, dict] = {}
    for line in read_source(source_rel).splitlines():
        if not line.lstrip().startswith("|"):
            continue
        cells = split_table_row(line)
        for k, cell in enumerate(cells):
            match = AC_CELL_RE.match(cell)
            if not match:
                continue
            ac_id, inline = match.group(1), (match.group(2) or "").strip()
            out.setdefault(ac_id, {"rows": []})["rows"].append(
                {"cells": cells, "id_col": k, "inline": inline}
            )
    for rec in out.values():
        rows = rec["rows"]
        event_row = next((r for r in rows if r["inline"]), None)
        register_row = next((r for r in rows if r["id_col"] == 0 and not r["inline"]), None)

        def bare_row(r: dict) -> tuple[str, str | None, str | None]:
            before = r["cells"][: r["id_col"]]
            after = r["cells"][r["id_col"] + 1 :]
            criterion = after[-1] if after else (before[-1] if before else "")
            context = before[0] if before else None
            features = (
                before[-1]
                if after and len(before) >= 2
                else (before[-2] if not after and len(before) >= 3 else None)
            )
            return criterion, context, features

        if event_row is not None:
            rec["shape"] = "event"
            rec["obligation"] = event_row["inline"]
            rec["obligation_context"] = event_row["cells"][0] if event_row["id_col"] > 0 else None
            rec["features"] = None
            twins = [r for r in rows if r is not event_row and not r["inline"]]
        elif register_row is not None:
            rec["shape"] = "register"
            after = register_row["cells"][register_row["id_col"] + 1 :]
            rec["obligation"] = after[-1] if after else ""
            rec["obligation_context"] = None
            rec["features"] = after[0] if len(after) >= 2 else None
            twins = [r for r in rows if r is not register_row and not r["inline"]]
        else:
            rec["shape"] = "requirement"
            rec["obligation"], rec["obligation_context"], rec["features"] = bare_row(rows[0])
            twins = rows[1:]
        for r in twins:  # a second row shape states the same AC — never dropped
            criterion, context, features = bare_row(r)
            if criterion and "obligation_alt" not in rec:
                rec["obligation_alt"] = criterion
                rec["obligation_alt_context"] = context
            if rec.get("features") is None and features:
                rec["features"] = features
    return out


PROSE_HEADING_RE = re.compile(r"^#{2,4}\s+(.*\S)\s*$")
_PROSE_BOLD_AC_LEAD = re.compile(rf"^\*\*({AC_ID_TOKEN})\*\*\s*")
_PROSE_BOLD_VOY_LEAD = re.compile(r"^\*\*(VOY-[A-Z0-9][A-Z0-9-]*)\*\*\s*")
_PROSE_ARROW_AC = re.compile(rf"→\s+\*\*({AC_ID_TOKEN})\*\*\s*")
_PROSE_TRAILING_AC = re.compile(rf"\s*\|\s*({AC_ID_TOKEN})\s*$")
_BLOCK_START = re.compile(r"^(?:- |\||#{1,4}\s|> |```)")


def _join_wrapped(parts: list[str]) -> str:
    """Join markdown soft-wrapped lines: content bytes verbatim, wraps = one space."""
    return " ".join(p.strip() for p in parts if p.strip())


def _split_sentences(text: str) -> list[str]:
    """Split *text* on sentence-ending punctuation outside `` `code` `` spans.

    A boundary also requires the next non-space char to open a sentence
    (uppercase, code span, quote or bold) — ``incl. denied`` and ``§4.1)`` are
    never boundaries.
    """
    opener = set("ABCDEFGHIJKLMNOPQRSTUVWXYZ`\"'“‘*")
    sentences: list[str] = []
    buf: list[str] = []
    in_tick = False
    for index, char in enumerate(text):
        if char == "`":
            in_tick = not in_tick
        buf.append(char)
        if char in ".!?" and not in_tick:
            rest = text[index + 1 :]
            stripped = rest.lstrip()
            if stripped == "" or stripped[0] in opener:
                sentences.append("".join(buf).strip())
                buf = []
    if "".join(buf).strip():
        sentences.append("".join(buf).strip())
    return sentences


def _prose_record(ac_id: str, criterion: str, heading: str, features: str | None) -> dict:
    """One prose AC record: containing sentence + heading, never paraphrased."""
    sentences = _split_sentences(criterion)
    rec = {
        "rows": [],
        "shape": "prose",
        "obligation": sentences[0] if sentences else criterion.strip(),
        "obligation_context": heading,
        "features": features,
    }
    if len(sentences) > 1:
        # Criterion + qualifier across sentences (e.g. AC-11-904/905/907):
        # the second sentence stays binding — same two-shape mechanism.
        rec["obligation_alt"] = " ".join(sentences[1:])
        rec["obligation_alt_context"] = heading
    return rec


def prose_ac_records(source_rel: str) -> dict[str, dict]:
    """Definitional prose-mode AC capture (annexes 09/10/11 state ACs in prose).

    Tables are not the only way an annex binds an AC: some annexes state
    acceptance criteria as prose bullets (``- **AC-xx-nnn** criterion.``),
    as arrow criteria appended to a VOY requirement bullet
    (``… requirement. → **AC-xx-nnn** criterion.``) or as a trailing marker on
    a VOY requirement bullet (``- **VOY-…** criterion. | AC-xx-nnn``). This
    extractor captures exactly those **definitional** tokens — a token merely
    *mentioned* inside another sentence (``(REJECT-SELF, AC-AG-003)``,
    ``parity AC-10-011``) is a cross-reference and is never captured (zero
    invented ids).

    Each record mirrors :func:`annex_ac_records`: ``obligation`` is the
    containing sentence of the token with the ``AC-*`` marker stripped (soft
    line wraps unwrapped — content bytes verbatim), ``obligation_context`` is
    the enclosing paragraph heading, and when the criterion continues across
    sentences the continuation is ``obligation_alt`` + ``obligation_alt_context``
    — binding text is never dropped. ``features`` is the bullet's own
    ``VOY-*`` lead-in id when the annex states one (arrow/trailing-marker
    shapes); plain AC bullets carry no invented feature binding (``None``).
    """
    out: dict[str, dict] = {}
    heading = ""
    block: list[str] = []
    in_fence = False

    def flush() -> None:
        nonlocal block
        if block:
            text = _join_wrapped(block)
            body = text[2:].strip() if text.startswith("- ") else text
            match = _PROSE_TRAILING_AC.search(body)
            if match:
                head = body[: match.start()].strip()
                lead = _PROSE_BOLD_VOY_LEAD.match(head)
                criterion = head[lead.end() :] if lead else head
                out.setdefault(
                    match.group(1),
                    _prose_record(
                        match.group(1), criterion.strip(), heading, lead.group(1) if lead else None
                    ),
                )
            for arrow in _PROSE_ARROW_AC.finditer(body):
                criterion = body[arrow.end() :]
                out.setdefault(
                    arrow.group(1),
                    _prose_record(
                        arrow.group(1), criterion.strip(), heading, _voy_lead(body[: arrow.start()])
                    ),
                )
            lead = _PROSE_BOLD_AC_LEAD.match(body)
            if lead:
                out.setdefault(
                    lead.group(1),
                    _prose_record(lead.group(1), body[lead.end() :], heading, None),
                )
        block = []

    for line in read_source(source_rel).splitlines():
        if line.strip().startswith("```"):
            in_fence = not in_fence
            flush()
            continue
        if in_fence:
            continue
        heading_match = PROSE_HEADING_RE.match(line)
        if heading_match:
            flush()
            heading = heading_match.group(1)
            continue
        if not line.strip():
            flush()
            continue
        if _BLOCK_START.match(line) and block:
            flush()
        block.append(line)
    flush()
    return out


def _voy_lead(text: str) -> str | None:
    """The ``VOY-*`` bold lead-in id of a requirement bullet, else ``None``."""
    body = text[2:].strip() if text.startswith("- ") else text.strip()
    match = _PROSE_BOLD_VOY_LEAD.match(body)
    return match.group(1) if match else None


def load_tokens() -> dict:
    """The design-token SSOT (``docs/design/tokens/voyant-tokens.json``)."""
    return json.loads(TOKENS_JSON.read_text(encoding="utf-8"))


def token_value(path: str, tokens: dict | None = None):
    """Resolve one token ``$value`` by dotted path, following ``{a.b.c}`` refs."""
    node = tokens if tokens is not None else load_tokens()
    for part in path.split("."):
        node = node[part]
    value = node["$value"]
    if isinstance(value, str) and value.startswith("{") and value.endswith("}"):
        return token_value(value[1:-1], tokens if tokens is not None else load_tokens())
    return value


def load_named_gate(module_name: str):
    """Import a ``scripts/verification/<module_name>.py`` gate module by path.

    Named gates (registry ``named_gate``) are the measurement authority for
    their ACs; the AC tests assert their findings lists are empty rather than
    re-implementing their scans (no duplicate logic).
    """
    import importlib.util

    path = ROOT / "scripts" / "verification" / f"{module_name}.py"
    spec = importlib.util.spec_from_file_location(f"voyant_gate_{module_name}", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def srgb_luminance(hex_color: str) -> float:
    """WCAG 2.x relative luminance of a ``#rgb``/``#rrggbb`` color."""
    raw = hex_color.lstrip("#")
    if len(raw) == 3:
        raw = "".join(ch * 2 for ch in raw)
    channels = [int(raw[i : i + 2], 16) / 255 for i in (0, 2, 4)]

    def _lin(c: float) -> float:
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4

    r, g, b = (_lin(c) for c in channels)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast_ratio(fg: str, bg: str) -> float:
    """WCAG 2.x contrast ratio between two ``#rgb``/``#rrggbb`` colors."""
    l1, l2 = srgb_luminance(fg), srgb_luminance(bg)
    hi, lo = max(l1, l2), min(l1, l2)
    return (hi + 0.05) / (lo + 0.05)
