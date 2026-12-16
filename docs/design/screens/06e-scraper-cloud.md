# VOY-UIUX-F-06E — Cloud Runs & Schedules (Run Monitor · Fleet KPIs · Schedules · Stealth Posture)

**Compliance:** ISO/IEC/IEEE 29148:2018 · ISO 9241-11 · ISO 9241-210 · ISO/IEC 25010:2023 · WCAG 2.2 AA
**Status:** Screen specification of record (forward screen — UI `spec-only` over `live` CRUD + `live`
run API). Honesty markers used throughout: `live` / `partial` / `spec-only · gap` / `[inferred]` /
`[unverified]`, bound to the code inventory of 2026-12-15. No claim in this file exceeds what the
mounted routers and registered MCP tools can prove. **Verified gaps that shape this screen:**
(a) **no scheduler exists** — `ScrapeSchedule` (cron_expr, timezone, enabled) + full CRUD are
`live`, but nothing parses cron or fires jobs: schedules are storage-only dead config; (b) the
standard `ScrapeWorkflow` fetch path is plain Chromium (static UA, no proxy/fingerprint) — real
stealth lives only in the Octopus arms layer and ProxyManager/BrowserFingerprint are **built but
unwired** (zero call sites); (c) **CAPTCHA solving does not exist** (deliberately removed per v4.0
spec) — never rendered as live anywhere; (d) `/v1/scraper/v2/runs` is CRUD bookkeeping only
(execution never creates `ScrapeRun` rows). See §10 gap register.
**ID scheme:** screens `VOY-UIUX-F-06E-<nn>`; acceptance `AC-06E-<nnn>`.
**Visual contract:** `docs/design/mockups/06e-scraper-cloud.html` (token-locked mockup presented
for approval before build).
**Parent docs:** `screens/06-scraper.md` (template to mirror, API spine §9–§10, human-only stealth
rule §8) · `research/leading-systems-benchmark.md` (§0 dual-drive law, §1 Octoparse cloud
scaling + stealth, §4 exceed matrix) · `08-PALANTIR-BENCHMARK.md` (§3 Sync Runs aborted-txn
semantics) · `09-AGENTIC-ADMIN.md` (§8 states, AC-AG-003) · `10-FLOWS.md` (J4).
**Tokens:** `docs/design/tokens/voyant-tokens.json` referenced **by name only** — raw hex is a gate
violation.

---

## 1. Purpose + user stories

Cloud Runs & Schedules is where web data collection becomes **unattended, parallel, stealth
collection at scale** — the Octoparse "cloud scaling + stealth" yardstick
(`research/leading-systems-benchmark.md` §1), exceeded. Every run is a job with per-step audit and
receipts (aborted-txn semantics parity `08 §3`), every unattended schedule is approval-gated (J4),
and every anti-bot asset is **human-only admin** (`06 §8`). Honesty first: parallelism today is
**fleet-level** (many jobs across Temporal durable/retryable workers) — a single job iterates its
URLs **sequentially** in one workflow, and "runs while you sleep" is `spec-only · gap: scheduler not
implemented (storage-only)` until the scheduler lands.

- **US-06E-A** *Operator:* "As an operator, I watch the run monitor (RUNNING/OK/FAILED/CANCELLED/QUEUED), read per-step inline errors instead of bare failures, and cancel a run that is going wrong."
- **US-06E-B** *Data engineer:* "As a data engineer, I define a schedule (cron_expr + timezone + enabled) targeting a workflow so collection runs while I sleep — and the UI tells me honestly that the record is stored but no cron fires yet."
- **US-06E-C** *Agent (operator role):* "As an agent with `execute:tool:voyant.scraper.*` grants, I draft schedules and workflows and start runs; unattended drafts stay `pending-approval` until a human decides (J4); I never see proxies or fingerprints."
- **US-06E-D** *Tenant admin:* "As a tenant admin, I administer the stealth posture (proxy pool, fingerprints) — human-only work; agents are excluded by policy (`06 §8`)."
- **US-06E-E** *Auditor:* "As an auditor, I open any run's step audit + receipts and export evidence; I never see credentials."
- **US-06E-F** *Incident commander:* "As IC, I see worker degradation and stale audits, pause schedules, and cancel queued/running runs — with every decision receipted."

### 1.1 DUAL-DRIVE (VOY-UIUX-D-01) — agent lane / human lane / meeting points

| Lane | Surface on this screen | Powers | Limits |
|---|---|---|---|
| Agent-driven | Agent rail proposals ("draft schedule for precios-ec", "start run now") via granted tools (`voyant.scraper.workflow.create\|run`, `voyant.scraper.task.create\|run`, `voyant.scraper.templates.run` — `live`/`partial` per §9) | drafts schedules/workflows, starts runs within grants | never approves its own request — **REJECT-SELF** (AC-AG-003); an unattended schedule is a **grant request** — draft only, the human grants (J4); never sees or edits proxies/fingerprints (human-only, `06 §8`); unpermitted tools invisible (fail-closed) |
| Human-driven | Run monitor, schedules list + toggles, stealth posture admin, run inspector + Cancel | creates the same schedules **directly** (bypasses the agent drafting lane), runs, cancels, kills | human-created items skip *agent drafting* but **never bypass the approval gate** for unattended **agent-drafted** items (J4) |

