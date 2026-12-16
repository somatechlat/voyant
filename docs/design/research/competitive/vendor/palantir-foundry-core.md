# Palantir Foundry core — deep vendor study (live web, 2026-12-16)

Deepening study, not a repeat. The benchmark of record is `docs/design/08-PALANTIR-BENCHMARK.md` (product map, top-20 must-clone list, gaps register) and the four `docs/design/research/palantir-grounding-*.md` verified tables. This file adds only new evidence: UI screenshots **viewed and described**, surfaces not previously covered (Insight, Fusion, Quiver card index, Audit Explorer UI, granular-policy design guidance, export semantics, Marketplace storefront, observability/streaming metrics, DevCon 4–5 launches), and third-party walkthroughs. Where a fact was already verified in prior research it is referenced in one line at most.

Method note (honesty): palantir.com marketing pages return empty bodies via webfetch (Next.js/Contentful); they were fetched with `curl` and the `__NEXT_DATA__` JSON parsed for copy and image URLs. Docs pages were fetched with `curl` and text-extracted (webfetch-equivalent content). Screenshot pipeline: docs page → image URL → `curl -sL` download → **read tool to view and describe**. 20 screenshots were viewed and described in the writing context (18 official + 2 third-party); ~10 more were viewed earlier in-session but their pixel detail did not survive into the writing context, so they are cited as evidence with `[not re-verified]` and never described. Anything not confirmed by a fetched page or a viewed screenshot is marked `[unverified]`.

## Coverage log (every URL, one line each, grouped by surface)

**Product marketing** (all curl + `__NEXT_DATA__` parse; webfetch returned empty)
- https://www.palantir.com/platforms/foundry/ — hero + subnav copy (webfetch empty, curl parse).
- https://www.palantir.com/platforms/foundry/foundry-ontology/ — product page copy + images.
- https://www.palantir.com/offerings/palantir-for-builders/ — product page copy + images.
- https://www.palantir.com/platforms/foundry/data-integration/ — product page copy + images.
- https://www.palantir.com/platforms/foundry/data-integration/pipeline-builder/ — product page copy + images.
- https://www.palantir.com/platforms/foundry/marketplace/ — product page copy + images.
- https://www.palantir.com/offerings/data-integration — soft-404 (generic shell, size 436258).
- https://www.palantir.com/platforms/foundry/foundry-for-developers — soft-404 (generic shell).

**Training**
- https://learn.palantir.com — webfetch; full course catalog and track structure.

**Docs IA crawl** (curl; capability-section overviews enumerated, ~120 namespaces incl. insight, fusion, pilot, solution-designer, workflow-builder, automate/autopilot, superrepo, linter, cipher, data-lifetime, sensitive-data-scanner, code-scanning, classification-based-access-controls, devops-release-management, foundry-devops, marketplace, sql-warehousing)
- docs/foundry capability overviews × 9 + analytics + getting-started/application-reference — curl text-extract; individual section URLs not retained separately in this log `[grouped]`.

**Docs pages (30)** — all curl + text extract + image inventory (files `d_*.html`, `t_*.txt`)
- /docs/foundry/data-integration/branching — branching workflow for pipeline code.
- /docs/foundry/transforms-r/overview — R transforms (resolves prior `[unverified]`).
- /docs/foundry/object-set-views/overview — 404 stub (URL wrong; real page not located `[unverified]`).
- /docs/foundry/action-types/action-log — action log semantics.
- /docs/foundry/quiver/overview — Quiver home.
- /docs/foundry/quiver/cards-index — 180+ documented card types.
- /docs/foundry/contour/overview — Contour home.
- /docs/foundry/contour/boards-overview — boards/toolbar.
- /docs/foundry/workshop/embedding-workshop-modules-overview — embedding.
- /docs/foundry/workshop/overview — Workshop modules.
- /docs/foundry/slate/applications-create — Slate app creation.
- /docs/foundry/code-workbook/workbooks-overview — workbook model.
- /docs/foundry/code-repositories/overview — code repos.
- /docs/foundry/code-repositories/unit-tests — tests in repos.
- /docs/foundry/code-repositories/custom-ci — custom CI.
- /docs/foundry/devops/core-concepts — DevOps/Marketplace core concepts.
- /docs/foundry/devops-release-management/overview — environment separation.
- /docs/foundry/security/classification-based-access-controls — classification.
- /docs/foundry/platform-security-management/manage-granular-policies — row-level policies.
- /docs/foundry/security/audit-explorer-overview — Audit Explorer.
- /docs/foundry/security/audit-log-categories — audit categories.
- /docs/foundry/monitoring-views/core-concepts — monitoring views.
- /docs/foundry/health-checks/notifications — health notifications.
- /docs/foundry/data-lineage/explore-lineage — lineage exploration.
- /docs/foundry/data-connection/export-overview — export overview.
- /docs/foundry/data-connection/export-tasks — export tasks.
- /docs/foundry/analytics-connectivity/excel — Excel connector.
- /docs/foundry/fusion/overview — Fusion spreadsheet app.
- /docs/foundry/insight/overview — Insight analysis.
- /docs/foundry/pipeline-builder/overview — Pipeline Builder.

