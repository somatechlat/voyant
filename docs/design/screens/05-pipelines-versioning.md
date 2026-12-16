# VOY-UIUX-F-05 — Pipeline Builder, Run History & Branch→Proposal→Checks→Merge

**Compliance:** ISO/IEC/IEEE 29148:2018 · ISO 9241-11 · ISO 9241-210 · ISO/IEC 25010:2023 · WCAG 2.2 AA
**Status:** Specification of record (2026-12-15). Per-screen tags: `live` = UI in `dashboard/src/views/view-pipelines*.ts` AND cited API mounted in `apps/core/api.py`; `spec-only` = forward feature. Endpoints unverifiable against mounted routers are tagged `spec-only` — none are invented.
**Parent docs:** `docs/design/08-PALANTIR-BENCHMARK.md` (§3, §6) · `docs/design/09-AGENTIC-ADMIN.md` · `docs/design/10-FLOWS.md` (J7) · `docs/design/tokens/voyant-tokens.json`.
**ID scheme:** `VOY-UIUX-F-05-<nn>` · acceptance `AC-05-<nnn>`. This file owns `/admin/pipelines` (route in `dashboard/src/main.ts`) and the versioning/release surfaces it drives.
**Global shell:** A top bar (breadcrumbs, `⌘K` palette, tenant, theme) · B left nav · C object canvas · D **agent rail** (global; agent may draft + explain DAGs, **merge approval is human** — `10-FLOWS.md` §7) · E detail drawer (`layout.detail-panel-width`) · F status strip. Fail-closed invariants everywhere: 403 hard denial on JWT↔`X-Tenant-ID` mismatch (`apps/core/security/tenant_binding.py`), policy-store outage → DENY + audit banner (`09-AGENTIC-ADMIN.md` §1, §8).

---

## 05-0 · DUAL-DRIVE (VOY-UIUX-D-01) — agent lane / human lane / meeting points

File-level law for 05-1…05-4; each surface's AGENT CONTRACT + permission matrix below refines it.
Model routing is configuration only — LLM (configurable, System Settings).

| Lane | Surface on this screen | Powers | Limits |
|---|---|---|---|
| Agent-driven | Agent rail drafts into the open draft (05-1), proposals + blast-radius explanations (05-3), expectations from profiled data (05-4), replay proposals (05-2) — tools `voyant.ingest`, `voyant.profile`, `voyant.quality`, `voyant.jobs.list\|cancel`, `voyant.presets.*`, `voyant.lineage`, `voyant.sql`, `voyant.ontology.types.get` | composes + explains DAG steps, drafts proposals/expectations, executes within approved plans | REJECT-SELF (AC-AG-003): never merges its own proposal — merge is human-only; human holds Save/Deploy; never moves refs bound to released manifests; destructive transforms forbidden; unpermitted tools invisible (fail-closed) |
| Human-driven | Same artifacts at parity — DAG editor, Run History, Proposal Review, Expectations panel | authors + saves DAGs, opens proposals, runs checks, merges with build options, declares/downgrades expectations, resume/backfill | unattended agent drafts still pass approval gates (J4) |

**Where the lanes meet:** **approval gates** — saving an agent-drafted DAG, schedule changes and
FAIL-severity downgrades require a human decision, and every merge routes to the Approvals Inbox
(`request_type=policy_change`, screen 14); **shared receipts** — both lanes leave the same receipts
+ lineage (J2): merge/rejection receipts are audited, runs pin their snapshot bindings, and undo is
always a new receipt — one truth, two drivers (screen 15).

---

## 05-1 · Pipeline Builder (DAG canvas) — `VOY-UIUX-F-05-01`

**Compliance:** as file header. **Status:** `live` — UI `view-pipelines.ts` / `view-pipelines-base.ts` (list + DAG editor: nodes/edges, pan/zoom, connect mode, node config, validation panel, create dialog); API `apps/pipelines/api.py`. Typed transform boards + per-node preview are `spec-only` where tagged.

**Purpose & user stories**
1. As a data engineer I build a pipeline DAG visually: add steps, wire dependencies, configure each step's `step_type` + `config`, and validate before saving.
2. As a reviewer I run pre-save validation and see errors / warnings / execution order instantly.
3. As an agent operator I ask the rail to "draft a pipeline that ingests X and profiles it" — the agent composes steps into my open draft and explains them; I save.
4. As an admin I schedule pipelines (`schedule` + `schedule_timezone`) and export/import pipeline JSON.

**Mock — regions A–F**
```
┌────────────────────────────────────────────────────────────────────────────────┐
│ A  /admin/pipelines?p=pl-42&n=step-7   [Cmd+K]  acme-ec   ●saved  [Agent rail]  │
├─────────────┬───────────────────────────────────────────────┬──────────────────┤
│ B           │ C CANVAS — PIPELINE BUILDER                   │ D AGENT RAIL     │
│ PIPELINES   │ [1] toolbar: [Save] [Validate] [+Step] [↶ ↷]  │ "Draft a step    │
│ ▸ pl-42 ◂◂  │     branch ▾  proposals ▾  deploy ▾  builds ▾  │  that profiles   │
│ ▸ pl-17     │ [2] transform picker: [Boards ▾ | Pseudocode]  │  contacts"       │
│ ▸ pl-03     │     ingest · profile · quality · filter · agg   │ ── tools ──      │
│ + New       │ [3] DAG CANVAS (pan/zoom/fit live)             │ voyant.ingest    │
│             │   [ingest]──▶[profile]──▶[quality]             │ voyant.profile   │
│             │        └──────▶[filter]──▶[aggregate]          │ voyant.quality   │
│             │ [4] E drawer: step config · retry · timeout    │ voyant.jobs.list │
│             │ [5] outputs sidebar: datasets · schema errors  │ (draft-only)     │
│             │ [6] validation: ✓ Valid DAG · execution order   │                  │
├─────────────┴───────────────────────────────────────────────┴──────────────────┤
│ F  steps 5 · edges 5 · validation ok · schedule cron 0 2 * * * (America/Guayaquil)│
└────────────────────────────────────────────────────────────────────────────────┘
```

