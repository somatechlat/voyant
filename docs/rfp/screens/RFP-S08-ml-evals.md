# RFP-S08 — ML Evals (CRUCIBLE suites · runs · compare · scorecards · model registry lifecycle · tune-feedback gap)

- **Chapter ID:** RFP-S08 (`docs/rfp/screens/RFP-S08-ml-evals.md`)
- **Bound spec (normative annex):** `docs/design/screens/08-ml-evals.md` — the annex carries the
  full text (§1.2 register `VOY-08-901…908` + §11 traceability `VOY-UIUX-F-08-01…05`); this chapter
  carries the verifiable shall-rows (RFP-00 §2).
- **Bound mockup (visual contract):** `docs/design/mockups/08-ml-evals.html` — run header + score
  strip · suites table · compare + scorecards · model registry lifecycle · eval → tune + feedback
  humano (`spec-only · gap`) · HARD EVAL GATE chip.
- **Pillar:** RFP-SCOPE-APPROVED §1 — **Pillar 2 (Agent platform · CRUCIBLE eval gates)**.
- **PKG/M milestone:** **M3 · PKG-A/Ax** (agent platform) — gate: AI agents w/ per-agent
  permission model + eval gates (RFP-00 §5).
- **Status:** `draft · pending user approval gate` (RFP-00 §7) · ISO/IEC/IEEE 29148:2018 ·
  honesty markers inherited from the annex are binding (RFP-00 law 7).

---

## §1 Scope binding

**Owns (per `2026-12-16-overlap-adjudication.md` §2):**

- **O-04 — CRUCIBLE suites/cases/evaluators + runs + compare + agent scorecards** as an
  **evidence-only** surface (G-03): this screen renders gate evidence; activation/upgrade
  decisions route to **07** and 08 never renders an approve affordance.
- The CRUCIBLE surface: run matrix (`GET /evals/runs/{id}/metrics`), `llm_judge` reasoning drawer,
  suites/evaluators tables (7 built-in judges incl. `llm_judge`), Compare run A vs run B
  (regressions first), Scorecards (drift + trust), failure taxonomy buckets, model registry
  lifecycle rows (deploy/rollback evidence), and the wave-2 Tune + human-feedback block
  (`spec-only · gap` UI).
- Evals requirements `VOY-UIUX-F-08-01…05` + `VOY-08-901…908` (annex §11 + §1.2 rows).

**Deep-links instead of owning (never a second state machine):**

| Seam | Owner | This screen shows |
|---|---|---|
| Agent/capsule activation decision (**O-03**, G-03) | **07** | `gate BLOQUEADA` / unactivated-run chips as evidence; the decision card lives in 07/14 |
| Model deploy/rollback lifecycle | **29** model registry | `Production · v3` + rollback rows are read-only evidence; `DEPLOY` routes to 29 (§4 gap marker 5) |
| Decisions queue (**O-11**) / receipts (**O-13**) | **14** / **15** | Gate + deployment approval items in 14; every verdict/rating a receipt in 15 |
| Agent spend (**O-07**) / tool-call trace (**O-06**) | **24** | Scorecard provenance deep-links trace + spend rows |
| Feedback → workflow changes | **06d** (workflows) | A regression case's fix path deep-links the builder; this screen stores no workflow |
| Eval-gated scheduling/refresh | **19/22** | Suite-gating config renders thresholds as evidence; firing is 19/22 |

## §2 Functional requirements

