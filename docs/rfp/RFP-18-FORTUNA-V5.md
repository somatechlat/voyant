# VOYANT-RFP-18 — FORTUNA, Metering & Economics

**Document ID:** VOYANT-RFP-18-FORTUNA-V5
**Status:** Active
**Version:** 5.0.0
**Date:** 2026-12-08
**Series:** Voyant v5 Module RFPs (RFP-13 … RFP-18)
**Compliance:** ISO/IEC/IEEE 29148:2018 · ISO/IEC 25010:2023 · ISO/IEC 29119-x
**Benchmark target:** Palantir Foundry compute metering + usage-based commercial controls (function 72)
**Program plan:** `docs/plans/2026-12-08-VOYANT-V5-OPEN-PALANTIR-MASTER-PLAN.md` (M5 — Metering; kill-shot #2 "Price"; §6 gate: metering ±1%)

> **Truth discipline:** "Voyant today" cells cite paths verified 2026-12-08. Existing quota/metric code is real but **not** a metering ledger: `apps/core/lib/metrics.py` counters reset on process restart (`reset_metrics()` :45-63) and `apps/core/lib/tenant_quotas.py` maintains in-memory state. FORTUNA builds the durable accounting layer; nothing here claims a billing system exists.

---

## 1. Module Charter

### 1.1 Mission

FORTUNA measures what the platform consumes and makes the arithmetic **public**: compute-seconds, GB-months, LLM tokens, ingest volumes, and support tiers converted at **published, versioned, machine-readable rates** — driving per-tenant quotas, chargeback/showback reports, and the pricing calculator on voyant.software. The product principle is an attack line against Palantir: where Foundry's commercial model is opaque ($1M–$7M/yr negotiated, per-seat taxes), Voyant's metering is open-source, auditable end-to-end, and predictable to the dollar. **No per-seat pricing, ever** (anti-principles, master plan §2).

### 1.2 Codename rationale

Fortuna governed fortune and the fates of cities — and the ancient world's answer to her unpredictability was *augury*: measurement and signs to make the future legible. In the Voyant sight/oracle naming strategy, FORTUNA converts chance into ledger: your bill is not fate, it is arithmetic you can audit.

### 1.3 Boundaries

| In scope | Out (delegated) |
|---|---|
| Metering collection: compute-s, GB-months, tokens, ingest, API calls | Raw signal emission → **ARGUS RFP-15** (this module consumes) |
| Durable metering ledger + reconciliation (±1% accuracy gate) | Storage/versioning of datasets → **MNEMOSYNE RFP-06** |
| Rate model: published, versioned rates + conversion (e.g., token → compute-s) | Contracts, invoicing, tax, payments (commercial ops, not product) |
| Quotas, caps, throttling, usage-based enforcement | Identity/tenancy model → **AEGIS RFP-08** |
| Chargeback/showback reports per tenant/org; export formats | Customer-facing price *marketing* (consumes this module's calculator API) |
| Pack usage attribution (AGORA installs) | Fleet resource scheduling → PHAROS RFP-14 |

---

### 1.4 Success metrics (module-level)

| Metric | Target | Gate |
|---|---|---|
| Metering accuracy vs. source signals (30-day soak) | ±1% | Master-plan M5 exit |
| Calculator = report = ledger reconciliation | Exact (0 divergence) | FR-008/006 |
| Same workload twice → identical bill | 100% (determinism property) | NFR-008 |
| Published rate page reproducibility | External reviewer reproduces worked example | §7 acceptance |
| Per-seat pricing anywhere in the product | **0** (anti-principle) | Continuous |

---

## 2. Palantir Benchmark — Function-by-Function

| # | Palantir implementation | Voyant today (file:line evidence) | Gap |
|---|---|---|---|
| 72a | Compute metering: usage of compute recorded per workload/tenant | Partial real: job/dependency/KPI counters and histograms (`apps/core/lib/metrics.py:231-381`: `record_job`, `record_duration`, `record_kpi_*`; artifact size :359), Redis job queue with **per-tenant concurrency** (`apps/core/lib/job_queue.py:4,54,107`), activity metrics registry (`apps/core/lib/monitoring.py:13-30`). In-memory/ephemeral — no durable per-tenant compute ledger | Partial |
| 72b | Storage metering: GB-months over datasets/artifacts | Size recording exists (`apps/core/lib/quotas.py:274` `record_artifact_size`; `apps/core/lib/metrics.py:348` `set_artifact_size`) but no time-weighted GB-month accumulation or ledger | Partial |
| 72c | LLM token metering: token consumption tracked and converted | Provider responses expose raw `usage` passthrough (`apps/llm_providers/api.py:337-344`) but nothing persists or aggregates it; no conversion rates | Partial |
| 72d | **Transparent rates** (Palantir: negotiated/undisclosed — the weakness we attack) | No rate model exists. (Master-plan cost targets are planning numbers, not productized rates.) | Missing |
| 72e | Usage-based quotas / enforcement per tenant & org | Real: tiered quotas — `ResourceType`/`QuotaTier`/`QuotaLimit`/`QuotaPolicy`/`QuotaManager` (`apps/core/lib/tenant_quotas.py:25,36,50,58,246`), usage records (:187 `UsageRecord`, :198 `UsageSummary`), plus legacy `check_quota`/`record_job_start` (`apps/core/lib/quotas.py:192,244`) | Have |
| 72f | Chargeback/showback: per-org cost reports | None. `UsageSummary.to_dict()` is input-shaped only; no cost conversion, no reporting surface | Missing |
| 72g | Commercial controls: caps, overage policies, alerts at threshold | Quota checks can deny (`QuotaCheckResult`, `tenant_quotas.py:222`) but no threshold alerting, no overage policy language | Missing |

**Tally: Have 1 · Partial 3 · Missing 3.**

### 2.1 Verified evidence inventory (2026-12-08)

- **Quota core (614 lines, `apps/core/lib/tenant_quotas.py`):** `ResourceType` (:25), `QuotaTier` (:36), `QuotaLimit` (:50), `QuotaPolicy` with `get_limit` (:58-67), `UsageRecord` (:187), `UsageSummary` (:198, `to_dict` :209), `QuotaCheckResult` (:222), `QuotaManager` (:246) with `set_tenant_tier` (:261) / `get_policy` (:277).
- **Legacy quota layer (`apps/core/lib/quotas.py`):** `TenantUsage` (:98), daily-reset helper (:124), `check_quota` (:192), `record_job_start`/`record_job_end` (:244, :267), `record_artifact_size` (:274) — in-memory/ephemeral semantics, the gap FR-001/005 close.
- **Job queue (`apps/core/lib/job_queue.py`, 546 lines):** Redis-backed with **per-tenant concurrency control** (docstring :4; `tenant_id` on every job :54; per-tenant queues :107) — the compute-metering source of truth for job occupancy.
- **Metric sources (`apps/core/lib/metrics.py`):** `record_job` (:231), `record_duration` (:242), `set_artifact_size` (:348), `set_duckdb_queue_length` (:359) — all ephemeral (`reset_metrics` :45).
- **Token source:** `apps/llm_providers/api.py:337-344` — provider `usage` passthrough in responses; nothing persisted.
- **Admin surface:** `/v1/admin/governance/quotas` (dashboard `view-governance.ts`) — contract preserved per NFR-007.

---

## 3. Functional Requirements

| ID | Requirement | Acceptance Criteria (testable) | Pri |
|---|---|---|---|
| RFP-18-FR-001 | Metering ledger: append-only, durable record of metered events (tenant, org, resource, quantity, unit, timestamp, provenance) | Events written from real signals survive restart (unlike `reset_metrics()`); replaying an event stream reproduces totals exactly (idempotency keys prevent double-count); ledger export is a documented format | P0 |
| RFP-18-FR-002 | Meters covered: compute-seconds (jobs, activities, API), GB-months (storage), LLM tokens (per model), ingest volume, pack installs | Each meter has ≥1 live producer wired to existing signals (e.g., `record_duration` → compute-s; `record_artifact_size` → GB-months; `llm_providers` usage → tokens); seeded workload yields expected meter totals ±0.1% | P0 |
| RFP-18-FR-003 | Rate model: published, versioned rates (per unit per tier) as a machine-readable artifact + human page | Rates file validates against schema; changing a rate bumps version; historical events re-price correctly under their **effective** rate version (no retroactive rewrite) | P0 |
| RFP-18-FR-004 | Transparent conversion: LLM tokens convert to a common currency-of-account (compute-s equivalent) at published rates | A seeded mixed workload prices out to a hand-computed total within ±1% (master-plan M5 gate); conversion math is a pure function with property tests | P0 |
| RFP-18-FR-005 | Quota enforcement on metered resources with tiered policies (existing manager extended to ledger-backed usage) | `QuotaManager` decisions reflect **ledger** totals, not in-memory state; deny/allow behavior preserved against current test expectations; restart does not reset tenant usage windows | P0 |
| RFP-18-FR-006 | Chargeback/showback: per-tenant and per-org reports (period, meters, rates applied, totals, trend) | Report for a seeded month matches the ledger query to the cent; export as CSV + PDF (`apps/core/lib/pdf_engine.py`); org rollups = exact sum of tenant lines | P1 |
| RFP-18-FR-007 | Threshold alerts + overage policy (warn at X%, throttle at Y%, hard-stop at Z% of quota) | Threshold crossings emit alerts via ARGUS RFP-15 pipeline; throttle reduces throughput measurably; hard-stop blocks with actionable error; all transitions audited | P1 |
| RFP-18-FR-008 | Pricing calculator API: workload shape (compute-h, GB-months, tokens/mo, tier) → published monthly estimate | Calculator output equals manual rate arithmetic; the public webpage consumes this API (no divergent numbers); property test: monotonicity in each dimension | P1 |
| RFP-18-FR-009 | Attribution: usage attributable to packs (AGORA RFP-17), agents (PYTHIA RFP-09), and edge devices (ARTEMIS RFP-16) | Seeded pack install + agent run produce correctly attributed ledger lines; attribution labels pass the AEGIS RFP-08 secret-avoidance rule (no PII in labels) | P1 |
| RFP-18-FR-010 | Reconciliation: nightly job compares ledger totals vs. source signal aggregates; drift > 0.1% raises a meta-alert | Injected drift (dropped producer) is detected ≤ 24 h and reported; reconciliation report is part of release evidence (PHAROS RFP-14 FR-010) | P1 |
| RFP-18-FR-011 | Air-gap/offline metering: ledger accumulates locally and exports for offline reconciliation | Disconnect drill: events accumulate for ≥ 7 days; export imports to a central ledger without loss or duplication | P2 |
| RFP-18-FR-012 | Meter API for tenants: "what am I using, what will it cost" self-serve view | Tenant user sees current-period meters + projected bill; numbers equal the report endpoint (single source); response p95 ≤ 1 s | P1 |

### 3.1 Principle traceability (master plan §2)

| Requirement group | Principles served |
|---|---|
| FR-001…004 (ledger, meters, published rates, conversion) | **Kill-shot #2 (Price)** — "publish the metering model and the calculator"; anti-principle: no per-seat pricing |
| FR-003 (effective-rate versioning) | Predictability principle: open, published, auditable rates |
| FR-005 (ledger-backed quotas) | Anti-lock-in: enforcement is inspectable code, not a sales lever |
| FR-006…008 (reports, thresholds, calculator) | Kill-shot #2 gate: numbers reconcile (master plan M5 gate ±1%) |
| FR-009 (attribution) | P8/P10 (agent + pack usage accountable), P10 economics of packs |
| FR-010 (reconciliation) | Truth discipline: metering claims must be reproducible by a command |
| FR-011 (offline metering) | P9 (air-gap is a first-class target — billing must work there too) |

---

## 4. Non-Functional Requirements (ISO/IEC 25010)

| ID | Characteristic | Target | Measurement |
|---|---|---|---|
| RFP-18-NFR-001 | Accuracy | Metering accuracy ±1% vs. source signals over a 30-day soak (master-plan M5 gate) | Reconciliation job output (FR-010) |
| RFP-18-NFR-002 | Performance | Meter write path adds ≤ 2 ms p95 per event; ledger queries for a month ≤ 2 s at 10⁸ events (partitioned) | Bench harness |
| RFP-18-NFR-003 | Integrity | Append-only: no update/delete of ledger rows; corrections are signed adjustment entries (audit trail complete) | Tamper tests (direct-DB mutation attempts detected) |
| RFP-18-NFR-004 | Security | Tenant isolation on all reads; rate files signed; labels carry no secrets/PII (ARGUS NFR-003 rule) | Negative tests + label allowlist test |
| RFP-18-NFR-005 | Transparency | Rate model + conversion math public in-repo (Apache-2.0) with worked examples reproducible by a customer | Doc-truth gate covers worked examples (numbers regenerate) |
| RFP-18-NFR-006 | Maintainability | Ledger schema versioned; rate engine is a pure library (no I/O) unit-tested exhaustively | Coverage gate on rate engine ≥ 95% |
| RFP-18-NFR-007 | Compatibility | Existing quota APIs and admin endpoints (`/v1/admin/governance/quotas` surface) preserved | Contract tests on current endpoints |
| RFP-18-NFR-008 | Predictability | Same workload twice → identical bill (determinism property test) | Property-based tests |

---

## 5. Technology Selection

| Concern | Selection | Foundation | Rationale |
|---|---|---|---|
| Meter collection | Existing Prometheus metrics pipeline (ARGUS RFP-15) → metering exporters | CNCF (Prometheus) | No new instrumentation; FORTUNA consumes ARGUS signals. (Prometheus exception justification: shared with ARGUS RFP-15 E15-1) |
| Durable ledger | **Apache Iceberg** table on MinIO/S3 (append-only events) + Postgres for hot aggregates | ASF TLP | **ASF-first choice**: open table format, append-only by construction, time-travel for audits, already in the architecture's storage layer (Iceberg tables read via Trino; MNEMOSYNE RFP-06-FR-010 builds the managed table layer) |
| Hot aggregates / quota state | Postgres (existing `voyant_postgres`) | PostgreSQL license | Transactional checks need row-level consistency; complements Iceberg |
| Rate engine | In-repo pure-Python library (property-tested) | — | The math *is* the product promise (NFR-005); must be small enough to audit |
| Reporting export | CSV + existing PDF engine (`apps/core/lib/pdf_engine.py`) | — | Reuse |
| LLM token sources | Existing `apps/llm_providers` usage passthrough | — | Real signal source |

### Exceptions & why no ASF option qualifies

- **Metering as a product** is domain-specific: no ASF project offers tenant/organization usage accounting with published-rate conversion (FinOps tooling such as OpenCost is Kubernetes-cost scoped; Kubecost et al. are not ASF and not tenant-metered). The ledger + rate engine are small, auditable, and ours.
- **Apache Iceberg (ledger store):** this is the ASF-preferred path and satisfies the policy without exception — append-only events + time travel give auditable re-pricing under effective rate versions (FR-003). *Fallback Exception E18-1* if the standalone footprint cannot sustain Iceberg for the ledger: Postgres partitioned append-only tables with the same schema (still open, still auditable; loses time-travel convenience). Decision gate: M5 soak test; Iceberg retained unless measurements fail.
- **Prometheus-family signals:** consumed via ARGUS RFP-15's Exceptions (E15-1…3); FORTUNA adds no new CNCF dependency beyond what ARGUS already justifies.

---

## 6. Deliverables & Milestones

| Milestone | Deliverable | EW | Dependencies |
|---|---|---|---|
| M5a | Ledger schema + event producers (compute-s, tokens, GB-months) + idempotent writes (FR-001, 002) | 5 | ARGUS RFP-15 M5a (signals), `apps/llm_providers` usage passthrough |
| M5b | Rate model + conversion engine + property tests (FR-003, 004) | 3 | M5a (schema co-design) |
| M5c | Ledger-backed quota enforcement (existing `tenant_quotas.py`/`quotas.py` semantics preserved) (FR-005) | 3 | M5a |
| M5d | Reconciliation + accuracy soak + ±1% gate evidence (FR-010) | 2 | M5a–c; ARGUS RFP-15 meta-alerts |
| M5e | Reports (chargeback/showback) + calculator API + self-serve view (FR-006, 008, 012) | 4 | M5b |
| M6 | Threshold/overage policies + attribution + offline export (FR-007, 009, 011) | 4 | AGORA RFP-17 (pack attribution), PHAROS RFP-14 (evidence bundle), ARTEMIS RFP-16 (edge usage) |

**Total: ≈ 21 engineer-weeks** (17 in M5, 4 in M6). *Smallest module in the series; the risk is not code volume but the ±1% accuracy gate, which is a soak-and-reconcile discipline rather than a feature.*

**Dependency graph (text form):** M5a (ledger + producers) needs ARGUS RFP-15 M5a signals to exist (or ships behind recorded-signal shims); M5b (rates/conversion) is parallel to M5a after schema freeze; M5c (quota backing) needs M5a; M5d (reconciliation soak) is a *duration* dependency — it must start the moment M5a is stable to hit the 30-day gate by M5 exit; M5e needs M5b; M6 items need AGORA RFP-17 (attribution), PHAROS RFP-14 (evidence append), ARTEMIS RFP-16 (edge export). **Critical path:** M5a → M5d-soak-start (time-boxed) → master-plan M5 exit gate (metering ±1%).

---

## 7. Acceptance Test Plan (ISO 29119-flavored)

| Element | Definition |
|---|---|
| Levels | Unit (rate engine, conversion, quota decisions — property tests), integration (producers → ledger → reports), system (30-day soak on the 28-service stack with seeded mixed workloads), acceptance (external reviewer reproduces a worked example from the public rate page) |
| Techniques | Requirements-based (per FR), property-based (determinism, monotonicity, conservation: sum of tenant lines = org total), fault injection (producer drops, double-delivery, clock skew), tamper (direct ledger mutation attempts) |
| Traceability | FR → test IDs; every worked example in docs is generated by the doc-truth gate (NFR-005) |
| Entry criteria | ARGUS M5a signals live; Iceberg-vs-Postgres ledger decision spike complete |
| Exit criteria | All P0 FRs pass; ±1% accuracy sustained over 30-day soak; rate page + calculator + ledger reconcile exactly; metering evidence appended to PHAROS release evidence |
| Regression | Determinism property tests on every rate-engine change; quota contract tests on every `tenant_quotas.py` change |

**Test ID conventions (examples):** `T18-001-04` ledger replay idempotency (FR-001); `T18-002-02` seeded mixed workload ±0.1% meter totals (FR-002); `T18-003-03` effective-rate historical re-pricing (FR-003); `T18-004-01` token→compute conversion vs. hand computation ±1% (FR-004, NFR-001); `T18-005-02` quota decision survives restart (FR-005); `T18-006-01` org rollup = exact tenant sum (FR-006, conservation property); `T18-010-01` injected producer drift detected ≤ 24 h (FR-010).

---

## 8. Out of Scope (Explicit)

- **Invoicing, payments, tax, collections, revenue recognition** — commercial systems integrate via the calculator/report APIs.
- Negotiated enterprise contracts (deviations from published rates are contract-side; the *product* rate stays public).
- Per-seat metering or licensing of any kind (anti-principle).
- Cost optimization recommendations (FinOps advisory) — later ecosystem content, not core.
- Retroactive re-pricing of historical periods (effective-rate rule, FR-003).
- Cryptocurrency/token-billing gimmicks; one currency-of-account, plainly stated.
- Billing-grade metering certification (SOC/ISO audit of metering itself) — evidence is generated (FR-010) but formal attestation is out.

---

## 9. Appendix A — Interfaces

| Interface | Direction | Contract |
|---|---|---|
| Signals | ARGUS RFP-15 → FORTUNA | Metric series + activity records (compute-s sources); meta-alerts consumed from FORTUNA reconciliation |
| Gate evidence | FORTUNA → PHAROS RFP-14 | Metering reconciliation report appended to release evidence bundles (FR-010) |
| Pack attribution | AGORA RFP-17 → FORTUNA | Install/success/popularity events with attribution labels |
| Agent/LLM usage | PYTHIA RFP-09 → FORTUNA | Tool-call + token events (`apps/llm_providers/api.py:337-344` is the first producer) |
| Edge usage | ARTEMIS RFP-16 → FORTUNA | Edge compute-seconds + ingest volumes (offline export, FR-011) |
| Quotas (existing) | Preserved & backed | `apps/core/lib/tenant_quotas.py`, `apps/core/lib/quotas.py`, admin quota endpoints keep contracts (NFR-007) |
| Calculator | FORTUNA → public webpage | Single rate source; property-tested monotonicity (FR-008) |

## 10. Appendix B — Open Questions

1. **Currency-of-account for tokens** — compute-second equivalent is the proposal; alternative is a generic "unit" abstraction. Risk: token→compute conversion is model-dependent (a token on a 70B model ≠ a token on a small model). Proposal: per-model published conversion factors, versioned with rates.
2. **Iceberg ledger vs. Postgres fallback (E18-1)** — decide by M5a soak measurement. Criteria: write throughput ≥ 10k events/s sustained, month-query ≤ 2 s at 10⁸ events on standalone hardware.
3. **Free tier** — does a community/laptop deployment meter at all? Proposal: metering always on (transparency is the demo), zero-rate tier published; never silently off.
4. **Overage policy defaults** — warn/throttle/hard-stop defaults per `QuotaTier` (`tenant_quotas.py:36`); proposal: 80/100/120% with hard-stop overridable by policy.
5. **Billing-period alignment** — calendar month vs. rolling 30 days affects GB-months math. Proposal: calendar month, prorated daily snapshots (GB-month = time-weighted).

---

*End of VOYANT-RFP-18-FORTUNA-V5. Related: RFP-15 ARGUS (signals), RFP-14 PHAROS (evidence), RFP-17 AGORA (attribution), RFP-16 ARTEMIS (edge), RFP-09 PYTHIA (LLM usage), RFP-08 AEGIS (isolation).*
