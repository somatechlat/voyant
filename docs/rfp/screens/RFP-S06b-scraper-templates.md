# RFP-S06b — Template Gallery (categories · bundles · one-click acquisition · publish queue)

- **Chapter ID:** RFP-S06b (`docs/rfp/screens/RFP-S06b-scraper-templates.md`)
- **Bound spec (normative annex):** `docs/design/screens/06b-scraper-templates.md` — the annex
  carries the full text (incl. `VOY-UIUX-F-06B-01…06` §11 + wave-2 §1.2 rows); this chapter carries
  the verifiable shall-rows (RFP-00 §2).
- **Bound mockup (visual contract):** `docs/design/mockups/06b-scraper-templates.html` — categories
  · bundle cards · all templates · publish a template · inspector.
- **Pillar:** RFP-SCOPE-APPROVED §1 — **Pillar 4 (Web Data suite)**.
- **PKG/M milestone:** **M4 · PKG-W/W1** (web data) — gate: task console + REAL scheduled firing
  (RFP-00 §5).
- **Status:** `draft · pending user approval gate` (RFP-00 §7) · ISO/IEC/IEEE 29148:2018 ·
  honesty markers inherited from the annex are binding (RFP-00 law 7).

---

## §1 Scope binding

**Owns (per `2026-12-16-overlap-adjudication.md` §2):**

