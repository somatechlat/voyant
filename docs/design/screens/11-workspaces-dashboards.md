# VOY-UIUX-F-11 — Workspaces, Dashboards Builder & Widget Library

**Compliance:** ISO/IEC/IEEE 29148:2018 · ISO 9241-11 · ISO 9241-210 · ISO/IEC 25010:2023 · WCAG 2.2 AA
**Status:** Specification of record for the workspace/dashboard-family screens. Live surfaces bind to verified routes only; forward surfaces are tagged `spec-only`. Doc-truth: nothing here invents an endpoint or a shipped UI.
**Parent docs:** `docs/design/08-PALANTIR-BENCHMARK.md` (§4 App building: Workshop editor, widget catalog, publishing, Dashboards & reporting) · `docs/design/09-AGENTIC-ADMIN.md` (fail-closed §8) · `docs/design/10-FLOWS.md` (J2 receipts, J8 sourced answers).
**Tokens:** every visual constant is a name from `docs/design/tokens/voyant-tokens.json` (`theme.*`, `spacing.*`, `radius.*`, `motion.*`, `layout.*`, `typography.*`, `viz.*`) — raw hex is a gate violation.
**ID scheme:** screens `VOY-UIUX-F-11-<nn>`; acceptance `AC-11-<nnn>`.
**Evidence base (verified 2026-12-15):** `apps/workspaces/api.py` + models, `apps/dashboard_builder/api.py` + `models.py`, `view-workspaces.ts`, `view-dashboards.ts` + `view-dashboards-editor.ts`, `dashboard/src/components/` (saas-sidebar, voyant-chart, voyant-data-table, voyant-metric-card, voyant-pivot-table, voyant-graph-view, voyant-monaco-editor), `apps/core/routing.py`, `docs/plans/2026-12-08-VOYANT-V5-OPEN-PALANTIR-MASTER-PLAN.md` (M3.b).
**Shell note:** mocks show the spec shell (nav + canvas + right **agent rail**, `10-FLOWS §10`); the dashboard ships `<saas-sidebar>` today. Live routes: `/admin/dashboards`, `/admin/workspaces` (`dashboard/src/main.ts`).

## 1. VOY-UIUX-F-11-01 — Workspaces (spaces, members, assets, activity)

**Status:** live UI (`view-workspaces.ts`: list + detail tabs overview/members/assets/comments/activity) bound to verified `/workspaces/*` routes.
**Compliance:** ISO/IEC/IEEE 29148:2018 · ISO 9241-11 · ISO 9241-210 · ISO/IEC 25010:2023 · WCAG 2.2 AA

### 1.1 Purpose + user stories
1. Team lead: create a workspace, invite members with roles (owner/admin/member/viewer), and see all team assets in one place.
2. Analyst: pin dashboards, datasets, pipelines, models, and queries as assets (live asset types) and discuss them in comments.
3. Auditor: read the activity tab to see who changed what and when (feed for `/admin/audit`).
4. Agent: draft workspace content (comment, asset summary) but never manage membership.
5. New member: understand the workspace's purpose from the overview tab within one screen.

### 1.1a DUAL-DRIVE (VOY-UIUX-D-01) — agent lane / human lane / meeting points

| Lane | Surface on this screen | Powers | Limits |
|---|---|---|---|
| Agent-driven | Agent rail (region C) via `/mcp-gateway` — LLM (configurable, System Settings); inbox `needs-you` items | read tools `voyant.search`, `voyant.sql`, `voyant.kpi`, `voyant.status`; drafts comments, asset summaries and membership *suggestions* rendered `◔ pending` | never manages membership, never deletes workspaces (§1.8); comment/asset writes are approval-required (J2); unpermitted tools are invisible (fail-closed); **REJECT-SELF** — the agent never approves its own drafts (AC-AG-003) |
| Human-driven | Tabs canvas + tool-sheet: `+ Workspace`, `+ Invite`, `Add asset`, comment thread, activity tab | author the identical artifacts directly; invite/remove members (owner/admin), pin assets, approve/amend/reject agent drafts, delete workspace (owner + typed confirm) | every agent draft still passes the approval gate before it becomes a real row; tenant binding `JWT ↔ X-Tenant-ID` mismatch is a hard 403 (§1.7) |

**Where the lanes meet:** (1) **approval gate** — an agent-drafted comment or asset lands in the Approvals
Inbox (screen 14) as `◔ pending`; only the human decision runs `POST /workspaces/{id}/…` and creates the
row; (2) **shared receipts** — both lanes write the same receipt shape (audit row + activity row +
before/after) into the one ledger (screen 15). Parity is verifiable: an approved agent comment is
indistinguishable from a manual one (AC-11-004).

### 1.2 Annotated mock — canvas: workspace detail
```
┌────────────────────────────────────────────────────────────────────┐
│ A Shell nav   Workspaces ▸ "Ops Core"    [+ Invite][Add asset]      │
│ ┌───────┐ ┌────────────────────────────────────┐ ┌──────────────┐ │
│ │nav …  │ │ B tabs: (•)Overview ( )Members      │ │ C Agent rail │ │
│ │Worksp.│ │   ( )Assets ( )Comments ( )Activity │ │ "Summarize   │ │
│ │Dashb. │ │ D overview: purpose text · stats     │ │  this week's │ │
│ │       │ │  (5 assets · 4 members · 12 events) │ │  activity"   │ │
│ │       │ │ Members:  owner ● admin ● member ●   │ │              │ │
│ │       │ │  viewer ○   (glyph + role text)      │ │ [Approve]    │ │
│ │       │ │ Assets:  [dashboard] ops-kpis         │ │ [Draft ▾]    │ │
│ │       │ │          [dataset] sales_fact [query] │ │              │ │
│ │       │ │ E comments thread + @mentions         │ │              │ │
│ └───────┘ └────────────────────────────────────┘ └──────────────┘ │
└────────────────────────────────────────────────────────────────────┘
```

