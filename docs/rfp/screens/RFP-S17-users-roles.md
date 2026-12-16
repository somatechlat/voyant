# RFP-S17 — Users & Roles

**Chapter ID:** RFP-S17 · 2026-12-16 · **Status:** `draft · pending user approval gate` (RFP-00 §7)
**Bound spec (normative annex):** `docs/design/screens/17-users-roles.md`
**Bound mockup (visual contract):** `docs/design/mockups/17-users-roles.html`
**Pillar:** RFP-SCOPE §1 · Pillar 6 — Governance & admin · access (role/tenant binding)
**PKG/M milestone:** RFP-00 §5 · M5 — PKG-X
**Compliance:** ISO/IEC/IEEE 29148:2018 (shall-style · verifiable · traceable) · annex: ISO 9241-11/210 · ISO/IEC 25010:2023 · WCAG 2.2 AA
**Laws binding this chapter:** VOY-EXC-LAW-01 (features copied, CODE never) · VOY-UIUX-D-01 dual-drive · VOY-UIUX-D-02 zero model-brand strings · fail-closed · receipts-or-it-did-not-happen · honesty markers permanent (RFP-NF-012)

---

## §1 Scope binding

**Owns (adjudication `research/2026-12-16-overlap-adjudication.md`):**

- **O-20 — the canonical five-role system.** This screen is the **user/role register document of
  record** for the canonical roles **Admin · Operator · Analyst · Viewer · Service-account**, plus the
  `role = System` platform tier. The roles matrix (region G) *is* that register; every other screen
  quotes it and may never redefine it (the Service-account row carries its hard limits verbatim:
  `no login`, `read masked · no export`).
- **G-07 — Operator approve gate.** An Operator may approve invites ONLY when the invite carries no
  derived role grants (pure membership); any role-bearing invite escalates to an Admin approver —
  see §3.
- **Bound to 15's contract (O-13 slots):** every user/role change (invite · approve · amend · reject ·
  suspend · restore · revoke) writes one receipt (decision, actor, lane, before/after) into screen 15's
  ledger; undo is a new receipt. Inbox **draft id** `voyant.users.draft` · approval **item id** (14
  queue) · **receipt id** (15).

**Deep-links instead of owning (never a second state machine):** the Approve / Reject / Amend
decision **verbs** are **14**'s single queue (this screen renders the pending list and deep links into
it); impersonated-self sessions are **13** (O-35); the explainable-stop audit matrix is **09-03**
(O-31); failed ingest / partial success is explained in **02** (O-33); AEGIS policy authoring is
**22** (O-21); the receipts ledger itself is **15** (O-13).

**Live spine (annex §10, verified 2026-12-15):** `GET /v1/auth/me` is the only verified user read.
User directory / invite / role-assignment CRUD is Keycloak-side and **`spec-only · gap`** — see §4.

## §2 Functional requirements

