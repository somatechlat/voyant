# RFP-07 — FATES, Computed Lineage & Data Health — Build Specification

**Document ID:** VOYANT-RFP-07-FATES-V5
**Version:** 5.0.0
**Date:** 2026-12-08
**Status:** Active
**Owner:** Voyant Platform Team
**Compliance:** ISO/IEC/IEEE 29148:2018 (requirements) · ISO/IEC 25010:2011 (quality) · ISO/IEC/IEEE 29119-1:2013 (testing)
**Series:** Voyant v5 Build Specifications (RFP-07). Companion docs: RFP-03 CHRONOS (durable execution), RFP-05 HEPHAESTUS (pipelines/transforms), RFP-06 MNEMOSYNE (data foundation), RFP-08 AEGIS (security), RFP-09 PYTHIA (agents).
**Program spine:** `docs/plans/2026-12-08-VOYANT-V5-OPEN-PALANTIR-MASTER-PLAN.md` (VOYANT-V5-MASTER-PLAN-5.0.0), esp. §3.4 and M1.b–M1.d.
**Benchmark source:** Palantir Foundry platform research program, 2026-12-08 — this module owns functions **#56–59** of the Voyant v5 Palantir function inventory.

| Rev | Date | Author | Change |
|-----|------|--------|--------|
| 5.0.0 | 2026-12-08 | Voyant Platform Team | Initial issue. Post-cleanup baseline (2026-12-08 audit). |

**Evidence convention:** every "Voyant today" claim cites `file:line` verified by reading the repository on 2026-12-08 (post-cleanup working tree). Dead/fake code removed on that date (Ranger/Atlas clients, drift module, CAPTCHA stack, CDC, pipeline execution facade) is **not** described as existing. Estimates are labeled. Unverifiable claims are listed in §10.2.

**Table of Contents**

1. Purpose and Scope of This RFP
2. Module Charter
3. Palantir Benchmark — Voyant Today
4. Functional Requirements (RFP-07-FR-001…015)
5. Non-Functional Requirements (ISO/IEC 25010)
6. Technology Selection (ASF-first) & Exceptions
7. Deliverables & Milestones
8. Acceptance Test Plan (ISO/IEC 29119-flavored)
9. Out of Scope
10. Appendix (interfaces, open questions, naming map)

---

## 1. Purpose and Scope of This RFP

FATES is the Voyant module responsible for **computed lineage** (provenance of every dataset, transform, object, action, app, and agent) and **data health** (quality expectations, monitoring, quarantine, alerting). It is the Voyant answer to Palantir Foundry's lineage graph, Workflow Lineage / Dependency Service, data expectations, and health monitoring stack.

This RFP covers Palantir benchmark functions **56–59**:

| # | Function (scoped) | Palantir reference |
|---|---|---|
| 56 | Lineage computed **by construction** across datasets→transforms→objects→actions→apps→agents | Foundry lineage (computed from declared transform inputs/outputs) |
| 57 | Workflow/dependency lineage: widget/variable/agent provenance, refactor tooling | Workflow Lineage + Dependency Service |
| 58 | Health checks, monitoring views, build-failing data expectations, quarantine pattern | Data expectations / health monitoring |
| 59 | Alerting integrations (PagerDuty / Slack / email) + health-colored lineage graph | Foundry alerting + health visualization |

**Dependencies (named):** CHRONOS (RFP-03, orchestration — transform runs and check scheduling), AEGIS (RFP-08, security — markings ride lineage edges; see RFP-08-FR-002 propagation), MNEMOSYNE (RFP-06, versioning — lineage nodes reference dataset branches/snapshots), HEPHAESTUS (pipeline/transform authoring — every transform declares inputs/outputs).

---

## 2. Module Charter

### 2.1 Mission

Make provenance a **byproduct of the write path, never a scrape**: every write in Voyant declares what it consumed and produced, and the lineage graph is a derived, rebuildable index over those declarations. On that substrate, deliver data health: expectations that fail builds, quarantine of bad data instead of silent drops, monitoring views, and alerting — with the health state painted onto the lineage graph itself.

### 2.2 Codename rationale — the Voyant sight/oracle naming strategy

Voyant ("seer") names its modules after figures and instruments of prophecy and sight. **FATES** are the Moirai — Clotho, Lachesis, Atropos — who spun, measured, and cut the thread of every life. Lineage is the thread of the data's life: FATES records who spun it (inputs), how it was measured (transforms, health), and where it is cut (quarantine, deprecation). Where MNEMOSYNE remembers (versioning) and PYTHIA speaks (agents), FATES **records the thread**.

