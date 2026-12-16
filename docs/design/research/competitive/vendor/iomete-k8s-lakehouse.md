# IOMETE — Kubernetes-native lakehouse (vendor deep-dive)

**Date:** 2026-12-16 · **Phase:** RFP requirements input · **Law:** features are copied, CODE is never copied (VOY-EXC-LAW-01/02).
**Vendor:** IOMETE Inc. (Mountain View, CA) — self-hosted ("sovereign") data lakehouse on the customer's Kubernetes, open-core, Apache Iceberg + Apache Spark foundation. Gartner Market Guide for Data Lakehouse Platforms 2025 inclusion (vendor claim). Customers shown on the homepage include OverDrive, Central Bank of Azerbaijan, Pasha Bank, Dell Technologies logo strip, UZcard, Central Bank of Uzbekistan, ministries of Azerbaijan/Uzbekistan (logos only — case-study pages not fetched, `[unverified]` outcomes).
**Positioning in one line:** "Un-SaaS your data" — a managed Iceberg/Spark platform that runs on-prem / private cloud / public cloud / hybrid / air-gapped, with one control plane and many data planes, priced per vCPU on annual subscriptions (from $100k Enterprise / $500k Business Critical, 60-day free trial, no vCPU cap).

---

## 0. Coverage log (URLs fetched, 2026-12-16)

| # | URL | What it gave |
|---|---|---|
| 1 | iomete.com | Homepage: positioning, platform modules, security posture (SOC 2 / HIPAA / GDPR marks), customer logos, cost claims (2–5x vs SaaS) |
| 2 | iomete.com/product/data-platform/platform-overview | Module map: lakehouse(s), SQL editor, Spark jobs, Spark Connect, data catalog, access controls, ML notebooks |
| 3 | iomete.com/product/etl-on-spark | Spark 4.1 jobs (3.5 images), isolated apps, job templates, Job Orchestrator queues, Comet acceleration, marketplace jobs |
| 4 | iomete.com/product/workflow-orchestration | Scheduling, priority + capacity-aware queueing, Airflow plugin, alerting (email/Slack/Teams/PagerDuty/webhooks), REST API |
| 5 | iomete.com/product/sql-editor-notebooks | Worksheets + dashboards, real-time collaboration, Git worksheets, JupyterLab containers, Spark Connect, Arrow Flight |
| 6 | iomete.com/product/interactive-query-engine | Compute clusters per team, executor auto-scaling to zero, Arrow Flight SQL, query monitoring with plans + kill |
| 7 | iomete.com/product/query-federation | JDBC catalogs/tables, files-as-tables, joins across sources on own compute |
| 8 | iomete.com/product/mcp-server | Agent lane: MCP server, statement policy, confirmation, per-call audit, paged results |
| 9 | iomete.com/product/enterprise-rest-catalog | Iceberg REST catalog, credential vending + remote signing, external engines (Spark/Trino/Flink), multi-format Enterprise Catalog (preview) |
| 10 | iomete.com/product/governance/data-security | Access/masking/row-filter policies, tag-based policies, compile-time plan-rewrite enforcement, data_access_audit |
| 11 | iomete.com/product/data-products-domains | Domains = members + resources + namespaces with quotas + data products (view/manage permissions) |
| 12 | iomete.com/product/multi-cluster-lakehouse | One control plane, many data planes; shared users/catalogs/domains; local compute; air-gapped sites |
| 13 | iomete.com/product/event-stream | HTTP JSON → Iceberg ingestion service, replicas, used by platform's own audit pipeline |
| 14 | iomete.com/pricing | PoC 60-day free trial; Enterprise from $100k/yr; Business Critical from $500k/yr (hybrid/multi-cluster, Platinum 30-min Sev 1); FDE services |
| 15 | iomete.com/product/architecture/open-source | Open-core doctrine: Iceberg + Spark, "open core" benefits, claims (100x, PB scale) |
| 16 | iomete.com/resources | Docs portal (Docusaurus) index: guides, integrations (BI/dbt/Airflow/Prefect), API reference |
| 17 | /resources/getting-started/platform-tour | Complete console nav map (user areas + Admin Portal), dashboards w/ PDF export, Resource Bundles, Settings |
| 18 | /resources/user-guide/recently-viewed | Recent-items UX pattern + full user-guide tree |
| 19 | /resources/user-guide/api-reference | REST API served as OpenAPI inside the console; token auth (PAT / service account) |
| 20 | /resources/user-guide/spark-jobs/job-orchestrator | Queue semantics: priorities, FIFO, WRR 90/10, capacity checks, head-timeout/retry/cancel, queue-block reason UI, Helm + system-property config |
| 21 | /resources/user-guide/roles | RBAC: role editor, 5 access levels × resource areas, user + group assignment |
| 22 | /resources/user-guide/system-tables | SQL-queryable platform telemetry: platform_event_logs, data_access_audit, iceberg_commit_report, iceberg_scan_report, query_archive |
| 23 | /resources/user-guide/table-maintenance/run-history-and-metrics | Maintenance runs: filters, Reason column, per-run before/after Metrics, manual trigger, one-active-job guard |
| 24 | /resources/blog/iomete-data-lineage-coverage | Vendor's own honesty post: **native lineage is roadmap Backlog**; catalog = metadata only |
| 25 | github.com/orgs/iomete/repositories | 25 public repos: SDKs (Apache-2.0), marketplace jobs (Apache-2.0), acceptance tests (Gherkin, Apache-2.0), debezium-iceberg-sync-job (Apache-2.0), deployment (HCL), docs; platform core is proprietary (SLA page) |
| 26 | iomete.com/resources (Docusaurus repo cloned: github.com/iomete/iom-docs) | Release notes 4.0.x: MCP Server (17 tools, BETA), Query Scheduling BETA, Event Streams BETA, classification requests w/ review, encrypted secret storage (AES-256-GCM), feature flags |