**websearch-derived pages** (extracted from search results; snippets/summaries, not full fetches unless noted)
- /docs/foundry/code-workbook/overview + /code-workbook/workbooks-overview + /code-workbook/code-products-comparison — legacy workbook panes and repos-vs-workspaces-vs-workbook table.
- /docs/foundry/analytics/overview + /analytics/types-of-analysis — analytics IA.
- /docs/foundry/workshop-widgets/object-view — Object View widget config options (candidate replacement for the missing object-set-views page).
- /docs/foundry/announcements/2023-01 — Pipeline Builder custom functions; Foundry Streaming launch.
- /docs/foundry/announcements/2025-11 — Machinery widget; Workflow Builder renamed Workflow Lineage; Ontology/AIP tracing + log export.
- /docs/foundry/workflow-builder — beta automation builder: trigger → nodes → live run monitoring.
- https://www.palantir.com/devcon4/ — DevCon 4 launches: AIP Agents + Ontology-MCP, Workflow Builder, Eaton process-orchestration case.
- https://www.palantir.com/devcon-archive/ — DevCon talk index.
- https://readray.ai/en/notes/palantir-ontology-20251119/launch-ontology-driven-agents-devcon-2 — DevCon 2 transcript: AIP Threads, agent builder, agent versioning/evaluation, ontology-context mode.
- https://podwise.ai/episodes/3435361 + /3435346 — AIPCon 6 keynote summaries.
- https://podwise.ai/episodes/6744621 — DevCon 4 Workflow Builder launch summary.
- https://ziptieai.com/3c.1_pal_foundry/ — third-party Foundry walkthrough (curl full text + 2 screenshots downloaded and viewed).
- https://www.youtube.com/watch?v=8PhkaELbbyg — DevCon 2 AT&T AIP Logic talk transcript (via websearch extract).
- https://zolotube.com/watch?v=wql_XPHbFkI — third-party RAG workflow with Pipeline Builder + AIP Logic (chapter list extract).
- https://investors.palantir.com/files/Palantir%20-%20Q4%202025%20Investor%20Presentation.pdf — Q4 2025 launch list (snippet only, PDF not fetched).
- https://www.usetranscribe.io/yt/_b2qsKz_Ifk/advanced-ontology-devcon5 — DevCon 5 Advanced Ontology transcript (snippet).

**Screenshots** (30 downloaded under `/docs/resources/foundry/...`; 18 viewed + described below; 12 cited `[not re-verified]`)
- quiver-overview, contour-overview, workshop-module, insight-analysis, pb-workflow-graph, code-repos-transforms, audit-explore, audit-detail, class-project, exports-full, health-notif-settings, lineage-code, workbook-panes, marketplace-store, branching-example, slate-create, obs-metrics, release-flowchart — viewed and described.
- contour-toolbar, pb-pipe-overview, class-example, lineage-expand, exports-overview, health-issues, workbook-graph, excel-import, ontology-header, obs-logsearch, marketplace-apps, export-task-config — downloaded; viewed earlier in session only `[not re-verified]`.
- Third-party: https://ziptieai.com/assets/pal-demo-1-01.png and /assets/D1/D1_318.png — downloaded and viewed.

---

## Data integration — datasets, transforms, branching, streaming

**What it does.** Batch datasets with typed transforms (Python, R — `transforms-r` namespace confirms R transforms, resolving the prior `[unverified]`), streaming ingestion ("Foundry Streaming" launched 2023-01), and git-style **branching** for pipeline code: create a branch off `master`, commit changes, then "push changes out of your branch back to the main road" (branching docs). Prior research verified dataset-branch merge does not exist in the same form as code merge; this study keeps that split.

**Human lane (control names as shown).** Branching page shows a labeled flow diagram (viewed): mainline arrow with round icons `CREATE A BRANCH` → three commit nodes bracketed `CREATE COMMITS` → `CREATE PULL REQUEST` → `REVIEW CODE` (speech-bubble icon) → `MERGE CODE`. Dataset pages show branch chips (`master` with fork icon), build dates, row/column counts.

**Agent lane.** Transforms are API-addressable; Automate reacts to dataset updates; Pipeline Builder and code repos both compile down to the same dataset graph. Streaming metrics feed the observability UI (below).

**Approval/HITL.** Pull-request review is the human gate for code changes to pipelines (diagram above). Data-level write approval `[unverified]`.

**Versioning/undo.** Branch + commit + merge for code; per-build snapshots for data (exports rely on "when Foundry dataset has a SNAPSHOT" semantics, seen in export config).

**Evidence.** `.../docs/resources/foundry/data-integration/branching-example.png` (viewed: the CREATE A BRANCH → CREATE COMMITS → CREATE PULL REQUEST → REVIEW CODE → MERGE CODE flow diagram); `.../health-checks/issues.png` `[not re-verified]`.

## Pipeline Builder

**What it does.** Low/no-code pipeline authoring on a graph canvas: datasets in, transform/join/filter boards, dataset out. Custom functions (announcements 2023-01) let a set of boards become reusable "first-class transforms", created via a `Custom functions` button on the graph view. Third-party DevCon transcript: an "LLM node" inside the pipeline takes media references and returns structured output; `skip Computing rows` processes only new rows.

**Human lane (viewed: workflow-graph screenshot).** Top bar: `File` `Settings` `Help`, presence count, `Batch` chip; center tabs `Edit | Proposals | History`; right: undo/redo, branch selector `Main ▾`, `Save` (green), `Deploy ▾`, sliders icon, history counter. Toolbar: `Tools` `Select` `Remove` `Layout`, `Add datasets`, `(x) Parameters`, `Transform`, `Edit`. Graph nodes show dataset name + column count (e.g. `flight_alerts_raw 9 columns`), join nodes show `Left dataset` / `Right dataset` ports and a `Dataset` output; selected node gets a floating icon toolbar. Bottom `Data preview` panel: node selector, `Search 11 columns…`, column list with type icons, typed data grid.

**Agent lane.** `Proposals` tab is an explicit AI-proposed-changes lane on the graph (review before apply) `[UI label verified; behavior details unverified]`. LLM nodes with structured outputs; custom functions callable elsewhere.

