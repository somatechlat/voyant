# VOY-DESIGN-SCREENS-14 — Approvals Inbox (HITL Command / Trust Engine)

**Compliance:** ISO/IEC/IEEE 29148:2018 · ISO 9241-11 · ISO 9241-210 · ISO/IEC 25010:2023 · WCAG 2.2 AA
**Status:** Tier P0. UI **live (v1)** — `dashboard/src/views/view-approvals.ts` (route `/admin/approvals`) — and API **live** (`apps/approvals/api.py`, `apps/approvals/services.py`). Diff preview, blast radius, lineage impact, policy trace, Amend, batch-rule-from-item and keyboard triage are `spec-only` compositions over live parts (evidence §10). No invented endpoints.
**Implements:** `docs/design/09-AGENTIC-ADMIN.md` §4 (read first) · parity `08-PALANTIR-BENCHMARK.md` §7 · flow `10-FLOWS.md` J2 (and J5 kill approvals).
**ID scheme:** `VOY-UIUX-F-14-<nn>`; acceptance criteria `AC-14-<nnn>`.

---

## 1. The one-screen thesis

> Every pending decision in the system — grants, transactions, connector mints, destructive actions — is **one queue**, and every item answers four questions before a human thumb moves: **What changes (diff)? How far does it reach (blast radius)? What does it touch downstream (lineage)? Why did policy pause here (trace)?** (`09` §4: "Each item: diff preview + blast radius + lineage impact + policy trace".)

This is the trust engine of the agentic console: agents propose, policy routes, humans decide, receipts land (`screens/15`). The shipped v1 view already implements the queue skeleton — tabs Requests/Rules/History, summary cards, status filter, detail drawer with metadata, Approve/Reject with reason, rule creation (`view-approvals.ts`). This spec layers the decision payload and triage ergonomics on that skeleton.

## 2. Purpose & user stories

1. *As a* principal, I see every decision awaiting a human in a single inbox — grant requests, agent transactions, connector mints, destructive cascades — sorted by blast radius and age.
2. *As an* approver, before approving `voyant.ontology.actions.execute` on `orders 1000-1099`, I read the before/after diff, the count of downstream objects it will dirty, and the exact policy rule that held it.
3. *As an* approver, I reject with a reason and the requester (human or agent) receives the rejection as an audited receipt (`10-FLOWS.md` J2).
4. *As a* tenant admin, I promote repeated judgment into policy: "auto-allow `action_execution` with `max_risk_score ≤ 3` on stage `staging`" — and the rule shows itself as a standing item in the queue's Rules tab.
5. *As an* incident commander, I triage by keyboard: next, approve, reject, amend — without touching the mouse — and every keystroke is an auditable decision.

### 2.1 DUAL-DRIVE (VOY-UIUX-D-01) — agent lane / human lane / meeting points

| Lane | Surface on this screen | Powers | Limits |
|---|---|---|---|
| Agent-driven | Agent rail (explains items only) + gateway proposals — LLM (configurable, System Settings): `voyant.ontology.actions.execute` (canonical transaction, records `ActionExecution` with `previous_values`), `voyant.ontology.objects.update`, `voyant.ontology.links.create|delete`, `voyant.quotas.set_tier`, `voyant.discovery.services.register` drafts | creates queue items (grants, transactions, connector mints, destructive cascades); receives `approval.created|approved|rejected` events and acts on outcomes only | **never approves its own request — REJECT-SELF (AC-AG-003)**: Approve/Reject/Amend are not in the gateway catalog and must never be added; never edits its own pending item's metadata; never authors `auto_approve_conditions` rules (policy authoring is human); unpermitted tools invisible (fail-closed) |
| Human-driven | Queue column (C) + decision canvas (D–J) + tool-sheet: `Approve`, `Reject`, `Amend`, `Create Rule`, auto-allow-from-pattern, bulk approve, typed delete confirm | decide every item with the four payloads (diff, blast radius, lineage impact, policy trace); promote repeated judgment into standing rules; kill/undo downstream (J5) | decision buttons render only when `write:approvals` AND `requester_id ≠ subject` AND policy is verifiable; multi-approver is **not** functional (`required_approvers_count` stores 1 today) and must never be displayed as such |