**Skipped / not fetched (declared):** product pages for BI connectivity, deployment variants, data-mesh/security/integrations architecture tabs, data-platform vertical tabs (13 pages, marketing duplicates), /university, /roadmap (cited second-hand via the lineage blog: lineage = Backlog), case-study detail pages, blog posts other than the lineage one (Comet benchmark "42% less time" Sep 2026 seen in index only — `[unverified]` numbers), third-party reviews (none surfaced with console screenshots in search scope), docs.iomete.com (does not resolve; docs live at iomete.com/resources).

---

## 1. Screenshot evidence log (downloaded AND viewed — 12 of 12 viewed)

| ID | Source | Console surface shown |
|---|---|---|
| iom_01 | /product/etl-on-spark product shot | Spark Applications run list: 30-day histogram (red = failed caps), status tabs (All/Enqueued/Starting/Running/Completed/Aborted/Failed/Paused), filters (Data plane · Namespace, Resource group, Run as user, Triggered by), rows with name + UUID, start ("8 minutes ago / Scheduler"), duration, Driver state, Executor state ("Running 4/4"), namespace, kebab |
| iom_02 | /product/sql-editor-notebooks product shot | SQL Editor: Worksheets tree (My Workspace / Shared / **Repositories = Git worksheets** / notebook examples), per-worksheet compute selector ("bi-endpoint 3/4"), Monaco buffer, **per-statement result tabs** ("1. Total Revenue KPI…", "2. Monthly Revenue T…"), timing "1s 78ms · 30 rows", CSV/JSON export, inline chart builder (X/Y axis pickers, series) and **Add to dashboard** button |
| iom_03 | /product/governance/data-security product shot | Data Security: left sub-nav (Resource-based: Access/Masking/Row Level Filter; Tag-based: Tag Access/Tag Masking; Governance: Classifications, Classification Requests; Tools: Check access NEW). Policy table: name + ID + Enabled, resource chips (spark_catalog.reporting.*), policy items ALLOW/DENY with group/user chips + privilege lists (Select · Update / Insert · Create Table / DENY Delete · Drop) |
| iom_04 | /product/enterprise-rest-catalog product shot | Data Catalog: tabs Data Catalog / Data Explorer / Favorites / Classifications / Classification Requests; search + Catalogs/Schemas/Tags filters + **Deleted toggle**; result rows show catalog, schema, column count, row count, format (iceberg / UNKNOWN), PII tag chip |
| iom_05 | /product/multi-cluster-lakehouse product shot | Admin Portal > Data Planes (Table/Graph toggle): topology graph, "Control plane · 2 of 3 connected", data-plane cards (dp-dev **Disconnected** w/ red broken link, eu-central, default) each with URL, Connected pill, CPU/Mem usage bars; zoom controls, legend |
| iom_06 | /product/interactive-query-engine product shot | Query Monitoring: filters (user chip, Last 1 day, Data plane · Namespace, Compute, More filters); table of queries (SQL preview + UUID, Status, User, Compute cluster, Namespace) with hover popover = full SQL + copy; per-row kebab |
| iom_07 | /product/query-federation product shot | SQL Editor + Database Explorer tree: catalogs incl. **iom_pg_core_db with "E" external badge**, iomete_demo_datasets > schemas > tables/views folders with counts; result grid with per-column sort + filter icons |
| iom_08 | docs platform-tour asset | Admin Portal > Monitoring: embedded cards — Control-Plane health (6 services, 48h uptime bars), Namespace quotas overview (CPU/Mem requests+limits per namespace), SQL query monitoring, External Grafana dashboards (service availability, alerting rules) |
| iom_09 | docs platform-tour asset | Resource Bundles: tabs My/Domain resource bundles, table (ID + UUID, Owner chip "All Company", Resource count "5 Resources", Type "Resource"), New Resource Bundle button; **left nav shows "Schedules BETA"** under Workspace |
| iom_10 | docs platform-tour asset | Job Templates: filters Created by / Run as user / All·Standard·Scheduled / Tags; columns Name, Driver (driver-x-small 1vCPU · 3.9GiB), Executor (Single node), Namespace, Created, **Run as user**, **Schedule ("@every 5m", "Next: in 3 minutes")**, Tags; "Marketplace" button; Resources cards (Spark Jobs, Airflow plugin) |
| iom_12 | release-notes 4.0.0 asset | MCP client session listing the **17 IOMETE MCP tools** (whoami, server_info, list_domains, list_compute_clusters, list_catalogs, list_namespaces, list_tables, search_tables, describe_table, sample_table, run_query, explain_query, get_query_status, get_query_result, cancel_query, plan_column_profile, execute_column_profile) in a coding-agent MCP client |
| iom_13 | docs table-maintenance asset | "Cleanup Orphan Files Run" detail: ID, Status, Operation type, Triggered by, **Reason ("Manually triggered")**, Retry count, Started/Ended/Duration/Created, **Metrics block with Before → After** (data files 301,979 → 1,827; data size 25.96 GB → 10.72 GB; metadata unchanged) |

Plus 3 downloaded-but-unviewed marketing crops (iom_08/09/10 feature webp variants failed hotlink download; superseded by the docs PNGs above). Nothing in this study is described from an unviewed image.

---

## 2. Surface studies

### 2.1 Platform architecture & deployment (control plane / data planes)

