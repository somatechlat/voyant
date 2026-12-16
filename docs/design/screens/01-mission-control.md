# VOY-UIUX-F-01 — Mission Control (Tier P0 · Live Fleet, Freeze, Kill & Forensics)

**Compliance:** ISO/IEC/IEEE 29148:2018 · ISO 9241-11 · ISO 9241-210 · ISO/IEC 25010:2023 · WCAG 2.2 AA
**Status:** `spec-only` as a composed screen (Mission Control does not exist in `dashboard/src` today) — **every widget binds to verified live endpoints**, and the shipped primitives it aggregates are live (`dashboard/src/views/view-agents.ts` + `view-agents-tabs.ts` fleet/latency cards + `WS /ws/agents`; `view-dashboard.ts` service health). Kill & Forensics internals (session snapshot, context-window replay, evidence pack) are **`spec-only`** and tagged per row; live kill paths (`/capsules/{id}/suspend|archive`) are called out where they exist. No endpoint in this file is invented — each was verified against the route registry mounted in `apps/core/api.py` (introspected 2026-12-15).
**Parent docs:** `docs/design/08-PALANTIR-BENCHMARK.md` (§5 Agent Stack, §7 Audit Explorer/Control Panel, §10) · `docs/design/09-AGENTIC-ADMIN.md` (§1, §4, §8) · `docs/design/10-FLOWS.md` (J5, J1).
**ID scheme:** requirements `VOY-UIUX-F-01-01…-15, -17, -18` (slot `-16` **retired 2026-12-16** — it had no obligation text and no AC; never renumbered); acceptance criteria `AC-01-001…-17`. Tail pairing is explicit, not parallel: `F-01-17 ↔ AC-01-016` (spend tiles read `24`/`20`, never composed here) and `F-01-18 ↔ AC-01-017` (`awaiting signal` durable suspension).

---

## 1. Purpose & user stories

Mission Control is the **one screen where the operator's work is legible and stoppable**: the fleet, the sessions, the tool calls, the cost, the permission state — and the controls that freeze, kill, replay and prove. This is the console's trust engine at runtime (the Approvals Inbox is trust *before* the fact; here it is trust *during and after*).

| # | User story |
|---|---|
| US-01-1 | As an **incident commander**, I see every live agent, session and tool call with tokens/latency so I can spot the anomaly in seconds (`10-FLOWS` J5). |
| US-01-2 | As a **principal**, one click **Freeze** pauses the whole fleet (fail-closed) while keeping evidence intact; per-agent Suspend is one more click (`09 §4`). |
| US-01-3 | As an **auditor**, I replay any session step-by-step with the agent's **exact context window**, the policy decision for each call, and export an evidence pack that survives agent deletion (`08 §7` Audit Explorer parity). |
| US-01-4 | As a **tenant admin**, I see each agent's permission state (grants, expiry, pending requests) inline so "why did it do that?" has an answer on the same screen (`09 §3`). |
| US-01-5 | As a **cost owner**, I watch tokens, latency P50/P95/P99 and error rate per agent so runaway loops are visible before the invoice — and every spend tile reads its truth from `24` (agent/LLM, O-07) and `20` (compute, O-08); Mission Control never recomputes spend. |

**Ownership (single-owner map, `research/2026-12-16-overlap-adjudication.md` §2):**
- **O-01 — Global Freeze / Lift (tenant) is owned here.** This screen owns the freeze *semantics*
  (what freezes, what a mid-write receipt does), the `frozen-before`/`frozen-after` receipt markers,
  and the **missing global-freeze transaction (gap G4)** — the spec mandates one server-side
  transactional freeze, and no client fan-out is acceptable evidence (AC-01-003). Every other freeze
  affordance is a **launcher of ONE command id**: `00` palette `⌘⇧F` · `18` danger zone · `20` kill
  switch; `24` renders a read-only frozen pill. One confirm phrase everywhere: `FREEZE <tenant-id>`
  (G-01).
- **O-05 — Session replay / forensics is owned here** (context window, snapshots, redaction,
  evidence pack). `07` shows a session list + "Open in Mission Control" — never a second replay or
  redaction code path.
- **G-01 — freeze authority = tenant admin** (one role name from the canonical taxonomy of `17`,
  O-20). KPI spend truth is *read* from `24` (agent/LLM dimension, O-07) and `20` (compute dimension,
  O-08) — this screen composes no spend truth of its own (VOY-UIUX-F-01-17).

