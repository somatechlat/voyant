# RFP-S20 — Compute & Runtime

**Chapter ID:** RFP-S20 · 2026-12-16 · **Status:** `draft · pending user approval gate` (RFP-00 §7)
**Bound spec (normative annex):** `docs/design/screens/20-compute-runtime.md`
**Bound mockup (visual contract):** `docs/design/mockups/20-compute-runtime.html`
**Pillar:** RFP-SCOPE §1 · Pillar 5 — Ops · Compute (20): honest runtime status, fail-closed, sandbox leases, per-principal isolated compute
**PKG/M milestone:** RFP-00 §5 · M5 — PKG-O
**Compliance:** ISO/IEC/IEEE 29148:2018 (shall-style · verifiable · traceable) · annex: ISO 9241-11/210 · ISO/IEC 25010:2023 · WCAG 2.2 AA
**Laws binding this chapter:** VOY-EXC-LAW-01 (features copied, CODE never) · VOY-UIUX-D-01 dual-drive · VOY-UIUX-D-02 zero model-brand strings · fail-closed · receipts-or-it-did-not-happen · honesty markers permanent (RFP-NF-012)

---

## §1 Scope binding

**Owns (adjudication `research/2026-12-16-overlap-adjudication.md`):**

- **O-08 — compute cost + attribution.** Sole owner of compute cost/hour, per-tenant and per-purpose
  attribution (extract · query · agent), agent cost isolation and the compute side of the budget link
  (12 owns the budgets themselves — this screen links, never second-guesses).
- **G-16 — freeze authority = tenant admin.** `Kill` (single sandbox) and `Freeze all` (tenant kill
  switch) are human-only: `Freeze all` is a **launcher of the ONE freeze command id owned by `01`**
  (O-01 — never a state machine of its own), typed confirm `FREEZE <tenant-id>`, reversible by
  `Lift freeze`.
- **Bound to 15's contract (O-13 slots):** every mutating action (start · terminate · clone · policy
  apply/reject · grant · kill · freeze · lift freeze · quota change) writes one receipt; undo is a new
  receipt. Inbox **draft id** (agent grant/policy drafts) · approval **item id** (14 queue) ·
  **receipt id** (15).

**Deep-links instead of owning:** budgets and cost alarms are **12** (O-09); the agent runtime
registry and per-agent spend detail are **24** (O-07) — this screen renders per-principal isolation
and cost caps only, without duplicating 24's agent runtimes or 12's budgets; secrets/credential
authority is `09 §6`; explainable-stop is **09-02** (O-31); the freeze execution is **01** (O-01).

**Live spine (annex §10, verified 2026-12-15):** `/governance` quota tiers + usage + limits + set-tier
`live` (tiers cover jobs/day · artifacts GB · sources/workflows · concurrent jobs) ·
`/admin/governance` (`/quotas` `/policies` `/contracts`) `live` · `/alerting` rules/notifications
`live` (budget alarms ride it but **block nothing** — by design; the enforcement half of 12 gap G9
went **live 2026-12-16** at dispatch: `apps/agent_ops/limits_gate.py::evaluate_limits` DENY's
over-quota dispatches fail-closed with a DENIAL receipt, PLAN-M3-03) · `/v1/auth` (`GET /me`,
`POST /token`) `live`. Compute/pricing, autoscale, sandbox runtime, lease/clock and cost-attribution
APIs are **`[unverified] · pinned at implementation`**.

## §2 Functional requirements

