# VOY-UIUX-F-24 — Agent Ops · Gateway & AI Governance (spend · limits · guardrails · on-behalf-of · anomalies · trace)

**Compliance:** ISO/IEC/IEEE 29148:2018 · ISO 9241-11 · ISO 9241-210 · ISO/IEC 25010:2023 · WCAG 2.2 AA
**Status:** **Screen specification of record (this document)** for `24-agent-ops` — the agent-ops
control plane. Honesty markers used throughout: `live` / `partial` / `spec-only · gap` / `[inferred]`
/ `[unverified]`. **There is no backend API for this module today** (§9): every module *surface*
(route shapes, policy editor UI) is `spec-only · gap` over the verified governance spine; nothing in
this spec is claimed as verified except where a route is cited as `live` from `07 §10` / `09` / `15`
**or where a §10 honesty row carries a RESOLVED flag with its code path + test names**. The one
shipped module-specific backend today is the **enforcement core** (PLAN-M3-03, RESOLVED 2026-12-16):
the ONE limits gate `apps/agent_ops/limits_gate.py::evaluate_limits` (spend · rate · guardrail,
fail-closed + DENIAL receipt) wired at the ONE dispatch point `apps/mcp/gateway.py::invoke_tool`,
over the `apps/agent_ops` policy/spend/bucket models — see §10.
**ID scheme:** requirements `VOY-24-<nnn>`; acceptance `AC-24-<nnn>`.
**Visual contract:** `docs/design/mockups/24-agent-ops.html` (source of truth for the UI — every
button, pill and Spanish copy string in this spec is quoted from it).
**Parent docs:** `screens/07-agents-mcp-capsules.md` (agent-governance contract, verified MCP spine)
· `screens/09-governance-lineage.md` · `screens/15-receipts-ledger.md` · `09-AGENTIC-ADMIN.md`
(§8 states, AC-AG-003 REJECT-SELF) · `10-FLOWS.md` (J4/J5) · `02-UIUX-SPEC.md` (VOY-UIUX-D-01
dual-drive, VOY-UIUX-D-02 LLM-agnostic) · `08-PALANTIR-BENCHMARK.md` (§8 must-clone #14, #15, #18) ·
`research/leading-systems-benchmark.md` (§2.1a Unity Gateway + AI governance rows).
**Tokens:** `docs/design/tokens/voyant-tokens.json` referenced **by name only** — raw hex is a gate
violation. The LLM behind YACHAQ.AI is **LLM (configurable, System Settings)** — VOY-UIUX-D-02;
zero model/brand strings anywhere in UI or spec.

---

## 1. Purpose + user stories

Agent Ops is the **governed control plane for everything agents spend, call and are allowed to do**:
a spend ledger per LLM (configurable, System Settings) / agent / MCP tool, rate-limit + quota
policies, guardrail policies (allow/deny tool classes + egress), an on-behalf-of access matrix, a
runtime **anomaly feed** (prompt-injection · jailbreak · unusual access), a tool-call trace viewer
with verdict + receipt link, and the system-of-record catalog of agents / MCP servers / tools —
plus freeze/limit actions that are **human-only**.

- **US-24-A** *Tenant admin:* "As an admin, I see who spent what, topar rates, edit guardrails and
  freeze an agent in seconds — my actions are receipts and reversible only forward."
- **US-24-B** *Security lead:* "As a security lead, I triage a prompt-injection detection from the
  anomaly feed, open its tool-call trace, and close the anomaly myself — the agent that triggered it
  can never close it."
- **US-24-C** *Agent (operator role):* "As an agent with granted `voyant.ops.*` tools, I read spend,
  detections and traces, and I propose rate limits or freezes — I never apply them, and I never edit
  my own guardrails."
- **US-24-D** *Auditor:* "As an auditor, I follow every tool call from verdict to receipt link and I
  see honestly that per-tool cost attribution is a declared gap, not a shipped number."

**Ownership (single-owner map, `research/2026-12-16-overlap-adjudication.md` §2):**
- **O-06 — the tool-call / policy trace row is owned here** and specified once as ONE shared
  read-only component (§1.3); `00`/`01`/`07` embed it — never a second renderer with a second field
  set.
- **O-07 — agent/LLM-dimension spend measurement is owned here** (the spend ledger). `01`/`00` KPIs
  read this ledger; `12`'s spend charts consume it. Compute-dimension spend is `20`'s (O-08).
- **O-01 freeze pill is read-only here:** this screen renders the global-freeze state as a
  read-only pill fed by `01`'s single freeze command id — it never renders a freeze-all control of
  its own. The per-agent `Freeze agent` action invokes `07`'s single suspend command id (O-02, one
  receipt id).

### 1.1 DUAL-DRIVE (VOY-UIUX-D-01) — agent lane / human lane / meeting points

