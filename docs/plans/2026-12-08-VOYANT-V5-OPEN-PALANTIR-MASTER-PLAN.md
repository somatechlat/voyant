# Voyant v5 — The Open Palantir Master Plan

**Document ID:** VOYANT-V5-MASTER-PLAN-5.0.0
**Status:** Active
**Version:** 5.0.0
**Date:** 2026-12-08
**Series:** Voyant v5 Program Planning (supersedes VOYANT_V4_UNIFIED_PLAN.md for program direction)
**Scope:** Full program plan — vision, architecture, competitive strategy, roadmap M0–M6, staffing, risks, metrics
**Audience:** Founder, engineering team, design partners, prospective contributors

> **Truth discipline:** every quantity in this plan is either (a) measured from the repo, (b) an explicit estimate with its basis, or (c) a hypothesis marked as such. Numbers that cannot be reproduced by a command in the repo do not belong in this document. The CI doc-truth gate applies to this file.

---

## 1. Executive Summary

### 1.1 The Thesis

Palantir Foundry is the most effective decision platform ever built — and it is structurally vulnerable on five axes: **lock-in, price, AI-native architecture, sovereignty, and time-to-value**. Every one of those weaknesses is a consequence of its business model, not its technology. An open-source platform cannot out-Palantir Palantir by copying Foundry feature-for-feature; it wins by making the four things Foundry monetizes as captivity into **commodities**:

1. **The ontology becomes portable.** Foundry's ontology is the most powerful lock-in mechanism in enterprise software: no RDF/OWL/JSON-LD/OSI export exists, because the value of the ontology is that you cannot leave. Voyant v5 ships **first-class OWL, JSON-LD, and OSI export/import on day one of the ontology kernel**. The ontology is a file you own, not a database you rent. An ontology that can leave is an ontology enterprises will adopt.

2. **The governed write path is open.** The least-copied and highest-value idea in Foundry is kinetic: object types + link types (semantic) plus **action types with submission criteria, functions, and side effects** (kinetic). The governed write-back closes the operational loop: decisions become data. Every OSS competitor in the space (DataHub, TypeDB, Graphiti, Timbr, Cube) is **read-only semantics**. Voyant v5 makes governed actions — the leap — a first-class, open, inspectable subsystem.

3. **AI is grounded in the ontology, not in documents.** Foundry AIP's real insight: give agents **tools** (ontology reads + governed actions), not RAG over documents; run every tool call **under the caller's permissions**; and treat **evals as unit tests for non-determinism**. Voyant v5 is MCP-native in and out, with action types auto-exposed as permission-inherited tools, an evals engine that writes results back to lineage, and HITL approval gates — on an open substrate where the eval harness is yours.

4. **Data and code version together.** Foundry's two-level branching — dataset branches bound to Git branches through one build system, extended to the ontology — is the most under-appreciated moat. Voyant v5 builds the real thing over open storage (Iceberg + Git-style refs): **co-branching of data, code, and ontology**, so "what did this decision know, and what code made it?" is answerable forever.

5. **Deployment is a product.** Apollo (pull-based delivery to cloud, on-prem, and air-gapped) is "least-known but most critical moat." Voyant v5 ships a pull-based, signed-artifact, release-channel updater and an air-gap bundle generator as **core product**, not services work. EU-sovereign and air-gap-first by construction: no CLOUD-Act double-bind, auditable code, telemetry off by default.

**The outcome:** a platform where the data model of the business is the kernel, agents act on it under governance, and the whole thing runs on a laptop, in an EU sovereign cloud, or inside an air-gapped facility — at roughly **one-tenth of Foundry's total cost**, with pricing on a public webpage.

### 1.2 The Five Kill-Shots (detail in §4)

| # | Kill-shot | Foundry weakness attacked | Voyant v5 weapon |
|---|-----------|---------------------------|------------------|
| 1 | **No lock-in** | Ontology lock-in ("most powerful lock-in mechanism"); opaque formats | OWL/JSON-LD/OSI export+import, OpenLineage export, open Iceberg storage, Apache-2.0 core |
| 2 | **Price** | Opaque $1M–$7M/yr TCO; per-seat economics | Public metering (compute-seconds, GB-months, tokens), 10x cheaper TCO, no per-seat tax |
| 3 | **AI-native** | AIP bolted onto a 20-year platform; model broker w/ markup | MCP in+out by construction, tools not documents, evals+HITL as kernel features, bring-your-own-model at pass-through cost |
| 4 | **Sovereignty** | EU political backlash 2025–26; GDPR/CLOUD-Act double-bind | EU-first, air-gap-first, auditable source, data never leaves your VPC/box |
| 5 | **Time-to-value** | Services dependence; months of FDE ramp | Bootcamp-in-a-box + vertical packs: value on YOUR data in days, curriculum encoded not staffed |

### 1.3 The Honest Math

- Voyant today (measured 2026-12-16 via `scripts/verification/verify_doc_counts.py`): 166,248 LOC Python (excl. migrations), 32 app packages (29 registered as Django apps), 80 MCP tools, 506 REST endpoints (Ninja route decorators), Temporal (18 workflows / 63 activities), real ontology engine with ODL v1 + action executor + undo + approvals + sandboxed function runner + time travel + branching, computed lineage + AEGIS enforcement + AIP evals (first slices), dataset versioning first slice (content-hashed snapshots, ref catalog, immutable release manifests, pipeline runs with declared-I/O lineage), portable ontology export (OWL/JSON-LD/OSI), permission-gated MCP gateway (deny-by-default discovery + invocation through the AEGIS gate, audit + lineage per call), JWT↔X-Tenant-ID tenant binding, 3,956 test functions (collected by pytest, live count: CI).
- The gap to "v5" is not mostly new code — it is **four missing subsystems** (dataset versioning/co-branching, computed lineage, markings propagation, evals/HITL) plus **hardening what exists** (SQL-path security, pipeline execution, generated SDKs, air-gap delivery).
- Total plan: **≈400 engineer-weeks (≈7.8 engineer-years)** across M0–M6 (§5.11). With 5 FTE: **~19–21 months to M6 start**. With 3 FTE: ~30 months, or descope per §5.12.
- We are not competing with Palantir's 20-year, $10.8B-TCV, 954-customer head start on its home turf. We are competing for the **80% of organizations that will never buy Foundry** — and for whom no existing OSS slice-stack delivers the governed-write ontology + agent grounding combination. Prior "open-source Palantir" attempts (Helix Foundry, OpenFoundry, Scrydon) were narrow slices; none fused the seven capabilities (§4.3). That fusion is the plan.

---

## 2. Product Principles

The ten principles below are the program's constitution. Every roadmap item must cite the principles it serves; anything citing none is cut. These are adapted from the Palantir research program and are the *mechanism* by which Voyant v5 differs from a feature-by-feature clone.

| # | Principle | Operational meaning in Voyant v5 |
|---|-----------|----------------------------------|
| P1 | **Integrate on the business model, not the warehouse** | The ontology is the kernel (apps/ontology). Warehouses/lakehouses are storage beneath it. Every feature answers: "which object/action type does this serve?" |
| P2 | **Model semantics AND kinetics** | Object/link/interface types (semantic) + action types with submission criteria, functions, side effects, undo (kinetic). Read-only semantics is table stakes; governed writes are the product. |
| P3 | **Version data like code and branch them together** | Dataset branches bound to Git branches via one build system; ontology branches ("global branching"). Every decision reproducible: data + code + ontology at one point in time. |
| P4 | **Lineage computed, not scraped** | Inputs/outputs declared on every write path (ingest, transform, action, ML, agent). Lineage graph is a derived index, never hand-maintained. Export via OpenLineage. |
| P5 | **Security travels with the data** | Markings propagate through derivation. CBAC-style clearance on columns, property-level policies on objects, LLM visibility allowlists. Enforcement at SQL, API, and model-context layers — one policy engine. |
| P6 | **Close the operational loop** | Decisions captured as governed write-back (actions) become data, and appear in lineage and evals. If a user decision cannot be written back through governance, the design is wrong. |
| P7 | **One model, three builder speeds** | Object views (read), no-code builder (compose), pro-code SDKs/CLI (program) — all against the same ontology kernel and the same governed action path. No parallel "lite" metadata model. |
| P8 | **Ground AI in the ontology; evals are unit tests for non-determinism** | Agents get tools (typed ontology reads + governed actions), not document dumps. Every tool call inherits caller permissions. Every agent behavior has an eval suite; results flow into lineage. |
| P9 | **Deployment is a product** | Air-gap, edge, sovereign cloud, laptop are first-class targets of the same artifacts. Pull-based, signed, channel-based delivery. No deployment may require a Voyant engineer on-site. |
| P10 | **Sell outcomes on the customer's data in days; encode the tradecraft** | Bootcamp-in-a-box: vertical ontology packs + datasets + evals + demo app + 1-day curriculum. Time-to-value is a product feature measured in days, not quarters. |

**Anti-principles (what we refuse):** per-seat pricing; closed formats; services-dependent deployments; "enterprise edition" that withholds security; scraping lineage from logs and calling it lineage; agent frameworks that bypass governance.

---

## 3. Target Architecture (v5)

### 3.1 Layer Map

```mermaid
flowchart TB
    subgraph L7[Builder Spectrum]
        OV[Object Views + Render Hints]
        NCB[No-Code Builder - widgets/vars/events]
        SDK[Generated SDKs - Python / TS / Go + CLI]
        MCPc[MCP Clients - any conformant MCP host]
    end
    subgraph L6[Agent Platform]
        RT[Agent Runtime - MCP gateway, permission-inherited tools]
        EVALS[Evals Engine - suites, LLM-judge, simulated actions]
        HITL[HITL - approval gates, review staging]
        BROKER[Model Broker - configurable providers]
    end
    subgraph L5[Ontology Kernel]
        SEM[Semantic - object/link/interface types, fn-backed props]
        KIN[Kinetic - action types, submission criteria, side effects, undo]
        ODL[ODL - OWL / JSON-LD / OSI export+import]
    end
    subgraph L4[Governance Plane]
        MK[Markings + propagation engine]
        CBAC[CBAC / property policies / cell security]
        LIN[Computed Lineage Service]
        AUD[Audit + policy middleware]
    end
    subgraph L3[Data Plane]
        VCS[Dataset Versioning - Iceberg + Git-style refs]
        PE[Pipeline Execution - Temporal + DuckDB/Trino runners]
        ING[Ingestion + OCTOPUS + IoT sensors]
    end
    subgraph L2[Ops Plane]
        UPD[Pull-based Updater - signed, channels, air-gap bundles]
        METER[Metering - compute-s / GB-months / tokens]
        OBS[OTel observability]
    end
    STORE[Iceberg on MinIO/S3 + Postgres metadata + Milvus + Kafka]
    L7 --> L6 --> L5 --> L4 --> L3 --> L2 --> STORE
    L6 -. tool calls under caller permissions .-> L4
    L5 -. every write emits lineage .-> L4
```

