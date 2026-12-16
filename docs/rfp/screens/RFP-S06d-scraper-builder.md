# RFP-S06d — Workflow Builder (browser steps · typed fields · validation gate · publish queue)

- **Chapter ID:** RFP-S06d (`docs/rfp/screens/RFP-S06d-scraper-builder.md`)
- **Bound spec (normative annex):** `docs/design/screens/06d-scraper-builder.md` — the annex
  carries the full text (incl. `VOY-UIUX-F-06D-01…08` §11 + wave-2 §1.2 rows); this chapter carries
  the verifiable shall-rows (RFP-00 §2).
- **Bound mockup (visual contract):** `docs/design/mockups/06d-scraper-builder.html` — step rail ·
  capture toolbar · browser canvas with pick overlay · steps list · validation panel · publish queue
  · export-only footer.
- **Pillar:** RFP-SCOPE-APPROVED §1 — **Pillar 4 (Web Data suite)**.
- **PKG/M milestone:** **M4 · PKG-W/W1** (web data) — gate: task console + REAL scheduled firing
  (RFP-00 §5).
- **Status:** `draft · pending user approval gate` (RFP-00 §7) · ISO/IEC/IEEE 29148:2018 ·
  honesty markers inherited from the annex are binding (RFP-00 law 7).

---

## §1 Scope binding

**Owns (per `2026-12-16-overlap-adjudication.md` §2):**

- **O-36 — validation run-gate semantics**: invalid workflows cannot run — the suite's single
  validation authority (`GET /scraper/templates/validate` verdicts VALID / VALID-WITH-WARNINGS /
  INVALID) enforced at the run gate for every surface.
- **O-37 — workflow persistence / Save semantics (the ONE builder of the suite)**: `ScrapeWorkflow`
  CRUD (`POST /scraper/v2/workflows` … `GET /scraper/v2/workflows/{id}`), the `SAVE WORKFLOW` flow
  (name · folder · tag), the export/import JSON seam, and the builder's tool-wiring gap markers.
- The builder surfaces: step rail (browser · schema · validation · publish), capture toolbar
  (`pick elemento → selector` + observe-only recorder), browser canvas with pick overlay and
  ghost-recorder badges, steps list (`ScrapeStep`), typed field rows (`SelectorGroup`/`ScrapeField`),
  and the export-only footer (`download`/`upload`).
- Builder requirements `VOY-UIUX-F-06D-01…08` (annex §11 rows).

**Deep-links instead of owning (never a second state machine):**

| Seam | Owner | This screen shows |
|---|---|---|
| Template catalog + publish (**O-38**) | **06b** | `Publicar workflow` submits the review/publish REQUEST into 06b's queue (T-01); this screen never promotes a row to the gallery itself |
| Run form / execution (**O-35**) | **06 §5** (shared) | `Ejecutar validación` is validation-only; `Run → 06` executes; runs/jobs live in 06 |
| Scheduler / cron (**O-23**) | **19** | Publish/schedule affordances carry the gap string (§4) — the builder never creates a firing cron |
| Governed outbound export (**O-31**) | **21** | Export config rows; the footer's `export` is the JSON/CSV contract (§4 gap marker 3) |
| Credential binding | **02** bind / **09 §6** policy | `login`/credential steps are human-only; the builder never stores secrets |
| Decisions queue (**O-11**) / receipts (**O-13**) | **14** / **15** | Publish queue items and validation/run receipts live there |

## §2 Functional requirements

