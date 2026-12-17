# VOY-UIUX-F-06B — Template Gallery & Bundles (catalog-driven acquisition of prebuilt scrapers)

**Compliance:** ISO/IEC/IEEE 29148:2018 · ISO 9241-11 · ISO 9241-210 · ISO/IEC 25010:2023 · WCAG 2.2 AA
**Status:** Screen specification of record (forward screen — UI `spec-only`). Honesty markers used
throughout: `live` / `partial` / `spec-only · gap` / `[inferred]` / `[unverified]`, bound to the code
inventory of 2026-12-15. The template catalog has a material shipping gap (see §10 register) — this
spec states it plainly; the mockup's bundle cards are the **design target, not shipped data**.
**ID scheme:** screens `VOY-UIUX-F-06B-<nn>`; acceptance `AC-06B-<nnn>`.
**Visual contract:** `docs/design/mockups/06b-scraper-templates.html` (token-locked mockup presented
for approval before build).
**Parent docs:** `screens/06-scraper.md` (§5 run form, §9–§10 API spine, AC-06-002) ·
`research/leading-systems-benchmark.md` (§0 dual-drive law, §1 Octoparse bundles/gallery,
§2.1–§2.2 Databricks peer class) · `08-PALANTIR-BENCHMARK.md` (§8 must-clone #1/#3/#7/#10/#11) ·
`research/dashboard-ux-best-practices.md` (§3 human review of AI drafts) ·
`09-AGENTIC-ADMIN.md` (AC-AG-003, §8 states) · `10-FLOWS.md` (J4).
**Tokens:** `docs/design/tokens/voyant-tokens.json` referenced **by name only** — raw hex is a gate
violation.

---

## 1. Purpose + user stories

The Template Gallery is how web data **acquisition scales without authoring**: browse, search,
preview and run prebuilt scrapers — and publish new ones through a human-reviewed pipeline. Every
template in the DB catalog is either human-authored or **agent-drafted and human-approved**; every
run is a job with receipts (parity `06`). A template that fails validation cannot run (fail-closed
at the run gate, AC parity `06 AC-06-002`).

- **US-06B-A** *Data analyst:* "As an analyst, I paste a target URL or describe my need and the
  gallery ranks matching templates so I don't rebuild known scrapers."
- **US-06B-B** *EC compliance analyst:* "As an analyst in Ecuador, I open the EC Business Bundle
  (SRI facturas · banco central · superintendencia) and run a prebuilt extractor against the real
  public source."
- **US-06B-C** *Agent (operator role):* "As an agent with granted tools, I draft a template
  (selectors + workflow steps) and submit it for human review — it enters the catalog only after a
  human approves it."
- **US-06B-D** *Template author:* "As an author, I preview a template's steps and parameters, fix
  what validation reports, and publish it for my tenant."
- **US-06B-E** *Auditor:* "As an auditor, I see who authored each template (human or agent), its
  validation verdict, and the receipts of every run it produced."

### 1.1 DUAL-DRIVE (VOY-UIUX-D-01) — agent lane / human lane / meeting points

| Lane | Surface on this screen | Powers | Limits |
|---|---|---|---|
| Agent-driven | "Publish a template" drafts arriving in the review queue: `voyant.scraper.templates.create` / `voyant.scraper.templates.generate` (`live`), matcher assist via `voyant.scraper.ai.match` (deterministic keyword scoring, zero LLM) | drafts name/category/params/selectors/workflow steps; runs templates via granted tools; *requests* template/bundle adoption (install = grant request) | never approves its own draft — **REJECT-SELF** (AC-AG-003); an install/adopt of a template or bundle is a **grant request**, never a self-grant; never bypasses `GET /v1/scraper/templates/validate`; never presents `voyant.scraper.templates.run` output as a job (it is a resolver NO-OP — §10) |
| Human-driven | Search, category chips, bundle cards, table, preview, one-click Use, run form (mirror `06 §5`), review/publish UI | browses the same catalog, runs, amends, rejects, publishes agent drafts; grants or denies install requests | catalog writes pass the same validation gate; secret binding remains human-only (`09 §6`) |

**Where the lanes meet:** (1) **approval gate** — agent-drafted templates render in the gallery's
review queue as `pending-approval` (and in Approvals, screen 14) until a human decision lands; the
public catalog shows only approved templates; (2) **install = grant request** — an agent adopting a
template or bundle into the tenant raises a grant request a human grants or denies (parity `21` /
`07` install semantics), and REJECT-SELF hides the grant affordance from the requester; (3)
**shared receipts** — a run launched by a human from the table and a run launched by an agent tool
produce indistinguishable job receipts (`audit_id`, step audit, lineage), one ledger (screen 15).
Plan provenance (which lane produced the draft: `intent engine (LLM-planned)` vs `deterministic
generator (zero LLM)`) is shown per draft — see `06c §1.1`. Any model-dependent capability is
labeled **LLM (configurable, System Settings)** (`18`) — never branded (VOY-UIUX-D-02).

### 1.2 Requirement register (shall)

| ID | Requirement (shall) | AC |
|---|---|---|
| VOY-UIUX-F-06B-01 | The gallery shall offer search ("paste a URL or describe") over the DB template catalog with provenance-labeled ranking | AC-06B-001 |
| VOY-UIUX-F-06B-02 | The gallery shall offer category chips and Template Bundles (Maps · Amazon · EC Business Bundle: SRI facturas · banco central · superintendencia) deep-linking prefilled runs | AC-06B-002 |
| VOY-UIUX-F-06B-03 | Every template row shall carry a VALIDATED/INVALID badge from `GET /v1/scraper/templates/validate`, and an INVALID template cannot be run | AC-06B-003 |
| VOY-UIUX-F-06B-04 | One-click Use and Preview shall lead to the mirrored run form (`06 §5`) with parameters typed per `TemplateParam` | AC-06B-004 |
| VOY-UIUX-F-06B-05 | Agent-drafted templates shall enter the catalog only through human review (`pending-approval` → approve/amend/reject) with the draft diff visible | AC-06B-005 |
| VOY-UIUX-F-06B-06 | The gallery shall state catalog provenance honestly: code-shipped definitions vs DB-seeded rows, and stored-but-not-executed workflow steps | AC-06B-006 |

## 2. High-fidelity annotated mock (shell nav + agent rail + gallery canvas)

```
┌────────────────────────────────────────────────────────────────────────────────────────────────┐
│ A SHELL TOP BAR · tenant switcher · X-Tenant-ID bound (403 on JWT mismatch) · Cmd+K · INBOX · ES/EN│
├───────────────┬──────────────────────────────────────────────────────────────┬─────────────────┤
│ B  SHELL NAV  │ C  SCREEN HEADER — Template        [Live ●] [+ Publish]      │ D  AGENT RAIL   │
│               │  Gallery · Bundles · Review queue    (role=tablist)          │                 │
│  Scraper ◄    │──────────────────────────────────────────────────────────────│ ▸ "Generar      │
│  Home (06)    │ E  SEARCH — "paste a URL or describe what to extract"        │   template para │
│  Web Agent    │  [Search]  matched-by: deterministic (zero LLM) ●            │   este sitio"   │
│  (06c)        │──────────────────────────────────────────────────────────────│   [Proponer]    │
│  Jobs (06)    │ F  CATEGORY CHIPS: [ecommerce] [social] [listings]           │─────────────────│
│               │  [services] [universal]  (→ /templates/categories)           │ Últimas         │
│               │──────────────────────────────────────────────────────────────│ propuestas      │
│               │ G  TEMPLATE BUNDLES (design target — see §10 honesty)        │ · template      │
│               │  ┌────────────┐ ┌────────────┐ ┌────────────────────────┐    │   "sri-         │
│               │  │ Maps       │ │ Amazon     │ │ EC Business Bundle     │    │   facturas"     │
│               │  │ [Use]      │ │ [Use]      │ │ SRI facturas · BCE ·   │    │   [Revisar]     │
│               │  │ VALIDATED ✓│ │ VALIDATED ✓│ │ Superintendencia       │    │─────────────────│
│               │  └────────────┘ └────────────┘ │ [Use]  VALIDATED ✓     │    │ Contexto        │
│               │                                └────────────────────────┘    │ en vista:       │
│               │──────────────────────────────────────────────────────────────│ Template        │
│               │ H  ALL-TEMPLATES TABLE                I REVIEW QUEUE         │ Gallery         │
│               │  name · category · source · badge     ▸ sri-facturas         │ [Aplicar]       │
│               │  precios-ec · ecommerce · example.com  (agent draft)         │                 │
│               │   VALIDATED ✓  [Preview] [Use]        pending-approval       │                 │
│               │  leads-amazon · social · amazon.com     [Diff] [Approve]     │                 │
│               │   INVALID ✖  selector .price-missing   [Amend] [Reject]     │                 │
│               │   (cannot run — validation gate)       REJECT-SELF hidden    │                 │
│               │──────────────────────────────────────────────────────────────│                 │
│               │ J  HONESTY FOOTNOTE: catalog rows = DB (seed gap §10);       │                 │
│               │  stored steps: only navigate URL + selectors execute today   │                 │
├───────────────┴─┴──────────────────────────────────────────────────────────────┴─────────────────┤
│ K STATUS FOOTER · policy-store: OK · gallery rows: 0 (DB) · 52 code definitions · es-EC          │
└────────────────────────────────────────────────────────────────────────────────────────────────────┘
```

## 3. Layout regions (→ tokens)

| Region | Purpose | Geometry / tokens |
|---|---|---|
| A Shell top bar | Tenant switcher, palette, INBOX, i18n, WS status | `layout.content-padding`, `theme.light.surface-elevated`, `zIndex.sticky` |
| B Shell nav | Global navigation (shipped `saas-sidebar`) | `layout.sidebar-width` (240px) / `layout.sidebar-collapsed` (64px) |
| C Screen header | Title + tab strip `role=tablist` + primary CTA | `radius.md` tabs, active tab `theme.light.brand` + `theme.light.text-on-brand` |
| D Agent rail | Proposals act on current view (search terms, table row, bundle) | `layout.detail-panel-width` (400px) → 48px; `theme.light.surface-card` |
| E Search | "paste a URL or describe" + provenance chip | `theme.light.surface-input`, `radius.full` |
| F Category chips | Category filter → `GET /v1/scraper/templates/categories` | `radius.full` chips, `spacing.2` |
| G Bundle cards | One-click acquisition bundles (Maps · Amazon · EC Business Bundle) | `theme.light.surface-card`, `radius.md`, badge = icon + label + text |
| H All-templates table | Catalog rows with VALIDATED/INVALID badges + Preview/Use | `layout.table-row-height` (40px), `typography.family.mono` for selectors |
| I Review queue | Agent-drafted templates pending human decision | `theme.light.warning-bg` chip `pending-approval` |
| J Honesty footnote | Catalog provenance + execution-scope truth | `typography.family.editorial`, italic, muted |
| K Status footer | Fail-closed indicators + honest counts (DB rows vs code definitions) | `theme.light.warning-bg` when degraded |

## 4. Buttons & controls

| Control | Class | Behavior |
|---|---|---|
| `+ Publish` | primary (`theme.light.brand`, `radius.full`) | Opens the publish flow (§5) — human-authored or review of an agent draft |
| `Search` | secondary | `GET /v1/scraper/templates/search?q=…` (`live`) + URL match via `voyant.scraper.ai.match` (`live`, deterministic keyword scoring, zero LLM) |
| Category chips | secondary chips | `GET /v1/scraper/templates/categories` (`live`) → filtered `GET /v1/scraper/templates` |
| Bundle `Use` | primary (card) | Prefills run form with the bundle's templates/sources (design target until seeded — §10) |
| `Preview` | secondary | `GET /v1/scraper/templates/{template_id}/preview` (`live`) — steps + params read-only |
| `Use` (row) | secondary | Opens the shared run form (`06 §5`, O-35) → `POST /v1/scraper/templates/{template_id}/run` (`live` — executes, Temporal dispatch) |
| `Diff` (review queue) | secondary | Side-by-side draft diff (agent draft vs current catalog) with provenance lane |
| `Approve` / `Amend` / `Reject` (review queue) | primary / secondary / danger-outline | Human-only decision → catalog publish; **affordance hidden when requester == actor** (AC-AG-003 REJECT-SELF rule) |
| `Save workflow` / step controls | secondary | **O-37: workflow persistence/export authoring is owned by `06d`** (one Save semantics) — this gallery deep-links `Editar workflow → 06d`; `/v1/scraper/v2/workflows` storage is `live` but nothing persists from the UI today (§10) |
| `Validate now` | secondary | `GET /v1/scraper/templates/validate` (`live`) → badge refresh |

## 5. Forms & fields

**Search field:** `q` (URL or free text) + provenance chip for the ranking lane.
**Run form** (modal, `layout.modal-max-width`) — **embeds THE one shared run-form component of the
suite, defined in `06 §5` (O-35):** there is no second run form anywhere; fields are exactly `06 §5`'s
(template select, target URLs, `TemplateParam` overrides, `run_mode`). **Validation**: every template
passes `GET /v1/scraper/templates/validate` before run (`live` — reads the definitions); invalid
templates cannot be launched (fail-closed at the run gate) — **the validation-gate semantics are
owned by `06d` (O-36)** and cited here, not restated. **Publish form** (this screen **owns the
template catalog + publish semantics for the whole suite — O-38**; `Use template → 06b` is the one
catalog entry, others deep-link here): name, category, source URL, parameters, selectors map
(name→CSS selector, `typography.family.mono`), workflow steps (stored fields: navigate URL +
selectors execute today; click/scroll/pagination stored but not executed — §10), visibility
(tenant). **Review decision form:** decision (approve/amend/reject), note; amend re-enters the flow
as a new draft revision with full trace. **Schedule attach** (`spec-only · gap`): cron/interval,
export target — screen `19` is the **sole scheduler authority** (O-23) and this form carries the
shared scheduler label: `implemented · in-repo runner (SchedulerRunner.tick · exactly-once via
ScheduleFiring unique slot)` (FLIP 2026-12-17, PKG-W1; pre-fix record kept at `06 §1.1`) + standard
clause `target: Kestra via PKG-W1 adapter (not shipped) · flows created disabled: true · trigger-enable =
approval item`; next-fire `—` until a human enable decision (AC-19-015). **Export target**
options route through `21`'s export contract + the `06` Runs evidence surface (O-31).

## 6. State matrix (all nine states, per `09 §8`)

| State | Rendering rule |
|---|---|
| **empty** (fresh install) | Editorial voice: "The catalog is empty on this install — 52 prebuilt definitions ship in code, but the gallery fills only when a template is published." + `Publish` / `Ask Web Agent` CTAs + honesty footnote. **Never** render the mockup's bundle rows as data (they are the design target). |
| **loading** | Skeleton rows (`theme.light.surface-card-hover`, `motion.duration.slow` shimmer) + `aria-live="polite"` |
| **denied (403/401)** | Hard denial card: reason (`read:scraper` / tenant binding), request id, "no data shown". JWT↔`X-Tenant-ID` mismatch → 403 card citing `tenant-binding` (parity `06 §6`) |
| **degraded (policy store down)** | Fail-closed banner `theme.light.warning-bg`: "Governance unavailable — runs and publishes are denied". No optimistic rows; `Use`/`Publish` disabled (`09 §8`) |
| **partial-data** | Rows whose validation is stale show `stale` badge + last-validated timestamp; rows with unreachable sources render per-URL failures inside a successful job (shipped `error_message` semantics, `06 §6`) |
| **pending-approval** | Review queue rows carry `pending-approval` chip + provenance lane + "review in Approvals" (14). Approve/Amend/Reject hidden when the acting principal is the requester (AC-AG-003) |
| **conflict** | Two humans amending the same template draft → conflict banner with both revisions, `Amend` / `Overwrite` (typed confirm). Undo of a publish is a new receipt, never a silent revert |
| **offline** | WS/API drop → footer "Offline" within `motion.duration.slow`; mutating controls disabled; last table state remains labeled with capture time |
| **long-text / i18n** | ES-EC/EN strings wrap at `spacing.4`; selectors truncate with ellipsis + full value on focus (title + aria-label); locale dates; German-length labels wrap, never clip |

## 7. Interactions + keyboard map

| Key | Action |
|---|---|
| `Cmd+K` | Command palette (global; deep-links `/admin/scraper?tab=templates`) |
| `Cmd+Enter` | Submit search / confirm run form |
| `/` | Focus search field |
| `↑` / `↓` (table) | Move row focus |
| `P` (on row) | Preview template |
| `U` (on row) | Use template → run form |
| `V` (on row) | Re-run validation (`GET /v1/scraper/templates/validate`) |
| `A` / `M` / `R` (review queue) | Approve / Amend / Reject (human-only; absent when REJECT-SELF applies) |
| `Esc` | Close modal / clear search |
| `?` | Keyboard map overlay |

Focus order: A → B → C → E → F → G → H → I → D (agent rail last, shell law `00`).

## 8. Permission & tenant matrix

| Action | Tenant admin | Agent owner | Auditor | Agent (API principal) |
|---|---|---|---|---|
| Browse/search/preview catalog | ✔ | ✔ | ✔ (own tenant) | ✔ if `read:*` + permitted tool |
| Run template | ✔ (`write:jobs`) | ✔ | ✖ | ✔ only via granted tools (`execute:tool:…`) |
| Publish template (human-authored) | ✔ | ✔ own tenant scope | ✖ | ✖ (draft only) |
| Publish template (agent-drafted) | approve/amend/reject | approve own **only if not requester** (else affordance hidden) | read-only | ✖ never self-approves (AC-AG-003) |
| Edit/validate template | ✔ | ✔ own | read-only | draft only |
| Delete template (destructive) | ✔ (typed confirm) | ✖ | ✖ | ✖ (destructive = human, `09 §7`) |
| Bind credentials/secret for a target site | **human-only** (`09 §6`) | draft only | ✖ | ✖ never sees secrets |
| Export evidence pack | ✔ | ✔ | ✔ + export | ✖ |

Tenant rule: every route is tenant-scoped (`X-Tenant-ID` bound to JWT; mismatch 403). Cross-tenant
`template_id` → 404/403, never a leak.

## 9. AGENT CONTRACT (this screen)

- **Tools invocable here (registered names, via `POST /mcp-gateway/tools/call`):**
  `voyant.scraper.templates.list|get|search|validate|create|generate|export`,
  `voyant.scraper.ai.match|generate` (both **deterministic keyword scoring, zero LLM**),
  `voyant.scraper.task.create|run|status`, `scrape.fetch|extract` (`live`). The registry also
  carries `voyant.scraper.template.list|run` variants `[unverified]` naming reconciliation; exact
  spellings pinned at implementation from `GET /mcp-gateway/tools/list`. Unpermitted tools are
  **invisible** (fail-closed, `09 §1`).
- **Execution honesty:** `voyant.scraper.templates.run` is a **resolver NO-OP** — it returns the
  resolved workflow and its docstring claims a job id it does not create. The UI must never present
  its result as a running job; real execution happens only via `POST /v1/scraper/templates/{id}/run`
  (Temporal dispatch) or `POST /v1/scrape/start`.
- **Approval-required:** every agent-drafted template before catalog publication; any attach of a
  schedule/export to a template (and note those schedules carry the shared O-23 scheduler label —
  `implemented · in-repo runner (SchedulerRunner.tick · exactly-once via ScheduleFiring unique
  slot)` (FLIP 2026-12-17; pre-fix record kept at `06 §1.1`) + standard clause `target: Kestra via
  PKG-W1 adapter (not shipped) · flows created disabled: true · trigger-enable = approval item`;
  screen `19` is the sole scheduler authority).
- **Forbidden moves:** agents never approve their own drafts (AC-AG-003 affordance hidden + service
  rule per `09 §9`); never bypass `GET /v1/scraper/templates/validate`; never see/echo secrets;
  never silently retry a denied call (DENY terminal per call).
- **Receipts:** every gateway invocation returns `audit_id`; publish decisions and runs write
  receipts to the shared ledger (screen 15) with actor (human/agent) and provenance lane.

## 10. API bindings (verified against mounted routers, inventory 2026-12-15)

Mount note: **all scraper routers mount under the `/v1/` prefix** (`GET /v1/scraper/templates`,
`POST /v1/scrape/start`); `06 §10` lists the same routers without the prefix.

| Mount | Verified routes | Status | Used by |
|---|---|---|---|
| `/v1/scraper` (`template_router`) | GET `/templates` `/templates/categories` `/templates/search` `/templates/validate` `/templates/{template_id}` `/templates/{template_id}/preview` | `live` | Search, chips, table, preview, badges |
| `/v1/scraper` run | POST `/templates/{template_id}/run` | `live` — **executes** (Temporal dispatch) | Use / run form |
| `/v1/scraper` jobs | GET `/jobs` `/jobs/{job_id}/audit` `/jobs/{job_id}/audit/live` `/jobs/{job_id}/results` | `live` | Receipt links per template run |
| `/v1/scraper/v2` | `/workflows` ×5 + `/steps` ×4, `/schedules` ×5, `/exports` ×5, `/runs` ×5 | `live` storage · **schedules `spec-only · gap`** | Workflow persistence, schedule attach (storage-only) |
| `/v1/scrape` (`scrape_router`) | POST `/start` `/extract` `/fetch` … ; GET `/status/{job_id}` `/result/{job_id}` `/metrics/{job_id}` `/health` | `live` | Fallback run path + per-run metrics |
| Publish review | `/approvals` (per `09`/14) | `live` (governance) | pending-approval decisions |

**Gap register (honest, per inventory 2026-12-15):**
- **Seed gap — catalog empty on fresh install:** 52 hand-written prebuilt templates exist as Python
  definitions (ecommerce/social/listings/services/universal) with real CSS selectors and workflow
  steps, but there is **no seed command** — the DB-backed gallery (`ScrapeTemplate` table) is empty
  until populated via `voyant.scraper.templates.create`. The mockup's bundle cards (incl. the EC
  Business Bundle) are the **design target, not shipped data**. The gallery's empty state must say
  this (AC-06B-006).
