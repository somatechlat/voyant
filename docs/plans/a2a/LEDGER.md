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