- **Capabilities.** One control plane (console, API, identity, catalogs, policies) + a data plane per Kubernetes cluster, connected through a gateway that reports health per plane. Users, catalogs and domains are defined once and shared; compute/jobs/notebooks run locally per cluster. Isolation via K8s namespaces with CPU/memory quotas and priority classes. Air-gapped sites supported (vendor blog 2026-11-26). Install via Helm charts; an IOMETE Operator exists (docs tree, `deployment/operator`); a public `iomete-deployment` repo is HCL (deployment automation — Terraform-class `[inferred]`); ArgoCD and OpenShift guides exist (iom-docs). Acceptance-test repo (Gherkin, Apache-2.0) checks installs end to end.
- **Human lane.** Admin Portal > Data Planes graph (iom_05): per-plane Connected/Disconnected state, CPU/Mem bars, broken-link affordance for a disconnected plane. Monitoring cards for control-plane service health (iom_08).
- **Agent/automation lane.** REST API (OpenAPI in console), Python + Java SDKs (Apache-2.0), feature flags at runtime, Helm system properties. No agent-driven topology changes found `[unverified]`.
- **HITL gates.** RBAC-only (roles, admin roles). No approvals on infra changes found.
- **Versioning/undo.** Release-notes-driven upgrade discipline; storage-migration guide; no config rollback story found `[unverified]`.
- **Evidence.** iom_05, iom_08.

### 2.2 Compute on Kubernetes (compute clusters / query engine)

- **Capabilities.** Compute clusters = dedicated CPU/memory pools per team or workload, sharing Iceberg storage. Executor auto-scaling: starts at one executor, adds under load, **scales idle executors to zero**. Query acceleration toggle per compute: Apache DataFusion Comet native engine on Spark 4 images (one switch, no manual Spark config). Protocols: Arrow Flight SQL, Spark Connect (gRPC), Thrift/JDBC/ODBC/SQLAlchemy. Query monitoring across editor/drivers/jobs in one list with SQL text + physical plan + terminate-runaway. Node Types, Volumes (incl. EMPTY_DIR with node ephemeral-storage reservation), Docker registry settings.
- **Human lane.** Compute page (iom_08 tour asset), per-worksheet cluster selector with live executor count ("bi-endpoint 3/4", iom_02), Query Monitoring (iom_06) with filters and hover-SQL.
- **Agent lane.** MCP tools list compute clusters; run_query executes on a chosen cluster under the caller's policies.
- **HITL gates.** RBAC only ("Can Manage includes Start/Terminate the Lakehouse" — roles doc).
- **Versioning/undo.** N/A for compute config.
- **Evidence.** iom_02, iom_06, iom_08.

### 2.3 Spark jobs, Job Orchestrator & scheduling (the 19 comparison anchor)

- **Capabilities.** Each job = its own Spark application (driver + optional executors, restart policy, max execution duration). Job templates reusable; **Jobs marketplace** for pre-built ingestion/compaction/catalog-sync jobs (open-source `iomete-marketplace-jobs`, Apache-2.0) or publish your own. **Job Orchestrator** (docs/job-orchestrator): separate High/Normal queues, FIFO within queue, **capacity-aware admission** (CPU+memory checked before submit — jobs queue instead of failing on a full cluster), **Weighted Round Robin 90/10** to prevent normal-job starvation, **queue-head blocking prevention** (head-timeout-seconds + head-retry-count → auto-cancel with reason), **job-queue visibility** ("which resource blocks deployment: CPU / Memory / Pods / Storage", queue timeout retries, cancellation reasons, reschedule events), run cleanup w/ retention (30d default), S3 log storage, per-job opt-in Deployment Flow (Legacy vs Priority-Based). Schedules: cron expressions, `@every 5m` shorthand, **"Next: in 3 minutes" preview** (iom_10), concurrency policy `Forbid`/`Allow` (release notes), blank/whitespace schedules rejected, scheduled runs show "Scheduler" as trigger, `Run as user` (human or **Service Account**) per job/schedule. **Query Scheduling BETA** (release notes 4.x): schedule SQL straight from a worksheet (Schedule icon), simple intervals or cron, **query parameters at schedule time**, centralized **Schedules** menu in Workspace (iom_09 nav), run history with task breakdown and execution graphs. Airflow plugin (submit/track/cancel from existing DAGs); alerts to email/Slack/Teams/PagerDuty/webhooks.
- **Human lane.** Spark Applications list (iom_01) with run histogram + state tabs + Triggered-by filter; Job Templates (iom_10) with schedule + next-run; queue-reason detail per docs.
- **Agent lane.** REST + SDKs submit/cancel jobs; Airflow and external schedulers integrate ("could make external schedulers rerun completed work" — release notes show they care about run-state truth for schedulers).
- **HITL gates.** RBAC only. No approval-before-run, no receipt on schedule change found — schedule changes are audited at best via platform_event_logs (see 2.7).
- **Versioning/undo.** Job templates versioned? Not found `[unverified]`. Scheduled job edits update schedule in place (release-notes fix log); failed edits keep previous schedule running for same-namespace edits (documented residual risk for cross-namespace edits).
- **Evidence.** iom_01, iom_09, iom_10, docs/job-orchestrator, release notes (Query Scheduling BETA).

### 2.4 SQL editor, notebooks & BI