| RFP ID | Obligation (shall) | VOY-* | AC-* | Mockup element | Competitive evidence |
|---|---|---|---|---|---|
| RFP-S20-001 | The compute targets list shall render each target (SQL warehouse · job warehouse · warm pool · agent sandbox) with kind, state, workers (autoscale min → max), idle/uptime and cost/hour | VOY-20-001 | AC-20-001 | 20 · E · compute targets rows (`read + quotas` · workers · `cost/h`) | register §3 "Budgets & cluster policies" must-match (Databricks ahead; status `partial`) + register §4.2 #18–21 picks (MotherDuck per-principal isolated compute, storage lifecycle) |
| RFP-S20-002 | Autoscale min/max workers shall be visible per target and changeable only by human apply; agent input is limited to a proposal carrying estimated impact | VOY-20-002 | AC-20-002 | 20 · E + D · autoscale proposal card (impact estimate) | CR3 — "impact before change" (Databricks lineage) CLONE + our human-apply gate; register §1.5 human-only typed-confirm class |
| RFP-S20-003 | Idle-terminate policy shall support agent-drafted proposals (threshold, estimated saving, impact) that stay `pending-approval` until a human applies them (REJECT-SELF) | VOY-20-003 | AC-20-003 | 20 · inbox + D · idle-terminate proposal (`pending-approval`) | register §1.1 REJECT-SELF (enforced twice); register §1.4 CR4 — unattended operation is approval-gated |
| RFP-S20-004 | Cost/hour and cost attribution shall render per tenant and purpose (extract · query · agent) and link to the tenant budget (12); unverified feeds render `unavailable`, never fabricated numbers | VOY-20-004 | AC-20-004 | 20 · G · cost attribution (`USD/day` · per-purpose rows) | register §1.2 "Budget alarms vs agents" — agent-proof alarms + fail-closed quotas (CR2 · Audit A); O-08 ownership |
| RFP-S20-005 | Agent runtimes shall be ephemeral sandboxes: lease-bound (2 h), network-isolated, tooled strictly per grant (e.g. 9/12), with secrets never mounted | VOY-20-005 | AC-20-005 | 20 · F · agent runtime rows (`efímero · lease 2h · red aislada · tools 9/12 · sin secretos`) | register §1.5 (CR5) — human-only gates around raw platform power; N-11 secrets never rendered/mounted |
| RFP-S20-006 | A concurrent sandbox quota (2 of 4 per tenant) shall be enforced and rendered; a request exceeding quota shall be denied fail-closed with reason | VOY-20-006 | AC-20-006 | 20 · F · `cuota 2/4` chip + deny states | CR2 fail-closed quotas (budget alarms vs agents); register §1.1 fail-closed default |
| RFP-S20-007 | `Kill` (single sandbox) and `Freeze all` (tenant kill switch — a **launcher of the ONE freeze command id owned by `01`** (O-01), never a state machine of its own) shall be human-only with typed confirmation (`FREEZE <tenant-id>`) and reversible by `Lift freeze` | VOY-20-007 | AC-20-007 | 20 · `[Kill]` · `[Freeze all]` (typed confirm + `Lift freeze`) | register §1.5 human-only typed-confirm + fail-closed (CR5); G-16 freeze authority = tenant admin |
| RFP-S20-008 | The agent shall only *request* a runtime/tool set; grant, terminate, topology and cost-cap changes shall be human-only powers | VOY-20-008 | AC-20-008 | 20 · D · grant request card (`Grant request · explorador-01 · 9 → 12 tools`) | CR4 — "Install as grant request" (unpermitted tools invisible) CLONE; register §1.4 |
| RFP-S20-009 | Credential binding (secrets) shall be human-only and never rendered to or mounted for agents (`09 §6`) | VOY-20-009 | AC-20-009 | 20 · F · `sin secretos` state + credential binding (human-only) | N-11 · register §1.5 document/credential gates (CR5 human-only class) |
| RFP-S20-010 | The screen shall enforce tenant binding (`X-Tenant-ID` ↔ JWT) and fail-closed states per §6 with no optimistic rows | VOY-20-010 | AC-20-010 | 20 · shell error states (hard 403 card · fail-closed banner) | register §1.1 fail-closed default (deny-overrides) |
| RFP-S20-011 | KPI tiles (compute targets · running agents · USD/day · idle-terminate) shall be computed only from verified feeds; a failed feed renders `unavailable` | VOY-20-011 | AC-20-011, AC-20-014 | 20 · C · KPI strip | N-02 (`unknown ≠ 0`, `stale ≠ green`) · register §1.1 honest status semantics |
| RFP-S20-012 | No surface (UI, transcript, telemetry) shall carry a model-branding string; LLM-dependent labels read "LLM (configurable, System Settings)" | VOY-20-012 | AC-20-012 | 20 · any | VOY-UIUX-D-02 · RFP-NF-005 |
| RFP-S20-013 | Compute shall be **per-principal isolated** (each user / service-account / agent on its own isolated engine) and **agent cost isolation** shall attribute and cap each agent's spend | VOY-20-013 | AC-20-015, AC-20-004 | 20 · F + G · per-principal runtime rows + per-agent cost caps | register §4.2 #18/#20 (per-prisolated compute + agent cost isolation, MotherDuck adoption) — picks added to §3 must-match; CR2 budget-vs-agents |
| RFP-S20-014 | The cost/storage surface shall render storage-lifecycle byte categories (active · historical · retained-for-clone · failsafe-style) instead of one opaque number | VOY-20-014 | AC-20-016, AC-20-014 | 20 · G · storage lifecycle byte breakdown | register §4.2 #19 (storage lifecycle, MotherDuck adoption) · V3 (Databricks system tables/SCILL-class) storage categories — CLONE+AGENTIC |

