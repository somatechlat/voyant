# VOY-UIUX-F-07 — Agents · MCP · Capsules (Agentic Admin Core)

**Compliance:** ISO/IEC/IEEE 29148:2018 · ISO 9241-11 · ISO 9241-210 · ISO/IEC 25010:2023 · WCAG 2.2 AA
**Status:** Screen specification of record. This file **implements `09-AGENTIC-ADMIN.md` §3 (Grants) · §4 (Lifecycle/Approvals) · §5 (Tools tab) · §7 (Permission matrix)**. Live API spine = `/capsules`, `/admin/capsules`, `/mcp-gateway`, `/approvals`, `/governance`, `/uptp`, `/ml/agents`, `/intent`, `ws/agents/`. Shipped UI is **partial** — `view-agents*.ts` (Agent Control Center: Definitions/Sessions/Evaluations/Deployments), `view-capsules.ts` (registry list + lifecycle buttons), `view-mcp.ts` (MCP Playground). Provisioning Studio, Grant Studio, Tools tab and marketplace are `spec-only` (API exists where noted).
**Parent docs:** `docs/design/09-AGENTIC-ADMIN.md` · `docs/design/08-PALANTIR-BENCHMARK.md` (§5, §7) · `docs/design/10-FLOWS.md` (J3, J5).
**Tokens:** referenced by name from `docs/design/tokens/voyant-tokens.json` (raw hex = gate violation).

---

## 1. Purpose + user stories

> **The agent is the operator. The human is the principal. Power flows: charter → grant → approval → operation → receipt → review/revoke.**

This screen set is where a human provisions an agent, decides *exactly* what it may do, proves it
with CRUCIBLE evals before it ever runs live, and keeps a revoke lever. It is the trust engine of
the platform.

- **US-07-A** *Tenant admin:* "As a tenant admin, I provision an agent from a template, write its charter, habilitate tools from the governed catalog, grant scoped permissions, require CRUCIBLE suites to pass, canary it, and personally approve activation."
- **US-07-B** *Agent owner:* "As an owner, I request grants for my agents and watch the effective-permission simulator before asking for approval — I can never grant myself."
- **US-07-C** *Auditor:* "As an auditor, I read every grant change in `/audit`, replay what a tool call did, and export the evidence; I never change anything."
- **US-07-D** *Incident commander (J5):* "As IC, I suspend an agent (sessions paused, grants held), revoke grants with typed confirmation, and keep receipts forever."
- **US-07-E** *Agent (API principal):* "As an agent, I discover only the tools I may execute and request — never grant — permissions."

**Ownership (single-owner map, `research/2026-12-16-overlap-adjudication.md` §2):**
- **O-02 — per-agent suspend/kill lifecycle is owned here** (the state machine + the live spine
  `POST /capsules/{id}/suspend|archive`). `01`/`24` render the *same action* (one command id, one
  receipt id) or a deep link — never a second endpoint behind a racing button. The **global** freeze
  is NOT here: that is `01`/O-01's single command id.
- **O-03 — agent activation decision is owned here: J3 ends at the human activation approval on this
  screen.** `08` provides gate *evidence* only (never the decision); `01` shows the status badge.
- **O-42 — fleet/agent inventory is owned here** (definitions + lifecycle truth, one column set).
  `01` renders the runtime view of this inventory; `24` renders the policy-class view. There is one
  agent list.

### 1.1 DUAL-DRIVE (VOY-UIUX-D-01) — agent lane / human lane / meeting points

| Lane | Surface on this screen | Powers | Limits |
|---|---|---|---|
| Agent-driven | Agent rail proposals (grant requests, capsule installs, tool calls) over the governed catalog — discovery `GET /mcp-gateway/tools/list`, invocation `POST /mcp-gateway/tools/call` (§9) | drafts charters and grant/permission-set attaches; requests tool-toggle grants and capsule installs; runs installed capsules (`execute:research`); invokes only granted tools (`execute:tool:<name>`) | never grants or approves its own request — REJECT-SELF (AC-AG-003); unpermitted tools invisible (fail-closed); never sees secrets/credentials (Connector binding human-only, `09 §6`); policy-store down → no mutation, DENY + audit |
| Human-driven | Provisioning Studio wizard · Grant Studio · lifecycle buttons · Approvals Inbox · MCP Playground · marketplace (one tool set, two drivers — `VOY-UIUX-AR-04`) | authors the same charters/grants/permission sets; Grant / Revoke / Break-glass; Certify/Activate/Suspend/Archive (admin-only); decides approvals; invokes permitted tools in the Playground | same receipts as the agent lane; destructive actions typed-confirmed with cascade preview; a human-authored activation still passes the CRUCIBLE eval gate (J3) |