**Where the lanes meet:** this screen **is** the meeting point — one queue where agent-drafted and
human-drafted items converge on the identical item payload (diff + blast radius + lineage + policy trace).
(1) **approval gate** — the human decision is the only path to execution, and REJECT-SELF is enforced twice
over: the affordance is hidden when `requester_id == subject` **and** the API must refuse — a **REQUIRED
implementation item (T-05, G-10 class):** the service-side guard is absent today
(`apps/approvals/services.py:109-166` compares no requester) and is **never claimed "enforced API-side"
as current fact**; (2) **shared receipts** — both lanes' decisions
write the same receipt shape (decision + reason + before/after + trace) into the one ledger (screen 15).

**Ownership (adjudication 2026-12-16):** **O-11 — this screen is the sole approvals queue of record.**
`Approve`/`Reject`/`Amend` live here and nowhere else; screens 16/17 render read-only `pending` chips with
deep links to the same item, and the 00 rail is an in-context view of the SAME item id — never a second
decision surface. **O-12 — `Amend` semantics are owned here:** composite = reject-with-reason + re-request
(one receipt pair), and 02/04/05/19 present the same composite.

## 3. High-fidelity annotated ASCII mock

```
┌─────────────────────────────────────────────────────────────────────────────────────────┐
│ A: SHELL NAV │ B: AGENT RAIL (context: "explain this approval" — never acts on it)        │
├────────────────────┬────────────────────────────────────────────────────────────────────┤
│ C: QUEUE COLUMN    │ D: DECISION CANVAS                                                  │
│ [Requests][Rules]  │ ┌────────────────────────────────────────────────────────────────┐  │
│  [History]         │ │ E: ITEM HEADER  action_execution · orders 1000-1099            │  │
│ status ▾ pending   │ │   agent:svc-ingest · 14m ago · risk 3 · expires in 9h          │  │
│ [j/k] move [a] appr│ ├────────────────────────────────────────────────────────────────┤  │
│ ┌────────────────┐ │ │ F: DIFF PREVIEW (before → after)                               │  │
│ │▸ orders 10…  14m│ │ │   status:  "open"  →  "cancelled"          (sangre text)      │  │
│ │▸ grant: exc…  2h│ │ │   refund:   —      →  1240.50 USD                             │  │
│ │ ▸ connector… 3h │ │ │   [ toggle unified/split ]  2 fields changed                  │  │
│ │ ▸ DELETE ag… 5h │ │ ├────────────────────────────────────────────────────────────────┤  │
│ └────────────────┘ │ │ G: BLAST RADIUS        H: LINEAGE IMPACT                       │  │
│ sort: age|risk|type│ │  ● 1,000 objects       orders ──▶ invoices ──▶ reports.q3      │  │
│ [bulk: select all] │ │  ● 2 downstream jobs   (3 downstream nodes, 1 materialized)    │  │
│                    │ │  ● 1 SLA breach risk   [ open lineage graph ]                  │  │
│ S: SUMMARY CARDS   │ ├────────────────────────────────────────────────────────────────┤  │
│  Pending  Approved │ │ I: POLICY TRACE (ordered, verbatim)                            │  │
│  Rejected Total    │ │  1 rules  ✓ auto-approve rule "staging-lowrisk" — NOT matched  │  │
│                    │ │  2 abac   ✗ deny: acme.transactions.over-1k (max 1000)         │  │
│                    │ │  3 approvals ✓ queued: write:approvals, 1 approver required    │  │
│                    │ ├────────────────────────────────────────────────────────────────┤  │
│                    │ │ J: DECISION BAR  [Approve ⏎][Reject r][Amend m]                 │  │
│                    │ │  reason [ textarea — required for reject ]                      │  │
│                    │ │  [ Create auto-allow rule from this pattern… ]                  │  │
│                    │ └────────────────────────────────────────────────────────────────┘  │
└────────────────────┴────────────────────────────────────────────────────────────────────┘
```

Annotations: **A** shell nav (token-mapped, §4) · **B** agent rail may *explain* an item (`/intent/query`) but Approve/Reject are never rail-invocable (§9) · **C** live queue (shipped `Requests` tab table folded to a triage column) · **E**–**I** the four mandated decision payloads · **J** decision bar + batch-rule entry point · **S** the shipped summary cards (Pending / Approved Today / Rejected Today / Total — `view-approvals.ts:262-279`).

## 4. Layout regions → tokens

