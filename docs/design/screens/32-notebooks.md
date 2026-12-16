# VOY-UIUX-F-32 — Notebooks (coautoría · celdas Python/SQL/Scala/R · auto-versiones + Git · visual transform)

**Compliance:** ISO/IEC/IEEE 29148:2018 · ISO 9241-11 · ISO 9241-210 · ISO/IEC 25010:2023 ·
WCAG 2.2 AA · EN 301 549
**Status:** Screen specification of record (forward screen — UI `spec-only`). Honesty markers used
throughout: `live` / `partial` / `spec-only · gap` / `[inferred]` / `[unverified]`, bound to the code
inventory of 2026-12-15. **No notebook backend exists today** — no `notebook` router, kernel or
presence service is mounted in `apps/core/api.py`; every notebook binding is `spec-only · gap`
except the live substrates named in §9 (SQL engine, versioning store, dashboards/jobs/approvals).
**Scope reversal (honesty, 2026-12-16):** this screen **REVERSES** the prior scope cut "SQL-first,
notebooks out" recorded in `research/leading-systems-benchmark.md` §2.1 register row "Notebooks +
repos + jobs-as-code" (`partial` — "no notebook runtime" · decision "Decide scope: SQL-first,
notebooks out"). The reversal is a **mandate change of 2026-12-16** — "every capability needed to
be the best data-agentic system in the world" — not new evidence of a shipped runtime. Nothing
here is claimed implemented.
**ID scheme:** requirements `VOY-32-<nnn>`; acceptance `AC-32-<nnn>`.
**Visual contract:** `docs/design/mockups/32-notebooks.html` (source of truth for the UI — every
button, pill and Spanish copy string in this spec is quoted from it).
**Parent docs:** `screens/03-sql-search.md` (editor-screen patterns, buffer restatement law) ·
`screens/06d-scraper-builder.md` (spec skeleton + DUAL-DRIVE law) · `screens/04-ontology.md`
(comment-thread pattern) · `screens/11-workspaces-dashboards.md` (dashboard target) ·
`screens/15-receipts-ledger.md` (receipts; undo = new receipt) · `screens/19-workflows-scheduler.md`
(jobs target) · `screens/20-compute-runtime.md` (compute targets) · `02-UIUX-SPEC.md`
(VOY-UIUX-D-01 dual-drive, VOY-UIUX-D-02 LLM-agnostic) · `09-AGENTIC-ADMIN.md` (§8 states,
AC-AG-003 REJECT-SELF) · `10-FLOWS.md` (J4) · `08-PALANTIR-BENCHMARK.md` (§8) ·
`research/leading-systems-benchmark.md` (§2.1 row + §2.1a + §2.2).
**Tokens:** `docs/design/tokens/voyant-tokens.json` referenced **by name only** — raw hex is a gate
violation. The LLM behind YACHAQ.AI is **LLM (configurable, System Settings)** — VOY-UIUX-D-02.
Code languages (Python, R, Scala, SQL) are allowed strings; no model/brand names anywhere.

---

## 1. Purpose + user stories

Notebooks is the **collaborative, governed coding surface**: humans and agents co-author notebooks
of code cells (Python · SQL · Scala · R) and markdown cells, run them (honest about what really
executes), comment inline, and get **automatic versioning + a Git panel**. A low-code **visual
transform** generates code **into a visible cell — never hidden**. Notebooks convert to dashboards
(11) keeping their live query binding, export HTML/IPython, attach compute (20), schedule jobs
(19) and share with RBAC. Publishing, sharing, dashboard-publishing, job registration and deletion
are **human-only**; the agent co-authors, runs (sandboxed, receipted) and proposes — never
publishes its own version.

**Ownership (adjudication `research/2026-12-16-overlap-adjudication.md` O-39 · O-31).** **Cells +
versions** are owned exclusively by this screen: 11's dashboard-widget traceability **cites + deep
links** here (owner = 32), and the dashboard artifact + publish gate belong to 11 (§4.2 there) —
the 32→11 convert is one-way. The **buffer restatement law** (VOY-32-011) is restated here as the
screen's core operating law: **the agent cannot run unseen code** — every proposed line is restated
into the visible buffer before execution and no receipt may claim an unobserved result. Exports go
through **21's export menu** (O-31 — export owner) — `Exportar HTML` / `Exportar IPython` route
into that one dialog instead of carrying their own export pipeline.

- **US-32-A** *Data scientist:* "As a scientist I write Python and SQL cells side by side, run each
  cell, see table/chart outputs with snapshot citations, and roll back with a diff of any version."
- **US-32-B** *Analyst:* "As an analyst I build a filter in the visual transform and watch the code
  appear in the cell — I can read and edit exactly what will run."
- **US-32-C** *Agent (co-author role):* "As an agent with granted tools, I propose cells with code,
  explanation and citations, run them in a sandbox, and comment — I never publish a version, never
  approve my own share request, and never claim a result I did not observe."
- **US-32-D** *Auditor:* "As an auditor I trace cell → run → receipt → version → publish, and I see
  honestly labeled gaps (kernel, compute attach, exports) instead of fake green."
- **US-32-E** *Ops lead:* "As an ops lead I convert a trusted notebook to a dashboard and register
  a scheduled job — both publish steps are mine, not the agent's."

### 1.1 DUAL-DRIVE (VOY-UIUX-D-01) — agent lane / human lane / meeting points

| Lane | Surface on this screen | Powers | Limits |
|---|---|---|---|
| Agent-driven | YACHAQ.AI chat + tool-call cards over the same editor; agent proposes into the same cell buffer and the same comment threads (`voyant.notebook.cell.propose`-class `[unverified]`, §9) | drafts cells with explanation + citations, runs cells in a sandbox within grants, proposes visual transforms and comments, requests publish/share/job (for human decision) | **never publishes its own notebook version** (human-only); **never approves its own share/publish/job request** (REJECT-SELF, AC-AG-003 — affordance hidden + service fail-closed); never executes code outside a sandbox; never claims a result it did not observe (buffer restatement law, parity `03`); never attaches compute or holds Git credentials; unpermitted tools invisible (fail-closed) |
| Human-driven | Editor (cell list, run controls, outputs), presence + comment threads, version history + Git panel, visual transform, Exportar HTML/IPython, Convertir a dashboard, Programar job, Compartir (RBAC), Publicar versión | authors/reorders cells, runs cells on attached compute, comments and resolves threads, reviews diffs, publishes versions, approves shares and jobs, deletes (typed confirm) | every agent draft lands in the same buffer/thread and passes the same approval gates (J4); policy-store down disables all mutating controls (fail-closed) |

