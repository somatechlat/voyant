# VOY-UIUX-F-06C — Web Agent Workspace (natural-language → auditable workflow → human approval → run)

**Compliance:** ISO/IEC/IEEE 29148:2018 · ISO 9241-11 · ISO 9241-210 · ISO/IEC 25010:2023 · WCAG 2.2 AA
**Status:** Screen specification of record (forward screen — UI `spec-only`). Flagship **DUAL-DRIVE**
screen of the Web Data suite. Honesty markers used throughout: `live` / `partial` /
`spec-only · gap` / `[inferred]` / `[unverified]`, bound to the code inventory of 2026-12-15. The
natural-language lane is real but **split across two engines** (§1.1) and there is **no autonomous
browser-driving agent** today — every draft ends in a human decision.
**ID scheme:** screens `VOY-UIUX-F-06C-<nn>`; acceptance `AC-06C-<nnn>`.
**Visual contract:** `docs/design/mockups/06c-scraper-web-agent.html` (token-locked mockup
presented for approval before build).
**Parent docs:** `screens/06-scraper.md` (§5 forms, §9–§10 API spine, J4 flow) ·
`09-AGENTIC-ADMIN.md` (approval model, AC-AG-003 REJECT-SELF) · `10-FLOWS.md` (J4 extended here) ·
`research/leading-systems-benchmark.md` (§0 dual-drive law, §1 Octoparse NL authoring, §2.1–§2.2
Databricks peer class) · `08-PALANTIR-BENCHMARK.md` (§8 must-clone #3/#12/#14) ·
`research/dashboard-ux-best-practices.md` (§1 canvas-center layout).
**Tokens:** `docs/design/tokens/voyant-tokens.json` referenced **by name only** — raw hex is a gate
violation.

---

## 1. Purpose + user stories

The Web Agent Workspace turns a **task statement into an auditable workflow**: the agent drafts a
numbered plan and typed steps, a CHECKS panel proves what will happen, and a **human decides**
(approve & run / amend / reject) before anything executes. Where a schedule would run unattended or
credentials are needed, the approval gate and human-only secret binding apply (J4). Every draft
carries **plan provenance** — which engine produced it — and every run ends in receipts.

- **US-06C-A** *Business user:* "As a user, I describe the outcome ('track competitor prices on
  these three pages weekly') and I get a numbered plan with selectors I can read — I approve only
  what I understand."
- **US-06C-B** *Data engineer:* "As an engineer, I amend the proposed workflow's typed steps
  (selectors, pagination bounds) in the diff editor and re-run CHECKS before approving."
- **US-06C-C** *Agent (operator role):* "As an agent with granted tools, I draft the plan and
  workflow via the intent engine or the deterministic generator, and I submit — I never approve my
  own request."
- **US-06C-D** *Operator:* "As an operator, I bind the login credentials myself (human-only) and
  register the schedule after approval — and I see the scheduler gap (`19`, O-23) honestly today."
- **US-06C-E** *Auditor:* "As an auditor, I read the evidence panel: draft diff, matched templates,
  provenance lane, checks, decision actor, and the run receipts."

### 1.1 DUAL-DRIVE (VOY-UIUX-D-01) — agent lane / human lane / meeting points

| Lane | Surface on this screen | Powers | Limits |
|---|---|---|---|
| Agent-driven | Task intake + agent PLAN + proposed workflow + CHECKS pre-computation, via two real engines: (a) **intent engine** — `POST /v1/intent/query` / `POST /v1/intent/execute` with `IntentType.SCRAPER` (LLM-planned, fail-closed JSON; the model is **LLM (configurable, System Settings)** — VOY-UIUX-D-02) — `live`; (b) **deterministic generator/matcher** — `voyant.scraper.ai.generate` / `voyant.scraper.ai.match` (**deterministic keyword scoring, zero LLM**) — `live` | drafts plan, typed steps, schedule/export config; executes only after human approval, within grants | never approves its own request — **REJECT-SELF** (AC-AG-003, affordance hidden when requester == actor); schedule/export registration is a **grant request** — draft only, the human grants; never sees/sets secrets; unpermitted tools invisible (fail-closed) |
| Human-driven | Task statement authoring, plan/step amendment (diff editor), CHECKS review, decision bar (Approve & run / Amend / Reject), credential binding, schedule registration, kill | authors the same artifacts; approves, amends, rejects, kills, undoes (undo = new receipt) | unattended agent drafts still pass the approval gate (J4); secret binding is human-only and never delegated (`09 §6`) |

**Plan provenance rule (normative):** every draft displays which lane produced it —
`intent engine (LLM-planned)` vs `deterministic generator (zero LLM)` — plus engine version and
`audit_id`. The two lanes are **not** interchangeable in claims: the deterministic engine scores
keywords and never reasons over pages; the intent engine plans and emits fail-closed JSON but does
not drive a browser.

**Where the lanes meet:** (1) **approval gate** — the decision bar and the `pending-approval` state;
(2) **grant-request semantics** — an agent's schedule/export registration is a request a human
grants (install = grant request parity `06b`/`21`), and REJECT-SELF hides the granting affordance
from the requester; (3) **shared receipts** — the approved run writes the same `audit_id`-bearing
receipts whether the human clicked Approve & run or an approved schedule fired `[inferred: schedule
execution — spec-only · gap, §10]`. Secrets/credentials are **human-only**: the credential-binding
step is absent from the agent lane entirely. Model-dependent reasoning is labeled only as **LLM
(configurable, System Settings)** (`18`) — never branded (VOY-UIUX-D-02).

**Autonomous browser-driving agent:** `spec-only · [unverified]` future capability. Today no agent
drives a browser autonomously; navigation is a recorded workflow (`live` for navigate URL +
selectors; click/scroll/pagination stored but not executed — §10). `DeepResearchWorkflowV2`
("zero LLM") exists in code but has **no REST/MCP entry point** — it is not a screen capability and
is not rendered.

### 1.2 Requirement register (shall)

| ID | Requirement (shall) | AC |
|---|---|---|
| VOY-UIUX-F-06C-01 | The workspace shall convert a task statement into a numbered agent plan and a typed workflow draft, each labeled with plan provenance lane | AC-06C-001 |
| VOY-UIUX-F-06C-02 | The proposed workflow shall show typed steps with selectors and per-step execution scope (executes today vs stored-only) | AC-06C-002 |
| VOY-UIUX-F-06C-03 | The CHECKS panel shall show validation verdict, robots.txt respect, cost estimate, blast radius, and the unattended-schedule approval rule before any decision | AC-06C-003 |
| VOY-UIUX-F-06C-04 | The decision bar shall offer Approve & run / Amend / Reject and enforce REJECT-SELF (AC-AG-003): an agent never approves its own request | AC-06C-004 |
| VOY-UIUX-F-06C-05 | Credential binding shall be human-only and shall render secret fields masked with values omitted in all states | AC-06C-005 |
| VOY-UIUX-F-06C-06 | The evidence panel shall show draft diff, matched templates, provenance, checks, and the decision/run receipts | AC-06C-006 |
| VOY-UIUX-F-06C-07 | Judge/plan failure, validation failure, edit conflict, and approval timeout shall render distinct recoverable states | AC-06C-007 |

## 2. High-fidelity annotated mock (shell nav + agent rail + workspace canvas)

```
┌────────────────────────────────────────────────────────────────────────────────────────────────┐
│ A SHELL TOP BAR · tenant switcher · X-Tenant-ID bound (403 on JWT mismatch) · Cmd+K · INBOX · ES/EN│
├───────────────┬──────────────────────────────────────────────────────────────┬─────────────────┤
│ B  SHELL NAV  │ C  SCREEN HEADER — Web Agent          [Live ●] [+ New Task]  │ D  AGENT RAIL   │
│               │  Workspace · Drafts · Runs               (role=tablist)     │ (propose-only)  │
│  Home (06)    │──────────────────────────────────────────────────────────────│─────────────────│
│  Templates    │ E  TASK STATEMENT — "Track competitor prices on these 3      │ ▸ "Redactar     │
│  (06b)        │  pages weekly and alert on >5% change"                       │   plan para     │
│  Web Agent ◄  │  [Generate plan]  lane: intent engine (LLM-planned) ●        │   esta tarea"   │
│  Jobs (06)    │──────────────────────────────────────────────────────────────│   [Proponer]    │
│  …            │ F  AGENT PLAN (numbered)                                     │─────────────────│
│               │  1 open each URL · 2 extract .price + .title · 3 paginate x3  │ Propuestas      │
│               │  4 compare vs last run · 5 emit alert                        │ · plan          │
│               │──────────────────────────────────────────────────────────────│   v3 [Revisar]  │
│               │ G  PROPOSED WORKFLOW (typed steps + selectors)                │─────────────────│
│               │  1 Navigate https://…   executes ✓                            │ Contexto        │
│               │  2 Extract title: h1, price: .p-price   executes ✓           │ en vista:       │
│               │  3 Paginate ×3 (stored — not executed today) ⚠               │ Task draft v3   │
│               │  [Edit steps] [Test step] [Export JSON]                      │ [Aplicar]       │
│               │──────────────────────────────────────────────────────────────│                 │
│               │ H  CHECKS                        I  EVIDENCE DETAIL          │                 │
│               │  ✓ validate (GET …/validate)     draft diff v2→v3            │                 │
│               │  ✓ robots.txt respected [inf.]   matched templates: 2        │                 │
│               │  ~ cost est. $ from metrics       provenance lane + engine   │                 │
│               │  ! blast radius: 3 sites, 240    decision actor + audit_id   │                 │
│               │    rows/day · history: 0                                     │                 │
│               │  ⚠ unattended schedule → approval required (J4)              │                 │
│               │  ⚠ schedule: spec-only gap - see 19 (O-23)                   │                 │
│               │──────────────────────────────────────────────────────────────│                 │
│               │ J  DECISION BAR: [Approve & run ⌘↩] [Amend] [Reject]        │                 │
│               │  REJECT-SELF enforced: self-approval affordance hidden       │                 │
├───────────────┴─┴──────────────────────────────────────────────────────────────┴─────────────────┤
│ K STATUS FOOTER · policy-store: OK · lane: intent engine · scheduler: gap · see 19 · PKG-W1      │
└────────────────────────────────────────────────────────────────────────────────────────────────────┘
```

## 3. Layout regions (→ tokens)

| Region | Purpose | Geometry / tokens |
|---|---|---|
| A Shell top bar | Tenant switcher, palette, INBOX, i18n, WS status | `layout.content-padding`, `theme.light.surface-elevated`, `zIndex.sticky` |
| B Shell nav | Global navigation (shipped `saas-sidebar`) | `layout.sidebar-width` (240px) / `layout.sidebar-collapsed` (64px) |
| C Screen header | Title + tab strip `role=tablist` + primary CTA | `radius.md` tabs, active tab `theme.light.brand` + `theme.light.text-on-brand` |
| D Agent rail | Propose-only on this screen; never holds a decision affordance | `layout.detail-panel-width` (400px) → 48px; `theme.light.surface-card` |
| E Task statement | NL input + generate-plan CTA + provenance lane chip | `theme.light.surface-input`, `radius.full`, `typography.size.h3` |
| F Agent PLAN | Numbered steps, editable as text by humans (agents read-only post-draft) | ordered list, `theme.light.surface-card` |
| G Proposed workflow | Typed steps: action, url, selector(s), bounds; execution-scope badges | `layout.table-row-height` (40px), `typography.family.mono` selectors |
| H CHECKS panel | Validation, robots.txt, cost estimate, blast radius, unattended rule | icon + label + text per check (never color-only) |
| I Evidence detail | Draft diff, matched templates, provenance, receipts links | diff view, `theme.light.surface-card` |
| J Decision bar | Approve & run / Amend / Reject + REJECT-SELF rule | sticky bottom bar, `theme.light.brand` primary |
| K Status footer | Fail-closed indicators: policy store, provenance lane, scheduler gap | `theme.light.warning-bg` when degraded/gap |

## 4. Buttons & controls

| Control | Class | Behavior |
|---|---|---|
| `+ New Task` | primary (`theme.light.brand`, `radius.full`) | New task statement → `POST /v1/intent/query` (`live`, `IntentType.SCRAPER`, fail-closed JSON) |
| `Generate plan` | primary | Draft plan + workflow via intent engine (LLM-planned) or deterministic generator (`voyant.scraper.ai.generate`, zero LLM) — lane chip mandatory |
| `Edit steps` | secondary | Diff editor over typed steps → persists via `/v1/scraper/v2/workflows` + `/steps` (`live` storage) |
| `Test step` | secondary | Per-step dry run through `ws/scraper/visual/` actions (`partial` — parity `06 §4`) |
| `Export JSON` | secondary | Workflow JSON export (`voyant.scraper.export`, `live`) |
| `Approve & run` | primary | Human decision → `POST /v1/scraper/templates/{id}/run` or `POST /v1/scrape/start` (`live`, Temporal dispatch) → receipts. Hidden/disabled when REJECT-SELF applies |
| `Amend` | secondary | Opens diff editor; amended draft re-enters CHECKS with full trace (new revision, no silent overwrite) |
| `Reject` | danger-outline | Terminal decision with reason; draft retained as evidence (learning loop, `10 §6` semantics) |
| `Bind credentials` | secondary (human-only) | Secret binding per `09 §6`; masked fields, values never echoed (AC parity `06 AC-06-007`) |
| `Register schedule` | secondary, labeled | `/v1/scraper/v2/schedules` CRUD (`live` storage) — button carries the shared O-23 scheduler label: `implemented · in-repo runner (SchedulerRunner.tick · exactly-once via ScheduleFiring unique slot)` (FLIP 2026-12-17; pre-fix record kept at `06 §1.1`) + standard clause (screen `19` = sole scheduler authority) |
| `Cancel run` | danger-outline | `POST /v1/scrape/cancel` (`live`; parity `06 AC-06-004`) |

## 5. Forms & fields

**Task statement** (textarea): free-text outcome + optional target URLs; submits `Cmd+Enter`.
**Plan editor** (human-only edits): numbered steps as text; agent re-drafts create a new revision.
**Workflow step inspector** (mirror `06 §5` `WorkflowStep`): `action` (navigate, click, scroll, wait,
extract, enter_text, hover, paginate, login, screenshot, condition, loop), `url`, `selector`
(`typography.family.mono`), `text`, `times`, `wait_ms`, `amount` + `direction`, `selectors`
(name→selector map), `label`; each row shows its execution-scope badge (executes today vs
stored-only — §10). **CHECKS inputs:** cost-estimate window, blast-radius horizon.
**Credential binding** (human-only modal): site, username, secret (masked; never rendered back),
expiry — writes through the human's own session; agents never receive the values.
**Schedule form** (`spec-only · gap` execution): cron_expr + timezone + enabled (`ScrapeSchedule`
fields), export destination from `/v1/scraper/v2/exports` — screen `19` is the **sole scheduler
authority** (O-23); the form carries the shared gap string (`spec-only · gap: scheduler not
implemented (storage-only)` + standard clause `target: Kestra via PKG-W1 adapter (not shipped) ·
flows created disabled: true · trigger-enable = approval item`) and no affordance may imply a
cron fires. Export destinations route through
`21`'s export contract + the `06` Runs evidence surface (O-31); `/v1/scraper/v2/exports` is
CRUD-only. **Suite ownership (O-35/36/37/38):** any run dialog embeds THE shared run form defined in
`06 §5` (O-35 — no second run form); the validation run-gate semantics are owned by `06d` (O-36);
workflow persistence/Save authoring is owned by `06d` (O-37) — this workspace's `Export JSON` emits
a draft artifact and deep-links `Editar workflow → 06d`; the template catalog + publish are owned by
`06b` (O-38) — `Use template → 06b`.

## 6. State matrix (all nine states, per `09 §8` — incl. flow-specific states)

| State | Rendering rule |
|---|---|
| **empty** | Editorial voice (`typography.family.editorial`, italic): "Describe the outcome — the plan comes back auditable." + example statements; no fabricated plan rows. |
| **loading** | Skeleton plan/workflow (`theme.light.surface-card-hover`, `motion.duration.slow` shimmer) + `aria-live="polite"` "drafting plan…"; CHECKS populate progressively. |
| **denied (403/401)** | Hard denial card: reason (`execute:tool:…` / tenant binding), request id, "no data shown". JWT↔`X-Tenant-ID` mismatch → 403 card citing `tenant-binding` (parity `06 §6`). |
| **degraded (policy store down)** | Fail-closed banner `theme.light.warning-bg`: "Governance unavailable — approval and runs are denied". No optimistic plan/step rendering; decision bar disabled (`09 §8`). |
| **judge/plan failure** | Intent engine fail-closed JSON failure → distinct card: engine, error class, `audit_id`, `Retry` (new attempt = new receipt). Never an empty draft presented as success. |
| **validation fail** | CHECKS `validate ✖` with the template/step error inline; `Approve & run` disabled (parity `06 AC-06-002`); `Amend` primary. |
| **partial-data** | Cost estimate shows `no history` + method note when `/v1/scrape/metrics/{job_id}` history is absent `[inferred]`; stale checks carry `stale` badge + timestamp. |
| **pending-approval** | Draft awaiting human decision carries `pending-approval` chip + queue link (14); approval timeout → item returns to draft with `expired` receipt, never auto-approved. |
| **conflict** | Two humans amending → conflict banner with both revisions, `Amend` / `Overwrite` (typed confirm); agent re-drafts during human edit create a new revision, never clobber. Undo is a new receipt. |
| **offline** | WS/API drop → footer "Offline" within `motion.duration.slow`; `Approve & run` disabled; last draft remains visible labeled with capture time. |
| **long-text / i18n** | ES-EC/EN wrap at `spacing.4`; selectors truncate + full value on focus (title + aria-label); locale dates; German-length labels wrap, never clip. |

## 7. Interactions + keyboard map

| Key | Action |
|---|---|
| `Cmd+K` | Command palette (global; deep-links `/admin/scraper?tab=…`) |
| `Cmd+Enter` | Approve & run (human decision — **absent when REJECT-SELF applies**, e.g. an agent session that is the requester) |
| `Cmd+Shift+P` | Toggle plan provenance detail (engine, version, `audit_id`) |
| `A` / `R` | Amend / Reject (human decision) |
| `E` (on workflow row) | Edit step in inspector |
| `↑` / `↓` (workflow rows) | Reorder stored steps (buttons ship first, parity `06 §7`) |
| `T` (on workflow row) | Test step |
| `C` | Jump to CHECKS panel |
| `Esc` | Close modal / exit edit |
| `?` | Keyboard map overlay |

Focus order: A → B → C → E → F → G → H → I → J → D (agent rail last, shell law `00`).

## 8. Permission & tenant matrix

| Action | Tenant admin | Agent owner | Auditor | Agent (API principal) |
|---|---|---|---|---|
| Author task statement / edit plan | ✔ | ✔ | ✖ (read-only) | ✔ draft via granted tools (`voyant.scraper.workflow.create`, `voyant.scraper.ai.generate`) |
| Approve & run / Reject | ✔ (`write:jobs`) | ✔ **if not the requester** (REJECT-SELF) | ✖ | ✖ **never** (AC-AG-003; affordance hidden) |
| Amend draft | ✔ | ✔ (own, not requester-only rule) | ✖ | ✔ re-draft only (new revision) |
| Bind credentials/secret | **human-only** (`09 §6`) | ✖ | ✖ | ✖ **never sees secrets** |
| Register schedule | ✔ (approval-gated, J4) | ✔ own tenant scope (approval-gated) | read-only | request only (draft) |
| Cancel/kill run | ✔ | ✔ (own) | ✖ | ✔ granted tool only |
| Export evidence | ✔ | ✔ | ✔ + export | ✖ |

Tenant rule: every route is tenant-scoped (`X-Tenant-ID` bound to JWT; mismatch 403). Cross-tenant
draft/workflow ids → 404/403, never a leak.

## 9. AGENT CONTRACT (this screen)

- **Tools invocable here (registered names, via `POST /mcp-gateway/tools/call`):**
  `voyant.scraper.workflow.create|run`, `voyant.scraper.templates.create|generate|validate`,
  `voyant.scraper.ai.generate|match` (deterministic, zero LLM), `voyant.scraper.task.create|run|status`,
  `voyant.scraper.skill.list|execute`, `voyant.scraper.stream|export`, `scrape.fetch|extract` —
  plus the intent engine routes (below). Registry variants `voyant.scraper.template.*` vs
  `voyant.scraper.templates.*` are an `[unverified]` naming reconciliation; exact spellings pinned
  at implementation from `GET /mcp-gateway/tools/list`. Unpermitted tools are **invisible**
  (fail-closed, `09 §1`).
- **Execution honesty:** `voyant.scraper.skill.execute` **mostly simulates** step execution (echoes
  config as "executed"; only `template_run`/`task_create` sub-steps really execute) — the UI never
  presents simulated steps as completed work; simulated steps render `simulated` badges.
  `voyant.scraper.templates.run` is a resolver NO-OP (parity `06b §9`). Real runs: `POST
  /v1/scraper/templates/{id}/run` or `POST /v1/scrape/start` (Temporal dispatch; only navigate URL +
  selectors execute today — §10).
- **Approval-required:** every run on this screen (the decision bar *is* the gate); all unattended
  schedule/export registration (J4); any draft whose CHECKS show `unattended schedule → approval
  required`.
- **Forbidden moves:** agents never approve their own drafts (AC-AG-003 — service-enforced fail-closed
  + affordance hidden); never see/set/echo secrets; never claim autonomous browser control; never
  present simulated skill execution as real; DENY is terminal per call (no silent retry).
- **Receipts:** every gateway invocation returns `audit_id` (`InvokeResult.as_dict`); each approved
  run yields step audit + receipts + lineage edge (`action:mcp-tool.<name>` → `app:mcp-session.<session>`);
  denied calls emit no lineage (the tool never ran).

## 10. API bindings (verified against mounted routers, inventory 2026-12-15)

Mount note: **all scraper routers mount under the `/v1/` prefix** (`GET /v1/scraper/templates`,
`POST /v1/scrape/start`); `06 §10` lists the same routers without the prefix.

| Mount | Verified routes | Status | Used by |
|---|---|---|---|
| `/v1/intent` | POST `/query` POST `/execute` (`IntentType.SCRAPER`; LLM-planned, fail-closed JSON) | `live` | Task statement → plan + workflow draft (provenance lane a) |
| `/v1/scraper` (`template_router`) | GET `/templates/search` `/templates/{template_id}` `/templates/{template_id}/preview` `/templates/validate` `/jobs/{job_id}/audit` `/jobs/{job_id}/audit/live` `/jobs/{job_id}/results`; POST `/templates/{template_id}/run` | `live` (run **executes**, Temporal) | Matched templates, CHECKS validate, run + step audit |
| `/v1/scrape` (`scrape_router`) | POST `/start` `/cancel`; GET `/status/{job_id}` `/result/{job_id}` `/metrics/{job_id}` | `live` | Direct run path, cost-estimate history, cancel |
| `/v1/scraper/v2` (`scraper_v2_router`) | `/workflows` ×5 + `/steps` ×4, `/runs` ×5, `/exports` ×5, `/agent-skills` ×5, `/schedules` ×5 | `live` storage · **schedules `spec-only · gap`** | Draft persistence, run records, schedule registration (storage-only) |
| WebSocket | `ws/scraper/visual/` (`ScraperConsumer`: navigate, click, scroll, screenshot, extract, hover, enter_text, detect) | `live` | Per-step test (`partial`) |
| Governance | `/approvals` `/audit` `/lineage` (per `09`/14/15) | `live` (governance) | Decision queue, receipts, lineage |

**Gap register (honest, per inventory 2026-12-15):**
- **Split NL lane:** `POST /v1/intent/query|execute` (`IntentType.SCRAPER`) is LLM-planned fail-closed
  JSON; `voyant.scraper.ai.generate|match` are **deterministic keyword scoring, zero LLM**. The UI
  labels provenance per draft (AC-06C-001) and never merges the two into one "AI" claim.
- **No autonomous browser-driving agent** today — `spec-only · [unverified]` future. Navigation is a
  recorded workflow: navigate URL + selectors execute; click/scroll/pagination steps are stored but
  **not executed** by the Temporal `ScrapeWorkflow`.
- **`DeepResearchWorkflowV2`** ("zero LLM") exists in code with **no REST/MCP entry point** — not a
  screen capability; not rendered; entry-point decision is `[unverified]` product scope.
- **Skill execution is mostly simulated** (§9) — simulated steps carry `simulated` badges and write
  no success receipt.
- **Scheduler seam (O-23 — screen `19` sole scheduler authority):** `ScrapeSchedule` (cron_expr,
  timezone, enabled) + `/v1/scraper/v2/schedules` CRUD are `live`; the in-repo scheduler
  (`SchedulerRunner.tick`, W1) fires them once a human enable decision is applied (AC-19-015) and
  the **Kestra** adapter (**PKG-W1**) stays unshipped. Shared scheduler label: `implemented ·
  in-repo runner (SchedulerRunner.tick · exactly-once via ScheduleFiring unique slot)` (FLIP
  2026-12-17; pre-fix record kept at `06 §1.1`) + standard clause `target: Kestra via PKG-W1 adapter
  (not shipped) · flows created disabled: true · trigger-enable = approval item`. "Weekly" in a
  task statement therefore yields a **registered-but-dormant** schedule that stays dormant until the
  human enable decision — no firing claim before it.
- **robots.txt check & cost estimate:** robots.txt respect is a design-behavior check `[inferred]` —
  mechanism pinned at implementation from `GET /mcp-gateway/tools/list`; cost estimate derives from
  `/v1/scrape/metrics/{job_id}` history `[inferred]` and renders `no history` rather than a number
  when absent.

## 11. Benchmark traceability (`research/leading-systems-benchmark.md` · `08-PALANTIR-BENCHMARK.md` §8) + why-we-differ

| Requirement ID | Screen surface | Benchmark anchor | Why we differ |
|---|---|---|---|
| VOY-UIUX-F-06C-01 | Task statement → plan + draft (provenance-labeled) | §1 Octoparse "build scrapers without code": NL chat **or** visual builder — CLONE+AGENTIC | Two real engines with disclosed lanes (LLM-planned vs deterministic) instead of one opaque "AI" |
| VOY-UIUX-F-06C-02 | Typed workflow + execution-scope badges | §1 Octoparse "auditable step-by-step workflow" — CLONE · `08 §8` #3 action-types spine (params → criteria → execution → undo) | We disclose what actually executes today (navigate + selectors) instead of implying full automation |
| VOY-UIUX-F-06C-03 | CHECKS panel (validate · robots.txt · cost · blast radius · unattended rule) | §2 Databricks "impact before change" lineage — CLONE · `08 §8` #12 typed agent tool picker + confirm-before-write + citations — CLONE+AGENTIC | Blast radius + cost + policy rule shown **before** the decision, not after |
| VOY-UIUX-F-06C-04 | Decision bar + REJECT-SELF | `08 §8` #12 confirm-before-write — CLONE+AGENTIC · Voyant governance beyond benchmark | Octoparse/Databricks have no self-approval ban; ours is enforced (AC-AG-003) and affordance-hidden |
| VOY-UIUX-F-06C-05 | Credential binding (human-only) | §1 Octoparse login steps (site) — restricted | Secrets are human-only and never echoed; agents draft config but never see credentials |
| VOY-UIUX-F-06C-06 | Evidence panel (diff, matched templates, provenance, receipts) | §3 Atlan/Unity Catalog human review of AI drafts — CLONE+AGENTIC · `08 §8` #14 session debugging timeline (events, context, trace, logs) | Full provenance chain + receipts, tenant-scoped |
| VOY-UIUX-F-06C-07 | Distinct failure states (judge/plan, validation, conflict, timeout) | §5 Grafana/Datadog severity discipline — SIMPLIFY | Every failure is a named, recoverable state with a receipt — never a bare "failed" |

**Peer class + Octoparse clone face (research §2.1, §2.2):** this workspace is the **Octoparse clone
face** — NL chat **or** visual authoring (§1 "build scrapers without code", auditable step-by-step
workflow) — while the **Databricks-class integration** supplies the governance spine: §2
"AI-generated comments with human review" (draft → human curates) and Unity Catalog "impact before
change" lineage (the CHECKS panel). Peer status per §2.2 "Web-data templates, cloud runs"
(Octoparse class): **`partial`** — honesty note: scheduler `spec-only · gap` (Kestra-backed per
adoption decision; adapter PKG-W1 not shipped — O-23 string, §5), gallery
unseeded, no autonomous browser agent; per §2.1 "Genie / AI/BI (NL → viz)" is **`partial`** for the
NL lane and "Lakeflow Jobs + Table Update Triggers" is a **MISSING/gap** class shared with 06's Runs
tab. This
screen implements `08-PALANTIR-BENCHMARK` §8 must-clone **#3, #12, #14** (action spine, typed
tool-picker with confirm-before-write and citations, session debugging timeline) at CLONE+AGENTIC
fidelity.

