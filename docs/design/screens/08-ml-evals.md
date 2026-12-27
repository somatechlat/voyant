# VOY-UIUX-F-08 — Model Serving · Feature Store · CRUCIBLE Evals (+ Agent Scorecards)

**Compliance:** ISO/IEC/IEEE 29148:2018 · ISO 9241-11 · ISO 9241-210 · ISO/IEC 25010:2023 · WCAG 2.2 AA
**Status:** Screen specification of record. Live API spine = `/ml` (28 routes) · `/features` (15 routes) · `/evals` (12 routes) · MLflow-compatible `/api/2.0/mlflow/` (19 routes). Shipped UI: `view-models.ts` (Model Serving), `view-features.ts` (Feature Store), `view-agents-tabs.ts` (Evaluations tab). Run **compare+diff** and the **Agent Scorecards** screen are `spec-only` (Tier P1 forward). Evals backend (`apps/evals`) is live and verified — see §10.
**Parent docs:** `docs/design/08-PALANTIR-BENCHMARK.md` (§5 AIP Evals / Model Catalog, §9 gap register) · `docs/design/09-AGENTIC-ADMIN.md` (§4 eval gate) · `docs/design/10-FLOWS.md` (J3, J5).
**Tokens:** `docs/design/tokens/voyant-tokens.json` — by name only.

---

## 1. Purpose + user stories

CRUCIBLE is the platform's proof layer: before any agent is activated (J3 eval gate), its
behaviour is regression-tested against suites with graded + binary evaluators, and every run is
comparable to every other run. Model Serving and Feature Store are the two regulated inputs those
evals exercise.

**Ownership (single-owner map, `research/2026-12-16-overlap-adjudication.md` §2):** **O-04 — eval
gate truth is owned here** (suite runs, the `EvalOutcome` records, and `not-evaluated` fail-closed:
an unevaluated case can never pass). `07`/`01`/`26` consume these verdicts. Per **G-03**, this
screen provides gate **evidence only** — the activation *decision* routes to `07` (J3 ends at the
human activation approval there); this screen never owns it.

- **US-08-A** *Agent owner:* "As an owner, I build a CRUCIBLE suite (cases + evaluators), run it against my agent's target, and see per-case pass/fail with scores — then compare this run to the last one and read the diff."
- **US-08-B** *Tenant admin:* "As an admin, I gate activation on suite pass (J3) and watch scorecards drift over time before I renew trust."
- **US-08-C** *ML engineer:* "As an ML engineer, I register models/versions, deploy to an endpoint, watch latency percentiles, and roll back a bad deployment."
- **US-08-D** *Data scientist:* "As a data scientist, I query feature values per entity, inspect feature-group statistics, and recompute a group's features."
- **US-08-E** *Auditor:* "As an auditor, I trace any score to its run, case, evaluator params and target config; nothing is anonymous."
- **US-08-F** *Agent owner:* "When cases fail, I open the **Tune** panel — synthetic-data generation for failing cases, proposed prompt/config adjustments, and tuning runs that PRODUCE a new eval run; the gate is always human-activated and never auto-passes (**RESOLVED 2026-12-16** for the human-activation half — the two-step law is live: `apps/ml_platform/activation.py::request_activation` opens ONE `action_execution` item carrying the gate verdict and `apply_activation` applies only on an approved, human-decided item, REJECT-SELF refused by `decision_gate`; pre-fix marker kept: the human-activation half rendered `spec-only · gap`) — the Tune loop itself stays `spec-only · gap`."
- **US-08-G** *Stakeholder:* "I rate agent outputs 1–5 with a comment and turn rated outputs into regression cases — my feedback feeds the suite, never the agent's self-rating."

### 1.1 DUAL-DRIVE (VOY-UIUX-D-01) — agent lane / human lane / meeting points

| Lane | Surface on this screen | Powers | Limits |
|---|---|---|---|
| Agent-driven | Agent rail ("Explicar el fallo…", "add regression case") via granted tools (`voyant.analyze`, `voyant.kpi`, `voyant.sql`, `voyant.search`, `voyant.vector.search`, `voyant.profile`, `voyant.quality`, `voyant.status`, `voyant.jobs.list` — §9) | drafts suites/cases/evaluators; proposes regression cases from failing outputs; triggers runs only with `write:evals`; explains failures citing case/evaluator ids | never marks its own run as gate-passing — REJECT-SELF (AC-AG-003); never edits historical runs/metrics (immutable evidence); never self-rates trust; never sees provider secrets (keys server-side, `/llm` proxies); scores are constructed ∈ [0,1] — a fabricated score cannot exist |
| Human-driven | Suite editor · Runs + Compare+diff · Model Serving deploy/rollback/predict · Feature Store compute · Scorecards | authors the same suites/cases/evaluators; runs suites; carries the activation decision to `07` (J3 — G-03: evidence here, decision there); deploys/rolls back models; records trust ratings and drift thresholds | same artifacts and the same receipts at parity; the judge is **LLM (configurable, System Settings)** — zero model branding anywhere (VOY-UIUX-D-02); activation approval is human-only |

