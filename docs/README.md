# Voyant v4.0.0 — Documentation Index

**Document ID:** VOYANT-DOCS-INDEX-4.0.0
**Version:** 6.1.0
**Date:** 2026-12-05
**Status:** Active
**Compliance:** ISO/IEC/IEEE 29148:2018 · ISO/IEC/IEEE 42010:2011 · ISO 9001:2015

---

## How This Index Works

**Rules:**
1. `VOYANT-UDP-V4.0.md` is THE plan. All other plan documents are archived.
2. Module docs (`VOYANT-MOD-*.md`) are the single authoritative reference per module — requirements + design combined.
3. Normative specs (SRS, SAD, STP) define cross-cutting requirements.
4. Any agent reads the Unified Plan first. Module docs second. Specs third. Archive never.
5. All documents follow ISO/IEC/IEEE naming: `VOYANT-{TYPE}-{SCOPE}-{VERSION}.md`

---

## 1. START HERE — Entry Points & Active Plan

**Read in this order (any agent resuming the project):**

| Order | Document | File | Purpose |
|-------|----------|------|---------|
| 1 | **RULES.md** | [RULES.md](../RULES.md) | AUTHORITATIVE coding rules (non-negotiable) |
| 2 | **Flightbook (run-book)** | [FLIGHTBOOK.md](operations/FLIGHTBOOK.md) | Gates M0–M6, QC cadence, agent roster, live status + handoff |
| 3 | **v5 Master Plan** | [2026-12-08-VOYANT-V5-OPEN-PALANTIR-MASTER-PLAN.md](plans/2026-12-08-VOYANT-V5-OPEN-PALANTIR-MASTER-PLAN.md) | WHAT to build (roadmap, 4 missing subsystems) |
| 3b | **Implementation Plan (M0–M7)** | [2026-12-16-IMPLEMENTATION-PLAN.md](plans/2026-12-16-IMPLEMENTATION-PLAN.md) | Build order, 16 packages, vertical slices (RFP delivery annex) |
| 4 | **Engineering stack** | [12-ENGINEERING-STACK.md](design/12-ENGINEERING-STACK.md) | HOW to code it — full programming stack, module boundaries, features-in-code registry |
| 5 | **Work log** | [a2a/LEDGER.md](plans/a2a/LEDGER.md) | What's done (append-only) |

**Active plan (single source of truth):** the **v5 Master Plan** above (M0–M6).

> Note: [VOYANT_V4_UNIFIED_PLAN.md](VOYANT_V4_UNIFIED_PLAN.md) is **SUPERSEDED**
> (historical v4 checklist) — see its banner.

---

## 2. NORMATIVE SPECIFICATIONS (ISO — WHAT to build)

| Document ID | File | ISO Standard | Lines |
|-------------|------|-------------|-------|
| VOYANT-SRS-V4.0 | [VOYANT-SRS-V4.0.md](specifications/v4.0/VOYANT-SRS-V4.0.md) | ISO/IEC/IEEE 29148:2018 | ~460 |
| VOYANT-SCRAPER-SRS-V4.0 | [VOYANT-SCRAPER-SRS-V4.0.md](specifications/v4.0/VOYANT-SCRAPER-SRS-V4.0.md) | ISO/IEC/IEEE 29148:2018 | 500 |
| VOYANT-SAD-V4.0 | [VOYANT-SAD-V4.0.md](specifications/v4.0/VOYANT-SAD-V4.0.md) | ISO/IEC/IEEE 42010:2011 | 271 |
| VOYANT-STP-V4.0 | [VOYANT-STP-V4.0.md](specifications/v4.0/VOYANT-STP-V4.0.md) | ISO/IEC/IEEE 29119-1:2013 | 252 |
| VOYANT-OVS-1.0 | [VOYANT-OVS-1.0.md](specifications/v4.0/VOYANT-OVS-1.0.md) | ISO/IEC 29148 · 25010 · 42010 | 597 |
| VOYANT-MERGE-SPEC-V4.0 | [VOYANT-MERGE-SPEC-V4.0.md](specifications/v4.0/VOYANT-MERGE-SPEC-V4.0.md) | Internal | ~470 |
| VOYANT-SOC2-V4.0 | [VOYANT-SOC2-V4.0.md](specifications/v4.0/VOYANT-SOC2-V4.0.md) | Internal | — |
| VOYANT-GRAPH-DESIGN-V1.0 | [VOYANT-GRAPH-DESIGN-V1.0.md](specifications/v4.0/VOYANT-GRAPH-DESIGN-V1.0.md) | Internal | — |

