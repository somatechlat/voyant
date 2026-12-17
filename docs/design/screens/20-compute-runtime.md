# VOY-20 — Compute & Runtime · targets · autoscale · cost attribution · agent sandboxes

**Compliance:** ISO/IEC/IEEE 29148:2018 · ISO 9241-11 · ISO 9241-210 · ISO/IEC 25010:2023 · WCAG 2.2 AA · EN 301 549
**Status:** Screen specification of record (forward screen — UI `spec-only`). Honesty markers used
throughout: `live` / `partial` / `spec-only · gap` / `[inferred]` / `[unverified]`, bound to the code
inventory of 2026-12-15. No claim in this file exceeds what the mounted routers and registered MCP
tools can prove. **CRITICAL HONESTY:** no compute-pricing, autoscale or sandbox-lease API is verified
in the mounted routers (see §10 gap register); the verified quota system covers jobs/storage/
workflows/concurrent jobs only, with **no LLM-spend quota** and budget alarms that block nothing today
(`screens/12` gap G9). *(Pre-fix record, kept. **2026-12-16 update — PLAN-M3-03:** the enforcement
half of G9 resolved — LLM-spend/rate/guardrail limits now block dispatch fail-closed with a DENIAL
receipt via `apps/agent_ops/limits_gate.py::evaluate_limits` at `apps/mcp/gateway.py::invoke_tool`;
quota tiers still have no LLM dimension and alarms stay non-enforcing by design.)* The target
behaviors below are RFP contract, labeled `spec-only · gap` where
the verified product cannot yet prove them.
**ID scheme:** requirements `VOY-20-<nnn>`; acceptance `AC-20-<nnn>` (bound in `06-TRACEABILITY.md`
Appendix B).
**Visual contract:** `docs/design/mockups/20-compute-runtime.html` (token-locked mockup presented for
approval before build).
**Parent docs:** `screens/12-admin-settings.md` (quotas `live`, budgets/Model & Cost Ops `spec-only`,
gap G9) · `screens/01-mission-control.md` (Freeze all agents, typed confirm) ·
`screens/07-agents-mcp-capsules.md` + `09-AGENTIC-ADMIN.md` (grants `execute:tool:<name>`, §3/§8) ·
`research/leading-systems-benchmark.md` (§2 Databricks, §2.1 missing-features register) ·
`screens/17-users-roles.md` (REJECT-SELF double enforcement facts) · `screens/08-ml-evals.md`
(two evaluation systems labeled distinctly, AC-08-008) · `10-FLOWS.md` (J4).
**Tokens:** named only — `brand-500` · `surface` · `border` · `tint` · `ok` · `warn` · `danger` ·
`info` · `mono` · `display` · `body`. Raw hex is a gate violation.

---

## 1. Purpose + user stories

Compute & Runtime is the **power and spend surface** of the platform's execution layer: compute
targets (SQL warehouse · job warehouse · warm pools), autoscale min/max workers, idle-terminate
policy proposals, cost/hour and cost attribution by tenant and purpose (extract · query · agent)
linked to budgets (12), and the **agent runtimes** — ephemeral sandboxes bound by lease (2 h),
network-isolated, tooled strictly per grant (9/12), with secrets **never mounted** and a hard
concurrent quota (2/4 per tenant) plus the tenant kill switch Freeze-all — a launcher of `01`'s ONE
freeze command id (O-01), executed under tenant-admin authority (G-16). The governing
asymmetry: an agent **requests** a runtime and never self-grants; terminate, topology and cost-caps
are human-only.

- **US-20-A** *Tenant admin:* "As an admin, I see every compute target's state, workers, idle time
  and USD/h, and I terminate or start targets myself — the agent can only ask."
- **US-20-B** *FinOps owner:* "As a finops owner, I read cost/hour and attribution by tenant and
  purpose (extract/query/agent) against my budget (12), and I apply the agent's idle-terminate
  proposal after checking its estimated saving and impact."
- **US-20-C** *Agent (operator role):* "As an agent with granted tools, I request a sandbox runtime
  for a task, state my tool needs (9 of 12), and read my usage — I never grant myself a runtime, a
  tool or a secret, and I cannot extend my own lease."
- **US-20-D** *Operator:* "As an operator, I see live sandboxes (lease countdown, quota 2/4) and I
  `Kill` one — or `Freeze all` the tenant in seconds, reversibly, with typed confirmation."
- **US-20-E** *Auditor:* "As an auditor, I verify that no secret was ever mounted into an agent
  runtime, that credential binding was human-only, and that every topology/cost change carries a
  receipt with actor and lane."

**Ownership (single-owner map, `research/2026-12-16-overlap-adjudication.md` §2):** **O-08 —
compute-dimension spend measurement + cost attribution is owned here.** `26`'s endpoint cost is a
*slice of this screen's* attribution; `19`/`04` render `unavailable` per N-02 rather than composing
an independent cost. Agent/LLM-dimension spend is `24`'s (O-07). The `Freeze all` kill switch below
is a **launcher of `01`'s ONE freeze command id** (O-01) — see §4.4.

### 1.1 DUAL-DRIVE (VOY-UIUX-D-01) — agent lane / human lane / meeting points

| Lane | Surface on this screen | Powers | Limits |
|---|---|---|---|
| Agent-driven | Agent chat overlay + INBOX needs-you items (runtime requests, idle-terminate / max-workers proposals), via granted tools (`voyant.compute.usage`, `voyant.runtime.request` — `[unverified] · pinned at implementation`, §9) | requests ephemeral runtimes (lease 2h) stating tool needs; drafts autoscale / idle-terminate proposals with estimated saving + impact; reads its own usage/cost | **never self-grants** a runtime, tool, secret, quota or lease extension; never terminates, never edits topology, never sets cost-caps; never approves its own request (REJECT-SELF, AC-AG-003); unpermitted tools invisible (fail-closed) |
| Human-driven | Tool-sheet, targets list, sandboxes card, cost card, inspector proposals, Freeze-all | start/terminate targets, apply autoscale + idle-terminate policies, clone targets, set cost attribution/budget links, kill sandboxes, Freeze-all | credential binding is **human-only** (`09 §6`); every decision is receipted; unattended agent runtimes still pass the approval gate (J4) |

