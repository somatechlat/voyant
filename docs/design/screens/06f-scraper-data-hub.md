# VOY-UIUX-F-06F — Data Hub · Data Apps · MCP/API (Marketplace · Publish · MCP Panel · REST & Exports)

**Compliance:** ISO/IEC/IEEE 29148:2018 · ISO 9241-11 · ISO 9241-210 · ISO/IEC 25010:2023 · WCAG 2.2 AA
**Status:** Screen specification of record — and the **purest `spec-only` screen in the set**: the
Data Apps marketplace **does not exist in code** (docs mentions only, inventory 2026-12-15); every
marketplace surface here is a **design target**, labeled as such. Honesty markers used throughout:
`live` / `partial` / `spec-only · gap` / `[inferred]` / `[unverified]`. No claim in this file
exceeds what the mounted routers and registered MCP tools can prove. **Live substrate it builds
on:** `/v1/uptp` templates + instances (UPTP dispatcher — note `ingest.web.archive` carries a
**broken payload**: passes `{url}` while `ScrapeWorkflow` needs an `urls` list),
`capsule_activities` in the worker, the `/mcp` mount + `/v1/mcp-gateway` (82 registered tools, 27
scraper-related), real REST on `/v1/scrape/*`, and `/v1/scraper/v2/exports` CRUD (**no export
executor exists** — delivery is `spec-only · gap`, see §10).
**ID scheme:** screens `VOY-UIUX-F-06F-<nn>`; acceptance `AC-06F-<nnn>`.
**Visual contract:** `docs/design/mockups/06f-scraper-data-hub.html` (token-locked mockup presented
for approval before build).
**Parent docs:** `screens/06-scraper.md` (template to mirror, API spine §9–§10) ·
`research/leading-systems-benchmark.md` (§0 dual-drive law, §1 Octoparse Data Hub/Data Apps/MCP/API,
§2 Databricks Marketplace) · `screens/07-agents-mcp-capsules.md` (capsule/UPTP routes, install =
grant request) · `09-AGENTIC-ADMIN.md` (AC-AG-003) · `10-FLOWS.md` (J4).
**Tokens:** `docs/design/tokens/voyant-tokens.json` referenced **by name only** — raw hex is a gate
violation.

---

## 1. Purpose + user stories

The Data Hub is where collected web data becomes **a shareable, governed product**: package a
dataset or scraper as a versioned **Data App**, let other agents and humans consume it through
**MCP** or **REST**, and keep lineage + receipts on every byte — the Octoparse "Data Hub / Data
Apps / MCP / API" yardstick (`research/leading-systems-benchmark.md` §1), exceeded via Capsules:
**install is a grant request**, never a download; a human approves the tool grants before the app
can act. Honesty first: the marketplace itself is a design target (§Status) — this spec's job is to
make its governance model exact before a line of it is built.

- **US-06F-A** *Data consumer:* "As a consumer, I browse Data Apps cards (a dataset or scraper packaged as a versioned app), and installing one raises a **grant request** that a human approves before the app can act."
- **US-06F-B** *Publisher (agent owner):* "As an owner, my agent drafts a Data App package from a workflow's output; I review the draft and **publish** it, versioned — the agent never publishes."
- **US-06F-C** *Agent (API principal):* "As an agent, I connect over MCP: my principal is tenant-bound, I see exactly my granted tools (unpermitted tools are invisible), and every call returns a receipt."
- **US-06F-D** *Developer:* "As a developer, I copy a working `curl` for `/v1/scrape/*` with Bearer auth and pull results in the export formats the model declares."
- **US-06F-E** *Auditor:* "As an auditor, I verify that scraped data carries lineage edges and receipts like any other ingestion, and that app installs are grant decisions I can replay."

### 1.1 DUAL-DRIVE (VOY-UIUX-D-01) — agent lane / human lane / meeting points

| Lane | Surface on this screen | Powers | Limits |
|---|---|---|---|
| Agent-driven | MCP panel tool calls, app install requests, Data App **drafts** via granted tools (`voyant.scraper.export`, `voyant.scraper.stream`, `voyant.scraper.workflow.run` — `live`/`partial` per §9) | installs apps **within its grants** — but install = **grant request**, a human grants; calls MCP tools within grants, drafts packages | never publishes; never approves its own grant request — **REJECT-SELF** (AC-AG-003); never sees secrets; unpermitted tools invisible (fail-closed) |
| Human-driven | Marketplace browse, `Publish` (versioned), grant approval/reject/revoke, REST panel, export config | publishes, grants, amends, kills; consumes the same apps and data | a human install still produces a grant record + receipt; revoked grants cut agent access immediately |

