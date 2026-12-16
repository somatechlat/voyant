# RFP-S16 — Profile & Account

**Chapter ID:** RFP-S16 · 2026-12-16 · **Status:** `draft · pending user approval gate` (RFP-00 §7)
**Bound spec (normative annex):** `docs/design/screens/16-profile-account.md`
**Bound mockup (visual contract):** `docs/design/mockups/16-profile-account.html`
**Pillar:** RFP-SCOPE §1 · Pillar 6 — Governance & admin · Personal keys (O-22 owner surface)
**PKG/M milestone:** RFP-00 §5 · M5 — PKG-X
**Compliance:** ISO/IEC/IEEE 29148:2018 (shall-style · verifiable · traceable) · annex: ISO 9241-11/210 · ISO/IEC 25010:2023 · WCAG 2.2 AA
**Laws binding this chapter:** VOY-EXC-LAW-01 (features copied, CODE never) · VOY-UIUX-D-01 dual-drive · VOY-UIUX-D-02 zero model-brand strings · fail-closed · receipts-or-it-did-not-happen · honesty markers permanent (RFP-NF-012)

---

## §1 Scope binding

**Owns (adjudication `research/2026-12-16-overlap-adjudication.md`):**

- **O-22 — personal keys / rotate.** Sole owner of the *personal* API-key lifecycle (create · show
  once · masked default · rotate · revoke). Rotation is governed by **one** step-up rule shared by
  every key surface: personal keys here · platform keys `18` · integration/sensor keys `12`. The new
  key value is displayed **once** to the human owner and never to any agent principal in any state.
- **Bound to 15's contract (O-13 slots):** every profile, preference and security change writes one
  receipt into screen 15's ledger (actor · lane · before/after) within one request; an `Undo` handle
  here only emits 15's inverse-receipt contract — this screen never reverts anything itself. Inbox
  **draft id** `voyant.profile.draft` · approval **item id** (14 queue) · **receipt id** (15).
- **The personal identity field belongs to the human alone.** The agent lane may act only as the
  impersonated self, composing proposals inside the owner's own scopes — personal identity is not an
  agent-owned dataset. `role = System` NEVER renders in the personal identity picker (System is
  platform automation config, owned by `18`).