**Where the lanes meet:** (1) **approval gate** — a runtime request or policy proposal renders
`pending-approval` in the INBOX needs-you group and `/approvals` (14); `Approve` is hidden for the
requesting principal (REJECT-SELF enforced twice — affordance hidden + service refuses fail-closed,
`17` AC-17-003, `09` AC-AG-003). (2) **shared receipts** — both lanes write the same receipts
(`audit_id`, before/after, undo handle) into the one ledger (15). VOY-UIUX-D-02 (LLM-agnostic law)
applies: agent reasoning is labeled by lane, never by model; any LLM-dependent label reads
"LLM (configurable, System Settings)" (`18`). **Secrets are never mounted** into any runtime; the
credential binding affordance does not exist on this screen for agents at all (`09 §6`). Where
runtime/agent quality evidence is surfaced, the two evaluation systems (CRUCIBLE runs vs
`AgentEvaluation`) stay labeled distinctly (`08` AC-08-008) — never merged.

### 1.2 Requirement register (shall)

| ID | Requirement (shall) | AC |
|---|---|---|
| VOY-20-001 | The compute targets list shall render each target (SQL warehouse · job warehouse · warm pool · agent sandbox) with kind, state, workers (autoscale min → max), idle/uptime and cost/hour | AC-20-001 |
| VOY-20-002 | Autoscale min/max workers shall be visible per target; changes shall be human-applied, with agent input limited to a proposal carrying estimated impact | AC-20-002 |
| VOY-20-003 | Idle-terminate policy shall support agent-drafted proposals (threshold, estimated saving, impact) that stay `pending-approval` until a human applies them (REJECT-SELF) | AC-20-003 |
| VOY-20-004 | Cost/hour and cost attribution shall render per tenant and purpose (extract · query · agent) and link to the tenant budget (12); unverified feeds render `unavailable`, never fabricated numbers | AC-20-004 |
| VOY-20-005 | Agent runtimes shall be ephemeral sandboxes: lease-bound (2 h), network-isolated, tooled strictly per grant (e.g. 9/12), with secrets never mounted | AC-20-005 |
| VOY-20-006 | A concurrent sandbox quota (2 of 4 per tenant) shall be enforced and rendered; a request exceeding quota shall be denied fail-closed with reason | AC-20-006 |
| VOY-20-007 | `Kill` (single sandbox) and `Freeze all` (tenant kill switch — a **launcher of the ONE freeze command id owned by `01`** (O-01), never a state machine of its own) shall be human-only, seconds-fast, reversible, and typed-confirmed with the single phrase `FREEZE <tenant-id>` (G-01) | AC-20-007 |
| VOY-20-008 | The agent shall only *request* a runtime; grant, terminate, topology and cost-cap changes shall be human-only powers | AC-20-008 |
| VOY-20-009 | Credential binding (secrets) shall be human-only and never rendered to or mounted for agents (`09 §6`) | AC-20-009 |
| VOY-20-010 | The screen shall enforce tenant binding (`X-Tenant-ID` ↔ JWT) and fail-closed states per §6 with no optimistic rows | AC-20-010 |
| VOY-20-011 | KPI tiles (compute targets · running agents · USD/day · idle-terminate) shall be computed only from verified feeds; failed feeds render `unavailable` | AC-20-011 |
| VOY-20-012 | No surface shall carry a model-branding string; LLM-dependent labels shall read "LLM (configurable, System Settings)" (VOY-UIUX-D-02) | AC-20-012 |
| VOY-20-013 | Compute shall be **per-principal isolated** (each user / service-account / agent on its own isolated engine, MotherDuck adoption) and **agent cost isolation** shall attribute and cap each agent's compute spend separately | AC-20-015 |
| VOY-20-014 | The cost/storage surface shall render **storage-lifecycle byte categories** (active · historical · retained-for-clone · failsafe-style categories, MotherDuck adoption) instead of one opaque byte total | AC-20-016 |

## 2. High-fidelity annotated mock (shell nav + canvas + inspector + overlays)

```
┌────────────────────────────────────────────────────────────────────────────────────────────────┐
│ A SHELL TOP BAR · Compute & Runtime · pools · warehouses · sandboxes de agentes · costo/hora ·  │
│   apagado humano · [Menú] [Inspector] [YACHAQ.AI] (Inbox 🔔) (MR · Admin · acme-prod ▾)         │
├───────────────┬──────────────────────────────────────────────────────────────┬─────────────────┤
│ B  SHELL NAV  │ C  KPI STRIP                                                 │ D  INSPECTOR ·  │
│  Operations   │  6 compute targets (2 warehouses · 3 pools · 1 sandbox) ·     │  compute        │
│  …            │  2 running agents (efímeros · J4 · cuota 2/4) ·              │                 │
│  Pipelines    │  63.80 USD/día (atribuible a tenant + purpose) ·             │ wh-etl-02 ·     │
│  Scraper      │  30 min idle-terminate (política · propuesta pendiente)       │  job warehouse  │
│  Agents & MCP │  [feed-unavailable tiles say so — never fake numbers]         │  state  running │
│  Approvals(3) │──────────────────────────────────────────────────────────────│   · idle 7.2h   │
│  Receipts     │ E  COMPUTE TARGETS                                           │  autoscale 2 → 8│
│  Evals        │  wh-sql-01 · SQL warehouse ··· RUNNING                       │  cost MTD 41.20 │
│  Governance   │     2 clusters · auto 2–6 · uptime 4h · 0.42 USD/h [Terminate]│   · top-1 tenant│
│  Admin ◄      │  wh-etl-02 · job warehouse ···· IDLE-HIGH                    │  attached to    │
│  (status OK)  │     auto 2–8 · idle 7.2h · 0.98 USD/h · ver propuesta         │   orders-mart · │
│               │     [Terminate]                                              │   churn-features│
│               │  pool jobs-s · job pool ········ IDLE                         │  budget acme-   │
│               │     warm 2 · max 10 · usado por workflows 19 [Start]          │   prod · 27%    │
│               │  sandbox explorador-01 · agent runtime ··· RUNNING            │─────────────────│
│               │     efímero · lease 2h · red aislada · tools 9/12 · sin       │ Proposal ·      │
│               │     secretos [Kill]                                          │  agent-drafted  │
│               │──────────────────────────────────────────────────────────────│  idle-terminate │
│               │ F  AGENT RUNTIMES · sandboxes J4                             │   30 min        │
│               │  policy   efímeros · lease-bound · red aislada               │   · ahorro 22   │
│               │  quota    2 / 4 concurrentes por tenant                       │    USD/mes PEND │
│               │  secrets  nunca montados · credential binding es humano       │  max-workers    │
│               │  kill sw  Freeze all - 01 cmd id · segundos · reversible         │   8 → 4         │
│               │  DUAL-DRIVE · el agente solicita runtime, jamás se lo auto-   │   · +3 min jobs │
│               │  concede · matar y topar es humano                            │    pesados PEND │
│               │──────────────────────────────────────────────────────────────│ RECEIPT propuesta│
│               │ G  COST ATTRIBUTION · hoy                                    │  · REJECT-SELF ·│
│               │  purpose: extract ····· 28.40 USD · web data   [bar]         │  la política la │
│               │  purpose: query ······· 19.10 USD · SQL + NL    [bar]         │  aplicas tú o   │
│               │  purpose: agent ······· 16.30 USD · runs J4                   │  un admin       │
├───────────────┴─┴──────────────────────────────────────────────────────────────┴─────────────────┤
│ H INBOX overlay · needs-you (Grant request 9 → 12 tools · REJECT-SELF · Invitation) ·             │
│   updates & receipts (Receipt r-8847 · Receipt r-8842 · Policy stop) · [Approve] [Reject] [Open]   │
│ I TOOL-SHEET · [Start] [Terminate] [Clone] [Autoscale policy] [Cost attribution]                   │
│ J AGENT CHAT overlay · "¿Por qué subió el costo?" · tool voyant.compute.usage · proposal ·         │
│   receipt: propuesta de ahorro registrada · decisión humana pendiente · undo = restaurar política   │
└────────────────────────────────────────────────────────────────────────────────────────────────────┘
```

