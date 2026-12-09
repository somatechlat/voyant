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
