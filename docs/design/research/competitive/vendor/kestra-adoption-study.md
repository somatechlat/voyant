# Kestra adoption study — vendor research (adopt over build)

**Date:** 2026-12-16 · **Type:** research only, NO CODE · **Mandate:** "check out Kestra and use
whatever they already have built into Voyant" — adopt Kestra's open-source capabilities instead of
building them.
**Scope:** Kestra open-source core (Apache-2.0) vs Kestra Enterprise Edition (EE) feature split,
UI study, integration shape for the Voyant stack (Lit 3 + TS + Vite console and Django core — code truth
`apps/core/api.py`), HITL/receipts overlay, risks.
**Honesty markers:** `verified` = read on a live Kestra source (docs/GitHub/LICENSE) today;
`[unverified]` = not confirmed today; `[inferred]` = my synthesis. Nothing below describes an
unviewed screenshot. No raw hex. No model-brand strings (law VOY-UIUX-D-02 respected in prose).
**Screens referenced:** `screens/19-workflows-scheduler.md` · `screens/05-pipelines-versioning.md` ·
`screens/06-scraper.md` (Runs/Schedules tabs, ex-06e) · `screens/10-streaming-alerting.md` · `screens/20-compute-runtime.md` ·
`plans/2026-12-16-IMPLEMENTATION-PLAN.md` (PKG-W1).

---

## 0. TL;DR verdict

**Hybrid, Kestra-core-first.** Kestra's Apache-2.0 core is a complete orchestration engine —
cron/trigger scheduler, DAG executor with retries/backoff, event triggers, subflows, KV store, SLA
checks, execution history with Gantt, a REST API and an MCP server — and it closes Voyant's biggest
backend hole (`spec-only · gap: scheduler not implemented (storage-only)`, screens 19 + 06e,
PKG-W1) **without writing a runner**. What Kestra does not have and never will: Voyant's dual-drive
law (agent+human parity), REJECT-SELF, the receipts ledger, undo-by-new-receipt, tenant binding and
cost attribution. Those stay ours and wrap Kestra execution. **Recommended shape: ADOPT Kestra core
as the execution engine behind screens 19/05/06e/10, ADAPT with our receipted HITL layer on top,
BUILD only the governance plane (receipts, RBAC, secrets policy, cost).** Do **not** embed the
Kestra UI in the console (its AI sidebar carries model branding and its own IA would fight our
screen specs); drive the REST API and render our own token-locked screens.

Verdict counts across §5's 25-row matrix: **ADOPT 10 · ADAPT 11 · BUILD 4**.

---

## 1. Coverage log (URLs read live, 2026-12-16)

