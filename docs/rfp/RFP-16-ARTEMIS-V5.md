# VOYANT-RFP-16 — ARTEMIS, Edge & Sensor Mesh

**Document ID:** VOYANT-RFP-16-ARTEMIS-V5
**Status:** Active
**Version:** 5.0.0
**Date:** 2026-12-08
**Series:** Voyant v5 Module RFPs (RFP-13 … RFP-18)
**Compliance:** ISO/IEC/IEEE 29148:2018 · ISO/IEC 25010:2023 · ISO/IEC 29119-x
**Benchmark target:** Palantir Foundry Edge AI / "Edge Ontology" (function 48) + Foundry IoT sensor ingestion domain
**Program plan:** `docs/plans/2026-12-08-VOYANT-V5-OPEN-PALANTIR-MASTER-PLAN.md` (L3 ingestion + IoT sensors exist; edge profile in M5 delivery)

> **Truth discipline:** the IoT sensor domain claimed below is real end-to-end (MQTT → HTTP → Postgres → DuckDB) with file evidence. Edge **inference** (models + logic + micro-ontology on SWaP-constrained hardware) does **not** exist and is marked Missing. Nothing here claims removed code (CAPTCHA, CDC facade — note `apps/streaming/cdc_capture.py` is a *real, wired* streaming job per commit `9ac2d5a` and compose `voyant_cdc_capture`, distinct from any removed facade).

---

## 1. Module Charter

### 1.1 Mission

ARTEMIS extends the Voyant ontology kernel to the **physical edge**: deploy models, logic, and a **micro-ontology** — a bounded, permissioned slice of the object/link/action graph — onto SWaP-constrained and intermittently connected hardware, run inference and governed decisions locally, and **sync back** telemetry, action receipts, and drift signals so the platform retrains and the edge ontology stays convergent ("Edge Ontology"). It subsumes the existing IoT sensor domain as its connectivity substrate.

### 1.2 Codename rationale

Artemis, goddess of the hunt and the wilderness, moved through the wild places beyond the city's walls with senses preternaturally sharp — arrows sent, observations returned. In the Voyant sight/oracle naming strategy she is the sensing perimeter: the platform's eyes and hands at the edge of connectivity.

### 1.3 Boundaries

| In scope | Out (delegated) |
|---|---|
| Edge runtime: model + logic + micro-ontology execution on constrained hardware | Model training/registry lifecycle → ML platform apps (consumes) |
| Micro-ontology packaging, deployment, versioning at the edge | Ontology semantics & action governance → **AUGUR RFP-01** / **NOMOS RFP-02** |
| Sync-back: telemetry, action receipts, drift/retraining signals | Retraining pipelines → ML platform; co-branching → **MNEMOSYNE RFP-06** |
| IoT sensor domain: device registry, ingest, streaming aggregation (existing, hardened) | Fleet delivery of edge images → **PHAROS RFP-14** (edge profile) |
| Disconnected operation + store-and-forward semantics | Edge metering rollup → **FORTUNA RFP-18** |
| Streaming backbone ops (Kafka topics, windowing) | Core ontology kernel → AUGUR RFP-01 |

---

### 1.4 Success metrics (module-level)

| Metric | Target | Gate |
|---|---|---|
| Receipt/reading loss across 24 h disconnect + crash-restarts | **0** | NFR-002 |
| Edge inference + local action latency (reference model) | ≤ 500 ms p95 | FR-002 |
| Device classes passing full-loop e2e | ≥ 2 (Pi-class, gateway) | §7 exit |
| Windowed-aggregation correctness | Exact match vs. reference on 100k readings | FR-009 |
| IoT "Have" rows regressing | **0** (regression locks) | Continuous |

---

## 2. Palantir Benchmark — Function-by-Function

