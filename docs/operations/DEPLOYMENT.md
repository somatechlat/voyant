# Voyant v4.0.0 — Deployment and Operations Guide

**Document ID:** VOYANT-DEPLOYMENT-4.0.0
**Status:** Active
**Date:** 2026-09-04
**Compliance:** ISO/IEC 12207, ISO/IEC 27001

---

## 1. Deployment Modes

Voyant supports two deployment modes controlled by `VOYANT_DEPLOYMENT_MODE`:

| Mode | Services | Use Case |
|------|----------|----------|
| **Standalone** | ~28 services | Full self-contained infrastructure |
| **Integrated** | 3 services | Minimal API/MCP stack intended to run alongside the active Soma triad (somaAgent01, somabrain, somafractalmemory) |

Note on Soma wiring: the `SOMA_POLICY_URL` / `SOMA_MEMORY_URL` /
`SOMA_ORCHESTRATOR_URL` / `SOMA_IDENTITY_URL` variables currently point at the
DORMANT somaAgentHub repository and are being re-pointed to the active triad.
Do not treat the dormant Hub as the live integration.

---

## 2. Standalone Deployment

### 2.1 Services (~33, `infra/standalone/docker-compose.yml` is authoritative)

| Category | Service | Image | Port |
|----------|---------|-------|------|
| Core | voyant_api | Custom Dockerfile | 45000:8000 |
| Core | voyant_worker | Custom Dockerfile | 45090:9090 |
| Frontend | voyant_dashboard | Custom Dockerfile (nginx) | 45001:80 |
| Data | voyant_postgres | postgres:16-alpine | 45432:5432 |
| Cache | voyant_redis | redis:7-alpine | 45379:6379 |
| Messaging | voyant_kafka | apache/kafka:3.7.0 | 45092:9092 |
| Object Storage | voyant_minio | pgsty/silo (MinIO-compatible fork; official MinIO images removed Sept 2026) | 45900:9000, 45901:9001 |
| Object Storage | voyant_minio_init | pgsty/mc (init job) | internal |
| Search | voyant_searxng | searxng/searxng | 45088:8080 |
| Workflow | voyant_temporal | temporalio/auto-setup:1.24.2 | 45233:7233 |
| Workflow UI | voyant_temporal_ui | temporalio/ui | 45089:8080 |
| Execution | voyant_kestra | kestra/kestra:v2.1.2 (pinned digest) | 127.0.0.1:45410:8080 (internal only; the API is the sole caller) |
| Execution init | voyant_kestra_storage_init | kestra/kestra:v2.1.2 (one-shot volume owner fix) | internal |
| SQL Engine | voyant_trino | trinodb/trino:434 | 45080:8080 |
| Logging | voyant_elasticsearch | elasticsearch:7.17.16 | 45200:9200 |
| Metadata (optional) | voyant_datahub_gms | linkedin/datahub-gms | 45081:8080 |
| Metadata (optional) | voyant_datahub_frontend | linkedin/datahub-frontend-react | 45002:9002 |
| Secrets | voyant_vault | hashicorp/vault:1.15 | 45820:8200 |
| Authorization | voyant_spicedb | Custom Dockerfile | 50051, 50052, 8443 |
| Identity | voyant_keycloak | quay.io/keycloak/keycloak:23.0 | 45180:8080 |
| IoT | voyant_mqtt | eclipse-mosquitto:2.0 | 45183:1883 |
| IoT | voyant_mqtt_bridge | Custom Dockerfile | internal |
| Streaming | voyant_windowed_aggregation | Custom Dockerfile | internal |
| Streaming | voyant_cdc_capture | Custom Dockerfile | internal |
| Vector Meta | voyant_etcd | quay.io/coreos/etcd:v3.5.14 | internal |
| Vector DB | voyant_milvus | milvusdb/milvus:v2.4.17 | 19530, 9091 |
| Anti-bot | voyant_flaresolverr | ghcr.io/flaresolverr/flaresolverr | 45191:8191 |
| Anti-bot | voyant_browserless | ghcr.io/browserless/chromium | 45300:3000 |
| Streaming (optional) | voyant_flink_jobmanager | flink:1.18.1-java17 | 45082:8081 |
| Streaming (optional) | voyant_flink_taskmanager | flink:1.18.1-java17 | internal |

Honest scope notes:
- The **streaming analytics path** is the Python jobs `voyant_cdc_capture`
  (polling PostgreSQL CDC → Kafka) and `voyant_windowed_aggregation`
  (Kafka→Kafka tumbling windows). The repository ships **no Flink job JAR and
  no Flink SQL**; the Flink services are optional infra retained for the REST
  bridge (`apps/streaming/flink_client.py`) and are not required to run Voyant.
- The **DataHub services** back an optional metadata-lookup client only
  (`apps/governance/lib/datahub.py`, feature flag `enable_datahub`). Governance
  enforcement (policies, contracts, RLS, column masking, audit) is Voyant-native.

