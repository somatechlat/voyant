# VOY-UIUX-F-06 — Scraper Console (Template Browser · Job Monitor · Visual Browser-Canvas Builder)

**Compliance:** ISO/IEC/IEEE 29148:2018 · ISO 9241-11 · ISO 9241-210 · ISO/IEC 25010:2023 · WCAG 2.2 AA
**Status:** Screen specification of record. Live API spine = `/scrape`, `/scraper`, `/scraper/v2` (40 tenant-scoped CRUD routes) + `ws/scraper/visual/`. Shipped UI: `dashboard/src/views/view-scraper{,-base,-tabs,-types}.ts` + `dashboard/src/components/voyant-browser-canvas.ts` (partial — see §10 gaps). Forward pieces tagged `spec-only`. **Merged 2026-12-16 (SCREEN-PRUNE P-01/P-02):** this console absorbs `06a` (Hub intake tab) and `06e` (Runs + Schedules tabs + stealth/evidence honesty surface); every `VOY-UIUX-F-06A-*`/`AC-06A-*` and `VOY-UIUX-F-06E-*`/`AC-06E-*` ID is re-homed here **unchanged** (§1.2 register, §14 ACs). Console tab strip: **Hub · Templates · Builder · Jobs · Runs · Schedules · Results** — Hub/Runs/Schedules are forward tabs (UI `spec-only`) over `live` feeds.
**Parent docs:** `docs/design/09-AGENTIC-ADMIN.md` (§6 connector minting) · `docs/design/08-PALANTIR-BENCHMARK.md` (§3 Data Connection) · `docs/design/10-FLOWS.md` (J4).
**Tokens:** `docs/design/tokens/voyant-tokens.json` referenced **by name only** — raw hex is a gate violation.

---

## 1. Purpose + user stories

The Scraper Console is the tenant-scoped surface where web data enters Voyant: browse/validate
**templates**, run them as **jobs** with a step-level audit trail, and author workflows in the
**visual browser-canvas builder** (live Playwright page + pick-and-place steps). Every run is a
job with receipts — it feeds lineage like any other ingestion.

**Merged surfaces (P-01/P-02):** the **Hub** tab is the intent-first intake — paste a URL or
describe the data you need and land on 06b templates or 06c Web Agent (quick-starts, honest
three-pillar status, KPI strip, needs-you INBOX, receipt-derived checklist). The **Runs** tab is
the run monitor + run inspector + evidence surface (RUNNING/OK/FAILED/CANCELLED/QUEUED, per-step
inline errors, live audit, cancel/retry receipts). The **Schedules** tab is a thin summary that
links **screen `19` as sole scheduler authority** (O-23) — never a second writer. The **stealth
posture** card is human-only admin with per-element honest status. Every merged action is
documented for both lanes (VOY-UIUX-D-01, §1.1).

- **US-06-A** *Data engineer:* "As a data engineer, I browse the template catalog, preview a template's workflow and parameters, and run it against a URL so I don't rebuild known scrapers."
- **US-06-B** *Operator:* "As an operator, I watch a job's step audit live (fetched pages, bytes, errors) and cancel a run that is going wrong."
- **US-06-C** *Agent (operator role):* "As an agent with `execute:tool:voyant.scraper.*` grants, I draft a workflow and schedule; a human reviews before it may run unattended (J4)."
- **US-06-D** *Auditor:* "As an auditor, I open any job's audit + results and export the evidence; I never see credentials."
- **US-06-E** *Builder author:* "As an author, I load a page in the browser canvas, pick elements to build navigate/click/extract steps, and export the workflow JSON."
- **US-06A-A…E (re-homed, P-01):** analyst states an intent and lands prefilled in 06b/06c · operator drills KPI → failing job step audit · agent posts needs-you items with receipt links · new-tenant admin gets the editorial empty state + real checklist · auditor sees agent-vs-human lane attribution and shared receipts.
- **US-06E-A…F (re-homed, P-02):** operator watches the run monitor and cancels a wrong run · data engineer defines a schedule and is told honestly no cron fires yet · agent drafts unattended runs/schedules that stay `pending-approval` (J4) · tenant admin administers stealth posture (human-only) · auditor exports evidence without seeing credentials · IC reads worker degradation and cancels queued/running runs, every decision receipted.

### 1.1 DUAL-DRIVE (VOY-UIUX-D-01) — agent lane / human lane / meeting points

| Lane | Surface on this screen | Powers | Limits |
|---|---|---|---|
| Agent-driven | Agent rail proposals + granted tool calls via `POST /mcp-gateway/tools/call` — `scrape.fetch\|extract\|ocr\|parse_pdf\|transcribe\|deep_archive`, `voyant.scraper.templates.*`, `voyant.scraper.task.create\|run\|status`, `voyant.scraper.workflow.create\|run`, `voyant.scraper.ai.generate\|match` | drafts workflows + schedules, runs/monitors/cancels jobs within grants, proposes templates (honesty: `templates.run` is a no-op, `skill.execute` partial, `ai.*` deterministic keyword scoring — plan provenance labeled, model lane = LLM (configurable, System Settings)) | REJECT-SELF (AC-AG-003): never approves its own grant request; secrets/credentials never — binding is human-only (`09` §6); proxies/fingerprints never (anti-bot assets); never bypasses `templates/validate` (fail-closed run gate); DENY is terminal |
| Human-driven | Same artifacts at parity — template browser + run form, browser-canvas builder (pick → selectors), Jobs/Results, Schedule/Export/Agent-skill forms | authors + runs the same workflows, cancels jobs, binds credentials (human-only), administers proxies/fingerprints (human-only), exports evidence packs | unattended agent drafts still pass approval gates (J4) |

**Where the lanes meet:** **approval gates** — agent-drafted schedules/exports, any workflow with
`login` steps, and destructive deletes route to `/approvals` (screen 14) before unattended runs (J4);
**shared receipts** — every gateway call returns `audit_id` + one lineage edge per allowed call, and
both lanes read the same step audit (`/scraper/jobs/{id}/audit`) and write the same run receipts —
one truth, two drivers (screen 15). Merged surfaces keep the same shape (P-01/P-02): the agent
drafts hub quick-start configs, run configs and schedule drafts within grants and never acks a
human's needs-you item; the human runs, decides and administers stealth assets (never the agent).