- **O-38 — the suite's ONE template catalog + publish queue**: this screen is the acquisition
  surface (`Use template → 06b` is the suite's single catalog entry from every other surface).
- **O-38 Publish queue — the suite's single editor seam (O-36/O-37/O-38 nexus)**: the publish form
  (name · description · URL → workflow snapshot) is the ONLY editor entrypoint; the auto-snapshot
  IS the build (not the builder) and landing here deep-links `Editar workflow → 06d` / `Validar →
  06d` / `Ver workflow JSON → 06`.
- The full gallery: category tiles, bundle cards (`ONE-CLICK` bundle staging), table + card views,
  `GET /scraper/templates` filter/search, detail inspector with params (`TemplateParam`), the
  `AGENTS` LLM-intent-matched teaser, and 06b §10 agent-skill-registry seam (`POST /scraper/v2/agent-skills`).
- Catalog honesty semantics (annex §2/§4.4): empty-DB reality, published-vs-internal badges.

**Deep-links instead of owning (never a second state machine):**

| Seam | Owner | This screen shows |
|---|---|---|
| Workflow editing + Save (**O-37**) | **06d** | Publish card deep-links `Editar workflow → 06d`; this screen never persists a workflow edit itself |
| Validation run-gate semantics (**O-36**) | **06d** | `Validar → 06d` (run-gate ownership); publish-side validation prints the same verdicts |
| Run execution / run form (**O-35**) | **06 §5** (shared) | `Run template → 06` deep link; the annex model binds the shared `RunJobRequest` |
| Scheduler (**O-23**) | **19** | `Schedule → 06` renders the gap string (§4) — the catalog schedules nothing |
| Governed export (**O-31**) | **21** | `Export target` rows are configuration; execution is 21's contract |
| Credential binding | **02** bind / **09 §6** policy | Human-only; templates declare `login: false` + `credentials: []` semantics, never bind here |
| Decisions queue (**O-11**) / receipts (**O-13**) | **14** / **15** | Publish queue items land in 14 with receipts in 15 |

## §2 Functional requirements

| RFP ID | Obligation (shall) | VOY-* | AC-* | Mockup element | Competitive evidence |
|---|---|---|---|---|---|
| RFP-S06b-001 | The gallery shall list tenant-visible templates via `GET /scraper/templates` with search ("paste a URL or describe"), sort, provenance-labeled ranking, and category filters (E-commerce · Finance EC · Documents · Maps & Local · News & SERP · Custom), and an agent (`list_templates` capability) shall see the same catalog rows | VOY-UIUX-F-06B-01 | AC-06B-001 | 06b · categories + "All templates" table · `GET /scraper/templates` | benchmark §1 Octoparse "1200+ pre-built templates" marketplace — CLONE · register §4.2 #10 template-pack semantics (Cloudera Data Engineering Job/API templates) — CLONE |
| RFP-S06b-002 | The category chips and Template Bundles (Maps · Amazon · EC Business Bundle: SRI facturas · banco central · superintendencia) shall deep-link prefilled runs, and a single category selection or `ONE-CLICK` bundle shall stage all contained templates for review and execution with per-template expected cost | VOY-UIUX-F-06B-02 | AC-06B-002 | 06b · bundle cards · "Bundles · one click, many scrapers" / "AMAZON BUNDLE" / "EC BUSINESS BUNDLE" | benchmark §1 Octoparse one-click acquisition (CLONE+) — bundles publish + schedule (06d seam) + dispatch runs (06 seam), deeper than single-template clone · register §4.2 #10 template-pack semantics (Cloudera) — CLONE |
| RFP-S06b-003 | Every template row shall carry a VALIDATED/INVALID badge from `GET /scraper/templates/validate`, and an INVALID template cannot be run — the suite's one run-gate seam (O-36): creation requires the 06d `VALID` verdict | VOY-UIUX-F-06B-03 | AC-06B-003 | 06b · detail inspector · VALIDATED/INVALID badge | register §1.4 (Web Data) Octoparse zero-gate Cloud Agent — our gate is the diff · register §1.1 REJECT-SELF row |
| RFP-S06b-004 | One-click Use and Preview shall lead to the mirrored run form (`06 §5`, O-35) with `template_id` prefilled and parameters typed per `TemplateParam`, and the detail inspector shall show structured spec data — selectors (`SelectorGroup`), params (`TemplateParam`), steps (`ScrapeStep`) with per-step execution-scope labels, fields (`ScrapeField`), `login: false` + `credentials: []`, optional `agent_action` — with zero unexplained jargon | VOY-UIUX-F-06B-04 | AC-06B-004 | 06b · inspector · "extract → price, sku, availability" | Palantir benchmark §3 Data Connection preview form — SIMPLIFY · register §1.1 no-honest-empty-states row (record count AND empty state) |
| RFP-S06b-005 | Agent-drafted templates shall enter the catalog only through human review (`pending-approval` → approve/amend/reject) with the draft diff visible: the publish form (name · description · URL → workflow snapshot) captures the URL's current live HTML as the initial workflow snapshot, deep-links `Editar workflow → 06d`, and lands the item in the publish queue requiring human approval (REJECT-SELF) | VOY-UIUX-F-06B-05 | AC-06B-005 | 06b · publish a template · "drafted by agent · REJECT-SELF · expira 2026-12-31" | register §4.2 #10 template packs (published templates must stay promoted-to-code, don't strand in DB) — adjudication T-01 · V2 proposal-review staged publishing |
| RFP-S06b-006 | The gallery shall state catalog provenance honestly — code-shipped definitions vs DB-seeded rows, and stored-but-not-executed workflow steps — and template runs shall expose `agent_action` skill metadata (06b §10 — `POST /scraper/v2/agent-skills`) with the LLM-intent-matched teaser (`ai.generate`/`ai.match` = **deterministic keyword scoring · zero LLM**); `voyant.scraper.templates.run` output is never rendered as a running job | VOY-UIUX-F-06B-06 | AC-06B-006, AC-06B-007, AC-06B-008 | 06b · "AGENTS" teaser · provenance badges · `voyant.scraper.templates.search` capability row | CR4 — zero of 8 studied builders expose agent callable templates (register §1.2) · CR5 ASK-adjacent conversational acquisition · register §1.1 honesty rows (SIMPLIFY · honest naming, annex honesty markers) |

## §3 HITL gates

Interim rule for enum-extension types (adjudication §5, `spec-only · gap` until shipped): render
`action_execution` + a visible `tipo pendiente` chip — never silently mis-typed. REJECT-SELF is
enforced TWICE everywhere (affordance hidden from requester + service DENY with denial receipt);
the API-side guard is a **REQUIRED implementation item (T-05), never claimed "done"**.

