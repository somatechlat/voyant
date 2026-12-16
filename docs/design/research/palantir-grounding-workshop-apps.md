# Palantir Benchmark Research — App-Building & Visualization (Workshop / Slate / Quiver / Dashboards)

**Status:** research notes (verified from palantir.com/docs/foundry, fetched 2026-12-15).
Feeds `docs/design/08-PALANTIR-BENCHMARK.md`. Config properties quoted verbatim where verified;
"⚠" = config page not fetched, purpose from official catalog description only.

## A. Workshop editor screens & module surfaces

| Screen | Purpose | Layout / controls | Config fields | WHY | Source |
|---|---|---|---|---|---|
| Module editor | Low-code Ontology apps | Left **Layout** sidebar; center canvas (edit/view); right widget config; **+ Add widget**, **Set layout**, widget selector modal; copy/paste widgets (→ Unused widgets) | Per-widget **Widget setup** (input/output variables) + **Display** (Auto(max)/Absolute/Flex) + **View JSON for current widget** | Decouple widgets via variables → swappable UI | workshop/concepts-widgets/ |
| Module Header | Persistent toolbar | Horizontal (top) or vertical (left); **+** add tabs/button groups; favorite toggle | Title (sets browser tab name); title color; logo (icon+color or image, height, position); background color; orientation; height; vertical width; collapsible + collapsed-default + collapsed image | Module-wide nav/branding | concepts-layouts/ |
| Pages | Multi-screen apps | Page = canvas + sections; only header persists; **+ New page** with layout template picker (hover preview) | Page name; template | Multi-step workflows; nav via Button Group/Tabs events | concepts-layouts/ |
| Sections & layouts | Subdivide page | Layouts: **Columns** + more; Add widget / Set layout on hover; duplicate/cut/paste | Section layout type; nested layouts | Responsive grids | concepts-layouts/ |
| Variables system | Widget plumbing | — | Verified types: object set filter variables, struct variables, SQL query variables, variable-backed layouts, variable folders, time series properties, module interface, recompute behavior, transformations | Widgets share data via variables, not references | concepts-variables/ |
| Versions dialog | Publish/version | Publish this version; View this version; Revert to this version; Duplicate File | **Auto-publish when saving** toggle; **Prompt version description** toggle; per-version timestamp/editor/description | Dev on live apps without exposing WIP | workshop/versions/ |
| Changelog panel | Review changes | Range or single version diff | Additions/deletions/changes/moves; JSON diffs; visual hierarchy; branching + rebase with conflict UI | Safe iteration | workshop/changelog/ |
| Permissions | Govern access | **Check access** panel | Roles: Viewer (open) / Editor (edit); Org + Marking requirements | App authoring rights ≠ data rights (row/column security applies at read time only) | concepts-permissions/ |
| Settings surfaces | App behavior | — | auto-refresh (+ Auto-refresh toggle widget), performance/compute profiling, usage metrics, widget display optimization, routing, state saving, translations, used colors, typography, kiosk mode, redact mode | Ops-ready apps | workshop/ (settings nav) |
| Cross-app interactivity | Link apps | — | App pairing (bidirectional), drag-and-drop, commands | No app is an island | workshop/commands/ |

## B. Workshop widget catalog (complete per official catalog)

Uniform config anatomy: Widget setup + Display + JSON editor (not re-listed per row).

**Core display**
| Widget | Config (verified) | WHY |
|---|---|---|
| Button Group | Per-button action config ⚠ (actions, Workshop events, URLs, exports) | One toolbar for write/export triggers |
| Metric Card | Label; Metrics (Add/Duplicate/reorder); layout **Card/Tag/List** + Direction + Template stacked/side-by-side; size **Compact/Regular/Large**; conditional visibility; per-metric Label/Description/Value type String/Number/Value (variable-backed); conditional formatting; sparklines (Card only) | KPIs with alert styling |
| Object List | ⚠ | Visual browse |
| Object Table | **Object set**; **Columns** (linked objects, parameterized URL links, time series, function-backed derived columns; view-mode **Configure columns**); unsupported-prop lazy-load ("…" + warning); **Enable inline editing** (cell-level writeback); **Default sort(s)** (visible/hidden props); variable-backed visibility/order (string array of API names); **Hide column configuration**; right-click: **export to CSV** (≤10k), **export to Excel** (≤200k), custom export column names, **Customize right-click menu** (custom row actions); outputs: Active object, selected objects | Workhorse grid + cell writeback |
| Object View | ⚠ (reuses Object Explorer object view) | Canonical object detail |
| Pivot Table | **Base object set** (one type); **Row grouping(s)** (Add, Column width, Time interval date/week/month, Show totals, Sort; max 7); **Column grouping** (1 max: property / time interval / totals / sort); **Aggregations** (placement columns/rows, title, avg/max/min/sum/count/cardinality); cell/row/column selection → downstream filtering; function-backed variant | OLAP rollups without SQL |

