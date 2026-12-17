# VOY-19 — Workflows & Scheduler · orchestration (DAG · retries · SLA · triggers · runs)

**Compliance:** ISO/IEC/IEEE 29148:2018 · ISO 9241-11 · ISO 9241-210 · ISO/IEC 25010:2023 · WCAG 2.2 AA · EN 301 549
**Status:** Screen specification of record (forward screen — UI `spec-only`). Honesty markers used
throughout: `live` / `partial` / `spec-only · gap` / `[inferred]` / `[unverified]`, bound to the code
inventory of 2026-12-15. No claim in this file exceeds what the mounted routers and registered MCP
tools can prove. **CRITICAL HONESTY:** the verified product's scheduler is **storage-only** (see
§10 gap register, parity `screens/06e`): schedules can be registered but real firing happens via
API/CI today. Every firing affordance on this screen is designed forward and labeled
`spec-only · gap` — this is an RFP target contract, not a shipped behavior.
**ID scheme:** requirements `VOY-19-<nnn>`; acceptance `AC-19-<nnn>` (bound in `06-TRACEABILITY.md`
Appendix B).
**Visual contract:** `docs/design/mockups/19-workflows-scheduler.html` (token-locked mockup presented
for approval before build).
**Parent docs:** `screens/06-scraper.md` (Runs/Schedules tabs, ex-06e — §10 gap register; scheduler
was storage-only, runs bookkeeping-only) · `screens/06b-scraper-templates.md` (06B validation gate) ·
`research/leading-systems-benchmark.md` (§0 dual-drive law, §2 Databricks, §2.1 missing-features
register) · `research/dashboard-ux-best-practices.md` (§4 shell, §5 inbox discipline) ·
`09-AGENTIC-ADMIN.md` (§8 states, AC-AG-003 REJECT-SELF) · `10-FLOWS.md` (J4) ·
`screens/17-users-roles.md` (REJECT-SELF double enforcement facts).
**Tokens:** named only — `brand-500` · `surface` · `border` · `tint` · `ok` · `warn` · `danger` ·
`info` · `mono` · `display` · `body`. Raw hex is a gate violation.

---

## 1. Purpose + user stories

Workflows & Scheduler is the **orchestration control room**: one place to author a workflow DAG
(steps: extract via 06E → validate via the 06B gate → materialize a dataset → notify the shared
inbox), govern its retries (`attempt x/2`, backoff), attach SLA policies (default 90 min with a
breach alert), declare triggers (cron / API / manual), inspect runs (timeline, compute, cost,
receipt, undo = re-materialize previous snapshot), and read the run history honestly. The screen
never implies a cron fires: the verified product stores schedules only (`spec-only · gap`), so real
firing today is API/CI and the target firing engine is specified here as RFP behavior.

- **US-19-A** *Operator:* "As an operator, I read the DAG card of `daily-prices`, see step 3 in
  `RETRY 1/2` with its backoff, and open the run inspector to find which step, which compute and
  which receipt explains the delay."
- **US-19-B** *Data engineer:* "As an engineer, I build a 4-step workflow, press `Validate DAG`, and
  get fail-closed structural errors before anything runs — then publish (human-only) and trigger a
  manual run."
- **US-19-C** *Agent (operator role):* "As an agent with granted tools, I draft the DAG and the
  schedule config (cron, retry, SLA), I validate them, and I post them to the shared inbox for a
  human to publish — I never fire my own unattended schedule."
- **US-19-D** *Tenant admin:* "As an admin, I define SLA policies (90 min), see the `SLA breach`
  KPI, and pause or kill a run; every decision writes a receipt I can undo by a new receipt."
- **US-19-E** *Auditor:* "As an auditor, I see per run which lane drove it (agent-drafted vs
  human-authored), the full per-step timeline, the cost and the receipt chain — and I can verify the
  scheduler gap label was shown when it mattered."

### 1.1 DUAL-DRIVE (VOY-UIUX-D-01) — agent lane / human lane / meeting points

| Lane | Surface on this screen | Powers | Limits |
|---|---|---|---|
| Agent-driven | Agent chat overlay + INBOX needs-you items (schedule drafts, workflow drafts, SLA suggestions), via granted tools (`voyant.workflow.draft`, `voyant.workflow.validate`, `voyant.workflow.schedule.draft` — all `[unverified] · pinned at implementation`, §9) | drafts DAGs, schedule configs (cron/tz/retry/backoff), SLA proposals; runs validation; requests manual runs within grants | **never schedules its own unattended firing** without human approval; never publishes/pauses/kills; never approves its own request (REJECT-SELF, AC-AG-003); unpermitted tools invisible (fail-closed) |
| Human-driven | Tool-sheet, DAG card, runs table, run inspector, schedule/SLA forms, INBOX decisions | creates/edits workflows, validates, **publishes** (merge solo humano), pauses, kills runs, applies SLA policies, re-runs, undoes | unattended agent drafts still pass the approval gate (J4); every decision is receipted |

**Where the lanes meet:** (1) **approval gate** — every agent-drafted workflow version or schedule
renders `pending-approval` in the INBOX needs-you group and `/approvals` (screen 14); the `Approve`
affordance is hidden for the requesting principal (REJECT-SELF enforced twice: affordance hidden +
service refuses fail-closed — `17` AC-17-003, `09` AC-AG-003). (2) **shared receipts** — both lanes
write the same receipts (`audit_id`, per-step events, before/after, undo handle) into the one
ledger (screen 15). VOY-UIUX-D-02 (LLM-agnostic law) applies: the agent's plan provenance is labeled
(`agent-drafted` vs `human-authored`), never a model name; any LLM-dependent step label reads
"LLM (configurable, System Settings)" (`18`). Schedule-related surfaces are additionally labeled
`implemented · in-repo runner (SchedulerRunner.tick · exactly-once via ScheduleFiring unique slot)`
(FLIP 2026-12-17, PKG-W1; pre-fix record (kept): `spec-only · gap: scheduler not implemented
(storage-only)` — pre-W1 law, superseded) — see §10; **no affordance anywhere may claim a firing
without a human enable decision** (T-03 · AC-19-015). **O-23 — this screen is the sole scheduler
authority of record:** 02/06e render ScrapeSchedule summaries only and quote the same canonical
scheduler label; 05/27 schedule rows carry the pipeline gap (`PIPELINE_SCHEDULER_GAP` — not wired to
the runner); the firing target is Kestra-backed (adoption decision, §10), with trigger-enable a
human approval item and flows created `disabled: true`.

