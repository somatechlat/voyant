# RFP-S14 — Approvals Inbox (Sole Queue of Record)

**Chapter ID:** VOYANT-RFP-S14-2026-12-16 · `RFP-S14-001…-023`
**Bound spec (normative annex, detail of record):** `docs/design/screens/14-approvals-inbox.md` — VOY-UIUX-F-14-01…-13 · AC-14-001…-011
**Bound mockup (visual contract):** `docs/design/mockups/14-approvals-inbox.html` (Spanish UI canonical)
**Pillar (RFP-SCOPE §1):** Pillar 1 — Trust core (REJECT-SELF, decision receipts) · Pillar 2 — Agentic runtime (agents as first-class requesters under a hard self-approval ban)
**PKG/M milestone (RFP-00 §5):** M1 · PKG-G governance core (screens 13 · 14 · 15 · 09 — "approvals + receipts + AEGIS + REJECT-SELF live")

Normative parents: `2026-12-16-RFP-00-MASTER.md` §1–§4 · `2026-12-16-overlap-adjudication.md` (O-11/O-12 ownership, G-04/G-05, §5 enum extension) · `2026-12-16-exceeds-register.md` · `2026-12-16-RFP-SCOPE-APPROVED.md`. Where this chapter and the annex state the same obligation, the IDs agree; the annex carries the full text and this chapter carries the verifiable shall-row.

---

## §1 Scope binding (what screen 14 owns per adjudication; what it deep-links instead)

**Owns (single-owner rows, adjudication §2):**
- **O-11 — This screen is the SOLE approvals queue of record.** Every screen that triggers a governed action deep-links its `◔ pending` chip HERE; there is no second decision surface anywhere (02/04/05/19 present the same composite, never a second queue).
- **O-12 — `Amend` semantics:** composite = **reject-with-reason + re-request** (G-05, as `03` already describes): one receipt pair closes the original item (rejection receipt) and re-enters the amended one with parent id + diff of the amendment. No amend endpoint exists — `spec-only`, blocked on API; the requirement stays binding.
- **T-05 — Self-approval guard (REQUIRED implementation item).** Decision buttons render only when (a) subject holds `write:approvals`, (b) `requester_id ≠ subject`, (c) policy state is verifiable. The API-side refusal is a **required fix**, never a shipped fact (see §3/§4).
- **Rule learning:** `Create Rule` (`POST /v1/approvals/rules`, live) and "Create auto-allow rule from this pattern" (`auto_approve_conditions`, `models.py:154-160` vocabulary) — repeated human judgment promoted into standing `ApprovalRule`s.
- **The decision payload:** diff + blast radius + lineage impact + policy trace composed per item (F-14-05/06/07) and the decision receipts (`approval.decided` etc.).