### 2.3 Boundaries

**In scope:** lineage event schema and emitter API; lineage graph service (derived index) and traversal/query interfaces; workflow/dependency provenance (no-code widgets, variables, agent sessions); data expectation engine + CI build gate; quarantine pattern; health monitoring views; alert rules and notification delivery; health-colored lineage visualization; OpenLineage and JSON-LD export.

**Out of scope (see §9):** policy enforcement (AEGIS), dataset version storage (MNEMOSYNE), pipeline execution itself (CHRONOS), ML model registry semantics (models appear in lineage only as nodes), and general observability/metrics backends (OTel/metrics remain in the Ops plane).

---

## 3. Palantir Benchmark — Voyant Today

Gap column semantics: **Have** = functionally equivalent exists in the live code path; **Partial** = real code exists but a scoped capability is missing or not production-grade; **Missing** = no implementation.

| # | Palantir implementation | Voyant today (file:line evidence, verified 2026-12-08) | Gap |
|---|---|---|---|
| 56 | Lineage computed by construction: transforms declare inputs/outputs; the lineage graph is a byproduct of execution | Best-effort lineage only: in-memory `LineageGraph` with `record_job_lineage` (`apps/governance/lib/lineage.py:290`) called from the Temporal ingest activity `record_lineage_activity` (`apps/worker/activities/ingest_activities.py:385-402`, wired at `apps/worker/workflows/ingest_workflow.py:97`). Its own docstring admits it is not production-grade ("For production scale (>1M nodes), migrate to a graph database", `apps/governance/lib/lineage.py:88-92`). Not emitted by transforms, actions, agents. | Partial |
| 56 | Standard lineage event interchange (Foundry exports lineage; industry expects OpenLineage) | No event schema, no export. Only the graph `to_json` dump (`apps/governance/lib/lineage.py:242`). | Missing |
| 56 | End-to-end graph: datasets→transforms→objects→actions→apps→agents | Node types limited to source/table/column/job/artifact (`apps/governance/lib/lineage.py:19-26`); no object, action, app, or agent nodes. A persisted `LineageNode` ORM model exists (`apps/governance/models.py:88`) but the live path uses the in-memory singleton (`apps/governance/lib/lineage.py:340-354`) served by `GET /governance/lineage/{urn}` (`apps/governance/api.py:1198`); graph lost on process restart. | Partial |
| 57 | Workflow Lineage / Dependency Service: widget, variable, agent provenance; dependency graph of an app's internals | No provenance model for app internals. `apps/dashboard_builder/models.py` defines `Dashboard` (:14) and `Widget` (:90) with no input/dependency declarations. | Missing |
| 57 | Refactor tooling: impact analysis and safe renames driven by the dependency graph | Data-only impact analysis exists (`get_impact_analysis`, `apps/governance/lib/lineage.py:217`) over the in-memory data graph; nothing for widgets/variables/agents, no refactor tooling. | Partial |
| 58 | Data expectations: declarative quality checks that fail builds and block bad data | Three pandas-level checks — `NullCheck` (`apps/ingestion/lib/quality_rules.py:49`), `RangeCheck` (:82), `UniqueCheck` (:127) — run via `QualityEngine.validate` (:155) on in-hand DataFrames. No expectations-as-code, no scheduling, no build gate, no row-level verdicts. Schema compatibility checks exist in `apps/governance/lib/schema_evolution.py` (`compare_schemas` :182, `CompatibilityReport` :153, DuckDB-backed `SchemaEvolutionRegistry` :294-308). | Partial |
| 58 | Quarantine pattern: failing rows are diverted to a quarantine dataset with reasons, not dropped | Nothing. Failures are counts in a `ValidationResult` dict (`apps/ingestion/lib/quality_rules.py:24-32`); rows are neither diverted nor retained. | Missing |
| 58 | Health monitoring views: per-dataset health, freshness, expectation history | No monitoring views. Quality results are returned per-call and not stored. | Missing |
| 59 | Alerting integrations: PagerDuty, Slack, email, on-call routing | `AlertRule` (`apps/core/alerting.py:29`) / `AlertNotification` (:145) models, `AlertEngine` (:282) with `evaluate_rule` (:295), threshold checks against the Prometheus registry (:374-409), delivery channels webhook / email / log only (`_deliver_notifications`, :510-545), REST router (:690). No PagerDuty Events API v2 client, no Slack-native (Block Kit) delivery, no on-call schedule/rotation. | Partial |
| 59 | Health-colored lineage graph: lineage view where nodes/edges carry health state | Lineage graph visualization exists (`dashboard/src/views/view-governance.ts:22-52` tab, fetch+render :327-355) but is uncolored by health; no health state to color by. | Missing |

