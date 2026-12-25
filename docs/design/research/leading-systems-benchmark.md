# Research — Leading-Systems Benchmark (Octoparse · Databricks · catalogs · observability)

**Date:** 2026-12-15 · **Status:** evidence base for the Web Data suite (`screens/06a–06f`) and the
"exceed all leading systems" mandate. Companion to `08-PALANTIR-BENCHMARK.md` (Palantir) and
`dashboard-ux-best-practices.md` (UX patterns). Honesty markers: `[verified]` = seen in fetched
source/product content in this session; `[inferred]` = reasoned from naming/knowledge; `[unverified]`.
**Product posture: OPEN SOURCE** — this doc set is the public contract; model branding is
one governed LLM (configurable, System Settings) only — no model names in product surfaces (VOY-UIUX-D-02).

---

## 0. The dual-drive law (normative, applies to EVERY feature)

> **Every capability ships with BOTH an agent path and a human path, at parity.**

| | Agent-driven | Human-driven |
|---|---|---|
| Surface | MCP tool via `/mcp-gateway` (`execute:tool:<name>`) | Console UI (Vue, all platforms) |
| Drafting | agent drafts configs/workflows/queries/comments | human authors the same artifacts in the UI |
| Decisions | agent **proposes** only — never approves its own request (AC-AG-003) | human approves / amends / rejects / kills |
| Evidence | receipts (`audit_id`, lineage edges, before/after) | same receipts, same ledger — one truth |
| Denial | unpermitted tools are **invisible**; DENY is terminal per call | hard 403 card, no data shown |

Screens must show both lanes on the same surface (like the mockups: main canvas = human work,
agent sheet = agent work, both bound to the same receipts). "Agent-only" or "human-only" is allowed
**only** where security demands it (secrets/credentials/anti-bot assets = human-only; bulk
irreversible ops require human) — and must be labeled as such.

---

## 1. Octoparse — the web-data-platform yardstick (source: product site content, [verified])

| Octoparse surface | Why it works | Voyant mapping | Decision |
|---|---|---|---|
| Hero promise: "web data platform for humans and agents" | dual audience in one line | 06a Web Data Home (same dual-drive law) | CLONE+AGENTIC |
| Use-case quick starts (prices · leads · SERP · docs) | onboarding by intent, not by feature | 06a quick-start chips → prebuilt templates | CLONE |
| Template Bundles (Maps · Amazon · SERP · Social…) | one click beats configuration | 06b bundles incl. **EC bundle: SRI facturas · banco central** | CLONE |
| Template Gallery + categories + search | catalog-driven acquisition | 06b over `/v1/scraper/templates*` (API live; **gap: 52 built-in definitions never seeded — gallery empty until populated**) | CLONE |
| "Build scrapers without code": NL chat **or** visual builder | two authoring lanes | 06c Web Agent workspace + 06d visual harness | CLONE+AGENTIC |
| Auditable step-by-step workflow | trust via inspectability | 06d step list + per-step test + JSON export | CLONE |
| Stealth cloud browsers (proxies · fingerprints · CAPTCHA) | reliability at scale | 06e stealth posture — **real stealth only in Octopus ARM-2/3** (playwright-stealth · curl-cffi · camoufox); proxy/fingerprint engines built but **unwired**; CAPTCHA solving **absent (deliberately removed)**; human-only admin | CLONE (restricted) |
| Cloud scaling: parallel runs, schedules "while you sleep" | unattended freshness | 06e jobs (Temporal durable) + schedules — **gap: cron storage-only, no scheduler executes**; per-job URLs run sequentially; unattended = approval-gated (J4) | CLONE+AGENTIC |
| Data Hub / Data Apps marketplace ("add to your product or AI agent") | ecosystem + reuse | 06f Data Apps = **Capsules/UPTP** — install = grant request | CLONE+AGENTIC |
| Professional/managed data service | services revenue | CUT (not product scope) | CUT |
| MCP server for AI agents | agents consume scrapers conversationally | **already ours**: `/mcp` + `/mcp-gateway` (82 tools registered, 27 scraper: `scrape.*`, `voyant.scraper.*`), unpermitted invisible | EXCEED |
| Open REST API + exports (CSV/JSON…) | developer escape hatch | **already ours**: `/v1/scrape` + `/v1/scraper` + `/v1/scraper/v2` mounted routes + GraphQL. **gap: ScrapeExport destinations/auto-export are CRUD-only (nothing executes them)**; real formats today JSON/CSV/XLSX/JSONL | EXCEED |
| Reviews/ratings on templates | social proof | CUT (no community instance) | CUT |

