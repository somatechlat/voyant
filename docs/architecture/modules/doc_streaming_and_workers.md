# Streaming and Workers Module

> **Source date**: 2026-12-08 (verified against the 2026-12-08 code audit)
> **Files examined**: `apps/streaming/`, `apps/worker/worker_main.py`, `apps/worker/workflows/`, `apps/worker/activities/`

## Overview

The streaming and workers module has two major components:

1. **Streaming** (`apps/streaming/`) — Polling-based PostgreSQL change-data capture to Kafka, Python tumbling-window aggregation over Kafka topics, and a Kafka I/O helper. There is no Flink SQL and no Flink job artifact in this repository.
2. **Worker** (`apps/worker/`) — The Temporal worker process that executes all workflows and activities

---

## Streaming (`apps/streaming/`)

### Directory Structure

```
apps/streaming/
├── activities.py            # Temporal activities for the Flink JobManager REST bridge
├── flink_client.py          # Flink JobManager REST API client (JAR submit/lifecycle)
├── workflow.py              # Temporal workflow wrapping the Flink REST activities
├── cdc.py                   # Polling-based PostgreSQL CDC capture engine
├── cdc_capture.py           # Long-running CDC capture job (Kafka sink, cursor state)
├── kafka_io.py              # Kafka produce/consume helpers
├── windowed_aggregation.py  # Tumbling-window aggregation engine (Python)
├── windowed_job.py          # Long-running windowed-aggregation job (Kafka→Kafka)
└── api.py                   # Streaming REST API (17 endpoints)
```

### Change Data Capture (`cdc.py`, `cdc_capture.py`) — Polling, Not WAL

Real change capture implemented in Python. Stated honestly:

- Supported source: PostgreSQL via `psycopg` 3. Other engines raise `CDCError`.
- `snapshot`/`initial` mode reads every requested row and emits it as a change
  event (`op: "r"`).
- `streaming` mode is **POLLING-based incremental capture**: it re-reads rows
  whose monotonically increasing cursor column advanced since the last poll
  (`op: "c"`). It cannot distinguish INSERT from UPDATE and does NOT capture
  DELETEs. True WAL-based CDC is not implemented (the former WAL CDC stack was
  removed in the 2026-12-08 cleanup).
- Change events are published to a Kafka sink topic as `voyant.cdc.v1`; cursor
  positions persist to a JSON state file so restarts resume instead of
  re-reading.

### Windowed Aggregation (`windowed_aggregation.py`, `windowed_job.py`)

Python tumbling-window engine run as a continuous Kafka→Kafka stream: readings
are consumed from a source topic, aggregated per (group, metric) window, and
each closed window is produced as a `voyant.windowed_aggregation.v1` event.
This is the stream-analytics implementation used because the repository ships
no Flink job artifact (JAR). Runs as the `voyant_windowed_aggregation` service
in the standalone compose stack (the CDC capture job runs as
`voyant_cdc_capture`).

### `flink_client.py` — Flink REST Bridge (Optional)

HTTP client for an Apache Flink JobManager REST API, built on `httpx`. Present
as an operational bridge only: the repository ships no Flink job JAR and no
Flink SQL; submitting jobs requires an external Flink cluster and artifact.

| Method | Description |
|---|---|
| `get_overview` | Cluster stats (slots, task managers) |
| `list_jobs` | List all Flink jobs |
| `upload_jar` | Upload a JAR file; returns JAR ID |
| `submit_jar` | Submit a JAR for execution; returns job ID |

**Error handling**: `FlinkClientError` for connection failures, API errors, missing job IDs, and file not found.

### `activities.py` — `StreamingActivities`

Temporal activities wrapping the REST bridge above:

| Activity | Description |
|---|---|
| `get_cluster_overview` | Health check — fetches cluster stats |
| `list_running_jobs` | Lists all running Flink jobs |
| `submit_streaming_job` | Checks slots, uploads JAR if needed, submits via `FlinkClient.submit_jar()` |

