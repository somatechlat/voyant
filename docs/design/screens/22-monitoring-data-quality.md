# VOY-UIUX-F-22 — Data Quality & Monitoring (expectations · anomalies · incidents)

**Compliance:** ISO/IEC/IEEE 29148:2018 · ISO 9241-11 · ISO 9241-210 · ISO/IEC 25010:2023 ·
WCAG 2.2 AA · EN 301 549
**Status:** Screen specification of record (forward screen — UI `spec-only`). Honesty markers used
throughout: `live` / `partial` / `spec-only · gap` / `[inferred]` / `[unverified]`, bound to the code
inventory of 2026-12-15. No claim in this file exceeds what the mounted routers and registered MCP
tools can prove. The expectations engine, anomaly detector and incident store are **NEW surfaces** —
their backends do not exist; every binding is `spec-only · gap` (§10).
**ID scheme:** requirements `VOY-22-<nnn>`; acceptance `AC-22-<nnn>`.
**Visual contract:** `docs/design/mockups/22-monitoring-data-quality.html` (token-locked mockup
presented for approval before build).
**Parent docs:** `screens/06a-scraper-hub.md` (skeleton mirrored here) · `screens/06e-scraper-cloud.md`
(§10 gap-register style, cited verbatim in §10) · `screens/10-streaming-alerting.md` (alert rules,
ack semantics, "stale ≠ green", "rules proposed by agents but never self-activated") ·
`screens/17-users-roles.md` (REJECT-SELF + shared receipts facts) · `screens/15-receipts-ledger.md`
(forward-only ledger; undo = inverse receipt) · `screens/21-data-sharing-marketplace.md` (blocked
share on blast radius) · `08-PALANTIR-BENCHMARK.md` (§8 must-clone #8/#6) ·
`research/leading-systems-benchmark.md` (§0 dual-drive law, §2.1 Lakehouse
Monitoring row, §2.2 peer coverage).
**Tokens:** `docs/design/tokens/voyant-tokens.json` referenced **by name only** (brand-500, surface,
border, tint, ok, warn, danger, info, mono, display, body) — raw hex is a gate violation.

---

## 1. Purpose + user stories

Data Quality & Monitoring is the **trust-and-truth surface** of the platform: expectations (rules)
check the data, an anomaly detector watches for drift, and incidents carry a human-confirmed
lifecycle. The screen enforces one non-negotiable semantics rule — **`unknown ≠ 0` · stale ≠ green** —
by **citing** invariant **N-02**, owned in `09 §8` (screens cite, never restate): a missing or
unreachable measurement renders `unknown`/`STALE`, never zero and never `OK`. The agent triages and
proposes; humans confirm (ack/assign/silence/close) and **sign** trust ratings. Root causes are
always labeled for what they are (`[inferred]` when reasoned, never presented as fact).

- **US-22-A** *Data operator:* "As an operator, I read the incident list at a glance (severity,
  asset, blast radius) and ack/assign/silence in one click — with the timeline behind every state."
- **US-22-B** *Data steward:* "As a steward, I author expectations (nulls, freshness, volume, custom
  SQL) and sign the trust rating of an asset myself — the signature is mine, not the agent's."
- **US-22-C** *Agent (operator role):* "As an agent with granted tools, I triage incidents, draft root
  causes marked `[inferred]` and propose rules — I never ack, silence, close or sign anything
  (REJECT-SELF)."
- **US-22-D** *Auditor:* "As an auditor, I verify that every incident transition is receipted and
  that the blast radius cited real lineage (dashboards, shares affected)."
- **US-22-E** *Analytics consumer:* "As a dashboard user, I see `STALE` badges where data is old and
  I never mistake a missing metric for a zero."

### 1.1 DUAL-DRIVE (VOY-UIUX-D-01) — agent lane / human lane / meeting points

| Lane | Surface on this screen | Powers | Limits |
|---|---|---|---|
| Agent-driven | Agent overlay (fab `Assistant`) + INBOX needs-you items; triage tool `voyant.quality.triage` `[unverified] · pinned at implementation` (visual contract mock §2 overlay) | triages incidents (severity hint, probable source, blast radius), drafts root-cause narratives labeled `[inferred]`, proposes new rules/alerts, runs checks within grants | **never acks, assigns, silences or closes an incident; never signs a trust rating** (human-only); never marks a human's needs-you item done; never approves its own request (REJECT-SELF, AC-AG-003 — affordance hidden + service DENY, parity `17 §1.1`); never self-activates a proposed rule (parity `10`); unpermitted tools invisible (fail-closed) |
| Human-driven | Tool-sheet (`New rule`, `Run checks`, `Ack incident`, `Assign`, `Silence`), incident row actions (`Ack`, `Assign`, `Silence`), expectations table, inspector lifecycle (`Close`), trust-rating signature | authors/edits expectations, confirms severity, drives the incident lifecycle (ack → assign → silence → close), signs trust ratings | every agent-drafted rule still passes the approval/activation gate (J4); a closed incident reopens only as a new state with its own receipt |

**Where the lanes meet:** (1) **approval gate** — agent rule proposals and agent triage notes surface
in the INBOX "needs-you" group and in `/approvals` (screen 14); (2) **shared receipts** — both lanes
write the same receipt shape (actor, lane, before/after, evidence links) into the one forward-only
ledger (screen 15); **undo = reopen** and is itself a new (inverse) receipt — never a silent revert
(parity `15`, `17 §1.1`).

**VOY-UIUX-D-02 (LLM-agnostic law):** the agent lane runs through an **LLM (configurable, System
Settings)**; no model branding appears in triage text, receipts or tool transcripts — provenance
chips name the *lane* ("agent draft", `[inferred]`), never a vendor.

### 1.2 Requirement register (shall)