**Where we exceed:** the benchmark pair automates collection or augments analytics; only Voyant
gates the automation itself — plan provenance, checks-before-decision, REJECT-SELF enforcement,
human-only secrets, and forward-only receipts (undo = new receipt). No leading system publishes the
execution-scope truth of its generated workflows on the workflow itself.

## 12. Flows — `VOY-DESIGN-10` J4 extended (web-data intake) + Mermaid

```mermaid
flowchart TD
  T[Tool-sheet + New Task or task statement] --> G{Generate plan - engine lane chip}
  G -->|intent engine| D[Draft plan + typed workflow - provenance labeled]
  G -->|deterministic generator| D
  G -->|judge or plan failure fail-closed| JF[Failure card + audit_id - Retry = new attempt]
  D --> ED[Tool-sheet Edit steps - diff editor - new revision]
  D --> TS[Tool-sheet Test step - dry run]
  D --> EX[Tool-sheet Export JSON]
  D --> K[CHECKS - validate + robots.txt + cost + blast radius + unattended rule]
  K -->|validation fail| ED
  K --> H{Human decision - approval gate}
  H -->|Reject| X[Terminal - reason + evidence retained]
  H -->|Amend| ED
  H -->|Approve & run - requester is not actor| C[Credential binding - human-only gate - if login step]
  H -->|requester is the actor| RS[REJECT-SELF - affordance hidden - service refuses]
  H -.->|approval timeout| D2[Return to draft - expired receipt - never auto-approved]
  C --> SC[Register schedule - grant request - gap - see screen 19]
  SC --> R[Run - templates template_id run or scrape start - Temporal]
  R --> CR[Cancel run - new receipt]
  R --> A[Live step audit]
  A --> E[Receipts + lineage + INBOX receipt]
  P{Policy store reachable} -->|down fail-closed| PD[Approval and runs denied - degraded banner]
  PD -.-> E
```

