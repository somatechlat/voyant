# RFP-02 — NOMOS: Kinetic Layer, Governed Operations (Voyant v5)

| Field | Value |
|---|---|
| **Document ID** | VOYANT-RFP-02-NOMOS-V5 |
| **Module** | NOMOS — Kinetic Layer (`apps/ontology` action engine + `apps/webhooks`, `apps/notifications`, `apps/approvals`) |
| **Status** | Active |
| **Version** | 5.0.0 |
| **Date** | 2026-12-08 |
| **Compliance** | ISO/IEC/IEEE 29148 (SRS), ISO/IEC 25010 (quality), ISO/IEC 29119 (testing) |
| **Authors** | Voyant Platform Engineering |
| **Classification** | Internal — program baseline |
| **Related** | RFP-01 (AUGUR, semantic kernel), RFP-03 (CHRONOS, orchestration), VOYANT-V5-MASTER-PLAN-5.0.0 |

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

NOMOS is the **kinetic layer** of Voyant: the governed write path where decisions
become data. It owns action types with typed parameters, submission criteria
(pre-write validation), function-backed multi-object actions, side effects
(notifications, webhooks, external APIs, event streams), per-object action logs,
approval/proposal workflows, and the governed server-side function runtime.

This is the least-copied and highest-value idea in Palantir Foundry: every OSS
competitor in the semantics space (DataHub, TypeDB, Graphiti, Timbr, Cube) is
**read-only semantics**. NOMOS makes the governed write-back a first-class, open,
inspectable subsystem — Kill-Shot #2 of the v5 master plan ("the governed write path
is open"). AUGUR (RFP-01) defines what exists; NOMOS defines what may lawfully be
done to it — hence the name.

### 1.2 Why "NOMOS"

Greek *nómos* (νόμος): law, custom, that which is sanctioned. If AUGUR is the augur
who reads meaning, NOMOS is the law that governs action. The naming system is
Greco-Roman divination and order shared with the Voyant family: CHRONOS (time —
durable execution), AEGIS (shield — security), FATES (lineage), HEPHAESTUS (forge —
pipelines), PYTHIA (oracle — agents), CRUCIBLE (ordeal — evals), ARTEMIS (the edge).

### 1.3 Boundaries vs. Sibling Modules

| Boundary | Rule |
|---|---|
| NOMOS ↔ AUGUR | NOMOS reads the type/instance registry from AUGUR and validates every write against it. Object history entries (RFP-01 FR-009) are written by NOMOS for every action execution. |
| NOMOS ↔ CHRONOS | Long-running actions, approval waits, and effect delivery retries **consume the CHRONOS orchestration API** (durable timers, human-in-the-loop waits). NOMOS does not build its own job scheduler. |
| NOMOS ↔ AEGIS | `required_permission` checks delegate the decision to AEGIS (NOMOS passes the actor + permission; AEGIS decides). Approval routing may reference AEGIS roles. |
| NOMOS ↔ FATES | Every execution emits lineage events to FATES (decision lineage: who did what, to which objects, under which criteria). |
| NOMOS ↔ PYTHIA | Agents call actions as MCP tools under the **caller's** permissions (existing pattern: `apps/mcp/tools_ontology.py:344`); NOMOS never weakens its gates for machine callers. |

---

## 2. Palantir Benchmark Table

Scope = Palantir Foundry Ontology **kinetic** elements (9)–(14). Verdicts:
**Have**, **Partial**, **Missing** as defined in RFP-01.