**Where the lanes meet:** (1) **approval gate** — every agent-drafted unattended schedule/workflow
arrives `pending-approval` in `/approvals` (screen 14) before it may run unattended, and REJECT-SELF
hides the granting affordance from the requesting principal; (2) **shared
receipts** — both lanes write the same receipts (`audit_id`, lineage edges, before/after) into the
one ledger the human reviews in screen 15. Secrets/credentials/anti-bot assets are **human-only**
(`09 §6`) and never rendered here. Any model-dependent claim is labeled **LLM (configurable, System
Settings)** (`18`) — never branded (VOY-UIUX-D-02).

### 1.2 Requirement register (shall)

| ID | Requirement (shall) | AC |
|---|---|---|
| VOY-UIUX-F-06E-01 | The run monitor shall render runs with display states RUNNING/OK/FAILED/CANCELLED/QUEUED (mapped to `running`/`succeeded`/`failed`/`cancelled`/`queued`) and per-step inline errors — never a bare "failed" (aborted-txn parity `08 §3`) | AC-06E-001 |
| VOY-UIUX-F-06E-02 | The run inspector shall stream the live step audit (`GET /v1/scraper/jobs/{job_id}/audit/live`) and offer `Cancel` (`POST /v1/scrape/cancel`) on running runs | AC-06E-002, AC-06E-003 |
| VOY-UIUX-F-06E-03 | The KPI strip (runs/day, rows, avg duration, stealth pass rate) shall be computed only from verified feeds; tiles without a live source render `spec-only · gap` / `[unverified]`, never fabricated numbers | AC-06E-004 |
| VOY-UIUX-F-06E-04 | The schedules list shall render cron_expr, timezone, next-run, target workflow and enable toggles, and shall label itself `spec-only · gap: scheduler not implemented (storage-only)` — no affordance may imply a cron fires | AC-06E-005 |
| VOY-UIUX-F-06E-05 | The STEALTH POSTURE card shall be human-only admin (proxy pool, fingerprints, CAPTCHA state); agents never see or edit these assets, and unimplemented elements carry honest gap labels | AC-06E-006 |
| VOY-UIUX-F-06E-06 | Unattended agent-drafted runs/schedules shall remain `pending-approval` until a human decision lands (J4); agents never approve their own requests | AC-06E-007 |
| VOY-UIUX-F-06E-07 | Both lanes shall write the same receipts into screen 15; a cancel/retry is a new receipt, never a silent revert | AC-06E-008 |
| VOY-UIUX-F-06E-08 | Fail-closed states (policy-store down → runs denied, worker degraded, WS offline, stale audit, queue empty) shall render per §6 with no optimistic rows | AC-06E-009, AC-06E-010 |

## 2. High-fidelity annotated mock (shell nav + agent rail + monitor canvas)

```
┌────────────────────────────────────────────────────────────────────────────────────────────────┐
│ A SHELL TOP BAR · tenant switcher · X-Tenant-ID bound (403 on JWT mismatch) · Cmd+K · INBOX · ES/EN│
├───────────────┬──────────────────────────────────────────────────────────────┬─────────────────┤
│ B  SHELL NAV  │ C  SCREEN HEADER — Cloud Runs        [Live ●] [+ New Run]     │ D  AGENT RAIL   │
│  (saas-sidebar│  Monitor · Schedules · Stealth         (role=tablist)          │ (global, acts   │
│  layout)      │──────────────────────────────────────────────────────────────│ on current view)│
│  Dashboard    │ E  KPI STRIP (client-side over /v1/scraper/jobs · metrics)     │ ▸ "Proponer     │
│  Jobs         │  runs/day 42 · rows 1.2M · avg 4m12s · stealth pass [gap]     │   schedule      │
│  Sources      │──────────────────────────────────────────────────────────────│   nocturno"     │
│  Governance   │ F  RUN MONITOR — RUNNING · OK · FAILED · CANCELLED · QUEUED   │ [Proponer]      │
│  Capsules     │ ┌──────┬───────────┬─────────┬───────┬─────────┬────────────┐ │─────────────────│
│  Ontology     │ │ run  │ workflow  │ status  │ steps │ dur/rows│ inline err │ │ Últimas         │
│  Audit Log    │ │ 9c31 │ precios-ec│ ●RUNNING│ 3/7   │ 2m/8.4k │ —          │ │ propuestas      │
│  SQL Console  │ │ 8f21 │ serp-diario│ ●OK    │ 7/7   │ 4m/21k  │ —          │ │ · schedule      │
│  Search       │ │ 7a02 │ leads-maps│ ●FAILED │ 4/7   │ 1m/1.1k │ step 4:    │ │   "nocturno"    │
│  Scraper ◄    │ │      │           │         │       │         │ timeout    │ │   [Revisar]     │
│  Settings     │ │ 6b55 │ docs-pdf  │ ●CANCEL │ 2/5   │ 0m/0    │ aborted at │ │─────────────────│
│  Tenants      │ │ 5c10 │ precios-ec│ ●QUEUED │ 0/7   │ —       │ step 2     │ │ Contexto        │
│  Agents       │ └──────┴───────────┴─────────┴───────┴─────────┴────────────┘ │ en vista:       │
│  MCP Playground│ G  SCHEDULES  spec-only · gap: scheduler not implemented      │ Monitor + run   │
│  Approvals    │ ┌────────────┬──────┬───────────┬───────────────┬───────────┐ │ 9c31            │
│  …            │ │ cron (tz)  │ next │ workflow  │ unattended    │ enabled   │ │ [Aplicar]       │
│               │ │ 0 3 * * *  │ —    │ precios-ec│ pending-appr. │ [toggle]  │ │                 │
│               │ │ */30 9-18… │ —    │ serp-diario│ human-made   │ [toggle]  │ │                 │
├───────────────┴─┴────────────┴──────┴───────────┴───────────────┴───────────┴─┴─────────────────┤
│ I RUN INSPECTOR (drawer) — run 9c31 · live step audit: /v1/scraper/jobs/{job_id}/audit/live      │
│   1 fetch /home OK 128ms · 2 click .next OK · 3 extract OK 8.4k rows · [Cancel run] [Receipt]    │
├─────────────────────────────────────────────────────────────────────────────────────────────────┤
│ J STATUS FOOTER · policy-store: OK · worker: OK · scheduler: NOT IMPLEMENTED · ws: connected · es-EC│
└─────────────────────────────────────────────────────────────────────────────────────────────────┘
```

