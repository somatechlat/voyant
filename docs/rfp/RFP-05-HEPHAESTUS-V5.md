# RFP-05 — HEPHAESTUS, Pipeline & Build Forge — Build Specification

**Document ID:** VOYANT-RFP-05-HEPHAESTUS-V5
**Version:** 5.0.0
**Date:** 2026-12-08
**Status:** Active
**Owner:** Voyant Platform Team
**Compliance:** ISO/IEC/IEEE 29148:2018 (requirements) · ISO/IEC 25010:2011 (quality) · ISO/IEC/IEEE 29119-1:2013 (testing)
**Series:** Voyant v5 Build Specifications (RFP-05 of 06). Companion docs: RFP-03 CHRONOS (orchestration), RFP-04 HERMES (integration), RFP-06 MNEMOSYNE (data foundation), RFP-07 FATES (lineage), RFP-08 AEGIS (security).
**Program spine:** `docs/plans/2026-12-08-VOYANT-V5-OPEN-PALANTIR-MASTER-PLAN.md` (VOYANT-V5-MASTER-PLAN-5.0.0)

| Rev | Date | Author | Change |
|-----|------|--------|--------|
| 5.0.0 | 2026-12-08 | Voyant Platform Team | Initial issue. Post-cleanup baseline (2026-12-08 audit). |

**Evidence convention:** every "Voyant today" claim cites `file:line` verified by reading the repository on 2026-12-08 (post-cleanup working tree). The pipeline **execution facade and step-run model were removed** 2026-12-08 (migration `apps/pipelines/migrations/0002_remove_pipelinesteprun.py`; run endpoints `trigger_run`/`cancel_run`/`list_step_runs` deleted from `apps/pipelines/api.py`). Nothing in this document describes that removed code as existing. What remains real is authoring, DAG validation, and the transform catalog.

---

## 1. Module Charter

**Codename — HEPHAESTUS.** In the Voyant sight/oracle naming strategy, HEPHAESTUS is the divine smith: the god who *builds* — forges, workshops, automata, and the crafted things that gods and heroes depend on. The Pipeline & Build Forge is the workshop: where raw material (data + code) is shaped through declared, repeatable, inspectable builds.

**Mission.** Turn Voyant's pipeline authoring into a **real build system for data**: declarative transforms with declared inputs/outputs, a visual DAG builder with pre-merge schema validation, notebooks and Git-backed repositories, incremental builds that rebuild only what is affected, merge tooling for data+logic, and streaming/always-on pipelines — with every run bound to dataset snapshots (MNEMOSYNE) and every write emitting lineage (FATES).

**Boundaries.**
- HEPHAESTUS owns: transform specifications, build/run semantics, DAG validation and merge tooling, notebook/Git authoring surfaces, incremental build resolution, run catalog records.
- HEPHAESTUS does **not** own: dataset versioning/branching storage (MNEMOSYNE RFP-06 — items 25/26 below are **interface-only** here), durable orchestration internals (CHRONOS RFP-03 — HEPHAESTUS submits run lifecycles to it), ingestion (HERMES RFP-04), lineage graph construction (FATES RFP-07).
- The execution engine specified here is **new build** — the fake execution removed 2026-12-08 is never a baseline; `apps/pipelines/transforms.py` and `validator.py` are the real kernel we build around.

---

## 2. Palantir Benchmark — Function-by-Function