- **Execution scope — single-URL selector extracts:** templates are single-URL selector extracts,
  **not** full multi-page workflows. Click/scroll/pagination steps are stored but **not executed**
  by the Temporal `ScrapeWorkflow` — only navigate URL + selectors run. UI labels on stored-but-not-
  executed steps are mandatory; the builder may show them as "stored (not executed today)".
- **Validate is real:** `GET /v1/scraper/templates/validate` reads the definitions and returns a
  genuine verdict (`live`).
- **`templates.run` NO-OP:** see §9 — never presented as executable.
- **Bundle sources (EC Business Bundle, design target):** SRI facturas — Servicio de Rentas
  Internas (SRI, Ecuador); banco central — Banco Central del Ecuador (BCE); superintendencia —
  Superintendencia de Compañías, Valores y Seguros. Template coverage for these sources is design
  scope (`[inferred]` selectors to be authored/validated at implementation).
- **Schedule attach:** `ScrapeSchedule` (cron_expr, timezone, enabled) + `/v1/scraper/v2/schedules`
  CRUD are `live` and the in-repo scheduler (`SchedulerRunner.tick`, W1) executes cron for real once
  a human enable decision is applied (AC-19-015) (O-23: screen `19` is the sole scheduler authority —
  the **Kestra** adapter stays the adoption target; shared scheduler label `implemented · in-repo
  runner (SchedulerRunner.tick · exactly-once via ScheduleFiring unique slot)` (FLIP 2026-12-17;
  pre-fix record kept at `06 §1.1`) + standard clause `target: Kestra via PKG-W1 adapter
  (not shipped) · flows created disabled: true · trigger-enable = approval item`).

