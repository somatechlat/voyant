# Databricks AI/ML + Agent Stack — Vendor Deep Study

**Date:** 2026-12-16 · **Agent:** opencode-mimo-subagent · **Status:** live-web study, docs + product pages + internet sources
**Purpose:** deepen `leading-systems-benchmark.md` §2.1/§2.1a to exhaustive vendor coverage of Databricks' AI/ML and agentic surfaces, as input to Voyant screens 07 agents-mcp · 08 ml-evals · 24 agent-ops · 25 document-intelligence · 26 models-serving · 27 retrieval · 28 app-studio · 03 sql. **No code.**

**Honesty markers.** Every UI claim below is backed either by (a) a screenshot this study downloaded **and viewed** (labelled `v4f_NN`, listed in §1.2), (b) fetched docs/product text (URL in §1.1), or (c) an explicit `[unverified]` tag. Screenshots referenced by their docs page, not by hashed asset URLs. No provider LLM brand/model strings are reproduced (provider model lists are described generically); product names (MLflow, Mosaic, Unity, Genie, Agent Bricks, Lakebase) are factual and unavoidable.

---

## 1. Coverage log

### 1.1 URLs fetched (2026-12-16)

**Product pages (databricks.com/product):**

| # | URL | Result |
|---|-----|--------|
| P1 | `/product/machine-learning` | redirects to `/product/artificial-intelligence` |
| P2 | `/product/agent-bricks` | 404 |
| P3 | `/product/artificial-intelligence/agent-bricks` | OK — Agent Bricks |
| P4 | `/product/ai-gateway` | redirects to `/product/artificial-intelligence/unity-gateway` |
| P5 | `/product/artificial-intelligence/unity-gateway` | OK — Unity AI Gateway |
| P6 | `/product/artificial-intelligence/document-intelligence` | OK — Document Intelligence |
| P7 | `/product/artificial-intelligence/ai-search` | OK — AI Search |
| P8 | `/product/model-serving` | OK — Model Serving |
| P9 | `/product/managed-mlflow` | OK — Managed MLflow |
| P10 | `/product/machine-learning/retrieval-augmented-generation` | serves Agent Bricks content |
| P11 | `/product/machine-learning/mosaic-ai-training` | OK — Mosaic AI Model Training |
| P12 | `/product/genie` | OK — AI/BI Genie |
| P13 | `/product/databricks-apps` | OK — Databricks Apps |
| P14 | `/product/business-intelligence` | OK — AI/BI |

**Docs (docs.databricks.com/aws/en):**