Everything in this diagram either exists in the repo today (mapped in §3.9) or is a defined new build. There is no third category.

### 3.2 Ontology Kernel — Semantic + Kinetic (extends `apps/ontology`)

**Exists today:** 14 model classes (plus 2 `TextChoices` enums) in `apps/ontology/models.py` (994 LOC), action executor with undo (`action_executor.py`, 1,001 LOC), approvals, sandboxed function runner, time travel, branching, validators, query engine.

**v5 additions:**

1. **ODL (Ontology Definition Language)** — a canonical YAML/JSON schema for the full ontology: object types, link types, interfaces (multi-type contracts), property types (primitive, computed/function-backed, identity), action types (preconditions = submission criteria, effects, side effects, undo strategy), security annotations (markings, CBAC attributes), and UI hints (render hints for object views). ODL is the interchange format; the Postgres models remain the runtime store.
2. **Function-backed properties** — registry of typed functions (sandboxed, existing runner) that compute property values on read, with declared inputs → lineage by construction (P4).
3. **Action type registry** — formalize what `action_executor.py` does today into declarative action type specs: submission criteria as evaluated predicates (reuse `validators.py`), side-effect declarations (writes to object types, external webhooks via `apps/webhooks`, emissions to Kafka), undo as either inverse action or snapshot-restore (time travel already exists).
4. **Exporters/importers** — OWL (TTL/RDF/XML), JSON-LD context + graph, and OSI (Open Semantic Interchange) adapter modules. **Round-trip fidelity is a release gate, not a nice-to-have** (P-lock-in kill-shot).
5. **Identity and merge semantics** — stable object identity keys, link cardinality constraints, and ontology-level merge rules needed for global branching (M2/M3).

**ODL v1 — shape (normative sketch; the M1 ADR ratifies the full schema):**

```yaml
# incident-management.odl.yaml — excerpt
ontology: { id: incident-mgmt, version: 1.4.0, markings: [CONFIDENTIAL] }
object_types:
  - id: Incident
    display: { icon: alert, default_view: incident-triage }
    identity: [incident_id]
    properties:
      - { id: incident_id, type: string, identity: true }
      - { id: severity, type: enum[low, medium, high, critical], markings_inherit: true }
      - { id: sla_risk, type: computed, function: sla_risk_v3 }   # function-backed
    policies:
      - { property: reporter_email, visibility: role:support-lead, masking: partial }
link_types:
  - { id: incident_affects, from: Incident, to: Asset, cardinality: many-to-many }
interfaces:
  - { id: Assignable, members: [Incident, Task, Case] }
action_types:
  - id: Incident.escalate
    submission_criteria:                      # evaluated predicates, reusable in UI+agent tools
      - { expr: "severity in [high, critical]" }
      - { expr: "exists(assigned_to)", message: "Assign before escalating" }
    effects: [{ set: { severity: critical } }, { link: { type: incident_affects } }]
    side_effects: [{ webhook: pagerduty }, { emit: topic: ops.escalations }]
    undo: { strategy: inverse_action }        # or snapshot_restore (time travel)
    approvals: { threshold_confidence: 0.85, roles: [ops-lead] }
    security: { markings_add: [CONFIDENTIAL], audited: true }
functions:
  - { id: sla_risk_v3, runtime: sandbox-python, declared_inputs: [Incident.opened_at, Incident.priority], declared_outputs: [Incident.sla_risk] }
```

Every element above is exportable to OWL/JSON-LD/OSI; `submission_criteria` generate both UI form validation and the MCP tool JSON Schema; `declared_inputs/outputs` on functions are what make lineage computed (P4); `security` blocks feed the marking propagation engine (§3.5). One file, five consumers — that is the "one model" of P7.

**We will NOT build:** a custom inference/reasoner (use owlready2/RDFLib for structural validation only); a full temporal knowledge-graph engine (time travel + branches cover the decision-reproducibility use case).

### 3.3 Storage, Versioning, and Co-Branching (new module `apps/versioning`; extends `apps/pipelines`, `apps/sql`)

**Exists today:** Postgres + DuckDB + Trino + MinIO; ontology branching/time-travel; pipelines authoring + `transforms.py` (589 LOC real stats/ML transform library) + validator; **no** dataset versioning/branching engine; pipeline *execution* facade was removed in M0 cleanup (authoring remains) — execution must be rebuilt for real.

**v5 design:**

1. **Lakehouse layer:** Iceberg tables on MinIO/S3 (dev) and S3-compatible object stores (prod), cataloged with **Nessie-style Git-like refs** (branch/tag/hash) — either Project Nessie or Iceberg snapshot + tag management wrapped by a Voyant ref catalog. Postgres keeps control-plane metadata; DuckDB (local/dev) and Trino (scale) both read Iceberg. The ontology's object/property storage gains "dataset backing": object properties can materialize from versioned tables.
2. **Two-level branching (co-branching):** `voyant branch create feature/x` creates (a) a dataset branch (Nessie ref), (b) a paired Git branch for code/transforms/ODL, (c) an ontology branch (extends existing `branching.py`). One release manifest binds dataset snapshot + git SHA + ontology version. Merge = data merge + code merge + ontology merge under one command with conflict checks. This is the real Foundry "Global Branching" analog.
3. **Real pipeline execution engine** over the existing transforms library:
   - Transform specs declare **inputs and outputs** (declarative build — lineage by construction, P4).
   - Orchestration on **existing Temporal** (18 workflows / 63 activities already): run lifecycle, retries, checkpoints, backfills.
   - Runners: **DuckDB runner** (single-node, dev/edge) and **Trino runner** (distributed). Same transform spec, two engines.
   - Run catalog: every run records input snapshot refs + output snapshot refs + code SHA → lineage events.
4. **Pipeline Builder (visual DAG):** authoring exists; v5 ships a **read-only execution viewer first** (DAG + run status + data diffs per node), editable visual builder later in M4. Drag-and-drop DAG editing is not on the critical path; correct execution is.

**We will NOT build:** Spark or Flink compute engines (DuckDB+Trino cover dev→100GB-class workloads; Spark-scale is a partner/cloud integration); cross-cloud replication; a Nessie fork (upstream or Iceberg-native tags — evaluate in an M2 spike, 2 ew, decide by evidence); "CDC" (removed in M0; event streams via Kafka + ingestion cover the need).

### 3.4 Computed Lineage Service (new module `apps/lineage`; emitters across all apps)

**Exists today:** best-effort lineage (`governance` lineage models + tests, hints in `core/lib/events.py`, `mcp/tools_catalog.py`, `intent/engine.py`) — scraped/declared ad hoc, incomplete.

**v5 design:**

- **Lineage event schema** aligned to **OpenLineage**: `Run` / `Job` / `Dataset` facets, extended with ontology facets (object type, action type, agent session, eval run). Events are emitted **by the write paths themselves**: ingestion, pipeline runs, action executor, ML training/serving, agent tool calls, no-code app actions, webhooks.
- **Lineage graph service** — builds the traversal graph datasets → transforms → objects → properties → actions → apps → agents, queryable via REST/GraphQL, visualizable in a Monocle-style view in the dashboard.
- **Derived index, rebuildable:** the event log (Postgres + optional Kafka topic) is the source of truth; the graph is a derived index that can be rebuilt. Never scrape logs (P4).
- **Export:** OpenLineage events out; lineage subgraph export as JSON-LD (interops with the portable ontology story).

**Lineage event — shape (OpenLineage-aligned, ontology-extended):**

```json
{
  "eventType": "COMPLETE",
  "eventTime": "2026-12-08T14:02:11Z",
  "run": { "runId": "…", "facets": {
      "code":  { "gitSha": "9f3ab12", "branch": "feature/sla-v3" },
      "ontology": { "branch": "onto/feature-sla-v3", "version": "1.4.0" },
      "markings": { "inputs": ["CONFIDENTIAL"], "result": ["CONFIDENTIAL"] } } },
  "job": { "namespace": "voyant.pipelines", "name": "sla_features_daily",
      "facets": { "sql": { "query": "…" }, "agent": null } },
  "inputs":  [ { "namespace": "lakehouse.ops", "name": "incidents@ds-branch:feature/sla-v3",
      "facets": { "version": { "snapshotRef": "nessie:abc123" } } } ],
  "outputs": [ { "namespace": "lakehouse.ops", "name": "incident_sla_features" } ]
}
```

Agent tool calls produce the same envelope with `job.facets.agent = { session, tool, model, promptHash }` and eval runs with `job.facets.eval = { suite, case, score }` — which is how "what did this decision know, which code ran, which agent acted, and did it pass its evals" becomes one query.

**Acceptance principle:** *if a write did not emit a lineage event, it did not happen* — untracked write paths are bugs, enforced by a CI audit test that instruments the ORM write path and asserts emitter coverage.

### 3.5 Security: Markings, Propagation, Enforcement (extends `apps/governance`)

**Exists today:** `abac.py`, `cell_security.py`, 730-LOC governance models with markings references, RLS/column-masking **being wired into the SQL path**, audit, policy middleware. **Missing:** propagation through derivation; LLM visibility controls; property-level policies on objects.

**v5 design:**

1. **Marking lattice** — hierarchical/compartment markings (e.g., `UNCLASSIFIED < CONFIDENTIAL < SECRET` × compartments). Attachable to datasets, tables/columns, object types, object instances, properties, action types, and agent sessions.
2. **Propagation engine (the core bet):** every derived artifact inherits the policy join of its inputs by default (fail-closed: undeclared inputs inherit the *most restrictive* marking in scope). Transforms and action types may declassify only via explicit, audited declassification rules (privileged role + reason recorded). Marking computation is part of the lineage event (§3.4) so propagation is *provable*, not assumed.
3. **Enforcement points — one policy engine, three gates:**
   - **SQL path:** RLS + column masking in DuckDB/Trino handlers (finish wiring begun in M0).
   - **API serialization:** object/property-level policies enforced in serializers (cell-level security).
   - **Model context:** marking allowlists filter what LLM-visible tools return; raw rows never reach a model if the caller lacks clearance. Model broker logs the marking context of every prompt.
