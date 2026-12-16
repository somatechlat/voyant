# Palantir Benchmark Research — Grounding Notes: Ontology Applications Surface

**Status:** research notes (verified from palantir.com/docs/foundry, fetched 2026-12-15).
Feeds `docs/design/08-PALANTIR-BENCHMARK.md`. Honesty markers: everything below is
verified from fetched pages unless marked `[inferred]`.

Sources: `palantir.com/docs/foundry/object-explorer/overview/`,
`palantir.com/docs/foundry/object-explorer/getting-started/`,
`palantir.com/docs/foundry/object-views/overview/`,
plus the complete Ontology-building docs IA (sidebar enumeration, all URLs under
`palantir.com/docs/foundry/`).

## 1. Object Explorer — verified screen anatomy (home page)

| Region | Verified content | WHY |
|---|---|---|
| (A) Global search bar | Searches all objects realm: individual objects, object types, saved explorations, modules. Type-ahead for object/property types (3); "Search for…" full results (2); search syntax supported; >250 discoverable types → keyword search capped at first 250 | One entry point over the whole ontology for non-technical users |
| (B) Search with object type groupings | Preconfigured groups in left tab; custom groups configurable under "Object types"; group selection narrows search scope | Ontologies grow huge; scoping search to a domain is how users find anything |
| (C) Side navigation | Group navigation + **Favorites** group at top + "All object types" at bottom | Recurrence: users live in a handful of types |
| (D) Group exploration **graph** | Graph of links inside a group + links to other groups; remove groups (2); change graph layout (3); click link symbol `<->` to show link types (4); select object → menu (5) to preview type or start exploration | Structural discovery before query — see how types connect |
| (E) Object type preview | Quick view (no navigation): description, properties, linked object types; **Start Exploration** (2) | Cheap preview before committing to a query flow |
| (F) Favorites | Star icon on type card (1) | Persistence of personal scope |
| (G) Explorations & Lists | Saved explorations + lists at top of Home, also under **Artifacts** tab | Resumable work — explorations re-run live against latest data |

Exploration surface (from overview page, verified feature list):
- Queries: keyword → comprehensive property filters, point-and-click.
- Results as exploration view (charts/maps), table of results, or single object (Object View).
- **Compare** object sets; **bulk Actions** (write-back) on object set; open object set in compatible apps (e.g. Quiver); **export**; **save Explorations** (revisit → latest results).
- Exploration view = preset + configurable visualizations (charts, maps) with drill-down into subsets.
- "Requires minimal configuration, geared towards less technical users."
- Documented sub-pages (feature inventory): search syntax, text search semantics, **Analyze using SQL**, filter results, explore with charts, view results, **pivot to explore linked objects**, compare object sets, save explorations, save lists, apply Actions, generate Object Explorer URLs (deep-linking), configure Object Explorer (admin).

## 2. Object Views — verified model

- Object Views = reusable representations of object data; central hub: property data, object links, related applications.
- Two kinds: **Standard Object Views** (out-of-the-box, auto-reflect object-type config, zero config, always available) and **Configured Object Views** (built with Workshop; becomes default, users can switch back).
- Two **form factors**: **Full Object Views** (comprehensive, in-depth) and **Panel Object Views** (embedded in other applications; only critical data for a workflow — verified patient example: panel = demographics + vitals only).
- Verified sub-surfaces: manage configured view **versions**, branching object views, legacy tabs/app-sidebar/profiles config, widgets (Properties and Links, Visualization, Filtering, Layout, Apps and Files), generate Object View URLs, **comment on objects**, Marketplace packaging.

## 3. Complete Palantir Ontology-building IA (from docs sidebar — the feature map to benchmark)

- **Define:** Ontologies (branching + **Review ontology proposals** + indexing on a branch; shared ontologies; migration; volume/compute usage) · Object/link types (properties: value/conditional formatting, edit-only, required, mandatory control, reducers, derived; structs; shared properties; link types; **value types** w/ versions+permissions+constraints; metadata: **type classes, render hints, statuses, visibility**; type groups) · **Action types** (parameters: defaults, dropdown filters, overrides; submission criteria; actions on interfaces/structs; **function-backed actions** + batched execution; side effects: notifications, webhooks, trigger schedule build; sections; media/attachments uploads; **inline edits**; permissions; read/write authorizations; consistency & conflict debugging; monitoring; **Undo or revert Actions**; branching action types; action metrics; **action log**) · Functions (VS Code surface, versioning, monitoring, permissions, aliases, unit testing w/ stubs; **Ontology edits**, staged writes, streaming functions, models-in-functions, functions on objects) · Interfaces (polymorphic types; interface link types; action constraints) · Ontology design docs (best practices, anti-patterns, validation).
- **Search:** semantic search (document processing, multimodal/embedding models, **ontology augmented generation**) · search syntax · derived properties reference.
- **Scenarios:** temporary scenarios, persisted scenario metadata as objects, merge scenarios, OSDK scenarios.
- **Applications:** Object Explorer (above) · Object Monitors `[Sunset]` (monitors/inputs/conditions/evaluation/activity/notifications/actions) · Object Views (above) · Ontology Manager (save changes, **review and restore changes**, export/edit/import, cleanup, usage) · **Vertex** (graph explore + "Search Around" V1/V2, display options, save/share/collaborate, graph templates, embed in Workshop, read-only mode, media layers + image annotations, diagrams; events/time series: configure events, related events/series, time selection, thresholds, timeline; scenarios; Control Panel settings) · **Machinery** (draw a graph, process mining, analyze & monitor a process) · **Foundry Rules** (rule logic, workflow config/deploy, custom property, permitted/default output values) · **Map** (layers, selection, annotations, shapes, histogram filtering, Actions; time: timeline/events/series; visualize ontology data: points/lines/polygons/choropleths/clusters/tracks, rendering functions, function-based styling, loading methods; Map Layer Editor; templates + Workshop widget) · **Vulcan** (tools, schema reference, Workshop embed) · **Dynamic Scheduling** (Gantt Chart widget, puck styling, suggestion/search functions, validation rules, inline metrics, row-level + layer-level interactions incl. drag-to-create/drag-drop; Program Scheduling widget; Calendar widget).
- **Architecture:** Object permissioning (ontology permissions, restricted-view-backed object types, MDOs, object security policies) · Indexing (funnel batch/streaming, direct datasources, data restrictions) · Object edits & materializations (how edits applied, user edit history, **permission checks for Actions**, schema migrations) · Object Storage v2 vs v1.

## 4. Implications for the Voyant clone (working notes for the benchmark)

1. The Object Explorer home (A–G) is the canonical "discover before query" pattern — Voyant's expedition/ontology screens should clone the region model, not the pixels.
2. "Standard vs configured Object Views, full vs panel" is the exact shape for Voyant M3.b object views: **auto-render (render hints!) + Workshop-built configured views**, two form factors.
3. Action types are the write-back spine: parameter config → submission criteria → function-backed execution → side effects → **undo/revert + action log**. Voyant already has receipts+undo — the benchmark maps 1:1 and Voyant must document parameter/submission-criteria surfaces.
4. Deep-linking is a first-class documented feature (generate Object Explorer/Object View URLs) — every Voyant screen spec needs a URL contract.
5. Vendored apps to benchmark beyond Workshop: Vertex (graph app), Map, Machinery, Foundry Rules, Dynamic Scheduling, Vulcan — each has a widget embedding story into Workshop.