| ID | Requirement (shall) | AC |
|---|---|---|
| VOY-22-001 | The expectations table shall render rule, asset, type, last-run age and status for at least: `nulls < 0.5%`, `freshness < 2h`, `rows ±30% baseline`, custom SQL (`unique(sku)`), with statuses `PASS` / `FAIL` / `STALE` / `DROP` | AC-22-001 |
| VOY-22-002 | The anomaly panel shall state its method (`z-score + seasonal baseline 30d`), sensitivity (`z ≥ 3`) and window (`3 h`), and shall surface `known unknowns` with the semantics `unknown ≠ 0 · sin datos = STALE, nunca OK` | AC-22-002 |
| VOY-22-003 | Incidents shall render severity (`HIGH` / `MED`), asset, delta evidence (e.g. `0.4% → 8.9% · z 4.2`), affected-asset count and the lifecycle `ack → assign → silence → close` with a per-incident timeline | AC-22-003 |
| VOY-22-004 | The incident inspector shall render detection time, asset, root cause (labeled `[inferred]` when reasoned), owner and blast radius resolved through lineage (dashboards and shares affected) | AC-22-004 |
| VOY-22-005 | Stale/unknown rendering shall follow invariant N-02 (`09 §8` — owned there, **cited here, never restated**): freshness breach renders `STALE` (stale ≠ green), missing measurement renders `unknown` — never `0`, never `OK` | AC-22-005 |
| VOY-22-006 | Asset trust ratings shall be **human-signed**; an agent may draft evidence for a rating but the signature affordance shall be human-only | AC-22-006 |
| VOY-22-007 | The agent lane shall triage, propose rules and draft root causes only; `ack`, `assign`, `silence`, `close` and trust-rating signature shall be human-only and REJECT-SELF enforced | AC-22-007 |
| VOY-22-008 | KPIs (active rules, open incidents, checks passing, median detect→ack) shall be computed only from verified feeds; failing feeds render `unavailable`/`unknown`, never fabricated numbers | AC-22-008 |
| VOY-22-009 | Every lifecycle transition shall write a receipt to the shared ledger (screen 15); reopening a closed incident is a new inverse receipt (undo = reopen) | AC-22-009 |
| VOY-22-010 | A blast radius that includes a `DRAFT` share shall mark it `BLOCK` ("NO publicar hasta resolver") and deep-link screen 21 | AC-22-010 |
| VOY-22-011 | Expectations, anomaly and incident bindings shall render `spec-only · gap` honesty labels (new surfaces, no verified backend); no affordance may imply a live rules engine | AC-22-011 |
| VOY-22-012 | The nine-state matrix (§6) shall be honored; `unknown`, `stale` and `optimistic` shall be distinct from `empty` and `complete` | AC-22-012 |
| VOY-22-013 | A **one-click freshness/completeness anomaly detection** control (Databricks match) shall attach a freshness or completeness monitor to an asset in one action, creating a visible rule instance here — agent-initiated one-click creation is a proposal (never self-activated); while no detector exists the control renders `spec-only · gap`, never a fake monitor | AC-22-013 |

**Single-owner register (overlap adjudication 2026-12-16, `research/2026-12-16-overlap-adjudication.md` §2 — restated here because this screen OWNS these capabilities):**
- **O-24 expectations/checks + incident lifecycle = THIS SCREEN.** The expectations/checks **object** and the **incident lifecycle** are owned here and the vocabulary is unified here: `PASS` / `FAIL` / `STALE` / `DROP` (VOY-22-001). `05` consumes these rule instances as build gates; `02`'s `Run checks` runs the same rule instances; `10` routes breaches. Never a second engine, never a second vocabulary (WARN/FAIL-style verdict names do not exist here).
- **O-25 freshness signal = THIS SCREEN** (the freshness expectation). `10`'s alert rules **route its breach only** — one freshness truth source.
- **O-26 / G-13 (both acks named in both files):** **notification-ack is owned by `10`** — an agent may ack its **OWN** notifications there; **incident** ack/close/sign is owned here and is **human-only** (VOY-22-006/007). The two acks are never conflated.
- **O-27 incidents from ANY detector:** incidents are created here from any detector — `10` rules · `02` drift · `05` failures — and every detector **deep-links the incident created here**; there is no second incident store.

## 2. High-fidelity annotated mock (shell nav + canvas + inspector + overlays)

Derived from `22-monitoring-data-quality.html`:

```
┌────────────────────────────────────────────────────────────────────────────────────────────────┐
│ A SHELL TOP BAR · Data Quality & Monitoring                                                     │
│   mono subtitle: expectations · anomalías · incidentes · freshness · unknown ≠ 0                 │
│   [Menú][Inspector][YACHAQ.AI] [Inbox 🔔]  MR María Ruiz · Admin · acme-prod                    │
├──────────────┬─────────────────────────────────────────────────────────────┬───────────────────┤
│ B SHELL NAV  │ C CANVAS — KPI STRIP (E)                                    │ D INSPECTOR       │
│  Operations  │  46 active rules · 3 open incidents (1 alto · 2 medios) ·     │  · incident       │
│   Mission    │  99.1% checks passing (2,412 checks / 24 h) ·                │  inc-441 · HIGH   │
│   Sources    │  11 min median detect→ack (agente detecta · humano           │───────────────────│
│   SQL        │  confirma)                                                  │ detected          │
│   Ontology   │─────────────────────────────────────────────────────────────│  hace 22 min · z  │
│   Pipelines  │ F INCIDENTS                                                 │  4.2              │
│   Scraper    │  inc-441 · nulls spike orders.refund_amount · 0.4% → 8.9% ·  │ asset             │
│   Streaming  │   z 4.2 · drift de conector · 3 assets      HIGH   [Ack]     │  orders.refund_   │
│  Build       │  inc-440 · freshness stale customers · 7 h sin datos ·      │  amount           │
│   Workspaces │   SLO 2 h · reduce el join en 03           MED    [Assign]   │ root cause        │
│  Agents      │  inc-438 · volume drop prices_ec · −38% filas vs baseline   │  connector schema │
│   Agents&MCP │   30d · sitio con rate-limit          MED    [Silence]       │  drift [inferred] │
│   Approvals ●3│─────────────────────────────────────────────────────────────│ blast radius      │
│   Receipts   │ G EXPECTATIONS · reglas                                     │  3 assets · 2     │
│   Evals  ◄   │  Rule              Asset                 Type    Last run   │  dashboards · 1   │
│  Govern      │  nulls < 0.5%      orders.refund_amount  nulls   12 min FAIL│  share            │
│   Governance │  freshness < 2h    customers             freshn. 12 min STALE│ owner             │
│   Admin      │  rows ±30% base    prices_ec             volume  1 h   DROP │  Diego Vásquez ·  │
│ [System      │  unique(sku)       prices_ec             custom  1 h   PASS │  Operator         │
│  healthy OK] │─────────────────────────────────────────────────────────────│───────────────────│
│              │ H ANOMALY DETECTION · z-score                               │ IMPACT · lineage  │
│              │  method      z-score + seasonal baseline 30d                 │  dashboards: Ops  │
│              │  sensitivity z ≥ 3 · ventana 3 h                            │  KPIs, Revenue —  │
│              │  known unknowns  unknown ≠ 0 · sin datos = STALE, nunca OK  │  refund metric ·  │
│              │  DUAL-DRIVE el agente propone reglas y triagea · cerrar,    │  badge STALE  IMPACT
│              │   silenciar y firmar el trust rating es humano              │  share andes-     │
│              │                                                             │  sales-agg —      │
│              │                                                             │  borrador · NO    │
│              │                                                             │  publicar   BLOCK │
│              │                                                             │  RECEIPT triage   │
│              │                                                             │  agente · ack/    │
│              │                                                             │  assign/close     │
│              │                                                             │  humanos ·        │
│              │                                                             │  unknown ≠ 0      │
├──────────────┴─┴───────────────────────────────────────────────────────────┴───────────────────┤
│ TOOL-SHEET · Tools · Data Quality & Monitoring — the agent drives the same tools via J4          │
│  [rule New rule] [play_arrow Run checks] [task_alt Ack incident] [person Assign]                 │
│  [notifications_off Silence] · collapse keyboard_arrow_down                                     │
└────────────────────────────────────────────────────────────────────────────────────────────────┘
```

