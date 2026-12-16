# VOY-UIUX-F-04 — Ontology Explorer, Object View, Schema/ODL, Expedition Canvas & Promotion Review

**Compliance:** ISO/IEC/IEEE 29148:2018 · ISO 9241-11 · ISO 9241-210 · ISO/IEC 25010:2023 · WCAG 2.2 AA
**Status:** Specification of record (2026-12-15). Per-screen tags: `live` = UI in `dashboard/src/views/view-ontology*.ts` AND cited API mounted in `apps/core/api.py`; `spec-only` = forward (Tier P0 marked explicitly). Claims bind to real endpoints only.
**Parent docs:** `docs/design/08-PALANTIR-BENCHMARK.md` (§2, §6) · `docs/design/09-AGENTIC-ADMIN.md` · `docs/design/10-FLOWS.md` (J1, J6) · `docs/design/tokens/voyant-tokens.json`.
**ID scheme:** `VOY-UIUX-F-04-<nn>` · acceptance `AC-04-<nnn>`. This file owns `/admin/ontology` (route `dashboard/src/main.ts`) and the two Tier P0 expedition screens.
**Global shell:** A top bar · B left nav · C object canvas · D **agent rail** (global; acts on whatever is in view) · E detail drawer (`layout.detail-panel-width`) · F status strip. Fail-closed invariants (`09-AGENTIC-ADMIN.md` §1) apply to every state matrix below: invisible-unpermitted tools, 403 hard denial on JWT↔`X-Tenant-ID` mismatch (`apps/core/security/tenant_binding.py`), DENY+audit on policy-store outage.

---

## 04-0 · DUAL-DRIVE (VOY-UIUX-D-01) — agent lane / human lane / meeting points

File-level law for 04-1…04-5; each surface's AGENT CONTRACT + permission matrix below refines it.
Model routing is configuration only — LLM (configurable, System Settings).

| Lane | Surface on this screen | Powers | Limits |
|---|---|---|---|
| Agent-driven | Agent rail (D) on every surface, via granted tools only — `voyant.ontology.types.list\|get\|create`, `voyant.ontology.objects.list\|get\|update`, `voyant.ontology.traverse`, `voyant.ontology.actions.execute`, `voyant.ontology.functions.run`, `voyant.lineage`, `voyant.governance.schema`, `voyant.discovery.*`, `voyant.profile`, `voyant.quality`, `voyant.ingest` | drafts type/link diffs (04-3), expedition verdicts (04-4), governed action runs + schema exports; explains blast radius | REJECT-SELF (AC-AG-003): never promotes or merges its own work — 04-5 is human-only; never commits to `main` silently; unpermitted tools invisible (fail-closed); secrets never |
| Human-driven | Same artifacts at parity — type builder, Expedition verdicts, Promotion Review typed confirm `PROMOTE <n> ELEMENTS`, manifests, exports | authors, then approves / amends / rejects / kills / undoes everything the agent drafts | unattended agent drafts still pass approval gates (J4) |

**Where the lanes meet:** **approval gates** — schema writes (`types.create`, `links.create|delete`),
mission plans and cost-cap step pauses route to `/approvals` (screen 14), and the 04-5 promotion
itself is the approval artifact (typed confirm, human-only); **shared receipts** — both lanes write
the same receipts (`audit_id`, lineage edges, before/after) into one ledger (screen 15): one truth,
two drivers. Secrets and credentials stay human-only (`09` §6) and never render here.

---

## 04-1 · Ontology Explorer (graph / table / grid / code / schema) — `VOY-UIUX-F-04-01`

**Compliance:** as file header. **Status:** `live (partial)` — `view-ontology.ts` / `view-ontology-base.ts` / `view-ontology-views.ts` ship modes **table · grid · graph · builders** + filter builder + 4 data sub-tabs (`object-types`, `object-instances`, `link-types`, `link-instances`, `view-ontology-types.ts`). **code** and **schema** modes are `spec-only` additions binding to live export APIs.

**Purpose & user stories**
1. As a data steward I browse the ontology in the mode that fits the task: table for admin work, grid for cards, graph for structure, code for ODL/YAML, schema for type engineering.
2. As an analyst I search types/instances and filter point-and-click without writing queries.
3. As an agent operator I ask the rail to "summarize this type's usage"; the rail sees my current filter context.
4. As a reviewer I see branch/version context of the schema I am inspecting.

**Mock — regions A–F**
```
┌────────────────────────────────────────────────────────────────────────────────┐
│ A  /admin/ontology?mode=graph   [Cmd+K]  acme-ec   branch: main@v7  [Agent rail] │
├─────────────┬───────────────────────────────────────────────┬──────────────────┤
│ B           │ C OBJECT CANVAS                               │ D AGENT RAIL     │
│ ONTOLOGY    │ [1] ┌Table ┐Grid Graph Code Schema  + New type │ Context: mode=   │
│ ▸ Explorer  │ │  (active mode tabs)                         │ graph, filter    │
│ ▸ Expedition│ [2] (🔍 search…)  [Filter builder ▾]  ↕ sort   │ status=churn     │
│ ▸ Promotion │ [3] MODE SURFACE                              │ ── tools ──      │
│ SCHEMA      │   graph: type nodes ↔ link-type edges          │ voyant.ontology  │
│ ▸ Types     │   table: sub-tabs OTypes|OInst|LTypes|LInst    │  .types.list     │
│ ▸ Link types│   code: ODL YAML (read-only render)            │  .objects.list   │
│ ▸ Actions   │   schema: property/value-type matrix           │  .traverse       │
│ ▸ Functions │ [4] E drawer: type detail (04-2)               │ voyant.search    │
├─────────────┴───────────────────────────────────────────────┴──────────────────┤
│ F  42 types · 118 link types · schema version 7 · policy store: OK              │
└────────────────────────────────────────────────────────────────────────────────┘
```

**Layout regions → tokens**
| Region | Contents | Tokens |
|---|---|---|
| [1] Mode tabs | table/grid/graph/code/schema (+ Builders today) | `theme.surface-card`, `theme.brand` active underline, `typography.letterSpacing.micro` |
| [2] Search + filter builder | type-ahead, condition rows | `theme.surface-input`, `radius.md` |
| [3] Mode surface | graph (`voyant-graph-view`), table (`voyant-data-table`), grid cards, code (Monaco read-only), schema matrix | `viz.1`–`viz.12`, `typography.family.mono`, `theme.border` |
| [4] Detail drawer | object/type detail (04-2) | `layout.detail-panel-width`, `shadow.lg` |

