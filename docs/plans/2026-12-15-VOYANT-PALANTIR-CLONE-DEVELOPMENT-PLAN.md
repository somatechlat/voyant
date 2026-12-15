# Voyant — Palantir-Clone Development Plan

**Status:** Authoritative development plan (single source of truth for "what we build and how").
**Date:** 2026-12-15
**Supersedes:** `2026-12-08-VOYANT-V5-OPEN-PALANTIR-MASTER-PLAN.md` (M0–M6 framing retained below as Phases P0–P9).
**Scope:** Build Voyant into an open, cloud-native, secure, legally-compliant platform that matches **and then exceeds** Palantir Foundry + AIP + Gotham, scaling to **millions of users**.

> This document describes the **target** state and the work to reach it. Items marked **[DELIVERED]** exist and are tested in code today. Everything else is **[TO BUILD]**. State-docs (README, architecture, specs) must only claim **[DELIVERED]** capabilities — that is enforced by `scripts/verification/check_doc_truth.py`. This plan and the RFPs are the forward-looking build spec.

---

## 1. Vision & guiding principles

**Vision:** An open, sovereign, real-time decision platform — the Palantir of the open world — deployable as multi-tenant SaaS (millions of users) or air-gapped on-prem, with privacy and legal compliance built in by design.

Principles (non-negotiable, enforced in RULES.md §13–16):

1. **Truth over claims.** No over-claims. No fakes, stubs, or masked failures. Fail-closed: if it fails, we say it fails.
2. **Security first.** Zero-trust. Least privilege. Tenant isolation at every layer. Encrypted in transit and at rest.
3. **Legal by design.** GDPR + Ecuador LOPDP compliance engineered in, not bolted on.
4. **Perfect patterns.** One architecture pattern per concern; DDD bounded contexts; clean/hexagonal layering; CQRS + event-sourcing where it earns its place; 650-line file limit.
5. **Open & portable.** Open standards (Iceberg/Parquet/Arrow, OAuth2/OIDC, GraphQL/REST/gRPC, K8s). No lock-in.
6. **Test-after-dev + independent QC.** Every feature has tests; a second party verifies each gate.

---

## 2. Target architecture — better than Palantir

### 2.1 Where Voyant beats Foundry

| Dimension | Palantir Foundry | Voyant (target) |
|---|---|---|
| Portability | Proprietary, lock-in | Open formats & APIs, runs on commodity K8s |
| Tenancy | Mostly per-org deployment | True multi-tenant SaaS to millions of users |
| Real-time | Batch + interactive | Streaming-first (Flink CDC), sub-second |
| AI | AIP (closed models) | AIP-equivalent, **open & pluggable** LLMs (MiMo, others) |
| Cost | High TCO | Tiered storage + pushdown compute (DuckDB/Trino/Druid) |
| Sovereignty | Cloud-region limited | Data-residency + transfer controls per jurisdiction (GDPR/LOPDP) |
| Extensibility | Heavy services engagement | API-first + SDK + MCP, embeddable, self-serve |
| Compliance | Add-on governance | Privacy & security by design, auditable lineage |

### 2.2 Component / bounded-context architecture

Modular platform, each a DDD bounded context with clean (hexagonal) layering — domain core, application services, adapters (API/persistence/events):

- **Ontology** — object/link types, properties, actions, functions, instances, ODL. The semantic core.
- **Governance & Security** — RLS, column masking, ABAC, classifications, audit, consent, data-subject rights. **Enforced at the data plane.**
- **Pipelines & Lineage** — transforms, dataset versioning, lineage graph (Iceberg + Datahub).
- **Search & Retrieval** — keyword + vector (Milvus + Postgres FTS + SearXNG).
- **AIP / Agents** — ontology-grounded LLM agents, intent → plan → tools.
- **Streaming & CDC** — Kafka + Flink, real-time materialization.
- **Analytics** — Trino (interactive), DuckDB (edge/embedded), Druid (OLAP).
- **Ingestion & Scraper** — connectors, capture, parsing (Octopus arms).
- **Workshop / Apps** — low-code app builder + Slate-style dashboards.
- **Platform / Console** — admin, observability, metering, ops.