### 1.3 Layout regions (→ tokens)
| Region | Content | Tokens |
|---|---|---|
| A Header | invite, add asset | `theme.light.surface-card`, `radius.md` |
| B Tabs | overview/members/assets/comments/activity | `motion.easing.standard`, `theme.light.border` |
| D Detail body | stats, members, assets | `layout.table-row-height`, `typography.family.mono` |
| E Comments | thread + mentions | `theme.light.surface-elevated`, `shadow.md` |
| C Agent rail | summaries, drafts | `shadow.glass`, `layout.detail-panel-width` |

### 1.4 Buttons & controls + forms & fields
`+ Workspace` (name, description, visibility) · `+ Invite` (user, role ∈ {owner, admin, member, viewer} — live model) · `Add asset` (type ∈ {dashboard, dataset, pipeline, model, query} — live model) · `Edit`/`Delete` workspace (typed confirm) · comments: `Post` (`POST /workspaces/{id}/comments`), `Edit`/`Delete` comment (`PUT|DELETE /workspaces/{id}/comments/{comment_id}`) · member removal (`DELETE /workspaces/{id}/members/{user_id}`).

### 1.5 State matrix (all 9 states, fail-closed)
| State | Rendering |
|---|---|
| empty | "No workspaces yet" + `+ Workspace`; empty tabs state per tab ("no assets pinned yet") |
| loading | skeleton rows (`theme.light.surface-input`) |
| denied 401/403 | hard denial card with `require_permission` reason; never an empty list |
| degraded (workspace store down) | banner "workspace data unavailable" + `◆ unknown` stats — never `0` (fail-closed honesty) |
| partial-data | e.g. overview OK, activity failing → per-tab `◔ partial` + retry |
| pending-approval | agent-drafted comments/assets carry `◔ pending` until approved (J2) |
| conflict | comment edit collision → diff + reload; membership change race → banner |
| offline | cached tabs + timestamp; all writes disabled |
| long-text/i18n | workspace names ellipsize 2 lines + tooltip; comment text wraps; ES-EC/EN |

### 1.6 Interactions + keyboard
Tab switch via `←/→` · `n` new workspace · `i` invite · `c` comment box · `Esc` close (`voyant:escape`, real `dashboard/src/lib/keyboard.ts`) · `?` help overlay · `⌘1…⌘5` global nav (real defaults) · arrows navigate tables. Every write toasts the audit action (`zIndex.toast`).

### 1.7 Permission & tenant matrix
| Action | Owner | Admin | Member | Viewer | Agent |
|---|---|---|---|---|---|
| Read workspace | ✔ | ✔ | ✔ | ✔ | ✔ (read tools) |
| Invite/remove members | ✔ | ✔ | ✖ | ✖ | ✖ |
| Add/edit assets | ✔ | ✔ | ✔ | ✖ | approval-required |
| Comment | ✔ | ✔ | ✔ | ✔ | approval-required (draft) |
| Delete workspace | ✔ | ✖ | ✖ | ✖ | ✖ |

Tenant binding: `tenant_id` per request; JWT↔`X-Tenant-ID` mismatch → 403 hard denial.

### 1.8 AGENT CONTRACT
- **Tools (verified names in `apps/mcp`):** `voyant.search`, `voyant.sql`, `voyant.kpi`, `voyant.status`. Discovery permission-filtered (`GET /v1/mcp-gateway/tools/list`); unpermitted tools are **not rendered**.
- **Approval-required:** comment posts, asset creation, any membership suggestion (→ Approvals Inbox, `09 §3`).
- **Forbidden:** agent managing membership or deleting workspaces; posting comments without approval; fabricating activity events.

### 1.9 API bindings (verified live — `/v1` prefix)
`POST|GET /workspaces` · `GET|PUT|DELETE /workspaces/{id}` · `GET|POST /workspaces/{id}/members`, `DELETE /workspaces/{id}/members/{user_id}` · `GET|POST /workspaces/{id}/assets` · `GET|POST /workspaces/{id}/comments`, `PUT|DELETE /workspaces/{id}/comments/{comment_id}` · `GET /workspaces/{id}/activity`. Roles: owner/admin/member/viewer; asset types: dashboard/dataset/pipeline/model/query (live models).

### 1.10 Palantir traceability — `VOY-DESIGN-08 §4`
Parity: Workshop publishing/versioning (publish vs save, history, revert) → workspace assets + `/versioning` snapshots; Viewer/Editor roles + Check access → our 4-role matrix (live); cross-app interactivity (pairing, drag-drop, commands) `spec-only`. *Differ:* workspaces are the **collaboration + approval substrate for agents** (drafts, comments, receipts) — Palantir's app spaces assume human teams; ours must also constrain the operator (the agent).
**`08 §8` must-clone numbers this screen implements:** **#7** Branch → Proposal → Checks → Merge (agent draft → human review → merge into the workspace record) and **#11** publishing/versioning + changelog diffs (workspace assets snapshotted via `/versioning`). `research/leading-systems-benchmark.md` register: see the §2.10 block (the file-level peer row is the screen-11 BI row, status `partial`).

### 1.11 Flows — `VOY-DESIGN-10 J2` + Mermaid
```mermaid
flowchart LR
  AG[Agent drafts comment or asset via gateway] --> B[Approvals Inbox 14]
  B -->|approve| C[POST workspace comment or asset]
  B -->|reject| E[Draft stays in record]
  H[Tool-sheet + Workspace or + Invite or Add asset] --> M{Role check per 1.7}
  M -->|allowed| W[Write via /v1/workspaces routes]
  M -->|denied| X[Hard 403 card - fail-closed]
  W --> R[Receipt + activity row - ledger 15]
  C --> R
  D[Delete workspace or remove member - human-only + typed confirm] --> R
  Z[Workspace store down] --> Y[Banner + unknown stats - fail-closed]
```

