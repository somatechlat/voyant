# VOY-UIUX-F-09 — Governance, Audit & Lineage Console

**Compliance:** ISO/IEC/IEEE 29148:2018 · ISO 9241-11 · ISO 9241-210 · ISO/IEC 25010:2023 · WCAG 2.2 AA **Status:** Specification of record for the governance-family screens. Live surfaces bind to verified routes only; forward surfaces are tagged `spec-only`. Doc-truth: nothing here invents an endpoint or a shipped UI. **Parent docs:** `docs/design/08-PALANTIR-BENCHMARK.md` (§3 lineage/health, §7 markings/audit) · `docs/design/09-AGENTIC-ADMIN.md` (fail-closed §8) · `docs/design/10-FLOWS.md` (J2, J5, J8). **Tokens:** every visual constant is a name from `docs/design/tokens/voyant-tokens.json` (`theme.*`, `spacing.*`, `radius.*`, `motion.*`, `layout.*`, `typography.*`, `viz.*`) — raw hex is a gate violation. **ID scheme:** screens `VOY-UIUX-F-09-<nn>`; acceptance `AC-09-<nnn>`. **Evidence base (verified 2026-12-15):** `apps/core/api.py`; `apps/governance/api*.py` + `enforcement*.py` (AEGIS); `apps/lineage/*`; `apps/admin_panel/api_ontology.py`; `apps/mcp/*` (tool names); `view-governance.ts`, `view-audit.ts`. **Shell note:** mocks show the spec shell (nav + canvas + right **agent rail**, `10-FLOWS §10`); the dashboard ships `<saas-sidebar>` today.


## 1. VOY-UIUX-F-09-01 — Governance Hub (policies / RLS / masking / quotas)

**Status:** live (tabs Policies · Contracts · Quotas · Catalog · Lineage ship in `view-governance.ts`). AEGIS layer editors (RLS, column masks, cell security, classifications, ABAC) are **API-live, UI `spec-only`** — the routes below are verified; no UI calls them yet. **Compliance:** ISO/IEC/IEEE 29148:2018 · ISO 9241-11 · ISO 9241-210 · ISO/IEC 25010:2023 · WCAG 2.2 AA

### 1.0 DUAL-DRIVE (VOY-UIUX-D-01) — agent lane / human lane / meeting points

*Module-wide for F-09-01…F-09-05 — derived from each sub-screen's AGENT CONTRACT (§1.8, §2.8, §3.9, §4.8, §5.8) and permission matrix (§1.7, §2.7, §3.8, §4.7, §5.7).*

| Lane | Surface on this screen | Powers | Limits |
|---|---|---|---|
| Agent-driven | Agent rail on every sub-screen + governed tools (`voyant.governance.schema`, `voyant.quotas.tiers\|usage\|limits`, `voyant.tables.list\|columns`, `voyant.status`, `voyant.lineage`, `voyant.search`, `voyant.sql`) via `POST /v1/mcp-gateway/tools/call`; discovery `GET /v1/mcp-gateway/tools/list` — unpermitted invisible | drafts policy/quota changes; simulates its own scope (`/abac/evaluate`, `/rls/check`, `/cell-security/check` self-scope only); explains lineage paths (J8); drafts DSR reply packages; pins evidence figures | never approves its own policy/grant — REJECT-SELF (AC-AG-003); never flips `enforce` on its own scope; never executes erasure; never mutates/truncates audit; never fabricates edges, figures or badges; audit-log reads consume outcomes only (F-09-02) |
| Human-driven | Policy lattice + Simulate · Audit Explorer · Lineage ops console · Sovereignty Console · Provenance ledger | authors the same policies/quota changes; deletes policies (typed confirm); sets quota tier; exports evidence packs; starts erasure (`write:governance`, DPO); approves transfer exceptions; saves/shares graph views; pins/challenges figures | same artifacts and the same receipts at parity; secrets/credentials human-only; legal wording never silently truncated; receipts are append-only for everyone |

**Where the lanes meet:** (1) **approval gates** — policy writes, `voyant.quotas.set_tier`, grant changes and transfer-exception requests arrive `pending-approval` in Approvals Inbox (screen 14); DSR replies are agent-drafted but a human approves the send — routed through 14 as a `data_export`-class item (G-09); erasure execution is human-only (DPO). (2) **shared receipts** — both lanes write the same receipts (`audit_id`, before/after, lineage edges) into the one ledger (screen 15); the emitter records what actually ran, including failed calls. Agent analysis runs on **LLM (configurable, System Settings)** — no model branding anywhere (VOY-UIUX-D-02).

**Ownership (adjudication 2026-12-16):** **policy authoring / ABAC builder is owned here (O-16)** — screen 13 is verdict-only ("why can't X see this") and screen 14's rule-promotion writes *this hub's* policy artifact; **quota tier renders read-only here (O-10)** — the sole write is screen 12 (`POST /governance/quotas/set-tier`); **evidence-pack export is owned by screen 15 (O-15)** — the export affordances in F-09-02/03/05 are request entry points.

### 1.1 Purpose + user stories
1. Tenant admin: see every governance layer (RBAC, ABAC, RLS, masks, cell security, classifications, quotas) in one hub — "who can see what, and why" answered in one place.
2. Agent owner: inspect which policies gate my agent's tools before requesting a grant.
3. Compliance officer: verify masking/RLS policy coverage per dataset before sign-off.
4. Operator: change a quota tier and see before/after effect plus the audit receipt.
5. Auditor: read the policy lattice read-only; every write path reports its audit entry.

### 1.2 High-fidelity annotated mock — canvas: Policies (AEGIS lattice)
```
┌────────────────────────────────────────────────────────────────────┐
│ A Shell nav   Governance ▸ policies                    [⌘K] [?]    │
│ ┌───────┐ ┌────────────────────────────────────┐ ┌──────────────┐ │
│ │nav …  │ │ B [Policies][Contracts][Quotas][Catalog][Lineage]    │ │
│ │Govern.│ │   layers: (•)all ( )RLS ( )Masks ( )Cell ( )ABAC      │ │
│ │Audit  │ │ D Policy lattice   [+ New policy] [Simulate]          │ │
│ │Lineage│ │  Name         Layer  Effect  Level   Coverage          │ │
│ │Sovere.│ │  pii-mask-01  MASK   mask    L3-conf 12 cols ●        │ │
│ │Proven.│ │  eu-residency RLS    deny    —       4 tables ●       │ │
│ │Stream.│ │  legend: ●active ○draft ◌paused ▲pending (glyph+text)  │ │
│ │Alert. │ │ E footer: policy-store health · last eval · DENY      │ │
│ └───────┘ └────────────────────────────────────┘ └──────────────┘ │
└────────────────────────────────────────────────────────────────────┘
```

### 1.3 Layout regions (→ tokens)
| Region | Content | Tokens |
|---|---|---|
| A Shell nav | fixed nav 240px/64px | `layout.sidebar-width`, `layout.sidebar-collapsed`, `theme.light.surface-sidebar` |
| B Tabs + layer filter | 5 live tabs + AEGIS segmented control | `theme.light.surface-card`, `radius.md`, `motion.easing.standard` |
| D Policy lattice | sticky-header table | `layout.table-row-height`, `theme.light.border`, `typography.family.mono` |
| E Legend + fail-closed footer | non-color status encodings | `theme.light.text-muted`, `layout.hairline` |
| C Agent rail | plan preview, tool calls, approvals | `layout.detail-panel-width`, `shadow.glass` |

