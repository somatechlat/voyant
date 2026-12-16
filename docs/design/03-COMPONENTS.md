# VOYANT-DESIGN-03 — Component Library Specification ("Volcán")

**Compliance:** ISO/IEC/IEEE 29148:2018 · ISO/IEC 25010:2023 · WCAG 2.2 AA
**Status:** Normative component contracts for the Voyant Agentic Operations Console. 38 components: 9 `live` (verified in `dashboard/src/components/*.ts`, read 2026-12-15) + 29 `spec-only` (forward, required by `screens/00…15`). Parent docs: `01-COLOR.md` (color law), `02-UIUX-SPEC.md` (ID scheme), `tokens/voyant-tokens.json` (SSOT). Registry IDs `C-NN` are append-only. Every `live` claim reflects shipped code as read; every `spec-only` contract traces to *planned* tests only (`06-TRACEABILITY.md`).

---

## 1. Naming & `data-testid` contract (N-13)

1. **Custom elements:** `voyant-<kebab-name>` (e.g. `voyant-data-table`). Legacy exception: the shipped sidebar keeps `<saas-sidebar>` until the rename lands; registry name `sidebar`, tag and rename alias both resolve to **C-01**.
2. **Registry IDs:** `C-01…C-38`, append-only (never reused), stable across renames — trace rows in `06` cite the ID, not the tag (mirrors `02 §2` discipline).
3. **`data-testid` convention — `voyant-<component>-<part>`** (lowercase kebab, single hyphens). The root carries no suffix (`voyant-<component>`).
4. **Regions:** `-header`, `-actions`, `-body`, `-footer`, `-toolbar`, `-backdrop`.
5. **Repeated items:** `voyant-<component>-<item>-<stable-key>`, preferring the server id (`voyant-receipt-row-rcp_8f2a`); 0-based index only when no id exists.
6. **State slots render in every state** (even when empty): `-empty`, `-loading`, `-error`, `-denied`, `-degraded` — Playwright waits on slots, never on visible text.
7. **Actions name the verb:** `voyant-command-palette-input`, `voyant-kill-switch-confirm-submit`.
8. **Contract stability:** testids are public API — additions are minor, renames are breaking and require a `06-TRACEABILITY.md` update in the same commit. Never assert on classes, DOM depth, or visible copy (i18n-safe, `07-CONTENT-I18N.md`).

## 2. Token compliance & theming

1. **Token rule (gate):** any raw hex outside `voyant-tokens.json` is a gate violation (`scripts/verification/check_design_tokens.py`). Components reference tokens **by name** only.
2. **Theming:** components consume **only** `theme.light.*` / `theme.dark.*` semantic names, resolved by generated `dashboard/src/styles/generated/tokens.css` under `data-theme="dark"` on `<html>`. `color.*` ramps appear only inside theme mappings, the `viz.*` categorical ramp, and the badge pairing below. Never hand-edit generated artifacts.
3. **Badge pairing exception (01-COLOR §4 rule 2):** status text uses the 700-step on the 50-wash (e.g. `color.latón.700` on `theme.light.warning-bg`) in light, 300-step on the dark card in dark — never the 500-step on a wash.
4. **Legacy supersession:** `globals.css` `--saas-*` custom properties and the shipped components' inline hard-coded palette styling are **legacy**; each block below names its token target. Until migrated, the SSOT gate exempts shipped component files (documented debt removed by the token migration).
5. **Motion & focus:** transitions use `motion.duration.*` + `motion.easing.*`; `prefers-reduced-motion` collapses to `motion.duration.reduced`. Focus rings: `border.width.focus-ring` in `theme.*.border-focus` with 2px offset (WCAG 2.4.7).

---

## 3. Live components (verified code behavior)

### C-01 `saas-sidebar` — live
- **Purpose:** Fixed left navigation: 25 hard-coded routes (Dashboard → Alert Rules) with inline SVG icons, `pushState` navigation (dispatches `popstate`), logout clears the stored token and redirects to login.
- **Anatomy:** header (logo mark + name + `version · env` line) · body (scrollable nav list) · footer (Logout). Active match = exact path, else prefix match except the root item; props `currentPath`, `version`, `env`.
- **Variants:** active item (brand fill) vs default; collapse target `layout.sidebar-collapsed` (spec).
- **States:** default · hover (item wash + text darkens) · focus (global ring) · disabled (none in code) · loading (none — static list) · empty (none) · error (none) · selected (active item) · denied (none in code; spec: items for unpermitted routes are **hidden**, never disabled) · degraded (none).
- **Tokens (target):** `theme.light.surface-sidebar`, `theme.light.border`, `theme.light.brand`, `theme.light.brand-wash`, `theme.light.text-secondary`, `layout.sidebar-width`, `layout.sidebar-collapsed`, `spacing.2`–`spacing.4`, `radius.md`, `motion.duration.fast`.
- **A11y:** `<aside>` + `<nav>`; each item is a `<button>` in logical DOM order; contract adds `aria-current="page"` on the active item and accessible names on icon buttons.
- **Content:** 1–3 word route labels, sentence case; version line is metadata only.
- **Do:** keep route labels identical to the route table. · **Don't:** permission-disable items — hide them (no affordance leakage).
- **`data-testid`:** `voyant-sidebar`, `voyant-sidebar-nav`, `voyant-sidebar-nav-item-<path-slug>`, `voyant-sidebar-logout`.
- **Evidence:** `dashboard/src/components/saas-sidebar.ts` · **Screens:** 00 (Regions A/B), 03, 09, 10, 11 (shell notes).

### C-02 `voyant-graph-view` — live
- **Purpose:** Interactive ontology graph: physics simulation (repulsion/attraction/gravity/damping, rAF-driven), pan/zoom, node drag, shift-click multi-select, shift-lasso, edge creation by port drag, lazy neighbor expansion, search dimming, minimap, PNG/SVG export (modules `-types`/`-sim`/`-interact` + main).
- **Anatomy:** controls bar (search, Force/Tree toggle, zoom ±, % readout, Fit, PNG, SVG) · edge layer (bezier paths + labels + arrowheads) · node layer · minimap with viewport rect · legend · status line (`N nodes · M edges · <mode> layout`) · empty state. Events: `node-click`, `node-expand`, `node-expanded`, `edge-create`, `selection-change`.
- **Variants:** `layoutMode` force | hierarchical; node color from type/label map (fallback then default); radius clamped by `size`; selected ring; expanded dot; input/output ports; props `nodes`, `edges`, `apiUrl`.
- **States:** default · hover (node scales up) · focus (**gap:** mouse-only; keyboard node traversal required) · disabled (n/a) · loading (physics settles live) · empty ("No data to visualize") · error (neighbor fetch fails silently — `-error` slot required) · selected (ring + z-lift + "N nodes selected" chip) · denied (n/a) · degraded (expansion API unreachable → graph stays usable).
- **Tokens (target):** `theme.light.surface-page`, `theme.light.border`, `theme.light.brand` (selection/viewport), `viz.1`–`viz.12` for node types (replaces the internal color map), `typography.family.body`, `shadow.sm`, `radius.md`, `motion.duration.fast`.
- **A11y:** contract: `role="application"` on the canvas with a text alternative listing nodes/edges; every node focusable (`Tab`/arrows), `Enter` selects, `Shift+←/→` extends selection; events carry semantic payloads for live-region announcements.
- **Content:** node labels ≤2 words; edge labels are relation names; export filenames fixed.
- **Do:** pair node color with labels + legend (WCAG 1.4.1). · **Don't:** encode selection by color alone — ring + chip + announcement carry it.
- **`data-testid`:** `voyant-graph-view`, `-controls`, `-search`, `-layout-toggle`, `-zoom-in`, `-zoom-out`, `-fit`, `-export-png`, `-export-svg`, `-node-<id>`, `-edge-<id>`, `-minimap`, `-legend`, `-empty`.
- **Evidence:** `voyant-graph-view.ts` + `-interact` + `-sim` + `-types` · **Screens:** 04 (graph mode), 09 (lineage consumption).

### C-03 `voyant-browser-canvas` — live
- **Purpose:** Remote-browser scraping canvas over `WS /ws/scraper/`: streams base64 screenshots onto a DPR-aware `<canvas>`, hit-tests page elements in Select mode, forwards navigate/click/scroll/extract to the browser session.
- **Anatomy:** URL bar (Back, Scroll up, Scroll down, lock glyph + URL input, Enter = navigate) · mode toggle (Browse / Select) · connection indicator (● Connected / ○ Disconnected) · viewport canvas · hover tooltip (tag + selector + text excerpt) · loading overlay · empty state (URL prompt + two bundled sample-target buttons). Methods: `navigateTo(url)`, `scroll(up|down)`, `goBack()`, `extract(selectors)`.
- **Variants:** `mode` browse | select; `url` prop bootstraps the session; `detected`/`extractedData` payloads are held for the scraper builder.
- **States:** default · hover (element box + fill, tooltip, cursor change) · focus (URL input; Enter navigates) · disabled (spec: mutating controls disabled when disconnected) · loading ("Loading..." overlay) · empty ("Enter a URL above to load the page") · error (WS error → console + `connected=false`; spec: `-error` slot) · selected (`element-click` event with element payload) · denied (n/a) · degraded (WS drop → Disconnected badge; last screenshot retained + capture time).
- **Tokens (target):** `theme.light.surface-page`, `theme.light.surface-card`, `theme.light.border`, `theme.light.brand` (mode toggle + hover fill), `theme.light.surface-inverse` (tooltip), `radius.md`, `motion.duration.fast`.
- **A11y:** canvas is pointer-driven; contract: an adjacent keyboard-operable element list emits the same `element-click` payload; mode toggle `aria-pressed`; connection state is a `role="status"` live region.
- **Content:** URL hint "Enter URL…"; tooltip shows selector first, text excerpt second.
- **Do:** keep detection/extract payloads out of the DOM. · **Don't:** export screenshots without the scrape receipt.
- **`data-testid`:** `voyant-browser-canvas`, `-urlbar`, `-url-input`, `-nav-back`, `-scroll-up`, `-scroll-down`, `-mode-browse`, `-mode-select`, `-status`, `-viewport`, `-loading`, `-empty`.
- **Evidence:** `voyant-browser-canvas.ts` · **Screens:** 06 (builder canvas, shipped empty copy).