### 1.12 Accessibility (WCAG 2.2 AA)
Roles/status `● ○ ◌ ▲` glyphs + text (never color alone); tabs use `aria-selected` (in live code); comment threads use list semantics; focus ring `border.width.focus-ring`; contrast ≥4.5:1 on `text-primary/text-secondary`; drawers trap + restore focus.

### 1.13 Telemetry + acceptance criteria
Telemetry: `ws_created`, `ws_members_by_role{role}`, `ws_asset_adds{type}`, `ws_comment_posts`, `ws_activity_rows`.
- **AC-11-001** Every row/asset/comment renders exactly what the API returned; no client-invented events.
- **AC-11-002** Role-based affordances match §1.7 and are enforced server-side; hidden ≠ trusted.
- **AC-11-003** Degraded workspace store shows `◆ unknown` stats, never zeros.
- **AC-11-004** Agent-originated writes require approval and appear in `/admin/audit`.

## 2. VOY-UIUX-F-11-02 — Dashboards Builder (12-col grid + widgets)

**Status:** live UI (`view-dashboards.ts` list + `view-dashboards-editor.ts` editor: 12-col grid, drag-drop palette, config slide-over, WS auto-refresh) bound to verified `/dashboards/*` routes. **Three verified gaps are disclosed below** (export route, WS route, palette/type mismatch).
**Compliance:** ISO/IEC/IEEE 29148:2018 · ISO 9241-11 · ISO 9241-210 · ISO/IEC 25010:2023 · WCAG 2.2 AA

### 2.1 Purpose + user stories
1. Analyst: compose a dashboard on the 12-column grid from a widget palette and wire data per widget.
2. Operator: publish (draft → published → archived — live `Dashboard.Status`) and share a deep link.
3. Agent: propose a dashboard (or a widget config) from a prompt; a human reviews before publish (J8 sourced figures).
4. Auditor: inspect widget configs and dashboard version state as evidence.
5. New user: build a first dashboard from the empty state with a working template.

### 2.1a DUAL-DRIVE (VOY-UIUX-D-01) — agent lane / human lane / meeting points

| Lane | Surface on this screen | Powers | Limits |
|---|---|---|---|
| Agent-driven | Agent rail (region C) via `/mcp-gateway` — LLM (configurable, System Settings): `voyant.sql`, `voyant.kpi`, `voyant.kpi_templates.render`, `voyant.search`, `voyant.tables.list`, `voyant.artifact` | proposes a whole dashboard or widget configs from a prompt (J8, every figure sourced); renders candidate KPIs for review | widget creation/config edits are approval-required (§2.8); **never switches a dashboard to `published`** (human-only transition); never writes a widget without a backing query; never fabricates chart data client-side; REJECT-SELF (AC-AG-003) |
| Human-driven | Palette drag-drop + keyboard insert, config slide-over (E), `Save` / `Publish` / `Archive` / `Duplicate`, export menu | author the identical dashboard artifacts directly; run the draft → published → archived lifecycle (`Dashboard.Status`); share deep links | publish is a confirmed step — never autosave-to-published; export is `spec-only` until the route ships (§2.9) and must fail honestly (AC-11-007) |

**Where the lanes meet:** (1) **approval gate** — agent-proposed widgets/configs render `◔ pending` and only
a human `Publish` (owner/admin, §2.7) commits the board; (2) **shared receipts** — save/publish/archive from
both lanes write the same receipt (audit + activity + version state) into screen 15; undo of a publish is a
status-revert receipt, never an edit of history (J2).

### 2.2 Annotated mock — canvas: editor
```
┌────────────────────────────────────────────────────────────────────┐
│ A Shell nav   Dashboards ▸ "Ops KPIs" [Preview][Publish][Export ▾]  │
│ ┌───────┐ ┌────────────────────────────────────┐ ┌──────────────┐ │
│ │nav …  │ │ B palette: [chart][table][kpi]      │ │ C Agent rail │ │
│ │Worksp.│ │   [text][iframe] + saved widgets     │ │ "Add a KPI   │ │
│ │Dashb. │ │ D 12-col grid canvas (drag-drop)      │ │  card from   │ │
│ │       │ │  ┌─────────────┬──────────────┐      │ │  kpi template│ │
│ │       │ │  │ voyant-chart│ metric-card  │      │ │  revenue?"   │ │
│ │       │ │  │ (span 7)    │ (span 5)     │      │ │              │ │
│ │       │ │  ├─────────────┴──────────────┤      │ │ [Approve]    │ │
│ │       │ │  │ voyant-data-table (span 12)│      │ │ [Preview ▾]  │ │
│ │       │ │  └─────────────────────────────┘      │ │              │ │
│ │       │ │ E config slide-over: data source,      │ │              │ │
│ │       │ │   query, filters, sizing, JSON view    │ │              │ │
│ └───────┘ └────────────────────────────────────┘ └──────────────┘ │
└────────────────────────────────────────────────────────────────────┘
```

### 2.3 Layout regions (→ tokens)
| Region | Content | Tokens |
|---|---|---|
| A Header | preview, publish, export menu | `theme.light.surface-card`, `radius.md` |
| B Widget palette | drag sources (live 5 UI types, backend 13 — §2.9 gap) | `theme.light.surface-elevated`, `shadow.md` |
| D 12-col grid canvas | `position_x/y/width/height/order/visible` (live fields) | `layout.content-max`, `spacing.4`, `motion.duration.fast` |
| E Config slide-over | data source, query, filters, sizing, JSON | `layout.detail-panel-width`, `voyant-monaco-editor` |
| C Agent rail | build proposals + approvals | `shadow.glass` |

### 2.4 Buttons & controls + forms & fields
`+ Widget` (drag to grid; type from palette) · per-widget `Edit` (config: data source, SQL/query ref, filters, title, span/height) · `Reorder` (`POST /dashboards/{id}/widgets/reorder`) · `Hide/Show` (`visible` field) · `Delete widget` (typed confirm) · dashboard: `Save` vs `Publish` (status draft→published — Palantir save/publish semantics, `08 §4`; agent-authored publish = REJECT-SELF gate, VOY-11-904) · `Archive` · `Duplicate` · `Export` menu (PDF/PNG) — every export routes through **21's governed outbound export contract** (masking + expiry + usage audit, O-31; the shared executor is `spec-only · gap`, named once in 21) and **see gap: `POST /dashboards/{id}/export` is called by the UI but not registered in the backend**.