### 2.2 Startup

```bash
cd infra/standalone
docker compose up -d
```

Startup order is managed by `depends_on` with healthchecks; the compose file is
the authoritative dependency graph.

### 2.3 Health Checks

Critical services carry Docker healthchecks (shared `x-healthcheck` anchor and
per-service `test:` commands in the compose file):

| Service | Healthcheck |
|---------|------------|
| voyant_api | `curl -f http://localhost:8000/healthz` |
| voyant_worker | `curl -f http://localhost:9090/metrics` |
| voyant_dashboard | `curl -sf http://localhost/` |
| voyant_postgres | `pg_isready -U voyant` |
| voyant_redis | `redis-cli ping` (secret-backed password) |
| voyant_minio | `curl -f http://localhost:9000/minio/health/live` |
| voyant_etcd | `etcdctl endpoint health` |
| voyant_milvus | `curl -f http://localhost:9091/healthz` |
| voyant_kestra | authenticated `GET /api/v1/main/flows/search?size=1` (basic auth from docker secret `kestra_password`) |

---

## 3. Secrets Architecture

### 3.1 Source of Truth: HashiCorp Vault

All sensitive credentials are stored in Vault KV v2 at the `secret/` mount point. Vault is the single source of truth — no secrets in `.env` files, no secrets in Docker Compose environment blocks.

### 3.2 Bootstrap Flow

```
1. Docker secrets (/run/secrets/) provide Vault URL + token only
2. _resolve_docker_secrets() in config.py reads _FILE env vars at import time
3. Settings model constructs with basic config from env vars
4. _resolve_vault_secrets() fetches all SECRET_KEYS from Vault
5. Vault values override any env var values
```

### 3.3 Secret Keys (fetched from Vault)

| Key | Purpose |
|-----|---------|
| `secret_key` | Django SECRET_KEY |
| `database_url` | PostgreSQL connection string |
| `redis_url` | Redis connection string |
| `minio_access_key` | MinIO access key |
| `minio_secret_key` | MinIO secret key |
| `keycloak_client_secret` | Keycloak auth |
| `spicedb_grpc_preshared_key` | SpiceDB auth |
| `vault_token` | Vault self-token |
| `serper_api_key` | Search API |
| `unstructured_api_key` | Document processing |
| `motherduck_token` | Cloud DuckDB |
| `oauth_google_client_secret` / `oauth_github_client_secret` / `oauth_microsoft_client_secret` | OAuth per-provider secrets |

LLM provider API keys are **not** Vault-managed secrets: they are read from the
environment (for example the MiMo key via `VOYANT_MIMO_API_KEY`). Never commit
or document API key values.

### 3.4 Non-Secret Configuration (.env)

The `.env` file in `infra/standalone/` contains ONLY non-secret parameters:

```
VOYANT_ENV=local
VOYANT_DEBUG=false
VOYANT_SECRETS_BACKEND=vault
VOYANT_DEPLOYMENT_MODE=standalone
POSTGRES_HOST=voyant_postgres
TEMPORAL_HOST=voyant_temporal:7233
...
```

### 3.5 Config Field Resolution

All config fields use the `VOYANT_` prefix via pydantic-settings (`env_prefix="VOYANT_"`). Infrastructure fields that need unprefixed names use `alias=` (e.g., `database_url` has `alias="DATABASE_URL"`).

For Docker deployment, topology values are set in the docker-compose `environment:` block:

```yaml
environment:
  VOYANT_TRINO_HOST: voyant_trino
  VOYANT_TRINO_PORT: 8080
  VOYANT_TRINO_USER: voyant
  VOYANT_TRINO_CATALOG: postgresql
```

---

## 4. Database Migrations

```bash
docker compose exec voyant_api python manage.py migrate
```

Run after first deployment or after model changes (per-app migrations live in
`apps/<domain>/migrations/`).

---

## 5. API Endpoints

### 5.1 Operational

| Endpoint | Purpose |
|----------|---------|
| `GET /health` | Liveness probe (lightweight) |
| `GET /ready` | Readiness probe (checks DuckDB, Temporal, circuit breakers) |
| `GET /status` | Administrative status report |
| `GET /version` | API version metadata |

### 5.2 REST API

Django Ninja surface — **541 REST endpoints** (route decorators, measured
2026-12-09 by `scripts/verification/verify_doc_counts.py`): 440 across the
`/v1/`-mounted routers listed below, plus 19 on the separately mounted
MLflow-compatible API. An earlier audit cited "422 endpoints" via an
undocumented counting method; that figure is not reproducible and is retired
per the doc-truth rule (RULES §6). Per-router counts below
are as measured by `check_doc_truth.py`:

