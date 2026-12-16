# CR1 — Agent & Mission Surfaces: Databricks + Palantir vs Voyant

**Type:** competitive screen study — research only, no code. **Date:** 2026-12-16.
**Scope:** Voyant screens `00-shell-navigation`, `01-mission-control`, `07-agents-mcp-capsules`, `08-ml-evals`, `24-agent-ops` — human lane and agent lane.

**Method.** Live web search per surface → vendor docs/product pages fetched 2026-12-16 → **25 vendor UI screenshots downloaded and every one visually inspected** (local copies `cr1_*.png`, session temp dir, not committed). Each screenshot below is described only from what is visible in the image. Claims not backed by a viewed image or fetched page are marked `[unverified]`.

**Honesty rules.** Per `VOY-UIUX-D-02` no LLM model-brand strings are written in this document; where a vendor UI literally displays them we say "brand strings present". Vendor product names (Unity Gateway, MLflow, Agent Bricks, AIP, Foundry, Agent Manager, AIP Chatbot Studio, AIP Evals, Audit Explorer) are used as-is. No raw hex values appear here: Databricks screenshots are cited by their docs page (their asset URLs carry content hashes), Palantir screenshots by direct asset URL. Anything not findable is marked `[unverified]`, never guessed.

## 0 · Map — screens to vendor clusters

```mermaid
graph LR
  S00[00 shell] --> DBX00[DBX workspace rail + quick search]
  S00 --> PLTR00[PLTR app chrome + catalog search]
  S01[01 mission control] --> DBX01[DBX jobs runs + dashboards]
  S01 --> PLTR01[PLTR Agent Manager sessions]
  S07[07 agents + MCP] --> DBX07[DBX Agent Bricks + gateway MCP]
  S07 --> PLTR07[PLTR AIP Chatbot Studio]
  S08[08 ml evals] --> DBX08[DBX MLflow eval monitor]
  S08 --> PLTR08[PLTR AIP Evals]
  S24[24 agent ops] --> DBX24[DBX Unity Gateway usage + budgets]
  S24 --> PLTR24[PLTR Audit Explorer]
```

## 0b · Verdicts at a glance (detail per screen below)

| Screen | Human lane winner today | Agent lane winner today | Voyant position |
|---|---|---|---|
| 00 shell | Databricks — workspace rail + ⌘P search across all surfaces | Palantir — versioned artifacts, Preview/Raw, slash tool refs | Palette + typed-confirm freeze (VOY-UIUX-F-00-04/06) unseen at either vendor |
| 01 mission | Databricks for fleet-wide runs forensics; Palantir for per-session depth | Palantir — session debugger with persisted capability flags | Close gaps G1–G4, then exceed both |
| 07 agents | Palantir — Chatbot Studio editor UX | Databricks — MCP tool spans + CLI lifecycle | Eval-gated activation is our edge (F-07-02) |
| 08 evals | Databricks — breadth (judges, labeling, compare deltas) | Databricks — run-scorer + embedded AI analysis | J3 gate + tune-run immutability = exceed |
| 24 ops | Databricks — usage analytics + budget enforcement | Databricks — system tables + OTEL spans | Anomaly feed + fail-closed UX = exceed |

### 00 · shell-navigation