### 1.2 Requirement register (shall)

| ID | Requirement (shall) | AC |
|---|---|---|
| VOY-19-001 | The screen shall render the selected workflow as a DAG card with ordered steps extract (06E) → validate (06B gate) → materialize dataset → notify inbox, each step carrying status, duration and per-step detail | AC-19-001 |
| VOY-19-002 | Retry state shall render as `attempt x/2` with backoff (e.g. `backoff 60s`) per step, and terminal failure after the final attempt with the failure reason | AC-19-002 |
| VOY-19-003 | SLA policies shall render threshold (e.g. 90 min), breach state and the breach alert routed to the shared inbox | AC-19-003 |
| VOY-19-004 | Triggers shall be typed `cron` / `API` / `manual` and sourced only from verified run records (verified runs fire via API/CI today — never via cron); **no affordance anywhere may imply a cron fires** (T-03): while the scheduler gap is open, next-fire renders `—` and every firing affordance is labeled `spec-only · gap` | AC-19-004 |
| VOY-19-005 | The runs history table shall render run id, workflow, trigger, status (`SUCCESS` / `RETRY` / `FAILED`), duration, a Receipt action and a Re-run action, computed only from verified feeds | AC-19-005 |
| VOY-19-006 | The run inspector shall render a per-step timeline with timestamps, compute reference, cost attribution and receipt link | AC-19-006 |
| VOY-19-007 | Undo of a materialize step shall be **re-materialize previous snapshot**, executed as a new receipt — never a silent revert | AC-19-007 |
| VOY-19-008 | Both lanes shall produce the identical workflow/schedule artifact schema and receipt shape (VOY-UIUX-D-01 parity) | AC-19-008 |
| VOY-19-009 | REJECT-SELF shall be enforced twice on every draft decision, and an agent shall never cause unattended firing without a human approval that it cannot itself give | AC-19-009 |
| VOY-19-010 | The screen shall enforce tenant binding (`X-Tenant-ID` ↔ JWT) and fail-closed states per §6 with no optimistic rows | AC-19-010 |
| VOY-19-011 | KPI tiles (workflows · running now · SLA breach · success 30d) shall be computed only from verified feeds; failed feeds render `unavailable`, never fabricated numbers | AC-19-011 |
| VOY-19-012 | No surface shall carry a model-branding string; LLM-dependent labels shall read "LLM (configurable, System Settings)" (VOY-UIUX-D-02) | AC-19-012 |
| VOY-19-013 | Trigger-enable shall be a human approval item: flows are created `disabled: true` and enabling is `human-only` (REJECT-SELF ×2, `/approvals` + inbox); agents hold no scheduler credentials; the PKG-W1 Kestra adapter that realizes firing is `spec-only · gap` until shipped | AC-19-015 |

## 2. High-fidelity annotated mock (shell nav + canvas + inspector + overlays)

```
┌────────────────────────────────────────────────────────────────────────────────────────────────┐
│ A SHELL TOP BAR · Workflows & Scheduler · orquestación · DAG · reintentos · SLA · cron · dual   │
│   [Menú] [Inspector] [YACHAQ.AI] (Inbox 🔔) (MR · Admin · acme-prod ▾)                         │
├───────────────┬──────────────────────────────────────────────────────────────┬─────────────────┤
│ B  SHELL NAV  │ C  KPI STRIP                                                 │ D  INSPECTOR ·  │
│  Operations   │  12 workflows (9 activos · 3 pausados) · 3 running now       │  run            │
│  Mission Ctrl │  (trigger: API · manual) · 1 SLA breach                     │                 │
│  Sources/Jobs │  (daily-prices · +22 min tarde) · 98.4% success 30d          │ Run · run-8f21  │
│  SQL & Search │  [feed-unavailable tiles say so — never fake numbers]        │  workflow    daily-prices v3
│  Ontology     │──────────────────────────────────────────────────────────────│  trigger     api · schedule 0 6 * * * (almacenado · no dispara)
│  Pipelines ◄  │ E  WORKFLOW · daily-prices · DAG                             │  attempt     2 / 2 · step 3
│  Scraper      │  4 steps · retry ×2 · SLA 90 min · publicado v3 ·             │  compute     pool jobs-s · ver 20
│  Streaming    │  merge solo humano              [▶ Run now]                  │  cost        0.38 USD · budget acme-prod
│  Build        │  1 · extract (web data 06E) ·················· OK · 6m        │─────────────────│
│  Agents & MCP │     3 sitios · proxy pool · timeout 15 min                   │ Timeline        │
│  Approvals(3) │  2 · validate (06B gate) ··················· OK · 40s         │ 06:00:04 s1 done│
│  Receipts     │     schema + dedupe SKU · fail-closed                        │  312 pág ·18.6MB│
│  Evals        │  3 · materialize prices_ec ················· RETRY 1/2       │ 06:06:51 s2 done│
│  Governance   │     append · receipt por lote · undo handle v1               │  schemaOK·dedup14
│  Admin        │  4 · notify inbox ···························· WAIT           │ 06:22:10 s3 retry│
│  (status OK)  │     roles: Operator · mismo inbox dual-drive                 │  timeout escr · │
│               │  DUAL-DRIVE · el agente redacta y valida el DAG · publicar,  │  backoff 60s    │
│               │  reintentar a mano y pausar son humanos                      │ RECEIPT run-8f21│
│               │──────────────────────────────────────────────────────────────│ · cada step evento│
│               │ F  RUNS · últimas 24 h                                       │ · undo = re-    │
│               │  Run      Workflow      Trigger  Status  Duration  (actions)│  materializar   │
│               │  run-8f21 daily-prices   api      RETRY   22m  [Receipt]     │  snapshot previo│
│               │  run-8f20 orders-mart    API      SUCCESS  4m  [Receipt]     │                 │
│               │  run-8f19 churn-features manual   FAILED   1m  [Re-run]      │                 │
│               │──────────────────────────────────────────────────────────────│                 │
│               │ G gap declarado · el scheduler es storage-only en el producto │                 │
│               │   verificado · SLO de disparo queda spec-only hasta implementar                 │
├───────────────┴─┴──────────────────────────────────────────────────────────────┴─────────────────┤
│ H INBOX overlay · needs-you (Grant request REJECT-SELF · Invitation · Mention) ·                  │
│   updates & receipts (Receipt r-8847 · Receipt r-8842 · Policy stop) · [Approve] [Reject] [Open]   │
│ I TOOL-SHEET · [New workflow] [Validate DAG] [Run now] [Schedules] [SLA policies]                  │
│ J AGENT CHAT overlay · "Agenda el workflow…" · tool voyant.workflow.schedule.draft ·               │
│   receipt: schedule borrador · aprobación humana pendiente · gap declarado · undo = delete schedule│
└────────────────────────────────────────────────────────────────────────────────────────────────────┘
```

