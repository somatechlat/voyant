# RFP-S19 — Workflows & Scheduler

**Chapter ID:** RFP-S19 · 2026-12-16 · **Status:** `draft · pending user approval gate` (RFP-00 §7)
**Bound spec (normative annex):** `docs/design/screens/19-workflows-scheduler.md`
**Bound mockup (visual contract):** `docs/design/mockups/19-workflows-scheduler.html`
**Pillar:** RFP-SCOPE §1 · Pillar 5 — Ops · Workflows (19): runs matrix + Gantt + error taxonomy + repair (Databricks match), receipted schedule changes
**PKG/M milestone:** RFP-00 §5 · M5 — PKG-O (+ M4 firing via the PKG-W1 adapter target)
**Compliance:** ISO/IEC/IEEE 29148:2018 (shall-style · verifiable · traceable) · annex: ISO 9241-11/210 · ISO/IEC 25010:2023 · WCAG 2.2 AA
**Laws binding this chapter:** VOY-EXC-LAW-01 (features copied, CODE never) · VOY-UIUX-D-01 dual-drive · VOY-UIUX-D-02 zero model-brand strings · fail-closed · receipts-or-it-did-not-happen · honesty markers permanent (RFP-NF-012) · **T-03 (the scheduler is NOT implemented — storage-only)**

---

## §1 Scope binding

**Owns (adjudication `research/2026-12-16-overlap-adjudication.md`):**

- **O-23 — sole scheduler authority of record.** This screen OWNS scheduling semantics and the
  canonical honesty strings. `02` / `05` / `27` / `06e` show summaries only and must quote the
  canonical gap string and the standard clause **verbatim** (see §4 rows 2–3) — they may never imply
  firing on their own surfaces.
- **T-03 — the scheduler is NOT implemented (storage-only).** `ScrapeSchedule` + full CRUD are `live`,
  but **no scheduler parses cron or fires jobs** — real firing today is **API/CI**. No affordance
  anywhere may imply a cron fires; next-fire renders `—`; triggers are typed `cron`/`API`/`manual`
  sourced only from verified run records. These are law rows — see §2 row 004 and §4 rows 4a–4c.
- **Bound to 14's queue:** `Enable schedule` / `publish version` are **human-only approval items**
  (REJECT-SELF ×2) in `/approvals` + inbox — trigger-enable is an approval item, never a toggle
  (VOY-19-013).
- **Bound to 15's contract (O-13 slots):** undo of a materialize step is **re-materialize previous
  snapshot**, executed as a new receipt whose original is never edited or deleted. Every mutating
  action writes one receipt (draft · publish · pause · run · re-run · kill · approve · reject · SLA
  apply).

**Deep-links instead of owning:** extract scraping is **06E**; the validate gate is **06B**; dataset
materialization semantics are **05-2** (O-28); notifications land in the shared **10** inbox; compute
and cost are **20** (O-08); the receipts ledger is **15** (O-13); the run engine, SLA policy API and
cost-attribution API are **`[unverified] · pinned at implementation`** (annex §10).

**Live spine (annex §10, verified 2026-12-15):** `/v1/scraper/v2` workflows + steps CRUD `live`
storage · `/schedules` CRUD (`ScrapeSchedule`: cron_expr, timezone, enabled) `live` storage but firing
`spec-only · gap` · `/runs` `live` **bookkeeping only** — execution never creates `ScrapeRun` rows ·
`/v1/scraper` job/audit routes `live` · `/v1/scrape` start/cancel/status/metrics `live` (manual-run
semantics).

## §2 Functional requirements

