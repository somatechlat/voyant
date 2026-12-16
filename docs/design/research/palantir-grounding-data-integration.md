# Palantir Benchmark Research — Data Integration, Pipeline Builder, Lineage, Ingestion

**Status:** research notes (verified from palantir.com/docs/foundry, fetched 2026-12-15).
Feeds `docs/design/08-PALANTIR-BENCHMARK.md`. Unverified items explicitly marked.

## 1. Dataset browser (Dataset Preview) — the universal "data object page"

| Screen | Verified surface | WHY | Source |
|---|---|---|---|
| Dataset page (Overview) | Header (share, move, rename, "Edit schema", branch in header); left panel (About / Columns / Schedules); tab bar; preview table (limited sample, row count in header; streaming: recent rows + "Live updates" toggle). About: created/updated, users, table size, tools, input datasets, tags. Columns: type, description, % null, distributions, samples. Parsing options: drop jagged rows, encoding, add file path / byte offset / import timestamp / row number | Trust & understand data before use — ownership, shape, freshness at a glance | dataset-preview/overview |
| Preview table | Per-column menu: sort, filter, generate charts; click cell to include/exclude value; report issues per column; column-name search; filtering/sorting applies to full dataset and grows sample | Sanity-check values without leaving the page | dataset-preview/overview |
| Upload files | Drag-drop zone; "Edit Schema"; **Save and Validate** / **Save without Validating** (dropdown); schema inference for CSV/TSV; column & quote properties; inference can fail on nested quotes → escape hatch | Non-engineers onboard files without pipelines | /dataset-preview-faq |
| History tab | Job list (status, duration) + Summary/Job view (progress, specification, build logs, files, resulting schema); transaction ellipsis → **Create branch**; streaming: Archive view only | Root-cause "why is data stale/wrong" against exact transaction | dataset-preview/overview |
| Details tab | Schema, Files, Job spec, Syncs, Custom metadata, Resource usage metrics; stream-only: Last run details, "How to push data", "Manual testing". JSON schema editor w/ CSV `TextDataFrameReader`/`customMetadata` params (parser, fieldDelimiter, quoteCharacter, skipLines, jaggedRowBehavior, parseErrorBehavior, addFilePath, addImportedAt) | Raw control for messy formats | data-integration/datasets |
| Health tab | Check list + config panel; "Add health check" (tabs: status/time/size/content/schema); View details; Watch / Watch All; More → pause/delete. Config: Rule, "Edit severity" (Moderate/Critical), escalate after N consecutive failures, Group (monitoring view), Notes, Issues checkbox + assignee. Historical indicators per check | Quality enforced where data lives | health-checks/overview |
| Compare tab (new Nov 2026) | Two-sided comparison + nav sidebar + summary metrics; choose resources/branches/versions; select primary-key columns; **Calculate changes**; toggle full vs differences-only; column drilldowns; added/removed/modified rows, before/after values, column-level match rates | Validate transform change before merge — sign-off on what changed | announcements/2026-11 |
| Time Travel [Beta] | Timeline of committed versions; Single version / Range views; ←/→ step versions; **Refine query** exposes underlying SQL; key column for row matching; range: added/removed/modified rows & cells; schema-change summary | Find the exact version where a value changed | dataset-preview/time-travel |

## 2. Pipeline Builder

