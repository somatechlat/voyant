# VOY-DESIGN-SCREENS-13 — Auth, Sessions, Tenancy & Permissions

**Compliance:** ISO/IEC/IEEE 29148:2018 · ISO 9241-11 · ISO 9241-210 · ISO/IEC 25010:2023 · WCAG 2.2 AA
**Status:** Mixed per screen — 13.1 Login **live** (`dashboard/src/views/view-login.ts`); 13.3 Tenant admin **live (read-only)**; 13.2 Session/Scoped-session, 13.4 Check-access panel, 13.5 JWT↔tenant chip are `spec-only` UI over **live** kernel enforcement (evidence in §10). Claims bind to real endpoints only; every unbuilt surface is tagged `spec-only`.
**Parent docs:** `docs/design/09-AGENTIC-ADMIN.md` (§1 fail-closed invariants, §7 permission matrix) · `docs/design/08-PALANTIR-BENCHMARK.md` §7 · `docs/design/10-FLOWS.md` (J3, J5).
**ID scheme:** `VOY-UIUX-F-13-<nn>`; acceptance criteria `AC-13-<nnn>`.

---

## 1. Screens in this document

| # | Screen | Status | Live kernel evidence |
|---|---|---|---|
| 13.1 | Login (`view-login`, route `/admin/login`) | **live UI** | `POST /v1/auth/login`, `POST /v1/auth/token`, `POST /v1/auth/refresh`, `GET /v1/auth/me`, `POST /v1/auth/logout` (`apps/core/auth_api.py`) |
| 13.2 | Session & Scoped-Session console (session chip, clearance scope) | `spec-only` | `Caller.markings`/`clearances`/`session_id` (`apps/mcp/gateway.py:120-186`), `X-Soma-Session-ID` (`apps/core/middleware.py`), AEGIS `Viewer.clearances` (`apps/governance/enforcement_types.py:76-103`) |

**Ownership (O-21):** 13.2 is the **sole owner of the human/console session lifecycle** (scoped mint /
end). The only other session verbs in the product are *views or narrow delegations* of this lifecycle:
`16` revoke-own · `17` suspend cascade · `09-02` read-only. There is no second minting path.
| 13.3 | Tenant & User admin | **live (read-only)** | `GET /v1/admin/tenants` (`apps/admin_panel/api_search.py:130`), `GET /v1/auth/me`; user CRUD is Keycloak-side (console CRUD `spec-only`) |
| 13.4 | Check-access panel + effective-permission view | `spec-only` UI | `POST /v1/governance/abac/evaluate`, `POST /v1/governance/cell-security/check`, `POST /v1/governance/rls/check`, `GET /v1/mcp-gateway/tools/list` |
| 13.5 | JWT ↔ `X-Tenant-ID` binding indicator (shell-level) | `spec-only` UI | `apps/core/security/tenant_binding.py` (403 on mismatch — shipped), `apps/core/middleware.py:43-73` |

## 2. Purpose & user stories

**Purpose.** This document specifies the surfaces where identity, tenancy and permission truth become *visible*. Voyant's fail-closed kernel already refuses mismatched tenants (403), refuses unresolvable policy (deny + audit), and hides unpermitted tools from discovery. The screens here must make those refusals legible — never paper over them — and must answer, in one click, **"why can't X see this?"** for any principal (human or agent).

1. *As a* human operator, I sign in once (Keycloak) so every action I take afterwards is attributable to me in `/audit`.
2. *As a* tenant admin, I see which tenants exist, their activity, and which realm each belongs to, before I grant anything.
3. *As an* incident commander, I open the Check-access panel on any object and get a verdict (ALLOW/MASK/DENY) with the exact policy trace — for a human **or an agent** principal.
4. *As an* auditor, I see the JWT↔tenant binding state at all times; a mismatch is a hard 403 with a reason, never a silent empty table.
5. *As an* agent owner, I run a scoped session with explicit markings/clearance and watch the effective tool set shrink accordingly (fail-closed: unknown clearance is never granted).

### 2.1 DUAL-DRIVE (VOY-UIUX-D-01) — agent lane / human lane / meeting points