## 3. Layout regions (→ tokens)

| Region | Purpose | Geometry / tokens |
|---|---|---|
| A Shell top bar | Title (`display`), subtitle (`mono`), pane toggles, Inbox bell, userchip | `surface`, `border`; title `display` |
| B Shell nav | Global navigation (shipped sidebar), `Admin` active for this screen | `surface`, `border`, active item `brand-500` + `tint` |
| C KPI strip | 4 tiles: compute targets (kind mix), running agents (quota 2/4), USD/day (attributable), idle-terminate (policy state) | `surface` tiles, values `display`, detail `body`/`mono`; `warn` on pending-proposal tile |
| E Compute targets list | Row per target: kind icon, name+kind (`mono`), spec line (workers, idle/uptime, USD/h), state pill, row action | `surface` rows, `border` dividers; state pills `ok`/`warn`/`info` with text (`RUNNING`/`IDLE-HIGH`/`IDLE`) |
| F Agent runtimes card | Standing policy rows: policy · quota · secrets · kill switch + dual-drive receipt strip | `surface`, key `body` semibold, value `mono`; receipt strip `tint` |
| G Cost attribution | Per-purpose rows (extract/query/agent) with USD values + proportional bars | `surface`; bars use `brand-500` with numeric text beside (never bar-only); values `mono` |
| D Inspector | Selected target: state, autoscale, cost MTD, attached-to, budget % + proposal card (agent-drafted) + receipt strip | `surface`, key-value pairs `body`/`mono`; proposal rows `warn` `PENDING` pill |
| H Inbox overlay | Shared dual-drive inbox (needs-you · updates & receipts) | overlay panel `surface`; severity leads `brand-500`/`warn`/`info`/`ok`/`danger` |
| I Tool-sheet | The five screen tools + collapse; "the agent drives the same tools via J4" | bottom sheet `surface`; buttons `border` secondary; destructive last |
| J Agent chat overlay | Chat + tool transcript (`voyant.compute.usage`) + receipt block | overlay `surface`; tool block `mono` + `ok` check icon |

## 4. BUTTON / FUNCTIONALITY REGISTER (every control in the visual contract)

Columns: label exactly as in the mock · icon · enabled/disabled · click behavior · resulting state
change · permission · receipt written · undo behavior.

### 4.1 Tool-sheet (screen tools)

| Label | Icon | States | Click behavior → state change | Permission | Receipt | Undo |
|---|---|---|---|---|---|---|
| `Start` | `start` | enabled for stopped/idle targets (Admin/Operator); hidden (never disabled) Analyst/Viewer; disabled in `degraded` | Starts the selected target (warm pool/warehouse); state pill → `RUNNING`; cost/hour begins accruing in attribution | `write:compute` | `compute.started` (before/after state) | `Undo = Terminate` (new receipt) |
| `Terminate` | `stop_circle` | enabled for running targets; typed confirm for the final step | Stops the target; state → `TERMINATED`; attached workflows (e.g. 19) surface a `stale` dependency warning | `write:compute` | `compute.terminated` (before/after, attached-to list) | `Undo = Start` (new receipt; data on warm pools preserved per pool policy `[inferred]`) |
| `Clone` | `content_copy` | enabled on any target row selection | Creates a copy (name `-copy`, same autoscale bounds, no attachments); the clone starts `stopped` | `write:compute` | `compute.cloned` (source id) | `Undo = delete clone` (new receipt) |
| `Autoscale policy` | `tune` | enabled Admin/Operator; agent sees only its proposal draft | Opens the autoscale form (§5): min/max workers; applying writes before/after and warns on heavy-job impact (mock: `+3 min en jobs pesados`) | `write:compute` (human-apply) | `compute.autoscale_applied` | `Undo = restore previous policy` (new receipt) |
| `Cost attribution` | `payments` | enabled (opens the panel) | Opens cost attribution (§5 filters: tenant · purpose · window) linked to the tenant budget (12); feed failure → `unavailable`, never a fabricated total | `read:cost` | read-only | n/a |
| sheet collapse | `keyboard_arrow_down` | always enabled | Collapses the tool-sheet to its handle | any | none | n/a |

### 4.2 Compute target rows + sandboxes card

| Label | Icon | States | Click behavior → state change | Permission | Receipt | Undo |
|---|---|---|---|---|---|---|
| `Terminate` (wh-sql-01 row) | `stop_circle` | enabled when `RUNNING` | Terminates the SQL warehouse after typed confirm; KPI `compute targets` recomputes | `write:compute` | `compute.terminated` | `Undo = Start` |
| `Terminate` (wh-etl-02 row) | `stop_circle` | enabled when `RUNNING`/`IDLE-HIGH` | Terminates the job warehouse; the pending idle-terminate proposal auto-closes as `moot` with a receipt note | `write:compute` | `compute.terminated` (+ proposal closure note) | `Undo = Start` |
| `Start` (pool jobs-s row) | `start` | enabled when `IDLE`/stopped | Warms the pool to its warm-floor (mock: warm 2 · max 10) | `write:compute` | `compute.started` | `Undo = Terminate` |
| `Kill` (sandbox explorador-01 row) | `block` | **human-only** (Admin/Operator); never an agent affordance; typed confirm | Immediately ends the sandbox; lease record closes early; in-flight tool calls abort fail-closed; quota slot frees (2/4 → 1/4) | `write:runtime` (human) | `runtime.killed` (reason + lease diff) | no undo — a new runtime must be requested (by anyone with the right), never resurrected |
| policy rows (policy/quota/secrets/kill switch) | — | read-only | Render the standing policy; the `secrets` row is informational and cannot reveal values (masked, `09` N-11) | any | none | n/a |

