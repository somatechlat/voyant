# Voyant ↔ Palantir Equivalence Reference — The Definitive Deep-Dive

**Document ID:** VOYANT-PALANTIR-EQ-4.1.0
**Status:** Active
**Version:** 4.1.0
**Date:** 2026-12-08
**Scope:** Exhaustive feature-by-feature teardown of Palantir Foundry + AIP + Gotham and the precise Voyant equivalent (or explicit gap) for every inventoried feature.
**Audience:** Voyant founders, architects, module owners, and any agent/LLM consuming Voyant architecture.
**Normative module list:** AUGUR(01) NOMOS(02) CHRONOS(03) HERMES(04) HEPHAESTUS(05) MNEMOSYNE(06) FATES(07) AEGIS(08) PYTHIA(09) CRUCIBLE(10) DELPHI(11) PRISM(12) PANTHEON(13) PHAROS(14) ARGUS(15) ARTEMIS(16) AGORA(17) FORTUNA(18).

---

## 1. Scope, Method, and Honesty Preamble

This reference is the single source of truth for how Voyant maps onto the Palantir product surface. It is written under the repository's `RULES.md` integrity contract: **no aspirational claims presented as fact, no invented APIs, no invented file paths.** Where a claim is asserted, one of two things is true and is stated inline:

1. **Voyant side** — a real file path (and, where useful, a `file:line` anchor) verified against the current tree, **or** an explicit statement that the capability is *Planned* / *Missing* and which Voyant module owns the build.
2. **Palantir side** — a citation to Palantir's public product docs, developer docs, blog, or a credible third-party analysis. Where Palantir's internals are **not public**, this document says **"Palantir-opaque — inferred from `<source>`"** and never fabricates an API shape, request payload, or object model.

**Verification method.** Voyant claims were re-verified against the live tree today (2026-12-08). Dead / removed code identified in the code audit is treated as **ABSENT** and is never listed as present. Specifically, the following were **removed** and must not be reintroduced into any comparison as "have": pipeline execution facade (authoring/validate/transforms remain), the CDC ingestion stack (real polling CDC in `apps/streaming/cdc.py` remains), CAPTCHA stack, MySQL/S3 connector framework, NiFi/Ranger/Atlas clients, Flink SQL, drift detection, the Java SDK, and fake dashboard widgets/dead components.

**A note on the "kill-shot" claims.** Several Voyant differentiators the founder highlights — most importantly portable ontology export via **OWL / JSON-LD / OSI** — are **design targets, not shipped code.** The current ontology module (`apps/ontology/`) contains no OWL/RDF/JSON-LD serializer (verified: no such symbol exists in `apps/ontology/*.py` or `apps/graphql/*.py`). This document therefore lists OWL/JSON-LD/OSI export as **Planned-in-AUGUR(01)** and frames it as the *intended* anti-lock-in kill-shot, honestly labeled as not-yet-present. Palantir has **no** documented OWL/JSON-LD ontology export at all, so when Voyant ships it the win is real — but it is a *future* win, and this document will not pretend otherwise.

**Model-binding constraint (encode this).** Voyant's agent platform is **not** built from scratch. Voyant is one of a 4-repo "Soma" stack:

- **somaAgent01** is the AGENT RUNTIME (tool-calling loop, per-tool-call authorization via OPA + SpiceDB `UnifiedGate`, human-in-the-loop approvals, LLM model broker via LiteLLM, Capsule identity, Temporal jobs).
- **somabrain** (cognitive memory: working→long-term, consolidation, online learning, neuromodulators, calibration) + **somafractalmemory** (LTM store) are the MEMORY / LEARNING layer.
- **Voyant** is the DATA-INTELLIGENCE substrate (ontology, pipelines, governance, analytics, 80 MCP tools, NL→intent, sensors, scraper).

Therefore **PYTHIA (09) binds to somaAgent01** and does **not** rebuild the agent runtime; memory/learning binds to somabrain. Voyant's unique agent-side value that stays *in Voyant* is the **80 MCP tools** (`apps/mcp/`) and the fail-closed **NL→intent engine** (`apps/intent/`). **CRUCIBLE (10)** and **DELPHI (11)** are built *on top of* the bound runtime.

**Access model (target vs. actual).** Voyant is a **headless capability backend**. **Target:** identity is managed by somaAgent01 (Keycloak OIDC) asserting both the **HUMAN** and the **AGENT/Capsule**; a user reaches Voyant only through an agent system (somaAgent01, or any MCP-speaking agent) with the relevant Voyant **module ENABLED**, and the enabled set = the capsule's `tool_policy` / `Capability` rows → the exposed MCP tools. Per-call enforcement chain: **module-enabled → RBAC → OPA → SpiceDB → data-layer (markings / RLS / column-mask)**. **Actual today (verified):** `require_permission(...)` guards ~226 REST routes and RBAC middleware is live; RLS/column-masking is enforced on the **Trino SQL path only**. But **MCP tool calls resolve no caller identity and enforce nothing** (`apps/mcp/` has zero auth code), the capsule `tool_policy` is stored but never consulted by any consumer, and the SpiceDB client (`apps/core/lib/spicedb_rbac.py`) is referenced only from tests. The full chain above is the **design target, not the current enforcement** — closing it is a M3/P6 deliverable.

---

## 2. How to Read This Reference

### 2.1 Status conventions (used in every matrix row)

| Marker | Meaning |
|--------|---------|
| **Have** | Fully present and verified in today's Voyant tree (real file path exists). Tested / wired. |
| **Partial** | Present but materially narrower than the Palantir capability (e.g. read-only, single-language, in-memory, no propagation). A real file exists. |
| **Planned-in-`X`** | Not present today. Specified as a build owned by Voyant module `X` (codename). Design intent stated. |
| **Missing** | Not present and **not** yet assigned a concrete build plan beyond a named owning module. Needs design. |

### 2.2 Palantir "surface / API" column

Records the Palantir UI application, doc page, or API surface where the feature lives. Where the exact API contract is not public, the cell reads **"Palantir-opaque"** and cites the doc that establishes the *concept* only. This reference never invents a Palantir REST/GraphQL/OSDK signature.

### 2.3 Module codenames (canonical — use these everywhere)

| # | Codename | Domain |
|---|----------|--------|
| 01 | **AUGUR** | Ontology Semantic Kernel (objects, links, interfaces, types, export) |
| 02 | **NOMOS** | Kinetic Layer — governed actions, rules, side effects, undo |
| 03 | **CHRONOS** | Orchestration (Temporal) — builds, workflows, jobs |
| 04 | **HERMES** | Integration Fabric — connectors, ingestion, CDC, streaming |
| 05 | **HEPHAESTUS** | Pipeline & Build Forge — transforms, visual pipelines, incremental build |
| 06 | **MNEMOSYNE** | Data Foundation — dataset versioning, branching, time travel |
| 07 | **FATES** | Computed Lineage & Data Health — lineage, expectations, quarantine |
| 08 | **AEGIS** | Security & Governance — markings, RBAC/ABAC, cell security, audit |
| 09 | **PYTHIA** | Agent Platform — binds somaAgent01; 80 MCP tools, NL→intent |
| 10 | **CRUCIBLE** | AI Evals & Assurance — suites, LLM-judge, experiments |
| 11 | **DELPHI** | NL Platform Operator — the "AI FDE" analogue |
| 12 | **PRISM** | Analytics & Visualization — Object Explorer, viz grammar |
| 13 | **PANTHEON** | Application Spectrum — app builders, write-back, OSDK |
| 14 | **PHAROS** | Delivery & Fleet — air-gapped CD, release channels (Apollo-class) |
| 15 | **ARGUS** | Observability — logs, metrics, traces, agent/Ontology observability |
| 16 | **ARTEMIS** | Edge & Sensor Mesh — sensors, edge inference, offline ops |
| 17 | **AGORA** | Marketplace — packaged, governed, purchasable artifacts |
| 18 | **FORTUNA** | Metering & Economics — compute-unit metering, transparent rates |

---

## 3. THE DEEP-DIVE MATRIX

> Column order throughout: **Palantir feature · What it does (deep) · Palantir surface/API · Voyant equivalent (module + evidence) · Status · Deep gap & build notes (incl. kill-shot).**

---

### PART A — FOUNDY: ONTOLOGY (Semantic + Kinetic)

Palantir's Ontology is described as "the digital twin of an organization," splitting into a **semantic layer** (object types, properties, links) and a **kinetic layer** (action types, functions, security) that governs how the twin changes [S1][S2]. Voyant's counterpart is **AUGUR (01)** for semantics + **NOMOS (02)** for kinetics, backed by `apps/ontology/`.

