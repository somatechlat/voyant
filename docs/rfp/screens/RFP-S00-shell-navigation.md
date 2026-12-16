# RFP-S00 — Global Shell & Navigation (agent rail · command palette · receipts strip)

**Chapter ID:** RFP-S00 · **Bound spec (normative annex):** `docs/design/screens/00-shell-navigation.md`
**Bound mockup:** `docs/design/mockups/00-shell-navigation.html` (visual contract, Spanish UI)
**Pillar:** Pillar 10 — Non-functional + audit series (RFP-SCOPE §1: fail-closed everywhere, audit-series gate sweeps, WCAG 2.2 AA) · also touches Pillar 1 (receipts spine, REJECT-SELF) and Pillar 9 (MCP/CLI parity, es/en i18n).
**PKG/M milestone:** PKG-F · **M0** per RFP-00 §5 (shell + design system + receipts spine boot).
**Status:** `draft · pending user approval gate` — NO CODE before user approval (RFP-00 §1 law 8).
**Compliance:** ISO/IEC/IEEE 29148:2018 (shall-style, verifiable, traceable) · RFP-00 §2 conventions.

---

## §1 Scope binding (single-owner per adjudication)

This chapter owns, per `docs/design/research/2026-12-16-overlap-adjudication.md`:

- **The shell frame itself** (single navigation model over the 26 live routes, keyboard map,
  command palette, agent-rail chrome, receipts strip E, theme/locale chrome) — this is the one
  navigation state machine of the product; every screen binds to it, none redefines it.
- **O-44 — fail-closed degraded banner = ONE shell component.** The banner rendering lives here
  (Region F); screens supply copy strings only, never their own rendering (annex §5 `degraded` row).
- **O-01 launcher role only:** `⌘⇧F` / palette `Freeze all agents` launch **01's ONE freeze command
  id** (O-01). This chapter holds **no freeze state machine** — the typed confirmation
  `FREEZE <tenant-id>` is rendered here, the semantics/receipts/transaction live in `01`.
- **O-11 in-context view:** the agent rail's approval fast-path renders the **same `14` item id** as
  the inbox of record — one queue, two viewports, never a second decision surface.

What this screen does NOT own (deep links, §6): freeze semantics + the missing global-freeze
transaction (01, gap G4) · session replay/forensics (01, O-05) · approvals queue + decision verbs
(14, O-11/O-12) · receipts ledger + undo authority (15, O-13/O-15/G-15) · tool-trace rows (24, O-06) ·
spend truth (24 agent/LLM, 20 compute, O-07/O-08) · credentials (02 bind · 28 app · 09 §6 policy,
O-34 — the shell renders NO credential surface) · feature flags & LLM config (18, O-18/O-19) ·
canonical role taxonomy (17, O-20).

## §2 Functional requirements

