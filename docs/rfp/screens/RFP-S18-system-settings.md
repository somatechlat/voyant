# RFP-S18 — System Settings

**Chapter ID:** RFP-S18 · 2026-12-16 · **Status:** `draft · pending user approval gate` (RFP-00 §7)
**Bound spec (normative annex):** `docs/design/screens/18-system-settings.md`
**Bound mockup (visual contract):** `docs/design/mockups/18-system-settings.html`
**Pillar:** RFP-SCOPE §1 · Pillar 6 — Governance & admin · platform config
**PKG/M milestone:** RFP-00 §5 · M5 — PKG-X
**Compliance:** ISO/IEC/IEEE 29148:2018 (shall-style · verifiable · traceable) · annex: ISO 9241-11/210 · ISO/IEC 25010:2023 · WCAG 2.2 AA
**Laws binding this chapter:** VOY-EXC-LAW-01 (features copied, CODE never) · VOY-UIUX-D-01 dual-drive · VOY-UIUX-D-02 zero model-brand strings ("LLM (configurable, System Settings)") · fail-closed · receipts-or-it-did-not-happen · honesty markers permanent (RFP-NF-012)

---

## §1 Scope binding

**Owns (adjudication `research/2026-12-16-overlap-adjudication.md`):**

- **O-18 — LLM configuration as configuration.** The model is **config, never UI**: provider,
  model-id, base URL, temperature, max tokens and fallback are plain configuration values with
  receipts — zero model-brand strings on any surface (VOY-UIUX-D-02).
- **O-19 — feature-flag write owner.** This screen is the SOLE owner of feature-flag writes; `12`
  renders them read-only and never writes.
- **O-22 — the ONE key-rotation rule.** Platform API-key rotation requires step-up re-auth; the same
  single rule governs personal keys (`16`) and integration/sensor keys (`12`).
- **G-01 — demoted freeze claim.** `role = System` governs **config**, NOT emergency freeze: `Freeze
  all` is a **launcher of the ONE freeze command id owned by `01`** (O-01 — no state machine of its
  own). Freeze authority is the **tenant admin** (G-16). The single confirm phrase is
  `FREEZE <tenant-id>` — see §3.
- **G-08 — judge-pin config write.** The judge pin is pinned to the eval gate; any pin change is an
  **18 config write by `role = System` with its own receipt** — it is never a 14 queue item (an agent
  may not choose its judge). G-08 also binds spend-aggregation honesty: `audit of use` links a
  token-spend ledger that is `spec-only · gap` and the UI never claims spend is "protected" — see §4.
- **T-01 honesty correction (do not repeat):** `/ml` + `/features` routers **ARE** live
  (`apps/core/api.py:80,91`); no chapter may repeat the wrong "no model-registry/serving route is
  mounted" claim.

**Deep-links instead of owning:** the freeze **execution** is **01** (O-01, one server-side
transaction); budget alarms and spend ledgers are **12/24** (O-07/O-09); personal keys are **16**;
integration/sensor keys are **12**; the eval harness (CRUCIBLE runs) is **26** — this screen pins the
judge, never executes the evals; the audit explorer is **09-02** (O-14).

**Live spine (annex §10, verified 2026-12-15):** governance quotas (`/governance/quotas/*`) `live` ·
`/admin/governance` (`/quotas` `/policies` `/contracts`) `live` · alerting routes `live` (budget alarms
ride them but **block nothing** — by design; the enforcement half of 12 gap G9 went **live
2026-12-16** at dispatch: `apps/agent_ops/limits_gate.py::evaluate_limits` DENY's over-quota
dispatches fail-closed with a DENIAL receipt, PLAN-M3-03). Config write endpoints beyond quota tier setting and the
freeze endpoint are not verified — see §4.

## §2 Functional requirements

