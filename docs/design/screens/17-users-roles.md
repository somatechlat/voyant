# VOY-UIUX-F-17 — Users & Roles · flagship dual-drive administration

**Compliance:** ISO/IEC/IEEE 29148:2018 · ISO 9241-11 · ISO 9241-210 · ISO/IEC 25010:2023 · WCAG 2.2 AA
**Status:** Screen specification of record (forward screen — UI `spec-only`). Honesty markers used
throughout: `live` / `partial` / `spec-only · gap` / `[inferred]` / `[unverified]`, bound to the code
inventory of 2026-12-15. No claim in this file exceeds what the mounted routers and registered MCP
tools can prove.
**ID scheme:** screens `VOY-UIUX-F-17-<nn>`; acceptance `AC-17-<nnn>`.
**Visual contract:** `docs/design/mockups/17-users-roles.html` (token-locked mockup presented for
approval before build).
**Parent docs:** `screens/13-auth-permissions.md` (identity bindings §10 — user CRUD is Keycloak-side
today) · `screens/14-approvals-inbox.md` (decision surface) · `screens/15-receipts-ledger.md`
(evidence surface) · `02-UIUX-SPEC.md` (§1.1 VOY-UIUX-D-01, §12 UI architecture v2) ·
`09-AGENTIC-ADMIN.md` (AC-AG-003 REJECT-SELF) · `10-FLOWS.md` (J4).
**Tokens:** `docs/design/tokens/voyant-tokens.json` referenced **by name only** — raw hex is a gate
violation.

---

## 1. Purpose + user stories

Users & Roles is the **flagship dual-drive screen**: the place where "tell the agent" and "do it
yourself" produce *the same artifact at parity*, and where the approval gate is the product. Lane A:
the human states an intent ("add carlos@acme.ec as Analyst in acme-prod") → the agent **drafts** the
invite (user, role, tenant, scopes, lease) → the human approves (REJECT-SELF: the agent never
approves its own request). Lane B: the human fills the manual form and sends. Both lanes converge in
one pending queue, one users table, one receipts ledger.

- **US-17-A** *Tenant admin:* "As an admin, I say what I want in one sentence and get a complete,
  reviewable invite draft — or I just fill the form myself; both land in the same queue."
- **US-17-B** *Operator:* "As an operator, I see every pending item's provenance (`agent-drafted` vs
  `manual invite`) and act on it — approve, amend, reject — without leaving the screen."
- **US-17-C** *Agent (operator role):* "As an agent with granted tools, I draft user and role
  changes with scopes and blast radius, and I never approve my own drafts (REJECT-SELF)."
- **US-17-D** *Auditor:* "As an auditor, I open any user and see who requested it, who approved it,
  what changed (before → after) and the policy trace — every change is a receipt."
- **US-17-E** *New admin:* "As a fresh tenant admin, I read the roles matrix (what each role can and
  cannot do) before I grant anything."

### 1.1 DUAL-DRIVE (VOY-UIUX-D-01) — agent lane / human lane / meeting points

| Lane | Surface on this screen | Powers | Limits |
|---|---|---|---|
| Agent-driven | **Lane A** "1 · Tell the agent" (intent field) + agent overlay + INBOX needs-you items; draft tool `voyant.users.draft` (visual contract — `spec-only · gap`, §9) | drafts invites, role changes, suspensions with scopes/lease/blast radius; executes within grants after approval | **never approves its own request** (REJECT-SELF, AC-AG-003 — affordance hidden + service DENY); never sees secrets; never edits its own principal's grants |
| Human-driven | **Lane B** "2 · Or do it yourself" manual form · pending-queue decisions · users table row actions · roles matrix · tool-sheet | author the identical artifacts directly; approve / amend / reject / suspend / restore / revoke | every agent-drafted item still passes the approval gate (J4); escalation beyond own grants is DENIED |

**Where the lanes meet:** (1) **approval gate** — every agent-drafted invite/role change lands in the
pending list and in `/approvals` (screen 14) with the draft diff; the human decision is the only
creator of the artifact; (2) **shared receipts** — both lanes write the same receipt shape (`audit_id`
`invitation-42`, actor, lane, before/after, undo = revoke invite) into the one ledger (screen 15).
The parity rule (VOY-UIUX-D-01) is *verifiable* here: both lanes produce identical artifact schemas
(AC-17-001) — there is no "agent-created user" that behaves differently from a manual one.

