# RFP-08 — AEGIS, Security & Governance — Build Specification

**Document ID:** VOYANT-RFP-08-AEGIS-V5
**Version:** 5.0.0
**Date:** 2026-12-08
**Status:** Active
**Owner:** Voyant Platform Team
**Compliance:** ISO/IEC/IEEE 29148:2018 (requirements) · ISO/IEC 25010:2011 (quality) · ISO/IEC/IEEE 29119-1:2013 (testing); security requirements informed by ISO/IEC 27001 A.8/A.9 and GDPR Art. 25/32
**Series:** Voyant v5 Build Specifications (RFP-08). Companion docs: RFP-07 FATES (lineage — propagation edges), RFP-09 PYTHIA (agents — model-context gate), RFP-06 MNEMOSYNE (marking-aware versioning), RFP-03 CHRONOS (declassification jobs).
**Program spine:** `docs/plans/2026-12-08-VOYANT-V5-OPEN-PALANTIR-MASTER-PLAN.md` (VOYANT-V5-MASTER-PLAN-5.0.0), esp. §3.5 and M1.e–M1.f.
**Benchmark source:** Palantir Foundry platform research program, 2026-12-08 — this module owns functions **#49–55** of the Voyant v5 Palantir function inventory.

| Rev | Date | Author | Change |
|-----|------|--------|--------|
| 5.0.0 | 2026-12-08 | Voyant Platform Team | Initial issue. Post-cleanup baseline (2026-12-08 audit). |

**Evidence convention:** every "Voyant today" claim cites `file:line` verified by reading the repository on 2026-12-08 (post-cleanup working tree). Dead/fake code removed on that date (Ranger/Atlas clients, drift module, CAPTCHA stack, CDC, pipeline execution facade) is **not** described as existing — notably, there is **no** Ranger or Atlas client in the repo today; §6 selections are new build. The stub permission checker `default_permission_check` in `apps/ontology/action_executor.py:127-133` ("Always returns True") is documented as a stub and is being made real in the M0 hardening work (folded into D-08.4); nothing in this RFP treats it as enforcement.

**Table of Contents**

1. Purpose and Scope of This RFP
2. Module Charter
3. Palantir Benchmark — Voyant Today
4. Functional Requirements (RFP-08-FR-001…014)
5. Non-Functional Requirements (ISO/IEC 25010)
6. Technology Selection (ASF-first) & Exceptions
7. Deliverables & Milestones
8. Acceptance Test Plan (ISO/IEC 29119-flavored)
9. Out of Scope
10. Appendix (interfaces, open questions, naming map)

---

## 1. Purpose and Scope of This RFP

AEGIS is the Voyant security and governance plane: tenancy, **markings that propagate through derivation**, classification-based access control, object/property/cell-level security, discretionary RBAC, sessions/encryption/audit, and the rule that **access-control semantics survive export**. It is the Voyant answer to Palantir Foundry's security model — the single most-copied-in-spirit, least-copied-in-fact part of the platform.

This RFP covers Palantir benchmark functions **49–55**:

