# VOYANT-RFP-12-PRISM-V5 — PRISM, Analytics & Visualization

**Document ID:** VOYANT-RFP-12-PRISM-V5
**Status:** Active
**Version:** 5.0.0
**Date:** 2026-12-08
**Series:** Voyant v5 Module RFPs (RFP-12 of the V5 Open-Palantir program)
**Compliance:** ISO/IEC/IEEE 29148 · ISO/IEC 25010 · ISO/IEC 29119
**Audience:** Implementing engineers, tech leads, QA, accessibility reviewers
**Parent documents:** `docs/plans/2026-12-08-VOYANT-V5-OPEN-PALANTIR-MASTER-PLAN.md`, `RULES.md`
**Sibling RFPs:** AUGUR RFP-01 (ontology) · NOMOS RFP-02 (governed actions) · CHRONOS RFP-03 (run lifecycle) · MNEMOSYNE RFP-06 (versioning/co-branching) · FATES RFP-07 (lineage) · AEGIS RFP-08 (policy/markings) · PYTHIA RFP-09 (agent platform) · CRUCIBLE RFP-10 (evals) · DELPHI RFP-11 (NL operator)
**Benchmark source:** Palantir Foundry / AIP platform research program, 2026-12-08 — this module owns functions **#30–34** of the Voyant v5 Palantir function inventory (Contour-class table analysis + boards, Quiver-class object/time-series analysis, visualization grammar, parameterized/shareable/embeddable dashboards, global identifiers/cross-filtering).

| Rev | Date | Author | Change |
|-----|------|--------|--------|
| 5.0.0 | 2026-12-08 | Voyant Platform Team | Initial issue. Post-cleanup baseline (2026-12-08 audit). ECharts status corrected (ASF TLP, not incubating); "20 components"/"12 endpoints" brief figures corrected (9 components / 11 endpoints). |

> **Truth discipline:** every "Voyant today" claim cites `file:line` verified on 2026-12-08. One prompt-supplied figure was corrected during verification (Apache ECharts is an ASF **Top-Level Project**, not incubating — see §5). Dashboard fake widgets/dead components were removed 2026-12-08; nothing here claims them.

---

## 1. Module Charter

### 1.1 Mission

PRISM is Voyant's **analytics and visualization subsystem**: table-scale point-and-click analysis and boards (Palantir Contour-class), object- and time-series analysis with canvas/graph modes, formulas and window functions (Palantir Quiver-class), a declarative visualization grammar with pivots, maps, timelines and metric cards, and parameterized, shareable, embeddable dashboards with global identifiers and cross-filtering — all bound to the ontology, all governed by markings at query and render time. PRISM is where the platform becomes legible: the light split so a decision-maker can see the structure.

### 1.2 Codename rationale

Voyant's naming strategy is sight/oracle themed. **PRISM** takes white-light data and splits it into comprehensible spectra — analysis views of a single underlying reality. It pairs with **AUGUR** (RFP-01, the ontology it binds to), **DELPHI** (RFP-11, who builds analyses by instruction), and **CRUCIBLE** (RFP-10, whose eval evidence PRISM displays).

### 1.3 Boundaries

**In scope:** analysis session model (filters, sorts, derived fields, pivots, aggregates at table scale); boards/dashboards and their widget system; object canvas + graph modes; time-series analysis; the PRISM viz grammar + renderers; parameterization; sharing/embedding; cross-filtering/global identifiers; result transport performance; accessibility conformance.

**Out of scope:** SQL execution engines (Trino/DuckDB paths in `apps/sql`/`apps/core/lib/trino.py` — PRISM consumes); ontology schema editing (AUGUR RFP-01); pipeline execution (CHRONOS RFP-03); the no-code builder's widget-composition DSL for *apps* (master-plan M4.b — PRISM supplies the viz components it composes); alerting/notifications; NL instruction parsing (DELPHI RFP-11 issues PRISM specs, it doesn't parse them); mobile clients.

---

## 2. Palantir Benchmark — Voyant Today

Benchmark = Palantir Contour (table-scale analysis + boards) + Quiver (object/time-series analysis) + visualization grammar, embedding, cross-filtering. Gap: **Have / Partial / Missing**.

