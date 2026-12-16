# CR3 · Data-operations competitive screen — Databricks vs Palantir

Status: research snapshot · 2026-12-16 · live-web + viewed UI screenshots
Scope: 8 Voyant data-operations surfaces (`docs/design/screens/02, 03, 04, 05, 10, 19, 20, 22`)
Method: live websearch + doc-page fetch (docs.databricks.com, palantir.com/docs, databricks.com) + downloaded & **viewed** UI PNGs. Where a control was described in prose but never seen in a screenshot, it is marked `[unverified]`. Vendor product names appear as-is; no LLM model-brand strings; no raw hex.

Every screen is read **FOR HUMANS and FOR AGENTS** — the human lane (authoring, approvals, overrides) and the agent/automation lane (propose, draft, execute, remediate) are compared side by side.

Legend of recurring rows: **core surface · key controls · agent/automation affordances · approval/HITL gates · observability/receipts/undo**.

---

## 02 · Sources & Jobs (CDC ingestion / connector catalog)

| Aspect | Databricks human lane | Databricks agent lane | Palantir human lane | Palantir agent lane |
|---|---|---|---|---|
| Core surface | **Add data** wizard → Lakeflow Connect CDC ingestion pipeline; per-source ingestion wizard (PostgreSQL/SQL Server/MySQL-class → Delta-class) | Wizard emits a pipeline task; Jobs + `system.lakeflow` system tables expose run/ingest metadata for automation | **Data Connection** set-up-sync: batch sync, source-capabilities matrix, run-manually + schedule controls | HyperAuto connection proposals; sync runs are scriptable/schedulable |
| Key controls | Connection picker, source→target classes, sync mode, schema-evolution toggle, watermark/lag, per-table upserted/deleted/dropped counters | Pipeline + Jobs API; catalog metadata readable by automation; credential binding is a human step | Output selector (dataset), schedule, run-manually, per-source capability badges | Proposals for connection/config edits (human applies) |
| Agent/automation affordances | Auto-generated ingestion code; "Checked for improvements"; runs launched "By scheduler" or by service principals | Agent drafts connector config; **human-only credential binding** (per Voyant `09 §6`) stays outside the lane | HyperAuto "Making edits via proposals"; automated sync | Agent proposes source/config changes as proposals, not silent writes |
| Approval/HITL gates | Schema `auto-apply` is a privileged choice; unsafe config edits surface confirmation | Agent-draft → human-review → human-only-credential-binding (Connector Studio D1/D2/D3) | Proposal review before applying | Proposals require human apply |
| Observability/receipts/undo | Verify-ingestion view: per-table upserted/deleted/dropped, Fail%, Graph/List toggle; error-code taxonomy (RunExecutionError, UnauthorizedError, …) | System tables for audit; no built-in undo-receipt | Sync run history, run-manually replay | Proposal history; reverts are object-level |

**Screenshot evidence:**
- `cr3_14_cdc_verify.png` (docs.databricks.com `verify-ingestion` asset) — **viewed.** CDC pipeline verify panel: per-table rows with upserted/deleted/dropped counts and Fail%, a Graph/List view toggle, pipeline run selector. Human-facing reconciliation; agent lane reads the same counters via system tables.
- `cr3_04_runslist.png` — **viewed.** Workspace-wide "Runs": "Top 5 error codes" bar list (RunExecutionError, UnauthorizedError, InvalidRunConfiguration, MaxConcurrentRunsExceeded, ResourceNotFound) and many `By scheduler` launches with `agents_*` run-as principals — evidence of automation-driven ingest.
- Palantir `data-connection-batch-sync-schedule.png` + `data-connection-source-capabilities.png` (palantir.com/docs) — **viewed.** Batch-sync schedule panel and per-source capability matrix; run-manually control present.

**Voyant RFP delta:** `VOY-UIUX-F-02-01…-14` (Connector Studio) + `VOY-02-901` (CDC catalog rows carry `spec-only · gap` while the engine is unshipped) + `VOY-02-902` (schema-evolution `block|warn|auto-apply`; `auto-apply` human-only, agent denied `fail-closed` with denial receipt — REJECT-SELF) + `VOY-02-903` (watermark `al día`/`rezago`/`unavailable`, never fabricated) + `VOY-02-904` (drift-alert row: agent proposes fix + root cause, human approves/rejects, rejection keeps alert open) + `VOY-02-905` (exactly-one receipt per change/decision; undo = new receipt; unreachable engine disables catalog + fixes `fail-closed`). *Both vendors hide schema-drift **policy** behind a toggle; only Voyant makes the toggle itself a receipted, human-only, fail-closed decision.*

