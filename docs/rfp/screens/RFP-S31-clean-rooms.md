# RFP-S31 — Clean Rooms

**Chapter ID:** VOYANT-RFP-S31-2026-12-16 · **Bound spec (normative annex):**
`docs/design/screens/31-clean-rooms.md` · **Bound mockup:**
`docs/design/mockups/31-clean-rooms.html` · **Pillar:** RFP-SCOPE §1 Pillar 8 — Verticals B (Clean
rooms 31: k-anonymity + raw-rows-never-leave + human-only output release, DP privacy-budget
vocabulary, approval-based analyses as default, template security scans) · **Package/milestone:**
PKG-V6 Collab + Notebooks vertical · M6 (RFP-00 §5).
**Status:** `draft · pending user approval gate` (RFP-00 §7) · **Compliance:** ISO/IEC/IEEE 29148:2018
· **Laws:** VOY-EXC-LAW-01/02 · VOY-UIUX-D-01 dual-drive · VOY-UIUX-D-02 LLM-agnostic · fail-closed ·
receipts or it did not happen · honesty markers permanent. IDs agree with the annex (RFP-00 §0).

---

## §1 Scope binding

**Owns (per adjudication `docs/design/research/2026-12-16-overlap-adjudication.md` O-33 creation owner
+ k-anonymity release).** **Clean-room creation is owned exclusively by this screen** — one room
store, one k-anonymity default (`umbral 50 · supresión automática bajo umbral`), one creation dialog
(VOY-31-001). Screen 21 shows a **read-only guarantee card + deep link** to this spec (VOY-21-003) —
never a second creation control. This screen also owns the **k-anonymity output-release gate**
(VOY-31-004): proposed outputs carry their check results (`k-anon 52 de umbral 50 · PASS` / `47 ·
FAIL`) and only aggregates that pass k-anonymity and policy checks may leave. The release queues in
14 as a **`data_release`**-class item (`spec-only · gap` until the enum ships; interim rule per
adjudication §5: the item renders `action_execution` + a visible `tipo pendiente` honesty chip, never
silently mis-typed) — the same class shared with 25's gold-label/schema releases.

**Deep links instead of duplicates.** 21 = read-only guarantee card (O-33) + governed export
contract (O-31) · 14 = sole approval queue (`data_release` class) · 15 = receipts ledger · 09 =
sovereignty/DSR policy store (cell-level sovereignty reaches inside the room; DSR/erasure paths
reach room data through 09) · 25 = co-owner of `data_release` items (gold-label/schema).

## §2 Functional requirements

