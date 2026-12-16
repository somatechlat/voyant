# RFP-S05 — Pipelines & Versioning (DAG Builder · Run History · Branch→Merge · Expectations)

**Chapter ID:** RFP-S05 · **Bound spec (normative annex):** `docs/design/screens/05-pipelines-versioning.md`
**Bound mockup:** `docs/design/mockups/05-pipelines-versioning.html` (visual contract, Spanish UI)
**Pillar:** Pillar 3 — Data ops (RFP-SCOPE §1: pipeline truth, declarative target-state, expectation gates).
**PKG/M milestone:** PKG-D · **M2** per RFP-00 §5 (pipeline surfaces over live `/v1/pipelines*` + `/versioning`).
**Status:** `draft · pending user approval gate` — NO CODE before user approval (RFP-00 §1 law 8).
**Compliance:** ISO/IEC/IEEE 29148:2018 (shall-style, verifiable, traceable) · RFP-00 §2 conventions.

---

## §1 Scope binding (single-owner per adjudication)

This chapter owns, per `docs/design/research/2026-12-16-overlap-adjudication.md`:

- **Pipeline truth:** the DAG builder (steps, edges, validation via live `DAGValidationOut`), the
  explicit-Save editing contract (never autosave — parity `08` §3), and the canvas ⇄ YAML parity
  law (never two sources of truth).
- **O-28 — run replay = 05-2.** Run History & Build Details (pinned input snapshot hashes + git sha
  + spec hash, replay-original-bindings guards, backfill parentage) are owned here; `02`'s Dataset
  History deep-links into these run details.
- **O-29 instance:** this screen renders the **run/data-drift instance** of the ONE shared
  drift/remediation card (agent root cause → plan → human approve → receipt); `02` owns the
  connector-schema instance and the drift POLICY — never a second remediation engine or receipt type.
- **Branch → Proposal → Checks → Merge** (05-3) and **Data Expectations** (05-4): proposals carry a
  split diff + checks; merges move refs fast-forward only; expectations gate merge/build with the
  unified verdict vocabulary of `22` (O-24).
- **Target-state authoring (VOY-05-901/902/905):** human or agent declares the DESIRED table state
  (columns, grain, freshness) and the DAG is derived — **compile → dry-run → human publish**.

What this screen does NOT own (deep links, §6): check verdict vocabulary (22, O-24) · drift policy
(02, O-29 policy owner) · scheduler semantics + unattended firing (19, O-23) · receipts ledger +
undo authority (15, G-15) · approvals queue + decision verbs (14) · lineage read model (09, O-30) ·
ontology promotion (04) · compute spend (20, O-08) · shell frame (00).

## §2 Functional requirements

