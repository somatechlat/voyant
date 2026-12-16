# Databricks platform core — deep vendor study (non-AI half)

*Deepening pass 2026-12-16 · subagent study for the Voyant RDP. Extends
`docs/design/research/leading-systems-benchmark.md` §2.1/§2.1a (28-page study + live-site refresh,
same day) without repeating it: where §2.1a already recorded a product-page claim, this file adds
**console-surface mechanics** — named UI controls, human vs automation lanes, approval gates,
versioning/undo semantics — plus screenshot evidence. Honesty markers: `[verified]` = fetched/read
today; `[verified-screenshot]` = screenshot downloaded and viewed by this agent; `[unverified]` =
not confirmed this session. Quoted UI strings are from Databricks docs/screenshots (their words).*

---

## Coverage log (every URL fetched 2026-12-16; method · result)

Method legend: `W` = webfetch tool · `C` = Code Mode HTTP fetch of raw HTML · `S` = websearch.
404s are logged deliberately (proof of probing; docs URL tree is client-rendered so paths were
probed from the sitemap). Product pages not re-listed were read in §2.1a the same day (28 pages).

| # | URL | Method · result |
|---|---|---|
| 1 | databricks.com/product/unity-catalog | W 200 — governance pillar pages, feature tiles |
| 2 | databricks.com/product/databricks-sql | W 200 — page titled "LAKEHOUSE" (warehousing) |
| 3 | databricks.com/product/lakeflow | W 404 (product surface sold under data-engineering) |
| 4 | docs.databricks.com/en/workspace/index.html | C 200 |
| 5 | docs.databricks.com/en/workspace/workspace.html | C 404 (moved) |
| 6 | docs.databricks.com/en/notebooks/index.html | C 200 |
| 7 | docs.databricks.com/en/repos/index.html | C 200 (Git folders) |
| 8 | docs.databricks.com/en/sql/index.html | C 200 |
| 9 | docs.databricks.com/en/lakeflow/index.html | C 404 (docs live under jobs/ · ldp/ · ingestion/) |
| 10 | docs.databricks.com/en/delta-sharing/index.html | C 200 (content = "What is OpenSharing?") |
| 11 | docs.databricks.com/en/clean-rooms/index.html | C 200 |
| 12 | docs.databricks.com/en/admin/index.html | C 200 |
| 13 | docs.databricks.com/en/data/index.html | C 200 (Catalog Explorer) |
| 14 | docs.databricks.com/en/monitoring/index.html | C 404 |
| 15 | docs.databricks.com/en/lakebase/index.html | C 404 (docs live under oltp/) |
| 16 | docs.databricks.com/en/dev-tools/index.html | C 200 |
| 17 | docs.databricks.com/en/sql/user/sql-editor/index.html | C 200 (+ screenshot) |
| 18 | docs.databricks.com/en/sql/admin/warehouse-management.html | C 404 |
| 19 | docs.databricks.com/en/dashboards/index.html | C 200 |
| 20 | docs.databricks.com/en/jobs/index.html | C 200 (+ screenshot) |
| 21 | docs.databricks.com/en/admin/account-settings.html | C 200 (account console) |
| 22 | docs.databricks.com/en/admin/system-tables/index.html | C 200 |
| 23 | docs.databricks.com/en/workspace/workspace-browser.html | C 200 (+ 4 screenshots) |
| 24 | docs.databricks.com/en/workspace/navigate.html | C 404 |
| 25 | docs.databricks.com/en/compute/sql-warehouse/index.html | C 200 |
| 26 | docs.databricks.com/en/compute/sql-warehouse/create.html | C 200 (+ 2 screenshots) |
| 27 | docs.databricks.com/en/pipelines/index.html | C 404 |
| 28 | docs.databricks.com/en/data-governance/unity-catalog/data-lineage.html | C 200 (+ 4 screenshots) |
| 29 | docs.databricks.com/en/data-quality-monitoring/index.html | C 200 |
| 30 | docs.databricks.com/en/dev-tools/cli/index.html | C 200 |
| 31 | docs.databricks.com/en/marketplace/index.html | C 200 (+ screenshot) |
| 32 | docs.databricks.com/en/admin/budgets/index.html | C 404 |
| 33 | docs.databricks.com/sitemap.xml | C 200 — 6,798 URLs; used to map every surface tree |
| 34 | docs.databricks.com/en/delta-sharing/create-share.html | C 200 (= opensharing create-share) |
| 35 | docs.databricks.com/en/delta-sharing/share-data.html | C 404 |
| 36 | docs.databricks.com/en/clean-rooms/create.html | C 404 |
| 37 | docs.databricks.com/en/clean-rooms/use-clean-rooms.html | C 404 |
| 38 | docs.databricks.com/en/clean-rooms/collaborator.html | C 404 |
| 39 | docs.databricks.com/en/dashboards/create-dashboard.html | C 404 |
| 40 | docs.databricks.com/en/dashboards/author.html | C 404 |
| 41 | docs.databricks.com/en/data/objects.html | C 404 |
| 42 | docs.databricks.com/en/data/find-data.html | C 404 |
| 43 | docs.databricks.com/en/admin/budgets.html | C 404 |
| 44 | docs.databricks.com/en/admin/account-settings/budgets.html | C 200 (+ 2 screenshots) |
| 45 | docs.databricks.com/en/notebooks/develop.html | C 404 |
| 46 | docs.databricks.com/en/jobs/create-job.html | C 404 |
| 47 | docs.databricks.com/en/pipelines/concepts.html | C 404 |
| 48 | docs.databricks.com/en/workspace/navigate-workspace.html | C 200 (+ screenshot) |
| 49 | docs.databricks.com/en/catalog-explorer/ | C 200 |
| 50 | docs.databricks.com/en/notebooks/notebook-ui.html | C 200 (+ 2 screenshots) |
| 51 | docs.databricks.com/en/jobs/configure-job.html | C 200 |
| 52 | docs.databricks.com/en/dashboards/tutorials/create-dashboard.html | C 200 (+ 4 screenshots) |
| 53 | docs.databricks.com/en/clean-rooms/create-clean-room.html | C 200 (+ 3 screenshots) |
| 54 | docs.databricks.com/en/opensharing/create-share.html | C 200 |
| 55 | docs.databricks.com/en/opensharing/create-recipient-token.html | C 200 |
| 56 | docs.databricks.com/en/marketplace/get-started-consumer.html | C 200 |
| 57 | docs.databricks.com/en/marketplace/create-listing.html | C 200 |
| 58 | docs.databricks.com/en/oltp/instances/ | C 200 (Lakebase Provisioned) |
| 59 | docs.databricks.com/en/jobs/monitor.html | C 200 (+ 8 screenshots) |
| 60 | docs.databricks.com/en/ldp/concepts/spark-declarative-pipelines.html | C 200 |
| 61 | docs.databricks.com/en/admin/workspace/ | C 200 (create workspace) |
| 62 | docs.databricks.com/en/opensharing/manage-share.html | C 200 |
| 63 | docs.databricks.com/en/dashboards/share/schedule-subscribe.html | C 200 |
| 64 | docs.databricks.com/en/notebooks/notebook-version-history.html | C 200 |
| 65 | docs.databricks.com/en/jobs/repair-job-failures.html | C 200 |
| 66 | docs.databricks.com/en/admin/account-settings/usage.html | C 200 |
| 67 | docs.databricks.com/en/oltp/projects/branches.html | C 200 |
| 68 | docs.databricks.com/en/ingestion/lakeflow-connect/ | C 200 |
| 69 | docs.databricks.com/en/workspace/ai-features.html | C 404 |
| 70 | docs.databricks.com/en/admin/usage/budget-policies.html | C 200 |
| 71 | S: "Databricks workspace UI walkthrough tutorial screenshot 2026…" | S — sources read (below) |

