# ADR 006: Security Marking Lattice and Propagation Algebra — One Policy, Three Gates (`apps/governance`)

- **Status:** Proposed
- **Date:** 2026-12-09
- **Context:** The master plan (§3.5) makes markings propagation one of the four M1 subsystems. Today `apps/governance` has real enforcement primitives — `abac.py`, `cell_security.py`, and models `RowSecurityPolicy`, `ColumnMaskPolicy`, `ColumnMask`, `DataClassification`, `SecurityPolicy`, `CellSecurityPolicy` — with RLS/column-masking wired into the SQL path (M0 residual: finish and gate-test on DuckDB **and** Trino). Missing entirely: a marking model, propagation through derivation, property-level policies on objects, and LLM-context visibility controls. The M1 gates require: markings propagate correctly across a **3-hop derivation chain**; declassification requires privileged role + audit; and cell/property policy cannot be bypassed via GraphQL, MCP tools, or search paths (M1.e, M1.f). PD-8 is absolute: a security control that exists but is not wired is **missing**.
- **Decision Drivers:** (1) Fail-closed is the product thesis — a data platform that leaks under derivation is dead on arrival for the EU public-sector design partner target (§5.13). (2) Propagation must be *provable*: the marking computation is recorded in lineage events (ADR 005), so "security travels with data" is evidence, not assurance. (3) One policy, three gates: per-gate policy authoring drifts; the §3.5 requirement is a single declarative policy compiled to SQL, API-serialization, and LLM-context enforcement with a shared conformance suite. (4) Small team (§5.9): the policy language is deliberately a declarative schema, not a XACML/OPA implementation (§3.5 will-not-build). (5) Compartments matter as much as levels — GDPR-style `EU-PERSONAL` is the concrete design-partner case (§3.5 example), so a single linear hierarchy is insufficient.

## Options Considered

1. **Flat label set (no algebra).**
   - *Pros:* trivial to implement and reason about.
   - *Cons:* no way to say "derived from CONFIDENTIAL and SECRET → SECRET"; propagation becomes ad-hoc per case; compartments force label explosion; rejected — this is how half-wired marking systems end up with silent leaks.
2. **Hierarchical levels only (total order, e.g. UNCLASSIFIED < CONFIDENTIAL < SECRET).**
   - *Pros:* simple join (`max`); familiar from government classification.
   - *Cons:* cannot express need-to-know compartments (`EU-PERSONAL` orthogonal to level); the GDPR case forces either over-classification or leaks; rejected as the *whole* model, retained as one factor.
3. **Product lattice: hierarchical level × compartment set (recommended).**
   - *Pros:* join is well-defined and most-restrictive by construction; compartments compose with levels; covers the §3.5 examples verbatim; small formal surface (a join-semilattice); propagation algebra is one formula.
   - *Cons:* users must learn two concepts (level + compartments); lattice reasoning in tests needs table-driven fixtures; chosen despite the modest extra complexity because the alternative is case-by-case security.