**Approval/HITL.** Proposals + `Deploy ▾` behind branch state = human review before production delivery.

**Versioning/undo.** `Main ▾` branch selector, `Save`, `History` tab, undo/redo pair in top bar.

**Evidence.** `.../docs/resources/foundry/pipeline-builder/workflow-graph@2x.png` (viewed: full graph canvas with Input/Transform/Output regions and data preview); `.../pipe-overview@2x.png` `[not re-verified]`.

## Code Repositories, tests, CI/CD

**What it does.** Full git repositories inside Foundry for transform code, with branches, pull requests, unit tests (`code-repositories/unit-tests`) and custom CI (`code-repositories/custom-ci`). The Code Products Comparison page contrasts Code Repositories vs Code Workspaces vs Code Workbook.

**Human lane (viewed: code-repos-transforms screenshot).** Repo `flight-control-system-repo`; tabs `Code | Branches | Pull Requests (0) | More ▾`; right: `Explore lineage`, `Clone ▾`, merge icon, status chips (0 pending, 10 passed, 6 failed checks), `Share`. Branch bar: `master` with lock/unlock + `Stop` `Test` `Commit` `Build` `Propose changes` `…`. Editor: file tree (`transforms-python` → `conda_recipe`, `src/myproject/datasets/{clean,enriched,processed}`), multi-tab code editor with breakpoints in the gutter. Bottom docked `my_compute_function` panel: `INPUTS` list of datasets each pinned `master | Full dataset` with edit/gear; tabs `Input | Output | Debugger` each holding a typed data grid (`Showing 2,694 rows | 12 columns | Search columns…`). Status bar: `Foundry Explorer | Problems | Debugger | Preview | Tests | File Changes | Build | Docs | SQL`.

**Agent lane.** `Propose changes` + PR checks give agents a reviewable contribution path; `Explore lineage` links code to data; tests and custom CI gate merges.

**Approval/HITL.** PR review (`REVIEW CODE` flow) and check results (10 passed / 6 failed chips) before merge.

**Versioning/undo.** Branch/PR/commit model; build history per repo; dataset inputs pinned to branch + build ("master | Full dataset").

**Evidence.** `.../docs/resources/foundry/code-repositories/code-repos-transforms.png` (viewed: IDE with tree, editor, debug I/O grids and check chips).

## Code Workbook (legacy) and language transforms

**What it does.** Code Workbook [Legacy] is a notebook-like canvas: a contents pane of transforms ("paths"), a graph view of the workbook, global code, and a console. Comparison table (websearch extract): repos = multi-file git projects, workspaces = hosted dev environments `[unverified detail]`, workbooks = single-file interactive paths. R transforms confirmed (`transforms-r/overview`; R tab seen in workbook).

**Human lane (viewed: workbook-panes screenshot).** Three panes: `Contents` (with `Edit saved datasets`) | center `Paths | Graph` toggle | right `Console | Global Code`. Contents lists `Python global code`, `R global code`, `titanic_dataset as titanic_dataset`, an `unnamed` code item; `Workbook Inputs` + `Add workbook input`. Center toolbar: `New transform ▾`, `Import dataset`, `Manual entry`, `Delete`, `Pan / Select`, `Layout`, `Colors`. Global Code has `Python | R` language tabs. This R tab is direct visual evidence of dual-language support.

**Agent lane.** Workbooks are exploratory; productionization moves to repos. Functions from workbooks callable by AIP agents (Ontology functions).

**Approval/HITL.** None in workbook lane; publishing moves code under repo review.

**Versioning/undo.** Saved datasets editable (`Edit saved datasets`); per-workbook history `[unverified]`.

**Evidence.** `.../docs/resources/foundry/code-workbook/workbooks-interface-with-panes.png` (viewed: three-pane layout with Python|R global code tabs); `workbooks-graph.png` `[not re-verified]`.

## Ontology — object types, Object Views, Action Types, Functions

**What it does.** The Ontology is the semantic layer: object types, links, properties, action types (write-back with permissions and logging), functions (AIP Logic etc.), and views over object sets. The prior grounding docs hold the verified tables; new evidence here is UI and DevCon-level product news.

**Human lane.** Object View widget (workshop-widgets/object-view, websearch extract): builder picks input object set, full vs panel form factor, standard vs configured object view, header visibility, variable mapping, tab behavior. The old object-set-views URL is dead (404 stub); whether a distinct "Object Set Views" product page exists is `[unverified]`.

**Agent lane (new since prior research).** DevCon 4: **Ontology-MCP** connects external agents to the Ontology "with unified data, tools, and security"; **AIP Agents** embed into custom applications. DevCon 2 transcript: agent builder with tools ("query your ontology… run actions… run any function"), robust agent versioning + evaluation, and an ontology-context mode that keeps agents current as documents/data sync in.

**Approval/HITL.** Action Types carry validation and are logged to the Action Log (below); formal approval steps inside actions `[unverified]` — Voyant's explicit approvals lane (14-approvals-inbox, VOY-UIUX-F-14-01) is a documented differentiator.

**Versioning/undo.** Agent versioning + evaluation (DevCon 2); action log as undo/audit trail of writes.

**Evidence.** `.../docs/resources/foundry/ontology/ontology-overview-header.png` `[not re-verified]`; DevCon transcripts as linked in the coverage log.

## Quiver

**What it does.** Card-based exploratory analysis on a canvas: every transformation is a named card with a typed variable id, cards compose into a dependency graph, and results feed dashboards. The card index documents **180+ card types** (`quiver/cards-index`).