**Where the lanes meet:** (1) **approval gates** — `model_deployment` requests and any change that relaxes an activation gate arrive `pending-approval` in Approvals Inbox (screen 14); the activation decision after the eval gate **routes to `07`** (G-03 — this screen supplies gate evidence only) and is decided by a human there, never by the agent (REJECT-SELF, AC-AG-003). (2) **shared receipts** — both lanes write the same run records (`target_label`, `triggered_by`, `config`, `summary`) and per-metric rows (`evaluator_key`, `scope`, `score`, `passed`, `details`) into the one ledger (screen 15); a rerun is a new receipt, never a silent overwrite.

## 2. High-fidelity annotated mock — CRUCIBLE Runs + Compare (the eval spine)

```
┌────────────────────────────────────────────────────────────────────────────────────────────────┐
│ A  SHELL TOP BAR · tenant switcher (JWT↔X-Tenant-ID, 403 on mismatch) · Cmd+K · ES/EN             │
├──────────────┬──────────────────────────────────────────────────────────┬───────────────────────┤
│ B  SHELL NAV │ C  CRUCIBLE — Suites · Cases · Evaluators · Runs · Compare│ D  AGENT RAIL         │
│  Agents      │  suite: agent-guardrails-v3   target: llm_completion      │  (global)             │
│  Models ◄    │  status: 7/8 passed · run 2026-12-15T09:12Z · by m.ponce  │───────────────────────│
│  Feature     │──────────────────────────────────────────────────────────│ "Explicar el fallo     │
│  Store       │ E1 RUN HEADER + SCORE STRIP                                │  de loyalty_case_04"  │
│  Evals ◄     │  overall 0.87 ████████████████░░  ·  Δ vs baseline +0.05  │ [Analizar]            │
│  Approvals   │  [Run suite ▾] [Compare ▾] [Export] [Open gate status]    │───────────────────────│
│  Audit Log   │──────────────────────────────────────────────────────────│ Propuestas            │
│  Governance  │ E2 CASE × EVALUATOR MATRIX (role=table)                   │ · add regression case │
│  …           │  case              exact_match  keyword  llm_judge  verdict│   from failing output │
│              │  pricing_case_01   1.0 ✔        1.0 ✔    0.9 ✔      PASS   │   [Revisar]           │
│              │  loyalty_case_04   1.0 ✔        0.5 ✖    0.2 ✖      FAIL ⚠ │───────────────────────│
│              │   ▸ details: judge reasoning · expected vs actual · diff  │ Contexto: run 4f2…    │
│              │──────────────────────────────────────────────────────────│ [Aplicar]             │
│              │ E3 COMPARE + DIFF (spec-only view over live metrics)       │                       │
│              │  run A (baseline) vs run B (current) — per-case Δ,        │                       │
│              │  regressions first · evaluator-param changes highlighted   │                       │
├──────────────┴──────────────────────────────────────────────────────────┴───────────────────────┤
│ H  FOOTER · policy-store: OK · judge provider: routed via /llm · runs today: 4 · es-EC             │
└──────────────────────────────────────────────────────────────────────────────────────────────────┘
```

Model Serving and Feature Store keep their shipped single-page layouts (registry table + endpoint
table + predict panel + metrics drawer; groups table + entity query + statistics drawer).

## 3. Layout regions (→ tokens)

| Region | Purpose | Tokens |
|---|---|---|
| A Shell top bar | Tenant identity, palette, locale, WS/judge health | `layout.content-padding`, `theme.light.surface-elevated` |
| B Shell nav | Global nav (shipped `saas-sidebar`) | `layout.sidebar-width`, `typography.letterSpacing.micro` |
| C Screen header | Title (`typography.size.h2`, `typography.family.display`), suite/target selectors, run CTA | `radius.full` CTA pill, `theme.light.brand` |
| D Agent rail | Explains failures, proposes regression cases; always cites case/evaluator ids | `layout.detail-panel-width`, `shadow.glass` |
| E1 Score strip | Overall score bar + Δ vs baseline | `theme.light.success`/`danger` + text verdicts; `viz.1`–`viz.3` for series |
| E2 Case × evaluator matrix | Graded (0–1) and binary cells; expandable details (judge reasoning, expected/actual, diff) | `layout.table-row-height`, `typography.family.mono` for scores |
| E3 Compare + diff | Two-run comparison, regressions first | `theme.light.danger-bg` regressions, `theme.light.success-bg` improvements |
| F Model Serving | Registry + endpoints + predict + latency metrics (shipped `view-models.ts`) | `theme.light.surface-card`, `radius.lg` |
| G Feature Store | Entity query + groups + statistics (shipped `view-features.ts`) | same family |
| H Footer | Judge provider health, run budget, degraded flags | `theme.light.warning-bg` when degraded |

