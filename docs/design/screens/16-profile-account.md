# VOY-UIUX-F-16 — Profile & Account · human self-service (account · preferences · security)

**Compliance:** ISO/IEC/IEEE 29148:2018 · ISO 9241-11 · ISO 9241-210 · ISO/IEC 25010:2023 · WCAG 2.2 AA
**Status:** Screen specification of record (forward screen — UI `spec-only`). Honesty markers used
throughout: `live` / `partial` / `spec-only · gap` / `[inferred]` / `[unverified]`, bound to the code
inventory of 2026-12-15. No claim in this file exceeds what the mounted routers and registered MCP
tools can prove.
**ID scheme:** screens `VOY-UIUX-F-16-<nn>`; acceptance `AC-16-<nnn>`.
**Visual contract:** `docs/design/mockups/16-profile-account.html` (token-locked mockup presented for
approval before build).
**Parent docs:** `screens/00-shell-navigation.md` (shell law) · `screens/13-auth-permissions.md`
(auth bindings §10, session/Keycloak model) · `02-UIUX-SPEC.md` (§1.1 dual-drive law VOY-UIUX-D-01,
§12 UI architecture v2, LLM-agnostic law VOY-UIUX-D-02) · `09-AGENTIC-ADMIN.md` (§6 secrets
human-only, AC-AG-003 REJECT-SELF) · `10-FLOWS.md` (J4).
**Tokens:** `docs/design/tokens/voyant-tokens.json` referenced **by name only** — raw hex is a gate
violation.

---

## 1. Purpose + user stories

Profile & Account is the **human self-service surface**: one person's identity, preferences, and
security posture. It is the screen where the dual-drive law takes its sharpest boundary — **agents
may PROPOSE, never edit** a human's profile. Account data, passkeys, sessions and personal API keys
are human-only (`09 §6`); nothing here is agent-writable, and every change lands in the shared
receipts ledger (screen 15) like any other governed write.

- **US-16-A** *Account owner:* "As a person, I see and edit my own display name, locale, and
  notification preferences in one place — nobody else, and no agent, can change them."
- **US-16-B** *Security-conscious operator:* "As an operator, I register passkeys, see my active
  sessions with lease expiry, and revoke everything in one typed-confirmed action."
- **US-16-C** *API user:* "As a developer, I rotate my personal API keys and see only names, scopes
  and rotation dates — the secret value is never on screen again after creation."
- **US-16-D** *Agent (any role):* "As an agent asked to 'change my theme', I answer with a draft or
  a pointer to this screen — I never write to a human's profile (human-only, fail-closed)."
- **US-16-E** *Auditor:* "As an auditor, I see who changed what on any account, when, and through
  which lane (human edit vs agent draft), each linked to its receipt."

### 1.1 DUAL-DRIVE (VOY-UIUX-D-01) — agent lane / human lane / meeting points

| Lane | Surface on this screen | Powers | Limits |
|---|---|---|---|
| Agent-driven | Agent chat proposals + INBOX needs-you items (`voyant.profile.draft`-class draft tools, `spec-only · gap` naming — see §9); may *read* non-secret profile summary only | drafts rename/dashboard-adjacent suggestions; explains what only the human can do; navigates the human here | **never edits the profile, preferences, security, passkeys, sessions or API keys** (human-only, `09 §6`); never approves its own proposal (REJECT-SELF); never sees secret values |
| Human-driven | Account card, Preferences card, Security panel (`Add passkey`, `Revoke all`, `Rotate`), `Export my data`, tool-sheet | edits own profile, toggles preferences, manages credentials/sessions, decides on agent drafts | self-service is scoped to *own* account — other users' profiles are screen 17 |

**Where the lanes meet:** (1) **proposal gate** — an agent draft that touches this screen renders as
a needs-you item and in the agent overlay as a *draft* with a read-only `pending` chip and a deep
link to the same item id in screen 14, whose `Approve`/`Reject`/`Amend` verbs are the sole decision
surface (O-11); `Approve` stays hidden for the requesting agent principal (AC-AG-003 REJECT-SELF) —
the human decides in 14, applies, amends or rejects; (2) **shared receipts** —
both lanes write the same receipt shape (`audit_id`, actor, lane, before/after) into the one ledger
(screen 15). Secrets (passkey material, API-key values) are **human-only** and are never rendered in
agent context in any state.