## 11. Benchmark traceability (`research/leading-systems-benchmark.md` · `08-PALANTIR-BENCHMARK.md` §8) + why-we-differ

| Requirement ID | Screen surface | Benchmark anchor | Why we differ |
|---|---|---|---|
| VOY-UIUX-F-06B-01 | Search (URL or describe) | §1 Octoparse template gallery + search — CLONE · `08 §8` #1 discover-before-query home — CLONE | Ranking lane is labeled (deterministic, zero LLM) and tenant-scoped; results carry validation state |
| VOY-UIUX-F-06B-02 | Template Bundles incl. EC Business Bundle | §1 Octoparse bundles (Maps · Amazon · SERP · Social) — CLONE | We add a real EC public-sector bundle (SRI · BCE · Superintendencia) and label its design-target state honestly |
| VOY-UIUX-F-06B-03 | VALIDATED/INVALID badges + run gate | `08 §8` #3 action-types spine — submission criteria gate — CLONE | A failing template **cannot run** (parity `06 AC-06-002`); the badge is computed, not curated |
| VOY-UIUX-F-06B-04 | One-click Use/Preview | §1 "one click beats configuration" — CLONE · `08 §8` #10 governed action form with validation — CLONE | Preview shows the auditable step list + execution-scope truth (what actually runs) |
| VOY-UIUX-F-06B-05 | Publish flow: agent draft → human review | §2 Databricks AI comments "review each one, save only the accurate" — CLONE+AGENTIC · `08 §8` #7 proposal-review diff + #11 publishing/versioning changelog diffs | Full draft diff + REJECT-SELF enforcement + receipts; catalog membership is a governed decision |
| VOY-UIUX-F-06B-06 | Catalog provenance honesty (code vs DB) | not in benchmark pair — Voyant surface | No leading system ships an on-screen statement of its own seed gap; we do |

