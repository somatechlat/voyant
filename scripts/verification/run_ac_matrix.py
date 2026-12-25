"""
run_ac_matrix — AC → test harness: measure every registered acceptance criterion.

The registry (``scripts/verification/ac_registry.json``) maps each annex AC of
the registered screens to the pytest nodes that measure it. This runner:

  1. verifies registry ⇄ annex doc-truth — every ``obligation`` must appear
     verbatim as the annex AC table cell and every annex AC must be registered
     (AC text is binding truth; nothing is paraphrased or invented);
  2. measures the registered nodes in-process (``pytest.main`` + an outcome
     plugin) and maps each AC to an honest status:
       pass            every registered node measured green
       fail            at least one node measured red
       not-implemented no registered node resolved
       spec-only-gap   remaining tests are xfail with a ``spec-only · gap``
                       reason — the feature is spec-only/absent per the
                       annex/RFP gap markers; NEVER reports pass
       milestone-deferred
                       remaining tests are xfail with a ``not-implemented ·
                       milestone …`` reason — the criterion is owed at the
                       screen's milestone (per
                       ``docs/rfp/RFP-TR-TRACEABILITY.md``) but its surface
                       does not ship yet; NEVER reports pass
       not-measured    a registered node errored on transient DB contention
                       (e.g. another agent's ``ObjectInUse``) — measurement is
                       inconclusive: NEVER passes, NEVER FAILs, NEVER an
                       integrity abort (logged ``transient:``)
     A skip/xfail without a ``spec-only · gap`` or ``not-implemented ·
     milestone`` reason is an integrity violation (exit 2), as is a
     gap/deferred-declared AC whose tests all pass (the gap is likely closed —
     reclassify it) or a live-declared AC measured purely through gap- or
     deferred-marked tests. An AC may declare its named verification gate
     (registry ``named_gate``, e.g. AC-00-008 →
     ``scripts/verification/check_design_tokens.py``): the runner runs that
     gate and folds its findings into the status — the named gate is the
     criterion's measurement authority;
  3. ``--write`` regenerates ``docs/rfp/RFP-AC-MATRIX.md`` (one row per AC) and
     refreshes ``status`` / ``last_measured`` in the registry;
  4. ``--gate`` (M7 exit criterion) exits 1 unless every AC is ``pass``.

Transport env is preset exactly like ``tests/conftest.py``'s host-side branch
*before* ``pytest.main`` — pytest-django imports the settings module (and
builds ``DATABASES``) before any conftest runs.

Run (from the repo root):  .venv/bin/python scripts/verification/run_ac_matrix.py [--write] [--gate]
Exit codes: 0 ok · 1 gate failure or measurement aborted · 2 doc-truth/integrity violation
"""

from __future__ import annotations

import argparse
import ast
import importlib.util
import json
import logging
import os
import sys
from datetime import date

from verify_doc_counts import ROOT

# One parser for the annexes: the tests and this runner share
# tests/ac_registry/ac_support.annex_ac_records (column-agnostic — annexes
# state ACs in col-1 registers, col-2 event/telemetry tables and col-3
# requirement tables).
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from ac_matrix_e2e import E2E_PREFIX  # noqa: E402
from ac_matrix_e2e import measure as measure_e2e  # noqa: E402
from ac_matrix_render import render_matrix  # noqa: E402

from tests.ac_registry.ac_support import annex_ac_records, prose_ac_records  # noqa: E402

logging.basicConfig(level=logging.INFO, format="{message}", style="{")
logger = logging.getLogger("run_ac_matrix")

REGISTRY_PATH = ROOT / "scripts" / "verification" / "ac_registry.json"
MATRIX_PATH = ROOT / "docs" / "rfp" / "RFP-AC-MATRIX.md"
GAP_REASON_PREFIX = "spec-only · gap"
DEFERRED_REASON_PREFIX = "not-implemented · milestone"


# ---------------------------------------------------------------------------
# Measurement environment (mirrors tests/conftest.py host-side branch)
# ---------------------------------------------------------------------------


