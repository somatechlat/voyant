# Vendor study — Snowflake platform (commercial SaaS, no code reuse)

**Date:** 2026-12-16 · **Kind:** competitive + integration study · **Method:** live web, every URL
fetched this session; 20 console screenshots downloaded and **visually inspected** (never described
unviewed). Honesty markers: `[verified]` = seen in fetched content or screenshots this session;
`[inferred]` = reasoned; `[unverified]` = not confirmed. Vendor names are factual; LLM model-brand
strings are omitted per `VOY-UIUX-D-02` (where the vendor UI itself shows brand strings we say so
without reproducing them). Snowflake is commercial SaaS: **study only, zero code reuse**.

## Coverage log (every URL fetched, 2026-12-16)

**Marketing ES (mandate start):** `snowflake.com/es/` · `snowflake.com/es/product/platform/` ·
`snowflake.com/es/product/ai/` · `snowflake.com/es/product/snowflake-intelligence/`
**Marketing EN (comparison):** `snowflake.com/` (see ES note) · `snowflake.com/en/product/platform/`
**ES-vs-EN differences [verified]:** (1) `snowflake.com/` (EN root) served us the **Spanish**
homepage — language is cookie/geo-resolved, URL alone does not pin locale (i18n evidence for
Voyant es/en: resolve locale server-side but honor explicit `/es/` `/en/` prefixes). (2) The ES site
is a translated AEM tree (`/content/snowflake-site/global/es/…`) with full ES body copy but the nav,
footer and many links stay EN with "(EN)" markers — pricing, support, training, certifications,
several solution pages are EN-only. (3) Hero differs per locale: ES "La empresa agéntica funciona
con Snowflake" / EN "The AI Data Cloud for the Agentic Enterprise"; section sets diverge (EN
platform page adds "How Snowflake activates the agentic enterprise" incl. "governed MCP connectors,
zero-copy sharing and Snowflake Marketplace … with a full audit trail at every step"). (4) The ES
slug `/es/product/snowflake-intelligence/` now renders **Snowflake CoWork** content ("El agente de
IA personal…") — "Snowflake Intelligence" is being folded into CoWork; docs still use the token
`%sf-intelligence%`. (5) `docs.snowflake.com` locales are EN/FR/DE/JA/KO/PT — **no Spanish docs**.

**Docs — agent-facing indexes [verified]:** `docs.snowflake.com/llms.txt` (top index; states "For
AI agents: documentation index at /llms.txt", each page has a `.md` mirror) · section indexes
`user-guide/llms.txt` (1073 pages) · `ui-snowsight/llms.txt` (48) · `snowflake-cortex/llms.txt`
(171) · `cortex-code` section (97, referenced) · `collaboration/llms.txt` (80) · `cleanrooms/llms.txt` (121).
**Docs — content pages (`.md` mirrors unless noted):** `data-pipelines-intro` · `tasks-intro` ·
`streams-intro` · `dynamic-tables/overview` · `dynamic-tables/refresh-modes` ·
`pipeline-builder/pipeline-builder-build` · `data-load-snowpipe-snowsight` · `guides-overview-govern` ·
`classify-intro` · `object-tagging/introduction` · `tag-based-policies` ·
`data-protection-policies-snowsight` · `snowflake-horizon/horizon-context` ·
`snowflake-horizon/business-ontology` · `data-sharing-intro` · `snowflake-cortex/cortex-agents` ·
`cortex-agents-manage` · `cortex-ai-gateway` · `ai-function-studio` · `guides-overview-ml-functions` ·
`sql-reference/functions/is_agent_activated` · `snowflake-cortex/cortex-sense` · `snowflake-copilot` ·
`ui-snowsight/notebooks-in-workspaces/notebooks-in-workspaces-overview` · `developer-guide/snowpark/index` ·
`developer-guide/snowflake-cli/index` · `user-guide/cost-management-overview` · `budgets/custom-budget` ·
`collaboration/collaboration-marketplace-about` · `collaboration/marketplace-agentic-search` ·
`collaboration/auto-generated-data-agents` · `cleanrooms/overview` · `cleanrooms/dcr-agent` ·
`cleanrooms/policies` · `developer-guide/streamlit/about-streamlit` · `user-guide/security-encryption-tss` ·
`user-guide/external-secret-providers` · `user-guide/restricted-session-scope` ·
`ui-snowsight-worksheets-gs` · `views-semantic/overview` ·
`snowpipe-streaming/snowpipe-streaming-high-performance-overview` ·
`cortex-agents-ask-user-question-tool` · `cortex-agents-versioning` · `cortex-agents-evaluations` ·
`user-guide/cost-exploring-overall`.
**Docs — 404s recorded honestly:** `ui-snowsight-gs` (flat URL retired → `ui-snowsight-gs.md` under
user-guide) · `developer-guide/streamlit/index` · `developer-guide/snowflake-rest-api/index` ·
`progaccess` · `security-tri-secret-secure` (now `security-encryption-tss`) ·
`security-encryption-tri-secret` · `security-encryption-tse`.
**Docs — HTML pages mined for screenshots:** `ui-snowsight-gs` · `ui-snowsight-data` ·
`ui-snowsight-lineage` · `data-protection-policies-snowsight` · `dynamic-tables/insights` ·
`pipeline-builder/pipeline-builder-build` · `cleanrooms/ui-tour` · `cortex-agents-manage` ·
`ai-function-studio` · `cost-account-overview` · `budgets` · `classify-ui-trust-center` ·
`collaboration/provider-studio-accessing` · `ui-snowsight-tasks` · `cortex-ai-gateway`.
**Automation ecosystem:** `registry.terraform.io/providers/snowflakedb/snowflake` (v2.25.0,
published 2026-12-10, 66.3M downloads, MIT) + registry docs overview + `github.com/snowflakedb/
terraform-provider-snowflake` (via web search, 2026-12) · docs `user-guide/terraform` [verified via
search result text].

**Skipped (named, so the gap is honest):** Snowflake Summit session videos and third-party
walkthroughs (content coverage achieved from primary docs; no video transcripts fetched) ·
paid-listing invoicing pages · VPS-specific collaboration pages · legacy Clean Rooms v1 mirrors ·
`snowflake-rest-api` reference pages (index exists in `llms.txt`, page fetch 404 on guessed URL).
Screenshot target ≥15: **20 downloaded, 20 viewed** (snw_01–snw_20; snw_20 is a bare kebab icon —
described as such).

## 0. What Snowflake is in 2026 (frame for the whole study) [verified]

The platform is sold as the **AI Data Cloud for the agentic enterprise**: "governed data, model
choice, system connectivity and an agentic control plane together in one interoperable
architecture". Product families: **Platform** (warehouses, Iceberg tables, Hybrid/UniStore tables,
Snowflake Postgres), **Cortex AI** (agents, search, analysts, gateway), **CoCo** (AI coding agent in
Snowsight/CLI/desktop), **CoWork** (personal agent: profiles, Automations, Skills, Artifacts, Deep
Research), **Horizon Catalog** (governance + **Horizon Context** + **Business Ontology**),
**Marketplace/Collaboration**, **Clean Rooms**, **Openflow** (ingestion), **Snowflake Trail**
(observability). Snowflake now governs *agents* explicitly: each agent gets an identity, budgets,
scoped privileges and "a full audit trail at every step" (marketing FAQ, ES+EN) — this is the
competitive axis against Voyant's dual-drive law, and the honest reading is: **Snowflake builds the
agent-control plane as infrastructure (RBAC/identity/budgets), Voyant builds it as product
(propose/approve, receipts, undo, REJECT-SELF).**

## 1. Snowsight — the console UI

- **Capabilities [verified]:** web console (`app.snowflake.com`): worksheets/SQL files, Workspaces
  (projects, git, notebooks, Pipeline Builder), Data explorer, Data Products, AI & ML, Monitoring,
  Admin; Universal Search; dashboards; cost management; Trust Center; AI Gateway entry. Docs token
  `%sf-web-interface%` appears throughout — the "Snowsight" brand is being genericized.
- **Human lane [verified + snw_01–04]:** left nav rail (Create · Search · Projects · Data →
  Databases/Add Data · Data Products · AI & ML · Monitoring · Admin; snw_14/15). Profile chip at
  sidebar bottom opens menu: Switch Role (role-first identity), Account flyout (org/account/region,
  "View account details", "Sign Into Another Account"), My profile, Support, Appearance, **"Connect
  a tool to Snowflake"** (the one-click agent/API connect affordance), Client download,
  Documentation, Classic console, Sign Out (snw_01, snw_02). Data explorer tree groups object
  types incl. a **Data Pipelines** group (pipe/stream/task nodes) (snw_03). Object pages carry
  tabbed detail (Dynamic-table object: Overview | Preview | Data quality | Graph | Lineage | Access |
  Refresh history; snw_06). Lineage renders as card-graph with type labels, db.schema, created-on
  timestamps, expand/collapse edge buttons and click-through (snw_04).
- **Agent lane:** no separate agent console; agent surfaces live *inside* Snowsight (CoCo chat,
  agent objects under AI & ML, Evaluations tab, AI Gateway page). Universal Search and the
  "Connect a tool" menu are the machine on-ramps.
- **HITL gates:** none at shell level — role switching and account ops are self-service under RBAC.
- **Versioning/undo:** worksheets/Dashboards being deprecated in favor of Workspaces + SQL files
  (BCR-2260 named in docs) [verified]; "Classic console" escape hatch remains.
- **Evidence:** snw_01, snw_02 (profile/role/account menu), snw_03 (object tree), snw_04 (lineage),
  snw_14, snw_15 (full shell).

## 2. CoCo (Cortex Code), CoWork, Snowflake Intelligence — the agent surfaces

- **Capabilities [verified]:** **CoCo** = AI coding agent in Snowsight, Snowflake CLI and a desktop
  app ("Cortex Code" in terminal-style marketing UI); builds pipelines, apps, SQL; `/ for skills,
  @ for context`; grounds answers in semantic views ("Found semantic view … [Grounded: …]" in
  marketing mock). **CoWork** = personal/business agent: sessions, Artifacts, Apps, Automations,
  Customize, Projects; profiles route teams to agents; Deep Research; document generation; acts
  through MCP connectors; "dashboards you can talk to" (ES page). **Snowflake Intelligence**
  (docs token `%sf-intelligence%`) hosts domain agents like the Clean Rooms Agent. Copilot is
  deprecated: "Snowflake Copilot is being replaced with Cortex Code" [verified, docs].
- **Human lane:** conversational panes in Snowsight + chat clients (Slack, Teams integrations for
  Cortex Agents) + CLI/desktop for CoCo.
- **Agent lane [verified]:** Cortex Agents REST/Run/Compact APIs, Threads API, Agent SDK (sync/
  async Python), SQL commands, temporary agents, agent router, sharing agents, MCP Connectors and
  the **Snowflake-managed MCP server** for third-party clients; **Auto-gen Agents for Shared Data**
  (§8). CoCo can create pipelines ("Use CoCo to build a pipeline"), bulk-load files, create/apply
  policies ("Create and apply policies with Cortex Code"), run cross-platform impact analysis.
- **HITL gates:** `ask_user_question` tool — agent **pauses mid-response** for 1–4 structured
  multiple-choice questions rendered client-side with a free-text "Something else" option; it "can't
  progress until your client answers" [verified]. That is clarification, **not approval**: no
  propose→approve gate, no REJECT-SELF analogue (`[verified]` absence across fetched pages).
- **Versioning/undo [verified, cortex-agents-versioning]:** commit-based lifecycle — a mutable
  **live version** + immutable **named versions**, **aliases** (e.g. production), version
  shortcuts, CI/CD section; rollback = **repoint alias to a previous named version** (not a ledger
  undo). Temporary agents exist outside the lifecycle.
- **Evidence:** marketing CoWork/CoCo panels on ES home [text]; no agent-editor screenshots
  captured (`cortex-agents-manage` page had only one image, an enable-websearch toggle
  `[unverified UI beyond text]`).

## 3. Cortex AI — Agents, Analyst, Search, AI Gateway, Function Studio, Guardrails, Sense

- **Capabilities [verified]:** **Cortex Agents**: managed orchestration ("plans the work, calls
  tools, executes code"), tools = code-execution sandbox, Data-to-Chart, custom tools from stored
  procedures/UDFs, packaged **agent skills**, **toolsets**, web search, MCP connectors; model
  access control; rate limits; resource budgets + shared budgets; multi-tenancy. **Cortex Analyst**:
  NL→SQL over **semantic views**, verified query repository, custom instructions, routing mode,
  onboarding questions, evaluations, admin monitoring. **Cortex Search**: hybrid retrieval service
  (custom scoring, batch, replication, per-service budgets, monitoring). **Cortex AI Gateway**:
  auto-provisioned `SNOWFLAKE` gateway object; grants model access, attributes spend, logs what "AI
  has done on behalf of your users", tools/MCP registry with delegated administration, personal
  connections, agent-activity log, trace analytics, payload-capture exclusions. **AI Function
  Studio** ("Cortex AI Function Evaluation and Optimization"): create → evaluate → optimize with
  SQL objects (`CREATE AI FUNCTION`, `AI_FUNCTION_EVALUATION`, `AI_FUNCTION_OPTIMIZATION`,
  `EXPERIMENT`), eval datasets, quality metrics, candidate comparison. **Guardrails**;
  **Cortex Sense** (rollout to 2027-01-15) learns business knowledge from semantic views, query
  history, dbt models, dashboards, docs. **Knowledge Extensions (CKE)** with document access
  history.
- **Human lane:** Snowsight pages (AI Gateway nav item, agent create/test/interact, Evaluations tab,
  Observability tab); Function Studio comparison views [snw_17, snw_18].
- **Agent lane:** everything above is dual: SQL + REST + SDK + CoCo ("Start an evaluation with
  Cortex Code").
- **HITL:** "Review the agent / Test the agent" steps in authoring [verified text]; evaluations gate
  *adoption* socially ("know when your agent is ready to roll out") but **no enforced deploy gate**
  — contrast CRUCIBLE.
- **Versioning/undo:** agent versioning (§2); AI Function experiments keep run rows (ITER_*),
  quality/cost columns, "IS PARETO FRONTIER" flag [snw_18].
- **Evidence:** snw_17 (Compare Evaluations: stat cards Runs/Best quality/Quality range, per-run
  quality bars, grouped run tables with Finished pills and QUALITY column, evaluator chip
  `llm_judge`, golden-dataset chip), snw_18 (Cost vs Quality scatter with Pareto-frontier toggle and
  per-run COST/QUALITY/IS PARETO FRONTIER table — vendor UI shows **model-brand strings** in MODEL
  and legend; recorded without reproducing them, D-02).

## 4. Snowpark · Snowpark Container Services · App Runtime · Streamlit (build surfaces)

- **Capabilities [verified]:** Snowpark API (Python/Java/Scala) pushes compute into Snowflake
  (lazy DataFrames, inline UDFs); Snowpark Container Services (OCI images, 34 doc pages); **Snowflake
  App Runtime** (Node/Next.js apps inside Snowflake, deployable with CoCo or CLI); **Streamlit in
  Snowflake** (open-source Python apps, owner's-rights model, SQL reference, shareable); Native App
  Framework (release channels, listings for apps).
- **Human lane:** Workspaces file explorer + Streamlit app pages; **agent lane:** CoCo/CLI build and
  deploy; apps are the natural host for Voyant-class agent slots (`[inferred]` from app model).
- **HITL/versioning:** Native Apps release channels = staged rollout with promote/demote
  [verified index]; Streamlit owner's rights governs who edits [verified text].
- **Evidence:** text only (no screenshots captured for these surfaces).

## 5. Snowflake Notebooks & Workspaces (screen 32 analogue)

- **Capabilities [verified]:** Workspaces = project container: shared workspaces, git integration,
  SQL files, notebooks (legacy + "Notebooks in Workspaces"), Python files, Pipeline Builder
  projects, artifact repositories, secrets, packages/runtime mgmt, interactive widgets, file system,
  per-notebook **compute setup + monitoring**, **scheduling** (incl. workflow-scenario guide),
  parameters, observability/logging, cost monitoring, replication, PrivateLink.
- **Human lane:** file explorer + notebook editor (cells, viz, save/share results, HTML reports).
  **Agent lane:** CoCo operates on workspaces ("Developer tools" page), CLI (`snow` notebooks),
  SQL workspace operations.
- **HITL:** none beyond RBAC + secrets hygiene (secrets referenced, values never shown).
- **Versioning/undo:** git-backed workspaces; notebook replication; legacy→Workspaces migration tool.
- **Evidence:** text [verified]; no notebook-editor screenshot captured.

## 6. Dynamic Tables (declarative materialization)

- **Capabilities [verified]:** `CREATE DYNAMIC TABLE … TARGET_LAG … REFRESH_MODE` materializes a
  SELECT and self-refreshes; dependency-tracked pipelines of dynamic tables; refresh modes
  ADAPTIVE / INCREMENTAL / FULL / AUTO (+ CUSTOM_INCREMENTAL); **refresh mode set at creation**
  (change = recreate via `CREATE OR REPLACE`/`CREATE OR ALTER`); frozen regions/backfill; cloning;
  DML on dynamic tables; error codes; **Dynamic Tables Insights**; warehouse sizing guide;
  cost summary per DT.
- **Human lane [snw_05, snw_06]:** list page (Last Refresh Status / Database filters, All|Insights
  toggle, sortable NAME/STATE/LAST REFRESH STATUS/CURRENT LAG); object page tabs incl. Refresh
  history + Lineage; **Insights ✦ card**: deterministic findings ("QUALIFY RANK()/ROW_NUMBER() = 1
  … not at the top level … Restructure the DT"; "High number of changes since the last refresh …
  Consider REFRESH_MODE = ADAPTIVE") with a **"✦ Analyze with CoCo"** button handing the finding to
  the coding agent.
- **Agent lane:** full SQL surface (agents can create/alter dynamic tables); Insights→CoCo bridge.
- **HITL:** none — RBAC decides; no approval for refresh-mode recreation.
- **Versioning/undo:** Time Travel + zero-copy clone are the undo primitives; CREATE OR ALTER
  revision semantics; insights are advisory only.
- **Evidence:** snw_05, snw_06.

## 7. Tasks · Streams · Pipes · Pipeline Builder (scheduling — screens 05/19 analogues)

- **Capabilities [verified]:** **Tasks**: cron or stream-triggered, serverless or warehouse
  compute, task graphs (DAGs) with conditional edges, **finalizer tasks**, overlap policy,
  auto-retry, auto-suspend after N failures, minimum trigger interval, target completion interval,
  session params, success/error notifications, task-history views, "Versioning of task runs".
  **Streams**: row-level CDC with offset storage, table-versioning semantics, repeatable-read
  isolation, staleness/retention, streams on views, CHANGES clause alternative. **Pipes**: Snowpipe
  (cloud event notifications, REST API + ingest SDK), Snowpipe Streaming (Named vs Elastic
  Channels, error tables, telemetry, access control). **Pipeline Builder**: canvas over a
  `pipeline.yml` artifact — mixed node types (SQL, Notebook/Python, ML Job, SQL file, import),
  per-node editors with **General | Specification | Task | YAML toggle**, code bundles +
  entrypoints + args, task-graph object with run policies, **Deploy** to a Deployed Project, dbt
  project runs, DCM project objects/variables, "Use CoCo to build a pipeline".
- **Human lane [snw_07–10, 19, 14–16]:** canvas (dotted grid, typed node cards w/ file subtitles,
  kebab menus, zoom/fit controls; snw_07), Create menu (snw_08), node editor with code-bundle
  binding and schedule None|Interval|Cron (snw_09), graph-object editor ("schedule and run policies
  below live on the graph itself") (snw_10), Specification tab (compute type Compute pool vs
  warehouse, language, runtime version, requirements file) (snw_19). Snowsight task views:
  Task Details | Graph | Run History tabs, root/child/finalizer badges, warehouse chips, run
  toolbar with ▶ run + ↻ (snw_14); run history with succeeded/failed legend, daily bars, per-run
  retry badges (+1/+2), duration bars (snw_15); graph-run view "Failed • 3 of 4 tasks ran", colored
  node borders (Succeeded/Failed ⓘ/**Did not run**), per-task table (return value, execution time,
  duration breakdown) and **"Retry"** + "Open previous runs" (snw_16).
- **Agent lane:** SQL/REST/Python API manage tasks; Pipeline Builder is YAML-first so the artifact
  is machine-writable; CoCo can author whole pipelines; `Bulk load files with CoCo`.
- **HITL:** none structural — no approve-before-deploy; "Deploy" is one click by whoever holds
  privileges. (Contrast Voyant J4: unattended runs are approval-gated.)
- **Versioning/undo:** pipeline.yml + "Edit the pipeline as YAML" give declarative diffs; task run
  versioning + full run history + failed-subgraph Retry; no config history/rollback UI
  `[unverified beyond text]`.
- **Evidence:** snw_07, snw_08, snw_09, snw_10, snw_19 (builder), snw_14, snw_15, snw_16 (tasks).

## 8. Marketplace & listings (screen 21 analogue)

- **Capabilities [verified]:** listings (free/paid, pricing models, offers, referral links,
  SaaS trials), Provider Studio (profile, monitoring, invoices, monetization usage views),
  auto-fulfillment (cross-cloud replication, cron refresh, Egress Cost Optimizer), resharing,
  reader accounts, organizational/private listings, VPS variants, trust-and-safety review +
  dispute/enforcement/appeals, "Make your listing AI-ready", **Agentic Marketplace Discovery**
  (describe need in NL to CoCo → compares listings → **install, start trial or initiate sales
  request from the conversation**), **Auto-gen Agents for Shared Data** (auto-generates a semantic
  view + agent per listing/share; provider-started; privilege-gated generate/publish/regenerate).
- **Human lane:** Marketplace Discover page with **two switchable modes (Agentic | classic)**;
  provider workflows (create/publish/modify/remove, manage requests).
- **Agent lane:** CoCo install/trial/request; SQL management of listings for consumers; generated
  agents + semantic views make shared data conversational.
- **HITL:** provider "manage listing requests" + Snowflake trust-and-safety review are the approval
  points; consumer install is immediate (subject to provider requests for gated listings).
- **Versioning/undo:** modify published listings, remove listings, BCDR for listings.
- **Evidence:** text [verified]; no Marketplace screenshot captured (provider-studio page had none).

## 9. Secure Data Sharing

- **Capabilities [verified]:** shares over databases/tables/dynamic tables/Iceberg/Delta-Direct/
  views (secure + non-secure under flag)/semantic views/**Cortex Search services**/UDFs/**models
  (USER_MODEL, CORTEX_FINETUNED, DOC_AI)**; provider/consumer workflows; reader accounts; usage
  metrics shared with providers; open-format sharing (Iceberg REST Catalog, Delta Sharing catalog
  integrations); Horizon-enforced policies on external engines (Scan Plan API, Spark connector).
- **Human lane:** share management in Data Products / provider UI; **agent lane:** SQL + listing
  APIs; semantic views and agents are themselves shareable objects (`Share Cortex agents` page).
- **HITL:** grants are the gate (RBAC); `Enable non-ACCOUNTADMIN roles to perform data sharing
  tasks` is an explicit privilege carve-out [verified].
- **Versioning/undo:** share alter/revoke; replication/failover groups for continuity.
- **Evidence:** text [verified].

## 10. Clean Rooms (screen 31 analogue — richest competitor surface)

- **Capabilities [verified]:** "Collaboration Data Clean Rooms" (new) + legacy provider/consumer
  (EOL, migration tool) + **native availability** + **Collaboration API** + **DCR Agent** in
  Snowflake Intelligence. Concepts: collaborations with roles (provider/consumer/…), resources
  (data offerings, templates, code bundles/specs, registries), templates incl. marketing ones
  (Audience Overlap & Segmentation, last-touch attribution, lookalike audience modeling, inventory
  forecasting, multi-party insights, transaction matching, ML jobs/incrementality with HPO),
  **custom templates with security scans**, free-form SQL templates, internal tables for multistep
  workflows, Snowpark inside clean rooms, **policies** (join policies, column policies, row
  policies, activation policies, aggregation policies — set per data owner, enforced only on other
  parties' requests, "not additive"), **differential privacy** (daily privacy budget, per-query
  budget, threshold), cross-cloud auto-fulfillment, external data from S3/GCS/Blob, activation
  connectors, saved results, **scheduled repeating analyses**, activity history, managed accounts,
  versioning of clean rooms, operational cost pages.
- **Human lane [snw_11–13]:** dedicated app shell ("Snowflake Data Clean Rooms"): sidebar Analyses
  & Queries · Clean Rooms · Collaborators · Connectors · Profile & Features · Snowflake Admin ·
  Help Center + user/org chip + "Developer APIs" promo card (snw_11). Clean Rooms list: tabs
  **Created | Joined | Invited (count badge)**, search + Created-By/Cloud filters, "Showing 209 of
  209", card grid with per-card Run/Edit + kebab and "Supported with Developer APIs" chips, "+ Clean
  Room" (snw_11). Analyses & Queries: filters (Cloud, Accounts, Clean Room, Analysis Type), table
  with Status pill, Type, Clean Room, Collaborator, **Scheduled Run (Daily)**, Last Updated
  (snw_12). Analysis run page (snw_13): template banner (category chip + methodology blurb),
  **two-sided Query Configurations** (My Tables vs Collaborator's Tables; join columns w/
  waterfall-join help; segmentation columns; filters with preview caveats), **Privacy Settings
  (Daily Privacy Budget donut + Threshold)**, warehouse selector + **Run**, Results with
  **Download** and **Activate** (separate action) + Overlap/Non-overlap toggle and per-segment
  match metrics (33.54% / 33.5K on HASHED_EMAIL).
- **Agent lane:** **DCR Agent** conversational runs approved templates (Audience Overlap supported
  now) and activation, in Snowflake Intelligence; Collaboration API + developer APIs.
- **HITL gates (state honestly):** invitation accept (`Invited` tab → review/join), per-collaborator
  policy setting, and **Activate** is a distinct post-result step — but **no human-approval workflow
  wraps any of it**; the consumer who can run can run. Voyant 31's "release human-only" is stricter.
- **Versioning/undo:** clean room versioning, saved results, activity history; legacy EOL + migration
  tool shows a real deprecation lane.
- **Evidence:** snw_11, snw_12, snw_13 (three full-console captures).

## 11. Horizon — governance, classification, lineage, tags, ontology

- **Capabilities [verified]:** **Horizon Catalog**: RBAC + policies + lineage + semantic layer;
  **Horizon Context** = collect (metadata across estate incl. outside Snowflake via connectors) →
  enrich (business meaning) → **activate** ("certify trusted assets so that search and AI point to
  them"); cross-platform lineage + impact analysis via CoCo. **Business Ontology** (preview): one
  approved definition per business concept + relationships, imported definitions, usable by Cortex
  Agents/CoCo/CoWork; separate metadata vs data access control. **Sensitive data classification**:
  native + custom categories, classification tags, profiles, **Autopilot**, **AI mode**, Trust
  Center setup UI, cost views, exclusions. **Object tagging** (incl. Snowflake-provided tags,
  multi-value tags, automatic tag propagation, quotas) → **tag-based masking policies** and general
  **ABAC** ("Example: Protect schema columns when an agent is active"). **Lineage** in Snowsight
  (snw_04) + external lineage + access history.
- **Human lane:** Trust Center, classification dashboards, Data Lineage page, policy dashboards
  (§12). **Agent lane:** CoCo impact analysis, Business Ontology grounding, SQL over
  `ACCOUNT_USAGE`/tag views.
- **HITL:** stewardship implied ("business data stewards declare one approved definition") but the
  approval workflow itself is `[unverified]` — certification appears to be a privileged action, not
  a review queue.
- **Versioning/undo:** tag/policy history via access history; no object-level undo.
- **Evidence:** snw_04 (lineage graph); rest text [verified].

## 12. Data protection policies & agent-aware access (masking, row access, and more)

- **Capabilities [verified]:** Column-level security (masking), row access, **projection,
  aggregation, join, feature, ingress, data-movement, authentication, session** policies —
  collectively "data protection policies" = FGAC complementing RBAC ("govern what data users
  actually see at query time"). Tag-based policy assignment (ABAC) with inheritance/propagation.
  **Agentic interaction policies:** `IS_AGENT_ACTIVATED` (SYS_CONTEXT) returns TRUE when any agent
  (Cortex Agent, CoCo, etc.) executes the query — masking example "restrict agent access"; **Restricted
  Session Scope (RSS)**: YAML privilege scopes attached to session policies so agents acting for a
  user get *narrowed* privileges ("an agent inherits the user's full privileges by default … usually
  narrower"), predefined scopes (e.g. `SNOWFLAKE$DATA_READ`), custom groups; **Agent identity** +
  **OAuth token exchange for agent delegation**.
- **Human lane [text + snw_04 context]:** Snowsight "Manage data protection policies": **Dashboard**
  (policy posture summary, enforcement deep-dive), **Policies**, **Objects with policies**, create
  flows, and "Create and apply policies with Cortex Code" (agent-assisted authoring). Trust Center
  classification feeds tags → policies.
- **Agent lane:** policy authoring via Cortex Code; policies themselves can branch on
  `IS_AGENT_ACTIVATED`.
- **HITL:** policy create/alter is privileged (no review queue found); **values never rendered**
  (masking) aligns with AC-06-007 posture.
- **Versioning/undo:** policy ALTER semantics; tag discovery queries; `[unverified]` UI history.
- **Evidence:** text [verified] (docs pages); policy-dashboard page carried no screenshot assets
  `[unverified visual]`.

## 13. Secrets & encryption (Tri-Secret and connectors)

- **Capabilities [verified]:** **Tri-Secret Secure** (Business Critical+): dual-key model —
  Snowflake key + customer-managed key (CMK) → composite account master key; self-registration of
  CMK, status view, CMK change, AWS external key store integration, variant for Snowflake-managed
  Iceberg storage, self-service and secure-share-area variants. **External secret providers**: AWS
  Secrets Manager, Azure Key Vault, Google Secret Manager via security integrations. Notebook/
  workspace secrets references (values not exposed).
- **Human lane:** admin/security integrations + CMK self-registration UI; **agent lane:** SQL/REST
  metadata only — **secret values are human-only** (aligns with AC-06-007).
- **Evidence:** text [verified].

## 14. ML Functions · Snowflake ML (screen 26/27 analogues)

- **Capabilities [verified]:** **ML Functions** (SQL): Forecasting, Anomaly Detection,
  Classification, Top Insights — "Snowflake provides an appropriate type of model … you don't have
  to be a machine learning expert"; cost notes; Snowpark usage. **Snowflake ML** (111 doc pages):
  feature store, model registry, ML pipelines, distributed training cookbooks; model types
  shareable (USER_MODEL, CORTEX_FINETUNED, DOC_AI).
- **Human lanes:** SQL + Snowsight ML studio lineage `[inferred]`; **AI Function Studio** eval/
  optimization workbench (snw_17/18).
- **HITL/versioning:** registry versioning exists `[inferred from model-registry page title]`;
  no deploy-approval gate found.
- **Evidence:** snw_17, snw_18 (evaluation/optimization UIs).

## 15. Document AI / document functions (screen 25 analogue)

- **Capabilities [verified]:** `AI_PARSE_DOCUMENT` (parsing), `AI_EXTRACT`
  (extraction), `AI_COMPLETE with documents` (document intelligence), **Document Processing
  Playground** (UI), Cortex AI Functions: Documents, Doc-AI models shareable in shares/listings.
- **Human lane:** Playground + SQL; **agent lane:** SQL functions are agent-callable by design.
- **HITL:** none found — no publish/review gate; contrast Voyant VOY-25-002/004/005.
- **Evidence:** text [verified].

## 16. Streaming ingest (screen 10 analogue)

- **Capabilities [verified]:** Snowpipe Streaming (SDK), **Elastic vs Named Channels** (delivery
  semantics, ordering, producer coordination), PIPE object per channel, error tables, event-table
  telemetry, access control, billing differences; batch Snowpipe with missed-file reload and pipe
  metrics in Snowsight ("success rates, row counts, gaps between loads", lineage graph of
  stage→pipe→table).
- **Human lane:** Snowsight pipe health page + Monitoring; **agent lane:** SDK/SQL/REST.
- **HITL/versioning:** none; staleness/offset semantics are engine-level.
- **Evidence:** text [verified].

## 17. Cost, credits, budgets (screen 12 analogue)

- **Capabilities [verified]:** cost framework = **visibility / control / optimization**; org- and
  account-level overviews, Consumption tab, compute/storage/data-transfer explorers, cost
  attribution, cost anomalies ("Access control for cost anomalies"), **custom budgets** (object
  lists or **tag-based** membership, double-count safe, covers serverless/background compute),
  **per-user quotas with enforcement** ("Block users at a per-user quota limit"), custom actions +
  cycle-start actions on budgets, budget notification wiring, warehouse cost controls, Cortex cost
  management (AI Gateway cost mgmt, AI-function cost via Account Usage, per-service costs),
  billing usage statements, Credit Consumption Table (PDF) linked from marketing.
- **Human lane:** Snowsight Admin cost dashboards; **agent lane:** `ACCOUNT_USAGE` /
  `ORGANIZATION_USAGE` views (queryable telemetry) + budget SQL.
- **HITL:** budget actions are configured, not approved per-event.
- **Evidence:** text [verified] (`cost-account-overview`/`budgets` pages carried no screenshots).

## 18. Automation & integration surfaces (agent-facing checklist)

| Surface | State [verified] | Note for Voyant |
|---|---|---|
| SQL (full DDL/DML incl. agents, tasks, policies) | live | everything has an SQL twin |
| REST APIs (Agents Run/Compact/Threads/Feedback, Analyst, Search, Snowpipe, embed, Clean Rooms Collaboration API, listings) | live | richest agent API of any peer studied |
| Snowflake CLI (open source, 264 doc pages; `snow` for notebooks, native apps, git, Streamlit, SPCS) | live | CLI-first developer lane |
| Snowpark (Py/Java/Scala), Snowpark Container Services, App Runtime | live | in-platform code + apps |
| **Snowflake-managed MCP server** + Cortex AI Gateway MCP registry | live | Snowflake is both MCP host and client |
| Terraform provider `snowflakedb/snowflake` v2.25.0 (2026-12-10, 66.3M downloads, MIT, access-control focus) | live | infra-as-code parity target |
| Docs `llms.txt` + per-page `.md` mirrors ("For AI agents") | live | docs are agent-first |
| Snowflake Python API (task mgmt) | live `[index only]` | |

## 19. Screenshot evidence index (all viewed 2026-12-16)

| ID | Source page | Shows |
|---|---|---|
| snw_01/02 | ui-snowsight-gs | profile menu: role switch, account flyout, Connect-a-tool, docs links |
| snw_03 | ui-snowsight-data | object tree w/ Data Pipelines group (pipe/stream/task) |
| snw_04 | ui-snowsight-lineage | card-graph lineage, created-on, expand/collapse edges |
| snw_05 | dynamic-tables/insights | DT list: status/db filters, All/Insights, sortable lag columns |
| snw_06 | dynamic-tables/insights | DT object tabs + Insights ✦ + Analyze-with-CoCo |
| snw_07/08 | pipeline-builder-build | YAML pipeline canvas; Create menu (Notebook/Python, ML Job, SQL, SQL file, From file) |
| snw_09/10/19 | pipeline-builder-build | node editor (code bundle, schedule, YAML toggle); graph object policies; Specification tab (compute pool, runtime) |
| snw_11/12/13 | cleanrooms/ui-tour | DCR app shell + clean room cards + Invited tab; analyses list w/ schedule col; run page w/ privacy budget + Activate |
| snw_14/15/16 | ui-snowsight-tasks | task graph + details pane; run history w/ retry badges; failed graph run + Retry + Did-not-run |
| snw_17/18 | ai-function-studio | compare-evaluations bars/tables; cost-vs-quality Pareto + frontier flags |
| snw_20 | ui-snowsight-data | kebab icon only (3.8KB crop) — no UI context |

## 20. Voyant screen deltas

Legend: **Snowflake better** = RFP must match; **Voyant exceeds** = keep explicit in RFP demos;
**Connect** = integrate, don't replace; **No-equivalent** = Snowflake has nothing like it.

| Voyant screen | Snowflake better (match) | Voyant exceeds (HITL/receipts/undo/dual-drive) | Connect (integration targets) | No-equivalent |
|---|---|---|---|---|
| 02 sources | connector breadth (Openflow, 741-page integration docs), pipe health page w/ missed-file reload + stage→pipe lineage, schema-evolution toggles | drift-alert human gate + receipts (VOY-02-904/905); honest watermarks `rezago`/`unavailable` (VOY-02-903); `auto-apply` denied fail-closed to agents (VOY-02-902) | Snowflake = a **source class** (read via Snowpark/SQL/REST); Marketplace listings as feeds | — |
| 03 sql | universal search + SQL files/Workspaces, query history, semantic-view grounding (Cortex Analyst), `.md`/llms.txt agent docs | provenance + receipts on every query artifact; dual-drive parity `VOY-UIUX-F-03-01…` (note: screen 03 has no VOY-03-* register — cite UIUX IDs); model-agnostic (D-02) vs their model-brand UI | connect Snowflake as a **SQL engine target** in 03's engine matrix (federation row) | — |
| 05 pipelines | Pipeline Builder canvas + YAML↔UI toggle, code bundles, dbt/ML-job nodes, mixed-type DAGs, Deploy | target-state authoring + compiler dry-run + human-run gate (VOY-05-901/902) exceeds DT's per-object TARGET_LAG; drift remediation card (VOY-05-903/904); receipts (VOY-05-905) | import `pipeline.yml` shape as an interchange format; run Voyant DAGs **on** Snowflake tasks | — |
| 10 streaming | Elastic/Named Channels, error tables, event telemetry, Snowpipe metrics UI | `unknown ≠ 0` honesty (VOY-10-901), human-enabled alert rules (VOY-10-902), stale≠green (AC-10-009) | Snowpipe Streaming = ingestion source class; serving feed stays ours | — |
| 11 dashboards | Snowsight dashboards + filters + shareable HTML reports; CoWork "dashboards you can talk to" | widget alerts (VOY-11-901..903), notebook binding, receipts on dashboard mutation | render Voyant widgets on Snowflake data; consume their dashboards as artifact sources | — |
| 19 workflows | **genuinely ahead today**: task graphs, serverless tasks, finalizer, overlap policy, auto-retry/suspend, min-trigger-interval, notifications, notebook schedules, clean-room schedules, CoWork Automations, SDK automations | approval-gated unattended runs (J4) — Snowflake has **no deploy/schedule approval**; receipts + undo (VOY-19-001..012 register) | execute Voyant 19 jobs as Snowflake tasks/graphs (the runner we lack exists there) | universal approve-before-run inbox |
| 21 sharing | listings lifecycle, auto-fulfillment, monetization, resharing, reader accounts, open-format (Iceberg/Delta) sharing, trust-and-safety review | publish/revoke/credentials human-only + receipts (VOY-21-001..012); per-read consumer audit | **Marketplace is a connect target**: consume listings as sources; publish Voyant outputs as listings via their APIs | receipt-shaped share ledger |
| 23 databases | Time Travel + clone + Iceberg/Hybrid/Postgres + replication/failover + adaptive compute | agent branches w/ provenance, drop-with-data & merge-to-production human-only, restore-as-receipt (VOY-23-003/004/005/011) | Snowflake Postgres = OLTP target class | undo-by-new-receipt ledger |
| 25 documents | AI_PARSE_DOCUMENT / AI_EXTRACT / AI_COMPLETE-docs, Processing Playground, shareable DOC_AI models | schema-publish human-only, review queue, PII redaction policy + never-render, routing receipts (VOY-25-002/004/005/006/007/010) | their document functions as **pluggable extractors** behind AEGIS | doc publish review queue |
| 27 retrieval | Cortex Search (hybrid + custom scoring + budgets + replication), vector embed REST, semantic views, verified-query repository, CKE access history | refuse uncited answers (VOY-27-009), `[MASKED]` in both lanes (VOY-27-003), policy class per function (VOY-27-004/005), honest freshness (VOY-27-001/002) | Cortex Search/Analyst as **retrieval providers** in 27's function catalog | citation-refusal law |
| 30 cdp | clean-room activation connectors + marketing templates + partner identity ecosystem `[vendor claim]` | per-cell consent, approved identity merges, unmerge-as-receipt, DSR statutory clocks (VOY-30-001/002/003/007/008) | activation connectors as destination classes (VOY-30-005) | DSR clock UI anywhere in market |
| 31 clean rooms | **ahead**: templates + custom-template security scans, join/column/activation/aggregation policies, differential privacy budgets + thresholds, scheduled analyses, saved results, DCR Agent, cross-cloud auto-fulfillment | raw rows never leave; **release human-only** (Snowflake: Activate is one-click); receipts per analysis/activation; REJECT-SELF | template schema (data offering / code bundle / collaboration spec) is worth mirroring as interchange | human-only release gate |
| 32 notebooks | Workspaces w/ git, schedules, secrets, packages, widgets, observability, cost monitoring, replication; notebook nodes in pipelines | dual-drive receipts, eval-gated agent code, human-only secret/credential lanes (VOY-32-001..012) | run Voyant notebook artifacts on their runtime; import `.ipynb` | — |

**Cross-cutting no-equivalent rows (Snowflake absent, Voyant present):** forward-only receipt ledger
with undo = new receipt · REJECT-SELF (AC-AG-003) — Snowflake's `ask_user_question` pauses agents
but never gates their writes behind another actor · CRUCIBLE hard deploy gate (their evaluations
are advisory) · statutory DSR clocks (LOPDP/GDPR) · model-agnostic product surfaces (their eval UIs
print model brands) · unified propose/approve inbox across all surfaces (their approvals are
scattered: listing requests, clean-room invites, trust-and-safety).

## 21. Adoption ideas (concept reuse, not code — with VOY-* anchors)

1. **Declarative target-state refresh → 05.** Dynamic Tables' `TARGET_LAG` + ADAPTIVE refresh is
   the market's proof that "declare the outcome, engine derives the DAG" sells; Voyant's
   target-state authoring + dry-run (VOY-05-901/902) is the stronger product (human gate +
   receipts, VOY-05-905) — adopt their *freshness contract vocabulary* (target lag, current lag,
   last refresh status) in 05/10 and keep the compile gate.
2. **Insights ✦ + hand-off button.** Deterministic findings card with "Analyze with CoCo" (snw_06):
   clone the pattern for 05/22 insight cards where a rule engine finding hands context to the
   agent sheet (VOY-05-903/904 remediation card; VOY-10-901 feed panel).
3. **Pipeline artifact + UI/YAML parity toggle.** One `pipeline.yml`-shaped artifact, two authoring
   lanes, a per-node YAML toggle (snw_09/10) is exactly VOY-UIUX-D-01 done at file level; also
   adopt **graph-level run policies** (schedule/overlap/retry/suspend-after-N/min-interval/finalizer)
   as the 19 task-graph settings vocabulary (VOY-19-001..012).
4. **Run-view semantics.** Failed-subgraph run page with Did-not-run propagation, "Retry" +
   "Open previous runs", per-run retry badges (snw_15/16): copy the *state vocabulary* into 05/19
   receipts views; ours add undo-as-receipt they lack.
5. **Classification Autopilot + Trust Center posture.** Horizon's auto-classification with
   Autopilot/AI mode + custom categories feeds tags→policies automatically: this is the reference
   loop for 09's scan (benchmark `partial` row "auto-classification scan") — including their
   "Example: Protect schema columns when an agent is active" ABAC recipe (agent-aware policies,
   VOY-UIUX-D-01 lane-awareness in AEGIS).
6. **Agent-aware policy primitives.** `IS_AGENT_ACTIVATED` + Restricted Session Scope YAML scopes +
   agent identity + OAuth delegation (§12): Voyant should ship an equivalent **lane-aware policy
   class** (human vs agent execution context) and least-privilege agent scopes — cite 13/24 rows
   and AC-AG-003 (ours goes further: REJECT-SELF).
7. **Commit-based agent versioning.** live version + immutable named versions + aliases + rollback
   by repointing (§2): adopt the *model* for 07/26 versioning UI while keeping rollback = new
   receipt (VOY-26-011); pair with batch evaluations + golden datasets + traces (their
   Evaluations tab, snw_17) as the CRUCIBLE 08 workbench shape.
8. **Cost-vs-quality Pareto workbench.** snw_18's frontier scatter + per-run COST/QUALITY/frontier
   columns is the right UI for 08/26 optimization runs (without brand strings — D-02).
9. **Clean-room policy + privacy vocabulary.** 31 should mirror: two-sided config panels, join/
   column/row/activation/aggregation policies per owner, **privacy budget + threshold** (their DP
   is real), templates + **security scan for custom templates**, saved results, scheduled
   analyses, activity history (VOY-31-001..012), while keeping raw-rows-never-leave + human-only
   release (our exceed).
10. **Invited/Joined/Created tab model + per-card Run/Edit.** snw_11's collaboration lifecycle tabs
    are a clean HITL-ish pattern for 31/21 review queues (VOY-21-003 cross-ref).
11. **Auto-gen Agents for Shared Data.** Generating a semantic view + agent per listing (§8) is the
    strongest marketplace idea of the year: Voyant 21/06f should generate a Capsule + semantic
    summary per shared dataset (install = grant request already live, VOY-21 register).
12. **Semantic Views + Business Ontology + Horizon Context activate step.** "Certify trusted assets
    so that search and AI point to them" + verified query repository is the grounding chain for
    04/27 (VOY-27-003/009 citations; provenance-curated ontology remains our exceed).
13. **Docs for agents.** Ship a top-level `llms.txt` + `.md` mirrors of every RDP screen spec —
    Snowflake's docs literally open with "For AI agents" (§Coverage log); cheap, high-signal
    adoption for an open-source contract-first product.
14. **Pipe/stream health page.** copy history + success-rate sparklines + missed-file reload +
    stage→pipe→table lineage (§16) → 02/10 connector detail panels (VOY-02-903 honest watermark).
15. **Budgets by tag + per-user quotas with hard-block.** 12 enforcement should adopt tag-scoped
    budget membership and "block at limit" semantics (their custom/cycle-start actions are a
    bonus); cost attribution views map to 12's cost ops.

*End of study. All claims above are sourced from the Coverage log; unmarked UI descriptions are
either screenshot-verified (§19) or explicitly `[unverified]`.*