STEALTH tab (second surface, same shell — region C swaps):

```
STEALTH POSTURE — HUMAN-ONLY ADMIN (06 §8) · agents never see or edit these assets
┌────────────────────────────────────────────┬────────────────────────────────────────────────┐
│ H1 PROXY POOL           [Manage] (human)   │ H2 FINGERPRINTS          [Generate] (human)     │
│ engine: ProxyManager (rotation · health ·  │ generator: BrowserFingerprint (UA · viewport ·  │
│  back-off) — engine `live`                 │  WebGL · canvas noise) — generator `live`       │
│ wiring: NOT WIRED into fetch paths [gap]   │ application gap: zero call sites at fetch [gap] │
├────────────────────────────────────────────┴────────────────────────────────────────────────┤
│ H3 CAPTCHA SOLVING — NOT IMPLEMENTED (deliberately removed per v4.0 spec)                     │
│    solve rate: n/a · design target `[unverified]` — never rendered as a live metric            │
├─────────────────────────────────────────────────────────────────────────────────────────────┤
│ H4 ANTI-BOT ARMS (Octopus, read-only provenance): ARM-2 playwright-stealth (stealth_async) +   │
│    browser-action DSL · ARM-3 curl-cffi TLS/JA3 impersonation (chrome124) + camoufox + proxy   │
│    Standard ScrapeWorkflow fetch: plain Chromium · static UA · no proxy/fingerprint [gap]      │
└─────────────────────────────────────────────────────────────────────────────────────────────┘
```

## 3. Layout regions (→ tokens)

| Region | Purpose | Geometry / tokens |
|---|---|---|
| A Shell top bar | Tenant switcher, command palette, INBOX, i18n, WS status | `layout.content-padding`, `theme.light.surface-elevated`, `zIndex.sticky` |
| B Shell nav | Global navigation (shipped `saas-sidebar`) | `layout.sidebar-width` (240px) / `layout.sidebar-collapsed` (64px), `theme.light.surface-sidebar` |
| C Screen header | Title (`typography.size.h2`, `typography.family.display`, `typography.weight.black`), tab strip `role=tablist`, `+ New Run` | `radius.md` tabs, active tab `theme.light.brand` + `theme.light.text-on-brand` |
| D Agent rail | Global agentic surface; proposals act on *current view* (run, schedule, stealth context read-only) | `layout.detail-panel-width` (400px) → 48px; `theme.light.surface-card`; `shadow.glass` floating |
| E KPI strip | runs/day · rows · avg duration · stealth pass rate (honest per-tile status) | `radius.md` tiles, `theme.light.surface-card`, `typography.family.mono` figures |
| F Run monitor | Virtualized run table, display states + inline per-step errors | `layout.table-row-height` (40px), `theme.light.danger`/`warning`/`success` chips + icon + text |
| G Schedules list | cron (mono) · next run · target workflow · enable toggle + gap banner | `typography.family.mono` cron cells; `theme.light.warning-bg` gap banner |
| H Stealth posture | Human-only admin cards H1–H4 with per-element honest status | `theme.light.surface-card`; masked values (`09` N-11); `theme.light.warning-bg` gap labels |
| I Run inspector | Drawer: live step audit + Cancel + receipt link | `layout.detail-panel-width`, `theme.light.surface-input` step rows, `typography.family.mono` selectors |
| J Status footer | Fail-closed indicators: policy-store, worker, scheduler gap, WS, tenant, locale | `theme.light.warning-bg` when degraded or gap-labeled |

## 4. Buttons & controls