**Totals: Have 0 · Partial 5 · Missing 5.**

---

## 4. Functional Requirements

Priority: **P0** = release blocker for v5; **P1** = required within the module's delivery window; **P2** = desirable, schedule-flexible. Every FR carries acceptance criteria (AC) testable by §8.

### 4.1 By-construction lineage (function 56)

**RFP-07-FR-001 — Lineage event schema (P0).** FATES shall define a lineage event schema aligned to OpenLineage (`Run`/`Job`/`Dataset` with facets) extended with ontology facets (object type, action type, agent session, eval run) and marking facets (input markings, result markings). Events SHALL record `eventType` (START/COMPLETE/FAIL), `eventTime`, run identity (including git SHA and dataset branch refs from MNEMOSYNE), job identity, and typed input/output datasets.
*AC:*
- AC1: Every documented facet round-trips (serialize→deserialize) losslessly against the golden-file suite.
- AC2: An event missing `runId`, `job.name`, or `inputs`/`outputs` is rejected by the validator with a machine-readable error code.
- AC3: Ontology and marking facets are namespaced extensions that do not break OpenLineage consumers (compat test in §8.2 IT-07-7).

**RFP-07-FR-002 — Emitter API on every write path (P0).** FATES shall provide a lineage emitter API (SDK-style: `emit_start`, `emit_complete`, `emit_fail`, plus a context-manager convenience) and every governed write path in Voyant shall call it: ingestion runs, HEPHAESTUS transforms (which **declare** inputs/outputs — provenance is a byproduct), action executor writes (`apps/ontology/action_executor.py`), function-runner executions, ML training/serving, agent tool calls (PYTHIA), no-code app action invocations, and webhook deliveries.
*AC:*
- AC1: For a scripted end-to-end scenario exercising ≥5 distinct write paths, the event log contains ≥1 COMPLETE event per write with correct input/output sets.
- AC2: Deleting any one emitter call makes the CI coverage test (FR-003) fail.
- AC3: Emitter failure never fails the business write (degrade to buffered retry per NFR-001).

**RFP-07-FR-003 — "Untracked write = red build" CI gate (P0).** FATES shall ship a CI audit test that instruments the ORM write path and asserts emitter coverage: any production write path that commits data without emitting a lineage event fails the build.
*AC:* A test fixture that adds a write without an emitter causes the CI job to fail with a message naming the offending write path; the full repo build is green only with complete coverage.

**RFP-07-FR-004 — Lineage graph service as derived index (P0).** FATES shall maintain a persistent lineage graph built by projecting the event log. The event log (Postgres; optional Kafka topic) is the source of truth; the graph SHALL be rebuildable from the log alone (drop + replay produces an identical graph by canonical hash).
*AC:*
- AC1: Given N synthetic events, a rebuild after dropping the graph yields a node/edge set whose canonical hash equals the incremental build.
- AC2: 3-hop upstream and downstream traversals return exact expected subgraphs including object, action, app, and agent node types.
- AC3: The graph serves tenant-scoped queries only (cross-tenant traversal impossible; NFR-005).

**RFP-07-FR-005 — Query and export interfaces (P1).** The lineage graph shall be queryable via REST and GraphQL (upstream/downstream/impact, filter by tenant, node type, time window) and exportable as (a) OpenLineage events and (b) a JSON-LD subgraph (interop with the portable ontology).
*AC:* A 3-hop query via REST and via GraphQL returns structurally identical subgraphs; an OpenLineage consumer (e.g. Marquez, in test harness) ingests the export and reconstructs the same job→dataset edges; JSON-LD export passes a JSON-LD 1.1 parser with the declared context.

**RFP-07-FR-006 — Marking facets on events (P0, AEGIS integration).** Every lineage event SHALL carry marking facets (markings of inputs and of the result) so that AEGIS's propagation engine (RFP-08-FR-002) can compute derived markings from the graph instead of assuming them.
*AC:* Given a chain A→B→C where A is `CONFIDENTIAL`, the events for B and C record `markings.inputs ⊇ {CONFIDENTIAL}`; AEGIS propagation tests consume FATES events without reaching into producer internals.