**VOY-UIUX-D-02 (LLM-agnostic law):** the agent lane runs through an
**LLM (configurable, System Settings)** (`18`); no model branding appears in drafts, receipts or
transcripts — provenance chips name the *lane* ("agent draft"), never a vendor.

### 1.2 Requirement register (shall)

| ID | Requirement (shall) | AC |
|---|---|---|
| VOY-UIUX-F-16-01 | The account card shall render the owner's identity (display name, email, role, locale + timezone, account status) read-only from the identity service, with `unavailable` for any unfetched field | AC-16-001 |
| VOY-UIUX-F-16-02 | Preferences (theme, language, approvals digest, mentions, agent-activity visibility) shall be editable by the human owner only; every change writes a receipt within one request | AC-16-002, AC-16-003 |
| VOY-UIUX-F-16-03 | The security panel (passkeys, active sessions, personal API keys) shall be human-only: invisible to agent principals and never editable or readable in agent context | AC-16-005, AC-16-006 |
| VOY-UIUX-F-16-04 | Every profile, preference and security change shall write a receipt (actor, lane, before/after) into the shared ledger (screen 15); undo is a new receipt, never a silent revert — an `Undo` handle here is only a deep link into 15 that emits 15's inverse-receipt contract (O-13); there is no private revert path | AC-16-002, AC-16-007 |
| VOY-UIUX-F-16-05 | `Export my data` shall produce a receipted personal-data export (ARCO/LOPDP path, `02 §7`) that excludes secrets and other subjects' data | AC-16-008 |
| VOY-UIUX-F-16-06 | Agent proposals touching this screen shall land as drafts (needs-you) and may only be applied by a human; the self-approval affordance shall be hidden (AC-AG-003) | AC-16-004, AC-16-009 |
| VOY-UIUX-F-16-07 | The inspector shall show session & clearance context and the owner's recent decisions, each linked to its receipt, with `stale` labeling on aged data | AC-16-010 |

## 2. High-fidelity annotated mock (shell v2 · canvas + inspector + tool-sheet + overlays)

```
┌────────────────────────────────────────────────────────────────────────────────────────────────┐
│ A SHELL SIDEBAR (collapsible · pane-collapse [‹])     VOYANT .AI                                │
│  Operations · Build · Agents · Govern nav groups · footer: System healthy [OK]                  │
├────────────────────────────────────────────────────────────────────────────────────────────────┤
│ B TOPBAR — Profile & Account · tu cuenta · preferencias · seguridad · solo tú decides aquí      │
│    [☰ Menú] [◫ Inspector] [💬 YACHAQ.AI]  [🔔]   ┌ C USERCHIP ┐  [MR] María Ruiz · Admin ▾      │
│    (pane toggles drive sidebar + inspector   │ (topbar)    │  · acme-prod · role visible         │
│     AND in-panel buttons per 02 §12)          └────────────┘                                   │
├────────────────────────────────────────────────────────────────────────────────────────────────┤
│ D CANVAS                                                                                        │
│  E PROFILE HEADER — person · María Ruiz · maria.ruiz@acme.ec · Admin · Finance approver ·       │
│     acme-prod · es-EC                                    [manage_accounts Edit profile]        │
│  ── Your account ──────────────────────────────────────────────────────────────────            │
│  F ACCOUNT CARD (read-only)                G PREFERENCES CARD (owner-only toggles)             │
│   display name  María Ruiz                  theme            [on]  dark                        │
│   email         maria.ruiz@acme.ec           language         es-EC (fallback en-US)           │
│   role          Admin                        approvals digest [on]  diario 08:00               │
│   locale        es-EC · America/Guayaquil    mentions         [on]  instantáneo                 │
│   status        [ACTIVE]                     agent activity   [off] solo en inbox              │
│  ── Security · human-only ──────────────────────────────────────────────────────────            │
│  H SECURITY CARD — agents never see or edit this block                                          │
│   key        Passkeys          2 registradas · MacBook Pro · iPhone        [Add passkey]        │
│   monitor    Active sessions   2 sesiones · lease 8h · revocables al instante [Revoke all ✱]   │
│   smart_toy  Personal API keys 1 key · scopes mínimos · rotación 90d      [Rotate]             │
│   RECEIPT tu perfil solo lo cambias tú · el agente puede proponer, jamás aplicar               │
├────────────────────────────────────────────────────────────────────────────────────────────────┤
│ I INSPECTOR (right detail panel · collapsible [›] in-panel too)                                  │
│   Session & clearance: session s-9f2c · lease 8h · expira 19:40 · device macOS · Chrome ·       │
│   Quito, EC · mfa passkey + TOTP · clearances finance.approve · admin.users ·                   │
│   tenant acme-prod · sovereign (EC)                                                             │
│   Your recent decisions: apr-3301 approved (receipt r-8848) · grant lease analyst-02 [LEASE]    │
│   RECEIPT cada cambio de tu cuenta queda en el ledger · inmutable                               │
├────────────────────────────────────────────────────────────────────────────────────────────────┤
│ J TOOL-SHEET (bottom · per-screen tools)                Tools · Profile & Account  [⌄ collapse] │
│   [Edit profile] [Theme] [API keys] [Sessions] [Export my data]                                 │
└────────────────────────────────────────────────────────────────────────────────────────────────┘
  K AGENT — floating draggable bubble (✨) → click opens big chat window OVER the screen with
     MINIMIZE / MAXIMIZE / CLOSE (background visible); transcript says "profile edit: human-only".
  L INBOX — bell button → full inbox window OVER the screen (never floating cards):
     needs-you (agent drafts) · updates & receipts (account-change receipts).
```

