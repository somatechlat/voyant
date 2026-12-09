# RFP-01 — AUGUR: Ontology Semantic Kernel (Voyant v5)

| Field | Value |
|---|---|
| **Document ID** | VOYANT-RFP-01-AUGUR-V5 |
| **Module** | AUGUR — Ontology Semantic Kernel (`apps/ontology` core) |
| **Status** | Active |
| **Version** | 5.0.0 |
| **Date** | 2026-12-08 |
| **Compliance** | ISO/IEC/IEEE 29148 (SRS), ISO/IEC 25010 (quality), ISO/IEC 29119 (testing) |
| **Authors** | Voyant Platform Engineering |
| **Classification** | Internal — program baseline |
| **Related** | RFP-02 (NOMOS, kinetic layer), RFP-03 (CHRONOS, orchestration), VOYANT-V5-MASTER-PLAN-5.0.0 |

> **Truth discipline (RULES.md §2):** every "Voyant today" claim below cites a real
> file:line in this repository, verified on 2026-12-08. Dead code removed on that date
> (pipeline execution facade, CDC, CAPTCHA stack, MySQL/S3 connectors, Ranger/Atlas/NiFi
> clients, Flink SQL, drift detection, Java SDK) is **not** part of the baseline and is
> never cited. Anything unverifiable is listed in §10 as an open question, not asserted.

---

## Table of Contents

