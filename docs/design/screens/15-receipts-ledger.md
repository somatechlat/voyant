# VOY-DESIGN-SCREENS-15 — Receipts & Undo Ledger

**Compliance:** ISO/IEC/IEEE 29148:2018 · ISO 9241-11 · ISO 9241-210 · ISO/IEC 25010:2023 · WCAG 2.2 AA
**Status:** Tier P0. Ledger data sources and single-action undo **engine are live**; the screen itself is `spec-only` (no receipts view exists today). **Undo scope is per-action, in-process only** — see the gaps register (§10/§14) before quoting this doc: `ActionExecutor.undo` exists (`apps/ontology/action_executor.py:356`) but no HTTP route or MCP tool exposes it, and cascade undo + conflict blocking are forward (not built).
**Parent docs:** `docs/design/09-AGENTIC-ADMIN.md` §1/§7/§8 · `docs/design/08-PALANTIR-BENCHMARK.md` §2 (Action types: undo/revert + action log), §7 (Audit Explorer) · `docs/design/10-FLOWS.md` J2, J5.
**ID scheme:** `VOY-UIUX-F-15-<nn>`; acceptance criteria `AC-15-<nnn>`.

---

## 1. Thesis

> Every committed agent transaction leaves a **receipt**: before/after values, the policy decision that allowed it, the lineage edge it created, and an undo handle. The ledger is the forward-only book of those receipts. **Undo is itself a transaction** — it never edits history; it writes an inverse receipt (`10-FLOWS.md` J2).

Receipt law (from `09` §1/§4): receipts are immutable; destructive deletes **keep receipts** (audit law); a reversion is a new row. The ledger answers "what did this agent actually change, when, under which authority — and can we put it back?"

**Ownership (adjudication `research/2026-12-16-overlap-adjudication.md` O-13 · O-15).** This screen is the SOLE owner of the receipts-ledger + undo contract and of the J5 evidence-pack export (receipt + policy trace + lineage subgraph). Non-owners never carry a second control or state machine: 12/18/16/17 expose Undo **handles** that emit this screen's contract (one receipt shape, one inverse-receipt chain), and `09`'s three sub-screens are request entry points for the export. Forward-only is absolute — undo = inverse receipt, and **no undo tool exists in the gateway catalog and none may ever be added** (O-13).

## 2. Purpose & user stories

1. *As a* tenant admin, I open the global timeline of every committed transaction and filter by agent, tenant, or object to find the write that broke the report.
2. *As an* auditor, I open any receipt and see before/after values, the verbatim policy trace, the lineage edge, and who (human or agent) drove it — with export for the evidence pack.
3. *As a* reviewer, I press Undo on one bad transaction; the system shows me the inverse, previews dependent follow-ups (cascade), and writes a **new** receipt for the reversion.
4. *As an* incident commander, I hit a conflict — the object was edited again after the target transaction — and the ledger blocks silent clobbering: it explains the collision and offers Amend instead (`10-FLOWS.md` J2 edge case).
5. *As an* agent owner, I see which of my agent's transactions were reverted and why, feeding the eval loop (`/evals`) so the mistake is not repeated.

### 2.1 DUAL-DRIVE (VOY-UIUX-D-01) — agent lane / human lane / meeting points

| Lane | Surface on this screen | Powers | Limits |
|---|---|---|---|
| Agent-driven | Gateway write tools that **create** receipts — `voyant.ontology.actions.execute` (records `ActionExecution` + `previous_values`), `voyant.ontology.objects.update`, `voyant.ontology.links.create|delete`, `voyant.ontology.objects.batch_create`; read tools explain its own receipts — LLM (configurable, System Settings) | executes governed transactions within grants; every commit writes a receipt (before/after + policy decision + lineage edge); reverts feed `/evals` + charter revision | **never invokes undo** — no undo tool exists in the gateway catalog and none may be added; never edits/deletes receipts; never re-writes `previous_values`; never executes a manual inverse to fake an undo (inverses must reference the parent receipt); **REJECT-SELF** — never approves its own Force-with-approval item (AC-AG-003) |
| Human-driven | Filter rail (C), receipt drawer (E–I), tool-sheet: `Undo single`, `Undo cascade`, `Amend instead`, `Force with approval`, `Export`, `Verify integrity` | review every receipt; undo single/cascade after inverse preview + typed confirm; resolve conflicts; export the J5 evidence pack | undo is human-decided; **undo is disabled when the policy trace cannot be re-resolved** (fail-closed); conflicts **block** undo — no silent clobbering; the timeline is forward-only for everyone (no edit, no delete) |