| Region | Description | Tokens |
|---|---|---|
| A. Shell nav | 240px sidebar | `layout.sidebar-width`, `theme.light.surface-sidebar`, `theme.light.border` |
| B. Agent rail | Collapsed global rail | `layout.detail-panel-width`, `shadow.glass`, `zIndex.sticky` |
| C. Queue column | ~320px triage list, sticky, selection ring | `theme.light.surface-card`, `layout.card-min-width`, `theme.light.selection` (row focus), `theme.light.border-focus`, `motion.duration.fast` |
| D. Decision canvas | Detail region, scrollable | `theme.light.surface-page`, `layout.content-padding` |
| E. Item header | Type icon + mono IDs + risk chips | `typography.family.mono` `typography.size.micro`, `theme.light.warning` (risk), `radius.full` (chips) |
| F. Diff preview | Before→after, add/remove coloring | `theme.light.danger-bg` (−), `theme.light.success-bg` (+), `theme.light.brand-wash` (~), `typography.family.mono`, `typography.size.body-sm` |
| G. Blast radius | Metric trio (counts) | `typography.size.h3`, `theme.light.danger` (over-threshold), `viz.1`..`viz.3` series |
| H. Lineage impact | Mini graph (reuse `voyant-graph-view`) | `viz.2` (edges), `viz.3` (selected), `radius.lg`, `shadow.sm` |
| I. Policy trace | Ordered verdict list, per-layer glyph | `theme.light.info-bg`/`theme.light.danger-bg`, `border.width.default` dividers |
| J. Decision bar | Sticky footer buttons | `theme.light.brand` (Approve), `theme.light.danger` (Reject), `theme.light.warning` (Amend), `shadow.md`, `zIndex.sticky` |
| S. Summary cards | 4-up metrics (shipped) | `layout.card-gap`, `theme.light.surface-card`, `theme.light.warning`/`success`/`danger` numerals |

## 5. Buttons & controls + forms & fields

| # | Control | Binding / behavior | Status |
|---|---|---|---|
| VOY-UIUX-F-14-01 | `Approve` | `PUT /v1/approvals/{id}/approve {reason}` (`view-approvals.ts:133-135`) → item exits queue, receipt event `approval.approved` published (channel layer → `voyant-admin`, `services.py:348-369`) | **live** |
| VOY-UIUX-F-14-02 | `Reject` | `PUT /v1/approvals/{id}/reject {reason}` — reason **required** by UI policy (recommended in API docstring) → audited rejection receipt (J2) | **live** |
| VOY-UIUX-F-14-03 | `Amend` | **Composite = reject-with-reason + re-request** (G-05/O-12, as `03` already describes): one receipt pair closes the original item and re-enters the amended one with full trace (`09` AC-AG-006). No amend endpoint exists — `spec-only`, blocked on API | `spec-only` |
| VOY-UIUX-F-14-04 | `Request changes` | Comment-only amend variant | `spec-only` |
| VOY-UIUX-F-14-05 | `View policy trace` | Renders the ordered AEGIS layer verdicts (`rbac → abac → cell → classification` per `enforcement_decision.py`) via `/governance/abac/evaluate` + `/governance/cell-security/check` | `spec-only` composition (parts **live**) |
| VOY-UIUX-F-14-06 | `Preview blast radius` | `GET /v1/lineage/{urn}/impact` (`apps/lineage/api.py:132`) + object counts from the target resource | `spec-only` composition (impact API **live**) |
| VOY-UIUX-F-14-07 | Diff preview | Composed from `ActionExecution.previous_values` + `result.changes` (`apps/ontology/action_executor.py:63-80`) or grant before/after simulation | `spec-only` composition |
| VOY-UIUX-F-14-08 | `Create Rule` (Rules tab, shipped modal) | `POST /v1/approvals/rules {name, request_type, required_approvers_count, escalation_timeout_hours, enabled}` | **live** (`view-approvals.ts:159-176`) |
| VOY-UIUX-F-14-09 | "Create auto-allow rule from this pattern" | Prefills `auto_approve_conditions` (e.g. `{"max_risk_score": 3, "allowed_stages": ["staging"], "tags": ["low-risk"]}` — the shipped model vocabulary, `models.py:154-160`) and creates via `POST /approvals/rules`; then "becomes policy" = writes the matching `/governance` record | `spec-only` UI (API field **live** but **not exposed** in the shipped modal) |
| VOY-UIUX-F-14-10 | Batch select + bulk approve | Same `PUT .../approve` per item, one reason; blocked when rule demands `required_approvers_count > 1` | `spec-only` |
| VOY-UIUX-F-14-11 | `View policy trace` for destructive delete | Typed confirmation `DELETE <agent-id>` + cascade preview (sessions/grants/capsules; receipts retained — `09` §4) | `spec-only` composition (capsule delete **live**: `DELETE` route in `apps/capsules/api.py:144`) |
| VOY-UIUX-F-14-12 | `request_type` enum extension | The queue SHALL accept nine new types routed from their owner screens: `grant_change` (07 · 09/13 · 06f/21) · `connector_credential` (02 · 10) · `schedule_registration` (19/06c/06e unattended firing) · `identity_merge` (30) · `data_release` (31 · 25) · `training_run` (26) · `config_change` (18 · 12) · `user_admin` (17) · `session_mint` (13, G-06). Each type is `spec-only · gap` until `apps/approvals/models.py` ships it. **Interim rule (binding until then):** an unmatched item renders `action_execution` + a visible `tipo pendiente` honesty chip — never silently mis-typed | `spec-only · gap` until the model ships |
| VOY-UIUX-F-14-13 | Proposal review (Palantir `v2f_13` shape) | Proposal-class items SHALL render: per-proposal **KPI delta cards** (metric → proposed delta), a machine **verdict chip + confidence** (High/Medium/Low — always labeled machine-generated, never a human verdict), the **proposal change diff**, and a `Resume with Feedback` action returning the proposal to the loop with the human feedback thread attached (one receipt pair, forward-only) | `spec-only` composition over live parts |