1. [Module Charter](#1-module-charter)
2. [Palantir Benchmark Table](#2-palantir-benchmark-table)
3. [Functional Requirements](#3-functional-requirements)
4. [Non-Functional Requirements (ISO/IEC 25010)](#4-non-functional-requirements-isoiec-25010)
5. [Technology Selection](#5-technology-selection)
6. [Deliverables & Milestones](#6-deliverables--milestones)
7. [Acceptance Test Plan (ISO/IEC 29119)](#7-acceptance-test-plan-isoiec-29119)
8. [Out of Scope](#8-out-of-scope)
9. [Appendix A — Interfaces](#9-appendix-a--interfaces)
10. [Appendix B — Open Questions](#10-appendix-b--open-questions)

---

## 1. Module Charter

### 1.1 Mission

AUGUR is the **semantic kernel** of Voyant: the subsystem where the data model of the
business — object types, properties, links, interfaces, and instances — is defined,
versioned, queried, and **exported**. AUGUR owns the read/definition half of the
ontology ("what exists and what does it mean"); its sibling NOMOS (RFP-02) owns the
kinetic half ("what may be done to it").

The charter's non-negotiable: **the ontology is a file the customer owns.** Palantir
Foundry's ontology has no RDF/OWL/JSON-LD/OSI export — its value to Palantir is that
customers cannot leave. AUGUR makes portable semantics the default: OWL, RDF, JSON-LD
and SPARQL export/import on day one of the v5 kernel. This is Kill-Shot #1 of the v5
master plan and the reason AUGUR is specified before NOMOS.

### 1.2 Why "AUGUR"

The Voyant naming system is Greco-Roman divination and order: *voyant* (French,
"seer") reads what is; an **augur** was the Roman priest who read the meaning of signs —
the semantic interpreter. AUGUR reads structure and meaning out of raw data, which is
exactly the module's function. Sibling names follow the same system: NOMOS (law —
governed operations), CHRONOS (time — durable execution), AEGIS (shield — security),
FATES (threads of fate — lineage), HEPHAESTUS (forge — pipelines), PYTHIA (oracle —
agents), CRUCIBLE (ordeal — evals), ARTEMIS (the huntress at the edge).

### 1.3 Boundaries vs. Sibling Modules

| Boundary | Rule |
|---|---|
| AUGUR ↔ NOMOS | AUGUR defines *types and instances* (read/semantic); NOMOS defines *actions over them* (write/kinetic). AUGUR exports the type registry NOMOS validates against. |
| AUGUR ↔ CHRONOS | AUGUR **consumes the CHRONOS orchestration API** for long-running jobs (materialization, export, bulk re-indexing). AUGUR never implements its own job runner. |
| AUGUR ↔ AEGIS | Markings/classification policy is AEGIS's; AUGUR stores markings on types/properties and asks AEGIS for enforcement decisions. |
| AUGUR ↔ FATES | Lineage records are emitted to FATES (computed-lineage service). AUGUR emits semantic lineage events (type changed, object materialized); FATES owns the lineage graph. |
| AUGUR ↔ HEPHAESTUS | Datasets backing object types are produced by HEPHAESTUS pipelines. AUGUR maps semantics onto those datasets; it does not execute pipelines. |

---

## 2. Palantir Benchmark Table

Scope = Palantir Foundry Ontology **semantic** elements (1)–(8). Verdicts:
**Have** (functionally present today), **Partial** (core present, material gaps),
**Missing** (not present in the codebase).

| # | Palantir's implementation | Voyant today (evidence file:line) | Gap verdict |
|---|---|---|---|
| 1 | Object types with typed properties + backing-source mappings (Ontology Manager: type per dataset/source, property↔column binding) | Object types with version + backing Iceberg dataset + PK column: `apps/ontology/models.py:23` (ObjectType), `:40` (version), `:44-53` (backing_dataset), `:54-62` (primary_key_column). 11 property types incl. `geopoint`: `apps/ontology/models.py:135-148`. Typed properties with required/default/validation: `apps/ontology/models.py:151-189`. **No property-level column mapping** (a Property has no `source_column`; only the type maps to a table). | **Partial** |
| 2 | Link types 1:N / N:M, traversable everywhere (object-to-object links, inverse navigation) | Cardinality 1:1/1:N/N:M: `apps/ontology/models.py:273-278`. LinkType with source/target types, properties_schema, inverse_name: `apps/ontology/models.py:281-332`. Link instances with uniqueness constraints: `apps/ontology/models.py:358-416`. Multi-hop traversal endpoint (depth capped at 10): `apps/ontology/api.py:1573-1586` → `LinkService.traverse`. | **Have** |
| 3 | Interfaces / polymorphism (shared shape across object types, interface-based queries) | Interface model with required/optional property lists + implementing types M2M: `apps/ontology/models.py:424-475` (`required_properties:440`, `implementing_types:452`). Interface query params in the query engine: `apps/ontology/query_engine.py:114` (InterfaceQueryParams). REST endpoint: `apps/ontology/api.py:1871`. | **Have** |
| 4 | Function-backed computed properties (function evaluated per object, surfaced like a property) | Function model can attach to an object type: `apps/ontology/models.py:734`, `:796-803` (`attached_to_type`). Sandboxed execution exists: `apps/ontology/function_runner.py:138-139` (subprocess isolation). **But no computed-property binding or evaluation path exists** — repo-wide search for `computed_propert|ComputedProperty|computed_field` returns zero hits; `Function` results are never projected into query responses. | **Partial** |
| 5a | Object instances with full history (every state of every object, time-travelable) | Object with optimistic-concurrency version + soft delete: `apps/ontology/models.py:217-244`. Per-action history: `ActionExecution` stores `previous_values` and `changes`: `apps/ontology/action_executor.py:33-87` (`previous_values:60`, `changes:65`). Cross-cutting audit: `apps/core/models.py:108` (AuditLog). **No general per-object history/version table** — history exists only for action-touched properties. | **Partial** |
| 5b | Materialization of ontology state back to datasets (write-back to the lakehouse) | Nothing: repo-wide search for `materializ|write_back|writeback` returns zero hits. Object instances live in Postgres (`ontology_object` table, `apps/ontology/models.py:246-247`); the backing Iceberg dataset is read-only from AUGUR's perspective. Dataset-side time travel exists (`apps/ontology/time_travel.py:92` `TimeTravelService` — `list_versions :312` via Trino's `$snapshots`) but is not connected to object writes. | **Missing** |
| 6 | Render/display hints per property (formats, units, locale-aware display, UI hints) | Only free-form metadata: `Property.metadata` JSONField documented as "display_name, description, etc.": `apps/ontology/models.py:190-194`. Group-level color/icon exist: `apps/ontology/models.py:105-115`. No structured hint schema (no number format, unit, precision, locale, or renderer binding). | **Partial** |
| 7 | Time-series & geospatial as first-class facets (dedicated types, indexing, queries) | Geospatial: `GEOPOINT` property type `apps/ontology/models.py:148`; near-geo filter in the query engine `apps/ontology/query_engine.py:66` (GeoNearFilter), wired at `apps/ontology/api.py:1806`. Time-series: only generic `date`/`timestamp` primitives `apps/ontology/models.py:142-143` — no time-series facet semantics (no grain, no interpolation, no window queries as ontology concepts). | **Partial** |
| 8 | Scenario / what-if awareness (sandboxed ontology edits, compare, merge) | Scenario engine (snapshot → apply changes → compare → merge): `apps/ontology/scenarios.py:164-453`; ontology branching with schema diff + merge: `apps/ontology/branching.py:172-391`; REST surface: `apps/ontology/branching_api.py:79-288`. **Both services are in-memory** (`ScenarioService._scenarios` class-level dict `apps/ontology/scenarios.py:188-197`; `BranchingService._branches` `apps/ontology/branching.py:194-199`) — not durable across restarts, not multi-process safe. | **Partial** |

**Gap counts (9 rows): Have 2 · Partial 6 · Missing 1.**

---

## 3. Functional Requirements

Priority key: **P0** = release-blocking for v5 GA of AUGUR; **P1** = required for GA of
the wider program; **P2** = post-GA.

Each requirement is testable; Acceptance Criteria (AC) are the ISO 29119 basis for §7.

### Registry & Types

**RFP-01-FR-001 — Object type registry with typed properties.**
The system shall maintain a tenant-scoped registry of object types with named,
typed properties (string, integer, float, boolean, date, timestamp, enum, array,
map, struct, geopoint), required flags, defaults, and validation rules.
*AC:* (a) create/read/update/soft-delete an object type via REST; (b) creating a
property of an unsupported type is rejected 400; (c) duplicate property names within
a type are rejected by constraint (`uq_property_name_per_type`); (d) existing behavior
preserved: `apps/ontology/api.py:205-666`.
**Priority: P0.**

**RFP-01-FR-002 — Value types and shared properties.**
The system shall support reusable domain value types (base type + constraints) and
shared property definitions applied across object types, as today
(`apps/ontology/models.py:524-613`).
*AC:* a value-type change increments its version and does not mutate historical
instances silently; shared-property removal from a type is rejected while properties
depend on it.
**Priority: P1.**

**RFP-01-FR-003 — Property-level backing-source mapping.**
Each property SHALL carry an optional mapping to a source column (or expression) of
the type's backing dataset, alongside the existing type-level
`backing_dataset`/`primary_key_column` mapping.
*AC:* (a) a property with `source_column="cust_name"` resolves reads through the
query engine without renaming the semantic property; (b) unmapped properties remain
valid (computed or Postgres-only); (c) a mapping to a non-existent column fails at
publish time with a precise error naming the column.
**Priority: P0.**

### Links & Traversal

**RFP-01-FR-004 — Link types with full cardinality.**
Link types SHALL declare source/target object types, cardinality (1:1, 1:N, N:M),
optional link-property schemas, and an inverse name — as today
(`apps/ontology/models.py:281-332`) — and SHALL enforce cardinality at link-instance
write time.
*AC:* creating a second link violating 1:1 is rejected; N:M accepts unbounded pairs;
link-instance uniqueness (`uq_link_instance_active`) holds under concurrency.
**Priority: P0.**

**RFP-01-FR-005 — Uniform multi-hop traversal.**
Links SHALL be traversable from any entry point (object API, query engine, MCP tools,
SPARQL/Gremlin export) in both directions, to at least depth 10 as today
(`apps/ontology/api.py:1585`) with a consistent result envelope.
*AC:* (a) traversal of a 3-hop chain returns all intermediate objects; (b) inverse
name navigation returns the correct sources; (c) depth limit is enforced and
configurable per tenant.
**Priority: P0.**

### Polymorphism & Computed Properties

**RFP-01-FR-006 — Interfaces and polymorphic queries.**
Object types SHALL implement interfaces; queries against an interface SHALL return
instances of all implementing types with interface-declared properties resolved
(today: `apps/ontology/models.py:452`, `apps/ontology/query_engine.py:114`,
`apps/ontology/api.py:1871`).
*AC:* adding a type to an interface immediately makes its instances visible to
interface queries; type conformance (required properties present with declared types)
is validated at implement time.
**Priority: P1.**

**RFP-01-FR-007 — Function-backed computed properties.**
The system SHALL bind a `Function` (Python/TypeScript, sandboxed —
`apps/ontology/function_runner.py:138`) to an object type as a **computed property**:
declared name + output schema, evaluated on read (lazily with caching) and never
persisted as source-of-truth.
*AC:* (a) a computed property appears in object reads with its computed value;
(b) evaluation failure returns a typed error and does not fail the whole object read;
(c) computed values are excluded from materialization (FR-010) unless explicitly
declared materializable; (d) per-property cache invalidates on function version change
(pattern exists: `apps/ontology/function_runner.py:359` cache-invalidation test).
**Priority: P0.**

### Instances, History, Materialization

**RFP-01-FR-008 — Object instance lifecycle.**
Object instances SHALL support CRUD, batch, upsert, soft delete, and optimistic
concurrency via version field — as today (`apps/ontology/models.py:217-244`,
`apps/ontology/api.py:1217-1369`).
*AC:* stale-version update is rejected with 409 semantics; batch/upsert honor
per-item errors.
**Priority: P0.**

**RFP-01-FR-009 — Full object history.**
Every mutation of an object (API write, action execution, materialization) SHALL be
recorded as an immutable history entry (before/after, actor, cause, correlation ID),
queryable per object and per point in time. Today only action-touched objects carry
`previous_values` (`apps/ontology/action_executor.py:60`).
*AC:* (a) for any object, `GET /objects/{id}/history` returns every state in order;
(b) `as_of` queries return the state at a timestamp; (c) history is append-only
(no update/delete API); (d) GDPR deletion anonymizes history consistently with
`GDPRDeletionActivities.anonymize_audit_logs`
(`apps/worker/activities/gdpr_activities.py:119`).
**Priority: P0.**

**RFP-01-FR-010 — Materialization to datasets.**
The system SHALL materialize object state back to the backing lakehouse dataset
(Iceberg table) as a governed write: typed columns from the property mapping (FR-003),
schema evolution on publish, and lineage emitted to FATES. Executes via the
**CHRONOS orchestration API** (RFP-03) — never inline in a request thread.
*AC:* (a) after materialization, the backing dataset queried via Trino returns rows
identical to the object set at the materialization version; (b) a failed
materialization leaves the previous dataset snapshot readable (Iceberg snapshot
semantics, cf. MNEMOSYNE RFP-06-FR-010); (c) every run emits a FATES lineage
event; (d) computed properties are excluded unless declared materializable.
**Priority: P0.**

### Display, Time & Space

**RFP-01-FR-011 — Structured render/display hints per property.**
Properties SHALL carry structured display hints (display name, description, number
format, unit, precision, locale behavior, renderer hint: text/enum/color/geo/time)
in a versioned schema, superset of today's free-form `metadata`
(`apps/ontology/models.py:190-194`).
*AC:* (a) hints round-trip through REST and export formats; (b) unknown hint keys are
preserved (forward compatibility); (c) the web UI renders hints without per-type code.
**Priority: P1.**

**RFP-01-FR-012 — Geospatial facet.**
Geopoint properties SHALL be queryable by proximity and bounding box with results
ordered by distance, extending the existing `GeoNearFilter`
(`apps/ontology/query_engine.py:66`).
*AC:* near-query returns k nearest objects with distances; bbox filter composes with
other filters; geo queries push down to Trino spatial functions where available.
**Priority: P1.**

**RFP-01-FR-013 — Time-series facet.**
Properties SHALL be declarable as time-series facets (series key, time grain,
aggregation semantics) enabling windowed/last-N/point-in-time queries as ontology
concepts, not ad-hoc SQL.
*AC:* (a) a declared series answers "value of metric X for object Y at time T" and
"last 30 days of X"; (b) queries are translated by the query engine with no user SQL;
(c) behavior with dataset time travel (`apps/ontology/time_travel.py:160-247`) is
deterministic and documented.
**Priority: P1.**

### Scenarios, Versioning, Export

**RFP-01-FR-014 — Durable scenarios and what-if branches.**
Scenario and branch state SHALL become durable (Postgres-persisted, tenant-safe),
replacing the in-memory stores of `apps/ontology/scenarios.py:188` and
`apps/ontology/branching.py:194`, retaining the current lifecycle (create → apply →
compare → merge) exposed at `apps/ontology/branching_api.py:79-288`.
*AC:* (a) scenarios survive process restart; (b) two API workers see the same branch;
(c) comparison reports added/removed/changed types and breaking changes
(`ScenarioComparison.has_breaking_changes`,
`apps/ontology/scenarios.py:116` semantics preserved).
**Priority: P0.**

**RFP-01-FR-015 — Ontology export/import: OWL, RDF, JSON-LD, SPARQL.**
The complete ontology (types, properties, links, interfaces, value types, display
hints) SHALL export to OWL/RDF (Turtle, N-Triples), JSON-LD, and be queryable via
SPARQL; the same formats SHALL round-trip import into an empty branch.
*AC:* (a) export of a fixture ontology validates against OWL 2 DL profile tooling;
(b) `export → import → export` is byte-stable modulo blank-node relabeling;
(c) SPARQL queries over the exported graph answer type/link questions that the REST
API answers (parity fixture); (d) export includes instance data as a configurable
option; (e) export runs chunked for ≥1M instances without OOM (via CHRONOS job).
**Priority: P0.** *(Kill-Shot #1: the anti-lock-in deliverable.)*

**RFP-01-FR-016 — Graph traversal via Gremlin/TinkerPop.**
The link graph SHALL be traversable with Gremlin through an Apache TinkerPop
interface, supporting the same navigation semantics as FR-005 for external tools.
*AC:* a Gremlin client can walk object→link→object chains and filter on properties;
results respect tenant isolation (AEGIS enforcement hook); traversal performance
meets NFR-01-01 on the standard graph fixture.
**Priority: P1.**

**RFP-01-FR-017 — Query engine continuity (Trino).**
Semantic queries (filters, aggregation, cursor pagination, interface queries) SHALL
continue to compile to Trino SQL over backing datasets as today
(`apps/ontology/query_engine.py:260-379`), with identifier validation
(`:129-148`) and parameter inlining rules preserved.
*AC:* no regression on existing query-engine tests; property-level mapping (FR-003)
appears correctly in generated SQL.
**Priority: P0.**

**RFP-01-FR-018 — Struct and enum type system.**
StructType nested composites (`apps/ontology/models.py:483-516`) and enum properties
SHALL survive export/import and computed-property schemas without lossy coercion.
*AC:* struct field order/optionality round-trips JSON-LD ↔ ORM.
**Priority: P2.**

**RFP-01-FR-019 — Ontology integrity across branches.**
Merging a branch SHALL enforce global invariants: no duplicate active type names
(`uq_object_type_name_active` pattern), no dangling link types, no interface
conformance breakage.
*AC:* a merge violating an invariant is rejected with a diff of violations (extends
`BranchingService.merge_branch`, `apps/ontology/branching.py:344`).
**Priority: P1.**

**RFP-01-FR-020 — Markings hooks for AEGIS.**
Types and properties SHALL carry classification markings that AUGUR propagates to
instances and exports, deferring enforcement decisions to AEGIS.
*AC:* a marked property's value is masked in reads for unprivileged callers
(per AEGIS contract); markings export in JSON-LD context.
**Priority: P1.**

---

## 4. Non-Functional Requirements (ISO/IEC 25010)

| ID | 25010 characteristic | Requirement | Concrete target |
|---|---|---|---|
| NFR-01-01 | Performance efficiency | Object read via query engine (p95) | ≤ 300 ms for 10k-instance types on the reference cluster; traversal depth-3 ≤ 500 ms |
| NFR-01-02 | Performance efficiency | Export throughput | ≥ 100k triples/s single node; 1M-instance export completes ≤ 15 min via CHRONOS job |
| NFR-01-03 | Performance efficiency | Computed property evaluation | Cached eval p95 ≤ 50 ms; cache hit ratio ≥ 90% on read-heavy fixtures |
| NFR-01-04 | Reliability | History durability | Zero acknowledged-write loss under process kill (history append acknowledged ⇒ durable) |
| NFR-01-05 | Reliability | Materialization atomicity | Iceberg snapshot semantics: readers see before or after, never partial |
| NFR-01-06 | Reliability | Export/import determinism | Byte-stable round-trip (modulo blank nodes) on every CI run |
| NFR-01-07 | Security | Tenant isolation | Every query path filters by tenant; cross-tenant access attempt = 0 successes in the adversarial test suite (with AEGIS) |
| NFR-01-08 | Security | Sandboxed functions | Computed-property functions run with the isolation guarantees of `FunctionRunner` (`apps/ontology/function_runner.py:139`): separate process, enforced timeout kill (`:397-401`), no ORM access |
| NFR-01-09 | Security | Export authorization | Export honors markings (FR-020): unauthorized export omits or masks protected values |
| NFR-01-10 | Maintainability | Test coverage | ≥ 85% line coverage on `apps/ontology/`; all FRs trace to ≥ 1 automated test |
| NFR-01-11 | Maintainability | Schema migration safety | All model changes backward-compatible for 1 minor version; migrations reversible or documented irreversible |
| NFR-01-12 | Portability | Format portability | OWL/RDF/JSON-LD exports load into ≥ 2 independent triple stores (e.g. Jena Fuseki, GraphDB or Blazegraph-class) without repair |
| NFR-01-13 | Portability | Deployment | AUGUR runs in the air-gapped profile with no network egress (export is local) |
| NFR-01-14 | Compatibility | REST stability | Existing endpoints under `apps/ontology/api.py` keep request/response contracts within v5 (additive changes only) |

---

## 5. Technology Selection

| Component | Chosen | Foundation | Justification |
|---|---|---|---|
| Semantic web framework (OWL/RDF/JSON-LD/SPARQL) | **Apache Jena** (+ Fuseki for SPARQL endpoint) | ASF — **top-level** (graduated 2012; active TLP per ASF board reports, 2026) | The only ASF-grade, complete RDF/OWL/SPARQL stack; direct implementation of Kill-Shot #1 |
| Graph traversal | **Apache TinkerPop** (Gremlin) | ASF — **top-level** (2016; active, 4.0 in beta per 2026 board report) | Standard graph traversal API usable from many languages; provider-agnostic (works over PG-backed TinkerGraph/`sqlg`-class stores or a dedicated graph DB) |
| Metadata/instance storage | **PostgreSQL** | PostgreSQL Global Development Group (PostgreSQL License) | See Exceptions below |
| Semantic query execution | **Apache Trino** (existing) | ASF — top-level | Already integrated (`apps/core/lib/trino.py`, used by `apps/ontology/query_engine.py:24`); federated SQL over Iceberg |
| Table format | **Apache Iceberg** (existing) | ASF — top-level | Read today via Trino's Iceberg connector (`apps/ontology/time_travel.py:312` `$snapshots`); snapshot semantics back FR-009/010 |
| Function runtime | Existing `FunctionRunner` (in-repo) | Voyant (Apache-2.0) | Subprocess-sandboxed Python/TS already built and tested (`apps/ontology/function_runner.py`, `function_runner_tests.py`) — no ASF project provides sandboxed multi-language function execution as a library |

### 5.1 Exceptions & why no ASF option qualifies

| Exception | Why it is not ASF | Why no ASF option qualifies |
|---|---|---|
| **PostgreSQL** (metadata + instance + history storage) | PostgreSQL License, PGDG | The ASF's only production relational database is **Apache Derby** (embeddable, single-writer Java DB); it is not competitive with PostgreSQL for concurrent multi-tenant OLTP, JSONB property storage, or operational tooling. PostgreSQL is also the repository's existing datastore (Django ORM models throughout `apps/ontology/models.py`); replacing it would be strictly worse and slower. *This is an infrastructure exception, not a semantic-layer choice.* |
| **confluent-kafka** (Python client, if Kafka events are consumed — see RFP-02) | BSD-3, Confluent Inc. | No ASF Python Kafka client exists (kafka-python is not ASF). The *broker* is Apache Kafka (ASF TLP). Only the client binding is excepted. |
| **Python/Django/Temporal SDK base platform** (inherited) | PSF / BSD / MIT | Pre-existing v4 platform; AUGUR builds on it. Re-platforming is out of scope and would violate the minimal-change rule (RULES.md §4). |

Note on RDF in Python: `rdflib` is not ASF either; the selection avoids it for
authoritative export/import by placing **Apache Jena** (ASF) in the serialization and
validation path. Where a pure-Python convenience binding is used for tests only, it is
non-authoritative and labeled as such.

---

## 6. Deliverables & Milestones

Effort in engineer-weeks (estimates, basis: comparable v4 subsystems in this repo;
master-plan §5.11 estimation basis). Arrows = dependencies ("→ consumes", "← feeds").

| Milestone | Deliverable | Effort | Dependencies |
|---|---|---|---|
| **M1 — Portable semantics** | FR-003 property mapping; FR-015 OWL/RDF/JSON-LD export/import + SPARQL (Fuseki); FR-017 query-engine integration of mappings | 14 ew | → consumes CHRONOS orchestration API (export jobs); ← feeds FATES (export lineage events) |
| **M2 — History & materialization** | FR-009 object history; FR-010 materialization to Iceberg; GDPR-consistent history anonymization | 12 ew | → consumes CHRONOS (materialization runs), AEGIS (write markings), FATES (lineage); ← feeds HEPHAESTUS (dataset contracts) |
| **M3 — Computed & facets** | FR-007 computed properties; FR-012 geospatial; FR-013 time-series facet | 11 ew | → consumes AEGIS (function permissions); independent of NOMOS |
| **M4 — Durable branching & graph** | FR-014 durable scenarios/branches; FR-016 TinkerPop/Gremlin; FR-019 merge integrity | 9 ew | → consumes AEGIS (branch visibility) |
| **M5 — Hints & polish** | FR-011 display hints; FR-001/002/006/008/018 hardening; FR-020 markings hooks | 8 ew | → consumes AEGIS (markings contract) |

**Total: ≈ 54 engineer-weeks.** M1–M2 are P0 for v5 GA; M3–M5 parallelize across 2
engineers after M1 lands.

---

## 7. Acceptance Test Plan (ISO/IEC 29119)

**Test levels** (29119-4 alignment):
1. **Unit** — property validation, mapping resolution, export serializers (per-FR).
2. **Integration** — query engine ↔ Trino (testcontainers or reference cluster),
   history ↔ Postgres, export ↔ Jena/Fuseki round-trip.
3. **System** — full REST journeys per FR, multi-tenant adversarial suite.
4. **Acceptance** — the Kill-Shot scenario below, run against a customer-style fixture.

**Key scenarios (gate = pass):**
- **G1 Export kill-shot:** fixture ontology (50 types, 200 links) exports to OWL/JSON-LD,
  imports into an independent Jena Fuseki instance, answers 20 parity SPARQL queries
  identically to REST. (FR-015, NFR-01-06/12)
- **G2 History truth:** 1k mixed mutations (API, action, materialization) then
  reconstruct any object at any timestamp; 100% match with recorded writes. (FR-009)
- **G3 Materialization:** 100k objects → dataset; Trino read-back equals object state;
  injected failure leaves prior snapshot readable. (FR-010, NFR-01-05)
- **G4 Computed properties:** crash/timeout functions degrade gracefully; cache
  invalidation on version bump. (FR-007, NFR-01-08)
- **G5 Durable scenarios:** kill API workers mid-scenario; state intact after restart.
  (FR-014)
- **G6 Traversal:** depth-10 traversal + inverse navigation parity across REST,
  Gremlin, and SPARQL. (FR-005/016)

**Exit gates:** all P0 FRs have passing automated tests (NFR-01-10); coverage gate
≥ 85%; zero open P0/P1 defects; NFR performance targets measured on the reference
profile and recorded in `docs/operations/`.

---

## 8. Out of Scope

- Kinetic layer (action types, submissions, side effects, approvals) — **RFP-02 NOMOS**.
- Orchestration/scheduling of materialization and export jobs — **RFP-03 CHRONOS**
  (AUGUR consumes it; does not build job runners).
- Lineage graph storage and UI — **FATES** module (AUGUR emits events only).
- Markings policy engine and access-control decisions — **AEGIS** (AUGUR stores and
  propagates markings only).
- Pipeline execution / dataset construction — **HEPHAESTUS** (and note: the v4
  pipeline execution facade was removed 2026-12-08 and is not a baseline to extend).
- Agent tooling and evals — **PYTHIA / CRUCIBLE**.
- UI/UX beyond display-hint contracts (workspaces/dashboard builders are their own
  modules).
- Cross-tenant ontology sharing/marketplace (post-GA consideration).

---

## 9. Appendix A — Interfaces

**Consumed:**
- `apps/core/lib/trino.py` — `TrinoClient` (query execution).
- `apps/ontology/time_travel.py` — `TimeTravelService.list_versions` (dataset versions via Trino `$snapshots`).
- CHRONOS orchestration API (RFP-03) — start/cancel/observe long-running jobs.
- AEGIS — markings contract, enforcement hooks for reads/exports.
- NOMOS — action-type references to object types (FK integrity).

**Provided:**
- REST: existing ontology router (`apps/ontology/api.py`, 47 endpoints incl.
  `/types`, `/objects`, `/links`, `/objects/{id}/traverse`, `/interfaces/{id}/query`,
  `/datasets/{id}/versions`) + new: `/objects/{id}/history`, `/materialize`,
  `/export/{format}`, `/import`, `/computed/{name}`.
- Events (to FATES/NOMOS): `ontology.type.changed`, `ontology.object.history`,
  `ontology.materialized`, `ontology.exported` (via `apps/core/lib/events.py`
  Kafka producer + `apps/core/events.py` channel publishers).
- SPARQL endpoint (Fuseki) and Gremlin endpoint (TinkerPop), tenant-scoped.

## 10. Appendix B — Open Questions

1. **Jena deployment shape:** sidecar JVM (Fuseki) vs. embed via service? Air-gap
   profile must ship a signed JVM runtime — ops impact unquantified.
2. **TinkerPop storage backend:** PostgreSQL-backed (single store, slower traversals)
   vs. dual-write to a graph store (consistency burden)? Decision needed before M4.
3. **Computed-property pricing/limits:** per-object evaluation cost metering —
   coordinate with the metering workstream (master plan §3.8).
4. **History retention:** indefinite retention vs. tiered archival to the lakehouse;
   GDPR interplay for EU tenants needs a policy decision (FATES/AEGIS).
5. **Master-plan count discrepancy:** VOYANT-V5-MASTER-PLAN-5.0.0 §1.3 cites
   "Temporal (19 workflows / 71 activities)"; direct count on 2026-12-08 finds 18
   `@workflow.defn` classes and 63 `@activity.defn` registrations in default worker
   mode (see RFP-03). Reconcile the master-plan number or document its counting basis.