- **Capabilities.** Worksheets in personal/shared workspaces with per-worksheet compute cluster, catalog and **variables**; **Git worksheets** (SQL files under version control) and **real-time co-editing**; Monaco-class editor with autocomplete, syntax check ("No syntax issues found"), per-statement execution with **per-statement result tabs**; result grid with per-column sort/filter, CSV/JSON export, **inline chart builder and Add-to-dashboard** (iom_02); dashboards built from results with **PDF export** (platform-tour); query history (time range/status filters, reopen into worksheet); long-term query archive (`query_archive` system table). JupyterLab containers with persistent storage via Spark Connect; IDE development over Spark Connect. JDBC/ODBC/SQLAlchemy + Arrow Flight for external tools; query federation: register a JDBC source with one DDL or attach a JDBC catalog; files (CSV/JSON/ORC/Parquet) as tables (iom_07 shows external catalog badge).
- **Human lane.** iom_02, iom_07 (full editor + explorer views).
- **Agent lane.** MCP run_query/explain_query/get_query_result (paged, ≤10k rows with LIMIT) — but the editor itself has no in-UI assistant found.
- **HITL gates.** None beyond RBAC. No buffer-restatement or approval discipline found (contrast Voyant AC-03-005).
- **Versioning/undo.** Git worksheets = SQL version control (first-class). Worksheet collab history `[unverified]`.
- **Evidence.** iom_02, iom_07.

### 2.5 Data catalog, classifications & lineage

- **Capabilities.** Data Catalog: full-text search over tables (name/column/description — search_typesense in docs), filters (catalogs, schemas, tags), per-table column count / row count / format / tags (iom_04), soft-**Deleted toggle**, Favorites, Data Explorer (catalog > schema > table > columns, partitions, **snapshots**), table details with descriptions, owners, classifications, Iceberg metadata (docs/table-details). **Classifications** (tag governance) with **Classification Requests**: users request add/modify classifications; reviewers approve with feedback and history; approved classifications auto-apply existing security/masking policies (release notes). A **Data Catalog Sync** job (marketplace) indexes metadata — MCP catalog tools read it and warn of staleness. **Lineage: NOT BUILT.** Vendor's own blog (2026-11-26): "Its public Data Lineage roadmap lists native lineage as **Backlog**… The reviewed sources don't verify IOMETE's lineage collector, storage backend, retention period, replay behavior, or export interface." OpenLineage referenced as a testing model only.
- **Human lane.** iom_04 (catalog search), Classification Requests tab = a mini review queue.
- **Agent lane.** search_tables / describe_table / sample_table MCP tools; catalog-sync job.
- **HITL gates.** Classification changes require approval (release notes: "sensitive operations are reviewed, governed, and auditable by design") — the vendor's only clear human-approval gate found.
- **Versioning/undo.** Iceberg snapshots surfaced in Data Explorer (time travel at table level); classification request history; no object-level undo.
- **Evidence.** iom_04, blog/iomete-data-lineage-coverage, release notes (classification requests).

### 2.6 Data security (RBAC, masking, RLS, audit)

- **Capabilities.** Policies: resource-based (grant/deny databases/tables/columns to users+groups) and **tag-based** (classify a column once, e.g. PII, one policy per tag). Masking (transformed values) and row-level filters; "data at rest is never modified". **Enforcement at query compile time via plan rewrite** inside Spark — DataFrame code goes through the same rewrite; masks carry through subqueries, CTEs and joins (product page + comparison table). Denied reads fail before execution. Policies modeled on Apache Ranger with **no separate Ranger install**; policy sync to compute clusters on a short interval, no restart. Audit: every enforcement decision recorded at query time in `data_access_audit` (SQL-queryable), plus Ranger's own ORC audit store on object storage. IAM: Users, Groups, Admin Roles, custom Roles (5 access levels — Can List/Create/Manage/View/Attach — across Lakehouse, Spark Connect, Spark Jobs, Jupyter Notebook, Data Governance, Settings, Secrets; group inheritance; assign to users/groups), LDAP, SSO (SAML 2.0, OIDC, Okta, OneLogin, Entra ID), SCIM. **Resource Bundles (RAS)**: group resources (compute, jobs, Jupyter containers) and grant per-bundle permissions ("nobody has access by default"). Access Tokens: personal + **service accounts**, expiry notifications, token attribution in audit (`token_id`, `token_masked`). Secrets: platform secrets in DB, **AES-256-GCM encrypted, per-domain scope** (release notes 4.0.0); Secrets + Vault credential migration. **Check access** tool (NEW badge, iom_03). Compliance: SOC 2 Type II, HIPAA, GDPR marks + Vanta trust center.
- **Human lane.** iom_03 (policy editor with ALLOW/DENY items), iom_09 (Resource Bundles), roles doc screenshots (unviewed — `[unverified]` visuals).
- **Agent lane.** All data access flows through the same policy engine regardless of client (SQL editor, jobs, notebooks, BI, MCP) — the "engine, not in front of it" claim is the design win.
- **HITL gates.** Classification Requests (above). Policy changes themselves: no approval workflow found (admin edits apply; audit via platform_event_logs).
- **Versioning/undo.** `policyVersion` column in data_access_audit (decisions record which policy version applied). Policy edit history/rollback: not found `[unverified]`.
- **Evidence.** iom_03, iom_09, iom_04, docs/system-tables, docs/roles, release notes (secret storage).

### 2.7 Platform telemetry — system tables (genuinely novel)

- **Capabilities.** `spark_catalog.iomete_system_db` — the platform's own activity is landed as **Iceberg system tables via its Event Stream pipeline** and queried with SQL: `platform_event_logs` (user actions, service operations, success flag, JSON payload, token_id/token_masked for token-level attribution; full token never stored), `data_access_audit` (Ranger-shaped policy decision log: policyId, policyVersion, accessResult, resultReason, clientIP, sessionId, agent host…), `iceberg_commit_report` (per-commit: operation, attempts, added/removed data+delete files, records, sizes, duration), `iceberg_scan_report` (per-scan: planning duration, manifests scanned/skipped, files skipped, delete-file breakdown, filter expression), `query_archive` (long-term query history: statement, source, domain, status, rows, duration, executor time, peak memory, cancelled_by). Feature-flagged per table; from 4.2.0 auto-created with schema evolution.
- **Human lane.** Query them in SQL editor; Monitoring page embeds health/quota/query views (iom_08).
- **Agent lane.** An agent can SQL its own audit trail — direct precedent for receipts-as-queryable-truth.
- **HITL gates.** None (append-only logs).
- **Versioning/undo.** Append-only; retention via query-archive/job-run cleanup settings.
- **Evidence.** docs/system-tables, iom_08.