### 4.2 Workflow / dependency lineage (function 57)

**RFP-07-FR-007 — App-internal provenance (P1).** FATES shall model provenance for no-code app internals: each widget, variable, and event handler SHALL declare its dependencies (ontology queries, variables, other widgets, agent sessions), and these declarations SHALL be recorded as lineage nodes/edges of type `widget`, `variable`, `app`, `agent_session`.
*AC:* For a dashboard fixture with ≥3 widgets sharing a variable, the dependency query returns the exact widget→variable→query graph; removing a declared dependency changes the graph accordingly.

**RFP-07-FR-008 — Dependency-service queries and refactor tooling (P2).** FATES shall answer "what breaks if X changes?" for app internals (reverse-dependency query) and provide refactor tooling: safe-rename of a variable/query with a previewed impact set and atomic apply.
*AC:* A reverse-dependency query on a renamed variable lists exactly the widgets/handlers referencing it; the rename operation updates all references atomically and the impact preview matches the post-rename diff.

### 4.3 Data health (function 58)

**RFP-07-FR-009 — Expectations-as-code (P0).** FATES shall define declarative data expectations (null-rate, range, unique, referential, freshness, volume-drift, custom SQL expression) bound to datasets/columns, versioned in the repo or ontology, with severity (block/warn) and owner. Existing checks (`apps/ingestion/lib/quality_rules.py`) SHALL be expressed in the new format without behavior loss.
*AC:* An expectation file covering the three legacy check types executes against a fixture DataFrame/dataset and produces per-row (where applicable) and aggregate verdicts; an invalid expectation definition is rejected with a path-and-reason error.

**RFP-07-FR-010 — Build-failing data expectations (P0).** Expectations with severity `block` SHALL gate data builds: a failing expectation fails the CHRONOS-managed build/check job with a non-zero result and blocks promotion of the produced dataset version, exactly as "data expectations" do in Foundry builds.
*AC:* In a CI-like run, a dataset that violates a `block` expectation fails the check job, names the violated expectation, and the produced dataset version is not promoted; a `warn` violation passes with a recorded warning.

**RFP-07-FR-011 — Check scheduling (P1).** Health checks SHALL be schedulable: natively through CHRONOS (Temporal) timers and, where a customer already orchestrates with Apache Airflow, via an Airflow operator/adapter that runs the same expectation definitions and reports results back (see §6).
*AC:* The same expectation definition runs (a) on a Temporal schedule and (b) inside an Airflow DAG task in the test harness, producing identical verdicts.

**RFP-07-FR-012 — Quarantine pattern (P1).** On row-level expectation failure, FATES SHALL divert failing rows to a quarantine dataset (same schema + `_quarantine_reason`, `_quarantine_ts`, `_source_run` columns) instead of dropping them; quarantine datasets SHALL be lineage-tracked and re-injectable after remediation.
*AC:* A 100-row fixture with 3 violating rows yields an output dataset of 97 rows and a quarantine dataset of 3 rows whose reason column matches the violated expectation; re-injection moves rows back and emits lineage events for both directions.

**RFP-07-FR-013 — Health monitoring views (P1).** FATES SHALL expose per-dataset health state: current expectation status, freshness (time since last successful build/ingest), volume trend, and expectation run history — via REST and dashboard views.
*AC:* A dataset with a failing `block` expectation shows status `failing` with the offending expectation named; freshness updates within one check cycle of a successful run.

### 4.4 Alerting and health-colored lineage (function 59)

**RFP-07-FR-014 — Alert integrations (P1).** FATES shall extend the existing alert engine (`apps/core/alerting.py`) with first-class delivery channels: **PagerDuty** (Events API v2, dedup keys, resolve), **Slack** (Block Kit messages, channel routing), and **email** (existing), plus generic webhook (existing). Alert rules SHALL be expressible on health/expectation state, freshness, and metric thresholds; notification lifecycle (firing/acknowledged/resolved) SHALL be preserved across channels.
*AC:* An integration-test harness (recorded HTTP fixtures) proves: a `block` expectation failure fires one PagerDuty incident with a stable dedup key and resolves it on recovery; a Slack message renders rule name, dataset, severity, and deep link; duplicate firing within cooldown does not re-notify (`is_in_cooldown`, `apps/core/alerting.py:137`).

