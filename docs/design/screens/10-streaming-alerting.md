# VOY-UIUX-F-10 — Streaming, Alerting & Notifications Console

**Compliance:** ISO/IEC/IEEE 29148:2018 · ISO 9241-11 · ISO 9241-210 · ISO/IEC 25010:2023 · WCAG 2.2 AA
**Status:** Specification of record for the streaming/alerting-family screens. Live surfaces bind to verified routes only; forward surfaces are tagged `spec-only`. Doc-truth: nothing here invents an endpoint or a shipped UI.
**Parent docs:** `docs/design/08-PALANTIR-BENCHMARK.md` (§3 Streaming + Data Health/Monitoring rows) · `docs/design/09-AGENTIC-ADMIN.md` (fail-closed §8) · `docs/design/10-FLOWS.md` (J5 incident loop, J2 receipts).
**Tokens:** every visual constant is a name from `docs/design/tokens/voyant-tokens.json` (`theme.*`, `spacing.*`, `radius.*`, `motion.*`, `layout.*`, `typography.*`, `viz.*`) — raw hex is a gate violation.
**ID scheme:** screens `VOY-UIUX-F-10-<nn>`; acceptance `AC-10-<nnn>`.
**Evidence base (verified 2026-12-15):** `apps/streaming/api_cluster.py` + `api_windowed_cdc.py` (routes), `apps/streaming/kafka_io.py` + `apps/core/lib/transport.py` (mTLS), `apps/core/alerting_api.py` + `alerting_models.py`, `apps/notifications/api.py`, `apps/webhooks/api.py`, `apps/sensors/api_read.py` + `webhook_in.py`, `view-streaming.ts`, `view-alerting.ts`, `infra/standalone/docker-compose.storage.yml`.
**Shell note:** mocks show the spec shell (nav + canvas + right **agent rail**, `10-FLOWS §10`); the dashboard ships `<saas-sidebar>` today. Live routes: `/admin/streaming`, `/admin/alerting`, `/admin/notifications` (`dashboard/src/main.ts`); spec route names below are forward.

## 1. VOY-UIUX-F-10-01 — Streaming Ops (cluster + jobs)

**Status:** live UI (`view-streaming.ts`: cluster cards, jobs table, job detail drawer with vertices/checkpoints/metrics, submit modal) bound to verified `/streaming/*` routes. Streaming **topics/consumers** are split to F-10-02.
**Compliance:** ISO/IEC/IEEE 29148:2018 · ISO 9241-11 · ISO 9241-210 · ISO/IEC 25010:2023 · WCAG 2.2 AA

### 1.0 DUAL-DRIVE (VOY-UIUX-D-01) — agent lane / human lane / meeting points

*Module-wide for F-10-01…F-10-04 — derived from each sub-screen's AGENT CONTRACT (§1.8, §2.8, §3.8, §4.8) and permission matrix (§1.7, §2.7, §3.7, §4.7).*

| Lane | Surface on this screen | Powers | Limits |
|---|---|---|---|
| Agent-driven | Agent rail proposals on every sub-screen — job restart/cancel proposals (F-10-01), lag anomaly reports with citations (F-10-02), alert-rule proposals from observed anomalies (F-10-03), notification summaries + drafted replies (F-10-04); tools `voyant.jobs.list\|cancel`, `voyant.status`, `voyant.tables.list`, `voyant.kpi` via `POST /v1/mcp-gateway/tools/call` (unpermitted invisible) | drafts alert rules and job-action requests; triages anomalies using API-returned values only; correlates lag → job; summarizes unread notifications | REJECT-SELF (AC-AG-003): never approves its own destructive request and never self-activates its proposed rule; job submit/cancel/savepoint, jar delete and rule CRUD are approval-required; never auto-silences rules during an outage; never renders `unknown` as `0`; never touches HMAC secrets; never deletes notifications or claims a delivery without the delivery record |
| Human-driven | Submit job modal · job drawer Cancel / Savepoint+cancel · jar delete (typed confirm) · rule editor + Evaluate now · Ack / Mark read / Preferences · webhooks incl. HMAC secret (human-only) | authors the same rules and job actions directly; acknowledges notifications; manages webhooks and secret material; tunes per-channel preferences | same artifacts and the same receipts at parity; HMAC secret material never rendered, echoed or exported; every write toast-cites its audit action |

**Where the lanes meet:** (1) **approval gates** — agent-requested job submits/cancels/savepoints and agent-proposed rules arrive `◔ pending` in Approvals Inbox (screen 14) with rail `[Approve]`/`[Reject]`; the proposing agent's approve affordance is absent and the API refuses (REJECT-SELF, AC-AG-003). (2) **shared receipts** — both lanes write the same receipts (`/admin/audit` entries, rule history, delivery records) into the one ledger (screen 15); ack state changes roll back on non-2xx — never a silent queue.

### 1.1 Purpose + user stories
1. Operator: see cluster health (TaskManagers, slots, config drift) before touching any job.
2. Data engineer: find the failed job, open its exceptions/checkpoints, and restart or savepoint-cancel it.
3. Agent owner: let the agent watch jobs and propose cancel/restart, but a human approves destructive moves.
4. Auditor: every submit/cancel/savepoint action is a receipt (J5 forensics).
5. New user: understand the streaming surface from the empty state without reading docs.

### 1.2 Annotated mock — canvas: cluster + jobs
```
┌────────────────────────────────────────────────────────────────────┐
│ A Shell nav   Streaming ▸ cluster (Flink)     [Refresh][Submit job] │
│ ┌───────┐ ┌────────────────────────────────────┐ ┌──────────────┐ │
│ │nav …  │ │ B cluster cards: TaskManagers ●2    │ │ C Agent rail │ │
│ │Stream.│ │   slots 8/8 · jobs 5 running ·      │ │ "Job etl-07  │ │
│ │Alert. │ │   health OK ●  config drift: none   │ │  failed at   │ │
│ │Notif. │ │ D jobs table                         │ │  checkpoint  │ │
│ │       │ │  ID      name     status    uptime   │ │  3 — shall   │ │
│ │       │ │  job-7   etl-07   FAILED ▲  2h14m    │ │  I restart?" │ │
│ │       │ │  job-6   cdc-02   RUNNING ●  5d03h   │ │              │ │
│ │       │ │  job-5   agg-11   RUNNING ●  5d03h   │ │ [Approve]    │ │
│ │       │ │ E drawer: vertices · checkpoints ·   │ │ [Reject]     │ │
│ │       │ │   metrics · exceptions (mono)        │ │              │ │
│ └───────┘ └────────────────────────────────────┘ └──────────────┘ │
└────────────────────────────────────────────────────────────────────┘
```