**Where the lanes meet:** (1) **buffer restatement gate** — an agent-proposed cell is restated into
the visible cell before any execution ("el buffer que ves es exactamente lo que se ejecuta"); the
human runs it or approves the run, so the agent lane is legible by construction (parity `03`
AC-03-005); (2) **approval gates** — version publish requests, share requests, dashboard-publish
and production job registration route to `/v1/approvals` (14) and `Approve` is hidden for the
requesting agent principal (REJECT-SELF); (3) **shared receipts** — agent sandbox runs, human runs,
auto-versions and publishes all land in the one forward-only ledger (15) with `audit_id`, actor
and lane; undo = a **new** receipt (e.g. `nb-version-revert`).

**VOY-UIUX-D-02 (LLM-agnostic law):** the agent lane runs through an **LLM (configurable, System
Settings)**; no model branding appears in chat, receipts or generated code — provenance chips name
the *lane* ("agent draft", `agente m-31`), never a vendor.

### 1.2 Requirement register (shall)

| ID | Requirement (shall) | AC |
|---|---|---|
| VOY-32-001 | The notebooks list shall render per notebook: owner, language mix (Python · SQL · Scala · R counts), last editor + age, Git status (`●sync` / `●1 commit sin push`) and compute attached — with honest badges `SIN PUSH` / `SIN COMPUTE` when absent | AC-32-001 |
| VOY-32-002 | The editor shall render a cell list of code and markdown cells with per-cell language pill, execution counter and run controls (`Ejecutar celda`, `Ejecutar todo`, `Reiniciar kernel`) labeled with honest execution scope (SQL → `live` engine; Python/Scala/R → sandbox `spec-only · gap`) | AC-32-002 |
| VOY-32-003 | Outputs shall render as tables, charts or errors with snapshot citations (`ventas-2026@snap-8f3a`) and receipt ids; an error output shall render `resultado desconocido ≠ 0` — never a fabricated success | AC-32-003 |
| VOY-32-004 | Coauthoring presence (editor + active cell) and inline comment threads (04 pattern, including `agent-drafted comment — awaiting human review`) shall be shown per cell | AC-32-004 |
| VOY-32-005 | Automatic version history (auto snapshots + published versions) with `Ver diff`, and a Git panel (`Pull` / `Push`, branch status) shall be rendered; `Publicar versión` shall be human-only — and the `human-only` rule renders **inside the affordance** (`Publicar versión · solo humano`, control label/badge), never prose-only | AC-32-005 |
| VOY-32-006 | The low-code visual transform shall generate code **into a visible, editable cell** ("el código SIEMPRE es visible") — code may never be hidden behind the visual layer | AC-32-006 |
| VOY-32-007 | `Convertir a dashboard` shall link to screen 11 keeping the live query binding; `Exportar HTML` / `Exportar IPython` shall render `spec-only · gap` until an export engine exists | AC-32-007 |
| VOY-32-008 | The compute picker shall offer personal compute and shared clusters (screen 20 targets) and label attach `spec-only · gap` — never showing attached compute that does not exist | AC-32-008 |
| VOY-32-009 | `Programar job` shall hand off to screen 19 and production job registration shall be human-only (agent may request, never register) — the `human-only` rule renders **inside the affordance** (`Programar job · solo humano`), never prose-only | AC-32-009 |
| VOY-32-010 | The share dialog shall enforce RBAC (notebook roles inherit workspace scope); agent-drafted share requests route to `/v1/approvals` and REJECT-SELF is enforced in UI (hidden affordance) and service (fail-closed) | AC-32-010 |
| VOY-32-011 | The agent lane shall co-author via propose-code + explanation + citations, run cells only sandboxed + receipted, and obey the buffer restatement law — never claiming an unobserved result | AC-32-011 |
| VOY-32-012 | Every write (cell edit, run, comment, version, publish, export, convert, share, job, delete) shall write a receipt to the ledger (15) with actor + lane; undo shall be a new receipt | AC-32-012 |
| VOY-32-013 | Cells + versions are owned by this screen (O-39): 11's widget traceability cites + deep links here; the buffer restatement law (VOY-32-011) is the screen's operating law — **the agent cannot run unseen code** | AC-32-013 |
| VOY-32-014 | The Git panel shall support **repo folders** (notebooks organized in folders synced with the repo) — Databricks adoption; folder moves are receipted like any write | AC-32-014 |
| VOY-32-015 | Agent-proposed changes (cells, edits, comments) shall be accepted/rejected **per proposed change** with visible accept/reject affordances — Databricks adoption; acceptance is human-only (REJECT-SELF) | AC-32-015 |
| VOY-32-016 | `Exportar HTML` / `Exportar IPython` shall route through 21's export menu (O-31, export owner) instead of carrying their own export pipeline | AC-32-016 |

## 2. High-fidelity annotated mock (from `32-notebooks.html`)