| RFP ID | Obligation (shall) | VOY-* | AC-* | Mockup element | Competitive evidence |
|---|---|---|---|---|---|
| RFP-S18-001 | The screen shall be editable only by humans with `role = System`; every other principal receives a hard denial card (reason + request id) — never an editable or empty settings view | VOY-UIUX-F-18-01 | AC-18-001 | 18 · shell · hard denial card (reason + request id) for non-System principals | register §1.2 "LLM config-as-config" — 18 is the audited config surface (CR2 "uncontested white space"); `08 §5` AIP + developer platform admin — SIMPLIFY |
| RFP-S18-002 | The LLM configuration card shall expose provider, model-id, base URL, temperature, max tokens and fallback as plain **configuration values**; the model is configuration, never UI, and no surface carries a model-branding string | VOY-UIUX-F-18-02 | AC-18-002 | 18 · E · `LLM configuration · agnostic by design` (`provider=org-config`, `temperature`, `max tokens`, `fallback`) | register §1.2 LLM config-as-config — neither vendor ships LLM config or config receipts; law VOY-UIUX-D-02 (zero model branding); T-01: `/ml` `/features` routers live — nothing to repeat from the wrong claim |
| RFP-S18-003 | Platform API keys shall be human-only (masked in every state, rotatable, never delivered to any agent principal in any payload), and the judge model shall render `pinned · CRUCIBLE eval gate` with no casual edit affordance — a pin change is an 18 config write under `role = System` with its own receipt | VOY-UIUX-F-18-03 | AC-18-003, AC-18-004 | 18 · F · `Keys & judge · human-only` (`judge model` · `key: •••• human-only`) | register §1.5 "Eval-gated deployment" — CRUCIBLE FAIL blocks deploy for BOTH lanes (verified absence of hard gates in Palantir/Databricks); register §1.2 "an agent may not choose its judge" |
| RFP-S18-004 | The platform card shall render tenancy, default quota, retention and sovereignty settings with their change receipts (before/after) | VOY-UIUX-F-18-04 | AC-18-005 | 18 · G · platform card (`tenancy`, `default quota`, `retention`, sovereignty) | `08 §5` AIP + developer platform (serving/admin) — SIMPLIFY: sovereignty + retention shown beside quotas as first-class values with receipts; register §1.1 sovereignty + statutory DSR clocks |
| RFP-S18-005 | Feature flags shall be toggled only by `role = System`, each toggle receipted and honestly labeled (off renders `off`); this screen is the sole feature-flag write owner (O-19) and `12` renders flags read-only | VOY-UIUX-F-18-05 | AC-18-006 | 18 · H · feature-flag toggles (honest `on`/`off` chips) | register §1.2 LLM config-as-config (audited config surface, receipts) · `08 §8 #3` action types spine + undo — CLONE+AGENTIC |
| RFP-S18-006 | `Freeze all` shall be a **launcher of the ONE freeze command id owned by `01`** (O-01 — no state machine of its own): it opens the single confirm phrase `FREEZE <tenant-id>` (G-01), shows the cascade preview, and the freeze is reversed by `Lift freeze`; freeze authority is the tenant admin (G-16) | VOY-UIUX-F-18-06 | AC-18-007 | 18 · I · Danger zone (`Freeze all agents` · `Freeze all (01/12) · segundos · reversible`) | register §1.5 human-only typed-confirm + fail-closed (CR5); register §1.2 — freeze is reversible, typed-confirmed, receipted, agent-proof (never an agent affordance) |
| RFP-S18-007 | Every configuration change shall write one receipt (actor, change type, before/after, config hash); rollback shall be undo — itself a new receipt whose original is never edited or deleted | VOY-UIUX-F-18-07 | AC-18-008 | 18 · inspector audit panel (`Audit` · rollback) | register §1.2 "LLM config-as-config" receipts row (CR2); `08 §8 #3` — every toggle a governed write with before/after + config hash |
| RFP-S18-008 | Agents shall read non-secret configuration and never write it; a write attempt shall return DENY fail-closed with a denial receipt, and agent drafts apply only via human action (REJECT-SELF) | VOY-UIUX-F-18-08 | AC-18-009 | 18 · agent draft items (`pending-approval`) + DENY states | register §1.1 REJECT-SELF (enforced twice) · CR3 (HITL around Palantir "Requires AI Review") |
| RFP-S18-009 | Fail-closed and tenant-binding states shall render per §6 with no optimistic configuration rows | VOY-UIUX-F-18-09 | AC-18-010 | 18 · shell · fail-closed banner + disabled controls with explicit reason | register §1.1 fail-closed default — DENY (deny-overrides), nothing optimistic-rendered (CR3 · CR5) |
| RFP-S18-010 | Platform API-key rotation shall require **step-up re-auth** — the ONE rotation rule shared by every key surface (platform keys here · personal keys `16` · integration/sensor keys `12`, O-22) | VOY-UIUX-F-18-10 | AC-18-011 | 18 · F · `[refresh Rotate]` (step-up dialog) | CR2 key-handling parity (masked-at-rest + rotation) with our single-rule delta across all three key surfaces |