## 3. Layout regions (→ tokens)

| Region | Purpose | Geometry / tokens |
|---|---|---|
| A Shell sidebar | Global navigation, collapsible via pane-collapse button (C-43) | `layout.sidebar-width` (240px) / `layout.sidebar-collapsed` (64px), `theme.light.surface-sidebar` |
| B Topbar | Screen title + subtitle, three pane toggles (Menú · Inspector · YACHAQ.AI), notification bell | `layout.content-padding`, `theme.light.surface-elevated`, `zIndex.sticky` |
| C Userchip | Logged-in person: avatar initials, name, role + tenant, menu | C-42 `voyant-userchip`; `theme.light.surface-card`, `radius.full`, `typography.size.body-sm` |
| D Canvas | Screen content column | `layout.content-padding`, `theme.light.surface-page` |
| E Profile header | Identity line + `Edit profile` entry | row layout, `typography.size.h2` name, `typography.family.display` |
| F Account card | Read-only identity key/values | `theme.light.surface-card`, `radius.md`, `shadow.sm`, `.kv` rows |
| G Preferences card | Owner-only preference toggles | same card tokens; toggle = C-45 indicator pairing + `motion.duration.fast` |
| H Security card | Human-only credential/session rows + human-only receipt note | `theme.light.surface-card`; danger row uses `theme.light.danger-bg` + icon + label |
| I Inspector | Session & clearance + recent decisions | `layout.detail-panel-width` (400px) → collapse 48px; `theme.light.surface-card` |
| J Tool-sheet | Per-screen tools (bottom sheet) | C-39 `voyant-tool-sheet`; `theme.light.surface-elevated`, `shadow.glass`, `radius.lg` top corners |
| K Agent overlay | Bubble + chat window over the screen | C-40 `voyant-agent-overlay`; `zIndex.overlay` |
| L Inbox overlay | Full inbox window over the screen | C-41 `voyant-inbox-overlay`; `zIndex.overlay` |

## 4. Buttons & controls

