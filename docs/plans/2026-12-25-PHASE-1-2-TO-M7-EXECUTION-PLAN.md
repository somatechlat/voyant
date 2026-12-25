# Voyant — Remaining Phases Execution Plan (Phase 1.2 → M7)

Status: `active` · Date: 2026-12-25 · Basis: `docs/plans/2026-12-16-IMPLEMENTATION-PLAN.md`
(milestones + PLAN-GOV-01…10), `docs/rfp/RFP-AC-MATRIX.md`, `docs/architecture/2026-12-16-SYSTEM-ARCHITECTURE.md`
§7, and the vendor benchmark studies under `docs/design/research/competitive/`.

This file is the detailed work plan for everything after Phase 0 (green) and Phase 1.1
(pipeline execution engine, VOY-F-048, shipped in `103a921`). It does not replace the
implementation plan. It expands it package by package, in the order of execution.

## 1. Reading rule

- One phase at a time. A phase starts only when the previous phase's exit checks pass.
- Every feature ships the same way: backend + API + UI (when a screen exists) + real-stack
  tests + receipts + versioned migration + docs counts re-pinned.
- No stubs, no fakes, no fallbacks (VOY-ARCH-LAW-00). An unwired surface renders its honest
  state (`spec-only · gap` / `unavailable` / `—`) until the backend is real.
- A phase is done when its AC rows flip from gap/deferred to `pass` in
  `scripts/verification/ac_registry.json` and `run_ac_matrix.py --gate` agrees.

## 2. Measured baseline (2026-12-25, commit `103a921`)

- AC registry: 324 rows — 92 pass · 126 spec-only · gap · 106 not-implemented · milestone · 0 FAIL.
- Phase 1.1 done: `apps/pipelines/engine.py` executes DAGs, wires inputs, calls governed Trino,
  writes `PipelineExecution` rows and `pipeline.run` receipts; 7 real-stack tests pass.
- Phase 0 checks green: full pytest, full Playwright e2e, dashboard tsc/build, ruff, file length,
  no-fallback gate, dep pins, design tokens, doc truth.

## 3. Order and dependencies

| Order | Package | Depends on | Plan milestone |
|---|---|---|---|
| 1.2 | PKG-Kestra-adapter (W2) | Kestra service in stack | M5 / PKG-W |
| 1.3 | Markings propagation (VOY-F-081, ADR-006) | lineage events, governance | 09 / P0 |
| 1.4 | Eval completion (AC-08-002 full obligation + eval→lineage) | 1.3 for marking-aware context | M3 / 08 |
| 1.5 | Model-to-ontology binding (VOY-F-069) | 1.3, ml_platform serving, ontology | 26 / M6 |
| 1.6 | Export access control (VOY-F-086) | 1.3 (policies, markings) | M2 / 21 |
| 1.7 | T-05 self-approval guard sweep + D-02 model-brand sweep | approvals verdict contract | M1/M3 |
| M4 | PKG-W web data suite (06 family) | — | M4 |
| M5 | PKG-O ops (10 · 19 · 20 · 22) | 1.2 | M5 |
| M6 | PKG-V1…V6 expansion verticals | 1.3 · 1.5 · 1.6 | M6 |
| M7 | PKG-X admin & distribution + full AC gate | M4–M6 | M7 |

## 4. Benchmark basis and its limits

The benchmark sources already in the repo are dated studies, not live vendor access:

- Kestra: `vendor/kestra-adoption-study.md` — 25-row adopt/adapt/build matrix (10 ADOPT ·
  11 ADAPT · 4 BUILD), overlay design (§6), risks R1–R8, open questions (§10). Rows marked
  `[unverified]` there stay unverified until re-read at engine bump (risk R3).
- Databricks: `vendor/databricks-platform-core.md` and `vendor/databricks-ai-stack.md` — docs
  reads + screenshots cited per row; `leading-systems-benchmark.md` §2.1/§2.1a is the summary.
- Palantir: `vendor/palantir-foundry-core.md`, `vendor/palantir-aip-gotham.md`.
- Product gap registers: `CR2`–`CR6`.

Rule: for each phase below, the benchmark row that justifies a feature is named. Where the
study says `[unverified]`, the phase re-reads the vendor doc before it adopts the mechanism.
Nothing is claimed on the strength of a marketing number (for example plugin counts).

## 5. Phase 1.2 — PKG-Kestra-adapter (W2, improve-not-wrap)