**Buttons & controls / forms & fields** — `+ New object type` (live: `_openTypeBuilder`) · mode tabs · `Filter builder` toggle (live `_renderFilterBuilder`) · search field `Search types / instances / graph nodes…` (live, aria-labelled) · sub-tab switcher (live `_switchTableTab`) · `Export schema` (→ 04-3) · code mode `Copy ODL` (`spec-only`).

**State matrix**
| State | Rendering |
|---|---|
| empty | editorial italic *"The ontology is empty — explore the org (04-4) or model the first type."* + `New object type` / `Start expedition` |
| loading | skeleton rows + shimmer nodes (`motion.duration.slow`) |
| denied 403/401 | hard card: missing `read:*` or tenant mismatch — never an empty graph |
| degraded | policy-store-down fail-closed banner; type list still renders, instance drill masked |
| partial-data | counts + "N sources not profiled yet" strip |
| pending-approval | agent-proposed type badge `Pending promotion` (04-5) |
| conflict | branch diverged from `main@v7` → version banner + `Diff` action (04-3) |
| offline | cached schema read-only; writes disabled |
| long-text/i18n | ES-EC/EN; long type names wrap 2 lines + tooltip; mono ids never truncated without tooltip |

**Interactions & keyboard** — `⌘1..5` mode switch · `/` search · `F` filter builder · `G/T` graph/table quick switch · graph: drag pan, scroll zoom, `Enter` open node (live in `view-ontology-views.ts` "Drag to create link") · `⌘K` palette.

**Permission & tenant matrix**
| Role | Browse | Create/edit types & links | Branch & merge | Export ODL |
|---|---|---|---|---|
| voyant-admin (`*`) | ✔ | ✔ (`write:ontology`) | ✔ | ✔ |
| voyant-engineer/analyst (`read:*`) | ✔ | ✖ 403 | ✖ | ✔ (read export) |
| voyant-viewer | masked schema only | ✖ | ✖ | ✖ |
| Agent | `voyant.ontology.types.list|get` | via `voyant.ontology.types.create` only under approval | — | `voyant.governance.schema` |
Tenant: `X-Tenant-ID` required (400 blank) and bound to JWT (403 mismatch) — `apps/ontology/odl/api_portable.py` `_tenant_id` docstring is the shipped contract.

**Agent contract** — Tools: `voyant.ontology.types.list|get|create`, `voyant.ontology.objects.list|get`, `voyant.ontology.traverse`, `voyant.ontology.interfaces.list`, `voyant.governance.schema`, `voyant.search`. Human approval: any schema write (`types.create`, `links.create|delete`), merges into `main`. Forbidden: editing `main` without branch; rendering tools the gateway denies; committing schema silently during a mission (promotion is always human, 04-5).

**API bindings**
| Endpoint | Use | Status |
|---|---|---|
| `GET /v1/ontology/types`, `GET /v1/ontology/types/{type_id}` | type list/detail | live |
| `GET /v1/ontology/link-types`, `GET /v1/ontology/links` | link types/instances | live |
| `GET /v1/ontology/groups`, `GET /v1/ontology/groups/{group_id}` | type groups (scoped search) | live |
| `GET/POST /v1/ontology/objects`, `GET /v1/ontology/objects/{object_id}` | instances | live |
| `GET /v1/ontology/actions`, `GET /v1/ontology/functions`, `GET /v1/ontology/interfaces` | builders content | live |
| `POST /v1/ontology/types` (`write:ontology`) etc. | schema writes | live |
| `GET /v1/admin/ontology/types`, `/types/{type_id}/properties`, `/links` | admin read views (used by UI) | live |
| code mode renderer / schema matrix endpoint | ODL read model | `spec-only` (export endpoints live, 04-3) |

**Palantir traceability** — `VOY-DESIGN-08` §2 "Object Explorer home" (D group graph w/ `<->` link reveal + layout switch, E type preview), §2 "Ontology Manager" (type/property/link editors, export/edit/import). Must-clone: `08` §8 **#1** Object Explorer discover-before-query home.
**Why we differ:** Foundry's Ontology Manager is human schema-admin; ours adds **agent-proposed diffs under review** and an expedition that can *produce* the ontology (04-4/04-5) — the benchmark's inverted thesis.
**Benchmark (Databricks-class)** — `research/leading-systems-benchmark.md` §2 Catalog Explorer (object pages, tabs, preview — CLONE) via §2.2 class "Catalog object pages + AI comments" — status `partial` (honesty: code + schema modes `spec-only`; comments have no endpoint) — we exceed: agent-drafted schema diffs under review + receipts on every write.

**Flows** — `VOY-DESIGN-10` J1 (landing surface) · J6 entry to Promotion Review.
```mermaid
flowchart TD
  M[Mode tabs] --> T[Table admin] & G[Graph structure] & C[Code ODL] & S[Schema matrix]
  T --> D[Detail drawer 04-2]
  G --> D
  C --> X[Copy / Export via 04-3]
  D --> A{Write intent}
  A -->|create/edit type| B[Branch → 04-5 review]
  A -->|inspect instance| O[Object View 04-2]
```

**Accessibility** — 1.4.1 (graph colors `viz.*` paired with shape/label), 2.1.1 keyboard graph traversal, 2.4.3 drawer focus order, 2.4.7 focus ring `theme.border-focus`, 4.1.2 tabs expose `aria-selected` (live today), 4.1.3 live regions on mode change, 1.4.4 text zoom 200% without clipping.

**Telemetry & ACs**
| Event | AC |
|---|---|
| `voyant.ui.ontology.mode_change` | AC-04-001 all five modes render the same selection context |
| `voyant.ui.ontology.filter` | AC-04-002 filter builder narrows rows without page reload |
| `voyant.ui.ontology.write_denied` | AC-04-003 non-writer sees 403 card on write attempt, no optimistic row |
| `voyant.ui.ontology.schema_export` | AC-04-004 export hands off to 04-3 with current tenant + version |

---

## 04-2 · Object Detail = Object View (Full / Panel) — `VOY-UIUX-F-04-02`

**Compliance:** as file header. **Status:** `live (partial)` — `view-ontology-detail.ts` renders type detail (tabs `overview | actions | functions`) and instance detail; **Configured Object Views** (Workshop-built default view, version mgmt) are `spec-only` (`08` §2 "Object Views… M3.b"), parity target Standard × Full/Panel.

**Purpose & user stories**
1. As an ops user I open an object and see the canonical hub: properties, links, actions, provenance.
2. As an agent operator I pin the object **panel** form factor beside another surface while working.
3. As a steward I switch between Standard (type-config driven) and Configured (custom) view.
4. As a principal I execute a governed action on the object and receive a receipt with undo.

