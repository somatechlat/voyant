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

## 2026-12-16 — M2 Data ops (PKG-D): screens 02–05 wired to live [R7] + honesty gaps + AC-02/03/05 registry — opencode-mimo-subagent
- PLAN-M2-01 endpoint binding: every 02–05 view call verified against the mounted [R7] spine (`apps/core/api.py` mounts + per-router registries). One real mis-binding found + FIXED: `view-jobs.ts` create-job called nonexistent `/admin/jobs/ingest|profile|quality` + `/admin/analyze` (admin_router is read/action-only: list·detail·cancel·reset). Rebound to the live `jobs_router` `/jobs/ingest` (IngestRequest) · `/jobs/profile` (ProfileRequest) · `/jobs/quality` (QualityRequest) + `analyze_router` `/analyze`. Reported, never invented. All other `/admin/*` calls map to mounted admin_router paths.
- PLAN-M2-03 (G-12 buffer restatement): `view-sql.ts` `_runQuery` captures `const bufferText = this.sql` and executes + receipt EXACTLY that text — never a preview fragment (AC-03-901 live).
- PLAN-M2-02 secrets: `redactSecrets()` on connection_config render; `secretBindPayload` carries only ids/actors; `Bind credentials & register` is human-only + disabled with G5 gap badge (no vault/bind endpoint). Agents never see a secret.
- Honesty law (`spec-only · gap`, never "Coming soon"): new `dashboard/src/lib/dataops-api.ts` centralizes GAP_MARKER · SCHEDULER_GAP/CLAUSE/NEXT_FIRE · FRESHNESS_LABELS/STATES (`target lag`/`current lag`/`last refresh` + `al día`/`rezago`/`unavailable`) · UNKNOWN_VALUE · CREDENTIAL_BIND + render helpers. Wired: 02 connector-catalog + pipe-health + freshness + scheduler gap + Compare/Time-Travel gap tabs; 03 exploration/compare/deep-link gap + `unknown`-never-fabricated-type; 04 expedition record + comments + semantics + G-10 promote-API guard (REQUIRED, never "done") gaps; 05 target-state compiler + drift engine + expectation CRUD gaps + scheduler string. `unknown` never renders `0`; stale never green; next-fire `—`.
- Mid-flight lead mandate (silent-empty-list): fixed ALL fetch-failure→list paths in my 5 files (view-sources 2 · view-search 1 · view-ontology-base 6+2 · view-pipelines-base 3 · view-jobs 1) to `catch (err) { this.x = []; if (!(err instanceof ApiError && err.status === 403)) reportUnavailable('GET …', err); }`. Removed the paired inline `.catch(() => [])` swallows that pre-empted the outer catch. AC-13-002/AC-13-005 now pass. No 403 duplication (api layer renders the denial card).
- AC registry (`scripts/verification/ac_registry.json`) + `tests/ac_registry/test_ac{02,03,05}_*.py`: registered the 25 col-1 annex ACs — 02×21 (001–014, 901–907), 03×901/902, 05×906/907. Verbatim obligations (generator-pulled from annex cells; registry round-trip clean). Classification: live = 02-001/005/006/011/901/903/906/907 + 03-901 (PASS); spec-only-gap = the other 17 (xfail strict, reason quotes annex gap markers). AC-02-011 + AC-02-903 test bugs fixed (self-inflicted literal/regex). Measure: `run_ac_matrix.py --write` green — 25/25 correctly classified, doc-truth held, no integrity aborts.
- Boundary (REPORT): AC-04-001…-905 are NOT registrable — annex 04 places them in col-2 of `| Event | AC |` telemetry tables, invisible to `AC_ROW_RE` (col-1 only). Needs an annex consolidated §13/§14 table or a parser change (outside my claims). ruff check + ruff format green on my 3 test files. 2 remaining matrix failures (AC-00-008 raw-hex, AC-00-012 agent-lane) are screen-00 chrome/theme — other agents' scope; my files contribute 0 raw hex (`dataops-api.ts` = 0). Uncommitted — lead integrates.

