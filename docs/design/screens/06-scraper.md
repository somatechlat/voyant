# VOY-UIUX-F-06 — Scraper Console (Template Browser · Job Monitor · Visual Browser-Canvas Builder)

**Compliance:** ISO/IEC/IEEE 29148:2018 · ISO 9241-11 · ISO 9241-210 · ISO/IEC 25010:2023 · WCAG 2.2 AA
**Status:** Screen specification of record. Live API spine = `/scrape`, `/scraper`, `/scraper/v2` (40 tenant-scoped CRUD routes) + `ws/scraper/visual/`. Shipped UI: `dashboard/src/views/view-scraper{,-base,-tabs,-types}.ts` + `dashboard/src/components/voyant-browser-canvas.ts` (partial — see §10 gaps). Forward pieces tagged `spec-only`.
**Parent docs:** `docs/design/09-AGENTIC-ADMIN.md` (§6 connector minting) · `docs/design/08-PALANTIR-BENCHMARK.md` (§3 Data Connection) · `docs/design/10-FLOWS.md` (J4).
**Tokens:** `docs/design/tokens/voyant-tokens.json` referenced **by name only** — raw hex is a gate violation.

---

## 1. Purpose + user stories

The Scraper Console is the tenant-scoped surface where web data enters Voyant: browse/validate
**templates**, run them as **jobs** with a step-level audit trail, and author workflows in the
**visual browser-canvas builder** (live Playwright page + pick-and-place steps). Every run is a
job with receipts — it feeds lineage like any other ingestion.

- **US-06-A** *Data engineer:* "As a data engineer, I browse the template catalog, preview a template's workflow and parameters, and run it against a URL so I don't rebuild known scrapers."
- **US-06-B** *Operator:* "As an operator, I watch a job's step audit live (fetched pages, bytes, errors) and cancel a run that is going wrong."
- **US-06-C** *Agent (operator role):* "As an agent with `execute:tool:voyant.scraper.*` grants, I draft a workflow and schedule; a human reviews before it may run unattended (J4)."
- **US-06-D** *Auditor:* "As an auditor, I open any job's audit + results and export the evidence; I never see credentials."
- **US-06-E** *Builder author:* "As an author, I load a page in the browser canvas, pick elements to build navigate/click/extract steps, and export the workflow JSON."

### 1.1 DUAL-DRIVE (VOY-UIUX-D-01) — agent lane / human lane / meeting points

| Lane | Surface on this screen | Powers | Limits |
|---|---|---|---|
| Agent-driven | Agent rail proposals + granted tool calls via `POST /mcp-gateway/tools/call` — `scrape.fetch\|extract\|ocr\|parse_pdf\|transcribe\|deep_archive`, `voyant.scraper.templates.*`, `voyant.scraper.task.create\|run\|status`, `voyant.scraper.workflow.create\|run`, `voyant.scraper.ai.generate\|match` | drafts workflows + schedules, runs/monitors/cancels jobs within grants, proposes templates (honesty: `templates.run` is a no-op, `skill.execute` partial, `ai.*` deterministic keyword scoring — plan provenance labeled, model lane = LLM (configurable, System Settings)) | REJECT-SELF (AC-AG-003): never approves its own grant request; secrets/credentials never — binding is human-only (`09` §6); proxies/fingerprints never (anti-bot assets); never bypasses `templates/validate` (fail-closed run gate); DENY is terminal |
| Human-driven | Same artifacts at parity — template browser + run form, browser-canvas builder (pick → selectors), Jobs/Results, Schedule/Export/Agent-skill forms | authors + runs the same workflows, cancels jobs, binds credentials (human-only), administers proxies/fingerprints (human-only), exports evidence packs | unattended agent drafts still pass approval gates (J4) |

**Where the lanes meet:** **approval gates** — agent-drafted schedules/exports, any workflow with
`login` steps, and destructive deletes route to `/approvals` (screen 14) before unattended runs (J4);
**shared receipts** — every gateway call returns `audit_id` + one lineage edge per allowed call, and
both lanes read the same step audit (`/scraper/jobs/{id}/audit`) and write the same run receipts —
one truth, two drivers (screen 15).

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

## 4. Buttons & controls

