# RFP-S12 — Admin & Settings (Tenancy, Quotas) + Model & Cost Ops

**Chapter ID:** VOYANT-RFP-S12-2026-12-16 · `RFP-S12-001…-021`
**Bound spec (normative annex, detail of record):** `docs/design/screens/12-admin-settings.md` — VOY-UIUX-F-12-01…-15 · AC-12-001…-015
**Bound mockup (visual contract):** `docs/design/mockups/12-admin-settings.html` (Spanish UI canonical)
**Pillar (RFP-SCOPE §1):** Pillar 6 — Governance & admin (quotas, budgets, tenancy, Model & Cost Ops)
**PKG/M milestone (RFP-00 §5):** M5 · screens 11 · 12 · 16 · 17 · 18 · 21 (build/analysis + governed export group)

Normative parents: `2026-12-16-RFP-00-MASTER.md` §1–§4 · `2026-12-16-overlap-adjudication.md` (O-09/O-10 ownership, G-04/G-14 rulings) · `2026-12-16-exceeds-register.md` · `2026-12-16-RFP-SCOPE-APPROVED.md`. Where this chapter and the annex state the same obligation, the IDs agree; the annex carries the full text and this chapter carries the verifiable shall-row.

---

## §1 Scope binding (what screen 12 owns per adjudication; what it deep-links instead)

**Owns (single-owner rows, adjudication §2):**
- **O-09 — Budgets (LLM/cost policy).** The Budget alarm form (scope · period · thresholds[] · on_breach · webhook), the multi-threshold recipient model (VOY-UIUX-F-12-14) and per-agent budgets (VOY-UIUX-F-12-15) are authored HERE. Screen 24 consumes the policy object for per-agent enforcement — never a divergent copy (AC-12-015).
- **O-10 — Quota-tier WRITE.** `POST /governance/quotas/set-tier` executes only here; screen 09's Quotas tab is read-only with an `Edit tier` deep link.
- **G-14 — Alarm-mute authority.** Mute is `human-only`; an agent may only REQUEST a mute as a screen-14 `policy_change` item.
- **System Settings / Tenancy / Model & Cost Ops surfaces (F-12-01…-12):** settings rows (value + reason), tenant panels + quota meters, model routing visibility (`GET /llm/active` + `GET /llm/models`), receipts strip, Danger zone.

**Deep-links instead of owning:**
- **O-18 — Provider/model/keys write** → screen 18 (the ONE write surface + secret custodian, `09 §6`); 12 renders read-only provider rows and `Open provider settings` deep link — **no `api_key`/token material exists on this screen in any state**.
- **G-08 spend aggregation** (per agent/tenant/mission token ledger) — `spec-only · gap`; spend charts are labeled forward, never estimated-as-measured.
- **G-09 enforcement** (budgets that actually block LLM spend) — `spec-only · gap` until it ships; an alert-only alarm is never labeled "protected".
- **G-10 personal tokens / OAuth apps admin** — `spec-only · gap` (Keycloak/token admin is elsewhere).
- **O-17 access verdict** → screen 13.4 (`View policy trace` deep links there).
- Setting changes awaiting approval → screen 14 sole queue (O-11); 12 renders a single `pending` chip + `Review` deep link only.

## §2 Functional requirements (traceability rows)

Evidence key — `CRn` = `research/competitive/CRn` · `V1…V4` = vendor deep-dives in `research/competitive/vendor/` · `register §x` = `research/2026-12-16-exceeds-register.md` · `register §4.2 #n` = nth row of that table (row-position citation) · `benchmark` = `research/leading-systems-benchmark.md` · `08 §n` = `2026-12-15-VOYANT-V5-OPEN-PALANTIR.md`.

