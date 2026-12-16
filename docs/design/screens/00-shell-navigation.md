# VOY-UIUX-F-00 — Global Shell & Navigation (Agent Rail, Command Palette)

**Compliance:** ISO/IEC/IEEE 29148:2018 · ISO 9241-11 · ISO 9241-210 · ISO/IEC 25010:2023 · WCAG 2.2 AA
**Status:** `live` for shell navigation, sidebar, keyboard map and auth gate (backed by `dashboard/src/main.ts` — 26 routes — `dashboard/src/components/saas-sidebar.ts`, `dashboard/src/lib/keyboard.ts`, `dashboard/src/lib/api.ts`); **agent rail conversation surface + Cmd+K palette + receipts strip are `spec-only`** (tagged per row). Every endpoint cited is verified against the mounted routers in `apps/core/api.py` (Django Ninja registry introspected 2026-12-15).
**Parent docs:** `docs/design/08-PALANTIR-BENCHMARK.md` (§2, §5, §7, §10) · `docs/design/09-AGENTIC-ADMIN.md` (§1, §8) · `docs/design/10-FLOWS.md` (§10, J8).
**ID scheme:** requirements `VOY-UIUX-F-00-01…-12`; acceptance criteria `AC-00-001…-12`.

---

## 1. Purpose & user stories

The shell is the standing frame of the **Voyant Agentic Operations Console**: the agent is the operator, the human is the principal. Wherever the human is, the same three questions must be answerable without navigation: *what is the agent doing, why was it allowed, and how do I stop it.*

| # | User story |
|---|---|
| US-00-1 | As a **tenant admin**, I move between any console surface (26 routes live) with one persistent nav so I never lose my tenant, theme, or approval backlog. |
| US-00-2 | As a **principal (human)**, I see the global agent rail on every screen so I can ask, watch, grant, correct, or revoke agent work in context — no separate chat app (`08 §5` AIP Assist/Threads → `SIMPLIFY`). |
| US-00-3 | As an **incident commander**, one keyboard chord opens the command palette where `Freeze all agents`, `Open Mission Control`, and `Open Approvals` are first-class commands (`10-FLOWS §10`). |
| US-00-4 | As an **auditor**, every shell action (nav, palette command, rail message, tenant switch) lands in `/admin/audit` with actor + tenant, so even "looking around" is accountable (`08 §7` Audit Explorer self-logging). |
| US-00-5 | As a **low-vision / keyboard-only operator**, the shell is fully operable and announced: skip links, focus order following visual order, WCAG 2.2 AA focus appearance. |

### 1.1 DUAL-DRIVE (VOY-UIUX-D-01) — agent lane / human lane / meeting points

| Lane | Surface on this screen | Powers | Limits |
|---|---|---|---|
| Agent-driven | Agent rail (Region D, every route) — its tool set is *exactly* `GET /mcp-gateway/tools/list` (AC-00-006); composer `Ask, grant, or correct…`; runs on the configured LLM (configurable, System Settings) | plans intent (`POST /intent/intent/query`), invokes read tools (`voyant.search`, `voyant.sql`, `voyant.lineage`, `voyant.sources.*`, `voyant.status`, `voyant.jobs.list`, `voyant.quotas.*`), proposes governed writes (approval-routed `execute:tool:<name>`), answers with citation badges, marks its own actions | never approves its own request (REJECT-SELF, AC-AG-003); never renders a tool the gateway would deny (unpermitted tools stay invisible — fail-closed); never sees secrets; never calls `voyant.quotas.set_tier` or any `write:settings`-class tool; never renders `Freeze`-class affordances as its own (AC-00-012); every write must land a receipt row before the canvas claims success |
| Human-driven | Same shell: palette (⌘K), sidebar nav (A/B), tenant switcher + governance strip (F), rail HITL buttons, receipts strip (E) | author the same artifacts; `Approve / Amend / Reject / Request changes`, typed-confirmed `Freeze all agents`, tenant switch with acknowledge, undo handle on the last governed action | `Freeze` and settings are admin-only — unauthorized roles get hidden-not-disabled affordances (403 elsewhere); unattended agent drafts still pass the J4 approval gate; JWT ↔ `X-Tenant-ID` mismatch hard-denies both lanes |