**Deep-links instead of owning:**
- **Policy authoring (pattern→rule promotion writes screen 09's policy artifact)** → 09 (O-16): 14 owns the queue and the `ApprovalRule`; 09 owns the AEGIS artifact.
- **Receipt diff/undo ledger + evidence packs + cascade effects** → screen 15 (AC-14-007: "cascade effects land in `screens/15`").
- **Incident ack/close/sign** → screen 22 · **DSR reply send** drafts → 09 (G-09: reply packages queue here as `data_export` items) · **role taxonomy** → 17 (O-20).
- **Requester UIs** (grant requests, connector credentials, schedules, …) stay on their owner screens; they only deep-link here.

## §2 Functional requirements (traceability rows)

Evidence key — `CRn` = `research/competitive/CRn` · `V1…V4` = vendor deep-dives in `research/competitive/vendor/` · `register §x` = `research/2026-12-16-exceeds-register.md` · `register §4.2 #n` = nth row of that table (row-position citation) · `benchmark` = `research/leading-systems-benchmark.md` · `08 §n` = `2026-12-15-VOYANT-V5-OPEN-PALANTIR.md`.

| RFP ID | Obligation (shall) | VOY-* | AC-* | Mockup element | Competitive evidence |
|---|---|---|---|---|---|
| RFP-S14-001 | `Approve` SHALL persist via `PUT /v1/approvals/{id}/approve {reason}`; the item exits the queue to History with approver + reason (shipped serializer fields) and the receipt event `approval.approved` publishes | VOY-UIUX-F-14-01 | AC-14-001 | 14 · decision bar (J) — `Approve` | `V2` Palantir approvals inbox / decision rooms (`08 §7`); `benchmark §2.2` "Approval inbox — Palantir review-class → covered (live spine)" |
| RFP-S14-002 | `Reject` SHALL persist via `PUT /v1/approvals/{id}/reject` with a **required** reason (UI policy) and produce an audited rejection receipt (J2) | VOY-UIUX-F-14-02 | AC-14-001 | 14 · decision bar (J) — `Reject` + reason field | register §1.1 "Receipts + forward-only undo" (CR7); `V2` decision-room parity |
| RFP-S14-003 | `Amend` SHALL be the G-05/O-12 composite — reject-with-reason + re-request as ONE receipt pair (original closed with rejection receipt; amended item re-queued with parent id + amendment diff) — `spec-only` until the endpoint ships; the spec keeps the requirement binding | VOY-UIUX-F-14-03 | AC-14-005 | 14 · decision bar (J) — `Amend` | `V2` Palantir amend/feedback loop (`08 §7`); honesty: no amend endpoint (verified) — never claimed shipped |
| RFP-S14-004 | `Request changes` SHALL be the comment-only amend variant (same one-receipt-pair trace) | VOY-UIUX-F-14-04 | AC-14-005 | 14 · decision bar (J) — `Request changes` | `V2` feedback-thread parity; O-12 semantics |
| RFP-S14-005 | `View policy trace` SHALL render the ordered AEGIS layer verdicts (rbac → abac → cell → classification per `enforcement_decision.py`) via `/governance/abac/evaluate` + `/governance/cell-security/check` — composition over live endpoints, labeled as such | VOY-UIUX-F-14-05 | AC-14-002 | 14 · decision canvas (I) — policy trace | `V2` decision payload parity (no peer ships trace-in-queue [inferred]); `08 §8` #17 check-access class |
| RFP-S14-006 | `Preview blast radius` SHALL compose `GET /v1/lineage/{urn}/impact` (live, `apps/lineage/api.py:132`) + object counts from the target resource | VOY-UIUX-F-14-06 | AC-14-002 | 14 · decision canvas (G+H) — "Blast radius · 1,000 objects · 2 jobs" | register §4.2 #4 (column-level lineage/impact — Databricks + Palantir); `benchmark §2.2` "impact-before-change — `partial`" |
| RFP-S14-007 | The diff preview SHALL compose `ActionExecution.previous_values` + `result.changes` (`apps/ontology/action_executor.py:63-80`) or grant before/after simulation — never a hand-built diff | VOY-UIUX-F-14-07 | AC-14-002 | 14 · decision canvas (F) — "Diff preview · 2 fields changed" | `V2` decision-room diff parity; RFP-NF-001 (server truth only) |
| RFP-S14-008 | `Create Rule` SHALL write `POST /v1/approvals/rules {name, request_type, required_approvers_count, escalation_timeout_hours, enabled}` exactly as shipped | VOY-UIUX-F-14-08 | AC-14-001 | 14 · Rules tab — `Create Rule` modal | `V2` rule-learning parity; our exceed: rule-learning from repeated judgment has no peer counterpart [inferred] |
| RFP-S14-009 | "Create auto-allow rule from this pattern" SHALL prefill `auto_approve_conditions` matching the model vocabulary; matching requests are created already-approved with `approver_id="system-auto-approve"` and remain visible in History | VOY-UIUX-F-14-09 | AC-14-006 | 14 · Batch rules card — "staging-lowrisk · max_risk_score ≤ 3" | `V2` Palantir rule-promotion class; register §1.1 receipts (auto-allowance is visible, never silent) |
| RFP-S14-010 | Batch select + bulk approve SHALL issue the same `PUT .../approve` per item with one reason and SHALL be blocked when the rule demands `required_approvers_count > 1`; concurrent double-decision yields the 400 conflict card ("Only pending requests can be approved") and never double-executes | VOY-UIUX-F-14-10 | AC-14-008 | 14 · queue `x select bulk` + conflict card | honesty (G-04): > 1 not functional — bulk blocked accordingly; CR2 conflict semantics |
| RFP-S14-011 | Destructive delete SHALL show typed confirmation `DELETE <agent-id>` + cascade preview (sessions/grants/capsules) and state "receipts are retained"; cascade effects land in screen 15 | VOY-UIUX-F-14-11 | AC-14-007 | 14 · `DELETE agent:analyst-02` item — destructive chip + cascade "3+12+2" | `V2` destructive-review parity; O-15/15 receipts-retained law |
| RFP-S14-012 | The queue SHALL accept the nine extended `request_type`s routed from their owner screens per the enum table in §3 (each `spec-only · gap` until `apps/approvals/models.py` ships it); an unmatched item renders `action_execution` + a visible `tipo pendiente` honesty chip — **never silently mis-typed** | VOY-UIUX-F-14-12 | AC-14-010 | 14 · queue row type labels + `tipo pendiente` chip | adjudication §5 (FULL table in §3 below); honesty: four live types only today (verified) |
| RFP-S14-013 | Proposal-class items SHALL render per-proposal **KPI delta cards** (metric → proposed delta), a machine **verdict chip + confidence** (High/Medium/Low — always labeled machine-generated, never a human verdict), the **proposal change diff**, and `Resume with Feedback` returning the proposal to the loop with the feedback thread attached (one receipt pair, forward-only; identity unchanged) | VOY-UIUX-F-14-13 | AC-14-011 | 14 · proposal item — KPI delta cards + verdict chip + `Resume with Feedback` | `V2` Palantir proposal-review shape (`v2f_13`); honesty: `spec-only` composition over live parts |
| RFP-S14-014 | Every decision surface SHALL render all four payloads — diff, blast radius, lineage impact, policy trace — each with its own "unavailable + reason" fallback; a bare Approve button without payloads is forbidden | VOY-UIUX-F-14-05/06/07 | AC-14-002 | 14 · decision canvas (F–I) — per-payload fallbacks | our exceed: decision payload has no counterpart in the peer register [inferred]; honesty (e): composed, no single endpoint |
| RFP-S14-015 | With the policy store down: affected items show a degraded banner, `Approve` is disabled, and the queue renders no optimistic rows | VOY-UIUX-F-14-01 | AC-14-004 | 14 · queue degraded banner + disabled `Approve` | RFP-NF-001 fail-closed; `09` AC-AG-005 law |
| RFP-S14-016 | The full triage (move/approve/reject/amend) SHALL be completable keyboard-only; each decision is audited with input-method telemetry (`decision.keyboard`) | VOY-UIUX-F-14-01/02/03 | AC-14-009 | 14 · hotkey bar — "j/k move · a approve · r reject · m amend" | RFP-NF-006 · WCAG 2.2 AA; `V2` power-triage parity |
| RFP-S14-017 | An agent SHALL NEVER approve its own request: the UI hides decision affordances when `requester_id == subject` AND the API-side refusal (`ApprovalService.approve` comparing `requester_id` vs `approver_id`) is a **REQUIRED implementation item (T-05, G-10 class)** — absent today and never claimed "enforced API-side" as current fact | VOY-UIUX-F-14-01 | AC-14-003 | 14 · `requester_id ≠ subject ✓` chip on the item header | register §1.1 REJECT-SELF row (CR5: no vendor hides the affordance or denies self-approval anywhere); our exceed once the required fix lands — until then the UI half + honest gap |

## §3 HITL gates (G-row rulings touching this screen) + `request_type` enum extension (FULL)

| Gate | Human-only verb | REJECT-SELF site (hidden affordance + service DENY) | Queue request_type (this queue) |
|---|---|---|---|
| Approve / Reject any item | `Approve` / `Reject` — human-only (`write:approvals`); **the approval tools are not in the agent gateway catalog and must never be added** | the requester's own decision: affordance hidden when `requester_id == subject` + REQUIRED API refusal (T-05, row 017) | item carries its own type (4 live + 9 extension below) |
| `Amend` / `Request changes` (G-05/O-12) | `Amend` — human-only composite (reject-with-reason + re-request, one receipt pair) | agent never amends its own item into an approval | `action_execution` interim + `tipo pendiente` chip if unmatched |
| Auto-allow rule creation / pattern→rule promotion | `Create Rule` / `Create auto-allow rule from this pattern` — human-only (policy authoring is human) | agents forbidden from creating `auto_approve_conditions` rules and from editing their own pending item metadata | rule writes `policy_change` artifacts to 09 (O-16) |
| Bulk approve | `x select bulk` → one reason — human-only; blocked when `required_approvers_count > 1` | same T-05 guard per item | per-item type |
| Destructive delete (`DELETE <agent-id>`) | typed confirmation + cascade preview — human-only | agent never deletes agents/capsules | `action_execution` (live) |
| Cross-screen pending chips | every `◔ pending` deep-links here (sole queue, O-11) — decision always human | any second decision surface is forbidden | per originating action |

**G-04 binding (T-04):** `required_approvers_count` is stored but **only 1 is enforced** (`models.py:164-168` help_text) — multi-approver is not functional and must never be displayed as such; all "awaiting co-approval" UI is removed until the API enforces > 1 (same rule as screens 09/12).

**`request_type` enum extension — FULL table (adjudication §5 = annex VOY-UIUX-F-14-12).** Live enum today (verified, `apps/approvals/models.py`): `action_execution` · `model_deployment` · `policy_change` · `data_export`. The queue SHALL additionally accept these nine types, each **`spec-only · gap` until the model ships it**:

| New `request_type` | Routed from | Status |
|---|---|---|
| `grant_change` | 07 grants · 09/13 grants · 06f/21 installs | `spec-only · gap` |
| `connector_credential` | 02 · 10 | `spec-only · gap` |
| `schedule_registration` | 19 / 06c / 06e unattended firing | `spec-only · gap` |
| `identity_merge` | 30 | `spec-only · gap` |
| `data_release` | 31 output release · 25 gold-label/schema | `spec-only · gap` |
| `training_run` | 26 training start | `spec-only · gap` |
| `config_change` | 18 · 12 | `spec-only · gap` |
| `user_admin` | 17 | `spec-only · gap` |
| `session_mint` | 13 (G-06) | `spec-only · gap` |

**Interim rule (binding until the enum ships):** an unmatched item renders `action_execution` + a **visible `tipo pendiente` honesty chip** — never silently mis-typed (AC-14-010). The type select accepts the nine extension types once `apps/approvals/models.py` ships them.

## §4 Dual-drive + honesty obligations

**Both lanes (VOY-UIUX-D-01):** agents are first-class **requesters** — they queue governed actions (grants, connector mints, schedules, session mints) and receive the same receipts and traces; humans hold **every** decision verb. The agent lane may never: invoke Approve/Reject/Amend at all (tools not in the gateway catalog), edit its own pending item's metadata, create `auto_approve_conditions` rules, or approve any request where `requester_id` equals its own subject (UI hidden + REQUIRED API refusal). Agent analysis runs on **LLM (configurable, System Settings)** — zero model-brand strings (VOY-UIUX-D-02 / RFP-NF-005).

**Gap markers that MUST render on this screen:**
- **T-05 proposal-review/self-approval truth (REQUIRED, never "done"):** `ApprovalService.approve` (`apps/approvals/services.py:109-166`) validates only status/tenant — it does **not** compare `requester_id` to `approver_id`. The API-side guard ships as a required implementation item; the spec never cites "enforced API-side" as current fact (row 017, gap register a).
- **Proposal-review shape (F-14-13):** KPI delta cards + machine verdict chip + confidence + `Resume with Feedback` are a `spec-only` composition over live parts — labeled as such; the machine verdict is always labeled machine-generated, never a human verdict.
- **G-04:** single-approver truth; no "awaiting co-approval" display (binding above).
- `spec-only · gap` (honest gap register): no amend endpoint (composite semantics binding), no rule update/delete endpoints, `auto_approve_conditions` not exposed in the shipped rule modal, the nine-type enum extension (§3), no single "decision payload" endpoint (compositions over `/lineage/{urn}/impact` etc.).
- Every decision writes a receipt pair (forward-only); auto-allowed items stay visible in History with `approver_id="system-auto-approve"` — auto-allowance is never silent.
- Tenant scoping: every endpoint resolves `get_tenant_id(request)`; cross-tenant `X-Tenant-ID` is 403 at the middleware and a foreign request id 404s ("Approval request not found") — the UI renders the hard state, never an empty list.

## §5 Non-functional rows specific to this screen

| RFP ID | Obligation | Evidence / binding |
|---|---|---|
| RFP-S14-018 | Decisions fail closed: policy-store outage ⇒ `Approve` disabled + degraded banner; decision buttons render only when `write:approvals` ∧ `requester_id ≠ subject` ∧ policy verifiable | RFP-NF-001 · AC-14-004 · annex §7 fail-closed rule |
| RFP-S14-019 | Every decision and rule write is receipted + audited (decision, reason length, seconds-in-queue, payload-completeness, input method) with `X-Request-ID` + tenant | RFP-NF-002 · annex §13 telemetry; register §1.1 |
| RFP-S14-020 | Concurrency correctness: a second decision on a decided item yields the 400 conflict card and never double-executes | AC-14-008 · `services.py` status guard |
| RFP-S14-021 | Full keyboard triage parity and announced state changes (WCAG 2.2 AA); status chips carry glyph + text, contrast ≥ 4.5:1 | RFP-NF-006 · AC-14-009 · annex keyboard map |
| RFP-S14-022 | Every console action SHALL have a CLI verb and an agent (MCP) verb at parity — except decision verbs, which exist for humans only and must never enter the agent catalog | RFP-NF-009 · annex §6 "Forbidden moves" |
| RFP-S14-023 | Honest labeling is mandatory: `tipo pendiente` for unmatched types, `spec-only` on compositions, machine-generated labels on machine verdicts; nothing rendered here claims a shipped backend it does not have | RFP-NF-012 · AC-14-010/011 · gap register (a)–(e) |

## §6 Out of scope / owned elsewhere (O-row deep links — never a second state machine)

- **O-16** policy artifact authoring → screen 09 (pattern→rule promotion writes 09's artifact; 14 owns only the `ApprovalRule`) · **O-15/15** receipts ledger, undo authority, evidence packs, cascade effects → screen 15 · **O-20** role taxonomy → 17 · incident ack/close/sign → 22 · DSR drafting → 09 (G-09 sends via `data_export` item here).
- **O-11 boundary:** requester UIs on 02/04/05/07/10/11/12/13/19/21 deep-link `◔ pending` chips here; none may render its own approve button — a second queue is forbidden.
- **T-05 class gap link (G-10):** the API-side self-approval refusal is a code obligation in `apps/approvals/services.py` — tracked here as a required implementation item, owned by the approvals service, never "already enforced".
- Multi-approver display (G-04) is non-functional everywhere until `required_approvers_count > 1` is API-enforced (same rule in 09/12).

## §7 Traceability completeness

Programmatic count (method: `grep -oE 'VOY-[A-Z0-9]+-[A-Z0-9-]+' docs/design/screens/14-approvals-inbox.md | sort -u`, complete IDs only): **13 VOY-\* requirement IDs** — VOY-UIUX-F-14-01 through -13.

**All 13 covered** (rows RFP-S14-001…-013 one row each, plus cross-cutting rows 014–017 re-binding -01/-05/-06/-07 to AC-14-002/003/004/009; **zero uncovered**). **All 11 AC-\* covered** (AC-14-001 → rows 001–002 + 008 · AC-14-002 → 005–007 + 014 · AC-14-003 → 017 · AC-14-004 → 015 · AC-14-005 → 003–004 · AC-14-006 → 009 · AC-14-007 → 011 · AC-14-008 → 010 · AC-14-009 → 016 · AC-14-010 → 012 · AC-14-011 → 013). The **FULL `request_type` enum extension table** (9 types + interim rule) lives in **§3 of this chapter** (mirroring adjudication §5 / annex VOY-UIUX-F-14-12). Framework/doc IDs (VOY-UIUX-D-01, VOY-UIUX-D-02, VOY-DESIGN-08/10) are laws/parents bound via the master, outside the N = 13 requirement count. No requirement of this annex lacks a row; no row lacks a VOY-\* ID.