| RFP ID | Obligation (shall) | VOY-* | AC-* | Mockup element | Competitive evidence |
|---|---|---|---|---|---|
| RFP-S05-001 | A saved DAG shall reload with identical steps, edges and execution order | VOY-UIUX-F-05-01 | AC-05-001 | `05 · DAG · 5 steps · 5 edges · validation ✓` | `CR3 cr3_02_jobsgraph` (Lakeflow Jobs graph DAG — parity target); live `PUT /v1/pipelines/{id}` + `StepCreateIn` |
| RFP-S05-002 | Validation shall render errors/warnings/execution order matching `DAGValidationOut` exactly | VOY-UIUX-F-05-01 | AC-05-002 | `05 · Validation panel (valid, errors[], warnings[], execution_order[])` | live `POST /v1/pipelines/{id}/validate`; `CR3 cr3_02_jobsgraph` (vendor graph shows per-node status; ours shows the validator truth) |
| RFP-S05-003 | Import of an invalid DAG shall be rejected 400 with the validator's message | VOY-UIUX-F-05-01 | AC-05-003 | `05 · [Import]` → 400 card | honesty register §1.1 (never optimistic defaults); `09 §1` denial-card law |
| RFP-S05-004 | A user without `write:pipelines` shall get a hard 403 card and a read-only canvas | VOY-UIUX-F-05-01 | AC-05-004 | `05 · denied card + read-only canvas` | `09 §1` denial-card law; hidden-affordance class (register §1.1) |
| RFP-S05-005 | Agent-drafted steps shall appear as an unsaved draft with human `Save` required (explicit, never autosave) | VOY-UIUX-F-05-01 | AC-05-005 | `05 · Toolbar · [Save]` + draft badge | `08 §3` explicit-save parity (annex controls table); `08 §8` must-clone **#3** draft → review → apply spine; `AC-AG-003` REJECT-SELF class |
| RFP-S05-006 | Run detail shall show pinned input snapshot hashes + git sha + spec hash | VOY-UIUX-F-05-02 | AC-05-006 | `05 · Build details · run-9081` | `CR3 cr3_04_runslist` / `cr3_03_jobsmatrix` (vendor run lists carry far less provenance); `VOY-DESIGN-10` **J7** pipeline change → build |
| RFP-S05-007 | Resume shall replay the ORIGINAL bindings even after refs moved (hash equality asserted) | VOY-UIUX-F-05-02 | AC-05-007 | `05 · Build details · [Resume]` | O-28 replay-guard law (this chapter); replay honesty — never silently re-resolve moved refs (register §1.1) |
| RFP-S05-008 | Backfill shall create runs whose `backfill_of` points at the parent run | VOY-UIUX-F-05-02 | AC-05-008 | `05 · Run History · backfill rows` | `CR3 cr3_05_jobstimeline` (vendor Gantt shows backfills without parentage truth); RFP-NF-002 receipts law |
| RFP-S05-009 | Artifacts shall download for permitted roles only | VOY-UIUX-F-05-02 | AC-05-009 | `05 · Build details · artifacts` | `09 §1` role-gated export; Pillar 1 permission-filtered views |
| RFP-S05-010 | A proposal shall render its split diff + all checks before merge is enabled | VOY-UIUX-F-05-03 | AC-05-010 | `05 · Branch → Proposal → Checks → Merge` | `VOY-DESIGN-10` **J7** (pipeline change → proposal → merge → build); `08 §8` must-clone **#11** diff review class |
| RFP-S05-011 | FAIL expectations or unresolved conflicts shall disable Merge | VOY-UIUX-F-05-03 | AC-05-011 | `05 · Checks` panel | `22` verdict vocabulary (O-24); `benchmark` health-check class (`CR3 cr3_11_monitoring_dash`) |
| RFP-S05-012 | Merge shall move refs fast-forward only; a non-FF merge shows a rebase card | VOY-UIUX-F-05-03 | AC-05-012 | `05 · [Merge]` → rebase card | honesty register §1.1 (never pretend a merge happened); `08 §8` must-clone **#11** branching & merge |
| RFP-S05-013 | Rejection shall be audited and the branch shall remain inspectable | VOY-UIUX-F-05-03 | AC-05-013 | `05 · rejected proposal · branch open` | register §1.1 (rejections are evidence, never deleted); RFP-NF-002 |
| RFP-S05-014 | A dataset branch (from txn) shall expose NO Merge affordance | VOY-UIUX-F-05-03 | AC-05-014 | `05 · dataset branch card (no Merge)` | hidden-affordance law (register §1.1) — a data branch is not a code branch; honesty over affordance leakage |
| RFP-S05-015 | An expectation shall persist with type/severity/target and show its last verdict | VOY-UIUX-F-05-04 | AC-05-015 | `05 · Node preview · quality · sample 500 rows` + expectations list | `CR3 cr3_11_monitoring_dash` (Unity Catalog data-quality integration class); expectation CRUD `spec-only` — honesty below |
| RFP-S05-016 | Evaluation shall render the unified verdict vocabulary `PASS`/`FAIL`/`STALE`/`DROP` (`22`, O-24) plus `not-evaluated` distinctly | VOY-UIUX-F-05-04 | AC-05-016 | `05 · Checks · verdict pills` | O-24 single-verdict-vocabulary law (`22`); honest-status semantics (register §1.1) |
| RFP-S05-017 | A FAIL shall disable merge/build until resolved or an approved downgrade | VOY-UIUX-F-05-04 | AC-05-017 | `05 · Checks · FAIL → Merge disabled` | `22` gate class (O-24); confirm-before-write (register §3 must-match) |
| RFP-S05-018 | Agent-drafted expectations shall never auto-activate | VOY-UIUX-F-05-04 | AC-05-018 | `05 · expectation draft badge → human activation` | register §1.1 REJECT-SELF; `AC-AG-003` class |
| RFP-S05-019 | A target-state declaration (agent or human, at parity) shall derive the DAG and the derived steps shall render before anything runs (`Estado objetivo` toggle) | VOY-05-901 | AC-05-901 | `05 · Estado objetivo · authoring declarativo · spec-only · gap` | `register §4.1/§4.2` match row "Spark Declarative Pipelines" (agents declare target data states — annex 05-1 adoption note) |
| RFP-S05-020 | The compiler dry-run shall render derived steps + errors + warnings and block `Ejecutar run` while errors exist; the run starts only from the human lane with a receipt | VOY-05-902 | AC-05-902 | `05 · compile → dry-run · 5 pasos derivados · 0 errores · 1 advertencia` → `[Ejecutar run]` | `register §4.2` must-match declarative-compile class; confirm-before-write (register §3); REJECT-SELF (human publish) |
| RFP-S05-021 | The remediation card (run/data-drift instance of the ONE shared card, O-29) shall show root cause + plan and write a receipt only after human approval (REJECT-SELF enforced) | VOY-05-903 | AC-05-903 | `05 · drift remediation card · spec-only · gap` | `benchmark §2.1a` "Lakeflow Connect" drift remediation/root-cause row (shared with 02's wave-2 note); `CR3 cr3_15_pal_healthchecks` |
| RFP-S05-022 | Rejection of a remediation shall keep the failure open and write a rejection receipt — never a silent auto-fix | VOY-05-904 | AC-05-904 | `05 · drift card · [Reject]` | honest-status semantics (register §1.1); O-29 single-receipt-type law |
| RFP-S05-023 | Every declaration/apply shall write exactly one receipt (actor, lane, before/after, undo handle); a failed compile renders `fail-closed`, never a half-derived DAG | VOY-05-905 | AC-05-905 | `05 · receipts strip E` + `fail-closed` compile state | RFP-NF-002 receipts law (15, G-15); fail-closed law (RFP-00 §1 law 5) |
| RFP-S05-024 | The Pipeline Builder shall carry a **Proposals tab** listing agent-proposed graph changes (steps/edges added, moved, removed) each with a diff and review-before-apply — apply is human-only and receipted (REJECT-SELF) | VOY-05-906 | AC-05-906 | `05 · Proposals tab` | `register §4.1/§4.2` match rows (Palantir adoption — proposals tab class); `08 §8` must-clone **#3** action types spine |
| RFP-S05-025 | The canvas and its YAML rendering shall stay in strict parity (edit either side and the other reflects), and run policies (retry, timeout, SLA, admission class) shall be declared at graph level with per-step inheritance visible — never silently re-declared per step | VOY-05-907 | AC-05-907 | `05 · [Pseudocode] toggle` + YAML pane + policy header | `register §4.1/§4.2` match rows (Snowflake/IOMETE adoption — graph-level policy inheritance) |

Pairing basis (§7 discloses): the annex instantiates `VOY-UIUX-F-05-01…-04` as the four section
anchors (05-1 Pipeline Builder · 05-2 Run History & Build Details · 05-3 Branch→Proposal→Checks→Merge
· 05-4 Data Expectations), so base rows share their section's anchor ID in row order (05-1 →
AC-05-001…005 · 05-2 → 006…009 · 05-3 → 010…014 · 05-4 → 015…018); the wave/adoption registers bind
VOY-05-901/902/905 (target-state block, annex line 80), VOY-05-903/904 (remediation block, annex line
210) and VOY-05-906/907 (adoption register rows) ↔ their ACs verbatim.