**Human lane (viewed: quiver-overview screenshot — the densest UI evidence in this study).** Breadcrumb `Quiver › Overview Analysis` with star; `File` `Help`; right: undo/redo/history, `Save`, `Share`. Left rail: layers, variables, functions, monitor, apps, settings. `ANALYSIS CONTENTS` tree: canvases with items each carrying a `$ID` chip (`$SG Filtered Tea Batches`, `$SJ Bar plot…`, `$SAR Transform table` with children, `$SV Time Series Chart`, `$SAK Time series search`); `Parameters` section (typed params like `Caffeine lower bound`, `Window size (hours)`, `Date/time range parameter`); `Not in canvas` section. Canvas toolbar: `AIP Generate`, `ADD DATA`, `Objects`, `Time Series`, `Manual Entry`, `ADD CARD`, `Search cards`, and a `Canvas | Graph` toggle. Cards: a filter card with `Keep … objects that match … all filters` dropdowns and `Where [Caffeine] [123 is (numerical)]` builder rows referencing parameter chips; a `Transform table` card with inline sparkline/scatter cells and a `Transformations` sub-panel (`Table from object set +8`, `Join to linked objects +3`, `Add Transformation`); categorical chart card with `Select all objects for drill down`; number cards (`Min caffeine`, `Max caffeine`); a heat-grid card. Right config panel for `$SAK`: tabs `Data | Display | Code | Events`, `SEARCH TYPE` `Threshold | Bounded | Formula`, condition rows bound to series and parameter chips (`Use variable input`, `Inclusive | Exclusive`), `Min/Max Condition Durations`, **`Automations`** section, `DEPENDENCIES` with `View dependencies in graph`.

**Agent lane.** `AIP Generate` turns natural language into cards; the per-card `Automations` section makes any analysis an operational trigger; `Code` tab exposes the card as code.

**Approval/HITL.** None visible in analysis lane.

**Versioning/undo.** Doc-level `Save` + history icon; card graph recomputes; `Undo zoom` tooltip seen on chart (view-level undo).

**Evidence.** `.../docs/resources/foundry/quiver/quiver-overview.png` (viewed: full analysis doc as described above).

## Contour

**What it does.** Board/dashboard builder over datasets with **parameters** shared across filters and expressions.

**Human lane (viewed: contour-overview screenshot).** Board `Example Taxi Dashboard` with `Dashboard` and `Editing mode ▾` toggles, `Share`. Left `Parameters` panel: "Use parameters in filters and expressions… by typing `$'". `Create parameter`; parameters `$rate_code`, `$test_vendorid` with search inputs; `Cancel | Apply`. Center: dataset tab strip + `Show table` toggle; source card with path, `master` branch chip, date, `1,461,897 rows • 18 columns`, `Change`; then vertical cards `FILTER` ("Keep rows where [tpep_pickup_datetime] is between (inclusive) …"), a second `FILTER` using a parameter chip `#$rate_code`, and `TABLE` with `Add to dashboard`, "Previewing 1,000 rows, 18 of 18 columns", typed grid with draggable column headers.

**Agent lane.** Parameters make boards scriptable; exports/dashboards consumable via API `[unverified]`.

**Approval/HITL.** `Apply`/`Cancel` on parameter changes is a soft gate for view state only.

**Versioning/undo.** `Editing mode` vs `Dashboard` mode; undo/redo + refresh icons; dataset build pinning (source card shows branch + date).

**Evidence.** `.../docs/resources/foundry/contour/overview.png` (viewed); `boards-toolbar-overview.png` `[not re-verified]`.

## Insight

**What it does.** New-to-this-research point-and-click Ontology analysis: each step (object set → filter → link → transform → visualization) is a card in a visible path with live counts.

**Human lane (viewed: insight-analysis screenshot).** `New Insight` with `Unsaved` chip, `Save as`; tab bar of open analyses. Left path: `NYC Airbnbs → 48,895`, `Filter → 5,666` (`WHERE Neighbourhood Group is Queens`, `Add a filter`), `Visualization → 5,666` with a histogram and `Minimum`/`Maximum` inputs; step toolbar `AIP | Filter | Link | Transform ▾`. Center: `Table | Charts | Map` tabs, `Actions ▾`, `Select template`, `Search 19/19 properties`; object rows with cube icons and green id chips.

**Agent lane.** `AIP` button inside the step toolbar: LLM assistance sits at the same level as Filter/Link/Transform.

**Approval/HITL.** None; analysis is ad hoc until shared.

**Versioning/undo.** `Unsaved` / `Save as` semantics; multi-tab analyses.

**Evidence.** `.../docs/resources/foundry/insight/insight-analysis.png` (viewed).

## Workshop

**What it does.** Operational app builder over the Ontology: modules composed of widgets (tables, filters, object views, charts, actions), embeddable elsewhere.

**Human lane (viewed: workshop-module screenshot).** App `Flight Alert Inbox` with `Edit` (builder-mode entry). Three zones: `Filters` (status list `Open 230 / Escalated 1 / Resolved 69`; checkbox facets `URGENCY (3)` and `ALERT TYPE (2/6)` with counts and mini bars; `DATE OF ALERT` histogram with brush and date-range inputs; `Add filter`), a `Table` (columns Title, Date Of Alert, Alert Type, Urgency with colored Low/Medium/High pills, Action Required, Status / Action Taken, airport codes), and an `Object View` panel (tabs `Overview | Properties | Alert Details`; `Properties` card; `Links` card with linked Flight/Airport objects) with action buttons `De-Escalate` and `Escalate Alert` at top. Third-party screenshots confirm the pattern: facet panel → object table → object card with action `Button` and property rows (ziptieai D1).

