# VOY-UIUX-F-02 — Sources & Job Center (Datasets, Ingestion) + Connector Studio (forward)

**Compliance:** ISO/IEC/IEEE 29148:2018 · ISO 9241-11 · ISO 9241-210 · ISO/IEC 25010:2023 · WCAG 2.2 AA
**Status:** `live` for Sources (`dashboard/src/views/view-sources.ts`), Job Center (`view-jobs.ts`), Connector wizard (`view-connectors.ts`) and Scraper (`view-scraper.ts`) — all backed by verified endpoints below. **Connector Studio (agent-drafted connectors, §6) is `spec-only` (forward screen)** and tagged per row. Dataset-history parity widgets (Compare, Time Travel) are `spec-only`. All endpoints verified against the route registry mounted in `apps/core/api.py` (introspected 2026-12-15).
**Parent docs:** `docs/design/08-PALANTIR-BENCHMARK.md` (§3 Data integration, §10) · `docs/design/09-AGENTIC-ADMIN.md` (§6, §8) · `docs/design/10-FLOWS.md` (J4, J7).
**ID scheme:** requirements `VOY-UIUX-F-02-01…-14` (wave 2: `VOY-02-901…-907`); acceptance criteria `AC-02-001…-14` (wave 2: `AC-02-901…-907`). (Scheme line corrected 2026-12-16 — it read `-901…-905` while the register below instantiates `VOY-02-906/907` ↔ `AC-02-906/907`; the register was always 7 rows.)

---

## 1. Purpose & user stories

Sources & Job Center is where data **enters** the platform and where ingestion becomes **trustable**: every dataset has a history, every job has an owner and a receipt, every connector has a human holding its secrets. Connector Studio extends this with the agentic inversion: the agent drafts the connector and schedule; the human approves, binds credentials, and the platform runs transactionally with lineage appearing automatically (`09 §6`, `10-FLOWS` J4).

| # | User story |
|---|---|
| US-02-1 | As a **data steward**, I browse sources and datasets with capability flags (`Queryable`, `Indexable`) and open a dataset's job history, schema, and lineage from one page (parity `08 §3` Dataset Preview). |
| US-02-2 | As an **operator**, I create/cancel ingestion, profile and quality jobs from the Job Center, download artifacts, and see Gantt-style progress with aborted-transaction semantics (parity `08 §3` Sync Runs). |
| US-02-3 | As a **tenant admin**, I let the agent *draft* a connector + schedule, but **only I** bind credentials/secrets and hit `Register connector` (`09 §6` hard rule). |
| US-02-4 | As an **auditor**, every ingestion run is transactional: a failed sync aborts cleanly (no partial rows claimed) and lineage + health checks arm automatically on success. |
| US-02-5 | As a **principal**, I can challenge any dataset ("why is this stale?") and land on its lineage path and job history from the same page (`10-FLOWS` J8 challenge path). |
| US-02-6 | As a **data steward**, I get a **drift alert** row on my feeds when schema drift is detected — the agent proposes a fix with root cause and **I approve or reject it** (REJECT-SELF: the agent never approves its own fix). |
| US-02-7 | As an **operator**, I browse the managed connector catalog (CDC: PostgreSQL/MySQL-class source → Delta-class target) with a schema-evolution toggle and watermark status — the whole connector engine is `spec-only · gap` (benchmark row "Lakeflow Connect · Designer · ZeroOps"). |

### 1.1 DUAL-DRIVE (VOY-UIUX-D-01) — agent lane / human lane / meeting points

| Lane | Surface on this screen | Powers | Limits |
|---|---|---|---|
| Agent-driven | Connector Studio column D1 (agent-draft, `brand-wash`) + approval-routed tools of §8 — `voyant.connect` (draft), `voyant.ingest`, `voyant.profile`, `voyant.quality`, `voyant.jobs.cancel`, `voyant.scraper.*`, `voyant.sources.delete`; reads `voyant.discover`, `voyant.sources.list/get`, `voyant.jobs.list`, `voyant.lineage`; runs on the configured LLM (configurable, System Settings) | drafts connector + schedule + mode + PK + schema-change policy, proposes ingestion/quality runs, discovers services, explains staleness ("why is this stale?" → lineage + job history) | never sees, sets, rotates or exports credentials (hard rule `09 §6` — secret values never enter the agent context and are rendered nowhere); never destructive-deletes without approval; never mutates schema-change policy to `ignore`; never claims an aborted txn as success; REJECT-SELF (AC-AG-003) — never approves its own connector draft or source write |
| Human-driven | Datasets / Job Center / Connectors tabs, `+ Create New Source`, `+ Create New Job`, `Run sync`, `Cancel`, `Download`, `Reset`, `Delete Source`, Studio D2 review + D3 credential binding | author the same source/job/connector artifacts, `Approve config / Reject / Amend`, bind secrets human-typed, register, typed-confirmed delete, arm `Run checks` + `Open lineage` | `Bind credentials & register` is human-only in every matrix row — invisible in agent context; policy-store outage disables Create / Run sync / Register (fail-closed); agent drafts still pass the J4 approval gate |