## 4. Buttons & controls

| Control | Behavior | Status |
|---|---|---|
| `New Suite` / `Add case` / `Attach evaluator` | Creates `POST /evals/suites`, `/suites/{id}/cases`, `/suites/{id}/evaluators` | live API; suite editor UI `spec-only` |
| `Run suite` | `POST /evals/suites/{suite_id}/runs` (synchronous `SuiteRunner`; returns run + summary) | live API + shipped Run button (`/ml/evaluations/{id}/run` in the Agents tab) |
| `Compare ▾` / `Export` | Two-run compare + metrics export | `spec-only` UI (metrics per run are live via `GET /evals/runs/{id}/metrics`) |
| `Run` / `Refresh` (Agents → Evaluations) | Shipped table actions | live (`/ml/agents/{id}/evaluations`) |
| `Deploy` / `Rollback` | Model → endpoint deploy; deployment rollback | live `POST /ml/models/{model_id}/deploy`, `POST /ml/deployments/{deployment_id}/rollback` |
| `Predict` | Endpoint test call | live `POST /ml/predict/{endpoint_name}` (also `/predict-batch/{endpoint_name}`) |
| `Create feature group` / `Compute` | Shipped modal + compute call | live `POST /features/groups`, `POST /features/compute` |
| `Add regression case` (rail proposal) | Turns a failing output into a new case (input/expected prefilled) | `spec-only` → `POST /evals/suites/{id}/cases` |
| `Record trust rating` (Scorecards) | Human 1–5 rating with comment | `spec-only` (no API yet) |
| `Set drift threshold` (Scorecards) | Per-agent regression alerting into `/alerting` | `spec-only` (no API yet) |
| `Generar datos sintéticos` (Tune ★) | Generates synthetic variants of failing cases (labelled `datos sintéticos` · shape `[inferred]`) | `spec-only · gap` → folds into `POST /evals/suites/{id}/cases` |
| `Proponer ajuste` (Tune ★) | Agent-proposed prompt/config adjustment (rubric v3→v4, evaluator params) for human review | `spec-only · gap` |
| `Ejecutar tuning` (Tune ★) | Runs the tuning loop → **produces a new eval run** (never auto-passes; the gate is human-activated — REJECT-SELF, **live 2026-12-16** on the activation half: the two-step law of 07 G-03 ships `request_activation` → ONE approval item → `apply_activation`; the tuning loop itself stays gap) | `spec-only · gap` |
| `Rate output 1–5` + `Convertir en caso de regresión` (feedback ★) | Stakeholder rating + comment → derived regression case (input/expected prefilled) | `spec-only · gap` |

## 5. Forms & fields

- **Case:** name, `input` (any JSON), `expected` (any JSON), `order`, metadata. Tenant-scoped; other tenants' cases are 404, never leaked (`apps/evals/api.py` contract).
- **Evaluator config:** `key` (one of the 7 built-ins or a registered custom key), `label`, `params` (validated per evaluator): `exact_match` (strip/casefold), `regex` (pattern, full-match), `numeric_range` (minimum/maximum), `numeric_tolerance` (absolute/relative), `keyword` (required[]/forbidden[]), `levenshtein` (max_distance/min_similarity), `llm_judge` (rubric; strict JSON verdict). Scores are always ∈ [0,1] (constructed invariant — a fabricated score cannot exist).
- **Run config:** `target` (from `GET /evals/targets` — built-in `llm_completion`; agent callbacks registered via `register_target`), `target_label`, iterations/parallelism (Palantir parity, `spec-only` knobs today), triggered_by.
- **Model form (shipped):** name, description, versions, stage (`PUT /ml/model-versions/{id}/stage`).
- **Feature group (shipped modal):** name, description, entity keys, feature definitions; statistics view binds `GET /features/groups/{id}/statistics`.
- **Scorecard settings (`spec-only`):** failure-taxonomy buckets (tool error, policy deny, judge fail, schema invalid, timeout), drift window, alert threshold, trust rating prompt.

## 6. State matrix

| State | Rule |
|---|---|
| **empty** | Suites: editorial empty voice + "create your first suite" with agent-rail offer to draft cases from real receipts. Serving/Feature empty states are shipped (e.g. "No model deployments yet…"). |
| **loading** | Skeleton matrix rows; run-in-progress shows a determinate progress strip (cases completed / total) with `aria-live="polite"`. |
| **denied (403/401)** | Hard card with reason + request id (`read:ml` / `write:evals` / `execute:ml` or tenant binding). Never a blank matrix. |
| **degraded (policy-store down)** | Fail-closed banner; runs are allowed only if they need no policy resolution — anything touching governed data renders DENY + audit, no fake scores (`09 §8`). Judge-provider outage → `llm_judge` cells show `not-evaluated` (never `pass`). |
| **partial-data** | Run with `status=error` shows completed cases + error block (`EvalRunError` text) and marks the run incomplete; stale metrics carry fetch timestamp. |
| **pending-approval** | Model deployment requests (`request_type=model_deployment` — the shipped ApprovalRequest type) show `pending-approval` chips with link to `/admin/approvals`. |
| **conflict** | Compare where one run's suite changed → banner "suite mutated since run A" listing added/removed cases; diff still renders for common cases. |
| **offline** | Mutations disabled; run matrix readable with capture time; WS-backed live rows pause. |
| **long-text / i18n** | Judge reasoning wraps (`typography.family.editorial` for quotes); scores mono; ES-EC/EN labels wrap at `spacing.4`; rubrics scroll in panel, never clip. |