- Lane rule (J4 extended): intake → draft → checks → human decision → credential binding
  (human-only) → register schedule → run → receipts. Transactional run semantics (parity `08 §3`
  aborted-txn): a failed step marks the job failed with per-step error (`06 §12`).
- J1/J8 coupling: approved runs feed lineage + discovery; the agent rail may propose "extract this
  site into the ontology" from any receipt row (Mission Control, `10 §2`).

**Agent lane (flagship):**

```mermaid
sequenceDiagram
  actor H as Human Business User
  actor A as Agent operator role
  participant G as MCP gateway + intent API
  participant S as Screen 06c
  participant L as Receipts ledger 15
  H->>A: track competitor prices on these three pages weekly
  A->>G: intent execute SCRAPER - plan + typed workflow draft
  G-->>A: audit_id + draft v3 + provenance lane
  A->>S: plan + workflow + CHECKS rendered - pending-approval
  Note over A,H: REJECT-SELF — the agent can never Approve & run its own request
  H->>S: Amend step 3 then Approve & run - human-only gate
  S->>G: POST templates template_id run - Temporal dispatch
  G-->>S: job + live step audit
  S->>L: decision receipt + run receipt + lineage edges
```

**Human lane (parity — same artifact + receipt shape):**

```mermaid
sequenceDiagram
  actor H as Human Data Engineer
  participant S as Screen 06c
  participant G as API scraper routers
  participant L as Receipts ledger 15
  H->>S: task statement + Generate plan
  H->>S: Edit steps - typed workflow - same schema as agent drafts
  S->>G: POST workflows + steps - live storage
  G-->>S: CHECKS verdicts - validate + robots + cost + blast radius
  H->>S: Bind credentials - human-only - then Approve & run
  S->>G: POST scrape start - Temporal dispatch
  G-->>S: job + live step audit
  S->>L: decision receipt + run receipt - identical shape to agent lane
```