**Where the lanes meet:** (1) **approval gate (D2)** — the review shows diff preview + blast radius + lineage impact + policy trace before any `Approve config`; `Approve` is hidden for the requesting agent principal and the service DENYs self-approval (REJECT-SELF); (2) **human-only credential binding (D3)** — the single hard boundary of the screen: a human types the secret and registers; no lane may echo it (AC-02-005/006); (3) **shared receipts** — both lanes produce before/after + policy trace + lineage edge (J2 spine) into the one ledger — receipts strip E in `screens/00` shows the last one with its undo handle.

## 2. High-fidelity annotated ASCII mock

```
┌──────────────────────────────────────────────────────────────────────────────────────────────┐
│ F · SHELL STRIP (screens/00)                          [tenant: acme-prod]  [ ⌘K ]             │
├──────────────────────────────────────────────────────────────────────────────────────────────┤
│ A · SCREEN HEADER — Sources & Jobs                                                           │
│  Tabs: [Datasets] [Job Center] [Connectors] [Connector Studio ★]     ★ = spec-only            │
│  [ + Create New Source ]  [ + Create New Job ]  [ ↻ Refresh ]   Search: [ type-ahead…      ]  │
├───────────────────────────────────┬──────────────────────────────────────────────────────────┤
│ B · OBJECT LIST / DATASETS         │ C · OBJECT CANVAS (dataset: public.orders)               │
│  ◉ postgres-acme  (PostgreSQL)     │  ┌ Header: public.orders  ● healthy · rowcount 214M ───┐ │
│    ◉ public.orders   214M rows    │  │ [ ↻ Run sync ] [ ⌗ History ] [ ⋯ More ▾ ]  RECEIPT ⌗ │ │
│    ◉ public.refunds  2.1M rows    │  ├ Tabs: Overview · Columns · Schedules · History ·      │ │
│  ◉ kafka-orders    (Streaming)    │  │        Health · Lineage · Compare ★ · Time Travel ★   │ │
│  ◉ s3-csv-drop     (CSV File)     │  ├──────────────────────────────────────────────────────┤ │
│  ◉ api-weather     (REST API)     │  │  OVERVIEW: About · schema preview (30 cols) ·        │ │
│  ┌ filter: [Queryable][Indexable] ┐│  │  last sync 12:04 · next — · sched gap 19 ────────    │ │
│  │ status chips: ●ok ◐running ⚠  ││  │  HISTORY: txn h_99 ● ok 12:04 · h_98 ✖ aborted       │ │
│  └────────────────────────────────┘│  │  (aborted txn semantics — no partial rows)           │ │
│                                     │  └──────────────────────────────────────────────────────┘ │
│                                     │  HEALTH: 6 checks (2 warn)  ·  LINEAGE: [Open graph →]    │
├─────────────────────────────────────┴──────────────────────────────────────────────────────────┤
│ E · RECEIPTS STRIP (00): ⌗ rcp_77c1 · write:sources · ALLOW · [Undo]                           │
└──────────────────────────────────────────────────────────────────────────────────────────────┘

┌─ CONNECTOR STUDIO ★ (forward modal/page) ─────────────────────────────────────────────────────┐
│ D1 AGENT DRAFT                     D2 HUMAN REVIEW            D3 CREDENTIAL BINDING           │
│  agent: "connector for Stripe,     ① config diff               🔒 Secrets — HUMAN ONLY          │
│  schedule 0 */4 * * *,            ② blast radius (tables)      [ api_key  •••••••• ]           │
│  mode UPDATE, PK=charge_id"        ③ lineage impact             [ webhook_secret •••••• ]      │
│  [Approve config] [Reject] [Amend] ④ policy trace              [ Bind credentials & register ] │
│  ⚠ agent never sees secret values → then: transactional ingestion run → lineage + health arms  │
└──────────────────────────────────────────────────────────────────────────────────────────────┘
```

## 3. Layout regions

| Region | Contents | Tokens used |
|---|---|---|
| **F — Shell strip** | Global shell (`screens/00`): tenant truth, degraded/offline banners | `theme.light.surface-inverse`, `theme.light.danger`, `theme.light.warning` |
| **A — Screen header** | Tabs (`Datasets · Job Center · Connectors · Connector Studio`), primary CTAs, type-ahead search | `theme.light.surface-card`, `theme.light.brand` (CTA fill, `theme.light.text-on-brand`), `typography.family.display` (`typography.size.h3`), `radius.md` |
| **B — Object list** | Source tree with type icons + capability flags, status chips, filters | `theme.light.surface-sidebar`, `theme.light.border`, `theme.light.success`/`warning` pills + `-bg`, `spacing.3`, `layout.sidebar-width` (collapsible) |
| **C — Object canvas** | Dataset header + receipt affordance; tabs Overview/Columns/Schedules/History/Health/Lineage/Compare★/Time Travel★; history list with transaction semantics; health checks | `theme.light.surface-card`, `theme.light.surface-card-hover`, `typography.family.mono` (rowcounts, cron), `viz.1`–`viz.3` (chart series), `shadow.sm` |
| **D — Connector Studio ★** | Three-column flow: agent draft · human review · credential binding | `theme.light.surface-elevated`, `theme.light.brand-wash` (agent-draft column), `theme.light.danger-bg` (secret warning band), `theme.light.warning` (break-glass labels), `shadow.lg` |
| **E — Receipts strip** | Last governed action + undo handle (from `screens/00`) | `theme.light.success`, `typography.size.micro`, `typography.family.mono` |