### 2.8 MCP server — the agent lane (BETA)

- **Capabilities.** Ships with the platform (data-plane component, feature-flagged). **17 tools** (iom_12): identity/discovery (whoami, server_info, list_domains/compute_clusters/catalogs/namespaces/tables), catalog (search_tables, describe_table, sample_table), query (run_query — **read-only by default**; explain_query — **EXPLAIN plan and risk rating without running**; get_query_status/result; cancel_query), profiling (**plan_column_profile → execute_column_profile split**: plan first, run second). **Statement policy** (`services.mcpServer.statementPolicy`) decides which statements run directly and which need **explicit confirmation** (cancelling a query and heavy column profiles also require confirmation). **Rate limits** per user on query/explain/profile. **Paged results** via `pagination.next_cursor` (query results up to 10,000 rows with LIMIT). Runs **as the signed-in user** (OAuth or personal access token) — same access policies/masking as the SQL Editor. Gated by role permission **`mcp/use`** ("Use MCP Server") per domain. **Every tool call audited** in platform_event_logs. Data Catalog tools read catalog sync output (staleness warning documented). Ready-made `discover-then-query` agent prompt shipped. `get_query_status` deliberately no longer returns SQL text (release notes: agents must fetch SQL from get_query_result/cancel_query) — an information-minimization decision.
- **Human lane.** Console API Reference; OAuth sign-in flow.
- **Agent lane.** This whole surface. Vendor positions it against "database credentials for an agent" (unrestricted) and SaaS assistants (data leaves).
- **HITL gates.** Confirmation for policy-flagged statements, cancels and heavy profiles. **No approvals inbox, no REJECT-SELF concept, no receipts/undo** — the confirmation prompt is the only gate; who confirmed is presumably in the audit row `[unverified]`.
- **Versioning/undo.** cancel_query is the only reversal affordance. No undo of executed SQL (read-only default mitigates).
- **Evidence.** iom_12, /product/mcp-server, release notes 4.0.0/4.0.x MCP entries.

### 2.9 Storage layer — Iceberg REST catalog & table maintenance

