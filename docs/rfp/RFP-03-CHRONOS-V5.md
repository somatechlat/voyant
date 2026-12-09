# RFP-03 — CHRONOS: Orchestration & Durable Execution (Voyant v5)

| Field | Value |
|---|---|
| **Document ID** | VOYANT-RFP-03-CHRONOS-V5 |
| **Module** | CHRONOS — Orchestration & Durable Execution (`apps/worker`, `apps/core/lib/temporal_client.py`, `apps/workflows`) |
| **Status** | Active |
| **Version** | 5.0.0 |
| **Date** | 2026-12-08 |
| **Compliance** | ISO/IEC/IEEE 29148 (SRS), ISO/IEC 25010 (quality), ISO/IEC 29119 (testing) |
| **Authors** | Voyant Platform Engineering |
| **Classification** | Internal — program baseline |
| **Related** | RFP-01 (AUGUR), RFP-02 (NOMOS), VOYANT-V5-MASTER-PLAN-5.0.0 |

> **Truth discipline (RULES.md §2):** every "Voyant today" claim cites a real
> file:line verified on 2026-12-08. Code removed on that date (pipeline execution
> facade, CDC, CAPTCHA stack, MySQL/S3 connectors, Ranger/Atlas/NiFi clients,
> Flink SQL, drift, Java SDK) is not part of the baseline and is never cited.

---

## Table of Contents