**Agent lane.** Action buttons are Action Types (write-back + Action Log). AIP Agents can embed into Workshop apps (DevCon 4). Machinery widget (2025-11) monitors process graphs inside modules.

**Approval/HITL.** Escalate/De-Escalate buttons are human decision points on objects; deeper approval chains `[unverified]`.

**Versioning/undo.** `Edit` vs run mode; module versioning `[unverified]`; object writes recorded in Action Log.

**Evidence.** `.../docs/resources/foundry/workshop/overview-object-apps-workshop-module.png` (viewed); ziptieai `D1_318.png` + `pal-demo-1-01.png` (viewed, third-party).

## Slate

**What it does.** External/public application builder.

**Human lane (viewed: slate-create screenshot).** `CREATE NEW APPLICATION` modal: two choice cards — `Integrated application` ("Integrated with the Foundry ecosystem and published to Foundry users") vs `Public application` ("Locked-down from the Foundry ecosystem and published to the web", selected with check); fields `Location` (avatar dropdown), `Title`, `Permalink` (help tooltip); `Cancel | Create`.

**Agent lane.** Public apps expose Foundry content outside the platform; API surface `[unverified]`.

**Approval/HITL.** "Locked-down from the Foundry ecosystem" is the governance boundary for public apps (label wording as shown).

**Versioning/undo.** Permalink stability; app-level versioning `[unverified]`.

**Evidence.** `.../docs/resources/foundry/slate/public-application-creation.png` (viewed).

## Publishing & embedding

**What it does.** Workshop modules embed into other surfaces (`workshop/embedding-workshop-modules-overview`); Slate publishes to the web; Marketplace distributes products.

**Human lane.** Embedding overview page lists embed modes `[page text extracted, specific controls not re-verified]`.

**Agent lane.** Embedding + Ontology-MCP extend apps and agents beyond Foundry's shell.

**Approval/HITL.** Cross-boundary publishing (Slate public) is the gated act.

**Versioning/undo.** `[unverified]` at embed layer.

**Evidence.** docs page only this pass; screenshots `[not re-verified]`.

## Foundry Applications, Marketplace, DevOps packaging

**What it does.** Foundry DevOps + Marketplace package resources into versioned **products** (Foundry products, linked products, product groups, stores with permissions/tags, export/import) and install/upgrade them per enrollment (devops/core-concepts). Release management promotes across **environments** — dev → test → prod (release-mgmt page + diagram). DevCon 4 adds "Ontology-backed app building".

**Human lane (viewed: marketplace-store screenshot).** `Foundry Marketplace — Find and deploy products to Foundry`; tabs `Overview | Products | Installations [Drafts]`; search `All ▾ | Browse`; `Installations Overview` cards (`2 draft(s)`, `79 installation(s)`, `See all installations →`); `Recommended Products` cards typed `Data source product` vs `Use case product`, each with installation counts and `Draft` chip; `Featured Stores` (BAS Marketplace 32 products, Audio Marketplace 21, Supply Chain Offerings Store 19) — a store-within-store model. Release diagram (viewed): `Environment separation` bracket over Development/Test/Production boxes, dashed `Release management` arrows promoting Workflow 1/2/3.

**Agent lane.** Products are the packaging unit for agents' tools too; upgrades are managed installs (rollback surface `[unverified]`).

**Approval/HITL.** Promotion dev → test → prod is the human gate; installs/upgrades act per store permissions.

**Versioning/undo.** Drafts, versions, upgrades, environment promotion, `Export and import products`.

**Evidence.** `.../docs/resources/foundry/devops/marketplace-storefront.png` (viewed); `.../devops-release-management/environment-separation-flowchart.png` (viewed); `marketplace-and-devops-applications.png` `[not re-verified]`.

## Permissions & governance — classification, markings, granular policies

**What it does.** Classification-based access controls layer national/relto markings over normal permissions; granular policies implement row-level security for datasets and objects ("a set of rules and logical operators that compare user attributes, columns or properties, and values"). Docs give explicit design guidance: keep it simple, plan user attributes, plan which Markings propagate through the pipeline.

**Human lane (viewed: class-project screenshot).** Project `A Sample Project` with header classification menu showing `Project classification: MCUI//REL TO USA, GBR` and `Organizations: palantir`; right `Overview` panel with `Classification → Open` showing the same marking; per-file marking shields in the Files table (`Dataset`, `Notepad document`, `View` rows); `Project point of contact`, `Metadata` (RID with copy button, Location, Space, Tags, Portfolio, Created/Last modified by user, `Views 21`); left rail includes `Access graph` and `Project usage` outward links.

**Agent lane.** Granular policies evaluate per request, so agent/API reads get the same row-level filtering as humans.

**Approval/HITL.** Classification change is a deliberate labeled act (`Open` link beside Classification); who may reclassify `[unverified]`.

**Versioning/undo.** Markings propagate through pipelines but can be unmarked at resource creation (granular-policy design docs).

**Evidence.** `.../docs/resources/foundry/security/project-classification.png` (viewed); `classification-example.png` `[not re-verified]`.

## Auditing

**What it does.** Audit Explorer (Beta) searches the audit log by time/user/event type/category/service, groups sessions, and exposes event detail; audit categories taxonomy is documented separately.

