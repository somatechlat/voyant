"""
check_design_tokens — Design-token truth gate (AC-00-008's named gate).

Measures the dashboard sources against the design-token SSOT
(``docs/design/tokens/voyant-tokens.json``) and fails (exit 1) while any of
these truths is violated. Violations are listed ``file:line`` and are never
suppressed — the theme work lands red and lands green.

Scope is the whole ``dashboard/`` tree — ``dashboard/index.html`` (the entry
document) is a token surface like any other: its tailwind color config and
inline styles resolve through the generated projection, never literals.
Dependency/build/test-output trees (``node_modules``, ``dist``,
``test-results``) are not authored sources, and the generated projection is
machine output whose SSOT derivation is checked structurally instead (see 3).

Checks:
  1. raw hex — zero raw hex color literals in authored dashboard sources of
     any file type;
  2. custom props — every authored CSS custom property (style-bearing sources,
     ``index.html`` included) derives from the SSOT: its value resolves only
     through ``var(--vy-*)`` references and every referenced name exists in
     the generated projection (a named token or an alias of one — never a raw
     duplicate like a hand-rolled easing);
  3. projection — the generated projection exists, is marked generated, and
     its ``--vy-*`` name set equals the SSOT projection exactly (nothing
     missing, nothing stale), using the generator's naming rule
     (``scripts/design/generate_design_tokens.py``: dotted token path →
     ``--vy-<path>`` with ``.``/``_`` → ``-``, lowercased; ``theme.light.`` /
     ``theme.dark.`` prefixes dropped so light and dark share one name);
  4. z-index — zero raw z-index numbers in dashboard sources. A stacking value
     is legal only as ``auto`` or a ladder rung ``var(--vy-zindex-*)`` whose
     name the SSOT projects — only the SSOT and the generator may hold numbers;
  5. class surface — the same two laws through Tailwind class names: zero
     ``z-<n>`` utility classes (a raw ladder number in a class name; stacking
     goes through ``z-index: var(--vy-zindex-*)`` as in check 4) and zero
     Tailwind default-palette color utilities (``bg-blue-600`` and kin resolve
     through the token projection of ``dashboard/index.html``, never the raw
     palette).

The z-ladder (SSOT ``zIndex`` → ``--vy-zindex-*``), in order::

    base 0 < sticky 100 < dropdown 200 < overlay 300 < modal 400
    < toast 500 < palette 550 < tooltip 600

Law kept by construction: interactive chrome ranks above passive status
surfaces, and the command palette is the TOPMOST interactive surface — a
dialog takes the ``modal`` rung (400), never a bare literal above ``palette``.
Canvas-internal layers may reuse the lower rungs inside a base-rung
containment box (a canvas root at ``var(--vy-zindex-base)``); nothing they use
may reach past ``toast``.

Class-surface rule (check 5), kept tight: a color utility is a finding when
its color is a Tailwind default-palette HUE with a shade (``bg-blue-600``,
``text-red-500``, ``border-gray-200``, side-specific borders like
``border-t-gray-600`` — opacity modifiers like ``ring-gray-900/10`` ride
along) or the palette's shade-less ``white`` / ``black`` (``bg-white``,
``bg-black/30``). Neutral/layout keywords —
``z-auto``, ``bg-transparent``, ``current``, ``inherit`` — and the project's
own token classes (``bg-brand``, ``text-ink-2``, ``bg-viz-7/10`` …) resolve
through the ``--vy-*`` color-mix projection in ``dashboard/index.html`` and
are not findings.

Documented exceptions: :data:`EXCEPTIONS` (``file:line`` → one-line reason),
listed in the report and counted. The list is empty — there is no silent
exemption path: an exception must be written down or the gate fails.

Run (from the repo root):  python3 scripts/verification/check_design_tokens.py
Exit codes: 0 all checks pass · 1 violations listed
"""

from __future__ import annotations

import json
import logging
import re
import sys
from pathlib import Path

logging.basicConfig(level=logging.INFO, format="{message}", style="{")
logger = logging.getLogger("check_design_tokens")

ROOT = Path(__file__).resolve().parents[2]
TOKENS_JSON = ROOT / "docs" / "design" / "tokens" / "voyant-tokens.json"
DASHBOARD = ROOT / "dashboard"
DASHBOARD_SRC = DASHBOARD / "src"
GENERATED_CSS = DASHBOARD_SRC / "styles" / "generated" / "tokens.css"

