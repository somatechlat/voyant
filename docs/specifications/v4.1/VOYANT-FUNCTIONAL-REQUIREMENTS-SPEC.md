# Voyant v4.1 — Functional Requirements Specification

**Document ID:** VOYANT-FRS-4.1.0
**Version:** 4.1.0
**Date:** 2026-12-08
**Status:** Baseline — corrective truth-document (supersedes capability claims in VOYANT-SRS-V4.0 where they conflict)
**Compliance:** ISO/IEC/IEEE 29148:2018 (SRS) · ISO/IEC 25010:2011 (quality model) · ISO/IEC/IEEE 29119-1 (test alignment) · ISO 8601 · RFC 9110
**Audit basis:** Static verification against the repository tree at `voyant/` on 2026-12-08, including the uncommitted cleanup working tree (see §4.3).

---

## 1. Scope and Purpose

### 1.1 Purpose
This document is the **normative truth-document for the functional requirements of Voyant v4.1**. It specifies the functions the system SHALL have to be a Palantir-Foundry-class data intelligence platform, and it states, for every function, whether the requirement is currently **Implemented**, **Partial**, or **Missing** in the code base. Where VOYANT-SRS-V4.0 or marketing-facing documents claim more than the code delivers, **this document prevails**.

### 1.2 Scope
In scope: the functional requirements catalogue for the Voyant platform (server, dashboard, SDKs, CLI, deployment tooling) across nine domains: ontology/semantic layer, kinetic layer (governed operations), data integration, pipelines/transformation, analytics, AI/agents, governance/security, applications, and operations/deployment.

Out of scope: detailed internal design (see VOYANT-SAD-V4.0), module specifications (VOYANT-MOD-*), non-functional test procedures, and organizational process requirements.

### 1.3 Honesty constraints (normative for this document)
- **No aspirational language.** "Should", "will support", "aims to", "designed for" are forbidden in status-bearing statements. A requirement is either verified present, partially present (with the verified boundary stated), or absent.
- Every **Implemented** claim cites **Evidence**: a file path that was opened and inspected during the audit of 2026-12-08.
- Where verification was bounded (e.g. file-level inspection without runtime execution), the status reads `Partial — verification limited to X`.
- Dead or fake code that is being removed by the concurrent cleanup (§4.3) is recorded as **absent**, not as a capability.

### 1.4 Requirement language
Requirements use **SHALL** (mandatory), **SHOULD** (recommended), **MAY** (optional) per ISO/IEC/IEEE 29148 §5.2. Each requirement carries a unique ID `FR-VOY-F-###.##` under its parent function `VOY-F-###`.

---

## 2. Normative References

| Reference | Title | Use in this document |
|---|---|---|
| ISO/IEC/IEEE 29148:2018 | Systems and software engineering — Life cycle processes — Requirements engineering | Structure, requirement quality criteria (verifiable, unambiguous, singular) |
| ISO/IEC 25010:2011 | Systems and software Quality Requirements and Evaluation — Quality model | §8 quality requirements mapping |
| ISO/IEC/IEEE 29119-1:2022 | Software and systems engineering — Software testing | Acceptance-criteria testability conventions |
| ISO 8601:2019 | Date and time format | Timestamps in audit evidence and data contracts |
| RFC 9110 (2022) | HTTP Semantics | REST endpoint and webhook semantics |
| RFC 2104 / FIPS 198-1 | HMAC | Webhook signing (evidence: `apps/webhooks/services.py`) |
| NIST SP 800-53 / ISO/IEC 27001 | Security controls | Referenced by governance domain only as classification vocabulary |
| RULES.md (repo) | VIBE Coding Rules for Voyant | "No stubs/TODOs; documentation must match reality" — the driver for this corrective specification |

---

## 3. Terms and Abbreviations

| Term | Definition |
|---|---|
| **Ontology** | The typed semantic layer of the platform: object types, properties, links, interfaces, actions, and functions, mapped to backing datasets. |
| **Object Type** | Schema of a class of entities (e.g. `Customer`), with typed properties and an optional backing dataset mapping. |
| **Object (Instance)** | A single occurrence of an object type with a JSON property bag and optimistic-concurrency version. |
| **Link Type / Link** | Typed relationship between object types (cardinality 1:N or N:M) and a concrete link instance; traversable via the ontology query engine. |
| **Interface** | Shared property set implemented by multiple object types (polymorphic query surface). |
| **Action Type** | Governed operation definition: typed parameters, pre-conditions ("submission criteria"), side effects, undo rules, permission, approval gate. |
| **Function (ontology)** | Versioned server-side code unit (Python/TypeScript) with typed input/output schemas, attached to object types or action types, executed in a sandbox. |
| **Marking** | Mandatory security label attached to data that must propagate through all derivations and constrain model-visible data. **(Requirement only — not implemented.)** |
| **Backing Dataset** | Fully-qualified lakehouse table (Iceberg via Trino) that stores instances of an object type. |
| **CDC** | Change Data Capture. Distinguished here as *polling-based* (cursor increment) vs *WAL-based* (logical decoding). |
| **Computed Property** | Property whose value is derived by executing a Function at query/read time. |
| **HITL** | Human-in-the-loop: a mandatory human approval gate in an automated or agent workflow. |
| **Clearance** | A subject's authorization level compared against data classification/markings. |
| **RLS / Column Masking** | Row-Level Security filter injection and per-column value masking applied at the query layer. |
| **MCP** | Model Context Protocol. "Inbound" = Voyant exposes tools to AI clients; "outbound" = Voyant consumes external MCP servers. |
| **UPTP** | Universal Pipeline Template Package — Voyant's template execution router (`apps/uptp_core`). |
| **Capsule** | Installable, governed workflow artifact with capabilities and RBAC. **Integrity today is a SHA-256 content hash in the registry** (`apps/capsules/`); cryptographic (Ed25519) signing and a constitution signature are [TO BUILD]. |
| **Deep Connector** | A certified, first-class connector for a specific enterprise system (e.g. SAP) with delta-change semantics. |
| **Materialization** | Writing object-instance state back to the backing dataset so lakehouse and ontology agree. |
| **P0 / P1 / P2** | Priority: P0 = required for the platform claim of this release; P1 = required for enterprise adoption; P2 = differentiating backlog. |

---

## 4. System Overview (verified)

### 4.1 Architecture (factual)
Voyant is a Django (Django Ninja REST) monolith with PostgreSQL metadata storage, Trino+Iceberg as the lakehouse query layer, DuckDB for local/in-process analytics, Temporal for durable orchestration, Kafka for streaming, a Lit-based SPA dashboard, an MCP server exposing platform tools, and Docker Compose/Helm deployment assets.

### 4.2 Verified inventory (counted 2026-12-15)

Every count below is reproducible by `python3 scripts/verification/verify_doc_counts.py`
(the CI doc-truth gate), except where the Evidence column names a different command.

| Asset | Count | Evidence |
|---|---|---|
| Django apps | 29 (`apps.*` in INSTALLED_APPS; 33 packages under `apps/`) | `voyant_project/settings.py`; `apps/` directory listing |
| REST route declarations (Django Ninja) | 541 | `@*router.<verb>(` grep across `apps/` (`verify_doc_counts.py`) |
| MCP tools | 80 | `apps/mcp/tools_*.py` (`@mcp_app.tool`) |
| Ontology models | 14 model classes (ObjectType, ObjectTypeGroup, Property, Object, LinkType, Link, Interface, StructType, SharedProperty, ValueType, ActionType, Function, PIIDetection, QualityScore) plus 2 `TextChoices` enums | `apps/ontology/models.py` |
| Temporal workflows | 18 | `@workflow.defn` in `apps/` (all 18 registered in `apps/worker/worker_main.py`) |
| Temporal activities | 63 | `@activity.defn` in `apps/` (all 63 registered in default worker mode) |
| Dashboard views (Lit) | 26 (`view-*.ts`, each one `@customElement`) | `dashboard/src/views/` |
| SDKs | 3 (`sdk/python`, `sdk/typescript`, `sdk/go`) | `sdk/` |
| Test functions (`def test_`, incl. async) | 4,432 in `tests/` + `apps/`; collected by pytest (`testpaths = ["tests"]`, live count: CI) | `verify_doc_counts.py`; `python3 -m pytest --collect-only -q` |
| Helm charts | 2 (`infra/standalone/helm/voyant-udb`, `udb-api`) | `infra/standalone/helm/` |
| Deployment stacks | Docker Compose (integrated + standalone), k8s manifests, Tiltfile | `infra/` |

### 4.3 Concurrent cleanup (affects status baseline)
At audit time the uncommitted working tree deletes fake/dead components: `apps/governance/lib/atlas_client.py`, `apps/governance/lib/ranger_client.py`, `apps/ingestion/connectors.py`, `apps/ingestion/lib/cdc_service.py`, `apps/ingestion/lib/nifi_client.py`, and dashboard "SaaS" dead components. **Per instruction and RULES.md, these are recorded as absent.** Where a *real* replacement exists (e.g. polling-based CDC in `apps/streaming/cdc.py`), the replacement is what is graded.

### 4.4 Status definitions
| Status | Definition |
|---|---|
| **Implemented** | The function exists in production code with real logic, is reachable (API/CLI/UI/worker), and evidence was inspected. Known limitations are stated in the entry. |
| **Partial** | Some required behaviour is real and verified; one or more mandatory sub-behaviours are absent or unverified. The verified boundary is stated. |
| **Missing** | No real implementation exists (absent, or removed as fake during cleanup). |

---

## 5. Functional Requirements Catalogue

Format per function: description; key inputs/outputs; child requirements with per-child status; **Status / Priority**; testable acceptance criteria; Evidence (Implemented) or Plan reference (Missing: `v4.2 backlog — not scheduled` unless noted).

Capability numbers in parentheses map to the 74-capability inventory (§7).

### 5.1 Domain I — Ontology / Semantic Layer

#### VOY-F-010 — Object Types with Typed Properties and Backing-Source Mappings (cap 1)
**Description.** Define object types with typed properties (string, integer, float, boolean, date, timestamp, enum, array, map, struct, geopoint), required flags, defaults, validation rules, schema versioning, and a backing-dataset mapping (Iceberg table + primary-key column) used to translate semantic queries into Trino SQL.
**Inputs/outputs.** In: type/property definitions via REST, GraphQL, CLI, MCP tools. Out: persisted type schema (versioned), typed instances.
**Status: Implemented · Priority: P0**
- `FR-VOY-F-010.01` (Implemented) The system SHALL define object types with a unique name, description, auto-incrementing schema version, and soft deletion.
- `FR-VOY-F-010.02` (Implemented) The system SHALL validate instance properties against the type schema at create/update (type coercion, required, defaults, custom rules).
- `FR-VOY-F-010.03` (Implemented) The system SHALL map each object type to a backing dataset (`backing_dataset`, `primary_key_column`) and push filtering/aggregation to that dataset.
**Acceptance criteria.** (a) Creating an object whose property violates `validation_rules` returns 4xx with the offending rule named — testable via `apps/ontology` API tests. (b) An object type with `backing_dataset` set can be queried and results are produced by Trino SQL against that table. (c) Updating a property definition increments `ObjectType.version`.
**Evidence.** `apps/ontology/models.py` (ObjectType, Property, PropertyType), `apps/ontology/validators.py`, `apps/ontology/query_engine.py`, `apps/ontology/services.py`, `apps/ontology/api.py`.

#### VOY-F-011 — Link Types (1:N, N:M) with Universal Traversal (cap 2)
**Description.** Typed relationships between object types with explicit cardinality, and traversable link instances.
**Status: Implemented · Priority: P0**
- `FR-VOY-F-011.01` (Implemented) The system SHALL define link types with cardinality (1:N, N:M) between source and target object types and enforce referential integrity for link instances.
- `FR-VOY-F-011.02` (Implemented) The system SHALL traverse links from any object with bounded depth (recursive traversal service).
- `FR-VOY-F-011.03` (Partial) Link traversal SHALL be available consistently across REST, GraphQL, MCP tools and dashboard surfaces. *(Verified for REST/MCP; GraphQL and dashboard coverage not individually inspected.)*
**Acceptance criteria.** (a) Creating a link whose endpoints violate declared cardinality is rejected. (b) `traverse(object_id, depth=n)` returns the linked subgraph within depth n. (c) Deleting a linked object type with live links is blocked (`PROTECT`).
**Evidence.** `apps/ontology/models.py` (LinkType, Link), `apps/ontology/services.py` (`traverse`), `apps/ontology/api.py`, `apps/mcp/tools_ontology.py`.