| Control | Class | Behavior |
|---|---|---|
| `Edit profile` | secondary (`radius.full`) | Opens the owner-only edit form (§5) — human-lane entry; agent lane gets a draft, never this form |
| Preferences toggles (×5) | toggle (on/off) | Owner-only write; each flip writes a receipt (before/after) and applies within one request |
| `Add passkey` | secondary | Human-only passkey ceremony (platform authenticator); registration writes a receipt; no secret material rendered |
| `Revoke all` (sessions) | danger (`theme.light.danger` + icon + label) | Typed confirmation + cascade preview (sessions killed, drafts kept) → revoke → receipt; undo = new session/lease, never a silent revert |
| `Rotate` (personal API keys) | secondary | **Owner surface (O-22):** this screen owns *personal* API keys; step-up re-authentication is REQUIRED for rotation on every key surface. Rotates the key: new value shown **once** to the human owner `[unverified] · pinned at implementation` (no verified key-rotation endpoint — §10), receipt written, old value invalidated |
| `Export my data` (tool-sheet) | secondary | Queues an ARCO/LOPDP personal-data export job; result links a receipt (screen 15) |
| Userchip menu | menu | Profile & Account (here), Preferences, Sign out — never admin surfaces for non-admins (hidden, not disabled) |
| Agent overlay draft state + `Open in Approvals` | read-only `pending` chip + deep link | Per O-11 the decision verbs (`Approve`/`Reject`/`Amend`) belong to screen 14 alone (sole queue). The overlay renders the draft with a **read-only `pending`** chip and a deep link to the SAME item id in 14 — never a second decision control (double-decision race). REJECT-SELF is enforced where the decision happens: `Approve` hidden for the requesting principal (AC-AG-003) |
| Inbox item ack | secondary | Writes an ack receipt + deep-links to 14/15 (parity `06a §4`) |
| Inbox window `pending` chip + `Open` (shared C-41 inbox) | read-only chip + ghost deep link | needs-you items (agent drafts, grant requests, invitations) render read-only `pending` + deep link to the SAME item id in 14; the decision happens only there and writes its receipt there (deep-linked 14/15). **No inline decision verbs on this screen (O-11)** |

## 5. Forms & fields

**Profile edit form (owner-only):** `display_name` (text, ≤80 chars) · `locale` (select `es-EC`,
`en-US` …) · `timezone` (IANA select, default `America/Guayaquil`) · `avatar_initials` (derived, not
editable). Submit writes one receipt per changed field; validation errors are inline
(`3.3.1/3.3.3`). **Email and role are not self-editable** — email change is a verified re-identity
flow in Keycloak (`13 §10`, console CRUD `spec-only · gap`); role changes are screen 17.
**Preferences:** five toggles above, persisted per user+tenant; `approvals digest` additionally
exposes a send-time select (default 08:00 local).
**Security:** `Add passkey` (platform authenticator ceremony — no password fields rendered) ·
`Revoke all` requires typing the confirmation phrase (C-34) · `Rotate` requires re-authentication
step-up (passkey + TOTP) `[inferred]` — step-up policy pinned at implementation.
**API-key type split (O-22, stated once):** this screen owns **personal** API keys; integration/
sensor keys are `screens/12`; platform keys are `screens/18`. One step-up rule governs rotation
**everywhere** (re-auth required before any rotation, personal included) — no surface may offer a
looser rule.
**Agent draft payload (rendered in overlay/inbox):** target screen, proposed diff (before/after),
provenance lane, actor, receipt id. **Never** includes secret values.

## 6. State matrix (all nine states, per `09 §8`)

| State | Rendering rule |
|---|---|
| **empty** (new account, no passkeys/keys) | Editorial voice (`typography.family.editorial`, italic): "Your account is yours — start with a passkey." per-block empty states (C-13), never bare grids; the agent may suggest the first step as a proposal, not an action |
| **loading** | Skeleton cards (`theme.light.surface-card-hover`, `motion.duration.slow` shimmer) + `aria-live="polite"` status |
| **denied (403/401)** | Hard denial card: reason (e.g. session lease expired), request id, "no data shown" — never an empty profile. JWT↔`X-Tenant-ID` mismatch → 403 card citing `tenant-binding` (parity `06a §6`) |
| **degraded (policy store down)** | Fail-closed banner `theme.light.warning-bg` + icon + label; preference/security writes disabled (`09 §8`); read-only cards remain with capture time |
| **partial-data** | A field whose feed failed renders `unavailable` + last-success timestamp; inspector session data older than its lease renders `stale` (C-45) — one failing field never blanks the card |
| **pending-approval** | Agent-drafted profile-adjacent proposals render `pending-approval` chip + "review in Approvals" (14); drafts never pre-apply |
| **conflict** | Two sessions editing the same preference → conflict banner with both revisions, `Amend` / `Overwrite` (typed confirm); the resolution writes a new receipt |
| **offline** | WS/status drop → footer badge "Offline" within `motion.duration.slow`; all mutating buttons disabled; last account values remain visible labeled with capture time |
| **long-text / i18n** | ES-EC/EN strings wrap at `spacing.4`; long emails/hosts truncate with ellipsis + full value on focus (title + aria-label); locale dates; German-length labels wrap, never clip |