| RFP ID | Obligation (shall) | VOY-* | AC-* | Mockup element | Competitive evidence |
|---|---|---|---|---|---|
| RFP-S08-001 | The model registry lifecycle region shall render version/state/endpoint/rollback evidence rows; deployment renders `pending-approval` until the `model_deployment` approval resolves and rollback creates a NEW deployment record (history preserved) | VOY-UIUX-F-08-01 | AC-08-005 | 08 · "Model registry · lifecycle" · "Production · v3" | Palantir 08 §5 Model Catalog (lifecycle, playground, comparison) — CLONE (lifecycle + endpoints + rollback) · CR5 — no vendor eval-gates deploys; CRUCIBLE is unique |
| RFP-S08-002 | Feature group statistics and online lookup (`/features/online/{entity_key_value}`) shall render with fetch timestamps, and compute failures show per-feature errors — never a silent partial table | VOY-UIUX-F-08-02 | AC-08-006 | 08 · feature stats region | Palantir 08 §3 Dataset Preview sample/statistics — SIMPLIFY · CLONE (entity query + group stats) |
| RFP-S08-003 | The CRUCIBLE suites/cases/evaluators surface shall render the run matrix as exactly `GET /evals/runs/{id}/metrics` rows (one per case × evaluator, `score` ∈ [0,1], explicit `passed`), and `llm_judge` cells shall expose the judge's reasoning + verdict JSON with an unreachable judge rendering `not-evaluated`, never `pass` | VOY-UIUX-F-08-03 | AC-08-001, AC-08-002 | 08 · "Suites · evaluators" · "Inspector · run 4f2a91" · "Métrica" | Palantir 08 §5 AIP Evals suite editor + evaluator families — CLONE+AGENTIC · CR5 V4 scorer UI |
| RFP-S08-004 | Runs + compare/diff shall list regressions FIRST, show expected-vs-actual per differing case, and flag suite mutations between the two runs | VOY-UIUX-F-08-04 | AC-08-003 | 08 · "Compare · run A vs run B · regressions first" · "Run B vs A: …" | Palantir 08 §5 AIP Evals results (per-metric pass/fail, debug view, compare+diff) — CLONE+AGENTIC |
| RFP-S08-005 | The agent scorecard shall show per-agent eval history (CRUCIBLE runs + `/ml/agents/{id}/evaluations`), failure taxonomy buckets, drift alerts and human trust ratings — trust ratings never writable by an agent — with provenance linking each score to run id, case id, evaluator key + params and target label; the two evaluation systems stay labeled distinctly until converged | VOY-UIUX-F-08-05 | AC-08-007, AC-08-008 | 08 · "Agent scorecards · drift + trust" · "Failure taxonomy · analyst-02" | Palantir 08 §5 Agent Stack session debugging + §9 verified gap — SPEC-ONLY, **our edge** · CR5 |
| RFP-S08-006 | The Tune panel shall show failing cases with synthetic-data generation (labelled `datos sintéticos`, shape `[inferred]`) and agent-proposed prompt/config adjustments for human review | VOY-08-901 | AC-08-901 | 08 · "Tune · casos fallidos → ajustes" · "datos sintéticos" | V4 Databricks eval-tune loop (register §1.4) · annex honesty markers (`[inferred]`) |
| RFP-S08-007 | `Ejecutar tuning` shall PRODUCE a new eval run (distinct run id + `triggered_by`) — never mutate the failed run and never mark any case passing; both runs are immutable evidence | VOY-08-902 | AC-08-902 | 08 · "Ejecutar tuning" | V4 · register §1.1 receipts + forward-only undo row (immutable runs) |
| RFP-S08-008 | The gate shall remain human-activated and tuning never auto-passes its own gate (REJECT-SELF): a tuning run can never flip gate status and the activation decision routes to `07` (G-03) — this screen renders gate evidence only | VOY-08-903 | AC-08-903 | 08 · "HARD EVAL GATE" · "gate BLOQUEADA" · "REJECT-SELF · la promoción de etapa la decide un humano" | CR5 — no vendor eval-gates deploys (CRUCIBLE unique) · register §1.1 REJECT-SELF row |
| RFP-S08-009 | The human-feedback block shall render a 1–5 stakeholder rating + comment and convert a rated output into a regression case; the agent can never write its own rating | VOY-08-904 | AC-08-904 | 08 · "Feedback humano · stakeholders" · "Convertir en caso de regresión" | V4 human-review as first-class scorer state · register §4.2 #4 (Databricks ASK/scorer) |
| RFP-S08-010 | Every tuning proposal, tuning run, rating and derived case shall write exactly one receipt (actor, lane, before/after, undo handle); undo is a new receipt; policy-store outage disables tuning + feedback writes `fail-closed` | VOY-08-905 | AC-08-905 | 08 · tune block footer · degraded banner | register §1.1 receipts + fail-closed-default rows (CR3 · CR5) |
| RFP-S08-011 | The scorer dialog shall expose the built-in judge/evaluator set (the 7 built-ins incl. `llm_judge`) and let a human author scorer parameters; custom scorers render only after `register_evaluator` registration — no invented scorer keys | VOY-08-906 | AC-08-906 | 08 · "Evaluators" · scorer dialog | register §4.2 #4 scorer dialog (Databricks) → 08/26 — must-match row |
| RFP-S08-012 | Scorecards shall render explicit **pass/fail** per suite and per case with a computed pass rate — never a bare average score; a suite with unevaluated cases shows `not-evaluated` and the pass rate never counts it as pass | VOY-08-907 | AC-08-907 | 08 · "Scorecards" · "Suite pass rates" · "Pass-rate" | CR5 V4 pass/fail per suite + case · honest-status-semantics row |
| RFP-S08-013 | Compare shall render **pass-rate deltas** between the two runs (Δ pass rate per suite and per evaluator) with regressions first — in addition to per-case diffs | VOY-08-908 | AC-08-908 | 08 · "Run B vs A: …" delta strip | CR5 V4 Δ-tests next to every eval score (register §1.4) |