## 3. Layout regions (→ tokens)

| Region | Purpose | Geometry / tokens |
|---|---|---|
| A Shell top bar | Screen title (`display`), orchestration subtitle (`mono`), pane toggles, Inbox bell, userchip | `surface`, `border`, `zIndex` sticky equivalent; title `display` |
| B Shell nav | Global navigation (shipped sidebar), `Pipelines` active for this screen | `surface`, `border`, active item `brand-500` + `tint` |
| C KPI strip | 4 stat tiles: workflows (activos/pausados), running now (+ trigger mix), SLA breach, success 30d | `surface` tiles, values `display`, detail `body`/`mono`; `warn`/`danger` badge on breach tile |
| E DAG card | Workflow header (steps count, retry ×2, SLA 90 min, version, `merge solo humano`) + ordered step rows | `surface`, `border`; step rows `border` dividers; status = icon + label + text (`ok`/`warn`/`info`) |
| F Runs table | 24 h run history: run id (`mono`), workflow, trigger (`mono`), status pill, duration (`mono`), row actions | `surface`, row height 40px equivalent; status pills `ok`/`warn`/`danger` with text labels `SUCCESS`/`RETRY`/`FAILED` |
| G Gap note | Standing honesty line: scheduler storage-only; firing SLO `spec-only` until implemented | `tint` background + `warn` icon + text (never color-only) |
| D Inspector | Run detail: key-values (workflow, trigger, attempt, compute, cost) + per-step timeline + receipt strip | `surface`, key `body` semibold, value `mono`; receipt strip `tint` + `mono` |
| H Inbox overlay | Shared dual-drive inbox: needs-you + updates & receipts groups | overlay panel `surface`, severity leads `brand-500`/`warn`/`info`/`ok`/`danger` |
| I Tool-sheet | The five screen tools + sheet collapse; "the agent drives the same tools via J4" | bottom sheet `surface`, buttons `border` secondary; destructive last |
| J Agent chat overlay | Chat + tool transcript + receipt block; edits are visible on the background screen | overlay `surface`; tool block `mono` + `ok` check icon |

## 4. BUTTON / FUNCTIONALITY REGISTER (every control in the visual contract)

Columns: label exactly as in the mock · icon · enabled/disabled · click behavior · resulting state
change · permission · receipt written · undo behavior.

### 4.1 Tool-sheet (screen tools)

| Label | Icon | States | Click behavior → state change | Permission | Receipt | Undo |
|---|---|---|---|---|---|---|
| `New workflow` | `playlist_add` | enabled Admin/Operator; hidden (never disabled) Analyst/Viewer; disabled in `degraded` | Opens the New-workflow form (§5) over a blank DAG; on save a draft workflow v1 exists as `pending-approval` if agent-drafted, or `draft` if human-authored | `write:workflows` | `workflow.created` (+ `audit_id`) | `Undo = delete draft` (new receipt) |
| `Validate DAG` | `task_alt` | enabled when a workflow/DAG is selected; disabled with no selection | Runs structural validation (§5 rules); result panel lists pass/fail per rule; a failing DAG cannot be published or run (fail-closed gate, parity `06 §5`) | `read:workflows` + `write:workflows` for save | `workflow.validated` (verdict + rule list) | read-only — no undo needed |
| `Run now` | `play_arrow` | enabled for published workflows on Operator+; disabled while a run of the same workflow is `RETRY` (unless forced); hidden for Viewer | Starts a manual run (`trigger: manual`); row appears in runs table as `QUEUED`→`SUCCESS`/`RETRY`/`FAILED`; optimistic row never shows a final status before the service verdict (N-02) | `write:runs` | `run.triggered` + per-step events | `Undo = kill run` (new receipt) |
| `Schedules` | `schedule` | enabled (opens the surface); the enable control is approval-gated (AC-19-015 — never an instant enable) | Opens the Schedules list/form (§5) over `live` CRUD storage; the surface carries the canonical scheduler label `implemented · in-repo runner (SchedulerRunner.tick · exactly-once via ScheduleFiring unique slot)` (FLIP 2026-12-17) and next-fire renders the wire `next_fire_utc` after a human enable decision, `—` until then (AC-19-015); trigger-enable is a human approval item (flows created `disabled: true`, VOY-19-013) | `read:schedules`, `write:schedules` for drafts | `schedule.drafted` / `schedule.stored` | `undo = delete schedule` (new receipt; parity mock transcript) |
| `SLA policies` | `notifications_active` | enabled Admin/Operator | Opens the SLA policy form (§5); applying a policy writes before/after and posts breach alerts to the shared inbox when a run exceeds the threshold | `write:policies` | `sla_policy.applied` | `Undo = restore previous policy` (new receipt) |
| sheet collapse | `keyboard_arrow_down` | always enabled | Collapses the tool-sheet to its handle; state persists per user session | any | none | n/a |

### 4.2 Canvas + DAG card + runs table

| Label | Icon | States | Click behavior → state change | Permission | Receipt | Undo |
|---|---|---|---|---|---|---|
| `Run now` (DAG card header) | `play_arrow` | enabled for published workflow; disabled when workflow is `draft` or `paused` | Same semantics as tool-sheet `Run now`, scoped to the card's workflow; step rows stream status from run events | `write:runs` | `run.triggered` + step events | `Undo = kill run` |
| `Receipt` (row run-8f21) | `receipt_long` | enabled for all roles with `read:receipts`; disabled if ledger unreachable (then label `unavailable`) | Opens the run's receipt chain (screen 15 deep link) and the inspector receipt strip; no mutation | `read:receipts` | read-only | n/a |
| `Receipt` (row run-8f20) | `receipt_long` | as above | as above | `read:receipts` | read-only | n/a |
| `Re-run` (row run-8f19) | `replay` | enabled when run terminal (`FAILED`/`SUCCESS`); hidden for Viewer; disabled while run `RETRY` | Creates a **new** run reusing the workflow version and the failed run's inputs; never mutates the original run row | `write:runs` | `run.rerun` (links source run) | `Undo = kill the new run` |
| step row (select) | — | always enabled | Selects the step; inspector timeline scrolls to and highlights that step's events | any | none | n/a |