| Control | Class | Behavior (shipped / `spec-only · gap`) |
|---|---|---|
| `+ New Run` | primary (`theme.light.brand`, `radius.full`) | Run form over selected template → `POST /v1/scraper/templates/{id}/run` or `POST /v1/scrape/start` (`live`) |
| Tab strip (Monitor/Schedules/Stealth) | tablist | `spec-only` view switch (this screen is forward) |
| `Inspect` (run row) | secondary | Opens drawer I; step audit polls `GET /v1/scraper/jobs/{job_id}/audit/live` (`live`) |
| `Cancel run` | danger-outline | `POST /v1/scrape/cancel` (`live`) — flips row to CANCELLED within one refresh + audit record |
| `Retry as new run` | secondary | `POST /v1/scrape/start` again — **new receipt**, never a silent retry (`spec-only` UI, route `live`) |
| `Receipt` (drawer) | secondary | Deep-link to screen 15 for the run's receipt/lineage (`spec-only` composition) |
| `New schedule` / `Edit` | primary/secondary | `POST`/`PATCH /v1/scraper/v2/schedules` (`live` CRUD) — **firing `spec-only · gap`** (§10) |
| Schedule `enabled` toggle | switch | `PATCH /v1/scraper/v2/schedules/{id}` (`live`) — toggling stores config only |
| `Pause all schedules` | secondary | Bulk enable=false loop over live CRUD (`spec-only` UI) |
| `Manage proxies` / `Generate fingerprint` | secondary | `/v1/scraper/v2/{proxies,fingerprints}` + `POST /fingerprints/generate` (`live`) — **human-only** (`06 §8`) |
| `Export evidence` | secondary | `spec-only` composition over `/v1/scraper/v2/exports` CRUD + audit (no delivery executor — §10) |
| `Audit live` (auto-refresh) | toggle | Polling on/off for the inspector; stale feed → `stale` badge (§6) |

## 5. Forms & fields

**Run form** (modal, `layout.modal-max-width` — parity `06 §5`): template (select), target URLs
(textarea, one per line), parameter overrides (per `TemplateParam`: name/type/required/default),
`run_mode` (sync/async). **Validation gate:** every template passes
`GET /v1/scraper/templates/validate` before run (`live`) — invalid templates cannot launch
(fail-closed at the run gate).
**Schedule form** (`spec-only · gap` UI over `live` CRUD): `cron_expr` (`typography.family.mono`),
`timezone`, `enabled`, target template or workflow, export destination (from
`/v1/scraper/v2/exports`). Honest banner inside the form: "records are stored; no scheduler fires
them yet (gap)". Unattended agent-drafted schedules render `pending-approval` until a human
decision (J4).
**Stealth admin forms** (human-only, `06 §8`): proxy entry (protocol/host/port, auth fields
**masked**, never echoed — N-11); fingerprint generate options (UA family, viewport, WebGL/canvas
noise). All values masked in inspector output; agents never receive these payloads (AC-06E-006).
**Validation**: schedule form validates cron_expr syntax client-side `[inferred]` (no server-side
cron parser exists to validate against — §10 gap); the honest error copy says so.

## 6. State matrix (all nine states, per `09 §8`)

| State | Rendering rule |
|---|---|
| **empty (queue empty)** | Monitor: editorial empty voice (`typography.family.editorial`, italic) "queue empty — nothing running" + agent-rail suggestion to draft a run; Schedules: "no schedules yet" + gap banner; Stealth: posture cards render with zero entries, never fabricated stats. |
| **loading** | Skeleton rows (`theme.light.surface-card-hover`, `motion.duration.slow` shimmer) + `aria-live="polite"` status. |
| **denied (403/401)** | Hard denial card: reason (`read:scraper` / tenant binding), request id, "no data shown". JWT↔`X-Tenant-ID` mismatch → 403 card citing `tenant-binding`. Never an empty list. |
| **degraded (policy-store down · worker degraded)** | Policy-store outage → fail-closed banner `theme.light.warning-bg`: "Governance unavailable — runs are denied"; no optimistic run rows (`09 §8`). **Worker degraded** (fleet-level, Temporal workers) → footer + banner "workers degraded — queued runs may stall"; `+ New Run` disabled; per-run status stays truthful (QUEUED stays QUEUED). |
| **partial-data (stale audit)** | Rows whose audit feed is stale show `stale` badge + last-sync timestamp; unreachable target URLs render as per-URL failures inside a successful job (parity `06 §6`). |
| **pending-approval** | Agent-drafted unattended schedules/runs carry `pending-approval` chip (`theme.light.warning-bg`) + "review in Approvals" link until a human decides (J4). |
| **conflict** | Two editors on one schedule → conflict banner with both revisions, `Amend` / `Overwrite` (typed confirm for overwrite). Cancel/retry are new receipts, never silent reverts. |
| **offline (WS offline)** | WS drop → footer "ws: disconnected" within `motion.duration.slow`; mutating buttons disabled; last audit snapshot remains labeled with capture time; reconnect retries at `motion.duration.deliberate`. |
| **long-text / i18n** | ES-EC/EN strings wrap at `spacing.4`; cron + selectors truncate with ellipsis + full value on focus (title + aria-label); locale dates; German-length labels wrap, never clip. |