**Where the lanes meet:** (1) **install = grant request** — agent or human clicking `Install`
creates the installation *and* a grant request that a human approves in `/approvals` (screen 14)
before the app can act, and REJECT-SELF hides the granting affordance from the requesting principal;
(2) **shared receipts** — installs, publishes, exports and MCP calls all
write the same receipts/lineage (screen 15). Secrets/credentials are **human-only** (`09 §6`) and
never rendered here. The agent's model is shown only as **LLM (configurable, System Settings)**
(`18`) — never branded (VOY-UIUX-D-02).

### 1.2 Requirement register (shall)

| ID | Requirement (shall) | AC |
|---|---|---|
| VOY-UIUX-F-06F-01 | The marketplace shall render Data Apps as versioned cards (dataset/scraper packaged as an app) with honest status; the marketplace as a whole is labeled a design target (`spec-only · gap`) | AC-06F-001 |
| VOY-UIUX-F-06F-02 | Install shall be a **grant request**: a human approves the requested tool grants before the app can act; agents never approve their own requests; revoke/uninstall is typed-confirmed and receipted | AC-06F-002, AC-06F-010 |
| VOY-UIUX-F-06F-03 | Publishing shall be agent-draft → **human publish**, versioned, with the draft's provenance lane visible | AC-06F-003 |
| VOY-UIUX-F-06F-04 | The MCP panel shall render exactly `GET /mcp-gateway/tools/list` (unpermitted tools invisible), bind the agent principal to the tenant, and render the agent model as governed configuration only (VOY-UIUX-D-02: no model branding in UI) | AC-06F-004 |
| VOY-UIUX-F-06F-05 | The REST panel shall present real `/v1/scrape/*` calls with Bearer auth + `X-Tenant-ID`, token names only (never a real token) | AC-06F-005 |
| VOY-UIUX-F-06F-06 | Exports shall offer the model-declared formats (JSON · CSV · Excel · XML · JSONL · Parquet) and label scheduled/auto delivery `spec-only · gap` (no executor exists) | AC-06F-006 |
| VOY-UIUX-F-06F-07 | Scraped data shall carry lineage edges + receipts like any ingestion, linkable from every app and export row | AC-06F-007 |
| VOY-UIUX-F-06F-08 | The screen shall render grant-pending, app-degraded, export-failed, denied-403 and empty-marketplace states per §6 with no optimistic rows | AC-06F-008, AC-06F-009 |

## 2. High-fidelity annotated mock (shell nav + agent rail + hub canvas)

```
┌────────────────────────────────────────────────────────────────────────────────────────────────┐
│ A SHELL TOP BAR · tenant switcher · X-Tenant-ID bound (403 on JWT mismatch) · Cmd+K · INBOX · ES/EN│
├───────────────┬──────────────────────────────────────────────────────────────┬─────────────────┤
│ B  SHELL NAV  │ C  SCREEN HEADER — Data Hub      [spec-only · gap: marketplace│ D  AGENT RAIL   │
│  (saas-sidebar│   is a design target]              [+ Publish Data App]       │ (global, acts   │
│  layout)      │  Data Apps · Publish · MCP · API & Exports (role=tablist)     │ on current view)│
│  Dashboard    │──────────────────────────────────────────────────────────────│─────────────────│
│  Jobs         │ E  DATA APPS CARDS (versioned: dataset/scraper → app)          │ ▸ "Draftear     │
│  Sources      │ ┌──────────────────────┬──────────────────────┬─────────────┐ │   Data App de   │
│  Governance   │ │ precios-ec v1.2      │ serp-diario v0.9     │ leads-maps  │ │   'precios-ec'" │
│  Capsules     │ │ from: workflow       │ from: schedule       │ v2.0        │ │ [Proponer]      │
│  Ontology     │ │ grants: fetch,extract│ grants: fetch        │ ···         │ │─────────────────│
│  Audit Log    │ │ [Install] ●granted   │ [Install] ○grant req │ [Install]   │ │ Últimas         │
│  SQL Console  │ │ lineage ▸ receipts ▸ │ known defect chip:   │ …           │ │ propuestas      │
│  Search       │ └──────────────────────┴──────────────────────┴─────────────┘ │ · draft app     │
│  Scraper ◄    │ F  INSTALL = GRANT REQUEST (dialog)                            │   "serp-v1"     │
│  Settings     │   tool grants requested: execute:tool:scrape.fetch [inferred]  │   [Revisar]     │
│  Tenants      │   execute:tool:voyant.scraper.export [inferred]                │─────────────────│
│  Agents       │   [Approve grants] [Reject] — human only (AC-AG-003)           │ Contexto        │
│  MCP Playground│ G  MCP PANEL — "connect your AI agents"                       │ en vista:       │
│  Approvals    │   principal: agent@aegis · tenant-bound · model: [config-only] │ Data Apps +     │
│  …            │   granted tools: scrape.fetch · scrape.extract · voyant.…      │   app precios-ec│
│               │   (unpermitted: INVISIBLE — not greyed)   [Copy endpoint]      │ [Aplicar]       │
├───────────────┴─┴──────────────────────────────────────────────────────────────┴─────────────────┤
│ H REST & EXPORTS — curl /v1/scrape/* (Bearer $VOYANT_TOKEN) · formats: JSON CSV Excel XML JSONL Parquet│
│   scheduled/auto delivery: spec-only · gap (no export executor) · lineage ▸ receipts ▸              │
├─────────────────────────────────────────────────────────────────────────────────────────────────┤
│ I STATUS FOOTER · policy-store: OK · gateway: 82 tools (27 scraper) · exports: CRUD only · es-EC    │
└─────────────────────────────────────────────────────────────────────────────────────────────────┘
```

