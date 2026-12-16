# RFP-S01 — Mission Control (Live Fleet · Freeze/Kill · Session Replay & Forensics)

**Chapter ID:** RFP-S01 · **Bound spec (normative annex):** `docs/design/screens/01-mission-control.md`
**Bound mockup:** `docs/design/mockups/01-mission-control.html` (visual contract, Spanish UI)
**Pillar:** Pillar 2 — Agent platform (RFP-SCOPE §1: agent sessions, leases, confirm-before-write, durable suspension class).
**PKG/M milestone:** PKG-A · **M3** per RFP-00 §5 (mission-control surfaces over the live fleet spine).
**Status:** `draft · pending user approval gate` — NO CODE before user approval (RFP-00 §1 law 8).
**Compliance:** ISO/IEC/IEEE 29148:2018 (shall-style, verifiable, traceable) · RFP-00 §2 conventions.

---

## §1 Scope binding (single-owner per adjudication)

This chapter owns, per `docs/design/research/2026-12-16-overlap-adjudication.md`:

- **O-01 — Global Freeze / Lift freeze = ONE command id owned here.** `00` renders only the
  launcher (`⌘⇧F`, palette `Freeze all agents`) and the typed confirmation UI; the semantics
  (tenant-wide freeze, `frozen-before`/`frozen-after` receipt marking, lift-with-reason) and the
  freeze transaction live in this chapter. There is exactly one freeze state machine in the product.
- **O-05 — session replay / forensics = this screen.** The replay timeline, exact context window,
  policy trace and snapshot/evidence-pack flow are specified here and nowhere else (24 embeds the
  read-only trace rows only).
- **Fleet truth:** one card per agent×session (state pill, tokens/s, P50/P95/P99, error rate,
  permission state, actor of last intervention) + the durable/parked `awaiting signal` state
  (Palantir-class durable suspension, AC-01-017).
- **Spend-honesty display law (O-07/O-08 deep link):** every spend/KPI tile reads `24` (agent/LLM)
  or `20` (compute) or renders `unavailable` — this screen composes no spend truth of its own
  (VOY-UIUX-F-01-17, N-02).

What this screen does NOT own (deep links, §6): the palette/shell frame (00) · approvals queue +
decision verbs (14, O-11/O-12) · receipts ledger + undo authority (15, O-13/O-15/G-15) · tool-trace
rows (24, O-06) · spend computation (24/20) · credentials (02 bind · 28 app · 09 §6 policy, O-34) ·
feature flags & LLM config (18, O-18/O-19) · canonical role taxonomy (17, O-20) · audit storage (09).

## §2 Functional requirements

