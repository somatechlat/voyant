# VOY-UIUX-F-06A — Scraper Hub · Web Data Home (intent-first entry to the web-data platform)

**Compliance:** ISO/IEC/IEEE 29148:2018 · ISO 9241-11 · ISO 9241-210 · ISO/IEC 25010:2023 · WCAG 2.2 AA
**Status:** Screen specification of record (forward screen — UI `spec-only`). Honesty markers used
throughout: `live` / `partial` / `spec-only · gap` / `[inferred]` / `[unverified]`, bound to the code
inventory of 2026-12-15. No claim in this file exceeds what the mounted routers and registered MCP
tools can prove.
**ID scheme:** screens `VOY-UIUX-F-06A-<nn>`; acceptance `AC-06A-<nnn>`.
**Visual contract:** `docs/design/mockups/06a-scraper-hub.html` (token-locked mockup presented for
approval before build).
**Parent docs:** `screens/06-scraper.md` (API spine §9–§10, template to mirror) ·
`research/leading-systems-benchmark.md` (§0 dual-drive law, §1 Octoparse) ·
`research/dashboard-ux-best-practices.md` (§4 Carbon shell, §5 inbox discipline) ·
`09-AGENTIC-ADMIN.md` (§8 states, AC-AG-003) · `10-FLOWS.md` (J4).
**Tokens:** `docs/design/tokens/voyant-tokens.json` referenced **by name only** — raw hex is a gate
violation.

---

## 1. Purpose + user stories

The Scraper Hub is the **intent-first home** of the Voyant web-data platform. A human (or an agent
proposing on their behalf) arrives with an *outcome* — product prices, business leads, SERP
monitoring, documents — and the hub routes that intent into the right lane: prebuilt templates
(06b), the Web Agent workspace (06c), jobs (06e), or Data Apps (06f). The hub never pretends a
capability exists: every pillar and KPI carries its honest status (`live` / `partial` /
`spec-only · gap`).

- **US-06A-A** *Business analyst:* "As an analyst, I state what data I need (or paste a URL) and I
  land on a template or a Web Agent draft — I never start from a feature menu."
- **US-06A-B** *Operator:* "As an operator, I read the KPI strip and the recent-jobs table, and I
  jump straight to the failing job's step audit (06e)."
- **US-06A-C** *Agent (operator role):* "As an agent with granted tools, I post needs-you items to
  the hub INBOX (drafted templates, unattended-run approvals) and link each one to its receipt."
- **US-06A-D** *New-tenant admin:* "As a fresh tenant's admin, I get an editorial empty state, the
  quick-starts, and a getting-started checklist that reflects real progress."
- **US-06A-E** *Auditor:* "As an auditor, I see which hub actions were agent-driven vs human-driven
  and open the shared receipts for any of them."

### 1.1 DUAL-DRIVE (VOY-UIUX-D-01) — agent lane / human lane / meeting points

| Lane | Surface on this screen | Powers | Limits |
|---|---|---|---|
| Agent-driven | Agent rail proposals + INBOX items ("connect this site", "draft workflow for…", needs-you entries) via granted tools (`voyant.scraper.task.create`, `voyant.scraper.ai.match`, `voyant.scraper.templates.generate` — `live`/`partial` per §9) | drafts run configs, quick-start suggestions, template proposals; executes within grants | never marks a human's needs-you item done on the human's behalf; REJECT-SELF (AC-AG-003) — never approves its own request; unpermitted tools invisible (fail-closed); secrets never (human-only) |
| Human-driven | Intent bar, quick-start chips, KPI drill, jobs links, INBOX ack, checklist | runs the same artifacts, decides, kills, revokes | unattended agent drafts still pass the approval gate (J4) |

