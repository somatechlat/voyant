# RFP-S10 — Streaming, Alerting & Notifications Console

**Chapter ID:** VOYANT-RFP-S10-2026-12-16 · `RFP-S10-001…-026`
**Bound spec (normative annex, detail of record):** `docs/design/screens/10-streaming-alerting.md` — VOY-UIUX-F-10-01…-04 · VOY-10-901…-905 · AC-10-001…-015 · AC-10-901…-905
**Bound mockup (visual contract):** `docs/design/mockups/10-streaming-alerting.html` (Spanish UI canonical)
**Pillar (RFP-SCOPE §1):** Pillar 5 — Data movement & orchestration (streaming ops, Kafka mTLS posture) · Pillar 6 — Governance & admin (alerting/notifications honesty)
**PKG/M milestone (RFP-00 §5):** M5 · screens 10 · 19 · 20 · 22 (streaming + orchestration + run/serve/eval group)

Normative parents: `2026-12-16-RFP-00-MASTER.md` §1–§4 · `2026-12-16-overlap-adjudication.md` (O-26/O-27 ownership, G-13 ack semantics) · `2026-12-16-exceeds-register.md` · `2026-12-16-RFP-SCOPE-APPROVED.md`. Where this chapter and the annex state the same obligation, the IDs agree; the annex carries the full text and this chapter carries the verifiable shall-row.

---

## §1 Scope binding (what screen 10 owns per adjudication; what it deep-links instead)