| # | Palantir's implementation | Voyant today (evidence file:line) | Gap verdict |
|---|---|---|---|
| 9 | Action types with typed parameters (parameter schema, required/optional, types enforced at submission) | ActionType with parameter schema JSON: `apps/ontology/models.py:621-726` (`parameters:661`). Typed enforcement at execution: `validate_params` `apps/ontology/action_executor.py:234-280`, per-type checker `_check_param_type` `:684`. Lifecycle statuses (draft/active/deprecated): `apps/ontology/models.py:631-647`. | **Have** |
| 10 | Submission criteria (pre-write validation rules gating execution) | Rule schema on ActionType: `apps/ontology/models.py:668-672`. Rule evaluation `check_rules` `apps/ontology/action_executor.py:282-328` with handler registry `:794-797`: `status_check` (`:701`), `field_exists` (`:724`), `field_value` (`:744`), `permission_check` (`:766`, delegate `default_permission_check` `:126`). | **Have** |
| 11 | Function-backed actions (business logic, multi-object edits) | Functions can attach to action types: `Function.attached_to_action` `apps/ontology/models.py:804-811`; sandboxed runner exists: `apps/ontology/function_runner.py:138-139` (subprocess isolation, timeout kill `:397-401`, in/out schema validation). **But actions are single-object only**: `ActionExecution.target_object` is one FK `apps/ontology/action_executor.py:54-58`; mutation path `_apply_params_to_object` `:631` touches one object. No multi-object edit transaction. | **Partial** |
| 12 | Side effects (notifications, webhooks, external API calls) | Side-effect schema `apps/ontology/models.py:675-679` + dispatcher `execute_side_effects` `apps/ontology/action_executor.py:330-376` with handlers `:921-924`: `notification` (`:806`), `webhook` (`:827`), `audit_log` (`:861`), `field_update` (`:897`). Webhook delivery: HMAC-SHA256 signed (`apps/webhooks/services.py:1`, `:223-226`, header `X-Voyant-Signature` `:245`), exponential-backoff retries (`:143-187`), full delivery log (`apps/webhooks/models.py:84-143`). Notifications: multi-channel in_app/email/slack (`apps/notifications/models.py:102-105`) with per-user preferences (`:97-134`). Generic external API POST = the webhook path; richer auth/templating deferred to build (FR-008). | **Have** |
| 13 | Per-object action logs + approval / proposal workflows | Per-execution log with before/after state: `ActionExecution` (`target_object` FK `:54`, `previous_values:60`, `changes:65`, `actor:73`) `apps/ontology/action_executor.py:33-87`, indexed per tenant/object `:78-87`. Approval gating: `requires_approval` `apps/ontology/models.py:699-703` → `_request_approval` `apps/ontology/action_executor.py:581-629` → `ApprovalService.request_action_approval` `:596-598`. Approval rules with auto-approval conditions + escalation timeout: `apps/approvals/models.py:136-175`; REST approve/reject/history: `apps/approvals/api.py:24-150`. | **Have** |
| 14 | Server-side functions (typed ontology imports, governed runtime) | Governed runtime: `FunctionRunner` executes Python/TypeScript in isolated subprocesses with enforced timeouts and memory limits declared per function (`Function.timeout_seconds/memory_limit_mb` `apps/ontology/models.py:814-815`), input/output schema validation (`function_runner_tests.py` TestInputValidation/TestOutputValidation), function versioning + cache invalidation (`apps/ontology/function_runner.py:57` `_FunctionCache`). Lifecycle statuses exist (`models.py:744-751`). **Missing: typed ontology imports** — functions cannot reference ontology types/instances through typed bindings; they receive plain JSON (no `from voyant.ontology import ...` surface). | **Partial** |

**Gap counts (6 rows): Have 4 · Partial 2 · Missing 0.**

---

## 3. Functional Requirements

Priority key: **P0** = release-blocking for NOMOS v5 GA; **P1** = required for program
GA; **P2** = post-GA.

### Action Types & Submission

**RFP-02-FR-001 — Action type registry with lifecycle.**
The system shall maintain action types (name, description, target object type,
status draft→active→deprecated, version) as today
(`apps/ontology/models.py:621-726`) and SHALL reject execution of non-active types.
*AC:* (a) executing a draft or deprecated action returns a typed error naming the
status; (b) version increments on parameter/rule changes; (c) the REST surface
(`apps/ontology/api.py:473-543, 989-1096`) is preserved additively.
**Priority: P0.**