**Overlay windows (from the same HTML):**

```
INBOX (Inbox 🔔 → window)                    ASSISTANT (fab auto_awesome → window)
▸ Needs you                                  TÚ: Hay un pico de nulos en orders — revísalo.
  · Grant request · explorador-01 ·            V: Triagué: orders.refund_amount pasó de 0.4% a
    9→12 tools · REJECT-SELF          [Approve]    8.9% de nulos en 3 h (z-score 4.2). Origen
    expira 2026-12-31                 [Reject]     probable: cambio de schema en el conector
  · Invitation · carlos@acme.ec ·               (drift detectado). Propongo regla de freshness +
    Analyst · aprobación humana       [Approve]  alerta; silenciar o cerrar es humano.
                                    [Reject]   TOOL voyant.quality.triage · 0.6s [unverified] · pinned at implementation
  · Mention · @maria en orders 1000-1099  [Open]  incident inc-441 · nulls 0.4% → 8.9% · z 4.2
▸ Updates & receipts                             source: connector schema drift · affected: 3
  · Receipt r-8847 · agents.list · solo           assets · rule proposal drafted
    lectura · ALLOW · sin mutación          V: RECEIPT incidente triageado por agente · decisión
  · Receipt r-8842 · ingest orders ·            humana: ack / assign / cerrar · undo = reabrir
    undo handle v1 · lineage edge activo
  · Policy stop · explorador-01 · run       COMPOSER: "Pide, propón o corrige — el agente
    detenido · revisa 06E                          opera con gobernanza…" [send arrow_upward]
  DUAL-DRIVE · mismo inbox para el agente ·
  voyant.inbox.list [unverified] · pinned at implementation ·
  cada decisión humana queda en el ledger
```

## 3. Layout regions (→ tokens)

| Region | Purpose | Geometry / tokens |
|---|---|---|
| A Shell top bar | Title, mono subtitle, pane toggles (`Menú`, `Inspector`, `YACHAQ.AI`), `Inbox` trigger, userchip | surface (elevated), sticky layer, display family title |
| B Shell nav | Global navigation (shipped sidebar; `Evals` active group per the mock) | sidebar 240px / 64px, surface (sidebar), body family |
| C Canvas | Scrollable content column | content padding, surface (page wash) |
| D Inspector | Incident detail: detected, asset, root cause `[inferred]`, blast radius, owner + impact | detail panel 400px → 48px, surface (card), mono values |
| E KPI strip | 4 tiles: active rules · open incidents · checks passing · median detect→ack | tile grid, surface (card), display values, mono captions |
| F Incidents | Row list: id · symptom · delta evidence · severity pill · one row action | row height 40px, border (divider); severity = icon + label + text (never color-only) |
| G Expectations | Table: Rule · Asset · Type · Last run · Status | `role="table"`, mono rule/asset cells, status pills (ok/warn/danger + text) |
| H Anomaly card | Method, sensitivity, `known unknowns` semantics + DUAL-DRIVE receipt | surface (card), mono kv rows, tint (receipt) band |
| Trust rating | Human-signed asset rating (signature control on the asset detail in the inspector; placement beyond the mock is `[inferred]`) | signature = name + timestamp + receipt id; `warn`/tint band when unsigned |
| Tool-sheet | Five screen tools; the same tools drive the agent lane (J4) | sheet, surface (elevated), grip + collapse handle |
| Inbox overlay | needs-you / updates & receipts (shared with the agent) | overlay panel, severity pills (ok/warn/danger/info) |
| YACHAQ.AI overlay | Agent chat; tool transcript renders tool name + duration + payload summary | overlay panel, mono tool block, tint (receipt) bands |
| Agent fab | `YACHAQ.AI` launcher (official YACHAQ mark) | brand-500 fill, round target ≥ 24×24 CSS px |

## 4. BUTTON / FUNCTIONALITY REGISTER (every control in the HTML mock)

