# RFP-S11 — Workspaces, Dashboards Builder & Widget Library

**Chapter ID:** VOYANT-RFP-S11-2026-12-16 · `RFP-S11-001…-027`
**Bound spec (normative annex, detail of record):** `docs/design/screens/11-workspaces-dashboards.md` — VOY-UIUX-F-11-01…-03 · VOY-11-901…-907 · AC-11-001…-013 · AC-11-901…-907
**Bound mockup (visual contract):** `docs/design/mockups/11-workspaces-dashboards.html` (Spanish UI canonical)
**Pillar (RFP-SCOPE §1):** Pillar 5 — Data movement & orchestration (workspaces collaboration surface) · Pillar 6 — Governance & admin (publish gate, Grant-on-Save)
**PKG/M milestone (RFP-00 §5):** M5 · screens 11 · 12 · 16 · 17 · 18 · 21 (build/analysis + governed export group)

Normative parents: `2026-12-16-RFP-00-MASTER.md` §1–§4 · `2026-12-16-overlap-adjudication.md` (O-39 ownership, gate rulings) · `2026-12-16-exceeds-register.md` · `2026-12-16-RFP-SCOPE-APPROVED.md`. Where this chapter and the annex state the same obligation, the IDs agree; the annex carries the full text and this chapter carries the verifiable shall-row.

---

## §1 Scope binding (what screen 11 owns per adjudication; what it deep-links instead)

**Owns (single-owner rows, adjudication §2):**
- **O-39 — Dashboard artifact + publish gate.** This screen owns the dashboard artifact lifecycle (`Dashboard.Status`: draft → published → archived) and the REJECT-SELF publish gate (VOY-11-904). Notebook cells = screen 32; saved queries = screen 03 — neither is re-owned here.
- **Widget Library (F-11-03, Workshop parity):** exactly 10 widgets (Object Table · Pivot Table · XY Chart · Metric Card · Filter List · Inline Action Form · Object View + 3 more per annex §3.2), each with its §3.2 config surface.
- **Workspaces (F-11-01):** spaces, members, assets, activity — rows render exactly what the API returned.
- **Widget-level alerting entry (VOY-11-901/902):** the widget carries metric + threshold + window; the rule rides screen 10's live pipeline (detector = O-26).
- **Notebook→dashboard binding note (VOY-11-903):** display contract only — never a second artifact store; the 32→11 link is one-directional.
- **Schedule/subscribe/embed rows (VOY-11-905):** summaries of 19's schedule artifact + per-user subscriptions + governed embeds.
- **Shared result cache (VOY-11-906):** ONE cache per board with stated freshness (N-02 semantics).
- **Share dialog = Grant-on-Save (VOY-11-907):** enumerated grants written as receipts at save time (MotherDuck adoption).

**Deep-links instead of owning:**
- **O-31 governed outbound export** → screen 21 (masking + expiry + usage audit); the `Export` menu is entry-only and today renders an honest error (route unregistered — AC-11-007).
- **Schedule artifact + unattended firing** → screen 19 (schedule rows are summaries; unattended firing = `schedule_registration` approval item, RFP-S14 §3).
- **Inline Action Form writes** → `/approvals` + governed actions (screen 14) — no raw writes from widgets.
- **Notebook authoring** → screen 32; 11 accepts the converted artifact only.
- **Notification delivery records** → screen 10 (O-27); widget-alert breaches render as views of 10's pipeline.

## §2 Functional requirements (traceability rows)

Evidence key — `CRn` = `research/competitive/CRn` · `V1…V4` = vendor deep-dives in `research/competitive/vendor/` · `register §x` = `research/2026-12-16-exceeds-register.md` · `register §4.2 #n` = nth row of that table (row-position citation) · `benchmark` = `research/leading-systems-benchmark.md` · `08 §n` = `2026-12-15-VOYANT-V5-OPEN-PALANTIR.md`.

