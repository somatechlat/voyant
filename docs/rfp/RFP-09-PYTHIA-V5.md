# RFP-09 — PYTHIA, Agent Platform — Build Specification

**Document ID:** VOYANT-RFP-09-PYTHIA-V5
**Version:** 5.0.0
**Date:** 2026-12-08
**Status:** Active
**Owner:** Voyant Platform Team
**Compliance:** ISO/IEC/IEEE 29148:2018 (requirements) · ISO/IEC 25010:2011 (quality) · ISO/IEC/IEEE 29119-1:2013 (testing)
**Series:** Voyant v5 Build Specifications (RFP-09). Companion docs: RFP-08 AEGIS (policy/marks — gateway authority), RFP-07 FATES (lineage for tool calls/agent sessions), RFP-03 CHRONOS (run lifecycle), RFP-06 MNEMOSYNE (sandbox branches for HITL staging).
**Program spine:** `docs/plans/2026-12-08-VOYANT-V5-OPEN-PALANTIR-MASTER-PLAN.md` (VOYANT-V5-MASTER-PLAN-5.0.0), esp. §3.6 and M3.
**Benchmark source:** Palantir Foundry / AIP platform research program, 2026-12-08 — this module owns functions **#35–41 and #47** of the Voyant v5 Palantir function inventory.

| Rev | Date | Author | Change |
|-----|------|--------|--------|
| 5.0.0 | 2026-12-08 | Voyant Platform Team | Initial issue. Post-cleanup baseline (2026-12-08 audit). |

**Evidence convention:** every "Voyant today" claim cites `file:line` verified by reading the repository on 2026-12-08 (post-cleanup working tree). Dead/fake code removed on that date (Ranger/Atlas clients, drift module, CAPTCHA stack, CDC, pipeline execution facade) is **not** described as existing. The stub permission checker in `apps/ontology/action_executor.py:127-133` ("Always returns True") is a stub being made real (AEGIS D-08.4); PYTHIA's P0 gateway requirements must not be satisfied by it or by prompt text.

**Table of Contents**

1. Purpose and Scope of This RFP
2. Module Charter
3. Palantir Benchmark — Voyant Today
4. Functional Requirements (RFP-09-FR-001…012)
5. Non-Functional Requirements (ISO/IEC 25010)
6. Technology Selection (ASF-first) & Exceptions
7. Deliverables & Milestones
8. Acceptance Test Plan (ISO/IEC 29119-flavored)
9. Out of Scope
10. Appendix (interfaces, open questions, naming map)

---

## 1. Purpose and Scope of This RFP

PYTHIA is the Voyant agent platform: the model broker, the **permission-inherited tool gateway**, tool auto-exposure of the ontology, workflow and conversational agent builders, pro-code agent SDKs, human-in-the-loop approval gates, and MCP in both directions. It is the Voyant answer to Palantir AIP — and the governing idea is AIP's own: give agents **tools grounded in the ontology**, run every tool call **under the caller's permissions**, and keep humans in the loop at adjustable confidence. PYTHIA makes that recipe open.

This RFP covers Palantir benchmark functions **35–41 and 47**:

| # | Function (scoped) | Palantir reference |
|---|---|---|
| 35 | Multi-vendor model broker: hosted/open-weight/customer-hosted LLMs selectable per block/policy, token-cost accounting | AIP model catalog / LLM routing |
| 36 | LLM workflow builder with typed I/O and tool classes (data/logic/action) | AIP Logic |
| 37 | Conversational agent builder: app-state variables, clarification, commands | AIP Chatbot Studio |
| 38 | Pro-code agent SDKs (Claude/OpenAI/Google ADK patterns) on the same primitives | AIP agent SDK / pro-code surface |
| 39 | Auto-exposure of ontology actions/functions/queries as agent tools | AIP tool/ontology integration |
| 40 | Permission inheritance per tool call + marking allowlists for model-visible data | AIP's core AI-governance move |
| 41 | Human-in-the-loop approval gates with adjustable confidence thresholds | AIP HITL / review flows |
| 47 | MCP servers both directions: inbound (external agents consume the ontology) and outbound (platform tools reach external AI) | Open tool-protocol posture |

**Dependencies (named):** AEGIS (RFP-08 — policy decision interface and markings; PYTHIA's model-context gate is the third gate of AEGIS's conformance suite), FATES (RFP-07 — every tool call emits lineage events; agent sessions are graph nodes), CHRONOS (RFP-03 — workflow/agent runs execute on the governed run lifecycle), MNEMOSYNE (RFP-06 — sandbox branches for simulated/staged agent actions).

---

## 2. Module Charter

### 2.1 Mission

Ground AI in the ontology: agents receive typed, permission-filtered **tools** (ontology reads + governed actions), never raw data dumps. The platform brokers models from every vendor — hosted, open-weight, customer-hosted — with transparent token-cost accounting; builders (workflow, conversational, pro-code) compose the same primitives; every action a low-confidence agent proposes is staged for a human. The permission-inherited tool gateway is the module's — and arguably the program's — critical governance spec.