| Lane | Surface on this screen | Powers | Limits |
|---|---|---|---|
| Agent-driven | YACHAQ.AI chat + tool-call cards (`voyant.ops.spend`, `voyant.ops.anomalies.list` et al., §9) over the same canvas/inspector | reads spend ledger, limits, guardrails, anomaly feed and traces; drafts policy proposals (rate limit, freeze, guardrail change); triage-assist (classify + route) | never applies its own limits/guardrails, never freezes itself, never closes its own anomalies (AC-AG-003 REJECT-SELF — affordance hidden + service fail-closed); never sees secrets/credentials; unpermitted tools invisible (fail-closed) |
| Human-driven | Spend ledger, Rate-limits card, Guardrails card, Anomaly feed (`Triage` / `Cerrar`), Tool-call trace inspector, tool-sheet (Freeze agent · Set rate limit · Edit guardrails · Open trace · Close anomaly) | edits rate limits + quotas + budgets, edits guardrail policies, freezes/limits agents, closes anomalies, approves/rejects agent proposals, undoes (undo = new receipt) | every mutation writes a receipt; policy-store outage blocks all mutations fail-closed; a human decision on an agent-drafted proposal is still gated in Approvals (14) |

**Where the lanes meet:** (1) **proposals, not self-service** — an agent-issued rate-limit/freeze/
guardrail change arrives as `pending-approval` in the shared inbox ("drafted by agent · REJECT-SELF")
and the proposing agent's approve affordance is absent (AC-AG-003); (2) **the same trace** — the tool
call the agent shows in chat is the trace row the human inspects, with the same verdict + receipt
link; (3) **shared receipts** — human policy edits, agent proposals and anomaly closures all land in
the one receipts ledger (15) with actor typed (human/agent), `audit_id`, before/after. Secrets never
appear in either lane. Model identity is never a surface: spend rows read **LLM (configurable,
System Settings)** (VOY-UIUX-D-02).

### 1.2 Requirement register (shall)