**Layout regions → tokens**
| Region | Contents | Tokens |
|---|---|---|
| [1] Toolbar | Save/Validate/branch/proposals/deploy/build status | `theme.surface-card`, `theme.brand` (Save), `shadow.xs` |
| [2] Transform picker | typed boards + pseudocode toggle | `theme.surface-elevated`, `radius.md`, `typography.family.mono` |
| [3] DAG canvas | nodes + dependency edges + hidden-node markers | `theme.surface-page` bg, `viz.1` node accent, `theme.border` edges |
| [4] Step drawer | `step_type`, `name`, `order`, `config`, `retry_count`, `timeout_seconds` (live `StepCreateIn`) | `layout.detail-panel-width` |
| [5] Outputs sidebar | downstream datasets/object types, schema errors | `theme.danger` markers + text |
| [6] Validation panel | `valid`, `errors[]`, `warnings[]`, `execution_order[]` (live `DAGValidationOut`) | `theme.success` / `theme.warning` + labels |

**Buttons & controls / forms & fields**
| Control | Label | Behavior |
|---|---|---|
| Primary | `Save` (explicit, never autosave — parity `08` §3) | PUT pipeline + steps |
| Secondary | `Validate` | `POST /v1/pipelines/{id}/validate` (payload-less = validate saved state) |
| Secondary | `+ Add step` · `Connect` · `Fit` · `Export` · `Import` | live editor actions |
| Dialog fields | `Name *`, `Description`, `Schedule`, `Timezone` (live `PipelineCreateIn`) | `schedule_timezone` default UTC |
| Step fields | `step_type`, `name`, `order`, `config` (JSON), `retry_count`, `timeout_seconds` | live schema |
| Node config | typed board per `transform_type` + `Pseudocode` toggle | `spec-only` (board UI); catalog live |

**Target-state authoring ★ + compiler dry-run (`spec-only · gap`) — VOY-05-901/902:** the editor offers a **target-state** toggle (`Estado objetivo` | `Editar pasos`): a human **or** the agent declares the DESIRED table state (columns, grain, freshness) and the system derives the DAG — the declaration is the artifact, the DAG is derived (parity "agents declare target data states", benchmark row "Spark Declarative Pipelines"). The flow is **compile → dry-run → human publish**: the declarative compiler derives the DAG from the declaration; before any run the **compiler dry-run** renders derived steps, errors and warnings (`5 pasos derivados · 0 errores · 1 advertencia`); and the publish/run stays blocked until a human presses `Ejecutar run` (**human publish — human-only gate**; VOY-05-901/902 gate). Both lanes declare at parity; every declaration and derived-DAG apply is a receipt (undo = new receipt); a failed compile is `fail-closed` (nothing runs) — VOY-05-905 (receipts + fail-closed + honest `spec-only · gap` labels). Honest: no declarative compiler exists in the verified inventory — the toggle is designed-forward.

**Adoption requirements (match rows — `research/2026-12-16-exceeds-register.md` §4.1/§4.2):**

| ID | Requirement (shall) | AC |
|---|---|---|
| VOY-05-906 | The Pipeline Builder shall carry a **Proposals tab** (Palantir adoption) listing agent-proposed graph changes (steps/edges added, moved or removed) each with a diff and **review-before-apply** — a human applies or rejects every proposal (REJECT-SELF: the proposing agent never applies its own), and every apply is a receipt | AC-05-906 |
| VOY-05-907 | The canvas and its YAML rendering shall stay in strict parity (edit either side and the other reflects it — never two sources of truth), and run policies (retry, timeout, SLA, admission class) shall be declared at **graph level** and inherited per step (Snowflake/IOMETE adoption) | AC-05-907 |

| AC | Statement |
|---|---|
| AC-05-906 | Every agent-proposed graph change renders in the Proposals tab with a diff; apply is human-only and receipted; the proposing agent's apply affordance is hidden and the service DENYs (REJECT-SELF). |
| AC-05-907 | Canvas ⇄ YAML round-trips without divergence; graph-level run policies render once at graph level with per-step inheritance visible — never silently re-declared per step. |

**State matrix**
| State | Rendering |
|---|---|
| empty | "No pipelines yet — create one or let the agent draft it" + `New pipeline` (live empty canvas exists) |
| loading | skeleton list + node shimmer (`motion.duration.slow`) |
| denied 403/401 | hard card: `write:pipelines` required for edit; read-only canvas otherwise — never a blank editable canvas |
| degraded | policy-store-down fail-closed banner; deploy/merge disabled, local editing allowed |
| partial-data | step catalog partially loaded → picker shows loaded group + retry |
| pending-approval | proposal awaiting review badge on pipeline row |
| conflict | pipeline edited concurrently (`version` field mismatch) → `Reload / Save as copy` |
| offline | draft cached locally; Save queued and disabled until reconnect |
| long-text/i18n | ES-EC/EN labels; long step names ellipsize + tooltip; JSON config in `typography.family.mono` |

**Interactions & keyboard** — `⌘S` save · `⌘⏎` validate · `N` new step · `C` connect mode (live `connecting` state) · drag node = move (live `_dragNode`), drag canvas = pan, wheel = zoom, `Fit` resets (live) · `Del` removes selection with confirm.

**Permission & tenant matrix**
| Role | Read DAG | Edit/validate | Import/export | Trigger runs |
|---|---|---|---|---|
| voyant-admin (`*`) | ✔ | ✔ (`write:pipelines`) | ✔ | ✔ |
| voyant-engineer (`write:jobs`) | ✔ | ✔ | ✔ | ✔ (`execute:presets`) |
| voyant-analyst/viewer | ✔ | ✖ 403 | viewer: ✖ | analyst ✔ execute |
| Agent | `voyant.presets.*`, `voyant.jobs.*` read | draft only (human saves) | — | via approved plan |

**Agent contract** — Tools: `voyant.ingest`, `voyant.profile`, `voyant.quality`, `voyant.jobs.list|cancel`, `voyant.presets.list|get`, `voyant.lineage`. Approval: saving a DAG the agent drafted, triggering builds, changing schedules. Forbidden: deploying without human Save; editing released manifest bindings; running destructive transforms (server-side read/transform contracts apply).