**Where the lanes meet:** (1) **approval gates** — `Force with approval` and cascade confirms queue in screen
14 (the agent can request, never approve — REJECT-SELF); (2) **shared receipts** — both lanes write the same
receipt shape into one forward-only ledger, and **undo = new receipt**: the inverse is itself a receipted
transaction referencing its parent (AC-15-003), so an agent-lane correction and a human-lane correction leave
indistinguishable evidence.

## 3. High-fidelity annotated ASCII mock

```
┌─────────────────────────────────────────────────────────────────────────────────────────┐
│ A: SHELL NAV │ B: AGENT RAIL (context: "summarize what svc-ingest changed this week")     │
├───────────────────────┬─────────────────────────────────────────────────────────────────┤
│ C: FILTER RAIL        │ D: CANVAS — GLOBAL RECEIPT TIMELINE                              │
│  agent  [svc-ingest ▾]│  2026-12-15 09:41Z ─┬─ rcp_01H…  action_execution                │
│  tenant [acme-ec  ▾]  │                      │   orders 1000-1099 · agent:svc-ingest      │
│  object [orders   ▾]  │  09:38Z ─────────────┼── rcp_01G…  grant.activated                │
│  action [execute ▾]   │                      │   execute:tool:voyant.ontology.actions…     │
│  outcome [all|reverted│  09:12Z ─────────────┴── rcp_01F…  connector.ingest (partial)     │
│  [Reset][Refresh]     │                                                             …     │
│                       │ E: RECEIPT DETAIL (right drawer, 400px)                          │
│ S: STATS              │  ┌────────────────────────────────────────────────────────────┐  │
│  1,204 receipts       │  │ rcp_01H… · committed · 09:41:22Z · txn 8f3a               │  │
│  12 reverted today    │  │ F: BEFORE → AFTER                                          │  │
│  0 conflicts          │  │   status:  "open"    → "cancelled"                         │  │
│                       │  │   refund:   —        → 1240.50 USD                        │  │
│                       │  ├────────────────────────────────────────────────────────────┤  │
│                       │  │ G: POLICY DECISION   H: LINEAGE EDGE                       │  │
│                       │  │  ✓ allow via rule       orders 1000 → invoices 77          │  │
│                       │  │  "staging-lowrisk"      (edge id lnk_…) [open graph]       │  │
│                       │  ├────────────────────────────────────────────────────────────┤  │
│                       │  │ I: UNDO HANDLE                                             │  │
│                       │  │  undoable ✓ (rules: field_revert[status,refund])           │  │
│                       │  │  [ Undo single (u) ]  [ Undo cascade (c) ]  [ Export (e) ] │  │
│                       │  └────────────────────────────────────────────────────────────┘  │
│ J: CONFLICT BANNER (when present)                                                        │
│  ⚠ UNDO BLOCKED — orders 1042 edited at 09:50Z by anna after this receipt.               │
│    Reverting would silently overwrite 1 field.  [ Amend instead ] [ Force w/ approval ]   │
└───────────────────────────────────────────────────────────────────────────────────────────┘
```

Regions: **A** shell nav · **B** global agent rail · **C** filter rail (agent/tenant/object/action/outcome — maps to `/admin/audit` query params) · **D** reverse-chronological timeline, forward-only · **E** receipt drawer · **F** before/after diff · **G** policy decision (verbatim) · **H** lineage edge · **I** undo handle + actions · **J** conflict banner (state matrix "conflict").

## 4. Layout regions → tokens