**Mock — regions A–F** (Panel form factor; Full replaces C entirely)
```
┌────────────────────────────────────────────────────────────────────────────────┐
│ A  /admin/ontology?o=CUST-0042&view=panel   [Cmd+K]  acme-ec    [Agent rail]    │
├─────────────┬──────────────────────────────┬───────────────────┬───────────────┤
│ B           │ C CANVAS (host screen)        │ E OBJECT PANEL    │ D AGENT RAIL  │
│             │  (search / graph / dashboard) │ [1] CUST-0042     │ Context:      │
│             │                              │  ●Standard ▾Full   │ CUST-0042     │
│             │                              │ [2] tabs:         │ ── tools ──   │
│             │                              │  Overview|Links   │ voyant.       │
│             │                              │  |Actions|Funcs   │  ontology.    │
│             │                              │  |Provenance      │  objects.get  │
│             │                              │ [3] properties    │ voyant.       │
│             │                              │  + evidence badge │  lineage      │
│             │                              │ [4] ▶ Run action… │ voyant.       │
│             │                              │  receipt ↺ undo   │  ontology.    │
│             │                              │                   │  actions.     │
├─────────────┴──────────────────────────────┴───────────────────┴───────────────┤
│ F  object fetched 12ms · lineage up-to-date · undo ledger: 2 reversible ops    │
└────────────────────────────────────────────────────────────────────────────────┘
```

**Layout regions → tokens**
| Region | Contents | Tokens |
|---|---|---|
| [1] Header | object id (mono), type chip, view switch `Standard ▾` | `typography.family.mono`, `theme.brand-text` |
| [2] Tabs | Overview / Links / Actions / Functions / Provenance | live tab pattern (`view-ontology-detail.ts`) |
| [3] Properties | property list + value-type formatting + evidence badge | `latón` evidence badge (`color.latón.200` bg, `color.latón.700` text) |
| [4] Action bar | run action → receipt → undo | `theme.brand` primary, `theme.danger` destructive |

**Buttons & controls / forms & fields** — `▶ Run action…` (parameters form per action type, live `_renderTypeActionsTab`) · `Open full view` / `Open as panel` · `Copy link` (03-4 contract) · `Compare` · comment field (`spec-only`, `08` §2 object comments) · action params: defaults, dropdown filters, overrides (live `ActionParamForm` in `view-ontology-types.ts`).

**State matrix** — standard 9; notable: **conflict** = undo blocked by later dependent edit (J2 edge case) → "Undo blocked — a later edit depends on this change" + `Amend` offer; **pending-approval** = action awaiting policy approval shows queued badge and disables Run; **denied** = object outside tenant → 404/403 hard card (never partial object).

**Interactions & keyboard** — `Enter` open object · `Esc` close panel · `⌘⇧F` toggle Full/Panel · `A` focus actions · `U` undo last receipt · tab order header→tabs→properties→actions (2.4.3).

**Permission & tenant matrix** — read: `read:*`; run action: action-level permission + policy check (`09` §5 posture); undo: owner or admin (09 §7 Receipts row); viewers read-only; agents run actions only under `execute:tool:voyant.ontology.actions.execute` and always produce a receipt.

**Agent contract** — Tools: `voyant.ontology.objects.get|update`, `voyant.ontology.actions.execute`, `voyant.ontology.functions.run`, `voyant.lineage`. Approval: action execution when policy demands (→ `POST /v1/approvals`, `request_type=action_execution`), object updates. Forbidden: deleting objects without typed confirmation; acting on masked properties; hiding receipts.

**API bindings**
| Endpoint | Use | Status |
|---|---|---|
| `GET /v1/ontology/objects/{object_id}` | object fetch | live |
| `GET /v1/ontology/objects/{object_id}/traverse` | Links tab | live |
| `GET/PUT/DELETE /v1/ontology/objects/{object_id}` | instance edit (writes `write:ontology`) | live |
| `GET /v1/ontology/actions`, `GET/PUT/DELETE /v1/ontology/actions/{action_id}`, `GET /v1/ontology/functions` | action types + functions (execution via `voyant.ontology.actions.execute` / `POST /v1/intent/execute`, not a REST route on this router) | live |
| `GET /v1/lineage/{urn}`, `GET /v1/lineage/{urn}/impact` | provenance tab | live |
| `POST /v1/approvals`, `PUT /v1/approvals/{id}/approve` | governed action flow | live |
| Configured Object View storage (Workshop widget JSON, version mgmt) | custom default view | `spec-only` |

**Palantir traceability** — `VOY-DESIGN-08` §2 "Object Views" (Standard/Configured × Full/Panel, widgets, comments, deep links), §2 "Action types" spine. Must-clone: `08` §8 **#2** Object Views × Full/Panel + **#3** Action types spine (params → execution → undo + action log).
**Why we differ:** the Object View is an **agent workbench cell** — the rail's context capsule points at the same object, and every write is receipt+undo from day one (our receipts edge, `08` §2 action row).
**Benchmark (Databricks-class)** — `research/leading-systems-benchmark.md` §2 "AI-generated comments with human review — CLONE+AGENTIC" (§2.2 class "Catalog object pages + AI comments") — status `partial` (honesty: comment field `spec-only`, Configured Object Views `spec-only` M3.b) — we exceed: governed write-back with before/after receipts + undo, not review-only comments.

**Flows** — `VOY-DESIGN-10` J2 (transaction → receipt → undo).
```mermaid
flowchart TD
  O[Open object] --> V{View form factor}
  V -->|Panel| P[Drawer beside host]
  V -->|Full| F[Full canvas]
  P --> A[Run action form]
  F --> A
  A --> C{Policy decision}
  C -->|auto-allow| X[Execute → receipt]
  C -->|approval| I[Approvals Inbox item]
  I --> X
  X --> L[Receipts & Undo Ledger]
  L --> U{Undo?} -->|single| Z[Inverse action + new receipt]
```

**Accessibility** — 2.4.6 tab labels name the object view section, 3.3.2 action parameter labels (live `Field` rows), 4.1.2 receipt rows expose status text, 1.4.3 badge contrast (`color.latón.700` on `color.latón.50`-family wash), 2.1.2 panel closes with Esc without trapping.

**Telemetry & ACs**
| Event | AC |
|---|---|
| `voyant.ui.object.view` (form factor, tab) | AC-04-005 Full and Panel render identical property data |
| `voyant.ui.object.action_run` | AC-04-006 action produces receipt with before/after + policy trace |
| `voyant.ui.object.undo` | AC-04-007 undo blocked-with-explanation when a later edit depends on it |
| `voyant.ui.object.action_approval` | AC-04-008 policy-requiring action queues approval before execution |