| # | Palantir implementation | Voyant today (file:line evidence) | Gap |
|---|---|---|---|
| 48a | Edge AI: deploy models + decision logic to SWaP-constrained hardware | None. No edge runtime, no model packaging for constrained targets | Missing |
| 48b | Micro-ontology at the edge: bounded object/link/action subset with local enforcement | Ontology engine is server-side only (`apps/ontology/`); no subset packaging or local enforcement | Missing |
| 48c | Sync-back for retraining ("Edge Ontology"): telemetry + local decisions flow back; models update forward | Sensor readings flow inward (below), but no decision receipts, drift signals, or retraining loop | Missing |
| 48d | Disconnected operation with store-and-forward | None at the edge layer (sensor batch ingest is transport-level batching, not offline autonomy) | Missing |
| IoT-1 | Device registry with secure per-device credentials | Real: `SensorType` (`apps/sensors/models.py:10`), `Sensor` (:53), device token **hashed at rest, plaintext returned once** (`apps/sensors/auth.py:1-5`, `auth_token_hash` :133-135) | Have |
| IoT-2 | Reading ingest: single + batch push over HTTP | Real: `SensorReading` (:162), register/push/batch endpoints (`apps/sensors/api_ingest.py:105,134,222`) | Have |
| IoT-3 | Webhook gateway for third-party telemetry | Real: `apps/sensors/webhook_in.py:51` (`/ingest/webhook`) | Have |
| IoT-4 | MQTT bridge (device protocol → platform HTTP) | Real: `docker/mqtt_bridge/bridge.py` (Dockerfile + requirements in-tree; compose service `voyant_mqtt` + `voyant_mqtt_bridge`) | Have |
| IoT-5 | Stream processing: windowed aggregation | Real: tumbling-window engine, epoch-aligned, late-sample accounting (`apps/streaming/windowed_aggregation.py:2,35-37`), wired job `voyant_windowed_aggregation` (compose :846, profile `streaming-jobs` :830) | Have |
| IoT-6 | Change-data capture into the streaming backbone | Real, wired: `apps/streaming/cdc_capture.py` + `voyant_cdc_capture` (compose :902); latest commit `9ac2d5a` ("real CDC source"). Kafka I/O `apps/streaming/kafka_io.py` | Partial |
| IoT-7 | Elastic stream compute (Flink-class) integration | Client exists (`apps/streaming/flink_client.py`; `voyant_flink_jobmanager`/`taskmanager` in compose) but no managed job lifecycle/scale semantics | Partial |
| IoT-8 | Sensor analytics landing in the analytical store | Readings land Postgres → DuckDB analytics path (deployed stack: `voyant_postgres`, `voyant_trino`, MinIO artifacts); streaming API (`apps/streaming/api.py`) exposes windows | Have |

**Tally: Have 6 · Partial 2 · Missing 4.**

### 2.1 Verified evidence inventory (2026-12-08)

- **Sensor domain (`apps/sensors/`):** `models.py` — `SensorType` (:10), `Sensor` (:53, `auth_token_hash` :133-135 stores only a hash), `SensorReading` (:162), `SensorIngestEvent` (:216); `auth.py` — per-device bearer tokens, PBKDF2-hashed, plaintext returned exactly once at registration/rotation (:1-5); `api_ingest.py` — register (:105), single push (:134), batch push (:222); `webhook_in.py` — `/ingest/webhook` (:51); `api_read.py` read-side.
- **MQTT bridge (`docker/mqtt_bridge/`):** `bridge.py`, `Dockerfile`, `requirements.txt`, `README.md`; compose services `voyant_mqtt` + `voyant_mqtt_bridge`.
- **Streaming (`apps/streaming/`):** `windowed_aggregation.py` — real tumbling-window engine (epoch-aligned `window_start = floor(ts / size) * size`, :35-37; late samples for closed windows dropped **and counted**, :37); `windowed_job.py` runs it against real Kafka topics; `kafka_io.py`, `cdc_capture.py` (wired `voyant_cdc_capture`, compose :902), `flink_client.py`, `api.py`, `workflow.py`, `activities.py`, `tests/`.
- **Jobs profile:** `streaming-jobs` docker profile (compose :830-903) runs `windowed_job` (:846) and `cdc_capture` (:902) opt-in.
- **Landing path:** readings → Postgres (`voyant_postgres`) → DuckDB/Trino analytics (`voyant_trino`, MinIO artifacts) — the IoT-8 "Have" row.