Lane rule: both lanes produce the **identical workflow schema and receipt shape** (parity
`17 §1.1`); only the actor field differs. Credential binding exists solely in the human lane, and
REJECT-SELF (AC-AG-003) binds both lanes equally (§9).

## 13. Accessibility (WCAG 2.2 AA)

- Focus ring: `border.width.focus-ring` (2px) `theme.light.border-focus` + 2px offset, always
  visible (2.4.7); plan, workflow rows, CHECKS, and decision bar keyboard-reachable in §7 order.
- Color never the only signal (1.4.1): CHECKS are icon + label + text (`✓ / ~ / ! / ⚠` + words);
  execution scope and provenance lane are text badges, not hues.
- Contrast: body text `theme.light.text-primary` on `theme.light.surface-card` (AA); brand text via
  `theme.light.brand-text` / `theme.dark.brand-text`.
- Live regions: plan drafting, CHECKS completion, and decision outcomes announce via
  `aria-live="polite"`; judge/plan failures and degraded state use `role="alert"`.
- Dialogs (credential binding, overwrite confirm): `role="dialog"` `aria-modal="true"` + focus trap +
  `Esc`; secret inputs `type` masked with values omitted from inspector output and DOM announcements.
- Motion: `motion.duration.*`; `prefers-reduced-motion: reduce` → `motion.duration.reduced`
  (2.3.3 / 2.2.2). Targets ≥24×24 CSS px on decision controls (2.5.8).