### 1.3 Layout regions (→ tokens)
| Region | Content | Tokens |
|---|---|---|
| A Shell nav | fixed nav 240px/64px | `layout.sidebar-width`, `layout.sidebar-collapsed`, `theme.light.surface-sidebar` |
| B Cluster cards | TM count, slots, health glyph | `theme.light.surface-card`, `radius.md`, `viz.1`…`viz.12` |
| D Jobs table | sticky header, mono IDs | `layout.table-row-height`, `typography.family.mono` |
| E Job drawer | vertices/checkpoints/metrics/exceptions | `layout.detail-panel-width`, `zIndex.overlay` |
| C Agent rail | plan preview, approval buttons | `shadow.glass`, `theme.light.surface-elevated` |

### 1.4 Buttons & controls + forms & fields
`Refresh` · `Submit job` (modal: jar select from `GET /streaming/jars`, entry class, args, parallelism → `POST /streaming/jobs/submit`) · per-row `Open` · drawer actions `Cancel` (`POST /streaming/jobs/{id}/cancel`) · `Savepoint + cancel` (`POST /streaming/jobs/{id}/savepoint`) · `Delete jar` (`DELETE /streaming/jars/{jar_id}`, typed confirm) · config read-only panel (`GET /streaming/cluster/config`). Destructive actions are approval-required for agent-originated requests (§1.8).

### 1.5 State matrix (all 9 states, fail-closed)
| State | Rendering |
|---|---|
| empty | "No jobs running" + `Submit job` + link to F-10-02 stream setup |
| loading | skeleton cards + table (`theme.light.surface-input`) |
| denied 401/403 | hard denial card with `require_permission` reason; never an empty list |
| degraded (cluster unreachable) | fail-closed banner "Streaming control plane unavailable — job actions disabled"; cached data carries `◔ stale` + timestamp; **no optimistic job state** |
| partial-data | e.g. overview OK, metrics endpoint failing → per-panel `◔ partial` + retry |
| pending-approval | agent-requested cancel/savepoint shows `◔ pending` + Approvals link (`/v1/approvals`) |
| conflict | job state changed since drawer opened (e.g. FAILED → RUNNING) → diff banner + reload |
| offline | cached snapshot + timestamp; all writes disabled |
| long-text/i18n | exception traces scroll in mono block; names ellipsize 2 lines + tooltip; ES-EC/EN |

### 1.6 Interactions + keyboard
Row click → drawer · `Enter` open · `Esc` close (`voyant:escape`, real `dashboard/src/lib/keyboard.ts`) · `?` help overlay · `⌘1…⌘5` global nav (real defaults) · `r` refresh · `c` cancel selected job (opens confirm) · arrows navigate rows · drawer tabs via `←/→`. Every write fires a toast receipt (`zIndex.toast`) naming the audit action.

### 1.7 Permission & tenant matrix
| Action | Tenant admin | Engineer | Auditor | Agent (API principal) |
|---|---|---|---|---|
| Read cluster/jobs | ✔ | ✔ | ✔ | ✔ (read tools) |
| Submit job | ✔ | ✔ | ✖ | approval-required |
| Cancel / savepoint | ✔ | ✔ | ✖ | approval-required (never auto) |
| Delete jar | ✔ + typed confirm | ✖ | ✖ | ✖ |

Tenant binding: `tenant_id` resolved per request; JWT↔`X-Tenant-ID` mismatch → 403 hard denial.

### 1.8 AGENT CONTRACT
- **Tools (verified names in `apps/mcp`):** `voyant.jobs.list`, `voyant.jobs.cancel`, `voyant.status` (job status by id), `voyant.tables.list`. Discovery is permission-filtered (`GET /v1/mcp-gateway/tools/list`); unpermitted tools are **not rendered**.
- **Approval-required:** job submit, cancel, savepoint, jar delete → Approvals Inbox (`09 §3`).
- **Forbidden:** agent approving its own destructive request; fabricating job status the API did not return; muting failure exceptions.

### 1.9 API bindings (verified live — `/v1` prefix)
`GET /streaming/cluster/overview|config|taskmanagers|health` · `GET /streaming/jobs`, `GET /streaming/jobs/{job_id}`, `GET /streaming/jobs/{job_id}/checkpoints|metrics|vertices|exceptions` · `POST /streaming/jobs/{job_id}/cancel|savepoint` · `POST /streaming/jobs/submit` · `GET /streaming/jars`, `DELETE /streaming/jars/{jar_id}`. Realtime job updates ride the live `WS /ws/jobs` channel (`apps/core/routing.py`). `spec-only`: none on this screen.

### 1.10 Palantir traceability — `VOY-DESIGN-08 §3` (Streaming + Pipeline Builder rows)
Parity: job details (checkpoints, Flink graph) ✔ live (vertices/checkpoints/metrics/exceptions); Deploy → Build details (Gantt progress) → our drawer metrics `spec-only`; streaming settings (compute profiles, max job duration, delivery semantics) → config panel (live read) + editor `spec-only`; usage/archive cost visibility `spec-only`. *Differ:* agents operate the job surface under approval gates (Palantir streaming is human-ops-first), and every action emits a receipt.

### 1.11 Flows — `VOY-DESIGN-10 J5` + Mermaid
```mermaid
flowchart LR
  A[Job FAILED ▲] --> B[Drawer - exceptions + checkpoints]
  B --> C{Agent proposes restart/cancel}
  C -->|human approves| D[POST /streaming/jobs/id/cancel or savepoint]
  D --> E[/audit receipt + WS /ws/jobs update]
  C -->|rejected| F[Proposal stays in record]
```

