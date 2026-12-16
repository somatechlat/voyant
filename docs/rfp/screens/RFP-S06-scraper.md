# RFP-S06 — Web Data Console (Scraper: Hub · Templates · Builder · Jobs · Runs · Schedules · Results)

- **Chapter ID:** RFP-S06 (`docs/rfp/screens/RFP-S06-scraper.md`)
- **Bound spec (normative annex):** `docs/design/screens/06-scraper.md` — including the re-homed
  `VOY-UIUX-F-06A-01…06` / `AC-06A-*` registers (SCREEN-PRUNE P-01) and `VOY-UIUX-F-06E-01…08` /
  `AC-06E-*` registers (P-02); the annex carries the full text, this chapter carries the
  verifiable shall-rows (RFP-00 §2).
- **Bound mockup (visual contract):** `docs/design/mockups/06a-scraper-hub.html` (Hub tab — merged
  annex visual) + `docs/design/mockups/06e-scraper-cloud.html` (Runs/Schedules/stealth — merged
  annex visual) + the `06` §2 annotated mock (console chrome: tab strip, builder canvas, footer).
- **Pillar:** RFP-SCOPE-APPROVED §1 — **Pillar 4 (Web Data suite)**.
- **PKG/M milestone:** **M4 · PKG-W/W1** (web data + Kestra adapter) — gate: task console + REAL
  scheduled firing (RFP-00 §5).
- **Status:** `draft · pending user approval gate` (RFP-00 §7) · ISO/IEC/IEEE 29148:2018 ·
  honesty markers inherited from the annex are binding (RFP-00 law 7).

---

## §1 Scope binding

**Owns (single owner, per `2026-12-16-overlap-adjudication.md` §2):**

- **O-35 — THE one shared run form of the suite** (`06 §5`): template select, target URLs,
  `TemplateParam` overrides, `run_mode`. 06b/06c/06d embed this exact component; no second run form
  exists anywhere in the suite.
- The **Hub intake tab** (merged `06a`, P-01): intent bar, quick-starts, honest three-pillar status,
  KPI strip, needs-you INBOX, receipt-derived checklist.
- The **Runs tab** (merged `06e`, P-02): run monitor + run inspector + evidence surface
  (RUNNING/OK/FAILED/CANCELLED/QUEUED, per-step inline errors, live audit, cancel/retry receipts).
- The **STEALTH POSTURE** admin surface (human-only) and the Jobs/Results tabs of the shipped
  console (`view-scraper*.ts`).
- Console requirements `VOY-UIUX-F-06-01…06` (annex §11 rows).

**Deep-links instead of owning (never a second state machine):**

| Seam | Owner | This screen shows |
|---|---|---|
| Scheduler / cron + `ScrapeSchedule` (**O-23**) | **19** — sole scheduler authority | Schedules tab = thin summary + deep link to 19, carrying the canonical gap string (§4); next-fire `—`; trigger-enable = approval item (J4) |
| Governed outbound export (**O-31**) | **21** (masking + expiry + usage audit) | `Export evidence` routes through 21's export contract + the Runs evidence surface (re-homed 06e evidence role); `/v1/scraper/v2/exports` records are CRUD-only |
| Validation run-gate semantics (**O-36**) | **06d** | Cited, not restated: every template passes `GET /scraper/templates/validate`; invalid cannot run |
| Workflow persistence / Save (**O-37**) | **06d** | Builder tab renders workflows read-only + `Editar workflow → 06d` (one Save semantics) |
| Template catalog + publish (**O-38**) | **06b** | `Use template → 06b` is the suite's one catalog entry |
| Credential binding (O-34 type split) | **02** bind / **09 §6** policy | Human-only (`solo humano`); this screen never renders secret values |
| Decisions queue (**O-11**) / receipts (**O-13**) | **14** / **15** | `pending-approval` chips + receipt deep links only |

Suite seams in one line: **O-23** (scheduler → 19) · **O-31** (export → 21) · **O-35** (run form →
here, `06 §5`) · **O-36** (validation gate → 06d) · **O-37** (Save → 06d) · **O-38** (catalog → 06b).

## §2 Functional requirements