---

## 3. MODULE SPECIFICATIONS (Single Source Per Module)

Each module has ONE authoritative doc containing ISO requirements + detailed design.

| # | Module | Document ID | File | Lines | Content |
|---|--------|-------------|------|-------|---------|
| M3 | Voyant Catalog | VOYANT-MOD-CATALOG-V4.0 | [VOYANT-MOD-CATALOG-V4.0.md](specifications/v4.0/VOYANT-MOD-CATALOG-V4.0.md) | 2,787 | 43 FRs, 12 models, query engine, time travel, PII, quality |
| M5 | Voyant Analyze | VOYANT-MOD-ANALYZE-V4.0 | [VOYANT-MOD-ANALYZE-V4.0.md](specifications/v4.0/VOYANT-MOD-ANALYZE-V4.0.md) | 2,146 | SQL Console, Trino, Milvus, Iceberg, Kafka |
| M6 | Voyant ML | VOYANT-MOD-ML-V4.0 | [VOYANT-MOD-ML-V4.0.md](specifications/v4.0/VOYANT-MOD-ML-V4.0.md) | 2,652 | MLflow compat, model serving, agents |
| M7 | Voyant Agent | VOYANT-MOD-AGENT-V4.0 | [VOYANT-MOD-AGENT-V4.0.md](specifications/v4.0/VOYANT-MOD-AGENT-V4.0.md) | 2,426 | Intent Engine, 80 MCP tools, Capsules, CLI, OSDK |
| M8 | Voyant Scrape | VOYANT-MOD-SCRAPE-V4.0 | [VOYANT-MOD-SCRAPE-V4.0.md](specifications/v4.0/VOYANT-MOD-SCRAPE-V4.0.md) | 1,764 | 9 arms, deep research v2, anti-bot, templates |
| M9 | Voyant Shield | VOYANT-MOD-SHIELD-V4.0 | [VOYANT-MOD-SHIELD-V4.0.md](specifications/v4.0/VOYANT-MOD-SHIELD-V4.0.md) | 670 | RLS, column masking, GDPR, SOC2, RBAC |
| M10 | Voyant Workspace | VOYANT-MOD-WORKSPACE-V4.0 | [VOYANT-MOD-WORKSPACE-V4.0.md](specifications/v4.0/VOYANT-MOD-WORKSPACE-V4.0.md) | 767 | Workspaces, notifications, approvals, WebSocket |
| M11 | Voyant Admin | VOYANT-MOD-ADMIN-V4.0 | [VOYANT-MOD-ADMIN-V4.0.md](specifications/v4.0/VOYANT-MOD-ADMIN-V4.0.md) | 630 | System dashboard, jobs, settings, tenants |
| M12 | Voyant API | VOYANT-MOD-API-V4.0 | [VOYANT-MOD-API-V4.0.md](specifications/v4.0/VOYANT-MOD-API-V4.0.md) | 895 | REST API, Python/TS/Go SDKs (handwritten), CLI |
| — | UI/UX Design | VOYANT-MOD-UIUX-V4.0 | [VOYANT-MOD-UIUX-V4.0.md](specifications/v4.0/VOYANT-MOD-UIUX-V4.0.md) | 764 | 26 views, 9 shared components, design system, WCAG |

**Total: 10 module specs, 15,501 lines** (measured 2026-12-08)

> **Deleted 2026-12-08:** `VOYANT-MOD-CONNECT-V4.0.md` (pipeline **execution** spec) — the
> execution engine does not exist; pipeline execution is a planned gap (see the v4.1
> FR spec and RFP-05 HEPHAESTUS).