### 1.1 DUAL-DRIVE (VOY-UIUX-D-01) — agent lane / human lane / meeting points

| Lane | Surface on this screen | Powers | Limits |
|---|---|---|---|
| Agent-driven | Self-inspection only: rail tools `voyant.status`, `voyant.jobs.list`, `voyant.lineage`, `voyant.quotas.usage`; its own card in fleet feed B and its own session in inspector C; runs on the configured LLM (configurable, System Settings) | watches its own run state, reports tokens/latency, explains its steps, requests a `Break-glass grant` from the Permissions tab, proposes freeze/snapshot/kill as a *request* routed to approval | never freezes or lifts-freezes itself or peers (REJECT-SELF, AC-AG-003 / AC-01-012); never snapshots, kills or exports; never deletes or edits a snapshot, receipt or policy-trace row (audit law `09 §4`); never reads another principal's session context; never sees raw secrets in context windows; never writes `/admin/audit` |
| Human-driven | Mission header A controls (`⏸ Freeze all agents`, `▶ Lift freeze`, `⌗ Export evidence pack`, `↻ Refresh`, filters) + session inspector C (`Replay · Context · Permissions · Evidence`, freeze/snapshot/kill/archive/certify/activate) | the full destructive and forensic set — Freeze, Lift, Kill, Snapshot, Evidence pack, Archive, Certify, Activate — producing the same artifacts and receipts as any agent proposal | destructive set is typed-confirmed and human-only per §7 matrix (admin / own agents); policy-store outage disables every control (fail-closed); replay never re-executes a tool |

**Where the lanes meet:** (1) **approval gate** — a `◐ waiting` card's `[Review]` opens the Approvals item (rail fast-path + `/admin/approvals`); a `Break-glass grant` requested by an agent is decided by a human, and `Approve` is hidden for the requesting principal (REJECT-SELF); (2) **shared receipts** — freeze, lift, kill, snapshot, export and undo all land the same receipt shape (before/after + policy trace + `frozen-before`/`frozen-after` markers) in the one ledger (screen 15) and `/admin/audit`; (3) **one evidence truth** — the replay's policy-trace row is read-only to both lanes, and context-window redaction is applied before render *and* before any agent-readable API.

## 2. High-fidelity annotated ASCII mock

```
┌──────────────────────────────────────────────────────────────────────────────────────────────┐
│ F · SHELL GOVERNANCE STRIP (00)          [tenant: acme-prod] [◐] [ ⌘K ]        ● LIVE 12s ago │
├──────────────────────────────────────────────────────────────────────────────────────────────┤
│ A · MISSION HEADER                                                                             │
│  Mission Control   Fleet 8/11 active · 3 waiting approval · spend today 412k tok               │
│  [ ⏸ Freeze all agents ]  [ ▶ Lift freeze ]  [ ⌗ Export evidence pack ]  [ ↻ Refresh ]        │
│  ⚠ banner slot: degraded / partial / conflict                                                  │
├───────────────────────────────┬──────────────────────────────────────────────────────────────┤
│ B · FLEET FEED (live)          │ C · SESSION INSPECTOR (selected session sess_7f3a)           │
│ ┌───────────────────────────┐ │ ┌ Tabs: Replay · Context · Permissions · Evidence ──────────┐ │
│ │ ▤ orders-profiler   ● run │ │ │                                                           │ │
│ │   12 tok/s · P95 1.2s     │ │ │  REPLAY TIMELINE (scrubber)                               │ │
│ ├───────────────────────────┤ │ │  ──●────●───●────[◆]──●────●──  step 4 / 9  [◀][▶][⏸]    │ │
│ │ ▤ lineage-scout     ◐ wait │ │ │                                                           │ │
│ │   waiting: grant renewal  │ │ │  step 4 · 12:04:22.318 · tool: voyant.sql                  │ │
│ ├───────────────────────────┤ │ │  ┌─ EXACT CONTEXT WINDOW (as the model saw it) ────────┐  │ │
│ │ ▤ refund-clerk      ⏸ frozen│ │ │  system: charter v3 …                                 │  │ │
│ │   by mari@ 12:06 (break-glass)│ │  user: "reconcile yesterday's refunds"                 │  │ │
│ ├───────────────────────────┤ │ │  tool_result: voyant.sql → 214 rows (truncated, expand) │  │ │
│ │ ▤ ontologer         ● run │ │ │  [Copy] [Diff vs step 3] [Redact secrets] [Pin]          │  │ │
│ └───────────────────────────┘ │ │  └──────────────────────────────────────────────────────┘  │ │
│ FILTERS [● run ◐ wait ⏸ frozen]│ │  POLICY TRACE: ALLOW execute:tool:voyant.sql (grant g_44)  │ │
│ [risk ▾] [agent ▾] [time ▾]   │ │  RECEIPT rcp_11ab · lineage edge ln_88 · [Undo]            │ │
│                               │ │                                                               │ │
│                               │ │  [ ⏸ Freeze agent ] [ ⌗ Snapshot session ] [ ▣ Kill session ]│ │
└───────────────────────────────┴──────────────────────────────────────────────────────────────┘
  A: header + global controls   B: fleet feed (cards = agent × session)   C: session inspector
```