# Machine/dependency trees — not authored dashboard sources.
EXCLUDED_DIR_NAMES = {"node_modules", "dist", "test-results", "__pycache__", ".git"}
# The generated token projection is machine output (exempt from literal checks;
# check 3 verifies its SSOT derivation) — its hex values ARE the SSOT's.
GENERATED_DIR = DASHBOARD_SRC / "styles" / "generated"
STYLE_SUFFIXES = (".ts", ".tsx", ".js", ".css", ".html")
TEXT_SUFFIXES = STYLE_SUFFIXES + (".json", ".md", ".mdc", ".conf", ".yml", ".yaml", ".svg")
TEXT_FILENAMES = frozenset(
    {"Dockerfile", ".gitignore", ".dockerignore", ".editorconfig", "Makefile"}
)

# Documented exceptions — loud, never silent: finding ``file:line`` prefix →
# one-line reason. Empty today: the token/z-ladder sweep maps every literal
# onto the SSOT, so nothing is exempt.
EXCEPTIONS: dict[str, str] = {}

# CSS hex color literals only (3/4/6/8 digits — `#10005`-shaped record ids do
# not match). Conservative literal scan: a string id shaped exactly like a hex
# color still violates the zero-raw-hex surface rule, and the verdict is
# "zero", so any hit is a finding.
HEX_RE = re.compile(
    r"(?<![\w-])#(?:[0-9a-fA-F]{8}|[0-9a-fA-F]{6}|[0-9a-fA-F]{4}|[0-9a-fA-F]{3})(?![\w-])"
)
CUSTOM_PROP_RE = re.compile(r"(--[\w-]+)\s*:\s*([^;}]+)")
VAR_REF_RE = re.compile(r"var\((--vy-[\w-]+)\)")
GEN_NAME_RE = re.compile(r"(--vy-[\w-]+)\s*:")
THEME_PREFIXES = ("theme.light.", "theme.dark.")

# z-index lint (check 4)
ZINDEX_DECL_RE = re.compile(r"z-index\s*:", re.IGNORECASE)
ANY_VAR_RE = re.compile(r"var\((--[\w-]+)\)")
LADDER_REF_RE = re.compile(r"var\(--vy-zindex-[\w-]+\)|\bauto\b")
IDENT_RE = re.compile(r"[$A-Za-z_][\w$]*")
RESIDUE_STRIP_RE = re.compile(r"[\s?:'\"${},()!+=.<>&|;\[\]]")
# Class-surface lint (check 5) — the hex/ladder laws through Tailwind class
# names. `z-<n>` utilities carry raw ladder numbers; default-palette color
# utilities carry raw palette values. Opacity modifiers (`ring-gray-900/10`)
# are part of the class and ride along in the finding.
TAILWIND_Z_RE = re.compile(r"(?<![\w-])z-(?:0|[1-9][0-9]*)(?![\w-])")
PALETTE_COLOR_RE = re.compile(
    r"(?<![\w-])(?:bg|text|border|ring|fill|stroke|from|to|via|divide|outline"
    r"|accent|caret|decoration|shadow|placeholder|underline)(?:-(?:t|r|b|l|x|y))?-"
    r"(?:(?:slate|gray|zinc|neutral|stone|red|orange|amber|yellow|lime|green"
    r"|emerald|teal|cyan|sky|blue|indigo|violet|purple|fuchsia|pink|rose)"
    r"-(?:50|100|200|300|400|500|600|700|800|900|950)|(?:white|black))"
    r"(?:/[0-9]{1,3})?(?![\w-])"
)


# ── Source access ───────────────────────────────────────────────────────────


def dashboard_sources(
    suffixes: tuple[str, ...] = TEXT_SUFFIXES,
    names: frozenset[str] = TEXT_FILENAMES,
) -> dict[str, list[str]]:
    """Map of repo-relative path → lines for authored dashboard sources.

    Scope is the whole ``dashboard/`` tree (``index.html`` included).
    ``styles/generated/`` is machine output and excluded here; its SSOT
    derivation is checked structurally by :func:`projection_findings`.
    """
    out: dict[str, list[str]] = {}
    for path in sorted(DASHBOARD.rglob("*")):
        if not path.is_file():
            continue
        dirs = set(path.relative_to(DASHBOARD).parts[:-1])
        if dirs & EXCLUDED_DIR_NAMES or GENERATED_DIR in path.parents:
            continue
        if path.suffix not in suffixes and path.name not in names:
            continue
        out[path.relative_to(ROOT).as_posix()] = path.read_text(encoding="utf-8").splitlines()
    return out