**Peer class + Octoparse clone face (research §2.1, §2.2):** this suite is the **Octoparse clone
face** of Voyant — bundles, gallery, one-click Use clone the product shape of
`research/leading-systems-benchmark.md` §1 (the Octoparse yardstick) — while the **Databricks-class
integration** supplies the governance spine (§2 "AI-generated comments with human review", §2
Unity Catalog lineage "impact before change"). Peer status per §2.2 "Template gallery + search"
(Octoparse bundles class): **`partial`** — honesty note: 52 code definitions never seeded, gallery
empty until published; per §2.1 "Marketplace / Partner Connect" the packaged-catalog surface is
**`spec-only`** (install = grant request). This screen implements `08-PALANTIR-BENCHMARK` §8
must-clone **#1, #3, #7, #10, #11** (gallery home, action-spine submission gate, proposal-review
diff, governed action form, versioned publishing) at CLONE+AGENTIC fidelity.

**Where we exceed:** validation-gated execution, approval-gated agent publishing with REJECT-SELF
enforcement, per-run receipts/lineage (Octoparse automates collection; Voyant governs it), and
honest capability labeling where competitors market unshipped automation.

## 12. Flows — `VOY-DESIGN-10` J4 (connector minting, template lane) + Mermaid

```mermaid
flowchart TD
  Q1[Tool-sheet Search or category chips or bundle Use] --> Q2[Catalog query - templates search and list]
  Q2 --> Q3{Preview or Use}
  Q3 -->|Preview| Q4[Preview - steps params execution-scope badges]
  Q3 -->|Use| Q5{Validate now - templates validate}
  Q5 -->|INVALID fail-closed| Q6[Use disabled - error shown - never runs]
  Q5 -->|VALIDATED| Q7[Run form - mirror 06 section 5]
  Q7 --> Q8[Run - POST templates template_id run - Temporal dispatch]
  Q8 --> Q9[Job + live step audit]
  Q9 --> Q10[Receipts + lineage to ledger 15]
  D1[Tool-sheet + Publish or agent draft] --> D2{templates validate}
  D2 -->|INVALID| D1
  D2 -->|VALIDATED| D3{Review queue - human-only decision gate}
  D3 -->|Approve when requester is not actor| D4[Catalog publish - templates create]
  D3 -->|Amend or Reject| D1
  D3 -->|requester is the actor| D5[REJECT-SELF - affordance hidden - no self-approval]
  D6[Tool-sheet Diff] --> D3
  D4 --> Q8
  F1[Tool-sheet Save workflow] --> F2[Workflows + steps stored - scope-labeled]
  F2 --> Q8
  F3[Bind credentials] --> F4[Human-only - absent from agent lane]
  N1[templates run resolver NO-OP] --> N2[Never rendered as a job - honesty gate]
  P1{Policy store reachable} -->|down fail-closed| P2[Runs and publishes denied - degraded banner]
  P2 -.-> Q10
```