---

## 4. COMPETITIVE ANALYSIS

| Document ID | File | Content |
|-------------|------|---------|
| VOYANT-PALANTIR-EQ-4.1 | [VOYANT-PALANTIR-EQUIVALENCE-DEEP-DIVE.md](specifications/v4.1/VOYANT-PALANTIR-EQUIVALENCE-DEEP-DIVE.md) | 135-feature Foundry/AIP/Gotham teardown vs the 18 Voyant modules, with citations |

> **Deleted 2026-12-08:** `VOYANT-COMPETITIVE-V4.0.md` asserted "HAS = fully implemented" for
> partial and deleted capabilities; superseded by the evidence-based deep-dive above.

---

## 5. ARCHITECTURE (Reference)

| Document ID | File | Content |
|-------------|------|---------|
| VOYANT-ARCH-V4.0 | [ARCHITECTURE_OVERVIEW.md](architecture/ARCHITECTURE_OVERVIEW.md) | 7 design goals, 5-layer architecture |
| VOYANT-STRUCT-V4.0 | [PROJECT_STRUCTURE.md](architecture/PROJECT_STRUCTURE.md) | Directory layout, core lib, OCTOPUS engine |
| VOYANT-RBAC-V3.1 | [RBAC_ARCHITECTURE.md](architecture/RBAC_ARCHITECTURE.md) | 3-layer defense-in-depth, SpiceDB |
| VOYANT-SCRAPER-ARCH | [scraper_architecture.md](architecture/scraper_architecture.md) | Agent-Tool paradigm, OCTOPUS arms |
| ADR-001 | [001-technology-stack-choice.md](architecture/adr/001-technology-stack-choice.md) | Django 5 + Temporal + Trino |
| ADR-002 | [002-governance-systems.md](architecture/adr/002-governance-systems.md) | Keycloak + SpiceDB + Vault |
| ADR-003 | [003-intent-engine-trust-boundary.md](architecture/adr/003-intent-engine-trust-boundary.md) | LLM Proposes, Code Disposes |
| ADR-004 | [004-frontend-stack-lit.md](architecture/adr/004-frontend-stack-lit.md) | Lit 3 (not React) |

---

## 6. DEVELOPMENT & OPERATIONS (Reference)

| Document ID | File | Content |
|-------------|------|---------|
| VOYANT-TEST-STRAT | [TESTING_STRATEGY.md](development/TESTING_STRATEGY.md) | Test strategy + CI gates (live counts in the CI report) |
| VOYANT-DEPLOY-V4.0 | [DEPLOYMENT.md](operations/DEPLOYMENT.md) | Standalone (28 services) + Integrated compose |
| VOYANT-DR-RUNBOOK | [RUNBOOK.md](../scripts/ops/RUNBOOK.md) | 9 failure scenarios, backup strategy |

---

## 6a. INTEGRATION CONTRACTS (External Partners)

| Document ID | File | Content |
|-------------|------|---------|
| VOYANT-INT-SOMAFOOD-1.0 | [INTEGRATION_SOMAFOOD.md](INTEGRATION_SOMAFOOD.md) | SomaFood sensor telemetry: HTTP ingest API, MQTT topic/payload, device tokens, SensorReading schema, farm_ref/section_ref binding |

---

## 7. PROJECT RULES

| Document | File | Content |
|----------|------|---------|
| RULES.md | [RULES.md](../RULES.md) | 16 VIBE coding rules (AUTHORITATIVE, non-negotiable) — incl. fail-closed/no-fallbacks, test-after-every-development, independent QC |
| Flightbook | [operations/FLIGHTBOOK.md](operations/FLIGHTBOOK.md) | Campaign run-book: gates M0–M6, QC cadence, agent roster, live status + handoff |
| README.md | [README.md](../README.md) | Project overview, setup, API docs |

---

## 8. ARCHIVE (Historical — Not Active)

