# Voyant v4.0.0 — Architecture Overview

Document ID: VOYANT-DESIGN-4.0.0
Status: Active — verified against the 2026-12-08 code audit
Date: 2026-12-08 (supersedes the 2025-12-17 draft; that draft described an
aspirational target stack that was never built and has been replaced by this
document, which describes the code as it exists)

## 1. Design Goals
- Agent-first workflow: discover -> connect -> ingest -> analyze -> artifact in one call.
- Durability: sources, jobs, and artifacts persist across restarts.
- Traceability: artifacts link back to their job and parameters.
- Observability: metrics and structured logs across API and workflows.
- Governance: audit, policy enforcement, row-level security, and column masking built in.
- Extensibility: plugin registry for analyzers and generators.
- MCP integration: expose workflows as agent-callable tools via the Model Context Protocol.

## 2. Architecture Overview (As Built)

+---------------------------------------------------------------+
| External Agents (MCP clients, REST consumers)                |
+---------------------------------------------------------------+
| Voyant Interfaces: MCP tools (JSON-RPC) + REST API            |
+------------------------+----------------------------------+
|      Control Plane     |   AuthN/AuthZ   |  API Gateway    |
|  Tenant, Versioning    |   Keycloak      |  Rate Limits    |
+------------------------+-----------------+-----------------+
|          Orchestration / Workflow Layer (Temporal)         |
+-----------------------------------------------------------+
| Ingestion    | Analysis    | ML Platform  | Governance     |
| Airbyte/     | Temporal +  | tracking/    | audit, RLS,    |
| files/CDC    | DuckDB +    | registry/    | column masking |
|              | sklearn     | serving      |                |
+-----------------------------------------------------------+
| Storage & Query  | Artifacts     | Search        | Events   |
| DuckDB/Trino/    | MinIO         | Milvus vector | Kafka    |
| Iceberg tables   |               |               |          |
+-----------------------------------------------------------+
| Observability: Prometheus metrics + structured logs         |
+-----------------------------------------------------------+

### 2.1 Agent Integration Layer
- An MCP server exposes Voyant workflows (discover, ingest, analyze, govern, scrape) as callable tools (80 tools as of the 2026-12-08 audit).
- Voyant receives tenant and trace headers from calling agents via X-Tenant-ID and traceparent middleware.
- Analysis summaries and artifact pointers are returned directly in the MCP tool response for agent recall.
- Job status updates are returned via REST polling for asynchronous workflows.

## 3. Component Responsibilities

### 3.1 API Layer
- Django Ninja REST endpoints (459 endpoints as of 2026-12-09, per `scripts/verification/verify_doc_counts.py`) for core workflows and metadata.
- MCP server for agent tool invocation (80 tools).
- GraphQL API (`apps/graphql/`).
- Middleware for request ID, tenant scoping, and Soma context propagation
  (`X-Soma-Session-ID`, `X-User-ID`, `traceparent`).

### 3.2 Orchestration Layer
- Temporal workflows and activities in `apps/worker/` for ingest, profile,
  quality, analyze, ML, scrape, deep research, capsules, sandbox execution, and
  GDPR deletion.
- The analyze pipeline (Temporal + DuckDB + sklearn) provides profiling,
  statistics, forecasting, anomaly detection, segmentation, and regression.

### 3.3 Ingestion and Streaming
- Airbyte client for source/destination connector provisioning
  (`apps/ingestion/lib/airbyte_client.py`) and direct file ingestion into DuckDB.
- Polling-based PostgreSQL change-data capture (`apps/streaming/cdc.py`,
  `apps/streaming/cdc_capture.py`) publishing JSON change events to Kafka. This
  is cursor-polling capture, not WAL-based CDC: it cannot distinguish INSERT
  from UPDATE and does not capture DELETEs.
- Python tumbling-window aggregation over Kafka topics
  (`apps/streaming/windowed_aggregation.py`, `apps/streaming/windowed_job.py`).
  The repository ships no Flink job artifact; stream analytics run as Python
  services, not Flink SQL.
- IoT sensor capture: MQTT ingest to DuckDB (`apps/sensors/`,
  `apps/ingestion/lib/sensor_store.py`).
- Document parsing via pdfplumber, Tika, OCR (Tesseract), and Whisper
  transcription (exposed through the scraper module).

### 3.4 Storage and Query
- DuckDB for local analytical processing; Trino for distributed SQL over
  Iceberg-backed tables (read-only client with hardened validation).
- Apache Iceberg REST catalog client for lakehouse tables; Iceberg table
  metadata supports ontology "time travel" (historical table state).
- MinIO as artifact storage.

### 3.5 Analytics, ML, and Prediction
- KPI SQL execution; profiling via adaptive sampling; quality checks.
- ML platform (`apps/ml_platform/`): experiment tracking, model registry,
  deployment serving, and an MLflow-compatible API.
- LLM providers (`apps/llm_providers/`): 7 providers / 17 models. API keys are
  read from environment (e.g. `VOYANT_MIMO_API_KEY`) and are never stored in
  code or documentation.
- Plugin registry to manage analyzers and generators.

### 3.6 Governance and Security
- Governance middleware: audit logging, row-level security, and column masking,
  enforced in the SQL query path (`/sql/query`).
- Per-call authorization chain: module-enabled check -> RBAC -> OPA policy ->
  SpiceDB (ReBAC) -> data layer (markings, RLS, column masking).