**Where the lanes meet:** (1) **approval gates** — every grant change / permission-set attach / tool-toggle request, capsule install, activation and break-glass grant lands `pending-approval` in Approvals Inbox (screen 14); the proposing agent's approve affordance is absent and the API refuses (REJECT-SELF, AC-AG-003). (2) **shared receipts** — both lanes write the same receipts (`audit_id`, `policy_refs`, before/after) into the one ledger (screen 15); revoke/undo is a new receipt, never a silent revert. Model choice is never a surface: the agent definition's `model` field is configuration — **LLM (configurable, System Settings)**, screen 18 (VOY-UIUX-D-02).

### 1.2 Requirement register (adopted control-plane contracts — shall)

Adoption sources are feature-level only (`research/2026-12-16-exceeds-register.md` §0 law): no vendor
code is copied; each row is a clean-room requirement.

| ID | Requirement (shall) | AC |
|---|---|---|
| VOY-UIUX-F-07-08 | The tool-grant picker (Grant Studio / Tools tab) shall be a typed, per-agent **grant picker** (Palantir-class): every tool grant is explicit, scoped, expirable and previewed before it takes effect; ungranted tools stay invisible | AC-07-011 |
| VOY-UIUX-F-07-09 | Publish of an agent definition or capsule shall be **policy-blocked on provenance**: a publish whose provenance is incomplete, or whose plan violates a provenance/compile-time policy block (mask/RLS/class), is refused *before* execution — the block lives in the plan, never discovered at runtime | AC-07-012 |
| VOY-UIUX-F-07-10 | Execution shall follow **plan → execute with a pre-flight risk rating** (IOMETE adoption): every plan renders its risk rating to the human before `execute`, and risky steps route to the approval gate | AC-07-013 |
| VOY-UIUX-F-07-11 | Every write-class tool call shall require **confirm-before-write** (typed confirmation for destructive classes) before it executes | AC-07-014 |
| VOY-UIUX-F-07-12 | A guardrail verdict of `ASK` class shall **interrupt the agent in-flight** mid-run and route that step to a human decision (Databricks ASK-class adoption); REJECT-SELF applies to the decision — the interrupted agent never approves its own continuation | AC-07-015 |

## 2. High-fidelity annotated mock — Agent Provisioning Studio + Agent Control (the spine)

```
┌─────────────────────────────────────────────────────────────────────────────────────────────────┐
│ A  SHELL TOP BAR · tenant switcher · JWT↔X-Tenant-ID bound (mismatch = 403) · Cmd+K · ES/EN       │
├──────────────┬───────────────────────────────────────────────────────────┬───────────────────────┤
│ B  SHELL NAV │ C  PROVISIONING STUDIO (wizard, step rail left)            │ D  AGENT RAIL         │
│  … Agents ◄  │  Provision Agent            Step 3 of 7 · Tools            │  (global)             │
│  Capsules    │  ●Create ●Charter ●Tools ●Grants ○Evals gate ○Canary ○Act. │──────────────────────│
│  MCP Play-   │───────────────────────────────────────────────────────────│ "Reducir grants a     │
│  ground      │ E1 GOVERNED TOOL CATALOG (GET /mcp-gateway/tools/list)      │  solo lectura"        │
│  Approvals   │ ┌─────────────────────────────────────────────┬──────────┐ │ [Simular] [Proponer]  │
│  Audit Log   │ │ Search tools… [risk class ▾]                │ selected │ │──────────────────────│
│  Governance  │ │ ☑ voyant.sql              ● read             │ 2 of 80  │ │ Propuestas del agente │
│  …           │ │ ☑ voyant.search           ● read             │          │ │ · grant request #42   │
│              │ │ ☐ voyant.sources.delete   ● destructive      │ Tool:    │ │   execute:tool:       │
│              │ │ ☐ scrape.ocr              ● write            │ voyant.  │ │   scrape.fetch        │
│              │ │ (unpermitted tools: INVISIBLE — not greyed)  │ sql      │ │   [Revisar]           │
│              │ │                            risk: read/write/ │ args: …  │ │──────────────────────│
│              │ │                            destructive       │ audit ▸  │ │ Contexto en vista:    │
│              │ ├─────────────────────────────────────────────┤ grant:   │ │ wizard step 3         │
│              │ │ PERMISSION SETS: [default-read] [+ New]     │ pending  │ │ [Aplicar]             │
│              │ └─────────────────────────────────────────────┴──────────┘ │                       │
├──────────────┴───────────────────────────────────────────────────────────┴───────────────────────┤
│ H  FOOTER · policy-store: OK · pending approvals: 3 · eval gate: 2 suites required · es-EC         │
└───────────────────────────────────────────────────────────────────────────────────────────────────┘
```

Secondary surfaces: **Agent Control Center** (list + detail drawer, shipped) and **Grant Studio**
(3-pane: agent list × permission lattice × simulator), **MCP Playground**, **Capsules + UPTP
marketplace** — same shell, region C swaps.