Numbers (#) follow the Palantir function list (22–29 for this module). Gap values: **Have** / **Partial** / **Missing**; **Interface** = owned by MNEMOSYNE (RFP-06), consumed here.

| # | Palantir implementation | Voyant today (file:line evidence, verified 2026-12-08) | Gap |
|---|---|---|---|
| 22 | **Visual DAG builder with pre-merge schema validation** | Real visual builder: `dashboard/src/views/view-pipelines.ts` (1,028 lines; SVG canvas, node palette incl. transform/export steps `:99-107`, pan/zoom `:170-172`, transform catalog fetch `:213`). Real DAG validation: `apps/pipelines/validator.py:74` `validate_dag` (topological sort `:167`, cycle detection `:214`, config validation `:291`). Schema check exists but is **warning-only and static**: `validator.py:254` `_check_schema_compatibility` compares `TransformRegistry` input/output schema types and adds a *warning* — no data-aware validation, not enforced as a merge gate. | Partial |
| 23 | **Declarative code transforms** (Palantir `@transform`, inputs/outputs declared) in Python/SQL | Real transform kernel but *library-style*, not declarative-code: `apps/pipelines/transforms.py:25` `TransformBase` (with `input_schema`/`output_schema`), `:80` Filter, `:145` Map, `:211` Join, `:293` Aggregate, `:380` Sort, `:425` Dedup, `:473` Flatten, `:541` `TransformRegistry` — all pandas-backed. No user-authored transform functions with declared I/O (the sandboxed function runner `apps/ontology/function_runner.py:138` exists but is for ontology properties). No SQL transforms. | Partial |
| 24 | **Notebook environments + Git-backed repositories** | Nothing. No notebook/Jupyter/Zeppelin code in `apps/` (verified by search). No Git-backed repository service; `sdk/`/`cli/` are clients, not repos. | Missing |
| 25 | **Transactional dataset versioning** *(MNEMOSYNE's — interface only)* | Interface target: MNEMOSYNE RFP-06 commit/snapshot API. Underlying primitives today: `apps/ontology/time_travel.py:312` `TimeTravelService.list_versions` (read-side, via Trino's `$snapshots` metadata table). The former Iceberg REST catalog client (`apps/core/lib/iceberg.py`) was removed 2026-12-09 — unbacked (no deployed catalog, no config). | Interface |
| 26 | **Data+code co-branching with per-branch builds** *(MNEMOSYNE's — interface only)* | Interface target: MNEMOSYNE release manifest (dataset snapshot + git SHA + ontology version). Today there is no dataset branching at all; ontology branching is in-memory (`apps/ontology/branching.py:188-198`). | Interface |
| 27 | **Merge tooling** (diffs, conflicts, merge branches) | Ontology-level only and in-memory: `apps/ontology/branching.py:289` `diff_branches` (SchemaDiff `:83`), `:344` `merge_branch` (MergeResult `:148`); scenario sandbox `apps/ontology/scenarios.py:319` `compare_with_base`, `:419` `merge_to_main`. No pipeline-logic merge, no data merge, no conflict UI. | Partial |
| 28 | **Incremental build system** (only affected jobs rebuild) | Nothing — no execution engine exists (run facade removed 2026-12-08; residual run-record model `apps/pipelines/models.py:165` `PipelineRun` has no execution endpoints or worker behind it). | Missing |
| 29 | **Streaming / always-on pipelines** | Real streaming exists *outside* the pipeline system: `apps/streaming/workflow.py:48` `StreamingJobWorkflow` (Temporal-run Flink jobs), `windowed_job.py`/`windowed_aggregation.py`, `kafka_io.py:47/95`, plus polling CDC capture (`apps/streaming/cdc.py`). Pipelines (`apps/pipelines`) are strictly batch-authored DAGs with no always-on semantics. | Partial |

**Counts: Have 0 · Partial 4 · Missing 2 · Interface 2.**

---

## 3. Functional Requirements

Priority: **P0** = module acceptance (v5 GA); **P1** = design-partner GA; **P2** = roadmap.

### 3.1 Declarative Transforms (#23)

- **RFP-05-FR-001 (P0) — Declarative transform specification.** Every transform SHALL be a spec declaring **inputs and outputs** (dataset refs + schema), parameters, and code reference (Python function, SQL statement, or registered catalog transform). Lineage is derived from these declarations (principle P4); undeclared I/O is a validation error.
  - AC1: A spec with an undeclared read/write is rejected at validation with an actionable error.
  - AC2: The existing catalog transforms (`transforms.py` Filter…Flatten) are expressible in the spec format with zero behavior change (golden-output parity tests).
- **RFP-05-FR-002 (P0) — Python transform runtime.** User-authored Python transforms SHALL execute in the sandboxed runner (extend `apps/ontology/function_runner.py` / `apps/core/lib/python_sandbox.py` patterns) with typed I/O checked at build time (Apache Arrow schemas) and runtime.
  - AC1: A transform attempting filesystem/network access outside declared channels is denied (AEGIS policy).
  - AC2: Type-mismatch between declared and actual output schema fails the run before commit.
- **RFP-05-FR-003 (P0) — SQL transform runtime.** SQL transforms SHALL be validated and planned before execution (Apache Calcite), then executed on the configured runner (FR-005) with policy injection (RLS/column-masking per `apps/core/lib/trino.py:219` `execute_with_governance`, `:279` `_inject_rls_filters`).
  - AC1: Invalid SQL rejected at authoring with parse/validation errors, not at run time.
  - AC2: A masked-column policy applies identically in SQL transforms and pandas transforms (AEGIS conformance suite).

### 3.2 Execution Engine & Run Catalog (#28 foundations)

- **RFP-05-FR-004 (P0) — Build/run lifecycle on CHRONOS.** Pipeline runs SHALL be durable executions submitted to CHRONOS (RFP-03): states (queued/running/succeeded/failed/cancelled/timeout), retries with backoff, per-step checkpoints, and resume-from-checkpoint. The residual `PipelineRun` model (`apps/pipelines/models.py:165`) is superseded by a run catalog record tied to the execution engine (or removed by migration — decision recorded in the module ADR).
  - AC1: SIGKILL mid-run → resume from last checkpoint → no partial commit (atomic snapshot per step via MNEMOSYNE).
  - AC2: All run states observable via API and the DAG run viewer (FR-008).
- **RFP-05-FR-005 (P0) — Runners: DuckDB + Trino, one spec.** The same transform spec SHALL execute on (a) a single-node DuckDB runner (dev/edge/small data) and (b) a distributed Trino runner (scale), with a parity conformance suite. A **Spark runner is a pluggable P2** (see §5 consistency note) behind the same runner SPI.
  - AC1: Parity suite: ≥ 20 specs produce identical results on both runners (row-set equality).
  - AC2: Runner selection is declarative per pipeline/step, with documented size boundaries.
- **RFP-05-FR-006 (P0) — Run catalog + snapshot binding.** Every run SHALL record: input snapshot refs, output snapshot refs, code SHA + branch, ontology version, parameters, metrics. Runs emit lineage events (FATES) from these records — no manual lineage entry anywhere.
  - AC1: Given a run id, its complete build context is reconstructable (the "what did this decision know and what code made it" query).
- **RFP-05-FR-007 (P0) — Backfills.** Parameterized re-execution over historical windows with the same code SHA, producing new snapshots (never mutating old ones).
  - AC1: Backfill over 30 partitions creates 30 verifiable snapshot sets, each lineage-linked.

### 3.3 Incremental Builds (#28)

- **RFP-05-FR-008 (P1) — Affected-subgraph rebuilds.** Given a change (new input snapshot, code change, transform config change), the build system SHALL compute the affected DAG subgraph via content addressing (dataset snapshot IDs + spec hashes as build fingerprints) and rebuild only that subgraph.
  - AC1: Touching one leaf input in a 50-node DAG triggers ≤ the computed affected set (exactness asserted against a brute-force oracle in tests).
  - AC2: Fingerprints are stable across processes (no hash-order nondeterminism).
- **RFP-05-FR-009 (P1) — Branch-fallback build resolution.** Builds resolve dataset refs on the current branch; when absent, resolution falls back per the MNEMOSYNE branch-fallback contract (parent branch → main), with the resolution recorded in the run record.
  - AC1: A branch without its own copy of a dataset builds against the fallback and the run record names the resolved ref.

### 3.4 Visual Builder & Merge Tooling (#22, #27)

- **RFP-05-FR-010 (P0) — Pre-merge schema validation as a gate.** `validate_dag` and `_check_schema_compatibility` (`validator.py:74`, `:254`) SHALL be upgraded from warning-only static checks to a **blocking, data-aware** pre-merge gate: schema profiles from MNEMOSYNE snapshots validate connected steps before merge/commit, and pipeline import (`apps/pipelines/api.py:420`) runs the same gate.
  - AC1: A schema-breaking edge change blocks merge with a diff-style error report; the warning-only path no longer silently passes.
  - AC2: Gate runs in CI for pipeline-definition changes (scripted, no human in the loop).
- **RFP-05-FR-011 (P1) — Merge tooling.** Branch diff and merge for pipeline logic (specs, transform code, configs) with conflict detection and a reviewable diff UI; coordinated with MNEMOSYNE's data+ontology merge under one command (co-branching, RFP-06 FR-006).
  - AC1: Conflicting step edits produce an enumerated conflict list; merge is refused until resolved.
  - AC2: Pipeline logic merge + dataset merge + ontology merge execute as one transactional release (release manifest, RFP-06).
- **RFP-05-FR-012 (P1) — DAG run viewer.** Read-only execution view: run status per node, per-node data diffs (snapshot compare via MNEMOSYNE), lineage links. (Per master plan §3.3: read-only execution viewer first; editable builder hardening follows.)

### 3.5 Notebooks & Git-backed Repositories (#24)

- **RFP-05-FR-013 (P1) — Notebook environments.** Ephemeral notebook sessions (Jupyter-server-based; Exception E-2) bound to a dataset branch, where notebook cells can be promoted into declarative transforms (FR-001) with declared I/O extracted from cell reads/writes.
  - AC1: Promote a 3-cell notebook → 3 transform specs that pass validation and run in a pipeline.
  - AC2: Notebook sessions are isolated, metered, and killable (AEGIS + metering hooks).
- **RFP-05-FR-014 (P1) — Git-backed repositories.** Pipeline/transform code and ODL live in Git-backed project repositories (branch protection, review, CI hooks); `voyant pipeline commit/branch/merge` CLI maps to Git + MNEMOSYNE refs (co-branching).
  - AC1: Creating a feature branch creates the paired dataset + ontology branches (one command; RFP-06 FR-006).
  - AC2: Every run records the Git SHA (FR-006) — unbuildable without one.

### 3.6 Streaming / Always-On Pipelines (#29)

- **RFP-05-FR-015 (P1) — Always-on pipeline mode.** Pipelines SHALL support a long-running mode over Kafka sources: continuous steps (windowed aggregates, pattern filters) wrapping the existing streaming machinery (`apps/streaming/windowed_job.py`, `workflow.py:48`) under the same spec format, run catalog, and lineage emission.
  - AC1: An always-on pipeline survives worker restart with no data loss and reports lag/throughput in the run viewer.
  - AC2: Bounded-lag SLO (p95 ≤ 30 s source→sink for the reference streaming spec) asserted in a soak test.

### 3.7 Cross-Cutting Build Requirements

- **RFP-05-FR-016 (P0) — Run authorization & tenancy.** Run trigger, backfill, and merge operations SHALL be permission-checked (AEGIS) with per-tenant quotas on concurrent runs and compute; runs execute under the triggering principal's identity (lineage and policy inherit it).
  - AC1: Over-quota trigger rejected with structured error; permission fuzz (AEGIS suite) shows no unauthorized run.
- **RFP-05-FR-017 (P1) — Spec registry & versioning.** Transform specs and pipeline definitions SHALL be versioned artifacts (Git SHA + spec hash); a run always references immutable spec versions — editing a pipeline never rewrites history of past runs.
  - AC1: Two runs of "the same pipeline" at different SHAs are distinguishable and independently reproducible.
- **RFP-05-FR-018 (P0) — Run observability.** Per-run and per-step metrics (rows in/out, duration, retries, bytes) exposed via API + OTel; step logs correlated with run IDs.
  - AC1: A failed step's cause is diagnosable from run record + logs alone (drill recorded).
- **RFP-05-FR-019 (P1) — Metering hooks.** Compute-seconds per runner and per run SHALL feed the metering module (master plan §3.8-3) — the pricing model depends on it.
  - AC1: Metered compute reconciles ±1% with synthetic-load ground truth (shared test with M5 metering).
- **RFP-05-FR-020 (P2) — Deterministic randomness & environment capture.** Runs record engine versions (DuckDB/Trino/Arrow), and seeds are explicit — part of the reproducibility contract (§4).

---

## 4. Non-Functional Requirements (ISO/IEC 25010)

| Subcharacteristic | Requirement | Concrete target |
|---|---|---|
| Performance efficiency — time behavior | Step overhead | Framework overhead ≤ 5 s per step for 1M-row pandas steps on the DuckDB runner; measured in the parity suite |
| Performance efficiency — capacity | Scale tier | 100 GB-class workload succeeds on the Trino runner within the budget fixed by the M2-scale ADR (budget set from spike measurements — no invented number) |
| Reliability — fault tolerance | Kill/resume | SIGKILL at any step boundary (and inside checkpointed steps) resumes with zero partial commits (FR-004 AC1) |
| Reliability — reproducibility | Deterministic builds | Same (input snapshots + code SHA + spec) ⇒ byte-identical output snapshots on the DuckDB runner (hash-equal; master plan M2 gate) |
| Security — isolation | Transform sandboxing | No undeclared filesystem/network access; attempts denied and audited (FR-002) |
| Security — authorization | Governance parity | SQL and pandas transforms enforce identical RLS/column-mask policy (FR-003 AC2) |
| Compatibility — interoperability | Runner parity | Result equality across runners (FR-005 AC1); Arrow schemas as the interchange contract |
| Maintainability — modularity | Runner SPI | New runner implementable without core changes (Spark runner as the proving case) |
| Maintainability — testability | Coverage | ≥ 65% on `apps/pipelines` + new engine packages at module GA |
| Portability | Specs as data | Pipeline specs are plain JSON/YAML + code in Git; exportable and rebuildable outside the platform (anti-lock-in, master plan §4.2-1) |

---

## 5. Technology Selection (ASF-first)

| Component | Chosen | Foundation status | Justification |
|---|---|---|---|
| SQL validation & planning | **Apache Calcite** | ASF **top-level** | The standard SQL parser/validator/planner; gives dialect handling + rel-node planning for SQL transforms (FR-003) without writing a SQL frontend |
| In-memory interchange | **Apache Arrow** | ASF **top-level** | Typed schema contract shared across runners, HERMES inference, MNEMOSYNE commits; zero-copy where possible |
| Visual ETL metadata interchange | **Apache Hop** pipeline metadata (import/export adapter) | ASF **top-level** (graduated 2022-01) | Mature open visual-ETL metadata; we keep our native DAG model but interchange with Hop pipelines instead of inventing another format; Hop execution is an optional adapter (P2) |
| Batch compute — scale tier | **Apache Spark** runner (pluggable, P2) | ASF **top-level** | Reserved for Spark-class workloads behind the runner SPI; consistent with master plan §5.8 ("Spark-scale is a partner/cloud integration" — shipped as an optional runner, not core) |
| Batch compute — core (small/medium) | **DuckDB + pandas** (existing `transforms.py`) | DuckDB Labs, MIT — **Exception E-1** | Sub-second startup, embedded, zero cluster ops; covers dev/edge/≤100GB-class with Trino; the master plan M2 gate builds on this runner |
| Distributed query | **Trino** (existing `apps/core/lib/trino.py`) | Trino Software Foundation — **Exception E-1b** | Already integrated with governance hooks (`execute_with_governance :219`); mandated as core infra (RULES.md §10) |
| Durable orchestration | **CHRONOS (RFP-03) over Temporal** | Temporal not ASF; mandated (RULES.md §10) | **Exception E-3** (RFP-04 §5) |
| Notebooks | **Jupyter** (jupyter-server + kernels) | NumFOYS, BSD-3 — **Exception E-2** | |
| Code repositories | **Git** | Software Freedom Conservancy (not ASF) — **Exception E-4** | |

### Exceptions & why no ASF option qualifies

- **E-1 / E-1b DuckDB+Trino (core compute) and pandas transforms.** Chosen over Spark for the core runner because: embedded single-binary execution (DuckDB) matches laptop/edge/air-gap targets (P9), sub-second cold start vs. cluster scheduling, and pandas reuse of the 589-LOC real transform kernel (`transforms.py`) with zero rewrite. Apache Spark is the only serious ASF batch engine and it is **still selected for the scale tier** (pluggable runner, P2); for the 0–100 GB envelope the exception satisfies "faster/better than any ASF option" (startup, ops cost, air-gap fit). Trino (existing, RULES-mandated) covers the distributed tier; Apache Drill exists as an ASF federated engine but is materially less active and slower on the target workloads — not competitive.
- **E-2 Jupyter (notebooks).** Apache Zeppelin (ASF TLP) is the ASF option; it is slower-moving, its notebook format is not the ecosystem interchange, and design partners' data teams expect `.ipynb` + kernel ecosystem. Jupyter-server is BSD-3, NumFOYS-governed (neutral foundation). Qualifies as better than any ASF option on ecosystem and velocity.
- **E-3 Temporal** — see RFP-04 §5 E-3 (RULES.md §10 mandate; consumed via CHRONOS only).
- **E-4 Git.** No ASF SCM qualifies (Apache Allura's Git integration is retired/incubator history; there is no ASF version-control system). Git is neutral-foundation (Software Freedom Conservancy), GPL-2.0, and is itself the co-branching substrate (code branches pair with dataset branches). JGit/Dulwich bindings chosen by implementation convenience; both permissively licensed.

**Consistency note (master plan alignment):** master plan §3.3/§5.8 says "We will NOT build Spark or Flink compute engines; DuckDB+Trino cover dev→100GB-class; Spark-scale is a partner/cloud integration." This RFP reconciles by defining the **runner SPI** with DuckDB+Trino as core deliverables (P0) and Spark as a **pluggable, partner-deliverable P2 runner**, not core scope. If the master plan is read as forbidding even a partner Spark runner, delete FR-005's Spark sentence; the SPI keeps the door open regardless.

---

## 6. Deliverables & Milestones

Effort in engineer-weeks (ew), P90 basis ±25%.

| # | Deliverable | ew | Depends on | Exit gate |
|---|---|---|---|---|
| P1 | Transform spec format + Python runtime + catalog parity (FR-001/002) | 10 | CHRONOS (RFP-03) run API; AEGIS sandbox policy | Golden-output parity on Filter…Flatten |
| P2 | SQL transforms + Calcite validation/planning (FR-003) | 8 | P1, AEGIS policy injection | Invalid-SQL + masked-column ACs green |
| P3 | Execution engine: run lifecycle, checkpoints, run catalog (FR-004/006/007) | 10 | CHRONOS; MNEMOSYNE (RFP-06) commit API; FATES (RFP-07) | SIGKILL/resume + run-context ACs green |
| P4 | DuckDB runner + Trino runner + parity suite (FR-005) | 12 | P1–P3 | Parity suite green (≥20 specs) |
| P5 | Incremental build fingerprints + affected-subgraph + branch fallback (FR-008/009) | 8 | MNEMOSYNE refs + snapshot IDs | Oracle-checked exactness AC green |
| P6 | Pre-merge validation gate + DAG run viewer (FR-010/012) | 8 | P3, MNEMOSYNE snapshot compare | Blocking-gate AC green |
| P7 | Merge tooling for pipeline logic + one-command release merge (FR-011) | 6 | MNEMOSYNE co-branching (RFP-06) | Conflict ACs green |
| P8 | Notebooks + Git-backed repositories + promote-to-transform (FR-013/014) | 8 | P1, MNEMOSYNE co-branching | 3-cell promote AC green |
| P9 | Always-on streaming pipelines (FR-015) | 8 | P3, `apps/streaming` reuse | Restart/lag soak AC green |
| P10 | Test hardening, docs, FR→test matrix, ADRs (spec format, runner SPI) | 6 | all | §7 exit criteria |
| **Total (core)** | | **84 ew** | | |
| P11 *(optional, P2)* | Spark runner on the SPI (partner-deliverable) | 8 | P4 | Parity suite green on Spark |

Sequencing: P1→P2→P3→P4→{P5, P6}→{P7, P8, P9}→P10. P8 may parallelize P5/P6 after P3.

**Internal sub-milestones (dependency-driven order):**

| # | Content | ew | Exit check |
|---|---|---|---|
| P1.a | Spec format + JSON Schema + parser/validator | 4 | Undeclared-IO rejection green |
| P1.b | Python sandbox runtime + Arrow type checks | 4 | Sandbox denial + type-mismatch ACs green |
| P1.c | Catalog-transform parity (Filter…Flatten in spec format) | 2 | Golden-output parity green |
| P2.a | Calcite integration (parse/validate/plan) | 5 | Invalid-SQL-at-authoring AC green |
| P2.b | SQL execution on runners + policy injection | 3 | T-HEPHAESTUS-10 green |
| P3.a | Run lifecycle on CHRONOS (states, retries, checkpoints) | 5 | T-HEPHAESTUS-02 green |
| P3.b | Run catalog + snapshot/SHA binding + backfills | 5 | T-HEPHAESTUS-03 inputs green |
| P4.a | DuckDB runner (checkpointed steps) | 5 | Kill/resume per-step green |
| P4.b | Trino runner | 4 | Same-spec execution green |
| P4.c | Parity suite (≥20 specs, Arrow-arbitrated) | 3 | T-HEPHAESTUS-04 green |
| P5.a | Build fingerprints (content addressing) | 3 | Determinism tests green |
| P5.b | Affected-subgraph computation + fallback resolution | 5 | T-HEPHAESTUS-06 green |
| P6.a | Blocking pre-merge gate (data-aware schema profiles) | 4 | T-HEPHAESTUS-05 green |
| P6.b | DAG run viewer (status, per-node diffs, lineage links) | 4 | Playwright e2e green |
| P7.a | Pipeline-logic diff/merge + conflict records | 4 | T-HEPHAESTUS-07 green |
| P7.b | One-command three-way release merge (with MNEMOSYNE) | 2 | Combined AC green |
| P8.a | Git-backed project repos + `voyant pipeline branch/commit` | 4 | Co-branching AC green |
| P8.b | Notebook sessions + promote-to-transform | 4 | T-HEPHAESTUS-08 green |
| P9.a | Always-on mode over `apps/streaming` machinery | 5 | T-HEPHAESTUS-09 green |
| P9.b | Lag/throughput SLO instrumentation | 3 | Soak AC green |
| P10 | Test hardening, docs, FR→test matrix, ADRs | 6 | §7 exit criteria |

---

## 7. Acceptance Test Plan (ISO/IEC/IEEE 29119-flavored)

- **Test levels:** unit (spec parsing, fingerprints, Calcite validation), integration (transform ↔ runner ↔ MNEMOSYNE commits), system (multi-step DAGs in compose), acceptance (partner build scenarios).
- **Traceability:** every P0/P1 FR AC → ≥1 test (`tests/pipelines/test_frNNN_*` + `tests/hephaestus/`); FR→test matrix generated in CI (doc-truth gate).
- **Entry criteria:** baseline suite green; MNEMOSYNE commit/snapshot API available (contract tests, no mocks in production paths); CHRONOS run API stable.
- **Exit criteria (module GA):** all P0 ACs green; reproducibility drill (same inputs+SHA ⇒ hash-equal outputs) green on DuckDB runner; kill/resume drill green; parity suite green; 100 GB Trino scale drill within the ADR-fixed budget; incremental-build oracle comparison green.
- **Named system tests:** `T-HEPHAESTUS-01` undeclared-IO rejection; `T-HEPHAESTUS-02` SIGKILL/resume mid-DAG; `T-HEPHAESTUS-03` byte-reproducibility; `T-HEPHAESTUS-04` DuckDB↔Trino parity; `T-HEPHAESTUS-05` pre-merge schema gate blocks breaking change; `T-HEPHAESTUS-06` incremental rebuild exactness (vs brute force); `T-HEPHAESTUS-07` one-command three-way merge; `T-HEPHAESTUS-08` notebook promote→run; `T-HEPHAESTUS-09` streaming restart with zero loss; `T-HEPHAESTUS-10` policy parity SQL vs pandas.
- **Regression:** existing `apps/pipelines` tests and `tests/worker/*` Temporal tests remain green; removed-execution-facade tests stay deleted (no resurrection).

---

## 8. Out of Scope

1. **Dataset versioning/branching internals** — MNEMOSYNE (RFP-06); this module consumes commit/branch/manifest APIs only (items #25/#26 interface-only).
2. **Orchestration internals** (retries, timers, queues) — CHRONOS (RFP-03); HEPHAESTUS declares run lifecycles and consumes the API.
3. **Spark/Flink as core engines** — DuckDB+Trino core; Spark pluggable P2 (§5); Flink remains the streaming runtime *behind* FR-015, not a pipeline compute engine (and Flink SQL submit stays deleted — it was removed 2026-12-08 and is not revived; SQL transforms run on Calcite+DuckDB/Trino).
4. **Workshop-parity visual widget catalog / low-code tiers** (master plan §3.7).
5. **A constraint solver for release compatibility** — declarative compatibility matrix only (master plan §3.8).
6. **BPMN/workflow-human-task engines** — approvals/HITL belong to the ontology action path (master plan §3.6).

---

## 9. Appendix A — Interfaces

**Consumed:**
- CHRONOS (RFP-03): durable run lifecycle (start, checkpoint, retry, cancel, signal), 18 existing Temporal workflows / 64 activities (`@workflow.defn`/`@activity.defn` grep, post-cleanup 2026-12-08) remain the backbone — this RFP adds run-lifecycle workflows through CHRONOS's API, not raw Temporal calls outside it.
- MNEMOSYNE (RFP-06): `commit → snapshotRef`, dataset branch/tag/hash refs, branch-fallback resolution, snapshot compare (per-node diffs), release manifest (dataset snapshot + git SHA + ontology version).
- FATES (RFP-07): lineage event schema; run records feed emitters (declared I/O → lineage by construction).
- AEGIS (RFP-08): sandbox policy, RLS/column-masking injection, audit.

**Provided:**
- REST (`/v1/pipelines/*`, extending current `apps/pipelines/api.py`: CRUD `:121-268`, `validate :312`, `export :367`, `import :420`, `transforms/catalog :478`): plus run API (catalog, trigger, backfill, cancel), run viewer data (per-node diffs), incremental-build preview.
- CLI: `voyant pipeline validate|build|backfill|diff|merge|branch|notebook`.
- Events: run state changes, lineage events per step, drift/quality results to notifications.
- Dashboard: `view-pipelines.ts` extensions (run status overlay, diff view, review/merge UI).

**Open questions:**
1. Spec format: JSON Schema vs. Arrow-embedded schemas vs. ODL-adjacent YAML — must be decided in the P1 ADR; constraint: one file feeds validation, execution, lineage, and UI.
2. Spark runner: partner-deliverable P2 (this doc) vs. deleted entirely (literal master-plan reading) — founder decision recorded by ADR before P4.
3. Notebook multi-tenancy: per-tenant container pool vs. per-session pods — cost/metering implications for the public pricing model.
4. Hop adoption depth: metadata interchange only (P1 baseline) vs. Hop as an execution adapter — measure community demand before committing (P2).
5. Residual `PipelineRun` model (`apps/pipelines/models.py:165`): supersede with the run catalog or migrate it away? ADR in P3; either way it currently has **no execution behind it**.

---

## 10. Appendix B — Normative Sketches (shapes, not contracts)

*Final schemas ratified by the P1 ADR; sketches fix the information content the FRs require.*

```yaml
# Declarative transform spec (FR-001) — lineage by construction
transform:
  id: incident_sla_features
  kind: python                  # python | sql | catalog
  code: ./transforms/sla.py#build_sla
  inputs:
    - { dataset: lakehouse.ops.incidents, as: incidents, mode: incremental }
    - { dataset: lakehouse.ops.sla_policies, as: policies, mode: full }
  outputs:
    - { dataset: lakehouse.ops.incident_sla_features, mode: replace-partition, partition_by: day }
  params: { window_days: 30 }
  resources: { runner: duckdb }   # duckdb | trino | spark(p2)
```

```sql
-- SQL transform (FR-003): validated by Apache Calcite before execution
-- @transform inputs: lakehouse.ops.incidents, outputs: lakehouse.ops.severity_rollup
SELECT severity, count(*) AS n, date_trunc('day', opened_at) AS day
FROM lakehouse.ops.incidents
GROUP BY severity, date_trunc('day', opened_at)
```

```yaml
# Run catalog record (FR-006) — the "what did this know / what code made it" unit
run:
  id: run_01H…
  pipeline: incident_daily
  spec_hash: sha256:…
  code: { git_sha: 9f3ab12, branch: feature/sla-v3 }
  ontology: { branch: onto/feature-sla-v3, version: 1.4.0 }
  inputs:  [ { dataset: incidents, snapshotRef: iceberg:…@s-42 } ]
  outputs: [ { dataset: incident_sla_features, snapshotRef: iceberg:…@s-43 } ]
  engines: { duckdb: 1.1.3, arrow: 21.0.0 }
  lineage_event_ids: [ … ]
```

---

## 11. Appendix C — Requirement Traceability Matrix (summary)

| FR | Benchmark # | Priority | Deliverable | Primary tests |
|----|-------------|----------|-------------|---------------|
| FR-001/002 | 23 | P0 | P1 | T-HEPHAESTUS-01 |
| FR-003 | 23 | P0 | P2 | T-HEPHAESTUS-10 |
| FR-004/006/007 | 28 | P0 | P3 | T-HEPHAESTUS-02, 03 |
| FR-005 | 28 | P0 | P4 | T-HEPHAESTUS-04 |
| FR-008/009 | 28/26 | P1 | P5 | T-HEPHAESTUS-05, 06 |
| FR-010 | 22 | P0 | P6 | T-HEPHAESTUS-05 |
| FR-011 | 27 | P1 | P7 | T-HEPHAESTUS-07 |
| FR-012 | 22 | P1 | P6 | viewer e2e (Playwright) |
| FR-013/014 | 24 | P1 | P8 | T-HEPHAESTUS-08 |
| FR-015 | 29 | P1 | P9 | T-HEPHAESTUS-09 |
| FR-016…020 | cross-cutting | P0–P2 | P3/P10 | quota, metering, fuzz suites |

---

## 12. Appendix D — Risk Register

| Risk | Likelihood | Impact | Mitigation |
|------|-----------|--------|------------|
| Rebuilding execution proves harder than the M2 estimate (28 ew in master plan for engine; this RFP totals 84 incl. authoring surfaces) | Medium | High | Ship P3/P4 first (the master-plan M2 core); P5–P9 slip behind gates, never correctness items |
| Spec-format churn (Open Question 1) blocks downstream (lineage, UI) | Medium | High | Freeze minimal schema in P1 ADR within 2 weeks; extend additively only |
| DuckDB↔Trino semantic drift (types, nulls, ordering) breaks parity | Medium | Medium | Parity suite as release gate; Arrow as the type arbiter; document engine-specific semantics |
| Notebook/Git integration (P8) pulls security scope creep | Medium | Medium | Sessions metered + killable from day one (FR-013 AC2); Git hosting = existing SCM, no new forge |
| Incremental-build fingerprints non-deterministic → wrong rebuilds | Low | High | Brute-force oracle in tests (FR-008 AC1); content-addressing rules in ADR |
| Streaming mode inherits Flink ops burden | Medium | Medium | Reuse existing `StreamingJobWorkflow` machinery; keep always-on specs declarative |

---

## 13. Appendix E — Glossary

| Term | Definition in this module |
|------|---------------------------|
| Transform spec | Declarative unit declaring inputs/outputs + code; the atom of lineage (FR-001) |
| Runner | Execution backend implementing the runner SPI (DuckDB, Trino; Spark P2) |
| Run catalog | Durable record binding run ↔ snapshots ↔ code SHA ↔ ontology version (FR-006) |
| Build fingerprint | Content hash (inputs snapshots + spec + code) driving incremental rebuilds (FR-008) |
| Branch-fallback resolution | Deterministic ref resolution: branch → ancestor → main (FR-009) |
| Pre-merge gate | Blocking data-aware schema validation before merge/commit (FR-010) |
| Always-on pipeline | Long-running pipeline over streaming sources under the same spec model (FR-015) |
| Promote-to-transform | Conversion of notebook cells into declarative transforms with extracted I/O (FR-013) |