| Gate | Human-only verb | REJECT-SELF site | Queue request_type |
|---|---|---|---|
| J4 publish gate (O-38 queue — one approval closes O-36/O-37/O-38 for a template) | `Publish` (queue item in 14) | publish queue row: the drafting agent's approve affordance hidden + service DENY (AC-06B-005) | `action_execution` (live enum) |
| J4 run gate (invalid template cannot run — O-36 semantics owned by 06d) | `Run` only on `VALID` verdicts | run affordance hidden + service DENY on INVALID (AC-06B-003) | `action_execution` (live enum) |
| J4 login-credential gate (templates may declare `login: true`) | `Bind credentials` (human-only, `09 §6`) | credential controls absent from the agent lane entirely (AC-06B-009) | `action_execution` (live enum) |
| J4 unattended-export gate (O-31) | `Approve` unattended export target | agent requests only; execution routes through 21 | `data_export` (live enum) |

## §4 Dual-drive + honesty obligations

**Both lanes per action class (VOY-UIUX-D-01):**

| Action class | Human lane | Agent lane | Receipt / enforcement |
|---|---|---|---|
| Browse catalog | search · filter · table/card toggle | `list_templates` capability (06b §10) | same rows both lanes (AC-06B-001) |
| Preview a template | detail inspector | `voyant.scraper.templates.search` + skills | same spec data both lanes (AC-06B-004) |
| Acquire + run | `Run template → 06` (shared run form) | `voyant.scraper.template.run` (`runs` capability) | run receipts in 15 (AC-06B-003/004) |
| Publish | publish form → queue | agent may draft ONLY; never approve (AC-06B-005) | publish receipt in 15 |
| Bundle acquisition | `ONE-CLICK` staging + review | `dispatch`/`publish` skills (staged, not silent) | per-template cost + receipt (AC-06B-002) |
| Bind credentials | `solo humano` (09 §6) | never (AC-06B-009) | masked values; N-11 |

**Mandatory gap markers on this screen (render verbatim; honesty law, RFP-00 law 7):**

1. **Catalog empty on fresh install (template-seeding gap):** code template definitions exist
   (`scraper/templates/*.ts`) and are **NOT** DB-seeded — the KPIs/table render `unavailable` +
   "you have no templates yet"; the bundle cards (Amazon · EC Business · LATAM E-commerce ·
   Finance EC · SERP) are the **design target** for the template bundle / seed deliverable —
   never claim live rows that do not exist (06b §2 honesty markers; AC-06B-001).
2. **Published vs internal definitions:** published rows (reviewed, versioned, in the run list) vs
   internal code definitions are distinct badges — never presented as the same artifact (06b §2).
3. **Bundle cards are `spec-only · gap`** until the bundle/seed deliverable ships (06b §7.3).
4. **Preview honesty:** `GET /scraper/templates/{id}/preview` is a **deterministic descriptor** of
   the template's config — never live scraped data (06b §4.4).
5. **`ai.generate`/`ai.match` = deterministic keyword scoring · zero LLM** — the teaser must carry
   this label (annex honesty markers; N-13).
6. **`voyant.scraper.templates.run` is a resolver NO-OP** — real execution is `POST
   /scraper/templates/{id}/run` (Temporal); the teaser's skill badges say `simulated` where true.
