# Palantir AIP + Gotham + Apollo — Agentic & Mission Stack (deep vendor study)

- **Date:** 2026-12-16 (live web research on this date)
- **Method:** marketing pages, docs.palantir.com markdown, blog.palantir.com long-form, learn.palantir.com, build.palantir.com, plus 18 product screenshots downloaded and **visually inspected** (index in §0.2). Only UI that was actually viewed is described as UI; everything else is marked `[unverified]`.
- **Relation to prior research:** this doc **deepens** `08-PALANTIR-BENCHMARK.md` (screens/features level) and `palantir-grounding-aip-devplatform.md` (Foundry doc-level: Ontology/Data/Workshop/AIP docs features). Those covered the 2024–25 core stack. This doc adds what they did not cover: marketing positioning, **Gotham**, **Apollo**, learn.palantir.com, blog/third-party layers, and the 2026 agentic surfaces (**AIP Evolve, Boardroom, AI FDE, AIP Observability, Agentic Runtime, Ontology-MCP**). Where the prior docs already establish a fact, it is cited, not restated.
- **Constraints honored:** no model-brand strings (screenshots contain them; described generically here), no raw color values, mermaid labels free of parens/colons/quotes/section-sign.

---

## 0. Coverage log

### 0.1 Surfaces — covered vs skipped

