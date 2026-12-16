# RFP-S03 — SQL Console & Search (Monaco · Hybrid Search · Explorations · Deep links)

**Chapter ID:** RFP-S03 · **Bound spec (normative annex):** `docs/design/screens/03-sql-search.md`
**Bound mockup:** `docs/design/mockups/03-sql-search.html` (visual contract, Spanish UI)
**Pillar:** Pillar 3 — Data ops (RFP-SCOPE §1: query truth, provenance, human-curated analysis).
**PKG/M milestone:** PKG-D · **M2** per RFP-00 §5 (query/search surfaces over live `apps/sql` + `apps/search`).
**Status:** `draft · pending user approval gate` — NO CODE before user approval (RFP-00 §1 law 8).
**Compliance:** ISO/IEC/IEEE 29148:2018 (shall-style, verifiable, traceable) · RFP-00 §2 conventions.

---

## §1 Scope binding (single-owner per adjudication)

This chapter owns, per `docs/design/research/2026-12-16-overlap-adjudication.md`:

- **O-39 — saved queries are owned here** (`32` owns notebook cells, `11` owns the dashboard artifact
  + publish gate). The SAVED/HISTORY rail is the one saved-query truth (own/public/shared scopes,
  20-run history).
- **O-31 deep link:** every export routes through **`21`'s governed outbound executor** (masking +
  expiry + usage audit is the platform contract) — `Export CSV` here is a client of that executor,
  never a second export pipeline (`spec-only · gap` until 21's executor ships).
- **G-12 — the buffer restatement law IS the gate:** agent-proposed SQL is restated in the editor
  before any execution and the human runs or approves the **exact buffer text**; policy
  `approval_required` adds a `14` item for that same text — never a different text.
- **Route ownership:** this file owns `/admin/sql` and `/admin/search` (26 live routes total in
  `dashboard/src/main.ts`, shell = `00`).

What this screen does NOT own (deep links, §6): object/ontology semantics (04) · notebook cells (32)
· dashboards + publish gate (11) · governed export executor (21, O-31) · access grants (13) ·
vector-index/RAG plane (27, `spec-only · gap`) · approvals queue + decision verbs (14) · receipts
ledger + undo authority (15, G-15) · lineage read model (09, O-30) · spend truth (24/20, O-07/O-08).

## §2 Functional requirements

| RFP ID | Obligation (shall) | VOY-* | AC-* | Mockup element | Competitive evidence |
|---|---|---|---|---|---|
| RFP-S03-001 | A run shall return columns/rows/truncated and render row count + timing from `voyant.ui.sql.run` telemetry | VOY-UIUX-F-03-01 | AC-03-001 | `03 · Results · voyant-data-table` | `CR3 cr3_01_sqleditor` (Databricks SQL editor: Monaco tabs, run-all, row caps — parity target); `VOY-DESIGN-08` §2 "Analyze using SQL" escape hatch |
| RFP-S03-002 | A saved query shall persist and re-load into the editor with its active id (own/public/shared scopes) | VOY-UIUX-F-03-01 | AC-03-002 | `03 · SAVED/HISTORY rail` (`💾 Save`) | O-39 single-owner law; `VOY-DESIGN-08` §2 exploration save class (annex line 109: Palantir saved Exploration parity) |
| RFP-S03-003 | A 403 shall render a hard denial card with reason + request id — never an empty result set | VOY-UIUX-F-03-01 | AC-03-003 | `03 · denied card over Results` | `09 §1` denial-card law; honesty register §1.1 (vendors render optimistic defaults) |
| RFP-S03-004 | A policy-store outage shall disable `Run` and show the fail-closed banner | VOY-UIUX-F-03-01 | AC-03-004 | `03 · fail-closed banner (ONE shell component, O-44)` | fail-closed law (RFP-00 §1 law 5); `apps/core/lib/duckdb_governance.py` (annex §9) |
| RFP-S03-005 | Agent-proposed SQL shall be restated in the buffer before any execution and only the human runs or approves that exact buffer text (G-12); policy `approval_required` queues a `14` item for the same text | VOY-UIUX-F-03-01 | AC-03-005 | `03 · Monaco buffer · ▶ Run Query` + agent rail proposal | register §3 must-match confirm-before-write rows; `CR3 cr3_01_sqleditor` (vendor has no agent lane to gate); `AC-AG-003` REJECT-SELF class |
| RFP-S03-006 | Hybrid search results shall render score + type + provenance per row | VOY-UIUX-F-03-02 | AC-03-006 | `03 · Ask in natural language · answer + viz` + `03 · Source citations` | `benchmark §2.2` "Catalog object pages + AI comments with human review" → `partial` (agent drafts, human curates); `VOY-DESIGN-08` §2 Semantic search ("ontology augmented generation") |
| RFP-S03-007 | An indexed doc shall be retrievable by id | VOY-UIUX-F-03-02 | AC-03-007 | `03 · Search canvas · index list` | live `apps/search` (Milvus semantic) — annex §03-2 status `live (partial)`; `27` owns the forward vector plane |
| RFP-S03-008 | Masked rows shall expose `Request access` and never the raw payload | VOY-UIUX-F-03-02 | AC-03-008 | `03 · masked row · [Request access]` | `09 §1` masking law; Pillar 1 check-access/simulate surfaces (`13`) |
| RFP-S03-009 | Unreachable sources shall render a partial-data strip (never a silently shrunken result) | VOY-UIUX-F-03-02 | AC-03-009 | `03 · partial-data strip` | honest-status semantics (register §1.1); N-02 cite-law |
| RFP-S03-010 | A saved exploration shall re-run to a fresh result set with identical filters | VOY-UIUX-F-03-03 | AC-03-010 | `03 · Saved explorations` | annex §03-3 `spec-only` (Tier M3, `08` §2 "saved explorations M3"); exceeds positioning `register §1.3` (Explorations + Compare Sets exceed) |
| RFP-S03-011 | A compare diff shall report only-A / only-B / both counts matching the sets | VOY-UIUX-F-03-03 | AC-03-011 | `03 · Compare sets` | `register §1.3` exceeds row; `08 §8` must-clone **#5** Compare (PK-row diffs) class |
| RFP-S03-012 | An agent-drafted exploration shall never become shared without human approval | VOY-UIUX-F-03-03 | AC-03-012 | `03 · Saved explorations · draft badge → approve` | register §1.1 REJECT-SELF; `08 §8` must-clone **#3** action types spine (draft → review → apply) |
| RFP-S03-013 | Pivot shall resolve linked objects of selected rows within scope | VOY-UIUX-F-03-04 | AC-03-013 | `03 · Pivot tray` | `register §1.3` pivot-to-linked exceeds row; `VOY-DESIGN-08` §2 Object Explorer link reveal (`<->`) |
| RFP-S03-014 | A pasted deep-link URL shall restore query, mode and selection exactly | VOY-UIUX-F-03-04 | AC-03-014 | `03 · [Copy link]` + cold-load deep link | annex §03-4 Deep-Link URL Contract (gap: params unimplemented — honesty below); `CR1 §00` deep-link nav class |
| RFP-S03-015 | A recipient without access shall see a masked view + `Request access`, never a broken page | VOY-UIUX-F-03-04 | AC-03-015 | `03 · deep-link recipient view · masked` | `09 §1` denial/masking law; honesty register §1.1 |
| RFP-S03-016 | The SQL console shall offer **Instant-SQL as-you-type with CTE click-through** (MotherDuck adoption): previews stream from read-only preview execution and the receipted run remains the exact buffer text the human sees (G-12) | VOY-03-901 | AC-03-901 | `03 · Monaco preview stream + CTE chips` | `register §4.1/§4.2` match rows (MotherDuck adoption, annex adoption block); `CR3 cr3_01_sqleditor` (vendor preview/run split has no human gate) |
| RFP-S03-017 | Search/exploration results shall render on a **Quiver-class typed card canvas** (Palantir adoption): each row a typed object card (type, provenance, deep link) switchable 1:1 with the table view — never an untyped text card | VOY-03-902 | AC-03-902 | `03 · Ask in natural language · answer + viz` + `Table/Cards/Chart/Map` switch | `register §4.1/§4.2` match rows (Palantir Quiver adoption); `VOY-DESIGN-08` §2 "Object Explorer exploration" (`VOY-DESIGN-08` §2 must-clone **#1** discover-before-query home) |

Pairing basis (§7 discloses): the annex instantiates `VOY-UIUX-F-03-01…-04` as the four section
anchors (03-1 SQL Console · 03-2 Search & Object Explorer · 03-3 Saved Explorations & Compare Sets ·
03-4 Pivot-to-Linked & Deep-Link URL Contract), so §2 rows share their section's anchor ID in
VOY-row order (03-1 → AC-03-001…005 · 03-2 → 006…009 · 03-3 → 010…012 · 03-4 → 013…015); the
adoption block binds VOY-03-901/902 ↔ AC-03-901/902 verbatim.

## §3 HITL gates (release gates — solo humano)

| Gate (G-row) | Human-only verb | REJECT-SELF site (hidden affordance + service DENY + denial receipt) | Queue `request_type` (14) | Typed-confirm phrase | Binding |
|---|---|---|---|---|---|
| Buffer restatement gate (G-12 — **this law IS the gate**) | `▶ Run Query` on the restated buffer, or explicit approval of that exact buffer text | agent-proposed SQL never executes unreviewed: no run affordance for the proposing agent on its own text; the `14` item carries the SAME text (AC-03-005) | `action_execution` (live enum; SQL execution) — created only under policy `approval_required` | `—` (the human's press on the exact buffer is the confirmation) | VOY-UIUX-F-03-01 · AC-03-005 |
| Preview vs run split (VOY-03-901) | the human's run/approve of the exact buffer | as-you-type previews execute read-only and are never receipted as runs; a preview fragment can never become the executed query (AC-03-901) | `—` (previews are not queue items) | `—` | VOY-03-901 · AC-03-901 · G-12 |
| Share / promote approval | `Share…` (user ids / workspace) · `Save exploration` → shared promotion | agent-drafted explorations never self-promote (AC-03-012); workspace shares (`share_saved_query` with `workspace_id`) require human approval | `data_export` (live enum — share grants data visibility; G-09 precedent: data-bearing packages route `data_export`) | `—` (decision verb + reason on reject) | VOY-UIUX-F-03-03 · AC-03-002/012 |
| Governed export (O-31) | `Export CSV` / `Bulk action…` — executed only through `21`'s governed outbound executor (masking + expiry + usage audit) | agents never export for themselves; unauthorized export DENYs with denial receipt | `data_export` (live enum; the §5 adjudication names `data_export` as the 03 route) | `—` (explicit export press; scope + expiry shown before) | VOY-UIUX-F-03-02 · AC-03-008 |
| Access request on masked rows | `Request access` → the human grant decision lives in `13` (check-access + simulate class) | masked rows never leak payload; agents cannot grant themselves scope | `grant_change` (adjudication §5 extension — "09/13 grants"; interim `action_execution` + visible `tipo pendiente` chip) | `—` | AC-03-008/015 |
| Undo handle (G-15) | `Undo` on save/share/export receipts — human decision per 15's matrix | agents never revert; undo = new inverse receipt (15), never a silent revert | `—` (inverse receipt via 15) | `—` | AC-03-002 · G-15 |

Cross-cutting gates that touch this screen: **G-05** — `Amend` (composite reject-with-reason +
re-request) has no route (annex gap: no amend) — when an approval item is amended from here the flow
renders `spec-only · gap`, never a second decision surface. **G-04** — one `pending` chip only; no
"awaiting co-approval" display on share/export items. **T-05** — requester≠approver compare is a
REQUIRED implementation item (`apps/approvals/services.py:109-166`); never claimed "enforced".
**T-06** — unmatched classes render `action_execution` + visible `tipo pendiente` chip until the
adjudication §5 enum extension ships.

## §4 Dual-drive + honesty obligations

**Both lanes (VOY-UIUX-D-01):** the agent lane reads the editor buffer and result sets, proposes SQL
and explorations, and invokes exactly `voyant.sql`, `voyant.tables.list/columns`, `voyant.search`,
`voyant.vector.search`, `voyant.ontology.objects.list/get`, `voyant.ontology.search` under grants;
the human lane authors the same artifacts through Monaco, the Search canvas and Explorations. One
receipt shape both lanes (actor, lane, before/after, policy verdicts, undo handle) in ledger 15.
REJECT-SELF enforced twice on every release gate; unpermitted tools invisible; DENY terminal per
call. **VOY-UIUX-D-02:** zero model-brand strings — "Ask in natural language" renders its engine as
governed configuration only.

**Gap markers that MUST render on this screen:**

- **No exploration/compare backend.** 03-3 is `spec-only` (Tier M3): explorations CRUD and the
  compare-set diff endpoint have no resource (`spec-only` rows, annex lines 319-320) — the panels
  render `spec-only · gap`, never a persisted fake.
- **Deep-link params unimplemented.** The 03-4 URL contract renders as designed-forward with
  `spec-only · gap` until restore is wired; `Copy link` never claims a restore that cannot happen.
- **Two schema surfaces** ship today (tables/columns drill vs Object Explorer type schema): both
  render honestly labeled — the UI never implies one unified schema truth while two surfaces exist.
- **No amend route (G-05):** share/export approvals rendered here that need amendment show the
  composite flow as `spec-only · gap`.
- **`Share…` = `spec-only` UI affordance over a live API** (annex §03-1 controls table) — labeled as
  such, never silently enabled. **Search syntax / 250-type cap semantics = `spec-only`.**
- **System tables SQL** (`System tables · telemetry SQL` region): audit/billing/lineage system
  tables are `spec-only · gap` (benchmark `partial`) — the region says so; telemetry SQL never
  fabricates tables that do not exist.
- **O-31 honesty:** `Export CSV` renders `spec-only · gap` until 21's governed outbound executor
  ships; masking + expiry + usage audit is the platform contract (21), cited, never restated.

## §5 Screen-specific non-functional rows

| RFP ID | Non-functional row | VOY-* / anchor | Evidence / binding |
|---|---|---|---|
| RFP-S03-N01 | Tenant binding on every query/search read+write (`X-Tenant-ID` ↔ JWT mismatch → 403 `tenant-binding` card; blank header → 400); saved queries scope to `created_by \| is_public \| shared_with` | VOY-UIUX-F-03-01 · AC-03-003 | RFP-NF-008 · `apps/core/security/tenant_binding.py` · `apps/sql/api.py` |
| RFP-S03-N02 | Fail-closed on policy-store outage: `Run` disabled + banner; no query executes without a policy verdict | VOY-UIUX-F-03-01 · AC-03-004 | RFP-NF-001 |
| RFP-S03-N03 | Provenance on every result: score + type + provenance per row; typed cards carry deep links; a row without a verified type renders `unknown` — never a fabricated card | VOY-03-902 · AC-03-006/902 | honest-status semantics (register §1.1) |
| RFP-S03-N04 | Keyboard-only operability of the console, filters, pivot tray and compare; results tables use real headers; focus ring ≥ 2 px at 3:1 | VOY-UIUX-F-03-01/-04 · AC-03-014 | RFP-NF-006 · WCAG 2.1.1/1.4.11 |
| RFP-S03-N05 | Every governed action audited within 1 request (run, save, share, export, access request) with actor + tenant | VOY-UIUX-F-03-01 · AC-03-005 (telemetry `voyant.ui.sql.*`) | RFP-NF-002 · `08 §8` #18 |
| RFP-S03-N06 | Result honesty: truncated flags, row counts and timings always truthful; partial-data strip whenever a source is unreachable | VOY-UIUX-F-03-02 · AC-03-001/009 | honest-status semantics (register §1.1) |
| RFP-S03-N07 | Preview/run split: read-only previews never produce receipts; the receipted run is always the exact restated buffer text | VOY-03-901 · AC-03-901 | G-12 law (the gate IS the restatement) |
| RFP-S03-N08 | Every console action has a CLI verb and an agent (MCP) verb — with export/share governed identically in both lanes | VOY-UIUX-D-01 · AC-03-005 | RFP-NF-009 parity law (Pillar 9) |

## §6 Out of scope / owned elsewhere (deep links, never a second state machine)

| Capability | Owner | This chapter shows |
|---|---|---|
| Governed outbound executor (masking + expiry + usage audit) (O-31) | **21** | `Export CSV` as its client; `spec-only · gap` until 21 ships |
| Notebook cells | **32** | none — saved queries here are query artifacts, not cells |
| Dashboard artifact + publish gate | **11** | `Save`/`Share…` never imply dashboard publishing |
| Object/ontology semantics + linked-object truth | **04** | pivot resolves links via 04's model; no semantics restated |
| Vector-index / RAG plane | **27** (`spec-only · gap`) | live `apps/search` (Milvus) only; one index-truth statement (O-41) |
| Access grants + check-access/simulate (why-not) | **13** | `Request access` deep link; masked view never leaks |
| Approvals queue + decision verbs incl. Amend (O-11/O-12, G-05) | **14** | `14` items for `approval_required` SQL and workspace shares |
| Receipts ledger + undo authority (O-13/O-15, G-15) | **15** | receipt rows per run/save/share/export, undo = inverse receipt |
| Lineage read model (O-30) | **09** | result provenance cites lineage edges; graph truth lives in 09 |
| Spend truth (O-07/O-08) | **24** · **20** | query cost hints render `unavailable` without those sources (N-02) |

## §7 Traceability completeness

Programmatic count of the annex `docs/design/screens/03-sql-search.md`: **6 requirement VOY-\\* IDs**
= 4 section anchors `VOY-UIUX-F-03-01…-04` (instantiated at annex section headers 03-1…03-4) + 2
adoption rows `VOY-03-901/902`, and **17 AC IDs** = `AC-03-001…-15` + `AC-03-901/902`. The annex also
cites shared VOY-UIUX-D-01 (bound in §4) and doc refs VOY-DESIGN-08/10 (evidence column) — not
register requirements, not counted.

**All 6 VOY-\\* IDs of the annex are covered (17 functional rows + 6 gate rows; zero uncovered).**
All 17 AC IDs are covered by exactly one §2 row each (RFP-S03-001…017, one testable shall per row).
Because the annex binds VOY IDs at section granularity (4 IDs across 15 base ACs), rows within one
section share that section's anchor ID in row order — disclosed here, never a duplicated invention.

**Doc-truth flags (carried to REPORT):** (1) no obligation lacking a VOY-\\* anchor was created —
every §2 row resolves to a section anchor or an adoption-row ID; (2) three capabilities rendered on
this screen have no backend and stay marked (`explorations` resource, compare-set diff endpoint,
deep-link restore params) — satisfiability of AC-03-010/011/014 depends on those gaps closing; (3)
the annex's `Share…` affordance is `spec-only` over a live API and G-05's amend route does not
exist — both render as gap markers per §4.