**VOY-UIUX-D-02 (LLM-agnostic law):** the agent lane runs through an
**LLM (configurable, System Settings)** (`18`); no model branding appears in drafts, policy traces,
receipts or transcripts — provenance chips name the *lane* ("agent-drafted" vs "manual invite"),
never a vendor.

### 1.2 Requirement register (shall)

| ID | Requirement (shall) | AC |
|---|---|---|
| VOY-UIUX-F-17-01 | The add-user panel shall offer both lanes at parity: the agent draft and the manual form shall produce the identical artifact schema (email, role, tenant, scopes, lease) and receipt shape | AC-17-001 |
| VOY-UIUX-F-17-02 | Agent-drafted invites and role changes shall remain `pending-approval` until a human decision; REJECT-SELF shall be enforced twice (affordance hidden + service refuses fail-closed) | AC-17-002, AC-17-003 |
| VOY-UIUX-F-17-03 | The manual form shall create the same invite artifact directly (human lane), receipted, with a stated expiry | AC-17-004 |
| VOY-UIUX-F-17-04 | The pending list shall distinguish `agent-drafted` (act) from `manual invite` (sent) items with expiry dates and deep links to the decision surface | AC-17-005 |
| VOY-UIUX-F-17-05 | The users table shall render name, role, tenant, status, last-seen with status as icon + label + text, and per-row actions hidden (never disabled) when unpermitted | AC-17-006 |
| VOY-UIUX-F-17-06 | The roles matrix shall document the five canonical roles (Admin · Operator · Analyst · Viewer · Service-account) with their powers and limits, plus the `role = System` platform tier; this document owns the canonical taxonomy (O-20) and its single `[inferred]` Keycloak mapping table (§5); role escalation shall require admin and render policy-trace verdicts truthfully | AC-17-007 |
| VOY-UIUX-F-17-07 | The inspector shall show the role-change diff (before → after, scopes, lease, blast radius) computed from the draft — never hand-written | AC-17-008 |
| VOY-UIUX-F-17-08 | Every user/role change (invite, approve, reject, amend, suspend, restore, revoke) shall write a receipt into the shared ledger (screen 15); undo is a new receipt | AC-17-009 |
| VOY-UIUX-F-17-09 | The screen shall enforce tenant binding (`X-Tenant-ID` ↔ JWT) and fail-closed states per §6 with no optimistic rows | AC-17-010 |
| VOY-UIUX-F-17-10 | An Operator may approve invites ONLY when the invite carries no derived role grants (pure membership); any role-bearing invite shall escalate to an Admin approver (G-07) | AC-17-011 |

## 2. High-fidelity annotated mock (dual-drive add-user · pending · users · roles · inspector)