| Control | Class | Behavior (shipped / `spec-only`) |
|---|---|---|
| `+ New Run` | primary (`theme.light.brand`, `radius.full`) | Opens run form over selected template → `POST /scraper/templates/{id}/run` (shipped) |
| Tab strip (Templates/Builder/Jobs/Results) | tablist | Shipped `_switchTab` |
| Step palette `[+]` | secondary chips | Shipped `_addStep` (appends to `builderSteps`) |
| `Export JSON` / `Import JSON` | secondary | Shipped `_exportWorkflow` (clipboard) / `_importWorkflow` — **client-side only** |
| `Save workflow` | primary | `spec-only` → would persist via `POST /scraper/v2/workflows` (not called by shipped UI) |
| `Test step` | secondary | Runs one step through `ws/scraper/visual/` action (`extract`/`click`/…) — partial (canvas sends actions; per-step test is `spec-only`) |
| `Cancel job` | danger-outline | `POST /scrape/cancel` (shipped API; Jobs tab wiring partial) |
| `Audit live` | secondary | `GET /scraper/jobs/{job_id}/audit/live` (shipped polling) |
| `Download results` | secondary | `GET /scrape/result/{job_id}` + `/scraper/jobs/{job_id}/results` (shipped) |
| `Schedule` / `Export target` / `Agent skill` | secondary | `spec-only` UI over live `/scraper/v2/{schedules,exports,agent-skills}` CRUD |
| `Proxies & fingerprints` admin | secondary | `spec-only` UI over live `/scraper/v2/{proxies,fingerprints}` CRUD |

## 5. Forms & fields

**Run form** (modal, `layout.modal-max-width`): template (select), target URLs (textarea, one per line), parameter overrides (per `TemplateParam`: name/type/required/default — shipped template schema), `run_mode` (sync/async).
**Builder step inspector** (shipped `WorkflowStep`): `action` (enum above), `url`, `selector` (`typography.family.mono`), `text`, `times` (scroll), `wait_ms` (wait), `amount` + `direction` (scroll), `selectors` (extract map name→selector), `label`.
**Template search** (shipped): `q` → `GET /scraper/templates/search?q=…`; category filter → `GET /scraper/templates/categories`.
**Schedule form** (`spec-only` UI, live API): cron/interval, target template or workflow, export destination (from `/scraper/v2/exports`), enabled flag.
**Validation**: every template passes `GET /scraper/templates/validate` before run (shipped route) — invalid templates cannot be launched (fail-closed at the run gate).

## 6. State matrix (all nine states, per `09 §8`)

| State | Rendering rule |
|---|---|
| **empty** | Templates tab: editorial empty voice (`typography.family.editorial`, italic) + "no templates yet" + agent-rail suggestion to generate one. Jobs/Results: same voice, link to Templates. Builder: palette enabled, canvas shows "Enter a URL above to load the browser preview" (shipped copy). |
| **loading** | Skeleton rows (`theme.light.surface-card-hover`, `motion.duration.slow` shimmer) + `aria-live="polite"` status; canvas shows spinner over `surface-inverse`. |
| **denied (403/401)** | Hard denial card: reason (`read:scraper` / tenant binding), request id, "no data shown". Never an empty list. JWT↔`X-Tenant-ID` mismatch → 403 card citing `tenant-binding` (`apps/core/security/tenant_binding.py`). |
| **degraded (policy-store down)** | Fail-closed banner `theme.light.warning-bg` + icon + label: "Governance unavailable — runs are denied". No optimistic run/step rendering (`09 §8`). |
| **partial-data** | Job rows whose audit is stale show `stale` badge + last-sync timestamp; unreachable target URLs render as per-URL failures inside a successful job (shipped `error_message` per job). |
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
cron fields + `/v2/schedules` CRUD exist but **no scheduler fires them** (storage-only; unattended
approval gates (J4) designed for when the scheduler lands); (d) stealth is real **only** in Octopus
ARM-2/3 (playwright-stealth · curl-cffi · camoufox) — `ProxyManager` + `BrowserFingerprint` are
implemented but **unwired** in fetch paths, and **CAPTCHA solving does not exist** (deliberately
removed per v4.0 spec); (e) `ScrapeExport` destinations/auto-export are CRUD-only (nothing executes
exports; real formats: JSON/CSV/XLSX/JSONL); (f) per-job URLs run **sequentially** in Temporal (no
single-job fan-out); (g) `ingest.web.archive` (UPTP) payload mismatch (`{url}` vs `urls` list).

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
