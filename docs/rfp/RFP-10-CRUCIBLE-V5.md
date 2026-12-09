# VOYANT-RFP-10-CRUCIBLE-V5 — CRUCIBLE, AI Evals & Assurance

**Document ID:** VOYANT-RFP-10-CRUCIBLE-V5
**Status:** Active
**Version:** 5.0.0
**Date:** 2026-12-08
**Series:** Voyant v5 Module RFPs (RFP-10 of the V5 Open-Palantir program)
**Compliance:** ISO/IEC/IEEE 29148 (requirements engineering) · ISO/IEC 25010 (product quality) · ISO/IEC 29119 (software testing)
**Audience:** Implementing engineers, tech leads, QA, security reviewers
**Parent documents:** `docs/plans/2026-12-08-VOYANT-V5-OPEN-PALANTIR-MASTER-PLAN.md` (program direction), `RULES.md` (truth discipline)
**Benchmark source:** Palantir Foundry / AIP platform research program, 2026-12-08 — this module owns functions **#42–44** of the Voyant v5 Palantir function inventory (eval framework, eval-results-into-lineage + fix loops, ontology-integrated simulation), plus HITL gate *policy* evaluation.

| Rev | Date | Author | Change |
|-----|------|--------|--------|
| 5.0.0 | 2026-12-08 | Voyant Platform Team | Initial issue. Post-cleanup baseline (2026-12-08 audit). |

> **Truth discipline:** every "Voyant today" claim cites `file:line` verified on 2026-12-08. Dead/fake code removed on 2026-12-08 (dashboard fake widgets, CAPTCHA, drift, pipeline-execution facade) is **not** claimed anywhere. All effort numbers are explicit estimates with stated basis, not measurements.

---

## 1. Module Charter

### 1.1 Mission

CRUCIBLE is Voyant's **evaluation and assurance subsystem**: it makes non-deterministic AI behavior testable, gated, and accountable. It provides (a) a first-class eval framework — suites, runs, experiments with grid search — so that model/prompt changes are validated *before* production swap; (b) built-in and function-backed custom evaluators; (c) eval results written back into lineage and the ontology; (d) an autonomous fix loop ("author suite → run → diagnose → fix → rerun to green"); (e) ontology-integrated simulation — eval test cases generated from production data and simulated ontology writes in a test environment; and (f) human-in-the-loop gate *policy* evaluation (confidence thresholds). Per Voyant principle P8, evals are unit tests for non-determinism.

### 1.2 Codename rationale

Voyant's naming strategy is sight/oracle themed (`voyant` = seer). **CRUCIBLE** is the vessel in which candidate agents are subjected to fire and pressure before they are trusted — the place where an agent is proven, not merely run. It pairs with **DELPHI** (RFP-11, the operator consulted) and **PYTHIA** (RFP-09, agent platform: broker, tool gateway, HITL). Related modules: **AUGUR** (RFP-01, ontology kernel), **NOMOS** (RFP-02, governed actions), **CHRONOS** (RFP-03, run lifecycle), **MNEMOSYNE** (RFP-06, sandbox branches), **FATES** (RFP-07, lineage), **AEGIS** (RFP-08, policy/markings).

### 1.3 Boundaries

**In scope:** eval data models (suite, case, run, result, experiment, cell); evaluator interfaces (deterministic + LLM-judge + function-backed); execution engine (sync/async, parallel, retry semantics); grid-search experiments; results→lineage/ontology write-back; autonomous fix-loop orchestration policy; test-case generation from production data; simulated ontology writes against a sandbox/test environment; confidence-threshold gate *policy definitions and evaluation* (thresholds, calibration, metrics).

**Out of scope (mechanics owned elsewhere):** the approval workflow machinery itself (PYTHIA RFP-09 + `apps/approvals`); agent plan generation and tool execution (DELPHI RFP-11); the model broker (PYTHIA RFP-09 / `apps/llm_providers`); lineage graph computation (FATES RFP-07 — CRUCIBLE *emits* lineage events, FATES *stores and serves* them); dataset/ontology branching mechanics (MNEMOSYNE RFP-06 / `apps/ontology/branching.py` today); policy decisions (AEGIS RFP-08).

---

## 2. Palantir Benchmark — Voyant Today

Benchmark = Palantir AIP Evals + agent assurance + ontology-integrated simulation. Gap column: **Have** (usable today), **Partial** (real code exists but scoped below requirement), **Missing** (nothing exists).