**Where Voyant exceeds Octoparse:** receipts + undo ledger on every run · approval-gated unattended
runs · tenant sovereignty + DSR workflows · lineage of scraped data into the ontology ·
eval-gated agent deployment · fail-closed policy engine. Octoparse automates collection; Voyant
governs it.

## 2. Databricks — the data+AI-interface yardstick (partially [verified] via docs fetch, notes in
`dashboard-ux-best-practices.md` §1–3)

| Databricks surface | Why it works | Voyant mapping | Decision |
|---|---|---|---|
| Lakeflow Designer: canvas center, panes around, all collapsible | canvas always wins space | our shell law (sidebar/detail/sheet collapsible) | CLONE |
| Catalog Explorer: object pages, tabs, preview | one home per data object | 04 Ontology object inspector + comments | CLONE |
| Unity Catalog lineage (tabular + graph, "impact before change") | safe change | 09 Governance/Lineage + blast-radius blocks | CLONE |
| **AI-generated comments with human review** ("save only the accurate") | AI drafts, human curates | 04 comment threads: agent-drafted comment → human review → save | CLONE+AGENTIC |
| AI/BI dashboards + Genie (NL question → viz) | conversational analytics | 11 Workspaces + agent sheet + `voyant.kpi_templates.render` | CLONE+AGENTIC |
| Dashboards widget grid, filters, DBSQL-backed | composable BI | 11 (10-widget set) | CLONE |
| Unity Catalog governance (grants, tags, classifications) | central policy | 09 AEGIS policies + classifications | CLONE |
| Marketplace / clean rooms / sharing | ecosystem | 06f Data Apps (our analogue) · clean rooms CUT | SIMPLIFY |

### 2.1 Databricks missing-features register (2026 surface, [verified] via docs fetch 2026-12)

> **2026-12-16 sync:** six docs paths cited below are dead (404/moved): `/en/mlflow3/index.html`,
> `/aws/en/agents/evaluate-improve.html`, `/aws/en/mlflow/genai/eval-monitor/evaluate-app.html`,
> `/aws/en/document-ai`, `/aws/en/document-intelligence`, `/aws/en/machine-learning/feature-serving`.
> Live replacements: `/aws/en/mlflow3/genai/*`, `/aws/en/agents/*`, `/aws/en/generative-ai/agent-bricks/*`.
> Full correction log: `competitive/vendor/databricks-ai-stack.md` (D24 + Corrections section).

What Databricks ships that Voyant does **not** have today. Statuses: `live` · `partial` ·
`spec-only` · `MISSING` (decided, unshipped). This is the honest gap list behind the "exceeds"
claim — the RFP must close the `MISSING` rows. *Wave 2 (2026-12-16): screens **23–32** issued
specs of record for these gaps — rows flip to `spec-only` where a spec now exists; every backend
remains unbuilt and honestly marked.*