## 3. Layout regions

| Region | Contents | Tokens used |
|---|---|---|
| **F — Shell strip** | Global shell from `screens/00` (tenant truth, degraded banners) | `theme.light.surface-inverse`, `theme.light.danger`, `theme.light.warning` |
| **A — Mission header** | Fleet summary line (active/waiting/frozen counts, spend), global controls, status banner slot | `theme.light.surface-card`, `theme.light.brand` (primary CTA fill `theme.light.text-on-brand`), `typography.family.display` (`typography.size.h2`, `typography.letterSpacing.title`), `shadow.sm` |
| **B — Fleet feed** | One card per agent×session: state pill, tokens/s, P50/P95/P99, error rate, permission state (grant expiry, pending request), actor of last intervention; filters (state, risk class, agent, time range). **Durable agent suspension (Palantir-class, VOY-UIUX-F-01-18):** a parked run renders a first-class `awaiting signal` state — suspended/durable agents are displayed as *parked awaiting a signal*, never silently dropped into a queue or hidden | `theme.light.surface-card` / `surface-card-hover`, `theme.light.success`/`warning`/`danger` + `-bg` pills, `typography.family.mono` (metrics), `viz.1`–`viz.3` (series), `radius.md`, `spacing.3` |
| **C — Session inspector** | Tabs `Replay · Context · Permissions · Evidence`; timeline scrubber; **exact context window** panel; policy trace; receipt row; per-session controls | `theme.light.surface-elevated`, `theme.light.border-hover`, `theme.light.info`/`info-bg` (policy trace), `typography.family.mono` (context payloads), `motion.duration.deliberate` (scrub), `shadow.lg` |

## 4. Buttons, controls, forms

**Region A (labels are ours):**

| Control | Label | Behavior | Status |
|---|---|---|---|
| Global Freeze | `⏸ Freeze all agents` | Opens typed confirmation (`FREEZE <tenant-id>`); freezes every agent/session of the tenant: sessions paused, grants held, in-flight writes land receipts marked `frozen-before` / `frozen-after` (fail-closed). | `spec-only` orchestration |
| Lift freeze | `▶ Lift freeze` | Requires human identity + reason; becomes a self-approvable-by-no-one audit event (agent may never call it). | `spec-only` |
| Evidence pack | `⌗ Export evidence pack` | Composes: `/admin/audit` slice + `/lineage` subgraph + receipts + session snapshots → signed archive (see §9 for live parts). | `spec-only` |
| Refresh | `↻ Refresh` | Re-syncs feed; preserves selection and scrub position. | live behavior pattern |
| Filters | `risk ▾`, `agent ▾`, `time ▾`, state chips `● run ◐ wait ⏸ frozen` | Client-side + query filter; state chips are toggle buttons (not color-only). | `spec-only` |

**Region C (per session):**

| Control | Label | Behavior | Status |
|---|---|---|---|
| Freeze agent | `⏸ Freeze agent` | Live kill path today: `POST /capsules/{capsule_id}/suspend` (role `voyant-admin`); UI "freeze" adds session-pause semantics. | live (suspend) / `spec-only` (session semantics) |
| Snapshot session | `⌗ Snapshot session` | Immutable capture: transcript, context windows, tool args/results, policy traces, receipts → snapshot id. | `spec-only` |
| Kill session | `▣ Kill session` | Typed confirmation (`KILL <session-id>`); cascade preview (pending receipts, queued writes). | `spec-only` |
| Replay transport | `◀ ▶ ⏸` + scrubber | Step every recorded step in order (never re-executes). | `spec-only` |
| Context tools | `Copy`, `Diff vs step N`, `Redact secrets`, `Pin` | Redaction is server-side; the raw secret is never rendered (contract §8). | `spec-only` |
| Archive agent | `Archive` (in `⋯` overflow) | `POST /capsules/{capsule_id}/archive`; typed confirmation, cascade preview, receipts retained forever (`09 §4`). | live |
| Certify / Activate | `Certify`, `Activate` | `POST /capsules/{capsule_id}/certify|activate` (evals-gated: `POST /evals/suites/{suite_id}/runs` must pass). | live |