**RFP-07-FR-015 — Health-colored lineage graph (P1).** The lineage visualization SHALL color nodes and edges by health state (healthy / warn / failing / stale / unknown) sourced from FR-013, with drill-down to the failing expectation and quarantine samples.
*AC:* In the dashboard lineage view, a failing dataset renders in the failing color within one refresh of the failure; clicking the node reveals the violated expectation identifier; a node with no health data renders `unknown` (never silently `healthy`).

### 4.5 Requirements summary

| FR | Title | Priority | Depends on |
|---|---|---|---|
| RFP-07-FR-001 | Lineage event schema (OpenLineage-aligned) | P0 | — |
| RFP-07-FR-002 | Emitter API on every write path | P0 | FR-001, HEPHAESTUS I/O declarations |
| RFP-07-FR-003 | "Untracked write = red build" CI gate | P0 | FR-002 |
| RFP-07-FR-004 | Lineage graph service as derived index | P0 | FR-001 |
| RFP-07-FR-005 | Query/export interfaces (REST/GraphQL/OpenLineage/JSON-LD) | P1 | FR-004 |
| RFP-07-FR-006 | Marking facets on events | P0 | FR-001, AEGIS FR-002 |
| RFP-07-FR-007 | App-internal provenance (widget/variable/agent) | P1 | FR-004 |
| RFP-07-FR-008 | Dependency queries + refactor tooling | P2 | FR-007 |
| RFP-07-FR-009 | Expectations-as-code | P0 | — |
| RFP-07-FR-010 | Build-failing data expectations | P0 | FR-009, CHRONOS |
| RFP-07-FR-011 | Check scheduling (CHRONOS + Airflow adapter) | P1 | FR-009 |
| RFP-07-FR-012 | Quarantine pattern | P1 | FR-009 |
| RFP-07-FR-013 | Health monitoring views | P1 | FR-009 |
| RFP-07-FR-014 | Alert integrations (PagerDuty/Slack/email) | P1 | FR-013 |
| RFP-07-FR-015 | Health-colored lineage graph | P1 | FR-013, FR-004 |

---

## 5. Non-Functional Requirements (ISO/IEC 25010)

| Ref | Quality characteristic (25010) | Requirement | Concrete target |
|---|---|---|---|
| RFP-07-NFR-001 | Performance efficiency | Event emit overhead on the write path | ≤ 5 ms p95 per emit call (async, non-blocking); emitter failure never fails the business write (degrade to buffered retry) |
| RFP-07-NFR-002 | Performance efficiency | Graph traversal latency | 3-hop upstream/downstream query ≤ 250 ms p95 at 10M nodes / 40M edges (reference hardware in test plan §8.5) |
| RFP-07-NFR-003 | Reliability | Event durability | No event loss on process crash (write-ahead persistence before ack); replay-rebuild equivalence per FR-004 |
| RFP-07-NFR-004 | Reliability | Expectation engine determinism | Same data + same expectation ⇒ identical verdicts across runs and across DuckDB/Trino runners (parity suite) |
| RFP-07-NFR-005 | Security | Tenant isolation | Lineage queries are tenant-scoped at the service layer; cross-tenant traversal is impossible (tested by adversarial suite, §8.4) |
| RFP-07-NFR-006 | Security | Marking awareness | Lineage exports never expose node payloads for nodes the requesting principal is not cleared for (facet-level redaction delegated to AEGIS policy) |
| RFP-07-NFR-007 | Maintainability | Rebuildability | Full graph rebuild from event log at ≥ 50k events/s on reference hardware |
| RFP-07-NFR-008 | Portability | Open formats | OpenLineage JSON and JSON-LD 1.1 are the only interchange formats; no proprietary lineage format exists |
| RFP-07-NFR-009 | Functional suitability | Expectation coverage | ≥ 8 expectation types per FR-009 shipped in v1 |
| RFP-07-NFR-010 | Usability | Actionability | Every failing health state is reachable in ≤ 2 clicks from the lineage view to the failing rows |

---

## 6. Technology Selection (ASF-first) & Exceptions