**Forms.** Decision reason: textarea, optional-for-approve / required-for-reject (UI-enforced), maxlength 2,000 with counter. Rule modal (shipped fields): `Name*`, `Request Type*` (select of the four live `ApprovalRequest.RequestType` values; the enum extension of VOY-UIUX-F-14-12 adds nine more, each `spec-only · gap`), `Required Approvers` (≥1), `Timeout (hours)` (≥1), `Enabled` switch. Spec additions: `auto_approve_conditions` JSON builder (max_risk_score / allowed_stages / tags chips), expiry preview ("pending requests auto-expire at now + timeout" — `services.py:79-91`), and multi-approver semantics banner (see gap register).

## 6. State matrix

| State | Behavior |
|---|---|
| empty | Queue: "No approval requests found" (shipped copy `view-approvals.ts:308-310`) + hint "nothing is waiting — policy auto-allowed or no traffic". Rules tab: "No approval rules configured. Create one to get started." (shipped). |
| loading | Centered `role=status aria-live=polite` "Loading..." (shipped); spec upgrade: skeleton queue rows, decision bar disabled. |
| **denied 403/401** | `write:approvals` missing → decision buttons hidden for viewers/auditors (read-only row per `09` §7); 401 → redirect login. A 403 from `PUT /approve` shows a hard error card with the `ERR_AUTH_DENIED_PERMISSION` reason — never a silent no-op. |
| **degraded (policy-store down)** | Items whose policy trace cannot be resolved show `policy store unavailable — fail-closed` (`enforcement_types.py:67,270`); **Approve is disabled** for those items (approving on unverifiable policy is forbidden — fail-closed `09` §1). The queue itself stays readable. |
| partial-data | Diff missing (e.g. grant request without simulator): show "diff unavailable" chip + reason, keep the other three payloads; Approve allowed but annotated "decided without diff" in the receipt. |
| pending-approval | The resting state; each row shows age + expiry countdown; expiry auto-moves item to History as `expired` (model supports `expires_at`, `models.py:74-80`). |
| conflict | Item resolved concurrently (double-open drawers): second decision returns 400 ("Only pending requests can be approved" — `services.py:133-138`) → conflict card with "reload item". Stale-diff warning when the target object changed after enqueue (re-fetch diff, mark stale). |
| offline | Queue read-only from cache with stale timestamp; decision buttons disabled with "offline — decisions require the trust engine" (decisions are never queued locally). |
| long-text/i18n | Reasons wrap, mono IDs truncate + tooltip; ES-EC/EN labels for the four request types (shipped `REQUEST_TYPE_LABELS` EN); policy reason strings rendered verbatim (never translated — they are evidence). |

