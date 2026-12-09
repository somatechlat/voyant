# VOYANT-RFP-14 — PHAROS, Delivery & Fleet

**Document ID:** VOYANT-RFP-14-PHAROS-V5
**Status:** Active
**Version:** 5.0.0
**Date:** 2026-12-08
**Series:** Voyant v5 Module RFPs (RFP-13 … RFP-18)
**Compliance:** ISO/IEC/IEEE 29148:2018 · ISO/IEC 25010:2023 · ISO/IEC 29119-x
**Benchmark target:** Palantir Apollo + FedStart + edge fleet management
**Program plan:** `docs/plans/2026-12-08-VOYANT-V5-OPEN-PALANTIR-MASTER-PLAN.md` (M5 — Delivery; principle P9 "deployment is a product")

> **Truth discipline:** "Voyant today" cells cite paths verified 2026-12-08. There is **no continuous delivery** in the repo today — `.github/workflows/ci.yml` builds images (job `docker`, :117) but never deploys. Nothing in this RFP may claim otherwise.

---

## 1. Module Charter

### 1.1 Mission

PHAROS makes **deployment a product**: continuous delivery of signed Voyant artifacts to cloud, on-prem, Kubernetes, and **air-gapped** environments through pull-based agents, release channels, and promotion gates — plus the Day-2 fleet operations (discovery, health, rollback) and an accreditation-as-a-service pattern in which the compliance artifact set is generated from the same release manifest that ships the software. Apollo is Palantir's "least-known but most critical moat"; PHAROS exists to make that moat an open commodity (master plan §1.1.5, P9).

### 1.2 Codename rationale

The Pharos of Alexandria was the lighthouse: a fixed, trusted beacon that told every ship exactly where it stood and where the harbor was. In the Voyant sight/oracle naming strategy, PHAROS is the beacon each deployment steers by — channels, signatures, and manifests are the light; the fleet is the sea.

### 1.3 Boundaries

| In scope | Out (delegated) |
|---|---|
| Release channels, promotions, constraints, environment-aware rollout (dev/test/prod) | Build contents & SBOM generation format → supply-chain tooling (this RFP consumes) |
| Pull-based deployment agents (cloud, on-prem, air-gapped bundles) | Runtime app governance → **AEGIS RFP-08** |
| Signed artifacts & verification (fleet-wide) | App-level bundle signing semantics → **AGORA RFP-17** (interface) |
| Auto-discovery of deployed assets; Day-2 ops (backup/restore/doctor/rollback) | Observability signals & alerting → **ARGUS RFP-15** |
| Accreditation-as-a-service (FedStart-class compliance artifacts) | Metering of fleet resources → **FORTUNA RFP-18** |
| Edge fleet profile (SWaP targets) at the delivery layer | Edge inference runtime & micro-ontology → **ARTEMIS RFP-16** |

---

### 1.4 Success metrics (module-level)

| Metric | Target | Gate |
|---|---|---|
| Air-gapped install + upgrade + rollback from media | All 3 pass on isolated hardware | Master-plan M5 exit |
| Tampered artifacts applied | 0 of ≥ 20 tamper variants | M5a/M5c |
| Auto-rollback on health-gate failure | ≤ 5 minutes | M5e |
| Deployments requiring a Voyant engineer on-site | **0** (P9) | Continuous |
| Routine upgrade unavailability | ≤ 60 s API, zero data loss | NFR-002 |

---

## 2. Palantir Benchmark — Function-by-Function