| Screen | Verified surface | WHY | Source |
|---|---|---|---|
| Landing | Pipeline list; filter/toggle favorites; shows streaming dataset status, deployment status, backend types | Portfolio view of pipeline fleet | pipeline-builder/navigation |
| Edit toolbar | Undo/Redo; Branch dropdown (+ Create new branch); **Save** (filled "Saved" state — NOT auto-saved); Proposals dropdown (View / Create); **Deploy**; **Build settings**; Builds and checks status; Share. Build compute profiles: Default/Medium/Large | One canvas where no-coders and coders co-develop | /navigation, /management-build-settings |
| Graph canvas | Modes: Panning, Drag Select (Shift+drag), Select, Remove, Layout; "Add datasets"; Parameters (+ Add parameter); Transform (T on node selection); Edit; Legend (+ Add color, hide groups, "Show x hidden nodes"); zoom/fit; copy/paste (Cmd/Ctrl+C/V). Hidden nodes = dotted edges + partial circles; context menu Hide/Hide others/Open (dataset preview) | Visual form-based authoring without code | /navigation, /management-show-hide-nodes |
| Transform picker + board | Search list → config board → Apply; "Back to graph"; "Show advanced"; "Reuse values" on nested expressions; </> pseudocode toggle; transform-specific fields (e.g. Rename columns); Join board: Join type, match condition columns, right-side prefix. Union w/ mismatched schemas → errors listing missing columns; type errors flagged immediately. User prefs: "Collapsed transform style", "Name transform paths automatically" | Typed forms prevent silent Spark/SQL errors | /transforms-transform-data |
| Preview panel | Bottom panel; editable node Name; column Search; right-click column → "View stats"; "Calculate row count"; timezone picker; input sampling (percentage; file-metadata filter); auto-runs raw→selected node; up to 500 rows; confirm-before-preview preference | Catch wrong logic at author time | /outputs-preview-pipeline |
| Outputs sidebar | Datasets: Add output, Edit schema (fix errors, "Use input schema"), Delete; Object types: Add output (create, generate from schema, add existing); Link types: Add output. Health verifications & schema errors per output | Outputs are the contract with downstream consumers | /navigation |
| Deploy / Build details | Deploy panel → Build details (Build info, **Build progress Gantt**, Build schedule, Progress details); choose outputs/job groups; "Build" from dataset preview of output node; Build schedule (name, frequency); deploy without build allowed; replay strategy row in deployment timeline for breaking state changes; streaming Advanced settings w/ explicit replay consequences; redeploy (resume checkpoint) vs replay (new output view) | Separate "logic update" from "materialization cost"; guard dangerous replays | /outputs-deliver-pipeline |
| History & Proposals | History: version list per branch; Actions → Create branch, View details (read-only graph snapshot), **View changes** (split diff). Proposals: Changes tab + sidebar; mark node/setting reviewed; checkmark badges; progress bar; proposal description (markdown) | No-code pipelines get Git-grade review/audit | /navigation |
| Data expectations | Types: Primary key, Row count, Value is one of, Value is not null, Floats/doubles not NaN, Row-level (boolean expression); column selection, ranges, allowed values, expression; failing expectations **fail the build**; pass/fail pane per build | Bad data never propagates downstream | /dataexpectations-overview |
| AI tools | Purple light-bulb icon (graph top-center / node top-right): **Generate** (prompt → new node), **Explain** (summary text box) | Speed up authoring & comprehension | /tips-and-tricks |
| Hotkeys | Cmd+F (search pipeline), ↑ (zoom-to-fit), Cmd+H (hide), Cmd+K (unhide all), Cmd+D (select children), Cmd+E (select parents), Cmd+C/V; custom functions via "+" on transform node | Large graphs (100s of nodes) stay navigable | /tips-and-tricks |
| Streaming settings | Compute profiles (XXS→XLarge: JM memory, parallelism, TM memory); "Set max job duration" (1 min–7 days; default 1 day on non-main branches); Stream behavior picker (e.g. "At Least Once"); deploy-panel warning if no consistency guarantee | Streams run 24/7 — cost and semantics explicit | /management-build-settings |

**Code note:** Pipeline Builder is no-code (UDFs Python/Java; keyed CoProcess UDFs for streams GA Aug 2026). Code-first transforms live in Code Repositories (Python, SQL, Java, Mesa) composing on shared datasets — **no inline SQL block in PB** (community-requested, not shipped).

## 3. Branching & merge