### 2.5 State matrix
| State | Rendering |
|---|---|
| empty | "No widgets yet — drag from the palette" + template button |
| loading | grid skeleton (`motion.duration.slow`) |
| denied 401/403 | hard denial card with reason; never a blank canvas implying success |
| degraded (query engine down) | widgets show `◆ data unavailable` + last-known timestamp; **no fabricated sample data** |
| partial-data | some widgets fail → per-widget error tile + retry; grid stays usable |
| pending-approval | agent-proposed widgets/configs show `◔ pending` before publish |
| conflict | concurrent edit (two editors) → diff banner + reload (optimistic lock) |
| offline | cached draft read-only; publish/export disabled |
| long-text/i18n | widget titles ellipsize 1 line + tooltip; long SQL scrolls in mono editor; ES-EC/EN |

### 2.6 Interactions + keyboard
Drag-drop widgets (keyboard alternative: `+` add, arrows move, `Shift+arrows` resize) · `Esc` close slide-over (`voyant:escape`) · `⌘Z`/`⌘⇧Z` undo/redo (`spec-only`) · `p` preview · `s` save · `⌘K` palette · `?` help. Publish is a confirmed step (never autosave-to-published).

### 2.7 Permission & tenant matrix
| Action | Workspace owner/admin | Member | Viewer | Agent |
|---|---|---|---|---|
| Read dashboard | ✔ | ✔ | ✔ | ✔ (read tools) |
| Edit widgets/config | ✔ | ✔ | ✖ | approval-required |
| Publish / archive | ✔ | ✖ | ✖ | ✖ (human-only transition; agent-authored publish = REJECT-SELF gate — VOY-11-904) |
| Export (PDF/PNG, routed via 21) | ✔ | ✔ | ✔ | request |
| Delete dashboard | ✔ + typed confirm | ✖ | ✖ | ✖ |

### 2.8 AGENT CONTRACT
- **Tools (verified):** `voyant.sql`, `voyant.kpi`, `voyant.kpi_templates.render`, `voyant.search`, `voyant.tables.list`, `voyant.artifact`.
- **Approval-required:** widget creation, config edits, publishing (→ Approvals Inbox).
- **Forbidden:** agent switching a dashboard to `published`; writing widgets without backing queries; fabricating chart data client-side.

### 2.9 API bindings (verified live)
`POST|GET /dashboards` · `GET|PUT|DELETE /dashboards/{id}` · `POST|GET /dashboards/{id}/widgets` · `GET|PUT|DELETE /dashboards/widgets/{widget_id}` · `POST /dashboards/{id}/widgets/reorder`. Models: `Dashboard.Status` draft/published/archived; `Widget.WidgetType` 13 choices (chart_bar, chart_line, chart_pie, chart_area, chart_scatter, table, metric, kpi, text, iframe, map, heatmap, custom); 12-col grid fields position_x/y/width/height/order/visible; `config` JSON.
**Verified gaps (disclosed, not designed away):** (1) the UI calls `POST /dashboards/{id}/export` but **no such route is registered** in the backend — export is `spec-only` until the route ships; (2) the editor expects `WS /ws/dashboards` auto-refresh but `apps/core/routing.py` routes only `/ws/ontology|jobs|agents|scraper` — live refresh must ride `WS /ws/jobs` or poll; (3) the UI palette offers 5 types (chart/table/kpi/text/iframe) vs the backend's 13 `WidgetType` values — full-type editing is `spec-only (M3)`.

### 2.10 Palantir traceability — `VOY-DESIGN-08 §4`
Parity: Workshop module editor (layout sidebar + canvas + widget config w/ JSON view) ✔ our palette + grid + JSON slide-over; publish vs save semantics ✔ (status model); Contour dashboards (cross-filtering, parameters, fullscreen, PDF export) → cross-filter + parameters `spec-only`, export `spec-only` (route gap above); Quiver embeds → iframe widget ✔ live type. *Differ:* agents co-author dashboards under approval gates, and every figure rendered must carry provenance badges (F-09-05) — Palantir has no platform-wide sourcing contract.
**`08 §8` must-clone numbers this screen implements:** **#9** variable-mediated widget wiring + filter variables (widget ↔ query ↔ filter wiring in the config slide-over, filter vars `spec-only (M3)`) and **#11** publishing/versioning + changelog diffs (save vs publish semantics on the live `Dashboard.Status` model).
**`research/leading-systems-benchmark.md` register (both anchors):** §2.1 rows — "Genie / AI/BI (NL → viz, Genie Code, scheduled AI tasks)" = `partial` (our agent sheet + `voyant.kpi_templates.render`; no scheduled NL analytics), "Dashboards: comments, alerts, schedules" = `partial` (widget set + comments live via `04` threads; widget alerts `spec-only · gap`); §2.2 peer capability class — "BI dashboards, widget grid, NL→viz — Power BI/Tableau-class" → screen 11 = `partial`, honesty note: widget alerts `spec-only · gap`, export route unregistered (§2.9 gap 1), palette/backend type mismatch disclosed (§2.9 gap 3). **Where we exceed (true today):** every agent-authored board is approval-gated and receipted (REJECT-SELF enforced) and every figure carries a provenance badge — no peer BI surface couples NL→viz with an approval gate + shared receipts [inferred] from the §2 register.