```
┌────────────────────────────────────────────────────────────────────────────────────────────────┐
│ A SHELL SIDEBAR (collapsible)  VOYANT .AI      nav: … Agents & MCP · Approvals [3] · Receipts … │
├────────────────────────────────────────────────────────────────────────────────────────────────┤
│ B TOPBAR — Users & Roles · administración · dual-drive: el agente redacta, tú apruebas —        │
│    o lo haces tú     [☰ Menú][◫ Inspector][💬 YACHAQ.AI] [🔔] [MR María Ruiz · Admin · acme-prod ▾]│
├────────────────────────────────────────────────────────────────────────────────────────────────┤
│ C CANVAS                                                                                        │
│  ── Dual-drive · add a user two ways ──────────────────────────────────────────────────         │
│  ┌ D LANE A — 1 · Tell the agent ─────────────┐  ┌ E LANE B — 2 · Or do it yourself ──────┐    │
│  │ ✨ field: "Agrega a carlos@acme.ec como     │  │ mail  email · carlos@acme.ec            │    │
│  │    Analista en acme-prod…"                 │  │ rule  role · Analyst ▾                  │    │
│  │ El agente redacta usuario, rol y scopes →  │  │ apt   tenant · acme-prod ▾              │    │
│  │ tú apruebas. REJECT-SELF: el agente jamás  │  │ [person_add Send invitation]            │    │
│  │ aprueba su propia solicitud.               │  └────────────────────────────────────────┘    │
│  │ [task_alt Approve invite] [close Reject]   │                                                │
│  └────────────────────────────────────────────┘                                                │
│  ── Pending · agent-drafted ────────────────────────────────────────────────────────           │
│  F PENDING LIST — smart_toy Carlos Pérez · Analyst · acme-prod · drafted by agent · 4 min ago ·  │
│     waiting for you                          [act]                                             │
│                  person_add Ana Torres · Viewer · acme-lab · manual invite · sent ·             │
│     expires 2026-12-22                     [sent]                                              │
│  ── Users ─────────────────────────────────────────────────────────────────────────            │
│  G USERS TABLE                                                                                   │
│   Name             Role      Tenant      Status            Last seen      (actions)            │
│   María Ruiz       Admin     acme-prod   [ACTIVE]          now            [edit Edit]           │
│   Diego Vásquez    Operator  acme-prod   [ACTIVE]          12 min         [edit Edit]           │
│   Lucía Fernández  Analyst   acme-lab    [SUSPENDED]       3 d            [refresh Restore]     │
│  ── Roles · what each can do ──────────────────────────────────────────────────────            │
│  H ROLES MATRIX                                                                                  │
│   Admin           todo · except secrets de otros (all · except others' secrets)                │
│   Operator        run · approve · undo · no roles                                               │
│   Analyst         read · query · comment                                                        │
│   Viewer          read masked · no export                                                       │
│   Service account scoped · lease-bound · no login                                               │
├────────────────────────────────────────────────────────────────────────────────────────────────┤
│ I INSPECTOR — User detail · selected: Carlos Pérez · carlos@acme.ec · invite pending ·          │
│    drafted by agent [PENDING]                                                                   │
│    Role change · before → after: before — (new user) · after Analyst · acme-prod ·               │
│    scopes read:data · read:lineage · lease 90d · revocable · blast radius 1 user · 0 resources  │
│    Policy trace: requester ≠ approver (REJECT-SELF) · agent drafted · human approves [PASS]     │
│                 role escalation requires admin · approver role = Admin               [PASS]     │
│    RECEIPT invitation-42 · decision PENDING · human-only · undo: revoke invite                  │
├────────────────────────────────────────────────────────────────────────────────────────────────┤
│ J TOOL-SHEET (bottom · per-screen tools)             Tools · Users & Roles        [⌄ collapse]  │
│   [Add user] [Ask agent to add] [Edit role] [Suspend] [Access audit]                            │
└────────────────────────────────────────────────────────────────────────────────────────────────┘
  K AGENT — floating bubble → chat window over the screen (MIN/MAX/CLOSE · background visible):
     "Redacté la invitación: Carlos Pérez · Analyst · acme-prod, scopes read-only, lease 90d.
      No puedo invitar yo mismo (REJECT-SELF)…" · tool voyant.users.draft · RECEIPT invitation-42.
  L INBOX — bell → full inbox window over the screen (never floating cards):
     needs-you (invite drafts) · updates & receipts (decision receipts).
```

## 3. Layout regions (→ tokens)

| Region | Purpose | Geometry / tokens |
|---|---|---|
| A Shell sidebar | Global navigation (collapsible, C-43) | `layout.sidebar-width` / `layout.sidebar-collapsed`, `theme.light.surface-sidebar` |
| B Topbar | Title + dual-drive subtitle, pane toggles, bell, userchip (C-42) | `layout.content-padding`, `theme.light.surface-elevated`, `zIndex.sticky` |
| C Canvas | Screen content column | `layout.content-padding`, `theme.light.surface-page` |
| D Lane A panel | "1 · Tell the agent": intent field + REJECT-SELF note + decision chips | C-46 `voyant-dual-drive-add-user`; `theme.light.surface-card`, `radius.md`, `shadow.sm` |
| E Lane B panel | "2 · Or do it yourself": manual invite form | same card tokens; `.field` inputs `theme.light.surface-input`, `radius.full` |
| F Pending list | Agent-drafted vs manual invite rows with chips | `.list` rows 40px (`layout.table-row-height`); chips C-45 |
| G Users table | User directory rows + row actions | C-31 `voyant-datatable-v2` contract; `role="table"` + `aria-label` |
| H Roles matrix | What each role can/cannot do (five roles) | `.kv` rows on `theme.light.surface-card`; mono value column |
| I Inspector | Selected-user detail: diff, policy trace, receipt | `layout.detail-panel-width` (400px) → 48px; `theme.light.surface-card` |
| J Tool-sheet | Per-screen tools | C-39 `voyant-tool-sheet`; `theme.light.surface-elevated`, `shadow.glass` |
| K Agent overlay | Bubble → big chat window over screen | C-40 `voyant-agent-overlay`; `zIndex.overlay` |
| L Inbox overlay | Full inbox window over screen | C-41 `voyant-inbox-overlay`; `zIndex.overlay` |

## 4. Buttons & controls

