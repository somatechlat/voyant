# RFP-S04 — Ontology (Explorer · Object Views · Expedition · Promotion · Business semantics)

**Chapter ID:** RFP-S04 · **Bound spec (normative annex):** `docs/design/screens/04-ontology.md`
**Bound mockup:** `docs/design/mockups/04-ontology.html` (visual contract, Spanish UI)
**Pillar:** Pillar 3 — Data ops (RFP-SCOPE §1: human-curated ontology, provenance, expedition→promotion).
**PKG/M milestone:** PKG-D · **M2** per RFP-00 §5 (ontology surfaces incl. the two Tier P0 expedition screens).
**Status:** `draft · pending user approval gate` — NO CODE before user approval (RFP-00 §1 law 8).
**Compliance:** ISO/IEC/IEEE 29148:2018 (shall-style, verifiable, traceable) · RFP-00 §2 conventions.

---

## §1 Scope binding (single-owner per adjudication)

This chapter owns, per `docs/design/research/2026-12-16-overlap-adjudication.md`:

- **The ontology truth of the product:** object types, properties, links, the five Explorer modes
  (graph/table/grid/code/schema), Object Detail (Full/Panel), action types (params → execution →
  undo + action log), and the two Tier P0 screens: **Ontology Expedition** and **Promotion Review**.
- **Business semantics** (04-6, additive 2026-12-16): shared metric/dimension definitions with
  owner + approval state as governed truth both lanes read; **approve semantics = human-only**
  (REJECT-SELF on the drafting agent).
- **G-11 ruling restated as a gate:** no expedition tool call executes before plan approval; the
  ONLY exception is auto-allow for tool calls matching a **human-authored `14`-rule** — the rule
  write itself is human-only and receipted.
- **G-10 ruling restated as a gate:** promote REJECT-SELF has an API-guard REQUIRED fix
  (`apps/approvals/services.py:109-166`, T-05) — no surface may claim it is "done".

What this screen does NOT own (deep links, §6): lineage read model incl. column-level (09, O-30) ·
approvals queue + decision verbs (14, O-11/O-12/G-05) · receipts ledger + undo authority (15,
O-13/O-15/G-15) · saved queries (03, O-39) · pipelines/versioning release surfaces (05) · audit
storage (09) · shell frame (00) · vector search plane (27).

## §2 Functional requirements