### 2.11 Flows — `VOY-DESIGN-10 J8` + Mermaid
```mermaid
flowchart LR
  A[Human prompt - build ops KPIs board] --> B[Agent plan widgets + queries via gateway]
  B --> C[POST dashboards + widgets - approval-gated]
  C --> D[Preview each figure with source badge]
  D --> P{Human publish decision - human-only}
  P -->|approve| Q[Publish via PUT dashboards id - share link]
  P -->|reject| Z1[Draft stays pending in record]
  T[Tool-sheet Save or Preview or Duplicate] --> G[Widget CRUD + reorder via /v1/dashboards]
  G --> R[Receipt + activity - ledger 15]
  Q --> R
  E{Export requested} -->|route missing| X[Export unavailable - honest error - fail-closed]
  E -->|route present| X2[PDF or PNG export via 21 - masking + expiry + usage audit]
  Y[Query engine down] --> F[Widget data unavailable - fail-closed - no fabricated data]
  WA[Widget alert - metric threshold + window] --> WAP[Agent proposes alert - pending]
  WAP --> WAG{Human enable - human-only}
  WAG -->|enable| WAT[Armed - breach routes to topic 10 then notification - receipt]
  WAG -->|reject| WAZ[Proposal kept in record]
  NB[Notebook cells published 32] --> NBB{Live binding to dashboard 11}
  NBB -->|engine missing - fail-closed| NBS[Binding note - spec-only gap]
  NBB -->|bound| NBW[Cells render as widgets]
```

**Dual-lane sequence diagrams (parity — same artifact, same receipt shape):**

Agent lane (flagship agent-driven interaction):
```mermaid
sequenceDiagram
  actor H as Human Analyst
  participant A as Agent — LLM (configurable, System Settings)
  participant G as MCP gateway
  participant S as Screen 11 builder
  participant L as Receipts ledger 15
  H->>A: build ops KPIs board from sales_fact
  A->>G: voyant.sql + voyant.kpi_templates.render
  G-->>A: query results + KPI render with source refs
  A->>S: dashboard + widget proposal - pending-approval
  Note over A,H: REJECT-SELF — the agent can never approve its own widgets or publish
  H->>S: Approve widgets then Publish - human-only transition
  S->>L: dashboard.published receipt - before/after + lineage
  Note over L: undo = status-revert receipt - forward-only ledger
```

Human lane (parity):
```mermaid
sequenceDiagram
  actor H as Human Analyst
  participant S as Screen 11 builder
  participant G as Dashboards API
  participant L as Receipts ledger 15
  H->>S: tool-sheet + Widget - same widget schema as agent proposals
  H->>S: configure query + span + filters - JSON view
  H->>G: POST dashboards id widgets
  G-->>S: widget record - live WidgetType
  H->>S: Publish - human-only confirmed step
  S->>L: dashboard.published receipt - same shape as agent lane
  Note over S: undo = status-revert receipt - forward-only ledger
```

Lane rule (F-11-02): both lanes produce the identical widget/dashboard artifact schema and receipt
shape (`17 §1.1` parity); only the actor field differs. Publish/archive stay human-only in both lanes.

### 2.12 Accessibility (WCAG 2.2 AA)
Grid widgets keyboard-movable (not drag-only); widget error tiles carry `▲ error` glyph + text; config form uses real labels + `aria-describedby`; slide-over traps focus and restores it; charts expose data tables as text alternatives (`voyant-data-table` fallback); 200% zoom without loss.

### 2.13 Telemetry + acceptance criteria
Telemetry: `dash_widgets_per_dashboard`, `dash_widget_type_usage{type}`, `dash_publish_events`, `dash_export_attempts{format,outcome}`, `dash_edit_conflicts`.
- **AC-11-005** Every widget binds to a real `/dashboards` widget record; the editor never invents server state.
- **AC-11-006** Publish/archive transitions call only `PUT /dashboards/{id}`; the UI never implies a separate publish route exists.
- **AC-11-007** Export attempts against the missing route surface an honest "export unavailable" error, not a fake success.
- **AC-11-008** Auto-refresh degrades to polling with a stated interval when `WS /ws/dashboards` is absent; the UI never claims a live socket it does not have.

## 3. VOY-UIUX-F-11-03 — Widget Library (Workshop-parity, 10 widgets)

**Status:** `spec-only (M3)` curated widget set per master plan M3.b ("10 excellent widgets + render hints"; no widget-count race — `08 §4` SIMPLIFY decision). Live renderers already exist for several families (`voyant-chart`, `voyant-data-table`, `voyant-metric-card`, `voyant-pivot-table`, `voyant-graph-view`) and the live `WidgetType` model covers 13 coarse types; the 10 widgets below are the **product vocabulary** the builder exposes, each mapping onto live types/config where possible.
**Cross-reference:** `docs/plans/2026-12-08-VOYANT-V5-OPEN-PALANTIR-MASTER-PLAN.md` line ~282 lists a different 10-widget "no-code builder v1" set (table, chart, KPI, form, filter, markdown, iframe/embed, map, timeline, counter) — that list is a v1 subset; this spec's set (brief-mandated, benchmark §4 parity) supersedes it for M3.b.
**Compliance:** ISO/IEC/IEEE 29148:2018 · ISO 9241-11 · ISO 9241-210 · ISO/IEC 25010:2023 · WCAG 2.2 AA

### 3.1 Purpose + user stories
1. Builder: pick from exactly 10 excellent widgets, each with a clear config surface and render hints — depth over breadth.
2. Analyst: Object Table + Pivot cover 80% of ops analysis without leaving the dashboard.
3. Operator: Inline Action Form writes back through governed actions (J2 receipts), never raw DB writes.
4. Agent: Embedded agent widget answers with sourced figures (J8) inline on the board.
5. Auditor: every action widget's writes are approval-gated and receipted.

### 3.1a DUAL-DRIVE (VOY-UIUX-D-01) — agent lane / human lane / meeting points

