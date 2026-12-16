# RFP-S13 — Auth & Permissions (Sessions, Verdicts, Tenants)

**Chapter ID:** VOYANT-RFP-S13-2026-12-16 · `RFP-S13-001…-019`
**Bound spec (normative annex, detail of record):** `docs/design/screens/13-auth-permissions.md` — VOY-UIUX-F-13-01…-13 · AC-13-001…-008
**Bound mockup (visual contract):** `docs/design/mockups/13-auth-permissions.html` (Spanish UI canonical)
**Pillar (RFP-SCOPE §1):** Pillar 1 — Trust core (authN/Z, tenant binding, AEGIS verdicts) · Pillar 2 — Agentic runtime (scoped sessions) · Pillar 6 — Governance & admin (tenancy)
**PKG/M milestone (RFP-00 §5):** M1 · PKG-G governance core (screens 13 · 14 · 15 · 09 — "approvals + receipts + AEGIS + REJECT-SELF live")

Normative parents: `2026-12-16-RFP-00-MASTER.md` §1–§4 · `2026-12-16-overlap-adjudication.md` (O-17/O-21 ownership, G-06 ruling) · `2026-12-16-exceeds-register.md` · `2026-12-16-RFP-SCOPE-APPROVED.md`. Where this chapter and the annex state the same obligation, the IDs agree; the annex carries the full text and this chapter carries the verifiable shall-row.

---

## §1 Scope binding (what screen 13 owns per adjudication; what it deep-links instead)

**Owns (single-owner rows, adjudication §2):**
- **O-17 — Access verdict ("why can't X see this").** Screen 13.4 is the verdict console of record: `Check` runs `/governance/abac/evaluate` + `/governance/cell-security/check` + `/governance/rls/check` and renders the ordered AEGIS layer trace (rbac → abac → cell → classification). Screen 09 authors the policy; 13 explains the verdict — never the reverse.
- **O-21 — Scoped sessions + verdicts.** The marking-checkbox session builder (`13.2`), `Preview delta` (tools lost/gained under candidate markings) and `Start scoped session` / `End session` are owned here. Policy authoring stays in 09 (O-16).
- **G-06 — Scoped-session mint is human-bound.** The human mints; an agent may only REQUEST (`session_mint` approval item, `spec-only · gap` until the enum ships). Today `session_id` travels on the `Caller` (`apps/mcp/gateway.py:126`) — the mint API is specified forward, never claimed shipped.
- **Auth surfaces (F-13-01…-04):** login form bound to `POST /v1/auth/login`, error banner contract, agent credential mode (client-credentials → `POST /v1/auth/token`, live API), SSO/Forgot deferral to the Keycloak realm (`voyant-humans`).
- **Tenants table (F-13-08):** `GET /v1/admin/tenants` verbatim (six fields).
- **Tenant-binding chip (F-13-13):** JWT ↔ `X-Tenant-ID` binding truth in the shell (hard 403 on mismatch, `tenant_binding.py`).

**Deep-links instead of owning:**
- **Policy authoring / lattice** → screen 09 (O-16); 13.4 is verdict-only.
- **User CRUD** → Keycloak admin (`spec-only` console surface; `GET /v1/auth/me` is the only user read today) — `user_admin` queue type routes the admin acts (RFP-S14 §3).
- **Secret settings / tokens** → screen 12/18 policy (`is_secret` guard: never editable or revealed here, AC-13-007).
- **Receipts/undo ledger + evidence packs** → screen 15; 13.4's `Export trace` attaches to receipts only.
- **Identity merges** → review in screen 14 (`identity_merge` item); 13 renders the affected principals.

## §2 Functional requirements (traceability rows)

Evidence key — `CRn` = `research/competitive/CRn` · `V1…V4` = vendor deep-dives in `research/competitive/vendor/` · `register §x` = `research/2026-12-16-exceeds-register.md` · `register §4.2 #n` = nth row of that table (row-position citation) · `benchmark` = `research/leading-systems-benchmark.md` · `08 §n` = `2026-12-15-VOYANT-V5-OPEN-PALANTIR.md`.

