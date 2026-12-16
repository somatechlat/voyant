# RFP-S22 — Monitoring & Data Quality (expectations · anomaly · incidents)

**Chapter ID:** RFP-S22 · **Bound spec (normative annex):** `docs/design/screens/22-monitoring-data-quality.md`
**Bound mockup:** `docs/design/mockups/22-monitoring-data-quality.html`
**Pillar:** Pillar 5 — Ops (RFP-SCOPE §1: "Monitoring (22): checks + one-click
freshness/completeness anomaly detection (Databricks match), remediation cards, stale ≠ green") ·
also Pillar 1 (honest status semantics, N-02) and Pillar 10 (audit series).
**PKG/M milestone:** PKG-O (Ops) · **M5** per RFP-00 §5.
**Status:** `draft · pending user approval gate` — NO CODE before user approval (RFP-00 §1 law 8).
**Compliance:** ISO/IEC/IEEE 29148:2018 (shall-style, verifiable, traceable) · RFP-00 §2 conventions.

---

## §1 Scope binding (single-owner per adjudication)

This chapter owns, per `docs/design/research/2026-12-16-overlap-adjudication.md`:

- **O-24 — expectations / checks object.** The expectation + incident lifecycle is owned HERE
  (one engine, one vocabulary `PASS`/`FAIL`/`STALE`/`DROP`); 05 consumes expectations as build
  gates, 02's "Run checks" renders 22 rule instances, 10 routes breaches — deep links only, never
  a second rules engine or a second status vocabulary (WARN/FAIL is banned).
- **O-25 — freshness signal.** The freshness *expectation* is owned HERE; 10's alert rule routes
  its breach only — one freshness truth source (target lag / current lag vocabulary is 02's,
  cited, never restated).
- **O-26 — notification-ack vs incident-ack (two different verbs, both named).** `10` =
  notification ack, agent-own-only; `22` = incident `ack`/`close` — **human-only** (G-13). The
  mockup subtitle "agente detecta · humano confirma" carries this split; no surface may claim
  "agent never acks" or "agent acks anything" without the qualifier.
- **O-27 — detection → incident link.** This screen creates incidents from ANY detector (10 rules ·
  02 drift · 05 failures · 29 detections); detectors deep-link the incident they fed — 4 detection
  surfaces converging on ONE governed incident object (never 4 incident inboxes).

What this screen does NOT own (deep links, §6): notification delivery + notification ack = **10**
(O-26) · pipeline/build gate execution = **05** · drift detection runs = **02** · lineage graph
itself = **03/04** (blast radius consumes it) · trust-rating registry storage = **04** catalog ·
receipts ledger = **15** (O-13) · policy authoring = **09** (N-02 owned in `09 §8`, cited here
never restated).

## §2 Functional requirements

| RFP ID | Obligation (shall) | VOY-* | AC-* | Mockup element | Competitive evidence |
|---|---|---|---|---|---|
| RFP-S22-001 | The expectations table shall render rule, asset, type, last-run age and status for at least `nulls < 0.5%`, `freshness < 2h`, `rows ±30% baseline` and custom SQL (`unique(sku)`) with the unified status vocabulary `PASS` / `FAIL` / `STALE` / `DROP` | VOY-22-001 | AC-22-001 | `22 · Expectations · reglas table · [nulls  FAIL] [freshness  STALE]` | benchmark §2.1 "Lakehouse Monitoring (data quality/health)" row `partial` (RFP: quality monitors) + Monte Carlo / Great Expectations-class peers (§2.2); register §3 must-match quality monitors |
| RFP-S22-002 | The anomaly panel shall state its method (`z-score + seasonal baseline 30d`), sensitivity (`z ≥ 3`) and window (`3 h`), and surface `known unknowns` with the semantics `unknown ≠ 0 · sin datos = STALE, nunca OK` | VOY-22-002 | AC-22-002 | `22 · Anomaly panel · método z-score · z ≥ 3` | benchmark §2.1 drift-monitors gap (same row); peer anomaly surfaces (§2.2) — method/sensitivity are design constants `[inferred]` until a detector exists |
| RFP-S22-003 | Incidents shall render severity (`HIGH`/`MED`), asset, delta evidence (`0.4% → 8.9% · z 4.2`), affected-asset count and the lifecycle `ack → assign → silence → close` with a per-incident timeline | VOY-22-003 | AC-22-003 | `22 · Incidents · inc-441 · [Ack] [Assign] [Silence]` | Grafana/Datadog-style severity grouping (research §3) + Airflow/Dagster-class ops lists (§2.2) |
| RFP-S22-004 | The incident inspector shall render detection time, asset, root cause labeled `[inferred]` when reasoned, owner and blast radius resolved through lineage (dashboards and shares affected) | VOY-22-004 | AC-22-004 | `22 · Inspector · root cause [inferred] · blast radius 3 assets · 2 dashboards · 1 share` | benchmark §2 Unity Catalog lineage "impact before change"; register §4.2 trace→lineage pick (`V2`) |
| RFP-S22-005 | Stale/unknown rendering shall follow invariant N-02 (`09 §8` — owned there, cited here, never restated): freshness breach renders `STALE` (stale ≠ green), missing measurement renders `unknown` — never `0`, never `OK` | VOY-22-005 | AC-22-005 | `22 · freshness row · STALE` + `known unknowns` band | benchmark §2.1 quality monitors + `10 AC-10-009` "stale ≠ green" (O-25); N-02 (O-45) |
| RFP-S22-006 | Asset trust ratings shall be human-signed; an agent may draft evidence for a rating but the signature affordance shall be human-only | VOY-22-006 | AC-22-006 | `22 · trust-rating row · signature` | peer data-catalog trust/ownership surfaces (Atlan/Alation-class, research §3) — signature is a human act with a receipt (REJECT-SELF) |
| RFP-S22-007 | The agent lane shall triage, propose rules and draft root causes only; `ack`, `assign`, `silence`, `close` and trust-rating signature shall be human-only and REJECT-SELF enforced | VOY-22-007 | AC-22-007 | `22 · agent lane (absence of [Ack]/[Close] for agent principal)` | register §0 dual-drive law; `CR5`/`CR6` human-only confirmations |
| RFP-S22-008 | KPIs (active rules, open incidents, checks passing, median detect→ack) shall be computed only from verified feeds; failing feeds render `unavailable`/`unknown`, never fabricated numbers | VOY-22-008 | AC-22-008 | `22 · KPI strip · 46 active rules · 99.1% checks passing` | register §1.1 honest status semantics (`unknown ≠ 0` — O-45); mockup KPI exemplars never render live without a verified feed |
| RFP-S22-009 | Every lifecycle transition shall write a receipt to the shared ledger (15); reopening a closed incident is a new inverse receipt (undo = reopen) | VOY-22-009 | AC-22-009 | `22 · incident transitions` + `Inbox · Updates & receipts` | register §1.1 receipts + forward-only undo (zero of 10 studied surfaces carry a receipt ledger — CR2/CR3/CR7) |
| RFP-S22-010 | A blast radius that includes a `DRAFT` share shall mark it `BLOCK` ("NO publicar hasta resolver") and deep-link screen 21 | VOY-22-010 | AC-22-010 | `22 · blast radius · BLOCK chip → 21` | benchmark §2 Unity Catalog lineage; `V1` impact-before-change |
| RFP-S22-011 | Expectations, anomaly and incident bindings shall render `spec-only · gap` honesty labels (new surfaces, no verified backend); no affordance may imply a live rules engine | VOY-22-011 | AC-22-011 | `22 · mono subtitle · gap-label bands` | honesty-markers law (RFP-00 §1 law 7); register §1.1 fail-closed honesty |
| RFP-S22-012 | The nine-state matrix (annex §6) shall be honored; `unknown`, `stale` and `optimistic` shall be visually and textually distinct from `empty` and `complete`; lifecycle changes are never optimistic (2xx + receipt only) | VOY-22-012 | AC-22-012 | all `22` regions (state rendering) | register §1.1 honest status semantics (vendors render optimistic defaults — CR3/CR5) |
| RFP-S22-013 | A one-click freshness/completeness anomaly detection control shall attach a monitor to an asset in one action, creating a visible rule instance + receipt; agent-initiated creation is a proposal (never self-activated); while no detector exists the control renders `spec-only · gap`, never a fake monitor | VOY-22-013 | AC-22-013 | `22 · one-click monitor control · rule instance row` | benchmark §2.1a Databricks match row (register §3 must-match "quality monitors"); `V3`/`V4` IDP one-click monitors |

## §3 HITL gates (incident + trust verbs — solo humano)

| Gate | Human-only verb | REJECT-SELF site (hidden affordance + service DENY + denial receipt) | Queue type (14) | Binding |
|---|---|---|---|---|
| Incident ack | `Ack` (row / inspector) | agent principal has no `Ack` affordance; agent attempt → DENY + denial receipt (AC-AG-003) | `incident`-class (`spec-only · gap` + interim `tipo pendiente` chip per §5 enum extension) | VOY-22-003/007 · AC-22-003/007 · G-13 |
| Incident assign / silence | `Assign` · `Silence` | same — agent triages and proposes only | `incident`-class | VOY-22-007 · AC-22-007 · G-13 |
| Incident close | `Close` (typed confirm) | detecting agent may never close its own anomaly; affordance hidden + service DENY | `incident`-class | VOY-22-007 · AC-22-007 · G-13 |
| Trust-rating signature | signature control (signer identity + timestamp recorded) | hidden/disabled for the agent principal + service-side DENY | `grant_change`-class | VOY-22-006 · AC-22-006 |
| One-click monitor activation | human activation of the agent-proposed monitor | agent-initiated creation lands `pending-approval`, never self-activated | `policy_change`-class | VOY-22-013 · AC-22-013 |

Cross-cutting: **G-13** — notification-ack (`10`) is agent-own-only while incident ack/close/sign
here are human-only; both names stay spelled in both files. **G-15** — undo authority is human per
15's matrix (AC-15-007); reopen = new inverse receipt. **T-05** — the API-side requester≠approver
compare is a REQUIRED implementation item; no surface may claim "enforced API-side" as current fact.

## §4 Dual-drive + honesty obligations

**Both lanes (VOY-UIUX-D-01):** the agent lane detects, triages, proposes rules, drafts root
causes `[inferred]` and proposes one-click monitors; the human lane confirms every lifecycle verb
(ack/assign/silence/close), signs trust ratings and activates monitors. One receipt shape both
lanes in ledger 15. REJECT-SELF enforced twice on every confirmation. Unpermitted tools invisible
(fail-closed); DENY is terminal per call. **VOY-UIUX-D-02:** zero model-brand strings.

**Gap markers that MUST render on this screen:**

- `spec-only · gap` on every expectations / anomaly / incident binding — the surfaces are new and
  no verified rules engine or detector is mounted (VOY-22-011).
- `[inferred]` on reasoned root causes until human confirmation (VOY-22-004) — reasoning is never
  laundered into fact.
- `z-score` method/sensitivity values are design constants `[inferred]` until a detector exists
  (VOY-22-002 honesty note).
- The one-click monitor control renders `spec-only · gap` while no detector backend exists — never
  a fake monitor row (VOY-22-013).
- Mockup KPI exemplars (`46 active rules`, `99.1% checks passing`) never render as live metrics
  without a verified feed (AC-22-011).
- The known-unknowns band (`unknown ≠ 0 · sin datos = STALE, nunca OK`) stays rendered — the
  semantic contract is normative, not a footnote.

## §5 Screen-specific non-functional rows

| RFP ID | Non-functional row | VOY-* / anchor | Evidence / binding |
|---|---|---|---|
| RFP-S22-N01 | One unified status vocabulary `PASS`/`FAIL`/`STALE`/`DROP` product-wide for checks; the WARN/FAIL vocabulary of any other surface is reconciled to it (O-24: one engine, one vocabulary) | VOY-22-001 · AC-22-001 | register §3 must-match quality-monitor vocabulary; adjudication O-24 |
| RFP-S22-N02 | Stale ≠ green: freshness breach renders `STALE` (text + icon, never color-only) and a missing measurement renders `unknown` — never `0`, never `OK` (N-02, `09 §8` — cited, never restated) | VOY-22-005 · AC-22-005 | O-25 · `10 AC-10-009` stale≠green; honest status law (O-45) |
| RFP-S22-N03 | Fail-closed: policy-store outage renders the degraded banner disabling every mutating control; lifecycle changes commit only on 2xx + receipt (never optimistic) | VOY-22-012 · AC-22-012 | RFP-00 §1 law 5; register §1.1 |
| RFP-S22-N04 | Every console action here shall have a CLI verb and an agent (MCP) verb — monitor attach, incident triage proposals included | VOY-22-013 | RFP-NF-009 parity law (Pillar 9) |
| RFP-S22-N05 | Permission-filtered incident/expectation views shall never leak the existence of unauthorized assets or incidents | VOY-22-012 | RFP-NF-008 permission-filtered views |
| RFP-S22-N06 | Every lifecycle transition and monitor creation is an immutable receipt + lineage-linked event in ledger 15 (undo = new inverse receipt, forward-only) | VOY-22-009 | receipts law (RFP-00 §1 law 6) |
| RFP-S22-N07 | WCAG 2.2 AA: status pills = icon + label + text (never color-only), delta evidence exposes full text to screen readers, targets ≥ 24×24 CSS px | VOY-22-012 | RFP-NF-006 · annex §13 |

## §6 Out of scope / owned elsewhere (deep links, never a second state machine)

| Capability | Owner | This chapter shows |
|---|---|---|
| Notification delivery + notification-ack (O-26) | **10** | agent-own-only ack is 10's verb; incident ack here is human-only — both names spelled in both files |
| Drift detection runs (O-27 feeder) | **02** | detector deep-links the incident it fed |
| Build/check gate execution (O-24 consumer) | **05** | 05 consumes expectations as build gates; rule instances live here |
| Lineage graph (blast radius source) | **03/04** | blast radius consumes lineage; no lineage editor here |
| Security detections (O-27 feeder) | **29** | 29 detections route into this incident object |
| N-02 invariant ownership (O-45) | **09 §8** | cited here, never restated |
| Receipts ledger + undo (O-13/O-15) | **15** | receipts referenced, never re-rendered |
| Spend / cost measurement (O-07/O-08) | **24** (agent/LLM) · **20** (compute) | no spend surface here |

## §7 Traceability completeness

Programmatic count of the annex `docs/design/screens/22-monitoring-data-quality.md`: **13
requirement-register VOY-\* IDs** (VOY-22-001…013) and **13 AC IDs** (AC-22-001…013). The annex
also cites the shared platform IDs VOY-UIUX-D-01 / VOY-UIUX-D-02 (bound in §4 here and in RFP-00
§1) and its own doc ID VOY-UIUX-F-22.

**All 13 covered** by §2 rows RFP-S22-001…013 (…; zero uncovered). Every row binds a VOY-* and its
AC-*; obligations without a VOY-* anchor are reported as flags in the REPORT, never silently added
as rows.