```
┌──────────────────────────────────────────────────────────────────────────────────────────────┐
│ A SHELL TOP BAR · tenant switcher · X-Tenant-ID bound · Cmd+K · INBOX · theme                  │
├──────────────┬─────────────────────────────────────────────────────────┬─────────────────────┤
│ B SHELL NAV  │ C NOTEBOOKS LIST · este workspace                       │ I  CELL INSPECTOR   │
│ (saas-       │  churn-features · nb-014 · owner María R.   3 EN LÍNEA   │  celda 2 · Python   │
│  sidebar)    │   Python 8 · SQL 2 · MD 3 · Git feat/churn ●sync [Abrir] │  language  Python · │
│  Mission     │  precios-ec-diario · nb-009 · owner Diego V.  SIN PUSH   │   SQL · Scala · R   │
│  Control …   │   SQL 6 · Python 2 · agente m-31 · 1 commit    [Abrir]   │  kernel    attach   │
│  Workspaces◄ │  ventas-informe · nb-003 · owner Ana T.   SIN COMPUTE   │   spec-only · gap   │
│  Approvals   │   R 5 · MD 4 · compute sin adjuntar            [Abrir]   │  exec      [3] 0.4s │
│  Receipts …  │  demo-visual-transform · nb-021 · OK            [Abrir]  │  compute   personal │
│              │─────────────────────────────────────────────────────────│   -py-01 · gap      │
│              │ D EDITOR HEADER · churn-features · nb-014                │  citations snap-8f3a│
│              │  pills: auto version v14 · Git feat/churn ●sync ·        │  receipts r-9102    │
│              │   compute attach spec-only gap · 3 en línea              │─────────────────────│
│              │  [Ejecutar todo] [Reiniciar kernel] [Nueva celda]        │ Compute picker · 20 │
│              │  [Visual transform] [Convertir a dashboard]              │  personal-py-01  on │
│              │  [Exportar HTML] [Exportar IPython] [Compartir…]         │  cluster-etl-02     │
│              │  [Programar job] [Publicar versión · human-only]         │  cluster-analitica  │
│              │  "SQL → /v1/sql/query live · Py/Scala/R → sandbox gap"   │   · cuota 3/8       │
│              │─────────────────────────────────────────────────────────│─────────────────────│
│              │ E CELL LIST                                           │ Buffer restatement  │
│              │  1 Markdown · churn por cohorte               [Comentar]│  "lo que ves es lo  │
│              │  2 Python [3] · tabla 3 filas · snap-8f3a   [Ejecutar] │   que se ejecuta"   │
│              │  3 SQL [1] · chart 3 cats · q-8852 · 2 cmts  [Ejecutar] │  agente jamás afirma│
│              │  4 Visual transform · código SIEMPRE visible            │  lo que no observó  │
│              │     chips: fuente · filtro · agrupar · métrica           │─────────────────────│
│              │     [Insertar celda generada]                           │ RECEIPT · sandbox + │
│              │  5 Python [2] · ERROR KeyError cohorte        [Ejecutar] │  receipt · publish  │
│              │─────────────────────────────────────────────────────────│  version human-only │
│              │ F COAUTORÍA · presencia + threads (patrón 04)           │  REJECT-SELF        │
│              │  María R. celda 2 · Diego V. celda 3 · agente propone   │                     │
│              │  3 comentarios · 1 borrador · [Añadir comentario]       │                     │
│              │  [Resolver]                                             │                     │
│              │─────────────────────────────────────────────────────────│                     │
│              │ G VERSIONES + GIT                                      │                     │
│              │  v14 auto · v13 auto · v12 publicada      [Ver diff]   │                     │
│              │  diff - groupby(region) + groupby(cohorte)              │                     │
│              │  branch feat/churn · [Pull] [Push] · credencial humana  │                     │
├──────────────┴─────────────────────────────────────────────────────────┴─────────────────────┤
│ J TOOL-SHEET · Tools · Notebooks: [Nueva celda] [Ejecutar celda] [Ejecutar todo]               │
│    [Visual transform] [Convertir a dashboard] [Exportar HTML] [Programar job] [Compartir]     │
│ K OVERLAYS · YACHAQ.AI chat (tool-call voyant.notebook.cell.run + RECEIPT r-9102) · Inbox      │
│    (Approve / Reject / Open · "the agent reads the same inbox")                               │
└──────────────────────────────────────────────────────────────────────────────────────────────┘
```

## 3. Layout regions (→ tokens, by name only)

| Region | Purpose | Geometry / tokens |
|---|---|---|
| A Shell top bar | Tenant switcher, command palette, INBOX trigger, i18n, theme | `layout.content-padding`, `theme.light.surface-elevated`, `zIndex.sticky` |
| B Shell nav | Global navigation (shipped `saas-sidebar`, `Workspaces` active) | `layout.sidebar-width` (240px) / `layout.sidebar-collapsed` (64px), `theme.light.surface-sidebar` |
| C Notebooks list | 4 rows: owner · language mix · last editor · Git status · compute + honest badges | `layout.table-row-height` (40px) rows, `typography.family.mono` sub-lines, `radius.full` pills |
| D Editor header | Notebook name, lifecycle pills, 10 header buttons, honest execution-scope receipt | `theme.light.surface-card`, pills `radius.full`, status = icon + label + text |
| E Cell list | 5 cells (Markdown · Python · SQL · Visual transform · error) with per-cell run/comment controls and outputs | `theme.light.surface-card`, `typography.family.mono` code, `theme.light.border` code gutters |
| F Visual transform | Low-code chips + **generated code always visible** + `Insertar celda generada` | `radius.full` chips, `theme.light.brand-tint` on active chips, code block = `typography.family.mono` |
| G Coauthoring | Presence pills + inline comment threads (04 pattern) + resolve bar | `thread`/`comment`/`draft`/`resolve-bar` patterns, `mention` links |
| H Versions + Git | Auto/published version rows, diff view, Git Pull/Push panel | `layout.detail-panel-width`-class rows, diff = mono + brand/ok text markers |
| I Cell inspector | Selected-cell fields, compute picker, buffer-restatement receipt | `layout.detail-panel-width` (400px) → 48px, `theme.light.surface-input`, mono values |
| J Tool-sheet | Eight screen tools (same tools the agent drives via J4) | bottom sheet, `shadow.glass`, `radius.lg` sheet corners |
| K Overlays | YACHAQ.AI chat window + Inbox window (shared controls) | `zIndex.modal`, `role="dialog"` pattern |

## 4. Buttons & controls (button-label parity with the mockup)

(The `solo humano` in-affordance markers of VOY-32-005/009, the per-change `Aceptar` / `Rechazar`
controls and the Git-folder rows are additions from the 2026-12-16 adjudication/adoption rows —
**the visual-contract mockup predates them and needs a matching mockup pass**; until then they carry
`spec-only · gap` like the rest of the module.)