### 1.4 Buttons & controls + forms & fields
`New policy` (layer ∈ {RLS, mask, cell, ABAC, classification}, effect ∈ {allow, deny, mask}, scope table/column/group, level, enforcement ∈ {monitor, enforce}) · `Simulate` (→ `POST /governance/abac/evaluate` or `rls/check` / `cell-security/check`) · per-row `Edit` / `Delete` (typed confirm `DELETE <policy-id>`) · Quota tier renders **read-only** here with `Edit tier` deep link → screen **12** (sole write owner, O-10) · `Browse` (Catalog → `GET /sql/tables` + columns) · raw policy JSON in `<voyant-monaco-editor>`.

### 1.5 State matrix (all 9 states, fail-closed)
| State | Rendering |
|---|---|
| empty | "No policies yet — the platform defaults to DENY (`missing policy = DENY`)" + `New policy` |
| loading | skeleton rows (`theme.light.surface-input`, `motion.duration.slow`) |
| denied 401/403 | hard denial card with reason (`403 require_permission('read:governance')`); never an empty list |
| degraded (policy-store down) | **fail-closed banner**: "Governance unavailable — all reads DENY by policy" + DENY chips per row; no optimistic rendering (`09 §8`) |
| partial-data | e.g. quotas loaded, ABAC store unreachable → per-panel stale badge + timestamp |
| pending-approval | rows awaiting an Approvals Inbox item (`/v1/approvals`) carry `◔ pending` |
| conflict | edit collision on `PUT …/{policy_id}` → side-by-side diff + reload |
| offline | banner (`zIndex.toast`), cached rows muted, writes disabled |
| long-text/i18n | ES-EC/EN; names wrap 2 lines then truncate + tooltip (`typography.size.micro` labels) |

### 1.6 Interactions + keyboard map
Row click → detail drawer · `Enter` open · `Esc` close (`voyant:escape`, real `dashboard/src/lib/keyboard.ts`) · `?` help overlay · `⌘1…⌘5` global nav (real defaults) · `⌘K` palette (`layout.command-palette-width`) · `r` refresh · `s` simulate · arrows navigate rows. Every write fires a toast receipt (`zIndex.toast`) naming the audit action.

### 1.7 Permission & tenant matrix
| Action | Tenant admin | Agent owner | Auditor | Agent (API principal) |
|---|---|---|---|---|
| Read lattice | ✔ | own charter scope | ✔ | own effective policies only |
| Create/update policy | ✔ `write:governance` | request only | ✖ | request only (never self-grant, `09 AC-AG-003`) |
| Delete policy | ✔ + typed confirm | ✖ | ✖ | ✖ |
| Set quota tier | read-only here — `Edit tier` deep link → 12 (O-10) | ✖ | ✖ | ✖ |
| Simulate | ✔ | ✔ own scope | ✔ | ✔ self-scope only |

Tenant binding: every route resolves `tenant_id` (`apps/core/middleware.get_tenant_id`); JWT ↔ `X-Tenant-ID` mismatch → 403 hard denial.

### 1.8 AGENT CONTRACT
- **Tools (verified names in `apps/mcp`):** `voyant.governance.schema`, `voyant.quotas.tiers`,
  `voyant.quotas.usage`, `voyant.quotas.limits`, `voyant.tables.list`, `voyant.tables.columns`, `voyant.status`. Discovery is permission-filtered: `GET /v1/mcp-gateway/tools/list` returns only executable tools; unpermitted tools are **not rendered**.
- **Approval-required:** policy writes, `voyant.quotas.set_tier` (executed on screen 12, O-10), grant changes (→ Approvals Inbox, `09 §3`).
- **Forbidden:** agent approving its own policy/grant; flipping `enforce` on its own scope; silencing
  audit; rendering a tool the gateway would deny.

### 1.9 API bindings (verified live — `/v1` prefix)
`GET /admin/governance/policies|contracts|quotas` · `GET /governance/quotas/tiers|usage|limits`, `POST /governance/quotas/set-tier` · `GET|POST /governance/row-security-policies`, `POST /governance/rls/check`, `GET /governance/rls/policies` · `GET|POST /governance/column-masks`, `GET /governance/masks`, `GET|POST /governance/column-mask-defs`, `GET|PUT|DELETE /governance/column-mask-defs/{mask_id}` · `GET|POST /governance/cell-security-policies`, `GET|PUT|DELETE /governance/cell-security-policies/{policy_id}`, `POST /governance/cell-security/check` · `GET|POST /governance/classifications` · `GET|POST /governance/abac-policies`, `GET|PUT|DELETE /governance/abac-policies/{policy_id}`, `POST /governance/abac/evaluate` · `GET|POST /governance/security-policies`, `GET|PUT|DELETE /governance/security-policies/{policy_id}` · `GET /governance/catalog` · `GET /sql/tables`, `GET /sql/tables/{table}/columns` (live today). `spec-only`: policy version history/diff UI (versioning data exists at `/versioning`, no governance binding).

### 1.10 Palantir traceability — `VOY-DESIGN-08 §7`
Granular policy builder (All/Any/NOT) → our ABAC condition builder (CLONE). Markings + propagation (`08 §7`) → AEGIS cell/column security + classifications; **markings-propagation visibility (`stop_propagating`, simulation) is a tracked never-cut gap** → Coverage column + Simulate. *Differ:* Foundry governs humans first; we govern agents first with a stricter combiner (deny-overrides, `missing policy = DENY`, fail-closed on unverifiable rows — `apps/governance/enforcement_decision.py`).

### 1.11 Flows — `VOY-DESIGN-10 J2` + Mermaid
```mermaid
flowchart LR
  A[Agent write] --> B{AEGIS decide_access}
  B -->|ALLOW| C[Execute + receipt]
  B -->|MASK| D[Redacted + audit]
  B -->|DENY / store down| E[DENY + audit → degraded banner]
```

### 1.12 Accessibility (WCAG 2.2 AA)
Status never color-only: `● ○ ◌ ▲` glyphs + text over `success/warning/danger/info` tokens; keyboard lattice nav; `aria-selected` tabs (live code); contrast ≥4.5:1 on `text-primary/text-secondary`; focus ring `border.width.focus-ring`; tables `role="table"` + caption; drawers trap and restore focus.

### 1.13 Telemetry + acceptance criteria
Telemetry: `gov_policy_view{layer}`, `gov_policy_write{effect,outcome}`, `gov_simulate_runs`, `gov_quota_tier_changes`, `gov_degraded_banner_shown`, p95 table render latency.
- **AC-09-001** The lattice shows exactly the policies the API returned; nothing client-invented.
- **AC-09-002** Policy-store outage renders the degraded banner + DENY chips within one request; no optimistic rows.
- **AC-09-003** Every write produces a matching `/admin/audit` entry within 1 request; the toast cites the audit action string.
- **AC-09-004** `Simulate` returns the engine verdict with policy reference and reason.
- **AC-09-005** Quota tier renders read-only in this hub (O-10); the write affordance and `POST /governance/quotas/set-tier` live in screen 12 (deep-linked), where the change is blocked for non-admins at API and the affordance is hidden.