---

## 04-3 · Schema Modes, ODL Export & Versioning Hooks — `VOY-UIUX-F-04-03`

**Compliance:** as file header. **Status:** `live (API) / partial (UI)` — export + branching + manifests fully live (`apps/ontology/odl/api_portable.py`, `apps/ontology/branching_api.py`, `apps/versioning/api.py`); the export/versioning panel UI is `spec-only` (no dedicated view exists today).

**Purpose & user stories**
1. As a steward I export the tenant ontology as ODL YAML / OWL / JSON-LD / OSI bundle, versioned by semver.
2. As a reviewer I diff two ontology branches before merging (`change_type` + payload per change).
3. As release management I bind `ontology_version` into a release manifest (draft → released → merged).
4. As an agent I export schema for downstream tooling (`voyant.governance.schema`) under the same tenant rules.

**Mock — regions A–F**
```
┌────────────────────────────────────────────────────────────────────────────────┐
│ A  /admin/ontology?mode=schema&panel=export   branch: promote/cust-3  [Agent]   │
├─────────────┬───────────────────────────────────────────────┬──────────────────┤
│ B           │ C SCHEMA / VERSION CANVAS                     │ D AGENT RAIL     │
│             │ [1] SCHEMA MATRIX  types × props × value-types │ "Draft ODL       │
│             │ [2] DIFF vs main: +2 types ~1 prop −1 link     │  export of v8"   │
│             │ [3] EXPORT: [ODL][OWL][JSON-LD][OSI]  v8.0.0  │ ── tools ──      │
│             │     GET /v1/export/ontology/{id}/osi?version=  │ voyant.          │
│             │ [4] VERSION HOOKS: manifest "2026-12-rel"     │  governance.     │
│             │     ●draft → release → merge   git: 8f3a21c   │  schema          │
│             │ [5] branch list ▸ main@v7  promote/cust-3@v8   │                  │
├─────────────┴───────────────────────────────────────────────┴──────────────────┤
│ F  ODL export 200 · manifest draft · snapshots verified · semver 8.0.0         │
└────────────────────────────────────────────────────────────────────────────────┘
```

**Layout regions → tokens** — diff gutter `theme.success-bg` / `theme.danger-bg` with `+ ~ −` text markers (never color alone); semver chip `typography.family.mono`; export buttons `theme.surface-card` + `theme.border`; manifest timeline `theme.brand` node dots.

**Buttons & controls / forms & fields** — `Export ODL | OWL | JSON-LD | OSI bundle` (live endpoints) · `Diff branch…` (live) · `Create branch`, `Apply change`, `Merge` (live, `write:ontology`) · `Create release manifest` fields: `Name *`, `Entries (dataset ref | snapshot)`, `Git SHA`, `Ontology version`, `Notes` (live `ManifestIn`) · `Release` / `Merge` manifest (immutable once released).

**State matrix** — standard 9; notable: **conflict** = non-fast-forward ref (`NonFastForwardError`) or `ManifestImmutableError` / `RefBoundToReleasedManifestError` (from `apps/versioning/errors.py`) → explicit explanation + no overwrite path; **degraded** = snapshot store root missing (`StoreRootMissing`) / corrupt (`SnapshotCorruptError`) → export blocked with verify action (`POST /v1/versioning/snapshots/{hash}/verify`).

**Interactions & keyboard** — `⌘E` export menu · `D` diff · `B` new branch · export triggers attachment download (`Content-Disposition`, live `_attachment`).

**Permission & tenant matrix** — export: any `read:*` principal of the tenant; branch create/change/merge: `write:ontology`; manifest release/merge: `write:*` (versioning `_WRITE_AUTH`); agents read-only except approved promotion (04-5). Tenant `X-Tenant-ID` required + JWT-bound (400/403 fail-closed).

**Agent contract** — Tools: `voyant.governance.schema`, `voyant.ontology.types.list|get`. Approval: branch merge, manifest release. Forbidden: exporting across tenants; mutating released manifests; inventing refs (`UnbornRefError` semantics — refs must exist).

**API bindings**
| Endpoint | Use | Status |
|---|---|---|
| `GET /v1/export/ontology/{ontology_id}/owl|jsonld|osi?version=<semver>` | portable export (attachment) | live |
| `POST /v1/export/ontology/document?format=owl|jsonld|osi|odl` | stateless upload export | live |
| `GET/POST /v1/ontology/branches`, `GET /v1/ontology/branches/{name}` | branch list/detail | live |
| `POST /v1/ontology/branches/{name}/changes` (`change_type`,`payload`) | apply change | live |
| `GET /v1/ontology/branches/diff/{from}/{to}` · `POST /v1/ontology/branches/{name}/merge` | diff / merge | live |
| `POST /v1/versioning/manifests` (+`/{name}/release`, `/{name}/merge`) | release manifests binding `ontology_version` + `git_sha` | live |
| `GET /v1/versioning/snapshots/{content_hash}/verify` | snapshot integrity | live |
| schema-matrix read endpoint (beyond admin views) | code/schema mode UX | `spec-only` |

**Palantir traceability** — `VOY-DESIGN-08` §2 "Ontology Manager" (review proposals, save/restore, export/edit/import), §3 "Branching & merge" (proposals, diff review). Must-clone: `08` §8 **#11** Publishing/versioning + changelog diffs.
**Why we differ:** exports are **portable artifacts of a versioned commit** (ODL/OWL/JSON-LD/OSI + semver + manifest), so agent-produced ontologies are auditable deliverables, not screenshots.
**Benchmark (Databricks-class)** — `research/leading-systems-benchmark.md` §2 Unity Catalog lineage ("impact before change" — CLONE) + §2.1 register row "System tables (audit · billing · lineage)" — status `partial` (honesty: receipts ledger is write-only truth; SQL-queryable system tables `spec-only · gap`) — we exceed: exports are portable artifacts of a versioned commit.

**Flows** — `VOY-DESIGN-10` J6 tail (versioned commit → ODL export handle).
```mermaid
flowchart LR
  B[Branch promote/x] --> C[Apply changes]
  C --> D[Diff vs main]
  D --> M[Merge → main]
  M --> V[Bump semver v8.0.0]
  V --> R[Manifest ontology_version + git_sha]
  R --> E[ODL/OWL/JSON-LD/OSI export handle]
  E --> Z[Receipt + lineage edge]
```

**Accessibility** — diff rows announce `added/removed/changed` (4.1.3), 1.4.1 markers with symbols, 2.4.7 focus on export menu, 3.3.1 inline error text for invalid semver (live 400 messages surfaced verbatim).