### 2.3 Patterns (the "perfect patterns")

- **DDD bounded contexts** (the 25 Django apps map to contexts; explicit context map).
- **Clean/hexagonal** per module: domain → application → adapters (in/out).
- **CQRS + event-sourcing** for the Ontology (full audit + time-travel, already prototyped in `apps/ontology`).
- **Event-driven integration** via Kafka (CDC + domain events); **outbox pattern** for reliable publish.
- **Repository pattern** for persistence; **API gateway + BFF** (GraphQL/REST/MCP).
- **Idempotent, fail-closed** operations; circuit breakers that surface (never mask).
- **Multi-tenant isolation** at query, row, column, and compute level.

### 2.4 Scale model — millions of users

- **Stateless API tier** behind a load balancer, horizontally auto-scaled (K8s HPA).
- **Read replicas + caching** (Redis) + **CDN** for dashboards/static.
- **Partitioned/sharded** data by tenant + time; **tiered storage** (hot/ warm/ cold on object store).
- **Async everywhere**: Temporal workers + Kafka consumers for long/IO work; no request-blocking.
- **Backpressure & quotas** per tenant; **rate limiting** at the edge.
- **Multi-region / data-residency** deployment profiles (EEA, Ecuador/LatAm) with pinned processing.
- **Observability**: OpenTelemetry + SkyWalking (present), SLOs, error budgets.

### 2.5 Data architecture

Lakehouse on object storage (Minio + Iceberg/Parquet/Arrow). Compute pushed down: Trino (interactive SQL), Flink (stream), Spark (batch), DuckDB (edge). OLAP: Druid. Vector: Milvus. Metadata/lineage: Datahub. System of record: Postgres (with RLS). Cache: Redis. Events: Kafka.

---

## 3. Security & compliance architecture (GDPR + Ecuador LOPDP)

> **Hard requirement.** "Perfectly secure" + lawful data transport. Full legal compliance needs counsel/DPO sign-off; we engineer the technical + privacy-by-design controls and keep the evidence.

### 3.1 Transport & data protection

- **Encryption in transit everywhere**: TLS 1.3 external; **mTLS** service-to-service; no plaintext for personal data. *(Today: Kafka/Vault/DB/Redis are PLAINTEXT on the internal network — [TO FIX], highest priority.)*
- **Encryption at rest**: DB, object store, backups, vector index.
- **Secrets**: single-point store (Vault + `*_FILE`), no secrets in code/ENV (delivered).
- **Key management + rotation.**

### 3.2 Tenancy & access control (data-protection critical)

- **Tenant isolation enforced at the data plane** (RLS in Postgres/Trino/Druid/DuckDB + app-level scoping). *(Today: several CRUDs skip tenant checks — [TO FIX], cross-tenant read/write is a direct GDPR Art.5(1)(f)/LOPDP security violation.)*
- **RBAC + ABAC + RLS/masking** (Governance context), least privilege, default-deny.
- **Full audit log** (who accessed what, when) — accountability (GDPR Art.5(2), LOPDP).

### 3.3 Data-subject rights (GDPR Chapter III / LOPDP Arts. 16–22)

APIs + workflows for: **access**, **rectification**, **erasure ("right to be forgotten")**, **portability**, **objection**, **restriction**, **suspension**. Wire these to the Ontology (real deletion across lakehouse + indices). Consent & lawful-basis registry. Retention/TTL + automated expiry.

### 3.4 International transfer & residency — **RESOLVED (2026-12-15)**