Removed 2026-12-16 (docs cleanup): `archive/pre-v4.0/` and `archive/v4.0-superseded-plans/`
were hard-deleted — superseded twice over, zero live references. Full history remains in git
(`git log -- docs/archive`). Superseded-but-current-era plans stay in `plans/` with banners.

---

## 9. CURRENT PROJECT STATUS

| Metric | Value |
|--------|-------|
| Version | 4.0.0 |
| Python LOC | 152,662 (`*.py` excl. `migrations/ __pycache__/ .venv/ node_modules/`; measured 2026-12-16 via `verify_doc_counts.py` — SNAPSHOT key; supersedes the 141,624 figure of 2026-12-15) |
| TypeScript LOC | 16,356 (dashboard/src; measured 2026-12-15) |
| Django apps | 29 (in INSTALLED_APPS; 32 packages under `apps/`) |
| REST endpoints | 506 (Django Ninja route decorators across `apps/`) |
| MCP tools | 80 |
| Temporal | 18 workflows / 63 activities (`@workflow.defn` / `@activity.defn` in `apps/`) |
| Test functions | 3,956 defined (`tests/` + `apps/`); collected by pytest (`tests/`, live count: CI) — run status: CI report (full suite runs against the Docker stack) |
| Playwright E2E | tests/e2e — result in CI report |
| Docker services | 28 (committed standalone compose, measured 2026-12-09; reproduce: `docker compose -f infra/standalone/docker-compose.yml config --services \| wc -l` — uncommitted infra WIP adds a 29th, a DataHub Postgres init service) |
| Functional capability status | 74 capabilities: 11 Implemented / 40 Partial / 23 Missing (v4.1 FR spec) |
| ISO 25010 coverage | NFRs specified per module in RFP-01..18; measured status in v4.1 spec |
| Top P0 gaps | Pipeline execution engine · markings propagation · model-to-ontology binding · eval framework |

*Every inventory metric above is reproducible by
`python3 scripts/verification/verify_doc_counts.py` (the CI doc-truth gate);
the pytest-collected test count is reproduced by
`python3 -m pytest --collect-only -q`. The capability tally is reproduced from
the v4.1 FR spec's 74 `#### VOY-F-` parent sections:
`grep -oE '^\*\*Status: (Implemented|Partial|Missing) · Priority' docs/specifications/v4.1/VOYANT-FUNCTIONAL-REQUIREMENTS-SPEC.md | sort | uniq -c`.
Counts were reconciled to one measured
source of truth on 2026-12-09 (previously disagreeing with the v5 master plan
§1.3 and the v4.1 FR spec §4.2).*

---

## 9a. VOYANT v5 BUILD SPECIFICATIONS (RFP SERIES — Active)

Program spine: [2026-12-08-VOYANT-V5-OPEN-PALANTIR-MASTER-PLAN.md](plans/2026-12-08-VOYANT-V5-OPEN-PALANTIR-MASTER-PLAN.md) (VOYANT-V5-MASTER-PLAN-5.0.0). Naming: `docs/rfp/RFP-{NN}-{CODENAME}-V5.md`; Document IDs `VOYANT-RFP-{NN}-{CODENAME}-V5`.