| Lane | Surface on this screen | Powers | Limits |
|---|---|---|---|
| Agent-driven | Agent rail guidance + Embedded agent widget (row 10) over `/mcp-gateway` — LLM (configurable, System Settings): `voyant.sql`, `voyant.kpi_templates.render`, `voyant.search`, `voyant.tables.list`, `voyant.lineage` | answers "which widget fits", renders candidate figures with source badges (F-09-05), proposes widget inserts | any insert/config is approval-required (§3.9); never chooses iframe targets or custom JS; never asserts a widget renders data the API did not return; `voyant.sql` is read-only; REJECT-SELF (AC-AG-003) |
| Human-driven | 10-card catalog (D) browse/search, `Insert` (drag or keyboard), `Configure`, `Duplicate`, escape-hatch menu (`custom` / `iframe`) | place and configure all 10 widgets; submit Inline Action Forms when granted; set iframe URLs after typed confirmation | action-form writes traverse `/approvals` + governed actions only — no raw writes (AC-11-011); external iframe URLs are human-only (§3.8) |

**Where the lanes meet:** (1) **approval gate** — agent-inserted widgets and every action-form write queue
in screen 14 before anything lands on the board; (2) **shared receipts** — inserts and write-backs from both
lanes write the same receipt shape into screen 15, and every rendered figure keeps its provenance badge
(F-09-05) regardless of which lane placed it.

### 3.2 The 10-widget catalog (parity `08 §4` Workshop catalog)

| # | Widget | Parity source (`08 §4`) | Config surface | Render hints | Live backing |
|---|---|---|---|---|---|
| 1 | Object Table | Object Table (function-backed columns, inline editing, CSV/Excel export, custom row actions) | object set / SQL, columns (incl. computed), sort, page size, row actions, export | sticky header, mono IDs, row glyph states, virtualized rows | `voyant-data-table`, `WidgetType.table` |
| 2 | Pivot Table | Pivot Table (7 row groupings, time bucketing, totals, cross-filter) | rows, cols, values, aggregation, time bucket, totals | heat ramp `viz` tokens, totals row bold, cross-filter click | `voyant-pivot-table` |
| 3 | XY Chart | XY Chart (layers, function aggregation, time series, segment-by, null handling) | series, x/y fields, aggregation, segment-by, null policy, legend | line/area/bar layers, null gaps not zeros, axis tokens `typography` | `voyant-chart`, `WidgetType.chart_*` |
| 4 | Metric Card | Metric Card (conditional visibility/formatting, sparklines) | value query, delta baseline, format, thresholds, sparkline | big number `typography.size.h2`, `▲▼` delta glyphs + text, sparkline `viz.3` | `voyant-metric-card`, `WidgetType.kpi/metric` |
| 5 | Filter List | Filter List (histograms, type-ahead, linked-object presence) | field, multi/single, histogram on/off, default, linked filter var | checkbox list + count chips, histogram bars `viz.1`, active-state glyph | spec-only widget; filter vars `spec-only (M3)` |
| 6 | Inline Action Form | Inline Action Form (defaults, constraints, live validation, disabled/hidden invalid, CSV bulk, submit events) | action binding, fields, constraints, validation msgs, submit event | inline disabled state `◌`, per-field errors `aria-describedby`, success receipt chip | spec-only (writes route via `/approvals` + governed actions) |
| 7 | Object View | Object View (property list of one selected object) | object set + selection link, property list, sections | definition-list semantics, masked cells `■ redacted` (AEGIS) | spec-only; reads `/governance` masks live |
| 8 | Timeline | Timeline (Action Log Timeline, Edits History) | event source (activity/audit stream), grouping, time axis | vertical rule, glyph per event type, mono timestamps | spec-only; feeds from `GET /workspaces/{id}/activity`, `/admin/audit` |
| 9 | Markdown | Markdown (Header text, Links, docs) | markdown source, style tier | renders headings/links/lists; **no raw HTML**, no inline hex | `WidgetType.text` (live) |
| 10 | Embedded agent | AIP: Chatbot/Analyst (Embedded Module parity) | charter scope, allowed tools, approval policy, default prompt | rail-style thread, tool-call cards, source badges on every figure (F-09-05) | spec-only embed over live `/mcp-gateway` + intent layer |

Escape hatch: `WidgetType.custom` (live) + iframe (live, `WidgetType.iframe`, bidirectional Iframe parity `spec-only`) for everything outside the 10 — no widget-count race.

### 3.3 Annotated mock — canvas: library picker
```
┌────────────────────────────────────────────────────────────────────┐
│ A Shell nav   Widget library      [Search][Escape hatch ▾]          │
│ ┌───────┐ ┌────────────────────────────────────┐ ┌──────────────┐ │
│ │nav …  │ │ B search[_]  family: (•)all          │ │ C Agent rail │ │
│ │Worksp.│ │   ( )data ( )viz ( )input ( )text    │ │ "Which widget│ │
│ │Dashb. │ │ D grid of 10 cards (glyph + name +   │ │  fits a lag  │ │
│ │       │ │   one-line render hint)               │ │  table?"     │ │
│ │       │ │  [Object Table][Pivot][XY Chart]      │ │              │ │
│ │       │ │  [Metric Card][Filter List][Action]   │ │ [Insert ▾]   │ │
│ │       │ │  [Object View][Timeline][Markdown]    │ │              │ │
│ │       │ │  [Embedded agent]                     │ │              │ │
│ └───────┘ │ E detail: config surface + preview    │ └──────────────┘ │
└───────────┴──────────────────────────────────────┴──────────────────┘
```

### 3.4 Layout regions (→ tokens)
| Region | Content | Tokens |
|---|---|---|
| B Search + family filter | 10-card filter | `theme.light.surface-input`, `motion.duration.fast` |
| D Card grid | glyph + name + render hint | `theme.light.surface-card`, `radius.md`, `spacing.4` |
| E Detail | config surface + preview | `layout.detail-panel-width`, `theme.light.surface-elevated` |
| C Agent rail | "which widget fits?" guidance | `shadow.glass` |

### 3.5 Buttons & controls + forms & fields
`Insert` (places widget at grid cursor) · `Preview` (renders with sample or bound data) · `Configure` (opens the config surface per §3.2) · `Duplicate` · Escape-hatch menu (`custom` / `iframe` with typed confirmation for external URLs).