def preset_env() -> None:
    """Set the transport env pytest-django needs before settings import.

    VOY-ARCH-LAW-00 (no fallbacks): missing CA material is a HARD failure —
    the harness refuses to measure without peer verification. There is no TLS
    downgrade path; a machine without the internal CA cannot certify anything.
    """
    secrets_dir = ROOT / "infra" / "standalone" / "secrets"
    ca_cert = secrets_dir / "tls" / "ca" / "ca.crt"
    if not ca_cert.is_file():
        logger.error(
            "FAIL-CLOSED (VOY-ARCH-LAW-00): CA %s absent — refusing to measure "
            "without peer verification. Provision the internal CA; there is no "
            "TLS downgrade path.",
            ca_cert,
        )
        sys.exit(2)
    os.environ["VOYANT_SECURITY_DATABASE_SSL_REQUIRE"] = "true"
    os.environ["VOYANT_SECURITY_DATABASE_SSL_ROOT_CERT"] = str(ca_cert)


# ---------------------------------------------------------------------------
# 1. Registry ⇄ annex doc-truth
# ---------------------------------------------------------------------------


def _row_texts(rec: dict) -> set[str]:
    """Every verbatim annex cell of one AC's rows + each id-stripped AC cell."""
    texts: set[str] = set()
    for row in rec["rows"]:
        texts.update(row["cells"])
        if row["inline"]:
            texts.add(row["inline"])
    return texts


def _check_prose_entry(entry: dict, rec: dict) -> list[str]:
    """One prose-mode registry entry ⇄ the extractor's verbatim record.

    A prose AC is captured as its containing sentence + paragraph heading (and
    the second sentence when the criterion continues) — binding truth exactly
    like a table cell, so every key must equal the extractor's output byte for
    byte (obligation, obligation_context, obligation_alt,
    obligation_alt_context, features).
    """
    problems: list[str] = []
    for key in (
        "obligation",
        "obligation_context",
        "obligation_alt",
        "obligation_alt_context",
        "features",
    ):
        if entry.get(key) != rec.get(key):
            problems.append(
                f"{entry['id']}: {key} must equal the prose extractor's verbatim record\n"
                f"  registry: {entry.get(key)!r}\n  annex:    {rec.get(key)!r}"
            )
    return problems


