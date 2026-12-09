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