## 7. Interactions + keyboard map

| Key | Action |
|---|---|
| `Cmd+K` | Command palette (global; deep-links `/profile?section=…`) |
| `/` | Focus account search/filter in the inspector decision list |
| `E` (on a decision row) | Open its receipt (screen 15) |
| `T` then `P` / `S` / `K` | Jump to Preferences / Security / API keys block |
| `Cmd+Enter` | Submit the open owner-only form |
| `Esc` | Close overlay/panel/form; clears selection |
| `?` | Keyboard map overlay |

Focus order: A → B (toggles → bell → userchip) → E → F → G → H → I → J → K/L (overlays last, per
shell law `00`). Overlays trap focus while open and return it to the opener on close.

## 8. Permission & tenant matrix

Role names below map onto the canonical role set (O-20: **Admin · Operator · Analyst · Viewer ·
Service-account**, plus `role = System`); the `[inferred]` mapping table to Keycloak realm roles is
owned by `screens/17`.

| Action | Account owner (human) | Tenant admin | Auditor | Agent (API principal) |
|---|---|---|---|---|
| View own account/preferences | ✔ | ✔ own | ✔ (own tenant, masked emails per policy) | ✔ non-secret summary only |
| Edit own profile/preferences | ✔ | ✔ own | ✖ | ✖ **never** — writes denied fail-closed + denial receipt |
| Manage passkeys / sessions / personal API keys | ✔ **human-only** | ✔ own only | ✖ | ✖ never sees or edits (`09 §6`) |
| View another person's profile | ✖ | via screen 17 only | ✔ masked | ✖ |
| Propose profile-adjacent changes | ✔ (self, as draft) | ✔ | ✖ | ✔ **propose only** (draft + REJECT-SELF gate) |
| `Export my data` | ✔ own | ✖ | ✔ own (audit) | ✖ (may draft the request; human submits) |
| Revoke all sessions | ✔ own (typed confirm) | ✖ (screen 17 suspend path) | ✖ | ✖ |

Tenant rule: the account renders in the session's tenant context (`X-Tenant-ID` bound to JWT;
mismatch 403). Cross-tenant profile reads → 404/403, never a leak.

## 9. AGENT CONTRACT (this screen)

- **Tools invocable here (registered names, via `POST /mcp-gateway/tools/call`):** read-class only —
  the exact filtered set is rendered from `GET /mcp-gateway/tools/list` (fail-closed, `09 §1`).
  The draft tool shown in the visual contract is `voyant.profile.draft` **`[unverified]` — naming
  pinned at implementation** from `GET /mcp-gateway/tools/list`; no profile-write tool is registered
  today (`spec-only · gap`), so agent-side edits are structurally impossible, not just hidden.
- **Approval-required:** every agent draft that would change profile, preferences, or adjacent
  artifacts (e.g. a dashboard rename it prepares) — human applies (REJECT-SELF).
- **Forbidden moves:** editing or proposing-to-apply a human's profile without a human decision;
  reading/echoing passkey material, session tokens or API-key values; approving its own proposal
  (AC-AG-003); rendering its own unpermitted tools; claiming a change was applied when only drafted.
- **Receipts:** every gateway invocation returns `audit_id`; profile writes, acks and export jobs
  all write receipts to the shared ledger (screen 15) — identical shape in both lanes.
- **Answering rule (rendered in overlay, `spec-only` UX):** profile-edit requests are answered with
  a pointer to the human-only controls or with a draft labeled `profile edit: human-only` — never
  with an applied change.