### 4.3 Inspector

| Label | Icon | States | Click behavior → state change | Permission | Receipt | Undo |
|---|---|---|---|---|---|---|
| `Colapsar inspector` | `chevron_right` | always enabled | Collapses the detail panel to a rail; toggling restores | any | none | n/a |
| Receipt strip (`RECEIPT run-8f21`) | — | enabled | Deep-links the receipt (screen 15); the strip states `undo = re-materializar snapshot previo` | `read:receipts` | read-only | n/a |
| Undo action (inside receipt, screen 15 parity) | `undo` | enabled only when an undo handle exists (materialize steps) | Executes **re-materialize previous snapshot** as a new run/step; writes a new receipt referencing the original; never a silent revert (VOY-UIUX-U-03) | `write:runs` + `write:datasets` | `run.undo` (before/after snapshot ids) | undo-of-undo is itself a new receipt |

### 4.4 Inbox overlay + shell chrome + agent dock

| Label | Icon | States | Click behavior → state change | Permission | Receipt | Undo |
|---|---|---|---|---|---|---|
| `Approve` (needs-you item) | `task_alt` | **hidden** when actor == requester (REJECT-SELF, AC-AG-003); disabled in `degraded` | Approves the agent-drafted schedule/workflow/SLA proposal → item leaves needs-you, artifact becomes effective (publish/schedule-stored), actor + lane recorded | human Admin/Operator **not** the requester | `approval.decided` (+ `audit_id`) | `Undo = revoke approval` (new receipt) |
| `Reject` (needs-you item) | `close` | enabled for deciders; hidden for agents and requester-as-agent | Rejects the draft; artifact stays `rejected` with reason; drafts are never deleted silently | human Admin/Operator | `approval.rejected` | `Undo = re-open draft` (new receipt) |
| `Open` (mention item) | `open_in_new` | always enabled | Deep-links the comment thread (orders thread 1000-1099 per mock); no mutation | any | none | n/a |
| Inbox minimize (`js-min`) | `remove` | always enabled | Minimizes the overlay to the bell; unread counts persist | any | none | n/a |
| Inbox close (`js-close`) | `close` | always enabled | Closes the overlay, focus returns to the bell | any | none | n/a |
| `Menú` | `menu` | always enabled | Toggles the sidebar (collapsed rail ↔ full) | any | none | n/a |
| `Inspector` (topbar toggle) | `view_sidebar` | always enabled | Toggles the detail panel | any | none | n/a |
| `Agente` | `forum` | always enabled | Opens the agent chat overlay (§4.5 semantics) | any (tool actions gated by grants) | per action | per action |
| Inbox (bell) | `notifications` | always enabled; badge count = unread needs-you | Opens the Inbox overlay | any | none | n/a |
| userchip `María Ruiz · Admin · acme-prod` | `expand_more` | always enabled | Opens account menu (16) + tenant switcher; tenant switch rebinds `X-Tenant-ID` (403 on JWT mismatch) | any | `tenant.switched` | n/a |
| `Colapsar menú` | `chevron_left` | always enabled | Same as `Menú` collapse (brand row) | any | none | n/a |
| `Assistant` (FAB) | `auto_awesome` | always enabled | Opens the agent chat overlay | any | per action | per action |
| chat minimize / maximize / close | `remove` / `open_in_full` / `close` | always enabled | Window controls of the chat overlay | any | none | n/a |
| send (composer) | `arrow_upward` | enabled with non-empty text; `Cmd+Enter` equivalent | Sends the prompt; agent replies and may call granted tools; every tool call renders its transcript block + receipt | tool calls require grants | `agent.message` + tool receipts | tool-level undo per tool contract |

### 4.5 Agent dock behavior (both overlays)