**Where the lanes meet:** (1) **approval gate** — every agent-drafted schedule/template/quick-start
config surfaces in the INBOX "needs-you" group and in `/approvals` (screen 14); (2) **shared
receipts** — both lanes write the same receipts (`audit_id`, lineage edges, before/after) into the
one ledger (screen 15). Secrets/credentials are **human-only** (`09 §6`) and are never rendered
here. Schedule-related surfaces are additionally labeled `spec-only · gap: scheduler not implemented
(storage-only)` — see §10 gap register; the hub must not imply that a cron will fire. Plan provenance
labels follow §9 — LLM (configurable, System Settings) vs deterministic matcher (VOY-UIUX-D-02).

### 1.2 Requirement register (shall)

| ID | Requirement (shall) | AC |
|---|---|---|
| VOY-UIUX-F-06A-01 | The hub shall accept an intent (pasted URL or free-text description) and route it to template search (06b) or Web Agent intake (06c) with the intent preserved | AC-06A-008 |
| VOY-UIUX-F-06A-02 | The hub shall offer use-case quick-starts (product prices · business leads · SERP monitoring · documents/PDF) that deep-link prefilled into 06b/06c | AC-06A-008 |
| VOY-UIUX-F-06A-03 | The three pillars (Web Agent · Stealth Browsers · Cloud Scaling) shall render honest capability status; unimplemented capabilities carry `spec-only · gap` labels and no actionable CTA | AC-06A-006 |
| VOY-UIUX-F-06A-04 | The KPI strip and recent-jobs table shall be computed only from verified feeds; failed feeds render `unavailable`, never fabricated numbers | AC-06A-002 |
| VOY-UIUX-F-06A-05 | The INBOX shall group items into **needs-you** and **receipts & updates**, each deep-linking to its decision or evidence surface | AC-06A-004, AC-06A-005 |
| VOY-UIUX-F-06A-06 | The getting-started checklist shall reflect per-tenant real progress and never claim a step done without its receipt | AC-06A-010 |

## 2. High-fidelity annotated mock (shell nav + agent rail + home canvas)

```
┌────────────────────────────────────────────────────────────────────────────────────────────────┐
│ A SHELL TOP BAR · tenant switcher · X-Tenant-ID bound (403 on JWT mismatch) · Cmd+K · INBOX · ES/EN│
├───────────────┬──────────────────────────────────────────────────────────────┬─────────────────┤
│ B  SHELL NAV  │ C  SCREEN HEADER — Web Data            [Live ●] [+ New Run]   │ D  AGENT RAIL   │
│  (saas-sidebar│  Home · Templates · Web Agent · Jobs      (role=tablist)       │ (global, acts   │
│  layout)      │──────────────────────────────────────────────────────────────│ on current view)│
│  Dashboard    │ E  INTENT BAR — "Paste a URL or describe the data you need"   │ ▸ "Conectar     │
│  Jobs         │    [Find templates] [Ask Web Agent]                           │   este sitio"   │
│  Sources      │──────────────────────────────────────────────────────────────│   [Proponer]    │
│  Governance   │ F  QUICK-STARTS (intent chips)                               │─────────────────│
│  Capsules     │  [Product prices] [Business leads] [SERP monitoring] [Docs]  │ Últimas         │
│  Ontology     │──────────────────────────────────────────────────────────────│ propuestas      │
│  Audit Log    │ G  THREE PILLARS (status honesty)                            │ · workflow      │
│  SQL Console  │  Web Agent ················ live → 06c                        │   "precios-ec"  │
│  Search       │  Stealth Browsers ·········· spec-only · gap (not wired)      │   [Revisar]     │
│  Scraper ◄    │  Cloud Scaling ············· spec-only · gap (no scheduler)   │─────────────────│
│  Settings     │──────────────────────────────────────────────────────────────│ Contexto        │
│  Tenants      │ H  KPI STRIP (stat tiles)                                    │ en vista:       │
│  Agents       │  rows extracted · jobs running · success rate · templates     │ Web Data Home   │
│  MCP Playground│  (drill → 06e; feed-unavailable tiles say so)               │ [Aplicar]       │
│  Approvals    │──────────────────────────────────────────────────────────────│                 │
│  …            │ I  ENTRY LINKS: [Template Gallery 06b] [Data Apps 06f]       │                 │
│               │──────────────────────────────────────────────────────────────│                 │
│               │ J  RECENT JOBS (→ 06e)          │ K  INBOX                  │                 │
│               │  job · template · status · rows  │ ▸ needs-you               │                 │
│               │  8f21 · precios-ec · succeeded   │   · template draft [OK]   │                 │
│               │  7c02 · leads-amazon · failed ✖   │   · schedule draft [OK]   │                 │
│               │  [View all jobs]                 │ ▸ receipts & updates      │                 │
│               │──────────────────────────────────│   · run 8f21 receipt      │                 │
│               │ L  GETTING-STARTED CHECKLIST      │   · lineage updated       │                 │
│               │  ✔ run a template · ✔ review a    │   [Ver lista]             │                 │
│               │    job · ○ bind credentials       │                           │                 │
│               │    (human-only) · ○ schedule [gap]│                           │                 │
├───────────────┴─┴──────────────────────────────────────────────────────────────┴─────────────────┤
│ M STATUS FOOTER · policy-store: OK · jobs running: 2 · scheduler: not implemented (storage-only) │
└────────────────────────────────────────────────────────────────────────────────────────────────────┘
```