## 3. Layout regions (→ tokens)

| Region | Purpose | Geometry / tokens |
|---|---|---|
| A Shell top bar | Tenant switcher, command palette, INBOX, i18n | `layout.content-padding`, `theme.light.surface-elevated`, `zIndex.sticky` |
| B Shell nav | Global navigation (shipped `saas-sidebar`) | `layout.sidebar-width` (240px) / `layout.sidebar-collapsed` (64px), `theme.light.surface-sidebar` |
| C Screen header | Title + honest `spec-only · gap` label + tab strip `role=tablist` + `Publish` CTA | `radius.md` tabs, active tab `theme.light.brand` + `theme.light.text-on-brand` |
| D Agent rail | Proposals act on *current view* (app draft, MCP context read-only) | `layout.detail-panel-width` (400px) → 48px; `theme.light.surface-card` |
| E Data Apps cards | Versioned app cards: source (dataset/scraper), grants requested, status chips | `radius.md` cards, `theme.light.surface-card`, `shadow.glass` on hover |
| F Install grant dialog | The requested tool grants, diff-style, human decision buttons | `layout.modal-max-width`, `theme.light.warning-bg` pending chip |
| G MCP panel | Agent principal, tenant binding, model = config id from System Settings (never branding), granted tools | `typography.family.mono` tool names, `radius.full` chips |
| H REST & exports | Copyable `curl` + format grid + honest delivery gap label + lineage links | `theme.light.surface-inverse` code block (`typography.family.mono`), `radius.md` |
| I Status footer | Fail-closed indicators: policy store, gateway count, export gap, tenant, locale | `theme.light.warning-bg` when degraded or gap-labeled |

## 4. Buttons & controls

| Control | Class | Behavior (`live` / `spec-only · gap`) |
|---|---|---|
| `Publish Data App` | primary (`theme.light.brand`, `radius.full`) | Human publishes an agent-drafted (or human-authored) package, versioned — `spec-only · gap` marketplace write; package creation maps to `POST /v1/capsules/create|import` (`live` per `07 §10`) |
| `Install` (app card) | primary | **Install = grant request**: creates installation + approval item for the requested grants — route `live` (`POST /v1/capsules/install`, permission `install:capsule`), approval wiring `spec-only` (`07`) |
| `Approve grants` / `Reject` | primary / danger-outline | Human-only decision (screen 14); agent principals never see these affordances (AC-AG-003) |
| `Revoke grants` / `Uninstall` | danger-outline | `DELETE /v1/capsules/installed/{installation_id}` (`live` per `07 §10`) — revokes the app's grants; receipts retained |
| `Copy endpoint` / `Copy curl` | secondary | Clipboard copy of the REST snippet (token **names** only — `$VOYANT_TOKEN`) |
| `Export now` (format select) | secondary | Writes an export **record** via `/v1/scraper/v2/exports` CRUD (`live`) — **delivery `spec-only · gap`** (no executor, §10) |
| `Open lineage` / `Open receipts` | link | Lineage edges + receipts for the app's data (screens 09/15; "like any ingestion", `06 §1`) |
| `Connect agent` (MCP) | secondary | Renders connection snippet for the `/mcp` mount + `POST /v1/mcp-gateway/tools/call` (`live`) |
| `Draft this app` (agent rail) | proposal | Agent drafts a package from a workflow/dataset → `pending-approval` publish queue |