```
GRANT STUDIO (spec-only surface, live policy API)          AGENT DETAIL (shipped drawer + spec tabs)
┌────────────────┬──────────────────────────┬─────────┐   ┌────────────────────────────────────┐
│ E1 AGENTS      │ E2 PERMISSION LATTICE     │ E3 SIM  │   │ Overview │ Charter │ Tools │ Grants │
│ ▸ somaAgent01  │ agent × tool × resource   │ before/ │   │          │         │       │ Evals  │
│   yachaq-ops   │ × action × time           │ after   │   │ lifecycle: draft→certified→active   │
│   (+ filter)   │ somaAgent01 sql r select  │ diff +  │   │ [Certify][Activate][Suspend]       │
│                │  ▸ expires 2027-01-01     │ blast   │   │ (shipped buttons, admin roles)     │
│ [Grant]        │ somax01 fetch x execute   │ radius  │   └────────────────────────────────────┘
│ [Revoke]       │  ⚠ pending-approval       │ [Apply] │
│ [Break-glass ⏱]│ [Export grant report]     │         │
└────────────────┴──────────────────────────┴─────────┘
```

## 3. Layout regions (→ tokens)

| Region | Purpose | Tokens |
|---|---|---|
| A Shell top bar | Tenant identity, palette, locale | `layout.content-padding`, `theme.light.surface-elevated`, `zIndex.sticky` |
| B Shell nav | Global nav incl. Agents / Capsules / MCP Playground / Approvals (shipped `saas-sidebar`) | `layout.sidebar-width`, `theme.light.surface-sidebar`, `typography.size.micro` + `typography.letterSpacing.micro` labels |
| C Wizard / canvas | Provisioning wizard or 3-pane Grant Studio | `layout.content-max`, `theme.light.surface-card`, `radius.lg` cards, `shadow.sm` |
| C-step rail | 7-step progress (`●` done `○` todo — never color alone) | `theme.light.brand` markers, `spacing.3` |
| D Agent rail | Agentic proposals scoped to view; approval outcome previews | `layout.detail-panel-width`, `theme.light.surface-card`, `shadow.glass` |
| E1 Catalog/lattice | Governed tool catalog (invisible-until-permitted), permission lattice rows | `layout.table-row-height`, `typography.family.mono` tool names |
| E2 Inspector | Tool schema / grant detail / policy trace | `theme.light.surface-input`, `border.width.default` |
| E3 Simulator | Effective-permission before/after diff + blast radius | `theme.light.info-bg` diff-add, `theme.light.danger-bg` diff-remove |
| H Footer | Fail-closed health strip | `theme.light.warning-bg` when degraded |

## 4. Buttons & controls

| Control | Behavior | Status |
|---|---|---|
| `+ New Agent` | Opens create/edit modal (name, description, model, temperature, max tokens, status, system prompt, tool picker, guardrails JSON) — shipped modal in `view-agents.ts` | live UI → `POST /ml/agents` |
| Wizard steps `Charter→…→Activation` | Linear with back; each step persists draft | `spec-only` UI |
| `Certify` / `Activate` / `Suspend` / `Archive` | Lifecycle; **admin-only** (`require_role("voyant-admin")` on `/capsules/{id}/…`); typed confirmation for Archive/Delete | live API + shipped buttons in `view-capsules.ts` |
| `Grant` / `Revoke` / `Simulate effective permissions` / `Create permission set` / `Break-glass grant` / `Export grant report` | Grant Studio controls per `09 §3`; break-glass shows a running auto-expiry clock (`motion.duration.deliberate` pulse) | `spec-only` UI over live `/governance/*policies*` + `/approvals` |
| Tool toggle (catalog) | Each toggle is a **grant request** → routes to approval (`09 §5`) | `spec-only` UI; live enforcement at gateway |
| `Approve / Reject / Request changes / View policy trace / Preview blast radius` | Approvals Inbox item controls (`09 §4`) | live API `PUT /approvals/{id}/approve|reject`; `Amend` + blast-radius = `spec-only` |
| `Install capsule` (marketplace) | **Install = grant request**: creates the installation *and* an approval item for the grants it needs | live `POST /capsules/install` (permission `install:capsule`); approval wiring `spec-only` |
| `Run` (capsule) | Executes installed capsule, returns instance to poll | live `POST /capsules/run` (`execute:research`) |
| `Suspend` (per-agent) | Freezes ONE agent: sessions paused, grants held (J5) — invokes the single suspend command id owned here (O-02); `01`/`24` launch the same id | `spec-only` UI over `POST /capsules/{id}/suspend` |
| Playground `Invoke` | Calls `POST /mcp-gateway/tools/call` and shows the receipt | `spec-only` rewire (shipped playground calls non-existent `/mcp/…` — see §10) |