| # | Palantir implementation | Voyant today (file:line evidence, verified 2026-12-08) | Gap |
|---|---|---|---|
| 42.1 | Eval suites: named sets of test cases with expected outcomes/rubrics | `AgentEvaluation.test_cases` JSON list (`apps/ml_platform/models.py:242-246`) — flat per-agent list, no suite identity, versioning, or fixtures | **Partial** |
| 42.2 | Eval runs: per-case execution, scores, pass/fail, aggregation | `run_evaluation` (`apps/ml_platform/api.py:872-938`) executes cases via the intent engine and stores results; scoring is `score = 1.0 if exec_result.get("steps") else 0.0` (`api.py:901`), pass threshold hardcoded at 0.8 (`api.py:902`); `expected` is recorded but **never compared** (`api.py:893,908`) | **Partial** |
| 42.3 | Built-in evaluators: exact match, regex, numeric ranges, edit distance, keyword/presence | None. No evaluator abstraction exists anywhere in `apps/` | **Missing** |
| 42.4 | LLM-as-a-judge with judge model selection + calibration | `AgentEvaluation.judge_model` field exists (`models.py:255-257`) but is written (`api.py:840`) and **never read** by any scoring path | **Partial** |
| 42.5 | Function-backed custom evaluators (user code as scoring functions) | None (ontology `function_runner.py` runs functions for the ontology, not as evaluators) | **Missing** |
| 42.6 | Experiments: model × prompt grid search, A/B before production swap | MLflow-compatible `Experiment`/`Run`/`RunArtifact` models (`apps/ml_platform/models.py:15-95`) + drop-in tracking API (`apps/ml_platform/mlflow_api.py`) exist for ML runs; **no grid search, no eval-cell comparison, no promotion gate** | **Partial** |
| 42.7 | Eval results written back to lineage / ontology | Nothing. No lineage emitters exist on the eval path (FATES RFP-07 is itself new build) | **Missing** |
| 42.8 | Autonomous fix loop: author suite → run → diagnose → fix → rerun to green | Nothing. `run_evaluation` is one-shot, synchronous, no diagnosis or re-run policy | **Missing** |
| 43.1 | Test cases generated from production data (ontology-integrated simulation) | Nothing on the eval path. (Adjacent real code: PII column detector `apps/ontology/pii_detector.py`, scenario sandbox `apps/ontology/scenarios.py` — reusable inputs, not eval generators) | **Missing** |
| 43.2 | Simulated ontology writes in a test environment (write → evaluate → roll back) | Primitives exist — ontology branching (`apps/ontology/branching.py:39-158`: `OntologyBranch`, `SchemaDiff`, `MergeResult`), time travel (`apps/ontology/time_travel.py:32-117`), action undo (`apps/ontology/action_executor.py`) — but no eval-facing simulated-write harness | **Missing** |
| 44.1 | HITL gate evaluation: confidence thresholds, gate outcomes as policy | Guardrail hook only: `AgentDefinition.guardrails` JSON with `require_approval` (`apps/ml_platform/models.py:207-212`); approvals machinery exists (`apps/approvals/models.py:20,136`, `services.py`) but is not evaluated against thresholds | **Partial** |

**Tally: Have 0 · Partial 5 · Missing 7.**

**Honest summary:** Voyant today has an *evaluation-shaped façade* (one model, three endpoints, a trivial score) and valuable *primitives* (branch/undo/MLflow-compatible tracking), but no eval engine. The scoring at `api.py:901` measures "did the agent produce any steps", not quality. CRUCIBLE is a net-new core subsystem. The existing `AgentEvaluation` endpoints must be **migrated or deprecated** — they must not survive as a parallel, weaker eval path.

### 2.1 Existing entities — disposition table (no dual paths)

| Existing entity | Location | Disposition under CRUCIBLE |
|---|---|---|
| `AgentDefinition` | `apps/ml_platform/models.py:182-222` | **Keep.** Becomes the eval target type (prompt, model, tools, guardrails already modeled: `models.py:194-212`) |
| `AgentEvaluation` | `apps/ml_platform/models.py:224-268` | **Deprecate → archive.** Replaced by suite/run/result model; read-only archive mapping (open question 6) |
| Eval endpoints (3) | `apps/ml_platform/api.py:823-938` | **Remove or 301-map** at D10.9. The `score = 1.0 if steps else 0.0` behavior (`api.py:901`) must not survive anywhere |
| `Experiment` / `Run` / `RunArtifact` | `apps/ml_platform/models.py:15-95` | **Reuse + extend** as the experiment/run substrate (params/metrics/tags already present) |
| MLflow-compatible tracking API | `apps/ml_platform/mlflow_api.py` | **Keep** as interop surface |
| `guardrails.require_approval` | `apps/ml_platform/models.py:207-212` | **Superseded** by versioned gate policies (FR-019); field becomes a migration input |
| Ontology branch / time travel / undo | `apps/ontology/branching.py`, `time_travel.py`, `action_executor.py` | **Reuse** as simulation substrate (FR-017) |
| Scenario sandbox (schema what-if) | `apps/ontology/scenarios.py` | **Reuse** for schema-level simulation inputs |
| PII detector | `apps/ontology/pii_detector.py` | **Reuse** in fixture redaction (FR-016) |
| Approval machinery | `apps/approvals/models.py:20,136`, `services.py` | **Consume** (FR-015/020) — mechanics owned by PYTHIA RFP-09 |
| Analysis metric scorers | `apps/analysis/lib/*` (stats, anomaly, forecast primitives) | **Reuse** as scorer inputs (master-plan M3.c alignment) |

---

## 3. Functional Requirements

Priority: **P0** = release-blocking for v5 agent claims; **P1** = required for parity with benchmark; **P2** = desirable.

### 3.1 Eval framework (benchmark #42.1–42.2)