**Owns (single-owner rows, adjudication §2):**
- **O-26 — Detector role (alerting).** Alert rules (create/evaluate/enable), the detector verdict surface and the rule-state machine live HERE. Rule enable is the human-only activation act for every detector — including serving-SLA rules (VOY-10-902) and widget rules (VOY-10-904, authored from screen 11's widget but governed by this pipeline).
- **O-27 — Notification role.** The Notifications Center (delivery records, ack/read/delete, webhook channels) is the single notification surface; both lanes see the same event + delivery record (VOY-10-905).
- **Streaming Ops (F-10-01):** cluster + jobs console bound to `/streaming/jobs`; submit/cancel/savepoint are receipted writes.
- **Streams, Consumers & Lag + Kafka mTLS posture card (F-10-02):** the freshness-contract vocabulary (`target lag` / `current lag` / `last refresh`) and the mTLS listener posture are owned here — a first-class surface no peer ships.
- **Serving feed (VOY-10-901):** real-time serving telemetry panel (p99, freshness, consumers) with fail-closed `unknown` semantics.

**Deep-links instead of owning:**
- **Incident ack/close/sign** → screen 22 (G-13: agent may ack its OWN notifications only; incident lifecycle stays human-only there).
- **Widget alert authoring entry** → screen 11's widget config (the rule still rides THIS pipeline — 10 owns the detector, 11 owns the widget).
- **Connector secrets / credential bind** → screen 02 (O-34); 10 requests credentials as approval items, never stores them.
- **Budget alarms** → screen 12's budget form writes `POST /alerting/rules` (O-09); 10 renders the resulting rules like any other.
- **Serving lifecycle/model deployment** → screens 18 / 20; the feed is a read + detector surface only.

## §2 Functional requirements (traceability rows)

Evidence key — `CRn` = `research/competitive/CRn` · `V1…V4` = vendor deep-dives in `research/competitive/vendor/` · `register §x` = `research/2026-12-16-exceeds-register.md` · `register §4.2 #n` = nth row of that table (row-position citation) · `benchmark` = `research/leading-systems-benchmark.md` · `08 §n` = `2026-12-15-VOYANT-V5-OPEN-PALANTIR.md`.

| RFP ID | Obligation (shall) | VOY-* | AC-* | Mockup element | Competitive evidence |
|---|---|---|---|---|---|
| RFP-S10-001 | The jobs table SHALL render exactly the `/streaming/jobs` payload; statuses are server values, never inferred | VOY-UIUX-F-10-01 | AC-10-001 | 10 · streams dtable — jobs/cluster rows | benchmark §2.2 streaming ops class; CR2 |
| RFP-S10-002 | On cluster unreachable the screen SHALL show a degraded banner and disable writes within one request, with no optimistic rows | VOY-UIUX-F-10-01 | AC-10-002 | 10 · KPIs + mTLS posture — degraded banner strip | RFP-NF-001 fail-closed; N-02 (`09 §8`) cite |
| RFP-S10-003 | Every submit/cancel/savepoint SHALL produce a matching `/admin/audit` entry and the toast SHALL cite the audit action | VOY-UIUX-F-10-01 | AC-10-003 | 10 · receipt lines under job actions | register §1.1 "Receipts + forward-only undo" (CR7: zero of 10 surfaces show a receipt ledger) |
| RFP-S10-004 | Agent-originated destructive job actions SHALL require approval; the affordance SHALL render `◔ pending` until resolved | VOY-UIUX-F-10-01 | AC-10-004 | 10 · alert firing card / inbox `◔ pending` chip | `V2` decision-room approval parity (`08 §7`); adjudication O-26 |
| RFP-S10-005 | Lag SHALL render only from an API response with an as-of timestamp using the shared freshness vocabulary; a behind consumer renders `rezago`, an unreachable feed renders `unavailable`, and `unknown` NEVER renders as `0` | VOY-UIUX-F-10-02 | AC-10-005 | 10 · streams dtable — lag columns + as-of | benchmark §2.2 "Alert rules, severity, ack — `partial` — stale ≠ green"; N-02 (O-45) |
| RFP-S10-006 | The mTLS card SHALL report each listener exactly as configured; the k8s `EXTERNAL:PLAINTEXT` divergence SHALL always be visible, never hidden | VOY-UIUX-F-10-02 | AC-10-006 | 10 · KPIs + mTLS posture card — listener rows | register §4.1 adoption honesty (no peer ships an mTLS posture card); CR6 security lanes |
| RFP-S10-007 | No topic/consumer destructive control SHALL exist in the UI, matching the server (none exists) | VOY-UIUX-F-10-02 | AC-10-007 | 10 · streams dtable — no delete/topic controls | honesty: topics/consumer admin is `spec-only · gap` (no Kafka admin API — verified absent) |
| RFP-S10-008 | Rule CRUD SHALL call only the verified `/alerting/*` endpoints; severities/statuses SHALL be exactly the live model values | VOY-UIUX-F-10-03 | AC-10-008 | 10 · alert rules + notifications — rules table + create modal | benchmark §2.2 Monte-Carlo/Grafana-class alert rules parity |
| RFP-S10-009 | During a metric-source outage the UI SHALL show stale markers and never greenwash; no rule SHALL be auto-silenced | VOY-UIUX-F-10-03 | AC-10-009 | 10 · alert rules rows — stale markers (`stale ≠ green`) | benchmark §2.2 `partial` "stale ≠ green (AC-10-009)"; our exceed: fail-closed staleness |
| RFP-S10-010 | `Evaluate now` SHALL reflect the server's fire/no-fire decision; the UI SHALL NEVER simulate a fire client-side | VOY-UIUX-F-10-03 | AC-10-010 | 10 · rule row `Evaluate now` control | register §1.1 server-verdict honesty (RFP-NF-001) |
| RFP-S10-011 | Agent rule proposals SHALL require human approval before `active` | VOY-UIUX-F-10-03 | AC-10-011 | 10 · rule row `◔ pending` → human `Enable` | exceed-matrix "Agent drafts → human approves" (REJECT-SELF as policy verdict) |
| RFP-S10-012 | Every notification row SHALL bind to a real `/alerting/notifications` or `/notifications` record; delivery status SHALL never render without a delivery record | VOY-UIUX-F-10-04 | AC-10-012 | 10 · alert rules + notifications — notifications table | `V2` inbox parity; O-27 single notification surface |
| RFP-S10-013 | Acknowledge/read/delete SHALL call only the verified endpoints; optimistic updates SHALL roll back on non-2xx | VOY-UIUX-F-10-04 | AC-10-013 | 10 · inbox-item rows + ack controls | benchmark §2.2 "Alert rules, severity, ack" `partial` row |
| RFP-S10-014 | HMAC secrets SHALL NEVER be rendered, echoed or exportable in any state (incl. denied/degraded) | VOY-UIUX-F-10-04 | AC-10-014 | 10 · webhook channel rows — secret field absent | RFP-NF-007 secret custody; O-34 (no credential surface here) |
| RFP-S10-015 | An empty inbox SHALL always show the freshness note ("empty ≠ no activity") | VOY-UIUX-F-10-04 | AC-10-015 | 10 · inbox empty state + freshness note | `08 §7` "empty ≠ no activity" honesty row; N-02 cite |
| RFP-S10-016 | The Serving feed SHALL render p99 latency, feed freshness and the consumer list with an as-of timestamp; missing metrics render `unknown` — never `0` | VOY-10-901 | AC-10-901 | 10 · serving feed panel (additive region) | register §4.2 serving-telemetry rows; N-02 (O-45) |
| RFP-S10-017 | A `serving_sla_breach` rule type SHALL route serving-SLA breaches through the live alerting pipeline to notifications; agent-proposed rules stay `◔ pending` until a human enables them | VOY-10-902 | AC-10-902 | 10 · alert rules — `serving_sla_breach` type row | benchmark §2.1 "Lakehouse Monitoring → 05/10" adoption; AC-10-011 parity |
| RFP-S10-018 | Every serving rule create/enable SHALL write a receipt (undo = new inverse receipt); all serving-feed bindings SHALL render `spec-only · gap` and mockup figures `[unverified]` | VOY-10-903 | AC-10-903 | 10 · serving feed footer — gap labels + `[unverified]` figures | RFP-NF-012 honesty (`[unverified]` never a requirement's sole basis — the obligation is the receipt + label) |
| RFP-S10-019 | The proposing agent SHALL NOT enable its own SLA rule: affordance hidden + service DENY + denial receipt (REJECT-SELF); a denial never auto-silences other rules | VOY-10-902 | AC-10-903 | 10 · rule row — hidden agent `Enable` + denial receipt | register §1.1 REJECT-SELF row (CR5: no vendor denies self-approval anywhere) |
| RFP-S10-020 | A dashboard widget (screen 11) MAY carry an alert rule routed through THIS live pipeline; agent-proposed widget rules stay `◔ pending` until a human enables them; every create/enable is receipted | VOY-10-904 | AC-10-904 | 10 · alert rules rows — widget-rule origin badge (widget config in 11) | `benchmark §2.1` "widget alerts MISSING → Widget-level alerting → 10 topics" (must-clone match row) |
| RFP-S10-021 | Kestra/Kafka SLA events SHALL land in the dual-drive inbox at parity — both lanes see the same event + delivery record; ack follows O-26/G-13 (agent may ack its OWN notifications only; incident ack/close/sign stays human-only in 22) | VOY-10-905 | AC-10-905 | 10 · inbox — SLA event rows + delivery records | Kestra adoption (register §4.1); `V2` dual-lane inbox parity |

## §3 HITL gates (G-row rulings touching this screen)

| Gate | Human-only verb | REJECT-SELF site (hidden affordance + service DENY) | Queue request_type (screen 14) |
|---|---|---|---|
| Alert rule enable/activate (incl. `serving_sla_breach` and widget rules) | `Enable` / `Activate` — human-only (O-26 detector role) | the proposing agent's `Enable` on its own rule: hidden + DENY + denial receipt (AC-10-903) | `policy_change` (live enum) for rule drafts; auto-allow pattern promotion is 14's Rules tab |
| Agent destructive job action (submit/cancel/savepoint on a production job) | human `Approve` in the queue before execution | agent never self-executes (affordance `◔ pending`) | `action_execution` (live enum) |
| Connector credential request for a stream/source | human `Approve` on screen 02/10 flow | agent is request-only (O-34 — no secret surface here) | `connector_credential` (adjudication §5 — `spec-only · gap`; interim chip rule in RFP-S14 §3) |
| Notification ack | agent may ack its OWN notifications only (G-13); human acks anything | agent ack of another principal's notification → DENY | not queued (routing act, O-27) |
| Incident ack/close/sign | **human-only in screen 22** — never on this screen | affordance absent here for both agents and humans (22 owns it) | none |
| Rule mute/silence during outage | forbidden entirely (no auto-silence; AC-10-009) — a mute request is a human act on 12's budget alarms only (G-14) | agent mute → DENY + audit trace (AC-12-011 law) | `policy_change` (live enum) |

## §4 Dual-drive + honesty obligations

**Both lanes (VOY-UIUX-D-01):** the agent lane reads stream/job/lag state, drafts alert rules and serving-SLA rules, acks its OWN notifications and requests destructive job actions; the human lane authors the same rules and activates them with the same receipts. Agent analysis runs on **LLM (configurable, System Settings)** — zero model-brand strings (VOY-UIUX-D-02 / RFP-NF-005).

**Gap markers that MUST render on this screen:**
- **N-02 cite (O-45):** `unknown ≠ 0` / stale ≠ green is owned at `09 §8` and rendered here via AC-10-005/901 semantics (`rezago` · `unavailable` · `unknown` · stale markers); this chapter CITES the invariant, never restates it.
- `spec-only · gap` (verified absent): **topics/consumer-lag admin** (no Kafka admin API); **serving-feed bindings** (VOY-10-903 — mockup figures `[unverified]`); **PagerDuty/Slack channel types + escalation/assignees**.
- The k8s **`EXTERNAL:PLAINTEXT`** listener divergence is a tracked hardening gap — always visible on the mTLS card, never hidden (AC-10-006).
- Widget-alert and `serving_sla_breach` rule types are `spec-only` extensions over the live `check-metric` + sensors pipeline; they render as specified forward, never claimed shipped.
- SLA-event rows carry the `spec-only · gap` honesty label wherever no SLA-event backend is verified (AC-10-905).
- REJECT-SELF renders as a **policy verdict** (visible rule), not hidden server magic — the exceed-matrix row.

## §5 Non-functional rows specific to this screen

| RFP ID | Obligation | Evidence / binding |
|---|---|---|
| RFP-S10-022 | Alert decisions SHALL fail closed: no client-side fire simulation, no auto-silence during outage, stale ≠ green | RFP-NF-001 · AC-10-009/010 · N-02 |
| RFP-S10-023 | Every detector/notification write SHALL carry a forward-only receipt (undo = new inverse receipt); delivery status requires a delivery record | RFP-NF-002 · AC-10-003/012 · O-27 |
| RFP-S10-024 | Channel secrets (HMAC) SHALL be excluded from every render, export and telemetry payload in every state | RFP-NF-007 · AC-10-014 · `voyant.*` telemetry never raw secrets |
| RFP-S10-025 | Status encodings SHALL carry glyph + text redundancy (never color-only) and contrast ≥ 4.5:1; lag/SLA clocks always carry numeric text | RFP-NF-006 · WCAG 2.2 AA (annex §9–§12) |
| RFP-S10-026 | Every console action SHALL have a CLI verb and an agent (MCP) verb at parity; agent tool discovery is permission-filtered and unpermitted tools are invisible | RFP-NF-009 · `GET /v1/mcp-gateway/tools/list` · annex dual-drive tables |

## §6 Out of scope / owned elsewhere (O-row deep links — never a second state machine)

- **O-26/G-13:** incident ack/close/sign → screen 22 (10 = notification ack only, agent = own notifications only) · **O-34** connector secrets → screen 02 · **O-09** budget alarms (write form) → screen 12 (rules render here) · **O-18** provider/model/keys → screen 18 · serving/model lifecycle → screens 20 / 18.
- **O-27:** the notification delivery record is the single source; 22 and 11 render views of it, never second stores.
- Widget alert authoring → screen 11's widget config (VOY-11-901) with the detector governed here (VOY-10-904) — one pipeline, two entry points.
- Kestra orchestration semantics → screen 19; 10 consumes SLA events at inbox parity only (VOY-10-905).

## §7 Traceability completeness

Programmatic count (method: `grep -oE 'VOY-[A-Z0-9]+-[A-Z0-9-]+' docs/design/screens/10-streaming-alerting.md | sort -u`, complete IDs only): **9 VOY-\* requirement IDs** — VOY-UIUX-F-10-01, -02, -03, -04, VOY-10-901, -902, -903, -904, -905.

**All 9 covered** (rows RFP-S10-001…-021: F-10-01 → 001–004 · F-10-02 → 005–007 · F-10-03 → 008–011 · F-10-04 → 012–015 · 901 → 016 · 902 → 017 + 019 · 903 → 018 · 904 → 020 · 905 → 021; **zero uncovered**). **All 20 AC-\* covered** (AC-10-001…-015 + AC-10-901…-905). Framework/doc IDs (VOY-UIUX-D-01, VOY-UIUX-D-02, VOY-DESIGN-08, VOY-DESIGN-10) are laws/parents bound via the master, outside the N = 9 requirement count. No requirement of this annex lacks a row; no row lacks a VOY-\* ID.