## 5. Forms & fields

**Publish form** (`spec-only · gap` UI): name, semantic version, description, packaged source
(select: dataset or scraper workflow — from `/v1/scraper/v2/workflows` `live`), requested tool
grants (`execute:tool:<name>` multi-select rendered **only** from `GET /mcp-gateway/tools/list`),
visibility (tenant/registry). The agent lane pre-fills this form; the `Publish` button is
**human-only**.
**Install grant dialog:** the requested grants listed as `execute:tool:<name>` with risk class, the
blast radius ("this app may fetch + export within tenant"), and `Approve`/`Reject`. Tool-name
equivalents for install/publish actions are `[inferred]` — pinned at implementation from
`GET /v1/mcp-gateway/tools/list`.
**Export form:** format select — JSON · CSV · Excel (`xlsx`) · XML · JSONL · Parquet (the
`ScrapeExport` model-declared enum), destination (S3/webhook/path) + `auto_export` toggle —
**honest banner:** "records are stored; no export executor runs them yet (gap)".
**Validation:** a Data App cannot publish without ≥1 requested grant and a valid packaged source;
the dialog disables `Approve grants` while the policy store is down (fail-closed, §6).

## 6. State matrix (all nine states, per `09 §8`)

| State | Rendering rule |
|---|---|
| **empty (empty marketplace)** | Editorial empty voice (`typography.family.editorial`, italic): "no Data Apps published yet" + human `Publish` CTA + agent-rail "draft an app from precios-ec"; never placeholder cards. |
| **loading** | Skeleton cards (`theme.light.surface-card-hover`, `motion.duration.slow` shimmer) + `aria-live="polite"` status. |
| **denied (403/401)** | Hard denial card: reason (`install:capsule` missing / tenant binding), request id, "no data shown". JWT↔`X-Tenant-ID` mismatch → 403 citing `tenant-binding`. Never an empty grid. |
| **degraded (app degraded · policy-store down)** | An app whose capsule/UPTP instance fails renders `app degraded` chip + last error + provenance (e.g. known `ingest.web.archive` payload defect); policy-store outage → fail-closed banner: installs, grants and MCP calls are **denied**; no optimistic rows (`09 §8`). |
| **partial-data (export failed)** | A failed export renders its own `failed` chip + inline error + `Retry` (new receipt — never a silent retry) inside the exports panel; a stale lineage block shows `stale` + last-sync time. |
| **pending-approval (grant pending)** | Installed-but-not-yet-granted apps carry `grant pending` chip (`theme.light.warning-bg`) + "review in Approvals"; the app **cannot act** until the human approves (§1.1). |
| **conflict** | Two publishers on one app version → conflict banner with both revisions, `Amend` / `Overwrite` (typed confirm). Publish/revoke are new receipts, never silent reverts. |
| **offline** | `voyant.scraper.stream` consumer drop → stream badge "Offline" within `motion.duration.slow`; mutating buttons disabled; last payload labeled with capture time. |
| **long-text / i18n** | ES-EC/EN strings wrap at `spacing.4`; tool names/curl truncate with ellipsis + full value on focus (title + aria-label); locale dates; German-length labels wrap, never clip. |

## 7. Interactions + keyboard map

| Key | Action |
|---|---|
| `Cmd+K` | Command palette (deep-links `/admin/scraper/data-hub?tab=…`) |
| `Cmd+Enter` | Publish (human) / confirm install grant dialog |
| `Tab` / `Shift+Tab` | Focus order: A → B → C → E (cards) → F (dialog traps) → G → H → D |
| `↑` / `↓` (card grid) | Move selection; `Enter` opens app detail (grants, lineage, receipts) |
| `G` (focused card) | Open grant dialog (install = grant request) |
| `Esc` | Close dialog / detail |
| `?` | Keyboard map overlay |

Mouse: card click → detail; `Copy curl` confirms via toast (`motion.duration.fast`); revoke uses
typed confirmation (`DELETE <app-id>` style, parity `09 §4`).

## 8. Permission & tenant matrix

