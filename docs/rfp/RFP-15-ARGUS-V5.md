# VOYANT-RFP-15 — ARGUS, Platform Observability & Ops

**Document ID:** VOYANT-RFP-15-ARGUS-V5
**Status:** Active
**Version:** 5.0.0
**Date:** 2026-12-08
**Series:** Voyant v5 Module RFPs (RFP-13 … RFP-18)
**Compliance:** ISO/IEC/IEEE 29148:2018 · ISO/IEC 25010:2023 · ISO/IEC 29119-x
**Benchmark target:** Palantir Foundry monitoring/alerting views + Apollo Day-2 ops (platform-side), SLO & incident management (FDE ops tradecraft)
**Program plan:** `docs/plans/2026-12-08-VOYANT-V5-OPEN-PALANTIR-MASTER-PLAN.md` (M5 — Ops; OTel observability row, §3.1 L2)

> **Truth discipline:** "Voyant today" cells cite paths verified 2026-12-08. Grafana/OTel configs in `docs/operations/` are **samples, not wired** into `infra/standalone/docker-compose.yml` — this RFP must not claim a running observability stack.

---

## 1. Module Charter

### 1.1 Mission

ARGUS owns the platform's **self-perception**: metrics, logs, traces, health rollups, alerting, SLO management, and incident workflows — presented as health-colored operations surfaces in the dashboard and exported through open telemetry standards so operators can plug Voyant into their existing NOC. Where PHAROS (RFP-14) delivers the fleet, ARGUS proves the fleet is healthy and drives the Day-2 loop: detect → alert → triage → resolve → learn.

### 1.2 Codename rationale

Argus Panoptes, the all-seeing giant with a hundred eyes, never fully asleep: in the Voyant sight/oracle naming strategy he is the watchfulness layer — every service under continuous observation, every closure of an eye (a dropped signal) visible as a gap.

### 1.3 Boundaries

| In scope | Out (delegated) |
|---|---|
| Metrics registry, collection, export; health rollups; colored ops views | Fleet deployment & rollout gates → **PHAROS RFP-14** |
| Alert rules, routing, integrations (PagerDuty/Slack/email/webhook) | Business KPI analytics → analysis apps |
| SLO/error-budget management; burn-rate alerting | LLM/agent evals observability → **PYTHIA RFP-09** (agent signals) + **CRUCIBLE RFP-10** (eval scores) — consumed here |
| Incident workflow: declare → mitigate → postmortem; runbook links | On-call staffing/paging policy content → operator-owned |
| Log aggregation surface (search + tail) within the existing footprint | Long-term trace storage architecture (sampling policy v1) |

---

### 1.4 Success metrics (module-level)

| Metric | Target | Gate |
|---|---|---|
| Alert detect-to-notify | ≤ 60 s p95 | NFR-001 |
| Alert delivery success over 30-day soak | ≥ 99% | NFR-002 |
| False pages at stated noise profile | ≤ 1/week | §7 exit |
| Sample configs validated in CI | 100% of `docs/operations/` artifacts | NFR-006 |
| Fault-injection suite coverage | All 28 services killable + observable | M5b |

---

## 2. Palantir Benchmark — Function-by-Function

| # | Palantir implementation | Voyant today (file:line evidence) | Gap |
|---|---|---|---|
| 59a | Platform monitoring views: service/health/throughput dashboards | Real metrics machinery: Prometheus registry with mode gating (`apps/core/lib/metrics.py:27` `REGISTRY, Counter, Gauge, Histogram`; `init_metrics()` :168; `record_job`/`record_dependency`/`record_kpi_*` :231-381) and worker-side registry (`apps/core/lib/monitoring.py:1-30`, `MetricsRegistry` with `voyant_activity_*` metrics; worker metrics server `apps/worker/worker_main.py:120-121`). UI: alerting + drift views (`dashboard/src/views/view-alerting.ts`, `view-drift.ts`) but no fleet/health monitoring surface; Grafana sample (`docs/operations/grafana_dashboard_example.json`) not wired | Partial |
| 59b | Alerting integrations: PagerDuty, Slack, email | Real alert engine: `AlertRule` (`apps/core/alerting.py:29`), `AlertNotification` (:145), channel dispatch for **webhook + email** (engine delivery :538-611). No PagerDuty/Slack native integrations | Partial |
| 59c | Health-colored platform ops (green/amber/red across the estate) | Dependency up/down recording (`apps/core/lib/metrics.py:255` `record_dependency`) and service status surfaces (`dashboard/src/views/view-dashboard.ts` service list; `saas-status-dot`-style primitives in `dashboard/src/components/`). No unified health rollup model or color-propagation rules | Partial |
| 70a | Day-2 operations: backup/restore/rotate/doctor as product surface | Real ops tooling: `scripts/ops/voyant.sh` (`bootstrap`/`backup`/`restore`/`secrets`/`rotate`/`doctor`/`status`), `scripts/ops/backup-cron.sh`, `scripts/ops/RUNBOOK.md`. CLI-invoked, not surfaced as in-platform ops workflows | Partial |
| 70b | SLO management: error budgets, burn-rate alerting, SLO dashboards | None. No SLO objects, no error-budget computation, no burn-rate windows | Missing |
| 70c | Incident workflows: declare, assign, mitigate, timeline, postmortem | Approvals app exists (`apps/approvals/`, `dashboard/src/views/view-approvals.ts`) and notifications (`apps/notifications/`) but no incident model, timeline, or postmortem artifact | Missing |

