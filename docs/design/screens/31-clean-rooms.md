# VOY-31 — Clean Rooms (governed multi-party collaboration · jobs · output-release gate · query audit)

**Compliance:** ISO/IEC/IEEE 29148:2018 · ISO 9241-11 · ISO 9241-210 · ISO/IEC 25010:2023 ·
WCAG 2.2 AA · EN 301 549
**Status:** **Screen specification of record (this document)** for `31-clean-rooms`. Honesty markers
used throughout: `live` / `partial` / `spec-only · gap` / `[inferred]` / `[unverified]`. **There is
no backend for this module**: every clean-room endpoint below is `spec-only · gap` (§9) — nothing is
invented as verified. Only the governance spine (receipts 15 · approvals 14 · `/audit` · `/lineage` ·
cell-level sovereignty) is cited `live` where the 2026-12-15 inventory proves it. This screen is the
**governed reinstatement** of the `CUT` row of `research/leading-systems-benchmark.md` §2.1 — recorded
there as a decision, reopened here as a receipts-governed surface.
**ID scheme:** requirements `VOY-31-<nnn>`; acceptance `AC-31-<nnn>`.
**Visual contract:** `docs/design/mockups/31-clean-rooms.html` (source of truth for the UI — every
button, pill and Spanish copy string in this spec is quoted from it).
**Parent docs:** `02-UIUX-SPEC.md` (VOY-UIUX-D-01 dual-drive, VOY-UIUX-D-02 LLM-agnostic) ·
`09-AGENTIC-ADMIN.md` (§8 states, AC-AG-003 REJECT-SELF) · `10-FLOWS.md` (J4) ·
`15-receipts-ledger.md` (forward-only ledger; undo = new receipt) · `screens/21-data-sharing-marketplace.md`
(VOY-21-003 points to this document as the clean-room spec of record) ·
`08-PALANTIR-BENCHMARK.md` (§8 must-clone #3/#7/#12/#15/#17/#18) ·
`research/leading-systems-benchmark.md` (§0 dual-drive law, §2.1 Clean-rooms row + delta, §2.2 coverage row).
**Tokens:** `docs/design/tokens/voyant-tokens.json` referenced **by name only** — raw hex is a gate
violation. The LLM behind YACHAQ.AI is **LLM (configurable, System Settings)** — VOY-UIUX-D-02.

---

## 1. Purpose + user stories

Clean Rooms is the **privacy-safe collaboration surface**: two or more parties compute over their own
data inside a governed room **without ever sharing raw data** — SQL/Python collaboration jobs run
under the room policy, results are reviewed before release, and only aggregates that pass
k-anonymity and policy checks may leave. Every query from either party is audit-logged and
receipt-linked; participation agreements are purpose-bound and expire; monetization is an honest
design note (`spec-only · gap`). Every job, release, agreement and closure writes a receipt; undo is a
new receipt.

- **US-31-A** *Partner analyst (party B):* "As partner-a's analyst, I run `job-311 overlap_age_band`
  in `andes-retail`, see only aggregates, and my every query shows up in the shared query audit."
- **US-31-B** *Room owner (party A):* "As the owner, I review `out-88` (k-anon 52/50 PASS) and press
  `Liberar output`; `out-89` failed k-anonymity so I reject it or wait for the suppression proposal."
- **US-31-C** *Agent (operator role):* "As an agent, I draft permitted jobs, run them under room
  policy and propose outputs with their checks — I never release my own outputs (REJECT-SELF)."
- **US-31-D** *Auditor:* "As an auditor, I open the query audit, tie every query to its receipt
  (`r-9150`…) and verify that zero raw rows ever left the room."

### 1.1 DUAL-DRIVE (VOY-UIUX-D-01) — agent lane / human lane / meeting points

| Lane | Surface on this screen | Powers | Limits |
|---|---|---|---|
| Agent-driven | YACHAQ.AI chat + tool-call cards (`voyant.cleanroom.job.run` et al., §8) over the same room/job surfaces; INBOX needs-you items | drafts SQL/Python jobs within room policy, runs permitted jobs in the aggregate-only sandbox, proposes outputs with k-anonymity/policy check results, drafts agreement summaries | never releases its own outputs (AC-AG-003 REJECT-SELF); never invites participants; never signs/renews agreements; never closes rooms; never reads raw rows of either party; unpermitted tools invisible (fail-closed) |
| Human-driven | Tool-sheet (`New job draft` · `Run job` · `Propose output` · `Invite participant` · `Sign agreement`), room rows `Abrir sala`, job rows `Run job`/`Ver resultados`/`Proponer output`, release rows `Liberar output`/`Rechazar`, templates `Usar template`, audit `Exportar auditoría`, agreements `Firmar acuerdo`/`Renovar`, inspector `Ver recibo`/`Cerrar sala` | authors jobs, runs them, reviews results, releases outputs, invites, signs, renews, closes rooms | every release passes the human gate (J4); raw rows stay invisible to every principal incl. admins |

**Where the lanes meet:** (1) **the release gate** — the agent prepares `out-88` with its checks and a
human presses `Liberar output`; the release affordance is hidden from the requester-agent and the
service refuses fail-closed; (2) **the shared query audit** — both parties' queries and the agent's
job runs land in one audit with receipts, so "who ran what" is one truth; (3) **shared receipts** —
both lanes write the same receipt shape into the forward-only ledger (15); undo is a new receipt
(`withdraw output` / `reopen room`), never a silent edit.

**VOY-UIUX-D-02 (LLM-agnostic law):** the agent lane runs through an **LLM (configurable, System
Settings)** — no model branding appears on this screen, in receipts or in tool transcripts.

### 1.2 Requirement register (shall)

| ID | Requirement (shall) | AC |
|---|---|---|
| VOY-31-001 | The rooms list shall render participants, purpose, data-in/data-out summaries and status (`ACTIVE`/`EXPIRING`/`DRAFT`) | AC-31-001 |
| VOY-31-002 | Collaboration jobs shall be typed (`SQL`/`Python`), runnable by either party under room policy, and stored with author + receipts | AC-31-002 |
| VOY-31-003 | Job results shall be reviewable before release and **raw rows shall never leave** (fail-closed for every principal) | AC-31-003 |
| VOY-31-004 | The output-release review shall be a **human-only gate** showing k-anonymity/policy check results per proposed output | AC-31-004 |
| VOY-31-005 | The agent shall never release its own outputs (REJECT-SELF, AC-AG-003) — affordance hidden **and** service fail-closed | AC-31-005 |
| VOY-31-006 | A templates gallery shall offer predefined jobs with typed parameters and no row access | AC-31-006 |
| VOY-31-007 | The query audit shall list every query both parties ran with receipt links and `Exportar auditoría` | AC-31-007 |
| VOY-31-008 | Participation agreements shall be purpose-bound with expiry; expiry auto-disables access | AC-31-008 |
| VOY-31-009 | Invite, agreement sign/renew and room close shall be **human-only** transitions | AC-31-009 |
| VOY-31-010 | Every write shall emit a receipt to the shared ledger (15); undo = new receipt | AC-31-010 |
| VOY-31-011 | Cell-level sovereignty shall apply inside the room: sovereignty-blocked cells are excluded from jobs and outputs, and DSR/erasure paths reach room data | AC-31-011 |
| VOY-31-012 | Monetization/billing shall be rendered as `spec-only · gap` design note only — no billing figure is presented as verified | AC-31-012 |

## 2. High-fidelity annotated mock (from `31-clean-rooms.html`)

```
┌────────────────────────────────────────────────────────────────────────────────────────────┐
│ A TOPBAR · Clean Rooms · [Menú][Inspector][YACHAQ.AI] · 🔔 Inbox · userchip María Ruiz       │
├──────────────┬───────────────────────────────────────────────────────────┬─────────────────┤
│ B SHELL NAV  │ C KPIs · 5 salas · 1 208 queries auditadas · 34 outputs ·  │ K INSPECTOR     │
│  (canon      │  3 propuestas pendientes                                   │  sala · policy  │
│  20/22)      │───────────────────────────────────────────────────────────│  participants   │
│  Governance ◄│ D ROOMS · andes-retail acme+partner-a ACTIVE [Abrir sala]  │  k-anon 50      │
│   (anchor)   │  banca-fraude acme+partner-b EXPIRING · expira 2027-01-15  │  raw rows never │
│  Approvals   │  retail-media acme+partner-c DRAFT                         │  sovereignty EC │
│  Receipts …  │───────────────────────────────────────────────────────────│  expira         │
│              │ E COLABORACIÓN JOBS · sala andes-retail                    │  2027-09-12     │
│              │  job-311 overlap_age_band SQL partner-a DONE              │─────────────────│
│              │   [Ver resultados][Proponer output]                        │ propuesta out-88│
│              │  job-312 ltv_quartiles Python agente REVIEW                │ k-anon 52 PASS  │
│              │  job-313 cohort_churn SQL QUEUED [Run job]                 │ out-89 47 FAIL  │
│              │  "filas crudas nunca salen"                                │ supresión       │
│              │───────────────────────────────────────────────────────────│ REJECT-SELF     │
│              │ F OUTPUT RELEASE REVIEW · gate humano                      │ [Ver recibo]    │
│              │  out-88 agregado 6 filas · k-anon 52 PASS                  │ [Cerrar sala]   │
│              │   [Liberar output][Rechazar]                               │                 │
│              │  out-89 agregado 4 filas · k-anon 47 FAIL                  │                 │
│              │───────────────────────────────────────────────────────────│                 │
│              │ G TEMPLATES · Audience overlap · Attribution lift · …      │                 │
│              │  [Usar template] · "sin acceso a filas"                    │                 │
│              │ H QUERY AUDIT · SELECT … GROUP BY band r-9150              │                 │
│              │  py ltv_quartiles r-9151 · SELECT * DENY r-9148            │                 │
│              │  [Exportar auditoría]                                      │                 │
│              │ I AGREEMENTS · partner-a firmado · partner-b por renovar   │                 │
│              │  partner-c sin firmar   [Firmar acuerdo][Renovar]         │                 │
│              │ J MONETIZACIÓN · spec-only · gap · sin cifras verificadas  │                 │
├──────────────┴───────────────────────────────────────────────────────────┴─────────────────┤
│ L TOOL-SHEET · [New job draft][Run job][Propose output][Invite participant][Sign agreement]  │
│ M OVERLAYS · YACHAQ.AI chat (voyant.cleanroom.job.run + RECEIPT) · Inbox (Approve/…)         │
└────────────────────────────────────────────────────────────────────────────────────────────┘
```

## 3. Layout regions (→ tokens, by name only)

| Region | Purpose | Geometry / tokens |
|---|---|---|
| A Topbar | Title, 3 pane-toggles, INBOX bell, userchip | `layout.content-padding`, `theme.light.surface-elevated`, `zIndex.sticky` |
| B Shell nav | Canon sidebar byte-verbatim from 20/22; nearest anchor `Governance` (this is a governed surface); deep link ⌘K `/clean-rooms` | `layout.sidebar-width` / `layout.sidebar-collapsed`, `theme.light.surface-sidebar` |
| C KPIs | 4 tiles: salas · queries auditadas · outputs liberados · propuestas pendientes | `.kpis`, `typography.display`, honest captions (`0 filas crudas`) |
| D Rooms | Participants · purpose · data-in/out summaries · status + `Abrir sala` | `layout.table-row-height` rows, `.indicator` ok/warn/info + text |
| E Collaboration jobs | Job table (Job · Tipo · Autor · Estado) + `Run job`/`Ver resultados`/`Proponer output` + DUAL-DRIVE receipt | `typography.family.mono` job ids, `radius.full` state pills |
| F Output release review | Proposed outputs with k-anonymity check + `Liberar output`/`Rechazar` | `theme.light.danger-bg` on FAIL rows; check shown as ratio text (`52 de umbral 50`) |
| G Templates | Predefined job chips + `Usar template` | `.chips` / `.chip.on`, `theme.light.brand-tint` on active |
| H Query audit | Query · actor · output class · receipt id + `Exportar auditoría` | dtable, `typography.family.mono` |
| I Agreements | Per-participant state + expiry + `Firmar acuerdo`/`Renovar` | `.kv` rows, `theme.light.warning-bg` on expiring |
| J Monetization | Honest `spec-only · gap` note card | `.receipt` note with the marker verbatim |
| K Inspector | Room policy (participants · k-anon threshold · raw rows · sovereignty · expiry) + proposals + `Ver recibo`/`Cerrar sala` | `layout.detail-panel-width` (400px) → 48px, `theme.light.surface-input` |
| L Tool-sheet | Five screen tools (same tools the agent drives via J4) | bottom sheet, `shadow.glass`, `radius.lg` corners |
| M Overlays | YACHAQ.AI chat + Inbox (shared controls) | `zIndex.modal`, `role="dialog"` pattern |

## 4. Buttons & controls (button-label parity with the mockup)

| Control | Class | Behavior |
|---|---|---|
| `Abrir sala` (per room row) | ghost xs | Opens room detail (jobs, outputs, audit, agreements) with the room policy loaded |
| `Run job` (per job row) | ghost xs | Executes the queued job (`job-313 cohort_churn`) under room policy in the aggregate-only sandbox; either party may run |
| `Ver resultados` (per job row) | ghost xs | Shows job results for review **before** release — aggregates only, raw rows blocked |
| `Proponer output` (per job row) | primary xs | Drafts an output proposal with its k-anonymity/policy checks → release queue (F) |
| `Liberar output` (release row) | primary xs | Releases the aggregate to the counterparty — **human-only gate**; hidden from the requester-agent (REJECT-SELF) |
| `Rechazar` (release row) | ghost xs | Rejects the proposal with a reason → `output_rejected` receipt |
| `Usar template` (templates) | ghost xs | Instantiates a predefined job with typed parameters (no row access) |
| `Exportar auditoría` (query audit) | ghost xs | Exports the audit (queries + receipts) → `audit_exported` receipt |
| `Firmar acuerdo` (agreements) | primary xs | Signs a participation agreement — **human-only**; the room stays `DRAFT` until signed |
| `Renovar` (agreements) | ghost xs | Renews an expiring agreement — **human-only** |
| `Ver recibo` (inspector) | ghost xs | Opens the receipt in ledger 15 for the selected proposal/job |
| `Cerrar sala` (inspector) | danger xs | Closes the room (jobs stopped, outputs retained) — **human-only**; undo = new receipt |
| `New job draft` (tool-sheet) | sm | Opens the job draft form (SQL/Python + typed params) — both lanes share the schema |
| `Run job` (tool-sheet) | sm | Same as job-row `Run job` |
| `Propose output` (tool-sheet) | sm | Same as `Proponer output` (agent lane parity) |
| `Invite participant` (tool-sheet) | sm | Drafts an invitation — sending is **human-only** |
| `Sign agreement` (tool-sheet) | sm | Same as `Firmar acuerdo` — **human-only** |
| `Menú` / `Inspector` / `YACHAQ.AI` | pane toggles | Collapse/expand shell nav, detail panel, chat (shell law `00`) |
| `Inbox` bell (aria-label `Inbox`) | icon button | Opens the shared inbox overlay (parity `14`) |
| Chat/inbox shared controls | overlay window | `js-min` · `js-max` · `js-close`; inbox rows `Approve` / `Reject` / `Open`; composer + `arrow_upward`; `YACHAQ.AI` fab (aria-label); sidebar/detail pane-collapses |

## 5. Forms & fields

**Room policy (K):** `participants` (`acme-prod · partner-a · purpose-bound`) · `purpose`
(`overlap de audiencias`) · `data-in`/`data-out` summaries (`2 tablas + 3 tablas` · `4 agregados`) ·
`k-anonymity` (`umbral 50 · supresión automática bajo umbral`) · `raw rows` (`nunca visibles para
ninguna parte · fail-closed`) · `sovereignty` (`celdas EC bloqueadas en exports · LOPDP/GDPR activo`)
· `expira` (`2027-09-12 · apagado automático del acceso`).

**Job draft form (E / tool-sheet `New job draft`):**

| Field | Mockup value | Rule |
|---|---|---|
| `job_id` | `job-311 · overlap_age_band` | `typography.family.mono`; immutable id + human label |
| `type` | `SQL` / `Python` | typed runtimes; both executed in the aggregate-only sandbox |
| `author` | `partner-a` / `acme-prod · agente` | actor lane recorded on the receipt |
| `params` | typed template parameters | parameterized; no free-form row selection |
| `state` | `DONE` / `REVIEW` / `QUEUED` | `REVIEW` = awaiting output decision |
| `result` | `6 filas · agregado` | aggregate-only; raw rows blocked fail-closed |

**Output proposal (F):** `output id` (`out-88`) · `shape` (`agregado 6 filas`) · `k-anonymity`
(`52 de umbral 50 · PASS` / `47 de umbral 50 · FAIL`) · `sovereignty check` (`sin celdas sovereignty`)
· `diff` (visible) · `decision` (`PENDING`). FAIL rows show the agent's suppression proposal
(`supresión 1 fila`) as a proposal, never as an applied change.

**Agreement form (I):** participant · signature state (`firmado 2026-09-12` / `sin firmar`) · expiry
(`expira 2027-01-15`) · purpose binding. **Query audit row (H):** query text (truncated) · actor ·
output class (`agregado` / `DENY · raw rows`) · receipt id (`r-9150`).

## 6. State matrix (all states per `09 §8` + flow states)

| State | Rendering rule |
|---|---|
| **empty** | Editorial voice (`typography.family.editorial`, italic): "Sin salas — invita a un participante para empezar"; no fabricated rooms or jobs |
| **loading** | Skeleton rows + `aria-live="polite"` (`motion.duration.slow` shimmer) |
| **denied (403/401)** | Hard denial card (reason, request id, "no data shown"); JWT↔`X-Tenant-ID` mismatch → 403 fail-closed |
| **degraded (policy-store down)** | Fail-closed banner `theme.light.warning-bg`: "Governance unavailable — job runs and output release are denied"; `Run job`/`Liberar output` disabled; raw-row block stays enforced |
| **partial-data** | k-anonymity below threshold renders `FAIL` + ratio (`47 de umbral 50`) and a suppression proposal; unknown ≠ 0 — an unmeasured check renders `UNKNOWN`, never `PASS` |
| **pending-approval** | Release proposals and invites carry `PENDING` chips + Approvals (14) link; timeout → `expired` receipt, never auto-released |
| **conflict** | Two parties editing one job draft → conflict banner with both revisions (`Amend`/`Overwrite` typed confirm); agent drafts create new revisions, never clobber |
| **offline** | Room channel drop → `Offline` badge within `motion.duration.slow`; mutating controls disabled; last results labeled with capture time |
| **long-text / i18n** | ES-EC/EN strings wrap at `spacing.4`; queries truncate + full value on focus; locale dates; long partner names wrap, never clip |

**Room lifecycle:** `DRAFT` (agreement unsigned) → `ACTIVE` → `EXPIRING` (clock warning) →
`EXPIRED` (access auto-disabled) → `CLOSED` (human `Cerrar sala`). **Output lifecycle:** `proposed`
(with checks) → `PENDING` → `released` (human gate) / `rejected` → undo = `withdraw output` (new receipt).

## 7. Permission & tenant matrix

| Action | Tenant admin (party A) | Partner analyst (party B) | Auditor | Agent (API principal) |
|---|---|---|---|---|
| View rooms / jobs / audit / agreements | ✔ | ✔ (own room scope) | ✔ | ✔ read-only within grants |
| Draft jobs (`New job draft`) | ✔ | ✔ | ✖ | ✔ draft via granted tools |
| `Run job` | ✔ | ✔ (under room policy) | ✖ | ✔ permitted jobs only, sandboxed |
| `Proponer output` | ✔ | ✔ | ✖ | ✔ proposals only |
| `Liberar output` | ✔ **if not the requester** (REJECT-SELF) | ✔ **if not the requester** (own outputs) | ✖ | ✖ **never releases its own output** |
| `Invite participant` / `Firmar acuerdo` / `Renovar` / `Cerrar sala` | **human-only** | ✖ | ✖ | ✖ **never** |
| Raw-row visibility | ✖ (fail-closed for every principal) | ✖ | ✖ | ✖ |
| `Exportar auditoría` | ✔ | ✔ (own queries) | ✔ | ✖ (draft only) |

Tenant/partner rule: every route is room- and tenant-scoped; a partner sees only its own room scope.
Raw rows are blocked by policy for **all** principals — including admins (fail-closed).

## 8. AGENT CONTRACT (this screen)

- **Tools invocable here (via `POST /mcp-gateway/tools/call`):** `voyant.cleanroom.job.draft|run`
  (mockup-pinned card `voyant.cleanroom.job.run`), `voyant.cleanroom.output.propose`,
  `voyant.cleanroom.audit.read`, `voyant.cleanroom.template.instantiate`. Registry spellings are
  `[unverified]` and pinned at implementation from `GET /mcp-gateway/tools/list`. Unpermitted tools
  are **invisible** (fail-closed, `09 §1`).
- **Powers:** draft jobs from typed templates, run permitted jobs in the aggregate-only sandbox,
  compute k-anonymity checks, propose outputs with their checks, summarize agreements.
- **Limits (normative):** **REJECT-SELF** — the agent never releases its own outputs, never invites,
  signs, renews or closes (AC-AG-003): affordance hidden **and** service refuses fail-closed with a
  denial receipt. The agent never reads raw rows of either party; a job that would select raw rows is
  refused at policy evaluation with a denial receipt (`r-9148`-class `DENY · raw rows`).
- **Execution honesty:** a proposal is never rendered as a release; `PASS`/`FAIL` checks are shown
  with their ratios; a failed check shows the suppression proposal as a proposal. DENY is terminal per
  call. The UI never presents a sandbox run as a production computation.
- **Forbidden moves:** never see/set/echo credentials; never weaken a room policy; never bypass
  k-anonymity or sovereignty checks; never mark a human's approval item done on the human's behalf.
- **Receipts:** every gateway invocation returns `audit_id`; each job, query, proposal, release,
  agreement action and closure writes a receipt + lineage edge to ledger 15. Denied calls emit no
  lineage (the tool never ran) and are recorded as denial receipts. Undo = `withdraw output` /
  `reopen room` — a **new** receipt, forward-only.

## 9. API bindings (`spec-only · gap` — no clean-room backend exists)

| Mount | Routes | Status | Used by |
|---|---|---|---|
| `/v1/clean-rooms` (`spec-only · gap`) | GET `/rooms` `/rooms/{id}/jobs` `/rooms/{id}/outputs` `/rooms/{id}/audit` `/rooms/{id}/agreements` `/templates` · POST `/rooms` `/rooms/{id}/invite` `/rooms/{id}/jobs` `/jobs/{id}/run` `/jobs/{id}/output` `/outputs/{id}/release` `/outputs/{id}/reject` `/agreements/{id}/sign` `/agreements/{id}/renew` `/rooms/{id}/close` `/audit/export` | **`spec-only · gap` — designed, not built; nothing verified** | Entire screen |
| Compute sandbox | SQL/Python job execution (aggregate-only) | **`spec-only · gap`** — engine choice unpinned (infra RFP) | Region E/F |
| Monetization / billing | per-output pricing + per-room subscription | **`spec-only · gap`** — design note only (VOY-31-012) | Region J |
| MCP gateway (`live` spine) | `voyant.cleanroom.*` tools (§8) via `POST /mcp-gateway/tools/call` | `live` gateway · tool naming `[unverified]` | Agent lane tool-cards |
| Governance | `/approvals` `/audit` `/lineage` + sovereignty/DSR policy store | `live` (governance spine) | Release gate, query audit, receipts |

**Gap register (honest):**
- **No clean-room backend:** room management, the job engine, k-anonymity evaluation and release
  plumbing are `spec-only · gap` end-to-end; mockup numbers (`1 208 queries`, `k-anon 52`) are
  **illustrative** `[unverified]`.
- **k-anonymity threshold** (`umbral 50`) is a design constant `[inferred]` — per-room configurable at
  implementation; the check algorithm is `[unverified]`.
- **Monetization** is a note, not a feature: "sin cifras verificadas" (VOY-31-012).
- **Cross-org transport** (how partner jobs reach the room) is unpinned — RFP item; the spec promises
  nothing about it.

## 10. Honesty register

| Claim in UI/spec | Marker | Truth |
|---|---|---|
| Query counts, k-anonymity ratios, output shapes | `[unverified]` | Illustrative mockup data |
| `umbral 50` k-anonymity | `[inferred]` | Design constant; algorithm unverified |
| `SELECT * FROM customers → DENY · raw rows` | design law | Fail-closed raw-row rule is normative (VOY-31-003); enforcement is `spec-only · gap` |
| SQL/Python job execution | `spec-only · gap` | No job engine pinned or built |
| `expira 2027-09-12 · apagado automático` | `spec-only · gap` | Auto-disable designed, not built |
| Monetización & billing | `spec-only · gap` | Design note only — no billing figures anywhere |
| Governance receipts/approvals/lineage/sovereignty | `live` | Verified spine (2026-12-15 inventory) |
| Everything on `/v1/clean-rooms` | `spec-only · gap` | Designed surface — nothing invented as verified |

## 11. Benchmark traceability + why-we-differ

**Palantir must-clone (`08-PALANTIR-BENCHMARK.md` §8):** **#3** action-types spine (parameters →
submission criteria → execution → side effects → undo + action log) — mapped to the output-release
transition (check criteria, counterparty-read side effects, withdraw-as-new-receipt undo); **#7**
Branch → Proposal → Checks → Merge — mapped to job draft → k-anonymity checks → human release;
**#12** typed agent tool picker + confirm-before-write + citations — mapped to typed jobs + the release
gate with check citations; **#15** access grants + request-access + approvals inbox — mapped to
invite/agreement/release approval rows; **#17** check-access panel + access graph — mapped to the room
policy inspector ("who can see what": raw rows blocked for all); **#18** Audit Explorer w/ self-logged
searches — mapped to the query audit where every query receipt-links itself.