| Lane | Surface on this screen | Powers | Limits |
|---|---|---|---|
| Agent-driven | Agent rail + gateway discovery (`GET /v1/mcp-gateway/tools/list`, exact filtered set) — LLM (configurable, System Settings); client-credentials login `POST /v1/auth/token` | read-class tools `voyant.governance.schema`, `voyant.lineage`, `voyant.quotas.usage`, `voyant.quotas.tiers`, `voyant.ontology.objects.get/list`, `traverse`, `interfaces.list`; may check **itself** in the Check-access panel; approval-class writes route to screen 14 | **REJECT-SELF** — never requests-and-approves its own grants (AC-AG-003); never reads `keycloak_client_secret`; never mints scoped sessions; never widens its own markings (markings ride the resolved `Caller`); unpermitted tools are **invisible**, never greyed (§9) |
| Human-driven | Login form (13.1), scoped-session builder (13.2), tenant admin (13.3), Check-access panel for any principal (13.4), binding chip (13.5), tool-sheet | sign in via Keycloak grant; mint/end scoped sessions (human-bound); run verdicts for humans **and** agents with the ordered AEGIS trace; export traces; user CRUD in Keycloak admin | no UI affordance can override the JWT ↔ `X-Tenant-ID` binding (server-enforced, `tenant_binding.py`); console user CRUD is `spec-only` (Keycloak admin today) |

**Where the lanes meet:** (1) **approval gate** — grant requests land in the Approvals Inbox (screen
14); the agent may request but only a human creates the grant. **Scoped-session mint is HUMAN-BOUND,
period (G-06):** an agent may only **REQUEST** a scoped session — the request lands in screen 14 as a
`session_mint` approval item (`spec-only · gap` until the queue enum ships it — §5 of
`research/2026-12-16-overlap-adjudication.md`) — and it **never** activates a scoped session;
activation is always a human act on 13.2. (2) **shared receipts** — both lanes write the same receipt
shape (decision + before/after + verbatim policy trace) into the one ledger (screen 15), and the trace
export is itself receipted (AC-13-008).

## 3. High-fidelity annotated ASCII mocks

### 13.1 Login (live — `view-login.ts` renders the first mock's core column today)

```
┌────────────────────────────────────────────────────────────────────────────────────┐
│ A: SHELL (pre-auth: sidebar hidden; post-auth: <saas-sidebar> ml-60)               │
│ ┌────────────────────────────────────────────────────────────────────────────────┐  │
│ │  B: CANVAS — centered card (max-width 380px in shipped code)                   │  │
│ │                                                                                │  │
│ │                 ◇  (brand mark, aria-hidden)                                   │  │
│ │                 Voyant                    ← h1                                 │  │
│ │                 Sign in to your data platform                                  │  │
│ │         ┌──────────────────────────────────────────────┐                      │  │
│ │  C: FORM │  [role=alert] error banner (live region)      │ ← shown on failure │  │
│ │         │  Username   [ admin                        ]  │                      │  │
│ │         │  Password   [ ••••••••                    ]  │                      │  │
│ │         │  [ Sign In ]  (busy: "Signing in...")          │                      │  │
│ │         │  Authenticated via Keycloak · JWT + RBAC       │ ← trust footer      │  │
│ │         └──────────────────────────────────────────────┘                      │  │
│ │  D: TENANT-BINDING NOTICE — "This session binds JWT claim ↔ X-Tenant-ID.       │  │
│ │     Mismatch = hard 403."  (spec-only addition, §13.5 chip reuses wording)     │  │
│ └────────────────────────────────────────────────────────────────────────────────┘  │
└────────────────────────────────────────────────────────────────────────────────────┘
```

### 13.2 Session & Scoped-Session console (`spec-only`)

```
┌────────────────────────────────────────────────────────────────────────────────────┐
│ A: SHELL NAV (sidebar) │ B: AGENT RAIL (global, collapsed strip: ✦ agent)          │
├──────────────────────┬─────────────────────────────────────────────────────────────┤
│ Sessions             │ C: CANVAS — Session & Clearance Console                     │
│  ◉ live (3)          │ ┌───────────────────────────────────────────────────────┐  │
│  ○ paused (1)        │ │ D: SESSION CHIP (always-visible, also in shell topbar)  │  │
│  ─ historical        │ │ sess_9f3a · subject:svc-ingest · tenant acme-ec        │  │
│                      │ │ clearances: [L2-CONFIDENTIAL] ● bound to JWT           │  │
│ Filters              │ └───────────────────────────────────────────────────────┘  │
│  [tenant ▾][subject ▾]│ E: SCOPED-SESSION BUILDER                                 │
│  [marking ▾][state ▾] │  Held markings   [x] L1-INTERNAL [x] L2-CONFIDENTIAL      │
│                      │                  [ ] L3-SECRET  (disabled: not granted)    │
│                      │  Effective tools  42 of 80 visible  [Preview delta ▾]      │
│                      │   ┌──────────────────────────────────────────────────┐    │
│                      │   │ − voyant.ontology.links.delete   (clearance L3)   │    │
│                      │   │ − voyant.quotas.set_tier         (role)           │    │
│                      │   └──────────────────────────────────────────────────┘    │
│                      │  [ Start scoped session ]  [ End session ]                 │
├──────────────────────┴─────────────────────────────────────────────────────────────┤
│ F: AGENT-RAIL CONTEXT — "Ask the rail: which tools can svc-ingest call right now?"  │
└────────────────────────────────────────────────────────────────────────────────────┘
```