**Forms:** Free-text `reason` (≤ 500 chars, required on every destructive confirm) · typed-confirmation field (exact string match) · evidence pack form: `date range`, `sessions (multi)`, `include audit/lineage/receipts (checkboxes)`, `format: zip+manifest`.

## 5. State matrix (all 9 states)

| State | Region behavior |
|---|---|
| **empty** | "No agents operating" — editorial line (`typography.family.editorial`) + CTA `Provision agent` (→ Agent Provisioning Studio, `screens/14`); B shows 3 skeleton cards only if a stream is connecting. |
| **loading** | B: skeleton fleet cards (`surface-card-hover` shimmer, `motion.duration.slow`); C: timeline placeholders with static "Loading session…" — no fake steps. |
| **denied (403/401)** | Hard card in C: "You cannot view this session (tenant `acme-prod`, role `voyant-analyst`)". Freeze buttons hidden-not-disabled for unauthorized roles (no affordance leakage). Request id + `View policy trace` deep link. |
| **degraded (policy-store down)** | Banner in A: "Governance unavailable — every action is DENIED and audited." Replay stays readable (evidence is immutable), all controls disabled. Data plane fail-closed per `apps/core/lib/duckdb_governance.py` (`PolicyStoreError` → abort, no grant = DENY). |
| **partial-data** | B card pill `partial` (e.g. latency stream missing); C context panel "tool result truncated at ingestion" with raw-size footer. Never merge partial metrics into totals without a `partial` badge. |
| **pending-approval** | Card state `◐ waiting` + the approval item id; inline `[Review]` opens the Approvals item (`GET /approvals`) in the rail fast-path. |
| **conflict** | "Session was frozen while a receipt was mid-write" → dual timeline (`frozen-before` / `frozen-after`) and a `Resolve` action routed to approval. |
| **offline** | Feed frozen at last WS tick with timestamp; controls disabled with tooltip "offline — reconnects automatically (WS /ws/agents)". |
| **long-text / i18n** | Context window uses monospace wrap-off + horizontal scroll region with `tabindex=0` (keyboard-scrollable, WCAG 2.1.1); ES-EC messages `lang="es-EC"`; ids middle-truncated + copy. |

## 6. Interactions & keyboard map

| Key | Action | Status |
|---|---|---|
| `⌘K` | Palette → `Freeze all agents`, `Open session by id`, `Export evidence pack` | `spec-only` (palette from `screens/00`) |
| `⌘⇧F` | Global Freeze → typed confirmation | `spec-only` |
| `j` / `k` | Next/previous fleet card | `spec-only` |
| `Enter` | Open selected session in inspector | `spec-only` |
| `←` / `→` | Replay step backward/forward (Timeline pattern, keyboard-operable scrubber — WCAG 2.1.1) | `spec-only` |
| `Space` | Pause/resume replay transport | `spec-only` |
| `s` | Snapshot session | `spec-only` |
| `x` | Kill session → typed confirmation (never immediate) | `spec-only` |
| `Escape` | Exit scrub / close inspector drawer (live `voyant:escape` event) | live event wiring |

Selection state is URL-addressable: `/admin?screen=mission&session=sess_7f3a&step=4` (deep-link parity `08 §2`).

## 7. Permission & tenant matrix

| Action | voyant-admin | voyant-engineer | voyant-analyst | voyant-viewer | Agent (API principal) |
|---|---|---|---|---|---|
| View fleet + sessions (own tenant) | ✔ | ✔ | ✔ | ✔ (redacted context) | own sessions only |
| Replay / context window | ✔ | ✔ | ✔ (redacted) | ✖ 403 | own only, never other agents' |
| Snapshot session | ✔ | ✔ | ✖ 403 | ✖ | ✖ |
| Export evidence pack | ✔ | ✖ 403 | ✖ | ✖ | ✖ |
| Freeze agent (suspend) | ✔ (`require_role("voyant-admin")` on `/capsules/{id}/suspend`) | ✖ | ✖ | ✖ | ✖ (never self-govern) |
| Global Freeze / Lift freeze | ✔ — **tenant admin** (G-01 freeze authority; canonical role per O-20) | ✖ | ✖ | ✖ | ✖ |
| Kill session | ✔ | own agents | ✖ | ✖ | ✖ |
| Archive / Certify / Activate capsule | ✔ (`voyant-admin` on certify/activate; `voyant-engineer` on create/import/export) | create/import/export | ✖ | ✖ | ✖ |