## 10. API bindings (verified against mounted routers, inventory 2026-12-15)

| Mount | Routes | Status | Used by |
|---|---|---|---|
| `/v1/auth` | `GET /me` (identity read: user shape per `13 §10`) | `live` (verified `13 §10`) | Account card, userchip, inspector identity |
| `/v1/auth` | `POST /login` `POST /token` `POST /refresh` `POST /logout` | `live` (verified `13 §10`) | Session lease context in inspector |
| Preferences / profile write API | — | **`spec-only · gap`** — no verified endpoint; form UX is design-only | §5 forms |
| Passkeys / sessions / personal API keys API | — | **`spec-only · gap`** — no verified endpoint; Keycloak-side flows exist (`13 §10`), console CRUD not verified | Security card |
| `Export my data` job API | — | `[unverified] · pinned at implementation` — GDPR/ARCO paths exist elsewhere (`02 §7` P-02/P-06) but no personal-export route is verified | `Export my data` |
| Governance feeds | `/audit`, `/approvals` (per `09`/`10`) | `[inferred]` — feed route pinned at implementation from `GET /mcp-gateway/tools/list` | Inspector decisions, INBOX grouping |

**Gap register (honest, per inventory 2026-12-15):**
- **No user-profile write API verified:** `GET /v1/auth/me` is the only verified user read; profile
  and preference writes, passkey management, session listing/revocation and personal API-key
  rotation have **no verified endpoints** — the screen is `spec-only` and every route above is
  `[unverified] · pinned at implementation`. Nothing in the UI may imply a shipped write path.
- **No profile agent tool registered:** `voyant.profile.draft` (visual contract) is
  `spec-only · gap` until it appears in `GET /mcp-gateway/tools/list`; until then the agent lane is
  explanation + navigation only.
- **Key display-once semantics** for rotated API keys depend on an unverified endpoint; the design
  assumes display-once + receipt, never storage (`[inferred]`).

## 11. Benchmark traceability (`research/leading-systems-benchmark.md`) + why-we-differ

| Requirement ID | Screen surface | Benchmark anchor | Why we differ |
|---|---|---|---|
| VOY-UIUX-F-16-01 | Account card | `08-PALANTIR-BENCHMARK` §7 Users/Groups/Tokens/OAuth — CLONE (SIMPLIFY) | Voyant shows agent principals too (`13`); the human profile stays human-owned |
| VOY-UIUX-F-16-02 | Preferences card | §3 Linear/Carbon shell discipline — CLONE | Every preference flip is a receipted governed write, not silent local state |
| VOY-UIUX-F-16-03 | Security card (human-only) | §5 open-source posture ("secrets never rendered") — EXCEED | Explicit human-only block with agent-proof labeling; agents can propose but never touch |
| VOY-UIUX-F-16-04 | Receipts per change | §4 exceed matrix "Receipts + undo ledger" — EXCEED | No leading system in the pair receipts a theme change; identity accountability is total |
| VOY-UIUX-F-16-06 | Draft + REJECT-SELF | §4 exceed matrix "Self-approval ban for agents" — EXCEED | The personal boundary is enforced twice: UI affordance hidden + service DENY |
| VOY-UIUX-F-16-02/04 | Preferences + per-change undo | `08-PALANTIR-BENCHMARK` §8 #3 action types spine + undo — CLONE+AGENTIC | Every preference flip is an action-log entry; undo is a new receipt, never a silent revert |
| VOY-UIUX-F-16-06 | Inbox decision on agent drafts | `08-PALANTIR-BENCHMARK` §8 #15 access grants + Approvals inbox — CLONE+AGENTIC | The Palantir approvals loop rebuilt with an agent-proof gate: Apply hidden for the requester, decision receipted |
| VOY-UIUX-F-16-04 | Receipts into the shared ledger | `research/leading-systems-benchmark.md` §2.1 "System tables (audit · billing · lineage)" — status `partial` (receipts ledger is write-only truth; SQL-queryable system tables not shipped) — honesty note: ledger-as-truth is `live`, queryable system tables stay an RFP row | A theme change joins the same forensic trail as platform events |