### 13.4 Check-access panel ("why can't X see this?") + effective-permission view (`spec-only`)

```
┌────────────────────────────────────────────────────────────────────────────────────┐
│ A: SHELL NAV │ B: AGENT RAIL (acting on selection)                                  │
├──────────────────────┬─────────────────────────────────────────────────────────────┤
│ Object browser       │ C: CANVAS — object page + right drawer                      │
│  orders (table)      │ ┌───────────────────────────────────────────┬─────────────┐ │
│  ▣ selected:         │ │ object: orders rows 1000-1099             │ CHECK ACCESS│ │
│   orders 1000-1099   │ │                                           │ principal:  │ │
│                      │ │                                           │ [user/agent]│ │
│                      │ │                                           │ [anna ▾]    │ │
│                      │ │ D: VERDICT BANNER                          │ [ Check ]   │ │
│                      │ │ ✗ DENY — cell policy "acme.pii.orders"     │─────────────│ │
│                      │ │   layer: abac → cell                      │ E: TRACE    │ │
│                      │ │   1 rbac  ✓ read:table:orders             │ 1 rbac ✓    │ │
│                      │ │   2 abac  ✗ deny: acme.pii.orders         │ 2 abac ✗    │ │
│                      │ │   3 cell  ✗ column email not cleared      │ 3 cell ✗    │ │
│                      │ │ [ View lineage drill ] [ Export trace ]   │─────────────│ │
│                      │ │ F: EFFECTIVE PERMISSION VIEW (agent)      │ G: ACCESS   │ │
│                      │ │ anna@acme · roles[analyst] · tools: 12    │ GRAPH mini  │ │
│                      │ │ execute:tool:voyant.profile ✓             │ user─group  │ │
│                      │ │ execute:tool:voyant.quotas.* ✗ (role)     │ ─marking    │ │
│                      │ │ execute:tool:voyant.ontology.actions.     │ (viz.2/3)   │ │
│                      │ │   execute ✓ until 2026-12-31              │             │ │
│                      │ └───────────────────────────────────────────┴─────────────┘ │
└────────────────────────────────────────────────────────────────────────────────────┘
```

## 4. Layout regions → tokens

| Region | Description | Tokens |
|---|---|---|
| A. Shell nav | Sidebar, fixed 240px, collapses to 64px | `layout.sidebar-width`, `layout.sidebar-collapsed`, `theme.light.surface-sidebar`, `theme.light.border` |
| B. Agent rail | Global conversational strip (single surface — no chat app), anchored right edge of every screen | `layout.detail-panel-width`, `theme.light.surface-elevated`, `shadow.glass`, `zIndex.sticky` |
| C. Canvas | Main work area | `theme.light.surface-page`, `layout.content-padding`, `layout.content-max`, `typography.family.body`, `typography.size.body` |
| D. Session chip / verdict banner | Persistent identity + verdict strip | `theme.light.brand-wash` (bound OK), `theme.light.danger-bg` + `theme.light.danger` (mismatch/DENY), `theme.light.warning-bg` (degraded), `radius.md`, `border.width.strong` |
| E. Scoped-session builder / trace | Two-pane form + ordered trace list | `theme.light.surface-card`, `layout.card-gap`, `typography.family.mono` (claims, permissions), `theme.light.info` (✓), `theme.light.danger` (✗) |
| F. Effective-permission table | Dense rows, one per capability | `layout.table-row-height`, `typography.size.caption`, `theme.light.border`, `viz.2`/`viz.3` (graph mini), `motion.duration.fast` |
| Focus rings | All interactive controls | `border.width.focus-ring`, `theme.light.border-focus`, `theme.light.selection` |

Dark theme swaps via `theme.dark.*` semantic equivalents only — never raw values.