**API bindings** (all mounted: `api.add_router("/pipelines", pipelines_router)`)
| Endpoint | Use | Status |
|---|---|---|
| `POST /v1/pipelines` · `GET /v1/pipelines` | create / list | live |
| `GET/PUT/DELETE /v1/pipelines/{pipeline_id}` | detail / update / delete | live |
| `POST /v1/pipelines/{pipeline_id}/steps` · `GET /v1/pipelines/{pipeline_id}/steps` | step CRUD | live |
| `PUT /v1/pipelines/steps/{step_id}` · `DELETE /v1/pipelines/steps/{step_id}` | step update/delete | live |
| `POST /v1/pipelines/{pipeline_id}/validate` | DAG validation (`DAGValidateIn{steps,edges}`) | live |
| `GET /v1/pipelines/{pipeline_id}/export` · `POST /v1/pipelines/import` | JSON export/import (import validates DAG first) | live |
| `GET /v1/pipelines/transforms/catalog` | picker palette (`{type, label, input_schema, output_schema}`) | live |
| typed boards w/ pseudocode + 500-row per-node preview | transform UX | `spec-only` |

**Palantir traceability** — `VOY-DESIGN-08` §3 "Pipeline Builder" (toolbar undo/redo/branch/save/proposals/deploy, graph canvas, transform picker w/ typed boards + pseudocode toggle, per-node preview, outputs sidebar, hotkeys). Must-clone: `08` §8 **#4** Pipeline Builder typed transforms + per-node preview + expectations that fail builds.
**Why we differ:** Foundry's builder is a human authoring tool; ours treats the DAG as an **agent-addressable artifact** — the rail drafts steps with receipts and a human holds Save/Deploy (J7: "agent may draft + explain; merge approval is human").
**Benchmark (Databricks-class)** — `research/leading-systems-benchmark.md` §2 Lakeflow Designer (canvas center, collapsible panes — CLONE) + §2.1 register row "Lakeflow Jobs + Table Update Triggers" — status `partial` (honesty: `schedule` fields live but no cron runner — scheduler `spec-only · gap`) — we exceed: the DAG is agent-addressable while Save/Deploy stay human, every draft receipted.
**Wave-2 cite (`research/leading-systems-benchmark.md` §2.1a rows):** "Spark Declarative Pipelines" —
"agents declare target data states"; compiler dry runs; Expectations — and "Lakeflow Connect ·
Designer · ZeroOps" — "drift remediation, root causes" — both status **partial**; our target-state
authoring lane (VOY-05-901/902) and drift-remediation card (VOY-05-903/904) close them as
`spec-only · gap` (no declarative compiler and no remediation engine in the verified inventory).

**Flows** — `VOY-DESIGN-10` **J7** (change → proposal → merge → build).
```mermaid
flowchart TD
  D[Human or agent edits DAG] --> V[POST /v1/pipelines/{id}/validate]
  V -->|errors| F[Fix on canvas]
  F --> V
  V -->|valid| S[Human Save]
  S --> P[Open proposal 05-3]
  P --> C[Checks conflicts + expectations 05-4]
  C --> M{Human merge approval}
  M -->|approve| B[Build / run 05-2]
  M -->|reject| R[Receipt of rejection - audited]
```

**Accessibility** — 2.1.1 keyboard node creation/wiring alternative to drag (menu actions), 2.4.7 focus ring `border.width.focus-ring` + `theme.border-focus`, 4.1.2 node `role="button"` with `aria-label="Step: {name}, type {step_type}"` (pattern exists in `view-ontology-views.ts`), 4.1.3 validation summary announced live, 1.4.1 error/warning not by color alone (✗/⚠ + text), 2.3.3 reduced-motion pan/zoom.

**Telemetry & ACs**
| Event | AC |
|---|---|
| `voyant.ui.pipeline.save` | AC-05-001 saved DAG reloads with identical steps, edges, and execution order |
| `voyant.ui.pipeline.validate` | AC-05-002 validation renders errors/warnings/execution order matching `DAGValidationOut` |
| `voyant.ui.pipeline.import` | AC-05-003 import of an invalid DAG is rejected 400 with the validator's message |
| `voyant.ui.pipeline.denied` | AC-05-004 user without `write:pipelines` gets hard 403 card, canvas read-only |
| `voyant.ui.pipeline.agent_draft` | AC-05-005 agent-drafted steps appear as unsaved draft with human Save required |
| `voyant.ui.pipeline.target_state` | AC-05-901 a target-state declaration (agent or human, at parity) derives the DAG and the derived steps render before anything runs |
| `voyant.ui.pipeline.compiler_dryrun` | AC-05-902 dry-run renders derived steps + errors + warnings and blocks `Ejecutar run` while errors exist; the run starts only from the human lane with a receipt |
| `voyant.ui.pipeline.target_state_receipt` | AC-05-905 every declaration/apply writes one receipt (actor, lane, before/after, undo handle); a failed compile renders `fail-closed`, never a half-derived DAG |

---

## 05-2 · Run History & Build Details (replay guards) — `VOY-UIUX-F-05-02`

**Compliance:** as file header. **Status:** `live (partial)` — run/job APIs live (`apps/workflows/api.py`, `apps/versioning/api.py`); UI beyond today's jobs views (`view-jobs.ts`) is `spec-only`. Gantt build progress and per-node preview telemetry are forward (`08` §3 "Deploy → Build details").

**Purpose & user stories**
1. As an operator I see every run of a pipeline: status, triggered inputs, outputs, duration, artifacts.
2. As an engineer I inspect build details: per-step progress (Gantt), schedule hits, failure stacks, **replay guards**.
3. As a steward I trust that `resume`/`backfill` replay the exact snapshot bindings the original run used — never whatever refs point at now.
4. As an auditor I download artifacts and per-job logs for a run.