| RFP ID | Obligation (shall) | VOY-* | AC-* | Mockup element | Competitive evidence |
|---|---|---|---|---|---|
| RFP-S01-001 | The fleet feed shall render one card per agent×session from `WS /ws/agents` + `GET /ml/agents`, with metrics matching `GET /ml/deployments/{id}/metrics` within one refresh interval | VOY-UIUX-F-01-01 | AC-01-001 | `01 · Live fleet` + `01 · Mission feed · cards (agent × session)` | `CR1 §01` fleet-card class (Databricks/Palantir monitoring sprawl → one feed); `VOY-DESIGN-08` §7 Health/observability (annex §10 `SIMPLIFY` row) |
| RFP-S01-002 | `⏸ Freeze all agents` shall require the typed confirmation `FREEZE <tenant-id>`; after success no agent in the tenant executes tool calls and every in-flight write's receipt is marked `frozen-before`/`frozen-after` | VOY-UIUX-F-01-02 | AC-01-002 | `01 · A · Mission header · ⏸ Freeze all agents` → typed confirm dialog | `CR1 §01` "typed-confirm freeze unseen at either vendor" (`CR1 §0b` verdict); `VOY-DESIGN-08` §7 Danger zone (annex §10 `CLONE+AGENTIC` — no vendor has tenant-wide freeze) |
| RFP-S01-003 | Global Freeze shall execute server-side as ONE transaction; a client-side fan-out is never acceptable evidence for acceptance (gap G4 must be closed before P0 exit) | VOY-UIUX-F-01-03 | AC-01-003 | `01 · A · freeze status banner slot` | fail-closed law (RFP-00 §1 law 5); honesty register §1.1 ("never render optimistic defaults", `CR3`/`CR5`) |
| RFP-S01-004 | Per-agent freeze shall map to `POST /capsules/{capsule_id}/suspend` and back; `▶ Lift freeze` shall require a human identity + reason and appear in `GET /admin/audit` within 1 request | VOY-UIUX-F-01-04 | AC-01-004 | `01 · C · ⏸ Freeze agent` + `01 · A · ▶ Lift freeze` | `VOY-DESIGN-08` §5 Agent Manager suspend/archive class (annex §10 `CLONE+AGENTIC`); `08 §8` must-clone **#18** audit self-logging |
| RFP-S01-005 | Replay shall walk steps strictly in recorded order and never re-execute a tool; the scrubber (`◀ ▶ ⏸`) shall be fully keyboard-operable | VOY-UIUX-F-01-05 | AC-01-005 | `01 · Session replay · explorer-01 · REPLAY TIMELINE (scrubber)` | `VOY-DESIGN-08` §5 Agent Stack session debugging — `08 §8` must-clone **#14** (annex §10 `CLONE+AGENTIC`); our replay adds the exact context window + AEGIS policy decision per step |
| RFP-S01-006 | The context panel shall show the exact context window captured at that step (system/charter/user/tool_result) with server-side secret redaction before render — the raw secret is never sent to the client (gap G1 closes this AC) | VOY-UIUX-F-01-06 | AC-01-006 | `01 · C · EXACT CONTEXT WINDOW (as the model saw it)` + `[Redact secrets]` | contract §8 secret law (annex §4); `CR1 §01` — Palantir shows reasoning/logs, not a governance-traced context window (annex §10 "Why we differ") |
| RFP-S01-007 | `⌗ Snapshot session` shall produce an immutable snapshot id; archive/delete of the agent cannot delete it (re-fetch returns 200) | VOY-UIUX-F-01-07 | AC-01-007 | `01 · C · ⌗ Snapshot session` | `VOY-DESIGN-09` §8 evidence retention (receipts retained forever, `09 §4`); audit→undo forensic chain (Pillar 1) |
| RFP-S01-008 | `⌗ Export evidence pack` shall compose audit slice + lineage subgraph + receipts + snapshots + a hash manifest, all rows tenant-bound (gap G2: no evidence-pack endpoint today) | VOY-UIUX-F-01-08 | AC-01-008 | `01 · A/C · ⌗ Export evidence pack` + evidence form (`date range`, `sessions`, `include audit/lineage/receipts`) | `VOY-DESIGN-08` §7 Audit Explorer export — `08 §8` must-clone **#18** (annex §10 `CLONE+AGENTIC`: a signed *case file*, not a CSV of logs) |
| RFP-S01-009 | `▣ Kill session` shall show a cascade preview (pending receipts/queued writes) and require the typed confirmation `KILL <session-id>` | VOY-UIUX-F-01-09 | AC-01-009 | `01 · C · ▣ Kill session` → cascade preview + typed confirm | `08 §8` must-clone **#12** typed tool picker + confirm-before-write class (annex §10); register §3 must-match confirm-before-write rows |
| RFP-S01-010 | Denied (403/401) states shall hide — not disable — unauthorized destructive affordances and render reason + request id per `09 §1` | VOY-UIUX-F-01-10 | AC-01-010 | `01 · denied state · hard card in C` | `09 §1` denial-card law; honesty register §1.1 REJECT-SELF ("no vendor hides the affordance") |
| RFP-S01-011 | A policy-store outage shall render the degraded banner, disable all controls and keep replay read-only (fail-closed, `apps/core/lib/duckdb_governance.py`) | VOY-UIUX-F-01-11 | AC-01-011 | `01 · A · degraded banner` ("Governance unavailable — every action is DENIED and audited.") | fail-closed law (RFP-00 §1 law 5); annex §5 `degraded` row (ONE shell banner, O-44, rendered by `00`) |
| RFP-S01-012 | An agent shall never freeze, lift-freeze, snapshot, kill or export for itself — service-side DENY with denial receipt, and no such affordance in agent context (`AC-AG-003` parity) | VOY-UIUX-F-01-12 | AC-01-012 | `01 · C · controls in agent context = absent` | register §1.1 REJECT-SELF (hidden affordance + DENY + denial receipt); `AC-AG-003` (Pillar 1); `T-05` honesty — never claim "enforced" beyond verified code |
| RFP-S01-013 | Partial metric streams shall render `partial` badges and be excluded from tenant totals unless the badge is shown | VOY-UIUX-F-01-13 | AC-01-013 | `01 · B · fleet cards · partial badge` | honest-status semantics (register §1.1 — never a fabricated total); N-02 cite-law |
| RFP-S01-014 | Every one-click control in Regions A/C shall be reachable and confirmable with keyboard only (freeze, lift, snapshot, kill, export, replay transport) | VOY-UIUX-F-01-14 | AC-01-014 | `01 · A/C · all controls` + `01 · [◀][▶][⏸]` | RFP-NF-006 · WCAG 2.1.1/2.2.1 (annex §12: scrubber `←`/`→`/`Space`, batched live announcements) |
| RFP-S01-015 | Every action in the annex §13 telemetry list (`voyant.mc.freeze_global` … `voyant.mc.replay_step`) shall appear in `GET /admin/audit` with actor, tenant and target id | VOY-UIUX-F-01-15 | AC-01-015 | `01 · all chrome + per-session actions` | `08 §8` must-clone **#18** Audit Explorer self-logging; RFP-NF-002 receipts law |
| RFP-S01-016 | Every spend/KPI tile shall read its value from `24` (agent/LLM spend, O-07) or `20` (compute spend, O-08) — or render `unavailable`; Mission Control never composes or estimates spend itself | VOY-UIUX-F-01-17 | AC-01-016 | `01 · A · fleet summary line (…, spend)` + KPI tiles | N-02 cite-law (O-07/O-08 deep-link); honest-status semantics (register §1.1 — no fabricated cost series) |
| RFP-S01-017 | Durable/parked agent runs shall render the `awaiting signal` state in the fleet feed and its filters — a suspended agent displays as parked awaiting a signal, never silently queued or hidden | VOY-UIUX-F-01-18 | AC-01-017 | `01 · B · state pill` + `FILTERS [● run ◐ wait ⏸ frozen]` | Palantir-class durable suspension (annex §3 B-row adoption); `CR1 §01` fleet-state honesty verdict |