| RFP ID | Obligation (shall) | VOY-* | AC-* | Mockup element | Competitive evidence |
|---|---|---|---|---|---|
| RFP-S00-001 | All 26 live routes in `dashboard/src/main.ts` shall be reachable from the shell nav or the command palette, and each shall render under its deep-link URL on cold load | VOY-UIUX-F-00-01 | AC-00-001 | `00 · sidebar A/B · Operations group (⌘1…⌘5)` + `00 · palette ⌘K · Navigate group` | `CR1 §00` Databricks workspace rail + ⌘P search across surfaces (`SIMPLIFY`, annex §10); `10-FLOWS §10` cross-cutting interaction contracts (deep links) |
| RFP-S00-002 | A JWT ↔ `X-Tenant-ID` mismatch shall render the hard-denial state with reason and request id — never an empty table and never substituted data | VOY-UIUX-F-00-02 | AC-00-002 | `00 · F · governance strip · tenant switcher "tenant: <name> ▾"` | `09 §1` denial-card law (annex §5 `denied` row); `V1 palantir-foundry-core §Permissions & governance` (granular policies; marking-class match) |
| RFP-S00-003 | A policy-store outage shall render the ONE shell fail-closed banner component (O-44) and disable every write affordance, while reads carry an `unverified` marking | VOY-UIUX-F-00-03 | AC-00-003 | `00 · F · degraded banner ("Governance unavailable — actions are DENIED and audited.")` | fail-closed law (RFP-00 §1 law 5); annex §10 `CLONE+AGENTIC` row — Palantir documents admin surfaces, not the outage posture |
| RFP-S00-004 | `⌘K` shall open the palette (Navigate · Objects · Commands) and `Freeze all agents` shall exist there as a launcher of `01`'s ONE freeze command id, always reaching the typed confirmation `FREEZE <tenant-id>` — never a single-stroke destructive action | VOY-UIUX-F-00-04 | AC-00-004 | `00 · palette ⌘K · Commands group · [Freeze all agents]` + `00 · ⌘⇧F chord` | `08 §8` must-clone **#12** typed tool picker + confirm-before-write (annex §10); `CR1 §0b` "Palette + typed-confirm freeze unseen at either vendor" |
| RFP-S00-005 | Every shell chord of the active keymap (`?`, `Escape`, `⌘1…⌘5`, the spec-only `⌘K`/`⌘⇧A`/`⌘⇧P` and `g`-sequences) shall behave exactly as `dashboard/src/lib/keyboard.ts`, and the `?` overlay shall list exactly one active map — never both maps at once | VOY-UIUX-F-00-05 | AC-00-005, AC-00-009 | `00 · Keyboard tab` + `00 · ? overlay` | `CR1 §00` keyboard-first shell class (Linear/Carbon-class, `benchmark §2.2` "Collapsible console shell" `covered (live)`, annex §10) |
| RFP-S00-006 | The agent rail's tool list shall equal `GET /mcp-gateway/tools/list` exactly — no more, no fewer — with unpermitted tools invisible (fail-closed), `AC-09-004` parity | VOY-UIUX-F-00-06 | AC-00-006 | `00 · D · agent rail · tool set` | `benchmark §2.1a` Unity-Gateway tool-catalog class `partial` (shared with 24); `V4 databricks-ai-stack` (tool spans/guardrail verdicts) |
| RFP-S00-007 | Every shell action in the annex §13 telemetry list (nav, palette command, rail message, tenant switch) shall appear in `/admin/audit` within 1 request with actor, tenant and route | VOY-UIUX-F-00-07 | AC-00-007 | `00 · all chrome actions` | `08 §8` must-clone **#18** Audit Explorer self-logged searches (annex §10 `CLONE` row — "even looking around is an audited act") |
| RFP-S00-008 | Dark and light themes shall use only named tokens from `docs/design/tokens/voyant-tokens.json`, with zero raw hex in `dashboard/src` (verification gate `scripts/verification/check_design_tokens.py`) | VOY-UIUX-F-00-08 | AC-00-008 | `00 · Theme & language · Dark theme / Light theme` | `benchmark §2.2` peer shell class; RFP-NF-006 design-system law (annex §3 token bindings) |
| RFP-S00-009 | The shell shall pass a keyboard-only walkthrough (nav → canvas → rail → freeze path) with visible focus at every stop and a focus ring ≥ 2 px at 3:1 contrast | VOY-UIUX-F-00-09 | AC-00-009 | `00 · Frame · Keyboard tab · focus ring` | RFP-NF-006 · `02-UIUX-SPEC` (WCAG 2.2 AA; annex §12) |
| RFP-S00-010 | The ES-EC locale shall render without overflow at `layout.card-min-width`, with IDs truncated middle plus copy button and the full value in `title` | VOY-UIUX-F-00-10 | AC-00-010 | `00 · Locale · SR-01 · ES-EC / EN / Kichwa` | Pillar 9 es/en i18n (Spanish canonical) · `08 §7` locale-class parity (annex §5 `long-text / i18n` row) |
| RFP-S00-011 | The offline state shall show the last-sync timestamp and queue writes as "pending review" — zero silent retries and zero optimistic rows | VOY-UIUX-F-00-11 | AC-00-011 | `00 · F · offline banner` | honest-status semantics (register §1.1 — vendors render optimistic defaults, `CR3`/`CR5`); N-02 (O-45 cite, never restate) |
| RFP-S00-012 | The agent lane shall never render `Freeze`-class or `write:settings`-class affordances as its own actions; agent-authored actions are visibly marked and approval-routed | VOY-UIUX-F-00-12 | AC-00-012 | `00 · D · agent-authored action marks` + palette in agent context | register §1.1 REJECT-SELF ("no vendor hides the affordance or denies self-approval anywhere"); `AC-AG-003` parity |

Pairing basis (§7 discloses): the annex declares `requirements VOY-UIUX-F-00-01…-12` paired with the
`AC-00-001…-12` acceptance register; rows follow that 1:1 scheme pairing except where the annex's
own keyboard map binds a requirement to a chord obligation (folded into RFP-S00-004/005 per
AC-00-004/005 — see the §7 doc-truth flag).

## §3 HITL gates (release gates — solo humano)

