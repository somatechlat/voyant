# VOYANT-DESIGN-08 — Palantir Foundry Screen & Feature Benchmark

**Compliance:** ISO/IEC/IEEE 29148:2018 · ISO/IEC 25010:2023 · ISO 9241-11 · ISO 9241-210 · WCAG 2.2 AA
**Status:** Research complete (2026-12-15) — benchmark of record for all `docs/design/screens/*` specs.
**Evidence base:** palantir.com/docs/foundry (fetched live 2026-12-15) + product/announcement pages.
Raw verified tables live in `docs/design/research/palantir-grounding-*.md` (4 files, one per research area).
**Honesty rules:** every row verified from fetched sources unless marked `[inferred]`/`[unverified]`;
button labels paraphrased, never invented. No live Foundry instance was used.

---

## 0. How to read this document

| Column | Meaning |
|---|---|
| **Screen / Feature** | Palantir surface, named as in official docs |
| **What it does (features)** | The complete feature set of that screen |
| **WHY** | The operational problem the feature exists to solve — the clone must preserve the why, not the pixels |
| **Voyant mapping** | Target module/screen in our UI/UX spec (live API = exists today; M3 = forward per master plan) |
| **Clone decision** | `CLONE` (parity required) · `CLONE+AGENTIC` (parity + agent-rail/mission layer — our edge) · `SIMPLIFY` (do it smaller) · `SPEC-ONLY` (documented, not built yet) · `CUT` (explicitly out of scope) |