**Mock — regions A–F**
```
┌────────────────────────────────────────────────────────────────────────────────┐
│ A  /admin/pipelines?p=pl-42&run=run-9081   [Cmd+K]  acme-ec       [Agent rail]  │
├─────────────┬───────────────────────────────────────────────┬──────────────────┤
│ B           │ C RUN HISTORY + BUILD DETAILS                 │ D AGENT RAIL     │
│ pl-42 runs  │ [1] runs table: run-9081 ●failed run-9080 ✓    │ "Explain why     │
│ ▸ run-9081◂ │     inputs: ds.orders@snap-8f3a · git 8f3a21c  │  run-9081 failed"│
│ ▸ run-9080  │ [2] BUILD GANTT (spec-only): step bars ▓▓░     │ ── tools ──      │
│ ▸ run-9079  │     ingest ███ profile ███ quality ▒ (12s)     │ voyant.jobs.list │
│             │ [3] REPLAY GUARD: inputs pinned at trigger     │ voyant.artifacts │
│             │     ▸ input_snapshots: {orders: snap-8f3a}      │  .list           │
│             │     resume ▸ replays bindings  · backfill ▸     │ voyant.lineage   │
│             │ [4] artifacts: profile.json ▼  quality.json ▼   │ voyant.sql       │
│             │ [5] failure: step quality — expectation FAIL    │                  │
├─────────────┴───────────────────────────────────────────────┴──────────────────┤
│ F  run bound to ds.orders@snap-8f3a · outputs: ds.orders_clean (ref: main)     │
└────────────────────────────────────────────────────────────────────────────────┘
```

**Layout regions → tokens**
| Region | Contents | Tokens |
|---|---|---|
| [1] Runs table | run id, status, inputs/outputs bindings, git sha | `layout.table-row-height`, `typography.family.mono` ids |
| [2] Gantt | per-step progress bars, duration | `viz.1`/`viz.2` series + text durations, `theme.success`/`theme.danger` status + label |
| [3] Replay guard card | pinned `input_snapshots`, `output_refs`, `backfill_of` | `latón` badge "pinned", `theme.surface-elevated` |
| [4] Artifacts | downloadable artifact list | links `theme.brand-text` |

**Buttons & controls / forms & fields** — `Resume run` · `Backfill…` (fields: `input_refs`, `output_refs` per live `BackfillIn`) · `Cancel run` (live `POST /v1/jobs/{job_id}/cancel`) · `Download artifact` · `Create branch from run` (Dataset Preview parity `08` §3 — binds to `/v1/versioning/refs`, UI `spec-only`).

**Drift-remediation card ★ (`spec-only · gap`) — VOY-05-903/904:** when a run fails or drifts, the run
history renders the **ONE shared drift/remediation card** (O-29 — named once, used by all; this
screen is the **run/data-drift instance**, `02` is the connector-schema drift instance): **root cause
proposed by the agent** (evidence via
`voyant.jobs.list` + `voyant.sql`) → **remediation plan** (regenerate contract + expectation) →
**human approves** (`Aprobar plan`, `human-only` gate; REJECT-SELF — the agent never approves its
own plan) → **receipt** (undo = new receipt; rejection keeps the failure open and writes a rejection
receipt — never a silent auto-fix). Fail-closed: no policy grant → the card renders read-only and
nothing auto-remediates. Honest: no remediation engine exists — `spec-only · gap`.

**State matrix** — standard 9; notable: **conflict** = resume after refs moved → API replays pinned bindings anyway; UI shows "replaying snap-8f3a (refs now at snap-91c2)" with `Use current refs instead` requiring explicit new run; **partial-data** = artifact listing incomplete → per-item retry; **degraded** = snapshot store down (`StoreRootMissing`/`SnapshotCorruptError` surfaced from `apps/versioning/errors.py`) → replay actions disabled fail-closed.

**Interactions & keyboard** — `R` resume · `B` backfill · `L` open lineage · run row `Enter` opens details drawer · Gantt bars focusable with tooltip (duration + status text).

**Permission & tenant matrix** — read runs: `read:*`; resume/backfill: versioning `_WRITE_AUTH` (write-scoped); cancel: `write:jobs`; artifacts download: `read:artifacts` (voyant-viewer included); agents read + draft replay proposals only.

**Agent contract** — Tools: `voyant.jobs.list|cancel`, `voyant.artifacts.list`, `voyant.lineage`, `voyant.sql` (root-cause queries), `voyant.quality`. Approval: `resume`/`backfill` runs, output-ref changes. Forbidden: backfilling into refs bound to a released manifest (`RefBoundToReleasedManifestError` is server-enforced); inventing refs (`UnbornRefError`); mutating run records.

**API bindings**
| Endpoint | Use | Status |
|---|---|---|
| `GET /v1/jobs` · `GET /v1/jobs/{job_id}` · `POST /v1/jobs/{job_id}/cancel` | job/run history (ingest/profile/quality) | live |
| `GET /v1/artifacts/{job_id}` · `GET /v1/artifacts/{job_id}/{artifact_type}/download` | artifacts | live |
| `POST /v1/versioning/runs` (triggers registered spec; resolves refs → snapshots at trigger) | pipeline runs | live |
| `GET /v1/versioning/runs` · `GET /v1/versioning/runs/{run_id}` | run detail (incl. `input_snapshots`, `spec_hash`, `git_sha`) | live |
| `POST /v1/versioning/runs/{run_id}/resume` · `POST /v1/versioning/runs/{run_id}/backfill` | replay-guarded resume/backfill | live |
| `GET /v1/versioning/snapshots/{content_hash}/verify` | snapshot integrity | live |
| `GET /v1/lineage/{urn}/graph` | run lineage | live |
| Gantt progress view + per-node 500-row preview | build details UX | `spec-only` |