### C-04 `voyant-data-table` — live
- **Purpose:** Sortable, filterable, paginated data table with CSV export and per-column cell formatting.
- **Anatomy:** toolbar (filter input, CSV button, row count) · table (sort headers with ↑/↓, body rows) · footer (Page x of y + prev/next) · empty row ("No data").
- **Variants:** column `format` text | number | date | boolean | badge (caller color map) | json (mono + truncation); `exportable` / `filterable` flags; `height` prop. Verified behavior: case-insensitive substring filter across values; numeric-aware `localeCompare` sort toggling asc/desc (opt-out `sortable: false`); 50-row pages; CSV of the sorted set; null → em dash; row hover highlight.
- **States:** default · hover (row background) · focus (input/buttons) · disabled (prev/next at bounds) · loading (none shipped; spec: skeleton rows, never spinners) · empty ("No data" colspan row) · error (none; spec: `-error` slot) · selected (none; see C-31) · denied (n/a) · degraded (n/a).
- **Tokens (target):** `layout.table-row-height`, `theme.light.surface-card`, `theme.light.border`, `typography.size.micro` + `typography.letterSpacing.micro` (tracked headers), `typography.family.mono` (json), `radius.lg`, `motion.duration.fast`.
- **A11y:** real `<table>` with `<th scope="col">`; sortable headers are buttons with `aria-sort`; filter input labelled; pagination announces page changes (`aria-live="polite"`).
- **Content:** headers ≤3 words; cell text ellipsizes at 300px with full value in the drawer.
- **Do:** keep sort state visible (arrow + `aria-sort`). · **Don't:** use it for >10k rows — use C-31.
- **`data-testid`:** `voyant-data-table`, `-filter`, `-export-csv`, `-row-count`, `-header-<key>`, `-row-<index>`, `-cell-<key>`, `-empty`, `-page-prev`, `-page-next`.
- **Evidence:** `voyant-data-table.ts` · **Screens:** 02, 11 (widget 1 binding).
### C-05 `voyant-pivot-table` — live
- **Purpose:** In-browser pivot table: row/column field grouping, value aggregations, row/column/grand totals, header sorting, CSV export (FR-5.4.1.4).
- **Anatomy:** config line (`Rows · Columns · Values` summary) + Export CSV · multi-level column headers · body (row-key cells, right-aligned value cells, row totals) · footer grand-total row · status line (`N rows × M columns`) · empty ("No data to pivot" / "No data").
- **Variants:** `valueFields[].agg` = sum | avg | count | min | max; single- vs multi-level column headers; row-header sort vs value-cell sort (mutually exclusive; arrow indicators; active header accent-colored). Verified behavior: locale number formatting ≤2 decimals, em dash for nulls, row hover, CSV includes row keys + per-column aggregates + totals.
- **States:** default · hover (row) · focus (sortable headers) · disabled (Export when empty) · loading (none shipped; spec: skeleton matrix) · empty ("No data to pivot") · error (n/a) · selected (none) · denied (n/a — callers intersect with AEGIS visibility before passing data) · degraded (n/a).
- **Tokens (target):** `theme.light.surface-card`, `theme.light.border`, `theme.light.brand` (active sort), `typography.family.mono` (aggregates), `typography.size.caption`, `layout.table-row-height`, `radius.lg`.
- **A11y:** real `<table>`; row/column headers with `rowspan`/`colspan`; sortable headers are buttons with `aria-sort`; footer totals labelled "Grand Total".
- **Content:** aggregates render as `agg(field)`; totals use weight, never color alone.
- **Do:** show the aggregation in every header. · **Don't:** hide the agg behind a tooltip.
- **`data-testid`:** `voyant-pivot-table`, `-config`, `-export-csv`, `-col-header-<key>`, `-row-header-<index>`, `-cell-<rowKey>-<colKey>`, `-total-<key>`, `-grand-total`, `-empty`.
- **Evidence:** `voyant-pivot-table.ts` · **Screens:** 03 (pivot explorer), 11 (widget 3).

### C-06 `voyant-metric-card` — live
- **Purpose:** Single KPI card: label + optional icon, large value, and a trend line with direction glyph.
- **Anatomy:** header (label + icon) · body (value) · footer (trend: glyph + text). Verified behavior: hover swaps the card border to the accent color and restores on leave; trend renders only when provided.
- **Variants:** `trendDirection` up | down | neutral (glyphs ↑ ↓ →, distinct text colors); `color` accent prop (default brand); `icon` optional.
- **States:** default · hover (accent border) · focus (when card is a link — global ring) · disabled (n/a) · loading (none; spec: C-14 skeleton) · empty (blank `value`; spec: `—` + reason) · error (none; spec: `-error` slot) · selected (n/a) · denied (n/a) · degraded (spec: `partial` pill per AC-01-013 — partial metrics never merge into totals).
- **Tokens (target):** `theme.light.surface-card`, `theme.light.border-hover`, `theme.light.brand` (accent), `theme.light.text-primary` (value: `typography.size.h2`, `typography.weight.black`, `typography.letterSpacing.title`), `theme.light.success`/`danger` (trend), `radius.lg`, `shadow.sm`, `motion.duration.fast`.
- **A11y:** trend = glyph + text (never color alone); contract: label/value are a definition pair so screen readers read label then value.
- **Content:** value ≤6 characters where possible; trend text states the window ("+12% vs 7d").
- **Do:** keep one metric per card. · **Don't:** show a trend without its comparison window.
- **`data-testid`:** `voyant-metric-card`, `-label`, `-value`, `-trend`, `-icon`, `-partial`.
- **Evidence:** `voyant-metric-card.ts` · **Screens:** 11 (widget 4), 00 (Region C1), 14 (region S).

### C-07 `voyant-detail-panel` — live
- **Purpose:** Right-side detail drawer: fixed to the right edge, sticky header, slotted body; backdrop click or × closes (`close` event; `open=false` renders nothing).
- **Anatomy:** header (title + subtitle + close button) · body (`<slot>`) · backdrop. Variants: `width` (default `layout.detail-panel-width`); open/closed.
- **Variants:** drawer flavors per screen (object detail, receipt drawer, policy drawer); spec upgrade adds tabs in the body instead of nested drawers.
- **States:** default · hover (close button) · focus (**gap:** no trap/restore in code; contract below) · disabled (n/a) · loading (none; spec: skeleton body) · empty (empty slot) · error (none; spec: reason card) · selected (n/a) · denied (spec: hard reason card + request id, never an empty drawer) · degraded (spec: stale content + banner).
- **Tokens (target):** `theme.light.surface-elevated`, `theme.light.border`, `theme.light.text-primary`/`text-secondary`, `layout.detail-panel-width`, `shadow.lg`, `zIndex.overlay`, `motion.duration.normal`.
- **A11y:** contract: `role="dialog"` + `aria-labelledby` (title); `Esc` closes; focus trapped while open and returned to the invoker on close (WCAG 2.1.2, 2.4.3). Shipped code lacks Esc/trap — tracked with the drawer migration.
- **Content:** title names the object ("Receipt rcp_8f2a"); subtitle carries type + tenant.
- **Do:** one drawer per screen. · **Don't:** nest drawers — use tabs inside the body.
- **`data-testid`:** `voyant-detail-panel`, `-header`, `-title`, `-subtitle`, `-close`, `-body`, `-backdrop`, `-error`, `-denied`.
- **Evidence:** `voyant-detail-panel.ts` · **Screens:** 00 (Region E), 03, 09, 15 (receipt drawer).

### C-08 `voyant-chart` — live
- **Purpose:** ECharts wrapper (lazy-loaded) rendering line | bar | pie | scatter | gauge | area | radar with a click-through event and responsive resize.
- **Anatomy:** container (`height` prop) · tooltip (axis trigger; item trigger for pie) · legend (top-right) · series per type. Verified behavior: lazy `echarts` import; `chart:click` carries `chartType/seriesName/dataIndex/name/value/field`; ResizeObserver resize; dispose on disconnect.
- **Variants:** `type` (7 values; radar falls through to base config + `options`); `data` (`labels`/`datasets`, `items` for pie, `value`/`name` for gauge); `options` merges over generated options.
- **States:** default · hover (emphasis + tooltip) · focus (**gap:** pointer-first; contract: keyboard-reachable data-table alternative) · disabled (n/a) · loading (library init; spec: skeleton) · empty (none; spec: `empty` slot) · error (none; spec: `-error` slot) · selected (click event) · denied (n/a) · degraded (spec: partial series carry a `partial` pill).
- **Tokens (target):** `viz.1`–`viz.12` in order (replaces the internal palette — CVD-safe first three), `theme.light.text-secondary` (axes/labels), `theme.light.border` (grid lines), `typography.family.body`, `radius.md`. Per `01-COLOR §5`: direct labels + legend, no hue-only encoding.
- **A11y:** `role="img"` + summary `aria-label`; `chart:click` payloads reachable without a pointer (table alternative, WCAG 2.1.1).
- **Content:** series names are nouns; gauge names state the unit.
- **Do:** use `viz.*` in order. · **Don't:** assign meaning to hue without label/shape.
- **`data-testid`:** `voyant-chart`, `-container`, `-legend`, `-tooltip`, `-empty`, `-error`, `-data-table-toggle`.
- **Evidence:** `voyant-chart.ts` · **Screens:** 11 (widgets 2/3), 02 (health), 12 (quota visuals).

### C-09 `voyant-monaco-editor` — live
- **Purpose:** Monaco code editor (lazy-loaded) with a branded dark theme, change notification, and a run chord — the SQL/code surface of the console.
- **Anatomy:** loading panel ("Loading editor…") · editor container (gutter, buffer, suggestion widget). Verified behavior: `change` event on every edit (value kept in sync); `Cmd/Ctrl+Enter` emits `run`; minimap off; word wrap on; bracket-pair colorization; smooth caret; JetBrains Mono; ResizeObserver layout; dispose on disconnect.
- **Variants:** `language` (default sql), `readOnly`, `value`/`height`/`placeholder`; custom editor theme with brand accents on keywords, cursor, selection.
- **States:** default · hover (suggestion rows) · focus (caret; gutter line highlight) · disabled (`readOnly`) · loading (placeholder) · empty (`placeholder` text) · error (none; spec: inline error strip bound `aria-describedby`) · selected (rounded, brand-tinted selection) · denied (spec: masked/restricted buffers render read-only with a C-17 badge) · degraded (n/a).
- **Tokens (target):** `typography.family.mono`, `typography.size.body-sm`, `typography.lineHeight.code`, `theme.light.surface-input`/`surface-inverse` per theme, `theme.light.brand` (cursor/selection/keywords), `radius.md`, `border.width.default`.
- **A11y:** Monaco provides keyboard support and ARIA; contract: `run` is also a toolbar button (chord alone fails 2.1.1 for some AT); the editor is labelled by its region heading.
- **Content:** the `placeholder` hint states the dialect ("SELECT …"); run affordance states cost when known.
- **Do:** keep `Cmd/Ctrl+Enter` as *run* everywhere code appears. · **Don't:** auto-execute agent drafts — the human's buffer is the source of truth (`screens/03`).
- **`data-testid`:** `voyant-monaco-editor`, `-container`, `-loading`, `-run`, `-error`.
- **Evidence:** `voyant-monaco-editor.ts` · **Screens:** 03 (SQL), 05 (code/ODL), 04 (code mode).