| # | Palantir feature | What it does (deep) | Palantir surface/API | Voyant equivalent (module + evidence) | Status | Deep gap & build notes (kill-shot) |
|---|------------------|---------------------|----------------------|----------------------------------------|--------|-------------------------------------|
| A1 | **Object types** | Schema definition of a real-world entity/event; the Ontology analogue of a "table." Maps to datasets; supports metadata, versioning, soft deletion. | Foundry Ontology → Object types [S1][S3] | AUGUR(01) — `apps/ontology/models.py:23` `ObjectType` (tenant + UUID + `version` + `deleted_at`). | **Have** | Parity. Kill-shot: export the type as OWL/JSON-LD (Planned-AUGUR) so the schema leaves Palantir-style lock-in. |
| A2 | **Properties (typed)** | Characteristics of an object type; base types, required, default, validation, value formatting, conditional formatting. | Object types → Properties [S3] | AUGUR(01) — `apps/ontology/models.py:151` `Property`, `models.py:135` `PropertyType` enum (string/int/float/bool/date/timestamp/enum/array/map/struct/geopoint). | **Have** | Parity on types/validation. Palantir's *conditional formatting* + *value formatting* are render hints → see A13. |
| A3 | **Shared properties** | A property reusable across many object types; central metadata management, consistent modeling. | Shared properties [S1][S4] | AUGUR(01) — `apps/ontology/models.py:524` `SharedProperty`. | **Have** | Direct parity (Palantir added shared properties recently; Voyant already models them). |
| A4 | **Link types / links** | Schema of a relationship between two object types (cardinality 1:1/1:N/M:N); a link is one instance. Ontology analogue of a join. | Link types [S1][S5] | AUGUR(01) — `apps/ontology/models.py:281` `LinkType`, `models.py:358` `Link`; cardinality enum `models.py:273`. | **Have** | Parity. Multi-hop traversal available in `apps/ontology/services.py` (`traverse`). |
| A5 | **Interfaces (polymorphism)** | An Ontology type describing the shape/capabilities of object types; enables polymorphic modeling across types sharing a shape, plus interface link types and interface action constraints. | Interfaces [S1][S6] | AUGUR(01) — `apps/ontology/models.py:424` `Interface`. | **Partial** | Model exists; Palantir also ships *interface link types* + *interface action-type constraints* [S6]. Extend AUGUR so NOMOS actions can be declared against an interface, not only a concrete type. |
| A6 | **Structs (nested composites)** | Composite value types with main fields, automapping from source, shared-property support; used for nested property values. | Structs [S1] | AUGUR(01) — `apps/ontology/models.py:483` `StructType`. | **Partial** | Model present. Palantir's *automapping* and *main-field designation* are authoring conveniences → build in AUGUR authoring UX. |
| A7 | **Value types (domain constraints)** | Reusable domain-specific value constraints with versions and permissions (e.g. currency, units, ranges). | Value types [S1] | AUGUR(01) — `apps/ontology/models.py:572` `ValueType`. | **Partial** | Model present; Palantir adds *value-type versions* and *value-type permissions* [S1]. Add versioning + per-value-type authz in AUGUR/AEGIS. |
| A8 | **Derived properties / property reducers** | Properties computed from other properties or from linked objects (reducers aggregate across links); maintained by the platform. | Derived properties [S1][S3] | AUGUR(01) — computed via `Function` (`models.py:734`) + `apps/ontology/query_engine.py`. | **Partial** | Voyant computes derived values through functions; Palantir's declarative *property reducers* (auto-aggregation across a link) are a spec-level convenience → add a reducer DSL to AUGUR. |
| A9 | **Object sets / Object Set Service** | Collections of object instances; query, filter, aggregate, search, with limits/limitations documented at scale. | Object Explorer / OSS [S1][S3] | AUGUR(01) — `apps/ontology/query_engine.py`; object CRUD + batch in `apps/ontology/services.py`. | **Partial** | Functional; Palantir's OSS is a dedicated high-scale service with published limitations [S1]. Scale-test AUGUR's object-set path and document limits like Palantir. |
| A10 | **Object history / user-edit history** | Per-object edit history; tracks who changed what and when; can be enabled per object type. | Object edits → user edit history [S1] | AUGUR(01)+NOMOS(02) — `apps/ontology/action_executor.py:33` `ActionExecution` stores `previous_values` snapshot for undo + audit. | **Partial** | Undo snapshots give before-state; Palantir's full per-object timeline view is a UI/lineage surface → expose via FATES(07) + PRISM(12). |
| A11 | **Action types (kinetics)** | The schema of a set of edits to objects/properties/links a user can make at once, plus side effects on submission. The core of "write" in the Ontology. | Action types [S2] | NOMOS(02) — `apps/ontology/models.py:621` `ActionType`; executor `apps/ontology/action_executor.py:153` `ActionExecutor`. | **Have** | Parity on core. See A12–A16 for the kinetics sub-features. |
| A12 | **Action parameters + validation** | Typed params, defaults, dropdown filtering, per-parameter validation and overrides; scale/property limits. | Action types → Parameters [S2] | NOMOS(02) — `action_executor.py:247` `validate_params`, param schema on `ActionType`. | **Have** | Palantir's *dropdown security* (parameter dropdowns must not leak unauthorized objects) [S2] → enforce in AEGIS(08) on any enum-backed param. |
| A13 | **Submission criteria** | Pre-conditions that must hold before an action can be submitted (validation beyond params — e.g. state machine guards). | Submission criteria [S2] | NOMOS(02) — `action_executor.py:295` `check_rules` (pre/post conditions on `ActionType.rules`). | **Partial** | Rule engine exists; Palantir exposes a richer criteria authoring surface → extend NOMOS rules DSL + surface in PANTHEON(13). |
| A14 | **Action side effects** | On submission: send notifications, fire webhooks, trigger scheduled builds, upload media/attachments. | Action types → Side effects [S2] | NOMOS(02) — `action_executor.py:343` `execute_side_effects`; webhooks `apps/webhooks/` (HMAC); notifications `apps/notifications/`. | **Have** | Notifications + HMAC webhooks verified. Palantir's *trigger scheduled build* side effect maps to CHRONOS(03) — wire an action→build trigger. |
| A15 | **Action undo / revert** | Revert a previously submitted action; supports undo rules and full property revert. | Action reverts [S2] | NOMOS(02) — `action_executor.py:391` `undo`, with `undo_rules` fallback to full revert; guards on `already_undone`/`not_undoable`. | **Have** | Direct parity — a genuine NOMOS strength. |
| A16 | **Function-backed actions / batched execution** | Actions whose body is code (a Function), executed singly or batched; enables complex multi-object writes. | Function-backed actions [S2] | NOMOS(02)+AUGUR(01) — `ActionType` can reference `Function`; `apps/ontology/function_runner.py`. | **Partial** | Single-execution path verified; Palantir's *batched execution* [S2] is an explicit mode → add batch executor to NOMOS. |
| A17 | **Action permissions (read/write authz)** | Per-action-type read and write authorizations; consistency/isolation guarantees on writes. | Permissions / read-write auth [S2] | AEGIS(08) — `default_permission_check` in `action_executor.py:126`; RBAC/ABAC in `apps/governance/`. | **Partial** | Hook exists; Palantir publishes *consistency & isolation* semantics and *conflict-error debugging* [S2] → document NOMOS write isolation and surface conflict errors. |
| A18 | **Action log & action metrics** | Immutable log of every action submission + operational metrics (counts, latency, failures). | Action log / metrics [S2] | NOMOS(02)+AEGIS(08) — `ActionExecution` records + `apps/core` `AuditLog`. | **Have** | Log = Have. *Metrics* (aggregated action telemetry) → expose via ARGUS(15). |
| A19 | **Functions (server-side code)** | Code-based logic (Python / TypeScript) taking objects/object-sets as input, returning output; natively Ontology-integrated; versioned, monitored, permissioned; supports ontology edits, staged writes, streaming, deployed mode, unit testing. | Functions [S7] | AUGUR(01) — `apps/ontology/models.py:734` `Function`; runner `apps/ontology/function_runner.py:138` `FunctionRunner` (sandboxed subprocess, Python + TypeScript, input/output validation, version-keyed cache). | **Partial** | **Sandboxed Python + TS runner is real and a strong base.** Gap vs Palantir [S7]: function *versioning/aliases*, *monitoring + telemetry*, *staged writes*, *streaming functions*, *deployed functions*, *unit-test harness with stub objects*. Build these in AUGUR + CHRONOS + ARGUS. |
| A20 | **Functions on objects / custom aggregation** | Functions invoked against a specific object or to compute a custom aggregation across an object set. | Functions on objects [S7] | AUGUR(01) — `function_runner.py` executes with typed input validated against `Function` I/O schema. | **Partial** | Runner is generic; Palantir's "functions on objects" *binding* + *custom aggregation* registration → add object-bound function metadata in AUGUR. |
| A21 | **Language models inside Functions** | Functions can call LLMs natively (model aliases, function interfaces); grounding data comes from the Ontology. | Functions → Models [S7] | PYTHIA(09) — LLM access via somaAgent01 model broker (LiteLLM); Voyant's `apps/llm_providers/`. | **Planned-in-PYTHIA** | Voyant deliberately routes LLM calls through somaAgent01's broker rather than embedding them in Functions. Bind AUGUR `Function` → broker call as a governed tool. |
| A22 | **Object-type metadata: type classes, statuses, visibility** | Classification metadata (`type classes`), lifecycle `statuses`, and `visibility` controlling how types surface in apps. | Metadata [S1] | AUGUR(01) — partial: `ObjectType` carries description/version/soft-delete; no `type classes`/`statuses`/`visibility` fields yet. | **Planned-in-AUGUR** | Add three metadata facets to `ObjectType` to match [S1]; drive PRISM(12) rendering off them. |
| A23 | **Render hints / display & conditional formatting** | UI hints: how a property/type renders (icon, color, formatting, conditional formats) across every Ontology app. | Render hints / value formatting [S1][S3] | AUGUR(01)+PRISM(12) — not yet modeled (no render-hint field on `Property`/`ObjectType`). | **Planned-in-AUGUR** | Store render hints on the type/property and have PRISM(12)/PANTHEON(13) consume them so one definition drives all app surfaces (Palantir's "write once, render everywhere"). |
| A24 | **Time-series & geospatial facets** | Objects can carry time-series (events, thresholds) and geospatial (points/lines/polygons/tracks) facets consumed by Map/Vertex/Quiver. | Map / Vertex time & geo [S8] | AUGUR(01)+PRISM(12)+ARTEMIS(16) — `PropertyType` includes `geopoint`; sensors stream time-series to DuckDB (`apps/sensors/`). | **Partial** | Geo type + sensor time-series exist; Palantir's first-class *time-series object* + *track/moving-object* modeling → add geo/TS facets to AUGUR and render in PRISM map view. |
| A25 | **Ontology scenarios / what-if** | Temporary or persisted scenarios that apply hypothetical edits on a snapshot, compare impact, and merge approved scenarios; usable via OSDK. | Ontology scenarios [S1] | AUGUR(01) — `apps/ontology/scenarios.py` (create/compare/merge, `has_breaking_changes`, base-snapshot diff). | **Have** | Parity on core what-if + merge. Palantir also has *Vertex scenarios* (graph-embedded) and *OSDK scenario* access [S1] → expose scenarios over MCP/OSDK. |
| A26 | **Ontology branching (schema)** | Git-like branch of the Ontology schema for experimentation, with diff, merge-with-conflict-detection, and branch lifecycle. | Branching the ontology [S1] | AUGUR(01) — `apps/ontology/branching.py` (`create_branch`, `diff`, `merge`, conflict detection, `active/merged/abandoned`). | **Have** | Parity on *schema* branching. **Note:** this is schema-level; dataset *data* co-branching is a separate MNEMOSYNE gap (Part B). |
| A27 | **Object permissioning / restricted-view-backed types** | Object-level security policies, restricted-view backing, multi-datasource objects (MDOs). | Object permissioning [S9] | AEGIS(08) — `apps/governance/cell_security.py` (row×column×row-condition decisions), `apps/governance/abac.py` (deny-overrides). | **Partial** | Cell + ABAC present; Palantir's *restricted-view-backed object types* and *MDOs* → design in AEGIS + MNEMOSYNE (a type whose objects are assembled across sources under one policy). |

**Part A count: 27 features.** Have 11 · Partial 13 · Planned 3 · Missing 0.

---

### PART B — FOUNDY: DATA & PIPELINES

Foundry's data layer treats data like source control: datasets are versioned and branchable, tied to code branches through the build system [S10][S11]. Pipeline Builder provides a visual DAG; `@transform`/code pipelines provide pro-code; both feed the same dataset graph. Voyant maps this to **HEPHAESTUS (05)** (pipelines/builds), **MNEMOSYNE (06)** (versioning/branching), **HERMES (04)** (connectors/ingestion), orchestrated by **CHRONOS (03)**.

| # | Palantir feature | What it does (deep) | Palantir surface/API | Voyant equivalent (module + evidence) | Status | Deep gap & build notes (kill-shot) |
|---|------------------|---------------------|----------------------|----------------------------------------|--------|-------------------------------------|
| B1 | **Datasets** | The fundamental data asset; columnar, typed, backs object types; every change accumulates as a version. | Data integration [S10] | MNEMOSYNE(06)+HERMES(04) — Postgres + DuckDB + Trino + Iceberg/MinIO (read path `apps/ontology/time_travel.py:312` via Trino `$snapshots`). | **Have** | Core present. Palantir's "every dataset change accumulates as a version" [S11] is the *transactional versioning* gap → see B3. |
| B2 | **Transaction versioning / data versioning** | Each dataset write is a transaction with a version; supports reproducible reads and rollback. | Builds / versioning [S10][S11] | MNEMOSYNE(06) — **Partial:** Iceberg snapshot versioning via `apps/ontology/time_travel.py:93` `TimeTravelService` (snapshot list/diff/query). | **Partial** | Iceberg tables get real snapshot versioning; **not** all datasets are transactionally versioned. Extend MNEMOSYNE to version every governed dataset, not only Iceberg-backed ones. |
| B3 | **Dataset branching + branch-fallback** | Branch a dataset like git: iterate on data/pipeline without touching main; validate; merge. "Branch-fallback" lets a branch read from main where it has no override. | Branching [S10][S11] | MNEMOSYNE(06) — **Partial:** in-memory branching/scenarios (`apps/ontology/branching.py`, `scenarios.py`). | **Partial** | Today's branching is **schema + in-memory**; Palantir's is **data-plane** with read-fallback. Build persistent MNEMOSYNE dataset branches (Iceberg branch/tag + fallback read path). **Kill-shot when done:** open, engine-agnostic branching. |
| B4 | **Data + code co-branching** | Tie a data branch to a code (Git) branch via the build system; a branch build uses that branch's code AND that branch's data. | Builds / code-repo binding [S10][S11] | HEPHAESTUS(05)+MNEMOSYNE(06) — **MISSING today.** | **Planned-in-HEPHAESTUS** | This is a **flagship gap**. Voyant must bind a Git ref ↔ dataset branch in CHRONOS(03) builds so a per-branch build reproduces exactly. Beats Palantir by making the binding open (any Git + any engine) rather than Foundry-locked. |
| B5 | **Per-branch builds & merge tooling** | Each branch builds independently; merge tooling reconciles data/schema changes before landing to main. | Branching / merge [S10] | HEPHAESTUS(05)+MNEMOSYNE(06) — schema merge exists (`branching.py` `merge`); data merge **Missing**. | **Partial** | Schema-merge + conflict detection is real. Data-merge tooling (three-way dataset merge) → design in MNEMOSYNE. |
| B6 | **Pipeline Builder (visual DAG)** | Low-code visual authoring of transform DAGs; branches, transforms, outputs (datasets, files, virtual tables, Ontology components); collaborative branches. | Pipeline Builder [S12] | HEPHAESTUS(05) — authoring/validate/transforms remain (execution facade removed). | **Planned-in-HEPHAESTUS** | Voyant retains *transform authoring + validation* but **removed the fake execution facade** (honest). Rebuild a *real* DAG executor over DuckDB/Trino and a visual editor in PANTHEON(13). |
| B7 | **`@transform` code pipelines (pro-code)** | Decorator-based Python/Scala transforms producing datasets; the pro-code twin of Pipeline Builder; same dataset graph. | Code repositories / transforms [S10] | HEPHAESTUS(05) — transform authoring present. | **Partial** | Voyant keeps transform definitions; Palantir's `@transform` decorator + build integration → formalize a HEPHAESTUS transform API keyed to CHRONOS builds. |
| B8 | **Code Workbooks / Repositories + Git binding** | Code repos and notebooks bound to Foundry Git; one active developer per branch; VS Code integration for Functions. | Code repositories [S10][S7] | CHRONOS(03)+HEPHAESTUS(05) — Git-backed authoring; **notebooks Missing**. | **Partial** | Git binding concept present; Palantir's hosted *Code Workbooks* + *Function VS Code* experience → notebooks are an explicit Voyant gap (see B18). |
| B9 | **Incremental build / build cache** | Only rebuild what changed; caches intermediate dataset state across builds for speed. | Builds [S10] | HEPHAESTUS(05)+CHRONOS(03) — **Partial/Planned.** | **Planned-in-HEPHAESTUS** | Design content-addressed incremental build in CHRONOS (hash inputs/transforms → reuse). A place Voyant can beat Palantir by being engine-portable and inspectable. |
| B10 | **Streaming pipelines** | Continuously ingest/transform streaming data into datasets/objects; funnel streaming for indexing. | Data integration / streaming [S10][S13] | HERMES(04) — real polling CDC `apps/streaming/cdc.py` (bounded snapshot + polled changes → Kafka `voyant.cdc.v1` events) + `apps/streaming/workflow.py`. | **Partial** | **Real polling CDC is present** (the fake CDC stack was removed). Gap: true log-based CDC and streaming transforms → HERMES(04). |
| B11 | **Data Connection (agent + REST ingress)** | Ingress topology: agent-based, REST, JDBC connectors pulling from external systems into Foundry. | Data Connection [S14] | HERMES(04) — ingestion `apps/ingestion/`, Airbyte/connector integrations. | **Partial** | Core ingestion present; Palantir's *Data Connection Agent* (on-prem pull agent) → design a HERMES edge agent (relates to ARTEMIS 16). |
| B12 | **Connectors / Magritte signed plugins** | Extensible, signed plugin framework for 200+ connectors; signed plugins for supply-chain safety. | Data Connection / connectors [S14][S15] | HERMES(04) — **Partial;** MySQL/S3 connector framework **removed** (was fake). | **Partial** | Voyant has real ingestion but **no signed-plugin connector framework**. Build HERMES connector SDK with signature verification (a governance kill-shot: *provable* connector provenance). |
| B13 | **HyperAuto (SDDI) semantic packages** | Smart Data-Driven Integration: automated SAP (ECC/S4HANA) and enterprise-source semantic packages with orchestrated replication (SLT for streaming). | HyperAuto [S16] | HERMES(04) — **MISSING.** | **Planned-in-HERMES** | Certified SAP-class connectors are an explicit Voyant gap. Do **not** claim parity. Long-term: partner/AGORA(17) for certified packages. |
| B14 | **Data expectations (build-failing)** | Declare expectations on dataset columns; failures can fail the build / quarantine rows. | Data health / expectations [S17] | FATES(07)+MNEMOSYNE(06) — `apps/ontology/quality_scorer.py` (quality scoring). | **Partial** | Quality scoring exists; Palantir's *build-failing expectations* + *quarantine* → wire quality checks into CHRONOS builds (fail/ quarantine) in FATES(07). |
| B15 | **Virtual tables / outputs** | Pipeline outputs can be datasets, files, virtual tables, or Ontology components. | Pipeline Builder outputs [S12] | HEPHAESTUS(05) — dataset/file/Trino outputs. | **Partial** | *Virtual tables* (logical views without materialization) → add as a HEPHAESTUS output type over Trino. |
| B16 | **Connectors to Ontology (funnel indexing)** | Batch and streaming funnel pipelines that index source data into Ontology objects; direct datasources. | Object indexing [S13] | AUGUR(01)+HERMES(04) — object ingest via `apps/ingestion/`, `apps/ontology/services.py` batch/upsert. | **Have** | Ingest→object path is real. Palantir's *funnel batch vs funnel streaming* distinction → model as two HERMES indexing modes. |
| B17 | **Scheduling / builds orchestration** | Scheduled builds, release process, branching best-practices enforced by the platform. | Building pipelines / schedules [S10] | CHRONOS(03) — Temporal workflows `apps/worker/workflows/*` (ingest, profile, quality, analyze, etc.). | **Have** | Temporal orchestration is a genuine Voyant strength (durable, replayable). Kill-shot: open Temporal vs Palantir's opaque scheduler. |
| B18 | **Notebooks / Code Workbooks** | Interactive notebooks bound to data/code versioning. | Code repositories [S10] | — **MISSING.** | **Missing** | Explicit gap. Candidate: host a governed notebook runtime in PANTHEON(13) with MNEMOSYNE version-binding. |
| B19 | **One-call source→insight pipeline** | (Voyant-native capability, no Palantir 1:1.) Single call runs ingest→profile→quality→analyze with artifacts. | — (Voyant differentiator) | CHRONOS(03)+HEPHAESTUS(05) — `apps/analysis/api.py:75` `analyze` → Temporal `AnalyzeWorkflow` (DuckDB + sklearn). | **Have** | **Kill-shot:** a single agent-callable analyze that Palantir has no direct equivalent for (Palantir splits across Pipeline Builder + Quiver + models). |
| B20 | **ML tracking / registry / serving (MLflow-compat)** | Track experiments, register models, serve predictions; MLflow-compatible API. | Model integration [S18] | Voyant `apps/ml_platform/` — `api.py:162` register, `api.py:494` `/predict`, `api.py:532` `/predict-batch`, `mlflow_api.py` (MLflow-compatible). | **Have** | Real model registry + real-time + batch serving. Palantir's *Model Studio* fine-tuning → see F-part. |
| B21 | **Data versioning "time travel"** | Query a dataset/table as of a prior version; diff between versions; list versions. | Builds / versioning [S11] | MNEMOSYNE(06) — `apps/ontology/time_travel.py:160` `query_by_version` (`FOR SYSTEM_VERSION AS OF`), `:249` `diff_versions` (`CHANGES BETWEEN VERSION…AND…`), `:325` `list_versions` (Iceberg snapshots). | **Have** | Real Iceberg time-travel SQL — strong. Kill-shot: standard SQL time-travel that works across engines vs Foundry's closed version store. |
| B22 | **Pipeline Builder transforms library (Faster/DataFusion)** | Large library of visual transforms (aggregate-on-condition, etc.); Palantir moved "Faster pipelines" (DataFusion-backed) to default for new pipelines. | PB transforms [S19] | HEPHAESTUS(05) — transform authoring/validate remain. | **Partial** | Voyant keeps transforms but not the full visual library; port the highest-value transforms to HEPHAESTUS and note Palantir's DataFusion direction [S19] (Voyant already uses DuckDB/Trino — comparable engine choice). |

**Part B count: 22 features.** Have 6 · Partial 11 · Planned 4 · Missing 1.

---

### PART C — FOUNDY: SECURITY & GOVERNANCE

Palantir's security is layered: **Markings** (mandatory, propagate through derivation), **CBAC** (classification-based, clearance-driven), **object/property security policies** (cell-level), and discretionary **roles/RBAC**, plus marking allowlists that gate what LLMs may see [S20][S21][S22]. Voyant's counterpart is **AEGIS (08)**, which today provides RBAC + ABAC (deny-overrides) + cell-level security + RLS/column-masking wired into `/sql/query`, with audit middleware.

| # | Palantir feature | What it does (deep) | Palantir surface/API | Voyant equivalent (module + evidence) | Status | Deep gap & build notes (kill-shot) |
|---|------------------|---------------------|----------------------|----------------------------------------|--------|-------------------------------------|
| C1 | **Markings (mandatory)** | Data-categorization labels restricting visibility; a user must hold **every** marking on a resource to read it; apply to datasets, transactions, files, columns. | Security → Markings [S20][S22] | AEGIS(08) — partial: marking concepts referenced; data-layer controls in `apps/governance/`. | **Partial** | Voyant has ABAC/cell/RLS but not a first-class *mandatory marking* lattice. Model markings in AEGIS as a set-intersection ("hold-all") model to match [S22]. |
| C2 | **Marking propagation through derivation** | A dataset built from a marked input **inherits** the marking on its transactions; a CBAC-tagged column keeps its classification when copied downstream. | Access-control propagation [S21] | AEGIS(08)+FATES(07) — **MISSING (explicit gap).** | **Planned-in-AEGIS** | **Flagship security gap.** Voyant must propagate markings along FATES(07) lineage so derivations inherit labels. This is a core "security that propagates" kill-shot when built — do it *by construction* on the lineage graph. |
| C3 | **CBAC (classification-based access)** | Classification markings require the user to hold a clearance/classification to access; distinct from mandatory markings. | CBAC [S20][S22] | AEGIS(08) — **Partial.** | **Planned-in-AEGIS** | Add a clearance lattice alongside mandatory markings; evaluate in the same AEGIS decision point as ABAC. |
| C4 | **Object / property security policies (cell-level)** | Control access at object × property (and row) granularity; individual cells can be allowed/masked/denied based on viewer + row data. | Object security policies / property markings [S20][S9] | AEGIS(08) — `apps/governance/cell_security.py:48` `CellSecurityPolicy` (table×column, `row_condition` with `$viewer.*`, `allow/mask/deny`, `mask_value`); engine `CellSecurityEngine.evaluate_cell_access`. | **Partial** | Policy model + engine are real and row-condition-aware, **but not enforced on any data path** — the only caller is the manual `/cell-security/check` API (`apps/governance/api_cell_security.py`). SQL/GraphQL/MCP/serialization do not consult it. To reach parity the engine must gate the query/object-serialization layer. |
| C5 | **Discretionary RBAC / roles** | Role-based access granted at Ontology level or per-resource (types, links, actions). | Ontology permissions / roles [S1] | AEGIS(08) — RBAC in `apps/governance/`; `require_permission(...)` guards across `apps/*/api.py`. | **Have** | Parity. Voyant adds ABAC deny-overrides on top (below). |
| C6 | **ABAC (attribute-based policy)** | Policies evaluate subject/resource/environment attributes; deny-overrides combining. | (Palantir-opaque — inferred from policy model [S9]) | AEGIS(08) — `apps/governance/abac.py:50` `ABACPolicy`, `:175` deny-overrides evaluation (`ABACEngine.evaluate`). | **Partial** | Explicit, inspectable ABAC engine (deny-overrides) — but **no enforcement point on data paths**; only its own helper + governance API call it. Once wired into SQL/GraphQL/MCP it is arguably more transparent than Palantir's opaque policy store. |
| C7 | **Marking allowlists for LLM** | Admins restrict which marked data LLMs can see via an allowlist of approved mandatory markings; the check runs at token level across the whole session, and AIP **rejects** the request if any marking is outside the allowlist. | Control LLM data access with Markings [S23][S24] | AEGIS(08)+PYTHIA(09) — **MISSING (explicit gap).** | **Planned-in-AEGIS** | Model the exact semantics in [S23]: check **all** mandatory markings on the request token, reject if any is off-allowlist. Apply in the somaAgent01 broker path before any LLM call. Kill-shot: open, auditable marking gate for *any* MCP agent, not just AIP. |
| C8 | **Access-control propagation to exports** | When data is exported (download, share), its markings/access controls travel with it; removal requires review. | Access-control propagation / remove-markings [S21] | AEGIS(08) — **MISSING.** | **Planned-in-AEGIS** | Explicit gap. Tie export controls to FATES(07) lineage + AEGIS markings so exports carry policy. Palantir even has *marking-removal review* [S21] — mirror it. |
| C9 | **Scoped sessions / service identities** | Scoped, least-privilege sessions and service identities (e.g. for PHI isolation). | Security / service identities [S22] | AEGIS(08)+PYTHIA(09) — Capsule identity via somaAgent01; per-tool-call authz (OPA + SpiceDB `UnifiedGate`). | **Partial** | Capsule/tool-scoped authz is real (Soma access model). Palantir's *scoped platform sessions* → formalize a scoped-session token in AEGIS. |
| C10 | **Audit trail** | Immutable, structured audit of access + mutations. | Security / audit [S22] | AEGIS(08) — `apps/governance/middleware.py:93` `_log_audit_event` (structured `voyant.audit` log + best-effort `AuditLog` DB row). | **Have** | Parity. Ensure every MCP tool call emits an audit event (PYTHIA 09 → AEGIS 08). |
| C11 | **Encryption** | Data encrypted at rest/in transit; platform-managed keys. | Security [S22] | Infra (`docker/`, `infra/`) — transport encryption; at-rest via MinIO/Postgres. | **Partial** | Platform-level encryption is delegated to infra; Palantir markets managed encryption → document Voyant's encryption boundary explicitly in AEGIS. |
| C12 | **Data contracts / quality gates** | Governance policies can validate requests against data contracts; violations enforced. | (Palantir-opaque — inferred [S17]) | AEGIS(08) — `apps/governance/middleware.py:158` `_check_data_contracts`, `:227` `_validate_request_against_contract`. | **Have** | Voyant ships request-vs-contract validation in middleware — a real, testable control. |
| C13 | **Release management / global branching** | Manage promotion of changes across environments with global branch state. | Product delivery / release [S25] | PHAROS(14)+MNEMOSYNE(06) — **MISSING (Apollo-class).** | **Planned-in-PHAROS** | See Part H (Apollo). |
| C14 | **PII detection** | Detect PII in data so it can be governed/scanned. | (AIP Document Intelligence / sensitive-data scanning [S26]) | AUGUR(01) — `apps/ontology/pii_detector.py` (PII detection) + `PIIDetection` model `models.py:851`. | **Partial** | Detection is real; **propagation of PII labels** downstream is the gap (ties to C2). Build PII→marking→lineage propagation in AEGIS+FATES. |
| C15 | **Sensitive-data scanning w/ propagation** | Scan documents/data for sensitive data and propagate labels through derivation. | AIP Document Intelligence [S26] | AEGIS(08)+AUGUR(01) — **Partial** (scan yes, propagation no). | **Partial** | Merge PII scanning (AUGUR) with marking propagation (C2, Planned) to reach Palantir parity. |
| C16 | **Multi-tenancy isolation** | Hard isolation between tenants/orgs. | (Palantir-opaque — org model [S22]) | AEGIS(08) — `TenantModel` on every governance/ontology model (`tenant_id`). | **Have** | Every model is tenant-scoped — strong, structural isolation. |

**Part C count: 16 features.** Have 6 · Partial 5 · Planned 5 · Missing 0.

---

### PART D — FOUNDY: LINEAGE & HEALTH

Palantir ships two lineage surfaces: **Monocle / Data Lineage** (how data flows across datasets, objects, actions, apps) and **Workflow Lineage** (the dependency graph of objects, actions, functions, trained models within workflows) [S27][S28]. Voyant's counterpart is **FATES (07)** — computed lineage + data health.

| # | Palantir feature | What it does (deep) | Palantir surface/API | Voyant equivalent (module + evidence) | Status | Deep gap & build notes (kill-shot) |
|---|------------------|---------------------|----------------------|----------------------------------------|--------|-------------------------------------|
| D1 | **Data lineage (Monocle)** | Interactive view of how data flows dataset→dataset through the platform; holistic flow graph. | Data Lineage [S27] | FATES(07) — `apps/governance/models.py:88` `LineageNode` (declared model); `apps/governance/lib/lineage.py:86` `LineageGraph` is **in-memory, not persisted**; `voyant.lineage` MCP tool (`apps/mcp/tools_catalog.py:43`) **delegates to an external DataHub**. | **Partial** | Declared lineage model + a demo graph + external DataHub delegation exist — but **nothing computes or persists lineage** here. Palantir's *computed-by-construction* lineage (auto-derived from every build/write) is the gap → see D2. |
| D2 | **Computed lineage (by construction)** | Lineage is automatically recorded whenever a component reads/writes; no manual declaration; forms a dependency graph. | Workflow Lineage [S28] | FATES(07) — **MISSING (explicit gap).** | **Planned-in-FATES** | **Flagship gap + kill-shot.** Voyant should compute lineage by construction from CHRONOS(03) build + NOMOS(02) action + PYTHIA(09) tool events — *including agent and eval activity*, which Palantir does not fully cover. |
| D3 | **Workflow/dependency lineage** | Graph spanning Ontology resources (objects, actions, functions, trained models) showing dependencies; jump-to-graph (`Cmd+I`). | Workflow Lineage [S28] | FATES(07) — **Partial** (dependency graph concept via `LineageNode`). | **Partial** | Extend FATES to track *function* and *model* nodes (not just data) so the dependency graph matches [S28]. |
| D4 | **Object → action → app lineage** | Lineage extends from datasets to objects to actions to the apps that use them. | Data + Workflow lineage [S27][S28] | FATES(07)+NOMOS(02) — `ActionExecution` links actions to objects. | **Partial** | Capture app-consumption edges (PANTHEON 13) into FATES so the full dataset→app chain is computed. |
| D5 | **Data expectations** | Declarative expectations on data; violations fail builds / flag rows. | Data health [S17] | FATES(07) — `apps/ontology/quality_scorer.py`. | **Partial** | Scoring exists; wire as build-failing expectations in CHRONOS (see B14). |
| D6 | **Quarantine** | Rows failing expectations are quarantined (isolated) rather than silently dropped. | Data health [S17] | FATES(07) — **MISSING.** | **Planned-in-FATES** | Add a quarantine store + review UI; a place to beat Palantir by making quarantine inspectable via MCP. |
| D7 | **Health-colored lineage** | Lineage graph nodes/edges colored by health/quality status. | Data health / lineage [S17][S27] | FATES(07)+PRISM(12) — **MISSING.** | **Planned-in-FATES** | Render quality score (`quality_scorer.py`) onto the FATES lineage graph in PRISM. |
| D8 | **Alerting / monitors** | Condition-based monitors on objects/data that notify or trigger actions. | Object Monitors [S29] (Sunset) / alerting | ARGUS(15)+NOMOS(02) — notifications `apps/notifications/`, webhooks. | **Partial** | Notification/webhook plumbing is real; Palantir's *object monitors* (condition→notify/act) are sunset [S29] but the pattern remains → build FATES health-alerts on the notifications bus. |
| D9 | **Lineage → eval results** | Eval run results can be written to datasets and appear in lineage. | AIP Evals results→dataset [S30] | CRUCIBLE(10)+FATES(07) — **MISSING.** | **Planned-in-CRUCIBLE** | When CRUCIBLE ships, record eval runs as lineage nodes (an agent-era lineage edge Palantir lacks). |
| D10 | **Data-flow impact analysis** | See downstream impact of a schema/data change. | Data Lineage [S27] | FATES(07) — **Partial** (traversal in `services.py` + `LineageNode`). | **Partial** | Provide a first-class "impact of change" query over FATES lineage. |

**Part D count: 10 features.** Have 0 · Partial 6 · Planned 4 · Missing 0.

---

### PART E — FOUNDY: APPS & ANALYTICS

Palantir's app surface spans **Workshop** (no-code object apps with write-back), **Slate** (low-code custom HTML/CSS/JS apps), **Object Views** (per-object hubs), and analytics tools **Quiver** (object/time-series analysis), **Contour** (top-down large-dataset analysis), **Vertex** (graph), **Map**, plus the **OSDK** (TS/Python/Java + OpenAPI) [S31][S32][S33]. Voyant maps this to **PRISM (12)** (analytics/viz) and **PANTHEON (13)** (app spectrum + SDKs).

| # | Palantir feature | What it does (deep) | Palantir surface/API | Voyant equivalent (module + evidence) | Status | Deep gap & build notes (kill-shot) |
|---|------------------|---------------------|----------------------|----------------------------------------|--------|-------------------------------------|
| E1 | **Workshop (no-code object apps)** | Build operational apps on Ontology objects with **write-back** (apply actions), for low-to-moderate complexity; embeddable modules (map, graph, Quiver widgets). | Workshop [S31][S32] | PANTHEON(13) — Playwright-validated Lit dashboard (`dashboard/`, 26 views). | **Partial** | Voyant's dashboard is **read-only** today. Palantir Workshop's *governed write-back* (actions from the UI) is the gap → see E2. |
| E2 | **Governed write-back from apps** | Apps can apply Ontology actions (create/edit objects) under the same permissions/submission-criteria as any other path. | Workshop / Actions [S2][S32] | PANTHEON(13)+NOMOS(02) — **MISSING (dashboards read-only).** | **Planned-in-PANTHEON** | **Flagship gap.** Wire PANTHEON write widgets → NOMOS `ActionExecutor` so all writes are governed, undoable, audited. Kill-shot: the write path is the *same* governed action engine agents use. |
| E3 | **Slate (low-code apps)** | Extensible app framework with custom HTML/CSS/JS for bespoke/branded/public-facing apps. | Slate [S31][S32] | PANTHEON(13) — **MISSING.** | **Planned-in-PANTHEON** | Voyant's Lit + SDKs can host a Slate-class custom-app layer; expose governed data via OSDK-equivalent (E12). |
| E4 | **Object Views (full/panel/configured)** | Central hub per object: key info, linked objects, metrics, dashboards, apps; versioned + branchable. | Object Views [S1][S34] | PRISM(12) — **Partial** (dashboard table/detail views). | **Partial** | Add a per-object "hub" view in PRISM driven by AUGUR render hints (A23). |
| E5 | **Object Explorer** | Search, filter, pivot to linked objects, compare object sets, charts, save explorations/lists, apply actions; SQL analysis. | Object Explorer [S35] | PRISM(12) — **Partial** (search/table; `apps/search/`). | **Partial** | Port Object Explorer interactions (pivot-to-linked, compare-sets, saved explorations) into PRISM on top of AUGUR object sets. |
| E6 | **Quiver (object/time-series analytics)** | Analyze Ontology objects and time series; interactive analysis boards. | Quiver [S32] | PRISM(12) — **Partial** (analytics views; `apps/analysis/`). | **Partial** | Build object/time-series analysis boards in PRISM; reuse one-call analyze (B19) as the engine. |
| E7 | **Contour (top-down large-dataset analysis)** | Top-down analysis of large datasets outside the object model (aggregate, pivot, drill). | Contour [S32] | PRISM(12)+SQL — `apps/sql/` (Trino/DuckDB query). | **Partial** | Voyant has governed SQL (`/sql/query` with RLS/column-mask) — a strong base for a Contour-class tool. |
| E8 | **Visualization grammar / pivots / maps / timelines** | Declarative viz grammar; pivots, maps, timelines across analytics tools. | Map / viz [S8][S32] | PRISM(12) — `dashboard/` Lit views; geo type in AUGUR. | **Partial** | Palantir ships a broad viz grammar (Map tracks, choropleths, timelines [S8]) → grow PRISM grammar; the geo/TS facets (A24) enable map/timeline. |
| E9 | **Vertex (graph visualization)** | Interactive object-relationship graphs; saved "search around"; templates; media layers; diagrams. | Vertex [S36] | PRISM(12) — **MISSING** (no graph viz today). | **Planned-in-PRISM** | Add a graph view (Sigma.js/D3) over AUGUR links + `traverse`; a visible, high-impact UI gap. |
| E10 | **Embeddable parameterized dashboards** | Dashboards embeddable in other apps with parameters and cross-filtering; global identifiers cross-link apps. | Dashboards / embed [S32] | PANTHEON(13) — **Partial** (Lit dashboard, Playwright-validated). | **Partial** | Add parameterized embed + cross-filtering; expose deep-linkable global identifiers. |
| E11 | **OSDK (TS/Python/Java + OpenAPI)** | Typed client SDKs generated from the platform + OpenAPI for external apps/agents. | Developer toolchain / OSDK [S31] | PANTHEON(13) — `sdk/` Python (~129 methods) + TypeScript (~77) + Go (~56); GraphQL `apps/graphql/schema.py`; REST (Django Ninja). | **Partial** | Voyant ships **3 SDKs + GraphQL + REST** (Go instead of Java — Java SDK was removed as dead). Kill-shot: SDKs are generated against an **open** API, not a proprietary OSDK. |
| E12 | **GraphQL / OpenAPI surface** | Programmatic access to Ontology + platform. | API reference [S31] | PANTHEON(13) — `apps/graphql/schema.py` (graphene-django, `ObjectTypeType` etc.), Django Ninja REST. | **Have** | Real GraphQL + REST. Palantir's OpenAPI parity → ensure Voyant publishes an OpenAPI spec from Django Ninja. |
| E13 | **Machinery (process mining)** | Draw a process graph, connect data, mine/monitor processes. | Machinery [S37] | — **MISSING.** | **Missing** | No process-mining today. Candidate PRISM(12) feature on top of FATES event lineage. |
| E14 | **Dynamic Scheduling (Gantt/calendar)** | Scheduling primitives on Ontology; Gantt, calendar, program-scheduling widgets; drag interactions. | Dynamic Scheduling [S38] | — **MISSING.** | **Missing** | Explicit gap. |
| E15 | **Foundry Rules (decision tables)** | Declarative rule logic over Ontology objects; deploy as workflows; rule actions. | Foundry Rules [S39] | NOMOS(02) — `check_rules` (action pre/post conditions). | **Partial** | Voyant has action rules; Palantir's *decision-table Rules* authoring + deploy is richer → extend NOMOS into a rules/decision engine. |
| E16 | **Vulcan (custom tool schema)** | Schema-driven custom tools/widgets embeddable in Workshop. | Vulcan [S40] | PYTHIA(09) — 80 MCP tools (`apps/mcp/`). | **Partial** | MCP tools are Voyant's "tool factory"; Palantir's Vulcan is UI-tool schema → map Vulcan-style tool declarations onto PANTHEON widgets. |
| E17 | **Comments on objects** | Collaborative comments attached to objects. | Object Views → comment [S34] | Voyant `apps/workspaces/`, `apps/notifications/`. | **Partial** | Workspaces/collab exist; per-object comment thread → add in PRISM object hub. |
| E18 | **One model, three builder speeds** | Same Ontology serves no-code (Workshop), low-code (Slate), and pro-code (OSDK/Functions) builders. | App-building [S31] | PANTHEON(13) — dashboard (no/low-code) + SDKs/GraphQL (pro-code) on one AUGUR model. | **Partial** | The **principle** holds (one AUGUR model); the *no-code builder* (E1/E2) and *low-code* (E3) are the gaps to complete the three speeds. |

**Part E count: 18 features.** Have 1 · Partial 12 · Planned 3 · Missing 2.

---

### PART F — AIP (AI Platform)

AIP connects generative AI into operational domains: a **model broker** (multi-vendor + customer-hosted + marking allowlists), **AIP Logic** (LLM workflow builder), **Chatbot Studio**, pro-code **Agent SDK** + **Ontology/MCP**, **agent grounding** (auto-expose Ontology actions/functions/queries as tools with per-call permission inheritance), **HITL approval gates**, **AIP Evals** (19 built-in evaluators, suites, experiments, simulated action testing, results→lineage), **AI FDE** (NL platform operator), **AIP Document Intelligence**, and **Computer Use / Agent Squad** [S23][S24][S30][S41][S42][S43]. Voyant's counterpart is **PYTHIA (09)** (binding somaAgent01) + **CRUCIBLE (10)** (evals) + **DELPHI (11)** (NL operator).

| # | Palantir feature | What it does (deep) | Palantir surface/API | Voyant equivalent (module + evidence) | Status | Deep gap & build notes (kill-shot) |
|---|------------------|---------------------|----------------------|----------------------------------------|--------|-------------------------------------|
| F1 | **Model broker (multi-vendor)** | A brokering layer that gives apps/agents access to many LLMs (OpenAI/Anthropic via cloud, open-weight, self-hosted). | AIP / supported LLMs [S41][S44] | PYTHIA(09) — **binds somaAgent01** LiteLLM broker; Voyant `apps/llm_providers/`. | **Partial** | Real multi-provider failover exists (see F12 intent chain). Palantir's dedicated broker *policy layer* is the gap → F2. |
| F2 | **Model broker policy layer + marking allowlists** | Policy over which models may see which marked data; token-level check; reject if any mandatory marking is off-allowlist. | Control LLM data with Markings [S23] | AEGIS(08)+PYTHIA(09) — **MISSING.** | **Planned-in-AEGIS** | Implement the exact [S23] semantics in the broker path. **Kill-shot:** an open, MCP-native marking gate any agent inherits — stronger than AIP's platform-tied check. |
| F3 | **Customer-hosted / self-hosted models** | Bring-your-own model: REST-backed, compute-module-backed, fine-tuned (Model Studio), self-hosted, proxy/federation. | Bring your own model [S41] | PYTHIA(09) — `apps/llm_providers/` (provider abstraction); somaAgent01 LiteLLM. | **Partial** | Multi-provider present; Palantir's *compute-module-backed* + *proxy/federation* deployment modes → support customer-hosted endpoints in the broker. |
| F4 | **AIP Logic (LLM workflow builder)** | Visual/logic builder of LLM workflows from **blocks**; tool classes = data / logic / action; staged writes; branching; execution modes; automatable. | AIP Logic [S45] | PYTHIA(09) — **MISSING in Voyant** (Lives on somaAgent01). | **Planned-in-PYTHIA** | Bind somaAgent01's workflow builder to AUGUR tools; expose Voyant's 80 MCP tools as Logic "data/action" blocks. |
| F5 | **Chatbot Studio (conversational agents)** | Build chatbots with retrieval context, citations, tools, application state; publish as Functions; session logging. | Chatbot Studio [S46] | PYTHIA(09) — **MISSING in Voyant** (somaAgent01). | **Planned-in-PYTHIA** | Conversational agent builder is a Soma-runtime concern; Voyant supplies the grounded tools + data. |
| F6 | **Pro-code Agent SDK + Agent Builder/Manager** | Code-authored agents; agent builder/manager; investigate/debug sessions. | Agent Stack [S47] | PYTHIA(09) — **binds somaAgent01** (tool-calling loop, Capsule identity, Temporal jobs). | **Partial** | Runtime is bound (not rebuilt). Palantir's *Agent Manager session debugging* → expose agent traces via ARGUS(15). |
| F7 | **Ontology MCP server (inbound + outbound)** | External AI IDEs/agents connect to the platform and gain Ontology + tool context via MCP; agents also reach out via MCP. | Palantir MCP [S41][S48] | PYTHIA(09) — **80 MCP tools** (`apps/mcp/`, exactly 80 `@…tool` registrations verified), `apps/mcp/tools_catalog.py` / `tools_ontology.py` etc. | **Have** | **Kill-shot: Voyant is MCP-native and protocol-first** — 80 governed tools today vs Palantir's newer MCP bridge. Voyant's tools are the module-enablement surface (see access model). |
| F8 | **Agent grounding (auto-expose tools)** | Automatically expose Ontology actions/functions/queries as agent tools; the agent acts through the same governed action types as humans. | AIP agents / grounding [S42][S43] | PYTHIA(09) — MCP tools generated from enabled modules/capabilities; NL→intent targets MCP tools (`apps/intent/engine.py:185`). | **Have** | Voyant grounds agents in *governed tools* (NOMOS actions, AUGUR functions). Kill-shot: grounding = module enablement = access control, all in one. |
| F9 | **Permission inheritance per call** | Each agent call inherits the calling user's + agent's permissions; enforcement is per-call, not at agent build time. | AIP grounding [S42][S43] | PYTHIA(09)+AEGIS(08) — per-tool-call authz via OPA + SpiceDB `UnifiedGate` (somaAgent01) + module-enabled → RBAC → OPA → SpiceDB → data-layer. | **Have** | **Kill-shot:** a *protocol-first* (MCP) permission-inheritance chain that any MCP agent gets, not just AIP. |
| F10 | **HITL approval gates w/ confidence** | Actions can require human approval before execution; gates can be confidence-triggered (low-confidence model output routes to a human). | AIP HITL (inferred from [S42]) | PYTHIA(09)+NOMOS(02) — `action_executor.py:211` `_request_approval` when `requires_approval`; somaAgent01 HITL approvals. | **Partial** | Approval gating on actions is **real**. Palantir's *confidence-triggered* HITL → add confidence thresholds in the broker/agent path (CRUCIBLE 10 supplies the score). |
| F11 | **AIP Evals — 19 built-in evaluators** | Built-in evaluators: exact match, regex, ranges, Levenshtein distance, keyword checker, **LLM-as-a-judge**, ROUGE, plus function-backed custom evaluators (19 total). | AIP Evals [S30][S49][S50] | CRUCIBLE(10) — **MISSING (explicit gap).** | **Planned-in-CRUCIBLE** | **Flagship AI gap.** Build the evaluator library (start with the [S49] list), LLM-judge, custom eval functions. Kill-shot: evals compute *agent + data* lineage edges Palantir lacks. |
| F12 | **AIP Evals — suites, test cases, metrics** | Suites collect test cases + target functions + evaluation functions; metrics per test case, aggregate or individual, comparable across runs; variance analysis. | AIP Evals [S30] | CRUCIBLE(10) — **MISSING.** | **Planned-in-CRUCIBLE** | Model suite/test-case/metric entities; expose via MCP so agents can run their own evals. |
| F13 | **AIP Evals — experiments / grid search** | Run experiments comparing models/prompts across configurations; compare results against prior versions; examine variance across runs. | Run experiments [S30][S50] | CRUCIBLE(10) — **MISSING.** | **Planned-in-CRUCIBLE** | Build experiment runner (model × prompt grid) with run-to-run diffing. |
| F14 | **AIP Evals — simulated action testing** | Evaluate Ontology *edits*/actions (not just text) — verify what an agent would do, safely, before production. | Evaluate Ontology edits [S30] | CRUCIBLE(10)+NOMOS(02) — **MISSING.** | **Planned-in-CRUCIBLE** | Use NOMOS undo + scenario (A25) to *simulate* actions in evals safely. Kill-shot: safe simulated write-testing grounded in the real action engine. |
| F15 | **AIP Evals — intermediate parameters** | Evaluate intermediate block/step outputs, not just final output. | Intermediate parameters [S30] | CRUCIBLE(10) — **MISSING.** | **Planned-in-CRUCIBLE** | Capture per-step agent traces (ARGUS 15) for step-level eval. |
| F16 | **AIP Evals — results→dataset + metrics dashboard + lineage** | Write run results to a dataset; analyze results; metrics dashboard; results appear in Workflow Lineage. | Results dataset / metrics [S30] | CRUCIBLE(10)+FATES(07) — **MISSING.** | **Planned-in-CRUCIBLE** | Persist eval runs as lineage nodes (D9) — an agent-era edge Palantir only partially covers. |
| F17 | **AI FDE (NL platform operator)** | Conversational "AI Forward Deployed Engineer": operates the platform via natural language, AIP skills, modes/capabilities, pre-fill sessions; security/governance aware. | AI FDE [S51] | DELPHI(11) — **MISSING (explicit gap).** Built on NL→intent. | **Planned-in-DELPHI** | Voyant's fail-closed **NL→intent engine** (`apps/intent/engine.py`) is the foundation. DELPHI = the operator UI/loop on top. Kill-shot: an NL operator that is *fail-closed* by construction (see F18). |
| F18 | **NL→intent engine (Voyant-native)** | NL→validated, fail-closed structured execution plans over MCP tools; cost/rate limits, plan validation, LLM failover. | — (Voyant differentiator) | PYTHIA(09) — `apps/intent/engine.py:40` `PlanValidationError` (structural/security), cost/token caps `:407`, failover chain Groq→OpenAI→Anthropic→MiMo `:74`. | **Have** | **Kill-shot: fail-closed NL execution.** Invalid/unsafe plans are *rejected* (not best-effort) — stronger safety posture than a probabilistic chatbot. |
| F19 | **AIP Document Intelligence + sensitive-data scanning** | Extract structured data from documents (extraction strategies deployable to transforms/functions); document-to-text; scan for sensitive data. | Document Intelligence [S26] | HERMES(04)+AUGUR(01) — document processing in ingestion; `apps/ontology/pii_detector.py`. | **Partial** | Document extraction + PII detection exist; Palantir's *deployable extraction strategies* + propagation → extend. (OCTOPUS scraper adds extraction depth — see F21.) |
| F20 | **Computer Use / Agent Squad** | Agents that operate computer UIs; multi-agent "Agent Squad" coordination. | AIP agents (Computer Use / Agent Squad) (Palantir-opaque — marketing [S42]) | PYTHIA(09) — somaAgent01 multi-agent; **Computer Use Missing.** | **Missing** | Computer Use (UI-driving agents) is not in Voyant/Soma today. Do not claim parity. |
| F21 | **OCTOPUS scraper + deep research (Voyant-native)** | 9-arm web extraction + deep-research v2 (~52 templates); a data-sourcing capability with no clean Palantir 1:1. | — (Voyant differentiator) | HERMES(04) — `apps/scraper/` (`deep_research_workflow.py`, `template_api.py`, 9 extraction arms). | **Have** | **Kill-shot:** agent-grade web sourcing + research built-in (Palantir expects partners/connectors here). |
| F22 | **Model↔ontology binding (predictions as properties)** | ML model outputs materialized as Ontology object properties/derived properties; "functions on models." | Functions on models [S7][S18] | AUGUR(01)+ML — **MISSING.** | **Planned-in-AUGUR** | Bind `apps/ml_platform` endpoints to AUGUR `Function`/derived property so predictions become object properties. Explicit gap. |

**Part F count: 22 features.** Have 5 · Partial 5 · Planned 11 · Missing 1.

---

### PART G — GOTHAM (Defense / Intelligence)

Gotham is Palantir's defense/intelligence workspace: integrated tools for **semantic, temporal, geospatial, and full-text analysis**, drag-and-drop of data objects, **case management**, and a **geospatial/tactical map** (Gaia) with autonomous sensor tasking and human-in-the-loop control [S52][S53][S54]. Much of Gotham's internals are **Palantir-opaque** (not publicly documented at API level); the rows below cite public capability descriptions only.

| # | Palantir feature | What it does (deep) | Palantir surface/API | Voyant equivalent (module + evidence) | Status | Deep gap & build notes (kill-shot) |
|---|------------------|---------------------|----------------------|----------------------------------------|--------|-------------------------------------|
| G1 | **Defense/intel workspace** | Integrated workspace optimized for semantic, temporal, geospatial, full-text analysis; drag objects between tools. | Gotham [S52][S53] | PRISM(12)+PANTHEON(13) — **Partial.** | **Partial** | Voyant has the analytics substrate; a purpose-built defense workspace is not present. |
| G2 | **Case management** | Organize entities/events into cases; track investigative workflows. | Gotham (Palantir-opaque [S53]) | Voyant `apps/workspaces/`, `apps/workflows/`. | **Missing** | No case-management domain model. Candidate NOMOS(02)/PANTHEON(13). |
| G3 | **Geospatial / tactical map (Gaia)** | Military-grade map: tracks (moving objects), annotations, shapes, time selection, layers; Ontology objects rendered geo. | Gotham / Gaia / Foundry Map [S8][S54] | ARTEMIS(16)+PRISM(12) — geo type in AUGUR; sensors stream location. | **Partial** | Geo data + sensors exist; a tactical map UI (tracks, annotations) is a PRISM gap (ties to E8/A24). |
| G4 | **Sensor tasking (autonomous + HITL)** | Task sensors (drones→satellites) via AI-driven rules or manual human-in-the-loop control. | Gotham [S53] | ARTEMIS(16) — IoT sensors (MQTT→DuckDB) `apps/sensors/`; **tasking Missing.** | **Partial** | Voyant *ingests* sensor data; autonomous **tasking/command** of sensors is missing. |
| G5 | **Offline / edge operations** | Operate in disconnected / air-gapped / edge-tactical environments. | Gotham (Palantir-opaque [S53]) | ARTEMIS(16)+PHAROS(14) — **MISSING.** | **Missing** | Explicit gap; ties to air-gap delivery (Part H). |
| G6 | **Ontology→Gotham (Gaia) integration** | Foundry Ontology geospatial data flows into Gotham's Gaia map; objects carry markings + lineage references. | Geospatial → Gaia [S55][S56] | AUGUR(01)+ARTEMIS(16) — **MISSING.** | **Missing** | Voyant's open ontology (OWL/JSON-LD, Planned-AUGUR) is the long-run kill-shot here: geo objects leave in an open format rather than a proprietary Gaia binding. |
| G7 | **Full-text + semantic search across intel data** | Full-text and semantic search over mission data. | Gotham / Foundry semantic search [S1][S52] | Voyant `apps/search/`, Milvus (semantic). | **Partial** | Semantic search (Milvus) + full-text exist; a defense-specific search UX is absent. |
| G8 | **AI-enabled operations (recommendations)** | AI surfaces dependencies/options from live ops data and "all-mission learning." | Gotham AI white paper [S54] | PYTHIA(09)+somabrain — **MISSING (domain-specific).** | **Missing** | "All-mission learning" implies the somabrain memory loop; a defense-tuned version is not built. |

**Part G count: 8 features.** Have 0 · Partial 4 · Planned 0 · Missing 4.

---

### PART H — OPS & COMMERCIAL

Palantir's operational/commercial layer: **Apollo** (pull-based, signed, constraint-driven continuous delivery for cloud/on-prem/**air-gapped**, with release channels and remote hubs), **FedStart** (accreditation-as-a-service for ISVs in Palantir's government environments), **compute-unit metering** (transparent rates), an **edge fleet**, and the **bootcamp / FDE** delivery model [S57][S58][S59][S60][S61]. Voyant maps this to **PHAROS (14)** (delivery/fleet), **FORTUNA (18)** (metering), **ARTEMIS (16)** (edge), **AGORA (17)** (marketplace), with **ARGUS (15)** for observability.