- **RFP-10-FR-001 (P0)** The system shall provide an eval **suite** entity: named, versioned, tenant-scoped, containing cases of `(input, context/fixtures, expected | rubric, metadata)`, importable/exportable as JSON.
  - *AC:* Given a suite JSON with 3 cases, `POST /evals/suites` + `GET /evals/suites/{id}` round-trips byte-identical case data; suite version increments on case mutation; deleted suites are soft-deleted and excluded from runs.
- **RFP-10-FR-002 (P0)** The system shall execute **eval runs** over a suite against a target (agent definition, model+prompt config, or arbitrary callable endpoint), producing per-case results: raw output, per-evaluator scores, pass/fail, latency, token/cost usage, error trace.
  - *AC:* A run over a 50-case suite with a failing case produces 50 result records, each with ≥1 evaluator score in [0,1], an explicit pass/fail, and the failing case's error trace; the run aggregate equals the mean of per-case scores to 3 decimal places.
- **RFP-10-FR-003 (P0)** Runs shall execute asynchronously (Temporal-backed via CHRONOS/PYTHIA) with bounded parallelism, per-case timeout, retry policy for transient provider failures, and idempotent re-execution of a single failed case without re-running the suite.
  - *AC:* Killing the worker mid-run leaves the run in `running` with resumable case states; re-dispatch executes only unfinished cases; a case-level provider 502 retried per policy does not mark the case failed if a later attempt succeeds.
- **RFP-10-FR-004 (P1)** The system shall support suite-level **fixtures**: ontology fixtures (object/link types + sample objects), dataset snapshots (CHRONOS refs), and prompt/context templates bound at run start so runs are reproducible.
  - *AC:* Two runs of the same suite + fixture snapshot on an unchanged target produce identical case inputs (byte-equal prompt render); fixture provenance (snapshot id) is recorded on every run.

### 3.2 Evaluators (benchmark #42.3–42.5)

- **RFP-10-FR-005 (P0)** The system shall ship built-in deterministic evaluators: **exact match** (string/JSON-normalized), **regex** (match/no-match + capture groups), **numeric range** (value within [min,max], with tolerance), **Levenshtein** (normalized edit-distance similarity), **keyword presence/absence** (any/all/none semantics), and **tool-call correctness** (expected tool sequence, parameter predicates).
  - *AC:* Each evaluator has ≥5 unit tests including edge cases (empty strings, unicode, JSON key-order permutation, overlapping keywords); all evaluator outputs conform to one `EvaluationScore(value: float 0-1, pass_: bool, detail: dict)` contract.
