# RFP-S23 — Databases (OLTP · branches · PITR · Data API/RLS · agent state)

**Chapter ID:** RFP-S23 · **Bound spec (normative annex):** `docs/design/screens/23-databases.md`
**Bound mockup:** `docs/design/mockups/23-databases.html`
**Pillar:** Pillar 7 — Verticals A (RFP-SCOPE §1: "Databases (23): OLTP + branches + PITR + Schema
Diff + Data API/RLS; human-only merge/restore, agent branches isolated, prod-write DENY
(VOY-23-009); snapshot/PITR/UNDROP taxonomy (MotherDuck + Lakebase)").
**PKG/M milestone:** PKG-V1 (Databases vertical) · **M6** per RFP-00 §5.
**Status:** `draft · pending user approval gate` — NO CODE before user approval (RFP-00 §1 law 8).
**Compliance:** ISO/IEC/IEEE 29148:2018 (shall-style, verifiable, traceable) · RFP-00 §2 conventions.

---

## §1 Scope binding (single-owner per adjudication)

This screen is the single owner of the OLTP/database plane (new plane, `spec-only · gap` until the
backend ships) and binds two platform-wide laws as its core gates:

- **Merge / restore are `human-only`.** `Fusionar` (merge to `main`) and `Activar restore` are
  typed-confirm human verbs (VOY-23-004/005); the agent drafts the branch or the restore point,
  checks prove it, the human decides (Palantir Branch→Proposal→Checks→Merge CLONE+AGENTIC —
  `08-PALANTIR-BENCHMARK.md` §8 #7; the benchmark records dataset-branch merge as *verified
  nonexistent* there).
- **VOY-23-009 production-write DENY.** The agent may read under RLS, create isolated agent
  branches and propose schemas; ANY production write is refused `fail-closed` with a denial
  receipt and no lineage edge. This is the screen's agent-lane ceiling and it is enforced twice
  (REJECT-SELF: hidden affordance AC-AG-003 + service DENY).
- **Schema Diff / schema proposals** route to 04's Promotion Review (REJECT-SELF) for ontology
  elements — deep link only (annex binding); proposal/reject here writes one receipt each.

What this screen does NOT own (deep links, §6): ontology promotion of schema objects = **04** ·
receipts ledger + undo = **15** (O-13/O-15) · approvals queue decisions = **14** · agent fleet and
grant lifecycle = **07** · policy authoring / N-02 = **09** · vector/RAG retrieval = **27** ·
compute cost measurement = **20** (O-08).

## §2 Functional requirements

| RFP ID | Obligation (shall) | VOY-* | AC-* | Mockup element | Competitive evidence |
|---|---|---|---|---|---|
| RFP-S23-001 | The instance list shall render every database instance with state, size/compute class, region and cost/hour — or `unavailable` on feed failure, never fabricated | VOY-23-001 | AC-23-001 | `23 · Database instances · pg-core-01 · 0.58 USD/h · RUNNING` | benchmark §2.1a **Lakebase** row — status **MISSING** (RDP: OLTP + persistent agent-state layer) — CLONE target |
| RFP-S23-002 | The SQL editor + schema browser shall render connection, query text and schema objects; agent queries are read-only under row-level security and agent write statements are refused `fail-closed` with a denial receipt | VOY-23-002 | AC-23-002 | `23 · SQL editor · schema browser · [Ejecutar] [Explain] · solo lectura para agentes` | `08-PALANTIR-BENCHMARK.md` §8 **#10** Inline Action Form/Table (governed write-back) — CLONE |
| RFP-S23-003 | The branches panel shall render a git-like branch list including isolated agent branches with inherited permissions, provenance and freshness | VOY-23-003 | AC-23-003 | `23 · Ramas · branching like code · agent/explorador-01 · AGENT` | benchmark §2.1a Lakebase row — "the database that scales automatically and branches like code" + "agent branches" — CLONE+AGENTIC |
| RFP-S23-004 | Branch lifecycle (`Crear rama` · `Fusionar` · `Drop`) shall be available per branch; **drop-with-data and merge-to-production are `human-only`** with typed confirm (`DROP <branch>` shown verbatim) | VOY-23-004 | AC-23-004 | `23 · branch row [Fusionar] [Drop]` | `08-PALANTIR-BENCHMARK.md` §8 **#7** Branch → Proposal → Checks → Merge — CLONE+AGENTIC (merge verified nonexistent there; we ship it gated) |
| RFP-S23-005 | The PITR card shall offer "restore to isolated branch" with validation before activation; **`Activar restore` is `human-only`** and never automatic | VOY-23-005 | AC-23-005 | `23 · PITR · restore a rama aislada · [Activar restore] · PENDING` | `08-PALANTIR-BENCHMARK.md` §8 **#5** Dataset object page (Compare/Time Travel) — CLONE |
| RFP-S23-006 | Read replicas and extension status (PostGIS · pgvector) shall render per instance with lag/health, or `unavailable` — never fabricated versions or lags | VOY-23-006 | AC-23-006 | `23 · Réplicas · Data API · extensiones · pg-core-01-ro · lag 1.2s` | benchmark §2.1a Lakebase row + §2.1 "Serverless compute" (`partial`) |
| RFP-S23-007 | Data API endpoints shall render with their row-level security policies; **creating a production endpoint is `human-only`** and a branch endpoint is labeled as such | VOY-23-007 | AC-23-007 | `23 · Data API · api://pg-core-01 · REST + row-level security · 3 políticas` | benchmark §2.1a "PostgREST API + RLS" + §2.1 "Vector search + AI functions" (MISSING, pgvector adjacency) — CLONE |
| RFP-S23-008 | The agent persistent memory/state namespace table shall state for each namespace where it lives, who can read and who can write, with `human-only` and append-only rows labeled in text | VOY-23-008 | AC-23-008 | `23 · Memoria persistente de agentes · Namespace/Vive en/Lee/Escribe` | benchmark §2.1a "agent branches" + §2.1 "Serverless compute" — EXCEED (governance): no leading system renders where agent state lives and who can read it |
| RFP-S23-009 | The agent may query (read under RLS), create isolated agent branches and propose schemas; any production write is refused `fail-closed` with a denial receipt and no lineage edge | VOY-23-009 | AC-23-009 | `23 · agent lane ceiling · escritura en main es human-only` | register §1.1 fail-closed law; `CR5`/`CR6` agent-write ceilings; RFP-SCOPE §1 Pillar 7 binding |
| RFP-S23-010 | REJECT-SELF shall be enforced twice for merge and proposal decisions: affordance (incl. keyboard shortcuts) hidden for the requester (AC-AG-003) and service DENY `fail-closed` | VOY-23-010 | AC-23-010 | `23 · [Fusionar] [Aplicar] hidden for requester` | register §1.1 REJECT-SELF ("no vendor hides the affordance or denies self-approval anywhere" — CR3/CR5) |
| RFP-S23-011 | Every mutating action (instance create/delete, branch create/merge/drop, restore activation, endpoint create/revoke, schema apply/reject) shall write exactly one receipt (actor, lane, before/after, undo handle); undo is a new receipt (forward-only) | VOY-23-011 | AC-23-011 | `23 · RECEIPT bands` + `Inbox · Updates & receipts` | `08-PALANTIR-BENCHMARK.md` §8 **#3** action types spine (undo + action log) + §4 exceed matrix "Receipts + undo ledger" — EXCEED |
| RFP-S23-012 | The screen shall enforce tenant binding (JWT↔`X-Tenant-ID` mismatch → hard 403 card), label every unverified claim (`spec-only · gap` / `[inferred]` / `[unverified]`) and carry no model-branding string (VOY-UIUX-D-02) | VOY-23-012 | AC-23-012 | `23 · 403 card · fail-closed banner` | honesty-markers law (RFP-00 §1 law 7); RFP-NF-008 tenant binding |

## §3 HITL gates (merge · restore · endpoints — solo humano)

| Gate | Human-only verb | REJECT-SELF site (hidden affordance + service DENY + denial receipt) | Queue type (14) | Binding |
|---|---|---|---|---|
| Merge to `main` | `Fusionar` (typed confirm) | requester's `Fusionar`/`Aplicar` affordances + shortcuts hidden (AC-AG-003) and the service refuses `fail-closed` | `db_change`-class (§5 enum, `spec-only · gap` + interim `tipo pendiente` chip) | VOY-23-004/010 · AC-23-004/010 |
| Drop branch with data | `Drop` (typed `DROP <branch>` shown verbatim) | agent lane has no drop-with-data affordance | `db_change`-class | VOY-23-004 · AC-23-004 |
| Restore activation | `Activar restore` (validated in isolated branch first) | agent proposes the restore point only; activation attempt → DENY + denial receipt | `data_release`-class (§5 enum, `spec-only · gap`) | VOY-23-005 · AC-23-005 |
| Production endpoint creation | endpoint create form | agent may create branch endpoints labeled as such; production endpoint create → DENY | `db_change`-class | VOY-23-007 · AC-23-007 |
| Schema apply to production | `Aplicar` (proposal → human) | agent proposes schemas only; apply hidden + service DENY | `db_change`-class | VOY-23-002/010 · AC-23-002/010 |

Cross-cutting: **G-15** — undo authority is human per 15's matrix (AC-15-007); every undo here is a
new inverse receipt. **T-05** — the API-side requester≠approver compare in
`apps/approvals/services.py` is a REQUIRED implementation item; no surface may claim "enforced
API-side" as current fact.

## §4 Dual-drive + honesty obligations

**Both lanes (VOY-UIUX-D-01):** the agent lane reads under RLS, creates isolated agent branches
(`agent/<name>`), proposes restore points and schemas and drafts branch comments; the human lane
holds merge, drop-with-data, restore activation and production endpoint creation. One receipt
shape both lanes (actor, lane, before/after, policy verdicts, undo handle) in ledger 15. REJECT-SELF
enforced twice on every gate above. Production writes are DENY'd `fail-closed` to the agent lane —
per-call terminal. **VOY-UIUX-D-02:** zero model-brand strings.

**Gap markers that MUST render on this screen:**

- `spec-only · gap` on the whole database plane backend — instances, branches, PITR, Data API are
  new surfaces with no verified backend (VOY-23-012 honesty labels; RFP-SCOPE §3 gaps register:
  23 plane = `spec-only · gap`).
- `spec-only · gap` on the Data API contract band (mockup RECEIPT band: "endpoint de producción es
  human-only · el agente solo consulta · spec-only · gap en el contrato de API").
- `[unverified]` on Lakebase-context claims carried verbatim from the benchmark ("not a Postgres
  fork" context) — never cloned blind (annex §11 honesty note).
- Instance/replica/cost feeds render `unavailable` with last-success timestamp on feed failure —
  never fabricated versions, lags or costs (VOY-23-001/006 · N-02 semantics, cited from `09 §8`).
- Every unverified claim carries `spec-only · gap` / `[inferred]` / `[unverified]`; no affordance
  implies a live database plane.

## §5 Screen-specific non-functional rows

| RFP ID | Non-functional row | VOY-* / anchor | Evidence / binding |
|---|---|---|---|
| RFP-S23-N01 | Fail-closed ceiling: agent production-write attempts are denied at the service with zero result leakage and no lineage edge; policy-store outage disables every mutating control | VOY-23-009 · AC-23-009 | RFP-00 §1 law 5; register §1.1 |
| RFP-S23-N02 | Tenant binding on every route (`X-Tenant-ID` ↔ JWT; mismatch → 403 `tenant-binding` card; cross-tenant ids → 404/403, never a leak) | VOY-23-012 · AC-23-012 | RFP-NF-008; annex §8 |
| RFP-S23-N03 | Restore safety invariant: activation never precedes validation in an isolated branch; restore is never automatic under any condition | VOY-23-005 · AC-23-005 | MotherDuck + Lakebase snapshot/PITR/UNDROP taxonomy (RFP-SCOPE §1 Pillar 7) |
| RFP-S23-N04 | Every console action here shall have a CLI verb and an agent (MCP) verb — branch create, query, restore-propose included (human-only verbs stay human in every lane) | VOY-23-002/004 | RFP-NF-009 parity law (Pillar 9) |
| RFP-S23-N05 | Exactly one receipt per mutating action with undo handle; undo is a new receipt, never a rewrite (forward-only) | VOY-23-011 | receipts law (RFP-00 §1 law 6) |
| RFP-S23-N06 | Permission-filtered instance/branch views never leak unauthorized instances; agent branch data stays isolated to its branch (provenance + freshness visible) | VOY-23-003/008 | RFP-NF-008; annex §8 |
| RFP-S23-N07 | WCAG 2.2 AA: state pills (`RUNNING`/`IDLE`/`PROD`/`AGENT`/`STALE`) = icon + label + text; typed-confirm strings render verbatim for screen readers | VOY-23-012 | RFP-NF-006 · annex §13 |

## §6 Out of scope / owned elsewhere (deep links, never a second state machine)

| Capability | Owner | This chapter shows |
|---|---|---|
| Ontology promotion of schema objects (O-34-class) | **04** | schema proposals deep-link Promotion Review (REJECT-SELF there) |
| Receipts ledger + undo (O-13/O-15) | **15** | receipts referenced, never re-rendered |
| Approvals queue + decisions (O-11) | **14** | db_change/data_release items created here; 14 decides |
| Agent fleet / grant lifecycle (O-02/O-42) | **07** | agent branch tool ceilings (9/12 tools) come from grants |
| Policy authoring + N-02 (O-16/O-45) | **09** | RLS policy verdicts consumed (AEGIS `live` evaluation), N-02 cited never restated |
| Vector/RAG retrieval (27) | **27** | pgvector extension status only; retrieval quality is 27's |
| Compute/spend measurement (O-07/O-08) | **20** (compute) · **24** (agent/LLM) | instance cost/hour is a rendered feed, not a spend truth |

## §7 Traceability completeness

Programmatic count of the annex `docs/design/screens/23-databases.md`: **12 requirement-register
VOY-\* IDs** (VOY-23-001…012) and **12 AC IDs** (AC-23-001…012). The annex also cites the shared
platform IDs VOY-UIUX-D-01 / VOY-UIUX-D-02 and VOY-DESIGN-10 (bound in §4 here and in RFP-00 §1).

**All 12 covered** by §2 rows RFP-S23-001…012 (…; zero uncovered). Every row binds a VOY-* and its
AC-*; obligations without a VOY-* anchor are reported as flags in the REPORT, never silently added
as rows.
