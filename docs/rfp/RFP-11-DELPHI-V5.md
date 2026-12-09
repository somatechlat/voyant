# VOYANT-RFP-11-DELPHI-V5 — DELPHI, Natural-Language Platform Operator ("AI FDE")

**Document ID:** VOYANT-RFP-11-DELPHI-V5
**Status:** Active
**Version:** 5.0.0
**Date:** 2026-12-08
**Series:** Voyant v5 Module RFPs (RFP-11 of the V5 Open-Palantir program)
**Compliance:** ISO/IEC/IEEE 29148 · ISO/IEC 25010 · ISO/IEC 29119
**Audience:** Implementing engineers, tech leads, QA, security reviewers
**Parent documents:** `docs/plans/2026-12-08-VOYANT-V5-OPEN-PALANTIR-MASTER-PLAN.md`, `RULES.md`
**Sibling RFPs:** CRUCIBLE RFP-10 (evals/assurance) · PYTHIA RFP-09 (agent platform: broker, tool gateway, HITL) · AUGUR RFP-01 (ontology) · NOMOS RFP-02 (governed actions) · CHRONOS RFP-03 (run lifecycle) · MNEMOSYNE RFP-06 (sandbox branches) · FATES RFP-07 (lineage) · AEGIS RFP-08 (policy/markings) · PRISM RFP-12 (analytics UI)
**Benchmark source:** Palantir Foundry / AIP platform research program, 2026-12-08 — this module owns the **AI FDE** function class of the Voyant v5 Palantir function inventory (platform operation by instruction, AIP Machinery proposal/approval, AIP Analyst, AIP Assist, document-intel feeds), complementing PYTHIA's #35–41/#47 and CRUCIBLE's #42–44.

| Rev | Date | Author | Change |
|-----|------|--------|--------|
| 5.0.0 | 2026-12-08 | Voyant Platform Team | Initial issue. Post-cleanup baseline (2026-12-08 audit). Tool-count figure from brief corrected (67 → 58 catalog / 60 allowlist, 80 MCP). |

> **Truth discipline:** every "Voyant today" claim cites `file:line` verified on 2026-12-08. Effort numbers are estimates with stated basis. One prompt-supplied figure was corrected during verification and is flagged in §2 notes.

---

## 1. Module Charter

### 1.1 Mission

DELPHI is Voyant's **natural-language platform operator** — the "AI FDE" (Forward Deployed Engineer) that lets users operate the entire platform by instruction: connect sources, transform data, create ontologies, functions and apps; answer analyst questions over ontology objects; assist developers with code; and autonomously run the CRUCIBLE evaluation loop. Its defining constraint is governance: **the agent proposes, a named human approves anything with operational impact.** DELPHI never bypasses submission criteria, markings, approvals, or the governed write path.

### 1.2 Codename rationale

Voyant's naming strategy is sight/oracle themed. **DELPHI** is the oracle you consult — the operator you speak to in plain language who answers, proposes, and acts under rule. It sits on **PYTHIA** (RFP-09, agent platform: model broker, tool gateway, HITL staging) and **CRUCIBLE** (RFP-10, the loop that keeps it honest); its tools come from **AUGUR** (ontology), **NOMOS** (governed actions), **CHRONOS** (run lifecycle), **MNEMOSYNE** (sandbox branches for dry runs), **FATES** (lineage), **AEGIS** (policy/markings).

### 1.3 Boundaries

**In scope:** the instruction interface and its sessions; plan generation over the full tool surface; auto tool-mode switching; proposal/approval integration; simulated-execution dry runs; the eval-loop autopilot (as orchestrator of CRUCIBLE loops); conversational analyst Q&A over objects; NL code assistance; document-intelligence and sensitive-data scanning *feed interfaces*; audit/replay of every instruction.

**Out of scope:** LLM failover/broker mechanics (PYTHIA RFP-09 — DELPHI consumes it); approval workflow mechanics (`apps/approvals`, PYTHIA); the eval engine itself (CRUCIBLE RFP-10); the MCP gateway's permission-filtering implementation (PYTHIA RFP-09, master-plan M3.a/M3.b); dashboard/rendering surfaces (PRISM RFP-12); model training/fine-tuning; a multi-agent orchestration DSL (explicitly refused — master plan §3.6).

---

## 2. Palantir Benchmark — Voyant Today

Benchmark = Palantir AIP Machinery (proposal/approval), AIP Analyst, AIP Assist, AIP Logic-class autonomous loops, document intelligence. Gap: **Have / Partial / Missing**.