## 5. Forms & fields

- **Agent definition (shipped modal):** name*, description, model (provider+name), temperature (0–2), max_tokens, status (draft/active/archived), system prompt, tool picker (search + category filter; rows from `GET /mcp-gateway/tools/list`, fail-closed with reason + retry — **RESOLVED 2026-12-16**; pre-fix record kept: was a static `MCP_TOOLS` list), guardrails JSON (`max_queries_per_session`, `blocked_tables`, `max_sql_rows`, `blocked_tools`, `require_approval`, `cost_limit_usd`).
- **Charter (wizard step 2, `spec-only`):** mission statement, forbidden actions, data scopes (tables/ontology types), time bounds, cost cap, escalation contact. Persisted as capsule metadata + `/governance` policy records (`09 §1`).
- **Grant form (Studio):** subject (agent), tool (`execute:tool:<name>`), resource scope, action, tenant scope, expiry (datetime), justification; optional `permission_set` attach.
- **Approval item (inbox):** request_type (`action_execution | model_deployment | policy_change | data_export` — the four shipped `ApprovalRequest.RequestType` values), resource_type/id, reason, metadata (diff + blast radius payloads).
- **Permission set:** name, description, bundle of tool toggles + lattice rows; attach to N agents.
- **Validation:** guardrails JSON must parse (shipped inline parse); grant expiry must be future; break-glass requires reason (min length) + shows forced expiry; charter must state mission and at least one limit.

## 6. State matrix

| State | Rule for every screen in this file |
|---|---|
| **empty** | Agents: "No agents defined. Click + New Agent" (shipped copy) in `typography.family.editorial` voice. Catalog: empty means *no permitted tools* → explain "ask your admin for grants", never "no tools exist". |
| **loading** | Skeletons per region (`theme.light.surface-card-hover`); wizard step rail shows current step while saving. |
| **denied (403/401)** | Hard card with reason + request id. Lifecycle buttons hidden (not disabled) for non-admins — affordance absence is itself a permission signal (`09 AC-AG-003` posture). Tenant mismatch → 403 card (`apps/core/security/tenant_binding.py`). |
| **degraded (policy-store down)** | Fail-closed banner (`theme.light.warning-bg`): "Governance unavailable — grants DENY'd and audited". Simulator, Grant, Toggle and Activate controls all disabled; **no optimistic grant rendering** (`09 AC-AG-005`). |
| **partial-data** | Evals gate shows "2 of 3 suites evaluated" + stale timestamp; sessions feed resumes mid-stream with gap marker. |
| **pending-approval** | Row chips (`theme.light.warning-bg` + clock icon) on grants, installs, activation; deep-link to `/admin/approvals`. |
| **conflict** | Grant changed under an open simulator → banner "policy changed" with `Reload` / `Re-simulate`; lifecycle race (two admins) → 409-style error surfaced as toast + refresh. |
| **offline** | WS `ws/agents/` drop → "Live" indicator goes Offline (shipped three-state indicator: Live/Reconnecting/Offline); mutations disabled; list remains readable labeled with fetch time. |
| **long-text / i18n** | ES-EC/EN; tool names are mono and truncate to ellipsis with full value on focus; charter text wraps; 400-char policy reasons never clipped. |

## 7. Interactions + keyboard map

| Key | Action |
|---|---|
| `Cmd+K` | Palette: "grant …", "suspend …", "open tool voyant.sql" (deep links) |
| `Cmd+Enter` | Confirm primary action of focused modal (Grant / Approve / Activate) |
| `G` then `S` / `T` / `A` | Jump to Grant Studio / Tools tab / Approvals |
| `↑ ↓` | Move lattice rows / wizard steps |
| `Enter` on row | Open inspector (tool schema, policy trace) |
| `Space` on tool toggle | Toggle grant request (creates request, does not silently grant) |
| `Esc` | Close drawer/modal (shipped `Esc` handlers) |
| `?` | Keyboard overlay |

Confirmation law: destructive actions (Archive, Delete, Revoke-cascade, per-agent Suspend) require typed
confirmation (`DELETE <agent-id>` per `09 §4`) + cascade preview listing sessions/grants/capsules
affected. Receipts are never deleted. The fleet-wide freeze is not a control of this screen — it is
`01`'s ONE command id (O-01), launched from `00`/`18`/`20`.

## 8. Permission & tenant matrix (`09 §7`, extended)