1. [Module Charter](#1-module-charter)
2. [Palantir Benchmark Table](#2-palantir-benchmark-table)
3. [Functional Requirements](#3-functional-requirements)
4. [Non-Functional Requirements (ISO/IEC 25010)](#4-non-functional-requirements-isoiec-25010)
5. [Technology Selection](#5-technology-selection)
6. [Deliverables & Milestones](#6-deliverables--milestones)
7. [Acceptance Test Plan (ISO/IEC 29119)](#7-acceptance-test-plan-isoiec-29119)
8. [Out of Scope](#8-out-of-scope)
9. [Appendix A — Interfaces](#9-appendix-a--interfaces)
10. [Appendix B — Open Questions](#10-appendix-b--open-questions)

---

## 1. Module Charter

### 1.1 Mission

CHRONOS is Voyant's **durable execution backbone**: the subsystem where every
long-running, failure-prone, multi-step process — pipeline runs, action side effects,
agent workflows, eval runs, edge sync — becomes a workflow that is guaranteed to run
to completion, resumable after any crash, and observable in full.

CHRONOS owns three product surfaces:
1. **Durable workflow execution** — state machines, retries, timers, signals,
   exactly-once activities, task-queue fleets (below).
2. **Palantir "Automate" parity** — event-condition-triggered runs: "when this
   dataset lands and this condition holds, run that workflow."
3. **Build & schedule management** — cron-style scheduling, catch-up/backfill, and
   run history for everything the platform executes.

Plus one contract: **orchestration-as-a-service** — a typed API that sibling modules
(HEPHAESTUS pipeline runs, NOMOS action side-effects, PYTHIA agent workflows,
CRUCIBLE eval runs, ARTEMIS edge sync) call instead of building their own runners.
Every "run this later / retry this / wait for a human / react to an event" in Voyant
goes through CHRONOS.

### 1.2 Why "CHRONOS"

Greek *Khrónos* (Χρόνος): personified time — the one force nothing escapes. A module
whose entire purpose is making processes survive time (crashes, restarts, days-long
waits, retries over hours) carries the name well. The family naming system is shared:
AUGUR (augur — semantics), NOMOS (law — governed operations), AEGIS (shield —
security), FATES (threads — lineage), HEPHAESTUS (forge — pipelines), PYTHIA (oracle
— agents), CRUCIBLE (ordeal — evals), ARTEMIS (the huntress at the edge).

### 1.3 Boundaries vs. Sibling Modules

| Boundary | Rule |
|---|---|
| CHRONOS ↔ HEPHAESTUS | HEPHAESTUS defines *what* a pipeline does; CHRONOS runs it durably. HEPHAESTUS **consumes the CHRONOS orchestration API** for pipeline runs and backfills. |
| CHRONOS ↔ NOMOS | NOMOS action side effects (delivery retries, approval waits) run as CHRONOS workflows/activities. CHRONOS never interprets submission criteria — it is policy-blind mechanism. |
| CHRONOS ↔ PYTHIA | Agent workflows (multi-step tool use, HITL) are CHRONOS workflows; PYTHIA owns prompts/evals. |
| CHRONOS ↔ CRUCIBLE | Eval runs are scheduled and executed via CHRONOS; results flow to CRUCIBLE's store + FATES. |
| CHRONOS ↔ ARTEMIS | Edge sync sessions are CHRONOS workflows with signal-driven progress from edge nodes. |
| CHRONOS ↔ AEGIS | Workflow visibility and start rights are enforced per tenant/role by AEGIS; CHRONOS carries the identity context. |
| CHRONOS ↔ FATES | Every workflow start/finish emits lineage events (run lineage); FATES owns the graph. |

---

## 2. Palantir Benchmark Table

Scope = Palantir Foundry **Automate** (event-condition-triggered runs), Foundry build
scheduling, and the durable-execution semantics the kinetic/semantic layers sit on.
Verdicts: **Have**, **Partial**, **Missing** as defined in RFP-01.

| # | Palantir's implementation | Voyant today (evidence file:line) | Gap verdict |
|---|---|---|---|
| 1 | Automate: event-condition-triggered workflow runs ("when data lands / condition matches → run") | Building blocks only: Kafka producer (`apps/core/lib/events.py:43-180`), channel-layer job status events (`apps/core/events.py:1-35`), cron-style scrape schedules (`apps/scraper/api.py:774` `create_schedule`). No event-condition-trigger engine: no subscription-to-workflow binding, no condition evaluation service. | **Partial** |
| 2 | Build & schedule management (schedules, catch-up/backfill, run history) | Scrape-only scheduling (`apps/scraper/api.py:774`); run tracking exists as generic `Job`/`PresetJob`/`Artifact` records with start/cancel over Temporal (`apps/workflows/api.py:33`, `:193-542`); backfill/catch-up not evidenced anywhere. | **Partial** |
| 3 | Durable workflow execution (state machines surviving crashes/restarts) | Temporal integrated: singleton client (`apps/core/lib/temporal_client.py:16-75`); worker registers **18 workflow classes** (`apps/worker/worker_main.py:150-168`) incl. `IngestDataWorkflow` (`apps/worker/workflows/ingest_workflow.py:24`), `AnalyzeWorkflow` (`analyze_workflow.py:25`), `ScrapeWorkflow` (`apps/scraper/workflow.py:29`), `CapsuleWorkflow` (`capsule_workflow.py:19`), `GDPRDeletionWorkflow` (`gdpr_deletion.py:32`); graceful shutdown (`worker_main.py:267-288`). | **Have** |
| 4 | Retries & timers (per-step retry policy, durable sleeps/schedules inside runs) | Retry-attempt bookkeeping exists in workflows (e.g. `ScrapeWorkflow` activity pipeline `apps/scraper/workflow.py:79-165`); Temporal's default activity retries apply. **No `workflow.sleep` / durable timer usage** found in `apps/`; no explicit per-activity retry policies evidenced. | **Partial** |
| 5 | Signals (external wakeups into a running workflow) | Nothing: repo-wide search for `@workflow.signal` returns zero hits. Workflows are start-and-await only (`client.start_workflow` call sites: `apps/workflows/api.py:193-299`, `apps/uptp_core/engine.py:23-40`, `apps/mcp/tools_core.py:32-36`). | **Missing** |
| 6 | Human-in-the-loop approval waits inside workflows | Nothing: repo-wide search for `workflow.wait_condition` returns zero hits. Approval gating runs in the request/response path (`apps/ontology/action_executor.py:581-629` creates an approval request and returns); execution does not durably *wait* inside a workflow. | **Missing** |
| 7 | Exactly-once activities (idempotent step effects) | At-least-once with Temporal retries only. Activities show no idempotency-key patterns (e.g. `apps/worker/activities/ingest_activities.py:40` `run_ingestion`); duplicate delivery is not systematically defended. | **Partial** |
| 8 | Task-queue fleet management (multiple queues, worker pools, routing, autoscale) | Single task queue from settings (`apps/worker/worker_main.py:241-242`); two worker modes (`scraper` vs default, `:134-148`) with disjoint registration; thread-pool sizing from config (`:246-253`, `temporal_activity_max_workers`); metrics interceptor (`:262-264`). No multi-queue routing, no fleet control plane. | **Partial** |
| 9 | Orchestration-as-a-service API (platform modules run everything through one contract) | De-facto pattern exists but untyped and duplicated: fire-and-forget dispatch (`apps/mcp/tools_core.py:32-36`), background-thread dispatch pool ("routes incoming execution requests to physical Temporal workflows", `apps/uptp_core/engine.py:23-55`), start/cancel helpers per app (`apps/scraper/api.py:152-158`, `apps/governance/api.py:1311-1354`, `apps/capsules/services/capsule_execution.py:196-202`, `apps/admin_panel/api.py:261-298`). No single versioned, tenant-scoped orchestration API contract. | **Partial** |

**Gap counts (9 rows): Have 1 · Partial 6 · Missing 2.**

> **Count note (honesty):** the v5 master plan §1.3 previously cited "19 workflows / 71
> activities". The verified count (re-measured 2026-12-09 via `scripts/verification/verify_doc_counts.py`) is **18 `@workflow.defn` classes** and
> **63 `@activity.defn` registrations** in default worker mode
> (`apps/worker/worker_main.py:150-238`); scraper mode registers 1 workflow + 8
> activities (`:138-148`). The master plan was reconciled to 18/63 on 2026-12-09; this RFP uses the verified counts; see RFP-01 App. B §5.

---

## 3. Functional Requirements

Priority key: **P0** = release-blocking for CHRONOS v5 GA; **P1** = required for
program GA; **P2** = post-GA.

### Orchestration-as-a-Service

**RFP-03-FR-001 — Unified orchestration API.**
CHRONOS SHALL expose one versioned, tenant-scoped API for starting, signaling,
querying, cancelling, and observing workflows, replacing the ad-hoc
`get_temporal_client` + `start_workflow` call sites (e.g.
`apps/workflows/api.py:193`, `apps/uptp_core/engine.py:23-40`,
`apps/mcp/tools_core.py:32-36`).
*AC:* (a) HEPHAESTUS, NOMOS, PYTHIA, CRUCIBLE and ARTEMIS each start runs through
this API with typed request/response schemas; (b) no module outside CHRONOS imports
`temporalio` directly (CI grep gate); (c) every call carries tenant + actor context
that lands in search attributes.
**Priority: P0.**

**RFP-03-FR-002 — Code-first durable state machines.**
Workflows SHALL remain code-first (general-purpose language, deterministic replay
semantics), covering long-running multi-step processes with branches, parallelism,
and compensation — as today across the 18 registered workflow classes
(`apps/worker/worker_main.py:150-168`).
*AC:* (a) a workflow killed at any point resumes at the exact step after restart
(kill-mid-run suite); (b) non-determinism is caught by replay detection in tests;
(c) the existing workflows migrate to the API without behavior change.
**Priority: P0.**

**RFP-03-FR-003 — Retry policies & exactly-once activities.**
Every activity SHALL declare a retry policy (max attempts, backoff, non-retryable
error classes) and SHALL accept an idempotency key so that at-least-once delivery
produces exactly-once effects.
*AC:* (a) deliberately duplicated activity delivery produces one effect (keyed
dedupe table or upstream idempotency); (b) retry storms are capped per policy;
(c) non-retryable failures short-circuit to the workflow's compensation path.
**Priority: P0.**

**RFP-03-FR-004 — Durable timers.**
Workflows SHALL use durable timers for delays, polling backoff, and deadline
enforcement (introducing `workflow.sleep`-class semantics absent today).
*AC:* a workflow with a 24h timer survives 2+ restarts and fires once at the right
time (±5 s); timers are visible in the run's event history.
**Priority: P1.**

### Signals & Human-in-the-Loop

**RFP-03-FR-005 — Human-in-the-loop approval waits.**
A workflow SHALL be able to suspend durably awaiting a human decision (approval,
reject, edit) and resume on it — directly wiring NOMOS approval requests
(`apps/approvals/models.py:20`) into workflow waits instead of the current
request/response gate (`apps/ontology/action_executor.py:581-629`).
*AC:* (a) an approval-gated action started via NOMOS executes only after the
approver's decision, exactly once (NOMOS K2 scenario); (b) pending waits survive
restarts indefinitely; (c) escalation timeouts (FR-004 timers + `ApprovalRule.
escalation_timeout_hours`, `apps/approvals/models.py:166`) resolve the wait per rule.
**Priority: P0.**

**RFP-03-FR-006 — General signal interface.**
Running workflows SHALL accept typed external signals (data payloads, edge progress,
cancellation-with-grace) through the orchestration API, with authentication enforced
per signal.
*AC:* (a) signals delivered once or idempotently (duplicate signals tolerated per
workflow contract); (b) unauthorized signal attempts are denied and logged;
(c) signal history is queryable per run.
**Priority: P0.**

### Automate: Events & Schedules

**RFP-03-FR-007 — Event-condition triggers (Automate).**
Users SHALL be able to declare triggers of the form *event source + condition →
workflow run with bound parameters*, evaluated against platform events (Kafka topics
`apps/core/lib/events.py:43`, dataset-landing events from FATES/HEPHAESTUS, NOMOS
events) and object-state conditions (via AUGUR queries).
*AC:* (a) a trigger fires within 30 s of the event (p95) on the reference profile;
(b) condition evaluation is deterministic and logged (which predicate matched);
(c) duplicate events produce at most one run per trigger window (dedupe key);
(d) trigger lifecycle (create/pause/delete) is REST-exposed.
**Priority: P0.**

**RFP-03-FR-008 — Schedules, catch-up, and backfill.**
The platform SHALL support cron-style schedules per workflow (extending the
scrape-only `create_schedule`, `apps/scraper/api.py:774`) with timezone support,
catch-up policy (fire missed runs or skip), and range backfill runs with bounded
concurrency.
*AC:* (a) a paused-then-resumed schedule follows its declared catch-up policy;
(b) backfill of 1000 historical windows runs bounded-parallel and is cancellable;
(c) every scheduled run is attributable to its schedule in run history.
**Priority: P0.**

**RFP-03-FR-009 — Run history & observability.**
Every run SHALL have queryable event history, structured status (running/failed/
completed/cancelled/timed-out/waiting-human), searchable attributes (tenant,
module, workflow type, correlation ID), and metrics export.
*AC:* (a) `GET /runs` filters by attribute set; (b) `GET /runs/{id}/history` shows
every event incl. signals and timer fires; (c) metrics flow to the existing
interceptor pipeline (`MetricsInterceptor`, `apps/worker/worker_main.py:262-264`).
**Priority: P1.**

### Fleet & Platform

**RFP-03-FR-010 — Task-queue fleet management.**
CHRONOS SHALL route work across multiple named task queues with independent worker
pools (e.g. `default`, `scraper`, `functions`, `edge` — generalizing today's
scraper/default split, `apps/worker/worker_main.py:134-148`), per-queue concurrency
limits, and per-queue worker config.
*AC:* (a) an overloaded queue does not starve others (isolation test);
(b) a queue's workers can be scaled/restarted independently;
(c) routing rules are configuration, not code changes.
**Priority: P1.**

**RFP-03-FR-011 — Workflow versioning & safe deploys.**
Workflow code SHALL be versioned so that in-flight runs finish on compatible code
while new runs use the new version (worker-versioning discipline).
*AC:* during a rolling deploy, 100 concurrent long runs complete without
non-determinism errors; incompatible changes require an explicit version bump.
**Priority: P1.**

**RFP-03-FR-012 — Multi-tenancy & security.**
Runs SHALL be tenant-scoped end to end (namespaces or attribute enforcement),
workflow-visibility rights enforced by AEGIS, and worker connections TLS-secured in
production (the client currently documents TLS as a production must:
`apps/core/lib/temporal_client.py:24-28`).
*AC:* (a) cross-tenant run reads/starts return 403 in the adversarial suite;
(b) the air-gapped profile runs the whole plane with TLS internal or explicitly
localhost-scoped; (c) no workflow payload writes secrets to history in plaintext.
**Priority: P0.**

**RFP-03-FR-013 — Failure semantics & quarantine.**
Runs SHALL support compensation hooks, dead-letter/quarantine states for terminally
failed runs, and operator re-drive from the failure point.
*AC:* quarantined runs expose the failing step, inputs, and error; re-drive is
idempotent and audit-logged.
**Priority: P1.**

**RFP-03-FR-014 — Consumer adapters.**
CHRONOS SHALL ship typed adapter packages for its consumers: HEPHAESTUS pipeline
runs, NOMOS effect delivery + approval waits, PYTHIA agent workflows, CRUCIBLE eval
runs, ARTEMIS edge sync sessions.
*AC:* each consumer's smoke scenario runs through the orchestration API (FR-001)
without direct `temporalio` imports (CI gate).
**Priority: P1.**

**RFP-03-FR-015 — Worker fleet configuration & scaling.**
Worker pools SHALL be horizontally scalable with per-pool executor sizing
(generalizing `temporal_activity_max_workers`, `apps/worker/worker_main.py:246-253`),
health/readiness probes, and graceful drain on shutdown (pattern:
`worker_main.py:267-288`).
*AC:* killing 50% of workers mid-load loses no completed work and delays in-flight
steps ≤ one retry cycle.
**Priority: P1.**

**RFP-03-FR-016 — Local dev & air-gapped deployment.**
CHRONOS SHALL run in the laptop profile (dev server) and the air-gapped bundle
(signed images, no egress), with the same API surface as the cloud profile.
*AC:* `make`-driven local bring-up starts worker + dev server in ≤ 5 min; air-gap
bundle passes an offline install rehearsal.
**Priority: P1.**

---

## 4. Non-Functional Requirements (ISO/IEC 25010)

| ID | 25010 characteristic | Requirement | Concrete target |
|---|---|---|---|
| NFR-03-01 | Performance efficiency | Start latency (API → first workflow event) | p95 ≤ 250 ms on the reference profile |
| NFR-03-02 | Performance efficiency | Throughput | ≥ 1,000 activity executions/s per worker pool node; ≥ 100 concurrent trigger evaluations/s |
| NFR-03-03 | Performance efficiency | Trigger reaction time | Event → run start p95 ≤ 30 s (FR-007) |
| NFR-03-04 | Reliability | Durability | Zero lost acknowledged runs across full-cluster restart (kill-everything test) |
| NFR-03-05 | Reliability | Exactly-once effects | Duplicate activity delivery ≤ 0 duplicated external effects in the chaos suite (FR-003) |
| NFR-03-06 | Reliability | Timer accuracy | Durable timers fire within ±5 s of schedule after restarts (FR-004) |
| NFR-03-07 | Reliability | Approval waits | Pending human waits survive ≥ 30 days and ≥ 3 restarts (FR-005) |
| NFR-03-08 | Security | Tenant isolation | Zero cross-tenant run visibility/starts in the adversarial suite (with AEGIS) |
| NFR-03-09 | Security | Transport | TLS on worker↔server and API↔server in production profiles (client note: `apps/core/lib/temporal_client.py:24-28`) |
| NFR-03-10 | Security | History hygiene | Secrets/PII never in plaintext workflow payloads or search attributes (AEGIS markings honored) |
| NFR-03-11 | Maintainability | Test coverage | ≥ 85% on CHRONOS-owned code (API, adapters, trigger engine); all consumer adapters have smoke tests |
| NFR-03-12 | Maintainability | Determinism discipline | CI replay test on every registered workflow; no direct `temporalio` imports outside CHRONOS (grep gate) |
| NFR-03-13 | Portability | Deployment | Same plane runs in laptop, EU sovereign cloud, and air-gapped profiles (FR-016) |
| NFR-03-14 | Compatibility | Consumer contracts | Orchestration API v5 is additive-only; adapters pin the API version |

---

## 5. Technology Selection

| Component | Chosen | Foundation | Justification |
|---|---|---|---|
| Durable execution engine | **Temporal** (server + `temporalio` Python SDK) | **Exception** — MIT, Temporal Technologies (not ASF) | See §5.1: the only candidate providing durable state machines + signals + human-waits + exactly-once activity semantics; already integrated (18 workflows / 63 activities) |
| Event sources for triggers | **Apache Kafka** | ASF — **top-level** (active TLP per ASF board reports, 2026) | Already the event backbone (`confluent-kafka` dep `requirements.txt:40`; producer `apps/core/lib/events.py:43`) |
| Trigger condition evaluation | AUGUR query API + in-repo evaluator | Voyant (Apache-2.0) | Conditions are ontology predicates; no ASF component evaluates business predicates over an ontology |
| Scheduled triggering (cron) | Temporal Schedules (via the same engine) | Exception (MIT) — same as above | One scheduling plane; no second scheduler |
| Streaming analytics (adjacent, NOT orchestration) | **Apache Flink** (existing) | ASF — top-level | Already used for streaming jobs (`apps/streaming/workflow.py:48` `StreamingJobWorkflow`, "Flink Integration (FR-21)" `apps/worker/worker_main.py:164`). Flink processes data streams; it is **not** a general orchestration engine — see §5.1 |

### 5.1 Exceptions & why no ASF option qualifies

**Exception: Temporal (MIT license, Temporal Technologies; core server and SDKs are
MIT-licensed and self-hostable — verified 2026-12-08; the Java SDK is Apache-2.0 for
historical reasons).**

The ASF-first policy defaults orchestration to ASF candidates. Each was evaluated
against CHRONOS's required semantics — **durable state machines, signals, durable
human-in-the-loop waits, exactly-once activities, and long-running event-reactive
runs** — and only Temporal provides all five:

| Criterion | **Temporal** (MIT, Exception) | Apache Airflow (ASF TLP) | Apache DolphinScheduler (ASF TLP) | Apache Beam (ASF TLP) | Apache Flink (ASF TLP) |
|---|---|---|---|---|---|
| Primary model | Durable **state machines** in code (event-sourced replay) | Batch **DAG scheduling** (task instances over time) | Visual/low-code **DAG scheduling** | Unified batch+stream **data pipeline** API | Stateful **stream processing** engine |
| Long-running runs (days–months) | Native (history persists; sleeps are free) | Poor fit — DAG runs are batch-scoped; long waits need external machinery | Poor fit — same batch-DAG shape | Not a run orchestrator | Not a run orchestrator |
| Signals / external wakeups into a running run | **Native** (`@workflow.signal`) | Not a model (re-runs instead) | Not a model | Not supported | Event-driven per record, not per *process* |
| Human-in-the-loop durable waits | **Native** (`wait_condition`; used by approval flows) | Must fake via sensors/polling (airflow docs: "Airflow is not a data streaming solution") | Task pause ≠ durable decision wait | No | No |
| Exactly-once activity effects | Idempotent-activity discipline + retries + dedupe keys | At-least-once task attempts | At-least-once | Exactly-once is *data-shuffle* semantics, not step side effects | Same — data-stream state, not external side effects |
| Timers in-run | Durable timers | No (schedules are between runs) | No | Windows ≠ process timers | Event time ≠ process timers |
| Event-condition-trigger runs (Automate) | Schedules + signals + trigger engine on top | Dataset-timetable triggers only (batch) | Event triggers exist but DAG-scoped | — | CEP on streams, not workflow starts |
| Code-first (any logic, compensation) | Yes (general-purpose language) | Python DAGs, but batch-task shaped | Task types + low-code | Pipeline transforms | Dataflow operators |
| Fit for NOMOS approval waits / PYTHIA agent flows / ARTEMIS edge sync | Direct | Must build a second system beside it | Must build a second system beside it | Wrong layer | Wrong layer |

**Justification (policy-required wording):** Temporal is selected because it is
*faster and better than any ASF option* for this scope: ASF orchestration tools
schedule **batch DAGs** — they start tasks, watch them finish, and start the next
one; they do not give a run a durable memory, external signals, or a durable wait for
a human decision. The four semantics CHRONOS is built on (durable state machines,
signals, human-waits, exactly-once activities) exist in no ASF project at the
orchestration layer. Apache Flink — already in the platform for streaming — is the
closest ASF "stateful" system but is a data-processing engine (its state is data
state, not process state; its exactly-once is shuffle/checkpoint semantics, not side-
effect semantics), and the RFP explicitly keeps Flink at streaming scope. Choosing
Airflow-class tooling would require reimplementing precisely the hard parts
(signals, HITL, exactly-once effects) on top — strictly more code and more risk than
the exception. **Mitigation of lock-in:** the orchestration **API** (FR-001) is
Voyant's own; only CHRONOS internals bind to Temporal, and workflows are plain code
in-repo (Apache-2.0), so a future engine swap touches one module.

**Other exceptions (smaller):** `temporalio` Python SDK (MIT — same exception);
`confluent-kafka` Python client (BSD-3, Confluent — no ASF Python Kafka client
exists; the broker is Apache Kafka, ASF).

---

## 6. Deliverables & Milestones

Effort in engineer-weeks (estimates, basis: current worker/client/workflow surface
audited 2026-12-08; master-plan §5.11). Arrows = dependencies.

| Milestone | Deliverable | Effort | Dependencies |
|---|---|---|---|
| **M1 — Orchestration API** | FR-001 typed API + search attributes; FR-002 migration of existing call sites; FR-012 tenancy + TLS | 8 ew | → consumed by NOMOS, HEPHAESTUS, PYTHIA, CRUCIBLE, ARTEMIS; → consumes AEGIS (identity) |
| **M2 — Signals & HITL** | FR-006 signals; FR-005 approval waits wired to `apps/approvals`; FR-003 retry policies + idempotent activities | 7 ew | → **consumes NOMOS** (approval model), AEGIS (signal auth) |
| **M3 — Automate** | FR-007 event-condition triggers (Kafka + AUGUR predicates); FR-008 schedules/catch-up/backfill | 9 ew | → consumes AUGUR (condition queries), FATES/HEPHAESTUS (data-landing events), Kafka |
| **M4 — Fleet & ops** | FR-010 task-queue fleet; FR-011 versioning; FR-009 observability; FR-015 scaling | 9 ew | → consumes infra profiles (docker/`infra/`) |
| **M5 — Hardening** | FR-013 failure/quarantine; FR-014 consumer adapters; FR-016 laptop + air-gap | 7 ew | → consumes HEPHAESTUS/NOMOS/PYTHIA/CRUCIBLE/ARTEMIS smoke scenarios |

**Total: ≈ 40 engineer-weeks.** M1–M2 are P0 for program GA: NOMOS's kinetic
guarantees (RFP-02 K1/K2) cannot be met without them.

---

## 7. Acceptance Test Plan (ISO/IEC 29119)

**Test levels:**
1. **Unit** — orchestration API schemas, trigger condition evaluator, retry-policy
   validation, adapter request mapping.
2. **Integration** — worker registration/replay tests for every registered workflow
   (pattern: `tests/workflows/test_workflow_types.py`); approvals ↔ workflow waits;
   Kafka → trigger engine → run start.
3. **System** — multi-tenant adversarial suite; rolling-deploy versioning suite;
   chaos suite (kill workers/servers at randomized points).
4. **Acceptance** — the scenarios below on the reference profile.

**Key scenarios (gate = pass):**
- **C1 Kill-everything durability:** 1,000 mixed runs in flight; full-cluster restart
  3×; every acknowledged run completes exactly once with identical event history
  suffixes. (FR-002, NFR-03-04)
- **C2 Human wait endurance:** 100 approval-gated action runs; approvals issued up to
  7 days later across restarts; each executes exactly once on approval. (FR-005,
  NFR-03-07; = NOMOS K2)
- **C3 Signal correctness:** concurrent signals (including duplicates and
  unauthorized attempts) → correct workflow state transitions, denied attempts
  logged. (FR-006, NFR-03-08)
- **C4 Automate fidelity:** dataset-landing events × conditions → exactly the
  expected runs, within 30 s p95; duplicate events deduped; paused triggers fire
  nothing. (FR-007, NFR-03-03)
- **C5 Backfill:** 1,000-window backfill bounded-parallel, cancellable, each run
  attributable to the schedule. (FR-008)
- **C6 Exactly-once effects:** forced duplicate activity delivery (chaos) produces
  zero duplicated external effects across 10k activities. (FR-003, NFR-03-05)
- **C7 Rolling deploy:** 100 concurrent long runs across a version bump — zero
  non-determinism failures. (FR-011)
- **C8 Air-gap rehearsal:** full offline install + one end-to-end run per consumer
  adapter. (FR-016, NFR-03-13)

**Exit gates:** all P0 FRs automated (NFR-03-11); CI replay + no-direct-import gates
enforced (NFR-03-12); zero open P0/P1 defects; NFR-03-01/02/03 measured on the
reference profile and recorded in `docs/operations/`.

---

## 8. Out of Scope

- Workflow *content* logic: pipeline transforms (HEPHAESTUS), action semantics
  (NOMOS), prompts/evals (PYTHIA/CRUCIBLE), sync protocols (ARTEMIS). CHRONOS runs
  them; it does not define them.
- Stream processing — **Apache Flink** stays the streaming engine
  (`apps/streaming/`); CHRONOS is orchestration and must not absorb stream jobs.
- The removed v4 pipeline execution facade is **not** a baseline: HEPHAESTUS pipeline
  execution is built fresh on the CHRONOS API.
- Data lineage graph — **FATES**.
- Policy decisions (who may start/see runs) — **AEGIS**; CHRONOS enforces, not sets
  policy.
- Billing/metering of run compute (program-level: master plan §3.8).

---

## 9. Appendix A — Interfaces

**Consumed:**
- Temporal server (self-hosted; TLS in production) via `temporalio` SDK — the only
  module allowed to import it (CI gate).
- Apache Kafka topics (`apps/core/lib/events.py:43`) — event sources for FR-007.
- AUGUR query API — trigger conditions (FR-007).
- NOMOS approval model (`apps/approvals/models.py:20`) — HITL waits (FR-005).
- AEGIS — identity, run-visibility policy, signal authorization.

**Provided:**
- Orchestration API (REST + internal Python client): `start`, `signal`, `query`,
  `cancel`, `describe`, `list runs`, `history` (FR-001/006/009).
- Trigger API: `create/pause/delete/list triggers` (FR-007); Schedule API (FR-008).
- Events: `chronos.run.started|completed|failed|waiting_human|quarantined` (Kafka)
  — consumed by FATES (run lineage), NOMOS, operator UI.
- Worker contract: task queues `default|scraper|functions|edge` (FR-010) with typed
  activity registries.

## 10. Appendix B — Open Questions

1. **Temporal namespace-per-tenant vs. attribute-enforced tenancy:** namespace
   isolation is stronger but operationally heavier; needs an ops decision (M1).
2. **Trigger condition language:** JSON predicate blocks (safe, limited) vs. a small
   expression DSL vs. SPARQL subset — security review (AEGIS) required before M3.
3. **Exactly-once dedupe mechanism:** activity-side idempotency table (Postgres) vs.
   upstream natural idempotency per activity — needs per-activity audit during M2.
4. **Air-gap Temporal packaging:** bundling the dev server vs. a production
   cluster (Cassandra/PG/MySQL backend) in the air-gap image — size/support tradeoff
   for ARTEMIS-class deployments.
5. **Count reconciliation:** resolved 2026-12-09 — master plan §1.3 (previously
   "19 workflows / 71 activities") now adopts the verified counting basis,
   18 workflows / 63 activities (see §2 note).