**Palantir traceability** — `VOY-DESIGN-08` §3 "Pipeline Builder — Deploy → Build details (Gantt progress, schedules, replay guards)" + "Dataset Preview History (per-job logs, Create branch from txn)". Must-clone: `08` §8 **#5** Dataset object page (History / Compare / Time Travel).
**Why we differ:** replay guards are **server-enforced snapshot bindings** (`apps/versioning/runner.py`: "resume and backfill replay those bindings, not whatever the refs point at later") — Palantir documents replay guards as a builder setting; ours is a versioning invariant with UI proof.
**Single-owner (O-28, run record/replay):** this sub-screen is the sole owner of run record/replay semantics — the snapshot-pinned `POST /v1/versioning/runs` contract (refs resolved to snapshots at trigger) is the ONE replay semantic; `19`'s `Re-run` wording aligns to pin semantics and `02`/`10` deep-link here. There is no second replay semantic (never "reuse failed inputs").
**Benchmark (Databricks-class)** — `research/leading-systems-benchmark.md` §2.2 class "Pipeline canvas, DAG/version history (Airflow/Dagster-class)" — status `partial` (honesty: Gantt + per-node preview `spec-only`) — we exceed: replay guards are server-enforced snapshot bindings, not a builder setting.

**Flows** — `VOY-DESIGN-10` **J7** tail (build) + J2 receipts.
```mermaid
flowchart TD
  T[POST /v1/versioning/runs — refs resolved to snapshots NOW] --> R[Run record input_snapshots pinned]
  R --> E[Execute steps → artifacts + lineage]
  E -->|fail| F[Failure card + logs + expectations]
  F --> RS[Resume ▸ replays pinned bindings]
  F --> BF[Backfill ▸ new runs bound to same snapshots]
  E -->|ok| Z[Outputs refs advanced fast-forward 05-3]
  Z --> M[Manifest binding snapshots + git_sha 05-3]
```

**Accessibility** — 4.1.3 status changes announced ("run-9081 failed"), Gantt accessible table alternative (2.1.1), 1.4.1 status = icon + text, 2.4.6 drawer headings name the run, 1.4.4 zoom-safe table.

**Telemetry & ACs**
| Event | AC |
|---|---|
| `voyant.ui.run.open` | AC-05-006 run detail shows pinned input snapshot hashes + git sha + spec hash |
| `voyant.ui.run.resume` | AC-05-007 resume replays the original bindings even after refs moved (assert hash equality) |
| `voyant.ui.run.backfill` | AC-05-008 backfill creates runs whose `backfill_of` points at the parent run |
| `voyant.ui.run.artifact_download` | AC-05-009 artifacts download for permitted roles only |
| `voyant.ui.run.drift_remediation` | AC-05-903 the remediation card shows root cause + plan and writes a receipt only after human approval (REJECT-SELF enforced) |
| `voyant.ui.run.drift_rejected` | AC-05-904 rejection keeps the failure open and writes a rejection receipt — never a silent auto-fix |

---

## 05-3 · Branch → Proposal → Checks → Merge — `VOY-UIUX-F-05-03`

**Compliance:** as file header. **Status:** `spec-only (UI)` — **API spine live**: `/v1/versioning` refs/manifests (fast-forward semantics, immutable releases), `/v1/ontology/branches` (diff/merge), `/v1/approvals` (approve/reject + rules). Palantir Global Branching parity per `08` §3.

**Purpose & user stories**
1. As an engineer I create a **data branch** (ref) from a known snapshot/txn and change pipeline outputs there without touching prod.
2. As an author (human or agent) I open a **proposal**: description + split diff of pipeline/step changes and ref moves.
3. As a reviewer I run **checks**: conflicts (cycle view), expectations (05-4), impact (blast radius, stale warnings) — and mark the review.
4. As a principal I merge with build options; a single explicit rejection never silently blocks siblings (single-rejection block semantics, `08` §3).

**Mock — regions A–F**
```
┌────────────────────────────────────────────────────────────────────────────────┐
│ A  /admin/pipelines?branch=feat/orders-clean   [Cmd+K]  acme-ec    [Agent rail]  │
├─────────────┬───────────────────────────────────────────────┬──────────────────┤
│ B           │ C PROPOSAL REVIEW                             │ D AGENT RAIL     │
│ REFS        │ [1] proposal pr-55: "clean orders outputs"     │ "Draft the       │
│ ▸ main      │    by agent:m-31 · target: main · ●open         │  proposal and    │
│ ▸ feat/… ◂◂ │ [2] SPLIT DIFF: steps +3 ~1  refs: main→snap…   │  explain the     │
│ ▸ tag/2026- │ [3] CHECKS: cycles ✓ · conflicts ✗1 · expect…   │  blast radius"   │
│ MANIFESTS   │     blast radius: 2 downstream datasets stale  │ ── tools ──      │
│ ▸ 2026-12-  │ [4] review marks: ✅2 · comment threads          │ voyant.lineage   │
│ ▸ 2026-11-  │ [5] [Merge w/ build options ▾] [Reject] [Amend] │ voyant.jobs.list │
│             │ [6] partial-failure report (last merge) ▸       │ (draft-only;     │
│             │     data branch = NO merge (branch-from-txn)    │  merge human)    │
├─────────────┴───────────────────────────────────────────────┴──────────────────┤
│ F  fast-forward: yes · refs bound to released manifests are locked              │
└────────────────────────────────────────────────────────────────────────────────┘
```

**Layout regions → tokens** — diff panes `theme.surface-card`; check chips `theme.success`/`theme.warning`/`theme.danger` + glyphs; review marks `theme.brand`; manifest lock `latón` badge.

**Buttons & controls / forms & fields** — `Create data branch` (fields `name`, `parent` snapshot/ref) · `Open proposal` (`description`, `target`, `git_sha`, `ontology_version`) · `Merge` w/ build options (`rebase`, `build now`, `build after checks`) · `Reject` · `Amend` · `Preview blast radius` · `View policy trace` (`09` §4).

**State matrix** — standard 9; notable: **conflict** = `NonFastForwardError` / `RefConflictError` / `SpecConflictError` / `DatasetConflictError` (all in `apps/versioning/errors.py`) → rebase-or-abandon card with cycle view; **pending-approval** = merge routed to Approvals Inbox (`request_type=policy_change`); **partial-data** = partial-failure report (per `08` §3): merge applied to N of M outputs, failures listed with retry.

**Interactions & keyboard** — `⌘⏎` open merge confirm · `M` mark review · `J/K` diff navigation · `R` request changes · dataset-branch rule enforced in UI: **branch-from-txn offers no Merge button** (verified Palantir split, `08` §9: data branch = no merge; merge = proposals).