### 3.6 State matrix
| State | Rendering |
|---|---|
| empty | "10 widgets — depth over breadth" explainer + escape-hatch pointer |
| loading | card skeletons |
| denied 401/403 | hard denial card (library read is open to workspace members; insert is role-gated) |
| degraded | previews show `◆ data unavailable`; never fabricated sample data |
| partial-data | some previews fail → per-card `◔ partial` |
| pending-approval | agent-inserted widgets show `◔ pending` (J2) |
| conflict | widget def version bump while configuring → diff + reload |
| offline | library browsable from cache; insert disabled |
| long-text/i18n | hint text wraps 2 lines + tooltip; ES-EC/EN |

### 3.7 Interactions + keyboard
`/` search · arrows navigate cards · `Enter` insert at cursor · `p` preview · `Esc` close · `?` help. Keyboard insert is the required non-drag path (a11y).

### 3.8 Permission & tenant matrix
| Action | Workspace owner/admin | Member | Viewer | Agent |
|---|---|---|---|---|
| Browse library | ✔ | ✔ | ✔ | ✔ (discovery-filtered) |
| Insert/configure widget | ✔ | ✔ | ✖ | approval-required |
| Action-form submits (write-back) | ✔ | ✔ (if granted) | ✖ | approval-required + governed action only |
| Use escape hatch (custom/iframe) | ✔ | ✔ | ✖ | ✖ (iframe external URLs never agent-set) |

### 3.9 AGENT CONTRACT
Tools: `voyant.sql`, `voyant.kpi`, `voyant.kpi_templates.render`, `voyant.search`, `voyant.tables.list`, `voyant.graph`-family via `voyant.lineage`. Approval-required: any widget insert/config; every action-form write. Forbidden: choosing iframe targets; setting custom JS; asserting a widget renders data the API did not return; bypassing action governance with raw SQL write widgets (reads only via `voyant.sql`).

### 3.10 API bindings
Live backing only: `GET|POST /dashboards/{id}/widgets`, `GET|PUT|DELETE /dashboards/widgets/{widget_id}` (`WidgetType` 13 choices; the 10 widgets map onto them per §3.2) · `POST /presets/kpi-templates/{template_name}/render` (Metric Card data) · `POST /sql/query` (table/pivot/chart data) · `GET /workspaces/{id}/activity` (Timeline feed) · `GET /admin/audit` (Timeline feed) · `GET /mcp-gateway/tools/list` (Embedded agent tool discovery, permission-filtered). `spec-only (M3)`: filter variables, inline action execution surface, Object View property panels, timeline widget runtime, embedded-agent widget shell.

### 3.11 Palantir traceability — `VOY-DESIGN-08 §4` + why-we-differ
Workshop widget catalog (60+) → curated 10 + escape hatch (SIMPLIFY decision, master plan "no widget-count race"); each of our 10 names maps to a verified Foundry widget family in §3.2 (parity column). Publishing/versioning ✔ F-11-02. *Differ:* (1) the Embedded agent widget makes the agent a first-class dashboard citizen (Palantir AIP widgets are bolt-ons); (2) every figure widget is bound to the provenance contract (F-09-05) — no number without a source badge; (3) write-back widgets are approval-gated at the platform layer, not the app layer.
**`08 §8` must-clone numbers this library implements:** **#2** Standard/Configured Object Views × Full/Panel form factors (auto-rendered families `voyant-chart`/`voyant-data-table`/`voyant-pivot-table` + low-code config surfaces per §3.2) and **#12** typed agent tool picker + confirm-before-write + citations (Embedded agent widget: scoped tool set from `GET /mcp-gateway/tools/list`, approval before every write, source badges on every figure). `research/leading-systems-benchmark.md` honesty note: the widget catalog is the file's screen-11 peer row (`partial`); insert/config parity for the five spec-only widgets (rows 5–8, 10) is `spec-only (M3)` and must never render as shipped.

### 3.12 Flows — `VOY-DESIGN-10 J8` + Mermaid
```mermaid
flowchart LR
  A[Builder picks widget from 10-card catalog] --> B[Config surface per 3.2]
  B --> C{Write-back}
  C -->|no| D[Render + source badges per F-09-05]
  C -->|yes Action Form| E[Governed action via /approvals 14]
  E --> R[Write receipt - ledger 15]
  D --> F[Insert to builder - then human-only publish F-11-02]
  I[Agent proposes widget via gateway] --> J{Human approve insert}
  J -->|approve| G[Insert at grid cursor - same widget schema]
  J -->|reject| K[Proposal stays pending in record]
  G --> R
  N[Escape hatch custom or iframe] --> L{External URL}
  L -->|yes| M[Typed confirm - human-only - agent never sets iframe targets]
  L -->|no| G
  V[Preview data unavailable] --> W[Partial or degraded tile - fail-closed]
```

### 3.13 Accessibility (WCAG 2.2 AA)
Every widget card carries name + render hint as text (icon never sole carrier); charts/table pivots expose text data alternatives; form errors associate via `aria-describedby`; action success/failure uses glyph + text (`● ▲`); keyboard insert path mandatory; focus ring `border.width.focus-ring`; 200% zoom without loss.

### 3.14 Telemetry + acceptance criteria
Telemetry: `widget_inserts{type}`, `widget_render_latency{type}`, `widget_action_submits{outcome}`, `widget_escape_hatch_usage`, `widget_badge_coverage` (target 100%).
- **AC-11-009** The library exposes exactly these 10 widgets; escape-hatch types are visually and semantically distinct.
- **AC-11-010** Each widget's config surface matches its §3.2 row (no undocumented fields).
- **AC-11-011** Action Form writes traverse `/approvals` + governed actions; no widget writes raw data.
- **AC-11-012** Figure widgets render `unsourced`/`redacted` states per F-09-05 contract — never fake data.
- **AC-11-013** Keyboard-only insertion and configuration reaches the same result as drag-drop.

## 4. Cross-screen register — verified vs spec-only (this file)