**Telemetry & ACs**
| Event | AC |
|---|---|
| `voyant.ui.ontology.export` (format, version) | AC-04-009 export returns attachment with requested format + version |
| `voyant.ui.ontology.branch_merge` | AC-04-010 merge reflects in branch list and bumps version context |
| `voyant.ui.versioning.manifest_release` | AC-04-011 released manifest is immutable (further changes 4xx with clear message) |

---

## 04-4 · Ontology Expedition Canvas (Tier P0) — `VOY-UIUX-F-04-04`

**Compliance:** as file header. **Status:** `spec-only` (Tier P0 screen; **API spine live** — every endpoint below verified mounted). Mission: *"explore the whole org and bring back the full ontology"* (`10-FLOWS.md` J1).

**Purpose & user stories**
1. As a principal I launch an expedition mission ("explore all org data, bring back the full ontology") from the agent rail with a cost/step plan preview.
2. As a reviewer I watch the ontology **materialize live** on a canvas: candidate types, links, properties, with **evidence badges** (source record + derivation chain) per element.
3. As a reviewer I accept / reject / adjust each element (or bulk) before anything touches the ontology.
4. As an operator I pause/resume a multi-step expedition (resumable per J1) and see partial results when sources are unreachable.

**Mock — regions A–F**
```
┌────────────────────────────────────────────────────────────────────────────────┐
│ A  /admin/ontology?panel=expedition&mission=m-31   [Cmd+K]  acme-ec  [Agent]    │
├─────────────┬───────────────────────────────────────────────┬──────────────────┤
│ B           │ C EXPEDITION CANVAS (live materializing)        │ D AGENT RAIL     │
│ MISSION m-31│ [1] mission bar: step 4/7 ●running  cost Σ 0.41 │ Mission log:     │
│ ▸ findings  │    plan: discover→profile→cluster→propose  ⏸    │ step 4: clustering│
│ ▸ candidates│ [2] GRAPH (grows live, voyant-graph-view-sim)    │ ── tools ──      │
│ ▸ evidence  │    ●candidate type  ◌unverified  → link cand.    │ voyant.discovery │
│ ▸ rejected  │ [3] EVIDENCE DRAWER (selected node)             │  .scan           │
│             │    source: postgres://crm.public.contacts        │ voyant.profile   │
│             │    derivation: 12 cols → PII detect → cluster   │ voyant.quality   │
│             │    badge: [verified] [3 sources] [0.82 conf]     │ voyant.search    │
│             │ [4] per-element: ✓ Accept  ✕ Reject  ✎ Adjust   │ voyant.ontology  │
│             │    bulk: Accept all verified · Reject rest       │  .types.create   │
│             │ [5] ▶ Promote to Ontology (04-5)  ·  Export ODL  │  (approval)      │
├─────────────┴───────────────────────────────────────────────┴──────────────────┤
│ F  partial: 2 sources unreachable · 156 candidates · 23 accepted · plan paused  │
└────────────────────────────────────────────────────────────────────────────────┘
```

**Layout regions → tokens**
| Region | Contents | Tokens |
|---|---|---|
| [1] Mission bar | step k/n, cost, plan chips, pause | `theme.brand` progress, `latón` cost chip |
| [2] Graph | candidate types (solid) vs unverified (dashed) vs accepted (`theme.success`) / rejected (`theme.danger`) — shape+label, never color alone | `viz.1`–`viz.12`, `theme.selection` |
| [3] Evidence drawer | source record link + derivation chain | `color.latón.200` badge bg, `theme.surface-elevated`, `shadow.md` |
| [4] Verdict row | accept/reject/adjust | `theme.success` / `theme.danger` / `theme.info` buttons |

**Buttons & controls / forms & fields** — `Approve mission plan` (J1: plan preview before any tool call) · `Pause / Resume` · `Accept` `Reject` `Adjust…` (rename, merge-into, property tweak) · `Accept all verified` · `Promote to Ontology` (→ 04-5) · `Export ODL` (04-3) · cost-cap field `Max cost / Max steps` (step-level pause for approval, J1 edge case).

**State matrix**
| State | Rendering |
|---|---|
| empty | "No expedition yet — describe the org you want to map" + rail composer |
| loading | graph nodes stream in (`motion.duration.slow`), skeleton evidence drawer |
| denied 403/401 | hard card: mission tools ungranted → route to Grant Studio (`09` §3) |
| degraded | policy-store-down → **mission pauses fail-closed**; no proposals rendered, banner DENY |
| partial-data | "2 sources unreachable" strip + per-source retry (J1 edge case, shipped posture) |
| pending-approval | plan/cost-cap or `types.create` grant queued in Approvals Inbox |
| conflict | duplicate candidates → merge review card ("2 candidates may be the same entity") |
| offline | mission pauses at step boundary; state resumable on reconnect |
| long-text/i18n | ES-EC/EN source names wrap; URLs truncate with tooltip; confidence as text+number |

**Interactions & keyboard** — `Space` pause/resume · `A/R` accept/reject focused element · `⇧A` bulk accept verified · `⌘⏎` open Promotion Review · graph keyboard nav (2.1.1) · every verdict reversible until promotion.

**Permission & tenant matrix**
| Role | Launch mission | Verdicts | Promote |
|---|---|---|---|
| voyant-admin | ✔ | ✔ | ✔ |
| voyant-engineer/analyst | ✔ (cost caps enforced) | ✔ | ✖ → request approval |
| voyant-viewer | ✖ | ✖ | ✖ |
| Agent | runs steps via tools under grants; **never promotes silently** | drafts verdicts | ✖ (human only) |

**Agent contract** — Tools: `voyant.discovery.scan`, `voyant.discovery.services.list|get|register`, `voyant.sources.list|get`, `voyant.profile`, `voyant.quality`, `voyant.search`, `voyant.ingest`, `voyant.ontology.types.create|get|list` (draft only). Approval: mission plan (policy-dependent), cost-cap step pause, all schema writes, `voyant.ingest` source registration. Forbidden: secrets/credentials (human-only, `09` §6); committing to `main`; deleting discovered sources; tool calls outside the approved plan scopes.

**API bindings**
| Endpoint | Use | Status |
|---|---|---|
| `POST /v1/intent/query` (plan → `plan.to_dict()`; 400 invalid, 413 over limits) | mission planning + cost estimate | live |
| `POST /v1/intent/execute` | execute approved plan | live |
| `GET /v1/mcp-gateway/tools/list` · `POST /v1/mcp-gateway/tools/call` | tool fleet (80 tools) | live |
| `POST /v1/sources/discover` · `POST /v1/discovery/scan` | source discovery | live |
| `GET /v1/discovery/services`, `GET /v1/discovery/services/{name}` | service catalog | live |
| `POST /v1/jobs/profile`, `POST /v1/jobs/quality`, `GET /v1/jobs/{job_id}` | profiling/quality evidence | live |
| `POST /v1/search/query` | candidate semantic clustering support | live |
| `GET /v1/ontology/objects/{type_id}/aggregate` | cluster counts | live |
| expedition record resource (findings, verdicts, rejected set) | durable mission artifact | `spec-only` |