- Errors identified + described in text (3.3.1/3.3.3) for every failed check and invalid step field.

## 14. Telemetry + acceptance criteria

Telemetry (to `/alerting` + audit): `scraper.webagent.task_submitted`, `scraper.webagent.plan_generated`
(+ `provenance_lane`), `scraper.webagent.checks_completed`, `scraper.webagent.decision.approved|amended|rejected`,
`scraper.webagent.approval_timeout`, `scraper.webagent.conflict_detected`, `scraper.webagent.secret_bound`
(human-only event), `scraper.webagent.simulated_step_rendered`. Every event carries tenant, actor
(user/agent), draft revision, `audit_id`.

| AC | Statement |
|---|---|
| AC-06C-001 | Every plan and workflow draft shows its provenance lane — `intent engine (LLM-planned)` or `deterministic generator (zero LLM)` — plus engine version and `audit_id`; the two lanes are never merged into one "AI" claim. |
| AC-06C-002 | Every workflow step carries an execution-scope badge (`executes today` vs `stored-only`); a stored-only step (click/scroll/pagination) can never be shown as executed, and simulated `skill.execute` steps render `simulated` with no success receipt. |
| AC-06C-003 | The CHECKS panel shows all five checks (validate, robots.txt respect `[inferred]`, cost estimate, blast radius, unattended-schedule rule) before the decision bar is enabled; cost renders `no history` instead of a number when metrics are absent. |
| AC-06C-004 | REJECT-SELF is enforced twice: the Approve & run affordance (and `Cmd+Enter`) is hidden/disabled when the acting principal is the requester (AC-AG-003), and the service refuses the call fail-closed with a denial receipt. |
| AC-06C-005 | Credential binding is human-only: the binding control is absent from the agent lane, secret values are never rendered in any state (parity `06 AC-06-007`), and `scraper.webagent.secret_bound` records actor + site but no values. |
| AC-06C-006 | The evidence panel shows draft diff, matched templates, provenance lane, checks verdicts, decision actor, and links to the run's step audit and receipts ledger (15). |
| AC-06C-007 | Judge/plan failure, validation failure, two-human edit conflict, and approval timeout each render a distinct recoverable state: timeout returns the item to draft with an `expired` receipt and never auto-approves. |
| AC-06C-008 | An approved run executes only via `POST /v1/scraper/templates/{id}/run` or `POST /v1/scrape/start` (Temporal); the resulting job row links a live step audit (`/v1/scraper/jobs/{job_id}/audit/live`) with per-step errors inline — never a bare "failed" (parity `06 AC-06-001`). |
| AC-06C-009 | Schedule registration renders the shared O-23 scheduler label (`implemented · in-repo runner (SchedulerRunner.tick · exactly-once via ScheduleFiring unique slot)` (FLIP 2026-12-17, PKG-W1) + standard clause, screen `19` sole scheduler authority) and a registered-but-dormant schedule never claims a firing before a human enable decision (AC-19-015) — next-fire renders `—` until then and the wire `next_fire_utc` after (SR-08). Pre-fix record (kept): the button rendered `spec-only · gap: scheduler not implemented (storage-only)` and a registered-but-dormant schedule "never claims or implies a firing cron" — **superseded 2026-12-17 (PKG-W1):** the in-repo runner fires `ScrapeSchedule` at a human-applied enable decision. |
| AC-06C-010 | Policy-store outage renders the degraded fail-closed banner and disables Approve & run; JWT↔`X-Tenant-ID` mismatch renders the hard 403 denial card — no optimistic drafts (parity `06 AC-06-005/006`). |