**RFP-02-FR-002 — Typed parameters with strict validation.**
Action parameters SHALL declare name, type (string/integer/float/boolean/date/
timestamp/enum/array/map/struct/geopoint), required flag, and optional constraints;
submissions are validated before any state change (pattern:
`validate_params` `apps/ontology/action_executor.py:234`).
*AC:* (a) wrong-type/missing-required params are rejected with per-param errors;
(b) optional params may be omitted; (c) parameter validation happens **before**
permission or rule evaluation side effects (order documented and tested).
**Priority: P0.**

**RFP-02-FR-003 — Submission criteria (pre-write validation).**
Action types SHALL declare pre-condition rules evaluated before execution; any
failing rule aborts the write with per-rule messages (pattern:
`check_rules` `apps/ontology/action_executor.py:282`, handlers `:701-797`).
*AC:* (a) built-in rule types `status_check`, `field_exists`, `field_value`,
`permission_check` behave as today (regression tests in
`apps/ontology/action_executor_tests.py`); (b) unknown rule types fail closed with a
precise message (`:306-320` behavior); (c) rule evaluation is side-effect-free.
**Priority: P0.**

**RFP-02-FR-004 — Extensible rule types.**
New rule types SHALL be registrable without modifying the executor core (handler
registry pattern, `apps/ontology/action_executor.py:794-797`), including
**function-backed rules** (a `Function` returning pass/fail + message).
*AC:* a function-backed rule runs in the `FunctionRunner` sandbox; a rule that
crashes fails closed and records the traceback in the execution log.
**Priority: P1.**

**RFP-02-FR-005 — Function-backed actions with multi-object edits.**
An action MAY attach a `Function` whose computed edit set spans multiple objects and
link instances; the executor SHALL apply the edit set as one atomic, recorded
transaction (all-or-nothing) with per-object history entries (AUGUR FR-009).
*AC:* (a) an edit set of N objects commits atomically — injected failure at object
k leaves objects 1..k-1 unchanged; (b) each object gets its own history entry with a
shared correlation ID; (c) `ActionExecution` records the full object-ID set
(extending the single `target_object` at `apps/ontology/action_executor.py:54`);
(d) cardinality constraints (AUGUR FR-004) hold after the batch.
**Priority: P0.**

### Side Effects

**RFP-02-FR-006 — Notification side effects.**
Side effects SHALL deliver notifications through the existing multi-channel center
(`apps/notifications/models.py:15-134`) honoring per-user channel preferences.
*AC:* a `notification` side effect creates a Notification for each opted-in channel;
preferences suppress opted-out channels; delivery attempts are logged.
**Priority: P0.**

**RFP-02-FR-007 — Webhook side effects (signed, retried, tracked).**
Side effects SHALL deliver HTTP webhooks with HMAC-SHA256 signatures, exponential
backoff, and a queryable delivery log — preserving current behavior
(`apps/webhooks/services.py:223-246`, `:139-206`; `apps/webhooks/models.py:84-143`).
*AC:* (a) receiver can verify `X-Voyant-Signature`; (b) failed deliveries retry per
policy and end in `failed` with `last_error` set; (c) `retry_failed` re-drives
deliveries (`services.py:72`); (d) no secret is ever returned by the read API.
**Priority: P0.**

**RFP-02-FR-008 — External API effects (Apache Camel routes).**
Side effects SHALL optionally route through Apache Camel integration routes for
external systems requiring auth schemes, payload templating, or protocol adapters
beyond plain HTTP POST.
*AC:* (a) a Camel-routed effect with header-auth + JSON template reaches a test
service; (b) route failures enter the same retry/delivery-log pipeline as FR-007;
(c) routes are declarative (no compiled code per endpoint) and versioned with the
action type.
**Priority: P1.**

**RFP-02-FR-009 — Evented side-effect fan-out (Apache Kafka).**
Every action lifecycle event (requested, approved, executed, undone, effect-failed)
SHALL be published to tenant-scoped Kafka topics via the existing producer
(`apps/core/lib/events.py:43-180`) for downstream consumers (FATES, PYTHIA, ARTEMIS).
*AC:* (a) topics `nomos.action.*` receive events with schema-versioned payloads;
(b) publish failure does not lose the execution record (outbox or documented
at-least-once semantics); (c) event consumers can rebuild the action log
(idempotent replay).
**Priority: P1.**

