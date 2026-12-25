# RFP-AS — AUDIT SERIES & MILESTONE EXIT CRITERIA (M0–M7) (2026-12-16)

**Document ID:** VOYANT-RFP-AS-AUDIT-SERIES-2026-12-16
**Status:** `draft · pending user approval gate` — docs only, NO CODE (`2026-12-16-RFP-00-MASTER.md` §7).
**Compliance:** ISO/IEC/IEEE 29148:2018 · ISO/IEC/IEEE 29119-1 (testing) · ISO 9001:2015 (QC).
**Role in the set:** the per-milestone audit series named in `RFP-00-MASTER.md` §0. Every milestone
M0–M7 exits ONLY through this series (RFP-00 §5 closing rule; `2026-12-16-RFP-SCOPE-APPROVED.md`
§1 Pillar 10).
**Parents:** `RFP-00-MASTER.md` (§2 conventions · §4 RFP-NF rows · §5 delivery map · §6 gaps) ·
`2026-12-16-RFP-SCOPE-APPROVED.md` (§2 audit record · §3 gaps register) ·
`docs/design/research/2026-12-16-overlap-adjudication.md` (46 O-rows · 16 G-rows · 7 T-rows) ·
`docs/design/12-ENGINEERING-STACK.md` §5 (verification gates) ·
`docs/plans/2026-12-16-IMPLEMENTATION-PLAN.md` (§7 PLAN-M* exit shalls · §8 PLAN-VV-* · §9 AC
ranges) · `RULES.md` §12/§15/§16.

> **Convention note (RFP-00 §2):** rows below are shall-style, single-idea, testable. These audits
> are the verification column of every other RFP chapter — a row here never restates a functional
> obligation; it states how and when that obligation is *proved*.

---

## 1. The four mandatory audits (run per milestone, in order)

| ID | Audit | Scope | Pass rule |
|---|---|---|---|
| **A1** | Overlap / single-owner audit | Every capability of the milestone's screens is checked against the adjudication's **46 O-rows**: exactly one owning chapter; non-owners show read-only views or deep links; shared components (O-06 trace row · O-29 remediation card · O-44 degraded banner · O-45 N-02 `unknown ≠ 0` / stale ≠ green) exist exactly once | **no second state machine anywhere**; every O-row maps to ≤1 writer; zero divergent copies of a shared semantic (freeze, replay, ack, cost denominators) |
| **A2** | Doc-truth audit | Every measured claim in docs touching the milestone (counts, LOC, endpoints, tools, test totals, SLOs) is re-measured against code using `check_doc_truth.py`-class gates (`scripts/verification/`) | every numeric claim reproduces or is retracted; `[unverified]` claims stay marked (RFP-NF-011) |
| **A3** | Gate sweeps | (a) dual-drive: both lanes for every action · (b) REJECT-SELF at BOTH sites (affordance hidden + service DENY with denial receipt) · (c) fail-closed degradation · (d) zero model-brand strings · (e) mermaid node-label law `( ) : " ' §` · (f) ≤650 lines per authored file · (g) honesty markers intact | all sweeps green; any red = milestone may not exit |
| **A4** | Honesty audit | Every `spec-only · gap` / `[inferred]` / `[unverified]` marker in the milestone's artifacts is inventoried and matched to reality | a marker is cleared **only when the backend truly lands** (RFP-NF-012) with evidence attached to the audit record; never cleared speculatively |

## 2. Per-milestone verification obligations (in addition to A1–A4)

1. **Automated AC sweep + counts.** Every `AC-*` of the milestone's screens (AC ranges per
   implementation plan §9) exists as ≥1 automated test in the harness; the audit record stores the
   sweep counts (ACs total · ACs with tests · delta = 0 before exit). Harness baseline: 4,348 test
   functions (measured 2026-12-16 via `verify_doc_counts.py`; live count = CI).