| Control (label · icon) | Class | Enabled / disabled | Click behavior → resulting state change | Permission | Receipt written | Undo |
|---|---|---|---|---|---|---|
| `New rule` (rule) · tool-sheet | secondary | Enabled with `write:quality` `[unverified] · pinned at implementation`; disabled offline / policy-store degraded | Opens the expectation form (§5); submit creates the rule row with status `PASS`/`FAIL` after first run | Analyst+ (`write:quality`) | `rule-created` receipt | Disable/delete rule = inverse receipt |
| `Run checks` (play_arrow) · tool-sheet | primary | Enabled when ≥1 active rule and the check feed is reachable; disabled with `unknown` hint otherwise | Triggers a check run; table `Last run` refreshes; statuses recompute (`PASS`/`FAIL`/`STALE`/`DROP`) | Analyst+ | `checks-run` receipt (run id, counts) | Re-run = new receipt |
| `Ack incident` (task_alt) · tool-sheet | primary | Enabled on a selected un-acked incident; **hidden/disabled when REJECT-SELF applies**; **human-only** | `OPEN → ACKED`: owner context captured, detect→ack latency recorded on the KPI tile | Operator+ (human-only) | `incident-acked` receipt | Reopen (`OPEN`) = inverse receipt |
| `Assign` (person) · tool-sheet | secondary | Enabled on any open/acked incident; **human-only** | Opens assignee picker → incident owner set (e.g. Diego Vásquez · Operator) | Operator+ (human-only) | `incident-assigned` receipt | Reassign = new receipt |
| `Silence` (notifications_off) · tool-sheet | danger-outline | Enabled on ACKED incidents; typed confirm; **human-only** | Mutes notifications for a bounded window (duration required); incident stays visible, badge `SILENCED` | Admin (human-only) | `incident-silenced` receipt (window stated) | Un-silence = inverse receipt |
| Row `Ack` (task_alt) · incident `HIGH` | primary xs | Same rules as `Ack incident`; **hidden for the requesting principal** (REJECT-SELF) | Same `OPEN → ACKED` transition as the tool-sheet action | Operator+ (human-only) | `incident-acked` receipt | Reopen = inverse receipt |
| Row `Assign` (person) · incident `MED` | ghost xs | Enabled for Operator+; human-only | Assignee picker → owner set on the incident row + inspector | Operator+ (human-only) | `incident-assigned` receipt | Reassign = new receipt |
| Row `Silence` (notifications_off) · incident `MED` | ghost xs | Enabled for Admin; typed confirm; human-only | Bounded mute; row badge `SILENCED`; alerts stop, incident remains | Admin (human-only) | `incident-silenced` receipt | Un-silence = inverse receipt |
| `Close` (inspector lifecycle control) | primary | Enabled on ACKED (not SILENCED) incidents; **human-only** | `ACKED → CLOSED`; timeline note; blast-radius `BLOCK` on shares is lifted only by resolution evidence | Admin/Operator (human-only) | `incident-closed` receipt | **Undo = reopen** (new inverse receipt) |
| `Sign trust rating` (asset detail, human-only signature control) | primary | Enabled for human stewards; **hidden/disabled for agents** (REJECT-SELF) | Records the signed rating (value + signer + timestamp) on the asset | Analyst+ **human-only** | `trust-rating-signed` receipt | New signature supersedes (new receipt) |
| `Colapsar menú` (chevron_left) · pane-collapse | icon button | Always | Collapses the sidebar 240px → 64px (shell, screen 00) | any | none | re-expand |
| `Menú` (menu) · pane-toggle | ghost | Always | Toggles the menu pane (shell, screen 00) | any | none | — |
| `Inspector` (view_sidebar) · pane-toggle | ghost | Always | Toggles the detail panel 400px ↔ 48px | any | none | — |
| `YACHAQ.AI` (forum) · pane-toggle | ghost | Always | Opens/closes the YACHAQ.AI overlay | any | none | — |
| `Inbox` (notifications) · btn-icon | icon button | Always | Opens the Inbox overlay window | any | ack writes receipts (below) | ack undo = new receipt |
| `Colapsar inspector` (chevron_right) · detail-head | icon button | Always | Collapses the inspector to a 48px rail | any | none | re-expand |
| `Approve` (task_alt) · inbox grant-request item | primary xs | **Hidden when REJECT-SELF applies** | Approves the grant request (9 → 12 tools) | human approver | `grant-approved` receipt | revoke = new receipt |
| `Reject` (close) · inbox grant-request item | ghost xs | Enabled for human approver | Rejects the draft → `rejected` receipt; draft stays queryable | human approver | `grant-rejected` receipt | re-draft |
| `Approve` (task_alt) · inbox invitation item | primary xs | **Hidden when REJECT-SELF applies** | Approves the invitation (screen 17 flow) | human approver | `invitation-approved` receipt | revoke invite = new receipt |
| `Reject` (close) · inbox invitation item | ghost xs | Enabled for human approver | Rejects the invitation draft | human approver | `invitation-rejected` receipt | re-draft |
| `Open` (open_in_new) · inbox mention item | ghost xs | Always | Deep-links the comment thread (screens 04/14) | `read:comments` | read-only | — |
| `Minimize` (remove · js-min) · inbox/assistant windows | icon button | Always | Minimizes the overlay to its trigger | any | none | restore |
| `Close` (close · js-close) · inbox/assistant windows | icon button | Always | Closes the overlay window | any | none | re-open |
| `Maximize` (open_in_full · js-max) · assistant window | icon button | Always | Toggles the window between docked and full width | any | none | restore |
| `Send` (arrow_upward) · composer | primary (round) | Enabled when input non-empty; disabled offline | Sends the prompt to the agent lane → triage transcript + drafted artifacts (`pending-approval`) | granted tools only | `audit_id` per tool invocation | — |
| `Assistant` (auto_awesome) · agent-fab | primary (round) | Always | Opens the Assistant overlay (agent lane at parity) | any | per tool invocation | — |
| Tool-sheet collapse (keyboard_arrow_down) | icon handle | Always | Collapses/expands the tool-sheet | any | none | — |
| Expectations row (table row, not a button in the mock) | row link | Always | Selects the rule → inspector rule detail + run history | `read:quality` | read-only | — |
| KPI tile (stat link, not a button in the mock) | link | Always | Drills to the filtered list (rules / incidents) | `read:quality` | read-only | — |

**Mock button inventory (verbatim render strings from the HTML, HTML order — one row per `<button>`;
icon token + label as rendered): `chevron_left` (aria `Colapsar menú`) · `menu Menú` ·
`view_sidebar Inspector` · `forum YACHAQ.AI` · `notifications` (aria `Inbox`) · `task_alt Ack` ·
`person Assign` · `notifications_off Silence` · `chevron_right` (aria `Colapsar inspector`) ·
`remove` (window `Minimize`) · `close` (window `Close`) · `task_alt Approve` (inbox grant request) ·
`close Reject` (inbox grant request) · `task_alt Approve` (inbox invitation) · `close Reject` (inbox
invitation) · `open_in_new Open` · `rule New rule` · `play_arrow Run checks` · `task_alt Ack incident`
· `remove` (assistant `Minimize`) · `open_in_full` (assistant `Maximize`) · `close` (assistant
`Close`) · `auto_awesome` (aria `YACHAQ.AI`). Non-button interactive nodes rendered by the mock
(composer `Send` = icon `arrow_upward`, tool-sheet collapse = icon `keyboard_arrow_down`, userchip
`expand_more`) are specified in the register above for behavior parity.