| Action | Tenant admin | Agent owner | Auditor | Agent (API principal) |
|---|---|---|---|---|
| Browse marketplace / app detail | ✔ | ✔ | ✔ (own tenant) | ✔ if `read:*` + permitted tool |
| Install app | ✔ (`install:capsule`) | ✔ request | ✖ | ✔ request only — **never self-approves** (AC-AG-003) |
| Approve/reject grant request | ✔ | ✖ (own request only via screen 14 rules) | ✖ | ✖ **never** |
| Publish Data App (versioned) | ✔ | ✔ own drafts | read-only | draft only (human publishes) |
| Revoke grants / uninstall | ✔ | ✔ own | ✖ | ✖ |
| MCP tool calls | ✔ within grants | ✔ within grants | ✖ | ✔ within grants — unpermitted invisible |
| Configure exports / destinations | ✔ | ✔ own tenant scope | read-only | request only (draft) |
| Export evidence pack | ✔ | ✔ | ✔ + export | ✖ |

Tenant rule: every route is tenant-scoped (`X-Tenant-ID` bound to JWT; mismatch 403). Cross-tenant
`app_id`/`job_id` → 404/403, never a leak. Secrets are **human-only** (`09 §6`) and never rendered.

## 9. AGENT CONTRACT (this screen)

- **Tools invocable here (registered names, via `POST /mcp-gateway/tools/call`):**
  `scrape.fetch|extract|ocr|deep_archive|parse_pdf|transcribe`, `voyant.scraper.export`,
  `voyant.scraper.stream`, `voyant.scraper.workflow.create|run`, `voyant.scraper.task.create|run`,
  `voyant.scraper.templates.list|get|run`, `voyant.scraper.skill.list|execute` (`[partial]` — the
  skill executor mostly simulates step execution; only `template_run`/`task_create` sub-steps
  execute, inventory 2026-12-15), `voyant.scraper.ai.generate|match`. The gateway registers 82
  tools (27 scraper-related) per the 2026-12-15 inventory — counts drift with the registry
  (`09 §5`/`07` record 80 at their date); the UI renders **exactly** `GET /mcp-gateway/tools/list`,
  so unpermitted tools are always **invisible** (fail-closed, `09 §1`). Capsule/UPTP action names
  (install/publish/dispatch) are `[inferred]` — pinned at implementation from
  `GET /mcp-gateway/tools/list`.
- **Approval-required:** installing an app (grant request), publishing any Data App draft produced
  by an agent, any export config that would deliver unattended (design-forward — no executor
  exists, §10).
- **Forbidden moves:** agents never publish; never approve their own grant request (AC-AG-003);
  never see/echo secrets; never render an unpermitted tool; never claim an export was delivered
  when only a record exists (§10 honesty); DENY is terminal per call (no silent retry).
- **Receipts:** every gateway invocation returns `audit_id` (`InvokeResult.as_dict`); one lineage
  edge per allowed call (`action:mcp-tool.<name>` → `app:mcp-session.<session>`); denied calls emit
  no lineage (the tool never ran). Installs, grants, publishes and exports land in screen 15.

## 10. API bindings (verified against mounted routers, inventory 2026-12-15)

Mount note: **all scraper routers mount under the `/v1/` prefix** (`POST /v1/scrape/start`,
`GET /v1/scraper/templates`); `06 §10` lists the same routers without the prefix.

| Mount | Verified routes | Status | Used by |
|---|---|---|---|
| `/v1/scrape` (`scrape_router`) | POST `/start` `/extract` `/fetch` `/deep_archive` `/ocr` `/parse_pdf` `/transcribe` `/cancel`; GET `/status/{job_id}` `/result/{job_id}` `/metrics/{job_id}` `/health` (12) | `live` | REST panel `curl` examples (start → status → result) |
| `/v1/scraper` (`template_router`) | GET `/templates` `/jobs` `/jobs/{job_id}/audit` `/jobs/{job_id}/audit/live` `/jobs/{job_id}/results` + siblings; POST `/templates/{template_id}/run` (11 routes per `06 §10`) | `live` | App provenance links (dataset rows → job → receipts) |
| `/v1/scraper/v2` (`scraper_v2_router`) | `/exports` ×5 (CRUD) · `/workflows` ×5 + `/steps` ×4 · `/runs` `/schedules` `/agent-skills` `/proxies` `/fingerprints` (40 total) | `live` storage — **exports delivery `spec-only · gap`** | Export records, packaged-source picker |
| `/mcp` + `/v1/mcp-gateway` | `GET /tools/list`, `POST /tools/call` — 82 tools (27 scraper-related) | `live` — unpermitted invisible (gateway rule) | MCP panel |
| `/v1/uptp` | POST/GET `/templates`, GET/PUT/DELETE `/templates/{template_id}`, POST `/templates/validate`, POST/GET `/instances`, GET `/instances/{instance_id}`, POST `/instances/{instance_id}/cancel` (10, per `07 §10`) | `live` substrate — **`ingest.web.archive` payload defect** (`{url}` vs `urls` list) | UPTP-packaged Data Apps dispatch |
| `/v1/capsules` | `POST /install` (`install:capsule`), `DELETE /installed/{installation_id}`, `POST /create|import`, lifecycle routes (14, per `07 §10`) | `live` — marketplace UI `spec-only · gap`; install↔approval wiring `spec-only` | Install = grant request, uninstall/revoke |
| Worker | `capsule_activities` | `live` | App activity provenance chips |