---

## 3. Functional Requirements

| ID | Requirement | Acceptance Criteria (testable) | Pri |
|---|---|---|---|
| RFP-16-FR-001 | Micro-ontology packaging: a declared subset of object/link/action types (+ policies) serializes to a signed bundle | Bundle generation from a curated subset passes validation (types resolve, action submission criteria intact); bundle installs on the edge runtime; tampered bundle refused (signature check) | P0 |
| RFP-16-FR-002 | Edge runtime executes models + logic + local governed actions against the micro-ontology on constrained hardware | Reference image runs on a 2-vCPU/4-GB target (and a Raspberry-Pi-class device in the lab): ingest sample → local inference → local action receipt recorded; p95 inference+action ≤ 500 ms for the reference model | P0 |
| RFP-16-FR-003 | Disconnected operation: the edge keeps executing its local policy through a ≥ 24 h network outage | Network-isolation test: local inference + actions continue; all receipts and readings queued; nothing lost on reconnect (sequence continuity check) | P0 |
| RFP-16-FR-004 | Sync-back: receipts, readings, drift signals upload and materialize server-side | Reconnect uploads within 5 min; receipts land in lineage (NOMOS RFP-02 receipts); drift signal triggers a retraining **candidate** event on the ML platform; upload is idempotent (replay-safe) | P0 |
| RFP-16-FR-005 | Model + logic updates flow forward through PHAROS RFP-14 edge channels with atomic swap | New model bundle promoted to `stable` reaches the edge; swap is atomic (no half-applied inference); rollback restores prior model ≤ 5 min; version always reported in inventory | P0 |
| RFP-16-FR-006 | Local permission enforcement: edge actions respect the caller's/device's clearance from the micro-ontology | Negative tests: an action outside the device's subset is refused locally **and** refused server-side on sync; refusals audited | P0 |
| RFP-16-FR-007 | Edge ontology convergence: server-side ontology changes propagate to the edge; conflicts resolved by declared rules | A property-policy change reaches the edge bundle in the next channel; conflicting offline edge action vs. server change resolves per documented rule (server-wins + compensating action) and the outcome is audited | P1 |
| RFP-16-FR-008 | Device fleet view: registry, credentials rotation, reading freshness, edge version/health | Dashboard surface shows all sensors with last-reading age colored per ARGUS RFP-15 conventions; token rotation issues new secret and revokes old (auth.py rotation semantics) | P1 |
| RFP-16-FR-009 | Streaming backbone hardening: topic contracts, window SLAs, late-data policy exposed | Seeded stream test: 100k readings → window outputs match a reference computation exactly; late samples counted and queryable (`windowed_aggregation.py` late-sample accounting surfaced via API) | P1 |
| RFP-16-FR-010 | SWaP budget: runtime footprint declared and enforced per target class | Image + memory budgets documented per class (Pi-class, industrial gateway, VM); CI budget test fails the build on > 10% regression | P1 |
| RFP-16-FR-011 | Flink job lifecycle management (submit/scale/inspect) over the existing Flink services | Operator can submit/inspect/scale a windowed job through the API; job state matches Flink's JobManager state in tests | P2 |
| RFP-16-FR-012 | Edge simulators: virtual device + virtual edge for CI and demos | A simulator produces deterministic readings/receipts; e2e suite runs the full loop (edge → sync-back → lineage) without physical hardware | P1 |

### 3.1 Principle traceability (master plan §2)