## 7. Interactions + keyboard map

| Key | Action |
|---|---|
| `Cmd+K` | Palette: `run suite …`, `compare A B`, `open scorecard <agent>` |
| `Cmd+Enter` | Run suite / save case |
| `R` | Run focused suite |
| `C` | Open compare for focused run |
| `↑ ↓` / `← →` | Move across case × evaluator matrix (grid semantics) |
| `Enter` | Expand cell details (judge reasoning, expected vs actual, diff) |
| `E` | Export run metrics (JSON/CSV) |
| `Esc` | Collapse details / close drawers (shipped dialog pattern) |
| `?` | Keyboard overlay |

## 8. Permission & tenant matrix

| Action | Tenant admin | Agent owner | Auditor | Agent (API principal) |
|---|---|---|---|---|
| Read suites/runs/metrics | ✔ | ✔ (own tenant) | ✔ | ✔ with `read:*` + scope |
| Create/edit suites, cases, evaluators | ✔ (`write:evals`) | ✔ own agents | ✖ | request only |
| Trigger runs | ✔ (`write:evals`) | ✔ | ✖ | ✔ granted tool only |
| Deploy/rollback models, predict | ✔ (`write:ml` / `execute:ml`) | deploy own | read-only | ✖ |
| Feature group CRUD / compute | ✔ (`write:features`) | ✔ | read-only | ✔ granted tool only |
| Record trust rating / set drift alert | ✔ | ✔ own agent | read-only | ✖ (never self-rate) |
| Export evidence (metrics packs) | ✔ | ✔ | ✔ + export | ✖ |

Tenant law (shipped): every `/evals` and `/ml` query is scoped by `X-Tenant-ID` ↔ JWT; a
cross-tenant suite/run/metric returns **404, never a leak**. Fail-closed: no policy grant → DENY.

## 9. AGENT CONTRACT (this screen)

- **Tools invocable here (real names):** `voyant.analyze`, `voyant.kpi`, `voyant.sql`, `voyant.search`, `voyant.vector.search`, `voyant.profile`, `voyant.quality`, `voyant.status`, `voyant.jobs.list` — i.e. anything the agent's grants permit via `POST /mcp-gateway/tools/call` (discovery is `GET /mcp-gateway/tools/list`, unpermitted invisible). Evals execution itself is platform-side (`SuiteRunner`); agents cannot call `/evals` writes without `write:evals`.
- **Approval-required:** model deployment to an endpoint (`model_deployment` approval type — shipped); suite changes that relax an activation gate; attaching an agent target to a gate suite; drift-threshold changes.
- **Forbidden moves:** never mark its own eval run as passing the gate (gate evaluation is human-approved activation, J3); never edit historical runs/metrics (immutable evidence); never see secrets of model providers (keys are server-side, `/llm` proxies); never fabricate scores — `EvalOutcome` construction rejects out-of-range/non-numeric scores.
- **Receipts:** run records carry `target_label`, `triggered_by`, `config`, `summary`, `error`, timestamps (verified serializer); every metric row carries `evaluator_key`, `scope`, `score`, `passed`, `details`.

## 10. API bindings (verified in `apps/core/api.py`)

| Mount | Verified routes | Notes |
|---|---|---|
| `/evals` | GET/POST `/suites`; GET `/suites/{suite_id}`; POST/GET `/suites/{suite_id}/cases`; GET `/evaluators` `/targets`; POST `/suites/{suite_id}/evaluators`; POST `/suites/{suite_id}/runs`; GET `/runs` `/runs/{run_id}` `/runs/{run_id}/metrics` (12) | `apps/evals/api.py`; writes need `write:evals`; tenant-scoped 404-not-leak |
| `/ml` | experiments: GET/POST `/experiments`, GET `/experiments/{id}`, POST `/experiments/{id}/runs`, PUT `/runs/{run_id}/metrics`; registry: GET/POST `/models`, GET `/models/{id}`, POST `/models/{id}/versions`, PUT `/model-versions/{id}/stage`; serving: GET/POST `/endpoints`, GET `/models/{id}/versions`, POST `/models/{id}/deploy`, GET `/endpoints/{id}/metrics`; predict: POST `/predict/{endpoint_name}` `/predict-batch/{endpoint_name}`, GET `/deployments/{id}/metrics`, POST `/deployments/{id}/rollback`; agents: GET/POST `/agents`, GET/PUT/DELETE `/agents/{id}`, POST/GET `/agents/{id}/evaluations`, POST `/evaluations/{id}/run` (28) | `apps/ml_platform/api_*.py` |
| `/features` | GET/POST `/groups`; GET/PUT/DELETE `/groups/{id}`; GET/POST `/features`; GET/PUT/DELETE `/features/{id}`; GET `/query`; POST `/compute`; GET `/groups/{id}/statistics`; GET `/online/{entity_key_value}`; POST `/sensor-readings` (15) | `apps/features/api.py` |
| MLflow compat `/api/2.0/mlflow/` | experiments `create|get|search|update|delete`; runs `create|get|update|search|delete|log-metric|log-parameter|log-batch`; registered-models `create|get|search`; model-versions `create|get|update` (19) | tracking-server parity surface |
| `/llm` | GET `/providers` `/models` `/active`; POST `/providers` `/test`; PUT `/providers/{id}` `/active/{purpose}`; DELETE `/providers/{id}` (9) | judge/target provider routing (keys never rendered) |
| `/alerting`, `/audit` | (see governance spec) | drift + gate evidence |