**Gap register (honest, per inventory 2026-12-15):**
- **Marketplace does not exist in code:** Data Apps marketplace is docs-mentions-only — every card,
  install and publish surface on this screen is a **design target** (`spec-only · gap`). The route
  substrates above are `live`; the marketplace glue is not.
- **Exports are CRUD-only:** `ScrapeExport` declares `json/csv/xlsx/xml/jsonl/parquet` with
  destination (S3/webhook/path) + `auto_export`, but **no code executes exports** (no consumer of
  `auto_export`/`destination`) — pure CRUD. Real formats today: `voyant.scraper.export`
  (JSON/CSV/XLSX inline), `voyant.scraper.stream` (JSONL), dashboard client-side JSON/CSV.
  Scheduled/auto delivery renders `spec-only · gap` — the UI never claims a file was delivered.
- **UPTP payload defect:** `ingest.web.archive` passes `{url}` while `ScrapeWorkflow` requires an
  `urls` list — verified broken payload; affected app cards carry a `known defect` chip until fixed.
- **Capsule tool-name mapping:** install/publish/dispatch tool spellings are `[inferred]`, pinned at
  implementation from `GET /mcp-gateway/tools/list`; the registry mixes
  `voyant.scraper.template.*` / `voyant.scraper.templates.*` variants `[unverified]`
  reconciliation item.

## 11. Benchmark traceability (`research/leading-systems-benchmark.md` · `08-PALANTIR-BENCHMARK.md` §8) + why-we-differ

| Requirement ID | Screen surface | Benchmark anchor | Why we differ |
|---|---|---|---|
| VOY-UIUX-F-06F-01 | Data Apps cards (versioned) | §1 Octoparse "Data Hub / Data Apps marketplace" — CLONE+AGENTIC · §2 Databricks Marketplace — SIMPLIFY | Cards carry governance: grants requested, provenance, receipts — and the marketplace honestly labels itself a design target |
| VOY-UIUX-F-06F-02 | Install = grant request | §4 exceed matrix "Agent drafts → human approves" · `07` install = grant request · `08-PALANTIR-BENCHMARK` §8 #15 request-access computing every required change + Approvals inbox — CLONE+AGENTIC | A human approves tool grants before the app can act; agents never self-approve (AC-AG-003) — Octoparse installs are downloads |
| VOY-UIUX-F-06F-03 | `Publish` (versioned) | §2 Databricks publishing/versioning — CLONE+AGENTIC · `08 §8` #11 publishing/versioning + changelog diffs | Agent drafts, human publishes; every version is a receipted decision |
| VOY-UIUX-F-06F-04 | MCP panel ("connect your AI agents") | §1 Octoparse MCP server — **EXCEED** (already ours: `/mcp-gateway`) · `08 §8` #12 typed agent tool picker + confirm-before-write — CLONE+AGENTIC | Tenant-bound principal + governed grants + receipts per call; unpermitted tools invisible; model shown as governed config id, never branding (VOY-UIUX-D-02) |
| VOY-UIUX-F-06F-05 | REST panel (`curl /v1/scrape/*`) | §1 "Open REST API + exports" — **EXCEED** (63 verified scraper routes) | Real routes + Bearer/tenant binding + fail-closed 403 semantics; token names only in docs |
| VOY-UIUX-F-06F-06 | Exports (formats + gap label) | §1 Octoparse exports (CSV/JSON…) — CLONE (restricted) | Model-declared enum shown honestly; no delivery claim without an executor |
| VOY-UIUX-F-06F-07 | Lineage + receipts note | §2 Unity Catalog lineage "impact before change" — CLONE+AGENTIC | Scraped data is lineage-enforced like any ingestion — receipts before marketing |