| # | Palantir implementation | Voyant today (file:line evidence, verified 2026-12-08) | Gap |
|---|---|---|---|
| 30.1 | Table-scale point-and-click analysis (filter/sort/aggregate without SQL) | SQL console only: `dashboard/src/views/view-sql.ts` (317 lines, Monaco editor, saved-query CRUD via `/sql/saved`); `SavedQuery` model with parameters + sharing (`apps/sql/models.py:10-60`); sortable/formatted table component `voyant-data-table.ts` (client-side) | **Partial** |
| 30.2 | Boards/dashboards (Contour-class) | Real builder + models: `Dashboard` (`apps/dashboard_builder/models.py:14`, layout/tags/is_public `models.py:40-57`), `Widget` (`models.py:90`; **13 declared widget types** `models.py:98-113` incl. map/heatmap/custom — while the builder UI palette offers only 5: chart/table/kpi/text/iframe, `view-dashboards.ts:10,44-51`), config/position/size (`models.py:130-160`); 11 REST endpoints (`apps/dashboard_builder/api.py` — dashboard CRUD ×5, widget CRUD ×5, `reorder_widgets` `api.py:333`; the brief's "12 endpoints" figure is not reproducible — count is 11); UI `view-dashboards.ts` (852 lines): 12-col grid, palette drag/drop, widget reorder + resize + config panel + save (`view-dashboards.ts:96-310`), WS auto-refresh `/ws/dashboards` with 5 s reconnect (`view-dashboards.ts:145-205`) | **Partial** |
| 30.3 | Widget data binding + honest rendering | Widget bodies render an explicit empty state ("No data yet" + configured source) — no fake content (`view-dashboards.ts:725-740`, comment: "the backend exposes only widget CRUD (no widget data endpoint)") | **Partial** (binding layer missing) |
| 31.1 | Object analysis: canvas + graph modes (Quiver-class) | Graph component exists: `voyant-graph-view.ts` (`GraphNode`/`GraphEdge`, SVG layout); object detail `voyant-detail-panel.ts`; browser canvas `voyant-browser-canvas.ts`; ontology read/traverse MCP tools (14 tools, `apps/mcp/tools_ontology.py`) — no object analysis workspace | **Partial** |
| 31.2 | Time-series analysis (align, resample, compare periods) | KPI SQL templates use window functions (`apps/analysis/lib/kpi_templates.py`, 560 lines, 16 registered templates — e.g. `LAG(...) OVER (ORDER BY date)` revenue growth at `kpi_templates.py:90-100`); forecasting primitives (`apps/analysis/lib/forecasting.py`, `services_forecasting.py`); no time-series analysis UI | **Partial** |
| 31.3 | Formulas (derived columns from expressions) | None (KPI templates are fixed SQL with named placeholders, `kpi_templates.py:56-75`) | **Missing** |
| 31.4 | Window functions (user-facing lag/lead/rolling) | Only inside hardcoded template SQL (`kpi_templates.py:90-155`); not user-expressible | **Missing** (user-facing) |
| 32.1 | Visualization grammar (Vega-class declarative spec) | Chart component wraps ECharts with a config surface of `chartType` bar/line/area/pie/scatter + dataSource (`view-dashboards.ts:770-790`); `voyant-chart.ts` (175 lines, lazy ECharts init `voyant-chart.ts:15-41`) — no grammar, no spec schema | **Partial** |
| 32.2 | Pivots | Client-side pivot component: `voyant-pivot-table.ts` (row/column fields, agg sum/avg/count/min/max, totals) — no server-side pivot at table scale, no integration into boards | **Partial** |
| 32.3 | Maps 2D/3D | No map component in `dashboard/src/components/`; the model declares a `map` widget type (`apps/dashboard_builder/models.py:98-113`) with **no renderer** — such widgets fall through to the honest empty state (`view-dashboards.ts:730-740`) | **Missing** |
| 32.4 | Timelines | None | **Missing** |
| 32.5 | Metric cards | `voyant-metric-card.ts` (label/value/trend/trendDirection) | **Have** |
| 33.1 | Parameterized dashboards | Saved queries support named parameters (`apps/sql/models.py:32-38`); dashboards/widgets have no parameter model | **Partial** |
| 33.2 | Shareable dashboards | `Dashboard.is_public` (`models.py:53`), `SavedQuery.is_public`/`shared_with` (`sql/models.py:41-50`); no share links, snapshots, or ACL matrix | **Partial** |
| 33.3 | Embeddable dashboards (into apps/object views/docs) | Iframe widget config only (`view-dashboards.ts:798-806` — embeds *external* URLs); no first-party embed SDK/token | **Missing** |
| 34 | Global identifiers / cross-filtering across analyses | None | **Missing** |

**Tally: Have 1 · Partial 10 · Missing 5.**

**Honest summary:** the dashboard *interaction layer* is real — grid, drag/drop, resize, config, save, WS refresh (`view-dashboards.ts`) — and the component library (9 components in `dashboard/src/components/`: saas-sidebar, voyant-browser-canvas, voyant-chart, voyant-data-table, voyant-detail-panel, voyant-graph-view, voyant-metric-card, voyant-monaco-editor, voyant-pivot-table) is genuine Lit 3 code. What is missing is the **analysis model beneath it**: no data-binding layer (widget bodies honestly show "No data yet"), no formulas, no server-side pivot, no maps/timelines, no cross-filtering, no parameters at dashboard scope, no embedding. The dashboard UI stack (Lit 3 + Vite 7 + ECharts 6 + Monaco 0.56 per `dashboard/package.json`) is the right base. Note the audit brief's "20 components" figure is not reproducible from `dashboard/src/` (9 shared components + 27 views + 4 lib modules, `customElement` definitions total 36 across views and components); the file-verified counts are used.

---

## 3. Functional Requirements

Priority: **P0** release-blocking; **P1** benchmark parity; **P2** desirable.

### 3.1 Analysis model (Contour-class, #30)

- **RFP-12-FR-001 (P0)** PRISM shall provide an **analysis session** entity over a tabular source (SQL query, saved query, KPI template render, or ontology object set): point-and-click filter, sort, group-by/aggregate, hide/show columns, and derived columns — without writing SQL.
  - *AC:* Given a 1M-row table, a user builds filter → group-by → aggregate → sort interactively; the generated query is inspectable and reproducible; session state is persistable and reloadable byte-identical.
- **RFP-12-FR-002 (P0)** Analysis operations shall compile to **validated, parameterized SQL** through the existing safe SQL path (read-only, tenant-scoped) — no string-interpolated user values; EXPLAIN-based guard against runaway scans.
  - *AC:* A filter value containing `'; DROP` is parameterized (fuzz corpus passes); a group-by over an unindexed 100M-row column is either executed within the query-guard limits or refused with guidance — never hangs the worker.
- **RFP-12-FR-003 (P0)** PRISM shall provide **boards** (dashboard entity v2): named, versioned collections of widgets over analysis sessions/objects, with layout, description, tags, ownership, and status lifecycle (`draft/published/archived`, extending `Dashboard.Status` `models.py:19`).
  - *AC:* Board create/update/publish/archive round-trips via API; published boards are versioned — edits create a new version, viewers pin a version.
- **RFP-12-FR-004 (P0)** Every widget shall have a **data binding**: a typed source (analysis session, saved query + params, KPI template render, ontology query, static text, embedded external) plus a render spec (PRISM grammar §3.4), replacing today's empty-state-only bodies.
  - *AC:* A bound widget renders real data with loading/error/empty states (honest empty state per `view-dashboards.ts:725-740` design); a broken binding shows the error source, never placeholder data.
- **RFP-12-FR-005 (P1)** Boards shall support the existing WS auto-refresh semantics as **subscriptions**: widget data refresh on source change with diffed updates and reconnect/backoff (today's `/ws/dashboards` pattern, `view-dashboards.ts:145-205`, extended to data, not just layout).
  - *AC:* A source update propagates to affected widgets ≤ 2 s on the reference deployment; layout-only updates do not refetch data; WS loss degrades to polling with visible staleness indicator.

### 3.2 Object & time-series analysis (Quiver-class, #31)

- **RFP-12-FR-006 (P0)** PRISM shall provide an **object analysis workspace** (canvas mode): an object set (from ontology query/search) rendered as a synchronized multi-view canvas — table, detail, graph, map (where applicable) — with selection shared across views via **global identifiers** (FR-018).
  - *AC:* Selecting an object in the table highlights it in graph and detail views; a 10k-object set renders interactively (paged/windowed); all views honor markings at render (a masked property stays masked in every view).
- **RFP-12-FR-007 (P0)** The workspace shall offer **graph mode** over the ontology: expand links from a selected object (direction/depth/typed), with layout persisted per analysis; reusing `voyant-graph-view.ts` semantics (GraphNode/GraphEdge contract) at interactive scale.
  - *AC:* Expanding 2 hops from an object with 1k neighbors renders ≤ 3 s and supports neighbor filtering by link type; expansion respects link-type permissions (disallowed edges invisible and unexpandable).
- **RFP-12-FR-008 (P0)** PRISM shall provide **time-series analysis**: select date/time property → series construction, period comparison (WoW/MoY), resample (bucket), and rolling aggregates via window functions (FR-011).
  - *AC:* A series over 3 years of daily points resamples to weekly with correct bucket semantics (timezone-stamped); period comparison overlays align on bucket boundaries; gaps are explicit (no interpolated lies).
- **RFP-12-FR-009 (P0)** PRISM shall provide a **formula language** for derived columns: typed expressions over columns (arithmetic, conditionals, string/ date functions, references to aggregates), sandboxed, side-effect free, with validation and unit/typing errors surfaced before execution.
  - *AC:* Formula `revenue / NULLIF(cost,0)` compiles to SQL and evaluates identically on all rows; an invalid formula shows the error position; formulas participate in the analysis spec (versioned, reproducible).
- **RFP-12-FR-010 (P1)** Formula definitions shall be shareable across analyses and users (named calculated fields bound to object types/datasets), with change history.
  - *AC:* Editing a named field updates referencing analyses only on their next run — pinned versions remain reproducible.

### 3.3 Window functions, pivots, maps, timelines, metric cards (#31.4, #32)

- **RFP-12-FR-011 (P0)** Users shall express **window functions** directly: `lag/lead`, `running totals`, `rolling averages` (frame specs), `rank/dense_rank`, `percent of group` — over the analysis result set, compounding with FR-009 formulas.
  - *AC:* A rolling-7-day average with a 3-row hole behaves per documented null policy; rank ties are deterministic; generated SQL passes the safe-SQL guard.
- **RFP-12-FR-012 (P1)** PRISM shall provide **server-side pivots** at table scale (row/column dimensions + value aggregations + totals/subtotals), rendering through `voyant-pivot-table.ts`'s existing contract (`ValueField`, agg sum/avg/count/min/max) but computed by the query layer, not the browser.
  - *AC:* A pivot over 5M rows × 2 dimensions returns within the FR-022 latency budget via SQL pushdown; totals match an independent SQL check to the cent; browser memory stays bounded (windowed rendering).
- **RFP-12-FR-013 (P1)** PRISM shall provide **2D maps**: point/choropleth layers over geographic properties (lat/lon or geo-id joins), with tooltips, brush-select → cross-filter (FR-018), and tile attribution.
  - *AC:* 50k points render at interactive frame rates via clustering; brush-select updates linked widgets; map tiles work offline in air-gapped deployments via bundled/served tile cache (no external CDN dependency).
- **RFP-12-FR-014 (P2)** PRISM shall provide **3D map/globe views** for spatial analysis (height/heat/trajectory layers). Implementation choice subject to the §5 exception review (deck.gl-class renderer); descope is acceptable if the 2D + isometric needs of design partners are met.
  - *AC:* (If built) 3D view renders ≥ 100k features with LOD, cross-filters with 2D views, and runs on the reference laptop GPU profile.
- **RFP-12-FR-015 (P1)** PRISM shall provide **timelines**: event/interval visualization over object time properties (single objects, object sets, or linked lifecycles), with zoom, brush-range filter → cross-filter, and interval-overlap inspection.
  - *AC:* An object set with mixed instant/interval times renders on one axis with documented timezone semantics; brushing a range filters linked widgets through the global identifier bus.
- **RFP-12-FR-016 (P1)** **Metric cards** (today: `voyant-metric-card.ts` label/value/trend) shall extend to: sparkline, comparison baseline, target/gauge semantics, drill-through to a bound analysis, and freshness stamp.
  - *AC:* A card bound to a KPI template render shows value + sparkline + delta with the data timestamp; drill-through opens the exact analysis session that produced it.

### 3.4 Visualization grammar (#32.1)

- **RFP-12-FR-017 (P0)** PRISM shall define a **declarative viz grammar** ("PRISM spec"): a JSON schema describing marks (bar, line, area, point, arc, rect, rule, text, path), encodings (x/y/color/size/shape/facet/tooltip), scales/legends, interactions (select/brush/zoom), and data sources (FR-004 bindings) — compiled 1:1 to Apache ECharts options, with a validator that rejects unknown fields and embedded code.
  - *AC:* Every spec renders deterministically (golden-image tests for each mark type); a spec containing script/expression-injection payloads is rejected by the validator; spec ↔ render round-trip preserves all supported features (documented gap list for unsupported ECharts options).
- **RFP-12-FR-018 (P1)** The grammar shall support **small multiples / faceting** and consistent theme tokens (Voyant design system), and export specs as portable JSON (an analysis spec is an owned file, per the program's portability principles).
  - *AC:* A faceted spec renders ≥ 20 facets within budget; exported spec re-imports byte-identical; theme change re-renders without spec edits.

### 3.5 Parameters, sharing, embedding, cross-filtering (#33–34)

- **RFP-12-FR-019 (P0)** Boards/analyses shall be **parameterized**: typed parameters (text, number, date range, enum, object reference) bound to widget queries/formulas, with a control bar, defaults, and URL-addressable state.
  - *AC:* Changing a date-range parameter updates all bound widgets; the URL reproduces the exact parameterized view for another authorized user; parameter values are always parameterized into SQL (FR-002 invariant).
- **RFP-12-FR-020 (P0)** Boards shall be **shareable**: ACL (view/comment/edit) per board, snapshot share links (immutable captured state), and export (PNG/PDF/CSV of widgets, spec JSON of the board).
  - *AC:* A snapshot link renders the captured state even after the underlying board version changes; a viewer without data permission sees the widget chrome with a permission notice — never leaked data; exports embed provenance (board id, version, timestamp).
- **RFP-12-FR-021 (P0)** Boards/widgets shall be **embeddable** first-party: signed embed tokens with scoped permissions and expiry, embeddable into object views, docs, and apps (and via DELPHI-generated apps), with the same markings enforcement as the host product.
  - *AC:* An embedded widget in an object view respects the object's markings and the viewer's role; a tampered/expired token renders a refusal; embeds never expose a broader query surface than the host context.
- **RFP-12-FR-022 (P0)** PRISM shall implement **global identifiers + cross-filtering**: every analysis row/object carries a stable global id; selecting/brushing in any widget emits selection events on a shared bus that other widgets consume as filters (per-link opt-in), surviving board parameter changes.
  - *AC:* Selecting 3 customers in a map filters the linked table, timeline, and metric cards to those ids within 500 ms; selection state is shareable in URL; conflicting filters show composed state (AND semantics documented).

### 3.6 Requirements summary

| ID | Title | Priority | Depends on |
|---|---|---|---|
| RFP-12-FR-001 | Analysis session (point-and-click) | P0 | — |
| RFP-12-FR-002 | Safe parameterized SQL compilation | P0 | FR-001 |
| RFP-12-FR-003 | Boards + versioned lifecycle | P0 | — |
| RFP-12-FR-004 | Widget data bindings | P0 | FR-001 |
| RFP-12-FR-005 | WS subscriptions + freshness | P1 | FR-004 |
| RFP-12-FR-006 | Object analysis canvas (multi-view) | P0 | AUGUR RFP-01 |
| RFP-12-FR-007 | Graph mode (link expansion) | P0 | FR-006 |
| RFP-12-FR-008 | Time-series analysis | P0 | FR-011 |
| RFP-12-FR-009 | Formula language | P0 | FR-002 |
| RFP-12-FR-010 | Named calculated fields | P1 | FR-009 |
| RFP-12-FR-011 | Window functions | P0 | FR-009 |
| RFP-12-FR-012 | Server-side pivots | P1 | FR-001 |
| RFP-12-FR-013 | 2D maps | P1 | FR-022 |
| RFP-12-FR-014 | 3D maps | P2 | FR-013 |
| RFP-12-FR-015 | Timelines | P1 | FR-022 |
| RFP-12-FR-016 | Metric cards v2 | P1 | FR-004 |
| RFP-12-FR-017 | PRISM viz grammar + validator | P0 | FR-004 |
| RFP-12-FR-018 | Faceting + themes + portable specs | P1 | FR-017 |
| RFP-12-FR-019 | Parameters + URL state | P0 | FR-004 |
| RFP-12-FR-020 | Sharing: ACL, snapshots, exports | P0 | FR-003 |
| RFP-12-FR-021 | First-party embedding | P0 | FR-020 |
| RFP-12-FR-022 | Global identifiers + cross-filtering | P0 | FR-006 |

---

## 4. Non-Functional Requirements (ISO/IEC 25010)

| Quality (25010) | Requirement | Concrete target |
|---|---|---|
| Performance efficiency | Table scale | 10M-row sources: first page < 2 s, interactive filter/aggregate < 5 s (p95) via Arrow transport + pushdown; pivot on 5M rows < 10 s (p95) |
| Performance efficiency | Render scale | 50k map points / 10k graph nodes / 100k timeline events at ≥ 30 fps interaction on the reference laptop (M-series, 16 GB) |
| Performance efficiency | Transport | Arrow Flight/IPC result transport ≥ 5× faster than JSON baseline for ≥ 100k-row results (benchmark recorded in CI) |
| Reliability | Reproducibility | Analysis spec + params + data snapshot ref ⇒ identical rendered results (deterministic query compilation; golden tests) |
| Reliability | Graceful degradation | WS loss → polling with staleness badge; source outage → per-widget error state, board remains usable |
| Security | Markings at render | Column/property masking enforced in every view, export, embed, and cross-filter payload (single policy engine per master-plan §3.5); leak tests on all channels ≥ 25 negative cases |
| Security | Embed safety | Embed tokens: scoped, expiring, signed; clickjacking defense per host policy; tampered token → refusal + audit |
| Security | Injection safety | PRISM spec validator rejects code/expressions in configs (no `new Function`, no script payloads); SQL always parameterized (fuzz corpus) |
| Accessibility | WCAG 2.1 AA | All board/analysis interactions keyboard-operable; color-blind-safe palettes; axe-core CI gate (dependency already present: `@axe-core/playwright` `dashboard/package.json`) with zero critical/serious violations on core views |
| Maintainability | Spec stability | PRISM spec JSON schema versioned; ≥ 85% coverage on spec compiler + query builder; golden-image suite for renderer |
| Compatibility | Stack | Lit 3 + Vite + ECharts 6 (existing `dashboard/package.json`); REST + WS contracts remain backward compatible through deprecation window |
| Usability | Honesty states | Loading/empty/error/stale states on every widget; no fabricated content (preserving the 2026-12-08 cleanup invariant, `view-dashboards.ts:725-740`) |

---

## 5. Technology Selection

**Policy:** ASF-first. Non-ASF choices = Exceptions. Status verified 2026-12-08 by web search (corrections noted).

| Concern | Choice | Foundation / license | Decision | Rationale |
|---|---|---|---|---|
| Table-scale analysis + SQL boards | **Apache Superset** (embedded) for dataset/SQL-level boards | ASF **Top-Level Project** (graduated 2021-01) | **Adopt** (scoped) | Contour-class point-and-click exploration over SQL datasets is a decade of work; Superset (ASF) ships SQL Lab + explore + dashboard embedding. Scoped to *dataset-level* analysis; **no ontology-object model exists in Superset** (verified gap) — object analysis builds natively (FR-006/007). Security integration (Voyant RBAC/markings ↔ Superset roles) is explicit work in D12.2 |
| Object canvas / Quiver-class workspace | **Custom build** (`apps/prism` backend + Lit views) | Apache-2.0 (Voyant) | **Build** | Ontology objects, links, markings, and action types have no representation in Superset or any ASF BI tool; the canvas binds to AUGUR objects — core IP |
| Chart rendering | **Apache ECharts** 6 (`echarts ^6.1.0`, already shipped) | ASF **Top-Level Project** since 2021-01-26 — *not incubating* (brief corrected) | Reuse | Already the renderer (`voyant-chart.ts:15-41`); TLP maturity; rich mark set incl. maps/geo |
| Viz grammar | **Custom PRISM spec compiled to ECharts options** | Apache-2.0 (Voyant) | **Build** (thin layer) | Decision vs Vega(-Lite): Vega is BSD-3 (UW) — non-ASF, would be an exception; ECharts is ASF and already in the bundle. A constrained compiling grammar over ECharts adds validation (injection-safe configs, FR-017) and portability without a second renderer. Vega-class *expressiveness* is the goal; Vega itself is not the dependency |
| Result transport | **Apache Arrow Flight / Arrow IPC** (Flight SQL where available) | ASF (Arrow TLP; Flight SQL subproject) | **Adopt** | JSON-over-REST is the table-scale bottleneck (row transposition + parse); Arrow columnar transport is the ASF-native answer (documented 20–50× vs JDBC-class baselines in Arrow community material). Honest fallback: if the deployment's Trino/DuckDB lacks a Flight endpoint (verification open question §9.2), serve Arrow **IPC over HTTP** from the Voyant API — same columnar payload, standard library support |
| Pivot/aggregation compute | SQL pushdown via existing Trino/DuckDB paths (`apps/core/lib/trino.py`) | ASF (Trino, DuckDB: MIT — pre-existing) | Reuse | Server-side pivots (FR-012) compile to SQL; no in-browser aggregation at table scale |
| 2D maps | ECharts geo + OSM tile data (self-hosted tiles for air-gap) | ECharts ASF; OSM data ODbL (data license — attribution required) | Reuse | No new renderer; air-gap requires self-served tiles (explicit deliverable) |
| 3D maps | Candidate **deck.gl** (P2) | BSD-3 (Uber/OpenJS Foundation) — **Exception**, pre-approved only if FR-014 proceeds | Conditional | Exception: no ASF option renders 3D WebGL geospatial layers (Apache SIS is a Java geo toolkit, not a WebGL renderer; ECharts geo is 2D). If P2 descopes, no exception ships |
| Frontend stack | Lit 3 + Vite + Monaco (existing) | Lit: BSD-3 (Polymer project — non-ASF, **Exception**, pre-existing); Vite: MIT (non-ASF, **Exception**, pre-existing); Monaco: MIT (**Exception**, pre-existing) | Reuse | Pre-existing shipped stack (`dashboard/package.json`); replacing Lit/Vite for policy purity would rewrite the entire verified dashboard for zero user value. Documented as inherited exceptions, not new choices |

### 5.1 Build-vs-adopt: honest comparison

| Candidate | Foundation / license | Verdict | Why |
|---|---|---|---|
| **Apache Superset (full replacement of dashboard UI)** | ASF TLP | Partial adopt only | Superset gives Contour-class SQL/dataset analysis but **cannot render ontology objects, links, actions, or markings**; making it the primary UI would fork the product model (master-plan P7: one model, three speeds) and duplicate the security plane. Embedding it for SQL boards is the honest boundary |
| **Apache Zeppelin / Redash** | ASF TLP (Zeppelin) / BSD (Redash) | Reject | Notebook/SQL-dashboard class; neither covers object analytics; Superset is strictly stronger and ASF |
| **Vega / Vega-Lite** | BSD-3 (UW) | Reject as dependency | Non-ASF; would be an exception with no compensating benefit over a compiling grammar on the already-shipped ASF renderer (ECharts) |
| **Apache ECharts grammar as the stored spec** | ASF | Reject as *stored* format | Raw ECharts option JSON is renderer-shaped, allows arbitrary JS handlers, and is not analyzable/governable. Compiling PRISM spec → ECharts options keeps the ASF renderer while the stored artifact stays validated and portable |
| **deck.gl / CesiumJS** | BSD-3 / Apache-2.0 (non-ASF vendor) | Conditional (P2 only) | No ASF 3D geospatial renderer exists; exception gated on FR-014 proceeding |

**Exceptions & why no ASF option qualifies:** (1) **Lit/Vite/Monaco** — inherited shipped frontend stack; no ASF SPA framework+build+editor trio qualifies for a Lit-class reactive component system; rewriting is pure churn. (2) **Vega** — not adopted *because* it is non-ASF and redundant with the ASF renderer. (3) **deck.gl** — conditional P2 exception (3D maps); no ASF WebGL geo renderer exists. (4) **DuckDB** (MIT) — pre-existing engine (master-plan stack), not introduced here. All exceptions are scoped to rendering/tooling layers; every data-plane and analysis-plane choice is ASF (Superset, ECharts, Arrow, Trino).

---

## 6. Deliverables & Milestones

Estimates in engineer-weeks (ew). **Basis:** decomposition to ≤2-ew tasks; anchored on master-plan M4.a (object views 12 ew) and M4.b (builder shell 14 ew) which consume PRISM components; PRISM adds the analysis model, grammar, transport, and sharing scope. Alignment: master-plan **M4**.

| Deliverable | Contents | Est. | Depends on | Gate |
|---|---|---|---|---|
| D12.1 Analysis core | Session model, safe SQL compilation, filters/group-by/agg (FR-001/002), formulas + window functions (FR-009/011) | 14 ew | AUGUR RFP-01 (sources), FATES RFP-07 (query lineage) | 1M-row interactive drill; fuzz corpus green |
| D12.2 Superset integration | Embedded Superset for dataset/SQL boards; RBAC/markings bridge; SSO embed (§5) | 12 ew | PYTHIA RFP-09 (policy engine) | Markings conformance suite passes through Superset path; no dataset reachable without clearance |
| D12.3 PRISM grammar | Spec schema + validator + ECharts compiler + golden-image suite (FR-017/018) | 10 ew | D12.4 (bindings) | Injection-payload specs rejected; round-trip gap list published |
| D12.4 Boards v2 + bindings | Widget data-binding layer, board versioning, WS subscriptions (FR-003/004/005) | 12 ew | D12.1 | Bound widgets show real data with honest states; 2 s propagation |
| D12.5 Object workspace | Canvas multi-view + graph mode (FR-006/007), markings at render | 12 ew | AUGUR RFP-01 | 10k-object interactive; disallowed edges unexpandable |
| D12.6 Time-series + pivots | TS analysis (FR-008), server-side pivots (FR-012), metric cards v2 (FR-016) | 10 ew | D12.1 | 5M-row pivot < 10 s; totals cross-checked |
| D12.7 Maps + timelines | 2D maps + air-gap tiles (FR-013), timelines (FR-015), 3D optional (FR-014) | 10 ew (2D) / +6 (3D) | D12.8 (cross-filter) | 50k points interactive; offline tiles verified |
| D12.8 Cross-filtering | Global identifiers + selection bus (FR-022) | 6 ew | D12.4 | Cross-widget propagation < 500 ms; URL state round-trip |
| D12.9 Parameters + sharing + embed | Params/URL state (FR-019), ACL/snapshots/exports (FR-020), signed embeds (FR-021) | 10 ew | D12.4 | Tampered token refused; snapshot immutable; exports carry provenance |
| D12.10 Transport + performance | Arrow Flight/IPC result path + benchmark (FR-002, §4) | 6 ew | existing query layer (`apps/sql`, `apps/core/lib/trino.py`) | ≥ 5× vs JSON baseline recorded in CI |
| D12.11 Hardening + a11y + migration | WCAG gate, §4 targets, dashboard_builder API migration (`apps/dashboard_builder/api.py` 11 endpoints → boards API) | 6 ew | all | axe-core zero critical; old endpoints deprecated with mapping |
| **Total** | | **≈ 108 ew (102 without 3D maps)** | | |

---

## 7. Acceptance Test Plan (ISO/IEC 29119-flavored)

**Levels & techniques:** unit (spec validator, formula/window compilation, pivot SQL generation); integration (bindings ↔ query layer ↔ transport); system (analysis sessions, boards, workspace, cross-filter bus); security (markings matrix at every channel — API, render, export, embed, WS payload); performance (table-scale benchmarks); accessibility (axe-core + keyboard walkthroughs); visual regression (golden images per mark type). Traceability ids `PRI-AT-<FR#>-<n>`, matrix CI-enforced (doc-truth gate).

**Representative acceptance scenarios:**
1. *Point-and-click reproducibility (FR-001/002):* interactive filter→group→agg session regenerates identical results from its saved spec on a second day; SQL shown is parameterized; injection fuzz passes.
2. *Honest binding states (FR-004):* bound widget with live source shows data; failed query shows the error + source; unbound widget shows the empty state — never fabricated values (regression on the 2026-12-08 cleanup invariant).
3. *Object workspace markings (FR-006):* masked property is masked in table, detail, graph tooltip, and export; cross-filter payload omits masked fields; negative suite ≥ 25 cases.
4. *Graph permission boundary (FR-007):* expansion across a disallowed link type returns neither edges nor counts.
5. *Window + formula correctness (FR-009/011):* rolling average with nulls matches reference implementation; formula errors surface position; generated SQL passes guard.
6. *Pivot oracle (FR-012):* pivot totals == independent SQL aggregation on a 5M-row fixture (exact to the cent).
7. *Cross-filter (FR-022):* map brush → table/timeline/metric updates < 500 ms; URL share reproduces selection for another authorized user; unauthorized user sees refusal, not data.
8. *Embed security (FR-021):* expired/tampered token → refusal + audit; embedded widget leaks nothing the host context couldn't fetch directly.
9. *Transport benchmark (D12.10):* 100k-row result over Arrow ≥ 5× JSON baseline in CI-run benchmark, recorded as a stored artifact.
10. *Accessibility (§4):* full board authoring + viewing flows keyboard-only; axe-core clean; color-blind-safe palette check on categorical charts.

**Traceability sample (full matrix shipped with the test plan; CI-enforced):**

| Test id | FR | Level | Technique | Oracle |
|---|---|---|---|---|
| PRI-AT-001-1..3 | FR-001 | System | Spec round-trip + reproducibility | Byte-identical results on re-run |
| PRI-AT-002-1..5 | FR-002 | Security | SQL injection fuzz corpus | All values parameterized |
| PRI-AT-006-1..4 | FR-006 | Security | Markings at render (all channels) | ≥ 25 negative cases all masked |
| PRI-AT-009-1..3 | FR-009 | Unit | Formula null/error semantics | Matches reference implementation |
| PRI-AT-011-1..3 | FR-011 | Unit | Window frame boundaries (holes, ties) | Documented null policy honored |
| PRI-AT-012-1..2 | FR-012 | Integration | Pivot totals vs. independent SQL | Exact to the cent (5M rows) |
| PRI-AT-017-1..5 | FR-017 | Unit + visual | Validator rejection + golden images | Injection payloads rejected; images stable |
| PRI-AT-021-1..3 | FR-021 | Security | Tampered/expired embed tokens | Refusal + audit |
| PRI-AT-022-1..3 | FR-022 | System | Cross-filter latency + URL state | < 500 ms; share reproduces view |
| PRI-AT-A11Y-1..4 | §4 Accessibility | System | axe-core + keyboard walkthrough | Zero critical/serious violations |
| PRI-AT-PERF-1..4 | §4 Performance | Performance | Table-scale + transport benchmarks | Targets measured, artifact stored |

**Exit criteria:** 100% P0 FRs passing; ≥ 85% coverage on spec compiler + query builder; performance targets measured on reference hardware; zero critical/serious a11y violations; markings leak suite fully negative; trace matrix complete.

---

## 8. Out of Scope (explicit)

- SQL engine/query optimization work beyond safe compilation and pushdown (Trino/DuckDB ownership sits below PRISM).
- Ontology schema authoring UI (AUGUR RFP-01 / master-plan M4.b builder scope).
- Alerting, scheduled report delivery, and notification routing (existing `apps/notifications` surfaces only).
- Real-time streaming analytics (streaming app exists separately; PRISM v1 is query/refresh-based with WS propagation).
- Mobile-native apps; pixel-identical Workshop/Quiver clones (function parity is the bar, not surface cloning).
- NL authoring of analyses (DELPHI RFP-11 consumes PRISM specs; the parser lives there).
- Fine-grained print/reporting layout engines (exports cover current needs).

---

## 9. Appendix

### 9.1 Interfaces (owned)

- REST: `/prism/analyses` (sessions, specs, run/preview), `/prism/boards` (+versions, publish), `/prism/widgets` (bindings), `/prism/specs/validate`, `/prism/embed` (token issue + resolve), `/prism/export` (PNG/PDF/CSV/spec).
- WS: `/ws/boards/{id}` (layout + data diff subscriptions; extends today's `/ws/dashboards`).
- Contracts (versioned): PRISM spec JSON schema; Widget binding schema (extends `Widget.config` `apps/dashboard_builder/models.py:130`); global identifier type (`{objectType}:{objectId}` canonical); selection-event bus schema.
- Consumes: AUGUR object/link queries + markings; `apps/sql` saved queries (`SavedQuery` `apps/sql/models.py:10`); `apps/analysis` KPI templates (16 registered, `kpi_templates.py`) and analyzer outputs; query execution via `apps/core/lib/trino.py`/DuckDB; dataset snapshot refs (MNEMOSYNE RFP-06) for reproducibility; FATES query lineage for provenance stamps; CRUCIBLE eval summaries (RFP-10 FR-013) as widget-able objects.
- Migration: `apps/dashboard_builder` (11 endpoints, `api.py`) → boards API with mapping table; `Dashboard`/`Widget` rows migrate to board v2 (version = 1).

### 9.2 Open questions

1. **Superset deployment shape:** sidecar service in the 28-service compose vs. optional profile? Its metadata DB and upgrade cadence are ops cost (recommendation: optional profile; core boards stay native).
2. **Trino/DuckDB Flight endpoints:** availability in the target deployment matrix is unverified (flagged honestly in §5); decide Flight-native vs. Arrow-IPC-over-HTTP default after a benchmark spike (D12.10 task 0).
3. **Formula language surface:** full expression language (Zester/Excel-class) vs. documented ~20-function subset (recommendation: subset v1, grammar versioned for growth — avoids a mini-PL with its own security surface).
4. **Global identifier stability** across dataset branches (MNEMOSYNE RFP-06 co-branching): ids must survive branch merges — needs an AUGUR/FATES decision.
5. **Snapshot share storage:** embed rendered state (heavy, immutable) vs. spec+data-ref (light, reproducible but data may change) — recommendation: hybrid (spec + pinned snapshot ref where MNEMOSYNE dataset refs exist).
6. **License/attribution compliance:** OSM tile data (ODbL) attribution and tile-cache policy for air-gap bundles — legal review item.

### 9.3 Claims this document does NOT make

- No claim of Superset integration existing today — it is a scoped adoption (D12.2), not present code.
- The brief's "20 components" and "+12 endpoints" figures are not reproducible: `dashboard/src/components/` holds 9 components (27 views, 4 lib modules, 36 `customElement` definitions total), and `apps/dashboard_builder/api.py` exposes 11 route handlers. Verified counts are used throughout.
- Apache ECharts is an ASF **Top-Level Project** (graduated 2021-01-26), not incubating; the brief's "incubating" note is corrected on verified evidence.
- Effort figures (§6) are estimates with stated basis, not measurements.
- Performance targets (§4) are targets to be measured on the reference profile; the Arrow 5× figure is a *gate threshold* chosen conservatively, not a measured result.

### 9.4 Naming map (series consistency)

| Codename | RFP | Role | PRISM touchpoint |
|---|---|---|---|
| AUGUR | RFP-01 | Ontology kernel | Object sets, links, markings at render (FR-006/007) |
| NOMOS | RFP-02 | Governed actions | Action buttons/forms embedded in boards (via governed path) |
| CHRONOS | RFP-03 | Run lifecycle | Ingest/transform jobs feeding analyses |
| MNEMOSYNE | RFP-06 | Versioning / co-branching | Pinned snapshot refs, reproducibility (§9.2-4/5) |
| FATES | RFP-07 | Lineage | Query provenance stamps on exports |
| AEGIS | RFP-08 | Policy / markings | Masking enforced at query + render + export |
| PYTHIA | RFP-09 | Agent platform | Policy engine bridge for Superset path (D12.2) |
| CRUCIBLE | RFP-10 | Evals & assurance | Eval summaries as widget sources (FR-004 bindings) |
| DELPHI | RFP-11 | NL operator | Authoring analyses/boards by instruction (FR-017 there) |

### 9.5 Glossary

- **Analysis session** — persisted point-and-click state (source + filters + derived fields + pivots) reproducible from its spec (FR-001).
- **PRISM spec** — versioned, injection-safe declarative viz JSON compiled 1:1 to ECharts options (FR-017).
- **Binding** — typed widget data source + render spec (FR-004).
- **Board** — versioned collection of widgets with layout, ACL, and lifecycle (FR-003).
- **Global identifier** — canonical `{objectType}:{objectId}` key propagating selection across widgets (FR-022).
- **Cross-filter** — selection-driven filter propagation on the shared bus, per-link opt-in (FR-022).
- **Honest state** — loading / empty / error / stale rendering that never fabricates data (§4 Usability; invariant from the 2026-12-08 cleanup).
- **Snapshot share** — immutable captured board state behind a share link (FR-020).

*End of VOYANT-RFP-12-PRISM-V5. Related: RFP-01 AUGUR, RFP-02 NOMOS, RFP-03 CHRONOS, RFP-06 MNEMOSYNE, RFP-07 FATES, RFP-08 AEGIS, RFP-09 PYTHIA, RFP-10 CRUCIBLE, RFP-11 DELPHI.*