| # | Palantir feature | What it does (deep) | Palantir surface/API | Voyant equivalent (module + evidence) | Status | Deep gap & build notes (kill-shot) |
|---|------------------|---------------------|----------------------|----------------------------------------|--------|-------------------------------------|
| H1 | **Apollo — pull-based signed CD** | Deployment agents *pull* signed releases; no inbound access to customer networks; supports cloud, on-prem, air-gapped. | Apollo [S57][S58] | PHAROS(14) — **MISSING (explicit gap).** | **Planned-in-PHAROS** | **Flagship ops gap.** Build a pull-based, **signed** artifact delivery agent (GitOps-style) in PHAROS. Kill-shot: open, verifiable supply chain vs Apollo's closed one. |
| H2 | **Release channels + constraints** | Environments subscribe to channels; during maintenance windows Apollo upgrades to the newest release passing all **constraints** (developers declare constraints; SLAs/health checks gate upgrades). | Release channels / plans & constraints [S57][S58] | PHAROS(14) — **MISSING.** | **Planned-in-PHAROS** | Model channels + declarative constraints (health, SLA, compatibility) as code in PHAROS. |
| H3 | **Air-gapped / disconnected operation** | Full platform runs disconnected; **remote Apollo hubs** manage spoke environments in constrained networks. | Remote hubs / security domains [S59] | PHAROS(14)+ARTEMIS(16) — **MISSING.** | **Planned-in-PHAROS** | **Kill-shot:** EU/air-gap sovereignty — Voyant can be delivered fully air-gapped and self-hosted with no vendor control plane. |
| H4 | **FedStart (accreditation-as-a-service)** | ISVs deploy their app via Apollo into Palantir's accredited government environment; Palantir handles security integration/accreditation. | FedStart [S60] | — **MISSING** (business-model, not code). | **Missing** | Voyant can't replicate accreditation-as-a-service directly; the *open* angle is that customers own their accreditation (no Palantir dependency). |
| H5 | **Compute-unit metering (transparent rates)** | Platform consumption metered in compute units with published/transparent rates. | Compute usage / AIP compute [S44][S61] | FORTUNA(18) — **MISSING.** | **Planned-in-FORTUNA** | **Kill-shot: transparent pricing.** Build FORTUNA to meter per-module/per-tool usage with *published* rates — beating Palantir's opaque CU economics. |
| H6 | **Edge fleet management** | Manage a fleet of edge/on-prem deployments uniformly. | Apollo / edge (inferred [S59]) | ARTEMIS(16)+PHAROS(14) — **MISSING.** | **Planned-in-PHAROS** | Tie ARTEMIS edge nodes to PHAROS fleet management. |
| H7 | **Bootcamp / FDE delivery model** | Human delivery: Palantir FDEs embed to build use-cases; bootcamps onboard customers. | Offerings / FDE [S61] | — (go-to-market, not code). | **Missing** | Not a code feature; Voyant's counter is self-serve + MCP-native + open docs. |
| H8 | **Marketplace (packaged artifacts)** | Package Ontology types, actions, functions, apps, map templates, chatbots into purchasable/distributable Marketplace products. | Marketplace [S31][S46] | AGORA(17) — **MISSING.** | **Planned-in-AGORA** | Build AGORA to distribute governed Voyant modules/tools (capsules — `apps/capsules/` — are the packaging primitive: install/execute/sign/certify). |
| H9 | **Capsules / packaged governed artifacts (Voyant-native)** | Signed, certifiable, installable capability packages with lifecycle (install→execute→certify→activate→suspend→archive). | — (Voyant differentiator) | PYTHIA(09) — `apps/capsules/api.py:105` install, `:158` run, `:266` certify, `:291` activate, `:306` suspend, `:359` export. **Note:** "signing" today = a **SHA-256 content hash** in the registry (`apps/capsules/services/capsule_core.py`), not a cryptographic signature. | **Partial** | Capsules are the *open* analogue of Marketplace products + Apollo artifacts — installable, certifiable, portable. **Gap:** integrity is a content hash, not Ed25519 signing (that lives in somaAgent01); anyone who can write the registry can mint a "certified" capsule. Real signing + verification is [TO BUILD]. |
| H10 | **Observability (platform + AIP/Ontology)** | Platform observability; AIP/Ontology observability (traces, metrics, logs over agents + Ontology activity). | Observability / AIP observability [S44][S62] | ARGUS(15) — audit logs (`apps/governance/middleware.py`), Temporal workflow telemetry `apps/worker/`. | **Partial** | Real audit + workflow telemetry; Palantir's dedicated agent/Ontology observability → grow ARGUS to trace MCP tool calls + agent sessions. |
| H11 | **Governed distribution of agents/tools** | Distribute AIP chatbots/agents/tools via Marketplace with permissions. | Chatbot Studio → Marketplace [S46] | AGORA(17)+PYTHIA(09) — capsule tool_policy/capability rows gate exposed tools. | **Partial** | Capsule capability gating is real (access model); AGORA distribution UI is missing. |
| H12 | **Transparent multi-tenancy & usage accounting** | Per-tenant usage accounting feeding metering + SLAs. | (inferred [S61]) | FORTUNA(18) — **MISSING.** | **Planned-in-FORTUNA** | Metering needs tenant usage events (ARGUS 15) → FORTUNA billing. |