## §3 HITL gates

| G-row | Gate | Human-only verb | REJECT-SELF site | Queue type |
|---|---|---|---|---|
| G-01 · G-16 | `Freeze all` is a **launcher** of the ONE freeze command id owned by `01` (O-01) — never a local state machine. The single typed confirm phrase is exactly `FREEZE <tenant-id>` (one phrase, no variants). Freeze authority = tenant admin; `role = System` governs config, NOT emergency freeze. The cascade preview shows affected agents; `Lift freeze` reverses | `[block Freeze all agents]` → typed `FREEZE <tenant-id>` | freeze is never an agent affordance at all (nothing to approve — it is refused) | `action_execution` (live enum) for the freeze receipt; execution transaction belongs to `01` (AC-01-003, one server-side transaction) |
| G-08 | Judge-pin config write: any change of the pinned judge is performed by `role = System` as an **18 config write with its own receipt** — it is never a 14 queue item and never an agent choice ("an agent may not choose its judge") | judge-pin change (admin verb, not a button) | n/a — no agent principal can reach the write path; service DENY + denial receipt if attempted | n/a (config write + receipt in 15; NOT `action_execution`, NOT 14) |
| O-22 | Platform key rotation gates behind **step-up re-auth** (the ONE rotation rule with `16` and `12`); the key is masked in every state and the new value is delivered once to the human operator only | `[refresh Rotate]` | requester never sees `Rotate`/the value (AC-18-003 · N-11) | `action_execution` (rotation receipt) |
| AC-18-009 | Agent write attempts return DENY fail-closed with a denial receipt and no optimistic state; agent drafts render `pending-approval` and apply only via human action | `Apply`/`Save` | `Apply` hidden for the requesting agent principal + service DENY (AC-AG-003) | `action_execution` (draft path) |
| T-05 (standing) | The self-approval API guard is a REQUIRED fix — never claimed "enforced API-side"; multi-approver is NOT functional (`required_approvers_count = 1`) and shall never display as functional | all confirms above | as above | as above |

## §4 Dual-drive + honesty obligations