**Where we exceed:** the account is the proof case of the dual-drive law — the agent lane is real
(drafts, explanations, proposals) yet structurally incapable of editing a human's profile. Per
`research/2026-12-16-exceeds-register.md` §1.2 (CR2): **nobody receipts preferences** — every
preference change here is a receipt (F-16-02/04), and `Export my data` ships the receipted
ARCO/LOPDP path (F-16-05) in the same screen. The human-only security panel is kept as designed:
agents never see secrets in any state (F-16-03, AC-16-005).

## 12. Flows — `VOY-DESIGN-10` J4 (extended human self-service) + Mermaid

```mermaid
flowchart TD
  E1[Entry - userchip menu or Cmd+K deep link] --> PS[Profile and Account screen]
  E2[Entry - tool-sheet J buttons] --> PS
  E3[Entry - inbox bell L overlay] --> PS
  E4[Entry - agent bubble K overlay] --> PS
  PS --> EP[Edit profile - owner-only form]
  EP --> VF{Fields valid}
  VF -->|no| ER[Inline errors 3.3.1 3.3.3]
  ER --> EP
  VF -->|yes| WR[Write profile change - endpoint unverified pin]
  PS --> PT[Preference toggles x5 - owner-only]
  PT --> WR
  PS --> AP[Add passkey - human-only]
  AP --> PC[Platform authenticator ceremony - no secret rendered]
  PC --> WR
  PS --> RA[Revoke all sessions - danger]
  RA --> TC{Typed confirm + cascade preview}
  TC -->|cancel| PS
  TC -->|confirm| RV[Revoke sessions - drafts kept]
  RV --> WR
  PS --> RK[Rotate personal API key]
  RK --> SU{Step-up re-auth - passkey + TOTP}
  SU -->|fail| DEN[DENY + denial receipt]
  SU -->|pass| RN[New value display-once - old value invalidated]
  RN --> WR
  PS --> EX[Export my data]
  EX --> JB[ARCO/LOPDP export job]
  JB --> WR
  AG[Agent draft proposal] --> IN[INBOX needs-you + overlay draft - pending chip]
  IN --> DL[Deep link to the same item id in 14 - sole queue]
  DL --> GD{Human decision in 14 - Approve or Reject or Amend}
  GD -->|Approve - hidden for requester| WR
  GD -->|Amend| AG
  GD -->|Reject| RJ[Rejected receipt - draft retained]
  AG -.-> RS[DENY + denial receipt - REJECT-SELF]
  PS --> IA[Inbox ack or Approve or Reject or Open]
  IA --> WR
  AW[Agent write attempt on profile] -.-> DF[Fail-closed DENY + denial receipt]
  WR --> RC[Receipt - actor + lane + before/after]
  DEN --> RC
  RJ --> RC
  DF --> RC
  RC --> L[Shared ledger - screen 15]
  WR -.-> FC[Degraded policy store - writes disabled fail-closed]
  WR -.-> OF[Offline - mutating disabled - values labeled with capture time]
```

**Agent lane:**

```mermaid
sequenceDiagram
  actor H as Human - account owner
  participant S as Screen 16 Profile and Account
  participant A as Agent - LLM configurable in System Settings
  participant G as MCP gateway
  participant L as Receipts ledger 15
  H->>A: please change my theme
  A->>G: profile draft tool - read-class only
  G-->>A: audit_id + draft pending-approval
  A->>S: draft rendered in overlay + INBOX needs-you - read-only pending chip
  Note over A,H: REJECT-SELF - Approve hidden for the requesting agent in 14
  H->>S: deep link to 14 - Approve - human-only decision
  S->>L: profile.preference_toggled receipt - actor human - lane human
  Note over S,L: undo is a new receipt - never a silent revert
```

**Human lane (parity):**

```mermaid
sequenceDiagram
  actor H as Human - account owner
  participant S as Screen 16 Profile and Account
  participant ID as Identity service - GET /me live
  participant L as Receipts ledger 15
  H->>S: tool-sheet Edit profile / Theme / API keys / Sessions
  S->>ID: identity read
  ID-->>S: fields or unavailable
  H->>S: Rotate key after step-up passkey + TOTP
  S->>L: profile.key_rotated receipt - value display-once
  H->>S: Revoke all - typed confirm + cascade preview
  S->>L: profile.sessions_revoked receipt - undo = new lease
  H->>S: Export my data
  S->>L: profile.data_export_requested receipt - ARCO/LOPDP
  Note over S,L: security panel human-only - agents never see secrets
```

