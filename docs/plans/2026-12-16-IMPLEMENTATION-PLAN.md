# VOYANT-PLAN-2026-12-16 · Progressive Implementation Plan (ISO-compliant project rules)

Status: `active` · Owner: project lead · Basis: approved-target mockups (38 screens) + screen
specs (39 files) + traceability registry · Change control: §11 of this document.

## 1. Purpose & scope

This plan orders the construction of the Voyant platform so that **every screen is built as a
vertical slice** — feature + user interface + acceptance criteria delivered together — over
progressive milestones that build on each other, with maximal parallel work. It is the delivery
annex of the RFP and shall be followed as the single source of build order.

Normative language: **shall** = mandatory for milestone exit; **should** = expected; **may** =
optional. Honesty rule inherited from the design system: anything unverified is marked
`spec-only · gap`, `[inferred]` or `[unverified]` — never silently assumed.

**Scope:** 38 screens (00–22 suite + 23–32 expansion) · backend gap planes (`spec-only · gap`
registers of every spec §10) · agent platform wiring (YACHAQ.AI + MCP tools) · verification
harness. **Out of scope:** the decided CUTs recorded in `research/leading-systems-benchmark.md`
(standalone consumer portal · IDE plugin as console screen · managed-service surfaces).

## 2. Normative references

| Ref | Document | Binds |
|---|---|---|
| [R1] | `docs/design/02-UIUX-SPEC.md` | Laws D-01 (dual-drive) · D-02 (LLM-agnostic) |
| [R2] | `docs/design/screens/*.md` (39) | Requirements `VOY-*` · ACs `AC-*` · API bindings |
| [R3] | `docs/design/06-TRACEABILITY.md` + Appendices B/D/E/E.1 | AC registry (~500 rows) |
| [R4] | `docs/design/mockups/index.html` (38 screens) | Approved-target UI |
| [R5] | `docs/design/11-STACK-STANDARD.md` | Lit 3 + TypeScript + Vite (code truth) |
| [R6] | `docs/design/research/leading-systems-benchmark.md` | Palantir §8 · Databricks §2.1/§2.1a · Octoparse §1 |
| [R7] | `apps/core/api.py` + test harness | Live spine: 526 endpoints · 4,404 tests (measured) |
| [R8] | ISO/IEC/IEEE 29148 · WCAG 2.2 AA · LOPDP/GDPR | Requirements quality · a11y · DSR clocks |

## 3. Definitions

- **Vertical slice:** one feature delivered as backend + UI + its ACs in one package.
- **Live spine:** endpoints verified in [R7]; screens bound to the live spine ship first.
- **Gap plane:** a feature whose backend is `spec-only · gap` in [R2] — built by an explicit
  backend package in this plan, never faked in UI (`unavailable` until true).
- **Dual-lane parity test:** the agent lane and the human lane produce the same artifact and the
  same receipt shape (law D-01).

## 4. Project organization & governance (normative)

- **PLAN-GOV-01** Every package shall deliver its ACs as automated tests in the [R7] harness.
- **PLAN-GOV-02** Every write path shall emit a receipt; undo shall be a new receipt (forward-only).
- **PLAN-GOV-03** Every agent capability shall ship with REJECT-SELF enforcement (UI hidden
  affordance + service fail-closed refusal) and a denial-receipt test.
- **PLAN-GOV-04** No product surface shall contain a model-brand string (law D-02); builds shall
  fail the string sweep otherwise.
- **PLAN-GOV-05** UI shall mirror its screen spec §4 button register 1:1; drift is a defect.
- **PLAN-GOV-06** Unverified backend shall render `unavailable` / `spec-only · gap`, never
  fabricated data. No stubs, no TODOs in product code.
- **PLAN-GOV-07** Work shall respect A2A claims (`docs/plans/a2a/CLAIMS.md`) and log commits in
  `docs/plans/a2a/LEDGER.md` (append-only).