## 3. Layout regions (→ tokens)

| Region | Purpose | Geometry / tokens |
|---|---|---|
| A Shell top bar | Tenant switcher, command palette, INBOX trigger, i18n, WS status | `layout.content-padding`, `theme.light.surface-elevated`, `zIndex.sticky` |
| B Shell nav | Global navigation (shipped `saas-sidebar`) | `layout.sidebar-width` (240px) / `layout.sidebar-collapsed` (64px), `theme.light.surface-sidebar` |
| C Screen header | Title (`typography.size.h2`, `typography.family.display`, `typography.weight.black`), tab strip `role=tablist`, primary CTA | `radius.md` tabs, active tab `theme.light.brand` + `theme.light.text-on-brand` |
| D Agent rail | Proposals act on *current view* (intent bar content, job row, KPI tile) | `layout.detail-panel-width` (400px) → 48px; `theme.light.surface-card`; `shadow.glass` |
| E Intent bar | One-line intent input + two routing CTAs | `theme.light.surface-input`, `radius.full`, `typography.size.h3` hint text |
| F Quick-starts | Four intent chips deep-linking prefilled | `radius.full` chips, `spacing.2` gaps |
| G Three pillars | Capability cards with honest status badges | `theme.light.surface-card`, status badge = icon + label + text (never color-only) |
| H KPI strip | Stat tiles (Grafana/Carbon pattern, research §5) | tile grid, `theme.light.surface-card`, `typography.size.h2` values |
| I Entry links | Deep links to 06b / 06f | secondary buttons, icon + label (Carbon §4) |
| J Recent jobs | Compact job table → 06e detail | `layout.table-row-height` (40px) rows |
| K INBOX | Grouped notifications: needs-you / receipts & updates | `.inbox-panel` pattern (research §5); severity pills |
| L Checklist | Per-tenant onboarding progress | ordered list, checked = receipt-linked |
| M Status footer | Fail-closed indicators: policy store, jobs, scheduler gap, tenant, locale | `theme.light.warning-bg` when degraded or gap-labeled |

## 4. Buttons & controls