## §3 HITL gates (release gates — solo humano)

| Gate (G-row) | Human-only verb | REJECT-SELF site (hidden affordance + service DENY + denial receipt) | Queue `request_type` (14) | Typed-confirm phrase | Binding |
|---|---|---|---|---|---|
| Human publish (target-state) | `[Ejecutar run]` after compile → dry-run — the run starts ONLY from the human lane with a receipt; blocked while errors exist | the declaring agent never publishes its own declaration; both lanes declare at parity but publish is human-only (AC-05-902) | `action_execution` (live enum; publish/run item) | `—` (explicit `Ejecutar run` press) | VOY-05-901/-902/-905 · AC-05-901/902/905 |
| Draft Save (agent-authored DAG) | `Save` — explicit, never autosave | agent-drafted steps stay unsaved draft until a human saves (AC-05-005) | `action_execution` (when policy requires approval for the draft apply) | `—` | VOY-UIUX-F-05-01 · AC-05-005 |
| Proposal apply / merge (REJECT-SELF) | `Apply` / `Merge` on an agent-proposed graph change — human-only, receipted; FF-only | the proposing agent's apply affordance is hidden and the service DENYs (VOY-05-906); FAIL checks or unresolved conflicts disable Merge (AC-05-011) | `action_execution` (live enum; merge item) | `—` (decision verb; reason required on reject) | VOY-05-906 · AC-05-010…014 |
| Drift-remediation approval (O-29 run/data-drift instance) | `Approve fix` / `Reject` on root cause + plan | the proposing agent's Approve is hidden + DENYed (AC-05-903); rejection keeps the failure open + rejection receipt — never a silent auto-fix (AC-05-904) | `action_execution` (live enum) | `—` | VOY-05-903/904 · AC-05-903/904 |
| Expectation activation / downgrade | `Activate expectation` · `Approved downgrade` of a FAIL gate — human-only | agent-drafted expectations never auto-activate (AC-05-018); agents never downgrade their own failing gate | `policy_change` (live enum — build-gate policy change; honest class until §5 refinement ships) | `—` (decision verb + reason) | VOY-UIUX-F-05-04 · AC-05-017/018 |
| Artifact download | `Download artifacts` — permitted roles only | unauthorized download hidden-not-disabled + service DENY + denial receipt | `data_export` (live enum — data-bearing package) | `—` | VOY-UIUX-F-05-02 · AC-05-009 |
| Undo handle (G-15) | `Undo` on declaration/apply/merge receipts — human decision per 15's matrix | agents never revert; undo = new inverse receipt (VOY-05-905), never a silent revert | `—` (inverse receipt via 15) | `—` | VOY-05-905 · AC-05-905 · G-15 |