| RFP ID | Obligation (shall) | VOY-* | AC-* | Mockup element | Competitive evidence |
|---|---|---|---|---|---|
| RFP-S06-001 | The Templates tab shall search, browse and preview the tenant template catalog and shall refuse to launch any template whose `GET /scraper/templates/validate` verdict is INVALID — fail-closed at the run gate — while catalog/publish semantics deep-link `Use template → 06b` (O-38) | VOY-UIUX-F-06-01 | AC-06-002 | 06 · §2 mock · tab strip "Templates · Builder · Jobs · Results" | Palantir benchmark §3 Data Connection catalog — SIMPLIFY · benchmark §1 Octoparse template gallery — CLONE |
| RFP-S06-002 | Every job row shall link its step audit (`/scraper/jobs/{job_id}/audit`) with per-step inline errors and transactional run semantics — a failed step marks the job failed at that step, never a bare "failed" — and `Cancel job` shall flip the row to cancelled within one refresh with an audit record | VOY-UIUX-F-06-02 | AC-06-001, AC-06-004 | 06e (annex visual) · cloud jobs + run inspector · "Step audit (live)" | Palantir 08 §8 #20 aborted-txn semantics — CLONE · CR4 cr4_05 single task console (run + status + next-run in one list) |
| RFP-S06-003 | The Builder tab shall render typed workflow steps as data (JSON) with pick-overlay selectors and shall round-trip exported workflow JSON through `Import JSON` for shipped step fields, deep-linking `Editar workflow → 06d` for all authoring/persistence (O-37) | VOY-UIUX-F-06-03 | AC-06-003, AC-06-009 | 06 · §2 mock · regions E1/E2/G step palette + browser canvas | Palantir benchmark §3 typed transform boards — CLONE+AGENTIC · benchmark §1 Octoparse visual builder — CLONE |
| RFP-S06-004 | The Results tab shall link each result set to its run's step audit, receipts and lineage (screen 15) instead of a full data-object page, and `Download results` shall serve `/scrape/result/{job_id}` + `/scraper/jobs/{job_id}/results` | VOY-UIUX-F-06-04 | AC-06-001 | 06 · §2 mock · Results tab · "Download results" | Palantir benchmark §3 Dataset Preview sample — SIMPLIFY |
| RFP-S06-005 | Schedule, export-target and agent-skill surfaces shall be `spec-only · gap` UI over the live `/scraper/v2/{schedules,exports,agent-skills}` CRUD, and every unattended agent-drafted run/schedule shall remain `pending-approval` until a human decision lands (J4) | VOY-UIUX-F-06-05 | AC-06-008 | 06 · §2 mock · "Schedule" / "Export target" / "Agent skill" controls | CR4 — Octoparse Cloud Agent auto-starts with ZERO gates (register §1.4) · register §4.2 #1 firing-scheduler semantics → 19/06e |
| RFP-S06-006 | Proxies and fingerprints administration shall be human-only (`solo humano`), with auth values masked and omitted in every state and never visible to agent principals | VOY-UIUX-F-06-06 | AC-06-007, AC-06E-006 | 06e (annex visual) · stealth posture · "Stealth posture · admin-managed" | CR4 — Octoparse markets stealth (register §1.4 credentials/stealth row) |
| RFP-S06-007 | The Hub intent bar shall accept an intent (pasted URL or free-text description) and route it to template search (06b) or Web Agent intake (06c) with the intent preserved verbatim | VOY-UIUX-F-06A-01 | AC-06A-008 | 06a (annex visual) · hero · "Quiero precios de 3 tiendas ecuatorianas, ¿por dónde empiezo?" | CR4 cr4_01 — Octoparse unifies intake + cloud runs + schedules in ONE task console (P-01 merge basis) |
| RFP-S06-008 | The Hub shall offer use-case quick-starts (product prices · business leads · SERP monitoring · documents/PDF) that deep-link prefilled into 06b/06c | VOY-UIUX-F-06A-02 | AC-06A-008 | 06a (annex visual) · ready-to-run tools · "Run template" / "Not sure? Browse templates" | CR4 cr4_01 (intake unification) · benchmark §1 Octoparse one-click acquisition |
| RFP-S06-009 | The three pillars (Web Agent · Stealth Browsers · Cloud Scaling) shall render honest capability status; unimplemented capabilities carry `spec-only · gap` labels and no actionable CTA | VOY-UIUX-F-06A-03 | AC-06A-006 | 06a (annex visual) · three pillars · "WEB AGENT / STEALTH BROWSERS / CLOUD SCALING" | CR4 — competitors market stealth + cloud automation; register §1.4 honesty rows |
| RFP-S06-010 | The Hub KPI strip and recent-jobs table shall be computed only from verified feeds; a failed feed renders `unavailable` + last-success time, never fabricated numbers | VOY-UIUX-F-06A-04 | AC-06A-002 | 06a (annex visual) · kpis · "Rows extracted today · Jobs running · Success rate" | register §1.1 honest-status-semantics row (CR3 · CR5) |
| RFP-S06-011 | The INBOX shall group items into **needs-you** and **receipts & updates**, each deep-linking to its decision surface (14) or evidence surface (15), with actor label + provenance lane + receipt link on agent-authored items | VOY-UIUX-F-06A-05 | AC-06A-004, AC-06A-005 | 06a (annex visual) · inbox · "needs you · updates & receipts · the agent reads the same inbox" | CR2 — both vendors ship approval inboxes; our delta is ONE queue + receipts (register §1.2) |
| RFP-S06-012 | The getting-started checklist shall reflect per-tenant real progress derived from receipts and shall never claim a step done without its receipt | VOY-UIUX-F-06A-06 | AC-06A-010 | 06a (annex visual) · getting started · "Start with governed assets" / "3 · Run a template" | register §1.1 receipts row — zero of 10 studied surfaces show a receipt ledger (CR2 · CR3 · CR7) |
| RFP-S06-013 | The run monitor (Runs tab) shall render runs with display states RUNNING/OK/FAILED/CANCELLED/QUEUED (mapped to `running`/`succeeded`/`failed`/`cancelled`/`queued`) and per-step inline errors — never a bare "failed" | VOY-UIUX-F-06E-01 | AC-06E-001 | 06e (annex visual) · cloud jobs · "Cloud jobs · live" (RUNNING · FAILED · CANCELLED · QUEUED) | CR4 cr4_05 — one Task List carries Run buttons, Status and Next Run together |
| RFP-S06-014 | The run inspector shall stream the live step audit (`GET /v1/scraper/jobs/{job_id}/audit/live`) and offer `Cancel` (`POST /v1/scrape/cancel`) on running runs | VOY-UIUX-F-06E-02 | AC-06E-002, AC-06E-003 | 06e (annex visual) · run inspector · "Step audit (live)" · "POST /scrape/cancel" | Palantir 08 §8 #20 job-monitor per-step audit — CLONE · CR4 cr4_05 |
| RFP-S06-015 | The Runs KPI strip (runs/day, rows, avg duration, stealth pass rate) shall be computed only from verified feeds; tiles without a live source render `spec-only · gap` / `[unverified]`, never fabricated numbers | VOY-UIUX-F-06E-03 | AC-06E-004 | 06e (annex visual) · KPI strip · "Runs today · Rows extracted · Avg duration · Stealth pass rate" | register §1.1 honest-status-semantics row (CR3 · CR5) |
| RFP-S06-016 | The Schedules tab shall render cron_expr, timezone, next-run `—`, target workflow and enable toggles, link 19 as sole scheduler authority (O-23) and carry the shared gap string (§4) — no affordance may imply a cron fires | VOY-UIUX-F-06E-04 | AC-06E-005 | 06e (annex visual) · schedules · "Schedules · cron" | register §4.2 #1 real firing-scheduler semantics (Kestra + Snowflake Tasks + Flights + IOMETE) · adjudication T-03 |
| RFP-S06-017 | The STEALTH POSTURE card shall be human-only admin (proxy pool, fingerprints, CAPTCHA state) with per-element honest status; agents never see or edit these assets | VOY-UIUX-F-06E-05 | AC-06E-006 | 06e (annex visual) · stealth posture · "Proxy pool · Fingerprints · CAPTCHA solving" | CR4 — Octoparse markets stealth (register §1.4) |
| RFP-S06-018 | Unattended agent-drafted runs/schedules shall remain `pending-approval` until a human decision lands (J4), and an agent principal shall never approve its own request | VOY-UIUX-F-06E-06 | AC-06E-007 | 06e (annex visual) · schedules · unattended chip + `enabled` toggle | register §1.1 REJECT-SELF row (CR3 · CR5 — no vendor hides the affordance or denies self-approval) |
| RFP-S06-019 | Both lanes shall write the same receipts into screen 15; a cancel/retry is a new receipt, never a silent revert | VOY-UIUX-F-06E-07 | AC-06E-008 | 06e (annex visual) · run inspector · "RECEIPT r-9011" | register §1.1 receipts + forward-only undo row (CR2 · CR3 · CR7) |
| RFP-S06-020 | Fail-closed states (policy-store down → runs denied, worker degraded, WS offline, stale audit, queue empty) shall render per the annex state matrix with no optimistic rows | VOY-UIUX-F-06E-08 | AC-06E-009, AC-06E-010 | 06e (annex visual) · footer · "Worker" degradation strip | register §1.1 fail-closed-default row (CR3 · CR5) |