| RFP ID | Obligation (shall) | VOY-* | AC-* | Mockup element | Competitive evidence |
|---|---|---|---|---|---|
| RFP-S13-001 | `Sign In` SHALL submit `POST /v1/auth/login {username,password}` and store `access_token`, `refresh_token`, `user` exactly as `view-login.ts:43-51`; busy state disables + relabels | VOY-UIUX-F-13-01 | AC-13-001 | 13 · Sign-in card — Email · Password · `Entrar` | `V3`/`V4` Databricks auth/SCIM class (`08 §7` tokens/OAuth); benchmark §2.2 identity class |
| RFP-S13-002 | Auth failures SHALL render the server's `detail`/`message` in an assertive live region; network failure shows the generic service-unavailable message — never a silent failure | VOY-UIUX-F-13-02 | AC-13-001 | 13 · error banner `role=alert` `aria-live=assertive` | RFP-NF-006 (announced errors); honesty: server reason verbatim |
| RFP-S13-003 | On Keycloak outage the console SHALL surface "Authentication service unavailable" (503 class) and offer retry; no dev fallback exists outside localhost + `VITE_ALLOW_LOCAL_LOGIN` | VOY-UIUX-F-13-02 | AC-13-006 | 13 · outage banner + retry | fail-closed honesty (RFP-NF-001); CR6 security lanes |
| RFP-S13-004 | Agent credential mode SHALL switch the form to client-credentials → `POST /v1/auth/token {client_id,client_secret}` (agent login is a live API; the toggle is `spec-only` UI) | VOY-UIUX-F-13-03 | AC-13-001 | 13 · "Modo credenciales de agente · POST /auth/token" | `V3`/`V4` service-principal parity (Databricks); O-21 agent-lane session |
| RFP-S13-005 | `Forgot` / SSO SHALL defer to the Keycloak realm login page; the console never handles passwords beyond the grant | VOY-UIUX-F-13-04 | AC-13-001 | 13 · `Entrar con SSO` | `V3`/`V4` SSO/OIDC parity; RFP-NF-007 (no password custody) |
| RFP-S13-006 | The marking checkboxes SHALL offer held markings only; unheld markings are disabled WITH the fail-closed reason — an unknown level is never granted | VOY-UIUX-F-13-05 | AC-13-004 | 13 · Binding/session builder — marking checkboxes | fail-closed (`enforcement_decision.py:182`); register §1.1 "Fail-closed default" |
| RFP-S13-007 | `Preview delta` SHALL recompute `GET /v1/mcp-gateway/tools/list` under candidate markings and show exactly the tools lost/gained vs the current session (set equality; and enumerate which tools the agent will gain before minting) | VOY-UIUX-F-13-06 | AC-13-004 | 13 · `Preview delta` panel (tools lost/gained) | register §4.2 transparency rows; our exceed: pre-mint tool enumeration |
| RFP-S13-008 | `Start scoped session` / `End session` SHALL use the session-mint API once shipped (`spec-only` today; `session_id` travels on the `Caller`, `apps/mcp/gateway.py:126`) — the human mints (G-06) | VOY-UIUX-F-13-07 | AC-13-004 | 13 · `Start scoped session` / `End session` controls | G-06 human-bound mint; honesty: mint API `spec-only · gap` |
| RFP-S13-009 | The Tenants table SHALL render `GET /v1/admin/tenants` verbatim (tenant_id, realm, job_count, source_count, artifact_count, last_activity) and show 403 hard state, not empty | VOY-UIUX-F-13-08 | AC-13-005 | 13 · Tenants table — six columns | `V3`/`V4` SCIM/tenancy parity; honesty: empty ≠ unauthorized (hard 403) |
| RFP-S13-010 | User rows SHALL be `spec-only` CRUD until a user API ships; `GET /v1/auth/me` is the only user read and create/disable/realm-role edits happen in Keycloak admin — never a fake console CRUD | VOY-UIUX-F-13-09 | AC-13-007 | 13 · Users tab — read rows + Keycloak deep link | honesty: user CRUD `spec-only` (verified absent); `08 §7` tokens/OAuth parity |
| RFP-S13-011 | Secret settings SHALL never be editable or revealed in the console (`is_secret` guard, `view-settings.ts:55`) | VOY-UIUX-F-13-09 | AC-13-007 | 13 · settings rows — secret values absent | RFP-NF-007 (never echo secrets); O-34 (secret surfaces: 02/28/18) |
| RFP-S13-012 | The principal picker SHALL accept a human (`GET /v1/auth/me` shape) or an agent (capsule/service subject from `Caller.subject`) — never a typed free-form principal | VOY-UIUX-F-13-10 | AC-13-003 | 13 · principal picker (human | agent) | `V2` check-access subject parity (`08 §7` #17); O-17 |
| RFP-S13-013 | `Check` SHALL run `/governance/abac/evaluate` + `/governance/cell-security/check` + `/governance/rls/check` and render the ordered trace = AEGIS layer order (rbac → abac → cell → classification); the overall effect equals deny-overrides | VOY-UIUX-F-13-11 | AC-13-003 | 13 · Check-access verdict — ordered layer trace | `V2`/`V1` check-access panel + access graph (`08 §8` #17); register §1.1 fail-closed (deny-overrides) |
| RFP-S13-014 | `Export trace` SHALL emit the trace JSON as a receipt attachment (`spec-only`; body shape follows `enforcement_audit.py`); exported traces contain the verbatim deny reasons an agent received and the export itself is auditable (write-fail ⇒ fail-closed) | VOY-UIUX-F-13-12 | AC-13-008 | 13 · `Export trace` — receipt attachment | register §1.1 receipts (CR7); RFP-NF-002 |
| RFP-S13-015 | The shell binding chip SHALL render green "JWT ↔ tenant bound" vs red "MISMATCH — requests will 403"; on mismatch the console shows a hard 403 state with reason and never a silent empty list | VOY-UIUX-F-13-13 | AC-13-002 | 13 · 13.5 TENANT BINDING chip | RFP-NF-008 (no existence leaks); `tenant_binding.py` hard 403 |

## §3 HITL gates (G-row rulings touching this screen)

| Gate | Human-only verb | REJECT-SELF site (hidden affordance + service DENY) | Queue request_type (screen 14) |
|---|---|---|---|
| Scoped-session mint (G-06) | `Start scoped session` — **human-bound mint**; the agent may only REQUEST | agent self-mint: affordance absent + API DENY once the mint endpoint ships; today the `Caller`-bound `session_id` never grants unknown markings (AC-13-004) | `session_mint` (adjudication §5 — `spec-only · gap` until the model ships it; interim chip rule in RFP-S14 §3) |
| Marking grant on a session | human checks only held markings; unknown levels are structurally ungrantable | agent may not widen its own markings (Preview delta shows the human the exact delta) | part of `session_mint` (spec-only · gap) |
| Session end | `End session` — human (owner/admin) | agent may not end another principal's session to escape its scope | not queued (human-only act) |
| Identity merge review | human `Approve merge` in the queue | the proposing agent never approves its own merge | `identity_merge` (adjudication §5 — `spec-only · gap`; interim chip rule) |
| User create/disable/realm-role | Keycloak-admin act (console `spec-only`); human-only | agent never (user CRUD absent + affordance absent) | `user_admin` (adjudication §5 — `spec-only · gap`; interim chip rule) |
| Access verdict export | human `Export trace` (receipted); agent receives traces only of its own calls | agent never exports another principal's trace | `data_export` (live enum) |

## §4 Dual-drive + honesty obligations

**Both lanes (VOY-UIUX-D-01):** the agent lane signs in via client-credentials, checks its own access (verdict console answers "why can't the agent see this" with the same trace), previews tool deltas and requests scoped sessions; the human lane mints, administers and answers for humans and agents alike. Agent analysis runs on **LLM (configurable, System Settings)** — zero model-brand strings (VOY-UIUX-D-02 / RFP-NF-005).

**Gap markers that MUST render on this screen:**
- **G-06 cite:** scoped-session mint is human-bound; the agent request path is `session_mint` (`spec-only · gap` until the enum ships) — the screen renders the request affordance and the honest gap string, never a working self-mint.
- **N-02 cite (O-45):** `unknown ≠ 0` / stale ≠ green owned at `09 §8`; here it governs verdict freshness ("log ingested up to…" class as-of on traces) — cited, never restated.
- `spec-only · gap` (verified absent): session-mint API (today `session_id` on `Caller`), user CRUD (Keycloak admin), `Forgot`/SSO redirect UI (realm deferral), `Export trace` composition (sink live, attachment UI forward).
- Fail-closed honesty laws enforced here: unknown marking level never granted; mismatch = hard 403 with reason (never empty-list); denial traces verbatim; no dev auth fallback outside localhost + `VITE_ALLOW_LOCAL_LOGIN`.
- A verdict is the server's — the console never re-derives or "improves" a denial reason (AC-13-008 verbatim rule).

## §5 Non-functional rows specific to this screen

| RFP ID | Obligation | Evidence / binding |
|---|---|---|
| RFP-S13-016 | AuthN/Z fails closed: unknown marking = denied; mismatch = hard 403; Keycloak outage = 503-class banner + retry; no silent degradation | RFP-NF-001 · AC-13-004/006 · `enforcement_decision.py:182` |
| RFP-S13-017 | Passwords/secrets/tokens are never rendered, echoed or exported; the console handles credentials only as the grant requires | RFP-NF-007 · AC-13-007 · `is_secret` guard |
| RFP-S13-018 | Every verdict export is itself auditable and write-failure fails closed (`enforcement_audit.py`); traces are verbatim | RFP-NF-002 · AC-13-008 |
| RFP-S13-019 | Auth errors announce via assertive live region; all controls keyboard-reachable; status chips carry glyph + text (never color-only), contrast ≥ 4.5:1 | RFP-NF-006 · WCAG 2.2 AA (annex §6.1) · AC-13-001 |

## §6 Out of scope / owned elsewhere (O-row deep links — never a second state machine)

- **O-16** policy authoring/lattice → screen 09 (13.4 = verdict only) · **O-11** approval decisions → screen 14 (`session_mint`/`identity_merge`/`user_admin` items land there) · **receipts/undo/evidence** → screen 15 · **secret surfaces** → 02 (connector) / 28 (service principals, OIDC, rotation) / 18 (provider keys) — none here · **O-20** role taxonomy (canonical five + `role = System`) → screen 17.
- **O-17 boundary:** 13 owns the verdict RENDERING + composition; 09 owns the policy ARTIFACT and its evaluation endpoints' content; the enforcement engine is the shared AEGIS layer (`apps/governance/enforcement*.py`) — no second evaluation path anywhere.
- **O-21 boundary:** 13 owns session mint/end + markings; 22 owns the agent capsule view; the MCP gateway enforces the `Caller` binding (`apps/mcp/gateway.py`).
- Tenant provisioning/SSO realm config → Keycloak admin (console read-only).

## §7 Traceability completeness

Programmatic count (method: `grep -oE 'VOY-[A-Z0-9]+-[A-Z0-9-]+' docs/design/screens/13-auth-permissions.md | sort -u`, complete IDs only): **13 VOY-\* requirement IDs** — VOY-UIUX-F-13-01 through -13.

**All 13 covered** (rows RFP-S13-001…-015: -01 → 001 · -02 → 002–003 · -03 → 004 · -04 → 005 · -05 → 006 · -06 → 007 · -07 → 008 · -08 → 009 · -09 → 010–011 · -10 → 012 · -11 → 013 · -12 → 014 · -13 → 015; **zero uncovered**). **All 8 AC-\* covered** (AC-13-001…-008: -001 serves rows 001–005 · -002 → 015 · -003 → 012–013 · -004 → 006–008 · -005 → 009 · -006 → 003 · -007 → 010–011 · -008 → 014). Framework/doc IDs (VOY-UIUX-D-01, VOY-DESIGN-08/10) are laws/parents bound via the master, outside the N = 13 requirement count. No requirement of this annex lacks a row; no row lacks a VOY-\* ID.