- **Fail-closed (annex §7 law):** a restricted-identity violation keeps the constrained identity,
  expands the audit scopes, and writes a security receipt; the `AgentDraft` is **lost** and never
  persisted without a passing policy check (annex law quoted verbatim: "must not silently persist an
  unrestricted draft when the policy check is unavailable").

**Deep-links instead of owning (never a second state machine):** O-05 session replay / forensics /
redaction is owned by **01**; the OAuth connect · mint · refresh · revoke · swap flow is owned by
**06** — this screen renders `Disconnect` only; the audit access matrix is **09-03** (O-31); the user
directory, invites and role register are **17** (O-20); the receipts ledger itself is **15** (O-13).

**Live spine (annex §10, verified 2026-12-15):** `GET /v1/auth/me` is the only verified user read.
Profile/preference writes, passkeys, sessions and personal-key APIs are **`spec-only · gap`** (see §4).

## §2 Functional requirements

| RFP ID | Obligation (shall) | VOY-* | AC-* | Mockup element | Competitive evidence |
|---|---|---|---|---|---|
| RFP-S16-001 | The account card shall render the owner's identity (display name, email, role, locale + timezone, account status) read-only from `GET /v1/auth/me`, with `unavailable` for every unfetched field | VOY-UIUX-F-16-01 | AC-16-001 | 16 · F · `Your account` card (`María Ruiz · maria.ruiz@acme.ec`) | `08-PALANTIR-BENCHMARK` §7 Users/Groups/Tokens/OAuth — CLONE (SIMPLIFY), annex §11; Voyant also shows agent principals (`13`) while the human profile stays human-owned |
| RFP-S16-002 | Preferences (theme, language, approvals digest, mentions, agent-activity visibility) shall be editable by the human owner only, and every change shall write a receipt within one request | VOY-UIUX-F-16-02 | AC-16-002, AC-16-003 | 16 · G · preferences card (`light_mode Theme` · digest · mentions toggles) | register §1.2 "Receipted preferences + ARCO export" — nobody receipts preferences (CR2); `08 §8 #3` action-types spine — CLONE+AGENTIC |
| RFP-S16-003 | The security panel (passkeys · active sessions · personal API keys) shall be human-only: invisible to agent principals and never editable or readable in agent context; keys render name, scopes and rotation date only, masked by default | VOY-UIUX-F-16-03 | AC-16-005, AC-16-006, AC-16-007 | 16 · H · `Security · human-only` (`Passkeys` · `Add passkey` · `Active sessions` · `Personal API keys` · `Show once`) | register §1.2 Human-only Security & Privacy Exceeds; `08 §5` open-source posture "secrets never rendered" — EXCEED (annex §11) |
| RFP-S16-004 | Every profile, preference and security change shall write one receipt (actor, lane, before/after) into the shared ledger (15); undo is a new receipt whose original is never edited or deleted, and an `Undo` handle here is only an emitting handle of 15's contract | VOY-UIUX-F-16-04 | AC-16-002, AC-16-007 | 16 · receipt chips (`Receipt r-8842 · ingest orders`) in the inspector + `Your recent decisions` | register §1.1 "Receipts + forward-only undo" — EXCEED: no leading system receipts a preference change; identity accountability is total (CR2) |
| RFP-S16-005 | `Export my data` shall produce a receipted personal-data export (ARCO/LOPDP path, `02 §7`) that excludes secrets and other subjects' data; the export job and its result both land as receipts | VOY-UIUX-F-16-05 | AC-16-008 | 16 · `[download Export my data]` | register §1.2 ARCO export row · register §1.6 DSR statutory clocks + erasure receipts (CR7) — Voyant ships the statutory path inside the same screens |
| RFP-S16-006 | Agent proposals touching this screen shall land as drafts (needs-you + overlay) and may only be applied by a human; the self-approval affordance shall be hidden from the requesting principal | VOY-UIUX-F-16-06 | AC-16-004, AC-16-009 | 16 · inbox (`Grant request · explorador-01 · 9 → 12 tools` · `Policy stop · explorador-01`) + agent overlay answer `profile edit: human-only` | register §1.1 REJECT-SELF (enforced twice — no vendor hides the affordance); `08 §8 #15` access grants + Approvals inbox — CLONE+AGENTIC |
| RFP-S16-007 | The inspector shall render session & clearance context (lease + expiry, device, MFA factors, clearances, tenant sovereignty label) and the owner's recent decisions each linked to its receipt, with `stale` labeling on aged data | VOY-UIUX-F-16-07 | AC-16-010 | 16 · I · `Session & clearance` · `Your recent decisions` | `08 §8 #3` action types spine + undo — CLONE+AGENTIC (annex §11); N-02 honest status semantics (`stale` never green) |

## §3 HITL gates

| G-row | Gate | Human-only verb | REJECT-SELF site | Queue type |
|---|---|---|---|---|
| O-22 | Personal key rotation is human-only and gated by **step-up re-authentication** (passkey + TOTP, `[inferred]` — step-up policy pinned at implementation) — the ONE rotation rule shared with `18` (platform keys) and `12` (integration/sensor keys). The new value is shown once to the human owner; the rotation writes a receipt | `[Rotate]` on `Personal API keys` after step-up | rotation requested by an agent principal ⇒ service DENY + denial receipt (the requester never sees `Rotate`) | `action_execution` (live enum) for the rotation receipt in 15's ledger |
| AC-16-006 | `Revoke all` requires typed confirmation with a **cascade preview** (sessions killed, drafts kept) and writes a receipt; recovery is a new login, never an undo of the revoke | `[block Revoke all]` + typed confirm (`role="dialog"` `aria-modal="true"` + focus trap + `Esc`) | decider ≠ the agent principal whose session is revoked (AC-AG-003) | `action_execution` |
| AC-AG-003 (standing) | No self-approval anywhere on this screen's decision paths | `Apply` on an agent draft · step-up confirm | `Apply`/`Approve` hidden for the requester incl. its keyboard shortcut + service DENY with denial receipt | `action_execution` (draft path emits 14's item id) |
| O-20 (standing) | Preference and security writes are **owner-only**: an agent principal's write attempt is refused fail-closed with a denial receipt and no optimistic UI (AC-16-003); `role = System` NEVER appears in the personal identity picker | every preference/security write | n/a — the write is refused, not decided | n/a (denial receipt only) |
| T-05 (standing) | The self-approval API guard is a REQUIRED fix — never claimed "enforced API-side" | all confirms above | as above | as above |

## §4 Dual-drive + honesty obligations