| Screen | Tenant admin | Agent owner | Auditor | Agent (API principal) |
|---|---|---|---|---|
| Agent Control Center | create/suspend/archive/delete | create/suspend own | read-only | — |
| Provisioning Studio | full wizard incl. activation approval | draft own, cannot approve activation | read-only | request only |
| Grant Studio | grant/revoke/break-glass | view own agents, request grants | read-only | **request — never self-grant** |
| Tools tab (catalog) | habilitate any | habilitate within own charter | read-only | discover permitted only (invisible otherwise) |
| MCP Playground | invoke permitted tools | invoke own-agent tools | read-only | — |
| Capsules marketplace | install/certify/activate | install with `install:capsule`, run with `execute:research` | read-only | draft |
| Approvals Inbox | approve/reject + batch rules | act on own items | read-only | consumes outcomes only |

**Hard rules (non-negotiable):** an agent can **never approve its own grant** — the affordance is
absent in UI and the decision must be blocked API-side; JWT↔`X-Tenant-ID` mismatch = 403; policy
outage = DENY + audit; unpermitted tools invisible.

## 9. AGENT CONTRACT (this screen set)

- **Tools invocable here (real names):** the governed catalog is exactly the 80 registered MCP tools returned by `GET /mcp-gateway/tools/list` for this caller — e.g. `voyant.sql`, `voyant.search`, `voyant.lineage`, `voyant.ontology.objects.create|update|get|list`, `voyant.ontology.links.create|delete`, `voyant.ontology.types.create|get|list`, `voyant.ontology.actions.execute`, `voyant.ontology.functions.run`, `voyant.quotas.set_tier`, `voyant.sources.delete`, `voyant.scraper.*`, `scrape.*` (full verified name list lives in `apps/mcp/tools_*.py`, 80 tools). Invocation is only via `POST /mcp-gateway/tools/call`; each call returns `tool/status/outcome/result/required_permission/reasons/policy_refs/audit_id`.
- **Approval-required actions:** every grant change and permission-set attach; tool-toggle grant requests; capsule install (grant request); activation of an agent (human activation approval); break-glass grants (auto-expiry + mandatory review); destructive lifecycle (archive/delete/suspend).
- **Forbidden moves:** never see/set secrets or credentials (Connector Studio binding is human-only, `09 §6`); never approve own grant/activation; never render a tool the gateway would deny; never fabricate receipts; never mutate policy while the policy store is unreachable (fail-closed); never delete receipts or audit rows (cascade keeps them).
- **Grounding:** every proposal from the agent rail carries tool names + policy refs from `InvokeResult`; a proposal that cannot cite them is rejected by the UI.

## 10. API bindings (verified in `apps/core/api.py`)

| Mount | Verified routes | Auth notes |
|---|---|---|
| `/capsules` | GET `/registry` `/registry/{capsule_id}` `/installed` `/instances/{instance_id}`; POST `/install` `/run` `/create` `/import` `/export/{capsule_id}` `/{capsule_id}/certify|activate|suspend|archive`; DELETE `/installed/{installation_id}` (14) | `install:capsule`, `execute:research`, `require_role("voyant-engineer")` (create/import/export), `require_role("voyant-admin")` (certify/activate/suspend/archive) |
| `/admin/capsules` | GET `/capsules`; POST `/capsules/{capsule_id}/activate|suspend|archive` (4, `apps/admin_panel/api_governance.py`) | shipped `view-capsules.ts` binding |
| `/mcp-gateway` | GET `/tools/list` (permission-filtered discovery); POST `/tools/call` (gated invocation; DENY → zero result leakage + audit) | `read:*` router + per-tool `execute:tool:<name>` |
| `/approvals` | GET `""` `/history` `/rules`; POST `""` `/rules`; PUT `/{approval_id}/approve|reject` (7) | `write:approvals`; non-admin list = own requests only |
| `/governance` | `security-policies` CRUD (5), `abac-policies` CRUD (5) + POST `/abac/evaluate`, `cell-security-policies` CRUD (5) + POST `/cell-security/check`, `row-security-policies` + POST `/rls/check` + GET `/rls/policies`, `masks`/`column-masks`/`column-mask-defs` CRUD, `classifications`, `catalog`, `lineage-graph`, `gdpr/*`, `quotas/*` | lattice + simulator binding: `/governance/abac/evaluate`, `/rls/check`, `/cell-security/check` are the live "Check access" (`08 §7`) analogues |
| `/uptp` | POST/GET `/templates`; GET/PUT/DELETE `/templates/{template_id}`; POST `/templates/validate`; POST/GET `/instances`; GET `/instances/{instance_id}`; POST `/instances/{instance_id}/cancel` (10) | UPTP marketplace packages |
| `/ml/agents` | GET/POST `/agents`; GET/PUT/DELETE `/agents/{agent_id}`; POST/GET `/agents/{agent_id}/evaluations`; POST `/evaluations/{eval_id}/run` (8) | shipped Agent Control Center data source |
| `/intent` | POST `…/query` `…/execute`; GET `…/config` `…/cache/stats`; POST `…/cache/clear` (5) | **verified gap:** mount `/intent` × route `/intent/query` composes the known double prefix (`/v1/intent/intent/query`); design shorthand `/intent/query` |
| WS | `ws/agents/` → `VoyantConsumer` channel `agent_events` (`agent_definition.*`, `agent_session.*`, `agent_evaluation.completed`) | shipped Live Sessions feed |