## §3 HITL gates

Interim rule for enum-extension types (adjudication §5, `spec-only · gap` until shipped): render
`model_deployment` where live and `action_execution` + a visible `tipo pendiente` chip for
extension types — never silently mis-typed. REJECT-SELF is enforced TWICE everywhere (affordance
hidden from requester + service DENY with denial receipt); the API-side guard is a **REQUIRED
implementation item (T-05), never claimed "done"**.

| Gate | Human-only verb | REJECT-SELF site | Queue request_type |
|---|---|---|---|
| G-03 evidence-only verdict (08 renders evidence; the decision routes to 07) | (none on this screen — decision verbs live on 07/14) | gate evidence card: no approve affordance exists on 08; the tuning run's own gate-flip affordance hidden + DENY (AC-08-903, AC-AG-003) | `action_execution` (live enum; item created on 14) |
| J3 model deployment / rollback | `Approve deploy` (in 14) + `Rollback` (new record) | deployment card: requester's approve affordance hidden + service DENY (AC-08-005) | `model_deployment` (live enum) |
| J4 stage-promotion proposal (agent proposal: promote v4) | stage promotion — human decision ("la promoción de etapa la decide un humano") | proposal card: agent self-promotion affordance hidden + DENY with receipt | `action_execution` (live enum) |
| J4 human-rating gate (stakeholder feedback) | `Rate 1–5` + comment (human principal) | rating surface: agent writes hidden + DENY `fail-closed` (AC-08-904) | `action_execution` (live enum) |
| J4 destructive-delete gate (delete run/suite/case) | typed-confirm destructive delete (`09 §7`) | agent delete affordance hidden + DENY with denial receipt | `action_execution` (live enum) |

## §4 Dual-drive + honesty obligations

**Both lanes per action class (VOY-UIUX-D-01):**

| Action class | Human lane | Agent lane | Receipt / enforcement |
|---|---|---|---|
| Read runs/metrics | run matrix + inspector drawer | `evals.read`-class granted tools | same matrix both lanes (AC-08-001) |
| Compare runs | Compare surface (regressions first) | granted compare tools | suite-mutation flags (AC-08-003) |
| Author scorers | scorer dialog (human-authored params) | `register_evaluator` for custom scorers only | no invented scorer keys (AC-08-906) |
| Tune | `Ejecutar tuning` (human-activated) | agent proposes adjustments only | new immutable run + receipt (AC-08-902/905) |
| Rate outputs | `Convertir en caso de regresión` (human rating) | NEVER (AC-08-904) | feedback receipt |
| Deploy / rollback | 14 approval (`model_deployment`) + 29 lifecycle | NEVER | deployment receipt (AC-08-005) |

**Mandatory gap markers on this screen (render verbatim; honesty law, RFP-00 law 7):**

1. **Tune/feedback = `spec-only · gap`:** the tuning backend does not exist — every Tune panel
   element renders `spec-only · gap` until it ships (AC-08-901); the panel's controls are the
   specified UI, never claimed as working.
2. **No compare endpoint (UI composition):** Compare is composed client-side from the two runs'
   metric feeds — never rendered as a server-side diff service (annex §10 honesty gap).
3. **No scorecard/trust/drift API (`spec-only · gap`):** scorecard aggregates, drift alerts and
   trust ratings render from stored evaluations + `[inferred]` where computed client-side; there is
   no live series to fabricate (AC-08-007).
4. **Two evaluation systems convergence gap:** CRUCIBLE runs vs `AgentEvaluation` remain labeled
   DISTINCTLY until converged (AC-08-008) — never merged into one number.
5. **Never deploy from 08:** deployment/rollback routes to 29 model-registry lifecycle; this screen
   renders `pending-approval` evidence only (AC-08-005).
6. **Judge outage → `not-evaluated` = fail-closed:** never zero score, never `pass`, never a
   passing gate (AC-08-002/907).
7. **REJECT-SELF double enforcement is REQUIRED at implementation** (T-05) — never stated as done;
   AC-AG-003 binds both enforcement sites (§3 evidence-only gate).