### 2.2 Codename rationale — the Voyant sight/oracle naming strategy

The **Pythia** was the oracle of Delphi: the voice through which prophecy reached mortals. PYTHIA is Voyant's voice — the layer where the platform answers questions and takes actions in natural language. FATES records the thread; AEGIS shields it; PYTHIA speaks. An oracle that speaks without the shield is a liability — hence permission inheritance is P0 (§4.6).

### 2.3 Boundaries

**In scope:** model broker (selection, failover, cost accounting, redaction hooks); tool gateway with caller-permission inheritance and marking allowlists; tool auto-exposure from ontology action/function/query types; LLM workflow builder (typed I/O, data/logic/action tool classes); conversational agent builder (app-state variables, clarification, commands); pro-code agent SDKs; HITL approval gates with confidence thresholds; MCP inbound server + outbound client.

**Out of scope (see §9):** the evals engine (suites, LLM-judge, simulated-action harness — separate module, consumes PYTHIA interfaces); policy definitions (AEGIS owns them, PYTHIA enforces at the model-context gate); model training/fine-tuning; a multi-agent orchestration DSL (interop is through MCP); no-code widget builder (MNEMOSYNE-adjacent app spectrum — PYTHIA's conversational builder composes it, does not replace it).

---

## 3. Palantir Benchmark — Voyant Today

Gap semantics: **Have** = functionally equivalent in the live path; **Partial** = real code, scoped capability missing; **Missing** = no implementation.

| # | Palantir implementation | Voyant today (file:line evidence, verified 2026-12-08) | Gap |
|---|---|---|---|
| 35 | Model broker: many vendors, per-block/policy model choice, cost visibility | Real multi-provider layer: `LLMProvider` (`apps/llm_providers/models.py:15`), `LLMModel` (:91), `ActiveLLMConfig` per-purpose singleton (:159); seed of **7 providers / 17 models** (Groq 5, OpenAI 3, Anthropic 2, MiMo 1, Google 2, Mistral 2, DeepSeek 2 — `apps/llm_providers/seed.py:10-310`); failover chain over groq/openai/anthropic/mimo (`apps/intent/engine.py:78-131`, order at :98). No per-block/policy selection (purpose granularity only), no token/cost accounting. | Partial |
| 36 | LLM workflow builder: typed I/O blocks, tool classes data/logic/action | Typed, validated execution plans exist (`IntentPlan` `apps/intent/engine.py:158`, `generate_plan` :523, fail-closed validation `_validate_plan_limits` :724, `_validate_plan_security` :760, `_check_sql_injection` :814) executed by `execute_plan` (:836) with typed step handlers (:875+). No visual/declarative workflow builder, no typed I/O block composition. | Partial |
| 37 | Conversational agent builder: app-state variables, clarification, commands | Nothing. NL intent→plan exists (`classify_intent` :417, `_check_prompt_injection` :705) but there is no conversational session model, no app-state variables, no clarification loop, no command vocabulary. | Missing |
| 38 | Pro-code agent SDKs (Claude / OpenAI / Google ADK patterns) on shared primitives | Hand-written API clients in three languages (`sdk/python/voyant/client.py`, `sdk/typescript/src/index.ts`, `sdk/go/voyant.go` + modules, `sdk/README.md`) — partial, hand-maintained, no agent-tool patterns, not generated from schema. MCP tools are callable from any MCP-capable framework. | Partial |
| 39 | Auto-exposure of ontology actions/functions/queries as agent tools | Hand-written ontology tools only (`apps/mcp/tools_ontology.py`, intent handlers `_handle_ontology` `apps/intent/engine.py:1073`); 80 registered MCP tools in total (`@mcp_app.tool` across `apps/mcp/`), but nothing generates tools from action/query type definitions. | Partial |
| 40 | **Permission inheritance per tool call + marking allowlists for model-visible data** | No gateway-level caller enforcement. MCP tools accept explicit `tenant_id` parameters (`apps/mcp/tools_core.py:72,84,96` etc.); intent validation checks plan shape/SQL injection (`_validate_plan_security` :760) but not caller authority per tool; the action-executor permission hook is a stub returning True (`apps/ontology/action_executor.py:127-133`). No marking allowlist for what a model may see. | Missing |
| 41 | HITL approval gates with adjustable confidence thresholds | Real approval service: `ApprovalRequest`/`ApprovalRule` (`apps/approvals/models.py:20,136`), `ApprovalService` (`apps/approvals/services.py:22`) with `create_request`/`approve`/`reject` (:33/:110/:171), `check_auto_approve` (:233), `escalate_expired` (:295), `request_action_approval` (:379). No confidence scores, no thresholds, no staging of low-confidence agent edits for review. | Partial |
| 47 | MCP both directions: inbound server exposing the ontology; outbound client reaching external AI tool servers | Inbound is real: django-mcp transport mounted at `/mcp` (`apps/mcp/server.py:9`) serving 80 tools (`tools_core.py`, `tools_ontology.py`, `tools_catalog.py`, `tools_scrape.py`, `tools_scraper_ops.py`, `tools_scraper_templates.py`), and installable agent capabilities (`Capsule` `apps/capsules/models.py:61` — `capabilities_whitelist` :111, `resource_limits` :112, `constitution` FK :115, `registry_signature` :123; UPTP router `UPTPExecutionEngine.dispatch_execution` `apps/uptp_core/engine.py:42-53`). Outbound: no MCP client — the platform cannot consume external tool servers. | Partial |

**Totals: Have 0 · Partial 6 · Missing 2.**

---

## 4. Functional Requirements

Priority: **P0** = release blocker; **P1** = required in delivery window; **P2** = desirable. Each FR carries testable acceptance criteria (AC) exercised by §8.

### 4.1 Model broker (function 35)

**RFP-09-FR-001 — Multi-vendor broker (P0).** PYTHIA shall broker models behind one interface: hosted APIs (OpenAI, Anthropic, Google, Groq, Mistral, DeepSeek), open-weight served customer-side (vLLM/llama.cpp endpoints), and customer-hosted/private endpoints — all OpenAI-compatible or adapter-normalized. Per-vendor auth, timeouts, and failover SHALL be configuration, not code (extending the existing `LLMProvider`/failover chain, `apps/llm_providers/models.py:15`, `apps/intent/engine.py:78-131`).
*AC:* A new provider is onboarded by configuration only (no code change) and participates in failover; failover order and health-based skip are exercised by an integration harness with a scripted provider outage (all-providers-down yields `AllProvidersFailed`-class fail-closed behavior, `apps/intent/engine.py:51`).

**RFP-09-FR-002 — Per-block/policy model selection (P1).** Model choice SHALL be selectable per block (workflow step, conversational turn class, tool-LLM subcall) and constrained per policy (e.g. "actions affecting `Customer` objects must use an EU-hosted model"); `ActiveLLMConfig`-per-purpose (`apps/llm_providers/models.py:159`) SHALL generalize to per-purpose, per-tenant, per-action-type resolution with deterministic precedence.
*AC:* A policy matrix (≥12 combinations) routes to the expected model deterministically; a routing violation (block pinned to a non-EU model by policy) is refused fail-closed with an audit row.

**RFP-09-FR-003 — Token and cost accounting (P1).** Every model call SHALL record provider, model, prompt/completion tokens, latency, and computed cost at configured per-model rates; usage SHALL aggregate per tenant, per agent session, per workflow, and feed the Ops-plane metering API.
*AC:* Recorded usage reconciles with provider-reported usage within ±1% over a recorded-fixture workload; cost aggregates are queryable per tenant/session and appear in the usage export.

### 4.2 LLM workflow builder (function 36)

**RFP-09-FR-004 — Workflow builder with typed I/O and tool classes (P1).** PYTHIA shall provide a workflow builder over typed blocks: **data tools** (ontology reads, SQL/analysis), **logic tools** (branches, loops, typed transforms), **action tools** (governed action types via the AEGIS path). Block inputs/outputs SHALL be typed and schema-checked at build and at run; a workflow with type-mismatched connections SHALL not be deployable. Workflows execute on CHRONOS run lifecycle and emit FATES lineage per run.
*AC:* A workflow with a deliberate type error is rejected at save with the offending edge named; a deployed workflow executes end-to-end with per-step typed I/O validated at runtime; its lineage appears in FATES with input/output datasets and the workflow node.

### 4.3 Conversational agent builder (function 37)

**RFP-09-FR-005 — Conversational agent builder (P1).** PYTHIA shall provide a conversational agent builder: **app-state variables** (typed conversation/app state the agent reads/writes), **clarification** (agent asks when intent is ambiguous or validation fails, instead of guessing), and **commands** (explicit user commands bound to governed actions). Scoped interpretation: a conversational layer composing the existing no-code builder and intent engine — not a separate Studio product (see §10.2-1).
*AC:* A scripted ambiguity (e.g. two matching object types) triggers exactly one clarification turn and no action; app-state variables persist across turns and serialize per session; a command invocation runs the bound action through the governed path with full audit; prompt-injection attempts in conversation are rejected by the existing injection checks (`apps/intent/engine.py:705`) and audited.

### 4.4 Pro-code agent SDKs (function 38)

**RFP-09-FR-006 — Agent SDKs on shared primitives (P1).** PYTHIA shall ship agent SDKs and quickstarts for the Claude, OpenAI, and Google ADK patterns — tool schemas, permission-aware tool handlers, HITL callbacks — built on the same gateway primitives as the no-code path (generated from the OpenAPI/JSON Schemas, not hand-maintained like today's `sdk/` clients). SDK-run tool calls traverse the identical permission-inherited gateway.
*AC:* Reference agents in all three ecosystems complete an identical scripted task (read objects → propose action → HITL approve) against one deployment; their tool calls appear in the same audit/lineage streams as dashboard-driven calls; SDK artifacts are build outputs of the schema (regeneration diff is clean).

### 4.5 Tool auto-exposure (function 39)

**RFP-09-FR-007 — Auto-exposure of ontology capabilities as tools (P0).** PYTHIA shall generate MCP tools from ontology definitions: every **action type** becomes a tool with JSON Schema generated from its submission criteria and payload spec; every **query capability** (object search, property read, link traversal) becomes a typed read tool; functions get typed tool bindings. Generated tools replace hand-catalogs over time (the current 80 hand-written tools remain as legacy/ops tools, explicitly marked).
*AC:* Adding a new action type produces a working MCP tool without code changes; the generated tool's schema round-trips through a submission-criteria validation (valid payload executes, invalid payload rejected with field errors); tool discovery lists generated tools alongside marked legacy tools.

### 4.6 Permission-inherited tool gateway — CRITICAL (function 40)

**RFP-09-FR-008 — Caller-permission inheritance (P0).** Every tool call SHALL execute under the **caller's** identity, roles, and markings — enforced at the gateway, never in prompt text and never via caller-supplied `tenant_id` parameters. The gateway resolves the caller (user or agent-session principal), asks the AEGIS policy decision interface (RFP-08-FR-009) for tool × resource × action, and denies/permits accordingly; denied tools are invisible in discovery **and** denied at call time. A tool invoked by an agent SHALL never hold authority the invoking user lacks — including nested tool calls and capsule/UPTP-routed executions.
*AC (acceptance tests AT-09-1…AT-09-6):*
- **AT-09-1** A user lacking permission for action type T cannot see T's tool in discovery, and a direct call returns 403 + audit row.
- **AT-09-2** The same call by a permitted user succeeds and executes under that user's authority (audit shows the user, not the agent, as authority).
- **AT-09-3** Parameter tampering (supplying another `tenant_id`, resource ID) is ignored or rejected; data returned belongs to the caller's scope only.
- **AT-09-4** Nested calls (tool → action executor → sub-tool) carry the original caller identity; privilege escalation attempts fail and audit.
- **AT-09-5** Capsule/UPTP-routed calls (`apps/uptp_core/engine.py:42-53`) respect both the capsule's `capabilities_whitelist`/`resource_limits` (`apps/capsules/models.py:111-112`) **and** the caller's permissions — intersection, not union.
- **AT-09-6** Permission fuzzing (1k randomized principal×tool×param combinations) produces zero unauthorized successful calls; every denial has an audit row.

**RFP-09-FR-009 — Marking allowlists for model-visible data (P0).** Data returned into LLM context SHALL be filtered by marking allowlists: only data the caller is cleared for (AEGIS markings) AND explicitly allowlisted for model visibility for that agent/tool may enter a prompt or tool result; raw rows never reach a model otherwise. The model broker SHALL record the marking context of every prompt (RFP-08 policy obligations; redaction via the LLM-context gate). Exports into context follow the AEGIS export rule (RFP-08-FR-012).
*AC:*
- AC1: A tool result containing `PII`-marked fields for an uncleared caller is redacted/null before model visibility; the model's returned text cannot contain the raw values (canary-value test).
- AC2: A tool marked `llm_visibility: deny` never contributes data to any prompt (interception test at the broker).
- AC3: Every prompt record includes the computed marking set; an audit query answers "which prompts ever contained data marked X" exactly.
- AC4: Allowlist evaluation is fail-closed: policy unavailability or undeclared markings ⇒ no model visibility (NFR-002).

### 4.7 HITL (function 41)

**RFP-09-FR-010 — Confidence-gated approval (P1).** PYTHIA shall extend the approval service (`apps/approvals/services.py:22`) with agent-confidence gates: per action type, an adjustable confidence threshold; below threshold, agent edits are **staged as draft actions** (on an MNEMOSYNE sandbox branch) for human review; approve commits through the governed write path (submission criteria, markings, AEGIS); reject captures annotated feedback. Auto-approve above threshold requires policy consent and is always audited.
*AC:* A staged draft is invisible to non-reviewers and cannot execute until approved; approve executes exactly the staged payload (mutation test); reject never writes; threshold adjustments take effect on the next proposal without redeploy; every decision links to the agent session and proposal (FATES correlation ID).

### 4.8 MCP both directions (function 47)

**RFP-09-FR-011 — Inbound MCP hardening (P0).** The inbound MCP server (`/mcp`, `apps/mcp/server.py:9`) SHALL become permission-filtered: discovery and calls governed by FR-008, session identity bound to authenticated principals (no anonymous tool access), rate/size limits per session, and full lineage emission per call.
*AC:* Anonymous/unauthenticated sessions see no tools; discovery output for two different principals differs exactly by their permissions; per-session limits throttle a flood script (≥95% rejection at 10× limit) without affecting other sessions.

**RFP-09-FR-012 — Outbound MCP client (P1).** PYTHIA shall provide an outbound MCP client so platform tools/agents can consume **external** AI tool servers (customer's internal MCP servers, vendor tools): connection config, auth, tool listing, invocation — all calls executed under the caller's permissions and recorded (FATES event + audit), with allowlisted external servers only.
*AC:* An external MCP server fixture is registered (allowlist), its tools are invocable through the platform under caller permissions, and each invocation emits lineage and audit; a non-allowlisted server is refused at registration.

### 4.9 Requirements summary

| FR | Title | Priority | Depends on |
|---|---|---|---|
| RFP-09-FR-001 | Multi-vendor broker (config onboarding + failover) | P0 | existing `apps/llm_providers` |
| RFP-09-FR-002 | Per-block/policy model selection | P1 | FR-001, AEGIS FR-009 |
| RFP-09-FR-003 | Token/cost accounting | P1 | FR-001 |
| RFP-09-FR-004 | LLM workflow builder (typed I/O, tool classes) | P1 | FR-008, CHRONOS |
| RFP-09-FR-005 | Conversational agent builder (app-state/clarification/commands) | P1 | FR-008 |
| RFP-09-FR-006 | Pro-code agent SDKs (Claude/OpenAI/ADK patterns) | P1 | FR-008 |
| RFP-09-FR-007 | Tool auto-exposure from ontology types | P0 | ontology action registry |
| RFP-09-FR-008 | **Permission-inherited tool gateway** (AT-09-1…6) | P0 | AEGIS FR-009/FR-007 |
| RFP-09-FR-009 | **Marking allowlists for model-visible data** | P0 | FR-008, AEGIS markings |
| RFP-09-FR-010 | HITL confidence gates + draft staging | P1 | approvals app, MNEMOSYNE |
| RFP-09-FR-011 | Inbound MCP hardening | P0 | FR-008 |
| RFP-09-FR-012 | Outbound MCP client | P1 | FR-008 |

---

## 5. Non-Functional Requirements (ISO/IEC 25010)

| Ref | Quality characteristic (25010) | Requirement | Concrete target |
|---|---|---|---|
| RFP-09-NFR-001 | Performance efficiency | Gateway overhead | ≤ 25 ms p95 added latency per tool call (policy check + redaction), excluding model inference |
| RFP-09-NFR-002 | Security | Fail-closed authorization | Policy unavailability ⇒ deny (tools return explicit "authorization unavailable" — never best-effort allow); zero authorization in prompt text |
| RFP-09-NFR-003 | Security | Model-visibility containment | 0 raw un-cleared values observable in model inputs/outputs in the canary suite (FR-009) |
| RFP-09-NFR-004 | Reliability | Broker resilience | Provider outage failover ≤ 5 s; all-providers-down surfaces typed error, no silent degradation to a disallowed model |
| RFP-09-NFR-005 | Reliability | Accounting accuracy | Token/cost records within ±1% of provider usage (FR-003) |
| RFP-09-NFR-006 | Functional suitability | Tool coverage | ≥ 95% of action/query types auto-exposed as tools (FR-007) with schema-valid bindings |
| RFP-09-NFR-007 | Maintainability | One gateway | All tool entry points (MCP, SDKs, conversational, workflow) route through one gateway implementation (import-graph test) |
| RFP-09-NFR-008 | Portability | Provider neutrality | Any OpenAI-compatible endpoint onboards by config (FR-001); no vendor-specific code in business logic |
| RFP-09-NFR-009 | Compatibility | Legacy continuity | The existing 80 MCP tools and UPTP/capsule flows keep working during migration (contract tests) |
| RFP-09-NFR-010 | Usability | Reviewer ergonomics | A staged HITL draft is reviewable (diff + provenance + confidence) in ≤ 3 UI actions |

---

## 6. Technology Selection (ASF-first) & Exceptions

| Concern | Selection | Governance / status (verified 2026-12-08) | Rationale |
|---|---|---|---|
| Model broker (routing, failover, accounting) | Custom over OpenAI-compatible APIs | Voyant Apache-2.0 core | The broker's value is Voyant-specific: policy-driven selection (FR-002) + AEGIS marking context (FR-009) + accounting (FR-003). No ASF project provides LLM gateway semantics. |
| Inference optimization for customer-hosted open-weight models | **Apache TVM** (optional profile) | ASF top-level; active — v0.26.0 released 2026-08-11 | ASF-standard ML compiler for optimizing customer-hosted inference; optional, never required. |
| Tool protocol (in + out) | **MCP** — Exception | Open spec under the **Agentic AI Foundation (AAIF)**, a directed fund of the Linux Foundation (donated 2025-12-09 by Anthropic; co-founded with Block/OpenAI) — non-ASF | See E-09-1. |
| LLM serving (open-weight) | **vLLM / llama.cpp** — Exception | vLLM: community/UC-Berkeley-led; llama.cpp: GGML org — non-ASF | See E-09-2. |
| Tokenization / model runtimes | **HuggingFace transformers** — Exception | HuggingFace-led, Apache-2.0 — non-ASF | See E-09-2. |
| Agent SDK patterns (Claude / OpenAI / Google ADK) | Vendor SDKs as **clients**, generated Voyant SDKs as the governed surface | Vendor-led — non-ASF, but consumed as interop, not depended on for governance | Governance lives in the gateway (FR-008); vendor SDKs are interchangeable clients. |

### Exceptions — why no ASF option qualifies

**E-09-1 — MCP (Agentic AI Foundation / Linux Foundation, not ASF).** MCP is the emerging neutral tool-calling standard — since 2025-12-09 it is foundation-governed (AAIF, Linux Foundation), co-founded by Anthropic, Block, OpenAI with Google/Microsoft/AWS support. **No ASF project provides an agent tool-calling protocol** (NiFi/Kafka/Flink address data movement, not model tool invocation). Interoperating with the standard — in both directions (FR-011/FR-012) — is strictly better than inventing a Voyant-only protocol, and it is the vehicle for "external agents consume the ontology" and "platform reaches external AI". Justification standard met: no ASF option exists; the open spec is neutral-governed and vendor-survivable.

**E-09-2 — LLM serving and tokenization (vLLM, llama.cpp, HuggingFace transformers).** There is **no ASF project for LLM inference serving or tokenizer/model-hub tooling** — the ASF has no generative-model runtime at any maturity (TVM optimizes compiled inference but does not serve LLM APIs or tokenize). vLLM (open-weight serving, PagedAttention), llama.cpp (CPU/edge GGUF serving), and HuggingFace transformers (tokenization, model loading) are the de-facto standards for the customer-hosted leg of FR-001. Apache TVM is retained as the ASF option where compilation-level optimization is needed. Justification standard met: the category has no ASF entrant; these are the fastest/best options, each optional and behind the broker abstraction (NFR-008) so no lock-in results.

**E-09-3 — Vendor agent SDKs (Claude, OpenAI, Google ADK).** Consumed as client interop patterns for pro-code users (FR-006), not as platform dependencies: all governance is enforced in the gateway, so a vendor SDK swap cannot weaken security. No ASF equivalent exists (agent frameworks are vendor/community-led); because the dependency surface is the customer's, not Voyant's, this is an interop exception, not a platform exception.

**Deliberate non-selection:** a multi-agent orchestration framework (LangGraph/CrewAI-class) — consistent with the master plan §3.6: interop happens **through MCP**, and the moat is grounded tools + governance, not another agent DSL.

---

## 7. Deliverables & Milestones

Estimates in engineer-weeks (ew). Dependencies named.

| Deliverable | Content | Deps | ew | Milestone |
|---|---|---|---|---|
| D-09.1 | Model broker: provider abstraction, config onboarding, failover, health (FR-001) | existing `apps/llm_providers` | 8 | M3 |
| D-09.2 | Per-block/policy model selection + routing policy enforcement (FR-002) | D-09.1; AEGIS policy interface | 6 | M3 |
| D-09.3 | Token/cost accounting + metering export (FR-003) | D-09.1 | 6 | M3 |
| D-09.4 | Tool auto-exposure generator: action/query types → MCP tools + JSON Schema (FR-007) | ontology action registry; FATES emitters | 14 | M3 |
| D-09.5 | **Permission-inherited tool gateway** + discovery filtering + AT-09-1…6 (FR-008) | **AEGIS RFP-08** D-08.4/D-08.7 | 14 | M3 |
| D-09.6 | **Marking allowlists for model-visible data** + broker marking context + canary suite (FR-009) | D-09.5; AEGIS markings | 10 | M3 |
| D-09.7 | LLM workflow builder (typed I/O, tool classes) on CHRONOS (FR-004) | D-09.5 | 10 | M3 |
| D-09.8 | Conversational agent builder (app-state, clarification, commands) (FR-005) | D-09.5, D-09.7 | 12 | M3 |
| D-09.9 | Pro-code agent SDKs (Claude/OpenAI/ADK) generated from schema (FR-006) | D-09.5 | 8 | M3 |
| D-09.10 | HITL confidence gates + draft staging on sandbox branches (FR-010) | approvals app; MNEMOSYNE branches | 8 | M3 |
| D-09.11 | MCP inbound hardening + outbound client (FR-011, FR-012) | D-09.5 | 10 | M3 |
| — | Fuzzing/adversarial suite, contract tests, docs, contingency (~15%) | all | 12 | M3 |

**Total: ≈ 118 engineer-weeks.** The master plan budgets 78 ew for M3 (agent platform **including** the evals engine, which is out of this RFP's scope) and excludes the conversational builder and outbound MCP client scoped here; the net difference is reconciled in the M3 planning review — flagged in §10.2-3. Scope-cut order if needed: D-09.8 (conversational builder) → D-09.9 SDK breadth (ship Python first) → D-09.2 (keep purpose-level routing) — never D-09.5/D-09.6 (P0 governance).

**Estimate basis:** each deliverable is sized as design + implementation + unit/integration/adversarial tests + docs for one experienced engineer; contingency ≈15% covers gateway/AEGIS contract variance and provider-fixture work. Estimates are labeled planning numbers, not measurements.

### 7.1 Milestone gates (exit criteria per phase)

| Gate | Exit criteria (all must hold) |
|---|---|
| M3 entry | AEGIS policy decision interface (RFP-08 D-08.4) available; FATES emitter SDK available — the gateway is not built against stubs |
| M3 exit | FR-001…FR-012 accepted; AT-09-1…AT-09-6 green and blocking in CI; canary marking suite zero-leak; permission fuzz (1k combos) zero unauthorized calls; three-builder E2E (§8.3) green |
| GA (module) | Traceability matrix (§8.6) complete; NFR-001/004/005 measured on reference hardware; legacy tenant-id MCP parameter path removed after cutover window |

---

## 8. Acceptance Test Plan (ISO/IEC 29119-flavored)

**Levels (29119-4):** unit → integration → system → acceptance. The gateway suite (FR-008/FR-009) is a **blocking** CI gate — the AI-governance claims of the platform are only as good as these tests.

### 8.1 Unit tests
Schema generation from submission criteria (property/type fidelity), tool-discovery filtering predicates, confidence-threshold comparison semantics, marking-allowlist evaluation, token/cost arithmetic (rate cards, rounding), clarification state machine.

### 8.2 Integration tests
- **IT-09-1 AT-09-1…AT-09-6** (FR-008 acceptance tests above) run as an executable suite against a running deployment.
- **IT-09-2 Canary marking suite** (FR-009): canary values seeded into `PII`/compartment-marked fields; assert their absence from every model input/output across tools, workflow, conversational paths.
- **IT-09-3 Auto-exposure round-trip:** new action type → generated tool → valid payload executes through the governed write path → invalid payload rejected (FR-007).
- **IT-09-4 Broker failover + accounting:** scripted provider outage (NFR-004) and ±1% usage reconciliation (NFR-005) with recorded provider fixtures.
- **IT-09-5 HITL staging:** draft invisibility, approve-exacts-payload mutation test, reject-no-write (FR-010).
- **IT-09-6 MCP bidirectional:** anonymous-session discovery filtering (FR-011); allowlisted external server invocation with lineage+audit (FR-012).

### 8.3 System tests
Three-builder E2E on one deployment: a workflow (FR-004), a conversational agent (FR-005), and a Claude-pattern SDK agent (FR-006) each perform the same governed task (read objects → propose action → HITL approve → executed action). Assert: identical policy outcomes across builders; one lineage chain (agent session → tool calls → action) in FATES; audit completeness; cost recorded per session.

### 8.4 Adversarial tests
Prompt-injection through tool results and conversation (expect detection + audit, `apps/intent/engine.py:705` parity); privilege escalation via nested tool calls (AT-09-4); `tenant_id`/parameter tampering (AT-09-3); capsule whitelist/resource-limit escapes (AT-09-5); discovery probing to infer hidden tool names (expect no existence leak); policy-service outage (NFR-002 fail-closed); fuzzing (AT-09-6) on every PR.

### 8.5 Performance tests
Gateway overhead (NFR-001) with/without redaction; discovery latency with 500+ generated tools; broker failover timing (NFR-004).

### 8.6 Traceability
FR→test matrix enforced by CI (29119-1); P0 FRs (001, 007, 008, 009, 011) each map to ≥1 adversarial test and are release-blocking.

| FR | Priority | Test IDs |
|---|---|---|
| RFP-09-FR-001 | P0 | IT-09-4 (failover + outage), UT-broker-config |
| RFP-09-FR-002 | P1 | IT-09-7 (routing matrix, ≥12 combinations + violation refusal) |
| RFP-09-FR-003 | P1 | IT-09-4 (±1% reconciliation) |
| RFP-09-FR-004 | P1 | IT-09-8 (type-error rejection + typed runtime + lineage) |
| RFP-09-FR-005 | P1 | IT-09-9 (clarification exactly-once, state persistence, command audit), ADV-09-injection |
| RFP-09-FR-006 | P1 | ST-09-3builders (§8.3), IT-09-10 (SDK regeneration diff clean) |
| RFP-09-FR-007 | P0 | IT-09-3 |
| RFP-09-FR-008 | P0 | **AT-09-1…AT-09-6** (IT-09-1), ADV-09-fuzz (every PR) |
| RFP-09-FR-009 | P0 | IT-09-2 (canary suite), ADV-09-fuzz |
| RFP-09-FR-010 | P1 | IT-09-5 |
| RFP-09-FR-011 | P0 | IT-09-6 (discovery filtering + limits), ADV-09-discovery-probe |
| RFP-09-FR-012 | P1 | IT-09-6 (external server + lineage/audit) |

---

## 9. Out of Scope (explicit)

- The **evals engine** (suites, LLM-judge, simulated-action harness, experiment grid) — separate module; PYTHIA provides interfaces (tool calls, sessions, staging) it consumes.
- Policy definition and markings model (AEGIS RFP-08) — PYTHIA enforces at the model-context gate only.
- Model training, fine-tuning, RLHF; proprietary model hosting.
- Multi-agent orchestration DSLs (interop via MCP; see §6 deliberate non-selection).
- No-code widget builder UI (app spectrum, master plan §3.7) — the conversational builder (FR-005) composes existing builders.
- Prompt-engineering services and content-generation features (summarization quality etc.) — agent behavior quality is the evals module's scope.
- Marketplace/distribution of agent capsules (capsule mechanics exist (`apps/capsules/`); distribution commerce is out).

---

## 10. Appendix

### 10.1 Interfaces

**Consumed:** AEGIS policy decision interface + markings + export rule (RFP-08-FR-009/001/012) for the gateway and model-context gate; FATES lineage emitter SDK (agent-session events per tool call, FR correlation IDs); CHRONOS run lifecycle (workflow/agent runs); MNEMOSYNE sandbox branches (draft staging); existing engines folded in — intent engine (`apps/intent/engine.py`), MCP tools (`apps/mcp/`), approvals (`apps/approvals/`), capsules/UPTP (`apps/capsules/`, `apps/uptp_core/`), LLM providers (`apps/llm_providers/`).

**Provided:** model broker API (complete/structured/stream, with policy routing + accounting); tool gateway (discovery + invoke, caller-identity-preserving); generated MCP tools (auto-exposure); workflow/conversational builder runtimes; HITL staging/review API; outbound MCP client; usage/cost export (Ops-plane metering). **Consumers:** evals module (separate RFP), app spectrum write-back buttons, external agents (inbound MCP), platform agents (outbound MCP).

**Migration notes:** (a) the 80 hand-written MCP tools are re-classified as legacy/ops tools; tenant-id parameters become server-derived (breaking change gated behind the gateway rollout, NFR-009 contract tests keep old clients green until cutover); (b) `default_permission_check` (`apps/ontology/action_executor.py:127-133`) is replaced by the gateway's authority propagation — action executor receives the caller principal, never an ambient True; (c) hand-maintained `sdk/` clients are superseded by generated SDKs (D-09.9) after parity.

### 10.2 Open questions / unverifiable at publication

1. **Conversational builder vs master plan de-scope.** The master plan §3.6 lists "a Chatbot-Studio clone" under *We will NOT build*; this RFP's function 37 is scoped (per program direction) as the **conversational layer** over the no-code builder + intent engine (app-state variables, clarification, commands) — not a standalone Studio product. Confirm this interpretation at the M3 review; if the broader reading wins, re-estimate D-09.8 (+10–20 ew).
2. **AIP internals.** Palantir's marking-allowlist mechanics for model visibility and confidence-threshold semantics are not publicly documented; FR-009/FR-010 are scoped from observed AIP behavior and documentation — **unverifiable claim flagged**. The allowlist+canary design is a Voyant design decision validated by tests, not a reproduction of a published spec.
3. **Estimate reconciliation.** This RFP ≈118 ew vs master plan M3's 78 ew (which includes the evals engine and excludes D-09.8/D-09.11-outbound); reconcile scope/estimates in M3 planning before staffing.
4. **Outbound MCP trust model.** Allowlist governance for external tool servers (who approves registration, per-tenant vs global allowlist) needs an ADR before D-09.11.
5. Token-cost rate cards and billing posture (pass-through per master plan §3.6 — "no model markup") require pricing sign-off; FR-003 measures, it does not bill.

### 10.3 Naming map

| Codename | RFP | Role | Master plan section |
|---|---|---|---|
| PYTHIA | RFP-09 | Agent platform | §3.6 |
| AEGIS | RFP-08 | Policy decision interface, markings (gateway authority) | §3.5 |
| FATES | RFP-07 | Lineage for tool calls and agent sessions | §3.4 |
| CHRONOS | RFP-03 | Run lifecycle for workflows/agents | §3.3 |
| MNEMOSYNE | RFP-06 | Sandbox branches for staged HITL actions | §3.3 |

### 10.4 Glossary

| Term | Meaning in this RFP |
|---|---|
| Tool gateway | The single choke point through which every tool call (MCP, SDK, conversational, workflow) is authorized, redacted, and recorded |
| Permission inheritance | A tool call executes under the caller's identity/roles/markings — never the agent's ambient authority |
| Marking allowlist | Policy restricting which marked data may be visible to a model, on top of the caller's clearance |
| Canary test | Seeded unique values in marked fields used to prove their absence from model inputs/outputs |
| Auto-exposure | Generation of MCP tools (with JSON Schema) from ontology action/query type definitions |
| Tool classes | Data tools (reads), logic tools (control flow/transforms), action tools (governed writes) |
| HITL staging | Low-confidence agent proposals saved as draft actions for human review before the governed write path |
| Confidence threshold | Per-action-type cutoff below which agent proposals require human approval |
| MCP | Model Context Protocol — open tool-calling spec, Agentic AI Foundation (Linux Foundation) since 2025-12-09 |
| Legacy tools | The 80 hand-written MCP tools retained as ops/legacy while auto-exposure becomes primary |
