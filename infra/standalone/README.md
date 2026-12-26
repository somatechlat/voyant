# Voyant Standalone Deployment

Full self-contained deployment with all infrastructure services.

## Quick Start

```bash
# Standalone mode (full local stack)
docker compose -p voyant_cluster up -d
```

Resilient startup (recommended):

```bash
./scripts/start-stack-resilient.sh
```

This command:
- bootstraps missing local secrets into `infra/standalone/.env`
- recreates the cluster
- waits for core services to be healthy/running
- runs smoke checks on API, MinIO, Keycloak, and Trino

## Services Included (25 Listed)

| Service | Port | Purpose |
|---------|------|---------|
| voyant_api | 45000 | Main REST API |
| voyant_worker | 45090 | Temporal Workers |
| voyant_postgres | 45432 | PostgreSQL 16 |
| voyant_redis | 45379 | Redis 7 Cache |
| voyant_kafka | 45092 | Kafka 3.7 KRaft |
| voyant_minio | 45900/45901 | Object Storage (S3) |
| voyant_minio_init | - | MinIO bucket bootstrap |
| voyant_temporal | 45233 | Workflow Orchestration |
| voyant_temporal_ui | 45089 | Temporal Dashboard |
| voyant_trino | 45080 | SQL Federation |
| voyant_elasticsearch | 45200 | DataHub Search |
| voyant_datahub_gms | 45081 | DataHub Backend |
| voyant_datahub_frontend | 45002 | DataHub UI |
| voyant_keycloak | 45180 | Identity & Auth |
| voyant_vault | 45820 | Secrets Management |
| voyant_spicedb | 50051 | Authorization (ReBAC) |
| voyant_etcd | - | Milvus metadata store |
| voyant_milvus | 19530 | Vector Database |
| voyant_flink_jobmanager | 45082 | Flink JobManager UI |
| voyant_flink_taskmanager | - | Flink TaskManager |
| voyant_searxng | 45088 | Search Engine |
| voyant_flaresolverr | 45191 | Anti-bot bypass |
| voyant_browserless | 45300 | Headless Chrome |
| voyant_kestra | 127.0.0.1:45410 | Execution engine (Kestra v2.1.2, adopted; API-only caller) |
| voyant_kestra_storage_init | - | Kestra volume ownership bootstrap |

## Memory Budget

Measured 2026-12-25 (local production-like profile): **21.19 GiB sum of
`deploy.resources.limits.memory` across 30 limited services** (33 services incl.
3 one-shot init jobs) · sum of CPU limits 16.00 (upper bounds) · reservations
3.67 GiB · measured idle container usage ~8.5–9.5 GiB. Docker Desktop VM for
this 64 GiB host: 24 GiB RAM / 12 CPUs / 2 GiB swap. Full table and rules:
`docs/operations/2026-12-25-LOCAL-CLUSTER-RESOURCE-PLAN.md`.

## Persistent Volumes (Production)

- `voyant-postgres-prod`: PostgreSQL data
- `voyant-redis-prod`: Redis AOF
- `voyant-kafka-prod`: Kafka logs
- `voyant-minio-prod`: Object storage
- `voyant-elasticsearch-prod`: Search indices
- `voyant_kestra_storage`: Kestra flows and internal task storage
- `voyant_kestra_wd`: Kestra task working directory

## Verification

```bash
# Check health
curl "${VOYANT_API_HEALTHCHECK_URL}"

# Check all services
docker compose -p voyant_cluster ps
```

## Files

- `docker-compose.yml` - Main stack (dev mode)
- `.env.example` - Environment template
- `.env.production.example` - Production secrets template
- `Dockerfile` - App image
- `config/` - Service configurations
- `scripts/` - Init and utility scripts
- `k8s/` - Kubernetes manifests
- `helm/` - Helm charts