| Concern | Selection | Governance / status (verified 2026-12-08) | Rationale |
|---|---|---|---|
| Metadata & lineage store | **Apache Atlas** | ASF top-level (since 2017-06); active — 2.5.0 released 2026-04-30, 2.6.0 RCs 2026-09 | ASF-standard metadata/lineage catalog; type system maps to Voyant's dataset/transform/action entities; REST + hooks. Kept as an optional mirror/interop target, not the source of truth (see below). |
| Check scheduling | **Apache Airflow** | ASF top-level; active — 3.4.0 released 2026 | ASF-standard scheduler for expectation/check jobs; Airflow's OpenLineage integration gives interop with customer-orchestrated DAGs. Native scheduling runs on CHRONOS (Temporal); Airflow is the external-orchestrator adapter. |
| Lineage event interchange | **OpenLineage** — Exception | LF AI & Data **Graduate** project (graduated 2023-09), Apache-2.0, non-ASF | See Exception E-07-1. |
| Emitter API / graph service | Custom (`apps/lineage`) | Voyant Apache-2.0 core | No ASF project provides ontology-extended, by-construction emission; this is the module's core IP. |
| Expectations engine | Custom (over DuckDB/Trino) | Voyant Apache-2.0 core | Reuses the two existing query runners; expectation DSL is Voyant-specific. |

### Exceptions — why no ASF option qualifies

**E-07-1 — OpenLineage (Linux Foundation, not ASF).** OpenLineage is the lineage-event **standard** and its client libraries are the lingua franca for lineage interchange (Airflow, dbt, Spark integrations exist). There is **no ASF equivalent**: Apache Atlas defines a metadata type system, not an open run-event interchange format, and no other ASF project maintains a lineage-event spec. Building a proprietary event schema would isolate Voyant's best strategic asset (portable lineage) from every existing consumer. Decision: the FATES emitter **emits OpenLineage events natively** with ontology/marking facets as namespaced extensions, and Atlas ingests them. This is the "faster/better than any ASF option" case: adopting the standard costs an integration and buys every OpenLineage consumer for free.

**E-07-2 — Graph storage (Neo4j/Neptune-class graph DB).** Deferred: the event log + derived index design targets 10M nodes on Postgres adjacency tables first (NFR-002 target). A dedicated graph database is an ASF-free zone anyway (no ASF graph DB at this maturity — TinkerPop is a library, not a store); revisit at scale milestones, keeping the service API stable.

---

## 7. Deliverables & Milestones

Estimates in engineer-weeks (ew). Dependencies named explicitly.

| Deliverable | Content | Deps | ew | Milestone |
|---|---|---|---|---|
| D-07.1 | Lineage event schema + validator + emitter API + golden files (FR-001) | — | 8 | M1 |
| D-07.2 | Emitters on all write paths + "untracked write = red build" CI gate (FR-002, FR-003) | D-07.1; HEPHAESTUS transform I/O declarations | 14 | M1 |
| D-07.3 | Lineage graph service: persistent derived index, replay-rebuild, REST/GraphQL, traversal (FR-004, FR-005) | D-07.1 | 12 | M1 |
| D-07.4 | Marking facets + AEGIS propagation contract (FR-006) | D-07.1; **AEGIS RFP-08** propagation engine | 4 | M1 |
| D-07.5 | App-internal provenance + dependency queries + refactor tooling (FR-007, FR-008) | D-07.3; dashboard_builder schema | 10 | M2 |
| D-07.6 | Expectations-as-code + build gate + quarantine (FR-009, FR-010, FR-012) | D-07.2; **CHRONOS RFP-03** run lifecycle | 14 | M2 |
| D-07.7 | Check scheduling (CHRONOS native + Airflow adapter) (FR-011) | D-07.6; CHRONOS | 6 | M2 |
| D-07.8 | Health monitoring views + alerting (PagerDuty/Slack/email) (FR-013, FR-014) | D-07.6 | 10 | M2 |
| D-07.9 | Health-colored lineage view + drill-down (FR-015) | D-07.3, D-07.8 | 6 | M2 |
| D-07.10 | OpenLineage export + JSON-LD subgraph export + Atlas mirror (FR-005) | D-07.3 | 6 | M2 |
| — | Integration tests, adversarial suite, docs, contingency (~15%) | all | 11 | M1–M2 |