| RFP ID | Obligation (shall) | VOY-* | AC-* | Mockup element | Competitive evidence |
|---|---|---|---|---|---|
| RFP-S12-001 | System settings rows SHALL behave as shipped `view-settings.ts` and bind to `GET /admin/settings` + `PUT /admin/settings/{key}` with a required reason (≤ 200 chars) | VOY-UIUX-F-12-01 | AC-12-001 | 12 · System Settings — rows `Edit` · `Save` · `Cancel` · dirty dot | `V3`/`V4` Databricks workspace-admin parity; register §1.1 receipts |
| RFP-S12-002 | The Tenancy panel SHALL render realm, tier, member count, jobs/sources/artifacts from `GET /admin/tenants` and quota meters from `GET /governance/quotas/usage` | VOY-UIUX-F-12-02 | AC-12-002 | 12 · Tenancy tab — tenant cards (`◉ acme-prod GOLD 24 users`) + quota meters | `V3`/`V4` Databricks SCIM/tenancy (`08 §7` tokens/OAuth class); benchmark §2.1 "Budgets & cluster policies — `partial`" |
| RFP-S12-003 | `Change tier` SHALL write via `POST /governance/quotas/set-tier` and appear in `GET /admin/audit` within 1 request with before/after tier | VOY-UIUX-F-12-03 | AC-12-003 | 12 · `Change tier ▾` — receipts strip `rcp_05d2 · write:settings · ALLOW · [Undo]` | register §4.2 #3 (budget enforcement — Databricks + MotherDuck); register §1.1 receipts (CR7) |
| RFP-S12-004 | Model routing SHALL show the per-purpose active model from `GET /llm/active` with `use_count`, `avg_latency_ms`, and prices from `GET /llm/models` — no invented metrics | VOY-UIUX-F-12-04 | AC-12-004 | 12 · Model & Cost Ops — MODEL ROUTING table (`purpose:query → model-a`) | register §4.2 model-cost-ops rows; honesty: routing visibility live, spend aggregation G8 |
| RFP-S12-005 | Provider testing (`Test provider`, `POST /llm/test`) SHALL live only in screen 18; 12 deep-links to it and never renders `api_key` or token material in any state | VOY-UIUX-F-12-05 | AC-12-005 | 12 · provider rows (read-only) + `Open provider settings` deep link | O-18 single write surface + secret custodian (`09 §6`); RFP-NF-007 |
| RFP-S12-006 | Secret fields SHALL render only to `voyant-admin` humans and be excluded from every agent-readable payload and telemetry event | VOY-UIUX-F-12-06 | AC-12-006 | 12 · secret rows — absent for agents; telemetry never raw secrets | `V3`/`V4` SCIM/token-admin parity; RFP-NF-007 (never echo secrets) |
| RFP-S12-007 | Denied (403/401) SHALL show reason + request id; `Save`/`Change tier`/`Mute alarm` are hidden for non-admin roles and provider/default-model writes appear only as an 18 deep link (no affordance leakage) | VOY-UIUX-F-12-07 | AC-12-007 | 12 · denied banner (reason + request id) · hidden controls | RFP-NF-008 (hidden ≠ trusted — server-enforced); CR6 security lanes |
| RFP-S12-008 | Policy-store outage SHALL disable all writes with the fail-closed banner and DENY+audit behavior (no optimistic saving) | VOY-UIUX-F-12-08 | AC-12-008 | 12 · F — Shell strip degraded banner | RFP-NF-001 fail-closed; N-02 (`09 §8`) cite |
| RFP-S12-009 | A concurrent-edit conflict SHALL render a before/after diff and require `Overwrite` + reason | VOY-UIUX-F-12-09 | AC-12-009 | 12 · conflict diff card | register §1.1 receipts/honesty (reason-gated writes); CR2 |
| RFP-S12-010 | Spend charts SHALL be labeled `spec-only`/not shipped until G8 lands; estimated numbers are never displayed as measured spend | VOY-UIUX-F-12-10 | AC-12-010 | 12 · spend charts ★ — `spec-only · gap G8` labels | honesty: G8 (no spend-aggregation endpoint — verified); `benchmark §2.1` "System tables — `partial`" |
| RFP-S12-011 | Budget alarms created here SHALL map to `POST /alerting/rules`; an agent call to mute/raise them SHALL be denied server-side with the audit trace shown | VOY-UIUX-F-12-11 | AC-12-011 | 12 · `Set budget alarm ★` · `Mute alarm (human) ★` — denial trace | G-14 (mute human-only); register §1.1 REJECT-SELF row (CR5); our exceed: agents can never silence their own budget alarms |
| RFP-S12-012 | A keyboard-only walkthrough (edit setting → save → change tier → view policy trace → open Model & Cost Ops) SHALL reach every step with visible focus | VOY-UIUX-F-12-12 | AC-12-012 | 12 · full tab walkthrough path | RFP-NF-006 · WCAG 2.2 AA (annex §12) |
| RFP-S12-013 | Budget enforcement SHALL **block usage** at threshold (not merely alert) and fire a **webhook**; while gap G9 is open the UI never labels an alert-only alarm "protected" | VOY-UIUX-F-12-13 | AC-12-013 | 12 · budget alarm row `on_breach: block-usage` + webhook field | register §4.2 #3 (budget enforcement — Databricks + MotherDuck) — adopted requirement; honesty G9 |
| RFP-S12-014 | A budget SHALL support **multiple thresholds**, each with its own recipient set/channels — rendered as threshold rows, never one slider; each add/edit/remove is one receipted write (undo = new receipt) | VOY-UIUX-F-12-14 | AC-12-014 | 12 · `thresholds[]` rows — per-threshold `recipients[]`/`channels[]` | register §4.2 #3 must-match detail (per-threshold recipients); register §1.1 receipts |
| RFP-S12-015 | Budgets SHALL be settable **per agent** as well as per tenant and per mission; 24's per-agent enforcement consumes the same policy object (O-09) — never a divergent copy | VOY-UIUX-F-12-15 | AC-12-015 | 12 · budget form `scope: agent|tenant|mission` | register §4.2 #3 (per-user/agent thresholds); benchmark §2.1 `partial` honesty |