| Aspect | Databricks (human lane) | Databricks (agent lane) | Palantir (human lane) | Palantir (agent lane) |
|---|---|---|---|---|
| core surface | Workspace shell: left rail (Workspace · Catalog · Jobs & Pipelines · Compute · Discover · Marketplace; Analytics; Lakehouse; Data Engineering; AI/ML incl. AI Gateway · Experiments · Models · Serving) + top search | No dedicated agent shell; agents appear as catalog entries (Agents, Genie Agents) and a CLI lifecycle (`agentbricks init → tools add → memory bind → dev → deploy`) | Foundry app chrome per app: File/Help menus, breadcrumbs, icon rail; Chatbot Studio home = catalog with search box | Same artifacts addressed via AIP tool calls; editor exposes Preview/Raw style raw views `[unverified]` machine-nav API |
| key controls/buttons | ⌘P search, New, workspace switcher, environment badge, app grid, avatar | CLI verbs; per-run "Send feedback" | "Search chatbots…", + New AIP Chatbot, Help, star favorites, view chips Recents · Created by me · Favorites · All | Slash-mention of tools and variables inside the prompt editor |
| approval/HITL gates | None visible in shell; budget admin lives under Governance | None visible | Version badge (v7.0) + publish flow in editor; save-view-publish per docs `[unverified]` | Capability flags persisted in session state (see 01) |
| observability (traces/cost/evals) | Rail entry points to AI Gateway + Experiments + Serving | Traces reachable per agent run | Per-app usage tab per docs `[unverified]` | Session stats header on Agent Manager sessions |
| receipts/audit/undo | Undo/redo inside editors only | Trace IDs per run | Undo/redo + version badge in editor; audit searches self-logged in Audit Explorer | Raw session event streams |

**Screenshot evidence:**

- **cr1_dbx_runs_unified.png** — source: https://docs.databricks.com/aws/en/jobs/monitor — Workspace shell fully visible: left rail with AI/ML group (Playground · Agents · AI Gateway · Experiments · Features · Models · Serving), top search, environment badge, avatar. The shell IA is catalog-centric; no freeze/kill or command-palette control is visible anywhere in the chrome.
- **cr1_pltr_chatbot_home.png** — source: https://www.palantir.com/docs/resources/foundry/chatbot-studio/aip-chatbot-studio-home.png — Catalog home with "Search chatbots…", green + New AIP Chatbot, Help; view chips Recents / Created by me / Favorites / All; resource table columns RESOURCE · CREATED BY · LAST MODIFIED. Provenance and favorites are first-class in the shell.
- **cr1_pltr_agent_studio.png** — source: https://www.palantir.com/docs/resources/foundry/chatbot-studio/system-prompt.png — Agent editor chrome: File/Help menus, favorite star, version badge "v7.0", undo/redo pair, View ▶ preview button, left icon rail. Model dropdown shows brand strings; Instructions editor references tools and variables via "/" mentions; Temperature slider 0–1; live chat preview at right.

**Voyant RFP delta:**

- Covered: command palette and typed shortcuts (VOY-UIUX-F-00-04 ⌘K, -05 agent-rail composer, -07 stream pause, -08 go-to nav), Global Freeze with typed confirmation (VOY-UIUX-F-00-06), zero raw hex tokens (AC-00-008).
- ADD: shell-level command palette that also accepts agent-lane navigation with a receipt per command — neither vendor shell shows any palette or global destructive control in these screenshots. Freeze/kill as a shell primitive is `[unverified]` at both vendors, so ship it as spec'd.
- EXCEED: keep the zero-model-brand policy (VOY-UIUX-D-02) — both vendors leak brand strings into chrome and legends; and the Offline/degraded shell badge (VOY-24-012) has no vendor precedent in any of the 25 screenshots.

### 01 · mission-control

> Cluster note: the brief maps 01 to Palantir Mission Control / forward-deployed ops plus Databricks dashboards and jobs monitoring. **Honesty:** Palantir's public "Mission Control" evidence is a public-safety training PDF and Apollo deployment material; no current Mission Control UI screenshot was findable, so Palantir fleet-board cells are `[unverified]` and the evidenced live-ops surface is **Agent Manager session debugging**.