Pairing basis (§7 discloses): the annex declares `requirements VOY-UIUX-F-01-01…-18` paired with the
`AC-01-001…-17` acceptance register. Rows follow the declared-scheme parallel pairing
(VOY-UIUX-F-01-01…-15 ↔ AC-01-001…-015) where the annex body is silent, and the two body-instantiated pairs
verbatim: VOY-UIUX-F-01-17 ↔ AC-01-016 (annex line 35, spend honesty) and VOY-UIUX-F-01-18 ↔
AC-01-017 (annex line 84, `awaiting signal`). The resulting one-slot offset is resolved by the
2026-12-16 lead ruling (§7): slot VOY-UIUX-F-01-16 is **retired** — no AC was invented for it and no
ID was renumbered.

## §3 HITL gates (release gates — solo humano)

| Gate (G-row) | Human-only verb | REJECT-SELF site (hidden affordance + service DENY + denial receipt) | Queue `request_type` (14) | Typed-confirm phrase | Binding |
|---|---|---|---|---|---|
| Global Freeze / Lift freeze (G-01 · G-16) | `⏸ Freeze all agents` (typed `FREEZE <tenant-id>`) · `▶ Lift freeze` (human identity + reason) — authority = tenant admin (canonical role set, O-20) | agents may only REQUEST freeze/lift as `14` items; the agent never freezes or lifts itself (AC-01-012, `AC-AG-003`) | `—` (direct admin command of O-01; agent requests route as `action_execution`, `tipo pendiente` chip until the enum extension ships — adjudication §5) | `FREEZE <tenant-id>` | VOY-UIUX-F-01-02/-03/-04 · AC-01-002/003/004 |
| Kill session | `▣ Kill session` with cascade preview (pending receipts, queued writes) | agent never kills its own session; DENY + denial receipt (AC-01-012) | `—` (direct admin command) | `KILL <session-id>` | VOY-UIUX-F-01-09 · AC-01-009 |
| Snapshot + evidence pack | `⌗ Snapshot session` · `⌗ Export evidence pack` — human-only composition of an immutable, signed, tenant-bound case file | agent-context export calls DENY; agent cannot export for itself (AC-01-012) | `data_export` (live enum type; precedent G-09 — export packages containing data route as `data_export`-class items) | `—` (the export form + explicit press; snapshot = one receipted command) | VOY-UIUX-F-01-07/-08 · AC-01-007/008 |
| Session replay forensics (O-05) | `Undo` handle on the receipt row = human decision per 15's matrix (AC-15-007) | agents never revert; replay never re-executes a tool (AC-01-005) and undo emits 15's inverse receipt, never a silent revert | `—` (inverse receipt via 15) | `—` | VOY-UIUX-F-01-05 · AC-01-005 · G-15 |
| REJECT-SELF guard sweep (T-05) | `—` (guard, not a verb) | every destructive control of Regions A/C: hidden affordance in agent context + service DENY + denial receipt; the API-side requester≠approver compare in `apps/approvals/services.py:109-166` is a REQUIRED implementation item (T-05) — never claimed as "enforced" | `—` | `—` | VOY-UIUX-F-01-12 · AC-01-012 · `AC-AG-003` |