## 7. Interactions + keyboard map

| Key | Action |
|---|---|
| `Cmd+K` | Command palette (global; deep-links `/admin/scraper/cloud?tab=…`) |
| `Cmd+Enter` | Run selected template / save schedule form |
| `Tab` / `Shift+Tab` | Focus order: A → B → C → E → F → G → D → I (drawer traps focus while open) |
| `↑` / `↓` (run row) | Move selection; `Enter` opens run inspector |
| `C` (focused run row) | Cancel run (confirm dialog; danger-outline) |
| `R` | Refresh monitor + audit now (also flips stale badges) |
| `Esc` | Close drawer / modal |
| `?` | Keyboard map overlay |

Mouse: row click opens inspector; toggle click on schedule `enabled` writes `PATCH` immediately
(undo toast, `motion.duration.fast`). Bulk row selection is `spec-only`.

## 8. Permission & tenant matrix

| Action | Tenant admin | Agent owner | Auditor | Agent (API principal) |
|---|---|---|---|---|
| Browse runs / audits / results | ✔ | ✔ | ✔ (own tenant) | ✔ if `read:*` + permitted tool |
| Start run / cancel run | ✔ (`write:jobs`) | ✔ (own) | ✖ | ✔ granted tool only (`execute:tool:voyant.scraper.task.run`, `execute:tool:scrape.fetch`, …) |
| Create/update schedules, exports, workflows (v2) | ✔ | ✔ own tenant scope | read-only | request only (draft) |
| **Proxies / fingerprints CRUD** | ✔ | ✖ | ✖ | ✖ **never** (anti-bot assets — `06 §8`) |
| **CAPTCHA / anti-bot config** | ✔ (human-only; **not implemented** — §10) | ✖ | ✖ | ✖ **never** |
| Bind credentials/secret for a target site | **human-only** (`09 §6`) | draft only | ✖ | ✖ **never sees secrets** |
| Export evidence pack | ✔ | ✔ | ✔ + export | ✖ |

Tenant rule: every route is tenant-scoped (`X-Tenant-ID` bound to JWT; mismatch 403). Cross-tenant
`job_id`/`schedule_id` → 404/403, never a leak.

## 9. AGENT CONTRACT (this screen)

- **Tools invocable here (registered names, via `POST /mcp-gateway/tools/call`):**
  `scrape.fetch|extract|ocr|deep_archive|parse_pdf|transcribe`, `voyant.scraper.templates.list|get|
  search|validate|run|generate|export|create`, `voyant.scraper.task.create|run|status`,
  `voyant.scraper.workflow.create|run`, `voyant.scraper.skill.list|execute` (`[partial]` — the skill
  executor mostly **simulates** step execution; only `template_run`/`task_create` sub-steps execute
  per inventory 2026-12-15), `voyant.scraper.ai.generate|match`, `voyant.scraper.stream`,
  `voyant.scraper.export`. Unpermitted tools are **invisible** — the UI renders exactly
  `GET /mcp-gateway/tools/list` (fail-closed, `09 §1`). Exact spellings pinned at implementation
  from `GET /mcp-gateway/tools/list` `[unverified]` reconciliation item (registry mixes
  `voyant.scraper.template.*` / `voyant.scraper.templates.*` variants).
- **Approval-required:** any agent-drafted schedule/export/workflow that would run unattended (J4)
  — and note the gate is *designed-forward*: no scheduler fires jobs today (§10); any workflow
  touching `login` steps (credentials — human binds secrets).
- **Forbidden moves:** agents never see, set or echo secrets/credentials, proxy entries or
  fingerprint assets; never approve their own request (self-grant affordance hidden — AC-AG-003);
  never bypass `GET /v1/scraper/templates/validate`; never silently retry a denied call (gateway
  DENY is terminal per call); never render an unpermitted tool.
- **Receipts:** every gateway invocation returns `audit_id` (`InvokeResult.as_dict`); one lineage
  edge per allowed call (`action:mcp-tool.<name>` → `app:mcp-session.<session>`); denied calls emit
  no lineage (the tool never ran). Run receipts land in screen 15 where the human reviews them.

## 10. API bindings (verified against mounted routers, inventory 2026-12-15)

Mount note: **all scraper routers mount under the `/v1/` prefix** (`POST /v1/scrape/start`,
`GET /v1/scraper/jobs/{id}/audit/live`); `06 §10` lists the same routers without the prefix.