### 4.3 Inspector (proposals)

| Label | Icon | States | Click behavior → state change | Permission | Receipt | Undo |
|---|---|---|---|---|---|---|
| `Colapsar inspector` | `chevron_right` | always enabled | Collapses/restores the detail panel | any | none | n/a |
| `Apply` (proposal: idle-terminate 30 min) | `task_alt` | **hidden** when actor == requester (REJECT-SELF); disabled in `degraded` | Applies the idle-terminate policy (threshold 30 min); proposal `PENDING` → `APPLIED`; saving estimate kept as provenance, not as a promise | human Admin not the requester | `policy.applied` (proposal id + before/after) | `Undo = restore policy` (mock: `undo = restaurar política`) |
| `Apply` (proposal: max-workers 8 → 4) | `task_alt` | as above | Applies the worker cap; heavy-job impact note stays visible on the policy row | human Admin not the requester | `policy.applied` | `Undo = restore policy` |
| `Reject` (proposal) | `close` | enabled for deciders; hidden for the requesting agent | Marks proposal `REJECTED` with reason; drafts are never deleted silently | human Admin/Operator | `policy.rejected` | `Undo = re-open draft` (new receipt) |
| Receipt strip (`RECEIPT propuesta`) | — | enabled | Deep-links the receipt (15); strip states `REJECT-SELF · la política la aplicas tú o un admin` | `read:receipts` | read-only | n/a |

### 4.4 Inbox overlay + shell chrome + agent dock