---

## 4. Forward components (spec-only)
### C-10 `voyant-agent-rail` — spec-only
- **Purpose:** The single global conversational surface (never a separate chat app): plan preview, step progress, evidence citations, HITL decision actions, cost/latency footer, composer — acting on whatever is in view.
- **Anatomy:** header (mission context + collapse) · body (plan steps, tool-call cards, citation chips) · actions (Approve plan, Reject, Amend, Request changes, Freeze ⏸, Open in Mission Control, Show evidence) · footer (cost Σ + latency + composer "Ask, grant, or correct…").
- **Variants:** collapsed 48px strip vs expanded (`layout.detail-panel-width`); per-screen proposal flavors (SQL draft, DAG draft, connector draft, rule proposal).
- **States:** default · hover (action chips) · focus (composer; `⌘⇧A` focuses it) · disabled (decision buttons disabled outside an approval context) · loading (streaming answer skeleton) · empty ("No mission running — ask or open Mission Control") · error (tool-call failure card with the gateway verdict) · selected (active plan step) · denied (decision buttons **absent**, not disabled, when the rail may not decide) · degraded (policy-store outage → fail-closed banner, proposals suspended).
- **Tokens:** `theme.light.surface-elevated`, `theme.light.border-hover`, `theme.light.brand`, `theme.light.brand-wash`, `typography.family.editorial` (agent "voice" quotes), `shadow.glass`, `zIndex.sticky`, `motion.duration.normal`.
- **A11y:** `role="complementary"` + label; transcript is an ordered log with `aria-live="polite"`; every action names its target; `Esc` collapses; focus order canvas → rail → drawer.
- **Content:** proposals must cite tool names + policy refs (uncitable proposals are rejected); agent text never pre-fills human decision fields.
- **Do:** keep decision verbs unreachable from the rail in approvals contexts. · **Don't:** render a tool the gateway would deny (invisible-until-permitted).
- **`data-testid`:** `voyant-agent-rail`, `-header`, `-plan`, `-plan-step-<n>`, `-tool-call-<id>`, `-citation-<n>`, `-actions`, `-composer`, `-footer`, `-empty`, `-denied`.
- **Evidence:** `screens/00` Region D contract · **Screens:** all (00–15).

### C-11 `voyant-command-palette` — spec-only
- **Purpose:** ⌘K overlay for routes, objects, and commands (incl. `Freeze all agents`, `Open Approvals`, `Open Mission Control`) — every primary action ≤2 interactions (U-05).
- **Anatomy:** overlay at `layout.command-palette-width` · input ("Search or command…") · grouped results (Navigate · Objects · Commands) · footer (key hints).
- **Variants:** type-ahead filter (200ms debounce); per-screen deep-link commands (`run suite …`, `compare A B`, `grant …`); destructive commands route through C-34.
- **States:** default · hover (row) · focus (input; `↑/↓` move, `Enter` executes) · disabled (unpermitted commands absent) · loading (result skeleton) · empty ("No matches") · error (n/a) · selected (`aria-activedescendant` row) · denied (never lists unpermitted commands) · degraded (n/a).
- **Tokens:** `theme.light.surface-elevated`, `shadow.glass`, `layout.command-palette-width`, `zIndex.modal`, `typography.size.lead` (input), `motion.duration.normal`, `motion.easing.emphasized`.
- **A11y:** `role="dialog"` + combobox/listbox pattern with `aria-activedescendant`; `Esc` closes restoring prior focus; destructive commands never execute directly (AC-00-004).
- **Content:** command labels are verbs; groups are 1–2 words.
- **Do:** route destructive commands to typed confirmation. · **Don't:** execute Freeze/Kill/Delete-class commands on a single Enter.
- **`data-testid`:** `voyant-command-palette`, `-input`, `-results`, `-group-<name>`, `-result-<command-id>`, `-empty`, `-key-hints`.
- **Evidence:** `screens/00` F-00-04 + `05-MOTION-INTERACTION.md` · **Screens:** 00–10.

### C-12 `voyant-toast` — spec-only
- **Purpose:** Ephemeral write feedback that always names the audit action; the durable record is the receipt (C-20), never the toast.
- **Anatomy:** stack (bottom-right) · toast body (glyph + message + optional `View receipt` link) · dismiss.
- **Variants:** success | warning | danger | info; optional undo action (e.g. step-removal undo); auto-dismiss `motion.duration.slow`, sticky for errors.
- **States:** default · hover (pause auto-dismiss) · focus (action buttons) · disabled (n/a) · loading (n/a) · empty (no toast = no news) · error (danger variant, sticky) · selected (n/a) · denied (cites reason + request id) · degraded (offline messaging rides C-15 instead).
- **Tokens:** `theme.light.surface-elevated`, `theme.light.success|warning|danger|info` + `-bg` washes, `shadow.lg`, `zIndex.toast`, `motion.duration.normal`, `radius.md`.
- **A11y:** container `aria-live="polite"` (errors `assertive`), `role="status"`; auto-dismiss ≥ 20s or dismissible (2.2.1); never the only feedback for a write.
- **Content:** message = object + action + outcome ("Receipt rcp_8f2a written · read:sql").
- **Do:** link every write toast to its receipt id. · **Don't:** put secrets or raw payloads in toast text.
- **`data-testid`:** `voyant-toast-stack`, `voyant-toast-<id>`, `-message`, `-action`, `-dismiss`.
- **Evidence:** `screens/09/10/14/15` interaction rules (shipped view toasts in `view-approvals.ts`) · **Screens:** 06, 07, 09, 10, 11, 14, 15.

### C-13 `voyant-empty-state` — spec-only
- **Purpose:** The platform's editorial "voice": Libre Baskerville italic line + primary CTA + optional agent-rail offer whenever a region has no data.
- **Anatomy:** icon (optional) · voice line (editorial italic) · supporting line · actions (primary CTA + optional agent offer).
- **Variants:** per-region copy (fleet, suites, templates, jobs, expectations, dashboards, notifications, receipts); agent-offer variant ("the rail can draft one").
- **States:** the component *is* the empty state of its host; own states: default · hover (CTA) · focus (CTA) · disabled (CTA disabled when the action is denied) · loading (n/a) · empty (host region empty) · error (empty *because of an error* must render C-15 first — empty ≠ no activity) · selected (n/a) · denied (denied copy + `Request access`) · degraded (stale note + timestamp).
- **Tokens:** `typography.family.editorial` (italic voice), `theme.light.text-secondary`, `theme.light.brand` (CTA), `theme.light.surface-page`, `spacing.6`–`spacing.8`, `radius.full` (pill CTA).
- **A11y:** `role="status"` region labelled by the voice line; CTA is a real button/link; the voice line never carries instructions alone (`01-COLOR §6`).
- **Content:** one sentence of voice + one actionable CTA ("No agents operating — Provision agent"); ES-EC/EN per `07-CONTENT-I18N.md`.
- **Do:** give every empty state an action. · **Don't:** use muted micro-copy instead of the editorial voice.
- **`data-testid`:** `voyant-empty-state`, `-voice`, `-cta`, `-agent-offer`.
- **Evidence:** `screens/00/01/05/06/08/10/11` empty rows · **Screens:** 00, 01, 05, 06, 08, 10, 11, 15.

### C-14 `voyant-skeleton` — spec-only
- **Purpose:** The only loading affordance for content regions (never spinners on tables): shape-matched fill blocks with a slow shimmer.
- **Anatomy:** block set matching the incoming layout · host `voyant-<host>-loading` state slot.
- **Variants:** `row` (table), `card`, `matrix`, `graph`, `timeline`, `stepper`.
- **States:** default (static fill) · hover/focus/disabled/selected (n/a — non-interactive) · loading (shimmer) · resolved (replaced by content) · static (`motion.duration.reduced` → no shimmer) · empty/error/denied/degraded are **never** rendered here — those route to C-13/C-15.
- **Tokens:** `theme.light.surface-card-hover` (block), `theme.light.surface-input` (dense rows), `motion.duration.slow` (shimmer), `motion.duration.reduced`, `radius.md`.
- **A11y:** container `role="status"` + `aria-busy="true"`; shimmer decorative; announced politely, once.
- **Content:** skeleton geometry must match the incoming layout (no layout shift on resolve).
- **Do:** skeleton the shape of the real content. · **Don't:** show fake values or fake steps ("no fake steps", `screens/01`).
- **`data-testid`:** `voyant-skeleton`, `voyant-skeleton-<variant>`, host `voyant-<host>-loading`.
- **Evidence:** all screen state matrices "loading" rows · **Screens:** 00–15.

### C-15 `voyant-status-banner` — spec-only
- **Purpose:** Fail-closed truth band: DENY/policy-outage, stale/partial data, offline, conflict (version/diff/optimistic-lock), tenant-mismatch 403 — the Region F status strip.
- **Anatomy:** strip container · banner (glyph + text + timestamp + actions: Reload / Retry / Resolve / View policy trace).
- **Variants:** `deny` (policy-store outage), `stale` (as-of timestamp), `partial` (◔ + retry), `offline` (writes disabled), `conflict` (diff + reload), `denied-403` (reason + request id).
- **States:** default (persistent until resolved) · hover (actions) · focus (actions) · disabled (retry disabled while offline) · loading (retrying) · empty (no banner = healthy) · error (the banner *is* the error surface) · selected (n/a) · denied (403 variant) · degraded (stale/partial/offline variants).
- **Tokens:** `theme.light.danger-bg`/`danger` (deny), `theme.light.warning-bg`/`warning` (stale/partial), `theme.light.info-bg`/`info` (offline), `theme.light.surface-inverse` (strip), `typography.size.micro` (labels), `zIndex.sticky`, `motion.duration.normal`.
- **A11y:** `role="alert"` for deny/offline (assertive), `role="status"` otherwise; text carries state + timestamp (never glyph/color alone, 1.4.1).
- **Content:** state + as-of time + what is blocked ("Policy store unreachable — writes DENY and audited").
- **Do:** disable writes visibly when degraded. · **Don't:** let stale data render green.
- **`data-testid`:** `voyant-status-banner`, `voyant-status-banner-<variant>`, `-message`, `-timestamp`, `-action-<verb>`.
- **Evidence:** screen state matrices (`screens/01/04/05/06/09/10/11/15`) · **Screens:** 01, 04, 05, 06, 09, 10, 11, 15.