| Mount | Verified routes | Status | Used by |
|---|---|---|---|
| `/v1/scrape` (`scrape_router`) | POST `/start` `/extract` `/fetch` `/deep_archive` `/ocr` `/parse_pdf` `/transcribe` `/cancel`; GET `/status/{job_id}` `/result/{job_id}` `/metrics/{job_id}` `/health` (12) | `live` | `+ New Run`, Cancel, KPI per-job metrics, footer health |
| `/v1/scraper` (`template_router`) | GET `/templates` `/templates/categories` `/templates/search` `/templates/validate` `/templates/{template_id}` `/templates/{template_id}/preview` `/jobs` `/jobs/{job_id}/audit` `/jobs/{job_id}/audit/live` `/jobs/{job_id}/results` (10); POST `/templates/{template_id}/run` (1) | `live` | Run monitor feed, run inspector live audit, run form |
| `/v1/scraper/v2` (`scraper_v2_router`) | 40 tenant-scoped CRUD routes: `/proxies` ×5, `/fingerprints` ×6 (incl. `POST /fingerprints/generate`), `/runs` ×5, `/schedules` ×5, `/exports` ×5, `/agent-skills` ×5, `/workflows` ×5 + `/steps` ×4 | `live` storage — **schedules `spec-only · gap`**, runs = bookkeeping only | Schedules list, stealth admin (human-only), exports records |
| WebSocket | `ws/scraper/visual/` (`ScraperConsumer`) · `ws/scraper/` (`VoyantConsumer`) | `live` | Footer WS status; offline state (§6) |
| Stealth provenance | Octopus arms layer (ARM-2 `playwright-stealth`/`stealth_async` + browser-action DSL; ARM-3 `curl-cffi` TLS/JA3 `chrome124` + camoufox + optional proxy) | `live` code, **not routed from this screen's fetch path** | H4 read-only provenance card |

**Gap register (honest, per inventory 2026-12-15):**
- **Scheduler not implemented (06e core):** `ScrapeSchedule` (cron_expr, timezone, enabled) and
  `/v1/scraper/v2/schedules` CRUD exist, but **no cron parser/beat/worker reads these fields and
  fires jobs** — storage-only dead config. The schedules surface is `spec-only · gap` over `live`
  CRUD; "next run" renders `—` (computed schedule time may show as `[inferred]` preview only).
  Unattended-run approval gates (J4) are designed for when the scheduler lands — and stay
  non-executing until then.
- **Stealth wiring:** `ProxyManager` (rotation, health, back-off) and `BrowserFingerprint`
  (UA/viewport/WebGL/canvas noise) are **fully implemented but not wired** into any fetch/browser
  path (zero call sites). The standard `ScrapeWorkflow` fetch path is plain Chromium, static UA, no
  proxy/fingerprint. Real stealth exists only in the Octopus arms (H4). Stealth posture elements
  are marked individually: proxy pool `engine live / wiring gap`; fingerprints `generator live /
  application gap`; **CAPTCHA solving does not exist** (deliberately removed per v4.0 spec) — no
  solve-rate is ever rendered live; any % is `[unverified]` design target.
- **Parallelism scope:** Temporal gives durable/retryable distributed execution at **fleet level**
  (multiple jobs); a single job iterates its URLs **sequentially** in one workflow — no chunked
  per-job fan-out (the only parallel fetch fan-out today is deep-research, a separate subsystem).
  The "parallel workers" KPI is fleet-level `[inferred]` client-side math; `/v1/scraper/v2/runs` is
  CRUD bookkeeping only (execution never creates `ScrapeRun` rows) and cannot back a runs KPI.
- **KPI aggregation:** no aggregate endpoint exists — tiles computed client-side from
  `/v1/scraper/jobs` + `/v1/scrape/metrics/{job_id}` `[inferred]`; tile math pinned at
  implementation. Stealth pass rate has **no live source** → tile renders `spec-only · gap`.

## 11. Benchmark traceability (`research/leading-systems-benchmark.md` · `08-PALANTIR-BENCHMARK.md` §8) + why-we-differ

| Requirement ID | Screen surface | Benchmark anchor | Why we differ |
|---|---|---|---|
| VOY-UIUX-F-06E-01 | Run monitor (RUNNING/OK/FAILED/CANCELLED/QUEUED + inline errors) | §1 Octoparse "Cloud scaling: parallel runs" — CLONE+AGENTIC · `08-PALANTIR-BENCHMARK` §8 #20 transactional syncs aborted-txn semantics — CLONE | Per-step inline errors are machine-readable (agent rail reads the same feed); a failed step aborts the job transactionally with its own receipt |
| VOY-UIUX-F-06E-02 | Run inspector + live audit + Cancel | §1 "Auditable step-by-step workflow" — CLONE · `08 §8` #18 Audit Explorer w/ self-logged searches — CLONE+AGENTIC | Live-polled `audit/live` + cancel writes a receipt; kill is human/agent-at-parity within grants |
| VOY-UIUX-F-06E-03 | KPI strip (runs/day · rows · avg duration · stealth pass) | §5 Grafana/Datadog RED stat tiles — CLONE | Tiles fail honest (`spec-only · gap` / `unavailable`) — the stealth tile admits it has no live source |
| VOY-UIUX-F-06E-04 | Schedules list + toggles | §1 "schedules 'while you sleep'" — CLONE+AGENTIC | Unattended runs are approval-gated (J4) **and** we label the scheduler gap instead of implying a firing cron |
| VOY-UIUX-F-06E-05 | STEALTH POSTURE card | §1 "Stealth cloud browsers (proxies · fingerprints · CAPTCHA)" — CLONE (restricted) | Human-only admin (`06 §8`), per-element honest status (wiring/application gaps named), no fabricated CAPTCHA solve-rate |
| VOY-UIUX-F-06E-06 | `pending-approval` chips + Approvals link | §4 exceed matrix "Agent drafts → human approves" · §0 dual-drive law | Agents never approve their own requests (AC-AG-003); human-created items skip drafting but never the gate for agent-drafted unattended items |
| VOY-UIUX-F-06E-07 | Receipts on run/cancel/retry | §4 "Receipts + undo ledger" — EXCEED vs all | Forward-only receipts; cancel/retry are new receipts, never silent reverts |
| VOY-UIUX-F-06E-08 | Fail-closed states (policy-store, worker, WS, stale, empty) | §0 denial lane + §4 fail-closed policy engine · `08 §8` #8 health checks w/ severity escalation — CLONE | Runs are *denied* when governance is down — not optimistically rendered |

