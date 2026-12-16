# VOYANT-DESIGN-09 — Agentic Administration & Governance (Screen & Flow Specification)

**Compliance:** ISO/IEC/IEEE 29148:2018 · ISO/IEC 25010:2023 · ISO 9241-11 · ISO 9241-210 · WCAG 2.2 AA
**Status:** Specification of record for the agent-governance screens. Forward screens are tagged
`Status: spec-only` where the API exists but the UI does not; claims bind to real endpoints only.
**Parent docs:** `08-PALANTIR-BENCHMARK.md` (§5, §7) · `docs/plans/2026-12-08-VOYANT-V5-OPEN-PALANTIR-MASTER-PLAN.md`.

---

## 1. The governance model in one page

> **The agent is the operator. The human is the principal. Power flows: charter → grant → approval → operation → receipt → review/revoke.**

```mermaid
flowchart LR
  subgraph Principal["Human (principal)"]
    A[Provision agent] --> B[Write charter]
    B --> C[Habilitate tools]
    C --> D[Grant permissions]
    D --> E{Policy requires approval?}
    E -->|yes| F[Approvals Inbox]
    E -->|no, auto-allow policy| G[Active]
    F -->|Approve| G
    F -->|Reject| D
    G --> H[Agent operates via /mcp-gateway]
    H --> I[Receipts + lineage + audit]
    I --> J{Human review}
    J -->|Undo / Amend| H
    J -->|Suspend / Delete| K[Revoke grants, kill sessions, freeze capsules]
  end
```

**Core objects (each has a screen and an API binding):**

| Object | Meaning | Live API binding | Status |
|---|---|---|---|
| **Agent (capsule)** | Deployable agent capability with charter + grants | `/capsules` (activate/suspend/archive), `/uptp_core` (UPTP packages) | live API, UI partial (`view-capsules`) |
| **Charter** | Mission, limits, data scopes, time-bound policy intent | capsule metadata + `/governance` policies | live API |
| **Tool grant** | `execute:tool:<name>` scoped permission (tenant-bound, time-bound) | `/mcp-gateway` enforcement (`GET /tools/list`, `POST /tools/call`), AEGIS | live |
| **Permission set** | Reusable bundle of grants (role-like for agents) | `/governance` policy records | live |
| **Approval** | Human decision on grant/transaction/destructive action | `/approvals` | live |
| **Receipt** | Before/after values, policy decision, lineage edge, undo handle | `ActionExecutor.undo` (`apps/ontology/action_executor.py`), `/audit`, `/lineage` | PARTIAL — undo exists in-process per `ActionExecution` only: no HTTP route, no MCP tool, no list API, no cascade; `undoable` ActionTypes only; reverts `previous_values` blindly (no later-edit conflict detection). Receipts-ledger surface = `spec-only` (see screen 15 gap register) |
| **Session** | One agent operating run (tools called, context, cost) | `/intent/query`, `/intent/execute`, `/evals` | live |

Fail-closed invariants (from shipped code, non-negotiable in UI):
- Unpermitted tools are **invisible** in discovery — the UI never renders a tool the gateway would deny.
- JWT ↔ `X-Tenant-ID` mismatch → 403; the UI shows a hard denial state, never a silent empty list.
- Policy-store outage → DENY + audit write; the UI shows "governance unavailable" (degraded banner), not fake data.

---

## 2. Question map (the four crux flows)

| Your question | Screen(s) | Flow section |
|---|---|---|
| How are agent permissions granted? | **Grant Studio** + Agent Detail → Permissions tab | §3 |
| Where does a human delete/approve an agent? | **Approvals Inbox** + **Agent Control** (lifecycle) | §4 |
| Where does a human habilitate tools & permissions? | **Agent Detail → Tools tab** (governed catalog) | §5 |
| How are connectors created? | **Connector Studio** | §6 |

---

## 3. Flow — Granting agent permissions (Grant Studio)

```mermaid
sequenceDiagram
  participant H as Human (admin)
  participant GS as Grant Studio
  participant P as Policy engine (/governance + AEGIS)
  participant G as /mcp-gateway
  participant A as Agent

  H->>GS: Select agent → "Grant permissions"
  GS->>P: Draft grant (tool/resource/action, tenant scope, expiry)
  P-->>GS: Effective-permission simulation (before/after diff)
  H->>GS: Confirm (or agent requested grant → queued)
  GS->>P: Persist grant (state: pending|active)
  alt policy demands approval
    P->>H: Approval request (blast radius + policy trace)
    H->>P: Approve
  end
  P->>G: Grant active (execute:tool:<name>)
  A->>G: tools/call
  G->>P: Enforce (allow/deny) + audit + lineage
```

**Screen: Grant Studio (Tier P0)**
- Layout: agent list (left) × permission lattice (center: agent × tool × resource × action × time) + simulator (right).
- Buttons: `Grant`, `Revoke`, `Simulate effective permissions`, `Create permission set`, `Break-glass grant` (auto-expiry clock), `Export grant report`.
- States: empty (no agents), denied (not a tenant admin), degraded (policy store down → fail-closed notice), pending-approval badge per row.
- WHY (benchmark parity): Palantir's granular policy builder + Check access (`08 §7`), inverted to govern *agents* first — the capability Palantir's human-first model can't express.

## 4. Flow — Human approval & agent lifecycle (Approvals Inbox + Agent Control)