### Logs, Approvals, Undo

**RFP-02-FR-010 — Per-object action logs.**
Every execution SHALL append an immutable log entry (actor, params, before/after
diff, rule results, effect outcomes, correlation ID) — extending the existing
`ActionExecution` record (`apps/ontology/action_executor.py:33-87`).
*AC:* (a) `GET /objects/{id}/actions` returns the complete per-object log;
(b) entries are append-only; (c) the log and AUGUR history (FR-009) are mutually
consistent (shared correlation ID).
**Priority: P0.**

**RFP-02-FR-011 — Approval / proposal workflows (durable).**
Actions marked `requires_approval` (`apps/ontology/models.py:699`) SHALL create
approval requests (`apps/approvals/models.py:20`) governed by configurable approval
rules with auto-approval conditions and escalation timeouts
(`apps/approvals/models.py:136-175`); **waiting for approval SHALL be a durable
CHRONOS workflow wait**, not a request-thread hold.
*AC:* (a) pending approvals survive process restart and resume execution on
approval (CHRONOS human-in-the-loop wait, RFP-03 FR-005); (b) approve/reject flows
(`apps/approvals/api.py:91-146`) execute or discard the action exactly once;
(c) escalation timeout transitions the request per rule; (d) proposal view shows the
would-be diff before approval.
**Priority: P0.**

**RFP-02-FR-012 — Undo / revert.**
Undoable actions (`apps/ontology/models.py:682-689`) SHALL revert via declared undo
rules (pattern: `undo` `apps/ontology/action_executor.py:378-492`, handlers
`status_revert:933`, `field_revert:952`) or full snapshot revert (`_full_revert:651`),
recorded as a new log entry with status `undone` (`:42`).
*AC:* (a) undo restores `previous_values` exactly; (b) double-undo is rejected;
(c) undo of a multi-object action (FR-005) reverts the whole correlation set
atomically; (d) undo is itself permission-checked.
**Priority: P0.**

### Server-Side Functions

