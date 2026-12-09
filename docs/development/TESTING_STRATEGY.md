# Voyant v4.0.0 — Testing Strategy

**Document ID:** VOYANT-TESTING-4.0.0 (supersedes VOYANT-TESTING-3.0.0)
**Status:** Active
**Date:** 2026-12-08

---

## 1. Test Infrastructure

### 1.1 Framework

- **pytest** with pytest-django, pytest-asyncio, pytest-cov, pytest-env
- **Configuration:** `pyproject.toml [tool.pytest.ini_options]`
- **Async mode:** `asyncio_mode = "auto"`
- **Test paths:** `tests/`

### 1.2 Test Environment

Environment variables set via `pyproject.toml` `env` section:

```
VOYANT_ENV=test
DATABASE_URL=postgresql://voyant:voyant@localhost:45432/voyant_test
REDIS_URL=redis://:voyant@localhost:45379/1
VOYANT_SECRETS_BACKEND=env
VOYANT_SECURITY_ENABLED=false
```

### 1.3 CI Pipeline

`.github/workflows/ci.yml` runs on push/PR to main:

1. **Lint:** ruff check + ruff format --check
2. **Test:** pytest with `--cov-fail-under=50` (coverage gate)
3. **Security:** pip-audit
4. **Docker:** build image (requires lint + test + security to pass)

---

## 2. Test Inventory

### 2.1 Current Status (Verified)

- **Test counts** (files / functions) are volatile: measured 2026-12-09 at
  2,778 test functions defined (`tests/` + `apps/`) and 2,358 collected by
  pytest (`tests/` only) — reproduce with
  `python3 scripts/verification/verify_doc_counts.py` and
  `python3 -m pytest --collect-only -q`; cite the CI test report for the
  current run.
- **Passing status is not "all green"**: the full run of 2026-12-09 against the
  Docker stack measured 2,358 collected — 2,278 passed, 25 failed, 48 skipped,
  9 errors — the majority infra-dependent (tests that need the Docker
  stack: Postgres :45432, Redis :45379, Keycloak, Temporal, SpiceDB :50051,
  Kafka, Milvus on localhost). Tests that require those services skip or fail
  outside the full stack.
- **Coverage**: measured 46% on the full-stack run of 2026-12-09
  (`python3 -m pytest --cov=apps`) — below the CI
  gate (`--cov-fail-under=50`). Do not report the gate as met until CI proves
  it.

### 2.2 Coverage by Module (Areas)

| Module | What is covered |
|--------|-----------------|
| `tests/core/` | Config, auth, policy, RBAC, schema evolution |
| `tests/unit/core/` | Core/lib modules (artifact_store, circuit_breaker, contracts, druid, errors, event_schema, events, iceberg, job_queue, metrics, middleware, namespace, pdf, plotly, plugin_registry, policy, sandbox, quotas, retry_config, secrets, skywalking (OTel setup), superset, tenant_quotas, trino, views) |
| `tests/worker/` | Activity modules (analysis, discovery, generation, ingest, kpi, ml, operational, profile, quality, sandbox, stats) |
| `tests/workflows/` | Workflow models, API, types, workflow classes |
| `tests/scraper/` | Security, fetch/parse/storage/search activities, template API, deep research |
| `tests/analysis/` | Adaptive sampling, anomaly, cleaning, forecasting, ml, nlp, segmentation, stats |
| `tests/capsules/` | Signing (Ed25519), core, execution, registry, integration, unit |
| `tests/search/` | Embeddings, Milvus store, search API |
| `tests/governance/` | API, contract validator, lineage, policy enforcer, schema evolution, policy enforcement middleware |
| `tests/streaming/` | Flink REST client, activities, workflow |
| `tests/ontology/` | Models, services, validators, action executor |
| `tests/mcp_tools/` | Tools core, catalog, scrape |
| `tests/sql/` | SQL API |
| `tests/discovery/` | Catalog, spec parser |
| `tests/uptp_core/` | Engine, parser |
| `tests/ingestion/` | Ingestion activities |
| `tests/security/` | Security conftest |
| Root-level tests | Health, analytics, config, contracts, MCP, quotas, SQL guard, stats |

Per-module file/function counts are recorded in the CI test report
(`scripts/verification/doc_counts.json` holds older snapshots; treat the CI
report as authoritative).

---

## 3. Testing Rules

### 3.1 No Mocks (Project Rule)

Per RULES.md §2: No mocks/placeholders/stubs in production paths. Tests use real objects. Exceptions:
- External HTTP calls use httpx response objects or MonkeyTransport
- Docker-dependent tests skip when Docker unavailable (`@pytest.mark.skipif`)
- NLTK/Prophet tests skip when optional deps unavailable

### 3.2 Database Tests

Tests requiring PostgreSQL use `@pytest.mark.django_db`. These only pass in Docker CI (port 45432).

### 3.3 Async Tests

All async tests use `asyncio_mode = "auto"` — no manual `@pytest.mark.asyncio` needed.

---

## 4. Running Tests

### 4.1 Local (without Docker)

```bash
.venv/bin/pytest tests/unit/ tests/analysis/ tests/capsules/ tests/scraper/ -v --ignore=tests/e2e --ignore=tests/integration
```

### 4.2 Docker CI

```bash
docker compose exec voyant_api python -m pytest --cov=apps --cov-report=term-missing -v
```

### 4.3 Specific Module

```bash
.venv/bin/pytest tests/unit/core/test_trino.py -v
```

---

## 5. Known Test Limitations

| Limitation | Reason | Mitigation |
|-----------|--------|------------|
| Full-stack tests fail outside Docker | Require Postgres :45432, Redis :45379, Keycloak, Temporal, SpiceDB :50051, Kafka, Milvus on localhost | Run in Docker CI only; do not report "0 failing" for local runs |
| Integration tests need services | Require MinIO, Kafka, Milvus | Skip in local, run in CI |
| Coverage below gate | Measured 46% (2026-12-09 full-stack run) vs `--cov-fail-under=50` | Treat the gate as currently unmet; raise coverage before claiming compliance |
| NLTK tests may skip | VADER lexicon not installed | `pytest.importorskip` |
| Prophet tests skip | Not in test venv | `pytest.importorskip` |
| SpiceDB tests skip | `authzed` module not in local env | Run in Docker CI only |

---

**Document Version:** 4.0.0
**Last Updated:** 2026-12-08
