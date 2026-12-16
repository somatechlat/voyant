# VOY-UIUX-F-03 — SQL Console, Search & Object Explorer Analytics

**Compliance:** ISO/IEC/IEEE 29148:2018 · ISO 9241-11 · ISO 9241-210 · ISO/IEC 25010:2023 · WCAG 2.2 AA
**Status:** Specification of record (2026-12-15). Per-screen status tags below: `live` = UI exists in `dashboard/src/views/*` AND the cited API is mounted in `apps/core/api.py`; `spec-only` = forward feature (API may exist; UI not built). Nothing is claimed implemented beyond what the cited source shows.
**Parent docs:** `docs/design/08-PALANTIR-BENCHMARK.md` (§2, §6) · `docs/design/09-AGENTIC-ADMIN.md` (§8 states) · `docs/design/10-FLOWS.md` (J8, J1) · `docs/design/tokens/voyant-tokens.json` (all visual constants BY NAME).
**ID scheme:** `VOY-UIUX-F-03-<nn>` · acceptance `AC-03-<nnn>`. Route shell: 26 live routes in `dashboard/src/main.ts`; this file owns `/admin/sql`, `/admin/search`.
**Global shell (every mock below):** A top bar (breadcrumbs, Cmd+K palette `layout.command-palette-width`, tenant, theme) · B left nav (`layout.sidebar-width`, `saas-sidebar`) · C object canvas · D **agent rail** (global, acts on whatever is in view — never a separate chat app, `10-FLOWS.md` §10) · E detail drawer (`layout.detail-panel-width`) · F status strip (telemetry + fail-closed banners).

---

## 03-0 · DUAL-DRIVE (VOY-UIUX-D-01) — agent lane / human lane / meeting points

| Lane | Surface on this screen | Powers | Limits |
|---|---|---|---|
| Agent-driven | Agent rail D acting on whatever is in view (buffer, result set, selection); tools exactly `voyant.sql`, `voyant.tables.list/columns`, `voyant.search`, `voyant.vector.search`, `voyant.ontology.objects.list/get`, `voyant.ontology.traverse`, `voyant.lineage` under grants; runs on the configured LLM (configurable, System Settings) | drafts SQL and restates it into the editor buffer, runs searches, proposes saved explorations from mission findings, pivots within granted scopes, cites deep links in answers and receipts | never executes SQL differing from the buffer the human sees without restating it (AC-03-005); non-SELECT SQL is impossible (read-only engine, server-side); never publishes/shares an exploration or a saved query (REJECT-SELF, AC-AG-003); never reveals masked-object payloads; never fabricates provenance; unpermitted tools stay invisible (fail-closed); never embeds tenant in URLs |
| Human-driven | Monaco SQL console (`▶ Run Query`, `💾 Save`, `Share…`), Search canvas (index, filter chips, Table/Cards/Chart/Map), Explorations + Compare sets, Pivot tray + `Copy link` | author the same artifacts — run/save/share queries, index docs, save + promote explorations, compare sets, bulk actions, export CSV, create/delete links, copy deep links | `execute:sql` / `write:documents` / `write:ontology` scopes enforced as 403 hard cards; workspace share and exploration promotion pass the approval gate; policy-store down disables Run (fail-closed); tenant never rides in the URL |

**Where the lanes meet:** (1) **buffer restatement gate — G-12: this law IS the gate** — agent-proposed SQL is restated in the editor before any execution and the human runs or approves the **exact buffer text** (`AC-03-005`), so the agent lane is legible by construction; when policy `approval_required` is set, a `14` approvals item is opened **for that same text** — two mechanisms, one law, never two gates; (2) **approval gates** — `share_saved_query` with a workspace, `voyant.vector.index`, bulk actions over result sets and link create/delete all route to `/v1/approvals`, and `Approve` is hidden for the requesting agent principal (REJECT-SELF); (3) **shared receipts** — every run writes a receipt row with `query_id` provenance and agent-pivots must include the deep link in the receipt — one ledger (screen 15), two drivers, identical artifact and receipt shape.

## 03-1 · SQL Console (Monaco) — `VOY-UIUX-F-03-01`

**Compliance:** as file header. **Status:** `live` — UI `dashboard/src/views/view-sql.ts` (Monaco via `voyant-monaco-editor`, results via `voyant-data-table`); API `apps/sql/api.py` + `apps/admin_panel/api_settings.py`.

**Purpose & user stories**
1. As an analyst I run read-only SQL against tenant data (Trino) and see rows, timing, truncation immediately.
2. As an analyst I save a query, update it, share it with named users or a workspace, and re-run it later.
3. As an analyst I browse tables, click one to prefill `SELECT * FROM … LIMIT 100`, and drill to columns.
4. As an agent operator I ask the agent rail to "explain / optimize this query" — the agent reads the editor buffer, never executes unreviewed SQL silently.
5. As an auditor I can see who ran what (query provenance) — every run writes a receipt row.