| Label | Icon | States | Click behavior → state change | Permission | Receipt | Undo |
|---|---|---|---|---|---|---|
| `Approve` (Grant request · 9 → 12 tools) | `task_alt` | **hidden** when actor == requester (REJECT-SELF, AC-AG-003); disabled in `degraded` | Grants the requested tool set to the sandbox principal with expiry (mock: `expira 2026-12-31`); grant recorded; the *runtime* still requires its own request/approval | human Admin **not** the requester | `grant.approved` (+ `audit_id`) | `Undo = revoke grant` (new receipt) |
| `Reject` (Grant request) | `close` | enabled for deciders | Denies the grant with reason; the sandbox stays at 9/12 tools | human Admin/Operator | `grant.rejected` | `Undo = re-open draft` |
| `Approve` (Invitation item) | `task_alt` | as above (REJECT-SELF) | Approves the agent-drafted invitation (users flow, `17`) | human Admin | `approval.decided` | `Undo = revoke invite` |
| `Reject` (Invitation item) | `close` | enabled for deciders | Rejects the invitation draft | human Admin | `approval.rejected` | `Undo = re-open draft` |
| `Open` (Mention item) | `open_in_new` | always enabled | Deep-links the comment thread (orders thread 1000-1099 per mock); no mutation | any | none | n/a |
| Inbox minimize / close | `remove` / `close` | always enabled | Minimizes to the bell / closes; focus returns to the bell | any | none | n/a |
| `Menú` | `menu` | always enabled | Toggles the sidebar | any | none | n/a |
| `Inspector` (topbar toggle) | `view_sidebar` | always enabled | Toggles the detail panel | any | none | n/a |
| `Agente` | `forum` | always enabled | Opens the agent chat overlay (§4.5) | any (tool actions grant-gated) | per action | per action |
| Inbox (bell) | `notifications` | always enabled; badge = unread needs-you | Opens the Inbox overlay | any | none | n/a |
| userchip `María Ruiz · Admin · acme-prod` | `expand_more` | always enabled | Account menu (16) + tenant switcher; rebinds `X-Tenant-ID` | any | `tenant.switched` | n/a |
| `Colapsar menú` | `chevron_left` | always enabled | Collapses the sidebar from the brand row | any | none | n/a |
| `Assistant` (FAB) | `auto_awesome` | always enabled | Opens the agent chat overlay | any | per action | per action |
| chat minimize / maximize / close | `remove` / `open_in_full` / `close` | always enabled | Chat window controls | any | none | n/a |
| send (composer) | `arrow_upward` | enabled with non-empty text; `Cmd+Enter` equivalent | Sends the prompt; agent replies with granted tools; each tool call renders transcript + receipt | tool calls require grants | `agent.message` + tool receipts | tool-level undo per tool contract |
| `Freeze all` (launcher of `01`'s ONE freeze command id, O-01; command palette + Mission Control parity) | `pause_circle` | **human-only**; typed confirm (`FREEZE <tenant-id>` — the one phrase, G-01); never one-stroke | Freezes every agent/session of the tenant in seconds: sandboxes paused, grants held, in-flight writes land receipts marked `frozen-before`/`frozen-after` (fail-closed); reversible by `Lift freeze` | **tenant admin** (G-16 freeze authority — canonical role per `17`, O-20) | `freeze.applied` / `freeze.lifted` | `Lift freeze` (reversible by design, `01`) |

### 4.5 Agent dock behavior (both overlays)

The agent reads the same inbox (`voyant.inbox.list` — `[unverified] · pinned at implementation`) and
drives the same tools via J4 within grants. Its transcript (mock: `voyant.compute.usage`) renders
usage facts and a proposal — never an applied policy. The reply names the honest limit verbatim in
kind: "Apagar o topar es solo humano — te dejo el borrador." VOY-UIUX-D-02: agent reasoning labels
are lane labels; LLM-dependent text reads "LLM (configurable, System Settings)" — never a model name.

## 5. Forms & validation

**Autoscale policy form:** `target` (select) · `min_workers` (int, 0–64) · `max_workers` (int,
min ≤ max ≤ 64; mock `2 → 8`, proposal `8 → 4`) · `reason` (text, required on decrease) · impact
preview computed from attached workflows (mock: `+3 min en jobs pesados`) `[inferred]` — preview
math pinned at implementation.
**Idle-terminate policy form (proposal-first):** `target` or `scope: tenant` · `idle_minutes`
(mock proposal 30; KPI card shows 30 min) · `estimated_saving` (agent-supplied estimate, rendered as
estimate with provenance — never as a promise) · `apply` is the human decision (§4.3).
**Runtime request form (agent lane parity):** `purpose` (extract · query · agent) · `lease` (fixed
**2 h**, non-extendable by the agent) · `tools[]` (subset of granted set — request cannot exceed the
agent's catalog; mock state `9/12`) · `network` (isolated, non-editable) · `secrets` (**absent** — the
field does not exist for agents; credential binding is human-only, `09 §6`).
**Cost attribution panel:** filters `tenant` · `purpose` (extract/query/agent) · `window`
(today/7d/MTD); each row renders USD + share; totals sum only verified feeds — a failed feed renders
`unavailable` with last-success timestamp (N-02). **Clone dialog:** `new_name` (default
`<target>-copy`), attachments excluded (stated). **Kill/Freeze dialogs:** typed confirmation phrase is
shown, not guessed (`FREEZE <tenant-id>` parity `01`).

## 6. State matrix (all nine states, per `09 §8`)

| State | Rendering rule |
|---|---|
| **empty** | New tenant, zero targets: editorial voice (`display` italic): "No compute yet — start a pool or let the agent propose one." + `Start` + one agent proposal suggestion (never auto-applied). Cost card renders zeros with a `no data` note, not fabricated spend. |
| **loading** | Skeleton rows/bars (`surface` + `tint` shimmer) + `aria-live="polite"`; quota meter renders neutral, never a fake percentage |
| **partial** | A failed cost feed renders its row `unavailable` + last-success timestamp; remaining rows still render; KPI strip never blanks entirely |
| **error** | Service errors render reason + request id + retry; quota-denied requests render the denial reason (e.g. `quota 2/4 exceeded`) as text |
| **permission-denied** | Hard denial card: reason (`write:compute` / tenant binding), request id, "no data shown" — never an empty list; JWT↔`X-Tenant-ID` mismatch → 403 card citing `tenant-binding` |
| **stale** | Idle/cost values older than the freshness window carry a `stale` badge with capture time; terminated targets leave `attached-to` warnings marked `stale` |
| **unknown** | Feed verdict `unknown` renders `unknown` with the source named; lease countdown without a verified clock source renders `lease bound (2h) · countdown [unverified]` — never an invented tick |
| **optimistic** | Local echo limited to form text; a started/killed target shows `PENDING` until the service verdict — no optimistic RUNNING/TERMINATED rows (N-02) |
| **complete** | All feeds current: targets, sandboxes (lease, quota 2/4, tools 9/12), cost and proposals render normally; every applied change shows its receipt + undo state |

## 7. Keyboard & focus

| Key | Action |
|---|---|
| `Cmd+K` | Command palette (global; includes `Freeze all agents`, deep-links 12 budgets, 15 receipts) |
| `Cmd+Enter` | Submit the focused form / send agent composer |
| `/` | Focus the targets filter or agent composer (whichever is on screen) |
| `S` / `T` / `C` | `Start` / `Terminate` / `Clone` on the selected target |
| `P` | Open `Autoscale policy` |
| `K` | `Kill` the selected sandbox (typed confirm follows) |
| `G` then `R` / `G` then `B` | Go to agent Runtimes card / Budget link (12) |
| `↑` / `↓` | Move between target rows / proposal rows / inbox items |
| `A` / `X` (on a proposal) | Apply / Reject — **absent when REJECT-SELF applies** (`17` parity) |
| `Esc` | Close overlay / collapse inspector / cancel typed confirm |
| `?` | Keyboard map overlay |

Focus order: A → B → C → E → F → G → I (tool-sheet) → H (inbox) → J (agent) → D (inspector last,
shell law `00`). Focus ring always visible (2.4.7). Destructive actions (`Terminate`, `Kill`,
`Freeze all`) always route through typed confirmation — never one-stroke (`04` parity).

## 8. Permission & tenant matrix

| Action | Admin | Operator | Analyst | Viewer | Service-account |
|---|---|---|---|---|---|
| View targets, sandboxes, cost | ✔ | ✔ | ✔ (own tenant) | ✔ masked | ✔ if `read:*` + permitted tool |
| Start / Terminate / Clone target | ✔ | ✔ | ✖ | ✖ | ✖ (may request) |
| Apply autoscale policy | ✔ | ✔ | ✖ | ✖ | ✖ (may propose) |
| Apply idle-terminate proposal | ✔ **if not the requester** (REJECT-SELF) | ✔ same rule | ✖ | ✖ | ✖ **never** (AC-AG-003) |
| Kill sandbox | ✔ | ✔ | ✖ | ✖ | ✖ never (self-kill denied; human kills) |
| `Freeze all` / `Lift freeze` | ✔ **tenant admin** (G-16; typed confirm `FREEZE <tenant-id>`) | ✖ | ✖ | ✖ | ✖ never |
| Request runtime / tools (draft) | ✔ | ✔ | ✖ | ✖ | ✔ via granted tools — request only |
| Grant tools (approve request) | ✔ **if not the requester** | ✖ | ✖ | ✖ | ✖ never |
| Bind credentials/secret | **human-only** (`09 §6`) | ✖ | ✖ | ✖ | ✖ never sees secrets |
| Set cost-cap / budget link | ✔ (12) | ✔ (own missions) | ✖ | ✖ | ✖ (may not silence alarms, `12`) |
| Extend own lease | **nobody via agent lane** — new request required | — | — | — | ✖ never |

Tenant rule: every route tenant-scoped (`X-Tenant-ID` ↔ JWT; mismatch 403). Cross-tenant target or
sandbox ids → 404/403, never a leak. Row actions a principal may not perform are **hidden, never
disabled** (no affordance leakage, `03 §1`).

## 9. AGENT CONTRACT (this screen)

- **Tools invocable here (all names `[unverified] · pinned at implementation` from
  `GET /mcp-gateway/tools/list`):** `voyant.compute.usage` (name shown in the mock transcript),
  `voyant.runtime.request`, `voyant.compute.proposal.draft`, `voyant.inbox.list`,
  `voyant.receipts.get`. Unpermitted tools are **invisible** (fail-closed, `09 §1`). Grant plumbing
  is `execute:tool:<name>`, tenant-bound, time-bound — the same registry as 07/12 ("9 → 12 tools"
  is a grant-set change, not a new identity).
- **Grant model — REQUEST, NEVER SELF-GRANT:** the agent may submit a runtime request and a tool-set
  request; grant, lease, quota and topology are decided by humans (or by policy, never by the agent).
  A sandbox is ephemeral and lease-bound (2 h, non-extendable by the agent), network-isolated, and
  runs only the tools of its current grant (e.g. 9/12).
- **Approval-required:** every runtime request, every tool-set expansion, every autoscale /
  idle-terminate proposal, every cost-cap-adjacent action. REJECT-SELF: the agent never approves its
  own request — enforced twice (affordance hidden incl. keyboard shortcut + service DENY fail-closed
  with denial receipt; `17` AC-17-003, `09` AC-AG-003).
- **Forbidden moves:** never mount/see/echo secrets (credential binding is human-only and the
  surface does not exist for agents — `09 §6`); never terminate/kill anything (including itself);
  never edit autoscale/topology; never set or silence cost-caps/budget alarms (`12`); never extend
  its own lease or raise its own quota; never render an unpermitted tool; DENY is terminal per call.
- **Receipts:** every gateway invocation returns `audit_id`; runtime grants/kills, policy
  applies/reverts and freeze events all write receipts to the shared ledger (15); undo is always a
  new receipt (e.g. `undo = restaurar política`).
- **Provenance + VOY-UIUX-D-02:** proposals render lane + actor (`agent-drafted`, REJECT-SELF note);
  LLM-dependent labels read "LLM (configurable, System Settings)". Where quality evidence appears
  (CRUCIBLE runs vs `AgentEvaluation`), the two evaluation systems stay labeled distinctly
  (`08` AC-08-008) — never merged into one score.

## 10. API bindings + GAP REGISTER (do NOT invent verified endpoints)

Verified against mounted routers, inventory 2026-12-15:

| Mount | Verified routes | Status | Used by |
|---|---|---|---|
| `/governance` (`apps/governance/api.py`) | GET `/quotas/tiers` `/quotas/usage` `/quotas/limits`; POST `/quotas/set-tier` | `live` — tiers cover **jobs/day, artifacts GB, sources (workflows), concurrent jobs** | Quota lines (`cuota 2/4` `[inferred]` binding), budget linkage |
| `/admin/governance` | GET `/quotas` `/policies` `/contracts` | `live` | Inspector budget %, policy trace |
| `/alerting` | `POST|GET /rules`, `GET /notifications`, `POST /notifications/{id}/acknowledge` | `live` — budget alarms ride it but **block nothing** (by design: alarm-only ≠ enforcement); the blocking half of `12` gap G9 is **live since 2026-12-16** at dispatch (`apps/agent_ops/limits_gate.py::evaluate_limits`) | Cost alarm notes |
| `/v1/auth` | `GET /me` (identity/role), `POST /token` (client credentials = agent/service principals) | `live` (`13 §10`) | Role gate, REJECT-SELF actor comparison |
| Compute/pricing API · autoscale API · sandbox runtime API · lease/clock API · cost-attribution API | — | **`[unverified] · pinned at implementation`** — no verified route exists | Targets list, USD/h, sandboxes, lease countdown, cost rows |

**Gap register (honest, per inventory 2026-12-15):**
- **No compute control plane verified:** warehouse/pool lifecycle, autoscale and pricing have no
  mounted routes. Every target row, USD/h figure and policy application is `spec-only · gap` over a
  designed-forward contract; values in the mock are illustrative, and live values must render only
  from a verified feed or `unavailable` (AC-20-004/011).
- **No LLM-spend quota (12, gap G9 — enforcement half RESOLVED 2026-12-16, PLAN-M3-03):** quota
  tiers cover jobs/storage/workflows/concurrent jobs only (unchanged); budget alarms are UI-spec and
  block nothing — **alarms are non-enforcing by design**, and the blocking half now exists: over-budget
  /over-rate/over-guardrail dispatches are DENY'd fail-closed with a DENIAL receipt by
  `apps/agent_ops/limits_gate.py::evaluate_limits` (tests `tests/agent_ops/test_limits_gate.py`,
  `tests/mcp_tools/test_gateway_limits.py`). The budget link (region G / inspector) renders the
  *quota* truth it has; the spend-*aggregation* part stays `spec-only · gap` (G8) — never
  "protected".
- **Sandboxes are RFP target:** the verified product has no sandbox/lease runtime. `10-FLOWS.md` J4
  is titled "Connector minting"; the J4 label on the mock's sandboxes is `[unverified]` (label
  overload) — this file defines the sandbox semantics as the RFP contract (lease 2h, isolation,
  tools-per-grant, quota 2/4, secrets never mounted) and marks enforcement `spec-only · gap`.