**Verified UI gaps (honesty):** `view-mcp.ts` calls `/admin/mcp/tools`, `/mcp/tools/{name}/invoke`, `/mcp/invoke` — **none of these are mounted**; only `/mcp-gateway/tools/list|call` exist. The tool picker in `view-agents*.ts` renders a **static `MCP_TOOLS` array**, not the gateway's filtered list (pre-fix marker kept: the first text named both `view-agents*.ts` and `view-mcp.ts` — **RESOLVED 2026-12-16** for the Playground: `view-mcp.ts` binds `/mcp-gateway/tools/list|call` only and its static catalog is deleted; **follow-up 2026-12-16:** the agent tool picker half is RESOLVED too — `view-agents*.ts` binds `GET /mcp-gateway/tools/list` as the picker's only row source (fail-closed reason + retry + zero rows on deny/5xx, never a guessed tool list) and the static `MCP_TOOLS` array is deleted entirely (pre-fix record kept: the picker half rendered `spec-only · gap` until this re-point; proven `e2e/tool-sheet-mapping.spec.ts` 15/15)). Provisioning Studio / Grant Studio / Tools-tab / marketplace screens do not exist yet (API-side, grant persistence beyond `/governance/*policies*` remains `spec-only`; activation-gating beyond `certify→activate` **RESOLVED 2026-12-16** — the CRUCIBLE eval gate is live: `apps/evals/gate.py::evaluate_gate` runs on every activation path (`POST /ml/agents/{agent_id}/activate` + `PUT` `status="active"`), fail-closed with denial receipt; **follow-up 2026-12-16:** the two-step law is complete — the **human decision item** (07 G-03 · AC-08-903) is live too: `apps/ml_platform/activation.py::request_activation` opens ONE `action_execution` item in `/approvals` carrying the gate verdict as evidence (REJECT-SELF refused by the existing `decision_gate`) and `apply_activation` applies `status="active"` only on an approved, human-decided item (reject/timeout/auto-approve ⇒ never active); pre-fix marker kept: was `spec-only`).

## 11. Palantir traceability (`VOY-DESIGN-08`) + why-we-differ

| ID | Surface | Anchor | Clone decision |
|---|---|---|---|
| VOY-UIUX-F-07-01 | Agent Control Center | §5 Agent Stack (definition, preview, session debugging) | CLONE+AGENTIC — sessions replay includes the agent's context |
| VOY-UIUX-F-07-02 | Provisioning Studio | §5 Chatbot Studio config tabs + typed tool picker | CLONE+AGENTIC — **eval-gated activation is our edge** (verified Palantir gap, `08 §9`) |
| VOY-UIUX-F-07-03 | Grant Studio | §7 granular policy builder + Check access + access graph | CLONE+AGENTIC — governs *agents* first, effective-permission simulator in front |
| VOY-UIUX-F-07-04 | Tools tab | §5 typed tool picker + confirm-before-write | CLONE+AGENTIC — stricter: permission-gated at the gateway, unpermitted = invisible |
| VOY-UIUX-F-07-05 | Approvals (consume) | §7 Request access + Approvals inbox | CLONE+AGENTIC — single-rejection semantics + batch rules → policy |
| VOY-UIUX-F-07-06 | MCP Playground | §5 MCP Inspector | CLONE (must bind to the *real* gateway, see §10 gaps) |
| VOY-UIUX-F-07-07 | Capsules + UPTP marketplace | §5 pro-code agents / code repo templates | CLONE+AGENTIC — install is a grant request, not a download |

**Benchmark citations (both mandatory anchors):**