## §3 HITL gates

| G-row | Gate | Human-only verb | REJECT-SELF site | Queue type |
|---|---|---|---|---|
| G-16 · O-01 | `Freeze all` is a **launcher of the ONE freeze command id owned by `01`** — never a state machine of its own. Typed confirm `FREEZE <tenant-id>` (one phrase, no variants), cascade preview, reversible `Lift freeze`. Freeze authority = tenant admin | `[Freeze all]` → typed `FREEZE <tenant-id>` · `[Lift freeze]` | freeze is never an agent affordance (refused outright) | `action_execution` (live enum) — freeze receipt; execution transaction belongs to `01` (AC-01-003) |
| AC-20-007 | `Kill` of a single sandbox is human-only with typed confirmation and one receipt | `[Kill]` | the requesting agent principal never sees `Kill` for its own runtime (AC-AG-003) | `action_execution` |
| AC-20-003/008 | Runtime grants, topology, autoscale and cost-cap changes are human-applied; agent input is a proposal (`pending-approval`) only | `[Apply]` on proposal · grant decision | `Apply`/`Approve` hidden for the requesting principal + service DENY with denial receipt | `action_execution` (unmatched classes render `action_execution` + visible `tipo pendiente` chip, T-06 interim) |
| AC-20-009 | Credential binding is human-only; no agent-facing surface ever carries secret material | credential bind/unbind | n/a — refused, not decided | `action_execution` |
| T-05 (standing) | The self-approval API guard is a REQUIRED fix — never claimed "enforced API-side"; multi-approver is NOT functional (`required_approvers_count = 1`) and shall never display as functional | all confirms above | as above | as above |

## §4 Dual-drive + honesty obligations