**Filtering & selection** (output an *object set filter variable*): Checkbox ⚠ · Date input (range) ⚠ · Date and Time Picker ⚠ · Exploration Filter Pills ⚠ · Exploration Search Bar (property types + linked object types) ⚠ · **Filter List** (**Object Set** input; property types, keyword search, linked-object presence; **Allow Users to Add and Remove Filters**; **Filter Output** auto-created) · Object Dropdown ⚠ · Objects selector ⚠ · Prominent Terms [Beta] ⚠ · String selector ⚠ · User Select ⚠.

**Events, actions, edits**
| Widget | Config (verified) | WHY |
|---|---|---|
| Inline Action (Form/Table) | **Select an Action** (multiple → selection menu); **Select default layout** Action Table vs Action Form; **End-user features** (layout switching, row management, file uploads; batch call limits + non-conflicting edits for table); **Pre-fill with variable** (map object set to object-reference param); **Define parameter defaults**; **Set custom Action title**; **Inline Action form state if invalid** = `disabled`/`hidden`; **Hide header**; **Apply to Scenario**; **On successful action submit** (Workshop event); **Output object set**. Forms: defaults, constraints, live validation + custom error messages. Table: keyboard nav, CSV upload | The write-back engine |
| Action Log Timeline | ⚠ | Audit trail in-app |
| Comments | ⚠ | Discuss in context |
| Edits History | ⚠ (needs edit-history tracking on object type) | Change accountability |
| Numeric/Text Input ⚠ · Stepper ⚠ · Tabs ⚠ · Auto-refresh toggle | — | Param capture, guided processes, nav, live-data control |

**Text display**: Data Freshness (**Last Updated** per object type/datasource index time) · Header text · Linked Compass Resources · Links · Markdown (object references) · Object Set Title · Property list · Resource List. WHY: context, provenance, freshness transparency.

**Visual display**: XY Chart (**Layer**-based: Title; Data input = object set / **Function aggregation** (2D/3D) / **Time series set** (line only); Layer type Bar/Line/Scatter; Area options Line/Area/Stacked; Labels; X axis property; single/multiple series; **Series aggregation** Count/Avg/Min/Max/Sum/Approx Unique; **Segment by**; **Null display** Gap/Ignored/Zeroes; Display override; Segment overrides; selection → downstream filtering) · Free-form Analysis ⚠ · Gantt Chart ⚠ · Map (+ Legacy) ⚠ · Pie Chart ⚠ · Status tracker ⚠ · Time Series Analysis ⚠ · Timeline ⚠ · Vega Chart (Vega/Vega-Lite spec) ⚠ · Waterfall ⚠.

**AIP**: AIP Generated Content (Logic fn output / streamed LLM) · AIP Chatbot · AIP Analyst. **Observability**: Observability Chart (execution counts, latency, compute).

**Media**: Audio & Transcription · Audio Recorder · Image Annotation (rectangles) · Image display · Media Preview (URL/RID/Base64 incl. function visualizations) · Media uploader [Legacy] · PDF Viewer (keyword search) · Spreadsheet Display · Video Display.

**Advanced/custom**: Embedded Module · Custom widget (published widget sets — recommended extension path) · Iframe (Slate/Dev Console app or URL; **bidirectional** variable+event exchange). Also embeddable: Quiver dashboards, Notepad docs, Vertex graphs.

**Mobile**: Current Location Manager · Mobile Navigation Bar · QR Code Reader. **Scenarios [Legacy]**: Scenario Manager/Selector/Summary.

## C. Slate [Legacy] (Palantir points to Workshop/OSDK/Pilot)

