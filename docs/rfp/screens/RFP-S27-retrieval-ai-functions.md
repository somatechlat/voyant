# RFP-S27 — Retrieval & AI Functions

**Chapter ID:** VOYANT-RFP-S27-2026-12-16 · **Bound spec (normative annex):**
`docs/design/screens/27-retrieval-ai-functions.md` · **Bound mockup:**
`docs/design/mockups/27-retrieval-ai-functions.html` · **Pillar:** RFP-SCOPE §1 Pillar 7 — Verticals A
(Retrieval 27: retrieval-quality eval loop, grounding w/ citations, function catalog) ·
**Package/milestone:** PKG-V2 Docs + Retrieval vertical · M6 (RFP-00 §5 — "vertical planes with their
gates").
**Status:** `draft · pending user approval gate` (RFP-00 §7) · **Compliance:** ISO/IEC/IEEE 29148:2018
(shall-style, verifiable, traceable) · **Laws:** VOY-EXC-LAW-01/02 · VOY-UIUX-D-01 dual-drive ·
VOY-UIUX-D-02 LLM-agnostic · fail-closed · receipts-or-it-did-not-happen · honesty markers permanent.
Where this chapter and the annex state the same obligation the IDs agree; the annex carries the full
text (registers, mocks, states) and this chapter carries the verifiable shall-row (RFP-00 §0).

---

## §1 Scope binding

**Owns (per adjudication `docs/design/research/2026-12-16-overlap-adjudication.md` T-02 reword +
O-41 one-search-truth).** Semantic search + index ARE live and state exactly one truth with screen 03:
`POST /search/query` (`SemanticSearchResult`) · `POST /search/index` · `GET|DELETE /search/{item_id}`
(`apps/search/api.py`, mounted `apps/core/api.py:70`) — **one truth statement, never two** (O-41).
What this screen owns is the **managed vector-index / RAG / AI-functions plane** — managed vector
indexes + rebuild jobs + freshness, RAG answer composition with citations, the AI function catalog
(policy class per function), and embedding pipelines — which is honestly `spec-only · gap` (annex §9;
the benchmark register records that class **MISSING**). The T-02 wrong claim ("no vector engine
exists in the repo") is dead: this chapter never repeats it.

**Schedule honesty (O-23).** Screen 19 is the sole scheduler authority. Embedding-pipeline schedules
render 19's canonical gap label `spec-only · gap: scheduler not implemented (storage-only)` + the
standard clause `target: Kestra via PKG-W1 adapter (not shipped) · flows created disabled: true ·
trigger-enable = approval item` (lead ruling 2026-12-16). This screen never renders an affordance
implying a firing cron and never writes schedule state of its own.

**Deep links instead of duplicates.** 03 = live search/index truth · 19 = schedule authority + gap
string · 09 = AEGIS policy classes, masks, N-02 invariant (cited, never restated) · 14 = publish gate
for agent-drafted functions · 15 = receipts ledger · 24 = shared tool-call/policy-trace row (O-06,
one shared read-only component). Policy authoring/ABAC builder stays 09's (O-16): 27 assigns a
policy *class* to a function; it never authors policy artifacts.

## §2 Functional requirements

| RFP ID | Obligation (shall) | VOY-* | AC-* | Mockup element | Competitive evidence |
|---|---|---|---|---|---|
| RFP-S27-001 | The vector indexes list shall render rows, dims, source, freshness and embedding pipeline per index, with freshness as icon + text (FRESH / STALE) | VOY-27-001 | AC-27-001 | 27 · region D · Vector indexes table + `Rebuild` ×3 | benchmark §2.1 vector-search row **MISSING** ("RAG inside the lakehouse") + §2.1a delta ("MISSING stands") |
| RFP-S27-002 | Index detail shall render dims/chunks, rebuild jobs (time · result · duration) and freshness under `unknown ≠ 0` semantics | VOY-27-002 | AC-27-002 | 27 · region I · Index detail + `Rebuild index` | 08-PALANTIR-BENCHMARK §8 must-clone #5 dataset object page (About/Columns/Schedules/History/Health) |
| RFP-S27-003 | The RAG playground shall render query → retrieved chunks with per-chunk citations + scores → an answer composed under AEGIS policy with masked fields visibly `[MASKED]` | VOY-27-003 | AC-27-003 | 27 · region E · RAG playground + `Run RAG query` | 08 §8 must-clone #12 (typed tool picker + confirm-before-write + citations) · CR5 grounding-w/-citations match (Palantir) |
| RFP-S27-004 | The AI function catalog shall list AI · geospatial · forecasting functions, each with its policy class rendered as text | VOY-27-004 | AC-27-004 | 27 · region F · AI function catalog dtable | benchmark §2.1a Geospatial/`ai_query()` row **MISSING** → action "RFP: function catalog" |
| RFP-S27-005 | Function detail shall render signature, examples and usage receipts with working ledger links | VOY-27-005 | AC-27-005 | 27 · region I · function detail `ai_answer` + `Usage receipts` | register §1.1 receipts row (CR2 · CR3 · CR7 — "zero of 10 studied surfaces show a receipt ledger") |
| RFP-S27-006 | Embedding pipelines shall render source → chunk → embed → index stages and shall disclose the schedule gap with 19's canonical gap string `spec-only · gap: scheduler not implemented (storage-only)` + its standard clause (O-23) | VOY-27-006 | AC-27-006 | 27 · region G · Embedding pipelines · schedule chip `almacenado · runner spec-only · gap (paridad 19)` | benchmark §2.1 "Lakeflow Jobs + Table Update Triggers" **MISSING** ("schedules are storage-only, no cron runner") · register §4.2 real-firing-scheduler pick (Kestra + Snowflake Tasks + Flights + IOMETE) |
| RFP-S27-007 | `Publish function`, index delete and policy-class change shall be **human-only**; the agent lane shall only propose (AC-AG-003 REJECT-SELF enforced twice) | VOY-27-007 | AC-27-007 | 27 · region J · `Publish function` (+ inspector delete / policy-class change) | CR5 ("deploy … = typed confirm + REJECT-SELF"; no vendor denies self-approval) · register §1.1 REJECT-SELF row (CR3 · CR5) |
| RFP-S27-008 | The agent lane shall build/rebuild indexes, run retrieval and propose functions via granted `voyant.retrieval.*` tools, with a receipt per call | VOY-27-008 | AC-27-008 | 27 · region K · YACHAQ.AI tool-call cards | register §1.1 dual-drive parity row (CR2–CR5) · VOY-UIUX-D-01 |
| RFP-S27-009 | Every RAG answer shall carry its grounding chunks (id + source + score) and shall never answer without retrievable citations | VOY-27-009 | AC-27-009 | 27 · region E · citation chips `c-12 contrato-marco cláusula 4 · 0.82` | 08 §8 must-clone #12 citations — CLONE+AGENTIC (annex §11) |
| RFP-S27-010 | Every retrieval, rebuild, publish and policy change shall write a receipt with `audit_id`; undo shall be a new receipt (forward-only) | VOY-27-010 | AC-27-010 | 27 · region I · receipt note `undo = nuevo recibo` | register §1.1 receipts + forward-only undo row (CR2 · CR3) · RFP-NF-002 |
| RFP-S27-011 | Policy-store outage shall render the degraded fail-closed banner: retrieval and publish denied, AEGIS deny-overrides applied | VOY-27-011 | AC-27-011 | 27 · region C · degraded banner (O-44 one shell component) | register §1.1 fail-closed-default row (CR3 · CR5) · RFP-NF-001 |
| RFP-S27-012 | Stale/unknown freshness shall render `STALE` + `unknown ≠ 0` (never OK-by-default), and a dropped live channel shall disable mutating controls with an `Offline` badge | VOY-27-012 | AC-27-012 | 27 · region D · freshness pills + `Offline` badge | register §1.1 honest-status-semantics row (CR3 · CR5) · N-02 invariant (09 §8 — cited, never restated) |
| RFP-S27-013 | Retrieval quality SHALL be measured in a retrieval-quality eval loop (grounding citations + answer quality per index version, pass-rate deltas across rebuilds, `not-evaluated` fail-closed) before the managed retrieval plane leaves `spec-only · gap` | VOY-27-013 | AC-27-013 | 27 · eval scorecard control — **mockup parity `spec-only · gap`** (control post-dates the visual contract; pending mockup pass) | register §4.2 pick "Retrieval-quality eval loop (Databricks → 27)" · V4 Databricks AI stack retrieval-eval finding |

## §3 HITL gates

Checked adjudication §3 G-01…G-16: **no G-row assigns screen 27 a dedicated gate** — the binding gate
law here is AC-AG-003 REJECT-SELF (global) plus VOY-27-007. Human-only verbs and their enforcement:

| Gate | Human-only verb (solo humano) | REJECT-SELF site (×2) | Queue type (14) | Ruling source |
|---|---|---|---|---|
| Function publish | `Publish function` (region J) — a human publishes an agent-drafted function | UI: affordance hidden for the proposing agent · service: `/mcp-gateway/tools/call` + approvals refuse fail-closed with a denial receipt | `action_execution` (live enum) — publish is an executed action, no new type needed | AC-AG-003 · VOY-27-007 |
| Index delete | delete with typed confirm | agent tool set has no delete; service DENY terminal per call | none — direct human action + receipt | VOY-27-007 · annex §7 matrix |
| Policy-class change | change (tenant admin only) | agent never changes a policy class | none — direct human action + receipt | VOY-27-007 · annex §7 matrix |
| Unmask | none — `unmask` does not exist on this screen | AEGIS masking is terminal here for **every** role and both lanes | — | annex §7 (`[MASKED]` never leaks in payloads or errors) |

The approving human of an agent-drafted function is never the requester; both actors appear on the
publish receipt. Denied calls emit no lineage and still write denial receipts (annex §8).

## §4 Dual-drive + honesty obligations

**Both lanes (VOY-UIUX-D-01).** Agent lane: retrieval with citations, index build/rebuild, pipeline
drafts, function proposals — via granted tools over the same canvas/inspector, unpermitted tools
invisible. Human lane: the same artifacts plus the human-only power set (publish, delete,
policy-class). Every action on this screen documents both lanes or is labeled `solo humano` inside
the affordance; every mutation writes the same receipt shape into ledger 15. Zero model-brand
strings (VOY-UIUX-D-02): the answering component is **LLM (configurable, System Settings)**.

**Gap markers that MUST render verbatim on this screen** (honesty law RFP-00 §1.7; cleared only by the
RFP-04 honesty audit):

| Marker (verbatim) | Where it renders | Truth basis |
|---|---|---|
| `spec-only · gap` (managed vector-index / RAG / AI-functions plane) | regions D/E/F/I — managed index service, RAG composition, catalog + invocation + usage receipts | annex §9: live `/search` is the semantic index, not a managed plane; register class **MISSING** |
| `spec-only · gap: scheduler not implemented (storage-only)` + standard clause `target: Kestra via PKG-W1 adapter (not shipped) · flows created disabled: true · trigger-enable = approval item` | region G schedule chip + schedule detail | O-23 (19 sole authority) · lead ruling 2026-12-16 |
| `[inferred]` on function names/signatures (`ai_answer(query, max_tokens)`) | region F catalog rows + region I signature | annex §10 — placeholders pinned at implementation |
| illustrative counts (`1,204 invocaciones`) — never presented as measured | region I usage receipts | annex §10 (`spec-only · gap` illustrative) |
| `[unverified]` on `voyant.retrieval.*` tool spellings | agent tool-cards | annex §8 — pinned from `GET /mcp-gateway/tools/list` (80-tool verified catalog) |

`[unverified]` is never the sole basis of a requirement in §2 (all rows rest on register/benchmark/
adjudication evidence).

## §5 Screen-specific non-functional rows

| RFP ID | Non-functional obligation (shall) | Binding | Verification / evidence |
|---|---|---|---|
| RFP-S27-014 | All 27 routes SHALL be tenant-scoped (`X-Tenant-ID` bound to JWT; mismatch 403; cross-tenant index ids → 404/403, never a leak) and permission-filtered views SHALL never leak existence of unauthorized objects | RFP-NF-008 · annex §7 tenant rule | 13/09 specs · register §1.2 Palantir-match row |
| RFP-S27-015 | Degraded behavior SHALL fail closed: no retrieval or publish without a policy verdict, and no index renders `FRESH` without a completed rebuild job + receipt | VOY-27-011 / VOY-27-012 · RFP-NF-001 | annex §6 state matrix + freshness lifecycle · CRUCIBLE fail-closed evidence (register §1.1) |

## §6 Out of scope / owned elsewhere (O-row deep links — never a second state machine)

- **O-41** — live search/index truth statement is shared with **03** (`apps/search`); 03 owns the
  workbench/search surface, 27 owns retrieval/RAG/AI-functions. One truth, two bindings.
- **O-23** — scheduler/cron + runner gap authority = **19**. 27 shows schedule summaries + the SAME
  gap string + standard clause; no affordance implies a firing cron.
- **O-16** — policy authoring / ABAC builder = **09**; 27 assigns policy *classes* only.
- **O-06** — tool-call / policy-trace row = **24**'s one shared read-only component; 27 embeds it.
- **O-31** — any governed outbound export of retrieval artifacts routes through **21**'s export
  contract (masking + expiry + usage audit); 27 ships no export pipeline.
- **O-04** — CRUCIBLE eval-gate truth = **08**; 27's §5 eval loop is a quality measurement, never a
  second eval gate for activation/deploy.

## §7 Traceability completeness

Programmatic count of distinct `VOY-27-*` IDs in the annex (2026-12-16, after the VOY-27-013
mint): **13** — `VOY-27-001 … VOY-27-013` (each with its `AC-27-*` twin, 13 of 13).

**All 13 covered** (RFP-S27-001…013 bind VOY-27-001…013 one-to-one; zero uncovered). No VOY-* ID of
the annex is left without a row, and no §2 row lacks a VOY-* binding. The previously unbound
obligation (retrieval-quality eval loop — register §4.2 must-match) was minted as
`VOY-27-013`/`AC-27-013` in the annex on 2026-12-16 (lead ruling) and carries row RFP-S27-013 in §2;
its mockup element is honestly marked mockup-parity `spec-only · gap`.