| Region | Description | Tokens |
|---|---|---|
| A. Shell nav | 240px sidebar | `layout.sidebar-width`, `theme.light.surface-sidebar`, `theme.light.border` |
| B. Agent rail | Global, collapsed | `layout.detail-panel-width`, `shadow.glass`, `zIndex.sticky` |
| C. Filter rail | 240px stacked selects + stats | `theme.light.surface-card`, `layout.card-gap`, `typography.size.caption`, `theme.light.text-secondary` |
| D. Timeline | Dense rows, time gutter, hover | `layout.table-row-height`, `theme.light.surface-page`, `theme.light.border` (hairlines), `motion.duration.fast` |
| E. Receipt drawer | 400px right panel | `layout.detail-panel-width`, `theme.light.surface-elevated`, `shadow.lg`, `zIndex.modal` |
| F. Before→after diff | Mono grid, −/＋ semantics | `typography.family.mono`, `theme.light.danger-bg` (−), `theme.light.success-bg` (+), `theme.light.brand-wash` (~) |
| G. Policy decision | Verdict chip + rule name | `theme.light.success`/`theme.light.danger`, `theme.light.info-bg`, `radius.full` |
| H. Lineage edge | Mini graph (reuse `voyant-graph-view`) | `viz.2` (edges), `viz.1` (anchor node), `radius.lg` |
| I. Undo handle | Action buttons + undoable badge | `theme.light.brand` (Undo), `theme.light.warning` (Cascade), `theme.light.danger` (Force), `shadow.md` |
| J. Conflict banner | Full-width warning band | `theme.light.warning-bg`, `theme.light.warning`, `border.width.strong`, `theme.light.text-primary` |

## 5. Buttons & controls + forms & fields

| # | Control | Behavior / binding | Status |
|---|---|---|---|
| VOY-UIUX-F-15-01 | Filter: agent / tenant / object / action / outcome | `GET /v1/admin/audit?action=&actor=&resource_type=&tenant_id=&limit=` — filters **live** (`apps/admin_panel/api_ontology.py:96-118`); actor = agent subject or human user | **live API**, `spec-only` UI |
| VOY-UIUX-F-15-02 | Timeline row click | Opens receipt drawer (composed from audit `details` + `ActionExecution` snapshot + lineage edge) | `spec-only` composition |
| VOY-UIUX-F-15-03 | `Undo single (u)` | `ActionExecutor.undo(tenant_id, action_id)` — **engine live** (`apps/ontology/action_executor.py:356-430`): requires `ActionType.undoable`, execution status `success`, not already `undone`; applies `undo_rules` (`status_revert` restores/deletes status field; `field_revert` restores listed fields — `apps/ontology/action_handlers.py:312-371`); sets execution status `undone`; **emits an inverse receipt** (spec contract; the engine writes the status change + audit side-effect per rules) | engine **live**, HTTP/tool surface `spec-only` |
| VOY-UIUX-F-15-04 | `Undo cascade (c)` | Opens cascade preview: all later receipts whose lineage descends from the target transaction, listed oldest-first with per-step inverse; confirm → chained inverses, each its own receipt | `spec-only` (no cascade logic exists) |
| VOY-UIUX-F-15-05 | `Amend instead` (conflict path) | Re-runs the operation with corrected params via the approvals Amend flow (`screens/14` F-14-03) | `spec-only` |
| VOY-UIUX-F-15-06 | `Force with approval` | Destructive-class decision → queued to `screens/14` (typed confirmation) | `spec-only` |
| VOY-UIUX-F-15-07 | `Export (e)` | Evidence pack: receipt + policy trace + lineage subgraph (J5 forensics pack) | `spec-only` (parts live: `/lineage/{urn}/graph`) |
| VOY-UIUX-F-15-08 | `Open lineage graph` | `GET /v1/lineage/{urn}/graph` (`apps/lineage/api.py:144`) — **live** | **live** |
| VOY-UIUX-F-15-09 | `Verify integrity` | `POST /v1/versioning/snapshots/{content_hash}/verify` for snapshot-backed receipts (`apps/versioning/api.py:455`) | `spec-only` composition |
| VOY-UIUX-F-15-10 | Outcome filter "reverted" | Client-side over `ActionExecution.status == undone` once exposed | `spec-only` |
| VOY-UIUX-F-15-11 | Facet operators `any-of` / `includes` / `is-not` | Each facet (actor, action, resource, outcome) is a tri-state facet chip over the same `GET /admin/audit` params: `any-of` = OR within the facet, `includes` = positive term match, `is-not` = negative term match (exclusion). Palantir Audit-Explorer right-click include/exclude parity — rendered as explicit operators, never hidden gestures | `spec-only` |
| VOY-UIUX-F-15-12 | Category pills | Toggle pills over receipt categories (actor class agent/human · action class · receipt type · outcome) that narrow the timeline; active pills are removable chips shown above the feed | `spec-only` |
| VOY-UIUX-F-15-13 | Sessions tab | Second tab beside the timeline: the SAME feed grouped by session id (session → its receipts), read-only — Palantir Audit-Explorer sessions-tab parity; no second renderer, no second data source | `spec-only` |

