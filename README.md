# Voyant — Open, AI-Native Data Intelligence for Agents

> The open-source alternative to Palantir Foundry: a governed ontology, a data+code platform, and an
> agent-native capability fabric — without the lock-in, the opaque pricing, or the services army.

## Document Information
- **Document ID:** VOYANT-README-5.0.0
- **Status:** Active (v5 architecture in progress)
- **Version:** 5.0.0
- **Last Updated:** 2026-12-09
- **Compliance:** ISO/IEC 25010 (quality), ISO/IEC/IEEE 29148 (requirements)

> **Truth note.** Every number and capability in this file was verified against the code on 2026-12-09. Inventory metrics are reproducible via `python3 scripts/verification/verify_doc_counts.py`.
> Voyant does not ship stubs, fakes, or aspirational claims presented as fact (see `RULES.md`). Where a
> capability is planned but not yet built, it is marked **Planned** and specified in the RFP series.

---

## What Voyant is

Voyant is a **data-intelligence platform for AI agents**: discover, ingest, profile, query, analyze,
govern, and act on data through REST, GraphQL, and **MCP tools**. It is the data-intelligence substrate
of the **Soma stack**, and it is engineered to be the first genuinely open, AI-native alternative to
Palantir Foundry — an ontology you can export (OWL/JSON-LD), transparent metering, and agents grounded
in your governed data by construction.

**How Voyant differs from Palantir:**
- **No lock-in** — the ontology round-trips to OWL/JSON-LD/OSI; data lives in open formats (Iceberg/Parquet); the core is Apache-2.0.
- **Agent-native by construction** — every capability is an MCP tool; access is granted per agent-module, with per-call authorization.
- **Sovereign & air-gap-first** — EU-first, source-auditable; runs on your metal.
- **Transparent economics** — published metering, no per-seat tax.

See **[`docs/specifications/v4.1/VOYANT-PALANTIR-EQUIVALENCE-DEEP-DIVE.md`](docs/specifications/v4.1/VOYANT-PALANTIR-EQUIVALENCE-DEEP-DIVE.md)**
for the feature-by-feature Foundry/AIP/Gotham teardown, and **[`docs/rfp/`](docs/rfp/)** for the 18-module build specs.

---

## The Soma stack

Voyant is one of four cooperating services. Each owns a distinct domain:

| Repo | Domain | Provides |
|------|--------|----------|
| **Voyant** (this repo) | Data intelligence | Ontology, pipelines, governance, analytics, **80 MCP tools**, NL→intent, sensors, scraper |
| **somaAgent01** | Agent runtime & identity | Tool-calling loop, per-call authz (OPA+SpiceDB), HITL approvals, model broker, **Capsule identity** (Keycloak OIDC) |
| **somabrain** | Cognitive memory & learning | Working→long-term memory, consolidation, online learning, neuromodulators, calibration |
| **somafractalmemory** | Long-term memory store | Coordinate-keyed durable memory + graph |

**Access model (agent-identity-gated).** Voyant is a *headless capability backend*. Humans do not hold
Voyant logins; they reach Voyant **through an agent system** (somaAgent01, or any MCP-speaking agent) that
has the relevant Voyant **module enabled**. Identity (human + agent/Capsule) is asserted by the agent layer.
A capability is reachable only when the calling agent has that module enabled — the enabled set is exposed
as MCP tools. Per-call enforcement runs `module-enabled → RBAC → OPA → SpiceDB → data layer (markings / RLS / column-mask)`.
This is Palantir's "agent grounding + permission inheritance," done open and protocol-first.

> ⚠️ **Integration status.** The legacy `SOMA_*_URL` settings currently point at a **dormant** repo
> (`somaAgentHub`). They are being re-pointed to the active triad (somaAgent01 + somabrain + somafractalmemory).
> Do not treat the dormant Hub as the live integration.

---

## Architecture

### Technology stack
- **Framework:** Django 5/6 + Django Ninja (REST), GraphQL
- **Orchestration:** Temporal (durable workflows in `apps/worker`)
- **Storage:** PostgreSQL (metadata), DuckDB (local analytics), MinIO (artifacts)
- **Query/analytics:** Trino (federated SQL), Apache Iceberg (lakehouse tables)
- **Search:** Milvus (hybrid dense/sparse retrieval)
- **Streaming/events:** Kafka, Redis
- **AuthN:** Keycloak JWT (identity via the Soma agent layer)
- **Frontend:** Lit 3 + Vite dashboard (Playwright-validated)

### Service layer
```
        ┌──────────────────────────────────────────────────────────┐
   Agents (somaAgent01 / any MCP agent)  ·  REST  ·  GraphQL        │
        └──────────────────────────────────────────────────────────┘
                              │  (identity + enabled-module gate)
        ┌──────────────────────────────────────────────────────────┐
        │                 Voyant — data intelligence               │
        │  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌─────────────┐  │
        │  │ Ontology │ │ Pipelines│ │ 80 MCP   │ │ NL→Intent   │  │
        │  │ (AUGUR)  │ │(HEPHAEST)│ │  tools   │ │  engine     │  │
        │  └──────────┘ └──────────┘ └──────────┘ └─────────────┘  │
        │  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌─────────────┐  │
        │  │Governance│ │ Analytics│ │ Sensors  │ │  OCTOPUS    │  │
        │  │ (AEGIS)  │ │ (PRISM)  │ │ (ARTEMIS)│ │  scraper    │  │
        │  └──────────┘ └──────────┘ └──────────┘ └─────────────┘  │
        └──────────────────────────────────────────────────────────┘
                              │
        ┌──────────────────────────────────────────────────────────┐
        │  PostgreSQL · DuckDB · Trino · Iceberg · Milvus · Kafka   │
        └──────────────────────────────────────────────────────────┘
```