- Lane rule: transactional run semantics (parity `08 §3` aborted-txn; `06 §12`) — a failed step marks
  the job failed with per-step error; only navigate URL + selectors execute today (§10 register).
- J4 coupling: the template's source site, once a schedule exists (`spec-only · gap`), is the
  connector mint; credential binding stays human-only.

**Agent lane (flagship):**

```mermaid
sequenceDiagram
  actor H as Human Analyst
  actor A as Agent operator role
  participant G as MCP gateway
  participant S as Screen 06b
  participant L as Receipts ledger 15
  H->>A: we need SRI facturas data as a template
  A->>G: voyant.scraper.templates.generate - params + selectors + steps
  G-->>A: audit_id + draft sri-facturas v1
  A->>S: draft lands in review queue as pending-approval
  Note over A,H: REJECT-SELF — the agent can never approve its own draft
  H->>S: Diff then Approve - human-only gate
  S->>L: publish receipt - actor=human - lane=agent-draft
  H->>S: Use row - run form - Validate now
  S->>G: POST templates template_id run - Temporal dispatch
  G-->>S: job + live step audit
  S->>L: run receipt + step audit + lineage
```

**Human lane (parity — same artifact + receipt shape):**

```mermaid
sequenceDiagram
  actor H as Human Template Author
  participant S as Screen 06b
  participant G as API scraper routers
  participant L as Receipts ledger 15
  H->>S: tool-sheet + Publish - human-authored template
  H->>S: publish form - name params selectors workflow steps
  S->>G: POST workflows + steps - live storage
  G-->>S: templates validate verdict
  H->>S: Validate now then Publish - human-only decision
  S->>L: publish receipt - actor=human - lane=human-authored
  H->>S: Use row - run form - run
  S->>G: POST templates template_id run - Temporal dispatch
  G-->>S: job + live step audit
  S->>L: run receipt + step audit - identical shape to agent lane
```