| Control | Class | Behavior |
|---|---|---|
| `Abrir` ×4 (list rows) | ghost xs | Opens the notebook into the editor (region D–E); row badges (`SIN PUSH` / `SIN COMPUTE`) stay visible in the list |
| `Ejecutar todo` (header + tool-sheet) | primary xs | Runs every runnable cell top→bottom; each cell writes its own `nb-cell-run` receipt; a failing cell stops the cascade with `resultado desconocido ≠ 0` |
| `Reiniciar kernel` | ghost xs | Requests a kernel restart — **honest**: renders `kernel attach · spec-only · gap`; resets execution counters and never claims a live kernel when none is attached |
| `Nueva celda` (header + tool-sheet) | ghost xs | Appends a code/markdown cell; language selectable Python · SQL · Scala · R |
| `Visual transform` (header + chip row + tool-sheet) | ghost xs | Opens the low-code builder (chips: `fuente` · `filtro` · `agrupar` · `métrica`); every change regenerates visible code |
| `Insertar celda generada` | primary xs | Inserts the generated code as an ordinary editable cell — the code is **never hidden** (VOY-32-006) |
| `Ejecutar celda` (cells 2/5 + inspector + tool-sheet) | primary xs | Runs one cell: SQL → `POST /v1/sql/query` (`live`, read-only); Python/Scala/R → sandbox (`spec-only · gap`); always writes a receipt with actor + lane |
| `Comentar` (per cell ×5) | ghost xs | Opens/creates the inline comment thread for that cell (04 pattern) |
| `Añadir comentario` (thread) | ghost xs | Appends a human comment; agent-drafted comments carry the `draft` badge and need human review |
| `Resolver` (thread) | ghost xs | Resolves the thread — writes `nb-thread-resolved` receipt (undo = reopen, new receipt) |
| `Ver diff` ×2 (version rows) | ghost xs | Renders the diff view between the selected version and current (`- groupby(region)` / `+ groupby(cohorte)`) |
| `Pull` (Git panel) | ghost xs | Pulls the branch; writes `nb-git-pull` receipt |
| `Push` (Git panel) | ghost xs | Pushes the branch — **credential holder is human**; agent requests only (fail-closed), `nb-git-push` receipt |
| `Publicar versión` | primary xs | **human-only** (`Publicar versión · solo humano` in-affordance label, VOY-32-005): publishes the current notebook version (changelog + diff); agent-issued equivalent is refused (REJECT-SELF) and the affordance is hidden for the requester-agent |
| `Convertir a dashboard` (header + tool-sheet) | ghost xs | Converts to a dashboard (screen 11) keeping the **live query binding**; the publish step is human-only (06d-run-gate parity) |
| `Exportar HTML` / `Exportar IPython` (header + tool-sheet) | ghost xs | Routes into **21's export menu** (O-31 — the export owner) with the notebook artifact; the engine behind it renders `spec-only · gap` until one exists; the button never claims a downloaded artifact that does not exist |
| `Compartir…` / `Compartir` (header + tool-sheet) | ghost xs | Opens the RBAC share dialog (§5); share writes visibility → approval gate (14) |
| `Programar job` (header + tool-sheet) | ghost xs | Hands off to screen 19; **production job registration is human-only** (`Programar job · solo humano` in-affordance label, VOY-32-009) |
| `Aceptar` / `Rechazar` (per proposed change) | ghost xs | Accepts/rejects one agent-proposed change (cell, edit, comment) — **human-only** per change (VOY-32-015, Databricks adoption); the agent may re-propose, never self-accept |
| Git folder rows (Git panel) | ghost xs | Organize notebooks in repo folders synced with the branch (VOY-32-014, Databricks adoption); a folder move writes a receipt like any write |
| Compute picker chip rows | chips (select) | Selects `personal-py-01` (personal compute) / shared clusters (20 targets); attach is `spec-only · gap` |
| `Menú` / `Inspector` / `YACHAQ.AI` (topbar) | pane toggles | Collapse/expand shell nav, detail panel, chat (shell law `00`) |
| `Inbox` bell (aria-label `Inbox`) | icon button | Opens the shared inbox overlay (parity `14`) |
| Chat/inbox shared controls | overlay window | `Minimize` · `Maximize` · `Close`; inbox rows `Approve` / `Reject` / `Open`; composer input + `arrow_upward` send; `YACHAQ.AI` fab (aria-label `YACHAQ.AI`) |

## 5. Forms & fields

**Notebook header:** name `churn-features · nb-014` (editable, renames list + header) · pills `auto
version v14` · `Git feat/churn ●sync` · `compute attach · spec-only · gap` · `3 en línea`.

**Cell record** (every cell): `type` (`code` / `markdown`) · `language` (`Python` / `SQL` / `Scala` /
`R`) · `exec_count` (`[3]`) · `runtime` (`0.4s`) · `citations` (`ventas-2026@snap-8f3a · q-8841`) ·
`receipts` (`r-9102 run · r-9098 auto-version`) · `last_editor` (`Diego Vásquez · hace 12 min`).
Markdown cells show `editado por María R. · auto version v14`.