## 5. Forms & fields

**Expectation form** (`New rule` / agent proposal — identical schema both lanes): `rule` (expression:
`nulls < 0.5%`, `freshness < 2h`, `rows ±30% baseline`, or custom SQL such as `unique(sku)`), `asset`
(ontology-qualified), `type` (`nulls` / `freshness` / `volume` / `custom`), `threshold` (typed;
freshness SLO default 2 h), `severity on breach` (`HIGH`/`MED`), `window` (default 3 h),
`baseline` (default 30 d seasonal). Validation: SQL must parse read-only (no DML); threshold required
for numeric types; a rule whose asset is unknown renders an inline reason and cannot save. Agent
proposals land as `pending-approval` — **never self-activated** (parity `10`).

**Assign dialog:** assignee (user picker, tenant-scoped), note (optional). **Silence dialog:** typed
confirm + mandatory duration (bounded) + reason. **Close dialog:** resolution note (mandatory) +
evidence link (receipt/lineage). **Trust-rating signature:** rating value + optional rationale; the
signer identity and timestamp are recorded by the system, not authored by the signer.

**Inbox filters:** group (needs-you / updates & receipts), actor (human/agent), severity.
**Incident list filters:** severity, status (`OPEN`/`ACKED`/`SILENCED`/`CLOSED`), asset, owner.

## 6. State matrix (all nine states)

| State | Rendering rule |
|---|---|
| **empty** (no rules, no incidents) | Editorial voice (display family, italic): "Define tu primera expectativa de calidad" + `New rule` CTA; incident list replaced by the voice, not a bare empty grid; KPI `open incidents` renders `0` **only** when the feed confirms zero |
| **loading** | Skeleton rows/tiles (slow shimmer) + `aria-live="polite"`; lifecycle buttons disabled |
| **partial** | Rules table renders while the anomaly feed lags: anomaly card shows "data up to hh:mmZ" freshness note; one failing tile never blanks the strip |
| **error** | Check-run failure → row `Last run` shows `unavailable` + last-success time; lifecycle failure restores the prior state with request id — never a half-transitioned incident |
| **permission-denied (403/401)** | Hard denial card: reason (`read:quality` / `write:quality` / tenant binding), request id, "no data shown" — never an empty list. JWT ↔ `X-Tenant-ID` mismatch → 403 `tenant-binding` card |
| **stale** | Freshness breach renders `STALE` (never green, never zero); metrics older than their SLO carry `stale` badge + capture time (stale ≠ green, parity `10 AC-10-009`) |
| **unknown** | Missing/unreachable measurement renders `unknown` — **never `0`, never `OK`** (VOY-22-005, N-02); `checks passing` renders `unknown` when the check feed fails |
| **optimistic** | **Not used for lifecycle transitions.** `Ack`/`Assign`/`Silence`/`Close` render only after 2xx + receipt; meanwhile the row shows `pending` — ack state changes are optimistic **only** on 2xx (parity `10 §ack`) |
| **complete** | All incidents resolved with signed trust ratings: quiet state; timeline complete; `BLOCK` badges on shares lifted by resolution evidence only |

## 7. Keyboard & focus map

| Key | Action |
|---|---|
| `Cmd+K` | Command palette: "new rule …", "ack inc-…", "assign …", "open share andes-sales-agg" |
| `Cmd+Enter` | Confirm the focused dialog (New rule / Assign / Silence / Close) |
| `/` | Focus the incident/rule filter |
| `G` then `R` / `G` then `I` / `G` then `S` | Go to Rules / Incidents / Shares (21) |
| `I` | Toggle the Inbox overlay |
| `↑` / `↓` | Traverse incident rows, rule rows and inbox items |
| `A` / `G` / `X` (on an incident row) | Ack / asSign / silence (muted) — lifecycle keys **absent for agents** |
| `A` / `R` (on an inbox item) | Approve / Reject — **absent when REJECT-SELF applies** |
| `Esc` | Close overlay/dialog; second `Esc` restores focus to the invoking control |
| `?` | Keyboard-map overlay |

Focus order: A → B → C (E → F → G → H) → tool-sheet → D (inspector) → overlays; the agent fab is last
(shell law `00`). Focus ring: 2px brand-500 + 2px offset, always visible (2.4.7).

## 8. Permission & tenant matrix

| Action | Admin | Operator | Analyst | Viewer | Service-account |
|---|---|---|---|---|---|
| View rules, incidents, anomaly panel | ✔ | ✔ | ✔ | ✔ (own tenant) | ✔ if `read:quality` + permitted tool |
| Create/edit expectation (form or agent tool) | ✔ | ✔ | ✔ | ✖ | ✔ **propose only** (draft tool, granted; never self-activated) |
| Run checks | ✔ | ✔ | ✔ | ✖ | ✔ within grants |
| Ack / Assign / Silence / Close incident | ✔ | ✔ (silence = Admin) | ✖ | ✖ | ✖ **never** (human-only; AC-AG-003 hidden + service DENY) |
| Approve an agent rule proposal | ✔ **if not the proposer** (REJECT-SELF) | ✔ if not the proposer | ✖ | ✖ | ✖ **never** |
| Sign trust rating | ✔ | ✔ | ✔ **human-only** | ✖ | ✖ **never** (VOY-22-006) |
| Draft root-cause narrative | ✔ | ✔ | ✔ | ✖ | ✔ (always labeled `[inferred]` until confirmed) |
| Export incident/timeline evidence | ✔ | ✔ | ✔ | ✔ (read-only export = receipted) | ✖ (approval-routed) |