| RFP ID | Obligation (shall) | VOY-* | AC-* | Mockup element | Competitive evidence |
|---|---|---|---|---|---|
| RFP-S11-001 | Every workspace row/asset/comment SHALL render exactly what the API returned; no client-invented events | VOY-UIUX-F-11-01 | AC-11-001 | 11 · Workspaces — members/assets/activity lists | `V2` Foundry collaboration parity (`08 §4`); CR6 |
| RFP-S11-002 | Role-based affordances SHALL match the annex §1.7 matrix and be enforced server-side; hidden ≠ trusted | VOY-UIUX-F-11-01 | AC-11-002 | 11 · Workspaces — role-filtered controls | RFP-NF-008 (server-side enforcement; no affordance leakage) |
| RFP-S11-003 | A degraded workspace store SHALL show `◆ unknown` stats, never zeros | VOY-UIUX-F-11-01 | AC-11-003 | 11 · Workspaces stats — `◆ unknown` chips | N-02 (O-45) cite; `08 §7` "empty ≠ no activity" honesty row |
| RFP-S11-004 | Agent-originated writes SHALL require approval and appear in `/admin/audit` | VOY-UIUX-F-11-01 | AC-11-004 | 11 · activity feed + receipt lines | register §1.1 "Receipts + forward-only undo" (CR7); O-39 |
| RFP-S11-005 | Every widget SHALL bind to a real `/dashboards` widget record; the editor never invents server state | VOY-UIUX-F-11-02 | AC-11-005 | 11 · Dashboard Builder — 12-col grid + `+ Widget` | `08 §4` Foundry Build widget parity; `11 §3.2` Workshop catalog → curated 10 (SIMPLIFY — no widget-count race) |
| RFP-S11-006 | Publish/archive transitions SHALL call only `PUT /dashboards/{id}`; the UI never implies a separate publish route exists | VOY-UIUX-F-11-02 | AC-11-006 | 11 · `Save` vs `Publish` · `Archive` · `Duplicate` | Palantir save/publish semantics (`08 §4`); O-39 publish gate |
| RFP-S11-007 | Export attempts against the missing route SHALL surface an honest "export unavailable" error, never a fake success | VOY-UIUX-F-11-02 | AC-11-007 | 11 · `Export` menu (PDF/PNG) — honest error state | honesty gap: `POST /dashboards/{id}/export` called by UI but unregistered (verified); O-31 → 21 |
| RFP-S11-008 | Auto-refresh SHALL degrade to polling with a stated interval when `WS /ws/dashboards` is absent; the UI never claims a live socket it does not have | VOY-UIUX-F-11-02 | AC-11-008 | 11 · refresh indicator — stated poll interval | honesty gap: `/ws/dashboards` absent (verified); N-02 freshness vocabulary |
| RFP-S11-009 | The library SHALL expose exactly these 10 widgets; escape-hatch types (`custom`/`iframe`) are visually and semantically distinct | VOY-UIUX-F-11-03 | AC-11-009 | 11 · Widget Library — 10-card catalog (D) | `08 §4` Workshop widget catalog 60+ → curated 10 + escape hatch (`11 §3.2` SIMPLIFY) — depth over breadth, honest count |
| RFP-S11-010 | Each widget's config surface SHALL match its §3.2 row (no undocumented fields) | VOY-UIUX-F-11-03 | AC-11-010 | 11 · config slide-over (E) per widget type | `08 §4` Workshop widget-class parity |
| RFP-S11-011 | Action Form writes SHALL traverse `/approvals` + governed actions; no widget writes raw data | VOY-UIUX-F-11-03 | AC-11-011 | 11 · Inline Action Form widget — submit → approvals | `V2` write-back-with-approval parity (decision rooms); O-11 sole queue |
| RFP-S11-012 | Figure widgets SHALL render `unsourced`/`redacted` states per the F-09-05 contract — never fake data | VOY-UIUX-F-11-03 | AC-11-012 | 11 · Metric Card / XY Chart — `unsourced`/`■ redacted` states | `V2` AIP citations (`08 §5`); RFP-NF-008 no existence leak |
| RFP-S11-013 | Keyboard-only insertion and configuration SHALL reach the same result as drag-drop | VOY-UIUX-F-11-03 | AC-11-013 | 11 · palette keyboard insert path | RFP-NF-006 · WCAG 2.2 AA (annex §9–§12) |
| RFP-S11-014 | A widget alert SHALL carry metric + threshold + window bound to its widget and route a breach to topic 10 → notification; the agent may draft it, but enabling is human-only (REJECT-SELF) | VOY-11-901 | AC-11-901 | 11 · per-widget `Edit` — alert config (metric · threshold · window · route) | `benchmark §2.1` "widget alerts MISSING → Widget-level alerting → 10 topics" (must-clone match) |
| RFP-S11-015 | Every widget-alert create/enable/edit SHALL write a receipt (undo = new inverse receipt); a draft alert never renders as `ARMED` | VOY-11-902 | AC-11-902 | 11 · widget alert row — `◔ pending` vs `ARMED` states | register §1.1 receipts (CR7); honesty: proposal ≠ armed |
| RFP-S11-016 | The notebook→dashboard binding note SHALL render on bound widgets with source notebook + binding id; the binding engine SHALL be labeled `spec-only · gap` end-to-end; both lanes may propose a binding, but committing it is human-only (REJECT-SELF) | VOY-11-903 | AC-11-903 | 11 · bound-widget badge — "notebook X · binding id · `spec-only · gap`" | register §4.2 notebook-binding match row; honesty: binding engine absent (verified) |
| RFP-S11-017 | A missing binding feed SHALL render `unknown`, never a fake live binding | VOY-11-903 | AC-11-903 | 11 · bound-widget badge — `unknown` state | N-02 (O-45) cite |
| RFP-S11-018 | Agent-authored dashboard publish SHALL be a REJECT-SELF gate enforced twice: the `Publish` affordance hidden from the agent author AND the service refuses fail-closed with a denial receipt; a human owner/admin publishes with typed confirm; never autosave-to-published | VOY-11-904 | AC-11-904 | 11 · `Publish` control (human) — hidden for agent author + denial receipt | register §1.1 REJECT-SELF row (CR5); Palantir save/publish semantics (`08 §4`); O-39 |
| RFP-S11-019 | Schedule / subscribe / embed SHALL exist for published dashboards: schedule rows are summaries of 19's artifact with a deep link + the same gap string (unattended firing = `schedule_registration` approval item, `spec-only · gap` until the enum ships); subscriptions are per-user and receipted; embeds use governed tokens with human-only external recipients; enabling any of them is human-only (REJECT-SELF) | VOY-11-905 | AC-11-905 | 11 · schedule/subscribe/embed rows on published board | register §4.2 schedule/subscribe/embed match row (Databricks); RFP-S14 §3 enum gap |
| RFP-S11-020 | All widgets of a board SHALL read through ONE shared result cache with a stated freshness; each widget renders cache age and `stale`/`unavailable` per N-02 (`09 §8`) — stale never green, unknown never `0` | VOY-11-906 | AC-11-906 | 11 · per-widget cache-age chip + freshness note | register §4.2 shared-result-cache match row; N-02 (O-45) |
| RFP-S11-021 | The share dialog SHALL be Grant-on-Save: it enumerates exactly the grants saving will write (principal · role · scope) and writes them as receipts at save time; nothing is shared before save; every grant row deep-links to 15; an agent may propose a share, never apply it (REJECT-SELF) | VOY-11-907 | AC-11-907 | 11 · Share dialog — grant enumeration table + `Save` | register §4.1 MotherDuck Grant-on-Save adoption; register §1.1 receipts; O-20 role taxonomy (17) for `role` values |