Cross-cutting gates that touch this screen: **G-04** — `required_approvers_count` = 1; no "awaiting
co-approval" chips on proposals or remediations. **G-05** — `Amend` composite renders `spec-only ·
gap` where reached from here (no amend route). **T-05** — no surface claims an API-side
requester≠approver guard as current fact beyond verified code
(`apps/approvals/services.py:109-166` = REQUIRED fix). **T-06** — unmatched decision classes render
`action_execution` + visible `tipo pendiente` chip until the adjudication §5 enum extension ships.

## §4 Dual-drive + honesty obligations

**Both lanes (VOY-UIUX-D-01):** the agent lane edits DAGs/drafts declarations and expectations,
proposes graph changes and remediations as `14` items, and runs compile dry-runs; the human lane
authors the same artifacts through the canvas, YAML pane, Proposals tab and Checks. One receipt
shape both lanes (actor, lane, before/after, policy verdicts, undo handle) in ledger 15. REJECT-SELF
enforced twice on every release gate (hidden affordance + service DENY + denial receipt);
unpermitted tools invisible; DENY terminal per call. **VOY-UIUX-D-02:** zero model-brand strings —
the builder renders its compute/admission classes as governed configuration only.

**Gap markers that MUST render on this screen:**

- **Target-state compiler + dry-run = `spec-only · gap`** (VOY-05-901/902 designed-forward): no
  declarative compiler exists in the verified inventory; the `Estado objetivo` toggle renders
  honest `spec-only · gap`, derived steps render `unavailable`/empty rather than fabricated, and
  nothing implies a DAG can be derived today.
- **Drift-remediation engine = `spec-only · gap`** (VOY-05-903/904): the run/data-drift card renders
  root cause + plan with `unavailable` honesty until an engine exists; no auto-fix is ever implied.
- **Typed per-`transform_type` boards, the proposal object, expectation CRUD and the Gantt timeline
  are `spec-only`** (boards: catalog live, board UI spec-only) — each labeled in place; run history
  renders the live rows (list/matrix) and marks the Gantt.
- **O-23 scheduler law on pipeline schedules:** `Schedule`/`Timezone` fields are storage-only —
  wherever a schedule implies firing the canonical string renders verbatim:
  `spec-only · gap: scheduler not implemented (storage-only)`, next-fire `—` (sole gap authority =
  `19`, no second `ScrapeSchedule` writer).
- **Replay honesty (O-28):** `Resume` asserts hash equality and replays the ORIGINAL bindings; when
  refs moved, the UI states it — never silently re-resolves (AC-05-007).
- **Merge honesty:** FF-only; non-FF shows the rebase card (AC-05-012); dataset branches expose no
  Merge affordance (AC-05-014); rejections stay visible and inspectable (AC-05-013).

## §5 Screen-specific non-functional rows

| RFP ID | Non-functional row | VOY-* / anchor | Evidence / binding |
|---|---|---|---|
| RFP-S05-N01 | Tenant binding on every pipeline/run/expectation read+write (`X-Tenant-ID` ↔ JWT; mismatch → 403 `tenant-binding` card) | VOY-UIUX-F-05-01/-02 · AC-05-004 | RFP-NF-008 · `09 §1` |
| RFP-S05-N02 | Fail-closed on policy-store outage and on failed compile: writes denied, `fail-closed` rendered, never a half-derived DAG or optimistic node | VOY-05-905 · AC-05-905 | RFP-NF-001 |
| RFP-S05-N03 | Run provenance completeness: pinned input snapshot hashes + git sha + spec hash on every run detail; backfill parentage recorded | VOY-UIUX-F-05-02 · AC-05-006/008 | RFP-NF-002 receipts law |
| RFP-S05-N04 | Keyboard-only operability of the canvas (add/connect/select without drag; drag never the only path), validation panel and checks; focus ring ≥ 2 px at 3:1; verdict pills carry text labels | VOY-UIUX-F-05-01/-04 · AC-05-002/016 | RFP-NF-006 · WCAG 2.1.1/1.4.11 |
| RFP-S05-N05 | Every governed action audited within 1 request (save, validate, publish, apply, merge, downgrade, download) with actor + tenant | VOY-UIUX-F-05-01 · AC-05-005 (telemetry `voyant.ui.pipeline.*`) | RFP-NF-002 · `08 §8` #18 |
| RFP-S05-N06 | Canvas ⇄ YAML parity invariant: round-trips without divergence; graph-level policies render once with inheritance visible | VOY-05-907 · AC-05-907 | `register §4.1/§4.2` (Snowflake/IOMETE adoption) |
| RFP-S05-N07 | Verdict honesty: `PASS`/`FAIL`/`STALE`/`DROP` + `not-evaluated` distinct (O-24 vocabulary, `22`); FAIL always disables merge/build until resolution or approved downgrade | VOY-UIUX-F-05-04 · AC-05-016/017 | O-24 single-vocabulary law |
| RFP-S05-N08 | Every console action has a CLI verb and an agent (MCP) verb — publish/apply human-only in both lanes at parity | VOY-UIUX-D-01 · AC-05-902 | RFP-NF-009 parity law (Pillar 9) |

## §6 Out of scope / owned elsewhere (deep links, never a second state machine)

| Capability | Owner | This chapter shows |
|---|---|---|
| Check verdict vocabulary `PASS/FAIL/STALE/DROP` (O-24) | **22** | Checks render 22's vocabulary; verdict authority is never restated |
| Drift policy (`block \| warn \| auto-apply`) + connector-schema instance of the shared card (O-29) | **02** | the run/data-drift instance only — ONE card, ONE receipt type |
| Scheduler semantics + unattended firing (O-23) | **19** (sole `ScrapeSchedule` writer) | the canonical gap string on schedule fields; no firing implied |
| Receipts ledger + undo authority (O-13/O-15, G-15) | **15** | receipts + `[Undo]` handles emitting 15's inverse-receipt contract |
| Approvals queue + decision verbs incl. Amend (O-11/O-12, G-05) | **14** | `14` items for publish/apply/remediation/downgrade decisions |
| Lineage read model (O-30) | **09** | run outputs cite lineage edges; graph truth lives in 09 |
| Ontology promotion + ODL handles | **04** | 05-3 merges are pipeline-graph merges; ontology promotion lives in 04-5 |
| Compute spend truth (O-08) | **20** | run cost rows read `20` or render `unavailable` (N-02) |
| Dataset History entry point | **02** | deep links into 05-2 run details (O-28 owner here) |
| Shell frame + palette | **00** | builder under the ONE shell; degraded banner copy strings only |

## §7 Traceability completeness

Programmatic count of the annex `docs/design/screens/05-pipelines-versioning.md`: **11 requirement
VOY-\\* IDs** = 4 section anchors `VOY-UIUX-F-05-01…-04` (instantiated at annex section headers
05-1…05-4) + 7 wave/adoption rows `VOY-05-901…-907` (901/902/905 target-state block + 903/904
remediation block + 906/907 adoption register), and **25 AC IDs** = `AC-05-001…-018` +
`AC-05-901…-907`. The annex also cites shared VOY-UIUX-D-01/D-02 (bound in §4) and doc refs
VOY-DESIGN-08/10 (evidence column) — not register requirements, not counted.

**All 11 VOY-\\* IDs of the annex are covered (25 functional rows + 7 gate rows; zero uncovered).**
All 25 AC IDs are covered by exactly one §2 row each (RFP-S05-001…025, one testable shall per row).
Because the annex binds VOY IDs at section granularity for the base register (4 anchors across 18
base ACs), rows within one section share that section's anchor ID in row order — disclosed here,
never a duplicated invention.

**Doc-truth flags (carried to REPORT):** (1) no VOY-\\* ID was invented — every row resolves to a
section anchor or a wave/adoption row ID; (2) the target-state compiler, the drift-remediation
engine, typed transform boards, the proposal object, expectation CRUD and the Gantt are
`spec-only · gap` — AC-05-901…905 and AC-05-015 depend on them and their surfaces must render honest
`unavailable`/empty states (VOY-05-905 law); (3) pipeline `Schedule` fields are storage-only and
display the canonical O-23 gap string verbatim wherever firing could be implied.
