# A2A Ledger (append-only — never delete entries)

## 2026-12-08 — opencode-mimo
- Session: hard-removal of fake / incomplete / aspirational / dead code across the Voyant repo,
  followed by ISO-compliant function-gap specification and Palantir-parity open-source plan.
- Claims filed in `CLAIMS.md` (5 workstreams). No prior ACTIVE claims found.
- Policy: DEAD->delete, FAKE->delete surface, ASPIRATIONAL->delete, tiny-fix-incomplete->fix,
  real working code untouched. No commits without review; changes left in working tree first.
- No peers contacted (no INBOX/OUTBOX entries at session start).

## 2026-12-08 — opencode-mimo-subagent
- Deliverable: `docs/plans/2026-12-08-VOYANT-V5-OPEN-PALANTIR-MASTER-PLAN.md` (v5 master plan:
  thesis + 5 kill-shots, 10 product principles, target architecture mapped to existing modules,
  roadmap M0–M6 with acceptance gates and ~404 engineer-week effort model, risks, metrics,
  codebase reuse/rewrite/delete appendix).
- Written under the lead agent's ACTIVE `docs/**` claim (Palantir parity plan workstream).
- Verified repo baseline in code before writing (ontology/governance/pipelines modules, app layout,
  A2A protocol). No code changed; no commits made; no peers contacted.
| 2026-12-08 | opencode-mimo-subagent | docs/rfp/RFP-13..18 (6 files) | WROTE | RFP series 13-18 delivered (PANTHEON, PHAROS, ARGUS, ARTEMIS, AGORA, FORTUNA); evidence cited from repo audit 2026-12-08 |
| 2026-12-08 | opencode-mimo-subagent | docs/rfp/RFP-13..18 | DONE | 6 RFPs finalized: cross-refs aligned to RFP-01..10 roles (MNEMOSYNE=versioning, FATES=lineage, CRUCIBLE=evals); Have/Partial/Missing: 13=0/5/1, 14=0/2/3, 15=0/4/2, 16=6/2/4, 17=1/4/2, 18=1/3/3 |

## 2026-12-08 — opencode-mimo (workstream B2)
- Hard cleanup of apps/{ml_platform,intent,scraper,streaming,pipelines,worker,ontology,uptp_core}
  complete. Changes left in working tree (no commits) per policy.