| Control | Class | Behavior |
|---|---|---|
| `+ New Run` | primary (`theme.light.brand`, `radius.full`) | Opens run form over a template → `POST /v1/scraper/templates/{id}/run` (`live` — Temporal dispatch; parity `06 §4`) |
| `Find templates` | secondary | Routes intent text → 06b search (`GET /v1/scraper/templates/search?q=…`, `live`) |
| `Ask Web Agent` | secondary | Routes intent text → 06c intake, task statement prefilled (`spec-only` UI over `live` intent routes, §10) |
| Quick-start chips | secondary chips | Deep-link 06b (category-filtered) or 06c (prefilled statement) with intent preserved |
| Pillar card `Web Agent` | nav card | Opens 06c |
| Pillar cards `Stealth Browsers` / `Cloud Scaling` | nav card, CTA disabled | Renders gap label only — no actionable run CTA (`spec-only · gap`, §10 register) |
| KPI tile | stat tile | Drill → 06e jobs/rows view (tiles render `unavailable` on feed failure) |
| `View all jobs` / job row | link | 06e job detail + step audit (`GET /v1/scraper/jobs/{job_id}/audit`, `live`) |
| INBOX item `OK` (ack) | secondary | Writes receipt (ack event + `audit_id`); deep-links to 14 (needs-you) or 15 (receipts) |
| Checklist item | checkbox (stateful) | Only checkable when its receipt exists; schedule item permanently labeled with scheduler gap |
| Agent rail `Proponer` | primary (rail) | Drafts a proposal for the current view → `pending-approval` (never self-approved) |

## 5. Forms & fields

**Intent bar** (single field): `intent` (text or URL, `typography.size.h3`); submits via `Cmd+Enter`
or the two routing CTAs. URL-shaped input pre-branches to template URL match
(`voyant.scraper.ai.match`, **deterministic keyword scoring, zero LLM** — provenance chip shown);
free text branches to Web Agent intake where the plan lane is labeled (see `06c §1.1`; model routing
is governed config (System Settings, 18) — never a marketing string; LLM-agnostic, VOY-UIUX-D-02).
**Quick-start capture:** chips carry a hidden `use_case` + `category` preset consumed by 06b/06c.
**Run form:** identical to `06 §5` (template select, target URLs, `TemplateParam` overrides,
`run_mode` sync/async) — validation gate parity: a template failing `GET /v1/scraper/templates/validate`
cannot run. **INBOX filters:** group (needs-you / receipts & updates), actor (human/agent), severity.
**Checklist state:** per tenant, derived from receipts — never a local-only flag.

## 6. State matrix (all nine states, per `09 §8`)

| State | Rendering rule |
|---|---|
| **empty** (new tenant, zero jobs) | Editorial voice (`typography.family.editorial`, italic): "Your web-data platform is ready — what should we collect first?" + quick-starts + checklist; recent-jobs table replaced by the same voice, not a bare empty grid. Agent rail suggests one quick-start (proposal, not action). |
| **loading** | Skeleton tiles/rows (`theme.light.surface-card-hover`, `motion.duration.slow` shimmer) + `aria-live="polite"` status |
| **denied (403/401)** | Hard denial card: reason (`read:scraper` / tenant binding), request id, "no data shown" — never an empty list. JWT↔`X-Tenant-ID` mismatch → 403 card citing `tenant-binding` (parity `06 §6`) |
| **degraded (policy store down)** | Fail-closed banner `theme.light.warning-bg` + icon + label: "Governance unavailable — runs are denied". No optimistic KPI/job rows; `+ New Run` disabled (`09 §8`) |
| **partial-data** | KPI tiles whose feed failed show `unavailable` + last-success timestamp; stale job rows carry `stale` badge; one failing tile never blanks the strip |
| **pending-approval** | INBOX needs-you items carry `pending-approval` chip + "review in Approvals" (14); agent-drafted items labeled with actor + receipt link |
| **conflict** | Two humans acking/amending the same INBOX item → conflict banner with both revisions, `Amend` / `Overwrite` (typed confirm). Undo is a new receipt, never a silent revert |
| **offline** | WS/status drop → footer badge "Offline" within `motion.duration.slow`; all mutating buttons disabled; KPI values remain visible labeled with capture time |
| **long-text / i18n** | ES-EC/EN strings wrap at `spacing.4`; long template/job names truncate with ellipsis + full value on focus (title + aria-label); locale dates; German-length labels wrap, never clip |

## 7. Interactions + keyboard map

