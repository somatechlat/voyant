# RFP-S06c — Web Agent (Chat Composer) — natural-language → verified scraper plan → run

- **Chapter ID:** RFP-S06c (`docs/rfp/screens/RFP-S06c-scraper-web-agent.md`)
- **Bound spec (normative annex):** `docs/design/screens/06c-scraper-web-agent.md` — the annex
  carries the full text (incl. `VOY-UIUX-F-06C-01…07` §11 + wave-2 §1.2 rows); this chapter carries
  the verifiable shall-rows (RFP-00 §2).
- **Bound mockup (visual contract):** `docs/design/mockups/06c-scraper-web-agent.html` — composer ·
  intent chips · live capture (browser preview + agent steps) · plan → verify → approve → run →
  evidence trail · REJECT-SELF rail.
- **Pillar:** RFP-SCOPE-APPROVED §1 — **Pillar 4 (Web Data suite)** · **Pillar 1 (decision
  surface)** on the approval stage.
- **PKG/M milestone:** **M4 · PKG-W/W1** (web data) + **M2 · PKG-D** (decision surface) — gate:
  task console + REAL scheduled firing (RFP-00 §5).
- **Status:** `draft · pending user approval gate` (RFP-00 §7) · ISO/IEC/IEEE 29148:2018 ·
  honesty markers inherited from the annex are binding (RFP-00 law 7).

---

## §1 Scope binding

**Owns (per `2026-12-16-overlap-adjudication.md` §2):**

- The **conversational acquisition lane** of the suite: composer, intent chips, two option cards
  (run existing template / describe what I need), the multi-stage wizard with step rail, the
  agent's **verified scraper plan** (site · selectors · actions · validation · schedule · outputs
  · risks), the live capture surface (browser preview + agent steps), and the evidence trail.
- The **acquisition-stage REJECT-SELF rail** (VERIFY · PROPOSE · REVIEW) on the human-review stage.
- Web Agent requirements `VOY-UIUX-F-06C-01…07` (annex §11 rows).

**Deep-links instead of owning (never a second state machine):**

| Seam | Owner | This screen shows |
|---|---|---|
| Workflow persistence / Save (**O-37**) | **06d** | The approved plan's workflow deep-links `Editar workflow → 06d` — this screen persists no workflow state |
| Validation run-gate semantics (**O-36**) | **06d** | The plan's "validation" section cites the 06d `GET /scraper/templates/validate` verdicts (VALID / VALID-WITH-WARNINGS / INVALID) |
| Run form / execution (**O-35**) | **06 §5** (shared) | `Run → 06` executes the approved plan through the shared run form; runs/jobs live in 06 |
| Template catalog + publish (**O-38**) | **06b** | `use an existing template → 06b` is the catalog entry; the approved plan's `Save as template → 06b` publish queue |
| Scheduler / cron (**O-23**) | **19** | The plan's schedule column renders the gap string (§4) — no affordance implies a cron fires |
| Governed outbound export (**O-31**) | **21** | The plan's outputs column config only; execution is 21's contract |
| Decisions queue (**O-11**) / receipts (**O-13**) | **14** / **15** | The approve stage emits queue items; all state changes carry receipts |
| Credential binding | **02** bind / **09 §6** policy | The plan's login-bearing sites require human-only binding before run |

## §2 Functional requirements