| Document ID | File | Module | Status |
|-------------|------|--------|--------|
| VOYANT-RFP-01-AUGUR-V5 | [RFP-01-AUGUR-V5.md](rfp/RFP-01-AUGUR-V5.md) | AUGUR — Ontology Semantic Kernel | Active |
| VOYANT-RFP-02-NOMOS-V5 | [RFP-02-NOMOS-V5.md](rfp/RFP-02-NOMOS-V5.md) | NOMOS — Kinetic Layer, Governed Operations | Active |
| VOYANT-RFP-03-CHRONOS-V5 | [RFP-03-CHRONOS-V5.md](rfp/RFP-03-CHRONOS-V5.md) | CHRONOS — Orchestration & Durable Execution | Active |
| VOYANT-RFP-04-HERMES-V5 | [RFP-04-HERMES-V5.md](rfp/RFP-04-HERMES-V5.md) | HERMES — Integration Fabric | Active |
| VOYANT-RFP-05-HEPHAESTUS-V5 | [RFP-05-HEPHAESTUS-V5.md](rfp/RFP-05-HEPHAESTUS-V5.md) | HEPHAESTUS — Pipeline & Build Forge | Active |
| VOYANT-RFP-06-MNEMOSYNE-V5 | [RFP-06-MNEMOSYNE-V5.md](rfp/RFP-06-MNEMOSYNE-V5.md) | MNEMOSYNE — Data Foundation | Active |
| VOYANT-RFP-07-FATES-V5 | [RFP-07-FATES-V5.md](rfp/RFP-07-FATES-V5.md) | FATES — Computed Lineage & Data Health | Active |
| VOYANT-RFP-08-AEGIS-V5 | [RFP-08-AEGIS-V5.md](rfp/RFP-08-AEGIS-V5.md) | AEGIS — Security & Governance | Active |
| VOYANT-RFP-09-PYTHIA-V5 | [RFP-09-PYTHIA-V5.md](rfp/RFP-09-PYTHIA-V5.md) | PYTHIA — Agent Platform | Active |
| VOYANT-RFP-10-CRUCIBLE-V5 | [RFP-10-CRUCIBLE-V5.md](rfp/RFP-10-CRUCIBLE-V5.md) | CRUCIBLE — AI Evals & Assurance | Active |
| VOYANT-RFP-13-PANTHEON-V5 | [RFP-13-PANTHEON-V5.md](rfp/RFP-13-PANTHEON-V5.md) | PANTHEON — Application Spectrum | Active |
| VOYANT-RFP-14-PHAROS-V5 | [RFP-14-PHAROS-V5.md](rfp/RFP-14-PHAROS-V5.md) | PHAROS — Delivery & Fleet | Active |
| VOYANT-RFP-15-ARGUS-V5 | [RFP-15-ARGUS-V5.md](rfp/RFP-15-ARGUS-V5.md) | ARGUS — Platform Observability & Ops | Active |
| VOYANT-RFP-16-ARTEMIS-V5 | [RFP-16-ARTEMIS-V5.md](rfp/RFP-16-ARTEMIS-V5.md) | ARTEMIS — Edge & Sensor Mesh | Active |

---

## 10. DOCUMENT CONTROL

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 4.0.0 | 2026-09-08 | Voyant Engineering | Unified plan created; scattered plans archived; index restructured |
| 4.1.0 | 2026-09-09 | MiMoCode Agent | Added 8 module design docs (14,343 lines); competitive benchmark + user journeys |
| 5.0.0 | 2026-09-16 | MiMoCode Agent | Module naming standardization: all modules use Voyant [Name] (M1–M16) scheme |
| 6.1.0 | 2026-12-08 | Documentation truth purge. Deleted 7 obsolete v4.0 specs (competitive, SRS, SAD, scraper-SRS, connect, merge, system-architecture) whose claims were fabricated or described deleted subsystems. Corrected every current-state metric to measured values; removed CAPTCHA/drift/Java-SDK/Ranger claims. Added 18 module RFPs (AUGUR..FORTUNA), the v4.1 ISO FR spec (74 capabilities), the Palantir equivalence deep-dive and the v5 master plan. |
| 6.0.0 | 2026-09-11 | MiMoCode Agent | **Documentation overhaul.** ISO-compliant file naming (VOYANT-{TYPE}-{VERSION}.md). Merged 16 duplicate module docs into 11. Merged 3 competitive analysis docs into 1. Updated all versions from 3.0.0 to 4.0.0. Reconciled SRS from 57% to 83%. Renamed architecture DESIGN.md to ARCHITECTURE_OVERVIEW.md. Pruned dead links. |

---

**Maintained by:** Voyant Engineering
**Review cycle:** Every sprint
**Change control:** Only the Unified Development Plan may be modified for active work items. Spec changes require SRS-ID traceability.
**Naming convention:** All documents follow `VOYANT-{TYPE}-{SCOPE}-{VERSION}.md` per ISO/IEC/IEEE 29148:2018 §6.4.