**Mock — regions A–F**
```
┌────────────────────────────────────────────────────────────────────────────────┐
│ A  /admin/sql   [Cmd+K]   tenant: acme-ec   ●theme   cost Σ 0.02   [Agent rail] │
├─────────────┬───────────────────────────────────────────────┬──────────────────┤
│ B nav       │ C OBJECT CANVAS                               │ D AGENT RAIL     │
│ ▸ Overview  │ ┌─ SQL CONSOLE ─────────────────────────────┐ │ "Explain this    │
│ ▸ SQL    ◂──│ │ [1] Monaco editor (SQL)  language=sql      │ │  query" [Act on  │
│ ▸ Search    │ │    Ctrl+Enter = run                        │ │  selection]      │
│ ▸ Ontology  │ ├─ run bar ─────────────────────────────────┤ │ ─ tools in scope │
│ ▸ Pipelines │ │ ▶ Run  💾 Save  42 rows · 118ms   err?     │ │  voyant.sql      │
│ ▸ …         │ ├─ results ─────────────────────────────────┤ │  voyant.tables.* │
│             │ │ [2] voyant-data-table  filter/export      │ │  voyant.search   │
│             │ ├───────────────┬───────────────────────────┤ │ ─ pending: 1     │
│             │ │ E TABLES      │ SAVED QUERIES  HISTORY     │ │   (approval)     │
│             │ │ ▸ orders      │ ★ revenue-q   🗑           │ │                  │
│             │ └───────────────┴───────────────────────────┘ │ [Ask…]           │
├─────────────┴───────────────────────────────────────────────┴──────────────────┤
│ F status: read-only Trino · X-Tenant-ID bound · policy store: OK · v4.0.0      │
└────────────────────────────────────────────────────────────────────────────────┘
```

**Layout regions → tokens**
| Region | Contents | Tokens |
|---|---|---|
| [1] Editor card | Monaco SQL, line numbers, gutter errors | `theme.surface-card`, `theme.border`, `typography.family.mono`, `radius.lg`, `shadow.xs` |
| [2] Results table | sortable/filterable/exportable rows | `layout.table-row-height`, `theme.text-secondary`, `theme.selection` |
| SAVED/HISTORY rail | saved queries (own/public/shared) — **O-39: saved queries are owned here** (`32` owns notebook cells, `11` owns the dashboard artifact + publish gate); 20-run history | `theme.surface-sidebar`, `motion.duration.fast` |
| Run bar | Run/Save, row count, timing, error text | `theme.brand` (Run fill), `theme.danger` (error) |

**Buttons & controls / forms & fields**
| Control | Label (ours) | Behavior |
|---|---|---|
| Primary | `▶ Run Query` | POST query; disabled while running |
| Secondary | `💾 Save` / `Update` | opens Save dialog (state-aware label) |
| Secondary | `Share…` | POST share (user ids / workspace) — `spec-only` UI affordance, API live |
| Dialog fields | `Name *`, `Description`, `Public (visible to all team members)` | name required (client) + server validation; `language` fixed `sql`; `parameters` JSON optional |
| History row | click → reloads editor, clears active saved id | — |

**State matrix (9 — `09-AGENTIC-ADMIN.md` §8)**
| State | Rendering |
|---|---|
| empty | "Write a query and press Ctrl+Enter or click Run" in `typography.family.editorial` italic |
| loading | Run button spinner + `aria-live` "Running…"; skeleton rows in results |
| denied 403/401 | hard block card: "SQL execution denied — requires `execute:sql`" (401 → login). Never an empty result set |
| degraded (policy store down) | fail-closed banner `theme.danger-bg`: "Governance unavailable — queries DENIED", Run disabled (DENY + audit, `09` §1) |
| partial-data | `truncated: true` from API → amber strip "Result truncated at limit" |
| pending-approval | saved-query share awaiting workspace approval badge |
| conflict | saved query edited elsewhere → conflict card with `Reload / Overwrite / Save as copy` |
| offline | cached editor buffer retained; Run disabled; queued telemetry flush on reconnect |
| long-text/i18n | ES-EC/EN strings, names wrap 2 lines then ellipsis + tooltip; no raw hex anywhere |

**Interactions & keyboard**
`Ctrl/⌘+Enter` run (live in view-sql) · `⌘S` save · `⌘K` palette · `Esc` close dialog · Tab order: editor → run bar → rails · history click restores SQL · table click prefills SELECT.

**Permission & tenant matrix** (roles verified `apps/core/security/auth.py`)
| Role | Run query | Save/share | Tables |
|---|---|---|---|
| voyant-admin (`*`) | ✔ | ✔ | ✔ |
| voyant-engineer / voyant-analyst (`execute:sql`) | ✔ | ✔ | ✔ |
| voyant-viewer | ✖ 403 | ✖ | read-only schema if `read:*` |
| Agent (API principal) | via `voyant.sql` tool under grant `execute:tool:voyant.sql` | — | `voyant.tables.list` |
Tenant: JWT ↔ `X-Tenant-ID` mismatch → **403** (`apps/core/security/tenant_binding.py`); blank header → 400. Saved queries scope to `created_by | is_public | shared_with` (`apps/sql/api.py`).

**Agent contract**
- Allowed MCP tools (real names, `apps/mcp/`): `voyant.sql`, `voyant.tables.list`, `voyant.tables.columns`, `voyant.search`, `voyant.lineage`.
- Human approval required: any `share_saved_query` with `workspace_id` (writes visibility), indexing via `voyant.vector.index`, and every write the agent proposes against query results (routes to `/v1/approvals`).
- Forbidden: non-SELECT SQL (server enforces read-only Trino client — the agent cannot bypass); executing a query that differs from the buffer the human sees without restating it; self-approval; rendering tools the gateway would deny (invisible tools stay invisible).

**API bindings** (mounted in `apps/core/api.py`; prefix `/v1` per `voyant_project/urls.py` + `dashboard/src/lib/api.ts`)
| Endpoint | Use | Status |
|---|---|---|
| `POST /v1/sql/query` | run (SqlRequest: `sql`, `limit` 1–10000, `parameters`) → `columns, rows, row_count, truncated, execution_time_ms, query_id` | live |
| `GET/POST /v1/sql/saved`, `GET/PUT/DELETE /v1/sql/saved/{query_id}` | saved queries CRUD | live |
| `POST /v1/sql/saved/{query_id}/share` | share (`user_ids`, `workspace_id`) | live |
| `GET /v1/sql/tables`, `GET /v1/sql/tables/{table}/columns` | schema browser | live |
| `GET /v1/admin/sql/tables`, `POST /v1/admin/sql/execute` | admin panel console (used by `view-sql.ts`) | live |
| `POST /v1/search/query`, `GET/DELETE /v1/search/{item_id}` | semantic context sidecar | live |
| object-set exploration persistence (`explorations` resource) | Palantir saved Exploration | `spec-only` — no backend object exists |