**Forms.** Undo single requires no form (identity + reason optional, recommended for force). Cascade preview is a checklist-style ordered list where each step shows its inverse diff before confirm; the confirm control is a typed confirmation (`UNDO <n> STEPS`) because cascade reverts are destructive-class (`09` §4 discipline).

## 6. State matrix

| State | Behavior |
|---|---|
| empty | "No receipts match these filters" + reset hint; the *no-filters* empty means "no committed agent transactions yet" with a link to `screens/14`. |
| loading | Skeleton timeline rows (`theme.light.surface-card-hover`); drawer opens with skeleton diff blocks. |
| **denied 403/401** | Auditor = read-only + export (`09` §7); undo buttons hidden without ownership/admin. 403 on `/admin/audit` renders the hard reason card — never an empty timeline. Tenant mismatch → 403 per `tenant_binding.py`. |
| **degraded (policy-store down)** | Receipts remain readable (audit is not the policy store), but every receipt whose policy trace cannot be re-resolved shows `policy store unavailable` on the trace panel and **Undo is disabled** (fail-closed: you may not invert an authorization you cannot verify — mirrors `enforcement_types.py:67` + `enforcement_audit.py:139` write-fail ⇒ fail-closed). |
| partial-data | Audit stream lagging ("receipts up to 09:30Z" freshness note, parity `08 §7` empty ≠ no activity); missing diff (non-undoable action): "no before/after recorded" chip; lineage edge absent → "no lineage edge recorded for this receipt". |
| pending-approval | Force-with-approval items show a `pending screens/14` badge; the target receipt is frozen from undo while its approval is pending. |
| **conflict** | Undo target's fields were changed by a later receipt → **blocked** banner (J): lists colliding fields + later receipt ids, offers Amend or Force-with-approval. Never silently clobber (see gap register: shipped `_undo_field_revert` restores `previous_values` blindly — conflict detection is required by this spec but **not implemented**). |
| offline | Timeline renders cached rows with stale banner; all undo actions disabled ("undo requires the ledger"); no local queuing of inverses. |
| long-text/i18n | Mono IDs truncate + tooltip; diffs wrap within drawer (`layout.detail-panel-width`); ES-EC/EN labels; policy reasons verbatim (evidence, never translated); 3-line clamp on reason fields with full text in the drawer. |

## 7. Interactions & keyboard map

| Key | Action | Status |
|---|---|---|
| `j` / `k` | Next / previous receipt | `spec-only` |
| `Enter` | Open receipt drawer | `spec-only` (row semantics follow `view-approvals.ts:312-315` pattern) |
| `u` | Undo single (opens confirm popover with inverse diff) | `spec-only` (engine live) |
| `c` | Undo cascade → preview | `spec-only` |
| `a` | Amend instead (conflict path) | `spec-only` |
| `e` | Export evidence pack | `spec-only` |
| `/` | Focus filter rail | `spec-only` |
| `Esc` | Close drawer / cancel confirm (registered default) | **live** pattern |
| `?` | Shortcut overlay | **live** global (`keyboard.ts:61`) |