**Permission & tenant matrix** — create refs/branches: versioning `_WRITE_AUTH` / `write:ontology` (schema branch); open proposal: author or agent-owner; merge: **human, `write:*`-scoped approval** — agents never merge (`10-FLOWS.md` §7); auditors read + export; tenant fail-closed per 05-2.

**Agent contract** — Tools: `voyant.lineage`, `voyant.jobs.list`, `voyant.quality`, `voyant.ontology.types.get` (read). Approval: proposal creation on shared branches, merge (human-only), ref moves. Forbidden: merging own proposals; moving refs bound to released manifests; editing history; bypassing checks.

**API bindings**
| Endpoint | Use | Status |
|---|---|---|
| `POST /v1/versioning/refs` · `GET /v1/versioning/refs` · `GET /v1/versioning/refs/{name}` | branch/tag/hash refs (fast-forward move via `POST /refs/{name}/move`) | live |
| `POST /v1/versioning/datasets` · `GET /v1/versioning/datasets/{name}` | dataset registration | live |
| `GET /v1/versioning/snapshots` · `POST /v1/versioning/snapshots/{hash}/verify` | snapshot store | live |
| `POST /v1/versioning/manifests` · `/{name}/release` · `/{name}/merge` | release manifests (draft→released→merged, immutable once released) | live |
| `GET /v1/ontology/branches/diff/{from}/{to}` · `POST /v1/ontology/branches/{name}/merge` | schema-branch diff/merge | live |
| `POST /v1/approvals` · `PUT /v1/approvals/{id}/approve|reject` · `GET/POST /v1/approvals/rules` | merge routing + batch auto-allow rules | live |
| proposal object (review marks, split diffs, partial-failure report) | Global Branching UI | `spec-only` |

**Palantir traceability** — `VOY-DESIGN-08` §3 "Branching & merge" (dataset branch from txn **no merge**; Global Branching proposals: rebase, cycle view, merge w/ build options, single-rejection block, partial-failure report; PR impact analysis: blast radius, stale warnings). Must-clone: `08` §8 **#7** Branch→Proposal→Checks→Merge.
**Why we differ:** proposals are **agent-draftable but human-committed**, and every merge step leaves receipts + lineage (J2 spine); Palantir has no agent principal and no eval/verification gate on merges (verified gap `08` §9).
**Benchmark (Databricks-class)** — `research/leading-systems-benchmark.md` §2 Unity Catalog lineage "impact before change" (CLONE) + §2.2 row "Pipeline canvas, DAG/version history" — status `partial` (honesty: proposal object `spec-only · gap`, composed from live `/v1/versioning` + `/v1/approvals`) — we exceed: REJECT-SELF enforced and every merge step leaves receipts + lineage.

**Flows** — `VOY-DESIGN-10` **J7** (the full Branch→Proposal→Checks→Merge).
```mermaid
flowchart TD
  B[Branch ref from snapshot/txn] --> E[Agent or human edits DAG + refs]
  E --> P[Proposal description + split diff]
  P --> C[Checks]
  C --> C1[Cycles / conflicts] & C2[Expectations WARN/FAIL 05-4] & C3[Impact blast radius + stale]
  C1 & C2 & C3 --> R{Human review + marks}
  R -->|Amend| E
  R -->|Reject| X[Audited rejection receipt]
  R -->|Approve| M[Merge w/ build options]
  M --> FF{Fast-forward?}
  FF -->|no| RB[Rebase card → back to E]
  FF -->|yes| Z[Refs move · manifest release → build 05-2]
```

**Accessibility** — diff panes labeled author/target (2.4.6), check results as text list not badges alone (1.4.1), typed confirmation for merge (3.3.1), review marks keyboard-operable (2.1.1), live region on check completion (4.1.3).

**Telemetry & ACs**
| Event | AC |
|---|---|
| `voyant.ui.proposal.open` | AC-05-010 proposal renders split diff + all checks before merge is enabled |
| `voyant.ui.proposal.checks` | AC-05-011 FAIL expectations or unresolved conflicts disable Merge |
| `voyant.ui.proposal.merge` | AC-05-012 merge moves refs only fast-forward; non-FF shows rebase card |
| `voyant.ui.proposal.rejected_retained` | AC-05-013 rejection is audited and the branch remains inspectable |
| `voyant.ui.proposal.data_branch` | AC-05-014 dataset branch (from txn) exposes no Merge affordance |

---

## 05-4 · Data Expectations — `VOY-UIUX-F-05-04`

**Compliance:** as file header. **Status:** `spec-only (enforcement UI)` — read-only contract inventory is live (`GET /v1/admin/governance/contracts`, `apps/admin_panel/api_governance.py`; expectation fields modeled in `apps/core/lib/contracts.py` ColumnContract "quality expectations"). Expectation editor + build-failing enforcement are forward (Palantir parity: "data expectations (6 types, build-failing)", `08` §3).

**Purpose & user stories**
0. **O-24 consumer rule (single owner):** the expectations/checks **object** and the incident lifecycle are owned by **`22`** (expectations + incident lifecycle owner). This panel consumes `22`'s rule instances as **build gates**; `02`'s `Run checks` is the same rule instances; `10` routes breaches. Verdicts render `22`'s unified vocabulary `PASS` / `FAIL` / `STALE` / `DROP` (never a second verdict vocabulary) — `WARN`/`FAIL` below are the rule's **severity on breach** (`22` severity scale), not verdicts.
1. As a data engineer I declare expectations per step/column (freshness, size, schema, nulls, ranges, custom) with severity WARN or FAIL — persisted as `22` rule instances.
2. As a reviewer I see which expectations a proposal's checks evaluated and their verdicts.
3. As an operator a FAIL blocks the build and explains which expectation and dataset failed.
4. As an agent I can draft expectations from profiled data (`voyant.quality`) — human accepts.

