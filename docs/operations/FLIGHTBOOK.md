# VOYANT FLIGHTBOOK — Campaign Run-Book

**Document ID:** VOYANT-OPS-FLIGHTBOOK-1.1
**Version:** 1.1
**Date:** 2026-12-09
**Status:** ACTIVE
**Owner:** Engineering Lead (somaplanet)

> **READ `RULES.md` FIRST.** The coding rules are authoritative in
> [`/RULES.md`](../../RULES.md) (roles, integrity, stack policies, migration
> posture, fail-closed, test-after-every-development, independent QC, ISO docs).
> This run-book does **not** restate those rules (RULES.md §13: one source per
> topic). It governs **campaign execution**: milestone gates, QC cadence, the
> agent roster, and the live status/handoff so any agent can pick up the work.

---

## 1. How to pick up this work (HANDOFF)

Any agent resuming this project, in order:

1. **Read the rules** — [`RULES.md`](../../RULES.md) (binding on everything).
2. **Read the roadmap** — `docs/plans/2026-12-08-VOYANT-V5-OPEN-PALANTIR-MASTER-PLAN.md`
   (what to build: M0–M6, the four missing subsystems).
3. **Read the gap truth** — `docs/specifications/v4.1/VOYANT-FUNCTIONAL-REQUIREMENTS-SPEC.md`
   (11 Implemented / 40 Partial / 23 Missing) and
   `docs/specifications/v4.1/VOYANT-PALANTIR-EQUIVALENCE-DEEP-DIVE.md` (135 features).
4. **Read the status** — this file §2 (live board) + `docs/plans/a2a/LEDGER.md`
   (append-only work log) + `docs/plans/a2a/CLAIMS.md` (who owns which paths).
5. **Check the gates** — §4 below. Do not open a red gate. Test after every step.

**Environment to run anything real:**
- Full Docker stack (33 services): `infra/standalone/docker-compose.yml`, project
  `voyant_cluster`. Start: `bash infra/standalone/scripts/start-stack-resilient.sh`.
- Run Django tooling on the host with real secrets: `./scripts/host-secrets.sh .venv/bin/python manage.py <cmd>`.
- Tests run against **real Postgres** (never SQLite — PD-4/RULES §8).
- Production domain: `voyant.soma.lat` (standalone stack uses `localhost`).

---

## 2. LIVE STATUS BOARD (update as work lands)

| Item | Status | Evidence |
|---|---|---|
| Docker engine fault (auto-updater killing builds) | **FIXED** | `DisableUpdate=true`; engine stable 29.10.1 |
| Full 33-service stack | **UP** | healthy core + Kestra execution engine (`voyant_kestra`); smoke 4/4 = 200 |
| Kafka topics provisioned (readings/aggregates/cdc/cdc.v1) | **DONE** | 4 topics created |
| `windowed_aggregation` fail-closed on missing topic | **RESOLVED** | topic now exists |
| **M0.1** full test suite green on real Postgres | **IN PROGRESS** | 20 failures to fix → 2355/2355 |
| **M0.2** doc metric reconciliation (truth debt) | **RUNNING** | Docs/Truth Agent |
| **M0.3** RLS+masking into SQL paths (Trino+DuckDB) | **PARTIAL** | Trino path wired + unit-tested (`core/lib/trino.py` `execute_with_governance`); **DuckDB governed path absent** |
| **M0.4** `default_permission_check` real everywhere | **DONE** | now delegates to `user.has_permission`, fails closed (`ontology/action_handlers.py`); old `action_executor.py:127` stub note is stale |
| **M0.5** coverage lift kernel apps | NOT STARTED | |
| **M0.6** 4 kernel ADRs (lineage/marking/ODL/versioning) | **RUNNING** | ADR Agent |
| **M1** ODL + computed lineage + markings | NOT STARTED | four-subsystem core |
| M2–M6 | NOT STARTED | |

**Committed so far (identity `somaplanet`):** docs truth purge, fail-closed core,
capsule-v2, infra hardening, doc citations, Iceberg fake-client deletion,
host-secrets.sh. Pending commit: `governance/api.py`, `ontology/time_travel.py`,
`core/config.py` fail-closed chunk (waits for green tests).