**Human lane (viewed: audit-explore screenshot).** `Audit explorer Beta` + `Usage guidance` button. Left: source `Audit_logs_ICEBERG` with path, `Refresh … 50m ago`; `Filters`: `Time` (`Last 7 days`), `User is any of`, `Event types is any of`, `Categories includes any of` (chip `Data export`), `Service is not` (chip `foundry-sql-server`), `Add new filter`, `Reset filters`. Tabs `Search 1 | Sessions 1 | +`. Main: `Charts` (`Log frequency | Event types`), bar chart Oct 13–20; `Logs` — "Updated 25 seconds ago • 47,803 results"; table Time/Service/Event type/Categories pill/User/Preview file link. Event detail (viewed): title `Submit Audit Explorer query` with timestamp; tabs `Overview | Advanced`; `User`, `Organization`, `Producer` pill `CLIENT`, `Stack`, `Service` with version, `Result` pill `SUCCESS`; `Request` card with `TIME RANGE` and `QUERY FILTERS` chips — i.e. queries against the audit log are themselves audited.

**Agent lane.** Session grouping separates interactive from programmatic access; `Producer: CLIENT` distinguishes client actions; exports of logs possible (streaming export per 2025-11 announcements).

**Approval/HITL.** None; audit is passive recording.

**Versioning/undo.** Immutable event stream; query history implicit in events.

**Evidence.** `.../docs/resources/foundry/security/audit-explorer-explore-view.png` + `audit-explorer-log-detail-search-summary.png` (both viewed).

## Lineage

**What it does.** Data + code lineage graphs across datasets, transforms and object types; exploration page supports expand-all and code drill-down.

**Human lane (viewed: lineage-code screenshot).** Graph with branch selector `master ▾`, `Save`; toolbar `Tools Layout Undo/redo Clean Select Expand Color Find Remove Align`, `Layout by color`, `Group by color`, `Legend`, `Resource type ▾` node coloring; nodes mixing datasets (`Entities`, `All customers`, `Accounts`…) and an object type (`Customer` with person icon and link icon), selected node `Customers` with export/globe badges and chevron navigation; zoom rail; bottom tabs `Preview | History | Code | Data health | Build timeline` with "1 node selected"; code panel shows the transform source and `View in code workbook` cross-link.

**Agent lane.** `Explore lineage` from code repos; lineage underpins agent grounding ("where did this number come from").

**Approval/HITL.** None.

**Versioning/undo.** `History` and `Build timeline` per node = build-level undo investigation.

**Evidence.** `.../docs/resources/foundry/data-lineage/data-lineage-dataset-code.png` (viewed); `data-lineage-expand-all.png` `[not re-verified]`.

## Data health & monitoring

**What it does.** Three layers: (1) Monitoring Views (core concepts page) — curated monitoring surfaces; (2) Health checks with notifications per build/recipe status; (3) Observability for streaming (metrics tab) and Workflow Lineage telemetry (log search). 2025-11: tracing/logging/run history for functions, actions, automations and language models, exportable to a streaming dataset.

**Human lane (viewed: health-notif-settings + obs-metrics screenshots).** Notifications settings: `Delivery preferences` (`Email`, `Web`, `Desktop (beta)` checkboxes), `Shared with you`, `Builds` (`Succeeded:`, `Failed:` × Email/Web), `Recipes` (`Failed:`); left nav `USER SETTINGS` (Profile, Account, Notifications, Product Feedback, Tokens) and `PLATFORM SETTINGS` (Groups, **Markings**, Organizations, Resource usage, Tags, Users). Streaming metrics: `7 charts selected ▾`, `Past 4 Hours ▾`; `Metric groups` list (`Checkpoint metrics (6)`, `Performance metrics`, `Resource utilization`, `Task time`, `JVM`, `UDF`, `Static join`, `Kafka`); 2×2 chart grid (`Total Stream Lag`, `Total Throughput (Records Per Checkpoint)`, `Last Checkpoint Duration`, `Last Checkpoint Size`) each with `Show legend`, expand, remove.

**Agent lane.** Run history/trace/log views cover agents' functions, actions and model calls (2025-11); log export to streaming datasets enables custom telemetry analysis.

**Approval/HITL.** None; alerting routes to humans (notification channels above).

**Versioning/undo.** Run history window (7 days for function/action/automation runs per 2025-11); build histories.

**Evidence.** `.../docs/resources/foundry/health-checks/notification-settings.png` (viewed); `.../observability/metrics-tab.png` (viewed); `.../observability/workflow-lineage-log-search.png`, `health-checks/issues.png` `[not re-verified]`.

## Import/export & connectors

**What it does.** ~230 `available-connectors/*` docs pages; export tasks push datasets to external tables with semantic modes; Excel import for analysts.

**Human lane (viewed: exports-full screenshot).** Export config tabs `Overview | History | Configuration`; actions `Move to trash`, `Save`, `Run`. `Export mode` card with a build-to-build diagram; selected radio `Efficiently mirror dataset to external table` — "always incrementally exporting any unexported transactions from the current dataset view, and truncating the external table when the Foundry dataset is snapshotted"; mode chips `Mode: Incremental`, `Truncation: When Foundry dataset has a SNAPSHOT`, green `Recommended`; `Show more export modes`. `Configuration for JDBC` card with `Explore & autofill`; fields `Destination database`, `Destination schema`, `Destination table`.

**Agent lane.** Exports are tasks with `Run` + `History`, i.e. schedulable/API-able; connector breadth is the ingestion API surface.

**Approval/HITL.** None visible; dangerous exports presumably permission-gated `[unverified]`.

**Versioning/undo.** Mirror semantics make the external table converge on dataset snapshots; `History` tab per task.

**Evidence.** `.../docs/resources/foundry/data-connection/table-exports-full-screen.png` (viewed); `export-task-configuration.png`, `exports-overview-no-exports-created.png`, `analytics-connectivity/excel_excel_data_import.png` `[not re-verified]`.