---

## Key capabilities (verified)

### 1. Agent-native intelligence
- **80 MCP tools** (`apps/mcp`) — the governed capability surface exposed to agent systems.
- **One-call analyze** — source → profile → quality → predictive artifacts in a single Temporal run (DuckDB + scikit-learn).
- **Intent engine** (`apps/intent`) — natural language → validated, fail-closed execution plans (prompt-injection pre-check, SQL-injection scan, tool allowlist, cross-tenant rejection, cost limits).
- **Capsules** — install/execute/signed agent capabilities with capability limits and governance constitutions.

### 2. Data integration & processing
- **Direct ingestion** — file→DuckDB / file→Iceberg; Airbyte-backed batch sync.
- **Document processing** — PDF (pdfplumber/Tika), OCR, media transcription (Whisper).
- **OCTOPUS scraper** — 9 extraction arms + deep-research v2, ~52 templates.
- **Real-time capture** — streaming windowed aggregation + polling CDC (`apps/streaming/cdc.py`), MQTT sensor ingestion (`apps/sensors`).

### 3. Ontology engine (`apps/ontology`) — Palantir-grade semantics
- Object/Link/Interface/Struct/Value-Type/Action/Function models (14 data models).
- **Governed actions** — action executor with validation, undo, approval gating.
- **Sandboxed function runner** (Python/TS), **time travel** (Iceberg table versioning), **branching/scenarios** (in-memory).

### 4. Governance & security (`apps/governance`, `apps/core`)
- Governance policy middleware + comprehensive audit log.
- **RLS + column masking** enforced on the live SQL path (Trino), cell-level security, ABAC engine, tenant quotas.
- HMAC-signed webhooks + notifications.

### 5. Analytics, ML & search
- **Analytics** — adaptive sampling, profiling, quality rules, KPI SQL templates, ECharts visualizations.
- **ML platform** (`apps/ml_platform`) — MLflow-compatible tracking, model registry, serving endpoints.
- **Search** (`apps/search`) — Milvus hybrid retrieval (dense + sparse).

### 6. Surfaces
- **Dashboard** — Lit 3 + Vite, 26 views, Playwright e2e.
- **CLI** — Click, 26 leaf commands in 7 groups (+ root).
- **SDKs** — Python (~129 methods), TypeScript (~77), Go (~56). *(Java SDK removed — it did not compile.)*

---

## API surface

**REST:** 459 endpoints (Django Ninja) across sources, jobs, analyze, SQL, artifacts, governance, discovery, search, scrape, capsules, ontology, ML, streaming, and more.
**GraphQL:** single-query access to the platform graph.
**MCP:** 80 tools (`voyant.*`, `scrape.*`) for agent orchestration.

Health & status: `/health`, `/ready`, `/status`, `/version`.

---

## Documentation

| Document | Purpose |
|----------|---------|
| [`docs/specifications/v4.1/VOYANT-FUNCTIONAL-REQUIREMENTS-SPEC.md`](docs/specifications/v4.1/VOYANT-FUNCTIONAL-REQUIREMENTS-SPEC.md) | ISO functional requirements + gap analysis (74 capabilities) |
| [`docs/specifications/v4.1/VOYANT-PALANTIR-EQUIVALENCE-DEEP-DIVE.md`](docs/specifications/v4.1/VOYANT-PALANTIR-EQUIVALENCE-DEEP-DIVE.md) | Palantir Foundry/AIP/Gotham ↔ Voyant feature teardown |
| [`docs/rfp/`](docs/rfp/) | 18-module RFP series (AUGUR…FORTUNA), ISO-compliant |
| [`docs/plans/2026-12-08-VOYANT-V5-OPEN-PALANTIR-MASTER-PLAN.md`](docs/plans/2026-12-08-VOYANT-V5-OPEN-PALANTIR-MASTER-PLAN.md) | v5 master plan & roadmap |
| [`docs/architecture/`](docs/architecture/) | Architecture & module docs |
| [`docs/operations/`](docs/operations/) | Deployment & runbooks |

**Module codenames (18):** AUGUR (ontology) · NOMOS (kinetic) · CHRONOS (orchestration) · HERMES (integration) · HEPHAESTUS (pipelines) · MNEMOSYNE (data foundation) · FATES (lineage) · AEGIS (security) · PYTHIA (agent platform — binds to somaAgent01) · CRUCIBLE (evals) · DELPHI (NL operator) · PRISM (analytics) · PANTHEON (apps) · PHAROS (delivery) · ARGUS (observability) · ARTEMIS (edge) · AGORA (marketplace) · FORTUNA (metering).

---

## Getting started

### Prerequisites
- Python 3.11+, Docker & Docker Compose
- PostgreSQL, Redis, Kafka, Temporal (the compose stack provides these)

### Quick start
```bash
git clone https://github.com/somatechlat/voyant.git
cd voyant

# Full stack (28 services)
docker compose -f infra/standalone/docker-compose.yml up -d

# Or the ops helper
scripts/ops/voyant.sh bootstrap
```

### Configuration
Configuration is environment-driven (`VOYANT_*`). Secrets are managed through Vault — never hardcode keys.
The MiMo LLM key is read from `VOYANT_MIMO_API_KEY`.

---

## Development standards
- **Lint/format:** Ruff, Black. **Types:** MyPy. **Tests:** pytest.
- **Truth discipline:** `RULES.md` — no stubs, no fakes, no aspirational claims as fact; docs must match code.
- **Tests verified in CI** (unit + integration + Playwright e2e). Integration tests target the Docker stack (Postgres 45432, Redis 45379, Keycloak 45180, Temporal 45233, SpiceDB 50051, Kafka 45092, Milvus).

---

## License
Apache-2.0 (core). See `LICENSE`.