| RFP ID | Obligation (shall) | VOY-* | AC-* | Mockup element | Competitive evidence |
|---|---|---|---|---|---|
| RFP-S04-001 | All five Explorer modes (graph/table/grid/code/schema) shall render the same selection context when switching | VOY-UIUX-F-04-01 | AC-04-001 | `04 · Explorer home · mode tabs (Graph · Tabla · Grid · Código · Schema)` | `VOY-DESIGN-08` §2 "Object Explorer home" (D-group graph + layout switch, E type preview) — must-clone `08` §8 **#1** discover-before-query home; `CR3 cr3_06_oma_overview` (OMA type admin parity) |
| RFP-S04-002 | The filter builder shall narrow rows without a page reload | VOY-UIUX-F-04-01 | AC-04-002 | `04 · filter builder` | `CR3 cr3_07_oma_nav` / `cr3_10_oma_discover` (OMA nav + Discover search-first entry); `register §3` must-match OMA depth |
| RFP-S04-003 | A non-writer shall see a 403 card on write attempt with no optimistic row | VOY-UIUX-F-04-01 | AC-04-003 | `04 · write attempt → 403 card` | `09 §1` denial-card law; honesty register §1.1 (no optimistic defaults) |
| RFP-S04-004 | Export shall hand off to 04-3 with the current tenant + version | VOY-UIUX-F-04-01 | AC-04-004 | `04 · [Export schema] [Copy ODL]` (Flows action map) | `VOY-DESIGN-08` §2 "Ontology Manager" export/edit/import (must-clone `08` §8 **#11** publishing/versioning) |
| RFP-S04-005 | Object Detail Full and Panel shall render identical property data | VOY-UIUX-F-04-02 | AC-04-005 | `04 · Object Detail = Object View · Full / Panel` | `VOY-DESIGN-08` §2 "Object Views" (Standard/Configured × Full/Panel, widgets, comments, deep links) — must-clone `08` §8 **#2**; `CR3 cr3_06_oma_overview` |
| RFP-S04-006 | An action shall produce a receipt with before/after + policy trace | VOY-UIUX-F-04-02 | AC-04-006 | `04 · Action types · params → execution → undo + action log` | `VOY-DESIGN-08` §2 "Action types" spine — must-clone `08` §8 **#3** (params → execution → undo + action log); RFP-NF-002 receipts law |
| RFP-S04-007 | Undo shall block with explanation when a later edit depends on it (15's conflict matrix) | VOY-UIUX-F-04-02 | AC-04-007 | `04 · action log · [Undo]` | 15 undo-conflict law (G-15: undo = inverse receipt, conflicts block); Pillar 1 audit→undo forensic chain |
| RFP-S04-008 | A policy-requiring action shall queue approval before execution | VOY-UIUX-F-04-02 | AC-04-008 | `04 · action → `14` item → execute` | `08 §8` must-clone **#3** action spine; `AC-AG-003` REJECT-SELF class; register §3 confirm-before-write rows |
| RFP-S04-009 | Export shall return an attachment with the requested format + version | VOY-UIUX-F-04-03 | AC-04-009 | `04 · Export schema · format + version` | `VOY-DESIGN-08` §2 "Ontology Manager" export/edit/import (must-clone `08` §8 **#11**); export panel `spec-only` — honesty below |
| RFP-S04-010 | A merge shall reflect in the branch list and bump the version context | VOY-UIUX-F-04-03 | AC-04-010 | `04 · branch list · merge` | `VOY-DESIGN-08` §3 "Branching & merge" (proposals, diff review); `CR3 cr3_08_oma_actiontype` (authoring spine) |
| RFP-S04-011 | A released manifest shall be immutable — further changes 4xx with a clear message | VOY-UIUX-F-04-03 | AC-04-011 | `04 · released manifest` | must-clone `08` §8 **#11** publishing/versioning + changelog diffs (annex line 280) |
| RFP-S04-012 | No expedition tool call shall execute before plan approval — the ONLY exception is G-11 auto-allow for calls matching a human-authored `14`-rule, whose rule write is human-only and receipted | VOY-UIUX-F-04-04 | AC-04-012 | `04 · Expedition · plan → approve` before `Live expedition graph · 14 fuentes → 27 tipos → 41 links` | G-11 ruling (adjudication); register §1.1 REJECT-SELF; `08 §8` must-clone **#12** confirm-before-write class |
| RFP-S04-013 | Every candidate shall render an evidence badge with a resolvable source link | VOY-UIUX-F-04-04 | AC-04-013 | `04 · Link candidates` + `Unverified · conflict` badges | `VOY-DESIGN-08` §2 Semantic search ("ontology augmented generation"), §0 thesis (ontology as *output*); `CR3 cr3_10_oma_discover` (no vendor ships candidate evidence badges) |
| RFP-S04-014 | Accept/reject/adjust shall persist per element and be reversible pre-promotion | VOY-UIUX-F-04-04 | AC-04-014 | `04 · verdict controls per candidate` | expedition inversion (annex line 387: no Palantir counterpart); 15 reversible-pre-promotion law; depends on the expedition record resource (gap below) |
| RFP-S04-015 | Unreachable sources shall yield a partial banner and the mission continues; permission errors fail closed | VOY-UIUX-F-04-04 | AC-04-015 | `04 · partial banner` | fail-closed law (RFP-00 §1 law 5); honest-status semantics (register §1.1) |
| RFP-S04-016 | A cost cap shall pause the expedition at a step boundary for human approval | VOY-UIUX-F-04-04 | AC-04-016 | `04 · cost cap pause → human approval` | register §3 must-match budget/cap class; `08 §8` must-clone **#12** confirm-before-write; N-02 spend honesty |
| RFP-S04-017 | The promotion split diff shall show every accepted AND rejected element with its evidence link | VOY-UIUX-F-04-05 | AC-04-017 | `04 · Promotion Review · split diff` | `VOY-DESIGN-08` §2 "Ontology Manager" review proposals + §3 diff review (must-clone `08` §8 **#11**); `CR3 cr3_08_oma_actiontype` ("Requires AI Review" gate) |
| RFP-S04-018 | Conflicting elements shall block promote until resolved | VOY-UIUX-F-04-05 | AC-04-018 | `04 · Checks · conflicts` | `VOY-DESIGN-08` §3 Branching & merge conflict UX; `22` verdict vocabulary (O-24) |
| RFP-S04-019 | Promote shall yield branch merge + semver + manifest + ODL handle + receipt | VOY-UIUX-F-04-05 | AC-04-019 | `04 · Promote → merge + semver + manifest + ODL handle` | must-clone `08` §8 **#11** publishing/versioning; RFP-NF-002 receipts law; G-10 honesty (API guard = REQUIRED fix, T-05) |
| RFP-S04-020 | Rejected candidates shall remain queryable in the expedition record | VOY-UIUX-F-04-05 | AC-04-020 | `04 · expedition record · rejected retained` | register §1.1 honesty (rejections are evidence, never deleted); depends on the expedition record resource (gap below) |
| RFP-S04-021 | The Business semantics panel shall render shared metric/dimension definitions with named owner and approval state (draft / approved / superseded) as governed truth readable by both lanes | VOY-04-901 | AC-04-901 | `04 · Business semantics · definiciones compartidas` | `benchmark §2.1a` "Genie Ontology / Business Semantics" → `partial` (annex 04-6 benchmark note — the shared semantics layer is the gap this panel specs) |
| RFP-S04-022 | Definition approval shall be a human-only gate — agents may draft but never approve their own definition (REJECT-SELF: hidden affordance + fail-closed DENY + denial receipt) | VOY-04-902 | AC-04-902 | `04 · approve semantics (human-only)` | register §1.1 REJECT-SELF ("no vendor hides the affordance or denies self-approval anywhere"); `CR3 cr3_08_oma_actiontype` ("Requires AI Review" toggle — matched and extended) |
| RFP-S04-023 | Every definition write and approval shall write a receipt (undo = new inverse receipt); an unapproved draft shall never render as approved in either lane | VOY-04-903 | AC-04-903 | `04 · receipts strip E` + definition state pills | RFP-NF-002 receipts law (15's inverse-receipt contract, G-15) |
| RFP-S04-024 | Object-type and action authoring shall match Palantir OMA-class depth (must-match `register §3`): typed property/link editors, action-type authoring with parameters + undo semantics, action-log depth — rendered with `spec-only · gap` labels while unshipped | VOY-04-904 | AC-04-904 | `04 · typed property/link editors + action-type authoring (spec-only · gap)` | `register §3` must-match OMA row; `CR3 cr3_09_oma_propeditor` (property editor — the schema-authoring parity target) + `cr3_08_oma_actiontype` |
| RFP-S04-025 | Promotion Review and action types shall carry "Requires AI Review"-class review flags (CR3): every agent-drafted definition/action is flagged for human review before apply — matching Palantir's bar and extending it with REJECT-SELF on every draft/fix/definition | VOY-04-905 | AC-04-905 | `04 · review flags · Promotion Review + action types` | `CR3 cr3_08_oma_actiontype` (the canonical vendor HITL toggle) + `register §3` must-match row |

Pairing basis (§7 discloses): the annex instantiates `VOY-UIUX-F-04-01…-05` as the five section
anchors (04-1…04-5), so §2 rows share their section's anchor ID in row order (04-1 → AC-04-001…004 ·
04-2 → 005…008 · 04-3 → 009…011 · 04-4 → 012…016 · 04-5 → 017…020); the 04-6/04-7 registers bind
VOY-04-901…905 ↔ AC-04-901…905 verbatim.

## §3 HITL gates (release gates — solo humano)

| Gate (G-row) | Human-only verb | REJECT-SELF site (hidden affordance + service DENY + denial receipt) | Queue `request_type` (14) | Typed-confirm phrase | Binding |
|---|---|---|---|---|---|
| Expedition plan approval (G-11) | `Approve plan` before any tool call; the human-authored `14`-rule write (auto-allow source) is itself human-only + receipted | the expedition's own agent never approves its plan; auto-allow exists ONLY for calls matching a human-authored rule (AC-04-012) | `action_execution` (live enum; plan approval item) | `—` (explicit plan approval) | VOY-UIUX-F-04-04 · AC-04-012 |
| Cost-cap continuation | `Resume` at the step boundary after the cap pause | agents never resume their own capped run (AC-04-016) | `action_execution` (live enum) | `—` | VOY-UIUX-F-04-04 · AC-04-016 |
| Action execution approval | `Approve` on policy-requiring actions (params → execution → undo) | the acting agent's Approve is hidden + DENYed with denial receipt; requester≠approver compare is a REQUIRED item (T-05) | `action_execution` (live enum) | `—` (decision verb) | VOY-UIUX-F-04-02 · AC-04-008 |
| Semantics approval (04-6) | `Approve definition` — approve semantics = human-only | drafting agent's approve affordance hidden + service DENY + denial receipt (AC-04-902) | `policy_change` (live enum — governed-definition change; honest class until §5 refinement ships) | `—` | VOY-04-902 · AC-04-902 |
| Promotion (G-10) | `Promote` — human-only; yields branch merge + semver + manifest + ODL handle + receipt | the proposing agent's Promote is hidden + the service DENYs; **the API-side guard is a REQUIRED fix (`apps/approvals/services.py:109-166`, T-05) — never claimed as enforced** | `action_execution` (live enum; promotion item) | `—` (explicit Promote; reason required on reject) | VOY-UIUX-F-04-05 · AC-04-017/018/019 · VOY-04-905 |
| Review-flag sweep (VOY-04-905) | `—` (flag law, not a verb) | every agent-drafted definition/action carries a visible review flag and apply is human-only (REJECT-SELF on every draft/fix/definition) | `—` | `—` | VOY-04-905 · AC-04-905 |
| Undo handle (G-15) | `Undo` on action/definition/promotion receipts — human decision per 15's matrix; blocked with explanation when a dependent edit exists | agents never revert; undo = new inverse receipt (VOY-04-903), never a silent revert | `—` (inverse receipt via 15) | `—` | VOY-UIUX-F-04-02 · AC-04-007/006 · G-15 |

Cross-cutting gates that touch this screen: **G-04** — `required_approvers_count` = 1; no "awaiting
co-approval" chips. **G-05** — `Amend` composite (reject-with-reason + re-request) renders
`spec-only · gap` where reached from here (no amend route). **T-05** — nothing may claim the
requester≠approver or promote REJECT-SELF API guards as current fact beyond verified code.
**T-06** — unmatched decision classes render `action_execution` + visible `tipo pendiente` chip
until the adjudication §5 enum extension ships.

## §4 Dual-drive + honesty obligations

**Both lanes (VOY-UIUX-D-01):** the agent lane runs expeditions (plan → approve → tools under
grants), drafts candidates/definitions/actions and proposes promotions as `14` items; the human lane
authors the same artifacts through the Explorer, Object Detail, the Expedition canvas and Promotion
Review. One receipt shape both lanes (actor, lane, before/after, policy verdicts, undo handle) in
ledger 15. REJECT-SELF enforced twice on every release gate (hidden affordance + service DENY +
denial receipt); unpermitted tools invisible; DENY terminal per call. **VOY-UIUX-D-02:** zero
model-brand strings — expedition steps render their engine as governed configuration only.

**Gap markers that MUST render on this screen:**

- **Code/schema modes + export panel are `spec-only`.** AC-04-001 (five-mode parity) and AC-04-009
  (export attachment) render `spec-only · gap` on those surfaces until they ship complete —
  never a "Coming soon" affordance implying a live export.
- **No expedition record resource.** AC-04-014 (persist per element, reversible pre-promotion) and
  AC-04-020 (rejected candidates queryable) depend on it — the record renders `spec-only · gap`;
  verdicts are never claimed persisted while no resource exists.
- **No comments endpoint.** The mockup `Comments · 3` region renders `spec-only · gap` — collaboration
  never fakes thread data.
- **Semantics layer = `spec-only · gap`** (AC-04-902/903 cannot pass without a backend): the 04-6
  panel renders owner + approval state honestly (`draft` labeled in both lanes) and the approve gate
  is designed-forward.
- **04-7 authoring parity = `spec-only · gap`:** typed editors, parameter forms, undo semantics and
  one action-log row per execution render with `spec-only · gap` labels (VOY-04-904 acceptance).
- **G-10 honesty:** the promote REJECT-SELF API guard (`apps/approvals/services.py:109-166`) is a
  REQUIRED fix — the UI hides the affordance and the receipt records the decision, but no surface
  claims "enforced API-side" until the fix lands.
- **Evidence honesty:** `Unverified · conflict` badges stay visible on candidates; a candidate
  without a resolvable source link renders `unverified` — never a fabricated badge.

## §5 Screen-specific non-functional rows

| RFP ID | Non-functional row | VOY-* / anchor | Evidence / binding |
|---|---|---|---|
| RFP-S04-N01 | Tenant binding on every ontology read+write (`X-Tenant-ID` ↔ JWT; mismatch → 403 `tenant-binding` card); ODL export carries current tenant + version | VOY-UIUX-F-04-01/-03 · AC-04-003/004 | RFP-NF-008 · `09 §1` |
| RFP-S04-N02 | Fail-closed on policy-store outage: writes denied, expedition steps denied, reads marked `unverified` | VOY-UIUX-F-04-04 · AC-04-015 | RFP-NF-001 · `apps/core/lib/duckdb_governance.py` |
| RFP-S04-N03 | Graph canvas keyboard-operable (node/edge traversal without drag; drag is never the only path); focus ring ≥ 2 px at 3:1; badges carry text labels, never color alone | VOY-UIUX-F-04-01/-04 · AC-04-013 | RFP-NF-006 · WCAG 2.1.1/1.4.11/1.4.1 |
| RFP-S04-N04 | Every governed action audited within 1 request (mode export, action run, verdict, promote, definition write) with actor + tenant | VOY-UIUX-F-04-02 · AC-04-006 | RFP-NF-002 · `08 §8` #18 |
| RFP-S04-N05 | Manifest immutability: released manifests 4xx on further writes with a clear message; version context bumps on merge | VOY-UIUX-F-04-03 · AC-04-010/011 | `08 §8` #11 publishing/versioning |
| RFP-S04-N06 | Receipt completeness on actions: before/after + policy trace + lineage edge + undo handle; dependent-edit conflicts block undo with explanation | VOY-UIUX-F-04-02 · AC-04-006/007 | RFP-NF-002 · 15 conflict matrix (G-15) |
| RFP-S04-N07 | Honest states everywhere: `Unverified · conflict`, `partial` banners, `spec-only · gap` labels on unshipped surfaces; unapproved drafts never render approved in either lane | VOY-04-901/-903 · AC-04-901/903 | honest-status semantics (register §1.1) |
| RFP-S04-N08 | Every console action has a CLI verb and an agent (MCP) verb — promote/approve human-only in all lanes at parity | VOY-UIUX-D-01 · AC-04-012 | RFP-NF-009 parity law (Pillar 9) |

## §6 Out of scope / owned elsewhere (deep links, never a second state machine)

| Capability | Owner | This chapter shows |
|---|---|---|
| Lineage read model incl. column-level (O-30) | **09** | evidence badges cite lineage edges; graph truth lives in 09 |
| Approvals queue + decision verbs incl. Amend (O-11/O-12, G-05) | **14** | `14` items for plan/action/promotion decisions; deep link only |
| Receipts ledger + undo authority (O-13/O-15, G-15) | **15** | receipts + `[Undo]` handles emitting 15's inverse-receipt contract |
| Verdict vocabulary for checks (`PASS/FAIL/STALE/DROP`) (O-24) | **22** | Promotion Review checks render 22's vocabulary; never a second verdict set |
| Saved queries / SQL console (O-39) | **03** | `Analyze using SQL`-class handoffs deep-link to 03 |
| Pipelines + release/versioning surfaces | **05** | 04-3 "versioning hooks" bind into the shared versioning contract; no pipeline semantics here |
| Audit storage + permission-filtered views | **09** | `/admin/audit` writes only |
| Shell frame + palette | **00** | explorer under the ONE shell; degraded banner copy strings only |
| Vector/RAG plane | **27** (`spec-only · gap`) | semantic search cites 03/27's one index-truth statement (O-41) |

## §7 Traceability completeness

Programmatic count of the annex `docs/design/screens/04-ontology.md`: **10 requirement VOY-\\* IDs**
= 5 section anchors `VOY-UIUX-F-04-01…-05` (instantiated at annex section headers 04-1…04-5) + 5
register rows `VOY-04-901…-905` (04-6/04-7 tables), and **25 AC IDs** = `AC-04-001…-020` +
`AC-04-901…-905`. The annex also cites shared VOY-UIUX-D-01/D-02 (bound in §4) and doc refs
VOY-DESIGN-08/09/10 (evidence column) — not register requirements, not counted.

**All 10 VOY-\\* IDs of the annex are covered (25 functional rows + 7 gate rows; zero uncovered).**
All 25 AC IDs are covered by exactly one §2 row each (RFP-S04-001…025, one testable shall per row).
Because the annex binds VOY IDs at section granularity (5 anchors across 20 base ACs), rows within
one section share that section's anchor ID in row order — disclosed here, never a duplicated
invention.

**Doc-truth flags (carried to REPORT):** (1) no VOY-\\* ID was invented — every row resolves to a
section anchor or a register-row ID; (2) four rendered capabilities have no backend and stay
marked: code/schema modes + export panel (`spec-only`), the expedition record resource (AC-04-014/020
unsatisfiable until it exists), the comments endpoint (`Comments · 3` region), and the semantics
layer (AC-04-902/903 gap); (3) G-10's promote REJECT-SELF API guard remains a REQUIRED fix
(`apps/approvals/services.py:109-166`) — this chapter deliberately never claims it enforced.