| # | Obligation | Agent lane | Human lane | Marker / citation |
|---|---|---|---|---|
| 1 | Both lanes shall produce the identical change artifact and receipt shape for every editable field | composes proposals as the impersonated self, strictly inside the owner's own scopes | direct edits (account read-only; preferences editable) | VOY-UIUX-D-01 · AC-16-002 |
| 2 | Personal identity is not an agent-owned dataset | never receives passkey material, session tokens or API-key values in any payload | `Security · human-only` panel | AC-16-005 · N-11 ("secrets never rendered") |
| 3 | Profile-write API | tool `voyant.profile.draft` is a visual-contract label — `[unverified]` until it appears in `GET /mcp-gateway/tools/list`; until then the agent lane is draft-only | form UX is `spec-only · gap` — no verified write endpoint (`GET /v1/auth/me` is the only verified user read) | gap G5 · annex §10 |
| 4 | Passkeys / sessions / personal-key API | never | console CRUD `spec-only · gap` — Keycloak-side flows exist (`13 §10`), console CRUD not verified | annex §10 gap |
| 5 | Key display-once semantics | never sees the value | `Show once` after `Rotate` | depends on an unverified rotation route shape — masking + display-once are `spec-only · gap`, pinned at implementation |
| 6 | OAuth provider/token lifecycle | never | `Disconnect` only | `06` owns connect · mint · refresh · revoke · swap — this screen shows no second token path |
| 7 | Fail-closed rescope on restricted-identity violation | `AgentDraft` **lost** — never persisted without a passing policy check | same rule both lanes | quoted law: "must not silently persist an unrestricted draft when the policy check is unavailable" + security receipt + expanded audit scopes (annex §7) |
| 8 | REJECT-SELF on every agent draft | requester never sees `Apply` | decider ≠ requester | AC-AG-003 · T-05 API guard **REQUIRED fix**, never claimed done |
| 9 | Honest rendering of missing identity data | never fabricates a field | same | `unavailable` for unfetched fields · `stale` on aged inspector data · N-02 (`unknown ≠ 0`, `stale ≠ green`) |

## §5 Non-functional rows (IDs continue the chapter sequence)

| RFP ID | Non-functional obligation (shall) | Binding / evidence |
|---|---|---|
| RFP-S16-008 | A restricted-identity (step-down) violation shall keep the constrained identity, expand the audit scopes and write a security receipt; the pending agent draft is discarded, never persisted on an unverifiable policy check | annex §7 law · AC-16-009 · RFP-NF-001 (fail-closed) |
| RFP-S16-009 | Every read/write on this screen shall pass the tenant binding (`X-Tenant-ID` ↔ JWT); a mismatch renders the hard 403 card (reason + request id), never an empty or partially-rendered profile | RFP-NF-008 · annex §6/§8 |
| RFP-S16-010 | No agent-facing surface (UI, transcript, tool payload, telemetry) shall ever carry passkey material, session tokens or API-key values | AC-16-005 · N-11 · RFP-NF-004 |
| RFP-S16-011 | The screen shall meet WCAG 2.2 AA: dialogs (`Revoke all`, `Rotate` step-up) render `role="dialog"` `aria-modal="true"` with focus trap + `Esc`; status is icon + label + text; live regions announce receipt outcomes | RFP-NF-006 · annex §13 |
| RFP-S16-012 | Undo shall never be local: an `Undo` handle here emits 15's inverse-receipt contract and the inverse lands as a new receipt; this screen holds no revert code path of its own | RFP-NF-003 · O-13 (15 owns the contract) |
| RFP-S16-013 | Every console action shall have a CLI verb and an agent (MCP) verb — except the human-only set (security panel, rotation, revoke), which renders `profile edit: human-only`-class pointers in the agent lane | RFP-NF-009 · VOY-UIUX-D-01 |

## §6 Out of scope / owned elsewhere (O-row deep links)

| Capability | Owner (deep link) | This chapter shows |
|---|---|---|
| Session replay / forensics / redaction | 01 (O-05) | session rows + deep link only |
| OAuth connect · mint · refresh · revoke · swap | 06 | `Disconnect` only — never a second token path |
| User directory · invites · roles | 17 (O-20) | role/name read-only from the identity read |
| Platform API keys + judge pin | 18 (O-22 shared step-up rule) | personal keys only |
| Integration / sensor keys | 12 (O-22 shared step-up rule) | never rendered here |
| Audit access matrix | 09-03 (O-31) | `Access audit` deep link |
| Receipts ledger (the book itself) | 15 (O-13) | this screen writes receipts, never renders a second ledger |
| Impersonated-self session mechanics | 13 (O-35) | deep link from the session row |

## §7 Traceability completeness

Programmatic count of the annex's screen-requirement IDs —
`grep -oE 'VOY-UIUX-F-16-[0-9]+' docs/design/screens/16-profile-account.md | sort -u | wc -l` → **7**.
**All 7 covered (VOY-UIUX-F-16-01 … VOY-UIUX-F-16-07; zero uncovered)** — rows RFP-S16-001…007 map
1:1 in order. The annex's remaining `VOY-*` tokens are cross-references (`VOY-UIUX-D-01`/`D-02`
laws · `VOY-DESIGN-10` parent doc · the `VOY-UIUX-F-16-` scheme header), not screen requirement IDs.
AC bindings: the annex AC table binds AC-16-001…010 and every one is carried (001→row 001 ·
002/003→rows 002+004 · 004/009→row 006 · 005/006→row 003 · 007→rows 003+004 · 008→row 005 ·
010→row 007). Flags for the REPORT (never chapter rows): the step-up policy is `[inferred]` (pinned
at implementation); `voyant.profile.draft` is `[unverified]`; the "no `role = System` in the personal
identity picker" law (annex §7) has no dedicated AC; display-once key semantics depend on an
unverified rotation route shape.