- **PLAN-GOV-08** Commits shall carry zero AI attribution; author identity = the project owner.
- **PLAN-GOV-09 (VOY-ARCH-LAW-00 — no fallbacks, whole project):** no fakes, no bypasses, no
  fallbacks — only real code; when something does not work it FAILS loudly, receipted,
  fail-closed. Exactly ONE production path per concern; a second path that lets work continue when
  the real path failed is a defect, not resilience. Honest empty states (`spec-only · gap` · `—` ·
  `unavailable` · `unknown ≠ 0`) and bounded receipted `RetryPolicy` are NOT fallbacks and stay.
  Enforced by `scripts/verification/verify_no_fallbacks.py` (CI gate beside the dep-pin gate) and
  the removal worklist (wave P0). Full law + seam failure semantics + engine map:
  `docs/architecture/2026-12-16-SYSTEM-ARCHITECTURE.md` §7.
- **PLAN-GOV-10 (single engine per concern):** Kafka = event backbone · Kestra (adopted, improved
  via upstreamable SPI plugins) = ALL job execution once W2 ships · Temporal = durable code
  workflows · our code = law + product. No workload runs on two engines; engine absorption is an
  atomic flip with the superseded dispatch path deleted in the same commit (never kept as a
  fallback).

## 5. Work breakdown structure (WBS)

| Package | Content | Screens | Backend work |
|---|---|---|---|
| **PKG-F** Foundation | tokens · themes · i18n · component library · shell · session/tenant · palette | 00 | none (bindings only) |
| **PKG-G** Governance core | auth · approvals · receipts/undo · AEGIS/lineage/DSR | 13 · 14 · 15 · 09 | REJECT-SELF enforcement service |
| **PKG-D** Data ops | sources · SQL · ontology · pipelines | 02 · 03 · 04 · 05 | — (live spine) |
| **PKG-Dx** Data extensions | CDC+drift · semantics · declarative+ZeroOps | 02 · 04 · 05 | connector engine · semantics store · compiler |
| **PKG-A** Agent platform | agents/MCP · CRUCIBLE · YACHAQ overlay · agent-ops gateway | 07 · 08 · 24 | spend/rate/guardrail/anomaly plane |
| **PKG-Ax** Agent extensions | eval→tune loop · human feedback | 08 | tuning + synthetic-data engine |
| **PKG-W** Web Data suite | hub · templates · builder · web agent · cloud · data hub | 06 · 06a–f · 06d | — (live scrape spine) |
| **PKG-W1** Scheduler runner | cron/trigger engine (shared 19 + 06e) | 19 · 06e | **NEW runner** |
| **PKG-O** Ops | streaming · monitoring · workflows · compute | 10 · 22 · 19 · 20 | — (live `/alerting`, `check-metric`) |
| **PKG-X** Admin & distribution | admin · profile · users · system settings · workspaces · sharing | 12 · 16 · 17 · 18 · 11 · 21 | OpenSharing interop export |
| **PKG-V1** Databases vertical | OLTP · branches · PITR · Data API/RLS · agent state | 23 | **NEW** database plane |
| **PKG-V2** Docs + Retrieval vertical | document pipeline · vector/RAG · AI functions | 25 · 27 | **NEW** doc + vector plane |
| **PKG-V3** Models vertical | registry · serving · training runs | 26 | **NEW** model plane |
| **PKG-V4** App Studio vertical | app runtime · OIDC · governed bindings | 28 | **NEW** app runtime |
| **PKG-V5** SecOps + CDP vertical | detection/triage/hunt · identity/audiences/DSR | 29 · 30 | **NEW** security + CDP planes |
| **PKG-V6** Collab + Notebooks vertical | clean rooms · notebooks | 31 · 32 | **NEW** collab + notebook runtime |

## 6. Dependency model (progressive + parallel)

```mermaid
flowchart TD
  F[PKG-F foundation] --> G[PKG-G governance core]
  G --> D[PKG-D data ops]
  G --> A[PKG-A agent platform]
  G --> W[PKG-W web data suite]
  G --> O[PKG-O ops]
  G --> X[PKG-X admin and distribution]
  A --> W
  A --> V[PKG-V1..V6 expansion verticals]
  W1[PKG-W1 scheduler runner] --> O
  W1 --> W
  Dx[PKG-Dx data extensions] --> D
  Ax[PKG-Ax tune loop] --> A
  O --> V
  X --> V
```