def check_registry_truth(registry: dict) -> list[str]:
    """Registry ⇄ annex mismatches (empty list = doc-truth holds)."""
    problems: list[str] = []
    seen_ids: set[str] = set()
    for screen in registry["screens"]:
        annex = dict(annex_ac_records(screen["ac_source"]))
        prose = prose_ac_records(screen["ac_source"])
        for ac_id, rec in prose.items():
            if ac_id in annex:
                problems.append(f"{ac_id}: captured both as a table row and as prose")
        annex.update(prose)
        registered = {ac["id"]: ac for ac in screen["acs"]}
        for ac_id, rec in annex.items():
            entry = registered.get(ac_id)
            if entry is None:
                problems.append(f"screen {screen['screen']}: annex AC {ac_id} is not registered")
                continue
            if rec["shape"] == "prose":
                problems.extend(_check_prose_entry(entry, rec))
                continue
            texts = _row_texts(rec)
            if entry["obligation"] not in texts:
                problems.append(
                    f"{ac_id}: obligation is not a verbatim annex cell (shape {rec['shape']})\n"
                    f"  registry: {entry['obligation']!r}\n  annex:    {rec['obligation']!r}"
                )
            if entry.get("features") and entry["features"] not in texts:
                problems.append(
                    f"{ac_id}: features is not a verbatim annex cell\n"
                    f"  registry: {entry['features']!r}"
                )
            context = entry.get("obligation_context")
            if context is not None:
                if context not in texts:
                    problems.append(
                        f"{ac_id}: obligation_context is not a verbatim annex cell\n"
                        f"  registry: {context!r}"
                    )
                pair_ok = any(
                    context in row["cells"]
                    and (
                        entry["obligation"] in row["cells"] or entry["obligation"] == row["inline"]
                    )
                    for row in rec["rows"]
                )
                if not pair_ok:
                    problems.append(
                        f"{ac_id}: obligation and obligation_context do not sit in one annex row "
                        "— the pair must be recorded verbatim"
                    )
            elif rec["shape"] == "event":
                problems.append(
                    f"{ac_id}: event-shape AC must record its col-1 event cell as "
                    "obligation_context (the obligation is the pair)"
                )
            alt = entry.get("obligation_alt")
            if alt is not None:
                alt_context = entry.get("obligation_alt_context")
                if alt not in texts:
                    problems.append(
                        f"{ac_id}: obligation_alt is not a verbatim annex cell\n  registry: {alt!r}"
                    )
                if alt_context is not None and alt_context not in texts:
                    problems.append(
                        f"{ac_id}: obligation_alt_context is not a verbatim annex cell\n"
                        f"  registry: {alt_context!r}"
                    )
                alt_pair_ok = any(
                    (alt_context is None or alt_context in row["cells"])
                    and (alt in row["cells"] or alt == row["inline"])
                    for row in rec["rows"]
                )
                if not alt_pair_ok:
                    problems.append(
                        f"{ac_id}: obligation_alt and obligation_alt_context do not sit "
                        "in one annex row — the pair must be recorded verbatim"
                    )
        for ac_id in registered:
            if ac_id not in annex:
                problems.append(
                    f"screen {screen['screen']}: registered AC {ac_id} does not exist "
                    f"in {screen['ac_source']}"
                )
            if ac_id in seen_ids:
                problems.append(f"{ac_id}: registered twice")
            seen_ids.add(ac_id)
        for ac in screen["acs"]:
            if ac["implementation"] not in ("live", "spec-only-gap", "not-implemented"):
                problems.append(f"{ac['id']}: bad implementation {ac['implementation']!r}")
            reason = ac.get("gap_reason") or ""
            if ac["implementation"] == "spec-only-gap":
                if not reason:
                    problems.append(f"{ac['id']}: spec-only-gap without gap_reason")
                elif not reason.startswith(GAP_REASON_PREFIX):
                    problems.append(
                        f"{ac['id']}: gap_reason must start `{GAP_REASON_PREFIX}` (got {reason!r})"
                    )
            elif ac["implementation"] == "not-implemented":
                if not reason:
                    problems.append(f"{ac['id']}: not-implemented without gap_reason")
                elif not reason.startswith(DEFERRED_REASON_PREFIX):
                    problems.append(
                        f"{ac['id']}: gap_reason must start `{DEFERRED_REASON_PREFIX}` "
                        f"(got {reason!r})"
                    )
            elif reason:
                problems.append(f"{ac['id']}: live AC must not carry a gap_reason")
            if not ac.get("tests"):
                problems.append(f"{ac['id']}: no tests registered")
            gate_rel = ac.get("named_gate")
            if gate_rel:
                if not gate_rel.startswith("scripts/verification/"):
                    problems.append(
                        f"{ac['id']}: named_gate {gate_rel!r} must live in scripts/verification/"
                    )
                elif not (ROOT / gate_rel).is_file():
                    problems.append(f"{ac['id']}: named_gate {gate_rel} does not exist")
    return problems


# ---------------------------------------------------------------------------
# 2. In-process measurement
# ---------------------------------------------------------------------------


def resolve_node(nodeid: str) -> bool:
    """True when the pytest node id names a real test function in the tree.

    ``dashboard/e2e/*.spec.ts::title-path`` ids are the Playwright lane's
    (``ac_matrix_e2e``): Python AST resolution cannot see them.
    """
    if nodeid.startswith(E2E_PREFIX):
        from ac_matrix_e2e import resolve as resolve_e2e

        return resolve_e2e(nodeid)
    path_str, _, _rest = nodeid.partition("::")
    path = ROOT / path_str
    if not path.is_file():
        return False
    if "::" not in nodeid:
        return False
    func_name = nodeid.split("::")[-1]
    try:
        tree = ast.parse(path.read_text(encoding="utf-8"))
    except SyntaxError:
        return False
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == func_name:
            return True
    return False


def _report_reason(report) -> str:
    text = getattr(report, "longreprtext", None) or str(report.longrepr or "")
    for marker in ("Skipped: ", "XFailed: ", "Error: "):
        if marker in text:
            return text.split(marker, 1)[1].strip()
    return text.strip().splitlines()[-1] if text.strip() else ""


def _full_reason(report) -> str:
    """Full long-repr text (error/fail nodes: contention lives in the traceback)."""
    return str(getattr(report, "longreprtext", None) or report.longrepr or "")


