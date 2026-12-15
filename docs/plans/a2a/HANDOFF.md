# A2A handoff — Voyant wave 6 (2026-12-15) — opencode-mimo

## What was built
- `apps/versioning` (M2 first slice): dataset ref catalog (FF-only branches, immutable tags/hash refs), content-hashed DuckDB snapshots, draft→released→merged manifests, pipeline runs with declared-I/O lineage. Env: `VOYANT_VERSIONING_STORE_ROOT` (fail-closed, wired in host-secrets.sh + bootstrap-env.sh).
- ODL portable export: `apps/ontology/odl/{portable_schema,export_portable,api_portable}.py` — ODL→XSD, OWL2/JSON-LD, OSI zip (sha256 manifest), REST at `/export/ontology`.
- MCP gateway: `apps/mcp/{gateway,discovery}.py` — permission-gated discovery/invocation via AEGIS (`execute:tool:<name>`), audit + lineage per call, REST at `/mcp-gateway`.
- JWT↔X-Tenant-ID binding: `apps/core/security/tenant_binding.py` — validated JWT principal authoritative; mismatch 403 / unvalidated bearer 401 / identity-less tenant claim 403 under enforcement; explicit dev-only opt-out.

## State
- Full suite: 3,308 collected — 3,281 passed, 4 failed (perf load tests, need live API server), 23 skipped. All gates green (ruff, 650, doc truth, doc counts).
- Commits: 6b862f9, 45a389e, 8ee2123, f23965e on `main` (this ledger entry is the final commit).

## Next steps (sequenced backlog)
1. Data-plane RLS/header trust on v1 `/scrape/*` + `template_api` (api_core already bound).
2. Lineage emitter call-sites in `apps/worker` + `apps/ontology/services.py`.
3. Pipeline execution DAGs (P6) + Workshop write-back (P7); evals→lineage wiring.

## Files changed/created
See `git show --stat 8ee2123 45a389e 6b862f9 f23965e` — nothing outside the claimed paths.

## Blockers
None.

<!-- ACK: pending -->
