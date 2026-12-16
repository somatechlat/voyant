#!/usr/bin/env python3
"""Generate design-token artifacts from the single source of truth.

Source:  docs/design/tokens/voyant-tokens.json  (W3C Design Tokens / DTCG)
Outputs: dashboard/src/styles/generated/tokens.css
         dashboard/src/styles/generated/tokens.ts

The generated files are build artifacts. Never hand-edit them: change the
JSON and re-run this script. ``scripts/verification/check_design_tokens.py``
fails the build when the committed artifacts drift from the JSON.

Usage:
    python3 scripts/design/generate_design_tokens.py           # write artifacts
    python3 scripts/design/generate_design_tokens.py --check   # exit 1 on drift
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parent.parent.parent
TOKENS_JSON = REPO / "docs" / "design" / "tokens" / "voyant-tokens.json"
OUT_CSS = REPO / "dashboard" / "src" / "styles" / "generated" / "tokens.css"
OUT_TS = REPO / "dashboard" / "src" / "styles" / "generated" / "tokens.ts"

HEADER = (
    "// GENERATED FILE — do not edit.\n"
    "// Source of truth: docs/design/tokens/voyant-tokens.json\n"
    "// Regenerate:     python3 scripts/design/generate_design_tokens.py\n"
    "// Drift gate:     python3 scripts/verification/check_design_tokens.py\n"
)
HEADER_CSS = (
    "/* GENERATED FILE — do not edit.\n"
    " * Source of truth: docs/design/tokens/voyant-tokens.json\n"
    " * Regenerate:     python3 scripts/design/generate_design_tokens.py\n"
    " * Drift gate:     python3 scripts/verification/check_design_tokens.py\n"
    " */\n"
)

REF_RE = re.compile(r"^\{([\w.\-]+)\}$")


def load_tokens() -> dict[str, Any]:
    with TOKENS_JSON.open(encoding="utf-8") as handle:
        return json.load(handle)


def collect_leaves(
    node: Any, path: str, out: dict[str, Any], group_types: list[str]
) -> None:
    """Walk the token tree; out maps dotted path -> {value, type}."""
    if not isinstance(node, dict):
        return
    declared = node.get("$type")
    if declared:
        group_types.append(declared)
    for key, val in node.items():
        if key.startswith("$"):
            continue
        child_path = f"{path}.{key}" if path else key
        if isinstance(val, dict) and "$value" in val:
            out[child_path] = {
                "value": val["$value"],
                "type": val.get("$type", group_types[-1] if group_types else "other"),
            }
        elif isinstance(val, dict):
            collect_leaves(val, child_path, out, group_types)
    if declared:
        group_types.pop()


def resolve(value: Any, kind: str | None, leaves: dict[str, Any], depth: int = 0) -> Any:
    """Resolve {a.b.c} references and normalize values to CSS/TS literals."""
    if depth > 12:
        raise RuntimeError("token reference cycle")
    if isinstance(value, str):
        match = REF_RE.match(value.strip())
        if match:
            target = match.group(1)
            if target not in leaves:
                raise KeyError(f"unknown token reference: {target}")
            ref = leaves[target]
            return resolve(ref["value"], ref["type"], leaves, depth + 1)
        return value
    if isinstance(value, list):
        return ", ".join(str(v) for v in value)
    return value


def css_literal(value: Any, kind: str | None) -> str:
    if kind == "shadow" and isinstance(value, dict):
        color = value.get("color", "#00000000")
        offset_x = value.get("offsetX", "0px")
        offset_y = value.get("offsetY", "0px")
        blur = value.get("blur", "0px")
        spread = value.get("spread", "0px")
        return f"{offset_x} {offset_y} {blur} {spread} {color}"
    if kind == "cubicBezier" and isinstance(value, list):
        return f"cubic-bezier({', '.join(str(v) for v in value)})"
    return str(value)


def ts_literal(value: Any, kind: str | None) -> str:
    if kind == "shadow" and isinstance(value, dict):
        inner = ", ".join(f"{k}: {json.dumps(v)}" for k, v in value.items())
        return f"{{ {inner} }}"
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, float)):
        return str(value)
    return json.dumps(str(value))


def var_name(path: str, prefix_drop: str | None = None) -> str:
    name = path
    if prefix_drop and name.startswith(prefix_drop):
        name = name[len(prefix_drop) :]
    return "--vy-" + name.replace(".", "-").replace("_", "-").lower()


def build_css(leaves: dict[str, Any]) -> str:
    """Emit raw ramps once, then the light/dark semantic themes."""
    lines = [HEADER_CSS, ":root {"]
    # Raw palette + non-theme groups: direct vars.
    for path in sorted(leaves):
        if path.startswith("theme."):
            continue
        entry = leaves[path]
        resolved = resolve(entry["value"], entry["type"], leaves)
        lines.append(f"  {var_name(path)}: {css_literal(resolved, entry['type'])};")
    lines.append("}")
    # Light theme: canonical names without the theme.light prefix.
    for theme_name, selector in (("light", ":root"), ("dark", '[data-theme="dark"]')):
        lines.append("")
        if theme_name == "dark":
            lines.append(f"{selector} {{")
        for path in sorted(leaves):
            if not path.startswith(f"theme.{theme_name}."):
                continue
            entry = leaves[path]
            resolved = resolve(entry["value"], entry["type"], leaves)
            name = var_name(path, prefix_drop=f"theme.{theme_name}.")
            lines.append(f"  {name}: {css_literal(resolved, entry['type'])};")
        lines.append("}")
    lines.append("")
    lines.append("/* Motion + a11y posture: reduced motion collapses durations. */")
    lines.append('@media (prefers-reduced-motion: reduce) {')
    lines.append("  :root {")
    for path in sorted(leaves):
        if path.startswith("motion.duration."):
            lines.append(f"    {var_name(path)}: 0ms;")
    lines.append("  }")
    lines.append("}")
    lines.append("")
    return "\n".join(lines)


def _ts_node(path: str, leaves: dict[str, Any], indent: int) -> list[str]:
    """Emit a nested TS object literal for the subtree at path."""
    prefix = path + "." if path else ""
    children: dict[str, dict[str, Any]] = {}
    for leaf_path, entry in leaves.items():
        if not leaf_path.startswith(prefix):
            continue
        rest = leaf_path[len(prefix) :]
        if "." not in rest:
            children[rest] = {"leaf": entry}
        else:
            head = rest.split(".", 1)[0]
            children.setdefault(head, {})
    lines: list[str] = []
    pad = "  " * indent
    for key in sorted(children):
        node = children[key]
        if "leaf" in node:
            entry = node["leaf"]
            resolved = resolve(entry["value"], entry["type"], leaves)
            lines.append(f"{pad}{json.dumps(key)}: {ts_literal(resolved, entry['type'])},")
        else:
            lines.append(f"{pad}{json.dumps(key)}: {{")
            lines.extend(_ts_node(prefix + key, leaves, indent + 1))
            lines.append(f"{pad}}},")
    return lines


def build_ts(leaves: dict[str, Any]) -> str:
    lines = [HEADER, "export const tokens = {"]
    lines.extend(_ts_node("", leaves, 1))
    lines.append("} as const;")
    lines.append("")
    lines.append("export type Tokens = typeof tokens;")
    lines.append("")
    return "\n".join(lines)


def build_all() -> dict[Path, str]:
    raw = load_tokens()
    leaves: dict[str, Any] = {}
    collect_leaves(raw, "", leaves, [])
    return {OUT_CSS: build_css(leaves), OUT_TS: build_ts(leaves)}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check", action="store_true", help="exit 1 if committed artifacts drift"
    )
    args = parser.parse_args()
    outputs = build_all()
    drift = []
    for path, content in outputs.items():
        if args.check:
            committed = path.read_text(encoding="utf-8") if path.exists() else ""
            if committed != content:
                drift.append(path)
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
            print(f"wrote {path.relative_to(REPO)}")
    if drift:
        for path in drift:
            print(f"DRIFT: {path.relative_to(REPO)} is not regenerated from tokens JSON")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