**Part H count: 12 features.** Have 1 · Partial 2 · Planned 7 · Missing 2.

---

## 3.x Deep-Dive Narratives — The Mechanics That Matter

The matrix above is the exhaustive inventory. This section unpacks the *hardest and most consequential* Palantir mechanics in prose — the places where a one-line cell would hide the real engineering — and states precisely how Voyant will match or beat each. Everything here is grounded in the Part 3 rows and the Sources (S#).

### 3.x.1 Ontology: why the semantic/kinetic split is the whole product

Palantir does not sell a database; it sells a **digital twin** with two halves [S1][S2]. The **semantic half** maps your datasets onto typed objects, properties, and links — the mental model is literally `dataset→object type`, `row→object`, `column→property`, `field→property value`, `join→link type` [S1]. The **kinetic half** (action types, functions, security) governs *how that twin changes* [S2]. The reason this matters commercially: once every operational process reads and writes through the Ontology, the Ontology becomes the org's system of record and switching cost explodes.

Voyant's answer is **AUGUR (01)** for semantics and **NOMOS (02)** for kinetics, and the current tree already models the full semantic vocabulary — `ObjectType`, `Property`, `Object`, `LinkType`, `Link`, `Interface`, `StructType`, `SharedProperty`, `ValueType` (all in `apps/ontology/models.py`) — plus the kinetic `ActionType` and `Function`. This is a genuine, non-trivial parity position that most "open Palantir alternatives" do not have. **The strategic exposure is not features — it is portability.** A Palantir Ontology is trapped inside Foundry. The Voyant kill-shot (Planned-in-AUGUR) is a standards exporter (OWL for reasoning, JSON-LD for interchange, OSI as a neutral bridge) so the twin can *leave*. That single capability reframes every "but Palantir is more mature" objection: maturity you can't export is a liability; a slightly smaller ontology you *own* is an asset.

### 3.x.2 Kinetics in depth: actions, submission criteria, and the write path

Palantir's action types are the *only* sanctioned way to mutate the twin, and that is deliberate: it makes every write typed, permissioned, validated, and reversible [S2]. The deep mechanics are: **parameters** (typed, defaultable, dropdown-filtered — with a subtle security concern that a parameter dropdown must not leak objects the user can't see [S2]); **submission criteria** (pre-conditions gating whether submission is even allowed — state-machine guards, not just field validation); **rules** (pre/post conditions); **side effects** (notifications, webhooks, trigger-a-scheduled-build, media/attachment upload); **function-backed actions** whose body is code, batchable across many objects; **undo/revert** with configurable undo rules; and an **action log + metrics** [S2]. Palantir also publishes **consistency & isolation** guarantees and **conflict-error debugging** for concurrent writes [S2].