**Mock — regions A–F**
```
┌────────────────────────────────────────────────────────────────────────────────┐
│ A  /admin/pipelines?p=pl-42&panel=expectations   [Cmd+K]  acme-ec  [Agent rail] │
├─────────────┬───────────────────────────────────────────────┬──────────────────┤
│ B           │ C EXPECTATIONS PANEL                          │ D AGENT RAIL     │
│             │ [1] step: quality  ·  dataset: ds.orders_clean │ "Draft          │
│             │ [2] expectation rows (type ▾ | severity ▾)      │  expectations   │
│             │   freshness  ≤ 24h        [WARN]  last ✓        │  from profile"   │
│             │   row_count  > 0          [FAIL]  last ✓        │ ── tools ──      │
│             │   schema     col set eq   [FAIL]  last ✗ ←      │ voyant.quality  │
│             │   nulls      id ≤ 0%      [WARN]  last ✓        │ voyant.profile  │
│             │   range      amount ≥ 0   [WARN]  last ✓        │ voyant.         │
│             │   custom     sql expr     [FAIL]  last ✓        │  governance.    │
│             │ [3] last verdict: schema FAIL at run-9081       │  schema         │
│             │ [4] [Add expectation] [Evaluate now]            │                  │
├─────────────┴───────────────────────────────────────────────┴──────────────────┤
│ F  contracts inventory: 12 datasets · 43 expectations · 1 FAIL blocking build   │
└────────────────────────────────────────────────────────────────────────────────┘
```

**Layout regions → tokens** — rows `layout.table-row-height`; severity chips `theme.warning` (WARN) / `theme.danger` (FAIL) + text labels; verdict history strip `theme.success-bg`/`theme.danger-bg` + glyphs.

**Buttons & controls / forms & fields** — `Add expectation` fields: `Type` (freshness · row_count · schema · nulls · range · custom), `Target (column/dataset)`, `Expression`, `Severity (WARN|FAIL)`, `Evaluation point (pre-build|post-build)` · `Evaluate now` · `Delete` (typed confirm for FAIL rows).

**State matrix** — standard 9; notable: **empty** → "No expectations yet — unchecked data flows unchecked" (editorial voice) + agent-draft suggestion; **conflict** = expectation edited in two proposals → diff resolution; **pending-approval** = agent-drafted expectations awaiting acceptance; **partial-data** = evaluation skipped for unreachable dataset → `not evaluated` state, never rendered as pass.

**Interactions & keyboard** — `N` add row · `E` evaluate · rows keyboard-editable; FAIL rows expandable to failing samples + SQL drill (03-1).

**Permission & tenant matrix** — read: `read:*` (contract inventory live); edit: `write:pipelines`; severity FAIL changes: approver role; voyant-viewer read-only; agents draft only.

**Agent contract** — Tools: `voyant.quality`, `voyant.profile`, `voyant.governance.schema`, `voyant.sql` (validate expression read-only). Approval: creating/changing FAIL-severity expectations. Forbidden: downgrading a FAIL to WARN without human approval; marking evaluations pass.

**API bindings**
| Endpoint | Use | Status |
|---|---|---|
| `GET /v1/admin/governance/contracts` | data-contract inventory (`ContractListItem`) | live |
| expectation fields in `apps/core/lib/contracts.py` (ColumnContract quality expectations) | model of record | live (model, no CRUD API) |
| `POST /v1/pipelines/{id}/validate` warnings channel | soft signal today | live (WARN only) |
| expectation CRUD + evaluation endpoint / build-fail enforcement | Palantir "6 types, build-failing" | `spec-only` |

**Palantir traceability** — `VOY-DESIGN-08` §3 "Pipeline Builder — data expectations (6 types, build-failing)" + §3 Data Health ("code-level expectations (WARN/FAIL)"). Must-clone: `08` §8 **#4** expectations that fail builds.
**Why we differ:** expectations ride the **proposal checks** (05-3) so agents can draft them but never grade their own homework; verdicts are receipts-linked (J2).
**Benchmark (Databricks-class)** — `research/leading-systems-benchmark.md` §2.1 register row "Lakehouse Monitoring (data quality/health)" — status `partial` (honesty: expectation CRUD + build-fail enforcement `spec-only · gap`; contract model + read inventory live) — we exceed: expectations ride proposal checks — agents never grade their own homework.

**Flows** — `VOY-DESIGN-10` **J7** checks stage.
```mermaid
flowchart LR
  P[Proposal 05-3] --> K[Checks run expectations]
  K --> W[WARN rows visible non-blocking]
  K --> F[FAIL rows block merge/build]
  F --> D[Failing sample + SQL drill 03-1]
  D --> H{Human fix amend downgrade}
  H -->|fix| P
  H -->|downgrade| A[Approval required]
```

**Accessibility** — 1.4.1 severity = text + glyph, 3.3.1 expression errors inline with remediation, 4.1.3 announce "1 FAIL blocking build", 2.4.6 row headers name dataset/column, 1.4.4 zoom-safe.

**Telemetry & ACs**
| Event | AC |
|---|---|
| `voyant.ui.expectation.save` | AC-05-015 expectation persists with type/severity/target and shows last verdict |
| `voyant.ui.expectation.evaluate` | AC-05-016 evaluation renders the unified verdict vocabulary `PASS`/`FAIL`/`STALE`/`DROP` (`22`, O-24) plus `not-evaluated` distinctly |
| `voyant.ui.expectation.block` | AC-05-017 a FAIL disables merge/build until resolved or approved downgrade |
| `voyant.ui.expectation.agent_draft` | AC-05-018 agent-drafted expectations never auto-activate |

---

## Flows — complete action map + dual-lane sequences (05-1…05-4)

Every tool-sheet action of the module, decision points, human-only gates (labeled), fail-closed
branches (labeled) and receipt writes (nodes name the receipt). The per-surface flows above stay
normative for detail.