| Control | Class | Behavior |
|---|---|---|
| Lane A intent field (submit `Cmd+Enter`) | input + propose | Agent drafts invite/role change → `pending-approval` + needs-you item + receipt `invitation-42` (draft) — never auto-creates |
| `Approve invite` (Lane A chips) | primary | **Human-only decision** → invite created + receipt; hidden/disabled when REJECT-SELF applies (actor == requester, AC-AG-003) |
| `Reject` (Lane A chips) | secondary | Human-only decision → draft rejected + `rejected` receipt; draft stays queryable |
| `Send invitation` (Lane B) | primary | Human-lane creation of the identical artifact + receipt (actor=human) + expiry stated |
| Pending row `act` chip | pill (danger-paired) | Opens inspector decision card (diff, policy trace); decision affordances live there and in `/approvals` (14) |
| Pending row `sent` chip | pill (neutral) | Manual invite status; opens invite detail with expiry/revoke |
| Users row `Edit` | ghost xs | Opens role-change diff composer (before → after) — human-lane edit |
| Users row `Restore` | ghost xs | Restores a SUSPENDED user (typed confirm) + receipt |
| `Suspend` (tool-sheet) | danger-outline | Typed confirmation + cascade preview (sessions killed, leases intact) + receipt |
| `Access audit` (tool-sheet) | secondary | Deep-links the user's decision/receipt history (`/audit` filter) |
| Agent overlay decision chips | primary / secondary / danger-outline | Approve / Amend / Reject on the agent's own draft — **Approve hidden for the requesting principal** (REJECT-SELF) |

## 5. Forms & fields

**Lane A intent capture (single field):** free-text sentence (e.g. `Agrega a carlos@acme.ec como
Analista en acme-prod`); the agent draft derives `email`, `role`, `tenant`, `scopes`, `lease` and
renders them as the reviewable diff in the inspector (C-22). Draft tool name `voyant.users.draft` is
the visual-contract label — `[unverified] · pinned at implementation` (§9/§10).
**Lane B manual invite form:** `email` (required, RFC-shaped) · `role` (select: Admin · Operator ·
Analyst · Viewer · Service account) · `tenant` (select from `GET /v1/admin/tenants`, `live`).
**Role-change composer (Edit):** `role_after` select + `scopes` (derived defaults per role) +
`lease` (default 90d, revocable) + `reason` (required for audit).
**Inspector diff card (verbatim content):** `before` / `after` / `scopes` / `lease` /
`blast radius` (e.g. `1 user · 0 resources`) — all computed from the draft artifact, never free text.
**Roles matrix (region H, verbatim content):**

