# VOYANT-DESIGN-10 — End-to-End Flows & Flowcharts (Master Catalog)

**Compliance:** ISO/IEC/IEEE 29148:2018 · ISO 9241-210 (human-centred design lifecycle) · ISO/IEC 25010:2023
**Status:** Specification of record. All flows bind to live endpoints unless tagged `spec-only (M3)`.
**Parent docs:** `08-PALANTIR-BENCHMARK.md` · `09-AGENTIC-ADMIN.md`. Swimlanes: **Human / Agent / Platform**.

---

## 1. Journey index

| ID | Journey | Type | Primary screens | Live API spine |
|---|---|---|---|---|
| J1 | Explore org data → bring back full ontology | Agentic mission | Mission Control, Ontology Expedition Canvas, 04-ontology | `/intent/query`, `/discovery`, `/search`, `/ontology`, `/versioning` |
| J2 | Agent transaction → approval → receipt → undo | Governed write | Approvals Inbox, Receipts Ledger | `/intent/execute`, `/approvals`, undo, `/audit`, `/lineage` |
| J3 | Agent provisioning (create → tools → grants → evals → live) | Admin | Agent Provisioning Studio, Grant Studio, Tools tab | `/capsules`, `/mcp-gateway`, `/evals`, `/governance` |
| J4 | Connector minting | Admin + ingestion | Connector Studio, 02-sources-jobs | `/discovery`, `/ingestion`, `/sources`, `/scraper/v2` |
| J5 | Incident: kill, revoke, forensics | Ops | Mission Control, Kill & Forensics, 09-governance-lineage | `/audit`, `/lineage`, `/capsules` (suspend), `/approvals` |
| J6 | Expedition discovery → promote to ontology | Agentic + review | Ontology Expedition Canvas, Promotion Review | `/discovery`, `/ontology`, `/versioning` (ODL export) |
| J7 | Data pipeline change → proposal → merge → build | Human+agent | 05-pipelines-versioning | `/workflows`, `/versioning` |
| J8 | Report ask → sourced answer (YACHAQ promise) | Agentic | Agent rail (global), Provenance Ledger | `/intent/query`, `/search`, `/lineage` |

---

## 2. J1 — "Explore the whole organization and bring back the full ontology"

```mermaid
sequenceDiagram
  participant H as Human
  participant R as Agent rail (global)
  participant IE as Intent engine (/intent)
  participant T as Tool fleet (/mcp-gateway, 80 tools)
  participant C as Ontology Expedition Canvas
  participant O as Ontology (/ontology + /versioning)

  H->>R: "Explore all org data, bring back the full ontology"
  R->>IE: /intent/query (plan: discover → profile → cluster → propose)
  IE-->>R: validated plan (steps, tools, scopes) + cost estimate
  R->>H: Plan preview → Approve mission (or auto-allow policy)
  loop Expedition steps (multi-step, resumable)
    IE->>T: tools/call (discovery, profiling, search)
    T-->>C: live findings (sources, clusters, candidate types/links)
    C-->>H: graph materializes live on canvas
  end
  IE-->>C: candidate ontology (types, links, properties, evidence)
  H->>C: Review discoveries (accept/reject/adjust per element)
  H->>O: Promote to Ontology (versioned commit)
  O-->>H: receipt + lineage + ODL export handle
```

Swimlane summary: Human asks + reviews + promotes · Agent plans + explores + proposes (never commits silently) · Platform enforces grants, logs receipts, versions ontology. **Palantir delta:** Foundry requires human modeling first; here the ontology is an *output* (`08` thesis).

Edge cases: partial results (sources unreachable → partial banner, fail-closed on permission errors); plan rejection → revise loop; mission cost cap → step-level pause for approval; duplicate candidates → merge review.

## 3. J2 — Agent transaction → approval → receipt → undo

```mermaid
flowchart TD
  A[Agent proposes transaction via /intent/execute] --> B{Policy decision AEGIS}
  B -->|auto-allow| E[Execute via tool]
  B -->|requires approval| C[Approvals Inbox item - diff + blast radius + lineage impact]
  C --> D{Human - Approve / Reject / Amend}
  D -->|Approve| E
  D -->|Amend| A
  D -->|Reject| Z[Receipt of rejection - audited]
  E --> F[Receipt written - before/after, policy trace, lineage edge]
  F --> G[Receipts & Undo Ledger row — spec-only surface]
  G --> H{Later review}
  H -->|Undo single — shipped in-process only| I[Inverse action + new receipt]
  H -->|Undo cascade — spec-only| J[Cascade preview → confirm → chained inverses]
  I --> K[Lineage + audit updated]
  J --> K
```
Edge cases: conflict on undo (later dependent edits → blocked with explanation, offer amend) —
**spec-required**: shipped `ActionExecutor.undo` reverts `previous_values` blindly with no
later-edit conflict detection; the conflict UX is required behavior, not delivered (gap register
`screens/15-receipts-ledger.md`). Shipped undo is per-`ActionExecution`, `undoable` ActionTypes
only, no HTTP/MCP surface yet. Policy-store outage during decision → DENY + audit (shipped fix);
tenant mismatch → 403 hard denial.

