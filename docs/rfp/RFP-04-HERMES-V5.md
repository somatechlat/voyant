# RFP-04 — HERMES, Integration Fabric — Build Specification

**Document ID:** VOYANT-RFP-04-HERMES-V5
**Version:** 5.0.0
**Date:** 2026-12-08
**Status:** Active
**Owner:** Voyant Platform Team
**Compliance:** ISO/IEC/IEEE 29148:2018 (requirements) · ISO/IEC 25010:2011 (quality) · ISO/IEC/IEEE 29119-1:2013 (testing)
**Series:** Voyant v5 Build Specifications (RFP-04 of 06). Companion docs: RFP-03 CHRONOS (orchestration), RFP-05 HEPHAESTUS (pipelines/build), RFP-06 MNEMOSYNE (data foundation), RFP-07 FATES (lineage), RFP-08 AEGIS (security).
**Program spine:** `docs/plans/2026-12-08-VOYANT-V5-OPEN-PALANTIR-MASTER-PLAN.md` (VOYANT-V5-MASTER-PLAN-5.0.0)

| Rev | Date | Author | Change |
|-----|------|--------|--------|
| 5.0.0 | 2026-12-08 | Voyant Platform Team | Initial issue. Post-cleanup baseline (2026-12-08 audit). |

**Evidence convention:** every "Voyant today" claim cites `file:line` verified by reading the repository on 2026-12-08 (post-cleanup working tree). Removed dead code (pipeline execution facade, ingestion CDC workflow/API/models, CAPTCHA stack, MySQL/S3 connector framework + NiFi client, Ranger/Atlas clients, Flink SQL submit, drift, Java SDK) is **gone** and is never described as existing.

---

## 1. Module Charter

**Codename — HERMES.** Within the Voyant sight/oracle naming strategy (Voyant = seer; modules named for figures of myth who mediate knowledge), HERMES is the herald of the gods: messenger between realms, patron of travelers, heralds, and exchange. The integration fabric is exactly that role — the mediator that moves data between the outside world and the Voyant kernel, with provenance and trust (the caduceus) intact.

**Mission.** Make every source of data — databases, SaaS APIs, files, documents, media, sensors, on-premises systems behind firewalls — ingestable into Voyant through **one governed, extensible, verifiable fabric**: a large connector library, a signed plugin framework, outbound-only hybrid connectivity, batch/micro-batch/streaming/CDC syncs, structured-through-media ingestion, prebuilt semantic source packages, and schema inference/drift detection on every ingest.

**Boundaries.**
- HERMES owns **data arrival**: extraction, transport, parsing, schema inference, quality gating at ingest, and the hand-off of versioned writes to MNEMOSYNE (RFP-06).
- HERMES does **not** own: storage/versioning (MNEMOSYNE), pipeline transforms/builds (HEPHAESTUS), lineage graph construction (FATES RFP-07 — HERMES only *emits* lineage events), policy decisions (AEGIS RFP-08 — HERMES *enforces* them), or run orchestration internals (CHRONOS RFP-03 — HERMES *consumes* durable execution).
- HERMES does **not** include a certified SAP/Oracle connector suite built in-house (see §9 Out of Scope).

---

## 2. Palantir Benchmark — Function-by-Function