**Tally: Have 0 · Partial 4 · Missing 2.**

### 2.1 Verified evidence inventory (2026-12-08)

- **Metrics (384 lines, `apps/core/lib/metrics.py`):** `prometheus_client` `REGISTRY/Counter/Gauge/Histogram` (:27); mode-gated creation `_create_basic_metrics` / `_create_full_metrics` (:77, :100) selected by `init_metrics(mode)` (:168); `record_job` (:231), `record_duration` (:242), `record_dependency` (:255), KPI/drift/quality/ingest recorders (:278-381), `set_artifact_size` (:348), `set_duckdb_queue_length` (:359); `reset_metrics()` (:45) confirms **ephemeral** counters (no durable ledger — FORTUNA RFP-18's premise).
- **Worker-side registry (`apps/core/lib/monitoring.py`, 62 lines):** singleton `MetricsRegistry` with `voyant_activity_executions_total`, `voyant_activity_duration_seconds` etc.; metrics server started in `apps/worker/worker_main.py:120-121` (`settings.worker_metrics_port`).
- **Alerting (1,143 lines, `apps/core/alerting.py`):** `AlertRule` (:29), `AlertNotification` (:145); delivery engine for `webhook` + `email` channels (:538-611) with retry; rule conditions documented as JSON channel targets (:78-79).
- **UI:** `dashboard/src/views/view-alerting.ts`, `view-drift.ts`, `view-dashboard.ts` (service status list); ops primitives in `dashboard/src/components/` (status-dot/metric-card classes).
- **Samples (NOT wired):** `docs/operations/grafana_dashboard_example.json`, `docs/operations/OTEL_COLLECTOR_SAMPLE.yaml` — no observability service appears in `infra/standalone/docker-compose.yml` (28-service inventory verified).

---

## 3. Functional Requirements

| ID | Requirement | Acceptance Criteria (testable) | Pri |
|---|---|---|---|
| RFP-15-FR-001 | Unified metrics pipeline: all services export Prometheus metrics; OTel traces emitted on write paths | All 28 compose services declare metrics endpoints or an explicit opt-out; one scrape config discovers them; a synthetic request appears in both Prometheus and the trace backend | P0 |
| RFP-15-FR-002 | Health rollup model: every service/dependency maps to green/amber/red with defined rules | Seeded failure (kill a dependency) flips the rollup within 60 s; rules documented and versioned; rollup exposed via API + dashboard view | P0 |
| RFP-15-FR-003 | Alert rules on metrics, logs, and health transitions with severity and dedup | A rule fires once per incident window (dedup proven with repeated triggers); state transitions (firing→resolved) recorded on `AlertNotification` | P0 |
| RFP-15-FR-004 | Alert integrations: email + webhook (existing) plus **PagerDuty** and **Slack** natively | Delivery tests against sandbox endpoints succeed for all four; retries with backoff; failures surfaced as meta-alerts (alerting on alerting) | P0 |
| RFP-15-FR-005 | SLO objects: SLI definition, target, window, error-budget computation | An SLO created against a real metric (e.g., API availability) computes budget consumption matching a hand calculation to ±0.1%; dashboards show budget + burn rate | P1 |
| RFP-15-FR-006 | Burn-rate alerting (fast + slow windows) | Multi-window multi-burn-rate alert fires in the fast window during a 10× error burst and in the slow window during a sustained 2× degradation; no fire during normal noise profile | P1 |
| RFP-15-FR-007 | Incident workflow: declare from an alert, assign, timeline, mitigate, resolve, postmortem template | One alert → one incident round-trip; timeline entries immutable; postmortem renders via `apps/core/lib/pdf_engine.py`; links to RUNBOOK.md sections | P1 |
| RFP-15-FR-008 | Ops surface: backup/restore/doctor/rotate executable and monitorable from the dashboard | Each `voyant.sh` op invokable via API with progress + result recorded; doctor findings map to health rollup entries | P1 |
| RFP-15-FR-009 | Log surface: centralized search + live tail for all services, with tenant-safe access | Query returns seeded log lines within 5 s from ≥3 services; a non-privileged user cannot read other-tenant log fields (negative test) | P1 |
| RFP-15-FR-010 | Standards export: metrics/traces/logs leave via OTel Collector config validated in `docs/operations/OTEL_COLLECTOR_SAMPLE.yaml` and wired by default | `docker compose up` with the observability profile collects from all services into a collector; sample config compiles and passes a config-lint test in CI | P0 |
| RFP-15-FR-011 | Agent/LLM observability: tool-call latency, token usage, eval scores as first-class signals | Signals emitted by PYTHIA RFP-09 (tool calls, tokens) and CRUCIBLE RFP-10 (eval scores) endpoints appear in the metrics pipeline with stable names; dashboards chart them | P2 |
| RFP-15-FR-012 | Capacity signals: queue depth, storage growth, quota proximity feed ops views | `set_duckdb_queue_length` (`apps/core/lib/metrics.py:359`) and artifact sizes (:348 `set_artifact_size`) charted; quota proximity sourced from FORTUNA RFP-18 | P2 |

### 3.1 Principle traceability (master plan §2)

| Requirement group | Principles served |
|---|---|
| FR-001, 010 (OTel wiring, open standards) | Sovereignty: vendor-neutral telemetry, operator-owned NOC; P9 |
| FR-002, 003, 004 (health, alerts, integrations) | P9 (Day-2 as product); anti-principle boundary: this is *ops* observability — computed lineage stays FATES RFP-07 ("not scraped from logs") |
| FR-005, 006 (SLO, burn rates) | P9 rollout gates for PHAROS RFP-14 (FR-011 there) |
| FR-007, 008 (incidents, ops surface) | P9 ("no deployment requires a Voyant engineer on-site" — self-diagnosis via `doctor`) |
| FR-009 (logs, tenant-safe) | P5 (security travels with the data) |
| FR-011 (agent/LLM signals) | P8 (evals as unit tests — scores visible in ops) |

---

## 4. Non-Functional Requirements (ISO/IEC 25010)

| ID | Characteristic | Target | Measurement |
|---|---|---|---|
| RFP-15-NFR-001 | Performance — time behavior | Alert detect-to-notify ≤ 60 s p95; dashboard rollup refresh ≤ 10 s; metric scrape overhead ≤ 2% CPU per service | Timing harness + resource probes |
| RFP-15-NFR-002 | Reliability | Observability outage must not block business paths (metrics emission is fail-open); alert delivery ≥ 99% over a 30-day soak with retry | Chaos test (collector down) + delivery ledger |
| RFP-15-NFR-003 | Security | No secrets in metrics labels/log fields (label allowlist enforced); tenant isolation on logs/incidents; audit on alert-rule mutation | Negative tests + `apps/governance` policy checks |
| RFP-15-NFR-004 | Compatibility | Pure Prometheus + OTel wire formats; runs against existing `prometheus_client` instrumentation without app rewrites | Drop-in conformance: current `metrics.py` counters scrape unchanged |
| RFP-15-NFR-005 | Maintainability | Alert rules and SLOs are declarative (YAML/JSON) versioned in Git; drift detectable | Rule import/export round-trip test |
| RFP-15-NFR-006 | Operability | Sample configs in `docs/operations/` are CI-validated (lint + schema) on every change | Doc-truth gate extension (`.github/workflows/ci.yml:67-91`) |
| RFP-15-NFR-007 | Resource footprint | Observability profile adds ≤ 15% memory to the 28-service standalone stack | Compose profiling measurement |
| RFP-15-NFR-008 | Accessibility | Health-colored views carry non-color encodings (icons/labels) per WCAG (dashboard e2e `dashboard/e2e/wcag.spec.ts` extended) | Automated + manual a11y checks |

---

## 5. Technology Selection

| Concern | Selection | Foundation | Rationale |
|---|---|---|---|
| Metrics | **Prometheus** (+ `prometheus_client` already in `apps/core/lib/metrics.py`) | CNCF graduated | De-facto standard; already instrumented. **Exception E15-1** |
| Dashboards | **Grafana** (sample already in `docs/operations/grafana_dashboard_example.json`) | CNCF-adjacent (Grafana Labs, AGPL-3.0) | Fastest path to operator-grade dashboards. **Exception E15-2** |
| Traces/logs | **OpenTelemetry** Collector (`docs/operations/OTEL_COLLECTOR_SAMPLE.yaml`) | CNCF | Vendor-neutral telemetry; one pipeline for all signals. **Exception E15-3** |
| Alert routing | In-repo engine (`apps/core/alerting.py`) + native PagerDuty/Slack adapters | — | Existing engine is real; adapters are thin HTTP clients |
| SLO engine | In-repo SLO objects over PromQL-computed SLIs | — | No ASF SLO engine; small, auditable, and aligned with FORTUNA RFP-18 accounting |
| Log store | Existing Elasticsearch service in `infra/standalone/docker-compose.yml` (`voyant_elasticsearch`) | Elastic License (existing dep) | Already deployed; avoid new footprint |

### Exceptions & why no ASF option qualifies

- **E15-1/E15-2/E15-3 (Prometheus / Grafana / OpenTelemetry):** these three are the industry-standard, vendor-neutral observability stack; the codebase is already instrumented with `prometheus_client` and ships collector/dash samples. The serious ASF alternative is **Apache SkyWalking** (ASF TLP: APM + metrics + traces + UI + alerting in one system — notably, `apps/core/lib/skywalking.py` already references it). SkyWalking is evaluated and **held as an optional ASF-native backend**, not the default, because: (a) its collector/data model is heavier and Java-centric relative to our Python/Temporal footprint; (b) Prometheus/OTel wire formats are what operators' existing NOCs consume — "deployment is a product" (P9) requires meeting operators where they are; (c) re-instrumenting 28 services and 2,358 tests' worth of assertions for SkyWalking's model is weeks of work with zero product differentiation. Where a customer mandates ASF-only telemetry, the SkyWalking path is documented and supported via the OTel bridge (SkyWalking accepts OTLP).
- **PagerDuty/Slack adapters:** no ASF project provides these vendor APIs' client semantics; thin in-repo HTTP adapters (Apache-2.0, our code) are the ASF-compatible answer — the integration surface itself is the vendors', not a technology choice.

---

## 6. Deliverables & Milestones

| Milestone | Deliverable | EW | Dependencies |
|---|---|---|---|
| M5a | OTel wiring end-to-end + observability compose profile + CI config-lint (FR-001, 010) | 5 | None (foundational) |
| M5b | Health rollup model + colored ops surface in dashboard (FR-002, 012) | 4 | M5a; PHAROS RFP-14 inventory API (informal) |
| M5c | Alerting v2: dedup, state machine, PagerDuty + Slack adapters, meta-alerts (FR-003, 004) | 5 | M5a |
| M5d | SLO objects + burn-rate alerting + dashboards (FR-005, 006) | 5 | M5a; PHAROS RFP-14 gate queries (consumer side) |
| M5e | Incident workflow + postmortem artifacts + ops surface (FR-007, 008) | 6 | M5c; existing `scripts/ops/voyant.sh` semantics |
| M5f | Log surface (search + tail) + tenant-safe access (FR-009) | 4 | AEGIS RFP-08 (permission model) |
| M6 | Agent/LLM signal conventions + quota-proximity views (FR-011, 012) | 3 | PYTHIA RFP-09, FORTUNA RFP-18 |

**Total: ≈ 32 engineer-weeks** (29 in M5, 3 in M6). *M5 budget (56 ew) is shared with PHAROS RFP-14 and FORTUNA RFP-18; ARGUS M5a is the first dependency in that cluster and unblocks PHAROS gates.*

**Dependency graph (text form):** M5a (OTel wiring) is the root of the M5 ops cluster — PHAROS RFP-14 gates (its FR-011) and FORTUNA RFP-18 producers both consume its signals. M5c (alerting v2) and M5d (SLO) are parallel after M5a; M5e (incidents) needs M5c; M5f (logs) needs AEGIS RFP-08 permissions; M6 signals need PYTHIA RFP-09 conventions and FORTUNA RFP-18 quota proximity. **Critical path:** M5a → M5d → PHAROS promotion gates.

---

## 7. Acceptance Test Plan (ISO 29119-flavored)

| Element | Definition |
|---|---|
| Levels | Unit (rule evaluator, burn-rate windows, dedup state machine), integration (adapters vs. sandbox endpoints, scrape conformance), system (soak on the 28-service stack with fault injection), acceptance (incident drill end-to-end with on-call simulation) |
| Techniques | Requirements-based (per FR), fault injection (kill services, saturate queues, drop collector), statistical (burn-rate false-positive budget ≤ 1 page/week at stated noise profile), security (tenant isolation negative tests) |
| Traceability | FR → test IDs; alert rules/SLOs versioned so fixtures ship with the tests |
| Entry criteria | M5a OTel profile green in nightly; baseline noise profile recorded over 7 days |
| Exit criteria | All P0 FRs pass; ≥ 30-day soak with delivery ≥ 99%; false-page budget met; doc samples CI-linted |
| Regression | Fault-injection suite nightly; WCAG e2e extended to new ops views |

**Test ID conventions (examples):** `T15-001-02` synthetic request visible in Prometheus + trace backend (FR-001); `T15-002-01` dependency-kill flips rollup ≤ 60 s (FR-002); `T15-004-05` Slack adapter delivery + retry (FR-004); `T15-006-03` fast-window burn-rate fire on 10× burst (FR-006); `T15-007-01` alert→incident round-trip with immutable timeline (FR-007); `T15-010-01` collector config-lint in CI (FR-010, NFR-006).

---

## 8. Out of Scope (Explicit)

- Building a metrics/trace storage engine (Prometheus/OTel backends are consumed, not reimplemented).
- On-call scheduling and paging policy management (PagerDuty-side).
- Cost of observability backends for customers (bring-your-own NOC is the model).
- Distributed tracing auto-instrumentation for every third-party library (we instrument our write paths first).
- Replacing Django admin logging or Python logging semantics.
- Mobile ops apps.

---

## 9. Appendix A — Interfaces

| Interface | Direction | Contract |
|---|---|---|
| Rollout gates | ARGUS → PHAROS RFP-14 | SLO error-budget + health rollup queries (constraint engine, FR-011 there) |
| Fleet audit | PHAROS → ARGUS | Promotion/apply/rollback immutable records (incident timeline evidence) |
| Metering bridge | ARGUS → FORTUNA RFP-18 | Raw metric series (compute-seconds, queue depth, artifact sizes) consumed by metering |
| Agent/LLM signals | PYTHIA RFP-09 → ARGUS | Named conventions: tool-call latency, tokens, eval scores (FR-011) |
| Governance | ARGUS → AEGIS RFP-08 | Permission checks on logs/incidents; secret-avoidance policy on labels |
| Ops semantics | ARGUS wraps | `scripts/ops/voyant.sh` + `scripts/ops/RUNBOOK.md` (existing behavior preserved) |
| UI primitives | ARGUS → `dashboard/src/components/` | Health dots/cards reuse existing primitives (NFR-008 non-color encoding added) |

## 10. Appendix B — Open Questions

1. **Grafana license** — AGPL-3.0 is not ASF-compatible for *distribution inside* our stack. Options: (a) document Grafana as an optional operator-side integration (default: our dashboard's ops views), (b) accept AGPL as an Exception with clear boundary (separate container, unmodified). Proposal: (a) default, (b) documented. Decide before M5b.
2. **Log store future** — Elasticsearch (`voyant_elasticsearch`) is Elastic License; an ASF path (e.g., Apache Solr/Lucene, or ClickHouse-adjacent) may matter for the EU-sovereign story. Spike (1 ew) at M6; not on the critical path.
3. **SkyWalking depth** — how much support for the ASF-only telemetry mode do we commit to? Proposal: OTel-bridge documentation only, no dedicated QA matrix until a customer requires it.
4. **Incident model tenancy** — incidents are platform-level or tenant-level? Proposal: tenant-scoped with platform-level rollups (matches `TenantModel` patterns elsewhere).
5. **SLO defaults** — which SLOs ship pre-configured for the 28-service stack? Proposal: API availability + ingest freshness + job success-rate as system SLOs (draft owned by this RFP, ratified at M5d).
6. **Function-number reconciliation** — this RFP splits benchmark function #59 into 59a–59c and #70 into 70a–70c per the module split in the program brief; RFP-07 FATES claims the #56–59 inventory range. Confirm the split (ops-observability vs. data-health observability) in the series-wide numbering reconciliation noted in RFP-06.

---

*End of VOYANT-RFP-15-ARGUS-V5. Related: RFP-14 PHAROS (fleet), RFP-18 FORTUNA (metering), RFP-09 PYTHIA (agent signals), RFP-08 AEGIS (access), RFP-16 ARTEMIS (edge telemetry).*