| RFP ID | Obligation (shall) | VOY-* | AC-* | Mockup element | Competitive evidence |
|---|---|---|---|---|---|
| RFP-S17-001 | The add-user panel shall offer both lanes at parity: the agent draft (Lane A) and the manual form (Lane B) shall produce the identical artifact schema (email, role, tenant, scopes, lease) and receipt shape | VOY-UIUX-F-17-01 | AC-17-001 | 17 · `Dual-drive · add a user two ways` — D · Lane A (`[smart_toy Ask agent to add]`) + E · Lane B (`[person_add Add user]`) | register §1.1 dual-drive parity — EVERY feature agent-driven AND human-driven at parity (no leading system has this) · benchmark §0 |
| RFP-S17-002 | Agent-drafted invites and role changes shall remain `pending-approval` until a human decision, with REJECT-SELF enforced twice (affordance hidden incl. keyboard shortcut + service refuses fail-closed) | VOY-UIUX-F-17-02 | AC-17-002, AC-17-003 | 17 · F · `Pending · agent-drafted` (`[task_alt Approve]` · `[close Reject]`) + `Policy trace` panel | register §1.1 REJECT-SELF — enforced TWICE everywhere, visible as policy trace before the decision (CR3 · CR5); `08 §8 #3` — CLONE+AGENTIC |
| RFP-S17-003 | The manual form shall create the same invite artifact directly (human lane), receipted, with a stated expiry | VOY-UIUX-F-17-03 | AC-17-004 | 17 · E · `[person_add Send invitation]` · `Invitation · carlos@acme.ec · Analyst · acme-prod` | `08 §8 #15` access grants + Request-access + Approvals inbox — CLONE+AGENTIC (annex §11) |
| RFP-S17-004 | The pending list shall distinguish `agent-drafted` (`act`) from `manual invite` (`sent`) items with expiry dates and deep links to the decision surface | VOY-UIUX-F-17-04 | AC-17-005 | 17 · F · pending list rows (`Pending · agent-drafted` vs `sent`) with `expires` chips | CR2 — Palantir Approvals persisted decision log + Databricks RFA queue (match); our delta is the lane label + receipt chain |
| RFP-S17-005 | The users table shall render name, role, tenant, status, last-seen with status as icon + label + text (ACTIVE/SUSPENDED), and per-row actions shall be hidden (never greyed-disabled) when the principal may not perform them | VOY-UIUX-F-17-05 | AC-17-006 | 17 · G · `Users` (`Ana Torres · Viewer · acme-lab` · `Carlos Pérez · Analyst · acme-prod`) · `[edit Edit]` · `[block Suspend]` · `[refresh Restore]` | `08 §7` Users/Groups/Tokens/OAuth — CLONE+AGENTIC: Voyant principals include agents/service accounts with lease semantics (`13 §11`) |
| RFP-S17-006 | The roles matrix shall document the five canonical roles (Admin · Operator · Analyst · Viewer · Service-account) with their exact powers and limits, plus the `role = System` platform tier; this document owns the canonical role set (O-20) | VOY-UIUX-F-17-06 | AC-17-007 | 17 · G · `Roles · what each can do` · `[rule Edit role]` | `08 §7` role administration — SIMPLIFY: five legible roles with hard limits instead of raw permission sprawl; register §3 "Unity Catalog grants/tags" must-match (status `partial`) |
| RFP-S17-007 | The inspector shall show the role-change diff (before → after, scopes, lease, blast radius) computed from the draft artifact — never hand-written | VOY-UIUX-F-17-07 | AC-17-008 | 17 · H · `Role change · before → after` | Databricks "impact before change" lineage — CLONE: diff, blast radius and policy trace shown *before* the approval, not after (annex §11) |
| RFP-S17-008 | Every user/role change (invite, approve, amend, reject, suspend, restore, revoke) shall write one receipt into the shared ledger (15); undo is a new receipt whose original is never edited or deleted | VOY-UIUX-F-17-08 | AC-17-009 | 17 · receipt links (`Receipt r-8847 · agents.list`) across F/G/H | register §1.1 "Receipts + forward-only undo" · `08 §8 #3` action types spine + undo — CLONE+AGENTIC |
| RFP-S17-009 | The screen shall enforce tenant binding (`X-Tenant-ID` ↔ JWT) and fail-closed states per §6 with no optimistic rows | VOY-UIUX-F-17-09 | AC-17-010 | 17 · shell error states (hard 403 card · fail-closed banner) | register §1.1 fail-closed default — policy-store outage → DENY (deny-overrides), nothing optimistic-rendered (CR3 · CR5) |
| RFP-S17-010 | An Operator may approve invites ONLY when the invite carries no derived role grants (pure membership); any role-bearing invite shall escalate to an Admin approver (G-07) | VOY-UIUX-F-17-10 | AC-17-011 | 17 · F · `[task_alt Approve invite]` — visible for Operator only on pure-membership rows; role-bearing rows render `escalated to Admin` | CR2 — Databricks RFA is access-grants-only (precedent); G-07 adjudication closes the escalation rule; O-20 role register |

## §3 HITL gates

| G-row | Gate | Human-only verb | REJECT-SELF site | Queue type |
|---|---|---|---|---|
| G-07 | Operator approve scope is exactly **pure membership** (no derived role grants). Any invite carrying a role grant renders `escalated to Admin` and the Operator's `Approve` is hidden (never disabled) | `[task_alt Approve invite]` | the drafting agent principal never sees `Approve` for its own draft (AC-17-003) | `access_request` (live enum) for invites/role grants; unmatched classes render `action_execution` + visible `tipo pendiente` chip (T-06 interim) |
| AC-17-002/003 | The agent lane only ever **drafts**: `Send invitation` is human-only execution; an agent shall never cause an invite or a role grant to exist by itself | `[person_add Send invitation]` (human lane) | REJECT-SELF ×2 — `Approve` hidden incl. keyboard shortcut + service DENY with denial receipt + `users.reject_self_blocked`-class telemetry | `access_request` |
| AC-17-006 | `Suspend` / `Restore` / `Revoke` are human-only, each with typed confirmation and one receipt | `[block Suspend]` · `[refresh Restore]` | decider ≠ the affected agent principal | `action_execution` |
| O-20 (standing) | Role limits are **hard service-side** (`no login` · `read masked · no export`), never UI-only decoration; the matrix renders what the service enforces | `[rule Edit role]` (role-change drafts go to 14) | n/a | `action_execution` |
| T-05 (standing) | The self-approval API guard is a REQUIRED fix — never claimed "enforced API-side"; multi-approver is **NOT functional** (`required_approvers_count = 1`) and shall never display as functional | all confirms above | as above | as above |

## §4 Dual-drive + honesty obligations