Interaction rules: the timeline is **forward-only** — no edit, no delete affordance anywhere (receipt law). Undo flows are two-step everywhere: show the inverse first (popover/preview), then confirm. Undo single auto-advances selection to the receipt's parent transaction so the inverse receipt appears in context. The agent rail can explain any receipt but cannot invoke undo (§9).

## 8. Permission & tenant matrix

Canonical role set (O-20, owned by `screens/17`): **Admin · Operator · Analyst · Viewer · Service-account**, plus `role = System` (platform tier — config only, never a decision). The `[inferred]` mapping table to Keycloak realm roles lives in `screens/17`; this matrix references the canonical names only.

| Capability | Admin | Operator | Analyst | Viewer | Service-account (API principal) |
|---|---|---|---|---|---|
| View timeline (tenant) | ✓ | own agents' receipts | ✓ | ✓ (read) | own receipts (read) |
| Undo single | ✓ (any receipt) | own agents' receipts | ✗ | ✗ | **never** (undo is human-decided; inverse *execution* may run under an approved plan) |
| Undo cascade | ✓ (any receipt) | own (preview only; confirm = Admin) | ✗ | ✗ | never |
| Force with approval | via `screens/14` only | via `screens/14` only | ✗ | ✗ | never |
| Export evidence pack | ✓ | ✓ (own) | ✓ | ✗ | ✗ |
| Delete/edit receipt | **nobody — receipts are immutable** | — | — | — | — |

**Undo authority (adjudication G-15).** The undo decision is human-only and granted per this matrix to the canonical roles above — never to `role = System`, never to an agent (the gateway has no undo tool and none may be added). Every undo is **gated by a verifiable policy trace (AC-15-007)**: if the policy decision behind the target receipt cannot be re-resolved, undo is disabled fail-closed. The old "any" permission shorthand is gone: authority is exactly the canonical set listed here.

Tenant scoping: every ledger read passes `get_tenant_id` binding (403 on mismatch); receipts from another tenant are unreachable, not merely hidden.

## 9. AGENT CONTRACT

- **Tools invocable (real names):** read-class — `voyant.lineage`, `voyant.governance.schema`, `voyant.ontology.objects.get`, `voyant.ontology.traverse`, `voyant.ontology.interfaces.list`; write-class that *creates* receipts — `voyant.ontology.actions.execute` (records `ActionExecution` with `previous_values` for undo, `apps/ontology/action_executor.py:57-80`), `voyant.ontology.objects.update`, `voyant.ontology.links.create|delete`, `voyant.ontology.objects.batch_create`.
- **Approval-required:** any write whose policy decision routes to `screens/14`; `Force with approval` on undo cascade is itself an approval item.
- **Forbidden moves:** invoking undo (no undo tool exists in the gateway catalog and none may be added — `voyant.ontology.actions.execute` is the only action-execution tool, `apps/mcp/tools_ontology.py:336`); editing or deleting receipts; re-writing `previous_values`; executing an inverse "manually" to fake an undo (receipts must reference the parent receipt id).
- **Corrective loop:** a reverted agent transaction feeds `/evals` and the charter revision flow (`09` §1), not a silent retry.

## 10. API bindings (verified 2026-12-15)