## Agent & automation lane (AIP) — cross-cutting, new since prior research

- **Workflow Builder** (docs, Beta): "unified workspace for building, testing, and monitoring automated use cases with the Ontology. A workflow typically starts with a trigger, processes logic through node types, then runs so you can watch objects move through it live"; build with no-code blocks, fork paths, loop over objects, run functions/logic/actions; **preview on a real object and observe the exact path it takes**; run + version history; Marketplace and Global Branching support. Access controlled in Control Panel.
- **Name collision warning (2025-11 announcements):** an older "Workflow Builder" was renamed **Workflow Lineage** ("interactive workspace for visualizing, understanding, and managing application dependencies"). Two different products have shipped under the same name; RFP answers must disambiguate.
- **Ontology/AIP Observability** (2025-11): run history (caller, timestamp, duration, success/failure) for functions, actions, automations, language models; trace view per execution; log view incl. action lifecycle steps (edit calculation, Object Storage and Funnel writes, webhook calls, edited objects).
- **AIP Agents + Ontology-MCP** (DevCon 4): agents embed in custom apps; external agents connect to the Ontology "with unified data, tools, and security".
- **Provider API Proxy** (Q4 2025 investor deck, snippet): external language models in production "with automatic provenance tracking, security enforcement, and observability".
- **Automate + AIP Logic in production** (DevCon 2 AT&T transcript): object-change triggers run logic functions; prompts can be **dynamic, with scoring rules managed as Ontology objects** so operators evolve them; each run writes score + reasoning back to the Ontology for troubleshooting; bulk backfill runs ("go backwards") over historical objects; Pipeline Builder LLM nodes with `skip Computing rows` for incremental media processing. This is the strongest third-party confirmation of the agent-loop pattern: trigger → logic → ontology write-back → human-verifiable references (RAG answers hyperlink to human-verified articles).

**Approval/HITL.** The recurring pattern is review-then-ship (`Proposals`, `Propose changes`, PR review) plus optional reasoning capture for later human audit; hard approval inboxes are `[unverified]` in Foundry.

---

## Wider-internet evidence (talks, transcripts, third-party)

- DevCon 2 "Ontology-Driven Agents" (readray transcript): AIP Threads for ad-hoc analysis with drag-dropped documents; agent config with tools (query ontology, run actions, run functions), versioning + evaluation, ontology-context mode so agents track changing data.
- DevCon 4 (palantir.com/devcon4): Workflow Builder launch; AIP Agents + Ontology-MCP; Eaton case — automated review/extraction of thousands-of-pages engineering specs into native Ontology objects (process orchestration in production).
- DevCon 5 "Advanced Ontology" (transcript snippet): practitioner caution about Pipeline Builder "click next next next" — low-code sprawl is a known failure mode Foundry itself acknowledges in talks.
- AIPCon 6 keynote (podwise snippets): "operators teamed with automated AI labor against a shared Ontology".
- Third-party ziptieai.com D1 walkthrough (full text + 2 screenshots viewed): a re-built Foundry "Speedrun" demo; its Workshop app shows the canonical 3-panel pattern (filter panel feeding an object list feeding a properties card with an action `Button`); `pal-demo-1-01.png` (viewed) shows a richer orders-inbox with pie + bar charts, status pills, and an `Assign` action card — independent confirmation of the Workshop layout grammar outside Palantir's own docs.

## Voyant screen deltas

Legend: "Foundry better — RFP must match" = capability depth the RFP should answer; "Voyant ahead" = cite VOY ids; "No Voyant equivalent" = gap to plan.