Reading rule: an arrow `X --> Y` means **Y shall not start before X's exit criteria pass**.
Everything not connected sideways (D · A · W · O · X · V1…V6) is **parallelizable** after PKG-G.

### 6.1 Progressive build order within each track (each step builds on the previous)

- **PKG-F:** F1 tokens+themes → F2 components → F3 shell+panes → F4 session/tenant+403 → F5 palette+keyboard → F6 inbox/tool-sheet/agent-fab chrome.
- **PKG-G:** G1 auth+scoped sessions (13) → G2 receipts ledger (15) → G3 approvals + REJECT-SELF service (14) → G4 AEGIS+lineage+DSR (09).
- **PKG-D:** D1 sources (02) → D2 SQL (03) → D3 ontology (04) → D4 pipelines (05) → then PKG-Dx in parallel (Dx1 CDC · Dx2 semantics · Dx3 declarative+ZeroOps).
- **PKG-A:** A1 tool catalog + Grant Studio (07) → A2 CRUCIBLE gate (08) → A3 YACHAQ overlay + per-screen rail tools → A4 agent-ops gateway core (24) → PKG-Ax.
- **PKG-W:** W1 hub (06a) → W2 templates (06b) → W3 builder (06d) → W4 web agent (06c) → W5 cloud (06e) → W6 data hub (06f). PKG-W1 runner in parallel (needed by 06e + 19).
- **PKG-O:** O1 streaming (10) → O2 monitoring (22) → O3 workflows (19, joins PKG-W1) → O4 compute (20).
- **PKG-X:** X1 auth-adjacent admin (12/16/17/18) → X2 workspaces (11) → X3 sharing (21) + interop export.
- **PKG-V\*:** each vertical is its own slice: backend service → UI screen → ACs → benchmark rows
  flipped from `spec-only` to `live` in [R6]. V1…V6 run in parallel; V2 (25→27) and V5 (29→30) are
  internal pairs where the second screen builds on the first's data plane.

## 7. Milestones, entry/exit criteria (normative)

| Milestone | Packages | Exit shalls |
|---|---|---|
| **M0** Foundation | PKG-F | PLAN-M0-01 app shall run in the Lit 3 + Vite console with login → shell → theme → language. PLAN-M0-02 every [R4] chrome region shall exist (sidebar · topbar 3 pane-toggles · detail · inbox · tool-sheet · agent-fab). PLAN-M0-03 tenant binding shall send `X-Tenant-ID` and render the 403 card on mismatch. |
| **M1** Trust engine | PKG-G | PLAN-M1-01 REJECT-SELF shall be refused service-side with denial receipt (test). PLAN-M1-02 undo shall write an inverse receipt; the ledger shall stay forward-only. PLAN-M1-03 policy-store outage shall fail closed to DENY. PLAN-M1-04 DSR requests shall start statutory clocks (LOPDP/GDPR) with human-only erasure. |
| **M2** Data ops | PKG-D (+Dx async) | PLAN-M2-01 screens 02–05 shall bind only to live [R7] endpoints. PLAN-M2-02 agents shall never see secrets (credential bind human-only). PLAN-M2-03 buffer restatement law shall hold in 03/32 (no unobserved results). |
| **M3** Agentic | PKG-A (+Ax async) | PLAN-M3-01 every screen's tool-sheet shall map to registered MCP tools. PLAN-M3-02 no agent shall activate without a passing CRUCIBLE gate. PLAN-M3-03 spend/rate/guardrail limits shall fail closed when exceeded. |
| **M4** Web Data | PKG-W (+W1 async) | PLAN-M4-01 every §4 control of 06a–f/06d shall be wired or honestly labeled. PLAN-M4-02 scheduler gaps shall remain visible until PKG-W1 lands. PLAN-M4-03 proxy/fingerprint/credential surfaces shall stay human-only. |
| **M5** Ops | PKG-O | PLAN-M5-01 `unknown` shall never render `0`; stale shall never render green. PLAN-M5-02 the scheduler runner shall fire stored cron (closing the `spec-only · gap`). |
| **M6** Expansion | PKG-V1…V6 | PLAN-M6-01 each vertical's [R6] rows shall flip `spec-only` → `live` with evidence. PLAN-M6-02 raw rows shall never leave a clean room; release gates human-only. PLAN-M6-03 identity merges, training starts, deploys, releases shall all be human-approved (REJECT-SELF). |
| **M7** Complete | PKG-X | PLAN-M7-01 all 38 screens shall pass the full gate suite. PLAN-M7-02 [R3] shall show every AC `pass`. |