**Scheduler seam (O-23 — normative):** screen `19` is the **sole scheduler authority**; the
Schedules tab is a summary + deep link only. Every ScrapeSchedule-backed schedule surface in this
suite carries the canonical scheduler label — `implemented · in-repo runner (SchedulerRunner.tick ·
exactly-once via ScheduleFiring unique slot)` (FLIP 2026-12-17, PKG-W1; pre-fix record (kept):
`spec-only · gap: scheduler not implemented (storage-only)` — pre-W1 law, superseded) — identical
to `19`'s string (owner-defined), plus the standard clause `target: Kestra via PKG-W1 adapter
(not shipped) · flows created disabled: true · trigger-enable = approval item` until the PKG-W1
adapter ships. Next-fire renders `—` until a human enable decision is applied and the wire
`next_fire_utc` afterwards (AC-19-015 — no firing claim without a decision; SR-08 never fabricates
a time). Trigger-enable is an **approval item** (14, J4): agents may only create flows
`disabled: true`.

### 1.2 Requirement register (shall) — re-homed `06A`/`06E` requirements (P-01/P-02)

`VOY-UIUX-F-06-01…06` remain the console's own requirements (§11 rows, ACs §14). The rows below
moved from `06a`/`06e` with their IDs unchanged and their statements intact (O-23 updates noted).

| ID | Requirement (shall) | AC |
|---|---|---|
| VOY-UIUX-F-06A-01 | The hub shall accept an intent (pasted URL or free-text description) and route it to template search (06b) or Web Agent intake (06c) with the intent preserved | AC-06A-008 |
| VOY-UIUX-F-06A-02 | The Hub shall offer use-case quick-starts (product prices · business leads · SERP monitoring · documents/PDF) that deep-link prefilled into 06b/06c | AC-06A-008 |
| VOY-UIUX-F-06A-03 | The three pillars (Web Agent · Stealth Browsers · Cloud Scaling) shall render honest capability status; unimplemented capabilities carry `spec-only · gap` labels and no actionable CTA | AC-06A-006 |
| VOY-UIUX-F-06A-04 | The KPI strip and recent-jobs table shall be computed only from verified feeds; failed feeds render `unavailable`, never fabricated numbers | AC-06A-002 |
| VOY-UIUX-F-06A-05 | The INBOX shall group items into **needs-you** and **receipts & updates**, each deep-linking to its decision or evidence surface | AC-06A-004, AC-06A-005 |
| VOY-UIUX-F-06A-06 | The getting-started checklist shall reflect per-tenant real progress and never claim a step done without its receipt | AC-06A-010 |
| VOY-UIUX-F-06E-01 | The run monitor (Runs tab) shall render runs with display states RUNNING/OK/FAILED/CANCELLED/QUEUED (mapped to `running`/`succeeded`/`failed`/`cancelled`/`queued`) and per-step inline errors — never a bare "failed" (aborted-txn parity `08 §3`) | AC-06E-001 |
| VOY-UIUX-F-06E-02 | The run inspector shall stream the live step audit (`GET /v1/scraper/jobs/{job_id}/audit/live`) and offer `Cancel` (`POST /v1/scrape/cancel`) on running runs | AC-06E-002, AC-06E-003 |
| VOY-UIUX-F-06E-03 | The KPI strip (runs/day, rows, avg duration, stealth pass rate) shall be computed only from verified feeds; tiles without a live source render `spec-only · gap` / `[unverified]`, never fabricated numbers | AC-06E-004 |
| VOY-UIUX-F-06E-04 | The Schedules tab shall render cron_expr, timezone, next-run `—`, target workflow and enable toggles; it links `19` as sole scheduler authority (O-23) and carries the shared gap string (§1.1) — no affordance may imply a cron fires | AC-06E-005 |
| VOY-UIUX-F-06E-05 | The STEALTH POSTURE card shall be human-only admin (proxy pool, fingerprints, CAPTCHA state); agents never see or edit these assets, and unimplemented elements carry honest gap labels | AC-06E-006 |
| VOY-UIUX-F-06E-06 | Unattended agent-drafted runs/schedules shall remain `pending-approval` until a human decision lands (J4); agents never approve their own requests | AC-06E-007 |
| VOY-UIUX-F-06E-07 | Both lanes shall write the same receipts into screen 15; a cancel/retry is a new receipt, never a silent revert | AC-06E-008 |
| VOY-UIUX-F-06E-08 | Fail-closed states (policy-store down → runs denied, worker degraded, WS offline, stale audit, queue empty) shall render per §6 with no optimistic rows | AC-06E-009, AC-06E-010 |

## 2. High-fidelity annotated mock (shell nav + agent rail + canvas)

```
┌────────────────────────────────────────────────────────────────────────────────────────────────┐
│ A  SHELL TOP BAR  · tenant switcher · X-Tenant-ID bound (403 on JWT mismatch) · Cmd+K · ES/EN    │
├───────────────┬──────────────────────────────────────────────────────────────┬─────────────────┤
│ B  SHELL NAV  │ C  SCREEN HEADER                                             │ D  AGENT RAIL   │
│ (saas-sidebar,│  Scraper                          [Live ●] [+ New Run]        │ (global, always │
│  width        │  Templates · Builder · Jobs · Results   (role=tablist)        │  acts on view)  │
│  layout.      │──────────────────────────────────────────────────────────────│─────────────────┤
│  sidebar-     │ E  CANVAS — Builder tab (active)                             │ ▸ "Draftear      │
│  width)       │ ┌───────────────┬─────────────────────────────┬────────────┐ │   workflow para │
│  Dashboard    │ │ E1 STEP       │ E2 BROWSER CANVAS             │ E3 STEP    │ │   este sitio"   │
│  Jobs         │ │ PALETTE       │ ┌───────────────────────────┐ │ INSPECTOR  │ │ [Proponer]      │
│  Sources      │ │ Navigate  [+] │ │ URL: [https://example.com]│ │ Step 3 of 5│ │─────────────────│
│  Governance   │ │ Click     [+] │ │ [Go] [Reload] [Screenshot]│ │ action:    │ │ Últimas         │
│  Capsules     │ │ Scroll    [+] │ │───────────────────────────│ │ extract    │ │ propuestas      │
│  Ontology     │ │ Wait      [+] │ │  (live page via ws://      │ │ selectors: │ │ · workflow      │
│  Audit Log    │ │ Extract   [+] │ │   scraper/visual/ —        │ │  title: h1 │ │   "precios-ec"  │
│  SQL Console  │ │ EnterText [+] │ │   screenshot stream +      │ │  price: .p │ │   [Revisar]     │
│  Search       │ │ Hover     [+] │ │   element pick overlay)    │ │ [Test step]│ │─────────────────│
│  Scraper ◄    │ │ Paginate  [+] │ │                           │ │ [Delete]   │ │ Contexto        │
│  Settings     │ │ Screenshot[+] │ │ ┌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌┐ │ └────────────┘ │ en vista:       │
│  Tenants      │ │ Condition [+] │ │ ┊ picked element .price ┊ │ F WORKFLOW       │ Builder canvas  │
│  Agents       │ │ Loop      [+] │ │ └╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌╌┘ │ 1 Navigate /home │ + job 8f21      │
│  MCP Playground│ │ Login     [+] │ └───────────────────────────┘ 2 Click  .next  │ [Aplicar]       │
│  Approvals    │ ├───────────────┤  G WORKFLOW STEP LIST          3 Extract h1,.p  │                 │
│  …            │ │ saved:        │  (reorder ↑↓ · per-step test)  4 Paginate ×3   │                 │
│               │ │ "precios-ec"  │  [Export JSON] [Import JSON]   5 Wait 2000ms   │                 │
├───────────────┴─┴───────────────┴──────────────────────────────────────────────┴─────────────────┤
│ H  STATUS FOOTER · policy-store: OK · jobs running: 2 · ws/scraper/visual: connected · es-EC        │
└────────────────────────────────────────────────────────────────────────────────────────────────────┘
```

Tab strip maps 1:1 to the shipped view (`view-scraper.ts`: Templates · Builder · Jobs · Results).
**Merged tab strip (P-01/P-02):** Hub · Templates · Builder · Jobs · Runs · Schedules · Results —
Hub/Runs/Schedules are forward tabs (UI `spec-only`, feeds `live`) whose absorbed surfaces are
annotated below (mocks transcribed intact from `06a`/`06e`):

```
┌────────────────────────────────────────────────────────────────────────────────────────────┐
│ TAB: HUB (from 06a — intent-first intake)                                                  │
│  E INTENT BAR — "Paste a URL or describe the data you need" [Find templates] [Ask Web Agent]│
│  F QUICK-STARTS [Product prices] [Business leads] [SERP monitoring] [Docs]                 │
│  G PILLARS: Web Agent live → 06c · Stealth spec-only · gap · Cloud spec-only · gap         │
│  H KPI STRIP: rows · jobs running · success rate · templates (drill → Runs; feeds honest)  │
│  I ENTRY LINKS: [Template Gallery 06b] [Web-Data catalog 21]                               │
│  J RECENT JOBS → Runs · K INBOX needs-you / receipts & updates · L CHECKLIST (receipt-led) │
├────────────────────────────────────────────────────────────────────────────────────────────┤
│ TAB: RUNS (from 06e — run monitor + evidence surface)                                      │
│  E KPI STRIP: runs/day · rows · avg duration · stealth pass [gap] (verified feeds only)     │
│  F RUN MONITOR: RUNNING · OK · FAILED · CANCELLED · QUEUED + per-step inline errors        │
│  I RUN INSPECTOR: live step audit · [Cancel run] [Retry as new run] [Receipt → 15]         │
├────────────────────────────────────────────────────────────────────────────────────────────┤
│ TAB: SCHEDULES (from 06e — thin summary; 19 = sole scheduler authority, O-23)              │
│  cron (tz) · next — · workflow · unattended chip · enabled toggle · shared gap string      │
├────────────────────────────────────────────────────────────────────────────────────────────┤
│ SURFACE: STEALTH POSTURE — HUMAN-ONLY ADMIN · agents never see or edit these assets        │
│  proxy pool: engine live / wiring gap · fingerprints: generator live / application gap     │
│  CAPTCHA solving NOT IMPLEMENTED (deliberately removed per v4.0 spec) — never a solve rate │
└────────────────────────────────────────────────────────────────────────────────────────────┘
```

## 3. Layout regions (→ tokens)

| Region | Purpose | Geometry / tokens |
|---|---|---|
| A Shell top bar | Tenant switcher, command palette, i18n, WS status | `layout.content-padding`, `theme.light.surface-elevated`, `zIndex.sticky` |
| B Shell nav | Global navigation (shipped `saas-sidebar`) | `layout.sidebar-width` (240px) / `layout.sidebar-collapsed` (64px), `theme.light.surface-sidebar`, `typography.letterSpacing.micro` on labels |
| C Screen header | Title (`typography.size.h2`, `typography.family.display`, `typography.weight.black`), tab strip `role=tablist`, primary CTA | `radius.md` tabs, active tab `theme.light.brand` + `theme.light.text-on-brand` |
| D Agent rail | Global agentic surface; proposals act on *current view* (canvas, job, template) | `layout.detail-panel-width` (400px) collapsed to 48px; `theme.light.surface-card`; `shadow.glass` when floating |
| E1 Step palette | Builder actions: navigate, click, scroll, wait, extract, enter_text, hover, paginate, login, screenshot, condition, loop (shipped `_stepLabel`) | `spacing.2` gaps, `radius.full` chips |
| E2 Browser canvas | `voyant-browser-canvas` — screenshot stream over `ws/scraper/visual/`, element-pick overlay | `surface-inverse` backdrop, `border.width.focus-ring` on picked element |
| E3 Step inspector | Per-step fields (action, url, selector, text, times, wait_ms, amount, direction, selectors) | `theme.light.surface-input`, `typography.family.mono` for selectors |
| F/G Workflow list | Ordered steps with ↑↓/remove (shipped), per-step test, export/import JSON | `layout.table-row-height` (40px) rows |
| H Status footer | Fail-closed indicators: policy store, WS link, tenant, locale | `theme.light.warning-bg` when degraded |
| Hub intake (merged 06a) | Intent bar, quick-start chips, three pillars w/ honest status, KPI strip, entry links, recent jobs, needs-you INBOX, receipt-derived checklist | `theme.light.surface-input` + `radius.full` chips; tile grid; `.inbox-panel` pattern; editorial empty voice |
| Run monitor + inspector (merged 06e) | Virtualized run table (display states + inline per-step errors); drawer: live step audit + Cancel/Retry/Receipt | `layout.table-row-height` rows; status = icon + text chips; `layout.detail-panel-width` drawer |
| Schedules summary (merged 06e) | cron (mono) · next `—` · target workflow · enable toggle + gap banner linking `19` (O-23) | `typography.family.mono` cron cells; `theme.light.warning-bg` gap banner |
| Stealth posture (merged 06e) | Human-only admin cards (proxy pool, fingerprints, CAPTCHA state) with per-element honest status | `theme.light.surface-card`; masked values (N-11); gap labels `theme.light.warning-bg` |

## 4. Buttons & controls

| Control | Class | Behavior (shipped / `spec-only`) |
|---|---|---|
| `+ New Run` | primary (`theme.light.brand`, `radius.full`) | Opens run form over selected template → `POST /scraper/templates/{id}/run` (shipped) |
| Tab strip (Templates/Builder/Jobs/Results) | tablist | Shipped `_switchTab` |
| Step palette `[+]` | secondary chips | Shipped `_addStep` (appends to `builderSteps`) |
| `Export JSON` / `Import JSON` | secondary | Shipped `_exportWorkflow` (clipboard) / `_importWorkflow` — **client-side only** |
| `Save workflow` | primary | `spec-only` — workflow persistence/export authoring is owned by **06d** (O-37, one Save semantics): this console deep-links `Editar workflow → 06d`; persist target `POST /scraper/v2/workflows` is not called by the shipped UI |
| `Test step` | secondary | Runs one step through `ws/scraper/visual/` action (`extract`/`click`/…) — partial (canvas sends actions; per-step test is `spec-only`) |
| `Cancel job` | danger-outline | `POST /scrape/cancel` (shipped API; Jobs tab wiring partial) |
| `Audit live` | secondary | `GET /scraper/jobs/{job_id}/audit/live` (shipped polling) |
| `Download results` | secondary | `GET /scrape/result/{job_id}` + `/scraper/jobs/{job_id}/results` (shipped) |
| `Schedule` / `Export target` / `Agent skill` | secondary | `spec-only` UI over live `/scraper/v2/{schedules,exports,agent-skills}` CRUD |
| `Proxies & fingerprints` admin | secondary | `spec-only` UI over live `/scraper/v2/{proxies,fingerprints}` CRUD — **human-only** (stealth posture, merged 06e) |
| `Find templates` / `Ask Web Agent` (Hub) | secondary | Routes intent text → 06b search (`GET /v1/scraper/templates/search?q=…`, `live`) or 06c intake prefilled |
| Quick-start chips (Hub) | secondary chips | Deep-link 06b (category-filtered) or 06c (prefilled statement) with intent preserved |
| KPI tile (Hub/Runs) | stat tile | Drill → Runs tab; a failed feed renders `unavailable` + last-success time (never fabricated) |
| INBOX `OK` (ack) (Hub) | secondary | Writes a receipt (ack + `audit_id`); deep-links 14 (needs-you) or 15 (receipts); agents never ack a human item |
| `Inspect` (run row, Runs) | secondary | Opens the run inspector; audit polls `GET /v1/scraper/jobs/{job_id}/audit/live` (`live`) |
| `Retry as new run` (Runs) | secondary | `POST /v1/scrape/start` again — **new receipt**, never a silent retry |
| `Receipt` (inspector) | secondary | Deep-link to screen 15 (run receipt/lineage) |
| `New schedule` / `Edit` / `enabled` toggle | primary / secondary / switch | `/v1/scraper/v2/schedules` CRUD (`live`) — firing is the O-23 gap (§1.1 string); trigger-enable = approval item (14) |
| `Pause all schedules` | secondary | Bulk `enabled=false` loop over live CRUD (`spec-only` UI) |
| `Export evidence` (Runs) | secondary | Routes through `21`'s export contract + this evidence surface (O-31); `/v1/scraper/v2/exports` records are CRUD-only (§10) |

## 5. Forms & fields

**Run form** (modal, `layout.modal-max-width`) — **THE one shared run-form component of the
suite, defined here (`06 §5`, O-35):** 06b/06c embed this exact form; there is no second run form
anywhere. Fields: template (select), target URLs (textarea, one per line), parameter overrides (per `TemplateParam`: name/type/required/default — shipped template schema), `run_mode` (sync/async).
**Builder step inspector** (shipped `WorkflowStep`): `action` (enum above), `url`, `selector` (`typography.family.mono`), `text`, `times` (scroll), `wait_ms` (wait), `amount` + `direction` (scroll), `selectors` (extract map name→selector), `label`.
**Template search** (shipped): `q` → `GET /scraper/templates/search?q=…`; category filter → `GET /scraper/templates/categories`. Template catalog + publish semantics are owned by **06b** (O-38) — `Use template → 06b` is the suite's one catalog entry; this console deep-links it.
**Intent bar** (Hub, merged 06a): `intent` (text or URL, submits `Cmd+Enter`) — URL-shaped input pre-branches to `voyant.scraper.ai.match` (**deterministic keyword scoring, zero LLM** — provenance chip shown), free text branches to 06c intake (plan lane labeled per `06c §1.1`; LLM (configurable, System Settings) — VOY-UIUX-D-02); quick-start chips carry hidden `use_case` + `category` presets for 06b/06c. **INBOX filters:** group (needs-you / receipts & updates), actor (human/agent), severity. **Checklist state:** per tenant, derived from receipts — never a local flag.
**Schedule form** (`spec-only · gap` UI over `live` `/scraper/v2/schedules` CRUD): cron/interval, target template or workflow, export destination (from `/scraper/v2/exports`), enabled flag. Sole scheduler authority = screen `19` (O-23): the form carries the shared gap string (§1.1), **trigger-enable is an approval item** (14, J4) and agents may only create flows `disabled: true`; next-fire renders `—`.
**Stealth admin forms** (human-only, merged 06e, `06 §8`): proxy entry (protocol/host/port; auth fields **masked**, never echoed — N-11); fingerprint generate options (UA family, viewport, WebGL/canvas noise). All values masked in inspector output; agents never receive these payloads.
**Workflow persistence/export** is owned by **06d** (O-37 — the suite's one Save semantics): this console shows workflows read-only and deep-links `Editar workflow → 06d`. **Exports** route through `21`'s export contract + the Runs evidence surface (O-31).
**Validation**: every template passes `GET /scraper/templates/validate` before run (shipped route) — invalid templates cannot be launched (fail-closed at the run gate). The **validation run-gate semantics are owned by 06d** (O-36) and cited here, not restated.

## 6. State matrix (all nine states, per `09 §8`)

| State | Rendering rule |
|---|---|
| **empty** | Templates tab: editorial empty voice (`typography.family.editorial`, italic) + "no templates yet" + agent-rail suggestion to generate one. Jobs/Results: same voice, link to Templates. Builder: palette enabled, canvas shows "Enter a URL above to load the browser preview" (shipped copy). Hub (merged 06a): editorial empty state + quick-starts + checklist on a new tenant — never a bare grid. Runs (merged 06e): "queue empty — nothing running" + rail suggestion; Schedules: "no schedules yet" + gap banner. |
| **loading** | Skeleton rows (`theme.light.surface-card-hover`, `motion.duration.slow` shimmer) + `aria-live="polite"` status; canvas shows spinner over `surface-inverse`. |
| **denied (403/401)** | Hard denial card: reason (`read:scraper` / tenant binding), request id, "no data shown". Never an empty list. JWT↔`X-Tenant-ID` mismatch → 403 card citing `tenant-binding` (`apps/core/security/tenant_binding.py`). |
| **degraded (policy-store down)** | Fail-closed banner `theme.light.warning-bg` + icon + label: "Governance unavailable — runs are denied". No optimistic run/step rendering (`09 §8`). |
| **degraded (worker degraded, merged 06e)** | Fleet-level (Temporal workers) degradation → footer + banner "workers degraded — queued runs may stall"; `+ New Run` disabled; per-run status stays truthful (QUEUED stays QUEUED). |
| **degraded (Hub feed, merged 06a)** | A failing KPI/recent-jobs feed renders the tile `unavailable` + last-success time; the intent bar and quick-starts stay usable. |
| **denied (grant/policy, merged 06a/06e)** | Agent lane blocked at the gate → `SIN PERMISO` chip + deep-link 07; no queued optimistic row, no partial write (`09 §8`). |
| **offline (WS)** | Live audit/monitor fall back to last snapshot + `stale` badge + timestamp; Cancel stays available via REST (`POST /v1/scrape/cancel`) with its receipt; never silent. |
| **partial-data** | Job rows whose audit is stale show `stale` badge + last-sync timestamp; unreachable target URLs render as per-URL failures inside a successful job (shipped `error_message` per job). KPI tiles whose feed failed render `unavailable` + last-success timestamp (N-02 — never fabricated numbers); the stealth pass-rate tile renders `spec-only · gap` (no live source); one failing tile never blanks the strip. |
| **pending-approval** | Scheduled workflows or agent-drafted workflows awaiting human review carry `pending-approval` chip (`theme.light.warning-bg`) + "review in Approvals" link. |
| **conflict** | Two editors on the same workflow → conflict banner with both revisions, `Amend` / `Overwrite` (typed confirm for overwrite). Undo of a run is a *new* receipt, never a silent revert. |
| **offline** | WS `ws/scraper/visual/` drop → canvas badge "Offline" (shipped `connected=false`), retries with `motion.duration.deliberate`; all mutating buttons disabled; last screenshot remains visible labeled with capture time. |
| **long-text / i18n** | ES-EC/EN strings wrap at `spacing.4`; selectors truncate with ellipsis + full value on focus (title + aria-label); dates via locale; German-length labels wrap, never clip. |

## 7. Interactions + keyboard map

| Key | Action |
|---|---|
| `Cmd+K` | Command palette (global; deep-links to `/admin/scraper?tab=…`) |
| `Cmd+Enter` | Run selected template / save workflow step |
| `Tab` / `Shift+Tab` | Focus order: A → B → C → E1 → E2 (canvas focusable) → E3 → F → D |
| `↑` / `↓` (on step row) | Reorder step (shipped `_moveStep` also via buttons) |
| `Backspace` (on step row) | Remove step with undo toast (`motion.duration.fast`) |
| `Esc` | Close modal / clear picked element |
| `P` | Screenshot (canvas) |
| `D` | Trigger auto-detect (`{"action": "detect"}` — lists/tables/pagination, shipped consumer) |
| `?` | Keyboard map overlay |

Mouse: click element in canvas → inspector fills `selector` (shipped pick overlay); drag reorder in step list is `spec-only` (buttons ship today).

## 8. Permission & tenant matrix

| Action | Tenant admin | Agent owner | Auditor | Agent (API principal) |
|---|---|---|---|---|
| Browse templates / results | ✔ | ✔ | ✔ (own tenant) | ✔ if `read:*` + permitted tool |
| Run template / scrape job | ✔ (`write:jobs`) | ✔ | ✖ | ✔ only via granted tools (`execute:tool:voyant.scraper.templates.run`, `execute:tool:scrape.fetch`, …) |
| Cancel job | ✔ | ✔ (own) | ✖ | ✔ granted tool only |
| Create/update schedules, exports, skills, workflows (v2) | ✔ | ✔ own tenant scope | read-only | request only (draft) |
| Proxies / fingerprints CRUD | ✔ | ✖ | ✖ | ✖ (never: fingerprints are anti-bot assets) |
| Bind credentials/secret for a target site | **human-only** (`09 §6`) | draft only | ✖ | ✖ **never sees secrets** |
| Export evidence pack | ✔ | ✔ | ✔ + export | ✖ |

Tenant rule: every route is tenant-scoped (`X-Tenant-ID` bound to JWT; mismatch 403). Cross-tenant `job_id`/`template_id` → 404/403, never a leak.

## 9. AGENT CONTRACT (this screen)

- **Tools invocable here (real names, via `POST /mcp-gateway/tools/call`):** `scrape.fetch`, `scrape.extract`, `scrape.ocr`, `scrape.parse_pdf`, `scrape.transcribe`, `scrape.deep_archive`, `voyant.scraper.templates.list|get|search|validate|generate|export`, `voyant.scraper.template.list`, `voyant.scraper.template.run`, `voyant.scraper.task.create|run|status`, `voyant.scraper.workflow.create|run`, `voyant.scraper.skill.list|execute`, `voyant.scraper.ai.generate|match`, `voyant.scraper.stream`, `voyant.scraper.export`. **Honesty (inventory 2026-12-15):** `voyant.scraper.templates.run` is a **no-op** (returns resolved workflow; use `scrape.start` / `template.run` to execute) and `voyant.scraper.skill.execute` only really executes `template_run`/`task_create` sub-steps (others echo config — `[partial]`); `ai.generate|match` are deterministic keyword scoring, **zero LLM**. Unpermitted tools are **invisible** — the UI renders exactly `GET /mcp-gateway/tools/list` (fail-closed, `09 §1`).
- **Approval-required:** creating/updating schedules and exports that run unattended; any workflow touching login steps (`login` action implies credentials — human binds secrets); destructive deletes on workflows/exports.
- **Forbidden moves:** agents never see, set or echo secrets/credentials or proxy credentials; never approve their own grant request (self-grant affordance hidden — `09 AC-AG-003`); never bypass `GET /scraper/templates/validate`; never silently retry a denied call (gateway DENY is terminal per call).
- **Receipts:** every gateway invocation returns `audit_id` (`InvokeResult.as_dict`), one lineage edge per allowed call (`action:mcp-tool.<name>` → `app:mcp-session.<session>`); denied calls emit no lineage (the tool never ran).

## 10. API bindings (verified against `apps/core/api.py` mounts)

| Mount | Verified routes (count) | Used by |
|---|---|---|
| `/scrape` (`scrape_router`) | POST `/start` `/extract` `/fetch` `/deep_archive` `/ocr` `/parse_pdf` `/transcribe` `/cancel`; GET `/status/{job_id}` `/result/{job_id}` `/metrics/{job_id}` `/health` (12) | Jobs/Results tabs (shipped: `/scrape/status/{job_id}`) |
| `/scraper` (`template_router`) | GET `/templates` `/templates/categories` `/templates/search` `/templates/validate` `/templates/{template_id}` `/templates/{template_id}/preview` `/jobs` `/jobs/{job_id}/audit` `/jobs/{job_id}/audit/live` `/jobs/{job_id}/results`; POST `/templates/{template_id}/run` (11) | Templates + Jobs tabs (all shipped calls verified) |
| `/scraper/v2` (`scraper_v2_router`) | **40 tenant-scoped CRUD routes**: `/proxies` ×5, `/fingerprints` ×6 (incl. `POST /fingerprints/generate`), `/runs` ×5 (POST/GET/GET·id/PATCH/DELETE), `/schedules` ×5, `/exports` ×5, `/agent-skills` ×5, `/workflows` ×5 + `/steps` ×4 | `spec-only` UI surfaces (see gaps) |
| WebSocket | `ws/scraper/visual/` → `ScraperConsumer` (actions: navigate, click, scroll, screenshot, extract, hover, enter_text, detect; events: page_state, elements, extracted, detected, error) · `ws/scraper/` → core `VoyantConsumer` | `voyant-browser-canvas` |

**Gap (verified):** `voyant-browser-canvas.ts` opens `ws/scraper/` while `ScraperConsumer` mounts `ws/scraper/visual/` (`voyant_project/asgi.py`) — the visual canvas must speak to `ws/scraper/visual/`; today the screenshot stream rides the generic consumer. Builder export is clipboard-only; nothing persists to `/scraper/v2/workflows` from the UI.

**Gaps (verified, inventory 2026-12-15 — carried into `06a–06f` specs):** (a) 52 built-in template
definitions (`templates/definitions_*.py`) are **never seeded** — the DB gallery is empty on a fresh
install (design target = curated gallery + EC bundle); (b) `ScrapeWorkflow` executes only navigate
URL(s) + selectors — click/scroll/pagination steps are stored but **not executed**; (c) `ScrapeSchedule`
cron fields + `/v2/schedules` CRUD are `live` and the in-repo scheduler (`SchedulerRunner.tick`, W1)
fires them after a human enable decision (AC-19-015); unattended approval gates (J4) stay
designed-forward until the Kestra adapter lands — **O-23 update (2026-12-17):** the canonical
scheduler label (identical to `19`): `implemented · in-repo runner (SchedulerRunner.tick ·
exactly-once via ScheduleFiring unique slot)` (FLIP; pre-fix record kept at `06 §1.1`) + standard
clause `target: Kestra via PKG-W1 adapter (not shipped) · flows created disabled: true · trigger-enable = approval item`;
(d) stealth is real **only** in Octopus
ARM-2/3 (playwright-stealth · curl-cffi · camoufox) — `ProxyManager` + `BrowserFingerprint` are
implemented but **unwired** in fetch paths, and **CAPTCHA solving does not exist** (deliberately
removed per v4.0 spec); (e) `ScrapeExport` destinations/auto-export are CRUD-only (nothing executes
exports; real formats: JSON/CSV/XLSX/JSONL) — export execution is `21`'s contract (O-31); (f) per-job URLs run **sequentially** in Temporal (no
single-job fan-out); (g) `ingest.web.archive` (UPTP) payload mismatch (`{url}` vs `urls` list);
(h) merged 06e facts: `/v1/scraper/v2/runs` is bookkeeping only, `+ New Run` writes receipts but
touches no queue, run monitor/stealth/KPI feeds are `spec-only` UI over `live` reads;
(i) merged 06a facts: hub KPI tiles are client-side `[inferred]`, checklist is receipt-derived.

## 11. Palantir traceability (`VOY-DESIGN-08 §n`) + why-we-differ

| Requirement ID | Screen surface | `VOY-DESIGN-08` anchor | Why we differ |
|---|---|---|---|
| VOY-UIUX-F-06-01 | Template browser | §3 Data Connection (100-connector catalog, capability badges) — SIMPLIFY | Catalog is *template-first* and agent-draftable; an agent proposes, a human runs |
| VOY-UIUX-F-06-02 | Job monitor + step audit | §3 Sync Runs (stack traces, aborted-txn semantics) — CLONE | Per-step audit is live-polled and machine-readable (agent rail reads the same feed) |
| VOY-UIUX-F-06-03 | Visual browser-canvas builder | §3 Pipeline Builder canvas analogue (typed boards) — CLONE+AGENTIC | Steps are data (JSON) an agent can draft; pick-overlay produces selectors the agent reuses |
| VOY-UIUX-F-06-04 | Results & artifacts | §3 Dataset Preview sample — SIMPLIFY | Results page links lineage + receipts instead of a full data-object page |
| VOY-UIUX-F-06-05 | Schedules / exports / agent-skills (v2) | §3 batch sync config (schedules, build policy) — CLONE | Unattended runs are approval-gated (J4) |
| VOY-UIUX-F-06-06 | Proxies & fingerprints | not in benchmark — Voyant surface | Human-only admin; agents excluded by policy (risk class destructive) |

**Must-clone + Databricks-class:** Palantir `08` §8 **#20** Data Connection transactional syncs
(aborted-txn semantics + source exploration — Job Monitor per-step audit parity) and **#4** typed
transform boards (analogue: typed step palette + per-step test). `research/leading-systems-benchmark.md`
§2.2 "Web-data templates, cloud runs (Octoparse-class)" — status `partial` (honesty: scheduler
`spec-only · gap` — storage-only cron; gallery unseeded; stealth unwired; no CAPTCHA by design) +
§2.1 register row "Lakeflow Jobs + Table Update Triggers" — `MISSING` (no scheduler fires). **Where
we exceed:** the per-step audit is live-polled and readable by both lanes, every run is receipted,
and credential/stealth surfaces are human-only (no peer separates them from agent reach).

## 12. Flows — `VOY-DESIGN-10` J4 (connector minting) + Mermaid

```mermaid
flowchart TD
  TB[Tabs Templates Builder Jobs Results] --> BR[Browse + search + preview templates]
  BR --> TV{Template validate}
  TV -->|fail| NB[Run blocked - fail-closed]
  TV -->|pass| NR[+ New Run form]
  NR --> JOB[Job + step audit live]
  AU[Audit live] --> JOB
  BLD[Builder tab] --> PS[Palette add step + reorder + test step]
  PS --> BC[Browser canvas pick + screenshot + detect]
  BC --> IN[Step inspector fields]
  IN --> EJ[Export JSON / Import JSON]
  IN --> SVW[Save workflow - spec-only]
  EJ --> JOB
  JOB -->|step fails| JF[Job failed per-step error]
  JF --> CX[Cancel job - receipt]
  JOB -->|ok| RES[Results + lineage + receipts]
  RES --> DL[Download results + evidence pack - receipt]
  SE[Schedule + export target + agent skill] -.-> AP[Approvals decision - human-only]
  AG[Agent draft workflow + schedule] -.-> AP
  AP --> JOB
  PP[Proxies + fingerprints] -.-> HU[Human-only admin]
  CR[Bind credentials] -.-> HU
  PO[Policy store outage] -.-> DN[Runs denied - fail-closed]
```

Flagship agent lane (agent-drafted connector, human approval — J4):

```mermaid
sequenceDiagram
  actor H as Human
  participant R as Agent rail
  participant G as MCP gateway
  participant S as Scraper Console
  participant L as Receipts ledger
  H->>R: connect this site
  R->>G: tools/call draft template + workflow + schedule
  G-->>S: draft rendered as pending-approval
  Note over R,H: REJECT-SELF — agent never approves its own schedule draft
  H->>S: approve in Approvals — human-only gate
  S->>G: POST /scraper/templates/{id}/run
  G-->>S: job + step audit live
  S-->>L: audit_id + lineage edge + run receipt
```

Human lane at parity (same artifact + receipt shape, actor differs):

```mermaid
sequenceDiagram
  actor H as Human
  participant U as Browser canvas
  participant G as Scraper API
  participant S as Jobs view
  participant L as Receipts ledger
  H->>U: pick elements and add steps
  U->>G: ws/scraper/visual actions + export JSON
  G-->>U: selectors + screenshot stream
  H->>G: POST /scraper/templates/{id}/run
  G-->>S: job + step audit live
  S-->>L: audit_id + lineage edge + run receipt
```

- J4 lane rule (shipped semantics + design law): transactional run semantics — a failed step marks the job failed with per-step error (parity `08 §3` aborted-txn); health checks arm on registration.
- J1/J8 coupling: scraped artifacts become discovery/search inputs; the agent rail can propose "extract this site into the ontology" from any Results row (Mission Control, `10 §2`).

## 13. Accessibility (WCAG 2.2 AA)

- Focus ring: `border.width.focus-ring` (2px) `theme.light.border-focus` + 2px offset, always visible (2.4.7). Canvas is keyboard-focusable; picked elements announce selector + text via `aria-live="polite"`.
- Color never the only signal (1.4.1): job status = color + icon + text (`succeeded`/`failed`/`running`/`queued` shipped labels). Danger uses `theme.light.danger` + icon + label.
- Contrast: body text `theme.light.text-primary` on `theme.light.surface-card` (AA); brand text uses `theme.light.brand-text` on light, `theme.dark.brand-text` on dark (2-step ramp guarantees AA).
- Dialogs: `role="dialog"` `aria-modal="true"` + focus trap + `Esc` (shipped pattern in views). Tables use `role="table"` with `aria-label` (shipped).
- Motion: all transitions `motion.duration.*`; `prefers-reduced-motion: reduce` → `motion.duration.reduced` (2.3.3 / 2.2.2). Screenshot stream pauses when tab hidden.
- Targets: 24×24 CSS px minimum on palette chips and step controls (2.5.8).

## 14. Telemetry + acceptance criteria

Telemetry (to `/alerting` + audit): `scraper.run.started|succeeded|failed`, `scraper.step.duration_ms`, `scraper.template.validated`, `scraper.builder.step_added`, `scraper.ws.disconnected`, `scraper.job.cancelled`, `scraper.secret.bind` (human-only event). Every event carries tenant, actor (user/agent), `job_id`/`template_id`.

| AC | Statement |
|---|---|
| AC-06-001 | Every job row links a step audit fetched from `/scraper/jobs/{job_id}/audit`; a failed step shows its error inline — never a bare "failed". |
| AC-06-002 | A template that fails `GET /scraper/templates/validate` cannot be run; the UI disables `+ New Run` and states the validation error. |
| AC-06-003 | The builder's exported workflow JSON round-trips through `Import JSON` with identical steps (shipped fields only: action/url/selector/text/times/wait_ms/amount/direction). |
| AC-06-004 | `POST /scrape/cancel` on a running job flips the row to `cancelled` within one refresh and writes an audit record. |
| AC-06-005 | JWT↔`X-Tenant-ID` mismatch renders the hard denial state (403 card with reason) — no empty lists. |
| AC-06-006 | Policy-store outage renders the degraded banner and blocks run creation (fail-closed); no optimistic job rows. |
| AC-06-007 | Secrets/credentials are never rendered in any state (empty/loading/denied/partial) — form fields mask and omit values in inspector output. |
| AC-06-008 | Agent-drafted schedules/exports appear as `pending-approval` until a human decision lands in `/approvals` (J4 gate). |
| AC-06-009 | WS drop sets the canvas Offline badge within `motion.duration.slow`, disables mutating controls, and restores without losing the current step list. |

**Re-homed from `06a` (P-01) — IDs unchanged, statements verbatim:**

| AC | Statement |
|---|---|
| AC-06A-001 | On a new tenant with zero jobs, the hub renders the editorial empty state + quick-starts + checklist — never a bare empty table. |
| AC-06A-002 | KPI tiles are computed only from verified feeds (`/v1/scraper/jobs`, `/v1/scrape/metrics/{job_id}`); a failed feed renders `unavailable` with last-success timestamp — never fabricated numbers (N-02). |
| AC-06A-003 | Policy-store outage renders the degraded fail-closed banner and disables `+ New Run` and quick-start runs; no optimistic job/KPI rows (parity `06 AC-06-006`). |
| AC-06A-004 | Every INBOX item lands in exactly one group (needs-you or receipts & updates) and deep-links to its decision surface (14) or evidence surface (15). |
| AC-06A-005 | Agent-authored INBOX items show actor label + provenance lane + receipt link; an ack writes a receipt — no silent state change. |
| AC-06A-006 | Stealth and Cloud-Scaling pillar surfaces render `spec-only · gap` labels (O-23: `spec-only · gap: scheduler not implemented (storage-only)` + standard clause — adapter PKG-W1 not shipped; proxy/fingerprint unwired; no CAPTCHA) and expose no run CTA. |
| AC-06A-007 | JWT↔`X-Tenant-ID` mismatch renders the hard denial state (403 card with reason) — no empty lists (parity `06 AC-06-005`). |
| AC-06A-008 | A quick-start or intent submission reaches 06b or 06c prefilled within ≤3 interactions (U-05) with the intent text preserved verbatim. |
| AC-06A-009 | Offline state disables all mutating controls within `motion.duration.slow` and preserves last KPI values labeled with capture time. |
| AC-06A-010 | A checklist item can only complete when its receipt exists in the ledger; the schedule item additionally displays the scheduler gap label (O-23 string, §1.1) and cannot imply an executing cron. |

**Re-homed from `06e` (P-02) — IDs unchanged, statements verbatim:**

| AC | Statement |
|---|---|
| AC-06E-001 | Every run row links a step audit from `/v1/scraper/jobs/{job_id}/audit`; a failed step shows its inline error and marks the job aborted at that step — never a bare "failed" (parity `08 §3`). |
| AC-06E-002 | The inspector's live audit updates from `GET /v1/scraper/jobs/{job_id}/audit/live`; a stale feed renders the `stale` badge + last-sync time (partial-data), never silently frozen numbers. |
| AC-06E-003 | `POST /v1/scrape/cancel` on a running run flips the row to CANCELLED within one refresh and writes an audit record (parity `06 AC-06-004`). |
| AC-06E-004 | KPI tiles are computed only from verified feeds (`/v1/scraper/jobs`, `/v1/scrape/metrics/{job_id}`); the stealth pass-rate tile renders `spec-only · gap` with no live-source claim — never a fabricated % (N-02). |
| AC-06E-005 | The schedules list and form carry the shared O-23 gap string (§1.1 — canonical label `spec-only · gap: scheduler not implemented (storage-only)` + standard clause); "next run" renders `—`, and no affordance implies a cron fires. |
| AC-06E-006 | Stealth posture assets (proxy pool, fingerprints, CAPTCHA state) are invisible to agent principals and never rendered in agent context; human-only admin is labeled (`06 §8`); CAPTCHA shows "not implemented", never a solve rate. |
| AC-06E-007 | An agent-drafted unattended schedule/run renders `pending-approval` until a human decision lands in `/approvals`; an agent principal cannot approve its own request (AC-AG-003 — affordance hidden + service-enforced). |
| AC-06E-008 | Cancel and retry each write a new receipt into screen 15; the ledger is forward-only (no silent revert) and both lanes produce identical receipt shapes. |
| AC-06E-009 | Policy-store outage renders the fail-closed banner and denies run creation; worker degradation disables `+ New Run` and labels queued runs truthfully; no optimistic rows (parity `06 AC-06-006`). |
| AC-06E-010 | WS drop marks the footer offline within `motion.duration.slow`, disables mutating controls, and restores without losing monitor selection or the open inspector's last audit snapshot. |