## §3 HITL gates (G-row rulings touching this screen)

| Gate | Human-only verb | REJECT-SELF site (hidden affordance + service DENY) | Queue request_type (screen 14) |
|---|---|---|---|
| Quota-tier change (O-10 write) | `Change tier` execution — human-only (`write:settings`) | `voyant.quotas.set_tier` draft may never be self-executed or self-approved (self-elevation IMPOSSIBLE) | `config_change` (adjudication §5 — `spec-only · gap` until the model ships it; interim chip rule in RFP-S14 §3) |
| Budget alarm mute (G-14) | `Mute alarm` — **human-only** | agent mute → hidden affordance + server DENY + audit trace (AC-12-011) | `policy_change` (live enum — the agent REQUESTS a mute as a 14 item) |
| Budget alarm set/enable | human `Set budget alarm` / rule `Enable`; agent may draft (own missions only) | agent enabling its own alarm rule → DENY (O-26 detector law, AC-10-011) | `policy_change` (live enum) |
| System setting write | `Save` with required reason — human-only; agents never edit settings | agent `Save` never exists (affordance absent + API denies) | not queued (human-only act) |
| Danger zone (`Reset tenant data` · `Revoke API tokens`) | typed confirmation string — human-only | agent never (affordance absent) | not queued (human-only destructive act; backends partial — never claimed complete) |
| Setting change awaiting approval | human `Review` → decision in screen 14 | the requesting agent may never approve its own setting change | `config_change` (spec-only · gap — interim chip rule) |

**G-04 binding (T-04):** `required_approvers_count` is enforced as 1 today; setting changes awaiting approval render a **single-approver `pending` chip** with inline `Review` deep-linking to the item in screen 14 (sole queue, O-11). **No "awaiting co-approval" display anywhere on this screen** — all multi-approver UI is removed until the API enforces > 1.

## §4 Dual-drive + honesty obligations

**Both lanes (VOY-UIUX-D-01):** the agent lane answers quota/usage/tier questions from live reads (`voyant.quotas.usage`, `voyant.quotas.limits`, `voyant.quotas.tiers`, `voyant.status`, `voyant.governance.schema`) and may *request* tier changes and alarm mutes (queue items); the human lane executes with the same receipts. Agent analysis runs on **LLM (configurable, System Settings)** — zero model-brand strings (VOY-UIUX-D-02 / RFP-NF-005). The agent **may never**: read/set `api_key`/tokens, change its own model routing (an agent may not choose the model that judges it), raise its own quotas, mute budget alarms, edit `/admin/audit`, or flip feature flags.