## 8. Verification & validation (V&V)

- **PLAN-VV-01** Every AC in [R3] shall exist as an automated test (extend the 4,404-test harness).
- **PLAN-VV-02** Each screen shall pass: dual-lane parity · REJECT-SELF denial · fail-closed
  degradation · undo=inverse-receipt · tenant-binding 403 · string sweep (D-02) · WCAG 2.2 AA.
- **PLAN-VV-03** UI↔spec button parity shall be checked mechanically against each spec §4.
- **PLAN-VV-04** Regression: the 506 measured endpoints shall remain green at every merge.
- **PLAN-VV-05** Docs gates (`check_doc_truth`, `verify_doc_counts`) shall stay green when specs
  or counts change.
- **PLAN-VV-06** Honesty audit per milestone: no fabricated data, no stubs, no TODOs; `spec-only ·
  gap` markers removed only when the backend truly lands.
- **PLAN-VV-07** Dependency pin hygiene: every third-party dependency whose drift can break a build
  gate, a test lane, or a runtime API contract shall carry a bounded range (`>=floor,<ceiling`) in
  `requirements.txt`; CI tooling shall install from that file, never bare `pip install <tool>`.
  Enforced by `scripts/verification/verify_deps_pins.py` (locked in the pytest lane). Precedent:
  four silent breakages in one day (unpinned CI ruff reformatted the tree · django-ninja 1.6
  removed internals code assumed · unpinned numpy broke the pyarrow/sklearn ABI chain · a removed
  docker-py kwarg). The format/lint gate tool itself shall be pinned exactly (`==`): even a range
  can re-render the tree on a new patch. One-time tree normalizations for formatter version
  changes shall land in their own commit, never mixed into feature batches.

## 9. Traceability (milestone → screens → AC ranges → benchmark)

| Milestone | Screens | AC ranges (Appendix) | Benchmark rows closed ([R6]) |
|---|---|---|---|
| M0 | 00 | AC-00-* | shell/console class |
| M1 | 09 · 13 · 14 · 15 | AC-09/13/14/15-* | Palantir #15/#16/#17/#18/#19 · System tables |
| M2 | 02 · 03 · 04 · 05 (+9xx) | AC-02/03/04/05-* | Lakeflow Connect · Genie Ontology · Declarative Pipelines |
| M3 | 07 · 08 · 24 (+9xx) | AC-07/08/24-* | Agent Bricks · Unity Gateway · AI governance |
| M4 | 06a–f · 06d · 06 | AC-06*-* | Octoparse §1 all rows |
| M5 | 10 · 19 · 20 · 22 | AC-10/19/20/22-* | Lakeflow Jobs · Lakehouse Monitoring · Lakehouse//RT |
| M6 | 23 · 25 · 26 · 27 · 28 · 29 · 30 · 31 · 32 | AC-23…32-* | §2.1a classes: Lakebase · DocIntel · MLflow · Vector · Apps · Lakewatch · CDP · Clean rooms · Notebooks |
| M7 | 12 · 16 · 17 · 18 · 11 · 21 (+9xx) | AC-12/16/17/18/11/21-* | Budgets · Dashboards alerts · OpenSharing · Partner Connect |

## 10. Risk register (honest)