| # | URL | What it settled |
|---|---|---|
| 1 | `https://kestra.io/docs` | docs index, current version 2.1, plugin/AI posture, EE pointer |
| 2 | `https://github.com/kestra-io/kestra` | README, repo layout (scheduler/, executor/, worker/, webserver/, ui/, jdbc-*), 30.5k stars, Apache-2.0 badge |
| 3 | `https://raw.githubusercontent.com/kestra-io/kestra/develop/LICENSE` | **LICENSE file read in full: Apache License 2.0, Copyright 2019 Kestra Technologies — `verified`** |
| 4 | `https://kestra.io/docs/enterprise` | EE scope: multi-tenancy, SSO, RBAC, worker groups, secrets managers, audit logs; EE = "additive overlay, not a fork" |
| 5 | `https://kestra.io/pricing` | the authoritative Core vs Cloud vs EE comparison table (rows quoted in §3) |
| 6 | `https://kestra.io/docs/workflow-components` | flow/tasks/namespace/triggers/inputs/outputs/checks/labels/subflows/errors/retries/timeout/concurrency/SLA/finally/afterExecution/quotas/approval inventory |
| 7 | `https://kestra.io/docs/workflow-components/approvals.md` | `Approval` task exists **in every edition**; `assignment`, `title`, `case`, `inAppNotification`, Approvals page = EE |
| 8 | `https://kestra.io/docs/concepts/secret.md` | **OSS has no secret store** — `secret()` reads base64 env vars `SECRET_*`, no encryption at rest, no audit, no ACL; EE = secrets manager + namespace scoping |
| 9 | `https://kestra.io/docs/task-runners.md` + `.../task-runners/types.md` | Process + Docker runners = OSS; Kubernetes, AWS Batch/EC2/Lambda, Azure Batch/VM, Google Batch/GCE/Cloud Run, Huawei CCI = EE |
| 10 | `https://kestra.io/docs/workflow-components/triggers.md` | 6 core trigger types (Schedule, Flow, Webhook, Polling, Realtime, MCP Tool), `when`/`dependsOn`, locks, unlock, `stopAfter`, backfill pointer |
| 11 | `https://kestra.io/docs/workflow-components/sla.md` | SLA types MAX_DURATION / AVG_DURATION (badge `editions="OSS,EE,Cloud"`) / EXECUTION_ASSERTION, behaviors CANCEL/FAIL/NONE, label-driven alerting |
| 12 | `https://kestra.io/docs/concepts/kv-store.md` | KV store core (namespace-scoped, typed, TTL, tasks/API/Terraform/`kv()`); cross-namespace `allowedNamespaces` = EE |
| 13 | `https://kestra.io/docs/architecture` | Java/JVM, 6 server roles, JDBC queue Postgres/MySQL all editions, other queues EE, gRPC workers all editions, TLS/mTLS/JWT worker auth = **EE (OSS channel is plaintext w/ optional shared login)**, Prometheus+OTel |
| 14 | `https://kestra.io/orchestration/databricks` | Databricks plugin capability + "Runs on: self-hosted or Kestra Cloud · Apache 2.0"; UC table trigger, SQL gates, ephemeral clusters |
| 15 | `https://kestra.io/blogs/kestra-plugins-ai-ecosystem` | plugin map: LLM-provider tasks, vector DBs, Tika/Apify ingestion, transform/serdes, scripts 18 runtimes, GPU runners, Soda quality, DataHub lineage |
| 16 | `https://kestra.io/resources/data/databricks-alternatives` | framing page (Kestra #1 of 13; self-described as orchestration control plane, "open-source core + enterprise features") |
| 17 | `https://kestra.io/llms.txt` + `llms-full.txt` | doc index; REST API "OSS"; MCP server "50 tools in open source, 79 in Enterprise"; `namespace` context var EE; "listeners" only as legacy MultipleCondition how-to (see §5 row 5) |
| 18 | `https://api.github.com/repos/kestra-io/plugin-databricks` | **plugin license field: Apache License 2.0 (spdx Apache-2.0) — `verified`** |
| 19 | `https://kestra.io/docs/ui/executions`, `.../docs/ui/flows`, `.../workflow-components/triggers`, `.../triggers/schedule-trigger` | screenshot sources (§4) |

**Screenshots downloaded and VIEWED** (all fetched via curl to the session temp dir and read as
images; URLs are the live CDN assets of the pages in row 19):

| File | Source asset | What it shows |
|---|---|---|
| kst_01 | `executions-overview.CDoBoPZy.png` | Executions list: filters, Total Executions chart, table id/start/end/duration/namespace/flow/labels/state/trigger icon; left nav Workspace + Tenant sections |
| kst_02 | `execution-gantt-view.5HYx5UiB.png` | Gantt: nested iterations per_region 3 iterations 1 failed → per_quarter 4 iterations 1 failed, red/green bars, per-attempt offsets +0.01s, "Go to first failure", "Failed only" |
| kst_03 | `execution-logs-view.D1gbv8l8.png` | Logs tab: per-task groups consume_events/transform/load, **Attempt 1/1** chips, INFO lines w/ timestamps, tabs Overview/Gantt/Logs/Input-Output/Metrics/Dependencies/Audit Logs/Assets |
| kst_04 | `executions-timeline.0GPFs5c3.png` | Timeline swimlanes per namespace, 68 runs 28 failed chips, zoom/Now controls, Success/Failed legend |
| kst_05 | `flow-editor.pYAZURCu.png` | YAML Flow Code editor, tabs Flow Code/No-code/Topology/Docs/Files/Blueprints/Context, "3 Revision(s)", "1 Dependencies", "1 Error(s)", Playground toggle, Save |
| kst_06 | `topology-editor.B3OdRoEi.png` | split view: YAML left, Topology DAG canvas right (Triggers group → task nodes, dotted edges, zoom controls) |
| kst_07 | `triggers-administration.CFO7oA3F.png` | Tenant → Triggers: Add/Manage, table id/flow/namespace/execution/last-triggered/backfill/**Enabled toggles**, Export CSV; sidebar padlocks on Policies, KV Store, Secrets, Audit Logs, Quotas, Concurrency Limits, IAM |
| kst_08 | `05-Flows-Flow.oXdXySk_.png` | Flow overview: KPI tiles Success Ratio 100%, Failed 0%, In Progress 0, Pending 0, donut, per-date chart, tabs Overview/Executions/Edit/Revisions/Triggers/Logs/Metrics/Dependencies/Concurrency/Audit Logs/Apps/Tests |
| kst_09 | `backfill1.D6bDvdrN.png` | Flow Triggers tab: trigger row `io.kestra.plugin.core.trigger.Schedule`, **Next evaluation date Fri Aug 7 2026 10:40 AM**, Last evaluation, Backfill executions button, Enabled toggle; "Audit Logs" tab carries a lock |
| kst_10 | `execution-results-overview.DA0zoky4.png` | Execution Overview: live DAG Triggers every_15m → consume_events 0.21s → transform 0.02s → load 0.02s, labels incl. system.correlationId, 1 Attempt(s), 3/3 Task(s), Replay + Actions |

---

## 2. What Kestra is (verified, one paragraph)

Kestra (Kestra Technologies, founded 2021; 30.5k GitHub stars) is a declarative, event-driven
orchestration control plane: flows are YAML (`id`, `namespace`, `tasks`, `inputs`, `outputs`,
`triggers`), tasks are plugin classes (`io.kestra.plugin.*`), expressions are Pebble `{{ }}`.
Architecture: six stateless server roles (Executor, Worker Controller, Worker, Scheduler,
Webserver, Indexer) over a JDBC queue (Postgres/MySQL) with workers connected via gRPC; one
repository DB plus internal object storage for task files. "Everything as code and from the UI":
YAML editor, no-code editor and AI copilot edit the same flow; revisions/drafts, Git sync and a
Terraform provider exist. Current release line 2.1 (2.0 was a major rewrite: gRPC worker
controller, `when`/`dependsOn` replacing trigger `conditions`, `Loop` replacing ForEach). It is a
JVM/Gradle codebase — an ops-profile unlike our Python stack (see §8).

---

## 3. License truth — Apache-2.0 core vs Enterprise (the honesty question)

**`verified` — LICENSE file read from GitHub raw:** Apache License Version 2.0, "Copyright 2019
Kestra Technologies", standard terms. The **kestra-io/kestra repo is Apache-2.0**. EE is not in
this repo: docs/architecture states EE "is an additive overlay on the open-source core — not a
fork", supplied as separate artifacts implementing the same contracts.

**What is in the Apache-2.0 core** (pricing table "Included" for Kestra Core + docs badges):
declarative workflows · unlimited flows/executions · 3,000+ plugins (marketing count on the docs
home; the plugin page itself is titled "Hundreds of Plugins" — exact count `[unverified]`) ·
scheduling + event triggers · code and no-code editors · draft revisions · AI copilot (hosted
provider) + AI-agent/RAG task types + MCP server (50 tools OSS) · **Approval task** · SLA checks ·
KV store · namespaces · subflows · retries/timeout/concurrency · Process + Docker task runners ·
JDBC queue on PostgreSQL or MySQL · REST API · Terraform provider · `kestractl` CLI · basic
authentication · Prometheus/OTel metrics.

**What is Enterprise-only** (pricing table "Not included" for Core; EE/Cloud columns):
SSO (OIDC) · SCIM · LDAP · **RBAC + user management** · **service accounts and API tokens** ·
**built-in secrets manager + external secret managers** · dedicated per-namespace storage ·
**Policies / restricted plugins** · Promote dev→prod · **Assets and lineage** · **Audit logs** +
log shipping · Cases · unit tests for flows · **remote task runners (Kubernetes + all cloud
batch/VM runners)** · **Worker Groups / worker isolation** · **multi-tenancy** · custom queue
backends (Kafka/Redis/AMQP/PubSub/NATS/SQS/EventHubs) · **Quotas** (docs/workflow-components/quotas
says "in Kestra Enterprise") · Reusable Inputs · Approval `assignment`/cases/Approvals page ·
`namespace` execution context var · TLS/mTLS/JWT on the worker gRPC channel · external log data
store.

**The three findings that matter most for Voyant:**

1. **Secrets:** OSS has **no secret store at all** — `secret()` reads base64-encoded `SECRET_*`
   environment variables; docs explicitly concede "no encryption at rest, no audit trail, and no
   access control". EE adds the secrets manager. This is a hard conflict with 09 §6 policy → §5
   row 8, §8 risk R4.
2. **Governance is EE:** RBAC, audit logs, multi-tenancy, API tokens, SSO — exactly the set
   screen 13/17/09/15 need. We must not depend on Kestra for any of it; ours already exists
   (AEGIS, receipts ledger, X-Tenant-ID binding).
3. **HITL exists in core, governance-grade HITL does not:** the `Approval` task pauses an
   execution for a human decision **in every edition**, but requester/assignee restriction,
   approval cases and the Approvals page are EE. Kestra has approvals — Kestra has **no
   receipts**: no before/after snapshots, no undo-by-new-receipt, no REJECT-SELF, no lane parity.
   That is precisely Voyant's layer (§6).

Plugin licensing: plugins live in separate repos; **kestra-io/plugin-databricks is Apache-2.0
(`verified`, GitHub license field)**. "Enterprise plugins" exist as a category (pricing row) —
which plugins are EE is per-plugin `[unverified]` beyond the Databricks one; the OPA orchestration
page self-describes as "EE plugin".

---

## 4. UI study — what humans get (only screenshots I viewed, §1 files)

**Flow authoring (kst_05/06):** a monaco-style YAML editor with live validation, code folding and
a revision counter; sibling tabs for a **no-code block editor**, a **topology DAG canvas** (trigger
group → task nodes with dotted edges), docs, namespace files, blueprints and a context inspector.
`Export flow` and `Playground` (draft mode) are one click away. Humans get three synchronized ways
to author the same declarative artifact.

**Execution inspection (kst_01/02/03/04/10):** an executions list with date/state filters and a
count+duration chart; per-execution: an Overview with a **live DAG** (node = task with duration and
state chip), a **Gantt** with nested loop iterations and per-attempt bars ("Go to first failure",
"Failed only"), **Logs** grouped per task with an **"Attempt 1/1"** chip per attempt and level
filtering, Input/Output, Metrics, Dependencies, Audit Logs, Assets tabs, and a Timeline swimlane
view across namespaces. Header carries labels (incl. `system.correlationId`), attempt counts and
`3/3 Task(s)`. `Replay` is first-class. This is production-grade run observability — exactly the
VOY-19-001/002/005/006 furniture, minus receipts and cost.

**Triggers (kst_07/09):** a Tenant → Triggers management table (bulk toggle, unlock, delete state,
export CSV) and a per-flow Triggers tab showing trigger type, last triggered, **Next evaluation
date** (kst_09: "Fri, Aug 7, 2026 10:40 AM"), last evaluation, a **Backfill executions** button and
an **Enabled toggle**. The padlocks in kst_07's sidebar (Policies, KV Store, Secrets, Audit Logs,
Quotas, Concurrency Limits, IAM) and the locked "Audit Logs" tab in kst_09 mark restricted
surfaces — for the documented ones (Audit Logs, Quotas, Policies, IAM, Secrets) the EE mapping is
confirmed by §3; the KV Store lock's exact meaning (EE vs admin-only) is `[unverified]` — KV is
documented core, so it likely means privileged.

**What humans get overall:** author, schedule, backfill, inspect per-attempt, replay, pause — with
an execution record per run. **What they do not get:** receipts, undo-by-new-receipt, an approvals
inbox, lane labels, tenant binding, cost attribution, token-locked Voyant chrome.

**The AGENT lane in Kestra** (relevant because Voyant's agent lane must *draft* these artifacts):
(a) flows are API-driven YAML — an agent with a token can create/edit flows and triggers exactly
like a human (parity by construction, VOY-19-008-friendly); (b) an **MCP server ships in OSS**
(50 tools: flows, executions, logs, KV, namespace files) plus an MCP Tool Trigger that exposes a
flow as a callable tool; (c) plugin tasks call LLMs/agents as ordinary steps (AI-task family,
provider-agnostic per the plugin blog — labels stay "LLM (configurable, System Settings)" per
D-02); (d) the Kestra UI itself has an AI copilot sidebar — **we do not surface it** (D-02
model-branding risk, §8 R5). The dangerous gap: Kestra's API will happily let an agent **enable a
trigger** and cause unattended firing — which VOY-19-009 forbids. Our gate must intercept that
(§6).

---

## 5. Capability-by-capability adopt/adapt/build matrix

Columns: Kestra capability · Core or EE · Voyant gap it closes · Verdict · Notes.
Verdicts: **ADOPT** = embed Kestra as-is behind our API · **ADAPT** = embed + our layer ·
**BUILD** = ours (Kestra core cannot provide it).

| Kestra capability | Core or EE | Voyant gap it closes | Verdict | Notes |
|---|---|---|---|---|
| 1. Cron/trigger engine — `Schedule` trigger, cron+timezone, `when` calendar helpers, lock/unlock, `stopAfter`, **next-evaluation date** | Core | **PKG-W1 gap**: `spec-only · gap: scheduler not implemented (storage-only)` (06e §10, VOY-19-004, PLAN-M5-02) | **ADOPT** | This is the whole point. `ScrapeSchedule` records map 1:1 to `Schedule` triggers; next-fire (rendered `—` today, AC-19-004/AC-06E-005) becomes a real API read (kst_09 proves the field exists) |
| 2. Backfill + `recoverMissedSchedules` | Core | 05 backfill/replay UX (`BackfillIn` exists live but no scheduler) | **ADOPT** | kst_09 backfill button; we gate backfills behind approval like any run |
| 3. DAG execution — flowable tasks, `errors`/`finally`/`afterExecution`, retries constant/exponential/random, task timeout, per-step attempts | Core | VOY-19-001/002 (DAG card, `attempt x/2` + backoff) | **ADOPT** | Attempt chips in kst_03 match VOY-19-002's rendering target; retry policy travels in our YAML artifact |
| 4. Event triggers — Webhook, Polling (JDBC/HTTP/file), Realtime (message buses), plugin file/message triggers | Core + plugins | 10 streaming/alerting triggers, 06e event-driven collection, VOY-19-004 `API` type | **ADOPT** | Webhook trigger is the `API` trigger type; file-arrival = 06e. Realtime worker failover documented |
| 5. Flow triggers + subflows (`Subflow`, `subflow()`, `dependsOn`) | Core | 05 composition, cross-workflow dependency ("listeners"): no `listeners` concept in 2.x — legacy MultipleCondition how-to maps to Flow triggers (`verified` in llms-full) | **ADOPT** | Use Flow triggers where the brief's "listeners" were meant |
| 6. SLA checks + conditions — MAX_DURATION / AVG_DURATION / EXECUTION_ASSERTION, `when`, pre-run `checks`, label-on-breach | Core (AVG_DURATION badge `editions="OSS,EE,Cloud"`) | VOY-19-003 SLA 90 min + breach alert to shared inbox | **ADAPT** | MAX_DURATION 90 min + `labels: sla: miss` + Flow trigger → our webhook → inbox + receipt. Kestra alerts to Slack; our inbox is the system of record |
| 7. KV store — namespace-scoped typed values, TTL, tasks/API/Terraform/`kv()` | Core (cross-namespace `allowedNamespaces` = EE) | shared state for scraper templates (06B), schedule watermarks | **ADOPT** | e.g. polling-trigger dedupe state (the UC table trigger uses exactly this) |
| 8. Secrets handling | **OSS = env vars only; EE = secrets manager** | 09 §6 credential policy, VOY-20-009 (human-only credential binding) | **ADAPT** | Deal-breaker detail: OSS `SECRET_*` env has no encryption/audit/ACL → secrets stay in **our** store, injected per-execution or via side-channel; EE secrets manager is the compliant upgrade path. Never write a credential into flow YAML |
| 9. Task runners — Process + Docker | Core | 20 compute targets (job warehouse/pool classes), script steps for 06E/05 | **ADOPT** | Docker runner is the default; fits `infra/standalone` compose profile |
| 10. Task runners — Kubernetes, cloud batch, cloud VMs (7 kinds) | **EE** | 20 autoscale/ephemeral sandboxes (VOY-20-005/006) | **ADAPT** | Without EE we bridge via our own worker calling Docker runner, or buy EE; note Kestra Cloud excludes Process/Docker runners entirely |
| 11. Worker groups / worker isolation / `workerSelector` routing | **EE** | 20 pools per purpose (extract/query/agent) | **BUILD** | Our pool model + quotas remain ours; `[unverified]` whether a single OSS worker topology suffices at our scale |
| 12. Plugin catalog — scripts (18 runtimes), HTTP, JDBC, fs, transform, serdes, dbt, tika, apify, soda, datahub, notifications | Core (per-plugin EE possible) | 02 sources, 06E extract step, 25 document extraction, 27 retrieval plumbing | **ADOPT** | 3,000+ marketing count `[unverified]`; "hundreds" on the catalog page. License per plugin repo — check before adopting any given plugin |
| 13. Databricks plugin — SubmitRun/CreateJob/SQL/UC/CLI, UC table trigger, idempotent submit | Core, **Apache-2.0 `verified`** | 20 compute runtime "job warehouse" class; benchmark rows §2.1 Lakeflow Jobs | **ADOPT** | Matches the benchmark framing page: "Databricks runs the compute, Kestra decides when" |
| 14. YAML flow versioning — revisions, draft revisions, Git sync, Terraform, `kestractl` | Core (Promote dev→prod = EE; unit tests = EE) | 05 pipelines versioning (VOY-05-901..905), `publicado v3` publish gate | **ADAPT** | Our server-enforced snapshot bindings (05 replay guards) stay authoritative; Kestra revisions ride inside our receipted publish. Human-only publish maps to flipping triggers from `disabled: true` to enabled |
| 15. Execution history — list, DAG overview, Gantt, timeline, logs, metrics, replay | Core (UI + API) | VOY-19-005/006 runs table + run inspector | **ADAPT** | We render from the API into screen 19 (not iframe); we add receipt link + cost per run. "Audit Logs/Assets" tabs are EE-gated data (§3) — do not spec against them |
| 16. Notifications — notification/Slack/email/PagerDuty-class plugins, `errors`/`afterExecution` hooks | Core plugins | 10 notifications + shared inbox | **ADAPT** | Route to our inbox/webhook first; external channels optional per 10 preferences |
| 17. REST API + webhooks — API-first ("every UI action is an API call"), interactive OpenAPI | Core (basic auth; **API tokens/service accounts = EE**) | the entire integration surface | **ADAPT** | Our API is the only caller with tenant binding `X-Tenant-ID` ↔ JWT (VOY-19-010); Kestra sits behind it. Basic-auth-only in OSS matters (§8 R4) |
| 18. Multi-tenancy / tenants | **EE** | VOY-19-010 tenant binding, 09 tenant isolation | **ADAPT** | Map Voyant tenant → Kestra namespace prefix or one instance per tenant `[inferred]`; isolation enforced by us. Real Kestra tenants cost EE |
| 19. Namespaces — hierarchical grouping, scope for flows/files/KV | Core | 05/06e workspace grouping | **ADOPT** | e.g. namespace `tenant.acme.jobs` |
| 20. Approval task — pause execution for human decision, onWait/onApprove/onDeny, expiry, autoApprove | Core (assignee/cases/Approvals page = EE) | 14 approvals, 06e J4 unattended-run gate | **ADAPT** | Kestra can pause a flow for a human — but has no REJECT-SELF, no receipts, no lane parity. Our gate wraps it (§6); note `autoApprove` must be off in every generated flow |
| 21. Audit logs (+ shipper) | **EE** | 15 receipts ledger, 09 AEGIS audit | **BUILD** | Our receipts ledger is the audit system of record; EE log shipper optional later |
| 22. RBAC / SSO / SCIM / LDAP / service accounts | **EE** | 13/17 auth, REJECT-SELF enforcement, agent grants | **BUILD** | Our AEGIS + Grant Studio; Kestra core basic auth is internal-only |
| 23. Concurrency limits (flow-level `concurrency`) + Quotas | concurrency Core; **Quotas = EE** (tenant "Concurrency Limits" UI padlock meaning `[unverified]`) | 20 sandbox quota (VOY-20-006), run caps for 06E | **ADAPT** | flow `concurrency` core is enough for run caps; tenant quotas stay ours |
| 24. MCP server (50 tools OSS / 79 EE) + MCP Tool trigger + AI agent/RAG task types | Core | 07 agents/MCP, YACHAQ tool lane | **ADAPT** | Flows callable by our agents — but every tool call that mutates (create flow, **enable trigger**, backfill) goes through Grant Studio + REJECT-SELF (AC-AG-003) |
| 25. Cost attribution / budget metering | **absent** `[unverified]` beyond Cloud task-run billing | VOY-19-006 cost per run, VOY-20-004 cost/hour | **BUILD** | Kestra exposes durations/attempt counts (kst_08/10) — we compute cost from our own compute rates |

**Counts: ADOPT 10 (rows 1–5, 7, 9, 12, 13, 19) · ADAPT 11 (6, 8, 10, 14–18, 20, 23, 24) ·
BUILD 4 (11, 21, 22, 25).**

---

## 6. HITL overlay design note — dual-drive law wrapping Kestra execution

Kestra gives us **execution mechanics**; Voyant's law gives them **legitimacy**. The overlay:

**Artifacts at parity (VOY-UIUX-D-01, AC-19-008).** Both lanes produce the same YAML flow/schedule
artifact — an agent drafting via `voyant.workflow.draft` and a human in the tool-sheet emit an
identical schema. Kestra helps here: the artifact is declarative YAML, and Kestra re-renders YAML
for any change regardless of entry point (UI/API), so the artifact cannot fork by lane. Every
artifact carries `agent-drafted` vs `human-authored` provenance labels (D-02: never a model name).

**Trigger enable and publish = approval items (14, REJECT-SELF ×2, AC-AG-003, VOY-19-009).**
An agent may create a flow and its triggers, but always in `disabled: true` state. "Enable
schedule" and "publish version" are human-only decisions in /approvals + inbox; on approval our
API calls Kestra to flip the trigger (`PUT /api/v1/{tenant}/triggers/set-disabled` or flow
update). The requesting principal's Approve affordance is hidden AND the service refuses
fail-closed with a denial receipt. Kestra would happily fire what an agent enabled — our gate is
the only thing preventing unattended firing; no bypass path may exist (no direct Kestra credentials
for agents).

**Every execution = a receipt (15; VOY-19-005/006).** Kestra keeps execution records (id, states,
attempts, logs) but **no receipts**. On every execution-started / execution-ended event (webhook or
polled from `GET /executions`), our API writes a receipt row: `audit_id`, workflow+version, trigger
type (cron/API/manual per VOY-19-004), per-step events with timestamps/attempt numbers (mapped
from task-run attempts seen in kst_03), compute reference + cost attribution (ours, row 25), and
the lane label. The run inspector on screen 19 renders Kestra's timeline data **behind** the
receipt link — the receipt chain, not Kestra's history, is the audit of record.

**Undo = new receipt (VOY-19-007, VOY-UIUX-U-03).** Kestra has Replay (re-run) but no undo
semantics. For a materialize step, undo is **re-materialize previous snapshot** executed as a new
run + new receipt referencing the original; never a silent revert. Replay/kill/pause actions from
screen 19 are themselves receipted events.

**In-flow approvals (Kestra `Approval` core task) as the unattended-run gate (06E J4).** Where a
flow must pause mid-run (e.g. before publishing a scraped dataset), insert the core `Approval`
task — human decision recorded by our receipt around it. Keep `autoApprove` disabled (it would
violate VOY-19-009) and treat its reviewer identity as the human actor of record. The EE-only
`assignment` restriction is why the *real* authorization stays in our layer.

**SLA breach = dual-drive inbox item (VOY-19-003).** SLA breach labels (`sla: miss`) trigger a
Flow-triggered notification into our shared inbox, writing an alert receipt; the human applies the
response (pause, kill, SLA change) — an agent may propose it, never apply it.

**Fail-closed honesty (AC-19-011, PLAN-GOV-06).** If the Kestra API is unreachable, screens 19/06e
render `unavailable`/`spec-only · gap` and never fabricate runs. The gap label on 19/06e flips off
only when firing is proven end-to-end (PLAN-VV-06).

---

## 7. Integration architecture sketch

```mermaid
flowchart TD
  C19[Console 19 Workflows and Scheduler]
  C05[Console 05 Pipelines and Versioning]
  C06E[Console 06e Scraper Cloud]
  AGT[Agent lane - drafts via granted tools]
  API[Voyant API - FastAPI core]
  GATE{Approval gate - REJECT-SELF twice}
  INBOX[Shared dual-drive inbox - screen 14]
  RCP[Receipts ledger - screen 15]
  KAPI[Kestra REST API - Apache 2.0 core]
  KSCH[Kestra Scheduler - cron and polling]
  KEXEC[Kestra Executor state machine]
  KWK[Workers - Process or Docker task runner]
  KTASK[Plugin tasks - scrape validate materialize notify]
  KEVT[Execution records - Gantt logs attempts]
  UI[Runs table and run inspector with receipt links]

  C19 --> API
  C05 --> API
  C06E --> API
  AGT --> API
  API --> GATE
  GATE -->|human decision| RCP
  GATE -->|pending or denied| INBOX
  RCP -->|publish or enable trigger| KAPI
  KAPI --> KSCH
  KAPI --> KEXEC
  KSCH -->|fires schedule| KEXEC
  KEXEC --> KWK
  KWK --> KTASK
  KEXEC --> KEVT
  KEVT -->|webhook or poll back| API
  API --> UI
  RCP --> UI
```

Reading rule: Kestra is a **replaceable engine behind our API** (only YAML + REST/JSON cross the
boundary, both Apache-2.0-licensed surfaces) — if the engine is ever swapped, the receipts and
screens do not move. Console 19/05/06e/10 never talk to Kestra directly; agents never hold Kestra
credentials.

---

## 8. Risk register

| # | Risk | Impact | Mitigation |
|---|---|---|---|
| R1 | **EE license boundary** — without EE we lose: secrets manager, RBAC, audit logs, SSO/SCIM/LDAP, API tokens/service accounts, multi-tenancy, worker groups, K8s/cloud task runners, quotas, flow unit tests, Promote, Assets/lineage, log shipper | Governance plane and scale features unavailable inside Kestra | Design assumes EE is **never** purchased: RBAC/audit/receipts/tenancy are ours already (AEGIS, 15, 13/17); secrets per R4; runners per row 9/10. If K8s-native execution or secrets manager become mandatory, EE is a priced option, not a dependency. Also note EE feature set can move (e.g. `pluginDefaults` was removed and reimplemented as EE Policies) — re-verify on upgrades |
| R2 | **Java/JVM ops footprint** — Gradle/JVM service with 6 roles, internal storage, its own DB schema, vs our Python/FastAPI + Postgres stack | New runtime to build, monitor, tune; on-call surface grows; team skill mix | Run Kestra as one container (`server local`, Postgres backend — both OSS queue options) behind docker-compose like the rest of `infra/standalone`; pin the image version; Prometheus/OTel endpoints feed our 22 monitoring; treat it as an appliance, not a codebase we modify |
| R3 | **Versioning/upgrades** — 2.0 had breaking changes (trigger `conditions` removed → `when`/`dependsOn`; ForEach→Loop); plugin and engine versions move independently | Upgrade can break stored YAML flows | Pin engine 2.1.x + pin plugin versions in flow YAML; keep our YAML artifacts in our versioning store (05) so flows survive engine swaps; CI dry-run parses flows before publish; read the migration guide each bump |
| R4 | **Secrets** — OSS `secret()` = base64 env vars: no encryption at rest, no audit, no ACL; every flow on the instance can read every secret; gRPC worker channel plaintext in OSS; basic auth only | Violates 09 §6 policy outright if used as system-of-record; credential exposure | Secrets live in **our** store (Vault path of `apps/core/lib/secrets.py` per existing claims); inject at execution start via inputs/env on the runner, never in flow YAML; mask from logs (Kestra masking is best-effort only — transformed values leak, `verified`); keep Kestra on an internal network; if audit-grade secret access is required → EE secrets manager or our own injection service |
| R5 | **UI/model-branding drift** — Kestra UI ships an AI sidebar with model branding and its own IA | D-02 violation; two competing UIs; token-lock violations | Never iframe or link the Kestra UI in the product; render screens 19/05/06e/10 from our API; keep Kestra UI for operators only (or disable its copilot) |
| R6 | **Agent bypass** — Kestra's API/MCP server lets any authenticated caller enable triggers, backfill, replay | Unattended firing without human approval (VOY-19-009 breach) | Agents get no Kestra credentials; all writes through our API + approval gate; generated flows ship `disabled: true`; REJECT-SELF denial receipts tested (PLAN-GOV-03) |
| R7 | **Honesty drift** — flipping 19/06e gap labels before firing is proven | The exact dishonesty the specs forbid | Gap labels removed only with end-to-end evidence (a stored `ScrapeSchedule` visibly firing and producing a receipted run); until then next-fire renders `—` per AC-19-004 |
| R8 | **Single-vendor feature churn** — marketing counts (3,000+ plugins), EE boundaries and pricing change | Matrix rows can rot | This study is dated; re-verify rows 8/10/11/20/23 against docs at each engine bump; plugin licenses checked per repo before adoption |

---

## 9. Top 5 consequences for the implementation plan

1. **PKG-W1 stops being "NEW runner" and becomes an integration package** (`kestra-adapter`):
   REST adapter + receipt bridge + trigger-sync from `ScrapeSchedule` records. PLAN-M5-02 ("the
   scheduler runner shall fire stored cron") is closed **by delegation** to the Kestra Scheduler
   (matrix row 1) — dramatically less code than a bespoke cron engine, at the cost of the R2 JVM
   appliance. Milestone M5's exit wording stays honest until an end-to-end firing is proven (R7).
2. **Screen 19 becomes a rendering of Kestra execution data behind receipts** — DAG card
   (VOY-19-001), `attempt x/2` + backoff (VOY-19-002), runs table and inspector (VOY-19-005/006)
   map to execution/task-run/attempt fields verified in kst_02/03/10; **next-fire renders a real
   value** (kst_09) once the adapter lands, retiring the `—` of AC-19-004; SLA 90 min (VOY-19-003)
   becomes a core `MAX_DURATION` SLA + label-routed inbox alert. Every run row writes a receipt;
   undo stays re-materialize-as-new-receipt (VOY-19-007).
3. **Screen 05 versioning stays ours, Kestra YAML is the transport** — publish (`merge solo
   humano`) maps to creating/updating the flow and flipping triggers out of `disabled: true` after
   human approval; draft revisions (core) serve the agent-lane draft loop; our server-enforced
   snapshot bindings (replay guards) remain authoritative because Kestra has no equivalent.
   VOY-05-903/904 drift-remediation stays `spec-only · gap` (Kestra has no remediation engine
   either — `[inferred]` from docs read).
4. **Screen 06e schedules go live the same day as 19** — `ScrapeSchedule` CRUD is already live and
   maps 1:1 to `Schedule` triggers (cron_expr/timezone/enabled → cron/`disabled`); the unattended-
   run approval gate (J4) is implemented as trigger-enable approvals (§6); the 06E extract step
   runs as Kestra plugin tasks (HTTP/fs/scripts, rows 12) under the Docker runner.
5. **10 and 20 consume Kestra events instead of new plumbing** — 10's alert rules and inbox ingest
   Kestra execution/SLA events via webhook/poll (rows 4/6/16); 20's compute targets map to task
   runners (Process/Docker now, K8s/cloud runners behind EE) while cost/hour, quotas and ephemeral
   sandboxes (VOY-20-004/005/006) remain **ours** — Kestra has no cost meter (row 25). PKG-O's
   O3 (workflows) inherits the adapter from PKG-W1 rather than building orchestration twice.

---

## 10. Open questions (honest gaps in this study)

- Exact plugin-count and the full EE-plugin roster beyond plugin-databricks `[unverified]`.
- Whether the "KV Store"/"Concurrency Limits" sidebar padlocks (kst_07) mean EE-only or
  admin-only `[unverified]` (docs say KV + flow concurrency are core).
- Kestra behavior at our target scale (thousands of schedules) `[unverified]` — the README claims
  millions of executions; no independent load data read today.
- Approval-task reviewer identity → our receipt actor mapping needs a spike (task-run `by` field
  vs JWT actor) `[inferred]`.
- Whether OSS basic-auth can be disabled entirely in favor of our API as sole caller
  `[unverified]`.