| Databricks capability | What it does | Voyant status | Action (RFP) |
|---|---|---|---|
| Lakeflow Jobs + Table Update Triggers | orchestration, event-driven schedules | **MISSING** — schedules are storage-only, no cron runner | Ship scheduler + trigger engine (06e AC gap) |
| System tables (audit · billing · lineage) | queryable platform telemetry | `partial` — receipts ledger is write-only truth; no SQL-queryable system tables | Expose ledger/system tables via SQL surface (03/15) |
| Unity Catalog grants/tags/classification | central governance + auto-classification | `partial` — AEGIS policies + clearances live; no auto-classification scan | Add classification scan + tag propagation (09) |
| Genie / AI/BI (NL → viz, Genie Code, scheduled AI tasks) | conversational analytics | `partial` — agent sheet + KPI templates; no scheduled NL analytics | NL→viz in 11 + scheduled agent digests (inbox) |
| MLflow experiments · model serving · feature store | full MLOps lifecycle | `partial` — CRUCIBLE evals live; registry/serving/feature-store = `spec-only` (26, wave 2) | Build registry + serving (26 spec of record) |
| Delta Sharing / OpenSharing (GA, shared output, identity providers) | cross-org data sharing | **MISSING** (clean rooms CUT by decision) | Decide: share-by-receipt export or full Delta-Sharing analogue |
| Clean rooms + identity resolution | multi-party compute | CUT reversed 2026-12-16 → `spec-only` (31 governed: raw rows never leave, release human-only; identity resolution `spec-only` 30) | Build governed clean rooms (31) + identity resolution (30) |
| SQL warehouses + query federation | federated SQL at scale | `partial` — SQL console + provenance; federation across engines unverified | Pin engine matrix in 03 (currently spec) |
| Dashboards: comments, alerts, schedules | BI collaboration | `partial` — 11 widget set + comments (04 threads); widget alerts MISSING | Widget-level alerting → 10 topics |
| Lakehouse Monitoring (data quality/health) | freshness, drift, quality monitors | `partial` — freshness indicators + 05 checks; no drift monitors | Quality monitors → 05/10 |
| Budgets & cluster policies | cost governance | `partial` — 12 cost ops + quotas; enforcement = fail-closed spec | Enforce budget policy at dispatch (12) |
| Marketplace / Partner Connect | ecosystem distribution | `spec-only` — 06f Data Apps (docs-only marketplace over live `/v1/uptp`) | RFP: marketplace, install = grant request |
| Notebooks + repos + jobs-as-code | engineering workflow | `partial` — Monaco SQL/editor; notebook runtime = `spec-only` (32 — "notebooks out" decision REVERSED 2026-12-16 by mandate) | Build notebook runtime (32 spec of record) |
| Vector search + AI functions | RAG inside the lakehouse | `spec-only` (27, wave 2) — unshipped | Build retrieval + AI functions under AEGIS (27 spec of record) |
| Serverless compute | instant elastic runtime | `partial` — Temporal cloud runs (06e); compute abstraction unpinned | Pin in 11-STACK (infra RFP) |

**Where Voyant exceeds Databricks:** hard eval gate before agent activation (CRUCIBLE) ·
forward-only receipts with undo-by-new-receipt · REJECT-SELF enforcement · cell-level sovereignty
with statutory DSR clocks (LOPDP/GDPR) · one open-source codebase for console+desktop+mobile
(11-STACK-STANDARD) · token-spend ledger (spec). Databricks is a data platform with AI features;
Voyant is a governed agent platform with data features. *(Framing correction 2026-12-16 — see
§2.1a: the live site now sells a governed-agent stack, so the exceed claim is narrowed honestly.)*

### 2.1a Live-site refresh (2026-12-16 · 28 product pages [verified] via product-site fetch)

*Method: every product + solutions page navigated 2026-12-16 (platform · data-engineering · genie ·
databricks-lakehouse · apps · lakebase · artificial-intelligence · unity-catalog ·
business-intelligence · lakewatch · customerlake-cdp · opensharing · marketplace · IDE
integrations · data-intelligence-platform · delta-sharing · machine-learning · data-science ·
data-streaming · databricks-sql · open-source · developers · partnerconnect · cybersecurity ·
forward-deployed-engineering · ai-agents · ai-governance). Three URLs now redirect to
broader content (`data-sharing` → glossary article; `machine-learning` → AI page;
`data-streaming` → Spark Declarative Pipelines sub-page) — recorded honestly. Quoted strings =
Databricks' own words. This section EXTENDS §2.1 (its rows remain the register of record).*

**New capability classes absent from §2.1:**