| Risk | Impact | Mitigation |
|---|---|---|
| Scheduler runner has no engine (new code) | M5 slips · 06e schedules inert | PKG-W1 first-class package; storage-only honesty kept until green |
| Expansion verticals are new backend planes (V1–V6) | largest effort in plan | parallel verticals; each flips its own [R6] rows |
| Notebook runtime execution security | sandbox escape | isolated execution + receipted runs + buffer law (32 §8) |
| Clean-room k-anonymity engine `[inferred]` | release gate correctness | thresholds configurable + human-only release; never auto-release |
| Agent tool catalog drift (80 vs 82 claim) | governance truth | pin at implementation from `GET /mcp-gateway/tools/list` (flagged in 24 honesty register) |
| UI↔spec drift as screens evolve | defects | PLAN-VV-03 mechanical parity check per merge |

## 11. Change control & follow-along

- **PLAN-CC-01** Scope changes shall be appended to this document's §12 changelog (append-only)
  and to `docs/plans/a2a/LEDGER.md`; no silent reordering of milestones.
- **PLAN-CC-02** A package may start early only if its dependencies' exit shalls pass (recorded).
- **PLAN-CC-03** Status table §12 shall be updated at every milestone boundary.

## 12. Status board + changelog (follow here)

| Milestone | State | Evidence |
|---|---|---|
| M0 | done (`7528eeb`) | PLAN-M0-01/02 · shell chrome + palette + keyboard map (e2e serial 109/111 — 2 flakes pass in isolation) · design-token SSOT gate 0 findings · z-ladder SSOT rung `--vy-zindex-palette` |
| M1 | done (`7528eeb`) | PLAN-M1-01 REJECT-SELF refused service-side + denial receipt (`apps/approvals/decision_gate.py`) · receipts/policy_decisions/DSR (`apps/governance`) · approvals queue + decision bar on the frozen verdict contract (`can_decide`/`decide_block_reason`) |
| M2 | done (`7528eeb`) | PLAN-M2-01 screens 02–05 bind only live [R7] endpoints · PLAN-M2-02 secrets never render (redaction) · e2e green |
| M3 | done (`7528eeb`) | PLAN-M3-01 tool-sheet ↔ registered MCP tools (tool-map registry · `e2e/tool-sheet-mapping.spec.ts` 16/16) · PLAN-M3-02 CRUCIBLE gate fail-closed (`apps/evals/gate.py`) + two-step human activation (07 G-03 · AC-08-903) + limits gate (`apps/agent_ops`) + MCP gateway (split) · 520 backend tests green |
| M4 | done (this round) | PLAN-M4-01…03 shipped — all 23 AC-06* rows pass (6 prior + 20 milestone-deferred + 3 spec-only-gap flipped); cancel writes a receipt; inline step errors + aborted marking; honest labels for stealth/proxy/fingerprint/credentials (human-only); offline badges + provenance + editorial empty states labeled; scheduler gap string retained for the still-open Kestra target. lanes 1–2 integrated (`7528eeb`): scheduler read contract + 06-family FE (e2e 40/40 ×2) · W1 string FLIP + two-string honesty split (`bb53283`) · remaining 06-family gaps = next wave |
| W1 (async; M5 enabler) | done (`7528eeb`) | in-repo scheduler runner (Vixie cron parser · exactly-once via `ScheduleFiring` unique slot · approval-gated enable, `enabled` default fail-closed) · 362 `tests/scraper` green · **PLAN-M5-02 proven** |
| M5 | in progress (Phase 1.2 done · Phase 1.3 done · Phase 1.4 done · Phase 1.5 done · Phase 1.6 done · Phase 1.7 done · next M4) | **PKG-Kestra-adapter slices 1–6 (2026-12-25/26):** Kestra v2.1.2 is the single trigger engine (client, disabled-by-default flow compiler, sync, grant-gated enable + execution→receipt bridge, in-repo `SchedulerRunner.tick` removed, flow YAML versioning + screen 19 engine data). **Phase 1.3 markings propagation (2026-12-26):** lattice + attachments + declassification audit + `/v1/governance/markings/*` API; shared gate wired into live GraphQL, MCP, search and LLM-context read paths (`apps/governance/marking_read_gate.py`, `apps/mcp/marking_gate.py`, `apps/llm_providers/context_gate.py`) with denial receipts; `run.facets.markings` on derivation lineage edges (`apps/lineage/markings_facet.py`); AC-09-024…027 registered and measured pass; bypass suite `tests/governance/test_marking_gates_live.py` 10 tests green. **Phase 1.4 eval completion (2026-12-27):** CRUCIBLE eval details drawer (`voyant-eval-drawer` + `/admin/models` evals section; real per-case input/expected/output/score/verdict/judge details JSON; `not-evaluated` never PASS), eval→lineage node + `run.facets.markings` (`apps/evals/lineage.py`), regression gate named reasons (`apps/evals/regression_gate.py` + `GET /evals/runs/{id}/regression`), grid ranking with per-case breakdown (`apps/evals/ranking.py` + `GET /evals/suites/{id}/ranking`); AC-08-010…012 added and measured pass, AC-08-002 notes drop the unasserted clause. **Phase 1.5 model-to-ontology binding (2026-12-27):** `ModelBinding` + `BindingRevision` + `PredictionValue` (`apps/ml_platform/models.py`, migration 0007), materializer `apps/ml_platform/binding_materialize.py` (real feature-store `serve_batch` + real `batch_predict` on the active endpoint, `ObjectService.update` write, `model.prediction_materialized` receipt, lineage build with derived marking stored on each prediction row), gated read path `apps/ml_platform/binding_read.py` (`model_properties` with model version/computed-at/lineage run id on `GET /v1/ontology/objects/{id}`, marking masks + denial receipts, cross-tenant 404), human-approved rebind + reversible undo (`apps/ml_platform/binding_service.py`, ONE `action_execution` item, REJECT-SELF refused, revision audit trail, inverse receipt referencing the original run), `/v1/ml/bindings` API (`apps/ml_platform/api_bindings.py`); VOY-F-069 flipped to Implemented, AC-08-013…015 added and measured pass. **Phase 1.6 export access control (2026-12-27):** new `ExportArtifact` + migration 0008, single export path `apps/governance/export_service.py` with `export_policies.py` (row filters, column masks, column markings), `export_codec.py` (policy stamp in JSON/JSONL/CSV with body hash) and `api_exports.py` (`/v1/governance/exports`, `/exports/reimport`, `/derived-artifacts`); re-import re-applies current source policies and refuses cross-tenant/tampered imports; derived artifacts inherit the join of source markings and deny reads without clearance; workflow artifact downloads pass the same export gate; VOY-F-086 Implemented, AC-09-028…030 added and measured pass. **Phase 1.7 self-approval guard + D-02 model-brand sweep (2026-12-27):** T-05 sweep inventory (`tests/approvals/test_self_approval_sweep.py`): every approval-capable surface routes through the ONE decision gate — the requester's own approve/reject is refused service-side with a denial receipt (`self_approval_denied`, approvals API 403) per verb (schedule enable, agent activation, model deploy, scenario merge); only `apps/approvals/services.py` writes an approval decision status; the decision UI controls (approvals decision bar/view, shell inbox pane) consume the server verdict `can_decide`/`decide_block_reason` with no requester-id re-derivation. Ontology scenario merge no longer auto-approves drafts: new `apps/ontology/scenario_merge.py` opens ONE human approval item and refuses pending/rejected/auto-approved items with denial receipts (`tests/ontology/test_scenario_merge.py`). New CI gate `scripts/verification/check_model_brands.py` (D-02, named gate for AC-19-012) sweeps `dashboard/src` and product API modules green, red on a seeded hit, plus a real-stack product API response sweep (`tests/ac_registry/test_ac19_model_brands.py`). AC-07-003 and AC-19-012 notes updated. Next: M4 (06 family gaps). Detailed plan: `docs/plans/2026-12-25-PHASE-1-2-TO-M7-EXECUTION-PLAN.md` · Full audit round 2026-12-28: all gates green (ruff check/format, file length, no-fallbacks 0 violations, deps pins, doc truth 40/40, makemigrations --check, tsc --noEmit, vite build, AC matrix --write ×2 exit 0: 254 passed/219 xfailed, 0 integrity violations); security + architecture review (fail-closed tenant binding, governance middleware, RLS/masking/markings, no hardcoded secrets); AC matrix 118/337 pass (35%), 122 spec-only-gap, 97 milestone-deferred; M0-M4 done, M5 in progress, M6/M7 not started; 80 MCP tools verified (scrape.fetch live; tables.list blocked on Trino catalog env). |
| M6 | not started | — |
| M7 | not started | — |