def style_sources() -> dict[str, list[str]]:
    """Style-bearing authored sources (``.ts``/``.js``/``.css``/``.html``).

    Custom-prop and z-index surfaces live here (inline ``style="..."`` in
    templates included).
    """
    return dashboard_sources(suffixes=STYLE_SUFFIXES)


def _apply_exceptions(findings: list[str]) -> list[str]:
    """Drop documented exceptions — loud, never silent (see :data:`EXCEPTIONS`)."""
    kept: list[str] = []
    for finding in findings:
        if any(finding.startswith(f"{key}:") for key in EXCEPTIONS):
            continue
        kept.append(finding)
    return kept


# ── Check 1 — raw hex ───────────────────────────────────────────────────────


def raw_hex_findings() -> list[str]:
    """``file:line: literals`` for every authored line holding a raw hex color."""
    findings: list[str] = []
    for rel, lines in dashboard_sources().items():
        for lineno, line in enumerate(lines, start=1):
            literals = sorted(set(HEX_RE.findall(line)))
            if literals:
                findings.append(f"{rel}:{lineno}: {' '.join(literals)}")
    return _apply_exceptions(findings)


# ── SSOT naming (mirrors scripts/design/generate_design_tokens.py) ──────────


def _ssot_leaves(tokens: dict) -> list[str]:
    """Dotted paths of every ``$value`` leaf in the token tree."""
    out: list[str] = []

    def walk(node: dict, path: str) -> None:
        for key, val in node.items():
            if key.startswith("$"):
                continue
            child = f"{path}.{key}" if path else key
            if isinstance(val, dict) and "$value" in val:
                out.append(child)
            elif isinstance(val, dict):
                walk(val, child)

    walk(tokens, "")
    return out


def var_name(path: str, prefix_drop: str | None = None) -> str:
    """The generated ``--vy-*`` name for one token path (generator naming rule)."""
    name = path
    if prefix_drop and name.startswith(prefix_drop):
        name = name[len(prefix_drop) :]
    return "--vy-" + name.replace(".", "-").replace("_", "-").lower()


def expected_token_names(tokens: dict) -> set[str]:
    """``--vy-*`` names the SSOT projects (theme.light./theme.dark. collapse)."""
    names: set[str] = set()
    for path in _ssot_leaves(tokens):
        dropped = next((p for p in THEME_PREFIXES if path.startswith(p)), None)
        names.add(var_name(path, dropped))
    return names


def generated_token_names() -> set[str]:
    """``--vy-*`` names the generated projection defines ({} when absent)."""
    if not GENERATED_CSS.is_file():
        return set()
    return set(GEN_NAME_RE.findall(GENERATED_CSS.read_text(encoding="utf-8")))


# ── Check 2 — authored custom props derive from the SSOT ────────────────────


def custom_prop_findings() -> list[str]:
    """``file:line: name = value`` for custom props that are not SSOT aliases.

    A property derives from the SSOT when its value resolves only through
    ``var(--vy-*)`` references (each of which must exist in the projection).
    A raw value — even on a ``--vy-*`` name — is a hand-maintained duplicate of
    the token system and is a finding.
    """
    names = generated_token_names()
    findings: list[str] = []
    for rel, lines in style_sources().items():
        for lineno, line in enumerate(lines, start=1):
            for name, value in CUSTOM_PROP_RE.findall(line):
                value = value.strip()
                refs = VAR_REF_RE.findall(value)
                if refs:
                    missing = sorted({r for r in refs if r not in names})
                    for ref in missing:
                        findings.append(
                            f"{rel}:{lineno}: {name} = {value} (unresolved token reference {ref})"
                        )
                    continue
                findings.append(f"{rel}:{lineno}: {name} = {value} (not an SSOT token or alias)")
    return _apply_exceptions(findings)


# ── Check 3 — the generated projection is the SSOT's ────────────────────────