Lane rule: both lanes produce the **identical artifact schema and receipt shape** (parity
`17 §1.1`); only the actor field differs. The validation gate, the REJECT-SELF rule and the
templates.run NO-OP honesty rule bind both lanes equally (§9).

## 13. Accessibility (WCAG 2.2 AA)

- Focus ring: `border.width.focus-ring` (2px) `theme.light.border-focus` + 2px offset, always
  visible (2.4.7); table rows and review controls keyboard-reachable in §7 order.
- Color never the only signal (1.4.1): VALIDATED/INVALID badges are icon + label + text; danger
  uses `theme.light.danger` + icon + label.
- Contrast: body text `theme.light.text-primary` on `theme.light.surface-card` (AA); brand text via
  `theme.light.brand-text` / `theme.dark.brand-text`.
- Live regions: validation verdict changes announce via `aria-live="polite"`; degraded/denied use
  `role="alert"`. Errors identified + described in text (3.3.1/3.3.3) in publish and run forms.
- Dialogs: `role="dialog"` `aria-modal="true"` + focus trap + `Esc`. Tables `role="table"` with
  `aria-label`. Selectors render in `typography.family.mono` but never rely on font alone.
- Motion: `motion.duration.*`; `prefers-reduced-motion: reduce` → `motion.duration.reduced`. Targets
  ≥24×24 CSS px on chips and row controls (2.5.8).

