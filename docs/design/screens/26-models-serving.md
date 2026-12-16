# VOY-26 — Models & Serving · registry · gate CRUCIBLE · endpoints · canary · feature store

**Compliance:** ISO/IEC/IEEE 29148:2018 · ISO 9241-11 · ISO 9241-210 · ISO/IEC 25010:2023 · WCAG 2.2 AA · EN 301 549
**Status:** Screen specification of record (forward screen — UI `spec-only · gap` end-to-end). Honesty
markers used throughout: `live` / `partial` / `spec-only · gap` / `[inferred]` / `[unverified]`, bound
to the code inventory of 2026-12-15. **CRITICAL HONESTY (T-01, code-checked 2026-12-16):** the
model-registry, serving and feature-store routes **ARE mounted and `live`** — `/ml` and `/features`
(`api.add_router("/ml", …)` `("/features", …)`, `apps/core/api.py:80,91`) — so this screen **binds to
those routers** (§9) and proposes **no duplicate `/v1/models` route**. What stays `spec-only · gap`
is the **governed serving plane**: typed-confirm `human-only` deploy-gate enforcement at the service,
the REJECT-SELF service-side compare, canary/traffic-split semantics and the gate→deploy-block wiring
(plus the training plane). The verified spine is the CRUCIBLE evals surface of screen 08 (`live`
`partial`) plus the `/ml` + `/features` routers; the
`research/leading-systems-benchmark.md` §2.1 **MLflow** row (`partial` — "CRUCIBLE evals live;
experiments/feature-store/serving MISSING") is the register gap this screen closes, and the register
wording never overrides the code truth above.
**ID scheme:** requirements `VOY-26-<nnn>`; acceptance `AC-26-<nnn>`.
**Visual contract:** `docs/design/mockups/26-models-serving.html` (source of truth for the UI — every
button, pill and Spanish copy string in this spec is quoted from it).
**Parent docs:** `screens/08-ml-evals.md` (CRUCIBLE gate, two evaluation systems labeled distinctly
AC-08-008) · `screens/20-compute-runtime.md` (cost attribution + gap discipline) ·
`screens/09-governance-lineage.md` (lineage, blast radius) · `screens/14-approvals-inbox.md` +
`screens/15-receipts-ledger.md` · `09-AGENTIC-ADMIN.md` (§8 states, AC-AG-003 REJECT-SELF) ·
`10-FLOWS.md` (J4) · `research/leading-systems-benchmark.md` (§2.1/§2.2/§2.1a) ·
`08-PALANTIR-BENCHMARK.md` (§8 must-clone #3, #11, #12, #13; §9 model-serving A/B `[unverified]`).
**Tokens:** named only — `brand-500` · `surface` · `border` · `tint` · `ok` · `warn` · `danger` ·
`info` · `mono` · `display` · `body`. Raw hex is a gate violation. The LLM behind YACHAQ.AI is
**LLM (configurable, System Settings)** — VOY-UIUX-D-02.

---

## 1. Purpose + user stories

Models & Serving is the **registry-to-production surface** for models: a model registry (name,
versions, stage, lineage to `08-evals` runs, who trained), version detail (metrics, artifacts,
**CRUCIBLE eval gate status**), endpoints/serving (state, traffic split, replicas, latency/error),
a **deploy wizard** (version → endpoint, canary %), **human-only deploy/rollback/retire** with typed
confirm, feature store tables (freshness, owners) and cost per endpoint. The governing asymmetry:
the agent **proposes** deployments and rollbacks and **runs predictions**; flipping traffic,
deploying, rolling back and retiring are typed-confirm, **human-only** — and an agent never approves
its own deploy proposal.

- **US-26-A** *ML engineer:* "As an engineer, I register `churn-features v8`, watch its CRUCIBLE gate
  and lineage, and use the deploy wizard to stage a canary — the deploy button is my typed decision."
- **US-26-B** *Product owner:* "As an owner, I see traffic split, p95/err per endpoint and cost per
  endpoint, and I approve or reject the agent's canary proposal from the shared inbox."
- **US-26-C** *Agent (operator role):* "As an agent with granted `voyant.model.*` tools, I check eval
  gates, run predictions and propose deploys/rollbacks as approval requests — I never flip traffic,
  never deploy and never approve my own proposal (REJECT-SELF)."
- **US-26-D** *Auditor:* "As an auditor, I trace every version from training run to eval gate to
  deploy receipt, and I see honestly that serving endpoints are `spec-only · gap` until the runtime
  lands."

### 1.1 DUAL-DRIVE (VOY-UIUX-D-01) — agent lane / human lane / meeting points

| Lane | Surface on this screen | Powers | Limits |
|---|---|---|---|
| Agent-driven | YACHAQ.AI chat + tool-call cards (`voyant.model.eval.gate` et al., §9) over the same registry, endpoint list and inspector | registers version drafts, reads metrics/gates/lineage, runs predictions (`Predicción`), proposes deployments/rollbacks/retirements as approval requests, proposes canary percentages | **never** deploys, never flips traffic, never rolls back, never retires, never edits feature-store ownership, never approves its own proposal (REJECT-SELF, AC-AG-003); unpermitted tools invisible (fail-closed) |
| Human-driven | Tool-sheet (`Registrar versión` · `Proponer deploy` · `Predicción` · `Rollback` · `Feature store`), registry table, endpoints rows (`Deploy`/`Rollback`), deploy wizard, feature store + cost cards | registers versions, deploys/rolls back/retires with typed confirm, sets traffic split (typed confirm), approves/rejects proposals, owns feature tables, undoes (undo = new receipt) | `human-only` powers labeled as such; every decision receipted; deploy blocked `fail-closed` when the CRUCIBLE gate fails |

**Where the lanes meet:** (1) **the deploy wizard** — the agent fills step 1–3 (version, endpoint,
canary %) and the result lands as a `pending-approval` request; the human presses `Deploy` behind a
typed confirm, or `Aplicar` on the inspector proposal — `Approve` is hidden for the requesting
principal (REJECT-SELF enforced twice, `09` AC-AG-003). (2) **the eval gate** — both lanes read the
same CRUCIBLE verdict; a `FAIL` blocks *both* lanes `fail-closed` ("deploy bloqueado fail-closed").
(3) **shared receipts** — registrations, deploys, traffic changes, rollbacks and predictions all
land in the one ledger (15) with `audit_id`, actor and lane. VOY-UIUX-D-02 applies: lane labels,
never model labels.

### 1.2 Requirement register (shall)

| ID | Requirement (shall) | AC |
|---|---|---|
| VOY-26-001 | The model registry shall render name, versions, stage, lineage to `08-evals` runs and who trained each version (human/agent provenance) | AC-26-001 |
| VOY-26-002 | Version detail shall render metrics, artifacts list and CRUCIBLE eval gate status; a `FAIL` gate blocks deploy `fail-closed` | AC-26-002 |
| VOY-26-003 | Endpoints shall render state, traffic split, replicas and latency/error — or `unavailable`, never fabricated | AC-26-003 |
| VOY-26-004 | The deploy wizard shall run version → endpoint → canary % as a proposal-first flow with an observation window | AC-26-004 |
| VOY-26-005 | **Deploy · rollback · retire are `human-only`** with typed confirm; the agent's equivalent is a proposal only | AC-26-005 |
| VOY-26-006 | **Traffic split changes are `human-only`** with typed confirm (canary % included) | AC-26-006 |
| VOY-26-007 | Feature store tables shall render freshness and owners; `STALE` renders as text, never green-by-default | AC-26-007 |
| VOY-26-008 | Cost per endpoint shall render per endpoint per day from verified feeds only, linked to budgets (12) | AC-26-008 |
| VOY-26-009 | The agent may propose deployments/rollbacks/retirements as approval requests and run predictions — never execute them | AC-26-009 |
| VOY-26-010 | REJECT-SELF shall be enforced twice for deploy proposals: affordance hidden for the requester (AC-AG-003) and service DENY `fail-closed` | AC-26-010 |
| VOY-26-011 | Every mutating action shall write exactly one receipt (actor, lane, before/after, undo handle); undo is a new receipt (forward-only) | AC-26-011 |
| VOY-26-012 | The screen shall enforce tenant binding, label every unverified claim (`spec-only · gap` / `[inferred]` / `[unverified]`) and carry no model-branding string (VOY-UIUX-D-02) | AC-26-012 |
| VOY-26-013 | The typed-confirm `human-only` deploy gate (VOY-26-005) shall be THE canonical deploy gate of record — consumed by 08, with no second deploy gate specified anywhere; the gate→deploy-block enforcement is `spec-only · gap` until the service wiring ships | AC-26-013 |
| VOY-26-901 | A **Training runs** panel shall list fine-tune jobs (base version, dataset ref, status, metrics → candidate version) — `spec-only · gap` while no training backend is mounted | AC-26-901 |
| VOY-26-902 | Candidate versions produced by training runs shall flow into the registry with the CRUCIBLE gate **pending** — never auto-pass, never auto-promote | AC-26-902 |
| VOY-26-903 | **Start-training is a proposal → human approves** (`human-only` gate, typed confirm); the agent's equivalent is a proposal only | AC-26-903 |
| VOY-26-904 | REJECT-SELF shall apply to training runs: the agent never approves its own training proposal (affordance hidden + service DENY `fail-closed`) | AC-26-904 |
| VOY-26-905 | Every training proposal, approval and run completion shall write exactly one receipt (actor, lane, before/after, undo handle); undo is a new receipt | AC-26-905 |

## 2. High-fidelity annotated mock (from `26-models-serving.html`)

```
┌────────────────────────────────────────────────────────────────────────────────────┐
│ A TOP BAR · Models & Serving · [Menú][Inspector][YACHAQ.AI] 🔔 (MR ▾)              │
├──────────────┬───────────────────────────────────────────────────┬─────────────────┤
│ B SHELL NAV  │ C KPI · 7 modelos (23 versiones) · 3 endpoints ·   │ I INSPECTOR ·   │
│  Operations  │   gate 6/7 PASS · 142.00 USD/día                  │  versión        │
│  Sources     │─────────────────────────────────────────────────────│ churn-features  │
│  SQL · Onto  │ D MODEL REGISTRY (tabla) · modelo · versión ·     │  v8 · staging   │
│  Pipelines   │   stage · eval gate (PASS 0.87 · FAIL 0.71) ·     │ métricas auc    │
│  Scraper     │   entrenado por (humano / agente draft)            │  0.88 · f1 0.81 │
│  Agents(3)   │─────────────────────────────────────────────────────│ artifacts ·     │
│  Receipts    │ E ENDPOINTS · ep-churn-prod RUNNING [Deploy] ·     │  gate PASS      │
│  Evals ◄     │   ep-churn-canary CANARY [Rollback] ·              │  lineage 08 ·   │
│  Governance  │   ep-doc-extract RUNNING [Deploy]                  │  entrenado por  │
│  Admin       │─────────────────────────────────────────────────────│─────────────────│
│  (status OK) │ F TRAFFIC SPLIT · estable v7 90% [bar] ·           │ Proposal ·      │
│              │   canary v8 10% [bar] · política human-only        │  agent-drafted  │
│              │─────────────────────────────────────────────────────│  canary 10% PEND│
│              │ G DEPLOY WIZARD · 1 versión · 2 endpoint ·         │  rollback PEND  │
│              │   3 canary 10% · [Proponer deploy] [Deploy]        │  [Aplicar]      │
│              │   deploy/rollback/retire = human-only typed        │  [Rechazar]     │
│              │─────────────────────────────────────────────────────│ RECEIPT REJECT- │
│              │ H FEATURE STORE (tabla) · frescura · owner ·      │  SELF · deploy  │
│              │   estado (OK · STALE honestos)                     │  = typed humano │
│              │─────────────────────────────────────────────────────│                 │
│              │ J COSTO POR ENDPOINT · hoy · [bar] por endpoint    │                 │
├──────────────┴─────────────────────────────────────────────────────┴─────────────────┤
│ K TOOL-SHEET · [Registrar versión] [Proponer deploy] [Predicción] [Rollback]         │
│                [Feature store]                                                        │
│ L OVERLAYS · YACHAQ.AI chat (voyant.model.eval.gate + RECEIPT) · Inbox (Approve/…)    │
└────────────────────────────────────────────────────────────────────────────────────┘
```

## 3. Layout regions (→ tokens, by name only)

| Region | Purpose | Geometry / tokens |
|---|---|---|
| A Shell top bar | Title (`display`), subtitle (`mono`), 3 pane toggles, Inbox bell, userchip | `surface`, `border`; title `display` |
| B Shell nav | Global navigation (shipped sidebar), `Evals` active for this screen | `surface`, `border`, active item `brand-500` + `tint` |
| C KPI strip | 4 tiles: modelos/versiones, endpoints (1 canary 10%), eval gate 6/7, USD/día | `surface` tiles, values `display`, detail `body`/`mono`; `warn` on the failing-gate tile |
| D Model registry table | Per version: model (`mono`), version, stage, gate pill (`PASS 0.87`/`FAIL 0.71`), trained-by provenance | `dtable` in `surface`; gate = icon + text, never color alone |
| E Endpoints list | Row per endpoint: state pill, version + traffic %, replicas, p95/err line, `Deploy`/`Rollback` | `surface` rows; pills `ok` RUNNING · `warn` CANARY; destructive `danger` |
| F Traffic split card | estable/canary rows with % + replicas + p95, proportional bars, policy line (`human-only`) | `surface`; bars `brand-500` with numeric text beside (never bar-only) |
| G Deploy wizard card | 3 steps (versión → endpoint → canary %), `Proponer deploy` + `Deploy`, human-only note | `surface`; steps `mono`; `PENDING` proposal pill `warn` |
| H Feature store table | Tabla · frescura · owner · estado (`OK`/`STALE`) | `dtable` in `surface`; `warn` STALE as text |
| J Cost per endpoint | Per-endpoint USD/day rows + proportional bars | `surface`; values `mono`; numeric text beside every bar |
| I Inspector | Selected version: metrics, artifacts, gate + lineage + trained-by + proposals (`Aplicar`/`Rechazar`) + receipt strip | `surface`, key-values `body`/`mono`; proposals `warn` `PENDING` |
| K Tool-sheet | Five screen tools + collapse; "YACHAQ.AI drives the same tools via J4" | bottom sheet `surface`; buttons `border` secondary; destructive last |
| L Overlays | YACHAQ.AI chat + Inbox (shared controls) | `zIndex.modal`, `role="dialog"` pattern |

## 4. Button register (every control in the visual contract)

Columns: label exactly as in the mock · icon · states · click behavior → state change ·
permission · receipt · undo.

### 4.1 Tool-sheet (screen tools)

| Label | Icon | States | Click behavior → state change | Permission | Receipt | Undo |
|---|---|---|---|---|---|---|
| `Registrar versión` | `add` | enabled for ML roles; disabled `degraded` | Opens the version form (§5); registers a version with metrics + artifacts + lineage to its `08-evals` run | `write:models` | `model.registered` | `Undo = deprecate version` (new receipt) |
| `Proponer deploy` | `task_alt` | enabled for both lanes; the agent's press lands as a **proposal**, never an execution | Fills the deploy wizard (§5) and emits a `pending-approval` request | proposal (any lane) | `model.deploy.proposed` | `Undo = withdraw proposal` (new receipt) |
| `Predicción` | `speed` | enabled on any served version | Runs a read-only prediction against the selected endpoint/version | `read:models` / granted `voyant.model.predict` | `model.predict` (read receipt) | n/a |
| `Rollback` | `rollback` | **human-only**; typed confirm (`ROLLBACK <endpoint>` shown, never guessed) | Rolls the endpoint back to the previous version; traffic split is restored from the deploy receipt | **human-only** | `model.rolled_back` | `Undo = redeploy previous version` (new receipt) |
| `Feature store` | `hub` | always enabled | Opens the feature store panel (§5): tables, freshness, owners | `read:models` | none (read) | n/a |
| sheet collapse | `keyboard_arrow_down` | always enabled | Collapses the tool-sheet to its handle | any | none | n/a |

### 4.2 Endpoint rows · deploy wizard

| Label | Icon | States | Click behavior → state change | Permission | Receipt | Undo |
|---|---|---|---|---|---|---|
| `Deploy` (ep-churn-prod row) | `rocket_launch` | disabled `fail-closed` when the chosen version's gate is `FAIL`; typed confirm | Opens the deploy wizard bound to this endpoint; execution is `human-only` | **human-only** (`write:models`) | `model.deployed` | `Undo = Rollback` (new receipt) |
| `Rollback` (ep-churn-canary row) | `rollback` | **human-only**; typed confirm | Rolls the canary endpoint to its previous version (mock state: canary 10% → previous stable) | **human-only** | `model.rolled_back` | `Undo = redeploy` (new receipt) |
| `Deploy` (ep-doc-extract row) | `rocket_launch` | same as above; gate of `doc-extract v2` is `FAIL 0.71` → **blocked fail-closed** | Renders the block reason in text ("deploy bloqueado fail-closed · revisa 08") | **human-only** | `model.deploy.denied` (fail-closed receipt) | n/a |
| `Proponer deploy` (wizard) | `task_alt` | enabled in both lanes | Emits/updates the deploy proposal (version · endpoint · canary %) as `pending-approval` | proposal | `model.deploy.proposed` | `Undo = withdraw proposal` |
| `Deploy` (wizard) | `rocket_launch` | **human-only**; typed confirm; hidden for the requesting agent (REJECT-SELF) | Executes deploy + canary split after the human gate | **human-only** | `model.deployed` + `model.traffic_changed` | `Undo = Rollback` |

### 4.3 Inspector (proposals) · inbox · shell chrome

| Label | Icon | States | Click behavior → state change | Permission | Receipt | Undo |
|---|---|---|---|---|---|---|
| `Aplicar` (deploy v8 canary 10% · rollback canary a v7) | `task_alt` | **hidden** when actor == requester (REJECT-SELF); disabled `degraded`/gate `FAIL` | Applies the proposal via the same typed-confirm path as `Deploy`/`Rollback` | human, not the requester | `model.deployed` / `model.rolled_back` | `Undo = Rollback` (new receipt) |
| `Rechazar` (proposal) | `close` | enabled for deciders; hidden for the proposing agent | Marks proposal `REJECTED` with reason; drafts are never deleted silently | human Admin/Operator | `model.deploy.rejected` | `Undo = re-open draft` (new receipt) |
| `Colapsar inspector` | `chevron_right` | always enabled | Collapses/restores the detail panel | any | none | n/a |
| `Approve` (inbox: Deploy request · Retire request) | `task_alt` | **hidden** when actor == requester (AC-AG-003) | Same decisions as wizard `Deploy` / retire (`human-only`, typed confirm) from the shared inbox (14) | human, not the requester | `model.deployed` / `model.retired` | `Undo = Rollback` / `Undo = redeploy` |
| `Reject` (inbox items) | `close` | enabled for deciders | Rejects with reason → `model.deploy.rejected` | human Admin/Operator | `model.deploy.rejected` | `Undo = re-open draft` |
| `Open` (inbox mention) | `open_in_new` | always enabled | Deep-links the version thread; no mutation | any | none | n/a |
| Inbox minimize / close · chat minimize / maximize / close · `Menú` · `Inspector` · `YACHAQ.AI` · bell · userchip · `Colapsar menú` · send · `agent-fab` | shell chrome | always enabled | Shell law `00`: panes toggle, overlays open/close, composer sends prompt (tool calls grant-gated) | any | per action | per action |

### 4.4 Training runs panel ★ (`spec-only · gap`)

| Label | Icon | States | Click behavior → state change | Permission | Receipt | Undo |
|---|---|---|---|---|---|---|
| `Proponer entrenamiento` | `model_training` | enabled for both lanes; the agent's press lands as a **proposal**, never a launch | Fills the training proposal (base version · dataset ref · budget) and emits a `pending-approval` request | proposal (any lane) | `model.training.proposed` | `Undo = withdraw proposal` (new receipt) |
| `Aprobar` (training proposal) | `task_alt` | **human-only**; typed confirm; **hidden** when actor == requester (REJECT-SELF) | Launches the fine-tune job after the human gate; the run row renders status + metrics → candidate version | **human-only** (`write:models`) | `model.training.approved` + `model.training.completed` | `Undo = cancel run` (new receipt) |
| `Rechazar` (training proposal) | `close` | enabled for deciders; hidden for the proposing agent | Marks the proposal `REJECTED` with reason; drafts are never deleted silently | human Admin/ML engineer | `model.training.rejected` | `Undo = re-open draft` (new receipt) |
| `Ver métricas` | `query_stats` | enabled on completed runs | Opens run metrics + candidate version (gate `pending`) in the inspector — read-only | `read:models` | none (read) | n/a |

## 5. Forms & inspector fields

**Version form (`Registrar versión`):** `model` (`churn-features`) · `version` (`v8`) · `stage`
(development · staging · production — production entry is by deploy only) · `metrics` (`auc 0.88 ·
f1 0.81 · precision 0.79`) · `artifacts` (`model.bin · features.json · card.md`) · `lineage`
(`run-2026-12-14-03` in 08-evals · dataset `facturas_ec` · feature `fs.customer_30d`) · `trained by`
(`agente draft · entrenamiento humano`). **Deploy wizard:** `paso 1` versión (`v8 · gate CRUCIBLE
PASS 0.88`) · `paso 2` endpoint (`ep-churn-prod · réplicas 3 → 4`) · `paso 3` canary (`10% · ventana
de observación 24h`) · `Proponer deploy` (proposal) · `Deploy` (**human-only**, typed confirm).
**Traffic split rows:** `estable` (`v7 · 90% · 3 réplicas · p95 118ms`) · `canary` (`v8 · 10% · 1
réplica · p95 131ms`) · `política` (`cambio de tráfico human-only · typed confirm`). **Feature store
table:** `Tabla` (`fs.customer_30d` · `fs.price_ec_daily` · `fs.doc_entities`) · `Frescura` (`2 h` ·
`26 h` · `12 min`) · `Owner` (`equipo datos` · `María Ruiz` · `equipo ML`) · `Estado` (`OK`/`STALE`).
**Cost card:** `ep-churn-prod 84.20 USD/día · 3 réplicas · 59%` · `ep-doc-extract 41.10 USD/día ·
29%` · `ep-churn-canary 16.70 USD/día · 12%` — sums only verified feeds, else `unavailable`.
**Inspector (selected `churn-features v8`):** `métricas` · `artifacts` · `eval gate`
(`CRUCIBLE PASS 0.88 ≥ 0.85 · run-2026-12-14-03`) · `lineage` · `entrenado por`. **Proposal rows:**
`deploy v8 canary 10%` (impact `ventana 24h · rollback listo`) · `rollback canary a v7` (condition
`si err supera 0.5% en 24h`). **Receipt strip (quoted):** "propuesta de deploy · REJECT-SELF ·
deploy, rollback y retire son typed-confirm human-only". Model names here are **data artifacts**
(our registry entries), never LLM brands (VOY-UIUX-D-02). **Training run row ★ (`spec-only · gap`):**
job id (`ft-310`) · base version (`churn-features v7`) · dataset ref (`facturas_ec`) · status
(`QUEUED`/`RUNNING`/`COMPLETED`/`FAILED`) · metrics → candidate version (`auc +0.02 → v9 candidata`,
gate **pending`)**. `Ejecutar`/`Aprobar entrenamiento` proposal fields: base version, dataset ref,
budget (`4h`), expected metrics `[inferred]`.

## 6. State matrix (all nine states per `09 §8`)

| State | Rendering rule |
|---|---|
| **empty** | No models yet: editorial voice (`display` italic): "Sin modelos todavía — registra una versión o deja que el agente proponga un deploy." + `Registrar versión`; endpoint/cost cards render honest zeros with a `no data` note |
| **loading** | Skeleton rows/bars (`surface` + `tint` shimmer) + `aria-live="polite"`; latency values render neutral until the feed answers — never a fake p95 |
| **partial** | A failed cost or latency feed renders its row `unavailable` + last-success timestamp; registry rows still render; KPI strip never blanks entirely |
| **error** | Prediction errors render reason + request id + retry; a failed deploy renders its step and rolls the wizard back to review |
| **permission-denied (403/401)** | Hard denial card: reason (`write:models` / tenant binding), request id, "no data shown"; JWT↔`X-Tenant-ID` mismatch → 403 card citing `tenant-binding` |
| **degraded (policy-store down)** | Fail-closed banner `warn`: "Governance unavailable — deploy, rollback, retire and traffic changes are denied"; proposals stop landing as approvable |
| **gate-blocked** | A version with `FAIL` gate (mock: `doc-extract v2 · FAIL 0.71`) renders `deploy bloqueado fail-closed · revisa 08` — for **both** lanes, no override, no silent retry |
| **pending-approval** | Deploy/rollback/retire proposals carry the chip + Approvals (14) link; timeout → `expired` receipt back to draft — never auto-deployed |
| **offline / stale** | Endpoint metrics drop → `Offline`/`stale` badge within `motion.duration.slow`, mutating buttons disabled; `STALE` feature tables (mock: `fs.price_ec_daily · 26 h`) stay `STALE` — stale ≠ green |

**Version lifecycle (flow states):** `registered` → `staging` (gate PASS required) →
`pending-approval` (deploy proposal) → `canary x%` → `production` / `rolled back` / `retired`.
A `FAIL` gate freezes the lifecycle `fail-closed`; nothing auto-promotes.

## 7. Permission & tenant matrix

| Action | Admin | Operator | ML engineer | Viewer | Agent (API principal) |
|---|---|---|---|---|---|
| View registry, endpoints, feature store, cost | ✔ | ✔ | ✔ (own tenant) | ✔ masked | ✔ granted tools (`read`) |
| `Registrar versión` | ✔ | ✔ | ✔ | ✖ | ✔ **draft only** (proposal) |
| `Predicción` (read-only predict) | ✔ | ✔ | ✔ | ✖ | ✔ via granted `voyant.model.predict` |
| `Proponer deploy` / `Rollback` proposal | ✔ | ✔ | ✔ | ✖ | ✔ **proposal only** |
| Execute `Deploy` | ✔ **typed confirm** | ✔ typed confirm | ✔ typed confirm | ✖ | ✖ **never** (`human-only`) |
| Execute `Rollback` / retire | ✔ **typed confirm** | ✔ typed confirm | ✖ | ✖ | ✖ **never** (`human-only`) |
| Change traffic split (canary %) | ✔ **typed confirm** | ✖ | ✖ | ✖ | ✖ **never** (`human-only`) |
| `Aplicar` proposal | ✔ **if not the requester** (REJECT-SELF) | ✔ same rule | ✔ same rule | ✖ | ✖ **never** (AC-AG-003) |
| Feature store owner change | ✔ | ✖ | ✖ | ✖ | ✖ never |
| Bind credentials / model-store secrets | **human-only** (`09 §6`) | ✖ | ✖ | ✖ | ✖ never sees secrets |

Tenant rule: every route tenant-scoped (`X-Tenant-ID` ↔ JWT; mismatch 403). Cross-tenant model or
endpoint ids → 404/403, never a leak. Row actions a principal may not perform are **hidden, never
disabled**. A `FAIL` eval gate is enforced at the service (`fail-closed`) regardless of role.

## 8. AGENT CONTRACT (this screen)

- **Tools invocable here (all names `[unverified] · pinned at implementation` from
  `GET /mcp-gateway/tools/list`):** `voyant.model.eval.gate`, `voyant.model.register`,
  `voyant.model.predict`, `voyant.model.deploy.propose`, `voyant.model.rollback.propose`,
  `voyant.inbox.list`, `voyant.receipts.get`. The mockup transcript pins `voyant.model.eval.gate`.
  Unpermitted tools are **invisible** (fail-closed, `09 §1`).
- **Powers (exhaustive):** read metrics/gates/lineage; register version drafts; run read-only
  predictions; propose deploy / rollback / retire with canary % and estimated impact; read cost.
- **Limits (exhaustive, fail-closed):** never executes deploy/rollback/retire; never changes traffic
  split; never overrides a `FAIL` eval gate; never edits feature-store ownership; never approves its
  own proposal (REJECT-SELF); never binds credentials; DENY is terminal per call.
- **Eval-gate rule (normative):** CRUCIBLE verdicts are the deploy precondition for **both** lanes
  (`08`); where quality evidence surfaces, CRUCIBLE runs and `AgentEvaluation` stay labeled
  distinctly (`08` AC-08-008) — never merged into one score.
- **Receipts:** every gateway invocation returns `audit_id`; registration, proposal, deploy, traffic
  change, rollback, retire and read-prediction receipts all write to the shared ledger (15). Undo is
  always a new receipt (e.g. `undo = rollback as new receipt`).
- **Provenance + VOY-UIUX-D-02:** proposals render lane + actor (`agent-drafted`, REJECT-SELF note);
  LLM-dependent labels read "LLM (configurable, System Settings)" — never a model name.

## 9. API bindings + GAP REGISTER (do NOT invent verified endpoints)

**Registry, serving and feature-store routes ARE mounted and `live` (T-01, code-checked 2026-12-16):**
`api.add_router("/ml", ml_router)` and `api.add_router("/features", features_router)`
(`apps/core/api.py:80,91`). This screen **binds to those routers** and proposes **no duplicate
`/v1/models` mount**. Only the governed-plane semantics without a route remain proposed rows,
`spec-only · gap`:

| Mount | Routes | Status | Used by |
|---|---|---|---|
| `/ml` (registry) | GET `/models` `/models/{id}` `/models/{id}/versions`; POST `/models` `/models/{id}/versions`; POST `/model-versions/{vid}/stage` | `live` | Registry table, `Registrar versión`, stage moves, inspector |
| `/ml` (serving) | GET `/endpoints` `/endpoints/{id}/metrics` `/deployments/{id}/metrics`; POST `/models/{id}/deploy` `/deployments/{id}/rollback` `/predict/{endpoint}` `/predict-batch/{endpoint}` | `live` routes — governed enforcement `spec-only · gap` (gap register) | Endpoints list, deploy wizard, `Rollback`, `Predicción`, agent predictions |
| `/features` (feature store) | GET `/groups` `/groups/{id}` `/groups/{id}/statistics` `/query` `/online/{key}`; POST `/groups` `/compute` `/sensor-readings` | `live` | Feature store table, group statistics |
| traffic split · retire | POST `/endpoints/{id}/traffic`; POST `/endpoints/{id}/retire` | `spec-only · gap` (both **human-only** when proposed) | Traffic split, `Retirar` |
| cost per endpoint | GET cost-by-endpoint feed | `spec-only · gap` | Cost per endpoint card |
| training runs | GET/POST `/models/training/runs` (§4.4 proposed mount) | `spec-only · gap` | Training runs panel |
| MCP gateway | `voyant.model.*` (§8) | `[unverified] · pinned at implementation` | Agent lane tool-calls (`voyant.model.eval.gate` in the mockup) |
| Governance | `/approvals` `/audit` `/v1/auth` `/governance/quotas*` | `live` (governance spine) | Approval gate, receipts, REJECT-SELF actor compare, budget links |
| Evals | `08-evals` CRUCIBLE runs (screen 08) | `live` `partial` (evals surface) | Gate status + lineage anchor — the one verified spine on this screen |

**Gap register (honest):**
- **Registry/serving/feature-store routes are `live` (T-01)** — the gap is the **governed serving
  plane**, not the mounts: typed-confirm `human-only` deploy-gate enforcement at the service, the
  REJECT-SELF service-side compare, traffic-split/retire routes and the gate→deploy-block wiring are
  `spec-only · gap`. Mockup figures (142.00 USD/día · p95 118ms · err 0.2% · auc 0.88) are
  **illustrative** and must render `unavailable`/`unknown` from a verified feed (AC-26-003/008). The
  §2.1 MLflow register row ("experiments/feature-store/serving MISSING") predates the mounted
  routers and never overrides the code truth above.
- **Traffic split / A/B `spec-only · gap`:** `08-PALANTIR-BENCHMARK.md` §9 records "Model Serving
  A/B & traffic split" as `[unverified]` there with the instruction "Do not clone blind" — we spec
  our own canary contract and mark enforcement `spec-only · gap`.
- **CRUCIBLE gate thresholds** (`PASS 0.88 ≥ 0.85`) `[inferred]` — threshold configuration lives in
  08; the binding of gate → deploy-block is `spec-only · gap` until the governed serving plane
  ships.
- **Canonical deploy gate (T-01):** the typed-confirm `human-only` deploy gate of VOY-26-005 is THE
  canonical deploy gate of record — screen 08 consumes it and no second deploy gate is specified
  anywhere (VOY-26-013). Until the service-side enforcement ships, any claim that the gate is
  "enforced API-side" is false and must carry `spec-only · gap`.
- **Feature store freshness/owners** are contract rendering `spec-only · gap`; `STALE` thresholds
  `[inferred]` (26 h vs 24 h window shown illustratively).
- **Latency/error sparkline** rendering `[inferred]`; the mockup shows bars + numeric text (no
  fabricated series).
- **Who-trained provenance** (`agente draft · entrenado humano`) is designed-forward `[inferred]`;
  the verified product records receipts, not training runs.
- **Training runs panel `spec-only · gap`:** fine-tune jobs have no mounted route — the whole panel is
  a proposed contract (proposed mount `/v1/models/training`: GET `/runs`, POST `/runs` proposal,
  POST `/runs/{id}/approve|reject` human-gated); mockup figures (`ft-310` · `auc +0.02`) are
  **illustrative** and must render `unavailable`/`unknown` from a verified feed (AC-26-901).

## 10. Honesty register

| Claim in UI/spec | Marker | Note |
|---|---|---|
| Registry rows, versions, stages | routes `live` (`/ml/models*`) · unverified feed values `spec-only · gap` | bind to the mounted registry router; render `unavailable` at runtime when a feed is dark |
| Metrics (auc 0.88 · f1 0.81) + artifacts | `spec-only · gap` | illustrative; real values only from verified runs |
| CRUCIBLE `PASS 0.88 ≥ 0.85` | gate surface `live` `partial` (08) · threshold binding `[inferred]` | evals exist; deploy-block wiring is proposed |
| Endpoint state/split/replicas/p95/err | routes `live` (`/ml/endpoints*`) · split/replicas semantics `spec-only · gap` | traffic split + governed plane not shipped; honest `unavailable` when dark |
| Traffic split A/B semantics | `spec-only · gap` | Palantir §9 "do not clone blind" `[unverified]` — our contract is ours |
| Cost per endpoint (84.20 USD/día …) | `spec-only · gap` | illustrative; feed failure → `unavailable` (N-02) |
| Feature store freshness/owners | routes `live` (`/features/groups*`) · freshness/owner contract `spec-only · gap` | statistics render from live routes; freshness/owner rendering is contract |
| Deploy/rollback/retire enforcement | `spec-only · gap` (service) + `human-only` (design) | designed gate; runtime wiring pinned at implementation |
| "entrenado por agente draft · entrenamiento humano" | `[inferred]` | provenance design; never a model brand (VOY-UIUX-D-02) |
| Training runs panel (ft-310 · base version · dataset ref · metrics → candidata) | `spec-only · gap` | no training backend verified; mockup figures illustrative |
| Candidate version auto-promotion | never — designed prohibition | candidates enter the registry with gate `pending`; nothing auto-promotes (fail-closed) |

## 11. Benchmark traceability + why-we-differ

| Requirement ID | Screen surface | Benchmark anchor | Why we differ |
|---|---|---|---|
| VOY-26-001/002 | Registry + version detail + CRUCIBLE gate | `research/leading-systems-benchmark.md` §2.1 **"MLflow experiments · model serving · feature store"** — status `partial` — "CRUCIBLE evals live; experiments/feature-store/serving MISSING" (action: RDP) + §2.2 "Experiments / evals before deploy — MLflow-class (partial) · registry/serving MISSING" — CLONE target | We render lineage to `08-evals` runs and who trained each version; a `FAIL` gate blocks deploy for humans too — the gate is not advisory |
| VOY-26-004/005 | Deploy wizard + human-only deploy/rollback/retire | `08-PALANTIR-BENCHMARK.md` §8 **#11** publishing/versioning + changelog diffs — CLONE | Deploy is a typed-confirm human act with undo = rollback as a **new** receipt; the agent's wizard output is a proposal, never an execution |
| VOY-26-009/010 | Agent proposals + REJECT-SELF | `08-PALANTIR-BENCHMARK.md` §8 **#12** typed agent tool picker + confirm-before-write + citations — CLONE+AGENTIC | Every agent deploy/rollback arrives as an approval request with impact + window; REJECT-SELF blocks self-approval twice (affordance hidden + service DENY) |
| VOY-26-002 | Eval gate before deploy | `08-PALANTIR-BENCHMARK.md` §8 **#13** eval suites with thresholds + multi-target compare + diff; §9 "No hard eval-gated deployment in Palantir — verified absence" — **EXCEED** | CRUCIBLE is a hard precondition for serving promotion — the benchmark records this as absent everywhere else |
| VOY-26-006 | Traffic split / canary | `08-PALANTIR-BENCHMARK.md` §9 "Model Serving A/B & traffic split `[unverified]` — Do not clone blind" | We spec our own canary contract, `human-only`, and honestly mark enforcement `spec-only · gap` |
| VOY-26-007/008 | Feature store freshness + cost per endpoint | §2.1 "MLflow … feature store" (MISSING) + §2.1 "Budgets & cluster policies" (`partial`) — CLONE | `STALE` never renders green; cost rows fail honest (`unavailable`) and link to budgets (12) |
| VOY-26-011 | Receipts + undo = new receipt | `08-PALANTIR-BENCHMARK.md` §8 **#3** action types spine (undo + action log) + §4 exceed matrix — EXCEED | Every deploy/rollback/retire/traffic change is a forward-only receipt; rollback is recorded as an inverse receipt, never a rewrite |
| VOY-26-901/902 | Training runs panel + candidate versions into the registry | `research/leading-systems-benchmark.md` §2.1 **"MLflow experiments · model serving · feature store"** — the full-MLOps-lifecycle **Model Training** class (`partial` — "CRUCIBLE evals live; experiments/feature-store/serving MISSING") + §2.1a **Agent Bricks** row ("registry/training panels `spec-only`") — CLONE target | Training starts as a proposal behind a **human-only** gate (REJECT-SELF); candidates land in the registry with the CRUCIBLE gate **pending** — training evidence is receipted, never auto-promoted (VOY-26-903/904/905) |

**Where Voyant exceeds:** eval-gated promotion (recorded as a verified absence in the benchmark),
REJECT-SELF on deploy proposals, human-only traffic moves with typed confirm, forward-only receipts
with undo-by-new-receipt, and honest `spec-only · gap` labels on the governed serving plane. MLflow
registers and serves; Voyant gates who may promote what, and proves it.

## 12. Flows — `VOY-DESIGN-10` J4 dual-drive + Mermaid

**(a) COMPLETE ACTION FLOWCHART** — every §4 button → decisions → `human-only` gates → `fail-closed`
branches → named receipt writes:

```mermaid
flowchart TD
  E1[Entry - tool-sheet tools] --> MS[Models and Serving screen]
  E2[Entry - registry and endpoint rows] --> MS
  E3[Entry - inspector proposals] --> MS
  E4[Entry - inbox bell overlay] --> MS
  E5[Entry - agent chat YACHAQ] --> MS
  E6[Entry - shell chrome - panes toggle - no receipt] --> MS
  MS --> RV[Registrar versión - form]
  RV --> RVV{Eval gate verdict}
  RVV -->|PASS| RVR[Version registered staging - receipt model.registered - undo = deprecate]
  RVV -->|FAIL| RVF[Gate blocked fail-closed - receipt model.registered - no deploy path]
  MS --> PD[Proponer deploy - wizard steps]
  PD --> PDS[Version selected - endpoint selected - canary percent]
  PDS --> PG{Eval gate verdict}
  PG -->|FAIL| PGB[Deploy blocked fail-closed - no override]
  PG -->|PASS| PGP[Proposal pending-approval - receipt model.deploy.proposed]
  PGP --> PR{Actor == requester}
  PR -->|yes| HD[Approve hidden - REJECT-SELF - service DENY fail-closed]
  PR -->|no| PDD{Human decision}
  PDD -->|Aplicar or Deploy| PDE{HUMAN ONLY typed confirm}
  PDD -->|Rechazar| PDJ[Proposal rejected - receipt model.deploy.rejected - draft kept]
  PDE -->|confirm| PDX[Deployed - traffic split applied - receipt model.deployed + model.traffic_changed]
  PDE -->|cancel| MS
  PDX --> UNDO[Undo = Rollback as new receipt]
  MS --> DP[Deploy - endpoint row]
  DP --> PD
  MS --> RB[Rollback - tool or endpoint row]
  RB --> RBG{HUMAN ONLY typed confirm ROLLBACK endpoint}
  RBG -->|cancel| MS
  RBG -->|confirm| RBR[Rolled back to previous version - receipt model.rolled_back]
  RBR --> UNDO2[Undo = redeploy as new receipt]
  MS --> RT[Retire request - inbox]
  RT --> RTG{HUMAN ONLY typed confirm}
  RTG -->|agent call| RTD[DENY fail-closed - retire is human-only]
  RTG -->|human confirm| RTR[Endpoint retired - receipt model.retired]
  MS --> PR2[Predicción - tool]
  PR2 --> PRV{Policy check}
  PRV -->|DENY| PRD[Denial receipt - no prediction returned]
  PRV -->|ALLOW| PRR[Prediction rendered - receipt model.predict - read only]
  MS --> FS[Feature store panel]
  FS --> FSR[Tables - freshness - owners - STALE rendered as text]
  MS --> CP[Cost per endpoint view]
  CP --> CPV{Verified cost feed}
  CPV -->|fail| CPU[unavailable + last-success timestamp]
  CPV -->|ok| CPR[Rows per endpoint - budget link 12]
  MS --> IA[Inbox Approve Reject Open]
  IA --> IV{Decision}
  IV -->|Approve| PDE
  IV -->|Reject| PDJ
  IV -->|Open| MS
  MS --> TR[Training runs panel - spec-only gap]
  TR --> TRP[Proponer entrenamiento - base version + dataset ref]
  TRP --> TRQ[Proposal pending-approval - receipt model.training.proposed]
  TRQ --> TRA{Actor == requester}
  TRA -->|yes| TRH[Approve hidden - REJECT-SELF - service DENY fail-closed]
  TRA -->|no| TRD{HUMAN ONLY typed confirm}
  TRD -->|confirm| TRR[Training run started - receipt model.training.approved]
  TRD -->|cancel| MS
  TRR --> TRC{Run completes}
  TRC -->|FAILED| TRF[Failure receipt - no candidate version]
  TRC -->|COMPLETED| TRV[Candidate version - registry - gate pending]
  TRV --> RVV
  TRQ --> L
  TRR --> L
  TRF --> L
  PGP --> L[Shared ledger 15]
  RVR --> L
  PDX --> L
  RBR --> L
  RTR --> L
  PRR --> L
  MS -.-> DEG[Degraded policy store - deploy rollback retire traffic denied fail-closed]
  MS -.-> TEN[JWT vs X-Tenant-ID mismatch - hard 403 card]
  MS -.-> OFL[Offline - mutating controls disabled - metrics stale]
```

**(b) AGENT-LANE** (YACHAQ.AI proposes a canary deploy):

```mermaid
sequenceDiagram
  autonumber
  actor AG as Agent (granted tools)
  participant UI as Screen 26
  participant GW as MCP gateway
  participant EV as CRUCIBLE evals (08)
  participant SP as Serving plane (spec-only · gap)
  participant HU as Human (Admin)
  participant LED as Receipts ledger (15)
  AG->>GW: voyant.model.eval.gate (churn-features v8)
  GW->>EV: gate read
  EV-->>GW: PASS 0.88 vs threshold 0.85
  GW-->>AG: verdict + audit_id
  AG->>GW: voyant.model.predict (read-only sanity check)
  GW-->>AG: prediction + audit_id
  AG->>UI: proposal: deploy v8 · canary 10% · window 24h (pending-approval)
  Note over AG,HU: REJECT-SELF — the agent cannot approve its own deploy proposal
  AG->>GW: voyant.model.deploy execute attempt
  GW-->>AG: DENY fail-closed — deploy is human-only (denial receipt)
  HU->>UI: Aplicar + typed confirm (human decision — not the requester)
  UI->>SP: deploy + traffic split 10%
  UI->>LED: model.deployed + model.traffic_changed (undo = rollback as new receipt)
```

**(c) HUMAN-LANE** (parity: same wizard artifacts + receipts, actor differs):

```mermaid
sequenceDiagram
  autonumber
  actor HU as Human (Admin/ML engineer)
  participant UI as Screen 26
  participant EV as CRUCIBLE evals (08)
  participant SP as Serving plane (spec-only · gap)
  participant LED as Receipts ledger (15)
  HU->>UI: Registrar versión (churn-features v8 · metrics · artifacts · lineage)
  UI->>LED: model.registered (before/after · undo = deprecate)
  HU->>UI: Deploy wizard → versión v8 · endpoint ep-churn-prod · canary 10%
  UI->>EV: gate check (both lanes read the same verdict)
  EV-->>UI: PASS 0.88
  HU->>UI: Deploy (typed confirm · human-only)
  UI->>SP: deploy + traffic split
  UI->>LED: model.deployed + model.traffic_changed (undo = rollback)
  HU->>UI: Predicción (read-only) → receipt model.predict
  HU->>UI: Rollback (typed: ROLLBACK ep-churn-canary) — human-only
  UI->>LED: model.rolled_back (undo = redeploy as new receipt)
  HU->>UI: Retire doc-extract v1 (typed confirm) — human-only
  UI->>LED: model.retired
```

**(d) TRAINING LANE** (wave 2 — proposal → human approves → candidate with gate pending):

```mermaid
sequenceDiagram
  autonumber
  actor AG as Agent - granted tools
  actor HU as Human - Admin or ML engineer
  participant UI as Screen 26
  participant TR as Training plane - spec-only · gap
  participant EV as CRUCIBLE evals (08)
  participant LED as Receipts ledger (15)
  AG->>UI: proposal - fine-tune churn-features v8 on facturas_ec
  Note over AG,HU: REJECT-SELF - the agent never approves its own training run
  AG->>UI: approve attempt
  UI-->>AG: DENY fail-closed - approval is human-only
  HU->>UI: Aprobar + typed confirm
  UI->>TR: training run ft-310 started
  TR-->>UI: COMPLETED - auc +0.02 - candidate v9
  UI->>EV: gate check requested - status pending until a run passes
  UI->>LED: model.training.proposed + approved + completed receipts
```

- Parity rule: both lanes produce identical artifact schemas (version, deploy proposal) and
  identical receipt shapes (AC-26-011); the asymmetry is the human-only power set (deploy, rollback,
  retire, traffic split) and the double-enforced REJECT-SELF guard. Honest edges: every
  `deploy → running` and metrics edge is `spec-only · gap` until the governed serving plane ships (§9); a
  `FAIL` gate blocks both lanes `fail-closed`. J1/J8 coupling: spend and deploys surface in Mission
  Control (01)/Compute (20) and the audit trail (09/15); CRUCIBLE vs `AgentEvaluation` stay labeled
  distinctly (`08` AC-08-008).

## 13. Accessibility (WCAG 2.2 AA · EN 301 549)

- **Keyboard & focus:** `Cmd+K` command palette (deep-links 08-evals runs, 15 receipts) ·
  `Cmd+Enter` submit focused form/send composer · `/` focus the registry filter · `V` `Registrar
  versión` · `P` `Proponer deploy` · `D` / `B` `Deploy` / `Rollback` on the selected endpoint
  (typed confirm follows; **absent when REJECT-SELF applies**) · `R` `Predicción` · `F` open
  `Feature store` · `↑`/`↓` move between rows · `A`/`J` `Aplicar`/`Rechazar` (**absent when
  REJECT-SELF applies**) · `Esc` close overlay/cancel typed confirm · `?` keyboard map. Focus order:
  A → B → C → D → E → F → G → H → J → K (tool-sheet) → L (overlays last, shell law `00`). Focus ring
  `border.width.focus-ring` (2px) `border-focus` + 2px offset, always visible (2.4.7).
- Color never the only signal (1.4.1): stage/gate/state pills are icon + label + text
  (`PASS 0.87`/`FAIL 0.71`, `RUNNING`/`CANARY`, `OK`/`STALE`); every bar carries numeric text beside
  it; `human-only` and `fail-closed` appear as words.
- Contrast: `body` on `surface` ≥4.5:1; large/UI text ≥3:1 (1.4.3/1.4.11); `mono` values share the floor.
- Live regions: deploys, rollbacks and gate blocks announce via `aria-live="polite"`; typed-confirm
  errors, denials and gate-blocked banners use `role="alert"` (4.1.3).
- Tables `role="table"` with `aria-label`; the feature-store and registry tables are readable text,
  not badges only.
- Motion: `motion.duration.*`, `prefers-reduced-motion: reduce` → `motion.duration.reduced`
  (2.3.3/2.2.2). Targets ≥24×24 CSS px (2.5.8). Typed confirms show the exact phrase
  (`ROLLBACK <endpoint>`), never guessed.
- i18n: ES-EC/EN strings wrap at `spacing.4`; long model/endpoint names truncate with full value on
  focus (`title` + `aria-label`); locale dates (`2026-12-14`). EN 301 549 clause 9.1 aligned; 11.3.2
  preserved (no audio-only content).

## 14. Telemetry + acceptance criteria

Telemetry (to `/alerting` + audit): `model.registered`, `model.version.viewed`, `model.gate.checked`,
`model.deploy.proposed`, `model.deploy.approved`, `model.deploy.rejected`, `model.deployed`,
`model.traffic_changed`, `model.rolled_back`, `model.retired`, `model.predict`,
`model.gate_blocked`, `feature_store.stale`, `cost.feed.unavailable`, `model.training.proposed`,
`model.training.approved`, `model.training.rejected`, `model.training.completed`,
`model.training.failed`. Every event carries tenant,
actor (user/agent principal), lane (human/agent) and `audit_id` for agent events. No model-brand
strings in telemetry labels (VOY-UIUX-D-02) — registry artifact names are data, not vendors.

| AC | Statement |
|---|---|
| AC-26-001 | The registry renders name, version, stage, CRUCIBLE gate (`PASS 0.87`/`FAIL 0.71` as text) and who trained each version with human/agent provenance, plus lineage to `08-evals` runs. |
| AC-26-002 | Version detail renders metrics, artifacts list and gate status; a `FAIL` gate renders `deploy bloqueado fail-closed` and blocks the deploy path for **both** lanes with no override. |
| AC-26-003 | Endpoints render state (icon + label + text), traffic split, replicas and latency/error — or `unavailable` with last-success timestamp; never fabricated metrics (N-02). |
| AC-26-004 | The deploy wizard runs version → endpoint → canary % with an observation window and lands the result as a `pending-approval` proposal before any execution. |
| AC-26-005 | `Deploy`, `Rollback` and retire execute only from the human lane behind typed confirm (`ROLLBACK <endpoint>` shown verbatim); the agent's equivalent is a proposal that renders `pending-approval`. |
| AC-26-006 | Traffic split changes (canary %) are `human-only` with typed confirm and write `model.traffic_changed`; the agent can never flip traffic. |
| AC-26-007 | Feature store tables render freshness and owners; `STALE` renders as text (mock: `fs.price_ec_daily · 26 h`) and stale is never shown as healthy. |
| AC-26-008 | Cost per endpoint renders per endpoint per day from verified feeds only, links to the tenant budget (12), and renders `unavailable` on feed failure — never fabricated totals. |
| AC-26-009 | The agent can register drafts, run read-only predictions and propose deploy/rollback/retire; executing any of them is refused `fail-closed` with a denial receipt. |
| AC-26-010 | REJECT-SELF is enforced twice: `Aplicar`/`Approve` affordances (incl. keyboard shortcuts) are hidden for the requesting principal (AC-AG-003) and the service refuses `fail-closed`. |
| AC-26-011 | Every mutating action (register, deploy, traffic change, rollback, retire, proposal approve/reject) writes exactly one receipt with actor, lane, before/after and undo handle; undo is a new receipt (e.g. rollback as inverse receipt). |
| AC-26-012 | JWT↔`X-Tenant-ID` mismatch renders the hard 403 card; policy-store outage renders the degraded fail-closed banner disabling deploy/rollback/retire/traffic; every unverified claim carries `spec-only · gap` / `[inferred]` / `[unverified]`; no surface carries a model-branding string (VOY-UIUX-D-02). |
| AC-26-013 | The deploy wizard's typed-confirm `human-only` gate is the single canonical deploy gate consumed by 08; no other surface specifies a deploy gate, and until service-side enforcement ships every enforcement claim carries `spec-only · gap` — never "enforced API-side" as current fact. |
| AC-26-901 | The Training runs panel lists fine-tune jobs with base version, dataset ref, status and metrics → candidate version, every row marked `spec-only · gap` while unshipped; feed failures render `unavailable`, never fabricated training metrics. |
| AC-26-902 | Candidate versions enter the registry with the CRUCIBLE gate `pending` — never auto-pass and never auto-promote; a `FAIL` gate freezes the candidate `fail-closed`. |
| AC-26-903 | `Proponer entrenamiento` lands as `pending-approval`; execution happens only after a human typed confirm (`human-only` gate) and an agent execution attempt is refused `fail-closed` with a denial receipt. |
| AC-26-904 | REJECT-SELF is enforced twice for training proposals: `Aprobar`/`Approve` affordances (incl. keyboard shortcuts) are hidden for the requesting principal and the service refuses `fail-closed` (AC-AG-003). |
| AC-26-905 | Every training proposal, approval/rejection and run completion writes exactly one receipt with actor, lane, before/after and undo handle; undo is a new receipt; a degraded policy store disables training approvals. |