- **RFP-10-FR-006 (P0)** The system shall provide an **LLM-as-a-judge** evaluator: configurable judge model (from the PYTHIA model broker), structured rubric (criteria → weights), JSON-enforced verdict schema, and a **judge calibration set** (human-labeled examples) with an agreement metric (Cohen's κ or exact-agreement rate) reported per judge config.
  - *AC:* Given a calibration set of ≥20 labeled examples, running the judge reports κ with 95% bootstrap CI; a judge whose κ < configured threshold (default 0.6) is flagged `uncalibrated` and blocked from gating runs until recalibrated; judge prompts and raw verdicts are stored on every score.
- **RFP-10-FR-007 (P0)** The system shall support **function-backed custom evaluators**: user-supplied Python scoring functions executed in the existing sandboxed function runner (`apps/ontology/function_runner.py` pattern), declared with typed inputs (case, output, context) and a registered evaluator interface.
  - *AC:* A custom evaluator registered via API is invoked during runs with read-only case context; an evaluator that raises produces an `error` score record (not a silent 0.0); an evaluator attempting network/FS egress is denied by the sandbox and the attempt is audit-logged.
- **RFP-10-FR-008 (P1)** Evaluators shall be composable per suite/case with weights and **aggregation policies** (mean, weighted mean, min-as-gate, majority-pass), and gates expressed as `aggregate ≥ threshold AND no red-flag evaluator fails`.
  - *AC:* A suite with gate policy `min-as-gate` fails if any gated evaluator fails even when the weighted mean passes; policy evaluation is deterministic across runs.

### 3.3 Experiments & grid search (benchmark #42.6)

- **RFP-10-FR-009 (P0)** The system shall support **experiments**: a grid of cells over model × prompt-version × parameter set (temperature, tool config), each cell running the same suite, producing a comparison table of pass-rate, mean score, p50/p95 latency, token cost, and per-evaluator breakdown.
  - *AC:* A 2-model × 3-prompt experiment produces exactly 6 cells × N case results; the comparison table ranks cells by configured objective; every cell links to its full run records.
- **RFP-10-FR-010 (P0)** The system shall support **promotion gating**: an experiment cell may be marked "candidate"; a production configuration swap (agent's model/prompt) is permitted only when the candidate passes a configured regression bar vs. the incumbent (e.g., no evaluator regresses > X pp, aggregate ≥ incumbent − ε).
  - *AC:* Attempting to swap an agent's model to a candidate that violates the bar returns 409 with the failing evaluators named; a passing candidate swap is recorded as an ontology/lineage event with actor, timestamp, and experiment id.
- **RFP-10-FR-011 (P2)** Experiments shall support **adaptive search** beyond full grid (successive halving over cells) to bound cost, with the search policy recorded for reproducibility.

### 3.4 Results → lineage/ontology + autonomous fix loop (benchmark #42.7–42.8)

- **RFP-10-FR-012 (P0)** Every eval run, case result, and promotion decision shall emit **lineage events** consumable by FATES (RFP-07): `eval_run` nodes linked to target agent/model/prompt versions, input fixture snapshot, and any ontology objects/actions touched; queryable as "what eval evidence justified this model/prompt in production?"
  - *AC:* After a run + promotion, the FATES graph answers the above with a traversable path target-version ← promotion ← experiment-cell ← run ← fixture snapshot; OpenLineage export (FATES) includes eval nodes.
- **RFP-10-FR-013 (P1)** Eval outcomes shall be **queryable in the ontology** as first-class read objects (eval summary per agent version) so dashboards (RFP-12) and DELPHI (RFP-11) can consume them without a private API dialect.
  - *AC:* `voyant.ontology.objects.list` on the eval summary type returns per-version aggregates matching the eval API to the same rounding.
- **RFP-10-FR-014 (P0)** The system shall provide an **autonomous fix loop** policy: given a failing suite and an agent definition, iterate `(diagnose failure clusters → propose parameter/prompt/tool-config change → run subset → full suite)` up to N iterations or budget cap, stopping at green or an explicit exhaustion report; every iteration is a lineage-linked run and every proposed change is recorded as a diff.
  - *AC:* Injecting a suite with 3 deterministic failures, the loop runs ≥1 and ≤N iterations; each iteration's diff is replayable; on exhaustion the report names failing cases, clusters, and last diffs; the loop never mutates a production agent definition without the FR-010 promotion gate.
- **RFP-10-FR-015 (P1)** Fix-loop actions with operational impact (production config changes, ontology writes) shall be staged as **proposals** for named-human approval per the DELPHI/PYTHIA proposal-approval model (RFP-11 §3.6); autonomous execution is confined to sandbox branches.

### 3.5 Ontology-integrated simulation (benchmark #43.1–43.2)

- **RFP-10-FR-016 (P1)** The system shall generate **test cases from production data**: sampling queries over ontology object types / datasets (respecting markings — sampled cases must not leak protected data into fixtures), with PII-aware redaction via `apps/ontology/pii_detector.py`-class detection and per-case provenance.
  - *AC:* Generating 100 cases from a type containing PII-marked properties produces fixtures where marked values are redacted/tokenized; a markings test proves a case fixture is invisible to a caller lacking the marking; every case records source object ids + snapshot.
- **RFP-10-FR-017 (P0)** The system shall support **simulated ontology writes in a test environment**: eval targets may execute action-type writes against an ontology sandbox branch; writes are fully applied *within* the sandbox, visible to subsequent steps in the same run, then rolled back (or merged only via FR-010/FR-015 governance).
  - *AC:* A run whose target performs 5 action writes against the sandbox leaves the production ontology with zero diffs (verified by snapshot compare); the same run's case results reference the sandbox objects created; a crashed run's sandbox is reclaimed within the reaper SLA.
- **RFP-10-FR-018 (P1)** Simulated writes shall honor **submission criteria and approvals in simulation mode** (evaluating whether an agent's write *would* be accepted), reporting acceptance/rejection with reasons as evaluator input.
  - *AC:* A simulated write violating a submission criterion yields `rejected` + reason in case detail, and does not fail the sandbox.

### 3.6 HITL gate policy (benchmark #44.1)

- **RFP-10-FR-019 (P0)** The system shall define **confidence-threshold gate policies** per action type / tool class: below-threshold agent outputs are routed to human approval (PYTHIA mechanics, `apps/approvals`), above-threshold outputs may auto-proceed — with the threshold itself an evaluated, versioned policy object, not a hardcoded constant.
  - *AC:* Changing a threshold is a versioned, audited change; given recorded confidence/outcome data, the system reports gate quality (auto-approve precision, human-override rate, false-approve rate) per threshold version.
- **RFP-10-FR-020 (P1)** Human gate decisions (approve/reject + reason) shall feed back as labeled data: rejections become eval cases (closing the P6/P8 loop) and are used to recalibrate confidence estimators.
  - *AC:* A rejected approval produces a new suite case draft referencing the originating run/trace within one loop iteration; the case is traceable back to the human decision.

### 3.7 Reproducibility, CI gating, and lifecycle

- **RFP-10-FR-021 (P0)** Every run shall be **reproducible**: the run record pins suite version, fixture snapshot, target config (model/prompt/tools), evaluator versions, judge model + judge prompt hash, seed where applicable, and code version; a `replay` API re-executes a historical run and reports divergences instead of overwriting history.
  - *AC:* Replaying run R produces a new run R′ whose case inputs are byte-identical to R; any score divergence is listed with per-case diffs; R is never mutated by replay.
- **RFP-10-FR-022 (P0)** The system shall provide a **CI regression gate**: a designated golden suite runs against every agent-definition change (or on schedule) and a regression vs. the last green baseline blocks merge/deploy per policy.
  - *AC:* A PR-style change causing ≥ X pp aggregate drop fails the gate job with the failing case ids; the gate can be configured warn-only vs. blocking per suite.
- **RFP-10-FR-023 (P1)** Suites and results shall have a **lifecycle**: retention policy per tenant (runs/case-detail TTLs), legal-hold flag (supersedes TTL), and export of a full evidence bundle (suite + runs + results + lineage references) as a signed archive for audits.
  - *AC:* A retained-but-expired run's case detail is purged while its aggregates remain; a legal-hold run is untouched by purge; the evidence bundle verifies against its signature after export.

### 3.8 Requirements summary

| ID | Title | Priority | Depends on |
|---|---|---|---|
| RFP-10-FR-001 | Suite entity + versioning | P0 | — |
| RFP-10-FR-002 | Eval runs + per-case results | P0 | FR-001 |
| RFP-10-FR-003 | Async execution, retry, re-dispatch | P0 | FR-002 |
| RFP-10-FR-004 | Fixtures for reproducibility | P1 | FR-001 |
| RFP-10-FR-005 | Built-in deterministic evaluators | P0 | — |
| RFP-10-FR-006 | LLM-as-a-judge + calibration | P0 | FR-005 |
| RFP-10-FR-007 | Function-backed custom evaluators | P0 | FR-005 |
| RFP-10-FR-008 | Composition + aggregation/gates | P1 | FR-005/006/007 |
| RFP-10-FR-009 | Experiments + grid search | P0 | FR-002 |
| RFP-10-FR-010 | Promotion gating | P0 | FR-009 |
| RFP-10-FR-011 | Adaptive search | P2 | FR-009 |
| RFP-10-FR-012 | Eval results → lineage (FATES) | P0 | FR-002 |
| RFP-10-FR-013 | Eval summaries in ontology | P1 | FR-012 |
| RFP-10-FR-014 | Autonomous fix loop | P0 | FR-009 |
| RFP-10-FR-015 | Fix-loop proposals need named-human approval | P1 | FR-014 |
| RFP-10-FR-016 | Test cases from production data | P1 | FR-001 |
| RFP-10-FR-017 | Simulated ontology writes (sandbox) | P0 | FR-002 |
| RFP-10-FR-018 | Simulated submission criteria | P1 | FR-017 |
| RFP-10-FR-019 | Confidence-threshold gate policies | P0 | — |
| RFP-10-FR-020 | Gate feedback → eval cases | P1 | FR-019 |
| RFP-10-FR-021 | Reproducibility + replay | P0 | FR-001–004 |
| RFP-10-FR-022 | CI regression gate | P0 | FR-002 |
| RFP-10-FR-023 | Lifecycle: retention, legal hold, evidence bundle | P1 | FR-002 |

---

## 4. Non-Functional Requirements (ISO/IEC 25010)

| Quality (25010) | Requirement | Concrete target |
|---|---|---|
| Performance efficiency | Eval throughput on a single worker | ≥ 20 deterministic-evaluator cases/sec/case-worker; LLM-judge cases bounded by broker latency, ≥ 8 concurrent judge calls per worker |
| Performance efficiency | Grid search scale | 50-cell × 200-case experiment completes < 4 h on the reference 4-worker deployment; cost estimate issued before start, hard cap enforced |
| Reliability | Run durability | No run loss on worker crash: resumable to the exact unfinished case set (at-least-once case execution, result idempotency keys) |
| Reliability | Sandbox reclamation | 100% of crashed-run sandbox branches reclaimed ≤ 24 h; zero production ontology drift after 1,000 simulated-write runs (snapshot-diff test) |
| Security | Evaluator isolation | Custom evaluators run sandboxed: no network egress, no FS writes outside run workspace, CPU/memory caps enforced (fail the case, not the run) |
| Security | Multi-tenancy | Cross-tenant fixture/result access impossible at API and DB layer; tests attempt cross-tenant reads on every entity (≥ 20 negative tests) |
| Security | Data protection | Marked/PII fields never appear in fixtures or judge prompts unless the run's clearance allows; redaction failure = run failure (fail-closed) |
| Maintainability | Evaluator contract stability | One public `Evaluator` protocol; ≥ 85% line coverage on `apps/crucible/`; evaluator contract changes require ADR |
| Compatibility | Interop | Optional OpenTelemetry GenAI semantic-convention export of run traces (see §5 exceptions); MLflow-compatible REST surface (`apps/ml_platform/mlflow_api.py`) remains functional for run tracking |
| Usability | Diagnosability | Every failed case viewable with: input, output, per-evaluator detail, judge rationale, trace link — no orphan scores |

---

## 5. Technology Selection

**Policy:** ASF-first. Non-ASF choices are Exceptions justified as "faster/better than any ASF option". Foundation status verified 2026-12-08 by web search (see notes).

| Concern | Choice | Foundation / license | Decision | Rationale |
|---|---|---|---|---|
| Eval engine core | **Custom build** (`apps/crucible/`) | Apache-2.0 (Voyant) | **Build** | Core IP per program decision. Eval semantics must model ontology objects, actions, markings, and lineage events — no external framework knows these exist. See build-vs-adopt below |
| LLM judge execution | PYTHIA model broker (`apps/llm_providers`, existing) | — | Reuse | Existing multi-provider failover chain; pass-through cost |
| Levenshtein similarity | **In-repo implementation** (~30 lines, dynamic programming) | Apache-2.0 | Build (trivial) | No ASF Python library provides this; `python-Levenshtein` is GPL and `rapidfuzz` is MIT (non-ASF). A 30-line owned implementation avoids both license and dependency risk |
| Sandbox for custom evaluators | `apps/ontology/function_runner.py` pattern (existing) | Apache-2.0 | Reuse | Already the org's sandboxed execution path; one trust boundary, not two |
| Async run orchestration | Temporal (existing: 19 workflows / 71 activities per master-plan audit) | Temporal: MIT (non-ASF) | Reuse (pre-existing) | Already the platform's orchestration substrate (CHRONOS RFP-03); not a new dependency introduced by CRUCIBLE |
| Observability export | **OpenTelemetry GenAI semantic conventions** (optional exporter) | **CNCF** (non-ASF) — **Exception** | Adopt as optional bridge | Exception: no ASF project defines GenAI eval/trace semantic conventions (Apache SkyWalking covers APM, not GenAI semantics). Value: interchange with Langfuse/Phoenix-class tooling without adopting their models. Optional exporter only — core storage is Voyant's own |
| Experiment run tracking schema | Extend existing MLflow-compatible models (`apps/ml_platform/models.py:15-95`) | — | Reuse + extend | Real code, in-repo, MLflow-client-compatible via `mlflow_api.py` |

### 5.1 Build-vs-adopt: honest comparison

| Candidate | Foundation / license | Verdict | Why not adopted (verified 2026-12-08) |
|---|---|---|---|
| **MLflow 3 `mlflow.genai` (scorers/judges/evaluate)** | **Linux Foundation** (Apache-2.0) — *not ASF*, contrary to common assumption | Reject for core; optional interop | The `mlflow.genai.evaluate()` scorer/judge API is real and good, but it is **trace-centric and framework-centric**: it evaluates logged MLflow traces/predict fns and has no model of ontology objects, governed actions, markings, or lineage. Its eval results live in MLflow's store, not Voyant's governance plane. Adopting it would cede the eval data model — the exact lock-in pattern Voyant exists to break. We keep MLflow *compatibility* at the tracking layer (existing `mlflow_api.py`) so MLflow users can interop |
| **DeepEval** | Apache-2.0, vendor (Confident AI) — non-ASF | Reject | Pytest-centric local harness; metrics are prompt/LLM-trace shaped; no lineage/ontology semantics; adopting it imports its test-runtime model into our CI and product paths |
| **Langfuse** | MIT core + proprietary EE — non-ASF | Reject for core | It is an observability/tracing *product*, not an eval-semantics engine; core/EE split means assurance features are paywalled; incompatible with air-gap-first claims unless self-hosted full stack is added |
| **Phoenix (Arize)** | Apache-2.0, vendor — non-ASF | Reject for core; OTel interop sufficient | OTel-centric tracing + evals; same trace-framework coupling problem; useful as an *external consumer* of our OTel export |
| **Any ASF eval framework** | — | None qualifies | As of 2026-12-08 the ASF hosts no LLM/agent-evaluation framework (MLflow is Linux Foundation; Airflow/Superset/etc. are unrelated). This absence is the basis for the custom-build decision — it is not a preference, it is the only ASF-compliant option that models our ontology |

**Exceptions & why no ASF option qualifies:** (1) OpenTelemetry GenAI semconv — CNCF, no ASF equivalent exists for GenAI evaluation/trace semantics; used only as an optional export format. (2) Temporal — pre-existing platform dependency (MIT), inherited, not introduced here. (3) No other non-ASF dependency is permitted in CRUCIBLE core.

---

## 6. Deliverables & Milestones

Effort in engineer-weeks (ew). **Basis of estimate:** decomposition to ≤2-ew tasks; comparable to master-plan M3.c–M3.g line items (12+6+8+8+12 ew for eval core/judge/sim/experiments/HITL) plus CRUCIBLE-specific fix-loop and generation scope. Alignment: master-plan **M3** (Agent Platform).

| Deliverable | Contents | Est. | Depends on | Gate |
|---|---|---|---|---|
| D10.1 Eval core | Suite/case/run/result models + migrations; evaluator protocol; 6 built-in evaluators (FR-005); async runner (FR-002/003) | 14 ew | PYTHIA RFP-09 (broker), CHRONOS RFP-03 (Temporal) | Sample suite runs locally + in CI; per-case idempotency proven |
| D10.2 LLM-judge + calibration | Judge evaluator, rubric schema, calibration set + κ metric (FR-006) | 7 ew | D10.1, PYTHIA RFP-09 | κ reported; uncalibrated judges cannot gate |
| D10.3 Custom evaluators + composition | Sandboxed function evaluators (FR-007), aggregation/gates (FR-008) | 7 ew | D10.1 | Sandbox egress denial test green |
| D10.4 Experiments + promotion gating | Grid search, comparison table, regression bar, config swap gate (FR-009/010) | 9 ew | D10.1–D10.3 | 6-cell grid produces ranked table; failing candidate swap → 409 |
| D10.5 Simulation | Sandbox-branch simulated writes (FR-017), submission-criteria evaluation (FR-018), reaper (FR-017 AC) | 8 ew | MNEMOSYNE RFP-06 (sandbox branches — primitives exist: `apps/ontology/branching.py`), AUGUR RFP-01/NOMOS RFP-02 (action engine) | 1,000-run zero-drift snapshot test |
| D10.6 Test-case generation | Production-data sampling, markings/PII redaction, provenance (FR-016) | 6 ew | AUGUR RFP-01, markings engine (master-plan M1) | Redaction fail-closed test; cross-tenant negative suite |
| D10.7 Lineage write-back + ontology read model | Eval events → FATES (FR-012), ontology summaries (FR-013) | 6 ew | FATES RFP-07 | "What justified this model?" query answered via graph walk |
| D10.8 Fix loop + gate policy | Autonomous loop (FR-014), proposal staging (FR-015), threshold gate policies + feedback capture (FR-019/020) | 11 ew | D10.4, D10.7, PYTHIA RFP-09 (approvals) | Injected-failure loop reaches green ≤ N iterations; overrides feed suites |
| D10.9 Migration + hardening | Deprecate `AgentEvaluation` endpoints (`apps/ml_platform/api.py:823-938`) → CRUCIBLE API; perf/security testing (§4); docs | 6 ew | D10.1–D10.8 | Old endpoints removed or 301-mapped; NFR targets measured |
| **Total** | | **≈ 74 ew** | | |

---

## 7. Acceptance Test Plan (ISO/IEC 29119-flavored)

**Levels & techniques:** unit (evaluators, aggregation, redaction — equivalence-class + boundary value); integration (runner ↔ broker ↔ sandbox ↔ branch); system (API contract tests, OpenAPI schema conformance); system-integration (FATES lineage walk, PYTHIA approvals staging); performance (grid-search saturation, judge concurrency); security (cross-tenant matrix, sandbox escape attempts, markings leakage); regression (golden eval suites gated in CI per master-plan M3.i).

**Traceability:** every FR in §3 maps to ≥1 test case id (format `CRU-AT-<FR#>-<n>`); the trace matrix ships in the test plan file and is CI-enforced (doc-truth gate per master plan).

**Representative acceptance scenarios:**
1. *Determinism gate (FR-002/005):* fixed target + fixture → run twice → identical per-case evaluator scores; differing LLM outputs record variance, not silent overwrite.
2. *Judge calibration (FR-006):* uncalibrated judge (κ=0.4 fixture) cannot be attached to a gating suite (403 with reason).
3. *Grid promotion (FR-009/010):* candidate cell with −3 pp regression on a gated evaluator is blocked from swap; record shows actor, bar, failing evaluator.
4. *Simulated writes (FR-017):* agent performing governed writes in-run leaves zero production diff; sandbox objects referenced in results; crash → reaper within SLA.
5. *Fix loop (FR-014):* 3 injected deterministic failures → loop converges ≤ N=5 iterations to green or emits exhaustion report with clusters + diffs; no production mutation without gate.
6. *Markings leak attempt (FR-016 + §4):* fixture generation over a marked column for a non-cleared run → fail-closed with audit event; case content never contains marked values.
7. *Migration (D10.9):* legacy `POST /ml/agents/{id}/evaluations` behavior reproduced by CRUCIBLE API or explicitly refused; no dual eval paths at end-state.

**Traceability sample (full matrix shipped with the test plan; CI-enforced):**

| Test id | FR | Level | Technique | Oracle |
|---|---|---|---|---|
| CRU-AT-005-1..6 | FR-005 | Unit | Equivalence class + boundary (empty, unicode, JSON permutation) | Fixed vectors |
| CRU-AT-006-1..3 | FR-006 | Integration | Calibration fixture replay | κ ≥ 0.6 on labeled set |
| CRU-AT-007-1..4 | FR-007 | Unit + security | Sandbox escape attempt matrix | Egress denied + audited |
| CRU-AT-010-1..3 | FR-010 | System | Regression-bar boundary (−ε, −ε−1pp) | 409 vs. success boundary |
| CRU-AT-014-1..3 | FR-014 | System | Fault injection (3 failures) | Converge ≤ N or exhaustion report |
| CRU-AT-017-1..5 | FR-017 | System-integration | Snapshot diff + crash/reaper | Zero drift; reaper ≤ SLA |
| CRU-AT-019-1..3 | FR-019 | System | Threshold versioning + metrics | Audit + gate-quality report |
| CRU-AT-021-1..2 | FR-021 | System | Replay + divergence report | Byte-identical inputs; diffs listed |
| CRU-AT-SEC-1..20 | §4 Security | Security | Cross-tenant matrix, markings leak | All denied + audited |
| CRU-AT-PERF-1..4 | §4 Performance | Performance | Grid saturation, judge concurrency | Targets measured in CI-run benchmark |

**Exit criteria:** 100% P0 FRs with passing acceptance tests; ≥ 85% coverage on `apps/crucible/`; all §4 NFR targets measured in CI or a recorded benchmark run; zero open P0/P1 security findings; trace matrix complete.

---

## 8. Out of Scope (explicit)

- Model training, fine-tuning, RLHF pipelines (never in v5 — master plan M3 OUT).
- A general multi-agent orchestration DSL (LangGraph/CrewAI/ADK interop happens through MCP, per master plan).
- Approval workflow *mechanics* (PYTHIA RFP-09 / `apps/approvals`) — CRUCIBLE supplies policy + feedback only.
- Lineage *storage/query* (FATES RFP-07) — CRUCIBLE emits events only.
- Benchmark datasets or public leaderboard integration (P2+ exploration).
- Non-agent ML model validation (drift/performance monitoring) — the dead `view-drift.ts` surface was deleted 2026-12-08; nothing here resurrects it.
- UI design for eval authoring beyond API + minimal views (dashboards consume via RFP-12).

---

## 9. Appendix

### 9.1 Interfaces (owned)

- REST (Django Ninja, under `/evals`): `suites` CRUD + versioning; `runs` (create/list/get/cancel/re-dispatch-case); `evaluators` registry (built-in catalog + custom registration); `experiments` (create/grid/status/compare); `promotion` (gate check + swap); `fix-loops` (start/status/iterations); `gate-policies` (CRUD + metrics). All tenant-scoped, permission-gated (`read:ml`/`write:ml`/`execute:ml` lineages to be renamed `*:evals` — see open questions).
- Events out: `eval.run.completed`, `eval.case.failed`, `eval.promotion.requested|granted|denied`, `eval.gate.decision` → PYTHIA approvals + FATES lineage emitters.
- Python API: `Evaluator` protocol, `SuiteSpec` schema (JSON), `scorers` helpers shared with `apps/analysis` metric scorers (reuse, per master-plan M3.c).
- Fixture interchange: suite/fixture JSON is a documented, versioned, importable artifact (principle: an eval suite is portable like the ontology).

### 9.2 Open questions

1. **Naming/package:** master plan §3.6 names the package `apps/evals`; this RFP's module name is CRUCIBLE. Decide `apps/crucible` vs `apps/evals` (alias) before D10.1 — recommendation: `apps/crucible` with `apps/evals` import shim removed at D10.9.
2. **Judge default model:** which broker model is the default judge, and does judge calibration run per model-version? (Cost implication: calibration is itself LLM spend.)
3. **Fix-loop write scope:** may the loop edit agent *prompts* in sandbox only, or also propose tool-catalog changes? (Tool allowlist changes are security-relevant — likely proposal-only even in sandbox.)
4. **Cost accounting:** should eval LLM spend count against tenant quotas (`apps/core/lib/tenant_quotas.py`) or a separate eval budget? Affects FR-003 caps.
5. **Levenshtein normalization** convention (max-len vs. sum-len) must be pinned for cross-version result comparability.
6. **Legacy `AgentEvaluation`:** migrate data or archive? (Recommendation: archive with read-only mapping; do not migrate trivial scores into the new score model.)

### 9.3 Claims this document does NOT make

- No claim that any eval framework code exists today beyond the three endpoints and models cited in §2.
- `judge_model` is claimed only as an *unused field*, per `apps/ml_platform/api.py:840` and absent reads in the scoring path (`api.py:872-938`).
- Effort figures (§6) are estimates with stated basis, not measurements.
- The "20 components" figure from the audit brief is not used here; dashboard composition counts are stated in RFP-12 from files verified directly.

### 9.4 Configuration surface (proposed settings keys)

| Key | Default | Purpose |
|---|---|---|
| `evals_max_parallel_cases` | 8 | Runner concurrency per worker |
| `evals_case_timeout_seconds` | 120 | Per-case wall clock |
| `evals_judge_default_model` | broker default | Judge fallback model |
| `evals_judge_min_kappa` | 0.6 | Calibration gate threshold |
| `evals_fixloop_max_iterations` | 5 | FR-014 loop cap |
| `evals_fixloop_budget_tokens` | per-tenant | FR-014 cost cap |
| `evals_sandbox_reaper_hours` | 24 | FR-017 cleanup SLA |
| `evals_retention_days` | 365 (case detail 90) | FR-023 TTLs |

### 9.5 Glossary

- **Suite** — versioned set of eval cases with fixtures and gate policy.
- **Case** — one input + expected/rubric + context; unit of scoring.
- **Run** — one execution of a suite against a pinned target config.
- **Evaluator** — deterministic function, LLM judge, or sandboxed custom function mapping (case, output) → `EvaluationScore`.
- **Cell / Experiment** — one model×prompt×params combination / the grid over cells.
- **Gate policy** — the aggregation + threshold rule deciding run pass/fail and production promotion.
- **Simulated write** — an action-type write executed on a sandbox ontology branch, visible only inside the run.
- **Calibration set** — human-labeled examples measuring judge agreement (κ).