**Verified evaluator set (7 built-ins + plugin registry):** `exact_match`, `regex`, `numeric_range`, `numeric_tolerance`, `keyword`, `levenshtein`, `llm_judge` — custom keys register via `register_evaluator` (function-backed, Palantir "custom fns" parity). **Verified target:** `llm_completion`; agent targets (e.g. capsule callbacks) plug in via `register_target` — none registered in shipped code (gap).

**Verified gaps:** no `/evals/runs/compare` endpoint — compare+diff is a UI composition over two runs' `/metrics` (and is tagged `spec-only`); no scorecard/trust-rating/drift API; the Agents → Evaluations tab runs a *different* evaluation object (`AgentEvaluation`, `/ml/agents/{id}/evaluations`) than CRUCIBLE suites — the scorecard screen must converge both (§14 AC-08-008). **Wave-2 gaps (`spec-only · gap`):** no tune/feedback API — synthetic-data generation, adjustment proposals, tuning runs and stakeholder ratings have no endpoint; a tuning run must produce a new eval run through the live `POST /evals/suites/{id}/runs` path once built, and can never mark it passing.

## 11. Palantir traceability (`VOY-DESIGN-08`) + why-we-differ

| ID | Surface | Anchor | Clone decision |
|---|---|---|---|
| VOY-UIUX-F-08-01 | Model Serving | §5 Model Catalog (lifecycle, playground, comparison) | CLONE (lifecycle + endpoints + rollback) |
| VOY-UIUX-F-08-02 | Feature Store | §3 Dataset Preview sample/statistics — SIMPLIFY | CLONE (entity query + group stats) |
| VOY-UIUX-F-08-03 | CRUCIBLE suites/cases/evaluators | §5 AIP Evals suite editor + evaluator families | CLONE+AGENTIC |
| VOY-UIUX-F-08-04 | Runs + compare/diff | §5 AIP Evals results (per-metric pass/fail, debug view, compare+diff) | CLONE+AGENTIC |
| VOY-UIUX-F-08-05 | Agent Scorecards | §5 Agent Stack session debugging + §9 verified gap | SPEC-ONLY, **our edge** |

**Why we differ (eval-gated activation):** Palantir AIP Evals makes non-determinism regression-testable but never *gates* deployment — verified absence (`08 §9`). Voyant makes suite pass a **hard precondition of agent activation** (J3), and the scorecard keeps the proof legible after activation.

**Benchmark citations (both mandatory anchors):**

- **(a) `08-PALANTIR-BENCHMARK.md` §8 must-clone features implemented here:** **#13** evals suites w/ LLM-judge, thresholds, multi-target compare + diff → F-08-03/04 (7 built-in evaluators incl. `llm_judge` with rubric + strict verdict JSON, per-case thresholds, two-run compare+diff with regressions first); **#14** session debugging timeline → F-08-04 case details (judge reasoning, expected vs actual, diff).
- **(b) `research/leading-systems-benchmark.md` register:** §2.1 "MLflow experiments · model serving · feature store — `partial` — CRUCIBLE evals live; experiments/feature-store/serving MISSING" and §2.2 "Experiments / evals before deploy — MLflow-class (partial) — 08 ml-evals — `partial` — registry/serving MISSING". **Where we exceed:** hard eval-gated activation (exceed-matrix row "Eval-gated agent deployment") and constructed score invariant (`EvalOutcome` rejects out-of-range/non-numeric scores). **Honesty (kept honest):** model registry / serving / feature-store depth is `partial` with serving MISSING — `/ml` and `/features` routes are live but no full MLOps lifecycle ships; compare+diff, scorecards, trust ratings and drift alerts are `spec-only · gap` (§10).
- **(c) `research/leading-systems-benchmark.md` §2.1a row "Agent Bricks" — "synthetic data, custom evaluation, and automated tuning" (+RLHF) — status `partial` ("CRUCIBLE gate ships; no continuous tuning loop").** Wave 2 adds the **Tune** panel (synthetic-data generation for failing cases, proposed prompt/config adjustments, automated tuning runs) plus the human-feedback block (stakeholder rating → regression cases) as `spec-only · gap`. Honest loop law: a tuning run PRODUCES a new eval run and can never mark it passing — the gate is always human-activated (REJECT-SELF, AC-AG-003), and the agent never rates its own outputs.

