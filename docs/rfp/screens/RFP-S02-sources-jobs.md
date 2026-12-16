# RFP-S02 — Sources & Job Center (Datasets · Ingestion · Connector Studio)

**Chapter ID:** RFP-S02 · **Bound spec (normative annex):** `docs/design/screens/02-sources-jobs.md`
**Bound mockup:** `docs/design/mockups/02-sources-jobs.html` (visual contract, Spanish UI)
**Pillar:** Pillar 3 — Data ops (RFP-SCOPE §1: ingestion truth, lineage, freshness honesty).
**PKG/M milestone:** PKG-D · **M2** per RFP-00 §5 (data-ops surfaces over the live endpoints of §9).
**Status:** `draft · pending user approval gate` — NO CODE before user approval (RFP-00 §1 law 8).
**Compliance:** ISO/IEC/IEEE 29148:2018 (shall-style, verifiable, traceable) · RFP-00 §2 conventions.

---

## §1 Scope binding (single-owner per adjudication)

This chapter owns, per `docs/design/research/2026-12-16-overlap-adjudication.md`:

- **O-34 — connector-secret bind = this screen.** The human types the secret
  (`Bind credentials & register`, hard rule `09 §6`); app service-principals/OIDC/rotation = **28**,
  credential policy = **09 §6**, and every other screen has **NO credential surface** (no second
  rotation owner).
- **O-29 — drift/remediation card = ONE shared component** (agent root-cause → plan → human approve
  → receipt): this screen renders the **connector-schema drift instance**; `05` renders the
  run/data-drift instance. Never a second remediation engine or receipt type.
- **Drift policy + receipted fix = sole owner here:** the schema-change/drift policy
  (`block | warn | auto-apply`) and the receipted fix flow (VOY-02-902/903/904/905) are specified
  here; other screens cite this owner, never restate it.
- **Transactional ingestion truth:** failed syncs render "aborted — no rows written"; Dataset
  History, lineage edges and health-check arming come only from verified §9 endpoints
  (no synthesized runs).
- **O-41 deep link:** `Index Document` defers to `03` (live `apps/search`); the managed
  vector-index/RAG plane is `spec-only · gap` owned by `27` (one truth statement).

What this screen does NOT own (deep links, §6): scheduler semantics + unattended firing (`19`, O-23
gap authority) · run replay (05-2, O-28) · lineage read model (09, O-30) · health-check verdicts (22,
O-24) · search/index (03, O-41) · app credentials (28) · credential policy (`09 §6`) · receipts ledger
+ undo authority (15, O-13/O-15/G-15) · the run/data-drift instance of the shared card (05).

## §2 Functional requirements