**RFP-02-FR-013 — Typed ontology imports for functions.**
Server-side functions SHALL import ontology types as typed bindings (e.g. a typed
handle with property names, link navigation, and validated writes limited to the
action's edit set) — replacing untyped JSON-only access.
*AC:* (a) a Python function references `Order.status` by name and receives a
clear error on schema mismatch; (b) writes through bindings are intercepted and
added to the atomic edit set (FR-005), never applied out-of-band; (c) TypeScript
functions get generated type declarations from the ontology schema.
**Priority: P1.**

**RFP-02-FR-014 — Governed function runtime & lifecycle.**
Functions SHALL follow a publish lifecycle (draft→published→deprecated,
`apps/ontology/models.py:744-751`) with immutable published versions, enforced
resource limits (`:814-815`), and the isolation guarantees of `FunctionRunner`
(subprocess isolation `function_runner.py:139`, timeout kill `:397-401`).
*AC:* (a) published versions cannot be edited (new version required);
(b) deprecated functions refuse execution (`function_runner_tests.py:232` pattern);
(c) a resource-exceeding function is killed and logged, not the worker;
(d) cache invalidates on version change (`function_runner.py:359` test pattern).
**Priority: P0.**

### Exposure & Concurrency

**RFP-02-FR-015 — Actions as permission-inherited tools.**
Every active action type SHALL be auto-exposed as an MCP tool (existing pattern:
`apps/mcp/tools_ontology.py:344-348`) and to the intent engine
(`apps/intent/engine.py:1183-1185`) **under the caller's permissions** — identical
gates for human and machine callers.
*AC:* (a) a caller lacking `required_permission` (`models.py:692`) is denied via
every entry point (REST, MCP, intent) with identical semantics; (b) tool schemas are
generated from the parameter schema; (c) approval-gated actions create approval
requests for machine callers exactly as for humans.
**Priority: P0.** *(Kill-Shot #3 enabler: agents act on the ontology under governance.)*

**RFP-02-FR-016 — Idempotency & concurrency control.**
Executions SHALL accept idempotency keys (exactly-once effect within a window) and
SHALL honor optimistic-concurrency versions on target objects
(`Object.version`, `apps/ontology/models.py:235-238`).
*AC:* (a) replaying a submission with the same key produces one execution and one
set of effects; (b) concurrent conflicting edits surface 409 semantics with the
conflicting version.
**Priority: P1.**

**RFP-02-FR-017 — Submission dry-run.**
Submitters SHALL be able to dry-run an action: parameter validation + submission
criteria + proposed diff + planned effects, without applying anything.
*AC:* dry-run output matches what a real run would have done on the same state
(verified by paired-run tests); dry-run leaves zero state change and zero effect
deliveries.
**Priority: P2.**

---

## 4. Non-Functional Requirements (ISO/IEC 25010)

| ID | 25010 characteristic | Requirement | Concrete target |
|---|---|---|---|
| NFR-02-01 | Performance efficiency | Single-object action round trip (p95, excluding effects) | ≤ 250 ms on the reference profile |
| NFR-02-02 | Performance efficiency | Submission-criteria evaluation | ≤ 50 ms for ≤ 10 rules; function-backed rule ≤ 500 ms |
| NFR-02-03 | Performance efficiency | Effect delivery throughput | ≥ 500 webhook deliveries/s per node with retries enabled |
| NFR-02-04 | Reliability | Effect delivery | At-least-once with bounded retries; every terminal outcome recorded in the delivery log (zero silent failures) |
| NFR-02-05 | Reliability | Atomicity | Multi-object edit sets are all-or-nothing under crash (kill-mid-commit test) |
| NFR-02-06 | Reliability | Approval durability | Pending approvals survive restart of API + workers with zero lost or duplicated executions |
| NFR-02-07 | Security | Permission enforcement | Zero unauthorized executions across REST/MCP/intent in the adversarial suite (with AEGIS) |
| NFR-02-08 | Security | Function sandbox | Functions have no DB credentials, no ambient network to internal services (egress allowlist), enforced timeout/memory kill (baseline: `function_runner.py:139-401`) |
| NFR-02-09 | Security | Secret handling | Webhook secrets at-rest protected (encrypted column or KMS), never in API responses or logs |
| NFR-02-10 | Maintainability | Test coverage | ≥ 85% on executor/rule/effect code paths; every handler type has positive+negative tests |
| NFR-02-11 | Maintainability | Rule/effect registry | Adding a handler requires no change to `ActionExecutor` core (open-closed, plugin registry) |
| NFR-02-12 | Portability | Effect transport | All effects work in the air-gapped profile with egress explicitly allowlisted; Kafka optional via config |
| NFR-02-13 | Compatibility | API stability | `apps/ontology/api.py` action endpoints and `apps/approvals/api.py` keep contracts within v5 (additive only) |

---

## 5. Technology Selection

| Component | Chosen | Foundation | Justification |
|---|---|---|---|
| Evented side-effect fan-out | **Apache Kafka** (broker) | ASF — **top-level** (active TLP per ASF board reports, 2026) | Already the repo's event backbone (`confluent-kafka` dependency `requirements.txt:40`; producer `apps/core/lib/events.py:43`); durable, replayable streams fit action-log rebuild (FR-009) |
| External API effects / EIP routing | **Apache Camel** | ASF — **top-level** (active TLP; VP + PMC per ASF leadership 2026) | The ASF-standard integration framework (350+ connectors, Enterprise Integration Patterns); covers auth schemes, templating, protocol adapters without bespoke code per endpoint |
| Action engine | In-repo `ActionExecutor` (custom) | Voyant (Apache-2.0) | 975-line executor with rules/effects/undo/approval already built and tested (`apps/ontology/action_executor.py`, `action_executor_tests.py`); no ASF project models Palantir-class submission criteria + undo + approval gating |
| Function runtime | In-repo `FunctionRunner` (custom) | Voyant (Apache-2.0) | Sandboxed multi-language execution with schema validation; no ASF library equivalent (see Exceptions) |
| Workflow waits / retries | Temporal via **CHRONOS** (RFP-03) | — (see RFP-03 exception) | Durable approval waits and effect-retry timers consume CHRONOS; NOMOS builds no schedulers |
| Delivery logs / approval store | **PostgreSQL** (existing) | PostgreSQL License | Same exception as RFP-01 §5.1 |

### 5.1 Exceptions & why no ASF option qualifies

| Exception | Why it is not ASF | Why no ASF option qualifies |
|---|---|---|
| **confluent-kafka** (Python client) | BSD-3, Confluent Inc. | The ASF has no maintained Python Kafka client; `kafka-python` is unmaintained/non-ASF. The broker is Apache Kafka (ASF). Only the client binding is excepted. |
| **In-repo action engine & function sandbox** | Voyant code | No ASF project provides submission-criteria engines, undo semantics, approval gating, or sandboxed Python/TS function execution as composable libraries. Candidates considered: Apache Syncope (identity governance, wrong domain), Apache Taverna/Bean (retired or batch-oriented), Dapr (CNCF, not ASF, and runtime-sidecar-shaped rather than library). Custom code over the tested v4 executor is faster and better than any ASF option. |
| **Temporal** (durable waits) | MIT, Temporal Technologies | Justified in full in RFP-03 §5.1 (documented exception vs Airflow/DolphinScheduler/Beam/Flink). |
| **PostgreSQL** | PostgreSQL License | As RFP-01 §5.1: no ASF relational DB qualifies for the multi-tenant OLTP workload. |

---

## 6. Deliverables & Milestones

Effort in engineer-weeks (estimates, basis: v4 executor/webhook/approval code volume
audited 2026-12-08; master-plan §5.11). Arrows = dependencies.

| Milestone | Deliverable | Effort | Dependencies |
|---|---|---|---|
| **M1 — Governed write core** | FR-001/002/003 hardening; FR-005 multi-object atomic edits + correlation IDs; FR-010 per-object logs | 10 ew | → consumes AUGUR (type registry, history entries); ← feeds FATES (decision lineage) |
| **M2 — Effects fabric** | FR-006/007 preserved; FR-008 Camel routes; FR-009 Kafka fan-out | 9 ew | → consumes AEGIS (egress allowlists); Kafka/Camel deploy profile (infra) |
| **M3 — Durable approvals & undo** | FR-011 approval waits on CHRONOS; FR-012 undo incl. batch undo | 8 ew | → **consumes CHRONOS orchestration API** (human-in-the-loop waits); → consumes AEGIS (approver roles) |
| **M4 — Server-side functions** | FR-013 typed ontology imports; FR-014 lifecycle governance | 9 ew | → consumes AUGUR (schema introspection for typed bindings); AEGIS (function permissions) |
| **M5 — Exposure & polish** | FR-015 MCP/intent tool parity; FR-016 idempotency; FR-017 dry-run | 5 ew | → consumes PYTHIA surface (tool catalog); AEGIS |

**Total: ≈ 41 engineer-weeks.** M1 + M3 are P0 for the program GA (governed write and
approval durability are the kinetic half of Kill-Shot #2).

---

## 7. Acceptance Test Plan (ISO/IEC 29119)

**Test levels:**
1. **Unit** — parameter checkers, each rule handler, each effect handler, each undo
   handler (positive + negative per handler — pattern already in
   `apps/ontology/action_executor_tests.py`).
2. **Integration** — executor ↔ approvals ↔ CHRONOS waits; effects ↔ webhook receiver
   harness; Kafka round trip; Camel route against a stub external API.
3. **System** — full REST/MCP/intent journeys; multi-tenant adversarial suite.
4. **Acceptance** — the kinetic kill-shot scenario below.

**Key scenarios (gate = pass):**
- **K1 Governed multi-object action:** function-backed action edits 50 linked objects
  atomically; crash injection at 25%; final state is exactly all-50 or none-50; logs
  and history consistent under shared correlation ID. (FR-005, NFR-02-05)
- **K2 Approval durability:** 100 approval-gated submissions; workers killed and
  restarted twice; every request executes exactly once after approval, none executes
  before. (FR-011, NFR-02-06)
- **K3 Effect truth:** webhook receiver fails 3× then succeeds; delivery log shows the
  full attempt chain; HMAC verification passes; secrets absent from logs/API. (FR-007,
  NFR-02-04/09)
- **K4 Uniform gates:** same action called via REST, MCP tool, and intent engine by a
  non-permitted actor → identical denial; permitted actor → identical behavior.
  (FR-015, NFR-02-07)
- **K5 Undo fidelity:** single and multi-object undos restore exact prior state;
  double-undo rejected; undo permission-checked. (FR-012)
- **K6 Sandbox containment:** malicious functions (infinite loop, memory hog, network
  scan, ORM probe) are killed/denied with zero collateral effect. (FR-014, NFR-02-08)

**Exit gates:** all P0 FRs automated (NFR-02-10); handler-registry open-closed check
(NFR-02-11) enforced in CI (adding a handler edits only registry modules); zero open
P0/P1 defects; throughput targets measured on the reference profile.

---

## 8. Out of Scope

- Semantic layer (types, links, computed properties, export) — **RFP-01 AUGUR**.
- Workflow scheduling, task queues, event-condition triggers — **RFP-03 CHRONOS**.
- Access-control policy decisions and markings enforcement — **AEGIS** (NOMOS
  delegates permission checks; `default_permission_check`
  `apps/ontology/action_executor.py:126` is a placeholder to be wired to AEGIS).
- Lineage graph and impact analysis UI — **FATES**.
- Agent planning/evals (agents are *callers* of NOMOS actions) — **PYTHIA / CRUCIBLE**.
- Billing/metering of action executions (program-level: master plan §3.8).
- Multi-object *transactions across tenants* — never (tenant isolation is absolute).

---

## 9. Appendix A — Interfaces

**Consumed:**
- AUGUR — type registry, object reads/writes, history writer, schema introspection
  (for FR-013 typed bindings).
- CHRONOS orchestration API — durable approval waits (FR-011), effect retry timers.
- AEGIS — permission decisions (FR-015), approver roles, egress allowlists.
- `apps/core/lib/events.py` — Kafka producer; `apps/core/events.py` — channel
  publishers.

**Provided:**
- REST: action execution surface (existing `apps/ontology/api.py` action endpoints;
  `apps/approvals/api.py` approve/reject/history) + new:
  `POST /actions/{name}/execute` (idempotent), `POST /actions/{name}/dry-run`,
  `GET /objects/{id}/actions`, `POST /actions/{id}/undo`.
- MCP tools: one tool per active action type, schema generated from parameters
  (extends `apps/mcp/tools_ontology.py:344`).
- Events: `nomos.action.requested|approved|executed|undone|effect_failed` (Kafka,
  schema-versioned) — consumed by FATES, PYTHIA, ARTEMIS.

## 10. Appendix B — Open Questions

1. **Camel runtime shape:** JVM sidecar (Camel core) vs. Camel K on Kubernetes vs.
   pure-Python effects with Camel only for heavy adapters? Air-gap packaging differs
   materially per choice.
2. **Approval semantics for batches:** one request per multi-object action vs. per
   object? Needs a product decision before M3.
3. **Effect ordering guarantees:** per-object ordering vs. global ordering on the
   Kafka topics — FATES replay requirements decide this.
4. **Typed-import ergonomics (FR-013):** codegen declarations for TypeScript are
   straightforward; Python typed bindings may need a shim package distribution —
   cost estimate deferred to M4 design review.
5. **`default_permission_check`** (`apps/ontology/action_executor.py:126`) currently
   grants simple string matching; the exact AEGIS delegation contract must be
   specified by the AEGIS RFP — flag for cross-RFP alignment.