4. **Audit:** every denial, declassification, and action attempt is an immutable audit record with actor, marking context, and lineage correlation ID.

**Marking policy — shape (declarative schema, enforced at all three gates):**

```yaml
markings:
  lattice:
    - { id: UNCLASSIFIED }
    - { id: CONFIDENTIAL, inherits: UNCLASSIFIED }
    - { id: SECRET, inherits: CONFIDENTIAL }
    - { id: EU-PERSONAL, compartment: true }        # GDPR-style compartment
propagation:
  default: join-most-restrictive          # fail-closed on undeclared inputs
  declassify:
    - { from: CONFIDENTIAL, to: UNCLASSIFIED, roles: [data-steward], audit: required, reason_required: true }
policies:
  - { scope: property:Incident.reporter_email, require: [CONFIDENTIAL], masking: partial, engine: [sql, api, llm-context] }
  - { scope: object:Person, deny_when: clearance < EU-PERSONAL, llm_visibility: allowlist:[ops-assistant] }
```

The same policy compiles to: a Trino/DuckDB row-filter + column-mask (SQL gate), a serializer rule (API gate), and a prompt-context filter (LLM gate). One policy, three gates, zero drift — enforced by a shared conformance test suite run against all three.

**We will NOT build:** a full XACML/OPA policy language in v1 (start with a declarative policy schema covering markings + role/attribute predicates; OPA bridge is a possible M6 community item); cross-organization federation (design partner need first).

### 3.6 Agent Platform: Runtime, Evals, HITL (extends `apps/mcp`, `apps/intent`, `apps/approvals`, `apps/llm_providers`; new `apps/evals`)

**Exists today:** 80 MCP tools (`apps/mcp/server.py` + tool modules), permission-gated MCP gateway (`apps/mcp/gateway.py` + `discovery.py`: caller resolution, permission-filtered discovery where unpermitted tools are invisible, deny + audit + lineage per call through the AEGIS gate), intent engine (NL→validated execution plans), capsules (signed installable agent capabilities) + UPTP execution router, approvals app, multi-provider LLM app. **Missing:** tool auto-exposure from the ontology, permission inheritance at the gateway (grants are enforced but not derived from ontology policy), eval framework, confidence-gated HITL loop.

**v5 design:**

1. **Tool auto-exposure (the AIP lesson: tools, not documents):**
   - Every **action type** becomes an MCP tool with JSON Schema generated from its submission criteria and payload spec.
   - Every **ontology query capability** (object search, property read, link traversal) becomes a typed read tool.
   - The MCP gateway resolves tools **per caller**: a user/agent only sees tools for action/query types their role + markings permit. Tool discovery itself is permission-filtered.
2. **Permission inheritance:** every tool call executes under the **caller's identity, roles, and markings** — enforced at the gateway (not in prompt text), routed through the same policy engine as §3.5, with lineage emission (agent → tool → object/action). Existing capsules/UPTP routing keeps working as the installable-capability layer on top.
3. **Evals engine (`apps/evals`) — unit tests for non-determinism:**
   - **Suites:** cases = (prompt/task, ontology fixture, expected outcome or rubric).
   - **Evaluators:** deterministic checks (tool-call correctness, permission denial correctness, action submission criteria), metric scorers (from `apps/analysis`), and **LLM-judge** with judge-model selection + judge calibration set.
   - **Simulated action testing:** agents run against an **ontology branch sandbox** (M2 branching + action undo): simulated writes execute, are evaluated, and roll back — the Foundry "simulated action testing" analog, testable in CI.
   - **Experiments:** grid search over model × prompt × tool config; cost + latency + pass-rate per cell.
   - **Results → lineage:** eval runs are lineage nodes; "which model/prompt produced this action" is queryable forever.
4. **HITL (extends `apps/approvals`):** approval gates with confidence thresholds per action type; low-confidence agent edits are staged as **draft actions on a sandbox branch** for human review; approve = commit to the governed write path; reject = annotated feedback flowing into eval suites (closing the loop P6+P8).
5. **Model broker (`apps/llm_providers`):** OpenAI/Anthropic/Gemini/open-weight (Ollama/vLLM customer-hosted), routing per action-type policy, token/cost metering (feeds §3.8), and marking-aware redaction of prompts. **Pass-through cost — no model markup.**

**We will NOT build:** a multi-agent orchestration framework (LangGraph/CrewAI/ADK interop **through MCP** instead — our moat is grounded tools + governance, not another agent DSL); a Chatbot-Studio clone (the no-code builder + object views cover the app need); proprietary model fine-tuning service.

### 3.7 App Spectrum (extends `apps/dashboard_builder`, `dashboard/`, `sdk/`, `cli/`)

One model, three speeds (P7):

1. **Object Views with render hints** — declarative views over object types (table, map, timeline, graph, form) driven by ODL render hints; read path only in M4-early, then write-back.
2. **No-code builder v1** — widgets (10 max: table, KPI, chart, map, timeline, graph, form, list, filter, action-button), variables, events on the ontology; composed via UI or via the **intent engine** ("build me a triage dashboard for Incidents"). Action buttons invoke **action types through the governed path** — no bypassing submission criteria, markings, or approvals.
3. **Pro-code:** CLI + **generated SDKs** (Python, TypeScript, Go) from the OpenAPI schema (Django Ninja already emits it). SDKs are build artifacts of the schema — never hand-maintained (fixes the current "partial, unpackaged" state). Ontology MCP quickstarts for Claude/OpenAI/ADK agents.

**We will NOT build:** a Workshop-parity widget catalog (10 widgets, done well); Java or mobile SDKs (removed in M0 — stay dead); a separate "Sage low-code" tier (the no-code builder + SDKs are the spectrum; a third tier triples surface area for zero strategic gain).

### 3.8 Delivery & Ops: Apollo-class (extends `infra/`, `docker/`, `cli/`; new `apps/metering`, `apps/updater`)

1. **Pull-based updater (`apps/updater` + CLI):** clusters pull from a release channel (stable/canary); artifacts are **signed** (cosign/sigstore) with SBOMs; compatibility matrix gates upgrades; rollback = channel pin + data snapshot (§3.3). Works identically in cloud, on-prem, and **air-gapped** (offline bundle: images + manifests + signatures transferred by media; updater verifies and applies).
2. **Edge micro-ontology profile:** single-node deployment (Postgres+DuckDB+MinIO subset) carrying a **subset ontology** for edge sites (sensors → `apps/sensors` → local actions), syncing upward through declared lineage events when connectivity exists.
3. **Metering (`apps/metering`):** compute-seconds per runner, GB-months stored, LLM tokens per broker call, action executions. Exposed via usage API and a **public pricing calculator** — the anti-Foundry weapon (transparent pricing). Support/enterprise tier licensing is commercial; the code is Apache-2.0.
4. **Observability:** OTel traces across Temporal runs, MCP calls, actions, evals; SLO dashboards; audit export.

**We will NOT build:** a FedRAMP/ATO "accreditation-as-a-service" (FedStart parity is a 20+ engineer-year, compliance-army item — realistic version: partner with an accreditation firm + ship a hardening profile); a full constraint solver for release compatibility (start with a declarative compatibility matrix); multi-region control plane.

### 3.9 Existing → Target Mapping

| v5 subsystem | Exists in Voyant today (reuse) | Extend | New build | Phase |
|---|---|---|---|---|
| Ontology semantic engine | `apps/ontology` models, query engine, validators | interfaces, fn-backed props, ODL | OWL/JSON-LD/OSI exporters | M1 |
| Ontology kinetic engine | `action_executor.py` (undo), `function_runner.py`, `approvals` | action-type registry, side-effect declarations | — | M1 |
| Dataset versioning / co-branching | ontology `branching.py`, `time_travel.py` | — | `apps/versioning` (Iceberg+Nessie refs), release manifest, `voyant branch` CLI | M2 |
| Pipeline execution | `pipelines/transforms.py` + validator (authoring) | Temporal orchestration reuse | runners (DuckDB/Trino), run catalog, DAG run viewer | M2 |
| Computed lineage | best-effort lineage in governance/core | — | `apps/lineage` + emitters on all write paths | M1 |
| Markings / security propagation | `governance/abac.py`, `cell_security.py`, middleware | SQL-path RLS/masking wiring (finish) | propagation engine, marking lattice, LLM visibility | M1 |
| Agent runtime | `apps/mcp` (80 tools), `intent`, `capsules`/`uptp_core` | gateway permission filtering | tool auto-exposure from ontology | M3 |
| Evals + HITL | `approvals` app | confidence-gated staging | `apps/evals` (suites, judges, simulated actions, experiments) | M3 |
| Model broker | `apps/llm_providers` | cost/token tracking, redaction | — | M3 |
| App spectrum | `dashboard_builder`, 27-view Lit dashboard, `cli` | object views w/ render hints | no-code builder v1, SDK generation pipeline | M4 |
| Delivery | 28-service compose, Helm/k8s | — | `apps/updater`, signed channels, air-gap bundles, edge profile | M5 |
| Metering / observability | compute records scattered | OTel wiring | `apps/metering`, pricing API | M5 |
| Standards / ecosystem | CI doc-truth gate | — | OSI adapters, packs, OSS governance | M6 |

### 3.10 Module Codenames (RFP series `docs/rfp/RFP-01..18-V5.md`)