def projection_findings() -> list[str]:
    """Structural drift between the SSOT and its generated CSS projection."""
    if not TOKENS_JSON.is_file():
        return [f"{TOKENS_JSON.relative_to(ROOT)}: missing design-token SSOT"]
    if not GENERATED_CSS.is_file():
        return [
            f"{GENERATED_CSS.relative_to(ROOT)}: missing generated projection — "
            "run python3 scripts/design/generate_design_tokens.py"
        ]
    text = GENERATED_CSS.read_text(encoding="utf-8")
    findings: list[str] = []
    if "GENERATED FILE" not in text or "voyant-tokens.json" not in text:
        findings.append(
            f"{GENERATED_CSS.relative_to(ROOT)}: generated-file marker or SSOT "
            "attribution missing (hand-edited projection?)"
        )
    tokens = json.loads(TOKENS_JSON.read_text(encoding="utf-8"))
    expected = expected_token_names(tokens)
    actual = generated_token_names()
    for name in sorted(expected - actual):
        findings.append(
            f"{GENERATED_CSS.relative_to(ROOT)}: missing token {name} (SSOT defines it)"
        )
    for name in sorted(actual - expected):
        findings.append(f"{GENERATED_CSS.relative_to(ROOT)}: stale token {name} (SSOT does not)")
    return findings


# ── Check 4 — raw z-index numbers ───────────────────────────────────────────


def _zindex_value(line: str, start: int) -> str:
    """The z-index value text after the declaration's ``:``.

    Walks template-literal ``${...}`` expressions and their quoted strings so
    a raw number inside a ternary is seen instead of hiding behind a quote.
    The value ends at the next ``;`` (CSS declaration), a closing quote, or
    the end of the line.
    """
    i, depth, quote = start, 0, ""
    while i < len(line):
        ch = line[i]
        if quote:
            if ch == "\\":
                i += 2
                continue
            if ch == quote:
                quote = ""
            i += 1
            continue
        if depth == 0:
            if ch in ";\n\"'`":
                break
            if ch == "$" and i + 1 < len(line) and line[i + 1] == "{":
                depth, i = 1, i + 2
                continue
            i += 1
            continue
        if ch in "'\"`":
            quote = ch
        elif ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
        i += 1
    return line[start:i]


def zindex_findings() -> list[str]:
    """``file:line: value`` for every raw z-index number in dashboard sources.

    A stacking value is legal only as ``auto`` or a ladder rung
    ``var(--vy-zindex-*)`` whose name the SSOT projects (check 3 keeps the
    projection honest). Anything else — a bare number, a number inside a
    template ternary, a reference to a non-ladder or nonexistent token — is
    hand-rolled stacking order and is a finding. Only the SSOT and the
    generator may hold numbers.
    """
    names = generated_token_names()
    findings: list[str] = []
    for rel, lines in style_sources().items():
        for lineno, line in enumerate(lines, start=1):
            for match in ZINDEX_DECL_RE.finditer(line):
                value = _zindex_value(line, match.end())
                bad_refs = sorted(
                    {
                        ref
                        for ref in ANY_VAR_RE.findall(value)
                        if not ref.startswith("--vy-zindex-") or ref not in names
                    }
                )
                if bad_refs:
                    findings.append(
                        f"{rel}:{lineno}: z-index:{value} (not an SSOT ladder rung: "
                        f"{', '.join(bad_refs)})"
                    )
                    continue
                residue = LADDER_REF_RE.sub("", value)
                residue = IDENT_RE.sub("", residue)
                residue = RESIDUE_STRIP_RE.sub("", residue)
                if residue:
                    findings.append(
                        f"{rel}:{lineno}: z-index:{value} "
                        "(raw value — use auto or a --vy-zindex-* ladder rung)"
                    )
    return _apply_exceptions(findings)


def class_surface_findings() -> list[str]:
    """``file:line: class`` for raw ladder/palette values carried in class names.

    The class-surface twin of checks 1 and 4: ``z-<n>`` utilities smuggle raw
    ladder numbers past the ``z-index:`` lint, and Tailwind default-palette
    color utilities smuggle raw palette values past the hex lint. Both are
    findings under the same authored-sources scope (``style_sources()`` —
    class surfaces live in templates and markup). Token classes from the
    ``--vy-*`` projection and neutral keywords (``z-auto``/``bg-transparent``)
    are not findings — see the module docstring for the tight rule.
    """
    findings: list[str] = []
    for rel, lines in style_sources().items():
        for lineno, line in enumerate(lines, start=1):
            for match in TAILWIND_Z_RE.finditer(line):
                findings.append(
                    f"{rel}:{lineno}: {match.group(0)} "
                    "(raw ladder number in a class name — use z-index: var(--vy-zindex-*))"
                )
            for match in PALETTE_COLOR_RE.finditer(line):
                findings.append(
                    f"{rel}:{lineno}: {match.group(0)} "
                    "(raw default-palette color in a class name — use the --vy-* token classes)"
                )
    return _apply_exceptions(findings)