| Screen | Verified surface | WHY |
|---|---|---|
| Dataset branch | History → transaction ellipsis → Create branch; branch name; retention may delete old transactions; one open txn/branch; **no merge of dataset branches** | Time-travel + safe experimentation on data |
| Global Branching proposal | Description (markdown), Changes tab, checks, approvals; **Create proposal / Rebase / View cycle / Merge proposal**; build options (modified + in-between / only / do not build); exclude resources; checks (conflicts, rebase, approvals); single rejection blocks merge; partial-failure report; dependency-cycle warnings; branch roles Owner/space Admin; protected-resource reviewers | End-to-end change control without breaking prod |
| PB proposal review | Mark node/setting reviewed; per-item review; progress bar; badges | Visual review of no-code changes |
| PR impact analysis (Code Repos) | Tabs: Impact analysis, Pipeline review; "Add datasets to analysis"; "Configure and build"; approve/reject per file; stale-dataset warnings; inaccessible datasets marked; trashed faded | Prevent downstream breakage before merge |

## 4. Streaming surfaces

| Screen | Verified surface | WHY |
|---|---|---|
| Streaming pipeline in PB | "Create new pipeline" modal → Streaming type; stream transform list; validation error if "Assign Timestamps And Watermarks" missing; partition key columns, cache expiry, window/trigger config (tumbling/count/session; count/window-close/custom triggers); state-break → replay moved to Errors tab, deployment blocked | Real-time ops (<15s to Ontology) with event-time semantics |
| Stream job details | Live checkpoint status/size/duration (last few); Flink job-graph preview in Job Tracker ("Builds") Details | Checkpoints are the health heartbeat |
| Stream monitoring | Monitors: Checkpoint Liveness, Last Checkpoint Duration, Checkpoint Trigger Failures, Consecutive Checkpoint Failures, Total Lag, Total Throughput, Utilization; thresholds per time window, severity | A stalled stream is invisible until decisions are wrong |
| Stream usage & archive | Resource Management → Usage by resource → Details; checkpoint dataset History tab; archive jobs every 10 min while active; static allocation = constant cost | Streams burn compute even idle |

## 5. Quality / Data Health / Monitoring

| Screen | Verified surface | WHY |
|---|---|---|
| Data Health app | Fleet-level overview; Add health check; filter/sort; "only datasets I watch" toggle | One pane for data quality |
| Check config panel | Rule, Group, Notes, Issues; "Edit severity", "Add time" (escalation), "Add group", Save; auto-issue + assignee | Tunable alert urgency |
| Checks reference | 30+ check types in categories Status, Time, Size, Content, Schema | Covers staleness, schema drift, nulls, PK, ranges |
| Monitoring views | Tabs: Manage monitors, Manage subscriptions; "Add monitoring rules"; scope static single vs dynamic Folder/Project/Workflow Lineage/OSDK; per-severity composite AND rules; alerts via Foundry notifications, email digests, PagerDuty/Slack/REST | Dynamic scopes auto-cover new resources |
| Lineage bottom tab | Health status per dataset on graph (color mode "Data Health", filter to watched) | Diagnose which upstream check failed |
| Data Expectations (code) | `Check(expectation, 'name', on_error='WARN/FAIL')`; "Expectations" indicator on job timeline → results breakdown; FAIL aborts ("Aborted"), WARN continues + warning; PR-gated on protected branches | Stop bad data at build time |

## 6. Lineage & Catalog