| Databricks class (live site) | Their words (short) | Voyant status | Owning screen | Action |
|---|---|---|---|---|
| Lakebase OLTP Postgres | "the database that scales automatically and branches like code"; agent branches; pgvector; PostgREST API + RLS; scale-to-zero | `spec-only` (23, wave 2) | 23 | Build OLTP + persistent agent-state layer (23 spec of record) |
| Databricks Apps | "managed serverless runtime with built-in auth and governance" (Python UIs) | `spec-only` (28, wave 2) | 28 | Build app runtime for Data Apps (28 spec of record) |
| Agent Bricks | "build, deploy and orchestrate AI agents… synthetic data, custom evaluation, and automated tuning" (+ RLHF) | partial — CRUCIBLE gate ships; no continuous tuning loop | 08 / 26 | RDP: eval→tune loop (CRUCIBLE v2); registry/training panels `spec-only` (26) |
| Unity Gateway (AI gateway) | "control plane for access, security and cost across models, agents, MCPs, tools and coding agents"; rate limits | partial — MCP gateway live (82 tools, permission-gated); no per-model/agent cost + rate-limit plane | 24 | Build cost/guardrail control plane (24 spec of record) |
| AI governance class | "detect anomalies like prompt injection, jailbreaks or unusual access patterns in real time"; on-behalf-of access; system of record incl. MCP servers | partial — 09 policies + receipts + REJECT-SELF; no runtime anomaly detection | 24 / 09 | Build agent-activity monitoring (24 spec of record) |
| Genie Ontology / Business Semantics | "automatically created enterprise context layer… governed truth" | partial — 04 ontology is human-curated + provenance (exceeds); no shared semantics layer | 04 | RFP: business-semantics layer |
| Lakeflow Connect · Designer · ZeroOps | managed CDC connectors; "AI-first authoring"; drift remediation, root causes | partial — 02/05 ship jobs + checks; CDC + drift remediation absent | 02 / 05 | RFP |
| Spark Declarative Pipelines | "agents declare target data states"; compiler dry runs; Expectations | partial — 05 DAG + checks | 05 | RFP: declarative authoring lane |
| Document Intelligence | "parse, extract and classify enterprise documents at scale with built-in governance" | `spec-only` (25, wave 2) | 25 | Build document pipeline (25 spec of record) |
| Lakehouse//RT | "millisecond performance at massive scale… operational analytics and BI serving" | partial — 10 streaming; no serving layer | 10 | RDP |
| Predictive optimization | "automatically rewrite data files to improve data layout" | **MISSING** | 20 | RFP (infra) |
| Geospatial SQL functions | built-in SQL geospatial + `ai_query()` | `spec-only` (27, wave 2) | 27 | Build function catalog under AEGIS (27 spec of record) |
| OpenSharing interop (Linux Foundation) | share "data, models, agents"; "No Databricks account or license is required to consume" | gap — 21 is receipt-governed sharing; no open-protocol interop | 21 | decision: adopt open protocol vs receipt-only export |
| Lakewatch SIEM · CustomerLake CDP | agentic SIEM vertical; agentic CDP + "Agentic Identity Resolution" | `spec-only` (29 · 30, wave 2) | 29 · 30 | Build SIEM + CDP verticals (29/30 specs of record) |

**Deltas to existing §2.1 rows (live site, 2026-12-16):**
- *Lakeflow Jobs row* — gap **grows**: ZeroOps autonomous remediation + agent-operated orchestration (not just cron runner absence).
- *Unity Catalog row* — confirmed + expanded: automated classification; catalog now covers "models, agents and MCPs"; Iceberg REST Catalog; federation of Snowflake/BigQuery/Glue.
- *Genie row* — expanded to a family: Genie One (cowork) · Agents · Code · Ontology · Kits; scheduled tasks; Genie API → Teams/Slack/Glean.
- *Delta Sharing row* — evolved into **OpenSharing** (Linux Foundation; Agent Skills, models, unstructured volumes; zero-account consumption).
- *Clean rooms row* — **still commercialized** by Databricks (clean rooms on OpenSharing + agentic identity resolution). Our CUT remains OUR decision (recorded §2.1), not their absence — keep the DSR/sovereignty alternative honest.
- *Vector search / AI functions row* — confirmed (`ai_query()`, SQL forecasting over model endpoints); MISSING stands.
- *Serverless row* — confirmed incl. Lakebase scale-to-zero.
- *Model portfolio* — they serve any vendor incl. open models; our counter is the D-02 law (model = configuration, never UI) — not a feature gap.

**Framing correction (honesty):** the 2026-12 docs-era line "Databricks is a data platform with AI
features" understates the live site — they now sell a **governed-agent stack** (Unity Gateway,
Ontology, AI-judge evals, MCP governance). Voyant's exceeds remain real (CRUCIBLE pre-activation
gate, REJECT-SELF, forward-only receipts + undo, cell-level sovereignty/DSR) but the competitive
axis is now the agent-governance layer: the RFP must close Unity-Gateway-class cost/guardrail
control and runtime agent monitoring for the "exceeds" claim to stay true.

## 3. Adjacent yardsticks (short)

- **Atlan / Alation (catalogs):** comment threads on columns drive adoption [inferred from
  UX-comparison content] → we ship threads (04) with human review of AI drafts.
- **Grafana / Datadog (observability):** RED stat tiles, severity grouping, single inbox →
  our `.inbox-panel` + KPI strips + alert severity pills (10).