| Surface | Voyant screens | Foundry better — RFP must match | Voyant ahead (VOY-*) | No Voyant equivalent (gap) |
|---|---|---|---|---|
| Data integration / branching | 02, 05, 20 | Branch-commit-review-merge loop for pipeline code; build snapshots per dataset | 05 pipelines versioning as first-class screen; VOY-UIUX-D-01 dual-drive | Dataset↔code split branching model (Foundry: no dataset merge — match this split, cite prior research) |
| Pipeline Builder | 05, 19 | Graph builder with typed node ports, in-canvas data preview, `Proposals` review tab, `Deploy ▾` | 19 workflows as scheduler+builder union | `Proposals`-style AI change-review lane on graphs |
| Code repos & CI | 05, 32 | PR checks chips, Build/Test/Commit bar, dataset-pinned debug I/O (`master | Full dataset`), bottom tool tabs (Problems/Tests/Docs/SQL) | 32 notebooks as the only code surface; D-02 LLM-agnostic | Repo/PR surface; in-editor dataset debugger |
| Code Workbook (legacy) | 32 | Paths+Graph+Console tri-pane; Global Code Python|R tabs | 32 notebooks with render hints (VOY-F-103 `[verify id]`) | — (Voyant supersedes legacy workbooks; match R + Python parity) |
| Ontology & actions | 04, 07 | Object View widget config depth; Ontology-MCP for external agents; agent versioning + evaluation | 04 ontology screen; VOY-UIUX-D-02; VOY-UIUX-AG-001 | Ontology-MCP-style external-agent bridge; agent eval harness |
| Quiver | 03, 11 | 180+ typed analysis cards, `$id` variable chips, parameter panel, per-card `Automations`, Canvas/Graph toggle, dependencies graph | 03 sql-search + 11 workspaces; VOY-UIUX-D-01 | Card-canvas analysis with automations per card |
| Contour | 11 | Board parameters (`$param`) shared across filters/expressions; editing-vs-dashboard modes | 11 workspaces-dashboards | Parameter chips in dashboards |
| Insight | 03, 11 | Step-path analysis with live counts + `AIP` button at step level | 03/11 combined | Point-and-click Ontology analysis path builder |
| Workshop | 28 | Facet panel + table + object view tri-pane with action buttons; Machinery process widget | 28 app-studio; VOY-UIUX-F-14-01 approvals | Inbox-style operational module template |
| Slate / publishing | 28, 21 | Integrated-vs-public app choice with permalink; locked-down external publishing | 28 app-studio; 21 sharing-marketplace | Explicit public-web app mode |
| Marketplace / DevOps | 21 | Versioned products, drafts, install/upgrade counts, multi-store, product groups | 21 data-sharing-marketplace | Store-within-store; managed upgrades |
| Governance / classification | 09, 13, 29 | Classification banners (MCUI//REL TO USA, GBR style) in headers + per-resource shields; granular row-level policies with design guidance; Access graph | 09 governance-lineage; VOY-UIUX-F-09-01; VOY-UIUX-F-13-05 | Markings propagation policy UI; access graph |
| Auditing | 15, 29 | Audit Explorer facets (any-of / includes / is-not), sessions tab, meta-audited queries, category pills, beta usage guidance | 15 receipts-ledger as tamper-evident ledger; VOY-UIUX-F-15-02 | Audit search UX (facets + frequency chart); log export to streaming |
| Lineage | 09 | Mixed dataset+object-type graph, node color options, per-node Preview/History/Code/Data health/Build timeline | 09; VOY-UIUX-F-09-01 | Build timeline + code-in-lineage tabs |
| Health & monitoring | 22, 10 | Notification matrix (channel × event, follow-based); streaming metric groups (JVM/UDF/Kafka); tracing/run history for functions-actions-automations-models | 22 monitoring-data-quality; VOY-UIUX-F-17-02 | Streaming-checkpoint telemetry groups; per-execution trace view |
| Import/export & connectors | 02, 21 | Export semantic modes (mirror/incremental/truncate-on-snapshot) with diagram + `Explore & autofill`; ~230 connectors | 02 sources-jobs; 21 | Export-mode semantics; JDBC autofill |
| Agents & automation | 07, 19, 24, 27 | Workflow Builder preview-on-real-object; Automate object triggers + bulk backfill; dynamic prompts as ontology objects; Provider API Proxy provenance | 07 agents-mcp-capsules; VOY-UIUX-AG-001; VOY-UIUX-D-02 | Workflow Builder live object-path debugger; provenance-tracking LLM proxy |
| Approvals / HITL | 14 | Foundry gates are review-then-ship (Proposals, PR review) `[no inbox verified]` | 14 approvals-inbox; VOY-UIUX-F-14-01 | — (Voyant ahead; RFP should assert inbox+SLA) |

## Screenshot index (viewed, with what they show)

| File (under https://www.palantir.com/docs/resources/foundry/) | Shows |
|---|---|
| quiver/quiver-overview.png | Quiver analysis doc: contents tree with `$id` chips, parameter panel, card canvas, time-series-search config with Automations + dependencies |
| contour/overview.png | Contour board: parameter panel with `$rate_code`, filter cards with parameter chips, typed data grid |
| workshop/overview-object-apps-workshop-module.png | Workshop Flight Alert Inbox: facet filters, urgency pills, Object View with Escalate/De-Escalate actions |
| insight/insight-analysis.png | Insight step path with counts, AIP/Filter/Link/Transform toolbar, object table |
| pipeline-builder/workflow-graph@2x.png | PB graph: Edit/Proposals/History tabs, Main branch, Save/Deploy, join nodes, data preview |
| code-repositories/code-repos-transforms.png | Repo IDE: file tree, editor with breakpoints, dataset-pinned debug I/O, check chips |
| security/audit-explorer-explore-view.png | Audit Explorer facets, log frequency chart, category pills, sessions tab |
| security/audit-explorer-log-detail-search-summary.png | Audit event detail: user/org/producer/service/result + request filter chips |
| security/project-classification.png | Project classification menu and Overview panel with relto markings, file shields, Access graph link |
| data-connection/table-exports-full-screen.png | Export config: mirror-mode diagram, mode chips, JDBC fields, Run/History |
| health-checks/notification-settings.png | Notification matrix by channel; platform settings incl. Markings |
| data-lineage/data-lineage-dataset-code.png | Lineage graph with datasets + object type node, node tabs incl. Data health/Build timeline, code panel |
| code-workbook/workbooks-interface-with-panes.png | Workbook tri-pane, Python|R global code tabs, New transform/Import dataset/Manual entry |
| devops/marketplace-storefront.png | Marketplace storefront: installations overview, product-type cards, featured stores |
| data-integration/branching-example.png | Branch → commits → PR → review → merge diagram |
| slate/public-application-creation.png | Slate create modal: Integrated vs Public application, Permalink |
| observability/metrics-tab.png | Streaming metrics: metric groups incl. JVM/UDF/Kafka, checkpoint chart grid |
| devops-release-management/environment-separation-flowchart.png | Dev/Test/Prod promotion diagram |
| ziptieai.com/assets/pal-demo-1-01.png (third-party) | Orders-inbox Workshop app: charts, status pills, Assign action card |
| ziptieai.com/assets/D1/D1_318.png (third-party) | Object table + object card with action Button + item-name filter chip |

## Residual unverified

- Real "Object Set Views" docs page (the URL pattern 404s; Object View widget is the confirmed surface).
- Approval workflows inside Action Types; Slate app versioning; embed API details; connector count exact figure; VOY-F-103 id spelling.
- Marketing-page feature claims (e.g. "sovereign enterprise" hero framing) are copy, not verified behavior.