| RFP ID | Obligation (shall) | VOY-* | AC-* | Mockup element | Competitive evidence |
|---|---|---|---|---|---|
| RFP-S06c-001 | The composer shall accept a natural-language scraping goal in Spanish and render the two option cards (run an existing template / describe what I need), routing the first to `06b` and the second into the workspace conversion: a numbered agent plan and a typed workflow draft, each labeled with its provenance lane (never a chat that fabricates jobs) | VOY-UIUX-F-06C-01 | AC-06C-001 | 06c · composer + intent chips · "¿Qué sitio web quieres extraer?" · plan card | CR5 ASK conversational acquisition (Databricks) — SIMPLIFY · CR4 cr4_01 Octoparse prompt-to-task — CLONE · register §1.2 D-01 (one lane, two front doors) |
| RFP-S06c-002 | The proposed workflow shall show typed steps with selectors and a per-step execution-scope badge (`executes today` vs `stored-only`); a stored-only step (click/scroll/pagination) can never be shown as executed, and the live capture surface (browser preview + agent steps) streams verification evidence — intent chips (product prices · business leads · SERP monitoring · documents/PDF · marketplaces) prefill the composer verbatim | VOY-UIUX-F-06C-02 | AC-06C-002 | 06c · "Browser preview" + "Agent steps" · typed step rows · intent chips row | CR4 cr4_01 (prompt-to-task intake) · V1 Quiver zero-config intent · register §4.2 #3 live workflow debugger → 07/19/24 |
| RFP-S06c-003 | The CHECKS panel shall show all five checks — validation verdict, robots.txt respect `[inferred]`, cost estimate (rendering `no history` instead of a number when metrics are absent), blast radius, and the unattended-schedule approval rule — before the decision bar is enabled; the multi-stage wizard (intake · design · review · run · evidence) renders a backward-safe step rail — never silently restart on a retry | VOY-UIUX-F-06C-03 | AC-06C-003 | 06c · CHECKS panel · "PASO 4 DE 7 · GRANTS"-class step rail | CR5 — Databricks lineaged transform stepper (exceeds register §1.4 extraction-workspaces row) · V2 proposal-review staged flow |
| RFP-S06c-004 | The decision bar shall offer `Approve & run` / `Amend` / `Reject` and enforce REJECT-SELF twice (AC-AG-003): the affordance (and `Cmd+Enter`) is hidden when the acting principal is the requester and the service refuses the call fail-closed with a denial receipt; the review stage presents plan diff + expected cost and the plan cannot run without the human decision | VOY-UIUX-F-06C-04 | AC-06C-004 | 06c · review stage · "REJECT-SELF" rail · cost preview | V2 proposal-review tripartite rail (REVIEW / PROPOSE / REJECT-SELF) — EXCEEDS · register §1.1 REJECT-SELF row (CR3 · CR5) |
| RFP-S06c-005 | Credential binding shall be human-only: the binding control is absent from the agent lane, secret fields render masked with values omitted in all states, and `scraper.webagent.secret_bound` records actor + site but no values | VOY-UIUX-F-06C-05 | AC-06C-005 | 06c · masked credential row · `solo humano` chip | §1 Octoparse login steps (site) — restricted · N-11 (values never rendered) |
| RFP-S06c-006 | The evidence stage shall show draft diff, matched templates, provenance lane, checks verdicts, decision actor and links to the run's step audit + receipts (screen 15), offering `Save as template → 06b` (publish queue) and `Editar workflow → 06d` — never a second workflow state; the run stage executes the approved plan through the shared run form (`06 §5`, O-35) with `cancel/retry` semantics — a failed step marks the run failed at that step with inline error, never a bare "failed" | VOY-UIUX-F-06C-06 | AC-06C-006, AC-06C-008 | 06c · evidence stage · "Save as template" / receipt chips · "Cancel / Retry" | register §1.1 receipts row — zero of 10 studied surfaces show a receipt ledger (CR2 · CR3 · CR7) · Palantir 08 §8 #20 aborted-txn semantics — CLONE |
| RFP-S06c-007 | Judge/plan failure, validation failure, edit conflict, and approval timeout shall render distinct recoverable states; the timeout returns the item to draft with an `expired` receipt and never auto-approves | VOY-UIUX-F-06C-07 | AC-06C-007 | 06c · failure state cards · `expired` receipt chip | register §1.1 fail-closed-default row (CR3 · CR5) · V2 proposal-review timeout semantics |

## §3 HITL gates

Interim rule for enum-extension types (adjudication §5, `spec-only · gap` until shipped): render
`action_execution` + a visible `tipo pendiente` chip — never silently mis-typed. REJECT-SELF is
enforced TWICE everywhere (affordance hidden from requester + service DENY with denial receipt);
the API-side guard is a **REQUIRED implementation item (T-05), never claimed "done"**.