### 1.12 Accessibility (WCAG 2.2 AA)
Status never color-only: `● running / ▲ failed / ◌ pending / ○ stopped` glyphs + text over `success/danger/warning/info` tokens; tables `role="table"` + caption; drawer `aria-modal` + focus restore; exception mono blocks keyboard-scrollable; contrast ≥4.5:1 on `text-primary/text-secondary`.

### 1.13 Telemetry + acceptance criteria
Telemetry: `stream_cluster_health`, `stream_jobs_by_status{status}`, `stream_job_action{action,outcome}`, `stream_drawer_open`, p95 jobs-table latency.
- **AC-10-001** Jobs table renders exactly the `/streaming/jobs` payload; statuses are server values, never inferred.
- **AC-10-002** Cluster unreachable → degraded banner + disabled writes within one request; no optimistic rows.
- **AC-10-003** Every submit/cancel/savepoint produces a matching `/admin/audit` entry; the toast cites the audit action.
- **AC-10-004** Agent-originated destructive actions require approval; the affordance shows `◔ pending` until resolved.

## 2. VOY-UIUX-F-10-02 — Streams, Consumers & Lag + Kafka mTLS posture

**Status:** `spec-only` (topics/consumer-lag surface). No Kafka admin (topic/consumer-group/lag) API is verified — none exists in `apps/`. Live anchors: Flink jobs/checkpoints (F-10-01) prove stream compute health; `POST /streaming/aggregation/windowed` and `POST /streaming/cdc/process` are the live windowed-CDC compute paths; `POST /sensors/ingest/webhook` is the live telemetry ingest path.
**Kafka mTLS posture card (live, shown on this screen):** transport is fail-closed (`apps/core/lib/transport.py::kafka_security_config` raises on missing certs; `PLAINTEXT` is an explicit opt-out only). `infra/standalone/docker-compose.storage.yml` runs **all listeners SSL** (CONTROLLER/INTERNAL/EXTERNAL, advertised `localhost:45092`). **Known divergence:** `infra/standalone/k8s/voyant-core.yaml` maps `EXTERNAL:PLAINTEXT` — a hardening gap tracked here, not a design default.
**Compliance:** ISO/IEC/IEEE 29148:2018 · ISO 9241-11 · ISO 9241-210 · ISO/IEC 25010:2023 · WCAG 2.2 AA

### 2.1 Purpose + user stories
1. Operator: see every topic/stream with its consumers and lag, worst-first.
2. Data engineer: find the consumer group that fell behind and trace it to a job (F-10-01).
3. Security admin: verify the mTLS posture per listener (EXTERNAL = SSL, certs present) at a glance.
4. Agent: report lag anomalies with citations; never delete a topic itself.
5. Auditor: prove cross-border/data-in-motion posture for the residency review (F-09-04).

### 2.2 Annotated mock — canvas: streams + lag
```
┌────────────────────────────────────────────────────────────────────┐
│ A Shell nav   Streams ▸ topics     [Filter][mTLS posture][Refresh] │
│ ┌───────┐ ┌────────────────────────────────────┐ ┌──────────────┐ │
│ │nav …  │ │ B mTLS posture card:               │ │ C Agent rail │ │
│ │Stream.│ │  EXTERNAL SSL ● · INTERNAL SSL ●    │ │ "Consumer    │ │
│ │Alert. │ │  CONTROLLER SSL ●  cert expiry 214d │ │  grp-cdc-02  │ │
│ │Notif. │ │  k8s EXTERNAL:PLAINTEXT ▲ divergence │ │  lag crossed │ │
│ │       │ │ D topics/consumers table            │ │  10k — trace │ │
│ │       │ │  topic        consumers  lag   state │ │  to job-6?"  │ │
│ │       │ │  orders.raw   2          0     OK ●  │ │              │ │
│ │       │ │  cdc.changes  1          12.4k WARN ▲│ │ [Approve]    │ │
│ │       │ │ E detail: consumer offsets, lag     │ │              │ │
│ │       │ │   sparkline (viz.3), linked job ▸   │ │              │ │
│ └───────┘ └────────────────────────────────────┘ └──────────────┘ │
└────────────────────────────────────────────────────────────────────┘
```

### 2.3 Layout regions (→ tokens)
| Region | Content | Tokens |
|---|---|---|
| A Header + filter | topic search, state filter | `theme.light.surface-card`, `layout.command-palette-width` |
| B mTLS posture card | per-listener SSL state + expiry | `theme.light.info-bg`, `radius.md`, `viz` accents |
| D Streams table | topics, consumers, lag | `layout.table-row-height`, `typography.family.mono` |
| E Detail | offsets, lag sparkline, job link | `layout.detail-panel-width`, `viz.3` |
| C Agent rail | anomaly reports with citations | `shadow.glass` |

### 2.4 Buttons & controls + forms & fields
`Filter` (topic/state/lag threshold) · `mTLS posture` (opens the certificate panel — read-only; rotation is infra-level, `POST /sensors/{id}/rotate-token` is the only live rotate path) · `Refresh` · `Open linked job` (→ F-10-01) · `Export lag report` (`spec-only`). No destructive topic/consumer controls — none exist server-side.

### 2.5 State matrix
| State | Rendering |
|---|---|
| empty | "No topics observed yet" + explain that the topic/lag surface is `spec-only` pending a Kafka admin API |
| loading | skeleton rows |
| denied 401/403 | hard denial card with reason |
| degraded (Kafka unreachable) | banner "stream metadata unavailable — lag `unavailable`" with `◆ unknown`, never `0` (fail-closed honesty: unknown ≠ zero) — a behind consumer renders `rezago`, an unreachable lag feed renders `unavailable`, never a fabricated lag |
| partial-data | posture card OK but lag feed stale → `◔ partial` + per-source timestamp |
| pending-approval | none (read-only screen) |
| conflict | two lag snapshots at different as-of times → show both timestamps |
| offline | cached snapshot + "as of" timestamp |
| long-text/i18n | topic names mono truncate + tooltip; ES-EC/EN labels |