Tenant: every list is JWT-tenant-scoped; cross-tenant session ids return the hard 403 state (binding contract `apps/core/security/tenant_binding.py`). Forensic exports are tenant-bound artifacts — an evidence pack for tenant A can never embed tenant B rows.

## 8. AGENT CONTRACT (Mission Control)

| | Contract |
|---|---|
| **May invoke** | Read-only self-inspection: `voyant.status`, `voyant.jobs.list`, `voyant.lineage`, `voyant.quotas.usage`. During operation (outside this screen) its full permitted set comes from `GET /mcp-gateway/tools/list` and nothing more. |
| **Human approval required** | Everything in Region A/C destructive set: Freeze, Lift freeze, Kill, Snapshot, Evidence pack, Certify/Activate/Archive, and any `Break-glass grant` surfaced from the Permissions tab. |
| **May never** | Freeze/unfreeze itself or peers; delete or edit a snapshot or receipt (immutability is audit law, `09 §4`); see raw secrets inside context windows (redaction is applied before render and before any agent-readable API); read another principal's session context; suppress or edit the policy trace row; write to `/admin/audit`. |
| **Kill cascade truth** | Deleting/archive is destructive → typed confirmation + cascade preview (sessions, grants, capsules affected); receipts persist forever (`09 §4`, `AC-AG-002`). |

## 9. API bindings (verified — `apps/core/api.py` registry, prefix `/v1`)

| Endpoint (method · path) | Use | Status |
|---|---|---|
| `GET /admin/dashboard` | Fleet/health summary cards (`apps/admin_panel/api_dashboard.py`) | live |
| `GET /ml/agents` · `GET /ml/agents/{agent_id}` · `PUT/DELETE /ml/agents/{agent_id}` · `GET/POST /ml/agents/{agent_id}/evaluations` · `POST /ml/evaluations/{eval_id}/run` | Fleet cards, agent metrics, eval gate (`apps/ml_platform/api_agents.py`) | live |
| `GET /ml/endpoints` · `GET /ml/deployments/{deployment_id}/metrics` | Invocation/latency aggregates (live view already consumes these) | live |
| `WS /ws/agents` | Live fleet feed (`apps/core/routing.py` → `VoyantConsumer`) | live |
| `GET /capsules/installed` · `GET /capsules/instances/{instance_id}` · `POST /capsules/run` | Session execution (run mints `session_id = api-<uuid>` — ephemeral, see gap G1) | live |
| `POST /capsules/{capsule_id}/suspend` · `/activate` · `/archive` · `/certify` | Freeze/kill-lifecycle live kill path | live |
| `GET /approvals` · `PUT /approvals/{id}/approve|reject` · `GET /approvals/history` | pending-approval cards + inline review | live |
| `GET /admin/audit` | Replay policy traces + evidence pack audit slice (`apps/admin_panel/api_ontology.py`) | live |
| `GET /lineage` · `GET /lineage/{urn}/upstream|downstream|impact|graph` | Evidence pack lineage slice | live |
| `GET /evals/runs` · `GET /evals/runs/{run_id}` · `GET /evals/runs/{run_id}/metrics` | Activation gate evidence on agent cards | live |
| `GET /export/ontology/{ontology_id}/owl|jsonld|osi` · `POST /export/ontology/document` | Evidence pack portable artifacts (`apps/ontology/odl/api_portable.py`) | live |
| `GET /alerting/rules` · `GET /alerting/notifications` · `POST /alerting/notifications/{id}/acknowledge` | Anomaly detection feed ("detect anomaly" step of J5) | live |
| `POST /intent/intent/query` · `POST /intent/intent/execute` | Rail-driven mission start (served path — see `screens/00` §9 path note) | live |
| Session store: **list / snapshot / replay / context-window endpoints** | Kill & Forensics internals | **`spec-only` — gap G1** |
| Evidence-pack composition endpoint | Signed archive of audit+lineage+receipts+snapshots | **`spec-only` — gap G2** |

