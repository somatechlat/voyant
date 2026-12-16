# RFP-S26 — Models & Serving (registry · CRUCIBLE gate · endpoints · canary · feature store · training)

**Chapter ID:** RFP-S26 · **Bound spec (normative annex):** `docs/design/screens/26-models-serving.md`
**Bound mockup:** `docs/design/mockups/26-models-serving.html`
**Pillar:** Pillar 7 — Verticals A (RFP-SCOPE §1: "Models (26): registry alias chips +
deployment-job approval w/ activity log (Databricks match), CRUCIBLE hard gate + human-only
deploy/traffic-split (VOY-26-002/011), Pareto cost-vs-quality optimization UI (Snowflake), named
versions + alias rollback").
**PKG/M milestone:** PKG-V3 (Models vertical) · **M6** per RFP-00 §5.
**Status:** `draft · pending user approval gate` — NO CODE before user approval (RFP-00 §1 law 8).
**Compliance:** ISO/IEC/IEEE 29148:2018 (shall-style, verifiable, traceable) · RFP-00 §2 conventions.

---

## §1 Scope binding (single-owner per adjudication)

This chapter is bound by two adjudication outcomes:

- **T-01 — live-router rebind (code-checked 2026-12-16):** the model-registry, serving and
  feature-store routes **ARE mounted and `live`** — `/ml` and `/features`
  (`api.add_router("/ml", …)` `("/features", …)`, `apps/core/api.py:80,91`). This screen binds to
  those routers (annex §9) and proposes **no duplicate `/v1/models` route**. What stays
  `spec-only · gap` is the **governed serving plane**, not the routers.
- **VOY-26-013 — the canonical deploy gate.** The deploy wizard's typed-confirm `human-only` gate
  (VOY-26-005) is THE single canonical deploy gate of record, consumed by **08**; no other surface
  specifies a deploy gate. Until service-side enforcement ships, every enforcement claim renders
  `spec-only · gap` — never "enforced API-side" as current fact (T-05).
- The verified spine is the CRUCIBLE evals surface (08) — lineage to eval runs is rendered in the
  registry (VOY-26-001) and the CRUCIBLE gate is a hard precondition for serving promotion
  (VOY-26-002; benchmark records this as absent everywhere else).

What this screen does NOT own (deep links, §6): eval run authoring/execution = **08** · spend truth
for agents/LLM = **24** (O-07) · compute cost measurement = **20** (O-08 — this screen renders the
per-endpoint serving slice of it) · budgets authoring = **12** · receipts ledger = **15** (O-13) ·
approvals queue = **14** · policy authoring / N-02 = **09**.

## §2 Functional requirements

| RFP ID | Obligation (shall) | VOY-* | AC-* | Mockup element | Competitive evidence |
|---|---|---|---|---|---|
| RFP-S26-001 | The model registry shall render name, versions, stage, lineage to `08-evals` runs and who trained each version (human/agent provenance) | VOY-26-001 | AC-26-001 | `26 · Model registry · churn-features v7 · María Ruiz · humano` | benchmark §2.1 "MLflow experiments · model serving · feature store" — `partial` ("CRUCIBLE evals live; experiments/feature-store/serving MISSING") — CLONE target |
| RFP-S26-002 | Version detail shall render metrics, artifacts list and CRUCIBLE eval gate status; a `FAIL` gate renders `deploy bloqueado fail-closed` and blocks deploy for **both** lanes with no override | VOY-26-002 | AC-26-002 | `26 · Eval gate CRUCIBLE · 6/7 · FAIL 0.71 · bloqueada de deploy` | `08-PALANTIR-BENCHMARK.md` §8 **#13** eval suites with thresholds + §9 "No hard eval-gated deployment in Palantir — verified absence" — **EXCEED** |
| RFP-S26-003 | Endpoints shall render state (icon + label + text), traffic split, replicas and latency/error — or `unavailable` with last-success timestamp, never fabricated | VOY-26-003 | AC-26-003 | `26 · Endpoints · ep-churn-prod · 90% · p95 118ms · RUNNING` | benchmark §2.1 MLflow-class serving (`partial`) — honest metrics fallback per N-02 semantics |
| RFP-S26-004 | The deploy wizard shall run version → endpoint → canary % as a proposal-first flow with an observation window, landing as `pending-approval` before any execution | VOY-26-004 | AC-26-004 | `26 · [Deploy] wizard · canary 10%` | `08-PALANTIR-BENCHMARK.md` §8 **#11** publishing/versioning + changelog diffs — CLONE |
| RFP-S26-005 | **Deploy · rollback · retire are `human-only`** with typed confirm (`ROLLBACK <endpoint>` shown verbatim); the agent's equivalent is a proposal that renders `pending-approval` | VOY-26-005 | AC-26-005 | `26 · [Deploy] [Rollback] · typed confirm` | `08` §8 **#11** CLONE; register §0 dual-drive law (deploy = human act, undo = rollback as a NEW receipt) |
| RFP-S26-006 | Traffic split changes (canary %) are **`human-only`** with typed confirm and write `model.traffic_changed`; the agent can never flip traffic | VOY-26-006 | AC-26-006 | `26 · ep-churn-canary · tráfico 10%` | `08` §9 "Model Serving A/B & traffic split `[unverified]` — Do not clone blind" — we spec our own canary contract and mark enforcement `spec-only · gap` |
| RFP-S26-007 | Feature store tables shall render freshness and owners; `STALE` renders as text (mock: `fs.price_ec_daily · 26 h`) and stale is never shown as healthy | VOY-26-007 | AC-26-007 | `26 · Feature store · fs.price_ec_daily · STALE` | benchmark §2.1 "MLflow … feature store" (MISSING) — CLONE; `10 AC-10-009` stale≠green (O-25) |
| RFP-S26-008 | Cost per endpoint shall render per endpoint per day from verified feeds only, link to the tenant budget (12), and render `unavailable` on feed failure — never fabricated totals | VOY-26-008 | AC-26-008 | `26 · 142.00 USD/día · serving · atribuible por endpoint` | benchmark §2.1 "Budgets & cluster policies" (`partial`) — CLONE; O-08 compute-cost slice (see §5) |
| RFP-S26-009 | The agent may register drafts, run read-only predictions and propose deploy/rollback/retire; executing any of them is refused `fail-closed` with a denial receipt | VOY-26-009 | AC-26-009 | `26 · agent lane · propuesta → pending-approval` | `08-PALANTIR-BENCHMARK.md` §8 **#12** typed agent tool picker + confirm-before-write + citations — CLONE+AGENTIC |
| RFP-S26-010 | REJECT-SELF shall be enforced twice for deploy proposals: `Aplicar`/`Approve` affordances (incl. keyboard shortcuts) hidden for the requesting principal (AC-AG-003) and service DENY `fail-closed` | VOY-26-010 | AC-26-010 | `26 · [Aplicar] hidden for requester` | register §1.1 REJECT-SELF (CR3/CR5: no vendor does this anywhere) |
| RFP-S26-011 | Every mutating action (register, deploy, traffic change, rollback, retire, proposal approve/reject) shall write exactly one receipt (actor, lane, before/after, undo handle); undo is a new receipt (rollback = inverse receipt) | VOY-26-011 | AC-26-011 | `26 · RECEIPT bands` + `Inbox · Updates & receipts` | `08` §8 **#3** action types spine (undo + action log) + §4 exceed matrix — EXCEED |
| RFP-S26-012 | The screen shall enforce tenant binding (JWT↔`X-Tenant-ID` mismatch → hard 403 card; policy-store outage → degraded fail-closed banner disabling deploy/rollback/retire/traffic), label every unverified claim and carry no model-branding string (VOY-UIUX-D-02) | VOY-26-012 | AC-26-012 | `26 · 403 card · fail-closed banner` | honesty-markers law (RFP-00 §1 law 7); RFP-NF-008 |
| RFP-S26-013 | The typed-confirm `human-only` deploy gate (VOY-26-005) shall be THE canonical deploy gate of record consumed by 08, with no second deploy gate specified anywhere; until service-side enforcement ships every enforcement claim renders `spec-only · gap` | VOY-26-013 | AC-26-013 | `26 · deploy wizard gate · consumed by 08` | adjudication T-01/T-05; `08` #13 eval-gated deploy (EXCEED) with one gate of record |
| RFP-S26-014 | A **Training runs** panel shall list fine-tune jobs (base version, dataset ref, status, metrics → candidate version), every row `spec-only · gap` while unshipped; feed failures render `unavailable`, never fabricated training metrics | VOY-26-901 | AC-26-901 | `26 · Training runs panel` | benchmark §2.1 MLflow Model Training class (`partial`) + §2.1a **Agent Bricks** row ("registry/training panels `spec-only`") — CLONE target |
| RFP-S26-015 | Candidate versions produced by training runs shall enter the registry with the CRUCIBLE gate **pending** — never auto-pass, never auto-promote; a `FAIL` gate freezes the candidate `fail-closed` | VOY-26-902 | AC-26-902 | `26 · registry candidate · gate pending` | same row; register §1.1 fail-closed; `08` #13 gate hardness |
| RFP-S26-016 | Start-training shall be a proposal → human approves (`Proponer entrenamiento` lands `pending-approval`; execution only after human typed confirm `human-only`); an agent execution attempt is refused `fail-closed` with a denial receipt | VOY-26-903 | AC-26-903 | `26 · [Proponer entrenamiento]` | benchmark §2.1a Agent Bricks "registry/training panels `spec-only`"; register §0 dual-drive law |
| RFP-S26-017 | REJECT-SELF shall apply to training runs: the agent never approves its own training proposal (affordances + shortcuts hidden and service DENY `fail-closed`) | VOY-26-904 | AC-26-904 | `26 · [Aprobar] hidden for requesting principal` | register §1.1 REJECT-SELF (CR3/CR5) |
| RFP-S26-018 | Every training proposal, approval/rejection and run completion shall write exactly one receipt (actor, lane, before/after, undo handle); undo is a new receipt; a degraded policy store disables training approvals | VOY-26-905 | AC-26-905 | `26 · training RECEIPT bands` | register §1.1 receipts + forward-only undo; `08` #3 action spine |

## §3 HITL gates (deploy · traffic-split · training — solo humano)

| Gate | Human-only verb | REJECT-SELF site (hidden affordance + service DENY + denial receipt) | Queue type (14) | Binding |
|---|---|---|---|---|
| Deploy | `Deploy` (typed confirm) — canonical gate, consumed by 08 (VOY-26-013) | `Aplicar`/`Approve` + shortcuts hidden for the requesting principal (AC-AG-003) + service DENY `fail-closed` | `model_deploy`-class (§5 enum, `spec-only · gap` + interim `tipo pendiente` chip) | VOY-26-005/010/013 · AC-26-005/010/013 |
| Rollback | `Rollback` (typed `ROLLBACK <endpoint>` verbatim) | agent proposes only; execution DENY'd | `model_deploy`-class | VOY-26-005 · AC-26-005 |
| Retire | retire (typed confirm) | agent proposes only | `model_deploy`-class | VOY-26-005 · AC-26-005 |
| Traffic split change | canary % change (typed confirm, `model.traffic_changed`) | agent can never flip traffic; attempt → DENY | `model_deploy`-class | VOY-26-006 · AC-26-006 |
| Start-training | `Proponer entrenamiento` → human typed confirm to execute | agent never approves its own training proposal (REJECT-SELF twice) | `model_deploy`-class | VOY-26-903/904 · AC-26-903/904 |

Cross-cutting: **G-15** — undo authority is human per 15's matrix (AC-15-007); rollback is recorded
as a new inverse receipt, never a rewrite. **T-05** — the gate→deploy-block service wiring is a
REQUIRED implementation item; until it ships every enforcement claim renders `spec-only · gap`.

## §4 Dual-drive + honesty obligations

**Both lanes (VOY-UIUX-D-01):** the agent lane registers draft versions, runs read-only
predictions, drafts deploy/rollback/retire/training proposals with impact + observation window;
the human lane holds deploy, rollback, retire, traffic-split and training-start. One receipt shape
both lanes in ledger 15. REJECT-SELF enforced twice on every gate above. Unpermitted tools
invisible (fail-closed); DENY is terminal per call. **VOY-UIUX-D-02:** zero model-brand strings —
the registry renders models as governed names/versions, never vendor brands (mockup:
`LLM (configurable, System Settings)` posture; `182.40`-style cost strings carry no brand).

**Gap markers that MUST render on this screen:**

- `spec-only · gap` on the **governed serving plane** end-to-end: typed-confirm deploy-gate
  enforcement at the service, the REJECT-SELF service-side compare, canary/traffic-split semantics
  and the gate→deploy-block wiring (T-01/T-05; RFP-SCOPE §3 gaps register: 26-serving plane =
  `spec-only · gap`). The `/ml` and `/features` routers are `live` and labeled as such (T-01) —
  the gap is governance enforcement, not the routes.
- `spec-only · gap` on the **training plane**: every Training runs row while unshipped
  (VOY-26-901); feed failures render `unavailable`, never fabricated training metrics.
- `[unverified]` on the Palantir "Model Serving A/B & traffic split" figures — "Do not clone
  blind" (VOY-26-006 evidence note).
- Enforcement claims carry `spec-only · gap` — never "enforced API-side" as current fact
  (AC-26-013).
- Endpoint/feature-store feeds render `unavailable` with last-success timestamp on failure;
  `STALE` renders as text, never green-by-default (mock: `fs.price_ec_daily · 26 h`).

## §5 Screen-specific non-functional rows

| RFP ID | Non-functional row | VOY-* / anchor | Evidence / binding |
|---|---|---|---|
| RFP-S26-N01 | Eval-gate hardness: a `FAIL` CRUCIBLE gate blocks deploy for both lanes with no override — the gate is not advisory (benchmark records hard eval-gated deploy as verified absent elsewhere) | VOY-26-002 · AC-26-002 | `08` §8 #13 + §9 verified-absence — EXCEED |
| RFP-S26-N02 | Endpoint cost slice of compute (O-08): per-endpoint serving cost per day is a rendered slice of **20's** compute measurement linked to 12's budget — 26 composes no independent spend truth (24 owns agent/LLM spend, O-07) | VOY-26-008 · AC-26-008 | adjudication O-07/O-08; benchmark §2.1 budgets `partial` |
| RFP-S26-N03 | Fail-closed ceiling: policy-store outage disables deploy/rollback/retire/traffic; agent execution attempts denied with zero result leakage and a denial receipt | VOY-26-009/012 · AC-26-012 | RFP-00 §1 law 5; register §1.1 |
| RFP-S26-N04 | Canonical-gate invariant: one deploy gate of record (VOY-26-013), consumed by 08; any surface proposing a second deploy gate is out of spec by definition | VOY-26-013 · AC-26-013 | adjudication T-01; RFP-00 §2 single-owner convention |
| RFP-S26-N05 | Every console action here shall have a CLI verb and an agent (MCP) verb — register, predict, propose included (human-only verbs stay human in every lane) | VOY-26-009 | RFP-NF-009 parity law (Pillar 9) |
| RFP-S26-N06 | Exactly one receipt per mutating action with undo handle; rollback = inverse receipt, forward-only; never a rewrite | VOY-26-011/905 | receipts law (RFP-00 §1 law 6) |
| RFP-S26-N07 | WCAG 2.2 AA: gate pills (`PASS 0.87`/`FAIL 0.71`) = icon + label + text; typed-confirm strings verbatim for screen readers; traffic-split controls keyboard-operable | VOY-26-002/006 | RFP-NF-006 · annex §13 |

## §6 Out of scope / owned elsewhere (deep links, never a second state machine)

| Capability | Owner | This chapter shows |
|---|---|---|
| Eval run authoring/execution (CRUCIBLE runs) | **08** | registry lineage to eval runs; the canonical deploy gate is THIS screen's (VOY-26-013), consumed by 08 |
| Agent/LLM spend truth (O-07) | **24** | no agent-spend composer here |
| Compute cost measurement (O-08) | **20** | endpoint cost is a rendered slice of 20's measurement (VOY-26-008) |
| Budget authoring + thresholds | **12** | cost rows link to the tenant budget; no budget editor here |
| Approvals queue + decisions (O-11) | **14** | model_deploy-class items created here; 14 decides |
| Receipts ledger + undo (O-13/O-15) | **15** | receipts referenced, never re-rendered |
| Policy authoring + N-02 (O-16/O-45) | **09** | policy verdicts consumed (AEGIS `live`); N-02 cited never restated |
| Predictive audiences consuming scores | **30** | 30 consumes 26/08 scores as audience criteria (deep link) |

## §7 Traceability completeness

Programmatic count of the annex `docs/design/screens/26-models-serving.md`: **18
requirement-register VOY-\* IDs** (VOY-26-001…013 + VOY-26-901…905) and **18 AC IDs**
(AC-26-001…013 + AC-26-901…905). The annex also cites the shared platform IDs VOY-UIUX-D-01 /
VOY-UIUX-D-02 and VOY-DESIGN-10 (bound in §4 here and in RFP-00 §1).

**All 18 covered** by §2 rows RFP-S26-001…018 (…; zero uncovered) — VOY-26-901…905 map to rows
RFP-S26-014…018. Every row binds a VOY-* and its AC-*; obligations without a VOY-* anchor are
reported as flags in the REPORT, never silently added as rows.