## 4. Buttons, controls, forms

**Region A/C (labels ours):** `+ Create New Source` (live, `view-sources.ts`) · `+ Create New Job` (live, `view-jobs.ts`: types `Ingest` / `Analyze`) · `Run sync` · `Cancel Job` (live) · `Download` artifact (live) · `Reset job` → `POST /admin/jobs/{id}/reset` · `Run checks` (**`22` rule instances** — `22` owns the expectations/checks object (O-24); this button runs that screen's rule instances against the dataset and deep-links `22`; never a second checks engine) · `Open lineage` · `Delete Source` (typed confirmation `DELETE <source_id>`, destructive — parity `08 §3`) · `Retry` (live, `view-connectors.ts`) · `Save Connection` (live wizard) · `Index Document` (live, `/search/index` — indexing truth owned by `03`, O-41).

**Connector Studio ★ (labels ours):** `Draft with agent` · `Approve config` · `Reject` · `Amend` · `Bind credentials & register` (human-only) · `View policy trace` · `Preview blast radius` · `Schedule: cron picker` · `Mode: SNAPSHOT | APPEND | UPDATE` (parity `08 §3` batch sync config) · `Schema-change policy: warn | block`.

**Managed connector catalog ★ + drift alerts (labels ours, whole engine `spec-only · gap`):** `Enable connector` · `Schema evolution: block | warn | auto-apply` (toggle; `auto-apply` = human-only) · `Watermark status` · `Review fix` (drift row) · `Approve fix` (human-only — REJECT-SELF) · `Reject fix` · `View policy trace` · `Open lineage`. Dual-drive at parity: the agent drafts connectors and drift fixes; a human enables connectors, flips schema evolution and approves fixes — every change writes a receipt (undo = new receipt).

**Forms & fields**

| Form | Fields (type · validation) | Status |
|---|---|---|
| Create Source | `name (req)`, `type: PostgreSQL|MySQL|MongoDB|CSV File|REST API` (live options), `host/port/db`, `capability flags: Queryable, Indexable` | live |
| Connector config ★ | `namespace`, `dataset map (table → dataset)`, `mode`, `primary key`, `incremental key`, `schedule (cron)`, `schema-change policy`, `build policy` | `spec-only` (agent-draft) + live wizard shell |
| Credential binding 🔒 | `api_key (password)`, `client_secret (password)`, `token TTL` — **never shown to agent, never echoed, never logged** | `spec-only` (binding vault) |
| Create Job | `type: ingest|profile|quality`, `source_id`, `table?`, `sample_size`, `checks[]`, `parameters (JSON)` | live |
| Approval request (agent-draft) | `diff preview (read-only)`, `blast radius`, `lineage impact`, `decision: Approve|Reject|Amend`, `reason` | live (`POST /approvals`) for decisions; diff rendering `spec-only` |

## 5. State matrix (all 9 states)

| State | Behavior |
|---|---|
| **empty** | "No sources configured" (live empty text pattern) with `+ Create New Source` CTA; Connector Studio empty: "Ask the agent to draft your first connector" + example prompts. |
| **loading** | Skeleton list rows + dataset header skeleton (`surface-card-hover`, `motion.duration.slow`); job rows stream in as they arrive. |
| **denied (403/401)** | Hard card: "You cannot edit source `postgres-acme` (needs `write:sources` — role `voyant-analyst`)" or tenant-mismatch 403 with request id; read-only views remain for `read:*` roles; **secrets form is never rendered to unauthorized roles**. |
| **degraded (policy-store down)** | Fail-closed banner (from `screens/00` F): `Run sync`, `Create`, `Bind credentials & register` disabled; job history read-only; no optimistic "sync started" (`09 §8`). |
| **partial-data** | Dataset card `partial` pill (e.g. rowcount stale 2h); history footnotes "2 runs missing (collector gap)"; lineage panel notes unreachable upstreams (J1 edge-case parity). |
| **pending-approval** | Connector row state `◐ awaiting approval` with the `/approvals` item id; agent-draft column shows `waiting on you` + inline `Review`. |
| **conflict** | "Schema changed since draft approval (3 columns added)" → re-diff required; "job canceled while writing" → aborted-transaction receipt (no partial rows ever claimed). |
| **offline** | Read-only with last-sync timestamp; `Retry`/`Run sync` disabled; queued intent text preserved in forms. |
| **long-text / i18n** | Table names/URNs middle-truncated + copy; cron strings in `typography.family.mono`; ES-EC strings wrap at `layout.card-min-width` (WCAG 1.4.10). |

## 6. Interactions & keyboard map

| Key | Action | Status |
|---|---|---|
| `⌘K` | Palette → `Create source`, `Run sync on <dataset>`, `Open Connector Studio` | `spec-only` (palette, `screens/00`) |
| `g` `j` / `g` `s` | Go to Job Center / Sources | `spec-only` |
| `/` | Focus list search | `spec-only` |
| `r` | Run sync on selected dataset (confirmation in degraded mode only) | `spec-only` |
| `j`/`k`, `Enter` | Move/open list item | `spec-only` |
| `⌘Enter` | Submit form (Create Source/Job) | `spec-only` |
| `Escape` | Close wizard/modal (live `voyant:escape` event) | live wiring |

## 7. Permission & tenant matrix

| Action | voyant-admin | voyant-engineer | voyant-analyst | voyant-viewer | Agent (API principal) |
|---|---|---|---|---|---|
| View sources/datasets/jobs | ✔ | ✔ | ✔ | ✔ (read-only docs set) | `voyant.sources.list/get`, `voyant.jobs.list`, `voyant.status` |
| Create/update source | ✔ | ✔ (`write:sources`) | ✖ 403 | ✖ | `voyant.connect` — **draft only**, routed to approval |
| Delete source (typed confirm) | ✔ | ✔ (`write:sources`) | ✖ | ✖ | ✖ (never destructive-delete) |
| Create/cancel jobs | ✔ | ✔ (`write:jobs`) | ✖ | ✖ | `voyant.ingest`, `voyant.profile`, `voyant.quality`, `voyant.jobs.cancel` — approval-routed |
| Download artifacts | ✔ | ✔ | ✔ (`read:*`) | ✖ | `voyant.artifact`, `voyant.artifacts.list` |
| Connector Studio: approve config | ✔ | ✖ | ✖ | ✖ | ✖ |
| **Bind credentials / secrets** | ✔ (human identity, never delegated) | ✖ | ✖ | ✖ | **never — hard rule (`09 §6`)** |
| Register connector (post-bind) | ✔ | ✔ (if binding done by admin) | ✖ | ✖ | ✖ |
| Schedule summary (read-only) | ✔ | ✔ | ✔ (read) | ✖ | `voyant.scraper.*` reads — **no second writer on `ScrapeSchedule`** |

Tenant: all sources/jobs are tenant-scoped through the JWT↔`X-Tenant-ID` binding; mismatch renders the hard 403 state (never a silent empty list). A connector bound in tenant A cannot read tenant B datasets.

## 8. AGENT CONTRACT (Sources & Job Center)

| | Contract |
|---|---|
| **May invoke** | `voyant.discover`, `voyant.sources.list`, `voyant.sources.get`, `voyant.discovery.services.list/get`, `voyant.discovery.scan`, `voyant.connect` (draft), `voyant.ingest`, `voyant.profile`, `voyant.quality`, `voyant.status`, `voyant.jobs.list`, `voyant.jobs.cancel`, `voyant.artifact`, `voyant.artifacts.list`, `voyant.scraper.template.list/run`, `voyant.scraper.task.create/run/status`, `voyant.scraper.workflow.create/run`, `voyant.lineage`, `voyant.sources.delete` (approval-routed only). |
| **Human approval required** | Any source create/update/delete; any ingestion run that writes; connector registration; schedule changes; **every secret is human-typed at bind time and never part of any approval payload**. |
| **May never** | See, set, rotate or export credentials/secrets (values never enter the agent's context window — enforced server-side, rendered nowhere); run an ingestion outside its granted tenant; mutate schema-change policy to `ignore`; delete a dataset history or job receipt; claim a partial transaction as success (aborted-txn semantics are platform truth). |
| **Receipts** | Every write produces before/after + policy trace + lineage edge (J2 spine); the receipts strip in `screens/00` shows the last one with its undo handle. |

## 9. API bindings (verified — `apps/core/api.py` registry, prefix `/v1`)

| Endpoint (method · path) | Use | Status |
|---|---|---|
| `GET /sources` · `POST /sources` · `GET /sources/{source_id}` · `PUT /sources/{source_id}` · `DELETE /sources/{source_id}` · `POST /sources/discover` | Source list/CRUD + discovery (`apps/discovery/api.py`) | live |
| `GET /admin/sources` · `POST /admin/sources` · `DELETE /admin/sources/{source_id}` | Admin source panel (`apps/admin_panel/api_jobs.py`) | live |
| `GET /jobs` · `GET /jobs/{job_id}` · `POST /jobs/ingest` · `POST /jobs/profile` · `POST /jobs/quality` · `POST /jobs/{job_id}/cancel` | Job Center (`apps/workflows/api.py`, `jobs_router`) | live |
| `GET /admin/jobs` · `GET /admin/jobs/{job_id}` · `POST /admin/jobs/{job_id}/cancel` · `POST /admin/jobs/{job_id}/reset` | Admin job list/detail + reset | live |
| `GET /artifacts/{job_id}` · `GET /artifacts/{job_id}/{artifact_type}/download` | Artifact download (live `Download` button) | live |
| `GET /presets` · `GET /presets/{preset_name}` · `POST /presets/...` · `GET /presets/kpi-templates*` | Preset jobs / KPI templates | live |
| `GET /discovery/services` · `GET /discovery/services/{name}` · `POST /discovery/scan` | Connector catalog + spec scan (`apps/discovery/api.py`) | live |
| `POST /ingestion/connect` · `POST /ingestion/provision-destination` · `POST /ingestion/readings/sync` · `GET /ingestion/readings/latest|stats|rollup` | Ingestion + readings (`apps/ingestion/api.py`) | live |
| `GET/POST/PUT/DELETE /scraper/v2/runs|schedules|exports|workflows|steps|proxies|fingerprints|agent-skills` | Scraper ops CRUD incl. schedules (`apps/scraper/api_*.py`) — schedule semantics + gap owned by `19` (O-23) | live (storage) |
| `GET /scraper/templates…` · `POST /scraper/templates/{template_id}/run` · `GET /scraper/jobs` · `GET /scraper/jobs/{job_id}/results` | Template ingestion runs | live |
| `GET /lineage` · `GET /lineage/{urn}/upstream|downstream|impact|graph` | Lineage appears after ingestion | live |
| `GET /versioning/datasets|refs|snapshots|manifests|runs` | Dataset history/snapshots (History tab) | live |
| `GET /alerting/rules` · `POST /alerting/rules` | Health checks arm on successful ingestion | live |
| `POST /approvals` · `GET /approvals` · `PUT /approvals/{id}/approve|reject` · `GET/POST /approvals/rules` | Connector-draft decisions + batch rules | live |
| `GET /lineage/{urn}/graph` + `/versioning/datasets/{name}/versions` diff | **Compare tab** (PK row diffs across versions) | `spec-only` UI over live APIs |
| Time Travel query refine (`/sql/query` over pinned snapshot) | **Time Travel tab** | `spec-only` UI |
| **Secret/credential store + bind endpoint** (human-only) | Credential binding step | **`spec-only` — gap G5** |
| **Connector-draft object API** (agent-authored draft + diff payload) | Connector Studio D1 | **`spec-only` — gap G6** (today the draft is conversational only) |

**Live API gaps found while verifying:**
- **G5 — no credential vault/bind endpoint.** `/ingestion/connect` accepts connection config (`write:sources`) but there is no versioned secret-binding API with human-only enforcement; the hard rule (`09 §6`) is specified here and must be enforced server-side before Connector Studio exits P2.
- **G6 — no connector-draft entity.** Agent drafts have no persisted, diffable, approval-linkable record; today's flow would have to stage drafts in `/approvals` payloads. The spec requires a draft object with schema diff + blast radius.
- **G7 — `/admin/sources` POST has no matching PUT** (update exists only on `/sources/{id}`); admin panel is create/delete only.

## 10. Palantir benchmark traceability

| This spec | `VOY-DESIGN-08` §3 | Decision | Why we differ |
|---|---|---|---|
| Dataset canvas (Overview/Columns/Schedules/History/Health/Lineage) | Dataset Preview (data object page) — `08 §8` must-clone **#5** dataset object page | `CLONE` | Same information architecture; history rows carry receipts + policy traces (our J2 spine) |
| Compare / Time Travel tabs | Compare (PK row diffs), Time Travel [Beta] — `08 §8` must-clone **#5** | `SPEC-ONLY` | We ship the tabs forward over live `/versioning`; never claim parity before the UI exists |
| Job Center + aborted-transaction semantics | Pipeline Builder builds + Sync Runs (stack traces, aborted-txn) — `08 §8` must-clone **#20** transactional syncs | `CLONE` | Aborted runs must show "no rows written" truth — parity with Palantir's txn semantics |
| Connector wizard + capability badges | Data Connection (100-connector catalog, capability badges, batch sync config) | `CLONE+AGENTIC` | Agent drafts config+schedule; **human-only credential binding** is the inversion Palantir cannot express |
| Health checks on ingestion | Data Health (30+ checks, severity, escalation) — `08 §8` must-clone **#8** health checks | `SIMPLIFY` | Checks arm automatically on sync success via `/alerting/rules`; no monitor-authoring sprawl |
| Schema-change policy (warn/block) | schema-change policy in batch sync | `CLONE` | Parity; agent may not set `ignore` (contract §8) |
| Studio review + receipts strip undo | `08 §8` must-clone **#3** action types spine — execution → side effects → undo + action log | `CLONE+AGENTIC` | Every Studio decision writes before/after + policy trace + lineage edge into the one ledger |

**Benchmark (Databricks-class)** — `research/leading-systems-benchmark.md`: §2.2 peer capability
class "Ingestion connectors, job runs" (Databricks Lakeflow-class) → status **`partial`** with honesty
note "verified feeds only" — every job/history row must trace to an endpoint in §9 (no synthesized
runs); §2.1 register rows: "Lakeflow Jobs + Table Update Triggers" → **MISSING** (the benchmark's
job-scheduling class — table-update triggers + a jobs scheduler UI — is unimplemented; schedule rows
here are **summaries + deep link to `19`**, the sole scheduler authority and `ScrapeSchedule`
semantics owner (O-23); the SAME scheduler label as `19` is displayed verbatim: `implemented ·
in-repo runner (SchedulerRunner.tick · exactly-once via ScheduleFiring unique slot)` (FLIP
2026-12-17, PKG-W1; pre-fix record (kept): `spec-only · gap: scheduler not implemented
(storage-only)` — pre-W1 law, superseded); next-fire renders `—` until a human enable decision and
the wire `next_fire_utc` afterwards (AC-19-015) and there is **no second writer on
`ScrapeSchedule`**), "System tables (audit ·
billing · lineage)" → `partial` (History tab is receipts-backed but not SQL-queryable). **Where we
exceed:** human-only credential binding is the agentic inversion neither benchmark expresses — the
agent drafts the connector and *a human holds its secrets* (§4 exceed matrix "Agent drafts → human
approves — every feature"), with aborted-txn receipts that never claim partial rows.

**Wave-2 benchmark note (connector engine `spec-only · gap`)** — `research/leading-systems-benchmark.md`
§2.1a row "Lakeflow Connect · Designer · ZeroOps" ("managed CDC connectors; 'AI-first authoring';
drift remediation, root causes") — status **partial** (honesty: "CDC + drift remediation absent").
This wave adds the managed connector catalog panel (CDC connectors: PostgreSQL/MySQL-class source →
Delta-class target, schema-evolution toggle, watermark status) and the **drift alert** row type on
feeds (schema drift detected → agent proposes fix with root cause → human approves → receipt) as
**`spec-only · gap`**: no connector-catalog, CDC-engine, schema-evolution or drift-detection backend
exists in the verified inventory. Fail-closed: an unreachable connector engine denies catalog changes
and drift fixes and nothing renders as synced (VOY-02-905).

## 11. Flows touched

`VOY-DESIGN-10` **J4** (Connector minting) and **J7** (pipeline change → proposal → merge, seeded from job/lineage diffs).

```mermaid
flowchart LR
  N[Human or agent - connect this source] --> D[Agent drafts connector + schedule]
  D --> V{Human review in Connector Studio}
  V -->|approve config| S[Secret binding - human-only]
  S --> R[Register connector]
  R --> I[Agent runs ingestion - transactional]
  I -->|success| L[Lineage appears + health checks arm]
  I -->|failure| AB[Aborted txn - no partial rows claimed]
  AB --> D
  V -->|reject / amend| D
  R -.->|receipt + audit| REC[Receipts strip + admin audit]
```

**Module actions — Sources & Job Center (every button, gate and receipt):**

```mermaid
flowchart TD
  M[Sources and Job Center actions] --> CS[+ Create New Source]
  CS --> VF{Validation + write sources grant}
  VF -->|denied| DEN[403 hard card + request id - fail-closed]
  VF -->|ok| R1[Source receipt + audit]
  M --> CJ[+ Create New Job - ingest / profile / quality]
  CJ --> JG{Policy store healthy}
  JG -->|down| DEN2[Banner + Create disabled - fail-closed]
  JG -->|ok| R2[Job receipt + run row]
  M --> RS[Run sync]
  RS --> TXN{Transaction commits}
  TXN -->|failure| AB[Aborted txn - no partial rows claimed]
  AB --> R3[Aborted receipt - before/after]
  TXN -->|success| LN[Lineage edges + health checks arm]
  LN --> R4[Sync receipt + lineage edge]
  M --> JB[Cancel Job / Reset / Retry]
  JB --> R5[Job-state receipt]
  M --> DL[Download artifact]
  M --> CK[Run checks / Open lineage]
  M --> DS[Delete Source]
  DS --> DC{Typed confirmation DELETE source-id}
  DC -->|cancel| M
  DC -->|match - human-only| R6[Delete receipt - undo as restore path]
  M --> ST[Connector Studio]
  ST --> D1[Agent draft - connector + schedule + mode]
  D1 --> RV{Human review - diff + blast radius}
  RV -->|reject / amend| D1
  RV -->|approve config| CB[Bind credentials - human-only]
  CB --> REG[Register connector]
  REG --> R7[Register receipt + lineage impact]
  IDX[Index Document]
  IDX --> IX{write documents grant}
  IX -->|no| DEN
  IX -->|yes| R8[Index receipt]
  M --> CC[Managed connector catalog - spec-only gap]
  CC --> CE{Schema evolution toggle}
  CE -->|auto-apply| HG{Human approves - human-only}
  HG -->|approve| R9[Evolution receipt - undo = new receipt]
  HG -->|reject| R10[Rejection receipt - alert stays open]
  M --> DA[Drift alert row - schema drift detected]
  DA --> AP[Agent proposes fix + root cause]
  AP --> HF{Human approves fix - REJECT-SELF}
  HF -->|approve| R9
  HF -->|reject| R10
  ENG[Connector engine unreachable] -.-> DFC[Catalog + drift fixes denied - fail-closed]
  AG2[Agent calls bind or delete] -.->|fail-closed| RS2[DENY + denial receipt - REJECT-SELF]
```

**Dual-lane sequences — agent lane then human lane at parity:**

```mermaid
sequenceDiagram
  actor H as Human - tenant admin
  participant AG as Agent - granted tools
  participant GW as MCP gateway
  participant UI as Sources and Jobs screen
  participant L as Receipts ledger
  H->>AG: Connect Stripe every 4 hours
  AG->>GW: voyant.connect draft + voyant.discovery.scan
  GW-->>AG: draft artifact - config + schedule + mode + PK
  AG->>UI: submit draft to Connector Studio D1
  UI->>H: review D2 - diff + blast radius + policy trace
  Note over AG,H: REJECT-SELF - agent cannot approve its own draft - AC-AG-003
  H->>UI: Approve config
  UI->>H: D3 credential binding - human-only
  H->>UI: bind secret + Register connector
  UI->>L: register receipt + lineage edge
  AG->>GW: voyant.ingest - approval-routed run
  GW-->>UI: transactional sync verdict
  UI->>L: run receipt - ok or aborted-txn with before/after
  L-->>H: strip E undo handle - shared receipt shape
```

```mermaid
sequenceDiagram
  actor HU as Human - operator
  participant UI as Sources and Jobs screen
  participant API as Console API
  participant L as Receipts ledger
  HU->>UI: Create New Source + Create New Job
  UI->>API: POST /sources + POST /jobs/ingest
  API-->>UI: verdict + request id
  UI->>L: source + job receipts - shape identical to agent lane
  HU->>UI: Run sync on public.orders
  UI->>API: transactional ingest
  API-->>UI: ok or aborted - no partial rows
  UI->>L: sync receipt + lineage edge + health check armed
  HU->>UI: Undo from receipts strip E
  UI->>L: undo receipt - new receipt never a silent revert
```

Drift-alert lane (wave 2 — agent fixes, human approves, both lane receipts):

```mermaid
sequenceDiagram
  actor H as Human - data steward
  participant AG as Agent - granted tools
  participant UI as Drift alert row
  participant L as Receipts ledger
  UI->>AG: schema drift detected on public.orders
  AG->>UI: fix proposal - root cause + regenerated contract + expectation
  Note over AG,H: REJECT-SELF - agent never approves its own fix
  H->>UI: Aprobar fix - human-only gate
  UI->>L: drift-fix receipt - undo = new receipt
  H->>UI: Rechazar path - rejection receipt - alert stays open
```

## 12. Accessibility notes (WCAG 2.2 AA)

- **1.4.1:** job/run states (`ok/running/aborted/queued`) = glyph + label + color; `color.sangre` only with the `✖ aborted` glyph; capability flags are text badges, not icons alone.
- **2.1.1:** table column menus (sort/filter, parity `08 §3` per-column menu) are keyboard-openable; wizard steps use a stepper with `aria-current="step"`.
- **1.4.3 / 1.4.11:** status chips meet AA text contrast and 3:1 UI contrast; `theme.light.brand-text` for inline links.
- **2.4.6 / 4.1.2:** dataset tabs implement `role="tablist"` with correct `aria-selected`/`aria-controls`; history table has scoped headers.
- **3.3.1 / 3.3.3:** destructive delete shows exact source id in the typed confirmation and suggests the correction on mismatch (error suggestion).
- **1.4.13:** long table names and cron expressions use hover/focus tooltips that dismiss on `Escape`.
- **Secret fields:** `type="password"` + reveal toggle is *human-only* and `aria-describedby` warning "Never share this screen with an agent session".

## 13. Telemetry & acceptance criteria

**Telemetry:** `voyant.src.create|update|delete` `{source_id, type}` · `voyant.job.create` `{job_type, source_id}` · `voyant.job.cancel|reset` `{job_id}` · `voyant.job.complete` `{job_id, status:'ok'|'aborted', rows}` · `voyant.conn.draft` `{namespace, mode, schedule}` · `voyant.conn.review` `{decision:'approve'|'reject'|'amend'}` · `voyant.conn.secret_bind` `{source_id, human_actor}` (never payload values) · `voyant.conn.register` `{connector_id}` · `voyant.src.denied` `{action, role}`.

**Single-owner notes (overlap adjudication 2026-12-16, `research/2026-12-16-overlap-adjudication.md` §2):**
- **O-34 credential lifecycle split — this screen owns connector-secret bind** (the human types the
  secret; hard rule `09 §6`): app service-principals/OIDC/rotation = **28**, credential policy =
  **09 §6**, and every other screen has **NO credential surface** (no second rotation owner).
- **O-29 drift/remediation card = ONE shared component** (agent root-cause → plan → human approve →
  receipt), named once and used by all: this screen renders the **connector-schema drift instance**;
  `05` renders the run/data-drift instance. Never a second remediation engine or receipt type.
- **Drift policy + receipted fix restated as ONE owner:** this screen is the sole owner of the
  connector schema-change/drift policy (`block | warn | auto-apply`) and the receipted fix flow
  (VOY-02-902/903/904/905 below); other screens cite this owner, never restate it.
- **O-41 search/indexing truth:** `Index Document` defers to `03` — live `apps/search` semantic +
  index; the managed vector-index/RAG plane is `spec-only · gap` owned by `27` (one truth statement).

**Wave-2 requirements (managed connector engine `spec-only · gap` — unshipped end-to-end):**

| Req | Requirement (shall) | AC |
|---|---|---|
| VOY-02-901 | The managed connector catalog shall list CDC connectors with source class (PostgreSQL/MySQL-class) → target class (Delta-class), sync mode and watermark status, each row carrying the `spec-only · gap` marker while the engine is unshipped | AC-02-901 |
| VOY-02-902 | Schema evolution shall render as a toggle (`block` \| `warn` \| `auto-apply`) per catalog connector; `auto-apply` is human-only and an agent call attempting it is denied `fail-closed` with a denial receipt (REJECT-SELF) | AC-02-902 |
| VOY-02-903 | Watermark status shall render freshness/lag per connector with the freshness-contract vocabulary `target lag` / `current lag` / `last refresh`, honestly as `al día` / `rezago` or `unavailable` — never a fabricated watermark | AC-02-903 |
| VOY-02-904 | Feeds shall render a **drift alert** row type on schema drift as the connector-schema drift instance of the ONE shared drift/remediation card (O-29): the agent proposes the fix with root cause, a human approves or rejects (REJECT-SELF, `human-only` gate), and rejection keeps the alert open | AC-02-904 |
| VOY-02-905 | Every catalog change and drift-fix decision shall write exactly one receipt (actor, lane, before/after, undo handle); undo is a new receipt; an unreachable connector engine disables catalog + fixes `fail-closed` | AC-02-905 |
| VOY-02-906 | A **pipe-health** panel (Snowflake adoption, `spec-only · gap` until a pipe engine exists) shall render per connector/pipe: copy history, success rates, missed-file reload and stage→pipe→table lineage; unverified feeds render `unavailable`, never fabricated rates | AC-02-906 |
| VOY-02-907 | Freshness rendering on this screen shall use the shared freshness-contract vocabulary `target lag` / `current lag` / `last refresh` (Snowflake adoption; the same vocabulary serves `05`/`10`), with honest states `al día` / `rezago` / `unavailable` per VOY-02-903 | AC-02-907 |

| AC | Acceptance criterion (testable) |
|---|---|
| AC-02-001 | All source/jobs buttons in §4 map 1:1 to verified endpoints in §9; `Create New Source`/`Create New Job` behave as the shipped `view-sources.ts`/`view-jobs.ts`. |
| AC-02-002 | A failed sync renders "aborted — no rows written" and never a partial-row success (transactional ingestion). |
| AC-02-003 | Dataset History lists runs from `GET /jobs/{job_id}` + `/versioning` snapshots with per-run logs and receipt ids. |
| AC-02-004 | Successful ingestion creates lineage edges visible on `GET /lineage/{urn}/graph` within one refresh cycle and arms at least one `POST /alerting/rules` health check. |
| AC-02-005 | The agent may draft a connector but the `Bind credentials & register` control is human-only: agent-context API calls to it are denied server-side and the UI shows no affordance. |
| AC-02-006 | Secret values never appear in agent context, audit payloads, or telemetry (`voyant.conn.secret_bind` carries only ids/actors). |
| AC-02-007 | Connector review shows diff preview + blast radius + lineage impact + policy trace before any approve (parity `08 §3` PR impact analysis). |
| AC-02-008 | `DELETE <source_id>` typed confirmation matches exactly; cancel path leaves state unchanged. |
| AC-02-009 | Denied (403/401) renders reason + request id; secrets form is never rendered to unauthorized roles. |
| AC-02-010 | Policy-store outage disables `Create`/`Run sync`/`Register` and shows the fail-closed banner (no optimistic state). |
| AC-02-011 | Compare/Time Travel tabs are explicitly marked `spec-only` in the UI build (`Coming soon` treatment is not acceptable — they ship complete or not at all). |
| AC-02-012 | Schema-change policy cannot be set to `ignore` by an agent call (API-enforced), and UI offers only `warn`/`block`. |
| AC-02-013 | Every governed action in §13 telemetry appears in `GET /admin/audit` within 1 request with actor + tenant. |
| AC-02-014 | Keyboard-only walkthrough: create source → create job → open dataset history → open lineage → (spec) draft connector → approve → bind → register. |
| AC-02-901 | The connector catalog panel renders each CDC connector as source class → target class + sync mode + watermark status, every row marked `spec-only · gap` while no connector engine is mounted. |
| AC-02-902 | The schema-evolution toggle offers only `block`/`warn`/`auto-apply`; `auto-apply` requires a human decision and an agent attempt is denied `fail-closed` with a denial receipt. |
| AC-02-903 | Watermark status renders target lag / current lag / last refresh and an honest freshness state (`al día` / `rezago`) or `unavailable` with last-success timestamp — never a fabricated watermark. |
| AC-02-904 | A detected schema drift renders a drift-alert row with the agent's proposed fix + root cause; `Approve fix` is human-only (hidden for the requesting agent — REJECT-SELF) and rejection keeps the alert open with a rejection receipt. |
| AC-02-905 | Every catalog enable/evolution change and drift-fix decision writes exactly one receipt with actor, lane, before/after and undo handle (undo = new receipt); when the connector engine is unreachable the panel fails closed (no fake sync status). |
| AC-02-906 | The pipe-health panel renders copy history, success rates, missed-file reload and stage→pipe→table lineage per connector/pipe, every row marked `spec-only · gap` while no pipe engine is mounted; failed feeds render `unavailable`, never fabricated rates. |
| AC-02-907 | Every freshness rendering on this screen uses the freshness-contract vocabulary `target lag` / `current lag` / `last refresh` and honest states `al día` / `rezago` / `unavailable` (VOY-02-903) — no fabricated lag anywhere. |

---

**Traceability:** `VOY-DESIGN-08` §3/§10 · `VOY-DESIGN-09` §6/§8 · `VOY-DESIGN-10` J4/J7 · tokens `docs/design/tokens/voyant-tokens.json` · live UI `dashboard/src/views/view-sources.ts`, `view-jobs.ts`, `view-connectors.ts`, `view-scraper.ts` · endpoints verified in `apps/core/api.py` registry (2026-12-15). Gaps G5–G7 are live-API findings.