**Live API gaps found while verifying (reported, not papered over):**
- **G1 — no session persistence API.** Sessions exist only as an ephemeral `session_id` minted in `apps/capsules/api.py:203` and WS events; there is no `GET /sessions`, snapshot, or context-window endpoint. Session replay (context window included) is therefore `spec-only` end-to-end until a session store ships.
- **G2 — no evidence-pack endpoint.** Parts exist (`/admin/audit`, `/lineage`, `/export/ontology/*`); composition + signature is forward.
- **G3 — approvals have no `amend` route** (only `approve`/`reject`), though `09 §9 AC-AG-006` requires amend; the UI button `Amend` here is tagged `spec-only` pending `PUT /approvals/{id}/amend`.
- **G4 — no global freeze endpoint**; only per-capsule `suspend`. Global Freeze = client-orchestrated fan-out today, which is unacceptable for an emergency control — the spec mandates a server-side transactional freeze.

## 10. Palantir benchmark traceability

| This spec | `VOY-DESIGN-08` | Decision | Why we differ |
|---|---|---|---|
| Session inspector: timeline, raw context, state-at-time, trace, logs | §5 Agent Stack — session debugging (`08 §8` must-clone **#14** session debugging timeline) | `CLONE+AGENTIC` | Replay includes the **exact context window** and the AEGIS policy decision per step (Palantir shows reasoning/logs; not a governance trace) |
| Freeze / suspend / archive / typed delete | §7 Users/Groups/Tokens "Danger zone"; §5 Agent Manager | `CLONE+AGENTIC` | Global tenant-wide Freeze with fail-closed receipts-marking is an emergency control Palantir has no equivalent of |
| Evidence pack export | §7 Audit Explorer (log search/export, self-logging) (`08 §8` must-clone **#18**) | `CLONE+AGENTIC` | Export is a *case file* (audit + lineage + receipts + snapshots), signed and tenant-bound, not a CSV of logs |
| Fleet cards, P50/P95/P99, error rate | §7 Health/observability admin (metrics, log search) | `SIMPLIFY` | One feed, one inspector — no monitoring-app sprawl |
| Permission state inline (grants, expiry, pending) | §7 granular policy builder + Check access (`08 §8` must-clone **#17** check-access panel) | `CLONE+AGENTIC` | "Why did it do that?" answered beside the action, not in a separate admin app |
| Eval-gated activation badges | §5 AIP Evals — **verified Palantir gap** (`08 §9`) (`08 §8` must-clone **#13** evals suites) | differentiator | Hard eval gate before activation is required in our lifecycle (`09 §4`) |
| Pending-approval cards + inline review | `08 §8` must-clone **#15** access grants + Approvals inbox | `CLONE+AGENTIC` | The review lands where the anomaly is seen — feed card → rail fast-path → inbox of record |
| Inspector receipt row + undo | `08 §8` must-clone **#3** action types spine — parameters → execution → side effects → undo + action log | `CLONE+AGENTIC` | Undo is a new receipt on the same row the operator is already reading |

**Benchmark (Databricks-class)** — `research/leading-systems-benchmark.md`: §2.2 peer capability
class "Ops overview / RED tiles / single inbox" (Grafana/Datadog-class) → status **`partial`** with
honesty note "tiles fail honest (`unavailable`)" — fleet totals never merge unbadged partial streams
(AC-01-013); §2.1 register rows: "System tables (audit · billing · lineage)" → `partial` — the
evidence pack composes from live `/admin/audit` + `/lineage` + receipts but composition + signature
stays `spec-only · gap` (G2), and "MLflow experiments · model serving · feature store" → `partial` —
eval-gated activation (CRUCIBLE) is ahead of the peer class. **Where we exceed:** tenant-wide
transactional Freeze whose receipts self-mark `frozen-before`/`frozen-after`, REJECT-SELF rendered as
a visible policy verdict (AC-01-012), and a signed evidence case file — no peer ops screen ships a
governed fleet-kill with deletion-surviving snapshots (§4 exceed matrix).

## 11. Flows touched

`VOY-DESIGN-10` **J5** (incident: kill, revoke, forensics) · **J1** (mission progress surfaces here) · **J2** (receipt/undo spine appears in the inspector).

```mermaid
sequenceDiagram
  actor H as Human - incident commander
  participant MC as Mission Control - this screen
  participant AG as Agent fleet - WS /ws/agents
  participant F as Kill and Forensics
  participant AU as Audit + lineage + receipts

  H->>MC: Detect anomaly - fleet feed or alerting
  H->>MC: Freeze all agents - typed FREEZE acme-prod
  MC->>AG: sessions paused + grants held - fail-closed
  H->>F: Open session replay - step 4 of 9
  F->>H: exact context window + policy trace + receipt
  H->>F: Snapshot session then Export evidence pack
  F->>AU: audit slice + lineage subgraph + receipts
  H->>MC: Freeze agent / Kill session / Archive - cascade preview
  MC->>H: receipts persist - audit law + undo handles
```

**Agent lane at parity — the flagship agent-driven interaction (same artifacts, same receipts, actor
differs):**

```mermaid
sequenceDiagram
  actor H as Human - incident commander
  participant AG as Agent - granted tools
  participant GW as MCP gateway
  participant MC as Mission Control
  participant L as Receipts ledger
  AG->>GW: voyant.status + voyant.jobs.list + voyant.lineage
  GW-->>AG: anomaly in peer session - policy ALLOW read
  AG->>MC: propose freeze of runaway session + evidence pointer
  Note over AG,H: REJECT-SELF - agent cannot freeze peers or approve its own proposal - AC-01-012
  H->>MC: Review proposal in approvals fast-path
  MC->>GW: POST /capsules/id/suspend - live kill path
  GW-->>MC: verdict + policy trace
  MC->>L: freeze receipt + actor + frozen-before / frozen-after markers
  H->>MC: Snapshot session + Export evidence pack
  MC->>L: snapshot receipt + signed archive receipt
  L-->>H: undo handles - receipt shape identical to the human lane
```

**Module actions — Mission Control (every Region A/C control, gate and receipt):**

```mermaid
flowchart TD
  M[Mission Control actions] --> FH[Fleet feed - filters + refresh]
  M --> FZ[Freeze all agents]
  FZ --> TC{Typed confirmation FREEZE tenant-id}
  TC -->|cancel| M
  TC -->|confirmed - human-only admin| FZX[Server-side freeze transaction - G4]
  FZX -->|policy store down| DEN[DENY + degraded banner - fail-closed]
  FZX -->|ok| R1[Receipts marked frozen-before / frozen-after]
  M --> LF[Lift freeze]
  LF --> LR{Reason + human identity required}
  LR -->|given| R2[Audit event + receipt - agent may never call]
  M --> ES[Session inspector]
  ES --> RP[Replay transport - steps in order - never re-executes]
  ES --> CT[Context tools - Copy / Diff / Redact / Pin]
  ES --> SN[Snapshot session]
  SN --> R3[Immutable snapshot id + receipt]
  ES --> KS[Kill session]
  KS --> KC{Cascade preview + typed KILL session-id}
  KC -->|cancel| ES
  KC -->|confirmed - human-only| R4[Kill receipt - receipts persist forever]
  ES --> SUS[Freeze agent - live suspend path]
  SUS --> R5[Suspend receipt + audit]
  M --> LC[Archive / Certify / Activate]
  LC --> EG{Evals run passed}
  EG -->|no| BL[Activation blocked - fail-closed]
  EG -->|yes - human-only admin| R6[Lifecycle receipt + audit]
  M --> EV[Export evidence pack]
  EV --> EVG{Admin + tenant-bound case file}
  EVG -->|ok| R7[Archive with manifest + hashes + receipts]
  AG2[Agent requests freeze or break-glass] -.->|fail-closed| RS[DENY + denial receipt - REJECT-SELF - routed to human]
```

## 12. Accessibility notes (WCAG 2.2 AA)

- **2.1.1 / 2.1.2:** timeline scrubber is keyboard-operable (`←`/`→`/`Space`); context window is a focusable scroll region; no trap in the inspector drawer.
- **1.4.1:** fleet state (`run/waiting/frozen/partial`) = icon + text label + color (never color alone); `color.sangre` reserved for destructive labels paired with the `⏸/▣` glyphs.
- **1.4.3:** metric text uses `typography.family.mono` at `typography.size.caption`+ with `theme.light.text-secondary` (AA on `surface-card`).
- **1.4.11:** state pills and scrubber handles ≥ 3:1 against their surfaces.
- **2.2.1 / 2.2.2:** live feed updates are batched to ≤ 1 announcement per 5 s (live region `aria-live="polite"`); pause control stops auto-updating (`4.1.3`).
- **2.4.6:** every region heading names its purpose (`Fleet feed`, `Session inspector`); tables use real headers even when rendered as cards (card mode offers `role=list` semantics).
- **1.4.13:** tooltips on truncated ids are hover- and focus-dismissible.

## 13. Telemetry & acceptance criteria

**Telemetry:** `voyant.mc.freeze_global` `{typed_confirmed:true, actor}` · `voyant.mc.freeze_agent` `{capsule_id, actor}` · `voyant.mc.lift_freeze` `{actor, reason}` · `voyant.mc.kill_session` `{session_id}` · `voyant.mc.snapshot` `{session_id, bytes}` · `voyant.mc.replay_step` `{session_id, step}` · `voyant.mc.context_view` `{session_id, redacted:true}` · `voyant.mc.evidence_export` `{sessions:n, includes:[…]}` · `voyant.mc.denied` `{action, role}` · `voyant.mc.degraded` `{service}`.

| AC | Acceptance criterion (testable) |
|---|---|
| AC-01-001 | Fleet feed renders one card per agent×session from `WS /ws/agents` + `GET /ml/agents`; metrics match `/ml/deployments/{id}/metrics` within one refresh interval. |
| AC-01-002 | `⏸ Freeze all agents` requires typed confirmation; after success no agent in the tenant executes tool calls and every in-flight write's receipt is marked `frozen-before`/`frozen-after`. |
| AC-01-003 | Global Freeze is executed server-side as one transaction (G4 must be closed before P0 exit); a client-side fan-out is not acceptable evidence for this AC. |
| AC-01-004 | Per-agent freeze maps to `POST /capsules/{capsule_id}/suspend` and back; Lift-freeze requires a reason and appears in `/admin/audit` within 1 request. |
| AC-01-005 | Replay walks steps strictly in recorded order and never re-executes a tool; the scrubber is fully keyboard-operable. |
| AC-01-006 | The context panel shows the exact context window captured at that step (system/charter/user/tool_result), with server-side secret redaction before render (G1 closed: session store with snapshot API exists). |
| AC-01-007 | `⌗ Snapshot session` produces an immutable snapshot id; archive/delete of the agent cannot delete it (re-fetch returns 200). |
| AC-01-008 | `⌗ Export evidence pack` archive contains: audit slice, lineage subgraph, receipts, snapshots, and a manifest with hashes; all rows share the session's tenant. |
| AC-01-009 | Kill session shows cascade preview (pending receipts/queued writes) and typed confirmation `KILL <session-id>`. |
| AC-01-010 | Denied (403/401) states hide (not disable) unauthorized destructive affordances and render reason + request id (`09 §1`). |
| AC-01-011 | Policy-store outage renders the degraded banner, disables all controls, and keeps replay read-only (fail-closed, `apps/core/lib/duckdb_governance.py`). |
| AC-01-012 | An agent cannot freeze, lift-freeze, snapshot, kill, or export for itself — enforced API-side; the UI shows no such affordance in agent context (`AC-AG-003` parity). |
| AC-01-013 | Partial metric streams render `partial` badges and are excluded from tenant totals unless the badge is shown. |
| AC-01-014 | Every one-click control in Region A/C is reachable and confirmable with keyboard only. |
| AC-01-015 | Each action in the telemetry list appears in `GET /admin/audit` with actor, tenant, and target id. |
| AC-01-016 | Every spend/KPI tile on this screen reads its value from `24` (agent/LLM spend, O-07) or `20` (compute spend, O-08) — or renders `unavailable`; Mission Control never composes or estimates spend itself (N-02). |
| AC-01-017 | Durable/parked agent runs render the `awaiting signal` state in the fleet feed and its filters — a suspended agent is displayed as parked awaiting a signal, never silently queued or hidden (Palantir-class durable suspension). |

---

**Traceability:** `VOY-DESIGN-08` §5/§7/§9/§10 · `VOY-DESIGN-09` §1/§4/§8/§9 · `VOY-DESIGN-10` J5/J1/J2 · tokens `docs/design/tokens/voyant-tokens.json` · live primitives `dashboard/src/views/view-agents*.ts`, `view-dashboard.ts` · endpoints verified in `apps/core/api.py` registry (2026-12-15). Gaps G1–G4 are live-API findings, not UI inventions.