| # | Palantir implementation | Voyant today (file:line evidence) | Gap |
|---|---|---|---|
| 68 | Apollo: continuous delivery to cloud / on-prem / **air-gapped**, with release channels, promotions, and constraints | Reproducible multi-environment assets only: 28-service compose (`infra/standalone/docker-compose.yml`, services verified incl. `voyant_api`, `voyant_worker`, `voyant_kafka`, `voyant_temporal`, `voyant_mqtt`, `voyant_cdc_capture`, `voyant_windowed_aggregation`), k8s manifests (`infra/standalone/k8s/*.yaml`, 11 files), Helm charts (`infra/standalone/helm/{voyant-udb,udb-api}`), Soma-stack mode (`infra/integrated/docker-compose.yml`). CI builds images (`.github/workflows/ci.yml:117`) — **no CD, no channels, no air-gap bundle generator** | Partial |
| 69 | Pull-based deployment with cryptographically signed artifacts | Ops script covers manual lifecycle (`scripts/ops/voyant.sh`: `bootstrap`, `backup`, `restore`, `secrets`, `rotate`, `doctor`, `status` case arms) — push/manual, unsigned transport. Signature machinery exists only for capsule bundles (SHA-256 content hash: `apps/capsules/services/capsule_core.py:47-56`) | Missing |
| 70 | Auto-discovery of deployed assets + Day-2 operations | Day-2 ops real: backup/restore/doctor (`scripts/ops/voyant.sh`, `scripts/ops/backup-cron.sh`, `scripts/ops/RUNBOOK.md`). Service registry exists at app level (`apps/discovery/models.py:10` `ServiceDefinition`, `apps/discovery/api.py:221` `register_service`) but no fleet auto-discovery of installed releases | Partial |
| 71 | FedStart: accreditation-as-a-service — compliance evidence generated as a byproduct of the delivery pipeline | Nothing. No compliance artifact generation, no release→evidence mapping | Missing |
| 73 | Environment-aware rollout: dev/test/prod with promotion gates and constraint sets | Single-environment manifests; k8s `namespace.yaml` + `network-baseline.yaml` hint at environment separation but no promotion model, no gates | Missing |

**Tally: Have 0 · Partial 2 · Missing 3.**

### 2.1 Verified evidence inventory (2026-12-08)

- **Compose topology (28 services, `infra/standalone/docker-compose.yml`):** `voyant_api`, `voyant_worker`, `voyant_dashboard`, `voyant_postgres`, `voyant_redis`, `voyant_minio` (+ `voyant_minio_init`), `voyant_milvus`, `voyant_elasticsearch`, `voyant_kafka`, `voyant_etcd`, `voyant_trino`, `voyant_temporal` (+ `voyant_temporal_ui`), `voyant_spicedb`, `voyant_keycloak`, `voyant_vault`, `voyant_mqtt` (+ `voyant_mqtt_bridge`), `voyant_searxng`, `voyant_flaresolverr`, `voyant_browserless`, `voyant_flink_jobmanager` (+ `voyant_flink_taskmanager`), `voyant_datahub_gms` (+ `voyant_datahub_frontend`, opt-in profile `datahub`), `voyant_cdc_capture` + `voyant_windowed_aggregation` (opt-in profile `streaming-jobs`, compose :830-903).
- **Kubernetes:** 11 manifests in `infra/standalone/k8s/` (`namespace.yaml`, `voyant-namespace.yaml`, `network-baseline.yaml`, `postgres.yaml`, `redis.yaml`, `kafka.yaml`, `airbyte.yaml`, `ingress.yaml`, `udb-api.yaml`, `voyant-core.yaml`, `duckdb-artifacts-pvc.yaml`).
- **Helm:** `infra/standalone/helm/{voyant-udb,udb-api}`. **Alternate mode:** `infra/integrated/docker-compose.yml` (Soma-stack integration), `infra/standalone/Tiltfile` (dev loop).
- **Ops:** `scripts/ops/voyant.sh` case arms `bootstrap` / `backup` / `restore` / `secrets` / `rotate` / `doctor` / `status`; `scripts/ops/backup-cron.sh`; `scripts/ops/RUNBOOK.md`.
- **CI (`.github/workflows/ci.yml`):** jobs `lint` (:10), `test` (:25, coverage), `security` (:51), `doc-truth` (:67, OpenAPI regeneration + doc count checks), `e2e` (:95, Bun/Playwright), `docker` (:117, image build). **No deploy/CD workflow exists in `.github/workflows/`.**

---

## 3. Functional Requirements