- **(a) `08-PALANTIR-BENCHMARK.md` §8 must-clone features implemented here:** **#12** typed agent tool picker + confirm-before-write + citations → F-07-02/04/06 (governed catalog picker, confirm-before-write on every tool toggle and Invoke, `InvokeResult` carries `required_permission`/`policy_refs`/`audit_id` as citations); **#15** access grants + request-access + Approvals inbox → F-07-03/05; **#14** session debugging timeline → F-07-01 session replay of what the agent saw and called.
- **(b) `research/leading-systems-benchmark.md` register:** §2.2 "Agent provisioning, tools, guardrails — Palantir Foundry AIP-class — 07 agents-mcp-capsules — **covered** — eval-gated activation (exceed)"; §2.2 "Data apps / marketplace add-to-agent — Octoparse Data Hub — 06f + 07 — `partial` — install = grant request"; §2.2 "Marketplace capsules; install = grant request — 21 + 07 — `partial`" (anchor `POST /capsules/install` `live`, catalog `spec-only · gap`). **Where we exceed:** eval-gated activation is a hard precondition of any agent going live — verified absent in Palantir (`08 §9`) — plus REJECT-SELF enforcement and invisible-until-permitted tool discovery. **Honesty:** Provisioning Studio / Grant Studio / Tools-tab UI remain `spec-only` over live APIs (§10); activation-gating beyond `certify→activate` **RESOLVED 2026-12-16** (CRUCIBLE gate live — `apps/evals/gate.py` + `apps/ml_platform/activation.py`, every activation path gated, fail-closed with denial receipt; **follow-up 2026-12-16:** the human activation decision is live as well — the two-step law of J3: gate pass opens ONE `action_execution` approval item with the gate verdict as evidence and `status="active"` takes effect only on an approved, human-decided item; pre-fix marker kept: was `spec-only`); the shipped MCP Playground **RESOLVED 2026-12-16** — it binds the real gateway (`/mcp-gateway/tools/list|call`) only and fail-closes with reason + receipt + retry (pre-fix marker kept: it bound unmounted routes (§10 gap) `[unverified]` as a user-facing flow).

## 12. Flows — `VOY-DESIGN-10` J3 + J5, Mermaid

**J3 — Agent provisioning (create → tools → grants → evals → live):**

```mermaid
flowchart LR
  T[Template] --> CH[Charter - mission, limits, scopes]
  CH --> TL[Tools tab - habilitate from 80-tool catalog]
  TL --> GR[Grant Studio - permissions, expiry, permission sets]
  GR --> EV[Evals gate - CRUCIBLE suites must pass]
  EV -->|fail| TL
  EV -->|pass| CA[Canary rollout]
  CA --> AP[Activation approval - human]
  AP -->|reject| CH
  AP -->|approve| LIVE[Active - Mission Control visible]
```

**Complete action flowchart — every tool-sheet + rail action, decision points, human-only gates,
fail-closed branches, receipt writes:**

```mermaid
flowchart TD
  T1[New Agent button] --> M[Create modal - POST /ml/agents]
  T2[Tool toggle in catalog] --> RQ[Grant request created]
  T3[Grant / Revoke / Break-glass] --> GS[Grant Studio form - human executes directly]
  T4[Install capsule] --> RQ
  T5[Run capsule] --> RN[POST /capsules/run]
  T6[Playground Invoke] --> IC[POST /mcp-gateway/tools/call]
  T7[Certify / Activate / Suspend / Archive] --> LC[Lifecycle change - typed confirm]
  T8[Simulate effective permissions] --> SM[Read-only before/after diff]
  RQ --> AP2{Human approval gate - human-only}
  GS --> AP2
  LC --> AP2
  AP2 -->|reject| RJ[Request refused - receipt kept]
  AP2 -->|approve - never the requester| EX[Change executes]
  RN --> EX
  IC --> DW{Gateway permission check}
  DW -->|denied| DN[DENY + audit - zero result leakage]
  DW -->|allowed| RS[Tool result + InvokeResult receipt]
  EX --> EV2{CRUCIBLE eval gate before activation}
  EV2 -->|fail| FX[Activation blocked - per-case diff]
  EV2 -->|pass| LIVE2[Agent active]
  PS{Policy store reachable?} -.->|no - fail-closed| DN
  EX --> LED[Receipts ledger - audit_id + before/after]
  RS --> LED
  RJ --> LED
  DN --> LED
  LIVE2 --> LED
```

**J5 — Incident: freeze, kill, forensics:**

```mermaid
sequenceDiagram
  participant H as Human IC
  participant MC as Mission Control / Agent Control
  participant F as Kill & Forensics
  participant AU as /audit + /lineage
  H->>MC: Anomaly → Freeze all via 01 command id or Suspend per agent
  MC->>AU: sessions paused, grants held fail-closed
  H->>F: Session replay - what the agent saw and called + policy decisions
  F->>AU: snapshot + export evidence pack
  H->>MC: Revoke grants / Archive — typed confirmation, cascade preview
```

**Dual-lane sequences — agent lane (flagship) then human lane at parity (same grant artifact +
receipt shape):**

```mermaid
sequenceDiagram
  actor HU as Human - tenant admin
  actor AG as Agent - API principal
  participant GW as MCP gateway
  participant UI as Screen 07
  participant LED as Receipts ledger 15
  HU->>AG: task - widen my search tooling
  AG->>GW: GET /mcp-gateway/tools/list - discovery
  GW-->>AG: granted tools only - unpermitted invisible
  AG->>GW: POST /mcp-gateway/tools/call - execute:tool:voyant.sql
  GW-->>AG: InvokeResult - outcome + required_permission + policy_refs + audit_id
  AG->>UI: grant request + tool-toggle proposal - pending-approval
  Note over AG,HU: REJECT-SELF — the agent never approves its own request AC-AG-003
  HU->>UI: Approve in Approvals Inbox - human, not the requester
  UI->>LED: approval.decided + grant.approved - audit_id + before/after
```