**Databricks clean-rooms class (`research/leading-systems-benchmark.md`):** §2.1 row "Clean rooms +
identity resolution | multi-party compute | **CUT (recorded)**" and the §2.1a delta — "still
commercialized by Databricks (clean rooms on OpenSharing + agentic identity resolution). Our CUT
remains OUR decision (recorded §2.1), not their absence"; their words (class) — privacy-safe
collaboration "without ever sharing raw data", SQL/Python jobs, templates. §2.2 coverage row
"Clean rooms (k-anon, aggregate-only) | Databricks clean rooms-class | gap (`spec-only · gap`) |
reintroduces the §2.1 `CUT` row as governed surface; raw rows exposed to no principal" — **this screen
is the spec of record for that row** (`21` keeps sharing/marketplace and points here via VOY-21-003).
Status: `spec-only · gap` end-to-end (§9) — we publish the governed contract first.

| Requirement ID | Screen surface | Benchmark anchor | Why we differ |
|---|---|---|---|
| VOY-31-001/006 | Rooms list + templates gallery | §2.1a "clean rooms on OpenSharing" class — `MISSING` in Voyant → `spec-only · gap` | Rooms declare data-in/data-out summaries and purpose binding on the surface |
| VOY-31-002/003 | SQL/Python jobs + results review | "without ever sharing raw data" — `MISSING` → `spec-only · gap` | Raw rows are fail-closed for **every** principal including admins, and every query is receipt-linked |
| VOY-31-004/005 | Output release gate + REJECT-SELF | §2.1 CUT row reopened as governed surface | Release is a human-only gate; the agent never releases its own outputs (UI + service) |
| VOY-31-007 | Query audit | §2.1 System tables (audit) `partial` row + §8 #18 | Both parties' queries in one receipt-linked audit — self-logging searches |
| VOY-31-008/009 | Agreements + expiry + human-only transitions | §0 dual-drive law (irreversible/secrets = human-only) | Expiry auto-disables access and every transition is labeled + receipted |
| VOY-31-011/012 | Sovereignty/DSR + monetization note | §4 exceed matrix ("EC residency + LOPDP/GDPR clocks") | Cell-level sovereignty reaches inside the room; billing is honestly `spec-only · gap` |