| ID | Requirement | Acceptance Criteria (testable) | Pri |
|---|---|---|---|
| RFP-14-FR-001 | Release manifest: every deployable unit is described by a signed manifest (services, images, digests, config schema, migrations) | `voyant release manifest` emits the manifest for the current tree; manifest verifies against its signature; every one of the 28 compose services is represented or explicitly excluded with reason | P0 |
| RFP-14-FR-002 | Release channels (edge/beta/stable) with promotion rules and constraint sets | An artifact promoted beta→stable records actor+time+constraints satisfied; promotion blocked when constraints fail (simulated: broken health check) with a logged refusal | P0 |
| RFP-14-FR-003 | Pull-based deployment agent installs/upgrades from a channel without inbound access | Fresh target VM with outbound-only network reaches desired state from `stable`; agent polls, fetches, verifies, applies; no inbound ports opened (verified by firewall config in test harness) | P0 |
| RFP-14-FR-004 | All artifacts are signed and verified before apply; tampered artifacts are refused and reported | Flip one byte in an image bundle → agent refuses, emits security event to ARGUS RFP-15 pipeline, cluster unchanged (state hash equal before/after) | P0 |
| RFP-14-FR-005 | Air-gap bundle: complete offline install/upgrade/rollback from portable media | On a network-isolated machine, install, upgrade N→N+1, and rollback N+1→N from media only; all three succeed and `doctor` reports healthy | P0 |
| RFP-14-FR-006 | Environment-aware rollout: dev/test/prod profiles with independent channels and gates | Same artifact version flows dev→test→prod; prod promotion requires passing constraint set (health + migration dry-run + ARGUS SLO gate hook); audit trail complete per promotion | P0 |
| RFP-14-FR-007 | Auto-discovery: deployed agents self-register their inventory (versions, services, resources) | Agent registration endpoint records inventory; fleet view lists every deployed asset with version + health; decommissioned nodes age out | P1 |
| RFP-14-FR-008 | Day-2: backup/restore/doctor/secrets-rotate run against remote fleets via the agent | Each `voyant.sh` op has an equivalent agent-invoked operation; restore drill on a fresh node reproduces service state (row-count + health check) | P1 |
| RFP-14-FR-009 | Rollback: failed rollout auto-rolls back on health gate failure | Injected failure (bad config) triggers health gate → automatic rollback within 5 minutes → original version serving; incident emitted to ARGUS RFP-15 | P1 |
| RFP-14-FR-010 | Accreditation-as-a-service: each release generates a compliance artifact bundle (SBOM, signatures, test evidence, config baseline, change log) | `voyant release evidence` emits a bundle whose contents hash-verify and map 1:1 to release manifest entries; bundle renders as a human-readable accreditation dossier (PDF via existing `apps/core/lib/pdf_engine.py`) | P1 |
| RFP-14-FR-011 | Constraint engine: rollout gates are declarative (health, SLO, change-freeze windows, migration state) | A gate defined in manifest YAML evaluates against live signals and blocks/releases a promotion deterministically; every evaluation logged | P1 |
| RFP-14-FR-012 | Edge fleet profile: reduced-footprint deployment profile for SWaP targets (subset of services) | Edge profile manifest deploys the reduced set (API subset + MQTT + edge runtime hooks for ARTEMIS RFP-16) on a constrained VM (≤ 2 vCPU / 4 GB) and passes `doctor` | P2 |
| RFP-14-FR-013 | Multi-tenancy of fleets: one control plane manages multiple isolated target environments | Two target environments managed concurrently from one channel config with strict artifact/config isolation (no cross-tenant config leakage — negative test) | P2 |

### 3.1 Principle traceability (master plan §2)

| Requirement group | Principles served |
|---|---|
| FR-001…006 (manifests, channels, pull agent, signing, air-gap) | P9 (deployment is a product); sovereignty: air-gap-first by construction |
| FR-004, 010 (signing, evidence) | Anti-lock-in: auditable supply chain; P9 ("no deployment requires a Voyant engineer on-site") |
| FR-007…009 (discovery, Day-2, auto-rollback) | P9; ARGUS P-observability loop |
| FR-010 (accreditation artifacts) | P9 + anti-principle: security/compliance never an "enterprise edition" upsell |
| FR-011 (constraint engine) | P9 promotions with declared, inspectable gates (Apollo parity, open) |
| FR-012, 013 (edge profile, multi-fleet) | P9 (laptop → sovereign cloud → air-gapped facility on the same artifacts) |