- **Linear/Carbon (product UX):** collapsible shell, icon+label buttons, keyboard-first → our
  pane toggles + icon+text buttons + ⌘K.

## 4. Exceed matrix (the mandate: "we must exceed all current leading systems")

| Capability | Octoparse | Databricks | Palantir | **Voyant** |
|---|---|---|---|---|
| Agent drafts → human approves | ✖ | partial (AI comments) | partial | **every feature (dual-drive law)** |
| Receipts + undo ledger | ✖ | ✖ | audit only | **forward-only receipts, undo = new receipt** |
| Eval-gated agent deployment | ✖ | ✖ | **not present (verified)** | **CRUCIBLE hard gate** |
| Self-approval ban for agents | ✖ | ✖ | policy-dependent | **enforced (AC-AG-003)** |
| Sovereignty/DSR statutory clocks | ✖ | partial | partial | **EC residency + LOPDP/GDPR clocks** |
| Fail-closed policy engine | ✖ | grants | present | **AEGIS 4-layer, DENY terminal** |
| Web-data collection + stealth ops | **leader** | ✖ | ✖ | 06 suite (stealth admin human-only) |
| Web console (code truth) | web+desktop | web | web | **TS + Lit 3 + Vite web console (11)** |
| Open source | ✖ | ✖ | ✖ | **yes — this doc set is the public contract** |

## 5. Open-source posture

- The RDP (`docs/design/**`) is normative and public: docs-as-contract, doc-truth gates, no stubs.
- Default model is a governed config (System Settings, 18), never marketing; the product is LLM-agnostic (VOY-UIUX-D-02).
- Secrets/credentials never rendered anywhere (AC-06-007 law, product-wide).
- License/CLA governance: owner decision (recorded in repo root when chosen).

## 6. Traceability

Feature IDs for the Web Data suite: `VOY-UIUX-F-06A-…` … `VOY-UIUX-F-06F-…` in
`screens/06a–06f.md`; dual-drive law = `VOY-UIUX-D-01` (02-UIUX-SPEC §principles); flows J4
(10-FLOWS) extended by Web-Data intake (06c). Benchmark rows above feed `06-TRACEABILITY.md`.

---

## 2.2 Peer platform coverage → Voyant screens

*(Appended 2026-12-15 · cross-peer coverage map. §2 and §2.1 above remain the Databricks register of
record and are not modified here. Honesty markers: `live` / `partial` / `spec-only · gap` /
`[inferred]` / `[unverified]`. Every mapped screen obeys the dual-drive law `VOY-UIUX-D-01`
(agent lane + human lane at parity, REJECT-SELF, shared receipts) and `VOY-UIUX-D-02`
(LLM-agnostic: LLM (configurable, System Settings), no model branding in product surfaces).
Screens 19–22 are NEW and all four have specs of record (`screens/19-workflows-scheduler.md`,
`screens/20-compute-runtime.md`, `screens/21-data-sharing-marketplace.md`,
`screens/22-monitoring-data-quality.md`); their `gap` rows below are named capability gaps
(scheduler runner, compute abstraction, sharing backend), not documentation gaps.)*