| Aspect | Databricks (human lane) | Databricks (agent lane) | Palantir (human lane) | Palantir (agent lane) |
|---|---|---|---|---|
| core surface | Jobs & Pipelines → Runs: unified runs list with status histogram and top-5 error-code panel; job run Graph/Timeline/List per task | Coding-agent dashboard (sessions, subagents per session) + agent traces | Agent Manager session debugger: timeline swim-lanes Events · Actions · Resources; tabs Session · Trace · Logs; fleet mission board `[unverified]` | Session event stream (sessionCreated, finish-response, finish-tool …); Preview/Raw session views |
| key controls/buttons | Filters (Name, Jobs/Pipelines, Run as, Run status, Run ID, Error code), Create, per-row kebab, Send feedback | Per-span drilldown into tool calls | Event-type filter, date range, event pager, "7 of 117 events", search event names/types | Expander per event; raw context panes |
| approval/HITL gates | None visible — scheduler-launched runs with Run-as identity | None visible | Capability flag persisted in session state (`canApproveSplit false` in the viewed session) + Created by attribution | Agents cannot flip their own capability flags in this view |
| observability (traces/cost/evals) | Per-task duration/status/insights/depends-on; error taxonomy panel (161,909 errors counted); freshness stamps | Session counts, token usage per agent | Session header: total tokens · model calls · compute seconds · prompt-caching %; Trace spans; Logs tab | Trace spans across model calls and compute |
| receipts/audit/undo | Immutable run history with Run-as identity; no undo affordance seen | Trace IDs link runs to traces | 117-event session log with Updates column; no undo seen | Event feed is append-only |

**Screenshot evidence:**

- **cr1_dbx_runs_unified.png** — source: https://docs.databricks.com/aws/en/jobs/monitor — Unified Runs list: status histogram (Failed/Skipped/Succeeded), "Top 5 error codes" panel with counts and bars (RunExecutionError, UnauthorizedError, InvalidRunConfiguration, MaxConcurrentRunsExceeded, ResourceNotFound), table columns Start time · Name · Type · Run as · Launched · Duration · Status · Error code · Run parameters. Failure taxonomy at fleet level is the strongest jobs-monitoring evidence found.
- **cr1_dbx_jobs_list.png** — source: https://docs.databricks.com/aws/en/jobs/monitor — Job run List tab: per-task Status (one red Failed row), Type (Python/R script, For each), Duration, Insights chip, Depends-on chips. Task-level failure and dependency visibility in one table.
- **cr1_dbx_jobs_timeline.png** — source: https://docs.databricks.com/aws/en/jobs/monitor — Timeline tab: Gantt bars per task with dependency arrows, durations 13m 3s down to 7.3s, a loop badge on the For-each task, a lightbulb insight badge on one task.
- **cr1_pltr_session_debug.png** — source: https://www.palantir.com/docs/resources/foundry/agent-manager/session-debugging.png — Session debugger: header with agent, start context, Created by, Private badge, and stats (2.1K total tokens · 3 model calls · 2.1 compute seconds · 19% prompt caching). Swim-lane timeline (Events/Actions/Resources); "Showing 7 of 117 events" table with Update counters; Session view Preview/Raw toggle; artifact fields include `orderId` and a persisted capability flag (`canApproveSplit false`); tool runs listed with names; final decision message with unit-level allocation. The closest vendor analogue to Voyant's session inspector — and its approval state is data, not chrome.
- **cr1_pltr_session_trace.png** — source: https://www.palantir.com/docs/resources/foundry/agent-manager/session-trace.png — Trace tab: multi-column span waterfall (workload-active, function execution, user code, POST compute spans, model-call spans with brand strings) on a 20s/40s/1m/2m axis. Infra-raw spans rather than structured agent steps — Voyant's per-step context panel can exceed this.

**Voyant RFP delta:**

- Covered: fleet feed, session inspector, freeze/kill/forensics intent (VOY-UIUX-F-01), typed-confirm freeze (VOY-UIUX-F-00-06).
- Must close code gaps: **G1** session persistence API (list/snapshot/replay/context-window), **G2** evidence-pack composition + signature endpoint, **G3** approvals `amend` route, **G4** server-side transactional global freeze. Palantir already persists full session state (117 events, capability flags) and Databricks persists full run history — a spec-only session store is visibly behind both.
- ADD: per-span cost and tokens in the inspector (Databricks trace detail shows cost in the header and per-span cost — see 08 evidence), guardrail spans rendered inline (Databricks spans include input/output guardrail steps), and persisted approval-capability flags on session objects (Palantir pattern) mapped to Voyant approval receipts.
- EXCEED: Global Freeze as one server-side transaction with typed confirmation and a freeze receipt (G4), plus the signed evidence pack (G2) — no equivalent control surface appeared in any screenshot.