**Peer class + Octoparse clone face (research §2.1, §2.2):** this screen is the **Octoparse clone
face** of the suite — "Data Hub / Data Apps marketplace", MCP server and open REST API (§1) — while
the **Databricks-class integration** supplies the distribution spine (§2 Marketplace/SIMPLIFY,
publishing/versioning, Unity Catalog lineage "impact before change"). Peer status per §2.2 "Data
apps / marketplace add-to-agent" (Octoparse Data Hub class): **`partial`** — honesty note: install =
grant request and the marketplace glue is `spec-only · gap`; per §2.1 "Marketplace / Partner
Connect" is **`spec-only`** (docs-only marketplace over `live` `/v1/uptp` + `/v1/capsules`), and
"Delta Sharing / OpenSharing" is a **MISSING/decided** row (clean rooms CUT by decision). This
screen implements `08-PALANTIR-BENCHMARK` §8 must-clone **#11, #12, #15** (versioned publishing,
typed tool picker with confirm-before-write, request-access computing every required change) at
CLONE+AGENTIC fidelity.

**Where we exceed:** Octoparse packages data for products; Voyant packages it as **governed** apps —
grant-gated installs, human-only publish, receipts/lineage on every artifact, and gap honesty no
leading system matches.

## 12. Flows — `VOY-DESIGN-10` J4 (packaging & consumption) + DUAL-DRIVE Mermaid

```mermaid
flowchart TD
  AG[Agent rail Draft this app - package from workflow output] --> PUB[pending publish queue]
  PUB --> DEC{Human publish decision - human-only gate}
  DEC -->|publish - requester is not actor| PB[Publish Data App - versioned]
  DEC -->|amend or reject| AG
  DEC -->|requester is the actor| RS[REJECT-SELF - affordance hidden - no self-publish]
  HU[Human authors publish form] --> PB
  PB --> INS[Tool-sheet Install - grant request]
  INS --> GR{Human approves tool grants - approvals 14}
  GR -->|approve - human-only| ACT[App acts via MCP or REST within grants]
  GR -->|reject| INS
  GR -.->|Revoke grants or Uninstall - typed confirm| RV[Grants cut - receipts retained]
  ACT --> MCP[Tool-sheet Connect agent - MCP panel]
  ACT --> RES[Tool-sheet Copy endpoint or Copy curl - token names only]
  ACT --> LIN[Tool-sheet Open lineage or Open receipts]
  EXP[Tool-sheet Export now - format select] --> EXR[Export record - delivery spec-only gap]
  ACT --> REC[Lineage edges + receipts to screen 15]
  RV --> REC
  EXR --> REC
  P{Policy store reachable} -->|down fail-closed| PD[Installs grants MCP calls denied - degraded banner]
  PD -.-> REC
  AD[App degraded - known defect chip] --> REC
```

- Lane rule: agents may install apps and call MCP tools **within grants** and draft packages; humans
  browse, publish and grant. The lanes meet at the grant gate and in one receipt ledger.
- Honest edge: the marketplace canvas is `spec-only · gap`; the lanes above are the governance
  contract the live substrates (`/v1/capsules`, `/v1/uptp`, `/mcp-gateway`) will serve.
- J1/J8 coupling: exported rows keep provenance (job → receipts), so YACHAQ answers can cite
  scraped sources; the agent rail can propose "publish these rows as a Data App" from any Results
  row.

**Agent lane (flagship):**

```mermaid
sequenceDiagram
  actor H as Human Publisher
  actor A as Agent operator role
  participant G as MCP gateway
  participant S as Screen 06f
  participant L as Receipts ledger 15
  H->>A: package precios-ec rows as a Data App
  A->>G: voyant.scraper.workflow.run + export - draft package
  G-->>A: audit_id + draft app serp-v1 pending publish
  A->>S: draft lands in publish queue
  Note over A,H: REJECT-SELF — the agent never publishes and never approves its own grant request
  H->>S: Publish Data App - human-only - then Install
  S->>G: POST /v1/capsules/install - grant request created
  G-->>S: grant pending - app cannot act
  H->>S: Approve grants - human-only gate
  S->>L: publish receipt + install receipt + grant receipt - actor=human
  S->>L: MCP call receipts + lineage edges - same shape both lanes
```

**Human lane (parity — same artifact + receipt shape):**