- Auth via Keycloak; tenant and realm enforcement in queries and artifacts.
- HMAC-signed webhooks and notifications (`apps/webhooks/`, `apps/notifications/`).

### 3.7 Ontology Engine (`apps/ontology/`)
- 14 data models (ObjectType, ObjectTypeGroup, Property, Object, LinkType,
  Link, Interface, StructType, SharedProperty, ValueType, ActionType, Function,
  PIIDetection, QualityScore) plus 2 TextChoices enums.
- Action executor with undo, approval gating, and a sandboxed function runner.
- In-memory branching/scenarios for ontology state.

### 3.8 Observability
- Structured logging with correlation IDs (console, file, security, audit channels).
- Prometheus metrics endpoint, mode-gated (off/basic/full).
- OpenTelemetry instrumentation helper (`apps/core/lib/skywalking.py`) configures
  an OTLP exporter; no tracing backend ships with the stack — trace export
  requires an externally deployed collector.

## 4. Primary Data Flows

### 4.1 Agent One-Call Analyze
1) Agent calls an MCP analyze tool.
2) API creates a job record and triggers the Temporal analyze workflow.
3) Workflow runs: ingest/normalize -> profile -> quality -> KPI -> charts -> narrative.
4) Artifacts stored in MinIO; manifest returned to the agent.

### 4.2 Streaming Capture Flow
1) Polling CDC (`apps/streaming/cdc_capture.py`) reads changed PostgreSQL rows
   on an interval and publishes `voyant.cdc.v1` change events to a Kafka topic.
2) The windowed-aggregation job consumes sensor/event topics and produces
   closed-window aggregates as `voyant.windowed_aggregation.v1` events.

### 4.3 Governance Flow
1) Governance middleware evaluates audit, RLS, and column-masking policy on
   each call (enforced in the `/sql/query` path).
2) OPA/SpiceDB decisions gate high-risk operations.

### 4.4 MCP Agent Orchestration Flow
1) Agent calls an MCP tool with tenant and trace headers.
2) Voyant API validates the JWT, checks the module-enabled gate and RBAC,
   requests an OPA/SpiceDB decision for high-risk operations, and runs the
   workflow via Temporal.
3) The final result is returned in the synchronous MCP response, or the agent
   polls `/v1/jobs/{id}`.

## 5. API Surface (Registered Routers)

Top-level REST route prefixes registered in `apps/core/api.py`:
`/sources`, `/jobs`, `/sql`, `/governance`, `/presets`, `/artifacts`,
`/analyze`, `/discovery`, `/search`, `/scrape`, `/scraper` (templates),
`/scraper/v2`, `/capsules`, `/ingestion`, `/admin`, `/ontology`, `/ml`,
`/intent`, `/llm`, `/auth`, `/pipelines`, `/dashboards`, `/features`,
`/notifications`, `/workspaces`, `/approvals`, `/webhooks`, `/streaming`,
`/uptp`, `/alerting`, `/sensors`. An MLflow-compatible API is mounted
separately, alongside GraphQL.

Pipeline endpoints cover authoring, DAG validation, transforms catalog, and
import/export. **Pipeline execution is a planned gap** — there is no execution
engine; runs are not executed by the platform today.

## 6. Non-Functional Design
- Performance: adaptive sampling, query limits.
- Reliability: circuit breakers and retries for external services.
- Security: tenant isolation, policy enforcement, audit logs.
- Maintainability: modular workflows and plugin registry.

## 7. Known Gaps (Not Implemented — Do Not Document as Present)
- Pipeline execution engine (authoring/validate/transforms only).
- WAL-based CDC (only polling CDC exists).
- Flink SQL analytics, drift detection, CAPTCHA solving, MySQL/S3 connector
  framework (removed 2026-12-08).
- Data + code co-branching, transactional dataset versioning,
  computed-by-construction lineage, markings propagation, eval framework,
  app-builder governed write-back, edge inference, air-gapped CD, metering,
  marketplace, notebooks, visual pipeline execution, SAP-class connectors,
  PII propagation.

## 8. Deployment Topology
- Core services: API, worker (Temporal), dashboard, Postgres, Redis, Kafka,
  MinIO, Trino, Milvus, Temporal UI, Keycloak, SpiceDB, Vault, SearXNG, MQTT,
  and the Python streaming jobs (CDC capture, windowed aggregation) — a
  ~28-service Docker Compose stack (`infra/standalone/`), plus Helm/k8s charts.
- External agents connect via MCP (JSON-RPC over HTTP) or the REST API using
  JWT authentication.
- See `docs/operations/DEPLOYMENT.md` for runbooks.

## 9. Soma Ecosystem Integration
- Voyant binds to the ACTIVE Soma triad: **somaAgent01** (agent runtime +
  identity via Keycloak OIDC), **somabrain** (cognitive memory + learning),
  **somafractalmemory** (long-term memory store).
- The `SOMA_POLICY_URL` / `SOMA_MEMORY_URL` / `SOMA_ORCHESTRATOR_URL` /
  `SOMA_IDENTITY_URL` environment variables currently point at the DORMANT
  somaAgentHub repository and are being re-pointed to the active triad. Do not
  treat the dormant Hub as the live integration.
- Voyant is a headless capability backend: access is gated by the agent system
  having the Voyant module enabled (MCP tools are exposed per enabled module).