2. **Playwright HITL-gate sweep.** Every HITL gate (the 16 adjudication G-rows instantiated on the
   milestone's screens) is exercised end-to-end: typed-confirm destructive verbs · human-only
   affordances hidden on the agent lane · denial receipts visible in the ledger.
3. **Two-party QC (RULES §16).** An independent verifier (not the author) re-runs the proofs on the
   real stack, fake-scans the diff (stubs · bare `return` · `TODO` · `NotImplementedError` in
   claimed-complete paths), fallback-scans, truth-scans, security-scans (RLS/masking/permissions
   wired on every touched data path) and records PASS / FAIL / BLOCKED. A FAIL is not a
   negotiation; BLOCKED escalates.
4. **Runtime verifiers in CI against the live stack.** benchmark · circuit-breakers · vault ·
   discovery · observability (`scripts/verification/verify_*.py`) run against the live Docker
   stack. **Offline failures are environment errors, not doc defects** (RFP-NF-010; scope §2 audit
   record). They must not be cited as documentation truth either way.

---

## 3. SHALL rows (RFP-AS-*)

| RFP ID | Obligation (shall) | Binding (VOY-* / spec / plan) | Verification |
|---|---|---|---|
| RFP-AS-001 | No milestone shall exit until audits A1–A4 are green and their evidence is appended to the audit record | RFP-00 §5 closing rule · PLAN §7 | milestone gate review |
| RFP-AS-002 | A1 shall verify every capability against the 46 O-rows: one owner chapter, no second state machine, non-owners read-only/deep-link only | `2026-12-16-overlap-adjudication.md` §2 | A1 output: O-row coverage matrix (46/46) |
| RFP-AS-003 | A1 shall verify each shared component (O-06 · O-29 · O-44 · O-45) exists exactly once and is imported, never forked | adjudication §2 rows | component inventory diff |
| RFP-AS-004 | A2 shall re-measure every numeric doc claim against code and fail the milestone on any unreproducible number | RULES §6 · VOY-ENG-LAW-03 · `check_doc_truth.py` | gate output in audit record |
| RFP-AS-005 | A2 shall lint the RFP set's own claims (`docs/rfp/**`), not only the legacy claim locations | `check_doc_truth.py` (verified: lints README.md · `docs/README.md` §9 · DEPLOYMENT · v4.1 spec §4.2 · V5 master plan §1.3 today) | new gate obligation, §5 item N1 |
| RFP-AS-006 | A3 shall sweep all seven gate classes (dual-drive · REJECT-SELF ×2 sites · fail-closed · model-brand strings · mermaid labels · ≤650 lines · honesty markers) on every artifact the milestone touches | RFP-00 §2 · §4 · PLAN-GOV-04 | sweep output per class |
| RFP-AS-007 | The REJECT-SELF sweep shall prove BOTH enforcement sites on every gated verb: affordance hidden on the agent lane AND service-side DENY fail-closed with a denial receipt | AC-AG-003 · VOY-UIUX-D-01 · PLAN-GOV-03 | denial-receipt tests + Playwright HITL sweep |
| RFP-AS-008 | A4 shall inventory every honesty marker and clear a marker only with attached evidence that the backend landed | RFP-NF-012 · gaps registers (RFP-00 §6 · scope §3) | marker inventory diff (added/kept/cleared+evidence) |
| RFP-AS-009 | Each milestone's audit record shall store automated AC sweep counts (ACs total · ACs under test · delta 0) | PLAN-VV-01 · plan §9 AC ranges | counts table in audit record |
| RFP-AS-010 | Every HITL gate of the milestone's screens shall pass an end-to-end Playwright sweep before exit | PLAN-VV-02 · RFP-00 §5 | Playwright report per milestone |
| RFP-AS-011 | Every screen's UI↔spec button parity (§4 registers) shall be checked mechanically; drift is a defect blocking exit | PLAN-GOV-05 · PLAN-VV-03 | parity check output |
| RFP-AS-012 | The 505 measured REST endpoints shall remain green at every merge during the milestone (live count pinned by `verify_doc_counts.py`) | PLAN-VV-04 | regression run per merge |
| RFP-AS-013 | Two-party QC shall record PASS/FAIL/BLOCKED per milestone, authored by a party other than the change author | RULES §16 | QC record with verifier identity |
| RFP-AS-014 | Runtime verifiers (benchmark · circuit-breakers · vault · discovery · observability) shall run in CI against the live stack; offline connection failures shall be classified environment errors, never doc defects | RFP-NF-010 · scope §2 audit record | CI logs with classification |
| RFP-AS-015 | Doc gates shall stay green throughout: ID · sections · ≤650 lines (`scripts/check_file_length.py`) · hex · mermaid · doc-truth · pinned counts | PLAN-VV-05 · `12-ENGINEERING-STACK.md` §5 | gate outputs in audit record |
| RFP-AS-016 | The string sweep shall fail any build containing a model-brand string in product surfaces or product docs | PLAN-GOV-04 · RFP-NF-005 · VOY-UIUX-D-02 | string sweep output |
| RFP-AS-017 | An ID-uniqueness sweep shall verify the full RFP set (RFP-S* · RFP-NF-* · RFP-DM-* · RFP-CL-* · RFP-AS-*) is collision-free and every VOY-* binds ≥1 AC-* | RFP-00 §2 ID law | new gate obligation, §5 item N2 |
| RFP-AS-018 | An undo-tool-absence sweep shall verify no gateway catalog entry is an undo tool on any lane | O-13 · `15-receipts-ledger.md` | new gate obligation, §5 item N3 |
| RFP-AS-019 | The scheduler gap label `spec-only · gap: scheduler not implemented (storage-only)` shall be cleared only by proven end-to-end firing: a stored `ScrapeSchedule` visibly firing and producing a receipted run | O-23 · T-03 · kestra study §8 R7 · AC-19-004 | firing evidence in the audit record (M4/M5, §4) |
| RFP-AS-020 | Performance SLO claims (Profile API latency · audience recompute cadence · sync watermarks) shall leave `[unverified]` only when pinned and tested | RFP-NF-011 · scope §1 Pillar 10 | measured SLO evidence in audit record |
| RFP-AS-021 | Every marker cleanup, gate failure and unresolved ambiguity shall be appended (append-only) to `docs/plans/a2a/LEDGER.md` and the milestone audit record | PLAN-GOV-07 · PLAN-CC-01 | ledger review |
| RFP-AS-022 | M1 shall not exit while the self-approval guard (T-05) is unimplemented: requester ≠ approver refusal fail-closed with denial receipt is a REQUIRED fix | **T-05 RESOLVED 2026-12-16** · `apps/approvals/decision_gate.py::gate_decision` + `ApprovalService.approve`/`reject` refusal → 403 with denial-receipt id (verified missing in `apps/approvals/services.py` 2026-12-16, before the fix) · AC-AG-003 · adjudication §4 | M1 exit gate met 2026-12-16: `test_ac_14_003_*` green · UI affordance-hide tracked as frontend item |
| RFP-AS-023 | Multi-approver shall never appear functional in any artifact while count = 1 is the enforced ceiling (G-04/O-43), and the 9 `request_type` extensions shall stay `spec-only · gap` with the `tipo pendiente` interim rule enforced | G-04 · O-43 · VOY-UIUX-F-14-12 · AC-14-010 | A3 honesty sweep + Playwright |
| RFP-AS-024 | The audit series' own verdicts shall be reproducible: each stores the command run, its output and the code revision measured | RULES §15 (proof on real stack) | audit record format check |

---

## 4. Per-milestone exit criteria (M0–M7 — what MUST be green)

Every row additionally requires **A1 + A2 + A3 + A4 green** (§1), the AC sweep counts (§2.1), the
Playwright HITL sweep (§2.2), two-party QC PASS (§2.3) and runtime verifiers run in CI (§2.4).
PLAN-M* shalls are cited, not restated, from the implementation plan §7.

| Milestone | MUST be green to exit (beyond A1–A4 + sweeps) | Explicit honesty gates |
|---|---|---|
| **M0** Foundation (PKG-F) | PLAN-M0-01 app runs in the Lit 3 + Vite console: login → shell → theme → language · PLAN-M0-02 every chrome region exists · PLAN-M0-03 `X-Tenant-ID` binding + 403 card · receipts spine boot (RFP-00 §5) · SDK typed client for live endpoints | shell renders `unavailable` as truth; no optimistic defaults |
| **M1** Trust core (PKG-G) | PLAN-M1-01 REJECT-SELF refused service-side with denial receipt · PLAN-M1-02 undo = inverse receipt, ledger forward-only · PLAN-M1-03 policy-store outage = DENY · PLAN-M1-04 DSR statutory clocks start, erasure human-only · **approvals + receipts + AEGIS + REJECT-SELF live · and the self-approval guard T-05 implemented (`apps/approvals/services.py`, REQUIRED fix — verified missing 2026-12-16)** | multi-approver display rule (G-04) enforced; `tipo pendiente` chip live for unmatched types |
| **M2** Data ops (PKG-D/Dx) | PLAN-M2-01 screens 02–05 bind only to live endpoints · PLAN-M2-02 agents never see secrets (credential bind human-only) · PLAN-M2-03 buffer restatement law holds in 03/32 · snapshot-pinned runs + immutable dataset snapshots proven by tests | drift-remediation extensions that are not built stay `spec-only · gap` (kestra study §9.3) |
| **M3** Agent platform (PKG-A/Ax) | PLAN-M3-01 every tool-sheet maps to registered MCP tools · PLAN-M3-02 no agent activates without a passing CRUCIBLE gate (`not-evaluated` = deny) · PLAN-M3-03 spend/rate/guardrail limits fail closed · tune-run immutability proven | tool-catalog drift pinned at implementation from `GET /mcp-gateway/tools/list` (80-vs-82 honesty row) |
| **M4** Web Data (PKG-W/W1) | PLAN-M4-01 every §4 control of 06a–f/06d wired or honestly labeled · PLAN-M4-02 scheduler gaps remain visible until PKG-W1 lands · PLAN-M4-03 proxy/fingerprint/credential surfaces human-only · flows created `disabled: true`, trigger-enable = approval item (REJECT-SELF ×2) | gap labels on 19/06e flip **only** with end-to-end firing evidence (AS-019); `52 templates unseeded` + stealth `spec-only · gap` stay visible |
| **M5** Ops (PKG-O) | PLAN-M5-01 `unknown` never renders `0`, stale never green · PLAN-M5-02 the scheduler fires stored cron — closed **by delegation** to the Kestra scheduler behind our receipt bridge (kestra study §9.1), with receipted runs proven end-to-end | firing proof attached before the storage-only gap label is cleared (AS-019) |
| **M6** Expansion (PKG-V1…V6) | PLAN-M6-01 each vertical's benchmark rows flip `spec-only` → `live` with evidence · PLAN-M6-02 raw rows never leave a clean room, release gates human-only · PLAN-M6-03 identity merges, training starts, deploys, releases human-approved (REJECT-SELF) | clean-room engine · notebook runtime · interop engine · CDP serving · Security-Ops backend stay `spec-only · gap` until their backend lands (A4) |
| **M7** Complete | PLAN-M7-01 all screens pass the full gate suite · PLAN-M7-02 every AC `pass` · full audit-series first full pass green (`12-ENGINEERING-STACK.md` §3 M7) · performance SLOs measured or still marked (AS-020) · two-party QC PASS | `RFP-TR-TRACEABILITY.md` rollup complete; no marker cleared without evidence |

**Flagged ambiguity (not silently resolved):** RFP-00 §5 places PKG-X screens (11·12·16·17·18·21)
in M5, while the implementation plan §7/§9 schedules PKG-X at M7. The exit table above follows the
implementation plan's sequencing for PKG-X work and records the discrepancy for a lead ruling
(PLAN-CC-01); an audit must not paper over this.

---

## 5. Tooling — existing gates (evidence) and required NEW gates (obligations only)

### 5.1 Existing verification tooling (verified in-repo 2026-12-16)

| Script | What it proves | Notes |
|---|---|---|
| `scripts/verification/check_doc_truth.py` | numeric doc claims vs code ground truth (single measurement source `verify_doc_counts.measure_all`) | lint scope verified: README.md · `docs/README.md` §9 · `docs/operations/DEPLOYMENT.md` · v4.1 functional spec §4.2 · V5 master plan §1.3 — **does not yet lint `docs/rfp/**`** (drives N1 below) |
| `scripts/verification/verify_doc_counts.py` | pinned snapshot counts still true | run 2026-12-25 green: 510 REST endpoints · 80 MCP tools · 4,348 test functions · 32 app packages · 29 INSTALLED apps · 170 OpenAPI paths · 18 Temporal workflows · 63 activities (2 snapshot metrics reported) |
| `scripts/verification/verify_benchmark.py` | benchmark workflow on Temporal | live stack required |
| `scripts/verification/verify_circuit_breakers.py` | circuit breakers against real downstream failures | real integration, no mocks |
| `scripts/verification/verify_vault.py` | Vault secret path behavior | live stack required |
| `scripts/verification/verify_discovery.py` | discovery engine: web search + spec parsing | live stack required |
| `scripts/verification/verify_observability.py` | Prometheus/metrics registry behavior | live stack required |
| `scripts/verification/verify_ml.py` · `verify_cleaning.py` · `verify_operational.py` | ML/forecasting · data-cleaning · operational preset primitives | live stack required |
| `scripts/check_file_length.py` | ≤650 lines per authored file (exempt: migrations · `infra/standalone/config/**`) | A3 class (f) |

### 5.2 NEW gate scripts the audits require (obligations — not implemented code)

| ID | Obligation |
|---|---|
| N1 | **RFP claim lint:** extend doc-truth coverage to `docs/rfp/**` so every measured claim in the RFP set reproduces against code (AS-005) |
| N2 | **RFP ID + traceability sweep:** uniqueness and format of RFP-S* / RFP-NF-* / RFP-DM-* / RFP-CL-* / RFP-AS-* IDs; every VOY-* bound to ≥1 AC-* and ≥1 RFP row (AS-017 · RFP-00 §2) |
| N3 | **Undo-tool absence sweep:** no gateway catalog entry may be an undo tool, on any lane (AS-018 · O-13) |
| N4 | **REJECT-SELF dual-site sweep:** for every gated verb, prove both enforcement sites + a denial receipt (AS-007) |
| N5 | **Honesty-marker inventory diff:** machine-diff of `spec-only · gap` / `[inferred]` / `[unverified]` markers between milestones; a cleared marker requires an evidence link (AS-008) |
| N6 | **Model-brand string sweep** over product surfaces + product docs (AS-016 · D-02) |
| N7 | **Mermaid label sweep** (`( ) : " ' §` forbidden in node labels; sequence messages exempt) + hex sweep (RFP-00 §2) |
| N8 | **UI↔spec button-parity check** per screen §4 register (AS-011 · PLAN-VV-03) |
| N9 | **AC↔test coverage sweep:** every `AC-*` maps to ≥1 registered test id in the harness; prints per-milestone counts (AS-009) |
| N10 | **HITL gate registry sweep:** every G-row rule maps to ≥1 Playwright spec; prints coverage (AS-010) |
| N11 | **Tool-catalog pin check:** the approval-required tool table (owned by 14) matches `GET /mcp-gateway/tools/list`; resolves the 80-vs-82 honesty row at implementation (T-07) |

All new gates ship as obligations now and as code only after the user approves the RFP
(RFP-00 §1.8 — no code before approval).

---

## 6. Traceability completeness + changelog

- SHALL-row count: **RFP-AS-001…024 = 24 rows**, unique IDs; they extend (never duplicate) the
  RFP-NF-001…012 rows of RFP-00 §4 — where an NF row exists (e.g. RFP-NF-010 runtime verifiers,
  RFP-NF-012 honesty clearing), this chapter adds the *procedure* and cites the NF row as binding.
- Known discrepancies — **all three RESOLVED by lead ruling 2026-12-16** (RFP-00 v1.1 changelog):
  (a) PKG-X milestone placement = **M7** per the implementation plan §7/§9 (RFP-00 §5 +
  `architecture-map.json` corrected); (b) Python-LOC figure rebased to the gate-script measurement
  **152,662** (2026-12-16, SNAPSHOT key, basis `*.py` excl. `migrations/ __pycache__/ .venv/
  node_modules/`; `doc_counts.json` refreshed via `--update`) — the 141,624 figure is superseded,
  its basis could not be reproduced `[unverified basis → superseded]`; (c) tool-registry path
  citations corrected to the live split `apps/mcp/tools_*.py` (RULES §10 + `12-ENGINEERING-STACK.md`
  §1.1/§3 — doc-truth fix applied).
- Changelog: 2026-12-16 · v1 · authored from the scope audit record, the adjudication, the
  implementation plan's PLAN-M*/PLAN-VV* shalls and the verification scripts verified in-repo
  (2026-12-16).