**Palantir traceability** — `VOY-DESIGN-08` §2 "Object Explorer exploration" (SQL escape hatch "Analyze using SQL", export), §3 "Dataset Preview Time Travel refine-query SQL"; `08-PALANTIR-BENCHMARK.md` §8 must-clone **#3** action types spine (run → provenance → undo + action log) and **#12** typed agent tool picker + confirm-before-write (agent run passes the approval gate).
**Why we differ:** Foundry's SQL is an escape hatch inside a human workbench; ours is an agent-legible surface — the rail reads the same buffer and every agent run lands in history with provenance (benchmark thesis, `08` §0).
**Benchmark (Databricks-class):** `research/leading-systems-benchmark.md` §2.2 peer class "Federated SQL console, query provenance" (Snowflake-class) → status **`partial`** — honesty note: query federation across engines `[unverified]`, engine matrix pinned in this spec; §2.1 register rows "SQL warehouses + query federation" and "System tables (audit · billing · lineage)" → `partial`. **Where we exceed:** every run is a receipted, actor-attributed event (`voyant.ui.sql.agent_proposed`) — peer SQL consoles do not attribute a run to an agent principal.

**Flows** — `VOY-DESIGN-10` **J8** (report ask → sourced answer).
```mermaid
flowchart LR
  A[Human asks - top 10 accounts by churn] --> B[Agent rail - draft SQL]
  B --> C[Restate query in editor buffer]
  C --> D{Human runs or approves run}
  D -->|Ctrl+Enter| E[POST /v1/sql/query - read-only]
  D -->|agent run| F[Approval if policy demands]
  F --> E
  E --> G[Results + provenance badge - query_id + timing + truncated]
  G --> H[Save / Share / Pivot to linked objects]
```

**Accessibility** — 1.4.3 contrast (`theme.text-secondary` on `theme.surface-card`), 2.1.1 + 2.1.2 keyboard operable / no trap out of Monaco (Esc then Tab exits per editor config), 2.4.7 focus ring `border.width.focus-ring` + `theme.border-focus`, 4.1.2 names on every control (aria-labels exist today), 4.1.3 `aria-live="polite"` for row counts and running state (present today), 1.4.11 table/border contrast.

**Telemetry & acceptance criteria**
| Event | AC |
|---|---|
| `voyant.ui.sql.run` (rows, ms, truncated, actor) | AC-03-001 run returns columns/rows/truncated and renders row count + timing |
| `voyant.ui.sql.save` / `.share` | AC-03-002 saved query persists and re-loads into the editor with active id |
| `voyant.ui.sql.denied` | AC-03-003 403 renders hard denial card, never an empty result set |
| `voyant.ui.state.degraded` | AC-03-004 policy-store outage disables Run, shows fail-closed banner |
| `voyant.ui.sql.agent_proposed` | AC-03-005 agent-proposed SQL is restated in the buffer before any execution, and only the human runs or approves that exact buffer text (G-12); policy `approval_required` adds a `14` item for that same text — never a different text |

---

## 03-2 · Search & Object Explorer — `VOY-UIUX-F-03-02`

**Compliance:** as file header. **Status:** `live (partial)` — UI `dashboard/src/views/view-search.ts` (index mgmt + search today); API `apps/search/api.py` (Milvus semantic) + `apps/admin_panel/api_search.py` + `apps/ontology/*`. Exploration refinements below are `spec-only` where tagged.

**Purpose & user stories**
1. As an ops user I search across the whole object realm with type-ahead and get objects, types, and documents ranked by semantic score.
2. As a non-technical user I orient before querying: type groups, type preview (description, properties, linked types), favorites.
3. As an analyst I apply point-and-click property filters and view results as table, object cards, or charts.
4. As an agent operator I select results and send them to the rail ("explain these 12 objects") — the selection is the agent's context capsule.
5. As an auditor every search is self-logged (parity `08` §7 Audit Explorer posture).

**Mock — regions A–F**
```
┌────────────────────────────────────────────────────────────────────────────────┐
│ A  /admin/search?e=…   [Cmd+K]  acme-ec   [Agent rail ▸ context: 12 objects]   │
├─────────────┬───────────────────────────────────────────────┬──────────────────┤
│ B           │ C SEARCH CANVAS                               │ D AGENT RAIL     │
│ TYPE GROUPS │ [1] (🔍 type-ahead ……………………)  syntax ▾        │ Context capsule: │
│ ▸ Revenue   │ [2] FILTER CHIPS  region=EC ×   status=… + Add │ 12 objects, 2    │
│ ▸ Logistics │ ─────────────────────────────────────────────  │ types selected   │
│ ALL TYPES   │ [3] RESULTS  view: [Table][Cards][Chart][Map]   │ ── tools ──      │
│ ▸ Customer ⭐│  ☐ CUSTOM-001  "Acme SA"   ★  0.94  type ▾    │ voyant.search    │
│ ▸ Invoice ⭐│  ☐ CUSTOM-002  "Yachaq"    ★  0.91            │ voyant.ontology  │
│ SAVED ▾     │  …compare selected  ·  bulk action  ·  export  │  .objects.list   │
├─────────────┴───────────────────────────────────────────────┴──────────────────┤
│ F  240 results · semantic index fresh 12s ago · partial: 2 sources unreachable │
└────────────────────────────────────────────────────────────────────────────────┘
```