**Where Voyant exceeds:** forward-only receipts on every query/job/release · REJECT-SELF on output
release enforced twice · cell-level sovereignty + statutory DSR paths inside shared compute ·
human-only invite/sign/release/close labeled on the surface · k-anonymity checks shown as ratios
(unknown ≠ 0) · fail-closed raw-row law. Databricks commercializes clean rooms; Voyant governs them —
and is honest that the engine is not built yet. **Octoparse:** no row applies — web-data collection is
out of this module's scope.

## 12. Flows — J4 dual-drive + Mermaid

**(a) COMPLETE ACTION FLOWCHART** — every module action, fail-closed + human-only gates labeled:

```mermaid
flowchart TD
  A[Entry - tool-sheet or row or inbox or YACHAQ.AI chat] --> B[Abrir sala - room detail andes-retail]
  B --> C[Room policy loaded - k-anon 50 - raw rows blocked]
  A --> D[Usar template - typed job instantiated]
  D --> E[New job draft - SQL or Python - typed params]
  E --> F{Run job - permitted under room policy}
  F -->|policy deny| G[Fail-closed - denial receipt - no rows returned]
  F -->|allowed| H[Job runs - aggregate-only sandbox]
  H --> I[Ver resultados - reviewed before release]
  I --> J[Proponer output - tool-sheet Propose output - checks attached]
  J --> K[k-anon PASS 52 of 50]
  J --> L[k-anon FAIL 47 of 50 - suppression proposed]
  L --> M[Receipt write - suppression_proposed]
  K --> N{Liberar output - HUMAN ONLY - REJECT-SELF}
  N -->|agent attempts release| O[Fail-closed - denial receipt - affordance hidden]
  N -->|human rejects| P[Rechazar - reason recorded]
  P --> Q[Receipt write - output_rejected]
  N -->|human approves| R[Output released - aggregate only]
  R --> S[Receipt write - output_released to ledger 15]
  R --> T[Withdraw output - new receipt path]
  T --> U[Receipt write - output_withdrawn - forward only]
  A --> V[Query audit - both parties queries]
  V --> W[Exportar auditoría]
  W --> X[Receipt write - audit_exported]
  A --> Y[Invite participant - HUMAN ONLY]
  Y --> Z[Receipt write - participant_invited]
  A --> AA[Firmar acuerdo - tool-sheet Sign agreement - HUMAN ONLY]
  AA --> AB[Agreement active - expiry set]
  AB --> AC[Receipt write - agreement_signed]
  AC --> AD{Renovar - HUMAN ONLY}
  AD --> AE[Receipt write - agreement_renewed]
  AB --> AF[Expiry reached - access auto-disabled]
  AF --> AG[Receipt write - room_access_expired]
  A --> AH[Ver recibo - opens ledger 15]
  A --> AI[Cerrar sala - HUMAN ONLY]
  AI -->|agent| O
  AI -->|human| AJ[Room closed - jobs stopped - outputs retained]
  AJ --> AK[Receipt write - room_closed - undo = new receipt]
```