- **Capabilities.** Managed Apache Iceberg REST catalog is the system of record for table metadata; external engines (own Spark, Trino, Flink) connect with token auth; **credential vending (short-lived) or remote signing (per-file)** — "long-lived keys never sit in job configs"; managed catalogs integrate with Data Security so policies apply to external engines too. Multi-format **Enterprise Catalog (preview)**: Avro/CSV/JSON/ORC/Parquet/text next to Iceberg, no Hive Metastore (migration utility on roadmap). External catalogs attachable: AWS Glue, Nessie, REST, JDBC. Iceberg capabilities leveraged: ACID, time travel + rollback, schema/partition evolution, hidden partitioning, concurrent writes. **Table Maintenance (Beta)**: threshold-driven automation (small avg file size, high delete-file ratio, excessive snapshot count) running compaction (rewrite data files), snapshot expiry, manifest rewrite, orphan-file cleanup **only on tables that need it** ("instead of on a fixed schedule"); per-table and per-catalog run history (iom_13): Status, Operation type, Triggered by, **Reason** (threshold or manual), Retry count, timings, **Before → After metrics per run**; manual Trigger modal; one-active-job-per-table/operation guard; inline failure messages.
- **Human lane.** iom_04 (catalog), iom_13 (run detail w/ before-after).
- **Agent lane.** Marketplace jobs (compaction, catalog-sync) + REST API; no agent-driven maintenance policy found `[unverified]`.
- **HITL gates.** Manual trigger requires permission; automated runs are ungated (by design).
- **Versioning/undo.** Iceberg snapshots = time travel; snapshot expiry is destructive-but-managed (retention config). No per-transaction undo/receipts.
- **Evidence.** iom_04, iom_13, docs/table-maintenance/*, /product/enterprise-rest-catalog.

### 2.10 Ingestion, streaming & federation

- **Capabilities.** **Event Streams (BETA)**: HTTP POST JSON (PAT auth, batch requests) → Iceberg table near real time; replica scaling from console; stop/restart without delete; multi-language code snippets; the platform's own audit + Ranger decisions + Iceberg metrics flow through it into system tables. Kafka path: marketplace "Kafka to Iceberg" job (Structured Streaming); **debezium-iceberg-sync-job** (Apache-2.0): real-time DB → Iceberg replication via Debezium Server, "Kafka-free". Streaming Jobs (Structured Streaming) with scaling. Query federation (JDBC tables/catalogs, files-as-tables). Integrations tree: dbt (adapter archived — replaced? `[unverified]`), Airflow plugin, Prefect, Power BI/Tableau/Redash, SQLAlchemy driver, DataGrip/DBeaver.
- **Human lane.** Event Streams page (tour asset, unviewed detail `[unverified]`), catalog badges for external sources (iom_07).
- **Agent lane.** REST/SDK; no agent-drafted connectors found.
- **HITL gates.** PAT issuance is per-user; secrets human-managed (Secrets surface). No connector-credentials approval flow found.
- **Versioning/undo.** Streams are append-only into Iceberg; not-found for replay controls `[unverified]`.
- **Evidence.** /product/event-stream, release notes (Event Streams BETA), GitHub debezium-iceberg-sync-job listing.

### 2.11 Data products, domains & cost visibility

- **Capabilities.** Domain = members + permissions + resource groups + compute/jobs/notebooks/streams + its own K8s namespace with CPU/mem quotas + **data products** (publish curated datasets with separate view/manage permissions). "Permissions granted directly to users or groups, so nobody has access by default." Shared catalog + one policy set across domains. Cost story: claims 2–5x vs SaaS (own-hardware + cloud-discount capture); "Namespaces, quotas and resource tags show which team consumes what" (cost-visibility use case); per-vCPU annual licensing. **No per-job cost attribution UI, no budget alarms found** — quota overview shows consumption (iom_08), not currency.
- **Human lane.** iom_09 (Resource Bundles), iom_08 (namespace quota consumption bars).
- **Agent lane.** None found.
- **HITL gates.** Publishing data products: permissions exist (view/manage) but no publish-approval flow found `[unverified]`.
- **Evidence.** /product/data-products-domains, iom_08, iom_09, /pricing.

### 2.12 Open-source posture & commercial model

- **Open-core, not open platform.** Public (Apache-2.0 unless noted): Python SDK (`pip install iomete-sdk`), Java SDK, marketplace jobs (Kotlin), spark-job-template, debezium-iceberg-sync-job, spark-tpcds-datagen, acceptance tests (Gherkin), iom-docs (docs source), integration plugins, deployment artifacts (HCL). Archived: dbt adapter, py-hive, singer target, notebook examples. **Platform console/control plane/data plane = proprietary** (Software License Agreement page). Foundations are community OSS: Apache Iceberg, Apache Spark 4.1 (3.5 images), DataFusion Comet (opt-in), Spark Operator on K8s, Ranger policy model (embedded), Nessie integration option, Arrow Flight.
- **Commercial.** 60-day full-platform trial (no vCPU cap, your K8s); Enterprise ≥ $100k/yr; Business Critical ≥ $500k/yr (hybrid/multi-cluster, Platinum support, 30-min Sev 1); FDE/professional services (onboarding, migration, optimization, training) scoped separately. Support tiers Silver/Gold/Platinum with SLA tables.
- **Evidence.** github.com/iomete (25 repos), /pricing, /product/architecture/open-source.

---

## 3. Voyant baseline comparison

Anchors: `apps/core/api.py` spine (40 `add_router` mounts; docs/README §9 measured counts) · receipts + approvals live (15/14) · MCP gateway live (`apps/mcp/*`) · AEGIS governance API-live (09) · CRUCIBLE evals · screens headers read 2026-12-16. IOMETE column = what this study verified today.

| Capability | What Voyant ALREADY has (live or spec) | What IOMETE has | Verdict | Evidence |
|---|---|---|---|---|
| Compute on K8s (20) | `spec-only · gap` targets/autoscale/cost contract; verified quotas cover jobs/storage/workflows only (20 §CRITICAL HONESTY) | Real multi-cluster control plane + data planes; executor autoscale to zero; per-team compute on shared storage; namespace quotas; per-compute acceleration toggle; topology health view | **IOMETE BETTER → ADOPT** | iom_05, iom_08, /product/multi-cluster-lakehouse |
| Spark/ETL job engine (05/19) | Job Center live (create/cancel, Gantt, artifacts); pipelines 05 live + branch→proposal→checks→merge spec | Isolated Spark apps (driver/executor/restart/max-duration), job templates + marketplace, PySpark/Scala/SQL, Spark 4.1 | **IOMETE BETTER → ADOPT** (execution engine + templates) | iom_01, /product/etl-on-spark |
| Pipeline governance / merge gates (05) | Branch→proposal→checks→merge, merge human-only (REJECT-SELF), receipts per merge | Nothing equivalent; jobs are config objects, no proposal/merge workflow | **VOYANT BETTER** | screens/05 §0 vs /product/etl-on-spark |
| Scheduling (19 — the storage-only gap) | Scheduler is **storage-only**: schedules register but firing is API/CI (19 §CRITICAL HONESTY) | Built-in cron + `@every` schedules that actually fire; Job Orchestrator priority queues + capacity checks + WRR + queue-head timeout; next-run preview; concurrency policy; run-as user/service account; Query Scheduling BETA (SQL w/ params, Schedules menu, run history w/ graphs); Airflow plugin | **IOMETE BETTER → ADOPT** (largest delta in the study) | iom_09, iom_10, docs/job-orchestrator, release notes |
| Iceberg storage & table format (05/23) | Delta-class targets in connectors; 23 (Lakebase-class branching/PITR) entirely `spec-only · gap` | Iceberg-native end to end: REST catalog, credential vending/remote signing, snapshots/time travel surfaced in Data Explorer, threshold-driven maintenance w/ before-after metrics | **IOMETE BETTER → ADOPT** (Iceberg-native design behind 05/23) | /product/enterprise-rest-catalog, iom_13 |
| SQL editor (03) | Live Monaco + read-only Trino engine; buffer restatement gate (AC-03-005); Saved Explorations + Compare Sets as governed objects w/ receipts | Live editor: per-statement result tabs, chart-from-result + Add to dashboard, Git worksheets, real-time collab, variables, query history + archive, dashboards w/ PDF export | **PARITY** (IOMETE wins analyst UX; Voyant wins governance/agent discipline) | iom_02, iom_07 vs screens/03 |
| Catalog & lineage (09) | Governance hub live (policies/contracts/quotas/catalog/lineage tabs); `apps/lineage/*` live; AEGIS editors API-live | Catalog search/explorer/snapshots/tags live; **lineage = roadmap Backlog** (vendor's own blog); no lineage event store | **VOYANT BETTER** | blog/iomete-data-lineage-coverage |
| RBAC & data security (13) | Tenant binding fail-closed (403) live; Keycloak; AEGIS RLS/masks/cell-security/ABAC API-live, UI `spec-only`; REJECT-SELF | Shipped UI + **engine compile-time plan-rewrite enforcement** (masks/RLS survive CTEs/joins/DF code), tag-based policies, Resource Bundles, LDAP/SSO/SCIM, service accounts, Check-access tool, `data_access_audit` | **IOMETE BETTER → ADOPT** (enforcement point + shipped policy UI) — Voyant keeps REJECT-SELF/fail-closed lead | iom_03, /product/governance/data-security, docs/roles |
| Cost & quotas (12/20) | Quotas live (jobs/storage/workflows/concurrent); budgets + spend aggregation `spec-only` (gaps G8/G9) | Namespace quotas + consumption bars + resource tags ("know what each team uses"); per-vCPU licensing; **no per-job cost attribution, no budget alarms found** | **PARITY** (both partial; different halves) | iom_08, /pricing vs screens/12 §gaps |
| Ingestion (02) | Sources/Job Center/connector wizard live; scraper suite live; Connector Studio `spec-only` | Event Stream HTTP→Iceberg (console-deployed), Kafka→Iceberg job, Kafka-free Debezium CDC job (OSS), JDBC federation; no agent-drafted connectors | **PARITY** (Voyant breadth + scrapers; IOMETE self-feeding event pipeline) | /product/event-stream, GitHub vs screens/02 |
| Dashboards (11) | Workspaces + dashboard builder + widget library live; alerts spec | Dashboards born from SQL results (chart builder, Add-to-dashboard), PDF export; Grafana embeds for ops; no widget library | **VOYANT BETTER** (builder depth) — adopt PDF export + chart-from-result | iom_02, iom_08 vs screens/11 |
| Agent/automation lane (07/MCP) | MCP gateway live: grants `execute:tool:<name>`, unpermitted tools invisible, REJECT-SELF, receipts per call | MCP server BETA: 17 tools, runs as signed-in user, read-only SQL default, statement policy + confirmations, rate limits, **explain_query plan + risk rating before running**, plan/execute profile split, paged results, `mcp/use` permission, per-call audit | **PARITY** (Voyant wins gates/receipts; IOMETE wins pre-flight risk + confirmation ergonomics) | iom_12, /product/mcp-server vs screens/07, 09 |
| HITL / approvals (14/15) | Approvals Inbox ONE queue for all decision classes + diff/blast-radius/lineage/policy-trace; receipts ledger + inverse-receipt undo (engine live, exposure gap) | RBAC-only gates; **Classification Requests** is the single review queue found (request → reviewer feedback → auto policy enforcement). No receipts, no before/after transaction ledger, no undo | **VOYANT BETTER** | release notes vs screens/14/15 |
| Security/encryption (13) | Tenant binding 403 fail-closed; Keycloak SSO; policy-store outage → DENY | AES-256-GCM per-domain secret storage; credential vending/remote signing (no long-lived keys); air-gapped installs; SOC 2 II/HIPAA/GDPR marks | **PARITY** (adopt credential vending) | release notes, /product/enterprise-rest-catalog |
| Platform telemetry (15/22) | Audit feed + receipts data live; 22 monitoring `spec-only` in parts | SQL-queryable system tables: event logs w/ token attribution, policy-decision audit, Iceberg commit/scan reports, query archive w/ perf metrics | **IOMETE BETTER → ADOPT** (queryable telemetry shape; receipts still stronger for transactions) | docs/system-tables |
| Table maintenance automation (05/22) | Quality/drift remediation cards spec (VOY-05-903/904); no Iceberg maintenance surface | Threshold-driven compaction/expiry/manifest-rewrite/orphan-cleanup, per-run before/after metrics + Reason, manual trigger, run history | **IOMETE BETTER → ADOPT** | iom_13, docs/table-maintenance |
| Multi-tenancy topology (12/20) | Tenants + realms + JWT↔X-Tenant-ID binding live (403) | Domains + data planes per K8s cluster + shared identity/catalogs; topology health view | **IOMETE BETTER → ADOPT** (topology UX; Voyant keeps binding law) | iom_05 vs screens/12/13 |
| Open-source posture | Voyant code stays open source (VOY-EXC-LAW-01) | Open-core: SDKs/marketplace/docs/tests OSS (Apache-2.0); platform proprietary SLA | **VOYANT BETTER** | github.com/iomete vs exceeds-register §0 |
| Notebooks / data science (32) | 32-notebooks screen decided in (wave 2) | JupyterLab containers + Spark Connect, ML quickstart, per-container persistent storage | **PARITY** (32 spec vs shipped containers) — adopt container-lifecycle UX | /product/sql-editor-notebooks |

**Tally (19 rows): VOYANT BETTER 6 · IOMETE BETTER 7 · PARITY 6.**

---

## 4. HITL honesty statement (mandated)

IOMETE is, at its core, an **RBAC-governed human platform with one review queue (Classification Requests) and one agent confirm-gate (MCP statement policy)**. There is **no receipts ledger, no before/after transaction record for data writes, no inverse-receipt undo, no REJECT-SELF discipline, no approvals inbox** for grants/deploys/schedule changes, and no eval gates. Its strongest trust primitives are: engine-enforced policies, per-call/per-decision audit tables, token-level attribution, and read-only-by-default agent SQL. Where Voyant's law is "agents propose, policy routes, humans decide, receipts land", IOMETE's is "roles decide, the engine enforces, the audit table remembers". These compose well — adopt the enforcement and observability primitives, keep our gates.

---

## 5. Best-of-each picks (feature adoption at design level — never code)

| # | Feature to adopt (IOMETE has it better) | Target VOY-* rows | Design note (clean-room) |
|---|---|---|---|
| 1 | **Admission-controlled job scheduling**: priority queues (High/Normal), FIFO within queue, CPU/mem capacity check before submit, weighted round-robin anti-starvation, queue-head timeout → retry → cancel-with-reason | VOY-19-101…105 (new gap rows for 19) | Closes the storage-only scheduler gap; our layer adds receipt per schedule change + human-only run-as (already 19 law) |
| 2 | **Queue legibility**: "why is this run queued / which resource blocks it (CPU/Mem/Pods/Storage) / runs ahead / next-run preview / concurrency policy Forbid-Accept" | VOY-19-106…108 | Matches our honest-status law (N-02): never show Running when Enqueued |
| 3 | **Query scheduling from the SQL console**: schedule a saved query with parameters, run-as user or service account, centralized Schedules menu, run history with execution graphs | VOY-03-101…103 + VOY-19-109 | Our delta: schedule creation is an approval item + receipt (13.1.3 exceeds row) |
| 4 | **Pre-flight risk rating in the agent lane**: explain tool returns plan + risk rating without executing; heavy operations split into plan → execute with explicit confirmation; per-user rate limits; paged agent results | VOY-07-101…104 (MCP gateway contract) | `voyant.sql` gains explain+risk preflight; confirmation maps to our Approvals Inbox instead of a bare prompt; REJECT-SELF unchanged |
| 5 | **Engine-compile-time policy enforcement**: masks/RLS applied in the query plan rewrite so DataFrame code, CTEs, joins and subqueries cannot bypass them; denied reads fail before execution | VOY-09-101…102 (AEGIS enforcement rows) | AEGIS already models RLS/masks; adopt the "one enforcement point for every access path" contract + Check-access tool |
| 6 | **Tag-based policies + classification request review**: classify a column once (PII), one policy per tag; classification changes go through a review queue and auto-apply dependent policies on approval | VOY-09-103 + VOY-14-101 | Maps onto our Approvals Inbox (one queue, more decision classes) — their queue is the seed, ours is the superset |
| 7 | **Queryable platform telemetry**: audit/decision/commit/scan/query-history as first-class SQL-queryable tables with token attribution and before/after per operation | VOY-15-101…102 + VOY-22-101 | Receipts ledger stays the transaction truth; adopt the commit/scan-report + query-archive shape for data-plane observability |
| 8 | **Threshold-driven table maintenance with per-run Before → After metrics and Reason** (only tables that need it, one-active-job guard, manual trigger modal) | VOY-05-101…102 + VOY-22-102 | Our receipts extend it: every maintenance run gets a receipt with the same before/after block (iom_13 is the visual precedent) |
| 9 | **Multi-cluster topology view**: control plane + N data planes with per-plane health/CPU/Mem, shared identity+catalogs, per-plane isolation | VOY-20-101…102 + VOY-12-101 | Combine with our tenant-binding law; topology state must obey honest-status semantics |
| 10 | **Credential vending / remote signing** for object storage access (short-lived credentials or per-file signing; no long-lived keys in job configs) | VOY-13-101 + VOY-09-104 | Security win for connector/agent jobs; pairs with human-only secret binding (09 §6) |
| 11 | **Jobs marketplace + templates**: pre-built ingestion/compaction/catalog-sync templates, publish-your-own, per-template "Run as user" + tags | VOY-02-101…102 | Feeds the Octoparse-class template gap (must-match row "template catalog depth") |
| 12 | **SQL editor ergonomics**: per-statement result tabs, chart-from-result with Add-to-dashboard, Git-backed SQL worksheets, dashboard PDF export | VOY-03-104…105 + VOY-11-101 | Keep buffer-restatement gate (AC-03-005) — they have the ergonomics, we have the discipline |
| 13 | **Self-feeding ingestion endpoint**: an Event-Stream-class HTTP→lakehouse service whose first customer is the platform's own audit/telemetry pipeline | VOY-02-103 | Elegant dogfooding pattern for receipts + 10-streaming ingestion |
| 14 | **Executor scale-to-zero + one-switch native query acceleration per compute** | VOY-20-103 | Compute economics row for 20; cost story strengthens 12/20 |

---

## 6. Honesty notes

- Lineage: **do not** credit IOMETE with lineage — their own 2026-11-26 blog says native lineage is roadmap Backlog and the catalog shows metadata only. Voyant's `apps/lineage/*` is the differentiator.
- MCP server, Event Streams, Query Scheduling, Table Maintenance are all labeled **BETA** by the vendor; treat shipped-behavior claims accordingly (screens viewed = shipped UI, fine; long-term behavior `[unverified]`).
- The "100x faster", "2–5x cost savings", "PB+ scale" marketing figures are vendor claims, unverified here.
- "Schedules BETA" (iom_09 nav) has **no public docs page yet** — surface exists in console; depth `[unverified]` beyond the Query Scheduling release-note block.
- Compliance marks (SOC 2 II, HIPAA, GDPR) are vendor-posted with a Vanta trust-center link; certificates not inspected `[unverified]`.
- No third-party console reviews were found in this pass; all console evidence is vendor-published (product shots + docs assets + release-note images), each one downloaded and visually inspected.
- Terraform-class deployment: `iomete-deployment` repo is HCL-tagged; README fetch 404'd — provider existence `[unverified]`.
- dbt adapter repo is archived; current dbt support level `[unverified]` (docs tree lists a dbt getting-started tutorial).
