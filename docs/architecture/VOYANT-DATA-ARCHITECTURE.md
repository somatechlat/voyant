# Voyant Data Architecture — Separation of Concerns and Production-Grade Setup

**Status:** implemented (local stack). **Date:** 2026-12-28.

## 1. Principle

Postgres holds what Postgres is good at: transactional, relational, strongly consistent operational data. MinIO + Iceberg + Trino hold the lakehouse: large, versioned, columnar analytics tables on object storage. MinIO + Milvus hold vector search: embeddings and hybrid dense/sparse search. Kafka + Flink hold streaming. Each store is used for what it is built for. No store is forced to do another store's job.

## 2. Stores and their jobs

| Store | Job | Why |
|---|---|---|
| Postgres (`voyant` DB) | Tenants, sources, jobs, artifacts, approvals, audit, governance, capabilities, sessions | ACID transactions, relational integrity, small/medium row counts, many concurrent writers |
| Postgres (`lakehouse` DB) | Iceberg JDBC catalog metadata (`iceberg_tables`, `iceberg_namespace_properties`) | Catalog metadata is small and relational; reuse Postgres instead of a separate metastore service |
| MinIO (`warehouse` bucket) | Iceberg data files (Parquet) + metadata JSON/Avro | Cheap, durable object storage; versioned table snapshots |
| MinIO (`artifacts` bucket) | Exported artifacts (CSV/JSON/Parquet/PNG/PDF) | Large blobs, content-addressed paths |
| MinIO (`staging` bucket) | Ingest staging area | Transient, bulk-loaded data before promotion |
| MinIO (`milvus` bucket) | Milvus vector segment files | Vector index storage, separate from warehouse |
| Milvus | Vector search (dense + sparse, hybrid RRF), tenant-partitioned | Purpose-built ANN index, HNSW + inverted |
| Trino | SQL query engine over Postgres (operational) and Iceberg (lakehouse) | Federated read-only SQL across catalogs |
| Kafka + Flink | Event streaming, windowed aggregation, CDC | High-throughput ordered event processing |
| etcd | Milvus metadata (standalone mode) | Milvus-internal coordination |

## 3. Catalogs in Trino

- `postgresql` — operational tables in the `voyant` database. Default for MCP `tables.list`.
- `iceberg` — lakehouse tables on MinIO (`s3://warehouse`), metadata in the `lakehouse` database. Use for analytics, large datasets, versioned tables.

Both catalogs are served by the same Trino instance. Queries can join across catalogs with fully-qualified names (`iceberg.default.t`).

## 4. Production-grade checklist (local stack)

- [x] Each MinIO bucket has a single purpose; buckets created at init (`minio_init`).
- [x] Iceberg catalog metadata in a dedicated database, not mixed with operational data.
- [x] Trino JVM trusts the internal CA (PKCS12 truststore) so HTTPS MinIO works.
- [x] Postgres JDBC uses `sslmode=verify-full` against the internal CA.
- [x] MinIO served over TLS; Milvus uses TLS (`useSSL=true`, CA verification).
- [x] No plaintext fallbacks; fail-closed where a secret is missing.
- [x] Secrets materialized by `bootstrap-env.sh`, never committed.
- [x] Iceberg tables use Parquet + ZSTD by default.
- [ ] Lifecycle policies on MinIO buckets (expiry for `staging`).
- [ ] Backup/restore procedure for Postgres `lakehouse` metadata.
- [ ] Trino worker scaling beyond single coordinator (currently `node-scheduler.include-coordinator=true`).

## 5. Benchmark review (expected with Voyant)

Source: `docs/design/08-PALANTIR-BENCHMARK.md` (Palantir Foundry parity) and `docs/design/research/leading-systems-benchmark.md`.

Key expectations relevant to the data layer:

- **Object Explorer / discovery**: sub-second search over large ontologies → requires Trino + Iceberg for columnar scan and Milvus for semantic search. Postgres alone will not scale.
- **Dataset page (About/Columns/History/Health/Compare/Time Travel)**: Iceberg time travel gives version history for free; no extra infra needed.
- **Pipeline Builder with expectations that fail builds**: expectations run as Trino SQL checks; results stored in Postgres (operational).
- **Lineage graph**: DataHub tracks URNs; Trino queries are logged for audit.
- **Hybrid search (dense + sparse RRF)**: Milvus handles; Postgres stores metadata only.

Performance targets to verify (not yet measured):

- Trino cold query on a 1M-row Iceberg table: < 5s.
- Milvus hybrid search (top-10): < 100ms.
- MCP `tables.list` end-to-end: < 2s.

These are targets, not measurements. Run a load test before claiming them.

## 6. Roadmap / add-ons

1. Add an Iceberg REST catalog service (Lakekeeper or Polaris) when a suitable image is available, for multi-engine access (Spark/Flink readers).
2. Add MinIO lifecycle rules for the `staging` bucket.
3. Add a Trino worker node for parallel query execution.
4. Add tenant-scoped Iceberg namespaces (one schema per tenant) for isolation.
5. Add a benchmark harness that runs the targets in §5 and records results.
6. Move Milvus collection schema versioning into the ontology (already partitioned by tenant_id).

## 7. What changed in this round

- Added `iceberg` Trino catalog (JDBC type, Postgres `lakehouse` metadata, MinIO `warehouse` storage).
- Added `catalog` parameter to `TrinoClient.get_tables/get_columns` and MCP `tables.list`/`tables.columns`.
- Renamed Milvus bucket from `a-bucket` to `milvus`; added `milvus` to `minio_init`.
- Updated `docs/architecture/modules/doc_data_engines.md`.
- Updated `docs/plans/a2a/LEDGER.md`.