- DELETED surfaces: pipeline run API + PipelineStepRun model (migration
  apps/pipelines/migrations/0002_remove_pipelinesteprun.py; PipelineRun KEPT — hard import at
  apps/graphql/schema.py:187 blocks removal); ml_platform drift.py + DriftReport model + GET
  /ml/deployments/{id}/drift (migration apps/ml_platform/migrations/0004_remove_driftreport.py);
  scraper captcha modules + /captcha/* endpoints; streaming submit_sql_query + /sql/submit +
  create_kafka_consumer; worker cdc_workflow.py + unregistered connect_airbyte_source and
  duplicate forecast_time_series activities.
- FIXED fake->real: ml batch_predict (real synchronous chunked predict); intent fallback plans now
  explicit status=unavailable (no fabricated steps); intent kpi/scrape tool handlers wired to real
  modules; scraper template run dispatches real ScrapeWorkflow (apps.scraper.workflow); ontology
  default_permission_check now enforces the authenticated user's permissions and undo handlers
  revert action-added fields.
- CROSS-PARTITION for peers: dashboard view-models.ts:158 and view-drift.ts:106,129 still call the
  removed /ml/deployments/{id}/drift (and nonexistent /drift/acknowledge) — workstream C to clean.
  PipelineRun model removal is unblocked once apps/graphql/schema.py:187 stops importing it —
  lead to schedule the follow-up migration.

## 2026-12-08 — opencode-mimo-subagent (RFP 10–12)
- Deliverables: `docs/rfp/RFP-10-CRUCIBLE-V5.md`, `docs/rfp/RFP-11-DELPHI-V5.md`, `docs/rfp/RFP-12-PRISM-V5.md`
  (AI evals & assurance; NL platform operator / AI FDE; analytics & visualization).
- Written under the lead agent's ACTIVE `docs/**` claim; new files only; no code changed; no commits made.
- Every "Voyant today" claim verified against the post-cleanup working tree with file:line evidence
  (apps/ml_platform/api.py:823-938 + models.py; apps/intent/engine.py + api.py; apps/mcp 80 tools counted
  via @mcp_app.tool; apps/dashboard_builder 11 endpoints; dashboard/src views/components).
- Corrections to brief figures documented in-doc: TOOL_CATALOG 58 tools / allowlist 60 (not 67);
  dashboard_builder 11 endpoints (not 12); dashboard has 9 components / 27 views (brief said 20 components);
  WidgetType declares 13 types (UI palette 5); Apache ECharts is an ASF TLP (not incubating);
  MLflow is a Linux Foundation project (NOT ASF) — affects RFP-10 build-vs-adopt analysis.
- Cross-refs aligned to sibling RFP naming map (PYTHIA 09, AUGUR 01, NOMOS 02, CHRONOS 03, MNEMOSYNE 06,
  FATES 07, AEGIS 08) discovered in docs/rfp/ written by parallel subagents.

## 2026-12-08 (lead) — Post-purge hard-removal residuals + infra hardening
- **Purge complete:** MiMo key redacted across 225 commits (0 blobs/commits/objects contain it);
  history force-pushed to `origin/main` (all SHAs changed; backup branch `backup-pre-purge-*` local).
- **Residual removals:** `PipelineRun` model + GraphQL type + resolver (migration
  `pipelines/0003_remove_pipelinerun`); 6 dead `captcha_*` settings; dashboard drift surface
  (`view-drift.ts`, routes, DriftReport UI); `_run_inline` shadow executor deleted —
  Temporal start failures now fail closed (503 + job FAILED). `dr_fetch_octopus` no longer
  silently switches engines. Stale `voyant_lago_*` + `lago` DB/column remnants removed from
  infra scripts.
- **Capsule-v2 realignment:** model + export/import + API now implement somaAgent01
  `capsule-v2` (brain/tool_policy/memory_pointer/neuromodulator_state);
  `execution_graph/parameters_schema/rbac_rules` = documented `voyant_extensions`.
  Migration `capsules/0003_capsule_brain_capsule_memory_pointer_and_more`. Round-trip tests added.
- **No-fallback policy:** SQLite fallback + insecure secret-key fallback removed from
  `voyant_project/settings.py` (fail-closed: DATABASE_URL/SECRET_KEY required).
- **Docker hardening:** all 21 images tag@digest pinned (digests verified via registry/local);
  12 healthchecks added; compose validated.
- **Docs truth:** `docs/README.md` current-state metrics corrected (dead links to deleted
  CONNECT/COMPETITIVE/system-architecture docs fixed); `doc_counts.json` regenerated via
  `verify_doc_counts.py --update` (459 decorators / 80 tools / 25 apps / 170 paths — gates green).
- **Master plan:** §3.10 module codenames (AUGUR..FORTUNA) + §3.11 binding decisions added.

### 2026-12-09 (lead) — FLIGHTBOOK established + multi-agent operation
- Created `docs/operations/FLIGHTBOOK.md` (VOYANT-OPS-FLIGHTBOOK-1.0): 10 Prime
  Directives (NO FAKE, NO FALLBACKS/fail-closed, MEASURED TRUTH, REAL INFRA,
  nothing done without proof, HARD GATES, honest attribution, security-never-a-
  fallback, delete-don't-decorate, report-failure-as-failure), the mandatory
  test-after-every-development cycle (SPECIFY→IMPLEMENT→TEST→VERIFY→GATE), the
  independent QC protocol (§4), and proven milestone gates M0–M6 (§5).
- Binding on every agent. Author of a change may not verify it (two-party rule).
- Deploying specialized agents under the Flightbook: Docs/Truth Agent (M0.2 doc
  metric reconciliation), ADR Agent (M0.6 kernel ADRs). Lead drives the stack
  verification + M0.1 test-suite-green (critical path) directly.
- Root cause of earlier infra flakiness: Docker Desktop auto-updater killed the
  engine mid-build (rpc EOF). Disabled auto-update (DisableUpdate=true); engine
  stable at 29.10.1.

## 2026-12-09 — kernel-design subagent (M0.6: four M1-subsystem ADRs)
- Deliverables (new files, `docs/architecture/adr/` only): `005-lineage-event-schema.md`,
  `006-marking-lattice-propagation.md`, `007-odl-v1-ontology-definition-language.md`,
  `008-versioning-store-choice.md`; index updated in `adr/README.md`.
- 005: OpenLineage RunEvent core + custom facets (code/ontology/markings/agent/eval/version);
  Postgres append-only event log, graph = derived index; "untracked write = red build" via
  static AST write-path registry + dynamic write↔event 1:1 E2E gate; transactional outbox
  (fail-closed: no event → no commit).
- 006: marking = (level, compartment-set) product lattice; join-most-restrictive propagation
  over declared inputs, scope-max on undeclared (fail-closed); declassify only via privileged
  role + reason + immutable audit; one policy schema → three gates (SQL, API serialization,
  LLM-context) + shared conformance suite (PD-8).
- 007: ODL v1 canonical YAML/JSON schema (object/link/interface/action/function/policy
  sections), all-or-nothing validation w/ actionable errors, three-way document merge with
  security elements never auto-merging, mapping table onto `apps/ontology/models.py`;
  OWL/JSON-LD/OSI remain adapters (golden-file round-trip = M1 gate).
- 008: D1 decision framework for Nessie vs Iceberg-native tags + spike brief (M2.a, 2 ew);
  provisional lean = Postgres-mediated ref catalog (no new service), explicitly "to be
  confirmed by spike measurements"; zero measured numbers asserted anywhere (PD-3/PD-10).
- Status: all four Proposed; committed nothing — left for Lead review. No code touched;
  files written only under `docs/architecture/adr/` per constraint. ADR claims consistent with
  lead's ACTIVE `docs/**` claim.

## 2026-12-09 — Docs/Truth Agent (M0.2: doc metric reconciliation)
- **One measured source of truth (PD-3).** `scripts/verification/verify_doc_counts.py`
  extended 4 → 11 measured counts, each with its counting basis documented in the
  docstring; `doc_counts.json` regenerated; `check_doc_truth.py` rewritten (old
  CLAIM_PATTERNS matched 1 of 7 targets — effectively a dead gate) → now lints **40
  numeric claims** across root README, `docs/README.md` §9, `DEPLOYMENT.md`, FR-spec
  §4.2 and master-plan §1.3+baseline. Both scripts run green at handoff.
- **Canonical counts (measured 2026-12-09):** Python 122,775 LOC (all `*.py` excl.
  migrations/`__pycache__`/`.venv`/node_modules, `wc -l` semantics) · TS 16,109 LOC ·
  Django apps 25 (28 packages under `apps/`) · REST route declarations 459 (440 `/v1/`
  + 19 MLflow-mounted) · MCP tools 80 · OpenAPI paths 170 · Temporal 18 workflows /
  63 activities (all registered in `worker_main.py`) · test functions 2,778 defined
  (`tests/` 2,369 + `apps/` 409) / 2,358 collected by pytest · ontology models 14
  (+2 `TextChoices`).
- **Reconciled contradictions:** master-plan "141K LOC, ~420 endpoints, 19 workflows/
  71 activities, 2,355 tests (2,313 passing)" and FR-spec "28 apps, ≈436 routes, 17
  workflows, ≈2,796 in 155 files" all retired to the measured values above; README/
  DEPLOYMENT/ARCHITECTURE_OVERVIEW "422 endpoints" (undocumented counting method,
  not reproducible) retired to 459 with the 440+19 decomposition; master plan's
  internal "2,313 passing vs 20 failing" contradiction retired to measured run-state;
  "15 models" → 14 (ADR-007 included). **Corrected beyond M0.2's five metrics:**
  dashboard views 26, not 27 (11 doc spots; stale list counted deleted `view-drift.ts`),
  `customElement` defs 35 not 36 (RFP-12), Click CLI 26 leaf commands in 7 groups + root
  not "~27". Capability tally "74 = 11 Implemented / 40 Partial / 23 Missing" **is**
  reproducible (grep of `**Status:**` lines over the 74 `#### VOY-F-` sections) — command
  now stated in docs; no flag needed.
- **Run-state measured (full suite, real Postgres/Docker stack, 2026-12-09):** 2,358
  collected → 2,278 passed, 25 failed, 48 skipped, 9 errors; coverage 46%
  (`pytest --cov=apps`). Supersedes "20 failing / 42% coverage" claims (now date-stamped
  in master plan, TESTING_STRATEGY, STP v4.0, v4.0 README). Caveat: the run started before
  the in-flight `tests/conftest.py` real-credential/DB-URL fix landed mid-session, so
  failure counts may already be lower — treat as a dated snapshot, live status on the
  M0.1 board.
- **Snapshot policy:** `python_loc`/`typescript_loc` are measured + date-stamped but not
  hard CI pins (the tree churned +160 LOC during this session from live code work);
  structural counts remain hard gates. Details in both scripts.
- **Files changed:** `scripts/verification/{verify_doc_counts,check_doc_truth}.py`,
  `doc_counts.json`; `README.md`, `docs/README.md`, `docs/plans/2026-12-08-VOYANT-V5-OPEN-PALANTIR-MASTER-PLAN.md`,
  `docs/specifications/v4.1/VOYANT-FUNCTIONAL-REQUIREMENTS-SPEC.md`,
  `VOYANT-PALANTIR-EQUIVALENCE-DEEP-DIVE.md`, `docs/specifications/v4.0/{README,VOYANT-STP-V4.0}.md`,
  `docs/development/TESTING_STRATEGY.md`, `docs/operations/DEPLOYMENT.md`,
  `docs/architecture/{ARCHITECTURE_OVERVIEW,PROJECT_STRUCTURE}.md`,
  `docs/architecture/adr/{004-frontend-stack-lit,007-odl-v1-ontology-definition-language}.md`,
  `docs/architecture/modules/doc_dashboard_and_scripts.md`,
  `docs/rfp/RFP-01,03,04,05,10,12,13,15-*.md`. `apps/`, `infra/`, `tests/` untouched; FLIGHTBOOK
  untouched (see flag 1). Committed nothing.
- **Flags for Lead (not fixed by design):** (1) FLIGHTBOOK.md L49/L90 "20 failures to fix →
  2355/2355" is stale — FLIGHTBOOK edits need a Lead ADR; suggest count-neutral "full suite
  green on real Postgres (no untracked skips)" or the 2,358-collected wording. (2) ~420
  defined test functions never run: 409 inline in `apps/` (`*_tests.py`) are excluded by
  `testpaths=["tests"]`, +11 in `tests/` files not matching `python_files` — extend the
  pytest config or restate the metric. (3) "28 docker services" claims (docs/README §9,
  master-plan "28-service compose") turn 29 when the uncommitted
  `infra/standalone/docker-compose.yml` WIP (`voyant_datahub_postgres_init`) lands —
  re-sync at commit time. (4) Root README SDK maturity counts (~129/~77/~56 verbs/traits)
  and Playwright results not re-verified here — out of M0.2 scope.
- Per two-party rule: scripts and edits were self-checked green only; they await
  second-party verification before merge.

### 2026-12-09 (lead) — AI/LLM config consolidation (env → Django settings + Vault)
- Decision (user): option A — keep apps/llm_providers DB registry for runtime
  provider switching; keys become Vault-only via api_key_vault_path (no raw key).
- Target: AI/LLM behavior (provider/model/temperature/max_tokens/timeout/cache/
  intent_enabled/llm_api_url/serper_search_url) -> voyant_project/settings.py
  (Python literals, NO env vars). Credentials (llm_api_key/serper_api_key/
  mcp_api_token/LLMProvider.api_key) -> Vault only (fail-closed). Users/passwords
  -> Django RBAC. .env -> connection URLs only.
- Found latent fake: PUT /intent/config writes runtime overrides to SystemSetting
  but intent/engine.py only reads get_settings() -> overrides silently ignored.
  Will wire engine to read SystemSetting override layered on Django settings.

## 2026-12-09 — opencode-mimo-subagent (Datahub-on-Postgres bring-up)
- Scope: `voyant_datahub_*` in `infra/standalone/docker-compose.yml` + Datahub schema-init only.
  No commits; changes left in working tree for the lead.
- Root causes fixed (all contracts verified against the pinned v0.12.1 images, not guessed):
  (1) Ebean was falling back to `jdbc:mysql://localhost:3306` — set `EBEAN_DATASOURCE_URL/DRIVER/
  USERNAME/PASSWORD` (application.yml mapping) + `EBEAN_DATASOURCE_HOST` (start.sh tcp wait);
  (2) no Postgres schema — new one-shot `voyant_datahub_postgres_init` applies upstream v0.12.1
  `docker/postgres-setup/init.sql` (vendored as `infra/standalone/scripts/datahub-postgres-init.sql`,
  +idempotent `timeIndex` delta); (3) GMS bootstrap stuck at `WaitForSystemUpdateStep` — new
  one-shot `voyant_datahub_upgrade` (`acryldata/datahub-upgrade:v0.12.1` `-u SystemUpdate`, upstream
  quickstart wiring) + `DATAHUB_UPGRADE_HISTORY_KAFKA_CONSUMER_GROUP_ID=...-gms` on GMS;
  (4) no Confluent Schema Registry in this stack — `SCHEMA_REGISTRY_TYPE: INTERNAL` +
  `KAFKA_SCHEMAREGISTRY_URL: http://localhost:8080/schema-registry/api/` (GMS's own
  schemaRegistryServlet Confluent-compatible facade; gate + serdes routes proven live);
  (5) missing `datahub_usage_event` — new one-shot `voyant_datahub_elasticsearch_setup`
  (`linkedin/datahub-elasticsearch-setup:v0.12.1`, upstream env names) creating the usage data
  stream + ILM policy + index template; (6) frontend healthcheck had no bash in image — `nc -z`.
- Verified: GMS `/health` 200; all 14/14 bootstrap steps executed; both containers `(healthy)`;
  one-shots exit 0; `datahub` DB `metadata_aspect_v2` 119 rows; 57 ES indices + usage data stream;
  GraphQL round-trip returns data. Adopted (did not revert) the concurrent Kafka `29092` listener
  fix applied to these blocks by the lead.
- Residual (untouched, out of scope): `voyant_flink_taskmanager` restart-loop; `PASS variable is
  not set` warning from `voyant_minio_init`; ES single-node -> index health yellow (replica=1).

- 2026-12-09 (opencode-mimo): 650-line rule — split `scripts/ops/voyant.sh` (823) into
  `voyant.sh` + `scripts/ops/lib/{common,bootstrap,lifecycle,backup,secrets,diagnostics}.sh`
  (all <250 lines, bash -n + smoke-verified, dropped dead `vault_cli`); split
  `infra/standalone/docker-compose.yml` (1312) into root + `docker-compose.{core,storage,search,
  datahub,auth,streaming,edge}.yml` via Compose include: — proved EQUIVALENT by before/after
  `docker compose config` semantic diff (31 services/13 volumes/17 secrets/1 network identical).
  Added `scripts/check_file_length.py` gate (650 max; migrations + vendored config exempt).

- 2026-12-09 (opencode-mimo-subagent): Settings/secrets config-authority audit + anti-pattern
  removal (uncommitted working tree, per lead instruction). Hard-removed scattered env config
  (`apps/streaming/{cdc_capture,windowed_job}` env layers → CLI flags + `get_settings()`;
  `VOYANT_FEATURE_*` machinery + `feature_flag` plugin field; CLI env overrides incl. duplicate
  `VOYANT_API_TOKEN` source); removed fake `getattr(settings, ...)` config (`tika/druid/superset/
  skywalking` clients now fail-closed with explicit params; Superset empty-password auth banned);
  removed failure-masking (`except: pass/continue` sweeps across features/ontology/pipelines/
  scraper/admin/workflows; SSRF `validate_url_ssrf` DNS fail-open → fail-closed; Flink `drain`
  downgrade → real `?mode=drain`; Temporal cancel probes narrowed to NOT_FOUND + 502 on outage;
  GDPR activities rewritten against real models incl. honest `verify_deletion` limitations);
  dead Slack channel + dead channels-ImportError fallback removed. 294 targeted tests green,
  ruff clean per touched file. Violations in DO-NOT-EDIT files reported to lead (see report).

- 2026-12-09 (opencode-mimo): tests/search 5 failures fixed + verified (suite 22 passed):
  (a) 3 Milvus resilience tests were coupled to Milvus being *down* (non-deterministic) →
      constructor-injection of an unreachable endpoint (`_MilvusConnection(uri=...)` /
      `VectorStore(conn=...)`) drives real connection-refused paths deterministically, NO mocks.
  (b) `add()` had a masked upsert→insert fallback (auto_id PK mismatch) → replaced with a single
      delete-by-doc_id+insert upsert path (no fallback).
  (c) `ensure_collection()` called `load_collection()` unbounded → HUNG on a corrupt collection;
      now bounded (`timeout=`) + fail-loud (raises, never hangs).
  (d) ROOT CAUSE of the ranking failure: Milvus DEFAULT_CONSISTENCY_LEVEL=Bounded served stale
      reads immediately after a write (index→query returned the wrong doc); fixed with
      ConsistencyLevel.Strong on create_collection + search → search now sees just-indexed data.
  Recovered a corrupt `voyant_documents` collection (segments referenced missing MinIO objects →
  stuck Loading@0%). Also fail-closed `apps/core/config.py` secret-file read (unreadable *_FILE now
  raises) + Vault read (real errors surface, not masked as "absent").

- 2026-12-09 (opencode-mimo-subagent): structural split of apps/governance/api.py (1740→341),
  apps/governance/models.py (730→385), apps/core/alerting.py (1143→17-line facade) into
  sibling modules (schemas.py, api_base.py, api_<section>.py ×10, models_base.py,
  alerting_{models,engine,api}.py). All definitions moved byte-verbatim (extraction
  script asserted reassembly identity); only import glue added. Public import paths
  preserved via re-exports (governance_router, _quota_usage_for_tenant, schemas,
  all model classes, get_alerting_router). Verified: ruff clean, py_compile clean,
  Django import smoke OK, governance+alerting route tables IDENTICAL to pre-refactor
  baseline (42+9 routes), model registry IDENTICAL (95), test monkeypatch targets
  still bind through apps.governance.api globals. No pytest run (test DB in use).
- 2026-12-09 (opencode-mimo-subagent): structural split of apps/ontology/{api.py 2178, models.py
  994, action_executor.py 1001} into sibling modules, all ≤650 lines (pure verbatim move):
  - New: schemas.py, api_router.py, api_{types,properties,actions,objects,catalog,query,groups}.py,
    models_{core,schema,catalog}.py, action_{results,handlers}.py. api.py/models.py/action_executor.py
    rewritten as facades; every original top-level name still resolves on its original module
    (verified by AST surface comparison: 129/20/33 names, 0 missing).
  - Verified: ruff All checks passed; py_compile silent; Django smoke OK for all 17 modules;
    router + model registry + module surface byte-identical to pre-split baseline (65 routes,
    16 models); 66 moved chunks verified verbatim; no remaining violation in check_file_length.py.
- 2026-12-09 (opencode-mimo-subagent): structural split of apps/scraper/api.py (1603 -> 207-line
  facade + api_core 474, api_workflows 273, api_schedules 259, api_runs 176, api_proxies 318,
  api_skills 144), apps/scraper/templates/definitions.py (1190 -> 29-line facade + 5
  definitions_* group modules, 241/322/252/201/205), apps/ingestion/lib/airbyte_client.py
  (681 -> 623 + airbyte_types.py 63). All moved code byte-verbatim vs git HEAD (sha-proofs);
  only imports/__all__/facade glue changed. Surface parity: 92/92 api.py names resolve on
  facade and sorted def set IDENTICAL; Ninja route tables IDENTICAL (12 + 40 routes);
  first-match URL resolution mapping IDENTICAL (preserves pre-existing /fingerprints/generate
  shadowing bug: POST /scraper/v2/fingerprints/generate resolves to fingerprints/{id} -> 405;
  reported, not fixed); TEMPLATES value sha256 IDENTICAL (52 items, same order);
  airbyte monkeypatch target get_airbyte_client stays in-module (tests unaffected).
  Verified: ruff clean, py_compile clean, Django smoke OK for all 15 modules,
  check_file_length.py: 3 targets gone from violations. No pytest run (test DB in use).
- 2026-12-09 (opencode-mimo-subagent): structural split of the 7 TS targets (dashboard views
  view-ontology 2140, view-scraper 1189, view-agents 1033, view-pipelines 1028, view-dashboards 852,
  components/voyant-graph-view 960, sdk/typescript/src/index 857), each now <=650 lines:
  - Pattern: declarations moved verbatim to *-types.ts modules (+ export lists); the single
    LitElement class becomes a chain of class levels (base -> tabs/... -> original file keeps the
    @customElement class at the deepest level). 7,833 moved lines byte-verbatim; only 152
    `private`->`protected` modifier lines changed (TypeScript forbids subclass access to private;
    erased at runtime, zero behavior change) plus generated imports/exports and each class decl's
    `extends` clause.
  - Surface parity: exported names IDENTICAL before/after for all 7 modules (incl. SDK public API
    VoyantClientOptions/VoyantAPIError/VoyantClient/default and graph-view GraphNode/GraphEdge);
    custom-element tags and main.ts routes untouched.
  - Verified: dashboard tsc --noEmit 93 pre-existing errors, per-family multisets IDENTICAL
    (0 new); SDK tsc clean under bundler + nodenext + verbatimModuleSyntax (baseline clean);
    vite build OK; check_file_length.py: all 7 targets + siblings gone from violations.
    No pytest/e2e run (shared test DB). Pre-existing bug reported, not fixed:
    view-ontology _loadObjectInstances builds '/ontology/objects&limit=500' (missing '?')
    when called without typeId.

## 2026-12-09 — opencode-mimo-subagent (650-line structural split, group: sdk/tests)
- Split under lead's 2026-12-09 split claim; byte-verbatim block moves (verified against
  `git show HEAD:` originals); imports are the only edited lines. Uncommitted, per brief.
- sdk/python/voyant/client.py 945->158 + client_base.py 37, client_resources_data.py 205,
  client_resources_knowledge.py 281, client_resources_platform.py 312. VoyantClient stays
  in voyant/client.py; `from voyant.client import ...` surface IDENTICAL (runtime-proven;
  __module__ unchanged), siblings import standalone (no cycles).
- tests/workflows/test_workflow_types.py 1094->345 + test_workflow_definitions/param_logic/
  retry_config; tests/workflows/test_api.py 745->535 + test_api_integration.py 216;
  tests/intent/test_adversarial.py 868->372 + test_adversarial_execution.py 486 + conftest.py;
  tests/worker/test_ingest_activities.py 732->291 + test_ingest_activities_specs.py 258,
  test_ingest_activities_aux.py 81 + ingest_activities_support.py 100 + conftest.py.
  Test-function parity: sorted name multisets IDENTICAL (108/55/51/23), class sets IDENTICAL.
  Verified statically only: ruff clean, py_compile clean, check_file_length clean for these;
  pytest NEVER run (shared test DB).
- REPORTED, not split (rule 7): scripts/examples/patiotuerca_crawl.py (738) is dead — a
  monolith fully superseded by the scripts/examples/patiotuerca/ package (same 21 defs),
  referenced only by docs/architecture/modules/doc_dashboard_and_scripts.md. Remains a
  check_file_length violation until deleted or retired; recommend deletion.
- No behavior bugs fixed in split code (fail-closed/hard-fakes left as-is); none observed in
  the moved blocks. NOTE: module-scoped `activities` fixture now yields one IngestActivities
  per split module (was one per file); instance holds only `settings`, tests assert on
  returned data only — no observable change.

## 2026-12-09 — opencode-mimo-subagent (650-line structural split, group: mcp/streaming/admin)
- Split under lead's 2026-12-09 split claim; byte-verbatim block moves (extraction script
  asserted every moved def/class slice reassembles byte-identically; re-asserted after ruff
  import-glue fixes). Only import glue, docstrings and facade re-export lists are new text.
  Uncommitted, per brief. No pytest run (shared test DB).
- apps/mcp/tools_scraper_ops.py 1295 -> 61 facade + tools_scraper_ops_jobs.py 531,
  tools_scraper_ops_ai.py 411, tools_scraper_ops_export.py 230, tools_scraper_ops_skills.py 163.
  Importing the facade registers all 13 voyant.scraper.* MCP tools in the original order
  (registry snapshot: 80 tools, names/descriptions/params/order IDENTICAL).
- apps/streaming/api.py 1114 -> 99 facade + api_base.py 11 (shared streaming_router),
  api_schemas.py 346, api_cluster.py 426, api_windowed_cdc.py 379. Route table (17 ops)
  and full openapi table (439 paths) IDENTICAL to pre-refactor baseline.
- apps/streaming/flink_client.py 663 -> 42 facade + flink_models.py 130, flink_rest.py 546.
  apps/admin_panel/api.py 1024 -> 113 facade + api_base.py 114 (admin_router, _BOOT_TIME,
  8 _check_* helpers), api_dashboard.py 152, api_jobs.py 262, api_governance.py 201,
  api_ontology.py 131, api_settings.py 97, api_search.py 156. Route table (28 ops) IDENTICAL.
- Surface parity runtime-proven: resolved module namespaces of all 4 original import paths
  IDENTICAL before/after (24/55/16/75 names), every original AST definition resolvable on its
  facade; siblings' defs are disjoint and cover the originals exactly. ruff clean on all 21
  files, py_compile clean, Django import smoke OK (facade + all 17 siblings), check_file_length
  clean for these files (remaining violations: apps/core/config.py — lead's file, untouched —
  and scripts/examples/patiotuerca_crawl.py, already reported dead by the sdk/tests subagent).
- REPORTED, not split (rule 7): apps/streaming/api.py UploadJARResponse and
  apps/streaming/flink_client.py JobMetrics are unreferenced anywhere in the repo (dashboard's
  JobMetrics TS interface is unrelated); both kept verbatim in their facades for surface parity.
  Pre-existing quirks observed, not fixed: flink REST helpers read FLINK_JOBMANAGER_URL via
  per-call get_settings(); _BOOT_TIME semantics unchanged (module import time, now api_base).

## 2026-12-15 — docs truth reset + Palantir-clone development plan — commit 3c81f4f (somaplanet)
- Removed capability over-claims the code does not deliver: cell-security + ABAC "Have"→"Partial"
  (engines exist but enforced on no data path), capsule "signing" (SHA-256 hash, not Ed25519),
  lineage (in-memory graph + DataHub proxy), and the "Access model" enforcement chain (target, not
  current). FLIGHTBOOK M0.3/M0.4 corrected.
- Metrics corrected to measured truth (verified independently, HEAD↔WT identical): REST 459→458,
  test functions 2,778→2,728. Fixed ontology counter to read models_*.py (was the post-split
  facade). Refreshed doc_counts.json pin. Both gates green (verify_doc_counts + check_doc_truth, 40 claims).
- Added docs/plans/2026-12-15-VOYANT-PALANTIR-CLONE-DEVELOPMENT-PLAN.md (P0–P9, GDPR/LOPDP, target arch).
- Committed ONLY these 14 doc/verification files. The 95-file structural splits + this file's
  prior WT edits remain uncommitted/unverified — not mine to sweep in. A2A entries preserved.

## 2026-12-15 — opencode-mimo-subagent (scraper: unreachable endpoint + cross-tenant gaps) — uncommitted WT
- ROUTE FIX: POST /v1/scraper/v2/fingerprints/generate was shadowed by the earlier
  /fingerprints/{fingerprint_id} URL pattern (django-ninja registers one pattern per path in
  registration order; the matched path's PathView answers 405 for unregistered methods).
  Moved the generate registration before the {fingerprint_id} routes in apps/scraper/api_proxies.py.
  Verified at resolver level (not just tests): generate -> v1/scraper/v2/fingerprints/generate,
  detail UUID -> v1/scraper/v2/fingerprints/<fingerprint_id>.
- CROSS-TENANT FIX (data leak): all 40 scraper v2 CRUD routes (proxies, fingerprints+generate,
  runs, schedules, exports, agent-skills, workflows, steps) now resolve the caller tenant via new
  fail-closed helper apps/scraper/tenant_scope.require_tenant_id (missing/blank X-Tenant-ID -> 400,
  never silently defaulting to a shared tenant) and scope every read/write to it: queryset filters,
  get_object_or_404 tenant_id=..., creates set tenant_id (previously stored empty), foreign-task
  lookups (ScrapeJob) tenant-scoped, ScrapeStep (no tenant column) scoped via workflow__tenant_id.
  api_workflows silently-defaulted header fallback replaced by the same strict helper (behavior
  change: headerless v2 calls now get 400 instead of acting on the "default" tenant).
- Tests (written, NOT run — shared test DB): tests/scraper/test_v2_routes.py (route resolution +
  POST generate reachable/not-405 + detail-route regression) and
  tests/scraper/test_v2_tenant_isolation.py (cross-tenant read/update/delete/create-on-foreign-task
  denied + rows unchanged + lists empty + missing/blank header 400 across all resource families).
- Verified: ruff clean, py_compile clean, Django import smoke OK (incl. both test modules),
  check_file_length: no new violations (3 pre-existing: core/config, patiotuerca_crawl, intent/engine).
- Residuals reported to parent (not changed): apps/scraper/api_core.py v1 /scrape/* endpoints and
  template_api.py still fall back to settings.default_tenant_id / "default" when X-Tenant-ID is
  absent (tests/performance/test_load_api.py calls /v1/scrape/start headerless); X-Tenant-ID is
  caller-asserted — JWT-tenant binding belongs to the RBAC/RLS data-plane workstream.

## 2026-12-15 — opencode-mimo-subagent (scraper: 3 integration failures fixed) — uncommitted WT
- Fixed the 3 failures integration found in my new tests (416 passed overall, 3 mine failed):
  (1)+(2) POST /fingerprints/generate: handler returned (201, body) but the route had no
  response= map -> django-ninja ConfigError -> 500. Declared response={201: FingerprintGeneratedSchema}
  (exact handler payload incl. BrowserFingerprint.to_dict() fields). (3) PATCH /runs/{id}:
  update_run took payload: dict[str, Any], which django-ninja binds as a QUERY param -> 422 on
  a JSON body. Replaced with typed RunUpdateSchema request body (same shape as sibling updates),
  tenant scoping preserved (cross-tenant -> 404).
- Swept for the same bug class and fixed 3 latent crash-to-500 error paths in api_core.py:
  /start 400 (SSRF-blocked URL), /extract 400 (invalid HTML), /transcribe 503
  (TRANSCRIPTION_DISABLED) now declare their error statuses in response= and return the intended
  structured errors. Facade exports updated (FingerprintGeneratedSchema, RunUpdateSchema,
  ScrapeErrorSchema, ScrapeUnavailableSchema).
- Tests: +tests/scraper/test_scrape_error_responses.py (3 error paths, hermetic) and +1 positive
  PATCH-via-JSON-body test. VERIFIED WITH PYTEST (authorized single runner): tests/scraper =
  290 passed, 0 failed; the 3 previously failing tests pass by name.
- 2026-12-15 opencode-mimo-subagent: CRUCIBLE(10) evals engine (apps/evals/**, tests/evals/**) — no commits (parent brief: DO NOT COMMIT). New files only; settings.py / apps/core/api.py registration left to integrator. Verified via import-smoke, ruff, py_compile, check_file_length, makemigrations --check, and hermetic private-SQLite runner/API/isolation assertion runs (shared pytest DB untouched).

## 2026-12-15 — apps/lineage (computed lineage) — opencode-mimo-subagent
- Scope: apps/lineage/**, tests/lineage/** (new paths, no overlap with active claims).
- Status: complete, UNCOMMITTED (per parent brief: do not commit). 83 unit tests green in an isolated Django-runner run against a scratch sqlite DB (pytest not run: shared test DB constraint). Also green: ruff, py_compile, scripts/check_file_length.py (only pre-existing violations in apps/core/config.py, apps/ontology/odl/schema.py, scripts/examples/patiotuerca_crawl.py — outside owned paths).
- Integrator actions needed: add "apps.lineage" to INSTALLED_APPS (voyant_project/settings.py) and api.add_router("/lineage", lineage_router, tags=["lineage"]) (apps/core/api.py), then makemigrations --check (0001_initial was generated and is model-exact).

## 2026-12-15 — infra/standalone internal transport TLS/mTLS — opencode-mimo-subagent
- Scope: infra/standalone/** only (claim 2026-12-15 infra/standalone/** now DONE). No app code, no settings.py/config.py, no commits — everything in the working tree.
- Result: all internal hops in the standalone Docker stack now TLS (Kafka mTLS on EXTERNAL/INTERNAL/CONTROLLER, Postgres sslmode=verify-full + hostssl, Redis TLS-only, MinIO https, etcd mTLS, Milvus gRPC TLS, ES security+TLS+Basic, Spicedb TLS, Keycloak/Temporal JDBC TLS, DataHub GMS/upgrade/es-setup TLS). Cert/key material only via secrets/ + *_FILE pattern. docker compose config clean; bring-up verified 24/27 healthy.
- Root causes fixed along the way (all in infra/standalone): JDK-visible truststore must be keytool-built; underscored service names break JSSE SNI/hostname checks (hyphenated aliases voyant-kafka/voyant-elasticsearch/voyant-flink-jobmanager added to cert SANs); DataHub upgrade/gms ES clients ignore ELASTICSEARCH_SSL_TRUSTSTORE_* so trust goes in via -Djavax.net.ssl.trustStore; Flink TM managed-memory fraction overflows pinned total; kafka log.dirs defaulted to /tmp (named volume unused → every recreate wiped topics, ate DataHubUpgradeHistory_v1 event); kafka healthcheck budget 20s < JVM probe; TM healthcheck used non-existent jps; vault seed script existed but was never mounted into voyant_vault.
- Pre-existing breakage left (out of scope, documented in report): voyant_cdc_capture / voyant_windowed_aggregation restart-loop on missing required args; worker run_python_sandbox activities fail (no Docker socket in worker container).
- Integrator actions needed (app layer, listed in report to parent): kafka clients bootstrap voyant-kafka:29092 + security.protocol=SSL + client keystore/truststore; settings.py sslmode=require -> verify-full; job_queue redis:// gate must accept rediss://; MinIO clients secure=True + custom CA; pymilvus secure=True + CA; spicedb TLS channel.

## 2026-12-15 — apps/governance AEGIS gate + governed DuckDB (RLS/masking) — opencode-mimo-subagent
- Scope: apps/governance/** (enforcement.py + enforcement_types.py + enforcement_decision.py + enforcement_audit.py + masking.py + result_masking.py, all new), apps/core/lib/duckdb_governance.py (new), tests/governance/test_enforcement.py, tests/unit/core/test_duckdb_governance.py + test_duckdb_governance_enforcement.py. Claim 2026-12-15 governance/duckdb row now DONE (uncommitted, per parent brief: do not commit). No excluded file edited (settings.py / apps/core/config.py / trino.py untouched).
- Closes v4.1 deep-dive Part C C4/C6: (1) cell-security + ABAC now enforced on a real data path via the AEGIS gate; (2) RLS + column masking now work on DuckDB.
- Design: decide_access is pure (deny-overrides: request-level DENY > MASK > explicit ALLOW > default DENY; missing policy = DENY; CBAC clearance never inferred, unknown level = DENY). One MaskSpec/redact_value vocabulary (null/redact/hash/full/partial/custom; unknown type raises). AuditRecord on every decision (LoggingAuditSink default voyant.audit line, DjangoAuditSink writes AuditLog and propagates failures). PolicyStoreError raised on store read failure — never "no policies". DuckDB path: fail-closed SQL guard with a parity tripwire against TrinoClient._validate_sql/_apply_limit; RLS filters PUSHED INTO table sources (FROM (SELECT * FROM t WHERE ...) AS t) instead of Trino's output-wrap — the wrap cannot see filter columns that are not projected (BinderException on e.g. SELECT id FROM orders with a tenant_id filter); comma joins rejected (fail-closed) since they cannot be rewritten safely; strict identifier validation (raise, not Trino's char-stripping).
- Fail-closed cell rule: a row-conditioned cell policy whose row condition references columns absent from the projected row applies its protective effect (deny -> NULL, mask -> redact, allow never grants raw); row-conditioned policies without row context are deferred to result rendering. Row-aware masking verified on real rows when the condition columns are projected ($viewer.* resolution included).
- Tests (167 executions green via direct execution harness; pytest forbidden by brief — shared test DB): tests/governance/test_enforcement.py (deny-overrides precedence, default-deny, CBAC incl. empty-clearance/unknown-level DENY, cell row/$viewer contexts, unverifiable-row protective semantics, MASK vocabulary incl. bad config raises, audit records incl. refs/directives/no row data, gate.check raises AccessDeniedError, PolicyStoreError via stubbed managers); tests/unit/core/test_duckdb_governance.py (SQL-guard parity 22 cases vs Trino, row cap, table extraction, RLS clause builder + pushdown on real in-memory DuckDB incl. aliases/joins/star-table, mask selection + result masking incl. cell row-aware, PolicyStoreError per model); test_duckdb_governance_enforcement.py (end-to-end pipeline on real DuckDB: allow/deny before rows, RLS+cap, column/classification/cell masking, audit summary, fail-closed).
- Checks: ruff clean, py_compile clean, scripts/check_file_length.py (all owned files <= 650; pre-existing violations only in apps/core/config.py + scripts/examples/patiotuerca_crawl.py — outside owned paths), Django import smoke clean.
- Honest limitations: best-effort SQL table introspection (derived-table comma joins FROM (sub), t are not detected — same gap as the Trino twin; quoted/qualified aliases like main.orders.x in outer projections can binder-error, fail-closed); comma joins are rejected rather than filtered in the governed path; row conditions on unprojected columns mask conservatively (future: hidden-column enrichment); trino.py still uses the output-wrap (not owned — parity tests pin the guard only, RLS pushdown is a deliberate, documented divergence); ORM-backed DjangoQueryPolicySource/DjangoAuditSink verified with stubbed managers only (no DB by brief); pytest not run.
- Observed concurrent changes outside owned paths (untouched): infra/standalone/**, apps/evals/**, apps/lineage/**, apps/ontology/odl/**, apps/scraper/**.

## 2026-12-15 — apps/ontology/odl ODL v1 (parser/validator/applier/exporter) — opencode-mimo-subagent
- Scope: apps/ontology/odl/** (new package: errors, document, loader, rules, schema, schema_objects, schema_actions, applier, exporter, __init__), tests/ontology/test_odl_parser.py + test_odl_validation.py + test_odl_apply.py + test_odl_roundtrip.py (new). Claim 2026-12-15 odl row ACTIVE (uncommitted, per parent brief: do not commit). No excluded file edited (settings.py / apps/core/config.py untouched).
- Implements ADR-007 ODL v1: strict YAML subset (no anchors/aliases, no duplicate keys, JSON scalars only), fail-closed validation with pointer+line+remediation diagnostics, transactional idempotent apply onto the real ontology models (create/update only, never delete; auto schema versioning max(declared, current+1); Property/LinkType carry no version column so versioning is skipped there), lossless export back to canonical ODL with store-truth versions after updates.
- Rejected with actionable errors (ADR-007 deferred/removed features): functions, policies, computed, effects, security, undo.strategy, display, metadata on elements without a metadata column, many-to-one cardinality, composite identity, bare enum outside value_types, struct reference cycles. Runtime rule vocabularies (criteria/side_effects/undo_rules) map verbatim onto ActionType fields consumed by ActionExecutor.
- Tests: 116 test executions verified green (pytest forbidden by brief — shared DB): 84 DB-free assertions (parser/canonicalisation/render round-trip 28 + validation error precision 56) via a direct harness; 32 DB-backed (apply create/idempotency/versioning/never-delete/rollback/fail-closed + export round-trip/fail-closed/tenant isolation) executed via an isolated sqlite Django runner (throwaway DB in the session temp dir — the shared Postgres is never touched). The DB execution caught 3 real bugs (action-id slug check rejecting the '<obj>.<verb>' dot in the exporter, a fixture interface contract, and a test FK lookup) — all fixed and re-verified.
- Checks: ruff clean, py_compile clean, scripts/check_file_length.py (all owned files <= 650; pre-existing violations only in apps/core/config.py + scripts/examples/patiotuerca_crawl.py — outside owned paths), Django import smoke clean for all modules + test modules.
- Honest limitations: apply/DB tests unexecuted; link types cannot carry element versions (no runtime column — key rejected); export after update apply reports store-bumped versions (store is authoritative) so it differs from the last declared document; duplicate-active-row defence in the applier is untestable via ORM (DB unique constraints fire first).
- Observed concurrent changes outside owned paths (untouched): infra/standalone/**, apps/evals/**, apps/lineage/**, apps/scraper/**, apps/governance/**.

## 2026-12-15 — wave 6 claims (versioning / portable export / MCP gateway) — opencode-mimo
- Three parallel author agents on disjoint new paths (apps/versioning/**, apps/ontology/odl/export_portable.py+api_portable.py, apps/mcp/gateway.py+discovery.py), tests authored alongside; pytest forbidden (shared DB) — direct/isolated-runner verification by authors, central full-suite run + integration (INSTALLED_APPS/routers/exports) + commits by lead. Claims appended above; ledger append-only.

## 2026-12-15 — JWT↔X-Tenant-ID binding claim — opencode-mimo
- Lead owns apps/core/middleware.py + new apps/core/security/tenant_binding.py + settings
  MIDDLEWARE order + tenant_scope/lineage tenant helpers + tests/unit/core/test_tenant_binding.py.
  Disjoint from wave-6 author agents (versioning / odl portable export / mcp gateway). pytest
  runs centrally by lead only.

## 2026-12-15 — wave 6 integration + JWT binding landed (commits) — opencode-mimo
- Lead integration pass complete. Central full suite (one pytest): 3,308 collected — 3,281 passed, 4 failed (tests/performance/test_load_api.py, need a live API server), 23 skipped. ruff + check_file_length (650) + check_doc_truth + verify_doc_counts all green.
- Real bugs found during integration and fixed (not worked around): (1) governance load_policy_bundle poisoned the Postgres transaction on store failure so the outage DENY audit write died — now savepoint-isolated; (2) ninja TestClient(router) binds a Router singleton with no unbind, poisoning later URLconf imports — restore conftests added for versioning/ontology; (3) versioning API tests shared a content-idempotent snapshot store root across tests/runs (one test corrupts files on purpose) — per-test isolated store root now; (4) verify_doc_counts MCP/route regexes counted docstring mentions as declarations — anchored to line starts (tool count stays 80).
- Commits: 6b862f9 governance savepoint; 45a389e JWT↔X-Tenant-ID binding (fail-closed) + request-scoped tenant context fix; 8ee2123 wave 6 (apps/versioning + ODL portable export + MCP gateway, 227 tests, mounts /versioning /export/ontology /mcp-gateway, env wiring VOYANT_VERSIONING_STORE_ROOT); f23965e docs re-pin (505 endpoints, 3,583 test functions).
- Honest limitations (kept as such in the docs): no Iceberg/Nessie/Temporal (in-process synchronous execution), versioning store is local-filesystem file://, MCP grants enforced but not derived from ontology policy, load tests need a live server.
- Next (sequenced): header/RLS data-plane on v1 /scrape/* + template_api; emitter call-sites in apps/worker + apps/ontology/services.py; Workshop write-back; evals→lineage wiring; pipeline execution DAGs; permission derivation from ontology at the gateway.

## 2026-12-15 — mockups 06E/06F (scraper cloud runs + data hub) — opencode-mimo-subagent
- Two new Yachaq mockups authored under the lead's docs/design/** claim (parent brief authorizes overlap): docs/design/mockups/06e-scraper-cloud.html (342 lines) + 06f-scraper-data-hub.html (308 lines). New files only; index.html and all other mockups untouched.
- Gates verified: exactly one .console + one .sidebar per file, zero raw hex (var(--…) / rgba tints only), zero non-MiMo model strings, canonical 01-mission-control sidebar block byte-verbatim with "Scraper" active, icon+text buttons, status via .indicator/.pill dot+text, theme-toggle.js + agent-dock.js included, files end with </html>.
- Agent = bottom .agent-sheet (open) + .agent-fab; right 340px .detail is system/inspector only (RUN INSPECTOR / DATA APP INSPECTOR). No commits made (uncommitted, parent integrates).

## 2026-12-16 — screen specs 21/22 perfection (benchmark citations + action flowcharts) — opencode-mimo-subagent
- Scope: docs/design/screens/21-data-sharing-marketplace.md (434→563 lines), docs/design/screens/22-monitoring-data-quality.md (435→565 lines). Assigned files only; targeted edit-tool operations; no ASCII mock block or unrelated section touched.
- DUAL-DRIVE (VOY-UIUX-D-01) verified present + correct in both: agent lane / human lane / meeting points, REJECT-SELF AC-AG-003, "LLM (configurable, System Settings)" wording. Dual-lane sequence diagrams (§12) verified complete — 21's §12 is the gold-standard format retained.
- Benchmark traceability completed: (a) Palantir `08-PALANTIR-BENCHMARK.md` §8 must-clone numbers now cited (21: #15 access grants + request-access + approvals, #10 governed write-back, #3 action-types spine; 22: #8 health checks w/ severity escalation + auto-issues + dynamic-scope, #6 lineage-as-ops-console); (b) Databricks `research/leading-systems-benchmark.md` §2.1 rows cited (21: "Delta Sharing / OpenSharing" + "Clean rooms" CUT-by-decision-reintroduced-as-governed-surface; 22: "Lakehouse Monitoring") with `spec-only · gap` status + honesty notes + where-we-exceed (21: publish/revoke/credentials human-only; 22: rules proposed by agents activated by humans, unknown ≠ 0).
- New complete action flowcharts (```mermaid flowchart TD, 54 nodes each) in §12: entry points → tool-sheet/row/inbox/agent entries → decision points → human-only gates (publish/revoke/credential/clean-room approvals for 21; Ack/Assign/Silence/Close/trust-sign for 22) → fail-closed branches (21: share BLOCK on draft incidents + REJECT-SELF + policy FAIL; 22: unknown ≠ 0 + REJECT-SELF + share BLOCK) → receipt writes to ledger 15 + undo-as-inverse-receipt.
- Gates: ≤650 lines both, zero raw hex (tokens by name), zero model brands, honesty markers kept (all new surfaces stay `spec-only · gap` / `[inferred]` / `[unverified]`), no TODOs, mermaid node labels free of parentheses/colons/quotes/§. No commits (parent integrates).

## 2026-12-16 — screen specs 07/08/09/10 perfection wave (DUAL-DRIVE + benchmark + flows/sequences) — opencode-mimo-subagent
- Four assigned files edited only, under lead's 2026-12-16 docs/design/screens/*.md wave claim (screens disjoint per author agent): screens/07-agents-mcp-capsules.md (246→331), screens/08-ml-evals.md (213→298), screens/09-governance-lineage.md (515→600), screens/10-streaming-alerting.md (416→505). No code files touched.
- Per file: (1) DUAL-DRIVE (VOY-UIUX-D-01) lane table + meeting points derived from each AGENT CONTRACT + permission matrix, REJECT-SELF (AC-AG-003), model only as "LLM (configurable, System Settings)"; (2) benchmark citations — 08-PALANTIR-BENCHMARK §8 must-clone numbers (#12/#15/#14 for 07, #13/#14 for 08, #16/#17/#18/#6 for 09, #8 for 10) + research/leading-systems-benchmark §2.1/§2.2 rows with status + honesty + where-we-exceed; (3) complete action flowchart (tool-sheet actions, human-only gates, fail-closed branches, receipt writes); (4) dual-lane sequenceDiagrams — flagship agent lane with REJECT-SELF Note + human lane at parity.
- Gates verified on all four: ≤650 lines, zero raw hex (fixed one `#f2a1` record-id token in 09's ASCII mock via same-width swap — alignment preserved), zero model-brand strings, sequenceDiagram + flowchart present, mermaid node labels free of parens/colons/quotes/§ (fixed pre-existing label violations in 07/08/09/10 Flows blocks), no TODOs. Self-check command green ×4. Uncommitted — lead integrates.

## 2026-12-16 — wave COMPLETE: all 29 screen specs perfected + benchmark §2.1a + traceability Appendix D — lead
- All 7 parallel batches integrated: screens/00–22 + new 06d-scraper-builder.md (412 lines, AC-06D-001…012). 29/29 files pass every gate (≤650 lines · 0 raw hex · 0 model strings · flowchart + dual-lane sequences · DUAL-DRIVE tables · Palantir §8 + Databricks §2.1/§2.2 citations).
- Lead sweep fixes: 4 flowchart node-label colon violations in 02/03 (write:sources → write sources etc., labels only; exact grant names retained in prose/registers). research/leading-systems-benchmark.md §2.1a live-site refresh written (28 Databricks product pages, 14 new capability classes + 8 row deltas + framing correction). 06-TRACEABILITY.md note updated + Appendix D (12 rows) appended.
- Repo gates green: check_doc_truth 40/40 · verify_doc_counts ✓ · mockup audit 29/29 · mermaid flowchart labels clean. Uncommitted — commit decision with user.

## 2026-12-16 — wave 2 screens 24/27/28 (Agent Ops · Retrieval & AI Functions · App Studio) — opencode-mimo-subagent
- Six new files only (no existing edits): docs/design/mockups/{24-agent-ops,27-retrieval-ai-functions,28-app-studio}.html (268/259/270 lines) + docs/design/screens/{24-agent-ops,27-retrieval-ai-functions,28-app-studio}.md (361/375/384 lines). Under the wave-2 lead claim (mockups/screens 23–31); no excluded file touched; uncommitted — lead integrates.
- Chrome canon from 20/22 held byte-verbatim: sidebar block identical except active item (24→Agents & MCP, 27→SQL & Search, 28→Workspaces), inbox overlay verbatim, topbar = 3 pane-toggles + bell + userchip, tool-sheet open (5/6/6 chips), YACHAQ.AI chat 3 messages + tool card + RECEIPT, agent-fab, theme-toggle/agent-dock/panes wired. Zero <style>/<img>, zero raw hex (only canonical inbox `orders#1000-1099` shared with 20/22), zero model strings (Spanish "llamadas" reworded to "invocaciones" to keep the gate clean).
- Specs: 14 sections each in 06d structure; DUAL-DRIVE lane tables + meeting points; VOY-24/27/28-<nnn> shall-registers (12 each); REJECT-SELF (AC-AG-003) enforced twice (hidden affordance + fail-closed service) in every human-only gate (24: freeze/rate-limit/guardrails/anomaly closure; 27: publish function/index delete/policy-class change; 28: production deploy/binding grants/auth/app delete); "LLM (configurable, System Settings)" throughout; benchmarks cited (24: §2.1a Unity Gateway + AI governance quotes + Palantir §8 #14/#15/#18; 27: §2.1 vector row "RAG inside the lakehouse" MISSING + §2.1a ai_query()/geospatial deltas + Palantir #5/#12; 28: §2.1a Databricks Apps "managed serverless runtime with built-in auth and governance" MISSING + Palantir #11/#10 + §2.2 Octoparse Data Hub row); complete action flowcharts (node labels free of parens/colons/quotes/§) + dual-lane sequenceDiagrams with REJECT-SELF notes.
- Honesty: NO backend API exists for these modules — every module route `spec-only · gap`; verified spine only (MCP gateway /approvals /governance per 07 §10). Marked gaps: spend/billing telemetry, runtime anomaly detector, vector/RAG/AI-function stack (register MISSING), pipeline scheduler runner (parity 19), app runtime/logs/auth-binding persistence, plus [inferred]/[unverified] tool-name and signature pins. 12 ACs per screen (AC-24/27/28-001…012).

## 2026-12-16 — NEW screens 23/25/26 (databases · document intelligence · models serving) — opencode-subagent
- Six new files authored under the lead's docs/design/** claim (parent brief authorizes this wave), NO existing file edited: docs/design/mockups/23-databases.html (270 lines) + 25-document-intelligence.html (263) + 26-models-serving.html (276), and docs/design/screens/23-databases.md (502) + 25-document-intelligence.md (483) + 26-models-serving.md (490).
- Mockup gates verified ×3: ≤650 lines · zero <style>/<img> · zero raw hex (voyant-mockups.css classes only) · HTML balanced (parser-clean) · chrome canon identical to 20/22 (sidebar block byte-identical mod active item · .stage → .console → .app (.sidebar+.main+.detail) → .inbox-overlay hidden → .tool-sheet open → .agent-overlay hidden → .agent-fab) · 3 chat messages each with avatar yq · 5 tool chips each · every button label quoted in its spec register.
- Spec gates verified ×3: 14 sections (06d structure) · DUAL-DRIVE lane table + meeting points (VOY-UIUX-D-01) · 12 requirements VOY-23/25/26-<nnn> ↔ 12 ACs each (AC-23/25/26-001…012) · ONE complete action flowchart TD per file (mermaid node labels free of parentheses/colons/quotes/§) + TWO sequenceDiagrams (agent lane + human lane, REJECT-SELF Note over agent+human) · permission matrix · AGENT CONTRACT · API bindings all `spec-only · gap` (no verified backend for these modules — nothing invented as verified) · honesty register · benchmark traceability (08-PALANTIR §8 #3/#4/#5/#7/#10/#11/#12/#13 + §9 honesty rows; research/leading-systems-benchmark §2.1/§2.1a rows cited verbatim: Lakebase "the database that scales automatically and branches like code" (+ "not a Postgres fork" marked [unverified]), Document Intelligence "parse, extract and classify enterprise documents at scale with built-in governance", MLflow registry/serving MISSING row) · WCAG 2.2 AA · telemetry.
- Named spec-only · gap surface end-to-end: OLTP/branching/PITR/Data-API plane (23), document parse/extraction/review/routing plane (25), model registry/serving/feature-store plane (26) — every proposed endpoint labeled `spec-only · gap`, every mockup figure illustrative, REJECT-SELF + human-only gates (drop-with-data, restore activate, production endpoint, gold labels, schema publish, PII policy, deploy/rollback/retire/traffic) enforced twice in spec + UI. LLM-agnostic (VOY-UIUX-D-02): zero model/brand strings in all six files. Uncommitted — parent integrates.

## 2026-12-16 — NEW screens 29/30/31 (Security Ops · Customer Data Platform · Clean Rooms) — opencode-mimo-subagent
- Six new files only, under the lead's wave-2 claim (NEW screens 23-31): docs/design/mockups/29-security-ops.html (288 lines), 30-customer-data-platform.html (285), 31-clean-rooms.html (286) + docs/design/screens/29-security-ops.md (446), 30-customer-data-platform.md (439), 31-clean-rooms.md (445). No existing file edited; uncommitted — parent integrates.
- Chrome canon of mockups 20/22 reproduced exactly (one .console + .app/.sidebar/.main/.detail, .inbox-overlay, .tool-sheet open, .agent-overlay hidden, .agent-fab, topbar = 3 pane-toggles + bell + userchip, sidebar block byte-identical except the active anchor). Gates verified: ≤650 lines, zero <style>/<img>, zero raw hex, balanced tags, YACHAQ.AI chat 4 blocks + tool card, 5 tool chips per sheet, Spanish UI copy, avatar yq for the agent.
- Specs follow the 06d 14-section structure: §1.1 DUAL-DRIVE lane table + meeting points (VOY-UIUX-D-01), §1.2 requirement register VOY-29/30/31-<nnn> shall-style, §4 button register at literal parity with each mockup (verified programmatically both directions), §8 AGENT CONTRACT with REJECT-SELF (AC-AG-003) enforced hidden-in-UI + fail-closed-in-service, §12 one complete flowchart TD (every §4 button named in nodes, human-only + fail-closed branches, named receipt writes, labels free of parentheses/colons/quotes/§) + dual-lane sequenceDiagrams with REJECT-SELF Note, 12 ACs each (AC-29/30/31-001…012).
- Benchmark traceability: Palantir 08 §8 must-clone numbers (#7/#8/#12/#14/#18 for 29; #2/#3/#10/#15/#16 for 30; #3/#7/#12/#15/#17/#18 for 31) + research/leading-systems-benchmark rows with status + where-we-exceed (29: Lakewatch SIEM class quotes; 30: CustomerLake CDP + Agentic Identity Resolution quotes; 31: §2.1 Clean-rooms CUT row + §2.1a delta + §2.2 coverage row — 31 is now that row's spec of record, 21 keeps the cross-ref).
- Honesty: NO backend exists for these modules — every module endpoint is `spec-only · gap` end-to-end; mockup numbers illustrative [unverified]; DSR clock defaults and k-anonymity threshold [inferred]; only the governance spine (receipts 15 / approvals 14 / /audit / /lineage) cited live. Zero model/brand strings (LLM (configurable, System Settings) only). Ledger entries appended here are append-only; no other agent's entry touched.

## 2026-12-16 — screen 32 NOTEBOOKS (mockup + spec of record) — opencode-mimo-subagent
- Two NEW files only, no existing file edits: docs/design/mockups/32-notebooks.html (419 lines) + docs/design/screens/32-notebooks.md (513 lines). Screen reverses the prior "SQL-first, notebooks out" scope cut (research/leading-systems-benchmark.md §2.1 row "Notebooks + repos + jobs-as-code", line ~88) under the 2026-12-16 mandate change — recorded honestly in the spec header + §11.
- Mockup gates: chrome canon identical to 20/22 (stage → console → app → inbox-overlay hidden → tool-sheet open → agent-overlay hidden → agent-fab; topbar 3 pane-toggles + bell + userchip); sidebar block byte-verbatim with active moved to Workspaces (same per-screen convention as 31); 0 raw hex, 0 model strings, 0 <style>/<img>, balanced tags, avatar yq, YACHAQ.AI chat 3 bubbles + tool card, tool-sheet 8 chips, Spanish UI copy. Content: notebooks list (owner · language mix · last editor · Git status · compute + honest badges), cell list (Markdown/Python/SQL/Visual transform/error) with run controls + honest execution scope, coauthoring presence + inline comment threads (04 pattern, agent draft awaiting review), auto-version history + Git panel + diff, low-code visual transform with code ALWAYS visible, convert-to-dashboard + export HTML/IPython, compute picker (20), jobs (19), RBAC share, REJECT-SELF + human-only labels in UI.
- Spec gates: 14 sections per 06d skeleton; DUAL-DRIVE lane table + meeting points + VOY-UIUX-D-02; 12 shall-requirements VOY-32-001…012 ↔ 12 ACs AC-32-001…012; §4 button register verified to match every real mockup button; §8 AGENT CONTRACT (buffer restatement law parity 03, sandboxed receipted runs, REJECT-SELF UI-hidden + service fail-closed); §9 API bindings honest — live substrates cited (/v1/sql, /v1/versioning refs/snapshots/manifests, /v1/dashboards, /v1/jobs, /v1/approvals, /v1/mcp-gateway) and all notebook surfaces spec-only · gap (no notebook router in apps/core/api.py inventory); §10 honesty register (14 rows); §11 Palantir §8 must-clone #4/#3/#7/#9/#11/#12/#15 + research §2.1 row + §2.1a notebook-adjacent rows + where-we-exceed; §12 one complete flowchart TD (all §4 buttons → human-only gates → fail-closed REJECT-SELF branches → named receipt writes, labels clean of parens/colons/quotes/§) + two sequenceDiagrams (agent lane + human lane parity, REJECT-SELF Note over agent+human both).
- Self-check green: ≤650 both, 0 hex, 0 model strings, balanced tags, 1 flowchart + 2 sequenceDiagram, DUAL-DRIVE present, mermaid node/edge labels clean, no TODOs. Uncommitted — parent integrates.

## 2026-12-16 — wave 2 COMPLETE: screens 23-32 (10 new) integrated — lead
- 10 mockups + 10 specs (23 databases · 24 agent-ops · 25 document-intelligence · 26 models-serving · 27 retrieval-ai-functions · 28 app-studio · 29 security-ops · 30 cdp · 31 clean-rooms · 32 notebooks) built by 4 builders, each independently verified by lead (12 ACs + 12 reqs + 2 sequences + 1 flowchart + DUAL-DRIVE per spec; chrome canon parity per mockup).
- Integration: index.html (38 screens, new Enterprise Expansion section, 10 cards) · 06-TRACEABILITY-APPENDIX-B.md Appendix E (120 AC rows, mapping extracted from spec registers) · research/leading-systems-benchmark.md §2.1/§2.1a status flips (MISSING → spec-only where spec of record now exists; clean-rooms CUT reversed → 31; "notebooks out" reversed → 32).
- Sweep: 39 specs 39/39 seq+flow+dd · 39 mockups parse-clean · 0 hex · 0 model strings · gates 40/40 + counts ✓. Uncommitted → commit 2.

## 2026-12-16 — benchmark-gap additive panels on screens 04/10/11/21 — opencode-mimo-subagent
- Scope: 8 assigned files only (mockups + specs for 04 ontology · 10 streaming-alerting · 11 workspaces-dashboards · 21 data-sharing-marketplace), targeted edit-tool changes; no excluded file touched; ASCII mock rows untouched (spec diffs contain zero box-drawing deltas); uncommitted — parent integrates.
- Per-file before → after (lines): 04-ontology.html 425→439 · 04-ontology.md 600→633 (+33, ≤49 budget) · 10-streaming-alerting.html 376→401 · 10-streaming-alerting.md 505→528 · 11-workspaces-dashboards.html 378→389 · 11-workspaces-dashboards.md 439→463 · 21-data-sharing-marketplace.html 243→259 · 21-data-sharing-marketplace.md 563→597. All ≤650.
- One delimited additive panel per mockup, reusing each file's component classes (card/kv/row/pill/receipt/eyebrow): 04 "Business semantics" (shared metric/dimension definitions · owner + approval state · governed truth both lanes read) · 10 "Serving feed" (p99 · freshness · consumer list = screen-26 endpoints + screen-30 Profile API · `serving_sla_breach` rule type pending human activation) · 11 "Widget alerts" (metric threshold → topic 10 → notification · agent proposes/human enables · notebook→dashboard binding note 32 → 11) · 21 "Open protocol interop" panel + nested Partner Connect mini-panel (open-protocol decision recorded · recipient connect string + usage audit · Exportar share / Conectar partner buttons, registered in §4).
- Spec extensions in place per file structure: 04 = new 04-6 section (VOY-04-901…903 ↔ AC-04-901…03 in the file's telemetry/AC format + §2.1a Genie Ontology cite + honesty `spec-only · gap` + gaps item 6) + approve-semantics human-only gate added to the existing Flows flowchart (one diagram extended, no new blocks). 10 = §5.3 (VOY-10-901…903 + AC-10-901…03), §5 register row, §5.1 (c) Lakehouse//RT §2.1a cite, serving nodes in the §5.2 flowchart, gaps item 5. 11 = §4.1 (VOY-11-901…903 + AC-11-901…03), §4 register rows, §2.1 "Dashboards: comments, alerts, schedules" cite (widget alerts MISSING → spec of record), widget-alert + notebook-binding nodes in the §2.11 flowchart, gaps item 5. 21 = §1.2 VOY-21-901…903 + §14 AC-21-901…03, §4 rows + mock-button inventory note, §10 gap-register rows + honesty, §11 rows citing §2.1a OpenSharing interop + §2.1 Marketplace/Partner Connect, E11/E12 + D14/D15 + F10/F11 + R10/R11 nodes in the §12 flowchart.
- DUAL-DRIVE law held on every new feature: agent-driven drafting/proposal lane + human-driven lane at parity; human-only gates (04 approve semantics · 10 enable SLA rule · 11 enable widget alert + commit binding · 21 record open-protocol decision + Partner Connect provisioning); REJECT-SELF enforced (hidden affordance + fail-closed service DENY + denial receipt) in every gate; fail-closed branches labeled (unknown ≠ 0, export disabled until decision recorded, binding engine missing); every write receipted, undo = new inverse receipt.
- Honest markers everywhere unverified: whole semantics layer / serving feed / widget alerts / binding engine / interop engine / provisioning engine = `spec-only · gap`; mockup figures `[unverified]`; route spellings `[unverified] · pinned at implementation`.
- Gate self-check green ×8: ≤650 all · 0 raw hex added (only pre-existing order-hash strings) · 0 model-brand strings (only "LLM (configurable, System Settings)" convention) · seq+flow present in every spec (2/6/2/2 seq · flows extended in place, labels free of parens/colons/quotes/§) · all 4 mockups HTML parse-clean · no TODOs. New AC IDs: AC-04-901…903 · AC-10-901…903 · AC-11-901…903 · AC-21-901…903 (12 total, paired 1:1 with VOY-*-901…903).

## 2026-12-16 — EXTEND screens 02/05/08/26 (benchmark-gap panels: Lakeflow Connect · ZeroOps/Declarative · Agent Bricks · Model Training) — opencode-mimo-subagent
- Targeted edit-tool changes ONLY across the 8 allowed files (no rewrites, no line-slicing scripts; ASCII mock boxes untouched). Mockups before→after: 02 341→377 · 05 402→439 · 08 422→455 · 26 276→292. Specs before→after: 02 329→385 · 05 493→544 · 08 298→351 · 26 490→559. All ≤650.
- One clearly-delimited additive wave-2 panel per mockup (existing components only: eyebrow/list/row/dtable/pill/segment/toggle/kv/card/bar/receipt/chips): 02 managed connector catalog (CDC: clase PostgreSQL/MySQL → clase Delta · schema-evolution toggle · watermark) + drift-alert row type (schema drift → agente propone fix → humano aprueba); 05 Estado objetivo toggle (declarar estado deseado, el sistema deriva el DAG) + compiler dry-run antes del run + Drift remediation card (root cause → plan → humano aprueba → receipt); 08 Eval→Tune (datos sintéticos + ajustes propuestos + Ejecutar tuning que PRODUCE un nuevo eval run, gate siempre activado por humano) + bloque de feedback humano (rating 1–5 → caso de regresión); 26 Training runs (fine-tune jobs: versión base · dataset · estado · métricas → candidata al registro con gate pendiente; iniciar entrenamiento = propuesta → aprobación humana). Spanish UI copy; zero raw hex; zero model brands (LLM configurable en System Settings only).
- Specs extended in place per each file's own structure: 02 US-02-6/7 + §4 controls + §10 wave-2 benchmark note (§2.1a "Lakeflow Connect · Designer · ZeroOps") + §11 flowchart nodes + drift dual-lane sequence + §13 register; 05 05-1/05-2 blocks + AC rows + wave-2 cite (§2.1a "Spark Declarative Pipelines" + ZeroOps rows) + Flows nodes + sequence + evidence gap (6); 08 US-08-F/G + §4 Tune/feedback controls + §10 wave-2 gaps + §11 cite (§2.1a "Agent Bricks" — synthetic data, custom evaluation, and automated tuning) + §12 nodes + tune-loop sequence + §14 register; 26 §1.2 VOY-26-901…905 + §4.4 button register + §5 fields + §9/§10 gap+honesty rows + §11 Model Training cite (§2.1 MLflow row + §2.1a Agent Bricks) + §12 flowchart nodes + training-lane sequence + §14 telemetry/ACs.
- Wave-2 IDs: VOY-02-901…905 / AC-02-901…905 · VOY-05-901…905 / AC-05-901…905 · VOY-08-901…905 / AC-08-901…905 · VOY-26-901…905 / AC-26-901…905. DUAL-DRIVE everywhere (agent lane + human lane at parity); REJECT-SELF on every self-approval (drift fix, remediation plan, tuning gate, training run); human-only gates (auto-apply schema evolution, Ejecutar run, Aprobar fix/plan, activation, Aprobar entrenamiento); fail-closed branches (connector engine down, compiler unreachable, policy-store outage, DENY); every write a receipt with undo = new receipt.
- Honesty: connector engine / declarative compiler / remediation engine / tuning + feedback API / training plane all `spec-only · gap` end-to-end (nothing invented as verified); `[inferred]` on watermark thresholds + synthetic-data shapes; mockup figures illustrative. Gate self-check: ≤650 ✓ · hex 0 ✓ · model strings 0 ✓ · sequenceDiagrams 3 per spec ✓ · flowcharts ✓ (node labels free of parens/colons/quotes/§) · HTML balanced ×4 ✓ · no TODO markers ✓. Append-only entry; no other agent's entry touched. Uncommitted — lead integrates.

## 2026-12-16 — wave 2 extension COMPLETE: benchmark-gap panels in 02/04/05/08/10/11/21/26 — lead
- Builders E+F verified by lead (8 mockups + 8 specs, all ≤650, 0 hex, 0 model strings, labels clean, chrome byte-untouched): CDC+drift (02), semantics (04), declarative+ZeroOps (05), tune loop (08), serving feed (10), widget alerts (11), OpenSharing interop (21), training runs (26). 32 new ACs (AC-*-901..905/903) registered in Appendix E.1.
- Final sweep: 39 specs + 39 mockups, 0 failures; doc gates green. Commit 3.

## 2026-12-16 — implementation plan v1 (ISO-compliant) — lead
- docs/plans/2026-12-16-IMPLEMENTATION-PLAN.md created: WBS (16 packages), progressive+parallel dependency model (mermaid), milestones M0-M7 with PLAN-*-nn exit shalls, V&V strategy (ACs as tests), traceability (milestone -> screens -> AC ranges -> benchmark rows), honest risk register, change control + status board. Gates: ≤650, 0 model strings, 0 hex, mermaid labels clean.

## 2026-12-16 — RFP screen chapters complete 36/36 + lead annex adjudication — opencode-mimo-lead
- RA batch S00–S05 landed (116 rows); full-repo re-audit: 550 §2 rows across 36 chapters, semantic bindings verified against annex registers (word-overlap + AC-text pairing for scheme-range annexes).
- Lead rulings on three annex defects (no IDs invented, nothing renumbered): 00 keyboard-map cells re-pointed (AC table = single binding truth); 01 slot F-01-16 retired with explicit marker; 02 wave-2 scheme line corrected to 901…-907. S00 row 004 stale dual-bind removed in the same ruling.
- Artifact classes documented for the audit tooling: scheme-range IDs (00/01/02/12), 4-column registers where col-1 is a surface label (06/07/08/13/14/15), escaped-pipe rows breaking naive cell splits (02-016), VOY-05-901/902 combined shorthand.
- Gates green: check_doc_truth 40/40 · verify_doc_counts OK · ≤650 lines · zero raw hex / model brands / TODOs. Implementation plan M0–M7 now active (user go-ahead 2026-12-16).
