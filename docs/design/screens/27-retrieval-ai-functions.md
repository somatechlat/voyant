# VOY-UIUX-F-27 — Retrieval & AI Functions (vector indexes · RAG playground · function catalog · embedding pipelines)

**Compliance:** ISO/IEC/IEEE 29148:2018 · ISO 9241-11 · ISO 9241-210 · ISO/IEC 25010:2023 · WCAG 2.2 AA
**Status:** **Screen specification of record (this document)** for `27-retrieval-ai-functions`.
Honesty markers used throughout: `live` / `partial` / `spec-only · gap` / `[inferred]` /
`[unverified]`. **Semantic search + index ARE live (T-02, code-checked 2026-12-16):** `POST /search/query`
(`SemanticSearchResult`) · `POST /search/index` · `GET|DELETE /search/{item_id}`
(`apps/search/api.py`, mounted `api.add_router("/search", …)`, `apps/core/api.py:70`) — **one truth
with screen 03 (O-41)**. What is `spec-only · gap` is the **managed vector-index / RAG / AI-functions
plane** only (§9): managed vector indexes, RAG answer composition, the AI function catalog and
embedding pipelines — the benchmark register records *that* class as **MISSING** ("RAG inside the
lakehouse", §11). Nothing here is claimed verified except the cited governance spine and the mounted
search routes.
**ID scheme:** requirements `VOY-27-<nnn>`; acceptance `AC-27-<nnn>`.
**Visual contract:** `docs/design/mockups/27-retrieval-ai-functions.html` (source of truth for the
UI — every button, pill and Spanish copy string in this spec is quoted from it).
**Parent docs:** `screens/07-agents-mcp-capsules.md` (verified MCP spine) · `screens/09-governance-lineage.md`
(AEGIS policy classes) · `screens/15-receipts-ledger.md` · `screens/19-workflows-scheduler.md`
(schedule honesty — O-23 sole scheduler authority; the pipeline schedule gap
`spec-only · gap: pipeline schedules not wired to the execution engine (ScrapeSchedule-only)` —
19's runner fires `ScrapeSchedule` only) · `09-AGENTIC-ADMIN.md` (§8 states,
AC-AG-003 REJECT-SELF) · `02-UIUX-SPEC.md` (VOY-UIUX-D-01/02) · `08-PALANTIR-BENCHMARK.md` (§8
must-clone #5, #12) · `research/leading-systems-benchmark.md` (§2.1 vector row, §2.1a deltas).
**Tokens:** `docs/design/tokens/voyant-tokens.json` referenced **by name only** — raw hex is a gate
violation. The LLM behind YACHAQ.AI is **LLM (configurable, System Settings)** — VOY-UIUX-D-02.

---

## 1. Purpose + user stories

This screen is where governed retrieval lives: **vector indexes** (rows, dims, source, freshness,
embedding pipeline), **index detail + rebuild jobs**, a **RAG playground** (query → retrieved chunks
with citations → answer under AEGIS policy with masked fields visibly masked), an **AI function
catalog** (AI · geospatial · forecasting, each with a policy class), **function detail** (signature,
examples, usage receipts) and **embedding pipelines** (source → chunk → embed → index) whose
schedule is honestly storage-only (`spec-only · gap: pipeline schedules not wired to the execution engine (ScrapeSchedule-only)` —
the pipeline schedule gap (19's runner fires `ScrapeSchedule` only); O-23).

- **US-27-A** *Data engineer:* "As an engineer, I rebuild `idx-docs-legal` after a stale signal, and
  the rebuild job shows duration and result — I never guess freshness; `unknown ≠ 0`."
- **US-27-B** *Analyst:* "As an analyst, I ask a question in the RAG playground and see the exact
  chunks with scores that ground the answer; personal fields show `[MASKED]` and stay masked."
- **US-27-C** *Agent (operator role):* "As an agent with granted `voyant.retrieval.*` tools, I run
  retrievals, build/rebuild indexes and draft new functions — I never publish a function to the
  catalog; a human does."
- **US-27-D** *Auditor:* "As an auditor, I trace every answer to its citations and every function
  call to its usage receipts, and I read honestly that the pipeline scheduler has no runner yet."

### 1.1 DUAL-DRIVE (VOY-UIUX-D-01) — agent lane / human lane / meeting points

| Lane | Surface on this screen | Powers | Limits |
|---|---|---|---|
| Agent-driven | YACHAQ.AI chat + tool-call cards (`voyant.retrieval.rag_query`, `voyant.retrieval.index.build` et al., §9) over the same canvas/inspector | runs retrieval with citations, builds/rebuilds indexes, drafts pipeline configs, proposes functions + policy classes, explains freshness gaps | never publishes its own function to the catalog (AC-AG-003 REJECT-SELF); never deletes an index; never changes a policy class; unpermitted tools invisible (fail-closed); never unmasks masked fields |
| Human-driven | Vector indexes rows (`Rebuild`), RAG playground (`Run RAG query`), AI function catalog table, function/index inspector (`Rebuild index`), tool-sheet (Rebuild index · Run RAG query · New pipeline · Propose function · Usage receipts · Publish function) | runs retrievals, rebuilds indexes, authors pipelines, publishes functions to the catalog, deletes indexes, changes policy classes, approves/rejects agent proposals | every mutation writes a receipt; policy-store outage blocks retrieval/publish fail-closed; publishing an agent-drafted function still passes the Approvals gate (14) as REJECT-SELF |

**Where the lanes meet:** (1) **the citation artifact** — the chunks an agent retrieves in chat are
the same rows the human sees in the RAG playground, with the same scores and the same `[MASKED]`
fields (AEGIS applies to both lanes identically); (2) **the publish gate** — `Publish function` is
human-only and the proposing agent's approve affordance is absent (AC-AG-003); (3) **shared
receipts** — agent retrievals, human rebuilds and publishes all write into the one ledger (15) with
actor typed, `audit_id`, and undo = new receipt. Answers are grounded in citations in both lanes;
masked fields never unmask in either.

### 1.2 Requirement register (shall)

| ID | Requirement (shall) | AC |
|---|---|---|
| VOY-27-001 | The vector indexes list shall render rows, dims, source, freshness and embedding pipeline per index with icon + text freshness (FRESH / STALE) | AC-27-001 |
| VOY-27-002 | Index detail shall render dims/chunks, rebuild jobs (time · result · duration) and freshness with `unknown ≠ 0` semantics | AC-27-002 |
| VOY-27-003 | The RAG playground shall render query → retrieved chunks with per-chunk citations + scores → an answer rendered under AEGIS policy with masked fields visibly `[MASKED]` | AC-27-003 |
| VOY-27-004 | The AI function catalog shall list AI · geospatial · forecasting functions, each with a policy class shown as text | AC-27-004 |
| VOY-27-005 | Function detail shall render signature, examples and usage receipts with ledger links | AC-27-005 |
| VOY-27-006 | Embedding pipelines shall render source → chunk → embed → index stages and shall disclose the schedule gap with the pipeline schedule gap (19's runner fires `ScrapeSchedule` only) `spec-only · gap: pipeline schedules not wired to the execution engine (ScrapeSchedule-only)` (O-23 — 19 is sole scheduler authority; 27 is a non-owner) | AC-27-006 |
| VOY-27-007 | `Publish function`, index delete and policy-class change shall be **human-only**; the agent lane proposes only (AC-AG-003 REJECT-SELF) | AC-27-007 |
| VOY-27-008 | The agent lane shall build/rebuild indexes, run retrieval and propose functions via granted tools, with receipts per call | AC-27-008 |
| VOY-27-009 | Every RAG answer shall carry its grounding chunks (id + source + score) and shall never answer without retrievable citations | AC-27-009 |
| VOY-27-010 | Every retrieval, rebuild, publish and policy change shall write a receipt with `audit_id`; undo shall be a new receipt (forward-only) | AC-27-010 |
| VOY-27-011 | Policy-store outage shall render the degraded fail-closed banner: retrieval and publish denied, AEGIS deny-overrides applied | AC-27-011 |
| VOY-27-012 | Stale/unknown freshness shall render `STALE` + `unknown ≠ 0` (never OK-by-default) and a dropped live channel shall disable mutating controls with an `Offline` badge | AC-27-012 |
| VOY-27-013 | A retrieval-quality eval loop shall measure grounding citations + answer quality per index version (relevance, citation coverage, pass-rate deltas across rebuilds) and surface verdicts read-only here following CRUCIBLE gate truth (O-04: `not-evaluated` fail-closed); the managed RAG plane is `spec-only · gap` until the loop ships with it | AC-27-013 |

## 2. High-fidelity annotated mock (from `27-retrieval-ai-functions.html`, abridged)

```
┌───────────────────────────────────────────────────────────────────────────┐
│ TOPBAR · 3 pane-toggles · Inbox bell · userchip "María Ruiz · Admin"       │
├──────────────┬─────────────────────────────────────────┬──────────────────┤
│ B SHELL NAV  │ C CANVAS                                │ I INSPECTOR      │
│  SQL & ◄     │ KPIs · 5 indexes · 12 AI functions ·    │ · function detail│
│  Search act. │  94% con citas · spec-only scheduler    │  ai_answer       │
│              │ D Vector indexes [Rebuild] ×3           │  AEGIS read      │
│              │   idx-docs-legal STALE 3 d              │  usage receipts  │
│              │ E RAG playground · query → citas → resp. │ Index detail     │
│              │   c-12 contrato-marco cláusula 4 · 0.82 │  [Rebuild index] │
│              │ F AI function catalog · AI/geo/forecast │  REJECT-SELF     │
│              │ G Embedding pipelines · chunk→embed→idx │                  │
├──────────────┴─────────────────────────────────────────┴──────────────────┤
│ J TOOL-SHEET · Tools · Retrieval & AI Functions: [Rebuild index]           │
│    [Run RAG query] [New pipeline] [Propose function] [Usage receipts]      │
│    [Publish function] · "YACHAQ.AI drives the same tools via J4"          │
│ K OVERLAYS · YACHAQ.AI chat (voyant.retrieval.rag_query + RECEIPT) · Inbox │
└───────────────────────────────────────────────────────────────────────────┘
```

## 3. Layout regions (→ tokens, by name only)

| Region | Purpose | Geometry / tokens |
|---|---|---|
| A Topbar | Title + mono subtitle, 3 pane-toggles, Inbox bell, userchip | `layout.content-padding`, `theme.light.surface-elevated`, `zIndex.sticky` |
| B Shell nav | Global nav, `SQL & Search` active (canon block from `20`/`22`) | `layout.sidebar-width` / `layout.sidebar-collapsed`, `theme.light.surface-sidebar` |
| C Canvas | KPI strip + four module sections | `layout.content-max`, `theme.light.surface-card`, `radius.lg` |
| D Vector indexes | index rows + `Rebuild` + freshness pills | `layout.table-row-height` (40px), `typography.family.mono` |
| E RAG playground | query · retrieved chunks · citations · answer + receipt | `theme.light.surface-input` query field, `theme.light.info-bg` citation chips |
| F AI function catalog | 4-column `dtable`: Function · Class · Policy · Last use | `theme.light.surface-card`, `radius.md` table |
| G Embedding pipelines | stage rows + schedule honesty note | `typography.family.mono` stage strings |
| I Inspector | function detail + index detail + REJECT-SELF receipt | `layout.detail-panel-width` (400px) → 48px, `theme.light.surface-input` |
| J Tool-sheet | 6 screen tools (same tools the agent drives via J4) | bottom sheet, `shadow.glass`, `radius.lg` |
| K Overlays | YACHAQ.AI chat + shared Inbox | `zIndex.modal`, `role="dialog"` pattern |

## 4. Buttons & controls (button-label parity with the mockup)

| Control | Class | Behavior |
|---|---|---|
| `Rebuild` (index row ×3) | ghost xs | Queue a rebuild of `idx-orders-emb` / `idx-docs-legal` / `idx-prices-ec` → rebuild job row (time · result · duration) + receipt |
| `Rebuild index` (inspector) | ghost sm | Same action scoped to the inspected index (`idx-docs-legal`) |
| `Run RAG query` (tool-sheet) | sm | Run the playground query → retrieved chunks + citations + AEGIS-filtered answer; receipt per run |
| `New pipeline` (tool-sheet) | sm | Draft an embedding pipeline (source → chunk → embed → index); schedule stored honestly as runner-less (`spec-only · gap: pipeline schedules not wired to the execution engine (ScrapeSchedule-only)`, parity 19 · O-23) |
| `Propose function` (tool-sheet) | sm | Draft a function + policy class → `pending-approval` (agent may also propose; both lanes REJECT-SELF on publish) |
| `Usage receipts` (tool-sheet) | sm | Open usage receipts for the inspected function (1,204 invocaciones · `r-8855 → ledger 15`) |
| `Publish function` (tool-sheet) | sm | Publish the drafted function to the catalog — **human-only**; hidden + refused fail-closed for the proposing agent (AC-AG-003) |
| `Menú` / `Inspector` / `YACHAQ.AI` (topbar) | pane toggles | Collapse/expand shell nav, detail panel, chat (shell law `00`) |
| `Inbox` bell (aria-label `Inbox`) | icon button | Opens the shared inbox overlay (parity `14`) |
| Chat/inbox shared controls | overlay window | `js-min` · `js-max` · `js-close`; inbox rows `Approve` / `Reject` / `Open`; composer + `arrow_upward` send; `YACHAQ.AI` fab (aria-label `YACHAQ.AI`) |
| Sidebar/detail `pane-collapse` | icon buttons | `js-side` / `js-detail` collapse (shell canon) |

## 5. Forms & fields

**RAG playground:** `query` (text input) `¿cuál es la política de devoluciones para precios?` ·
`retrieved` `3 chunks · idx-docs-legal · score 0.82` · `citas` `c-12 contrato-marco cláusula 4 ·
c-15 anexo B` · `answer` `bajo AEGIS policy · campos personales [MASKED]`. The answer block renders
masked fields as literal `[MASKED]` — the unmasked value is never in the payload to the client.

**Vector index row schema:** name · dims (`384` / `768`) · rows/chunks (`1.2M rows` / `420K chunks`) ·
source (`orders-mart` / `docs/contratos` / `prices_ec`) · freshness (`12 min` / `3 d` / `1 h`) ·
pipeline (`emb-orders` …). **Index detail (idx-docs-legal):** `dims / chunks` `768 · 420K` ·
`rebuild jobs` `3 · último 2026-12-16 02:00 · ok 4m12s` · `freshness` `3 d · STALE · unknown ≠ 0`.

**Function detail (ai_answer · AI class):** `signature` `ai_answer(query text, max_tokens int)` ·
`policy class` `AEGIS read · cambio human-only` · `examples` `2 · query devoluciones · query
garantías` · `usage receipts` `1,204 invocaciones · r-8855 → ledger 15`. Catalog table rows:
`ai_answer(query)` AI `AEGIS read` · `ai_extract(doc)` AI `AEGIS read+mask` ·
`geo_within(point, region)` geospatial `AEGIS read` · `forecast(series, horizon)` forecasting
`AEGIS read` — policy class per function is data, not decoration.

**Embedding pipeline fields:** `emb-orders` `orders-mart → chunk 512 → embed → idx-orders-emb ·
diario 02:00` · `emb-docs` `docs/contratos → chunk 1K → embed → idx-docs-legal · semanal` ·
`schedule` `almacenado · runner spec-only · gap (paridad 19)` (chip; the schedule detail carries the
pipeline schedule gap (19's runner fires `ScrapeSchedule` only) `spec-only · gap: pipeline schedules not wired to the execution engine (ScrapeSchedule-only)` — O-23).
**Receipt note (quoted):** "retrieval con citas · AEGIS aplicado · campos enmascarados jamás se
revelan · undo = nuevo recibo".

## 6. State matrix

| State | Rendering rule |
|---|---|
| **empty** | Editorial voice (`typography.family.editorial`, italic): "Sin índices vectoriales aún · crea un pipeline de embeddings"; catalog empty explains *no published functions* — never implies the engine is absent |
| **loading** | Skeleton rows (`theme.light.surface-card-hover`, `motion.duration.slow` shimmer) + `aria-live="polite"`; the playground shows a retrieval spinner and never a placeholder answer |
| **denied (403/401)** | Hard denial card: reason (`execute:tool:…` / AEGIS policy class), request id, "no data shown"; masked fields stay masked even in error payloads |
| **error / degraded (policy-store down)** | Fail-closed banner `theme.light.warning-bg`: "Governance unavailable — retrieval and publish are denied". `Run RAG query` and `Publish function` disabled; AEGIS deny-overrides apply (AC-27-011) |
| **partial-data** | Freshness below SLO renders `STALE` + age (`3 d`) and `unknown ≠ 0` — unknown is never OK; a retrieval with 0 chunks renders "sin chunks recuperados · reindexar", never an uncited answer |
| **pending-approval** | Agent-drafted functions/pipelines carry `pending-approval` chip + Approvals (14) link; timeout → `expired` receipt — never auto-published |
| **conflict** | Two rebuilds on one index → conflict banner, latest job wins with both job ids retained; function drafts edited concurrently create new revisions. Undo = new receipt |
| **offline** | Live channel drop → `Offline` badge within `motion.duration.slow`, mutating controls disabled, last playground answer labeled with run time; retries `motion.duration.deliberate` |
| **long-text / i18n** | ES-EC/EN; function signatures mono + truncate with full value on focus; citations wrap; `[MASKED]` is a fixed literal (never localized into a leak) |

**Index freshness lifecycle (pills):** `FRESH` (≤ freshness SLO) → `STALE` (past SLO, `unknown ≠ 0`)
→ `REBUILDING` (job running) → back to `FRESH` on success; failure returns to `STALE` with a job
error + receipt. Nothing marks an index fresh without a completed rebuild.

## 7. Permission & tenant matrix

| Action | Tenant admin | Data engineer | Auditor | Agent (API principal) |
|---|---|---|---|---|
| Read indexes / playground / catalog / receipts | ✔ | ✔ | ✔ read-only | ✔ granted `voyant.retrieval.*` only |
| `Rebuild` / `Rebuild index` | ✔ | ✔ | ✖ | ✔ build/rebuild via granted tool |
| `Run RAG query` | ✔ | ✔ | ✔ read-only runs | ✔ granted tool only |
| `New pipeline` | ✔ | ✔ | ✖ | ✔ draft only |
| `Propose function` | ✔ | ✔ | ✖ | ✔ draft only (`pending-approval`) |
| `Publish function` | ✔ **human-only** | ✔ **if not the proposer** (REJECT-SELF) | ✖ | ✖ **never** (AC-AG-003; affordance hidden) |
| Index delete | ✔ **human-only** (typed confirm) | ✔ own tenant scope | ✖ | ✖ never |
| Policy class change | ✔ **human-only** | ✖ | ✖ | ✖ never |
| Unmask masked fields | ✖ for everyone on this screen | ✖ | ✖ | ✖ never (AEGIS masking is terminal here) |

Tenant rule: every route is tenant-scoped (`X-Tenant-ID` bound to JWT; mismatch 403). Cross-tenant
index ids → 404/403, never a leak.

## 8. AGENT CONTRACT (this screen)

- **Tools invocable here (via `POST /mcp-gateway/tools/call`):** `voyant.retrieval.rag_query`,
  `voyant.retrieval.index.build|rebuild`, `voyant.retrieval.pipeline.draft`, `voyant.fn.propose`
  `[unverified]` registry spellings — pinned at implementation from `GET /mcp-gateway/tools/list`
  (80-tool verified catalog, `07 §9`). Unpermitted tools are **invisible** (fail-closed).
- **Powers:** run retrieval with citations; build/rebuild indexes; draft pipelines and functions;
  explain freshness/staleness; read usage receipts.
- **Limits (normative):** the agent never publishes its own function to the catalog (REJECT-SELF),
  never deletes an index, never changes a policy class, never unmasks masked fields, and never emits
  an answer without retrievable citations (AC-27-009). DENY is terminal per call.
- **REJECT-SELF (AC-AG-003):** `Publish function` is **human-only** — the affordance is hidden for
  the proposing agent and the service refuses the call fail-closed with a denial receipt. A
  human-published function that the agent drafted carries both actors on the receipt.
- **Execution honesty:** agent rebuilds are real jobs with results and receipts — never presented as
  fresh without completion; the playground answer always renders under AEGIS with `[MASKED]` fields
  masked in both lanes.
- **Receipts:** every gateway invocation returns `audit_id`; each retrieval, rebuild, proposal and
  publish writes a receipt + lineage edge (`action:mcp-tool.<name>` → `app:mcp-session.<session>`);
  denied calls emit no lineage. Undo = a **new** receipt (forward-only).

## 9. API bindings (honest — semantic search `live`; managed vector-index/RAG/AI-functions plane `spec-only · gap`)

| Mount | Routes | Status | Used by |
|---|---|---|---|
| `/search` | POST `/query` (`SemanticSearchResult`) · POST `/index` · GET/DELETE `/{item_id}` | `live` (`apps/search/api.py`, `apps/core/api.py:70`) — one truth with 03 (O-41) | Semantic search + index feed underpinning Regions D–F |
| `/mcp-gateway` | GET `/tools/list` · POST `/tools/call` | `live` (`07 §10`) | All agent-lane retrievals/builds/proposals |
| `/governance` | `masks`/`column-masks` · `abac/evaluate` · `classifications` | `live` (`07 §10`) | AEGIS masking + policy-class decisions behind every answer |
| `/approvals` | GET `""`; PUT `/{id}/approve|reject` | `live` (`07 §10`) | Publish gate for agent-drafted functions (REJECT-SELF enforced here) |
| Managed vector index module (list, detail, rebuild jobs, freshness) | — | **`spec-only · gap` — managed plane not mounted** (live `/search` is the semantic index, not a managed vector-index service) | Regions D + I |
| RAG module (chunk retrieval, citations, answer composition) | — | **`spec-only · gap`** | Region E; the benchmark register records this class **MISSING** |
| AI function catalog + invocation + usage receipts | — | **`spec-only · gap`** | Regions F + I |
| Embedding pipelines + schedule runner | — | **`spec-only · gap: pipeline schedules not wired to the execution engine (ScrapeSchedule-only)`** — the pipeline schedule gap (19's runner fires `ScrapeSchedule` only) (O-23 sole scheduler authority; this screen is a non-owner) | Region G |

**Gap register (honest):** semantic search + index are `live` under `/search` (T-02, one truth with
03 — O-41); what remains **MISSING** in the register is the **managed** retrieval/AI-function class
("Vector search + AI functions | RAG inside the lakehouse | **MISSING** | RDP: retrieval tools under
AEGIS policy"); the Geospatial/`ai_query()` row is **MISSING** too ("RFP: function catalog"). The
pipeline schedule is stored but nothing fires it — the pipeline schedule gap (19's runner fires `ScrapeSchedule` only) (O-23):
`spec-only · gap: pipeline schedules not wired to the execution engine (ScrapeSchedule-only)`. Example function names/signatures in
this spec are `[inferred]` placeholders pinned at implementation.

## 10. Honesty register

| Claim | Marker | Truth |
|---|---|---|
| Vector indexes, dims, chunks, freshness values | semantic index `live` (`/search`, T-02) · managed vector-index plane `spec-only · gap` | `/search/query|index` are mounted; the managed index service is not — mock values are illustrative |
| RAG answers + citations + scores | `spec-only · gap` | Managed RAG stack is **MISSING** (register); the answer block is a design contract, not shipped behavior |
| `[MASKED]` fields | `spec-only · gap` over live masking | AEGIS masking (`/governance/masks`, `result_masking`) is live; RAG-side enforcement is spec'd |
| AI function catalog names/signatures | `[inferred]` | Placeholders; policy classes map to live AEGIS classes |
| `ai_answer(query, max_tokens)` | `[inferred]` | Not a shipped signature — pinned at implementation |
| Pipeline schedule "diario 02:00" | `spec-only · gap: pipeline schedules not wired to the execution engine (ScrapeSchedule-only)` | the pipeline schedule gap (19's runner fires `ScrapeSchedule` only) (O-23 sole scheduler authority); no runner fires them |
| Usage receipts counts (1,204) | `spec-only · gap` | Illustrative; receipts ledger (15) is the intended sink and is live for other modules |

## 11. Benchmark traceability + why-we-differ

| Requirement ID | Screen surface | Benchmark anchor | Why we differ |
|---|---|---|---|
| VOY-27-001/002 | Vector indexes + index detail | `research/leading-systems-benchmark.md` §2.1 row: "Vector search + AI functions | RAG inside the lakehouse" — **MISSING**, action "RDP: retrieval tools under AEGIS policy"; §2.1a delta "confirmed (`ai_query()`, SQL forecasting over model endpoints); MISSING stands" | Our indexes are AEGIS-governed objects: freshness honest (`unknown ≠ 0`), rebuild jobs receipted, no index deleted without a human |
| VOY-27-003/009 | RAG playground + citations | `08-PALANTIR-BENCHMARK.md` §8 must-clone **#12** typed agent tool picker + confirm-before-write + citations — CLONE+AGENTIC | Answers without retrievable citations are refused; masked fields render `[MASKED]` and stay masked in both lanes |
| VOY-27-004/005 | AI function catalog + detail | §2.1a "Geospatial SQL functions" — "built-in SQL geospatial + `ai_query()`" — **MISSING**, action "RFP: function catalog" | Every function carries a policy class as data; publishing is human-only with REJECT-SELF |
| VOY-27-006 | Embedding pipelines + schedule honesty | §2.1 "Lakeflow Jobs + Table Update Triggers" — **MISSING** — "schedules are storage-only, no cron runner" | We render the gap on the screen itself using the pipeline schedule gap (19's runner fires `ScrapeSchedule` only) (`spec-only · gap: pipeline schedules not wired to the execution engine (ScrapeSchedule-only)`, O-23) instead of implying a live scheduler |
| VOY-27-002 | Index detail tabs analogue | `08-PALANTIR-BENCHMARK.md` §8 must-clone **#5** dataset object page (About/Columns/Schedules/History/Health) — CLONE | Index detail = dims/chunks + rebuild history + freshness health in one honest panel |

**Where Voyant exceeds:** retrieval under AEGIS with terminal `[MASKED]` fields · citations-or-refuse
(AC-27-009) · human-only publish with REJECT-SELF · forward-only receipts with undo-by-new-receipt ·
honest `spec-only · gap` schedule disclosure. Databricks ships vector search + `ai_query()` inside
the lakehouse; Voyant refuses any answer it cannot cite and any publish the proposing agent tries to
self-approve.

## 12. Flows — `VOY-DESIGN-10` J4 + Mermaid

**(a) COMPLETE ACTION FLOWCHART** — every module action, fail-closed + human-only gates labeled:

```mermaid
flowchart TD
  T1[Rebuild button - index row] --> RJ[Rebuild job queued]
  T2[Rebuild index button - inspector] --> RJ
  RJ -->|success| FH[Index fresh + rebuild receipt]
  RJ -->|fail| ST[Index stays STALE - unknown is never zero]
  T3[Run RAG query tool chip] --> RT[Retrieve chunks + scores]
  RT --> CQ{Citations retrievable}
  CQ -->|no| NR[No answer - reindex guidance + receipt]
  CQ -->|yes| AN[Answer under AEGIS - masked fields kept masked]
  AN --> CR[Receipt - retrieval + citations - ledger 15]
  T4[New pipeline tool chip] --> PD[Pipeline draft - source chunk embed index]
  PD --> SC[Schedule stored - runner spec-only gap]
  T5[Propose function tool chip] --> PF[Function draft + policy class]
  PF --> G1{Publish actor is the proposing agent}
  G1 -->|yes| RS[REJECT-SELF - affordance hidden + service refuses fail-closed]
  G1 -->|no - human| PB[Publish function - HUMAN ONLY gate]
  T6[Publish function tool chip] --> G1
  PB -->|reject| RJ2[Proposal refused - receipt kept]
  PB -->|publish| CT[Function live in catalog + publish receipt]
  T7[Usage receipts tool chip] --> UR[Usage receipts panel - ledger links]
  T8[Index delete / policy class change] --> G2{Human-only gate}
  G2 -->|agent| RS
  G2 -->|human| DX[Delete or class change + typed confirm + receipt]
  PS{Policy store reachable} -.->|no - fail-closed| DN[Retrieval and publish denied - degraded banner]
  FH --> LED[Receipts ledger 15 - audit_id]
  CR --> LED
  SC --> LED
  CT --> LED
  DX --> LED
  RJ2 --> LED
  DN --> LED
  LED --> UN[Undo = new receipt - forward-only]
```

- Lane rule (J4): build/rebuild/run/draft are agent-executable within grants; **publish, delete and
  policy-class change are human-only gates** and REJECT-SELF branches are fail-closed with denial
  receipts. Every terminal node is a named receipt write into ledger 15.

**(b) AGENT-LANE** (YACHAQ.AI grounds an answer and proposes a function):

```mermaid
sequenceDiagram
  participant H as Human - analyst
  participant A as YACHAQ.AI agent
  participant G as MCP gateway
  participant V as Retrieval service
  participant R as Receipts ledger 15
  H->>A: ¿Qué chunks sostienen la respuesta sobre devoluciones
  A->>G: voyant.retrieval.rag_query idx-docs-legal
  G->>V: retrieve + AEGIS mask
  V-->>G: 3 chunks - score 0.82 - masked fields kept masked
  G-->>A: citations c-12 c-15 + audit_id
  A->>V: propose rebuild idx-docs-legal + draft ai_extract_v2
  Note over A,H: REJECT-SELF — the agent never publishes its own function to the catalog AC-AG-003
  H->>V: Rebuild index + Publish function - human decides
  V->>R: rebuild + publish receipts - undo = new receipt
```

**(c) HUMAN-LANE** (parity: same artifacts + receipts, actor differs):

```mermaid
sequenceDiagram
  participant H as Human - data engineer
  participant UI as Screen 27
  participant V as Retrieval service + AEGIS
  participant R as Receipts ledger 15
  H->>UI: Run RAG query - política de devoluciones
  UI->>V: retrieve + mask + citations
  V-->>UI: 3 chunks - c-12 c-15 - score 0.82 - [MASKED] kept
  H->>UI: Rebuild index idx-docs-legal - STALE 3 d
  H->>UI: Propose function + Publish function - HUMAN ONLY
  UI->>R: retrieval + rebuild + publish receipts - identical shape to agent lane
  H->>UI: Usage receipts - ledger links r-8855
```

## 13. Accessibility (WCAG 2.2 AA · EN 301 549)

- Focus ring: `border.width.focus-ring` (2px) `theme.light.border-focus` + 2px offset, always
  visible (2.4.7); index rows, catalog table, inspector and tool-sheet reachable in §3 order.
- Color never the only signal (1.4.1): freshness pills are icon + text (`FRESH` / `STALE`), policy
  classes render as words, citations carry chunk ids as text.
- The catalog is a real `<table>` with header semantics (`dtable`); citation chips are list items
  readable in order.
- Contrast AA on both themes (`theme.light.brand-text` / `theme.dark.brand-text`); `[MASKED]` literal
  passes contrast and is never conveyed by color alone.
- Live regions: retrieval results announce via `aria-live="polite"`; refused uncited answers and
  degraded banners via `role="alert"` when blocking.
- Icon-only controls (inbox bell, chat fab, pane-collapse) carry aria-labels (`Inbox`, `YACHAQ.AI`).
- Motion: `motion.duration.*`; `prefers-reduced-motion: reduce` → `motion.duration.reduced` (2.3.3).
- Targets ≥24×24 CSS px on `Rebuild` rows and tool chips (2.5.8).
- Errors identified + described in text (3.3.1/3.3.3): zero-chunk retrievals, rebuild failures and
  publish refusals state cause + next action inline.

## 14. Telemetry + acceptance criteria

Telemetry (to `/alerting` + audit): `retrieval.index.viewed`, `retrieval.index.rebuild.requested|completed|failed`,
`retrieval.rag.query` (+ `citations`, `masked_fields`), `retrieval.rag.refused_uncited`, `retrieval.fn.proposed|published|rejected`,
`retrieval.fn.invoked` (+ `policy_class`), `retrieval.pipeline.drafted`, `retrieval.schedule.gap_rendered`,
`retrieval.reject_self`, `policy_store.unavailable`. Every event carries tenant, actor (human/agent),
`audit_id`, policy class; zero model-brand strings (VOY-UIUX-D-02).

| AC | Statement |
|---|---|
| AC-27-001 | The vector indexes list renders rows, dims, source, freshness and pipeline per index with FRESH/STALE pills as icon + text; `idx-docs-legal` renders `STALE` with age `3 d`. |
| AC-27-002 | Index detail renders `dims / chunks`, rebuild jobs (`3 · último 2026-12-16 02:00 · ok 4m12s`) and freshness with `unknown ≠ 0` — stale/unknown never renders as OK. |
| AC-27-003 | The RAG playground renders query → retrieved chunks with per-chunk ids + scores → an answer under AEGIS with masked fields literally `[MASKED]` in the client payload. |
| AC-27-004 | The catalog lists `ai_answer(query)` AI · `ai_extract(doc)` AI · `geo_within(point, region)` geospatial · `forecast(series, horizon)` forecasting, each with its policy class as text. |
| AC-27-005 | Function detail renders `signature`, `examples` and `usage receipts` (`1,204 invocaciones · r-8855 → ledger 15`) with working ledger links. |
| AC-27-006 | Embedding pipelines render source → chunk → embed → index stages and render `schedule · almacenado · runner spec-only · gap (paridad 19)` (chip copy pinned to the mockup; read per-schedule — this schedule's runner is a gap) with the schedule detail carrying the pipeline schedule gap (19's runner fires `ScrapeSchedule` only) `spec-only · gap: pipeline schedules not wired to the execution engine (ScrapeSchedule-only)` (O-23) — the UI never implies a live scheduler. Pre-fix record (kept): the schedule detail carried 19's canonical gap string `spec-only · gap: scheduler not implemented (storage-only)` and nothing fired the schedule — **superseded 2026-12-17 (PKG-W1 FLIP):** 19's in-repo runner (`SchedulerRunner.tick`) fires `ScrapeSchedule` only, so 27's embedding schedules render the pipeline schedule gap (`PIPELINE_SCHEDULER_GAP`, `dashboard/src/lib/dataops-api.ts`) |
| AC-27-007 | `Publish function`, index delete and policy-class change are human-only; the proposing agent sees no publish affordance and the service refuses fail-closed with a denial receipt (AC-AG-003 REJECT-SELF). |
| AC-27-008 | The agent lane may build/rebuild indexes, run retrieval and propose functions via granted `voyant.retrieval.*` tools, each call returning `audit_id` and writing a receipt. |
| AC-27-009 | No RAG answer renders without retrievable citations (chunk id + source + score); a zero-chunk retrieval renders "sin chunks recuperados · reindexar" and refuses to answer. |
| AC-27-010 | Every retrieval, rebuild, proposal and publish writes a receipt with `audit_id` to ledger 15, and undo is recorded as a new receipt (forward-only). |
| AC-27-011 | Policy-store outage renders the degraded fail-closed banner disabling `Run RAG query` and `Publish function`, with AEGIS deny-overrides applied server-side. |
| AC-27-012 | Stale indexes render `STALE` + `unknown ≠ 0`, and a dropped live channel sets the `Offline` badge within `motion.duration.slow` while keeping the last answer readable with its run timestamp. |
| AC-27-013 | The retrieval-quality eval loop measures grounding citations and answer quality per index version, renders pass-rate deltas across rebuilds read-only, and reports `not-evaluated` fail-closed (never a silent pass); until it ships, the surface carries `spec-only · gap`. |
