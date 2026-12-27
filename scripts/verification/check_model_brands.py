"""check_model_brands — D-02 model-brand string sweep gate (AC-19-012).

Product surfaces never name a model brand (VOY-UIUX-D-02 · RFP-NF-005): the
LLM-dependent copy reads the neutral label ``LLM (configurable, System
Settings)`` and governed config ids are operator data, not product content.
This gate is the CI measurement authority for that law and fails the build
(exit 1) on any hit.

Two scopes are swept:

  1. ``dashboard/src`` — every authored dashboard source (.ts/.tsx/.js/.css/
     .html). The generated token projection and the dependency/build trees are
     not authored product copy and are excluded.
  2. product API response modules — ``apps/**/api*.py``, ``apps/**/*_api.py``
     and ``apps/**/serializers*.py`` (the REST response surface). Runtime
     response payloads are swept on the real stack by the bound test nodes
     (``tests/ac_registry/test_ac19_model_brands.py``).

There is no silent exemption list: a hit is a finding, listed ``file:line``.

Run (from the repo root):  python3 scripts/verification/check_model_brands.py
Exit codes: 0 no findings · 1 findings listed
"""

from __future__ import annotations

import logging
import re
import sys
from pathlib import Path

logging.basicConfig(level=logging.INFO, format="{message}", style="{")
logger = logging.getLogger("check_model_brands")

ROOT = Path(__file__).resolve().parents[2]

#: The model-brand names swept (same vocabulary as the bound response tests).
BRAND_RE = re.compile(
    r"openai|anthropic|claude|gemini|mistral|llama|deepseek|qwen|groq|grok"
    r"|gpt-[0-9o]|whisper|dall-?e|midjourney|perplexity|cohere|command-r"
    r"|sonnet|haiku|glm-[0-9]|kimi|minimax|phi-[0-9]|mimo|xiaomi",
    re.IGNORECASE,
)

DASHBOARD_SRC = Path("dashboard") / "src"
DASHBOARD_SUFFIXES = (".ts", ".tsx", ".js", ".css", ".html")
# Machine/dependency trees — not authored sources.
EXCLUDED_DIR_NAMES = {"node_modules", "dist", "test-results", "__pycache__", ".git", "generated"}


def _iter_dashboard_sources(root: Path):
    src = root / DASHBOARD_SRC
    if not src.is_dir():
        return
    for path in sorted(src.rglob("*")):
        if not path.is_file() or path.suffix not in DASHBOARD_SUFFIXES:
            continue
        if EXCLUDED_DIR_NAMES & set(path.relative_to(root).parts):
            continue
        yield path


def _is_api_module(name: str) -> bool:
    return (
        name.startswith("api")
        or name.endswith("_api.py")
        or name.startswith("serializ")
        and name.endswith(".py")
    )


def _iter_api_modules(root: Path):
    apps = root / "apps"
    if not apps.is_dir():
        return
    for path in sorted(apps.rglob("*.py")):
        if EXCLUDED_DIR_NAMES & set(path.relative_to(root).parts) or "migrations" in path.parts:
            continue
        if _is_api_module(path.name):
            yield path


def _scan(root: Path, paths) -> list[str]:
    findings: list[str] = []
    for path in paths:
        rel = path.relative_to(root)
        for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
            match = BRAND_RE.search(line)
            if match:
                findings.append(f"{rel}:{lineno}: model-brand string {match.group(0)!r}")
    return findings


def all_findings(root: Path | None = None) -> list[str]:
    """Every D-02 model-brand finding under ``root`` (empty list = green)."""
    base = root or ROOT
    return _scan(base, _iter_dashboard_sources(base)) + _scan(base, _iter_api_modules(base))


def main() -> int:
    findings = all_findings()
    if findings:
        logger.error("FAIL D-02 model-brand sweep — %d finding(s):", len(findings))
        for finding in findings:
            logger.error("  %s", finding)
        return 1
    logger.info("OK D-02 model-brand sweep — zero brand strings in dashboard/src and API modules")
    return 0


if __name__ == "__main__":
    sys.exit(main())