## 7. Interactions & keyboard map (keyboard-driven triage)

| Key | Action | Status |
|---|---|---|
| `j` / `↓` | Next item in queue column | `spec-only` binding (rows Enter/Space-activatable **live**, `view-approvals.ts:312-315`) |
| `k` / `↑` | Previous item | `spec-only` binding |
| `a` | Approve selected (focus moves to next) | `spec-only` binding |
| `r` | Reject selected — focuses reason field first (reason required) | `spec-only` binding |
| `m` | Amend selected | `spec-only` (needs F-14-03) |
| `p` | Toggle policy trace expand/collapse | `spec-only` |
| `b` | Toggle blast radius / lineage pane | `spec-only` |
| `/` | Focus filter (status ▾ / type ▾ / requester) | `spec-only` |
| `x` | Select for bulk | `spec-only` |
| `Esc` | Close detail drawer (registered default) | **live** pattern (`view-approvals.ts:539`) |
| `?` | Shortcut overlay | **live** global (`keyboard.ts:61`) |
| `Cmd/Ctrl+K` | Command palette ("approve pending …" is discover-only — palette never decides) | global contract (`10-FLOWS.md` §10) |

Interaction rules: every decision is explicit and attributable — no swipe-to-approve, no auto-advance after bulk without confirmation summary ("You are approving 12 items; 3 over threshold"). The agent rail can summarize an item on demand but its text never pre-fills the decision; decision buttons are unreachable from the rail (§9). Toasts are ephemeral (`view-approvals.ts:250-253`) — the durable record is the History tab + receipt (`screens/15`).

## 8. Permission & tenant matrix

| Capability | Tenant admin | Agent owner | Auditor | Agent (API principal) |
|---|---|---|---|---|
| View queue (tenant) | ✓ | own agents' items | ✓ read-only | consumes outcomes only (`09` §7) |
| Approve / Reject | ✓ (`write:approvals`) | act on own items | ✗ | **never — an agent can never approve its own grant** (AC-AG-003; see gap register) |
| Amend | ✓ | own items | ✗ | never |
| Create/enable rules | ✓ (`write:approvals`) | ✗ (escalation only) | ✗ | never |
| Bulk approve | ✓ | ✗ | ✗ | never |
| Delete cascade confirm | ✓ (`voyant-admin` role for capsule routes) | own agents (suspend) | ✗ | never |

**Tenant scoping:** every approvals endpoint resolves `get_tenant_id(request)` — cross-tenant `X-Tenant-ID` is 403 at the middleware (`tenant_binding.py`), and a request id from another tenant 404s ("Approval request not found"). Fail-closed rule for the UI: a decision button is rendered **only** when (a) subject holds `write:approvals` and (b) `requester_id ≠ subject` and (c) policy state is verifiable.

## 9. AGENT CONTRACT

- **Tools invocable (real names):** `voyant.ontology.actions.execute` is the canonical *transaction* that may land here — the executor records `ActionExecution` (params + `previous_values`) and honors `ActionType.undoable`/`undo_rules` (`apps/ontology/action_executor.py`); proposal tools: `voyant.ontology.objects.update`, `voyant.ontology.links.create|delete`, `voyant.quotas.set_tier`, `voyant.discovery.services.register` (connector mint drafts). Read aids for the rail: `voyant.lineage`, `voyant.governance.schema`.
- **Approval-required actions:** any tool whose policy decision is `approval_required` — the gateway routes to `ApprovalService.create_request` (`request_type` ∈ {`action_execution`, `model_deployment`, `policy_change`, `data_export`}, `apps/approvals/models.py:25-30`; the nine extension types of VOY-UIUX-F-14-12 are `spec-only · gap` until the model ships them, and unmatched items render `action_execution` + a visible `tipo pendiente` chip).
- **Forbidden moves:** invoking Approve/Reject/Amend at all (the approval tools are not in the gateway catalog and must never be added); editing its own pending item's metadata; creating `auto_approve_conditions` rules (policy authoring is human); approving any request where `requester_id` equals the agent's own subject — the UI hides the affordance and the API must refuse (gap register).
- **Realtime:** agents receive `approval.created|approved|rejected` events through the channel-layer publish (`services.py:348-369`, targeted at `voyant-admin`) and act on outcomes only.