## 12. Flows — `VOY-DESIGN-10` J3 (eval gate) + J5 (drift → incident), Mermaid

```mermaid
flowchart TD
  G[Grant Studio complete] --> S[CRUCIBLE suites attached to agent]
  S --> R[Run suite via live API - target agent callback]
  R --> M{All gate suites pass?}
  M -->|no| D[Per-case diff - expected vs actual + judge reasoning]
  D --> F[Regression case added to suite - human or rail proposal]
  F --> R
  M -->|yes| CA[Canary rollout]
  CA --> AP[Activation decision - human - routes to 07 - G-03]
  AP -->|approve| LIVE[Active - scorecard begins recording]
  LIVE --> DR{Scorecard drift alert}
  DR -->|threshold crossed| J5[J5 - suspend / revoke / forensics]
```

**Complete action flowchart — every tool-sheet + rail action, decision points, human-only gates,
fail-closed branches, receipt writes:**

```mermaid
flowchart TD
  A1[Run suite button] --> R2[POST /evals/suites/id/runs]
  A2[Compare + Export] --> CMP[Two-run diff over live metrics]
  A3[Add regression case - rail proposal] --> C2[POST /evals/suites/id/cases]
  A4[Deploy / Rollback] --> DP[Model deployment request]
  A5[Predict] --> PR[POST /ml/predict/endpoint]
  A6[Create feature group / Compute] --> FG[POST /features/compute]
  A7[Record trust rating] --> TR[Human 1-5 rating - never the agent]
  A8[Set drift threshold] --> DT[Drift alert config - approval-required]
  R2 --> RUN{Judge + evaluators complete?}
  RUN -->|judge outage| NE[not-evaluated - gate cannot pass - fail-closed]
  RUN -->|complete| SC[Case x evaluator metrics]
  SC --> GATE{All gate suites pass?}
  GATE -->|fail| DIFF[Per-case diff + judge reasoning]
  DIFF --> C2
  GATE -->|pass| CAN[Canary rollout]
  DP --> AP2{Human activation / deployment approval - human-only}
  CAN --> AP2
  AP2 -->|approve| LIVE2[Active - scorecard recording]
  AP2 -->|reject| HOLD[Stays pending - proposal kept]
  NE --> LED[Receipts ledger - run + metric rows]
  SC --> LED
  LIVE2 --> LED
  CMP --> LED
  TR --> LED
  A9[Tune panel - synthetic data + adjustments] --> TG[Proposed adjustment - human review]
  TG --> TH{Ejecutar tuning - human-activated}
  TH -->|approve| TR3[Tuning run produces new eval run]
  TR3 --> R2
  TH -->|reject| TN2[Adjustment kept as draft - no run]
  A10[Rate output 1-5 - stakeholder] --> FB[Feedback record - never agent self-rating]
  FB --> RC[Convertir en caso de regresión - human]
  RC --> C2
  TR3 --> LED
  FB --> LED
```

- J3 anchor: the eval gate is flow node `EV` in `10 §4`; J5 anchor: scorecard drift feeds the incident lane (`10 §6`).
- Edge cases: judge outage → `not-evaluated`, gate cannot pass on unevaluated cases (fail-closed); suite mutation between compare runs → conflict banner (§6); target misregistration (`UnknownTargetError`) → run creation fails fast with the registered-target list.

**Dual-lane sequences — agent lane (flagship) then human lane at parity (same case/run artifacts +
receipt shape):**

```mermaid
sequenceDiagram
  actor HU as Human - agent owner
  actor AG as Agent - API principal
  participant GW as MCP gateway / evals API
  participant UI as Screen 08
  participant LED as Receipts ledger 15
  HU->>AG: task - explain the failing loyalty case
  AG->>GW: POST /mcp-gateway/tools/call - analyze failing case
  GW-->>AG: failure evidence citing case + evaluator ids
  AG->>UI: regression-case proposal - input + expected prefilled
  HU->>UI: Revisar then Aplicar - human creates the case
  UI->>GW: POST /evals/suites/id/cases - identical artifact to a manual case
  AG->>GW: run request - write:evals required
  GW-->>UI: run + summary + metrics rows
  Note over AG,HU: REJECT-SELF — the agent never marks its own run as gate-passing
  HU->>UI: review gate evidence - activation decision routes to 07 - human only
  UI->>LED: evals.run + approval.decided - audit_id + before/after
```