| Gate (G-row) | Human-only verb | REJECT-SELF site (hidden affordance + service DENY + denial receipt) | Queue `request_type` (14) | Typed-confirm phrase | Binding |
|---|---|---|---|---|---|
| Global Freeze launcher (G-01 · G-16) | `Freeze all agents` (palette / `⌘⇧F`) — launcher of `01`'s ONE freeze command id; authority = tenant admin (canonical role set, O-20) | agent lane may only REQUEST a freeze; the agent never freezes or lifts itself (AC-00-012; T-05-class guard) | `—` (direct admin command of O-01; agent proposals route as `action_execution` items) | `FREEZE <tenant-id>` | VOY-UIUX-F-00-04/-06 · AC-00-004/012 |
| Rail approval fast-path (G-05 · T-05) | `Approve` / `Reject` / `Amend` / `Request changes` — in-context view of the SAME `14` item id (O-11); `Amend` = composite reject-with-reason + re-request (two receipts) | `Approve` hidden for the requesting agent principal and refused service-side; the API-side requester≠approver compare is a REQUIRED implementation item (`apps/approvals/services.py:109-166`) — never claimed as "enforced" | item's own class (`action_execution` · `policy_change` · `data_export` · `model_deployment`) | `—` (decision verbs; Amend carries the typed reason) | VOY-UIUX-F-00-12 · AC-00-006/012 |
| Undo handle (G-15) | `Undo` handle on strip E — decision is human per 15's matrix (AC-15-007) | agents never revert; undo emits 15's inverse receipt, never a silent revert | `—` (inverse receipt via 15, not a queue item) | `—` | AC-00-007 · receipts law RFP-NF-002 |
| Multi-approver display (G-04) | `—` (display law, not a verb) | no "awaiting co-approval" chip anywhere in rail or strip; one `pending` chip + deep link `14` | `—` | `—` | O-43 · `14` gap b |

Cross-cutting gates that touch this screen: **G-04** — `required_approvers_count` = 1 is enforced;
no co-approval display may appear. **G-15** — every undo on this screen is a new inverse receipt.
**T-05** — no surface may claim "enforced API-side" as current fact for the requester≠approver
guard. **T-06** — any decision item whose class is not in the live enum renders `action_execution`
plus a visible `tipo pendiente` honesty chip until the enum extension ships (§5 of the adjudication).

## §4 Dual-drive + honesty obligations