Goal: make Kestra 2.1.x the single execution engine for scheduled jobs and pipeline runs, behind
our API, with our receipts, approvals, tenancy and secrets; then delete the in-repo firing path.

Benchmark basis: Kestra study §5 rows 1–9, 13–20, 23–25; §6 overlay; §7 diagram; §8 R1–R7;
`SYSTEM-ARCHITECTURE.md` §7.4.

Slices (each slice has real tests against the running Kestra service):

1. **Service + client.** Add pinned `kestra/kestra:v2.1.2` to `infra/standalone` compose
   (Postgres queue on the stack Postgres, basic-auth on, usage report off, internal port only).
   `apps/kestra_adapter/client.py`: httpx client, fails loudly on unreachable engine
   (`KestraUnavailable`) or non-2xx (`KestraAPIError` with status + body). No retry fallback.
2. **Flow artifact.** `apps/kestra_adapter/flows.py` compiles a `ScrapeSchedule` (and later a
   `Pipeline`) to a Kestra flow: namespace `voyant.<tenant>`, labels carrying tenant + resource
   id, `disabled: true` at flow and trigger level, cron + timezone from the schedule, task calls
   back into Voyant API. Credentials never in YAML (injected per execution; Vault-scoped secrets
   plugin per row 8).
3. **Sync.** Create/update flow on schedule create/update; never enable from sync; tenant maps
   to namespace prefix (row 18); Kestra is internal-only (agents never hold Kestra credentials,
   R6).
4. **Enable + receipts.** The approval grant from PKG-W1 (`service.is_enable_granted`) is the
   only thing that flips a trigger; the flip writes a receipt. Execution events (webhook or
   polled `GET /executions`) write one receipt per run with task-run attempts, lane label and
   cost attribution (ours — row 25).
5. **Atomic flip.** Remove `SchedulerRunner.tick` dispatch in the same commit that turns on the
   Kestra trigger flip. Tests for the scheduler are rewritten against live Kestra. The gap
   string `target: Kestra via PKG-W1 adapter (not shipped)` is removed only here.
6. **Flow YAML versioning + screen 19 data.** Publish stays human-only; execution history,
   next-evaluation date, DAG, attempts and SLA breach route to our inbox (rows 14–16).

Tests / ACs: client fail-loud, disabled-by-default flow, read-back equals stored schedule,
enable requires approved human grant, denial receipt on bypass attempt, execution→receipt,
engine-down fails visibly (no reroute), tenant isolation by namespace.
Exit: a stored `ScrapeSchedule` visibly fires through Kestra end-to-end with a receipted run
(Kestra study R7), and the in-repo runner is gone (LAW-00 single path).

## 6. Phase 1.3 — Markings propagation (VOY-F-081, ADR-006)

Goal: a real marking lattice attached to data and objects, propagated by join through every
derivation, enforced at SQL, API, MCP/GraphQL/search, LLM-context and export gates.

Benchmark basis: ADR-006 decisions 1–7; Databricks Unity Catalog column masks/row filters and
object tags (Databricks core study: catalog explorer, lineage); Palantir markings in
`palantir-foundry-core.md`.

Work items:

1. Models + migration: level chain (default `UNCLASSIFIED < CONFIDENTIAL < SECRET`),
   compartments (e.g. `EU-PERSONAL`), marking attachments on datasets, tables, columns, object
   types, instances, properties, action types, agent sessions. Property/instance overrides only
   narrow; widening is a validation error.
2. Algebra library: `join(m1, m2) = (max level, union compartments)`, `allows(clearance,
   marking)`. Pure functions with table-driven tests.
3. Caller clearance: from principal roles/claims; unknown marking or missing clearance denies
   and audits (fail closed).
4. Propagation: every derived artifact's marking = join of all inputs (data + code-declared +
   written objects). Undeclared input → scope-max marking + audit. Record in lineage event
   `run.facets.markings`. Test: 3-hop derivation chain ends with the join of the roots.
5. Declassification: explicit rule `{from, to, roles, audit: required, reason_required: true}`;
   role check at call time; reason required; immutable audit row; denied attempts audited too.
6. Gates: SQL (DuckDB + Trino row filter / mask), REST serializers, GraphQL, MCP tool results,
   search, LLM-context allowlist (`apps/llm_providers` filters before a model sees data). One
   shared conformance suite runs the same decisions through all gates.
7. API endpoints under `apps/governance` for marking CRUD, attach/detach, declassify.