**Requirements added (adjudication 2026-12-16 · must-match `research/2026-12-16-exceeds-register.md` §4.2):**
- **VOY-UIUX-F-09-06** — *Lane-aware AEGIS policy class:* every policy SHALL branch on human vs agent
  execution (Snowflake `IS_AGENT_ACTIVATED` (SYS_CONTEXT) pattern,
  `research/competitive/vendor/snowflake-platform.md` §12): the decision input carries the execution
  lane, so a policy may allow a human while denying, masking or escalating the same call from an
  agent. → **AC-09-022** Every `/abac/evaluate` · `/rls/check` · `/cell-security/check` verdict
  rendered here shows the lane (human/agent) it was computed for, and a lane-aware policy renders its
  branch; an agent-lane verdict is never inferred from a human-lane simulation (N-02 parity).
- **VOY-UIUX-F-09-07** — *Auto-classification scan (must-match):* a scheduled scan SHALL propose
  classifications with explicit auto-tag states (`proposed`/`confirmed`/`rejected`) and per-class
  exposure counts bound to this hub's `VOY-UIUX-F-09-01` classifications; auto-tags never silently
  override a human classification and every scan writes a receipt. → **AC-09-023** The
  classifications tab renders auto-tag state + per-class exposure counts per scan; a scan result is
  never shown as a confirmed classification without a human confirmation receipt.


## 2. VOY-UIUX-F-09-02 — Audit Explorer

**Status:** live list + filters (`view-audit.ts` → `GET /admin/audit`); charts, detail drawer, sessions tab and self-logged searches are `spec-only` parity depth (`08 §7` Audit Explorer [Beta]). **Compliance:** ISO/IEC/IEEE 29148:2018 · ISO 9241-11 · ISO 9241-210 · ISO/IEC 25010:2023 · WCAG 2.2 AA

### 2.1 Purpose + user stories
1. Incident commander: filter by actor/action/resource and pivot into lineage.
2. Auditor: open one event → before/after details, IP, tenant, policy trace.
3. Compliance officer: prove agent actions were audited with receipts (J5 forensics).
4. Privacy officer: prove DSR/erasure actions are themselves auditable.
5. Any user: empty-result honesty — freshness stated next to empty results (invariant **N-02** `02 §5`, cited here — never restated).

### 2.2 Annotated mock — canvas: filtered log
```
┌────────────────────────────────────────────────────────────────────┐
│ A Shell nav  Audit Explorer · 2,481 events · tz UTC [Refresh][…]   │
│ ┌───────┐ ┌────────────────────────────────────┐ ┌──────────────┐ │
│ │nav …  │ │ B filters: action[_] actor[_]       │ │ C Agent rail │ │
│ │       │ │   outcome(•)denied window[24h▾]      │ │ "Summarize   │ │
│ │       │ │ C1 charts: events/hour + outcome     │ │  denied      │ │
│ │       │ │   split (spec-only); D logs (100/pg)  │ │  writes"     │ │
│ │       │ │  14:02:11 agent-7   tool:sql  denied ◆│ │ [Approve]    │ │
│ │       │ │  14:01:58 svc-alert rule.fire ok   ● │ │              │ │
│ └───────┘ │  [Load next page] E drawer: raw JSON │ └──────────────┘ │
└───────────┴────────────────────────────────────┴──────────────────┘
```

### 2.3 Layout regions (→ tokens)
| Region | Content | Tokens |
|---|---|---|
| A Header + freshness note | count, "data as of …" (empty-result honesty — cites **N-02** `02 §5`) | `typography.size.caption`, `theme.light.text-muted` |
| B Filter sidebar | action/actor/resource/outcome/time (live params) | `theme.light.surface-card`, `layout.sidebar-collapsed` ≤`breakpoint.lg` |
| C Charts (spec-only) | log frequency + outcome split | `viz.1`…`viz.12`, `voyant-chart` |
| D Logs table | 100 rows/page (Palantir parity) | `layout.table-row-height`, `typography.family.mono` |
| E Detail drawer | JSON + policy trace + lineage deep-link | `layout.detail-panel-width`, `zIndex.overlay` |