**Both lanes (VOY-UIUX-D-01):** the agent lane (rail on every route) plans intent via
`POST /v1/intent/intent/query`, invokes read tools under grants, proposes governed writes
(approval-routed `execute:tool:<name>`) and marks its own actions; the human lane authors the same
artifacts through palette, sidebar and rail HITL buttons. One receipt shape both lanes (actor, lane,
before/after, policy verdicts, undo handle) in ledger 15. REJECT-SELF is enforced twice on every
release gate; unpermitted tools are invisible; DENY is terminal per call. **VOY-UIUX-D-02:** zero
model-brand strings — the rail renders its model as governed configuration only ("LLM
(configurable, System Settings)").

**Gap markers that MUST render on this screen:**

- The palette, locale/theme toggles and receipts strip E are `spec-only` in the shipped shell
  (`[inferred]` wiring, not shipped UI) — the honesty note of the `benchmark §2.2` row stays
  rendered until the Vue shell lands (annex §10 benchmark note).
- `spec-only · gap` on SQL-queryable system tables: strip E is write-only truth; the audit/billing/
  lineage system tables stay `spec-only · gap` (`benchmark §2.1` "System tables (audit · billing ·
  lineage)" → `partial`).
- The intent route doubled segment (`/v1/intent/intent/query` served vs `/intent/query` cited) is a
  live API gap (annex §9 path note) — rendered as-is, never papered over with an invented path.
- Tenant mismatch always renders the hard-denial card; policy-store outage always renders the ONE
  banner (O-44) with reads marked `unverified`; offline writes queue as "pending review" (AC-00-011).
- `spec-only` on the forward curated IA (four groups, 15 items) until the M-2 rebind; the `?` overlay
  lists whichever keymap is active — never both (keymap reconciliation, annex §6).

## §5 Screen-specific non-functional rows

| RFP ID | Non-functional row | VOY-* / anchor | Evidence / binding |
|---|---|---|---|
| RFP-S00-N01 | Tenant binding on every route (`X-Tenant-ID` ↔ JWT; mismatch → 403 `tenant-binding` card with reason + request id, never a leak, never an empty list) | VOY-UIUX-F-00-02 · AC-00-002 | RFP-NF-008 · `09 §1` |
| RFP-S00-N02 | Policy-store outage renders the ONE fail-closed banner and denies every write (deny-overrides; reads `unverified`) | VOY-UIUX-F-00-03 · AC-00-003 | RFP-NF-001 · `apps/core/lib/duckdb_governance.py` (annex §5) |
| RFP-S00-N03 | Zero raw hex in `dashboard/src`; named tokens only (gate script in CI) | VOY-UIUX-F-00-08 · AC-00-008 | RFP-NF-006 · `voyant-tokens.json` |
| RFP-S00-N04 | Keyboard-only operability + visible focus at every stop; hover affordances always have focus + keyboard equivalents; drag is never the only path | VOY-UIUX-F-00-05/-09 · AC-00-005/009 | RFP-NF-006 · WCAG 2.1.1/2.4.11/1.4.11 (annex §12) |
| RFP-S00-N05 | Every shell action audited within 1 request (actor + tenant + route) — even "looking around" is accountable | VOY-UIUX-F-00-07 · AC-00-007 | RFP-NF-002 receipts law · `08 §8` #18 |
| RFP-S00-N06 | ES-EC locale: no overflow at `layout.card-min-width`; IDs truncate middle with copy + full value in `title`/`aria-label` (WCAG 1.4.10, 3.1.2) | VOY-UIUX-F-00-10 · AC-00-010 | RFP-NF-006 · Pillar 9 |
| RFP-S00-N07 | Offline = read-only banner + queued writes "pending review"; zero silent retries | VOY-UIUX-F-00-11 · AC-00-011 | honest-status semantics (register §1.1) |
| RFP-S00-N08 | Every console action has a CLI verb and an agent (MCP) verb — the shell exposes no action that exists in one lane only | VOY-UIUX-D-01 · AC-00-006 | RFP-NF-009 parity law (Pillar 9) |

## §6 Out of scope / owned elsewhere (deep links, never a second state machine)

| Capability | Owner | This chapter shows |
|---|---|---|
| Global Freeze / Lift semantics + transaction (O-01, G-01/G-16) | **01** | palette/`⌘⇧F` launcher + the typed confirmation UI only; receipts `frozen-before`/`frozen-after` come from `01` |
| Session replay / forensics (O-05) | **01** | rail deep link "Open in Mission Control" |
| Approvals queue + decision verbs (O-11/O-12) | **14** | rail fast-path = in-context view of the SAME item id |
| Receipts ledger + undo authority (O-13/O-15, G-15) | **15** | strip E renders the last receipt + undo handle emitting 15's contract |
| Tool-call / policy trace rows (O-06) | **24** | the shared read-only trace component is embedded, specified once in 24 |
| Spend truth (O-07/O-08) | **24** (agent/LLM) · **20** (compute) | KPI tiles read those sources or render `unavailable` (N-02) |
| Credential surfaces (O-34) | **02** bind · **28** app · **09 §6** policy | none — no credential surface exists in the shell |
| Feature flags · LLM provider config (O-18/O-19) | **18** | rail never exposes `write:settings`-class tools |
| Canonical role taxonomy (O-20) | **17** | permission matrix references the canonical five + `role = System` |

## §7 Traceability completeness

Programmatic count of the annex `docs/design/screens/00-shell-navigation.md`: **12
requirement-register VOY-\* IDs** (`ID scheme: requirements VOY-UIUX-F-00-01…-12`, paired 1:1 with
the `AC-00-001…-12` acceptance register — the annex's declared scheme) and **12 AC IDs**. The annex
also cites the shared platform IDs VOY-UIUX-D-01/D-02 (bound in §4 here and in RFP-00 §1), the
user-story anchor VOY-UIUX-U-05 (nav-IA row) and doc refs VOY-DESIGN-08/09/10 (evidence column) —
shared/doc IDs, not register requirements, not counted.

**All 12 VOY-\* IDs of the annex are covered (12 functional rows + 4 gate rows; zero uncovered).**
Every row binds a VOY-\* and its AC-\*; §2 rows RFP-S00-001…012 cover the full register with one
testable shall per row.

**Doc-truth flag — RESOLVED 2026-12-16 (lead ruling):** annex §6 "Spec-only extensions" originally
bound VOY-UIUX-F-00-06/-07/-08 to the `⌘⇧F` (freeze) / `⌘⇧P` (pause streams) / `g`-sequence chords,
colliding with the declared ID-scheme pairing (those slots carry AC-00-006/-007/-008 = tool-list
parity · audit self-logging · token hygiene). The AC table is the only complete 12↔12 testable
register, so the annex keyboard-map ID cells were re-pointed: `⌘K` + `⌘⇧F` → `F-00-04`/`AC-00-004`
(palette + freeze launcher → typed `FREEZE`) and `⌘⇧A`/`⌘⇧P`/`g`-sequences → `F-00-05`/`AC-00-005`
(keymap behavior). No ID was renumbered and no obligation was lost — the chord obligations remain
tested by AC-00-004/005 and folded into RFP-S00-004/005; the annex now records the binding rule
under the keyboard map.