| Requirement group | Principles served |
|---|---|
| FR-001, 006 (micro-ontology, local enforcement) | P1 (ontology is the kernel — a *subset*, never a dialect), P5 (security travels with the data) |
| FR-002, 003 (edge execution, disconnection) | P9 (air-gap/edge first-class targets of the same artifacts) |
| FR-004 (sync-back receipts, retraining) | P6 (decisions become data), P4 (lineage emitted on every write), P8 (drift feeds evals/retraining) |
| FR-005 (atomic model swap via channels) | P9 (one delivery plane) |
| FR-007 (convergence rules) | P3 (data/ontology coherence — conflict outcomes auditable) |
| FR-008, 009 (device view, window SLAs) | P4 (computed, not scraped) |

---

## 4. Non-Functional Requirements (ISO/IEC 25010)

| ID | Characteristic | Target | Measurement |
|---|---|---|---|
| RFP-16-NFR-001 | Performance | Edge runtime idle ≤ 150 MB RAM / ≤ 1 vCPU for the reference profile; ingest path ≥ 1,000 readings/s per bridge instance | Bench harness in CI |
| RFP-16-NFR-002 | Reliability | Zero receipt loss across 24 h disconnect + 3 crash-restarts (store-and-forward durability) | Fault-injection suite |
| RFP-16-NFR-003 | Security | Device tokens hashed at rest (existing PBKDF2 policy, `apps/sensors/auth.py:4-5`); bundles signed; local policy enforcement cannot be bypassed by clock/reset tampering (monotonic sequence + server-side replay rejection) | Security test set incl. replay attempts |
| RFP-16-NFR-004 | Compatibility | MQTT 3.1.1/5 via Mosquitto bridge (existing); HTTP ingest unchanged (existing device API preserved) | Contract tests against current `api_ingest.py` schema |
| RFP-16-NFR-005 | Portability | Edge runtime ships as OCI image + standalone binary for non-container targets; no cloud-service dependencies (works in air-gap per PHAROS RFP-14 FR-005) | Air-gap edge install drill |
| RFP-16-NFR-006 | Maintainability | Micro-ontology bundles are declarative and diffable; runtime has no fork of ontology semantics (shares validated schema with AUGUR RFP-01) | Schema conformance suite |
| RFP-16-NFR-007 | Observability | Edge emits OTel-compatible metrics/logs even when offline (buffered) | ARGUS RFP-15 ingestion test post-reconnect |

---

## 5. Technology Selection

| Concern | Selection | Foundation | Rationale |
|---|---|---|---|
| Streaming backbone | **Apache Kafka** (existing `voyant_kafka`, `apps/streaming/kafka_io.py`) | ASF TLP | ASF-first; already deployed and real in the stack |
| Optional streaming | **Apache Pulsar** (multi-tenant/geo-replication deployments) | ASF TLP | ASF option for cross-site edge aggregation; optional profile |
| Stream compute | **Apache Flink** (existing `flink_client.py`, `voyant_flink_*` services) + in-repo Python tumbling engine | ASF TLP | ASF-first; Python engine stays for embedded/edge use |
| MQTT broker | **Eclipse Mosquitto** (existing `voyant_mqtt`, bridge `docker/mqtt_bridge/bridge.py`) | Eclipse Foundation | **Exception E16-1** |
| Edge runtime | Custom lightweight runtime (Python/Go hybrid) + ONNX Runtime for inference | MIT (ONNX) | **Exception E16-2** |
| Artifact delivery to edge | PHAROS RFP-14 pull agent + signed bundles (Sigstore/TUF — see its Exceptions) | — | One delivery plane, no second updater |
| Local store-and-forward | SQLite (embedded) + Kafka when connected | Public domain | Minimal SWaP footprint |

### Exceptions & why no ASF option qualifies