```mermaid
sequenceDiagram
  actor HU as Human - agent owner / admin
  participant UI as Screen 08
  participant GW as evals + ml API
  participant LED as Receipts ledger 15
  HU->>UI: New Suite + cases + evaluators - same schema as the agent drafts
  UI->>GW: POST /evals/suites - cases - evaluators
  HU->>UI: Run suite
  UI->>GW: POST /evals/suites/id/runs
  GW-->>UI: run + summary - per-case scores in 0-1
  HU->>UI: Compare vs baseline - regressions first
  UI->>LED: run + metrics receipts - parity with the agent lane
  HU->>UI: Deploy model - approval item created
  UI->>LED: model_deployment approval + deployment record
```

Wave-2 tune loop (eval → tune → new run; gate stays human-activated):

```mermaid
sequenceDiagram
  actor HU as Human - owner and stakeholders
  actor AG as Agent - API principal
  participant UI as Tune panel - screen 08
  participant GW as evals API
  participant LED as Receipts ledger 15
  UI->>AG: failing cases of run 4f2a91
  AG->>UI: synthetic-data proposal + prompt and config adjustments
  Note over AG,HU: REJECT-SELF - a tuning run never auto-passes its own gate
  HU->>UI: Ejecutar tuning - human-activated
  UI->>GW: tuning run - produces new eval run
  GW-->>UI: new run 9c31de - gate still BLOCKED until human activation
  UI->>LED: tune proposal + run receipts - undo = new receipt
  HU->>UI: stakeholder rates output 1-5 + converts it to a regression case
  UI->>LED: feedback receipt + case receipt - agent never self-rates
```

## 13. Accessibility (WCAG 2.2 AA)

- Matrix is a grid/table with row + column headers; every cell states verdict in text (`PASS`/`FAIL`/`not-evaluated`) plus icon — never color alone (1.4.1). Score bars expose numeric value via `aria-valuenow`.
- Judge reasoning and diffs use `ins`/`del` semantics; compare regressions announced via `aria-live="polite"` when compare completes.
- Focus ring `border.width.focus-ring` + 2px offset everywhere (2.4.7); drawers are `role="dialog"` with focus trap + return (shipped pattern).
- Contrast: `theme.light.text-primary` on cards (AA); score colors always paired with the numeric score text; dark theme uses `theme.dark.*` semantic pairs.
- Motion: transitions `motion.duration.fast|normal`; reduced-motion → `motion.duration.reduced`; progress strips are not the only progress signal (text "12 / 20 cases").
- Inputs: case/evaluator forms label every field; params errors linked with `aria-describedby`; autocomplete disabled on judge rubrics.

## 14. Telemetry + acceptance criteria

Telemetry: `evals.suite.run_started|finished|failed`, `evals.case.scored` (evaluator_key, score, passed), `evals.judge.timeout`, `evals.gate.passed|failed` (agent_id, suite_ids), `ml.model.deployed|rolled_back`, `ml.endpoint.latency_sample`, `features.group.computed`, `scorecard.drift_detected`, `scorecard.trust_rated`. All tenant-scoped, actor-typed. Wave 2 adds
`evals.tune.proposed|run_started|finished`, `feedback.rated`, `feedback.case_created` (all `spec-only · gap`).

**Wave-2 requirement register (Tune + feedback — `spec-only · gap` end-to-end):**

| Req | Requirement (shall) | AC |
|---|---|---|
| VOY-08-901 | The Tune panel shall show failing cases with synthetic-data generation (labelled `datos sintéticos`, shape `[inferred]`) and agent-proposed prompt/config adjustments for human review | AC-08-901 |
| VOY-08-902 | `Ejecutar tuning` shall PRODUCE a new eval run (distinct run id + `triggered_by`) — never mutate the failed run and never mark any case passing; both runs are **immutable evidence** (tune-run immutability) | AC-08-902 |
| VOY-08-903 | The gate shall remain human-activated and **tuning never auto-passes its own gate** (REJECT-SELF, AC-AG-003): a tuning run can never flip gate status; the activation decision **routes to `07`** (G-03 — this screen renders gate evidence only) | AC-08-903 |
| VOY-08-904 | The human-feedback block shall render a 1–5 stakeholder rating + comment and convert a rated output into a regression case; the agent can never write its own rating | AC-08-904 |
| VOY-08-905 | Every tuning proposal, tuning run, rating and derived case shall write exactly one receipt (actor, lane, before/after, undo handle); undo is a new receipt; policy-store outage disables tuning + feedback writes `fail-closed` | AC-08-905 |
| VOY-08-906 | The scorer dialog shall expose the built-in judge/evaluator set (the 7 built-ins incl. `llm_judge`) and let a human author scorer parameters; custom scorers register via `register_evaluator` (Databricks scorer-dialog match) | AC-08-906 |
| VOY-08-907 | Scorecards shall render explicit **pass/fail** per suite and per case with a computed pass rate — never a bare average score | AC-08-907 |
| VOY-08-908 | Compare shall render **pass-rate deltas** between the two runs (Δ pass rate per suite and per evaluator) with regressions first — in addition to per-case diffs | AC-08-908 |