| Peer capability (class) | Peer platform(s) | Voyant screen | Status | Honesty note |
|---|---|---|---|---|
| Collapsible console shell, keyboard-first | Linear/Carbon-class | 00 shell-navigation | covered (`live`) | pane law + ⌘K |
| Ops overview / RED tiles / single inbox | Grafana/Datadog-class | 01 mission-control | partial | tiles fail honest (`unavailable`) |
| Ingestion connectors, job runs | Databricks Lakeflow-class | 02 sources-jobs | partial | verified feeds only |
| Federated SQL console, query provenance | Snowflake-class SQL | 03 sql-search | partial | engine matrix `[unverified]` |
| Catalog object pages + AI comments (human review) | Databricks Catalog Explorer · Atlan/Alation | 04 ontology | partial | agent drafts, human curates |
| Pipeline canvas, DAG/version history | Airflow/Dagster-class | 05 pipelines-versioning | partial | merge = human-only |
| Web-data templates, cloud runs | Octoparse | 06a–06f scraper suite | partial | scheduler `spec-only · gap` (storage-only); gallery unseeded |
| Template gallery + search | Octoparse bundles | 06b templates | partial | 52 definitions never seeded |
| Cloud jobs, "runs while you sleep" | Octoparse cloud scaling | 06e scraper-cloud | gap | cron storage-only — no runner fires |
| Data apps / marketplace add-to-agent | Octoparse Data Hub | 06f + 07 | partial | install = grant request |
| Agent provisioning, tools, guardrails | Palantir Foundry AIP-class | 07 agents-mcp-capsules | covered | eval-gated activation (exceed) |
| Experiments / evals before deploy | MLflow-class (partial) | 08 ml-evals | partial | registry/serving MISSING |
| Lineage, impact-before-change | Databricks Unity lineage · Palantir | 09 governance-lineage | partial | blast radius `partial` |
| Alert rules, severity, ack | Monte Carlo-class · Grafana | 10 streaming-alerting | partial | stale ≠ green (AC-10-009) |
| BI dashboards, widget grid, NL→viz | Power BI/Tableau-class | 11 workspaces-dashboards | partial | widget alerts `spec-only · gap` |
| Cost/quotas/budget policies | Databricks budget policies-class | 12 admin-settings | partial | enforcement fail-closed spec |
| Grants, RLS, tenant binding | Immuta-class · Power BI RLS | 13 auth-permissions | partial | auto-classification `spec-only · gap` |
| Approval inbox / review queue | Palantir review-class | 14 approvals-inbox | covered (`live` spine) | REJECT-SELF enforced |
| Audit explorer, receipts, undo | Palantir action-log-class | 15 receipts-ledger | partial | engine `live`; HTTP/tool surface `spec-only` |
| Account/profile settings | SaaS-console convention | 16 profile-account | partial | — |
| Users, roles, invite workflow | Immuta/Collibra governance-class | 17 users-roles | partial | draft→approve parity pattern |
| System settings, model routing config | — (Voyant-native) | 18 system-settings | partial | LLM (configurable, System Settings) |
| Workflow scheduler, event triggers | Airflow/Dagster/Databricks Jobs | 19 workflows-scheduler | gap | spec of record; scheduler runner absent (06e gap) |
| Compute/runtime control | Databricks SQL warehouses · Snowflake | 20 compute-runtime | gap | spec of record; compute abstraction unpinned (infra RFP) |
| Cross-org data sharing, masking, expiry | Databricks Delta Sharing · Snowflake Secure Sharing · Immuta masking | 21 data-sharing-marketplace | gap (`spec-only · gap`) | NEW surface — no verified backend; publish/revoke/credentials human-only |
| Clean rooms (k-anon, aggregate-only) | Databricks clean rooms-class | 21 data-sharing-marketplace | gap (`spec-only · gap`) | reintroduces the §2.1 `CUT` row as governed surface; raw rows exposed to no principal |
| Marketplace capsules; install = grant request | Snowflake Marketplace · Partner Connect | 21 + 07 | partial | `POST /capsules/install` anchor `live`; catalog `spec-only · gap` |
| Consumer usage auditing | Databricks system tables (audit)-class | 21 + 15 | partial | per-read audit `spec-only · gap` over `live` `audit_id` law |
| Expectations/rules engine (nulls/freshness/volume/SQL) | Great Expectations/Monte Carlo-class | 22 monitoring-data-quality | gap (`spec-only · gap`) | NEW surface — rules proposed by agents, activated by humans |
| Anomaly detection (z-score, seasonal baseline) | Monte Carlo-class | 22 monitoring-data-quality | gap (`spec-only · gap`) | method/sensitivity are design constants until a detector exists |
| Incident lifecycle + ownership | Monte Carlo/PagerDuty-class | 22 monitoring-data-quality | gap (`spec-only · gap`) | ack/assign/silence/close human-only (REJECT-SELF) |
| Data catalog glossary + stewardship | Collibra-class | 04 + 22 | partial | trust ratings human-signed (`spec-only · gap` storage) |
| Access audit / policy masking trace | Immuta/Collibra-class | 09 + 21 + 15 | partial | policy engine `live`; trace feed `[inferred]` |

**Coverage check:** every screen 00–22 appears above. Legend — covered = shipped surface with a
verified spine; partial = shipped or spec'd with named gaps; gap = decided capability without a
verified backend (new surfaces 21/22 are `spec-only · gap` end-to-end; 19/20 are `[inferred]` from
mockups). Gaps above are RFP inputs; none may be rendered in-product without its honesty marker.