**Internet sources read (S #71):** youtube.com/watch?v=ORMH3pQG8yM (Databricks official Unity
Catalog walkthrough — chapters/description only; video **not** watched: visual claims from it are
`[unverified]`) · docs get-started-user grant-privileges tutorial (in results) ·
pearlinnovations.co.nz lesson-7 (third-party Azure Databricks UI walkthrough — sidebar table
corroborates docs) · grasp.study course page (third-party Data Explorer walkthrough) ·
certsafari.com Catalog Explorer lesson (third-party; tab-by-tab console table, "Docs as of 31 Oct
2026") · datatechbridge-projects.github.io field guide (third-party workspace tour).

---

## Screenshot evidence (18 images downloaded from docs.databricks.com asset CDN and VIEWED)

Source page URLs are in the coverage log; image URLs are on docs.databricks.com
`/aws/en/assets/images/<name>-<hash>.png` (hash elided). Local study copies:
`/private/var/folders/.../T/opencode/dbx/v3f_NN.png`.

| Local | Screenshot (docs image alt text) | What the view shows |
|---|---|---|
| v3f_01 | SQL editor with numbered callouts | Query tab bar, Run all, compute picker, parameter widgets, result grid, status bar |
| v3f_02 | Example job in the UI with 4 tasks and a daily trigger | Job DAG canvas + task form + Job details pane + Schedules & Triggers |
| v3f_03 | Jobs list view with callouts | Workflows list: filters, tabs, Recent runs strip, row play/kebab |
| v3f_04 | Jobs graph view | Run Graph/Timeline/List tabs, per-task status cards, Insights link |
| v3f_05 | Unified runs list | Full workspace chrome: sidebar, runs chart, Top 5 error codes, runs table |
| v3f_06 | Tree view of the workspace browser side panel | Tree view toggle, folder tree, editor tabs, notebook menu bar |
| v3f_07 | Ask Genie on the workspace homepage | "Ask anything…" box: Ask / Search / Code chips + "Ask Genie" |
| v3f_08 | Default SQL warehouse config | "New SQL warehouse" dialog: size w/ DBU price, auto stop, scaling, Type radios |
| v3f_09 | SQL warehouse drop-down menu | Compute picker: Connected/Recent/Active, Postgres entries, "Customize your default warehouse…" |
| v3f_10 | Lineage overview | Lineage canvas: table nodes w/ column lists, Consumers node, MV nodes |
| v3f_11 | Lineage graph | Graph + "Lineage details" side panel: Source/Target, All-assets filter, activity table |
| v3f_12 | Full menu column lineage | Column-level lineage: selected revenue columns, transform chips, Show all columns |
| v3f_13 | Marketplace home page | Hero, search + filter dropdowns, Featured providers, Models cards |
| v3f_14 | Create a clean room | Form: name, Region, immutable collaborator sharing identifiers |
| v3f_15 | A published dashboard | Published dash: status dropdown, freshness, Schedule, Share, filter bar, widgets |
| v3f_16 | Configuration panel for a visualization | Widget panel: Title/Description, Dataset, Filter fields, axes, Color, Labels toggle |
| v3f_17 | Budget details | Budget page: KPI row, threshold lines on chart, Exhausted status, alert recipients |
| v3f_18 | Notebook menu | Notebook header, View menu open: Notebook layout > Centered layout Active / Full width |

---

## 1. Workspace shell & navigation (Platform/Workspace)

- **Capabilities** `[verified]` (docs/en/workspace/*): one workspace UI for notebooks, files, Git
  folders, queries, dashboards, jobs, tables; homepage with **Suggested / Favorited / Popular /
  Mosaic AI / What's new** sections; full-page object search (⌘+P per screenshot); workspace
  switcher; Discover page with business **domains** grouping tables, dashboards, Genie Agents;
  Genie One — a reduced console for business users (single entry: dashboards, data questions, apps).
- **Human lane (named controls)** `[verified-screenshot]` (v3f_05/06/07): top bar = home icon,
  workspace switcher, central **search bar**, environment chips, download icon, apps grid, avatar;
  left sidebar = **+ New**, Workspace, Recents, Catalog, Jobs & Pipelines, Compute, Discover
  (Beta), Marketplace, then product groups **SQL** (SQL Editor, Queries, Dashboards, Genie
  Spaces, Alerts, Query History, SQL Warehouses), **Data Engineering** (Runs, Data Ingestion),
  **AI/ML** (Playground, Agents, AI Gateway, Experiments, Features, Models, Serving); lock icon
  marks items lacking entitlement. **+ New** menu creates notebooks, queries, repos, dashboards,
  alerts, jobs, pipelines, experiments, models, serving endpoints + compute + file-upload tables.
  Homepage NL box: **Ask / Search / Code** chips and "Ask Genie" (v3f_07). Settings menu:
  Preferences tab (workspace language, theme), Developer settings.
- **Agent/automation lane**: everything addressable via Workspace API + Databricks CLI + web
  terminal in-workspace `[verified]` (docs/en/workspace/navigate-workspace, dev-tools/cli);
  Genie Code pane opens from the top bar; workspace objects have IDs retrievable programmatically
  ("Get identifiers for workspace objects") `[verified]`.
- **Approval/HITL**: none at the shell — access is entitlement + RBAC gated (lock icon). Honest
  statement: Databricks is RBAC-not-HITL here; there is no approve-before-execute console flow.
- **Versioning/undo**: objects are individually versioned (notebook version history, query
  history, dashboard drafts — see §3/§6/§9); shell itself has no undo.
- **Evidence**: v3f_05, v3f_06, v3f_07.

## 2. Notebooks (screen 32)

- **Capabilities** `[verified]` (docs/en/notebooks/index): multi-language (Python, SQL, Scala, R)
  cells with IntelliSense, real-time coauthoring, comments, automatic versioning, built-in
  visualizations, dashboards built from notebook results, ipywidgets, report mode, interactive
  debugger, unit testing (Python unit testing features), package cells, notebook tags.
- **Human lane** `[verified-screenshot]` (v3f_06/18): menu bar **File Edit View Run Help** +
  language dropdown (Python ▾) + star favorite + "Last edit was 2 hours ago" + "Provide
  feedback"; **View** menu: Notebook layout > Centered layout `Active` / Full width, Cell layout,
  Workspace theme, Editor theme, Side panel, Web Terminal; editor settings via username >
  Settings > Developer (font size, "Focus single notebooks and files" tab behavior); cell run
  controls; light-mode toggle per output.
- **Agent/automation lane** `[verified]`: **Data Science Agent** — "orchestrate multi-step
  workflows from a single prompt… build an entire notebook for tasks like EDA, forecasting, and
  machine learning from scratch"; Genie Code code-help/debug inline; notebooks runnable by Jobs
  (notebook task), import/export (source, HTML, DBC, IPYNB), Git folders version control.
- **Approval/HITL**: none — agent-generated notebook code runs when the user runs it; no
  mandatory review gate. Comments/collaboration are advisory.
- **Versioning/undo** `[verified]` (docs notebook-version-history): version history side panel;
  versions can get descriptions, be **restored ("Restore this version" > "Confirm")**, deleted,
  or history cleared. Restore = classic revert (contrast Voyant undo-by-new-receipt).
- **Evidence**: v3f_06, v3f_18.

## 3. SQL editor & queries (screen 03)

- **Capabilities** `[verified]` (docs/en/sql/user/sql-editor): write/refine queries against SQL
  warehouses, browse catalogs/schemas, autocomplete + Genie Code, single/multi-statement runs,
  real-time co-editing, share, visualize/filter/download results, parameter widgets, custom SQL
  auto-formatting, command palette, code comments, version history, legacy query ID export.
- **Human lane** `[verified-screenshot]` (v3f_01): tab bar with per-query tabs + split-pane;
  toolbar: workspace file browser icon, **Run all (1000)** split button, run duration chip
  ("2 minutes ago (<1s)"), **compute picker** ("main. …"), kebab, Edit-mode pill, warehouse
  status dot, export icon, schedule icon, comments icon, share icon, version-history icon;
  code area with line numbers; **parameter widgets** (start_date / end_date with gear + drag
  handles, "Add parameter"); results **Table** tab + viz tabs (+), search, filter, expand,
  export, close; status bar: download, "1,000 rows", "0.178s runtime", **"See performance (1)"**,
  **"Checked for improvements"**, "Refreshed at …".
- **Agent/automation lane** `[verified]`: Genie Code side pane ("Run code generated by Genie Code
  from the side pane"); query saved objects over REST API; legacy query IDs for integrations;
  SQL statement execution API `[verified]` (docs/sql index "Reference" + CLI wrapping REST).
- **Approval/HITL**: none. "Checked for improvements" is advisory AI review, not a gate.
- **Versioning/undo** `[verified]`: "Review version history: Review recent changes to your query"
  (SQL editor orientation); history review exists; no receipts-style immutable ledger.
- **Evidence**: v3f_01.

## 4. SQL Warehouses & compute (screen 20)

- **Capabilities** `[verified]` (docs/en/compute/sql-warehouse/*): serverless (recommended), Pro,
  Classic types; sizing (X-Small … 2X-Large) priced in DBU/h; autoscaling min/max clusters;
  auto stop after N minutes inactivity; 24h cluster recycling (new cluster takes new queries,
  old drains before termination); Preview vs Standard channels; BI connectivity (Power BI,
  Tableau via Databricks Connect); "Starter Warehouse" auto-created.
- **Human lane** `[verified-screenshot]` (v3f_08): **New SQL warehouse** dialog — Name, Cluster
  size dropdown with "80 DBU / h", Auto stop toggle + minutes field, Scaling Min/Max with DBU
  cost hint, Type radios (Serverless / Pro / Classic), **Advanced options** collapse, Cancel /
  Create. (v3f_09): compute picker drop-down — **Connected** (green dot, Size/Type rows),
  **Recent resources**, **Active resources** (incl. **Postgres** entries with "CU 2" = Lakebase
  compute units), "More…", and "Customize your default warehouse…" (user-level default).
  Sidebar **SQL Warehouses** list: start icon per row.
- **Agent/automation lane** `[verified]`: REST API, CLI, drivers to configure warehouses;
  Terraform; serverless usage policies attach cost-attribution tags to serverless activity
  (workspace admin settings > Compute > Serverless usage policies > Manage > Create).
- **Approval/HITL**: admin/privilege gated only; no deploy approval. Recycling can forcefully
  terminate long-running old clusters (documented warning) — destructive op without HITL.
- **Versioning/undo**: channel choice (Preview vs standard) is the only staging control; no
  config version history `[unverified]` beyond audit logs.
- **Evidence**: v3f_08, v3f_09.

## 5. Lakeflow Jobs / Workflows (screens 19, 02)

- **Capabilities** `[verified]` (docs/en/jobs/*): job = DAG of tasks (notebook, pipeline, Python
  script, SQL, dbt, AI functions, alert task, …); visual authoring with **if/else and for-each
  control flow**; triggers: time/cron, **file arrival**, job completion, model update
  ("Table Update Triggers" family per §2.1); parameters (job/task), task values, run-if
  conditions, retries, notifications (email/Slack/webhooks), metric thresholds, Git source
  control per job, run-now, repair failed runs, backfill, continuous runs, concurrent-run
  limits, disabled tasks, large jobs, serverless jobs.
- **Human lane** `[verified-screenshot]` (v3f_02): job page tabs **Runs | Tasks**; DAG canvas
  with task cards (hover toolbar: play, clone, comment, delete), **+ Add task**, zoom/fit
  controls; task form: Task name, Type dropdown, source dropdown with link icon, "Trigger a full
  refresh on the pipeline" checkbox, **Depends on**, **Notifications +Add**, **Retries +Add**,
  **Metric thresholds +Add**, Cancel / Save task; right **Job details** pane: Job ID + copy,
  Creator, **Run as** (pencil = run-as edit), Description, **Lineage** ("No lineage information
  for this job"), **Performance optimized** toggle, **Schedules & Triggers** ("Every day, next
  run at Dec 18, 2025, 06:41 AM" + **Edit trigger / Pause / Delete**), Job parameters, Compute
  ("Serverless" chip + **Swap**). List view (v3f_03): Workflows header, tabs **Jobs & pipelines |
  Job runs**, filters **All/Jobs/Pipelines · Owned by me/Accessible by me · Favorites · Tags ▾ ·
  Run as ▾**, **Create** split button; table: Name (star), Type, Tags chips, Run as, Trigger
  ("Paused – Sch…"), **Recent runs** (5 status dots), row **play** + **kebab**; column-settings
  icon. Run views (v3f_04/05): **Graph | Timeline | List** tabs; per-task cards (green/red top
  border, duration, "5 scheduled" fan-out, type+path); Runs tab: status chart (Failed/Skipped/
  Succeeded), **Top 5 error codes** bar list, runs table (Start time, Name, Type, Run as,
  **Launched: By scheduler**, Duration, Status incl. Queued, Error code, Run parameters).
- **Agent/automation lane** `[verified]`: Jobs API + CLI (`databricks jobs`) + Terraform +
  Databricks bundles (IaC); kebab > **Switch to code version (YAML)** — job-as-code in-UI;
  system tables `system.lakeflow` (jobs, jobs-cost) + `system.pipeline-events` for queryable run
  telemetry; "agent-operated orchestration" (ZeroOps) claimed on product side §2.1a.
- **Approval/HITL**: none — Run now executes immediately; run-as changes are privilege-gated
  edits, not approvals. Notifications are FYI, not acks.
- **Versioning/undo** `[verified]`: YAML code-version view + Git-backed job settings; **repair**
  semantics (rerun failed/successful tasks from a point) instead of undo; task edits have no
  documented snapshot-restore `[unverified]`.
- **Evidence**: v3f_02, v3f_03, v3f_04, v3f_05.

## 6. Lakeflow Connect & Declarative Pipelines (screen 05)

- **Capabilities** `[verified]` (docs/en/ingestion/lakeflow-connect/, en/ldp/…): managed
  connectors by source type — **Database (CDC)** (MySQL/PostgreSQL/SQL Server), **SaaS**
  (Salesforce, HubSpot, Jira, Workday, + long tail: sitemap lists dozens of per-connector pages),
  **File** (Google Drive, SharePoint), **Query-based**, **Streaming** (Kafka, RabbitMQ),
  Community + custom; managed connectors produce Unity-Catalog-governed ingestion pipelines on
  serverless compute with incremental reads; SaaS/file connector = connection + ingestion
  pipeline + destination tables. Spark Declarative Pipelines: agents declare target data states,
  compiler dry runs, Expectations (per §2.1a), materialized views + streaming tables.
- **Human lane**: sidebar **Data Ingestion** entry (v3f_05); pipeline tasks inside Jobs UI
  (v3f_02 task Type = Pipeline); "Trigger a full refresh on the pipeline" checkbox `[verified]`.
  Detailed connector-wizard controls not screenshotted this session `[unverified]`.
- **Agent/automation lane** `[verified]`: "Ingest with SQL and Spark APIs" for custom control;
  pipelines REST/CLI (`databricks pipelines`), Terraform; `system.pipeline-events` system table.
- **Approval/HITL**: none documented; pipeline create/update runs on schedule without approval.
- **Versioning/undo**: declarative specs + full-refresh trigger; table history via Delta
  (see §8). No receipts-style undo `[verified]` (absence).
- **Evidence**: v3f_02 (pipeline task), v3f_05 (Data Ingestion nav).

## 7. Dashboards (screen 11)

- **Capabilities** `[verified]` (docs/en/dashboards/*): AI/BI dashboards — datasets (tables/views/
  custom SQL), visualization library (bar, scatter, maps, tables, text/image widgets, custom
  visualizations), global/page/widget filters + cross-filtering + drill-through, custom
  calculations & level-of-detail expressions, dashboard settings (theme/colors/fonts/locale),
  publish with **shared vs individual data permissions**, share to anyone in the account,
  **Schedule** + **Subscribe** (email/Slack/Teams snapshots), embed (iframe basic + external),
  Genie Agents published with dashboards, import/export files, Git version control, **Declarative
  Automation Bundles** (IaC), REST dashboard CRUD API, scheduled updates via Lakeflow Jobs,
  audit usage via system tables, dataset caching/materialization, dashboard limits.
- **Human lane** `[verified-screenshot]` (v3f_15/16): published view — "Send feedback", star,
  **● Published ▾** status dropdown, "↻ 3h ago" freshness + kebab, **Schedule** button, **Share**
  button, filter bar (dropdown filters + Date range From→To with calendar); per-widget **kebab**;
  "Render more data" button; authoring — Data tab + **Add SQL dataset** + Run, **Add a
  visualization** on canvas, Visualization dropdown, viz config panel: Widget (Title/Description
  checkboxes), Dataset dropdown, **Hide filters** link, Filter fields **+**, X axis **+**, Y
  axis **+**, Color swatch **+**, Tooltip **+**, **Labels** toggle, Annotation **+** (v3f_16).
  Schedule dialog `[verified]`: cron checkbox ("Show cron syntax" — Quartz), Advanced settings
  (snapshot filters, Name, SQL warehouse picker), refresh-only vs subscribe modes.
- **Agent/automation lane** `[verified]`: AI-assisted authoring (viz creation); dashboard CRUD
  REST API; bundles; `dashboard-agent` (docs page exists `[verified]` in sitemap; detail
  `[unverified]`); schedule/subscriptions automated; export/import across workspaces.
- **Approval/HITL**: publish is a state change by an editor — no reviewer flow; permissions are
  the gate (shared vs individual data permissions).
- **Versioning/undo** `[verified]`: draft → published states ("Collaborate on drafts"), Git
  integration for dashboards, export/import files; no per-edit undo documented `[unverified]`.
- **Evidence**: v3f_15, v3f_16.

## 8. Catalog Explorer + Unity Catalog governance (screens 09, 04)

- **Capabilities** `[verified]` (docs/en/catalog-explorer/, en/data/*, product/unity-catalog):
  one catalog for data + models + agents + MCPs; three-level namespace catalog.schema.table;
  Catalog Explorer: browse, sample data, table/model details, entity-relationship diagram,
  create catalogs/shares, manage external locations, ownership transfer, grant/revoke on all
  objects; fine-grained grants + tags + **automated classification** (product page: "attributes,
  tags and automated classification"), ABAC, row/column restrictions on shared views;
  federates Snowflake/BigQuery/Glue, Iceberg REST Catalog (§2.1a); quality monitoring + trust
  signals ("Agentic quality monitoring"); Managed Tables auto-optimization.
- **Human lane** `[verified]` + third-party corroboration: sidebar **Catalog**; object pages with
  tabs **Overview · Columns · Sample Data · Details · Permissions · History · Lineage** (tab list
  `[verified]` via CertSafari walkthrough + docs SQL-equivalents; direct screenshot `[unverified]`);
  **Permissions** tab: **Grant** button, "Grant on" dialog (users/groups + privileges), Revoke;
  Certified badges; **Insights** tab (usage/popularity); Discover page + domains; Governance Hub
  **Data** page shows % healthy tables for admins (data-quality page).
- **Agent/automation lane** `[verified]`: SQL GRANT/REVOKE/DESCRIBE equivalents for every tab;
  unity-catalog CLI + Workspace API + Terraform; lineage queryable via `system.lineage`;
  "Get lineage using Genie Code"; system views row-filter by permission (`_by_principal`).
- **Approval/HITL**: grant/revoke = immediate privileged actions; ownership transfer = owner
  action. RBAC-not-HITL, stated honestly. AI-drafted comments with human save-review exists in
  product marketing ("save only the accurate") per §2 table — gate detail `[unverified]` here.
- **Versioning/undo** `[verified]`: **History** tab = Delta change history (DESCRIBE HISTORY
  equivalence); governed-tags history tables in system catalog (`system.governed-tags`);
  grant changes are audit-logged but not undoable-by-receipt.
- **Evidence**: v3f_10/11/12 (lineage half of Catalog Explorer); text-verified for tabs.

## 9. Lineage (screen 09)

- **Capabilities** `[verified]` (docs data-lineage): automatic column-level lineage across all
  workspaces on the metastore; captures tables, views, columns, ML model versions, file paths,
  **model services + external model providers with inference tables**, external assets
  (Salesforce, MySQL upstream; Tableau, Power BI downstream — auto-recorded from Power BI
  connections); temp-table passthrough stitched; impact analysis before change; requires UC
  registration + DataFrame/SQL interfaces; viewing needs BROWSE on parent catalog; retention
  documented; `system.lineage` for queries.
- **Human lane** `[verified-screenshot]` (v3f_10/11/12): lineage canvas — node cards per asset
  with type label (Table / Materialized view), schema path, owner, **Search columns…**, column
  list with type icons, per-node kebab + expand **+** on edges, transform chips on edges;
  **Consumers** summary node ("Assets that read data"); right **Lineage details** panel: Source /
  Target rows, **All assets ▾** dropdown, **"Only this workspace"** checkbox, activity table
  (Name / Last activity) with pagination; column lineage: pick a column ("revenue" highlighted),
  **Show all columns** per node, edges converge through transform chips to the target column.
- **Agent/automation lane** `[verified]`: lineage via Genie Code; SQL over system tables;
  REST lineage API (docs "Get lineage" family) `[verified]`; UC open-source API surface.
- **Approval/HITL**: none — lineage is observational (this is the "impact before change" affordance).
- **Versioning/undo**: lineage is point-in-time history of dependencies (retention-limited);
  no undo semantics.
- **Evidence**: v3f_10, v3f_11, v3f_12.

## 10. Data quality monitoring (screen 22)

- **Capabilities** `[verified]` (docs/en/data-quality-monitoring): one-click **anomaly detection**
  — monitors all tables in a schema via intelligent scanning (prioritizes important tables,
  skips low-impact); **freshness** (per-table commit-history model predicts next commit; late
  commit → stale) and **completeness** (expected rows/24h) monitors; data profiling summary
  stats; inference-table monitoring for AI apps/models/endpoints; health roll-up (% healthy
  tables) in **Governance Hub > Data** page for account/metastore admins; cost notes; quality
  signals surfaced "wherever teams and AI agents work"; `system.data-quality-monitoring` +
  `system.table-metrics-history` system tables.
- **Human lane**: Catalog object quality surfaces + Governance Hub health view (console detail
  `[unverified]` — no screenshot this session); enable anomaly detection "with one click" `[verified]`.
- **Agent/automation lane** `[verified]`: monitors queryable via system tables; quality signals
  consumable by agents (product: "real-time trust signals"); REST enablement `[unverified]` detail.
- **Approval/HITL**: monitoring is passive; remediation is left to pipelines/jobs (no ack flow).
- **Versioning/undo**: monitor history retained in system tables (per-table models evolve).
- **Evidence**: text `[verified]`; screenshots `[unverified]` for this surface.

## 11. OpenSharing / Delta Sharing (screen 21)

- **Capabilities** `[verified]` (docs/en/delta-sharing/index = OpenSharing docs): open protocol
  (Linux Foundation per §2.1a) — shares, providers, recipients; share tables, views, volumes,
  **models, agent skills, notebooks**; row/column-restricted shared views; streaming shares;
  parameter-based dynamic partition sharing; Databricks-to-Databricks vs Databricks-to-Open
  (bearer-token credential file) vs OpenSharing-by-email; **SecureConnect** for firewalled
  storage; global distribution; egress management; recipient access revocation (FAQ "Can
  providers revoke recipient access?" `[verified]` as documented topic); audit logs;
  zero-account consumption ("No Databricks account or license is required to consume" §2.1a).
- **Human lane** `[verified]`: Catalog Explorer is the console — Catalog pane **gear icon >
  OpenSharing**, or Quick access > **OpenSharing >**; tabs **Shared by me / Shared with me**;
  **New recipient** button; recipient **Overview** tab with edit (pencil) on Recipient
  properties; grant flow "Manage access… (for providers)". Three parallel task lanes documented:
  **Catalog Explorer | SQL | CLI** for every operation.
- **Agent/automation lane** `[verified]`: SQL (`SHOW GRANTS ON SHARE`, CREATE SHARE privilege
  model), Unity Catalog CLI (`databricks shares/recipients`), REST; CREATE SHARE / USE/READ
  privileges must be **kept** for the asset to stay shared (continuous privilege coupling).
- **Approval/HITL**: metastore-admin or CREATE SHARE / CREATE RECIPIENT privileges gate sharing;
  revocation exists. No approve-each-share workflow — RBAC-not-HITL (honest).
- **Versioning/undo**: revoke-recipient is the undo primitive (access ends, data not recalled);
  share content changes are live; audit logs + `system.sharing`-class telemetry `[unverified]`
  (marketplace/clean-rooms system tables verified; sharing-specific `[unverified]`).
- **Evidence**: text `[verified]` (create-share diagrams v3f images not downloaded: 2 diagrams,
  seen as alt text only — descriptions `[unverified]` visually).

## 12. Marketplace + Partner Connect (screen 21, 06f)

- **Capabilities** `[verified]` (docs/en/marketplace/*): open exchange for datasets, Databricks
  apps, notebooks, ML models, Unity Catalog agent skills, Genie-for-Industries context engines,
  **MCP servers**; tabular catalogs + volumes; listings free/paid; **personalized listings**
  requiring provider approval; private exchange; provider policies; SecureConnect for firewalled
  sources; Universal Commit Drawdown program; **Partner Connect** — trial accounts with
  technology partners, provisions Databricks resources on the user's behalf; consumer install
  = Unity Catalog privileges (USE MARKETPLACE ASSETS default-on; or CREATE CATALOG + USE
  PROVIDER); `system.marketplace` system table.
- **Human lane** `[verified-screenshot]` (v3f_13): "Databricks Marketplace powered by Delta
  Sharing" header, **Learn ▾ | My requests**, hero + **Browse free products / Suggest a product**,
  filter row (**Search for products**, **Product ▾**, **Provider ▾**, **Category ▾**,
  **Model task ▾**, **Free** checkbox, **Private exchange** checkbox), Featured providers cards
  + "View all providers >", Models cards (provider, Free badge, title, description, View all).
  Provider lane `[verified]`: sidebar **Marketplace** > **Provider console** button >
  **Listings** tab > **Create listing**; Marketplace admin role required.
- **Agent/automation lane** `[verified]`: listings manageable via APIs `[unverified detail]`;
  consumption is plain UC grants — automatable; "Open notebook in new tab / Open in Databricks"
  starter-notebook affordance on listings (v3f alt + docs text).
- **Approval/HITL**: **real gate** — personalized listings: "Listings that require you to approve
  a consumer request… after any business agreements are complete and you've approved the
  consumer's request" `[verified]`. This is Databricks' clearest commercial HITL flow.
- **Versioning/undo**: listing edits/updates exist (manage-listings); fulfillment creates shares
  later; revoke = share/recipient revocation (§11).
- **Evidence**: v3f_13.

## 13. Clean Rooms (screen 31)

- **Capabilities** `[verified]` (docs/en/clean-rooms/*): multi-party compute where raw data is
  never exposed; central clean room in chosen cloud/region; **no-trust environment** with
  additional safeguards; notebooks, JAR tasks, **clean-room Genie agent**, packaged clean rooms,
  **output tables**; resource quotas; retention ("How long a clean room keeps data"); billing;
  `system.clean-rooms` system table ("How are actions recorded?" = recorded actions/audit).
- **Human lane** `[verified-screenshot]` (v3f_14): **Create clean room** form — General (Clean
  Room name*, Region* "the cloud and region for your secure central clean room" dropdown with
  cloud logo), **Collaborator details** ("Collaborators cannot be modified after the clean room
  is created") — **Clean Room sharing identifier*** fields with trash icon + **+ Add
  collaborator**; flow `[verified]`: Catalog > **Clean Rooms >** button > **Create Clean Room**;
  **Clean room type** radio: **"Approval-based Clean Room (default): All collaborators review
  and approve analyses before they can run"** vs alternative; network access policy type select;
  "+ Add notebooks" to attach.
- **Agent/automation lane** `[verified]`: clean-room Genie agent (NL analysis inside the room);
  notebook/JAR tasks; CLI/SQL lanes `[unverified detail]`; audit via system table.
- **Approval/HITL**: **the strongest HITL gate in the platform** — approval-based rooms make
  every analysis run subject to collaborator review/approval (default!). Destructive constraint:
  collaborators immutable after creation (fix by create-new). `[verified]`
- **Versioning/undo**: none inside a room; output tables are the persistent artifacts; data
  retention windows apply.
- **Evidence**: v3f_14.

## 14. Lakebase (Postgres OLTP) (screen 23)

- **Capabilities** `[verified]` (docs/en/oltp/* + §2.1a): managed Postgres ("scales automatically
  and branches like code"); **database branches** — production root branch default; child
  branches (staging, per-developer) fully isolated incl. roles/databases/GRANTs; **branch
  reset** (refresh child from parent, no seeding scripts); projects + instances (Lakebase
  Provisioned); computes & endpoints; connection strings/pooling; psql/pgAdmin/pgHero/DBeaver
  guides; autoscaling; active-queries view; API usage; Terraform; pgvector/search/text projects;
  PostgREST API + RLS and scale-to-zero per §2.1a product page; Lakebase appears in the workspace
  compute picker as **Postgres** resources sized in **CU** (v3f_09).
- **Human lane** `[verified-screenshot]` (v3f_09 compute picker Postgres rows); console detail
  pages `[unverified]` visually.
- **Agent/automation lane** `[verified]`: CLI, Terraform, SQL/psql, PostgREST; `system.lakebase`
  system table; "agent branches" marketed (§2.1a).
- **Approval/HITL**: none — branch create/reset are immediate; isolation is the safety model.
- **Versioning/undo** `[verified]`: branch hierarchy + reset-from-parent = the undo/refresh
  primitive; child changes never touch parent (forward isolation).
- **Evidence**: v3f_09 (picker), text `[verified]` for branching.

## 15. System Tables (screens 03/15)

- **Capabilities** `[verified]` (docs/en/admin/system-tables): Databricks-hosted analytical store
  of account operational data in the **system catalog** — audit, billing, cost, jobs, jobs-cost,
  warehouses, warehouse-events, query-history, lineage, pipeline-events, marketplace,
  **clean-rooms**, **lakebase**, governed-tags, data-classification, data-quality-monitoring,
  alerts + alert-evaluation-history, assistant, mlflow, model-serving-cost, network,
  pricing, replication, predictive-optimization, telemetry, workspaces, zerobus-ingest,
  information_schema. **System views** (`<schema>_by_principal.<table>`) return only rows the
  caller has permission on — every account user gets them by default. Streaming reads supported
  on some tables (incremental). Retention configurable **30–3,650 days** in account console or
  Account Settings API. Guardrail banner: "highly discourages you from moving this data outside
  the platform". Queryable with DBR 19+ on ABAC-capable compute. Catalog Explorer location
  documented.
- **Human lane** `[verified]`: account console retention config; SQL querying in editor; Catalog
  Explorer browse of system catalog.
- **Agent/automation lane** `[verified]`: pure SQL surface over platform telemetry = the
  automation observability plane (custom queries through system tables); streaming ingest of
  telemetry; API for retention.
- **Approval/HITL**: access is UC grants (USE CATALOG/USE SCHEMA/SELECT) — admin-granted.
- **Versioning/undo**: retention windows define history depth; alert-evaluation-history is
  append-only SCD-style — closest Databricks analogue to a receipts ledger (but queryable
  analytics, not an immutable action ledger with undo-by-new-receipt).
- **Evidence**: text `[verified]` (rich page, no console screenshots).

## 16. Budgets & cost management (screen 12)

- **Capabilities** `[verified]` (docs admin/account-settings/budgets + usage + budget-policies):
  account budgets with **monthly threshold** + **multiple alert thresholds** (e.g. 900k/1M/1.1M
  each with email recipients); spend tracked vs budget with cumulative MTD KPIs; status pills
  (Exhausted); scope by **workspaces** and **tags**; per-user spend breakdown (Unity Gateway
  budgets); budget permissions page; **serverless usage policies** = tag-based cost attribution
  (workspace admin settings > Compute > Serverless usage policies > Manage > Create; tags land in
  billing records → attribute to budgets; Manager permission for non-admins; "Usable in current
  workspace" filter); **Usage dashboards** in account console (importable dashboard with cost
  forecasting + object-level drill-down v2.0 Preview, requires USE SCHEMA on system schemas);
  usage-detail tags; serverless quotas.
- **Human lane** `[verified-screenshot]` (v3f_17): budget page — breadcrumb **Usage › Budgets ›**,
  title, "Spend is in list price, pre-credits, incl. add-ons" note, **Edit budget** button; KPI
  row (Cumulative spend MTD + % of budget, Remaining to spend, Budget threshold monthly +
  info); daily bar chart with colored **Alert threshold** lines + legend ($1,100,000 alert …
  $900,000 alert); right rail: **Status ⊘ Exhausted**, **Workspaces: ALL**, **Tags: ALL**,
  **Monthly thresholds and alerts** rows with envelope icon + recipient email chips.
- **Agent/automation lane** `[verified]`: Account Settings API (retention, budgets family),
  usage policy management via admin settings (API `[unverified]`), system.billing/cost tables
  for programmatic chargeback.
- **Approval/HITL**: budgets alert by email — **detection, not enforcement**. No documented
  fail-closed budget block at dispatch (Voyant 12 gap stands per §2.1: "enforcement = fail-closed
  spec"). Serverless quotas exist as the hard cap plane.
- **Versioning/undo**: budget edits are live; usage records immutable in billing system tables.
- **Evidence**: v3f_17.

## 17. Account Console & workspace admin (screens 12/16)

- **Capabilities** `[verified]` (docs admin/*): account console for account admins — workspaces
  (create/update/delete incl. UC workspaces, serverless workspaces, Terraform), identity
  (users/groups, SCIM, automatic identity management w/ account-access denylist, workspace-local
  groups), account settings (nickname, account ID in avatar dropdown, account switcher,
  language settings, email prefs), **audit log delivery**, notification destinations, custom
  URL, legacy features, workspace settings (appearance, base environment, default access mode,
  deletion vectors, email, enforce-user-isolation, manage-previews, notebooks/DBFS toggles,
  restrict-workspace-admins, settings API, storage, usage-analytics-tools), budget policies,
  usage icon. **Account owner** role: can't be removed except via Databricks support
  (ownership transfer = support-mediated `[verified]`).
- **Human lane** `[verified]`: Settings icon sidebar > Account settings tab; avatar dropdown >
  Switch account / Account ID; workspace: username top-bar > Settings (Preferences, Developer,
  Compute).
- **Agent/automation lane** `[verified]`: Account API + Workspace API + Settings API + Terraform
  (workspace create automation), CLI; audit logs delivery to storage.
- **Approval/HITL**: admin RBAC everywhere; the only support-mediated step is account-owner
  transfer. Workspace delete = privileged destructive op, no approval workflow `[verified]`.
- **Versioning/undo**: settings API history via audit logs; no config rollback primitive
  `[unverified]`.
- **Evidence**: text `[verified]` (no console screenshots captured).

## 18. Databricks CLI · Git folders · CI (screens 32/19/02)

- **Capabilities** `[verified]` (docs en/dev-tools/cli, en/repos): CLI wraps the REST API
  (`databricks clusters get …` ↔ curl example on page); GA ≥1.0.0; open-source repo
  (databricks/cli on GitHub); runs inside workspace via **web terminal**; **Git folders** =
  visual Git client + API (ex-"Repos"): clone, branches, commit, merge-conflict resolution, Git
  CLI commands in-workspace, supported asset types (notebooks + files), credentials/network
  config, private Git via proxy or **Serverless Private Git**, service-principal automation,
  Terraform, CI/CD best practices, workspace-level enable/disable via API, List-Repos-API
  migration path.
- **Human lane** `[verified-screenshot]`: v3f_06 workspace browser shows Git-folder objects in
  the tree; v3f_18 **Web Terminal** item in notebook View menu (greyed when unavailable).
- **Agent/automation lane** `[verified]`: this is Databricks' automation backbone — CLI + REST +
  Terraform + **Databricks bundles** (Declarative Automation Bundles = IaC for jobs/dashboards/
  pipelines/shares per docs slugs `dev-tools/bundles/*`), service principals as non-human
  principals, CI/CD with Git folders.
- **Approval/HITL**: none; CI/CD push = deploy (jobs/dashboards/shares programmatically).
- **Versioning/undo** `[verified]`: Git is the version plane for code artifacts; merges/branch
  protection delegated to the Git provider.
- **Evidence**: v3f_06, v3f_18.

## 19. Agent surfaces cross-cutting (the automation lane in one view)

- **Genie Code** (workspace AI coding assistant; docs brand today — legacy "Databricks Assistant"
  rename `[unverified]`): side pane in SQL editor ("Run code generated by Genie Code from the
  side pane") `[verified]`, top-bar launcher `[verified]`, notebook code help/debug `[verified]`,
  **Data Science Agent** builds whole notebooks from one prompt `[verified]`, lineage Q&A
  ("Get lineage using Genie Code") `[verified]`, pipeline build help in starter journey
  (`getting-started/.../genie-code` slug `[verified]`). Homepage modes: **Ask** (routes to Genie
  spaces) / **Search** / **Code** (v3f_07) `[verified-screenshot]`.
- **Genie One**: business-user console (dashboards + NL questions + apps) `[verified]`.
- **Governance of agents**: Unity Catalog catalogues "models, agents and MCP servers"; MCP
  servers are marketplace assets; Unity Gateway plane (§2.1a). Codegen trust: "AI features trust
  and safety" doc exists `[verified]`; content `[unverified]`.
- **HITL posture overall**: AI writes, human runs/saves/publishes; the platform adds review only
  where multi-party trust demands it (clean-room analysis approval, marketplace request
  approval). Everything else = RBAC + audit, explicitly not approval workflows.

---

## Versioning/undo semantics — platform roll-up

| Plane | Mechanism | Undo primitive | Verified |
|---|---|---|---|
| Notebooks | version history panel | restore snapshot (Confirm) | yes |
| Queries | version history ("Review recent changes") | review/restore `[unverified]` restore btn | partial |
| Dashboards | drafts → publish, Git, export/import | re-publish / revert via Git | yes |
| Jobs | YAML code version, Git per job, repair-rerun | repair = rerun-from-point, not undo | yes |
| Tables | Delta History tab (DESCRIBE HISTORY), time travel `[unverified]` | restore/version-ask queries | partial |
| Lakebase | branch hierarchy + branch reset | reset child from parent | yes |
| Sharing | recipient revocation | revoke access (data not recalled) | yes |
| Platform ops | audit logs + system tables (30–3,650d retention) | none — append-only | yes |

*None of these is a forward-only receipts ledger with undo-by-new-receipt. Databricks undoes by
restoring snapshots (notebooks), reverting code (Git), or re-running (jobs) — the honest Voyant
exceed (15-receipts) stands.*

---

## Voyant screen deltas (what the RFP must match vs what we exceed)

| Voyant screen | Databricks does better — RFP must match | Voyant exceeds / where | No equivalent in Voyant |
|---|---|---|---|
| 02 sources-jobs | Lakeflow Connect managed connectors: CDC + SaaS + file + streaming, one **Data Ingestion** console, incremental pipelines on serverless (sitemap shows dozens of per-source connectors) | dual-drive (VOY-UIUX-D-01): agent-mutating ops human-approved; receipts per job mutation | — |
| 03 sql-search | SQL editor maturity: tabs, parameter widgets, result-grid tooling, "See performance" + "Checked for improvements" hints, real-time co-edit | system tables parity via receipts ledger (15) once queryable; REJECT-SELF for agent queries | legacy-ID/API-compat export affordance (their "Copy legacy query ID") |
| 05 pipelines-versioning | Declarative Pipelines: declare-target-state authoring, compiler dry runs, Expectations, pipeline-events telemetry | undo-by-new-receipt vs their snapshot-restore; checks (05) with human ack | CDC managed ingestion (spec in 02) |
| 10 streaming-alerting | alert-evaluation-history system table (delivery status per evaluation) | single-inbox dedup + HITL ack semantics | — |
| 11 workspaces-dashboards | schedules + subscribe (email/Slack/Teams snapshots), shared-cache materialization, embedding SDK, dashboard CRUD API + bundles | widget alerts → 10 topics (still our gap per §2.1 — close it); AI drafts human-curated | external embed lane (iframe/SDK) |
| 19 workflows-scheduler | **the maturity bar**: file-arrival + completion + model-update triggers, repair-rerun, YAML job-as-code in-UI, run-as, metric thresholds, Top-5 error-code analytics | receipts on every dispatch; deploy as human-only gate | — |
| 20 compute-runtime | serverless warehouses w/ per-second billing, auto-stop, user default-warehouse picker, recycling guarantees, Postgres/CU in one compute picker | budget fail-closed at dispatch (12 spec must ship) | — |
| 21 data-sharing-marketplace | OpenSharing zero-account consumption, provider console, personalized-listing approval, Partner Connect provisioning, SecureConnect | receipt-governed export + DSR/sovereignty clocks; install = grant request (06f) is our design | open-protocol interop (Linux-Foundation-style) = decision row |
| 22 monitoring-data-quality | one-click anomaly detection (freshness/completeness per-table models), schema-wide intelligent scan, Governance Hub health % | checks + drift monitors (05/10) with human ack; quality signals tied to receipts | inference-table monitoring for model endpoints |
| 23 databases | Lakebase branches + reset, roles isolated per branch, Postgres-standard tooling (psql/pgAdmin/DBeaver), CU sizing in shared picker | 23 spec: persistent agent-state + OLTP under receipts | branch-like-code data model |
| 31 clean-rooms | **approval-based clean rooms are default** (collaborator review before any analysis runs); immutable collaborators; output tables; resource quotas; clean-rooms audit system table | 31 spec: raw rows never leave; release human-only; DSR deletion semantics | — (their HITL here must be matched, not exceeded) |
| 32 notebooks | coauthoring, version-history restore UX, web terminal in-workspace, Data Science Agent building full notebooks | agent-drafted notebook diffs human-approved (dual-drive); receipts of runs | ipywidgets/report-mode breadth |
| 09 governance/lineage | column-level lineage incl. model services + external assets (Power BI auto-recorded), impact-before-change, ABAC + auto-classification, `_by_principal` permission-filtered system views | AEGIS fail-closed DENY terminal; human review of AI-drafted comments ("save only the accurate" is their offer, our law) | ER-diagram view (entity-relationship) |
| 12 admin-settings | multi-threshold budget alerts, per-user spend, tag-based serverless usage policies, account-console Usage dashboard import | token-spend ledger spec; fail-closed enforcement | support-mediated account-owner transfer (we should not copy) |
| 15 receipts-ledger | system tables as queryable telemetry (audit/billing/lineage/…) with 30–3,650d retention + streaming reads | forward-only receipts + undo-by-new-receipt + REJECT-SELF — theirs is analytics, not a ledger of actions | `_by_principal` filtered views pattern = adopt for receipts |
| 06f data apps | Marketplace/Partner Connect ecosystem distribution | install = grant request under AEGIS | — |
| 14 approvals-inbox | (nothing) | every feature dual-drive; their platform has approval only in clean rooms + listings | their absence is our differentiator |

**Top-10 deltas summary** (for the RFP): (1) job triggers/repair/YAML-as-code (19) must match;
(2) managed CDC/SaaS ingestion breadth (02/05); (3) SQL editor polish + perf hints (03);
(4) dashboard schedule/subscribe/embed + shared cache (11); (5) column-level lineage incl.
external assets + `_by_principal` views (09/15); (6) one-click anomaly detection freshness/
completeness models (22); (7) budget multi-threshold + tag-attribution policies (12) — but keep
our fail-closed enforcement; (8) Lakebase branch/reset data model (23); (9) clean-room
approval-based runs as default HITL (31 — match); (10) OpenSharing zero-account consumption vs
our receipt export = the standing decision row (21).

**Where Voyant exceeds (unchanged, now with console-level confirmation):** pre-activation eval
gate (CRUCIBLE) — no Databricks equivalent found on any surface; REJECT-SELF self-approval ban —
no equivalent; forward-only receipts + undo-by-new-receipt vs snapshot-restore; human-only
release/stealth lanes; statutory DSR clocks. Framing per §2.1a stands: the fight is on the
agent-governance layer (Unity Gateway-class cost/guardrail control + runtime agent monitoring =
24 spec).