**Peer class + Octoparse clone face (research §2.1, §2.2):** this screen is the **Octoparse clone
face** of cloud collection — "cloud scaling: parallel runs" and "schedules while you sleep" (§1) —
while the **Databricks-class integration** supplies the orchestration spine (Lakeflow Jobs-class
durable runs, Unity Catalog lineage). Peer status per §2.2 "Cloud jobs, runs while you sleep"
(Octoparse cloud scaling class): **`gap`** — honesty note: cron is storage-only, **no runner fires**
(scheduler runner is a known gap, kept visible in §10); per §2.1 "Lakeflow Jobs + Table Update
Triggers" is **MISSING** in Voyant (the RFP closes it) and "Serverless compute" is **`partial`**
(Temporal cloud runs live; compute abstraction unpinned). This screen implements
`08-PALANTIR-BENCHMARK` §8 must-clone **#8, #18, #20** (health escalation, forensic audit,
transactional syncs) at CLONE+AGENTIC fidelity.

**Where we exceed:** Octoparse automates cloud collection; Voyant governs it — approval-gated
unattended runs, receipts on every run, human-only anti-bot assets, and a screen that reports its
own unimplemented parts (scheduler, stealth wiring, CAPTCHA) instead of marketing them.

## 12. Flows — `VOY-DESIGN-10` J4 (unattended runs) + DUAL-DRIVE Mermaid

```mermaid
flowchart TD
  AG[Agent rail - draft schedule or start run via granted tools] --> PB[pending-approval chip + approvals item]
  PB --> G{Human decision - J4 gate}
  G -->|approve - requester is not actor| SCH[Schedules CRUD record - storage-only gap]
  G -->|amend or reject| AG
  G -->|requester is the actor| RS[REJECT-SELF - affordance hidden - no self-approval]
  HU[Tool-sheet New schedule or Edit or enabled toggle] --> SCH
  HU2[Tool-sheet + New Run - run form] --> V{templates validate}
  V -->|INVALID fail-closed| VN[Run denied - validation error shown]
  V -->|VALIDATED| RUN[Run - scrape start or templates template_id run - Temporal]
  SCH -.->|when scheduler lands - gap today| RUN
  RUN --> INS[Tool-sheet Inspect - live step audit]
  INS --> CR[Tool-sheet Cancel run - new receipt]
  INS --> RT[Tool-sheet Retry as new run - new receipt]
  INS --> RCP[Tool-sheet Receipt - deep-link to ledger 15]
  RUN --> REC[Receipts + lineage to screen 15]
  PS[Tool-sheet Pause all schedules] --> SCH
  ST[Tool-sheet Manage proxies or Generate fingerprint] --> HO[Human-only anti-bot admin - absent from agent lane]
  EX[Tool-sheet Export evidence] --> EXP[Export record - delivery spec-only gap]
  P{Policy store reachable} -->|down fail-closed| PD[Runs denied - degraded banner]
  PD -.-> REC
  W{Worker healthy} -->|degraded fail-closed| WD[New Run disabled - queued stay QUEUED]
  WD -.-> REC
```

- Lane rule: human-created schedules bypass *agent drafting* but never bypass the approval gate for
  unattended **agent-drafted** items; both lanes end in the same transactional run semantics
  (aborted-txn parity `08 §3`) and the same receipt ledger.
- Honest edge: the `schedules → unattended run` edge is dashed because **no scheduler executes it
  today** (§10 gap register) — the flow is the design contract for when the scheduler lands.
- J1/J8 coupling: run receipts and rows surface in Mission Control, lineage and search (YACHAQ
  provenance); the agent rail can propose "extract this run's rows into the ontology".

**Agent lane (flagship):**

```mermaid
sequenceDiagram
  actor H as Human Operator
  actor A as Agent operator role
  participant G as MCP gateway
  participant S as Screen 06e
  participant L as Receipts ledger 15
  H->>A: start precios-ec run now and draft a nightly schedule
  A->>G: voyant.scraper.task.run - within grants
  G-->>A: audit_id + job queued then RUNNING
  A->>G: voyant.scraper.workflow.create - schedule draft
  G-->>A: audit_id + schedule draft pending-approval
  A->>S: run row + live step audit + pending-approval schedule
  Note over A,H: REJECT-SELF — the agent can never approve its own unattended schedule
  H->>S: Inspect run then approve schedule in approvals 14
  S->>L: run receipt + schedule-grant receipt - actor=human
  S->>L: step audit + lineage edges - same shape both lanes
```