- Lane rule (J4): draft → run under policy → review → propose → **human release gate**; agreements and
  room lifecycle are human-only end to end. Every human-only gate is fail-closed: an agent-issued
  release, invite, sign or close is refused with a denial receipt (AC-AG-003).

**(b) AGENT-LANE** (YACHAQ.AI runs the mockup's overlap job and proposes an output):

```mermaid
sequenceDiagram
  participant H as Human
  participant A as YACHAQ.AI agent
  participant G as MCP gateway
  participant C as Clean Rooms UI
  participant R as Receipts ledger
  H->>A: Corre el job de overlap en andes-retail y prepárame el output
  A->>G: voyant.cleanroom.job.run job-311
  G->>C: aggregate-only sandbox under room policy
  C-->>G: 6 aggregate rows - 0 raw rows - k-anon 52 PASS
  G-->>A: result + checks + audit_id
  A->>C: propose out-88 with checks - flag out-89 k-anon 47 FAIL
  A->>R: RECEIPT output proposed - human release required
  Note over A,H: REJECT-SELF — the agent cannot release its own output
  H->>C: Liberar output out-88 - human gate
  C->>R: output_released receipt - undo = withdraw as new receipt
```

**(c) HUMAN-LANE** (parity: same job schema + receipts, actor differs):

```mermaid
sequenceDiagram
  participant H as Human
  participant C as Clean Rooms UI
  participant P as Room policy engine
  participant R as Receipts ledger
  H->>C: Invite participant - partner-c - HUMAN ONLY
  C->>P: invitation + purpose binding drafted
  H->>C: Firmar acuerdo - partner-c
  C->>P: agreement active - expiry set - room leaves DRAFT
  H->>C: Run job cohort_churn - then Ver resultados
  C->>P: policy evaluation - aggregate-only - sovereignty cells excluded
  H->>C: Liberar output - human-only gate
  C->>R: agreement_signed + output_released receipts - undo = new receipt
```

## 13. Accessibility (WCAG 2.2 AA · EN 301 549)

- Focus ring: `border.width.focus-ring` (2px) `theme.light.border-focus` + 2px offset (2.4.7); room rows,
  job rows, release rows, agreements and inspector fields reachable in §3 order.
- Color never the only signal (1.4.1): k-anonymity outcomes are text + ratio (`52 de umbral 50 · PASS`),
  states are words (`ACTIVE`/`EXPIRING`/`DRAFT`), `human-only` / `REJECT-SELF` notes are textual.
- Contrast: `theme.light.text-primary` on `theme.light.surface-card` (AA); brand via `theme.light.brand-text`.
- Live regions: job results and release decisions announce via `aria-live="polite"`; deny/fail-closed
  outcomes use `role="alert"` when blocking.
- Query text truncates with full value on focus (title + aria-label); audit rows expose the receipt id
  to screen readers as "recibo r-9150".
- Icon-only controls carry aria-labels (`Inbox`, `YACHAQ.AI`, pane-collapses); per-row actions carry
  scoped labels (`Liberar output out-88`).
- Motion: `motion.duration.*`; `prefers-reduced-motion: reduce` → `motion.duration.reduced` (2.3.3).
- Targets ≥24×24 CSS px (2.5.8); errors state cause + next action inline (3.3.1/3.3.3); blocked raw-row
  results read "bloqueado por política", never an empty table that implies zero rows.

## 14. Telemetry + acceptance criteria

Telemetry (to `/alerting` + audit): `cleanroom.room_opened`, `cleanroom.job_drafted`,
`cleanroom.job_run`, `cleanroom.job_denied`, `cleanroom.result_viewed`, `cleanroom.output_proposed`,
`cleanroom.output_check_failed`, `cleanroom.output_released`, `cleanroom.output_rejected`,
`cleanroom.output_withdrawn`, `cleanroom.template_instantiated`, `cleanroom.query_audited`,
`cleanroom.audit_exported`, `cleanroom.participant_invited`, `cleanroom.agreement_signed`,
`cleanroom.agreement_renewed`, `cleanroom.room_expired`, `cleanroom.room_closed`,
`cleanroom.policy_denied`. Every event carries tenant, room id, actor (user/agent/party), `audit_id`.

| AC | Statement |
|---|---|
| AC-31-001 | The rooms list renders participants, purpose, data-in/data-out summaries and status with `Abrir sala` per room; `EXPIRING` shows the expiry date as text. |
| AC-31-002 | Jobs render typed rows (`SQL`/`Python`) with author (party or `acme-prod · agente`), state and receipts; `Run job` executes under room policy for either party. |
| AC-31-003 | `Ver resultados` shows aggregates only; any raw-row request renders `DENY · raw rows` with a denial receipt and returns no data (fail-closed for every principal). |
| AC-31-004 | The release review shows per-output checks (`k-anon 52 de umbral 50 · PASS` / `47 · FAIL`) and `Liberar output` is the human-only gate. |
| AC-31-005 | REJECT-SELF holds twice for release: the `Liberar output` affordance is hidden for the requester-agent and the service refuses fail-closed with a denial receipt (AC-AG-003). |
| AC-31-006 | `Usar template` instantiates a predefined job with typed parameters and no row access; templates never bypass room policy. |
| AC-31-007 | The query audit lists every query both parties ran with its receipt id and output class; `Exportar auditoría` writes an `audit_exported` receipt. |
| AC-31-008 | Agreements show signature state and expiry; expiry auto-disables room access and writes a `room_access_expired` receipt. |
| AC-31-009 | `Invite participant`, `Firmar acuerdo`, `Renovar` and `Cerrar sala` are human-only; agent attempts return denial receipts and the affordances stay hidden. |
| AC-31-010 | Every write emits a receipt to ledger 15 (jobs, queries, proposals, releases, agreements) and undo is a new forward-only receipt (`withdraw output`, `reopen room`). |
| AC-31-011 | Sovereignty-blocked cells are excluded from jobs and outputs with a visible marker, and DSR/erasure paths reach room data through 09 with statutory clocks. |
| AC-31-012 | The monetization card renders `spec-only · gap` verbatim and no billing figure is displayed as verified anywhere on the screen. |