---

## 4. Non-Functional Requirements (ISO/IEC 25010)

| ID | Characteristic | Target | Measurement |
|---|---|---|---|
| RFP-14-NFR-001 | Security — authenticity | 100% of applied artifacts signature-verified; 0 tampered artifacts applied in red-team test set (≥20 tamper variants) | Tamper test-suite results in release evidence |
| RFP-14-NFR-002 | Reliability — availability | Upgrade of a 28-service deployment causes ≤ 60 s API unavailability (rolling) and zero data loss (row-count + checksum probes) | Upgrade drill in CI-adjacent nightly |
| RFP-14-NFR-003 | Reliability — recoverability | RPO ≤ 24 h (default backup cadence, `scripts/ops/backup-cron.sh`); RTO ≤ 2 h for single-node restore | Timed restore drill |
| RFP-14-NFR-004 | Performance efficiency | Pull agent detects a new stable release ≤ 5 min after promotion (poll interval configurable); apply of a routine upgrade ≤ 15 min | Timing logs from agent runs |
| RFP-14-NFR-005 | Maintainability | Manifest schema is versioned; agent ≥ 1 minor version backward compatible with control plane | Compatibility matrix test |
| RFP-14-NFR-006 | Portability | Same artifact set runs on docker-compose, Helm/k8s, and air-gap media; environment differences expressed only in profiles | Tri-environment conformance suite |
| RFP-14-NFR-007 | Auditability | Every promotion/apply/rollback is an immutable audit record (actor, artifact digest, gate results) | Audit log completeness check (ARGUS RFP-15 consumes) |
| RFP-14-NFR-008 | Operability | `doctor` covers ≥ 90% of RUNBOOK failure modes enumerated in `scripts/ops/RUNBOOK.md` | Failure-mode → doctor-check traceability table |

---

## 5. Technology Selection

| Concern | Selection | Foundation | Rationale |
|---|---|---|---|
| Pull-based CD | **Argo CD** (or Flux where footprint-constrained) | CNCF graduated/incubating | Industry-standard GitOps pull model. **Exception E14-1** |
| Artifact signing/verification | **Sigstore** (cosign) + **TUF** for update metadata | CNCF / Linux Foundation | De-facto standard for artifact signing + resilient key rotation. **Exception E14-2** |
| Container orchestration | **Kubernetes** (existing `infra/standalone/k8s/`) + Helm | CNCF graduated | Already shipped; the only production-grade fleet substrate. **Exception E14-3** |
| Compliance artifacts | CycloneDX SBOM + existing CI evidence (test/coverage/doc-truth outputs from `.github/workflows/ci.yml`) | Apache-2.0 / OWASP | ASF-compatible; consumed, not reinvented |
| Release manifest format | Custom YAML schema over OCI references (digests) | — | Thin layer; storage via OCI registry (see E14-4) |
| Artifact transport | OCI registry (Harbor or distribution) | CNCF | See E14-4 |
| Air-gap media | Deterministic bundle generator (in-repo script) writing to disk/USB with TUF metadata | — | No existing tool composes our service set; thin custom layer over signed OCI layout |

### Exceptions & why no ASF option qualifies