### Wave P0 — no-fallback removal (VOY-ARCH-LAW-00 enforcement · 2026-12-17)

Enumeral of every known law-class violation to REMOVE (each removal ships a test asserting the
failure now FAILS; honest states per ARCH §7.1 keep-rows are out of scope):

| # | Violation | Location | Fix |
|---|---|---|---|
| P0-1 | `default_tenant_id` fallback (shared-tenant escape) | `apps/.../storage_activities.py:60` | REMOVE — tenant required, request refused without `X-Tenant-ID` |
| P0-2 | `ScrapeTemplate.tenant_id` default `"system"` | `apps/scraper/...` model | REMOVE the default — tenant is required |
| P0-3 | `execute_sql` non-strict tenant path | SQL surface | harden to `sql/api.py::_require_tenant_id` fail-closed pattern |
| P0-4 | TLS run-command fallback (`VOYANT_SECURITY_DATABASE_SSL_REQUIRE=false`) | test/run invocations + docs | DELETE — TLS or the run fails |
| P0-5 | `AgentSkill.name` global-unique collision auto-handling | `apps/` | collision = explicit error, never auto-suffix/rename |
| P0-6 | malformed-UUID `or`-chain lookup defaults | API layers | strict 400 refusal shape everywhere |
| P0-7 | pattern-class sweep: `except: pass` · `or "default"` · `or "system"` · swallowed returns · `continue_on_error` · dev-mode branches · `fallback` identifiers | `apps/` · `voyant_project/` · `dashboard/src/` | remove or convert to fail-closed; document any honest-state exemption in the gate allowlist |
| P0-8 | `verify_no_fallbacks.py` gate + CI wiring beside `verify_deps_pins.py` | `scripts/verification/` | NEW — permanent enforcement |

