# VOY-23 — Databases · serverless OLTP · branching like code · agent state

**Compliance:** ISO/IEC/IEEE 29148:2018 · ISO 9241-11 · ISO 9241-210 · ISO/IEC 25010:2023 · WCAG 2.2 AA · EN 301 549
**Status:** Screen specification of record (forward screen — UI `spec-only · gap` end-to-end). Honesty
markers used throughout: `live` / `partial` / `spec-only · gap` / `[inferred]` / `[unverified]`, bound
to the code inventory of 2026-12-15. **CRITICAL HONESTY:** no OLTP, branching, PITR or Data API route
is mounted in the verified product (§10 gap register) — every endpoint below is a **proposed
contract** carrying `spec-only · gap`, and every number in the mockup is illustrative. This screen
closes the `research/leading-systems-benchmark.md` §2.1a **Lakebase** row (`MISSING`, RDP).
**ID scheme:** requirements `VOY-23-<nnn>`; acceptance `AC-23-<nnn>`.
**Visual contract:** `docs/design/mockups/23-databases.html` (source of truth for the UI — every
button, pill and Spanish copy string in this spec is quoted from it).
**Parent docs:** `screens/20-compute-runtime.md` (compute/sandbox contract, gap discipline) ·
`screens/09-governance-lineage.md` (AEGIS policy, fail-closed) · `screens/13-auth-permissions.md`
(tenant binding, roles) · `screens/14-approvals-inbox.md` + `screens/15-receipts-ledger.md` (shared
inbox + receipts) · `09-AGENTIC-ADMIN.md` (§8 states, AC-AG-003 REJECT-SELF) · `10-FLOWS.md` (J4) ·
`research/leading-systems-benchmark.md` (§2.1/§2.1a Databricks rows) ·
`08-PALANTIR-BENCHMARK.md` (§8 must-clone #3, #5, #7, #10).
**Tokens:** named only — `brand-500` · `surface` · `border` · `tint` · `ok` · `warn` · `danger` ·
`info` · `mono` · `display` · `body`. Raw hex is a gate violation. The LLM behind YACHAQ.AI is
**LLM (configurable, System Settings)** — VOY-UIUX-D-02.

---

## 1. Purpose + user stories

Databases is the **serverless OLTP and persistent-state surface** of the platform: database
instances (state · size · region · cost), a SQL editor with schema browser, a **git-like branch
panel** — including isolated **agent branches with inherited permissions** — PITR "restore to
isolated branch" (validated, human-only activation), read replicas, Data API endpoints with
row-level security, extension status (PostGIS · pgvector), and the **agent persistent
memory/state namespace table** (what agent state lives where, who can read it). Branching like
code = version your database. Production writes are human-only, full stop.

- **US-23-A** *Tenant admin:* "As an admin, I create instances and branches, run SQL, and approve
  merges — the agent may open isolated branches but never writes to production."
- **US-23-B** *Data engineer:* "As an engineer, I branch `main` for a migration, validate it, and
  merge behind checks — a drop with data and a PITR activation are typed-confirm, human-only."
- **US-23-C** *Agent (operator role):* "As an agent with granted `voyant.db.*` tools, I persist my
  memory inside my own isolated branch, query read-only under RLS, and propose schemas — I never
  approve my own merge and I never write to main."
- **US-23-D** *Auditor:* "As an auditor, I read the memory namespace table and the receipt trail to
  see exactly which principal wrote which row-set, and I see the unverified claims labeled."

### 1.1 DUAL-DRIVE (VOY-UIUX-D-01) — agent lane / human lane / meeting points

| Lane | Surface on this screen | Powers | Limits |
|---|---|---|---|
| Agent-driven | YACHAQ.AI chat + tool-call cards (`voyant.db.branch.list` et al., §9) over the same canvas/inspector; the same branch list, SQL editor and memory table | reads data (RLS-scoped), creates **isolated agent branches** (inherited permissions), writes only inside its own branch (memory namespace), proposes schemas/indexes/restore points | **never** writes to production (`main`) — fail-closed DENY; never merges, never drops a branch with data, never activates a restore, never creates a production endpoint, never approves its own proposal (REJECT-SELF, AC-AG-003); unpermitted tools invisible (fail-closed) |
| Human-driven | Tool-sheet (`Nueva base` · `Crear rama` · `Fusionar rama` · `Restore PITR` · `Data API`), instance/branch rows, SQL editor, PITR card, inspector proposals | creates/deletes instances, creates/merges/drops branches, runs reads and governed writes, activates PITR restores, creates production Data API endpoints, approves/rejects proposals, undoes (undo = new receipt) | `human-only` powers are labeled as such; every decision is receipted; credential binding stays human-only (`09 §6`) |

**Where the lanes meet:** (1) **the branch panel** — an agent branch (`agent/explorador-01`) is a
first-class row next to human branches, inheriting permissions from `main`; the human merges or
drops it with the same controls they use for their own branches. (2) **the approval gate** — a
merge request or schema proposal renders `pending-approval` in the shared inbox (14); `Approve` is
hidden for the requesting principal (REJECT-SELF enforced twice — affordance hidden + service
DENY fail-closed, `09` AC-AG-003). (3) **shared receipts** — agent branch creates, human merges,
restore activations and endpoint creates all land in the one ledger (15) with `audit_id`, actor and
lane. VOY-UIUX-D-02 applies: agent reasoning is labeled by lane, never by model.

### 1.2 Requirement register (shall)

| ID | Requirement (shall) | AC |
|---|---|---|
| VOY-23-001 | The instance list shall render every database instance with state, size/compute class, region and cost/hour — or `unavailable` on feed failure, never fabricated | AC-23-001 |
| VOY-23-002 | The SQL editor + schema browser shall render connection, query text and schema objects; agent queries are read-only under row-level security | AC-23-002 |
| VOY-23-003 | The branches panel shall render a git-like branch list including isolated agent branches with inherited permissions, provenance and freshness | AC-23-003 |
| VOY-23-004 | Branch lifecycle (`Crear rama` · `Fusionar` · `Drop`) shall be available per branch; **drop-with-data and merge-to-production are `human-only`** with typed confirm | AC-23-004 |
| VOY-23-005 | The PITR card shall offer "restore to isolated branch" with validation before activation; **`Activar restore` is `human-only`** and never automatic | AC-23-005 |
| VOY-23-006 | Read replicas and extension status (PostGIS · pgvector) shall render per instance with lag/health, or `unavailable` | AC-23-006 |
| VOY-23-007 | Data API endpoints shall render with their row-level security policies; **creating a production endpoint is `human-only`** | AC-23-007 |
| VOY-23-008 | The agent persistent memory/state namespace table shall state for each namespace where it lives, who can read and who can write | AC-23-008 |
| VOY-23-009 | The agent may query (read), create isolated agent branches and propose schemas; any production write is refused `fail-closed` with a denial receipt | AC-23-009 |
| VOY-23-010 | REJECT-SELF shall be enforced twice for merge and proposal decisions: affordance hidden for the requester (AC-AG-003) and service DENY `fail-closed` | AC-23-010 |
| VOY-23-011 | Every mutating action shall write exactly one receipt (actor, lane, before/after, undo handle); undo is a new receipt (forward-only) | AC-23-011 |
| VOY-23-012 | The screen shall enforce tenant binding, label every unverified claim (`spec-only · gap` / `[inferred]` / `[unverified]`) and carry no model-branding string (VOY-UIUX-D-02) | AC-23-012 |

## 2. High-fidelity annotated mock (from `23-databases.html`)

```
┌────────────────────────────────────────────────────────────────────────────────────┐
│ A TOP BAR · Databases & Branching · [Menú][Inspector][YACHAQ.AI] 🔔 (MR ▾)          │
├──────────────┬───────────────────────────────────────────────────┬─────────────────┤
│ B SHELL NAV  │ C KPI · 3 instances · 3 ramas (1 agente) · 12.40   │ I INSPECTOR ·   │
│  Operations  │   USD/día · 7 días PITR                            │  rama           │
│  Sources ◄   │─────────────────────────────────────────────────────│ agent/explorador│
│  SQL · Onto  │ D INSTANCES · pg-core-01 PROD [Abrir SQL] ·         │  -01            │
│  Pipelines   │   pg-agents-01 AGENT [Abrir SQL] · pg-dev-01 IDLE   │ base · permisos │
│  Scraper     │─────────────────────────────────────────────────────│ datos · tamaño  │
│  Agents(3)   │ E SQL EDITOR · schema browser · [Ejecutar][Explain] │ estado          │
│  Receipts    │─────────────────────────────────────────────────────│─────────────────│
│  Governance  │ F RAMAS · main PROD [Crear rama] ·                  │ Proposal ·      │
│  Admin       │   agent/explorador-01 AGENT [Fusionar][Drop] ·      │  agent-drafted  │
│  (status OK) │   dev/precios-ec STALE [Fusionar][Drop]             │  esquema PEND   │
│              │─────────────────────────────────────────────────────│  índice PEND    │
│              │ G PITR · restore a rama aislada · [Activar restore] │  [Aplicar]      │
│              │   HUMAN-ONLY · validado antes de activar            │  [Rechazar]     │
│              │─────────────────────────────────────────────────────│ RECEIPT REJECT- │
│              │ H RÉPLICAS · DATA API · EXTENSIONES                 │  SELF · merge y │
│              │   2 réplicas · REST + RLS · PostGIS · pgvector      │  drop = humano  │
│              │─────────────────────────────────────────────────────│                 │
│              │ J MEMORIA PERSISTENTE DE AGENTES (tabla)            │                 │
│              │   namespace · vive en · lee · escribe               │                 │
├──────────────┴─────────────────────────────────────────────────────┴─────────────────┤
│ K TOOL-SHEET · [Nueva base] [Crear rama] [Fusionar rama] [Restore PITR] [Data API]   │
│ L OVERLAYS · YACHAQ.AI chat (voyant.db.branch.list + RECEIPT) · Inbox (Approve/…)    │
└────────────────────────────────────────────────────────────────────────────────────┘
```

## 3. Layout regions (→ tokens, by name only)

| Region | Purpose | Geometry / tokens |
|---|---|---|
| A Shell top bar | Title (`display`), subtitle (`mono`), 3 pane toggles, Inbox bell, userchip | `surface`, `border`; title `display` |
| B Shell nav | Global navigation (shipped sidebar), `Sources & Jobs` active for this screen | `surface`, `border`, active item `brand-500` + `tint` |
| C KPI strip | 4 tiles: instances, ramas activas (1 de agente), USD/día, ventana PITR | `surface` tiles, values `display`, detail `body`/`mono` |
| D Instance list | Row per instance: kind icon, name+kind (`mono`), spec (compute, region, USD/h, RLS), state pill, `Abrir SQL` | `surface` rows, `border` dividers; state pills `ok`/`info` with text |
| E SQL editor card | Conexión, query text (`mono`), schema browser line, last-run row + `Ejecutar`/`Explain` | `surface`, `surface-input` on the query line, values `mono` |
| F Branches panel | Git-like branch rows incl. agent branch (`brand-500` lead icon), inherited-permission line, `Crear rama` / `Fusionar` / `Drop` | `surface` rows; pills `ok` PROD · `info` AGENT · `warn` STALE — text, never color alone |
| G PITR card | Restore window, restore-to-isolated-branch rule, `Activar restore` row (`human-only`), dual-drive receipt strip | `surface`; receipt strip `tint`; destructive button `danger` |
| H Réplicas · Data API · extensiones | Replica lag, REST+RLS endpoint + policy count, extension versions + health | `surface`; values `mono`; honest gap line on API contract |
| J Memory namespace table | Namespace · where it lives · who reads · who writes (`human-only` rows labeled) | `dtable` inside `surface`; `mono` namespace names |
| I Inspector | Selected branch: base/anchor, permissions, data isolation, size, estado + agent proposals with `Aplicar`/`Rechazar` + receipt strip | `surface`, key-values `body`/`mono`; proposal rows `warn` `PENDING` |
| K Tool-sheet | Five screen tools + collapse; "YACHAQ.AI drives the same tools via J4" | bottom sheet `surface`; buttons `border` secondary; destructive last |
| L Overlays | YACHAQ.AI chat + Inbox (shared controls) | `zIndex.modal`, `role="dialog"` pattern |

## 4. Button register (every control in the visual contract)

Columns: label exactly as in the mock · icon · states · click behavior → state change ·
permission · receipt · undo.

### 4.1 Tool-sheet (screen tools)

| Label | Icon | States | Click behavior → state change | Permission | Receipt | Undo |
|---|---|---|---|---|---|---|
| `Nueva base` | `add` | enabled Admin/Operator; hidden (never disabled) Analyst/Viewer; disabled `degraded` | Opens the instance form (§5); create is human-executed; an agent-originated draft lands as a proposal | `write:databases` (human-apply) | `db.instance.created` | `Undo = delete instance` (new receipt; `human-only`) |
| `Crear rama` | `account_tree` | enabled on any branch selection | Opens the branch form (§5); agent-created branches are forced to isolation + inherited permissions | `write:databases` (human) / granted `voyant.db.branch.create` (agent, isolated only) | `db.branch.created` | `Undo = drop branch` (new receipt) |
| `Fusionar rama` | `call_split` | hidden for the requesting agent when REJECT-SELF applies; typed confirm to `main` | Runs merge checks then merges the selected branch into `main` (human-only) | `write:databases` (human, not the requester) | `db.branch.merged` | `Undo = new branch from pre-merge anchor` (new receipt) |
| `Restore PITR` | `history` | enabled when a restore point exists | Opens the PITR form (§5); proposes "restore to isolated branch" for validation | `read:pitr` + proposal | `db.restore.proposed` | `Undo = drop validation branch` (new receipt) |
| `Data API` | `cloud` | enabled | Opens the Data API panel (§5): endpoints + RLS policies; production endpoint create is `human-only` | `read:api` / `write:api` (human) | `db.endpoint.created` (on create) | `Undo = revoke endpoint` (new receipt) |
| sheet collapse | `keyboard_arrow_down` | always enabled | Collapses the tool-sheet to its handle | any | none | n/a |

### 4.2 Instance rows · SQL editor card · branches panel

| Label | Icon | States | Click behavior → state change | Permission | Receipt | Undo |
|---|---|---|---|---|---|---|
| `Abrir SQL` (pg-core-01 · pg-agents-01 · pg-dev-01 rows) | `terminal` | enabled | Binds the SQL editor (region E) to that instance + schema; read-only for agent sessions | `read:databases` | read-only (`db.query` on execute) | n/a |
| `Ejecutar` | `play_arrow` | enabled for reads; write statements blocked for agent sessions `fail-closed` | Runs the query under RLS; renders rows + `audit_id` | `read:databases` (writes `human-only`) | `db.query` (read receipt) / `db.write` (human writes) | n/a (reads) / `Undo = revert write` (human writes) |
| `Explain` | `query_stats` | enabled | Renders the plan only — never executes; no data touched | `read:databases` | none | n/a |
| `Crear rama` (main row) | `add` | enabled on `PROD` row | Creates a branch from `main` at the current anchor | `write:databases` (human) / agent isolated-only | `db.branch.created` | `Undo = drop branch` |
| `Fusionar` (agent/explorador-01 · dev/precios-ec rows) | `call_split` | **hidden** for the requester (REJECT-SELF); disabled `degraded` | Merge checks → human decision → merge into `main` | human, not the requester | `db.branch.merged` | `Undo = new branch from pre-merge anchor` |
| `Drop` (agent/explorador-01 · dev/precios-ec rows) | `block` | enabled when branch is empty; **`human-only` typed confirm when it holds data** | Drops the branch; a data-holding drop is typed-confirmed (`DROP <branch>` shown, never guessed) and restores only via PITR | `write:databases` (**human-only** with data) | `db.branch.dropped` | no undo — `Undo = restore from PITR` (new branch, new receipt) |
| `Activar restore` (PITR card) | `history` | **human-only**; disabled until validation passes | Promotes the validated restore out of its isolated branch after typed confirm | **human-only** | `db.restore.activated` | `Undo = drop restored branch` (new receipt) |

### 4.3 Inspector (proposals) · memory table · overlays

| Label | Icon | States | Click behavior → state change | Permission | Receipt | Undo |
|---|---|---|---|---|---|---|
| `Aplicar` (esquema orders_log · índice pgvector) | `task_alt` | **hidden** when actor == requester (REJECT-SELF); disabled `degraded` | Applies the schema/index proposal to its target branch; `PENDING` → `APPLIED` | human, not the requester | `db.schema.applied` | `Undo = revert schema` (new receipt) |
| `Rechazar` (proposal) | `close` | enabled for deciders; hidden for the requesting agent | Marks proposal `REJECTED` with reason; drafts are never deleted silently | human Admin/Operator | `db.schema.rejected` | `Undo = re-open draft` (new receipt) |
| `Colapsar inspector` | `chevron_right` | always enabled | Collapses/restores the detail panel | any | none | n/a |
| memory table rows | — | read-only | Render namespace · where it lives · who reads · who writes (`human-only` rows labeled in text) | `read:databases` | none | n/a |
| `Approve` (inbox: Merge request · Schema proposal) | `task_alt` | **hidden** when actor == requester (AC-AG-003) | Same decision as `Fusionar` / `Aplicar` from the shared inbox (14) | human, not the requester | `db.branch.merged` / `db.schema.applied` | as above |
| `Reject` (inbox items) | `close` | enabled for deciders | Rejects with reason → `db.branch.rejected` / `db.schema.rejected` | human Admin/Operator | `db.schema.rejected` | `Undo = re-open draft` |
| `Open` (inbox mention) | `open_in_new` | always enabled | Deep-links the branch thread; no mutation | any | none | n/a |
| Inbox minimize / close · chat minimize / maximize / close · `Menú` · `Inspector` · `YACHAQ.AI` · bell · userchip · `Colapsar menú` · send · `agent-fab` | shell chrome | always enabled | Shell law `00`: panes toggle, overlays open/close, composer sends prompt (tool calls grant-gated) | any | per action | per action |

## 5. Forms & inspector fields

**Instance form (`Nueva base`):** `name` (`pg-core-01`-style, `mono`) · `kind` (production · agent-state ·
dev) · `region` (`us-east-1`) · `compute class` (serverless auto 2–32 ACU `[inferred]` — exact units
pinned at implementation) · `budget link` (12). **Branch form (`Crear rama`):** `name`
(`agent/explorador-01` · `dev/precios-ec`) · `base` (branch + anchor `2026-12-14 03:00`) ·
`isolation` (isolated, forced for agent-created branches) · `permissions` (**inherited from base**,
read-only field). **SQL editor fields:** `conexión` (instance · schema · `public.orders`) · `query`
(`select count(*) from orders where created_at > now() - interval '24 hours'`) · `schema browser`
(`public · 14 tablas · orders · customers · prices_ec …`) · last-run block (`hace 12 min · 1,204
filas · 0.4s`). **PITR form:** `restore point` (anchor `2026-12-14 03:00`, within the 7-day window) ·
`target` (**isolated branch**, fixed) · `validation` result row · `Activar restore` (typed confirm,
`human-only`). **Data API panel:** `endpoint` (`api://pg-core-01`) · `policies` (3 RLS policies,
count + names `[inferred]`) · `audience` (production vs branch) — production create is `human-only`.
**Memory namespace table columns:** `Namespace` (`agent.memory.explorador-01` ·
`agent.scratchpad.run-8f17` · `gold.labels` · `policy.trace`) · `Vive en` (branch or schema) ·
`Lee` (agente + humano / agente / todos) · `Escribe` (agente · solo su rama / **humano · human-only**
/ sistema · append-only). **Inspector (selected `agent/explorador-01`):** `base`
(`pg-core-01 @ main · ancla 2026-12-14 03:00`) · `permisos` (`heredados de main · 9/12 tools · sin
secretos`) · `datos` (`aislados · sin escritura a main · PITR propio`) · `tamaño`
(`1.2 GB · 0.04 USD/día`) · `estado` (`ACTIVA · lease del agente 2h`). **Proposal rows** (agent-
drafted): `esquema orders_log + col geo` (impact `1 tabla nueva · sin breaking change`) · `índice
pgvector en docs.embedding` (impact `+8% storage`). **Receipt strip (quoted):** "propuesta ·
REJECT-SELF · merge y drop con datos los decides tú". Secrets never appear in any field (`09 §6`).

## 6. State matrix (all nine states per `09 §8`)

| State | Rendering rule |
|---|---|
| **empty** | New tenant, zero instances: editorial voice (`display` italic): "No hay bases todavía — crea una o deja que el agente proponga una." + `Nueva base`; the branches and memory panels render empty with the honest zero, never fabricated rows |
| **loading** | Skeleton rows/bars (`surface` + `tint` shimmer) + `aria-live="polite"`; the SQL editor renders a neutral query placeholder, never a fake result |
| **partial** | A failed replicas/extensions feed renders its row `unavailable` + last-success timestamp; instance rows still render; KPI strip never blanks entirely |
| **error** | Query errors render reason + request id + retry; a failed merge check renders the failing check name (text) and leaves the branch unmerged |
| **permission-denied (403/401)** | Hard denial card: reason (`write:databases` / RLS rule / tenant binding), request id, "no data shown" — never an empty list; JWT↔`X-Tenant-ID` mismatch → 403 card citing `tenant-binding` |
| **degraded (policy-store down)** | Fail-closed banner `warn`: "Governance unavailable — merge, drop, restore and endpoint creation are denied"; all mutating controls disabled; reads continue read-only |
| **pending-approval** | A merge request, schema proposal or restore awaiting the human gate carries the chip + Approvals (14) link; timeout returns it to draft with an `expired` receipt — never auto-approved |
| **offline** | Data API/WS drop → `Offline` badge within `motion.duration.slow`; mutating buttons disabled; SQL editor keeps the last result labeled with its run time |
| **stale / unknown** | Branch freshness older than the window carries `STALE` (mock: `dev/precios-ec`); unverified cost/lease values render `[unverified]` (`spec-only · gap`) — never a simulated counter |

**Branch lifecycle (flow states):** `draft branch` → `isolated active` (agent or human) → `checks`
(merge validation) → `pending-approval` (merge/schema) → `merged` / `rejected` / `dropped`. A PITR
restore follows `proposed` → `validated in isolated branch` → `pending-approval` → `activated`.
Nothing auto-merges, nothing auto-activates.

## 7. Permission & tenant matrix

| Action | Admin | Operator | Analyst | Viewer | Agent (API principal) |
|---|---|---|---|---|---|
| View instances, branches, memory table | ✔ | ✔ | ✔ (own tenant) | ✔ masked | ✔ granted tools (`read`) |
| `Abrir SQL` · `Ejecutar` (read) · `Explain` | ✔ | ✔ | ✔ read | ✔ read | ✔ read-only under RLS |
| `Ejecutar` (write statement) | ✔ | ✔ | ✖ | ✖ | ✖ **never** — `fail-closed` DENY (AC-23-009) |
| `Nueva base` / delete instance | ✔ | ✔ | ✖ | ✖ | ✖ (may propose only) |
| `Crear rama` | ✔ | ✔ | ✖ | ✖ | ✔ **isolated agent branch only** (inherited permissions) |
| `Fusionar` (merge to `main`) | ✔ **if not the requester** (REJECT-SELF) | ✔ same rule | ✖ | ✖ | ✖ **never** (AC-AG-003; affordance hidden) |
| `Drop` branch **with data** | ✔ typed confirm | ✔ typed confirm | ✖ | ✖ | ✖ **never** (`human-only`) |
| `Activar restore` | ✔ typed confirm | ✖ | ✖ | ✖ | ✖ **never** (`human-only`) |
| Create **production** Data API endpoint | ✔ typed confirm | ✖ | ✖ | ✖ | ✖ **never** (`human-only`) |
| `Aplicar` / `Rechazar` proposal | ✔ **if not the requester** | ✔ same rule | ✖ | ✖ | ✖ never approves its own proposal |
| Bind credentials / secrets | **human-only** (`09 §6`) | ✖ | ✖ | ✖ | ✖ never sees secrets |

Tenant rule: every route is tenant-scoped (`X-Tenant-ID` ↔ JWT; mismatch 403). Cross-tenant
instance/branch ids → 404/403, never a leak. Row actions a principal may not perform are **hidden,
never disabled** (no affordance leakage).

## 8. AGENT CONTRACT (this screen)

- **Tools invocable here (all names `[unverified] · pinned at implementation` from
  `GET /mcp-gateway/tools/list`):** `voyant.db.branch.list|create`, `voyant.db.query` (read-only),
  `voyant.db.schema.propose`, `voyant.db.restore.propose`, `voyant.inbox.list`, `voyant.receipts.get`.
  The mockup transcript pins `voyant.db.branch.list`. Unpermitted tools are **invisible**
  (fail-closed, `09 §1`). Grants ride `execute:tool:<name>`, tenant-bound, time-bound (07/13).
- **Powers (exhaustive):** read data under RLS; create **isolated agent branches** inheriting
  permissions from their base; write only inside its own branch (its memory namespace); propose
  schemas, indexes and restore points; run `Explain`.
- **Limits (exhaustive, fail-closed):** never writes to production (`main`) — DENY is terminal per
  call with a denial receipt; never merges; never drops any branch, and never one with data
  (`human-only`); never activates a restore; never creates or revokes a production endpoint; never
  edits RLS policies; never binds credentials; never approves its own merge/proposal (REJECT-SELF).
- **Memory rule (normative):** agent persistent state lives in the agent's own branch namespace
  (`agent.memory.<agent-id>`); the namespace table is the rendered guarantee — `gold.labels` and
  `policy.trace` are never agent-writable (`human-only` / append-only system).
- **Receipts:** every gateway invocation returns `audit_id`; branch create/merge/drop, restore
  activation, endpoint create, schema apply/reject and read receipts all write to the shared ledger
  (15). Undo is always a new receipt (e.g. `undo = new branch from pre-merge anchor`).
- **Provenance + VOY-UIUX-D-02:** proposals render lane + actor (`agent-drafted`, REJECT-SELF note);
  LLM-dependent labels read "LLM (configurable, System Settings)" — never a model name.

## 9. API bindings + GAP REGISTER (do NOT invent verified endpoints)

**No route below exists in the mounted routers (inventory 2026-12-15). All rows are the proposed
contract, `spec-only · gap`:**

| Proposed mount | Proposed routes | Status | Used by |
|---|---|---|---|
| `/v1/databases` | GET `/` `/{id}`; POST `/`; DELETE `/{id}` | `spec-only · gap` | Instance list (`Abrir SQL` binding), `Nueva base`, delete (`human-only`) |
| `/v1/databases/{id}/branches` | GET `/`; POST `/` (isolated for agents); POST `/{branch}/merge`; DELETE `/{branch}` | `spec-only · gap` | Branches panel, `Crear rama`, `Fusionar`, `Drop` |
| `/v1/databases/{id}/pitr` | GET `/restore-points`; POST `/restore` (validate); POST `/restore/activate` | `spec-only · gap` | PITR card, `Activar restore` (`human-only`) |
| `/v1/databases/{id}/data-api` | GET `/endpoints` `/policies`; POST `/endpoints`; DELETE `/endpoints/{id}` | `spec-only · gap` | Data API panel, RLS policy list |
| `/v1/databases/{id}/query` | POST `/` (read-only for agents, RLS-enforced) | `spec-only · gap` | `Ejecutar`, `Explain`, agent reads |
| `/v1/agents/state` | GET `/namespaces`; GET/PUT `/namespaces/{id}` (own branch only) | `spec-only · gap` | Memory namespace table, agent memory writes |
| MCP gateway | `voyant.db.*` (§8) | `[unverified] · pinned at implementation` | Agent lane tool-calls (`voyant.db.branch.list` in the mockup) |
| Governance | `/approvals` `/audit` `/v1/auth` `/governance/quotas*` | `live` (governance spine) | Approval gate, receipts, REJECT-SELF actor compare, budget links |

**Gap register (honest):**
- **No OLTP control plane verified:** instance lifecycle, branching, PITR and Data API have no
  mounted routes; the whole module is an RFP contract. Mockup figures (12.40 USD/día · 1.2 GB ·
  0.58 USD/h · lag 1.2s) are **illustrative** and must render `unavailable` until a verified feed
  exists (AC-23-001/006).
- **Branching semantics `spec-only · gap`:** merge checks, drop-with-data semantics and the
  "restore to isolated branch" validation flow are designed-forward; enforcement is `spec-only · gap`.
- **"not a Postgres fork"** is a competitor FAQ claim (`research/leading-systems-benchmark.md`
  §2.1a row context) — **`[unverified]`** and never repeated as fact anywhere in-product.
- **Scale-to-zero / autoscale wording** (`pg-dev-01 scale-to-zero`, `auto 2–32 ACU`) is design copy
  `[inferred]`; the ACU unit is not a verified platform constant.
- **Memory namespace enforcement** (`agent.memory.*` writes confined to the agent branch) is
  `spec-only · gap` until the state service exists; the table renders the contract, not a live feed.
- **RLS policy names/counts** (`3 políticas`) `[inferred]`; policy storage lives in AEGIS (09,
  `partial`), binding to Data API endpoints is proposed.

## 10. Honesty register

| Claim in UI/spec | Marker | Note |
|---|---|---|
| Instance rows, USD/h, region, lag, sizes | `spec-only · gap` | no verified feed — render `unavailable` at runtime |
| `scale-to-zero · auto 2–32 ACU` | `[inferred]` | design copy; ACU unit unpinned |
| Branch create/merge/drop + checks | `spec-only · gap` | proposed contract (§9) |
| PITR 7-day window · WAL continuous | `spec-only · gap` | window is a design constant until a storage engine is pinned |
| Data API `api://pg-core-01 · REST + RLS` | `spec-only · gap` | proposed mount; RLS binding `[inferred]` |
| PostGIS 3.4 · pgvector 0.7 | `[unverified]` | extension versions illustrative |
| Memory namespaces + who-can-write table | `spec-only · gap` | contract rendering; enforcement unpinned |
| "not a Postgres fork" | `[unverified]` | competitor FAQ claim — cited, never asserted |
| Proposals `esquema orders_log` · `índice pgvector` | `spec-only · gap` | agent drafts; applied only by human decision |

## 11. Benchmark traceability + why-we-differ

| Requirement ID | Screen surface | Benchmark anchor | Why we differ |
|---|---|---|---|
| VOY-23-001/006 | Instances · replicas · extensions | `research/leading-systems-benchmark.md` §2.1a **Lakebase** row — status **MISSING** (RDP: OLTP + persistent agent-state layer) — CLONE target | We render cost/health honestly with `unavailable` fallbacks; nothing is billed or scaled without a receipt |
| VOY-23-003/004 | Branch panel incl. isolated agent branches | §2.1a Lakebase row, their words: **"the database that scales automatically and branches like code"**; row also lists "agent branches" — CLONE+AGENTIC | Our agent branches inherit permissions **and** carry provenance + REJECT-SELF merge; "not a Postgres fork" (same row context) stays `[unverified]` |
| VOY-23-005 | PITR → isolated branch (validated) | `08-PALANTIR-BENCHMARK.md` §8 **#5** Dataset object page (Compare/Time Travel) — CLONE | Restore is validated in an isolated branch first and activation is typed-confirm `human-only` |
| VOY-23-004/010 | Merge → checks → human decision | `08-PALANTIR-BENCHMARK.md` §8 **#7** Branch → Proposal → Checks → Merge — CLONE+AGENTIC | Palantir §9 records dataset-branch merge as *verified nonexistent* there; we ship merge but gate it: the agent drafts, checks prove, the human merges (REJECT-SELF twice) |
| VOY-23-007 | Data API + RLS policies | §2.1a row: "PostgREST API + RLS" + §2.1 "Vector search + AI functions" (MISSING, pgvector adjacency) — CLONE | Production endpoint creation is `human-only`; agent traffic is read-only under RLS with per-call receipts |
| VOY-23-002 | SQL editor + schema browser | `08-PALANTIR-BENCHMARK.md` §8 **#10** Inline Action Form/Table (governed write-back) — CLONE | Writes through the editor are human-only; agent statements are refused `fail-closed`, visibly |
| VOY-23-011 | Receipts + undo = new receipt | `08-PALANTIR-BENCHMARK.md` §8 **#3** action types spine (undo + action log) + §4 exceed matrix "Receipts + undo ledger" — EXCEED | Every branch/restore/endpoint event is a forward-only receipt; undo is a new receipt, never a rewrite |
| VOY-23-008 | Memory namespace table | §2.1a row "agent branches" + §2.1 "Serverless compute" (partial; scale-to-zero confirmed) — EXCEED (governance) | No leading system renders *where agent state lives and who can read it* as a governed table |

**Where we exceed:** the branching-to-production transition itself is governed (checks + REJECT-SELF
+ typed confirm), agent persistent state is a rendered guarantee ("agente solo escribe en su rama"),
PITR restores never bypass isolation, and every unverified figure says so. Lakebase scales and
branches; Voyant receipts, gates and audits the whole loop.

## 12. Flows — `VOY-DESIGN-10` J4 dual-drive + Mermaid

**(a) COMPLETE ACTION FLOWCHART** — every §4 button → decisions → `human-only` gates → `fail-closed`
branches → named receipt writes:

```mermaid
flowchart TD
  E1[Entry - tool-sheet tools] --> DB[Databases screen]
  E2[Entry - instance and branch rows] --> DB
  E3[Entry - inspector proposals] --> DB
  E4[Entry - inbox bell overlay] --> DB
  E5[Entry - agent chat YACHAQ] --> DB
  E6[Entry - shell chrome - panes toggle - no receipt] --> DB
  DB --> NB[Nueva base - form]
  NB --> NBV{Human create path}
  NBV -->|agent draft| NBP[Proposal pending-approval]
  NBV -->|human apply| NCR[Receipt db.instance.created - undo = delete instance]
  DB --> SQ[Abrir SQL - editor bound to instance]
  SQ --> QU[Ejecutar]
  QU --> QV{RLS and policy check}
  QV -->|DENY| QD[Fail-closed denial receipt - no rows shown]
  QV -->|ALLOW read| QR[Rows rendered - receipt db.query]
  QV -->|ALLOW write human| QW[Receipt db.write - undo = revert write]
  SQ --> EY[Explain - plan only - no write]
  EY --> QR
  DB --> CB[Crear rama - form]
  CB --> CG{Caller is agent}
  CG -->|yes| CA[Isolated agent branch - inherited permissions - receipt db.branch.created]
  CG -->|no| CH[Branch created - receipt db.branch.created - undo = drop branch]
  DB --> FU[Fusionar rama or Fusionar row]
  FU --> FV{Merge checks}
  FV -->|fail| FF[Checks fail - branch unmerged - receipt db.schema.rejected]
  FV -->|pass| FR{Actor == requester}
  FR -->|yes| HD[Approve hidden - REJECT-SELF - fail-closed]
  FR -->|no| FD{Human decision}
  FD -->|Aplicar| FM[Merge to main - receipt db.branch.merged - undo = new branch]
  FD -->|Rechazar| FJ[Merge rejected - receipt db.branch.rejected]
  DB --> DR[Drop rama]
  DR --> DV{Branch holds data}
  DV -->|no data| DC[Drop executed - receipt db.branch.dropped]
  DV -->|with data| DH{HUMAN ONLY typed confirm DROP branch}
  DH -->|cancel| DB
  DH -->|confirm| DD[Drop with data - receipt db.branch.dropped - undo = restore from PITR]
  DB --> RP[Restore PITR - propose point]
  RP --> RV[Validate restore in isolated branch]
  RV --> RA{HUMAN ONLY activate}
  RA -->|cancel| DB
  RA -->|confirm| RR[Receipt db.restore.activated - undo = drop restored branch]
  DB --> DA[Data API panel]
  DA --> DE[Create endpoint]
  DE --> DP{Production endpoint}
  DP -->|branch endpoint| DBE[Receipt db.endpoint.created - RLS policies bound]
  DP -->|production| DPH{HUMAN ONLY typed confirm}
  DPH -->|confirm| DPR[Receipt db.endpoint.created - undo = revoke endpoint]
  DB --> AP[Aplicar proposal]
  AP --> AG{Actor == requester}
  AG -->|yes| HD
  AG -->|no| AA[Schema applied - receipt db.schema.applied - undo = revert schema]
  DB --> RJ[Rechazar proposal]
  RJ --> RR2[Proposal rejected - receipt db.schema.rejected - draft kept]
  DB --> IA[Inbox Approve Reject Open]
  IA --> IV{Decision}
  IV -->|Approve| AA
  IV -->|Reject| RR2
  IV -->|Open| DB
  NBP --> HD
  NCR --> L[Shared ledger 15]
  QR --> L
  CA --> L
  FM --> L
  DD --> L
  RR --> L
  DPR --> L
  AA --> L
  DB -.-> DEG[Degraded policy store - mutating controls disabled fail-closed]
  DB -.-> TEN[JWT vs X-Tenant-ID mismatch - hard 403 card]
  DB -.-> OFL[Offline - mutating controls disabled - last result labeled]
```

**(b) AGENT-LANE** (YACHAQ.AI persists memory and proposes a schema):

```mermaid
sequenceDiagram
  autonumber
  actor AG as Agent (granted tools)
  participant UI as Screen 23
  participant GW as MCP gateway
  participant DBP as OLTP plane (spec-only · gap)
  participant HU as Human (Admin)
  participant LED as Receipts ledger (15)
  AG->>GW: voyant.db.branch.create (agent/explorador-01 · isolated · inherited permissions)
  GW-->>AG: audit_id (receipt db.branch.created)
  Note over GW: production writes denied fail-closed · secrets never mounted
  AG->>GW: voyant.db.query (read-only · RLS-scoped)
  GW-->>AG: rows + audit_id
  AG->>DBP: memory write to own branch (agent.memory.explorador-01)
  DBP-->>AG: ok (namespace owned by this agent)
  AG->>UI: schema proposal (orders_log + col geo) → pending-approval
  Note over AG,HU: REJECT-SELF — the agent cannot approve its own merge or schema
  HU->>UI: Aplicar / Fusionar rama (human decision — not the requester)
  UI->>DBP: merge with checks (human-only gate)
  UI->>LED: db.schema.applied + db.branch.merged (undo = new receipt)
  AG->>GW: write attempt on main
  GW-->>AG: DENY fail-closed — production writes are human-only
  UI->>LED: denial receipt (no lineage edge for a refused call)
```

**(c) HUMAN-LANE** (parity: same branch schema + receipts, actor differs):

```mermaid
sequenceDiagram
  autonumber
  actor HU as Human (Admin/Operator)
  participant UI as Screen 23
  participant DBP as OLTP plane (spec-only · gap)
  participant LED as Receipts ledger (15)
  HU->>UI: Crear rama (dev/precios-ec from main anchor)
  UI->>DBP: branch create (human-created, same artifact schema)
  UI->>LED: db.branch.created (before/after + undo handle)
  HU->>UI: Ejecutar read query + Explain (SQL editor)
  UI->>LED: db.query (read receipt · audit_id)
  HU->>UI: Restore PITR → validate in isolated branch
  UI->>DBP: restore validation (isolated · no production touch)
  HU->>UI: Activar restore (typed confirm · human-only)
  UI->>LED: db.restore.activated (undo = drop restored branch)
  HU->>UI: Data API → create production endpoint (typed confirm · human-only)
  UI->>LED: db.endpoint.created (RLS policies bound · undo = revoke)
  HU->>UI: Drop rama con datos (typed: DROP dev/precios-ec)
  UI->>LED: db.branch.dropped (undo = restore from PITR as new branch)
```

- Parity rule: both lanes produce identical artifact schemas (branch, schema proposal) and
  identical receipt shapes (AC-23-011); the asymmetry is the human-only power set (production
  writes, merge, drop-with-data, restore activation, production endpoints) and the double-enforced
  REJECT-SELF guard. Honest edges: every `provision` edge is `spec-only · gap` until the OLTP plane
  exists (§9). J1/J8 coupling: spend and branch events surface in Mission Control (01) and the audit
  trail (09/15).

## 13. Accessibility (WCAG 2.2 AA · EN 301 549)

- **Keyboard & focus:** `Cmd+K` command palette (deep-links this screen) · `Cmd+Enter` submit focused
  form/send composer · `/` focus SQL editor or filter · `B` `Crear rama` on selected branch · `M` /
  `D` `Fusionar` / `Drop` (typed confirm follows) · `R` open PITR · `X` `Ejecutar` · `↑`/`↓` move
  between rows · `A`/`J` `Aplicar`/`Rechazar` (**absent when REJECT-SELF applies**) · `Esc` close
  overlay/cancel typed confirm · `?` keyboard map. Focus order: A → B → C → D → E → F → G → H → J →
  K (tool-sheet) → L (overlays last, shell law `00`). Focus ring `border.width.focus-ring` (2px)
  `border-focus` + 2px offset, always visible (2.4.7).
- Color never the only signal (1.4.1): state pills are icon + label + text (`PROD`/`AGENT`/`STALE`/
  `PENDING`/`IDLE`); cost bars carry numeric text beside every bar; `human-only` and `fail-closed`
  appear as words.
- Contrast: `body` on `surface` ≥4.5:1; large/UI text ≥3:1 (1.4.3/1.4.11); `mono` values share the floor.
- Live regions: branch/restore/query outcomes announce via `aria-live="polite"`; denial, degraded and
  typed-confirm errors use `role="alert"` (4.1.3).
- Tables `role="table"` with `aria-label`; the memory namespace table is readable text, not badges only.
- Motion: `motion.duration.*` with `prefers-reduced-motion: reduce` → `motion.duration.reduced`
  (2.3.3/2.2.2). Targets ≥24×24 CSS px (2.5.8). Typed confirms show the exact phrase (`DROP <branch>`),
  never guessed.
- i18n: ES-EC/EN strings wrap at `spacing.4`; long branch names truncate with full value on focus
  (`title` + `aria-label`); locale dates (`2026-12-14 03:00`). EN 301 549 clause 9.1 aligned via the
  above; 11.3.2 preserved (no audio-only content).

## 14. Telemetry + acceptance criteria

Telemetry (to `/alerting` + audit): `db.instance.created`, `db.instance.deleted`, `db.query.executed`,
`db.branch.created`, `db.branch.merge_requested`, `db.branch.merged`, `db.branch.dropped`,
`db.restore.proposed`, `db.restore.activated`, `db.endpoint.created`, `db.endpoint.revoked`,
`db.schema.proposed`, `db.schema.applied`, `db.schema.rejected`, `db.write.denied`, `db.feed.unavailable`.
Every event carries tenant, actor (user/agent principal), lane (human/agent) and `audit_id` for agent
events. No model names in telemetry labels (VOY-UIUX-D-02).

| AC | Statement |
|---|---|
| AC-23-001 | The instance list renders each database instance with state (icon + label + text), compute/size, region and cost/hour — or `unavailable` with last-success timestamp on feed failure (N-02). |
| AC-23-002 | The SQL editor + schema browser bind to the selected instance and schema; `Ejecutar` runs reads under RLS, `Explain` never executes, and agent write statements are refused `fail-closed` with a denial receipt. |
| AC-23-003 | The branches panel renders a git-like branch list including `agent/explorador-01` with inherited permissions, provenance and freshness (`PROD`/`AGENT`/`STALE` as text). |
| AC-23-004 | `Crear rama` / `Fusionar` / `Drop` operate per branch; merging to `main` and dropping a branch **with data** are `human-only` with typed confirm (`DROP <branch>` shown verbatim). |
| AC-23-005 | The PITR card offers "restore to isolated branch", validates before activation and renders `Activar restore` as `human-only` — never automatic, always typed-confirmed. |
| AC-23-006 | Read replicas (count, lag) and extension status (PostGIS · pgvector) render per instance or `unavailable` — never fabricated versions or lags. |
| AC-23-007 | Data API endpoints render with their row-level security policies; creating a **production** endpoint is `human-only`, and a branch endpoint is labeled as such. |
| AC-23-008 | The agent persistent memory/state namespace table states for every namespace where it lives, who can read and who can write, with `human-only` and append-only rows labeled in text. |
| AC-23-009 | The agent may read (RLS-scoped), create isolated agent branches and propose schemas; any production write attempt is denied `fail-closed` with a denial receipt and no lineage edge. |
| AC-23-010 | REJECT-SELF is enforced twice: `Fusionar` and `Aplicar` affordances (incl. keyboard shortcuts) are hidden for the requester (AC-AG-003) and the service refuses the calls `fail-closed`. |
| AC-23-011 | Every mutating action (instance create/delete, branch create/merge/drop, restore activation, endpoint create/revoke, schema apply/reject) writes exactly one receipt with actor, lane, before/after and undo handle; undo is a new receipt. |
| AC-23-012 | JWT↔`X-Tenant-ID` mismatch renders the hard 403 card; policy-store outage renders the degraded fail-closed banner disabling all mutating controls; every unverified claim carries `spec-only · gap` / `[inferred]` / `[unverified]`; no surface carries a model-branding string (VOY-UIUX-D-02). |