| # | Codename | Domain | RFP | Maps to (§3.9) |
|---|---|---|---|---|
| 01 | AUGUR | Ontology (semantic + kinetic) | RFP-01 | Ontology semantic engine |
| 02 | NOMOS | Governed actions / write-back | RFP-02 | Ontology kinetic engine |
| 03 | CHRONOS | Orchestration (Temporal) | RFP-03 | Pipeline execution (orchestration) |
| 04 | HERMES | Integration & connectivity | RFP-04 | — (connectors, hybrid links) |
| 05 | HEPHAESTUS | Pipelines & transforms | RFP-05 | Pipeline execution (runners) |
| 06 | MNEMOSYNE | Data foundation & versioning | RFP-06 | Dataset versioning / co-branching |
| 07 | FATES | Computed lineage | RFP-07 | Computed lineage |
| 08 | AEGIS | Security & markings | RFP-08 | Markings / security propagation |
| 09 | PYTHIA | Agent platform | RFP-09 | Agent runtime — **binds somaAgent01** |
| 10 | CRUCIBLE | Evals | RFP-10 | Evals + HITL |
| 11 | DELPHI | Natural-language operator | RFP-11 | `apps/intent` |
| 12 | PRISM | Analytics & notebooks | RFP-12 | SQL/console/BI |
| 13 | PANTHEON | Application spectrum | RFP-13 | App spectrum |
| 14 | PHAROS | Delivery & deployment | RFP-14 | Delivery (Apollo-class) |
| 15 | ARGUS | Observability | RFP-15 | Observability |
| 16 | ARTEMIS | Edge / disconnected ops | RFP-16 | Edge profile |
| 17 | AGORA | Marketplace & standards | RFP-17 | Standards / ecosystem |
| 18 | FORTUNA | Metering & economics | RFP-18 | Metering / pricing API |

### 3.11 Binding Decisions (approved)

1. **PYTHIA binds to somaAgent01 — we do NOT rebuild the agent runtime.**
   somaAgent01 owns: the native tool-calling loop, fail-closed per-call authz
   (`UnifiedGate` → OPA + SpiceDB + guardrails), HITL approve/deny round-trip, the
   LiteLLM model broker, Temporal jobs and Capsule identity (Ed25519 + JCS).
   Voyant keeps and grows: the MCP layer (80 governed tools), the NL→intent engine,
   and the ontology.
2. **Memory & learning bind to somabrain** (`/api/memory/*`, `/api/context/*`;
   contract in `soma-compatibility.json`) — consolidated by somafractalmemory.
3. **Integration seam re-pointing:** `SOMA_*_URL` config moves off the dormant
   `somaAgentHub` dialect (`/v1/evaluate`, `/v1/remember`, `/v1/sessions`) onto the
   active triad (somaAgent01 `/api/v2` + Keycloak; somabrain). The Hub dialect is
   deprecated. Today only `SOMA_POLICY_URL` has a real consumer
   (`apps/core/lib/policy.py`); `soma_orchestrator_url` / `SOMA_IDENTITY_URL` are
   dead config to be removed in M1.
4. **Capsule format = somaAgent01 `capsule-v2`** (soul / brain / hands /
   memory_pointer / body / governance), with `execution_graph`, `parameters_schema`,
   `rbac_rules`, `output_formats`, `capsule_type` carried as documented
   `voyant_extensions`. Implemented 2026-12-08 (migration
   `0003_capsule_brain_capsule_memory_pointer_and_more`); bundles round-trip.
5. **Access model:** Voyant is a headless capability backend. Identity (human and
   agent/Capsule) is asserted by somaAgent01 (Keycloak OIDC). Access is gated
   per call: module-enabled → RBAC → OPA → SpiceDB → data layer
   (markings / RLS / column masking).

---

## 4. Competitive Positioning

### 4.1 The Table

| Capability | Palantir Foundry | OSS slice-stack (DataHub+dbt+Dagster+Iceberg+MLflow+LangGraph…) | **Voyant v5** |
|---|---|---|---|
| Ontology (semantic + kinetic) | Best-in-class, closed | Read-only semantics (TypeDB/Graphiti/Timbr/Cube); no governed actions | Open kernel, governed actions + undo + approvals |
| Ontology portability | **None** (no RDF/OWL/JSON-LD/OSI export) | Fragmented formats | OWL / JSON-LD / OSI in+out, round-trip gated |
| Data versioning + co-branching | Two-level branching + Global Branching | Nessie/Iceberg snapshots only; no code binding | Iceberg + Git-style refs + ontology branches + release manifests |
| Lineage | Computed by construction, spans to apps | Best-effort (OpenLineage partial) | Computed by construction, spans to agents + evals; OpenLineage export |
| Security propagation | Markings + CBAC + property policies + LLM allowlists | Per-tool RBAC, no propagation | Markings propagate through derivation; one policy engine at SQL/API/model gates |
| Agents | AIP: model broker, Logic, agent SDKs, Ontology MCP | Framework-centric (LangGraph/CrewAI), no object model | MCP-native, permission-inherited tools auto-exposed from ontology |
| Evals + HITL | 19 evaluators, suites, grid search, simulated actions, approval gates | Langfuse/Phoenix: traces, not ontology semantics | Evals engine + simulated ontology writes + results→lineage + HITL staging |
| Builder spectrum | Workshop + Slate + OSDK | Separate tools per layer | Object views + no-code + generated SDKs on one model |
| Air-gapped delivery | Apollo (pull, signed, channels) + FedStart | DIY Helm | Pull updater + signed channels + air-gap bundles (core product) |
| Pricing | Opaque, $1M–$7M/yr TCO, per-seat | Free + integration cost | Apache-2.0 core, public metering, ~10x cheaper TCO |
| Sovereignty / auditability | US vendor, CLOUD-Act exposure | Varies | EU-first, source-auditable, telemetry off, air-gap-first |
| Time-to-value | FDE + bootcamp (excellent, services-heavy) | Months of integration | Bootcamp-in-a-box + vertical packs (days, self-serve) |

### 4.2 The Five Kill-Shots — How Each Is Won

1. **Lock-in.** Foundry's ontology lock-in only works if ontology export is impossible. Voyant's OWL/JSON-LD/OSI round-trip (gate: golden-file round-trip tests in CI) means the customer's semantic model is a **portable asset**. Combine with open Iceberg storage and OpenLineage export: nothing in Voyant v5 is load-bearing captivity. Counter-argument we accept: "export is easy, ecosystem is hard" — answered by P10 packs and by making import from common formats (dbt manifests, OpenMetadata/DataHub exports) painless so the *inbound* door is wide too.
2. **Price.** Publish the metering model and the calculator. Target: representative mid-market workload at **~$150–300K/yr fully loaded** (infra + support) vs. Foundry's $1M–$7M estimates. Kill-shot credibility requires the metering numbers to reconcile (M5 gate ±1%).
3. **AI-native.** Foundry AIP is excellent but sits atop licensing friction and a closed ontology. Voyant agents get typed, permission-inherited, lineage-emitting tools generated **from the ontology definition itself**; evals and simulated action testing ship as kernel features; any model (including customer-hosted open weights) at pass-through cost. The moat is not model access — it's grounded tools + governance + evals on an open substrate.
4. **Sovereignty.** 2025–26 EU backlash is structural (GDPR/CLOUD-Act double-bind). Voyant v5: EU-hostable, air-gapable, source-auditable, no phone-home. Realistic ambition: become the **default shortlist candidate** for EU public-sector and regulated-industry data platforms that cannot shortlist Foundry.
5. **Time-to-value.** Foundry's bootcamp+FDE motion is the best in the industry — and it is services-scaled. Encode it: each vertical pack ships ontology seed + sample data + evals + demo app + curriculum; success metric = design partner reaches a governed write-back demo on their own data in **< 5 days** without a Voyant engineer present.

### 4.3 The Fusion Nobody Has

Every existing OSS piece solves one slice (metadata, ingest, pipelines, storage, read-only semantics, LLM ops, agent frameworks). The whitespace is the **fusion**: governed-write ontology + data/code co-versioning + propagating security + computed lineage across agents + one-model builder spectrum + agent evals/HITL + air-gapped delivery. Prior "open-source Palantir" attempts were slices. Voyant v5's defensibility is not any one subsystem (each has or will have competitors) but the **single model underneath all seven**. Ride OSI (40+ backers) as the interchange standard rather than inventing one.

### 4.4 The Fusion in One Scenario (what "more effective" means concretely)

A design partner — an EU utilities operator running the industrial pack — executes one decision cycle. Nothing in this walkthrough requires a capability outside M1–M5:

1. **Model.** Their ontology (ODL) defines `Asset`, `Incident`, `WorkOrder` with action types `Incident.escalate` and `WorkOrder.dispatch`, each with submission criteria, side effects, undo, and marking rules. The same ODL exports to OWL for their data-governance board and imports into OSI tooling.
2. **Branch.** An engineer runs `voyant branch feature/predictive-sla`: dataset branch + git branch + ontology branch are created together. A transform (`sla_features_v3`, declared I/O) runs on the DuckDB runner; lineage shows dataset→transform→property.
3. **Ground.** The ops lead asks their agent, "Which incidents will breach SLA this week?" The agent's MCP gateway exposes only `Incident.search`, `sla_risk` reads, and `Incident.escalate` — the caller's exact permission set. Marking policy masks `reporter_email` in tool results before any token reaches the model.
4. **Act + govern.** The agent proposes escalating three incidents. Submission criteria pass; confidence is 0.79 < 0.85 threshold → HITL staging: the proposals land as draft actions on the sandbox branch. The lead approves two, rejects one with feedback that becomes a new eval case.
5. **Prove.** The two escalations execute through the governed write path: side effects fire (PagerDuty, Kafka), undo records exist, and lineage answers "which model, prompt, eval suite, code SHA, and data snapshot produced this decision" in one query. The eval suite (simulated actions on the branch) runs in CI so the next prompt change cannot silently regress this workflow.
6. **Leave.** At any point the operator exports the full ontology as OWL/JSON-LD and their lineage as OpenLineage. They don't — because they can.

Foundry can do all of this. It costs seven figures, cannot export the ontology, and runs on someone else's terms. The slice-stack can do steps 2–3 crudely and nothing in 4–5. That gap is the company.

---

## 5. The Realistic Roadmap

Phases are sequential with intentional overlap; each phase has a **hard acceptance gate** — a phase does not end because the calendar says so. Effort is in **engineer-weeks (ew)**. Estimates basis: measured complexity of the affected modules + comparable subsystem builds; ranges are ±25% (P90 planning).

### 5.0 Phase Summary