**Gap markers that MUST render on this screen:**
- **G-04 no-co-approval-display rule:** single `pending` chip + `Review` deep link only — "awaiting co-approval" must never display (binding in §3 above; same rule as 09/14).
- **N-02 cite (O-45):** fail-closed banner + `unknown ≠ 0` semantics owned at `09 §8`, cited here via the quota-meter/degraded encodings; never restated.
- `spec-only · gap` (verified absent — RFP-NF-012): **G8 spend aggregation** (charts labeled forward; estimated ≠ measured), **G9 enforcement** (block-usage is spec; alert-only never labeled "protected"), **G10 personal-tokens/OAuth admin**, budget-alarm **form UX** (API live), `reason` field on setting edits, `⌘K`/keyboard/undo affordances (`spec-only` over live writes), Danger zone backends (partial).
- Model & Cost Ops is a **forward screen**: routing visibility is live; spend aggregation is not — the honesty note ships with the region.
- Every admin write carries an undo handle (new receipt, J2) — our exceed over budget-policy surfaces in the register [inferred].

## §5 Non-functional rows specific to this screen

| RFP ID | Obligation | Evidence / binding |
|---|---|---|
| RFP-S12-016 | All writes fail closed: policy-store outage ⇒ writes disabled + DENY + audit; no optimistic saving anywhere | RFP-NF-001 · AC-12-008 · N-02 |
| RFP-S12-017 | Secrets (`api_key`/tokens) are never rendered, echoed, exported or telemetered in any state; secret settings are never editable in the console | RFP-NF-007 · AC-12-006 · `voyant.admin.setting_save {key, has_reason}` (never raw secrets) |
| RFP-S12-018 | Every admin write is receipted and auditable (before/after + reason); undo = new inverse receipt; history is never edited | RFP-NF-002 · AC-12-003 · annex §11 J2 spine |
| RFP-S12-019 | Quota meters/tiers carry numeric labels + glyphs (never hue-only), contrast ≥ 4.5:1; threshold crossings announce via polite live region / `role="alert"` once | RFP-NF-006 · WCAG 2.2 AA (annex §12: 1.4.1 · 1.4.3 · 4.1.3 · 2.4.6) |
| RFP-S12-020 | Every console action SHALL have a CLI verb and an agent (MCP) verb at parity; agent tool discovery is permission-filtered and unpermitted tools are invisible | RFP-NF-009 · `GET /v1/mcp-gateway/tools/list` |
| RFP-S12-021 | Self-elevation is structurally impossible: an agent may never raise its own quotas, re-route its own model, or mute its own alarms — enforced twice (affordance + service) | register §1.1 REJECT-SELF (CR5) · G-14 · annex §8 contract laws |

## §6 Out of scope / owned elsewhere (O-row deep links — never a second state machine)

- **O-18** provider/model/keys writes + `Test provider` + `Set default model` → screen 18 (12 = read-only rows + deep link; secret field exists only in 18) · **O-17** policy trace/verdict → screen 13.4 · **G-08** spend ledger → future backend (charts labeled until then) · **G-09** LLM-spend enforcement → 24 consumes O-09's policy object · **G-10** token admin → Keycloak/token surfaces · **O-11** approval decisions → screen 14.
- **O-09/O-10 split:** budgets authored here (O-09) with per-agent enforcement in 24; quota-tier WRITE here (O-10) with read-only view + deep link in 09 — one write surface each.
- Alert rule state/detector semantics → screen 10 (O-26): alarms map to `POST /alerting/rules` and render there like any rule.
- Feature flags are gates for `spec-only` regions only (honest shipping — annex §9).

## §7 Traceability completeness

Programmatic count (method: distinct complete VOY-\* requirement IDs in `docs/design/screens/12-admin-settings.md`, per the annex ID scheme line `VOY-UIUX-F-12-01…-15`): **15 VOY-\* requirement IDs** — VOY-UIUX-F-12-01 through -15 (the annex itemizes -13/-14/-15 as explicit rows; -01…-12 are carried by the §4 controls/forms tables and the §13 AC table, bound 1:1 as AC-12-00n ↔ F-12-0n above).

**All 15 covered** (rows RFP-S12-001…-015, one row each; **zero uncovered**). **All 15 AC-\* covered** (AC-12-001…-015, one row each). Framework/doc IDs (VOY-UIUX-D-01, VOY-UIUX-D-02, VOY-DESIGN-08/09/10) are laws/parents bound via the master, outside the N = 15 requirement count. No requirement of this annex lacks a row; no row lacks a VOY-\* ID.