- **E14-1 (Argo CD/Flux):** the ASF has **no** continuous-delivery/GitOps project. Apache Airflow/DolphinScheduler schedule jobs, not reconcile fleets; Apache Brooklyn (see below) provisions applications but does not deliver signed release channels. Adopting a CNCF standard is faster and better than building a reconciler from scratch.
- **E14-2 (Sigstore/TUF):** no ASF project provides keyless/rotating artifact signing with a resilient update-metadata framework. The ASF-adjacent alternative (roll our own with OpenSSL primitives) is measurably worse for key rotation and offline verification — precisely the air-gap requirement.
- **E14-3 (Kubernetes):** no ASF project orchestrates container fleets. **Apache Brooklyn evaluated and rejected:** it is an active ASF TLP (board report 2025-08-20 notes "low activity") with a genuinely relevant model — declarative application blueprints, placement policy, Day-2 effector calls — but (a) its abstraction is *blueprint-driven provisioning*, not *signed-artifact delivery with channels*; (b) its low release cadence and small community risk a critical-path dependency; (c) it cannot target the CNCF ecosystem our k8s/Helm assets already serve. Brooklyn's placement/policy model will be **referenced** in FR-011 constraint-engine design (design input, not a dependency).
- **E14-4 (OCI registry, Harbor/distribution):** no ASF registry exists for generic signed OCI artifacts with retention/replication; Apache Archiva is a Maven-centric repository manager and was retired to the Attic (2024-02). OCI Distribution is the open spec; using it avoids lock-in despite the CNCF home.

---

## 6. Deliverables & Milestones

| Milestone | Deliverable | EW | Dependencies |
|---|---|---|---|
| M5a | Release manifest + signing + `voyant release` CLI commands (FR-001, 004) | 8 | Supply-chain tooling (SBOM); AGORA RFP-17 (shared signing primitives) |
| M5b | Channels, promotions, constraint engine, env profiles dev/test/prod (FR-002, 006, 011) | 8 | ARGUS RFP-15 (SLO gate signals) |
| M5c | Pull agent + first-run provisioning (FR-003) incl. cloud/on-prem conformance | 10 | M5a/M5b |
| M5d | Air-gap bundle generator + offline install/upgrade/rollback (FR-005) | 8 | M5c |
| M5e | Fleet auto-discovery + Day-2 agent ops + auto-rollback (FR-007…009) | 7 | ARGUS RFP-15 (health signals), existing `scripts/ops/voyant.sh` semantics |
| M5f | Accreditation-as-a-service evidence bundles + dossier (FR-010) | 6 | M5a; CI evidence standardization |
| M6 | Edge fleet profile + multi-fleet tenancy (FR-012, 013) | 5 | ARTEMIS RFP-16 (edge runtime hooks) |