- The flowchart above is the **complete action map** of the module: every §4 control, its decision
  points, the human-only gates (profile edits, passkeys, sessions, keys), the fail-closed branches
  (agent write DENY, degraded, offline) and every receipt write into the one ledger.
- Lane rule: both lanes end in the same receipt shape and the same ledger (parity `06a §12`).
- J1/J8 coupling: account changes surface again in Mission Control activity and audit search.

## 13. Accessibility (WCAG 2.2 AA)

- Focus ring: `border.width.focus-ring` (2px) `theme.light.border-focus` + 2px offset, always
  visible (2.4.7); overlays trap focus and restore it on close.
- Color never the only signal (1.4.1): ACTIVE/SUSPENDED/LEASE/STALE = icon + label + text (C-45);
  toggles carry on/off text labels ("on · dark"), never position-only.
- Contrast: body text `theme.light.text-primary` on `theme.light.surface-card` (AA); danger rows use
  the 700-step danger text on the danger wash pairing (`01-COLOR §4` rule) — never the 500-step.
- Live regions: preference-save results and revoke outcomes announce via `aria-live="polite"`;
  typed-confirmation failures and denied writes use `role="alert"`.
- Dialogs (`Revoke all`, `Rotate` step-up): `role="dialog"` `aria-modal="true"` + focus trap + `Esc`.
- Motion: `motion.duration.*`; `prefers-reduced-motion: reduce` → `motion.duration.reduced`
  (2.3.3 / 2.2.2). Targets ≥24×24 CSS px (2.5.8). Secrets fields never expose values to AT either —
  masked semantics only (N-11).

## 14. Telemetry + acceptance criteria

Telemetry (to `/alerting` + audit): `profile.viewed`, `profile.edit_opened`, `profile.field_changed`,
`profile.preference_toggled`, `profile.passkey_added`, `profile.sessions_revoked`,
`profile.key_rotated`, `profile.data_export_requested`, `profile.proposal_drafted`,
`profile.proposal_applied`. Every event carries tenant, actor (user/agent) and lane; agent events
carry `audit_id`.

| AC | Statement |
|---|---|
| AC-16-001 | The account card renders identity fields from the verified identity read (`GET /v1/auth/me`); any unfetched field renders `unavailable` — never invented values (N-02). |
| AC-16-002 | Every profile/preference/security write lands as one receipt (actor, lane, before/after) in screen 15 within one request; undo is a new receipt, never a silent revert. |
| AC-16-003 | Preference toggles are owner-only: an agent principal's write attempt is refused fail-closed with a denial receipt, and no optimistic UI state is kept. |
| AC-16-004 | An agent proposal touching this screen renders as a draft (needs-you + overlay) with `Apply` hidden for the requesting agent principal (AC-AG-003 REJECT-SELF); only a human applies. |
| AC-16-005 | The security panel renders only in a human session; agent context never receives passkey material, session tokens or API-key values in any state (N-11, `09 §6`). |
| AC-16-006 | `Revoke all` requires typed confirmation with a cascade preview (sessions killed, drafts kept) and writes a receipt; recovery is a new lease/session, never a silent revert. |
| AC-16-007 | Personal API keys render name, scopes and rotation date only; a rotation writes a receipt and the new value is displayed once to the human owner only (display-once `[unverified] · pinned at implementation`). |
| AC-16-008 | `Export my data` produces a receipted personal-data export excluding secrets and other subjects' data; the export job and its result both link receipts (ARCO/LOPDP, `02 §7`). |
| AC-16-009 | The agent overlay answers profile-edit requests with a draft or a human-only pointer labeled `profile edit: human-only`, and never claims an applied change (verification: transcript + receipt absence). |
| AC-16-010 | The inspector shows session (lease + expiry), device, MFA factors, clearances and tenant sovereignty label, and recent decisions link receipts; aged rows carry the `stale` badge (partial-data). |