| Key | Action |
|---|---|
| `Cmd+K` | Command palette (global; deep-links `/admin/scraper?tab=…`, 06b/06c/06e) |
| `Cmd+Enter` | Submit intent bar (routing to 06b or 06c) |
| `/` | Focus intent bar |
| `G` then `T` / `G` then `W` / `G` then `J` | Go to Templates (06b) / Web Agent (06c) / Jobs (06e) |
| `I` | Toggle INBOX panel (Carbon header-panel pattern) |
| `↑` / `↓` (INBOX list) | Move between grouped items |
| `E` (on INBOX item) | Ack + open receipt |
| `Esc` | Close panel / clear intent |
| `?` | Keyboard map overlay |

Focus order: A → B → C → E → F → G → H → I → J → K → L → D (agent rail last, per shell law `00`).

## 8. Permission & tenant matrix

| Action | Tenant admin | Agent owner | Auditor | Agent (API principal) |
|---|---|---|---|---|
| View hub, KPIs, jobs | ✔ | ✔ | ✔ (own tenant) | ✔ if `read:*` + permitted tool |
| Submit intent / open 06b-06c prefilled | ✔ | ✔ | ✔ (no writes) | ✔ propose only (rail) |
| Run template from quick-start | ✔ (`write:jobs`) | ✔ | ✖ | ✔ only via granted tools (`execute:tool:…`) |
| Ack INBOX item | ✔ | ✔ own | ✔ (read + export) | ✖ (may *create* items via granted tools, never ack human decisions) |
| Checklist completion | derived from receipts (any role sees; only receipts change it) | — | — | — |
| Bind credentials/secret | **human-only** (`09 §6`) | draft only | ✖ | ✖ never sees secrets |
| Proxy/fingerprint admin (stealth pillar target) | ✔ (06 §8) | ✖ | ✖ | ✖ never (anti-bot assets) |

Tenant rule: every route is tenant-scoped (`X-Tenant-ID` bound to JWT; mismatch 403). Cross-tenant
`job_id`/`template_id` → 404/403, never a leak.

## 9. AGENT CONTRACT (this screen)

- **Tools invocable here (registered names, via `POST /mcp-gateway/tools/call`):**
  `voyant.scraper.ai.match` (deterministic keyword scoring — `live`), `voyant.scraper.ai.generate`
  (deterministic, zero LLM — `live`), `voyant.scraper.task.create|run|status`,
  `voyant.scraper.templates.list|search|generate|create`, `scrape.fetch|extract` (`live`).
  Unpermitted tools are **invisible** — the UI renders exactly `GET /mcp-gateway/tools/list`
  (fail-closed, `09 §1`). Exact spellings pinned at implementation from
  `GET /mcp-gateway/tools/list`; the registry currently mixes `voyant.scraper.template.*` and
  `voyant.scraper.templates.*` variants `[unverified]` reconciliation item.
- **Approval-required:** any agent-drafted schedule or export config (and note: schedules are
  `spec-only · gap` storage-only today, §10); any quick-start config that would run unattended.
- **Forbidden moves:** agents never see/echo secrets; never approve their own request (self-grant
  affordance hidden — AC-AG-003); never ack a human's needs-you item as done; never render an
  unpermitted tool; DENY is terminal per call (no silent retry).
- **Receipts:** every gateway invocation returns `audit_id` (`InvokeResult.as_dict`); INBOX acks,
  quick-start runs, and checklist changes all write receipts to the shared ledger (screen 15).
- **Plan provenance rule:** the hub labels the producing lane of every agent-authored artifact
  (`intent engine (LLM-planned)` vs `deterministic matcher (zero LLM)`) — see `06c §1.1`.

## 10. API bindings (verified against mounted routers, inventory 2026-12-15)

Mount note: **all scraper routers mount under the `/v1/` prefix** (`GET /v1/scraper/templates`,
`POST /v1/scrape/start`); `06 §10` lists the same routers without the prefix.