- **Decision:** Production runs a **self-hosted MiMo model inside our own data center** → no personal data leaves our infrastructure → **no cross-border transfer** in production, so no GDPR/LOPDP transfer mechanism (SCCs/adequacy/consent) is required. The self-hosting *is* the residency control.
- **Testing (current):** calls go to the configured LLM endpoint as-is. The endpoint is a single, clearly-marked config value (`settings.LLM_ENDPOINT`) so swapping to the local MiMo is a one-line change — nothing hard-coded to the external provider.
- **Still in scope for P1 (data itself, regardless of where the model runs):** access control, retention, erasure, audit — GDPR/LOPDP apply to the data even when it stays in-house.
- Transfer register + ROPA (records of processing), DPIA for high-risk processing, breach detection + notification (GDPR 72h; LOPDP to the Superintendencia de Protección de Datos Personales), DPO/Delegado.

---

## 4. Current state — honest baseline

**[DELIVERED] (verified in code):**
- De-faked, fail-closed codebase; dead/fake code hard-removed.
- Single-point secrets & config (`settings.py` AI/third-party, `core/config.py` infra).
- Test-infra on one real credential source; doc-truth verification tooling.
- 650-line structural splits (intent, scraper, ontology, governance, core, deployment) — routes/models/tests preserved.
- Search (Milvus) consistency/resilience fixed; deep-research fail-closed sources; analyzer plugins wired.
- Keycloak auth + RBAC skeleton; ontology/governance **data models**.

**[TO BUILD] (the gaps that make this a project):**
- TLS/mTLS transport; tenant isolation enforcement; GDPR/LOPDP controls; data residency. **(Phase 1)**
- Remaining bug fixes (unreachable endpoint, model-precedence, fail-open residue). **(Phase 2)**
- Ontology **enforcement** (real instance store + graph + ODL). **(Phase 3)**
- RLS/masking **enforced in the query layer**. **(Phase 4)**
- Pipelines + lineage; AIP agents; Workshop/Slate; scale to millions. **(Phases 5–8)**

> Numeric truth today (measured): 458 REST endpoints, 2728 tests, 14 ontology models, 80 MCP tools, 25 Django apps, 28 packages, 18 workflows, 63 activities. State-docs must match; RFPs describe the target.

---

## 5. Development roadmap (Phases P0–P9)

Each phase: **goals → deliverables → acceptance (tests + independent QC)**. No fallbacks; fail-closed; ≤650/​file.

### P0 — Truth & hygiene (in progress)
- Commit the split work; fix doc-truth numbers (458/2728/14); split `core/config.py`; purge dead artifacts.
- **Accept:** `check_doc_truth.py` = 0 disagreements on state-docs; 650 gate green; tree clean & pushed.

### P1 — Security & compliance baseline (**priority**)
- TLS/mTLS everywhere (Kafka, Vault, DB, Redis, Minio, Trino); enforce tenant isolation + tests; fail-closed residue removed.
- GDPR/LOPDP: data-subject-rights APIs, consent registry, retention/erasure, audit, breach hooks, ROPA/DPIA/DPO. Resolve the **LLM transfer** decision.
- **Accept:** security tests pass (cross-tenant denied, transport encrypted), compliance checklist signed, no personal data in plaintext.

### P2 — Production hardening
- Fix remaining bugs (fingerprint endpoint, model-precedence); full suite green; observability + SLOs; CI/CD; deploy `voyant.soma.lat` + Keycloak realm.
- **Accept:** suite green, QC pass, deploy smoke-tested.

### P3 — Ontology core + ODL
- Real object/link instance store + graph queries + actions; ODL v1 (ADR-007); time-travel on the event-sourced ontology.
- **Accept:** ODL parses/validates; instance CRUD + graph traversal tested; ODL spec matched.

### P4 — Governance enforcement (RLS/masking)
- Push RLS/masking into Trino/Druid/DuckDB query paths; default-deny + audit.
- **Accept:** policy tests prove row/column access denied; query-layer enforcement verified.

### P5 — Pipelines & lineage
- DAG transforms, dataset versioning, lineage graph (Datahub), backfills.
- **Accept:** pipeline executes end-to-end; lineage queryable; version rollback tested.