```mermaid
sequenceDiagram
  actor HU as Human - tenant admin
  participant UI as Screen 07
  participant GW as MCP gateway + governance API
  participant LED as Receipts ledger 15
  HU->>UI: Grant Studio - same grant artifact as the agent request
  UI->>GW: POST /governance/abac/evaluate - simulator before/after
  GW-->>UI: verdict + policy refs
  HU->>UI: Grant with expiry + justification
  UI->>LED: grant.approved - identical receipt shape
  HU->>UI: Playground Invoke - execute:tool:voyant.sql
  UI->>GW: POST /mcp-gateway/tools/call
  GW-->>UI: InvokeResult + audit_id
  UI->>LED: tool invocation receipt - parity with the agent lane
```

## 13. Accessibility (WCAG 2.2 AA)

- Wizard step rail: real list semantics + `aria-current="step"`; state (done/todo) = text + icon, not color (1.4.1). Progress announced via `aria-live="polite"`.
- Risk classes (`read`/`write`/`destructive`) always carry icon + text label; destructive buttons use `theme.light.danger` + icon + word.
- Focus ring `border.width.focus-ring` on every control (2.4.7); modal focus trap + return-focus (shipped dialog pattern).
- The permission lattice is a real `<table>` with row/column headers and `aria-sort`; simulator diff uses `ins`/`del` semantics (screen-reader "added/removed").
- Contrast AA on both themes (`theme.light.brand-text` / `theme.dark.brand-text` for accent text). Reduced motion honored (`motion.duration.reduced`).
- Typed-confirmation dialogs: input labeled with the exact required string; error states tied via `aria-describedby`.

## 14. Telemetry + acceptance criteria

Telemetry: `agent.lifecycle.transition` (from→to, actor, role), `grant.requested|granted|revoked|break_glass|expired`, `tool.toggle.requested`, `mcp.tool.invoke` (audit_id, outcome, latency), `approval.decided` (approve/reject), `capsule.installed|activated|suspended`, `evals.gate.passed|failed`, `policy_store.unavailable`. All events tenant-scoped + actor-typed (human/agent).

| AC | Statement |
|---|---|
| AC-07-001 | Tool discovery renders exactly `GET /mcp-gateway/tools/list`; a tool the gateway denies never appears (not greyed, not counted). |
| AC-07-002 | Every grant change is retrievable from `/audit` within 1 request and the UI receipt matches (`09 AC-AG-001`). |
| AC-07-003 | An agent can never approve its own grant or activation: no affordance in UI, and the approval is refused API-side. |
| AC-07-004 | Policy-store outage: degraded banner + all grant/lifecycle mutations disabled + DENY+audit server-side; zero optimistic renders (`09 AC-AG-005`). |
| AC-07-005 | Deleting/archiving an agent shows a cascade preview (sessions, grants, capsules) and typed confirmation; receipts persist after cascade (`09 AC-AG-002`). |
| AC-07-006 | Activation cannot be requested before the CRUCIBLE suites attached to the agent report pass on the target build (eval gate); failing suites block with per-case diff. |
| AC-07-007 | Break-glass grants show a live auto-expiry clock, require a reason, and create an approval item for mandatory review. |
| AC-07-008 | The effective-permission simulator's before/after diff equals what `POST /governance/abac/evaluate` (and `/rls/check`, `/cell-security/check`) return for the same subject. |
| AC-07-009 | Capsule install renders its grant requests as `pending-approval` items; uninstalled (`DELETE /capsules/installed/{id}`) revokes them. |
| AC-07-010 | Secrets/credentials never appear in any state of this screen set, including policy traces and agent-rail proposals. |
| AC-07-011 | The tool-grant picker renders each grant explicitly (tool, scope, expiry) and previews the effective delta before it takes effect; a tool without a grant is invisible, never greyed. |
| AC-07-012 | A publish with incomplete provenance or a compile-time policy block (mask/RLS/class) is refused before execution with the blocking policy named — the refusal is a receipted DENY, never a runtime surprise. |
| AC-07-013 | Every agent plan renders a pre-flight risk rating before `execute`; risky steps route to the approval gate and cannot execute unattended. |
| AC-07-014 | Write-class tool calls require confirm-before-write (typed confirmation for destructive classes); an unconfirmed write never executes. |
| AC-07-015 | An `ASK`-class guardrail verdict interrupts the run in-flight at that step and routes it to a human decision; the interrupted agent's own continue affordance is hidden and refused (REJECT-SELF, AC-AG-003). |