| Mount | Verified routes | Status | Used by |
|---|---|---|---|
| `/v1/scraper` (`template_router`) | GET `/templates` `/templates/categories` `/templates/search` `/templates/validate` `/templates/{template_id}` `/templates/{template_id}/preview` `/jobs` `/jobs/{job_id}/audit` `/jobs/{job_id}/audit/live` `/jobs/{job_id}/results` (10) | `live` | Recent jobs, KPI feed, 06b links |
| `/v1/scraper` run | POST `/templates/{template_id}/run` (1) | `live` — executes (Temporal dispatch) | `+ New Run`, quick-start runs |
| `/v1/scrape` (`scrape_router`) | POST `/start` `/extract` `/fetch` `/deep_archive` `/ocr` `/parse_pdf` `/transcribe` `/cancel`; GET `/status/{job_id}` `/result/{job_id}` `/metrics/{job_id}` `/health` (12) | `live` | KPI + per-job metrics (`/metrics/{job_id}` feeds success-rate/rows tiles) |
| `/v1/scraper/v2` (`scraper_v2_router`) | 40 tenant-scoped CRUD routes (`/proxies` `/fingerprints` `/runs` `/schedules` `/exports` `/agent-skills` `/workflows` `/steps`) | `live` storage · **schedules `spec-only · gap`** | Stealth/Cloud pillars' backing config (not wired — see register) |
| WebSocket | `ws/scraper/visual/` (`ScraperConsumer`) · `ws/scraper/` (`VoyantConsumer`) | `live` | Status footer only on this screen |
| Governance feeds | `/approvals` `/audit` `/alerting` (per `09`/`10` specs) | `[inferred]` — feed route pinned at implementation from `GET /mcp-gateway/tools/list` | INBOX grouping |

**Gap register (honest, per inventory 2026-12-15):**
- **Scheduler not implemented:** `ScrapeSchedule` (cron_expr, timezone, enabled) and
  `/v1/scraper/v2/schedules` CRUD exist, but **no scheduler executes cron** — dead config. Cloud
  Scaling pillar and every "runs while you sleep" affordance render `spec-only · gap: scheduler not
  implemented (storage-only)`. Unattended runs remain approval-gated in design (J4) *and*
  non-executing today.
- **Stealth not wired:** real stealth exists only in the Octopus fetch arms (playwright-stealth,
  curl-cffi TLS impersonation, camoufox); the proxy pool + fingerprint engines are built but
  **disconnected from fetch paths**; CAPTCHA solving **does not exist** (deliberately removed per
  v4.0 spec). The Stealth pillar is `spec-only · gap` until wired; no CAPTCHA claim anywhere in UI.
- **KPI aggregation:** no aggregate KPI endpoint exists — tiles are computed from `/v1/scraper/jobs`
  + `/v1/scrape/metrics/{job_id}` client-side `[inferred]`; tile math pinned at implementation.
- **Template catalog honesty:** the DB-backed gallery is empty on a fresh install (see `06b §10`);
  the hub's `templates` KPI tile must read `unavailable`/`0` with an explanatory link to 06b, never
  imply 52 shipped rows.

## 11. Benchmark traceability (`research/leading-systems-benchmark.md`) + why-we-differ

| Requirement ID | Screen surface | Benchmark anchor | Why we differ |
|---|---|---|---|
| VOY-UIUX-F-06A-01 | Intent bar (URL or description) | §1 Octoparse "web data platform for humans and agents" hero — CLONE+AGENTIC | Intent routes into *governed* lanes with provenance chips; every agent draft is reviewable |
| VOY-UIUX-F-06A-02 | Use-case quick-starts | §1 Octoparse quick starts (prices · leads · SERP · docs) — CLONE | Quick-starts deep-link prefilled and land inside approval-gated, receipted flows |
| VOY-UIUX-F-06A-03 | Three pillars w/ honest status | §1 Octoparse stealth browsers + cloud scaling — CLONE (restricted) | We label gaps (scheduler storage-only, stealth unwired, no CAPTCHA) instead of marketing them |
| VOY-UIUX-F-06A-04 | KPI strip + recent jobs | §5 Grafana/Datadog RED stat tiles — CLONE | Tiles fail honest (`unavailable`), and each drill ends in a per-step audit + receipts |
| VOY-UIUX-F-06A-05 | INBOX (needs-you / receipts & updates) | §4 Carbon header panels + §5 "a single inbox beats scattered dots" — CLONE | Two groups map to the dual-drive law: decisions (needs-you) vs evidence (receipts) — one truth, two drivers |
| VOY-UIUX-F-06A-06 | Getting-started checklist | §1 Octoparse onboarding-by-intent — SIMPLIFY | Checklist items are receipt-derived; the schedule item self-reports the scheduler gap |