Exit: ADR-006 M1.e/M1.f gates pass: 3-hop propagation proven; cell/property policy cannot be
bypassed via GraphQL, MCP or search; declassification demands role + reason + audit.

## 7. Phase 1.4 — Eval completion (AC-08-002 full obligation + eval→lineage)

Goal: finish the eval loop to the Databricks/MLflow GenAI eval bar that exists in `apps/evals`.

Benchmark basis: Databricks AI stack study — MLflow 3 GenAI evaluation/monitoring, tracing,
agent quality loop (D5, D7, D11); `leading-systems-benchmark.md` §2.1a.

Work items:

1. Dashboard eval run details drawer renders the real result JSON (per-case inputs, expected,
   actual, scores, judge verdict) — the currently unasserted AC-08-002 clause. No fabricated
   fields; missing metrics render their honest state.
2. Eval run → lineage event: a finished eval run writes a lineage node linking suite, target
   agent/workflow version, evaluator set and score summary; marking of eval data follows 1.3.
3. Regression gate: a quality drop below threshold fails the gate with a named reason
   (AC-08-002 criterion a in `VOYANT-FUNCTIONAL-REQUIREMENTS-SPEC.md`).
4. Experiments/grid search ranking with per-case breakdown (VOY-F-066.02) where the API is
   still missing.

Exit: the details-drawer e2e node and the eval→lineage test pass; AC-08-002 notes drop the
"unasserted" clause.

## 8. Phase 1.5 — Model-to-ontology binding (VOY-F-069)

Goal: deployed models write governed business properties onto ontology objects.

Benchmark basis: Databricks model serving + model lifecycle lineage (D17, D23);
Palantir model integration in `palantir-foundry-core.md`; FR-VOY-F-069.01/.02.

Work items:

1. Model `ModelBinding` (tenant, model version, object type, target property/properties, input
   feature mapping, status) + `PredictionValue` (object, property, value, model version,
   computed_at, lineage run id, marking from 1.3).
2. Materializer runs `serve_batch` predictions and writes properties with a receipt; reads
   return the property with its model version (acceptance a).
3. Re-binding to a new model version is a new approved change; the old values are reversible
   (undo = new materialization run + receipt referencing the original) and each change is
   auditable (acceptance b). Model deploy/rebind stays human-approved (REJECT-SELF).
4. API endpoints + tests: materialize, read with version, rebind audit trail, undo/rollback,
   cross-tenant refusal, tenant markings enforced on predictions.

Exit: acceptance (a) and (b) pass on the real stack; VOY-F-069 flips to Implemented.

## 9. Phase 1.6 — Export access control (VOY-F-086)

Goal: exports and derived copies keep source policy; nothing bypasses RLS, masking or markings.

Benchmark basis: Databricks Unity Catalog grants + OpenSharing/Databricks Marketplace export
studies; FR-VOY-F-086.01/.02.

Work items:

1. A single export service path used by every download/export: applies row filters, column
   masks and markings at export time, stamps the export with policy metadata (tenant, actor,
   policies applied, markings, timestamp, hash).
2. Re-import or downstream registration reads the stamp and re-applies the same policies.
3. Derived artifacts (caches, embeddings, report files) inherit the source marking and read
   permission check; reading them without source clearance is denied (acceptance b). Denials
   and exports write receipts.
4. Tests: masked column exports masked values; restricted artifact read refused for a user
   without the source permission; metadata stamp survives round trip.

Exit: acceptance (a) and (b) pass; no export path bypasses the gate.

## 10. Phase 1.7 — T-05 self-approval guard + D-02 model-brand sweep

Goal: no approval surface can self-approve; no product surface shows a model brand.

Benchmark basis: PLAN-GOV-03/04; AC-07-003; AC-19-012; `RFP-00` D-02.

Work items:

1. Inventory every approval-capable endpoint and UI control; every one uses the frozen verdict
   contract (`can_decide` / `decide_block_reason`) and the service refusal path with a denial
   receipt. Close any gap where the service does not refuse the requester (T-05).
2. CI-style string sweep gate for model-brand names across `dashboard/src` and product API
   responses; the gate fails the build on a hit. Neutral fixture ids only.
3. Tests: requester self-approve refused with receipt on every verb (enable, publish, deploy,
   train, release, share); sweep gate runs green on the tree and red on a seeded hit.

Exit: sweep tests pass; AC-07-003 and AC-19-012 notes reflect the completed guard set.