**Total: ≈ 101 engineer-weeks** (~38 ew land in M1: the master plan's M1.b–M1.d lineage line items budget 34 ew, plus 4 ew of marking-facet work shared with M1.e; the remainder lands in M2). Scope-cut order if needed: D-07.5 → D-07.7 (Airflow adapter) → D-07.9, per the master plan's descope guidance.

**Estimate basis:** each deliverable is sized as design + implementation + unit/integration tests + docs for one experienced engineer; contingency ≈15% covers cross-module coordination (AEGIS/FATES contract work is the highest-variance item). Estimates are labeled planning numbers, not measurements.

**Cross-module integration points:** MNEMOSYNE (RFP-06) supplies dataset branch/snapshot refs recorded in event `inputs[].facets.version`; AEGIS (RFP-08) consumes events for marking propagation and returns marking facets for redaction; PYTHIA (RFP-09) emits agent-session events per tool call.

### 7.1 Milestone gates (exit criteria per phase)

| Gate | Exit criteria (all must hold) |
|---|---|
| M1 exit | FR-001…FR-006 accepted; "untracked write = red build" CI gate live and repo green; 3-hop traversal incl. object/action/agent nodes (FR-004); marking facets consumed by AEGIS propagation tests |
| M2 exit | FR-007…FR-015 accepted; build-failing expectations gate a real CHRONOS build; quarantine round-trip green; PagerDuty + Slack fixtures green; health-colored lineage demoed end-to-end |
| GA (module) | Traceability matrix (§8.6) complete; NFR targets measured on the reference profile (not estimates); migration of `apps/governance/lib/lineage.py` consumers complete |

---

## 8. Acceptance Test Plan (ISO/IEC 29119-flavored)

**Levels (29119-4):** unit → integration → system → acceptance. All tests are repo CI jobs; no manual-only acceptance.

### 8.1 Unit tests
Schema validation (valid/invalid facet matrix), emitter serialization, expectation evaluation per type (including null/empty edge cases), quarantine split logic, alert cooldown state machine.

### 8.2 Integration tests
- **IT-07-1 Emitter coverage:** scripted scenario through ≥5 write paths; assert event completeness and correctness of inputs/outputs (FR-002).
- **IT-07-2 Rebuild equivalence:** incremental build vs drop-and-replay canonical hash equality (FR-004).
- **IT-07-3 Runner parity:** identical expectation verdicts on DuckDB and Trino fixtures (NFR-004).
- **IT-07-4 Quarantine round-trip:** divert → inspect → re-inject with lineage in both directions (FR-012).
- **IT-07-5 Alert delivery:** recorded-HTTP fixtures for PagerDuty (fire/ack/resolve/dedup), Slack render, email; cooldown suppression (FR-014).

### 8.3 System tests
Full E2E: ingest → transform → object write → agent tool call → dashboard widget; assert one connected lineage graph across all six layers (FR-002, FR-007), health state propagating to the colored view (FR-015), and a `block` expectation failing the build mid-scenario (FR-010).

### 8.4 Adversarial / security tests (AEGIS coordination)
Cross-tenant lineage traversal attempts (expect 404/403, never data); export redaction of uncleared facets (NFR-006); emitter spoofing (a forged event with mismatched run identity is rejected by the validator).

### 8.5 Performance tests
Emit overhead (NFR-001) and traversal latency (NFR-002) on the documented reference hardware profile (recorded in the test harness README); replay throughput (NFR-007).

### 8.6 Traceability
Each FR's AC is bound to at least one test ID in the matrix below; the matrix is checked by CI (29119-1 clause on traceability to requirements).

| FR | Priority | Test IDs |
|---|---|---|
| RFP-07-FR-001 | P0 | UT-schema-*, IT-07-1 |
| RFP-07-FR-002 | P0 | IT-07-1, IT-07-3(system), ST-07-E2E |
| RFP-07-FR-003 | P0 | CI-gate-07 (negative fixture) |
| RFP-07-FR-004 | P0 | IT-07-2, PERF-07-2 |
| RFP-07-FR-005 | P1 | IT-07-6 (REST/GraphQL parity), IT-07-7 (OpenLineage/JSON-LD export) |
| RFP-07-FR-006 | P0 | IT-07-8 (marking facets), AEGIS IT-08-1 (consumer contract) |
| RFP-07-FR-007 | P1 | IT-07-9 (widget/variable graphs) |
| RFP-07-FR-008 | P2 | IT-07-10 (reverse-dependency + rename) |
| RFP-07-FR-009 | P0 | UT-expect-*, IT-07-11 (legacy-check parity) |
| RFP-07-FR-010 | P0 | IT-07-12 (build gate block/warn) |
| RFP-07-FR-011 | P1 | IT-07-13 (Temporal + Airflow verdict parity) |
| RFP-07-FR-012 | P1 | IT-07-4 |
| RFP-07-FR-013 | P1 | IT-07-14 (health state + freshness) |
| RFP-07-FR-014 | P1 | IT-07-5 |
| RFP-07-FR-015 | P1 | IT-07-15 (color/drill-down), ST-07-E2E |

---

## 9. Out of Scope (explicit)

- Policy enforcement, markings lattice, access control (AEGIS, RFP-08) — FATES only **records** marking facets and **exposes** the graph.
- Dataset version storage, branching, snapshot semantics (MNEMOSYNE, RFP-06).
- Pipeline execution, runners, retries (CHRONOS, RFP-03) — FATES consumes their declared I/O.
- ML experiment tracking, model registry, drift detection (a removed drift module is **not** being revived under FATES; health checks may assert model-input data quality only).
- General metrics/traces backends (Prometheus/OTel remain Ops-plane); PagerDuty **on-call schedule management** (alerting integration only, FR-014).
- A full graph query language (Gremlin/SPARQL) — REST/GraphQL traversal only in v1.

---

## 10. Appendix

### 10.1 Interfaces

**Consumed:** HEPHAESTUS transform declarations (inputs/outputs); CHRONOS run lifecycle + scheduling; MNEMOSYNE dataset refs (branch/snapshot); AEGIS marking policy (for facet redaction); ORM write events (for the CI coverage gate); Prometheus registry (`apps/core/alerting.py:374-409` today).

**Provided:** lineage emitter SDK (Python first); lineage event log (Postgres, optional Kafka topic); graph query REST/GraphQL (`/governance/lineage` successor under `apps/lineage`); OpenLineage HTTP export; JSON-LD subgraph export; health-state API (FR-013); alerting API (extends `get_alerting_router`, `apps/core/alerting.py:690`); marking-propagation input events (to AEGIS); agent-session lineage hooks (to PYTHIA).

**Migration note:** the in-memory `LineageGraph` (`apps/governance/lib/lineage.py`) and its REST endpoint (`apps/governance/api.py:1198`) are superseded by `apps/lineage`; the dashboard lineage tab (`dashboard/src/views/view-governance.ts`) rebinds to the new API. The legacy path stays green until cutover, then is removed (no dual-write beyond the migration window).

### 10.2 Open questions / unverifiable at publication

1. **Airflow vs CHRONOS boundary (FR-011).** Two schedulers risk split-brain. Proposal: CHRONOS is the only *native* scheduler; Airflow support is an adapter that reports into FATES. Needs an ADR before D-07.7.
2. **Atlas depth.** Whether Apache Atlas is shipped as an optional mirror (interop with Hadoop-lineage consumers) or omitted from the default profile. Atlas's Hadoop-era operational weight (verified active but "moderate activity", board minutes 2026-06-17) argues for optional; decide before D-07.10.
3. **Event log transport.** Kafka topic in the default profile or Postgres-only with Kafka as an optional sink (affects air-gap profile size).
4. Palantir's internal "Dependency Service" refactoring API surface is not publicly documented; FR-008's tooling is scoped from observed Foundry behavior (preview-impact rename), not from a published Palantir spec — **unverifiable claim flagged**.
5. The 10M-node / 40M-edge latency target (NFR-002) is an engineering estimate pending a measured baseline on the M2 reference profile.

### 10.3 Naming map

| Codename | RFP | Role | Master plan section |
|---|---|---|---|
| FATES | RFP-07 | Computed lineage + data health | §3.4 (Computed Lineage Service) |
| CHRONOS | RFP-03 | Orchestration / pipeline execution | §3.3, M2.d–M2.f |
| MNEMOSYNE | RFP-06 | Dataset versioning, co-branching | §3.3, M2.b–M2.c |
| AEGIS | RFP-08 | Security & governance | §3.5 |
| PYTHIA | RFP-09 | Agent platform | §3.6 |

### 10.4 Glossary

| Term | Meaning in this RFP |
|---|---|
| By-construction lineage | Provenance emitted by the write path from declared transform inputs/outputs — never scraped from logs or inferred |
| Derived index | The lineage graph: rebuildable projection of the event log; never the source of truth |
| Data expectation | Declarative dataset assertion (null-rate, range, unique, referential, freshness, volume, custom) with severity block/warn |
| Quarantine dataset | Companion dataset holding rows that failed row-level expectations, with reason columns; re-injectable after remediation |
| Marking facet | Event field carrying the markings of inputs/result (consumed by AEGIS propagation) |
| Health state | Aggregated per-dataset status: healthy / warn / failing / stale / unknown |
| OpenLineage | LF AI & Data Graduate open standard for lineage run/job/dataset events |