Numbers (#) follow the Palantir platform-research function list (15–21 for this module). Gap values: **Have** (usable today), **Partial** (real base, material gaps), **Missing** (nothing real exists).

| # | Palantir implementation | Voyant today (file:line evidence, verified 2026-12-08) | Gap |
|---|---|---|---|
| 15 | **Magritte** — large connector library + signed plugin/extension framework | Plugin registry exists but is **unsigned and in-process only** (`apps/core/lib/plugin_registry.py:58` `VoyantPlugin`, `:75` `PluginRegistry`, `:158` registration decorator). Source registry: `apps/discovery/models.py:99` `Source` with generic `source_type` (`:105`). External connector engine client: `apps/ingestion/lib/airbyte_client.py:88` `AirbyteClient` (`connect_source :252`, `provision_destination :303`, `create_dynamic_connection :388`, `trigger_sync :438`). No signature scheme, no plugin SDK, no shipped connector library beyond the Airbyte client and file ingester. | Partial |
| 16 | **Data Connection Agent** — hybrid connectivity, outbound-only tunnels to on-prem/edge sources | One edge-transport precedent exists and is real: `docker/mqtt_bridge/bridge.py` (684 lines; MQTT→HTTP ingest bridge, QoS 1 + persistent session, retry/dead-letter, fail-closed device tokens, optional Kafka mirror). No generic outbound-only data tunnel/agent for databases behind firewalls. | Missing |
| 17 | **Certified deep connectors** — SAP ECC/S4/BW/SLT with delta + metadata browsing; Salesforce-class connectors | Nothing. No SAP/RFC/BAPI/OData-depth code anywhere (verified by search; the former MySQL/S3 connector framework `apps/ingestion/connectors.py` and `lib/nifi_client.py` were **deleted** in the 2026-12-08 cleanup and are not a base to build on). | Missing |
| 18 | **Batch + micro-batch + streaming syncs + CDC** | Batch: `IngestionJob` (`apps/ingestion/models.py:10`, Temporal binding `:37`) driven by `apps/worker/activities/ingest_activities.py:40` `run_ingestion`, `:259` `sync_airbyte`. Streaming: `apps/streaming/kafka_io.py:47/95` consumer/producer, Temporal-run Flink job workflow (`apps/streaming/workflow.py:48` `StreamingJobWorkflow`), windowed aggregation (`apps/streaming/windowed_job.py`). CDC: **real but polling-based** PostgreSQL cursor capture (`apps/streaming/cdc.py:1-24` module docstring: explicitly *not* WAL-based, cannot distinguish INSERT/UPDATE, no DELETEs), long-running capture `cdc_capture.py`, CDC processing API `apps/streaming/api.py:257`/`:933`. No WAL-based CDC; no micro-batch scheduler. | Partial |
| 19 | **Structured / semi-structured / unstructured ingestion** (XML/JSON/PDF parsing) + media | Structured: `apps/ingestion/lib/direct_utils.py:31` `DirectFileIngester.ingest_file :62` (files → DuckDB). Unstructured: `apps/scraper/parsing/pdf_parser.py:1` (Apache Tika + pdfplumber with fallback), `tika_client.py`, `ocr_processor.py`, `html_parser.py`; document/OCR arms `apps/scraper/octopus/arms/arm_document.py`, `arm_ocr.py`; media transcription `arm_transcribe.py:2` (OpenAI Whisper). All of this is reachable through the **scraper** stack, not through the ingestion fabric — there is no unified ingest path for documents/media into versioned datasets. | Partial |
| 20 | **Prebuilt semantic source packages** (HyperAuto-style: connector + schema mapping + ontology seed + quality rules) | Nothing package-shaped. Closest primitives: quality rules (`apps/ingestion/lib/quality_rules.py:35-171`) and ontology models (`apps/ontology/models.py`) but no bundled, versioned source packages. | Missing |
| 21 | **Schema inference + schema-drift detection on ingest** | Column-level data quality only: `apps/ingestion/lib/quality_rules.py:49` `NullCheck`, `:82` `RangeCheck`, `:127` `UniqueCheck`, `:155` `QualityEngine`; contract validation activity `apps/worker/activities/ingest_activities.py:350` `validate_contract_activity`. No schema inference from source, no drift detection/evolution policy. | Missing |

**Counts: Have 0 · Partial 3 · Missing 4.**

Residual-record note (honesty): ingestion-side CDC models/service/workflow (`CDCChangeEvent`, `apps/ingestion/lib/cdc_service.py`, `apps/worker/workflows/cdc_workflow.py`) were **removed** 2026-12-08 (migration `apps/ingestion/migrations/0004_remove_cdcchangeevent_...`). The polling capture in `apps/streaming/cdc.py` is the only CDC that exists and its limitations are documented in its own docstring.

---

## 3. Functional Requirements

Priority: **P0** = required for module acceptance (v5 GA); **P1** = required for design-partner GA; **P2** = roadmap. Every FR has testable Acceptance Criteria (AC) traceable to §7 tests.

### 3.1 Connector Library & Signed Plugins (#15)

- **RFP-04-FR-001 (P0) — Connector SDK and manifest format.** HERMES shall provide a connector SDK with a typed interface (config schema, check/health, discover-schema, read(full|incremental), optional write) and a declarative connector manifest (id, version, capabilities, config JSON Schema, runtime, signature block).
  - AC1: A reference connector implementing the SDK passes the certification harness (FR-012) without touching framework code.
  - AC2: Manifest schema rejects invalid manifests with actionable errors (≥10 negative cases in tests).
- **RFP-04-FR-002 (P0) — Signed plugin framework.** All connectors/plugins SHALL be distributed as signed artifacts (Sigstore/cosign-compatible signatures, SBOM attached, provenance record). Loading an unsigned or tampered plugin SHALL fail closed.
  - AC1: Tampered plugin binary → load rejected, audited (AEGIS RFP-08 audit event), no code executed.
  - AC2: Signature verification happens before deserialization/import; enforced by a test that mutates one byte.
  - AC3: Plugin allowlist policy (per tenant) enforced at load time.
- **RFP-04-FR-003 (P1) — Extension points.** Plugin categories SHALL cover: source connector, sink connector, parser, quality rule, semantic mapping. The existing in-process registry (`plugin_registry.py`) shall be superseded by the signed registry with a compatibility shim for current `GeneratorPlugin`/`AnalyzerPlugin` users.
  - AC1: Each of the 5 categories has ≥1 working reference plugin in tests.

### 3.2 Hybrid Connectivity Agent (#16)

- **RFP-04-FR-004 (P0) — Outbound-only agent.** HERMES SHALL ship a hybrid connectivity agent that establishes **outbound-only** connections (agent dials control plane; no inbound firewall openings) carrying source reads over an mTLS-authenticated, encrypted tunnel.
  - AC1: Agent connects from behind a drop-all-inbound network namespace and completes a sync end-to-end.
  - AC2: Control channel supports: registration, config pull, job dispatch, health/heartbeat, and pull-based upgrades (release channels per master plan §3.8).
  - AC3: All agent traffic is lineage-emitting (FATES RFP-07) and policy-checked (AEGIS RFP-08).
- **RFP-04-FR-005 (P1) — Agent fleet management.** Registration, naming, environment tags, per-agent credential rotation, and remote kill/disable.
  - AC1: Compromised-agent disable takes effect ≤ 60 s and is audited.
- **RFP-04-FR-006 (P2) — Edge buffering.** Agent buffers to local disk during disconnect and replays without duplication (idempotent commit keys into MNEMOSYNE).

### 3.3 Sync Engines: Batch, Micro-Batch, Streaming, CDC (#18)

- **RFP-04-FR-007 (P0) — Batch syncs.** Full and incremental (watermark/keyset) syncs from any source connector into versioned MNEMOSYNE tables, orchestrated as durable jobs (CHRONOS RFP-03).
  - AC1: Kill the worker mid-sync → job resumes from checkpoint; no partial commit (commit is atomic via MNEMOSYNE snapshot).
  - AC2: Re-running a sync with unchanged source produces no spurious new version (idempotent).
- **RFP-04-FR-008 (P1) — Micro-batch syncs.** Configurable cadence (e.g. every 1–15 min) with bounded-latency windows; API to define cadence per connection.
  - AC1: Cadence honored ±10% over a 1-hour soak test.
- **RFP-04-FR-009 (P0) — Streaming syncs.** Kafka-based continuous ingest (existing `kafka_io.py` foundation) into versioned tables with exactly-once commit semantics at the MNEMOSYNE boundary.
  - AC1: Duplicate delivery from source (at-least-once) results in exactly one row version — verified by dedup-keys test.
- **RFP-04-FR-010 (P0) — WAL-based CDC.** HERMES SHALL provide log-based CDC (PostgreSQL, MySQL at minimum) with true INSERT/UPDATE/DELETE semantics, initial snapshot + streaming cutover, and per-table offset persistence. The existing polling capture (`apps/streaming/cdc.py`) is retained as a documented fallback for sources without log access and MUST keep its honesty labels.
  - AC1: A scripted DELETE at the source appears as a delete event downstream within the latency budget (FR-016).
  - AC2: Snapshot→stream cutover loses zero events (test harness replays a known event sequence).
  - AC3: CDC events carry the `voyant.cdc.v1` envelope family or its designated successor; both are documented in Appendix A.

### 3.4 Unstructured & Media Ingestion (#19)

- **RFP-04-FR-011 (P0) — Unified parsing stages.** XML, JSON/JSONL, CSV/Parquet, PDF, HTML, and office documents SHALL be ingestible through the same connection/job model as databases, reusing the real scraper parsers (`pdf_parser.py`, `tika_client.py`, `ocr_processor.py`, `html_parser.py`) as library stages rather than scraping-only paths.
  - AC1: One job definition ingests a mixed bag (CSV + JSON + PDF) into one versioned dataset with per-record provenance.
  - AC2: XML ingestion covers nested elements via declared flatten rules (reuse `FlattenTransform` semantics from `apps/pipelines/transforms.py:473`).
- **RFP-04-FR-012 (P2) — Media ingestion.** Audio/video ingestion SHALL produce transcription + metadata via the Whisper-backed path (`arm_transcribe.py`) and store media binaries via MNEMOSYNE artifacts (`apps/core/lib/artifact_store.py:138`).
  - AC1: A 30-minute audio file ingests to a queryable transcript record with artifact hash recorded.

### 3.5 Semantic Source Packages (#20)

- **RFP-04-FR-013 (P1) — Source packages.** HERMES SHALL define a "semantic source package" format: connector ref + config template + schema mapping + ontology seed (ODL fragment per master plan §3.2) + quality rules + sample data. Packages are versioned, signed (same scheme as FR-002), and installable via CLI/API.
  - AC1: Installing the reference package (e.g. "Postgres ops DB") yields a working connection, mapped object types, and quality rules in < 10 minutes on a fresh install.
  - AC2: Package install/uninstall is idempotent and audited.
- **RFP-04-FR-014 (P2) — Package authoring kit.** Scaffold + validation for community package authors.

### 3.6 Schema Inference & Drift (#21)

- **RFP-04-FR-015 (P0) — Schema inference.** On first contact with a source, HERMES SHALL infer a schema (types, nullability, key candidates, nested structure) and record it as the connection's baseline schema version.
  - AC1: Inference on 10 heterogeneous sources in the test corpus produces schemas accepted by downstream pipeline validation (`apps/pipelines/validator.py:254` `_check_schema_compatibility` path).
- **RFP-04-FR-016 (P0) — Drift detection + policy.** Every sync SHALL compare observed schema to baseline; drift (added/removed/type-changed columns) SHALL trigger a policy: `warn` | `block` | `evolve` (evolve = new baseline version, never silent).
  - AC1: Dropped column with `block` policy → job fails with structured drift report; with `evolve` → new baseline version recorded, prior versions queryable.
  - AC2: Drift reports are lineage events (FATES) and are queryable per connection.
- **RFP-04-FR-017 (P0) — Quality gate at ingest.** The existing quality-rule engine (`quality_rules.py:35-171`) SHALL run as an ingest gate: configured rules produce pass/fail/warn per sync with row-level quarantine on failure.
  - AC1: A `NullCheck` failure quarantines offending rows and reports counts; quarantine is a versioned table, not an email.

### 3.7 Certification (#17, scoped)

- **RFP-04-FR-018 (P1) — Connector certification test kit.** A public, runnable harness (performance, schema, error-handling, reconnect, drift cases) and a certification checklist. Community connectors that pass are listed as "certified"; partner-certified deep connectors (SAP-class) follow the same harness plus partner sign-off (program, not in-house engineering).
  - AC1: Reference connector passes the kit in CI on every release.

### 3.8 Cross-Cutting Fabric Requirements

- **RFP-04-FR-019 (P0) — Credential & secret handling.** Connection secrets SHALL live in the secrets backend (Vault-backed, `apps/core/lib/secrets.py`), referenced by manifests — never embedded in plugin bundles, logs, or lineage events. Rotation is per-connection and live (no restart).
  - AC1: Static-scan test asserts no secret material in plugin packages, job params (visible in `IngestionJob.params`, `apps/ingestion/models.py:56`), or API responses.
  - AC2: Rotation mid-sync does not fail an in-flight job (re-auth path tested).
- **RFP-04-FR-020 (P0) — Sync observability.** Every connection SHALL expose status, last-success, rows/bytes (existing fields `IngestionJob.rows_ingested :76`, `bytes_processed :81`), lag (CDC/streaming), and next-run; metrics exported via OTel (master plan §3.8-4) and surfaced in `dashboard/src/views/view-connectors.ts` (508 lines today).
  - AC1: A stalled sync is detectable via metric + API within 2× its cadence.
- **RFP-04-FR-021 (P1) — Backpressure & rate limiting.** API-source connectors SHALL honor `Retry-After`/429 semantics, adaptive polling, and per-source concurrency caps; overload degrades gracefully (queue growth bounded, alert fires) rather than failing jobs.
  - AC1: Soak against a rate-limited fake API: zero hard failures, cadence degrades predictably, recovery is automatic.
- **RFP-04-FR-022 (P1) — Multi-tenant isolation.** Connector workers, credential scopes, and sync queues SHALL be tenant-scoped (reuse `apps/workspaces` tenancy primitives); cross-tenant data or credential access is impossible by construction and asserted by negative tests.
  - AC1: Tenant A's agent credential cannot read Tenant B's connection config (denied + audited).
- **RFP-04-FR-023 (P1) — Connection lifecycle UX.** `test connection`, `schema preview`, and `dry-run sync` (bounded sample into a sandbox, no commit) SHALL be available via API/CLI before first real sync.
  - AC1: Dry-run produces a sample + inferred schema (FR-015) and commits nothing (asserted against MNEMOSYNE history).

---

## 4. Non-Functional Requirements (ISO/IEC 25010)

| Subcharacteristic | Requirement | Concrete target |
|---|---|---|
| Performance efficiency — capacity | Throughput per connector worker | ≥ 50,000 rows/s sustained (CSV/Parquet, commodity 8-vCPU node); ≥ 5,000 rows/s for JDBC batch; measured by the certification kit |
| Performance efficiency — latency | CDC end-to-end (source commit → versioned table) | p95 ≤ 10 s (WAL CDC); micro-batch cadence honored ±10% |
| Reliability — maturity | No acknowledged data loss | Ack = committed MNEMOSYNE snapshot; kill/resume tests in CI (AC FR-007) |
| Reliability — availability | Agent/control-plane decoupling | Agent continues bounded local buffering ≥ 24 h disconnected (FR-006) without data loss |
| Security — confidentiality | Plugin loading | Fail-closed signature + SBOM verification; zero unsigned code paths (FR-002) |
| Security — attack resistance | Hybrid agent surface | Outbound-only; mTLS; device identity per agent; disable ≤ 60 s (FR-005) |
| Compatibility — co-existence | Existing stack | Current `IngestionJob`/Temporal activities keep working through the shim; no breaking change to `apps/ingestion/api.py` routes in the first release |
| Maintainability — modularity | Connector isolation | A crashing connector cannot take down the worker (process/fiber isolation) — test: hard-crash plugin, worker survives |
| Maintainability — testability | Coverage | ≥ 65% line coverage on `apps/ingestion` + new HERMES packages at module GA |
| Portability | Data egress | Every ingested dataset exportable per the MNEMOSYNE portability contract (RFP-06 FR-009); no proprietary ingest format |

---

## 5. Technology Selection (ASF-first)

| Component | Chosen | Foundation status | Justification |
|---|---|---|---|
| Connector execution / batch+stream data movement | **Apache SeaTunnel** | ASF **top-level** (graduated 2023-05) | Unified batch+streaming sync engine with 100+ connectors; avoids maintaining our own execution core; runs on Spark/Flink/SeaTunnel-Zeta |
| Event transport + connector runtime | **Apache Kafka + Kafka Connect** | ASF **top-level** (Kafka) | Already in stack (RULES.md §10); Kafka Connect is the standard plugin runtime; our signed-plugin wrapper (FR-002) gates Connect worker plugins |
| CDC (log-based) | **Debezium** connectors on Kafka Connect | **Not ASF** — hosted at the Commonhaus Foundation, Apache-2.0 | **Exception E-1** (see below) |
| Edge / hybrid connectivity agent | **Apache NiFi MiNiFi** (edge runtime of NiFi) | ASF **top-level** (NiFi) | Proven outbound-only, resource-bounded edge dataflow with provenance; we wrap it with our identity/lineage layer (FR-004) |
| Legacy/protocol mediation (AS/400, SOAP, file drops) | **Apache Camel** | ASF **top-level** | 300+ protocol components; used behind the connector SDK for adapters we don't want to hand-write |
| Unstructured parsing | **Apache Tika** (+ pdfplumber fallback already in repo) | ASF **top-level** | Already integrated (`apps/scraper/parsing/tika_client.py`); wide format coverage incl. XML/office |
| Schema interchange / inference substrate | **Apache Arrow** | ASF **top-level** | Typed in-memory schema model shared with HEPHAESTUS runners (RFP-05) and MNEMOSYNE |
| Optional hosted connector engine | **Airbyte** (optional, existing client retained) | Not ASF (Airbyte Inc., ELv2 for parts) | **Exception E-2** (see below) |
| Job orchestration | **CHRONOS (RFP-03) over Temporal** | Temporal: not ASF; mandated by RULES.md §10 | **Exception E-3** |

### Exceptions & why no ASF option qualifies

- **E-1 Debezium (CDC).** No ASF project ships production-grade WAL-based CDC source connectors for PostgreSQL/MySQL/SQL Server. Kafka Connect's own JDBC source is Confluent-community maintained and **polling-based** (the limitation our current `apps/streaming/cdc.py` documents honestly). Debezium is Apache-2.0, vendor-neutral under the Commonhaus Foundation (not a single-vendor control point), and is the de-facto engine under every commercial CDC product. Qualifies as "faster/better than any ASF option"; risk noted: not ASF-governed — mitigated by isolating it behind the connector SDK interface so an ASF alternative can replace it later.
- **E-2 Airbyte (optional engine).** Retained as an *optional* engine behind the same SDK interface because deployments already using `apps/ingestion/lib/airbyte_client.py` (real, 681 LOC) can migrate incrementally. ELv2 license terms must be reviewed by AEGIS/legal before any Airbyte code is redistributed; the core fabric must work with zero Airbyte dependency.
- **E-3 Temporal (via CHRONOS).** RULES.md §10 mandates Temporal as workflow orchestration; durable execution has no ASF equivalent of comparable maturity (Airflow is batch-scheduler-shaped; Camel routes but does not orchestrate durable state). Orchestrated through the CHRONOS module boundary so this RFP never touches Temporal APIs directly.

---

## 6. Deliverables & Milestones

Effort in engineer-weeks (ew), P90 basis ±25%. Dependencies named explicitly.

| # | Deliverable | ew | Depends on | Exit gate |
|---|---|---|---|---|
| H1 | Connector SDK + manifest format + 3 reference connectors (Postgres JDBC, S3/MinIO, REST) | 8 | AEGIS (RFP-08) signing keys | Reference connectors pass certification kit |
| H2 | Signed plugin framework (verify, SBOM, allowlist, isolation) + registry superseding `plugin_registry.py` | 8 | H1, AEGIS | Tamper-rejection AC green |
| H3 | Sync engines: batch + micro-batch + streaming (SeaTunnel/Kafka Connect integration) | 12 | H1, CHRONOS (RFP-03), MNEMOSYNE (RFP-06) commits | Kill/resume + idempotency ACs green |
| H4 | WAL-based CDC (Debezium) + documented polling fallback | 8 | H3 | Delete-event + cutover ACs green |
| H5 | Hybrid connectivity agent (MiNiFi-based) + fleet management | 10 | H2, AEGIS | Behind-firewall sync AC green |
| H6 | Unified parsing stages (XML/JSON/PDF/HTML/office) + media (Whisper) | 6 | H3 | Mixed-bag ingest AC green |
| H7 | Schema inference + drift detection/policy + quality gate | 8 | H3, FATES (RFP-07) emitters | Drift policy ACs green |
| H8 | Semantic source packages + authoring kit + 2 seed packages | 6 | H1, MNEMOSYNE (ODL seed) | <10-min install AC green |
| H9 | Certification test kit + partner-certification program docs | 5 | H1–H7 | Kit runs in CI; docs reviewed |
| **Total** | | **71 ew** | | |

Sequencing: H1→H2→{H3→H4, H6, H7}→{H5, H8}→H9. H5 may parallelize with H4 after H2.

**Internal sub-milestones (dependency-driven order):**

| # | Content | ew | Exit check |
|---|---|---|---|
| H1.a | SDK interface + manifest schema + validation errors | 3 | Invalid-manifest suite green (≥10 negatives) |
| H1.b | Reference connector: PostgreSQL JDBC (full+incremental) | 3 | Passes certification kit draft |
| H1.c | Reference connectors: S3/MinIO + REST | 2 | Kit green |
| H2.a | Signature/SBOM verify + fail-closed loader + isolation | 5 | T-HERMES-06 green (byte-mutation tamper) |
| H2.b | Signed registry + allowlist + shim over `plugin_registry.py` | 3 | Existing plugin users pass shim tests |
| H3.a | SeaTunnel vs Kafka Connect bake-off (decision, ADR) | 2 | Measured decision recorded |
| H3.b | Batch + micro-batch engine (watermark/keyset, cadence) | 6 | T-HERMES-01 green |
| H3.c | Streaming → MNEMOSYNE exactly-once commit boundary | 4 | Dedup-key AC green |
| H4.a | WAL CDC via Debezium (PG, MySQL) | 5 | T-HERMES-02, T-HERMES-03 green |
| H4.b | Snapshot→stream cutover + `voyant.cdc.v2` envelope | 3 | Zero-loss replay harness green |
| H5.a | Agent core: control channel, mTLS, identity, job dispatch | 5 | T-HERMES-05 green |
| H5.b | Fleet management + pull-based upgrade + disable | 3 | Disable ≤ 60 s drill green |
| H5.c | Edge buffering + idempotent replay | 2 | Disconnect/replay AC green |
| H6.a | Unified parser stages (XML/JSON/PDF/HTML/office) | 4 | T-HERMES-07 green |
| H6.b | Media ingestion (Whisper) + artifact binding | 2 | 30-min audio AC green |
| H7.a | Schema inference + baselines | 3 | Corpus inference AC green |
| H7.b | Drift detection + warn/block/evolve policies | 3 | T-HERMES-04 green |
| H7.c | Quality gate + row quarantine | 2 | Quarantine AC green |
| H8.a | Source-package format + signed installer | 4 | <10-min install drill green |
| H8.b | Two seed packages + authoring kit | 2 | Package CI green |
| H9.a | Certification kit wired into CI | 3 | Kit runs per release |
| H9.b | Partner-certification program docs + checklist | 2 | Legal/program review done |

---

## 7. Acceptance Test Plan (ISO/IEC/IEEE 29119-flavored)

- **Test levels:** unit (SDK, manifest, drift math), integration (connector ↔ SeaTunnel/Kafka Connect ↔ MNEMOSYNE), system (full sync jobs in the 28-service compose), acceptance (design-partner scenarios).
- **Traceability:** every P0/P1 FR AC maps to ≥1 automated test ID (`tests/hermes/test_frNNN_*`); the FR→test matrix is generated and checked in CI (doc-truth gate).
- **Entry criteria:** post-cleanup suite green (2,355-test baseline); MNEMOSYNE commit API (RFP-06) available in a stub-free test double (contract tests).
- **Exit criteria (module GA):** all P0 ACs green in CI; soak: 24-h mixed-workload run with zero acknowledged data loss; tamper suite (E-1 plugin + agent disable) green; performance targets of §4 measured by the certification kit on a reference node, results published in `docs/rfp/` appendix.
- **Named system tests:** `T-HERMES-01` kill/resume batch sync; `T-HERMES-02` CDC snapshot→stream cutover (zero loss); `T-HERMES-03` DELETE propagation; `T-HERMES-04` dropped-column drift `block`/`evolve`; `T-HERMES-05` behind-firewall agent sync on drop-all-inbound network; `T-HERMES-06` unsigned plugin rejection; `T-HERMES-07` mixed-format ingest provenance; `T-HERMES-08` 24-h soak.
- **Regression:** existing ingestion tests (`tests/worker/test_ingest_activities.py` etc.) must remain green; polling-CDC honesty tests (its documented limitations are asserted, not hidden).

---

## 8. Out of Scope

1. **In-house certified SAP (ECC/S4/BW/SLT), Oracle EBS, BAAN connectors.** 20+ engineer-year certification + maintenance treadmill (master plan §5.8). Realistic path: community connectors + partner-certification program (FR-018), and a documented metadata-browsing interface partners implement.
2. **Data quality beyond ingest gates** (cross-dataset profiling, ML-based anomaly detection) — belongs to analysis/governance modules.
3. **Lineage graph construction** — HERMES emits events only (FATES RFP-07 owns the graph).
4. **Pipeline transforms and orchestration semantics** — HEPHAESTUS (RFP-05) / CHRONOS (RFP-03).
5. **Resurrection of removed dead code** (ingestion connector framework, NiFi client, ingestion CDC stack, CAPTCHA). Anything similar is built new against this spec or not at all.
6. **Bidirectional write-back to source systems** in v1 (sinks exist in the SDK; governed write-back is the ontology action path, not a connector sync).

---

## 9. Appendix A — Interfaces

**Consumed:**
- CHRONOS (RFP-03): durable job execution API (submit, checkpoint, cancel, status).
- MNEMOSYNE (RFP-06): `commit(dataset, batch) -> snapshotRef`, `branch`, `manifest` APIs — every sync lands as an atomic snapshot commit.
- AEGIS (RFP-08): key/signature infrastructure, policy decisions (plugin allowlist, source access), audit sink.

**Provided:**
- REST (`/v1/ingestion/*`, extending `apps/ingestion/api.py` surfaces: `connect_source :104`, `provision_destination :189`, readings endpoints `:272-308`): connections, syncs, CDC streams, drift reports, packages.
- Events: lineage events per sync/stream (FATES schema, `record_lineage_activity` at `ingest_activities.py:385` becomes a real emitter); `voyant.cdc.v1` change events on Kafka (`apps/streaming/cdc.py` envelope); drift alerts (notification → `apps/notifications`).
- CLI: `voyant hermes connect|sync|agent|package|drift`.
- Agent protocol: mTLS control channel (registration, job dispatch, config pull) + data channel; versioned protobuf/JSON contract in Appendix of the SDK spec.

**Open questions:**
1. Does the design-partner set require SAP delta-read in year 1? If yes, partner-certification must start in M6 (master plan) and the SLT-delta interface must be frozen in H9.
2. SeaTunnel Zeta vs. Kafka Connect as the default embedded runtime for batch connectors — decide with a bake-off in H3 (2 ew spike; evidence-driven, per master plan ADR discipline).
3. Envelope unification: converge `voyant.cdc.v1` and the new WAL-CDC envelope into one schema family, or version them side-by-side? (FATES schema work in RFP-07 should decide.)
4. Agent transport: gRPC vs. HTTPS+SSE for the control channel — constrained by what MiNiFi supports without custom native code.

---

## 10. Appendix B — Normative Sketches (shapes, not contracts)

*Final schemas are ratified by ADR in H1/H2 and versioned; sketches below fix the information content required by the FRs.*

```yaml
# Connector manifest (FR-001/002) — excerpt
connector:
  id: postgres-cdc
  version: 1.2.0
  runtime: kafka-connect          # or seatunnel | python-sdk | mimi-nifi-processor
  capabilities: [full, incremental, cdc, discover]
  config_schema: ./config.schema.json
  signature:
    subject: sigstore://voyant-connectors/postgres-cdc
    cert_identity: connectors@voyant.example
    sbom: ./sbom.spdx.json
  provenance: { build: ci://voyant/hermes@sha256:… }
```

```json
// Change event envelope family (FR-010) — successor to voyant.cdc.v1 (apps/streaming/cdc.py)
{"schema": "voyant.cdc.v2",
 "op": "c" | "u" | "d" | "r",
 "source": {"connector": "postgres-cdc", "schema": "public", "table": "orders"},
 "ts_ms": 1764931200123,
 "lsn": "0/16B6C50",
 "before": {"id": 1, "...": "..."},
 "after":  {"id": 1, "...": "..."},
 "markings": ["CONFIDENTIAL"]}
```

```yaml
# Drift report (FR-016)
drift:
  connection: pg-prod-orders
  baseline_version: 4
  observed_at: 2026-12-08T14:02:11Z
  changes:
    - { column: total, change: type_changed, from: numeric, to: text }
    - { column: legacy_flag, change: dropped }
  policy: evolve            # warn | block | evolve
  action_taken: baseline_version=5
```

---

## 11. Appendix C — Requirement Traceability Matrix (summary)

| FR | Benchmark # | Priority | Deliverable | Primary tests |
|----|-------------|----------|-------------|---------------|
| FR-001/002/003 | 15 | P0/P0/P1 | H1, H2 | T-HERMES-06, kit tests |
| FR-004/005/006 | 16 | P0/P1/P2 | H5 | T-HERMES-05 |
| FR-007/008/009 | 18 | P0/P1/P0 | H3 | T-HERMES-01 |
| FR-010 | 18 | P0 | H4 | T-HERMES-02, T-HERMES-03 |
| FR-011/012 | 19 | P0/P2 | H6 | T-HERMES-07 |
| FR-013/014 | 20 | P1/P2 | H8 | package drill |
| FR-015/016/017 | 21 | P0/P0/P0 | H7 | T-HERMES-04 |
| FR-018 | 17 | P1 | H9 | kit in CI |
| FR-019…023 | cross-cutting | P0–P1 | H1–H7 | static-scan, soak, tenancy negatives |

---

## 12. Appendix D — Risk Register

| Risk | Likelihood | Impact | Mitigation |
|------|-----------|--------|------------|
| Debezium (non-ASF) becomes a control-point or license-shifts | Low | Medium | Isolated behind connector SDK (E-1); ASF replacement path documented |
| MiNiFi customization requires Java forks (maintenance trap) | Medium | Medium | Time-boxed spike in H5; fall back to a thin Go/Python agent on the MQTT-bridge pattern (`docker/mqtt_bridge/bridge.py`) |
| SeaTunnel vs Kafka Connect runtime ambiguity delays H3 | Medium | Medium | Bake-off spike (Open Question 2) with a decision deadline in H3 week 1 |
| SAP partner program stalls → design partners blocked on deep connectors | Medium | High | Community connectors first; SAP needs validated per Open Question 1; never promise in-house SAP |
| CDC semantics gap (polling vs WAL) confuses users during transition | Medium | Low | Honesty labels preserved on `apps/streaming/cdc.py`; docs state semantics per connector |
| Certification kit becomes shelf-ware | Low | Medium | Kit runs in CI on every release (FR-018 AC1) |

---

## 13. Appendix E — Glossary

| Term | Definition in this module |
|------|---------------------------|
| Connector | A signed plugin implementing the SDK: config, discover, read (full/incremental/cdc), optional write |
| Sync | One execution of a connection's read path landing data as a MNEMOSYNE commit |
| Micro-batch | Cadenced sync with minute-scale windows (FR-008) |
| CDC | Change data capture; WAL-based = log-decoded (FR-010); polling = cursor re-read (current `apps/streaming/cdc.py`, fallback) |
| Semantic source package | Versioned bundle: connector ref + config template + schema mapping + ODL seed + quality rules (FR-013) |
| Baseline schema | The connection's recorded schema version drift is measured against (FR-015/016) |
| Hybrid connectivity agent | Outbound-only process bridging on-prem sources to the control plane (FR-004) |
| Certified connector | Connector passing the public certification kit (FR-018); "partner-certified" adds vendor sign-off |