### C-16 `voyant-status-badge` — spec-only
- **Purpose:** The universal state chip: job/run states, severity, delivery status, capability flags, verdict chips, `partial`/`stale`/`undoable` pills — glyph + text + token color, always.
- **Anatomy:** glyph · label · optional tooltip/counter.
- **Variants:** semantic (success/warning/danger/info/neutral), severity `○ ▲ ■ ■▲`, delivery `● sent / ◆ unknown / ▲ failed`, check-access verdict chips (allow/deny/not-applicable), `undoable`, `pending promotion`, `frozen-before/after`.
- **States:** default · hover (tooltip) · focus (when clickable) · disabled (n/a) · loading (`◌` resolving) · empty (n/a) · error (danger variant) · selected (n/a) · denied (danger + reason text) · degraded (`◔ partial` / `stale` + timestamp).
- **Tokens:** 700-step on 50-wash pairs per `01-COLOR §4` rule 2 (`theme.light.success-bg` + `color.verde.700`, `theme.light.warning-bg` + `color.latón.700`, `theme.light.danger-bg` + `color.sangre.700`, `theme.light.info-bg` + `color.azul.700`); dark: 300-step on `theme.dark.surface-card`; `radius.full`, `typography.size.micro`, `typography.weight.semibold`.
- **A11y:** glyph + text label (1.4.1); counters announced ("3 pending"); badge never the only carrier of row state.
- **Content:** labels ≤2 words ("aborted", "pending promotion").
- **Do:** keep glyph/label pairing identical across screens. · **Don't:** reuse one glyph with two meanings.
- **`data-testid`:** `voyant-status-badge`, `voyant-status-badge-<semantic>`, `-glyph`, `-label`.
- **Evidence:** `screens/02/05/09/10/15` state rows · **Screens:** 01, 02, 05, 09, 10, 13, 15.

### C-17 `voyant-mask-badge` — spec-only
- **Purpose:** Marks every AEGIS-governed masked/redacted value (cell, column, property, row) so redaction is visible, never silent (P-04).
- **Anatomy:** glyph `■` · label ("redacted") · optional policy-ref tooltip · optional `Request access` action.
- **Variants:** cell mask · column mask · property mask · denied (`■ redacted — no access`) · requestable (action) vs fixed (no action).
- **States:** default · hover (policy tooltip) · focus (`Request access` button) · disabled (request pending) · loading (`◌` resolving) · empty (n/a) · error (n/a) · selected (n/a) · denied (explicit "no access" label) · degraded (masking policy unreachable → fail-closed: render masked, never raw).
- **Tokens:** `theme.light.text-muted` + `theme.light.surface-card-hover` fill, `theme.light.warning` (border), `radius.sm`, `typography.size.micro`, `typography.family.mono`.
- **A11y:** `aria-label` states "redacted by policy <ref>"; masked cells keep table semantics; `Request access` is a button; never reveals existence of the underlying value.
- **Content:** "redacted" / "■ redacted — no access"; ES-EC/EN equivalents.
- **Do:** mask before render *and* before any agent-readable API. · **Don't:** show length, prefix, or partial values that leak content.
- **`data-testid`:** `voyant-mask-badge`, `-label`, `-policy-ref`, `-request-access`.
- **Evidence:** `screens/03/04/09/11` masked rows · **Screens:** 03, 04, 09, 11, 15.

### C-18 `voyant-evidence-badge` — spec-only
- **Purpose:** Provenance contract carrier ("every number carries a source badge"): one badge per evidence class resolving to the exact source record + query + ordered derivation chain (F-09-05, J8).
- **Anatomy:** glyph `◉` · class label (record · query · transform · agent step) · source id · resolve action (opens the evidence drawer).
- **Variants:** evidence class (4); coverage/confidence chips (`[verified] [3 sources] [0.82 conf]`); `unsourced` fallback label; `◌` while resolving.
- **States:** default · hover (source tooltip) · focus (Enter opens evidence panel) · disabled (export pending approval) · loading (`◌ resolving`) · empty (a figure without badges renders the `unsourced` label — AC-09-018) · error (unresolvable → `report issue`) · selected (pinned) · denied (`■ redacted — no access`, never an empty badge) · degraded (`◔ truncated at depth N`).
- **Tokens:** `theme.light.brand-wash` (bg), `theme.light.brand-text`, `color.latón.700` on `color.latón.200`-family wash (per `screens/04` pairing), `radius.full`, `typography.size.micro`, `typography.family.mono` (ids).
- **A11y:** badge is a button labelled "source: <record>"; chain is an ordered list; keyboard walk (`b` focus, arrows walk, `c` copy citation); copy announces via live region.
- **Content:** class + id, never a paraphrase; citation copies structured ref (record id, query hash, timestamp).
- **Do:** refuse unbacked figures without the `unsourced` label. · **Don't:** allow badge edit/removal by any actor.
- **`data-testid`:** `voyant-evidence-badge`, `voyant-evidence-badge-<class>`, `-source-id`, `-resolve`, `-unsourced`, `-chain-<n>`.
- **Evidence:** `screens/09` F-09-05 + `screens/04/11` badge contracts · **Screens:** 03, 04, 09, 11.

### C-19 `voyant-approvals-card` — spec-only
- **Purpose:** The approval decision surface: queue summary cards (Pending / Approved Today / Rejected Today / Total) and the per-item decision card carrying the four mandated decision payloads.
- **Anatomy:** summary row (4 metric tiles) · card header (request type, resource, requester) · body (reason, metadata: diff + blast-radius payloads) · decision bar (Approve / Reject + required reason) · footer (routing-rule hint).
- **Variants:** `request_type` = action_execution | model_deployment | policy_change | data_export (the four shipped `ApprovalRequest.RequestType` values); batch mode (confirmation summary "You are approving 12 items; 3 over threshold"); rule-entry variant.
- **States:** default · hover (decision buttons) · focus (decision bar) · disabled (decision disabled until reason validation passes) · loading (queue skeleton) · empty ("All clear") · error (409 race → toast + refresh) · selected (active triage item) · denied (decisions hidden for non-approvers; agents are never approvers of record) · degraded (target frozen from undo while approval is pending).
- **Tokens:** `theme.light.surface-card`, `theme.light.brand` (Approve), `theme.light.danger` (Reject), `theme.light.warning-bg` (over-threshold), `layout.card-gap`, `radius.lg`, `shadow.sm`, `motion.duration.normal`.
- **A11y:** cards are `role="group"` labelled by resource; reject reason bound `aria-describedby`; decision feedback `aria-live="polite"` + persistent status line; no swipe/auto-advance.
- **Content:** reason mandatory on reject; thresholds stated in words ("3 over threshold").
- **Do:** keep every decision explicit and attributable. · **Don't:** pre-fill decisions from agent text.
- **`data-testid`:** `voyant-approvals-summary-<metric>`, `voyant-approvals-card-<id>`, `-payload`, `-reason`, `-approve`, `-reject`, `-batch-confirm`.
- **Evidence:** `screens/14` (shipped summary cards `view-approvals.ts:262-279`) · **Screens:** 00, 01, 07, 14.
### C-20 `voyant-receipt-row` — spec-only
- **Purpose:** One committed transaction, inline everywhere a write is claimed and in the receipts ledger: before/after, policy decision verbatim, lineage edge, undo handle.
- **Anatomy:** time gutter · body (action, actor — human/agent principal, object) · chips (policy ALLOW/DENY, `undoable`, `frozen-before/after`) · actions (Undo with inverse preview, Cascade, Force) · conflict banner slot.
- **Variants:** inline strip (shell Region E), ledger row, drawer body; inverse-receipt variant (linked to parent transaction).
- **States:** default · hover (actions) · focus (row is a focusable list item) · disabled (undo disabled offline / without ownership) · loading (skeleton rows) · empty ("not recorded" chips per missing field — never a bare action string) · error (undo failure → inverse not written) · selected (drawer opens; focus moves in and returns) · denied (undo hidden without ownership/admin; 403 → hard reason card) · degraded (offline: cached rows muted, undo disabled).
- **Tokens:** `theme.light.surface-page`, `theme.light.border` (hairlines, `layout.hairline`), `layout.table-row-height`, `theme.light.brand` (Undo), `theme.light.warning` (Cascade), `theme.light.danger` (Force), `typography.family.mono` (ids), `motion.duration.fast`.
- **A11y:** row `aria-label` summarizes type · resource · actor · outcome; `Enter` opens the drawer; undo announces "receipt <id> undone; inverse <id> written" with focus on the inverse row (2.4.3); target sizes ≥ 24px (2.5.8).
- **Content:** receipt law — forward-only, no edit/delete affordance anywhere; every field shows its value or an explicit "not recorded".
- **Do:** force two-step undo (inverse preview, then confirm). · **Don't:** let the agent rail invoke undo (explain-only).
- **`data-testid`:** `voyant-receipt-row-<id>`, `-actor`, `-policy-decision`, `-before`, `-after`, `-lineage-edge`, `-undo`, `-undo-confirm`, `-not-recorded-<field>`.
- **Evidence:** `screens/15` + `screens/01` inspector · **Screens:** 00, 01, 04, 15.

### C-21 `voyant-permission-lattice` — spec-only
- **Purpose:** The governed-permission matrix: agent × tool × resource × action × time (Grant Studio) and the AEGIS policy lattice (policy × subject × effect) — invisible-until-permitted.
- **Anatomy:** toolbar (+ New policy, Simulate, filters) · matrix (sticky headers) · row detail popover · simulator panel (before/after diff via C-22).
- **Variants:** agent-lattice (tool toggles + grant rows) vs policy-lattice (AEGIS rows, effect column); read-only vs editable; effective-only view.
- **States:** default · hover (row) · focus (cell grid) · disabled (unpermitted toggles absent) · loading (skeleton table) · empty ("No grants yet") · error (evaluator failure → verdict unknown, never assume allow) · selected (row + simulator sync) · denied (own effective policies only for non-admins) · degraded (policy store unreachable → DENY + audit banner).
- **Tokens:** `layout.table-row-height`, `typography.family.mono` (tool names), `theme.light.border`, `theme.light.brand` (effect allow), `theme.light.danger` (deny), `radius.md`, `shadow.sm`.
- **A11y:** real `<table>` with row/column headers + `aria-sort` (`04-ACCESSIBILITY` SC-07); grid keyboard nav (`↑/↓` rows, `←/→` cells); effect as text + glyph (never color alone).
- **Content:** tool names are exact gateway names (`voyant.sql`, …); effects read ALLOW/DENY.
- **Do:** reconcile every simulator diff against `/governance/abac/evaluate` (+ `/rls/check`, `/cell-security/check`). · **Don't:** render tools the gateway would deny for the subject.
- **`data-testid`:** `voyant-permission-lattice`, `-toolbar`, `-row-<key>`, `-cell-<row>-<col>`, `-effect-<key>`, `-simulate`, `-simulator-diff`, `-empty`.
- **Evidence:** `screens/07` E1 + `screens/09` AEGIS lattice · **Screens:** 07, 09, 13.