**Where we exceed:** no leading system in the benchmark pair labels its own unimplemented
capabilities on the home screen; Voyant's hub is a *trust surface* (status honesty, receipts,
dual-drive grouping) rather than a marketing landing.

**Palantir must-clone (`08` §8):** **#1** discover-before-query home (the hub is the orientation
hub) · **#12** typed agent tool picker + confirm-before-write + citations (agent rail proposals
carry provenance chips and stay `pending-approval`) · **#15** Approvals inbox (needs-you items →
screen 14). **Benchmark (Databricks-class):** `research/leading-systems-benchmark.md` §2.2
"Web-data templates, cloud runs (Octoparse-class)" — status `partial` (honesty: scheduler
`spec-only · gap` storage-only; gallery unseeded) + §2.1 register row "Lakeflow Jobs + Table Update
Triggers" — Voyant status `MISSING` (no cron runner) — **where we exceed:** the home screen labels
its own gaps instead of marketing them, and every lane ends in the shared receipt ledger.

## 12. Flows — `VOY-DESIGN-10` J4 (extended web-data intake) + Mermaid

```mermaid
flowchart TD
  I[Intent URL or description] --> R{Route}
  FT[Find templates + Ask Web Agent] --> R
  QS[Quick-start chips] --> R
  R -->|URL or use-case match| T[06b Template Gallery prefilled]
  R -->|free-text outcome| W[06c Web Agent intake prefilled]
  T --> TV{Template validate}
  TV -->|fail| NB[Run blocked - fail-closed]
  TV -->|pass| U[+ New Run]
  W --> D[Agent draft + checks]
  D -.->|needs-you| N[INBOX needs-you]
  N --> GD{Human decision - approval gate}
  GD -->|approve| U
  GD -->|amend or reject| D
  RA[Agent rail Proponer] -.->|pending-approval| N
  U --> J[Job + step audit live]
  VJ[View all jobs + KPI drill] --> J
  J --> K[Receipts + lineage + INBOX receipts and updates]
  K --> AK[INBOX ack - receipt]
  K --> CK[Checklist item - receipt-derived]
  PL[Pillar Web Agent live] --> W
  PG[Pillar Stealth + Cloud - spec-only gap - no CTA]
  CB[Bind credentials] -.-> HU[Human-only]
  PO[Policy store outage] -.-> DN[Runs denied - fail-closed]
```

Flagship agent lane (agent draft → needs-you → human decision, J4):

```mermaid
sequenceDiagram
  actor H as Human
  participant R as Agent rail
  participant G as MCP gateway
  participant S as Scraper Hub
  participant L as Receipts ledger
  H->>R: connect this site and schedule nightly runs
  R->>G: tools/call task.create + templates.generate
  G-->>S: draft posted to INBOX needs-you
  Note over R,H: REJECT-SELF — agent never acks a human decision or approves its own draft
  H->>S: decide in Approvals — human-only gate
  S->>G: POST /v1/scraper/templates/{id}/run
  G-->>S: job + step audit updates KPI + checklist
  S-->>L: audit_id + receipt + lineage edge
```

Human lane at parity (same artifact + receipt shape, actor differs):