**Where the lanes meet:** (1) **approval gate** — rail fast-path + `/admin/approvals` inbox of record; the `Approve` affordance is hidden for the requesting agent principal and the service DENYs self-approval (AC-AG-003 REJECT-SELF) — a human decides. **O-11:** the rail's in-context approval items are a *view of the SAME item id* owned by screen `14` (sole queue + decision verbs); the rail carries no second decision state machine and no independent item identity. (2) **shared receipts** — both lanes write the same receipt shape (`audit_id`, policy decision, before/after, undo handle) into one ledger, surfaced in strip E and `/admin/audit` (US-00-4 self-logging); (3) **one tool set, two drivers** — the rail list equals the gateway list exactly (AC-00-006), so an agent action and a human action on the same object are indistinguishable except for the actor on the receipt.

## 2. High-fidelity annotated ASCII mock

```
┌────────────────────────────────────────────────────────────────────────────────────────────┐
│ F · GOVERNANCE STRIP (fail-closed banner slot — degraded/tenant/offline live here)           │
│   ⬡ Voyant   [ tenant: acme-prod ▾ ]  [ EN ▾ ]  [◐ theme]   ⌘K  Search or command…         │
├──────────┬───────────────────────────────────────────────────────────────┬─────────────────┤
│ B · NAV  │ C · OBJECT CANVAS (the routed screen; deep-linkable URL)      │ D · AGENT RAIL  │
│ (A live) │                                                               │  (spec-only)    │
│          │  ┌─ BREADCRUMB: Sources / acme-pg / public.orders ─────────┐  │ ┌─────────────┐ │
│ ⌂Dashboard│  │                                                          │  │ │ Voyant ▸   │ │
│ ◫ Mission │  │  Header: object title + state pill + RECEIPT affordance  │  │ │ "Orders is  │ │
│   Control*│  │  [ ↻ Refresh ] [ ⌗ Receipts (3) ] [ ⋯ More ▾ ]           │  │ │  stale 2h"  │ │
│ ▤ Jobs    │  │                                                          │  │ ├────────────┤ │
│ ⛁ Sources │  │  ┌ Region C1: summary cards (tokens, latency, cost) ┐   │  │ │ Plan ▸     │ │
│ ⌗ Search  │  │  ┌ Region C2: primary table / graph / canvas        ┐   │  │ │ 1 discover │ │
│ ◈ Ontology│  │  ┌ Region C3: inspector drawer (evidence, lineage)  ┐   │  │ │ 2 profile  │ │
│ ⟳ Pipelines│ │                                                          │  │ │ ✓ 1/2 done │ │
│ ▦ SQL     │  └──────────────────────────────────────────────────────────┘  │ ├────────────┤ │
│ ◈ Govern. │                                                               │ │ [Approve]  │ │
│ ✓ Approvals│  E · RECEIPTS STRIP (last governed action + undo handle)     │ │ [Amend]    │ │
│ ▤ Agents  │  ┌ ⌗ Receipt rcp_8f2a · read:sql · policy: ALLOW · [Undo] ┐  │ │ [Freeze ⏸] │ │
│ ⊘ Audit   │  └──────────────────────────────────────────────────────────┘  │ └────────────┘ │
│ ⚙ Settings│                                                               │ Input: ask,   │
│          │                                                               │ grant, correct│
│ ──────── │                                                               │ ⌘⇧A focus rail│
│ Capsules │                                                               │                 │
│ Models   │                                                               │                 │
│ Connectors│                                                              │                 │
│ Streaming│                                                               │                 │
│ …        │                                                               │                 │
└──────────┴───────────────────────────────────────────────────────────────┴─────────────────┘
  A: global sidebar (layout.sidebar-width)          D: agent rail (global, every route)
  B: nav groups (live labels shown; ★ = spec-only)  F: governance/status strip
  C: object canvas per routed screen                E: receipts affordance (spec-only strip)
```

## 3. Layout regions