### 2.6 Interactions + keyboard
`/` focus filter · `Esc` close panel · `t` open mTLS posture · `j` jump to linked job · arrows traverse rows · `Enter` open detail. All lag numbers carry an as-of timestamp (never silently stale).

### 2.7 Permission & tenant matrix
| Action | Tenant admin | Engineer | Auditor | Agent |
|---|---|---|---|---|
| Read topics/lag | ✔ | ✔ | ✔ | ✔ (read tools) |
| View mTLS posture | ✔ | ✔ | ✔ | ✖ (infra detail) |
| Export lag report | ✔ | ✔ | ✔ | request |
| Delete topic/consumer | **no such API — forbidden by absence** | ✖ | ✖ | ✖ |

### 2.8 AGENT CONTRACT
Tools: `voyant.jobs.list` (correlate lag → job), `voyant.status`, `voyant.tables.list`. Approval-required: lag-report export. Forbidden: claiming lag values the API did not return; treating `unknown` as `0`; asserting the k8s listener is mTLS (divergence must be stated).

### 2.9 API bindings
Live anchors: `GET /streaming/cluster/{overview,config,health}` (broker/listener config echo) · `GET /streaming/jobs/{id}/checkpoints` (backpressure/latency proxies) · `POST /streaming/aggregation/windowed` · `POST /streaming/cdc/process` · `POST /sensors/ingest/webhook` + `GET /sensors/{external_id}/readings|readings/latest` · `WS /ws/jobs`. `spec-only (M3)`: topics list, consumer groups, lag metrics (needs a Kafka admin API — verified absent).

### 2.10 Palantir traceability — `VOY-DESIGN-08 §3` (Streaming row)
Parity: stream pipeline authoring (watermarks, windows/triggers, partition keys) → our windowed-CDC paths + config panel; monitoring (7 stream monitors w/ thresholds) → lag/state monitors `spec-only`; usage/archive cost visibility `spec-only`. *Differ:* the mTLS posture card is a first-class screen element (Palantir has no equivalent surface) because transport security is our fail-closed invariant.

### 2.11 Flows — `VOY-DESIGN-10 J5` + Mermaid
```mermaid
flowchart LR
  A[Lag spike ▲] --> B[Streams table worst-first]
  B --> C[Link to job / checkpoint F-10-01]
  C --> D[Alert rule fires F-10-03]
  D --> E[Notifications F-10-04 + receipt]
```

### 2.12 Accessibility
Lag states `OK ● / WARN ▲ / CRITICAL ■ / UNKNOWN ◆` glyph + text (never color alone); sparklines always paired with numeric text; posture card uses definition-list semantics; focus ring `border.width.focus-ring`.

### 2.13 Telemetry + AC
Telemetry: `stream_topics_observed`, `stream_consumer_lag{topic,group}`, `stream_lag_snapshot_age`, `kafka_listener_tls{listener}`.
- **AC-10-005** Lag renders only from an API response with an as-of timestamp, using the shared freshness-contract vocabulary `target lag` / `current lag` / `last refresh` (adoption; same vocabulary as `02`/`05`); a behind consumer renders `rezago`, an unreachable feed renders `unavailable` — `unknown` never renders as `0`.
- **AC-10-006** The mTLS card reports each listener exactly as configured; the k8s `EXTERNAL:PLAINTEXT` divergence is always visible, never hidden.
- **AC-10-007** No topic/consumer destructive control exists in the UI (none exists server-side).

## 3. VOY-UIUX-F-10-03 — Alert Rules

**Status:** live UI (`view-alerting.ts`: rules table + notifications table + create modal) bound to verified `/alerting/*` routes. Rule-type breadth (sensor/threshold/composite + `serving_sla_breach`, VOY-10-902) is `spec-only` extension over live `check-metric` + sensors readings.
**Compliance:** ISO/IEC/IEEE 29148:2018 · ISO 9241-11 · ISO 9241-210 · ISO/IEC 25010:2023 · WCAG 2.2 AA

### 3.1 Purpose + user stories
1. Operator: define a metric rule (threshold + severity + channels) and see it fire within one evaluate cycle.
2. Data owner: pause a noisy rule without deleting it, and audit who paused it.
3. Agent: propose a rule from an observed anomaly; a human approves activation.
4. Auditor: verify every fire/ack is receipted (J5).
5. New user: start from the empty state with a working example rule.

### 3.2 Annotated mock — canvas: rules
```
┌────────────────────────────────────────────────────────────────────┐
│ A Shell nav   Alerting ▸ rules          [+ New rule][Evaluate now]  │
│ ┌───────┐ ┌────────────────────────────────────┐ ┌──────────────┐ │
│ │nav …  │ │ B filters: severity[▾] status[▾]    │ │ C Agent rail │ │
│ │Stream.│ │ D rules table                        │ │ "sales_fact  │ │
│ │Alert. │ │  Name        Metric    Sev  Status   │ │  row count   │ │
│ │Notif. │ │  lag-cdc     lag       warn active ● │ │  dropped 40% │ │
│ │       │ │  rows-fact   row_count crit paused ◌ │ │  — propose   │ │
│ │       │ │  freshness   age_min   info active ● │ │  rule?"      │ │
│ │       │ │  legend: ●active ◌paused ○disabled   │ │              │ │
│ │       │ │ E drawer: condition, channels,        │ │ [Approve]    │ │
│ │       │ │   history, [Ack][Pause][Edit][Delete] │ │ [Edit ▾]     │ │
│ └───────┘ └────────────────────────────────────┘ └──────────────┘ │
└────────────────────────────────────────────────────────────────────┘
```