### 07 · agents-mcp-capsules

| Aspect | Databricks (human lane) | Databricks (agent lane) | Palantir (human lane) | Palantir (agent lane) |
|---|---|---|---|---|
| core surface | Agent Bricks lifecycle (Build · Ground · Deploy · Evaluate · Govern · Learn); MCP catalog inside Unity Gateway | Tool execution spans `execute_tool <server>.<tool>` with errors and durations; prebuilt tool registry (`system.ai.*`); CLI scaffold/deploy | AIP Chatbot Studio (renamed from Agent Studio, Apr 2026): home catalog + agent editor; Agent Builder beta and Agent Manager GA per docs `[UI unverified for Agent Builder]` | Preview/Raw panes; agents invoke the same ontology tools |
| key controls/buttons | `agentbricks init / tools add / memory bind / dev / deploy` (CLI, shown in a marketing code card — honest note below) | Per-tool span drilldown with input/output JSON | + New AIP Chatbot, star, File/Help, undo/redo, View ▶, model dropdown (brand strings present), Temperature, Instructions with "/" tool refs | Session replay of tool calls |
| approval/HITL gates | None visible in Agent Bricks assets; gateway permission-gating per docs | Writes (`apply_patch`) appear as plain spans with no visible confirm gate | Publish/version flow; capability flags live in session state (01 evidence) | Capability flags cannot be self-modified in-session |
| observability (traces/cost/evals) | Per-MCP-tool spans with error surfacing (e.g. upstream catalog timeout), token/cost per span; gateway MCPs + Skills tabs | Tool-call level tracing is the strongest MCP evidence found | Usage tab on Chatbot Studio per docs `[unverified]`; session stats via Agent Manager | Raw session/trace/logs |
| receipts/audit/undo | Trace IDs; CLI deploy history | Trace-linked tool calls | Version badge v7.0 + undo/redo = authoring receipts-lite | Event feed append-only |

**Screenshot evidence:**

- **cr1_dbx_agentbricks_hero.png** — source: https://www.databricks.com/product/artificial-intelligence/agent-bricks — **Honest note: this is a marketing code card, not an interactive UI.** Shows a CLI lifecycle: scaffold with a framework flag, `tools add` for prebuilt tools (web search, SQL), `memory bind` for cross-session memory, `dev` then `deploy`. Evidence of a code-first agent lane; nothing about HITL.
- **cr1_dbx_agentbricks_observe.png** — source: https://www.databricks.com/product/artificial-intelligence/agent-bricks — Agent observability trace for a coding-agent run: header (agent name, OK state, 252.4s, trace id, operator email, timestamp). Span waterfall `invoke_agent` → chat spans → **MCP tool spans** (`repo-mcp.read_file`, `catalog-api-mcp.search_tables` error-flagged, `repo-mcp.apply_patch`). Detail pane shows Inputs (query, catalog) and Outputs with an explicit error (`CATALOG_TIMEOUT: upstream catalog-api read timed out after 30s`). Per-tool MCP tracing with error surfacing — the bar for VOY-UIUX-F-07-06.
- **cr1_pltr_chatbot_home.png** — source: https://www.palantir.com/docs/resources/foundry/chatbot-studio/aip-chatbot-studio-home.png — Agent catalog: Recents/Created by me/Favorites/All, created-by and last-modified columns. A provisioning catalog with provenance — matches VOY-UIUX-F-07-01/02 intent.
- **cr1_pltr_agent_studio.png** — source: https://www.palantir.com/docs/resources/foundry/chatbot-studio/system-prompt.png — Agent editor: model dropdown (brand strings), prompting-strategy badge, Instructions system-prompt editor with "/" references to configured tools and variables, Temperature slider, version badge v7.0, undo/redo, View ▶ live preview with suggested questions. Typed tool referencing inside the prompt is the pattern behind F-07-04's typed tool picker.