```mermaid
flowchart TD
  NP[New pipeline + import + export] --> AS[Add step + Connect + Fit]
  AS --> VA[Validate DAG]
  VA -->|errors| AS
  VA -->|valid| SV[Save - human]
  SV --> VC{Version conflict?}
  VC -->|yes| CC[Reload or Save as copy]
  CC --> AS
  VC -->|no| DB{Branch from txn?}
  DB -->|yes| NB[No Merge affordance]
  DB -->|no| PR[Open proposal + split diff]
  PR --> CK[Checks cycles + conflicts + expectations + impact]
  CK -->|FAIL row| BL[Block merge and build]
  BL --> DR[Failing sample + SQL drill]
  DR --> HN{Human fix amend downgrade}
  HN -->|fix| PR
  HN -->|downgrade| DG[Approval required - human-only]
  CK -->|pass| RV[Review marks + blast radius + policy trace]
  RV --> MG{Merge w/ build options - human-only}
  MG -->|Amend| PR
  MG -->|Reject| RJ[Audited rejection receipt]
  MG -->|approve| FF{Fast-forward?}
  FF -->|no| RB[Rebase card]
  RB --> PR
  FF -->|yes| RN[Refs move + manifest release - receipt]
  RN --> RH[Run History 05-2]
  RH --> RS[Resume - pinned bindings replay]
  RH --> BF[Backfill - new runs pinned]
  RH --> CX[Cancel run - receipt]
  RH --> DL[Download artifact + create branch from run]
  AG[Agent drafts] -.-> EX[Add expectation - pending-approval]
  EX -.-> EV[Evaluate now - pass fail not-evaluated]
  EV -.-> DD[Delete expectation - typed confirm]
  AS --> TS[Target-state toggle - declare desired table state]
  TS --> CD[Compiler dry-run - derived steps + errors + warnings]
  CD -->|errors| TS
  CD -->|valid| HN2{Ejecutar run - human-only gate}
  HN2 -->|approve| RN2[Run - target-state receipt - undo = new receipt]
  RH --> DRF[Drift remediation card - root cause + plan]
  DRF --> DRC{Aprobar plan - human - REJECT-SELF}
  DRC -->|approve| DRR[Remediation receipt - undo = new receipt]
  DRC -->|reject| DRJ[Rejection receipt - failure stays open]
  CMP2[Compiler unreachable] -.-> RX2[Target-state apply disabled - fail-closed]
  PO[Policy store outage] -.-> MX[Merge + deploy disabled - fail-closed]
  SS[Snapshot store down] -.-> RX[Resume + backfill disabled - fail-closed]
```

Flagship agent lane (agent-drafted proposal, human merge — `10-FLOWS.md` J7):

```mermaid
sequenceDiagram
  actor H as Human
  participant R as Agent rail
  participant G as MCP gateway
  participant S as Proposal Review
  participant L as Receipts ledger
  H->>R: draft a pipeline that ingests X and profiles it
  R->>G: tools/call draft steps into open DAG
  G-->>S: unsaved draft steps + explanations
  H->>S: Save and open proposal
  R->>G: draft proposal + blast radius
  G-->>S: split diff + checks + expectations
  Note over R,H: REJECT-SELF — agent never merges its own proposal
  H->>S: Merge w/ build options — human-only
  S->>G: POST /v1/ontology/branches/{name}/merge
  G-->>L: receipt + lineage edge + manifest
```

Human lane at parity (same artifact + receipt shape, actor differs):

```mermaid
sequenceDiagram
  actor H as Human
  participant U as Pipeline Builder
  participant G as Pipelines API
  participant S as Proposal Review
  participant L as Receipts ledger
  H->>U: add steps and wire edges
  U->>G: POST /v1/pipelines/{id}/validate
  G-->>U: errors warnings execution order
  H->>U: Save
  U->>G: PUT /v1/pipelines/{id} with steps
  H->>S: open proposal + run checks
  S-->>H: split diff + blast radius
  H->>S: Merge w/ build options — human-only
  S->>G: refs move + manifest release
  G-->>L: receipt + lineage edge + manifest
```

Wave-2 lane (target-state authoring + drift remediation — both drivers at parity):

```mermaid
sequenceDiagram
  actor H as Human - data engineer
  participant AG as Agent - rail
  participant UI as Pipeline editor + run history
  participant L as Receipts ledger
  AG->>UI: declare target state for ds.orders_clean
  H->>UI: declare the same artifact at parity
  UI->>UI: compiler dry-run - 5 derived steps - 0 errors - 1 warning
  Note over AG,H: the run gate is human-only - the agent never starts it
  H->>UI: Ejecutar run
  UI->>L: target-state receipt - undo = new receipt
  UI->>AG: run-9081 failed - drift evidence
  AG->>UI: root cause + remediation plan proposal
  Note over AG,H: REJECT-SELF - agent never approves its own plan
  H->>UI: Aprobar plan
  UI->>L: remediation receipt - undo = new receipt
```

---

## Evidence index & known gaps (doc-truth)

- Verified mounts: `apps/core/api.py` (`/pipelines`, `/jobs`, `/artifacts`, `/presets`, `/versioning`, `/approvals`, `/governance`, `/admin`) · schemas confirmed in `apps/pipelines/api.py`, `apps/workflows/api.py`, `apps/versioning/api.py`, `apps/versioning/runner.py`, `apps/core/lib/contracts.py`.
- UI evidence: `dashboard/src/views/view-pipelines.ts` (DAG editor, validation panel, pan/zoom/connect, create dialog), `view-pipelines-base.ts`, `view-pipelines-types.ts`, `view-jobs.ts`.
- **Gaps found:** (1) typed transform boards + pseudocode + 500-row per-node preview have no UI/API — `spec-only`; (2) proposal object (split diffs, review marks, partial-failure report, cycle view) has no backend resource — `spec-only` (diff/merge for schema branches is live; pipeline proposals compose from `/v1/versioning` + `/v1/approvals`); (3) data-expectation CRUD/evaluation has no endpoint (only the contract model + read inventory) — `spec-only`; (4) Gantt build details view `spec-only` (run records + artifacts live); (5) `PipelineOut.version` exists for optimistic concurrency but the UI does not yet surface conflict handling — AC-05-004/05 depend on it; (6) **wave-2 `spec-only · gap`:** the target-state declarative compiler (derived DAG + dry-run) and the drift-remediation engine have no backend — VOY-05-901…-905 are designed-forward and must render honest `unavailable`/empty until built (never a fabricated derived DAG or a fake remediation).