| AC | Statement |
|---|---|
| AC-08-001 | A run's matrix renders exactly `GET /evals/runs/{id}/metrics` rows — one per case × evaluator — with `score` ∈ [0,1] and explicit `passed`. |
| AC-08-002 | `llm_judge` cells expose the judge's reasoning + verdict JSON in the details drawer; an unreachable judge renders `not-evaluated`, never `pass`. |
| AC-08-003 | Compare+diff lists regressions first, shows expected-vs-actual per differing case, and flags suite mutations between the two runs. |
| AC-08-004 | Cross-tenant suite/run/metric access renders the denial/404 state — never another tenant's data (shipped tenant-scoping contract). |
| AC-08-005 | Model deployment renders `pending-approval` until the `model_deployment` approval resolves; rollback creates a new deployment record (history preserved). |
| AC-08-006 | Feature group statistics and online lookup (`/features/online/{entity_key_value}`) render with fetch timestamps; compute failures show per-feature errors. |
| AC-08-007 | The agent scorecard shows per-agent eval history (CRUCIBLE runs + `/ml/agents/{id}/evaluations`), failure taxonomy buckets, drift alerts and human trust ratings — with trust ratings never writable by an agent. |
| AC-08-008 | Scorecard provenance links each score to run id, case id, evaluator key + params and target label; the two evaluation systems (CRUCIBLE runs vs `AgentEvaluation`) are labeled distinctly until converged. |
| AC-08-009 | Policy-store outage disables gated actions and renders the degraded banner; no run/pass status is optimistically rendered (`09 AC-AG-005` posture). |
| AC-08-901 | The Tune panel renders failing cases with synthetic-data generation and proposed prompt/config adjustments, every element marked `spec-only · gap` until the tuning backend exists. |
| AC-08-902 | `Ejecutar tuning` produces a NEW eval run record (distinct run id, `triggered_by`) — it never mutates the failed run (both runs are immutable evidence) and a fabricated score cannot exist (constructed invariant). |
| AC-08-903 | A tuning run can never flip gate status (tuning never auto-passes its own gate — REJECT-SELF, AC-AG-003): the activation decision routes to `07` (G-03) and an unactivated run renders `gate BLOQUEADO` here as evidence only. |
| AC-08-904 | Stakeholder feedback renders a 1–5 rating + comment and converts a rated output into a regression case (input/expected prefilled); agent writes to the rating surface are hidden and denied `fail-closed`. |
| AC-08-905 | Every tuning proposal, tuning run, rating and derived case writes exactly one receipt (actor, lane, before/after, undo handle); undo is a new receipt; policy-store outage disables tuning + feedback writes with the degraded banner. |
| AC-08-906 | The scorer dialog lists the built-in judge/evaluator set (7 built-ins incl. `llm_judge`) and applies human-authored scorer parameters; a custom scorer renders only after `register_evaluator` registration — no invented scorer keys. |
| AC-08-907 | Scorecards render explicit `PASS`/`FAIL` per suite and per case plus a computed pass rate; a suite with unevaluated cases shows `not-evaluated` and the pass rate never counts it as pass (fail-closed). |
| AC-08-908 | Compare renders the pass-rate delta (Δ per suite, Δ per evaluator) between run A and run B with regressions first, alongside the per-case diff and suite-mutation banner. |

### 14.1 Eval completion (Phase 1.4)
- **AC-08-010** A finished eval run writes a lineage node linking suite, target agent/workflow version, evaluator set and score summary; the suite marking is the declared input of the run's marking facet and a non-least result marking is stored on the run.
- **AC-08-011** The regression gate fails with a named reason when a run's mean per-case score is below the threshold, when a completed run carries no per-case score, or when a baseline comparison drops past the allowed tolerance; a run above threshold within tolerance passes.
- **AC-08-012** Grid-search ranking ranks a suite's completed runs by pass rate or mean score and returns each configuration's per-case breakdown; a run with no per-case metrics is listed unranked with no invented value, and the API refuses unknown metrics or orders with 400.

### 14.2 Model-to-ontology binding (Phase 1.5)
- **AC-08-013** A model binding maps a deployed model version and feature group to an ontology object type target property; materialization serves features, runs batch predictions, writes the property through schema validation with a receipt, and emits lineage from the feature group and model version with the derived marking stored on each prediction value.
- **AC-08-014** Reading an ontology object returns the model-derived property with its model version, computed-at timestamp and lineage run id, marks callers without clearance denied for marked predictions, and refuses cross-tenant access; materialization refuses a model version with no active serving endpoint.
- **AC-08-015** Re-binding to a new model version requires an approved human-decided approval item with self-approval refused, leaves a revision audit trail with receipts, and undo restores the prior object property values in a new run with an inverse receipt that references the original run.