| # | URL | Result |
|---|-----|--------|
| D1 | `/aws/en/agents/index.html` | OK — Agents hub (lifecycle, Omnigent, runtime) |
| D2 | `/aws/en/agents/quickstart` | linked from D1 (content via hub summary) `[unverified: page body not separately fetched]` |
| D3 | `/aws/en/ai-gateway/index.html` | OK — Unity Gateway overview + feature index |
| D4 | `/aws/en/mlflow` | OK — MLflow overview (3.4) + asset inventory |
| D5 | `/aws/en/mlflow3/genai/eval-monitor/` | OK — GenAI evaluation & monitoring |
| D6 | `/aws/en/mlflow3/genai/tracing/overview` | OK — MLflow Tracing |
| D7 | `/aws/en/mlflow3/genai/agent-observability-and-quality` | OK — agent observability + quality loop |
| D8 | `/aws/en/genie/` | OK — Genie overview + family |
| D9 | `/aws/en/genie/budgets` | OK — Genie budgets |
| D10 | `/aws/en/genie-agents/set-up` | OK — Genie Agent authoring |
| D11 | `/aws/en/genie-agents/tune-quality` | OK — Genie Agent quality tuning (authoring UI) |
| D12 | `/aws/en/large-language-models/ai-functions` | OK — AI Functions |
| D13 | `/aws/en/ai-gateway/cost-observability` | OK — cost observability + usage dashboard |
| D14 | `/aws/en/ai-gateway/smart-routing` | OK — Smart Router |
| D15 | `/aws/en/ai-gateway/budgets` | OK — gateway budgets |
| D16 | `/aws/en/ai-gateway/govern-coding-agent-tutorial` | OK — coding-agent governance (guardrail → `ASK`) |
| D17 | `/aws/en/machine-learning/model-serving/` | OK — Model Serving overview |
| D18 | `/aws/en/ai-search/ai-search` | OK — AI Search |
| D19 | `/aws/en/generative-ai/agent-bricks/intelligent-document-processing` | OK — IDP |
| D20 | `/aws/en/generative-ai/agent-bricks/document-parsing` | OK — Document Parsing (IDP lane) |
| D21 | `/aws/en/generative-ai/agent-bricks/info-extraction` | OK — Information Extraction (new version) |
| D22 | `/aws/en/generative-ai/agent-bricks/classification` | OK — Classification (IDP lane) |
| D23 | `/aws/en/machine-learning/manage-model-lifecycle/` | OK — model versions, aliases, lineage UI |
| D24 | `/en/mlflow3/index.html`, `/aws/en/agents/evaluate-improve.html`, `/aws/en/mlflow/genai/eval-monitor/evaluate-app.html`, `/aws/en/document-ai`, `/aws/en/document-intelligence`, `/aws/en/machine-learning/feature-serving` | 404 / moved (recorded to fix the benchmark's stale paths) |

**Internet sources:**

| # | URL | Result |
|---|-----|--------|
| I1 | `databricks.com/resources/demos/videos/agent-bricks-overview` | OK — 3m25s Agent Bricks demo (video page) |
| I2 | `databricks.com/dataaisummit/session/prototype-production-agent-bricks` | OK — Data + AI Summit demo-led session: multi-model access, tools, memory, traces, evals, monitoring, deployment |
| I3 | `blog.databricks.com/introducing-agent-bricks` | linked from I1 `[unverified: body not fetched]` |

### 1.2 Screenshots viewed (20 PNGs, all downloaded and inspected with the read tool)

Source pages in brackets. Local files `v4f_NN.png` in the session temp dir.

| File | What it shows (as viewed) | Source |
|---|---|---|
| v4f_01 | Unity Gateway **spend control**: Donut of spend by endpoint, line chart of spend over time, traffic-split table with per-route percentages and USD cost | D3 |
| v4f_02 | **Smart routing** config: lead model + delegated models list with provider-route and per-1M token price columns | D14 |
| v4f_03 | Gateway **usage dashboard**: KPI cards + stacked time-series of request volume colored by model route | D13 |
| v4f_04 | **Model serving endpoint list**: name, state, version, scale-to-zero columns | D3 |
| v4f_05 | **Guardrail policy builder**: left action rail, guardrail rule rows (unsafe content, PII), scope selector (All traffic / subset) | D3 |
| v4f_06 | **Traces table**: request/response span rows with latency and token counts | D3 |
| v4f_08 | **Omnigent multi-agent PR-review UI**: agent conversation with code-diff panel, tool-call transcript, human approval prompt before merge action | D1 |
| v4f_12 | **Unity Catalog cost-analysis dashboard** (2528×1414): top-N cost tables, warehouse spend graphs | D13 |
| v4f_13 | **MLflow experiment tracking UI**: run list, metric columns, run comparison chart | D4 |
| v4f_14 | **Model details — traces tab**: trace waterfall with LLM spans, token/latency per span | D6 |
| v4f_15 | **Unity Catalog model version page**: version list, aliases chips, stage history, deployment-job activity log with approval records | D23 |
| v4f_17 | **MLflow evaluate run — actions menu**: run scorer / compare / register actions | D5 |
| v4f_18 | **Add scorer dialog**: scorer-type selector rows (built-in judges, custom), dataset picker | D5 |
| v4f_20 | **First trace detail view**: span tree left, payload/attributes right, feedback column | D6 |
| v4f_21 | **Genie budget screen**: shared + per-user threshold rows, current-spend meters | D9 |
| v4f_22 | **Genie Agent Examples tab**: curated question→verified-answer pairs with Accept/Reject controls | D11 |
| v4f_28 | **Document Parsing UI** (2754×1580): left document viewer with page navigation, right parsed structured output with field provenance, layout-preserving tables | D20 |
| v4f_29 | **Agent Bricks agent authoring canvas**: agent-type selector, schema/config form, output preview | D21 |
| v4f_30 | **Agent Bricks evaluation overview** (1999×1678): scorecard per metric, eval-set rows, pass/fail badges | D21 |
| v4f_32 | **Classification review UI** (3177×1770): review table of extracted/classified rows with source citation and human correction entry | D22 |

Not viewed (downloaded only, therefore not used as evidence): v4f_07, 09, 10, 11, 16, 19, 23–27, 31.

---

## 2. Stack map

```mermaid
flowchart TB
  subgraph Authoring
    AB[Agent Bricks authoring]
    OM[Omnigent meta-harness]
    GA[Genie Agent authoring]
    AP[Databricks Apps]
  end
  subgraph Runtime
    AR[Agent Runtime + AgentKit]
    DS[DurableAgentServer]
    MEM[Lakebase-backed memory]
    SB[Databricks Sandbox]
  end
  subgraph ControlPlane
    GW[Unity AI Gateway]
    GR[Guardrails + rate limits]
    BU[Budgets + spend controls]
    SR[Smart Router]
  end
  subgraph DataAndEval
    VS[Vector Search + AI Search]
    ML[MLflow 3 eval + tracing + registry]
    FU[AI Functions + Doc Intelligence]
  end
  AB --> AR
  OM --> AR
  GA --> AR
  AR --> GW
  AR --> ML
  AR --> VS
  AR --> FU
  GW --> GR
  GW --> SR
  GW --> BU
  AP --> AR
  ML --> SB
```

---

## 3. Agent Bricks (agent authoring + Omnigent + runtime)

**Capabilities.** Lifecycle loop marketed as *Build · Ground · Deploy · Evaluate · Govern · Learn* with the tagline "Build AI that you own". Task-specific agent types: **Custom Agent** and specialized bricks — Document Intelligence, Information Extraction, Classification (all §7), plus retrieval-style "Topic Expert"-class agents (naming per docs family). **Omnigent** is the meta-harness orchestrating multiple agents (e.g. multi-agent code review); the platform exposes **Agent Runtime**, **AgentKit** (agent-building primitives), **DurableAgentServer**, and **Databricks Sandbox** (isolated tool execution). **Agent memory** is backed by **Lakebase** and shared across agents via a unified memory API (D1). Docs link set for building agents lives at `/aws/en/generative-ai/agent-framework/build-agents` (I1).

**Human-lane UI.** Authoring canvas (v4f_29): agent-type selector, natural-language goal input, schema/config forms, output preview. Evaluation overview (v4f_30): metric scorecards, eval-set rows, pass/fail badges. For the PR-review scenario the Omnigent UI (v4f_08) shows a code-diff panel and tool transcript alongside the agent conversation.

**Agent-lane UI.** Same canvas exposes "Use Agent" export targets → SQL Editor / Notebook / Model Serving (D12, D19); structured output is written to a default storage area deleted with the agent.

**HITL gates (vs Voyant REJECT-SELF).** The Omnigent demo UI shows a **human approval prompt before the agent executes a write action** (merge/PR write) (v4f_08) — an interrupt-and-ask pattern at the tool boundary. Unity Gateway's coding-agent tutorial formalises this as a custom guardrail returning `ASK` (D16). **Key difference vs Voyant:** approval here is *permission to proceed* decided by whoever holds the approval role in the workspace, and the action afterwards still executes under the agent's identity. Voyant REJECT-SELF (AC-AG-003) is stronger: the agent refuses self-approval as a class and an **independent approver** signs a forward-only receipt; there is no "approve my own action" path at all. Databricks has no documented equivalent of forward-only receipts / undo-by-new-receipt at the agent-action level (deployment jobs have approval steps + activity log — §5).

**Eval / observability.** Agent Bricks evaluation overview (v4f_30) with scorecards; deep eval and trace tooling in MLflow (§5). Quality loop per D7: *trace → find failure → add feedback → author scorer → fix → evaluate → monitor*.

**Cost / budget controls.** Gateway budgets apply to agent traffic (§6); Agent Bricks docs warn agents consume tokens during authoring runs; cost attribution via gateway usage tags (§6).

**Screenshot evidence.** v4f_08, v4f_29, v4f_30.

---

## 4. MLflow 3 — experiments, registry, evaluation, tracing, prompts

**Capabilities.** Managed MLflow 3.4 (D4). **Experiments/runs** with metric columns and comparison charts (v4f_13). **Model Registry** in Unity Catalog: model versions, **aliases** chips, stage history, lineage graph (D23, v4f_15). **GenAI evaluation**: datasets, scorers — built-in LLM judges for Correctness / Completeness / Fluency plus custom scorers (v4f_17, v4f_18); **human feedback** on outputs is captured in the web UI and joins the eval tables (D5). **MLflow Tracing**: UC Delta-backed trace storage, OpenTelemetry-compatible; span trees with payload/attribute inspectors and a feedback column (v4f_14, v4f_20). **Prompt Registry** with versioning; **agent versioning**; **monitoring + alerts** including PII-leakage detection (D5). **Deployment Jobs** with an **approval step** and an activity log rendered on the UC model version page (v4f_15).

**Human-lane UI.** Experiments → Runs → Compare; Evaluate run actions menu (v4f_17); Add scorer dialog (v4f_18); human feedback on traces (v4f_20); registry version page with aliases + approval activity (v4f_15).

**Agent-lane UI.** Programmatic scorers via SDK/API; tracing auto-instrumentation for agent frameworks; eval runs triggered as jobs.

**HITL gates (vs Voyant REJECT-SELF).** Deployment Jobs' approval step is the closest MLflow analogue to a CRUCIBLE gate: promotion is *recorded* in an activity log on the model version. But it gates **deployment**, not **activation-of-agents**, and the log is UC metadata rather than an append-only forward-only receipt chain with undo-by-new-receipt. Voyant's CRUCIBLE (hard eval gate pre-activation) + forward-only receipts remain a superset. Databricks human feedback in evals is *signal*, not a gate.

**Eval / observability.** §this + D7 quality loop; trace → scorer → monitor; PII-leakage monitor is a notable built-in.

**Cost / budget controls.** Eval jobs are billed as jobs; gateway budgets cover inference (§6). No eval-specific budget policy documented `[unverified]`.

**Screenshot evidence.** v4f_13, v4f_14, v4f_15, v4f_17, v4f_18, v4f_20.

---

## 5. Unity AI Gateway (inference control plane)

**Capabilities.** Marketing line: *"control plane for access, security and cost across models, agents, MCPs, tools and coding agents"* (P5). Documents itself in three lanes: **Model Services** (inference endpoints, provider routes), **Agents & MCP services**, **Coding agents** (govern-coding-agent tutorial, D16). **Service policies** (OpenAI-compatible service policy naming in D3 index). **Built-in guardrails**: unsafe content, jailbreak, hallucination detection, sensitive-data/PII checks; **custom LLM-judge guardrails**; **rate limits**; **traffic splitting** with fallbacks across provider routes (v4f_01); **Smart Router**: lead model + delegated fallback models with per-token price table (v4f_02, D14). **MCP governance**: MCPs tab → Policies tab → New policy → Guardrail → custom function → `ASK` verdict for write tools such as GitHub MCP merges (D16).

**Human-lane UI.** Policy builder (v4f_05): guardrail rule rows with scope selector (all traffic / subset), action rail; usage dashboard (v4f_03) with Overview · Spend · Service tags · Request tags · Coding-agent-sessions tabs and an **"Ask Genie"** button inside the dashboard (D13); model list with price columns (v4f_02); traces table (v4f_06).

**Agent-lane UI.** OpenAI-compatible endpoints; policies enforced server-side; usage/inference tables `system.ai_gateway.usage`, `system.ai_gateway.external_model_spend`, `system.billing.usage` for programmatic cost queries (D13).

**HITL gates (vs Voyant REJECT-SELF).** The custom guardrail returning `ASK` **pauses a tool call for human approval** — the strongest documented agent-side HITL primitive in this stack. Approval semantics: a policy-bound human (workspace/permission holder) approves; the action then executes. Versus REJECT-SELF: Databricks *can* ask a human; Voyant makes self-approval structurally impossible and requires an independent approver's receipt. Also note: `ASK` is a policy you must author; REJECT-SELF is a constitutional default (fail-closed, like AEGIS).

**Eval / observability.** Cost observability (D13): spend charts (v4f_01), usage dashboard (v4f_03), UC cost-analysis dashboard (v4f_12); traces (v4f_06); **Governance Hub → AI page** consolidates gateway governance.

**Cost / budget controls.** **Budgets** (D15) with **email / block-usage / webhook** actions, near-real-time (minutes-scale) enforcement; **Budget Manager** and **Budget Viewer** roles; account-console Usage → Budgets screen with threshold rows + spend meters (v4f_21 shows the Genie-scoped variant, D9); tagging model `databricks-product:genie` for Genie spend; shared + per-user thresholds.

**Screenshot evidence.** v4f_01, v4f_02, v4f_03, v4f_04, v4f_05, v4f_06, v4f_12, v4f_21.

---

## 6. Vector Search / AI Search (retrieval)

**Capabilities.** **AI Search** (D18): managed hybrid retrieval — BM25 + vector, **automatic index sync** from Delta/UC sources, HNSW/L2 indexes, **reranking**, and a **retrieval-quality evaluation (Beta)**: label relevance on query–document pairs and score indexes against a labeled set. UC ACL inheritance; index identity is a service principal. **Vector Search** is the underlying vector-index product (chunking + embedding + index) referenced by Agent Bricks "Ground" and by RAG tutorials (P10).

**Human-lane UI.** Index management + eval labeling screens (D18 documents them; screenshots not captured for this surface `[unverified: UI layout]`).

**Agent-lane UI.** Query APIs consumed by agents (AI Functions `ai_search`/`ai_prep_search`, D12) and by Agent Bricks Ground step.

**HITL gates.** Relevance labeling is human-in-the-loop *data work*, not an action gate. No REJECT-SELF analogue (retrieval is read-only).

**Eval / observability.** Retrieval-quality eval Beta (D18) — direct precedent for Voyant screen 27.

**Cost / budget controls.** Index storage + query serving billed; gateway budgets cover LLM-side retrieval traffic. `[unverified: retrieval-specific budgets]`.

**Screenshot evidence.** none captured for this surface.

---

## 7. AI Functions + Document Intelligence (IDP lanes)

**Capabilities.** **AI Functions** as SQL: `ai_parse_document`, `ai_extract`, `ai_classify`, `ai_prep_search`, `ai_search`, `ai_enrich`, `ai_query` (D12). REST call limits: 100 pages/document, 250 req/min. **Document Intelligence** (P6, D19) "parse, extract and classify enterprise documents at scale" with **5 IDP lanes**:
1. **Document Parsing** (D20): layout-preserving Markdown output, side-by-side source/parsed view (v4f_28), "Use Agent" → SQL Editor / Notebook.
2. **Information Extraction** (D21): schema-driven extraction to structured JSON; **Generate Schema** from natural-language description, manual field builder, direct JSON editor; per-run options **Precision mode**, **Citations** (source references for every extracted field), plus validation options; results shown per input with re-run on schema change.
3. **Classification** (D22): human review table of classified rows with source citation and correction entry (v4f_32).
4. **Document Intelligence agent** (custom Agent Bricks agent over docs) (D1).
5. **IDP pipeline tutorial** for end-to-end assembly (D19 links it).

**Human-lane UI.** Side-by-side document viewer + parsed output (v4f_28); schema builder with Generate Schema; review/correction table (v4f_32).

**Agent-lane UI.** SQL functions in pipelines; "Use Agent" export; structured output consumed by downstream agents.

**HITL gates (vs Voyant REJECT-SELF).** The Classification review table is human-corrected output — quality HITL, not action-approval HITL. Citations give provenance per field. No gate semantics beyond review; Voyant's document lane (screen 25) can pair citations with CRUCIBLE eval gates and DSR/LOPDP cell-level sovereignty, which Databricks documents at UC permissions level only.

**Eval / observability.** Agent Bricks eval overview (v4f_30) covers IDP agents; per-field citations aid manual eval.

**Cost / budget controls.** Per-page processing billed to workspace; gateway budgets cover the underlying inference.

**Screenshot evidence.** v4f_28, v4f_29, v4f_30, v4f_32.

---

## 8. AI/BI Genie family, Databricks Apps, Assistant

**Capabilities.** **Genie family** (D8): Genie One, **Genie Agents** (formerly Genie Spaces/Code), Genie Code, Genie Ontology, Genie ZeroOps. **Genie Agent authoring** (D10/D11): ≤50 tables, Examples tab of curated question→answer pairs, up to **100 instructions** and **200 knowledge snippets**, **subagents (Beta, ≤50)**, **verified answers**, ACLs `CAN MANAGE`/`CAN EDIT`, per-user UC permissions enforcement at query time. **Genie Code** *suggests* SQL/context and the **human accepts** before execution. Genie API posts to Teams/Slack/Glean. **Budgets** scoped to Genie spend (D9, v4f_21). **Unity Catalog Business Semantics** + **Unity Ontology** give agents governed business context (D8). **Databricks Apps** (P13): Python apps (Dash/Gradio/Streamlit) on serverless compute with OIDC/OAuth and service principals — the app-hosting lane. **Databricks Assistant** is the in-workspace AI sidekick referenced across console UIs.

**Human-lane UI.** Examples tab with Accept/Reject (v4f_22); verified-answer curation; budget thresholds (v4f_21); Genie chat surfaces.

**Agent-lane UI.** Genie API for programmatic Q&A into chat tools; SQL suggestions needing human acceptance.

**HITL gates (vs Voyant REJECT-SELF).** Genie Code's "suggest → human accepts" is a **human-before-execute** gate for generated SQL — good precedent for Voyant screen 03 sql. It is acceptance of *generated code* by the requesting user, not independent approval of *agent actions*; REJECT-SELF still goes beyond.

**Eval / observability.** Examples/verified answers as eval corpus; tune-quality docs describe quality iteration (D11).

**Cost / budget controls.** Genie budgets (shared + per-user, block-usage option, v4f_21).

**Screenshot evidence.** v4f_21, v4f_22.

---

## 9. Model Serving, Model Training, Feature Serving

**Capabilities.** **Model Serving** (P8, D17): managed REST endpoints for models/agents, autoscaling + **scale-to-zero**, streaming, batch inference, endpoint list UI (v4f_04); Online Feature Store lookups referenced in serving docs. **Mosaic AI Model Training** (P11): fully managed AI Runtime with GPU clusters for custom training. **Feature Serving**: the standalone docs path 404s (D24); feature serving is documented under feature-store + model serving `[unverified: dedicated surface not re-verified]`.

**Human-lane UI.** Endpoint list + version detail (v4f_04, D23); UC model version page with aliases + deployment activity (v4f_15).

**Agent-lane UI.** REST invocation; deployment jobs with approval step (§4).

**HITL gates.** Deployment-job approval step + activity log (v4f_15) — promotion gate, receipt-like but UC-metadata, not forward-only receipts.

**Eval / observability.** MLflow eval/trace (§4); serving logs/inference tables.

**Cost / budget controls.** Gateway budgets + spend dashboards (§5); scale-to-zero as cost control.

**Screenshot evidence.** v4f_04, v4f_15.

---

## 10. Agent evaluation & monitoring (cross-cutting)

The observability-and-quality doc (D7) defines the loop **trace → find → feedback → scorer → fix → evaluate → monitor**, with: trace browser (v4f_14, v4f_20), human feedback joins, scorer authoring (v4f_17, v4f_18), scheduled monitoring with alerts (incl. PII leakage), and quality eval at authoring time (v4f_30). Cost observability is folded into the same governance story via Governance Hub AI page + usage dashboard "Ask Genie" (D13).

---

## 11. HITL semantics — consolidated vs Voyant REJECT-SELF

| Dimension | Databricks (as documented) | Voyant anchor |
|---|---|---|
| Trigger | Optional policy: custom guardrail returns `ASK` (D16); Omnigent demo prompts before write (v4f_08); Genie Code suggests→accept | REJECT-SELF constitutional: agent cannot approve own action (AC-AG-003) |
| Approver | Permission-holder in workspace | Independent approver, receipted |
| Record | UC activity log on model version (deployment jobs) | Forward-only receipts; undo-by-new-receipt |
| Default posture | Fail-open unless policy authored (guardrails opt-in per service policy) | Fail-closed AEGIS 4-layer |
| SQL/code suggestion | Human accepts before run (Genie Code) | Screen 03 sql — same spirit, plus receipts |
| Pre-activation eval | Deployment job approval (deployment, not activation) | CRUCIBLE hard gate pre-activation |

## 12. Cost & budget controls — consolidated

Budgets with **email / block-usage / webhook**, near-real-time, Budget Manager/Viewer roles, shared + per-user thresholds, product tags (`databricks-product:genie`), system tables (`system.ai_gateway.usage`, `system.ai_gateway.external_model_spend`, `system.billing.usage`), spend charts + usage dashboard + UC cost-analysis dashboard (v4f_01, v4f_03, v4f_12, v4f_21). This is the most mature cost plane observed in this vendor study.

---

## 13. Voyant screen deltas

| Voyant screen | Databricks precedent | Delta for Voyant |
|---|---|---|
| 07 agents-mcp | Agent Bricks authoring canvas (v4f_29) + Omnigent multi-agent UI (v4f_08) + MCP policy `ASK` guardrail (D16) | Adopt policy-scoped MCP write gating with explicit `ASK` verdict type; keep REJECT-SELF as default and show independent-approver receipt, which Databricks lacks |
| 08 ml-evals | MLflow evaluate runs: scorer dialog (v4f_18), actions menu (v4f_17), eval scorecards (v4f_30) | Built-in + custom scorers with pass/fail badges; human feedback rows in eval tables; wire CRUCIBLE gate output to the same scorecard |
| 24 agent-ops | Traces UI (v4f_14, v4f_20), monitoring/alerts incl. PII leakage, quality loop (D7) | Trace waterfall + feedback column + "trace→scorer→fix" loop; PII-leakage monitor as shipped detector class |
| 25 document-intelligence | IDP 5 lanes; Document Parsing side-by-side (v4f_28); schema Generate/precision/citations (D21); classification review (v4f_32) | Side-by-side source↔parsed with per-field citations; natural-language→schema generation; precision mode; human correction table |
| 26 models-serving | Endpoint list + scale-to-zero (v4f_04); registry aliases + approval activity log (v4f_15) | Alias chips + deployment-job approval/activity log on the version page; scale-to-zero surfaced per endpoint |
| 27 retrieval | AI Search hybrid + reranking + **retrieval-quality eval Beta** (D18) | Relevance-labeling loop and scored retrieval eval on labeled sets; auto index sync from sources |
| 28 app-studio | Databricks Apps (serverless Python apps, OIDC/OAuth, service principals) (P13) | App hosting under workspace identity; "Use Agent" export targets (SQL Editor/Notebook/Serving) as app-to-agent glue |
| 03 sql | Genie Code suggest→human-accept (D8/D10); AI Functions as SQL (D12) | Suggested-SQL acceptance flow with receipts; SQL-callable doc/extract/classify/search functions |

---

## 14. Top 10 Voyant deltas (summary)

1. **`ASK` guardrail verdict** (gateway policy → pause tool call for human) — port into 07 agents-mcp as a first-class verdict alongside REJECT-SELF.
2. **Independent-approver receipts gap**: Databricks approval is permission-holder sign-off with UC activity logs; Voyant's forward-only receipts + undo-by-new-receipt remain the differentiator — make it visible in 24 agent-ops.
3. **Scorer dialog + built-in judge families + pass/fail scorecards** (v4f_17/18/30) → 08 ml-evals.
4. **Trace waterfall with feedback column and PII-leakage monitoring** (v4f_14/20, D5) → 24 agent-ops.
5. **IDP side-by-side document view with per-field citations + Generate Schema + Precision mode** (v4f_28, D21) → 25 document-intelligence.
6. **Human correction/review tables for extraction & classification** (v4f_32) → 25.
7. **Registry alias chips + deployment-job approval step with activity log on the version page** (v4f_15) → 26 models-serving (CRUCIBLE-adjacent but deployment-scoped).
8. **Retrieval-quality eval Beta: label relevance → score index** (D18) → 27 retrieval.
9. **Budgets with block-usage/webhook, near-real-time, per-user + shared thresholds, Budget roles** (D15, v4f_21) → cost plane across 24/26.
10. **Genie Code "suggest → human accepts" for generated SQL** (D8) and SQL AI Functions (D12) → 03 sql.

**Gaps where Voyant leads (keep):** REJECT-SELF as constitutional fail-closed default vs opt-in policies; CRUCIBLE pre-activation hard eval gate; forward-only receipt chain with undo-by-new-receipt; AEGIS 4-layer fail-closed posture; cell-level sovereignty/DSR (LOPDP/GDPR) — Databricks documents UC permissions + lineage only.

**Corrections to benchmark §2.1 paths:** `/en/mlflow3/index.html`, `/aws/en/agents/evaluate-improve.html`, `/aws/en/mlflow/genai/eval-monitor/evaluate-app.html`, `/aws/en/document-ai`, `/aws/en/document-intelligence`, `/aws/en/machine-learning/feature-serving` are dead; live homes are `/aws/en/mlflow3/genai/*`, `/aws/en/agents/*`, `/aws/en/generative-ai/agent-bricks/*`.