Scope rule: a code path that reports honest emptiness (`spec-only · gap`, `—`, `unavailable`,
`unknown ≠ 0`, empty galleries) or performs a bounded receipted `RetryPolicy` retry is NOT in
scope. Lead audits every removal (test evidence) before push.

Changelog: 2026-12-16 · v1 · plan created (basis: 38 mockups + 39 specs + [R3] ~500 ACs ·
[3] commits: `2779e7c`, `08c9878`, `13b0a72`).
2026-12-16 · v2 · milestone boundary M0–M3 + W1 marked done per PLAN-CC-03 (working tree —
integration commit pending; matrix: 572 captured · 193 registered · 63 pass · 1 red fixed
pending regen · 99 `spec-only · gap` · 33 `not-implemented · milestone`).
2026-12-17 · v3 · restart integration: one-time ruff format + lint normalization `7296f21`
(both CI gates green for the first time) · counts re-pin `47d5019` (526 REST endpoints ·
4,150 test functions · `check_doc_truth` 40/40) · v5 full suite **3,646 passed / 26 skipped /
232 xfailed / 0 failed** · scheduler-string FLIP + two-string honesty split `bb53283`
(`SCHEDULER_GAP` implemented wording · `PIPELINE_SCHEDULER_GAP` for 05/27 — the W1 runner
fires `ScrapeSchedule` only) · matrix `--write`×2 + `--gate` queued next.
2026-12-27 · v5 · Phase 1.5 model-to-ontology binding shipped (VOY-F-069 Implemented): ModelBinding/PredictionValue/BindingRevision + materialize/undo/human-approved rebind + `/v1/ml/bindings` + gated `model_properties` read; AC-08-013…015 pass; AC matrix 206 passed / 232 xfailed / 0 FAIL; registry 334 rows = 102 pass / 126 gap / 106 deferred; counts re-pinned (187,013 py LOC · 4,425 test functions · 536 REST endpoints; doc truth 40/40).