| Role | Powers & limits (mockup text) |
|---|---|
| Admin | `todo · except secrets de otros` (all — except other principals' secrets) |
| Operator | `run · approve · undo · no roles` |
| Analyst | `read · query · comment` |
| Viewer | `read masked · no export` |
| Service account | `scoped · lease-bound · no login` |

**Canonical taxonomy owner (O-20).** This document owns the canonical five-role set above plus one
platform tier — `role = System` (the config-governance tier of `18`; NOT a tenant role: it governs
platform configuration, never emergency freeze — G-01). Every other screen's permission matrix
(`09`/`12`/`13`/`15`/`16`/`18`) references this set and never redefines it.

**The ONE backend mapping table** (Keycloak realm roles) — `[inferred] · pinned at implementation`,
cited from `13 §10`; this is the single `[inferred]` mapping in the product (O-20):

| Canonical role (this file) | Keycloak / JWT realm mapping `[inferred]` |
|---|---|
| Admin | `voyant-admin` (shipped JWT role map, `13 §8`) |
| Operator | `voyant-engineer` |
| Analyst | `voyant-analyst` |
| Viewer | `voyant-viewer` |
| Service-account | client-credentials principal (`POST /v1/auth/token`) — no realm login |
| `role = System` (platform tier) | `voyant-admin` + `write:settings` grant |

## 6. State matrix (all nine states, per `09 §8`)

| State | Rendering rule |
|---|---|
| **empty** (new tenant, zero users beyond owner) | Editorial voice (`typography.family.editorial`, italic): "You're the first — invite your team two ways." + both lanes visible; users table replaced by the voice, not a bare grid |
| **loading** | Skeleton rows/cards (`theme.light.surface-card-hover`, `motion.duration.slow` shimmer) + `aria-live="polite"` status |
| **denied (403/401)** | Hard denial card: reason (`admin.users` missing / tenant binding), request id, "no data shown" — never an empty table. JWT↔`X-Tenant-ID` mismatch → 403 card citing `tenant-binding` (parity `06a §6`) |
| **degraded (policy store down)** | Fail-closed banner `theme.light.warning-bg` + icon + label: "Governance unavailable — invitations are denied". `Approve invite`, `Send invitation`, `Suspend` disabled; no optimistic rows (`09 §8`) |
| **partial-data** | A user field whose feed failed renders `unavailable` + last-success timestamp; `last seen` older than its refresh window carries `stale` badge (C-45) |
| **pending-approval** | Every agent-drafted item carries `pending-approval` + `act` chip + "review in Approvals" (14) + provenance lane; the decision never pre-applies |
| **conflict** | Two humans deciding the same item → conflict banner with both revisions, `Amend` / `Overwrite` (typed confirm); the resolution writes a new receipt (forward-only) |
| **offline** | WS/status drop → footer badge "Offline" within `motion.duration.slow`; all mutating buttons disabled; table values remain visible labeled with capture time |
| **long-text / i18n** | ES-EC/EN strings wrap at `spacing.4`; long emails/realm names truncate with ellipsis + full value on focus (title + aria-label); locale dates; German-length labels wrap, never clip |

## 7. Interactions + keyboard map

| Key | Action |
|---|---|
| `Cmd+K` | Command palette (global; deep-links `/admin/users?focus=…`) |
| `Cmd+Enter` | Submit Lane A intent (creates draft → pending; never an approval) |
| `A` / `M` / `R` (on a pending item) | Approve / Amend / Reject — **absent when REJECT-SELF applies** |
| `↑` / `↓` (pending list / users table) | Move between rows |
| `E` (on a row) | Open inspector decision card for that item |
| `N` | Focus Lane B email field (manual invite) |
| `Esc` | Close overlay/panel/form; clears selection |
| `?` | Keyboard map overlay |

Focus order: A → B → D → E → F → G → H → I → J → K/L (overlays last, per shell law `00`).

## 8. Permission & tenant matrix

| Action | Tenant admin | Operator | Analyst | Auditor | Agent (API principal) |
|---|---|---|---|---|---|
| View users table + roles matrix | ✔ | ✔ | ✔ (masked) | ✔ (own tenant) | ✔ if `read:*` + permitted tool |
| Draft invite/role change (Lane A) | ✔ | ✔ | ✖ | ✖ | ✔ **propose only** (draft tool, granted) |
| Send manual invite (Lane B) | ✔ (`admin.users`) | ✖ | ✖ | ✖ | ✖ never |
| Approve / Amend / Reject | ✔ | ✔ **if not the requester** (REJECT-SELF); **G-07: pure-membership invites only** — an invite carrying any derived role grant escalates to an Admin approver | ✖ | ✖ | ✖ **never** (AC-AG-003; affordance hidden + service DENY) |
| Edit role / Suspend / Restore | ✔ (`admin.users`) | ✖ | ✖ | ✖ | ✖ never (esc. requires admin) |
| Revoke invite (undo) | ✔ | ✔ own drafts | ✖ | ✖ | ✖ |
| Access audit / receipts | ✔ | ✔ own scope | ✔ (read) | ✔ (read + export) | ✔ read via granted tools |
| Grant itself roles/grants | ✖ (escalation rule) | ✖ | ✖ | ✖ | ✖ **never** — self-grant denied fail-closed |

Tenant rule: every route is tenant-scoped (`X-Tenant-ID` bound to JWT; mismatch 403). Cross-tenant
`user_id`/`invitation_id` → 404/403, never a leak; service accounts are lease-bound and cannot log
in (`no login` per roles matrix).

## 9. AGENT CONTRACT (this screen)

- **Tools invocable here (registered names, via `POST /mcp-gateway/tools/call`):** the visual
  contract shows `voyant.users.draft` — `[unverified] · pinned at implementation` from
  `GET /mcp-gateway/tools/list`; the UI renders exactly the gateway's filtered set (fail-closed,
  `09 §1`). No user-write tool may be assumed to exist until it appears in that list (`spec-only ·
  gap`, §10).
- **Approval-required:** every agent-drafted invite, role change, suspension or grant — always
  `pending-approval` (J4). A draft is not a user.
- **Forbidden moves:** approving/rejecting its own request (REJECT-SELF — hidden affordance + service
  DENY + denial receipt); creating users outside the draft→approve path; granting itself roles,
  scopes or grants; seeing secrets; acting on another tenant's identifiers; retrying a DENY silently.