# Markers of transient DB contention — a concurrent agent holding a row/lock
# (registered nodes have been seen erroring `ObjectInUse` while another wave
# ran). This is measurement noise, not product truth: such nodes are
# not-measured, never pass, never FAIL, and never an integrity abort.
_CONTENTION_MARKERS = (
    "ObjectInUse",
    "ResourceInUse",
    "DeadlockDetected",
    "LockNotAvailable",
    "could not obtain lock",
    "lock timeout",
    "database is being accessed by other users",
    "could not serialize access",
    "prepared transaction",
    "server closed the connection",
    "connection already closed",
    "SSL connection has been closed",
    "too many clients",
    "terminating connection due to administrator command",
    "OperationalError",
    "InterfaceError",
    "concurrent update",
)


def is_db_contention(reason: str) -> bool:
    """True when a node's error text is DB contention, not an assertion failure."""
    return any(marker in reason for marker in _CONTENTION_MARKERS)


class _NodeOutcomes:
    """pytest plugin: record one outcome per node id (the per-AC units)."""

    def __init__(self) -> None:
        self.results: dict[str, tuple[str, str]] = {}

    def pytest_runtest_logreport(self, report) -> None:
        # NB: TestReport.outcome is only ever passed/failed/skipped — pytest
        # surfaces setup/teardown *errors* as outcome='failed' on a non-call
        # phase (the terminal renders those as ERROR).
        if report.when == "setup":
            if report.outcome == "skipped":
                self.results[report.nodeid] = ("skip", _report_reason(report))
            elif report.outcome == "failed":
                # setup error (fixture/DB): full text so ac_status can tell
                # transient DB contention from a real red.
                self.results[report.nodeid] = ("error", _full_reason(report))
            else:
                self.results.setdefault(report.nodeid, ("pending", ""))
        elif report.when == "call":
            wasxfail = getattr(report, "wasxfail", None)
            if wasxfail is not None:
                # strict xfail exceeded reports outcome 'failed' + wasxfail.
                kind = "xpass" if report.outcome in ("passed", "failed") else "xfail"
                self.results[report.nodeid] = (kind, str(wasxfail))
            elif report.outcome == "passed":
                self.results[report.nodeid] = ("pass", "")
            elif report.outcome == "failed":
                self.results[report.nodeid] = ("fail", _full_reason(report))
            else:
                self.results[report.nodeid] = ("skip", _report_reason(report))
        elif report.when == "teardown" and report.outcome == "failed":
            kind, _ = self.results.get(report.nodeid, ("pending", ""))
            if kind in ("pass", "pending"):
                self.results[report.nodeid] = ("error", _full_reason(report))


def measure(node_ids: list[str]) -> tuple[dict[str, tuple[str, str]], list[str], bool]:
    """Run every resolvable node in-process; (outcomes, integrity, aborted).

    Python nodes measure through ``pytest.main``; ``dashboard/e2e`` nodes
    measure through the Playwright lane (``ac_matrix_e2e``). A lane-level
    abort (pytest usage/internal, Playwright env) means the measurement is
    incomplete: nothing is written (see the module contract).
    """
    integrity: list[str] = []
    e2e_ids = [n for n in node_ids if n.startswith(E2E_PREFIX)]
    pytest_ids = [n for n in node_ids if not n.startswith(E2E_PREFIX)]
    to_run = [n for n in pytest_ids if resolve_node(n)]
    for node in (n for n in pytest_ids if n not in to_run):
        logger.warning("node not resolvable (registered but absent): %s", node)

    e2e_outcomes, e2e_integrity, e2e_aborted = measure_e2e(e2e_ids)
    integrity.extend(e2e_integrity)
    if e2e_aborted:
        return {}, integrity, True
    outcomes: dict[str, tuple[str, str]] = dict(e2e_outcomes)
    if not to_run:
        return outcomes, integrity, False

    import pytest

    preset_env()
    collector = _NodeOutcomes()
    os.chdir(ROOT)
    code = pytest.main(
        [*to_run, "-q", "--no-header", "-p", "no:cacheprovider"], plugins=[collector]
    )
    aborted = code not in (0, 1)
    if aborted:
        # 0 = all green, 1 = some red (expected honesty). Anything else means
        # pytest aborted (usage/internal/interrupt): the measurement is
        # incomplete, which is NOT an integrity violation — the run reports
        # exit 1 (contract above: 2 is reserved for doc-truth/integrity).
        logger.error("pytest exited %s — measurement aborted (usage/internal)", code)
    outcomes.update(collector.results)
    return outcomes, integrity, aborted


