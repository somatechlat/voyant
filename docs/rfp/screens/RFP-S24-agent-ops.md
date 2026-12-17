# RFP-S24 — Agent Ops (spend · rate limits · guardrails · anomalies · trace · system of record)

**Chapter ID:** RFP-S24 · **Bound spec (normative annex):** `docs/design/screens/24-agent-ops.md`
**Bound mockup:** `docs/design/mockups/24-agent-ops.html`
**Pillar:** Pillar 2 — Agent platform (RFP-SCOPE §1: agents/MCP · CRUCIBLE · YACHAQ overlay ·
agent-ops gateway — spend/rate/guardrail/anomaly plane) · also Pillar 6 (budgets: agent-proof
alarms) and Pillar 10 (audit series).
**PKG/M milestone:** PKG-A (Agent platform) · **M3** per RFP-00 §5.
**Status:** `draft · pending user approval gate` — NO CODE before user approval (RFP-00 §1 law 8).
**Compliance:** ISO/IEC/IEEE 29148:2018 (shall-style, verifiable, traceable) · RFP-00 §2 conventions.

---

## §1 Scope binding (single-owner per adjudication)

This chapter owns, per `docs/design/research/2026-12-16-overlap-adjudication.md`:

- **O-06 — tool-call / policy trace row (one shared read-only component).** The per-call trace row
  (verdict, on-behalf-of principal, tokens/cost, receipt link) is specified HERE as THE one shared
  read-only component (annex §1.3); 00/01/07 embed it with the same four fields on every embedding
  screen — never three trace renderers with three field sets.
- **O-07 — spend measurement (agent/LLM dimension).** This spend ledger is the ONE agent/LLM spend
  truth: 01/00 KPIs read it and 12's spend charts consume it (VOY-24-013) — no surface composes an
  independent spend number. Compute spend stays **20's** (O-08); endpoint serving cost is 26's
  rendered slice of 20 (deep link).
- **Freeze pill read-only:** the fleet freeze pill renders state only; freeze is enacted on THIS
  screen as a human-only verb (adjudication file row for `24-agent-ops.md`).

What this screen does NOT own (deep links, §6): notifications + notification-ack = **10** (O-26,
agent-own-only) · incident lifecycle = **22** (O-24…O-27) · budget authoring/multi-threshold
recipients = **12** · approvals queue decisions = **14** (proposals route there) · receipts ledger
= **15** (O-13) · agent registry/charter source = **07** · policy authoring = **09** · compute
spend = **20** · serving cost slice = **26**.

## §2 Functional requirements