## 5. Buttons, controls, forms & fields

| # | Surface | Control | Behavior / binding |
|---|---|---|---|
| VOY-UIUX-F-13-01 | 13.1 | `Sign In` (submit) | `POST /v1/auth/login {username,password}` → stores `access_token`, `refresh_token`, `user` (`view-login.ts:32-53`). Busy state disables + relabels. |
| VOY-UIUX-F-13-02 | 13.1 | Error banner `role=alert` `aria-live=assertive` | Shows `detail`/`message` from 401 body; generic "Authentication service unavailable" on network failure. |
| VOY-UIUX-F-13-03 | 13.1 | Agent credential mode toggle (`spec-only`) | Switches form to client-credentials → `POST /v1/auth/token {client_id,client_secret}` (agent login is live API). |
| VOY-UIUX-F-13-04 | 13.1 | `Forgot / SSO redirect` (`spec-only`) | Defers to Keycloak realm login page; console never handles passwords itself beyond the grant. |
| VOY-UIUX-F-13-05 | 13.2 | Marking checkboxes | Held markings only; unheld are **disabled with reason** (fail-closed: unknown level never granted — `enforcement_decision.py:182`). |
| VOY-UIUX-F-13-06 | 13.2 | `Preview delta` | Recomputes `GET /v1/mcp-gateway/tools/list` under candidate markings; shows tools lost/gained vs current session. |
| VOY-UIUX-F-13-07 | 13.2 | `Start scoped session` / `End session` | `spec-only` API for session minting; today `session_id` travels on the `Caller` (`apps/mcp/gateway.py:126`). |
| VOY-UIUX-F-13-08 | 13.3 | Tenants table (live) | `GET /v1/admin/tenants` — columns: tenant_id, realm, job_count, source_count, artifact_count, last_activity (`view-tenants.ts:29`). |
| VOY-UIUX-F-13-09 | 13.3 | User rows (`spec-only` CRUD) | Today `GET /v1/auth/me` is the only user read; create/disable/realm-role edits happen in Keycloak admin (parity: `08 §7` tokens/OAuth). |
| VOY-UIUX-F-13-10 | 13.4 | Principal picker | human (`GET /v1/auth/me` shape) or agent (capsule/service subject from `Caller.subject`). |
| VOY-UIUX-F-13-11 | 13.4 | `Check` | Runs verdict via `/governance/abac/evaluate` + `/governance/cell-security/check` + `/governance/rls/check`; ordered trace = AEGIS layer order (rbac → abac → cell → classification — `enforcement_decision.py`). |
| VOY-UIUX-F-13-12 | 13.4 | `Export trace` | Emits the trace JSON as a receipt attachment (`spec-only`; body shape follows `enforcement_audit.py` sink). |
| VOY-UIUX-F-13-13 | 13.5 | Shell binding chip | Green "JWT ↔ tenant bound" vs red "MISMATCH — requests will 403". Click opens the §13.2 chip detail. |

**Forms & fields.** Login: `username` (`autocomplete=username`), `password` (`autocomplete=current-password`) — both required, 13px input style per shipped code, labels bound via `<label>`+input pairing (improve: `for`/`id` — see §13). Check-access: principal (select), action (select from `read:*`/`execute:*` vocabulary), resource (deep-linked from selection). Scoped-session: markings (checkbox group), subject (readonly), TTL (`spec-only`).

## 6. State matrix (all nine states, per `09-AGENTIC-ADMIN.md` §8)