- **Freeze-all is `spec-only` orchestration (`01`):** the typed-confirmation contract
  (`FREEZE <tenant-id>`, reversible `Lift freeze`) is designed; execution wiring is pinned at
  implementation.
- **Quota rendering:** "cuota 2/4" maps to the verified concurrent-jobs tier semantics
  `[inferred]`; the exact counter binding is pinned at implementation.
- **No user-directory API verified** (Keycloak-side, `13 §10`): grant-request subjects render from
  the verified `/v1/auth` identity reads + role registry (`17`), never a fabricated directory.
- **Cost math:** per-purpose attribution (extract/query/agent) is composed client-side from verified
  usage feeds `[inferred]`; aggregation formula pinned at implementation; feed failure → `unavailable`.

## 11. Benchmark traceability (`research/leading-systems-benchmark.md`) + why-we-differ

| Requirement ID | Screen surface | Benchmark anchor | Why we differ |
|---|---|---|---|
| VOY-20-001 | Compute targets list (warehouses · pools · sandboxes) | §2.1 "SQL warehouses + query federation" + "Serverless compute" (partial) — CLONE | Every row carries honest state and cost/hour or `unavailable`; sandboxes are labeled as the RFP gap they are |
| VOY-20-002 | Autoscale min/max + proposal | §2.1 "Budgets & cluster policies" (partial; enforcement = fail-closed spec — **enforcement live 2026-12-16**, PLAN-M3-03: budget policy blocks at dispatch via `apps/agent_ops/limits_gate.py`) — CLONE+AGENTIC | Agent proposes with estimated impact; humans apply; change is receipted with undo |
| VOY-20-003 | Idle-terminate proposals | §2.1 Budgets/cluster policies — CLONE+AGENTIC | Proposal-first with REJECT-SELF visible as policy trace before the decision |
| VOY-20-004 | Cost/hour + attribution → budgets | §2.1 "System tables (audit · billing · lineage)" + "Budgets" (partial) — CLONE | Attribution by tenant+purpose feeds the receipts ledger; unverified feeds say `unavailable` |
| VOY-20-005/006 | Sandboxes: lease 2h · isolated · 9/12 tools · quota 2/4 | §2.1 "Serverless compute" (compute abstraction unpinned) — EXCEED (governance) | Ephemeral, lease-bound, tool-scoped, secret-free sandboxes with hard concurrency quota — a governed runtime, not raw elasticity |
| VOY-20-007 | Kill + Freeze-all | `01` typed-confirmation kill switch (ONE command id, launcher here) — EXCEED | Seconds-fast, reversible, typed-confirmed, fully receipted (`frozen-before`/`frozen-after`); authority = tenant admin (G-16) |
| VOY-20-008/009 | Request-never-self-grant; secrets human-only | §4 "Self-approval ban for agents" + §0 dual-drive law — EXCEED | Double-enforced REJECT-SELF; secret *absence* is a rendered guarantee ("nunca montados") |
| VOY-20-011 | KPI strip | §5 Grafana/Datadog RED tiles — CLONE | Tiles fail honest (`unavailable`) and never fabricate |
| VOY-20-012 | Provenance labels | §0 law | LLM-agnostic labels (VOY-UIUX-D-02) — no model branding anywhere |
| VOY-20-002/003 | Autoscale + idle-terminate proposals with undo | `08-PALANTIR-BENCHMARK` §8 #3 action types spine + undo — CLONE+AGENTIC | Proposal → human apply → receipt → undo as restore-policy; the agent never applies its own action |
| VOY-20-008 | Grant request 9 → 12 tools in the inbox | `08-PALANTIR-BENCHMARK` §8 #15 access grants + Approvals inbox — CLONE+AGENTIC | Grant approval rides the shared dual-drive inbox with REJECT-SELF; the runtime still requires its own request |