| # | Obligation | Agent lane | Human lane | Marker / citation |
|---|---|---|---|---|
| 1 | Both lanes address the SAME compute surface with identical request/grant artifact and receipt shape | requests a runtime/tool set (e.g. 9 → 12 tools) | grants · terminates · caps | VOY-UIUX-D-01 · AC-20-008 |
| 2 | No compute control plane verified | never fabricates a target or a price | same | **`spec-only · gap`** — warehouse/pool lifecycle, autoscale and pricing have no mounted routes; mock values are illustrative; live values render only from a verified feed or `unavailable` (AC-20-004/011) |
| 3 | No LLM-spend quota (12, gap G9) | never claims spend is "protected" | same | quota tiers cover jobs/storage/workflows/concurrent jobs only; budget alarms are UI-spec and **block nothing** (**enforcement half of G9 RESOLVED 2026-12-16**, PLAN-M3-03: over-budget dispatch is DENY'd fail-closed with a DENIAL receipt by `apps/agent_ops/limits_gate.py::evaluate_limits`, tests `tests/agent_ops/test_limits_gate.py::TestSpendLimits`); the budget link renders the *quota* truth it has and labels the rest `spec-only · gap` |
| 4 | Sandboxes are RFP target | — | — | the verified product has no sandbox/lease runtime; `10-FLOWS.md` J4 is titled "Connector minting" and the J4 label on the mock's sandboxes is `[unverified]` (label overload) — this chapter defines the sandbox semantics as the RFP contract (lease 2 h · isolation · tools-per-grant · quota 2/4 · secrets never mounted) and marks enforcement `spec-only · gap` |
| 5 | Freeze-all orchestration | never | typed-confirmation contract | `spec-only` execution wiring pinned at implementation (`01`); the endpoint is design-traced (`01` AC-01-003, one server-side transaction) `[unverified]` |
| 6 | Quota rendering | same render both lanes | same | "cuota 2/4" maps to the verified concurrent-jobs tier semantics `[inferred]` — exact counter binding pinned at implementation |
| 7 | Grant-request subjects | never fabricates a directory | same | no user-directory API verified (Keycloak-side, `13 §10`): subjects render from verified `/v1/auth` identity reads + role registry (`17`) |
| 8 | Cost math | never fabricates a number | same | per-purpose attribution (extract/query/agent) is composed client-side from verified usage feeds `[inferred]`; aggregation formula pinned at implementation; feed failure → `unavailable` (N-02) |
| 9 | Lease countdown | never fabricates remaining time | same | lease/clock API is `[unverified]` — the countdown renders `—`/`unavailable` until a verified feed answers |

## §5 Non-functional rows (IDs continue the chapter sequence)

| RFP ID | Non-functional obligation (shall) | Binding / evidence |
|---|---|---|
| RFP-S20-015 | A JWT↔`X-Tenant-ID` mismatch shall render the hard 403 card (reason + request id); cross-tenant compute targets, runtimes and costs shall be unreachable (403), not merely hidden | AC-20-010 · RFP-NF-008 |
| RFP-S20-016 | A policy-store outage shall render the fail-closed banner and disable apply/kill/freeze/quota actions with an explicit reason; no optimistic rows | AC-20-010 · N-01 · RFP-NF-001 |
| RFP-S20-017 | Every mutating action (start · terminate · clone · policy apply/reject · grant · kill · freeze · lift freeze · quota change) shall write exactly one receipt into 15's ledger; undo is a new receipt | AC-20-013 · N-05/N-06 · O-13 |
| RFP-S20-018 | No agent-facing surface (UI, transcript, tool payload, telemetry) shall ever render or mount secret/credential material | AC-20-009 · N-11 · RFP-NF-004 |
| RFP-S20-019 | Every console action shall have a CLI verb and an agent (MCP) verb — except kill/freeze/credential binding/cost-cap changes, which stay human-only (D-01 §5) | RFP-NF-009 · VOY-UIUX-D-01 |
| RFP-S20-020 | The screen shall meet WCAG 2.2 AA: quota and state are icon + label + text, typed-confirm dialogs are `role="dialog"` with focus trap + `Esc`, live regions announce grant/kill receipts | RFP-NF-006 · annex §13 |

## §6 Out of scope / owned elsewhere (O-row deep links)

| Capability | Owner (deep link) | This chapter shows |
|---|---|---|
| Budgets, cost alarms, quota policy tiers | 12 (O-09) | the budget link + honest quota truth only |
| Agent runtime registry · per-agent spend detail | 24 (O-07) | per-principal isolation + cost caps only — no duplicate registry |
| Freeze execution (the ONE freeze command id) | 01 (O-01 · AC-01-003) | launcher + typed confirm + `Lift freeze` |
| Secrets / credential authority | 09 §6 | human-only binding surface |
| Explainable stop (policy denied a request) | 09-02 (O-31) | deep link from the denied state |
| Receipts ledger (the book itself) | 15 (O-13) | this screen writes receipts, never renders a second ledger |
| Workflow run execution | 19 (O-23) | compute references only |

## §7 Traceability completeness

Programmatic count of the annex's screen-requirement IDs —
`grep -oE 'VOY-20-[0-9]+' docs/design/screens/20-compute-runtime.md | sort -u | wc -l` → **14**.
**All 14 covered (VOY-20-001 … VOY-20-014; zero uncovered)** — rows RFP-S20-001…014 map 1:1 in order.
The annex's remaining `VOY-*` tokens are cross-references (`VOY-UIUX-D-01`/`D-02` laws ·
`VOY-DESIGN-10` parent doc), not screen requirement IDs.
AC bindings: the annex AC table binds AC-20-001…016 and every one is carried (001–012 → rows 001–012
1:1 · 013 → §5 row 017 · 014 → rows 011/014 · 015 → row 013 · 016 → row 014). Flags for the REPORT
(never chapter rows): no compute control plane is verified (targets, autoscale, pricing are
`spec-only · gap`); there is **no LLM-spend quota** (12 gap G9) and budget alarms block nothing
(blocking half **RESOLVED 2026-12-16** at dispatch, PLAN-M3-03: `apps/agent_ops/limits_gate.py::
evaluate_limits`; alarms stay non-enforcing by design);
sandboxes are RFP-target with a `[unverified]` J4 label overload; the lease/clock API is
`[unverified]` (countdown renders `—`); quota counters and cost aggregation are `[inferred]` (pinned
at implementation); the freeze endpoint is design-traced `[unverified]`.