## §3 HITL gates (G-row rulings touching this screen)

| Gate | Human-only verb | REJECT-SELF site (hidden affordance + service DENY) | Queue request_type (screen 14) |
|---|---|---|---|
| Dashboard publish (agent-authored) | `Publish` + typed confirm — human owner/admin (VOY-11-904) | the agent author's `Publish`: hidden + service DENY + denial receipt (enforced twice) | `config_change` (adjudication §5 — `spec-only · gap`; interim chip rule in RFP-S14 §3) |
| Widget-alert enable | `Enable` on screen 11 (detector governed by 10, O-26) | the drafting agent's `Enable`: hidden + DENY (AC-11-902 / AC-10-903) | `policy_change` (live enum) |
| Notebook→dashboard binding commit | `Commit binding` — human-only (VOY-11-903) | the proposing agent's commit: hidden + DENY | `config_change` (spec-only · gap — interim chip rule) |
| Schedule / subscribe / embed enable | `Enable schedule` / `Subscribe` / `Create embed` — human-only (VOY-11-905) | agent drafts only; enable DENY (REJECT-SELF) | `schedule_registration` (adjudication §5 — `spec-only · gap`; interim chip rule) |
| Share apply (Grant-on-Save) | `Save` in the Share dialog — human-only apply (VOY-11-907) | the proposing agent's apply: hidden + DENY | `grant_change` (adjudication §5 — `spec-only · gap`; interim chip rule) |
| Inline Action Form submit (write-back) | human `Submit` after approval; agent submits via queue only | agent never writes raw data (AC-11-011) | `action_execution` (live enum) |
| External iframe URL set | typed confirmation — human-only (annex §3.8) | agent never sets external URLs | not queued (human-only act) |
| Export (PDF/PNG) | human export via 21's governed contract (once the route registers) | agent request-only | `data_export` (live enum) |

## §4 Dual-drive + honesty obligations

**Both lanes (VOY-UIUX-D-01):** the agent lane authors the identical dashboard artifacts directly, runs the draft → published → archived lifecycle up to the gate, drafts widget alerts/bindings/schedules/shares and submits Action Forms through the queue; the human lane does all of it plus the human-only acts above. Agent analysis runs on **LLM (configurable, System Settings)** — zero model-brand strings (VOY-UIUX-D-02 / RFP-NF-005).