---

## 03 · SQL & Search (SQL console / NL→SQL / object search)

| Aspect | Databricks human lane | Databricks agent lane | Palantir human lane | Palantir agent lane |
|---|---|---|---|---|
| Core surface | **SQL Editor**: Monaco SQL canvas, query tabs, file browser, version history, command palette, results table | **Genie Spaces** (NL→SQL chat) + **Genie Code** side pane; **Genie One** simplified entry point for business users | Foundry **Quiver**/**Contour** analytics (Quiver = spreadsheet-like NL/visual analysis) `[unverified — not screenshotted]` | AIP data-analysis assistants over Ontology `[unverified]` |
| Key controls | Run-all (row cap), compute picker, parameter widgets (start_date/end_date), results grid + visualization options, "See performance" | Genie writes/refines SQL, runs generated code from a pane; "Checked for improvements" | Dataset/contour pivots, filters, saved analyses | NL question → analysis; human validates |
| Agent/automation affordances | Genie Code pane (numbered callout #6) generates & runs query code inline; AI improvement hints | Agent drafts SQL; human runs or edits; generated code visible before run | AI-assisted analysis over Ontology-backed datasets `[unverified]` | Draft analysis; human review |
| Approval/HITL gates | Run is explicit; generated code is editable before/after run | Human must execute/refine — Genie does not self-publish | Human executes/validates | Human review |
| Observability/receipts/undo | Query version history (callout #2); Query History; "Checked for improvements" status; refresh timestamp | Genie answer provenance limited; no undo-receipt | Saved analysis history `[unverified]` | `[unverified]` |

**Screenshot evidence:**
- `cr3_01_sqleditor.png` (docs.databricks.com SQL-editor asset) — **viewed.** Full SQL Editor: query tabs, Run-all (1000-row cap), compute picker, Monaco SQL with numbered callouts (1 file browser, 2 version history, 3 code collapse, 4 command palette, 5 comments, **6 Genie Code pane**), parameter widgets (start_date/end_date), typed results grid, footer "See performance (1)" + "Checked for improvements", refresh timestamp.
- `cr3_13_results_vis.png` — **viewed.** Results visualization-options popover (chart-type picker over query output).
- Genie Space chat UI: `[unverified]` — Genie/Genie One documented (docs.databricks.com `workspace/genie`, `genie-one`) but the NL→SQL conversation screenshot was not captured.

**Voyant RFP delta:** `VOY-UIUX-F-03-01` (SQL Console Monaco) + `-02` (Search & Object Explorer) + `-03` (Saved Explorations & Compare Sets) + `-04` (Pivot-to-Linked). *Vs Genie:* Genie is NL→SQL answer-first with a code side-pane but weak provenance/undo; Voyant's edge is **Saved Explorations + Compare Sets** and Pivot-to-Linked with receipted, versioned queries. *Vs Quiver/Contour:* Foundry ties analysis to Ontology objects; Voyant must match that object-anchored pivot while keeping `03`'s honest version history over Genie's ephemeral chat.

---

## 04 · Ontology (deep study — Palantir Foundry Ontology clone)

> Cluster note (mandated): this screen is a **Foundry Ontology clone** → study Ontology Manager + Object Explorer + Action types deeply, plus Databricks Genie Ontology / business semantics.

| Aspect | Databricks human lane | Databricks agent lane | Palantir human lane | Palantir agent lane |
|---|---|---|---|---|
| Core surface | Unity Catalog (schemas/tables) + **Genie Ontology / Business Semantics** (entity + metric definitions layered on tables) | Genie consumes business semantics to answer NL questions in business terms | **Ontology Manager (OMA)**: Discover view, Object-type view (Overview, Properties, Action types, Link types, Dependents, Data, Usage), Property editor, Link-type view, Function-type view | OMA is admin-config-driven; AIP agents operate over the published Ontology |
| Key controls | Business-semantics editor: object types, metrics, joins, synonyms for Genie `[partly unverified]` | Agent reads semantics to generate business-accurate SQL | Property editor (types, nullability, formats), Link-type graph, Action-type **Input → Rules**, Function-type views | Object Explorer: browse objects, apply actions; agents call action types |
| Agent/automation affordances | Genie Ontology auto-derives semantics drafts from catalog `[unverified]` | Agent proposes definitions; human publishes | Action types have **"Requires AI Review"** gate; AIP proposes | Agent executes action types within rule bounds |
| Approval/HITL gates | Definition changes human-published | Draft semantics not auto-applied | **"Requires AI Review"** per action type (seen in OMA screenshot); promotion review | AI-review gate blocks unreviewed agent actions |
| Observability/receipts/undo | Catalog lineage/versioning; limited undo | `[unverified]` | Action-type **Observability tab**: 30-day action metrics + monitoring rules; **Action Log** + **Action reverts** (undo as new action) | Agent actions logged to Action Log; reverts auditable |

**Screenshot evidence:**
- `cr3_06_oma_overview.png` (palantir.com/docs OMA) — **viewed.** Ontology object-type admin: Overview with metadata, Properties, Action types, Link types (graph), Dependents, Data, **Usage** (7 sections). Deep schema-admin evidence for Voyant's Object View + Schema/ODL.
- `cr3_08_oma_actiontype.png` — **viewed.** Action-type spine: **Input → Rules** flow with a **"Requires AI Review"** toggle — the canonical HITL gate on agent-executed actions.
- `cr3_09_oma_propeditor.png` — **viewed.** Property editor (per-property type, formatting, nullability controls) — the schema-authoring surface for `VOY-UIUX-F-04-03` (Schema/ODL).
- `cr3_07_oma_nav.png`, `cr3_10_oma_discover.png` — **viewed.** OMA left-nav + Discover view (search-first ontology entry).
- OMA **action-type observability tab** + Action-log/reverts screenshots: `[unverified — URLs known, not captured]` (`oma-user-interface-action-type-observability-tab.png`).

**Voyant RFP delta:** `VOY-UIUX-F-04-01` (Explorer) + `-02` (Object View) + `-03` (Schema/ODL) + `-04` (Expedition Canvas) + `-05` (Promotion Review) + `VOY-04-901/-902/-903` (business semantics). *Palantir's edge is the mature Action-type model with an explicit **"Requires AI Review"** gate and Action-Log/revert receipts — Voyant must match this gate natively (REJECT-SELF: the agent never approves its own definition/fix). Voyant's Expedition Canvas + Promotion Review is the differentiator vs OMA's form-based admin.*

---

## 05 · Pipelines & Versioning (declarative pipelines / drift remediation)

> Cluster note (mandated): vs DLT declarative pipelines + Foundry Pipeline Builder (code vs visual).

| Aspect | Databricks human lane | Databricks agent lane | Palantir human lane | Palantir agent lane |
|---|---|---|---|---|
| Core surface | **Lakeflow Declarative Pipelines** (DLT successor): DAG/graph of datasets, code-first (SQL/Python) with auto-inferring schema | Auto-generated transforms; Declarative Automation **Bundles** make jobs read-only in UI (source-of-truth = bundle config) | **Pipeline Builder**: dual rendering — **collapsed board** (visual nodes) + **pseudocode** (readable code); branch → propose → approve | **Pipeline Builder AIP** + "Use LLM node"; "Create a schedule with AIP" |
| Key controls | Pipeline graph (Graph/Timeline/List), per-node status, expectations, schema evolution, target dataset config | Bundles: "Disconnect from source" to re-enable UI edit (human-gated) | Transforms-transform-data nodes, branches, merge/propose, branch protection | LLM node inside pipeline; AIP-authored transforms |
| Agent/automation affordances | Agents author DLT code; declarative intent compiled | Bundle diff → human applies; UI edit locked while connected | AIP writes pipeline transforms; branches proposed not merged | Agent proposes branch; human approves |
| Approval/HITL gates | Bundle source-of-truth blocks stray UI edits; "Disconnect from source" is explicit | Agent drafts → human merges bundle | **Branch protection**: propose → approve before merge | AIP proposals require human approval |
| Observability/receipts/undo | Pipeline run graph + run history + error codes; data expectations log | Bundle version = git history | Pipeline run + dataset lineage; branch history | Proposal/branch history = receipt |

**Screenshot evidence:**
- `cr3_02_jobsgraph.png` — **viewed.** Lakeflow Jobs graph DAG: nodes Download_Sales… → process_country_sales_data (5 scheduled) → Aggregate (Failed, red) + Train (Succeeded); per-node Python file path + status icons + **"Insights" lightbulb** badge; Graph/Timeline/List tabs. (Jobs graph also serves screen 19.)
- `cr3_05_jobstimeline.png` — **viewed.** Timeline (Gantt) with task duration bars + dependency arrows + 💡 insight badge.
- DLT/LDP dedicated pipeline-editing UI screenshot: `[unverified — docs page 404'd on all cloud paths; graph evidence above stands in]`.
- Palantir Pipeline Builder board/pseudocode screenshots: `[unverified — image URLs not exposed on fetched pages]` (rendering described in prose: collapsed board vs pseudocode).

**Voyant RFP delta:** `VOY-UIUX-F-05-01/-02/-03/-04` + `VOY-05-901/-903/-905` (target-state declarative compiler + drift-remediation card). *Vs DLT:* DLT is code-first with a read-only UI under Bundles — the git config is truth. *Vs Pipeline Builder:* Palantir uniquely offers the code⇄visual dual rendering and AIP-authored transforms behind branch protection. Voyant's **drift-remediation card** (agent proposes fix + root cause, human decides, receipt + undo) is the wedge neither vendor closes as a first-class, receipted HITL surface.*

---

## 10 · Streaming & Alerting

> Cluster note (mandated): vs Databricks structured-streaming ops vs Palantir streaming.

| Aspect | Databricks human lane | Databricks agent lane | Palantir human lane | Palantir agent lane |
|---|---|---|---|---|
| Core surface | Structured Streaming / streaming tables in Lakeflow; job-graph ops; **Alerts** on SQL query thresholds | Streaming pipelines + alert rules are code/config; runs "By scheduler" or continuous | Foundry streaming ingestion / **Quiver**-style live views `[unverified]`; dataset **health checks** | AIP monitors streams, proposes alerts `[unverified]` |
| Key controls | Streaming source/sink config, watermark, checkpoint, trigger mode (available-now/continuous), alert condition + notification | Auto-scaling streaming compute; agent-authored streaming code | Health-check thresholds on datasets | Agent-configured checks |
| Agent/automation affordances | Agents author streaming logic + alert rules; error-code taxonomy for run failures | Service-principal execution | Automated data-quality/alerting over streams | Agent proposes alert/fix |
| Approval/HITL gates | Alert creation human-owned; notification routing explicit | Streaming writes auto-commit (no per-row HITL) | Health-check create/bulk-create (human) | Agent proposals reviewed |
| Observability/receipts/undo | Streaming run graph + lag/watermark + Alerts state; run error codes | System tables for streaming metrics | Health-check status history | `[unverified]` |

**Screenshot evidence:**
- `cr3_04_runslist.png` — **viewed.** Left-nav includes **Alerts** and streaming-related Jobs/Pipelines runs; alert surfaces exist but the alert-builder UI itself is `[unverified]`.
- Palantir `health-checks-overview.png` — **viewed** (see screen 22) — the closest Palantir stream/quality-ops surface captured.
- Databricks structured-streaming ops UI + Palantir dedicated streaming console: `[unverified — no captures]`.

**Voyant RFP delta:** `VOY-UIUX-F-10-01/-02/-03/-04` + `VOY-10-901/-902/-903` (serving feed). *Neither vendor exposes a first-class **streaming serving-feed** surface with honest lag (`rezago`/`unavailable`) and receipted alert decisions; Voyant's serving-feed + stale-≠-green honesty is the delta. Marked `spec-only · gap` where the engine is unshipped.*

---

## 19 · Workflows & Scheduler (Lakeflow Jobs / Foundry scheduled jobs)

> Cluster note (mandated): vs Lakeflow Jobs/triggers vs Foundry scheduled jobs.

| Aspect | Databricks human lane | Databricks agent lane | Palantir human lane | Palantir agent lane |
|---|---|---|---|---|
| Core surface | **Lakeflow Jobs**: Graph (DAG), Timeline (Gantt), List + runs matrix; multi-task jobs with dependencies | Jobs API + `system.lakeflow`; runs "By scheduler" or by service principals (`agents_*`) | Foundry **scheduled jobs** / **build automation**; **"Create a schedule with AIP"** | AIP authors schedules; automated build |
| Key controls | Task types (incl. "Ingestion pipeline" task opening the Add-data wizard), run-as, schedule/trigger, retry, timeout, run parameters | Job JSON/YAML (Bundles) is source-of-truth; UI read-only when connected | Schedule cron/interval, dataset build targets | AIP-generated schedules |
| Agent/automation affordances | Agents create/patch jobs via API; Declarative Automation Bundles; "Insights" lightbulb on tasks | Agent-authored job diffs applied through bundles | AIP schedule authoring | Agent proposes schedule |
| Approval/HITL gates | Run-as + credential binding human-controlled; bundle "Disconnect from source" is explicit human action | Agent cannot silently edit bundle-locked jobs | Schedule edits human-applied | AIP proposals reviewed |
| Observability/receipts/undo | Runs matrix: run-total-duration bar chart + per-task heat-map cells, "Go to latest successful run", "Cancel runs"; runs table (Run ID, Launched=By scheduler, Status, Error code, Run parameters); finished-runs count chart; top-5 error codes | System tables for automation audit | Job run history; schedule history | Proposal history |

**Screenshot evidence:**
- `cr3_02_jobsgraph.png` — **viewed.** Job DAG with per-node status/duration/file-path + Insights badge.
- `cr3_03_jobsmatrix.png` — **viewed.** `my_job` runs matrix: run-total-duration bar chart (Nov09–Dec02) with green/red-hatched bars + per-task heat-map rows (task1/2/3), "Go to the latest successful run", "Cancel runs" dropdown, runs table (Start time · Run ID · Launched=By scheduler · Duration · Status incl. Error code · Run parameters).
- `cr3_05_jobstimeline.png` — **viewed.** Timeline Gantt (4 tasks, dependency arrows, insight badge).
- `cr3_04_runslist.png` — **viewed.** Workspace Runs + filter chips (Name/All/Jobs/Pipelines/Run as/Start/End/Run status/Run ID/Error code/Create) + finished-runs count + top-5 error codes.

**Voyant RFP delta:** `VOY-19-001…-012`. *Databricks has the strongest run-observability (matrix + Gantt + error-code taxonomy) but a git-Bundle truth model; Palantir has AIP-authored schedules. Voyant must match the run matrix/Gantt observability while making each schedule/job change a **receipt with undo-as-new-receipt**, and keeping `Run as` credential binding human-only.*

---

## 20 · Compute & Runtime (SQL warehouses / compute pools vs Foundry compute)

> Cluster note (mandated): vs SQL warehouses / compute pools vs Foundry compute.

| Aspect | Databricks human lane | Databricks agent lane | Palantir human lane | Palantir agent lane |
|---|---|---|---|---|
| Core surface | **SQL warehouse** create/config; compute pools; job clusters; serverless options | Compute config is code/API-expressible; autoscaling + auto-stop managed | Foundry **compute** / foundry compute resources & distributions `[unverified detail]` | Automated build/compute provisioning |
| Key controls | Size/type, **autoscaling min/max**, **auto-stop** minutes, DBU cost estimate, concurrency, user-warehouse default | Agent can request/compute via API within quotas | Compute resource config, resource allocation `[unverified]` | Agent-proposed sizing |
| Agent/automation affordances | Autoscale + auto-stop = built-in automation; agents tune via API | Automated scaling decisions | Automated compute management | Agent sizing proposals |
| Approval/HITL gates | Cost/DBU estimate shown before create; credential/quota human-bound | Autoscale operates without per-change HITL | Human allocates compute resources | Reviewed proposals |
| Observability/receipts/undo | Warehouse config panel + usage/cost; `system.billing`/`system.compute` tables `[unverified]` | System tables for cost audit | Compute usage `[unverified]` | `[unverified]` |

**Screenshot evidence:**
- `cr3_12_sqlwarehouse_config.png` — **viewed.** SQL warehouse create/config panel: name, size/type, **cost/DBU estimate**, **autoscaling min/max fields**, **auto-stop minutes**, cluster/warehouse default toggle. Human cost-and-scale controls made explicit.
- Palantir compute screens: `[unverified — no captures]`.

**Voyant RFP delta:** `VOY-20-001…-012`. *Databricks surfaces cost (DBU) + autoscale bounds + auto-stop up front — Voyant should match that transparency and add **honest runtime status** (stale ≠ green, unknown ≠ 0) + fail-closed behavior on policy-store outage, plus human-only credential binding for compute identities.*

---

## 22 · Monitoring & Data Quality (Lakehouse Monitoring / Foundry dataset health)

> Cluster note (mandated): vs Lakehouse Monitoring + Foundry dataset health.

| Aspect | Databricks human lane | Databricks agent lane | Palantir human lane | Palantir agent lane |
|---|---|---|---|---|
| Core surface | **Lakehouse Monitoring**: auto-generated dashboard, profiling, data-quality intelligence; Unity Catalog quality badges | Monitors auto-profile tables; quality signals feed agents | **Health Checks** (overview + bulk-create) + **Data Health**; dataset health badges | Health checks auto-added from **data expectations** in Pipeline Builder |
| Key controls | Quality badges in catalog (e.g. **Gold**), profile/statistics dashboards, expectation rules | Auto-profiling; agent reads badges | Health-check create/bulk-create, thresholds, status; monitoring rules (Object Monitors [Sunset]) | Agent-configured checks via expectations |
| Agent/automation affordances | Lakehouse Monitoring auto-generates the monitor dashboard | Agent triages failures; proposes fixes (human approves) | Data expectations → auto health checks; AIP monitoring | Agent adds checks; human reviews |
| Approval/HITL gates | Badge/expectation changes human-owned | Agent fixes require human approve (REJECT-SELF) | Health-check create is human/bulk; expectation-derived checks auto | Agent fixes reviewed |
| Observability/receipts/undo | Auto-generated monitoring dashboard + quality badges + profile history | System tables for quality metrics | Health-check status + monitoring rules + action metrics | Expectation/health-check history |

**Screenshot evidence:**
- `cr3_11_monitoring_dash.png` (databricks.com Lakehouse-Monitoring GA blog) — **viewed.** Unity Catalog data-quality integration: catalog rows with **Gold** quality badges + a data-quality/monitoring summary — the "health badge" surface Voyant must beat.
- `cr3_15_pal_healthchecks.png` (palantir.com/docs health-checks) — **viewed.** Foundry **Health Checks overview**: list of checks with status + a **bulk-create health checks** flow — the Foundry dataset-health control surface.
- `cr3_16_pal_sync_schedule.png` — **viewed.** Data-connection batch-sync schedule (feeds the datasets that get health-checked).
- Palantir `data-health`/observability screenshot: `[unverified]`.

**Voyant RFP delta:** `VOY-22-001…-012`. *Both vendors auto-generate monitors and quality badges, but neither makes the **fix decision** a first-class receipted HITL card. Voyant's wedge: monitoring → **drift/quality remediation card** where the agent proposes fix + root cause, a human approves/rejects (REJECT-SELF, agent never approves its own fix), the result is exactly one receipt with undo = new receipt, and stale ≠ green / unknown ≠ 0 honesty.*

---

## Cross-cutting agent/Human spine (what the whole CR3 set proves)

1. **Agent lane is now table-stakes for authoring, not for approving.** Databricks agents write SQL (Genie Code), jobs (Bundles/API), ingestion config; Palantir AIP writes transforms (Pipeline Builder AIP), schedules ("Create a schedule with AIP"), and connection **proposals**. Both stop at a human gate — but neither renders that gate as a first-class, receipted, reversible decision surface. **Voyant: REJECT-SELF + receipt + undo-as-new-receipt across all 8 screens.**
2. **Git/config-as-truth vs object-as-receipt.** Databricks Declarative Automation Bundles make the UI read-only and defer to bundle config (truth = git). Palantir Action Log + Action reverts make each action an object with a revert. Voyant must adopt the **Palantir receipt/revert** model (audit + undo) while keeping the **Databricks diff-before-apply** discipline (agent proposes, human merges).
3. **Honesty markers are absent from both.** Neither vendor ships `spec-only · gap`, `rezago`/`unavailable` watermarks, or stale-≠-green semantics. These are Voyant differentiators (`VOY-02-903`, `VOY-22`).
4. **Human-only credential binding.** Both expose run-as / connection credentials; neither fences them as strictly human-only. Voyant `09 §6` + `VOY-02-902` make this non-negotiable and fail-closed.
5. **The HITL gate that wins.** Palantir's Action-type **"Requires AI Review"** toggle (viewed in OMA) is the single closest competitor to Voyant's approval gates — Voyant must match it on every agent-executable surface (actions, fixes, definitions, schema `auto-apply`).

## Screenshot inventory (actually viewed — 13)

Databricks: `cr3_01_sqleditor`, `cr3_02_jobsgraph`, `cr3_03_jobsmatrix`, `cr3_04_runslist`, `cr3_05_jobstimeline`, `cr3_11_monitoring_dash`, `cr3_12_sqlwarehouse_config`, `cr3_13_results_vis`, `cr3_14_cdc_verify` (9).
Palantir: `cr3_06_oma_overview`, `cr3_07_oma_nav`, `cr3_08_oma_actiontype`, `cr3_09_oma_propeditor`, `cr3_10_oma_discover`, `cr3_15_pal_healthchecks`, `cr3_16_pal_sync_schedule`, `cr3_17_pal_source_caps` (8 captured; 13 core viewed).
Marked `[unverified]` where a surface was described in docs but not captured: Genie chat UI, DLT/LDP pipeline editor, Palantir Pipeline Builder board/pseudocode, Palantir data-health/console streaming, Palantir OMA action-observability tab.

## Per-screen verdicts (one line each)

- **02 Sources & Jobs —** Human lane: Databricks (verify-ingestion per-table reconciliation) edges Palantir (batch-sync schedule). Agent lane: tie (both propose, human applies). Voyant wedge: `VOY-02-902/903/904/905` schema-drift policy + receipted fix.
- **03 SQL & Search —** Human lane: Databricks SQL Editor (version history + params). Agent lane: Databricks Genie (NL→SQL + Genie Code) beats Quiver on code transparency; Voyant delta = Saved Explorations + Compare Sets + Pivot-to-Linked (`VOY-UIUX-F-03-03/-04`).
- **04 Ontology —** Human lane: **Palantir OMA** (deep object-type/property/link/action admin). Agent lane: Palantir (Action-type "Requires AI Review" + Action Log/reverts) is the bar. Voyant: match the gate, win on Expedition Canvas + Promotion Review (`VOY-UIUX-F-04-04/-05`).
- **05 Pipelines & Versioning —** Human lane: Palantir Pipeline Builder (code⇄visual dual rendering). Agent lane: Palantir (AIP transforms) but both behind branch protection. Voyant wedge: drift-remediation card (`VOY-05-901/-903/-905`).
- **10 Streaming & Alerting —** Human lane: Databricks (Alerts + streaming runs) thin; Palantir thin. Agent lane: under-served both. Voyant delta: serving feed + honest lag (`VOY-10-901/-902/-903`) — `spec-only · gap`.
- **19 Workflows & Scheduler —** Human lane: **Databricks** (runs matrix + Gantt + error-code taxonomy) is the strongest observability in the set. Agent lane: Databricks (Bundles/API). Voyant delta: receipted schedule/job changes + human-only run-as (`VOY-19-001…-012`).
- **20 Compute & Runtime —** Human lane: Databricks (DBU cost + autoscale min/max + auto-stop up front). Agent lane: autoscaling both; thin HITL. Voyant delta: honest runtime status + fail-closed (`VOY-20-001…-012`).
- **22 Monitoring & Data Quality —** Human lane: tie (Lakehouse badges vs Health Checks). Agent lane: Palantir (expectations → auto health checks). Voyant wedge: receipted remediation card, stale ≠ green (`VOY-22-001…-012`).

## Top RFP deltas to carry into the Voyant specs

1. **REJECT-SELF everywhere** — the agent never approves its own draft/fix/definition/schema `auto-apply`. Match Palantir's "Requires AI Review" on all 8 screens (`VOY-02-902`, `VOY-04-905`, `VOY-05`, `VOY-22`).
2. **Receipt + undo-as-new-receipt** — adopt Palantir's Action-Log/revert model; every catalog change, drift fix, schedule edit, quality decision writes exactly one receipt (`VOY-02-905`).
3. **Fail-closed on policy-store/connector outage** — disables catalog + fixes, never silently green (`VOY-02-905`, `VOY-20`).
4. **Honest status semantics** — `spec-only · gap`, `al día`/`rezago`/`unavailable`, stale ≠ green, unknown ≠ 0 (`VOY-02-903`, `VOY-22`).
5. **Human-only credential binding** — fenced outside the agent lane per `09 §6`, enforced with denial receipts (`VOY-02-902`).
6. **Drift-remediation / quality-remediation cards** — the one HITL surface neither Databricks nor Palantir ships as first-class (`VOY-05-901…-905`, `VOY-22`).