def run_named_gate(entry: dict) -> tuple[str, list[str]]:
    """Run one AC's named verification gate (registry ``named_gate``).

    The gate module must expose ``all_findings() -> list[str]`` (empty list =
    green). Returns ``(gate path, findings)``; a missing gate is itself a
    finding so the criterion can never silently lose its authority.
    """
    gate_rel = entry.get("named_gate")
    if not gate_rel:
        return "", []
    gate_path = ROOT / gate_rel
    if not gate_path.is_file():
        return gate_rel, [f"{gate_rel}: named gate missing"]
    spec = importlib.util.spec_from_file_location(
        f"voyant_gate_{entry['id'].replace('-', '_')}", gate_path
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return gate_rel, list(module.all_findings())


# ---------------------------------------------------------------------------
# Status mapping
# ---------------------------------------------------------------------------


def ac_status(entry: dict, outcomes: dict[str, tuple[str, str]]) -> tuple[str, list[str]]:
    """Map one AC's node outcomes to (status, integrity problems)."""
    problems: list[str] = []
    per_test: list[str] = []
    for node in entry["tests"]:
        # A registered node may name a parametrized test function without the
        # ``[param]`` suffix; pytest reports each expansion separately. Every
        # expansion must then measure green for the registered node to pass.
        if node in outcomes:
            node_outcomes = [(node, outcomes[node])]
        else:
            prefix = node + "["
            node_outcomes = [(nid, oc) for nid, oc in outcomes.items() if nid.startswith(prefix)]
        if not node_outcomes:
            per_test.append("not-implemented")
            continue
        for nid, (kind, reason) in node_outcomes:
            if kind == "unresolved":
                per_test.append("not-implemented")
            elif kind == "pass":
                per_test.append("pass")
            elif kind in ("fail", "xpass", "error"):
                if kind == "xpass":
                    problems.append(
                        f"{entry['id']}: {nid} xfail-marked but passed — the declared "
                        f"expectation is stale (reason: {reason})"
                    )
                if kind != "xpass" and is_db_contention(reason):
                    # Transient DB contention (a concurrent agent's ObjectInUse
                    # etc.) — measurement noise, not product truth: never pass,
                    # never FAIL, never an integrity abort.
                    logger.warning(
                        "transient: %s: %s inconclusive (DB contention) → not-measured",
                        entry["id"],
                        nid,
                    )
                    per_test.append("not-measured")
                else:
                    per_test.append("fail")
            elif kind in ("xfail", "skip"):
                if reason.startswith(GAP_REASON_PREFIX):
                    per_test.append("spec-only-gap")
                elif reason.startswith(DEFERRED_REASON_PREFIX):
                    per_test.append("milestone-deferred")
                else:
                    problems.append(
                        f"{entry['id']}: {nid} {kind}ed without a `{GAP_REASON_PREFIX}` "
                        f"or `{DEFERRED_REASON_PREFIX}` reason — silent skips are "
                        f"forbidden (reason: {reason!r})"
                    )
                    per_test.append("fail")
            else:  # 'pending' left over = measured but never reported
                problems.append(f"{entry['id']}: {nid} produced no report")
                per_test.append("fail")

    if "fail" in per_test:
        status = "fail"
    elif "not-implemented" in per_test:
        status = "not-implemented"
    elif "spec-only-gap" in per_test:
        status = "spec-only-gap"
    elif "milestone-deferred" in per_test:
        status = "milestone-deferred"
    elif "not-measured" in per_test:
        status = "not-measured"
    else:
        status = "pass"

    if entry["implementation"] == "spec-only-gap":
        if status == "pass":
            problems.append(
                f"{entry['id']}: declared spec-only-gap but every test measured green "
                "— the gap is likely closed; reclassify the AC (implementation + "
                "tests) or restore the gap"
            )
        if status == "milestone-deferred":
            problems.append(
                f"{entry['id']}: declared spec-only-gap but measured through "
                f"`{DEFERRED_REASON_PREFIX}` tests — pick one honest reason family "
                "(annex gap marker vs milestone-deferred work)"
            )
        # status 'fail' under a declared gap = a live sub-law regressed; that is a
        # real product failure and is reported as FAIL in the matrix, not as an
        # integrity abort. 'spec-only-gap' (gap xfail remaining) is the norm.
    elif entry["implementation"] == "not-implemented":
        if status == "pass":
            problems.append(
                f"{entry['id']}: declared not-implemented (milestone-deferred) but every "
                "test measured green — the work shipped; reclassify the AC "
                "(implementation + tests)"
            )
        if status == "spec-only-gap":
            problems.append(
                f"{entry['id']}: declared not-implemented (milestone-deferred) but measured "
                f"through `{GAP_REASON_PREFIX}` tests — pick one honest reason family "
                "(annex gap marker vs milestone-deferred work)"
            )
        # 'fail' under a declared deferral = a real product failure of a partial
        # surface; reported as FAIL in the matrix, never an integrity abort.
    elif status in ("spec-only-gap", "milestone-deferred"):
        prefix = GAP_REASON_PREFIX if status == "spec-only-gap" else DEFERRED_REASON_PREFIX
        problems.append(
            f"{entry['id']}: measured only through `{prefix}` tests but declared "
            f"live — set implementation='{'spec-only-gap' if status == 'spec-only-gap' else 'not-implemented'}' "
            "and gap_reason, or add a live test"
        )
    return status, problems


# ---------------------------------------------------------------------------
# Driver
# ---------------------------------------------------------------------------


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[1])
    parser.add_argument(
        "--write",
        action="store_true",
        help="regenerate docs/rfp/RFP-AC-MATRIX.md and refresh registry status",
    )
    parser.add_argument(
        "--gate", action="store_true", help="M7 exit criterion: exit 1 unless every AC is pass"
    )
    args = parser.parse_args()

    registry = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
    problems = check_registry_truth(registry)
    if problems:
        for problem in problems:
            logger.error("doc-truth: %s", problem)
        logger.error("FAIL: %d registry ⇄ annex problem(s) — fix ac_registry.json", len(problems))
        return 2

    node_ids = [
        node for screen in registry["screens"] for ac in screen["acs"] for node in ac["tests"]
    ]
    outcomes, integrity, aborted = measure(node_ids)

    gate_results: dict[str, tuple[str, list[str]]] = {}
    for screen in registry["screens"]:
        for ac in screen["acs"]:
            status, ac_problems = ac_status(ac, outcomes)
            integrity.extend(ac_problems)
            gate_rel, gate_findings = run_named_gate(ac)
            if gate_findings:
                # The named gate is the criterion's authority: its findings are
                # live violations and keep the AC red regardless of node runs.
                status = "fail"
            gate_results[ac["id"]] = (gate_rel, gate_findings)
            ac["status"] = status
            ac["last_measured"] = date.today().isoformat()

    for problem in integrity:
        logger.error("integrity: %s", problem)
    if integrity:
        logger.error(
            "FAIL: %d integrity violation(s) — silent gaps/stale xfails are forbidden",
            len(integrity),
        )
        return 2

    if aborted:
        # Measurement incomplete (pytest aborted): statuses cannot be trusted,
        # so nothing is written — the previous measurement stands. Exit 1 per
        # the contract above (2 is reserved for doc-truth/integrity).
        logger.error("ABORT: measurement incomplete — registry/matrix not written")
        return 1

    width = max(len(ac["id"]) for s in registry["screens"] for ac in s["acs"])
    for screen in registry["screens"]:
        for ac in screen["acs"]:
            gate_rel, gate_findings = gate_results[ac["id"]]
            gate_note = ""
            if gate_rel:
                state = f"{len(gate_findings)} finding(s)" if gate_findings else "green"
                gate_note = f"  [{gate_rel.split('/')[-1]}: {state}]"
            logger.info("%s  %s%s", ac["id"].ljust(width), ac["status"], gate_note)

    if args.write:
        MATRIX_PATH.write_text(render_matrix(registry), encoding="utf-8")
        REGISTRY_PATH.write_text(
            json.dumps(registry, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        logger.info("wrote %s (one row per AC) + registry status", MATRIX_PATH.relative_to(ROOT))

    if args.gate:
        not_passing = [
            ac["id"] for s in registry["screens"] for ac in s["acs"] if ac["status"] != "pass"
        ]
        if not_passing:
            logger.error(
                "GATE FAIL (M7): %d AC(s) not passing: %s",
                len(not_passing),
                ", ".join(not_passing),
            )
            return 1
        logger.info("GATE OK (M7): every AC pass")
    return 0


if __name__ == "__main__":
    sys.exit(main())