## §5 Non-functional rows specific to this screen

Rows bind annex ACs and platform NFRs (RFP-00 §4); no new `VOY-*` IDs are invented (RFP-00 §2).

| RFP ID | Non-functional obligation (shall) | Binding / evidence |
|---|---|---|
| RFP-S08-014 | Every route shall be tenant-scoped (`X-Tenant-ID` bound to JWT); cross-tenant suite/run/metric access renders the denial/404 state — never another tenant's data | AC-08-004 · RFP-NF-008 · annex §7 tenant rule |
| RFP-S08-015 | Policy-store outage shall disable gated actions and render the degraded banner; no run/pass status is optimistically rendered | AC-08-009 · RFP-NF-001 · `09 AC-AG-005` posture |
| RFP-S08-016 | Secrets/credentials shall never render in any state; evaluator params mask auth material | RFP-NF-003 · N-11 |
| RFP-S08-017 | WS/refresh drop shall mark the run matrix + scorecards `stale` + timestamp and disable mutating controls within `motion.duration.slow` | annex §6 offline rows |
| RFP-S08-018 | Empty states shall render editorial voice + real counts (empty suites · "Último run" none) — never a bare grid, never an empty chart implying healthy | annex §6 empty rows · honest-status-semantics row |
| RFP-S08-019 | Permission classes shall hold: read/compare per `read:evals`; scorer authoring + tuning per `write:evals`; deploy approvals human-only; auditor read + export only | annex §8 matrix · RFP-NF-008 |
| RFP-S08-020 | Every verdict/rating/deployment shall write a forward-only receipt (before/after + policy trace + lineage + undo handle); undo is a new receipt, and there is no undo tool | AC-08-905 · RFP-NF-002 (O-13, screen 15) |

## §6 Out of scope / owned elsewhere (O-row deep links)

- **07 — agent/capsule activation + grant lifecycle (O-03, G-03)**: activation decisions live there;
  08 is evidence-only.
- **29 — model registry lifecycle**: deploy/rollback records; 08 shows evidence rows only.
- **14 — decisions queue (O-11) / 15 — receipts + undo (O-13)**: deployment + promotion items and
  all receipts live there.
- **24 — agent spend (O-07) + tool-call trace (O-06)**: scorecard provenance deep-links those rows.
- **06d — workflow builder (fix path for regression cases)**: a case's remediation edits live there.
- **19/22 — scheduler/data-sync firing**: suite-gating config is evidence; firing is theirs (O-23 seam).
- **26 — conversation-surface scorer dialog** (register §4.2 #4 shares the scorer semantics): the
  eval-side scorer dialog here is the eval-authoring instance.

## §7 Traceability completeness

Programmatic count (grep of requirement IDs in `docs/design/screens/08-ml-evals.md`):
**13 unique IDs** — `VOY-UIUX-F-08-01…05` (5, §11 traceability rows) + `VOY-08-901…908` (8, §1.2
wave-2 register rows). **All 13 covered** by §2 rows RFP-S08-001…013 (one row per ID; zero
uncovered). The wave-1 rows `F-08-01…05` bind to their covering ACs as an explicit interpretation
(the annex §11 table maps them to Palantir benchmark sections): F-08-01→AC-08-005 (registry
lifecycle + deployment approval) · F-08-02→AC-08-006 (feature stats + online lookup) ·
F-08-03→AC-08-001+AC-08-002 (matrix + judge reasoning) · F-08-04→AC-08-003 (compare/diff) ·
F-08-05→AC-08-007+AC-08-008 (scorecards + provenance). The register rows `VOY-08-901…908` bind
exactly to `AC-08-901…908` per the annex §1.2 table. All 17 annex ACs (`AC-08-001…009` +
`AC-08-901…908`) + shared `AC-AG-003` are bound in §2/§3/§4/§5. Shared law IDs
`VOY-UIUX-D-01/D-02` are platform law (RFP-00 §2), covered by the §4 dual-drive matrix and the
master-level audit rows, not re-counted per screen. Flagged unmet needs (report, not silent
scope): (a) `VOY-08-901`'s synthetic-data generation has no live backend — its AC (AC-08-901)
asserts the labelled `spec-only · gap` UI shape only (§4 gap marker 1); (b) `VOY-UIUX-F-08-05`'s
drift/trust surfaces lack a live API (§4 gap marker 3) — bound to AC-08-007/008 honesty clauses
pending the scorecard API deliverable.