## §3 HITL gates

Interim rule for enum-extension types (adjudication §5, `spec-only · gap` until shipped): render
`action_execution` + a visible `tipo pendiente` chip — never silently mis-typed. REJECT-SELF is
enforced TWICE everywhere (affordance hidden from requester + service DENY with denial receipt);
the API-side guard is a **REQUIRED implementation item (T-05), never claimed "done"**.

| Gate | Human-only verb | REJECT-SELF site | Queue request_type |
|---|---|---|---|
| J4 unattended-run gate (agent-drafted runs/schedules) | `Approve` (in 14) — allow unattended execution | Runs/Schedules `pending-approval` chip + agent rail: requester-agent's approve affordance hidden + service DENY (AC-06E-007) | `schedule_registration` (`spec-only · gap` + interim chip) |
| J4 trigger-enable approval item (O-23) | trigger-enable (approve enabling the trigger) | Schedules `enabled` toggle — agents may only create flows `disabled: true` (AC-06E-005) | `schedule_registration` (`spec-only · gap` + interim chip) |
| J4 login/credential gate (`login` steps) | `Bind credentials` (human-only, `09 §6`) + approve login-bearing workflows | credential controls absent from the agent lane entirely (AC-06-007) | `action_execution` (live enum) |
| J4 destructive-delete gate | typed-confirm destructive delete (`09 §7`) | agent delete affordance for destructive classes hidden + DENY with denial receipt | `action_execution` (live enum) |
| J4 unattended-export gate (O-31) | `Approve` unattended export target | agent requests only; execution routes through 21's export contract | `data_export` (live enum) |