| Phase | Goal | Effort (ew) | Calendar (5 FTE) | Hard gate |
|---|---|---|---|---|
| M0 | Honesty + hardening | 10 | Weeks 1–2 (mostly done 2026-12-08) | 100% of collected tests green on real Postgres (no untracked skips; 2,358 collected as of 2026-12-09); SQL-path RLS proven; docs metric-reproducible |
| M1 | Ontology v5 kernel + computed lineage + markings propagation | 72 | ~Q1 (weeks 3–17) | Every governed write emits lineage; markings propagate 3 hops; OWL round-trip |
| M2 | Dataset versioning + co-branching + real pipeline execution | 84 | ~Q2 (weeks 18–34) | Branch→run→merge→query reproducible; kill/resume test; 100GB Trino run |
| M3 | Agent platform: tools, permissions, evals, HITL | 78 | ~Q3 (weeks 35–50) | Eval suite in CI; permission fuzz denies+audits; simulated actions roll back |
| M4 | App spectrum + governed write-back + generated SDKs | 62 | ~Q4 (weeks 51–63) | Demo app w/ write-back built <2h; SDK round-trip in 3 languages |
| M5 | Ops: air-gap delivery, metering, observability | 56 | ~Q5 (weeks 64–74) | Air-gapped install+upgrade+rollback from media; metering ±1% |
| M6 | Ecosystem: governance, vertical packs, standards | 42 | ~Q6 (weeks 75–85) | External RFC merged; partner runs a pack in <1 week |
| **Total** | | **404** | **~85 weeks ≈ 20 months** | |

### 5.1 M0 — Honesty & Hardening

**Goal:** the codebase tells the truth about itself; the security path is real; the program starts from a defensible baseline. *(Status: fake/dead code removal, doc-truth gate, and audit DONE 2026-12-08; items below are residual.)*

**Deliverables:**
- Finish wiring RLS/column-masking (`governance/cell_security.py`, `abac.py`) into the SQL execution paths (`apps/sql`, Trino + DuckDB handlers) — the audit flagged this as "being wired".
- Drive the full test suite to green on real Postgres (25 failed + 9 errors of 2,358 collected, measured 2026-12-09; live count on the FLIGHTBOOK §2 M0.1 board); quarantine policy: no test skipped without a tracked reason.
- Coverage lift on kernel apps (`ontology`, `governance`, `mcp`, `pipelines`) from 46% overall (measured 2026-12-09, `pytest --cov=apps`; environment-sensitive) toward 55%+ on those apps (weighted, honest metric).
- CI: doc-truth gate (exists) + secret scanning + dependency audit + import-linter rules (apps may not import across layers ad hoc).
- ADRs for the four M1 subsystems (lineage schema, marking lattice, ODL draft, versioning store choice).

**Acceptance gates:** (1) CI 100% green on main; (2) tests prove a non-cleared role gets masked columns / row filters on both DuckDB and Trino paths; (3) `python3 scripts/verification/verify_doc_counts.py` reproduces every inventory number in docs; (4) import-linter clean.

**Effort:** 10 ew (residual). **Deps:** none. **OUT of scope:** any new feature; any refactor not required for the gates above.

### 5.2 M1 — Ontology v5 Kernel + Computed Lineage + Markings Propagation

**Goal:** the kernel is portable, every write is accounted for, and security travels with data. This phase is deliberately first: lineage and markings retrofitted later cost 3–5x more.

**Deliverables (repo-mapped):**
- **ODL v1** (`apps/ontology/odl/`): schema, validation, load/diff/merge; formal action-type registry over `action_executor.py`; interfaces + function-backed properties over `function_runner.py`.
- **Exporters/importers:** OWL (TTL), JSON-LD, OSI adapter; dbt-manifest importer (inbound door, §4.2-1).
- **`apps/lineage`:** event schema (OpenLineage + ontology/agent/eval facets), event log, graph service, REST/GraphQL API, Monocle-lite graph view in `dashboard/`.
- **Emitters** on every write path: ingestion, `pipelines` (authoring-time declared I/O), `action_executor`, `ml_platform` train/serve, `webhooks` writes.
- **Markings propagation engine** (`governance/`): marking lattice model, propagation rules (join-by-default, fail-closed), declassification rules w/ audit, enforcement at SQL + API serialization + model-context builder (`llm_providers`).
- Property-level security policies on object types (extend `cell_security.py`).

**Acceptance gates:**
- CI audit test: ORM write-path instrumentation proves **100% of governed writes emit lineage events** (untracked writer = red build).
- OWL/JSON-LD golden-file **round-trip** equality tests on a non-trivial ontology (≥20 object types, actions, policies).
- Markings propagate correctly across a **3-hop derivation chain** in tests; a declassification requires privileged role + audit record.
- Penetration test (internal, scripted): cell-level policy cannot be bypassed via GraphQL, MCP tools, or search paths.

**Effort:** 72 ew (breakdown: ODL 10 + exporters 4, lineage service + emitters + graph 34, markings + three-gate enforcement 24; test hardening absorbed per sub-milestone). **Deps:** M0. **OUT:** co-branching (M2), evals (M3), visual builder changes beyond the lineage view.

**Internal sub-milestones (order is dependency-driven):**

| # | Content | ew | Exit check |
|---|---|---|---|
| M1.a | ODL v1 schema + validator + load/diff over existing models | 10 | Non-trivial ontology loads from ODL, diff renders, invalid ODL rejected with actionable errors |
| M1.b | Lineage event schema + log + "untracked write = red build" CI instrumentation | 12 | CI fails when a test write path omits an emitter |
| M1.c | Emitters: ingestion, action executor, ML, webhooks (+ pipeline declared-I/O stubs) | 14 | Event stream complete for a scripted E2E scenario |
| M1.d | Lineage graph service + API + Monocle-lite view | 8 | 3-hop traversal query returns correct subgraph incl. agent/action nodes |
| M1.e | Marking lattice + propagation engine + declassification audit | 12 | 3-hop propagation + fail-closed default proven in tests |
| M1.f | Three-gate enforcement (SQL, API, LLM-context) + conformance suite | 12 | One policy suite passes against all three gates; GraphQL/MCP bypass attempts fail |
| M1.g | OWL/JSON-LD/OSI exporters + round-trip harness + dbt importer | 4 | Golden-file round-trip green |

*(M1.e–M1.g partially parallelize across 2 kernel engineers; the 72 ew total stands.)*

### 5.3 M2 — Dataset Versioning + Co-Branching + Real Pipeline Execution

**Goal:** version data like code and branch them together (P3), and make pipeline execution real again — correctly this time.

**Deliverables (repo-mapped):**
- **`apps/versioning`:** Iceberg tables + Nessie-style refs (spike: Nessie vs Iceberg-native tags — 2 ew, evidence-driven decision, ADR); dataset branch/tag/hash API; snapshot metadata in Postgres control plane.
- **Co-branching:** `voyant branch` CLI + API creating dataset branch ↔ Git branch ↔ ontology branch; **release manifest** binding dataset snapshot + git SHA + ontology version; merged release with conflict checks; two-level merge command.
- **Pipeline execution engine** (real, over `pipelines/transforms.py`): declarative I/O specs, Temporal orchestration (reuse 18 workflows / 63 activities; add run-lifecycle workflows), **DuckDB runner + Trino runner**, checkpoints/retries/backfills, run catalog, lineage events per run.
- **DAG run viewer** (read-only) in `dashboard/`: run status, per-node data diffs (snapshot compare), lineage links.
- Object-property materialization from versioned tables (ontology ↔ lakehouse binding).

**Acceptance gates:**
- End-to-end reproducibility: create branch → run transform → merge → query returns **exactly** the versioned data; re-running the release manifest reproduces byte-identical outputs (hash-equal) on the DuckDB runner.
- Kill test: SIGKILL mid-run → resume from checkpoint with no partial-commit corruption.
- Scale test: 100GB synthetic workload on Trino runner within defined budget (set in ADR from spike measurements — do not fake a number in advance).
- Lineage auto-populated **from declared I/O** (no manual lineage entry anywhere in the test scenario).

**Effort:** 84 ew (versioning + refs 22, co-branching 16, execution engine + runners 32, viewer + gate harness 14). **Deps:** M1 (lineage + kernel). **OUT:** Flink/Spark; editable visual DAG; cross-cloud replication; CDC (stays deleted).

**Internal sub-milestones:**

| # | Content | ew | Exit check |
|---|---|---|---|
| M2.a | Store spike: Nessie vs Iceberg-native tags (ADR) | 2 | Measured decision on read/write overhead + branch ergonomics |
| M2.b | Iceberg + ref catalog: dataset branch/tag/hash API | 20 | Branch create/merge/query-via-ref on MinIO + S3 target |
| M2.c | Co-branching: `voyant branch` CLI, release manifest, two-level merge | 16 | dataset+git+ontology branch pair; merge conflict checks fire |
| M2.d | Execution engine: declarative I/O specs, Temporal run lifecycle, run catalog | 16 | Run records bind input/output snapshots + git SHA |
| M2.e | DuckDB runner (checkpoints, retries, backfills) | 8 | Kill/resume test green on a multi-transform run |
| M2.f | Trino runner | 8 | Same spec executes on both runners (parity suite) |
| M2.g | DAG run viewer + per-node snapshot diffs | 6 | Diff view shows changed rows/objects between run snapshots |
| M2.h | Gate harness: byte-reproducibility + 100GB scale drill | 8 | §5.3 gates green as scripted jobs |

### 5.4 M3 — Agent Platform: Tools, Permissions, Evals, HITL

**Goal:** the AI-native core (P8): agents grounded in the ontology, governed like users, measured like software. This is the phase that makes Voyant v5 *more effective* than Foundry-on-a-budget — not cheaper, better.

**Deliverables (repo-mapped):**
- **Tool auto-exposure:** action types + ontology queries → MCP tools with generated JSON Schema (`mcp/tools_ontology.py` regenerated from ODL); per-caller tool discovery filtering; deprecation story for the current hand-written tool catalog (kept as "core tools", ontology tools become generated).
- **Permission inheritance at the MCP gateway:** every tool call resolves caller identity → roles/markings → policy engine (§3.5) → scoped execution; lineage event per call. `capsules`/`uptp_core` continue as the capability-install layer.
- **`apps/evals`:** suite schema + runner; deterministic evaluators; LLM-judge (judge model + calibration set); **simulated action testing** on ontology branch sandbox (M2 branching + action undo); experiments (model × prompt grid, cost/latency/pass-rate); eval results → lineage.
- **HITL:** confidence thresholds per action type (`approvals` extension); agent edits staged as draft actions on sandbox branch; approve→commit / reject→feedback-to-suite loop.
- **Model broker hardening** (`llm_providers`): routing policy per action type, per-call token/cost metering, marking-aware prompt redaction, customer-hosted open-weight path (Ollama/vLLM) first-class.