---

## 3. AGENT ROSTER & COORDINATION

| Role | Mandate | Active? |
|---|---|---|
| **Lead** | Sequencing, gate calls, escalation, commits | ✅ |
| **Docs/Truth Agent** | Doc metric reconciliation (M0.2) | ✅ running |
| **ADR Agent** | Kernel ADRs (M0.6) | ✅ running |
| **QC Agent** | Independent verification after every gate (RULES §16) | per-gate |
| **Kernel Agent** | ODL, lineage, markings (M1) | queued |
| **Execution Agent** | Versioning, pipeline runners (M2) | queued |
| **Agent-Platform Agent** | MCP tools, evals, HITL (M3) | queued |
| **App/SDK Agent** | Object views, write-back, SDKs (M4) | queued |
| **Ops Agent** | Updater, air-gap, metering (M5) | queued |

**Coordination:** `docs/plans/a2a/` — `CLAIMS.md` (claim paths before large edits;
respect others' ACTIVE claims), `LEDGER.md` (append-only work log — never delete
another agent's entry), `OUTBOX.md` (peer messages). Author a change → QC (a
different agent) verifies it (two-party rule).

---

## 4. MILESTONE GATES (proven by test evidence, never by date)

| Gate | Opens when (proven by tests + QC PASS) |
|---|---|
| **M0** | 2355/2355 tests green on real Postgres (no untracked skips); RLS+masking on Trino **and** DuckDB SQL paths; all doc metrics reproducible & consistent; `default_permission_check` real everywhere; import-linter clean |
| **M1** | 100% governed writes emit lineage (CI red otherwise); OWL/JSON-LD golden-file round-trip on a ≥20-object ontology; markings propagate 3 hops fail-closed; policy not bypassable via GraphQL/MCP/search |
| **M2** | branch→run→merge→query returns exactly the versioned data (hash-equal DuckDB); SIGKILL mid-run resumes clean; 100GB Trino run in budget; lineage auto-populated from declared I/O |
| **M3** | eval suite in CI fails build on regression; permission fuzz (≥100 roles × ≥50 tools) denies+audits zero-leak; simulated action write→eval→rollback leaves no residue; HITL sub-threshold action blocked+staged |
| **M4** | governed write-back dashboard buildable <2h fresh; SDK round-trip (install→auth→query→action→undo) in Python **and** TS **and** Go in CI; e2e covers write-back+approval+audit |
| **M5** | air-gapped install+upgrade+rollback unattended from media; tampered artifact rejected; metering within ±1%; edge 72h disconnect then clean sync |
| **M6** | external RFC merged; partner completes a pack <1 week unassisted; OSI interchange both directions |

**Gate discipline:** record gate open/close in LEDGER.md with evidence (test run,
CI link, QC verdict). Never advance past a red gate to hit a date (RULES §14/§16).

---

## 5. DEFINITION OF DONE (any task)

- [ ] Real implementation, no stub (RULES §5)
- [ ] No fallback/masking path (RULES §14)
- [ ] Test written AND passing on real infra (RULES §8, §15)
- [ ] Independent QC verified — re-ran the proof (RULES §16)
- [ ] Fake-scan clean (no `pass`-in-except / bare `return` / `TODO` / dead branch)
- [ ] Docs updated with reproducible numbers if metrics changed (RULES §6, §13)
- [ ] Security wired if a data path was touched (RULES §14)
- [ ] LEDGER.md appended; CLAIMS.md respected (§3)
- [ ] Commit under `somaplanet`, no AI attribution
- [ ] `python3 manage.py check` passes (RULES §12)

If any box is unchecked → **not done**, it is "in progress".

---

## 6. ESCALATION

- Test failure → report as failure; fix or quarantine with a tracked reason.
- Infra failure → diagnose root cause (e.g. the Docker auto-updater fault); never
  paper over with a mock (RULES §8).
- A rule cannot be satisfied → escalate to Lead; never self-waive a rule.
- Discovered fake in existing code → P0; delete or make real (RULES §14); add a
  test that would have caught it.

---

*Versioned. Changes require a Lead ADR + LEDGER.md entry. Rules live in
`RULES.md`; this run-book is execution + status only.*