| State | 13.1 Login | 13.2 Sessions | 13.3 Tenant admin | 13.4 Check-access | 13.5 Binding chip |
|---|---|---|---|---|---|
| empty | n/a (form always renders) | "No active sessions" + cause hint | "No tenants found" (shipped copy) | "Select a principal and resource" | n/a |
| loading | `Signing in...`, button disabled | skeleton rows (`theme.light.surface-card-hover`) | "Loading..." `role=status aria-live=polite` (shipped) | trace skeleton, verdict pending | pulse skeleton |
| **denied 403/401** | 401 banner with server reason; no field-clearing surprise | 403 card: "scoped sessions require `voyant-admin`" + reason string from `ERR_AUTH_DENIED_*` | 403 replaces table — **never an empty list** (fail-closed invariant) | 403 inline on Check with the `require_permission` message | red chip + tooltip "JWT↔X-Tenant-ID mismatch (403 per tenant_binding)" |
| **degraded (policy-store down)** | Keycloak 503 → "Authentication service unavailable" (shipped `view-login.ts:64`) | Sessions list loads; effective-tools pane shows **fail-closed banner**: "governance policy store unavailable — tool set shown is the DENY default" (`enforcement_types.py:67,270`) | unaffected (admin read path) | Verdict forced DENY with `policy store unavailable` reason; no optimistic ✓ | amber chip "binding OK · policy degraded" |
| partial-data | n/a | session without `session_id` shows "unscoped (subject-keyed)" per `Caller.session_key` | `last_activity` null → "—" (shipped) | some layers error: show per-layer ✓/✗/⚠, overall DENY if any unverifiable (`enforcement_decision.py:131`) | n/a |
| pending-approval | n/a | scoped session awaiting activation approval (routes to `screens/14`) | tenant create awaiting approval (`spec-only`) | grant request button routes to `screens/14` inbox | n/a |
| conflict | two tabs log in → last refresh wins; old JWT 401s on next call | two `Start scoped session` for same subject → 409 `spec-only` | n/a | verdict stale vs concurrent grant change → "re-check" affordance | chip turns red on first mismatched response observed |
| offline | retry banner; local-dev fallback **only** when `VITE_ALLOW_LOCAL_LOGIN` + localhost (shipped) | cached list read-only, banner "offline — showing stale" | stale banner + timestamp | disable Check, show "offline" | grey chip "unknown (offline)" |
| long-text/i18n (ES-EC/EN) | error strings wrap to 3 lines max; `detail` from Keycloak can be long — clamp + tooltip | subject IDs mono `typography.size.micro` w/ full value in tooltip | realm strings wrap | policy names wrap in trace; reason strings ES/EN parity | chip label fixed-width, full text in tooltip |

## 7. Interactions & keyboard map

| Key | Action | Scope |
|---|---|---|
| `Enter` | Submit login / run Check | 13.1, 13.4 |
| `Esc` | Close drawer/modal, cancel edit | all (registered default, `dashboard/src/lib/keyboard.ts:70`) |
| `?` | Shortcut overlay (registered default, `keyboard.ts:61`) | global |
| `Cmd/Ctrl+K` | Command palette (per `10-FLOWS.md` §10 cross-cut contract) | global |
| `1`–`4` | Nav shortcuts (registered defaults `keyboard.ts:80-104`) | global |
| `g` then `s` | Jump to Sessions | 13.2 (`spec-only` binding) |
| `x` | Toggle Check-access drawer on current selection | 13.4 (`spec-only` binding) |

Interactions: every table row is `tabindex=0` with Enter/Space activation (shipped pattern `view-approvals.ts:312-315`, apply to 13.3). Verdict trace rows expand inline to show the AEGIS reason string verbatim — the human must be able to copy the exact deny reason an agent saw. The binding chip is click-through to §13.2 detail and is **never** the sole carrier of the mismatch signal (also: banner + `role=alert`).

## 8. Permission & tenant matrix

> **Role names (O-20):** the columns below render the *shipped* JWT role map
> (`voyant-admin`/`engineer`/`analyst`/`viewer`, `apps/core/security/auth.py`). The canonical product
> taxonomy is the **five roles owned by `17`** — Admin · Operator · Analyst · Viewer · Service-account
> — plus the `role = System` platform tier (config governance, `18`); the single `[inferred]` mapping
> table between the canonical roles and Keycloak realm roles lives in `17 §5`. Matrices here and in
> `09`/`12`/`15`/`16`/`18` only *reference* that canonical set — they never redefine it.

| Capability | voyant-admin | voyant-engineer | voyant-analyst | voyant-viewer | Agent (API principal) |
|---|---|---|---|---|---|
| Login (human grant) | ✓ | ✓ | ✓ | ✓ | via `POST /auth/token` (client credentials) |
| View tenants | ✓ | own realm rows | read-only | denied (403 hard) | denied |
| Check-access any principal | ✓ | own agents | own subjects | denied | may check **itself** only (own `Caller`) |
| Scoped session mint | ✓ | own subjects | denied | denied | denied (session mint is human-bound) |
| Effective-permission view (own) | ✓ | ✓ | ✓ | ✓ | ✓ (tools/list is self-scoped) |
| User CRUD | Keycloak admin role (`spec-only` console) | denied | denied | denied | **never** |
| Bind/alter JWT↔tenant | automatic, server-enforced (`tenant_binding.py`) — no UI affordance can override | — | — | — | — |