## 11. M4 — PKG-W Web Data suite (screens 06 family)

Benchmark basis: Octoparse §1 (leading-systems-benchmark), CR4 web data suite study.

Work items: finish the remaining 06A/06E/06D controls that are deferred or gap; keep
proxy/fingerprint/credential surfaces human-only (PLAN-M4-03); scheduler gap text stays honest
until 1.2's flip. Exit: PLAN-M4-01…03 and all AC-06* rows pass; Octoparse rows flip in the
benchmark register.

## 12. M5 — PKG-O Ops (screens 10 · 19 · 20 · 22)

Benchmark basis: Databricks Lakeflow Jobs, Lakehouse Monitoring (Databricks core study),
Kestra execution history (kst_01–kst_10 in the study).

Work items: streaming alert rules and inbox routing (10); monitoring honesty rules — `unknown`
never renders `0`, stale never renders green (PLAN-M5-01); workflows/scheduler screen driven by
1.2 execution data with receipts (19); compute targets and cost/hour (20). Exit: PLAN-M5-01/02
and AC-10/19/20/22 rows pass.

## 13. M6 — PKG-V1…V6 expansion verticals

Each vertical = backend plane + API + screen + ACs + benchmark rows flipped `spec-only` → `live`.
Verticals run in parallel where their data planes do not collide; V2 (25→27) and V5 (29→30) are
pairs. Human-only gates: raw rows never leave a clean room, releases are human-only (PLAN-M6-02);
identity merges, training starts, deploys, releases are human-approved (PLAN-M6-03).

- V1 screen 23 Databases: OLTP plane, branches, point-in-time recovery, Data API + RLS, agent
  state (Databricks Lakebase study rows).
- V2 screens 25 + 27: document pipeline (25) then vector/RAG + AI functions (27) (DocIntel / AI
  Search / AI Functions rows).
- V3 screen 26 Models: registry, serving, training runs (MLflow / Model Serving rows — partly
  live in `apps/ml_platform`; complete the gap).
- V4 screen 28 App Studio: app runtime, OIDC, governed bindings (Databricks Apps rows).
- V5 screens 29 + 30: SecOps detection/triage/hunt (29) and CDP identity/audiences/DSR (30).
- V6 screens 31 + 32: clean rooms (31) and notebook runtime (32); notebook execution is
  sandboxed with receipted runs and buffer restatement law (32 §8).

Exit: PLAN-M6-01…03; every V* AC row passes with real-stack evidence.

## 14. M7 — PKG-X Admin & distribution + full AC gate

Benchmark basis: Databricks admin/budgets/OpenSharing/Marketplace studies; Palantir admin rows.

Work items: admin (12), profile (16), users (17), system settings (18), workspaces (11),
sharing (21) with OpenSharing interop export; budget alerts and partner connect surfaces only
where the study shows the behavior. Exit: PLAN-M7-01 all 38 screens pass the full gate suite;
PLAN-M7-02 `run_ac_matrix.py --gate` shows every AC `pass`.

## 15. Per-package gates (every phase, no exception)

1. Real-stack tests for the new behavior pass (`pytest` with the stack env).
2. `ruff check` and `ruff format --check` pass; `check_file_length.py` passes; no file over 650 lines.
3. `verify_no_fallbacks.py`, `verify_deps_pins.py`, `check_design_tokens.py` pass.
4. `verify_doc_counts.py --update` re-pins counts; affected docs updated; `check_doc_truth.py` green.
5. AC matrix refreshed with `run_ac_matrix.py --write` twice; no row regresses to FAIL.
6. LEDGER entry appended; implementation plan §12 status board updated.
7. Commit at the end of the package (zero AI attribution per PLAN-GOV-08).

## 16. Risks and honest limits

- Kestra is a JVM appliance (R2); worker TLS and secret managers are EE (R1, R4). We keep
  governance ours and inject secrets per execution.
- Kestra `[unverified]` items (study §10) are re-checked before the flip: basic-auth disablement,
  approval reviewer identity mapping, plugin roster, scale.
- Benchmark studies are dated 2026-12-16. Vendor products move; a phase cites its source row
  and re-verifies before it adopts a moving mechanism.
- This plan is a work order, not a claim of completion. The honest state stays in
  `ac_registry.json` and the plan §12 status board.

## 17. Changelog

- 2026-12-25 · v1 · created from the remaining Phase 1.2–M7 order of the implementation plan;
  baseline commit `103a921`.