**Layout regions → tokens**
| Region | Contents | Tokens |
|---|---|---|
| [1] Search bar | query + search-syntax hint | `theme.surface-input`, `radius.full` (pill), `typography.size.body` |
| [2] Filter chips | point-and-click property filters | `theme.brand-wash` chips, `theme.border`, `radius.full` |
| [3] Results | table/cards/chart/map views (Object Explorer exploration views) | `viz.1`–`viz.12` series, `theme.selection`, `layout.table-row-height` |
| Type rail | scoped groups + type preview + Start Exploration | `theme.surface-sidebar`, `typography.letterSpacing.micro` micro-labels |

**Buttons & controls / forms & fields**
| Control | Label | Behavior |
|---|---|---|
| Primary | `Search` | semantic + keyword hybrid |
| Secondary | `Save exploration` | `spec-only` (see 03-3) |
| Contextual | `Compare selected` · `Bulk action…` · `Export CSV` | ≥2 selections enable compare; **every export routes through `21`'s governed outbound executor** (O-31: masking + expiry + usage audit is the platform export contract; the shared executor is `spec-only · gap`, named once in `21`) |
| Field | `Search query…` (1–10 000 chars per `SearchQuery`) | Enter submits |
| Field | `Index document…` + `Index` (today's UI) | POST index, needs `write:documents` |

**State matrix**
| State | Rendering |
|---|---|
| empty | editorial italic: *"Nothing yet — explore the whole org from here."* + `Start Exploration` CTA |
| loading | skeleton rows + `aria-live` "Searching…" (present today) |
| denied 403/401 | hard card with required scope (`read:*` / tenant binding) — no silent empty list |
| degraded | policy-store-down → results masked for restricted types, fail-closed banner on top |
| partial-data | per-source reachability strip (J1 edge case: "sources unreachable → partial banner") |
| pending-approval | rows masked with `Request access` action (Palantir parity `08` §3 catalog) |
| conflict | duplicate candidates in index → "2 candidates may be the same entity" merge-review affordance |
| offline | last results cached read-only, banner `theme.warning-bg` |
| long-text/i18n | ES-EC/EN labels; ids in `typography.family.mono`; truncate 2 lines + tooltip |

**Interactions & keyboard**
`/` focuses search · `↑↓` navigate results · `Enter` open object detail (04) · `Space` select · `C` compare · `⌘K` palette · type-ahead debounced 200 ms (`motion.duration.fast` family).

**Permission & tenant matrix**
| Role | Search | Index/Delete docs | Object drill |
|---|---|---|---|
| voyant-admin | ✔ | ✔ | ✔ |
| voyant-engineer/analyst (`read:*`) | ✔ | `write:documents` for index | ✔ (tenant-scoped) |
| voyant-viewer | limited (`read:dashboards|reports|artifacts`) | ✖ | masked |
| Agent | `voyant.search`, `voyant.vector.search` under grant | `voyant.vector.index` (approval) | `voyant.ontology.objects.*` |
Tenant binding fail-closed as 03-1. Object visibility obeys AEGIS/markings — restricted objects return masked rows + `Request access`, never hidden silently.

**Agent contract**
- Tools: `voyant.search`, `voyant.vector.search`, `voyant.ontology.objects.list|get`, `voyant.ontology.traverse`, `voyant.lineage`.
- Approval: `voyant.vector.index`, bulk actions on result sets (→ `/v1/approvals`, `request_type=action_execution`), `data_export`.
- Forbidden: fabricating result provenance; revealing masked objects' payload; unpermitted tools (invisible).

**API bindings**
| Endpoint | Use | Status |
|---|---|---|
| `POST /v1/search/query` (`query`, `limit` 1–100, `filters`) → `[{id, score, metadata}]` | semantic search | live |
| `POST /v1/search/index` (`text`, `metadata`, `item_id`) → `{id, status, dimensions}` | index doc | live |
| `GET /v1/search/{item_id}` · `DELETE /v1/search/{item_id}` | doc detail / delete | live |
| `GET /v1/admin/search/query?q=&limit=` · `POST /v1/admin/search/index` · `DELETE /v1/admin/search/{item_id}` | admin search UI (used by `view-search.ts`) | live |
| `GET /v1/ontology/types` · `GET /v1/ontology/groups` | type groups + scoped search | live |
| `GET /v1/ontology/objects` · `GET /v1/ontology/objects/{object_id}` | result drill-down | live |
| Object Explorer "Search syntax" + 250-type cap semantics | type-ahead grammar | `spec-only` |

**Palantir traceability** — `VOY-DESIGN-08` §2 "Object Explorer home" (A global search, B scoped groups, C side nav favorites, E type preview + Start Exploration, F favorites), §3 "Catalog & search (Quicksearch)"; `08-PALANTIR-BENCHMARK.md` §8 must-clone **#1** discover-before-query home and **#18** Audit Explorer self-logged searches (every search is self-logged, US point 5).
**Why we differ:** the home doubles as the **expedition landing zone** — agent missions (04-4) return their findings here; favorites and saved explorations are agent-writable under review.
**Benchmark (Databricks-class):** §2.2 peer class "Catalog object pages + AI comments with human review" (Databricks Catalog Explorer · Atlan/Alation-class) → status **`partial`** — agent drafts, human curates; §2.1 register row "Vector search + AI functions" → **partial** — **one truth statement (O-41, shared with `27`): the search/indexing plane IS live** (`apps/search/api.py`: `POST …/query` → `SemanticSearchResult` + `…/index`); what is `spec-only · gap` is the **managed vector-index/RAG/AI-functions plane**, owned by **`27`** (retrieval tools land under AEGIS policy per the RDP). **Where we exceed:** masked rows offer `Request access` and every search is self-logged with fail-closed masking — no silent empty list in any state.

**Flows** — `VOY-DESIGN-10` **J8** + **J1** entry.
```mermaid
flowchart TD
  Q[Query] --> H{Hybrid retrieval}
  H --> S[POST /v1/search/query - semantic]
  H --> O[GET /v1/ontology/objects - keyword]
  S --> R[Merged results with scores + provenance]
  O --> R
  R --> F[Filter chips - narrower set]
  F --> V{View}
  V --> T[Table]
  V --> C[Cards]
  V --> G[Chart / Map]
  F --> CMP[Compare sets 03-3]
  F --> PIV[Pivot to linked 03-4]
  F --> SQL[Analyze using SQL 03-1]
```

**Accessibility** — 1.4.1 (selection not color-only: checkbox + label), 1.4.3, 2.4.3 focus order chips→results, 2.4.6 result headings identify object + type, 4.1.2 table semantics (`role="table"` today), 4.1.3 live region on result counts, 2.1.1 keyboard bulk selection.

**Telemetry & ACs**
| Event | AC |
|---|---|
| `voyant.ui.search.query` (latency, result count, index age) | AC-03-006 hybrid results render with score + type + provenance |
| `voyant.ui.search.index` | AC-03-007 indexed doc is retrievable by id |
| `voyant.ui.search.access_request` | AC-03-008 masked rows expose `Request access`, never raw payload |
| `voyant.ui.search.partial` | AC-03-009 unreachable sources render partial-data strip |

---

## 03-3 · Saved Explorations & Compare Sets — `VOY-UIUX-F-03-03`

**Compliance:** as file header. **Status:** `spec-only` (Tier M3 per `08` §2 "saved explorations M3"). Live substrate today: SQL saved queries + sharing (`/v1/sql/saved*`, 03-1). No exploration/compare backend object exists in `apps/` — this screen is the forward spec.

**Purpose & user stories**
1. As an analyst I save a filtered exploration (query + filters + view config) and re-run it live tomorrow.
2. As an ops lead I compare two object sets (e.g. churn-risk vs renewed) and see row/property diffs.
3. As an agent I propose a saved exploration from a mission's findings; a human promotes it to shared.
4. As a principal I share an exploration by URL and know exactly what a viewer will see.

**Mock — regions A–F**
```
┌────────────────────────────────────────────────────────────────────────────────┐
│ A  /admin/search?e=exp-7f3   [Cmd+K]  acme-ec        [Agent rail ▸ mission ctx]  │
├─────────────┬───────────────────────────────────────────────┬──────────────────┤
│ B           │ C EXPLORATION CANVAS                          │ D AGENT RAIL     │
│ EXPLORE     │ [1] header: "EC churn-risk Q4"  ●live  Saved   │ "Draft an         │
│ ▸ exp-7f3 ◂ │     by maria · shared · version 3             │  exploration of   │
│ ▸ exp-2a1   │ [2] QUERY BUILDER  status=churn ∧ region=EC   │  these sets"      │
│ SETS        │ [3] VIEW: [Charts][Table][Objects]  export ▾   │ ── tools ──       │
│ ▸ set-A (24)│ ┌ COMPARE ─────────────────────────────────┐  │ (spec-only:       │
│ ▸ set-B (18)│ │ set-A 24 vs set-B 18 · 9 only-A 3 both   │  │  exploration     │
│ └+ new set  │ │ [side-by-side diff grid]  + bulk action   │  │  tools)          │
├─────────────┴───────────────────────────────────────────────┴──────────────────┤
│ F  re-run live · last run 09:41 · partial: 1 filter source stale               │
└────────────────────────────────────────────────────────────────────────────────┘
```

**Layout regions → tokens**
| Region | Contents | Tokens |
|---|---|---|
| [1] Header | name, owner, sharing state, version badge | `theme.brand-text` links, `latón` badge for version |
| [2] Query builder | point-and-click conditions (filter builder parity `view-ontology` `_renderFilterBuilder`) | `theme.surface-card`, `radius.md` |
| [3] Compare grid | only-A / only-B / both columns | `viz.1` vs `viz.2` + pattern/label (never color alone) |

**Buttons & controls / forms & fields**
| Control | Label | Behavior |
|---|---|---|
| Primary | `Re-run live` | re-executes against current data (Palantir "re-run live") |
| Secondary | `Save` / `Save as copy` / `Share…` | share uses `/v1/sql/saved/{id}/share` semantics as the model |
| Secondary | `Compare sets…` | pick ≥2 sets → diff |
| Field | `Exploration name *`, `Description`, `Visibility (Private/Workspace/Public)` | — |
| Field | `Add condition…` (property, operator, value) | typed operators per property value type |

**State matrix** — same 9 states as 03-1 with: empty → "No saved explorations yet — save a search to make it repeatable."; pending-approval → agent-drafted exploration waits for `Promote to shared`; conflict → concurrent edit of same exploration → `Reload / Save as copy` (no silent overwrite); degraded → re-run DENIED fail-closed.

**Interactions & keyboard** — `⌘S` save · `⌘⇧C` compare · `⌘⇧L` re-run · drag sets onto compare tray · deep-link restore on load (`e=` param, 03-4).

**Permission & tenant matrix** — creator full control; workspace sharing requires approval (03-1 share rules); viewers read-only; agents may **draft** (never publish) — promotion is human (`10-FLOWS.md` §7 posture). Tenant fail-closed as before.

**Agent contract** — Tools: `voyant.search`, `voyant.ontology.objects.list`, `voyant.sql` (to prototype the filter). Approval: publish/share any exploration, any bulk action over compared sets. Forbidden: silently widening a shared exploration's filter set; deleting a human-owned exploration.

**API bindings**
| Endpoint | Use | Status |
|---|---|---|
| `GET/POST /v1/sql/saved`, `GET/PUT/DELETE /v1/sql/saved/{query_id}`, `POST /v1/sql/saved/{query_id}/share` | live substrate (SQL saved queries) | live |
| `GET /v1/ontology/objects?type_id=` + `POST /v1/ontology/objects/{type_id}/aggregate` | set materialization + counts | live |
| explorations CRUD (`/v1/search/explorations` style) | saved Exploration object | `spec-only` |
| compare-set diff endpoint | set diff engine | `spec-only` |

**Palantir traceability** — `VOY-DESIGN-08` §2 "Object Explorer exploration" (save Explorations re-run live, compare object sets, drill-down subsets) + §6 contract list; `08-PALANTIR-BENCHMARK.md` §8 must-clone **#11** publishing/versioning + changelog diffs (version badge, `Reload / Save as copy` conflict path).
**Why we differ:** explorations are agent-proposable artifacts under review — a mission can hand back a *reproducible* view of what it found, not just chat text.
**Benchmark (Databricks-class):** §2.1 register row "Genie / AI-BI — conversational analytics" → `partial` (no scheduled NL analytics) with honesty note: there is **no exploration/compare backend object** today (`spec-only · gap`, evidence index below) and Tier M3 — never claimed as shipped; §2.2 "BI dashboards, widget grid" class → `partial`. **Where we exceed:** promotion is human-only and receipted (AC-03-012) — an agent-drafted exploration can never become shared without a human decision.

**Flows** — `VOY-DESIGN-10` J8 (persist) + J6 (mission → artifact). Mermaid in 03-4 covers the pivot chain; here the key loop:
```mermaid
flowchart LR
  A[Search results 03-2] --> B[Save exploration]
  B --> C{Owner review}
  C -->|promote| D[Shared with workspace]
  C -->|reject| E[Remains private draft]
  D --> F[Re-run live tomorrow]
  F --> G[Compare vs new set]
```

**Accessibility** — diff grid uses row headers + text markers (`only-A`/`only-B`/`both`) not hue alone (1.4.1), 2.4.6 labeled regions per compare column, focus trapped modal compare picker with Esc exit (2.1.2), 4.1.3 announce "9 objects only in set A".

**Telemetry & ACs**
| Event | AC |
|---|---|
| `voyant.ui.exploration.save/.rerun` | AC-03-010 saved exploration re-runs to a fresh result set with identical filters |
| `voyant.ui.compare.diff` | AC-03-011 diff reports only-A/only-B/both counts matching sets |
| `voyant.ui.exploration.promote` | AC-03-012 agent-drafted exploration never becomes shared without human approval |

---

## 03-4 · Pivot-to-Linked & Deep-Link URL Contract — `VOY-UIUX-F-03-04`

**Compliance:** as file header. **Status:** `live (partial)` — traversal + pivot table components live (`apps/ontology/api_objects.py` traverse/aggregate, `dashboard/src/components/voyant-pivot-table.ts`, `voyant-graph-view.ts`); URL contract below is `spec-only` (router paths exist in `dashboard/src/main.ts`; query-param handling not implemented today).

**Purpose & user stories**
1. As an analyst I select rows and "pivot to linked objects" (e.g. invoices → their customers) keeping the selection as context.
2. As a user I copy the URL and a colleague opens the exact same view (query, filters, selection, mode).
3. As an agent I deep-link my findings so the principal lands where the evidence is.
4. As support I can reproduce a bug from a URL alone.

**Mock — regions A–F**
```
┌────────────────────────────────────────────────────────────────────────────────┐
│ A  /admin/ontology?o=INV-991&t=invoice&panel=links&sel=…   [Agent rail]         │
├─────────────┬───────────────────────────────────────────────┬──────────────────┤
│ B           │ C CANVAS + PIVOT TRAY                         │ D AGENT RAIL     │
│             │ [1] selection pill row: ☑ INV-991 ☑ INV-992  × │ "Pivot selection │
│             │ [2] PIVOT MENU  → linked types:                │  to customers"   │
│             │     customer (2)   contract (2)   org (1)      │ ── tools ──      │
│             │ [3] PIVOT TABLE (voyant-pivot-table)           │ voyant.ontology  │
│             │     rows=customer  cols=month  vals=Σ amount   │  .traverse       │
│             │ [4] DEEP LINK: [/admin/…&sel=…]  🔗 Copy       │ voyant.ontology  │
│             │ E drawer: object panel view (04-2)             │  .objects.get    │
├─────────────┴───────────────────────────────────────────────┴──────────────────┤
│ F  URL state: q · e · t · o · mode · sel · panel — all restored on load         │
└────────────────────────────────────────────────────────────────────────────────┘
```

**Deep-link URL contract (all screens)**
| Route | Params (stable contract) | Restores |
|---|---|---|
| `/admin/sql` | `q=<saved-id>`, `run=0|1` | saved query + optional auto-run (default 0) |
| `/admin/search` | `e=<exploration-id>`, `set=<set-id>`, `view=table|cards|chart|map`, `sel=<csv ids>` | exploration, view, selection |
| `/admin/ontology` | `t=<type-id>`, `o=<object-id>`, `mode=table|grid|graph|code|schema`, `view=full|panel` | explorer mode + object detail |
| `/admin/pipelines` | `p=<pipeline-id>`, `n=<step-id>`, `run=<run-id>`, `branch=<ref>` | pipeline, node, run detail |
| any | `tenant` is NEVER in URL — tenant comes from JWT↔`X-Tenant-ID` (fail-closed) | — |

**Layout regions → tokens** — pivot tray `theme.surface-elevated` + `shadow.md`; selection pills `theme.brand-wash` + `radius.full`; pivot grid `layout.table-row-height`, series `viz.1`–`viz.12`; deep-link chip `typography.family.mono` `typography.size.caption`.

**Buttons & controls / forms & fields**
| Control | Label | Behavior |
|---|---|---|
| Primary | `Pivot to linked` | executes `GET /v1/ontology/objects/{object_id}/traverse` per selected object |
| Secondary | `Copy link` | copies canonical URL (params sorted, no ephemeral state) |
| Field | pivot builder: `Rows`, `Columns`, `Values` (aggregate) | backed by `POST /v1/ontology/objects/{type_id}/aggregate` |

**State matrix** — standard 9. Notable: conflict = selection contains objects deleted since load → pills struck-through with `Refresh selection`; denied = traverse hits a non-traversable permission boundary → 403 card naming the missing scope; offline = deep link still opens with cached shell + `offline` banner.

**Interactions & keyboard** — `P` pivot selection · `⌘⇧L` copy link · `Esc` clears selection · graph nodes keyboard-navigable (arrow keys move, Enter opens) per `voyant-graph-view` contract.

**Permission & tenant matrix** — pivot results are intersected with the caller's object visibility (AEGIS/markings); shared links do NOT grant access (recipient sees masked rows + Request access); agents may pivot within granted scopes and must include the deep link in receipts.

**Agent contract** — Tools: `voyant.ontology.traverse`, `voyant.ontology.objects.get|list`, `voyant.ontology.links.create|delete` (write → approval). Approval: creating/deleting links. Forbidden: constructing links outside `write:ontology`; embedding tenant in URLs.

**API bindings**
| Endpoint | Use | Status |
|---|---|---|
| `GET /v1/ontology/objects/{object_id}/traverse` (multi-hop) | pivot-to-linked | live |
| `POST /v1/ontology/objects/{type_id}/aggregate` | pivot aggregation | live |
| `GET /v1/ontology/links` · `GET /v1/ontology/link-types` | linked-type menu | live |
| `GET /v1/lineage/{urn}/graph` | provenance sidecar | live |
| query-param router contract (table above) | deep-link restore | `spec-only` |

**Palantir traceability** — `VOY-DESIGN-08` §2 (pivot to linked objects, deep-link URLs), §6 deep-link URL scheme `/admin/search?e=<exploration-id>`; `08-PALANTIR-BENCHMARK.md` §8 must-clone **#6** lineage graph as ops console and **#17** check-access panel (masked rows → `Request access`).
**Why we differ:** deep links are **evidence links** — agents cite them in answers/receipts (`10-FLOWS.md` J8 provenance badge), making the URL contract part of the trust model, not a convenience.
**Benchmark (Databricks-class):** §2 "Unity Catalog lineage — impact before change" → CLONE + §2.2 peer class "Lineage, impact-before-change" (Databricks Unity lineage · Palantir) → status **`partial`** — honesty note: blast radius analysis is `partial` (`09`); shared links grant nothing — recipient gets masked rows + `Request access`. **Where we exceed:** the URL contract is part of the trust model — agents must cite the deep link inside the receipt, so the evidence chain survives the chat.

**Flows** — `VOY-DESIGN-10` J8 (challenge → open lineage path).
```mermaid
flowchart LR
  S[Selection of rows] --> P[Pivot menu - linked types]
  P --> T[traverse multi-hop]
  T --> G[Pivot table / graph]
  G --> L[Copy deep link]
  L --> R[Recipient opens URL]
  R --> M{Permission check}
  M -->|pass| V[Same view restored]
  M -->|fail| X[Masked + Request access]
```

**Accessibility** — 2.4.1 bypass blocks (skip to canvas), 2.4.7 visible focus on pills/nodes, 1.4.11 node/edge contrast, 4.1.2 graph nodes expose name/role/value via aria tree, 4.1.3 announce pivot result dimensions, 2.3.3 motion: `motion.duration.reduced` under `prefers-reduced-motion`.

**Telemetry & ACs**
| Event | AC |
|---|---|
| `voyant.ui.pivot.linked` | AC-03-013 pivot resolves linked objects of selected rows within scope |
| `voyant.ui.deeplink.copy` / `.restore` | AC-03-014 pasted URL restores query, mode, and selection exactly |
| `voyant.ui.deeplink.denied` | AC-03-015 recipient without access sees masked view + Request access |

---

**Adoption + exceeds requirements (match/exceeds rows — `research/2026-12-16-exceeds-register.md`
§1.3, §4.1/§4.2):**

| ID | Requirement (shall) | AC |
|---|---|---|
| VOY-03-901 | The SQL console shall offer **Instant-SQL as-you-type with CTE click-through** (MotherDuck adoption): result previews stream as the human types from read-only preview execution, and the receipted run remains the exact buffer text the human sees (G-12) | AC-03-901 |
| VOY-03-902 | Search/exploration results shall render on a **Quiver-class typed card canvas** (Palantir adoption): each row renders as a typed object card (type, provenance, deep link) switchable with the table view — never an untyped text card | AC-03-902 |

| AC | Statement |
|---|---|
| AC-03-901 | As-you-type previews render from read-only preview execution only; the executed + receipted query is always the restated buffer text the human approves (G-12), never the preview fragment. |
| AC-03-902 | Typed cards render type + provenance + deep link per row and switch 1:1 with the table view; a row without a verified type renders `unknown` — never a fabricated card. |

**Exceeds positioning (register §1.3):** saved **Explorations + Compare Sets + pivot-to-linked** persist
as **governed objects with receipts** — this workbench turns mission findings into reproducible,
human-promoted artifacts, not chat text (evidence **AC-03-012**: an agent-drafted exploration never
becomes shared without a human decision; every version carries its changelog).

---

## 03-5 · Flows — all module actions + dual-lane sequences (VOY-DESIGN-10 J8 · J1 · J6)

**Module actions — every tool-sheet and button action across 03-1…03-4 (gates and receipts):**

```mermaid
flowchart TD
  M[SQL and Search module actions] --> RQ[Run Query - Ctrl+Enter]
  RQ --> GC{Grant execute sql + policy healthy}
  GC -->|denied| HD[403 hard card - fail-closed]
  GC -->|store down| FC[Banner + Run disabled - fail-closed]
  GC -->|ok| R1[Run receipt - query_id + timing + truncated]
  M --> SV[Save / Update]
  SV --> R2[Saved-query receipt]
  M --> SH[Share to workspace]
  SH --> SA{Approval - REJECT-SELF hidden for requester}
  SA -->|reject| M
  SA -->|approve| R3[Share receipt + visibility diff]
  M --> PR[Table click prefill - SELECT LIMIT 100]
  M --> HS[History click - restores buffer]
  M --> IX[Index document]
  IX --> IW{write documents grant}
  IW -->|no| HD
  IW -->|yes| R4[Index receipt]
  M --> SE[Search - hybrid retrieval]
  SE --> VW[View - Table / Cards / Chart / Map]
  SE --> CP[Compare selected / Bulk action / Export CSV]
  CP --> CA{Approval - data_export + action_execution}
  CA -->|approve| R5[Bulk receipt]
  M --> EX[Save exploration]
  EX --> EXO{Owner review - promote to shared}
  EXO -->|promote - human-only| R6[Exploration receipt - version + changelog]
  EXO -->|reject| EX2[Remains private draft]
  M --> PV[Pivot to linked]
  PV --> CPY[Copy link - deep-link evidence]
  PV --> LK{Create / delete link}
  LK -->|scope missing| HD
  LK -->|approved| R7[Link receipt + deep link cited]
  AG2[Agent proposes run or share] -.->|fail-closed| RS[DENY + denial receipt - REJECT-SELF]
```

**Agent lane — flagship agent-driven interaction (Human → Agent → MCP gateway → Screen →
Receipts ledger):**

```mermaid
sequenceDiagram
  actor H as Human - analyst
  participant A as Agent rail - governed tools
  participant GW as MCP gateway
  participant S as SQL console 03-1
  participant L as Receipts ledger
  H->>A: top 10 accounts by churn
  A->>GW: GET /mcp-gateway/tools/list
  GW-->>A: exact tool set - voyant.sql under grant
  A->>S: draft SQL restated into editor buffer
  A->>GW: propose run + share to workspace
  GW-->>A: approval required - share writes visibility
  Note over A,H: REJECT-SELF - agent cannot approve its own proposal - AC-AG-003
  H->>S: Approve run - or Ctrl+Enter on the restated SQL
  S->>GW: POST /v1/sql/query - read-only engine
  GW-->>S: rows + query_id + truncated flag
  S->>L: run receipt - actor + lane + provenance badge
  L-->>H: receipt + undo handle - shared shape
```

**Human lane at parity — same artifact and receipt shape, actor differs:**

```mermaid
sequenceDiagram
  actor HU as Human - analyst
  participant UI as SQL and Search screens
  participant API as Console API
  participant L as Receipts ledger
  HU->>UI: type SQL in Monaco + Save + Share
  UI->>API: POST /v1/sql/query + saved CRUD + share
  API-->>UI: rows + query_id - the exact verdict the agent lane sees
  UI->>L: run + save + share receipts - shape identical to agent lane
  HU->>UI: Search + Save exploration + Promote to shared
  UI->>API: POST /v1/search/query + exploration promote
  UI->>L: exploration receipt + version changelog
  HU->>UI: Pivot to linked + Copy link
  UI->>L: pivot receipt citing the deep link
```

- Parity rule: both lanes produce the identical query/exploration artifact schema and the identical
  receipt shape; the only asymmetry is the human-only power set (run-approve, promote, share-decide)
  and the REJECT-SELF guard (AC-AG-003). Every deep link an agent cites is validated against the
  URL contract in 03-4 before the receipt is written.

## Evidence index & known gaps (doc-truth)

- Verified mounts: `apps/core/api.py` (all `/v1/*` prefixes cited) · `voyant_project/urls.py` (`v1/` mount) · `dashboard/src/lib/api.ts` (`API_BASE='/v1'`).
- UI evidence: `dashboard/src/views/view-sql.ts`, `view-search.ts`, `dashboard/src/main.ts` (26 routes), components `voyant-monaco-editor.ts`, `voyant-data-table.ts`, `voyant-pivot-table.ts`, `voyant-graph-view.ts`.
- **Gaps found:** (1) no Exploration/compare-set backend object → 03-3 is `spec-only`; (2) deep-link query params unimplemented in `Router` today; (3) `view-sql.ts` calls `/v1/admin/sql/tables` while `apps/sql/api.py` also exposes `/v1/sql/tables` — two live surfaces for schema; keep both cited, consolidate later; (4) approvals API (`apps/approvals/api.py`) has approve/reject but **no amend endpoint** despite `09-AGENTIC-ADMIN.md` AC-AG-006 — Amend is composed in UI as reject-with-reason + re-request (native amend `spec-only`).