4. **External policy engine (OPA / XACML) as the decision plane.**
   - *Pros:* standard policy language; industry tooling.
   - *Cons:* §3.5 explicitly will-not-build a XACML/OPA dependency in v1; an external decision service adds a fail-closed critical-path service and a second policy plane to keep in sync (see ADR 002's Ranger rejection); deferred — an OPA bridge is a possible M6 community item, and re-entry requires a new ADR (ADR 002 rule).
5. **Enforcement: one policy engine per gate (SQL engine, serializer engine, prompt filter), each interpreting the policy directly.**
   - *Pros:* each gate is native to its stack.
   - *Cons:* three interpreters = three drift points; conformance would compare implementations instead of outputs; rejected.
6. **One policy schema → compiled to three gate targets (recommended).** Single declarative policy; three *targets* (row-filter/column-mask expressions, serializer rules, prompt-context filters); one shared conformance suite asserts identical decisions at all three gates. Drift becomes a CI failure, not a review finding.

## Decision

1. **Lattice structure.** A marking is a pair **m = (L, C)** where `L` is a security level from a configured total chain (default `UNCLASSIFIED < CONFIDENTIAL < SECRET`) and `C` is a set of compartments (e.g. `EU-PERSONAL`) from a configured set. Order: `(L₁,C₁) ⊑ (L₂,C₂) ⇔ L₁ ≤ L₂ ∧ C₁ ⊆ C₂`. Join (the propagation operator): `(L₁,C₁) ⊔ (L₂,C₂) = (max(L₁,L₂), C₁ ∪ C₂)` — **join = most restrictive**, associative, commutative, idempotent (a join-semilattice with least element `(UNCLASSIFIED, ∅)`). Access is granted only when the caller's clearance `(L_c, C_c)` satisfies `m ⊑ (L_c, C_c)` — i.e. level at-or-above **and** compartments all held (need-to-know). Configuration of chains/compartments lives in the lattice schema (§3.5 shape); the algebra above is fixed.

2. **Attachment points:** datasets, tables/columns, object types, object instances, properties, action types, and agent sessions (§3.5-1). Attachments on instances/properties override inherited defaults only *upward* (a property may be more restrictive than its object type, never less — a narrowing override must still dominate under ⊑; attempts to widen are validation errors).

3. **Propagation (the core bet, §3.5-2):** every derived artifact's marking is the **join of the markings of all its inputs** — data inputs, code-declared inputs (function-backed properties via ODL `declared_inputs`, ADR 007), and any object/property written by an action (effects and side effects alike). Join is transitive, so multi-hop chains propagate by induction; the M1 gate proves it over a **3-hop derivation chain** in tests. The computed marking is recorded in the lineage event's `run.facets.markings` (ADR 005) — propagation is therefore **provable from the event log**, not assumed.

4. **Undeclared inputs are fail-closed:** if a derivation consumes an input it did not declare, the result receives the **most restrictive marking in scope** (the default per §3.5-2) and the anomaly is audited. A strict policy mode may instead reject the derivation outright; the scope-max default is normative and never "least restrictive" or "ignore".

5. **Declassification:** markings are lowered **only** by explicit rules declared in the policy schema — `{ from, to, roles, audit: required, reason_required: true }` (§3.5 example: `CONFIDENTIAL → UNCLASSIFIED` by `data-steward`). Rules require: (a) the acting identity holds the privileged role at call time, (b) a reason string, (c) an immutable audit record carrying actor, marking context, and the lineage correlation ID. Join never lowers a marking implicitly; there is no automatic declassification path (PD-2/PD-8). Denied declassification attempts are audited like denials.

6. **One policy → three gates (§3.5-3):** one declarative policy schema (markings + role/attribute predicates + masking spec, e.g. the §3.5 YAML shape with `scope` / `require` / `masking` / `deny_when` / `llm_visibility` / `engine`) compiles to:
   - **SQL gate:** row filter + column mask (and cell decisions via `cell_security.py`) in both DuckDB and Trino handlers (`apps/sql`), extending the existing `RowSecurityPolicy` / `ColumnMaskPolicy` wiring from M0.
   - **API-serialization gate:** property/cell-level enforcement in REST serializers, GraphQL resolvers, MCP tool responses, and search results — every read surface, not just `/sql/query`.
   - **LLM-context gate:** the model broker (`apps/llm_providers`) filters prompt context and tool returns through marking allowlists (`llm_visibility`); raw rows never reach a model when the caller lacks clearance; the broker logs the marking context of every prompt.
   Every gate **fails closed**: an evaluation error, unknown marking, or unresolvable policy denies the access and audits it (PD-2/PD-8). A **shared conformance suite** runs the same policy decision cases against all three gates in CI (M1.f exit: "one policy suite passes against all three gates; GraphQL/MCP bypass attempts fail"), plus the scripted M1 penetration gate asserting cell/property policy cannot be bypassed via GraphQL, MCP, or search.

7. **Audit:** every denial, declassification (granted or attempted), and policy-evaluation failure is an immutable audit record with actor, marking context, and lineage correlation ID (§3.5-4).

## Consequences

- **Positive:** "security travels with data" becomes a one-formula guarantee (join over inputs) with proof artifacts in the lineage log; one policy source means a new read surface (a new API, a new tool) inherits governance by re-targeting the compiler, not by re-authoring policy; the three-gate conformance suite turns policy drift into a red build; the compartment factor covers the GDPR design-partner case without over-classification; the M1.e/M1.f gates map 1:1 onto Decisions 3–6.
- **Negative:** the join-most-restrictive default can over-classify derivations with undeclared inputs (deliberate: an over-classified artifact is recoverable, a leaked one is not); three compiler targets (SQL expression, serializer rule, prompt filter) are three code paths to maintain — bounded by the conformance suite; lattice fixtures make test data more verbose (table-driven helpers mitigate); clearance evaluation on hot read paths adds decision overhead — record measured numbers from M1.f runs only (PD-3), never estimates.
- **Deferred:** OPA/XACML policy languages (M6 community option, ADR re-entry required); cross-organization marking federation (§3.5 will-not-build until a design partner needs it).

## Compliance

- **PD-2 (fail-closed) / PD-8 (security is never a fallback):** every gate denies on error or unknown state; a control not wired on a path is treated as missing and blocks the M1 gate (§3.5, Flightbook §5).
- **PD-3 (measured truth):** no performance or coverage numbers are asserted here; the 3-hop propagation and bypass-resistance claims exist only once the M1.e/M1.f tests pass on real infra (PD-4) and QC re-runs them (PD-5).
- **PD-1 (no fake):** the declassification path is fully implemented or absent — there is no partially audited mode.
- **Flightbook §5 M1 gate** — "markings propagate across a 3-hop chain fail-closed; cell/property policy cannot be bypassed via GraphQL/MCP/search" — is the acceptance test for Decisions 3–6.
