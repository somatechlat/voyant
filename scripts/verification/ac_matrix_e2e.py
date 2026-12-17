"""Playwright measurement lane for ``dashboard/e2e`` nodes in the AC matrix.

Node-id form (spec-title granularity, the run_ac_matrix registry contract):

    dashboard/e2e/<file>.spec.ts::<describe title> › <test title>

The lane resolves a node id against Playwright's own inventory (``npx
playwright test --list`` — titles are ground truth, never typed from memory)
and measures the bound nodes with one JSON-reporter run per spec file,
mapping each spec's title path to its outcome:

    expected → pass · unexpected → fail · skipped → skip

A lane-level failure (no Node/npx, no browsers, Playwright abort) is
``aborted=True``: the measurement is incomplete and run_ac_matrix must not
write statuses (same contract as a pytest abort). A single unexpected test
is a real red, never infra noise.

Run from ``dashboard/`` (where ``playwright.config.ts`` lives); ``npx
playwright test`` resolves the local ``@playwright/test`` install.
"""

from __future__ import annotations

import json
import logging
import subprocess
from pathlib import Path

logger = logging.getLogger("run_ac_matrix")

E2E_PREFIX = "dashboard/e2e/"
_DASHBOARD = Path(__file__).resolve().parents[2] / "dashboard"
_TITLE_SEP = " › "


def _list_titles() -> tuple[dict[str, set[str]] | None, str]:
    """Playwright's inventory: ``{spec file rel-path: {title path, …}}``.

    Returns ``(None, reason)`` when the inventory itself cannot be produced —
    the caller treats that as an aborted measurement, never as absent nodes.
    """
    try:
        proc = subprocess.run(
            ["npx", "playwright", "test", "--list"],
            cwd=_DASHBOARD,
            capture_output=True,
            text=True,
            timeout=300,
        )
    except (OSError, subprocess.SubprocessError) as exc:  # pragma: no cover - env
        return None, f"playwright --list failed to run: {exc}"
    if proc.returncode != 0:
        return None, f"playwright --list exited {proc.returncode}: {proc.stderr[-400:]}"
    inventory: dict[str, set[str]] = {}
    for line in proc.stdout.splitlines():
        line = line.strip()
        # "  [chromium] › e2e/file.spec.ts:12:5 › describe › title"
        if not line.startswith("["):
            continue
        parts = line.split(_TITLE_SEP)
        if len(parts) < 3:
            continue
        file_part = parts[1].split(":", 2)[0]  # e2e/file.spec.ts:12:5 → e2e/file.spec.ts
        if not file_part.endswith(".spec.ts"):
            continue
        inventory.setdefault(f"{E2E_PREFIX}{file_part}", set()).add(
            _TITLE_SEP.join(parts[2:])
        )
    return inventory, ""


def resolve(nodeid: str) -> bool:
    """True when the node id names a Playwright test in the tree (title path)."""
    path_str, sep, title_path = nodeid.partition("::")
    if not sep or not path_str.startswith(E2E_PREFIX):
        return False
    if not (Path(__file__).resolve().parents[2] / path_str).is_file():
        return False
    inventory, _reason = _list_titles()
    if inventory is None:
        # Inventory unavailable: cannot prove the node is absent — resolve it
        # and let measure() abort loudly rather than misreport the row.
        return True
    return title_path in inventory.get(path_str, set())


def _title_path_of(spec: dict, prefix: tuple[str, ...]) -> list[tuple[tuple[str, ...], dict]]:
    """Every (title path, spec) pair under one JSON-report suite, recursively."""
    out: list[tuple[tuple[str, ...], dict]] = []
    for sub in spec.get("suites", []):
        out.extend(_title_path_of(sub, prefix + (sub.get("title", ""),)))
    for leaf in spec.get("specs", []):
        out.append((prefix + (leaf.get("title", ""),), leaf))
    return out


def measure(node_ids: list[str]) -> tuple[dict[str, tuple[str, str]], list[str], bool]:
    """Measure the bound e2e nodes; ``(outcomes, integrity, aborted)``.

    Outcomes use run_ac_matrix's kinds: ``pass`` / ``fail`` / ``skip`` with the
    failure text as reason. Unresolved ids are left OUT of the result (the
    runner's ``ac_status`` reports them ``not-implemented`` exactly like an
    absent pytest node) unless the lane itself aborts.
    """
    integrity: list[str] = []
    outcomes: dict[str, tuple[str, str]] = {}
    wanted = {n for n in node_ids if n.startswith(E2E_PREFIX)}
    if not wanted:
        return outcomes, integrity, False

    inventory, reason = _list_titles()
    if inventory is None:
        logger.error("e2e lane aborted: %s", reason)
        return {}, integrity, True

    by_file: dict[str, list[str]] = {}
    for node in sorted(wanted):
        path_str, _, title_path = node.partition("::")
        if title_path not in inventory.get(path_str, set()):
            logger.warning("e2e node not resolvable (registered but absent): %s", node)
            continue
        by_file.setdefault(path_str, []).append(node)

    for path_str, nodes in sorted(by_file.items()):
        spec_rel = path_str[len("dashboard/") :]  # e2e/<file>.spec.ts
        try:
            proc = subprocess.run(
                ["npx", "playwright", "test", spec_rel, "--reporter=json"],
                cwd=_DASHBOARD,
                capture_output=True,
                text=True,
                timeout=900,
            )
        except (OSError, subprocess.SubprocessError) as exc:  # pragma: no cover
            logger.error("e2e lane aborted: %s: %s", spec_rel, exc)
            return {}, integrity, True
        raw = proc.stdout
        start = raw.find("{")
        if start < 0:
            logger.error(
                "e2e lane aborted: %s produced no JSON report (exit %s): %s",
                spec_rel,
                proc.returncode,
                raw[-400:] or proc.stderr[-400:],
            )
            return {}, integrity, True
        try:
            report = json.loads(raw[start:])
        except json.JSONDecodeError as exc:
            logger.error("e2e lane aborted: %s report unparseable: %s", spec_rel, exc)
            return {}, integrity, True

        measured: dict[str, tuple[str, str]] = {}
        for suite in report.get("suites", []):
            # The JSON report nests project/file suite titles above the
            # describe chain that `--list` prints; walk from the root with an
            # empty prefix and match on the title-path suffix below.
            for title_parts, leaf in _title_path_of(suite, ()):
                title_path = _TITLE_SEP.join(p for p in title_parts if p)
                for test in leaf.get("tests", []):
                    results = test.get("results") or [{}]
                    last = results[-1]
                    status = last.get("status", "unknown")
                    if status in ("passed", "expected"):
                        measured[title_path] = ("pass", "")
                    elif status in ("skipped",):
                        measured[title_path] = ("skip", str(last.get("message", "")))
                    else:
                        message = str(last.get("error", {}).get("message", "") or status)
                        measured[title_path] = ("fail", message)

        def find(title_path: str) -> tuple[str, str] | None:
            if title_path in measured:
                return measured[title_path]
            for key, value in measured.items():
                if key.endswith(_TITLE_SEP + title_path) or key.endswith(title_path):
                    return value
            return None

        for node in nodes:
            _, _, title_path = node.partition("::")
            outcome = find(title_path)
            if outcome is None:
                # Registered + resolved but never reported: same integrity
                # class as a pytest node that produced no report.
                integrity.append(f"{node}: e2e node produced no report")
                outcomes[node] = ("fail", "e2e node produced no report")
            else:
                outcomes[node] = outcome
    return outcomes, integrity, False