| RFP ID | Obligation (shall) | VOY-* | AC-* | Mockup element | Competitive evidence |
|---|---|---|---|---|---|
| RFP-S31-001 | The rooms list shall render participants, purpose, data-in/data-out summaries and status (`ACTIVE`/`EXPIRING`/`DRAFT`) | VOY-31-001 | AC-31-001 | 31 · region D · Rooms rows + `Abrir sala` | benchmark §2.1a "clean rooms on OpenSharing" class **MISSING** in Voyant → governed surface here · CR6 |
| RFP-S31-002 | Collaboration jobs shall be typed (`SQL`/`Python`), runnable by either party under room policy, and stored with author + receipts | VOY-31-002 | AC-31-002 | 31 · region E · jobs table + `Run job` | register §4 CR6 verdict (Databricks clean-room class) — "without ever sharing raw data" |
| RFP-S31-003 | Job results shall be reviewable before release and **raw rows shall never leave** (fail-closed for every principal, including admins) | VOY-31-003 | AC-31-003 | 31 · region E · `Ver resultados` + `DENY · raw rows` audit row | CR6 (register §4: "k-anonymity release wins") · register §1.1 fail-closed row |
| RFP-S31-004 | The output-release review shall be a **human-only gate** showing k-anonymity/policy check results per proposed output | VOY-31-004 | AC-31-004 | 31 · region F · Output release review + `Liberar output` | CR6 ("Databricks clean rooms gate CODE not OUTPUT — k-anonymity release wins") |
| RFP-S31-005 | The agent shall never release its own outputs (REJECT-SELF) — affordance hidden **and** service fail-closed with a denial receipt | VOY-31-005 | AC-31-005 | 31 · region F/K · REJECT-SELF note | register §1.1 REJECT-SELF row (CR3 · CR5 — "no vendor hides the affordance or denies self-approval anywhere") |
| RFP-S31-006 | A templates gallery shall offer predefined jobs with typed parameters and no row access | VOY-31-006 | AC-31-006 | 31 · region G · template chips + `Usar template` | register §4.2 "Clean-room policy vocabulary: DP budgets, template security scans" (Snowflake) · V6 Snowflake clean-room collaboration |
| RFP-S31-007 | The query audit shall list every query both parties ran with receipt links and `Exportar auditoría` | VOY-31-007 | AC-31-007 | 31 · region H · Query audit + `Exportar auditoría` | 08 §8 must-clone #18 self-logged searches (CLONE) · register §4.2 permission-filtered audit views |
| RFP-S31-008 | Participation agreements shall be purpose-bound with expiry; expiry shall auto-disable access | VOY-31-008 | AC-31-008 | 31 · region I · Agreements rows + `expira 2027-01-15` | 08 §8 must-clone #15 access grants + request-access + approvals inbox |
| RFP-S31-009 | Invite, agreement sign/renew and room close shall be **human-only** transitions | VOY-31-009 | AC-31-009 | 31 · regions I/K · `Firmar acuerdo` / `Renovar` / `Cerrar sala` | register §1.5 human-only typed-confirm row (CR5) · VOY-UIUX-D-01 (irreversible/secrets = human-only) |
| RFP-S31-010 | Every write shall emit a receipt to the shared ledger (15); undo shall be a new receipt | VOY-31-010 | AC-31-010 | 31 · region K · `Ver recibo` + receipt chain `r-9150…` | register §1.1 receipts + forward-only undo row (CR2 · CR3) · RFP-NF-002 |
| RFP-S31-011 | Cell-level sovereignty shall apply inside the room: sovereignty-blocked cells are excluded from jobs and outputs, and DSR/erasure paths reach room data | VOY-31-011 | AC-31-011 | 31 · region K · room policy (`sovereignty EC bloqueada en exports`) | exceeds §1.1 sovereignty + statutory DSR clocks row (CR7 · benchmark §2.2) |
| RFP-S31-012 | Monetization/billing shall render as a `spec-only · gap` design note only — no billing figure presented as verified | VOY-31-012 | AC-31-012 | 31 · region J · Monetización card (`sin cifras verificadas`) | RFP-00 §6 honest-gaps register + honesty law (RFP-00 §1.7) — no vendor billing claim is ours |
| RFP-S31-013 | Rooms/jobs/outputs shall speak the DP privacy-budget vocabulary (ε/δ budget, spend per job, remaining budget); budget exhaustion shall fail-close further jobs | VOY-31-013 | AC-31-013 | 31 · region K · `dp budget ε 2.0 · δ 1e-5 · gastado 0.4 · queda 1.6` | register §4.2 "Clean-room policy vocabulary: DP budgets" (Snowflake) — ADOPT · V6 Snowflake clean-room DP |
| RFP-S31-014 | Templates shall pass a template security scan before instantiation: unsafe patterns are blocked and the scan verdict renders on the template row | VOY-31-014 | AC-31-014 | 31 · region G · `scan: PASS` / `scan: BLOCKED` verdict | register §4.2 "template security scans" (Snowflake) — ADOPT |
| RFP-S31-015 | Approval-based analyses shall be the default (every job approval-gated) and the OUTPUT release gate shall be ours (k-anonymity + human release); copy comparing vendors shall state their gate is code review, not output review | VOY-31-015 | AC-31-015 | 31 · regions E/F · job gate + release gate | CR6 (Databricks clean rooms gate CODE, not OUTPUT — "their gate is code-review not output-review") |
| RFP-S31-016 | The rooms list shall carry `Invited` / `Joined` / `Created` lifecycle tabs with honest per-tab empty states | VOY-31-016 | AC-31-016 | 31 · region D · lifecycle tabs | V6 Snowflake clean-room lifecycle (adoption row, `competitive/vendor/snowflake-platform.md`) |

## §3 HITL gates

Human-only verbs; checked adjudication §3 G-01…G-16 — no G-row assigns 31 a dedicated gate beyond
the global AC-AG-003 law; the queue class comes from the §5 enum extension:

| Gate | Human-only verb (solo humano) | REJECT-SELF site (×2) | Queue type (14) | Ruling source |
|---|---|---|---|---|
| Output release | `Liberar output` (region F) — human-only release of the aggregate | UI: hidden for the requester-agent · service: refused fail-closed + denial receipt | **`data_release`** (`spec-only · gap` per adjudication §5; interim `action_execution` + visible `tipo pendiente` chip — never silently mis-typed) | VOY-31-004/005 · adjudication §5 enum extension (shared with 25) |
| Invite | `Invite participant` send (tool-sheet) | agent drafts invitations; sending is human-only | none — `participant_invited` receipt | VOY-31-009 |
| Agreement | `Firmar acuerdo` / `Renovar` | agent never signs or renews | none — direct human action + receipts | VOY-31-009 |
| Room close | `Cerrar sala` (region K) | agent never closes | none — undo = `reopen room` new receipt | VOY-31-009 |
| Job run approval | job runs are approval-gated by default | agent runs only permitted jobs in the aggregate-only sandbox | `action_execution` per approved job run | VOY-31-015 |
| Raw rows | no verb exists — raw-row access is denied to every principal | fail-closed policy denial (`DENY · raw rows`, e.g. `r-9148`) | — | VOY-31-003 |

FAIL rows show the agent's suppression proposal (`supresión 1 fila`) as a **proposal**, never as an
applied change (annex §5). Timeout → `expired` receipt; nothing auto-releases.

## §4 Dual-drive + honesty obligations