- **Receipts:** draft creation, decisions and revocations each write receipts (`invitation-42`-style
  ids, actor, lane, before/after, `undo: revoke invite`) into the shared ledger (screen 15) —
  identical shape in both lanes.
- **Escalation rule:** role escalation requires an admin approver; an agent whose draft elevates
  privileges always surfaces the `role escalation requires admin` policy-trace row before the
  decision is possible. G-07 applies to human approvers too: an Operator may approve only
  pure-membership invites (no derived role grants); any role-bearing invite escalates to Admin.

## 10. API bindings (verified against mounted routers, inventory 2026-12-15)

| Mount | Routes | Status | Used by |
|---|---|---|---|
| `/v1/admin` | `GET /tenants` (tenant_id, realm, counts, last_activity) | `live` (verified `13 §10`) | Lane B tenant select |
| `/v1/auth` | `GET /me` (current admin identity/role) | `live` (verified `13 §10`) | Role gate, REJECT-SELF actor comparison |
| `/v1/auth` | `POST /token` (client credentials = agent/service principals) | `live` (verified `13 §10`) | Service-account lane semantics |
| User directory / invite / role-assignment API | — | **`spec-only · gap`** — user CRUD is Keycloak-side today; no console endpoint verified (`13 §10`) | Users table, invites, role changes |
| Agent draft tool `voyant.users.draft` | via `POST /mcp-gateway/tools/call` | `[unverified] · pinned at implementation` (visual-contract name) | Lane A |
| Approvals / audit feeds | `/approvals`, `/audit` | `[inferred] · pinned at implementation` from `GET /mcp-gateway/tools/list` | Pending list grouping, Access audit |

**Gap register (honest, per inventory 2026-12-15):**
- **No user-directory API verified:** `GET /v1/auth/me` is the only verified user read and Keycloak
  owns user CRUD (`13 §10`) — the console's user table, invite lifecycle (send/accept/expiry),
  role assignment and suspend/restore are **`spec-only · gap`**; every route shaped for them is
  `[unverified] · pinned at implementation`. The screen must not imply a shipped directory write.
- **Invite lifecycle values** (e.g. `expires 2026-12-22`, `lease 90d`) are design defaults
  `[inferred]`; server-enforced clocks pinned at implementation.
- **`voyant.users.draft`** is a visual-contract label only; exact tool spelling is reconciled from
  `GET /mcp-gateway/tools/list` at implementation (parity `06a §9` naming caution).
- **Role → realm-role mapping** (Admin/Operator/Analyst/Viewer/Service-account ↔ Keycloak) is
  `[inferred]` until pinned; the five-role matrix is the product contract regardless of backend
  naming.

## 11. Benchmark traceability (`research/leading-systems-benchmark.md`) + why-we-differ

| Requirement ID | Screen surface | Benchmark anchor | Why we differ |
|---|---|---|---|
| VOY-UIUX-F-17-01 | Dual-drive add-user panel (lane A/B parity) | §4 exceed matrix "Agent drafts → human approves: every feature (dual-drive law)" — EXCEED | Both lanes are first-class and produce identical artifacts; no leading system shows the parity this explicitly |
| VOY-UIUX-F-17-02 | Pending list + REJECT-SELF | §4 "Self-approval ban for agents" — EXCEED | Enforced twice (affordance hidden + service DENY) and *visible as policy trace* before the decision |
| VOY-UIUX-F-17-05 | Users table | `08-PALANTIR-BENCHMARK` §7 Users/Groups/Tokens/OAuth — CLONE+AGENTIC | Voyant principals include agents/service accounts with lease semantics (`13 §11`) |
| VOY-UIUX-F-17-06 | Roles matrix (five roles) | `08 §7` role administration — SIMPLIFY | Five legible roles with hard limits (`no login`, `read masked · no export`) instead of raw permission sprawl |
| VOY-UIUX-F-17-07 | Before → after diff + blast radius | §2 Databricks "impact before change" lineage — CLONE | Diff, blast radius and policy trace are shown *before* the approval, not after |
| VOY-UIUX-F-17-03/08 | Invite lifecycle + receipted undo | `08-PALANTIR-BENCHMARK` §8 #15 access grants + Request-access-computing-everything + Approvals inbox — CLONE+AGENTIC | The full need → approval loop with the agent drafting at parity and `undo: revoke invite` as a new receipt |
| VOY-UIUX-F-17-02 | Pending list + decision chips | `08-PALANTIR-BENCHMARK` §8 #3 action types spine + undo — CLONE+AGENTIC | Every invite/role decision is an action-log entry with before/after and REJECT-SELF visible as policy trace |
| VOY-UIUX-F-17-06 | Role grants & escalation | `research/leading-systems-benchmark.md` §2.1 "Unity Catalog grants/tags/classification" — status `partial` (AEGIS policies + clearances `live`; auto-classification scan not shipped) — honesty note: grants are governed `live`, classification remains an RFP row | Escalation renders the *service* verdict before the decision — never a UI-invented PASS |