Invariants (shipped code, non-negotiable): JWT↔`X-Tenant-ID` mismatch → 403 before any view runs (`TenantMiddleware`); anonymous caller is refused at the MCP gateway (`CallerResolutionError` → 403, `gateway.py:620-632`); cross-tenant identity refused per call (`resolve_caller`); a tenant claim with no principal → 403; no identity under enforcement → 400 ("Tenant identity required"). An agent can never widen its own marking set — markings ride the resolved `Caller`, not the request body.

## 9. AGENT CONTRACT (screens 13.x)

- **Tools invocable (real names, via `GET /v1/mcp-gateway/tools/list` filtered set):** `voyant.governance.schema`, `voyant.lineage`, `voyant.quotas.usage`, `voyant.quotas.tiers`, `voyant.ontology.objects.get`, `voyant.ontology.objects.list`, `voyant.ontology.traverse`, `voyant.ontology.interfaces.list` — read-class. Discovery renders **exactly** the gateway's filtered set (`09` §1).
- **Approval-required actions:** `voyant.quotas.set_tier`, `voyant.ontology.types.create`, `voyant.ontology.links.create|delete`, `voyant.ontology.objects.batch_create`, `voyant.ontology.actions.execute` → routed to `screens/14` per policy.
- **Forbidden moves:** requesting grants for itself and approving them (see `screens/14` §8 — the agent is never an approver of record); reading `keycloak_client_secret` (secret settings are never editable/renderable — `view-settings.ts` `is_secret` guard); setting or clearing `X-Tenant-ID` on behalf of another principal; minting scoped sessions; toggling its own markings.
- **Fail-closed display rule:** if `GET /tools/list` reports a tool absent, the UI must not render it "greyed out" — it is invisible (`09` §1).

## 10. API bindings (verified against code, 2026-12-15)

| Endpoint | Module evidence | Status |
|---|---|---|
| `POST /v1/auth/login` · `POST /v1/auth/token` · `POST /v1/auth/refresh` · `GET /v1/auth/me` · `POST /v1/auth/logout` | `apps/core/auth_api.py:131,163,190,215,232` | **live** |
| `GET /v1/admin/tenants` | `apps/admin_panel/api_search.py:130` | **live** |
| `GET /v1/admin/settings` · `PUT /v1/admin/settings/{key}` (secrets non-editable) | `apps/admin_panel/api_settings.py:30,47` | **live** |
| `POST /v1/governance/abac/evaluate` | `apps/governance/api_abac.py:132` | **live** |
| `POST /v1/governance/cell-security/check` | `apps/governance/api_cell_security.py:138` | **live** |
| `POST /v1/governance/rls/check` | `apps/governance/api_rls.py:62` | **live** |
| `GET /v1/governance/{abac-policies,cell-security-policies,security-policies,row-security-policies,column-mask-defs}` CRUD | `apps/governance/api_*.py` | **live** |
| `GET /v1/mcp-gateway/tools/list` | `apps/mcp/gateway.py:640` | **live** |
| Keycloak integration | `apps/core/auth_api.py:54-78` (`keycloak_url`, `keycloak_realm`, client id/secret in `apps/core/config.py:97-108`); 503 on outage | **live** |
| JWT↔`X-Tenant-ID` 403 binding | `apps/core/security/tenant_binding.py:12-22,66-96` · `apps/core/middleware.py:43-73` | **live** |
| Scoped-session mint/end API | — | `spec-only` (kernel carries `session_id`/`markings` on `Caller` today) |
| User CRUD / role assignment API in console | — (Keycloak admin today) | `spec-only` |
| Session list/replay API | — | `spec-only` |

## 11. Palantir traceability (`VOY-DESIGN-08`)

| This doc | 08 § | Feature (verified in 08 §7) | Clone decision | Why we differ |
|---|---|---|---|---|
| 13.3 | §7 Users/Groups/Tokens/OAuth | Users table w/ attributes, preregistration, token lifecycle | CLONE (SIMPLIFY for v1) | Voyant principals include **agents** (client-credentials login `POST /auth/token`) — Palantir's user table has no agent-principal row. |
| 13.4 | §7 Check access + Access graph | Requirements vs additional-data-requirements, green/failed dots, lineage drill | CLONE+AGENTIC | Our Check runs over **AEGIS layered verdicts** (rbac→abac→cell→classification) and accepts an *agent* as principal — the question Palantir's panel can't ask. |
| 13.4 | §7 Granular policy builder | All/Any/NOT condition groups | **NOT HERE (O-16)** | Policy authoring / ABAC builder is owned by `09` (O-16); 13.4 is **verdict-only** ("why can't X see this") — it renders the verdict + ordered trace and deep-links to 09 to author or change a policy. |
| 13.2 | §7 Markings + scoped sessions | Clearance compartmentalization per session | CLONE (propagation = never-cut gap per `08 §9`) | Fail-closed by construction: unknown clearance never granted (`enforcement_decision.py:182`). |
| 13.5 | §7 Audit/self-logging discipline | Forensic accountability | CLONE+AGENTIC | Binding violations are visible *before* the audit trail, in the shell. |