| Surface | Features | Source |
|---|---|---|
| App builder | Drag-and-drop operational apps/dashboards/landing pages; HTML+CSS+JS on Ontology data; Pages panel + widget canvas; app types, versioning, merge changes, import/export/duplicate | slate/overview/ |
| Pages | Isolated scope per page; `onNavigate[page]` event, `navigateTo[page]` action; URL deep links; shared variables; **user storage** per-user prefs persist across loads | applications-pages/ |
| Data config | Queries, object sets, object context, OSDK/PSDK, Functions, Actions write-back (Phonograph), public-app data upload | read-write-overview/ |
| Logic | Slate functions, variables, Handlebars templates; events & actions index; row/column schema conversion | logic-overview/ |
| Theming | Custom styles per widget, **global stylesheets**, complex layouts | style-overview/ |
| Widget categories | **Control** (Button, Checkbox, Dropdown, Input box, Multiselect, Radio, Segmented, Slider, Textarea, Toggle — typed props incl. cssClasses, disabled templated booleans, values/displayValues, tooltips), Chart, Container, Platform, Text, Time, Visualization, Advanced | widgets-control/ |

## D. Quiver (notebooks/point-and-click analysis)

| Surface | Features | Source |
|---|---|---|
| Analysis editor | Two modes: **canvas** (display/organize/resize cards; multiple canvases) and **graph** (nodes/links left-to-right, color groups, hide/filter); card editor panel; Save top-right | core-concepts/ |
| Cards | 0+ inputs → typed outputs (object set, time series, categorical chart, number…), chainable. Table cards verified: Foundry dataset [Beta], Object set dataset, List, Pivot table, Table, Transform table, Pivot transform table, Transform table row selector, Manual entry transform table, Ontology SQL; formula language (numeric/string output) | cards-index-tables/ |
| State/collab | Unsaved work auto-saved in `state` URL variable (shareable); version history + revert; concurrent editors work independently but saves overwrite | core-concepts/ |
| Dashboard | Read-only interactive view of analysis; parameters exposed; embed in Workshop/Object Views/Notepad/Carbon; write-back via Actions | overview/ |
| WHY | Ontology links = joins; time-series library; parameterized analyses; capture analytical decisions via Action write-back | — |

## E. Analytical/dashboards surfaces

| Surface | Features | WHY |
|---|---|---|
| Contour dashboards | **Chart-to-chart filtering** (cross-filtering), inline parameter references, fullscreen presentation, PDF export | Interactive analytic storytelling |
| Quiver dashboards | Standalone or embedded | Push analysis into ops apps |
| Code Workspaces dashboards | Dash, Streamlit, Shiny with Foundry VC/branching/governance | Escape hatch |
| Notepad | Contour boards + Quiver cards; export-focused static reporting | Reporting workflows |

## Top 10 must-clone
1. Variable-mediated widget wiring (filter var → table) — modular swappable UI core.
2. Inline Action Form/Table (defaults, constraints, live validation, disabled/hidden invalid states, CSV bulk) — governed write-back.
3. Object Table (derived/function columns, inline editing, custom right-click actions, CSV/Excel export).
4. Object set filter variables + Filter List (histograms, type-ahead, linked-object presence).
5. Publishing/versioning (publish vs save, history, revert, changelog diffs, branch/rebase conflicts).
6. XY Chart layered config (object set / function aggregation / time series; segment-by; null handling).
7. Pivot Table (row+column groupings, time bucketing, totals) + cross-filtering.
8. Layout system: header/pages/sections/templates — multi-screen no-code apps.
9. Metric Card (Card/Tag/List, conditional visibility/formatting, sparklines).
10. Embedding ecosystem: Quiver embeds + bidirectional Iframe + custom widget sets.

## Gaps / uncertainties
- Widget config verified verbatim only for: Object Table, Inline Action, XY Chart, Metric Card, Pivot Table, Filter List, Slate control widgets. All others ⚠ (catalog descriptions).
- Widget empty/loading/error states barely documented (verified: unconfigured prompts, version-view banner, disabled/hidden invalid forms, lazy-load warnings).
- Section layout option list truncated ("Columns" confirmed only).
- Quiver non-table card families not enumerated. Slate category contents beyond Control not enumerated.
- Export caps (CSV 10k / Excel 200k) and pivot max 7 row groupings are the only verified limits.