**Palantir traceability** — `VOY-DESIGN-08` §2 Object Explorer home ("discover-before-query"), §2 Semantic search ("ontology augmented generation"), §0 thesis (ontology as *output*). Must-clone: `08` §8 **#1** discover-before-query home — the Expedition inverts it (no Palantir counterpart).
**Why we differ:** Foundry requires human modeling first; the Expedition inverts it — the agent explores and *proposes* the ontology with evidence, while humans hold the commit button (explicit delta, `10-FLOWS.md` §2).
**Benchmark (Databricks-class)** — `research/leading-systems-benchmark.md` §2.2 class "Catalog object pages + AI comments (human review)" — status `partial` (honesty: expedition record resource `spec-only · gap`; verdict persistence depends on it) — we exceed: evidence badges with derivation chains per candidate + eval-fed verdicts.

**Flows** — `VOY-DESIGN-10` **J1** (full sequence).
```mermaid
flowchart TD
  H[Human asks to explore org data and bring back the ontology] --> R[Agent rail]
  R --> I[POST /v1/intent/query → plan + cost]
  I --> P{Plan preview approve?}
  P -->|revise| I
  P -->|approve| L[Tool loop per step]
  L --> G[Canvas shows sources clusters candidates + evidence]
  G --> S{Step done?}
  S -->|no| L
  S -->|yes| C[Candidate ontology ready]
  C --> V[Human verdicts accept reject adjust]
  V --> PR[Promote to Ontology → 04-5]
```

**Accessibility** — 4.1.3 live-region for "3 new candidates found", 1.4.1 verdict states color+icon+label, 2.1.1 full keyboard path through canvas elements, 2.4.7 focus ring on verdict buttons, 2.3.3 reduced motion for node choreography (`motion.duration.reduced`), 1.4.11 graph contrast on `theme.surface-page`.

**Telemetry & ACs**
| Event | AC |
|---|---|
| `voyant.ui.expedition.plan_approved` | AC-04-012 no tool call executes before plan approval — the ONLY exception is **G-11: auto-allow may skip the plan gate only for tool calls matching a human-authored `14`-rule; the rule write itself is human-only and receipted** |
| `voyant.ui.expedition.finding` | AC-04-013 every candidate renders an evidence badge with resolvable source link |
| `voyant.ui.expedition.verdict` | AC-04-014 accept/reject/adjust persists per element and is reversible pre-promotion |
| `voyant.ui.expedition.partial` | AC-04-015 unreachable sources yield partial banner, mission continues fail-closed on permission errors |
| `voyant.ui.expedition.cost_cap` | AC-04-016 cost cap pauses at step boundary for human approval |

---

## 04-5 · Promotion Review (Tier P0) — `VOY-UIUX-F-04-05`

**Compliance:** as file header. **Status:** `spec-only` (UI) — **full API spine live**: branch → changes → diff → merge (`apps/ontology/branching_api.py`), manifest with `ontology_version` (`apps/versioning/api.py`), ODL export (`apps/ontology/odl/api_portable.py`), approvals (`apps/approvals/api.py`).

**Purpose & user stories**
1. As the principal I review the expedition's promoted set as a **split diff** before it becomes the ontology.
2. As a reviewer I accept/reject per element (or bulk) and see blast radius (existing types/links affected).
3. As release management I commit the promotion as a **versioned** change (semver + manifest) and export ODL.
4. As an auditor rejected candidates stay in the expedition record and feed evals (learning loop, `10-FLOWS.md` §7).

**Mock — regions A–F**
```
┌────────────────────────────────────────────────────────────────────────────────┐
│ A  /admin/ontology?panel=promotion&r=pr-118   [Cmd+K]  acme-ec    [Agent rail]  │
├─────────────┬───────────────────────────────────────────────┬──────────────────┤
│ B           │ C PROMOTION REVIEW                            │ D AGENT RAIL     │
│ REVIEW pr-118│ [1] header: "Bring back full ontology"        │ Diff summary:    │
│ ▸ 23 accepted│    +23 types +41 links ~6 props   blast: 3    │ +23/+41/~6       │
│ ▸ 8 rejected │ [2] SPLIT DIFF  left: current v7 | right: v8  │ ── tools ──      │
│ ▸ history   │    [✓] customer__contact  NEW  evidence ▸      │ (read tools;     │
│             │    [✓] invoice__contract   NEW  evidence ▸     │  promotion is    │
│             │    [✕] legacy_segment      REJECTED (why ▸)    │  human-only)     │
│             │ [3] checks: naming ✓  conflicts ✗ 2  PII note   │                  │
│             │ [4] [Approve & Promote] [Reject all] [Amend]   │                  │
│             │ [5] version: 8.0.0 ▾  manifest: 2026-12-rel    │                  │
├─────────────┴───────────────────────────────────────────────┴──────────────────┤
│ F  validation 2 conflicts · ODL export ready · undo: promotion reversible v7→v8 │
└────────────────────────────────────────────────────────────────────────────────┘
```

**Layout regions → tokens** — split diff panes `theme.surface-card` + `theme.border`; accepted row `theme.success-bg`, rejected `theme.danger-bg` with explicit text status; blast-radius chip `theme.warning`; version select `typography.family.mono`.

**Buttons & controls / forms & fields** — `Approve & Promote` (typed confirm `PROMOTE <n> ELEMENTS`) · `Reject` / `Reject all` · `Amend` (adjust + re-enter review) · `Preview blast radius` · `View policy trace` · fields: `Semver (MAJOR.MINOR.PATCH)`, `Release manifest`, `Notes`.

**State matrix** — standard 9; notable: **conflict** = branch diverged (non-fast-forward) or duplicate-candidate merge needed → block promote with per-conflict resolution; **pending-approval** = `request_type=policy_change|action_execution` item in Approvals Inbox (`09` §4); **degraded** = policy store down → promote button disabled fail-closed; **partial-data** = promotion proceeds only over verified elements, rest listed as withheld.

**Interactions & keyboard** — `⌘⏎` promote (behind typed confirm) · `J/K` diff row nav · `X` toggle verdict · `E` open evidence drawer · single-rejection semantics: one explicit rejection never silently drops siblings (parity `08` §3).