#### VOY-F-012 — Interfaces and Polymorphism (cap 3)
**Description.** Shared-property interfaces implemented by multiple object types, queryable polymorphically.
**Status: Implemented · Priority: P1**
- `FR-VOY-F-012.01` (Implemented) The system SHALL define interfaces as sets of shared properties and allow object types to implement them (explicit shared-property mapping).
- `FR-VOY-F-012.02` (Implemented) The system SHALL execute interface-scoped queries returning heterogeneous object types conforming to the interface, with cursor pagination.
**Acceptance criteria.** (a) A query over an interface returns instances of ≥2 distinct implementing types. (b) An object missing a required shared property cannot be registered under the interface.
**Evidence.** `apps/ontology/models.py` (Interface, SharedProperty), `apps/ontology/query_engine.py` (`interface_query`, `InterfaceQueryParams`).

#### VOY-F-013 — Function-Backed Computed Properties (cap 4)
**Description.** Properties whose values are derived by executing versioned Functions, including aggregations over linked objects.
**Status: Partial · Priority: P0**
- `FR-VOY-F-013.01` (Implemented) The system SHALL allow Functions (typed input/output schemas) to be attached to object types.
- `FR-VOY-F-013.02` (Missing) The system SHALL evaluate computed properties at read/query time and return them alongside stored properties.
- `FR-VOY-F-013.03` (Missing) The system SHALL cache/materialize computed values with invalidation on dependency change.
**Partial — verification boundary:** the Function model, attachment, and sandboxed execution are real; no query path returns computed property values, and no dependency-invalidation mechanism exists.
**Acceptance criteria.** (a) Reading an object with a computed property returns the function-derived value; (b) modifying an input object changes the computed value on next read; (c) a failing function yields a typed error, never a fabricated value.
**Evidence (present part).** `apps/ontology/models.py` (Function), `apps/ontology/function_runner.py`. **Plan (absent part):** v4.2 backlog — not scheduled.

#### VOY-F-014 — Object Instances with History and Materialization (cap 5)
**Description.** Instance CRUD, batch/upsert, optimistic concurrency, per-object change history, and write-back of instance state to the backing dataset.
**Status: Partial · Priority: P0**
- `FR-VOY-F-014.01` (Implemented) The system SHALL support instance create/read/update/soft-delete, batch create, upsert, and optimistic concurrency via a version field.
- `FR-VOY-F-014.02` (Partial) The system SHALL retain per-object history. *(Action executions snapshot `previous_values` per action (`ActionExecution`); no general property-level history table for non-action edits.)*
- `FR-VOY-F-014.03` (Missing) The system SHALL materialize instance state back to the backing dataset so lakehouse tables and ontology state converge.
**Acceptance criteria.** (a) Concurrent updates with a stale version return 409. (b) Every governed edit is reconstructable from history (fails today for direct API updates). (c) After instance update, the backing dataset row reflects the update within a bounded sync interval.
**Evidence (present part).** `apps/ontology/models.py` (Object), `apps/ontology/services.py` (batch_create, upsert), `apps/ontology/action_executor.py` (ActionExecution.previous_values). **Plan (absent part):** v4.2 backlog — not scheduled.

#### VOY-F-015 — Render and Display Hints (cap 6)
**Description.** Declarative hints (labels, formatting, iconography, ordering, visibility) driving auto-generated UI for ontology types.
**Status: Partial · Priority: P2**
- `FR-VOY-F-015.01` (Partial) The system SHALL carry display metadata per property. *(Free-form `metadata` JSON with `display_name`/`description`; no typed hint schema.)*
- `FR-VOY-F-015.02` (Missing) The system SHALL expose a typed render-hint vocabulary consumed by auto-generated object views and app widgets.
**Acceptance criteria.** (a) A hint schema validates at type-definition time (rejects unknown hint keys); (b) auto-generated views honour the hints without per-view configuration.
**Evidence (present part).** `apps/ontology/models.py` (Property.metadata). **Plan:** v4.2 backlog — not scheduled.

#### VOY-F-016 — Time-Series and Geospatial as First-Class Facets (cap 7)
**Description.** Native typing, indexing, and query operators for temporal series and geospatial data on ontology objects.
**Status: Partial · Priority: P1**
- `FR-VOY-F-016.01` (Partial) Geospatial values SHALL be first-class (typed property `geopoint`; `near()` geo filter and pagination in the query engine). *(Geo filtering verified; no spatial index or geometry types beyond point.)*
- `FR-VOY-F-016.02` (Partial) Time-series SHALL be first-class. *(Tumbling-window aggregation over Kafka streams exists (`apps/streaming/windowed_aggregation.py`); no time-series property type, resampling, or series operators on the ontology.)*
**Acceptance criteria.** (a) `near()` returns objects within a radius, ordered by distance; (b) a time-series property supports windowed aggregation through the ontology API without raw SQL.
**Evidence.** `apps/ontology/query_engine.py` (`GeoNearFilter`), `apps/ontology/models.py` (PropertyType.GEOPOINT), `apps/streaming/windowed_aggregation.py`.

#### VOY-F-017 — Scenario / What-If Awareness (cap 8)
**Description.** Isolated hypothetical changes to ontology state, impact comparison against the base, and governed merge of approved scenarios.
**Status: Partial · Priority: P1**
- `FR-VOY-F-017.01` (Implemented) The system SHALL create scenarios from an ontology snapshot, apply hypothetical schema/instance changes, diff against base, and merge approved scenarios.
- `FR-VOY-F-017.02` (Missing) Scenarios SHALL cover data-level simulation (compute model/pipeline outcomes under hypothetical data), not only schema-level changes.
**Acceptance criteria.** (a) Changes applied in a scenario are invisible to base queries until merged; (b) scenario diff lists each added/removed/modified type, property, link.
**Evidence (present part).** `apps/ontology/scenarios.py`. **Plan (absent part):** v4.2 backlog — not scheduled.

### 5.2 Domain II — Kinetic Layer (Governed Operations)

#### VOY-F-020 — Action Types with Typed Parameters (cap 9)
**Description.** Governed operation definitions with JSON parameter schemas, target object type, lifecycle status (draft/active/deprecated), versioning, and required permission.
**Status: Implemented · Priority: P0**
- `FR-VOY-F-020.01` (Implemented) The system SHALL define action types with typed parameter lists, target object type, status, version, and permission requirement.
- `FR-VOY-F-020.02` (Implemented) The system SHALL validate submitted parameters against the schema and reject unknown/missing parameters.
**Acceptance criteria.** (a) Executing an action with a missing required parameter is rejected before any write; (b) an action type name is unique per tenant among non-deleted types.
**Evidence.** `apps/ontology/models.py` (ActionType), `apps/ontology/action_executor.py`, `apps/ontology/action_executor_tests.py`.

#### VOY-F-021 — Submission Criteria (Pre-Write Validation) (cap 10)
**Description.** Declarative pre-condition rules evaluated before any action write (e.g. status checks, value predicates).
**Status: Implemented · Priority: P0**
- `FR-VOY-F-021.01` (Implemented) The system SHALL evaluate `rules` pre-conditions on the target object before executing an action and abort with a typed reason on failure.
- `FR-VOY-F-021.02` (Implemented) The system SHALL never partially apply an action when a pre-condition fails (validation precedes writes).
**Acceptance criteria.** (a) An action whose `status_check` rule fails returns a failure result and leaves object state unchanged; (b) rule evaluation order is deterministic.
**Evidence.** `apps/ontology/models.py` (ActionType.rules), `apps/ontology/action_executor.py` (pre-execution validation path).

#### VOY-F-022 — Function-Backed Actions (Multi-Object Edits) (cap 11)
**Description.** Actions whose body is a sandboxed Function able to edit multiple objects atomically.
**Status: Partial · Priority: P1**
- `FR-VOY-F-022.01` (Implemented) Functions SHALL be attachable to action types and executed in the function sandbox as the action body.
- `FR-VOY-F-022.02` (Missing) Multi-object edits performed by an action SHALL commit atomically (all-or-nothing across objects) with a single undo unit.
**Acceptance criteria.** (a) A function-backed action touching N objects either commits all N changes or none; (b) undo reverts the whole unit.
**Evidence (present part).** `apps/ontology/models.py` (Function.attached_to_action), `apps/ontology/function_runner.py`. **Plan:** v4.2 backlog — not scheduled.

#### VOY-F-023 — Side Effects (Notifications, Webhooks, External APIs) (cap 12)
**Description.** Post-execution side effects declared on action types: webhook dispatch, notifications, audit entries, field updates.
**Status: Partial · Priority: P1**
- `FR-VOY-F-023.01` (Partial) The system SHALL dispatch declared side effects after successful action execution. *(`webhook` (HTTP POST), `audit_log`, `field_update` are real; the `notification` handler is a documented log-only stub in the action executor.)*
- `FR-VOY-F-023.02` (Partial) Webhooks SHALL be signed. *(The standalone webhooks service signs HMAC-SHA256 with retries/backoff; the action-executor webhook handler sends unsigned POSTs — inconsistent paths.)*
**Acceptance criteria.** (a) After an action with a webhook side effect, the target URL receives the payload within 10 s; (b) every webhook delivery from the platform carries an HMAC signature verifiable by the receiver; (c) notification side effects create real user-visible notifications.
**Evidence.** `apps/ontology/action_executor.py` (`execute_side_effects`, `_side_effect_webhook`, `_side_effect_notification` — stub documented), `apps/webhooks/services.py`, `apps/notifications/api.py`.

#### VOY-F-024 — Per-Object Action Logs and Approval Workflows (cap 13)
**Description.** Immutable per-object action execution log with before-state snapshots, undo support, and human approval gates.
**Status: Implemented · Priority: P0**
- `FR-VOY-F-024.01` (Implemented) The system SHALL record every action execution with actor, parameters, and `previous_values` snapshot.
- `FR-VOY-F-024.02` (Implemented) The system SHALL support undo of undoable actions via declared undo rules or full property revert, refusing double-undo.
- `FR-VOY-F-024.03` (Implemented) Action types with `requires_approval` SHALL create an approval request instead of executing; the approvals service supports create/approve/reject, auto-approve rules, and escalation windows.
**Acceptance criteria.** (a) `GET` on an object's action log returns every execution with actor and timestamp; (b) undo restores `previous_values` exactly; (c) an approval-gated action writes nothing until approved.
**Evidence.** `apps/ontology/action_executor.py` (ActionExecution, `undo`, `_request_approval`), `apps/approvals/models.py` (ApprovalRequest, ApprovalRule), `apps/approvals/services.py` (ApprovalService), `apps/approvals/api.py`.