## 14. Telemetry + acceptance criteria

Telemetry (to `/alerting` + audit): `scraper.template.searched`, `scraper.template.previewed`,
`scraper.template.validated`, `scraper.template.run_requested`, `scraper.template.published`,
`scraper.template.publish_rejected`, `scraper.template.bundle_opened`. Every event carries tenant,
actor (user/agent), `template_id`, and provenance lane for agent drafts.

| AC | Statement |
|---|---|
| AC-06B-001 | Search accepts a pasted URL or free text, returns catalog rows, and shows the ranking lane as deterministic (zero LLM) — no LLM branding or claims (VOY-UIUX-D-02: a model id, if shown at all, is config data from System Settings). |
| AC-06B-002 | Bundle cards (Maps · Amazon · EC Business Bundle: SRI facturas · banco central · superintendencia) render a design-target/seeded badge state matching §10 — a fresh install never shows them as available data. |
| AC-06B-003 | A template that fails `GET /v1/scraper/templates/validate` cannot be run: `Use` is disabled and the validation error is stated (parity `06 AC-06-002`). |
| AC-06B-004 | `Preview` shows the full stored step list with per-step execution-scope labels (executes today vs stored-only); the run form mirrors `06 §5` fields exactly. |
| AC-06B-005 | An agent-drafted template appears as `pending-approval` with draft diff + provenance lane, and the Approve/Amend/Reject affordances are hidden when the acting principal is the requester (AC-AG-003 REJECT-SELF rule). |
| AC-06B-006 | The gallery states catalog provenance honestly: DB rows (seed gap) vs 52 code definitions, and that click/scroll/pagination steps are stored but not executed today. |
| AC-06B-007 | `voyant.scraper.templates.run` output is never rendered as a running job; only `POST /v1/scraper/templates/{id}/run` produces a job row with step audit. |
| AC-06B-008 | Publish/reject decisions and runs write receipts (`audit_id`) with actor and provenance lane into the shared ledger; undo is a new receipt. |
| AC-06B-009 | JWT↔`X-Tenant-ID` mismatch renders the hard denial state (403 card with reason) — no empty lists; policy-store outage renders the degraded banner and blocks run/publish (fail-closed). |