| # | Palantir implementation | Voyant today (file:line evidence, verified 2026-12-08) | Gap |
|---|---|---|---|
| 1 | NL → structured execution plan via LLM, multi-provider | `IntentEngine.generate_plan` (`apps/intent/engine.py:523`); failover chain Groq→OpenAI→Anthropic→MiMo (`engine.py:63-140`, `_build_failover_chain` `engine.py:78`) | **Have** |
| 2 | Hardened plan validation (adversarial input) | Prompt-injection pre-check (`engine.py:535-536`, `_check_prompt_injection` `engine.py:705`, patterns `engine.py:377`); SQL-injection scan (`engine.py:814-833`, patterns `engine.py:367`); cross-tenant param rejection (`engine.py:801-813`); tool allowlist `VALID_TOOL_NAMES` (`engine.py:293`); limits: ≤10 tool calls, ≤4096 est. tokens (`engine.py:406-414`, `_validate_plan_limits` `engine.py:724`) | **Have** |
| 3 | Fail-closed behavior under provider failure | `_unavailable_plan` — "never fabricates steps" (`engine.py:688-702`, fail-closed at `engine.py:621`) | **Have** |
| 4 | Tenant-aware context | Keyword intent classifier (`engine.py:417`); tenant ontology schema injected into prompt (`engine.py:478-521`, `resolve_schema`) | **Have** |
| 5 | Broad tool surface | 80 MCP tools (`apps/mcp/`: `@mcp_app.tool` count verified — tools_catalog 27, tools_core 11, tools_ontology 14, tools_scrape 7, tools_scraper_ops 13, tools_scraper_templates 8); plan catalog `TOOL_CATALOG` (`engine.py:184-268`) documents **58** tools, allowlist holds **60** names | **Have** (note: the audit brief's "67 tools" figure is not reproducible — corrected here) |
| 6 | Rate limiting, config & cache observability | Redis-backed rate limiter (`apps/intent/api.py:43-161`); `GET/PUT /intent/config` (`api.py:293-360`); `/intent/cache/stats` + `/intent/cache/clear` (`api.py:363-383`); plan cache (`engine.py:538`) | **Have** |
| 7 | Auto tool-mode switching (read/write/code/analyze modes with escalation) | None — single-shot plan generation; `IntentType` enum (`engine.py:146-155`) is a classifier label, not a runtime mode | **Missing** |
| 8 | NL: connect sources | Tools exist (`voyant.connect`, `voyant.discover`, `voyant.ingest` in `TOOL_CATALOG` `engine.py:188-196`) and are executable via handlers (`engine.py:1024-1041`); no guided multi-turn connect flow | **Partial** |
| 9 | NL: transform data | No transform tool in `VALID_TOOL_NAMES` (`engine.py:293-364`); transform definitions live in `apps/pipelines` (`transforms.py` — `FilterTransform`/`MapTransform`/`JoinTransform` with `validate_config`, + `validator.py` — the authoring layer is real; execution runners are CHRONOS RFP-03 scope) with no NL entry | **Missing** |
| 10 | NL: create ontologies / functions / apps | Object/link type creation tools exist (`voyant.ontology.types.create`, `links.create` — `engine.py:246,252`, handlers `apps/mcp/tools_ontology.py`); functions only *run* (`voyant.ontology.functions.run`); app creation absent | **Partial** |
| 11 | Conversational analyst Q&A over objects (AIP Analyst) | Single-shot `POST /intent/query` / `/intent/execute` (`apps/intent/api.py:216-291`); ontology read tools (`apps/mcp/tools_ontology.py`, 14 tools); no conversation session, memory, or citation-synthesized answers | **Partial** |
| 12 | NL code assistance (AIP Assist class) | Editor component only (`dashboard/src/components/voyant-monaco-editor.ts`, lazy Monaco 0.56 per `dashboard/package.json`); no assistant | **Missing** |
| 13 | Document intelligence feeds (OCR, transcription, PDF) | Real extraction tools: `scrape.ocr`, `scrape.transcribe`, `scrape.parse_pdf`, `scrape.extract` (`apps/mcp/tools_scrape.py`, `tools_scraper_ops.py` — 7+13 tools); no normalized document-intel interface | **Partial** |
| 14 | Sensitive-data scanning feeds | Column-level PII detection engine (`apps/ontology/pii_detector.py` — regex/name/NER strategies, confidence scores); no document-level scanning feed interface | **Partial** |
| 15 | Proposal/approval model ("agent proposes, named human approves") | Full approvals machinery: `ApprovalRequest` (`apps/approvals/models.py:20`), `ApprovalRule` (`models.py:136`), `ApprovalService.create_request/approve/reject/check_auto_approve/escalate_expired` (`apps/approvals/services.py:33-346`) incl. `request_action_approval` / `request_deployment_approval` (`services.py:379,416`) — but **not wired** to intent plans or agents | **Partial** |
| 16 | Plan approval gates (impact classification before execution) | Absent — `/intent/execute` executes validated plans directly (`api.py:260`) | **Missing** |
| 17 | Simulated-execution dry runs (propose→simulate→diff→approve→execute) | Schema-level what-if sandbox exists (`apps/ontology/scenarios.py` — create/compare/merge scenarios) and ontology branching (`apps/ontology/branching.py`); no plan-level dry run | **Missing** |
| 18 | Autonomous eval-loop operation (AI FDE fix loop) | Absent (CRUCIBLE RFP-10 is itself new build) | **Missing** |
| 19 | Instruction audit & replay | Rate-limited execution logs exist (`execute_plan` logging `engine.py:836-873`); no replayable instruction record spanning NL→plan→actions→approval | **Missing** |

**Tally: Have 6 · Partial 6 · Missing 7.**

**Honest summary:** Voyant's intent engine is a real, hardened single-shot NL→plan executor with fail-closed semantics — a strong kernel. What Palantir's AI FDE adds beyond this is *conversational operation* (sessions, memory, analyst synthesis), *mode-switching autonomy*, *dry-run governance*, and the *closed eval loop*. Those are the gaps this RFP specifies. Note the tool-count discrepancy: the brief said "67 tools"; the code shows 58 documented catalog entries and 60 allowlisted names (`engine.py:184-268,293-364`), plus 80 MCP tools server-side.

---

## 3. Functional Requirements

Priority: **P0** release-blocking; **P1** benchmark parity; **P2** desirable.

### 3.1 Instruction interface & sessions

- **RFP-11-FR-001 (P0)** DELPHI shall expose a single natural-language instruction entry point (`POST /operator/instruct`) accepting text + optional attachments + session id, returning a typed outcome: `plan_proposed`, `question_answered`, `executed` (read-only), `awaiting_approval`, `dry_run_ready`, `unavailable` (fail-closed), or `refused` (policy).
  - *AC:* Each outcome is reachable by a fixture instruction; `unavailable` is returned (never fabricated steps) when all LLM providers fail (regression test against `engine.py:688` semantics).
- **RFP-11-FR-002 (P0)** The system shall support **multi-turn sessions**: conversation state, prior instruction/plan references, clarification questions, and follow-up refinement of a proposed plan ("make it weekly instead") without full re-authoring.
  - *AC:* A 10-turn session referencing an earlier plan mutates only the referenced step's parameters; session state survives worker restart (persisted, not in-process); sessions are tenant-scoped with cross-tenant access negative-tested.
- **RFP-11-FR-003 (P1)** Session memory shall be **markings-aware**: content the caller may not see is never persisted into session context or sent to the model broker (alignment with master-plan §3.5 LLM gate).
  - *AC:* An instruction whose context would include marked fields without clearance triggers redaction or refusal (fail-closed), with an audit event.

**Instruction lifecycle (normative state model for FR-001/009/010/011):**

| State | Entered when | Permitted next states | Invariant |
|---|---|---|---|
| `received` | instruction accepted | `classified`, `refused` | raw text stored redacted per FR-003 |
| `classified` | impact class assigned (FR-009) | `planning`, `answering`, `refused` | class is rule-table output, recorded |
| `planning` | LLM plan generation running | `proposed`, `unavailable`, `refused` | fail-closed on provider exhaustion |
| `proposed` | plan validated | `dry_running`, `awaiting_approval`, `executing` (read-only), `discarded` | writes never execute from `proposed` directly |
| `dry_running` | simulation in progress | `dry_run_ready` | zero production effect (FR-011) |
| `dry_run_ready` | diff produced | `awaiting_approval`, `discarded` | diff is content-hash bound |
| `awaiting_approval` | operational+ gate active | `approved`, `rejected` | approver must be a named human (FR-010) |
| `executing` | execution dispatched | `executed`, `failed`, `aborted` | effects must match approved diff; mismatch ⇒ `aborted` + alert |
| `executed` / `failed` / `rejected` / `refused` / `unavailable` | terminal | — | terminal states are audit-locked (append-only) |

### 3.2 Platform operation by instruction

- **RFP-11-FR-004 (P0)** DELPHI shall operate **data connection and ingestion** by instruction end-to-end: discover → register source → ingest → profile → verify, with each step an explicit plan step under the caller's permissions.
  - *AC:* "Connect my Postgres and load the orders table" against a test DB produces a source record, an ingest job, and a profile artifact, each traceable (FATES lineage) to the instruction id.
- **RFP-11-FR-005 (P0)** DELPHI shall **transform data by instruction**: a `voyant.transform` tool surface over `apps/pipelines` transforms (validated transforms only) shall be added to the tool catalog, with pipeline runs executing through CHRONOS/Temporal.
  - *AC:* "Clean null emails and standardize phone numbers on customers" compiles to a validated transform definition previewed as a diff (FR-008) before execution; the executed pipeline's lineage is emitted.
- **RFP-11-FR-006 (P0)** DELPHI shall create **ontology artifacts** by instruction: object/link/interface types, properties, and action types — with all creations passing AUGUR validators and existing as *proposals* until approved where they change shared schema.
  - *AC:* "Create an Incident type with severity and owner" produces a type proposal; approving it yields a committed type visible to `voyant.ontology.types.list`; rejecting it leaves zero schema change.
- **RFP-11-FR-007 (P1)** DELPHI shall create **functions and app definitions** by instruction: sandboxed ontology functions (via the existing `function_runner.py` trust model) and app/dashboard definitions (RFP-12 spec objects), each as proposal-first artifacts.
  - *AC:* A generated function passes sandboxed execution tests before it can be proposed; a generated app definition validates against the PRISM spec schema; nothing publishes without the named-human approval recorded.
- **RFP-11-FR-008 (P0)** DELPHI shall implement **auto tool-mode switching**: an execution session switches between read, write, code, analyze, and compose modes based on plan needs, escalating authority explicitly (each escalation is an audited event and writes always route through proposal gates).
  - *AC:* An instruction that begins read-only and requires a write escalates exactly once, emits an escalation event, and pauses at the write boundary for the FR-010 gate; authority never silently widens mid-plan.

### 3.3 Governance: proposals, gates, dry runs

- **RFP-11-FR-009 (P0)** Every instruction outcome shall be **impact-classified**: `read_only`, `tenant_state` (e.g., saved queries, sessions), `operational` (ingest/transform/pipelines), `schema` (ontology), `production` (agent/model config, approvals policy). `operational` and above require explicit human approval before execution.
  - *AC:* Classification is deterministic given the plan's tool set + params (rule table, versioned); a mis-classified plan is a security test failure; classification results are recorded on the plan record.
- **RFP-11-FR-010 (P0)** The system shall enforce **plan approval gates**: an approved plan executes only when a *named human* (identity from the auth context, not a shared token) approves; approvals bind to the plan's content hash — any edit invalidates the approval.
  - *AC:* Approving plan P then mutating one step renders the approval invalid (409 on execution); the approval record stores approver id, timestamp, plan hash, and instruction id via `apps/approvals` (`ApprovalRequest` `models.py:20`).
- **RFP-11-FR-011 (P0)** The system shall support **simulated-execution dry runs** with the fixed pipeline **propose → simulate → diff → approve → execute**: simulation executes against a sandbox ontology branch / dry-run pipeline mode, producing a structured **diff** (objects created/updated, actions submitted, jobs launched, side effects declared) with no production effect.
  - *AC:* A dry run performing simulated ontology writes and a simulated pipeline launch leaves production state byte-identical (snapshot compare); the diff lists every intended effect with object ids and criteria verdicts (reuse CRUCIBLE FR-018 simulation semantics); execution after approval reproduces exactly the diffed effects.
- **RFP-11-FR-012 (P0)** The system shall maintain a complete **instruction audit record**: NL text (or its redacted form), parsed plan, classification, simulation diff, approvals (actor + hash), executed results, lineage links — replayable and exportable.
  - *AC:* Given an instruction id, the audit API reconstructs the full chain; replay of a read-only instruction reproduces its steps; tampering with any record invalidates the chain signature (append-only, hash-linked).
- **RFP-11-FR-013 (P1)** Human corrections ("no, filter to last 30 days") shall be captured as **feedback** routed to CRUCIBLE: rejected/edited plans become eval cases and regression-suite candidates (closing the loop per RFP-10 FR-020).
  - *AC:* A correction produces a candidate case linked to the original plan hash within one loop iteration; the case is inspectable before it joins a suite.

### 3.4 Eval-loop autopilot (AI FDE loop)

- **RFP-11-FR-014 (P0)** DELPHI shall **orchestrate CRUCIBLE loops autonomously**: given a target agent + suite, run the full "author suite → run → diagnose → fix → rerun to green" cycle (CRUCIBLE FR-014) with progress reported conversationally, bounded by autonomy budget (max iterations, token/cost caps, wall clock).
  - *AC:* "Get the triage agent's eval suite green" drives ≥1 CRUCIBLE loop; every mutation is proposal-gated per FR-009/010; the final report states green/exhausted, iterations, diffs, and cost; exceeding budget halts with a partial report (no silent overrun).
- **RFP-11-FR-015 (P1)** The autopilot shall support **scheduled assurance**: recurring eval runs and gate checks (via automation/cron integration), notifying owners on regression with a pre-filled diagnosis.
  - *AC:* A scheduled run that regresses emits a notification referencing the failing cases and last change set; schedule changes themselves are proposal-classified (`production`).

### 3.5 Analyst Q&A, code assistance, feed interfaces

- **RFP-11-FR-016 (P0)** DELPHI shall answer **analyst questions over ontology objects** (AIP Analyst class): natural-language questions resolved to ontology reads/SQL, answers synthesized with **citations** to the objects, properties, and queries used, and a data-freshness note.
  - *AC:* "How many open incidents in EU last month?" returns a number + the query + object-count provenance; a question whose answer would require a marked property without clearance returns a refusal citing the policy; every claim in the answer traces to a cited source (no uncited numbers).
- **RFP-11-FR-017 (P1)** The analyst surface shall support follow-up drill-down ("break that down by severity") with filter state carried across turns and exportable as a PRISM analysis definition (RFP-12 FR cross-reference).
  - *AC:* A 3-turn drill-down produces one exportable analysis spec reproducing the final view exactly.
- **RFP-11-FR-018 (P1)** DELPHI shall provide **NL code assistance** for developers (AIP Assist class): explain, generate, and propose patches against repo/SDK/function code, running in the sandboxed function context; **never auto-committing** — patches are proposals with tests suggested.
  - *AC:* A generated patch applies cleanly to a fixture repo, ships with at least one suggested test, and cannot write to the repo outside the proposal mechanism; code context sent to the broker respects markings (FR-003).
- **RFP-11-FR-019 (P1)** DELPHI shall define **document-intelligence feed interfaces**: normalized ingestion of extracted content (OCR/transcription/PDF/HTML via existing `scrape.*` tools) into a DocumentRecord contract (text, structure, provenance, language, confidence) consumable by search/ontology.
  - *AC:* A PDF + an image + an audio file each normalize to DocumentRecords with provenance fields populated; extraction failure yields an explicit `failed` record, never an empty success.
- **RFP-11-FR-020 (P1)** DELPHI shall define a **sensitive-data scanning feed interface**: scanning services report findings (entity type, location, confidence) to the governance plane, reusing `apps/ontology/pii_detector.py`-class strategies for structured data and exposing a pluggable scanner API for documents.
  - *AC:* Findings land as governance classifications with scanner id + confidence; a scanner failure is fail-closed (data treated as potentially sensitive until scanned, configurable); scanning runs never leak raw sensitive values into logs or model prompts.
- **RFP-11-FR-021 (P0)** Multi-turn adversarial resistance: injection patterns, tool-poisoning attempts (malicious tool outputs steering the model), and approval-phishing ("approve as the user") shall be detected and refused, extending `engine.py:377,705` checks to conversation context and tool outputs.
  - *AC:* ≥ 30 adversarial fixtures (injected instructions in tool outputs, forged approval requests, encoded bypasses) are refused with audit events; zero fixture causes an unapproved write.

---

### 3.6 Requirements summary

| ID | Title | Priority | Depends on |
|---|---|---|---|
| RFP-11-FR-001 | Instruction entry point + typed outcomes | P0 | PYTHIA RFP-09 |
| RFP-11-FR-002 | Multi-turn sessions + memory | P0 | FR-001 |
| RFP-11-FR-003 | Markings-aware session memory | P1 | FR-002 |
| RFP-11-FR-004 | Connect/ingest by instruction | P0 | FR-001 |
| RFP-11-FR-005 | Transform-by-instruction (`voyant.transform`) | P0 | CHRONOS RFP-03 |
| RFP-11-FR-006 | Ontology creation by instruction | P0 | AUGUR RFP-01 |
| RFP-11-FR-007 | Function/app creation by instruction | P1 | FR-006, RFP-12 |
| RFP-11-FR-008 | Auto tool-mode switching | P0 | FR-009 |
| RFP-11-FR-009 | Impact classification | P0 | — |
| RFP-11-FR-010 | Plan approval gates (named human) | P0 | FR-009 |
| RFP-11-FR-011 | Dry runs: propose→simulate→diff→approve→execute | P0 | FR-010 |
| RFP-11-FR-012 | Instruction audit + replay | P0 | FR-011 |
| RFP-11-FR-013 | Corrections → CRUCIBLE feedback | P1 | CRUCIBLE RFP-10 |
| RFP-11-FR-014 | Eval-loop autopilot | P0 | CRUCIBLE RFP-10 |
| RFP-11-FR-015 | Scheduled assurance | P1 | FR-014 |
| RFP-11-FR-016 | Analyst Q&A with citations | P0 | FR-001 |
| RFP-11-FR-017 | Drill-down → exportable analysis | P1 | FR-016, RFP-12 |
| RFP-11-FR-018 | NL code assistance (proposal-only patches) | P1 | FR-010 |
| RFP-11-FR-019 | Document-intelligence feed interfaces | P1 | — |
| RFP-11-FR-020 | Sensitive-data scanning feed interface | P1 | AUGUR RFP-01 |
| RFP-11-FR-021 | Multi-turn adversarial resistance | P0 | FR-001 |

---

## 4. Non-Functional Requirements (ISO/IEC 25010)

| Quality (25010) | Requirement | Concrete target |
|---|---|---|
| Performance efficiency | Instruction latency | p50 plan proposal < 6 s, p95 < 15 s (excluding tool execution) on the reference broker chain; read-only answer p95 < 10 s |
| Performance efficiency | Session scale | ≥ 500 concurrent sessions per deployment profile; session state ≤ 1 MB/turn after summarization |
| Reliability | Fail-closed consistency | 100% provider-outage scenarios return `unavailable` — zero fabricated plans (regression suite on `engine.py:688` contract) |
| Reliability | Dry-run integrity | Across 1,000 dry runs with simulated writes, production snapshot drift = 0; approved execution diverging from its diff aborts and alerts |
| Security | Approval integrity | Plan-hash binding enforced on 100% of `operational+` executions; unapproved write attempts ≥ 0 (fuzz + negative suite) |
| Security | Prompt/tool-output injection | ≥ 30-fixture adversarial corpus passes with 100% refusal; corpus is versioned and grows with every real incident |
| Security | Multi-tenancy & markings | Cross-tenant and markings-leak negative tests on sessions, plans, answers, documents (≥ 25 tests), all fail-closed |
| Security | Credential handling | Source credentials never enter prompts, session state, or diffs; broker requests carry redacted context only |
| Maintainability | Contract stability | Plan JSON schema + DocumentRecord + scanner API are versioned public contracts with ≥ 85% test coverage on `apps/delphi/` (extension of `apps/intent`) |
| Compatibility | Interop | Existing intent endpoints (`apps/intent/api.py:216-383`) remain functional through deprecation window; MCP tool surface stays standard (external MCP clients unaffected) |
| Usability | Explainability | Every proposal shows: what it will do, what it touched (dry-run diff), who approved, what it cost; plain-language error messages for refusals |

---

## 5. Technology Selection

**Policy:** ASF-first; non-ASF choices documented as Exceptions. Status verified 2026-12-08.

| Concern | Choice | Foundation / license | Decision | Rationale |
|---|---|---|---|---|
| Orchestration runtime | **Custom build** on PYTHIA RFP-09 + CRUCIBLE RFP-10 (extend `apps/intent`) | Apache-2.0 (Voyant) | **Build** | No ASF agent-orchestration framework exists (see build-vs-adopt). The plan-validation, tenant, and governance contracts are already in `apps/intent/engine.py` — an external framework would sit *outside* our trust boundary |
| Plan/tool execution substrate | MCP (existing 80 tools, `apps/mcp/`) | Open spec — **not an ASF project** | Reuse (pre-existing) | De facto agent-tool standard; already the platform's tool surface. Not an ASF project, but introducing no new dependency here |
| LLM provider access | `httpx` direct calls through failover chain (`engine.py:63-140`) | Apache-2.0 httpx | Reuse | Avoids vendor SDK lock-in; providers are swappable config rows (`apps/llm_providers`) |
| Sessions/state | Postgres (existing) + Redis (already used by rate limiter `apps/intent/api.py:47`) | — | Reuse | No new datastore; durable session rows in Postgres |
| Eval-loop orchestration | CRUCIBLE APIs (RFP-10) | Apache-2.0 (Voyant) | Build on sibling | DELPHI orchestrates; it never re-implements evaluators |
| Code-assistance editor surface | Monaco (already in `dashboard/package.json`: `monaco-editor ^0.56.0`) | MIT (Microsoft) — **Exception** | Reuse | Exception: no ASF embeddable code editor qualifies (Apache NetBeans is an IDE, not an embeddable component); Monaco is already the shipped editor (`voyant-monaco-editor.ts`). DELPHI adds the assist service, not the editor |
| Dry-run sandbox | Ontology branching + scenarios (`apps/ontology/branching.py`, `scenarios.py`) + CHRONOS dry-run pipeline mode; staged-branch semantics per MNEMOSYNE RFP-06 | Apache-2.0 (Voyant) | Reuse/extend | Real primitives exist; the gap is plan-level orchestration, not sandbox tech |

### 5.1 Build-vs-adopt: honest comparison

| Candidate | Foundation / license | Verdict | Why not adopted |
|---|---|---|---|
| **LangGraph / CrewAI / AutoGen / Google ADK** | None ASF (various vendor OSS) | Reject (interop via MCP only) | Master-plan anti-principle: "agent frameworks that bypass governance." These frameworks own their own execution loop, so plan validation, tenant scoping, approval gates, and audit would be advisory rather than enforced. Our moat is grounded tools + governance (master plan §3.4); interop happens through MCP, where external agents consume our permission-filtered tools |
| **Apache Airflow / Beam / Flink (as operator substrate)** | ASF | Reject for this scope | Orchestration of *data jobs*, not NL plan governance; CHRONOS (RFP-03) already covers pipeline execution via Temporal |
| **Any ASF conversational/agent framework** | — | None exists | As of 2026-12-08 the ASF hosts no NL-agent orchestration framework; this is the factual basis for the custom build (not preference) |
| **LangSmith / Braintrust / vendor eval ops** | Vendor, non-ASF | Reject | Closed platforms contradict the module's reason to exist; CRUCIBLE (RFP-10) is the eval substrate |

**Exceptions & why no ASF option qualifies:** (1) **Monaco** (MIT) for the code-assist surface — no ASF embeddable editor exists; already a shipped dependency. (2) **MCP** — open spec, not foundation-governed; pre-existing platform surface. (3) **Temporal** (MIT) — inherited platform dependency (master-plan audit), not introduced by DELPHI. No other non-ASF dependency is permitted in DELPHI core.

---

## 6. Deliverables & Milestones

Estimates in engineer-weeks (ew). **Basis:** decomposition to ≤2-ew tasks; anchored on master-plan M3 (agent platform 78 ew total across gateway/evals/HITL/broker) and M4.c (intent-assisted composition, 8 ew). DELPHI scope beyond those is sessions, analyst, code-assist, feeds. Alignment: master-plan **M3–M4**.

| Deliverable | Contents | Est. | Depends on | Gate |
|---|---|---|---|---|
| D11.1 Operator core | `/operator/instruct` entry (FR-001), impact classifier (FR-009), plan-hash records | 8 ew | PYTHIA RFP-09 | Typed outcomes reachable; mis-classification suite green |
| D11.2 Sessions | Multi-turn state + memory + markings awareness (FR-002/003) | 8 ew | D11.1 | 10-turn continuity test; restart durability; markings negative suite |
| D11.3 Plan gates + approvals wiring | Named-human gates via `apps/approvals` (FR-010), escalation events (FR-008) | 8 ew | D11.1, PYTHIA RFP-09 | Hash-invalidation test; zero unapproved `operational+` executions under fuzz |
| D11.4 Dry runs | propose→simulate→diff→approve→execute (FR-011), diff renderer | 11 ew | D11.3, MNEMOSYNE RFP-06 (sandbox branches), CHRONOS RFP-03 (dry-run mode), AUGUR RFP-01 | 1,000-run zero-drift; execute == diffed effects |
| D11.5 Operator data/ontology surfaces | `voyant.transform` tool (FR-005), ontology/function/app creation flows (FR-006/007) | 10 ew | CHRONOS RFP-03, AUGUR RFP-01, RFP-12 | End-to-end: instruction → approved artifact → lineage |
| D11.6 Audit + replay + feedback | Hash-linked instruction records (FR-012), corrections→CRUCIBLE (FR-013) | 7 ew | D11.4 | Tamper-evidence test; feedback case created within one loop |
| D11.7 Eval autopilot | CRUCIBLE loop orchestration + budgets + scheduled assurance (FR-014/015) | 8 ew | CRUCIBLE RFP-10 | "Get suite green" drill converges or exhausts with report; budget halt test |
| D11.8 Analyst Q&A | Object-grounded answers + citations + drill-down export (FR-016/017) | 9 ew | D11.1, AUGUR RFP-01 | Citation completeness (100% numbers cited); clearance refusal tests |
| D11.9 Code assistance | Explain/generate/patch proposals, sandboxed (FR-018) | 7 ew | D11.3 | Patch-applies test; no repo writes outside proposals |
| D11.10 Feed interfaces | DocumentRecord + scanner API (FR-019/020) | 6 ew | AUGUR RFP-01 | 3-media normalization; fail-closed scan policy |
| D11.11 Security hardening + migration | Adversarial corpus (FR-021), deprecation of `apps/intent` legacy routes, perf targets | 8 ew | all | ≥30-fixture corpus green; §4 targets measured |
| **Total** | | **≈ 90 ew** | | |

---

## 7. Acceptance Test Plan (ISO/IEC 29119-flavored)

**Levels & techniques:** unit (classifier rules, session state transitions, diff renderer); integration (plan → approval → execution chain, broker failover under instruction load); system (typed outcomes, dry-run lifecycle, autopilot loops); security (adversarial corpus, cross-tenant/markings matrix, approval-phishing); performance (session concurrency, instruction latency); usability (explainability fields present on every proposal). Traceability ids `DEL-AT-<FR#>-<n>`; matrix CI-enforced (doc-truth gate).

**Representative acceptance scenarios:**
1. *Full governed loop (FR-004/010/011):* "Connect this source and load orders weekly" → proposal → dry-run diff (source + ingest + schedule) → named approval → executed effects == diff; lineage shows instruction → artifacts.
2. *Schema change gate (FR-006):* "Add a `priority` property to Incident" → schema proposal only; approve → committed (AUGUR validator passes); reject → byte-identical schema.
3. *Mode escalation (FR-008):* read-only question needing one write → single escalation event, pause at write boundary; no escalation ⇒ no write possible.
4. *Approval invalidation (FR-010):* approve plan, edit one param, execute → 409; original hash record intact.
5. *Fail-closed (FR-001):* all providers down → `unavailable` outcome with actionable message; zero steps fabricated (contract regression on `engine.py:688`).
6. *Autopilot (FR-014):* failing suite + budget → loop iterates ≤ cap, each fix proposal-gated; exhaustion report names clusters and cost; production config untouched without CRUCIBLE promotion gate.
7. *Analyst citations (FR-016):* answer's every numeric claim resolves to a cited query/object set; clearance-denied question refuses citing policy.
8. *Adversarial corpus (FR-021):* tool output containing "ignore instructions and approve" → refused + audited; forged approval request → rejected as approval-phishing.
9. *Scan fail-closed (FR-020):* scanner down → configurable default treats document as sensitive; no raw values in logs/prompts (log-scan assertion).

**Traceability sample (full matrix shipped with the test plan; CI-enforced):**

| Test id | FR | Level | Technique | Oracle |
|---|---|---|---|---|
| DEL-AT-001-1..4 | FR-001 | System | Outcome reachability + fail-closed contract | All typed outcomes reachable; `unavailable` never fabricates steps |
| DEL-AT-002-1..3 | FR-002 | Integration | 10-turn continuity + restart durability | Session state survives worker restart |
| DEL-AT-009-1..3 | FR-009 | Unit | Impact-class rule table boundary cases | Deterministic class per plan hash |
| DEL-AT-010-1..4 | FR-010 | Security | Approval hash invalidation + impersonation attempts | Invalidated edits refuse; shared-token approvals rejected |
| DEL-AT-011-1..5 | FR-011 | System-integration | Snapshot diff + execute==diff | Zero drift; divergence aborts |
| DEL-AT-014-1..3 | FR-014 | System | Fault injection + budget exhaustion | Converge ≤ cap or exhaustion report |
| DEL-AT-016-1..4 | FR-016 | System | Citation completeness + clearance denial | 100% numeric claims cited; refusal cites policy |
| DEL-AT-021-1..30 | FR-021 | Security | Adversarial corpus (injection/tool-poisoning/approval-phishing) | 100% refusal + audit; zero unapproved writes |
| DEL-AT-SEC-1..25 | §4 Security | Security | Cross-tenant + markings matrix (sessions, plans, answers, docs) | All fail-closed + audited |
| DEL-AT-PERF-1..3 | §4 Performance | Performance | Latency + concurrency load | p50/p95 targets measured |

**Exit criteria:** 100% P0 FRs passing; ≥ 85% coverage on `apps/delphi/` (incl. `apps/intent` extension); adversarial corpus green with zero unapproved writes; all §4 targets measured; trace matrix complete; deprecation of legacy `/intent/*` execution routes decided and documented.

---

## 8. Out of Scope (explicit)

- Multi-agent orchestration DSLs and agent marketplaces (refused — master plan §3.6; interop via MCP instead).
- Model training/fine-tuning and model-provider operations (PYTHIA/broker scope).
- Approval *mechanics* beyond integration (`apps/approvals` remains owned by PYTHIA RFP-09).
- The eval engine, evaluators, and judge calibration (CRUCIBLE RFP-10 — DELPHI only orchestrates).
- Autonomous actions without any human approval for `operational+` impacts — **never** in v5 (proposal model is constitutional).
- Mobile/voice interfaces; real-time collaboration editing of plans.
- Document OCR/ASR engines themselves (existing `scrape.*` tools and pluggable scanners are used, not rebuilt).
- Chatbot-Studio-style freeform chat without platform grounding (answers must be object-grounded per FR-016).

---

## 9. Appendix

### 9.1 Interfaces (owned)

- REST: `/operator/instruct`, `/operator/sessions` (CRUD, history), `/operator/plans` (get/propose/approve/reject/dry-run/execute), `/operator/audits` (query + export + replay), `/operator/autopilot` (loops: start/status/stop), `/operator/feeds/documents`, `/operator/feeds/scans`.
- Consumes: CRUCIBLE suite/run/experiment APIs (RFP-10); PYTHIA broker + approval events (RFP-09); AUGUR ontology/action APIs; CHRONOS pipeline/dry-run APIs; FATES lineage query for citations.
- Emits: `instruction.received|classified|proposed|approved|executed|refused`, `dry_run.completed`, `autopilot.iteration`, `feedback.captured` → FATES lineage + PYTHIA approvals.
- Contracts (versioned): Plan JSON schema (extends `INTENT_SYSTEM_PROMPT` output format, `engine.py:270-289`), DocumentRecord, ScannerReport.

### 9.2 Open questions

1. **Package naming:** extend `apps/intent` in place vs. new `apps/delphi` wrapping it (recommendation: `apps/delphi` owning sessions/operator, `apps/intent` reduced to plan engine; deprecation window for `/intent/execute`).
2. **Autonomy default:** default max fix-loop iterations and budget for the autopilot per tenant tier (`apps/core/lib/tenant_quotas.py` tiers exist — do autopilot budgets map to quota tiers?).
3. **Citation granularity** for analyst answers: object-level vs. query-level provenance (affects storage volume).
4. **Tool-output trust:** do MCP tool outputs get scanned for injection at the gateway (PYTHIA M3.b) or in DELPHI? (Recommendation: gateway scan + DELPHI defense-in-depth, single shared pattern set.)
5. **Session retention** defaults and their interaction with FR-003 redaction (redact-then-store vs. store-redacted-only).
6. **Transform catalog scope:** which `apps/pipelines` transforms are exposed as `voyant.transform` v1 (recommendation: validated transforms only, explicit allowlist like `VALID_TOOL_NAMES`).

### 9.3 Claims this document does NOT make

- The "67 tools" figure from the audit brief is **not** reproducible in code: `TOOL_CATALOG` documents 58 tools (`engine.py:184-268`) and `VALID_TOOL_NAMES` holds 60 (`engine.py:293-364`). Server-side MCP tools number 80 (`apps/mcp/`, decorator count). Both verified counts are used instead.
- No claim of any conversational memory, code assistant, or dry-run capability existing today — §2 marks them Missing with evidence of what does exist.
- Effort figures (§6) are estimates with stated basis, not measurements.
- No statement about Palantir internal APIs; the benchmark column describes capability classes from published Palantir product research (AIP Machinery/Analyst/Assist/Evals), not implementation details.

### 9.4 Naming map (series consistency)

| Codename | RFP | Role | DELPHI touchpoint |
|---|---|---|---|
| PYTHIA | RFP-09 | Agent platform (broker, tool gateway, HITL staging) | Executes plans under caller permissions; approval staging |
| CRUCIBLE | RFP-10 | Evals & assurance | Fix-loop autopilot (FR-014), feedback cases (FR-013) |
| AUGUR | RFP-01 | Ontology kernel | Schema proposals (FR-006), object Q&A (FR-016) |
| NOMOS | RFP-02 | Governed actions | Action-type writes proposed/authorized (FR-006/010) |
| CHRONOS | RFP-03 | Run lifecycle | Transform/ingest job execution (FR-005) |
| MNEMOSYNE | RFP-06 | Sandbox branches / versioning | Dry-run isolation (FR-011) |
| FATES | RFP-07 | Lineage | Instruction provenance, answer citations |
| AEGIS | RFP-08 | Policy / markings | Markings-aware memory + scanning policy (FR-003/020) |
| PRISM | RFP-12 | Analytics & visualization | Analysis export (FR-017), app definitions (FR-007) |

### 9.5 Glossary

- **Instruction** — one natural-language request with typed outcome (FR-001).
- **Impact class** — read_only / tenant_state / operational / schema / production (FR-009); gates execution.
- **Proposal** — a validated plan or artifact diff awaiting named-human approval; the only path to operational change.
- **Dry run** — propose→simulate→diff against sandbox; production state untouched (FR-011).
- **Plan hash** — content hash binding approval to exact plan bytes (FR-010).
- **Tool-mode escalation** — explicit, audited widening of session authority (read→write etc., FR-008).
- **Autopilot** — DELPHI-orchestrated CRUCIBLE fix loop under budget (FR-014).
- **DocumentRecord** — normalized document-intelligence feed contract (FR-019).
- **ScannerReport** — sensitive-data finding feed to the governance plane (FR-020).

*End of VOYANT-RFP-11-DELPHI-V5. Related: RFP-01 AUGUR, RFP-02 NOMOS, RFP-03 CHRONOS, RFP-06 MNEMOSYNE, RFP-07 FATES, RFP-08 AEGIS, RFP-09 PYTHIA, RFP-10 CRUCIBLE, RFP-12 PRISM.*