```mermaid
flowchart TD
  subgraph lifecycle["Agent lifecycle (Agent Control)"]
    C1[Create from template] --> C2[Write charter]
    C2 --> C3[Habilitate tools + grants]
    C3 --> C4[Evals gate CRUCIBLE suites]
    C4 -->|pass| C5[Canary rollout]
    C4 -->|fail| C3
    C5 --> C6[Activation approval - human]
    C6 -->|Approve| C7[Active - operates]
    C6 -->|Reject| C2
    C7 --> C8{Review}
    C8 -->|Suspend| C9[Frozen - sessions paused, grants held]
    C8 -->|Archive/Delete| C10[Typed confirmation - cascade]
    C9 -->|Resume approval| C7
    C10 --> C11[Revoke grants, kill sessions, freeze capsules, keep receipts]
  end
  subgraph inbox["Approvals Inbox (single HITL surface)"]
    I1[Pending: grants, transactions, connector mints, destructive actions]
    I2[Each item: diff preview + blast radius + lineage impact + policy trace]
    I3{Approve / Reject / Amend}
    I4[Batch rules: auto-allow X under conditions - becomes policy]
  end
  C6 -.-> I1
  I1 --> I2 --> I3
  I3 -->|Approve| C7
  I3 -->|Amend| C2
  I3 --> I4
```

**Screen: Approvals Inbox (Tier P0)** — the trust engine.
- Buttons per item: `Approve`, `Reject`, `Amend`, `Request changes`, `View policy trace`, `Preview blast radius`.
- Batch rules UI: "auto-allow `<action>` when `<conditions>`" → writes a `/governance` policy (Palantir parity: custom approval forms + single-rejection semantics, `08 §7`).
- Lifecycle kill cascade is destructive: typed confirmation (`DELETE <agent-id>`), cascade preview listing sessions/grants/capsules affected; receipts retained forever (audit law).

## 5. Flow — Habilitating tools (Agent Detail → Tools tab)

- **Governed catalog** rendered from `GET /mcp-gateway/tools/list` (80 tools today): toggle per tool → each toggle is a grant request (routes to approval per §3). Unpermitted tools are not rendered.
- Per-tool panel: description, argument schema, **risk class** (read / write / destructive), last-used audit link, per-tenant scope, expiry.
- Permission sets: bundle toggles → attach to multiple agents.
- WHY: Palantir's typed tool picker + confirm-before-write (`08 §5`) — cloned, but our tools are already permission-gated at the gateway (stricter than prompt-level scoping).

## 6. Flow — Connector minting (Connector Studio, Tier P2)

```mermaid
flowchart LR
  N[Human or agent: connect this source] --> D[Agent drafts connector + schedule]
  D --> V{Human review}
  V -->|approve config| S[Credential/secret binding - human only]
  S --> R[Register connector]
  R --> I[Agent runs ingestion - transactional]
  I --> L[Lineage appears + health checks armed]
  V -->|reject| D
```
- Live bindings: `/discovery`, `/ingestion`, `/sources`, `/scraper/v2` (40 CRUD routes, tenant-scoped).
- Hard rule: **credential/secret binding is human-only** — agents may draft config but never see or set secrets.

## 7. Permission matrix (screen × role × action)

| Screen | Tenant admin | Agent owner | Auditor | Agent (API principal) |
|---|---|---|---|---|
| Grant Studio | grant/revoke/break-glass | view own agents, request grants | read-only | request (never self-grant) |
| Approvals Inbox | approve/reject/amend + batch rules | act on own items | read-only | — (consumes outcomes) |
| Agent Control | create/suspend/archive/delete | create/suspend own | read-only | — |
| Tools tab | habilitate any | habilitate within own charter | read-only | discover permitted only |
| Connector Studio | approve + bind secrets | draft connectors | read-only | draft |
| Receipts Ledger | undo any | undo own | read-only + export | — |

## 8. States every agentic screen must render (ISO 25010 usability + fail-closed)

empty · loading (skeleton) · **denied (403/401 — hard, with reason)** · **degraded (policy store down: fail-closed banner)** · partial data (stale receipts) · pending-approval · conflict (undo vs later edit) · offline · long-text/i18n (ES-EC/EN).

## 9. Acceptance criteria (traceable)

- AC-AG-001: every grant change appears in `/audit` within 1 request; UI receipt matches.
- AC-AG-002 (REQUIRED, not yet shipped): deleting an agent revokes all grants and kills sessions
  atomically; receipts persist. Today `DELETE /capsules/installed/{id}` exists but a verified
  grant/session cascade contract is not documented in code — implementation must prove it.
- AC-AG-003 (REQUIRED FIX, verified gap): an agent can never approve its own grant.
  **Today `ApprovalService.approve` checks only status + tenant — `requester_id == approver_id` is
  NOT enforced API-side.** Must be enforced in the service (fail-closed) and the affordance hidden
  in UI. Tracked as AC-14-003 in `screens/14-approvals-inbox.md`.
- AC-AG-004: tool discovery returns only permitted tools; UI renders exactly the gateway's set
  (shipped: gateway hides unpermitted/unresolvable tools, `apps/mcp/gateway.py`).
- AC-AG-005: policy-store outage shows degraded banner + DENY; no optimistic grant rendering
  (shipped behavior: DENY + audit, `apps/core/security/enforcement_*`).
- AC-AG-006 (spec-only): approvals support amend; amended items re-enter the flow with full trace
  (no amend endpoint exists today — see screen 14 gap register).
- AC-AG-007 (spec-only): multi-approver quorum. `required_approvers_count` is stored but only 1 is
  enforced — the UI must not present multi-approver as functional until it is.

## 10. Traceability

| Requirement ID | Screen | Backend binding | Test slot |
|---|---|---|---|
| VOY-UIUX-AG-001..007 | Grant Studio / Approvals / Agent Control / Tools / Connector Studio / Ledger | `/approvals`, `/capsules`, `/mcp-gateway`, `/governance`, `/audit` | Playwright e2e + API tests (M3 wave) |