NOMOS (02) already implements the hard parts: `ActionExecutor.execute` (`apps/ontology/action_executor.py:174`) runs `validate_params` → `check_rules` (pre-conditions) → approval gate if `requires_approval` (`:211` `_request_approval`) → `execute_side_effects` (`:343`) → commit, and records `previous_values` so `undo` (`:391`) can revert (with `undo_rules` or full-property fallback, guarded against `already_undone`/`not_undoable`). **This is a real, tested action engine with undo — a strong NOMOS position.** The remaining gaps are polish-with-teeth: batched execution (B/A16), the dropdown-security guarantee on enum params (A12), documented write-isolation/conflict semantics (A17), and action *metrics* surfaced through ARGUS (15). The kill-shot: because Voyant's dashboard writes (once PANTHEON ships E2) and agent writes (via MCP tools) both funnel through this *same* `ActionExecutor`, every mutation in the platform gets one audit trail, one undo model, one permission check — arguably cleaner than Palantir's multiple write surfaces.

### 3.x.3 Data + code co-branching and the build system (the "data like git" trick)

Palantir's most imitated capability is treating **data like source control** [S10][S11]. Every dataset write is a versioned transaction; you can branch a dataset, fix the pipeline, validate the result on the branch, and merge. The magic glue is the **build system** binding a *code* (Git) branch to a *data* branch, so a per-branch build uses that branch's code **and** that branch's data reproducibly [S10]. "Branch-fallback" lets a branch read through to main where it has no override, so a branch only materializes its diffs.

Voyant today has the two ends but not the glue: **Iceberg time-travel** (`apps/ontology/time_travel.py` — `FOR SYSTEM_VERSION AS OF`, `CHANGES BETWEEN VERSION…AND…`, snapshot listing) gives real table versioning, and **schema branching** (`apps/ontology/branching.py`) gives git-like ontology branching with diff/merge/conflict. What is missing (and is a named flagship gap) is **persistent data-plane dataset branching bound to Git refs**, plus three-way **data merge**. This is **Planned-in-HEPHAESTUS (05) + MNEMOSYNE (06)**. The Voyant advantage when built: the binding is **open** — any Git remote, any query engine (DuckDB/Trino), any object store (Iceberg/MinIO) — whereas Foundry's build system is closed. An organization can reproduce a build with standard tools rather than trusting a vendor black box.

### 3.x.4 Security: markings, CBAC, and the propagation guarantee

Palantir security is a layered lattice [S20][S21][S22]. **Mandatory markings** are categorization labels: to read a resource you must hold **every** marking on it (set-intersection semantics), and they attach to datasets, transactions, files, and columns [S22]. **CBAC** (classification-based) is a separate clearance dimension [S20]. **Object/property security policies** give cell-level control. Crucially, markings **propagate through derivation**: a dataset built from a marked input inherits the marking on its transactions; a CBAC-tagged column keeps its classification when copied downstream; exports carry their controls (and removing a marking requires review) [S21]. And for AI, an admin-configured **marking allowlist** limits what LLMs may see — enforced at the **token level** across the whole session, rejecting the request if *any* mandatory marking on the token is off-allowlist [S23][S24].

Voyant's AEGIS (08) is strong at the *decision point* and weak at *propagation*. Shipped and inspectable: **ABAC** with deny-overrides combining (`apps/governance/abac.py:50`), **cell-level security** that is row-condition-aware (`apps/governance/cell_security.py:48` — `table×column`, `row_condition` referencing `$viewer.*`, `allow/mask/deny`, `mask_value`), **RLS + column-masking** enforced in `/sql/query` via `execute_with_governance` (`apps/sql/api.py:339`), **request-vs-data-contract** validation and structured **audit** (`apps/governance/middleware.py`). The cell-security and ABAC engines are arguably *more transparent* than Palantir's opaque policy store. The gaps are exactly the propagation family (C2, C7, C8) and CBAC (C3): **markings propagate through derivation**, **marking allowlists for LLM calls**, and **access-control propagation to exports** — all **Planned-in-AEGIS**. The Voyant kill-shot is to propagate markings **by construction** along the FATES (07) computed lineage graph, so a derived asset physically cannot drop a label silently, and to enforce the LLM marking-allowlist in the somaAgent01 broker path so *any* MCP agent inherits it (not just an AIP-style first-party agent).

### 3.x.5 Lineage: from Monocle to computed-by-construction

Palantir ships **Data Lineage (Monocle)** — dataset→dataset flow [S27] — and **Workflow Lineage**, a dependency graph spanning objects, actions, functions, and trained models, with jump-to-graph and (per third-party analysis) eval results landing in lineage [S28][S50]. Lineage is largely *computed* whenever a component reads or writes [S28].