**`08 §8` must-clone numbers this document implements:** **#15** access grants + Request-access-computing-everything + Approvals inbox (Check-access → request access → screen 14), **#16** markings w/ propagation visibility (13.2 marking checkboxes + tool-set delta preview), **#17** Check-access panel + access graph ("why can't X see it", 13.4 verdict banner + ordered trace + mini access graph), **#19** scoped sessions (clearance compartmentalization per session, 13.2).
**`research/leading-systems-benchmark.md` register (both anchors):** §2.1 row — "Unity Catalog grants/tags/classification" = `partial` (AEGIS policies + clearances live; **no auto-classification scan** — RFP: tag propagation (09)); §2.2 peer capability class — "Grants, RLS, tenant binding — Immuta-class · Power BI RLS" → screen 13 = `partial`, honesty note: auto-classification `spec-only · gap`, scoped-session mint API `spec-only` (kernel carries `session_id`/`markings` today). **Where we exceed (true today):** the Check-access panel answers for *agent* principals as well as humans, and scoped sessions shrink tool discovery fail-closed (unknown clearance never granted, unpermitted tools invisible) — plus REJECT-SELF on every grant the agent requests (AC-AG-003).

## 12. Flows (`VOY-DESIGN-10`) — J3 provisioning, J5 incident

```mermaid
flowchart TD
  L[Login - Keycloak grant or agent client credentials] --> M[GET auth/me - roles + permissions + tenant]
  M --> B{JWT claim matches X-Tenant-ID}
  B -->|no| H403[403 hard denial - chip red - fail-closed - no empty lists]
  B -->|yes| S[Session chip bound]
  S --> C[Check-access - AEGIS verdict + ordered trace]
  C -->|needs grant| A[Request access to screens/14]
  C -->|DENY| E[Explain layer + reason + lineage drill]
  C -->|Export trace| X[Trace attachment receipt - audited]
  S --> T[Scoped session builder - human-only mint]
  T --> U[tools/list shrinks fail-closed - unknown clearance never granted]
  A --> R{Human approver decision}
  R -->|approve| G[Grant receipt to ledger 15]
  R -->|reject| Z[Rejection receipt to ledger 15]
  K[User CRUD - Keycloak admin - human-only] --> R
  P[Policy store down] --> F[Verdict DENY default - fail-closed]
```

**Dual-lane sequence diagrams (parity — same verdict artifact, same receipt shape):**

Agent lane (flagship agent-driven interaction):
```mermaid
sequenceDiagram
  actor H as Human incident commander
  participant A as Agent — LLM (configurable, System Settings)
  participant G as MCP gateway
  participant S as Screen 13 check-access
  participant L as Receipts ledger 15
  H->>A: can svc-ingest read orders rows 1000-1099?
  A->>G: voyant.governance.schema + voyant.lineage reads
  G-->>A: policy schema + lineage context
  A->>S: Check-access - principal svc-ingest - self-scoped
  S-->>A: DENY - cell policy - ordered trace rbac abac cell
  A->>G: request access via screens/14 - grant item
  Note over A,H: REJECT-SELF — the agent can never approve its own grant
  H->>S: approve in 14 - grant activated
  S->>L: grant.activated receipt - before/after + trace
```

Human lane (parity):
```mermaid
sequenceDiagram
  actor H as Human tenant admin
  participant S as Screen 13 console
  participant P as AEGIS policy APIs
  participant L as Receipts ledger 15
  H->>S: Check-access - principal anna - action read table orders
  S->>P: abac evaluate + cell-security check + rls check
  P-->>S: verdict MASK - ordered trace - deny reasons verbatim
  H->>S: Export trace
  S->>L: trace export receipt - same shape as agent lane
  H->>S: Start scoped session - markings L1-INTERNAL + L2-CONFIDENTIAL - human-only mint
  S->>P: recompute tools/list under candidate markings
  P-->>S: 42 of 80 tools visible - delta preview
  S->>L: session.scoped receipt - before/after - undo = end session
```

