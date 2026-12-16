# CR5 — Competitive Screen Study: Expansion Data & Models (Databricks · Palantir)

**Status:** competitive research (research only — no code). Compiled 2026-12-16 from live web sources
(docs.databricks.com, databricks.com, mlflow.org, learn.microsoft.com, palantir.com/docs/foundry) plus
**18 vendor UI screenshots downloaded and viewed**. Screens covered: 23-databases, 25-document-intelligence,
26-models-serving, 27-retrieval-ai-functions, 28-app-studio — each in both lanes (human · agent).
Feeds the VOY-23/25/26/27/28-* RFP rows and `research/leading-systems-benchmark.md` §2.1/§2.1a gaps.

**Honesty legend:** `[unverified]` = not confirmed by a viewed screenshot or fetched page; `[inferred]` =
reasoned from adjacent verified material; `spec-only · gap` = Voyant requirement with no backend yet.
Vendor product names are used; LLM model-brand strings are deliberately omitted (VOY-UIUX-D-02).
Where a vendor has no equivalent surface, the cell says so explicitly instead of padding.

**Method (per brief):** websearch per surface (Lakebase branching/PITR/Data API; document extraction;
Model Serving/MLflow registry; Vector Search/AI Functions; Databricks Apps; Palantir Workshop/AIP app dev,
model deployment, retrieval) → webfetch of vendor docs → UI image extraction → download to temp → **read each
PNG and describe only what is visible**. Screenshot inventory: Databricks ×10 (cr5_01…09, cr5_18) ·
Palantir ×8 (cr5_10…17). No screenshot below is described from imagination; anything not on screen is
marked.

---

## Cross-cutting read (one paragraph)

Databricks shows the stronger **build-and-operate consoles** (branching, extraction workspaces, index forms,
deploy step logs) but almost no **approval machinery**: deploys and publishes are direct actions by whoever
holds grants. Palantir shows the stronger **provenance and evaluation surfaces** (execution metrics with token
cost, deployment health with asset RIDs, citation/reasoning traces) but no git-style database branching and
no hard eval gate either (benchmark §9: "No hard eval-gated deployment in Palantir — verified absence").
Neither vendor displays a receipts ledger with forward-only undo handles, REJECT-SELF enforcement, or
human-only typed-confirm gates on the mutating actions Voyant classifies as `human-only` — that entire
layer is the Voyant delta on all five screens.

---

### 23 · databases