### 2.4 Buttons & controls + forms & fields
`Refresh` · `Export evidence pack` (request entry point → screen **15** owns the pack: receipt + policy trace + lineage subgraph — O-15; `spec-only` until 15's pack ships) · `Reset filters` · `Copy event ID` · right-click include/exclude value, pivot by actor (`08 §7` parity). Filters map 1:1 to live params: `action`, `actor`, `resource_type`, `tenant_id`, `limit`. Receipt-diff/undo rendering for a row is screen **15**'s on this same feed (O-14) — deep link, never a second renderer here.

### 2.5 State matrix
| State | Rendering |
|---|---|
| empty | "No audit events" + freshness note "log ingested up to …" (`08 §7` honesty) |
| loading | skeleton table, `aria-live="polite"` |
| denied 401/403 | hard card with `require_permission` reason (auditor read-only allowed) |
| degraded | audit sink propagating → "some events delayed" banner; never fake-complete |
| partial-data | page renders with `◔ partial` badge + retry |
| pending-approval | events referencing an approval id deep-link to Approvals Inbox with `◔` |
| conflict | two exports with overlapping windows → confirm merge |
| offline | last cached page + timestamp, export disabled |
| long-text/i18n | mono action strings truncate to 1 line + tooltip; ES-EC/EN labels |

### 2.6 Interactions + keyboard
`/` focus filter · `Esc` close drawer · `⌘C` copy event JSON · arrows traverse rows · `Enter` open detail · `p` pivot by actor. Self-logged searches (`spec-only`) write an audit event per query — auditing the audit (`08 §7`).

### 2.7 Permission & tenant matrix
| Action | Tenant admin | Agent owner | Auditor | Agent |
|---|---|---|---|---|
| Read log | ✔ | ✔ tenant scope | ✔ | ✖ (consumes outcomes only) |
| Filter/export | ✔ | ✔ | ✔ + export | ✖ |
| Delete event | **forbidden for everyone** — receipts persist forever (`09 §4`) | ✖ | ✖ | ✖ |

### 2.8 AGENT CONTRACT
Tools: `voyant.status`, `voyant.lineage` (jump to lineage of a resource). Approval-required: none (read-only). Forbidden: mutating or truncating audit; the rail here is read-only-summarize; any write attempt is denied by `require_permission`.

### 2.9 API bindings (verified)
`GET /admin/audit?limit&action&actor&resource_type&tenant_id` → `AuditLogItem[]` (`apps/admin_panel/api_ontology.py`, reads `apps.core.models.AuditLog`) · deep-links to `GET /lineage/{urn}/upstream|downstream|graph` and `GET /approvals` · `spec-only`: audit charts (counts derived client-side), sessions tab, evidence-pack export (J5 — owned by **15**, O-15; entry point here).

### 2.10 Palantir traceability — `VOY-DESIGN-08 §7`
Audit Explorer [Beta]: filter sidebar ✔ (live); charts + detail + sessions + self-logged searches `spec-only`; 100 rows/page ✔ (live `limit`); empty≠no activity ✔ specified. *Differ:* every agent tool call is audited at the gateway (`_record_attempt`, `_emit_invocation_lineage` in `apps/mcp/gateway.py`) — we audit the operator (the agent) as a first-class actor.

### 2.11 Flows — `VOY-DESIGN-10 J2` + Mermaid
```mermaid
sequenceDiagram
  participant UI as Audit Explorer
  participant AU as /audit
  participant L as /lineage
  UI->>AU: GET /admin/audit?outcome=denied&window=24h
  UI->>L: GET /lineage/{urn}/impact blast radius
  UI-->>UI: export evidence pack - spec-only J5
```

### 2.12 Accessibility
Outcome encoding `◆ denied / ● success / ▲ error` glyph + text (never color alone). Scoped table headers; live region announces result count; drawer `aria-modal` + focus return; all times carry an explicit timezone label.

### 2.13 Telemetry + AC
Telemetry: `audit_query_latency`, `audit_rows_returned`, `audit_filter_usage{param}`, `audit_export_count`.
- **AC-09-006** Every row is a server-returned `AuditLogItem`; the UI adds no derived truth claims.
- **AC-09-007** Filters map exactly to the five live query params; unknown params are not sent.
- **AC-09-008** An empty result always renders the freshness note.
- **AC-09-009** Detail drawer shows raw JSON plus deep links that resolve to real routes.


## 3. VOY-UIUX-F-09-03 — Lineage Graph Ops Console

**Status:** live computed lineage (`/lineage/*`, `apps/lineage` — **computed by construction** via `apps/lineage/emitter.py`, not scraped); DataHub-connector overlay via `GET /governance/lineage/{urn}` is live (GraphQL proxy, degrades independently). 30+ node-coloring modes = parity requirement per `08 §3`; the mode set below is grounded in verified node/edge fields + joinable governance attributes. **Compliance:** ISO/IEC/IEEE 29148:2018 · ISO 9241-11 · ISO 9241-210 · ISO/IEC 25010:2023 · WCAG 2.2 AA

### 3.1 Purpose + user stories
1. Operator: answer "why is this number stale/wrong?" by walking upstream in one graph.
2. Agent: explain the lineage path behind every figure returned (J8 provenance).
3. Data owner: run impact analysis before a breaking change (root sources → terminals).
4. Security admin: color by policy coverage to spot ungoverned datasets.
5. Auditor: export a lineage path as evidence for a DSR or incident.

### 3.2 Annotated mock — canvas: graph + side panel
```
┌────────────────────────────────────────────────────────────────────┐
│ A Shell nav  Lineage ▸ urn:…sales_fact  [depth ▾3][layout ▾hier.]  │
│ ┌───────┐ ┌────────────────────────────────────┐ ┌──────────────┐ │
│ │nav …  │ │ B [Find node/column] color-by[▾]    │ │ C Agent rail │ │
│ │       │ │   [Fit][SVG][Save][Hide]            │ │ "Walk the    │ │
│ │       │ │ D graph canvas (voyant-graph-view)   │ │  path from   │ │
│ │       │ │  [raw:pg.orders]─▶[stg_orders]─▶[sales_fact]│ │  source │ │
│ │       │ │  [crm.accounts]  [fx_rates]  [bi.exec]│ │  to this KPI"│ │
│ │       │ │  glyphs: ●dataset ◆object ▲action ■app│ │ [Pin evidence]│
│ └───────┘ │ E panel: Preview·Code·Health·Impact (roots→terms)       │ │
└───────────┴────────────────────────────────────┘ └──────────────┘ │
```

### 3.3 Layout regions (→ tokens)
| Region | Content | Tokens |
|---|---|---|
| A Header + URL state | URN, depth, layout in deep-link URL (`08 §2` parity) | `typography.family.mono`, `layout.content-max` |
| B Toolbar | find, color-by (33 modes), export | `theme.light.surface-elevated`, `radius.md` |
| D Graph canvas | pan/select/zoom; hidden = dotted edges | `viz.1`…`viz.12` categorical palette |
| E Side panel | node detail tabs | `layout.detail-panel-width`, `theme.light.surface-card` |
| C Agent rail | path explanations, evidence pinning | `shadow.glass`, `motion.duration.deliberate` |

### 3.4 Node-coloring modes — Palantir 30+ parity (this is the ops console)
Each mode reads verified fields: `node_type`, URN kind `dataset|object|action|app`, `edge_type` `derives_from|consumes|produced_by|uses`, `origin`, `emission_count`, `last_emitted_at`, `depth`, `metadata.*`, plus joinable `/governance/*` data.

| # | Family | Modes |
|---|---|---|
| 1 | Kind/type (4) | dataset · object · action · app |
| 2 | Edge semantics (4) | derives_from · consumes · produced_by · uses |
| 3 | Freshness/ops (5) | edge age since `last_emitted_at` · `emission_count` buckets · quiet nodes · never-emitted roots · updated-today |
| 4 | Impact (4) | root source · terminal consumer · impacted set · traversal depth |
| 5 | Security coverage (6) | classification level · marking set · RLS policy present · column mask present · cell policy present · ABAC decision |
| 6 | Connector overlay (4) | platform · entity type · tag · DataHub health (via `/governance/search`, `/governance/lineage/{urn}`) |
| 7 | Tenancy/governance (3) | tenant · quota tier · policy `enforcement_level` |
| 8 | Presentation (3) | single tone · hash palette (`viz.1`–`viz.12`) · custom `metadata.*` key |

Total 33 — ≥ Palantir's "30+ (Build status, Data Health, Out-of-date, Permissions, Row count, Compute, Storage…)" (`08 §3`). Modes in families 3–8 are `spec-only (M3)` in rendering where they require joins the live UI does not perform; the data they read is live.

### 3.5 Buttons & controls
`Load Lineage` + depth 1/2/3/5 (live, `view-governance.ts` parity) · `Impact analysis` (`GET /lineage/{urn}/impact`) · `Upstream`/`Downstream` · `Fit` · `Hide/Hide others` · `Save view`/`Share`/`SVG export` (`spec-only`) · `Pin to provenance` (→ F-09-05).

### 3.6 State matrix
| State | Rendering |
|---|---|
| empty | "Enter a dataset URN to visualize its lineage" + example URN (live copy) |
| loading | graph skeleton + `role="status"` |
| denied 401/403 | hard denial card (lineage inherits tenant scope) |
| degraded | DataHub overlay down → computed graph renders + "connector overlay unavailable" chip; policy-store down → security-coverage modes disabled (fail-closed) |
| partial-data | traversal hit `max_depth` cap → `◔ truncated at depth N` badge |
| pending-approval | nodes touched by a pending write show `▲ pending change` (J2) |
| conflict | saved view vs moved nodes → rebase dialog |
| offline | cached graph + timestamp, export disabled |
| long-text/i18n | node labels ellipsize at 2 lines + tooltip; URNs copyable mono |

### 3.7 Interactions + keyboard
Shift+drag select · `f` fit · `+/-` zoom · `u`/`d` walk upstream/downstream · `c` cycle color mode (announced — a11y) · arrows move selection · `Enter` side panel · `Esc` clear. Deep-link URL carries urn, depth, layout, color mode (`08 §2` parity).

### 3.8 Permission & tenant matrix
| Action | Tenant admin | Agent owner | Auditor | Agent |
|---|---|---|---|---|
| Read graph/traversal/impact | ✔ | ✔ | ✔ | ✔ read tools |
| Save/share views | ✔ | ✔ | ✔ | ✖ |
| Export evidence | ✔ | ✔ | ✔ entry point → 15 (O-15) | request-only |
| Mutate lineage | only via emitting subsystems (writes create edges) — no direct edit UI | — | — | via governed tools only |

### 3.9 AGENT CONTRACT
Tools: `voyant.lineage`, `voyant.governance.schema`, `voyant.search`, `voyant.sql`. Approval-required: evidence export (packs audit+lineage). Forbidden: fabricating edges — the rail may only restate `/lineage` output; every explanation cites node URNs returned by the API.

### 3.10 API bindings (verified live)
`GET /lineage` · `GET /lineage/{urn}` · `GET /lineage/{urn}/upstream|max_depth` · `GET /lineage/{urn}/downstream` · `GET /lineage/{urn}/impact` · `GET /lineage/{urn}/graph?depth` (output matches the `voyant-graph-view` node/edge contract — `apps/lineage/schemas.py`) · `GET /governance/lineage/{urn}?direction&depth` (DataHub proxy) · `GET /governance/lineage-graph` · `GET /governance/schema/{urn}`. `spec-only`: saved views, SVG export, family 3–8 join rendering.

### 3.11 Palantir traceability — `VOY-DESIGN-08 §3`
Data Lineage: graph + side panel ✔/spec split; node details → our Preview/Code/Health/Impact tabs; layouts ✔; find + selection spec; **30+ node-coloring modes → 33-mode set above**; build strategies → impact "selected + ancestors" traversal. *Differ:* lineage is computed at write/build time (the emitter records even failed calls — "what actually ran"), and agents explain paths as a product feature (J8) with no Foundry equivalent.

### 3.12 Flows — `VOY-DESIGN-10 J5` + Mermaid
```mermaid
flowchart LR
  A[Alert / anomaly] --> B[Lineage ops console]
  B --> C[Impact - roots to terminals]
  C --> D[Evidence pin → Provenance Ledger]
  D --> E[Fix / revoke / DSR → /audit + receipts]
```

### 3.13 Accessibility
Color always doubled: node-kind glyphs (● ◆ ▲ ■) + text legend; color-mode changes announced via `aria-live`; keyboard graph navigation; SVG `<title>/<desc>`; zoom as buttons (not gesture-only); 200% zoom without loss (2.2 AA).

### 3.14 Telemetry + AC
Telemetry: `lineage_graph_load_ms`, `lineage_nodes_rendered`, `lineage_color_mode_selected{mode}`, `lineage_impact_runs`, `lineage_overlay_degraded`.
- **AC-09-010** Every rendered node/edge maps 1:1 to `/lineage/{urn}/graph` output; no synthetic nodes.
- **AC-09-011** All 33 color modes are reachable from the dropdown, each announced non-visually.
- **AC-09-012** Impact view shows `summary` counts exactly as returned (`ImpactSummaryOut`).
- **AC-09-013** With DataHub overlay down, the computed graph still renders with a degraded chip.


## 4. VOY-UIUX-F-09-04 — Sovereignty Console (forward)

**Status:** `spec-only` UI. **One real spine ships today:** GDPR Art.17 right-to-erasure — `POST /v1/governance/gdpr/delete` (starts `GDPRDeletionWorkflow` on Temporal, returns `workflow_id`) and `GET /v1/governance/gdpr/status/{workflow_id}` (status + deletion report/certificate path). Everything else (residency map, consent ledger, ARCO/DSR queue, retention clocks, cross-border transfer approvals, ROPA/DPIA) is forward per `docs/plans/2026-12-15-VOYANT-PALANTIR-CLONE-DEVELOPMENT-PLAN.md §3.3–3.4`. **Legal frame:** GDPR Chapter III (Arts. 12–23) + Ecuador LOPDP Arts. 16–22 (inform, access, rectify, cancel/erase, oppose, restrict, portability, suspension). **Compliance:** ISO/IEC/IEEE 29148:2018 · ISO 9241-11 · ISO 9241-210 · ISO/IEC 25010:2023 · WCAG 2.2 AA

### 4.1 Purpose + user stories
1. DPO: track every data-subject request (ARCO/DSR) as a **tracked workflow** with SLA clocks and a
   completion certificate (erasure already produces one).
2. Compliance officer: see where data lives (residency map) and prove it never leaves the
   jurisdiction — production runs a self-hosted LLM (configurable, System Settings); **no cross-border transfer by default** (plan §3.4), so any transfer is a logged exception approval.
3. Privacy engineer: watch retention clocks (TTL/automated expiry, plan §3.3) approach zero.
4. Auditor: read the consent ledger — lawful basis per processing activity (ROPA).
5. Agent: draft a DSR response package; a human approves and submits it.

### 4.2 Annotated mock — canvas: DSR queue + residency
```
┌────────────────────────────────────────────────────────────────────┐
│ A Shell nav  Sovereignty ▸ DSR/ARCO  [New request][Residency][ROPA] │
│ ┌───────┐ ┌────────────────────────────────────┐ ┌──────────────┐ │
│ │nav …  │ │ B (•)DSR/ARCO ( )Consent ( )Reten.  │ │ C Agent rail │ │
│ │       │ │   ( )Transfers ( )Residency          │ │ "Draft reply │ │
│ │       │ │ D tickets                            │ │  for DSR-0142│ │
│ │       │ │  ID       Right   Subject Status SLA │ │  Art.15 +    │ │
│ │       │ │  DSR-0142 access  subj:8f2 ◔ 05d22h  │ │  LOPDP art.17│ │
│ │       │ │  DSR-0141 erase   subj:1c9 ◆ 02d04h  │ │ [Approve]    │ │
│ │       │ │  DSR-0140 oppose  subj:77d ● cert ✓  │ │ [Req info]   │ │
│ └───────┘ │ E stepper: identify→verify→execute→certify (workflow_id)│ │
└───────────┴──────────────────────────────────────┴──────────────────┘
```

### 4.3 Layout regions (→ tokens)
| Region | Content | Tokens |
|---|---|---|
| A Header + jurisdiction badge | GDPR / LOPDP context | `theme.light.info-bg`, `radius.full` |
| B Tabs | DSR/ARCO · Consent · Retention · Transfers · Residency | `theme.light.surface-card` |
| D Ticket table | tracked-workflow rows + SLA clocks | `layout.table-row-height`, `viz.10` (clock arc) |
| E Workflow stepper | Temporal-backed steps (erasure live) | `motion.duration.deliberate`, `theme.light.brand-wash` |
| C Agent rail | drafts only; human approves sends | `shadow.glass` |

### 4.4 Buttons & controls + forms & fields
`New request` (right ∈ {access, rectification, erasure, portability, objection, restriction, suspension}, subject ref, jurisdiction) · `Start erasure` (**live** → `POST /governance/gdpr/delete {user_id}`, `write:governance`) · `Track workflow` (**live** → `GET /governance/gdpr/status/ {workflow_id}`) · `Approve send` (routes the reply package through Approvals Inbox as a **`data_export`-class item** — G-09, the reply contains subject data; screen 14 owns the queue) / `Request info` (spec-only mailbox) · Consent tab: lawful-basis picker per activity (contract/legal obligation/consent/legitimate interest) · Retention tab: TTL editor (basis: `retention_days` exists on the governance classification model) · Transfers tab: `Request exception` (never auto-approved).

### 4.5 State matrix
| State | Rendering |
|---|---|
| empty | "No open data-subject requests" + rights explainer (Arts. 16–22 / GDPR Ch. III) |
| loading | stepper + table skeletons |
| denied 401/403 | DSR handling needs `write:governance`/DPO role → hard denial with role reason |
| degraded | Temporal unreachable → erasure start fails loudly (live code raises 500 w/ message); queue shows `◆ blocked: workflow engine` — never a silent "done" |
| partial-data | workflow running → polling with `◔ running` + last-known step |
| pending-approval | transfer exception requests wait in Approvals Inbox with blast-radius preview |
| conflict | two officers editing one ticket → optimistic lock + diff |
| offline | read-only cached queue; all actions disabled |
| long-text/i18n | legal text ES-EC/EN toggles; rights names wrap; no truncation of legal wording without tooltip |

### 4.6 Interactions + keyboard
`n` new request · `t` track workflow (paste id) · stepper walk with arrows · `Esc` closes drawers · every state change writes an audit entry (accountability, GDPR Art.5(2)).

### 4.7 Permission & tenant matrix
| Action | DPO / tenant admin | Officer | Auditor | Agent |
|---|---|---|---|---|
| Create DSR ticket | ✔ | ✔ | ✖ | draft only |
| Start erasure (`/governance/gdpr/delete`) | ✔ `write:governance` | ✖ | ✖ | ✖ (approval-required) |
| View certificates/reports | ✔ | ✔ | ✔ | ✖ |
| Approve transfer exception | ✔ (single approver — no co-approval display, G-04) | ✖ | ✖ | ✖ never |
| Edit retention clocks | ✔ | request | ✖ | request |

### 4.8 AGENT CONTRACT
Tools: `voyant.status` (workflow/job status), `voyant.search` (locate subject data), `voyant.lineage` (which stores hold subject data). Approval-required: erasure execution, response send (**`data_export`-class item in 14**, G-09), transfer exception. **Forbidden:** executing erasure; seeing secrets; approving its own draft; claiming a request complete without the workflow certificate.

### 4.9 API bindings
Live: `POST /governance/gdpr/delete` (Temporal `GDPRDeletionWorkflow`, returns `workflow_id`) · `GET /governance/gdpr/status/{workflow_id}` (status + deletion report incl. certificate path) · supporting reads `GET /lineage/{urn}/upstream` (data-location mapping), `GET /admin/audit`, `GET /governance/classifications`. `spec-only (M3)`: DSR ticket store/queue, consent ledger, retention-clock scheduler, transfer register/ROPA/DPIA, residency map — verified absent today.

### 4.10 Palantir traceability — `VOY-DESIGN-08 §7` + why-we-differ
Foundry has markings/scoped sessions (`08 §7`) but no data-subject-rights product surface (`08 §9` gap register). Sovereignty Console is a **Voyant-only forward screen**, required by GDPR Ch. III + LOPDP Arts. 16–22 and the plan's "legal by design" thesis. Differ: erasure is a *workflow with a certificate*, not a checkbox.

### 4.11 Flows — `VOY-DESIGN-10 J2` + Mermaid
```mermaid
flowchart TD
  A[DSR intake - human or agent draft] --> B{Right type}
  B -->|erasure Art.17| C[POST /governance/gdpr/delete]
  C --> D[Temporal GDPRDeletionWorkflow]
  D --> E[GET /governance/gdpr/status → report + certificate]
  B -->|access/rectify/oppose| G[Tracked workflow UI - spec-only]
  E --> H[/audit + receipts retained forever]
```

Edge cases: identity verification failure → ticket parked with reason; partial erasure across lakehouse + indices → per-store outcome reported (never silent); legal hold → retention clock overrides erasure with documented basis.

### 4.12 Accessibility
SLA clocks always carry numeric text (never gauge-only); stepper uses ordered-list semantics; status glyphs `◔ ◆ ●` + labels; legal text contrast ≥4.5:1 on `surface-card`; confirmations are typed-text dialogs with keyboard submit.

### 4.13 Telemetry + AC
Telemetry: `dsr_open_count{right}`, `dsr_sla_remaining_hours`, `gdpr_workflow_duration`, `gdpr_workflow_failures{store}`, `transfer_exception_requests`.
- **AC-09-014** Erasure calls only the verified endpoint and surfaces the real `workflow_id`; status polling reads only `/governance/gdpr/status/{workflow_id}`.
- **AC-09-015** No screen state claims "erased" before the workflow report/certificate returns.
- **AC-09-016** Agents cannot start erasure; the affordance is hidden and the API denies.
- **AC-09-017** Every DSR state change appears in `/admin/audit` (accountability).


## 5. VOY-UIUX-F-09-05 — Provenance / Source Ledger ("cita fuentes reales")

**Status:** `spec-only` UI over live evidence APIs. Implements the YACHAQ promise: **every number carries a source badge** resolving to the exact source record + query + derivation chain (`10-FLOWS J8`). Evidence reads (lineage, SQL, search, KPI templates) are live; the badge/ledger store is forward. **Compliance:** ISO/IEC/IEEE 29148:2018 · ISO 9241-11 · ISO 9241-210 · ISO/IEC 25010:2023 · WCAG 2.2 AA

### 5.1 Purpose + user stories
1. Principal: click any number in an answer → exact source record + the query that produced it (J8).
2. Analyst: walk the derivation chain step by step (raw → transform → KPI).
3. Agent: attach evidence to every figure; unbacked figures are marked `unsourced`.
4. Auditor: export a provenance pack for a figure cited in a board deck.
5. Data owner: see which claims depend on my dataset before changing it (impact link).

### 5.2 Annotated mock — canvas: provenance of one figure
```
┌────────────────────────────────────────────────────────────────────┐
│ A Shell nav  Provenance ▸ "Revenue Q4 … $4.2M" [Copy citation][…]  │
│ ┌───────┐ ┌────────────────────────────────────┐ ┌──────────────┐ │
│ │nav …  │ │ B badges: [◉ source pg.orders-f2a1]  │ │ C Agent rail │ │
│ │       │ │   [◌ query sql:4f2a][◌ lineage 3]    │ │ "Every number│ │
│ │       │ │ D derivation chain (ordered stepper)  │ │  in my report│ │
│ │       │ │  1 raw   pg.orders 2024-10-01…12-31 ◉ │ │  carries a   │ │
│ │       │ │  2 xform stg_orders (dbt)           ◉ │ │  badge like  │ │
│ │       │ │  3 model sales_fact sum(net)        ◉ │ │  this"       │ │
│ │       │ │  4 figure Revenue Q4 = $4.2M  ▲ E: query·rows·policy │ │
│ └───────┘ └─────────────────────────────────────┘ │ [Pin answer] │ │
└───────────┴────────────────────────────────────┘ └──────────────┘ │
```

### 5.3 Layout regions (→ tokens)
| Region | Content | Tokens |
|---|---|---|
| A Header | figure headline + badge summary | `typography.size.h2`, `typography.family.display` |
| B Source badges | one badge per evidence class | `radius.full`, `theme.light.brand-wash`, `viz` accents |
| D Derivation chain | numbered stepper, exact rows/queries | `typography.family.mono`, `layout.content-max` |
| E Evidence panel | raw query, row snapshot, policy decision | `theme.light.surface-elevated`, `shadow.md` |
| C Agent rail | answer composition + challenge actions | `shadow.glass` |

### 5.4 Buttons & controls + forms & fields
`Copy citation` (structured: record id, query hash, timestamp) · `Open raw source` (deep link to `/sql` or source detail) · `Walk upstream` (→ F-09-03) · `Export pack` (request entry point → screen **15** owns the evidence pack, O-15; `spec-only`) · `Challenge` (`trust`, `recompute`, `report issue`) · badge filter by evidence class (record · query · transform · agent step).

### 5.5 State matrix
| State | Rendering |
|---|---|
| empty | "No figures pinned yet" + explanation of the sourcing contract |
| loading | chain skeleton, badges `◌` while resolving |
| denied 403/401 | the figure shows `■ redacted — no access` (never an empty badge: fail-closed honesty) |
| degraded | lineage store unreachable → known steps + `◔ partial: lineage unavailable` |
| partial-data | record found but transform step missing → `▲ incomplete chain` + gap marker |
| pending-approval | figure derived from a pending write → `◔ pending receipt` (J2) |
| conflict | recompute differs → side-by-side with timestamps ("as-of" semantics) |
| offline | cached chain + "as of" timestamp; recompute disabled |
| long-text/i18n | query text scrolls in mono block; labels ES-EC/EN; badges ellipsize + tooltip |

### 5.6 Interactions + keyboard
`b` focus badges · arrows walk the chain · `Enter` open evidence panel · `c` copy citation · `u` jump to lineage · `Esc` close. The rail refuses figure questions without badges (contract: **no number without a source badge**; unbacked output must be labeled `unsourced`).

### 5.7 Permission & tenant matrix
| Action | Tenant admin | Analyst | Auditor | Agent |
|---|---|---|---|---|
| View chain | ✔ | ✔ tenant scope | ✔ | ✔ per grants; masked cells render `■ redacted` |
| Export pack | ✔ | ✔ | ✔ | request |
| Pin to answer | ✔ | ✔ | ✔ | ✔ (writes receipts via intent layer) |
| Edit provenance records | ✖ (append-only truth) | ✖ | ✖ | ✖ |

### 5.8 AGENT CONTRACT
Tools: `voyant.sql`, `voyant.search`, `voyant.kpi`, `voyant.kpi_templates.render`, `voyant.lineage`, `voyant.artifact`. Approval-required: evidence export; publishing a sourced figure to a shared dashboard. Forbidden: asserting a number without resolvable badges; editing/removing badges; citing a record the caller cannot read (render `redacted` instead — do not leak existence).

### 5.9 API bindings (verified live)
Evidence reads: `POST /sql/query` (executed SQL text = query proof) · `GET /sql/tables`, `GET /sql/tables/{table}/columns` · `GET /lineage/{urn}/upstream|downstream|graph|impact` (derivation chain) · `GET /governance/schema/{urn}` · `GET /search` · `POST /presets/kpi-templates/{template_name}/render` (KPI derivation) · `GET /admin/audit` (actor + policy decision per step) · `GET /approvals`. `spec-only (M3)`: the badge store/ledger itself, recompute engine; the export pack itself is **15-owned** (O-15) — this screen is a request entry point.

### 5.10 Palantir traceability — `VOY-DESIGN-08 §5` (citations) + why-we-differ
AIP Chatbot Studio has a citations subsystem (typed citation tags, Sources dropdown — `08 §5`). Parity: typed source badges + click-through. *Differ:* ours is a **platform-wide contract** — every number in every surface, not a chatbot feature — and each badge resolves to the lineage graph (computed at write time), so derivation chains cannot drift from what actually ran.

### 5.11 Flows — `VOY-DESIGN-10 J8` + Mermaid
```mermaid
flowchart LR
  A[Human asks - report/number] --> B[/intent/query plan]
  B --> C[/search /sql /presets retrieval]
  C --> D[Answer + badges per figure]
  D --> E{trust / challenge}
  E -->|challenge| F[Lineage path + raw source + query]
  E -->|trust| G[Save to dashboard 11 / playbook]
```

### 5.12 Accessibility
Badges are buttons with descriptive names ("source record pg.orders row f2a1"); chain is an ordered list; `redacted`/`unsourced` carry text + glyph (■ ▲) not color alone; citation copy announces success via `aria-live`.

### 5.13 Telemetry + AC
Telemetry: `prov_badges_per_answer`, `prov_chain_resolve_ms`, `prov_challenge_rate`, `prov_unsourced_figures` (target 0), `prov_recompute_divergence`.
- **AC-09-018** No figure renders without either a resolvable badge or an explicit `unsourced` label.
- **AC-09-019** Each badge resolves to exactly one source record + query text + ordered chain.
- **AC-09-020** Masked/denied evidence renders `■ redacted` — never a fabricated row.
- **AC-09-021** The derivation chain shown equals the `/lineage` traversal for the figure's node.


### 5.14 Markings propagation (ADR-006 · Phase 1.3)
- **AC-09-024** A derived artifact's marking is the most-restrictive join of every declared input (max level, union of compartments) and an undeclared input gives the scope-max marking with a receipt; every derivation lineage edge records `run.facets.markings` with its inputs and result, and a 3-hop derivation chain ends with the join of its roots.
- **AC-09-025** One shared marking decision answers identically at the SQL, REST, GraphQL, MCP, search, LLM-context and export gates; GraphQL, MCP, search and LLM-context drop or deny every object, property or record whose stored marking the caller clearance does not dominate, write a denial receipt, and no read path bypasses the gate.
- **AC-09-026** Declassification requires an active rule matching the source marking, a role held at call time and (when required) a non-empty reason; every granted or denied attempt writes an immutable `DeclassificationAudit` row plus a receipt, and property or object-instance overrides only narrow with widening refused and receipted.
- **AC-09-027** The marking API under `/v1/governance/markings` serves the lattice, attachment list/attach/detach, declassification rules, declassify, gate-check, filter and join; unknown levels or compartments are refused with 400 and an unapproved declassification with 403.


### 5.15 Export access control (VOY-F-086 · Phase 1.6)
- **AC-09-028** One export service path applies active row filters, column masks and markings at export time, stamps the export with policy metadata (tenant, actor, policies applied, markings, timestamp, hash) and writes an export receipt; exporting a masked column yields masked values in the file.
- **AC-09-029** Re-importing or downstream registration reads the stamp and re-applies the current source policies; a caller without source clearance is denied with a denial receipt, a tampered export hash is refused, and a cross-tenant import is refused.
- **AC-09-030** Derived artifacts (caches, embeddings, report files) inherit the join of their source markings and a read without source clearance is denied with a denial receipt; file download paths pass the same export gate.
- **Export/download audit (Phase 1.6):** every file or data export route calls the one export gate (`authorize_download` / `create_export`): `/v1/governance/exports*` + `/derived-artifacts*`, `/v1/artifacts/{job_id}/{artifact_type}/download`, `/v1/capsules/export/{capsule_id}` (`capsule`), `/v1/pipelines/{pipeline_id}/export` (`pipeline`), `/v1/export/ontology/{ontology_id}/{owl|jsonld|osi}` (`ontology`) and `POST /v1/export/ontology/document` (`ontology_document`), and the MCP export tools `voyant.scraper.export` / `voyant.scraper.stream` (`scrape_job`) and `voyant.scraper.templates.export` (`scrape_template`). `/v1/scraper/v2/exports` is destination-config CRUD with no data egress (no export executor exists).


## 6. Cross-screen register — verified vs spec-only (this file)

| Capability | Binding | Status |
|---|---|---|
| Policies/Contracts/Quotas/Catalog/Lineage tabs | `GET /admin/governance/*` | live UI |
| AEGIS RLS/masks/cell/ABAC/classifications/security policies + checks | `/v1/governance/*` (11 route groups) | live API, UI spec-only |
| Fail-closed enforcement (deny-overrides, missing policy = DENY, store-failure = DENY) | `apps/governance/enforcement*.py` | live code |
| Audit log list + filters | `GET /v1/admin/audit` | live UI |
| Audit charts / sessions / self-logged searches | — | spec-only |
| Computed lineage + traversal/impact/graph | `/v1/lineage/*` | live API (+partial UI) |
| DataHub overlay lineage | `GET /v1/governance/lineage/{urn}` | live API |
| 33 node-coloring modes | joins over live fields | spec-only rendering |
| GDPR erasure workflow + status | `POST /v1/governance/gdpr/delete`, `GET …/gdpr/status/{id}` | live API |
| Sovereignty: consent/ARCO queue/retention clocks/transfer approvals/ROPA | none (verified absent) | spec-only |
| Provenance badges + ledger | none (verified absent); evidence APIs live | spec-only |

### 6.1 Benchmark citations (module)

- **(a) `08-PALANTIR-BENCHMARK.md` §8 must-clone features implemented here:** **#16** markings w/ propagation visibility (`stop_propagating`, simulation, security diffs) → F-09-01 Coverage column + Simulate — full propagation visibility stays a tracked never-cut gap; **#17** check-access panel + access graph — "why can't they see it" → F-09-01 `/governance/abac/evaluate` + `/rls/check` + `/cell-security/check` and F-09-03 security-coverage coloring; **#18** audit explorer w/ self-logged searches → F-09-02; **#6** lineage graph as ops console (30+ color modes) → F-09-03 (33-mode set).
- **(b) `research/leading-systems-benchmark.md` register:** §2.1 "Unity Catalog grants/tags/classification — `partial` — AEGIS policies + clearances live; no auto-classification scan" → tag propagation is 09's RFP action; §2.2 "Lineage, impact-before-change — Databricks Unity lineage · Palantir — 09 governance-lineage — `partial` — blast radius `partial`" and "Access audit / policy masking trace — 09 + 21 + 15 — `partial` — policy engine `live`; trace feed `[inferred]`". **Where we exceed:** deny-overrides AEGIS with `missing policy = DENY` and store-failure = DENY (exceed-matrix "Fail-closed policy engine"), REJECT-SELF on every decision, lineage computed at write time (the emitter records what actually ran), and DSR statutory clocks (LOPDP/GDPR). **Honesty:** sovereignty queue / consent ledger / retention clocks / transfer register and the provenance badge store are `spec-only · gap` (verified absent); blast radius is `partial`; auto-classification scan is missing (specified forward as **VOY-UIUX-F-09-07**, never claimed shipped).

### 6.2 Flows — complete module action map (dual-drive) + dual-lane sequences

Complete action flowchart — tool-sheet buttons of all five sub-screens, decision points, human-only
gates, fail-closed branches, receipt writes:

```mermaid
flowchart TD
  B1[New policy / Edit policy] --> W[Policy write - write governance permission]
  B2[Simulate] --> SIM[Engine verdict + policy refs - read-only]
  B3[Set quota tier - read only here - deep link 12] --> W
  B4[Delete policy] --> TC[Typed confirm DELETE policy-id - human-only]
  B5[Audit filters / Export evidence pack] --> AF[Filtered log + evidence pack]
  B6[Impact analysis / Pin evidence] --> IM[Impact roots to terminals + provenance pin]
  B7[New DSR request] --> DS[Tracked workflow - spec-only queue]
  B8[Start erasure] --> ER[POST /governance/gdpr/delete - human-only DPO]
  B9[Challenge figure] --> CH[Lineage path + raw source + query]
  W --> AP{Human approval gate - human-only}
  TC --> AP
  ER --> WF[Temporal GDPRDeletionWorkflow]
  AP -->|reject| RJ[Refused - receipt kept]
  AP -->|approve - never the requester| EX[Change executes]
  WF --> ST[Status poll - report + certificate]
  PS{Policy store reachable?} -.->|no - fail-closed| DN[DENY + audit - degraded banner]
  EX --> LED[Receipts ledger - audit_id + before/after]
  ST --> LED
  AF --> LED
  SIM --> LED
  IM --> LED
  CH --> LED
  RJ --> LED
  DN --> LED
```

Dual-lane sequences — agent lane (flagship policy change) then human lane at parity (same policy
artifact + receipt shape):

```mermaid
sequenceDiagram
  actor HU as Human - tenant admin
  actor AG as Agent - API principal
  participant GW as MCP gateway
  participant UI as Screen 09
  participant LED as Receipts ledger 15
  HU->>AG: task - cap the analytics tier spend
  AG->>GW: GET /v1/mcp-gateway/tools/list - discovery
  GW-->>AG: permitted tools - voyant.quotas.tiers visible
  AG->>GW: POST /mcp-gateway/tools/call - voyant.quotas.set_tier draft
  GW-->>AG: draft + required_permission + policy_refs + audit_id
  AG->>UI: quota-tier change proposal - pending-approval
  Note over AG,HU: REJECT-SELF — the agent never approves its own policy change
  HU->>UI: Approve in Approvals Inbox - human, not the requester
  UI->>LED: approval.decided + gov_policy_write - before/after
```

```mermaid
sequenceDiagram
  actor HU as Human - tenant admin
  participant UI as Screen 09
  participant EN as AEGIS policy engine
  participant LED as Receipts ledger 15
  HU->>UI: New policy - same artifact schema as the agent draft
  UI->>EN: POST /governance/abac-policies - write:governance
  EN-->>UI: verdict + policy id - deny-overrides default-DENY
  HU->>UI: Simulate - before/after for one subject
  UI->>EN: POST /governance/abac/evaluate
  EN-->>UI: ALLOW / MASK / DENY + policy refs
  UI->>LED: gov_policy_write + audit entry - parity with the agent lane
```

**Gaps found while verifying:** (1) `view-governance.ts` colors lineage nodes with literal hex in code — a `check_design_tokens.py` gate violation to fix in F-09-03; (2) `/admin/governance/policies` is a generic list — the AEGIS layer endpoints have no UI yet; (3) no endpoint exists to audit audit queries (self-logging searches).