# ── Measurement + report ────────────────────────────────────────────────────


def all_findings() -> list[str]:
    """Every violation, in check order (empty list = gate green)."""
    return (
        raw_hex_findings()
        + custom_prop_findings()
        + projection_findings()
        + zindex_findings()
        + class_surface_findings()
    )


def measure() -> dict:
    """Ground-truth counts measured from the tree (report + runner summary).

    ``raw hex occurrences`` counts every literal use; the file:line listing
    shows each distinct literal once per line.
    """
    hex_lines = raw_hex_findings()
    uses = sum(
        len(HEX_RE.findall(line)) for lines in dashboard_sources().values() for line in lines
    )
    props = sum(
        len(CUSTOM_PROP_RE.findall(line)) for lines in style_sources().values() for line in lines
    )
    ssot = (
        expected_token_names(json.loads(TOKENS_JSON.read_text(encoding="utf-8")))
        if TOKENS_JSON.is_file()
        else set()
    )
    return {
        "raw hex occurrences": uses,
        "raw hex lines": len(hex_lines),
        "authored custom props": props,
        "non-SSOT custom props": len(custom_prop_findings()),
        "SSOT token names": len(ssot),
        "generated token names": len(generated_token_names()),
        "raw z-index findings": len(zindex_findings()),
        "class-surface findings": len(class_surface_findings()),
        "documented exceptions": len(EXCEPTIONS),
    }


def main() -> int:
    raw = raw_hex_findings()
    props = custom_prop_findings()
    projection = projection_findings()
    zindex = zindex_findings()

    logger.info("Design-token ground truth (measured from dashboard/)")
    logger.info("─" * 60)
    for key, value in measure().items():
        logger.info("  %-24s %s", key, value)

    if raw:
        logger.info("")
        logger.info("Raw hex literals (file:line: distinct literals per line)")
        logger.info("─" * 60)
        for finding in raw:
            logger.info("  %s", finding)
    if props:
        logger.info("")
        logger.info("Non-SSOT custom properties (file:line: name = value)")
        logger.info("─" * 60)
        for finding in props:
            logger.info("  %s", finding)
    if projection:
        logger.info("")
        logger.info("Projection drift (generated tokens.css vs SSOT)")
        logger.info("─" * 60)
        for finding in projection:
            logger.info("  %s", finding)
    if zindex:
        logger.info("")
        logger.info("Raw z-index values (file:line: value — use the --vy-zindex-* ladder)")
        logger.info("─" * 60)
        for finding in zindex:
            logger.info("  %s", finding)
    if EXCEPTIONS:
        logger.info("")
        logger.info("Documented exceptions (loud, never silent)")
        logger.info("─" * 60)
        for key, reason in sorted(EXCEPTIONS.items()):
            logger.info("  %s — %s", key, reason)

    surfaces = class_surface_findings()
    if surfaces:
        logger.info("")
        logger.info(
            "Class-surface findings (file:line: class — z-<n> utilities and "
            "default-palette color utilities)"
        )
        logger.info("─" * 60)
        for finding in surfaces:
            logger.info("  %s", finding)

    failures = len(raw) + len(props) + len(projection) + len(zindex) + len(surfaces)
    if failures:
        logger.info("")
        logger.error(
            "FAIL: %d finding line(s) — %d raw-hex line(s), %d non-SSOT prop(s), "
            "%d projection drift, %d raw z-index, %d class-surface — theme work "
            "must land before this gate goes green",
            failures,
            len(raw),
            len(props),
            len(projection),
            len(zindex),
            len(surfaces),
        )
        return 1

    logger.info("")
    logger.info(
        "OK: zero raw hex, every custom property an SSOT token or alias, "
        "projection in sync, zero raw z-index, zero class-surface findings"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