| Aspect | Databricks (human lane) | Databricks (agent lane) | Palantir (human lane) | Palantir (agent lane) |
|---|---|---|---|---|
| core surface | Lakebase (Postgres OLTP) console: branches list ("3 Branches", New Branch), branch overview (Computes · Roles & Databases · Child branches), Schema Diff modal; SQL editor + Data API with RLS; read-replica banner | Same console driven via CLI/API (`databricks postgres create-branch`); documented **agent branches with inherited permissions**; agent state/managed memory docs (`state-management`; managed agent memory Beta on Apps + Model Serving) | No OLTP database product. Closest: Foundry dataset object pages (Compare / Time Travel per `08-PALANTIR-BENCHMARK.md` §8 #5), transforms/Code Repositories for schema change | AIP agents act on the Ontology through tools; **no agent-isolated database branch concept found** — no equivalent to Lakebase agent branches |
| key controls | Create branch (name, auto-delete TTL 1h/1d/7d, parent, "branch data and schema" now vs **from a past point in time**), Protect branch, reset-from-parent, Schema Diff Base/Compare, compute size 8↔16 CU scale, Connect, Add Read Replica, per-row kebab | Branch create/reset/TTL via API; read-only queries under RLS through the Data API; copyable IDs (branch id `br-…`, endpoint id) for automation | Dataset rollback/time-travel on dataset pages `[inferred from benchmark]`; migration via transforms — no branch lifecycle dialog equivalent | Tool-scoped ontology actions only; no branch create/merge/TTL affordance |
| agent/automation affordances | Explicitly documented: git-style branching "version your database like code", **agent branches with inherited permissions**, PITR validated "in an isolated branch before applying to production"; scale-to-zero; Unity Catalog registration as read-only catalog; synced tables | Managed agent memory / state namespaces (Beta) give agents persistent state storage beside the database; automation of branch lifecycle is API-first | Foundry pipelines and schedules automate data movement; AIP agents get retrieval context (see 27) but no ephemeral DB lane | No documented agent-branch or agent-memory namespace surface `[unverified]` |
| approval/HITL gates | Branch **Protect** exists; no approval-workflow or typed-confirm dialog for merge/reset seen in screenshots or fetched docs — merge safety is branch-protection, not a gate `[unverified]` | Docs describe inherited permissions for agent branches; no DENY/audit receipt surface found | Foundry permissions + markings; governed write-back via Action Forms with validation (benchmark §8 #10); explicit approval gates `[unverified]` | Agents write only through governed tools with confirm-before-write (benchmark §8 #12) |
| observability/receipts/undo | Branch overview shows id, created-on, compute hours, data size, created-by; Schema Diff shows a real before/after diff; **no receipt ledger, no undo handle**; reset/merge history surfaces `[unverified]` | Per-call API logs only `[unverified]` | Dataset History/Health tabs (benchmark §8 #5) + audit logs; no forward-only receipt + undo-handle concept seen | No receipt surface found |

**Screenshot evidence:**
1. **Branches list** — https://docs.databricks.com/aws/en/assets/images/branches-table-394fc94c5100ce557c0e42d5b7c83131.png (from https://docs.databricks.com/en/oltp/projects/manage-branches).
   "3 Branches" header with **New Branch** button and search. Table columns: Branch (production marked DEFAULT, development, test with an hourglass TTL icon), Parent, Primary compute (8↔16 CU / 2↔4 CU with IDLE state pill), Storage, Created by (avatar), Compute last active (timestamps), and a per-row kebab menu.
2. **Create new branch dialog** — https://docs.databricks.com/aws/en/assets/images/create-branch-8ce4c0a5897c2ed46a35080473d73a93.png.
   Modal fields: Name, Auto-delete dropdown ("After 1 day"), Parent branch dropdown (production), then two radios — "Branch data and schema" (include data up to this moment) vs "Branch data and schema from a past point in time" (the PITR path). Copy says branches are created instantly and only use storage when changed. Cancel/Create.
3. **Branch overview** — https://docs.databricks.com/aws/en/assets/images/branch-overview-ceac706239c3263d38411d4265500a73.png.
   Header (DEFAULT badge) with **Create child branch**, **Protect**, More. Facts card: branch id with copy button, created-on, compute hours, data size, created-by. Tabs **Computes · Roles & Databases · Child branches**; Primary compute row shows SUSPENDED pill, endpoint id, size, Edit/Connect; footer banner offers Add Read Replica.
4. **Schema Diff modal** — https://docs.databricks.com/aws/en/assets/images/schema_diff_altered-c6f552032b50ebd2c4ca53d953fd5f07.png.
   Base selector (production DEFAULT + database picker) vs Compare selector (development) with a Compare button; below, a side-by-side SQL diff with removed lines (e.g. `name text`) versus added lines (e.g. `record_name text`, `description text`) and inline token highlights — a true before/after schema comparison.

**Voyant RFP delta:** Databricks is the CLONE target for the branch panel and PITR→branch flow, but Voyant
adds the gate layer they don't show: VOY-23-003 (agent branches with provenance + freshness), VOY-23-004
(drop-with-data and merge-to-production `human-only`, typed confirm), VOY-23-005 (restore validated in an
isolated branch, `Activar restore` `human-only`), VOY-23-007 (Data API + RLS shown per endpoint; production
endpoint creation `human-only`), VOY-23-008 (agent memory namespace table — where it lives, who reads/writes),
VOY-23-009 (agent reads + isolated branches + schema proposals only; production writes refused `fail-closed`
with denial receipt), VOY-23-010 (REJECT-SELF enforced twice, AC-AG-003), VOY-23-011 (one receipt per mutation,
undo = new receipt — no vendor shows this), VOY-23-001/006 (cost/health with `unavailable` fallbacks).
Palantir offers **no equivalent** for database branching/agent branches; that absence is itself the
RFP argument for screens 23 (VOY-23-012 honesty labeling applies to this claim).

---

### 25 · document-intelligence

| Aspect | Databricks (human lane) | Databricks (agent lane) | Palantir (human lane) | Palantir (agent lane) |
|---|---|---|---|---|
| core surface | Agent Bricks **Information Extraction** workspace: typed field schema (left) · document viewer Formatted/JSON (center) · extraction Output (right). Separate **Document Parsing** view with bounding boxes over source pages. **Evaluation run** dashboard: overall field accuracy, docs fully correct, per-field scores | Same workspace with a **Use Agent** button; "Genie Code recommendations" propose ranked schema fixes ("Fix with Genie"); `ai_extract` SQL function for pipeline use | **AIP Document Intelligence** (Beta): media-set browser, extraction run + **Output preview** (Preview/Raw, Evaluate button, Execution Metrics), bounding-box viewer with class legend; **PDF Markdown Extraction Evaluation** table with per-category scores + Reasoning popovers | One-click deploy of the configured extraction strategy **as a Python transform to a batch pipeline** over a media set (docs); AIP agents consume outputs downstream |
| key controls | Add field / Add instructions, Save and run extraction, Configuration versions (v4 shown), UI/JSON toggles, per-doc pagination (1/5), **Fix with feedback: "Is this response correct? Yes / Fix it"**, eval run + version selectors | Agent proposes field values and schema edits; human keeps the fix/verify buttons | Strategy cards (**Traditional extraction** vs **Generative AI**), start/end page, Preprocess document toggle, Extraction type (OCR vs Layout-aware OCR), languages, Crop table, system + user prompt editors, model-API picker (vendor registry), Run; config drafts stored locally (up to 10) | Agent lane = deploy-as-transform + programmatic runs; no separate agent authoring UI found |
| agent/automation affordances | "Use Agent" converts the workspace into an agent-driven loop; Genie recommendations are agent-authored suggestions ranked by documents affected; extraction callable as SQL function in jobs | Automation runs through jobs/SQL; eval dashboards version results | Deploy-as-Python-transform is the automation seam; evaluation results (quality, speed, token cost per docs) compare strategies before deploy | Batch pipelines over media sets run unattended once deployed |
| approval/HITL gates | The **fix-with-feedback** loop is a human correction step, but no approval gate for publishing a schema or promoting an extraction config was seen; no gold-label concept found `[unverified]` | Nothing prevents an agent from running and returning extraction output; no DENY surface seen | No gold-label or approval gate seen in Document Intelligence; configs live in the browser, not a governed registry | Transform deployment is one click — no visible approval gate `[unverified]` |
| observability/receipts/undo | Evaluation dashboard is the strongest observed artifact: 97.4% overall field accuracy (+4.7pp), 4/15 docs fully correct, per-field score table with type chips and clickable mismatch drill-down; extraction versions counter; **no receipts/undo** | Fix recommendations trace issues to fields + doc counts | Output preview carries **Execution Metrics** (execution time, input/output/total tokens) + output timestamp; evaluation table scores categories with Reasoning tooltips; **no receipts/undo** | Transform logs exist in Foundry; no receipt ledger found |

**Screenshot evidence:**
1. **Information Extraction workspace** — https://docs.databricks.com/aws/en/assets/images/abie-build-ui-4601562a503ddb63d9ada43f1bc0c9fe.png (from https://docs.databricks.com/aws/en/agents/agent-bricks/info-extraction).
   "extract-contracts · Information Extraction" with Configuration v4 (UI/JSON), Add field/Add instructions, typed schema entries with descriptions, center doc viewer (Formatted/JSON) over a services agreement, right Output panel with JSON result and **"FIX WITH FEEDBACK — Is this response correct? Yes / Fix it"**; top-right **Use Agent** and Versions.
2. **Evaluation run dashboard** — https://docs.databricks.com/aws/en/assets/images/abie-eval-overview-5d01fcf4f6d0875e3b58d6262b8a35eb.png.
   Overview cards (overall field accuracy 97.4% +4.7pp; documents fully correct 4/15); **"Genie Code recommendations — 4 issues, ranked by how many documents they affect"** with a Fix-with-Genie button and ranked issue list; Per-field scores table (typed fields with percentage scores, low scores highlighted, click-through to mismatching documents).
3. **Document Parsing view** — https://docs.databricks.com/aws/en/assets/images/document-parsing-ui-4c47be165e3acdb8fd32aaca58dfe56b.png (from https://docs.databricks.com/aws/en/agents/agent-bricks/document-parsing).
   Source image with colored bounding boxes (red labels such as Invoice no/Seller/Client/ITEMS, teal value boxes) over an invoice; right pane mirrors the parse as Formatted/JSON output with the items and summary tables reproduced; **Use Agent** button.
4. **AIP Document Intelligence — output + bounding boxes** — https://www.palantir.com/docs/resources/foundry/document-intelligence/bounding_boxes.png (from https://www.palantir.com/docs/foundry/document-intelligence/overview).
   Media-set thumbnails at left; center page viewer with colored boxes labeled by class; right **Output preview** (Preview/Raw toggle, **Evaluate** button) showing Execution Metrics (execution time, input/output/total tokens), a class legend (List/Text/Image/Header/Title/Table/Unknown), and the extracted block stream with matching colored outlines.
5. **AIP Document Intelligence — configuration** — https://www.palantir.com/docs/resources/foundry/document-intelligence/ui_preview.png.
   Left media-set browser over PDFs; center viewer with zoom/search; right **Configuration** panel: "save up to 10 configurations stored locally in this browser", Draft with Discard/Save, strategy cards **Traditional extraction vs Generative AI**, start/end page, Preprocess document toggle, Extraction type (OCR / Layout-aware OCR), Languages, Crop table toggle, system + user prompt editors, model-API picker, Run button.
6. **Extraction evaluation table** — https://www.palantir.com/docs/resources/foundry/document-intelligence/evaluation.png.
   "PDF Markdown Extraction Evaluation" with Category/Score/Details columns (Overall Score, Section Headers, Lists, Tables, Figures/Charts, Code Blocks, Forms, Equations — several scored 0) and an info-icon **Reasoning** popover explaining a score in prose.

**Voyant RFP delta:** Both vendors are strong on extraction UX but **weak on the same layer: human-only
approval, PII policy gates, and receipts** — the honest gap both share. Voyant closes it with VOY-25-002
(schema publish `human-only`; agent = proposal only), VOY-25-004/005 (review queue where the agent proposes
and the human verifies/corrects; **gold-label approval `human-only`** with REJECT-SELF — no vendor shows
anything like it), VOY-25-006 (PII detection/redaction enforced on output; policy change `human-only`, values
never rendered), VOY-25-007 (output routing receipted + lineage-linked), VOY-25-008 (agent lane limits),
VOY-25-009 (REJECT-SELF ×2, AC-AG-003), VOY-25-010 (receipts + undo = new receipt), VOY-25-011 (honest
states `BAJO`/`FALLÓ`/`unavailable`), VOY-25-001/003 (source volumes + parse queue with per-doc confidence —
closest vendor analogue is the eval dashboards above, which measure accuracy but do not gate anything).
Databricks' fix-with-feedback and Palantir's Evaluate button are the CLONE seeds for VOY-25-004.

---

### 26 · models-serving

| Aspect | Databricks (human lane) | Databricks (agent lane) | Palantir (human lane) | Palantir (agent lane) |
|---|---|---|---|---|
| core surface | **Model registry** (MLflow "New Model Registry UI": stages deprecated → aliases such as `champion` + tags such as `quality_gate passed/failed`, `Approved`, `In-Review`; version page with Source Run link, activity log, **Promote model**) + **Serving** console: Create serving endpoint (name immutable, URL preview), endpoint config editor | Registry and endpoints driven via fluent APIs/REST; **creator identity = caller** (docs advise a service principal); `traffic_config` routes with served-model names (docs use current/challenger naming) | **Modeling objectives**: train → model submission → deploy as **batch**, **live**, or **Python transform**; **Direct deployments** without an objective. Live deployment object: Overview/Configuration/Logs/Metrics + Details/Query/Telemetry | Models publishable as ontology functions (function-publish flow in Manage Models); AIP agents call deployed models as tools |
| key controls | Served entities: Entity + Version + **Traffic (%)** (100 shown) with Add served entity; AI Gateway section (Preview); Route optimization (immutable after creation); Tags; Edit configuration with cancel-update; zero-downtime config updates (docs: 10–25 min; failed update keeps active config) | Traffic split and served-model routes settable via API; UC grants (USE CATALOG/SCHEMA/EXECUTE) validated at create/update | Live deployment **Configuration**: min/max replicas, schedule overrides toggle, request concurrency limit, autoscaling config, CPU/GPU/memory requests+limits, environment variables, sources; **Start deployment / Stop deployment / Update**; Query live deployment (JSON in → JSON out with run time) | Batch/live/transform deployment modes callable programmatically `[inferred]` |
| agent/automation affordances | Agents can run predictions against endpoints; managed agent memory on Model Serving (Beta); registry automation via aliases/tags | Service-principal identity makes agent deploys attributable; AI Gateway monitors/protects traffic | Batch deployments for scheduled scoring; model as ontology function feeds apps/agents | Agents consume models as tools/functions; no agent deploy lane found |
| approval/HITL gates | No approval gate seen on Create/Update serving endpoint — deploy authority = UC grants + creator identity; **no typed confirm, no human-only classification visible** `[unverified]` | Same API authority; no DENY/audit receipt surface found | **Start deployment** is a direct button; no approval gate seen on model deployment; Foundry security roles govern who may press it | No approval gate found. **Neither vendor has a hard eval gate** — benchmark §9 records "No hard eval-gated deployment in Palantir — verified absence" |
| observability/receipts/undo | MLflow version page activity log + Source Run lineage; AI Gateway monitoring; endpoint latency/error metrics documented `[unverified in screenshots]`; no receipts/undo | API logs only `[unverified]` | Best observed observability of the two: **Metrics** tab (running vs target replicas, scaling deficit, queued/submitted jobs charts), Logs, Telemetry, **Deployment health** (model load successful, shared secret read, model asset + version RIDs), Release details (release, submission link, dependency versions), runtime profile, service identifier + target RID; Query panel returns Success + run duration. No receipts/undo | Same deployment telemetry readable by agents `[inferred]` |

**Screenshot evidence:**
1. **Create serving endpoint** — https://learn.microsoft.com/en-us/azure/databricks/_static/images/machine-learning/create-endpoint.png (from https://learn.microsoft.com/en-us/azure/databricks/machine-learning/model-serving/create-manage-serving-endpoints).
   Sections: General (Name field with "cannot be changed after creation" + URL preview), Served entities (Entity details card: Entity dropdown, Version dropdown, **Traffic (%) = 100**, "Add served entity"), AI Gateway (Preview) with monitor-and-secure copy, Route optimization checkbox ("cannot be changed after endpoint creation"), Tags. No approval widget anywhere on the form.
2. **Live deployment Configuration** — https://www.palantir.com/docs/resources/foundry/manage-models/configure-modeling-direct-deployment.png (from https://www.palantir.com/docs/foundry/manage-models/create-a-model-deployment).
   Foundry ML "Chat Completion Model" object with tabs Overview/Live deployment/Experiments/Evaluation/Details and sub-tabs Overview/Configuration/Logs/Metrics. Configuration shows Scaling (min/max replicas, schedule overrides toggle), request concurrency limit, autoscaling config disclosure, Resources (CPU request, GPU Set, Memory request+limit), environment variables, Sources; **Start deployment** button top-right, Update button bottom-right, Query live deployment drawer.
3. **Live deployment Metrics + query console** — https://www.palantir.com/docs/resources/foundry/manage-models/model-deployment-metrics.png.
   Metrics sub-tab: time-range picker, container/replicas filters, **Stop deployment**; charts "Running vs target replicas", "Scaling deficit", "Snapshot of queued jobs", "Submitted jobs". Bottom **Query live deployment** drawer: Input JSON with Run/Code-snippet buttons, Output JSON, "Success (ran in 4.807s)".
4. **Live deployment Details** — https://www.palantir.com/docs/resources/foundry/model-integration/tutorial_live_deployment_details.png (from https://www.palantir.com/docs/foundry/model-integration/tutorial-productionize).
   Modeling objective "House Price Prediction Objective" → Deployments → Live deployment (green check), tabs Details/Query/Telemetry. Deployment health (model load successful, shared secret read, model asset + version RIDs), Release details (release 1.0, model submission link, model dependency versions), Runtime configuration (replica/resource profile), Live details (service identifier, target alias, target RID), Deployment information (name, description, **Environment: Production**, type Live, updated/created).

**Voyant RFP delta:** Cluster question "who approves deploys" has the same answer at both vendors: **nobody —
grants decide**. Voyant's answer is the differentiator: VOY-26-005 (deploy/rollback/retire `human-only` with
typed confirm; agent = proposal only), VOY-26-006 (traffic-split/canary changes `human-only`), VOY-26-004
(deploy wizard proposal-first with observation window — Databricks traffic % is the CLONE seed for the
canary UI), VOY-26-002 (**CRUCIBLE eval gate: a FAIL blocks deploy `fail-closed` for humans too** — benchmark
records this as absent everywhere), VOY-26-001 (registry lineage to `08-evals` runs + who-trained provenance;
Palantir's RID/release cards are the CLONE seed), VOY-26-003 (endpoints with `unavailable` honesty),
VOY-26-007/008 (feature-store `STALE` as text; cost per endpoint → budgets 12), VOY-26-009/010 (agent
proposals + REJECT-SELF ×2, AC-AG-003), VOY-26-011 (receipts; rollback = inverse receipt, never a rewrite),
VOY-26-901…905 (Training runs panel `spec-only · gap`; candidate versions enter the registry with CRUCIBLE
**pending** — never auto-pass; start-training `human-only`; REJECT-SELF on training; receipts per proposal).
MLflow registry screens (aliases/tags/Promote model) are documented but **[unverified]** — no registry
screenshot was viewed in this study.

---

### 27 · retrieval-ai-functions

| Aspect | Databricks (human lane) | Databricks (agent lane) | Palantir (human lane) | Palantir (agent lane) |
|---|---|---|---|---|
| core surface | **AI Search** (Vector Search successor) create-index UI + catalog; **AI Functions** catalog in SQL: task-specific functions (document parsing, entity extraction, classification, sentiment) plus general `ai_query`; UC permissions gate which functions an org can use | Direct Vector Access indexes via REST/SDK (not creatable in UI); Delta Sync indexes sync incrementally from source tables; `ai_query` callable from SQL/jobs/agents | Retrieval is configured **on the agent**: AIP Agent Studio retrieval-context editor (Ontology context · Document context · Function-backed context) and citations settings (custom citation prompts per context type) | Retrieval context "is deterministically run with **every** new user message" (docs) and injected into the LLM; citations surface in agent answers |
| key controls | Create AI Search index: name (catalog.schema), Index type (**Hybrid** "Recommended" vs Full-Text), primary key, Embeddings (Compute vs Use existing; source column; embedding-model picker; Save computed embeddings toggle), endpoint picker, **Sync mode: Triggered vs Continuous** with explicit staleness + cost copy; Advanced settings | Sync-now and rebuild via API; index management scripted | Retrieval mode (**Relevant objects** semantic search vs fixed object set), **Number of returned objects**, vector embedding property on object types, custom citation prompts (ontology/object-query/function-backed) | Same controls editable in agent edit mode (docs: retrieval context options shown in edit mode) |
| agent/automation affordances | Agents can build/rebuild indexes and run retrieval through granted tools; task AI functions run in pipelines; UC permissions restrict function access per principal | REST/SDK-first surface is genuinely agent-natural | Per-message deterministic retrieval = predictable agent grounding; function-backed context turns agent tools into retrievable context | Agents already answer with sources (see screenshot) — the closest vendor analogue to Voyant's citations-or-refuse |
| approval/HITL gates | No publish/approve gate seen on index create or function use — UC permissions are the only control; **no human-only publish flow found** | Same via API; no DENY/audit surface found | No publish gate seen on retrieval config or citation settings; agent permissions govern | No approval gate found |
| observability/receipts/undo | Sync mode copy honestly warns "search results may be stale between syncs" (Triggered) and "costs more due to always-on compute" (Continuous) — good honesty UI; no receipts/`audit_id` surface found | API logs only `[unverified]` | **Reasoning trace panel** is the standout: User query + Application state, Ontology context (object type, retrieval mode, returned-object count, object preview with Show more), Prompt instructions; answer carries inline numbered citation chips + "Sources (N)" list linking each to an ontology object. No receipts/undo | Agents can read the same reasoning trace (`[inferred]`) |

**Screenshot evidence:**
1. **Create AI Search index** — https://docs.databricks.com/aws/en/assets/images/create-index-form-3f6c741c3e0a6254322f530b055d9296.png (from https://docs.databricks.com/aws/en/ai-search/create-ai-search).
   Three sections with left-rail explanations: Index structure (name with catalog/schema picker, **Index type: Hybrid "Recommended" vs Full-Text** with plain-language trade-offs, primary key), Embeddings (Compute embeddings vs Use existing embeddings cards, source-column dropdown, embedding-model picker, Save computed embeddings toggle), Compute resources (endpoint picker, **Sync mode: Triggered ("may be stale between syncs") vs Continuous ("stay up to date within seconds… costs more")**), Advanced settings disclosure, Cancel/Create.
2. **Citations + reasoning trace** — https://www.palantir.com/docs/resources/foundry/chatbot-studio/citations-ontology-context-example.png (from https://www.palantir.com/docs/foundry/agent-studio/citations).
   Agent chat answer carrying inline numbered citation chips and a **"Sources (2)"** expandable list of linked ontology objects, with View reasoning/Copy actions; right rail shows the agent card with Overview/Tools/**Reasoning** tabs and a vertical trace: User query (+ Application state with filtered transcript objects), **Ontology context** (object type, Retrieval mode "Relevant objects", Number of returned objects 5, retrieved object preview with Show more), Prompt instructions.

**Voyant RFP delta:** Palantir's Sources + reasoning trace is the CLONE target for VOY-27-003/009, but Voyant
hardens it: answers **without retrievable citations are refused** (VOY-27-009), per-chunk citations carry
id + source + score, and AEGIS-masked fields render `[MASKED]` in both lanes (VOY-27-003). The function
catalog gap is explicit: Databricks has AI Functions but **no policy class per function** (VOY-27-004/005 —
each function carries a policy class as data and usage receipts link the ledger); Palantir has **no function
catalog at all** (function-backed context is the nearest thing — no equivalent surface). VOY-27-007 makes
`Publish function`, index delete and policy-class change **`human-only`** with REJECT-SELF (AC-AG-003) —
neither vendor gates these. VOY-27-001/002 demand honest freshness with `unknown ≠ 0` semantics and rebuild
history (Databricks' stale-sync copy is a partial CLONE seed); VOY-27-006 surfaces the embedding-pipeline
stages **plus the schedule gap** (`runner spec-only · gap`, parity 19) on the screen itself; VOY-27-008 gives
the agent lane build/rebuild/retrieval with a receipt per call; VOY-27-010 (receipts with `audit_id`);
VOY-27-011 (policy-store outage → fail-closed banner, AEGIS deny-overrides); VOY-27-012 (`STALE` + `Offline`
badge disabling mutating controls).

---

### 28 · app-studio

| Aspect | Databricks (human lane) | Databricks (agent lane) | Palantir (human lane) | Palantir (agent lane) |
|---|---|---|---|---|
| core surface | **Databricks Apps**: app detail with left nav (Overview · Authorization · Deployments · Logs · Environment · Insights Beta · Settings), app status (Running + public URL + Active), Source path, Deployment card with per-stage log; Git-based authoring via bundles + GitHub Actions CI/CD (`databricks.yml` prod target with explicit host + `root_path`, `git_source`) | Apps host agent UIs (managed agent memory Beta on Apps); deploy automation through bundles/API with service principals | **Workshop** module editor (Files → New > Workshop module; module inherits project/folder permissions): layout sidebar + canvas + widget config; **Versions dialog** (publish/revert/duplicate, auto-publish toggle) and **changelog diff panel** (benchmark + grounding research, fetched 2026-12-15) | AIP agents embeddable in Workshop modules `[inferred]`; widget variables decouple inputs/outputs for automation |
| key controls | Deploy button (with dropdown), **Inspect deployed code**, Authorization surface, Environment vars, Logs, Share; app metadata rail (creator, created/updated, App ID, description, tags) | Bundle targets + GitHub Actions make deploys scriptable end-to-end; no notebook runtime (gap noted in specs) | Widget setup (input/output variables), Set layout, module header/pages/sections, **Publish this version / Revert to this version**, changelog range diff (additions/deletions/changes/moves with JSON diffs); Check access panel (Viewer/Editor + org & marking requirements) | Module interface variables expose agent-callable surface `[inferred]`; commands/app pairing for cross-app automation |
| agent/automation affordances | CI/CD is first-class: bundle deploy from Git on merge; apps are the natural host for Voyant-style agent slots | Service principals auto-managed; no secrets in UI per docs | Changelog + revert enable safe WIP iteration ("dev on live apps without exposing WIP"); tutorial module shows action buttons (Resolve Alert, De-escalate) driving ontology writes | Agent slots inside modules `[inferred]` — closest thing to VOY-28-006 at either vendor |
| approval/HITL gates | No approval gate seen on Deploy — Authorization grants decide; no typed confirm for prod deploy `[unverified]` | Same via API | No approve-to-publish gate seen; **Check access** + markings gate who may edit/view; write-back actions validated (benchmark §8 #10) | No approval gate found |
| observability/receipts/undo | Deployment card is the best deploy receipt-like surface seen at either vendor: timestamped per-stage log with checks (Stopped app → Source code downloaded → App spec loaded → Packages installed → App built → App started) + "Last deploy completed … ago"; Insights Beta. **No receipt ledger; rollback availability not shown** `[unverified]` | Bundle history via CLI/API `[unverified]` | Changelog diffs + revert-to-version = a version-level undo, but **not forward-only receipts**; versions carry timestamps/editor/description | Changelog readable by editors |

**Screenshot evidence:**
1. **Databricks Apps — app detail after deploy** — https://docs.databricks.com/aws/en/assets/images/hello-world-app-details-after-deploy-e52209e570f4216e3e2cfb0117336621.png (from https://docs.databricks.com/aws/en/dev-tools/databricks-apps/deploy).
   App "gradio-hello-world": left nav Overview/Authorization/Deployments/Logs/Environment/Insights Beta/Settings; App status card (Running pill, app URL, Status: Active) + Source workspace path; **Deployment card with a green-checked, timestamped stage log** (stopped → source downloaded → spec loaded → packages installed → built → started), "Last deploy completed 37 minutes ago", **Inspect deployed code** button; right rail About the App (creator, created/updated, App ID, editable description, Tags); Share + Deploy buttons.
2. **Palantir Workshop — published module** — https://www.palantir.com/docs/resources/foundry/workshop/getting-started-workshop_getting_started_step_6.png (from https://www.palantir.com/docs/foundry/workshop/getting-started).
   "Flight Alert Inbox" module: Filters panel (status/priority checkbox facets with counts, flight-date histogram + date range), Table widget (Title/Flight Date/Rule Name/Category/Priority/Status columns with pill badges "Pending Triage"), Alert Details panel with **Resolve Alert** action button, Overview/Properties tabs, stats card, honest error states ("Insufficient permissions, or no data" / "Failed to load data" with Display-error-details links), a **De-escalate** action button, and an embedded Passenger Statistics widget.

**Voyant RFP delta:** Databricks' timestamped deploy stage log is the CLONE seed for VOY-28-002 (Git commit →
build → deploy stages with per-stage results, versions and **rollback availability**), and Palantir's
changelog/revert is the seed for versioning — but **neither writes forward-only receipts with `audit_id`**,
which is VOY-28-009 (rollback = a **new** receipt, never a silent revert). The gate layer is again the delta:
VOY-28-008 (deploy to production, binding grants, auth changes, app delete all `human-only`, agent drafts and
proposes only, REJECT-SELF ×2 per AC-AG-003), VOY-28-004 (OIDC/SSO binding + auto-managed service principals,
auth changes `human-only`, zero secrets in any state — Databricks' auto-managed principals are the seed),
VOY-28-005 (governed data bindings with mode + AEGIS policy class per dataset/element, grants `human-only`),
VOY-28-001 (apps list with cost per app and icon+text status LIVE/DRAFT/PAUSED), VOY-28-003 (runtime logs with
the `spec-only · gap` disclosed where the stream is not wired), VOY-28-006 (**agent embedding slots** — which
apps host a YACHAQ.AI slot and which tools it may drive; Palantir agent widgets are the nearest analogue
`[inferred]`), VOY-28-007 (template gallery instantiating **drafts** with receipts, never unreviewed live
apps), VOY-28-010 (policy-store outage → degraded fail-closed banner disabling deploy/bindings/auth),
VOY-28-011 (JWT↔X-Tenant-ID mismatch → hard 403 denial card with request id), VOY-28-012 (`Offline` badge
disabling mutating controls while last deploy stages stay readable and timestamped).

---

## Sources (fetched 2026-12-16)

- docs.databricks.com/en/oltp/projects/branches · /manage-branches · databricks.com/product/lakebase ·
  databricks.com/blog/database-branching-postgres-git-style-workflows-databricks-lakebase (branching, PITR→branch, agent branches, TTL)
- docs.databricks.com/aws/en/machine-learning/model-serving/serve-multiple-models-to-serving-endpoint ·
  /create-manage-serving-endpoints · learn.microsoft.com/.../model-serving/create-manage-serving-endpoints (traffic routes, zero-downtime updates, UC grants, creator identity)
- mlflow.org/docs/latest/ml/model-registry/workflow · /registry (stages → aliases + tags, Promote model, version activity log)
- docs.databricks.com/aws/en/agents/agent-bricks/info-extraction · /intelligent-document-processing ·
  /document-parsing · /large-language-models/ai-functions · /ai-functions-uc-permissions (extraction workspace, evals, `ai_extract`, `ai_query`, UC gating)
- docs.databricks.com/aws/en/ai-search/create-ai-search · /vector-search/* (index types, embeddings, sync modes)
- docs.databricks.com/aws/en/dev-tools/databricks-apps/deploy · /cicd-github-actions · /resources (app console, bundles, GitHub Actions)
- palantir.com/docs/foundry/document-intelligence/overview · /workshop/getting-started ·
  /manage-models/create-a-model-deployment · /model-integration/tutorial-productionize ·
  /agent-studio/retrieval-context · /agent-studio/citations (AIP DI, Workshop, model deployment, retrieval context, citations)