| Surface | Evidence | Status |
|---|---|---|
| `GET /v1/admin/audit?action=&actor=&resource_type=&tenant_id=&limit=` | `apps/admin_panel/api_ontology.py:96-118` (fields: actor, action, resource_type, resource_id, outcome, details, ip_address, created_at) | **live** |
| `GET /v1/lineage/{urn}/upstream|downstream|impact|graph` | `apps/lineage/api.py:105-147` | **live** |
| `ActionExecutor.execute` via MCP `voyant.ontology.actions.execute` | `apps/mcp/tools_ontology.py:336-367` | **live** |
| `ActionExecution` record (params, `previous_values`, status success/failed/undone) | `apps/ontology/action_executor.py:57-95` (model) | **live model, no list API** |
| `ActionExecutor.undo(tenant_id, action_id)` | `apps/ontology/action_executor.py:356-430` + undo handlers `apps/ontology/action_handlers.py:312-371` | **engine live — no HTTP route, no MCP tool** (grep `apps/` shows only docstring references outside the engine) |
| `POST /v1/versioning/snapshots/{content_hash}/verify` | `apps/versioning/api.py:455` | **live** |
| `POST /v1/governance/gdpr/delete` · `GET /v1/governance/gdpr/status/{workflow_id}` (destructive workflow whose receipts are retained) | `apps/governance/api_gdpr.py:25,67` | **live** |
| Receipt list/detail endpoint (composed receipts) | — | `spec-only` (composition over `/admin/audit` + model) |
| Undo HTTP endpoint / undo MCP tool | — | `spec-only` |
| Cascade undo (dependent-chain reversion) | — | `spec-only` (no code) |
| Conflict detection (later-edit collision) | — | `spec-only` — shipped `_undo_field_revert` restores `previous_values` blindly (see §14) |
| Evidence-pack export endpoint | — | `spec-only` |

## 11. Palantir traceability (`VOY-DESIGN-08`)

| This doc | 08 § | Verified Palantir feature | Decision | Why we differ |
|---|---|---|---|---|
| Whole screen | §2 Action types: **undo/revert + action log** (parameters → submission criteria → execution → side effects) | CLONE+AGENTIC (`08`: "this is our receipts edge, 1:1+") | Receipts bind three artifacts in one row — values, **policy decision**, **lineage edge** — because an agent's write is only trustworthy if authority and reach are visible together. |
| §7 timeline | §7 Audit Explorer: filter sidebar, logs table + detail, sessions tab, right-click include/exclude, freshness note | CLONE | Our filters are agent-first (actor = agent subject); the receipt drawer adds undo handles — Palantir's explorer is read-only forensics. **Match rows (adopted):** any-of/includes/is-not facet operators (exclusion is explicit, never a hidden gesture), category pills, sessions tab, and meta-audited queries — see F-15-11/12/13 + AC-15-011. |
| Self-logging | §7 "self-logging searches" | CLONE (parity item) | Spec requires audit *reads* to be auditable too (see AC-15-008 — not implemented today). |
| F-15-09 | §2 Dataset History / Time Travel + §3 Compare | SIMPLIFY | Snapshot verify via `/versioning` instead of a full Time Travel UI. |
| Conflict on undo | §2 "consistency/conflict debugging" (Action types) | CLONE+AGENTIC | We make the conflict a hard block with Amend path — safer default than silent revert (and stricter than shipped code — §14). |

**`08 §8` must-clone numbers this screen implements:** **#3** action types spine + undo + action log (the receipt *is* the action log; `undo_rules`/`undoable` gate the handles), **#18** Audit Explorer w/ self-logged searches (filter sidebar + logs table + detail + freshness note; AC-15-008 makes ledger searches auditable), **#5** Dataset History / Time Travel (SIMPLIFY: `POST /versioning/snapshots/{content_hash}/verify` instead of a full Time Travel UI).
**`research/leading-systems-benchmark.md` register (both anchors):** §2.1 row — "System tables (audit · billing · lineage)" = `partial` (receipts ledger is write-only truth; **no SQL-queryable system tables** — RFP: expose ledger via SQL surface (03/15)); §2.2 peer capability class — "Audit explorer, receipts, undo — Palantir action-log-class" → screen 15 = `partial`, honesty note: undo **engine** `live`, HTTP/tool surface `spec-only` (gap register a–e — read before quoting "undo exists"). **Where we exceed (true today):** **forward-only receipts with undo-by-new-receipt** — every undo is itself a receipted transaction referencing its parent (AC-15-003) while Databricks/Palantir ledgers are audit-only; plus REJECT-SELF on Force-with-approval and fail-closed undo when the policy trace is unverifiable.

## 12. Flows (`VOY-DESIGN-10` J2, J5) + Mermaid