**Acceptance gates:**
- Eval suite runs in CI on a sample ontology and fails the build on regression (golden eval set, ±tolerance).
- Permission fuzz: ≥100 randomized role/marking combinations against ≥50 tool calls → every insufficient call **denied and audited**, zero leakage (verified by response-content assertions).
- Simulated action test: agent writes to sandbox branch, evaluation completes, branch rolled back — no residue in main.
- HITL gate: sub-threshold confidence action is blocked and staged; approval commits through the full governed path (submission criteria + lineage + audit).
- Demo scenario: "agent triages incidents and proposes state changes" end-to-end, eval-scored, fully lineage-traced.

**Effort:** 78 ew (gateway + auto-exposure 24, evals engine 34, HITL 12, broker + fuzz harness 8). **Deps:** M1 (markings, lineage), M2 (sandbox branching). **OUT:** multi-agent orchestration DSL (MCP interop with LangGraph/CrewAI/ADK instead); Chatbot-Studio clone; model training/fine-tuning service.

**Internal sub-milestones:**

| # | Content | ew | Exit check |
|---|---|---|---|
| M3.a | Tool auto-exposure generator (ODL action/query types → MCP tools + JSON Schema) | 14 | Generated tool passes submission-criteria round-trip; hand-catalog marked legacy |
| M3.b | MCP gateway: caller resolution, permission-filtered discovery, lineage per call | 10 | Unpermitted tool invisible in discovery AND denied at call |
| M3.c | Evals core: suite schema, runner, deterministic evaluators (from `analysis` scorers) | 12 | Sample suite runs locally + in CI |
| M3.d | LLM-judge + judge calibration set | 6 | Judge agreement ≥ threshold on calibration set |
| M3.e | Simulated action testing on ontology branch sandbox | 8 | Simulated write → evaluate → rollback, no residue (M2 branch reuse) |
| M3.f | Experiments (model × prompt grid, cost/latency/pass-rate) + results→lineage | 8 | Grid run produces comparable table + lineage nodes |
| M3.g | HITL: confidence thresholds, sandbox-branch draft staging, feedback→suite loop | 12 | Sub-threshold action blocked; approval commits via full governed path |
| M3.h | Broker: routing policy, per-call token/cost metering, marking-aware redaction | 6 | Cost per action type queryable; redaction conformance tests |
| M3.i | Permission fuzz harness + golden eval regression gate | 2 | 100×50 fuzz green; eval regression blocks merge |

### 5.5 M4 — App Spectrum + Governed Write-Back + Generated SDKs

**Goal:** one model, three builder speeds (P7), and the operational loop closed in the UI (P6).

**Deliverables (repo-mapped):**
- **Object views + render hints** (ODL hints → Lit components in `dashboard/`).
- **No-code builder v1** (extends `dashboard_builder`): 10 widgets, variables, events, ontology-bound data; intent-engine assisted composition; **action buttons invoke action types through the governed path** (submission criteria, markings, approvals, undo — no UI bypass).
- **Governed write-back in dashboards:** forms → action executor → lineage + audit; review staging for agent-proposed actions surfaced in-app.
- **SDK generation pipeline:** OpenAPI (Ninja) → generated Python/TS/Go SDKs, packaged (PyPI/npm/pkg.go.dev-ready), versioned with releases; CLI parity; MCP quickstarts for Claude/OpenAI/ADK.
- Playwright e2e expansion: build → view → act → approve flows.

**Acceptance gates:**
- Timed drill: a competent engineer builds a dashboard **with a governed write-back action in < 2 hours** from a fresh install (recorded, scripted fixture).
- SDK CI matrix: install → auth → ontology query → action submit → undo, in Python, TS, and Go, on every release.
- E2E: Playwright covers write-back + approval + audit-visible flows; zero hand-written SDK code (generation diff-checked in CI).

**Effort:** 62 ew (object views 12, no-code builder 22, write-back UI 12, SDK pipeline 12, e2e 4). **Deps:** M1 actions, M3 tools/HITL. **OUT:** Java SDK; mobile; Workshop-parity widget catalog; a separate low-code tier.

**Internal sub-milestones:**

| # | Content | ew | Exit check |
|---|---|---|---|
| M4.a | ODL render hints → Lit object views (table/map/timeline/graph/form) | 12 | Views render any loaded ontology without per-ontology code |
| M4.b | Builder shell: 10 widgets + variables + events | 14 | Widgets compose onto a canvas bound to live ontology data |
| M4.c | Builder: intent-engine assisted composition ("build me a triage dashboard") | 8 | NL prompt produces editable, valid app definition |
| M4.d | Governed write-back: action forms → action executor; agent review-staging UI | 12 | Submit → submission criteria → approvals → undo, all visible in UI |
| M4.e | SDK generation pipeline + packaging + 3-language CI matrix | 12 | Generated-only SDK diff gate; install→action round-trip in CI |
| M4.f | Playwright e2e expansion + timed <2h drill fixture | 4 | Drill reproducible from fresh install via script |

### 5.6 M5 — Ops: Air-Gapped Delivery, Metering, Observability

**Goal:** deployment is a product (P9); pricing is a weapon (§4.2-2).

**Deliverables (repo-mapped):**
- **`apps/updater` + CLI:** pull-based updater, release channels (stable/canary), signed artifacts (cosign/sigstore) + SBOMs, declarative compatibility matrix, rollback via channel pin + data snapshot.
- **Air-gap bundle generator:** offline media bundle (images + manifests + signatures + seed ontologies); scripted install/upgrade/rollback on a clean VM.
- **Edge micro-ontology profile:** single-node compose/Helm profile (Postgres+DuckDB+MinIO subset + sensors + local actions), upward sync of lineage events + data when connected.
- **`apps/metering`:** compute-seconds (per runner), GB-months, LLM tokens, action executions; usage API + public pricing calculator page; reconciliation report.
- **Observability:** OTel traces (Temporal, MCP, actions, evals), SLO dashboards, audit export bundle (SIEM-friendly).
- SOC2-track groundwork: policies mapped to controls, vendor list, evidence automation (audit itself is not in scope for certification this year — see §6.3).

**Acceptance gates:**
- Clean-VM air-gapped install from media succeeds **unattended** (scripted CI-like job on an isolated VM); upgrade + rollback in air-gap; tampered artifact rejected (signature failure test).
- Metering reconciliation: reported usage within **±1%** of synthetic-load ground truth across compute/GB/tokens.
- Edge profile runs the sensor→action demo disconnected for 72h, then syncs without conflict.

**Effort:** 56 ew (updater+signing 18, air-gap+edge 14, metering 12, observability 8, compliance groundwork 4). **Deps:** M2 (release manifests/snapshots), M3 (token metering). **OUT:** FedRAMP/ATO-as-a-service (partner program instead); multi-region control plane; a full release constraint solver.

**Internal sub-milestones:**

| # | Content | ew | Exit check |
|---|---|---|---|
| M5.a | Pull updater: channels, compatibility matrix, rollback via channel pin | 12 | Cloud/on-prem upgrade + rollback scripted |
| M5.b | Artifact signing (cosign/sigstore) + SBOM + tamper rejection | 6 | Modified artifact rejected at apply-time |
| M5.c | Air-gap bundle generator + unattended clean-VM install/upgrade/rollback drill | 10 | Drill green on an isolated VM, no network |
| M5.d | Edge micro-ontology profile + 72h disconnection sync drill | 4 | No conflict on reconnect; lineage events merge |
| M5.e | Metering (compute-s, GB-months, tokens, actions) + usage API + pricing calculator | 12 | ±1% reconciliation vs synthetic ground truth |
| M5.f | OTel traces + SLO dashboards + SIEM-friendly audit export | 8 | Trace spans cover Temporal/MCP/actions/evals |
| M5.g | SOC2 control mapping + evidence automation | 4 | Control matrix + automated evidence collection demo |

### 5.7 M6 — Ecosystem: Governance, Vertical Packs, Standards

**Goal:** make Voyant v5 survive its founders and win the interchange standard war (P10, §4.3).

**Deliverables (repo-mapped):**
- **OSS governance:** public governance doc (foundation-style), RFC process, DCO/CLA, security policy + disclosure process, public roadmap, release cadence. Repo hygiene for contributors (good-first-issue pipeline, docs site).
- **Community connectors program:** reference connectors (Postgres, S3/MinIO, REST, Kafka — reuse `ingestion`); community-contributed connectors (Snowflake, BigQuery, SharePoint…) with a certification checklist; **certified partner program** for SAP/Oracle-class connectors (explicitly not built in-house — see the Will-Not-Build list).
- **Vertical packs ("bootcamp in a box"):** 2–3 packs, each = ODL ontology seed + sample datasets + eval suite + demo app + 1-day workshop curriculum + "run on your data" checklist. Candidate domains: public-sector operations, industrial IoT (uses `sensors`), market intelligence (uses OCTOPUS).
- **Standards:** OSI import/export GA; OpenLineage export GA; OWL/JSON-LD export GA; contribute the ontology-tool-description conventions to the agent-tool community (OWX-adjacent LLM-facing ontology description).

**Acceptance gates:**
- At least one **external** contribution merged through the RFC process.
- A design partner completes a pack end-to-end on their own data in **< 1 week**, unassisted (observed, feedback captured).
- OSI interchange test passes **both directions** on a pack ontology.

**Effort:** 42 engineering ew + founder/community time (which is not engineering effort and must be budgeted separately). **Deps:** M1–M5 (packs need kernel, actions, evals, delivery). **OUT:** marketplace; formal certification program (beyond a single partner pilot); training business (encode the curriculum; let partners deliver).

**Internal sub-milestones:**