**Gap markers that MUST render on this screen:**
- **N-02 cite (O-45):** `unknown ≠ 0` / stale ≠ green is owned at `09 §8` and rendered here via the shared result cache chips (`stale`/`unavailable`, VOY-11-906) and `◆ unknown` workspace stats; the citation is preserved, the invariant never restated.
- `spec-only · gap` (verified absent): **widget alerts** (rule rides live pipeline but the type is forward), **notebook binding engine** (badge + label end-to-end), **schedule unattended firing** (`schedule_registration` until the enum ships), **shared export executor** (named once in 21, O-31).
- Honest-error obligations: `POST /dashboards/{id}/export` unregistered → "export unavailable" (AC-11-007); `/ws/dashboards` absent → stated polling interval (AC-11-008). Neither may render a fake success or a claimed live socket.
- Publish is a **confirmed step** — never autosave-to-published; a draft alert never renders `ARMED` (AC-11-902).
- Escaped-hatch widgets (`custom`/`iframe`) stay visually/semantically distinct; external iframe URLs are human-only.

## §5 Non-functional rows specific to this screen

| RFP ID | Obligation | Evidence / binding |
|---|---|---|
| RFP-S11-022 | No client-invented state anywhere: rows, widgets, comments, grants render exactly what the API returned | RFP-NF-001 · AC-11-001/005 · O-39 |
| RFP-S11-023 | Every mutation (save/publish/enable/grant/subscribe) writes a forward-only receipt; undo = new inverse receipt | RFP-NF-002 · AC-11-004/902/905/907 · register §1.1 |
| RFP-S11-024 | Role affordances are enforced server-side; hidden ≠ trusted; permission-filtered views never leak existence of unauthorized objects | RFP-NF-008 · AC-11-002 · AC-11-012 |
| RFP-S11-025 | All widget interactions SHALL be keyboard-reachable to result parity with pointer; status encodings carry glyph + text (never color-only), contrast ≥ 4.5:1 | RFP-NF-006 · WCAG 2.2 AA (annex §9–§12) · AC-11-013 |
| RFP-S11-026 | Every console action SHALL have a CLI verb and an agent (MCP) verb at parity; agent tool discovery is permission-filtered | RFP-NF-009 · `GET /v1/mcp-gateway/tools/list` |
| RFP-S11-027 | Freshness is always stated: cache age, poll interval, as-of timestamps; `unknown`/`unavailable` render as themselves — never `0`, never green | RFP-NF-001 · N-02 (`09 §8`) · AC-11-008/906 |

## §6 Out of scope / owned elsewhere (O-row deep links — never a second state machine)

- **O-31** governed export → screen 21 (menu = entry; shared executor named once in 21) · **O-39** notebook cells → screen 32 (one-directional 32→11) · saved queries → screen 03 · **schedule artifact** → screen 19 (rows are summaries) · **O-11** action-form writes → screen 14 · **O-20** role vocabulary → screen 17 · notification delivery → screen 10 (O-27) · grant rows deep-link to 15.
- **Detector ownership split:** 11 owns the widget-alert entry (VOY-11-901/902); screen 10 owns the pipeline, rule state and enable gate (VOY-10-904) — one pipeline, two entry points, zero duplicate state machines.
- Escaped-hatch custom code/iframe execution is not governed rendering — typed confirm + distinct visual class only.

## §7 Traceability completeness

Programmatic count (method: `grep -oE 'VOY-[A-Z0-9]+-[A-Z0-9-]+' docs/design/screens/11-workspaces-dashboards.md | sort -u`, complete IDs only): **10 VOY-\* requirement IDs** — VOY-UIUX-F-11-01, -02, -03, VOY-11-901, -902, -903, -904, -905, -906, -907.

**All 10 covered** (rows RFP-S11-001…-021: F-11-01 → 001–004 · F-11-02 → 005–008 · F-11-03 → 009–013 · 901 → 014 · 902 → 015 · 903 → 016–017 · 904 → 018 · 905 → 019 · 906 → 020 · 907 → 021; **zero uncovered**). **All 20 AC-\* covered** (AC-11-001…-013 + AC-11-901…-907; -903 serves rows 016–017, -904…-907 are bound inline in their VOY rows per the annex). Framework/doc IDs (VOY-UIUX-D-01, VOY-UIUX-D-02, VOY-DESIGN-08, VOY-DESIGN-10) are laws/parents bound via the master, outside the N = 10 requirement count. No requirement of this annex lacks a row; no row lacks a VOY-\* ID.