```mermaid
sequenceDiagram
  actor H as Human Data Consumer
  participant S as Screen 06f
  participant G as API capsules + scrape routers
  participant L as Receipts ledger 15
  H->>S: browse marketplace - install app - grant request
  H->>S: Approve grants - human-only
  S->>G: app acts - MCP tool calls within grants
  G-->>S: results + audit_id per call
  H->>S: Copy curl then Export now - format select
  S->>G: POST /v1/scraper/v2/exports - record only
  G-->>S: export record - delivery spec-only gap
  S->>L: install + grant + export receipts - identical shape to agent lane
```

Lane rule: both lanes produce the **identical package/grant artifact schema and receipt shape**
(parity `17 §1.1`); only the actor field differs. Publish and grant approval exist solely in the
human lane, and REJECT-SELF (AC-AG-003) binds both lanes equally (§9).

## 13. Accessibility (WCAG 2.2 AA)

- Focus ring: `border.width.focus-ring` (2px) `theme.light.border-focus` + 2px offset, always
  visible (2.4.7); dialog traps focus and restores it on close.
- Color never the only signal (1.4.1): app status (`granted`/`grant pending`/`degraded`/`failed`) =
  color + icon + text; gap labels (`spec-only · gap`) = icon + label.
- Contrast: body text `theme.light.text-primary` on `theme.light.surface-card` (AA); brand text via
  `theme.light.brand-text` / `theme.dark.brand-text` (2-step ramp).
- Live regions: grant decisions and stream status announce via `aria-live="polite"`; fail-closed
  banners use `role="alert"`. Code blocks (`curl`) are focusable with accessible names; copy
  confirms via toast, not color alone.
- Motion: `motion.duration.*`; `prefers-reduced-motion: reduce` → `motion.duration.reduced`
  (2.3.3 / 2.2.2). Targets ≥24×24 CSS px on chips and card controls (2.5.8).
- Privacy rendering: Bearer token **names** only (`$VOYANT_TOKEN`) — never values; secret fields
  masked with mask badge (N-11); secrets never in `aria-label`s or copied strings.

## 14. Telemetry + acceptance criteria

Telemetry (to `/alerting` + audit): `scraper.hub.app_viewed`, `scraper.hub.install_requested`,
`scraper.hub.grant_approved|rejected|revoked`, `scraper.hub.app_published`,
`scraper.hub.mcp_tool_called`, `scraper.hub.export_requested|export_failed`,
`scraper.hub.marketplace_gap_shown`. Every event carries tenant, actor (user/agent), app id +
version; agent events carry `audit_id`.

| AC | Statement |
|---|---|
| AC-06F-001 | Every marketplace surface renders its honest status (`spec-only · gap` where the marketplace glue is missing); the empty state is editorial + `Publish` CTA — never placeholder apps (N-02). |
| AC-06F-002 | Clicking `Install` creates a grant request rendered `grant pending`; the app cannot act until a human approves the requested `execute:tool:<name>` grants; an agent principal cannot approve its own request (AC-AG-003). |
| AC-06F-003 | An agent-drafted package lands as `pending publish`; only a human `Publish` creates a version, and the draft's provenance lane + receipt are visible on the version. |
| AC-06F-004 | The MCP panel renders exactly `GET /mcp-gateway/tools/list` (unpermitted tools invisible, never greyed), binds the principal to the tenant (mismatch 403), and renders the agent model as governed configuration data from System Settings (no branding anywhere in the panel — VOY-UIUX-D-02). |
| AC-06F-005 | The REST panel's `curl` works against `/v1/scrape/start|status|result` with Bearer auth + `X-Tenant-ID`; docs/UI show token **names** only, and a JWT↔tenant mismatch demonstrates the 403 card. |
| AC-06F-006 | The export form offers JSON · CSV · Excel · XML · JSONL · Parquet (model-declared enum) and labels scheduled/auto delivery `spec-only · gap`; a failed export shows `failed` + inline error + `Retry` writing a new receipt — never a false "delivered" claim. |
| AC-06F-007 | Every app and export row links its lineage edges + receipts ("like any ingestion"); a missing edge renders an explicit "not recorded" chip, never silence. |
| AC-06F-008 | Policy-store outage renders the fail-closed banner and denies installs, grants and MCP calls; no optimistic grant/tool rows (`09 AC-AG-005`). |
| AC-06F-009 | JWT↔`X-Tenant-ID` mismatch renders the hard denial state (403 card with reason) — no empty grid (parity `06 AC-06-005`). |
| AC-06F-010 | Uninstall/revoke shows typed confirmation + cascade preview (grants, activities) and states "receipts are retained"; revoked grants cut agent access with a receipt (`07 AC-07-009`). |