## 4. J3 — Agent provisioning (the admin product)

Covered in depth in `09-AGENTIC-ADMIN.md` §4 sequence + §3 grants + §5 tools. Summary lane:

```mermaid
flowchart LR
  T[Template] --> CH[Charter - mission, limits, scopes]
  CH --> TL[Tools tab - habilitate from 80-tool catalog]
  TL --> GR[Grant Studio - permissions, expiry, permission sets]
  GR --> EV[Evals gate - CRUCIBLE suites must pass]
  EV --> CA[Canary rollout]
  CA --> AP[Activation approval - human]
  AP --> LIVE[Active - Mission Control visible]
```

## 5. J4 — Connector minting

See `09-AGENTIC-ADMIN.md` §6. Add ingestion lanes: agent drafts schedule → human binds secret → transactional sync runs (aborted-txn semantics, parity `08 §3`) → lineage + health checks arm automatically.

## 6. J5 — Incident: freeze, kill, forensics

```mermaid
sequenceDiagram
  participant H as Human (incident commander)
  participant MC as Mission Control
  participant AG as Agent fleet
  participant F as Kill & Forensics
  participant AU as /audit + /lineage

  H->>MC: Detect anomaly (fleet feed / alert)
  H->>MC: Freeze (global kill) or per-agent Suspend
  MC->>AG: sessions paused, grants held (fail-closed)
  H->>F: Open session replay (what agent saw/called, policy decisions)
  F->>AU: snapshot session + export evidence pack (audit + lineage + receipts)
  H->>MC: Revoke grants / archive agent (typed confirmation, cascade)
```
Parity anchor: Audit Explorer self-logging + scoped sessions (`08 §7`); delta: replay includes the agent's exact context window (Palantir Agent Manager timeline `08 §5`).

## 7. J6 — Expedition → Promotion (the money shot)

Merge of J1's review stage into a first-class flow: candidate types/links arrive with **evidence badges** (source record + derivation chain) → human accepts per element or bulk → versioned ontology commit via `/versioning` → ODL portable export. Rejected candidates stay in the expedition record (learning loop, feeds `/evals`).

## 8. J7 — Pipeline change → proposal → merge → build (human+agent)

Parity clone of Palantir Global Branching (`08 §3`): agent or human edits DAG → proposal (description, split diff) → checks (conflicts, expectations FAIL/WARN) → reviews with marks → merge with build options → Build details (Gantt, replay guards). Agent may draft + explain; **merge approval is human**.

## 9. J8 — Report ask → sourced answer (YACHAQ promise: "cita fuentes reales")

```mermaid
flowchart LR
  A[Human asks for report/number] --> B[Agent query via /intent/query]
  B --> C[Retrieval - /search, /sql, objects]
  C --> D[Answer + citations]
  D --> E[Provenance badge per number → source record, query, derivation chain]
  E --> F{Human - trust / challenge}
  F -->|challenge| G[Open lineage path + raw source]
  F -->|trust| H[Save as dashboard/playbook]
```

## 10. Cross-cutting interaction contracts (all flows)

- **Undo/receipts** on every write (J2 spine) — *scope honesty:* shipped undo is per-action, in-process;
  the global ledger + cascade + conflict UX are spec-required (gap registers in screens 15/07). · **approvals routing** policy-driven · **fail-closed rendering** (§8 of 09) · **deep-link URLs** for every screen (parity `08 §2`) · **keyboard map** + command palette (Cmd+K) global · **agent rail** is the only conversational surface (no separate chat app) · **cost/latency telemetry** per mission step (Model & Cost Ops, Tier P2).

## 11. Requirement traceability

| Flow | Requirement IDs (to be issued in 02-UIUX-SPEC) | Screen files | Test slots |
|---|---|---|---|
| J1–J8 | VOY-UIUX-F-### per screen + VOY-UIUX-AG-001..006 (09 §10) | screens/* | Playwright e2e + API tests (M3 wave) |