```mermaid
sequenceDiagram
  actor H as Human
  participant U as Hub intent bar
  participant G as Scraper API
  participant S as Jobs view 06e
  participant L as Receipts ledger
  H->>U: paste URL and pick quick-start
  U->>G: GET /v1/scraper/templates/search
  G-->>U: template results prefilled to 06b
  H->>G: POST /v1/scraper/templates/{id}/run
  G-->>S: job + step audit
  S-->>L: audit_id + receipt + lineage edge
```

- Lane rule: both routes end in the same job semantics — transactional run semantics (parity `08 §3`
  aborted-txn; `06 §12`), and the same receipt ledger.
- J1/J8 coupling: hub jobs surface again in Mission Control and search/lineage (YACHAQ provenance).

## 13. Accessibility (WCAG 2.2 AA)

- Focus ring: `border.width.focus-ring` (2px) `theme.light.border-focus` + 2px offset, always
  visible (2.4.7). INBOX and tiles are keyboard-reachable in the §7 order.
- Color never the only signal (1.4.1): pillar status = icon + label + text (`live` / `partial` /
  `spec-only · gap`); job status uses the shipped `succeeded`/`failed`/`running`/`queued` labels.
- Contrast: body text `theme.light.text-primary` on `theme.light.surface-card` (AA); brand text via
  `theme.light.brand-text` / `theme.dark.brand-text` (2-step ramp).
- Live regions: KPI refresh and INBOX arrivals announce via `aria-live="polite"`; hard denial and
  degraded banners use `role="alert"`.
- Dialogs: `role="dialog"` `aria-modal="true"` + focus trap + `Esc` (shipped pattern). Tables
  `role="table"` with `aria-label`.
- Motion: `motion.duration.*`; `prefers-reduced-motion: reduce` → `motion.duration.reduced`
  (2.3.3 / 2.2.2). Targets ≥24×24 CSS px on chips and INBOX controls (2.5.8).

## 14. Telemetry + acceptance criteria

Telemetry (to `/alerting` + audit): `scraper.hub.intent_submitted`, `scraper.hub.quickstart_opened`,
`scraper.hub.pillar_opened`, `scraper.hub.kpi_drill`, `scraper.inbox.acked`,
`scraper.hub.checklist_item_done`, `scraper.hub.feed_unavailable`. Every event carries tenant, actor
(user/agent), and the receiving screen; agent events carry `audit_id`.

| AC | Statement |
|---|---|
| AC-06A-001 | On a new tenant with zero jobs, the hub renders the editorial empty state + quick-starts + checklist — never a bare empty table. |
| AC-06A-002 | KPI tiles are computed only from verified feeds (`/v1/scraper/jobs`, `/v1/scrape/metrics/{job_id}`); a failed feed renders `unavailable` with last-success timestamp — never fabricated numbers (N-02). |
| AC-06A-003 | Policy-store outage renders the degraded fail-closed banner and disables `+ New Run` and quick-start runs; no optimistic job/KPI rows (parity `06 AC-06-006`). |
| AC-06A-004 | Every INBOX item lands in exactly one group (needs-you or receipts & updates) and deep-links to its decision surface (14) or evidence surface (15). |
| AC-06A-005 | Agent-authored INBOX items show actor label + provenance lane + receipt link; an ack writes a receipt — no silent state change. |
| AC-06A-006 | Stealth and Cloud-Scaling pillar surfaces render `spec-only · gap` labels (scheduler storage-only; proxy/fingerprint unwired; no CAPTCHA) and expose no run CTA. |
| AC-06A-007 | JWT↔`X-Tenant-ID` mismatch renders the hard denial state (403 card with reason) — no empty lists (parity `06 AC-06-005`). |
| AC-06A-008 | A quick-start or intent submission reaches 06b or 06c prefilled within ≤3 interactions (U-05) with the intent text preserved verbatim. |
| AC-06A-009 | Offline state disables all mutating controls within `motion.duration.slow` and preserves last KPI values labeled with capture time. |
| AC-06A-010 | A checklist item can only complete when its receipt exists in the ledger; the schedule item additionally displays the scheduler gap label and cannot imply an executing cron. |