## 10. API bindings (verified 2026-12-15)

| Endpoint | Evidence | Status |
|---|---|---|
| `GET /v1/approvals` | `apps/approvals/api.py:24` | **live** (UI filters client-side; `statusFilter` in `view-approvals.ts:100-108`) |
| `POST /v1/approvals` | `api.py:50` (`write:approvals`) | **live** |
| `PUT /v1/approvals/{id}/approve` | `api.py:91-117` | **live** |
| `PUT /v1/approvals/{id}/reject` | `api.py:120-146` | **live** |
| `GET /v1/approvals/history` (last 200 resolved) | `api.py:149-167` | **live** |
| `GET /v1/approvals/rules` | `api.py:173` | **live** |
| `POST /v1/approvals/rules` | `api.py:185-219` | **live** |
| `GET /v1/lineage/{urn}/impact` (blast radius) | `apps/lineage/api.py:132` | **live** |
| `POST /v1/governance/abac/evaluate` · `POST /v1/governance/cell-security/check` · `POST /v1/governance/rls/check` (trace layers) | `apps/governance/api_abac.py:132`, `api_cell_security.py:138`, `api_rls.py:62` | **live** |
| `DELETE` installed capsule (destructive cascade source) | `apps/capsules/api.py:144` | **live** |
| `POST /v1/intent/execute` (agent transaction proposals) | `apps/intent/api.py:261` | **live** |
| Amend / request-changes endpoint | — | `spec-only` (AC-AG-006 requires it) — semantics per G-05/O-12: composite = reject-with-reason + re-request (one receipt pair), owned here; 02/04/05/19 present the same composite |
| Rule update/delete (`PUT/DELETE /approvals/rules/{id}`) | — | `spec-only` (create+list only today) |
| Per-item diff endpoint | — | `spec-only` composition over `ActionExecution.previous_values` |
| "Rule becomes `/governance` policy" write | — | `spec-only` (rule lives only in `approval_rule` today) |

## 11. Palantir traceability (`VOY-DESIGN-08`)

| This doc | 08 § | Verified Palantir feature | Decision | Why we differ |
|---|---|---|---|---|
| Whole screen | §7 "Request access + Approvals inbox" | Request pop-up computing all required changes; custom group approval forms; My requests + origin | CLONE+AGENTIC | Our inbox is **agent-first**: the requester is usually an agent, so the payload is diff/blast/lineage/policy-trace, not a share-request form. |
| F-14-08/09 Rules tab | §7 custom approval forms; §3 single-rejection semantics | Group approval forms; one rejection blocks a merge | CLONE+AGENTIC | "Batch rule → policy" turns repeated human judgment into standing auto-allow conditions (`auto_approve_conditions`) — Palantir has forms, not rule-learning. |
| F-14-06 blast radius | §3 PR impact analysis (blast radius, stale warnings) | CLONE | Ours binds to `/lineage/{urn}/impact` + object counts, and is shown *before* the decision, not after. |
| Diff + trace | §2 Action types (submission criteria, action log) | CLONE+AGENTIC | Receipt parity with `screens/15`; every decision emits a receipt (audit law). |
| Typed delete confirm | §3 destructive-removal warning; §7 Danger zone | CLONE | Typed `DELETE <agent-id>` + cascade preview (`09` §4), receipts retained forever. |

**`08 §8` must-clone numbers this screen implements:** **#15** access grants + Request-access-computing-everything + Approvals inbox (the one queue itself), **#3** action types spine + undo + action log (every item carries `ActionExecution` params + `previous_values` and honors `ActionType.undoable`/`undo_rules`, feeding screen 15's undo), **#7** Branch → Proposal → Checks → Merge (proposal + checks + single-rejection semantics — one rejection blocks the pattern; batch rule is the merge-learning path).
**`research/leading-systems-benchmark.md` register (both anchors):** §2.1 row — "Unity Catalog grants/tags/classification" = `partial` (grant requests land in this queue; auto-classification `spec-only · gap`); §2.2 peer capability class — "Approval inbox / review queue — Palantir review-class" → screen 14 = covered (`live` spine), honesty note reconciled with gap register (a): REJECT-SELF is enforced in the UI (affordance hidden when `requester_id == subject`) but the **API-side guard is `spec-only · gap`** — a required fix, never cited as shipped. **Where we exceed (true today):** the decision payload (diff + blast radius + lineage + policy trace) and rule-learning (`auto_approve_conditions` from repeated human judgment) have no counterpart in the peer register [inferred], and agents are first-class *requesters* under a hard self-approval ban.