| Router | Path Prefix | Endpoints |
|--------|-------------|-----------|
| ontology_router (+ branching/scenario routers) | `/v1/ontology` | 80 |
| governance_router | `/v1/governance` | 42 |
| scraper_v2_router | `/v1/scraper/v2` | 40 |
| admin_router | `/v1/admin` | 28 |
| ml_router | `/v1/ml` | 28 |
| streaming_router | `/v1/streaming` | 17 |
| workspaces_router | `/v1/workspaces` | 16 |
| features_router | `/v1/features` | 15 |
| capsules_router | `/v1/capsules` | 14 |
| pipelines_router | `/v1/pipelines` | 13 |
| scrape_router | `/v1/scrape` | 12 |
| dashboards_router | `/v1/dashboards` | 11 |
| template_router | `/v1/scraper` | 11 |
| uptp_router | `/v1/uptp` | 10 |
| alerting router | `/v1/alerting` | 9 |
| llm_router | `/v1/llm` | 9 |
| sql_router | `/v1/sql` | 9 |
| approval_router | `/v1/approvals` | 7 |
| notifications_router | `/v1/notifications` | 7 |
| jobs_router | `/v1/jobs` | 6 |
| ingestion_router | `/v1/ingestion` | 6 |
| intent_router | `/v1/intent` | 6 |
| sources_router | `/v1/sources` | 6 |
| webhooks_router | `/v1/webhooks` | 6 |
| auth_router | `/v1/auth` | 5 |
| presets_router | `/v1/presets` | 7 |
| discovery_router | `/v1/discovery` | 4 |
| search_router | `/v1/search` | 4 |
| sensors routers | `/v1/sensors` | 9 |
| artifacts_router | `/v1/artifacts` | 2 |
| analyze_router | `/v1/analyze` | 1 |

A separate NinjaAPI mount serves the **MLflow-compatible API** (19 endpoints),
and GraphQL is served by `apps.graphql`. Pipeline endpoints cover authoring,
DAG validation, transforms catalog, and import/export — **pipeline execution
is not implemented** (planned gap).

### 5.3 MCP Server (80 tools at `/mcp`)

MCP is mounted via Django ASGI at `/mcp` using `django-mcp`. Transport: SSE (Server-Sent Events).

---

## 6. Observability

### 6.1 Metrics

Prometheus metrics exposed at `:9090/metrics` (worker) and via `apps/core/lib/metrics.py`. Mode-gated: off, basic, full.

### 6.2 Logging

Four log channels: console, file (10MB rotation), security (30-day retention), audit (365-day retention).

### 6.3 Tracing

OpenTelemetry instrumentation helper (`apps/core/lib/skywalking.py`) configures an OTLP exporter for distributed tracing. No tracing backend ships with the stack — trace export requires an externally deployed collector (see `OTEL_COLLECTOR_SAMPLE.yaml`).

---

## 7. Scaling

### 7.1 Horizontal

- voyant_api: Add replicas behind load balancer
- voyant_worker: Add replicas (Temporal handles distribution)
- voyant_trino: Add worker nodes
- voyant_kafka: Add brokers

### 7.2 Vertical

Resource limits defined in docker-compose `deploy.resources.limits`.
Measured 2026-12-25: sum of memory limits **21.06 GiB** over 30 limited
services, CPU limits sum 16.00 (upper bounds), reservations 3.67 GiB; local
host VM target 24 GiB RAM / 12 CPUs / 2 GiB swap. Full budget, measured usage
and rules: `docs/operations/2026-12-25-LOCAL-CLUSTER-RESOURCE-PLAN.md`.

Key services (full table in the resource plan):

| Service | CPU limit | Memory limit |
|---------|-----------|--------------|
| voyant_api | 1.0 | 1G |
| voyant_worker | 1.0 | 768M |
| voyant_flink_* | 0.5 | 768M |
| voyant_kestra | 2.0 | 2560M |
| voyant_trino | 1.0 | 2G |
| voyant_datahub_gms | — | 1536M |
| voyant_datahub_frontend | — | 1536M |
| voyant_postgres | 0.5 | 1G |
| voyant_minio | 0.5 | 512M |
| voyant_temporal | 0.5 | 512M |

---

## 8. Troubleshooting

### 8.1 Common Issues

| Symptom | Cause | Fix |
|---------|-------|-----|
| SQL queries fail with empty host | Trino env vars not set with `VOYANT_` prefix | Set `VOYANT_TRINO_HOST` in docker-compose environment |
| Vault authentication failed | Vault not sealed or token wrong | Check `vault status`, verify `/run/secrets/vault_token` |
| Flink TaskManager restart loop | Race condition with JobManager | TaskManager has healthcheck dependency — wait for JobManager |
| Milvus connection timeout | Milvus still starting | Milvus health check takes ~60s on first boot |
| 500 on API endpoints | Migrations not applied | Run `python manage.py migrate` |

### 8.2 Logs

```bash
docker compose logs voyant_api --tail 50
docker compose logs voyant_worker --tail 50
docker compose logs voyant_vault --tail 20
```

---

**Document Version:** 4.0.0
**Last Updated:** 2026-12-08 (verified against code audit)