### C-22 `voyant-diff-viewer` — spec-only
- **Purpose:** Every "what changes / what changed" surface: branch split diffs, proposal diffs, simulator before/after, run compare+diff, receipt before/after, conflict resolution.
- **Anatomy:** header (A/B labels: author/target, "Current v7"/"Proposed v8", run ids) · diff panes (gutter + rows) · summary (added/removed/changed counts) · footer actions (accept rows, mark review, reload).
- **Variants:** `split` (side-by-side), `unified` (gutter +/−), `set-compare` grid (only-A / only-B / both), `inline` (receipt before→after), `compare-metrics` (regressions first).
- **States:** default · hover (row actions) · focus (`J/K` row nav, `X` toggle verdict) · disabled (merge disabled until all checks render) · loading (skeleton diff blocks) · empty ("no differences") · error (diff unavailable → timestamps shown, never fabricated) · selected (review marks) · denied (masked sides render `■ redacted`) · degraded (suite-mutated banner: diff renders for common cases only).
- **Tokens:** `theme.light.success-bg` + `+` markers (add), `theme.light.danger-bg` + `−` markers (remove), `theme.light.surface-card`, `theme.light.border`, `theme.light.brand` (review marks), `typography.family.mono`, `motion.duration.fast`.
- **A11y:** panes labelled A/B (2.4.6); `ins`/`del` semantics (SR "added/removed"); rows announce added/removed/changed (4.1.3); text markers `+ ~ −` and `only-A/only-B/both`, never hue alone.
- **Content:** counts first ("9 objects only in set A"); version-mismatch prompts ("suite mutated since run A").
- **Do:** list regressions before improvements in compare views. · **Don't:** enable merge/promote before every check result is rendered.
- **`data-testid`:** `voyant-diff-viewer`, `-pane-a`, `-pane-b`, `-summary`, `-row-<key>`, `-marker-<key>`, `-verdict-<key>`, `-empty`, `-conflict-banner`.
- **Evidence:** `screens/04/05/07/08/15` diff surfaces · **Screens:** 01, 04, 05, 07, 08, 11, 15.

### C-23 `voyant-lineage-graph` — spec-only
- **Purpose:** Write-time-computed lineage: upstream/downstream/impact traversal with node-detail tabs and agent path explanations (F-09-03).
- **Anatomy:** toolbar (Find node/column, color-by selector, impact mode) · graph canvas (nodes + directed edges with arrowheads + labels) · node detail drawer (Preview · Code · Health · Impact) · legend.
- **Variants:** direction upstream | downstream | impact ("selected + ancestors"); 33 node-coloring modes (domain, health, freshness, classification…); depth-capped traversal.
- **States:** default · hover (node tooltip + highlight) · focus (keyboard node walk) · disabled (n/a) · loading (graph skeleton + `role="status"`) · empty ("no lineage recorded") · error (partial traversal) · selected (node + drawer) · denied (masked nodes render `■ redacted`) · degraded (`◔ truncated at depth N` at `max_depth`).
- **Tokens:** `viz.1`–`viz.12` (coloring modes; `color.quebrada` family for edges per `01 §5`), `theme.light.surface-card`, `theme.light.border`, `typography.family.mono` (URNs), `motion.duration.deliberate`, `radius.md`.
- **A11y:** edges carry arrowheads **and** labels (1.4.1); a text alternative lists the chain in order; node focus + `Enter` opens the drawer; traversal announces counts politely.
- **Content:** node labels = dataset/column names; edge labels = transform names; impact results name the scope.
- **Do:** explain paths as text alongside the graph. · **Don't:** imply lineage not emitted at write/build time.
- **`data-testid`:** `voyant-lineage-graph`, `-toolbar`, `-find`, `-color-by`, `-node-<urn>`, `-edge-<id>`, `-detail`, `-detail-tab-<name>`, `-empty`, `-truncated`.
- **Evidence:** `screens/09` F-09-03 + `/lineage/*` routes · **Screens:** 02, 04, 05, 09.

### C-24 `voyant-evals-scorecard` — spec-only
- **Purpose:** Per-agent trust surface: CRUCIBLE run history + `AgentEvaluation` history (labelled distinctly until converged), failure-taxonomy buckets, drift alerts, human trust ratings (F-08-05).
- **Anatomy:** header (agent, activation-gate state) · trend strip (scores over time) · case × evaluator matrix (expandable: judge reasoning, expected vs actual, diff via C-22) · taxonomy buckets (tool error, policy deny, judge fail, schema invalid, timeout) · trust-rating block.
- **Variants:** run compare+diff (regressions first); gate view (suites attached to activation); drift alert card.
- **States:** default · hover (cells) · focus (`Enter` expands cell details) · disabled (trust rating disabled for agents — never agent-writable) · loading (skeleton matrix; determinate run strip with `aria-live`) · empty (editorial voice + "create your first suite") · error (judge timeout chip) · selected (run pinned as baseline) · denied (read per grants) · degraded (suite-mutated banner on compare).
- **Tokens:** `theme.light.success-bg`/`danger-bg` (improvement/regression), `theme.light.warning` (drift), `color.latón.700` family wash (eval badges), `typography.family.mono` (scores), `layout.table-row-height`, `radius.lg`.
- **A11y:** matrix is a real table with row/column headers; pass/fail = glyph + text (never color alone); compare completion announced politely.
- **Content:** every score links to run id, case id, evaluator key + params, target label (AC-08-008); trust ratings are 1–5 + comment.
- **Do:** gate activation on suite pass (J3). · **Don't:** let an agent grade its own homework.
- **`data-testid`:** `voyant-evals-scorecard`, `-trend`, `-matrix`, `-cell-<case>-<evaluator>`, `-taxonomy-<bucket>`, `-drift-alert`, `-trust-rating`, `-compare`, `-empty`.
- **Evidence:** `screens/08` F-08-05 (spec-only; evals API live) · **Screens:** 08.

### C-25 `voyant-sovereignty-card` — spec-only
- **Purpose:** Data-subject-rights (DSR/ARCO) request card with statutory clocks, jurisdiction badge, and the Temporal-backed erasure workflow (F-09-04; GDPR Ch. III, LOPDP Arts. 16–22).
- **Anatomy:** header (request id, ARCO type, jurisdiction badge GDPR/LOPDP) · SLA clock block · workflow stepper (identify → verify → execute → certify, `workflow_id`) · evidence list (audit entries) · actions (Track workflow, Send response, Transfer exception).
- **Variants:** DSR type (access/rectify/cancel/oppose + erasure); consent tab; retention-clock variant; cross-border transfer approval variant.
- **States:** default · hover (actions) · focus (stepper walk with arrows) · disabled (execute disabled pending human approval) · loading (stepper + table skeletons) · empty ("No requests") · error (workflow failure → certificate withheld, never marked complete) · selected (active request) · denied (officer sees own tickets only) · degraded (two officers editing one ticket → optimistic lock + diff).
- **Tokens:** `theme.light.info-bg` (jurisdiction badge), `theme.light.brand-wash` (stepper), `theme.light.warning` (SLA pressure), `theme.light.danger` (breached clock), `typography.family.mono` (workflow ids), `motion.duration.deliberate`.
- **A11y:** stepper uses ordered-list semantics with `aria-current="step"`; SLA clocks carry numeric text (never gauge-only); confirmations are typed-text dialogs (3.3.1).
- **Content:** legal basis and clock stated in words; erasure is "a workflow with a certificate".
- **Do:** audit every state change (GDPR Art. 5(2)). · **Don't:** mark a request complete without the workflow certificate.
- **`data-testid`:** `voyant-sovereignty-card-<id>`, `-jurisdiction`, `-sla-clock`, `-stepper`, `-step-<n>`, `-actions`, `-certificate`.
- **Evidence:** `screens/09` F-09-04 · **Screens:** 09.

### C-26 `voyant-flow-stepper` — spec-only
- **Purpose:** Ordered multi-step progress/wizard: connector wizard, scraper builder steps, sovereignty workflow, evidence derivation chain.
- **Anatomy:** step list (marker, label, status glyph) · connector rule · current-step body slot · nav (Back / Continue / Commit).
- **Variants:** wizard (interactive) vs progress (read-only, e.g. numbered derivation chain) vs replay (jumpable); horizontal (short flows) / vertical (chains).
- **States:** default · hover (jumpable steps) · focus (`↑/↓` step nav) · disabled (future steps unreachable; Continue disabled on validation error) · loading (current step saving) · empty (n/a) · error (step failure marker + retry) · selected (`aria-current="step"`) · denied (n/a) · degraded (skipped step renders "not evaluated", never as pass).
- **Tokens:** `theme.light.brand` (current), `theme.light.brand-wash` (done fill), `theme.light.border` (pending), `theme.light.success|danger` (verdicts), `motion.duration.normal`, `typography.size.caption`, `radius.full` (markers).
- **A11y:** `<ol>` semantics with `aria-current="step"` (`screens/02`); step status = glyph + text; keyboard-only completion (2.1.1).
- **Content:** step labels are verbs ("Bind credentials"); skipped steps state why.
- **Do:** show the commit step separately from configuration steps. · **Don't:** allow jumping ahead past validation.
- **`data-testid`:** `voyant-flow-stepper`, `voyant-flow-stepper-step-<n>`, `-step-status-<n>`, `-back`, `-continue`, `-commit`.
- **Evidence:** `screens/02/06/09` stepper usages · **Screens:** 02, 06, 09.

### C-27 `voyant-timeline` — spec-only
- **Purpose:** Event stream over time: receipts ledger (forward-only), session replay scrubber, release-manifest timeline, workspace activity, dashboard Timeline widget.
- **Anatomy:** time gutter (mono timestamps) · event rows (glyph per event type + text) · grouping separators · scrubber variant (playhead + `←/→/Space`) · selection → drawer.
- **Variants:** `ledger` (reverse-chron, forward-only), `replay` (scrubber over session steps), `manifest` (release node dots), `activity` (workspace/comments), `widget` (dashboard feed).
- **States:** default · hover (row actions) · focus (rows are focusable list items) · disabled (actions disabled per C-20 rules) · loading (skeleton timeline rows) · empty (editorial empty voice) · error (feed failure → last snapshot + timestamp) · selected (row → receipt drawer) · denied (403 → hard reason card, never an empty timeline) · degraded (cached rows + stale banner; scrubber shows "Loading session…", never fake steps).
- **Tokens:** `theme.light.surface-page`, `theme.light.border` (`layout.hairline` rules), `layout.table-row-height`, `typography.family.mono` (time), `motion.duration.deliberate` (scrub), `motion.duration.fast` (hover).
- **A11y:** rows `role="listitem"` with summary `aria-label`; scrubber keyboard-operable (`←/→/Space`, 2.1.1); new events announced politely, never assertively.
- **Content:** each event states actor + action + object; timestamps mono + absolute.
- **Do:** keep the ledger forward-only (no edit/delete affordances). · **Don't:** fabricate steps while loading.
- **`data-testid`:** `voyant-timeline`, `voyant-timeline-row-<id>`, `-gutter`, `-scrubber`, `-playhead`, `-group-<key>`, `-empty`, `-stale-banner`.
- **Evidence:** `screens/15` Region D + `screens/01` replay · **Screens:** 01, 04, 11, 15.