**Human lane (parity — same artifact + receipt shape):**

```mermaid
sequenceDiagram
  actor H as Human Data Engineer
  participant S as Screen 06e
  participant G as API scrape + scraper routers
  participant L as Receipts ledger 15
  H->>S: tool-sheet + New Run - run form
  S->>G: templates validate then POST scrape start
  G-->>S: job + live step audit
  H->>S: Inspect then Cancel run
  G-->>S: status CANCELLED within one refresh
  S->>L: cancel receipt - actor=human - identical shape to agent lane
  H->>S: Retry as new run
  S->>L: new run receipt - never a silent retry
  H->>S: Manage proxies - human-only anti-bot admin
  S->>L: stealth admin receipt - values never rendered
```

Lane rule: both lanes produce the **identical run/schedule artifact schema and receipt shape**
(parity `17 §1.1`); only the actor field differs. Anti-bot asset admin exists solely in the human
lane (`06 §8`), and REJECT-SELF (AC-AG-003) binds both lanes equally (§9).

## 13. Accessibility (WCAG 2.2 AA)

- Focus ring: `border.width.focus-ring` (2px) `theme.light.border-focus` + 2px offset, always
  visible (2.4.7); drawer traps focus and restores it on close.
- Color never the only signal (1.4.1): run status = color + icon + text (RUNNING/OK/FAILED/
  CANCELLED/QUEUED labels); gap banners = icon + label + text (`spec-only · gap`).
- Contrast: body text `theme.light.text-primary` on `theme.light.surface-card` (AA); brand text via
  `theme.light.brand-text` / `theme.dark.brand-text` (2-step ramp).
- Live regions: audit updates announce via `aria-live="polite"`; fail-closed/degraded banners use
  `role="alert"`. Dialogs `role="dialog"` `aria-modal="true"` + focus trap + `Esc`; tables
  `role="table"` with `aria-label`.
- Motion: `motion.duration.*`; `prefers-reduced-motion: reduce` → `motion.duration.reduced`
  (2.3.3 / 2.2.2). Audit polling pauses when tab hidden. Targets ≥24×24 CSS px (2.5.8).
- Privacy rendering: proxy auth and any credential fields are masked with a mask badge (N-11) and
  never appear in inspector output, tooltips or `aria-label`s.

## 14. Telemetry + acceptance criteria

Telemetry (to `/alerting` + audit): `scraper.run.started|succeeded|failed|cancelled`,
`scraper.run.step.duration_ms`, `scraper.schedule.created|updated|toggled|gap_label_shown`,
`scraper.stealth.admin_changed` (human-only event), `scraper.kpi.unavailable`,
`scraper.audit.stale`, `scraper.worker.degraded`. Every event carries tenant, actor (user/agent),
`job_id`/`schedule_id`; agent events carry `audit_id`.

| AC | Statement |
|---|---|
| AC-06E-001 | Every run row links a step audit from `/v1/scraper/jobs/{job_id}/audit`; a failed step shows its inline error and marks the job aborted at that step — never a bare "failed" (parity `08 §3`). |
| AC-06E-002 | The inspector's live audit updates from `GET /v1/scraper/jobs/{job_id}/audit/live`; a stale feed renders the `stale` badge + last-sync time (partial-data), never silently frozen numbers. |
| AC-06E-003 | `POST /v1/scrape/cancel` on a running run flips the row to CANCELLED within one refresh and writes an audit record (parity `06 AC-06-004`). |
| AC-06E-004 | KPI tiles are computed only from verified feeds (`/v1/scraper/jobs`, `/v1/scrape/metrics/{job_id}`); the stealth pass-rate tile renders `spec-only · gap` with no live-source claim — never a fabricated % (N-02). |
| AC-06E-005 | The schedules list and form carry the `spec-only · gap: scheduler not implemented (storage-only)` label; "next run" renders `—`, and no affordance implies a cron fires. |
| AC-06E-006 | Stealth posture assets (proxy pool, fingerprints, CAPTCHA state) are invisible to agent principals and never rendered in agent context; human-only admin is labeled (`06 §8`); CAPTCHA shows "not implemented", never a solve rate. |
| AC-06E-007 | An agent-drafted unattended schedule/run renders `pending-approval` until a human decision lands in `/approvals`; an agent principal cannot approve its own request (AC-AG-003 — affordance hidden + service-enforced). |
| AC-06E-008 | Cancel and retry each write a new receipt into screen 15; the ledger is forward-only (no silent revert) and both lanes produce identical receipt shapes. |
| AC-06E-009 | Policy-store outage renders the fail-closed banner and denies run creation; worker degradation disables `+ New Run` and labels queued runs truthfully; no optimistic rows (parity `06 AC-06-006`). |
| AC-06E-010 | WS drop marks the footer offline within `motion.duration.slow`, disables mutating controls, and restores without losing monitor selection or the open inspector's last audit snapshot. |