**Visual transform fields (chips):** `fuente ventas_2026` · `filtro región = Guayas` · `agrupar
cohorte` · `métrica churn_rate` — each chip regenerates the visible SQL block ("generado por el
transform visual · editable como cualquier celda"). Honesty receipt quoted: "low-code genera
código visible, nunca oculto · el agente puede proponer el mismo transform · undo = nueva versión".

**Share dialog (RBAC):** `Notebook *` · `Principals (users / workspace)` · `Rol (Viewer · Editor ·
Admin)` inheriting workspace scope · `Expira` · note "share escribe visibilidad → aprobación humana".
**Programar job dialog:** `Nombre *` · `Cron` · `Compute target` · "registro de job en producción =
human-only". **Delete:** typed confirm (`escriba ELIMINAR`) — human-only.

**Inspector fields (celda 2):** `language` `Python · también SQL · Scala · R` · `kernel` `kernel
attach · spec-only · gap` · `exec count` `[3] · 0.4s` · `compute` `personal-py-01 · spec-only · gap`
· `last editor` · `citations` · `receipts`. **Compute picker:** `personal-py-01 · personal compute`
(selected) · `cluster-etl-02 · shared` · `cluster-analitica-01 · shared · cuota 3/8` + gap receipt
("jamás se muestra compute adjunto que no exista"). **Buffer restatement (quoted):** "la celda que
ves es exactamente lo que se ejecuta · el agente nunca ejecuta código que no está reescrito en el
buffer visible · jamás afirma un resultado que no observó".

## 6. State matrix (all nine states per `09 §8` + lifecycle)

| State | Rendering rule |
|---|---|
| **empty** | Editorial voice (`typography.family.editorial`, italic): "Aún no hay notebooks — crea el primero"; no fabricated rows or outputs |
| **loading** | Skeleton cell rows + `aria-live="polite"`; run buttons show spinner and stay disabled |
| **denied (403/401)** | Hard denial card: reason (`execute:notebook` / tenant binding), request id, "no data shown". JWT↔`X-Tenant-ID` mismatch → 403 card (parity `03`) |
| **degraded (policy-store down)** | Fail-closed banner `theme.light.warning-bg`: "Governance unavailable — ejecutar, publicar y compartir están denegados"; all mutating controls disabled |
| **partial-data** | Missing compute/Kernel render `SIN COMPUTE` / `spec-only · gap` badges; a run whose source snapshot is stale carries `stale` + timestamp; unknown ≠ 0 |
| **pending-approval** | Share / publish-version / job requests awaiting the human gate carry a chip + Approvals (14) link; timeout returns `expired` receipt — never auto-approved |
| **conflict** | Two editors on one cell → conflict banner with both revisions, `Amend` / `Overwrite` (typed confirm); agent proposals create a new draft, never clobber; undo = `nb-version-revert` as a **new** receipt |
| **offline** | Presence freezes with last-seen timestamps; run/publish/share disabled; local buffer retained and labeled; queued telemetry flushes on reconnect |
| **long-text / i18n** | ES-EC/EN strings wrap at `spacing.4`; code truncates + full value on focus; locale dates (`hace 12 min`, `14:31`); German-length labels wrap, never clip |

**Notebook lifecycle (pills in region D):** `draft` (warn) → `auto version` (ok, on every save) →
`publicada` (info, after human `Publicar versión`) → `dashboard linked` (ok, after human publish of
the conversion) → `job registered` (ok, after human job registration). Any failure returns to
`draft` with a receipt; nothing auto-publishes.

## 7. Permission & tenant matrix

| Action | Tenant admin | Editor (analyst/engineer) | Viewer | Agent (API principal) |
|---|---|---|---|---|
| Open notebook · edit cells · `Ejecutar celda` / `Ejecutar todo` | ✔ | ✔ (`execute:notebook`) | ✖ 403 | ✔ draft + sandbox run via granted tools only |
| `Nueva celda` · `Visual transform` · `Insertar celda generada` | ✔ | ✔ | ✖ | ✔ propose (never silent insert without buffer restatement) |
| `Comentar` / `Añadir comentario` / `Resolver` | ✔ | ✔ | read-only threads | ✔ propose comments — human review (`draft` badge) |
| `Ver diff` · version history | ✔ | ✔ | ✔ read-only | ✔ read |
| `Publicar versión` | ✔ | ✔ **if not the requester** | ✖ | ✖ **never** (AC-AG-003; affordance hidden + service fail-closed) |
| `Compartir…` (share grants) | ✔ | ✔ via `/v1/approvals` | ✖ | request only — **never approves its own share** (REJECT-SELF) |
| `Convertir a dashboard` publish · `Programar job` registration | ✔ (`write:jobs`) | ✔ **if not the requester** | ✖ | ✖ **never registers production jobs** |
| `Pull` / `Push` (Git) | ✔ | ✔ (Push = credential holder) | ✖ | ✖ never holds Git credentials |
| Compute attach (20) | ✔ | request only | ✖ | ✖ request only (`spec-only · gap`) |
| Delete notebook (typed confirm) | **human-only** | own notebooks, typed confirm | ✖ | ✖ **never deletes** |

Tenant rule: every route tenant-scoped (`X-Tenant-ID` bound to JWT; mismatch 403). Cross-tenant
notebook ids → 404/403, never a leak.

## 8. AGENT CONTRACT (this screen)

- **Tools invocable here (via `POST /mcp-gateway/tools/call`):** `voyant.notebook.cell.propose`,
  `voyant.notebook.cell.run`, `voyant.notebook.comment.propose`, `voyant.notebook.version.request`,
  `voyant.notebook.share.request` — **all `[unverified]`**, pinned at implementation from
  `GET /mcp-gateway/tools/list` (the registry inventory of 2026-12-15 contains **no**
  `voyant.notebook.*` tool — §10). Live tools the notebook may lean on: `voyant.sql` (SQL cells),
  `voyant.tables.list|columns`. Unpermitted tools are **invisible** (fail-closed, `09 §1`).
- **Buffer restatement law (normative, parity `03` AC-03-005):** agent-proposed code is restated
  into the visible cell **before** any execution; the agent never executes code the human cannot
  see in the buffer, and never reports an output it did not observe in the sandbox result
  ("jamás afirma un resultado que no observó").
- **Sandboxed execution:** agent cell runs execute in the agent sandbox (20 J4-class, isolated,
  no mounted secrets) and are labeled `sandbox + receipt` — never presented as a production run.
- **REJECT-SELF:** the agent never publishes a notebook version, never approves its own share /
  publish / job request, never resolves a human's thread on their behalf — affordance hidden in UI
  **and** refused fail-closed at the service with a denial receipt (AC-AG-003).
- **Citations required:** every proposed cell carries its data citation (`snapshot` / `query_id`);
  a proposal without a citation is refused at the gateway.
- **Forbidden moves:** never see/set/echo secrets or Git credentials; never attach compute; never
  fabricate outputs, presence or versions; DENY is terminal per call (no silent retry); never mark
  a human's needs-you item done.
- **Receipts:** every gateway invocation returns `audit_id`; each propose, sandbox run, comment,
  auto-version, publish, export, convert, share and job event writes a receipt + lineage edge.
  Denied calls emit no lineage. Undo = `nb-version-revert` — a **new** receipt.

## 9. API bindings (honest — inventory 2026-12-15; notebook surfaces are `spec-only · gap`)

| Mount | Routes | Status | Used by |
|---|---|---|---|
| `/v1/sql` (`sql_router`) | `POST /query` (`live`, read-only Trino client) | `live` | SQL cells (`Ejecutar celda`) — the only cell language with a live engine today |
| `/v1/versioning` (`versioning_router`) | `GET/POST /datasets`, `/refs` (+ `/refs/{name}/move`), `GET /snapshots` (+ `/verify`), `GET/POST /manifests` (+ `/release`, `/merge`) | `live` store | **Intended** substrate for auto-version snapshots, refs = branch analogue, diff + merge (`partial` — no notebook object binds to it yet) |
| `/v1/dashboards` (`dashboards_router`) | dashboards CRUD | `live` | `Convertir a dashboard` target (11) — notebook→dashboard binding `spec-only · gap` |
| `/v1/jobs` (`jobs_router`) | jobs CRUD | `live` | `Programar job` target (19) — scheduler runner absent (`06e` gap); registration human-only |
| `/v1/approvals` + `/v1/workspaces` | approval + workspace share spine | `live` | Share/publish/job gates (14) — REJECT-SELF enforced here |
| `/v1/mcp-gateway` | `tools/list`, `tools/call` | `live` gateway | Agent lane — `voyant.notebook.*` names `[unverified]` |
| notebook CRUD · cell kernel · presence · comments · export HTML/IPython · compute attach · Git sync | — | **`spec-only · gap`** | No router exists; UI renders these surfaces as forward specs with gap labels (§10) |

**Gap register (honest):** (1) **no notebook runtime** — Python/Scala/R cells have no engine; the
run receipt must read `sandbox · spec-only · gap` until one exists; (2) **kernel attach/restart** is
`spec-only · gap` — `Reiniciar kernel` never fakes a live kernel; (3) **compute attach** is
`spec-only · gap` (compute abstraction unpinned, `research` §2.1 serverless row); (4) **export
HTML/IPython** has no engine — buttons render the gap label and never imply a download;
(5) **Git panel** is `spec-only · gap` — `/v1/versioning` refs are a version store, not a git
remote; `Push` stays credential-human; (6) **coauthoring presence/CRDT** unverified; (7) `Ejecutar
todo` cascades through the same honest per-cell scope labels.

## 10. Honesty register (doc-truth — every unverified claim named)

| Claim in UI/spec | Marker | Evidence |
|---|---|---|
| Notebook list/editor/cell storage | `spec-only · gap` | no `notebook` router in `apps/core/api.py` (35 mounts checked 2026-12-15) |
| Python · Scala · R cell execution | `spec-only · gap` | no notebook runtime anywhere in `apps/` or `dashboard/src/` (grep 2026-12-16) |
| SQL cell execution | `live` | `POST /v1/sql/query` (03-1) — read-only engine |
| Kernel attach / `Reiniciar kernel` | `spec-only · gap` | no kernel service |
| Compute attach (personal/shared) | `spec-only · gap` | compute abstraction unpinned (20; research §2.1 "Serverless compute" row) |
| Auto-version snapshots + diff | `partial` | `/v1/versioning` store `live`; notebook binding `spec-only · gap` |
| Git branch / Pull / Push | `spec-only · gap` | no git integration; versioning refs ≠ git remote |
| Visual transform codegen | `spec-only · gap` | no codegen engine; Monaco editor `live` (03-1) is the rendering substrate |
| Convert to dashboard + live binding | `partial` | `/v1/dashboards` `live`; notebook→dashboard binding `spec-only · gap` |
| Export HTML / IPython | `spec-only · gap` | no export engine (only `/v1/export/ontology` portable export exists) |
| Jobs-from-notebook | `partial` | `/v1/jobs` `live`; scheduler runner absent (06e gap); registration human-only |
| Share RBAC | `partial` | `/v1/approvals` + `/v1/workspaces` `live`; notebook-share object `spec-only · gap` |
| MCP tool names `voyant.notebook.*` | `[unverified]` | registry inventory has no notebook tools — pinned at implementation |
| Databricks notebook marketing strings (§11) | `[unverified]` | quoted in the 2026-12-16 mandate brief; **not** fetched into the research register |

## 11. Benchmark traceability + why-we-differ

| Requirement ID | Screen surface | Benchmark anchor | Why we differ |
|---|---|---|---|
| VOY-32-002 | Multi-language cells Python · SQL · Scala · R | research §2.1 row **"Notebooks + repos + jobs-as-code"** (line ~88) — the row this screen **REVERSES** ("SQL-first, notebooks out" → notebooks IN, 2026-12-16 mandate change) + peer copy "Write code in Python, R, Scala and SQL" `[unverified]` | Honest per-language execution scope: SQL = `live` engine; Python/Scala/R = sandbox `spec-only · gap` — peers sell one runtime, we label what runs |
| VOY-32-004 | Coauthoring presence + inline comment threads | research §2 "AI-generated comments with human review" (04, CLONE+AGENTIC) + peer copy "coauthoring, commenting" `[unverified]` | Agent comments are drafts awaiting human review; presence names the lane ("agente m-31 · propone") |
| VOY-32-005 | Auto-versioning + Git panel + `Ver diff` | `08-PALANTIR-BENCHMARK.md` §8 must-clone **#11** publishing/versioning + changelog diffs and **#7** Branch → Proposal → Checks → Merge + peer copy "automatic versioning, Git integrations" `[unverified]` | Every version is a receipted snapshot; `Publicar versión` is human-only and merge semantics live in the **live** `/v1/versioning` manifests engine (`/release`, `/merge`) |
| VOY-32-006 | Visual transform → visible generated code | `08` §8 must-clone **#4** typed transforms + per-node preview + expectations that fail builds + peer copy "low-code visual tools generate the code that's running in the background" `[unverified]` | **We never run code "in the background"**: the generated code is always visible and editable in the cell — inspectability beats convenience |
| VOY-32-007 | Convert to dashboard + export HTML/IPython | `08` §8 must-clone **#9** variable-mediated widget wiring + **#3** action types spine (undo + action log) + peer copy "notebook→dashboard always up to date · export HTML and IPython Notebook" `[unverified]` | The conversion keeps the **live query binding** and is published by a human; exports render `spec-only · gap` instead of faking an artifact |
| VOY-32-010 | Share RBAC + REJECT-SELF | `08` §8 must-clone **#15** access grants + Request-access + Approvals inbox + **#12** typed agent tool picker + confirm-before-write | Agent share requests route to `/v1/approvals` and the agent can never approve them (UI-hidden + service fail-closed) |
| VOY-32-011 | Agent co-author + sandbox runs | research §2.1a notebook-adjacent rows: "Genie Code" family delta, "Agent Bricks", "Spark Declarative Pipelines — agents declare target data states" | Buffer restatement law + citation-required proposals + "never claims an unobserved result" — the agent lane is auditable cell by cell |
| VOY-32-008/009 | Compute picker (20) · jobs (19) | research §2.1 "Serverless compute" + "Lakeflow Jobs" rows (both `partial`/`MISSING`) + peer copy "connect to personal compute" `[unverified]` | Attach and job-registration are labeled gaps and gated human-only instead of implied |
| VOY-32-013 | Cells + versions owner + buffer restatement law | Adjudication O-39 (owner = 32; 11 cites + links) + `research/2026-12-16-overlap-adjudication.md` G-law on buffer restatement | One cell/version store, one operating law: the agent cannot run unseen code — restated before every run |
| VOY-32-014 | Git folders (repo organization) | `research/2026-12-16-exceeds-register.md` §4.2 adoption row (Databricks: Git folders / repo-organized notebooks) — ADOPT | Folder structure synced with receipts — every move is an audited write |
| VOY-32-015 | Per-change accept/reject of agent proposals | Exceeds-register §4.2 adoption row (Databricks: accept/reject per proposed change) — ADOPT | Acceptance is human-only per change (REJECT-SELF) instead of an all-or-nothing merge |
| VOY-32-016 | Exports via 21's export menu | Adjudication O-31 (export owner = 21) | One export menu, one receipt chain (21) instead of per-screen export pipelines |

**Where Voyant exceeds:** receipts + undo-by-new-receipt on every cell run/version/export ·
REJECT-SELF on publish/share/job (peers gate by role only) · buffer restatement law (the agent can
never run code the human has not seen) · generated code always visible (peers hide it "in the
background") · unknown ≠ 0 error semantics · per-language execution honesty · AEGIS fail-closed
policy engine. Databricks Notebooks ships a superb authoring runtime; Voyant ships the **governed**
one — and says exactly where the runtime does not exist yet.

## 12. Flows — `VOY-DESIGN-10` J4 + Mermaid

**(a) COMPLETE ACTION FLOWCHART** — every §4 button → decisions → `human-only` gates →
`fail-closed` branches → named receipt writes:

```mermaid
flowchart TD
  M[Notebook module actions] --> AB[Abrir notebook desde la lista]
  AB --> HDR[Editor header - auto version v14 - Git pill - compute pill]
  HDR --> NC[Nueva celda - code or markdown]
  NC --> ED[Edit cell - language Python SQL Scala R]
  ED --> EC[Ejecutar celda - Ctrl+Enter]
  HDR --> EA[Ejecutar todo - top to bottom - stops on error]
  EA --> EC
  EC --> LG{Cell language}
  LG -->|SQL| SQ[POST /v1/sql/query - read-only engine - live]
  LG -->|Python Scala R| SB[Sandbox runtime - spec-only gap]
  SQ --> OUT[Output table or chart + snapshot citation]
  SB --> OUT
  SB -->|error| ER[Error output - resultado desconocido distinto de cero]
  ER --> ED
  OUT --> R1[Receipt nb-cell-run r-9102 + lineage edge + buffer restated]
  HDR --> RK[Reiniciar kernel - honest kernel state]
  RK --> R2[Receipt nb-kernel-restart-request - spec-only gap]
  HDR --> VT[Visual transform builder]
  VT --> GEN[Generated code shown in a visible cell]
  GEN --> IG[Insertar celda generada - editable like any cell]
  IG --> ED
  IG --> R3[Receipt nb-cell-generated-inserted]
  HDR --> CM[Comentar on a cell - thread pattern 04]
  CM --> AC2[Añadir comentario]
  AC2 --> CR{Comment authored by}
  CR -->|agent| DFT[Draft badge - awaiting human review]
  CR -->|human| R4[Receipt nb-comment-added]
  DFT --> R4
  CM --> RS[Resolver thread]
  RS --> R5[Receipt nb-thread-resolved - undo = reopen]
  HDR --> VD[Ver diff between versions]
  VD --> VH[Version history - auto snapshots + published]
  VH --> PV[Publicar versión - HUMAN ONLY]
  PV -->|agent requester| RSF[DENY fail-closed + denial receipt - REJECT-SELF]
  PV -->|human publish| R6[Receipt nb-version-published + changelog diff]
  HDR --> PL[Pull from Git]
  PL --> R7[Receipt nb-git-pull]
  HDR --> PS[Push to Git]
  PS --> PG{Git credential holder is human}
  PG -->|agent request| RSF
  PG -->|human push| R8[Receipt nb-git-push]
  HDR --> EH[Exportar HTML]
  EH --> R9[Receipt nb-export-html - export engine spec-only gap]
  HDR --> EI[Exportar IPython]
  EI --> R10[Receipt nb-export-ipython - export engine spec-only gap]
  HDR --> CD[Convertir a dashboard]
  CD --> CDG{Human publishes the dashboard}
  CDG -->|agent self publish| RSF
  CDG -->|human publish| R11[Receipt nb-dashboard-converted - live query binding kept - screen 11]
  HDR --> PJ[Programar job]
  PJ --> PJG{Production job registration - HUMAN ONLY}
  PJG -->|agent request| APR[Approval request routed to inbox 14]
  PJG -->|human register| R12[Receipt nb-job-registered - screen 19]
  HDR --> SH[Compartir dialog - RBAC]
  SH --> SHA{Approval - share writes visibility}
  SHA -->|agent requester| RSF
  SHA -->|human approve| R13[Receipt nb-share-granted + visibility diff]
  HDR --> CP[Compute picker - personal or shared target]
  CP --> CPT{Attach compute - spec-only gap}
  CPT --> R14[Receipt nb-compute-attach-requested - screen 20]
  HDR --> DL[Delete notebook - typed confirm - HUMAN ONLY]
  DL -->|agent| RSF
  DL -->|human typed confirm| R15[Receipt nb-notebook-deleted - undo = new receipt]
  ASK[YACHAQ.AI lane - propose cell with code + explanation + citations] --> RST[Buffer restatement into the visible cell]
  RST --> SB
  SB --> SH2[Sandboxed run observed + receipted - never claims unobserved results]
  SH2 --> R1
  APR --> IA{Human decision in inbox 14}
  IA -->|Approve| R12
  IA -->|Reject| RJ[Terminal - reason + receipt retained]
  RSF --> RJ
  FC[Policy store down] -.->|fail-closed| DIS[All mutating actions disabled + banner]
```

- Lane rule (J4): propose/edit → restate → run (honest scope) → comment/version → **human publish**
  → **human share/job/dashboard decisions**. All human-only gates are fail-closed: an agent-issued
  publish, share approval, job registration or delete is refused with a denial receipt (AC-AG-003).

**(b) AGENT-LANE** (YACHAQ.AI co-authors the mockup's celda 4):

```mermaid
sequenceDiagram
  participant H as Human - analyst
  participant A as YACHAQ.AI agent - governed tools
  participant G as MCP gateway
  participant N as Notebook editor 32
  participant R as Receipts ledger
  H->>A: propón una celda de churn por cohorte con citas
  A->>G: GET /mcp-gateway/tools/list
  G-->>A: exact tool set under grant - voyant.notebook.cell.propose [unverified]
  A->>N: propose code + explanation + citations into celda 4
  N->>N: buffer restatement - the visible cell is exactly what runs
  A->>G: voyant.notebook.cell.run - sandbox
  G-->>N: 3 filas observadas + audit_id
  N->>R: RECEIPT nb-cell-run + snapshot citation - actor agent
  A->>N: propose comment on celda 3 - draft badge
  Note over A,H: REJECT-SELF — the agent cannot publish its own version nor approve its own share request
  H->>N: Publicar versión v15 - HUMAN ONLY
  N->>R: receipt nb-version-published - undo = new version
  R-->>H: receipt + undo handle - shared shape
```

**(c) HUMAN-LANE** (parity: same artifact and receipt shape, actor differs):

```mermaid
sequenceDiagram
  participant HU as Human - analyst
  participant A as YACHAQ.AI agent - observer only
  participant UI as Notebook editor 32
  participant V as Versioning store - live substrate
  participant R as Receipts ledger
  HU->>UI: Nueva celda + edit Python + Ejecutar celda
  UI->>V: auto version snapshot v14
  V-->>UI: snapshot ref + content hash
  HU->>UI: Visual transform + Insertar celda generada
  HU->>UI: Comentar + Resolver thread
  UI->>R: receipts nb-cell-run nb-cell-generated-inserted nb-thread-resolved - shape identical to agent lane
  HU->>UI: Ver diff + Publicar versión - HUMAN ONLY
  UI->>R: nb-version-published + changelog diff
  Note over A,HU: REJECT-SELF — the agent observes and may draft, but cannot publish a version, approve a share, register a job or delete on the human's behalf
  HU->>UI: Compartir + Programar job + Convertir a dashboard
  UI->>R: nb-share-granted nb-job-registered nb-dashboard-converted
```

- Parity rule: both lanes produce the identical cell/notebook artifact schema and the identical
  receipt shape; the only asymmetry is the human-only power set (publish-version, share-decide,
  job-registration, dashboard-publish, delete) and the REJECT-SELF guard (AC-AG-003).

## 13. Accessibility (WCAG 2.2 AA · EN 301 549)

- Focus ring: `border.width.focus-ring` (2px) `theme.light.border-focus` + 2px offset (2.4.7);
  cell list, code blocks, chips and tool-sheet reachable in §4 order; code blocks scrollable by
  keyboard (2.1.1/2.1.2, no trap).
- Color never the only signal (1.4.1): badges `SIN PUSH` / `SIN COMPUTE` / `ERROR` / `draft` carry
  text + icon; diff lines pair `-` / `+` markers with wording, never hue alone.
- Contrast: body `theme.light.text-primary` on `theme.light.surface-card` (AA); brand text via
  `theme.light.brand-text` / `theme.dark.brand-text`.
- Live regions: cell runs announce `exec [n] · rows` via `aria-live="polite"`; errors and denial
  cards announce via `role="alert"` (3.3.1/3.3.3 with cause + next action).
- Icon-only controls carry aria-labels (`Inbox`, `YACHAQ.AI`, `Colapsar menú`, `Colapsar inspector`);
  run buttons are icon + text.
- Motion: `motion.duration.*`; `prefers-reduced-motion: reduce` → `motion.duration.reduced`
  (2.3.3 / 2.2.2). Presence animations pause when the tab is hidden.
- Targets ≥24×24 CSS px on cell controls, chips and decision buttons (2.5.8). Code font size
  respects text spacing (1.4.12).

## 14. Telemetry + acceptance criteria

Telemetry (to `/alerting` + audit): `voyant.ui.nb.list_opened`, `nb.cell_created`, `nb.cell_run`
(+ language, ms, rows, lane), `nb.run_all`, `nb.kernel_restart_requested`, `nb.visual_transform_generated`,
`nb.cell_generated_inserted`, `nb.comment_added`, `nb.thread_resolved`, `nb.version_auto_snapshot`,
`nb.version_published`, `nb.git_pull`, `nb.git_push`, `nb.export_html`, `nb.export_ipython`,
`nb.dashboard_converted`, `nb.job_scheduled`, `nb.share_requested`, `nb.share_granted`,
`nb.compute_attach_requested`, `nb.agent_cell_proposed`, `nb.agent_run_sandbox`, `nb.denied`,
`nb.ws.disconnected`. Every event carries tenant, actor (user/agent), notebook id, `audit_id`.

| AC | Statement |
|---|---|
| AC-32-001 | The notebooks list renders owner, language mix (Python · SQL · Scala · R), last editor + age, Git status and compute for each notebook, with honest `SIN PUSH` / `SIN COMPUTE` badges instead of implied state. |
| AC-32-002 | The editor renders code and markdown cells with per-cell language pill, execution counter and `Ejecutar celda` / `Ejecutar todo` / `Reiniciar kernel` controls whose honest scope label distinguishes the `live` SQL engine from the `spec-only · gap` sandbox. |
| AC-32-003 | Outputs render as tables, charts or errors with snapshot citations and receipt ids; an error renders `resultado desconocido ≠ 0` and never a fabricated success row. |
| AC-32-004 | Coauthoring presence (editor + active cell) and inline comment threads render per cell, and agent-drafted comments carry `agent-drafted comment — awaiting human review` until a human reviews. |
| AC-32-005 | Version history renders auto snapshots and published versions with `Ver diff` (e.g. `- groupby(region)` / `+ groupby(cohorte)`), the Git panel renders branch + `Pull` / `Push`, and `Publicar versión` is refused for the requesting agent (REJECT-SELF) in UI and service. |
| AC-32-006 | The visual transform inserts its generated code as a visible, editable cell — the code is never hidden behind the visual layer, and the honesty receipt states "low-code genera código visible, nunca oculto". |
| AC-32-007 | `Convertir a dashboard` links to screen 11 keeping the live query binding with human-only publish, and `Exportar HTML` / `Exportar IPython` render `spec-only · gap` and never claim an artifact that does not exist. |
| AC-32-008 | The compute picker offers `personal-py-01` (personal compute) and shared clusters (`cluster-etl-02`, `cluster-analitica-01 · cuota 3/8`), labels attach `spec-only · gap`, and never shows attached compute that does not exist. |
| AC-32-009 | `Programar job` hands off to screen 19 and production job registration is human-only — agent requests route to the approval inbox and never self-register (AC-AG-003). |
| AC-32-010 | The share dialog enforces RBAC with workspace-inherited roles, share writes pass `/v1/approvals`, and REJECT-SELF is enforced twice: affordance hidden for the requester-agent and service refusal fail-closed with a denial receipt. |
| AC-32-011 | The agent lane proposes cells with code + explanation + citations, executes only in a sandbox with a receipt, and obeys the buffer restatement law — no agent message or receipt may claim a result the sandbox run did not return. |
| AC-32-012 | Every write action (cell edit, run, comment, version, publish, export, convert, share, job, delete) writes a receipt with actor + lane to the ledger (15) and undo is recorded as a new receipt (`nb-version-revert`). |
| AC-32-013 | 11's widget traceability cites + deep-links this screen's cells/versions (no duplicated version store in 11), and no agent run executes code that was not restated into the visible buffer first (VOY-32-011). |
| AC-32-014 | The Git panel renders repo folders over notebook rows and a folder move writes a receipt; folder state honestly reflects sync status (`SIN PUSH` stays visible). |
| AC-32-015 | Each agent-proposed change renders its own `Aceptar` / `Rechazar` pair visible only to humans; the agent's accept attempt is refused (REJECT-SELF) with a denial receipt. |
| AC-32-016 | `Exportar HTML` / `Exportar IPython` open 21's export menu with the notebook artifact preselected; no second export pipeline or receipt chain exists on this screen (O-31). |