**Where we exceed:** no benchmark system renders its own missing runtime honestly while specifying
the governed target contract, or makes "the agent never grants itself" a *visible* policy verdict.

## 12. Flows — `VOY-DESIGN-10` J4 dual-drive (agent lane AND human lane at parity) + Mermaid

**Complete action flowchart — all module actions (§4 register):**

```mermaid
flowchart TD
  E1[Entry - tool-sheet I] --> CR[Compute and Runtime screen]
  E2[Entry - targets rows E] --> CR
  E3[Entry - inbox bell overlay H] --> CR
  E4[Entry - agent chat overlay J] --> CR
  CR --> ST[Start target]
  ST --> LV{Service verdict}
  LV -->|pending| PN[Row shows PENDING - never optimistic]
  LV -->|running| RC[Receipt - actor + lane + before/after + undo handle]
  CR --> TQ[Terminate target]
  TQ --> TC{Typed confirm + attached-to preview}
  TC -->|cancel| CR
  TC -->|confirm| TD[Terminated - stale dependency warning]
  TD --> RC
  CR --> CL[Clone target]
  CL --> CL2[Clone starts stopped - attachments excluded]
  CL2 --> RC
  CR --> AS[Autoscale policy tool]
  AS --> ASF[Form - min and max workers + impact preview]
  ASF --> ASV{Human apply path}
  ASV -->|agent path| PR[Proposal - pending-approval]
  PR --> RS{Actor == requester}
  RS -->|yes| HD[Approve hidden - REJECT-SELF]
  RS -->|no| DG{Human decision}
  DG -->|Apply| AP[Policy applied]
  DG -->|Amend| PR
  DG -->|Reject| RJ[Policy rejected receipt - draft kept]
  ASV -->|human apply| AP
  AP --> RC
  CR --> CA[Cost attribution tool]
  CA --> CAV{Verified cost feed}
  CAV -->|fail| UN[unavailable + last-success timestamp]
  CAV -->|ok| CAR[Rows tenant + purpose - budget link 12]
  CAR --> RC
  CR --> KL[Kill sandbox - human-only]
  KL --> KC{Typed confirm}
  KC -->|cancel| CR
  KC -->|confirm| KD[Lease closed early - quota frees - in-flight aborts fail-closed]
  KD --> RC
  AR[Agent runtime request] --> QC{Quota check 2/4}
  QC -->|exceed| QD[DENY fail-closed - runtime.quota_denied]
  QD --> RC
  QC -->|ok| IN[INBOX needs-you - grant request 9 to 12 tools]
  IN --> RS
  AG[Agent proposal draft] --> IN
  AG -.-> SW[Secret field ABSENT - credential binding human-only]
  CR --> FZ[Freeze all - launcher of 01 cmd id - human-only]
  FZ --> FC{Typed confirm FREEZE tenant-id}
  FC -->|cancel| CR
  FC -->|confirm| FR[Frozen in seconds - reversible Lift freeze]
  FR --> RC
  CR --> LF[Lift freeze]
  LF --> RC
  RC --> L[Shared ledger - screen 15]
  CR -.-> DP[Degraded policy store - Start Terminate Clone Apply Kill disabled]
  CR -.-> TN[JWT vs X-Tenant-ID mismatch - hard 403 card]
```

```mermaid
sequenceDiagram
  autonumber
  actor AG as Agent (granted tools)
  participant UI as Screen 20
  participant GW as MCP gateway
  participant HU as Human (Admin)
  participant RT as Runtime plane (spec-only · gap)
  participant LED as Receipts ledger (15)
  AG->>GW: voyant.runtime.request (purpose: agent · lease 2h · tools 9/12)
  GW-->>AG: audit_id (receipt: request)
  Note over GW: quota check 2/4 · network isolated · secrets field ABSENT (09 §6)
  AG->>UI: request → INBOX needs-you (pending-approval)
  Note over AG,HU: REJECT-SELF: Approve hidden for the requester (AC-AG-003)
  HU->>UI: Approve (human decision — not the requester)
  UI->>RT: provision sandbox (ephemeral · lease-bound 2h)
  RT-->>UI: sandbox id + lease record (countdown [unverified] until clock source pinned)
  UI->>LED: runtime.granted (actor+lane, before/after)
  AG->>GW: voyant.compute.usage (reads own usage/cost)
  AG->>UI: proposal: idle-terminate 30 min · max-workers 8 → 4 (pending-approval)
  HU->>UI: Apply / Reject (human-only)
  UI->>LED: policy.applied / policy.rejected (undo = restore policy)
```

```mermaid
sequenceDiagram
  autonumber
  actor HU as Human (Admin/Operator)
  participant UI as Screen 20
  participant RT as Runtime plane (spec-only · gap)
  participant BUD as Budgets (12)
  participant LED as Receipts ledger (15)
  HU->>UI: Start (pool jobs-s) / Terminate (wh-etl-02) — same artifact schema as agent drafts
  UI->>RT: lifecycle call (typed confirm for Terminate)
  UI->>LED: compute.started / compute.terminated (before/after)
  HU->>UI: Autoscale policy (min/max workers) — human-apply
  UI->>LED: compute.autoscale_applied (undo = restore previous policy)
  HU->>UI: Cost attribution → tenant + purpose (extract/query/agent)
  UI->>BUD: budget link (quota truth live · spend enforcement gap G9)
  UI-->>HU: cost rows or unavailable (N-02 — never fabricated)
  HU->>UI: Kill sandbox explorador-01 (typed confirm) — human-only
  UI->>RT: end lease early (quota slot frees 2/4 → 1/4)
  UI->>LED: runtime.killed (reason + lease diff)
  HU->>UI: Freeze all (typed: FREEZE acme-prod) — seconds · reversible
  UI->>LED: freeze.applied (frozen-before / frozen-after receipts)
```