### C-28 `voyant-kpi-strip` — spec-only
- **Purpose:** Horizontal band of headline metrics (tokens, latency, cost Σ, quota usage, fleet counts) with deltas and drill-in.
- **Anatomy:** strip container · KPI cells (C-06 anatomy without card chrome) · footer note (as-of time / `partial` pills).
- **Variants:** shell summary (Region C1), quota-meter (usage bars with numeric text), eval-gate summary, cost-alarm (threshold state).
- **States:** default · hover (cell highlight + drill link) · focus (drill links) · disabled (n/a) · loading (skeleton cells) · empty ("—") · error (cell shows `-error`, strip stays) · selected (n/a) · denied (masked cells render C-17) · degraded (`partial` pill; partial metrics excluded from totals per AC-01-013).
- **Tokens:** `theme.light.surface-card`, `theme.light.border`, `typography.size.h3` (values), `typography.size.micro` (labels), `theme.light.success`/`danger` (deltas), `layout.card-gap`, `motion.duration.fast`.
- **A11y:** strip is a labelled region; each cell is a definition pair; deltas = glyph + text; quota bars carry numeric text (never gauge-only).
- **Content:** label ≤3 words; every cell states its window ("vs 7d").
- **Do:** show as-of time on live strips. · **Don't:** animate counters in ways that obscure the final value (2.3.3).
- **`data-testid`:** `voyant-kpi-strip`, `voyant-kpi-strip-cell-<key>`, `-value`, `-delta`, `-partial`, `-as-of`.
- **Evidence:** `screens/00` C1 + `screens/12` quota meters · **Screens:** 00, 01, 11, 12.

### C-29 `voyant-kill-switch-control` — spec-only
- **Purpose:** Emergency stop family: global Freeze, Lift freeze, per-agent Freeze/Suspend, Kill session — every destructive action behind typed confirmation (never one-stroke).
- **Anatomy:** control button (⏸/▶/▣ glyph + label) · typed-confirmation dialog (C-34): reason field, expected phrase (`FREEZE <tenant-id>`), submit · post-action state chip (`frozen-before/after`).
- **Variants:** global freeze (tenant-wide, server-side transaction — AC-01-003), lift freeze (reason mandatory, self-approvable by no one), per-agent freeze (maps to capsule suspend), kill session (snapshot-first option).
- **States:** default · hover (danger wash) · focus (ring; dialog focus trap) · disabled (during confirmation) · loading (fan-out progress) · empty (n/a) · error (partial fan-out → per-agent status, never silent) · selected (frozen state chip) · denied (controls **hidden**, not disabled, for unauthorized roles; agents never see freeze-class affordances) · degraded (policy store down → freeze still fail-closed; lift requires verified identity).
- **Tokens:** `theme.light.danger` (kill/freeze), `theme.light.brand` (lift), `theme.light.danger-bg`, `theme.light.warning` (break-glass), `radius.md`, `shadow.lg`, `motion.duration.slow`, `zIndex.modal`.
- **A11y:** dialog `role="alertdialog"` + focus trap; typed phrase required before submit enables (3.3.1); outcome announced assertively once; every action receipted (audit within 1 request).
- **Content:** button labels name scope ("Freeze all agents"); the confirmation phrase is shown, not guessed.
- **Do:** require typed confirmation and a server-side transaction. · **Don't:** offer freeze-class actions in agent contexts (AC-01-012).
- **`data-testid`:** `voyant-kill-switch`, `-freeze-global`, `-lift-freeze`, `-freeze-agent-<id>`, `-kill-session-<id>`, `-confirm`, `-confirm-input`, `-confirm-submit`, `-state-chip`.
- **Evidence:** `screens/01` Region A/C controls + `screens/00` chord · **Screens:** 00, 01, 07.
### C-30 `voyant-secret-masked-input` — spec-only
- **Purpose:** Human-only secret/credential entry (Connector Studio binding, provider API keys, HMAC webhook secrets): masked, never echoed, never logged, never agent-readable (N-11).
- **Anatomy:** label · masked input · reveal toggle (human-only) · TTL/expiry field (optional) · warning line ("Never share this screen with an agent session") · write-only confirmation chip ("secret set — write-only").
- **Variants:** `password` (api_key, client_secret), `token-with-ttl`, `write-only` (HMAC secret: never re-readable), `non-editable` (settings `is_secret` guard — value never rendered).
- **States:** default (masked) · hover (warning tooltip) · focus (input; reveal requires explicit activation) · disabled (binding disabled until config review passes) · loading (vault write) · empty ("not set") · error (bind failure without echoing the value) · selected (n/a) · denied (the whole form is **never rendered** to unauthorized roles or agent contexts) · degraded (vault unreachable → bind blocked, fail-closed).
- **Tokens:** `theme.light.surface-input`, `theme.light.border`, `theme.light.border-focus`, `theme.light.danger-bg` (warning band), `theme.light.warning` (break-glass labels), `typography.family.mono` (masked dots), `radius.md`.
- **A11y:** `type="password"` + `aria-describedby` warning; reveal toggle `aria-pressed`; errors bound `aria-describedby` (3.3.1/3.3.3); value never in DOM attributes, inspector output, telemetry, or receipts (AC-02-006).
- **Content:** labels name the credential ("webhook_secret"); status text "secret set — write-only".
- **Do:** human-typed at bind time only. · **Don't:** ever render, echo, export, or place secret values in any approval payload or agent context (AC-07-010, AC-10-014).
- **`data-testid`:** `voyant-secret-masked-input-<name>`, `-reveal`, `-warning`, `-status`, `-bind`, `-denied`.
- **Evidence:** `screens/02/06/10/12/13` secret fields · **Screens:** 02, 06, 10, 12, 13.

### C-31 `voyant-datatable-v2` — spec-only
- **Purpose:** The scalable table: virtualized rows (≥100k, N-05), multi-sort, per-column sort/filter menus, row selection, sticky header, streaming row arrival.
- **Anatomy:** toolbar (search, column menu, density, export) · header (sticky, per-column menu) · virtualized body (windowed rows) · footer (count + paging/streaming state) · empty/error slots.
- **Variants:** streaming (rows arrive progressively), selectable (batch actions behind C-34), computed columns (function-backed), export CSV/Excel.
- **States:** default · hover (row) · focus (grid cells + column menus) · disabled (batch actions disabled without selection) · loading (skeleton rows + streaming indicator) · empty (C-13) · error (per-cell error glyph + retry) · selected (checkbox + row wash + count chip) · denied (masked cells via C-17) · degraded (stale banner + cached rows).
- **Tokens:** `layout.table-row-height`, `theme.light.surface-card`, `theme.light.border`, `typography.family.mono` (ids), `typography.size.micro` + `typography.letterSpacing.micro` (headers), `radius.lg`, `motion.duration.fast`.
- **A11y:** real table semantics with `aria-sort` and `aria-rowcount`/`aria-rowindex` for virtualization; column menus keyboard-openable (`screens/02` 2.1.1); selection announced.
- **Content:** headers ≤3 words; states = glyph + label + color (1.4.1).
- **Do:** virtualize from the first render above 200 rows. · **Don't:** recycle row DOM without resetting ARIA state.
- **`data-testid`:** `voyant-datatable-v2`, `-toolbar`, `-search`, `-column-menu-<key>`, `-row-<rowKey>`, `-cell-<key>`, `-select-<rowKey>`, `-select-all`, `-empty`, `-error`, `-streaming`.
- **Evidence:** N-05 + `screens/11` widget 1 · **Screens:** 02, 09, 11.

### C-32 `voyant-filter-builder` — spec-only
- **Purpose:** Point-and-click condition construction: ontology filter builder, SQL query builder, ledger/audit filter rail, alert filters.
- **Anatomy:** condition rows (field · operator · value · remove) · combinator (All/Any/NOT) · add-condition action · live result count · clear.
- **Variants:** inline toggle (ontology `F`), query-builder tab (SQL), stacked-select rail (ledger: agent/tenant/object/action/outcome), toolbar dropdowns (severity/status).
- **States:** default · hover (row) · focus (field/operator selects) · disabled (Apply disabled on invalid row) · loading (count updating) · empty ("no conditions — showing all") · error (inline validation text, 3.3.1) · selected (active condition) · denied (fields outside grants are not offered) · degraded (count as-of timestamp).
- **Tokens:** `theme.light.surface-input`, `theme.light.border`, `theme.light.brand` (apply), `radius.md`, `typography.size.body-sm`, `motion.duration.fast`.
- **A11y:** each row is a labelled group; combinator is a radio group; result change announced politely ("12 rows match"); keyboard add/remove (`Enter` adds, `Backspace` removes, `screens/06` pattern).
- **Content:** operators in words ("contains", "is before"); never raw SQL in the value field.
- **Do:** narrow without a page reload (AC-04-002). · **Don't:** hide the active condition count.
- **`data-testid`:** `voyant-filter-builder`, `-combinator`, `-row-<n>`, `-field-<n>`, `-operator-<n>`, `-value-<n>`, `-add`, `-remove-<n>`, `-apply`, `-clear`, `-count`.
- **Evidence:** `screens/04` `_renderFilterBuilder` (live) + `screens/03/15` · **Screens:** 03, 04, 09, 15.

### C-33 `voyant-json-viewer` — spec-only
- **Purpose:** Read-only structured payload inspection: widget config JSON, audit `details`, context-window payloads, approval metadata, tool results.
- **Anatomy:** toolbar (expand/collapse all, copy, search) · tree (collapsible keys) · footer (size + truncation note) · diff mode slot (paired with C-22).
- **Variants:** `tree` (default), `raw` (mono block), `redacted` (C-17 badges inline), `slide-over` (widget config JSON panel).
- **States:** default · hover (key highlight + copy) · focus (tree keyboard nav) · disabled (copy disabled for masked payloads) · loading (skeleton) · empty ("empty payload") · error (parse failure → raw fallback) · selected (copied confirmation) · denied (masked values render C-17, never partial JSON) · degraded (truncated payload shows raw-size footer).
- **Tokens:** `typography.family.mono`, `typography.size.caption`, `theme.light.surface-card`, `theme.light.surface-card-hover` (key hover), `theme.light.brand-text` (keys), `radius.md`, `motion.duration.fast`.
- **A11y:** tree uses `role="tree"`/`treeitem` with `aria-expanded`; copy announces "copied"; raw block scrollable and focusable (no keyboard trap).
- **Content:** truncated previews state the raw size ("tool result truncated at ingestion"); keys never reordered.
- **Do:** redact before render, not before copy only. · **Don't:** pretty-print around masks — keep the mask marker.
- **`data-testid`:** `voyant-json-viewer`, `-toolbar`, `-tree`, `-node-<path>`, `-raw`, `-copy`, `-truncated`, `-denied`.
- **Evidence:** `screens/11` JSON slide-over + `screens/15/01` payloads · **Screens:** 01, 07, 11, 15.