| # | Content | ew | Exit check |
|---|---|---|---|
| M6.a | OSS governance: RFC process, DCO/CLA, security policy, public roadmap, contributor pipeline | 8 | Governance docs live; first good-first-issue consumed |
| M6.b | Connector program: reference connectors + certification checklist + partner terms | 10 | Community connector passes checklist |
| M6.c | Vertical packs ×2–3 (ODL seed, datasets, evals, demo app, curriculum, "run on your data" checklist) | 16 | Partner completes a pack <1 week unassisted |
| M6.d | Standards GA: OSI both-direction, OpenLineage export, OWL/JSON-LD export, OWX-adjacent contribution | 8 | Interchange test suite green both ways |

### 5.8 The Will-Not-Build List (program-level, durable)

| Not building | Why | Realistic alternative |
|---|---|---|
| SAP/Oracle/BAAN certified connectors | 20+ engineer-year certification + maintenance treadmill | Community connectors + certified partner program (M6) |
| Spark/Flink compute engines | Massive surface area; DuckDB+Trino cover target scale | Trino runner for 100GB-class; cloud warehouse sources for larger |
| FedRAMP/ATO "accreditation-as-a-service" | Compliance army, 20+ eng-years, not a software problem | Hardening profile + accreditation partner (M5/M6) |
| Java SDK, mobile clients | Removed in M0; no strategic value, 3x surface | Python/TS/Go generated SDKs |
| Multi-agent orchestration framework | Commoditized; LangGraph/CrewAI/ADK win here | MCP interop; we own grounded tools + evals |
| Custom LLM training/hosting service | Capital incinerator; not our moat | Model broker w/ customer-hosted open weights |
| Per-seat licensing | Kills adoption; anti-principle | Metered infrastructure + support tiers |
| Closed "enterprise-only" security features | Destroys trust thesis (P5 is a right, not an upsell) | Paid Ops tier: air-gap tooling, SSO, support — never policy features |
| A constraint solver / full Apollo parity | 10+ eng-years | Declarative compatibility matrix + channels |
| Workshop-parity widget catalog | Widget-count race loses to platform lock-in players | 10 excellent widgets + render hints + SDKs |
| CDC, CAPTCHA, Ranger/Atlas/NiFi, Flink SQL, drift, "batch predict" | Removed 2026-12-08 as fake/dead; needs served elsewhere | Kafka event streams; real ML monitoring only if a design partner needs it (then real math, M6+) |

### 5.9 Staffing Model (small-team reality)

| Role | Count | Owns phases |
|---|---|---|
| Kernel engineer (ontology, lineage, markings) | 1–2 | M1, M6 standards |
| Data engineer (versioning, pipelines, runners) | 1–2 | M2 |
| Agent/evals engineer | 1–2 | M3 |
| Frontend/SDK engineer | 1 | M4 |
| Release/ops engineer | 1 (0.5 acceptable to M5) | M5 |
| Tech lead / architect (hands-on) | 1 | Cross-phase, gates |
| Founder | — | Design partners, packs validation, OSS governance, funding |

- **5 FTE:** 404 ew ≈ 81 productive weeks ≈ **~20 months** to M6 start (phases in §5.0 sequence).
- **3 FTE:** ~30 months — **or** descope (§5.12) to ~24 months.
- **8 FTE:** parallelize M1/M2 (kernel vs data are separable after the ADRs) → **~14–15 months**; do not parallelize M3 before M1 gates — agents without markings enforcement are a liability, not a feature.

### 5.10 Sequencing Risks (order matters more than speed)

1. **Markings/lineage before agents (M1≺M3) is non-negotiable.** Retrofitting propagation after agents can call tools is a rewrite.
2. **Versioning before evals (M2≺M3):** simulated action testing and reproducible eval fixtures need sandbox branches and snapshot isolation.
3. **Do not build the no-code builder before the governed write-back path works headlessly (M3≺M4).** UI-first write-back creates bypass paths that we then have to close.
4. **SDK generation before hand-writing SDKs** — the current partial SDKs are either regenerated (M4) or deleted; hand-maintenance is how they drifted.
5. **Air-gap in M5 is late but deliberate** — it productizes delivery mechanics that depend on release manifests (M2) and token metering (M3). A design partner needing air-gap earlier pulls a *hardened profile* forward with +8 ew and accepts manual bundle creation.

### 5.11 Effort Summary and Estimate Basis

| Subsystem | ew | Basis |
|---|---|---|
| M0 residual | 10 | Known bug list, wiring completion |
| ODL + export/import | 14 | Schema work + 3 exporters + round-trip harness |
| Lineage service + emitters + graph | 34 | Event schema, log, 6 emitter sites, graph API, view |
| Markings + three-gate enforcement | 24 | Lattice, propagation, SQL/API/LLM gates, conformance suite |
| Versioning + co-branching | 38 | Catalog/refs (incl. spike), branch API, CLI, release manifests |
| Pipeline execution (engine, runners, gates) | 46 | 2 runners, Temporal lifecycle, checkpoints, run catalog, viewer |
| Agent gateway + tool auto-exposure | 24 | Generator, filtering gateway, permission resolution |
| Evals engine | 34 | Suites, evaluators, judge, simulated actions, experiments |
| HITL + broker hardening | 20 | Staging, thresholds, routing, cost metering, redaction |
| App spectrum (views/builder/write-back) | 46 | 10 widgets, action forms, drill fixture |
| SDK pipeline + e2e | 16 | Generation, packaging, 3-language CI matrix |
| Ops (updater/air-gap/edge) | 32 | Signing, channels, bundles, edge profile |
| Metering + observability + compliance groundwork | 24 | Metering API, reconciliation, OTel, control mapping |
| Ecosystem + standards | 42 | Governance, connectors, packs, OSI adapters |
| Contingency (~10%) | — | Absorbed in ±25% range; not double-counted |
| **Total** | **404** | **≈7.8 engineer-years** (10+14+34+24+38+46+24+34+20+46+16+32+24+42) |

### 5.12 Descope Rules (if staffing < 5 FTE)

In cut order: (1) M6 packs → 1 pack; (2) M4 no-code builder → action forms + object views only (builder slides to post-v5); (3) M5 edge profile → manual bundle only; (4) M2 Trino runner deferred (DuckDB runner + documented scaling boundary). Never cut: markings propagation, lineage emitters, permission inheritance, evals engine — those *are* the product thesis.

### 5.13 The First 90 Days (founder checklist)

**Weeks 1–2 (M0 residual):** drive the failing tests to green (live count on the M0.1 board); finish SQL-path RLS/masking wiring with tests on DuckDB+Trino; coverage instrumentation on kernel apps; secret-scan + dependency audit in CI. *Founder: license decision (Apache-2.0 core + Ops tier), trademark check, this plan reviewed and committed.*

**Weeks 3–6:** M1 kickoff — ODL v1 draft ADR + schema; lineage event schema ADR (OpenLineage alignment); marking lattice ADR; versioning-store spike brief (runs in M2 window but decided here to unblock design). *Founder: recruit 2 engineers (kernel + data) or contractors; open 3 design-partner conversations (target: EU public-sector, industrial, market-intel); write the first public post: "Why the ontology should be portable."*

**Weeks 7–12:** lineage event schema + emitters on 2 write paths (ingestion + action executor) with the CI "untracked write = red build" test live; marking lattice model + SQL/API enforcement on one end-to-end path; OWL exporter prototype with round-trip on a sample ontology. *Founder: 2 signed design-partner letters of intent (LOI) with named data + success metric; engage with OSI community; stand up public roadmap + RFC template; define the eval demo ontology (the "incidents" scenario) that M3 will target.*

**90-day exit criteria:** CI green incl. lineage-coverage test; one end-to-end demo where a governed action produces lineage + markings propagation visible in the graph view; 2 LOIs; 2 hires/contractors signed; public repo governance docs published.

---

## 6. Risks & Mitigations

### 6.1 Scope vs. a 20-Year Head Start

- **Risk:** trying to match Foundry breadth; dying of a thousand features; the founder's ambition exceeding 400 ew.
- **Mitigation:** the Will-Not-Build list (§5.8) is versioned and changes only by ADR; quarterly re-scoping against the seven-capability fusion (§4.3) — if a feature doesn't serve the fusion, it's a slice-market feature and gets cut; comparison discipline: we benchmark against Foundry *on the seven axes only*, never on widget counts.

### 6.2 Sustainability / OSS Monetization

- **Risk:** open-source cost with proprietary revenue expectations; hyperscalers free-riding.
- **Options considered:** (a) open core (paid: air-gap updater channels, SSO/SCIM, support, certified packs); (b) managed cloud hosting (EU-region, later); (c) partner/certified-connector program revenue; (d) dual license — **rejected** (AGPL/SSPL contradicts the no-lock-in thesis and kills adoption).
- **Mitigation:** Apache-2.0 core with the line drawn at *operational convenience, never security or portability* (anti-principle §2); monetize Ops tier + support + packs delivery; 18–24 months funding runway assumed for 5 FTE — fundraising on the M1/M2 gates, not on slides.

### 6.3 Security & Compliance Debt

- **Risk:** markings/RLS half-wired; a breach or a policy bypass incident destroys the sovereignty pitch; SOC2 expectations from enterprise pilots.
- **Mitigation:** enforcement tests are phase gates (M0 gate 2, M1 penetration gate, M3 fuzz gate); threat model document + annual external pentest starting at M4; SOC2 Type I track opened in M5 (control mapping + evidence automation, certification itself is a 12-month process — do not promise it earlier); security policy + disclosure process in M6 (actually earlier if the repo is public — move to M0 if open-sourcing precedes M6).

### 6.4 Test & Infrastructure Debt

- **Risk:** a not-yet-green test suite and ~46% coverage (both measured 2026-12-09; live counts on the FLIGHTBOOK §2 M0.1 board); new subsystems land on sand; CI flakiness erodes the doc-truth gate's authority.
- **Mitigation:** coverage floors per phase (M0: kernel apps ≥55%; M1: lineage+governance ≥65%; M3: evals+gateway ≥70%); flaky-test quarantine with 5-day expiry; every acceptance gate in this plan ships as an automated test or scripted drill — if it can't be tested, it can't be claimed (verification-before-completion discipline).

### 6.5 Community Adoption

- **Risk:** "another data platform"; OSS slice vendors are entrenched; no users → no contributors → no ecosystem.
- **Mitigation:** lead with the one thing nobody has: **governed actions + portable ontology** (message discipline); design partners before community (2 LOIs in 90 days); packs as the adoption on-ramp (days-to-value); inbound door: importers from dbt/OpenMetadata/DataHub so existing stacks *add* Voyant rather than replace; contribute to OSI so the standard carries the category.