| RFP ID | Obligation (shall) | VOY-* | AC-* | Mockup element | Competitive evidence |
|---|---|---|---|---|---|
| RFP-S24-001 | The spend ledger shall render per-LLM (configurable, System Settings) / per-agent / per-MCP-tool tokens, cost and budget bars, and shall never name a model brand | VOY-24-001 | AC-24-001 | `24 · Spend ledger · LLM · agent · MCP tool · 182.40 USD/mes` | benchmark §2.1a Unity Gateway row: "control plane for access, security and cost across models, agents, MCPs, tools and coding agents" — register `partial`; `V4` Unity AI Gateway |
| RFP-S24-002 | The rate-limit + quota surface shall render per-agent limits (calls/min, burst, tokens/day) and enforce over-quota **fail-closed** DENY + receipt | VOY-24-002 | AC-24-002 | `24 · Rate limits · quotas · presupuestos · 60 calls/min · burst 20` | benchmark §2.1 "Budgets & cluster policies" — `partial — 12 cost ops + quotas; enforcement = fail-closed spec` (register quote, pre-fix — enforcement **RESOLVED 2026-12-16**: `apps/agent_ops/limits_gate.py::evaluate_limits` blocks over-quota at dispatch with receipt-first DENY); `V3`/`V4` budgets |
| RFP-S24-003 | Guardrail policies shall render allow/deny tool classes and egress rules; a denied class or non-matching egress host is refused **fail-closed** with zero result leakage | VOY-24-003 | AC-24-003 | `24 · Guardrails · allow/deny tool classes · egress` | same budgets/guardrails row (`partial`); register §1.1 fail-closed law |
| RFP-S24-004 | The on-behalf-of matrix shall show which agent acts as which principal under user-level permissions, and shall refuse agent→admin escalation `fail-closed` | VOY-24-004 | AC-24-004 | `24 · on-behalf-of matrix · 100% calls on-behalf-of` | benchmark §2.1a AI-governance class: on-behalf-of access; `CR5` |
| RFP-S24-005 | The **standing** (always-on runtime) anomaly feed shall render prompt-injection · jailbreak · unusual-access detections with severity + triage actions; anomaly closure is **human-only** | VOY-24-005 | AC-24-005 | `24 · open anomalies · 2 prompt-injection · 1 acceso inusual · [Triage]` | benchmark §2.1a AI-governance class: "detect anomalies like prompt injection, jailbreaks or unusual access patterns in real time" — register `partial — 09 policies + receipts + REJECT-SELF; no runtime anomaly detection` |
| RFP-S24-006 | The tool-call trace viewer shall render every MCP call through the ONE shared read-only trace-row component (O-06): verdict + policy ref, on-behalf-of principal, tokens/cost and receipt link | VOY-24-006 | AC-24-006 | `24 · Trace viewer · verdict · r-8851 → ledger 15` | `08-PALANTIR-BENCHMARK.md` §8 must-clone **#14** session debugging timeline (events, raw context, trace, logs) — CLONE |
| RFP-S24-007 | The system-of-record catalog shall list agents, MCP servers and tools with policy classes and charter versions, and shall display **durable/parked runs** as a first-class `awaiting signal` state (never silently queued) | VOY-24-007 | AC-24-007 | `24 · system-of-record catalog · 80 tools verificados` | `08-PALANTIR-BENCHMARK.md` §8 **#15** access grants + request-access + Approvals inbox, **#18** Audit Explorer w/ self-logged searches — CLONE+AGENTIC |
| RFP-S24-008 | Freeze / rate-limit / guardrail edit / anomaly closure shall be **human-only**; the agent lane may read and propose only and never touches its own guardrails, limits or anomalies (AC-AG-003 REJECT-SELF) | VOY-24-008 | AC-24-008 | `24 · [Freeze] [Edit guardrail] human-only` | register §0 dual-drive law; `CR5`/`CR6` human-only confirmations |
| RFP-S24-009 | Every policy mutation and closure shall write a receipt with `audit_id` + before/after; undo shall be a new receipt (forward-only) | VOY-24-009 | AC-24-009 | `24 · RECEIPT bands` + `Inbox · Updates & receipts` | register §1.1 receipts + forward-only undo (CR2/CR3/CR7 — no receipt ledger anywhere) |
| RFP-S24-010 | Policy-store outage shall render the degraded fail-closed banner and disable every mutation button | VOY-24-010 | AC-24-010 | `24 · degraded fail-closed banner` | register §1.1 fail-closed law |
| RFP-S24-011 | JWT↔`X-Tenant-ID` mismatch shall render the hard 403 denial card with reason + request id and show no data | VOY-24-011 | AC-24-011 | `24 · 403 denial card` | RFP-NF-008 tenant binding; annex §8 |
| RFP-S24-012 | A dropped live channel shall set the `Offline` badge and disable mutating controls while keeping the last trace readable and timestamped | VOY-24-012 | AC-24-012 | `24 · Offline badge · last trace readable` | honest status semantics (register §1.1); N-02-class honesty |
| RFP-S24-013 | This spend ledger shall be the ONE agent/LLM-dimension spend truth (O-07): `01`/`00` KPIs and `12` spend charts read it; any surface without a ledger read renders `unavailable` — no independently composed spend number exists | VOY-24-013 | AC-24-013 | `24 · Spend ledger` (consumed by `01`/`00`/`12`) | adjudication O-07 ("three truths about spend" resolved: tokens/day vs USD/month reconciled here); `V4` budgets |
| RFP-S24-014 | Budget enforcement shall match the vendor bar and exceed it: **block-usage** (over-budget dispatch DENY'd `fail-closed`, never just alarmed), webhook/email actions, shared + per-user thresholds (must-match) **and per-agent budgets** (exceed — no studied vendor ships per-agent) | VOY-24-014 | AC-24-014 | `24 · Rate limits · quotas · presupuestos · block-usage band` | register §3 must-match budgets + §4 exceed matrix (per-agent budgets); `V3`/`V4` Databricks budgets (must-match row); G-14 agent-proof alarms |
| RFP-S24-015 | Every trace row shall carry **trace→data-version lineage**: a link from the call to the data version(s) it read or wrote, resolving to the lineage edge in ledger 15, so a verdict is followable to the exact dataset state | VOY-24-015 | AC-24-015 | `24 · trace row · lineage link` | register §4.2 trace→lineage pick (`V2`); `08-PALANTIR-BENCHMARK.md` §8 #14 (trace followable) |

## §3 HITL gates (ops verbs — solo humano)

| Gate | Human-only verb | REJECT-SELF site (hidden affordance + service DENY + denial receipt) | Queue type (14) | Binding |
|---|---|---|---|---|
| Anomaly closure | `Cerrar` / `Close anomaly` (typed confirm) | the detecting agent sees no close affordance; closure attempt → DENY + denial receipt (AC-AG-003) | `incident`-class (§5 enum, `spec-only · gap` + interim `tipo pendiente` chip) | VOY-24-005/008 · AC-24-005/008 · G-13 |
| Fleet freeze | `Freeze` (fleet + freeze pill read-only elsewhere) | agent lane never freezes/unfreezes its own fleet | `policy_change`-class | VOY-24-008 · AC-24-008 |
| Rate-limit / quota edit | limit edit form | agent never edits its own limits; attempt → DENY | `policy_change`-class | VOY-24-002/008 · AC-24-002/008 |
| Guardrail edit | guardrail edit form (allow/deny classes, egress) | agent never touches its own guardrails (REJECT-SELF twice) | `policy_change`-class | VOY-24-003/008 · AC-24-003/008 |
| Budget alarm mute / threshold change | human mute + 12's threshold authoring | **G-14 — agent-proof alarms: an agent may request, never mute** (its own budget alarm included) | `policy_change`-class | VOY-24-014 · AC-24-014 · G-14 |

Cross-cutting: **G-13** — anomaly closure here is human-only while notification-ack (`10`) is
agent-own-only; both names stay spelled in both files. **G-15** — undo is human per 15's matrix
(AC-15-007). **T-05** — the API-side requester≠approver compare is a REQUIRED implementation item;
no surface may claim "enforced API-side" as current fact.

## §4 Dual-drive + honesty obligations

**Both lanes (VOY-UIUX-D-01):** the agent lane reads spend/trace/anomaly data, triages, proposes
guardrail/rate changes and proposes budget-increase requests; the human lane holds freeze, limit
and guardrail edits, anomaly closure and alarm mute. One receipt shape both lanes in ledger 15
(`audit_id` + before/after). REJECT-SELF enforced twice on every gate above. Unpermitted tools
invisible (fail-closed); DENY is terminal per call. **VOY-UIUX-D-02:** zero model-brand strings —
cost is governed as "LLM (configurable, System Settings)" (mockup HONESTY band).

**Gap markers that MUST render on this screen:**

- `spec-only · gap` on the spend/rate/guardrail/anomaly plane backend (new surfaces; register
  status `partial — no per-model/agent cost + rate-limit plane`, `no runtime anomaly detection`).
- **Budgets block-usage / per-agent rows gap marker (RFP-00 §6):** enforcement **RESOLVED
  2026-12-16** — block-usage over-budget DENY is live at dispatch (`apps/agent_ops/limits_gate.py`,
  receipt-first, per-tenant-purpose and per-agent budgets — pre-fix marker kept: the enforcement
  and per-agent rows rendered `spec-only · gap` until the wiring shipped, matching the register's
  "enforcement = fail-closed spec" status); the per-agent budget **rows UI** remains `spec-only ·
  gap` (24 ships no module REST/UI — over-budget DENY is enforced at the dispatcher, never claimed
  as a UI).
- **80-vs-82 tool catalog discrepancy honesty (RFP-00 §6, flagged here as 24's honesty register
  entry):** the system-of-record catalog renders `80 tools verificados` (`live`, `07 §9`) and labels
  the benchmark-register "82 tools" figure `[unverified]`; the discrepancy stays visible until the
  catalog is pinned from `GET /mcp-gateway/tools/list` at implementation (also rendered on 21's
  MCP panel).
- `spec-only · gap: gasto por tool aún no facturable` on the spend ledger's per-tool cost line
  (mockup HONESTY band) — per-tool cost attribution is not billable yet.
- Method/design constants and every unverified claim carry `[inferred]` / `[unverified]`;
  anomalous exemplars in the mockup never render as live detections without a verified feed.

## §5 Screen-specific non-functional rows

| RFP ID | Non-functional row | VOY-* / anchor | Evidence / binding |
|---|---|---|---|
| RFP-S24-N01 | One spend truth (O-07): every agent/LLM spend figure on any surface traces to this ledger; a surface without a ledger read renders `unavailable` — never a composed number | VOY-24-013 | adjudication O-07; register §1.1 honest status semantics |
| RFP-S24-N02 | One trace row component (O-06): the same four fields (verdict + policy ref, on-behalf-of, tokens/cost, receipt link) on every embedding screen (00/01/07) | VOY-24-006 · AC-24-006 | adjudication O-06; `08` #14 |
| RFP-S24-N03 | Fail-closed enforcement: over-quota, denied tool class and non-matching egress are DENY'd at the gateway with zero result leakage; policy-store outage disables mutations | VOY-24-002/003/010 | RFP-00 §1 law 5; register §1.1 |
| RFP-S24-N04 | Durable-run honesty: parked runs render `awaiting signal` as a first-class state, never silently queued; dropped channel renders `Offline` with the last trace timestamped | VOY-24-007/012 | honest status semantics (O-45-class); annex §6 |
| RFP-S24-N05 | Every console action here shall have a CLI verb and an agent (MCP) verb (read verbs); human-only ops verbs stay human in every lane | VOY-24-008 | RFP-NF-009 parity law (Pillar 9) |
| RFP-S24-N06 | Trace→data-version lineage resolves to a real lineage edge in ledger 15; a verdict with no resolvable data version renders `unknown`, never an invented link | VOY-24-015 | register §4.2 trace pick (`V2`); honest link law |
| RFP-S24-N07 | WCAG 2.2 AA: severity pills = icon + label + text; trace rows expose full text to screen readers; targets ≥ 24×24 CSS px | VOY-24-005/006 | RFP-NF-006 · annex §13 |

## §6 Out of scope / owned elsewhere (deep links, never a second state machine)

| Capability | Owner | This chapter shows |
|---|---|---|
| Notification delivery + notification-ack (O-26) | **10** | agent-own-only ack is 10's verb; anomaly closure here is human-only |
| Incident lifecycle (O-24…O-27) | **22** | anomaly detections that become incidents deep-link 22's object |
| Budget authoring + multi-threshold recipients | **12** | thresholds/alerts authored in 12; enforcement semantics (block-usage) specified here (VOY-24-014) |
| Approvals queue + decisions (O-11) | **14** | guardrail/rate proposals land as items; 14 decides |
| Agent registry + charters (O-02) | **07** | catalog consumes 07's registry; `80 tools verificados` pins to `GET /mcp-gateway/tools/list` |
| Receipts ledger + undo (O-13/O-15) | **15** | receipts referenced (`r-8851 → ledger 15`), never re-rendered |
| Compute spend (O-08) | **20** | compute cost is 20's; only agent/LLM spend is measured here |
| Serving/endpoint cost slice | **26** (slice of 20) | no endpoint cost composer here |
| Policy authoring (O-16) | **09** | policy verdicts consumed (AEGIS `live`) |

## §7 Traceability completeness

Programmatic count of the annex `docs/design/screens/24-agent-ops.md`: **15 requirement-register
VOY-\* IDs** (VOY-24-001…015) and **15 AC IDs** (AC-24-001…015). The annex also cites the shared
platform IDs VOY-UIUX-D-01 / VOY-UIUX-D-02 and VOY-DESIGN-10 (bound in §4 here and in RFP-00 §1).

**All 15 covered** by §2 rows RFP-S24-001…015 (…; zero uncovered). Every row binds a VOY-* and its
AC-*; obligations without a VOY-* anchor (none found in this annex's register) are reported as
flags in the REPORT, never silently added as rows.
