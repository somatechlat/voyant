"""
Verification Script for Dependency Pin Hygiene

Law (recorded 2026-12-16, after four silent gate breakages): every third-party
dependency whose drift can break a build gate, a test lane, or a runtime API
contract MUST carry a BOUNDED range (``>=floor,<ceiling``) in
``requirements.txt`` — never a bare floor. CI tooling must install FROM
``requirements.txt``, never bare ``pip install <tool>``.

Why this exists — four breakages, one disease:
1. ``pip install ruff`` unpinned in CI -> the format gate re-renders the whole
    tree every ruff release (428 files red on a clean checkout).
2. ``django-ninja>=1.1.0`` floor-only -> 1.6 removed ``Router.api`` /
    ``NinjaAPI._registry`` internals the code assumed -> 440 tests errored.
3. numpy unpinned (transitive) + ``pyarrow>=14`` -> NumPy 2.x against a
    pyarrow built for 1.x -> sklearn unimportable -> 9 reds.
4. ``docker>=7.0.0`` floor-only was fine, but the call site used the removed
    ``cpus=`` kwarg -> 5 reds at runtime.

This gate fails when a monitored dependency is unbounded or when a workflow
installs a gated tool without a pin. Exit 0 = healthy, 1 = violation.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REQUIREMENTS = ROOT / "requirements.txt"
WORKFLOWS = ROOT / ".github" / "workflows"

# Dependencies whose drift has broken (or can break) a gate, a test lane, or a
# runtime API contract. Each MUST be bounded on both sides in requirements.txt.
BOUNDED_REQUIRED = [
    "Django",
    "django-ninja",
    "docker",
    "numpy",
    "pandas",
    "pyarrow",
    "scikit-learn",
    "duckdb",
    "pytest",
    "pytest-asyncio",
    "pytest-cov",
    "pytest-django",
    "pytest-env",
    "ruff",
    "mcp",
]

# Tools that act as CI gates: a bare `pip install <tool>` in a workflow is a
# violation because the gate version then floats independently of the repo.
GATED_TOOLS = [
    "ruff",
    "black",
    "mypy",
    "pyright",
    "pytest",
    "pytest-asyncio",
    "pytest-cov",
    "pytest-django",
    "pytest-env",
]

REQ_LINE = re.compile(r"^\s*([A-Za-z0-9_.\-]+)\s*(\[[^\]]*\])?\s*(.*?)\s*$")
PIN_FLOOR = re.compile(r">=\s*\d")
PIN_CEIL = re.compile(r"[<,]=?\s*\d|~=")
PIN_EXACT = re.compile(r"==\s*\d")


def requirement_index() -> dict[str, str]:
    """Map lowercase requirement name -> its version spec string."""
    index: dict[str, str] = {}
    for raw in REQUIREMENTS.read_text(encoding="utf-8").splitlines():
        line = raw.split("#", 1)[0].strip()
        if not line or line.startswith("-"):
            continue
        match = REQ_LINE.match(line)
        if match:
            index[match.group(1).lower().replace("_", "-")] = match.group(3)
    return index


def check_bounded(index: dict[str, str]) -> list[str]:
    violations = []
    for name in BOUNDED_REQUIRED:
        key = name.lower().replace("_", "-")
        spec = index.get(key)
        if spec is None:
            violations.append(f"missing: {name} is absent from requirements.txt")
            continue
        has_floor = bool(PIN_FLOOR.search(spec))
        has_ceiling = bool(PIN_CEIL.search(spec))
        exact = bool(PIN_EXACT.search(spec))
        if not (exact or (has_floor and has_ceiling)):
            violations.append(
                f"unbounded: {name}{spec!r} needs '==exact' or BOTH '>=floor' and '<ceiling'"
            )
    return violations


def check_workflows() -> list[str]:
    violations = []
    if not WORKFLOWS.is_dir():
        return violations
    bare_install = re.compile(r"pip(?:3)?\s+install\s+([^|<>]*?)($|\s*&&|\s*$)")
    for wf in sorted(WORKFLOWS.glob("*.yml")) + sorted(WORKFLOWS.glob("*.yaml")):
        for lineno, raw in enumerate(wf.read_text(encoding="utf-8").splitlines(), 1):
            for match in bare_install.finditer(raw):
                packages = match.group(1)
                if "-r" in packages or "-c" in packages or "requirements" in packages:
                    continue
                for tool in GATED_TOOLS:
                    if (
                        re.search(rf"\b{re.escape(tool)}\b", packages)
                        and "<" not in packages.split(tool)[1][:12]
                    ):
                        violations.append(
                            f"{wf.name}:{lineno}: bare `pip install {tool}` — "
                            f"install it from requirements.txt (pinned) instead"
                        )
    return violations


def main() -> int:
    if not REQUIREMENTS.is_file():
        print("FAIL: requirements.txt not found")
        return 1
    index = requirement_index()
    violations = check_bounded(index) + check_workflows()
    if violations:
        print("Dependency pin hygiene: FAIL")
        for item in violations:
            print(f"  - {item}")
        print(f"({len(violations)} violation(s))")
        return 1
    print(f"Dependency pin hygiene: OK ({len(BOUNDED_REQUIRED)} bounded deps, workflows pinned)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