| # | Obligation | Agent lane | Human lane | Marker / citation |
|---|---|---|---|---|
| 1 | Both lanes address the SAME config surface with the identical receipt shape | reads non-secret config; drafts proposals only | writes under `role = System` | VOY-UIUX-D-01 · AC-18-008 |
| 2 | Freeze is a launcher, never a state machine | never | `FREEZE <tenant-id>` + `Lift freeze` | `spec-only` orchestration (`01`): the typed-confirmation contract is designed; execution wiring is pinned at implementation (annex §10 gap) |
| 3 | Freeze-all endpoint | never | one server-side transaction (`01` AC-01-003) | `[unverified]` — design-traced but no verified route |
| 4 | Spend honesty (G8) | never claims spend is protected | `audit of use` links the token-spend ledger | **`spec-only · gap` (G8)** — spend aggregation unimplemented; budget alarms are UI-spec and block nothing (**enforcement half of G9 RESOLVED 2026-12-16**, PLAN-M3-03: over-budget dispatch is DENY'd fail-closed with a DENIAL receipt by `apps/agent_ops/limits_gate.py::evaluate_limits` at `apps/mcp/gateway.py::invoke_tool`, tests `tests/agent_ops/test_limits_gate.py::TestSpendLimits`); the budget link renders the *quota* truth it has and labels the rest `spec-only · gap` — never "protected" |
| 5 | Judge pinning mechanics | never touches the pin | `pinned · CRUCIBLE eval gate` | pin mechanics are `spec-only · gap` (`CRUCIBLE` is the eval-gate harness); display + change receipt are the contract, harness runs are `26` |
| 6 | Key display-once rotation | never sees any value | masked + show-once | assumes an unverified rotation route shape — masking and display-once pinned at implementation |
| 7 | Router honesty (T-01) | — | — | `/ml` + `/features` routers ARE live (`apps/core/api.py:80,91`) — the wrong "not mounted" claim is banned from every chapter |
| 8 | Multi-approver | never shown as functional | never shown as functional | T-05/G-04 — `required_approvers_count = 1`; multi-approver display is forbidden |
| 9 | Honest rendering of config state | never fabricates a value | same | `unavailable` for unfetched config · `off` renders `off` · N-02 (`unknown ≠ 0`, `stale ≠ green`) |

## §5 Non-functional rows (IDs continue the chapter sequence)

| RFP ID | Non-functional obligation (shall) | Binding / evidence |
|---|---|---|
| RFP-S18-011 | Every config write shall carry actor, change type, before/after and a config hash in its receipt; rollback writes the inverse receipt (forward-only book) | AC-18-008 · N-05/N-06 (audit completeness) · O-13 (15's contract) |
| RFP-S18-012 | No agent-facing surface (UI, transcript, tool payload, telemetry) shall ever render a platform API key, secret or the judge key material | AC-18-003 · N-11 · RFP-NF-004 |
| RFP-S18-013 | No surface (UI, transcript, telemetry) shall carry a model-branding string; every LLM-dependent label reads "LLM (configurable, System Settings)" | AC-18-002 · VOY-UIUX-D-02 · RFP-NF-005 |
| RFP-S18-014 | A policy-store outage shall render the fail-closed banner and disable `Save`, toggles, `rotate` and `Freeze all` with an explicit reason — no optimistic configuration rows | AC-18-010 · N-01 · RFP-NF-001 |
| RFP-S18-015 | Every console action shall have a CLI verb and an agent (MCP) verb — except freeze execution and key rotation, which stay human-only (D-01 §5) | RFP-NF-009 · VOY-UIUX-D-01 |
| RFP-S18-016 | The screen shall meet WCAG 2.2 AA: the hard denial card receives focus with its reason readable; the FREEZE confirm is a `role="dialog"` with focus trap + `Esc`; live regions announce config receipts | RFP-NF-006 · annex §13 |

## §6 Out of scope / owned elsewhere (O-row deep links)

| Capability | Owner (deep link) | This chapter shows |
|---|---|---|
| Freeze execution (the ONE freeze command id) | 01 (O-01 · AC-01-003) | launcher + confirm phrase + cascade preview only |
| Feature flags (read-only rendering) | 12 reads · this screen writes (O-19) | the write surface is here and nowhere else |
| Token-spend ledger + budget alarms | 12 / 24 (O-07 · O-09 · G-08) | `audit of use` deep link + honest `spec-only · gap` label |
| Personal API keys | 16 (O-22 shared step-up rule) | never rendered here |
| Integration / sensor keys | 12 (O-22 shared step-up rule) | never rendered here |
| CRUCIBLE eval execution | 26 | the pin is configured here, the evals run there |
| Audit explorer | 09-02 (O-14) | `Audit` deep links to the same ledger |

## §7 Traceability completeness

Programmatic count of the annex's screen-requirement IDs —
`grep -oE 'VOY-UIUX-F-18-[0-9]+' docs/design/screens/18-system-settings.md | sort -u | wc -l` → **10**.
**All 10 covered (VOY-UIUX-F-18-01 … VOY-UIUX-F-18-10; zero uncovered)** — rows RFP-S18-001…010 map
1:1 in order. The annex's remaining `VOY-*` tokens are cross-references (`VOY-UIUX-D-01`/`D-02` laws ·
`VOY-DESIGN-10` parent doc · the `VOY-UIUX-F-18-` scheme header), not screen requirement IDs.
AC bindings: the annex AC table binds AC-18-001…011 and every one is carried (001→row 001 ·
002→row 002 · 003/004→row 003 · 005→row 004 · 006→row 005 · 007→row 006 · 008→row 007 · 009→row 008 ·
010→row 009 · 011→row 010). Flags for the REPORT (never chapter rows): the freeze endpoint is
`[unverified]` (design-traced `01` AC-01-003); judge-pinning mechanics are `spec-only · gap`;
token-spend aggregation is `spec-only · gap` (G8) and budget alarms block nothing (12 gap G9 —
blocking half **RESOLVED 2026-12-16** at dispatch, PLAN-M3-03: `apps/agent_ops/limits_gate.py::
evaluate_limits`; alarms stay non-enforcing by design); key
display-once rotation assumes an unverified route shape; the mockup's FREEZE confirm copy is
normalized to the single phrase `FREEZE <tenant-id>`.