### C-34 `voyant-confirm-dialog` — spec-only
- **Purpose:** Error-prevention dialog for destructive/irreversible actions: typed confirmation, reason capture, consequence preview (WCAG 3.3.1; U-03).
- **Anatomy:** title (action + scope) · consequence list · reason field (when required) · typed phrase field (`FREEZE <tenant-id>`, `DELETE <name>`) · actions (Cancel / Confirm).
- **Variants:** typed (phrase match enables Confirm), reason-required, preview-required (inverse receipt preview before undo confirm), batch-summary ("You are approving 12 items; 3 over threshold").
- **States:** default · hover (actions) · focus (trap + first field) · disabled (Confirm disabled until phrase/reason valid) · loading (submitting) · empty (n/a) · error (mismatch message bound `aria-describedby`) · selected (n/a) · denied (dialog never shown for actions the caller cannot perform — the affordance is hidden) · degraded (offline: destructive confirms disabled).
- **Tokens:** `theme.light.surface-elevated`, `shadow.xl`, `theme.light.danger` (destructive confirm), `theme.light.brand` (non-destructive), `layout.modal-max-width`, `zIndex.modal`, `motion.duration.normal`, `motion.easing.standard`.
- **A11y:** `role="alertdialog"` (destructive) / `role="dialog"`; focus trapped and restored; `Esc` cancels; keyboard submit; typed phrases are case-sensitive and shown exactly.
- **Content:** title names scope; consequence text states reversibility ("writes an inverse receipt" vs "irreversible").
- **Do:** one typed phrase per dialog. · **Don't:** pre-fill typed phrases or reasons.
- **`data-testid`:** `voyant-confirm-dialog`, `-title`, `-consequences`, `-reason`, `-confirm-input`, `-confirm-submit`, `-cancel`, `-error`.
- **Evidence:** `screens/01/04/05/10/12` typed confirms · **Screens:** 01, 04, 05, 07, 10, 12, 15.

### C-35 `voyant-tenant-switcher` — spec-only
- **Purpose:** Tenant scope control in the shell top bar: switches the `X-Tenant-ID` binding with fail-closed 403 on JWT mismatch (never a silent re-scope).
- **Anatomy:** trigger (current tenant + scope glyph) · menu (tenant list + search) · footer (binding status + request-id note on failure).
- **Variants:** admin (all tenants) vs member (own tenants only); read-only while a scoped session is active.
- **States:** default · hover (menu rows) · focus (menu keyboard nav) · disabled (during requests) · loading (tenant list) · empty ("no other tenants") · error (403 mismatch → hard reason card + request id) · selected (current tenant check glyph) · denied (mismatch 403 per `tenant_binding.py`) · degraded (directory unreachable → current scope pinned).
- **Tokens:** `theme.light.surface-elevated`, `shadow.md`, `theme.light.border`, `theme.light.brand` (current), `zIndex.dropdown`, `motion.duration.fast`, `radius.md`.
- **A11y:** combobox/menu-button pattern; announces active tenant and switch outcome; 403 announced assertively with request id.
- **Content:** tenant name + id; switch outcomes named ("switched to acme-prod").
- **Do:** bind every request to the visible tenant. · **Don't:** allow switching on behalf of another principal.
- **`data-testid`:** `voyant-tenant-switcher`, `-trigger`, `-menu`, `-option-<tenant-id>`, `-status`, `-denied`.
- **Evidence:** `screens/00/06/08/13` tenant binding · **Screens:** 00, 03, 06, 08, 13.

### C-36 `voyant-shell-top-bar` — spec-only
- **Purpose:** Region A of every screen: breadcrumbs, ⌘K affordance, tenant switcher (C-35), theme toggle, language switch (ES/EN), agent-rail toggle, optional live chips (cost Σ, `●saved`).
- **Anatomy:** breadcrumbs · palette trigger (shows `⌘K`) · right cluster (C-35, theme, language, rail toggle, status chips).
- **Variants:** with/without live chips; collapsed under `breakpoint.md` (breadcrumbs → title).
- **States:** default · hover (triggers) · focus (logical order: crumbs → palette → cluster) · disabled (savers disabled offline) · loading (`●saving`) · empty (no crumbs on root) · error (`save failed` chip) · selected (active crumb) · denied (403 chip with request id) · degraded (stale chip + as-of).
- **Tokens:** `theme.light.surface-elevated`, `theme.light.border`, `zIndex.sticky`, `layout.content-padding`, `typography.size.micro` (chips), `motion.duration.fast`.
- **A11y:** `<header>` + `<nav aria-label="Breadcrumb">`; palette trigger labelled "Open command palette"; language/theme toggles announce the new state.
- **Content:** crumbs are route names; chips are status, not decoration.
- **Do:** keep all shell controls keyboard-reachable in one pass (AC-00-009). · **Don't:** place destructive actions here outside C-29/C-34.
- **`data-testid`:** `voyant-shell-top-bar`, `-breadcrumbs`, `-palette-trigger`, `-theme-toggle`, `-language-toggle`, `-rail-toggle`, `-chip-<name>`.
- **Evidence:** `screens/00` Region A (all mocks) · **Screens:** 00–15.