| ID | Requirement (shall) | AC |
|---|---|---|
| VOY-24-001 | The spend ledger shall render per-LLM (configurable, System Settings) / per-agent / per-MCP-tool tokens, cost and budget bars, and shall never name a model brand | AC-24-001 |
| VOY-24-002 | The rate-limit + quota surface shall render per-agent limits (calls/min, burst, tokens/day) and enforce over-quota **fail-closed** DENY + receipt | AC-24-002 |
| VOY-24-003 | Guardrail policies shall render allow/deny tool classes and egress rules; a denied class is refused **fail-closed** with zero result leakage | AC-24-003 |
| VOY-24-004 | The on-behalf-of matrix shall show which agent acts as which principal under user-level permissions, and shall refuse agent→admin escalation fail-closed | AC-24-004 |
| VOY-24-005 | The **standing** (always-on runtime) anomaly feed shall render prompt-injection · jailbreak · unusual-access detections with severity + triage actions; anomaly closure is **human-only** | AC-24-005 |
| VOY-24-006 | The tool-call trace viewer shall render every MCP call through the ONE shared read-only trace-row component (O-06, §1.3): verdict, on-behalf-of principal, tokens/cost and receipt link | AC-24-006 |
| VOY-24-007 | The system-of-record catalog shall list agents, MCP servers and tools with policy classes and charter versions, and shall display **durable/parked runs** as a first-class `awaiting signal` state (never silently queued) | AC-24-007 |
| VOY-24-008 | Freeze / rate-limit / guardrail edit / anomaly closure shall be **human-only**; the agent lane may read and propose only and never touches its own guardrails, limits or anomalies (AC-AG-003 REJECT-SELF) | AC-24-008 |
| VOY-24-009 | Every policy mutation and closure shall write a receipt with `audit_id` + before/after; undo shall be a new receipt (forward-only) | AC-24-009 |
| VOY-24-010 | Policy-store outage shall render the degraded fail-closed banner and disable every mutation button | AC-24-010 |
| VOY-24-011 | JWT↔`X-Tenant-ID` mismatch shall render the hard 403 denial card with request id | AC-24-011 |
| VOY-24-012 | A dropped live channel shall set the `Offline` badge and disable mutating controls while keeping the last trace readable and timestamped | AC-24-012 |
| VOY-24-013 | This spend ledger shall be the ONE agent/LLM-dimension spend truth (O-07): `01`/`00` KPIs and `12` spend charts read it; no surface composes an independent spend number | AC-24-013 |
| VOY-24-014 | Budget enforcement shall match the vendor bar and exceed it: **block-usage** (over-budget dispatch is DENY'd fail-closed, never just alarmed), webhook/email actions, shared + per-user thresholds (must-match) **and per-agent budgets** (exceed — no studied vendor ships per-agent) | AC-24-014 |
| VOY-24-015 | Every trace row shall carry **trace→data-version lineage**: a link from the call to the data version(s) it read or wrote (lineage edge), so a verdict is followable to the exact dataset state | AC-24-015 |

### 1.3 Shared component — tool-call / policy trace row (O-06 · spec of record)

ONE shared **read-only** component, specified here and embedded by `00`/`01`/`07` (and rendered
natively here): no screen renders a trace row of its own. Per-call row schema — four fields, always
all four, never a subset:

| Field | Content | Honesty rule |
|---|---|---|
| `verdict` | `ALLOW` / `DENY` / `ASK` + the policy ref that decided (e.g. `política ABAC r-4`) | verdict is the service's; the UI never invents a PASS on a DENY (N-02) |
| `on-behalf-of` | the principal the agent acted as (user-level permissions) | `any agent → admin principal` renders DENY |
| `tokens / cost` | tokens and cost of the call | per-tool cost attribution is `spec-only · gap` until billing telemetry exists — never an estimate as measured |
| `receipt link` | `r-8851 → ledger 15` | a denied call has no receipt (the tool never ran) and shows zero result leakage |

The component is read-only in every host (no inline editing, no inline decision), fully
keyboard-navigable, and identical in both lanes. **Trace→data-version lineage (VOY-24-015):** each
row deep-links the data version(s) the call read or wrote, so any verdict is followable to the exact
dataset state.

## 2. High-fidelity annotated mock (from `24-agent-ops.html`, abridged)

```
┌───────────────────────────────────────────────────────────────────────────┐
│ TOPBAR · 3 pane-toggles · Inbox bell · userchip "María Ruiz · Admin"       │
├──────────────┬─────────────────────────────────────────┬──────────────────┤
│ B SHELL NAV  │ C CANVAS                                │ I INSPECTOR      │
│  Agents & ◄  │ KPIs · 182.40 USD/mes · 3 open anomalies│ · tool-call trace│
│  MCP active  │  · 60/min rate limit · 100% on-behalf-of │ call-7741        │
│              │ D Spend ledger · LLM/agent/MCP + bars   │  voyant.sql      │
│              │ E Rate limits · quotas · fail-closed    │  verdict ALLOW   │
│              │ F Guardrails allow/deny/egress + kill   │  receipt r-8851  │
│              │ G Anomaly feed [Triage][Cerrar] ×3      │ On-behalf-of     │
│              │ H System of record agents · MCP · tools │  yq-ops→maría ON │
├──────────────┴─────────────────────────────────────────┴──────────────────┤
│ J TOOL-SHEET · Tools · Agent Ops: [Freeze agent] [Set rate limit]         │
│    [Edit guardrails] [Open trace] [Close anomaly]                         │
│ K OVERLAYS · YACHAQ.AI chat (voyant.ops.spend + RECEIPT) · Inbox           │
└───────────────────────────────────────────────────────────────────────────┘
```

## 3. Layout regions (→ tokens, by name only)

| Region | Purpose | Geometry / tokens |
|---|---|---|
| A Topbar | Title + mono subtitle, 3 pane-toggles, Inbox bell, userchip | `layout.content-padding`, `theme.light.surface-elevated`, `zIndex.sticky` |
| B Shell nav | Global nav, `Agents & MCP` active (canon block from `20`/`22`) | `layout.sidebar-width` (240px) / `layout.sidebar-collapsed` (64px), `theme.light.surface-sidebar` |
| C Canvas | KPI strip + five module sections | `layout.content-max`, `theme.light.surface-card`, `radius.lg` cards |
| D Spend ledger | per-LLM/agent/tool cost rows + `bar` budget fills | `theme.light.brand-tint` bars, `typography.family.mono` values |
| E Rate limits | policy kv rows + DUAL-DRIVE receipt | `theme.light.surface-card`, `spacing.2` |
| F Guardrails | allow/deny/egress + kill switch + REJECT-SELF receipt | `theme.light.danger-text` on deny rows (icon + text) |
| G Anomaly feed | severity rows + `Triage` / `Cerrar` | `layout.table-row-height` (40px), `indicator danger/warn` icon+text |
| H System of record | agents · MCP servers · tools catalog rows | `typography.family.mono` names |
| I Inspector | tool-call trace + on-behalf-of matrix | `layout.detail-panel-width` (400px) → 48px, `theme.light.surface-input` |
| J Tool-sheet | 5 screen tools (same tools the agent drives via J4) | bottom sheet, `shadow.glass`, `radius.lg` |
| K Overlays | YACHAQ.AI chat + shared Inbox | `zIndex.modal`, `role="dialog"` pattern |

## 4. Buttons & controls (button-label parity with the mockup)

| Control | Class | Behavior |
|---|---|---|
| `Triage` (anomaly row ×3) | primary xs | Classify + route the detection (`anom-118` prompt-injection HIGH · `anom-117` jailbreak MED · `anom-115` unusual access MED) → triage receipt; does **not** close the anomaly |
| `Cerrar` (anomaly row ×3) | ghost xs | Close the anomaly — **human-only**; hidden (not disabled) for the detecting agent (AC-AG-003) and refused fail-closed API-side |
| `Freeze agent` (tool-sheet) | sm | Freeze one agent — sessions paused, grants held (J5) — **human-only**; invokes `07`'s single suspend command id (O-02, one receipt id); agent-issued call refused with denial receipt. No freeze-all control exists here — the frozen state is a read-only pill fed by `01` (O-01) |
| `Set rate limit` (tool-sheet) | sm | Edit calls/min · burst · tokens/day per agent — **human-only** policy mutation → receipt + approval item |
| `Edit guardrails` (tool-sheet) | sm | Edit allow/deny tool classes + egress — **human-only**; the agent never edits its own guardrails (REJECT-SELF) |
| `Open trace` (tool-sheet) | sm | Open the tool-call trace viewer in the inspector (call-7741 class) with verdict + receipt link |
| `Close anomaly` (tool-sheet) | sm | Same gate as row `Cerrar` — **human-only**, REJECT-SELF for the detecting agent |
| `Menú` / `Inspector` / `YACHAQ.AI` (topbar) | pane toggles | Collapse/expand shell nav, detail panel, chat (shell law `00`) |
| `Inbox` bell (aria-label `Inbox`) | icon button | Opens the shared inbox overlay (parity `14`) |
| Chat/inbox shared controls | overlay window | `js-min` · `js-max` · `js-close` window controls; inbox rows `Approve` / `Reject` / `Open`; composer input + `arrow_upward` send; `YACHAQ.AI` floating action button (aria-label `YACHAQ.AI`) |
| Sidebar/detail `pane-collapse` | icon buttons | `js-side` / `js-detail` collapse (shell canon) |

## 5. Forms & fields

**Rate-limit policy** (edited via `Set rate limit`): `rate-limit` `60 calls/min por agente · burst 20` ·
`quota tokens` `250K/día por agente · 2M/día tenant` · `budget` `acme-prod · 182.40 / 300 USD mes` ·
`sobre-cuota` `fail-closed · DENY + recibo · nunca degrade`. Budget is per tenant + purpose (parity
`20 §5`); every field is validated as a positive integer; over-quota behavior is not configurable —
it is fail-closed by law.

**Guardrail policy** (via `Edit guardrails`): `allow tool classes` `read · query · extract` · `deny
tool classes` `destructive · delete · secrets · fail-closed` · `egress` `solo *.acme.ec · resto DENY
+ auditoría` · `kill switch` `Freeze all · segundos · reversible · human-only` (read-only policy row:
the freeze *control* is `01`'s ONE command id — this screen renders the frozen state as a **read-only
pill**, O-01). Egress patterns are
host globs; a call whose egress host is not matched is DENY'd at the gateway with zero result
leakage (`09 §1`).

**Inspector · tool-call trace (call-7741 · voyant.sql):** `agent` `yachaq-ops · session s-914` ·
`on-behalf-of` `maría.ruiz · user-level permissions` · `verdict` `ALLOW · política ABAC r-4` ·
`tokens / cost` `18.2K tokens · 0.14 USD` · `receipt` `r-8851 → ledger 15`.
**On-behalf-of matrix rows:** `yachaq-ops → maría.ruiz (Admin)` ON · `explorador-01 → svc-extract`
ON (service principal, "sin secretos en UI") · `any agent → admin principal` DENY ("prohibido ·
fail-closed"). **Anomaly row schema:** id · class (prompt-injection / jailbreak / acceso inusual) ·
actor · tool-call · severity · evidence line · triage state.
**Receipt note (quoted):** "cada tool-call con veredicto + recibo · cerrar anomalías o editar
guardrails es humano · undo = nuevo recibo".

## 6. State matrix

| State | Rendering rule |
|---|---|
| **empty** | Editorial voice (`typography.family.editorial`, italic): anomaly feed "Sin anomalías abiertas · el feed se llena desde el detector en runtime"; never fabricate detections. Empty catalog means *no registered agents* — explain, never imply healthy-by-default |
| **loading** | Skeleton rows (`theme.light.surface-card-hover`, `motion.duration.slow` shimmer) + `aria-live="polite"`; budget bars render after data, never animated to fake values |
| **denied (403/401)** | Hard denial card: reason (`execute:tool:…` / tenant binding), request id, "no data shown". JWT↔`X-Tenant-ID` mismatch → 403 card citing `tenant-binding` (VOY-24-011) |
| **error / degraded (policy-store down)** | Fail-closed banner `theme.light.warning-bg`: "Governance unavailable — freezes, limits and closures are denied". Every mutating button disabled; no optimistic policy renders (VOY-24-010) |
| **partial-data** | Cost attribution rows carry `spec-only · gap` where per-tool billing telemetry is absent (§10); stale traces carry `stale` badge + fetch time |
| **pending-approval** | Agent-drafted policy proposals carry `pending-approval` chip + Approvals (14) link; timeout returns them `expired` — never auto-applied |
| **conflict** | Two humans editing one policy → conflict banner with both revisions; agent proposals during human edits become a new revision, never clobber. Undo = new receipt |
| **offline** | Live channel drop → `Offline` badge within `motion.duration.slow`, mutations disabled, last trace labeled with capture time; retries `motion.duration.deliberate` |
| **long-text / i18n** | ES-EC/EN strings wrap at `spacing.4`; tool names mono + truncate with full value on focus; locale timestamps (`14:32:08 UTC`); German-length labels wrap, never clip |

**Anomaly lifecycle (pills):** `detected` (run stopped fail-closed) → `triaged` (`Triage`) →
`pending-approval` (proposal) → `closed` (human `Cerrar`/`Close anomaly`) with a closure receipt.
Nothing auto-closes; a detection the agent surfaced stays open until a human closes it.

## 7. Permission & tenant matrix

| Action | Tenant admin | Security lead | Auditor | Agent (API principal) |
|---|---|---|---|---|
| Read spend / limits / guardrails / feed / traces | ✔ | ✔ | ✔ read-only | ✔ granted `voyant.ops.*` only |
| `Triage` | ✔ | ✔ | ✖ | ✔ triage-assist only (classify + route) |
| `Cerrar` / `Close anomaly` | ✔ | ✔ | ✖ | ✖ **never its own** (AC-AG-003) — hidden + refused |
| `Set rate limit` / `Edit guardrails` | ✔ **human-only** | ✔ | ✖ | ✖ propose only (`pending-approval`) |
| `Freeze agent` (launches `07`'s suspend command id, O-02) / frozen-state pill (read-only, O-01) | ✔ **human-only** | ✔ | ✖ | ✖ propose only |
| On-behalf-of grant changes | ✔ (via 07 Grant Studio) | ✔ request | ✖ | ✖ never self-grant |
| Bind credentials / secrets anywhere | **human-only** (`09 §6`) | ✖ | ✖ | ✖ never sees secrets |

Tenant rule: every route is tenant-scoped (`X-Tenant-ID` bound to JWT; mismatch 403). Cross-tenant
agent ids → 404/403, never a leak.

## 8. AGENT CONTRACT (this screen)

- **Tools invocable here (via `POST /mcp-gateway/tools/call`):** `voyant.ops.spend`,
  `voyant.ops.anomalies.list`, `voyant.ops.trace.get`, `voyant.ops.policy.propose` `[unverified]`
  registry spellings — pinned at implementation from `GET /mcp-gateway/tools/list` (the verified
  spine is the 80-tool catalog in `apps/mcp/tools_*.py`, `07 §9`; the benchmark register line
  "82 tools" is `[unverified]` — §10). Unpermitted tools are **invisible** (fail-closed).
- **Powers:** read spend/limits/guardrails/feed/traces; draft policy proposals (rate limit, freeze,
  guardrail change); classify and route anomalies; explain a trace in chat with the same receipt
  link the human sees.
- **Limits (normative):** the agent never applies its own rate limits, guardrail edits or freezes;
  it never closes its own anomalies; it never grants itself on-behalf-of principals; it never
  claims a detection as resolved. DENY is terminal per call (no silent retry).
- **REJECT-SELF (AC-AG-003):** enforced twice — the `Cerrar` / `Close anomaly` / `Freeze agent` /
  `Set rate limit` / `Edit guardrails` affordances are hidden for the acting agent **and** the
  service refuses the calls fail-closed with a denial receipt. Guardrail edits, rate limits, freeze
  and anomaly closure are **human-only**.
- **Receipts:** every gateway invocation returns `audit_id`; every proposal, triage, closure and
  policy edit writes a receipt + lineage edge into ledger (15); denied calls emit no lineage (the
  tool never ran). Undo = a **new** receipt (forward-only). Secrets never appear in tool results.

## 9. API bindings (honest — no module API exists today)

| Mount | Routes | Status | Used by |
|---|---|---|---|
| `/mcp-gateway` | GET `/tools/list` · POST `/tools/call` | `live` (`07 §10`) | All agent-lane reads/proposals; each call returns `required_permission`/`policy_refs`/`audit_id` |
| `/approvals` | GET `""` `/history` `/rules`; PUT `/{id}/approve|reject` | `live` (`07 §10`) | Policy-proposal gate (REJECT-SELF enforced here) |
| `/governance` | `security-policies` · `abac-policies` · `abac/evaluate` et al. | `live` (`07 §10`) | Verdict source for trace rows (`ALLOW · política ABAC r-4`) |
| Agent Ops module (spend ledger, rate limits, guardrails, anomaly feed, trace, freeze) | — | **`spec-only · gap` — no backend API for this module** (UI/REST surfaces; unchanged) · **enforcement core `live` 2026-12-16** (PLAN-M3-03) | All module surfaces; route shapes `[inferred]` at implementation. **RESOLVED 2026-12-16 (enforcement core only):** `apps/agent_ops/models.py` (LimitPolicy · SpendEntry · RateBucket) + `apps/agent_ops/limits_gate.py::evaluate_limits` are live at `apps/mcp/gateway.py::invoke_tool` (tests `tests/agent_ops/`, `tests/mcp_tools/test_gateway_limits.py`); anomaly feed · trace · freeze remain `spec-only · gap` and no module REST route ships |
| Runtime anomaly detector (prompt-injection / jailbreak / unusual access) | — | **`spec-only · gap`** — register confirms "no runtime anomaly detection" | Anomaly feed rows (VOY-24-005) |
| WS live channel (feed/traces) | — | `spec-only · gap` (mockup shows no WS label) | Offline/partial states §6 |

**Gap register (honest):** every module route is `spec-only · gap`; the spend numbers in the mockup
are illustrative — no billing telemetry exists (`spec-only · gap` per-tool cost attribution). The
only `live` spine used here is the verified MCP gateway + approvals + governance per `07 §10`.

## 10. Honesty register

| Claim | Marker | Truth |
|---|---|---|
| Spend ledger values (182.40 USD/mes, 84.20 USD…) | `spec-only · gap` | Illustrative mock data; no billing/spend telemetry exists |
| Anomaly detections (anom-115/117/118) | `spec-only · gap` | No runtime detector exists ("no runtime anomaly detection", §2.1a); rows render spec'd detections `[inferred]` |
| Tool-call trace verdicts | `partial` | Verdicts derive from live `/governance/abac/evaluate` semantics; per-call cost attribution `spec-only · gap` |
| "80 tools verificados" | `live` (`07 §9`) | 80 registered tools in `apps/mcp/tools_*.py`; the §2.1a register line "82 tools" is `[unverified]` — reconcile at implementation |
| Rate limits, quotas, budgets, guardrails UI | `spec-only · gap` (UI/REST) · enforcement `live` | **RESOLVED 2026-12-16 (PLAN-M3-03) — enforcement only:** the ONE limits gate `apps/agent_ops/limits_gate.py::evaluate_limits` enforces rate (`calls/min` · `burst` token bucket), spend (`tokens/day` · budget USD block-usage) and guardrails (tool-class deny/allow + egress host globs) fail-closed with a DENIAL receipt at the ONE dispatch point `apps/mcp/gateway.py::invoke_tool` — tests `tests/agent_ops/test_limits_gate.py` + `tests/mcp_tools/test_gateway_limits.py` (each limit class blocks + receipt, at-or-below allows, alarm-only ≠ enforcement). Pre-fix record (kept verbatim): "Over-quota enforcement is fail-closed **by law**, but no dispatcher enforces it yet (\"enforcement = fail-closed spec\", §2.1)" — that sentence is now false for enforcement; the policy-editing **UI/REST surface stays `spec-only · gap`** |
| On-behalf-of matrix | `spec-only · gap` over live grants | Grant enforcement is live (`07`); the ops-matrix view is new |

## 11. Benchmark traceability + why-we-differ

| Requirement ID | Screen surface | Benchmark anchor | Why we differ |
|---|---|---|---|
| VOY-24-001 | Spend ledger per LLM/agent/tool | `research/leading-systems-benchmark.md` §2.1a Unity Gateway: "control plane for access, security and cost across models, agents, MCPs, tools and coding agents"; rate limits — register status `partial — MCP gateway live (82 tools, permission-gated); no per-model/agent cost + rate-limit plane` | Ours names the model only as **LLM (configurable, System Settings)** (VOY-UIUX-D-02) — cost is governed without a brand dependency |
| VOY-24-002/003 | Rate limits · quotas · guardrails | §2.1 "Budgets & cluster policies" — `partial — 12 cost ops + quotas; enforcement = fail-closed spec` (action: enforce budget policy at dispatch — **DONE 2026-12-16**, PLAN-M3-03: budget policy is enforced block-usage at dispatch by `apps/agent_ops/limits_gate.py::evaluate_limits`, tests `tests/agent_ops/test_limits_gate.py::TestSpendLimits`) | Over-quota and denied-class behavior is **fail-closed** by law with a denial receipt — never degrade |
| VOY-24-005 | Anomaly feed + triage | §2.1a AI governance class: "detect anomalies like prompt injection, jailbreaks or unusual access patterns in real time"; on-behalf-of access; system of record incl. MCP servers — register `partial — 09 policies + receipts + REJECT-SELF; no runtime anomaly detection` | Detections are governed objects: severity + triage + **human-only closure**, and the detecting agent can never close its own anomaly |
| VOY-24-006 | Tool-call trace viewer | `08-PALANTIR-BENCHMARK.md` §8 must-clone **#14** session debugging timeline (events, raw context, trace, logs) — CLONE | Every call carries verdict + `audit_id` + receipt link; denied calls show zero result leakage |
| VOY-24-007/008 | System of record + on-behalf-of | §8 must-clone **#15** access grants + request-access + Approvals inbox, **#18** Audit Explorer w/ self-logged searches — CLONE+AGENTIC | Proposals route to the shared approvals inbox; REJECT-SELF enforced twice (hidden affordance + fail-closed service) |

**Where Voyant exceeds** (register, §2.1a framing correction — honest): "Voyant's exceeds remain
real (CRUCIBLE pre-activation gate, REJECT-SELF, forward-only receipts + undo, cell-level
sovereignty/DSR) but the competitive axis is now the agent-governance layer". This screen is exactly
that axis: anomaly → triage → trace → receipt is a closed, auditable loop, and every control-plane
mutation is human-only with undo-by-new-receipt — Unity Gateway meters and limits; Voyant also
governs who may change the limits and proves it in the ledger.

## 12. Flows — `VOY-DESIGN-10` J4/J5 + Mermaid

**(a) COMPLETE ACTION FLOWCHART** — every module action, fail-closed + human-only gates labeled:

```mermaid
flowchart TD
  T1[Triage button - classify + route anomaly] --> TR[Triage receipt - ledger 15]
  T2[Cerrar button - close anomaly] --> G1{Closing actor is the detecting agent}
  G1 -->|yes| RS[REJECT-SELF - affordance hidden + service refuses fail-closed]
  G1 -->|no - human| CL[Anomaly closed + closure receipt]
  T3[Close anomaly tool chip - same gate as Cerrar] --> G1
  T4[Freeze agent tool chip] --> G2{Actor is human - human-only gate}
  G2 -->|agent| PP[Proposal pending-approval - no self-freeze]
  G2 -->|human| FZ[Agent frozen - sessions paused + grants held]
  T5[Set rate limit tool chip] --> G2
  T6[Edit guardrails tool chip] --> G3{Actor is the guarded agent itself}
  G3 -->|yes| RS
  G3 -->|no - human| GP[Guardrail policy updated + receipt]
  T7[Open trace tool chip] --> TV[Trace viewer - verdict + receipt link]
  A1[Agent reads spend + anomalies via MCP gateway] --> AP[Policy proposal drafted]
  AP --> G2
  PP --> IN[Inbox item - REJECT-SELF on requester]
  IN -->|reject| RJ[Proposal refused - receipt kept]
  IN -->|approve - never the requester| FZ
  FZ --> LED[Receipts ledger 15 - audit_id + before/after]
  GP --> LED
  CL --> LED
  TR --> LED
  RJ --> LED
  RS --> LED
  PS{Policy store reachable} -.->|no - fail-closed| DN[All mutations denied + degraded banner]
  DN --> LED
  LED --> UN[Undo = new receipt - forward-only]
```

- Lane rule (J4/J5): anomaly detected → run stopped fail-closed → triage → proposal or direct human
  action → **human-only** close/freeze/limit/guardrail gates → receipts. REJECT-SELF branches are
  fail-closed and emit a denial receipt.

**(b) AGENT-LANE** (YACHAQ.AI explains the spend spike and proposes limits):

```mermaid
sequenceDiagram
  participant H as Human - tenant admin
  participant A as YACHAQ.AI agent
  participant G as MCP gateway
  participant O as Agent Ops service
  participant R as Receipts ledger 15
  H->>A: ¿Por qué subió el spend de yachaq-ops
  A->>G: voyant.ops.spend + voyant.ops.anomalies.list
  G-->>A: 84.20 USD - anom-118 prompt-injection HIGH + audit_id
  A->>O: propose rate-limit 40 calls/min + freeze explorador-01
  O-->>A: proposal pending-approval - REJECT-SELF applies
  Note over A,H: REJECT-SELF — the agent never applies its own limits nor closes its own anomalies AC-AG-003
  H->>O: Set rate limit + Freeze agent - human decides
  O->>R: policy.changed + freeze receipts - undo = new receipt
```

**(c) HUMAN-LANE** (parity: same policy artifacts + receipts, actor differs):

```mermaid
sequenceDiagram
  participant H as Human - security lead
  participant UI as Screen 24
  participant G as governance + MCP gateway
  participant R as Receipts ledger 15
  H->>UI: Triage anom-118 - prompt-injection en scrape.fetch
  UI->>G: trace call-7741 - verdict + policy refs
  G-->>UI: ALLOW before payload - injection blocked fail-closed
  H->>UI: Edit guardrails - deny secrets + egress *.acme.ec
  H->>UI: Cerrar anomalía - human-only
  UI->>R: triage + guardrail + closure receipts - identical shape to agent lane
  H->>UI: Undo available - new receipt only - forward-only
```

## 13. Accessibility (WCAG 2.2 AA · EN 301 549)

- Focus ring: `border.width.focus-ring` (2px) `theme.light.border-focus` + 2px offset, always
  visible (2.4.7); anomaly rows, inspector and tool-sheet reachable in §3 order.
- Color never the only signal (1.4.1): severity and verdict pills are icon + label + text (`HIGH` /
  `MED` / `DENY` as words); budget bars carry numeric percentages as text.
- Contrast AA on both themes (`theme.light.brand-text` / `theme.dark.brand-text` for accent text).
- Live regions: new detections announce via `role="alert"` when HIGH; triage/closure outcomes via
  `aria-live="polite"`; policy mutations announce before/after.
- Icon-only controls (inbox bell, chat fab, pane-collapse) carry aria-labels (`Inbox`, `YACHAQ.AI`).
- Motion: `motion.duration.*`; `prefers-reduced-motion: reduce` → `motion.duration.reduced` (2.3.3).
- Targets ≥24×24 CSS px on `Triage` / `Cerrar` / tool chips (2.5.8).
- Errors identified + described in text (3.3.1/3.3.3): refused mutations state cause + next action
  ("REJECT-SELF · la política la aprueba un humano") inline.

## 14. Telemetry + acceptance criteria

Telemetry (to `/alerting` + audit): `agentops.spend.viewed`, `agentops.policy.rate_limit.proposed|changed`,
`agentops.policy.guardrails.proposed|changed`, `agentops.freeze.requested|applied`, `agentops.anomaly.detected|triaged|closed`,
`agentops.anomaly.reject_self`, `agentops.trace.opened`, `agentops.budget.threshold_reached`,
`policy_store.unavailable`. Every event carries tenant, actor (human/agent), `audit_id`, and never a
model brand string.

| AC | Statement |
|---|---|
| AC-24-001 | The spend ledger renders per-LLM (configurable, System Settings) / per-agent / per-MCP-tool tokens, cost and budget bars; scanning the screen yields zero model-brand strings (VOY-UIUX-D-02). |
| AC-24-002 | The rate-limit surface renders calls/min, burst and tokens/day per agent and an over-quota call is DENY'd fail-closed with a receipt — never degraded service. |
| AC-24-003 | Guardrail rows render allow/deny tool classes + egress; a denied class or non-matching egress host is refused at the gateway with zero result leakage. |
| AC-24-004 | The on-behalf-of matrix shows agent→principal rows under user-level permissions, and `any agent → admin principal` renders DENY fail-closed. |
| AC-24-005 | The standing anomaly feed renders prompt-injection / jailbreak / unusual-access detections with severity + `Triage`; `Cerrar` / `Close anomaly` are human-only and the detecting agent sees no close affordance. |
| AC-24-006 | The trace viewer renders every MCP call through the ONE shared read-only trace-row component (O-06, §1.3) — verdict + policy ref, on-behalf-of principal, tokens/cost and receipt link (`r-8851 → ledger 15`) — with the same four fields on every embedding screen. |
| AC-24-007 | The system-of-record catalog lists agents, MCP servers and tools with policy classes and charter versions (`80 tools verificados`, §10), and durable/parked runs render `awaiting signal` as a first-class state — never silently queued. |
| AC-24-008 | Freeze / rate-limit / guardrail edit / anomaly closure are human-only; the agent lane proposes only, and REJECT-SELF is enforced twice — affordance hidden AND service fail-closed with a denial receipt (AC-AG-003). |
| AC-24-009 | Every policy mutation and closure writes a receipt with `audit_id` + before/after to ledger 15, and undo is a new receipt (forward-only). |
| AC-24-010 | Policy-store outage renders the degraded fail-closed banner and disables every mutating button; no optimistic policy render occurs. |
| AC-24-011 | JWT↔`X-Tenant-ID` mismatch renders the hard 403 denial card with reason + request id and shows no data. |
| AC-24-012 | A dropped live channel sets the `Offline` badge within `motion.duration.slow`, disables mutations, and keeps the last trace readable with its capture timestamp. |
| AC-24-013 | Every spend figure on `01`/`00` KPIs and `12` spend charts traces to this ledger (O-07); any surface without a ledger read renders `unavailable` — no independently composed spend number exists. |
| AC-24-014 | Over-budget dispatch is DENY'd fail-closed (block-usage, with receipt) — never merely alarmed; thresholds render shared + per-user (must-match) and per-agent (exceed) with webhook/email actions; an agent never mutes its own budget alarm (G-14). |
| AC-24-015 | Every trace row links to the data version(s) its call read or wrote (trace→data-version lineage) and the link resolves to the lineage edge in ledger 15. |