| RFP ID | Obligation (shall) | VOY-* | AC-* | Mockup element | Competitive evidence |
|---|---|---|---|---|---|
| RFP-S02-001 | All source/jobs buttons shall map 1:1 to verified endpoints in the annex §9 registry, and `Create New Source`/`Create New Job` shall behave as the shipped `view-sources.ts`/`view-jobs.ts` | VOY-UIUX-F-02-01 | AC-02-001 | `02 · Datasets · capability flags · freshness` + `02 · Job Center · transactional ingestion` | `benchmark §2.2` "Ingestion connectors, job runs" → `partial` "verified feeds only" (annex §10); `VOY-DESIGN-08` §3 Data Connection (100-connector catalog, capability badges) |
| RFP-S02-002 | A failed sync shall render "aborted — no rows written" and never a partial-row success (transactional ingestion) | VOY-UIUX-F-02-02 | AC-02-002 | `02 · Job Center · aborted run row` | `VOY-DESIGN-08` §3 Sync Runs aborted-txn semantics — `08 §8` must-clone **#20** transactional syncs (annex §10 `CLONE`) |
| RFP-S02-003 | Dataset History shall list runs from `GET /jobs/{job_id}` + `/versioning` snapshots with per-run logs and receipt ids | VOY-UIUX-F-02-03 | AC-02-003 | `02 · Datasets · History tab` | `08 §8` must-clone **#5** dataset object page (annex §10 `CLONE`); history rows carry receipts + policy traces (J2 spine) |
| RFP-S02-004 | Successful ingestion shall create lineage edges visible on `GET /lineage/{urn}/graph` within one refresh cycle and arm at least one `POST /alerting/rules` health check | VOY-UIUX-F-02-04 | AC-02-004 | `02 · Datasets · Lineage + Health tabs` | `VOY-DESIGN-08` §3 Data Health (30+ checks) — `08 §8` must-clone **#8** health checks (annex §10 `SIMPLIFY`: checks arm automatically on sync success) |
| RFP-S02-005 | The agent may draft a connector but `Bind credentials & register` shall be human-only: agent-context API calls are denied server-side and the UI shows no affordance | VOY-UIUX-F-02-05 | AC-02-005 | `02 · Connector Studio · agent-drafted → human approval` · bind step | annex §10 `CLONE+AGENTIC` ("human-only credential binding is the inversion Palantir cannot express"); register §4 exceed matrix "Agent drafts → human approves"; `AC-AG-003` parity |
| RFP-S02-006 | Secret values shall never appear in agent context, audit payloads or telemetry (`voyant.conn.secret_bind` carries only ids/actors) | VOY-UIUX-F-02-06 | AC-02-006 | `02 · Connector Studio · secrets form (role-gated)` | contract §8 secret law; `VOY-DESIGN-09` §8 audit content limits |
| RFP-S02-007 | Connector review shall show diff preview + blast radius + lineage impact + policy trace before any approve | VOY-UIUX-F-02-07 | AC-02-007 | `02 · Connector Studio · review panel` | `VOY-DESIGN-08` §3 PR impact analysis parity (annex §10, `08 §3`); `08 §8` must-clone **#3** action types spine (execution → side effects → undo + action log) |
| RFP-S02-008 | `DELETE <source_id>` typed confirmation shall match exactly; the cancel path shall leave state unchanged | VOY-UIUX-F-02-08 | AC-02-008 | `02 · Datasets · ⋯ → Delete source` typed confirm | `08 §8` must-clone **#12** typed tool picker + confirm-before-write class (annex §10); register §3 must-match confirm-before-write rows |
| RFP-S02-009 | Denied (403/401) shall render reason + request id, and the secrets form shall never render to unauthorized roles | VOY-UIUX-F-02-09 | AC-02-009 | `02 · denied card + hidden secrets form` | `09 §1` denial-card law; honesty register §1.1 (hidden affordance class) |
| RFP-S02-010 | A policy-store outage shall disable `Create`/`Run sync`/`Register` and show the fail-closed banner (no optimistic state) | VOY-UIUX-F-02-10 | AC-02-010 | `02 · fail-closed banner (ONE shell component, O-44)` | fail-closed law (RFP-00 §1 law 5); honest-status semantics (register §1.1 — vendors render optimistic defaults, `CR3`/`CR5`) |
| RFP-S02-011 | Compare/Time Travel tabs shall be explicitly marked `spec-only` in the UI build — a "Coming soon" treatment is not acceptable; they ship complete or not at all | VOY-UIUX-F-02-11 | AC-02-011 | `02 · Datasets · Compare / Time Travel tabs` | `08 §8` must-clone **#5** (Compare PK-row diffs, Time Travel [Beta]) — annex §10 `SPEC-ONLY` row ("never claim parity before the UI exists") |
| RFP-S02-012 | The schema-change policy shall not be settable to `ignore` by an agent call (API-enforced), and the UI shall offer only `warn`/`block` | VOY-UIUX-F-02-12 | AC-02-012 | `02 · schema-change policy toggle (warn / block)` | annex §10 `CLONE` row "Schema-change policy (warn/block)" (`VOY-DESIGN-08` §3; contract §8) |
| RFP-S02-013 | Every governed action in the annex §13 telemetry list shall appear in `GET /admin/audit` within 1 request with actor + tenant | VOY-UIUX-F-02-13 | AC-02-013 | `02 · all governed actions` | `08 §8` must-clone **#18** Audit Explorer self-logging; RFP-NF-002 receipts law |
| RFP-S02-014 | A keyboard-only walkthrough shall cover create source → create job → dataset history → lineage → (spec) draft connector → approve → bind → register | VOY-UIUX-F-02-14 | AC-02-014 | `02 · full walkthrough path` | RFP-NF-006 · WCAG 2.1.1 (annex §12); `08 §8` must-clone **#12** typed confirm path (bind step typed secret + register) |
| RFP-S02-015 | The managed connector catalog shall list CDC connectors with source class (PostgreSQL/MySQL-class) → target class (Delta-class), sync mode and watermark status, every row carrying the `spec-only · gap` marker while the engine is unshipped | VOY-02-901 | AC-02-901 | `02 · Catálogo de conectores gestionados · CDC · spec-only · gap` | `benchmark §2.1a` "Lakeflow Connect · Designer · ZeroOps" → `partial` "CDC + drift remediation absent" (annex wave-2 note); `CR3 cr3_14_cdc_verify` (Databricks CDC verify panel — parity target) |
| RFP-S02-016 | Schema evolution shall render as a toggle (`block` \| `warn` \| `auto-apply`) per catalog connector; `auto-apply` is human-only and an agent call attempting it is denied `fail-closed` with a denial receipt (REJECT-SELF) | VOY-02-902 | AC-02-902 | `02 · Catálogo · schema-evolution toggle` | register §1.1 REJECT-SELF ("no vendor hides the affordance or denies self-approval anywhere"); `benchmark §2.1a` drift-remediation row |
| RFP-S02-017 | Freshness rendering shall use the freshness-contract vocabulary `target lag` / `current lag` / `last refresh` with honest states `al día` / `rezago` / `unavailable` (+ last-success timestamp) — never a fabricated watermark or lag | VOY-02-903 + VOY-02-907 | AC-02-903, AC-02-907 | `02 · Datasets · capability flags · freshness` + `02 · Catálogo · watermark status` | `CR3 cr3_16_pal_sync_schedule` (batch-sync schedule feeds health-checked datasets); honest-status semantics (register §1.1); the same vocabulary serves `05`/`10` (Snowflake adoption) |
| RFP-S02-018 | Feeds shall render a **drift alert** row type on schema drift as the connector-schema drift instance of the ONE shared drift/remediation card (O-29): the agent proposes the fix with root cause, a human approves or rejects (REJECT-SELF), and rejection keeps the alert open with a rejection receipt | VOY-02-904 | AC-02-904 | `02 · Drift alert` row + remediation card | `benchmark §2.1a` "Lakeflow Connect" drift-remediation/root-cause row → `partial`; `CR3 cr3_15_pal_healthchecks` (Foundry health-check class); register §1.1 REJECT-SELF |
| RFP-S02-019 | Every catalog change and drift-fix decision shall write exactly one receipt (actor, lane, before/after, undo handle); undo is a new receipt; an unreachable connector engine disables catalog + fixes `fail-closed` (no fake sync status) | VOY-02-905 | AC-02-905 | `02 · receipts strip E rows` + `02 · fail-closed catalog state` | RFP-NF-002 receipts law (15's inverse-receipt contract, G-15); fail-closed law (RFP-00 §1 law 5) |
| RFP-S02-020 | A **pipe-health** panel (`spec-only · gap` until a pipe engine exists) shall render per connector/pipe: copy history, success rates, missed-file reload and stage→pipe→table lineage; unverified feeds render `unavailable`, never fabricated rates | VOY-02-906 | AC-02-906 | `02 · pipe-health panel (spec-only · gap)` | `benchmark §2.1a` Snowflake pipe-health class (annex wave-2 note); honest-status semantics (register §1.1) |

Pairing basis (§7 discloses): the annex declares `requirements VOY-UIUX-F-02-01…-14` paired with
`AC-02-001…-14` (line 6) — rows follow that parallel scheme (the annex body never instantiates an
F-02 slot elsewhere, so nothing contradicts it) — plus the wave-2 register `VOY-02-901…-907` ↔
`AC-02-901…-907` verbatim. VOY-02-903 and VOY-02-907 are truly one obligation (the shared
freshness-contract vocabulary; AC-02-907 itself cites VOY-02-903) and are condensed into one row per
RFP-00 §2, both IDs in the cell.

## §3 HITL gates (release gates — solo humano)

| Gate (G-row) | Human-only verb | REJECT-SELF site (hidden affordance + service DENY + denial receipt) | Queue `request_type` (14) | Typed-confirm phrase | Binding |
|---|---|---|---|---|---|
| Credential bind & register (O-34, G-05-class) | `Bind credentials & register` — the human TYPES the secret; no paste-from-agent, no agent-held secret (`09 §6` hard rule) | agent may draft the connector but never bind: agent-context calls DENY server-side, no affordance, denial receipt (AC-02-005) | `connector_credential` (adjudication §5 extension — "02 credential bind"; `spec-only · gap` until the enum ships → interim `action_execution` + visible `tipo pendiente` chip) | typed secret + `REGISTER <source-id>` exact match | VOY-UIUX-F-02-05/-06 · AC-02-005/006 |
| Connector review approve | `Approve` / `Reject` on the drafted connector after diff preview + blast radius + lineage impact + policy trace | drafting agent's Approve hidden + service DENY + denial receipt (REJECT-SELF); requester≠approver compare is a REQUIRED item (T-05) — never claimed "enforced" | `connector_credential` (same item class as the bind; interim `tipo pendiente` chip) | `—` (decision verb; reason required on reject) | VOY-UIUX-F-02-07 · AC-02-007 |
| Drift-fix approve (O-29 shared card) | `Approve fix` / `Reject` on the agent-proposed remediation (root cause + plan) | the proposing agent's Approve is hidden and DENYed (AC-02-904); rejection keeps the alert open + rejection receipt — never a silent auto-fix | `action_execution` (live enum; drift-fix = governed action) | `—` (decision verb) | VOY-02-904 · AC-02-904 |
| Schema-evolution `auto-apply` | `auto-apply` press on the catalog toggle — human-only | agent attempts DENY `fail-closed` with denial receipt (AC-02-902); policy edits (`warn`/`block`) route as `policy_change` items | `action_execution` (catalog change; policy edit = `policy_change`, live enum) | `—` (explicit press on the toggle) | VOY-02-902 · AC-02-902 |
| Typed source delete | `DELETE <source_id>` exact typed match; cancel leaves state unchanged | agents never delete sources for themselves (AC-AG-003 class) | `action_execution` (live enum) | `DELETE <source_id>` | VOY-UIUX-F-02-08 · AC-02-008 |
| Schedule registration (O-23) | any control implying unattended firing shall live in `19`; this screen renders **summaries + deep link only** and the agent registers nothing that fires unattended | no affordance here may imply a cron fires; `ScrapeSchedule` has exactly one writer (`19`) | `schedule_registration` (adjudication §5 extension — "19/06c/06e unattended firing"; interim `action_execution` + `tipo pendiente` chip) | `—` | annex §10 benchmark note (O-23) · AC-02-001 |
| Undo handle (G-15) | `Undo` on catalog/drift receipts — human decision per 15's matrix | agents never revert; undo = new inverse receipt (VOY-02-905), never a silent revert | `—` (inverse receipt via 15) | `—` | VOY-02-905 · AC-02-905 |

Cross-cutting gates that touch this screen: **G-04** — `required_approvers_count` = 1 is enforced;
no "awaiting co-approval" chip anywhere. **G-15** — every undo = new inverse receipt (15).
**T-05** — no surface may claim the requester≠approver guard as "enforced" beyond verified code.
**T-06** — unmatched decision classes render `action_execution` + a visible `tipo pendiente` honesty
chip until the adjudication §5 enum extension ships (`connector_credential`, `schedule_registration`
among the new types), never a silently wrong type.

## §4 Dual-drive + honesty obligations

**Both lanes (VOY-UIUX-D-01):** the agent lane drafts connectors, jobs and drift fixes and proposes
schedules as `14` items; the human lane authors the same artifacts through Datasets, Job Center and
Connector Studio and holds the ONLY credential-bind verb. One receipt shape both lanes (actor, lane,
before/after, policy verdicts, undo handle) in ledger 15. REJECT-SELF enforced twice on every
release gate; unpermitted tools invisible; DENY terminal per call. **VOY-UIUX-D-02:** zero
model-brand strings anywhere in connector or job surfaces.

**Gap markers that MUST render on this screen:**

- **G5 — no credential vault / bind endpoint.** The bind flow renders `spec-only · gap` end-to-end
  until a vault exists; no secret is ever held client-side beyond the typed field.
- **G6 — no connector-draft entity.** Agent-drafted connectors render as drafts with
  `spec-only · gap` persistence until a draft entity ships.
- **G7 — no `PUT` alongside `POST /admin/sources`.** Source editability is honest about the missing
  verb; no edit affordance implies an endpoint that does not exist.
- **Managed connector engine (`VOY-02-901…-907` wave-2):** catalog, CDC engine, schema evolution,
  drift detection and pipe health are `spec-only · gap` — every row marked while unshipped (AC-02-901/
  906), an unreachable engine denies catalog changes and drift fixes and nothing renders as synced
  (AC-02-905).
- **O-23 scheduler gap string displayed verbatim** on every schedule surface: `spec-only · gap:
  scheduler not implemented (storage-only)`, next-fire `—` — no affordance may imply a cron fires and
  there is no second writer on `ScrapeSchedule`.
- **Compare / Time Travel = explicit `spec-only`** in the build (AC-02-011) — never "Coming soon".
- **Transactional truth:** "aborted — no rows written" (AC-02-002); history rows trace to verified
  §9 endpoints (no synthesized runs); freshness states honest `al día` / `rezago` / `unavailable`
  (AC-02-903/907).

## §5 Screen-specific non-functional rows

| RFP ID | Non-functional row | VOY-* / anchor | Evidence / binding |
|---|---|---|---|
| RFP-S02-N01 | Tenant binding on every dataset/job/connector read+write (`X-Tenant-ID` ↔ JWT; mismatch → 403 `tenant-binding` card, never an empty list) | VOY-UIUX-F-02-09 · AC-02-009 | RFP-NF-008 · `09 §1` |
| RFP-S02-N02 | Fail-closed on policy-store outage: Create/Run sync/Register disabled, banner rendered, zero optimistic state | VOY-UIUX-F-02-10 · AC-02-010 | RFP-NF-001 · `apps/core/lib/duckdb_governance.py` |
| RFP-S02-N03 | Secret hygiene: values never in agent context, audit payloads or telemetry; telemetry carries ids/actors only | VOY-UIUX-F-02-06 · AC-02-006 | contract §8 · RFP-NF-003 |
| RFP-S02-N04 | Keyboard-only walkthrough of the full path; drag is never the only path; focus ring ≥ 2 px at 3:1 | VOY-UIUX-F-02-14 · AC-02-014 | RFP-NF-006 · WCAG 2.1.1/1.4.11 |
| RFP-S02-N05 | Every governed action audited within 1 request (actor + tenant) | VOY-UIUX-F-02-13 · AC-02-013 | RFP-NF-002 · `08 §8` #18 |
| RFP-S02-N06 | Freshness-contract honesty: `target lag` / `current lag` / `last refresh` + `al día` / `rezago` / `unavailable`, never fabricated values | VOY-02-903 + VOY-02-907 · AC-02-903/907 | honest-status semantics (register §1.1) |
| RFP-S02-N07 | Transactional ingestion truth: aborted runs write zero rows and say so; no partial-row success rendering anywhere | VOY-UIUX-F-02-02 · AC-02-002 | RFP-NF-002 · `08 §8` #20 |
| RFP-S02-N08 | Every console action has a CLI verb and an agent (MCP) verb — with credential bind human-only in all lanes | VOY-UIUX-D-01 · AC-02-005 | RFP-NF-009 parity law (Pillar 9) |

## §6 Out of scope / owned elsewhere (deep links, never a second state machine)

| Capability | Owner | This chapter shows |
|---|---|---|
| Scheduler semantics + unattended firing (O-23) | **19** (sole `ScrapeSchedule` writer) | schedule summaries + deep link + the canonical gap string, next-fire `—` |
| Run replay / build details (O-28) | **05-2** | per-run log deep links from Dataset History |
| The run/data-drift instance of the shared remediation card (O-29) | **05** | the connector-schema drift instance only — ONE card component, ONE receipt type |
| Lineage read model incl. column-level (O-30) | **09** | `GET /lineage/{urn}/graph` writes here; graph rendering truth lives in 09 |
| Health-check verdict vocabulary `PASS/FAIL/STALE/DROP` (O-24) | **22** | `/alerting/rules` arming here; verdicts rendered via 22's vocabulary |
| Search / `Index Document` (O-41) | **03** (live `apps/search`) · **27** (vector plane `spec-only · gap`) | one deferral line; no second index truth |
| App service-principals / OIDC / rotation | **28** | none |
| Credential policy (`09 §6`) | **09** | the typed bind here obeys 09's hard rule |
| Receipts ledger + undo authority (O-13/O-15, G-15) | **15** | one receipt per catalog/drift decision, undo = inverse receipt contract |
| Dataset Compare / Time Travel semantics | **10** `/versioning` (live) | tabs marked `spec-only` until the UI ships complete |

## §7 Traceability completeness

Programmatic count of the annex `docs/design/screens/02-sources-jobs.md`: **21 requirement VOY-\\*
IDs** = 14 declared base slots (`ID scheme: requirements VOY-UIUX-F-02-01…-14`, line 6) + 7 wave-2
register rows (`VOY-02-901…-907`, annex wave-2 table) and **21 AC IDs** = `AC-02-001…-14` +
`AC-02-901…-907`. The annex also cites doc refs VOY-DESIGN-08/09/10 (evidence column) and shared
VOY-UIUX-D-01/D-02 (bound in §4) — not register requirements, not counted.

**All 21 VOY-\\* IDs of the annex are covered (20 functional rows + 7 gate rows; zero uncovered).**
All 21 AC IDs are covered: `AC-02-001…-014` each by exactly one row (RFP-S02-001…014, one testable
shall per row) and the 7 wave-2 ACs by rows RFP-S02-015…020 with `AC-02-903`/`AC-02-907` condensed
into the single freshness-vocabulary row (truly one obligation — AC-02-907 cites VOY-02-903 as its
basis).

**Doc-truth flag — RESOLVED 2026-12-16 (lead ruling):** the annex ID-scheme line originally declared
wave 2 as `VOY-02-901…-905` (and `AC-02-901…-905`), while the annex's own wave-2 register carries
seven requirement/AC pairs (`VOY-02-901…907` · `AC-02-901…907` — the last two being the pipe-health
panel + the freshness-vocabulary restatement). The scheme line now reads `-901…-907` (correction
recorded inline in the annex); this chapter counts what the register instantiates (7). No VOY-\\* ID
was invented: the base rows follow the declared parallel scheme F-02-01…-14 ↔ AC-02-001…-014
(body-silent, uncontradicted) and the wave-2 rows quote the register pairs verbatim.