## 12. Flows (`VOY-DESIGN-10` J2) + Mermaid

```mermaid
flowchart TD
  A[Agent proposes via gateway tool or /intent/execute] --> B{AEGIS policy decision}
  B -->|auto-allow rule matched| E[Execute via tool]
  B -->|approval required| C[Queue item - diff + blast radius + lineage + policy trace]
  C --> D{Human decision}
  D -->|Approve| E
  D -->|Amend - composite reject with reason plus re-request| A
  D -->|Reject with reason| Z[Rejection receipt - audited]
  D -->|requester is self| S[REJECT-SELF - button hidden + API refuses]
  E --> F[Receipt before/after + policy trace + lineage - ledger 15]
  HT[Human drafts same item via tool-sheet] --> B
  RU[Create Rule or auto-allow from pattern - human-only] --> Y[ApprovalRule auto_approve_conditions]
  Y -.->|next time| B
  BU[Bulk approve - admin only] --> E
  TD[Destructive delete item] --> TC[Typed confirm + cascade preview - human-only]
  TC --> F
  P[Policy store down] --> Q[Approve disabled - fail-closed]
  X[Concurrent decision] --> W[400 conflict card - reload item]
```

**Dual-lane sequence diagrams (parity — same item payload, same receipt shape):**

Agent lane (flagship agent-driven interaction):
```mermaid
sequenceDiagram
  actor H as Human approver
  participant A as Agent — LLM (configurable, System Settings)
  participant G as MCP gateway
  participant S as Screen 14 approvals
  participant L as Receipts ledger 15
  A->>G: voyant.ontology.actions.execute on orders 1000-1099
  G-->>A: policy says approval-required
  G->>S: queue item - diff + blast radius + lineage + policy trace
  Note over A,H: REJECT-SELF — the agent can never approve its own request
  H->>S: j/k to item - read four payloads - Approve with reason
  S->>G: PUT approvals id approve
  G->>L: approval receipt + action receipt - before/after
  S-->>A: approval.approved event - agent acts on the outcome only
```

Human lane (parity):
```mermaid
sequenceDiagram
  actor R as Human requester
  actor V as Human approver
  participant S as Screen 14 approvals
  participant G as Governance + action APIs
  participant L as Receipts ledger 15
  R->>S: tool-sheet propose transaction - same item schema as agent lane
  S->>G: policy decision - queued with four payloads
  Note over R,V: REJECT-SELF — requester_id never equals approver_id
  V->>S: Reject with reason - or Amend or Approve
  S->>G: PUT approvals id reject
  S->>L: decision receipt - same shape as agent lane
```

Edge cases per J2: conflict on undo → see `screens/15` §7; policy-store outage during decision → DENY + audit (shipped fix — `enforcement_types.py:270`); tenant mismatch → 403 hard denial; concurrent resolution → 400 conflict card. J5 link: destructive cascade items show the kill-cascade preview before typed confirmation.

## 13. Accessibility (WCAG 2.2 AA)

- Queue rows: `tabindex=0`, Enter/Space activate (shipped); selected row announced via `aria-selected` on `role=listbox`/`option` semantics (spec upgrade).
- Decision feedback: `aria-live=polite` region for toasts **and** a persistent status line; reject-reason validation errors bound via `aria-describedby`.
- Diff colors: −/`~`/＋ glyphs + words ("removed"/"changed"/"added") — never color alone (1.4.1); AA contrast on `danger-bg`/`success-bg` using `theme.light.danger` (sangre.600) and `theme.light.success`.
- Policy trace is an ordered `<ol>`; layer verdicts use ✓/✗ + text; reason strings selectable for copying (evidence preservation).
- Keyboard: all decision actions reachable without pointer (2.1.1); `Esc` closes drawer and restores focus to the queue row (2.4.3); no keyboard traps between queue ↔ drawer (2.1.2).
- Motion: queue transitions use `motion.duration.fast`; fully disabled under `prefers-reduced-motion` via `motion.duration.reduced` (2.3.3).

## 14. Telemetry & acceptance criteria