**Where we exceed:** the whole invite lifecycle is a *governance demo*: draft → policy trace →
human decision → receipt → undo-as-revoke. Self-approval is impossible by construction.

## 12. Flows — `VOY-DESIGN-10` J4 (extended identity administration) + Mermaid

```mermaid
flowchart TD
  E1[Entry - tool-sheet Add user or Ask agent to add] --> AU[Add-user panel - both lanes at parity]
  E2[Entry - pending list act chip] --> PD[Inspector decision card]
  E3[Entry - inbox bell overlay] --> PD
  E4[Entry - agent bubble overlay] --> PD
  E5[Entry - users table row actions] --> UR[User row actions]
  AU --> LA[Lane A - intent field submit Cmd+Enter]
  LA --> DR[Agent draft - email role tenant scopes lease]
  DR --> PQ[pending-approval + INBOX needs-you + draft receipt]
  PQ --> RS{Actor == requester}
  RS -->|yes| HD[Approve hidden - REJECT-SELF]
  RS -->|no| DG{Human decision}
  DG -->|Approve invite| CI[Invite created + receipt]
  DG -->|Amend| DR
  DG -->|Reject| RR[Rejected receipt - draft retained]
  DR -.-> DY[DENY + denial receipt - AC-AG-003]
  AU --> LB[Lane B - manual invite form]
  LB --> VF{Email valid + tenant binding}
  VF -->|no| ER[Inline errors]
  ER --> LB
  VF -->|yes| CI
  PD --> ESC{Role escalation in diff}
  ESC -->|yes| AOK{Approver is admin}
  AOK -->|no| DD[DENY - policy trace shows service verdict]
  AOK -->|yes| CI
  ESC -->|no| CI
  UR --> ED[Edit role - diff composer before to after]
  ED --> CI
  UR --> SP[Suspend - typed confirm + cascade preview]
  SP --> CI
  UR --> RS2[Restore SUSPENDED - typed confirm]
  RS2 --> CI
  UR --> AA[Access audit deep-link]
  AA --> RC
  CI --> RC[Receipt - actor + lane + before/after + undo revoke invite]
  RC --> L[Shared ledger - screen 15]
  CI -.-> FC[Degraded policy store - Approve Send Suspend disabled fail-closed]
  CI -.-> TN[JWT vs X-Tenant-ID mismatch - hard 403 card]
```

**Agent lane:**

```mermaid
sequenceDiagram
  actor H as Human - tenant admin
  participant S as Screen 17 Users and Roles
  participant A as Agent - LLM configurable in System Settings
  participant G as MCP gateway
  participant L as Receipts ledger 15
  H->>A: add carlos@acme.ec as Analyst in acme-prod
  A->>G: voyant.users.draft - unverified pin
  G-->>A: audit_id + draft invitation-42
  A->>S: draft in Lane A + pending list + INBOX needs-you
  Note over A,H: REJECT-SELF - Approve hidden for the requesting agent
  H->>S: Approve invite - human decision
  S->>L: approval.decided + invitation-42 receipt
  Note over S,L: undo = revoke invite - new receipt
```

**Human lane (parity):**

```mermaid
sequenceDiagram
  actor H as Human - tenant admin
  participant S as Screen 17 Users and Roles
  participant K as Identity backend - Keycloak-side
  participant L as Receipts ledger 15
  H->>S: tool-sheet Add user - Lane B manual form
  H->>S: Send invitation - email role tenant scopes lease
  S->>K: create invite - directory write unverified pin
  K-->>S: invite id + expiry
  S->>L: invite sent receipt - actor human - lane human
  H->>S: Suspend user - typed confirm + cascade preview
  S->>L: users.suspended receipt - before ACTIVE after SUSPENDED
  H->>S: Restore user
  S->>L: users.restored receipt - undo = new receipt
  Note over S,L: identical artifact schema as the agent lane
```

- The flowchart above is the **complete action map** of the module: every §4 control (Lane A chips,
  Lane B form, pending rows, table row actions, inspector decisions, overlay chips), the REJECT-SELF
  and role-escalation gates, the fail-closed branches and every receipt write.
