# ADR 007: ODL v1 Draft — Ontology Definition Language (`apps/ontology/odl/`)

- **Status:** Proposed
- **Date:** 2026-12-09
- **Context:** The master plan (§3.2) makes ODL the portable canonical schema for the full ontology — "one file, five consumers" (P7): runtime store, OWL/JSON-LD/OSI export, UI form validation, MCP tool JSON Schema, marking propagation, and lineage by construction. M1.a (10 ew) delivers "ODL v1 schema + validator + load/diff over existing models"; M1.g (4 ew) delivers exporters/importers with a golden-file round-trip gate. §3.2 provides a normative *sketch* and states that "the M1 ADR ratifies the full schema" — this is that ADR. The runtime store remains the existing `apps/ontology/models.py` (14 model classes plus 2 `TextChoices` enums, 994 LOC: `ObjectType`, `Property`, `Object`, `LinkType`, `Link`, `Interface`, `StructType`, `SharedProperty`, `ValueType`, `ActionType`, `Function`, …) — ODL is the **interchange format**, not a second store. Standards risk (§6.7) is explicit: ODL is the internal canonical form; OSI/OWL/JSON-LD are *adapters*; the kernel never depends on an external schema.
- **Decision Drivers:** (1) Portability is a kill-shot — round-trip fidelity is "a release gate, not a nice-to-have" (§3.2-4), so the canonical form must map losslessly onto both the models and the exports. (2) One file, five consumers — `submission_criteria` must compile to UI validation *and* MCP tool JSON Schema; `declared_inputs/outputs` must compile to lineage (ADR 005); `security` blocks must feed the propagation engine (ADR 006); render hints must drive object views (M4). (3) Merge semantics are needed for co-branching (M2/M3) — stable IDs and explicit merge rules now, not invented during a merge conflict. (4) Validation must be actionable (M1.a exit: "invalid ODL rejected with actionable errors") — a schema with silent acceptance is a fake door. (5) PD-1: the draft ratifies only what maps onto real code; anything aspirational is out of v1.

## Options Considered

1. **OWL (or JSON-LD) as the canonical form.**
   - *Pros:* standards-native; export trivial.
   - *Cons:* OWL is a poor authoring/merge format (RDF blank nodes, reification for actions); kinetic elements (submission criteria, undo strategy, side effects) have no standard home and would be extension soup; round-trip equality is hard to define over RDF isomorphism; contradicts §6.7 (kernel must not depend on an external schema); rejected — OWL/JSON-LD are **exports** of ODL, not ODL itself.
2. **JSON Schema documents per element type (no unified language).**
   - *Pros:* validators for free; tooling mature.
   - *Cons:* no cross-element referential rules (link endpoints, interface members, function I/O); no single-file package identity; merge semantics undefined; rejected — JSON Schema is used *inside* ODL for payload/parameter specs, not as the language.
3. **Custom YAML/JSON canonical schema + adapters (recommended).**
   - *Pros:* one package = one merge unit; authoring and review are readable diffs; the five consumers each get a well-defined projection; export adapters (OWL/JSON-LD/OSI) are one-way-or-round-trip code under golden-file control; identity/merge rules are ours to fix.
   - *Cons:* we own the schema's evolution (mitigated: additive-first rule, semver on the `ontology` header, this ADR governs breaking changes); external tools don't read ODL natively (that is what the adapters are for).
4. **Executable DSL (Python/TypeScript ontology definitions).**
   - *Pros:* maximum expressiveness.
   - *Cons:* unmergeable in review, unparseable by non-JavaScript consumers, a code-execution surface in a governance document; rejected.

## Decision

1. **Canonical form:** YAML 1.2 as the authoring syntax, with a lossless JSON mapping (same schema; YAML is the pretty face, JSON is the machine form). One file (or a directory of files under one `ontology` header) is one **ontology package**. UTF-8; element IDs are stable slugs and are the merge keys; display names are never identifiers.

2. **Document shape (v1 sections, ratifying the §3.2 sketch):**
   - `ontology:` — `{ id, version (semver), markings, description }` (markings reference the ADR 006 lattice).
   - `object_types[]` — `{ id, display: { icon, default_view, …render hints }, identity: [property ids], properties[], policies[] }`; properties are `{ id, type, identity?, default?, validation?, markings_inherit?, … }` where `type` is a primitive, a `ValueType`/`StructType` reference, `enum[...]`, or `computed` with `function: <Function id>`.
   - `link_types[]` — `{ id, from, to, cardinality: one-to-one|one-to-many|many-to-many|many-to-one, properties_schema?, inverse_name? }`.
   - `interfaces[]` — `{ id, members: [object type ids], required_properties[], optional_properties[] }` (multi-type contracts).
   - `action_types[]` — `{ id: <ObjectType>.<verb>, submission_criteria[], effects[], side_effects[], undo: { strategy: inverse_action|snapshot_restore }, approvals: { threshold_confidence, roles }, security: { markings_add, audited }, parameters }`. This is the declarative action-type registry over `action_executor.py` (§3.2-3).
   - `functions[]` — `{ id, runtime: sandbox-python, declared_inputs[], declared_outputs[], source|source_ref, entry_point, limits }` over `function_runner.py`; `declared_inputs/outputs` are the lineage contract (ADR 005).
   - `policies[]` — the security annotations (property visibility, masking, `deny_when`, `llm_visibility`) that feed ADR 006's three gates.
   Every element carries an optional `version` and `metadata` extension bag; unknown *top-level* keys are validation errors (fail-closed), unknown keys inside `metadata` are passed through.