**Total: ≈ 52 engineer-weeks** (50 in M5, 5 in M6 = 55 gross; M5's 56-ew budget is shared with FORTUNA RFP-18 and ARGUS RFP-15 — sequencing: PHAROS M5a–M5d first). *Basis: greenfield agent + manifest work with existing k8s/Helm assets as the starting substrate; estimate is a planning hypothesis, re-forecast at M5 kickoff.*

**Dependency graph (text form):** M5a (manifest + signing) is the root and gates everything; AGORA RFP-17 shares the signing library (either team may build it first — interface frozen at M5a kickoff). M5b needs ARGUS RFP-15 SLO queries (FR-011 gates); M5c (pull agent) follows M5a+M5b; M5d (air-gap) strictly follows M5c; M5e (fleet Day-2) needs ARGUS health signals; M5f (evidence) needs M5a + standardized CI outputs; M6 edge profile needs ARTEMIS RFP-16 runtime hooks. **Critical path:** M5a → M5c → M5d → master-plan M5 exit gate (air-gapped install + upgrade + rollback from media).

---

## 7. Acceptance Test Plan (ISO 29119-flavored)

| Element | Definition |
|---|---|
| Levels | Unit (manifest schema, constraint evaluator), integration (agent↔control plane, signing round-trip), system (full deploy/upgrade/rollback on ephemeral VMs + k3s), acceptance (air-gap drill with physical media; accreditation dossier review) |
| Techniques | Requirements-based (per FR), destructive/fault injection (tampered artifacts, network loss mid-apply, power loss during migration), state-transition (channel promotion state machine), interoperability (compose vs. Helm vs. air-gap triad) |
| Traceability | FR → test ID table maintained in the release evidence bundle itself (dogfooding FR-010) |
| Entry criteria | Signing keys/TUF root ceremony completed; nightly upgrade drill harness running against `infra/standalone` |
| Exit criteria | All P0 FRs pass on all three substrates; tamper suite ≥ 20 variants all refused; air-gap drill signed off; auto-rollback demonstrated ≤ 5 min |
| Regression | Every release candidate runs the tri-environment conformance suite; evidence bundle regenerated and diffed |

**Test ID conventions (examples):** `T14-001-01` manifest completeness vs. 28-service inventory (FR-001); `T14-004-03` tamper-variant #13 (manifest edit) refused (FR-004, NFR-001); `T14-005-02` air-gap upgrade N→N+1 from media (FR-005); `T14-006-04` prod gate blocked by injected SLO breach (FR-006); `T14-009-01` auto-rollback timing ≤ 5 min (FR-009); `T14-010-02` evidence-bundle hash ↔ manifest 1:1 map (FR-010).

---

## 8. Out of Scope (Explicit)

- Building our own container orchestrator or reconciler loop beyond the thin pull agent.
- Multi-cloud cost management / autoscaling policies (fleet placement beyond constraint gates).
- Federated identity for deployment targets (consumes AEGIS RFP-08 / existing Keycloak).
- Windows/macOS desktop packaging; PHAROS targets server + edge-Linux.
- The compliance *content* of accreditation regimes (FedRAMP/ISO 27001 questionnaires) — PHAROS generates evidence artifacts and dossier structure; accreditation consultants own submissions.
- Rework of `infra/standalone` beyond adding profiles — the 28-service topology is preserved.

---

## 9. Appendix A — Interfaces

| Interface | Direction | Contract |
|---|---|---|
| SLO / health gate signals | ARGUS RFP-15 → PHAROS | Gate evaluation queries (SLO error budgets, health rollups) |
| Signing primitives | PHAROS ↔ AGORA RFP-17 | Shared signing/verification library (fleet artifacts + capsule bundles) |
| Edge runtime provisioning | PHAROS → ARTEMIS RFP-16 | Edge profile manifest provisions edge runtime hooks |
| Audit records | PHAROS → ARGUS RFP-15 | Immutable promotion/apply/rollback events |
| Metering of fleet resources | PHAROS → FORTUNA RFP-18 | Node/service inventory + resource usage samples |
| Existing ops semantics | PHAROS consumes | `scripts/ops/voyant.sh` (bootstrap/backup/restore/secrets/rotate/doctor/status), `scripts/ops/RUNBOOK.md` |
| CI artifacts | PHAROS consumes | `.github/workflows/ci.yml` build outputs (job `docker` :117) |

## 10. Appendix B — Open Questions

1. **Argo CD vs. Flux** — Argo CD's UI aids "deployment is a product" demos; Flux's library-embedding favors a minimal agent. Decide by M5c spike (1 ew, air-gap constraint disqualifies UI-heavy options if the image closure is unacceptable).
2. **Key management in air-gap** — TUF root ceremony on offline media: who holds threshold keys? Proposal: customer-held threshold (3-of-5), Voyant never holds customer signing keys.
3. **Windows of compatibility** — how many prior minor versions must the agent support during a fleet upgrade wave? Proposal: N-2.
4. **FedStart scope creep** — accreditation templates per regime (FedRAMP, ISO 27001, EU sovereign) could consume unbounded effort. Proposal: evidence bundle + 1 regime dossier template (EU sovereign, matching Voyant's EU-first position), others as community packs (AGORA RFP-17).
5. **Master-plan tension to resolve** — master plan M0 states "CDC removed"; the repo ships `apps/streaming/cdc_capture.py` wired as `voyant_cdc_capture` (compose :830-903, commit `9ac2d5a`). Fleet manifests must decide whether CDC capture ships in the default profile. Owner: streaming lead, decide before M5a manifest freeze.

---

*End of VOYANT-RFP-14-PHAROS-V5. Related: RFP-15 ARGUS (signals), RFP-17 AGORA (signing), RFP-16 ARTEMIS (edge), RFP-18 FORTUNA (fleet metering), RFP-08 AEGIS (identity).*