**Permission & tenant matrix** — promote: `write:ontology` + human role (never the agent); approve/reject: `write:approvals` holders (`apps/approvals/api.py`); auditors read + export; agents consume outcomes only (`09` §7). Tenant fail-closed per 04-3.

**Agent contract** — Tools: read-only during review (`voyant.ontology.types.get`, `voyant.governance.schema`). Approval: the promotion itself is the approval artifact. Forbidden: agent self-approval — **G-10: the API-side requester≠approver guard is a REQUIRED implementation item (same class as `14` gap a); specs claim "double enforcement REQUIRED at implementation", never "done"** (see `09` AC-AG-003 + `screens/14` gap register), and regardless of that guard the **promote affordance stays human-only**; partial merges that skip rejected elements' audit rows; deleting rejected candidates from the expedition record.

**API bindings**
| Endpoint | Use | Status |
|---|---|---|
| `POST /v1/ontology/branches` (`name`,`parent_branch=main`,`description`) | open promotion branch | live |
| `POST /v1/ontology/branches/{name}/changes` (`change_type`,`payload`) | apply accepted elements | live |
| `GET /v1/ontology/branches/diff/{from}/{to}` | split diff | live |
| `POST /v1/ontology/branches/{name}/merge` (`write:ontology`) | promote | live |
| `POST /v1/versioning/manifests` (`ontology_version`, `git_sha`, `notes`) | versioned release | live |
| `GET /v1/export/ontology/{id}/odl|owl|jsonld|osi?version=` | post-promotion export | live |
| `POST /v1/approvals` (`policy_change`), `PUT /v1/approvals/{id}/approve|reject` | HITL routing | live |
| `GET /v1/approvals/rules`, `POST /v1/approvals/rules` | batch auto-allow rules | live |
| `POST /v1/evals/suites/{id}/runs` (rejected candidates → eval cases) | learning loop | live (wiring `spec-only`) |

**Palantir traceability** — `VOY-DESIGN-08` §2 "Ontology Manager — Review ontology proposals" + §3 "Branching & merge — proposals, split diffs, single-rejection block". Must-clone: `08` §8 **#7** Branch→Proposal→Checks→Merge + **#11** Publishing/versioning + changelog diffs.
**Why we differ:** promotion is **agent-proposed / human-committed** with evidence and eval feedback retained — Palantir has no eval gate and no evidence badges on schema diffs (`08` §9 verified gap).
**Single-owner consumers (adjudication O-29/O-30):** schema/drift remediation proposals render the ONE shared drift/remediation card (named once; `02` connector-schema drift and `05` run/data drift are its instances) — this screen only consumes it, never a second remediation engine; every blast-radius view links to `09`'s lineage graph (`/v1/lineage/{urn}`, O-30 owner) through one shared blast-radius panel — never a second renderer.
**Benchmark (Databricks-class)** — `research/leading-systems-benchmark.md` §2 Unity Catalog lineage "impact before change" (§2.2 class "Lineage, impact-before-change") — status `partial` (honesty: blast radius `partial`) — we exceed: REJECT-SELF (AC-AG-003) + eval feedback on rejected candidates (`08` §9: Palantir has no eval gate — verified gap).

**Flows** — `VOY-DESIGN-10` **J6** (the money shot) + J1 tail.
```mermaid
flowchart TD
  C[Candidates + evidence badges 04-4] --> V[Per-element verdicts]
  V --> A[Accepted set]
  V --> R[Rejected set → expedition record → feeds /v1/evals]
  A --> B[POST /branches + /branches/{name}/changes]
  B --> D[GET /branches/diff/from/to — split diff + blast radius]
  D --> K{Checks naming conflicts PII}
  K -->|fail| X[Resolve per conflict]
  X --> D
  K -->|pass| M{Human Approve and Promote}
  M -->|Amend| V
  M -->|Reject| R
  M -->|Promote| Z[merge → semver → manifest → ODL export → receipt]
```

**Accessibility** — diff panes labeled "Current v7"/"Proposed v8" (2.4.6), verdict checkboxes expose state (4.1.2), typed confirmation accessible (3.3.1 error prevention), live region for validation summary (4.1.3), 1.4.3 badge contrast, 2.1.2 modal close on Esc.

**Telemetry & ACs**
| Event | AC |
|---|---|
| `voyant.ui.promotion.review_open` | AC-04-017 split diff shows every accepted AND rejected element with evidence link |
| `voyant.ui.promotion.checks` | AC-04-018 conflicting elements block promote until resolved |
| `voyant.ui.promotion.commit` | AC-04-019 promote yields branch merge + semver + manifest + ODL handle + receipt |
| `voyant.ui.promotion.rejected_retained` | AC-04-020 rejected candidates remain queryable in the expedition record |

---

## 04-6 · Business semantics — shared metric & dimension definitions (additive 2026-12-16)

**Status:** `spec-only · gap` — no semantics-layer backend exists (honesty). The Business semantics
panel (`docs/design/mockups/04-ontology.html`, canvas after Promotion) renders shared metric and
dimension definitions with **owner + approval state** (draft / approved / superseded) as the
governed truth both lanes read. DUAL-DRIVE: the agent drafts definitions; **approve semantics =
human-only** — REJECT-SELF: the drafting agent never approves its own definition (hidden affordance
+ fail-closed service DENY + denial receipt). Flow: the approve-semantics gate is a node of the
Flows action map below.

| ID | Requirement (shall) | AC |
|---|---|---|
| VOY-04-901 | The Business semantics panel shall render shared metric/dimension definitions with named owner and approval state as governed truth readable by humans and agents alike | AC-04-901 |
| VOY-04-902 | Definition approval shall be a human-only gate — agents may draft but never approve their own definition (REJECT-SELF: hidden affordance + fail-closed DENY + denial receipt) | AC-04-902 |
| VOY-04-903 | Every definition write and approval shall write a receipt (undo = new inverse receipt); an unapproved draft shall never render as approved in either lane | AC-04-903 |

| Telemetry | Acceptance |
|---|---|
| `voyant.ui.semantics.definition_view` | AC-04-901 every definition renders owner + approval state; unapproved drafts labeled in both lanes |
| `voyant.ui.semantics.approve` | AC-04-902 approval affordance hidden for the drafting agent + service DENY + denial receipt |
| `voyant.ui.semantics.write` | AC-04-903 definition write/approval writes a receipt; undo = new inverse receipt |

**Benchmark (Databricks-class)** — `research/leading-systems-benchmark.md` §2.1a row "Genie
Ontology / Business Semantics" ("automatically created enterprise context layer… governed truth") —
status `partial` (04 human-curated ontology + provenance exceeds; the shared semantics layer is the
gap this panel specs).