### 3.3 Layout regions (→ tokens)
| Region | Content | Tokens |
|---|---|---|
| A Header | evaluate-now, new-rule | `theme.light.surface-card`, `radius.md` |
| B Filters | severity/status segmented control | `theme.light.surface-input`, `motion.duration.fast` |
| D Rules table | sticky header, mono metrics | `layout.table-row-height`, `typography.family.mono` |
| E Rule drawer | condition, channels, history | `layout.detail-panel-width`, `shadow.lg` |
| C Agent rail | proposal flow + approval | `shadow.glass` |

### 3.4 Buttons & controls + forms & fields
`+ New rule` (name, metric, comparator ∈ {>,<,>=,<=,==,!=}, threshold, window, severity ∈ {info, warning, error, critical} (live `alerting_models.Severity`), status ∈ {active, paused, disabled}, channels JSON (email/webhook; UI offers log) → `POST /alerting/rules`) · `Evaluate now` (`POST /alerting/evaluate`) · `Check metric` (`POST /alerting/check-metric`) · per-row `Edit` (`PUT /alerting/rules/{id}`) · `Pause` · `Delete` (typed confirm `DELETE <rule_id>`) · channel test button (`spec-only`).

### 3.5 State matrix
| State | Rendering |
|---|---|
| empty | "No alert rules yet" + one-click example rule (lag/row-count) |
| loading | skeleton rows |
| denied 401/403 | hard denial card with reason |
| degraded (metric source down) | banner "metric source unavailable — rules show last-known state + `◔ stale`; **no rule is auto-silenced**" (fail-closed: stale ≠ green) |
| partial-data | rules loaded, evaluate endpoint failing → evaluate button disabled + note |
| pending-approval | agent-proposed rules carry `◔ pending` until approved |
| conflict | edit collision on `PUT` → diff + reload |
| offline | cached rules, writes disabled |
| long-text/i18n | rule names ellipsize 2 lines + tooltip; ES-EC/EN |

### 3.6 Interactions + keyboard
`n` new rule · `e` evaluate now · `Enter` open drawer · `Esc` close · `space` pause/resume selected · `⌘1…⌘5` global nav (real defaults) · `?` help · arrows navigate. Deletes require typed confirmation; every write toasts the audit action.

### 3.7 Permission & tenant matrix
| Action | Tenant admin | Engineer | Auditor | Agent |
|---|---|---|---|---|
| Read rules | ✔ | ✔ | ✔ | ✔ (read tools) |
| Create/edit/pause rule | ✔ | ✔ | ✖ | approval-required |
| Delete rule | ✔ + typed confirm | ✔ + typed confirm | ✖ | ✖ |
| Acknowledge notification | ✔ | ✔ | ✔ | ✔ (own notifications only) |

### 3.8 AGENT CONTRACT
Tools: `voyant.status`, `voyant.kpi` (metric probes). No MCP wrapper exists for sensors (REST-only) — agents must not imply one. Approval-required: rule create/edit/pause/delete proposals. Forbidden: activating its own proposed rule; auto-silencing rules during source outage; asserting a metric value the API did not return.

### 3.9 API bindings (verified live)
`POST|GET /alerting/rules` · `GET|PUT|DELETE /alerting/rules/{rule_id}` · `POST /alerting/evaluate` · `POST /alerting/check-metric` · supporting reads `GET /sensors`, `GET /sensors/{external_id}/readings|readings/latest` (metric sources), `GET /streaming/jobs/{id}/metrics` (stream metrics), `GET /admin/audit` (fire/pause history). Model truth: `Severity` info/warning/error/critical; `Status` active/paused/disabled (`alerting_models.py`).

### 3.10 Palantir traceability — `VOY-DESIGN-08 §3` (Data Health / Monitoring row)
Parity: 30+ checks (Status/Time/Size/Content/Schema) → our metric families `spec-only` breadth; severity + escalation + auto-issues + assignees → severity ✔ live, escalation/assignees `spec-only`; alerts (notifications/email/PagerDuty/Slack/REST) → channels JSON (email/webhook ✔ live); code-level expectations (WARN/FAIL) → comparator/severity ✔. *Differ:* rules can be **proposed by agents but never self-activated** (eval/approval gate), and rule state during outages is fail-closed (stale ≠ green). **O-25/O-27 detector role (single-owner):** the freshness **expectation/signal is owned by `22`** — a freshness rule here only **routes the breach** of that expectation (never a second freshness truth source), and this screen is a **detector**: when a rule fires warranting an incident, **`22` creates the incident** (from ANY detector — `10` rules · `02` drift · `05` failures) and this screen renders the notification **plus a deep link to the incident `22` creates**.

### 3.11 Flows — `VOY-DESIGN-10 J5` + Mermaid
```mermaid
sequenceDiagram
  participant M as metric source sensors+streaming
  participant E as POST /alerting/evaluate
  participant N as /alerting/notifications
  participant UI as Alert Rules
  M->>E: readings / job metrics
  E->>N: rule fired severity
  UI->>UI: row history + receipt J5 forensics
  UI->>E: POST /alerting/notifications/{id}/acknowledge
```

### 3.12 Accessibility (WCAG 2.2 AA)
Severity `info ○ / warning ▲ / error ■ / critical ■▲` glyph + text (never color alone); forms use real labels + `aria-describedby` errors; dialogs trap focus; status changes announced via `aria-live`; 200% zoom without loss.

### 3.13 Telemetry + AC
Telemetry: `alert_rules_total{status,severity}`, `alert_eval_latency`, `alert_fires{rule}`, `alert_ack_latency`, `alert_stale_source_banners`.
- **AC-10-008** Rule CRUD calls only the verified endpoints; severities/statuses are exactly the live model values.
- **AC-10-009** During a metric-source outage the UI shows stale markers and never greenwashes; no rule is auto-silenced.
- **AC-10-010** `Evaluate now` reflects the server's fire/no-fire decision; the UI never simulates a fire client-side.
- **AC-10-011** Agent rule proposals require human approval before `active`.

## 4. VOY-UIUX-F-10-04 — Notifications Center (+ webhooks)

**Status:** live UI routes `/admin/notifications` bound to verified `/alerting/notifications` + `/notifications` + `/webhooks` routes; preferences UI is live (`GET|PUT /notifications/preferences`).
**Compliance:** ISO/IEC/IEEE 29148:2018 · ISO 9241-11 · ISO 9241-210 · ISO/IEC 25010:2023 · WCAG 2.2 AA