Tenant rule: every route is tenant-scoped (`X-Tenant-ID` bound to JWT; mismatch 403). Cross-tenant
incident/rule/asset ids → 404/403, never a leak. Blast-radius lineage resolution is tenant-scoped
(never traverses another tenant's dashboards or shares).

## 9. AGENT CONTRACT (this screen)

- **Tools invocable here (registered via `POST /mcp-gateway/tools/call`):**
  `voyant.quality.triage` `[unverified] · pinned at implementation` (mock transcript — triage +
  evidence + rule proposal), `voyant.quality` `[unverified] · pinned at implementation` (draft
  expectations, registered family per `02`/`04`/`05`),
  `voyant.quality.rules.propose|list` `[unverified] · pinned at implementation`,
  `voyant.quality.checks.run` `[unverified] · pinned at implementation`,
  `voyant.incidents.list|get` `[unverified] · pinned at implementation`,
  `voyant.lineage` `[unverified] · pinned at implementation` (blast-radius resolution),
  `voyant.inbox.list` `[unverified] · pinned at implementation` (mock),
  `voyant.sql` `[unverified] · pinned at implementation` (root-cause queries).
  **All spellings `[unverified] · pinned at implementation`** — exact names pinned from
  `GET /mcp-gateway/tools/list` at build time. Unpermitted tools are **invisible** (fail-closed,
  `09 §1`); DENY is terminal per call.
- **Grant model:** `execute:tool:<name>` scoped leases (subject, resource, tenant, expiry) per
  `07 §3`; triage runs only inside active leases.
- **Approval-required:** every proposed rule or alert (never self-activated, parity `10`); any
  incident write beyond read; evidence exports.
- **Forbidden moves (human-only):** `Ack`, `Assign`, `Silence`, `Close`, trust-rating signature —
  the agent may propose each but never perform it (**REJECT-SELF** — hidden affordance + service DENY
  + denial receipt, parity `17 §9`); marking a human's needs-you item done; presenting a root cause as
  fact (must carry `[inferred]` until a human confirms); seeing secrets; cross-tenant identifiers;
  silent retry after DENY.
- **Receipts:** every gateway invocation returns `audit_id`; rule creation, check runs, lifecycle
  transitions and trust signatures all write receipts to the shared ledger (screen 15) with
  before/after and evidence links; **undo = reopen** (inverse receipt, forward-only).
- **Plan provenance / VOY-UIUX-D-02:** triage text and rule proposals are labeled by lane
  ("agent draft · `[inferred]`") and the model behind the lane is **LLM (configurable, System
  Settings)** — no vendor name in any surface or receipt.

## 10. API bindings + GAP REGISTER

**Gap register (honest, per inventory 2026-12-15 — style parity: `screens/06a` §10 ·
`screens/06e` §10):** the expectations engine, anomaly detector and incident store are **NEW
surfaces** — no rules/incidents router exists in the mounted inventory today. Every binding below is
`spec-only · gap` unless a verified anchor is named.

| Surface | Binding | Status | Used by |
|---|---|---|---|
| Expectations CRUD / run | `POST|GET /v1/quality/rules…`, `/checks/run` (spellings `[unverified] · pinned at implementation`) | **`spec-only · gap` — no verified backend** | Expectations table, `New rule`, `Run checks` |
| Anomaly detection | `GET /v1/quality/anomalies` `[unverified]` | **`spec-only · gap`** (method/sensitivity are design constants until a detector exists) | Anomaly card |
| Incidents lifecycle | `POST|GET /v1/quality/incidents…` `[unverified]` | **`spec-only · gap`** | Incident list, inspector, lifecycle buttons |
| Blast radius (lineage) | lineage traversal via `voyant.lineage` `[unverified] · pinned at implementation` | `partial` — lineage graph exists (`09`); dashboards/shares impact resolution `[inferred]` | Inspector impact card |
| Trust ratings | `POST /v1/quality/assets/{id}/trust-rating` `[unverified]` | **`spec-only · gap`** | Signature control |
| Quality profiling anchor | `voyant.quality` `[unverified] · pinned at implementation` (registered tool family) | `registered` in the MCP inventory; screen semantics above it are `spec-only · gap` | Agent drafts |
| Alerting anchor | `/alerting` notification + acknowledge routes (per `10`) | `live` for notifications/ack; incident semantics here are separate and `spec-only · gap` | Inbox updates, KPI detect→ack |
| Agent tool gateway | `GET /mcp-gateway/tools/list`, `POST /mcp-gateway/tools/call` | `live` | Agent lane (§9) |

Additional honesty rules: `46 active rules`, `2,412 checks / 24 h` and `11 min median detect→ack`
are mock exemplars — real tiles are computed only from verified feeds `[inferred]` and render
`unknown`/`unavailable` when feeds fail (VOY-22-008); root cause is rendered with its `[inferred]`
marker until a human confirms it; no affordance implies a scheduled checker exists where none does.

## 11. Benchmark traceability (`08-PALANTIR-BENCHMARK.md` §8 · `research/leading-systems-benchmark.md` §2.1, §2.2)

**Palantir must-clone (`08-PALANTIR-BENCHMARK.md` §8):** **#8** health checks w/ severity escalation
+ auto-issues + dynamic-scope monitoring — implemented by the expectations table (§5) with
severity-on-breach, auto-issued incidents from failed checks and blast-radius dynamic scope resolved
through lineage; **#6** lineage graph as ops console — implemented by the blast-radius impact card
(dashboards + shares affected, `09`). Clone decision: **CLONE+AGENTIC** — the health-check spine is
cloned; the agent triage lane and the human-only confirmation gates are Voyant's additions.

| Requirement ID | Screen surface | Benchmark anchor | Why we differ |
|---|---|---|---|
| VOY-22-001 | Expectations (nulls/freshness/volume/custom SQL) | §2.1 "Lakehouse Monitoring (data quality/health)" row (`partial` platform-wide — RFP: quality monitors) + Monte Carlo / Great Expectations-class peers (§2.2). This screen's expectations/anomaly/incident surfaces are `spec-only · gap` (§10) — honesty note: NEW surface, no verified rules engine or detector behind them | Rule authoring is dual-drive (agent proposes, human activates) and every rule carries a receipt |
| VOY-22-002 | Anomaly panel (z ≥ 3, 3 h window, 30 d baseline) | §2.1 drift-monitors gap (same "Lakehouse Monitoring" row); peer anomaly surfaces (§2.2); status `spec-only · gap` — honesty note: method/sensitivity are design constants `[inferred]` until a detector exists | Method and sensitivity are stated on-screen; `known unknowns` semantics are normative, not a footnote |
| VOY-22-003 | Incidents + lifecycle + timeline | Grafana/Datadog-style severity grouping (research §3) + Airflow/Dagster-class ops lists (§2.2) | Lifecycle transitions are human-only and receipted; agents triage but never confirm |
| VOY-22-004 | Root cause `[inferred]` + blast radius | §2 Unity Catalog lineage "impact before change" | The inference marker is part of the UI contract — reasoning is never laundered into fact |
| VOY-22-005 | `STALE` / `unknown ≠ 0` | §2.1 quality monitors + `10 AC-10-009` "stale ≠ green" | Missing data renders `unknown`, never `0`/`OK`, product-wide |
| VOY-22-006 | Human-signed trust ratings | Peer data-catalog trust/ownership surfaces (Atlan/Alation-class, research §3) | Signature is a human act with a receipt; agents may draft evidence only (REJECT-SELF) |
| VOY-22-007 | Agent triage lane | §0 dual-drive law | Every confirmation is human; the agent's draft stays queryable with its `audit_id` |

**Where we exceed:** no benchmark peer couples anomaly detection with lineage blast radius *and*
forward-only receipts, REJECT-SELF, explicit `[inferred]` root-cause labeling and an `unknown ≠ 0`
rendering law enforced by acceptance criteria — and rules are **proposed by agents but activated by
humans**, with the whole lifecycle (Ack/Assign/Silence/Close) and the trust-rating signature kept
**human-only** (AC-22-006/007) instead of auto-acknowledged by the monitor itself.

## 12. Flows — J4 dual-drive (agent lane AND human lane at parity)

**Agent lane:**

```mermaid
sequenceDiagram
  actor H as Human (Operator)
  participant S as Screen 22
  participant A as Agent (LLM — configurable, System Settings)
  participant G as MCP gateway
  participant L as Receipts ledger (15)
  H->>A: "Hay un pico de nulos en orders — revísalo"
  A->>G: voyant.quality.triage [unverified] · pinned at implementation (evidence, z-score, blast radius)
  G-->>A: audit_id + triage inc-441 + rule proposal (pending-approval)
  A->>S: triage rendered · root cause [inferred] · needs-you item
  Note over A,H: REJECT-SELF — the agent can never Ack / Silence / Close / Sign
  H->>S: row Ack (human-only) → ACKED · detect→ack latency recorded
  S->>L: incident-acked receipt (actor=human, evidence links)
  Note over S: undo = reopen (inverse receipt — forward-only ledger)
```

**Human lane (parity):**

```mermaid
sequenceDiagram
  actor H as Human (Data steward)
  participant S as Screen 22
  participant P as Policy / lineage (AEGIS)
  participant L as Receipts ledger (15)
  H->>S: tool-sheet New rule → same expectation schema as agent proposals
  H->>S: rule nulls < 0.5% on orders.refund_amount + Run checks
  S->>P: evaluate checks + resolve blast radius (dashboards/shares)
  P-->>S: FAIL · z 4.2 · blast radius 3 assets (share andes-sales-agg → BLOCK)
  H->>S: Ack → Assign → Close · Sign trust rating (human-only)
  S->>L: incident lifecycle receipts + trust-rating-signed receipt
  Note over S,L: BLOCK on the DRAFT share lifts only on resolution evidence (→ 21)
```

Lane rule: both lanes produce the **identical artifact schema and receipt shape** (parity
`17 §1.1`); only the actor field differs. Ack/Assign/Silence/Close and trust-rating signature exist
solely in the human lane and are labeled as such (VOY-22-006/007).

**Complete action flowchart — every §4 module action, entry points → decision points → human-only
gates (label `human-only`) → fail-closed branches (label `fail-closed`) → receipt writes:**

```mermaid
flowchart TD
  E1[Entry - tool-sheet New rule]
  E2[Entry - tool-sheet Run checks]
  E3[Entry - tool-sheet Ack incident]
  E4[Entry - tool-sheet Assign]
  E5[Entry - tool-sheet Silence]
  E6[Entry - inspector Close]
  E7[Entry - Sign trust rating on asset detail]
  E8[Entry - row Ack Assign or Silence]
  E9[Entry - agent lane - Assistant composer send]
  E10[Entry - INBOX Approve or Reject]
  ES[Entry - read-only and shell affordances - rule row select - KPI drill - pane toggles - window controls - no receipt]
  D1{Actor is the agent principal}
  A0[Agent path - triage with root cause marked inferred - rule proposal pending-approval - never self-activated]
  H1[Human path - expectation form identical schema both lanes - rule asset type threshold severity window baseline]
  D2{Proposal passes schema validation}
  F1[fail-closed - proposal rejected with a stated reason - nothing persisted]
  M1[Meeting point - INBOX needs-you and approvals 14 - rules proposed by agents activated by humans]
  M2[Meeting point - triage draft lands on the incident - queryable with audit_id]
  D3{Human activator is not the proposer}
  F2[fail-closed - REJECT-SELF - affordance hidden - service DENY - denial receipt]
  G1[human-only - Activate rule]
  R1[Write rule-created receipt to ledger 15]
  D4{Check feed reachable}
  F3[fail-closed - unknown ≠ 0 - missing measurement renders unknown - never 0 - never OK]
  C1[Checks run - statuses recompute to PASS FAIL STALE or DROP]
  R2[Write checks-run receipt - run id and counts]
  D5{Rule breach or anomaly detected}
  U2[Quiet state - table refreshed - no incident]
  I1[Incident created - severity delta evidence - auto-issue]
  D6{Blast radius touches a DRAFT share}
  F4[fail-closed - share BLOCK - NO publicar hasta resolver - deep-link screen 21]
  U3[Incident open - timeline active - human drives the lifecycle]
  DA{Human actor and REJECT-SELF does not apply on Ack}
  G2[human-only - Ack OPEN to ACKED - detect to ack latency recorded]
  R3[Write incident-acked receipt]
  DB{Human actor and REJECT-SELF does not apply on Assign}
  G3[human-only - Assign owner]
  R4[Write incident-assigned receipt]
  D8{Typed confirm and bounded silence duration}
  F5[fail-closed - Silence blocked without a bounded duration]
  DC{Human actor and REJECT-SELF does not apply on Silence}
  G4[human-only - Silence - badge SILENCED - incident stays visible]
  R5[Write incident-silenced receipt - window stated]
  D9{Incident is ACKED and not SILENCED}
  F6[fail-closed - Close disabled outside the lifecycle]
  DD{Human actor and REJECT-SELF does not apply on Close}
  G5[human-only - Close with resolution note and evidence]
  R6[Write incident-closed receipt]
  DE{Human actor and REJECT-SELF does not apply on signature}
  G6[human-only - Sign trust rating - the signature is the human act]
  R7[Write trust-rating-signed receipt]
  DF{Human approver is not the proposer}
  R8[Write grant-approved or grant-rejected receipt]
  UNDO[Undo is reopen - a new inverse receipt - forward-only ledger]
  E1 --> D1
  E9 --> D1
  D1 --> A0
  D1 --> H1
  A0 --> D2
  A0 --> M2
  D2 --> F1
  D2 --> M1
  H1 --> R1
  M1 --> D3
  D3 --> F2
  D3 --> G1
  G1 --> R1
  E2 --> D4
  D4 --> F3
  D4 --> C1
  C1 --> R2
  R2 --> D5
  D5 --> U2
  D5 --> I1
  I1 --> D6
  M2 --> D6
  D6 --> F4
  D6 --> U3
  E3 --> DA
  E8 --> DA
  DA --> F2
  DA --> G2
  G2 --> R3
  E4 --> DB
  DB --> F2
  DB --> G3
  G3 --> R4
  E5 --> D8
  D8 --> F5
  D8 --> DC
  DC --> F2
  DC --> G4
  G4 --> R5
  E6 --> D9
  D9 --> F6
  D9 --> DD
  DD --> F2
  DD --> G5
  G5 --> R6
  E7 --> DE
  DE --> F2
  DE --> G6
  G6 --> R7
  E10 --> DF
  DF --> F2
  DF --> R8
  R6 -.-> UNDO
  R7 -.-> UNDO
```

Every `human-only` node above is unreachable by the agent principal (AC-22-007) and every
`fail-closed` node denies or renders `unknown` with a receipt — never a fabricated number
(`unknown ≠ 0`, VOY-22-005); every `R*` node writes into the one forward-only ledger of screen 15
(VOY-22-009), and undo is always reopen-as-new-receipt.

## 13. Accessibility (WCAG 2.2 AA · EN 301 549)

- Focus ring 2px brand-500 + 2px offset, always visible (2.4.7); §7 order is the DOM order.
- Color never the only signal (1.4.1): severity and status = icon + label + text (`HIGH`/`MED`,
  `PASS`/`FAIL`/`STALE`/`DROP`); `BLOCK`/`IMPACT` badges carry text.
- Contrast: body text (body family) on surface (card) AA; brand text uses the AA text step of the
  brand ramp. `STALE`/`unknown` states are distinguishable without color (icon + word).
- Live regions: incident arrivals and KPI refresh `aria-live="polite"`; lifecycle confirmations and
  denial banners `role="alert"`.
- Tables: `role="table"` with `aria-label`; mono cells expose full values to screen readers (no
  truncation without an accessible full value on focus).
- Motion: `prefers-reduced-motion: reduce` honored (2.3.3 / 2.2.2); targets ≥ 24×24 CSS px (2.5.8).
- Language: ES-EC / EN strings mirror the mock; dates and ages localized; long asset names wrap, never
  clip; German-length labels wrap.

## 14. Telemetry + acceptance criteria

Telemetry (to `/alerting` + audit): `quality.rule_created`, `quality.checks_run`,
`quality.incident_detected`, `quality.incident_acked`, `quality.incident_assigned`,
`quality.incident_silenced`, `quality.incident_closed`, `quality.incident_reopened`,
`quality.trust_rating_signed`, `quality.stale_banner_shown`, `quality.unknown_rendered`. Every event
carries tenant, actor (user/agent) and lane; agent events carry `audit_id` (VOY-UIUX-D-01 receipts law).

| AC | Statement |
|---|---|
| AC-22-001 | The expectations table renders rule, asset, type, last-run age and status for `nulls < 0.5%`, `freshness < 2h`, `rows ±30% baseline` and custom SQL `unique(sku)` with `PASS`/`FAIL`/`STALE`/`DROP` pills (icon + text). |
| AC-22-002 | The anomaly panel states `z-score + seasonal baseline 30d`, `z ≥ 3`, window `3 h`, and renders `known unknowns: unknown ≠ 0 · sin datos = STALE, nunca OK`. |
| AC-22-003 | Incidents render `HIGH`/`MED` severity, delta evidence (`0.4% → 8.9% · z 4.2`), affected counts and the full `ack → assign → silence → close` lifecycle with a timeline; transitions are human-only. |
| AC-22-004 | The inspector renders detection time, asset, owner, root cause **with its `[inferred]` marker preserved until human confirmation**, and blast radius resolved through lineage (`3 assets · 2 dashboards · 1 share`). |
| AC-22-005 | Freshness breach renders `STALE` (stale ≠ green); missing measurements render `unknown` — never `0` and never `OK`; a failing feed renders `unavailable` with last-success time (N-02, `09 §8` — cited, never restated). |
| AC-22-006 | Trust ratings record signer identity and timestamp from the system; the signature control is hidden/disabled for agents and a service-side DENY is enforced (REJECT-SELF). |
| AC-22-007 | The agent can triage and propose only: `Ack`, `Assign`, `Silence`, `Close` and signature affordances are absent for the agent principal, and any attempt returns a denial receipt (AC-AG-003). |
| AC-22-008 | KPIs are computed only from verified feeds; `checks passing` and `median detect→ack` render `unknown`/`unavailable` on feed failure — never fabricated numbers. |
| AC-22-009 | Every lifecycle transition writes a receipt (actor, lane, before/after, evidence) to the ledger; closing then reopening a closed incident produces a new inverse receipt (undo = reopen, forward-only). |
| AC-22-010 | A blast radius touching a `DRAFT` share renders `BLOCK` with "NO publicar hasta resolver" and deep-links screen 21; the block lifts only on resolution evidence. |
| AC-22-011 | Expectations/anomaly/incident bindings render `spec-only · gap`; no affordance implies a live rules engine; mock KPI exemplars never render as live metrics without a verified feed. |
| AC-22-012 | All nine states (§6) render per spec; `unknown`, `stale`, `empty` and `complete` are visually and textually distinct; lifecycle changes are never optimistic (2xx + receipt only). |
| AC-22-013 | The one-click freshness/completeness monitor control creates a visible rule instance + receipt; agent-initiated creation lands as `pending-approval` (never self-activated); with no detector backend the control renders `spec-only · gap` — never a fake monitor (Databricks match row). |