### C-37 `voyant-help-overlay` — spec-only
- **Purpose:** The `?` keyboard-shortcut overlay: the discoverability contract (U-05) in one dialog.
- **Anatomy:** dialog · grouped shortcut tables (Global · Tables · Graph · Editor · Approvals) · close.
- **Variants:** per-screen shortcut sets (matching each screen's keyboard map); printable.
- **States:** default · hover (rows) · focus (trap + restore) · disabled (n/a) · loading (n/a) · empty (n/a) · error (n/a) · selected (n/a) · denied (n/a) · degraded (n/a — always available).
- **Tokens:** `theme.light.surface-elevated`, `shadow.xl`, `layout.modal-max-width`, `zIndex.modal`, `typography.family.mono` (keys), `motion.duration.normal`.
- **A11y:** `role="dialog"` + heading; shortcuts as readable `<kbd>` lists (not chord-only); `Esc`/`?` toggles; focus restored.
- **Content:** every row = key chord + verb ("⌘K — Open command palette").
- **Do:** keep the overlay in sync with the screen's keyboard map. · **Don't:** list a chord that does not work.
- **`data-testid`:** `voyant-help-overlay`, `-group-<name>`, `-row-<n>`, `-close`.
- **Evidence:** `?` keyboard maps (`screens/03/09/10/11/15`) · **Screens:** 03, 09, 10, 11, 15.

### C-38 `voyant-tab-strip` — spec-only
- **Purpose:** Section switching inside a region (inspector tabs, sub-tabs, view-mode switches, inbox tabs) with URL-addressable selection.
- **Anatomy:** tablist (tabs + optional counts) · indicator · panel slot.
- **Variants:** underline (default), pill (`radius.full`), segmented (view modes `⌘1..5`), with count chips.
- **States:** default · hover (tab wash) · focus (ring; `←/→` roving focus) · disabled (tab unavailable — hidden when permission-based) · loading (count skeleton) · empty (panel renders C-13) · error (error chip on tab) · selected (`aria-selected="true"` + brand indicator) · denied (tab hidden for unauthorized roles) · degraded (stale chip on affected tab).
- **Tokens:** `theme.light.border` (rule), `theme.light.brand` (indicator), `theme.light.brand-wash` (active pill), `theme.light.text-secondary` (inactive), `motion.duration.fast`, `radius.full` (pill), `typography.size.body-sm`.
- **A11y:** `role="tablist"/"tab"` + `aria-selected` (shipped pattern, `view-ontology.ts` and peers); roving `←/→` + `Home/End`; panel `role="tabpanel"` labelled by its tab.
- **Content:** tabs are nouns ("Replay · Context · Permissions · Evidence"); counts are numeric.
- **Do:** keep selection in the URL (`?tab=…`) for deep links. · **Don't:** reorder tabs per state.
- **`data-testid`:** `voyant-tab-strip`, `voyant-tab-strip-tab-<name>`, `-count-<name>`, `-panel`.
- **Evidence:** `04-ACCESSIBILITY` SC-07 shipped tab semantics · **Screens:** 01, 04, 05, 08, 10, 14.

---

## 5. Gap register (screen-requested surfaces without a library ID)

Recurring surfaces owned by their screen/editor specs in this revision; they compose from the components above and are **not** standalone registry entries (append IDs here when promoted):

| Surface | Owning spec | Composition / reason |
|---|---|---|
| Dashboards widget runtime (map, iframe/embed, markdown, action-form, object-view panels) | `screens/11` F-11-02 | Editor-surface widgets over C-04/C-05/C-06/C-08/C-31; runtime `spec-only (M3)` |
| Widget palette + 12-col drag-drop grid | `screens/11` F-11-02 | Editor interaction, not a reusable contract |
| Workspace comment thread (`c` composer) | `screens/11` F-11-01 | Activity feed = C-27 variant; thread UI screen-local |
| Replay transport controls | `screens/01` | C-27 scrubber variant + C-29 actions |
| Status strip (Region F) | `screens/00` | C-15 strip container |
| Compare-set picker modal | `screens/03` F-03-04 | C-34 dialog + C-22 set-compare variant |
| Connector wizard shell | `screens/02` | C-26 stepper + C-30 + C-22 config diff |
| Chart data-table alternative | WCAG 2.1.1 | C-08 `-data-table-toggle` + C-04 |

## 6. Traceability & change control

- Component IDs `C-NN` resolve through `06-TRACEABILITY.md`: requirement → screen → component → WCAG SC → test slot; `spec-only` components trace to planned (tagged) tests only.
- This file changes with the token file in one commit when a component's token set changes; contrast pairs are recomputed per `01-COLOR.md §4` in that same commit.
- Gate set for this doc: `check_design_tokens` (no raw hex), `check_doc_truth`, `verify_doc_counts`.

---

## 7. Registry extension (2026-12) — shell v2 surfaces (append-only, C-39…C-46)

All entries are `spec-only` (visual contract: `mockups/16…18` + `voyant-mockups.css`, `panes.js`,
`agent-dock.js`). IDs continue the append-only `C-NN` sequence; none of §§1–6 rows are disturbed.
`data-testid` convention per §1 (`voyant-<component>-<part>`).

### C-39 `voyant-tool-sheet` — spec-only
- **Purpose:** Bottom sheet presenting the **per-screen tools** of the current screen (VOY-UIUX-AR-04); the agent drives the same tool set through its governed lane (J4 parity — one tool set, two drivers).
- **Anatomy:** sheet-handle (grip · tool icon · title `Tools · <screen>` · subtitle "the controls for this screen · the agent drives the same tools via J4" · collapse chevron) · tool-body (icon+label buttons, ≤7) · collapsed state (handle only).
- **Variants:** open | collapsed; tool list is screen-owned (`16 §4`, `17 §4`, `18 §4`); destructive tools (e.g. `Freeze all`) last in order.
- **A11y:** region `aria-label="Tools · <screen>"`; collapse button `aria-expanded`; grip decorative (`aria-hidden`); every tool is a labeled `<button>` (icon + text, Carbon §4); reachable in screen tab order after the canvas.
- **Tokens:** `theme.light.surface-elevated`, `shadow.glass`, `radius.lg` (top corners), `layout.content-padding`, `spacing.2`, `motion.duration.normal` (sheet open/close).
- **`data-testid`:** `voyant-tool-sheet`, `-handle`, `-collapse`, `-body`, `-tool-<verb>`.
- **Screens:** 16, 17, 18 (all v2 screens).

### C-40 `voyant-agent-overlay` — spec-only (chat window w/ win-controls)
- **Purpose:** Floating draggable agent bubble that opens a big chat window **over** the current screen (VOY-UIUX-AR-05); background screen stays visible and live beneath.
- **Anatomy:** floating bubble (draggable) · overlay-panel · sheet-handle (avatar = YACHAQ mark · `YACHAQ.AI` · subtitle "chatea aquí · los cambios se ven en la pantalla de fondo" · C-44 win-controls) · sheet-body (turns `me`/`ai` · tool cards: name + verdict + duration + output · receipt cards) · composer (input hint + send).
- **Variants:** bubble (rest) | window (default size) | maximized; MINIMIZE returns to bubble with conversation state preserved; tool cards render provenance lane (`draft`/`read`/`DENY`) verbatim.
- **A11y:** bubble is a `<button>` (keyboard-operable reposition alternative — menu "Move bubble"); window `role="dialog"` `aria-modal="true"` + focus trap while open (AR-08), `Esc` minimizes, focus returns to opener; tool verdicts announce via `aria-live="polite"`; never claims an applied change the receipts do not show.
- **Tokens:** `theme.light.surface-elevated`, `zIndex.overlay`, `shadow.glass`, `radius.lg`, `theme.light.brand-text` (agent accent), `motion.duration.normal` (open/maximize).
- **`data-testid`:** `voyant-agent-fab`, `voyant-agent-overlay`, `-panel`, `-win-controls`, `-body`, `-composer-input`, `-msg-<idx>`, `-tool-<name>`, `-receipt-<id>`.
- **Screens:** 16, 17, 18 (global shell surface).

### C-41 `voyant-inbox-overlay` — spec-only
- **Purpose:** Full inbox window **over** the screen, opened by the topbar bell (VOY-UIUX-AR-06) — never floating cards; groups `needs-you` and `updates & receipts` (parity `06a §3` region K).
- **Anatomy:** bell trigger (topbar, unread-count pill) · overlay-panel · sheet-handle (notifications icon · `Inbox` · subtitle "needs you · updates & receipts · the agent reads the same inbox" · C-44 win-controls, min+close variant) · sheet-body (two labeled groups; rows: actor · summary · severity pill (C-45) · deep-link · ack).
- **Variants:** open | minimized (returns to bell + count); row states: `pending-approval` (act) | `receipt` | `acked`.
- **A11y:** bell `aria-label` + `aria-expanded` + count in name; groups `role="list"` with headings; arrivals `aria-live="polite"`; rows navigate with `↑/↓`; ack buttons name their item ("Ack 'invite draft carlos@…'"); deep-links open the decision surface (14) or evidence surface (15).
- **Tokens:** `theme.light.surface-elevated`, `zIndex.overlay`, `radius.lg`, `layout.table-row-height` (rows), severity pairing via C-45.
- **`data-testid`:** `voyant-inbox-overlay`, `voyant-inbox-bell`, `-group-<needs-you|receipts>`, `-item-<id>`, `-ack-<id>`, `-close`.
- **Screens:** 16, 17, 18 (global shell surface).

### C-42 `voyant-userchip` — spec-only
- **Purpose:** Topbar identity control: avatar initials + name + **role** + tenant (VOY-UIUX-AR-07); menu opens Profile & Account (16) and sign-out.
- **Anatomy:** avatar (initials) · text stack (`name` · `role · tenant`) · expand chevron · menu.
- **Variants:** default | compact (breakpoint 768) | with menu-open; role always shown (never hidden in tooltips).
- **A11y:** single `<button>` `aria-haspopup="menu"`; accessible name = "María Ruiz · Admin · acme-prod"; menu `role="menu"` with roving focus and `Esc`; role rendered as text (never color-only, 1.4.1).
- **Tokens:** `theme.light.surface-card`, `radius.full`, `typography.size.body-sm`, `theme.light.text-secondary` (subline), `motion.duration.fast` (menu).
- **`data-testid`:** `voyant-userchip`, `-avatar`, `-menu`, `-menu-item-<name>`.
- **Screens:** 16, 17, 18 (global shell surface).

### C-43 `voyant-pane-collapse` — spec-only
- **Purpose:** In-panel collapse toggle for the left sidebar and the right inspector (VOY-UIUX-AR-02/03); binds to the **same state** as the topbar pane toggles (`Menú`, `Inspector`).
- **Anatomy:** icon button (`chevron_left` / `chevron_right`) in the sidebar brandrow or the detail-head; paired with the topbar toggle through one observable state.
- **Variants:** side (collapse to `layout.sidebar-collapsed`) | detail (collapse to 48px rail); icon flips by direction.
- **A11y:** `<button>` named "Collapse navigation"/"Expand navigation" (and inspector equivalents); `aria-expanded` on the controlled pane; state change announced; hit target ≥24×24 CSS px (2.5.8).
- **Tokens:** `motion.duration.normal` (pane width transition), `layout.sidebar-collapsed`, `layout.detail-panel-width`, `theme.light.text-secondary`, `border.width.focus-ring` + `theme.light.border-focus`.
- **`data-testid`:** `voyant-pane-collapse-<side|detail>`.
- **Screens:** 16, 17, 18 (global shell surface).

### C-44 `voyant-window-controls` — spec-only
- **Purpose:** Window-control cluster for overlay windows: MINIMIZE / MAXIMIZE / CLOSE (VOY-UIUX-AR-05/06) — chrome-free product, real window semantics on overlays only.
- **Anatomy:** three icon buttons right-aligned in the sheet-handle: `remove` (minimize) · `open_in_full` (maximize) · `close`.
- **Variants:** `with-max` (agent overlay: min · max · close) | `min-close` (inbox overlay: min · close, per visual contract).
- **A11y:** each `<button>` labeled "Minimize"/"Maximize"/"Close"; fixed order min → max → close; `Esc` maps to minimize (agent) or close (inbox); close returns focus to the opener (bell / bubble); controls are never the only accessible route (keyboard map `?` documents equivalents).
- **Tokens:** `theme.light.text-secondary`, `theme.light.surface-card-hover` (hover wash), `radius.md`, `motion.duration.fast`, `border.width.focus-ring`.
- **`data-testid`:** `voyant-window-controls`, `-min`, `-max`, `-close`.
- **Screens:** 16, 17, 18 (inside C-40 / C-41).

### C-45 `voyant-indicator-pill` — spec-only (variants)
- **Purpose:** Compact status chip used across v2 screens: `ACTIVE` · `SUSPENDED` · `PENDING` · `LEASE` · `STALE` · `act` · `sent` · `ROLE-GATED` · flag `on`/`off` — meaning always carried by **icon + label + text** (WCAG 1.4.1).
- **Anatomy:** optional dot/icon · label text · optional count; pairing rule per `01-COLOR §4` rule 3 (700-step text on the 50-wash in light, 300-step on the dark card in dark).
- **Variants:** `ok` (success) | `info` | `warn` | `danger` | `brand` | `neutral`; `with-dot` | `with-count` | `pill` (small height 20–24px).
- **A11y:** label text is the semantics (screen readers get the word, not the hue); dynamic pills use `role="status"`; static table pills are plain text nodes; no pill exists whose meaning is color-only.
- **Tokens:** `theme.light.success-bg` · `info-bg` · `warning-bg` · `danger-bg` · `brand-wash` + the matching `color.*` 700-step text names (`verde.700`, `azul.700`, `latón.700`, `sangre.600`, `ember.700`), `radius.full`, `typography.size.micro`.
- **`data-testid`:** `voyant-indicator-pill-<variant>`, `-label`, `-count`.
- **Screens:** 16, 17, 18 (and any v2 screen).

### C-46 `voyant-dual-drive-add-user` — spec-only
- **Purpose:** The flagship parity panel (screen 17): **Lane A** "1 · Tell the agent" and **Lane B** "2 · Or do it yourself" side by side, both producing the identical invite artifact schema (AC-17-001) — the dual-drive law made visible (VOY-UIUX-D-01).
- **Anatomy:** `grid2` · Lane A card (agent icon · intent field · REJECT-SELF note in visible prose · decision chips `Approve invite` / `Reject`) · Lane B card (email field · role select · tenant select · `Send invitation`).
- **Variants:** lanes equal width; draft-pending variant swaps Lane A chips for the pending state (`act` chip → inspector decision card); REJECT-SELF variant **hides** `Approve invite` when actor == requester.
- **A11y:** both lanes' fields have real `<label>`s; the REJECT-SELF rule is visible prose (never tooltip-only); hidden (not disabled) self-approval affordance (AC-AG-003); `Cmd+Enter` in Lane A submits a **draft**, never an approval; parity asserted by contract test (draft schema == manual schema).
- **Tokens:** `theme.light.surface-card`, `theme.light.surface-input`, `radius.md`, `radius.full` (chips), `theme.light.brand` (primary), `spacing.2`–`spacing.4`, `typography.size.body-sm` (rule note).
- **`data-testid`:** `voyant-dual-drive-add-user`, `-lane-a`, `-lane-b`, `-intent-input`, `-reject-self-note`, `-approve-invite`, `-reject`, `-email`, `-role`, `-tenant`, `-send-invitation`.
- **Screens:** 17 (consumer of record), 16/18 reuse the lane pattern in prose.