| Capability | Binding | Status |
|---|---|---|
| Workspaces CRUD + members + assets + comments + activity | `/v1/workspaces/*` (verified) | live UI |
| Dashboards CRUD + widgets + reorder | `/v1/dashboards/*` (verified) | live UI |
| 13 `WidgetType` values + 12-col grid model | `apps/dashboard_builder/models.py` | live model |
| UI palette (5 types) vs 13 backend types | — | disclosed mismatch; full-type editing spec-only |
| `POST /dashboards/{id}/export` (PDF/PNG) | called by UI, **route unregistered** | spec-only until route ships; when it ships it routes through 21's governed export contract (O-31) — this screen defines no export contract of its own |
| `WS /ws/dashboards` auto-refresh | not routed (`routing.py`: `/ws/ontology|jobs|agents|scraper`) | spec-only; poll fallback live |
| 10-widget Workshop-parity set + render hints | maps onto live types; filter/action/object-view/timeline/embed spec-only | spec-only (M3) |
| Cross-filter + parameters (Contour parity) | none | spec-only |
| Provenance badges on figures | evidence APIs live (F-09-05) | spec-only contract |
| Widget-level alerts (metric threshold → topic 10 → notification) | none (widget alerts MISSING per §2.1 register row) | spec-only · gap (§4.1) |
| Notebook→dashboard live binding (32 → 11) | none (binding engine unverified) | spec-only · gap (§4.1) |

### 4.1 Widget alerts + notebook→dashboard binding (additive 2026-12-16)

- **VOY-11-901** A widget-level alert shall carry metric + threshold + window bound to its widget and route a breach to topic 10 → notification; the agent may draft it, but **enabling is human-only** (REJECT-SELF — hidden affordance + fail-closed DENY, parity AC-11-004).
- **VOY-11-902** Every widget-alert create/enable/edit shall write a receipt (undo = new inverse receipt); a draft alert never renders as `ARMED`.
- **VOY-11-903** The notebook→dashboard binding note (32 → 11 live-binding) shall render on bound widgets and the binding engine shall be labeled `spec-only · gap` end-to-end — no affordance may imply a live binding engine; both lanes may propose a binding, but **committing it is human-only** (REJECT-SELF).
- **AC-11-901** The widget-alert config renders metric, threshold, window and route (topic 10 → notification) exactly as recorded; the agent proposal state `◔ pending` never renders as enabled.
- **AC-11-902** Enable is human-only: the proposing agent's affordance is hidden and the service refuses fail-closed with a denial receipt (REJECT-SELF enforced twice).
- **AC-11-903** Bound-notebook widgets state the source notebook + binding id and label the binding engine `spec-only · gap`; a missing binding feed renders `unknown`, never a fake live binding.

**Benchmark cite** — `research/leading-systems-benchmark.md` §2.1 row "Dashboards: comments, alerts,
schedules" — `partial` ("widget alerts MISSING → Widget-level alerting → 10 topics") — this block is
its spec of record; alerts flow through the screen-10 topics pipeline (dual-drive: agent proposes,
human enables). **Honesty:** widget alerts and the notebook binding engine have **no verified
backend** — both `spec-only · gap`; mockup figures `[unverified]`.

### 4.2 Artifact ownership, publish gate, export routing & distribution (adjudication `research/2026-12-16-overlap-adjudication.md` O-39/O-31 · Databricks + MotherDuck matches)

- **Ownership (O-39).** This screen owns the **dashboard artifact + the publish gate** (notebook cells = 32, saved queries = 03). The 32→11 link is **one-directional**: a notebook converts into a dashboard artifact; there is no 11→32 convert affordance anywhere. VOY-11-903's binding note stays a display contract — never a second artifact store.
- **VOY-11-904** Agent-authored dashboard publish shall be a REJECT-SELF gate enforced twice: the `Publish` affordance is hidden from the agent author AND the service refuses the agent's publish attempt fail-closed with a denial receipt. A human owner/admin publishes with typed confirm; never autosave-to-published. | AC-11-904
- **Export routing (O-31).** Every dashboard export (PDF/PNG/CSV) routes through **screen 21's governed outbound export contract** (masking + expiry + usage audit). The shared export executor is `spec-only · gap` and its definition lives once — in 21. This screen never ships its own masking/expiry/audit semantics.
- **VOY-11-905** Schedule / subscribe / embed (Databricks match) shall exist for published dashboards: schedule rows are **summaries of 19's schedule artifact** — deep link to 19 + the same gap string (unattended firing is a `schedule_registration` approval item per the §5 queue enum, `spec-only · gap` until the enum ships); subscriptions are per-user and receipted; embeds use governed tokens and human-only external recipients. Both lanes may draft a schedule/subscribe/embed — enabling is human-only (REJECT-SELF). | AC-11-905
- **VOY-11-906** All widgets of a board read through ONE shared result cache with a stated freshness; each widget renders cache age and `stale`/`unavailable` per N-02 (`09 §8`) — stale never green, unknown never `0`. | AC-11-906
- **VOY-11-907** Share dialog = **Grant-on-Save** (MotherDuck adoption, `research/2026-12-16-exceeds-register.md` §4.1): the dialog enumerates exactly the grants that saving will write (principal · role · scope) and writes them as receipts at save time; nothing is shared before save; every grant row deep-links to 15. An agent may propose a share, never apply it (REJECT-SELF). | AC-11-907

**Gaps found while verifying:** (1) `POST /dashboards/{id}/export` is referenced in `view-dashboards-editor.ts` but absent from `apps/dashboard_builder/api.py` — implementation must register it or drop the call; (2) `/ws/dashboards` is not in `apps/core/routing.py` despite the editor's WS auto-refresh; (3) palette/backend type-count mismatch (5 vs 13); (4) the master plan's line-282 widget list differs from the brief-mandated 10 (recorded in §3 cross-reference, brief set is authoritative for M3.b); (5) widget-level alerts and the notebook→dashboard binding engine have no verified backend — `spec-only · gap` (§4.1).