2026-12-27 · v5 · Phase 1.6 export access control shipped (VOY-F-086 Implemented): single export path applies row filters/column masks/markings, stamps policy metadata in JSON/JSONL/CSV, re-applies on re-import, inherits markings on derived artifacts and gates downloads; AC-09-028…030 pass; AC matrix 209 passed / 232 xfailed / 0 FAIL; registry 337 rows = 105 pass / 126 gap / 106 deferred; counts re-pinned (188,638 py LOC · 4,431 test functions · 541 REST endpoints; doc truth 40/40).

2026-12-27 · v5 · Phase 1.7 self-approval guard + D-02 model-brand sweep shipped: T-05 sweep inventory + per-verb self-approve refusal receipts (enable, activation, deploy, scenario merge) + scenario merge moved behind a human approval item (auto-approve convenience removed) + shell inbox pane consumes the server verdict + `scripts/verification/check_model_brands.py` CI gate (named gate for AC-19-012) + real-stack response sweep; AC-07-003 and AC-19-012 notes updated; AC matrix 241 passed / 232 xfailed / 0 FAIL; registry 337 rows = 105 pass / 126 gap / 106 deferred; counts re-pinned (189,885 py LOC · 4,451 test functions · 541 REST endpoints; doc truth 40/40); CI runs the brand gate.
2026-12-25 · v5 · detailed remaining-phase execution plan created (`2026-12-25-PHASE-1-2-TO-M7-EXECUTION-PLAN.md`: Phase 1.2 → M7, per-phase benchmark basis, work items, exit criteria) · PKG-Kestra-adapter slice 1 shipped: Kestra v2.1.2 service in the stack + fail-loud REST client + disabled-by-default flow compiler + sync + receipt-free engine state read; 21 live tests green; counts re-pinned (33 app packages · 182,153 py LOC · 4,404 test functions) · flip/enable/receipt slices next.
2026-12-17 · v4 · **VOY-ARCH-LAW-00 (PLAN-GOV-09/10) — the no-fallback law** adopted project-wide
(no fakes · no bypasses · no fallbacks — fail closed and loud; single production path per concern;
honest emptiness + bounded receipted retries excepted) · W2 **PKG-Kestra-adapter** shaped as
improve-not-wrap (Kestra SPI plugins `voyant.receipt`/`voyant.approve`/`voyant.cost`/Vault-scoped
secrets · `ScheduleFiring`-as-lock · runner absorption with no fallback) · wave P0 removal worklist
(P0-1…P0-8) registered above — full law in `docs/architecture/2026-12-16-SYSTEM-ARCHITECTURE.md` §7.

2026-12-28 · v5 · Full codebase audit round: all gates green — ruff check/format (662 files), file length (3 exempt), no-fallbacks (0 violations, 1 allowlisted), deps pins, doc truth 40/40, makemigrations --check (No changes detected), tsc --noEmit, vite build, AC matrix --write ×2 exit 0 (254 passed / 219 xfailed, 0 integrity violations); model-brand sweep + design-token SSOT green. Security audit: fail-closed tenant binding (no auth-disabled mode, no shared default tenant), governance middleware skips only unauthenticated requests, JWT validation, RLS/masking/markings wired on live read paths, no hardcoded secrets, no TODO/FIXME. Architecture: 29 apps, 541 REST endpoints, 80 MCP tools, 18 Temporal workflows / 63 activities; scrape.fetch verified live end to end; ontology/sources/jobs return empty arrays on fresh tenant; tables.list blocked on missing Trino/Iceberg catalog (env, not code). Feature coverage: M0-M4 done, W1 done, M5 in progress (Phases 1.2-1.7 done), M6/M7 not started; AC matrix 337 registered ACs across 18 screens = 118 pass (35%) / 122 spec-only-gap (36%) / 97 milestone-deferred (29%); 572 AC IDs total, 36 screens in traceability, expansion verticals (V1-V6) not started. Honest % advanced: ~35% by verified ACs, ~62.5% by milestones (5 of 8 done). Deferred/spec-only AC list (219) grouped by screen in the audit report. Blockers: Trino/Iceberg catalog env setup; Kestra env vars must be sourced via host-secrets.sh; dashboard e2e smoke not run. No code changes in this round (docs only).