| Screen | Verified surface | WHY |
|---|---|---|
| Data Lineage graph | Graph + side panel (Search & browse, Properties/histogram, Manage builds, Related artifacts); node details (Preview/History/Code/Data Health/Build timelines); expand arrows; Layout (vertical/hierarchical/by level); Find (node or column names); Selection (Select All, Invert, children/parents); **node color dropdown (30+ modes: Build status, Data Health, Out-of-date, Permissions, Row count, Compute, Storage…)**; branch settings w/ fallback branches; multi-select histogram → Update selection, Copy names; out-of-date w/ parent vs ancestor; trashed faded+struck; hidden = dotted edges; build strategies (selected / all between / selected+ancestors) | "Why is my data stale?" answerable in one graph | data-lineage/overview, /node-coloring |
| Save/share graph | Save / Open graph, quick share link, **Export graph to SVG**; branch switch prompt on load | Incident/review snapshots |
| PR pipeline review | Graph + code/schema diffs per node; approve/reject per file (status badge) | Review in data-flow order |
| Data Catalog (Compass) | Collections + Files view; Filters panel; ✔️ curated icon; filter by tags; group by tag; purple checkmark badge; only shared files visible; org admins control collections | Cut to the trusted datasets |
| Quicksearch | Cmd/Ctrl+J jump-to → full results (tabs: top, Apps, Objects, Datasets, Files); filters (creator, tags, projects, file paths); "Request access" for Discover-permissioned; ranked results w/ metadata highlights (path, view count, last updated, security) | Find data by column name |
| Tags admin | Platform Settings → Tags; New tag category; Delete category/tag (irreversible); category name, org visibility; role workflow "Apply tags to resources in Compass" | Structured categorization |

## 7. Ingestion (Data Connection)

| Screen | Verified surface | WHY |
|---|---|---|
| Sources / New source | Source list; connector catalog; "+ New Source"; search by name/capability; connector type, URL, credentials, agent worker (compute/networking); capability badges (GA/Beta/Sunset); default output folder; 100+ connectors (S3, JDBC, SAP, Kafka, NoSQL, IoT…) | Central governed connectivity |
| Source exploration | Table mode: left search tree, relationship graph, table details, right panel; right-click table → create sync; add all results; graph unavailable for some sources (REST) | Avoid ingesting the wrong table |
| Batch sync config | "New batch sync"; "Explore and create syncs"; Run (manual); schedule; preview; transaction type SNAPSHOT/APPEND/UPDATE; incremental column; build policy; max duration (~48h); timestamps-without-timezone; "Allow schema changes"; preview = file list or first 20 rows; type mapping (e.g. Salesforce→Foundry) | Transactional ingestion (failed run = aborted txn, no partial data) |
| File-based sync settings | Filters: Exclude already synced, Modified since, Path matches/not, Last modified after, File size between, Any file has path matching, At least N files, Limit number; Transformers; subfolder; documented "modes" table flags contradictory settings; Completion strategies [Legacy] read-only | Folder/report drops with recency semantics |
| Sync Runs tab | Run list; inspect error message + full stack trace; failed run → aborted txn; pause schedule | Ingestion failures are the most common pipeline break |

## Top 10 must-clone
1. Pipeline Builder graph + typed transform forms with live preview.
2. Dataset Preview tri-pane (About/Columns/Schedules + tabs) — universal data object page.
3. History tab w/ per-job build logs + "Create branch" from a transaction.
4. Data Lineage graph with 30+ node-coloring modes — lineage as ops console.
5. Health checks w/ severity escalation + auto-issues + watch/subscribe.
6. Data expectations as build-aborting contracts (FAIL/WARN).
7. Compare tab with primary-key row diffs across branches/versions (Nov 2026).
8. Data Connection sync wizard: exploration + preview + transactional runs.
9. Branch → Proposal → Checks → Merge with build options.
10. Build details (Gantt progress, schedules, replay guards).

## Gaps / uncertainties
- Visual styling/iconography/many modal layouts only in screenshots (prose-derived layout regions).
- Data Lineage full keyboard list behind a button (not in docs); PB hotkey list may be partial.
- R transforms: not found (Python/SQL/Java/Mesa) [unverified].
- Inline SQL blocks in PB: community-requested, no evidence of shipping.
- **Dataset-branch merge does not exist** ("no support for merging dataset branches"); merge lives in Global Branching proposals only.
- "Builds" = renamed Job Tracker; Build Report/Spark UI drilldowns summarized only.
- Streaming checkpoint/job-graph widgets described secondhand [inferred].
- Dedicated "report ingestion" wizard [unverified]; file-based syncs + Excel connectors verified.
- Quicksearch result-card fields documented, visual grouping unverified.