### 4.1 Purpose + user stories
1. Operator: triage one inbox (alert firings + system notifications) with acknowledge/read semantics.
2. Engineer: follow a webhook delivery that failed (HMAC-signed, retry visible).
3. Agent: summarize unread notifications and draft responses; humans approve any external send.
4. Auditor: prove notification handling is receipted alongside the alert lifecycle (J5).
5. Any user: tune per-channel preferences without losing history.

### 4.2 Annotated mock — canvas: unified inbox
```
┌────────────────────────────────────────────────────────────────────┐
│ A Shell nav   Notifications   [Mark all read][Preferences][Webhooks]│
│ ┌───────┐ ┌────────────────────────────────────┐ ┌──────────────┐ │
│ │nav …  │ │ B tabs: (•)Alerts ( )System ( )Webhook│ C Agent rail │ │
│ │Stream.│ │  deliveries                            │ "Summarize  │ │
│ │Alert. │ │ D inbox                                │  3 unread"   │ │
│ │Notif. │ │  Sev  Title            Status  Time    │              │ │
│ │       │ │  ■▲   lag-cdc fired   firing  09:14   │ [Approve]    │ │
│ │       │ │  ○    quota tier set   ack     08:52   │ [Mark read]  │ │
│ │       │ │  ▲    webhook 500      resolved 07:30  │              │ │
│ │       │ │ E detail: payload (mono), ack button,  │              │ │
│ │       │ │   delivery attempts + HMAC status      │              │ │
│ └───────┘ └────────────────────────────────────┘ └──────────────┘ │
└────────────────────────────────────────────────────────────────────┘
```

### 4.3 Layout regions (→ tokens)
| Region | Content | Tokens |
|---|---|---|
| A Header | mark-all-read, preferences | `theme.light.surface-card`, `radius.md` |
| B Tabs | Alerts · System · Webhook deliveries | `motion.easing.standard`, `theme.light.border` |
| D Inbox | severity glyph + title + status | `layout.table-row-height`, `viz` accents |
| E Detail | payload, attempts, HMAC status | `typography.family.mono`, `layout.detail-panel-width` |
| C Agent rail | summaries + drafts | `shadow.glass` |

### 4.4 Buttons & controls + forms & fields
`Acknowledge` (`POST /alerting/notifications/{id}/acknowledge`) · `Mark read` (`PUT /notifications/{id}/read`) · `Mark all read` (`PUT /notifications/read-all`) · `Delete` (`DELETE /notifications/{id}`) · `Preferences` (`GET|PUT /notifications/preferences`: per-channel toggles) · Webhooks tab: `Create/Edit webhook` (URL, event_type, HMAC secret write-only) · `View deliveries` (`GET /webhooks/{webhook_id}/deliveries`).