- **E16-1 (Eclipse Mosquitto):** the ASF has **no** MQTT broker. Mosquitto is the reference open-source MQTT implementation (Eclipse Foundation, EPL/EDL), tiny footprint, already wired in `infra/standalone/docker-compose.yml`. Apache projects in messaging (Kafka, Pulsar, ActiveMQ/Artemis — amusingly) speak their own protocols; none is an MQTT broker for constrained devices. *(Naming collision note: Apache Artemis the message broker is unrelated to this module's codename and is not selected.)*
- **E16-2 (custom edge runtime):** no ASF project packages "model + logic + micro-ontology subset with local governed actions" — this is the differentiated capability (Palantir's Edge Ontology analog). ONNX Runtime (MIT) covers inference portably; the orchestration/policy layer must be ours. Building it thin over AUGUR RFP-01's validated schema keeps semantics single-sourced. Alternative considered: Apache TVM (ASF, ML compiler) — compile-time optimization, not a deployment/policy runtime; optional later for SWaP-critical models.

---

## 6. Deliverables & Milestones

| Milestone | Deliverable | EW | Dependencies |
|---|---|---|---|
| M5a | Sensor/streaming hardening: contract tests, late-data surfacing, device view (FR-008, 009) | 6 | ARGUS RFP-15 conventions |
| M5b | Micro-ontology bundle format + validation + signing (FR-001) | 6 | AUGUR RFP-01 (schema), NOMOS RFP-02 (action criteria semantics), PHAROS signing |
| M5c | Edge runtime v1: local inference + local actions + store-and-forward (FR-002, 003) | 10 | M5b; model packaging from ML platform |
| M5d | Sync-back + convergence rules + retraining candidate events (FR-004, 007) | 7 | M5c; FATES RFP-07 (receipt lineage), ML platform |
| M5e | Edge channel delivery + atomic model swap + rollback (FR-005) | 5 | PHAROS RFP-14 M5d (air-gap/edge profile) |
| M6 | Simulators, SWaP budget CI, Flink lifecycle (FR-010…012) | 6 | M5c |

**Total: ≈ 40 engineer-weeks** (34 in M5, 6 in M6). *Edge inference is greenfield; the IoT substrate (Have rows) needs only hardening. Estimate basis: two engineers × ~17 weeks for M5 scope; re-forecast after M5b bundle-format ADR.*

**Dependency graph (text form):** M5a (sensor/streaming hardening) is independent and can start immediately; M5b (bundle format) needs AUGUR RFP-01 schema + NOMOS RFP-02 criteria semantics — it is the critical-path root; M5c (edge runtime) follows M5b; M5d (sync-back) follows M5c and needs FATES RFP-07 lineage emitters; M5e (edge channel) needs PHAROS RFP-14 M5d (air-gap). **Critical path:** M5b → M5c → M5d → master-plan design-partner walkthrough (edge decision cycle). ARTEMIS M5e is the *last* consumer of PHAROS air-gap — schedule slack exists before it.

---

## 7. Acceptance Test Plan (ISO 29119-flavored)

| Element | Definition |
|---|---|
| Levels | Unit (window math, bundle validator, sequence/replay logic), integration (bridge→HTTP→Postgres→DuckDB chain; sync-back idempotency), system (physical lab: Pi-class + industrial gateway + VM), acceptance (24 h disconnect drill; air-gap edge install) |
| Techniques | Requirements-based (per FR), fault injection (network partitions, crash-restart mid-upload, clock tampering), equivalence (window engine vs. reference computation over 100k seeded readings), security (token theft/replay, bundle tamper, privilege probes) |
| Traceability | FR → test IDs; every "Have" benchmark row has a regression lock so hardening cannot silently degrade real paths |
| Entry criteria | Current sensor/streaming suite green; micro-ontology ADR approved (M5b entry) |
| Exit criteria | All P0 FRs pass on ≥ 2 device classes; zero receipt loss in disconnect drill; replay/tamper suites all rejected; SWaP budget met |
| Regression | Simulator-based e2e (FR-012) runs in CI nightly; window-math equivalence test on every `apps/streaming/` change |

**Test ID conventions (examples):** `T16-001-02` tampered bundle refused (FR-001); `T16-002-01` Pi-class inference+action ≤ 500 ms (FR-002, NFR-001); `T16-003-03` 24 h disconnect with sequence continuity (FR-003, NFR-002); `T16-004-05` idempotent replay of receipts (FR-004); `T16-006-04` out-of-subset action refused locally *and* on sync (FR-006); `T16-009-01` 100k-reading window equivalence vs. reference (FR-009); `IoT-lock-*` regression locks on all six Have rows (registry, ingest, webhook, bridge, windows, analytics path).

---

## 8. Out of Scope (Explicit)

- Model training infrastructure and AutoML (consumes ML platform).
- Hardware manufacturing/BOM, certified device catalogs, OEM partnerships.
- Real-time control loops with hard real-time guarantees (ARTEMIS is decision-support + governed actions, not PLC replacement).
- Non-MQTT device protocols (OPC-UA, Modbus, LoRaWAN) in v1 — adapter framework is a P2 discussion, not built here.
- 5G/satellite connectivity management.
- Cross-organization sensor data sharing (AGORA RFP-17 governs distribution).
- Forking ontology semantics for the edge — the micro-ontology is a *subset*, never a dialect (NFR-006).

---

## 9. Appendix A — Interfaces

| Interface | Direction | Contract |
|---|---|---|
| Micro-ontology schema + validation | ARTEMIS ↔ AUGUR RFP-01 | Subset extraction, referential integrity, render/permission hints |
| Local actions + receipts | ARTEMIS → NOMOS RFP-02 | Action submission under device clearance; receipt + undo semantics; lineage emission on sync |
| Edge delivery | PHAROS RFP-14 → ARTEMIS | Signed edge image + model bundles, channels, atomic swap, rollback |
| Retraining candidates | ARTEMIS → ML platform / FATES RFP-07 | Drift signals + receipt aggregates as candidate events (lineage edges on sync) |
| Telemetry & health | ARTEMIS → ARGUS RFP-15 | Buffered OTel metrics/logs; device freshness signals |
| Sensor API (existing) | Preserved | `apps/sensors/api_ingest.py`, `webhook_in.py`, `apps/streaming/api.py` schemas remain backward compatible |
| Metering | ARTEMIS → FORTUNA RFP-18 | Edge compute-seconds + ingest volumes |

## 10. Appendix B — Open Questions

1. **Micro-ontology action semantics offline** — allow all-subset actions offline, or only a declared "offline-safe" subset? Proposal: per-action `offline_policy` field (allow/queue/deny) ratified with NOMOS RFP-02 at M5b.
2. **Conflict resolution depth** — FR-007 says server-wins + compensating action; for inventory-style objects a CRDT merge may be better. Proposal: v1 rule-based, CRDT evaluation deferred to M6 design note.
3. **Inference engine scope** — ONNX Runtime only, or PyTorch Mobile / TFLite for specific models? Proposal: ONNX-only v1 (one runtime, one budget story).
4. **CDC profile tension** — master plan says "CDC removed"; `cdc_capture.py` is real and wired (commit `9ac2d5a`). Either the plan text or the shipped default profile should change. Owner: streaming lead (cross-ref PHAROS RFP-14 open question 5).
5. **Device identity scale** — per-device tokens (current) vs. X.509/mTLS for large fleets. Proposal: tokens v1, mTLS as P2 with AEGIS RFP-08 alignment.

---

*End of VOYANT-RFP-16-ARTEMIS-V5. Related: RFP-14 PHAROS (edge delivery), RFP-01 AUGUR (ontology schema), RFP-02 NOMOS (actions), RFP-15 ARGUS (telemetry), RFP-06 MNEMOSYNE (version refs), RFP-07 FATES (lineage), RFP-18 FORTUNA (edge metering).*