Voyant's FATES (07) today has `LineageNode` (`apps/governance/models.py:88`) and exposes lineage as an MCP tool (`voyant.lineage`, `apps/mcp/tools_catalog.py:43`) — but full **computed-by-construction lineage** is a named gap (D2, Planned-in-FATES). This is both the biggest parity gap and the biggest opportunity: Voyant can compute lineage from *every* event stream — CHRONOS builds, NOMOS actions, **PYTHIA agent tool-calls**, and **CRUCIBLE eval runs** — producing an **agent-era lineage** ("which agent changed which object, justified by which eval") that Palantir only partially covers. Done by construction (derive it, never hand-declare it), Voyant's lineage becomes both richer and more trustworthy than Palantir's.

### 3.x.6 AIP Evals and the AI-assurance loop (the 19 evaluators)

Palantir's AIP Evals is the answer to LLM non-determinism: **suites** bundle test cases + target functions + evaluation functions; **evaluators** score outputs; results are comparable across runs and models, with variance analysis [S30]. The April 2026 announcement enumerates **nineteen built-in evaluators** — including **exact match, regex, numeric ranges, Levenshtein distance, keyword checker, and LLM-as-a-judge**, plus function-backed **custom evaluators** [S49][S50]. Evals can test **intermediate block outputs** (not just final), can **evaluate Ontology edits** (simulated action testing), run **experiments / grid search** across model×prompt configurations, and **write results to a dataset** that surfaces in **Workflow Lineage** and a metrics dashboard [S30][S50].

This is the single largest Voyant forward gap (F11–F16, all **Planned-in-CRUCIBLE (10)**), and it is correctly *owned* there rather than rebuilt in PYTHIA (which binds somaAgent01). The build order that maximizes value: (1) suite/test-case/metric entities + the core evaluator library matching the [S49] list (exact/regex/range/Levenshtein/keyword/ROUGE) + LLM-as-a-judge; (2) experiments (model×prompt grid, run-to-run diffing); (3) **simulated action testing** — the killer feature, achievable by running candidate actions through NOMOS's real `ActionExecutor` inside a MNEMOSYNE **scenario** (A25) so writes are simulated safely against a snapshot and then discarded; (4) results→dataset→lineage (feeds 3.x.5). The Voyant kill-shot: evals that are **grounded in the real governed action engine** (not a mock), so "did the agent do the right thing?" is answered against exactly the write path production uses.

### 3.x.7 The agent access model (grounding + permission inheritance), done protocol-first