- The flowchart above is the **complete action map** of the module: every §4 tool-sheet/row/inspector/
  inbox action (Start, Terminate, Clone, Autoscale policy, Cost attribution, Kill, Apply/Reject,
  grant Approve/Reject, Freeze all, Lift freeze), the human-only gates (terminate, topology,
  cost-caps, kill, freeze, credential binding), the fail-closed branches (quota, REJECT-SELF,
  degraded, tenant binding) and every receipt write.
- Parity rule: both lanes produce identical artifact schemas (runtime request, policy proposal) and
  identical receipt shapes (AC-20-008); the asymmetry is the human-only power set (grant, terminate,
  topology, cost-caps, freeze) and the double-enforced REJECT-SELF guard.
- Honest edges: every `provision → running` and `lease countdown` edge is `spec-only · gap` until the
  runtime plane exists (§10); cost edges render `unavailable` on feed failure. J1/J8 coupling: spend
  and freezes surface in Mission Control (01) and the audit trail (09); quality evidence keeps the
  two evaluation systems labeled distinctly (`08` AC-08-008).

## 13. Accessibility (WCAG 2.2 AA · EN 301 549)

- Focus ring always visible (2.4.7); §7 order is the tab order; dialogs `role="dialog"`
  `aria-modal="true"` + focus trap + `Esc` (shipped pattern); typed-confirmation inputs receive
  focus on open (`04` parity).
- Color never the only signal (1.4.1): state pills = icon + label + text (`RUNNING`/`IDLE-HIGH`/
  `IDLE`/`PENDING`/`TERMINATED`); cost bars carry numeric text beside every bar (never gauge-only);
  gap labels = icon + text.
- Contrast: `body` on `surface` ≥4.5:1; large/UI text ≥3:1 (1.4.3/1.4.11); `mono` values use the same
  contrast floor.
- Live regions: quota/kills/freeze announce via `aria-live="polite"`; denial, degraded and freeze
  banners use `role="alert"` (4.1.3).
- Tables/lists `role="table"`/ordered lists with `aria-label`; inspector key-values are definition
  pairs; the policy card's standing rules are readable text, not badges only.
- Motion: reduced-motion honored (2.3.3/2.2.2); targets ≥24×24 CSS px (2.5.8); destructive confirms
  show the exact phrase to type, never guessed.
- i18n: ES-EC/EN strings; long target names truncate with full value on focus (`title` +
  `aria-label`); German-length labels wrap, never clip (SR-05 parity `07`).
- EN 301 549: clauses 9.1 (web) aligned via WCAG 2.2 AA above; 4.2 documentation cites this file;
  11.3.2 preserved (no audio-only content on this screen).

## 14. Telemetry + acceptance criteria

Telemetry (to `/alerting` + audit): `compute.target.started`, `compute.target.terminated`,
`compute.target.cloned`, `compute.autoscale_applied`, `compute.policy_proposed`,
`compute.policy_applied`, `compute.policy_rejected`, `runtime.requested`, `runtime.granted`,
`runtime.denied`, `runtime.killed`, `runtime.lease_expired`, `runtime.quota_denied`,
`freeze.applied`, `freeze.lifted`, `cost.attribution_viewed`, `cost.feed_unavailable`. Every event
carries tenant, actor (user/agent principal), lane (human/agent) and `audit_id` for agent events. No
model names in telemetry labels (VOY-UIUX-D-02).

| AC | Statement |
|---|---|
| AC-20-001 | The targets list renders kind (SQL warehouse · job warehouse · warm pool · agent sandbox), state (icon + label + text), workers/autoscale, idle/uptime and cost/hour — or `unavailable` when the feed fails. |
| AC-20-002 | Autoscale min/max workers are visible per target and changeable only by human apply; agent input renders as a proposal with estimated impact, never as an applied change. |
| AC-20-003 | An idle-terminate proposal (threshold, estimated saving, impact) stays `pending-approval` until a human applies it; the Approve affordance is hidden for the requesting principal (REJECT-SELF). |
| AC-20-004 | Cost/hour and attribution render per tenant and purpose (extract · query · agent) and link to the tenant budget (12); unverified feeds render `unavailable` with last-success timestamp — never fabricated totals (N-02). |
| AC-20-005 | Every agent runtime renders its constraints verbatim: ephemeral, lease-bound (2 h), network-isolated, tools per grant (9/12 shown as `9/12`), and "secrets never mounted" — with no secret field or value anywhere in the UI or agent context (`09 §6`). |
| AC-20-006 | The concurrent sandbox quota renders `2 / 4` per tenant from the verified quota feed; a request over quota is denied fail-closed with reason (`runtime.quota_denied`) and no optimistic row. |
| AC-20-007 | `Kill` and `Freeze all` are human-only with typed confirmation (`FREEZE <tenant-id>`), complete in seconds, reversible (`Lift freeze`), and write `frozen-before`/`frozen-after`-style receipts; no agent affordance exists for either. |
| AC-20-008 | The agent can only *request* a runtime/tool set; grant, terminate, topology and cost-cap changes execute only from the human lane, and every request renders `pending-approval` with lane provenance (VOY-UIUX-D-01). |
| AC-20-009 | Credential binding is human-only: no agent-facing surface (UI, transcript, tool payload) ever contains a secret or a mount affordance; masked regions show indicators, never values (N-11). |
| AC-20-010 | JWT↔`X-Tenant-ID` mismatch renders the hard 403 card; policy-store outage renders the fail-closed banner disabling `Start`, `Terminate`, `Clone`, `Apply` and `Kill` with no optimistic rows. |
| AC-20-011 | KPI tiles (compute targets · running agents · USD/day · idle-terminate) are computed only from verified feeds; a failed feed renders `unavailable` — never fabricated numbers. |
| AC-20-012 | No surface (UI, transcript, telemetry) carries a model-branding string; LLM-dependent labels read "LLM (configurable, System Settings)" (VOY-UIUX-D-02). |
| AC-20-013 | Every mutating action (start, terminate, clone, policy apply/reject, grant, kill, freeze, lift-freeze) writes exactly one receipt with actor, lane, before/after and undo handle; undo is a new receipt (e.g. `undo = restaurar política`). |
| AC-20-014 | Sandbox quota, lease semantics and grant counts render from verified sources only; where a source is unverified the value carries `[unverified]` or `spec-only · gap` and never simulates a live counter. |
| AC-20-015 | Compute is per-principal isolated (each user / service-account / agent on its own isolated engine) and each agent's compute spend is attributed and capped separately (agent cost isolation, MotherDuck adoption); the isolation state renders per principal — a shared engine renders `unavailable`, never a simulated isolation claim. |
| AC-20-016 | The cost/storage surface renders storage-lifecycle byte categories (active · historical · retained-for-clone · failsafe-style) as distinct byte figures instead of one opaque total; an uncategorized source renders `unavailable` per N-02. |