`FlinkJobResult` (dataclass): `success`, `job_id`, `message`, `details`.

### `workflow.py` — `StreamingJobWorkflow`

Temporal workflow that validates cluster health via `get_cluster_overview`
(30s timeout) and submits a streaming job via `submit_streaming_job` (5min
timeout), returning a `FlinkJobResult`. `StreamingJobInput`: `job_name`,
`job_type`, `source_topic`, `sink_topic`, `config`.

---

## Worker (`apps/worker/`)

### `worker_main.py` — Temporal Worker Entrypoint

#### Initialization Sequence

1. **`_setup_django()`** — Configures Django ORM for activities that use it. Sets `DJANGO_SETTINGS_MODULE` and calls `django.setup()`.
2. **Metrics server** — Starts Prometheus exposition server on `worker_metrics_port` (default 9090).
3. **Temporal connection** — Connects via `get_temporal_client()`.
4. **Register workflows and activities** (see below).
5. **Signal handlers** — `SIGINT` and `SIGTERM` for graceful shutdown.
6. **Worker creation** — `Worker(client, task_queue, workflows, activities, activity_executor, interceptors)`.
7. **Run** — `await worker.run()`.

#### Worker Modes

**`settings.worker_mode`** controls which workflows/activities are registered:

##### `"scraper"` Mode (dedicated scraping worker)

| Workflows | Activities |
|---|---|
| `ScrapeWorkflow` | `FetchActivities.fetch_page`, `FetchActivities.deep_archive`, `ParseActivities.extract_data`, `ParseActivities.process_ocr`, `ParseActivities.transcribe_media`, `ParseActivities.parse_pdf`, `StorageActivities.store_artifact`, `StorageActivities.finalize_job` |

##### `"full"` Mode (default — all workflows and activities)

**Workflows** (registered in `worker_main.py`; count verified in CI):

| Workflow | Source |
|---|---|
| `IngestDataWorkflow` | `apps.worker.workflows.ingest_workflow` |
| `ProfileWorkflow` | `apps.worker.workflows.profile_workflow` |
| `AnalyzeWorkflow` | `apps.worker.workflows.analyze_workflow` |
| `QualityWorkflow` | `apps.worker.workflows.quality_workflow` |
| `BenchmarkBrandWorkflow` | `apps.worker.workflows.benchmark_workflow` |
| `DetectAnomaliesWorkflow` | `apps.worker.workflows.operational_workflows` |
| `AnalyzeSentimentWorkflow` | `apps.worker.workflows.operational_workflows` |
| `FixDataQualityWorkflow` | `apps.worker.workflows.operational_workflows` |
| `ForecastWorkflow` | `apps.worker.workflows.operational_workflows` |
| `SegmentCustomersWorkflow` | `apps.worker.workflows.segmentation_workflow` |
| `LinearRegressionWorkflow` | `apps.worker.workflows.regression_workflow` |
| `ScrapeWorkflow` | `apps.scraper.workflow` |
| `DeepResearchWorkflow` | `apps.scraper.deep_research_workflow` |
| `StreamingJobWorkflow` | `apps.streaming.workflow` |
| `SandboxWorkflow` | `apps.worker.workflows.sandbox_workflow` |
| `CapsuleWorkflow` | `apps.worker.workflows.capsule_workflow` |
| `DeepResearchWorkflowV2` | `apps.scraper.deep_research.workflow` |
| `GDPRDeletionWorkflow` | `apps.worker.workflows.gdpr_deletion` |

**Activities**, grouped by domain:

| Domain | Activities | Source |
|---|---|---|
| **Ingestion** | `run_ingestion`, `sync_airbyte`, `validate_contract_activity`, `record_lineage_activity` | `IngestActivities` |
| **Profiling** | `profile_data` | `ProfileActivities` |
| **Analysis** | `fetch_sample`, `run_analyzers` | `AnalysisActivities` |
| **Generation** | `run_generators` | `GenerationActivities` |
| **KPI** | `run_kpis` | `KPIActivities` |
| **Quality** | `fetch_sample`, `run_quality_checks` | `QualityActivities` |
| **Statistics** | `calculate_market_share`, `perform_hypothesis_test`, `describe_distribution`, `calculate_correlation`, `fit_distribution` | `StatsActivities` |
| **ML** | `cluster_data`, `train_classifier_model`, `forecast_time_series`, `train_regression_model` | `MLActivities` |
| **Discovery** | `search_for_apis`, `scan_spec_url` | `DiscoveryActivities` |
| **Operational** | `detect_anomalies`, `analyze_sentiment_batch`, `fix_data_quality`, `clean_data` | `OperationalActivities` |
| **Scraper** | `fetch_page`, `deep_archive`, `extract_data`, `process_ocr`, `transcribe_media`, `parse_pdf`, `store_artifact`, `finalize_job` | `FetchActivities`, `ParseActivities`, `StorageActivities` |
| **Search** | `execute_searxng_query` | `SearchActivities` |
| **Streaming** | `get_cluster_overview`, `list_running_jobs`, `submit_streaming_job` | `StreamingActivities` |
| **Sandbox** | `run_python_sandbox` | `SandboxActivities` |
| **Capsule** | `load_capsule`, `eval_condition`, `substitute_params`, `execute_step`, `cross_validate`, `generate_artifacts`, `store_report` | `CapsuleActivities` |
| **Deep Research V2** | `generate_queries`, `search_all_engines`, `fetch_octopus`, `extract_content`, `score_sources`, `deduplicate`, `synthesize`, `cross_validate`, `generate_report`, `store_artifact` | `DeepResearchActivities` |
| **GDPR** | GDPR deletion activities | `GDPRDeletionActivities` |

Note: the former CDC Temporal workflow (`cdc_workflow.py`) was removed in the
2026-12-08 cleanup. CDC now runs as a long-running process
(`apps/streaming/cdc_capture.py`), not as a Temporal workflow.

### Activity Executor

- `ThreadPoolExecutor` with configurable `max_workers`
- Default: `min(32, cpu_count * 5)`
- Override via `TEMPORAL_ACTIVITY_MAX_WORKERS` env var

### Interceptors

- **`MetricsInterceptor`** — Cross-cutting concern for Prometheus metrics on all activity/workflow executions

---

## Workflow Files Reference

| File | Workflows |
|---|---|
| `ingest_workflow.py` | `IngestDataWorkflow` |
| `profile_workflow.py` | `ProfileWorkflow` |
| `analyze_workflow.py` | `AnalyzeWorkflow` |
| `quality_workflow.py` | `QualityWorkflow` |
| `benchmark_workflow.py` | `BenchmarkBrandWorkflow` |
| `operational_workflows.py` | `DetectAnomaliesWorkflow`, `AnalyzeSentimentWorkflow`, `FixDataQualityWorkflow`, `ForecastWorkflow` |
| `segmentation_workflow.py` | `SegmentCustomersWorkflow` |
| `regression_workflow.py` | `LinearRegressionWorkflow` |
| `sandbox_workflow.py` | `SandboxWorkflow` |
| `capsule_workflow.py` | `CapsuleWorkflow` |
| `gdpr_deletion.py` | `GDPRDeletionWorkflow` |

---

## Dependencies and Integration Points

- **Temporal** — Workflow orchestration (client from `apps.core.lib.temporal_client`)
- **Kafka** — CDC change events, sensor readings, windowed aggregation source/sink topics
- **PostgreSQL (via psycopg 3)** — Polling CDC source
- **Django ORM** — Required for activity persistence (initialized via `_setup_django()`)
- **Prometheus** — Metrics exposition on `worker_metrics_port`
- **SearXNG** — Sovereign search engine for deep research

## Security Measures

- Graceful shutdown on `SIGINT`/`SIGTERM`
- Activity executor bounded by `max_workers` config
- Scraper mode isolates scraping activities from other workflows
- `MetricsInterceptor` for observability