- Lane rule: both lanes converge on one artifact schema and one receipt shape (parity `06a §12`).
- J2/J8 coupling: decisions surface in Approvals (14), evidence in Receipts (15), actors in `/audit`.

## 13. Accessibility (WCAG 2.2 AA)

- Focus ring: `border.width.focus-ring` (2px) `theme.light.border-focus` + 2px offset, always
  visible (2.4.7); every chip, row and decision control is keyboard-reachable in the §7 order.
- Color never the only signal (1.4.1): `ACTIVE`/`SUSPENDED`/`PENDING`/`act`/`sent` render as
  icon + label + text (C-45); PASS/FAIL policy-trace rows pair icons with words.
- Contrast: body text `theme.light.text-primary` on `theme.light.surface-card` (AA); brand text via
  `theme.light.brand-text` (2-step ramp, `01-COLOR §4`); danger uses the 700-step on its wash.
- Live regions: draft arrivals and decisions announce via `aria-live="polite"`; denied/failed
  decisions use `role="alert"`.
- Dialogs (`Suspend`, `Restore`, typed confirmations): `role="dialog"` `aria-modal="true"` + focus
  trap + `Esc`. Tables `role="table"` with `aria-label`; row actions name the user they act on.
- Motion: `motion.duration.*`; `prefers-reduced-motion: reduce` → `motion.duration.reduced`
  (2.3.3 / 2.2.2). Targets ≥24×24 CSS px (2.5.8). Masked emails remain masked to assistive tech too.

## 14. Telemetry + acceptance criteria

Telemetry (to `/alerting` + audit): `users.intent_submitted`, `users.draft_created`,
`users.invite_sent_manual`, `users.invite_approved`, `users.invite_rejected`, `users.invite_amended`,
`users.role_changed`, `users.suspended`, `users.restored`, `users.invite_revoked`,
`users.reject_self_blocked`. Every event carries tenant, actor (user/agent), lane and `audit_id`
where produced; `users.reject_self_blocked` records the attempted self-approval for audit.

| AC | Statement |
|---|---|
| AC-17-001 | The agent draft (Lane A) and the manual invite (Lane B) produce the identical artifact schema (email, role, tenant, scopes, lease) and the identical receipt shape — a draft-created user behaves no differently from a manual one (VOY-UIUX-D-01). |
| AC-17-002 | "Tell the agent" creates only a draft: the item renders `pending-approval` in the pending list and INBOX needs-you with provenance `agent-drafted`, and no user exists until a human decision lands. |
| AC-17-003 | REJECT-SELF is enforced twice: the Approve affordance (and its keyboard shortcut) is hidden when the acting principal is the requester (AC-AG-003), and the service refuses the call fail-closed with a denial receipt (`users.reject_self_blocked`). |
| AC-17-004 | `Send invitation` (Lane B) creates the invite directly with actor=human, renders it in the pending list with its expiry date, and writes a receipt within one request. |
| AC-17-005 | The pending list distinguishes `agent-drafted` (`act`) from `manual invite` (`sent`) items with expiry dates and deep links to the inspector decision card and `/approvals` (14). |
| AC-17-006 | The users table renders status as icon + label + text (ACTIVE/SUSPENDED) and hides row actions the principal may not perform — never renders them disabled (no affordance leakage, `03 §1`). |
| AC-17-007 | The roles matrix renders all five canonical roles with their exact powers/limits (plus the `role = System` platform tier, O-20), and a denied escalation renders `role escalation requires admin` with the service's verdict — the UI never shows PASS on a DENY (N-02). |
| AC-17-008 | The inspector's role-change card shows before → after, scopes, lease and blast radius computed from the draft artifact; a mismatch between draft and rendered diff fails the contract test. |
| AC-17-009 | Invite, approve, amend, reject, suspend, restore and revoke each write one receipt (decision, actor, lane, before/after, `undo: revoke invite`) into screen 15; undo is a new receipt, never a silent revert. |
| AC-17-010 | JWT↔`X-Tenant-ID` mismatch renders the hard 403 card; policy-store outage renders the fail-closed banner and disables `Approve invite`, `Send invitation` and `Suspend` with no optimistic rows (parity `06a AC-06A-003`). |
| AC-17-011 | An Operator's `Approve` affordance exists only for invites with no derived role grants (pure membership); any role-bearing invite renders `escalates to Admin` in the policy trace and its approve decision is Admin-only (G-07) — enforced fail-closed service-side. |