| Surface | Status | Sources |
|---|---|---|
| palantir.com AIP platform page + AIP Defense | covered | marketing text extraction |
| palantir.com Gotham + Gotham Europa | covered | marketing text extraction |
| palantir.com Apollo + Apollo product | covered | marketing text extraction |
| Mission Manager (marketing) | covered | marketing text + architecture diagram (v2f_07) |
| AgentCamp / Bootcamp / developers / For Builders | covered (skim) | marketing text |
| docs: AIP overview, Evolve, Observability, Boardroom, Evals, AI FDE, Agent Builder, Agent Manager, Agent SDK, Assist/Chatbots, Markings | covered | docs markdown extracted |
| docs: Gotham security + third-party apps (3PA) | covered | docs markdown + console screenshot (v2f_29) |
| docs: Apollo core + change requests/approvers/environments/channels/constraints/authorization | covered | docs markdown + console screenshots (v2f_26, v2f_27) |
| blog: "Securing Agents in Production" (Agentic Runtime #1, 2026-01-22) | covered | full text |
| blog: "Connecting Agents to Decisions" (2026-04-28) | covered | full text |
| learn.palantir.com: agentic speedrun + e2e workflow courses | covered (page level) | webfetch course pages |
| build.palantir.com walkthroughs (Agent Studio build path) | covered (skim) | search results text |
| DevCon 4 "AIP Agents and Ontology-MCP" launch | partial | search result listing; talk content `[unverified]` |
| AIP Logic / Chatbot Studio / Agent Studio doc details | referenced, not re-covered | already in `palantir-grounding-aip-devplatform.md` |
| YouTube talk transcripts, AIPCon session videos | **skipped** (no transcripts fetched) | — |
| Apollo solutions/content-hub/get-started pages | **skipped** (adds positioning only) | — |
| docs: realtime-audio, document-intelligence, threads deep pages | **skipped** (covered or low delta vs prior docs) | — |

### 0.2 Screenshot evidence index (downloaded 2026-12-16; "viewed" = visually inspected)

| File | Content | UI? | Viewed |
|---|---|---|---|
| v2f_01 | AIP Terminal defense UI: chat + alert card with "Hand-off Inspector", SAR imagery layer, map panel "Battlefield Overview" | yes | yes |
| v2f_07 | Mission Manager architecture diagram: Business Data / Ontology / Decision Capture & Learning / Analytics-Reporting-ML inside "Accredited Ecosystem", feeding Reporting & Applications | diagram | yes |
| v2f_11 | AIP Evolve "Start an Evolution" wizard — steps Goal → Validation strategy → Agent constraints → Review | yes | yes |
| v2f_12 | AIP Evolve run "Agent graph" — orchestrator iterations with specialist child nodes | yes | yes |
| v2f_13 | AIP Evolve Proposal review — the flagship HITL gate screen | yes | yes |
| v2f_14 | AIP Observability Workflow Lineage trace — span waterfall + node-type legend | yes | yes |
| v2f_15 | Boardroom workspace homepage — orchestration modes + creation workflows + configuration | yes | yes |
| v2f_16 | AIP Evals suite Overview — test cases, metrics, run history dataset | yes | yes |
| v2f_17 | Agent Manager session debugging view | yes | yes |
| v2f_18 | Agent Manager session trace view | yes | yes |
| v2f_19 | Agent Manager session logs — durable suspension marker | yes | yes |
| v2f_20 | AI FDE overview hero panel | yes | yes |
| v2f_21 | Agent Builder "add tool options" — tool-grant picker | yes | yes |
| v2f_22 | Agent Builder preview/debug session (tall capture) | yes | yes |
| v2f_23 | Agent Builder system-prompt editor with tabs | yes | yes |
| v2f_26 | Apollo change-request approval UI | yes | yes |
| v2f_27 | Apollo change-request configuration diff view | yes | yes |
| v2f_29 | Gotham third-party-application admin console (markings/roles/3PA) | yes | yes |
| v2f_02/03/04/08 | marketing slides, photos, news clip — not product UI | no | seen, excluded |
| v2f_05/06/09/10/24/25/28/30 | downloaded but not inspected | unknown | **no** — no claims drawn |

**18 screenshots viewed** (target ≥15 met). All UI descriptions below trace to the viewed set or to written docs.

---

## 1. AIP platform core

**Capabilities.** Model hubs give "scalable access to a wide range of commercial and open-source models" regionally dispersed; admins control model access by org/group/geography/category and can **segment** permission to use models in workflows (e.g. in-platform guidance) from permission to use them for agent building. All utilization tracked as unified resource management (token usage per project/workflow/user). Customers can register their own models. The Ontology (data+logic+action+security) is the shared substrate for humans and agents (blog "Connecting Agents to Decisions", full text read).

**Human-lane UI.** Model/catalog admin surfaces exist but were not screenshotted `[unverified]`; the human lane is the familiar Foundry app suite (Workshop apps, per prior research).

**Agent-lane UI.** Agents are "stateful control loops" over a stateless reasoning core, triggered by Ontology updates, schedules, or external events; orchestration is a platform-wide primitive (blog Agentic Runtime #1). DevCon 4 introduced **Ontology-MCP** for agent↔ontology tool connection (launch listing read; talk content `[unverified]`).

**HITL gates.** Permission triple per agent run: (1) configuring/owning user, (2) agent service user or OSDK scope, (3) on-behalf-of executing user — all enforced at runtime. Conditional effects respect the individual user's data policies (example in blog: outputs about region-restricted data only notify users who already hold that access; others "will not even be able to see record of the activity").

**Eval/observability.** Token accounting per project/workflow/user; per-trace Evals auto-tracking (§10).

**Screenshot evidence.** v2f_01 (defense terminal variant: alert card + hand-off inspector + geospatial layers).

## 2. AIP Logic

Covered at doc level in `palantir-grounding-aip-devplatform.md` (low-code orchestration builder, tools/functions, staged writes). New emphasis from Agentic Runtime #1: AIP Logic orchestrations run on the hardened ephemeral substrate (nodes cannot outlive 48 hours), with **fallback effects** packaging error info and retry policies (constant vs exponential backoff) — i.e. Logic is presented as one of the two pro/low-code entry points into the resilient agent runtime, not merely an automation canvas. HITL: Logic actions flow through the same Ontology Action staging model (staged by AI → human review → commit; blog "Connecting Agents to Decisions").

## 3. AIP Assist · Chatbots · Chatbot Studio

**Capabilities.** Chatbot Studio (formerly Agent Studio) lets non-developers configure LLM assistants with custom content sources, Ontology context, and tools (e.g. functions) — "without coding or LLM expertise" — and ship them to AIP Assist as **AIP Chatbots** for in-app guidance at scale (docs "Deploy AIP Chatbots to AIP Assist", full text read).

**Human-lane UI.** Assist is the in-platform guidance surface; chatbots appear embedded in Foundry apps. Detailed Assist UI already covered in prior grounding doc; not re-screenshotted.

**Agent-lane UI.** Chatbot config = content sources + Ontology context + tool grants (functions), managed in Chatbot Studio.

**HITL gates.** No chatbot-specific gate documented in fetched pages; agents inside chatbots inherit the platform action-staging model `[unverified]` for chatbot-specific overrides.

**Eval/observability.** Chatbot Studio marketplace + session logging exist per docs IA (not re-fetched; prior research).

## 4. Agent Builder · Agent Manager · Agent SDK

**Capabilities.** Agent Builder (docs "Getting started", full text read): create agent → pick language model → **system prompt** + optional **initial user message** → add **inputs**, pre-computed **variables** (chainable operations, templates), and **tools** → test in **Preview** → publish. Tools can be Functions or third-party **MCP servers**. Inputs are typed (string etc.) and required/optional; `/` in a prompt inserts input or variable values.

**Human-lane UI.**
- v2f_23: system-prompt editor with **tabs** for system prompt and initial user message, with insert-menus for inputs/variables — guidance text visible in-editor.
- v2f_21: the **tool-grant picker** — a catalog of tools with per-tool grant options; this is the agent-lane permission surface: you grant capabilities per agent, not per platform.
- v2f_22: Preview/debug session — a running agent conversation with tool-call transcript for iterative debugging before publish.

**Agent-lane UI.** Session completion is configurable (session-completion options; image downloaded but not inspected — `[unverified]` detail). Agent SDK: programmatic agent authoring under the same runtime (docs overview fetched; no UI).

**HITL gates.** Per-tool grants are the static gate; runtime gates live in the action-staging layer (§14).

**Eval/observability.**
- v2f_17: Agent Manager **session debugging** — per-session conversation and tool-call inspection.
- v2f_18: session **trace** view for a single agent session.
- v2f_19: session **logs** view — contains a durable marker: *Execution suspended while waiting for signal* — i.e. agent sessions can **park** awaiting an external/human signal and resume later. This is first-class durable HITL in the logs themselves.

## 5. AI FDE (Forward Deployed Engineer)

**Capabilities.** An in-platform build agent that operates **entirely under the user's identity** — "not a separate service account or bot"; every action passes the same permission checks, governance, and audit logging as manual actions (docs "Security and governance", full text read). **Modes** (transform data, modify ontology, write functions, build applications, governance…) load the right docs/tools per task; **capabilities** are granular cross-mode abilities (docs "Modes and capabilities", full text read). **AIP Skills** packages task knowledge; **prefill sessions** start from pre-loaded context.

**Human-lane UI.** v2f_20: the AI FDE entry/hero panel (task input surface).

**Agent-lane UI.** Mode auto-selection from the task description; agents may switch modes mid-task. The blog's Onyx scenario credits AI FDE with connecting data/logic/action sources into the ontology in the first place.

**HITL gates** (the strongest documented approval matrix in the stack):
- **Tool approval system** requires explicit user confirmation for sensitive actions (documented as built-in, beyond server-side permission enforcement).
- If the user lacks a permission, so does AI FDE — "permission errors are identical to what you would see" manually.
- Applies uniformly to OSDK app creation, ontology edits, dataset builds, code repository operations.

**Eval/observability.** Inherits platform audit logging for every action taken on the user's behalf.

**Screenshot evidence.** v2f_20. (Approval-dialog UI not screenshotted in fetched set `[unverified]`.)

## 6. AIP Evolve (2026 — fleet self-improvement)

**Capabilities.** A closed loop where an **agent fleet improves agent artifacts** (prompts, models, functions) against a goal: define Goal + Target, choose a **Validation strategy** (test cases / eval suites / runtime checks), set **Agent constraints** (allowed change types, iteration cap), then the fleet iterates and produces a **Proposal**. Docs pages: evolve-overview, create-evolution, view-evolution, evolution-template (`[unverified]` for doc details not re-read; UI below is viewed).

**Human-lane UI.**
- v2f_11: "Start an Evolution" **wizard** — step rail Goal → Validation strategy → Agent constraints → Review; Target and Goal cards; validation-strategy column chooser; allowed-change-types checkboxes and an **iteration cap**; a live preview of the prompt "sent to AI FDE" for the run. Human sets intent and bounds up front.
- v2f_13: **Proposal review** — status *Awaiting review*; per-proposal **KPI delta cards** (e.g. compute cost reduction, quality pass-rate); an automated **Verdict chip** ("Safe to proceed") with **Confidence** (High/Medium/…); **PROPOSAL change cards** showing concrete diffs — a model swap and a **System prompt diff**; a **Resolve** dropdown; a **Review in Branching** button opening the change in the Branching/Git surface; and **Resume with Feedback** with an attached feedback thread banner.

**Agent-lane UI.**
- v2f_12: run **Agent graph** — an Orchestrator stepping through iterations 1–3, spawning specialist children per iteration: Infrastructure Scout, Function Analyst, Test Suite Creator, Branch Creator, Model Swapper, Baseline + Candidate Eval Runner, Prompt Engineer, Proposal Writer, Report Writer. Nodes carry artifact/warning badges (e.g. produced diffs, failed checks). Toggle **Proposal | Agent graph**; run controls **Resume**, **Share**.

**HITL gates.** The proposal is the gate: nothing lands without review. Review happens as a **diff in Branching** (i.e. the change enters the same change-management substrate humans use), with a verdict + confidence pre-computed by the fleet, and **Resume with Feedback** sends the proposal back into the loop with human commentary. Constraint setting (allowed change types + iteration cap) is a preventive gate.

**Eval/observability.** Validation strategy = eval suites/test cases as the loop's objective; Baseline vs Candidate Eval Runner children run comparisons per iteration; KPI deltas summarized on the proposal.

**Screenshot evidence.** v2f_11, v2f_12, v2f_13 (the single richest HITL screen in the entire set).

## 7. Boardroom (2026 — multi-agent collaboration workspace)

**Capabilities.** Teams of agents around a **director agent** plus SME agents, for knowledge work: chat, panel deliberation, and creation of documents, slides, plans. Sessions are stored in the Ontology and can be embedded (iframe) into other apps (docs boardroom-overview/modes fetched; UI below viewed).

**Human-lane UI.** v2f_15: workspace homepage for a named team ("Aviation Engineering Team"): sidebar grouped **ORCHESTRATION MODES** (Home, Chat, Panel), **CREATION WORKFLOWS** (Documents, Slides, Plans), **CONFIGURATION** (Agents, Skills, Templates); header buttons **Configure Boardroom** and **Manage permissions**; central prompt box with model picker; **Recent sessions** list; mode cards to "Start a panel" / Chat / Documents / Slides / Plans.

**Agent-lane UI.** Agents + Skills + Templates are **configurable objects** of the Boardroom (not code); panel mode = multiple agents deliberating (docs-described; panel UI `[unverified]`).

**HITL gates.** Manage permissions button = workspace-level access control; per-session human participation is inherent (chat/panel are human-in-the-loop by construction). Deeper approval gates `[unverified]`.

**Eval/observability.** Session list = the audit trail at workspace grain; deeper metrics `[unverified]`.

**Screenshot evidence.** v2f_15.

## 8. AIP Evals

**Capabilities.** Evaluation **suites** target functions (including LLM functions/sub-agents) with test cases, expected values, and produced metrics; **Experiments** compare runs (docs experiments + metrics-dashboard + ontology-edits pages fetched; suite UI viewed).

**Human-lane UI.** v2f_16: suite **Overview** tab (plus Results tab): **Metrics** card (e.g. exact-string-match metric with its definition), **Test Cases** table (test name, review affordance, expected value, 4 rows in the sample), a right **Details** panel listing **Target functions**, **Function parameters** (inputs/output), **Produced metrics**, and a **Run history dataset** with "Create dataset"; toolbar: **Run evaluation suite** (+gear for run options), **Edit evaluation suite**, **Metrics dashboard ↗** (cross-link to dashboard app), Share; bottom "View run results".

**Agent-lane UI.** Evals are objects agents themselves consume: AIP Evolve's Baseline/Candidate runners execute suites (v2f_12), and Agentic Runtime #1 states that for LLM-driven functions **the associated Evals suites are automatically tracked** — calls/responses are accounted over time within the suite's rubrics.

**HITL gates.** "Review" affordance per test case = human adjudication of expected values (visible in v2f_16); suite edits are explicit (Edit evaluation suite).

**Eval/observability.** Run history as a **dataset** (i.e. eval telemetry is itself data, queryable/joinable); metrics dashboard app; per-call drift accounting via auto-tracked suites (blog).

**Screenshot evidence.** v2f_16.

## 9. AIP Observability (2026)

**Capabilities.** "Data-to-decision" monitoring: distributed tracing across chained executions, P95 and run-history metrics, log search/export (docs observability-overview + workflow-lineage fetched).

**Human-lane UI.** v2f_14: **Workflow Lineage** trace view — node-type **legend with counts** for a run (Action 5, Function 4, AIP Logic function 1, Language model 2, OSDK application 1, Webhook 1); a run-history **waterfall** of nested spans (visible span names include function calls, request spans, "user code", "Loading linked objects"); tab set **Function code / Test run / Run history / Delete**; **Trace | Details** toggle.

**Agent-lane UI.** Traces are machine-readable (log export/streaming datasets for downstream automation; Quiver/Contour apps for high-scale telemetry analysis per blog).

**HITL gates.** None in the trace view itself; markings govern **log access** (§14).

**Eval/observability.** Every trace is "a launching point for deeper analysis": each data query ties to full **version history** of the data source incl. transformation logic; each function call ties to semantic versions and webhook/connection configs; LLM functions tie to their auto-tracked Evals suites (blog Agentic Runtime #1 — this is the deepest trace-to-lineage story in any competitor product studied so far).

**Screenshot evidence.** v2f_14.

## 10. AIP Defense · Mission Manager · Terminal

**Capabilities.** AIP Defense = AIP for classified/air-gapped enclaves; **Mission Manager** is the mission-thread application layer: from "request for forces" to demobilization, on a common deployment of data integration, AI-enabled workflows, and third-party **vendor apps** in an **Accredited Ecosystem** (marketing text; IL5/IL6 and FedRAMP High claims in Mission Manager materials — claim-level `[unverified]` beyond page text).

**Human-lane UI.** v2f_01: **AIP Terminal** defense UI — chat panel with an **alert card** exposing a **"Hand-off Inspector"** (inspect what the agent hands to the human), SAR imagery layer, and a **"Battlefield Overview"** map panel — a genuine three-pane mission console (chat + cards + geospatial).

**Agent-lane UI.** Mission Manager architecture (v2f_07 diagram): Business Data → Ontology → **Decision Capture & Learning** + Analytics/Reporting/ML inside the accredited boundary, feeding Reporting & Applications. "Decision Capture & Learning" as a named architectural block is notable: decisions (including agent decisions) are first-class captured data.

**HITL gates.** Hand-off Inspector (v2f_01) = per-alert human hand-off surface. Mission workflows follow the platform action-staging model.

**Eval/observability.** Decision capture + learning loop (diagram-level); specifics `[unverified]`.

**Screenshot evidence.** v2f_01, v2f_07.

## 11. Gotham

**Capabilities.** Gotham is the government/defense workspace platform (geospatial, ontology-linked ops). Public docs are thin: security overview (shared responsibility, defense-in-depth, threat model for high-side deployments) and **third-party application (3PA) authorization** over OAuth 2.0 — Gotham admins **register, enable, manage, disable/revoke** third-party apps centrally in **Platform Settings** (docs gotham/security/overview + platform-security-third-party, full text read). User-generated tokens, OAuth2 clients, and danger-zone actions (delete registrations) exist in the docs IA.

**Human-lane UI.** v2f_29: Gotham admin console page for a third-party application — app registration record with **markings/roles** context and 3PA management controls (enable/manage/revoke). This is the classic admin-lane: humans govern what external apps can enter the enclave.

**Agent-lane UI.** No agent-authoring UI documented in Gotham docs `[unverified]`; agentic use rides AIP Defense/Mission Manager.

**HITL gates.** 3PA lifecycle is approval-shaped (register → enable → revoke), with OAuth2 client management and danger-zone confirmations.

**Eval/observability.** Not documented in fetched Gotham pages `[unverified]`.

**Screenshot evidence.** v2f_29. (Europa page v2f_10 not inspected — no claims.)

## 12. Apollo (deployment/change management)

**Capabilities.** Autonomous deployment platform: **Auto-Discovery Agent** builds a **Live Software Catalog**; **Software Control Center** for fleet state; **Autonomous Deployment** adjudicates rollouts against **SLOs** — canary/blue-green, soak-time promotion gates, **automatic rollback on SLO violation**; "intelligent approval policies"; continuous vulnerability scanning (marketing text). Docs: environments, plans-and-constraints (declarative admission rules for plans), release channels, products/releases/versions, change requests, required approvers, recalling releases.

**Human-lane UI.**
- v2f_27: **Change request view** — metadata header (title, description, state) over a **configuration diff** (before/after of the proposed change) in the Changes tab of environments/installs, plus the global Change Requests app list with rich filtering (docs change-requests, full text read).
- v2f_26: **Approval UI** — reviewers submit approval against a pending change; statuses include Approved, Pending Approvals, and further workflow states (docs-stated).
- Docs also show a request-status pill (image downloaded, not inspected).

**Agent-lane UI.** The Auto-Discovery Agent populates the catalog; plans are machine-computed by the "core engine" and machine-checked against plans-and-constraints **before** human review — i.e. agents propose, policy filters, humans approve.

**HITL gates.** This is Palantir's most explicit multi-human gate: **required approvers** (who must approve, per policy), change-request states (Approved / Pending Approvals / …), and recall-releases as the post-hoc escape hatch. Combined with Apollo's SLO-based auto-rollback, the loop is: autonomous rollout ⇄ human approval ⇄ automatic rollback.

**Eval/observability.** SLO adjudication during soak/canary = runtime eval of the deployment itself; release channels segment risk; vulnerability scanning continuous (marketing; UI `[unverified]`).

**Screenshot evidence.** v2f_26, v2f_27.

## 13. Agentic Runtime — the cross-cutting security model (blog, 2026-01-22)

Five documented dimensions (post title: "Securing Agents in Production"):

1. **Secure/resilient access to the reasoning core** — multi-model hubs; access by org/group/geography/category; workflow-use vs agent-build permissions segmented; no prompt/completion retention by model providers, no training on customer data; unified token accounting; bring-your-own model registration.
2. **Insulated orchestration of agent executors** — hardened isolated workloads; every workload interaction authenticated, authorized, logged; nodes cannot exceed 48h lifetime so every orchestration is "designed for disruption"; fallback effects + retry policies; designed for tens of thousands of concurrent orchestrations.
3. **Granular policy across all memory forms** — working/episodic/semantic/procedural memory all served by the Ontology with one policy envelope: row/column restrictions, SSO-derived user attributes, markings propagated through pipelines, computed **at runtime for every interaction**; mutations audit-logged; session ledger of working-memory updates via Ontology Actions powers feedback-driven learning.
4. **Governed multimodal tools** — data-logic-action tool taxonomy; tool invocation requires access to underlying Ontology primitives; runtime validations on submission criteria (example: order update allowed only for certain agent groups, customer status, delivery window); **egress policies** for outbound connections and exports with mandatory markings; **provenance-based security** (shown at DevCon 4): nested tool call-chains resolved at runtime so marked data can't leak through composed tools, and **at "compile time" new tool versions are blocked from publishing if they violate policy**, with legible errors.
5. **Real-time observability + post-hoc audit** — trace collation across chained executions (§9); markings govern **log access** the same way they govern data; real-time export of telemetry to streaming datasets or authorized external exports.

**HITL reading:** the security model is what makes staged actions safe — every gate (approval, staging, marking) is enforced server-side regardless of which lane proposes the change.

## 14. Ontology as decision system (blog, 2026-04-28)

"Connecting Agents to Decisions" (full text read) is Palantir's human-agent teaming doctrine. Key mechanics relevant to Voyant:

- A decision = **data + logic + action**, governed by **security**; the Ontology models decisions, not data.
- **Decision lineage**: end-to-end record of when a decision was made, atop which data version, through which application — captured automatically and readable by humans **and agents**.
- **Scenarios**: simulated outputs and proposed changes are staged in a sandboxed Ontology subset; agents and humans explore consequences before commit.
- **Staged actions as the default HITL**: "in the default case, these actions … can only be staged by the AI, and are then handed off to a human for final review"; organizations **surgically choose** which trusted processes may auto-close the loop, and can expand/contract agent latitude instantly across all workflows.
- Agent trust is graduated: each deployed agent is "a new team member … gradually granted a wider purview as team members gain confidence."

```mermaid
flowchart LR
  A[Agent proposes action] --> B[Scenario staging]
  B --> C{Human review}
  C -->|Approve| D[Action commits with lineage]
  C -->|Feedback| A
  C -->|Reject| E[Discarded and logged]
  D --> F[Decision lineage feeds learning]
```

## 15. Developer & enablement surfaces

- **Foundry for Builders / developers page**: builder-oriented access tiers and SDK/OSDK story (marketing; skimmed).
- **AgentCamp / Bootcamp**: hands-on events — "customers are hands-on-keyboards and achieving outcomes with AI in a matter of hours" (blog). Time-boxed cohort enablement is itself a GTM product.
- **learn.palantir.com**: structured courses incl. **"Speedrun: Your First Agentic AIP Workflow"** — explicitly "an agentic workflow and **AIP-human teaming**" — and "Your First AIP Workflow" (course pages fetched at listing level; lesson content `[unverified]`).
- **build.palantir.com**: progressive walkthroughs (e.g. building AIP Agents from basic Q&A → dynamic tools → action-taking Workshop applications with bidirectional data flow; the noted design decision: retrieval context for small datasets vs Object Query tool for large/dynamic ones).

## 16. Cross-cutting HITL patterns (synthesis)

| Pattern | Where in Palantir | Mechanism |
|---|---|---|
| Staged action → human commit | Ontology Actions (default) | AI stages, human reviews, commit writes back with lineage |
| Proposal review with diff + verdict | AIP Evolve | KPI deltas, verdict+confidence, review-in-branching, resume-with-feedback |
| Durable suspension | Agent Manager logs | "Execution suspended while waiting for signal" — park/resume sessions |
| Tool-grant allowlist | Agent Builder | per-agent tool grants; runtime validations on invocation |
| Approval for sensitive ops | AI FDE | explicit user confirmation beyond permissions |
| Multi-human change approval | Apollo | required approvers, change-request states, recall releases |
| Auto-rollback as gate | Apollo | SLO adjudication, soak-time promotion, rollback on violation |
| Preventive constraints | AIP Evolve wizard | allowed change types + iteration cap set before the run |
| Access-governed audit | Everywhere | markings/purpose/role policies computed per interaction; logs governed like data |

**Reading for RFP:** Palantir's HITL story is not one dialog — it is a **ladder of trust** (constrain → stage → review → auto-close per trusted process) backed by server-side policy that no lane can bypass.

## 17. Voyant screen deltas

Legend: **AIP/Gotham better** = RFP must match or explicitly waive; **Voyant exceeds** = our differentiators to lead with; **no-equiv** = no counterpart found in this study (screenshots/docs level).

| Voyant screen | Palantir counterpart | AIP/Gotham better (RFP must match) | Voyant exceeds |
|---|---|---|---|
| 01 Mission Control | AIP Evolve run + Observability + Mission Manager/Terminal | Durable suspension-resume of agent runs (v2f_19); proposal gates with KPI deltas + verdict (v2f_13); Hand-off Inspector per alert (v2f_01) | Freeze & Kill fleet controls, forensics-first posture, single-pane live fleet — no Palantir equivalent seen |
| 04 Ontology | Ontology + decision model | Decision lineage incl. app + data version; scenarios sandbox; provenance-based tool security with compile-time publish blocks | ODL schema UX + Expedition Canvas + promotion review ergonomics (per 08-PALANTIR-BENCHMARK) |
| 07 Agents · MCP · Capsules | Agent Builder + Ontology-MCP | Tool-grant picker (v2f_21) with runtime validation criteria; MCP server tools first-class; Ontology-MCP launch | MCP-first, vendor-neutral capsule registry vs Palantir's Ontology-centric coupling |
| 08 ML Evals / CRUCIBLE | AIP Evals | Suites bound to target functions w/ run-history **as dataset** (v2f_16); LLM-function evals auto-tracked in traces; metrics dashboard cross-link | Agent scorecards + CRUCIBLE gate inline in serving path (26) — Palantir keeps evals and serving as separate apps |
| 09 Governance & Lineage | Observability Workflow Lineage + markings | Trace → data version history + transform logic; markings govern log access like data; purpose-based policies | Unified audit+undo ledger (15) — no undo-ledger equivalent found in AIP/Gotham docs |
| 14 Approvals Inbox | Evolve proposal review + Apollo change requests + AI FDE approvals | Resume-with-Feedback thread (v2f_13); required-approvers + change states (v2f_26/27); approval matrix in AI FDE | One cross-surface Trust Engine inbox w/ SLA — Palantir's approvals are per-product (Evolve, Apollo, AI FDE), not unified |
| 15 Receipts & Undo Ledger | decision lineage (partial) | Decision lineage is automatic and agent-readable | Undo as first-class product surface — **no-equiv** on Palantir side |
| 19 Workflows & Scheduler | AIP Logic / automations | Fallback effects + retry policies; Ontology-update triggers; 48h-ephemeral resilience | DAG/SLA-first scheduler UX; specifics `[unverified]` on both sides |
| 20 Compute & Runtime | Rubix + resource mgmt | Token accounting per project/workflow/user; ephemeral-by-design runtime; model-capacity management docs | Agent-sandbox + cost-attribution UX; Apollo-grade SLO rollout semantics not present in Voyant 20 |
| 24 Agent Ops | AIP Observability + Agentic Runtime | Span waterfall incl. LLM calls (v2f_14); permission triple incl. on-behalf-of; egress policies + export markings | Spend/limits/guardrails/anomalies in one ops screen; Palantir's cost ops UI not captured (`[unverified]`) |
| 26 Models & Serving | model hubs | Multi-hub catalog, no-retention/no-training assurances, bring-your-own registration, per-project usage | Canary + CRUCIBLE gate + registry lifecycle in one screen |
| 28 App Studio | Workshop/OSDK + Boardroom embed | Agents embedded in Workshop apps; Boardroom iframe embed; action writeback w/ connector safeguards | Git→build→deploy managed runtime + auth binding + agent slots as first-class; Palantir ships app building as Foundry primitives, not a studio screen |
| 29 Security Ops | Gotham platform security + 3PA + markings | 3PA OAuth2 register/revoke console (v2f_29); LLM data-access marking policy; provenance compile-time tool blocks | Agentic SIEM + Detection as Code + hunt — **no-equiv** in Gotham docs; Palantir security-ops UI is admin-console shaped, not SOC shaped |
| — (no Voyant screen) | **AIP Evolve** | Fleet self-improvement loop w/ constrained change + proposal gate (v2f_11/12/13) | **no-equiv** — nearest Voyant concept is CRUCIBLE evals driving upgrades; Evolve is an autonomous improvement *product* |
| — (no Voyant screen) | **Boardroom** | Director + SME agent teams; Documents/Slides/Plans creation workflows; Ontology-stored sessions (v2f_15) | **no-equiv** — Voyant has no multi-agent deliberation workspace |
| — (no Voyant screen) | **AI FDE** | In-platform build agent under user identity w/ mode scoping + tool approvals | **no-equiv** as a product; Voyant agent-dock is runtime, not a builder agent |
| — (no Voyant screen) | **Mission Manager** | Accredited third-party app ecosystem on one deployment; decision capture as architecture block | **no-equiv** — marketplace (21) is data-sharing shaped, not accredited mission-app shaped |
| — (no Voyant screen) | **Apollo** | SLO-adjudicated autonomous rollout + auto-rollback + required approvers | **no-equiv** — 28 deploys apps but has no soak/canary auto-adjudication |

### 17.1 Top deltas to carry into RFP answers (condensed)

1. **Staged-by-default actions with graduated auto-close** — match the ladder-of-trust framing (§16) in 14/01.
2. **Durable agent suspension/resume** (v2f_19) — Voyant 01/24 must show parked runs awaiting signal, not just queued tasks.
3. **Proposal review screen** (v2f_13): KPI delta cards + verdict + confidence + diff + feedback thread — the target shape for 14.
4. **Trace → data-version lineage** (v2f_14 + blog) — 09 must link spans to transform versions.
5. **Markings/purpose policies computed per interaction, logs governed like data** — 29 must claim log-access governance.
6. **Tool grants + runtime validation + provenance compile-time blocks** — 07 must show grant picker AND publish-time policy checks.
7. **Eval telemetry as datasets + auto-tracked LLM-function evals** — 08 must make runs queryable data.
8. **Multi-human change approval + auto-rollback** (Apollo, v2f_26/27) — 28 needs approver policy and SLO gates or a documented waiver.
9. **Decision lineage + scenarios staging** — 04/15 pair should expose decision records and sandboxed scenario diffs.
10. **Boardroom/Evolve/AI FDE have no Voyant equivalents** — position consciously: either scope gaps into the roadmap or beat them on unified Trust Engine (14), receipts/undo (15), and SOC-native security ops (29), which Palantir does not productize.

---

*End of study. Coverage caveats in §0.1; unviewed screenshots (v2f_05/06/09/10/24/25/28/30) carry no claims.*