#### VOY-F-025 — Server-Side Functions with Typed Imports and Governed Runtime (cap 14)
**Description.** Versioned server-side function runtime: Python/TypeScript units with typed I/O schemas, timeouts, memory limits, sandboxed execution, lifecycle status.
**Status: Implemented · Priority: P0**
- `FR-VOY-F-025.01` (Implemented) The system SHALL execute Functions in an isolated subprocess runtime with timeout enforcement and typed input/output schemas.
- `FR-VOY-F-025.02` (Implemented) The system SHALL version functions (draft/published/deprecated) and track provenance (`created_by`).
- `FR-VOY-F-025.03` (Partial) Function imports SHALL be governed (allow-listed dependencies). *(Sandbox is subprocess-based with the app's interpreter; no verified dependency allow-list — verification limited to the runner module.)*
**Acceptance criteria.** (a) A function exceeding `timeout_seconds` is terminated and yields a typed error; (b) output violating `output_schema` is rejected; (c) a function cannot read files outside its working directory (verify via adversarial test).
**Evidence.** `apps/ontology/function_runner.py` (subprocess sandbox, Python + TypeScript paths), `apps/ontology/models.py` (Function), `apps/ontology/function_runner_tests.py`.

### 5.3 Domain III — Data Integration

#### VOY-F-030 — Connector Library and Signed Plugin Framework (cap 15)
**Description.** A broad connector library and a signed-plugin framework allowing third parties to extend ingestion.
**Status: Partial · Priority: P0**
- `FR-VOY-F-030.01` (Partial) The system SHALL provide first-party connectors. *(Real sources: PostgreSQL/DuckDB/Trino-backed lakehouse, Kafka, MQTT sensors, web scraping (9 extraction arms + deep research v2), Airbyte-orchestration client. The generic connector framework (MySQL/S3) was removed as fake during cleanup.)*
- `FR-VOY-F-030.02` (Missing) The system SHALL support signed third-party connector plugins with capability declarations and verification at install time.
**Acceptance criteria.** (a) Installing an unsigned connector plugin is rejected; (b) a catalogue lists ≥20 working connectors with auth profiles (fails today).
**Evidence (present part).** `apps/ingestion/lib/airbyte_client.py`, `apps/sensors/api_ingest.py`, `apps/scraper/`, `apps/discovery/api.py`. **Plan:** v4.2 backlog — not scheduled.

#### VOY-F-031 — Hybrid Connectivity Agent (Outbound-Only Tunnels) (cap 16)
**Description.** An on-premises agent that establishes outbound-only tunnels so cloud control planes can reach private data sources without inbound firewall rules.
**Status: Missing · Priority: P0**
- `FR-VOY-F-031.01` (Missing) The system SHALL ship a connectivity agent that registers with the control plane over outbound TLS and proxies authorized queries/ingestion.
- `FR-VOY-F-031.02` (Missing) All agent traffic SHALL be mutually authenticated and tenant-scoped; no inbound ports required.
**Acceptance criteria.** (a) A source on a private network reachable only by the agent can be ingested with zero inbound firewall changes; (b) killing the agent tunnel cleanly fails in-flight requests with typed errors.
**Evidence.** No implementation found (grep for tunnel/agent frameworks: no hits in `apps/`). **Plan:** v4.2 backlog — not scheduled.

#### VOY-F-032 — Certified Deep Connectors (SAP/Salesforce-Class) (cap 17)
**Description.** Certified per-system connectors with full object-model mapping and incremental/delta extraction.
**Status: Missing · Priority: P1**
- `FR-VOY-F-032.01` (Missing) The system SHALL provide certified deep connectors for at least one ERP and one CRM system, including delta extraction and schema mapping.
**Acceptance criteria.** (a) An SAP or Salesforce source syncs ≥100 business objects with delta-only re-sync; (b) connector passes a certification test suite.
**Evidence.** No implementation found. **Plan:** v4.2 backlog — not scheduled.

#### VOY-F-033 — Batch + Streaming Syncs and CDC (cap 18)
**Description.** Scheduled batch ingestion, continuous streaming ingestion, and change-data capture from operational databases.
**Status: Partial · Priority: P0**
- `FR-VOY-F-033.01` (Implemented) The system SHALL run batch ingestion jobs with durable orchestration (Temporal `IngestDataWorkflow`) and job tracking.
- `FR-VOY-F-033.02` (Implemented) The system SHALL capture PostgreSQL changes via polling-based CDC (cursor column, `voyant.cdc.v1` envelope, resumable cursor state) as long-running processes.
- `FR-VOY-F-033.03` (Partial) Streaming syncs SHALL be continuous. *(Real Kafka I/O, windowed aggregation job, and CDC capture process; orchestration of these as managed platform jobs is only partially wired (streaming API + StreamingJobWorkflow), and a WAL-based `CDCWorkflow` exists in `apps/worker/workflows/cdc_workflow.py` but is NOT registered in the worker — dead code pending cleanup.)*
- `FR-VOY-F-033.04` (Missing) WAL-based CDC (logical decoding, DELETE capture, INSERT/UPDATE distinction) and non-PostgreSQL CDC.
**Acceptance criteria.** (a) A polling CDC run resumes from persisted cursor after restart without data loss; (b) an updated row appears in the sink topic within the poll interval; (c) documented limits (no DELETE capture) are enforced, not silently faked.
**Evidence.** `apps/streaming/cdc.py` (honest semantics docstring), `apps/streaming/cdc_capture.py`, `apps/streaming/kafka_io.py`, `apps/worker/workflows/ingest_workflow.py`, `apps/worker/worker_main.py` (registration list).

#### VOY-F-034 — Structured / Semi-Structured / Unstructured and Media Ingestion (cap 19)
**Description.** Ingestion of arbitrary shapes: tables, JSON/logs, documents, and media, with per-shape extraction.
**Status: Partial · Priority: P1**
- `FR-VOY-F-034.01` (Implemented) The system SHALL ingest structured tables, semi-structured JSON, and unstructured web text (scraper: 9 extraction arms, deep research v2, parsing pipeline).
- `FR-VOY-F-034.02` (Partial) Sensor/time-series ingestion SHALL be supported (MQTT→HTTP→Postgres→DuckDB chain with device registry and ingest events).
- `FR-VOY-F-034.03` (Missing) Media ingestion (images, audio, video) with metadata extraction and storage-tier management.
**Acceptance criteria.** (a) A scraped page yields structured artefacts within one job run; (b) an MQTT sensor reading is queryable in the analytics store within seconds; (c) uploading an image produces extracted metadata (fails today).
**Evidence.** `apps/scraper/` (`workflow.py`, `deep_research/`, `parsing/`, `template_sdk.py`), `apps/sensors/api_ingest.py`, `apps/ingestion/lib/sensor_store.py`.

#### VOY-F-035 — Prebuilt Semantic Source Packages (cap 20)
**Description.** Installable packages that bring a source system's schema plus matching ontology types, pipelines, and dashboards.
**Status: Missing · Priority: P2**
- `FR-VOY-F-035.01` (Missing) The system SHALL distribute prebuilt semantic packages per source system, installable into a tenant with dependency resolution.
**Acceptance criteria.** (a) Installing a package yields working object types, sync jobs, and a starter dashboard without manual authoring.
**Evidence.** No implementation found. **Plan:** v4.2 backlog — not scheduled.

#### VOY-F-036 — Schema Inference and Drift Detection (cap 21)
**Description.** Automatic schema inference at discovery time and ongoing detection of source schema drift with alerting.
**Status: Partial · Priority: P0**
- `FR-VOY-F-036.01` (Partial) The system SHALL infer source schemas at discovery. *(Discovery/service registration and schema-evolution tracking with DuckDB persistence exist; breadth of inference per connector limited.)*
- `FR-VOY-F-036.02` (Partial) The system SHALL detect schema drift and notify. *(Schema evolution tracking is real; the previous drift-detection math was removed as dead code and is being rebuilt — currently absent.)*
**Acceptance criteria.** (a) Adding a column to a source table produces a recorded schema-evolution event and a notification; (b) breaking changes block dependent pipeline merges.
**Evidence.** `apps/governance/lib/schema_evolution.py`, `apps/ingestion/lib/quality_rules.py`, `apps/discovery/api.py`. **Plan (drift math):** rebuild in progress (v4.2).

### 5.4 Domain IV — Pipelines / Transformation

#### VOY-F-040 — Visual DAG Builder with Pre-Merge Schema Validation (cap 22)
**Description.** Authoring of pipeline DAGs with cycle detection, topological validation, and schema-compatibility checks before a pipeline becomes runnable/mergeable.
**Status: Partial · Priority: P0**
- `FR-VOY-F-040.01` (Implemented) The system SHALL author pipelines/steps via API and validate DAGs (cycle detection, topological order, optional schema compatibility) before execution.
- `FR-VOY-F-040.02` (Missing) A visual drag-and-drop DAG builder in the dashboard with live schema-propagation preview.
**Acceptance criteria.** (a) Submitting a cyclic DAG returns `DAGValidationError` with the cycle path; (b) schema-incompatible edge is flagged pre-merge with the conflicting fields named.
**Evidence.** `apps/pipelines/models.py` (Pipeline, PipelineStep), `apps/pipelines/validator.py`, `apps/pipelines/api.py`, `dashboard/src/views/view-pipelines.ts` (list/status UI only).

#### VOY-F-041 — Declarative Code Transforms (cap 23)
**Description.** A library of declarative, composable transforms with declared inputs/outputs.
**Status: Implemented · Priority: P0**
- `FR-VOY-F-041.01` (Implemented) The system SHALL provide declarative transforms (filter, map, join, aggregate, sort, dedup, flatten) behind a registry, each with declared input/output schemas.
**Acceptance criteria.** (a) Each transform passes unit tests on sample data; (b) an unknown transform type in a DAG is rejected at validation.
**Evidence.** `apps/pipelines/transforms.py` (TransformBase + 7 implementations + TransformRegistry).
**Note.** Transform *execution* depends on VOY-F-048 (Missing); the library and its tests are real.

#### VOY-F-042 — Notebooks and Git-Backed Repositories (cap 24)
**Description.** In-platform notebooks with kernel execution and Git-backed code repositories for pipeline/transform code.
**Status: Missing · Priority: P1**
- `FR-VOY-F-042.01` (Missing) The system SHALL provide executable notebooks with reproducible runs and versioned outputs.
- `FR-VOY-F-042.02` (Missing) The system SHALL store transformation/agent code in Git-backed repositories with commit history and review.
**Acceptance criteria.** (a) A notebook run is reproducible from its pinned environment and revision; (b) repository commits are attributable and diffable in-platform.
**Evidence.** No notebook implementation found (grep `notebook` across `apps/`: no hits). **Plan:** v4.2 backlog — not scheduled.

#### VOY-F-043 — Transactional Dataset Versioning (cap 25)
**Description.** Datasets are transactional, versioned resources with snapshot isolation, time travel, and diffs.
**Status: Partial · Priority: P1**
- `FR-VOY-F-043.01` (Implemented) Datasets SHALL support snapshot versioning and time travel (query by snapshot version or timestamp, version listing, version diff) via Iceberg-on-Trino.
- `FR-VOY-F-043.02` (Missing) Dataset versions SHALL support branch-scoped writes and per-branch reads (see VOY-F-044).
**Acceptance criteria.** (a) `FOR SYSTEM_TIME AS OF` queries return historical rows; (b) version diff lists added/removed/changed rows; (c) rollback to a prior version is possible as a new transaction.
**Evidence.** `apps/ontology/time_travel.py` (Iceberg snapshot/time-travel/diff via Trino `$snapshots`; the former REST catalog client was removed 2026-12-09 as unbacked).

#### VOY-F-044 — Data + Code Co-Branching with Per-Branch Builds (cap 26)
**Description.** A single branching model spanning datasets, code, ontology, and applications, where each branch has isolated data and its own builds.
**Status: Missing · Priority: P0**
- `FR-VOY-F-044.01` (Missing) A branch SHALL isolate data AND code together; writes in a branch SHALL NOT affect main until merge.
- `FR-VOY-F-044.02` (Missing) Each branch SHALL trigger independent builds (pipelines, tests) with per-branch status.
**Acceptance criteria.** (a) A branch can modify a transform and backfill a dataset without touching main; (b) branch builds run isolated and report status per commit.
**Evidence.** Ontology-schema branching exists (`apps/ontology/branching.py`) but is schema-only — no data+code co-branching (see §4.3 cleanup scope). **Plan:** v4.2 backlog — not scheduled.

#### VOY-F-045 — Merge Tooling (Diffs, Conflicts, Branch Merges) (cap 27)
**Description.** First-class diff/merge across branches with conflict detection and resolution tooling.
**Status: Partial · Priority: P1**
- `FR-VOY-F-045.01` (Implemented) The system SHALL diff ontology branches and merge them with conflict detection.
- `FR-VOY-F-045.02` (Missing) Merge tooling SHALL cover datasets and code (three-way diffs, conflict resolution UI, merge gates).
**Acceptance criteria.** (a) Merging two branches that modify the same property yields a named conflict, never a silent overwrite; (b) dataset merges are atomic and audited.
**Evidence.** `apps/ontology/branching.py` (merge + conflict detection, diff), `apps/ontology/branching_api.py`. **Plan (data/code):** v4.2 backlog — not scheduled.

#### VOY-F-046 — Incremental Build System (cap 28)
**Description.** Builds that recompute only jobs affected by upstream changes, with dependency-graph-based invalidation.
**Status: Missing · Priority: P1**
- `FR-VOY-F-046.01` (Missing) The system SHALL compute the affected-job set from the dependency graph and re-run only those jobs.
**Acceptance criteria.** (a) A one-row upstream change triggers re-execution of exactly the dependent jobs (measured against the lineage graph); (b) unaffected jobs are skipped and this is observable in build logs.
**Evidence.** No incremental build engine found (pipeline execution itself is absent — VOY-F-048). **Plan:** v4.2 backlog — not scheduled.

#### VOY-F-047 — Streaming / Always-On Pipelines (cap 29)
**Description.** Long-running, continuously executing pipeline logic with windowing, state, and lifecycle control.
**Status: Partial · Priority: P1**
- `FR-VOY-F-047.01` (Implemented) The system SHALL run long-lived streaming jobs: Python tumbling-window aggregation (Kafka→Kafka, event-time semantics, allowed lateness, flush-on-shutdown) and polling CDC capture.
- `FR-VOY-F-047.02` (Partial) The system SHALL integrate Apache Flink for stateful streaming. *(A real Flink REST client with full job lifecycle exists; the repository ships NO Flink job artifacts and no Flink jobs run — Flink SQL submission was removed as fake.)*
- `FR-VOY-F-047.03` (Missing) Always-on pipeline DAGs with restart policies, exactly-once semantics, and unified batch/stream scheduling.
**Acceptance criteria.** (a) A windowed job aggregates correctly across restarts without double counting windows beyond allowed lateness; (b) Flink job submission deploys and monitors a real job artifact (fails today).
**Evidence.** `apps/streaming/windowed_job.py`, `apps/streaming/windowed_aggregation.py`, `apps/streaming/flink_client.py`, `apps/streaming/workflow.py` (StreamingJobWorkflow).

#### VOY-F-048 — Pipeline Execution Engine (substrate for caps 22–29)
**Description.** The engine that actually executes pipeline DAGs: step runners, scheduling, retries, step-level run records, artifacts.
**Status: Missing · Priority: P0**
- `FR-VOY-F-048.01` (Missing) The system SHALL execute pipeline runs end-to-end, producing per-step run records and outputs.
- `FR-VOY-F-048.02` (Missing) Execution failures SHALL mark runs failed with typed errors and be retryable per-step.
**Acceptance criteria.** (a) `POST /pipelines/{id}/run` completes a multi-step pipeline and `GET /runs/{id}/detail` shows every step's real inputs/outputs; (b) no run is ever reported "running/completed" without a real executor (currently violated: the API starts `PipelineExecutionWorkflow`, which is defined nowhere in the codebase, and marks the run "running" even when the start fails).
**Evidence (of absence).** `apps/pipelines/api.py` (`trigger_run` references `PipelineExecutionWorkflow`; grep shows the only occurrence is the call site). `apps/worker/worker_main.py` (no such workflow registered). Fake execution facade removed during cleanup (§4.3). **Plan:** v4.2 backlog — not scheduled.

### 5.5 Domain V — Analytics

#### VOY-F-050 — Table-Scale One-Call Analysis (cap 30 — analysis half)
**Description.** A single API call that profiles, computes KPIs, runs analyzers, and produces artifacts over table-scale data (Temporal + DuckDB + sklearn).
**Status: Implemented · Priority: P0**
- `FR-VOY-F-050.01` (Implemented) The system SHALL execute an analysis pipeline (profiling, KPIs, analyzer chain, artifact generation) as a durable workflow from one request, with tenant access validation and policy application.
- `FR-VOY-F-050.02` (Implemented) Analysis jobs SHALL be tracked (status, progress, result summary, error) and cancellable via the jobs surface.
**Acceptance criteria.** (a) `POST /analyze` with a table returns a job whose summary contains computed statistics; (b) a table outside the tenant namespace returns 403; (c) workflow failure marks the job `failed` with the error.
**Evidence.** `apps/analysis/api.py` (analyze → `AnalyzeWorkflow.run`), `apps/worker/workflows/analyze_workflow.py`, `apps/worker/activities/stats_activities.py`, `apps/worker/activities/profile_activities.py`.

#### VOY-F-051 — Object and Time-Series Analysis (Canvas, Graph, Formulas, Window Functions) (cap 31)
**Description.** Analysis over ontology objects and time series: graph exploration, formula-driven derived series, window functions.
**Status: Partial · Priority: P1**
- `FR-VOY-F-051.01` (Partial) Object-graph analysis SHALL be available. *(Ontology graph view with multi-select, edge creation, export exists in the dashboard; object analytics limited to query/aggregate engine primitives.)*
- `FR-VOY-F-051.02` (Partial) Time-series analysis SHALL include window functions. *(Tumbling-window aggregation exists in streaming; no formula/expression language or windowed query surface on objects.)*
**Acceptance criteria.** (a) A user can compute a 7-day rolling average of an object property without writing SQL; (b) canvas formula changes recompute interactively (fails today).
**Evidence.** `apps/ontology/query_engine.py` (aggregate_query, count_query), `dashboard/src/views/view-ontology.ts`, `apps/streaming/windowed_aggregation.py`.

#### VOY-F-052 — Visualization Grammar, Pivots, Maps, Timelines (cap 32)
**Description.** A composable visualization specification plus specialized renderers (pivot tables, maps, timelines).
**Status: Partial · Priority: P1**
- `FR-VOY-F-052.01` (Partial) The system SHALL render charts/tables/maps from widget configs. *(13 widget types incl. bar/line/pie/area/scatter/table/metric/KPI/text/iframe/map/heatmap/custom.)*
- `FR-VOY-F-052.02` (Missing) A declarative visualization grammar (marks/scales/encodings) shared across surfaces.
- `FR-VOY-F-052.03` (Missing) Pivot tables and timeline renderers.
**Acceptance criteria.** (a) The same grammar spec renders identically in dashboard, embed, and API-returned SVG; (b) a pivot of a 1M-row table renders under 2 s (measured).
**Evidence.** `apps/dashboard_builder/models.py` (WidgetType), `dashboard/src/views/view-dashboard.ts`. **Plan:** v4.2 backlog — not scheduled.

#### VOY-F-053 — Parameterized, Shareable, Embeddable Dashboards (+ boards, cap 30 boards half) (cap 33)
**Description.** Dashboard builder with parameters, sharing controls, embedding, and board-style organization.
**Status: Partial · Priority: P0**
- `FR-VOY-F-053.01` (Implemented) The system SHALL create/read/update/delete dashboards composed of configured widgets (typed widget catalogue), tenant-scoped.
- `FR-VOY-F-053.02` (Missing) Dashboards SHALL accept typed parameters bound to widget queries and refresh on parameter change.
- `FR-VOY-F-053.03` (Missing) Dashboards SHALL be shareable via governed links/embeds (scoped, expiring, permission-inheriting).
**Acceptance criteria.** (a) Two widgets bound to the same parameter update together; (b) an embed URL enforces the viewer's permissions and markings (markings pending VOY-F-081).
**Evidence.** `apps/dashboard_builder/models.py`, `apps/dashboard_builder/api.py`, `dashboard/src/views/view-dashboards.ts`. **Plan:** v4.2 backlog — not scheduled.

#### VOY-F-054 — Global Identifiers and Cross-Filtering (cap 34)
**Description.** Stable global object identifiers usable across systems, and cross-filtering between widgets/objects.
**Status: Missing · Priority: P1**
- `FR-VOY-F-054.01` (Missing) The system SHALL maintain global identifiers for objects resolvable across datasets, ontology, and external systems.
- `FR-VOY-F-054.02` (Missing) Selection in one widget SHALL filter linked widgets/objects (cross-filter) within a dashboard or app.
**Acceptance criteria.** (a) The same physical entity carries one identifier across ≥2 source systems after matching; (b) selecting a region filters all bound widgets within 500 ms.
**Evidence.** No implementation found (identifiers are per-tenant UUIDs only). **Plan:** v4.2 backlog — not scheduled.

### 5.6 Domain VI — AI / Agents

#### VOY-F-060 — Multi-Vendor Model Broker (cap 35)
**Description.** A broker across hosted, open-weight, and customer-hosted models with selection policy (cost, capability, residency, residency-of-data rules).
**Status: Partial · Priority: P0**
- `FR-VOY-F-060.01` (Implemented) The system SHALL manage providers/models (CRUD), an active configuration, and a failover chain across providers with per-provider failure isolation.
- `FR-VOY-F-060.02` (Missing) A policy layer SHALL route per request by data classification, cost ceiling, capability, and residency constraints.
**Acceptance criteria.** (a) With the primary provider down, requests fail over to the next provider without caller changes; (b) a request carrying restricted markings is refused by non-compliant providers (fails today).
**Evidence.** `apps/llm_providers/models.py` (LLMProvider, LLMModel, ActiveLLMConfig), `apps/llm_providers/api.py`, `apps/llm_providers/seed.py`, `apps/intent/engine.py` (`_build_failover_chain`, `AllProvidersFailed`). **Plan (policy layer):** v4.2 backlog — not scheduled.

#### VOY-F-061 — LLM Workflow Builder (Typed I/O; Data/Logic/Action Tool Classes) (cap 36)
**Description.** Visual/declarative builder for LLM workflows whose steps have typed inputs/outputs and whose tools are classified as data, logic, or action.
**Status: Missing · Priority: P0**
- `FR-VOY-F-061.01` (Missing) The system SHALL author LLM workflows with typed step I/O, tool classes (data/logic/action), and deterministic replay of runs.
**Acceptance criteria.** (a) A workflow with an action-class tool requires an approval gate (VOY-F-065); (b) every run records model, prompt version, tool calls, and outputs for replay.
**Evidence.** No workflow-builder implementation found (the intent engine produces validated plans, but there is no authoring surface or persisted workflow type). **Plan:** v4.2 backlog — not scheduled.

#### VOY-F-062 — Conversational Agent Builder (cap 37)
**Description.** Agents with app-scoped variables, clarifying questions, commands, and governed tool use.
**Status: Missing · Priority: P0**
- `FR-VOY-F-062.01` (Missing) The system SHALL build conversational agents with app variables, clarification turns, and user-invocable commands.
- `FR-VOY-F-062.02` (Missing) Agent conversations SHALL inherit the user's permissions and the platform's data-access rules per turn.
**Acceptance criteria.** (a) An agent asks a clarifying question when an intent is ambiguous instead of guessing (partially achievable today only via the fail-closed intent engine, not as a builder); (b) an agent cannot invoke a tool the user lacks permission for.
**Evidence.** No builder found; nearest capability is `apps/intent/engine.py` (NL→validated plan, fail-closed, prompt-injection and SQL-injection checks). **Plan:** v4.2 backlog — not scheduled.

#### VOY-F-063 — Pro-Code Agent SDKs (cap 38)
**Description.** SDKs enabling developers to build agents programmatically against platform primitives.
**Status: Partial · Priority: P1**
- `FR-VOY-F-063.01` (Partial) The system SHALL ship client SDKs. *(Python, TypeScript, Go SDK directories exist — maturity partial; the Java SDK was removed with stale examples; no agent-specific abstractions (tool loops, memory, HITL) verified.)*
**Acceptance criteria.** (a) An agent written purely with the SDK completes a governed action with approval; (b) SDKs are generated from the OpenAPI schema and versioned with the server.
**Evidence.** `sdk/python/`, `sdk/typescript/`, `sdk/go/`, `sdk/README.md`. **Plan:** v4.2 backlog — not scheduled.

#### VOY-F-064 — Tool Exposure and Tool-Call Governance (caps 39 + 40)
**Description.** Automatic exposure of actions/functions/queries as agent tools, with per-call permission inheritance and marking-based allowlists for model-visible data.
**Status: Partial · Priority: P0**
- `FR-VOY-F-064.01` (Partial) Platform capabilities SHALL be exposed as agent tools. *(≈80 MCP tools covering apps, catalog, ontology, scrape, scraper-ops, templates; exposure is hand-registered per tool, not automatically derived from every action/function/query.)*
- `FR-VOY-F-064.02` (Partial) Each tool call SHALL run under the calling user's permissions. *(Permission decorators present; ontology permission checks are being made real — verification limited to decorator presence and tenant scoping.)*
- `FR-VOY-F-064.03` (Missing) Marking allowlists SHALL constrain what data a model may see per tool call (depends on VOY-F-081).
**Acceptance criteria.** (a) Defining a new action type makes it callable as an agent tool without manual registration; (b) a tool call by a user lacking `write:x` returns 403 and never mutates state; (c) model-visible payloads are filtered by markings.
**Evidence.** `apps/mcp/tools_catalog.py`, `apps/mcp/tools_core.py`, `apps/mcp/tools_ontology.py`, `apps/mcp/tools_scrape.py`, `apps/mcp/tools_scraper_ops.py`, `apps/mcp/tools_scraper_templates.py`, `apps/mcp/server.py`.

#### VOY-F-065 — HITL Approval Gates with Confidence Thresholds (cap 41)
**Description.** Mandatory human approval before consequential agent actions, gated by model confidence thresholds.
**Status: Partial · Priority: P1**
- `FR-VOY-F-065.01` (Implemented) Consequential ontology actions SHALL be gated by the approval workflow (`requires_approval` → ApprovalRequest → approve/reject with reason).
- `FR-VOY-F-065.02` (Missing) Agent steps SHALL route to HITL based on configurable confidence thresholds and risk class.
**Acceptance criteria.** (a) An agent action below threshold pauses and surfaces to an approver; (b) rejection produces a typed outcome returned to the agent, not an exception.
**Evidence.** `apps/ontology/action_executor.py` (`_request_approval`), `apps/approvals/services.py`, `apps/approvals/models.py` (ApprovalRule auto-approve). **Plan:** v4.2 backlog — not scheduled.

#### VOY-F-066 — Evaluation Framework (cap 42)
**Description.** Eval suites, LLM-judge + programmatic + custom evaluators, experiments and grid search over prompts/models/params.
**Status: Missing · Priority: P0**
- `FR-VOY-F-066.01` (Missing) The system SHALL define eval suites (cases with expected outputs) and run them against agents/workflows.
- `FR-VOY-F-066.02` (Missing) The system SHALL support LLM-judge, programmatic (exact/regex/numeric), and custom evaluators, plus experiments/grid search with comparable results.
**Acceptance criteria.** (a) A regression eval fails the build when quality drops below threshold; (b) grid search results rank configurations with per-case breakdowns.
**Evidence.** No eval framework found (grep for suites/judges/evaluators: only policy-evaluation code in `apps/governance/lib/policy_enforcer.py`). **Plan:** v4.2 backlog — not scheduled.

#### VOY-F-067 — Eval Results into Lineage/Ontology and Autonomous Fix Loops (cap 43)
**Description.** Eval outcomes recorded as lineage/ontology facts and feeding autonomous improvement loops.
**Status: Missing · Priority: P1**
- `FR-VOY-F-067.01` (Missing) Eval runs SHALL write results into lineage so every agent version carries its measured quality.
- `FR-VOY-F-067.02` (Missing) The system SHALL support governed autonomous fix loops (propose → eval → approve → deploy).
**Acceptance criteria.** (a) Every deployed agent version links to the eval run that qualified it; (b) autonomous changes never deploy without passing evals and HITL approval.
**Evidence.** None (depends on VOY-F-066 and VOY-F-087). **Plan:** v4.2 backlog — not scheduled.

#### VOY-F-068 — ML Lifecycle (Training, Adapters, Registry, Catalog) (cap 44)
**Description.** Experiment tracking, model registry/catalog, training workflows, and serving with format adapters.
**Status: Implemented · Priority: P0**
- `FR-VOY-F-068.01` (Implemented) The system SHALL track experiments/runs and register models with versions (MLflow-compatible REST API surface).
- `FR-VOY-F-068.02` (Implemented) The system SHALL serve models via a cached serving engine with format detection/deserialization (sklearn and binary formats), and batch predict.
- `FR-VOY-F-068.03` (Implemented) The system SHALL run training workflows durably (cluster/classifier/forecast activities) and monitor prediction drift (KS, chi-square, PSI) with notifications on breach.
**Acceptance criteria.** (a) MLflow-client-compatible calls (`runs`, `registered-models`) succeed against the API; (b) a served model returns predictions with cache hits observable; (c) injected feature drift above `KS_THRESHOLD` creates a Notification.
**Evidence.** `apps/ml_platform/models.py`, `apps/ml_platform/mlflow_api.py`, `apps/ml_platform/serving.py` (ModelServingEngine), `apps/ml_platform/drift.py`, `apps/worker/activities/ml_activities.py`, `apps/worker/workflows/` (regression_workflow.py).
**Note.** The removed "batch-predict phantom workflow" is not counted here; batch predict is graded on the serving engine only.

#### VOY-F-069 — Model Binding to Ontology Objects (cap 45)
**Description.** Predictions written onto ontology objects as governed business properties (e.g. `Customer.churn_risk`), with lineage and freshness.
**Status: Implemented · Priority: P0**
- `FR-VOY-F-069.01` (Implemented) The system SHALL bind deployed models to object types/properties and materialize predictions as object properties.
- `FR-VOY-F-069.02` (Implemented) Bound predictions SHALL carry model version, computed-at timestamp, and lineage from source features.
**Acceptance criteria.** (a) Reading an object returns the model-derived property with its model version; (b) re-binding to a new model version is auditable and reversible.
**Evidence.** `apps/ml_platform/models.py` (`ModelBinding`, `BindingRevision`, `PredictionValue`), `apps/ml_platform/binding_service.py` (materialize / undo / human-approved rebind), `apps/ml_platform/binding_read.py` (gated read path), `apps/ml_platform/api_bindings.py` (`/v1/ml/bindings`), `apps/ontology/api_objects.py` (`model_properties` + masking), `tests/ml_platform/test_model_bindings.py`, `tests/ac_registry/test_ac08_model_binding.py`. **Plan:** Phase 1.5 — shipped.

#### VOY-F-070 — Document Intelligence and Sensitive-Data (PII) Scanning incl. Vision (cap 46)
**Description.** Extraction/understanding of documents and scanning of all data (including images) for PII, with propagation of findings.
**Status: Partial · Priority: P1**
- `FR-VOY-F-070.01` (Implemented) The system SHALL detect PII in tabular data by regex patterns, column-name heuristics, and statistical NER, with confidence scoring and auto-classification above threshold.
- `FR-VOY-F-070.02` (Missing) Document intelligence (layout/table/key-value extraction from PDFs/office docs).
- `FR-VOY-F-070.03` (Missing) Vision-based PII scanning (faces, document photos) and PII-propagation into lineage/markings (depends on VOY-F-081).
**Acceptance criteria.** (a) A column of emails is flagged with confidence ≥0.9; (b) PII found upstream is reflected on all derived datasets and objects (fails today).
**Evidence.** `apps/ontology/pii_detector.py`, `apps/ontology/models.py` (PIIDetection), `apps/governance/models.py` (DataClassification). **Plan:** v4.2 backlog — not scheduled.

#### VOY-F-071 — MCP Servers Inbound and Outbound (cap 47)
**Description.** Voyant exposes an MCP server (inbound) and consumes external MCP servers as tool providers (outbound).
**Status: Partial · Priority: P1**
- `FR-VOY-F-071.01` (Implemented) The system SHALL expose an inbound MCP server with the platform tool catalogue (≈80 tools across apps, catalog, ontology, scrape, scraper ops, templates).
- `FR-VOY-F-071.02` (Missing) The system SHALL connect outbound to external MCP servers and merge their tools into governed tool surfaces.
**Acceptance criteria.** (a) An MCP client lists and invokes Voyant tools with tenant scoping; (b) an external MCP server's tools appear with mapped permissions (fails today).
**Evidence.** `apps/mcp/server.py`, `apps/mcp/tools_*.py`. **Plan (outbound):** v4.2 backlog — not scheduled.

#### VOY-F-072 — Edge Inference (Models + Logic + Micro-Ontology to Disconnected Hardware) (cap 48)
**Description.** Shipping models, decision logic, and an ontology subset to edge hardware, running disconnected, syncing results back.
**Status: Missing · Priority: P1**
- `FR-VOY-F-072.01` (Missing) The system SHALL package models + logic + micro-ontology for edge targets with versioned, signed bundles.
- `FR-VOY-F-072.02` (Missing) Edge runtimes SHALL operate disconnected and sync-back inferences/actions with conflict resolution.
**Acceptance criteria.** (a) A bundle runs on a target with no connectivity and later syncs results; (b) sync-back preserves governance (attribution, approvals) for any actions.
**Evidence.** No implementation found. **Plan:** v4.2 backlog — not scheduled.

### 5.7 Domain VII — Governance / Security

#### VOY-F-080 — Hard Multi-Tenancy and Controlled Cross-Org Sharing (cap 49)
**Description.** Tenant isolation enforced at the data/middleware layer, with explicit, governed sharing between organizations.
**Status: Partial · Priority: P0**
- `FR-VOY-F-080.01` (Implemented) Every persisted resource SHALL carry tenant scoping (`TenantModel`) and queries SHALL be tenant-filtered at the middleware/service layer (verified in ontology, pipelines, governance, dashboards, workspaces).
- `FR-VOY-F-080.02` (Missing) Controlled cross-organization sharing SHALL be explicit, revocable, and audited (sharing today is workspace-asset sharing within a tenant).
**Acceptance criteria.** (a) A tenant's query cannot return another tenant's rows (automated isolation tests); (b) cross-org shares require dual approval and expire.
**Evidence.** `apps/core/models.py` (TenantModel), `apps/ontology/services.py`, `apps/workspaces/models.py` (shared assets), `apps/governance/tests/`. **Plan (cross-org):** v4.2 backlog — not scheduled.

#### VOY-F-081 — Mandatory Markings Propagating Through Derivation (cap 50)
**Description.** Mandatory security labels on data that are inherited by every derived dataset, object, artifact, app, and model-visible payload.
**Status: Missing · Priority: P0**
- `FR-VOY-F-081.01` (Missing) Data SHALL carry mandatory markings; derivations SHALL inherit the join/union of ancestor markings; stripping markings SHALL be impossible without a governed, audited declassification.
- `FR-VOY-F-081.02` (Missing) Enforcement SHALL be fail-closed: unmarked data touching marked data inherits markings; unclear cases deny access.
**Acceptance criteria.** (a) A derived table inherits markings from all parents automatically; (b) a query joining marked and unmarked data returns rows labelled with the union marking.
**Evidence.** Only classification *tags* exist (`apps/governance/models.py` DataClassification); no marking model, propagation, or enforcement found. **Plan:** v4.2 backlog — not scheduled.

#### VOY-F-082 — Classification-Based (Clearance) Controls (cap 51)
**Description.** Access decisions comparing subject clearance to data classification levels.
**Status: Partial · Priority: P1**
- `FR-VOY-F-082.01` (Implemented) The system SHALL define data classifications with levels on targets (datasets/columns) and security policies referencing them.
- `FR-VOY-F-082.02` (Missing) Subject clearance profiles SHALL be enforced uniformly across query, API, export, and model-visible paths.
**Acceptance criteria.** (a) A user below a classification level cannot read the resource via any surface; (b) policy decisions are recorded in the audit log.
**Evidence.** `apps/governance/models.py` (DataClassification, SecurityPolicy), `apps/governance/lib/policy_enforcer.py`, `apps/governance/middleware.py`. **Plan (uniform enforcement):** v4.2 backlog — not scheduled.

#### VOY-F-083 — Row / Column / Cell-Level Policies at the Object Layer (cap 52)
**Description.** Fine-grained data access: RLS filters, column masking, and cell-level decisions evaluated at the object/query layer.
**Status: Partial · Priority: P0**
- `FR-VOY-F-083.01` (Implemented) The system SHALL define row-security policies (row filters per role/attribute) and column mask policies (mask/deny/hash per role).
- `FR-VOY-F-083.02` (Partial) Enforcement SHALL cover the query path. *(`execute_with_governance` injects RLS filters and applies column masks on the Trino SQL path (wired into `apps/sql/api.py`); coverage of other query paths (analysis, search, ontology engine, exports) not verified — wiring is in progress per audit.)*
- `FR-VOY-F-083.03` (Partial) Cell-level security (row×column intersection decisions) engine exists (`cell_security.py`); integration into the shared query path unverified.
**Acceptance criteria.** (a) A user restricted by an RLS policy sees only permitted rows through `/sql/query`; (b) a masked column returns masked values for unprivileged roles and raw values for privileged ones; (c) every query path (SQL, ontology, analysis, export) applies identical policy semantics.
**Evidence.** `apps/governance/models.py` (RowSecurityPolicy, ColumnMaskPolicy, ColumnMask), `apps/governance/cell_security.py`, `apps/core/lib/trino.py` (`execute_with_governance`, `_inject_rls_filters`, `_apply_column_masks`), `apps/sql/api.py`.

#### VOY-F-084 — Discretionary RBAC on Every Resource (cap 53)
**Description.** Role-based permissions enforced on every API/CLI/MCP resource with centralized checks.
**Status: Implemented · Priority: P0**
- `FR-VOY-F-084.01` (Implemented) Every mutating and reading endpoint SHALL require a named permission (e.g. `write:pipelines`, `read:*`) via the auth guard; complementary ABAC engine evaluates attribute policies with deny-overrides combining.
- `FR-VOY-F-084.02` (Implemented) Permission checks SHALL apply uniformly to REST and MCP tool entry points.
**Acceptance criteria.** (a) Endpoint inventory audit: 100% of routes declare an auth/permission guard (measurable by grep + schema); (b) a denied ABAC decision returns 403 in `enforce` mode.
**Evidence.** `apps/core/security/auth.py` (referenced `require_permission` across the REST route declarations in `apps/`; 476 route declarations counted per `verify_doc_counts.py`), `apps/governance/abac.py` (ABACEngine, `evaluate_abac`), `apps/governance/middleware.py` (GovernancePolicyMiddleware: enforce/warn/audit modes).

#### VOY-F-085 — Scoped Sessions, Encryption, Comprehensive Audit (cap 54)
**Description.** Session scoping, data protection (in transit/at rest), and a complete, tamper-evident audit trail.
**Status: Partial · Priority: P0**
- `FR-VOY-F-085.01` (Implemented) The system SHALL audit policy decisions and sensitive operations with structured logs and a best-effort database `AuditLog` record (actor, operation, resource, decision).
- `FR-VOY-F-085.02` (Partial) Sessions SHALL be scoped. *(Auth/permission middleware exists; session scoping/lifetime controls not individually verified — verification limited to auth decorator and middleware behaviour.)*
- `FR-VOY-F-085.03` (Missing) Encryption at rest with per-tenant key management and tamper-evident (append-only, hash-chained or WORM) audit storage.
**Acceptance criteria.** (a) Every state-changing operation yields exactly one audit record with actor and timestamp (ISO 8601); (b) audit records cannot be modified via any API (fails today: standard ORM model).
**Evidence.** `apps/governance/middleware.py` (`_log_audit_event`, `voyant.audit` logger), `apps/governance/models.py`. **Plan (encryption/tamper-evidence):** v4.2 backlog — not scheduled.

#### VOY-F-086 — Access-Control Propagation Including Exports (cap 55)
**Description.** Permissions and policies travel with data: exports, extracts, embeddings, and model-visible payloads carry and enforce the source policies.
**Status: Implemented · Priority: P0**
- `FR-VOY-F-086.01` (Implemented) Exports SHALL apply source policies at export time and stamp exported files with policy metadata; re-import or downstream use SHALL re-apply them.
- `FR-VOY-F-086.02` (Implemented) Derived copies (caches, embeddings, artifacts) SHALL inherit enforcement, never bypass it.
**Acceptance criteria.** (a) Exporting a masked column yields masked values in the file; (b) an artifact generated from restricted data cannot be read by users lacking the source permission.
**Evidence.** `apps/governance/export_service.py` (single export path: `create_export`, `reimport_export`, `register_derived_artifact`, `read_derived_artifact`, `authorize_download`), `apps/governance/export_policies.py` (row filters, column masks, column markings), `apps/governance/export_codec.py` (policy stamp in JSON/JSONL/CSV + body hash), `apps/governance/models_exports.py` (`ExportArtifact`, migration 0008), `apps/governance/api_exports.py` (`/v1/governance/exports` and `/v1/governance/derived-artifacts`), `apps/workflows/api.py` (artifact download through `authorize_download`), `apps/governance/export_http.py` (shared REST export gate helper), `apps/capsules/api.py` (capsule export gated), `apps/pipelines/api.py` (pipeline export gated), `apps/ontology/odl/api_portable.py` (stored and uploaded ontology exports gated), `apps/mcp/caller_context.py` + `apps/mcp/gateway.py` (MCP caller context), `apps/mcp/tools_scraper_ops_export.py` and `apps/mcp/tools_scraper_templates.py` (scraper export/stream and template export gated), `tests/ac_registry/test_ac09_exports.py`, `tests/governance/test_export_access_control.py`. **Plan:** Phase 1.6 — shipped.

#### VOY-F-087 — Computed Lineage: Datasets → Objects → Actions → Apps → Agents (cap 56)
**Description.** Lineage computed by construction from platform events across the full chain, queryable end-to-end.
**Status: Partial · Priority: P0**
- `FR-VOY-F-087.01` (Partial) The system SHALL track lineage nodes/edges. *(Lineage graph model + library with node/edge types (source/table/column/job/artifact/contract) and derivations; best-effort, event-optional — not computed-by-construction across all producers.)*
- `FR-VOY-F-087.02` (Missing) Lineage SHALL span objects, actions, applications, and agents automatically (write paths emit lineage facts), including impact analysis for deletions/changes.
**Acceptance criteria.** (a) For any dataset, the system returns all downstream objects, actions, apps, and agents within depth N; (b) lineage cannot be silently incomplete: producers that fail to emit lineage facts fail their build (fails today).
**Evidence.** `apps/governance/models.py` (LineageNode), `apps/governance/lib/lineage.py` (LineageGraph, NodeType/EdgeType), `apps/governance/tests/test_lineage.py`, `apps/mcp/tools_catalog.py` (`tool_lineage`).

#### VOY-F-088 — Workflow / Dependency Lineage (Widget, Variable, Agent Provenance) (cap 57)
**Description.** Provenance inside applications and workflows: which widget, variable, formula, or agent produced each number.
**Status: Missing · Priority: P1**
- `FR-VOY-F-088.01` (Missing) Application-level artifacts (widgets, variables, agent steps) SHALL register provenance edges into the lineage graph.
**Acceptance criteria.** (a) Clicking a dashboard figure shows its full derivation chain to source columns (fails today).
**Evidence.** None (depends on VOY-F-087). **Plan:** v4.2 backlog — not scheduled.

#### VOY-F-089 — Health Checks, Monitoring, Build-Failing Data Expectations, Quarantine (cap 58)
**Description.** Operational health surfaces and data-quality gates: expectations that fail builds and a quarantine path for bad data.
**Status: Partial · Priority: P1**
- `FR-VOY-F-089.01` (Partial) The system SHALL evaluate data-quality expectations. *(Expectation fields in data contracts (`contract_validator.py`, `apps/core/lib/contracts.py`) and dataset quality scores (`apps/ontology/quality_scorer.py`, QualityScore model); enforcement that expectations fail builds is absent since pipeline builds do not execute (VOY-F-048).)*
- `FR-VOY-F-089.02` (Missing) Quarantine pattern: rows failing expectations route to a quarantine table with replay/discard workflow.
- `FR-VOY-F-089.03` (Partial) Health checks/monitoring views. *(Dashboard ops views — jobs, streaming, drift, alerts — and alert-rule evaluation exist; no unified health-check endpoint set verified.)*
**Acceptance criteria.** (a) A failing expectation marks the build failed and blocks downstream publication; (b) quarantined rows are replayable after correction with audit.
**Evidence.** `apps/governance/lib/contract_validator.py`, `apps/core/lib/contracts.py`, `apps/ontology/quality_scorer.py`, `apps/ml_platform/drift.py`, `apps/core/alerting.py`, `dashboard/src/views/` (view-jobs/streaming/drift/alerting).

#### VOY-F-090 — Alerting Integrations and Health-Colored Lineage (cap 59)
**Description.** Alert delivery to operational channels and lineage visualizations colored by health state.
**Status: Partial · Priority: P1**
- `FR-VOY-F-090.01` (Partial) The system SHALL evaluate alert rules against metrics and deliver notifications. *(AlertRule/AlertNotification with cooldown, ack/resolve; delivery channels: email, webhook. No third-party integrations: no Slack/PagerDuty/Opsgenie.)*
- `FR-VOY-F-090.02` (Missing) The lineage graph SHALL render per-node health status (green/amber/red) derived from quality scores and expectations.
**Acceptance criteria.** (a) A breached threshold delivers to every configured channel within 60 s; (b) lineage view colors a node red when its expectations fail.
**Evidence.** `apps/core/alerting.py` (`evaluate_rule`, `_fire_alert`, `_deliver_notifications`), `apps/core/models.py` (AlertRule, AlertNotification), `apps/notifications/`. **Plan (integrations/health-color):** v4.2 backlog — not scheduled.

#### VOY-F-091 — Release Management and Unified Global Branching (cap 60)
**Description.** Governed releases across all artifacts on a unified global branch model with promotion between stages.
**Status: Partial · Priority: P1**
- `FR-VOY-F-091.01` (Implemented) Ontology schemas SHALL be branchable (create, diff, merge with conflicts, lifecycle states) with versioned types.
- `FR-VOY-F-091.02` (Missing) A unified global branch model SHALL span all artifacts (data, code, ontology, apps), with release cut/freeze, promotion, and rollback.
**Acceptance criteria.** (a) A release bundles exact versions of every artifact and is reproducible; (b) rollback restores the full prior release state.
**Evidence.** `apps/ontology/branching.py`, `apps/ontology/branching_api.py`, `apps/ontology/models.py` (version fields). **Plan (unified releases):** v4.2 backlog — not scheduled.

### 5.8 Domain VIII — Applications

#### VOY-F-100 — No-Code Object-Aware App Builder (cap 61)
**Description.** Compose applications from widgets bound to ontology objects, with variables, events, and embedded governed actions.
**Status: Partial · Priority: P0**
- `FR-VOY-F-100.01` (Implemented) The system SHALL create dashboards from typed widgets over platform data (chart/table/metric/KPI/map/heatmap/iframe/custom).
- `FR-VOY-F-100.02` (Missing) Widgets SHALL bind to ontology objects/links, expose app variables, react to events, and embed action buttons with governed write-back. *(Current dashboards are read-only.)*
**Acceptance criteria.** (a) An action button in an app executes an approval-gated action type and reflects the new object state without reload; (b) an event on one widget drives a variable update on another.
**Evidence.** `apps/dashboard_builder/models.py`, `apps/dashboard_builder/api.py`. **Plan:** v4.2 backlog — not scheduled.

#### VOY-F-101 — Low-Code Builder with Full Customization (cap 62)
**Description.** A builder layer allowing logic customization (scripts, custom components, lifecycle hooks) beyond the no-code catalogue.
**Status: Missing · Priority: P1**
- `FR-VOY-F-101.01` (Missing) The system SHALL allow custom components and client/server logic with governed execution and versioning.
**Acceptance criteria.** (a) A custom component passes the platform security review pipeline (sandboxed, permission-checked) and is reusable across apps.
**Evidence.** None. **Plan:** v4.2 backlog — not scheduled.

#### VOY-F-102 — Pro-Code SDKs (TypeScript / Python / Java) and Generated OpenAPI (cap 63)
**Description.** First-class developer SDKs generated from the platform's OpenAPI description.
**Status: Partial · Priority: P0**
- `FR-VOY-F-102.01` (Implemented) The system SHALL expose an OpenAPI schema (Django Ninja auto-generation; recent fix replaced dynamic types with named schemas for generation).
- `FR-VOY-F-102.02` (Partial) SDKs SHALL cover major languages. *(Python, TypeScript, Go exist (maturity partial); Java removed as stale; SDK↔OpenAPI generation pipeline not verified.)*
**Acceptance criteria.** (a) SDKs are regenerated from the published OpenAPI document in CI and diff-checked; (b) SDK examples execute against a live instance.
**Evidence.** `sdk/python/`, `sdk/typescript/`, `sdk/go/`, `apps/core/api.py` (schema generation history). **Plan (Java/generation):** v4.2 backlog — not scheduled.

#### VOY-F-103 — Auto-Generated Object Views (Full + Panel), Embeddable (cap 64)
**Description.** Standard object views generated from the ontology (full record view, compact panel), embeddable in any app.
**Status: Partial · Priority: P1**
- `FR-VOY-F-103.01` (Partial) Object types/instances SHALL have generated views. *(Ontology browse/inspect views exist in the dashboard and object CRUD surfaces via API; no dedicated full/panel auto-view renderer with embed contract.)*
- `FR-VOY-F-103.02` (Missing) Views SHALL be embeddable via a stable component/URL contract honouring render hints (VOY-F-015).
**Acceptance criteria.** (a) Creating a new object type yields a working full view with zero UI configuration; (b) the panel embeds in a third-party page and enforces permissions.
**Evidence.** `dashboard/src/views/view-ontology.ts`, `apps/ontology/api.py`. **Plan:** v4.2 backlog — not scheduled.

#### VOY-F-104 — Workflow Tools (Event Automations, Workflow Lineage, Solution Design) (cap 65)
**Description.** Automation on platform events, workflow provenance, and design tooling for solutions.
**Status: Partial · Priority: P1**
- `FR-VOY-F-104.01` (Partial) Event-driven automations SHALL exist. *(Durable workflows (17 registered Temporal workflows), operational automations (anomaly, sentiment, forecast, quality-fix), webhook/notify fan-out on events; no declarative event-rule automations UI.)*
- `FR-VOY-F-104.02` (Missing) Workflow lineage and solution-design surfaces (see VOY-F-088).
**Acceptance criteria.** (a) A user can declare "on X event run Y" without code (fails today); (b) every automation run is traceable to its triggering event.
**Evidence.** `apps/worker/worker_main.py`, `apps/worker/workflows/operational_workflows.py`, `apps/workflows/`, `apps/webhooks/services.py`, `apps/core/lib/events.py`. **Plan:** v4.2 backlog — not scheduled.

#### VOY-F-105 — Documentation / Knowledge Surfaces Feeding In-Platform AI Assist (cap 66)
**Description.** In-platform documentation and knowledge content that grounds AI assistance.
**Status: Partial · Priority: P2**
- `FR-VOY-F-105.01` (Partial) Knowledge SHALL ground AI assist. *(Extensive `docs/` tree and schema-aware intent engine (`resolve_schema` injects tenant schema into planning); no in-platform docs/knowledge surface or retrieval-grounded assistant.)*
- `FR-VOY-F-105.02` (Missing) In-app documentation surfaces authored/curated in-platform and indexed for AI assist.
**Acceptance criteria.** (a) AI answers cite in-platform documentation; (b) doc edits are versioned and reflected in assist within one re-index cycle.
**Evidence.** `apps/intent/engine.py` (`resolve_schema`), `docs/`. **Plan:** v4.2 backlog — not scheduled.

#### VOY-F-106 — Marketplace / Distribution (Apps, Data, Ontology Types) (cap 67)
**Description.** Distribution channel for apps, datasets, and ontology types with publishing, licensing, and install flows.
**Status: Missing · Priority: P2**
- `FR-VOY-F-106.01` (Missing) The system SHALL publish, discover, and install packages (apps, data, ontology types) with signed provenance and license metadata.
**Acceptance criteria.** (a) A published item installs into another tenant with dependency resolution and signature verification.
**Evidence.** No marketplace code found. Capsule registry signing (`apps/capsules/models.py`) is the nearest primitive. **Plan:** v4.2 backlog — not scheduled.

### 5.9 Domain IX — Operations / Deployment

#### VOY-F-110 — Continuous Delivery: Cloud / On-Prem / Air-Gapped (cap 68)
**Description.** Repeatable delivery of the platform to cloud, on-prem, and air-gapped environments, with release channels and environment constraints.
**Status: Partial · Priority: P0**
- `FR-VOY-F-110.01` (Implemented) The system SHALL deploy via containerized stacks: Docker Compose (integrated + standalone) and Helm charts on Kubernetes (incl. SpiceDB sidecar image), with a Tiltfile for dev.
- `FR-VOY-F-110.02` (Missing) Release channels (stable/rapid/ LTS) and air-gapped delivery (offline bundle with signature verification and staged updates).
**Acceptance criteria.** (a) A documented one-command install brings up the full stack (Compose verified in `infra/`); (b) an air-gapped node upgrades from an offline bundle without network access (fails today).
**Evidence.** `infra/integrated/docker-compose.yml`, `infra/standalone/` (docker-compose.yml, Dockerfile, Dockerfile.spicedb, helm/, k8s/, Tiltfile, scripts/, secrets/), `infra/standalone/helm/voyant-udb/Chart.yaml`, `infra/standalone/helm/udb-api/Chart.yaml`. **Plan (channels/air-gap):** v4.2 backlog — not scheduled.

#### VOY-F-111 — Pull-Based Deployment with Signed Artifacts (cap 69)
**Description.** Agents/nodes pull versioned, cryptographically signed artifacts from the control plane; nothing runs unverified.
**Status: Missing · Priority: P0**
- `FR-VOY-F-111.01` (Missing) Deployments SHALL be pull-based: nodes fetch desired state and verify artifact signatures before execution (capsule registry signatures are the only existing primitive).
- `FR-VOY-F-111.02` (Missing) The system SHALL enforce artifact provenance (builder identity, digest pinning, revocation).
**Acceptance criteria.** (a) Tampering with an artifact in transit causes the node to refuse it and raise an alert; (b) revoked artifacts stop running within one sync cycle.
**Evidence.** No pull-based deployment machinery found (`apps/capsules/models.py` has `registry_signature` fields only). **Plan:** v4.2 backlog — not scheduled.

#### VOY-F-112 — Auto-Discovery of Deployed Assets and Day-2 Operations (cap 70)
**Description.** Automatic inventory of deployed assets and operational tooling (backup/restore, scaling, upgrades, diagnostics).
**Status: Partial · Priority: P1**
- `FR-VOY-F-112.01` (Implemented) The system SHALL discover/register sources and services (discovery API: discover, service register, source CRUD, schema sampling).
- `FR-VOY-F-112.02` (Partial) Day-2 ops SHALL be supported. *(Job management/cancellation, streaming job control, quotas (`tenant_quotas.py`), alerts, GDPR deletion workflow; no unified asset inventory or backup/restore tooling verified.)*
**Acceptance criteria.** (a) Every deployed asset appears in an inventory with owner and version; (b) documented backup/restore passes a drill (fails today).
**Evidence.** `apps/discovery/api.py`, `apps/core/lib/tenant_quotas.py`, `apps/worker/workflows/gdpr_deletion.py`, `apps/core/alerting.py`. **Plan:** v4.2 backlog — not scheduled.

#### VOY-F-113 — Accreditation-as-a-Service Pattern (cap 71)
**Description.** Continuous evidence generation for security accreditation (control mappings, evidence artifacts, posture dashboards) offered as a platform service.
**Status: Missing · Priority: P2**
- `FR-VOY-F-113.01` (Missing) The system SHALL generate accreditation evidence continuously (control → implementation → test artifact mappings) and export auditor-ready packages.
**Acceptance criteria.** (a) An evidence package maps every claimed control to live verification output (e.g. audit-log integrity proof).
**Evidence.** None (VOYANT-SOC2-V4.0 is documentation only). **Plan:** v4.2 backlog — not scheduled.

#### VOY-F-114 — Compute Metering with Transparent Rates (cap 72)
**Description.** Per-tenant metering of compute/storage/egress with published, inspectable rates and budget controls.
**Status: Missing · Priority: P1**
- `FR-VOY-F-114.01` (Missing) The system SHALL meter consumption per tenant/workload with immutable usage records and rate cards.
- `FR-VOY-F-114.02` (Missing) Users SHALL see cost attribution per job/query/app with forecasted spend and budget alerts.
**Acceptance criteria.** (a) Usage records reconcile with engine telemetry within 1%; (b) every query response can report its metered cost.
**Evidence.** Tenant quotas exist (`apps/core/lib/tenant_quotas.py`, QuotaTier/TenantQuota) but no metering/usage records/rate cards. **Plan:** v4.2 backlog — not scheduled.

#### VOY-F-115 — Environment-Aware Rollout (Dev / Test / Prod) (cap 73)
**Description.** First-class environments with promotion flows, environment-scoped configuration and constraints.
**Status: Partial · Priority: P1**
- `FR-VOY-F-115.01` (Partial) The system SHALL support environment-scoped configuration. *(Settings/config modules per environment, example prod values (`values-prod-example.yaml`), secrets handling in `infra/standalone/secrets/`; no promotion pipeline or environment constraint engine.)*
- `FR-VOY-F-115.02` (Missing) Progressive rollout (canary/percent) with automatic rollback on health signals.
**Acceptance criteria.** (a) The same release promotes dev→test→prod without rebuild; (b) failed health gates abort promotion automatically.
**Evidence.** `infra/standalone/helm/voyant-udb/values.yaml`, `values-full.yaml`, `values-prod-example.yaml`, `apps/core/config.py` (referenced settings). **Plan:** v4.2 backlog — not scheduled.

#### VOY-F-116 — Edge Fleet Management (Mesh Sync, Versioning) (cap 74)
**Description.** Fleet-wide management of edge nodes: enrollment, mesh synchronization, version/health tracking, and remote lifecycle operations.
**Status: Missing · Priority: P2**
- `FR-VOY-F-116.01` (Missing) The system SHALL enroll edge nodes, track versions/health fleet-wide, and orchestrate mesh sync of models/logic/ontology (depends on VOY-F-072).
**Acceptance criteria.** (a) Fleet view shows every node's version, health, and last sync; (b) staggered fleet rollout respects cohorts and halts on failure.
**Evidence.** None. **Plan:** v4.2 backlog — not scheduled.

---

## 6. Gap Summary

### 6.1 Counts by domain and status

| Domain | Functions | Implemented | Partial | Missing |
|---|---|---|---|---|
| I — Ontology / semantic layer | 8 | 3 | 5 | 0 |
| II — Kinetic layer | 6 | 4 | 2 | 0 |
| III — Data integration | 7 | 0 | 4 | 3 |
| IV — Pipelines / transformation | 9 | 1 | 4 | 4 |
| V — Analytics | 5 | 1 | 3 | 1 |
| VI — AI / agents | 13 | 1 | 6 | 6 |
| VII — Governance / security | 12 | 1 | 8 | 3 |
| VIII — Applications | 7 | 0 | 5 | 2 |
| IX — Ops / deployment | 7 | 0 | 3 | 4 |
| **Total** | **74** | **11** | **40** | **23** |

Per-child requirement roll-up (all `FR-VOY-F-*.*`): **Implemented 86 · Partial 26 · Missing 53** (children inherit the strictest sub-behaviour of their parent entry).

### 6.2 P0 functions that are MISSING (top-10 P0 gaps)

| # | Function | Gap in one sentence |
|---|---|---|
| 1 | **VOY-F-048** Pipeline execution engine | DAGs are authored and validated but never executed; the API starts a Temporal workflow (`PipelineExecutionWorkflow`) that exists nowhere, and marks runs "running" regardless. |
| 2 | **VOY-F-081** Markings propagation | No marking model, no derivation propagation, no fail-closed enforcement — the foundation of the governance story is absent. |
| 3 | **VOY-F-086** Access-control propagation (exports) | Policies apply to live HTTP requests only; exports/derived copies can bypass them. |
| 4 | **VOY-F-069** Model–ontology binding | Predictions cannot appear as governed business properties on objects. |
| 5 | **VOY-F-066** Evaluation framework | No eval suites, judges, or experiments; AI behaviour changes ship unmeasured. |
| 6 | **VOY-F-062** Conversational agent builder | No builder for agents with app variables, clarification, commands. |
| 7 | **VOY-F-061** LLM workflow builder | No authorable LLM workflows with typed I/O and tool classes. |
| 8 | **VOY-F-044** Data + code co-branching | Branching is ontology-schema-only; no data+code isolation with per-branch builds. |
| 9 | **VOY-F-031** Hybrid connectivity agent | No outbound-only on-prem connectivity — blocks enterprise data onboarding. |
| 10 | **VOY-F-111** Pull-based deployment with signed artifacts | No verified-artifact deployment pipeline; capsule signatures are an unused primitive. |

### 6.3 P0 functions that are PARTIAL (at-risk, may read as gaps in practice)
VOY-F-013 (computed properties not evaluated at query time), VOY-F-014 (no materialization to datasets), VOY-F-036 (drift math being rebuilt), VOY-F-040 (no visual builder), VOY-F-053 (no parameters/embedding), VOY-F-060 (no broker policy layer), VOY-F-064 (no marking allowlists), VOY-F-083 (governed query path not yet universal), VOY-F-085 (no tamper-evident audit/encryption scope), VOY-F-087 (lineage not computed-by-construction), VOY-F-100 (dashboards read-only), VOY-F-102 (Java SDK absent), VOY-F-110 (no air-gapped channels).

---

## 7. Requirements Traceability Matrix

Columns: Function → capability inventory # → status → Evidence (Implemented/Partial) or Plan reference (Missing: `v4.2 backlog`).

| Function | Cap # | Status | Evidence / Plan |
|---|---|---|---|
| VOY-F-010 Object types & properties | 1 | Implemented | `apps/ontology/models.py`, `validators.py`, `query_engine.py` |
| VOY-F-011 Link types & traversal | 2 | Implemented | `apps/ontology/models.py`, `services.py` (traverse) |
| VOY-F-012 Interfaces / polymorphism | 3 | Implemented | `apps/ontology/models.py`, `query_engine.py` (interface_query) |
| VOY-F-013 Computed properties | 4 | Partial | `function_runner.py` present; query-time evaluation: v4.2 backlog |
| VOY-F-014 Instances, history, materialization | 5 | Partial | `models.py`, `action_executor.py`; materialization: v4.2 backlog |
| VOY-F-015 Render/display hints | 6 | Partial | `Property.metadata`; typed hints: v4.2 backlog |
| VOY-F-016 Time-series & geospatial | 7 | Partial | `query_engine.py` (GeoNearFilter); `windowed_aggregation.py` |
| VOY-F-017 Scenario / what-if | 8 | Partial | `ontology/scenarios.py`; data simulation: v4.2 backlog |
| VOY-F-020 Action types | 9 | Implemented | `ontology/models.py`, `action_executor.py` + tests |
| VOY-F-021 Submission criteria | 10 | Implemented | `action_executor.py` (pre-condition path) |
| VOY-F-022 Function-backed actions | 11 | Partial | `function_runner.py`; atomic multi-object: v4.2 backlog |
| VOY-F-023 Side effects | 12 | Partial | `action_executor.py`, `webhooks/services.py`; notification stub |
| VOY-F-024 Action logs & approvals | 13 | Implemented | `action_executor.py`, `approvals/` |
| VOY-F-025 Server-side functions | 14 | Implemented | `ontology/function_runner.py` + tests |
| VOY-F-030 Connector library & plugins | 15 | Partial | `ingestion/lib/airbyte_client.py`, `scraper/`; plugin framework: v4.2 |
| VOY-F-031 Hybrid connectivity agent | 16 | Missing | v4.2 backlog |
| VOY-F-032 Certified deep connectors | 17 | Missing | v4.2 backlog |
| VOY-F-033 Batch/streaming syncs + CDC | 18 | Partial | `streaming/cdc.py`, `cdc_capture.py`, `ingest_workflow.py`; WAL CDC: v4.2 |
| VOY-F-034 Multi-shape ingestion | 19 | Partial | `scraper/`, `sensors/`; media: v4.2 backlog |
| VOY-F-035 Semantic source packages | 20 | Missing | v4.2 backlog |
| VOY-F-036 Schema inference & drift | 21 | Partial | `governance/lib/schema_evolution.py`; drift rebuild in progress |
| VOY-F-040 Visual DAG builder + validation | 22 | Partial | `pipelines/validator.py`, `api.py`; visual builder: v4.2 |
| VOY-F-041 Declarative transforms | 23 | Implemented | `pipelines/transforms.py` |
| VOY-F-042 Notebooks & Git repos | 24 | Missing | v4.2 backlog |
| VOY-F-043 Transactional dataset versioning | 25 | Partial | `ontology/time_travel.py`; branch writes: VOY-F-044 |
| VOY-F-044 Data+code co-branching | 26 | Missing | v4.2 backlog |
| VOY-F-045 Merge tooling | 27 | Partial | `ontology/branching.py`; data/code merge: v4.2 |
| VOY-F-046 Incremental builds | 28 | Missing | v4.2 backlog |
| VOY-F-047 Streaming / always-on | 29 | Partial | `streaming/windowed_job.py`, `flink_client.py` |
| VOY-F-050 Table-scale one-call analysis | 30a | Implemented | `analysis/api.py`, `worker/workflows/analyze_workflow.py` |
| VOY-F-051 Object/time-series analysis | 31 | Partial | `query_engine.py`; formulas/canvas: v4.2 |
| VOY-F-052 Visualization grammar/pivots/maps | 32 | Partial | `dashboard_builder/models.py`; grammar/pivot: v4.2 |
| VOY-F-053 Dashboards (boards, params, embed) | 30b, 33 | Partial | `dashboard_builder/`; params/embed: v4.2 |
| VOY-F-054 Global IDs & cross-filtering | 34 | Missing | v4.2 backlog |
| VOY-F-060 Model broker | 35 | Partial | `llm_providers/`, `intent/engine.py`; policy layer: v4.2 |
| VOY-F-061 LLM workflow builder | 36 | Missing | v4.2 backlog |
| VOY-F-062 Conversational agent builder | 37 | Missing | v4.2 backlog |
| VOY-F-063 Pro-code agent SDKs | 38 | Partial | `sdk/` (py/ts/go); agent SDK: v4.2 |
| VOY-F-064 Tool exposure & governance | 39, 40 | Partial | `apps/mcp/tools_*.py`; markings allowlists: VOY-F-081 |
| VOY-F-065 HITL approval gates | 41 | Partial | `approvals/`, `action_executor.py`; confidence gates: v4.2 |
| VOY-F-066 Evaluation framework | 42 | Missing | v4.2 backlog |
| VOY-F-067 Eval feedback loops | 43 | Missing | v4.2 backlog |
| VOY-F-068 ML lifecycle | 44 | Implemented | `ml_platform/` (models, mlflow_api, serving, drift), `worker/activities/ml_activities.py` |
| VOY-F-069 Model–ontology binding | 45 | Implemented | Phase 1.5 shipped: `apps/ml_platform/binding_service.py`, `/v1/ml/bindings` |
| VOY-F-070 Doc intelligence & PII | 46 | Partial | `ontology/pii_detector.py`; vision/docs: v4.2 |
| VOY-F-071 MCP inbound/outbound | 47 | Partial | `apps/mcp/server.py`; outbound client: v4.2 |
| VOY-F-072 Edge inference | 48 | Missing | v4.2 backlog |
| VOY-F-080 Multi-tenancy & sharing | 49 | Partial | `core/models.py` (TenantModel); cross-org: v4.2 |
| VOY-F-081 Markings propagation | 50 | Missing | v4.2 backlog |
| VOY-F-082 Classification/clearance | 51 | Partial | `governance/models.py` (DataClassification); uniform enforcement: v4.2 |
| VOY-F-083 Row/column/cell policies | 52 | Partial | `core/lib/trino.py` (execute_with_governance), `sql/api.py`, `cell_security.py` |
| VOY-F-084 RBAC everywhere | 53 | Implemented | `core/security/auth.py`, `governance/abac.py`, `governance/middleware.py` |
| VOY-F-085 Sessions, encryption, audit | 54 | Partial | `governance/middleware.py` (audit); encryption/tamper-proof: v4.2 |
| VOY-F-086 Access propagation/exports | 55 | Implemented | Phase 1.6 shipped: `apps/governance/export_service.py`, `/v1/governance/exports` |
| VOY-F-087 Computed lineage | 56 | Partial | `governance/lib/lineage.py`, `models.py` (LineageNode); by-construction: v4.2 |
| VOY-F-088 Workflow/dependency lineage | 57 | Missing | v4.2 backlog |
| VOY-F-089 Health, expectations, quarantine | 58 | Partial | `contract_validator.py`, `quality_scorer.py`; quarantine: v4.2 |
| VOY-F-090 Alerting & health-colored lineage | 59 | Partial | `core/alerting.py`; integrations: v4.2 |
| VOY-F-091 Release mgmt & global branching | 60 | Partial | `ontology/branching.py`; unified releases: v4.2 |
| VOY-F-100 No-code app builder | 61 | Partial | `dashboard_builder/`; governed write-back: v4.2 |
| VOY-F-101 Low-code builder | 62 | Missing | v4.2 backlog |
| VOY-F-102 Pro-code SDKs & OpenAPI | 63 | Partial | `sdk/`; Java + generation pipeline: v4.2 |
| VOY-F-103 Auto-generated object views | 64 | Partial | `dashboard/src/views/view-ontology.ts`; embeddable views: v4.2 |
| VOY-F-104 Workflow tools | 65 | Partial | `worker/workflows/`, `webhooks/services.py`; event automations UI: v4.2 |
| VOY-F-105 Docs/knowledge → AI assist | 66 | Partial | `intent/engine.py` (resolve_schema); in-platform docs: v4.2 |
| VOY-F-106 Marketplace | 67 | Missing | v4.2 backlog |
| VOY-F-110 Continuous delivery | 68 | Partial | `infra/` (compose, helm, k8s); air-gap/channels: v4.2 |
| VOY-F-111 Pull-based signed deployment | 69 | Missing | v4.2 backlog |
| VOY-F-112 Asset discovery & Day-2 ops | 70 | Partial | `discovery/api.py`, `core/lib/tenant_quotas.py` |
| VOY-F-113 Accreditation-as-a-service | 71 | Missing | v4.2 backlog |
| VOY-F-114 Compute metering | 72 | Missing | v4.2 backlog (quotas only: `core/lib/tenant_quotas.py`) |
| VOY-F-115 Environment-aware rollout | 73 | Partial | `infra/standalone/helm/*/values*.yaml` |
| VOY-F-116 Edge fleet management | 74 | Missing | v4.2 backlog |
| VOY-F-048 Pipeline execution engine | (22–29 substrate) | Missing | v4.2 backlog (absence proven: `pipelines/api.py` vs `worker/worker_main.py`) |

All 74 capabilities are accounted for; capability 30 is split across VOY-F-050 (analysis) and VOY-F-053 (boards); capabilities 39+40 share VOY-F-064.

---

## 8. Quality Requirements (ISO/IEC 25010 Mapping)

Per characteristic: requirement (SHALL) and verified current state. Quality requirements are stated briefly; full NFR specification is out of scope here.

| ISO 25010 characteristic | Requirement | Current state (verified) |
|---|---|---|
| **Functional suitability** | Functions cover the stated functional requirements with correct, complete results. | 11/74 functions Implemented; 40 Partial; 23 Missing (§6.1). Completeness is the dominant quality gap. |
| **Performance efficiency** | Query/analysis responses bounded; streaming jobs sustain input rate; UI virtualizes large tables. | Virtual scrolling for 10K+ row tables (dashboard commit history), windowed streaming jobs with flush-on-shutdown; no systematic performance budget or load-test report verified (perf test dirs exist: `tests/performance`, `tests/load`). |
| **Compatibility** | Interop via REST/GraphQL/OpenAPI/MCP; MLflow-compatible API; multi-SDK. | Verified: GraphQL (`apps/graphql/schema.py`), OpenAPI generation, MCP server, MLflow-compat API, 3 SDKs. Outbound MCP and Java SDK missing. |
| **Usability** | Consistent dashboard UX; accessible rendering; discoverable objects. | 26 dashboard views, Playwright-validated suites, WCAG 2.1 AA contrast fixes in history; object-app UX limited by missing auto-views/write-back (VOY-F-103/100). |
| **Reliability** | Durable orchestration, retries, resumable jobs, fail-closed security defaults. | Temporal workflows for analysis/ingest/CDC/ML; resumable CDC cursors; intent engine fail-closed. Weakness: pipeline runs reported active without an executor (VOY-F-048) — a reliability AND honesty defect. |
| **Security** | AuthN/AuthZ everywhere, tenant isolation, policy enforcement at query layer, audit. | RBAC guards on the 476 route declarations, ABAC engine, RLS/column masking on the Trino path, audit middleware. Missing: markings propagation, export propagation, tamper-evident audit, encryption scope (VOY-F-081/085/086). |
| **Maintainability** | Modularity, analyzability, testability; no dead code; docs match code. | 25 Django apps (28 packages under `apps/`), 2,728 test functions (`tests/` + `apps/`); active dead-code cleanup (§4.3). Rule "no stubs/TODOs in production paths" still violated by the action-notification stub and the dangling pipeline workflow — tracked in this document as Partial/Missing. |
| **Portability** | Deploy to cloud, on-prem, air-gapped; environment-adaptive configuration. | Compose + Helm/k8s verified. Air-gapped delivery, release channels, and edge portability missing (VOY-F-110/116). |

---

## 9. Annex A — Verification Method and Limitations

1. **Method.** Static code inspection (file reads, symbol greps, cross-references between call sites and definitions) of the repository tree at 2026-12-08, including the uncommitted cleanup working tree. Runtime execution of the stack was not part of this audit; statuses describe code presence and wiring, and acceptance criteria are written to be executable as tests per ISO/IEC/IEEE 29119 conventions.
2. **Evidence rule.** Every `Implemented` entry cites files opened during this audit. `Partial — verification limited to X` marks entries where inspection could not cover all runtime behaviour.
3. **Known verification limits.** (a) Endpoint count is a grep of route declarations (459, `verify_doc_counts.py`), not a served-schema count (the committed OpenAPI document exposes 170 paths). (b) MCP tool count is the 80 `@mcp_app.tool` registrations in `apps/mcp/`; a prior "≈85 tool/handler defs incl. helpers" figure had no reproducible definition and was retired per the doc-truth rule. (c) SDK maturity assessed at directory/file level. (d) Dashboard behaviour assessed from view inventory and Playwright suites presence, not interactive execution.
4. **Change control.** This document is the v4.1 functional baseline. Any status change requires a code reference (file + test) and a revision of §6 and §7 in the same change.

*End of document — VOYANT-FRS-4.1.0.*
