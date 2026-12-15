# Voyant v4.0 — Specifications (Historical Set)

**Directory:** `docs/specifications/v4.0/`
**Status:** Historical / partially superseded — the living requirements source is `docs/specifications/v4.1/VOYANT-FUNCTIONAL-REQUIREMENTS-SPEC.md`
**Last Updated:** 2026-12-08 (documentation truth pass after the 2026-12-08 code audit)

---

## Standing Truth Statement

This directory is the **old v4.0 SRS set**. It predates the 2026-12-08 code
audit and hard cleanup. Where its status/progress claims conflicted with the
code, they have been corrected or the document has been deleted. The honest
functional-requirements accounting lives in v4.1:

- **74 functional capabilities: 11 Implemented / 40 Partial / 23 Missing**
  (see `docs/specifications/v4.1/VOYANT-FUNCTIONAL-REQUIREMENTS-SPEC.md`;
  reproduce the tally with `grep -cE '^\*\*Status: (Implemented|Partial|Missing) · Priority'`
  against that file's 74 `#### VOY-F-` parent sections).
- Verified system facts (2026-12-15, reproducible via
  `python3 scripts/verification/verify_doc_counts.py`): 476 REST route
  declarations, 80 MCP tools,
  14 ontology data models (+2 enums), 26 dashboard views, Python/TypeScript/Go
  SDKs (no Java SDK), Click CLI (26 leaf commands in 7 subcommand groups +
  root; reproduce: `grep -rhoE '@[a-z_]+\.command\(' cli/ | wc -l`).
- Tests are **not** all passing: the full run of 2026-12-15 against the Docker
  stack measured 3,308 collected — 3,281 passed, 4 failed, 23 skipped (the 4
  failures are load tests that require a live API server; all database
  traffic runs over `sslmode=verify-full` against the internal CA and Kafka
  runs mTLS; 46% coverage measured on the 2026-12-09 run with
  `python3 -m pytest --cov=apps`; run-state is environment-sensitive — cite
  the CI report for current status).

---

## Documents in This Directory

| File | Document ID | ISO Standard | Purpose | Status |
|------|-------------|-------------|---------|--------|
| `VOYANT-MOD-ADMIN-V4.0.md` | VOY-SPEC-ADMIN-v4.0 | ISO/IEC/IEEE 29148:2018 | Admin module specification | Active (corrected) |
| `VOYANT-MOD-AGENT-V4.0.md` | VOYANT-MOD-AGENT-4.0.0 | ISO/IEC/IEEE 29148:2018 | Agent & Intent Engine specification | Active (corrected) |
| `VOYANT-MOD-ANALYZE-V4.0.md` | VOYANT-ISO-ANALYZE-4.0.0 | ISO/IEC/IEEE 29148:2018 | SQL Console functional specification | Active (corrected) |
| `VOYANT-MOD-API-V4.0.md` | VOY-SPEC-API-v4.0 | ISO/IEC/IEEE 29148:2018 | API, SDKs and CLI specification | Active (corrected) |
| `VOYANT-MOD-CATALOG-V4.0.md` | VOYANT-ISO-CATALOG-4.0.0 | ISO/IEC/IEEE 29148:2018 | Ontology Catalog specification | Active (corrected) |
| `VOYANT-MOD-ML-V4.0.md` | VOYANT-MOD-ML-4.0.0 | ISO/IEC/IEEE 29148:2018 | ML platform specification (drift detection removed) | Active (corrected) |
| `VOYANT-MOD-SCRAPE-V4.0.md` | VOYANT-MOD-SCRAPE-4.0.0 | ISO/IEC/IEEE 29148:2018 | Scraper (OCTOPUS) specification | Active (corrected) |
| `VOYANT-MOD-SHIELD-V4.0.md` | VOY-SPEC-SHIELD-v4.0 | ISO/IEC/IEEE 29148:2018 | Governance Shield specification | Active (corrected) |
| `VOYANT-MOD-UIUX-V4.0.md` | VOYANT-UIUX-4.0.0 | Internal | UI/UX design document | Active (corrected) |
| `VOYANT-MOD-WORKSPACE-V4.0.md` | VOY-SPEC-WORKSPACE-v4.0 | ISO/IEC/IEEE 29148:2018 | Workspace/notifications/approvals specification | Active (corrected) |
| `VOYANT-GRAPH-DESIGN-V1.0.md` | VOYANT-SRS-GRAPH-DESIGNER-4.0.0 | ISO/IEC/IEEE 29148:2018 | Ontology Graph Designer SRS (design target) | Draft |
| `VOYANT-OVS-1.0.md` | VOYANT-ONTOLOGY-VIEWER-SPEC-1.0 | ISO/IEC 29148 · 25010 · 42010 | Ontology Viewer & Designer spec (design target) | Draft |
| `VOYANT-SOC2-V4.0.md` | VOYANT-SOC2-4.0.0 | SOC 2 TSC | SOC 2 Type II readiness gap assessment | Draft (corrected) |
| `VOYANT-STP-V4.0.md` | VOYANT-STP-4.0.0 | ISO/IEC/IEEE 29119-1:2013 | Software test plan (case catalog) | Draft (corrected) |

## Deleted on 2026-12-08 (Fundamentally Obsolete or Incorrect)

| Former File | Reason |
|-------------|--------|
| `VOYANT-SRS-V4.0.md` | Old SRS with false completion claims ("83% implemented", "96% ISO detailed") and false measured-state tables; superseded by the v4.1 FR spec. |
| `VOYANT-COMPETITIVE-V4.0.md` | 4,200-line feature matrix asserting "HAS = Fully implemented" for capabilities that are partial or deleted (CAPTCHA, drift detection, connectors, etc.). |
| `VOYANT-SAD-V4.0.md` | Aspirational 9-layer architecture (APISIX, Ranger, Atlas, Flink, SkyWalking) that was never built; superseded by `docs/architecture/ARCHITECTURE_OVERVIEW.md`. |
| `VOYANT-SCRAPER-SRS-V4.0.md` | Normative CAPTCHA-solving requirements for the CAPTCHA stack deleted in the 2026-12-08 cleanup; superseded by `VOYANT-MOD-SCRAPE-V4.0.md`. |
| `VOYANT-MOD-CONNECT-V4.0.md` | Pipeline **execution** spec (run/schedule DAGs) for the execution engine deleted in the 2026-12-08 cleanup; pipeline execution is a planned gap. Authoring/validate/transforms remain. |
| `VOYANT-MERGE-SPEC-V4.0.md` | Stale MIMO-requirement merge plan with "Done — Already works" verdicts that predate the cleanup; requirement traceability now lives in the v4.1 FR spec. |

## Normative References

- **Requirements (living):** `docs/specifications/v4.1/VOYANT-FUNCTIONAL-REQUIREMENTS-SPEC.md`
- **Architecture (as built):** `docs/architecture/ARCHITECTURE_OVERVIEW.md`
- **Execution rules:** `RULES.md` (repo root) — no aspirational claims; docs must match the code.