| # | Obligation | Agent lane | Human lane | Marker / citation |
|---|---|---|---|---|
| 1 | Both lanes shall produce the identical invite/role-change artifact schema and receipt shape | `Ask agent to add` → draft only | `Add user` / `Send invitation` direct | VOY-UIUX-D-01 · AC-17-001 |
| 2 | The human lane ALWAYS exists beside every agent verb | drafts | executes | D-01 dual-drive law |
| 3 | Agent draft tool naming | `voyant.users.draft` is a **visual-contract label only** — `[unverified]`; exact tool spelling is reconciled from `GET /mcp-gateway/tools/list` | n/a | annex §10 gap honesty |
| 4 | User directory / invite / role-assignment API | never writes directly | console CRUD `spec-only · gap` — user CRUD is Keycloak-side today, no console endpoint verified (`13 §10`); every route shaped for them is spec-only | gap G6 · annex §10 |
| 5 | Invite lifecycle values (`expires 2026-12-22`, `lease 90d`) | same render both lanes | same | design defaults `[inferred]` — never presented as verified-feed values |
| 6 | Role → realm-role mapping (Admin/Operator/Analyst/Viewer/Service-account ↔ Keycloak) | never asserted | never asserted | reconciled at implementation; the mapping is **not** claimed live |
| 7 | Multi-approver | never shown as functional | never shown as functional | T-05 / G-04 — `required_approvers_count = 1` enforced; a multi-approver affordance is a forbidden display |
| 8 | REJECT-SELF ×2 + visible policy trace before every decision | requester never sees `Approve` | decider ≠ requester | AC-17-003 · AC-AG-003 · register §1.1 |
| 9 | Honest rendering of directory facts | never fabricates a user, a role or a last-seen | same | status icon + label + text · `unavailable` for unfetched fields · N-02 |

## §5 Non-functional rows (IDs continue the chapter sequence)

| RFP ID | Non-functional obligation (shall) | Binding / evidence |
|---|---|---|
| RFP-S17-011 | A JWT↔`X-Tenant-ID` mismatch shall render the hard 403 card (reason + request id); cross-tenant users and roles shall be unreachable (403), not merely hidden — and 403 never leaks the existence of unauthorized rows | AC-17-010 · RFP-NF-008 |
| RFP-S17-012 | A policy-store outage shall render the fail-closed banner and disable every decision action with an explicit reason — no optimistic rows, no assumed grants | AC-17-010 · N-01 · RFP-NF-001 |
| RFP-S17-013 | The five canonical roles' powers/limits shall be enforced service-side and quoted from this register by every other screen; no screen may invent a sixth role | O-20 · AC-17-007 · RFP-NF-010 |
| RFP-S17-014 | Every console action shall have a CLI verb and an agent (MCP) verb — except `Send invitation` and role-grant application, which stay human-only execution paths (D-01 §5) | RFP-NF-009 · VOY-UIUX-D-01 |
| RFP-S17-015 | The screen shall meet WCAG 2.2 AA: status icon + label + text (never color alone), keyboard-navigable roles matrix, live regions announcing decision receipts, hidden actions removed from the tab order | RFP-NF-006 · annex §13 |

## §6 Out of scope / owned elsewhere (O-row deep links)

| Capability | Owner (deep link) | This chapter shows |
|---|---|---|
| Approve / Reject / Amend decision verbs and the single queue | 14 (O-11 · O-12 · G-05) | pending list + deep links — never a second queue |
| Impersonated-self sessions | 13 (O-35) | deep link only |
| Explainable-stop audit matrix | 09-03 (O-31) | `Access audit` deep link |
| Failed ingest / partial-success explanation | 02 (O-33) | deep link from the affected subject |
| AEGIS policy authoring | 22 (O-21) | `Policy trace` read-only component (O-06 lives in 24) |
| Receipts ledger (the book itself) | 15 (O-13) | this screen writes receipts, never renders a second ledger |
| Platform tier (`role = System`) configuration | 18 (O-18/O-19) | matrix row documented here, configured there |

## §7 Traceability completeness

Programmatic count of the annex's screen-requirement IDs —
`grep -oE 'VOY-UIUX-F-17-[0-9]+' docs/design/screens/17-users-roles.md | sort -u | wc -l` → **10**.
**All 10 covered (VOY-UIUX-F-17-01 … VOY-UIUX-F-17-10; zero uncovered)** — rows RFP-S17-001…010 map
1:1 in order. The annex's remaining `VOY-*` tokens are cross-references (`VOY-UIUX-D-01`/`D-02` laws ·
`VOY-DESIGN-10` parent doc · the `VOY-UIUX-F-17-` scheme header), not screen requirement IDs.
AC bindings: the annex AC table binds AC-17-001…011 and every one is carried (001→row 001 ·
002/003→row 002 · 004→row 003 · 005→row 004 · 006→row 005 · 007→row 006 · 008→row 007 · 009→row 008 ·
010→row 009 · 011→row 010). Flags for the REPORT (never chapter rows): `voyant.users.draft` is
`[unverified]`; user CRUD is Keycloak-side `spec-only · gap`; invite lifecycle values are design
defaults `[inferred]`; the role → realm-role mapping is not claimed live; multi-approver is NOT
functional (count = 1).