7. **Scheduler gap (O-23 — canonical string, identical to 19's), wherever a bundle/schedule affordance appears:**
   `spec-only · gap: scheduler not implemented (storage-only)` + standard clause
   `target: Kestra via PKG-W1 adapter (not shipped) · flows created disabled: true · trigger-enable = approval item`.
8. **`POST /scraper/v2/agent-skills` returns 401 (outbound-path defect)** — 06b §10 REQUIRED wiring
   fix at implementation (gap of 06b's §1.2 #52F-06B-06-5).
9. **REJECT-SELF double enforcement is REQUIRED at implementation** (T-05) — never stated as done.

## §5 Non-functional rows specific to this screen

Rows bind annex ACs and platform NFRs (RFP-00 §4); no new `VOY-*` IDs are invented (RFP-00 §2).

| RFP ID | Non-functional obligation (shall) | Binding / evidence |
|---|---|---|
| RFP-S06b-007 | Every route shall be tenant-scoped (`X-Tenant-ID` bound to JWT); a JWT↔tenant mismatch renders the hard 403 denial card with reason + request id | AC-06B-009 · RFP-NF-008 · annex §7 tenant rule |
| RFP-S06b-008 | Policy-store outage renders the fail-closed banner with no optimistic catalog rows; the run-gate verdict stays fail-closed (no VALID assumed) | AC-06B-009 · RFP-NF-001 · annex §7 fail-closed rows |
| RFP-S06b-009 | Credentials declared by a template (`login: true`) shall never render values in any state; preview strips `auth` | AC-06B-009 · RFP-NF-003 · N-11 |
| RFP-S06b-010 | Empty states shall render the editorial voice + real counts (`unavailable` + empty-state helper) — never a bare table or fabricated rows | AC-06B-001 · annex §6 empty rows |
| RFP-S06b-011 | Permission classes shall hold: browse/run per `write:jobs` + granted tools; publish queue items require human approval; credential binding `solo humano` | annex §8 matrix · RFP-NF-008 |
| RFP-S06b-012 | Every publish/run/bundle action shall write a forward-only receipt (before/after + policy trace + lineage + undo handle); undo is a new receipt, and there is no undo tool | AC-06B-008 · RFP-NF-002 (O-13, screen 15) |
| RFP-S06b-013 | Responsive parity 375–1440: bundle cards and the catalog table reflow to card toggle without losing badges (AGENTS · reviewed · `simulated`) | annex §6 responsive rows · RFP-NF-005 |

## §6 Out of scope / owned elsewhere (O-row deep links)

- **06d — validation run-gate semantics (O-36) + workflow persistence/Save (O-37)**: `Validar →
  06d` / `Editar workflow → 06d`; this screen's publish form creates the snapshot, 06d persists edits.
- **06 — run form + run execution (O-35)**: `Run template → 06` uses the suite's one shared run form.
- **19 — scheduler/cron (O-23)**: bundle/schedule affordances deep-link with the gap string only.
- **21 — governed outbound export (O-31)**: `Export target` config rows execute nothing here.
- **02/28/09 §6 — credential lifecycle split (O-34)**: this screen binds nothing; `login`/`credentials: []` metadata only.
- **14 — decisions queue (O-11) / 15 — receipts + undo (O-13)**: publish queue items and receipts live there.
- **01 (O-05) / 24 (O-06/O-07)**: run forensics and tool-trace deep links only.

## §7 Traceability completeness

Programmatic count (grep of `VOY-UIUX-F-*` requirement IDs in
`docs/design/screens/06b-scraper-templates.md`): **6 unique IDs** — `06B-01…06`. **All 6 covered**
by §2 rows (RFP-S06b-001 → 06B-01 · 002 → 06B-02 · 003 → 06B-03 · 004 → 06B-04 · 005 → 06B-05 ·
006 → 06B-06; one row per ID, zero uncovered). Binding semantics verified against the annex register text
(2026-12-16 lead review — an earlier draft stapled IDs in list order and was corrected). All 9
annex ACs (`AC-06B-001…009`) are bound in §2/§3/§4/§5. Shared law IDs `VOY-UIUX-D-01/D-02` are
platform law (RFP-00 §2), covered by the §4 dual-drive matrix and the master-level audit rows, not
re-counted per screen. Flagged unmet needs (report, not silent scope): (a) no annex AC asserts the
per-template expected cost shown in the bundle staging of `VOY-UIUX-F-06B-02` — bound to AC-06B-002
(bundle staging + review) pending a future AC; (b) `VOY-UIUX-F-06B-06`'s agent-skill-registry ACs
(AC-06B-007/008) cover the capability exposure but the live `POST /scraper/v2/agent-skills` path is
defective (401) — the REQUIRED wiring fix is named in §4 gap marker 8.