Palantir's agent story rests on **grounding**: an AIP agent reads typed, permission-filtered objects and acts through the same action types a human uses, with permissions **inherited per call** rather than baked in at build time [S42][S43]. Voyant does this **protocol-first over MCP**, and the encoding is in the task's canonical access model: identity (human *and* agent/Capsule) is asserted by somaAgent01 via Keycloak OIDC; a user reaches Voyant only through an agent whose **module is ENABLED** (the enabled set = the capsule's `tool_policy`/`Capability` rows → the exposed MCP tools); if a module isn't enabled its tools aren't exposed → no access; and per call the chain is **module-enabled → RBAC → OPA → SpiceDB → data-layer (markings/RLS/column-mask)**. The concrete assets are real: **80 MCP tools** (exactly 80 `@…tool` registrations verified in `apps/mcp/`), the **fail-closed NL→intent engine** (`apps/intent/engine.py:40` `PlanValidationError`, cost caps `:407`, provider failover `:74`), and **action approval gating** (`action_executor.py:211`). The kill-shot: because Voyant's grounding *is* module-enablement *is* access control, the security model and the tool-exposure model are the same thing — simpler to reason about and audit than a separate permission layer bolted onto an agent framework. Palantir's remaining edge is **confidence-triggered HITL** (F10) and the eval loop — both on the roadmap.

### 3.x.8 Ops: Apollo, air-gaps, and the economics

Palantir **Apollo** is a pull-based, signed, constraint-driven continuous-delivery control plane: environments subscribe to **release channels**, and during maintenance windows Apollo upgrades them to the newest release that passes all developer-declared **constraints** (health checks, SLAs, compatibility) [S57][S58]. It supports cloud, on-prem, and **air-gapped** deployments via **remote Apollo hubs** that manage spoke environments in disconnected networks [S59]. **FedStart** lets ISVs deploy into Palantir's accredited government environments (Palantir handles accreditation) [S60]. Consumption is metered in **compute units** [S61].

Voyant has **none of this yet** (H1–H3, H5–H6, H12 all **Planned**; FedStart/bootcamp are business-model, not code). PHAROS (14) must build a pull-based **signed** artifact delivery agent with release channels + declarative constraints; FORTUNA (18) must meter per-module/per-tool usage with **published** rates. The Voyant kill-shots are structural: **(1) EU / air-gap sovereignty** — Voyant can be delivered fully self-hosted and air-gapped with no vendor control plane, which matters for European sovereignty and regulated deployments; **(2) transparent pricing** — published per-tool rates vs Palantir's opaque compute-unit economics; **(3) open supply chain** — signed, verifiable artifacts (capsules, `apps/capsules/api.py` install→certify→activate) rather than a closed Apollo pipeline. None of these are shipped today, and this document says so plainly.

### 3.x.9 What Palantir has that Voyant will NOT claim (defense-domain honesty)

Gotham is a defense/intelligence workspace — case management, tactical geospatial (Gaia), sensor tasking, offline ops — and much of it is **Palantir-opaque**: publicly documented only at the capability level, never at the API/object level [S52][S53][S54]. Voyant has the *data substrate* (geo types, sensor ingestion via MQTT→DuckDB in `apps/sensors/`, semantic search) but **not** the defense workspace: case management (G2), tactical map UI (G3), autonomous sensor **tasking** (G4), offline/edge ops (G5), Gaia integration (G6), and mission-learning AI (G8) are Missing/Partial. This document will **not** pretend Voyant matches Gotham. The honest long-run angle is 3.x.1/4.1: an open, portable geo-ontology (OWL/JSON-LD) so mission data is not trapped in a proprietary tactical binding.

---

## 4. Voyant's Differentiators vs Palantir (The Six Whitespace Items + Principles)

Below are the concrete ways Voyant intends to equal-or-beat Palantir. Each is stated against Palantir's *closed* equivalent, and each is honestly marked **[Shipped]** or **[Target]** so nothing is over-claimed.

### 4.1 Governed-write ontology portable via OWL / JSON-LD / OSI — **[Target: Planned-in-AUGUR(01)]**
Palantir's Ontology is powerful but **not portable**: there is no documented OWL, RDF, JSON-LD, or open-ontology export [S1][S3]. Voyant's AUGUR(01) models the full semantic layer (`ObjectType`, `Property`, `LinkType`, `Link`, `Interface`, `StructType`, `SharedProperty`, `ValueType`) in `apps/ontology/models.py`. The **kill-shot** is a standards-based exporter (OWL for reasoning, JSON-LD for interchange, OSI for a neutral ontology interchange) so an organization can *leave* with its ontology intact. **Honest status: this exporter does not exist in the tree today** (verified — no OWL/RDF/JSON-LD symbols in `apps/ontology/` or `apps/graphql/`). When shipped, it converts Voyant's biggest strategic liability (Palantir lock-in fear) into Voyant's biggest asset. *Owner: AUGUR(01).*

### 4.2 Data + code co-versioning (co-branching) — **[Target: Planned-in-HEPHAESTUS(05)]**
Palantir's flagship data-intel trick is tying a *data* branch to a *code* branch through the build system [S10][S11]. Voyant has **schema branching** (`apps/ontology/branching.py`) and **Iceberg time-travel** (`apps/ontology/time_travel.py`) but **not** persistent data-plane co-branching bound to Git refs. Building this in HEPHAESTUS+MNEMOSYNE — open (any Git, any engine) and inspectable — is a direct, winnable challenge to Foundry's closed build system.

### 4.3 Security that propagates (markings through derivation) — **[Target: Planned-in-AEGIS(08)]**
Palantir's markings **propagate through derivation** and into exports [S21]. Voyant has strong *point* controls (ABAC deny-overrides `apps/governance/abac.py`, row×column cell security `apps/governance/cell_security.py`, RLS/column-mask in `/sql/query`) but **not** propagation. The Voyant advantage when built: propagate markings **by construction** along the FATES(07) computed lineage graph, so a derived asset can *never* silently drop a label — a property Palantir enforces but does not expose as an auditable graph. *Owner: AEGIS(08) + FATES(07).*

### 4.4 Computed lineage incl. agents & evals — **[Target: Planned-in-FATES(07)]**
Palantir's Monocle/Workflow lineage covers datasets→objects→actions→apps [S27][S28]. Voyant can exceed this by computing lineage **by construction** from *every* event — including **agent tool-calls (PYTHIA 09)** and **eval runs (CRUCIBLE 10)**, edges Palantir only partially covers [S30]. In an agent-operated platform, "which agent changed which object, backed by which eval" is the lineage that matters. *Owner: FATES(07).*

### 4.5 One model, three builder speeds — **[Partial → Target]**
Palantir serves no-code (Workshop), low-code (Slate), and pro-code (OSDK/Functions) off one Ontology [S31][S32]. Voyant has one AUGUR model reaching **pro-code** (3 SDKs + GraphQL + REST) and **read-only dashboards** today; the no-code/low-code *governed write-back* builders (E1–E3) are the gap. When completed, Voyant's three speeds all write through the *same* NOMOS governed action engine — one write path, one audit trail, one undo model.

### 4.6 Agent grounding + evals + HITL (protocol-first) — **[Mixed: grounding/HITL Shipped; evals Target]**
Palantir grounds AIP agents in Ontology tools with per-call permission inheritance [S42][S43]. Voyant does this **protocol-first over MCP**: 80 governed tools (`apps/mcp/`), module-enablement as access control, per-call chain module-enabled→RBAC→OPA→SpiceDB→data-layer, plus **fail-closed NL→intent** (`apps/intent/engine.py:40` `PlanValidationError`) and **action approval gating** (`apps/ontology/action_executor.py:211`). **[Shipped]** grounding + HITL + fail-closed intent. **[Target]** CRUCIBLE(10) evals (19-evaluator-class library) to close the AI-assurance loop.

### 4.7 Supporting design principles (applied)
- **Open over closed** — OWL/JSON-LD/OSI export, open MCP, open SDKs, engine-portable pipelines (DuckDB/Trino/Iceberg) vs Foundry's proprietary substrate.
- **Transparent economics** — FORTUNA published rates vs Palantir's opaque compute-units [S61].
- **Sovereignty** — air-gapped / EU self-host (PHAROS) vs Palantir's cloud/accreditation dependency [S59][S60].
- **Fail-closed safety** — invalid plans *rejected*, not best-effort (intent engine).
- **By-construction governance** — lineage, markings, and audit derived from the event stream, not manually declared.
- **Bind, don't rebuild** — PYTHIA binds somaAgent01; memory binds somabrain; Voyant owns the data-intel + MCP tool surface (80 tools) + NL→intent.

---

## 5. Feature-Count Scorecard

Totals are the **real counts** from the matrix in Part 3 (rows A1–A27, B1–B22, C1–C16, D1–D10, E1–E18, F1–F22, G1–G8, H1–H12).

### 5.1 Per-part Palantir feature counts and Voyant status

| Part | Palantir surface | Features | Have | Partial | Planned | Missing |
|------|------------------|:--------:|:----:|:-------:|:-------:|:-------:|
| **A** | Foundry — Ontology (semantic + kinetic) | 27 | 11 | 13 | 3 | 0 |
| **B** | Foundry — Data & Pipelines | 22 | 6 | 11 | 4 | 1 |
| **C** | Foundry — Security & Governance | 16 | 6 | 5 | 5 | 0 |
| **D** | Foundry — Lineage & Health | 10 | 0 | 6 | 4 | 0 |
| **E** | Foundry — Apps & Analytics | 18 | 1 | 12 | 3 | 2 |
| **F** | AIP (AI Platform) | 22 | 5 | 5 | 11 | 1 |
| **G** | Gotham | 8 | 0 | 4 | 0 | 4 |
| **H** | Ops & Commercial | 12 | 1 | 2 | 7 | 2 |
| | **TOTALS** | **135** | **30** | **58** | **37** | **10** |

### 5.2 Overall Voyant coverage

| Status | Count | % of 135 |
|--------|:-----:|:--------:|
| **Have** (verified in tree) | 30 | 22.2% |
| **Partial** (present, narrower) | 58 | 43.0% |
| **Planned-in-X** (module-assigned build) | 37 | 27.4% |
| **Missing** (needs design) | 10 | 7.4% |
| **Have + Partial (present today)** | **88** | **65.2%** |
| **Planned + Missing (to build)** | **47** | **34.8%** |

### 5.3 Reading the scorecard honestly
- **65% of the inventoried Palantir surface has a real Voyant analogue today** (Have 30 + Partial 58 = 88 of 135). The strongest parity clusters are **Ontology semantics + kinetics (A: 11 Have)** and **Security point-controls (C)** — where Voyant is genuinely close to, and in cell-level security / ABAC inspectability arguably ahead of, Palantir.
- **The highest-density gap is AIP (F): 11 of 22 Planned.** This is expected and by design: the agent runtime lives in **somaAgent01**, and evals (CRUCIBLE 10), NL operator (DELPHI 11), and model↔ontology binding are forward work. The *grounding + MCP + HITL + fail-closed intent* core is already **Shipped** (F7–F9, F18).
- **Lineage (D) is the weakest Have-cluster: 0 Have, 6 Partial.** This is the single most important *substantive* build for Voyant: computed-by-construction lineage including agents/evals (D2) unlocks both Palantir parity and the agent-era kill-shot.
- **The most strategically important gaps** are not "missing features" but the **six whitespace items** in Part 4: OWL/JSON-LD export, co-branching, marking propagation, computed agent/eval lineage, no/low-code write-back, and the eval framework. These are where Voyant converts "me-too" into "better."
- **Gotham (G)** is intentionally thin: it is a defense-domain workspace, much of it Palantir-opaque, and Voyant is not a defense prime. The honest posture is **Partial data substrate (4) + Missing domain workspace (4)**, with the open-geo-object export (G6) as the long-run angle.

### 5.4 Build-ownership rollup — every Planned + Missing item, by owning module

This is the actionable view for module owners. It lists all **47** to-build items (37 Planned + 10 Missing) grouped by the Voyant module that owns the build. Feature IDs reference the Part 3 matrix.

| Owning module | Planned-in-`X` feature IDs | Missing feature IDs | Count |
|---------------|----------------------------|---------------------|:-----:|
| **01 AUGUR** (semantic kernel + export) | A22 (type-class/status/visibility metadata), A23 (render hints), F22 (model↔ontology binding) | — | 3 |
| **02 NOMOS** (kinetics polish) | A16 (batched actions), A13 (submission-criteria DSL), A17 (write-isolation/conflict) *(shown Partial; harden)* | — | 0 new |
| **03 CHRONOS** (orchestration) | B9 (incremental build, shared w/ HEPHAESTUS) | — | 0 new |
| **04 HERMES** (integration) | B13 (certified SAP-class connectors), B11 (Data-Connection edge agent), B12 (signed connector SDK) | — | 3 |
| **05 HEPHAESTUS** (pipeline/build) | B4 (data+code co-branching — flagship), B6 (real visual DAG executor), B9 (incremental build) | B18 (notebooks) | 4 |
| **06 MNEMOSYNE** (versioning/branching) | B3 (persistent dataset branching + fallback), B5 (data-merge tooling), B2 (transactional versioning for all datasets) | — | 3 |
| **07 FATES** (lineage/health) | D2 (computed-by-construction lineage — flagship), D6 (quarantine), D7 (health-colored lineage), D4 (app-consumption edges) | — | 4 |
| **08 AEGIS** (security) | C2 (marking propagation — flagship), C3 (CBAC), C7 (LLM marking allowlist), C8 (export access-control propagation), C14/C15 (PII propagation) | — | 5 |
| **09 PYTHIA** (agent platform, binds somaAgent01) | A21 (LLM-in-function binding), F4 (AIP Logic ↔ somaAgent01), F5 (Chatbot Studio ↔ somaAgent01) | — | 3 |
| **10 CRUCIBLE** (AI evals) | F11 (19-evaluator library), F12 (suites/test-cases/metrics), F13 (experiments/grid), F14 (simulated action testing), F15 (intermediate-param eval), F16 (results→dataset→lineage), D9 (eval→lineage) | — | 7 |
| **11 DELPHI** (NL operator) | F17 (AI-FDE-class NL platform operator) | — | 1 |
| **12 PRISM** (analytics/viz) | E9 (Vertex-class graph viz) | E13 (Machinery/process-mining), E14 (Dynamic Scheduling) | 3 |
| **13 PANTHEON** (app spectrum) | E2 (governed write-back — flagship), E3 (Slate-class low-code) | — | 2 |
| **14 PHAROS** (delivery/fleet) | H1 (pull-based signed CD — flagship), H2 (release channels + constraints), H3 (air-gapped/remote hubs), H6 (edge fleet), C13 (release management) | — | 5 |
| **15 ARGUS** (observability) | H10 (agent/Ontology observability), action-metrics (A18), agent-session tracing (F6) | — | 3 |
| **16 ARTEMIS** (edge/sensor) | G3/G4 (sensor tasking — Partial), edge inference | G5 (offline/edge ops) | 2 |
| **17 AGORA** (marketplace) | H8 (marketplace distribution), H11 (governed agent/tool distribution) | — | 2 |
| **18 FORTUNA** (metering/economics) | H5 (compute-unit metering — flagship), H12 (tenant usage accounting) | — | 2 |
| **Defense-domain (Gotham analogue)** | — | G2 (case mgmt), G6 (Gaia/open-geo export), G8 (mission-learning AI) | 3 |
| **Business-model (not code)** | — | H4 (FedStart), H7 (bootcamp/FDE delivery) | 2 |
| | | **TOTAL to-build** | **~47** |

> Note: A few rows (e.g. NOMOS A13/A16/A17, ARGUS items) are **Partial** features being hardened rather than net-new Planned entries, so the module counts above are *work-item* groupings; the authoritative status counts remain the 30/58/37/10 tally in §5.1–5.2. The **flagship** builds — those that convert "me-too" into "better" — are marked above and detailed in §3.x and §4.

---

## 5.5 Palantir internal architecture ↔ Voyant / Soma component map

Beyond feature rows, architects need the *component-level* mapping: what each Palantir internal subsystem corresponds to in the Voyant/Soma stack. Where Palantir internals are named publicly (subsystem codenames, storage engines) they are cited; where they are internal and only inferred, the cell says **Palantir-opaque**. This map is the bridge a migration team would actually use.

| Palantir subsystem (public name) | What it is | Voyant / Soma counterpart | Module(s) | Notes |
|----------------------------------|------------|----------------------------|-----------|-------|
| **Ontology / Object Storage v2 (OSv2)** — supersedes "Phonograph" OSv1 [S1] | The object/property/link store + query layer backing the Ontology; aggregation considerations documented. | Postgres (metadata) + DuckDB/Trino (query) + Milvus (semantic) + `apps/ontology/query_engine.py` | AUGUR(01) | Voyant is engine-portable; Palantir's object store is a proprietary service with documented v1→v2 migration [S1]. |
| **Object Indexing / Funnel** (batch + streaming) [S13] | Indexes source data into Ontology objects (funnel pipelines, direct datasources). | `apps/ingestion/` + `apps/streaming/cdc.py` → object upsert (`apps/ontology/services.py`) | HERMES(04), AUGUR(01) | Real ingest→object path; funnel batch vs streaming modeled as two HERMES indexing modes. |
| **Pipeline Builder / transforms (`@transform`)** [S12][S10] | Visual + pro-code transform DAGs producing datasets. | HEPHAESTUS transform authoring/validate; CHRONOS `apps/worker/workflows/*` | HEPHAESTUS(05), CHRONOS(03) | Voyant removed the fake execution facade (honest); rebuild real DAG execution over DuckDB/Trino. |
| **Build system** (data+code co-versioning) [S10] | Binds Git code branches ↔ dataset branches; per-branch reproducible builds. | **Missing** — Planned in HEPHAESTUS+MNEMOSYNE | HEPHAESTUS(05), MNEMOSYNE(06) | Flagship gap (B4). Voyant's version is open (any Git, any engine). |
| **Monocle / Data Lineage** [S27] + **Workflow Lineage** [S28] | Interactive data-flow + dependency graphs (objects, actions, functions, models). | `LineageNode` (`apps/governance/models.py:88`) + `voyant.lineage` MCP tool; **computed lineage Planned** | FATES(07) | Voyant adds agent/eval lineage edges (kill-shot). |
| **Markings / CBAC / object-security policies** [S20][S21] | Layered mandatory + classification + cell-level security with propagation. | ABAC (`apps/governance/abac.py`) + cell security (`apps/governance/cell_security.py`) + RLS/column-mask (`apps/sql/api.py:339`) | AEGIS(08) | Decision-point parity strong; **propagation Planned** (C2/C7/C8). |
| **Functions runtime** (TS/Python, deployed/streaming/staged) [S7] | Sandboxed server-side code on the Ontology. | `apps/ontology/function_runner.py:138` `FunctionRunner` (sandboxed subprocess, Python+TS) | AUGUR(01), NOMOS(02) | Real sandbox; Palantir adds versioning/telemetry/staged/streaming modes. |
| **AIP Logic / Chatbot Studio / Agent Stack** [S45][S46][S47] | LLM workflow builder, conversational agents, agent builder/manager/SDK. | **binds somaAgent01** (agent runtime: tool loop, UnifiedGate authz, HITL, LiteLLM broker) | PYTHIA(09) | Voyant does NOT rebuild the runtime; supplies grounded MCP tools + intent. |
| **Palantir MCP** [S41][S48] | Inbound/outbound MCP bridge for external AI IDEs/agents. | `apps/mcp/` — **80 governed MCP tools** (verified) | PYTHIA(09) | Voyant is MCP-native; tools = module-enablement surface. |
| **AIP Evals** [S30][S49] | Suites/evaluators/experiments/simulated-action-testing. | **Planned** CRUCIBLE | CRUCIBLE(10) | Flagship AI gap (F11–F16). |
| **Model broker / Model Catalog / BYOM** [S41][S44] | Multi-vendor + customer-hosted + self-hosted model access layer. | `apps/llm_providers/` + somaAgent01 LiteLLM broker; **policy layer Planned** | PYTHIA(09), AEGIS(08) | Broker real; marking-allowlist policy Planned (F2). |
| **OSDK (TS/Python/Java) + OpenAPI** [S31][S33] | Generated typed client SDKs. | `sdk/python` + `sdk/typescript` + `sdk/go`; GraphQL `apps/graphql/schema.py`; Django Ninja REST | PANTHEON(13) | Go instead of Java (Java SDK removed as dead); open API vs proprietary OSDK. |
| **Workshop / Slate / Object Views / Quiver / Contour / Vertex / Map** [S31][S32][S34] | App + analytics surfaces over the Ontology. | `dashboard/` (Lit, 26 views, read-only) + `apps/analysis` + `apps/sql`; graph/map Planned | PRISM(12), PANTHEON(13) | Governed write-back + graph viz are the app-layer gaps (E2/E9). |
| **Apollo** (release channels, constraints, remote hubs, air-gap) [S57][S58][S59] | Pull-based signed CD control plane. | **Planned** PHAROS | PHAROS(14) | Flagship ops gap (H1–H3). Voyant angle: open supply chain + air-gap sovereignty. |
| **FedStart** [S60] | Accreditation-as-a-service for ISVs. | *(business-model, not code)* | — | Voyant counter: customer-owned accreditation, no vendor control plane. |
| **Compute-unit metering** [S61] | Consumption metering in compute units. | **Planned** FORTUNA | FORTUNA(18) | Voyant angle: transparent published rates (kill-shot). |
| **Gotham / Gaia** [S52][S54][S55] | Defense/intel workspace, tactical map, sensor tasking. | ARTEMIS sensors (`apps/sensors/`) + PRISM geo; **domain workspace Missing** | ARTEMIS(16), PRISM(12) | Palantir-opaque internals; Voyant claims data substrate only, not the workspace. |
| **Marketplace** [S31][S46] | Package/distribute governed artifacts. | `apps/capsules/` (install/certify/activate/export) + **Planned** AGORA | AGORA(17), PYTHIA(09) | Capsules are the open packaging primitive (kill-shot). |
| **somabrain / somafractalmemory** *(Soma — no Palantir 1:1)* | Cognitive memory: working→LTM, consolidation, online learning, neuromodulators, calibration. | **bound** — Voyant binds memory/learning to somabrain; does not rebuild it | (cross-cutting) | Palantir has no public equivalent of a first-class online-learning memory layer; this is Soma-native. |
| **somaAgent01** *(Soma — no Palantir 1:1)* | Agent runtime: tool loop, OPA+SpiceDB `UnifiedGate`, HITL, LiteLLM broker, Capsule identity, Temporal jobs. | **bound** — PYTHIA(09) binds it | PYTHIA(09) | Voyant's agent value = 80 MCP tools + fail-closed NL→intent, layered on this runtime. |

### 5.6 Flagship build specs — the six whitespace items, engineered

These six items (from §4) are where Voyant converts parity into advantage. Each gets a concrete engineering sketch: the mechanism, the data-model touchpoints, the acceptance criteria, and the owning module. These are **plans**, not shipped code (see the honesty preamble).

**F-S1 · Portable ontology export — OWL / JSON-LD / OSI** *(owner: AUGUR 01)*
- **Goal:** Serialize the AUGUR semantic layer to OWL (for reasoning/interoperability), JSON-LD (for interchange/linked-data), and an OSI-style neutral bridge — so an org can leave with its ontology.
- **Mechanism:** A pure serializer over `apps/ontology/models.py` (`ObjectType→owl:Class`, `Property→owl:DatatypeProperty`/`ObjectProperty`, `LinkType→owl:ObjectProperty` with cardinality, `Interface→owl:Class` subsumption, `SharedProperty`/`ValueType`→SKOS/XSD facets, `StructType`→blank-node shapes). Emit JSON-LD `@context` + SHACL shapes for validation. Round-trip import so the export is lossless enough to rehydrate.
- **Touchpoints:** `apps/ontology/` (new `export.py`), `apps/graphql/`, a `voyant.ontology.export` MCP tool (would make 81 tools — update the count everywhere if added).
- **Acceptance:** A Voyant ontology imports into Protégé/GraphDB (OWL), round-trips through JSON-LD without semantic loss, and validates against generated SHACL.
- **Why Voyant wins:** Palantir has **no** documented ontology export [S1][S3]; this is pure anti-lock-in.

**F-S2 · Data + code co-branching** *(owners: HEPHAESTUS 05 + MNEMOSYNE 06)*
- **Goal:** Bind a Git ref ↔ a persistent dataset branch so a per-branch build reproduces exactly, with branch-fallback reads.
- **Mechanism:** MNEMOSYNE dataset branch = Iceberg branch/tag + metadata row; CHRONOS build takes `(git_ref, dataset_branch)` and pins both; read path falls back to main where the branch has no override. Three-way data merge for landing.
- **Touchpoints:** `apps/ontology/time_travel.py` (extend from table-snapshots to named branches), `apps/worker/` build workflows, `apps/ontology/branching.py` (schema merge is done; add data merge).
- **Acceptance:** Branch build reproduces identical output bytes; merge surfaces conflicts; fallback reads return main data for unmodified partitions.
- **Why Voyant wins:** open (any Git, any engine, any store) vs Foundry's closed build system [S10].

**F-S3 · Marking propagation through derivation** *(owners: AEGIS 08 + FATES 07)*
- **Goal:** Derived assets inherit markings by construction; a label can never be dropped silently; exports carry controls.
- **Mechanism:** Every derivation records source→derived edges in FATES lineage; at write time AEGIS computes `derived.markings = ∪(source.markings)` and stamps the new asset; export path re-checks and stamps. Marking-removal is a reviewed, audited operation (mirroring Palantir's remove-markings review [S21]).
- **Touchpoints:** `apps/governance/` (marking model + propagation hooks), FATES lineage graph, `apps/sql/api.py` export path.
- **Acceptance:** Build from a marked input → output carries the marking; a query/export of derived data enforces it; removal requires approval + audit.
- **Why Voyant wins:** propagation is enforced *on an auditable lineage graph* rather than a hidden metadata flag.

**F-S4 · Computed-by-construction lineage incl. agents & evals** *(owner: FATES 07)*
- **Goal:** Lineage derived automatically from every event — builds, actions, **agent tool-calls**, **eval runs** — never hand-declared.
- **Mechanism:** Emit lineage events from CHRONOS builds, NOMOS `ActionExecution`, PYTHIA MCP tool-call instrumentation, and CRUCIBLE eval runs; FATES assembles a dependency graph (`LineageNode`) with typed edges. Expose "impact of change" + "which agent changed X, justified by eval Y" queries.
- **Touchpoints:** `apps/governance/models.py:88` `LineageNode`, event bus (Kafka), `apps/mcp/` instrumentation, CRUCIBLE run records.
- **Acceptance:** A write via any path (UI action, agent tool-call, build) appears as a lineage edge within seconds; eval runs link to the actions they validated.
- **Why Voyant wins:** agent-era lineage (agent→object→eval) — Palantir's Monocle/Workflow lineage only partially covers this [S27][S28][S50].

**F-S5 · Governed write-back from apps** *(owners: PANTHEON 13 + NOMOS 02)*
- **Goal:** Dashboards/apps can create/edit objects through the same governed, undoable, audited action engine agents use.
- **Mechanism:** PANTHEON write widgets call NOMOS `ActionExecutor` (not a side-channel). All the §3.x.2 guarantees (submission criteria, approval, side effects, undo, audit) apply to UI writes identically.
- **Touchpoints:** `dashboard/` (add write widgets to the Lit app), `apps/ontology/action_executor.py`.
- **Acceptance:** A dashboard edit produces an `ActionExecution` with `previous_values`, is undoable, respects submission criteria + permissions, and lands in the audit log.
- **Why Voyant wins:** one write path for humans *and* agents — a single audit/undo/permission model.

**F-S6 · Eval framework (suites / LLM-judge / experiments)** *(owner: CRUCIBLE 10)*
- **Goal:** Palantir-class AI assurance: suites, the ~19-evaluator library, LLM-as-a-judge, experiments/grid-search, simulated action testing, results→lineage.
- **Mechanism:** Entities: `EvalSuite`, `TestCase`, `Evaluator` (built-ins matching [S49]: exact/regex/range/Levenshtein/keyword/ROUGE + LLM-judge + custom function-backed), `Run`, `Metric`. Experiment runner sweeps model×prompt. **Simulated action testing** runs candidate actions through the *real* NOMOS `ActionExecutor` inside a MNEMOSYNE scenario (A25) and discards. Results write to a dataset and become FATES lineage nodes (F-S4).
- **Touchpoints:** new `apps/evals/` (or CRUCIBLE module), somaAgent01 for agent execution, NOMOS `ActionExecutor` for simulation, FATES for results lineage.
- **Acceptance:** A suite runs, scores per test-case + aggregate, compares across runs/models with variance; a simulated action is verified without persisting; results appear in lineage.
- **Why Voyant wins:** evals grounded in the **real** governed action engine + feeding **agent-era lineage** — a closed loop Palantir does not fully provide.

---

## 6. Sources

Palantir claims above are grounded in the following. Where a row says **"Palantir-opaque,"** the source establishes only the *concept*, not an API contract.

- **[S1]** Palantir Docs — Ontology "Core concepts" (object types, properties, shared properties, link types, action types, roles, functions, interfaces, Object Views): https://palantir.com/docs/foundry/ontology/core-concepts
- **[S2]** Palantir Docs — Action types (parameters, submission criteria, side effects, permissions, undo/reverts, action log/metrics, function-backed & batched actions): https://palantir.com/docs/foundry/action-types/overview/
- **[S3]** Palantir Docs — Object types & properties (base types, required, value/conditional formatting, derived properties, property reducers): https://palantir.com/docs/foundry/object-link-types/object-types-overview/
- **[S4]** Palantir Docs — Shared properties: https://palantir.com/docs/foundry/object-link-types/shared-property-overview/
- **[S5]** Palantir Docs — Link types: https://palantir.com/docs/foundry/object-link-types/link-types-overview/
- **[S6]** Palantir Docs — Interfaces (polymorphism, interface link types, interface action constraints): https://palantir.com/docs/foundry/interfaces/interface-overview/
- **[S7]** Palantir Docs — Functions (overview, functions-on-objects, models in functions, versioning, monitoring, permissions, staged writes, streaming, unit testing): https://palantir.com/docs/foundry/functions/overview/
- **[S8]** Palantir Docs — Map & Vertex time/geospatial (points, lines, polygons, choropleths, clusters, tracks, timeline, time series): https://palantir.com/docs/foundry/map/core-concepts/
- **[S9]** Palantir Docs — Object permissioning & object security policies (restricted-view-backed types, MDOs): https://palantir.com/docs/foundry/object-permissioning/overview/
- **[S10]** Palantir Docs — Data integration / branching / builds (dataset branching, Git binding, branching-release process): https://palantir.com/docs/foundry/data-integration/branching
- **[S11]** Loopery.dev — "Dissecting Palantir: Ontology, AIP, Apollo" (dataset versioning & data-like-git branching analysis): https://loopery.dev/en/blog/palantir-ontology-tech-deep-dive
- **[S12]** Palantir Docs — Pipeline Builder core concepts (branches, transforms, outputs): https://palantir.com/docs/foundry/pipeline-builder/core-concepts/
- **[S13]** Palantir Docs — Object indexing (funnel batch/streaming pipelines, direct datasources): https://palantir.com/docs/foundry/object-indexing/overview/
- **[S14]** Palantir Docs — Data Connection core concepts (Sources, agent/REST/JDBC ingress): https://palantir.com/docs/foundry/data-connection/core-concepts/
- **[S15]** Palantir — "Palantir for Builders / Building Blocks" (200+ connectors, plugin-based paradigm): https://palantir.com/offerings/palantir-for-builders/building-blocks
- **[S16]** Palantir Docs — HyperAuto (SDDI) architecture & supported sources (SAP ECC/S4HANA, SLT replication): https://palantir.com/docs/foundry/hyperauto/architecture/
- **[S17]** Palantir Docs — Data health / data expectations (build-failing, quarantine): https://palantir.com/docs/foundry/data-health/overview/
- **[S18]** Palantir Docs — Model integration / Model Studio (fine-tuning, model registry): https://palantir.com/docs/foundry/model-integration/overview/
- **[S19]** Foundrynews.org — Pipeline Builder transforms & Spark 4.0.1 / Faster (DataFusion) pipelines: https://foundrynews.org/posts/a-checklist-for-foundrys-spark-4-0-1-upgrade-using-the-new-compare-tab
- **[S20]** Palantir Docs — Security concepts: Markings & Classification-based Access Controls (CBAC): https://palantir.com/docs/foundry/security/classification-based-access-controls/
- **[S21]** Palantir Docs — Access-control propagation (markings propagate through derivation, into transactions/columns/exports): https://palantir.com/docs/foundry/security/access-control-propagation
- **[S22]** Palantir Blog — "Operational Security" (markings as data categorization labels, propagate to derived assets): https://blog.palantir.com/operational-security-enabling-transparency-collaboration-and-privacy-palantir-rfx-blog-series-28062c37bea6
- **[S23]** Palantir Docs — Control LLM data access with Markings (token-level marking allowlist, reject if off-allowlist): https://palantir.com/docs/foundry/aip/control-llm-data-access-with-markings
- **[S24]** The Daily Synapse — "Palantir expands app building, model access and data controls" (marking allowlist covering every mandatory marking on the session token): https://dailysynapse.com/news/palantir-expands-app-building-model-access-and-data-controls
- **[S25]** Palantir Docs — Product delivery / DevOps (release management): https://palantir.com/docs/foundry/devops/overview/
- **[S26]** Palantir Docs — AIP Document Intelligence (extraction strategies, deploy to transforms/functions, sensitive-data scanning): https://palantir.com/docs/foundry/document-intelligence/overview/
- **[S27]** Palantir Docs — Data Lineage (Monocle) overview: https://palantir.com/docs/foundry/data-lineage/overview/
- **[S28]** Palantir Docs — Workflow Lineage overview (dependency graph of objects, actions, functions, trained models): https://palantir.com/docs/foundry/workflow-lineage/overview/
- **[S29]** Palantir Docs — Object Monitors (conditions, evaluation, notifications, actions) [Sunset]: https://palantir.com/docs/foundry/object-monitors/overview/
- **[S30]** Palantir Docs — AIP Evals (suites, test cases, metrics, experiments, intermediate parameters, Ontology-edit evaluation, results→dataset): https://palantir.com/docs/foundry/aip-evals/overview/
- **[S31]** Palantir Docs — Application reference (Workshop, Slate, OSDK, developer toolchain): https://palantir.com/docs/foundry/getting-started/application-reference/
- **[S32]** BD Emerson — "Palantir Foundry Dashboards Compared" (Workshop vs Slate; Quiver object/time-series; Contour top-down large-dataset analysis): https://bdemerson.com/article/palantir-foundry-dashboard
- **[S33]** Palantir Docs — Developer toolchain / OSDK (TS/Python/Java, OpenAPI): https://palantir.com/docs/foundry/dev-toolchain/overview/
- **[S34]** Palantir Docs — Object Views (full/panel/configured, versions, branching): https://palantir.com/docs/foundry/object-views/overview/
- **[S35]** Palantir Docs — Object Explorer (search, filter, pivot-to-linked, compare object sets, save explorations, apply actions, analyze SQL): https://palantir.com/docs/foundry/object-explorer/overview/
- **[S36]** Palantir Docs — Vertex (graph exploration, search-around, templates, media layers, diagrams, events/time-series, scenarios): https://palantir.com/docs/foundry/vertex/overview/
- **[S37]** Palantir Docs — Machinery (process mining): https://palantir.com/docs/foundry/machinery/overview/
- **[S38]** Palantir Docs — Dynamic Scheduling (Gantt, calendar, program scheduling): https://palantir.com/docs/foundry/dynamic-scheduling/scheduling-overview/
- **[S39]** Palantir Docs — Foundry Rules (rule logic, workflow config, rule actions): https://palantir.com/docs/foundry/foundry-rules/overview/
- **[S40]** Palantir Docs — Vulcan (custom tool schema, embed in Workshop): https://palantir.com/docs/foundry/vulcan/overview/
- **[S41]** Palantir Docs — AIP overview & features (supported LLMs, bring-your-own-model, Palantir MCP, model catalog): https://palantir.com/docs/foundry/aip/overview/
- **[S42]** BD Emerson — "What Is Palantir AIP?" (model broker layer: cloud/open-weight/customer-hosted; AIP Logic orchestration; agent grounding reading typed permission-filtered objects): https://bdemerson.com/article/what-is-palantir-aip
- **[S43]** PAL4C — "Palantir AIP Agents: Logic, Chatbot Studio, Tools, Evals" (agent-Ontology grounding & permission inheritance): https://pal4c.com/palantir-aip-agents
- **[S44]** Palantir Docs — AIP architecture overview / AIP compute usage / AIP observability: https://palantir.com/docs/foundry/architecture-center/aip-architecture/
- **[S45]** Palantir Docs — AIP Logic (blocks, staged writes, branching, execution modes): https://palantir.com/docs/foundry/logic/overview/
- **[S46]** Palantir Docs — AIP Chatbot Studio (retrieval context, citations, tools, chatbots-as-functions, Marketplace distribution): https://palantir.com/docs/foundry/chatbot-studio/overview/
- **[S47]** Palantir Docs — Agent Stack / Agent Builder / Agent Manager / Agent SDK: https://palantir.com/docs/foundry/aip/agent-stack/
- **[S48]** Palantir Docs — AIP features (Palantir MCP for external AI IDEs/agents): https://palantir.com/docs/foundry/aip/aip-features/
- **[S49]** Palantir Docs — Platform announcements 2026-04 ("Nineteen built-in evaluators: exact match, regex, ranges, Levenshtein distance, keyword checker, LLM-as-a-judge, plus function-backed custom evaluators"): https://palantir.com/docs/foundry/announcements/2026-04
- **[S50]** Foundrynews.org — "AIP Evals explained: suites, LLM-as-a-judge and results in Workflow Lineage" (19 evaluators, results→lineage): https://foundrynews.org/posts/aip-evals-explained-suites-llm-as-a-judge-and-results-in-workflow-lineage
- **[S51]** Palantir Docs — AI FDE (modes/capabilities, AIP skills, admin config, security/governance): https://palantir.com/docs/foundry/ai-fde/overview/
- **[S52]** Palantir — Gotham applications (semantic, temporal, geospatial, full-text analysis; drag-and-drop objects): https://palantir.com/palantir-gotham/applications
- **[S53]** BD Emerson — "Palantir Gotham" (case management, targeting/fires/ISR workflows, geospatial, availability on request — internals largely not public): https://bdemerson.com/article/palantir-gotham
- **[S54]** Palantir — "Gotham: AI-Enabled Operations" white paper (AI recommendations from live ops data and all-mission learning; sensor tasking): https://palantir.com/assets/xrfr7uokpv1b/3A0y10xksgXENvRMNaAsUu/ed8f7f1ed534c0101f64536a85f7297b/Gotham_AI-Enabled_Operations_White_Paper.pdf
- **[S55]** Palantir Docs — Geospatial: add Foundry Ontology data to Gaia: https://palantir.com/docs/foundry/geospatial/add-ontology-data-to-gaia/
- **[S56]** Moraph Docs — "Palantir Gotham Integration & Governance" (records mapped to object/property types carrying markings + lineage references): https://docs.moraph.com/palantir-gotham-integration-and-governance/integrations
- **[S57]** Palantir Docs — Apollo core (release channels, plans & constraints, how Apollo works, air-gapped, remote hubs): https://palantir.com/docs/apollo/core/introduction/
- **[S58]** Palantir Docs — Apollo release channels & plans/constraints: https://palantir.com/docs/apollo/core/release-channels
- **[S59]** Palantir Blog — "Deploying Across Security Domains" (remote Apollo hubs for air-gapped/constrained networks): https://blog.palantir.com/deploying-across-security-domains-449c786d92c0
- **[S60]** Palantir — FedStart (ISVs deploy via Apollo into Palantir's accredited government environments): https://palantir.com/offerings/fedstart
- **[S61]** PAL4C — Apollo/FedStart & compute-unit metering overview (constraints gate upgrades; FedStart accreditation; compute-unit economics): https://pal4c.com/what-is-palantir-aip
- **[S62]** Palantir Docs — Ontology & AIP observability: https://palantir.com/docs/foundry/aip/aip-observability/

---

## Appendix — Verified Voyant Evidence Anchors (2026-12-08)

Every "Have/Partial" Voyant claim above traces to a real file verified in the tree today:

- **Ontology semantic layer** — `apps/ontology/models.py`: `ObjectType:23`, `Property:151`, `PropertyType:135`, `Object:217`, `LinkType:281`, `Link:358`, `Interface:424`, `StructType:483`, `SharedProperty:524`, `ValueType:572`, `ActionType:621`, `Function:734`, `PIIDetection:851`.
- **Kinetic layer (NOMOS)** — `apps/ontology/action_executor.py`: `ActionExecution:33`, `ActionExecutor:153`, `execute:174`, approval gate `_request_approval:211/594`, `check_rules:295`, `execute_side_effects:343`, `undo:391`.
- **Sandboxed function runner** — `apps/ontology/function_runner.py`: `FunctionRunner:138`, `run:158`, `validate_input:261`, `validate_output:300`, `_run_python:351`, `_run_typescript:419`.
- **Branching / scenarios** — `apps/ontology/branching.py` (create/diff/merge/conflict/lifecycle), `apps/ontology/scenarios.py` (create/compare/merge, `has_breaking_changes`).
- **Time travel (MNEMOSYNE)** — `apps/ontology/time_travel.py`: `TimeTravelService:93`, `query_by_version:160` (`FOR SYSTEM_VERSION AS OF`), `diff_versions:249` (`CHANGES BETWEEN VERSION…AND…`), `list_versions:325`.
- **Governance (AEGIS)** — `apps/governance/abac.py` (`ABACPolicy:50`, deny-overrides `:175`), `apps/governance/cell_security.py` (`CellSecurityPolicy:48`, row×column, `row_condition` with `$viewer.*`, allow/mask/deny), `apps/governance/middleware.py` (`GovernancePolicyMiddleware:264`, `_log_audit_event:93`, `_check_data_contracts:158`), RLS/column-mask enforced in `apps/sql/api.py:339` (`execute_with_governance`).
- **MCP tools (PYTHIA)** — `apps/mcp/` — **exactly 80** `@…tool(name=…)` registrations (verified), incl. `voyant.lineage` (`tools_catalog.py:43`), `voyant.preset:85`, `voyant.sources.list:97`.
- **NL→intent (PYTHIA/DELPHI foundation)** — `apps/intent/engine.py`: `PlanValidationError:40` (structural/security), cost/token caps `:407`, failover chain Groq→OpenAI→Anthropic→MiMo `:74`, MCP-tool plan prompt `:185`.
- **ML platform** — `apps/ml_platform/`: `register_model:162`, `predict:494`, `predict-batch:532`, `mlflow_api.py` (MLflow-compatible).
- **Streaming CDC (HERMES)** — `apps/streaming/cdc.py` (real polling CDC → Kafka `voyant.cdc.v1`), `apps/streaming/workflow.py`.
- **Scraper (HERMES)** — `apps/scraper/` (`deep_research_workflow.py`, `template_api.py`, 9 extraction arms, templates).
- **Capsules (PYTHIA/AGORA primitive)** — `apps/capsules/api.py`: install `:105`, run `:158`, certify `:266`, activate `:291`, suspend `:306`, export `:359`.
- **One-call analyze (CHRONOS/HEPHAESTUS)** — `apps/analysis/api.py:75` `analyze` → Temporal `AnalyzeWorkflow` (DuckDB + sklearn).
- **Temporal orchestration (CHRONOS)** — `apps/worker/worker_main.py` + `apps/worker/workflows/*` (ingest, profile, quality, analyze, regression, segmentation, GDPR, etc.).
- **SDKs / GraphQL (PANTHEON)** — `sdk/python` (~129 methods), `sdk/typescript` (~77), `sdk/go` (~56); `apps/graphql/schema.py` (graphene-django). (Java SDK removed as dead — never list it.)
- **Dashboard (PRISM/PANTHEON)** — `dashboard/` Lit app, Playwright-validated, 26 views. **Read-only today.**

**Explicitly NOT present (do not claim):** OWL/RDF/JSON-LD/OSI export; persistent data+code co-branching; marking propagation through derivation; export access-control propagation; computed-by-construction lineage incl. agents/evals; eval framework (suites/LLM-judge/experiments); LLM workflow builder + conversational agent builder (belong to somaAgent01); model↔ontology binding (predictions as object properties); app-builder governed write-back; model broker policy layer; edge inference; air-gapped continuous delivery (Apollo-class); metering; marketplace; notebooks; visual pipeline execution; certified SAP-class connectors; PII-label propagation.