Telemetry: `approval.queued` (type, risk, age), `approval.decided` (decision, reason length, seconds-in-queue, payload-completeness: which of diff/blast/lineage/trace rendered), `approval.conflict` (400 class), `approval.expired`, `rule.created|auto_allow_triggered` (matched rule id), `decision.keyboard` (hotkey vs pointer). All with `X-Request-ID` + tenant.

| AC | Requirement | Verifiable behavior |
|---|---|---|
| AC-14-001 | VOY-UIUX-F-14-01/02 | Approve/Reject persist via `PUT /v1/approvals/{id}/approve\|reject` and the item moves to History with approver + reason (shipped serializer fields). |
| AC-14-002 | `09` §4 item payload | Every decision surface renders all four payloads — diff, blast radius, lineage impact, policy trace — each with its own "unavailable + reason" fallback; never a bare Approve button. |
| AC-14-003 | `09` AC-AG-003 | **An agent can never approve its own grant**: UI hides decision affordances when `requester_id == subject`, and the API-side refusal is a **REQUIRED implementation item** (T-05, G-10 class) — absent today (see gap register a) and never claimed "enforced API-side" as current fact. |
| AC-14-004 | `09` AC-AG-005 | With policy store down: degraded banner on affected items, Approve disabled, no optimistic queue rendering. |
| AC-14-005 | `09` AC-AG-006 | `Amend` is the G-05/O-12 composite — reject-with-reason + re-request as one receipt pair (original item closed with its rejection receipt, amended item re-queued with parent id + diff of the amendment) — `spec-only` until the endpoint ships; spec keeps the requirement binding. |
| AC-14-006 | VOY-UIUX-F-14-09 | "Auto-allow under conditions" writes an `ApprovalRule` with `auto_approve_conditions` matching the model vocabulary; subsequent matching requests are created already-approved with `approver_id="system-auto-approve"` and remain visible in History (`services.py:70-91`). |
| AC-14-007 | VOY-UIUX-F-14-11 | Destructive delete shows typed-confirmation + cascade preview (sessions/grants/capsules) and states "receipts are retained"; cascade effects land in `screens/15`. |
| AC-14-008 | VOY-UIUX-F-14-10 | Concurrent double-decision yields the 400 conflict card ("Only pending requests can be approved") and never double-executes. |
| AC-14-009 | keyboard map | Full triage (move/approve/reject/amend) completable keyboard-only; each decision audited with input method telemetry. |
| AC-14-010 | VOY-UIUX-F-14-12 | The type select accepts the nine extension types once the model ships them (each `spec-only · gap` until then); an unmatched item renders `action_execution` with a visible `tipo pendiente` chip and never silently mis-types. |
| AC-14-011 | VOY-UIUX-F-14-13 | A proposal-class item renders KPI delta cards, a machine verdict chip + confidence (labeled machine-generated), the change diff, and `Resume with Feedback`; the feedback thread rides the one receipt pair and the proposal re-enters the loop unchanged in identity. |

**Gaps register (honest).** (a) **Self-approval guard missing at API level — REQUIRED implementation item (T-05, G-10 class):** `ApprovalService.approve` (`apps/approvals/services.py:109-166`) validates only status/tenant — it does not compare `requester_id` to `approver_id`; AC-AG-003's "enforced API-side" is therefore aspirational in shipped code, listed here as a required fix and never cited as a current fact. (b) `required_approvers_count` is stored but "currently only 1 is enforced" (model help_text, `models.py:164-168`) — the spec must not display multi-approver as functional (G-04: all "awaiting co-approval" UI removed until the API enforces >1). (c) No amend, no rule update/delete endpoints (Amend semantics fixed by G-05/O-12: composite reject-with-reason + re-request, one receipt pair). (d) The shipped rule modal does not expose `auto_approve_conditions`; the four request types are the only queue categories today — the enum extension of VOY-UIUX-F-14-12 (`grant_change`, `connector_credential`, `schedule_registration`, `identity_merge`, `data_release`, `training_run`, `config_change`, `user_admin`, `session_mint`) is `spec-only · gap` until the model ships, and until then unmatched items render `action_execution` + a visible `tipo pendiente` chip (never silently mis-typed). (e) Blast radius/lineage/trace are composition specs over live endpoints; no single "decision payload" endpoint exists.