### 6.6 Key-Person & Execution Risk

- **Risk:** single architect holds the fusion; small-team attrition kills a phase.
- **Mitigation:** ADRs per subsystem (M0 deliverable); each phase gate documented as tests; "no hand-maintained SDKs" rule generalizes: generated artifacts over tribal knowledge; pair-staff M1 and M2 across roles.

### 6.7 Standards Risk (OSI/OWX/LLM-tool conventions shift)

- **Risk:** betting on an interchange standard that pivots or dies.
- **Mitigation:** ODL is the internal canonical form; OSI/OWL/JSON-LD are *adapters* — the kernel never depends on an external schema; active participation converts standard risk into influence.

### 6.8 Decision Register (open at plan adoption)

Each item is decided by a spike + ADR before it blocks its phase. Nothing here is left to taste mid-build.

| # | Decision | Options | Decide by | Owner |
|---|---|---|---|---|
| D1 | Dataset ref store | Project Nessie vs Iceberg-native snapshot/tag catalog vs hybrid | M2.a (2 ew spike) | Data lead |
| D2 | License + Ops-tier boundary | Apache-2.0 core + commercial Ops (recommended) vs. other OSS licenses | Week 2 | Founder |
| D3 | Neural search embeddings | Local open-weight model vs. broker embeddings vs. stay hash-based until M4 | M1 end | Kernel lead |
| D4 | Ontology-branch merge semantics | Three-way merge w/ policy checks vs. lock-and-apply | M1.d design | Kernel lead |
| D5 | Public launch timing | Open at M1 (community early) vs. M6 (polished) — affects security-policy timing (§6.3) | Week 8 | Founder |
| D6 | First vertical pack | Public-sector ops vs. industrial IoT vs. market intel (partner demand decides) | M5 end | Founder + partners |
| D7 | Judge model policy | Customer-hosted judge only vs. broker judges with calibration | M3.d | Agent lead |
| D8 | Trino runner scope | Full parity vs. "scale mode" subset of transforms | M2.f start | Data lead |

---

## 7. Success Metrics

| Milestone | Technical (hard) | Adoption / business (leading) |
|---|---|---|
| **M0** | Full suite green on real Postgres (100% of collected tests; no untracked skips); RLS proven on 2 engines; 100% doc numbers reproducible | Plan committed; 2 design-partner conversations active |
| **M1** | 100% governed-write lineage coverage (CI-enforced); OWL round-trip ≥99.9% semantic fidelity (defined in spec); markings 3-hop propagation + cell-policy bypass attempts = 0 in pentest suite | 1 design partner's real ontology loaded + exported; first "portable ontology" blog with ≥1 external discussion thread |
| **M2** | Release-manifest byte-reproducibility on DuckDB runner; kill/resume test passing; 100GB Trino run within ADR budget | 2 LOIs signed; partner #1 runs a versioned pipeline on their data |
| **M3** | Eval suite in CI (regression-gated); permission fuzz 100×50 = 0 leaks; simulated-action rollback clean; demo scenario eval-scored | Partner #1's agents operate on their ontology under governance; ≥1 external model (open-weight) validated in broker |
| **M4** | <2h write-back app drill; 3-language SDK CI matrix green; e2e write-back+approval flows | 3+ apps built by non-engineers across partners; SDK downloads measurable post-publish |
| **M5** | Air-gapped install/upgrade/rollback unattended; metering ±1%; tamper rejection; 72h edge disconnection drill | Air-gap requirement in ≥1 LOI converts; pricing calculator published; partner cost comparison vs. incumbent published (with their consent) |
| **M6** | OSI both-direction interchange passing; external RFC merged | 1 external contributor merged; 1 pack completed in <1 week unassisted; 5+ community connectors listed; public roadmap with ≥2 external inputs |

**Program-level north star (18 months):** 3–5 paying design partners running governed actions + agents on **their own data**, at least one in the EU public sector, at least one air-gapped — with every one of them able to export their ontology and leave. *If they can leave and don't, the moat is real.*

---

## 8. Appendix — Codebase Verdicts (reuse / extend / rewrite / delete)

Baseline: measured 2026-12-16 (`scripts/verification/verify_doc_counts.py`; supersedes the 2026-12-15 baseline): 166,248 LOC Python (excl. migrations), 32 app packages (29 Django apps), 80 MCP tools, 506 REST endpoints (route decorators), 3,956 test functions / collected (suite status: CI), 28-service compose + Helm. Verdicts are binding for M0–M2 unless an ADR supersedes.

### 8.1 Django apps

| App | Verdict | Notes |
|---|---|---|
| `core` | **REUSE** | events/errors/retry libs feed lineage emitters; keep import-linter clean |
| `ontology` | **REUSE + EXTEND** | The crown jewel: models (15), `action_executor.py` (undo!), `function_runner.py` (sandbox), `time_travel.py`, `branching.py`, `query_engine.py`, `validators.py`. M1 adds ODL/exports/interfaces; do not rewrite — extend and test |
| `governance` | **EXTEND** (heavy) | `abac.py`/`cell_security.py` real but SQL wiring incomplete (M0); markings propagation + property policies are the M1 core. `middleware.py` stays |
| `pipelines` | **EXTEND** | `transforms.py` (589 LOC) + `validator.py` are the real authoring+compute kernel; M2 adds real execution around them. Authoring survives; execution facade was correctly deleted |
| `mcp` | **EXTEND** | 80 tools real; M3 regenerates ontology-derived tools and adds the permission-filtering gateway. Hand-written `tools_core` etc. remain as "core tools" |
| `intent` | **REUSE** | NL→validated execution plans is real and feeds both the no-code builder (M4) and agent planning (M3) |
| `capsules` + `uptp_core` | **REUSE** | Signed installable agent capabilities + execution router = differentiated; sits above the M3 gateway |
| `approvals` | **EXTEND** | Becomes the HITL staging core (M3): confidence thresholds, sandbox-branch drafts |
| `llm_providers` | **EXTEND** | Multi-provider real; M3 adds routing policy, cost metering, marking-aware redaction |
| `ml_platform` | **REUSE** | Real tracking/registry/serving + MLflow-compat; train/serve emit lineage events (M1); drift stays deleted unless a partner funds real math |
| `analysis` | **REUSE** | Real stats/ML; metric scorers become evals-engine evaluators (M3) |
| `scraper` | **REUSE** | OCTOPUS 9 arms + deep research v2 real; feeds ingest lineage; a vertical pack (market intel) builds on it |
| `sensors` | **REUSE** | MQTT→DuckDB real; edge profile (M5) + industrial pack (M6) build on it |
| `ingestion` | **REUSE + EXTEND** | Emits lineage (M1); home of community connectors (M6). MySQL/S3 connector framework stays deleted |
| `streaming` | **REUSE** | Kafka paths real; the replacement story for deleted CDC |
| `sql` | **EXTEND** | Must absorb RLS/column-masking enforcement (M0); Trino+DuckDB handlers both gate-tested |
| `search` | **EXTEND** | Hash-based embeddings → real neural embeddings (M1.5 optional, 6 ew; not on critical path — move to M4 if retrieval quality blocks demos) |
| `graphql` | **REUSE** | Must pass the same policy gates as REST (M1 penetration suite covers it) |
| `dashboard_builder` | **REWRITE (incremental)** | Grows into the no-code builder (M4); current state is scaffolding + real data plumbing |
| `webhooks` | **REUSE** | HMAC real; action side-effect channel |
| `workflows` + `worker` | **REUSE** | Temporal (19/71) is the execution backbone for pipelines (M2), evals (M3), updater (M5) |
| `workspaces` | **REUSE** | Tenancy/isolation primitive reused by packs and sandbox branches |
| `notifications` | **REUSE** | HITL review notifications (M3) |
| `discovery` | **REUSE** | Catalog browsing; enriched by lineage graph (M1) |
| `features` | **REUSE** | Feature-store semantics feed evals fixtures |
| `admin_panel` | **REUSE** | Ops surface for M5 metering/updater views |

### 8.2 Non-app code

| Area | Verdict | Notes |
|---|---|---|
| `dashboard/` (27-view Lit) | **REUSE + EXTEND** | Real e2e via Playwright; add lineage view (M1), DAG run viewer (M2), object views + builder + write-back (M4) |
| `cli/` | **EXTEND** | Gains `voyant branch`, runner, updater, bundle commands |
| `sdk/` (Python/TS/Go partial) | **REGENERATE or DELETE** | M4 makes them generated artifacts; hand-maintained SDKs are drift machines — no middle ground |
| `tests/` (2,358 collected) | **REUSE + FIX** | all green (M0; live failure count on the M0.1 board); coverage floors per §6.4 |
| `infra/`, `docker/` (28 services, Helm) | **REUSE + EXTEND** | Base for updater/air-gap/edge profiles (M5); compose stays the dev truth |
| `docs/` | **REUSE (under doc-truth gate)** | v4.0 specs remain historical record; v5 specs written per subsystem in M1+; this plan is the program spine |
| `scripts/`, `Makefile`, CI | **EXTEND** | Metrics reproduction, import-linter, secret/dependency scanning (M0) |
| Removed 2026-12-08 (pipeline execution facade, CDC, CAPTCHA stack, MySQL/S3 connector framework, Ranger/Atlas/NiFi clients, Flink SQL, batch-predict, drift, Java SDK, fake widgets) | **STAY DELETED** | Any resurrection requires a design partner + ADR + real math/implementation. No exceptions |

### 8.3 The One-Page Summary

Reuse almost everything real (ontology kernel, actions/undo, Temporal, transforms, MCP, OCTOPUS, sensors, governance base). Rewrite exactly one thing incrementally (dashboard_builder → no-code builder). Build four missing subsystems for real (versioning/co-branching, computed lineage, markings propagation, evals/HITL). Keep everything fake deleted. Ship the unglamorous ops layer (signed air-gap delivery + metering) that turns the platform into a product. That is 404 engineer-weeks, 20 months with 5 engineers, and a credible claim to being the first platform where the governed decision loop is open, portable, and yours.

---

*End of plan. Change control: material changes to scope, sequencing, or the Will-Not-Build list require an ADR referenced from this document's revision history. Phase gates are contracts; calendars are forecasts.*