The agent reads/writes the **same** inbox (`voyant.inbox.list` — `[unverified] · pinned at
implementation`) and drives the **same** screen tools via J4. Its drafts surface as `pending-approval`
items; its transcript shows the tool name, duration and the honest gap declaration when a schedule is
drafted ("el scheduler real está en gap (solo almacenamiento) — el disparo hoy es por API o CI. El
registro lo apruebas tú."). LLM-dependent planning is labeled per VOY-UIUX-D-02: "LLM (configurable,
System Settings)" — never a model name.

## 5. Forms & validation

**New workflow form:** `name` (required, unique per tenant) · `steps[]` (ordered; min 2, max 12) with
per-step `type` ∈ {`extract` (06E), `validate` (06B gate), `materialize`, `notify`} and per-type
config: extract → source URLs + `timeout` (mock: 15 min); validate → schema + dedupe key (fail-closed
— a failed validation aborts the run, `06 §12` transactional semantics); materialize → dataset name,
mode `append`/`overwrite`, snapshot policy (undo handle `v1`); notify → roles (`Operator`), always the
shared dual-drive inbox. `retry_attempts` (default **2**, range 1–5) · `backoff_seconds` (default
**60**, range 10–3600) · `sla_minutes` (default **90**, range 5–1440).
**DAG validation rules (fail-closed):** (1) acyclic; (2) extract precedes validate; (3) materialize
names an existing dataset; (4) notify names at least one role; (5) every step has retry/backoff
within range; (6) workflow version increments on publish (mock shows `publicado v3`). No cron-parser
exists in the verified product to validate `cron_expr` against — the schedule form validates shape
only and states so in its error copy (`[unverified]` parser pinned at implementation, parity `06e §5`).
**Schedule form (`spec-only · gap` UI over `live` CRUD):** `workflow` · `cron_expr` (`mono`, stored
config — never a firing claim) ·
`timezone` (mock: `America/Guayaquil`) · `trigger_type: cron` · `enabled` · retry/SLA inherited. The
`enabled` flag is **stored config only**; turning a trigger on is a human approval item and flows are
created `disabled: true` (VOY-19-013).
Honest banner inside the form: "records are stored; no scheduler fires them yet (gap)".
**SLA policy form:** `workflow` (or `*` per tenant) · `threshold_minutes` · `alert_channel: inbox`
(10) · `severity` (`warn`/`danger`). Breach posts a needs-you item and a KPI increment.
**Agent composer:** free text; agent drafts artifacts with the identical schema above (parity,
AC-19-008). **Runs filters:** workflow, trigger, status, window (24 h default). **Inspector:** read-
only render; the only mutation affordance is the receipted undo (§4.3).

## 6. State matrix (all nine states, per `09 §8`)

| State | Rendering rule |
|---|---|
| **empty** | No workflows: editorial voice (`display` italic): "No workflows yet — start from a DAG or let the agent draft one." + `New workflow` + agent draft suggestion (proposal, never auto-run). No runs: the runs table shows the same voice, not a bare grid. |
| **loading** | Skeleton DAG rows/table rows (`surface` + `tint` shimmer, slow motion token) + `aria-live="polite"` status; never a flashed empty table |
| **partial** | KPI tile whose feed failed renders `unavailable` + last-success timestamp; one failing tile never blanks the strip; runs table keeps remaining rows with a `stale` marker on out-of-date cells |
| **error** | Service error renders reason + request id + retry affordance; run step errors render `FAILED` with the failure reason text (icon + label + text, never color-only) |
| **permission-denied** | Hard denial card: reason (`write:runs` / tenant binding), request id, "no data shown" — never an empty list. JWT↔`X-Tenant-ID` mismatch → 403 card citing `tenant-binding` (parity `06a AC-06A-007`) |
| **stale** | Rows older than the freshness window carry a `stale` badge with capture time; the scheduler gap note is never "stale" — it is a standing label until the gap closes |
| **unknown** | Feed verdict `unknown` renders `unknown` state with the source named and no inferred status; run status not yet reported renders `QUEUED`, never a guessed terminal status |
| **optimistic** | Allowed only for local echo of form text; run rows enter `QUEUED` and only show `SUCCESS`/`RETRY`/`FAILED` after the service verdict (N-02 — UI renders exactly the API verdict) |
| **complete** | All feeds current: KPIs + DAG + runs render normally; receipt strip shows the latest receipt and its undo affordance state |

## 7. Keyboard & focus

| Key | Action |
|---|---|
| `Cmd+K` | Command palette (global; deep-links this screen, 06E job detail, 14 Approvals, 15 Receipts) |
| `Cmd+Enter` | Submit the focused form / send agent composer |
| `/` | Focus the runs filter or agent composer (whichever is on screen) |
| `V` | `Validate DAG` on the selected workflow |
| `R` | `Run now` on the selected workflow (confirms if a run is active) |
| `N` | `New workflow` |
| `S` / `L` | Open `Schedules` / `SLA policies` |
| `G` then `R` / `G` then `I` | Go to Runs / open the run Inspector |
| `↑` / `↓` | Move between runs rows / inbox items / step rows |
| `E` (on inbox item) | Ack + open receipt |
| `A` / `X` (on a needs-you item) | Approve / Reject — **absent when REJECT-SELF applies** (`17` parity) |
| `Esc` | Close overlay / collapse inspector / clear selection |
| `?` | Keyboard map overlay |

Focus order: A → B → C → E → F → G → I (tool-sheet) → H (inbox) → J (agent) → D (inspector last,
per shell law `00`). Focus ring: `border` 2px + 2px offset using the focus token equivalent, always
visible (2.4.7). Destructive confirmations are typed (kill/re-undo), never one-stroke.

## 8. Permission & tenant matrix

| Action | Admin | Operator | Analyst | Viewer | Service-account |
|---|---|---|---|---|---|
| View workflows, runs, inspector | ✔ | ✔ | ✔ (own tenant) | ✔ masked | ✔ if `read:*` + permitted tool |
| `Validate DAG` | ✔ | ✔ | ✔ (no writes) | ✔ (read) | ✔ via granted tools |
| Create/edit workflow draft | ✔ | ✔ | ✔ draft only | ✖ | ✔ draft via granted tools |
| Publish / pause workflow (merge solo humano) | ✔ | ✔ | ✖ | ✖ | ✖ never |
| `Run now` / `Re-run` | ✔ | ✔ | ✖ | ✖ | ✔ only via granted tools, approval-gated for unattended |
| Kill run | ✔ | ✔ | ✖ | ✖ | ✖ (may request; human kills) |
| Approve/Reject draft (inbox) | ✔ | ✔ **if not the requester** (REJECT-SELF) | ✖ | ✖ | ✖ **never** (AC-AG-003) |
| Create/edit schedule (storage) | ✔ | ✔ | ✖ | ✖ | ✔ draft only; **firing never** (gap + gate) |
| Apply SLA policy | ✔ | ✔ | ✖ | ✖ | ✖ (may propose) |
| Undo (re-materialize previous snapshot) | ✔ | ✔ | ✖ | ✖ | ✖ (may request) |
| View receipts | ✔ | ✔ | ✔ | ✔ masked | ✔ if `read:receipts` |

Tenant rule: every route is tenant-scoped (`X-Tenant-ID` bound to JWT; mismatch 403). Cross-tenant
`run_id`/`workflow_id` → 404/403, never a leak. Row actions a principal may not perform are **hidden,
never disabled** (no affordance leakage, `03 §1`).

## 9. AGENT CONTRACT (this screen)

- **Tools invocable here (all names `[unverified] · pinned at implementation` from
  `GET /mcp-gateway/tools/list`):** `voyant.workflow.list|get|draft|validate|publish.request`,
  `voyant.workflow.schedule.draft` (name shown in the mock transcript),
  `voyant.workflow.run.request|status`, `voyant.inbox.list`, `voyant.receipts.get`. Unpermitted
  tools are **invisible** — the UI renders exactly the gateway tool list (fail-closed, `09 §1`).
- **Grant model:** `execute:tool:<name>`, tenant-bound, time-bound (`09 §3`); tools-per-grant is the
  same registry used by screen 07/12. Publishing, pausing, killing and SLA application are **human
  powers**; the agent's publish path is `publish.request` → approval item.
- **Approval-required:** any agent-drafted workflow version, schedule (note: storage-only today) or
  SLA proposal; any action that would cause **unattended firing** — the agent never schedules its own
  unattended firing without a human approval it cannot itself grant.
- **Forbidden moves (REJECT-SELF +):** never approve/reject its own request (affordance hidden +
  service DENY fail-closed with denial receipt — `17` AC-17-003, `09` AC-AG-003); never publish,
  pause or kill; never mark a human's needs-you item done; never render an unpermitted tool; DENY is
  terminal per call (no silent retry); never see secrets (none exist on this screen's surfaces).
- **Receipts:** every gateway invocation returns `audit_id` (`InvokeResult.as_dict`); drafts,
  validations, approvals, runs, re-runs and undos all write receipts to the shared ledger (15).
- **Provenance + VOY-UIUX-D-02:** every agent-authored artifact carries actor + lane label; LLM-
  dependent planning reads "LLM (configurable, System Settings)" — no model-branding string anywhere
  (UI, transcripts, telemetry labels). Where agent-quality evidence is shown (CRUCIBLE runs vs
  `AgentEvaluation`), the **two evaluation systems stay labeled distinctly** (`08` AC-08-008) —
  scores are never merged on this screen.

## 10. API bindings + GAP REGISTER (do NOT invent verified endpoints)

Verified against mounted routers, inventory 2026-12-15 (parity `06e §10` — all scraper routers mount
under `/v1/`):

| Mount | Verified routes | Status | Used by |
|---|---|---|---|
| `/v1/scraper/v2` (`scraper_v2_router`) | `/workflows` ×5 + `/steps` ×4 (tenant-scoped CRUD) | `live` storage | Workflow + DAG card backing records |
| `/v1/scraper/v2` | `/schedules` ×5 CRUD (`ScrapeSchedule`: cron_expr, timezone, enabled) | `live` storage · **firing `spec-only · gap`** | Schedules form/list |
| `/v1/scraper/v2` | `/runs` ×5 | `live` bookkeeping only — **execution never creates `ScrapeRun` rows** (06e gap register) | Runs table (record view) |
| `/v1/scraper` (`template_router`) | GET `/jobs` `/jobs/{job_id}/audit` `/jobs/{job_id}/audit/live` | `live` | Step-1 extract detail + KPI feeds |
| `/v1/scrape` (`scrape_router`) | POST `/start` `/cancel`; GET `/status/{job_id}` `/metrics/{job_id}` | `live` | Manual-run semantics + durations/cost inputs `[inferred]` |
| Governance feeds | `/approvals` `/audit` `/alerting` (per `09`/`10`) | `[inferred]` — feed route pinned at implementation | Inbox grouping, SLA breach alerts |
| Run execution engine, SLA policy API, cost-attribution API, cron parser | — | **`[unverified] · pinned at implementation`** — no verified route exists | `Run now`, SLA apply, inspector cost, cron validation |

**Gap register (honest, per inventory 2026-12-15 + adoption decision 2026-12-16):**
- **Scheduler — W1 CLOSED (2026-12-16/17; pre-fix record kept):** `ScrapeSchedule` + full CRUD are
  `live` and the in-repo scheduler (`apps/scraper/scheduler/` — `SchedulerRunner.tick`, Vixie cron
  parser, exactly-once via `ScheduleFiring` unique slot) parses cron and fires jobs for real once a
  human enable decision is applied (AC-19-015). Pre-fix record (kept, inventory 2026-12-15): "no
  scheduler parses cron or fires jobs — dead config (06e §10); real firing today is **API/CI**;
  every schedule/firing affordance on this screen is `spec-only · gap: scheduler not implemented
  (storage-only)` — the canonical gap string, quoted verbatim by 02/05/27/06e (O-23: this screen is
  the **sole scheduler authority** of record; those screens show summaries only); next-fire renders
  `—`; the gap note (region G) is standing until the gap closes" — **superseded** by the FLIP
  2026-12-17: the canonical scheduler label is `implemented · in-repo runner (SchedulerRunner.tick ·
  exactly-once via ScheduleFiring unique slot)`, quoted verbatim by 02/06e summaries (05/27 keep the
  pipeline gap — their schedules are not wired to the runner); the Kestra adapter remains design
  intent (`target: Kestra via PKG-W1 adapter (not shipped)`).
- **Kestra-backed target (adoption decision; `research/competitive/vendor/kestra-adoption-study.md`
  PKG-W1):** firing will be realized by the `kestra-adapter` (REST adapter + receipt bridge +
  trigger-sync from `ScrapeSchedule`) — the adapter itself is `spec-only · gap` until shipped. The
  **standard clause** quoted by non-owner screens after the canonical gap label is exactly
  `target: Kestra via PKG-W1 adapter (not shipped) · flows created disabled: true · trigger-enable
  = approval item`. Under
  that model flows are created **`disabled: true`**; `Enable schedule` / `publish version` are
  **human-only approval items** in `/approvals` + inbox (`PUT /api/v1/{tenant}/triggers/set-disabled`),
  REJECT-SELF ×2; **agents get no Kestra credentials**. Next-fire renders `—` today and only shows a
  real value after the adapter lands.
- **Runs are bookkeeping:** `ScrapeRun` rows are records, not engine state (06e gap) — the target run
  engine (durable execution, per-step events) is RFP behavior specified in §1/§5/§12 and marked
  `spec-only · gap` wherever it is displayed.
- **No SLA/cost aggregation endpoints verified:** KPI tiles (`workflows`, `running now`, `SLA
  breach`, `success 30d`) are computed client-side from the verified feeds above `[inferred]`; tile
  math pinned at implementation. Inspector `cost` renders `unavailable` when no verified cost feed
  answers (never a fabricated number, N-02).
- **Cron validation:** no cron parser exists to validate against (06e §5 parity) — shape-only
  validation with honest error copy until a parser is pinned.
- **No user-directory API verified** (Keycloak-side, `13 §10`): the notify step's role picker renders
  roles from the role registry (`17`), not from a verified user list.

## 11. Benchmark traceability (`research/leading-systems-benchmark.md`) + why-we-differ

| Requirement ID | Screen surface | Benchmark anchor | Why we differ |
|---|---|---|---|
| VOY-19-001 | DAG card (extract → validate → materialize → notify) | §2 Databricks Lakeflow Jobs/task DAG — CLONE | Steps are receipted events with honest per-step status; validation is a fail-closed 06B gate |
| VOY-19-002 | Retry `attempt x/2` + backoff | §2.1 "Lakeflow Jobs + Table Update Triggers" (Voyant **MISSING** today) — RFP close | We specify retries *and* label the execution gap instead of implying shipped orchestration |
| VOY-19-003 | SLA policies + breach alert | §2.1 Dashboards alerts/schedules (partial) — CLONE | Breach alerts land in the shared dual-drive inbox and write receipts |
| VOY-19-004 | Triggers cron/API/manual + gap label | §2.1 "schedules are storage-only, no cron runner" — EXCEED (honesty) | No leading system labels its own non-firing scheduler; Voyant renders `spec-only · gap` + next-fire `—` |
| VOY-19-005/006 | Runs table + run inspector (timeline, compute, cost) | §2 Databricks "impact before change" lineage + system tables — CLONE | Inspector ends in the receipts ledger; every run row exposes its receipt |
| VOY-19-007 | Undo = re-materialize previous snapshot | §0/§2 Voyant "forward-only receipts with undo-by-new-receipt" — EXCEED | Undo is a new snapshot receipt, never a silent revert |
| VOY-19-008/009 | Dual-drive parity + REJECT-SELF | §0 dual-drive law; §4 "Self-approval ban for agents" — EXCEED | Agent drafts/validates; humans publish/pause/kill; double-enforced REJECT-SELF with visible policy trace |
| VOY-19-011 | KPI strip | §5 Grafana/Datadog RED tiles — CLONE | Tiles fail honest (`unavailable`) and never fabricate |
| VOY-19-012 | Provenance labels | §0 law (agent-lane labeling) | LLM-agnostic labels (VOY-UIUX-D-02) — no model branding anywhere |
| VOY-19-001/008 | Versioned DAG + publish gate `merge solo humano` | `08-PALANTIR-BENCHMARK` §8 #11 publishing/versioning + changelog diffs and #7 Branch → Proposal → Checks → Merge — CLONE+AGENTIC | The agent drafts/validates and *requests* publish; the human merges; version state (`publicado v3`) and diffs ride the receipt chain |

**Where we exceed:** no benchmark system labels its own unimplemented scheduler, exposes a receipted
undo-by-new-snapshot, or shows REJECT-SELF as a *visible* policy verdict before the decision.

## 12. Flows — `VOY-DESIGN-10` J4 dual-drive (agent lane AND human lane at parity) + Mermaid

**Complete action flowchart — all module actions (§4 register):**

```mermaid
flowchart TD
  E1[Entry - tool-sheet I] --> WS[Workflows and Scheduler screen]
  E2[Entry - runs table rows F] --> WS
  E3[Entry - inbox bell overlay H] --> WS
  E4[Entry - agent chat overlay J] --> WS
  WS --> NW[New workflow - form]
  NW --> VD[Validate DAG]
  VD --> VR{Validation rules pass}
  VR -->|fail| FL[Fail-closed - cannot publish or run]
  FL --> NW
  VR -->|pass| PB{Publish - human-only merge}
  PB -->|agent path| PR[publish.request - pending-approval]
  PR --> RS{Actor == requester}
  RS -->|yes| HD[Approve hidden - REJECT-SELF]
  RS -->|no| DG{Human decision}
  DG -->|Approve| PB
  DG -->|Amend| NW
  DG -->|Reject| RR[Rejected receipt - draft retained]
  PB -->|human merge| PV[workflow.published - version increment]
  PV --> SCH[Schedules tool]
  SCH --> SRF[Schedule form - storage-only gap label]
  SRF --> SF[Schedule stored - next-fire renders dash]
  SF -.-> GAP[spec-only gap - no cron runner fires - real firing is API or CI]
  WS --> SLA[SLA policies tool]
  SLA --> SLF[SLA policy form - threshold 90 min]
  SLF --> SLR[sla_policy.applied - breach alerts to shared inbox]
  WS --> RN[Run now - tool-sheet or DAG card]
  RN --> RQ{Workflow published}
  RQ -->|no| FL
  RQ -->|yes| RR2[Run queued - trigger manual]
  WS --> RRR[Re-run row action]
  RRR --> RR2
  WS --> KI[Kill run - human-only typed confirm]
  RR2 --> ST[Per-step events - extract validate materialize notify]
  ST --> RT{Step outcome}
  RT -->|fail attempt| RB[Retry attempt x/2 - backoff]
  RB --> ST
  RT -->|terminal fail| TF[FAILED with reason]
  RT -->|done| SU[SUCCESS]
  SU --> UN[Undo materialize - re-materialize previous snapshot]
  KI --> RC[Receipt - actor + lane + per-step events]
  UN --> RC
  TF --> RC
  SU --> RC
  WS --> RP[Receipt row - run receipt chain]
  RP --> RC
  WS --> IA[Inbox Approve or Reject or Open]
  IA --> RC
  RC --> L[Shared ledger - screen 15]
  RN -.-> FC[Degraded policy store - Run now Re-run Approve disabled fail-closed]
  RR2 -.-> TN[JWT vs X-Tenant-ID mismatch - hard 403 card]
```

```mermaid
sequenceDiagram
  autonumber
  actor AG as Agent (granted tools)
  participant UI as Screen 19
  participant GW as MCP gateway
  participant HU as Human (Admin/Operator)
  participant LED as Receipts ledger (15)
  AG->>GW: voyant.workflow.draft (DAG + schedule 0 6 * * * + retry 2 + SLA 90)
  GW-->>AG: audit_id (receipt: draft)
  AG->>GW: voyant.workflow.validate
  GW-->>AG: verdict + rule list (fail-closed)
  AG->>UI: publish.request + schedule.draft → INBOX needs-you (pending-approval)
  Note over AG,HU: REJECT-SELF: Approve hidden for the requester (AC-AG-003)
  HU->>UI: Approve (human decision — not the requester)
  UI->>LED: approval.decided + workflow.published (merge solo humano)
  Note over UI: gap: scheduler storage-only — no cron fires (spec-only)
  HU->>UI: Run now (manual / API / CI)
  UI->>LED: run.triggered + per-step events (extract · validate · materialize · notify)
  LED-->>HU: receipts + undo handle v1 (re-materialize previous snapshot)
```

```mermaid
sequenceDiagram
  autonumber
  actor HU as Human (Admin/Operator)
  participant UI as Screen 19
  participant ENG as Run engine (spec-only · gap)
  participant LED as Receipts ledger (15)
  participant IN as Shared inbox (dual-drive)
  HU->>UI: New workflow (form §5) — same artifact schema as the agent's
  HU->>UI: Validate DAG
  UI-->>HU: pass/fail per rule (fail-closed gate)
  HU->>UI: Publish (human-only) + SLA policies (90 min)
  UI->>LED: workflow.published + sla_policy.applied (before/after)
  HU->>UI: Run now
  UI->>ENG: start run (trigger: manual)
  ENG-->>UI: step events (attempt x/2 · backoff)
  UI->>LED: run receipts per step (parity with agent lane)
  UI->>IN: notify inbox (roles: Operator) + SLA breach alert if threshold exceeded
  HU->>UI: Undo (materialize step) = re-materialize previous snapshot
  UI->>LED: run.undo (new receipt — never a silent revert)
```

- The flowchart above is the **complete action map** of the module: every §4 tool-sheet/row/inspector/
  inbox action (New workflow, Validate DAG, Run now, Schedules, SLA policies, Re-run, Kill, Receipt,
  Undo, Approve/Reject/Open), the human-only gates (publish merge, run approval, kill), the
  fail-closed branches (validation, REJECT-SELF, degraded, tenant binding) and every receipt write.
- Parity rule: both lanes produce the identical workflow/schedule artifact schema and the identical
  receipt shape (AC-19-008); the only asymmetry is the human-only power set (publish, pause, kill,
  approve) and the REJECT-SELF guard.
- Honest edge: every `schedule → firing` edge is dashed/`spec-only · gap` until the scheduler lands;
  today's firing path is API/CI (§10). J1/J8 coupling: runs surface in Mission Control (01) and
  lineage (09); quality evidence links keep the two eval systems labeled distinctly (`08` AC-08-008).

## 13. Accessibility (WCAG 2.2 AA · EN 301 549)

- Focus ring always visible (2.4.7); §7 order is the tab order; dialogs `role="dialog"`
  `aria-modal="true"` + focus trap + `Esc` (shipped pattern).
- Color never the only signal (1.4.1): run status = icon + label + text (`SUCCESS`/`RETRY`/`FAILED`);
  gap labels = icon + text (`spec-only · gap`); step status = `OK`/`RETRY`/`WAIT` words.
- Contrast: `body` on `surface` ≥4.5:1; large/UI text ≥3:1; badges carry text labels (1.4.3/1.4.11).
- Live regions: run/step status changes announce via `aria-live="polite"`; denial and degraded
  banners use `role="alert"` (4.1.3).
- Tables `role="table"` with `aria-label` (runs, timeline); the DAG is an ordered list with per-step
  text; the timeline rows are definition pairs (time · event · status).
- Motion: reduced-motion honored (2.3.3/2.2.2); targets ≥24×24 CSS px (2.5.8); typed confirmations
  for destructive actions with the phrase shown, not guessed.
- i18n: ES-EC/EN strings; long names truncate with full value on focus (`title` + `aria-label`);
  German-length labels wrap, never clip (SR-05 parity `07`).
- EN 301 549: clauses 9.1 (web) aligned via WCAG 2.2 AA above; 4.2 accessibility documentation cites
  this file; 11.3.2 preserved (no audio-only content on this screen).

## 14. Telemetry + acceptance criteria

Telemetry (to `/alerting` + audit): `workflow.draft_created`, `workflow.validated`,
`workflow.published`, `workflow.paused`, `schedule.drafted`, `schedule.gap_label_shown`,
`sla_policy.applied`, `run.triggered`, `run.step.completed`, `run.step.retry`, `run.rerun`,
`run.killed`, `run.undo`, `inbox.approved`, `inbox.rejected`, `workflow.kpi.feed_unavailable`. Every
event carries tenant, actor (user/agent principal), lane (human/agent) and `audit_id` for agent
events. No model names in telemetry labels (VOY-UIUX-D-02).

| AC | Statement |
|---|---|
| AC-19-001 | The DAG card renders ordered steps extract (06E) → validate (06B gate) → materialize dataset → notify inbox with per-step status, duration and detail; a missing step type blocks publish. |
| AC-19-002 | Retry renders `attempt x/2` with backoff per step; the final failed attempt renders terminal `FAILED` with its reason — never a silent stop. |
| AC-19-003 | SLA policy renders threshold (90 min default), breach state and an inbox breach alert; the `SLA breach` KPI increments only from verified run records. |
| AC-19-004 | Triggers render as `cron`/`API`/`manual` from verified run records (verified runs fire via API/CI); next-fire renders `—` and every firing affordance carries `spec-only · gap: scheduler not implemented (storage-only)` while the gap is open — no affordance anywhere implies a cron fires (T-03). |
| AC-19-005 | The runs table renders run id, workflow, trigger, status (`SUCCESS`/`RETRY`/`FAILED`), duration, Receipt and Re-run; unverified feeds render `unavailable` — never fabricated rows (N-02). |
| AC-19-006 | The run inspector renders the per-step timeline (timestamp · event · status), compute reference, cost (or `unavailable`) and the receipt link. |
| AC-19-007 | Undo of a materialize step executes re-materialize previous snapshot as a **new** receipt referencing the original — never a silent revert. |
| AC-19-008 | Agent-drafted and human-authored workflow/schedule artifacts are identical in schema and receipt shape; a draft-created workflow behaves no differently from a manual one (VOY-UIUX-D-01). |
| AC-19-009 | REJECT-SELF is enforced twice (Approve hidden for the requester incl. its keyboard shortcut + service DENY with denial receipt), and no agent action can cause unattended firing without a human approval the agent cannot grant. |
| AC-19-010 | JWT↔`X-Tenant-ID` mismatch renders the hard 403 card; policy-store outage renders the fail-closed banner disabling `Run now`, `Re-run` and `Approve`, with no optimistic rows. |
| AC-19-011 | KPI tiles are computed only from verified feeds; a failed feed renders `unavailable` with last-success timestamp — never fabricated numbers. |
| AC-19-012 | No surface (UI, transcript, telemetry) carries a model-branding string; LLM-dependent labels read "LLM (configurable, System Settings)" (VOY-UIUX-D-02). |
| AC-19-013 | Every mutating action (draft, publish, pause, run, re-run, kill, approve, reject, SLA apply, undo) writes exactly one receipt into the shared ledger with actor and lane; undo-of-undo is a new receipt. |
| AC-19-014 | The standing gap note region renders whenever a schedule/firing surface is visible, and the schedule form states "records are stored; no scheduler fires them yet (gap)". |
| AC-19-015 | Flows render created `disabled: true`; the `Enable schedule` affordance opens a `human-only` approval item in `/approvals` + inbox (REJECT-SELF hidden + service DENY) and no agent holds scheduler/adapter credentials; a decided enable applies at the next `tick()` — next-fire renders `—` until then (no firing claim without a human decision) and the computed cron slot (`CronExpression.next_after`) afterwards, every firing claim carrying its receipt. Pre-fix record (kept): "until the PKG-W1 Kestra adapter ships, every firing claim carries `spec-only · gap` and next-fire renders `—`" — **superseded 2026-12-16 (PKG-W1):** the in-repo scheduler (`apps/scraper/scheduler/` — `SchedulerRunner.tick`) is the real firing engine (the Kestra adapter remains design intent), a decided enable applies at the next `tick()`, and next-fire is computable then (`apps/scraper/scheduler/cron.py::CronExpression.next_after`). |