Cross-cutting gates that touch this screen: **G-04** — `required_approvers_count` = 1 is enforced;
no "awaiting co-approval" chip may appear on any freeze/kill/export path. **G-15** — every undo on
this screen is a new inverse receipt (15). **G-03** — the `Amend` composite (reject-with-reason +
re-request) has no route today (gap G3): when this screen deep-links an amendment it renders the
composite flow marked `spec-only · gap`, never a second decision surface.

## §4 Dual-drive + honesty obligations

**Both lanes (VOY-UIUX-D-01):** the agent lane (rail on every route) plans intent via
`POST /v1/intent/intent/query`, runs under grants, and REQUESTS freeze/lift/kill/export as `14`
items; the human lane authors the same artifacts through Region A/C buttons. One receipt shape both
lanes (actor, lane, before/after, policy verdicts, undo handle) in ledger 15. REJECT-SELF is
enforced twice on every release gate (hidden affordance + service DENY + denial receipt); unpermitted
tools are invisible; DENY is terminal per call. **VOY-UIUX-D-02:** zero model-brand strings — fleet
cards render model identity as governed configuration only ("LLM (configurable, System Settings)").

**Gap markers that MUST render on this screen:**

- **G1 — no session persistence / snapshot API.** Replay, exact context window and `⌗ Snapshot
  session` render `spec-only · gap` until a session store with snapshot API exists (AC-01-006 is not
  satisfiable before G1 closes). Never render fake replay steps (loading state shows "Loading
  session…", never invented steps).
- **G2 — no evidence-pack endpoint.** `⌗ Export evidence pack` renders `spec-only · gap`; the form
  composes only live parts (`/admin/audit` slice, `/lineage` subgraph, receipts) and never claims an
  archive that cannot be produced.
- **G3 — no amend route.** `Amend` = composite reject-with-reason + re-request renders
  `spec-only · gap` (two receipts designed; `PUT /approvals/{id}/amend` unshipped).
- **G4 — no global-freeze transaction endpoint.** AC-01-003 states the law: ONE server-side
  transaction (G4 must close before P0 exit); a client-side fan-out is not acceptable evidence. The
  freeze banner honesty string stays rendered until the transaction exists.
- Spend honesty (N-02): unprovable spend renders `—`/`unavailable`, never a fabricated cost series
  (VOY-UIUX-F-01-17). `partial` badges always visible where totals exclude a stream (AC-01-013).
  `awaiting signal` is an honest state, not an omission (AC-01-017).

## §5 Screen-specific non-functional rows

| RFP ID | Non-functional row | VOY-* / anchor | Evidence / binding |
|---|---|---|---|
| RFP-S01-N01 | Tenant binding on every fleet/replay/export read (`X-Tenant-ID` ↔ JWT; mismatch → 403 `tenant-binding` card, never an empty list); evidence-pack rows all share the session's tenant | VOY-UIUX-F-01-10 · AC-01-010/008 | RFP-NF-008 · `09 §1` |
| RFP-S01-N02 | Fail-closed on policy-store outage: banner + controls disabled + replay read-only; data plane per `apps/core/lib/duckdb_governance.py` | VOY-UIUX-F-01-11 · AC-01-011 | RFP-NF-001 |
| RFP-S01-N03 | Server-side secret redaction before render; raw secrets never reach the client, audit payloads or telemetry | VOY-UIUX-F-01-06 · AC-01-006 | contract §8 · RFP-NF-003 |
| RFP-S01-N04 | Keyboard-only operability of every control + scrubber; live feed batched to ≤ 1 `aria-live="polite"` announcement per 5 s; pause control stops auto-updating (WCAG 4.1.3) | VOY-UIUX-F-01-05/-14 · AC-01-005/014 | RFP-NF-006 · annex §12 |
| RFP-S01-N05 | Every action audited within 1 request (actor, tenant, target id) — including freeze, lift, kill, snapshot, export, replay step | VOY-UIUX-F-01-15 · AC-01-015 | RFP-NF-002 · `08 §8` #18 |
| RFP-S01-N06 | Spend/KPI honesty: read `24`/`20` or render `unavailable`; `partial` streams badge-gated out of totals; no composed estimates | VOY-UIUX-F-01-17/-13 · AC-01-016/013 | N-02 · O-07/O-08 |
| RFP-S01-N07 | Snapshot immutability: snapshot ids survive agent archive/delete (re-fetch 200) and evidence-pack manifests carry hashes | VOY-UIUX-F-01-07/-08 · AC-01-007/008 | `09 §4` retention law |
| RFP-S01-N08 | Every console action has a CLI verb and an agent (MCP) verb — freeze/lift/kill/snapshot/export exist in both lanes with the same receipts | VOY-UIUX-D-01 · AC-01-012 | RFP-NF-009 parity law (Pillar 9) |

## §6 Out of scope / owned elsewhere (deep links, never a second state machine)

| Capability | Owner | This chapter shows |
|---|---|---|
| Shell frame, palette launcher `⌘⇧F`, degraded banner rendering (O-44) | **00** | fleet/replay surfaces under the ONE shell; banner copy strings only |
| Approvals queue + decision verbs incl. Amend composite (O-11/O-12, G-05) | **14** | `14` items for agent-requested freeze/lift/export; deep link only |
| Receipts ledger + undo authority (O-13/O-15, G-15) | **15** | receipt row `rcp_…` + `[Undo]` handle emitting 15's inverse-receipt contract |
| Tool-call / policy trace rows (O-06) | **24** | the shared read-only trace component embedded in Region C, specified once in 24 |
| Spend truth computation (O-07/O-08) | **24** (agent/LLM) · **20** (compute) | KPI tiles read those sources or render `unavailable` (N-02) |
| Credential surfaces (O-34) | **02** bind · **28** app · **09 §6** policy | none — no credential surface exists on this screen |
| Feature flags · LLM provider config (O-18/O-19) | **18** | fleet cards reference governed config, never raw model brands |
| Canonical role taxonomy (O-20) | **17** | freeze/lift authority = tenant admin from the canonical five |
| Audit storage + permission-filtered views | **09** | `/admin/audit` writes + denial cards, read model in 09 |

## §7 Traceability completeness

Programmatic count of the annex `docs/design/screens/01-mission-control.md`: **18 declared
requirement VOY-\\* IDs** (`ID scheme: requirements VOY-UIUX-F-01-01…-18`, line 6) and **17 AC IDs**
(`AC-01-001…-17`). The annex body instantiates VOY-UIUX-F-01-17 (line 35, spend honesty) and
VOY-UIUX-F-01-18 (line 84, `awaiting signal`) with explicit AC pairs; the remaining slots
VOY-UIUX-F-01-01…-15 are scheme-declared and pair parallel to AC-01-001…-015 (uncontradicted by the
body — no other F-01 binding exists). The annex also cites shared VOY-UIUX-D-01/D-02 (bound in §4)
and doc refs VOY-DESIGN-08/09/10 (evidence column) — shared/doc IDs, not register requirements, not
counted.

**17 of 18 VOY-\\* IDs of the annex are covered (17 functional rows + 5 gate rows; the covered IDs are
VOY-UIUX-F-01-01…-15, -17, -18).** All 17 AC IDs are covered by exactly one §2 row each
(RFP-S01-001…017, one testable shall per row).

**Doc-truth flag — RESOLVED 2026-12-16 (lead ruling):** the declared scheme originally ran to
VOY-UIUX-F-01-**18** while the acceptance register runs to AC-01-**017**, and the two
body-instantiated pairs (F-01-17↔AC-01-016, F-01-18↔AC-01-017) offset the parallel scheme —
leaving **VOY-UIUX-F-01-16 with no acceptance test and no body instantiation**. Ruled: slot `-16`
is **retired** (annex scheme line now reads `F-01-01…-15, -17, -18` with the retirement recorded
and the tail pairing stated explicitly) — no AC was invented for it and no ID was renumbered, so
the active register is **17 requirements ↔ 17 ACs, 17/17 covered**. Additionally,
AC-01-002/003/008 depend on gaps G4/G2/G1 respectively and cannot pass before those gaps close —
they stay valid obligations with rendered `spec-only · gap` markers, never silently dropped.