```mermaid
flowchart TD
  E[Agent transaction executed via gateway - J2] --> F[Receipt written - before/after + policy trace + lineage edge]
  HT[Human runs same governed action via tool-sheet] --> F
  F --> G[Ledger row - this screen - forward-only]
  G --> H{Human review}
  H -->|Undo single| I[Inverse preview then confirm then ActionExecutor undo then NEW receipt]
  H -->|Undo cascade| J[Cascade preview then typed confirm then chained inverses - receipt per step]
  H -->|conflict detected| K[Blocked banner - Amend or Force via screens/14]
  K --> P{Human decision in 14}
  P -->|approve - human-only| L
  P -->|reject| Q[Rejection receipt]
  I --> L[Lineage + audit updated - forward only]
  J --> L
  H -->|Export| M[J5 evidence pack - receipt + trace + lineage export]
  S[Ledger search or filter] --> R[Self-logged search receipt - spec-only]
  Z[Policy store down] --> W[Undo disabled - fail-closed - ledger stays readable]
```

**Dual-lane sequence diagrams (parity — same receipt shape, forward-only):**

Agent lane (flagship agent-driven interaction):
```mermaid
sequenceDiagram
  actor H as Human reviewer
  participant A as Agent — LLM (configurable, System Settings)
  participant G as MCP gateway
  participant S as Screen 15 ledger
  participant L as Receipts ledger 15
  H->>A: reconcile refunds on orders 1000-1099
  A->>G: voyant.ontology.actions.execute - cancel and refund
  G-->>A: policy says approval-required - queued to 14
  Note over A,H: REJECT-SELF — the agent can never approve its own request
  H->>S: approve in 14 - execution proceeds
  G->>L: receipt rcp-01 - before/after + policy trace + lineage edge
  H->>S: open receipt - press Undo single
  S->>L: inverse receipt rcp-02 - parent rcp-01 - forward-only
  Note over L: original kept - undo = new receipt - history never edited
```

Human lane (parity):
```mermaid
sequenceDiagram
  actor H as Human operator
  participant S as Screen 15 ledger
  participant G as Ontology action API
  participant L as Receipts ledger 15
  H->>S: tool-sheet run governed action - same artifact schema as agent lane
  S->>G: execute action - previous_values captured for undo
  G->>L: receipt rcp-03 - same shape as agent receipts
  H->>S: Undo single after conflict check
  S->>L: inverse receipt rcp-04 - parent rcp-03
  Note over S,L: conflict blocks undo - Amend instead - never silent clobber
```

Lane rule: both lanes produce the identical receipt shape (AC-15-001); undo exists only in the human
lane, and its output is a new receipt in both directions of the book (AC-15-003).

J2 edge cases restated here: policy outage during decision → DENY + audit (shipped); tenant mismatch → 403; conflict on undo → blocked with explanation + Amend (spec — engine gap §14). J5: the export action feeds the incident evidence pack.

## 13. Accessibility (WCAG 2.2 AA)

- Timeline rows are focusable list items with `aria-label` summarizing receipt (type · resource · actor · outcome); Enter opens the drawer, focus moves in and returns on close (2.4.3).
- Diff: −/＋/~ glyphs + words ("removed"/"added"/"changed"); AA contrast via `theme.light.danger` (sangre.600) and `theme.light.success` — never color-only (1.4.1).
- Conflict banner uses `role=alert` and receives focus when undo is blocked; the blocking reasons are an ordered list.
- Undo confirmations state the consequence in a sentence ("This writes an inverse receipt; original history is kept"), satisfying 3.3.4 (error prevention, reversible).
- Keyboard-only completion of the full undo-single flow (2.1.1); no drag-only interactions; target sizes ≥ 24px on timeline actions (2.5.8).
- Live region announces "receipt rcp_… undone; inverse receipt rcp_… written" after each commit (4.1.3).

## 14. Telemetry & acceptance criteria