---

## 04-7 · Object/action authoring parity + review flags (must-match — Palantir OMA · CR3) — `spec-only · gap`

| ID | Requirement (shall) | AC | Acceptance (testable) |
|---|---|---|---|
| VOY-04-904 | Object-type and action authoring (04-1 builders · 04-2 action types) shall match Palantir OMA-class depth (must-match row `research/2026-12-16-exceeds-register.md` §3): typed property/link editors, action-type authoring with parameters + undo semantics, and action-log depth | AC-04-904 | Typed editors + parameter forms + undo semantics + one action-log row per execution render with `spec-only · gap` labels until the authoring UX ships |
| VOY-04-905 | Promotion Review (04-5) and action types shall carry "Requires AI Review"-class review flags (CR3): every agent-drafted definition/action is flagged for human review before apply — matching Palantir's bar and extending it with REJECT-SELF on every draft/fix/definition | AC-04-905 | Every agent-drafted artifact renders a visible review flag; apply/promote is human-only (REJECT-SELF: hidden affordance + service DENY + denial receipt), never self-applied |

---

## Flows — complete action map + dual-lane sequences (04-1…04-5)

Every tool-sheet action of the module, decision points, human-only gates (labeled), fail-closed
branches (labeled) and receipt writes (nodes name the receipt). The per-surface flows above stay
normative for detail.

```mermaid
flowchart TD
  M[Mode tabs + search + filter builder] --> D[Detail drawer 04-2]
  N[New object type] --> BR[Create branch + apply change 04-3]
  EX[Export schema + Copy ODL] --> ER[Export handle - receipt]
  D --> AI{Action intent}
  AI -->|run action| PD{Policy decision}
  PD -->|DENY| FC[403 card - fail-closed]
  PD -->|approval needed| IN[Approvals Inbox 14]
  PD -->|auto-allow| XR[Execute action - receipt + undo]
  IN --> XR
  XR --> UD{Undo}
  UD -->|single| IR[Inverse action - new receipt]
  UD -->|later edit depends| AM[Amend offer]
  BR --> DF[Diff vs main + blast radius]
  DF --> CK{Checks naming conflicts PII}
  CK -->|fail| RS[Resolve per conflict]
  RS --> DF
  CK -->|pass| MG[Merge + semver + manifest 04-3]
  MG --> VR[ODL OWL JSON-LD OSI export - receipt]
  EX2[Expedition plan 04-4] --> PA{Approve plan - human-only}
  PA -->|revise| EX2
  PA -->|approve| TL[Tool loop per step - receipt per call]
  TL -->|policy outage| FP[Pause mission - fail-closed]
  TL --> CD[Candidates + evidence badges]
  CD --> VD[Accept reject adjust verdicts]
  VD --> PR[Promote to Ontology - human-only]
  PR --> SD[Split diff 04-5 + checks]
  SD --> TC{Typed confirm PROMOTE n ELEMENTS}
  TC -->|Amend| VD
  TC -->|Reject| RJ[Rejected set kept + feeds evals]
  TC -->|Promote| MT[Branch merge + semver + manifest + ODL - receipt]
  AG[Agent rail proposals] -.-> RS2[REJECT-SELF - agent cannot approve or promote]
  RS2 -.-> TC
  SM[Business semantics panel 04-6] --> SD[Agent drafts metric or dimension definition]
  SD --> SG{Approve semantics - human-only}
  SG -->|REJECT-SELF| RS3[Denial receipt - fail-closed]
  SG -->|human approves| SR[Semantics approved - receipt - undo = inverse receipt]
```

Flagship agent lane (Expedition → Promotion, `10-FLOWS.md` J1/J6):

```mermaid
sequenceDiagram
  actor H as Human
  participant R as Agent rail
  participant G as MCP gateway
  participant S as Expedition canvas
  participant L as Receipts ledger
  H->>R: map all org data and bring back the ontology
  R->>G: POST /v1/intent/query plan + cost
  G-->>R: plan with cost estimate
  R-->>H: plan preview
  H->>R: approve plan
  R->>G: tools/call per planned step
  G-->>S: candidates stream with evidence badges
  S-->>H: verdict surface accept reject adjust
  Note over R,H: REJECT-SELF — agent never promotes its own candidates
  H->>S: Approve and Promote — human-only
  S->>G: POST /v1/ontology/branches/{name}/merge
  G-->>L: receipt + lineage edge + semver manifest
```

Human lane at parity (same artifact + receipt shape, actor differs):

```mermaid
sequenceDiagram
  actor H as Human
  participant U as Ontology Explorer
  participant G as Ontology API
  participant S as Promotion Review
  participant L as Receipts ledger
  H->>U: New object type - edit types and links
  U->>G: POST /v1/ontology/branches + changes
  G-->>U: branch promote/cust-3 at v8
  H->>U: Export ODL + open split diff
  U-->>S: diff + blast radius + checks
  Note over H,S: human principal may self-approve — REJECT-SELF binds the agent lane
  H->>S: typed confirm PROMOTE n ELEMENTS
  S->>G: POST /v1/ontology/branches/{name}/merge
  G-->>L: receipt + lineage edge + semver manifest
```

---

## Evidence index & known gaps (doc-truth)

- Verified mounts: `apps/core/api.py` (`/ontology`, `/export/ontology`, `/versioning`, `/intent`, `/discovery`, `/sources`, `/jobs`, `/approvals`, `/evals`, `/mcp-gateway`, `/search`) · schemas confirmed in `apps/ontology/branching_api.py`, `apps/versioning/api.py`, `apps/ontology/odl/api_portable.py`, `apps/intent/api.py`.
- UI evidence: `dashboard/src/views/view-ontology.ts` (modes table/grid/graph/builders), `view-ontology-detail.ts`, `view-ontology-views.ts`, `view-ontology-modals.ts`, `view-ontology-types.ts`; graph components `voyant-graph-view*.ts`.
- **Gaps found:** (1) code/schema modes and the export/versioning panel have **no dedicated UI today** (API live) — `spec-only`; (2) Configured Object Views (Workshop-built) are M3.b per `08` §2 — `spec-only`; (3) expedition records (findings/verdicts/rejected sets) have **no backend resource** — `spec-only`, promoted via live branch/manifest APIs; (4) comments-on-objects (`08` §2) have no endpoint — `spec-only`; (5) verdict persistence in 04-4/04-5 requires the expedition record resource before e2e (AC-04-014/020 depend on it); (6) the shared semantics layer (04-6) is `spec-only · gap` — no backend; owner/approval state is spec-rendered only (AC-04-902/903 unverified end-to-end).