| # | Function (scoped) | Palantir reference |
|---|---|---|
| 49 | Hard multi-tenancy (organizations/spaces) + controlled cross-org sharing | Foundry organizations & spaces |
| 50 | **Mandatory markings that propagate through derivation** (downstream inherits PII etc.; removable only after approved transformation) — the flagship | Markings / security tagging with propagation |
| 51 | Classification-based access controls (CBAC): clearance levels on columns/properties | Classification-based access controls |
| 52 | Row/column/cell-level security policies at the **object** layer (object + property security policies; failing property policy ⇒ null) | Row/column/object-level security |
| 53 | Discretionary RBAC on every resource (Owner/Editor/Viewer/Discoverer) | Discretionary access control per resource |
| 54 | Scoped sessions, encryption at rest/transit, comprehensive audit logging | Session security, encryption, audit |
| 55 | Access-control propagation semantics enforced through exports (granular filters paired with propagating markings — Palantir's own rule) | Export security semantics |

**Dependencies (named):** FATES (RFP-07 — propagation rides lineage edges; marking facets on events), PYTHIA (RFP-09 — the LLM-context gate consumes AEGIS policy for model-visible data), MNEMOSYNE (RFP-06 — marking-aware versioning: markings recorded with dataset versions so historical reads are correctly filtered), CHRONOS (RFP-03 — declassification jobs run under the governed execution path).

---

## 2. Module Charter

### 2.1 Mission

Make security a property of the **data**, not of the query: mandatory markings attach to data and travel with every derivation; one policy decision service answers identically at every enforcement gate (SQL, API serialization, model context, export); every denial and every declassification is auditable; and tenancy is hard, not cosmetic.

### 2.2 Codename rationale — the Voyant sight/oracle naming strategy

The **aegis** is the shield of Zeus — authority and protection carried by the bearer. Where FATES records the thread and PYTHIA speaks, AEGIS is what makes the platform safe to let agents speak at all: every oracle needs a shield before it can be trusted with prophecy.

### 2.3 Boundaries

**In scope:** marking model and propagation engine; CBAC and clearance; row/column/cell/object/property security policies and enforcement; per-resource RBAC and cross-org sharing; scoped sessions, encryption posture, audit; export-time security semantics; the policy decision interface consumed by SQL, API, LLM-context and export gates.

**Out of scope (see §9):** identity **provider** operation (Keycloak remains the IdP; AEGIS consumes its tokens), network security/deployment hardening profiles (Ops plane), lineage computation (FATES), agent orchestration (PYTHIA), and a general XACML/OPA policy language.

---

## 3. Palantir Benchmark — Voyant Today

Gap semantics: **Have** = functionally equivalent in the live path; **Partial** = real code, scoped capability missing or not fully wired; **Missing** = no implementation.

| # | Palantir implementation | Voyant today (file:line evidence, verified 2026-12-08) | Gap |
|---|---|---|---|
| 49 | Hard multi-tenancy: organizations and spaces as isolation + collaboration boundaries; controlled cross-org sharing | Tenant scoping is pervasive (`TenantModel`, `apps/core/models.py:61` — `tenant_id` on governance, analytics, workspace models); a workspace layer exists (`Workspace` `apps/workspaces/models.py:15`, `WorkspaceMember` :63, `WorkspaceAsset` :113). No Organization/Space hierarchy, no cross-tenant sharing protocol — cross-tenant access is deny-by-tenant-id only. | Partial |
| 49 | Tenant governance: quotas/limits per organization | Real quota subsystem: `QuotaManager.check_quota` / `record_usage` (`apps/core/lib/tenant_quotas.py:246,282,335`), `ResourceType`/`QuotaTier` (:25,:36), `TenantQuota` model (`apps/governance/models.py:309`). | Have |
| 50 | **Mandatory markings propagating through derivation**; removable only via approved transformation; downstream inherits PII-class markings | Static classification tags only: `DataClassification` (`apps/governance/models.py:522`) with levels public/internal/confidential/restricted attached to table/column/object_type, plus `requires_masking`/`requires_encryption`/`retention_days` flags (:556-562). No marking lattice, no propagation through derivations, no declassification workflow. | Missing |
| 51 | CBAC: clearance levels gate access to classified columns/properties | Attribute-based engine exists (`ABACPolicy` `apps/governance/abac.py:49`, `ABACEngine.evaluate` :165, `evaluate_abac` :365) and classification levels exist (row 50), but no clearance model on principals and no classification↔clearance decision rule on properties. | Partial |
| 52 | Row/column/cell security at the object layer; failing property policy ⇒ property is null (not an error) | Real enforcement for tables: `RowSecurityPolicy` (`apps/governance/models.py:367`) + `ColumnMaskPolicy` (:451) + `SecurityPolicy` (:584) + `ColumnMask` (:649); `CellSecurityPolicy`/`CellSecurityEngine` (`apps/governance/cell_security.py:48,159`) with `evaluate_cell_access` (:182), `apply_cell_masks` (:228), SQL CASE generation (`build_cell_mask_sql` :281); Trino path injects RLS and masks (`execute_with_governance` `apps/core/lib/trino.py:219`, `_inject_rls_filters` :279, `_apply_column_masks` :411, `_inject_security_policy_filters` :516, `_apply_column_mask_defs` :564) and is being wired into `/sql/query` (`apps/sql/api.py:341-348`, M0 work in progress). Ontology **object/property** policies with fail⇒null semantics: not implemented. | Partial |
| 53 | Discretionary RBAC on every resource: Owner/Editor/Viewer/Discoverer (+ custom roles) | Role-mapped authentication (Keycloak JWT: `KeycloakAuth` `apps/core/security/auth.py:86`, `validate_token` :154, role→permission derivation `_derive_permissions` :274, `require_role` :412). A real SpiceDB client exists (`SpiceRBAC` `apps/core/lib/spicedb_rbac.py:27` — `check_permission` :47, `ensure_tenant_access` :98, `add_relationship` :126; `SpiceDBClient` `apps/core/security/policy.py:16`) but is **not in the request path** (no non-test callers). No per-resource ACL with Owner/Editor/Viewer/Discoverer semantics on all resources. | Partial |
| 54 | Scoped sessions, encryption at rest/transit, comprehensive audit logging | Audit is real: `AuditLog` (`apps/core/models.py:108`) rows written by `GovernancePolicyMiddleware` (`apps/governance/middleware.py:264`, `_log_audit_event` :93; registered `voyant_project/settings.py:171`). Encryption is deployment-level only (no application-managed key posture); sessions are bearer-JWT validation, no scoped-session model (lifetimes, scope narrowing, step-up). | Partial |
| 55 | Export propagation: granular filters **paired with propagating markings** — an export cannot strip security semantics | Nothing. Data exports (artifacts, SQL results, SDK reads) carry no marking metadata and no export-time policy check beyond the read-time checks that produced the rows. | Missing |

**Totals: Have 1 · Partial 5 · Missing 2.**

---

## 4. Functional Requirements

Priority: **P0** = release blocker; **P1** = required in delivery window; **P2** = desirable. Each FR carries testable acceptance criteria (AC) exercised by §8.

### 4.1 Markings and propagation (function 50) — the flagship

**RFP-08-FR-001 — Marking lattice and mandatory marking model (P0).** AEGIS shall define a marking lattice: hierarchical levels (e.g. `UNCLASSIFIED < CONFIDENTIAL < SECRET`) and compartments (e.g. `EU-PERSONAL`, `PII`) with a partial order and a join (least-upper-bound) operator. Markings SHALL be attachable to datasets, tables, columns, object types, object instances, properties, action types, and agent sessions. Attaching markings is **mandatory** where classification data exists: unmarked classified data is a policy violation detectable by audit.
*AC:* Given the lattice definition, the join of `{CONFIDENTIAL, EU-PERSONAL}` with `{SECRET}` is `{SECRET, EU-PERSONAL}`; attach/query APIs round-trip markings for every listed entity type; an audit query lists entities with classification data but no marking (violation report).

**RFP-08-FR-002 — Propagation through derivation (P0).** Every derived artifact SHALL inherit the join of the markings of its inputs **by default and fail-closed**: where inputs are undeclared, the derived artifact inherits the most restrictive marking in scope. Propagation SHALL run over FATES lineage edges (RFP-07-FR-006 marking facets) so it is provable, not assumed: the computed marking of a node equals the lattice join of its transitive inputs' markings minus any **approved declassification** (FR-003).
*AC:*
- AC1: In a chain `A(PII) → B → C` with no declassification, B and C compute to include `PII` (3-hop test).
- AC2: A derivation with one deliberately undeclared input does **not** lower the marking (fail-closed).
- AC3: A fuzzed derivation graph (100 random DAGs) matches a reference implementation of the lattice join on every node.
- AC4: Propagation results are recorded in lineage events' marking facets, so any computed marking is re-derivable from the graph (provable, not assumed).

**RFP-08-FR-003 — Declassification only via approved transformation (P0).** Markings SHALL be removable only through an explicit declassification rule: privileged role, recorded reason, audited, and attached to a **named transformation** that justifies the downgrade (e.g. k-anonymization, aggregation threshold). Every declassification SHALL produce an immutable audit record with actor, rule, reason, before/after markings, and lineage correlation ID.
*AC:*
- AC1: A downgrade attempt without the privileged role fails with 403 and an audit row.
- AC2: A compliant declassification lowers exactly the named marking on exactly the named artifact; its audit record is retrievable and tamper-evident (hash-chained).
- AC3: Downstream nodes inherit the declassified value **only** from the declassified point onward — upstream history keeps the original markings.
- AC4: Declassification without a reason or named transformation is rejected (reason_required semantics of the declarative policy schema).

### 4.2 Classification-based access control (function 51)

**RFP-08-FR-004 — Clearance model and CBAC decision (P1).** Principals SHALL carry clearance levels and compartment approvals. Access to a marked column/property requires clearance ≥ marking (levels) and membership in all attached compartments. CBAC SHALL compose with (not replace) RBAC and ABAC: the decision service returns one verdict from the policy interface (FR-009).
*AC:* A clearance matrix test (≥16 principal×resource combinations) produces expected allow/deny exactly; a compartment-marked property is invisible (not merely masked) to a principal holding level clearance but not the compartment.

### 4.3 Row/column/cell/object security (function 52)

**RFP-08-FR-005 — Complete the SQL gate (P0).** RLS filter injection and column masking SHALL be live on every SQL read path (Trino and DuckDB), using the existing engines (`apps/core/lib/trino.py:219-623`, `apps/governance/cell_security.py`); the `/sql/query` wiring begun in M0 SHALL be completed and covered by the conformance suite (FR-010).
*AC:* For a fixture table with a row policy and a column mask, `SELECT *` via REST `/sql/query`, via the MCP `voyant.sql` tool, and via the direct client returns identical filtered/masked content; policy removal takes effect within one decision-cache TTL.

**RFP-08-FR-006 — Object and property security policies with fail⇒null (P0).** AEGIS SHALL define object-level and property-level security policies on ontology types/instances. When a property policy denies or errors, the property SHALL serialize as `null` (with an optional `policy_redacted` flag in the API envelope) — never as an error leaking existence, never as raw data. Object-level denial removes the object from results.
*AC:* A denied property serializes as `null` in REST and GraphQL and in generated SDK types; a denied object yields 404-equivalent invisibility in list results; error-injection into the policy engine yields fail-closed nulls (not 500s, not data).

### 4.4 Discretionary RBAC (function 53)

**RFP-08-FR-007 — Per-resource roles Owner/Editor/Viewer/Discoverer (P1).** Every governed resource (dataset, ontology type/instance, action type, app, agent capsule, eval suite, lineage view) SHALL carry a discretionary ACL with at least `Owner` (grant + delete), `Editor` (write), `Viewer` (read), `Discoverer` (existence + metadata only). ACLs SHALL be checkable at request-path latency and SHALL survive principal/role changes deterministically.
*AC:* For each of the 4 roles × ≥6 resource types, an API matrix proves exactly the documented capabilities (Discoverer never sees row/property content); ACL grant/revoke takes effect within 500 ms; the relationship store is reachable from the request path (today's SpiceDB client at `apps/core/lib/spicedb_rbac.py` is wired behind the policy interface or replaced per §6).

**RFP-08-FR-008 — Cross-organization sharing (P1).** Tenants SHALL be able to share named resources with other organizations under explicit grants (share-with-role mapping, expiry, revocation), audited, and markings-aware: a share cannot raise the recipient's effective clearance — shared marked data is filtered to the recipient's clearance at read time.
*AC:* A shared dataset between tenants A and B: B reads only what B's clearance permits (row and column level); revocation is immediate (≤ 1 decision TTL) and B's prior access is fully auditable; share grants appear in the resource's access report.

### 4.5 One policy engine, every gate (functions 52/55 and PYTHIA integration)

**RFP-08-FR-009 — Policy decision interface (P0).** AEGIS SHALL expose a single policy decision interface (check: principal × resource × action × context → allow/deny + obligations such as mask/redact) consumed by all enforcement gates: SQL (FR-005), API serialization (FR-006), model context (PYTHIA RFP-09-FR-006), export (FR-012). One policy definition SHALL compile to all gates with **zero drift**.
*AC:* A single policy suite (≥30 cases) passes against all four gate adapters unmodified; mutating the policy changes behavior at all gates within one TTL; gate adapters cannot bypass the interface (import-graph test).

**RFP-08-FR-010 — Conformance suite as CI gate (P0).** The cross-gate conformance suite SHALL be a CI job; any divergence between gates fails the build.
*AC:* Deliberately breaking one gate adapter turns the CI job red with the failing case named.

### 4.6 Sessions, encryption, audit (function 54)

**RFP-08-FR-011 — Scoped sessions and encryption posture (P1).** AEGIS SHALL define scoped sessions: explicit scopes, bounded lifetime, refresh rotation, step-up authentication for declassification and cross-org sharing actions, and session revocation. Encryption: TLS 1.2+ in transit (TLS 1.3 preferred), AES-256 at rest for datastores holding marked data, and key-handling posture documented and testable (envelope keys, rotation).
*AC:* An expired/revoked scoped token cannot act (including via long-lived WebSocket/MCP sessions, which re-validate at TTL); step-up is required for FR-003/FR-008 mutations; an automated config test asserts the deployment profile enables at-rest encryption for marked-data stores.

**RFP-08-FR-012 — Export propagation semantics (P1).** Every export path (artifact download, CSV/Parquet, SQL result download, SDK bulk read, lineage/JSON-LD export) SHALL enforce the Palantir rule: **granular filters are paired with propagating markings**. Exports carry the join marking of exported rows/columns as metadata; rows are filtered to the requester's clearance; an export can never launder markings away.
*AC:* Exporting a mixed-marking result set produces only cleared rows and embeds the computed marking set in the export envelope (sidecar JSON + Parquet key-value metadata); an export of a declassified transform's output carries the declassified markings, and the audit record links export → declassification rule (FR-003); attempting to strip the sidecar metadata is detectable (signed manifest).

**RFP-08-FR-013 — Comprehensive audit (P1).** AEGIS SHALL audit every access decision that denies, every marking change, every declassification, every share grant/revoke, every export, and every privileged session event — actor, tenant, marking context, decision inputs, and correlation IDs (FATES run ID, PYTHIA session ID). Audit records SHALL be append-only and exportable.
*AC:* An automated scenario produces the expected audit rows for each event class; audit rows cannot be updated/deleted through any API (DB permissions + append-only table tests); correlation IDs resolve to the originating lineage run and agent session.

### 4.7 Tenancy (function 49)

**RFP-08-FR-014 — Organizations and spaces (P1).** AEGIS SHALL formalize the tenant hierarchy: Organization (billing/identity boundary) → Spaces (collaboration boundaries within an organization) with membership, per-space ACL defaults, and space-scoped discovery (FR-007 Discoverer semantics). Existing workspaces (`apps/workspaces/models.py`) SHALL map onto Spaces without data migration loss.
*AC:* A 2-org × 3-space fixture proves isolation in both directions; space membership changes propagate to discovery and ACL defaults within 500 ms; quotas (existing `QuotaManager`) apply per organization and per space.

### 4.8 Requirements summary

| FR | Title | Priority | Depends on |
|---|---|---|---|
| RFP-08-FR-001 | Marking lattice + mandatory marking model | P0 | — |
| RFP-08-FR-002 | Propagation through derivation (fail-closed) | P0 | FR-001, FATES FR-006 |
| RFP-08-FR-003 | Declassification via approved transformation | P0 | FR-002 |
| RFP-08-FR-004 | Clearance model + CBAC decision | P1 | FR-001, FR-009 |
| RFP-08-FR-005 | Complete SQL gate (RLS + masking live) | P0 | existing trino/cell-security code |
| RFP-08-FR-006 | Object/property policies, fail⇒null | P0 | FR-009 |
| RFP-08-FR-007 | Per-resource RBAC (Owner/Editor/Viewer/Discoverer) | P1 | FR-009, E-08-1 backend |
| RFP-08-FR-008 | Cross-organization sharing | P1 | FR-007 |
| RFP-08-FR-009 | Policy decision interface (one engine, every gate) | P0 | FR-001 |
| RFP-08-FR-010 | Cross-gate conformance suite as CI gate | P0 | FR-009 |
| RFP-08-FR-011 | Scoped sessions + encryption posture | P1 | IdP claims (NFR-008) |
| RFP-08-FR-012 | Export propagation semantics | P1 | FR-002, FR-003 |
| RFP-08-FR-013 | Comprehensive audit | P1 | FR-003…FR-012 |
| RFP-08-FR-014 | Organizations and spaces | P1 | FR-007 |

---

## 5. Non-Functional Requirements (ISO/IEC 25010)

| Ref | Quality characteristic (25010) | Requirement | Concrete target |
|---|---|---|---|
| RFP-08-NFR-001 | Performance efficiency | Policy decision latency | ≤ 10 ms p95 for cached decisions, ≤ 50 ms p99 uncached, at 1k decisions/s per node |
| RFP-08-NFR-002 | Security | Fail-closed everywhere | Policy engine error, cache miss with unknown policy, or undeclared input ⇒ deny/null; zero allow-by-error paths (proven by error-injection suite) |
| RFP-08-NFR-003 | Security | Marking integrity | No code path lowers a marking without an approved declassification record (import-graph + mutation tests) |
| RFP-08-NFR-004 | Reliability | Audit durability | Audit writes are transactional with the decision they record (or compensated within 1 s); 0 tolerated audit loss in crash tests |
| RFP-08-NFR-005 | Reliability | Session revocation | Revocation effective ≤ 5 s including open MCP/WebSocket sessions |
| RFP-08-NFR-006 | Functional suitability | Gate coverage | 4 enforcement gates (SQL, API, LLM-context, export) pass one conformance suite |
| RFP-08-NFR-007 | Maintainability | Single source of policy | Policy definitions live in one store/service; gate adapters contain no policy logic (measured by code inspection test) |
| RFP-08-NFR-008 | Portability | IdP independence | Only standard OIDC/JWT claims are required from Keycloak; a second OIDC IdP passes the auth conformance suite |
| RFP-08-NFR-009 | Compatibility | Existing enforcement preserved | `GovernancePolicyMiddleware`, cell security, and RLS behaviors remain byte-compatible through migration (golden tests) |
| RFP-08-NFR-010 | Usability | Access transparency | Every denied property/row is attributable: `GET /access-report?resource=` returns the deciding policy and rule within 2 s |

---

## 6. Technology Selection (ASF-first) & Exceptions

| Concern | Selection | Governance / status (verified 2026-12-08) | Rationale |
|---|---|---|---|
| Policy engine (tag/classification-based policies, row-level filter, column masking policies) | **Apache Ranger** | ASF top-level; active (projects.apache.org: Active) | ASF-standard centralized policy engine with tag-based (≈CBAC) and row/column policy types matching FR-004/FR-005 semantics; audit sink; pluggable per-service. New build: no Ranger client exists in the repo today (the removed client stays removed; this is a clean integration). |
| Session/authz primitives | **Apache Shiro** | ASF top-level; active (3.0.x security releases 2026) | ASF-standard session management, authentication, authorization, crypto primitives. Scope of use: the JVM components in the AEGIS profile (Ranger policy admin, optional Atlas mirror) and the normative semantics for scoped sessions (FR-011); the Python enforcement points implement the same semantics natively (Shiro is JVM-only). |
| Markings propagation engine | Custom (`apps/governance/markings/`) | Voyant Apache-2.0 core | The differentiator (FR-002/FR-003). No ASF project implements propagation-through-derivation over a computed lineage graph. |
| Policy decision interface + gate adapters | Custom | Voyant Apache-2.0 core | Voyant-specific composition of the above; the conformance suite (FR-010) is the guarantee. |
| ReBAC per-resource ACL (Owner/Editor/Viewer/Discoverer) | **Exception E-08-1**: OpenFGA (preferred) / SpiceDB adapter | OpenFGA: **CNCF Incubating** (since 2025-10-28) — non-ASF; SpiceDB: AuthZed-led, Apache-2.0, **not foundation-governed** (correcting an earlier "CNCF" characterization) | See E-08-1. |

### Exceptions — why no ASF option qualifies

**E-08-1 — ReBAC/Zanzibar engine (OpenFGA or SpiceDB).** Per-resource discretionary ACL at request-path latency with relationship tuples (user→role→resource, nested groups, expiry) is the Zanzibar model. The ASF option was **Apache Sentry — retired to the Apache Attic** (verified 2026-12-08: sentry.apache.org states "This project has retired"; retirement announced on the ASF list due to inactivity). No active ASF project provides relationship-based authorization: Apache Ranger is policy/tag-based (coarse and medium-grained, higher latency, no tuple model) and Apache Shiro is an in-process framework, not a relationship store. Between the two foundation-adjacent Zanzibar implementations, **OpenFGA is preferred** (CNCF Incubating = neutral governance, funded maintenance, vendor exit survivable) and SpiceDB remains supported via the adapter the repo already sketches (`apps/core/lib/spicedb_rbac.py` is a real client — reusing it is faster than any ASF option, and the adapter keeps both backends swappable). Justification standard met: "faster/better than any ASF option" — because **no ASF option exists** in this category.

**E-08-2 — Keycloak (CNCF-adjacent, Red Hat-led) for identity.** Already in production use (`apps/core/security/auth.py`). No ASF project provides a full OIDC IdP (Apache Syncope is identity management, not an OIDC provider at Keycloak's maturity); kept, and abstracted behind NFR-008 so it is swappable.

**Deliberate non-selection:** a full XACML engine or OPA policy language in v1 (aligning with the master plan §3.5: declarative policy schema first; OPA bridge is a possible M6 community item). XACML implementations in the ASF ecosystem are dormant; scoping to the declarative schema is the honest engineering call.

---

## 7. Deliverables & Milestones

Estimates in engineer-weeks (ew). Dependencies named.

| Deliverable | Content | Deps | ew | Milestone |
|---|---|---|---|---|
| D-08.1 | Marking lattice + entity attachment model + violation audit (FR-001) | — | 8 | M1 |
| D-08.2 | Propagation engine over FATES lineage edges + fail-closed default + reference impl + fuzz suite (FR-002) | D-08.1; **FATES RFP-07** marking facets (D-07.4) | 12 | M1 |
| D-08.3 | Declassification rules + approved-transformation workflow + tamper-evident audit (FR-003) | D-08.2 | 8 | M1 |
| D-08.4 | Policy decision interface + SQL/API gate completion + conformance suite CI gate (FR-005, FR-009, FR-010) | existing RLS/cell-security code | 12 | M1 |
| D-08.5 | CBAC clearance model + decision composition (FR-004) | D-08.1, D-08.4 | 6 | M1 |
| D-08.6 | Object/property policies with fail⇒null serialization (FR-006) | D-08.4 | 8 | M1 |
| D-08.7 | ReBAC ACL: OpenFGA/SpiceDB adapter + per-resource roles + request-path wiring (FR-007) | D-08.4; E-08-1 backend | 10 | M2 |
| D-08.8 | Organizations/spaces model + cross-org sharing (FR-008, FR-014) | D-08.7 | 12 | M2 |
| D-08.9 | Scoped sessions + encryption posture + step-up (FR-011) | Shiro-derived semantics | 8 | M2 |
| D-08.10 | Export propagation: marking envelopes, filtered exports, signed manifests (FR-012) | D-08.2, D-08.3 | 8 | M2 |
| D-08.11 | Comprehensive audit completion + access reports (FR-013) | D-08.3–D-08.10 | 6 | M2 |
| — | Adversarial suite, docs, contingency (~15%) | all | 12 | M1–M2 |

**Total: ≈ 110 engineer-weeks** (M1 ≈ 54 ew — the master plan budgets M1.e 12 + M1.f 12 for marking lattice/propagation and three-gate enforcement; AEGIS's M1 share exceeds that because object-property policies (D-08.6) and the marking model (D-08.1) are additional scoped work; M2 ≈ 56 ew). Scope-cut order if needed: D-08.8 cross-org sharing (keep single-org spaces) → D-08.9 step-up → D-08.11 access reports.

**Estimate basis:** each deliverable is sized as design + implementation + unit/integration/adversarial tests + docs for one experienced engineer; contingency ≈15% covers the highest-variance items (Ranger deployment shape — §10.2-1 — and ReBAC backend selection — §10.2-2). Estimates are labeled planning numbers, not measurements.

### 7.1 Milestone gates (exit criteria per phase)

| Gate | Exit criteria (all must hold) |
|---|---|
| M0 exit (hardening) | `/sql/query` RLS/masking wiring complete and locked by IT-08-4; `default_permission_check` stub removed from the live action path or explicitly flagged non-enforcing |
| M1 exit | FR-001…FR-006, FR-009, FR-010 accepted; propagation fuzz suite green; conformance suite red on deliberate gate drift; marking-lowering mutation tests green |
| M2 exit | FR-007, FR-008, FR-011…FR-014 accepted; ACL matrix + share timing green; export-laundering tests green; access report reconstructs who-saw-what in the system scenario |
| GA (module) | Traceability matrix (§8.6) complete; NFR-001 latency measured (not estimated); migration notes (§10.1) executed and legacy views retired |

---

## 8. Acceptance Test Plan (ISO/IEC 29119-flavored)

**Levels (29119-4):** unit → integration → system → acceptance. Security suites run in CI on every change; the conformance suite (FR-010) is a blocking gate.

### 8.1 Unit tests
Lattice join/meet properties (including idempotence and commutativity), policy matching predicates (ABAC condition operators, `apps/governance/abac.py:233-344` parity), RLS filter clause generation, cell-mask SQL generation (CASE semantics), session scope parsing, audit row schema.

### 8.2 Integration tests
- **IT-08-1 Propagation chains:** 3-hop inheritance, fail-closed undeclared inputs, fuzzed DAGs vs reference implementation (FR-002).
- **IT-08-2 Declassification lifecycle:** privileged downgrade, audit tamper-evidence, downstream-only effect (FR-003).
- **IT-08-3 Cross-gate conformance:** one policy suite × 4 gate adapters (FR-009), drift ⇒ red build (FR-010).
- **IT-08-4 SQL gate live path:** `/sql/query` and `voyant.sql` MCP tool return identical filtered/masked results (FR-005) — this test locks in the M0 wiring of `execute_with_governance` (`apps/sql/api.py:341-348`).
- **IT-08-5 ACL matrix:** 4 roles × ≥6 resource types exact-capability matrix (FR-007); share/revoke timing (FR-008).
- **IT-08-6 Export laundering:** mixed-marking export filtered + metadata envelope + manifest signature (FR-012).

### 8.3 System tests
Multi-tenant scenario (2 orgs × 3 spaces) running ingest → transform → object write → export → agent tool call, asserting: markings propagate along the FATES graph; every denial audited; access report reconstructs who could see what, when.

### 8.4 Adversarial tests
Error injection into the policy engine (expect fail-closed deny/null per NFR-002); cross-tenant IDOR attempts across REST, GraphQL, MCP, and SDK paths; marking-lowering mutation attempts without declassification records; session fixation/revocation races on WebSocket/MCP sessions (NFR-005); export metadata-stripping detection.

### 8.5 Performance tests
Policy decision latency at 1k rps (NFR-001) with cold/warm cache; RLS/mask overhead on 100M-row queries (target ≤ 15% vs unfiltered baseline); audit write throughput.

### 8.6 Traceability
FR→test matrix enforced by CI (29119-1 traceability); each P0 FR has ≥1 adversarial test (security-critical classification).

| FR | Priority | Test IDs |
|---|---|---|
| RFP-08-FR-001 | P0 | UT-lattice-*, IT-08-7 (attachment round-trip + violation report) |
| RFP-08-FR-002 | P0 | IT-08-1, ADV-08-mutation |
| RFP-08-FR-003 | P0 | IT-08-2, ADV-08-declass |
| RFP-08-FR-004 | P1 | IT-08-8 (clearance matrix, ≥16 combinations) |
| RFP-08-FR-005 | P0 | IT-08-4 |
| RFP-08-FR-006 | P0 | IT-08-9 (fail⇒null serialization), ADV-08-error-injection |
| RFP-08-FR-007 | P1 | IT-08-5 |
| RFP-08-FR-008 | P1 | IT-08-5 (share/revoke), IT-08-10 (cross-org clearance filter) |
| RFP-08-FR-009 | P0 | IT-08-3, ADV-08-bypass (import-graph) |
| RFP-08-FR-010 | P0 | CI-gate-08 (deliberate drift turns red) |
| RFP-08-FR-011 | P1 | IT-08-11 (session lifecycle + step-up), ADV-08-session |
| RFP-08-FR-012 | P1 | IT-08-6 |
| RFP-08-FR-013 | P1 | IT-08-12 (audit completeness + immutability) |
| RFP-08-FR-014 | P1 | IT-08-13 (2-org × 3-space isolation + quota application) |

---

## 9. Out of Scope (explicit)

- Identity provider operations (Keycloak configuration, IdP HA) — consumed via OIDC/JWT only.
- Network security, TLS termination, secrets management, deployment hardening (Ops plane / infra profiles).
- A general XACML/OPA policy language in v1 (see §6 deliberate non-selection).
- Lineage computation (FATES RFP-07) and dataset version storage (MNEMOSYNE RFP-06) — AEGIS consumes their interfaces.
- LLM prompt redaction algorithms themselves (PYTHIA RFP-09 implements the model-context gate; AEGIS supplies the policy it enforces).
- Compliance certifications-as-a-service (FedRAMP/ATO); GDPR DSR workflows (retention flags exist in `DataClassification`; full DSR tooling is a separate program).
- Multi-region policy replication (single-region policy store in v1).

---

## 10. Appendix

### 10.1 Interfaces

**Consumed:** FATES lineage events + marking facets (RFP-07-FR-006) for propagation; Keycloak OIDC/JWT (`apps/core/security/auth.py`); MNEMOSYNE version metadata (markings recorded per dataset version); existing enforcement primitives being folded in — `GovernancePolicyMiddleware` (`apps/governance/middleware.py`), ABAC engine (`apps/governance/abac.py`), cell security (`apps/governance/cell_security.py`), RLS/masking (`apps/core/lib/trino.py`), quotas (`apps/core/lib/tenant_quotas.py`), audit (`apps/core/models.py:108`).

**Provided:** policy decision interface (FR-009) with gate adapters (SQL, API, LLM-context, export); marking CRUD + lattice API; propagation service (computed markings by lineage node); declassification workflow; scoped-session/step-up API; access-report API (NFR-010); audit log export. **Consumers:** PYTHIA tool gateway (RFP-09-FR-006 marking allowlists for model-visible data), SQL/API/SDK layers, exports, CHRONOS declassification jobs.

**Migration notes:** (a) `default_permission_check` in `apps/ontology/action_executor.py:127-133` (stub returning True) is replaced by the policy decision interface as part of D-08.4 — until then, action execution must not be described as permission-enforcing. (b) The SpiceDB client (`apps/core/lib/spicedb_rbac.py`, `apps/core/security/policy.py`) moves behind the ReBAC adapter (D-08.7) or is retired if OpenFGA is selected — decision recorded in an ADR. (c) `DataClassification` (522) rows are migrated to the marking lattice with a compatibility view.

### 10.2 Open questions / unverifiable at publication

1. **Ranger depth (E-08 selection).** Apache Ranger is heavyweight (Java, Solr/HBase-backed admin). ADR needed: full Ranger policy store vs a thin Voyant policy store that *exports* Ranger-compatible policies for Hadoop-lineage customers. Latency targets (NFR-001) must be measured against the chosen shape before D-08.4 commits.
2. **OpenFGA vs SpiceDB default backend.** OpenFGA preferred on governance grounds (CNCF Incubating); the repo's existing real client is SpiceDB. The adapter keeps both; default must be chosen before D-08.7.
3. **Shiro's runtime role.** Apache Shiro is JVM-only; in the all-Python profile it is a semantics reference, not a dependency. If the JVM profile (Ranger admin) is cut from the default deployment, Shiro's role reduces to documented conformance semantics — flagged honestly.
4. **Palantir markings internals.** The exact Foundry marking-propagation lattice semantics (inheritance rules for intersections of compartments, declassification UX) are not publicly documented; FR-002/FR-003 are scoped from observed behavior and product documentation — **unverifiable claim flagged**. The fail-closed default is a Voyant design decision, not a documented Palantir behavior.
5. Policy decision latency targets (NFR-001) are engineering estimates pending baseline measurement in M1.

### 10.3 Naming map

| Codename | RFP | Role | Master plan section |
|---|---|---|---|
| AEGIS | RFP-08 | Security & governance | §3.5 |
| FATES | RFP-07 | Computed lineage + data health | §3.4 |
| PYTHIA | RFP-09 | Agent platform (LLM-context gate consumer) | §3.6 |
| MNEMOSYNE | RFP-06 | Marking-aware versioning | §3.3 |
| CHRONOS | RFP-03 | Orchestration (declassification jobs) | §3.3 |

### 10.4 Glossary

| Term | Meaning in this RFP |
|---|---|
| Marking | Security label (level and/or compartment) attached to data entities; mandatory where classification exists |
| Lattice | Partial order over markings with a join (least-upper-bound) used to compute derived markings |
| Propagation | Automatic inheritance of the join of input markings by derived artifacts, fail-closed on undeclared inputs |
| Declassification | The only sanctioned marking removal: privileged, reasoned, audited, tied to a named transformation |
| CBAC | Classification-based access control: clearance on the principal vs markings on the data |
| ReBAC | Relationship-based access control (Zanzibar model): per-resource relationship tuples |
| Fail⇒null | Property-policy denial/error serializes the property as null — never an error, never data |
| Obligation | Policy-decision side effect (mask, redact, annotate) returned alongside allow/deny |
| Three gates | SQL, API serialization, and LLM-context enforcement points sharing one policy suite (export is the fourth gate per FR-012) |