**Voyant RFP delta:**

- Covered: Agent Control Center, Provisioning Studio, Grant Studio, Tools tab, Approvals inbox, MCP Playground, Capsules/UPTP (VOY-UIUX-F-07-01…07).
- Must close code gaps: the MCP Playground must bind to the real gateway — the unmounted playground routes and static tool list (80 verified tools in the register) are behind both vendors, whose traces show live tool execution with real errors.
- ADD: a "create scorer/tool-config" style catalog affordance with versioning (Palantir's v7.0 badge is the authoring-receipts bar); per-tool span errors with upstream reason text (Databricks pattern) in the playground output.
- EXCEED: **eval-gated activation** (F-07-02 — verified Palantir gap, `08-PALANTIR-BENCHMARK.md` §9) and **confirm-before-write** at the gateway (F-07-04) — in the Databricks trace a write tool executes as an ordinary span with no visible confirmation gate, so a typed confirm on writes is a real, visible edge. Install-as-grant-request (F-07-07) likewise has no vendor equivalent seen.

### 08 · ml-evals

| Aspect | Databricks (human lane) | Databricks (agent lane) | Palantir (human lane) | Palantir (agent lane) |
|---|---|---|---|---|
| core surface | MLflow eval monitor: Evaluation runs, Scorers, Datasets, Reviews (Beta), Labeling schemas/sessions, Prompts, Agent versions; run comparison; per-request detail with Assessments | "Run scorer" over selected traces (pre-built judge family, trace level); embedded AI analysis pane over an experiment | AIP Evals suites: Runs · Test cases tabs, multi-target runs, per-case Debug, multi-target comparison grid | "Analyze in AI FDE" button on results; `[unverified]` programmatic eval API surface |
| key controls/buttons | + Create scorer, Run scorer, Actions, Group by session, Default/JSON/Table views, Add feedback, Add expectation, Detect Issues | Judge families: Completeness, Correctness, Equivalence, Expectations Guidelines, Fluency (13 pre-built) | Edit suite, ▶ Run suite on 2 targets, Group test cases toggle, iteration pager per cell | Automated failure analysis entry point |
| approval/HITL gates | Human Reviews + labeling sessions; human-authored expectations; human feedback on traces | AI pane proposes actions with thumbs feedback and an "always review accuracy" footer — advisory only | Human feedback loop claimed in the Agent Bricks Evaluate diagram (marketing asset); no gate visible | Cannot mark cases passing on its own in any viewed UI |
| observability (traces/cost/evals) | Per-request assessments (7 checks, Yes/No), tokens + latency, pass-rate rollups with trend deltas (e.g. +13%), metrics query filter over runs | Cost/latency/anomaly analysis with 3σ language and severity-tagged findings | Per-metric column groups incl. cost columns (compute-seconds, input/output tokens), exact-match family, AVG selectors | Multi-target metric columns side by side |
| receipts/audit/undo | Run ids, Version column, Linked prompts tab | Findings link back to trace ids | Run chips with timestamps; versioned target functions with artifact links | Analysis is generated, not stored as policy |

**Screenshot evidence:**

- **cr1_dbx_eval_runs_table.png** — source: https://docs.databricks.com/aws/en/mlflow3/genai/eval-monitor — Evaluation runs with a metrics query bar (`metrics.rmse < 1 and params.…`), Group by, Actions; left nav: Judges · Datasets · Evaluation runs · Labeling schemas · Labeling sessions · Prompts · Agent versions. Right pane drills a run into per-request traces (Trace ID, Request/Response JSON, Tokens, Execution time).
- **cr1_dbx_run_scorer.png** — source: https://docs.databricks.com/aws/en/mlflow3/genai/eval-monitor — "Run scorer on 2 traces" dialog: search scorers, + Create scorer, tabs Registered scorers (0) / Pre-built judge (13), checkbox list (Completeness, Correctness, Equivalence, Expectations Guidelines, Fluency — trace level), Cancel / Run scorer. Behind it, an embedded AI analysis pane: plan steps, quality/latency/cost summary, 3σ anomaly language, severity-tagged findings, suggested follow-up actions, thumbs feedback, "@ for objects, / for commands" input. An agent lane living inside the evals surface — advisory, never auto-fixing.
- **cr1_dbx_eval_request_details.png** — source: https://docs.databricks.com/aws/en/mlflow3/genai/eval-monitor — Per-request detail: Status OK, ID, Token count, Latency; tabs Summary · Details & Timeline · Linked prompts; view toggles Default/JSON/Table. Inputs with tool-call lines and durations; Outputs (draft email). Assessments checklist right: 7 named checks with Yes/No badges and per-assessment add buttons.
- **cr1_dbx_run_comparison.png** — source: https://docs.databricks.com/aws/en/mlflow3/genai/eval-monitor — Run comparison: two runs compared side by side, paired rows per request (color-dotted per run), columns Request · Trace ID · Response · Tokens · Execution time · State, then an Assessments column group with **PASS rollups per criterion (0% / 88% / 50% +13%)** and trend arrows, per-run Pass/Fail badges, and a Group-by-session toggle.
- **cr1_pltr_evals_results.png** — source: https://www.palantir.com/docs/resources/foundry/aip-evals/aip-evals-app-result-view.png — AIP Evals results: Edit suite + ▶ Run suite on 2 targets; pinned run chip; "Analyze in AI FDE" banner; Test cases table with column groups Target inputs · Exact string match (Actual/Expected/match-case/trim/isExact) · Default metrics (duration, compute-seconds, input/output tokens) · Outputs; aggregate row with AVG selectors; per-case Debug button (boxed in the docs annotation).
- **cr1_pltr_evals_compare.png** — source: https://www.palantir.com/docs/resources/foundry/aip-evals/aip-evals-multi-target-results-comparison.png — Multi-target comparison: two pinned run chips, Group test cases toggle, the same metric computed per target side by side with per-target averages (1.000 vs 0.250), iteration pager per cell, versioned target function with artifact link. This is the direct analogue of Voyant's Compare+diff — and its multi-iteration cell pager is a nice touch.
- **cr1_dbx_agentbricks_evaluate.png** — source: https://www.databricks.com/product/artificial-intelligence/agent-bricks — **Honest note: marketing diagram, not UI.** Lifecycle ring (Build · Ground · Deploy · Evaluate · Govern · Learn) and an Evaluate loop: test during development → deploy → monitor in production (traces · human feedback) → evaluation sets → back to test. Vendor-claimed loop only; no controls verifiable.

**Voyant RFP delta:**

- Covered: CRUCIBLE suites/cases/evaluators and Runs + compare/diff (VOY-UIUX-F-08-03/04), Agent Scorecards as the spec-only edge (F-08-05), Wave-2 Tune + feedback register (VOY-08-901…905).
- Must close code gaps: the `/evals/runs/compare` route and the scorecard API are missing in code while both vendors ship working compare views (Databricks with pass-rate deltas; Palantir with multi-target/multi-iteration grids).
- ADD: a scorer catalog with "Create scorer" and registered vs pre-built families (Databricks bar); per-case Debug drawer (Palantir bar); pass-rate rollups with trend deltas across runs (Databricks bar); run query filter over metrics/params.
- EXCEED: **eval-gated activation** (VOY-DESIGN-10 J3) — no vendor screenshot shows deployment gating on eval pass; tune runs that never mutate the failed run and never flip the gate (VOY-08-902/903); human-only stakeholder ratings converted to regression cases (VOY-08-904); receipts with undo handles on every tuning artifact (VOY-08-905). Keep judge naming model-agnostic (VOY-UIUX-D-02): the Databricks judge family names are brand-free, but their legends and trace headers elsewhere carry brand strings.

### 24 · agent-ops

| Aspect | Databricks (human lane) | Databricks (agent lane) | Palantir (human lane) | Palantir (agent lane) |
|---|---|---|---|---|
| core surface | Unity Gateway Usage Analytics dashboard (tabs Overview · Spend · Coding Agents · Smart Routing · MCPs · Skills · Performance); Governance page (Budgets · Traces · Coding Agents); Create budget form | System usage/spend tables per docs; OTEL span table (`unity_gateway_otel_spans`) | Audit Explorer over an audit-log dataset: faceted filters, charts, saved search tabs, Sessions tab | Audit searches are self-logged (per must-clone #18) |
| key controls/buttons | Global filters, Date Range, Schedule, Share, service-tag filters, Reset to default; budgets: shared + per-user monthly thresholds, alert emails, + Add threshold | Trace search by id, Columns, refresh | Add new filter, Reset filters, Refresh (with freshness), tab menu Rename/Duplicate/Archive, Log frequency ⇄ Event types toggle | Programmatic audit query `[unverified]` |
| approval/HITL gates | Budgets = admin-authored hard enforcement (block usage + overrides per docs) — a de facto spend gate on the agent lane | Over-quota blocks apply at the gateway | None visible — Audit Explorer is read-only investigation | Agents cannot edit audit data |
| observability (traces/cost/evals) | Invocations, tokens, spend, active users/models, avg tokens per request; median spend per 1M tokens; per-coding-agent sessions, tokens, **subagents per session**; trace table with state + execution time; Detect Issues | Span-level tracing with per-call state | Log frequency charts, event-type facets, session grouping | Session-tagged audit rows |
| receipts/audit/undo | Spend history + budget alerting; no undo | Trace ids | Audit dataset + saved self-logged search tabs; no undo | Append-only by construction |

**Screenshot evidence:**

- **cr1_dbx_usage_dashboard.png** — source: https://docs.databricks.com/aws/en/ai-gateway/usage-tracking — "Unity Gateway Usage Analytics" dashboard: tabs Overview · Spend · Coding Agents · MCPs · Skills · Performance · README; Global filters + Date Range chips; six KPI cards (Invocations, Total Tokens, Spend USD, Active Users, Active Models, Avg Tokens per Request) stacked by provider. Chrome has Schedule and Share — a human reporting surface; provider legends carry brand strings.
- **cr1_dbx_spend_dashboard.png** — source: https://docs.databricks.com/aws/en/ai-gateway/cost-observability — Spend tab: chart cards captioned as questions (e.g. which models account for the most spend), median spend per 1M tokens, token-type split (input/output/cache), creator-share 100% stacks. Analytics only — no enforcement controls here; model legends carry brand strings.
- **cr1_dbx_budgets.png** — source: https://docs.databricks.com/aws/en/ai-gateway/budgets — "Create budget" form: Scope (Name, Workspaces, Resource types "Unity AI Gateway" locked after create, tag filter), **Shared thresholds** (monthly amount + alert email, Add threshold), **Per-user thresholds** (monthly amount applied for all users + alert email), Cancel/Create. The enforcement surface behind spend: threshold levels exist for shared and per-user scopes.
- **cr1_dbx_coding_agents.png** — source: https://docs.databricks.com/aws/en/ai-gateway/coding-agent-observability — Coding Agents tab: Active Users, Token Usage, Sessions (unique session ids) per coding agent; Session Insights row: Avg Daily Sessions per User, Avg Tokens per Session, **Avg Subagents per Session**. Per-session and per-subagent agent-ops metrics — nearest analogue to Voyant's spend ledger slicing.
- **cr1_pltr_audit_sidebar.png** — source: https://www.palantir.com/docs/resources/foundry/security/audit-explorer-filters-sidebar.png — Audit Explorer: overview sidebar with dataset + Refresh freshness; Filters stack (Time, User is any of, Event types is any of, Categories includes any of) each editable/deletable; Add new filter / Reset filters; tab labels carry result counts; Charts (Log frequency ⇄ Event types) and Logs table at right.
- **cr1_pltr_audit_results.png** — source: https://www.palantir.com/docs/resources/foundry/security/audit-explorer-search-tabs.png — Tab management menu: Rename tab / Duplicate tab / Archive tab over named search tabs (Search 1, Sessions 1, Data export, +). Saved, archivable investigation tabs — a receipts-workspace pattern worth cloning.

**Voyant RFP delta:**

- Covered: VOY-24-001…012 (spend ledger, rate limits fail-closed, guardrails, on-behalf-of matrix, anomaly feed, tool-call trace, system of record, REJECT-SELF, receipts, fail-closed degrade, 403 tenant-binding card, offline badge).
- Must close code gaps: there is **no backend API** for this screen yet and the **runtime anomaly detector is spec-only** (register: "no runtime anomaly detection") — while Databricks ships budget enforcement and span tracing today.
- ADD: budget enforcement semantics matching the Databricks form — shared plus per-user (and per-agent) thresholds, alert recipients, block-usage mode, overrides (VOY-24-001/002); an error-code taxonomy panel for tool-call failures (Databricks top-5 error codes pattern) feeding the anomaly feed; saved audit investigation tabs with rename/duplicate/archive (Palantir pattern) for the receipts/audit workspace; subagents-per-session style drilldowns in the ledger.
- EXCEED: **productized anomaly detection** with severity, triage and human-only closure (VOY-24-005/008) — Databricks only offers on-demand "Detect Issues" and an advisory AI pane; a standing anomaly feed that the detecting agent can never close is a genuine gap at both vendors. Also exceed: fail-closed degraded banner, the hard 403 tenant-binding card and the Offline badge (VOY-24-010/011/012) — no vendor equivalent appeared in 25 screenshots.

## Vendor gaps and unverified items (honesty ledger)

- Palantir **Mission Control**: no current public UI screenshot findable (public-safety training PDF + Apollo material only) → `[unverified]`; Agent Manager session debugging used as the evidenced live-ops surface.
- Palantir **Agent Builder** (beta) and Agent Stack/Agent SDK surfaces: described in docs (Preview + Debug tabs) but no UI screenshot captured → `[unverified]`.
- Databricks **Agent Bricks**: two of three product-page assets are a code card and a lifecycle diagram, not UI; only the observability image is a real UI screenshot.
- Neither vendor shows a **data-scraper/ingestion-ops** surface in any of these screens; and no vendor shows a **shell-level freeze/kill** control or **deployment gating on eval pass** in any screenshot — Voyant's typed-confirm freeze (VOY-UIUX-F-00-06) and J3 eval gate remain open water.
- Vendor UIs display model-brand strings in legends, dropdowns and trace headers; Voyant's VOY-UIUX-D-02 zero-brand policy is a differentiator, maintained above by describing rather than repeating them.

## Sources (pages fetched live 2026-12-16)

- Databricks: https://docs.databricks.com/aws/en/ai-gateway/usage-tracking · /ai-gateway/cost-observability · /ai-gateway/budgets · /ai-gateway/coding-agent-observability · https://docs.databricks.com/aws/en/mlflow3/genai/eval-monitor · /mlflow3/genai/tracing/overview · https://docs.databricks.com/aws/en/jobs/monitor · https://www.databricks.com/product/artificial-intelligence/agent-bricks
- Palantir: https://palantir.com/docs/foundry/agent-manager/session-debugging/ · https://palantir.com/docs/foundry/chatbot-studio/getting-started/ · https://palantir.com/docs/foundry/aip-evals/analyze-run-results/ · https://palantir.com/docs/foundry/security/audit-explorer-search/ (screenshot asset URLs cited per screen above)
- Voyant specs: `docs/design/screens/00-shell-navigation.md` · `01-mission-control.md` · `07-agents-mcp-capsules.md` · `08-ml-evals.md` · `24-agent-ops.md` (VOY-* IDs cited per screen).