**Governing thesis (the benchmark's organizing principle):** Foundry is a human workbench with AI bolted on; Voyant inverts it — *the agent is the operator, the human is the principal*. Every `CLONE+AGENTIC` row is a Foundry feature rebuilt so an agent can perform it under governance and a human can see, trust, grant, correct, or revoke it.

---

## 1. Product map (verified docs IA, all of Palantir Foundry)

| Palantir area | Sub-products / surfaces (verified in docs) | Research file |
|---|---|---|
| Ontology building | Ontologies (branching, proposals, shared), object/link types, properties (formatting, reducers, derived), structs, shared properties, value types, metadata (type classes, render hints, statuses, visibility), Action types, Functions, Interfaces, semantic search, scenarios | grounding-ontology-apps |
| Ontology applications | Object Explorer, Object Views (standard/configured × full/panel), Object Monitors [Sunset], Ontology Manager, Vertex, Machinery, Foundry Rules, Map, Vulcan, Dynamic Scheduling | grounding-ontology-apps |
| Ontology architecture | Object permissioning (restricted views, MDOs, security policies), indexing (funnel batch/streaming), object edits & materializations, Object Storage v2 | grounding-ontology-apps |
| Data integration | Dataset Preview (+ History/Details/Health/Compare/Time Travel), Pipeline Builder, Global Branching, Streaming, Data Health/monitoring, Data Lineage, Compass catalog, Quicksearch, Data Connection (100+ connectors, syncs) | grounding-data-integration |
| App building | Workshop (60+ widgets), Slate [Legacy], Quiver, Contour/Quiver/Code-Workspace dashboards, Notepad | grounding-workshop-apps |
| AIP (AI Platform) | Chatbot Studio (ex-Agent Studio), AIP Logic, AIP Evals, Agent Stack (Agent Builder/Manager/SDK), AIP Threads, AIP Assist, AIP Model Catalog, AIP Document Intelligence | grounding-aip-devplatform |
| Developer platform | Functions (TS v2/Py/Java), Code Repositories, Code Workspaces, OSDK, Custom Endpoints, Developer Console, Ontology MCP, Palantir MCP, pro-code agents, Foundry API toolkit | grounding-aip-devplatform |
| Administration & security | Identity (users/groups/orgs), Projects/Spaces, Access grants & roles, Markings, granular policies, Audit Explorer, Health/Resource Management, Control Panel, tokens/OAuth apps, scoped sessions | grounding-admin-security (synthesis §7) |
| Observability | Data Health, Monitoring views, Workflow Lineage/metrics, log search | grounding-data-integration |
| Adjacent (brief) | Apollo (deployment), Gotham (defense), Edge — out of console scope except ARTEMIS mapping (RFP-16) | — |

---

## 2. Ontology applications — screens & features (the object-facing spine)

| Screen / Feature | Features (complete verified set) | WHY | Voyant mapping | Decision |
|---|---|---|---|---|
| **Object Explorer home** | (A) global search over all object realm w/ type-ahead + "Search for…" results + search syntax (250-type cap); (B) scoped search by configurable object-type groups; (C) side nav w/ favorites + all-types; (D) group **graph** (link-type reveal `<->`, layout switch, remove groups, per-node menu); (E) type preview (description, properties, linked types, **Start Exploration**); (F) favorites (star); (G) saved Explorations & Lists (also Artifacts tab) | Discover-before-query: orientation for non-technical users over a huge ontology | `screens/03-sql-search` + `04-ontology` discovery tab (live: `/search`, `/discovery`, `/ontology`) | CLONE+AGENTIC (agent expeditions return here) |
| **Object Explorer exploration** | Keyword → property filters (point-and-click); results as exploration view (charts/maps), table, or object; **compare object sets**; **bulk Actions** on set; open in other apps (Quiver); export; **save Explorations** (re-run live); drill-down subsets; pivot to linked objects; **Analyze using SQL**; deep-link URLs; admin configure | Query without query language; resumable analysis | `screens/03-sql-search` (search + pivot live: `/search`, `/sql`, `/ontop`-backed); saved explorations M3 | CLONE |
| **Object Views** | Standard (zero-config, reflects type config) vs Configured (Workshop-built, becomes default, switchable); **Full** vs **Panel** form factors; version management; branching object views; widgets: Properties/Links, Visualization, Filtering, Layout, Apps/Files; comments on objects; deep-link URLs | Canonical object hub reused by every app | `screens/04-ontology` object detail + M3.b object views (render hints already in FR spec VOY-F-103) | CLONE+AGENTIC (agent rail on object page) |
| **Action types (write-back spine)** | Parameters (defaults, dropdown filters, overrides, security); submission criteria; function-backed actions + batched execution; side effects (notifications, webhooks, trigger schedule build); sections; media/attachments; inline edits; permissions + read/write authorizations; consistency/conflict debugging; monitoring; **undo/revert**; branching action types; action metrics; **action log** | Governed, reversible writes are the ontology's transaction layer | **Receipts & Undo Ledger + Approvals** (`screens/14-agentic`); live: `/intent/execute`, `/approvals`, action executor w/ undo | CLONE+AGENTIC (this is our receipts edge, 1:1+) |
| **Functions** | TS v2/Python/Java; VS Code surface; versioning; monitoring + metrics; permissions; aliases; unit testing w/ stubs; ontology edits + staged writes; functions on objects; models in functions; streaming functions | Business logic as versioned, testable code | `apps/evals`, `/llm`, `/mcp-gateway` tools; Code Repos concept maps to capsules + ODL export | SIMPLIFY (no VS Code fork; MCP tool + capsule model) |
| **Ontology Manager** | Type/property/link/action/function editors; **Review ontology proposals**; save/restore changes; export/edit/import; cleanup; usage views; project-based permission migration | Schema-as-admin with Git-grade change control | `screens/04-ontology` schema modes + `/versioning` (branching/snapshots live) + ODL portable export | CLONE+AGENTIC (agent-proposed schema diffs → human approve) |
| **Semantic search** | Document processing; multimodal/embedding models; **ontology augmented generation**; search syntax | Find meaning, not just strings | `/search`, Milvus-backed; RAG per V5 plan | CLONE |
| **Scenarios** | Temporary scenarios; persisted scenario metadata as objects; merge scenarios; OSDK scenarios | What-if without polluting the real world | `/ontology` scenario_router (live) + Sandbox/Dry-Run Theater (Tier P2) | CLONE |
| **Vertex** | Graph explore ("Search Around" V1/V2), display options, save/share, templates, Workshop embed, read-only mode, media layers + image annotations, diagrams; events/time series (configure events, related events/series, time selection, thresholds, timeline); scenarios | Graph + time as investigation surfaces | `dashboard/src/components/voyant-graph-view*` + lineage graph; timeline M3 | SIMPLIFY (graph-view covers core; diagrams/machinery CUT) |
| **Map** | Layers, selection, annotations, shapes, histogram filtering, Actions; time (timeline/events/series); visualize objects (points/lines/polygons/choropleths/clusters/tracks); rendering/function-based styling; loading methods; Map Layer Editor; templates | Geospatial ops | `docs/design` viz spec; map widget in Workshop set (M3) | SPEC-ONLY (M3 widget) |
| **Machinery / Foundry Rules / Vulcan / Dynamic Scheduling** | Process mining; rules authoring/deployment; engineering diagrams; Gantt/program/calendar scheduling widgets | Vertical depth for specific industries | Out of V5 scope (master plan cut list) | CUT (documented as out-of-scope) |
| **Object Monitors [Sunset]** | Monitor/inputs/conditions/evaluation/activity/notifications/actions | Reactive object watching | Superseded in Palantir itself; Voyant `/sensors` + `/alerting` | SIMPLIFY (alert rules already exist) |
| **Object permissioning architecture** | Ontology permissions; restricted-view-backed object types; MDOs; object security policies | Row/object-level security in the object layer | AEGIS (RBAC/ABAC/cell/column) + Spicedb; markings propagation gap tracked | CLONE (markings propagation = "never cut") |
| **Object edits & materializations** | How edits applied; user edit history; permission checks for Actions; schema migrations | Writes are first-class, auditable | Receipts + undo + `/versioning` | CLONE+AGENTIC |

## 3. Data integration — screens & features

| Screen / Feature | Features (complete verified set) | WHY | Voyant mapping | Decision |
|---|---|---|---|---|
| **Dataset Preview (data object page)** | Overview (About/Columns/Schedules + preview sample; streaming "Live updates"); per-column menu (sort/filter/charts/cell include-exclude/issue report); drag-drop upload w/ Save-and-Validate vs Without; **History** (per-job logs, Create branch from txn); **Details** (schema/JSON editor, syncs, usage); **Health** (checks CRUD, severity, escalation, watch); **Compare** (PK row diffs across branches/versions, Nov 2026); **Time Travel [Beta]** (version timeline, refine-query SQL) | Trust & debug data before use | `screens/02-sources-jobs` dataset detail (live: `/sources`, `/jobs`, `/ingestion`) + `/versioning` snapshots | CLONE |
| **Pipeline Builder** | Landing (favorites, statuses); toolbar (undo/redo, branch, Save-not-autosave, Proposals, Deploy, Build settings, builds/checks status); graph canvas (pan/select/layout, add datasets/parameters, transform picker w/ typed boards + pseudocode toggle, hidden nodes); **per-node preview** (500 rows, sampling, stats); outputs sidebar (datasets/object types/link types, schema errors); **Deploy → Build details** (Gantt progress, schedules, replay guards); History + Proposals (review marks, split diffs); data expectations (6 types, build-failing); AI Generate/Explain; hotkeys; streaming settings (compute profiles, max job duration, delivery semantics) | Visual, typed, reviewable pipeline authoring | `screens/05-pipelines-versioning` (live: `/workflows` DAG builder + `/versioning`) | CLONE |
| **Branching & merge** | Dataset branch from txn (**no merge** — verified); Global Branching **proposals** (rebase, cycle view, merge w/ build options, single-rejection block, partial-failure report); PB proposal review; PR impact analysis (blast radius, stale warnings) | Git-grade change control without breaking prod | `/versioning` branching + portable export; approvals flow | CLONE+AGENTIC (agent proposes, human reviews) |
| **Streaming** | Stream pipeline authoring (watermarks, windows/triggers, partition keys); job details (checkpoints, Flink graph); monitoring (7 stream monitors w/ thresholds); usage/archive cost visibility | Real-time ops with explicit semantics | `screens/10-streaming-alerting` (live: `/streaming`, Kafka mTLS) | CLONE |
| **Data Health / Monitoring views** | Fleet health app; 30+ checks (Status/Time/Size/Content/Schema); severity + escalation + auto-issues + assignees; dynamic scope monitors (Folder/Project/Lineage/OSDK); alerts (notifications/email/PagerDuty/Slack/REST); lineage health coloring; code-level expectations (WARN/FAIL) | Detect broken data before consumers do | `screens/09-governance-lineage` + `/alerting` + `/sensors` | CLONE |
| **Data Lineage** | Graph + side panel; node details (preview/history/code/health/builds); layouts; find by node/column; selection ops; **30+ node-coloring modes**; build strategies; save/share/SVG export; PR pipeline review; health coloring | "Why is stale/wrong?" in one graph | `screens/09-governance-lineage` (live: `/lineage` computed + `/export/ontology`) | CLONE+AGENTIC (agent explains lineage paths) |
| **Catalog & search** | Compass collections/files (curation badges, tag filters); Quicksearch (Cmd+J, tabs top/apps/objects/datasets/files, request access); tags admin | Cut to trusted data | `/search`, `/discovery`, capsule catalogs | SIMPLIFY |
| **Data Connection (ingestion)** | Source list + 100-connector catalog (capability badges); source exploration (tree + relationship graph + details); batch sync config (SNAPSHOT/APPEND/UPDATE, incremental, schedules, build policy, preview 20 rows, schema-change policy); file-based sync filters/transformers; Sync Runs (stack traces, aborted-txn semantics) | Transactional, debuggable ingestion | `screens/02-sources-jobs` + `/scraper/v2` + `/discovery` (live) + Connector Studio (Tier P2) | CLONE+AGENTIC (agent drafts connector, human binds credentials) |

## 4. App building — screens & features

| Screen / Feature | Features (complete verified set) | WHY | Voyant mapping | Decision |
|---|---|---|---|---|
| **Workshop module editor** | Layout sidebar + canvas + widget config (Widget setup vars / Display sizing / JSON view); header (branding, orientation, collapsible); pages + section layouts (columns, nesting); **variable system** (object-set filter vars, struct/SQL vars, folders, module interface); versions dialog (publish vs save, revert, auto-publish toggle, version descriptions); **changelog** (range diffs, JSON diffs, branch/rebase conflicts); Viewer/Editor roles + Check access; settings (auto-refresh, kiosk, redact, translations, theming); cross-app interactivity (pairing, drag-drop, commands) | Low-code apps with safe iteration on live deployments | `screens/11-workspaces-dashboards` + dashboard_builder (live: `/workspaces`) + M3.b Workshop | CLONE+AGENTIC (agent builds modules from prompts) |
| **Workshop widget catalog (60+)** | Core: Button Group, Metric Card (Card/Tag/List, conditional visibility/formatting, sparklines), Object List, **Object Table** (function-backed columns, inline editing, CSV 10k/Excel 200k export, custom row actions, variable-backed columns), Object View, **Pivot Table** (7 row groupings, time bucketing, totals, cross-filter selection). Filtering: Checkbox, Date/DateTime, Filter Pills, Search Bar, **Filter List** (histograms, type-ahead, linked-object presence → filter var), Object Dropdown/Selector, Prominent Terms, String selector, User Select. Actions: **Inline Action Form/Table** (defaults, constraints, live validation, disabled/hidden invalid state, CSV bulk, pre-fill, scenario, submit events, output set), Action Log Timeline, Comments, Edits History, Stepper, Tabs, inputs, auto-refresh toggle. Text: Data Freshness, Header text, Links, Markdown, Object Set Title, Property list, Resource List. Visual: **XY Chart** (layers, function aggregation, time series, segment-by, null handling), Free-form Analysis, Gantt, Map, Pie, Status tracker, Time Series Analysis, Timeline, Vega, Waterfall. AIP: Generated Content, Chatbot, Analyst. Observability chart. Media: 9 widgets (audio/PDF/spreadsheet/video/image annotation…). Advanced: Embedded Module, Custom widget sets, **bidirectional Iframe**. Mobile: location/QR/nav | The complete vocabulary of ops apps — 10 done well beats 40 mediocre (master plan: no widget-count race) | M3.b widget set = **10 widgets done well** per master plan (Object Table, Pivot, XY Chart, Metric Card, Filter List, Inline Action Form, Object View, Timeline, Markdown, Embedded agent) | SIMPLIFY (10-widget curated set + render hints + custom widget escape hatch) |
| **Publishing/versioning** | Publish vs save semantics, history, revert, changelog diffs, branch/rebase w/ conflicts | Dev on live apps without exposing WIP | `/versioning` snapshots + `/workspaces` | CLONE |
| **Slate [Legacy]** | Pages w/ isolated scope + routing/deep links + user-storage vars; data config (queries/actions/OSDK); Handlebars logic; global stylesheets; 10 typed control widgets | Pixel-level custom ops apps | Palantir retired it → we do **not** build it; Workshop tier covers it | CUT (documented) |
| **Quiver** | Canvas + graph analysis modes; chainable cards (table/chart/numeric families, formula language); state-in-URL sharing; version history; dashboards w/ parameters; embeds; Action write-back | No-code analysis notebooks | `/sql` + dashboards + pivot cover the core; notebook-style canvas deferred | SIMPLIFY (dashboards + pivot; card graph SPEC-ONLY) |
| **Dashboards & reporting** | Contour dashboards (chart-to-chart cross-filtering, parameters, fullscreen, PDF export); Quiver dashboards (embeds); Code Workspace dashboards (Dash/Streamlit/Shiny); Notepad (static reporting) | Analytical storytelling → ops | `screens/11-workspaces-dashboards` (live: `/dashboards` builder + chart components) | CLONE (cross-filter + export) |

## 5. AIP + developer platform — screens & features

| Screen / Feature | Features (complete verified set) | WHY | Voyant mapping | Decision |
|---|---|---|---|---|
| **Chatbot Studio** | Edit/view modes; config tabs (Instructions, Application state, Retrieval context, Tools, LLM settings); **typed tool picker** (Action / Object query / Function / Update variable / Command / Request clarification; Action = auto-run **or confirm**; object query scopes types+properties; function pin-or-latest); **citations subsystem** (typed citation tags, Sources dropdown, click-behavior overrides, custom prompt); View reasoning; session logging; Publish as Function | Safe assembly of governed LLM agents | **Agent Provisioning Studio** (`screens/14-agentic`) over live `/mcp-gateway` (80 tools), `/intent`, `/capsules` | CLONE+AGENTIC (eval-gated activation = our edge) |
| **AIP Logic** | Block canvas (Use LLM, Apply action, Execute function, Loops, Conditionals w/ typed branches, variables); tools per block; debugger step-by-block; evals sidebar; **staged writes** (atomic apply, major-version semantics); Create action from function | Repeatable LLM workflows without code | Mission Playbooks (Tier P2) over `/intent/execute` + workflows | CLONE+AGENTIC |
| **AIP Evals** | Suite editor (manual + object-set-backed cases, setup actions in **Ontology simulation**); evaluators (exact-match family, Regex, Levenshtein, ROUGE, **LLM-as-judge**, Ontology-edit judges, custom fns); run config (target version/branch, multi-target, iterations 1–100, parallelism, project- vs user-scoped runs); results (per-metric pass/fail, debug view, **compare + diff view**) | Non-determinism made regression-testable | **CRUCIBLE evals** (live `/evals`) + Agent Scorecards (Tier P1) | CLONE+AGENTIC (**hard eval gate before activation** — Palantir has none [verified gap]) |
| **Agent Stack (Builder/Manager/SDK)** | Agent definition (inputs, pre-computed variables, prompts, tools, typed "end after first valid output"); **Preview mode (no writes)**; session debugging (event timeline, conversation/raw context, state-at-time, Trace spans, Logs) | Declarative agents + post-hoc explainability | `/capsules` + `/uptp` + Mission Control session replay (Tier P0) | CLONE+AGENTIC |
| **Model Catalog** | Lifecycle (Experimental/Stable/Sunset/Deprecated), type filters, Playground, "How to use it", comparison page; Control Panel enable/disable | Multi-LLM governance | `screens/12-admin-settings` models (live: `/llm_providers`, governed LLM routing) + Model & Cost Ops (Tier P2) | CLONE |
| **AIP Assist / Threads** | Context sidebar (Cmd+Shift+U, suggested actions, custom content sources); Threads (doc drop, chat) | In-app LLM help | **Global agent rail** on every screen (replaces a separate chat screen) | SIMPLIFY (rail, not chat app) |
| **Pro-code agents / MCP** | Code repo templates (Claude/OpenAI/Google SDKs); Publish (agent API, async fn); **scoped permissions out of the box**; Developer Console **Application restrictions** + **Ontology MCP** (types/actions/query fns as MCP tools); Palantir MCP (build) vs OMCP (consume); MCP Inspector | Governed external-agent access | `/mcp-gateway` + `/export/ontology` + 80-tool catalog — **already ahead**; Capsule Marketplace (Tier P2) | CLONE+AGENTIC |
| **Developer console / APIs** | Custom Endpoints (publish/deploy); API toolkit (OAuth, per-endpoint scopes, rate limits); OSDK testing; WebSockets | Programmatic consumption | `/webhooks`, `/graphql`, portable export (live) | SIMPLIFY |

## 6. Analytical apps detail (Object Explorer deep features — from §2, expanded contracts)

Every exploration feature becomes a contract in `screens/03-sql-search` / `04-ontology`:
saved explorations (live re-run) · compare sets · bulk actions w/ approval routing · pivot-to-linked ·
SQL escape hatch · export · deep-link URL scheme (`/admin/search?e=<exploration-id>` style) ·
object-set filter variables as cross-widget state (the Workshop variable model, simplified).

## 7. Administration, identity & security — screens & features

| Screen / Feature | Features (complete verified set) | WHY | Voyant mapping | Decision |
|---|---|---|---|---|
| **Project/Space Access panel** | Users & groups list w/ roles (Owner/Editor/Viewer/**Discoverer**; grant ≤ own role); link sharing toggle; folder/file role grants (Owner-only toggle, destructive-removal warning) | DAC at project boundary | `/tenants` + `/governance` (live: workspaces, RBAC) | CLONE |
| **Request access + Approvals inbox** | Request pop-up computing **all required changes incl. markings**; group vs direct grant methods; custom group approval forms; Approvals inbox (My requests; origin file/folder) | Close the loop need → approval | **Approvals Inbox** (Tier P0) over live `/approvals` | CLONE+AGENTIC |
| **Check access + Access graph** | Requirements vs "additional data requirements" (inherited markings, type/datasource needs); green/failed dots; lineage drill; graph of project–user–group–marking relations | "Why can't X see this?" answered | Grant Studio **effective-permissions simulator** (Tier P0) | CLONE+AGENTIC |
| **Markings admin + propagation** | Categories (Visible/Hidden), markings (Apply/Remove/Manage/Members split, never deletable); apply/remove on resources; **propagation w/ `stop_propagating`**, simulation mode, lineage sidecar icons, Compare-tab security diffs; **scoped sessions** | Mandatory access control independent of roles; inheritance made investigable | AEGIS cell/column security + markings (propagation = never-cut gap) + Sovereignty Console (Tier P1) | CLONE |
| **Granular policy builder** | Condition groups All/Any/NOT; user-attribute vs column comparisons (Equal/Intersects/Subset/Superset/ordering); custom IdP attributes; weight budget errors | Row-level need-to-know | AEGIS ABAC + policy store (live) | CLONE |
| **Audit Explorer [Beta]** | Filter sidebar + charts (log frequency) + logs table + detail + sessions tab; Apply/Reset/Refresh; right-click include/exclude/pivot/zoom; event-type picker; **self-logging searches**; 100 rows/page; 5-min query cancel; empty ≠ no activity (freshness note) | Forensic accountability incl. auditing the audit | `/audit` (live) + Receipts Ledger + Kill & Forensics (Tier P0/P1) | CLONE+AGENTIC |
| **Users/Groups/Tokens/OAuth** | Users table (ID, org, groups, **attributes** for ABAC); preregistration; 30-day inactivity token invalidation; custom approval forms; personal tokens (create/disable/revoke, shown once); third-party OAuth apps w/ **Danger zone** + dedicated admin role | Least-privilege administration of power | `/admin` + Keycloak JWT + `/settings` (live) | CLONE |
| **Control Panel + Resource Management** | Enrollment (domains, CORS, egress), org settings, announcements; Budgets, Monitors, **Resource Queues**, anomaly detection, usage & limits | Tie compute spend to projects | `/admin` quotas + Model & Cost Ops (Tier P2) | SIMPLIFY |
| **Health/observability admin** | Data Health app, monitoring views, workflow lineage metrics (P95, 30-day), log search/export | Ops at scale | `/alerting`, `/jobs` (live) + Mission Control (Tier P0) | CLONE |
| **Ontology Manager admin** | Homepage customization, usage views, permission migration tooling | Schema-as-admin | `screens/04-ontology` + `/versioning` | CLONE |

## 8. Consolidated "why" — top must-clone features (all areas merged, deduplicated)

1. Object Explorer discover-before-query home (A–G anatomy) — orientation hub.
2. Standard/Configured Object Views × Full/Panel form factors — auto-render + low-code override.
3. Action types spine: parameters → submission criteria → execution → side effects → **undo + action log**.
4. Pipeline Builder typed transforms + per-node preview + expectations that fail builds.
5. Dataset object page (About/Columns/Schedules/History/Health/Compare/Time Travel).
6. Lineage graph as ops console (30+ color modes, build strategies).
7. Branch → Proposal → Checks → Merge (visual review of no-code changes).
8. Health checks w/ severity escalation, auto-issues, dynamic-scope monitoring.
9. Variable-mediated widget wiring + filter variables (modular app composition).
10. Inline Action Form/Table (governed write-back with validation + bulk CSV).
11. Publishing/versioning + changelog diffs for live apps.
12. Typed agent tool picker + confirm-before-write + citations.
13. Evals suites w/ LLM-judge, thresholds, multi-target compare + diff.
14. Session debugging timeline (events, raw context, trace, logs).
15. Access grants + Request-access-computing-everything + Approvals inbox.
16. Markings w/ propagation visibility (`stop_propagating`, simulation, security diffs).
17. Check-access panel + access graph ("why can't they see it").
18. Audit Explorer w/ self-logged searches.
19. Scoped sessions (clearance compartmentalization per session).
20. Data Connection transactional syncs (aborted-txn semantics) + source exploration.

## 9. Gaps & uncertainties register (honest)

| Item | Status | Impact on specs |
|---|---|---|
| No hard eval-gated deployment in Palantir | Verified absence | Voyant differentiator — spec as required flow |
| Model Serving A/B & traffic split | [unverified] | Do not clone blind; Model & Cost Ops stays Tier P2 |
| Many widget config panels (⚠ rows in research notes) | Catalog descriptions only | Clone on catalog-level behavior; never invent property names |
| Dataset-branch merge | Verified nonexistent (Palantir) | Mirror the split: data branch = no merge; merge = proposals |
| Widget empty/loading/error states | Barely documented by Palantir | Our state matrix (9 states/screen) is a superset — good |
| Exact button labels beyond fetched pages | [inferred] | Screen specs cite behavior, not claimed Palantir labels |
| R transforms, inline SQL in PB, report-ingestion wizard | [unverified] | Out of clone scope until verified |

## 10. Traceability

- Raw evidence: `docs/design/research/palantir-grounding-{ontology-apps,data-integration,workshop-apps,aip-devplatform}.md`
  (+ admin/security synthesis in session record; merged §7 above).
- Screen specs (next deliverable): `docs/design/screens/*` — every row of §2–§7 maps to a screen file;
  every screen file cites this doc ID (`VOY-DESIGN-08 §n`) + live endpoints.
- Agentic admin flows: `docs/design/09-AGENTIC-ADMIN.md` + `docs/design/10-FLOWS.md` (per SOW).
- Voyant capability baseline: `docs/plans/2026-12-08-VOYANT-V5-OPEN-PALANTIR-MASTER-PLAN.md` (M3.b/M3.c UI scope).