3. **Validation rules (static, all-or-nothing):** unique IDs within the package; referential integrity (link endpoints, interface members, function `declared_inputs/outputs`, action `effects` targets all resolve); identity keys are non-computed properties and required on every object type; cardinality values are from the enum; property `type` references resolve (primitives, value/struct types, enums well-formed); `submission_criteria` expressions parse under a **restricted expression grammar** (predicates over declared fields — no arbitrary code, no imports); `security` markings reference markings defined in the lattice schema (ADR 006); semver well-formed. Validation returns **all** errors with JSON-pointer locations and remediation text (M1.a exit criterion: "invalid ODL rejected with actionable errors"). Any validation error means **nothing is applied** (fail-closed).

4. **Load / diff / merge semantics:**
   - **Load:** parse → validate → compute a change plan (structural diff vs. the current runtime state) → apply the plan in **one transaction**. Partial application does not exist.
   - **Diff:** element-granular structural diff — added / removed / changed per section, per element ID — renderable in CLI and dashboard (M1.a "diff renders").
   - **Merge (document level):** three-way merge keyed on stable element IDs + `version` fields; non-overlapping changes merge clean; overlapping changes conflict and require explicit resolution. **Security-affecting elements (`policies`, markings, visibility, action `security`/`approvals`) never auto-merge** — any conflict there is a hard conflict requiring a privileged, audited resolution (fail-closed, consistent with ADR 006). Removal of an element that others reference is a conflict, not a delete.
   - **Branch-level ontology merge** (three-way with policy checks vs. lock-and-apply) is decision register item **D4**, due at M1.d and deliberately **not** decided here; this ADR fixes only the file-level semantics D4 must build on.

5. **Mapping onto `apps/ontology/models.py` (runtime store stays authoritative):**
   | ODL element | Runtime model(s) |
   |---|---|
   | `object_types[]` (+ display hints) | `ObjectType` (`backing_dataset`, `primary_key_column` ↔ `identity`), `ObjectTypeGroup` (icon/color/order) |
   | `properties[]` | `Property` (`property_type`, `required`, `default_value`, `validation_rules`), shared ones via `SharedProperty`, types via `ValueType` / `StructType` |
   | `link_types[]` | `LinkType` (`source_object_type`, `target_object_type`, `cardinality`, `properties_schema`, `inverse_name`); instances remain `Link` rows (data, not schema) |
   | `interfaces[]` | `Interface` (`required_properties`, `optional_properties`, `implementing_types`) |
   | `action_types[]` | `ActionType` (`parameters`, `rules` ↔ `submission_criteria`, `side_effects`, `undoable`/`undo_rules` ↔ `undo`, `required_permission`, `requires_approval` ↔ `approvals`) |
   | `functions[]` | `Function` (`source_code`, `entry_point`, `input_schema`/`output_schema` ↔ `declared_inputs`/`declared_outputs`, `attached_to_type`/`attached_to_action`, limits) |
   | `policies[]` | `apps/governance` policy models (`RowSecurityPolicy`, `ColumnMaskPolicy`, `CellSecurityPolicy`, `Policy`) — schema-owned by ODL, enforced by ADR 006 |
   Load creates/updates these rows; nothing in the models requires an ODL file to exist (runtime is not file-backed — PD-1: no fake coupling).

6. **Consumers and exports:** `submission_criteria` + `parameters` compile to UI form validation **and** MCP tool JSON Schema (M3 tool auto-exposure regenerates `mcp/tools_ontology.py` from ODL); `functions.declared_*` populate `columnLineage` (ADR 005); `security`/`policies` feed the marking engine (ADR 006); `display` render hints drive object views (M4). Exporters/importers (M1.g): OWL (TTL), JSON-LD context + graph, OSI adapter, dbt-manifest importer — all read/write the canonical form. **Round-trip golden-file equality is the M1 gate** on a non-trivial ontology (≥20 object types with actions and policies); that gate, not prose, defines "fidelity" (§7 targets ≥99.9% semantic fidelity — the exact equality definition lives in the round-trip harness spec, not in this ADR).

## Consequences

- **Positive:** one mergeable, reviewable source of truth with five compiled consumers — the P7 "one model" made concrete; export/import becomes adapter code under golden-file control, converting §6.7 standards risk into influence (M6 OSI work writes against ODL); action types and function I/O become declarative, which is what makes lineage "by construction" and tool auto-exposure mechanical; stable IDs give M2 co-branching a merge key to build on.
- **Negative:** schema evolution is ours to govern (additive-first; breaking changes need a new ADR revision — Flightbook change control); the restricted expression grammar will not cover every predicate on day one (extend it deliberately; never smuggle code into criteria — that would reopen Decision 4's rejection); the load transaction is all-or-nothing, so large ontology imports must be chunked by package, not by element; keeping the mapping table honest as models evolve needs a conformance test (load → export → load is idempotent), tracked under M1.a.
- **Out of v1:** custom reasoner (§3.2 will-not-build: structural validation only, via owlready2/RDFLib in exporters); temporal knowledge-graph semantics (time travel + branches cover decision-reproducibility); runtime file-watching/auto-reload.

## Compliance

- **PD-1 (no fake):** every ODL element maps to a real model field or a real compiler target (Decision 5/6 table is checked by the M1.a conformance test); nothing in the schema is aspirational; anything not yet loadable is rejected by the validator rather than ignored.
- **PD-3 (measured truth):** the only numbers here are gate thresholds copied verbatim from the master plan (≥20 object types; ≥99.9% semantic fidelity) — no invented metrics; round-trip results are recorded from the M1.g golden-file run.
- **PD-2 (fail-closed):** validation errors block the entire load; security-element merge conflicts require privileged resolution (Decision 4).
- **Flightbook §5 M1 gate** — "OWL/JSON-LD golden-file round-trip on a ≥20-object ontology" — is the acceptance test for M1.a + M1.g.