## 2026-12-16 — M1 Trust engine (PKG-G): PLAN-M1-01..04 backend — receipts ledger + undo + policy-decision + DSR + T-05 gate + AC-14/15 registry — opencode-mimo-subagent
- PLAN-M1-01 receipt + policy trace: `apps/governance/models_receipts.py` (immutable `Receipt` — save/delete/queryset update/bulk_update/delete all raise `ReceiptImmutableError`; kinds mutation/denial/inverse; nullable before/after/policy_trace/lineage_impact = "not recorded", never fabricated) + `models_policy_decisions.py` (verdict/rules/lane + `store_available`; trace() = {policy_decision_id, verdict, rules, lane} per RFP-DM-016; re-resolvable) + `policy_decisions.py` (policy-store outage = stored DENY + `PolicyStoreUnavailable` raised at the write path — never swallowed "no policies"). Migration 0006 (`makemigrations --check` clean).
- PLAN-M1-02 undo = new receipt: `ReceiptLedger.undo` writes an INVERSE receipt with `parent` FK + DB constraint `uniq_receipt_inverse_per_parent` (exactly-once) and NEVER edits the original (forward-only book). Data-plane inverse runs the ONE executor (RFP-DM-011 `ActionExecutor.undo`). Honest boundary: approval/DATA-EXPORT... decision receipts declare `undoable: false` + reason (no inverse executor exists — never a fake undo). Undo is human-only; refusals receipted (denial) before raising.
- PLAN-M1-03 T-05 REJECT-SELF REQUIRED fix: ONE fail-closed gate `apps/approvals/decision_gate.py::gate_decision` (RFP-CL-004 — extracted from services.py for the ≤650 rule; run by `ApprovalService.approve`/`reject` BEFORE the status check) → requester's own decision refused service-side (approve AND reject) + denial receipt + `ApprovalRefused` → api.py 403 with denial receipt id. Same gate: policy state unverifiable → DENY + denial receipt. **Stale-doc flag (lead/A4):** AC-14-003 annex cell still says the guard is "absent today" and 14 gap (a) "guard verified MISSING" — both now stale (docs lead-owned, untouched here).
- PLAN-M1-04 DSR: `models_dsr.py` statutory clock frozen instance+queryset (`StatutoryClockError`), `due_at` derived; `dsr.py` human-only `execute_erasure` → live GOV-F-010 destinations (ontology/ml/scraper/audit) with per-destination receipt chain (chain_id/seq/prev_receipt_id), failure = FAILURE receipt + request stays OPEN. AC-30-008 honesty: erasure receipt names its undo as a `restore` receipt but the data-plane restore has no engine — undo refused fail-closed (`spec-only · gap`, never a fabricated restore). CDP propagation + panel render = screen-30 M6 scope. `[inferred]` LOPDP 15 d / GDPR 30 d markers permanent.
- AC registry screens 14 + 15 (22 ACs, verbatim obligations pulled from annex cells) + `tests/ac_registry/test_ac14_approvals.py` / `test_ac15_receipts.py` + `tests/governance/test_dsr.py` (quotes AC-30-007/008 verbatim; screen-30 registry entry deferred to its M6 owner — registering one screen-30 row forces all 10). Measure (`run_ac_matrix.py --write`): AC-14-001/003/004/006/008 + AC-15-001/002/003/007 pass; the other 13 `spec-only · gap` xfail-strict quoting the annex gap registers. tests/governance 88 passed · new-file pytest 37 passed/13 xfailed · ruff check + format green on all new files · check_file_length 0 · no dashboard/** touched · 0 model-brand strings.
- AC-14-001 harness bug (flagged for lead): `run_ac_matrix.py` `AC_ROW_RE` splits the annex cell on the embedded `|` of `approve|reject` → registry obligation holds the truncation fragment (harness unclaimed; fixed cell disclosed verbatim in the row notes). Residuals outside claims: screens 03/05 doc-truth currently 38 unregistered annex ACs (other lanes mid-flight) so the next `--write` regenerates `docs/rfp/RFP-AC-MATRIX.md` (its AC-14-003 note still cites the pre-extraction `services.py::_gate_decision` path — registry source already corrected); gap registers (a)/(b) stale markers per above; RFP-AS-022 wording. Uncommitted — lead integrates.

## 2026-12-16 — M1 follow-up (lead-ruled): per-item server decision verdict + queue scoping fix — opencode-mimo-subagent
- Contract (names frozen for the parallel frontend round): `_serialize_request` now emits `can_decide: bool` + `decide_block_reason: str | null` on EVERY serialized item (values `self_request`|`no_write_approvals`|`not_pending`|`identity_unverified`|null; precedence identity_unverified → not_pending → self_request → no_write_approvals; `can_decide == (reason is None)`). Computed SERVER-side (SR-08) in `apps/approvals/decision_gate.py::decision_block_reason` from the gate's OWN predicates — `is_self_decision` is now the ONE REJECT-SELF definition (T-05 gate compares through it; verdict reports through it — RFP-CL-004, no duplicated rule). Permission leg reuses the shipped helper `User.has_permission` (the exact call `require_permission` enforces). T-05 law byte-untouched otherwise.
- Queue scoping fix (O-11 "sole approvals queue of record" + mockup row `queued: write:approvals, 1 approver required`): `list_pending_approvals` non-admin filter replaced by the ruled UNION — admins all · `write:approvals` holders the pending items they may decide (queued-for-permission set) · requesters own regardless of permission (status visibility). Cross-tenant isolation asserted for every role (both directions). Endpoint stays the pending queue (resolved items remain `list_approval_history`) — interpretation disclosed in the report. Serializer + queryset only — `makemigrations --check` "No changes detected" (no migration).
- Tests (in `tests/approvals/` — NOT `tests/ac_registry/**` per this round's brief): `test_decision_verdict.py` (enum reachability, documented precedence, frozen-contract, + ONE parametrized mirror over both verbs × 4 cases driving the REAL refusal chain in order `require_permission` → T-05 gate → status check — no rule re-stated) + `test_queue_scope.py` (approver sees foreign · requester sees own permission-less · permission-less sees only own · admin all · union overlap · cross-tenant never-leaks both directions · verdict on every queue item · resolved stays out). 23 nodes green.
- Results: tests/approvals 23 passed · combined with harness-owned ac14/ac15 + governance: 138 passed / 13 xfailed / 0 failed · ruff check + format clean · check_file_length exit 0 · no dashboard/** · no tests/ac_registry/** · no scripts/verification/** touch (harness agent active row respected). REGISTRY ADDITIONS REPORTED to lead instead (nodes + notes for AC-14-003 verdict-mirror + AC-14-001/O-11 queue scope — see round report); uncommitted — lead integrates.

## 2026-12-16 — M3 frontend half (PLAN-M3-01): tool-affordance → registered-tool mapping, screens 07·08·24 — opencode-mimo-subagent
- New registry of record `dashboard/src/lib/tool-map.ts` (pure, Node-importable): one row per tool affordance of 07/08/24 (mockup tool-sheet chips · permission lattice · tool catalog · tune panel · spend ledger · agent-lane tool cards · DUAL-DRIVE bands) → tool name or `spec-only · gap`, with AC anchors + verbatim source quotes. Resolution is fail-closed against the live `GET /mcp-gateway/tools/list` payload: registered / `simulated` / `deterministic` / `spec-only · gap` / `solo humano` / `unavailable` (AC-07-001 — never a guessed permission state). Honest chip vocabulary + 80-tool pin live in the module (single source).
- Copy: `dashboard/src/components/gateway/tool-map-strings.ts` — Spanish-canonical, EN keys, adopted into the ONE locale engine (`registerStringTable`); canonical scheduler string imported VERBATIM from `lib/dataops-api.ts` (SCHEDULER_GAP + SCHEDULER_CLAUSE) — no restatement. `lib/i18n/**` untouched.
- Wired: `shell-tool-sheet.ts` renders the per-screen mapping block (routes 07 = /admin/agents|capsules|mcp · 08 = /admin/models|features · 24 = none shipped — renders via `screen` property, mount REPORTED); `view-mcp.ts` rows carry the permanent `spec-only · gap`/`simulated` badges (RFP-S07 §4 markers 1–2 — never a real tool result) + name-registration state; `view-agents.ts` picker chips (unavailable per AC-07-001) + static-catalog gap marker (07 §10 REQUIRED re-point NOT claimed). Chrome controls/commands/strings of the peer-owned sheet preserved; edits additive.
- Permanent markers rendered verbatim: 07 playground binding gap + static-catalog gap; skill.execute `simulated` + ai.generate|match `deterministic · zero-LLM`; 08 tune/compare/scorecard/synthetic gaps + scheduler string; 24 `spec-only · gap: gasto por tool aún no facturable` + `80 tools verificados` + `[unverified]` 82-marker.
- Tests `dashboard/e2e/tool-sheet-mapping.spec.ts` (7/7 green): registered-name set PARSED from `apps/mcp/tools_*.py` at runtime (80 `@mcp_app.tool` registrations — no hand list) and served as the mocked tools/list payload; per-row law proven (name ∈ payload ⇒ registered/simulated; unregistered ⇒ `spec-only · gap`; catalog down ⇒ `unavailable`, nothing claims registration). Includes 24 rows via `screen` property, playground badge law (AC-07-003), picker chips. Non-regression: smoke.spec.ts 17/17 (zero JS errors on /admin/agents + /admin/mcp). `vite build` ✓ · scoped tsc clean on touched files (project total 93 = peers' pre-existing baseline).
- REPORT-ONLY (outside claims): screen 24 has no view module/route (24 §9: no backend API) — mount + module = other lane; unregistered tools the backend must add or the UI keeps gap: `voyant.agent.grant.draft` · `agents.list` · `voyant.inbox.list` · `voyant.eval.compare` · `voyant.ops.spend`/`voyant.ops.*`; static MCP_TOOLS arrays (67) stale vs the 80 — missing 13 scraper-family tools; MODEL_OPTIONS in view-agents-types.ts carries model-brand strings (D-02 violation) — not fixed (unclaimed file). Uncommitted — lead integrates.

## 2026-12-16 — PKG-W1 scheduler runner (NEW engine): stored cron fires end-to-end — opencode-mimo-subagent
- Engine (reported for lead ratification): in-repo Django runner `apps/scraper/scheduler/**` (cron.py · runner.py · service.py · __init__) — deliberate, disclosed in the round report: Kestra adapter stays `not shipped` design intent; Temporal stays the job-body executor. Real 5-field Vixie cron parser (`CronExpression` — the pinned "no cron parser exists" gap item: validates AND computes fire times, timezone-aware, naive datetimes refused, never-firing expressions fail loudly).
- Firing (`SchedulerRunner.tick(now)` — controlled clock, no sleeps): per tick one slot per due schedule (earliest missed slot ≤ now; catch-up one per tick, never a stampede) · exactly-once per (schedule, slot) via new `ScheduleFiring` ledger (`voyant_schedule_firing`, unique `schedule+due_at`) — concurrent loser executes nothing and receipts nothing · executor seam = `execute_scheduled_job` → creates `ScrapeRun` + dispatches the shared pure-execution path (`api_core._start_scrape_workflow`, same as `POST /v1/scrape/start`). Every outcome receipted (PLAN-GOV-02): `schedule.fired` · `schedule.fire_failed` · `schedule.fire_denied`.
- Trigger-enable (VOY-19-013 · AC-19-015 · AC-19-009 · AC-06E-007): API create forces `enabled=False` (contract change — see report) · `enabled:true` on update opens the ONE `action_execution` approval item via `ApprovalService.create_request` and stays disabled until a human decision is applied (`request_enable`/`apply_enable`/`is_enable_granted`) · fail-closed: no grant / pending / auto-approved / self-decided → denial receipt, never fires · grant consumed once (`enable_approval_id`; re-enable = NEW item) · REJECT-SELF still the existing `decision_gate` (apps/approvals READ-ONLY — zero edits). Migration `0007_scrapeschedule_enable_approval_id_schedulefiring`.
- Tests: `tests/scraper/test_scheduler_cron.py` 8 · `tests/scraper/test_scheduler_runner.py` 10 (5 behaviors: controlled-clock firing+receipt · disabled never fires · enable-without-approval impossible+denial · enable-with-approved fires · concurrent exactly-once). tests/scraper 308 passed (full dir non-regression) · ruff check + format clean on touched files · ≤650 lines/file · 0 model-brand strings · no dashboard/** · no tests/ac_registry/** · no scripts/verification/** · apps/approvals untouched. Registry rows + canonical-gap-string flip PROPOSED to lead (docs untouched). Runner-module test-DB isolation (`test_voyant_scraper_scheduler`, integration-conftest pattern) disclosed in report. Uncommitted — lead integrates.

## 2026-16-12 follow-up (PKG-W1, lead-ruled): model-layer fail-closed default + next-tick semantics — opencode-mimo-subagent
- `ScrapeSchedule.enabled` default flipped `True → False` (fail-closed at the MODEL layer — every creation path produces `disabled: true` flows, not just the API); no data migration (existing enabled rows are legitimately human-enabled). Migration **0008** (`0008_alter_scrapeschedule_enabled`; 0007 untouched — safe if any live DB already applied it). `makemigrations --check` clean.
- ≤650 rule: the default/docstring change tipped `models.py` to 651 → per lead ruling the natural scheduling block (`ScrapeSchedule` + `ScheduleFiring`) extracted to `apps/scraper/models_scheduling.py` (governance `models_*` pattern, registration + back-compat re-export in `models.py`; tables/migration state byte-identical). `models.py` now 534 · `check_file_length.py` clean for all scraper/scheduler files (sole remaining violation `apps/mcp/gateway.py` 696 — NOT this lane, peer-owned, reported only).
- Timing contract documented in `apps/scraper/scheduler/__init__.py` (service surface screen 19 consumes): a decided approval applies at the NEXT `tick()` (`apply_approved_enables` at tick-top) — screen 19 keeps rendering `pending-approval` and next-fire `—` until then. No hooks added.
- Tests: +1 (`test_model_create_defaults_to_disabled_fail_closed` — bare ORM create, no API layer). Scheduler 19/19 · tests/scraper 309 passed · ruff check + format clean. Uncommitted — lead integrates.

## 2026-12-16 — M3b follow-up (D-02 zero model-brand strings + AC-07-003 REQUIRED re-point) — opencode-mimo-subagent
- **D-02 fixed (RFP-00:55 · RFP-NF-005 · CR4-web-data-suite:142 · O-18):** hardcoded MODEL_OPTIONS brand catalog removed entirely from `view-agents-types.ts` (incl. export + a `Whisper` model-brand in a tool description). The agent's Model field now renders the GOVERNED CONFIG ID only via the shared ID display law helper (`renderIdChip` — truncate middle + copy + full value in title/aria-label); no config = `no configurado` chip (`unavailable` state), never a default. Label = verbatim RFP-S18-013 `LLM (configurable, System Settings)`; config home = System Settings (screen 18) chip → /admin/settings (shipped route) + honest note (write surface `/v1/llm`, role = System, O-18 — 18's API verified SHIPPED: apps/llm_providers/api.py). `openCreateModal` overridden so 07 never seeds a model default; the form keeps persisting the opaque `model_name`/`model_provider` the backend stores (apps/ml_platform AgentDefinition). Provider echo dropped from the detail card. Zero model-brand strings in any rendered surface (final grep reported in the round report).
- **AC-07-003 REQUIRED re-point IMPLEMENTED (frontend-side verdict + evidence):** the annex gap register (RFP-S07 §4 marker 1) — "the shipped Playground binds unmounted /mcp/… routes + a static MCP_TOOLS array — it must be re-pointed to the real gateway (/mcp-gateway) as a REQUIRED wiring fix" — is frontend-side and now lands: discovery binds `GET /mcp-gateway/tools/list` (rows = exactly the permission-filtered payload — AC-07-001), invocation binds `POST /mcp-gateway/tools/call` `{name, arguments}` (ToolCallIn · InvokeResult.as_dict). The guessed-result fallbacks (`/mcp/tools/{name}/invoke`, `invokeViaRest` REST mappings, `/mcp/invoke`) are deleted — "bind to the REAL gateway only" (RFP-S07-006). Deny/timeout renders the AC-07-003 fail-closed card: `unavailable` chip + gateway reason + required_permission + receipt + retry — never a guessed tool result; allowed results render the gateway's own payload with receipt/audit ids. Catalog unreachable fails closed (zero rows, no static fallback). Marker 1's "until then" gap clause closes with this landing; permanent markers 2 (simulated/zero-LLM badges) and 4 (unavailable) unchanged.
- Tests `dashboard/e2e/tool-sheet-mapping.spec.ts` 13/13 green (all 7 original nodes kept + 5 re-point nodes + 2 D-02 nodes): rows = payload-exactly (static-only names invisible), Run POSTs /v1/mcp-gateway/tools/call with {name, arguments}, DENY → fail-closed card (reason + permission + receipt + retry, no result), 5xx → fail-closed + retry, catalog-down → zero rows; D-02: create form (no catalog/picker, `no configurado`, /admin/settings home chip, brand-scan empty) + detail (ID display law: truncate-middle + full in title). smoke.spec.ts 17/17 · vite build ✓ · scoped tsc clean (project 93 = peers' baseline).
- `lib/tool-map.ts` split for the ≤650 rule (658 → 146): vocabulary/types → `tool-map-vocab.ts`, registry rows → `tool-map-rows.ts`, public surface re-exports unchanged (scripts/check_file_length.py clean for all my files).
- REPORT-ONLY: `apps/mcp/gateway.py` (696) + `apps/scraper/models.py` (651) exceed the 650 rule (backend, unclaimed/banned to me); `view-agents-base.ts` still hardcodes brand defaults in `openCreateModal` (`groq`/`openai/gpt-oss-120b`) — neutralized by my override, needs a base-file fix (unclaimed); `view-agents-tabs.ts` Model column echoes raw `model_name` and has 7 pre-existing tsc errors (unclaimed); agent tool picker still uses the static MCP_TOOLS catalog (its `spec-only · gap` chip stays honest — re-point NOT in my claim); annex AC-07-003 cell (REJECT-SELF) disagrees with RFP-S07-006/§5 binding (playground fail-closed) — doc-register mismatch flagged. Uncommitted — lead integrates.

## 2026-12-16 — M3c citation-integrity (AC-07 mis-citation re-point, text-verified) — opencode-mimo-subagent
- **Adjudication honored:** the annex AC register (`docs/design/screens/07-agents-mcp-capsules.md` §14, lines 345–368, 15 original texts) is the definition of record; the RFP-S07 chapter stapled AC ids in list order (drift); the lead re-pointed the chapter 2026-12-16 (pre-fix pairings kept in its §5). Every `ac:` field + AC-07-* citation in `tool-map*.ts` / `tool-map-strings.ts` / `view-mcp.ts` comments / `tool-sheet-mapping.spec.ts` re-pointed per annex TEXT.
- **07 row re-points** (`tool-map-rows.ts`): new-agent AC-07-001→AC-07-003 (REJECT-SELF element; creation itself has NO annex AC — noted in source) · grant-request AC-07-002/007→AC-07-002+003+011 (receipt + REJECT-SELF + diff preview) · simulate-permissions AC-07-007/001→AC-07-001+008 (simulator diff = 008) · break-glass AC-07-004→AC-07-003+007 · revoke AC-07-007→AC-07-002 (grant-change receipt; typed-confirm element has no annex-07 text — noted) · lane grant-draft-card AC-07-007→AC-07-003 · lane inbox-list AC-07-005→AC-07-002 (decision-ledger = retrievable from /audit; inbox-as-tool has no AC — noted). Lattice/catalog/trio rows verified unchanged (AC-07-002/011 · 001/011 · 001).
- **source: quotes updated to the corrected chapter**: §4 "Request a grant | … | permission-diff receipt (AC-07-002/011)" (was §3 "(AC-07-002/007)") · §4 "Read agent state | … one state both lanes (AC-07-001/008)" (was "(AC-07-001)") · G-03 break-glass row "(AC-07-003/007)" added · §4 J3 "drafting agent's approve hidden + DENY (AC-07-003/008/009/011)" added. The catalog rows' mockup quote verified VERBATIM against `docs/design/mockups/07-*.html` ("42 de 80 visibles … INVISIBLES — nunca atenuadas ni contadas (AC-07-001)") — unchanged.
- **Rendered chip copy**: citation parentheticals re-pointed, Spanish content unchanged — grantDraft/agentDrafts "(REJECT-SELF · AC-07-003 · AC-AG-003)" · dualApproval "(AC-07-004)"→"(AC-07-003 · AC-07-007)" · revokeTyped "(AC-07-007 …)"→"(AC-07-002 …)" · playground bound/failClosed "(AC-07-003)"→"(AC-07-001)" (fail-closed criterion = "renders exactly" law, per chapter §5). `view-mcp.ts` comments + spec titles re-pointed the same way.
- **Full-sweep outcomes beyond 07** (every `ac:` field checked against its own annex register): 24 rows all text-verified unchanged. 08: run-suite AC-08-001 DROPPED (no annex AC covers suite triggering; AC-08-001 = the run matrix — noted in source) · runTuning AC-08-901→AC-08-902+905 (chapter §4 "Tune … new immutable run + receipt (AC-08-902/905)"; AC-08-901 stays in the gap string) · remaining 08 rows verified unchanged.
- VERIFY: vite build ✓ · tsc 93 = peers' baseline (scoped clean) · `tool-sheet-mapping.spec.ts` 13/13 + `smoke.spec.ts` 17/17 (30 passed) · `scripts/check_file_length.py` OK (my files ≤650; one transient FAIL run was a peer's in-flight edit, re-run stable 2× OK) · final grep: zero stale drifted citations (sole AC-07-005/014 mention = the deliberate "not cited because" exclusion note in revoke's source). Uncommitted — lead integrates.

## 2026-12-16 — opencode-mimo-subagent (M3 round 3: D-02 data-layer fix + gateway split)
- **Item 1 — D-02 leak at the data layer (own fix):** zero brand strings now in
  `apps/ml_platform/**` + `apps/evals/**` + `apps/mcp/**` source (grep-verified; documented
  exceptions only: frozen `apps/ml_platform/migrations/0002` snapshot + ops-plane names in
  `apps/core/config.py`, both report-only). `AgentDefinition.model_provider`/`model_name` and
  `AgentEvaluation.judge_model` default to EMPTY (`""` = `no configurado`); create endpoints never
  seed a default (explicit payload values stored verbatim as governed config ids).
- **Judge resolution shape (read first, kept real):** the eval judge is a REAL LLM call
  (`apps/evals/llm_client.py` → industry-standard `/chat/completions` wire protocol — docstring
  reworded from the brand protocol name). Resolution: explicit `judge_model` (run config payload) →
  governed config (settings + `LLMProvider` registry + secrets); if neither resolves a model the
  run REFUSES honestly (`LLMChatError` → run `failed` with the reason, no fabricated score). The
  `AgentEvaluation` runner is deterministic (intent-engine steps → 0/1) — no LLM call invented
  there. Migration `apps/ml_platform/migrations/0006_alter_agentdefinition_model_name_and_more.py`
  = 3 framework `AlterField`s, no data migration; `0002` frozen historical.
- **Item 2 — `apps/mcp/gateway.py` ≤650 (house rule):** split 696 → `gateway.py` 480 +
  new sibling `apps/mcp/gateway_identity.py` 278 (caller identity + attempt audit + lineage
  emission — the auth/audit leaf; pure code move). Public surface unchanged: `invoke_tool`,
  `ToolCallIn`, `InvokeResult`, `Caller`, `resolve_caller`, audit-action constants etc. all
  re-export from `gateway.py`; zero call-site changes outside the module family.
- VERIFY: `tests/evals tests/ml_platform tests/mcp_tools tests/agent_ops tests/governance` =
  418 passed (13 new: 8 judge-resolution/refusal + 5 no-seeded-defaults) ·
  `tests/mcp_tools/test_gateway_limits.py` 4/4 post-split · ruff check + format clean on all
  touched files · `makemigrations --check` = "No changes detected" ·
  `scripts/check_file_length.py` OK · no git commits.

## 2026-12-16 — M3d view-agents family (D-02 brand leak + picker → real gateway + tsc fixes) — opencode-mimo-subagent
- **ITEM 1 (D-02 leak):** `openCreateModal` seeds NOTHING (`groq`/`openai/gpt-oss-120b` gone) → empty fields render the honest `no configurado` state; every model surface (definitions table · deployment card · create modal · detail drawer) renders the governed config id via the shared `configIdChip` (middle-truncate + copy + full in `title`, `renderIdChip`) — never a raw `model_name` echo. Tolerates M3a's empty backend default: empty id → `no configurado`, honestly. Brand-token grep over `view-agents*.ts` = ZERO hits.
- **ITEM 2 (picker re-point, 07 §10 wiring fix — picker half):** static `MCP_TOOLS` array (78 lines) DELETED from `view-agents-types.ts`; picker rows now come only from `GET /mcp-gateway/tools/list` (permission-filtered payload, `parseGatewayCatalog`-verified shape); deny/unreachable/5xx/malformed → fail-closed card (`toolmap.catalogUnavailable` reason + error + `reintentar`, zero rows/chips) — never a guessed list. `toolmap.gap.staticCatalog` flipped to a dated **2026-12-16 RESUELTO** marker with the pre-fix record kept. Keep-the-type/delete-the-data: `GatewayToolEntry`/`ToolPickerRow` types kept; category grouping (`categoryForTool` + `TOOL_CATEGORIES`) is display-only presentation.
- **ITEM 3:** the 7 pre-existing `view-agents-tabs.ts` tsc errors fixed honestly (`.at(-1)` + guard — no suppression). One template-literal bug found en route (backticks inside an HTML comment) and fixed. Project tsc = 87 errors (peers' canvas/graph/canvas files), **ZERO in the view-agents/tool-map family**.
- VERIFY: `vite build` ✓ · e2e **32 passed** = `tool-sheet-mapping.spec.ts` 15/15 (13 + 2 new picker nodes: payload-sourced rows incl. a never-appearing name-outside-payload, and 5xx fail-closed with zero rows) + `smoke.spec.ts` 17/17 · `check_file_length.py`: my files 106/496/212/355/149/580 ≤650 (the script's 1 FAIL = `scripts/verification/run_ac_matrix.py` 743 — peers' file) · brand grep zero hits. Uncommitted — lead integrates.
- **Doc sites for the LEAD to date-flip (I did NOT edit docs):** annex 07 §10 (`docs/design/screens/07-agents-mcp-capsules.md:210` — "…the agent tool picker half stays `spec-only · gap`") and the chapter's "Still open" bullet (`docs/rfp/screens/RFP-S07-agents-mcp-capsules.md:100–101` — "its `toolmap.gap.staticCatalog` chip stays until that picker re-points"). Both are now stale as of this round (picker re-pointed 2026-12-16).

## 2026-12-16 — opencode-mimo-subagent (M3 round 4: D-02 seeded-catalog fix in apps/llm_providers)
- **Adjudication executed (binding):** "D-02 wins over 'the registry is a catalog of real vendor
  ids'… A SEEDED brand catalog is PRODUCT CONTENT… the honest shape is an EMPTY registry on a
  fresh install; operators add providers/models through screen 18's write surface. Fake neutral
  placeholder rows are FORBIDDEN (no-fakes law)."
- **`apps/llm_providers/seed.py` final shape = "the seed ships nothing":** the `PROVIDERS` brand
  catalog (Groq/OpenAI/Anthropic/MiMo-Xiaomi/Gemini/Mistral/DeepSeek + 20 brand model rows) and
  the `seed_registry()` upsert are DELETED (a no-op seed would be a stub — no-fakes law). Kept:
  `seed_active_intent_config()` (real reconciliation: mirrors settings primary into the
  `ActiveLLMConfig` display row, fail-closed, deletes stale when engine disabled) + the CLI
  entry, now row-planting-free. Invokers updated: the only importers were tests (no management
  command / Makefile / compose / entrypoint invokes it; CLI is a manual ops step).
- **`apps/llm_providers/models.py`** — 6 brand sites neutralized (module + class docstring, 4
  help_texts → "as configured by the operator"); "OpenAI-compatible" → "industry-standard
  `/chat/completions` wire protocol" (protocol naming, same as `llm_client.py`). Migration
  `apps/llm_providers/migrations/0003_alter_llmmodel_name_alter_llmprovider_api_base_url_and_more.py`
  = 4 framework `AlterField`s (help_text only), no data migration; `0001`/`0002` frozen.
- **Found + fixed in the sweep:** `apps/llm_providers/api.py` `test_provider` seeded a brand
  model default (`payload.get("model", "gpt-3.5-turbo")`) → honest 400 refusal when no model
  resolves (never-seed-a-default). Also `create_provider` crashed at `import slugify` (module
  not installed, not in requirements, sole usage in repo) → Django built-in
  `django.utils.text.slugify`.
- **Tests:** `tests/llm_providers/test_seed_registry.py` rewritten (7: seed plants zero rows on a
  fresh registry / fail-closed without operator rows / active-intent mirror + 2 fail-closed +
  disabled-engine cleanup, neutral `cfg-governed-01`-style fixtures via override_settings) ·
  `tests/llm_providers/test_registry_api_shape.py` NEW (7: fresh registry empty · surface holds
  zero brand strings · operator rows round-trip verbatim · connection test refuses without a
  model / uses resolved + explicit ids verbatim) · `tests/evals/test_llm_client.py` +1 (judge
  resolution works with an EMPTY registry) · `tests/llm_providers/test_seed_model_set.py` DELETED
  (its subject — the seeded catalog vs settings — must not exist).
- VERIFY: 510 passed (`tests/evals` 169 · `tests/ml_platform` 29 · `tests/mcp_tools` 112 ·
  `tests/agent_ops` 21 · `tests/governance` 88 · `tests/llm_providers` 14 · `tests/intent` 77 —
  the registry's other consumer) · ruff check + format clean · `makemigrations --check` = "No
  changes detected" · widened D-02 sweep (`apps/llm_providers/**` + re-proved
  `ml_platform|evals|mcp`) ZERO hits outside documented exceptions · `check_file_length.py`
  repo-wide FAIL is solely peers' `scripts/verification/run_ac_matrix.py` (743; not mine to
  touch — my files max 364) · no git commits.

## 2026-12-16 — opencode-mimo-subagent (M3 round 5: deterministic truth law for `is_default`)
- **Adjudication executed (binding):** "deterministic truth law — resolution must NEVER pick
  arbitrarily between two defaults." Write surface moves the default transactionally (last
  explicit write wins); resolution fail-closes on ambiguity with an explicit error naming it —
  never a silent `.first()`.
- **`is_default` consumer map (read first):** the ONE resolution consumer is
  `apps/intent/engine_providers.py::_default_model` (`filter(status="active",
  is_default=True).first()` → failover chain fallback candidates → plan generation; re-exported
  by `apps/intent/engine.py`) — that `.first()` WAS the arbitrary pick. Writers: `create_provider`
  inline models + `add_model` (no model-update endpoint exists). NOT consumers (report-only):
  judge resolution (`apps/evals/llm_client.py`), `seed_active_intent_config`, `set_active_config`
  (explicit ids), serializers, dashboard (no hits).
- **Write enforcement (half 1):** single write path `_create_model_row` in
  `apps/llm_providers/api.py` — `is_default=True` MOVES the default: same
  `transaction.atomic()` clears the provider's other rows (create_provider + add_model both
  wrapped). No audit/mutation-receipt mechanism exists in this surface (checked) — none invented;
  the transactional clear IS the enforcement.
- **Resolution fail-closed (half 2):** new `apps/llm_providers/models.py::resolve_default_model` +
  `AmbiguousDefaultModelError` — 0 defaults → `None` (honest absent candidate), 1 active → that
  row, ≥2 (any status, pre-release rows predate enforcement; no data migration) → raise naming
  provider + both model ids ("refusing to pick arbitrarily"). `engine_providers._default_model`
  delegates (silent `.first()` deleted); refusal propagates through chain build (fail-closed).
- **DB constraint adjudicated NO:** a partial `UniqueConstraint(provider, is_default=True)` would
  make `migrate` fail on dirty pre-release rows we may not clean (no-data-migration precedent) —
  code-layer enforcement + fail-closed resolver is the sanctioned defense-in-depth pair. Residual
  write race is caught by the resolver's refusal.
- **Tests:** `tests/llm_providers/test_default_truth.py` NEW (10): default moves on write ·
  non-default writes move nothing · inline multi-default = deterministic last-wins · move+create
  share ONE transaction (fault-injection rollback proof) · helper + engine lookup both refuse on
  2 defaults with named ambiguity (incl. inactive-second row) · zero/one/inactive shapes stay
  honest. Neutral `cfg-governed-01`-family fixtures.
- Also neutralized 2 pre-existing `mimo-v2.6-*` id mentions in `engine_providers.py` docstring/comments
  (predated this round; concrete ids now referenced via `settings.LLM_MODEL(_FALLBACKS)`).
- VERIFY: 520 passed (tests/evals 169 · ml_platform 29 · mcp_tools 112 · agent_ops 21 · governance
  88 · llm_providers 24 · intent 77) · ruff check + format clean · `makemigrations --check` = "No
  changes detected" (no model options touched) · touched-file brand grep ZERO hits ·
  `check_file_length.py` sole FAIL = peers' `run_ac_matrix.py` (741, routed to A3 — not mine) ·
  no git commits.
- Prose-mode AC capture wave (screens 09/10/11 · 63 ACs) + annex-14 pipe fix: extractor `tests/ac_registry/ac_support.py::prose_ac_records` (containing sentence + paragraph heading; sentence-pair alts on AC-11-904/905/907) closes the corpus at 572 = 509 table + 63 prose; registry 130 → 193 entries + 3 screen blocks (09=M1 · 10=M5 · 11=M7 per RFP-TR-TRACEABILITY §3 rows 89–91). Classification: 7 live · 24 `spec-only · gap` (annex's own gap strings) · 32 `not-implemented · milestone` (new status; reason names owed milestone + code fact). New tests `test_ac09_governance.py` / `test_ac10_streaming.py` / `test_ac11_workspaces.py` (7 pass · 56 xfail-strict). Runner extended (prose doc-truth branch, deferred status, declared-checks matrix) and split into run_ac_matrix.py + ac_matrix_render.py (650 rule). Annex-14 `approve\|reject` raw-pipe fix + AC-14-001 registry update (lead-authorized, atomic). Measure: `--write` exit 0 twice · matrix byte-identical (322 lines) · `--gate` reds = 130 gap/deferred + 1 real FAIL (AC-13-002, peer view-mcp.ts — flagged in OUTBOX) · ruff check+format clean · check_file_length green on all lane files.

## 2026-12-16 — M3e defect round (AC-13-002 silent-empty-list, view-mcp.ts) — opencode-mimo-subagent
- **Defect (verbatim from the AC matrix):** "`dashboard/src/views/view-mcp.ts` has a fail-closed catch that assigns `this.tools = []` without an error state, tripping the AC-13-002 silent-empty-list law." Sole silent variant found in the whole lane (`view-mcp.ts:_loadGatewayCatalog` catch) — `view-agents-base.ts`'s catches all already set an error state (`toolCatalogState='unavailable'` + reason + retry for the picker; `reportUnavailable`→denial surface for agents/evals/deployments).
- **Fix (state-machine hygiene, no verdict/endpoint changes):** `view-mcp.ts` gained the shared loader's vocabulary — `toolCatalogState: 'loading'|'ready'|'unavailable'` + `toolCatalogError`. The catch now flips `toolCatalogState='unavailable'` with the error message and the surface renders the fail-closed shape: `toolmap.catalogUnavailable` reason + `data-tool-failreason` + `↻ reintentar` (`data-tool-retry` → re-runs the real loader) + zero rows/badges. Loading renders a status line (no longer masquerades as unavailable), the header count + "All Tools (n)" are state-aware (no "Explore and test 0 MCP tools" bare-empty claim), and a ready-but-empty payload says WHY (`data-tool-empty`: gateway returned 0 tools for this caller — never a guessed permission).
- **e2e:** adapted the existing fail-closed node to assert the AC-13-002 shape (reason + retry + failreason visible, zero rows/badges, no bare-empty claim, tree carries the reason) — original assertions kept intact — and added a functional-retry node (retry re-attempts the real catalog, rows appear, card gone).
- **Bonus hygiene (same file, honest type fixes):** the 7 pre-existing `view-mcp.ts` tsc errors fixed properly (`selectTool` schema cast shape + `categoryTree[cat] ?? []`) — scoped tsc now ZERO errors in the whole MCP lane.
- VERIFY: `vite build` ✓ · tsc project 79 (peers' only; my family 0 errors) · e2e **33 passed** (`tool-sheet-mapping.spec.ts` 16/16 + `smoke.spec.ts` 17/17) · `check_file_length.py` OK (view-mcp 564 · base 496 · spec 601) · grep proof: the only tool-list/picker clears are view-mcp.ts:151→153 and view-agents-base.ts:252→254 (both `toolCatalogState='unavailable'`) + the agents/evals/deployments clears routed through `reportUnavailable`/403 verbatim denial — zero silent resets. Uncommitted — lead integrates.

## 2026-12-16 — lead integration batch (rulings · re-pin · commit) — opencode-mimo-lead
- **Queue scoping ruling (O-11), binding:** admins see all pending · `write:approvals` holders see decidable items · requesters see own requests — union semantics with cross-tenant isolation per role; the pending-only endpoint stays. Frozen verdict contract: `can_decide` + `decide_block_reason` (`self_request`|`no_write_approvals`|`not_pending`|`identity_unverified`|null), precedence `identity_unverified → not_pending → self_request → no_write_approvals`; UI gates purely on the verdict, fail-closed when absent.
- **Scheduler-string flip APPROVED:** the canonical gap string `spec-only · gap: scheduler not implemented (storage-only)` flips to W1's implemented wording (`implemented · in-repo runner (SchedulerRunner.tick · exactly-once via ScheduleFiring unique slot)`), keeping the standard clause `target: Kestra via PKG-W1 adapter (not shipped)` — ships atomically with the AC-19-015 cell amendment + registry rows (queued behind A3's extraction round; pre-fix records kept per the marker law).
- **Counts re-pin (2026-12-16):** all 40 doc claims match measured ground truth — 506 REST · 29 Django apps · 32 app packages · 3,956 test functions · 166,248 py-LOC (excl. migrations) · 23,223 ts-LOC; the 4 `3,583` claims + 11 count claims re-based to measurement, PLAN-VV-04 endpoint count updated, `doc_counts.json` snapshots re-pinned via `--update`.
- **Format-gate diagnosis (report-only):** `ruff format --check` is pre-existing red at HEAD on 428 committed files — formatter-style evolution across ruff releases, and CI installs unpinned `pip install ruff`; NOT this batch's churn (our waves' files are all format-clean). Queued remediation: pin the CI ruff version, then a dedicated one-time normalization commit — never mixed into feature batches.

## 2026-12-16 — M4 WAVE frontend lane (06-family Web Data Console) — opencode-mimo-subagent
- SCOPE: `dashboard/src/views/view-scraper*.ts` + sibling modules + string tables, `dashboard/e2e/scraper-*.spec.ts` (new). Specs law: docs/design/screens 06/06b/06c/06d §4 + RFP-S06* — READ-ONLY (zero doc edits; CLAIMS/LEDGER appends only).
- WIRING (control → live endpoint | honest label): 06 Hub KPIs → live feeds / `no configurado` (running jobs = length of SERVER-filtered `GET /scraper/jobs?status=running`, rows-today + success-rate `no configurado`); 06b `Validar ahora` → `GET /scraper/templates/validate` · `Preview` → `GET /scraper/templates/{id}/preview` · `Publicar` → `POST /approvals` (14, `scraper.template.publish`) · template create/edit/delete → `spec-only · gap` (MCP-only surface) + seed-gap empty state; 06c lane A `Generar plan` → `POST /intent/intent/query` (plan-only, `execute` NEVER sent) · lane B → `POST /mcp-gateway/tools/call` `voyant.scraper.ai.generate({description})` / `match({url})` · `Aprobar y ejecutar` → `POST /approvals` ONLY (`scraper.workflow.run_draft`, source 06c) + `pending-approval · cola 14`, ZERO `/scrape/start` · `Rechazar` → `draft retained as evidence`; 06d `Guardar workflow` → `POST /scraper/v2/workflows` | `PUT .../{id}` (O-37 one authority, `execution_scope: executes|stored-only` per step) · `Validar workflow` → validate verdict · `Ejecutar borrador` → approvals-only (J4); Runs: rows → `GET /scraper/v2/runs` · `Inspeccionar` → `GET /scraper/jobs/{task_id}/audit/live` · `Retry as new run` → `POST /scrape/start` (`nuevo recibo · nunca un reintento silencioso`) · `Recibo` → `/admin/audit?trace=…` (screen 15) · `Export evidence` → `spec-only · gap` (21 · O-31); Schedules: CRUD live (`POST {task_id,cron_expr,timezone}` created disabled · trigger-enable = approval-gated `PUT {enabled:true}`), firings ledger → `GET /schedules/{id}/firings` (newest slot first), `Pausar todas` → PUT `enabled:false`. FLIP strings VERBATIM ×3 (`implementado · runner en repo (SchedulerRunner.tick · exactamente-una vez vía ScheduleFiring)` · `target: Kestra via PKG-W1 adapter (not shipped)` · `flows created disabled: true · trigger-enable = approval item`); `next run` = real `next_fire_utc` or `—` (SR-08, never fabricated); `enable_approval` enum honest (missing field → `no configurado`). Fail-closed `loading|ready|unavailable` + verbatim reason + retry on EVERY feed incl. templates/jobs/results (per-surface, one failing tile never blanks the strip — no stacked app-wide denial takeover over the per-surface retry). PLAN-M4-03 human-only: proxy/fingerprint `solo humano`, credentials modal masked + inert secret field, CAPTCHA `ausente por diseño`. i18n: ONE engine + `registerStringTable`, ES-canonical, honesty vocabulary verbatim. D-02: zero model-brand strings incl. rendered-page sweep. 06c workspace decision law interpreted as J4-seam-only (REJECT-SELF) — stated to lead.
- e2e: 5 specs · 40 tests (console shell + deep-links · templates · builder Save-authority · web-agent dual-drive · runs+schedules) with field-for-field backend mocks (`scraper-fixtures.ts`). **40/40 green ×2 on isolated port 3210** via NEW `e2e/scraper-playwright.config.ts` — evidence note: the shared port-3000 dev server is torn down mid-run by PEER Playwright runs (`net::ERR_CONNECTION_REFUSED` captured 2026-12-16; one shared-port run degraded to 35/40 with peer artifacts in test-results). Shared `playwright.config.ts` untouched; peers may adopt the same isolation pattern.
- SHARED-COMPONENT BUG (outside claim paths — ownership REPORTED to lead): `dashboard/src/components/voyant-detail-panel.ts` rendered into light DOM where `<slot>` can never project → every panel body (06 + peers' view-sources/view-ontology) painted in-flow UNDER the panel's own fixed scrim (z overlay) = body controls unclickable, clicks closed the panel instead. Fixed by letting the panel render into a shadow root so the slot projects into the docked body (verified hit-chain: retry button is topmost above the scrim). Peers' slotted selectors keep matching (content stays light DOM). `voyant-metric-card.ts`/`saas-sidebar.ts` light-DOM roots have no slots — untouched.
- VERIFY: `npx vite build` ✓ (50s, pre-existing chunk-size warning only) · scoped `npx tsc --noEmit` 0 errors in view-scraper/e2e-scraper files, project TOTAL 67 = pre-lane baseline (ZERO new) · `check_design_tokens.py` 0 findings (hex + custom-prop + projection + z-index + class-surface) · `check_file_length.py` OK (all lane files ≤650) · honesty/brand grep proofs in specs. No git commits (lead integrates). No apps/**, docs/** (beyond appends), scripts/verification/**, tests/** edits; peers' uncommitted work untouched.

## 2026-12-17 — shutdown snapshot (lead) — opencode-mimo-lead
- **Machine shutdown — work secured:** full wave batch committed + pushed as a safety snapshot (foundation-audit remediations · dep-pin law PLAN-VV-07 · P1 fix wave ×4 lanes · M4 wave lanes 1–2 done). No lane work was lost; all fix rounds completed before shutdown (M4-FE 40/40 e2e green ×2).
- **Adjudications recorded:** scheduler agent's `apps/scraper/api_core.py` excursion ACCEPTED (run_id wiring intrinsic to C1) · MCP-tools `tools_catalog.py` preset scoping ACCEPTED · M4-BE's no-seed gallery ruling ADOPTED (06b chapter law) · M4-FE's J4-seam-only `Aprobar y ejecutar` ADOPTED (REJECT-SELF) · M4-FE's 06c-as-deep-link reading ADOPTED (strip keeps 7 spec tabs) · M4-FE's `voyant-detail-panel.ts` slot fix ACCEPTED (shared-component bug, panel bodies were unclickable — lead absorbs ownership) · e2e port policy: lane-owned playwright configs on isolated ports (M4-FE's port-3210 pattern) — adopt as standard.
- **Pending at resume (integration queue):** v5 full-suite run (number of record) · counts re-pin (test_functions + ts_loc, 4 stale claims in README/FR-SPEC/MASTER-PLAN) · scheduler-string doc flip atomic batch (docs + registry rows + AC-19-015 cell — A3's registry round was STOPPED mid-flight, re-dispatch or resume) · one-time ruff format normalization (421 files) as its OWN commit · doc_mcp_bridge.md:34 stale line.
- **Follow-up register (tenant-law durability round):** ScrapeTemplate.tenant_id default "system" footgun · storage_activities.py:60 default_tenant_id fallback · AgentSkill.name global-unique collision trap · execute_sql strict-tenant hardening · malformed-UUID error shapes beyond template_api · i18n remainder (~18 views) folds into M5–M7 waves.
- A3 registry session was signalled STOP but had no ack at shutdown — treat its in-flight edits as WIP on resume.

## 2026-12-17 — restart integration + scheduler-string FLIP (lead) — opencode-mimo-lead
- **Integration queue executed:** one-time ruff format + lint normalization as its OWN commit (PLAN-VV-07; 421 files + 124 lint fixes) — **both CI gates green for the first time** (`ruff check` clean · `format --check` 896/896; the full-tree lint blind spot closed — lanes had only ever checked touched files). Counts re-pin: REST 506→507 · test functions 3,956→4,150 (+ 4 stale `3,583` prose sites) — `check_doc_truth` 40/40 green. **v5 full suite (number of record): 3,646 passed / 26 skipped / 232 xfailed / 0 failed** (842s, serial, TLS fail-closed live-boot contract).
- **Scheduler-string FLIP ships (this closes LEDGER-712):** `SCHEDULER_GAP` → `implemented · in-repo runner (SchedulerRunner.tick · exactly-once via ScheduleFiring unique slot)` keeping `SCHEDULER_CLAUSE` (`target: Kestra via PKG-W1 adapter (not shipped)`) — dataops constant + `test_ac_05_907` literal law + current-fact prose in 02/06/06b/06c/06d/19/27 (incl. 19 §10 gap register = W1 CLOSED, 06 §1.1 carries the full pre-fix record). Pre-fix records kept per the marker law: AC-06A-006/010 · AC-06E-005 · AC-19-004 cells + rows + xfail reasons untouched (REPORT items; "amendment mandate covers AC-19-015 only" stands) · RFP chapters frozen (precedent set by the AC-19-015 round).
- **Lead ruling — two-string honesty split (binding):** the W1 runner fires **`ScrapeSchedule` ONLY** (`SchedulerRunner.tick` iterates `ScrapeSchedule.objects`); `apps/pipelines.Pipeline.schedule` (05) and 27's embedding-pipeline schedules have NO runner — a blanket flip would claim a firing cron there (T-03 breach). Therefore `SCHEDULER_GAP` = scrape-backed surfaces (02/06/19 + tool-map seam) and a new `PIPELINE_SCHEDULER_GAP` = `spec-only · gap: pipeline schedules not wired to the in-repo runner (ScrapeSchedule-only)` serves 05/27 (`pipelineSchedulerGapRow()` replaces the dead `schedulerGapRow()`, zero consumers). AC-27-006 + AC-06C-009 cells amended with pre-fix records (both unregistered — zero registry drift); their mockup-pinned chip copy unchanged.
- **Follow-up register additions:** dashboard `tsc --noEmit` = 67 pre-existing errors (known M4-FE baseline; `vite build` green — CI does not typecheck) → M4-FE-finish lane chips it; matrix `--write`×2 + `--gate` still queued (gap/deferred-only reds expected; AC-13-002 pass).
- **Commits:** `7296f21` format+lint normalization · `47d5019` counts re-pin · `bb53283` FLIP batch · (this entry + status board).
- **Next:** matrix round → M4-finish (2 agents) → M5 (5 agents: 10/19/20/22 + shared seam) → M6 (9 verticals, 2 sub-waves) → M7 (6 screens + AC-sweep to 572) — every wave ends with the lead audit gate (scoped tests + doc gates + code review) before push.

## 2026-12-17 — VOY-ARCH-LAW-00 + wave P0 dispatch (lead) — opencode-mimo-lead
- **Law adopted (user order: "NO FALLBACKS anywhere in the whole project — no fake, no bypasses, only real code; fail if something is not working"):** VOY-ARCH-LAW-00 written to `docs/architecture/2026-12-16-SYSTEM-ARCHITECTURE.md` §7 (definitions · seam failure semantics · single-path engine map · W2 PKG-Kestra-adapter = improve-not-wrap) + PLAN-GOV-09/10 + wave P0 worklist P0-1…P0-8 in the plan §12 (`232bc28`). Engine map: Kafka = events · Kestra = ALL job execution (once W2 ships; runner absorbed with NO fallback path) · Temporal = code workflows · our code = law + product.
- **Enforcement gate lands (`c3a7b7a`):** `scripts/verification/verify_no_fallbacks.py` (tenant/system-actor fallbacks · swallows · dead defensiveness · dev-bypass) + lead-reviewed honest-state allowlist (every entry requires a reason; 1 entry: versioning runner's unborn-ref existence check). Baseline of record: **62 findings · 1 allowlisted · 61 violations**. `run_ac_matrix.py` TLS downgrade killed (P0-4): no CA = exit 2, no downgrade path.
- **Gate-derived adjudications (lead):** `tenant_binding.py:72` = false positive (empty-default + 403 = the correct fail-closed shape; regex tightened) · `config.py:316 InvalidPath` = REAL (vault backend declaring Vault single-source-of-truth must not silently stand in env values — backend-aware fail-closed goes to lane P0-B) · `api_schedules.py:255 ScheduleEnableRefused: pass` = REAL (denial receipted but invisible to the HTTP caller — response must surface the refusal) · 17 of 19 `except ImportError` guard packages that ARE in requirements.txt (dead defensiveness masking broken installs — requirements:61-69 comment documents the sklearn degrade disease) · `serving.py:114` joblib→pickle = REAL second path · prophet/onnxruntime unlisted deps = spec-adjudication items.
- **Wave P0 dispatched (3 parallel lanes, disjoint file ownership, A2A CLAIMS rows, no agent commits — lead integrates):** P0-A tenant-law purge (30 Python sites + `default_tenant_id` setting + `ScrapeTemplate.tenant_id` default="system" + AgentSkill collision shape) · P0-B import honesty (19 dead-defensiveness sites + joblib/pickle + NoOpTracer + secrets-chain + prophet/onnxruntime dep decisions) · P0-C swallows + actor sources + FE tenant (api_schedules refusal surfacing · 5 empty catches in view-dashboards · 3 `actor or "system"` sinks · auth.ts `?? 'default'`). Each removal ships a test asserting the failure now FAILS.
- **After the lanes:** lead audit gate (verify_no_fallbacks green vs allowlist + scoped tests + code review) → wire the gate into CI beside `verify_deps_pins.py` → matrix `--write`×2 + `--gate` (needs DB free) → push → M4-finish → M5.

## 2026-12-17 — wave P0: lanes A–D complete + lead adjudications (lead) — opencode-mimo-lead
- **Lane reports (no agent commits — lead integrates):** P0-A tenant purge COMPLETE (30 sites · `default_tenant_id` deleted · `ScrapeTemplate.tenant_id` default removed + migration 0009 · 207 tests green) · P0-B import honesty COMPLETE (19 dead-defensiveness sites unconditional · joblib→pickle deleted · `_NoOpTracer` deleted · secrets chain backend-aware · prophet designed-forward · pyRserve **irreconcilable** with the deliberate `numpy>=2` anchor — removed from requirements with the measured incompatibility recorded (2026-12-17, numpy 2.5.5); `r_bridge` = use-time probe raising named `SystemError VYNT-6010` (prophet precedent) · 114 tests green · ABI chain verified) · P0-C swallows/actors/FE COMPLETE (schedule-enable refusal verdict fields `enable_refused*` on 200 · 5 empty catches → `configMergeError` + `role="alert"` · 3 actor sinks → `ActorRequiredError`/`require_actor` · FE `TENANT_UNAVAILABLE='unavailable'` + fail-closed `getBindingStatus` · 97 tests green · tsc 67 = baseline) · P0-D capsules COMPLETE (15 endpoints + export/import/schema sites → `_require_tenant_identity`/`_refuse_tenant_mismatch` named 403s · 215 tests green isolated · gate class 0).
- **Lead fixes this round:** gateway force-binds `actor=caller.subject` (spoof-proof, like `tenant_id`) + MCP tool threads it + intent engine states `SYSTEM_ACTOR="system:intent-engine"` at the source (2 broken call sites P0-C flagged at `tools_ontology.py:343`/`engine_tool_prefix.py:121`; `ActorRequiredError` re-raise so the raise is never absorbed into a tool error payload) · GraphQL entry `context.tenant_id="default"` swallow → named 400 refusal · secrets chain fully fail-closed (Vault auth failure + per-key Vault errors = BOOT FAILURES; the old "warning + env stands in" test rewritten to the ruled contract — 62/62) · `graphene-django`/`graphene` bounded pins (GraphQL was declared in pyproject but missing from requirements) · `verify_deps_pins` **and** `verify_no_fallbacks` wired into CI (the dep-pin gate was never actually wired) · gate regex blind spots closed (`= "default"` assignments; typed signature defaults `realm: str = "default"`; annotation can't span parameters — `tier: str = "default"` named-tier false positive excluded).
- **Adjudications (lead, binding):** (1) **identity resolution law** — stated caller value → entity's stated claim → honest empty `""`; `"default"` is invented and forbidden in code (test data may state any value); access/isolation boundaries REFUSE blank identity with a named reason (precedent `capsule_registry._require_realm`), label/destination writes pass honest-empty (precedent `capsule_import` realm_id). Function-level `realm/tenant_id = "default"` defaults purged: capsules (lead) + 10 sites across agent_ops/approvals/evals/lineage×3/notifications/searxng/serper/sensors = **lane P0-F**. (2) P0-D export memory-pointer precedence **ACCEPTED as shipped** (stated pointer tenant wins over the derived capsule tenant; only absence derives). (3) P0-D boundary-HTTP-mapping flag **RESOLVED** — `TenantMiddleware` maps `HttpError`→named 400 JSON (P0-A), GraphQL entry fixed (lead), django-ninja surfaces map natively. (4) P0-D conftest-credential gap **CONFIRMED mechanism** (pyproject fake `voyant:voyant` wins by import order when `apps/capsules/tests/` runs outside the `tests/**` conftest umbrella; `DATABASE_URL` unprefixed is what Settings reads) — honest fix assigned to P0-F; shared-`test_voyant` DB contention with concurrent lanes documented as infra noise (shuffled victims), never code. (5) **MODEL-level `realm`/`tenant_id` field defaults (`TenantModel.realm` etc.) + data migration = one dedicated follow-up item** (schema class; existing rows' real realms are unknown — migration cannot invent them). (6) P0-B vault fail-open = FIXED (lead). (7) `stats_activities` ApplicationError code surfacing (Temporal boundary) → follow-up register.
- **Follow-up register (post-wave, migration/UX-needing):** AgentSkill.name global-unique → per-tenant uniqueness (migration + adjudication) · `TenantModel.realm`/capsule model field defaults + data migration (item 5 above) · `stats_activities` error-code surfacing · P0-C #3 refusal-token chip display mapping · P0-C #4 `getBindingStatus` unbound-state chip ownership · P0-C #6 `api_schedules._actor()` `"unknown-api-principal"` actor-law sibling · P0-C #7 i18n literals → CRACK-3 lane.
- **Gate state:** `verify_no_fallbacks` was **0 violations tree-wide** before the blind-spot regex extension; extended gate surfaces the 10 contract-default sites (P0-F in flight) + P0-E dev-bypass lane live (`_auth_disabled` kill switches · fabricated `local-dev` wildcard admin · `security_enabled` false switch · `SECURE_SSL_REDIRECT`/secure-cookies dev weakeners — all banned by the law; P0-E deletes them).
- **Next:** P0-E/P0-F reports → wave audit gate (serial suite numbers of record + counts re-pin 4,250+ tests/ts_loc + matrix `--write`×2 + `--gate`) → commit + push → M4-finish (2 agents) → M5 (5 agents) → M6 (2 sub-waves) → M7 (AC sweep to 572).

## 2026-12-17 — VOY-ARCH-LAW-00 lane P0-E complete (dev-mode bypass purge) — opencode-mimo-subagent
- **Sites deleted (one production path, auth always enforced):** `apps/core/security/auth.py` — `_auth_disabled()` kill switches (settings flag + implicit `env == "local"`) and the three fabricated `local-dev` wildcard super-admin principals deleted; `get_current_user` → named 401 `ERR_AUTH_MISSING`, `require_role`/`require_permission` resolve only through real `validate_token` · `apps/core/security/tenant_binding.py` rewritten — `auth_enforced()` kept (middleware import) always-True; `bind_tenant(user, header_tenant, token_present)` full named-refusal contract (403 mismatched/empty tenant claim + header-trust-without-principal, 401 presented-but-unvalidated token, `None` only for genuinely unscoped traffic) · `apps/ontology/action_handlers.py:51-70` `default_permission_check` no principal in context → DENY fail-closed · `voyant_project/security_settings.py` `security_enabled` switch/validator/headers-gate deleted → `get_security_headers()` (:236) unconditional · `voyant_project/settings.py:119-121` `SECURE_SSL_REDIRECT`/`SESSION_COOKIE_SECURE`/`CSRF_COOKIE_SECURE` unconditional (dev weakeners gone) · `apps/admin_panel/api_search.py:147-160` tenant realm = real-or-null (exactly one distinct non-blank stored row realm → that value, else `None`) + `apps/admin_panel/schemas.py:284` `TenantInfo.realm: str | None = None` — never invented. `apps/core/api_utils.auth_guard` (8th site, 68 consumers) NOT in P0-E's exclusive paths → adjudication to lead, report-only.
- **Test sweep (blast radius measured 27 files → all fixed green):** every bypass-reliant test now authenticates with REAL RS256 tokens (real keypair + real `validate_token` via `tests/auth_support.py`; IdP key-document stand-in at the external boundary only) or asserts the named 401/403/400 refusal. Evidence module `tests/security/test_no_dev_bypass.py` = **23 tests** (named refusals · TLS posture unconditional · realm/tenant never fabricated · device-token seam pin). Final scoped re-verification this round: 348 + 348 + 143 passed (3 xfailed), 0 failures; lineage 89/89 after absorbing the P0-F emitter realm law (33 mechanical `realm=` test-data call sites in tests/lineage/*).
- **Peer-contract observations (identity law, P0-F/P0-G — tests state realm as DATA, code never invents):** `apps/ml_platform/activation.py:204` create_request missing `realm=` = lead-fixed (`realm=agent.realm`) mid-round; `tests/approvals/test_decision_verdict.py` + `tests/sensors/test_sensor_capture.py` test-call sites stated `realm=` (lead convention `realm="default"` as test data); `apps/evals/runner.py` + `apps/lineage/emitter.py` + `apps/approvals/services.py` realm-required refusals verified firing. No product files touched outside P0-E's exclusive set.
- **Adjudications queued for the wave gate:** (a) `auth_guard` local-mode bypass (8th site, out of scope) · (b) device-token/JWT `Authorization` collision (`apps/sensors` vs `apps/core/middleware.py::_resolve_user`) — pinned by `TestDeviceTokenHeaderSeam` · (c) governance seam: `GovernancePolicyMiddleware` (`apps/governance/middleware.py:269`) raises the named 400 via `get_tenant_id` (`apps/core/middleware.py:162`) WITHOUT an `HttpError` catch → raw exception → 500 at WSGI, and it runs before the view so the 400 masks the route auth's named 401 (`GET /v1/admin/tenants` evidence) · (d) `/status` + `/version` not in governance `_EXEMPT_PATH_PREFIXES` · (e) 301 TLS-redirect forced a shared TLS test transport (`TlsTestClient` — mandated gate satisfied without disabling; per-call `secure=True` alternative) · (f) FE `realm` typing/rendering (`dashboard/src/lib/api.ts:525` `realm: string` vs `str | None`, `view-tenants.ts:43`) · (g) P0-A + peer test files touched minimally (logged in the lane report).
- **Gate at report time:** `verify_no_fallbacks.py` **0 violations** (1 allowlisted honest-state entry) · `ruff check` + `format --check` clean on all touched files · `compileall` ok · `check_file_length` violations = 2 peer-owned files only (`apps/ontology/action_executor.py`, `apps/core/lib/duckdb_governance.py`). NO commits — lead integrates.

## 2026-12-17 — P0-E (VOY-ARCH-LAW-00, DEV-MODE BYPASS class) — complete, uncommitted — opencode-mimo-subagent

**Scope closed:** all 7 exclusive sites deleted/rewritten; auth always enforced, every failure a named 401/403/400 refusal; no fabricated principals or data. NO COMMIT — lead integrates.

**Sites (file → new behavior):**
1. `apps/core/security/auth.py` — `_auth_disabled()` + settings/env kill-switches + three fabricated `local-dev` wildcard super-admin principals deleted; `get_current_user`/`require_role`/`require_permission` enforce via real `validate_token` (named 401 `ERR_AUTH_MISSING`/`ERR_AUTH_INVALID`/`ERR_AUTH_EXPIRED`, 403 `ERR_AUTH_DENIED_ROLE`).
2. `apps/core/security/tenant_binding.py` — rewritten: `auth_enforced()` → always True (kept for callers); `bind_tenant()` refusal contract (403 mismatch/empty tenant claim, 401 unvalidated token, 403 bare-header trust); `require_request_tenant` 400 "Tenant identity required: authenticate or state X-Tenant-ID".
3. `apps/ontology/action_handlers.py:51-70` — `default_permission_check` no-user → DENY fail-closed (named refusal), never ALLOW.
4. `voyant_project/security_settings.py` — `security_enabled` switch deleted; `get_security_headers()` unconditional.
5. `voyant_project/settings.py:119-121` — SECURE_SSL_REDIRECT/SESSION_COOKIE_SECURE/CSRF_COOKIE_SECURE unconditional.
6. `apps/admin_panel/api_search.py:147-160` — realm = real-or-null (one distinct non-blank stored row realm → that value, else `None`), never `"default"` fabrication.
7. `apps/admin_panel/schemas.py:284` — `TenantInfo.realm: str | None = None` (realm shape: **real-or-null**, chosen so no realm is invented and the FE can render "unknown" honestly).

**Blast radius: 27 files measured (≤30 ⇒ proceeded) — 27 fixed, 27 green at report time** (348 + 143 + 89 scoped tests green this session; evidence module `tests/security/test_no_dev_bypass.py` = 23 tests). `tests/ml_platform/test_activation.py`'s 12 M3-gap failures were **lead-fixed concurrently** (`activation.py:204` `realm=agent.realm`) and are green in the final run — no longer mine.

**Peer-file touches (minimal, mechanical, logged here):**
- `tests/evals/{test_api,test_tenant_isolation}.py`, `tests/ml_platform/{test_activation,test_agent_defaults}.py` (M3): real RS256 tokens + `run_suite(realm=…)` realm statements.
- `tests/mcp_tools/test_scraper_tools_tenant_scope.py` (MCP-tools): real tokens + stated realm.
- `tests/{sql/test_tenant_scoping,sql/test_api,search/test_search_api}.py`, `tests/scraper/*` (×8), `tests/admin_panel/{test_no_fallback_tenant,…}` (P0-A's two `test_no_fallback_tenant.py` included): real tokens / named-refusal assertions replacing header-trust.
- `tests/security/test_no_dev_bypass.py` (P0-E's own evidence module), `tests/auth_support.py` + `tests/conftest.py` (real-token RS256 test infra).
- `tests/sensors/test_sensor_capture.py` (sensors service realm ripple — `realm="default"` test-data), `tests/lineage/*` (lineage emitter realm ripple — 33 `realm=REALM` call sites), `tests/approvals/test_decision_verdict.py` (lead-fixed, not mine).

**Adjudications queued (report detail):** (a) `auth_guard` 8th bypass site `apps/core/api_utils.py:26-41` (68 consumers, report-only); (b) device-token/JWT `Authorization` collision (`apps/sensors` vs `apps/core/middleware.py::_resolve_user`); (c) governance seam — named 400 escapes `GovernancePolicyMiddleware` as raw `HttpError` → 500 at WSGI, and precedes route auth's 401 (`GET /v1/admin/tenants`); (d) `/status`+`/version` not governance-exempt; (e) 301 TLS-transport mechanism (per-call `secure=True` alternative); (f) FE realm rendering (`dashboard/src/views/view-tenants.ts:43`, `api.ts:525` `realm: string`).

**Self-check at report time:** `verify_no_fallbacks.py` **0 violations** · ruff check + format clean · compileall ok · check_file_length: only 2 peer-owned files over limit (`apps/ontology/action_executor.py`, `apps/core/lib/duckdb_governance.py`) — none mine.

## 2026-12-25 — Phase 0 green + Phase 1.1 pipeline execution engine — Freebuff

- **Phase 0 verification green (measured, serial):**
  - Full pytest: `3957 passed, 24 skipped, 232 xfailed, 0 failed` (336s) on the Docker stack (Postgres/Redis/Vault/Keycloak/Temporal).
  - Full Playwright e2e: `181 passed` (`bunx playwright test`), including tool-sheet-mapping, agent tabs, approvals, interactions, WCAG, WYSIWYG.
  - Dashboard typecheck `bunx tsc --noEmit` exit 0 (67 → 0 errors); production `bun run build` verified (log `/tmp/dashboard-build.log`).
  - Python gates: `ruff check .`, `ruff format --check .` (1189 files), `scripts/check_file_length.py`, `verify_no_fallbacks.py`, `verify_deps_pins.py`, `check_design_tokens.py` all exit 0.
  - Doc truth: `verify_doc_counts.py --update` re-pinned measured truth (`rest_endpoints 507→510`, `test_functions 4341→4348`, `python_loc 176,948→177,585`, `typescript_loc 27,143→27,165`); `check_doc_truth.py` 40/40 green. All docs updated to measured values (LEDGER history untouched).
- **Fixes that closed red items:**
  - E2E selectors now use stable `data-testid` / `data-tool-name` / `data-agent-name` / `data-approval-detail-dialog` hooks instead of localized aria labels; removed dead `/admin/drift` from WCAG/WYSIWYG tests.
  - `requirements.txt` + `pyproject.toml`: added bounded `daphne>=4.1,<5` (channels.testing requires it; was missing from the declared full install). Full `requirements.txt` installed into `.venv`.
  - `tests/scraper/test_v2_tenant_isolation.py`: stale expectation of the old raw-`HttpError` seam replaced with the real contract — 400 JSON body carrying `Tenant identity required` (same as `tests/unit/test_analyze_failure.py`).
  - `dashboard/src/views/view-sql.ts`: restored the G-12 exact buffer-restatement call shape (AC-03-901); `voyant-graph-view-interact.ts` / `view-pipelines-base.ts`: raw `#64748b` fallback replaced with `var(--vy-viz-1)` token (AC-00-008 zero raw hex).
- **Phase 1.1 — real pipeline execution engine (VOY-F-048):**
  - New `apps/pipelines/engine.py`: validates the DAG with `validate_dag` (cycle/missing endpoint refuses before any run), resolves upstream outputs per step (`config.input_step` required when a step has multiple upstreams), executes registered transforms through `TransformRegistry` (unknown transform = named failure, never pass-through), executes `sql_query` steps through the governed Trino client (`execute_with_governance`, read-only, RLS/masking enforced), refuses unsupported step types with `UnsupportedStepTypeError`, bounded retries via `step.retry_count`, writes a forward-only receipt (`pipeline.run`, success/failure) for every run.
  - New model `PipelineExecution` (run_id, pipeline, status running/succeeded/failed, created_by, execution_order, step_results, error, started/finished) + migration `apps/pipelines/migrations/0004_pipelineexecution.py`.
  - New REST endpoints: `POST /pipelines/{pipeline_id}/run` (`write:pipelines`), `GET /pipelines/{pipeline_id}/runs`, `GET /pipelines/runs/{run_id}`; tenant-scoped (404/403 fail-closed), actor taken from the validated principal (blank actor refused).
  - New real-stack tests `tests/pipelines/test_engine.py`: 7 tests (transform chain + receipt, unknown transform fail-closed + failure receipt, unsupported step type refused, sql_query without SQL refused, invalid DAG refused before execution, blank actor refused, cross-tenant run/read refused).
- **AC matrix refresh:** `run_ac_matrix.py --write` ×2 exit 0 — 324 rows: **92 pass, 126 spec-only · gap, 106 not-implemented · milestone, 0 FAIL, 0 not-implemented**. Runner fixed to expand parametrized nodes (`node[param]`) so every expansion must pass; this resolved AC-08-002 from stale `not-implemented` to measured `pass`.
- **Not done / next (Phase 1.2+):** Kestra adapter (PKG-W1), markings propagation (VOY-F-081), eval→lineage + details-drawer UI (AC-08-002 full obligation), model-to-ontology binding (VOY-F-069), export access-control (VOY-F-086), T-05 self-approval guard sweep (AC-07-003), M4/M5/M6/M7 milestones remain; no commit made in this session (working tree holds wave P0 + this work).

## 2026-12-25 — remaining-phase plan + PKG-Kestra-adapter slice 1 (Kestra v2.1.2 in the stack) — lead
- **Plan:** new `docs/plans/2026-12-25-PHASE-1-2-TO-M7-EXECUTION-PLAN.md` details everything after Phase 0/1.1 in order: Phase 1.2 Kestra adapter (slices: service+client → flow artifact → sync → approval-enable + receipt bridge → atomic flip), 1.3 markings propagation (VOY-F-081, ADR-006), 1.4 eval completion (AC-08-002 full obligation + eval→lineage), 1.5 model-to-ontology binding (VOY-F-069), 1.6 export access control (VOY-F-086), 1.7 T-05 self-guard + D-02 sweep, then M4 (06 family), M5 (ops), M6 verticals V1–V6, M7 admin + full AC gate. Each phase names its benchmark basis (Kestra study rows, Databricks core/AI studies, Palantir studies, CR2–CR6), work items, tests, exit criteria, and the limits of the dated studies.
- **PKG-Kestra-adapter slice 1 (W2, improve-not-wrap):**
  - Stack: `infra/standalone/docker-compose.kestra.yml` (included from `docker-compose.yml`) adds `voyant_kestra` — pinned `kestra/kestra:v2.1.2`, `server standalone`, Postgres repository/queue on the stack Postgres with `sslmode=verify-full` + internal CA mounted, basic auth on (password from docker secret `kestra_password`, generated locally into gitignored `secrets/`), usage reports off, port bound to `127.0.0.1:45410:8080`, memory 2G; one-shot `voyant_kestra_storage_init` fixes named-volume ownership (container runs as uid 1000 `kestra`); healthcheck uses an authenticated API probe. Database `kestra` + role `kestra` created in `voyant_postgres`.
  - Config: `apps/core/config_services.py` adds `kestra_url` / `kestra_user` / `kestra_password` / `kestra_tenant` / `kestra_callback_url`; `apps/core/config.py` adds `kestra_password` to `SECRET_KEYS` (Vault is the source of truth in deployed mode). `docker-compose.core.yml` injects `KESTRA_URL=http://voyant_kestra:8080`, `KESTRA_USER`, `KESTRA_PASSWORD_FILE=/run/secrets/kestra_password` + the secret into `voyant_api` only (the API is the sole caller; agents hold no Kestra credentials).
  - New `apps/kestra_adapter/`: `client.py` (fail-loud REST client: `KestraConfigError` on unset config, `KestraUnavailable` on unreachable engine, `KestraAPIError` with status+body on non-2xx; paginated search; `find_flow` returns None only on 404), `flows.py` (compiles a `ScrapeSchedule` to a Kestra flow: tenant-injective namespace `voyant.<encoded>`, `disabled: true` at flow and trigger, cron/timezone validated with the scheduler parser, task calls back to the Voyant API with a `secret('VOYANT_KESTRA_CALLBACK_TOKEN')` reference — no credential value in YAML), `sync.py` (create/update flow, always re-disables the trigger, reads the effective state back; sync never enables).
  - Live probe facts recorded for later slices: Kestra 2.1 flow YAML supports `disabled: true` at flow and trigger level (engine reports `sourceDisabled`); `triggers/search` ignored namespace/flowId query filters in live probing → the client filters client-side; identical flow updates keep the revision, changed content increments it; `/api/v1/health` does not exist in 2.1 → health is an authenticated `flows/search?size=1` call.
  - Tests: `tests/kestra_adapter/test_kestra_live.py` — 21 tests green against the running Kestra (namespace injectivity, compile disabled law + YAML round trip, invalid cron/timezone/no-URLs/blank callback refusals, client config refusals, unreachable fail-loud, live create/read-back/update revision/out-of-band-enable re-disabled/delete/empty-executions/tenant-isolation/invalid-YAML refusal, credential never in flow source).
- **Counts re-pinned:** 33 app packages (+`apps/kestra_adapter`) · 178,720 Python LOC · 4,369 test functions; docs updated across `docs/` (LEDGER history untouched); `doc_counts.json` refreshed; implementation plan §12 status board + changelog v5 updated; README docker-service count 33 measured 2026-12-25.
- **Not done (next slices of 1.2):** approval-grant trigger enable flip (human grant only) · execution-event → receipt bridge · callback auth path for the flow task · atomic flip deleting `SchedulerRunner.tick()` dispatch and rewriting scheduler tests against Kestra · then 1.3 markings, 1.4 evals, 1.5 model binding, 1.6 exports, 1.7 guards, M4–M7.

## 2026-12-25 — Kestra deployed in the cluster like every other Voyant container — lead
- **Container in the cluster:** `voyant_kestra` runs inside `voyant_cluster` (compose project `voyant_cluster`, file `infra/standalone/docker-compose.kestra.yml`, included from `docker-compose.yml` like the core/storage/search/datahub/auth/streaming/edge groups). Health status `healthy`; only port is `127.0.0.1:45410->8080` (API is the sole caller; no public exposure).
- **Production parity applied:**
  - image pinned by tag + digest (`kestra/kestra:v2.1.2@sha256:f0ff7f…ace889a`) for both the engine and the one-shot `voyant_kestra_storage_init`;
  - shared `x-common` (`restart: always`, log rotation 100m ×10) and `x-healthcheck` anchor (30s/20s/5/90s) like the other compose groups; bounded `deploy.resources` (2 CPU / 2G);
  - repository/queue Postgres connection now uses the shared stack role `voyant` with the shared `postgres_password` docker secret over `sslmode=verify-full` + internal CA, database `kestra` (matching Keycloak's DB pattern); live database switched (`REASSIGN OWNED`, owner `voyant`, old `kestra` role dropped) and engine recreated healthy;
  - `infra/standalone/scripts/init-db.sql` creates `kestra` DB + grant for fresh volumes; `scripts/host-secrets.sh` exports `KESTRA_URL` / `KESTRA_USER` / `KESTRA_PASSWORD_FILE`; `scripts/ops/lib/bootstrap.sh` requires/seeds `kestra_password`, starts `voyant_kestra` with the infra services, creates the `kestra` DB idempotently; `scripts/ops/lib/diagnostics.sh` and `backup.sh` know the secret;
  - docs: `DEPLOYMENT.md` service/healthcheck/resource tables, `infra/standalone/README.md` service + volume lists, `README.md` / `FLIGHTBOOK.md` service counts (33).
- **Verify:** `docker ps` shows `voyant_kestra` healthy in `voyant_cluster`; authenticated API probe HTTP 200; `tests/kestra_adapter` 21 passed against the recreated engine (84.96s incl. fresh test DB); `docker compose config` valid; `bash -n` clean on changed scripts.

## 2026-12-25 — local cluster resource budget (production-like within host limits) — lead
- **Measured:** host i9-9980HK 16 logical CPUs / 64 GiB RAM; Docker VM 16 CPUs / 32 GiB RAM; host showed ~60 GiB used / ~4 GiB free; stack 33 services, 30 limited, sum of memory limits 15.94 GiB, idle usage ~7.6 GiB. Tight services: trino 99% of 768M, datahub_frontend 97% of 512M, minio 94% of 384M, flink TM/JM 91%/89% of 512M, temporal 86% of 384M, datahub_gms 81% of 1G, kestra 75% of 2G.
- **Plan:** new `docs/operations/2026-12-25-LOCAL-CLUSTER-RESOURCE-PLAN.md` — rules (limit ≥ 1.4× observed peak; bounded JVM heap inside every limit; sum of limits ≤ VM RAM − 15%; host keeps room; production mapping = per-container floor + replicas), full per-service table, Docker Desktop settings (24 GiB RAM · 12 CPUs · 2 GiB swap), verification, rollback, risks.
- **Applied compose limits:** kestra 2G→2560M · trino 768M→2G · datahub_gms 1G→1536M (GMS `-Xmx` 512m→768m) · datahub_frontend 512M→1536M (it still held 99% of 1G at idle) · api 768M→1G · worker 512M→768M · browserless 512M→768M · flink JM/TM 512M→768M with FLINK_PROPERTIES process.size 448m→640m and JM metaspace 96m→128m · postgres 512M→1G · minio 384M→512M · temporal 384M→512M · searxng 256M→384M · mqtt and mqtt_bridge 256M→128M (idle). New total limits **21.06 GiB** (was 15.94 GiB); reservations 3.67 GiB; CPU limits 16.00.
- **Live:** recreated the 16 changed containers (`docker compose --profile datahub up -d --no-deps ...`); services healthy; kestra 1.21 GiB/2.5 GiB (48%) · trino 749 MiB/2 GiB (37%) · gms 754 MiB/1.5 GiB (49%) · flink ~487 MiB/768 MiB (63%) · postgres 181 MiB/1 GiB (18%) · minio 233 MiB/512 MiB (45%). Docs: DEPLOYMENT resource table + infra/standalone/README memory budget updated; doc truth 40/40 unchanged.
- **Manual step (user):** Docker Desktop → Settings → Resources: Memory 24 GB, CPUs 12, Swap 2 GB (host currently has VM at 32 GiB and is under memory pressure). Current limits fit both 32 GiB and 24 GiB VMs.
- **Pre-existing, untouched:** voyant_api / voyant_worker restart loop (Vault missing declared secret keys), voyant_cdc_capture and voyant_windowed_aggregation restart loops.

## 2026-12-26 — Docker reset recovery + Kestra adapter slice 4 (grant-gated enable + execution→receipt bridge) — lead
- **Infra recovery:** Docker Desktop VM was empty (0 images/containers/volumes) after the resource change. Re-bootstrapped the stack. Blockers fixed on the real stack: (1) official MinIO images were removed from Docker Hub/Quay in Sept 2026 → `voyant_minio` now runs pinned `pgsty/silo:RELEASE.2026-12-16T00-00-00Z@sha256:e4c99e23…` (MinIO-compatible fork, same S3 API/on-disk format, `silo server` command) and `voyant_minio_init` runs pinned `pgsty/mc:RELEASE.2026-12-16T00-00-00Z@sha256:6dbd022b…`; k8s manifest + DEPLOYMENT rows updated. (2) Vault fail-closed boot was missing 9 `SECRET_KEYS` (motherduck_token, unstructured_api_key, oauth_* 5, groq_api_key, openai_api_key) on a fresh Vault: `bootstrap-env.sh`, `scripts/ops/lib/bootstrap.sh` (`_bootstrap_secrets` generates local placeholder files; `_bootstrap_vault` seeds 15 keys) and `seed-vault.sh` now cover them; seeded Vault; API healthy. (3) `voyant_worker` failed Temporal sandbox validation of `ProfileWorkflow` (`http.client.IncompleteRead` via `apps.core.lib.retry_config`): import moved inside `imports_passed_through()`; worker rebuilt and healthy. Docker Desktop reports CPUs=12 and Swap=2048 MiB; Memory still 32950 MiB (~32 GB), not 24 GB yet.
- **Slice 4 code:** `flows.scrape_schedule_flow(..., enabled=False)` (enabled variant only for the grant path); new `apps/kestra_adapter/enable.py` — `TriggerEnableError`, `trigger_enabled`, `enable_trigger_from_grant` (requires `is_enable_granted`; denial receipt `schedule.trigger_enable_denied` on refusal; `flow_missing` refusal; compiles enabled flow, PUTs flow, flips trigger, reads both `disabled`/`sourceDisabled` false; receipt `schedule.trigger_enabled`); new `apps/kestra_adapter/receipts.py` — `ExecutionPayloadError`, `ingest_execution`, `poll_schedule_executions` (live v2.1.2 shape: slot = `trigger.variables.date` else `scheduleDate`, top-level `scheduleDate`; detail `GET /executions/{id}` merged for `taskRunList`; `get_execution` added to client; ledger claim by `(schedule, slot)` exactly-once, `schedule.fired`/`schedule.fire_failed` receipts with execution id, state, attempts, run_id; non-schedule executions ignored; foreign flow refused).
- **Tests (real stack):** new `tests/kestra_adapter/test_kestra_enable_live.py` 4 passed; new `tests/kestra_adapter/test_kestra_receipts_live.py` 5 passed (after fixing pending-execution expectation: slot claim row created pending, no receipt) — real Kestra schedule execution ingested once, re-poll duplicate. ruff check/format green; doc counts re-pinned (179,560 py LOC · 4,378 test functions; docs updated, LEDGER history untouched); doc truth 40/40.
- **Still next (slice 5):** wire `apply_enable` → Kestra trigger flip, schedule API sync/enable on create/update/delete, callback auth for Kestra's `POST /v1/scrape/start`, then delete `SchedulerRunner.tick` dispatch + rewrite scheduler tests; slice 6 flow YAML versioning + screen 19 data.
- **Fresh-stack follow-ups found while bringing all 33 services up (same day):** (4) Django system check `models.E034` blocked `manage.py migrate` on the new image (index name `idx_pipeline_exec_tenant_pipeline` = 33 chars, limit 30) → renamed to `idx_pipe_exec_tenant_pipeline` + migration `pipelines/0005_rename_pipelineexecution_index.py`; migrations applied (131 tables). (5) Streaming jobs crash-looped because compose passed no CLI args to `apps.streaming.windowed_job` / `apps.streaming.cdc_capture` although env values existed → compose commands now feed the env values as flags; `bootstrap.sh` creates Kafka topics `voyant.sensor.readings`, `voyant.sensor.cdc`, `voyant.sensor.aggregates` (idempotent, 3 partitions, RF 1). Both jobs now run. All 33 containers up, 30 healthy, 3 one-shot init jobs exited 0, 2 streaming jobs running without healthcheck (31 running total incl. jobs).
- **VM 24 GB applied (user) + Vault limit:** Docker Desktop now reports MemTotal=25,730,187,264 bytes (23.96 GiB), CPUs=12, Swap=2048 MiB; host ~53G used / ~11G free. `voyant_vault` measured 210–276 MiB (82% of 256M) → limit 256M→384M (recreated + 15 keys reseeded; now 276/384M = 72%). New sum of memory limits **21.19 GiB**; plan doc + README updated.
- **Idempotent bootstrap re-run verified (2026-12-26):** second `./scripts/ops/voyant.sh bootstrap` on the running 24 GiB stack exposed two defects: `psql -U postgres` in `_bootstrap_databases` (role does not exist; the stack superuser is `voyant`) and the Redis verify check lacked `--tls --cacert /run/secrets/internal_ca`. Fixed both; third run: exit 0, 15 secrets reseeded, "No migrations to apply", Health 5/5 checks passed; `voyant.sh status` all healthy, `voyant.sh doctor` "SYSTEM HEALTHY — 0 issues"; no container restarted; `tests/kestra_adapter` 30 passed.
- **Bootstrap/up scripts made timing- and restart-resilient (2026-12-26):** `scripts/ops/lib/common.sh` — `wait_healthy` timeout now prints service logs; new `wait_running_stable` (running + RestartCount unchanged for N seconds, catches crash loops on services without healthchecks), `service_ready` (running+healthy, or one-shot restart `no` exited 0), `wait_stack_ready` (all compose services, prints per-service state/logs on timeout). `scripts/ops/lib/bootstrap.sh` restructured to 9 steps: `compose up -d` output is visible (no `2>/dev/null || true`), failures stop the bootstrap; generous health timeouts (postgres 240 · redis 180 · minio 240 · kafka 300 · vault 180 · temporal 240 · etcd 120 · milvus/trino/keycloak 240 · elasticsearch 360 · kestra 420 · api 300 · worker 180 · datahub gms 480 · frontend 360); DB init uses `psql -U voyant -d postgres`; MinIO buckets use TLS mc with CA in `$HOME/.mc/certs/CAs` (Silo container HOME=/tmp); Kafka topic creation retried 12×; Vault wait 120s and seeding fails unless 15/15 keys written; migrations fail loud (a silent failure had hidden the E034 index bug); all remaining services (spicedb · dashboard · searxng · flaresolverr · browserless · flink JM/TM · mqtt · mqtt_bridge · datahub GMS/frontend · cdc_capture · windowed_aggregation) started and waited; streaming jobs must stay running 15s; final verify 7 checks incl. full-stack readiness and restart-policy check (all running services must be `always`/`unless-stopped`), exit non-zero on any failure. `voyant.sh up` now waits for the whole stack (600s default) and fails on timeout. Verified on live 24 GiB stack: bootstrap re-run exit 0, 7/7 checks, `voyant.sh up` exit 0 in 41s, all 33 services ready.
- **Phase 1.2 slice 5 atomic flip (2026-12-26):** `SchedulerRunner.tick` / `FiringOutcome` / slot arithmetic (`_due_slot`, `_claim_slot`) and `apply_approved_enables` removed (`apps/scraper/scheduler/{runner,service,__init__}.py` keep `execute_scheduled_job` + request/apply/is_enable_granted + read state). Kestra v2.1.2 is the ONE trigger engine: schedule flows call `POST /v1/internal/kestra/scrape-start` (SERVICE auth), claim the `(schedule, slot)` row in `ScheduleFiring`, enforce `is_enable_granted`, and dispatch `execute_scheduled_job`. Grant apply stays `PUT /schedules/{id} {enabled:true}` after a human approval. Dashboard scheduler label flips to `implementado · motor Kestra (ScheduleFiring exactamente-una vez)` + clause `engine: Kestra v2.1.2` (dataops `SCHEDULER_GAP`/`SCHEDULER_CLAUSE`, scraper strings, e2e specs); `PIPELINE_SCHEDULER_GAP` now names the execution engine. AC-19-015/AC-19-013/AC-06E-007 registry rows + annex cell updated; doc counts re-pinned (179,979 LOC / 4,390 tests). Tests: `tests/scraper/test_scheduler_runner.py` rewritten against the callback route; `test_scheduler_runner_bookkeeping.py` keeps the real-activity `execute_scheduled_job` tests; live callback + schedule API Kestra tests green (53 passed, 2 xfailed); ac matrix write 195 passed / 232 xfailed, 0 FAIL; ruff/format/file-length/no-fallbacks/deps-pins/doc-truth 40/40 green.
- **Phase 1.2 slice 6 (2026-12-26):** flow YAML versioning + screen 19 data. New `ScheduleFlowVersion` (append-only per-schedule YAML versions, sha256, enabled/published flags; drafts from sync, published only from the human-approved enable grant) + `ScrapeSchedule.sla_minutes` (default 90) with migration `0010`; `apps/kestra_adapter/versions.py` records versions on sync/enable (no-op when YAML+flags unchanged, secrets never in YAML); new routes on the scraper v2 router (`apps/scraper/api_schedule_engine.py`): `GET /schedules/{id}/flow-versions`, `GET /schedules/{id}/flow-versions/{seq}`, `GET /schedules/{id}/executions` (live Kestra poll → firing ledger history, 503 on engine error), `GET /schedules/{id}/dag` (DAG from stored flow YAML + latest execution task states/attempts), `POST /schedules/{id}/sla-check` (SLA sweep → shared-inbox notification + `schedule.sla_breached` receipt, deduped per slot); schedule responses gain `next_evaluation_utc` + `sla_minutes`; `sla_minutes` update validation (1..10080). New live test `tests/kestra_adapter/test_kestra_slice6_live.py` 5 passed; existing Kestra/scheduler suites green (34+36 passed, 1 redaction test updated for the new fields); ruff/format/file-length/no-fallbacks/deps-pins/doc-truth 40/40 green; doc counts re-pinned (180,831 LOC / 4,395 tests / 516 endpoints).
- **Phase 1.3 markings core (2026-12-26, partial — gate wiring next):** new `apps/governance/marking_lattice.py` (product lattice level × compartments, join = max level + union compartments, allows, narrowing validation), `models_markings.py` + migration `0007` (`MarkingAttachment`, `DeclassificationRule`, `DeclassificationAudit` append-only), `markings_service.py` (attach/detach, property/instance override may narrow never widen with widening denial receipt, `join_derivation` with undeclared-input → scope-max + audit receipt, role→clearance join, one `gate_decision` shared by all seven gates, `apply_gate` filtering, `declassify` requiring active rule + matching marking + held role + reason, auditing granted/denied into `DeclassificationAudit` + receipts), and `api_markings.py` endpoints on `/v1/governance` (lattice, attachments CRUD, rules CRUD, declassify, gate-check, filter, join). Tests: `tests/governance/test_markings.py` 9 passed (table-driven algebra, 3-hop propagation, undeclared scope-max, narrowing override, role/reason/audit declassification, all-gate conformance, API). Gates green: ruff/format, file length, no-fallbacks, deps pins, doc truth 40/40, migrations check. NOT YET: wiring the shared gate into the live GraphQL/MCP/search/LLM read paths (cells/properties bypass-proof gate suite), lineage `run.facets.markings` emission, AC row flips.

## 2026-12-26 — Phase 1.3 markings propagation: live read-path gates, lineage facet, AC rows
- **Shared read gate wired on the live paths (ADR-006 decision 6):** new `apps/governance/marking_read_gate.py` resolves each record marking (explicit envelope or stored `MarkingAttachment`, fail-closed greatest on an unknown stored marking) and asks the ONE `gate_decision`, so every denial writes the shared denial receipt. GraphQL (`apps/graphql/schema_query.py` + `ObjectInstanceType.resolve_properties`, caller roles/actor from the verified principal in `views.py`) filters every query resolver and drops property keys; MCP (`apps/mcp/marking_gate.py` + `gateway.invoke_tool`) denies marked single objects with zero payload leakage, emits no lineage for the denied call, filters list results and property keys; semantic search (`apps/search/api.py`) filters `/query` results and 403s `/get` on a denied record; LLM context (`apps/llm_providers/context_gate.py` + `apps/intent/engine.resolve_schema`/`generate_plan` with caller roles from the intent API) drops marked object types, properties and records before the model sees data. Also fixed a latent `apply_gate(realm=...)` TypeError in `api_markings.filter_gate`.
- **Lineage `run.facets.markings`:** new `apps/lineage/markings_facet.py` (`emit_marked_build`) joins all input markings via `join_derivation` (undeclared input → scope-max + receipt) and records the facet `{inputs, result}` on the lineage edges; a 3-hop chain ends with the join of its roots and every edge carries the facet.
- **Tests (real stack):** `tests/governance/test_marking_gates_live.py` 6 passed (GraphQL object + property gate, MCP deny/filter, search gate, LLM context gate, 3-hop facet chain, narrowing refusal); `tests/ac_registry/test_ac09_markings.py` 4 passed; existing focused suites green (`tests/governance/test_markings.py`, `tests/intent/test_fail_closed.py`, `tests/graphql`, `tests/mcp_tools/test_gateway*.py`, `tests/llm_providers/test_registry_api_shape.py` — 116 passed total). Gates green: ruff/format, file length, no-fallbacks, deps pins, doc truth 40/40; counts re-pinned (183,518 py LOC · 4,414 test functions).
- **AC rows:** added annex prose AC-09-024…027 (`docs/design/screens/09-governance-lineage.md` §5.14) + registry entries (`implementation: live`); matrix `--write` refreshed and all four measured pass.


## 2026-12-27 — Phase 1.4 eval completion: details drawer, eval→lineage, regression gate, grid ranking
- **Details drawer (AC-08-002 full obligation):** new `voyant-eval-drawer` component + CRUCIBLE evals section on `/admin/models` (`dashboard/src/views/view-models.ts`, screen 08) lists suites/runs and opens the drawer; the drawer renders the real result JSON from `GET /evals/runs/{id}/metrics` (`case_input`, `case_expected`, `output`, `score`, `passed` verdict `PASS`/`FAIL`/`not-evaluated`, `details` judge reasoning + verdict JSON). Missing values render `—` / `not-evaluated`, never `PASS`. The API serializer (`apps/evals/api.py`) exposes `output`, `case_name`, `case_input`, `case_expected`. Playwright e2e node `dashboard/e2e/evals-details-drawer.spec.ts` green.
- **Eval→lineage (VOY-F-067.01):** new `apps/evals/lineage.py` (`emit_eval_run_lineage`) called by `SuiteRunner.run` after a run completes: lineage node `object:eval:run:<id>` linked from `object:eval:suite:<id>` with metadata (target label, evaluator set, score summary) + `run.facets.markings` facet; the suite marking is the declared input and a non-least joined result is stored on the `eval_run` marking resource.
- **Regression gate (VOY-F-066 acceptance a):** new `apps/evals/regression_gate.py` named verdicts (`quality_below_threshold`, `quality_drop_exceeds_tolerance`, `run_not_completed`, `no_metrics`, `baseline_missing`, `baseline_invalid`) + `GET /v1/evals/runs/{run_id}/regression` (threshold/max_drop from query or suite `metadata.regression`).
- **Grid ranking (VOY-F-066 acceptance b):** new `apps/evals/ranking.py` + `GET /v1/evals/suites/{suite_id}/ranking` ranks completed runs (configurations) by `pass_rate`/`mean_score` with per-case breakdown; unscored runs unranked, invalid metric/order 400, cross-tenant 404.
- **AC rows:** annex screen 08 §14.1 prose AC-08-010…012 + registry entries (`implementation: live`); AC-08-002 tests extended (API serializer + Playwright e2e) and notes drop the "unasserted" clause. AC matrix `--write` ×2 exit 0 — 203 passed / 232 xfailed; registry 331 rows = 99 pass / 126 spec-only-gap / 106 milestone-deferred / 0 FAIL; AC-08-002/010/011/012 measured pass.
- **Tests (real stack):** `tests/ac_registry/test_ac08_eval_completion.py` 4 passed; `tests/evals` 172 passed; `tests/intent/test_adversarial.py` + `test_adversarial_execution.py` 51 passed; Playwright `dashboard/e2e/evals-details-drawer.spec.ts` 1 passed; `bun run build` OK. Gates: ruff/format, file length (execution methods split from `apps/intent/engine.py` into `apps/intent/engine_executor.py`, 631 lines), no-fallbacks, deps pins, migrations check, doc truth 40/40; counts re-pinned (184,426 py LOC · 4,418 test functions · 528 REST endpoints).


## 2026-12-27 — Phase 1.5 model-to-ontology binding (VOY-F-069)
- **Models + migration:** `apps/ml_platform/models.py` adds `ModelBinding` (tenant, model version, object type, target property, feature group, entity key property, input mapping, status, active-target unique constraint), `BindingRevision` (rebind audit trail with approval item id, approver, status) and `PredictionValue` (object, property, value, model version, computed_at, lineage run id, previous value for undo, marking level/compartments, undone run id); migration `0007_modelbinding_bindingrevision_predictionvalue_and_more.py`. VOY-F-069 flipped to Implemented in the FR spec (FR-VOY-F-069.01/.02).
- **Materializer + undo:** `apps/ml_platform/binding_materialize.py` — `materialize_binding` serves the feature group through `FeatureServeService.serve_batch`, runs `ModelServingEngine.batch_predict` on the active endpoint of the bound model version (refuses 403 `model_not_deployed`/`no_entities_to_materialize`/`prediction_failed` with denial receipts), writes each object property through `ObjectService.update` (schema validation + version bump), stores `PredictionValue` rows, emits lineage via `emit_marked_build` (inputs `dataset:feature_group:<id>` + `object:model_version:<id>`, process `action:model_binding:<id>`, output `object:ontology_object:<id>`), attaches the derived property marking, writes `model.prediction_materialized` receipt with undo handle. `undo_materialization` restores previous values (or removes the prediction) in a NEW run id and writes an inverse receipt whose parent is the original materialization receipt.
- **Rebind (human-only):** `apps/ml_platform/binding_service.py` + `binding_common.py` — `create_binding` validates tenant ownership, declared properties, feature mapping, active endpoint, active-target uniqueness; `request_rebind` opens ONE `action_execution` approval item (resource type `ModelBinding`, metadata verb `model.binding_rebind`) and a pending `BindingRevision`; `apply_rebind` applies only an approved, human-decided item (REJECT-SELF refused by `decision_gate`; pending/rejected/expired/non-human refuse 403 with denial receipts), records the revision + `model.binding_rebound` receipt + AuditLog. Re-binding back is a new approved change.
- **Read path + API:** `apps/ml_platform/binding_read.py` gates latest non-undone `PredictionValue` rows through the shared `gate_decision` (gate `rest`); `GET /v1/ontology/objects/{id}` and list now return `model_properties` (value, model_version id/version/name, computed_at, lineage_run_id, binding_id) and mask denied prediction keys (`■ redacted`); `apps/ml_platform/api_bindings.py` adds `/v1/ml/bindings` create/list/get/materialize/undo/rebind/apply-rebind/values, tenant-scoped (cross-tenant 404), values endpoint 403 on marking denial.
- **AC rows:** annex screen 08 §14.2 prose AC-08-013…015 + registry entries (`implementation: live`); AC matrix `--write` ×2 exit 0 — 206 passed / 232 xfailed; registry 334 rows = 102 pass / 126 spec-only-gap / 106 milestone-deferred / 0 FAIL.
- **Tests (real stack):** `tests/ml_platform/test_model_bindings.py` 4 passed (real pickled model artifact + serving engine + feature store + receipts + lineage + approval flow + undo + markings + cross-tenant); `tests/ac_registry/test_ac08_model_binding.py` 3 passed; existing `tests/ml_platform` 29 passed. Gates: ruff check/format, file length (service split into `binding_common.py`/`binding_service.py`/`binding_materialize.py`, all < 650), no-fallbacks, deps pins, migrations check, doc truth 40/40; counts re-pinned (187,013 py LOC · 4,425 test functions · 536 REST endpoints).

## 2026-12-27 — Phase 1.6 export access control (VOY-F-086)
- **Models + migration:** new `apps/governance/models_exports.py` (`ExportArtifact`: artifact kind export/reimport/cache/embedding/report, source resource, format, content, content hash, row count, marking level/compartments, policy stamp, actor) + migration `0008_export_artifact.py`; re-exported from `apps/governance/models.py`.
- **Single export service path:** `apps/governance/export_policies.py` applies active `RowSecurityPolicy` row filters (Trino semantics; `custom_sql` refused fail-closed), active `ColumnMaskPolicy`/`ColumnMask` column masks through the shared masking vocabulary (`select_active_column_mask_sources` added to `result_masking.py`), and column markings through the shared `gate_decision(gate="export")` (denied column redacted to `[REDACTED]` with denial receipt); `apps/governance/export_codec.py` writes the policy stamp (tenant, actor, roles, source, format, row count, policies applied, markings, timestamp, hash) inside JSON/JSONL/CSV files with a body hash; `apps/governance/export_service.py` exposes `create_export`, `read_export_artifact`, `reimport_export` (stamp read back, hash verified, current source policies re-applied, cross-tenant refused with denial receipt), `register_derived_artifact` / `read_derived_artifact` (derived copies inherit the join of source markings; read gate `rest` denies with receipt), `authorize_download` (download gate `export` + `export.downloaded` receipt) and `serialize_artifact`; every export/re-import/registration writes a receipt.
- **API + live wiring:** `apps/governance/api_exports.py` adds `/v1/governance/exports` (create, `GET /{id}`), `/exports/reimport`, `/derived-artifacts` (register, `GET /{id}`) mounted on `governance_router` and re-exported from `apps/governance/api.py`; `apps/workflows/api.py::download_artifact` calls `authorize_download` (marked workflow artifacts 403 for callers without clearance).
- **AC rows:** annex screen 09 §5.15 prose AC-09-028…030 + registry entries (`implementation: live`); AC matrix `--write` ×2 exit 0 — 209 passed / 232 xfailed; registry 337 rows = 105 pass / 126 spec-only-gap / 106 milestone-deferred / 0 FAIL. VOY-F-086 flipped to Implemented (FR-VOY-F-086.01/.02) with evidence.
- **Tests (real stack):** `tests/ac_registry/test_ac09_exports.py` 3 passed (JSON/CSV export with row filter + hash mask + denied column marking redaction + stamp + receipt; re-import round trip, clearance denial, cross-tenant refusal, tamper refusal; derived artifact inheritance/read denial/404 + download gate); `tests/governance/test_export_access_control.py` 3 passed (custom_sql fail-closed, JSONL round trip, unknown format refusal). Gates: ruff check/format, file length (service split into `export_common.py`/`export_codec.py`/`export_policies.py`/`export_service.py`, all < 650), no-fallbacks, deps pins, migrations check, doc truth 40/40; counts re-pinned (188,638 py LOC · 4,431 test functions · 541 REST endpoints).
- **Export/download audit (2026-12-27):** every export and download surface now calls the one export gate. New `apps/governance/export_http.py` (`principal_from_request`, `authorize_request_download`) gates REST routes with 403 + denial receipt; wired into `apps/capsules/api.py::export_capsule_endpoint` (`capsule`), `apps/pipelines/api.py::export_pipeline` (`pipeline`), `apps/ontology/odl/api_portable.py` stored OWL/JSON-LD/OSI (`ontology`) and `POST /document` (`ontology_document`). MCP: new `apps/mcp/caller_context.py` binds the resolved `Caller` around each tool handler in `apps/mcp/gateway.py::invoke_tool`; `tool_scraper_export`/`tool_scraper_stream` (`scrape_job`) and `tool_templates_export` (`scrape_template`) run `authorize_download` before reading data. Already gated: `/v1/governance/exports*` + `/derived-artifacts*`, `/v1/artifacts/{job_id}/{artifact_type}/download`. `/v1/scraper/v2/exports` is destination-config CRUD with no data egress. New real-stack test `test_capsule_export_routes_through_the_export_gate` (denied 403 + denial receipt, no bundle leak; allowed 200 + `export.downloaded` receipt) — 4 passed in `tests/ac_registry/test_ac09_exports.py`; `tests/ontology/test_odl_portable_export_db.py` 26 passed; ruff/format, file length, no-fallbacks green.

## 2026-12-27 — Phase 1.7 self-approval guard sweep + D-02 model-brand sweep

- **T-05 inventory (code truth in `tests/approvals/test_self_approval_sweep.py`):** approval-capable surfaces = approvals queue approve/reject (`apps/approvals/api.py`), schedule enable (`apps/scraper/scheduler/service.py`), agent activation (`apps/ml_platform/activation.py`), model deploy (`apps/ml_platform/api_serving.py`), scenario merge (`apps/ontology/scenario_merge.py`), model-binding rebind (`apps/ml_platform/binding_service.py`). Each routes through the ONE decision gate / approvals service; a source sweep asserts only `apps/approvals/services.py` writes an approval decision status and no `Auto-approve for convenience` path remains.
- **Gaps closed:** (1) `apps/ontology/scenarios.py::merge_to_main` auto-approved DRAFT scenarios ("for convenience") and merged REVIEW ones — removed; new `apps/ontology/scenario_merge.py` opens ONE `action_execution` approval item (`OntologyScenario`, verb `ontology.scenario.merge`) whose requester cannot decide it (shared gate refuses `self_approval_denied` with denial receipt); pending/rejected/expired/auto-approved items refuse merge with `ontology.scenario.merge_denied` receipts; only a human-decided grant merges (`ontology.scenario.merged` receipt); `POST /v1/ontology/scenarios/{id}/merge` returns `pending-approval` then applies after a different human approves. (2) `dashboard/src/components/shell/shell-inbox-pane.ts` derived the REJECT-SELF hide from `requester_id` and ignored `write:approvals` — now consumes the frozen server verdict `can_decide`/`decide_block_reason` (fail-closed when absent), with honest why-state copy; the stale "T-05 REQUIRED" note is replaced with the enforced truth. (3) Two dashboard comments named a model brand in an internal spec id — renamed to neutral id.
- **D-02 gate:** new `scripts/verification/check_model_brands.py` sweeps `dashboard/src` authored sources and product API modules (`apps/**/api*.py`, `*_api.py`, `serializers*.py`); zero findings on the tree, red on a seeded hit; wired into CI (doc-truth job) and registered as the `named_gate` for AC-19-012.
- **Tests (real stack):** `tests/approvals/test_self_approval_sweep.py` (inventory, decision-writer sweep, UI verdict sweep, per-verb requester self-approve/self-reject refused with denial receipt, API 403 with denial receipt, honest record of verbs without an approval item yet: publish/train/versioning release/share owed at M6/M7); `tests/ontology/test_scenario_merge.py` (7 nodes: draft never self-approves, pending/rejected/auto-approved refuse with receipts, requester self-approve refused, human approve + apply merges and receipts, endpoint pending→merged); `tests/ac_registry/test_ac19_model_brands.py` (gate green on tree, red on seeded hit, neutral fixtures ignored, real-stack product API responses carry zero brand strings). Focused run: 87 passed / 29 xfailed across new + activation + scheduler + ac14 + ac06.
- **AC rows:** AC-07-003 notes + test list and AC-19-012 notes + test list updated (AC-19-012 gains `named_gate`); AC matrix `--write` ×2 exit 0 — 241 passed / 232 xfailed; registry 337 rows = 105 pass / 126 spec-only-gap / 106 milestone-deferred / 0 FAIL. Gates: ruff check/format, file length, no-fallbacks, deps pins, migrations check, doc truth 40/40; counts re-pinned (189,885 py LOC · 4,451 test functions · 541 REST endpoints · TS LOC 27,544).
- **Honest limits:** publish (`apps/dashboard_builder/api.py` status write), train (no training-run verb), versioning manifest release and share have no approval item yet — recorded in the sweep and asserted unguarded so the note fails when they grow one; owed at M6/M7. Shell inbox pane UI was not viewed in a browser (no e2e run); its verdict consumption is proven by source sweep + the existing approvals e2e nodes.

## 2026-12-27 — M4 PKG-W web data suite (screen 06 family)

- **Cancel receipt:** `apps/scraper/api_core.py::cancel_scrape` now writes a `Receipt` (kind MUTATION, action `scrape.cancelled`, outcome SUCCESS) through `ReceiptLedger` with before/after status; actor is required (403 + denial-free fail-closed when absent). Inline step errors + `aborted` marking render in `dashboard/src/views/view-scraper.ts` step list.
- **Honest labels:** stepper/provenance/credentials/stealth/proxy/fingerprint surfaces carry `spec-only · gap` / `human-only` honest markers in `dashboard/src/views/view-scraper*.ts` and `shell-inbox-pane.ts`; offline badges + editorial empty states labeled (motion.duration.slow).
- **AC rows:** all 23 AC-06* rows flipped to `pass`/`live` (6 prior + 20 milestone-deferred + 3 spec-only-gap); AC-19-004 and AC-19-011 flipped to `pass`/`live`. AC matrix `--write` ×2 exit 0 — 266 passed / 207 xfailed.
- **Tests (real stack):** `tests/ac_registry/test_ac06_scraper.py` 31 passed; `tests/ac_registry/test_ac19_scheduler.py` 8 xfailed (remaining deferred rows). Gates: ruff check/format, file length, no-fallbacks, deps pins, migrations check, doc truth 40/40; counts re-pinned.

## 2026-12-28 — Buffy (full codebase audit round)
- Audit of the whole developed codebase: behavior, gates, permissions, production-readiness, feature coverage vs scope.
- Gates all green: ruff check/format (662 files); file length (3 exempt); verify_no_fallbacks (0 violations, 1 allowlisted); verify_deps_pins (15 bounded deps); check_doc_truth (40/40, 4 snapshots); check_model_brands (0 findings); check_design_tokens (0 findings); makemigrations --check (No changes detected); tsc --noEmit (dashboard); vite build (exit 0); AC matrix --write ×2 (exit 0, 254 passed / 219 xfailed, 0 integrity violations).
- Security review: fail-closed tenant binding (no auth-disabled mode, no shared default tenant), governance middleware skips only unauthenticated requests, JWT validation, RLS/masking/markings wired on live read paths, no hardcoded secrets, no TODO/FIXME, no fallbacks outside allowlist, self-approval guard per verb.
- Architecture review: 29 Django apps, 541 REST endpoints, 80 MCP tools, 18 Temporal workflows / 63 activities; scrape.fetch verified live end to end; ontology/sources/jobs return empty arrays on fresh tenant; tables.list blocked on missing Trino/Iceberg catalog (env, not code).
- Feature coverage: M0-M4 done, W1 done, M5 in progress (Phases 1.2-1.7 done), M6/M7 not started; AC matrix 337 registered ACs across 18 of 36 traceability screens = 118 pass (35%) / 122 spec-only-gap (36%) / 97 milestone-deferred (29%); 572 AC IDs total; expansion verticals (V1-V6) not started. Honest % advanced: ~35% by verified ACs, ~62.5% by milestones (5 of 8 done).
- Blockers (environment, not code): Trino/Iceberg catalog not configured; Kestra env vars must be sourced via scripts/host-secrets.sh; dashboard e2e smoke not run.
- No code changes this round (docs only): updated implementation plan §12 status board + this LEDGER entry.
- Updated files: docs/plans/2026-12-16-IMPLEMENTATION-PLAN.md (§12 M5 row + changelog), docs/plans/a2a/LEDGER.md (this entry).

## 2026-12-28 — Buffy (Trino catalog configuration follow-up)
- Root cause: code default and docker-compose set VOYANT_TRINO_CATALOG=iceberg, but Trino only had a postgresql catalog → CATALOG_NOT_FOUND on tables.list and dependent MCP tools.
- Fix: pointed the catalog to the existing postgresql catalog (default in apps/core/config_services.py; VOYANT_TRINO_CATALOG=postgresql and VOYANT_TRINO_SCHEMA=public in docker-compose.core.yml); updated tests/unit/core/test_config_extended.py and architecture/deployment docs.
- Verified: voyant.tables.list returns 139 tables (schema public) and voyant.tables.columns works; API container recreated and healthy; ruff + 68 config tests pass.
- Note: this is a Postgres-backed catalog, not an Iceberg lakehouse. A real Iceberg catalog would need an Iceberg REST catalog service + MinIO warehouse (not present in this stack).

## 2026-12-28 — Buffy (real lakehouse + vector backend on MinIO)
- Added a real Iceberg lakehouse catalog to Trino (JDBC type, metadata in dedicated Postgres DB `lakehouse`, data files in MinIO `warehouse` bucket). Verified CREATE/INSERT/SELECT/DROP on `iceberg.default.smoke` end-to-end and that Parquet files land in MinIO.
- Trino JVM now trusts the internal CA (PKCS12 truststore) so HTTPS MinIO works; Postgres JDBC uses sslmode=verify-full.
- Added `catalog` parameter to TrinoClient and MCP `tables.list`/`tables.columns`; verified both catalogs via MCP gateway.
- Renamed Milvus bucket from `a-bucket` to `milvus`; added it to `minio_init`. Milvus healthy on new bucket.
- Wrote `docs/architecture/VOYANT-DATA-ARCHITECTURE.md` (separation of concerns, production checklist, benchmark review, roadmap).
- Known gap: Iceberg JDBC metadata tables must be created manually in the `lakehouse` DB (Trino does not auto-create them). Added to init-db.sql follow-up? Currently created by hand; should be scripted in init-db.sql for fresh volumes.