**Both lanes (VOY-UIUX-D-01).** Agent lane: drafts SQL/Python jobs from typed templates, runs
permitted jobs in the aggregate-only sandbox, computes k-anonymity checks, proposes outputs with
their checks, summarizes agreements — never releases its own outputs, never invites/signs/renews/
closes, never reads raw rows. Human lane: the same artifacts plus the human-only power set (release,
invite, sign, renew, close). Both lanes write the same receipt shape into ledger 15; undo =
`withdraw output` / `reopen room` — a new receipt. Zero model-brand strings (VOY-UIUX-D-02).

**Gap markers that MUST render verbatim** (RFP-00 §1.7; cleared only by the RFP-04 honesty audit):

| Marker (verbatim) | Where it renders | Truth basis |
|---|---|---|
| `spec-only · gap` (whole `/v1/clean-rooms` plane: room management, job engine, k-anonymity evaluation, release plumbing, clean-room engine) | every module region + inspector | annex §9: **no clean-room backend** — designed, not built; register §2.2 coverage row |
| `spec-only · gap` (compute sandbox engine choice unpinned) | regions E/F | annex §9 — infra RFP item |
| `spec-only · gap` (monetization/billing — `sin cifras verificadas`) | region J | annex §10 · VOY-31-012 — design note only |
| `[inferred]` on k-anonymity `umbral 50` (design constant; per-room configurable; algorithm `[unverified]`) | region K room policy | annex §9 gap register |
| `[unverified]` on counts/ratios (`1 208 queries`, `k-anon 52`) | regions C/F/H | annex §10 — illustrative mockup data |
| `spec-only · gap` on `expira … · apagado automático` (auto-disable designed, not built) | region I | annex §10 |
| `spec-only · gap` on Invited/Joined/Created tabs, DP-budget fields, scan verdicts until the mockup pass lands | regions D/G/K | annex §4 note (mockup predates the adoption rows) |

`[unverified]`/`[inferred]` are never the sole basis of a §2 row.

## §5 Screen-specific non-functional rows

| RFP ID | Non-functional obligation (shall) | Binding | Verification / evidence |
|---|---|---|---|
| RFP-S31-017 | **Raw rows shall never leave the room** — fail-closed for every principal including admins; any raw-row request returns `DENY · raw rows` with a denial receipt and no data, and blocked results read "bloqueado por política", never an empty table implying zero rows | VOY-31-003 / AC-31-003 | CR6 ("without ever sharing raw data" + our fail-closed law) · register §1.1 fail-closed row |
| RFP-S31-018 | k-anonymity checks SHALL render as ratios with unknown ≠ 0 (an unmeasured check renders `UNKNOWN`, never `PASS`), and a job exceeding the remaining DP budget SHALL be refused with a denial receipt — never a silent epsilon overspend | VOY-31-013 / AC-31-013 · N-02 (09 §8, cited) | register §4.2 DP-budget row (Snowflake) · V6 Snowflake clean-room DP |
| RFP-S31-019 | All 31 routes SHALL be room- and tenant-scoped (`X-Tenant-ID` bound to JWT; mismatch 403) — a partner sees only its own room scope — and permission-filtered views SHALL never leak existence of unauthorized rooms | RFP-NF-008 · annex §7 tenant/partner rule | 13/09 specs · register §1.2 Palantir-match row |
| RFP-S31-020 | Degraded behavior SHALL fail closed: job runs and output release denied without policy verdicts; the raw-row block stays enforced in every degraded state | VOY-31-011/012 / AC-31-011 · RFP-NF-001 | annex §6 state matrix · CR3/CR5 fail-closed evidence |

## §6 Out of scope / owned elsewhere (O-row deep links — never a second state machine)

- **O-33** — clean-room creation is **this screen's exclusive ownership**; 21 renders a read-only
  guarantee card + deep link (VOY-21-003). No second room store, no second k-anon default.
- **O-31** — governed outbound export (masking + expiry + usage audit) = **21**'s contract; 31's
  `Exportar auditoría` and any released artifact route through it — the shared executor is
  `spec-only · gap` and named once (21).
- **14 (O-11)** — the sole approval queue: `data_release`-class release items live there; 31 renders
  `PENDING` chips + deep links.
- **25** — co-owner of `data_release` items for gold-label/schema releases; 31's release gate is
  output-content review (k-anonymity + human release), never a doc-processing surface.
- **09** — sovereignty/DSR policy store; DSR/erasure paths reach room data through 09 with statutory
  clocks (VOY-31-011) — 31 runs no clocks of its own.
- **O-23 / 19** — scheduler authority: nothing on this screen implies a firing schedule.

## §7 Traceability completeness

Programmatic count of distinct `VOY-31-*` IDs in the annex (2026-12-16): **16** —
`VOY-31-001 … VOY-31-016` (each with its `AC-31-*` twin, 16 of 16).

**All 16 covered** (RFP-S31-001…016 bind VOY-31-001…016 one-to-one; zero uncovered). §5 NF rows bind
to VOY-*/AC-* or RFP-NF-* IDs; no §2 row lacks a VOY-* binding and no obligation with a missing
binding ID was added to §2.