| RFP ID | Obligation (shall) | VOY-* | AC-* | Mockup element | Competitive evidence |
|---|---|---|---|---|---|
| RFP-S19-001 | The DAG card shall render the selected workflow as ordered steps extract (06E) → validate (06B gate) → materialize dataset → notify inbox, each step carrying status and duration | VOY-19-001 | AC-19-001 | 19 · E · DAG card `workflow: daily-prices · cron 0 6 * * * · tz America/Guayaquil` (step rows) | register §3 must-match "Workflow runs matrix + Gantt + error taxonomy — Databricks Jobs" — match in 19 (CR3) |
| RFP-S19-002 | Retry state shall render `attempt x/2` with backoff (e.g. `backoff 60s`) per step and terminal failure after the final attempt with the failure reason | VOY-19-002 | AC-19-002 | 19 · E/F · `retry: 2` · `attempt` chips | CR3 — Databricks Jobs error taxonomy (register §3 match row) |
| RFP-S19-003 | SLA policies shall render threshold (e.g. 90 min default), breach state and a breach alert routed to the shared inbox | VOY-19-003 | AC-19-003 | 19 · E/F · `sla: 90 min` + inbox breach alert | CR3 receipted schedule changes (register §1.3) — every schedule change receipted, SLA breaches human-visible |
| RFP-S19-004 | Triggers shall be typed `cron` / `API` / `manual` and sourced ONLY from verified run records (verified runs fire via API/CI today — never via cron); **no affordance anywhere may imply a cron fires**; next-fire renders `—`; the standing gap note region renders whenever a schedule/firing surface is visible | VOY-19-004 | AC-19-004, AC-19-014 | 19 · D/G · `trigger: API · cron · manual` + gap note region G (`gap declarado · el scheduler es storage-only en el producto verificado · SLO de disparo queda spec-only`) | T-03 · register §2 honesty corrections ("19 mock: cron-triggered run shown — scheduler storage-only; no affordance may imply a firing cron") — do not repeat |
| RFP-S19-005 | The runs history table shall render run id, workflow, trigger, status (`SUCCESS`/`RETRY`/`FAILED`), duration, a Receipt action and a Re-run action, computed only from verified feeds | VOY-19-005 | AC-19-005 | 19 · F · runs table rows + `[Receipt]` · `[Re-run]` | CR3 — Databricks Jobs best-in-class runs UX (register §3 match); receipts are our delta (register §1.3) |
| RFP-S19-006 | The run inspector shall render a per-step timeline (timestamp · event · status), compute reference, cost attribution and receipt link | VOY-19-006 | AC-19-006 | 19 · D · run inspector (per-step timeline · compute ref · cost · receipt link) | CR3 — Gantt/timeline parity (register §3); cost renders `unavailable` without a verified feed (N-02) |
| RFP-S19-007 | Undo of a materialize step shall be **re-materialize previous snapshot**, executed as a new receipt whose original is never edited or deleted | VOY-19-007 | AC-19-007 | 19 · F/D · materialize-step undo handle (emits 15's contract) | register §1.1 "Receipts + forward-only undo" — undo = INVERSE RECEIPT (AC-15-003 family, 15's O-13 contract) |
| RFP-S19-008 | Both lanes shall produce the identical workflow/schedule artifact schema and receipt shape (VOY-UIUX-D-01 parity) | VOY-19-008 | AC-19-008 | 19 · dual-drive panels (agent draft vs human form) | register §1.1 dual-drive parity — no leading system drives workflows from both lanes at parity |
| RFP-S19-009 | REJECT-SELF shall be enforced twice on every draft decision, and an agent shall never cause unattended firing without a human approval it cannot itself give | VOY-19-009 | AC-19-009 | 19 · pending items (`schedule borrador · aprobación humana pendiente`) | register §1.4 "Unattended runs — approval-gated (agent may request, never self-schedule)" (CR4: Octoparse auto-starts, zero gates — our delta is the gate); register §1.1 REJECT-SELF |
| RFP-S19-010 | The screen shall enforce tenant binding (`X-Tenant-ID` ↔ JWT) and fail-closed states per §6 with no optimistic rows | VOY-19-010 | AC-19-010 | 19 · shell error states (hard 403 card · fail-closed banner) | register §1.1 fail-closed default (deny-overrides, nothing optimistic) |
| RFP-S19-011 | KPI tiles (workflows · running now · SLA breach · success 30d) shall be computed only from verified feeds; a failed feed renders `unavailable`, never fabricated numbers | VOY-19-011 | AC-19-011 | 19 · C · KPI strip | N-02 (`unknown ≠ 0`, `stale ≠ green`) · register §1.1 honest status semantics |
| RFP-S19-012 | No surface (UI, transcript, telemetry) shall carry a model-branding string; LLM-dependent labels read "LLM (configurable, System Settings)" | VOY-19-012 | AC-19-012 | 19 · any | VOY-UIUX-D-02 · RFP-NF-005 |
| RFP-S19-013 | Trigger-enable shall be a human approval item: flows are created `disabled: true` and enabling is `human-only` (REJECT-SELF ×2, `/approvals` + inbox); agents hold no scheduler credentials | VOY-19-013 | AC-19-013, AC-19-015 | 19 · `Enable schedule` / `publish version` items → 14 queue + inbox needs-you | register §1.3 "Receipted schedule changes" (VOY-19-*); register §1.4 CR4 unattended runs; Kestra adoption study (PKG-W1) — flows created `disabled: true`, trigger-enable = approval item via `PUT /api/v1/{tenant}/triggers/set-disabled` |