## §4 Dual-drive + honesty obligations

**Both lanes per action class (VOY-UIUX-D-01):**

| Action class | Human lane | Agent lane | Receipt / enforcement |
|---|---|---|---|
| Run a template / job | `+ New Run` → shared run form (`06 §5`) | granted tools `voyant.scraper.template.run`, `scrape.fetch\|extract\|…` | one job receipt shape both lanes (AC-06E-008) |
| Monitor / cancel | Jobs/Runs tabs, `Cancel job` | `voyant.scraper.task.status`, granted cancel tools | cancel = new receipt (AC-06-004) |
| Author workflow | Builder tab read-only + `Editar workflow → 06d` | `voyant.scraper.workflow.create` drafts | save semantics live only in 06d (O-37) |
| Draft schedules/exports | forms (`spec-only · gap` UI over live CRUD) | drafts `disabled: true` flows only | J4 approval item (§3) |
| Admin stealth assets | `Proxies & fingerprints` (`solo humano`) | never (invisible to agent principals) | masked values (N-11); AC-06E-006 |
| Export evidence | `Export evidence` | request only | via 21's contract + receipt (O-31) |

**Mandatory gap markers on this screen (render verbatim; honesty law, RFP-00 law 7):**

1. **Scheduler gap (O-23 — canonical string, identical to 19's, on every schedule surface):**
   `spec-only · gap: scheduler not implemented (storage-only)` + standard clause
   `target: Kestra via PKG-W1 adapter (not shipped) · flows created disabled: true · trigger-enable = approval item`.
   Next-fire renders `—`; no affordance may imply a cron fires (T-03).
2. **Stealth unwired:** `ProxyManager` + `BrowserFingerprint` are implemented but **unwired** in
   fetch paths (real stealth exists only in Octopus ARM-2/3) — the STEALTH POSTURE card renders
   per-element status "engine live / wiring gap", "generator live / application gap".
3. **CAPTCHA absent by design:** "CAPTCHA solving NOT IMPLEMENTED (deliberately removed per v4.0
   spec)" — never a solve rate, never a CTA.
4. **52 templates unseeded:** code definitions exist; the DB gallery is empty on a fresh install —
   KPI/table counts never present code definitions as catalog rows (AC-06A-002).
5. **Stored-but-not-executed steps:** `ScrapeWorkflow` executes navigate URL + selectors only;
   click/scroll/pagination rows carry "stored (not executed today)" labels.
6. **`voyant.scraper.templates.run` is a resolver NO-OP** and `voyant.scraper.skill.execute` is
   `[partial]` (echoes config) — never rendered as a real job; real execution is
   `POST /scraper/templates/{id}/run` or `POST /v1/scrape/start` (Temporal).