**O-26 single-owner + G-13 (notification-ack vs incident-ack — both names spec'd in both files):** this screen owns **notification-ack** (`Acknowledge` above) and an **agent may ack its OWN notifications** (and only those); **incident** ack/close/sign is owned by `22` and is **human-only** — never conflated, never a shared state machine.

### 4.5 State matrix
| State | Rendering |
|---|---|
| empty | "All clear — no notifications" + freshness note (empty ≠ no activity) |
| loading | skeleton rows |
| denied 401/403 | hard denial card with reason |
| degraded | delivery backend failing → `◆ delivery status unknown` chips (never "sent") |
| partial-data | alerts loaded, webhook tab failing → per-tab `◔ partial` + retry |
| pending-approval | agent-drafted external sends wait with `◔ pending` |
| conflict | preference update collision → last-write diff dialog |
| offline | cached inbox + timestamp; ack/read queued → disabled (no silent queue) |
| long-text/i18n | titles ellipsize 2 lines + tooltip; ES-EC/EN |

### 4.6 Interactions + keyboard
`a` acknowledge selected · `r` mark read · `R` mark all read · `p` preferences · `Esc` close drawer · `?` help · arrows traverse rows. Ack state changes are optimistic **only** on 2xx; failures restore prior state.

### 4.7 Permission & tenant matrix
| Action | Tenant admin | Engineer | Auditor | Agent |
|---|---|---|---|---|
| Read inbox | ✔ | ✔ | ✔ | ✔ (own scope) |
| Acknowledge | ✔ | ✔ | ✔ | ✔ (own notifications) |
| Delete notification | ✔ | ✔ | ✖ | ✖ |
| Edit preferences | ✔ | ✔ (own) | ✔ (own) | ✖ |
| Manage webhooks (incl. HMAC secret) | ✔ | ✔ | ✖ | ✖ (never — secret material) |

### 4.8 AGENT CONTRACT
Tools: `voyant.status`, `voyant.jobs.list`. Approval-required: external sends (email/webhook content), webhook management. Forbidden: reading/exposing HMAC secrets; acknowledging on behalf of humans without instruction; deleting notifications; claiming a delivery succeeded without the delivery record.

### 4.9 API bindings (verified live)
`GET /alerting/notifications` · `POST /alerting/notifications/{id}/acknowledge` · `GET|POST /notifications` · `PUT /notifications/{id}/read` · `PUT /notifications/read-all` · `DELETE /notifications/{id}` · `GET|PUT /notifications/preferences` · `POST|GET /webhooks`, `GET|PUT|DELETE /webhooks/{webhook_id}`, `GET /webhooks/{webhook_id}/deliveries` (model: HMAC secret + event_type deliveries).

### 4.10 Palantir traceability — `VOY-DESIGN-08 §3` (alerts row) + §7
Parity: alerts (notifications/email/PagerDuty/Slack/REST) → channels email/webhook + delivery receipts ✔ (PagerDuty/Slack `spec-only` channel types); severity + escalation ✔/spec; audit trail of handling ✔ (`/admin/audit`). *Differ:* the inbox merges alert + system + delivery events in one receipted surface, and agents may summarize/draft but never send or delete.

### 4.11 Flows — `VOY-DESIGN-10 J5` + Mermaid
```mermaid
flowchart LR
  A[Rule fires] --> B[/alerting/notifications]
  B --> C[Inbox - firing ●]
  C --> D[Acknowledge → acknowledged]
  D --> E[/audit receipt + webhook delivery record]
  E --> F[Forensics - lineage + impact F-09-03]
```

### 4.12 Accessibility
Severity glyphs `○ ▲ ■ ■▲` + text (never color alone); unread state uses weight + glyph, not color; delivery status `● sent / ◆ unknown / ▲ failed` text-labeled; live region announces new notifications politely (not assertively).

### 4.13 Telemetry + AC
Telemetry: `notif_unread_total`, `notif_ack_latency`, `notif_delivery_failures{channel}`, `webhook_delivery_attempts{event_type}`, `notif_pref_changes`.
- **AC-10-012** Every row binds to a real `/alerting/notifications` or `/notifications` record; delivery status never renders without a delivery record.
- **AC-10-013** Acknowledge/read/delete call only the verified endpoints; optimistic updates roll back on non-2xx.
- **AC-10-014** HMAC secrets are never rendered, echoed, or exportable in any state (incl. denied/degraded).
- **AC-10-015** Empty inbox always shows the freshness note ("empty ≠ no activity").

## 5. Cross-screen register — verified vs spec-only (this file)

| Capability | Binding | Status |
|---|---|---|
| Cluster + jobs + submit/cancel/savepoint + jars | `/v1/streaming/*` (verified) | live UI |
| Job detail: vertices/checkpoints/metrics/exceptions | `/v1/streaming/jobs/{id}/*` | live API + UI drawer |
| Windowed aggregation + CDC compute | `POST /streaming/aggregation/windowed`, `POST /streaming/cdc/process` | live API |
| Topics / consumer groups / lag | none (verified absent) | spec-only (M3) |
| Kafka mTLS posture (all listeners SSL) | `apps/core/lib/transport.py`, `docker-compose.storage.yml` | live code |
| k8s `EXTERNAL:PLAINTEXT` divergence | `infra/standalone/k8s/voyant-core.yaml` | tracked hardening gap |
| Alert rules CRUD + evaluate + check-metric | `/v1/alerting/*` (verified) | live UI |
| Notifications + ack + preferences | `/v1/alerting/notifications`, `/v1/notifications/*` | live UI |
| Webhooks + HMAC + deliveries | `/v1/webhooks/*` | live API |
| Sensors readings (metric sources) | `/v1/sensors/*` (verified) | live API |
| PagerDuty/Slack channels, escalation/assignees, 30+ check families | none | spec-only |
| Serving feed telemetry (p99 · freshness · consumers) + `serving_sla_breach` rule type | none (verified absent) | spec-only · gap (§5.3) |

### 5.1 Benchmark citations (module)

- **(a) `08-PALANTIR-BENCHMARK.md` §8 must-clone features implemented here:** **#8** health checks w/ severity escalation, auto-issues, dynamic-scope monitoring → F-10-03 (severity ✔ live per `alerting_models.Severity` — info/warning/error/critical; escalation, auto-issues and assignees `spec-only · gap`) + F-10-04 delivery failures as first-class rows.
- **(b) `research/leading-systems-benchmark.md` register:** §2.2 "Alert rules, severity, ack — Monte Carlo-class · Grafana — 10 streaming-alerting — `partial` — stale ≠ green (AC-10-009)"; §2.1 "Lakehouse Monitoring (data quality/health) — `partial` — freshness indicators + 05 checks; no drift monitors → Quality monitors → 05/10" and "Dashboards: comments, alerts, schedules — widget alerts MISSING → Widget-level alerting → 10 topics". **Where we exceed:** dual-drive alerting — agents propose rules and job actions, humans activate/approve (exceed-matrix "Agent drafts → human approves") with REJECT-SELF visible as a policy verdict; fail-closed staleness (stale ≠ green, no rule auto-silenced during outage); the Kafka mTLS posture card is a first-class surface no peer ships. **Honesty:** topics/consumer-lag is `spec-only · gap` (no Kafka admin API — verified absent); PagerDuty/Slack channel types and escalation/assignees `spec-only`; the k8s `EXTERNAL:PLAINTEXT` divergence is a tracked hardening gap, always visible.
- **(c) `research/leading-systems-benchmark.md` §2.1a (additive 2026-12-16):** "Lakehouse//RT" — "millisecond performance at massive scale… operational analytics and BI serving" — `partial` (10 streaming; no serving layer) → the **Serving feed** panel + `serving_sla_breach` rule type (§5.3) close the serving-telemetry gap. **Honesty:** no serving-metrics backend is verified — the whole feed is `spec-only · gap`, mockup figures `[unverified]`.

### 5.2 Flows — complete module action map (dual-drive) + dual-lane sequences

Complete action flowchart — tool-sheet buttons of all four sub-screens, decision points, human-only
gates, fail-closed branches, receipt writes:

```mermaid
flowchart TD
  J1[Submit job] --> SUB[POST /streaming/jobs/submit]
  J2[Cancel / Savepoint + cancel] --> CAN[POST /streaming/jobs/id/cancel or savepoint]
  J3[Delete jar] --> DEL[Typed confirm - human-only]
  R1[+ New rule] --> NEW[POST /alerting/rules]
  R2[Evaluate now] --> EV[POST /alerting/evaluate]
  R3[Edit / Pause rule] --> ED[PUT /alerting/rules/id]
  R4[Delete rule] --> DR[Typed confirm - human-only]
  R5[Check metric] --> CM[POST /alerting/check-metric]
  N1[Acknowledge / Mark read] --> ACK[Ack state - rolls back on non-2xx]
  N2[Create / Edit webhook] --> WH[Webhook + HMAC secret - human-only]
  N3[View deliveries] --> DL[GET /webhooks/id/deliveries]
  SUB --> AP{Human approval for agent requests - human-only}
  CAN --> AP
  NEW --> AP
  ED --> AP
  AP -->|reject| RJ[Refused - proposal kept in record]
  AP -->|approve - never the requester| EX[Action executes]
  EV --> FR{Rule fires?}
  FR -->|yes| NOT[Firing notification + severity]
  FR -->|no| HST[History only - receipt]
  CL{Cluster or metric source reachable?} -.->|no - fail-closed| ST[Stale markers - writes disabled - unknown never zero]
  EX --> LED[Receipts ledger - audit action + before/after]
  NOT --> LED
  ACK --> LED
  DL --> LED
  RJ --> LED
  ST --> LED
  SF[Serving feed - p99 freshness consumers] --> SFB{Serving SLA breach}
  SFB -->|yes| SFP[Serving SLA rule proposed by agent - pending]
  SFP --> AP
  SFB -->|no| HST
```

Dual-lane sequences — agent lane (flagship rule proposal) then human lane at parity (same rule
artifact + receipt shape):

```mermaid
sequenceDiagram
  actor HU as Human - operator
  actor AG as Agent - API principal
  participant GW as MCP gateway
  participant UI as Screen 10
  participant LED as Receipts ledger 15
  HU->>AG: task - watch the CDC lag and propose guardrails
  AG->>GW: GET /v1/mcp-gateway/tools/list - discovery
  GW-->>AG: permitted tools - voyant.status + voyant.kpi visible
  AG->>GW: POST /mcp-gateway/tools/call - voyant.kpi probe
  GW-->>AG: metric evidence - API-returned values only
  AG->>UI: rule proposal from observed anomaly - pending-approval
  Note over AG,HU: REJECT-SELF — the agent never activates its own proposed rule
  HU->>UI: Approve in Approvals Inbox - human, not the requester
  UI->>LED: approval.decided + alert rule activated - audit entry
```

```mermaid
sequenceDiagram
  actor HU as Human - operator
  participant UI as Screen 10
  participant API as alerting + streaming API
  participant LED as Receipts ledger 15
  HU->>UI: + New rule - same artifact schema as the agent proposal
  UI->>API: POST /alerting/rules
  HU->>UI: Evaluate now
  UI->>API: POST /alerting/evaluate
  API-->>UI: fire or no-fire verdict - server-side only
  HU->>UI: Acknowledge the firing
  UI->>API: POST /alerting/notifications/id/acknowledge
  UI->>LED: rule + fire + ack receipts - parity with the agent lane
```

### 5.3 Serving feed — real-time serving telemetry (additive 2026-12-16 · `spec-only · gap`)

Panel in `10-streaming-alerting.html` (canvas, after Notifications). Real-time serving metrics —
p99 latency, freshness, consumer list (serving endpoints of screen 26 + Profile API of screen 30) —
feeding a `serving_sla_breach` alert rule type routed through the live alerting pipeline (topic →
notification, F-10-03/04). DUAL-DRIVE: the agent proposes the SLA rule from observed metrics and
both lanes read the same feed; **enabling the rule is human-only** — REJECT-SELF: never its own
proposed rule (parity AC-10-011), and every rule create/enable writes a receipt (undo = new inverse
receipt).

- **VOY-10-901** The Serving feed panel shall render p99 latency, feed freshness and the consumer list with an as-of timestamp; missing metrics render `unknown` — never `0` (fail-closed honesty, parity AC-10-005).
- **VOY-10-902** A `serving_sla_breach` alert rule type shall route serving-SLA breaches through the live alerting pipeline to notifications; agent-proposed rules stay `◔ pending` until a human enables them (human-only).
- **VOY-10-903** Every serving rule create/enable shall write a receipt (undo = new inverse receipt); all serving-feed bindings shall render `spec-only · gap` and mockup figures `[unverified]`.
- **AC-10-901** Serving metrics render only from an API response with an as-of timestamp; `unknown` never renders as `0`; consumer names come from the response, never invented.
- **AC-10-902** A serving SLA breach fires only on the server's evaluate decision — the UI never simulates a breach client-side (parity AC-10-010).
- **AC-10-903** The proposing agent cannot enable its own SLA rule: affordance hidden + service DENY + denial receipt (REJECT-SELF); a denial never auto-silences other rules.

**Adoption requirements (match rows — `research/2026-12-16-exceeds-register.md` §4.1/§4.2):**

- **VOY-10-904** Widget-level alerts (benchmark "widget alerts" match row): a dashboard widget (screen 11) may carry an alert rule routed through the live alerting pipeline to notifications; agent-proposed widget rules stay `◔ pending` until a human enables them (human-only, REJECT-SELF parity AC-10-011), every create/enable receipted.
- **VOY-10-905** Kestra/Kafka SLA events → dual-drive inbox (Kestra adoption): SLA events from the adopted Kestra execution plane and Kafka stream SLA breaches shall land in the dual-drive inbox (F-10-04) at parity — both lanes see the same event + delivery record; ack semantics follow O-26/G-13 (agent may ack its OWN notifications only; incident ack/close/sign stays human-only in `22`).
- **AC-10-904** A widget alert rule renders on its widget with severity + channel and fires only on the server's evaluate decision; enabling is human-only and receipted (undo = new inverse receipt).
- **AC-10-905** Every SLA event (Kestra or Kafka) renders in the inbox bound to a real notification + delivery record, with the `spec-only · gap` honesty label wherever no SLA-event backend is verified.

**Gaps found while verifying:** (1) `infra/standalone/k8s/voyant-core.yaml` maps `EXTERNAL:PLAINTEXT` while `docker-compose.storage.yml` uses `EXTERNAL:SSL` (mTLS) — fix before any k8s GA; (2) no Kafka admin API → topics/consumer-lag stay `spec-only`; (3) `view-alerting.ts` channel list includes `log` while the model stores channels as free JSON — schema validation `spec-only`; (4) sensors have no MCP tool wrapper (REST-only), so agents read metrics through `voyant.status`/`voyant.kpi`; (5) serving-feed metrics and the `serving_sla_breach` rule type have no verified backend — `spec-only · gap` (§5.3), figures `[unverified]`.