| Region | Contents | Tokens used |
|---|---|---|
| **F — Governance strip** | Tenant switcher (`X-Tenant-ID` truth), locale `EN / ES-EC`, theme toggle, **the ONE fail-closed degraded banner component** (O-44: a single shell component for policy-store-down / offline / 403 — screens supply copy only, never their own rendering), ops status pill (`/status`, `/ready`) | `theme.light.surface-inverse`, `theme.light.text-inverse`, `theme.light.danger`/`danger-bg`, `theme.light.warning`/`warning-bg`, `typography.size.caption`, `typography.family.mono` |
| **A/B — Sidebar nav** | Brand mark, grouped routes (Ops · Data · Governance · Platform), active item, collapse to `layout.sidebar-collapsed`, notifications bell (`/notifications`) | `theme.light.surface-sidebar`, `theme.light.border`, `theme.light.brand` (active indicator), `theme.light.brand-wash` (active bg), `layout.sidebar-width`, `spacing.2`–`spacing.4`, `radius.md` |
| **C — Object canvas** | The routed screen: header (title, state pill, receipt affordance), summary row, primary surface, inspector drawer | `theme.light.surface-page`, `theme.light.surface-card`, `theme.light.text-primary`/`text-secondary`, `shadow.sm`, `layout.content-max`, `layout.card-min-width` |
| **D — Agent rail** | Plan preview, step progress, evidence citations, HITL actions, cost/latency footer, transcript input | `theme.light.surface-elevated`, `theme.light.border-hover`, `theme.light.brand` (agent accents), `typography.family.editorial` (agent "voice" quotes), `motion.duration.normal` |
| **E — Receipts strip** | Last governed action: receipt id, policy decision, undo handle | `theme.light.surface-card`, `theme.light.success`/`success-bg`, `typography.family.micro`→`typography.size.micro`, `typography.family.mono` |

## 4. Buttons, controls, forms

**Header (Region F)** — labels are ours:

| Control | Label | Behavior | Status |
|---|---|---|---|
| Tenant switcher | `tenant: <name> ▾` | Switches the bound tenant; sends `X-Tenant-ID`; mismatch with JWT → hard 403 state (never a silent empty list — `09 §1`) | live |
| Locale toggle | `EN ▾` / `ES-EC` | i18n across shell + screens (see §6 long-text state) | `spec-only` |
| Theme toggle | `◐` (title "Toggle dark theme") | Switches `data-theme='dark'` (light/dark token sets) | `spec-only` |
| Command palette | `Search or command…` (placeholder), opens on ⌘K | Palette groups: Navigate · Objects · Commands (incl. `Freeze all agents` — a launcher of `01`'s ONE freeze command id, O-01 — and `Open Approvals`) | `spec-only` (palette); nav is live |
| Help | `?` opens shortcut overlay | Live (`registerDefaultShortcuts`) | live |
| Notifications bell | `Notifications` | `GET /notifications` → `/admin/notifications` view | live |

**Sidebar (Region A/B)** — live groups mirror `saas-sidebar.ts` route labels: `Dashboard`, `Jobs`, `Sources`, `Search`, `Ontology`, `Pipelines`, `SQL`, `Governance`, `Approvals`, `Agents`, `Audit Log`, `Capsules`, `MCP Playground`, `Model Serving`, `Data Connectors`, `Dashboards`, `Workspaces`, `Feature Store`, `Streaming`, `Alert Rules`, `Webhooks`, `Notifications`, `Scraper`, `Tenants`, `Settings`. Proposed additions (spec-only): `Mission Control` (→ `screens/01`), `Receipts Ledger`, `Connector Studio` (→ `screens/02`).

**Forward curated IA (spec-only, supersedes the flat label list at M-2 — the mockup gallery is the
visual contract):** four groups, 15 items — *Operations*: Mission Control `⌘1` · Sources & Jobs `⌘2` ·
SQL & Search `⌘3` · Ontology `⌘4` · Pipelines · Scraper · Streaming; *Build*: Workspaces; *Agents*:
Agents & MCP `⌘5` · Approvals (badge) · Receipts · Evals; *Govern*: Governance · Admin. Every one of
the 26 live routes maps to one of these 15 destinations (deeper routes via the destination's tabs);
all 26 remain directly deep-linkable (AC-00-001). Rationale: ≤3 interactions to any primary screen
(VOY-UIUX-U-05) with no scroll-free 25-item flat list.

**Agent rail (Region D)** — buttons: `Approve plan`, `Reject`, `Amend`, `Request changes`, `Freeze ⏸`, `Open in Mission Control`, `Show evidence`. Composer: `Ask, grant, or correct…` (placeholder). `spec-only` surface; its verbs bind to live APIs in §9.

**Forms & fields**

| Form | Fields (type · validation) | Status |
|---|---|---|
| Palette command bar | `query: string` (type-ahead over routes, saved objects, commands) | `spec-only` |
| Tenant confirm (on switch) | `acknowledge: checkbox` ("I understand this changes the governed scope") | `spec-only` |
| Rail composer | `message: string ≤ 4 000 chars` · `attach-context: object ref (deep link)` | `spec-only` |

## 5. State matrix (all 9 states, mandatory)

| State | Shell behavior | Region shown |
|---|---|---|
| **empty** | Canvas shows editorial empty state (`typography.family.editorial` italic) + primary CTA; rail shows "No mission running — ask or open Mission Control" | C, D |
| **loading** | Skeleton rows (`theme.light.surface-card-hover`, `motion.duration.slow` shimmer, reduced-motion off) — never spinners on tables | C |
| **denied (403/401)** | Hard denial card: reason (`JWT ↔ X-Tenant-ID mismatch`, `role lacks permission`), tenant id, request id; nav remains usable for permitted routes; no data substituted | F + C |
| **degraded (policy-store down)** | Fail-closed banner — the ONE shell component (O-44) — in F: "Governance unavailable — actions are DENIED and audited." All write affordances disabled; reads marked unverified (`09 §1`, `apps/core/lib/duckdb_governance.py` `PolicyStoreError` → abort + DENY). Screens may supply their own copy string but never their own banner rendering | F |
| **partial-data** | Per-widget "stale" pill with age + `Refresh`; rail footnote "answers may be incomplete (2 sources unreachable)" | C, D |
| **pending-approval** | Nav badge on `Approvals` (count), rail status "waiting on you", strip E highlights the pending receipt | A, D, E |
| **conflict** | Banner: "Your change conflicts with an agent action from 12:04" → `Review conflict` opens diff (undo-vs-later-edit case, `10-FLOWS §3` edge cases) | F, E |
| **offline** | Read-only banner "Offline — showing last synced state at HH:MM"; all writes queued-for-review, never silently retried | F |
| **long-text / i18n** | ES-EC strings wrap at `layout.card-min-width`; IDs/URNs truncate middle with copy button; `title` + `aria-label` hold the full value (WCAG 1.4.10 reflow, 3.1.2 language of parts) | all |

## 6. Interactions & keyboard map

**Live today** (`dashboard/src/lib/keyboard.ts` — verified):

| Key | Action |
|---|---|
| `?` | Show keyboard shortcuts overlay (Help) |
| `Escape` | Close modal/panel (dispatches `voyant:escape`) |
| `⌘1` | Go to Mission Control | 
| `⌘2` | Go to Sources & Jobs | 
| `⌘3` | Go to SQL & Search | 
| `⌘4` | Go to Ontology | 
| `⌘5` | Go to Agents & MCP | 

**Keymap reconciliation (forward supersedes live):** shipped `keyboard.ts` binds `⌘1…⌘5` to the
legacy `/admin` routes (Dashboard · Ontology · SQL · Scraper · Agents). The forward console — per
the approved mockups (`docs/design/mockups/`) — rebinds `⌘1…⌘5` to the new IA shown above
(Mission Control · Sources & Jobs · SQL & Search · Ontology · Agents & MCP). The rebind lands with
the Vue shell at M-2 (`11-STACK-STANDARD.md` §8) and the shipped bindings remain authoritative
until then; the `?` keyboard-help overlay lists whichever map is active (never both).

**Spec-only extensions** (this spec defines; bind to `registerShortcut`):

| Key | Action | ID |
|---|---|---|
| `⌘K` | Command palette (Navigate · Objects · Commands) | VOY-UIUX-F-00-04 |
| `⌘⇧A` | Focus agent rail composer | VOY-UIUX-F-00-05 |
| `⌘⇧F` | Global Freeze → **launcher of the ONE freeze command id owned by `01`** (O-01: 00 holds no freeze state machine) → typed confirmation `FREEZE <tenant-id>` — never one-stroke destructive | VOY-UIUX-F-00-04 |
| `⌘⇧P` | Pause live streams on canvas (read-loud screens) | VOY-UIUX-F-00-05 |
| `g` then `m` / `j` / `a` | Go to Mission Control / Jobs / Approvals (vim-style, input-safe) | VOY-UIUX-F-00-05 |

**Keyboard-map ID binding (lead adjudication 2026-12-16):** the ID column binds each chord row to the requirement slot whose AC carries the obligation — `⌘K` + `⌘⇧F` (palette + freeze launcher → typed `FREEZE`) → `F-00-04`/`AC-00-004`; `⌘⇧A`/`⌘⇧P`/`g`-sequences (keymap behavior) → `F-00-05`/`AC-00-005`. `F-00-06/07/08` stay bound to `AC-00-006/007/008` (tool parity · audit · tokens) per the §13 AC table — the only complete 12↔12 map. (Earlier drafts of this table pointed `⌘⇧F`/`⌘⇧P`/`g` at `F-00-06/07/08`, colliding with the AC scheme; corrected, never renumbered.)

**Pointer & focus:** every hover affordance has focus + keyboard equivalent (WCAG 2.1.1); focus ring uses `theme.light.border-focus` ≥ 2 px with 3:1 contrast (WCAG 2.4.11/1.4.11); drag is never the only path for rail reorder or table columns.

## 7. Permission & tenant matrix

Roles are the shipped JWT role map (`apps/core/security/auth.py`): `voyant-admin` (`*`), `voyant-engineer` (`read:*`, `write:sources`, `write:jobs`, `execute:sql`, `execute:presets`), `voyant-analyst` (`read:*`, `execute:sql`, `execute:presets`), `voyant-viewer` (read-only docs surface).

| Shell action | voyant-admin | voyant-engineer | voyant-analyst | voyant-viewer | Agent (API principal) |
|---|---|---|---|---|---|
| Navigate shell | ✔ | ✔ | ✔ | ✔ | — (no shell) |
| Switch tenant | ✔ (own tenants) | ✔ (member tenants) | ✔ (member) | ✔ (member) | — (tenant fixed by JWT) |
| Open command palette | ✔ | ✔ | ✔ | ✔ | — |
| `Freeze all agents` | ✔ | ✖ (403) | ✖ | ✖ | ✖ (never self-govern) |
| Edit settings (`write:settings`) | ✔ | ✖ | ✖ | ✖ | ✖ |
| View receipts strip | ✔ | ✔ | ✔ | ✔ (redacted) | own actions only |
| Per-route visibility | all 26 | all 26 | read routes | `view-login`, dashboards/read views | — |

Tenant rule (shipped, non-negotiable): JWT ↔ `X-Tenant-ID` mismatch → **403 hard denial** with reason (`apps/core/security/tenant_binding.py`, `apps/core/middleware.py`); a bare `X-Tenant-ID` with no principal → 403; neither → 400 "Tenant identity required".

## 8. AGENT CONTRACT (global — applies on every screen)

| | Contract |
|---|---|
| **May invoke (from the rail, anywhere)** | Read: `voyant.search`, `voyant.sql`, `voyant.lineage`, `voyant.sources.list`, `voyant.sources.get`, `voyant.status`, `voyant.jobs.list`, `voyant.tables.list`, `voyant.tables.columns`, `voyant.ontology.objects.get/list`, `voyant.ontology.types.list`, `voyant.governance.schema`, `voyant.quotas.usage/limits`. Governed write (approval-routed): `voyant.ontology.*` write tools, `voyant.scraper.*`, `scrape.*`, `voyant.ingest`, `voyant.connect`, `voyant.jobs.cancel`, `voyant.ontology.actions.execute`. Discovery surface is exactly `GET /mcp-gateway/tools/list` — the UI renders that set and nothing else (`09 §1`). |
| **Human approval required** | Any `execute:tool:<name>` with risk class write/destructive; any grant change; activation/revocation; Freeze/Lift-freeze; tenant-bound export. Approval items surface in the rail (fast path) and `/admin/approvals` (inbox of record). |
| **May never** | See or set credentials/secrets (human-only binding, `09 §6`); approve its own request (`AC-AG-003`); call `voyant.quotas.set_tier` or any `write:settings`-class tool; render a tool the gateway would deny; bypass the receipt — every write it performs must land a receipt row before the canvas claims success. |
| **Failure behavior** | Gateway deny → rail shows the policy trace line ("DENY — no grant `execute:tool:…`") and the canvas shows no optimistic state. |

## 9. API bindings (verified — route table introspected from `apps/core/api.py` mount, prefix `/v1`)

| Endpoint (method · path) | Use in shell | Status |
|---|---|---|
| `POST /auth/login` · `POST /auth/refresh` · `GET /auth/me` · `POST /auth/logout` · `POST /auth/token` | Session + role/tenant truth (`apps/core/auth_api.py`) | live |
| `GET /notifications` · `POST /notifications` · `PUT /notifications/{id}/read` · `PUT /notifications/read-all` · `DELETE /notifications/{id}` · `GET/PUT /notifications/preferences` | Bell + toasts | live |
| `GET /status` · `GET /version` · `GET /health` · `GET /ready` | Governance strip ops pill (`voyant_project/urls.py`) | live |
| `GET /mcp-gateway/tools/list` · `POST /mcp-gateway/tools/call` | Rail tool discovery + execution (`apps/mcp/gateway.py`) | live |
| `GET /approvals` · `PUT /approvals/{id}/approve` · `PUT /approvals/{id}/reject` · `GET /approvals/history` · `GET/POST /approvals/rules` | Rail HITL + nav badge | live |
| `GET /admin/audit` | Self-logging of shell actions (`apps/admin_panel/api_ontology.py`) | live |
| `GET /search/query` · `POST /search/index` · `DELETE /search/{item_id}` | Palette object search | live |
| `POST /intent/intent/query` · `POST /intent/intent/execute` | Rail intent planning (see note) | live |
| `GET /features` · `GET /features/groups` | Feature-flag gating of spec-only regions | live |
| `GET /admin/settings` · `PUT /admin/settings/{key}` | Shell prefs backend | live |
| `GET /admin/tenants` | Tenant switcher list | live |
| `WS /ws/agents` | Live agent events for rail (`apps/core/routing.py` → `VoyantConsumer`) | live |

> **Path note (verified discrepancy):** the intent routes are declared `@intent_router.post("/intent/query")` / `("/intent/execute")` (`apps/intent/api.py:217,261`) but mounted `api.add_router("/intent", …)` (`apps/core/api.py:81`), so the *served* paths are `/v1/intent/intent/query` and `/v1/intent/intent/execute`. Docs of record (`09`, `10-FLOWS`) cite the shorthand `/intent/query`. This spec binds to the served path; the doubled segment is a live API gap (reported in the handoff summary), not an invented endpoint.

## 10. Palantir benchmark traceability

| This spec | `VOY-DESIGN-08` | Clone decision | Why we differ |
|---|---|---|---|
| Command palette + global search | §3 Catalog & search — Quicksearch (⌘J) | `SIMPLIFY` | One palette for routes **and** commands (Freeze, Approve); Palantir's searches data only |
| Agent rail on every screen | §5 AIP Assist / Threads (context sidebar) | `SIMPLIFY` (rail, not chat app) | The rail is an operations surface with grants, receipts and Freeze — not a helper chat |
| Deep-linkable canvas (§3 C) | §2 Object Explorer deep-link URLs | `CLONE` | Parity: every screen state is a shareable URL |
| Governance strip + fail-closed banner | §7 Audit Explorer, granular policy builder | `CLONE+AGENTIC` | Fail-closed degradation is a *rendered state* in our shell (Palantir documents admin surfaces; not the outage posture) |
| Receipts strip | §2 Action types: action log + undo (`08 §8` must-clone **#3** action types spine) | `CLONE+AGENTIC` | Undo handle always one click away in the frame, not buried in an object page |
| Nav badge + rail HITL fast-path | `08 §8` must-clone **#15** access grants + Approvals inbox | `CLONE+AGENTIC` | Approvals surface in two places (rail fast-path + inbox of record) with one item id |
| Palette `Freeze all agents` + typed confirm | `08 §8` must-clone **#12** typed agent tool picker + confirm-before-write | `CLONE+AGENTIC` | A destructive fleet command is a first-class palette command yet never single-stroke |
| Self-logging of shell actions (US-00-4) | `08 §8` must-clone **#18** Audit Explorer self-logged searches | `CLONE` | Parity: even "looking around" is an audited act with actor + tenant |

**Benchmark (Databricks-class)** — `research/leading-systems-benchmark.md`: §2.2 peer capability
class "Collapsible console shell, keyboard-first" (Linear/Carbon-class) → status **`covered (live)`**
(pane law + ⌘K) with honesty note: palette, locale/theme toggles and strip E are still `spec-only`
in the shipped shell (`[inferred]` wiring, not shipped UI); §2.1 register row "System tables
(audit · billing · lineage)" → `partial` — strip E is write-only truth and the SQL-queryable system
tables stay `spec-only · gap` (RFP close, 03/15). **Where we exceed:** the fail-closed banner is a
*rendered state* of the frame and `Freeze all agents` reaches a typed confirmation from any route —
no benchmark shell ships a governed fleet-kill command in its palette (§4 exceed matrix — REJECT-SELF
enforced + receipts + undo ledger).

## 11. Flows touched

`VOY-DESIGN-10` **J8** (report ask → sourced answer) and the **§10** cross-cutting contract (⌘K palette, agent rail as the only conversational surface, deep-link URLs).

```mermaid
flowchart LR
  H[Human asks in rail / palette] --> P[Palette or rail composer]
  P -->|query| S[GET /search/query - objects + routes]
  P -->|intent| I[POST /intent/intent/query - plan]
  I --> R{Approval required?}
  R -->|no| E[POST /mcp-gateway/tools/call]
  R -->|yes| A[Approvals - rail fast-path + admin inbox]
  A -->|human approves| E
  E --> RC[Receipt row + lineage edge]
  RC --> C[Answer with citation badges in rail]
  C -->|challenge| L[GET /lineage/urn/upstream - open derivation]
```

**Module actions — shell frame (every button, gate and receipt):**

```mermaid
flowchart TD
  S[Shell frame actions] --> N[Nav item or palette cmd+K]
  S --> TEN[Tenant switcher]
  TEN --> TCHK{JWT and X-Tenant-ID match}
  TCHK -->|mismatch| TD[403 hard denial - fail-closed]
  TCHK -->|match| TAC[Acknowledge + governed-scope rebind]
  S --> TOG[Locale + theme toggles]
  S --> RAIL[Rail composer - ask / grant / correct]
  RAIL --> INT[Intent plan + tool discovery]
  INT --> RW{Policy - approval required}
  RW -->|no| GW[POST /mcp-gateway/tools/call]
  RW -->|yes| AP[Rail HITL + admin approvals]
  AP -->|approve - REJECT-SELF hidden for requester| GW
  AP -->|reject / amend| RAIL
  GW --> RCP[Receipt row + lineage edge - strip E]
  S --> HITL[Rail buttons - Approve / Reject / Amend / Request changes]
  HITL --> AP
  S --> FRZ[Freeze all agents - launcher of 01 freeze command id - palette or cmd+shift+F]
  FRZ --> TC{Typed confirmation FREEZE tenant-id - human-only admin}
  TC -->|cancel| S
  TC -->|confirmed| FZR[Freeze + audit + receipts marked frozen]
  S --> UNDO[Undo handle - strip E]
  UNDO --> URC[Undo receipt - new receipt never a silent revert]
  PS[Policy store down] -.->|fail-closed| OFF[Write affordances disabled + banner in F]
```

**Dual-lane sequences — agent lane then human lane at parity:**

```mermaid
sequenceDiagram
  actor H as Human - principal
  participant A as Agent rail - governed tools
  participant G as MCP gateway
  participant S as Shell screen 00
  participant L as Receipts ledger
  H->>A: Ask - why is orders stale
  A->>G: GET /mcp-gateway/tools/list
  G-->>A: exact tool set - nothing else renders
  A->>G: tools/call voyant.sources.get
  G-->>A: source state + policy ALLOW
  A->>G: tools/call write-class fix
  G-->>A: approval required
  A->>S: draft + policy trace shown in rail
  Note over A,H: REJECT-SELF - agent cannot approve its own request - AC-AG-003
  H->>S: Approve in rail fast-path
  S->>G: PUT /approvals/id/approve
  G-->>S: executed with verdict
  S->>L: receipt row audit_id + lineage edge + undo handle
  L-->>H: strip E shows receipt - same shape as any human write
```

```mermaid
sequenceDiagram
  actor HU as Human - tenant admin
  participant UI as Shell screen 00
  participant API as Console API
  participant L as Receipts ledger
  HU->>UI: cmd+K palette - Freeze all agents
  UI->>HU: typed confirmation FREEZE tenant-id
  HU->>UI: confirm - human-only admin
  UI->>API: freeze transaction - server-side
  API-->>UI: verdict + policy trace
  UI->>L: receipt row actor human + frozen-before / frozen-after markers
  L-->>HU: strip E undo handle - receipt shape identical to agent lane
```

## 12. Accessibility notes (WCAG 2.2 AA)

- **2.1.1 Keyboard / 2.1.2 No keyboard trap:** all shell regions tabbable; palette traps focus *intentionally* with `Escape` exit.
- **2.4.3 Focus order / 2.4.7 Focus visible / 2.4.11 focus not obscured:** skip link `Skip to object canvas`; focus ring `theme.light.border-focus`.
- **1.4.1 Use of color:** state pills (live/degraded/pending) pair color with icon + text label; `color.sangre` never the only signal.
- **1.4.3 Contrast (AA):** brand-colored text uses `theme.light.brand-text` (ember-700 mapping), never `color.ember.500` for small text; dark theme uses `theme.dark.brand-text`.
- **1.4.10 Reflow / 1.4.12 text spacing:** rail reflows to bottom sheet below 1024 px; spacing tokens survive user overrides.
- **3.1.2 Language of parts:** ES-EC agent answers marked `lang="es-EC"` inside EN shell.
- **4.1.3 Status messages:** banner changes `role="status"`; denials `role="alert"`; WS agent events announced via a polite live region.

## 13. Telemetry & acceptance criteria

**Telemetry events** (name · payload keys): `voyant.shell.nav` `{route, from}` · `voyant.shell.palette_open` `{trigger:'kbd'|'click'}` · `voyant.shell.palette_command` `{command_id}` · `voyant.shell.tenant_switch` `{from_tenant, to_tenant, outcome}` · `voyant.shell.rail_message` `{chars, has_context}` · `voyant.shell.rail_action` `{action:'approve'|'reject'|'amend'|'freeze'}` · `voyant.shell.denied` `{code:403|401, reason}` · `voyant.shell.degraded` `{service:'policy-store', banner_shown:true}`.

| AC | Acceptance criterion (testable) |
|---|---|
| AC-00-001 | All 26 routes in `dashboard/src/main.ts` are reachable from the shell nav or palette; each renders under its deep-link URL on cold load. |
| AC-00-002 | JWT ↔ `X-Tenant-ID` mismatch renders the hard-denial state with reason and request id — never an empty table (`09 §1`). |
| AC-00-003 | Policy-store outage renders the ONE shell fail-closed banner component (O-44 — screens supply copy only) and disables every write affordance; reads show "unverified" marking. |
| AC-00-004 | ⌘K opens the palette; `Freeze all agents` exists as a command — a launcher of `01`'s ONE freeze command id (O-01, no local freeze state machine) — and always reaches the typed confirmation `FREEZE <tenant-id>` (no single-stroke destructive). |
| AC-00-005 | `?`, `Escape`, ⌘1–⌘5 behave exactly as `dashboard/src/lib/keyboard.ts` (regression guard). |
| AC-00-006 | The rail's tool list equals `GET /mcp-gateway/tools/list` exactly (no more, no fewer) — `AC-09-004` parity. |
| AC-00-007 | Every shell action in §13 telemetry appears in `/admin/audit` within 1 request (actor + tenant + route). |
| AC-00-008 | Dark/light themes use only named tokens from `docs/design/tokens/voyant-tokens.json`; zero raw hex in `dashboard/src` (gate: `scripts/verification/check_design_tokens.py`). |
| AC-00-009 | Shell passes keyboard-only walkthrough (nav → canvas → rail → freeze path) with visible focus at every stop. |
| AC-00-010 | ES-EC locale renders without overflow at `layout.card-min-width`; IDs truncate middle with copy + full value in `title`. |
| AC-00-011 | Offline state shows last-sync timestamp and queues writes as "pending review" — zero silent retries. |
| AC-00-012 | The agent can never render `Freeze`-class or `write:settings`-class affordances as its own actions (agent-authored actions are visibly marked and approval-routed). |

---

**Traceability:** `VOY-DESIGN-08` §2/§5/§7/§10 · `VOY-DESIGN-09` §1/§8 · `VOY-DESIGN-10` §10 + J8 · tokens `docs/design/tokens/voyant-tokens.json` · routes `dashboard/src/main.ts` · endpoints `apps/core/api.py` registry (introspected 2026-12-15).