Lane rule: the verdict + trace artifact is identical for both lanes (AC-13-003); session minting and
user CRUD are labeled human-only; both lanes' decisions land as the same receipt shape in screen 15.

Flow refs: J2 (receipt of the *decision* lands in `screens/15`), J3 (grant → tools → evals), J5 (Kill & Forensics replays what the principal could see — this doc's trace export feeds that pack).

## 13. Accessibility (WCAG 2.2 AA)

- Verdict + binding states are never color-only: ✗/⚠/✓ glyphs + text (`09` fail-closed pairing rule; WCAG 1.4.1).
- Login error banner `role=alert aria-live=assertive` (shipped); loading text `role=status aria-live=polite` (shipped).
- Focus order: shell nav → canvas → agent rail → drawer; `Esc` closes; focus returns to the invoker (2.4.3, 2.1.2).
- All icon-only controls carry `aria-label` (shipped pattern across views).
- Inputs have persistent visible labels + `autocomplete` (shipped in `view-login.ts:96-118`); 2.5.8 target size ≥ 24px on checkbox rows and chips.
- Contrast: danger/success/brand text uses `theme.light.danger` (sangre.600), `theme.light.success`, `theme.light.brand-text` (ember.700) — AA small-text pairs per token descriptions. Traces scroll and are keyboard-reachable (2.1.1).
- Reduced motion honored via `motion.duration.reduced` (2.3.3, 2.2.2).

## 14. Telemetry & acceptance criteria

Telemetry: `auth.login.attempt|success|failure` (reason class, never secrets), `auth.keycloak.unavailable` (503 counter), `tenant.binding.violation` (403 counter + request_id), `session.scoped.start|end` (markings set size, tool count delta), `check_access.verdict` (layer, effect, latency ms), `chip.state.transition`. All events carry `X-Request-ID` (middleware-propagated).

| AC | Requirement | Verifiable behavior |
|---|---|---|
| AC-13-001 | VOY-UIUX-F-13-01 | Login success stores access/refresh/user exactly as `view-login.ts:43-51`; failure renders the server reason in an assertive live region. |
| AC-13-002 | VOY-UIUX-F-13-13 | On JWT↔`X-Tenant-ID` mismatch the console shows a hard 403 state with reason; it never renders a silent empty list (`apps/core/security/tenant_binding.py`). |
| AC-13-003 | VOY-UIUX-F-13-11 | Check-access returns an ordered per-layer trace (rbac→abac→cell→classification) and the overall effect equals AEGIS deny-overrides (`apps/governance/enforcement.py:15-18`). |
| AC-13-004 | VOY-UIUX-F-13-05/06 | Scoped sessions never grant an unknown marking; tool preview equals `GET /tools/list` under candidate markings exactly (fail-closed set equality) **and, before minting, enumerates exactly which tools the scoped session REMOVES** (tool-delta preview — match+exceed row: scoped sessions exist elsewhere; the pre-mint removal preview is ours, `research/2026-12-16-exceeds-register.md` §1.2). |
| AC-13-005 | VOY-UIUX-F-13-08 | Tenant admin renders `GET /admin/tenants` verbatim (six fields) and shows 403 hard state, not empty. |
| AC-13-006 | VOY-UIUX-F-13-02 | Keycloak outage surfaces "Authentication service unavailable" (503 class) and offers retry; no dev fallback outside localhost+`VITE_ALLOW_LOCAL_LOGIN`. |
| AC-13-007 | VOY-UIUX-F-13-09 | Secret settings are never editable or revealed in the console (`is_secret` guard, `view-settings.ts:55`). |
| AC-13-008 | VOY-UIUX-F-13-12 | Exported traces contain the verbatim deny reasons an agent received; export is itself auditable (`enforcement_audit.py` write-fail ⇒ fail-closed). |

**Gaps register (honest).** (a) Scoped-session minting has no API today — `Caller.session_id`/`markings` are kernel-ready but no endpoint sets them from a request; UI must ship `spec-only` until then. (b) User CRUD in-console is absent (Keycloak admin only). (c) Current view code predates the token system (raw hex + `--saas-*` in `view-login.ts`) — tokens are the standard for all new/updated surfaces per `voyant-tokens.json` gate.