| Gate | Human-only verb | REJECT-SELF site | Queue request_type |
|---|---|---|---|
| J4 plan-approval gate (acquisition-stage rail) | `Approve plan` (human decision; VERIFY/PROPOSE/REVIEW roles) | review stage rail: the requesting agent's approve affordance hidden + service DENY (AC-06C-004) | `action_execution` (live enum) |
| J4 run gate (plan cannot run without the human decision; invalid plan cannot run) | `Validate run` + `Run` (on VALID verdicts) | run affordance hidden + DENY before approval / on INVALID (AC-06C-004, AC-06C-008) | `action_execution` (live enum) |
| J4 login/credential gate (login-bearing sites) | `Bind credentials` (human-only, `09 §6`) + approve login-bearing workflows | credential controls absent from the agent lane entirely | `action_execution` (live enum) |
| J4 destructive-delete gate | typed-confirm destructive delete (`09 §7`) | agent delete affordance hidden + DENY with denial receipt | `action_execution` (live enum) |
| J4 unattended-export gate (O-31) | `Approve` unattended export target | agent requests only; execution routes through 21 | `data_export` (live enum) |
| J4 trigger-enable approval item (O-23 — plan's schedule section) | trigger-enable (approve enabling the trigger) | schedule toggle — the plan ships `disabled: true` flows only (§4 gap marker 1) | `schedule_registration` (`spec-only · gap` + interim chip) |

## §4 Dual-drive + honesty obligations

**Both lanes per action class (VOY-UIUX-D-01):**

| Action class | Human lane | Agent lane | Receipt / enforcement |
|---|---|---|---|
| Declare intent | composer + chips | `voyant.scraper.web-agent.*` skills | intent preserved verbatim (AC-06C-001) |
| Produce a plan | wizard stages (human sees each stage) | agent drafts plan + verification | plan is data before execution (AC-06C-001/002) |
| Approve | REJECT-SELF rail (human roles) | NEVER (AC-06C-004) | decision receipt in 15 |
| Execute | `Run` via shared run form (`06 §5`) | granted run tools only after approval | run receipt + step audit (AC-06C-008) |
| Save as template | `Save as template → 06b` | agent may draft publish items only | publish queue receipt (AC-06C-009) |
| Edit workflow | `Editar workflow → 06d` | agent drafts workflow JSON (06d persistence) | save receipt (AC-06C-010) |

**Mandatory gap markers on this screen (render verbatim; honesty law, RFP-00 law 7):**

1. **Scheduler gap (O-23 — canonical string, identical to 19's, on every plan-schedule surface):**
   `spec-only · gap: scheduler not implemented (storage-only)` + standard clause
   `target: Kestra via PKG-W1 adapter (not shipped) · flows created disabled: true · trigger-enable = approval item`.
   No affordance may imply a cron fires (T-03).
2. **Wizard data-collection form steps are `spec-only · gap`** (06c §7.1) — the required UI is
   specified in the annex; its implementation is a required work item.
3. **Planned `ws/scraper/web-agent` WS channel is unimplemented** (06c §4.1) — the capture surface
   renders REST-polled evidence + `stale` markers until the channel ships (REQUIRED wiring fix).
4. **Stored-but-not-executed steps:** `ScrapeWorkflow` executes navigate URL + selectors only;
   click/scroll/pagination plan rows carry "stored (not executed today)" labels.
5. **`ai.generate`/`ai.match` = deterministic keyword scoring · zero LLM** (N-13) — any
   plan-matching label must say so; the agent lane's `skill.execute` badges say `simulated` where true.
6. **52 templates unseeded:** the "run an existing template" option card shows `unavailable` +
   "you have no templates yet" on a fresh install (never fabricated rows).
7. **REJECT-SELF double enforcement is REQUIRED at implementation** (T-05) — never stated as done.

## §5 Non-functional rows specific to this screen

Rows bind annex ACs and platform NFRs (RFP-00 §4); no new `VOY-*` IDs are invented (RFP-00 §2).

| RFP ID | Non-functional obligation (shall) | Binding / evidence |
|---|---|---|
| RFP-S06c-008 | Every route shall be tenant-scoped (`X-Tenant-ID` bound to JWT); a JWT↔tenant mismatch renders the hard 403 denial card with reason + request id | AC-06C-010 · RFP-NF-008 · annex §7 tenant rule |
| RFP-S06c-009 | Policy-store outage renders the fail-closed banner and denies plan approval + run; the wizard keeps the user's input and never fabricates a plan | AC-06C-010 · RFP-NF-001 · annex §7 fail-closed rows |
| RFP-S06c-010 | Secrets/credentials shall never render in any state; plan rows mask `auth` and login-bearing sites carry the human-only binding gate | RFP-NF-003 · N-11 |
| RFP-S06c-011 | WS/capture drop shall mark the preview + agent steps `stale` + timestamp and disable mutating controls within `motion.duration.slow`; retry is a new attempt with a receipt | AC-06C-002 · annex §6 offline rows |
| RFP-S06c-012 | Empty states shall render editorial voice + real counts (empty composer helper · empty evidence stage) — never a bare grid or fabricated plan | annex §6 empty rows · register §1.1 no-honest-empty-states row |
| RFP-S06c-013 | Permission classes shall hold: plan/run per `write:jobs` + granted tools; credential binding `solo humano`; auditor read + export only | annex §8 matrix · RFP-NF-008 |
| RFP-S06c-014 | Every mutation shall write a forward-only receipt (before/after + policy trace + lineage + undo handle); undo is a new receipt, and there is no undo tool | AC-06C-006 · RFP-NF-002 (O-13, screen 15) |
| RFP-S06c-015 | Responsive parity 375–1440: the wizard stage rail collapses to a stepper without losing the REJECT-SELF rail or the plan diff | annex §6 responsive rows · RFP-NF-005 |

## §6 Out of scope / owned elsewhere (O-row deep links)

- **06d — validation run-gate semantics (O-36) + workflow persistence/Save (O-37)**: `Editar
  workflow → 06d`; the plan is not a workflow until 06d persists it.
- **06 — run form + execution + runs evidence surface (O-35 / re-homed 06e)**: `Run → 06`.
- **06b — template catalog + publish (O-38)**: `use an existing template → 06b` / `Save as template → 06b`.
- **19 — scheduler/cron (O-23)**: plan schedule section deep-links with the gap string only.
- **21 — governed outbound export (O-31)**: outputs config only; execution is 21's contract.
- **14 — decisions queue (O-11) / 15 — receipts + undo (O-13)**: approval items and receipts live there.
- **01 (O-05) / 24 (O-06/O-07)**: capture forensics and tool-trace deep links only.

## §7 Traceability completeness

Programmatic count (grep of `VOY-UIUX-F-*` requirement IDs in
`docs/design/screens/06c-scraper-web-agent.md`): **7 unique IDs** — `06C-01…07`. **All 7 covered**
by §2 rows (RFP-S06c-001 → 06C-01 · 002 → 06C-02 · 003 → 06C-03 · 004 → 06C-04 · 005 → 06C-05 ·
006 → 06C-06 · 007 → 06C-07; zero uncovered). Binding semantics verified against the annex register
text (2026-12-16 lead review — an earlier draft decomposed by wizard stage and stapled IDs in list
order; corrected to the annex's panel decomposition). All 10 annex ACs (`AC-06C-001…010`) are bound
in §2/§3/§4/§5 (AC-06C-009 schedule-gap rendering and AC-06C-010 fail-closed in §3/§5). Shared law
IDs `VOY-UIUX-D-01/D-02` are platform law (RFP-00 §2), covered by the §4 dual-drive matrix and the
master-level audit rows, not re-counted per screen. Flagged unmet need (report, not silent scope):
`VOY-UIUX-F-06C-02`'s live-capture evidence has no AC asserting stream freshness of the (planned)
`ws/scraper/web-agent` channel — bound to AC-06C-002/006 (capture evidence) with the REQUIRED wiring
fix named in §4 gap marker 3.