## §3 HITL gates

| G-row | Gate | Human-only verb | REJECT-SELF site | Queue type |
|---|---|---|---|---|
| VOY-19-013 (standing) | **Trigger-enable is an approval item** (the mandatory gate of this chapter): flows are created `disabled: true`; `Enable schedule` / `publish version` open a `human-only` item in `/approvals` + inbox with REJECT-SELF ×2; **agents hold no scheduler credentials** | `[Enable schedule]` / `[publish version]` | the drafting agent principal never sees `Approve` incl. keyboard shortcut + service DENY + denial receipt (AC-19-009) | `action_execution` (live enum) for schedule/flow decisions; unmatched classes render `action_execution` + visible `tipo pendiente` chip (T-06 interim) |
| AC-19-007 | Materialize-step undo is human-only: typed confirm, then **re-materialize previous snapshot** as a new receipt referencing its parent (15's inverse-receipt contract) | materialize undo handle | agent "manual inverse to fake an undo" is a forbidden move (service DENY + denial receipt) | `action_execution` |
| AC-19-013 | Every mutating action (draft · publish · pause · run · re-run · kill · approve · reject · SLA apply) is receipted; `kill` of a run is human-only | `[kill]` · `[Re-run]` | decider ≠ the requesting agent principal | `action_execution` |
| T-03 (standing, UI review gate) | **No affordance anywhere may imply a cron fires.** Every schedule/firing surface carries the canonical gap string; next-fire renders `—`; a rendered `cron` expression is a stored string, never a promise | n/a — enforcement is design review + service truth | n/a | n/a (honesty law, not a queue) |
| T-05 (standing) | The self-approval API guard is a REQUIRED fix — never claimed "enforced API-side"; multi-approver is NOT functional (`required_approvers_count = 1`) and shall never display as functional | all confirms above | as above | as above |

## §4 Dual-drive + honesty obligations

| # | Obligation | Agent lane | Human lane | Marker / citation |
|---|---|---|---|---|
| 1 | Both lanes shall produce the identical workflow/schedule artifact schema and receipt shape | drafts only — never fires, never self-schedules | authors · publishes · enables (via approval item) | VOY-UIUX-D-01 · AC-19-008 |
| 2 | **Canonical gap string (quote VERBATIM on every schedule/firing affordance here and in 02/05/27/06e):** `spec-only · gap: scheduler not implemented (storage-only)` | same string both lanes | same string both lanes | O-23 (this screen is the sole scheduler authority of record; others show summaries only) · T-03 |
| 3 | **Standard clause (quote VERBATIM after the canonical gap label on non-owner screens):** `target: Kestra via PKG-W1 adapter (not shipped) · flows created disabled: true · trigger-enable = approval item` | same | same | adoption decision `research/competitive/vendor/kestra-adoption-study.md` (PKG-W1) — adapter is `spec-only · gap` until shipped |
| 4a | **T-03 law:** no affordance anywhere may imply a cron fires | never renders a firing promise | never renders a firing promise | T-03 · register §2 honesty corrections |
| 4b | **T-03 law:** next-fire renders `—` today and only shows a real value after the adapter lands | `—` | `—` | T-03 · annex §10 gap register |
| 4c | **T-03 law:** trigger types are `cron`/`API`/`manual` sourced ONLY from verified run records — verified runs fire via API/CI today, never via cron | verified records only | verified records only | AC-19-004 · annex §1.2 |
| 5 | Runs are bookkeeping: `ScrapeRun` rows are records, not engine state | record view only | record view only | `spec-only · gap` wherever run execution is displayed (06e gap) |
| 6 | No SLA/cost aggregation endpoints verified | never fabricates a number | same | KPI tiles computed client-side `[inferred]` (tile math pinned at implementation); inspector `cost` renders `unavailable` without a verified cost feed (N-02) |
| 7 | Cron validation | shape-only validation with honest error copy | same | no cron parser exists to validate against (06e §5) — parser pinned at implementation |
| 8 | Notify-step recipient picker | never fabricates a directory | same | no user-directory API verified (Keycloak-side, `13 §10`): the role picker renders roles from the role registry (`17`) |
| 9 | Scheduler credentials | **agents get none** (no Kestra credentials, no cron writes) | human-only enable/publish | O-23 · VOY-19-013 |

## §5 Non-functional rows (IDs continue the chapter sequence)

| RFP ID | Non-functional obligation (shall) | Binding / evidence |
|---|---|---|
| RFP-S19-014 | A JWT↔`X-Tenant-ID` mismatch shall render the hard 403 card (reason + request id); cross-tenant workflows, schedules and runs shall be unreachable (403) | AC-19-010 · RFP-NF-008 |
| RFP-S19-015 | A policy-store outage shall render the fail-closed banner and disable decision actions with an explicit reason; no optimistic rows | AC-19-010 · N-01 · RFP-NF-001 |
| RFP-S19-016 | Every mutating action shall write exactly one receipt (actor, lane, before/after) into 15's ledger; undo is a new receipt | AC-19-013 · N-05/N-06 · O-13 |
| RFP-S19-017 | Every console action shall have a CLI verb and an agent (MCP) verb — except trigger-enable/publish, which stay human-only (D-01 §5) | RFP-NF-009 · VOY-UIUX-D-01 |
| RFP-S19-018 | The screen shall meet WCAG 2.2 AA: DAG step status is icon + label + text, gap note region is `role="note"` in the reading order, live regions announce run/receipt outcomes | RFP-NF-006 · annex §13 |

## §6 Out of scope / owned elsewhere (O-row deep links)

| Capability | Owner (deep link) | This chapter shows |
|---|---|---|
| Extract/scrape execution | 06E | step-1 detail + deep link |
| Validate gate | 06B | a DAG step, gate logic quoted |
| Dataset materialization / snapshot semantics | 05-2 (O-28) | materialize step + undo contract reference |
| Approve / Reject decision verbs + the single queue | 14 (O-11 · O-12) | approval items (trigger-enable, schedule edits) deep-linked |
| Receipts ledger (the book itself) | 15 (O-13) | this screen writes receipts, never renders a second ledger |
| Compute targets · cost attribution | 20 (O-08) | inspector `compute reference` + `cost` deep links |
| Notification delivery | 10 | `notify inbox` step |
| Kestra adapter (firing engine) | PKG-W1 (not shipped) | target model only — see §4 row 3 |

## §7 Traceability completeness

Programmatic count of the annex's screen-requirement IDs —
`grep -oE 'VOY-19-[0-9]+' docs/design/screens/19-workflows-scheduler.md | sort -u | wc -l` → **13**.
**All 13 covered (VOY-19-001 … VOY-19-013; zero uncovered)** — rows RFP-S19-001…013 map 1:1 in
order. The annex's remaining `VOY-*` tokens are cross-references (`VOY-UIUX-D-01`/`D-02` laws ·
`VOY-DESIGN-10` parent doc), not screen requirement IDs.
AC bindings: the annex AC table binds AC-19-001…015 and every one is carried (001–012 → rows 001–012
1:1 · 013/015 → row 013 · 014 → row 004). Flags for the REPORT (never chapter rows): the scheduler is
storage-only (`spec-only · gap: scheduler not implemented (storage-only)`); run execution, SLA policy
API, cost-attribution API and a cron parser are `[unverified] · pinned at implementation`; runs are
bookkeeping rows only; invite/recipient directory is Keycloak-side unverified.