| RFP ID | Obligation (shall) | VOY-* | AC-* | Mockup element | Competitive evidence |
|---|---|---|---|---|---|
| RFP-S06d-001 | The builder shall render a live browser canvas over `ws/scraper/visual/` (screenshot stream + pick overlay) with the URL field and `Go` · `Reload` · `Screenshot` · `Detect` controls, a `ws/scraper/visual connected` indicator, and `Detect` rendering extract pills from the `detected` event | VOY-UIUX-F-06D-01 | AC-06D-001 | 06d · browser canvas · capture toolbar · URL field | CR4 cr4_01/cr4_02 — Octoparse/ParseHub in-canvas browser — CLONE · annex §4 visual-canvas semantics |
| RFP-S06d-002 | Clicking an element on the canvas shall open the pick overlay and record a resilient selector (data-attr → aria/id → scoped CSS → XPath last) into the step inspector and the step list ("pick elemento → selector"); observe-mode recording shall generate candidate `ScrapeStep` rows from user clicks/typing into the capture tray — explicitly ghost/badge rows, **stored (not executed today)** — and inserting them is undoable via forward-only receipts | VOY-UIUX-F-06D-02 | AC-06D-002 | 06d · capture toolbar · "pick elemento → selector" · capture tray ghost rows | CR4 cr4_01/cr4_02 point-and-click selector picker — CLONE · V1 Quiver AI-assisted extraction — CLONE · annex §4 selector-guard fallback semantics (multi-strategy selectors) |
| RFP-S06d-003 | The step palette shall offer all eleven typed actions (Navigate · Click · Scroll · Wait · Extract · Enter text · Hover · Paginate · Screenshot · Condition · Loop) with `Add`, inserting typed `ScrapeStep` rows the steps list can order/enable/disable/pause-on-error (reorder via `Move step N up/down`, `Backspace` removes with an undo toast whose undo is a new receipt) with per-step inline errors; `LOGIN REQUIRED` steps carry the human-only credential gate | VOY-UIUX-F-06D-03 | AC-06D-003, AC-06D-009 | 06d · step palette · steps list · step rows + `LOGIN REQUIRED` chip | Palantir benchmark §3 typed transform boards — CLONE+AGENTIC · register §4.2 #3 live workflow debugger → 07/19/24 |
| RFP-S06d-004 | Every step shall be testable in isolation (`Test` / `Test step`) in the browser harness with a last-test result block (`ran_at` / `rows out` / `result`) and no write to production data ("no escribe en prices_ec") | VOY-UIUX-F-06D-04 | AC-06D-004 | 06d · `Test` / `Test step` · "Last test" block | register §4.2 #3 per-step preview/debug (Palantir) — CLONE · annex honesty markers (never claim support that doesn't exist) |
| RFP-S06d-005 | The Selectors mapping and Selector guard shall show per-selector health — type, match ratio (`3/3` / `2/3`), origin (`picked en canvas`), `stability`, `pages matched`, `fallback` — with icon + text, never color alone; the schema panel shall show typed `ScrapeField` rows with `SelectorGroup` (`primary`/`fallbacks[]`) and offer `add selector fallback` | VOY-UIUX-F-06D-05 | AC-06D-005 | 06d · schema panel · Selectors mapping · Selector guard | CR4 cr4_02 ParseHub typed templates — CLONE · annex §4 `SelectorGroup` fallback semantics (multi-strategy selectors) |
| RFP-S06d-006 | `Validate workflow` shall run `GET /scraper/templates/validate` against fixtures, render each verdict (VALID · VALID-WITH-WARNINGS · INVALID) with human-readable reasons and flip the `validate OK` pill — the run-gate seam (O-36): an INVALID workflow cannot `Run draft`, and publishing + run approval are human-only (J4); `SAVE WORKFLOW` shall persist name · folder · tag through `POST /scraper/v2/workflows` (O-37, the suite's ONE Save semantics) and lifecycle pills render `unpublished draft` → `validate OK` → `published` → `running` truthfully | VOY-UIUX-F-06D-06 | AC-06D-006, AC-06D-010 | 06d · validation panel · verdict chips · "SAVE WORKFLOW" flow | register §1.4 (Web Data) Octoparse zero-gate Cloud Agent — our gate is the diff · Palantir 08 §8 #20 typed transforms + expectations that fail builds (must-clone #4) · register §4.2 #10 template packs (publish-to-code) — adjudication T-01 |
| RFP-S06d-007 | Export/Import JSON shall round-trip every shipped `ScrapeStep` field (`import: Json`/`export: Json`) without loss with a receipt on each round-trip, and the export surface shall disclose `spec-only · gap: clipboard-only — not persisted in /scraper/v2/workflows` | VOY-UIUX-F-06D-07 | AC-06D-007 | 06d · export-only footer · `download` / `upload` | Palantir 08 §8 #20 (jobs import/export) — CLONE · §1 Octoparse open REST API + exports — EXCEED (ours) |
| RFP-S06d-008 | The agent lane shall reuse recorded selectors via granted `voyant.scraper.*` tools and shall never approve its own run (AC-AG-003 REJECT-SELF, enforced twice: affordance hidden + service DENY with denial receipt); `Publicar workflow` shall submit the review/publish REQUEST into the 06b publish queue, and the builder shall render its tool-wiring gap state honestly — never implying the wired-but-unshipped tools exist | VOY-UIUX-F-06D-08 | AC-06D-008 | 06d · "Publicar workflow" · agent lane · gap chips | register §1.1 honesty rows (H-01…H-05) · 08-PALANTIR-BENCHMARK §8 must-clone #7 Branch → Proposal → Checks → Merge — agent drafts the fix, checks prove it, the human merges |

## §3 HITL gates

Interim rule for enum-extension types (adjudication §5, `spec-only · gap` until shipped): render
`action_execution` + a visible `tipo pendiente` chip — never silently mis-typed. REJECT-SELF is
enforced TWICE everywhere (affordance hidden from requester + service DENY with denial receipt);
the API-side guard is a **REQUIRED implementation item (T-05), never claimed "done"**.

| Gate | Human-only verb | REJECT-SELF site | Queue request_type |
|---|---|---|---|
| J4 publish gate (the suite's ONE editor seam — closes O-36/O-37/O-38 for a workflow) | `Publish` (queue item in 14) | `Publicar workflow` → 06b queue: the drafting agent's approve affordance hidden + service DENY (AC-06D-008) | `action_execution` (live enum) |
| J4 validation run-gate (O-36) | `Ejecutar validación` (human run of validation) + `Run` only on VALID | run affordance hidden + DENY on INVALID (AC-06D-006) | `action_execution` (live enum) |
| J4 login/credential gate (`LOGIN REQUIRED` steps) | `Bind credentials` (human-only, `09 §6`) + approve login-bearing workflows | credential controls absent from the agent lane entirely (RFP-S06d-011 · N-11) | `action_execution` (live enum) |
| J4 destructive-delete gate (delete workflow/version) | typed-confirm destructive delete (`09 §7`) | agent delete affordance hidden + DENY with denial receipt | `action_execution` (live enum) |
| J4 trigger-enable approval item (O-23 — publish/schedule affordance) | trigger-enable (approve enabling the trigger) | schedule affordance renders `disabled: true` flows only (§4 gap marker 1) | `schedule_registration` (`spec-only · gap` + interim chip) |

## §4 Dual-drive + honesty obligations

**Both lanes per action class (VOY-UIUX-D-01):**

| Action class | Human lane | Agent lane | Receipt / enforcement |
|---|---|---|---|
| Author steps | capture toolbar + steps list | `voyant.scraper.workflow.create/update/draft` | one workflow record both lanes (AC-06D-003) |
| Pick selectors | pick overlay (live) | agent proposes `SelectorGroup` rows | same resilient-selector rules (AC-06D-002) |
| Validate | `Ejecutar validation` (`Ejecutar validación`) | `voyant.scraper.workflow.validate` — **resolver NO-OP** | verdicts authoritative from `GET /scraper/templates/validate` (AC-06D-006) |
| Save | `SAVE WORKFLOW` (name · folder · tag) | `voyant.scraper.workflow.update` | ONE Save semantics (O-37); lifecycle pills (AC-06D-010) |
| Publish | `Publicar workflow → 06b` queue | agent drafts only; never approves (AC-06D-008) | publish request receipt in 15 |
| Export/import | footer `download`/`upload` | `export: Json`/`import: Json` tools | round-trip receipt (AC-06D-007) |

**Mandatory gap markers on this screen (render verbatim; honesty law, RFP-00 law 7):**

1. **Scheduler gap (O-23 — canonical string, identical to 19's, on every schedule affordance):**
   `spec-only · gap: scheduler not implemented (storage-only)` + standard clause
   `target: Kestra via PKG-W1 adapter (not shipped) · flows created disabled: true · trigger-enable = approval item`.
   Publishing to the schedule queue does NOT fire anything (T-03).
2. **Ghost recorder is stored-not-executed:** observe-mode rows are `stored (not executed today)`
   — `ScrapeWorkflow` executes navigate URL + selectors only; click/scroll/pagination rows carry
   "stored (not executed today)" labels (06d §4.2 honesty gap).
3. **Export = JSON/CSV only:** the footer's export writes workflow JSON / CSV data; governed
   outbound export is 21's contract (O-31) — never render it as data egress here.
4. **Unshipped tool-wiring gaps (06d §8, REQUIRED wiring fixes):** the released app has NO wired
   `voyant.scraper.workflow.*` / capture / browser-preview tools (`OBSOLETE-BRIDGE-ONLY`) —
   the builder renders `spec-only · gap` wiring chips and the validator's reason
   "no executable steps today" per current `ScrapeWorkflow` (verdict honesty per AC-06D-006).
5. **Planned `ws/scraper/visual` browser-preview channel is unimplemented** (06d §8) — the canvas
   renders REST snapshots + `stale` markers until it ships.
6. **52 templates unseeded:** any template-derived starter workflow shows `unavailable` on a
   fresh install — never fabricated rows.
7. **REJECT-SELF double enforcement is REQUIRED at implementation** (T-05) — never stated as done.

## §5 Non-functional rows specific to this screen

Rows bind annex ACs and platform NFRs (RFP-00 §4); no new `VOY-*` IDs are invented (RFP-00 §2).

| RFP ID | Non-functional obligation (shall) | Binding / evidence |
|---|---|---|
| RFP-S06d-009 | Every route shall be tenant-scoped (`X-Tenant-ID` bound to JWT); a JWT↔tenant mismatch renders the hard 403 denial card with reason + request id | AC-06D-011 · RFP-NF-008 · annex §7 tenant rule |
| RFP-S06d-010 | Policy-store outage renders the fail-closed banner and denies Save/Validate/Run; the builder keeps the draft and never silently persists | AC-06D-011 · RFP-NF-001 · annex §7 fail-closed rows |
| RFP-S06d-011 | Secrets/credentials shall never render in any state; `login`/credential step fields mask and omit values in inspector output | RFP-NF-003 · N-11 |
| RFP-S06d-012 | WS/capture drop shall mark the canvas + capture tray `stale` + timestamp and disable mutating controls within `motion.duration.slow`, restoring without losing the current step list | AC-06D-012 · annex §6 offline rows |
| RFP-S06d-013 | Empty states shall render editorial voice + real counts (empty steps list · empty schema panel) — never a bare grid or fabricated steps | annex §6 empty rows |
| RFP-S06d-014 | Permission classes shall hold: author/validate per `write:jobs` + granted tools; publish queue requires human approval; credential binding `solo humano`; auditor read + export only | annex §8 matrix · RFP-NF-008 |
| RFP-S06d-015 | Every mutation shall write a forward-only receipt (before/after + policy trace + lineage + undo handle); undo is a new receipt, and there is no undo tool | AC-06D-009 · RFP-NF-002 (O-13, screen 15) |
| RFP-S06d-016 | Responsive parity 375–1440: the canvas + steps list stack to a stepper without losing validation verdicts or the export footer | annex §6 responsive rows · RFP-NF-005 |

## §6 Out of scope / owned elsewhere (O-row deep links)

- **06b — template catalog + publish queue (O-38)**: `Publicar workflow` submits REQUESTS into
  06b's queue (T-01); gallery promotion lives in 06b.
- **06 — run form + execution + runs evidence surface (O-35 / re-homed 06e)**: `Run → 06`;
  validation is not execution.
- **19 — scheduler/cron (O-23)**: publish/schedule affordances deep-link with the gap string only.
- **21 — governed outbound export (O-31)**: export execution; the builder's export is JSON/CSV only.
- **02/28/09 §6 — credential lifecycle split (O-34)**: credential binding is human-only elsewhere.
- **14 — decisions queue (O-11) / 15 — receipts + undo (O-13)**: publish items and receipts live there.
- **01 (O-05) / 24 (O-06/O-07)**: forensics and tool-trace deep links only.

## §7 Traceability completeness

Programmatic count (grep of `VOY-UIUX-F-*` requirement IDs in
`docs/design/screens/06d-scraper-builder.md`): **8 unique IDs** — `06D-01…08`. **All 8 covered**
by §2 rows RFP-S06d-001…008 (001→06D-01 · 002→06D-02 · 003→06D-03 · 004→06D-04 · 005→06D-05 ·
006→06D-06 · 007→06D-07 · 008→06D-08; zero uncovered). Binding semantics verified against the annex
register text (2026-12-16 lead review — an earlier draft shifted rows against the register and left
06D-04 `Test`-in-isolation uncovered; corrected). All 12 annex ACs (`AC-06D-001…012`) are bound in
§2/§3/§4/§5. Shared law IDs `VOY-UIUX-D-01/D-02` are platform law (RFP-00 §2), covered by the §4
dual-drive matrix and the master-level audit rows, not re-counted per screen. Flagged unmet need
(report, not silent scope): `VOY-UIUX-F-06D-08`'s tool-wiring-gap visibility has no dedicated AC —
the unshipped wired tools are stated as `spec-only · gap` in §4 gap markers 4–5 and are REQUIRED
implementation items, never claimed done.
