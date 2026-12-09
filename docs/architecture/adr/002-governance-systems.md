# ADR 002: Governance Systems Consolidation — Keycloak + SpiceDB, Ranger/Atlas Deferred

- **Status:** Accepted
- **Date:** 2026-09-08
- **Context:** VOYANT-SAD-4.0.0 §9 prescribes a six-system governance/security chain: APISIX → Keycloak → SpiceDB → Ranger → Atlas → Vault, plus DataHub for metadata. The v4.0 codebase audit found: Keycloak JWT and SpiceDB ReBAC fully implemented (`apps/core/security/`, `apps/core/lib/spicedb_rbac.py`); Vault wired via `apps/core/config.py`; an optional DataHub GMS metadata client present (`apps/governance/lib/datahub.py`); **Ranger and Atlas clients were stubs and were removed entirely in the 2026-12-08 cleanup**; APISIX is not deployed in either compose stack. SRS requirements GOV-F-003 (row-level security) and GOV-F-004 (column masking) have since been implemented in the SQL query path (wired into `/sql/query`).
- **Forces:** A 4.5-person team cannot operate 24–30 infrastructure services; every additional governance system is an upgrade/backup/security surface. Ranger's policy model overlaps with SpiceDB (app ReBAC) and with query-time enforcement in the Trino client (data RBAC). Atlas lineage overlaps with the optional DataHub GMS client already present in the codebase.

## Decision

1. **Authentication/authorization stack is Keycloak (JWT) + SpiceDB (ReBAC) + Vault (secrets).** This is the complete, normative chain for V4.0.0.
2. **Row-level security and column masking are implemented in the Trino query path** (`apps/core/lib/trino.py` + `apps/governance`), where SQL actually flows — not via Apache Ranger. Ranger is deferred to integrate-on-demand for deployments that mandate it.
3. **Atlas is deferred and its stub client has been removed (2026-12-08).** An optional DataHub GMS metadata client remains for external metadata lookups; governance enforcement itself is Voyant-native (audit, RLS, column masking).
4. **APISIX is deferred.** nginx (dashboard) plus Django middleware (rate limiting, TLS termination at the edge) suffice until multi-tenant gateway metering/billing is required.
5. Re-entering any deferred system requires a new ADR with an operational-cost justification.

## Alternatives Considered

- **Full SAD stack (Ranger + Atlas + APISIX):** rejected — ~5 extra stateful services, duplicate policy planes (Ranger vs SpiceDB vs middleware), no requirement that only they satisfy.
- **Ranger-only for data RBAC:** rejected — policy evaluation outside the query path adds latency and an operationally heavy Java service; query-time enforcement in the Trino client already has the full SQL parse context (existing `_validate_sql` pipeline).

## Consequences

- **Positive:** Governance requirements (GOV-F-003/004, RLS + column masking) delivered in the SQL query path with zero new infrastructure; one policy plane for app authz (SpiceDB), one for data authz (query path); smaller deploy footprint (~28 services); clearer audit story for SOC 2.
- **Negative:** Enterprises standardized on Ranger/Atlas must integrate later (documented as V4.1+ roadmap); query-path enforcement must be kept bypass-proof — any new query path (e.g. Spark SQL direct) must route through the same policy layer.
- **Follow-ups (completed):** RLS/column masking implemented in the query path; the Atlas stub client was removed in the 2026-12-08 cleanup.