### P6 — AIP agents (ontology-grounded LLM)
- Agent framework on the ontology; AIP Logic; tool-use; guardrails; evaluation harness.
- **Accept:** agent answers grounded in ontology, no hallucinated objects; eval suite green.

### P7 — Workshop / low-code + Slate/dashboards
- App builder on the real ontology; dashboard/viz layer; embed SDK.
- **Accept:** build an app without code; renders real ontology data.

### P8 — Scale to millions
- Multi-tenant SaaS controls, partitioning, load tests (target concurrent users), auto-scaling, cost/quotas.
- **Accept:** load test at target scale; p95 latency SLO met; tenant isolation holds under load.

### P9 — Ops/Console + open ecosystem
- Admin/monitoring/metering; connector marketplace; SDK/MCP polish; docs + onboarding.
- **Accept:** self-serve onboarding; marketplace connectors live.

---

## 6. Capability backlog ↔ RFPs

The 18 RFPs are the **per-subsystem build spec** (each capability tagged `delivered/partial/planned`). Mapping: RFP-01 AUGUR (analytics), RFP-03 CHRONOS (temporal/streams), RFP-04 HERMES (comms), RFP-05 HEPHAESTUS (pipelines), RFP-10 CRUCIBLE (evals/assurance), RFP-12 PRISM (analytics/viz), RFP-13 PANTHEON (app spectrum), RFP-15 ARGUS (observability), + others per subsystem. Each RFP's "to build" items feed Phases P3–P9.

---

## 7. Governance & standards

- **RULES.md §13–16** — one source per topic; fail-closed; test-after-dev; independent QC (two-party).
- **650-line** file limit (gate: `scripts/check_file_length.py`).
- **Single-point** secrets/config.
- **No fakes / no fallbacks / no masked failures.**
- **Commits** under `somaplanet`, no AI attribution.
- **A2A** coordination when multiple agents share the repo.

---

## 8. Documentation plan (update all docs)

| Doc class | Action |
|---|---|
| State-docs (README, docs/architecture/**, ops/**, specs) | **Remove every over-claim**; only **[DELIVERED]**; fix numbers to 458/2728/14 + LOC snapshots. |
| RFPs (docs/rfp/**) | Reshape as **build spec**: capability catalog + `delivered/partial/planned` + engineering work remaining. |
| This plan | Single source for roadmap; master plan M0–M6 folded into P0–P9. |
| ADRs | Record key decisions (ODL-007, config-008, TLS/mTLS, residency). |
| Compliance | New `docs/compliance/GDPR-LOPDP.md`: data map, transfers, rights, retention, breach. |

Enforcement: `check_doc_truth.py` gates state-docs (RFPs/plans exempt from "delivered" checks).

---

## 9. Open decisions (need owner input)

1. **LLM international transfer (blocker):** **RESOLVED 2026-12-15** — production runs a self-hosted MiMo model in our own data center (no cross-border transfer, so no transfer mechanism required). Testing uses the configured endpoint; swapping to the local model is a one-line `settings` change. See §3.4.
2. **First capability domain after P2:** recommend **Governance/RLS enforcement (P4)**; Ontology/ODL (P3) is the alternative.
3. **Scope of "clone":** Foundry parity (Ontology/Pipelines/Workshop/AIP) or also Gotham (maps/sensors/edge)?
4. **Deployment target:** multi-tenant SaaS (millions) as primary, with on-prem/air-gapped profile?

---

## 10. Risks

- **Compliance exposure** from the LLM transfer until resolved (P1). *Mitigation: decide + enforce before scaling.*
- **Scope** of full parity is large. *Mitigation: phased P0–P9, each independently shippable + QC-gated.*
- **Test contention** on the shared DB slows verification. *Mitigation: sequenced suites; dedicated test DB.*
- **Over-claim drift.** *Mitigation: `check_doc_truth.py` in CI; one source per topic.*