7. **Hub KPI tiles are client-side `[inferred]`** where no feed exists; `unavailable` +
   last-success time, never a fabricated number (N-02).
8. **Export records are CRUD-only** (`/v1/scraper/v2/exports` executes nothing) — export execution
   is 21's contract (O-31).
9. **WS mount mismatch (verified):** the shipped canvas opens `ws/scraper/` while
   `ScraperConsumer` mounts `ws/scraper/visual/` — REQUIRED wiring fix at implementation.
10. **REJECT-SELF double enforcement is REQUIRED at implementation** (T-05) — never stated as done.

## §5 Non-functional rows specific to this screen

Rows bind annex ACs and platform NFRs (RFP-00 §4); no new `VOY-*` IDs are invented (RFP-00 §2).

| RFP ID | Non-functional obligation (shall) | Binding / evidence |
|---|---|---|
| RFP-S06-021 | Every route shall be tenant-scoped (`X-Tenant-ID` bound to JWT); a JWT↔tenant mismatch renders the hard 403 denial card with reason + request id — never an empty list | AC-06-005, AC-06A-007 · RFP-NF-008 · annex §8 tenant rule |
| RFP-S06-022 | Policy-store outage shall render the fail-closed banner and deny run creation; worker degradation disables `+ New Run` while per-run status stays truthful (QUEUED stays QUEUED) | AC-06-006, AC-06A-003, AC-06E-009 · RFP-NF-001 |
| RFP-S06-023 | Secrets/credentials shall never render in any state (empty/loading/denied/partial); form fields mask and omit values in inspector output | AC-06-007 · RFP-NF-003 |
| RFP-S06-024 | WS drop shall mark the monitor/audit `stale` + timestamp and disable mutating controls within `motion.duration.slow`, with REST cancel fallback retaining its receipt | AC-06-009, AC-06A-009, AC-06E-010 · annex §6 offline rows |
| RFP-S06-025 | Empty states shall render editorial voice + real counts (Hub: empty-state + quick-starts + checklist; Runs: "queue empty"; Schedules: "no schedules yet" + gap banner) — never a bare grid or fabricated rows | AC-06A-001 · annex §6 empty rows |
| RFP-S06-026 | Permission classes shall hold: browse/run per `write:jobs` + granted tools; proxies/fingerprints `solo humano` (agents ✖); credential binding `solo humano`; auditor read + export only | annex §8 matrix · RFP-NF-008 |
| RFP-S06-027 | Every mutation shall write a forward-only receipt (before/after + policy trace + lineage + undo handle); undo is a new receipt, and there is no undo tool | AC-06E-008 · RFP-NF-002 (O-13, screen 15) |

## §6 Out of scope / owned elsewhere (O-row deep links)

- **19 — scheduler/cron + `ScrapeSchedule` semantics (O-23)**: sole gap authority; this screen shows
  summary rows + the identical gap string only.
- **21 — governed outbound export (O-31)**: masking + expiry + usage audit; the Runs evidence
  surface feeds it.
- **06d — validation run-gate semantics (O-36) + workflow persistence/Save (O-37)**: `Editar
  workflow → 06d`.
- **06b — template catalog + publish (O-38)**: `Use template → 06b`; publish queue is 06b's.
- **14 — decisions queue (O-11) / 15 — receipts + undo (O-13)**: chips and deep links only.
- **01 — session replay/forensics (O-05) · 24 — tool-call trace row (O-06) + agent spend (O-07)**:
  deep links from run/job rows.
- **02/28/09 §6 — credential lifecycle split (O-34)**: this screen binds nothing.

## §7 Traceability completeness

Programmatic count (grep of `VOY-UIUX-F-*` requirement IDs in `docs/design/screens/06-scraper.md`):
**20 unique IDs** — `06-01…06` (6) + `06A-01…06` (6, re-homed P-01) + `06E-01…08` (8, re-homed
P-02). **All 20 covered** by §2 rows RFP-S06-001…020 (one row per ID; zero uncovered). All 29 annex
ACs (`AC-06-001…009` · `AC-06A-001…010` · `AC-06E-001…010`) are bound in §2/§3/§4/§5. Merged 06A/06E
IDs are covered **unchanged** under their re-homed statements (annex §1.2/§14), exactly as the
SCREEN-PRUNE ID-mapping appendix requires. Flagged unmet need (report, not silent scope): no annex
AC tests the Results `Download results`/lineage-link outcome of `VOY-UIUX-F-06-04` — bound to
AC-06-001 (audit-link chain) pending a future AC at implementation.