Telemetry: `receipt.committed` (type, actor class agent/human, undoable flag), `undo.single.preview|confirm|blocked` (reason class), `undo.cascade.preview|confirm` (step count), `undo.conflict` (colliding field count), `ledger.export` (item count), `ledger.filter` (facet used). Carries `X-Request-ID` + tenant.

| AC | Requirement | Verifiable behavior |
|---|---|---|
| AC-15-001 | VOY-UIUX-F-15-02 | Every receipt row shows before/after values, policy decision, lineage edge (or an explicit "not recorded" chip for each) — never a bare action string. |
| AC-15-002 | `09` AC-AG-002 | Delete cascades **keep receipts**: after agent deletion (typed confirm, `screens/14` F-14-11) the ledger still shows the agent's full history and states "receipts retained". |
| AC-15-003 | VOY-UIUX-F-15-03 | Undo single writes an **inverse receipt** and leaves the original untouched (forward-only book); the execution record flips to `undone` exactly once (`already_undone` guard, `action_executor.py:378-387`). |
| AC-15-004 | VOY-UIUX-F-15-03 | Undo is offered only when `ActionType.undoable` and `undo_rules` cover the changed fields; `not_undoable`/`invalid_status` produce explanatory disabled states, not errors after the fact. |
| AC-15-005 | VOY-UIUX-F-15-04 | Cascade preview lists every dependent later receipt oldest-first with per-step inverses; typed confirmation required; each step emits its own receipt. |
| AC-15-006 | VOY-UIUX-F-15-05 + conflict state | When later edits collide with the undo target, undo is **blocked** with the colliding fields and later receipt ids named; Amend (or Force-with-approval) are the only exits. **No silent clobbering.** |
| AC-15-007 | `09` AC-AG-005 | Policy-store down ⇒ affected receipts show `policy store unavailable` and undo is disabled (fail-closed) while the ledger stays readable. |
| AC-15-008 | `08` §7 self-logging | Ledger searches/filters are themselves audited (`audit.query` action class) — spec forward; see gap register. |
| AC-15-009 | VOY-UIUX-F-15-01 | Filters map 1:1 to `GET /admin/audit` params (action, actor, resource_type, tenant_id) and reflect in the deep-link URL (parity `08` §2). |
| AC-15-010 | VOY-UIUX-F-15-07 | Export produces the J5 evidence pack (receipts + verbatim policy traces + lineage subgraph) and the export itself lands as a receipt. |
| AC-15-011 | VOY-UIUX-F-15-11/12/13 | Facet parity (Palantir Audit-Explorer class): the filter rail supports `any-of` / `includes` / `is-not` facet operators, category pills, and a Sessions tab over the same feed; every facet and search query is **meta-audited** (`audit.query`) — the explorer observes itself (extends AC-15-008). |

**Gaps register (honest — read before citing "undo exists").**
(a) **Undo scope is per-action and in-process only.** `ActionExecutor.undo` (`apps/ontology/action_executor.py:356`) reverts one `ActionExecution` per call via `undo_rules` (`status_revert`, `field_revert`); there is **no HTTP endpoint and no MCP tool** exposing it (verified by grep over `apps/` — only docstrings reference it), so `Undo single` in this UI is `spec-only` until a route ships.
(b) **No cascade, no inverse-receipt API.** Cascaded/dependent reversion and the "undo = new receipt" reference chain are spec contracts with no code behind them yet; the engine marks the execution `undone` and (via `audit_log` side-effect rules) may log, but nothing links an inverse receipt to its parent.
(c) **No conflict detection.** `_undo_field_revert` restores `previous_values[field]` unconditionally (`apps/ontology/action_handlers.py:337-363`) — a field edited after the action is silently overwritten. AC-15-006 is a required hardening, not shipped behavior.
(d) **No receipts API.** `ActionExecution` rows (the diff source) have no list/detail endpoint; the ledger composition today would read `GET /admin/audit` only, whose `details` payload is per-writer free-form.
(e) Self-logging of audit reads is parity-forward (Palantir ships it; we do not yet).
(f) `AC-14-003` note (cross-ref): self-approval is likewise unenforced API-side today — both gaps are tracked in their home screens and must not be cited as shipped.
