# VOY-29 — Security Ops (agentic SIEM · Detection as Code · triage · hunt · IOC · compliance)

**Compliance:** ISO/IEC/IEEE 29148:2018 · ISO 9241-11 · ISO 9241-210 · ISO/IEC 25010:2023 ·
WCAG 2.2 AA · EN 301 549
**Status:** **Screen specification of record (this document)** for `29-security-ops`. Honesty markers
used throughout: `live` / `partial` / `spec-only · gap` / `[inferred]` / `[unverified]`. **There is
no backend for this module**: every Security-Ops endpoint below is `spec-only · gap` (§9) — nothing
is invented as verified. Only the governance spine (receipts 15 · approvals 14 · `/audit` ·
`/lineage`) is cited `live` where the 2026-12-15 inventory proves it.
**ID scheme:** requirements `VOY-29-<nnn>`; acceptance `AC-29-<nnn>`.
**Visual contract:** `docs/design/mockups/29-security-ops.html` (source of truth for the UI — every
button, pill and Spanish copy string in this spec is quoted from it).
**Parent docs:** `02-UIUX-SPEC.md` (VOY-UIUX-D-01 dual-drive, VOY-UIUX-D-02 LLM-agnostic) ·
`09-AGENTIC-ADMIN.md` (§8 states, AC-AG-003 REJECT-SELF) · `10-FLOWS.md` (J4) ·
`15-receipts-ledger.md` (forward-only ledger; undo = new receipt) · `screens/22-monitoring-data-quality.md`
(incident-lifecycle sibling format) · `08-PALANTIR-BENCHMARK.md` (§8 must-clone #7/#8/#12/#14/#18) ·
`research/leading-systems-benchmark.md` (§0 dual-drive law, §2.1 AI-governance row, §2.1a Lakewatch row).
**Tokens:** `docs/design/tokens/voyant-tokens.json` referenced **by name only** — raw hex is a gate
violation. The LLM behind YACHAQ.AI is **LLM (configurable, System Settings)** — VOY-UIUX-D-02.

---

## 1. Purpose + user stories

Security Ops is the **agentic SIEM surface**: telemetry ingestion health (sources, volume, OCSF-class
normalization, retention), **Detection as Code** (rules as versioned drafts with automated tests),
an **agent-first triage queue** (the agent triages and proposes severity; a human confirms and only a
human closes), incident timelines with linked observables, **NL hunt** (query → shown translation →
SQL + results, read-only), IOC matching, generic SIEM/SOAR/EDR/XDR integrations and compliance report
exports. Every triage, deploy, hunt and export writes a receipt; undo is a new receipt.

**Ownership (adjudication `research/2026-12-16-overlap-adjudication.md` O-27 · O-40).** This screen is
a **detector**: incidents are created by 22's incident lifecycle from ANY detector (O-27) and this
screen **deep-links 22's incident** — one incident id, one lifecycle, never a second incident store.
The human-only rules below stand unchanged (VOY-29-002/003/004/005): triage confirm, close and rule
deploy are human-only; where 29 shows a close affordance it invokes 22's single close action (one
receipt id) or deep-links it. Documents appear here as **citations only** (doc id + its receipt —
O-40's owner is 25): no parse, no extraction, no PII treatment on this screen.

- **US-29-A** *SOC analyst:* "As an analyst, I open `alert-9041`, read the agent's evidence (47
  attempts, 3 new IPs), press `Confirmar`, and I alone press `Cerrar` when the incident is done."
- **US-29-B** *Detection engineer:* "As an engineer, I author `brute-force-ssh.det` as a draft, run
  `Tests` (12/12 pass), and press `Deploy` — the agent may draft rules but never deploys its own."
- **US-29-C** *Agent (operator role):* "As an agent with granted `voyant.security.*` tools, I
  normalize events, triage alerts, propose severity and draft rules — I never close my own triage and
  never deploy (REJECT-SELF)."
- **US-29-D** *Auditor:* "As an auditor, I replay the incident timeline, the hunt translation and
  every receipt (r-9114…), and I see exactly which compliance export was produced when and by whom."

### 1.1 DUAL-DRIVE (VOY-UIUX-D-01) — agent lane / human lane / meeting points

| Lane | Surface on this screen | Powers | Limits |
|---|---|---|---|
| Agent-driven | YACHAQ.AI chat + tool-call cards (`voyant.security.triage` et al., §8) over the same canvas/inspector; INBOX needs-you items | drafts detection rules + tests, normalizes events, triages alerts with evidence, proposes severity, drafts IOC candidates and report narratives, runs read-only hunts within grants | never closes its own triage or incident (AC-AG-003 REJECT-SELF); never deploys rules; never blocks IOCs; never binds integration credentials; never sees secrets; unpermitted tools invisible (fail-closed) |
| Human-driven | Tool-sheet (`New rule draft` · `Run hunt` · `Triage alert` · `Propose severity` · `Export report`), rule table `Tests`/`Deploy`, triage `Confirmar`/`Cerrar`, hunt `Run hunt`/`Ver SQL`, IOC `Bloquear IOC`, `Conectar`, `Exportar informe`/`Agendar`, inspector `Confirmar triage`/`Cerrar incidente`/`Asignar` | authors and edits rules, runs tests, deploys versions, confirms/closes alerts and incidents, executes hunts, blocks IOCs, binds integrations, exports/schedules compliance reports | unattended agent drafts still pass the human gates (J4); credential binding stays human-only (`09 §6`) |

**Where the lanes meet:** (1) **the triage gate** — the agent writes the triage record
(`alert-9041 · severidad propuesta CRIT · evidencia adjunta`) and the human presses `Confirmar` or
`Cerrar`; closing is **human-only** and the affordance is hidden from the requester-agent; (2) **rule
promotion** — an agent-authored draft (`branch draft/agent`) is proven by `Tests` and promoted only by
the human `Deploy` gate (§4); (3) **shared receipts** — both lanes write the same receipt shape
(actor, lane, before/after, policy verdict, undo handle) into the one forward-only ledger (15); undo is
always a **new receipt** (`revert rule` / `reopen incident`), never a silent edit. Secrets never appear
in either lane.

### 1.2 Requirement register (shall)

| ID | Requirement (shall) | AC |
|---|---|---|
| VOY-29-001 | The screen shall render telemetry ingestion status per source (volume/24h, normalization ratio, lag, retention) with `Ver flujo` detail | AC-29-001 |
| VOY-29-002 | Detection rules shall be versioned drafts (repo-style list: rule, branch, tests, version, state) with per-rule `Tests` results shown pass/fail | AC-29-002 |
| VOY-29-003 | `Deploy` shall be **human-only**; an agent-issued deploy is refused fail-closed with a denial receipt | AC-29-003 |
| VOY-29-004 | The triage queue shall show agent-triaged alerts with severity + evidence, and `Confirmar` shall be the human confirmation of the agent's triage | AC-29-004 |
| VOY-29-005 | The agent shall never close its own triage or incident (REJECT-SELF, AC-AG-003) — affordance hidden **and** service fail-closed | AC-29-005 |
| VOY-29-006 | The incident inspector shall show a timeline of events with linked observables (IP, hash, domain) traceable to 04 | AC-29-006 |
| VOY-29-007 | `Run hunt` shall show the NL → DSL → SQL translation before execution, run read-only, and write a receipt | AC-29-007 |
| VOY-29-008 | IOC matching shall list indicators with feed provenance and hits; `Bloquear IOC` shall be **human-only** enforcement — and the `human-only` marker renders **inside the affordance** (control label/badge, e.g. `Bloquear IOC · solo humano`), never prose-only | AC-29-008 |
| VOY-29-009 | Integrations shall name connector classes generically (SIEM · SOAR · EDR · XDR) and credential binding shall be **human-only** (`Conectar`) with no secret ever rendered — the `human-only` marker renders **inside the affordance** (`Conectar · solo humano`), never prose-only | AC-29-009 |
| VOY-29-010 | Compliance exports shall be receipted (`Exportar informe`, `Agendar`) and `Agendar` shall disclose its runner gap (`spec-only · gap`) | AC-29-010 |
| VOY-29-011 | Every write on this screen shall emit a receipt to the shared ledger (15) and undo shall be a new forward-only receipt | AC-29-011 |
| VOY-29-012 | Degraded/denied/offline states shall fail closed: no deploy, no close, no hunt execution without policy-store verdicts | AC-29-012 |
| VOY-29-013 | The module's object chain shall mirror the Lakewatch parity shape — datasources → rules → signals → alerts → cases — each stage deep-linking the next, with the incident/case record owned by 22 (O-27) | AC-29-013 |
| VOY-29-014 | The rule wizard shall carry **MITRE ATT&CK tags** (tactic · technique) on every draft, rendered in the rule row and the wizard; untagged drafts are visible as untagged, never silently prettied | AC-29-014 |
| VOY-29-015 | Hunts shall be **self-logging**: the hunt query itself writes its audit row (meta-audited) — every search observes itself (Palantir `08` §7/#18 parity) | AC-29-015 |
| VOY-29-016 | **Log access shall be governed like data** (Palantir adoption): log reads pass the same AEGIS policy classes + cell sovereignty as datasets, are permission-filtered and themselves receipted | AC-29-016 |
| VOY-29-017 | Documents cited in triage/hunt evidence shall render as doc id + receipt only (O-40 owner = 25) — this screen never parses, extracts or treats PII | AC-29-017 |

## 2. High-fidelity annotated mock (from `29-security-ops.html`)

```
┌────────────────────────────────────────────────────────────────────────────────────────────┐
│ A TOPBAR · Security Ops · [Menú][Inspector][YACHAQ.AI] · 🔔 Inbox · userchip María Ruiz     │
├──────────────┬───────────────────────────────────────────────────────────┬─────────────────┤
│ B SHELL NAV  │ C KPIs · 1.24 B eventos/24h · 37 alertas · 6 min · 128 reg │ K INSPECTOR     │
│  (canon      │───────────────────────────────────────────────────────────│  incidente      │
│  20/22)      │ D TELEMETRY INGESTION · fuentes                           │  inc-2210 CRIT  │
│  Governance ◄│  edr-endpoints 412 M ev/d · OCSF 99.8% · lag 12s   [Ver   │  timeline 09:41│
│   (anchor)   │  netflow-edge 606 M ev/d · OCSF 98.1%    flujo]×4        │  09:58 10:03    │
│  Approvals   │  idp-auth 88 M · OCSF 94.2% · DEGRADED                   │  observables 3  │
│  Receipts …  │  cloud-audit 121 M · LIVE                                 │  IPs 1 hash …   │
│              │───────────────────────────────────────────────────────────│─────────────────│
│              │ E DETECTION RULES AS CODE · repo                           │ propuesta agente│
│              │  brute-force-ssh.det draft/agent 12/12 v7 [Deploy]        │ severity CRIT   │
│              │  exfil-dns-tunnel.det main 9/9 v3 [Tests]                  │ runbook contenc.│
│              │  impossible-travel.det 2 FAIL BLOCKED [Tests]             │ REJECT-SELF     │
│              │  "Deploy es human-only · jamás despliega su propia regla" │ [Confirmar      │
│              │───────────────────────────────────────────────────────────│  triage]        │
│              │ F TRIAGE QUEUE · alert-9041 CRIT [Confirmar][Cerrar]      │ [Cerrar         │
│              │  alert-9038 HIGH · alert-9033 MED · evidencia por fila    │  incidente]     │
│              │───────────────────────────────────────────────────────────│ [Asignar]       │
│              │ G HUNT · NL → DSL → SQL · read-only · sovereignty cells   │                 │
│              │  consulta NL · traducción dsl · SQL generado   [Run hunt]  │                 │
│              │  [Ver SQL]                                                │                 │
│              │ H IOC MATCHING · 45.9.x.x IP 12 hits [Bloquear IOC] ×3    │                 │
│              │ I INTEGRACIONES · SIEM✓ SOAR✓ EDR○ XDR○ [Conectar]        │                 │
│              │ J COMPLIANCE · ISO 27001 · LOPDP · GDPR                   │                 │
│              │  [Exportar informe] [Agendar]                             │                 │
├──────────────┴───────────────────────────────────────────────────────────┴─────────────────┤
│ L TOOL-SHEET · Tools · Security Ops: [New rule draft][Run hunt][Triage alert]               │
│    [Propose severity][Export report] · "YACHAQ.AI drives the same tools via J4"             │
│ M OVERLAYS · YACHAQ.AI chat (tool-call voyant.security.triage + RECEIPT) · Inbox            │
│    (Approve / Reject / Open · "the agent reads the same inbox")                             │
└────────────────────────────────────────────────────────────────────────────────────────────┘
```

## 3. Layout regions (→ tokens, by name only)

| Region | Purpose | Geometry / tokens |
|---|---|---|
| A Topbar | Title `Security Ops`, 3 pane-toggles, INBOX bell, userchip | `layout.content-padding`, `theme.light.surface-elevated`, `zIndex.sticky` |
| B Shell nav | Canon sidebar block copied byte-verbatim from 20/22; nearest anchor `Governance` active; screen reached via ⌘K deep link `/security-ops` | `layout.sidebar-width` (240px) / `layout.sidebar-collapsed` (64px), `theme.light.surface-sidebar` |
| C KPIs | 4 tiles: eventos/24h · alertas abiertas · mediana detect→triage · reglas | `.kpis` grid, `typography.display` numbers, `theme.light.text-secondary` captions |
| D Telemetry ingestion | Source rows (class, volume, normalization ratio, lag, `Ver flujo`) | `layout.table-row-height` rows, `.indicator` ok/warn + text label |
| E Detection rules as code | Repo table (Rule · Branch · Tests · Version · Estado · `Deploy`/`Tests`) + DUAL-DRIVE receipt | `typography.family.mono` rule ids, `radius.full` status pills, `theme.light.brand-tint` on the draft row |
| F Triage queue | Agent-triaged alerts with severity + evidence + `Confirmar`/`Cerrar` | severity `.indicator` danger/warn/info + text, `theme.light.danger-bg` on CRIT |
| G Hunt | NL query → translation → SQL + `Run hunt` / `Ver SQL` | `surface-input` code lines, `typography.family.mono` |
| H IOC matching | Indicator · type · feed provenance · hits · `Bloquear IOC` | dtable rows, `layout.table-row-height` |
| I Integrations | Generic connector chips (SIEM · SOAR · EDR · XDR) + `Conectar` | `.chips` / `.chip.on`, `theme.light.border-default` |
| J Compliance | Frameworks + last report + `Exportar informe` / `Agendar` | `.card` + `.kv`, receipt note |
| K Inspector | Incident timeline, observables, agent proposal, `Confirmar triage`/`Cerrar incidente`/`Asignar` | `layout.detail-panel-width` (400px) → 48px, `theme.light.surface-input` |
| L Tool-sheet | Five screen tools (same tools the agent drives via J4) | bottom sheet, `shadow.glass`, `radius.lg` corners |
| M Overlays | YACHAQ.AI chat window + Inbox window (shared controls) | `zIndex.modal`, `role="dialog"` pattern |

## 4. Buttons & controls (button-label parity with the mockup)

(The `solo humano` in-affordance markers of VOY-29-008/009 and the MITRE tag column are additions
from the 2026-12-16 adjudication/competitive rows — **the visual-contract mockup predates them and
needs a matching mockup pass**; until then they carry `spec-only · gap` like the rest of the module.)

| Control | Class | Behavior |
|---|---|---|
| `Ver flujo` (per source row) | ghost xs | Opens source flow detail (volume, normalization ratio, lag, retention) in the inspector; read-only + receipt |
| `Tests` (per rule row) | ghost xs | Runs the rule's test suite and refreshes the pass/fail cell (`12/12 PASS` · `2 FAIL`); no production write |
| `Deploy` (rule row) | primary xs | Promotes a tested draft to `DEPLOYED` — **human-only** gate; agent-issued equivalent refused fail-closed (REJECT-SELF) |
| `Confirmar` (triage row) | primary xs | Human confirms the agent's triage (severity + evidence) → `triage_confirmed` receipt |
| `Cerrar` (triage row) | danger xs | Closes the alert — **human-only**; hidden from the requester-agent (AC-AG-003); undo = `reopen` receipt |
| `Run hunt` (hunt card) | primary xs | Executes the translated query read-only after the translation is shown; sovereignty-blocked cells stay blocked |
| `Ver SQL` (hunt card) | ghost xs | Reveals the full translated SQL for review before/after execution |
| `Bloquear IOC` (IOC row) | ghost xs | Adds the indicator to the blocklist — **human-only** enforcement; the affordance itself carries the `solo humano` marker (VOY-29-008); agent gets a denial receipt |
| `Conectar` (integrations) | ghost xs | Binds connector credentials — **human-only** (`09 §6`); the affordance itself carries the `solo humano` marker (VOY-29-009); no secret is ever rendered |
| `Exportar informe` | ghost xs | Generates the compliance report (ISO 27001 · LOPDP · GDPR) → `report_exported` receipt |
| `Agendar` | ghost xs | Schedules the export — **`spec-only · gap`**: no scheduler runner exists (parity `06e` gap) |
| `Confirmar triage` (inspector) | primary xs | Same as `Confirmar` for the open incident (inc-2210) |
| `Cerrar incidente` (inspector) | danger xs | Closes the incident — **human-only**; REJECT-SELF; undo = `reopen incident` receipt |
| `Asignar` (inspector) | ghost xs | Assigns an owner (`carlos@acme.ec`) → `incident_assigned` receipt |
| `New rule draft` (tool-sheet) | sm | Opens the rule-draft form (§5) — same artifact in both lanes |
| `Run hunt` (tool-sheet) | sm | Same as hunt `Run hunt` |
| `Triage alert` (tool-sheet) | sm | Starts a triage for the selected alert (agent drafts; human confirms) |
| `Propose severity` (tool-sheet) | sm | Records a severity proposal (`CRIT → mantener`) awaiting the human decision |
| `Export report` (tool-sheet) | sm | Same as `Exportar informe` |
| `Menú` / `Inspector` / `YACHAQ.AI` (topbar) | pane toggles | Collapse/expand shell nav, detail panel, chat (shell law `00`) |
| `Inbox` bell (aria-label `Inbox`) | icon button | Opens the shared inbox overlay (parity `14`) |
| Chat/inbox shared controls | overlay window | `js-min` · `js-max` · `js-close` window controls; inbox rows `Approve` / `Reject` / `Open`; composer + `arrow_upward` send; `YACHAQ.AI` fab (aria-label `YACHAQ.AI`); sidebar/detail `chevron_left`/`chevron_right` pane-collapses |

## 5. Forms & fields

**Rule draft form** (tool-sheet `New rule draft` / branch `draft/agent`):

| Field | Mockup value | Rule |
|---|---|---|
| `rule_id` | `brute-force-ssh.det` | `typography.family.mono`; Detection-as-Code filename convention `[inferred]` |
| `branch` | `draft/agent` or `main` | drafts never sit on `main`; promotion = human `Deploy` |
| `log_source` | `idp-auth · OCSF class Authentication` | normalization target is OCSF-class; class names `[unverified]` |
| `condition` | `count(auth.fail) >= 40 within 22m by src_ip` | DSL shape `[inferred]`; pinned at implementation |
| `severity` | `CRIT` | enum CRIT/HIGH/MED/LOW; agent **proposes**, human confirms |
| `mitre` | `TA0006 · T1110` | MITRE ATT&CK tactic · technique tags (VOY-29-014); rendered on the rule row + wizard; missing tags render `untagged`, never invented |
| `tests` | `12/12 PASS` | automated tests are mandatory before `Deploy` enables ("Detection as Code with automated testing and deployment") |
| `version` | `v7` | monotonic; version history is the receipt chain |

**Hunt form (§5 of mockup G):** `consulta NL` (`inicios de sesión desde IPs nuevas…`) · `traducción`
(`dsl: auth.login where ip.first_seen …`) · `SQL generado` (`SELECT user, ip, ts FROM ocsf.auth …`) ·
`alcance` (`read-only · 90 d retención · celdas con sovereignty bloqueadas`). Translation is **always
shown before execution** (confirm-before-write, Palantir §8 #12 analogue).

**Incident inspector (K):** `detectado` (`hace 22 min · regla v6 · 47 eventos`) · `timeline`
(`09:41 primer intento · 09:58 lockout · 10:03 alerta`) · `observables` (`3 IPs · 1 hash · 1 dominio ·
linked en 04`) · `impacto` (`host srv-billing-02 · sovereignty activa`) · `owner` (`sin asignar`) ·
proposal rows (`severity CRIT → mantener`, `runbook sugerido · contención de host`).

**Integration form (I):** connector class (SIEM · SOAR · EDR · XDR) · credential slot (human-only,
never rendered) · rotation policy (`rotación 90 d`).

**Object chain (Lakewatch parity, VOY-29-013):** datasources (D) → rules (E) → signals (rule fires)
→ alerts (F) → cases (K). Each stage deep-links the next; the **case/incident record is 22's**
(O-27) — the inspector's incident header shows 22's incident id and deep-links its lifecycle instead
of carrying a second one. **Hunt self-logging (VOY-29-015):** the hunt query itself writes its audit
row (meta-audited). **Log-access governance (VOY-29-016):** any log read on this screen (source
flows, hunt results, audit feeds) is governed like data — AEGIS classes + cell sovereignty +
permission filter + its own receipt.

## 6. State matrix (all states per `09 §8` + flow states)

| State | Rendering rule |
|---|---|
| **empty** | Editorial voice (`typography.family.editorial`, italic): "Sin alertas — la cola de triage está vacía"; no fabricated alerts or rules |
| **loading** | Skeleton rows (`theme.light.surface-card-hover`, `motion.duration.slow` shimmer) + `aria-live="polite"` |
| **denied (403/401)** | Hard denial card: reason (`execute:tool:…` / tenant binding), request id, "no data shown"; JWT↔`X-Tenant-ID` mismatch → 403 card |
| **degraded (policy-store down)** | Fail-closed banner `theme.light.warning-bg`: "Governance unavailable — deploy, close and hunt execution are denied"; `Deploy`/`Cerrar`/`Run hunt` disabled; no optimistic results |
| **partial-data** | Source normalization below threshold renders `warn` with ratio (`OCSF 94.2%` · `drift de schema`); unknown ≠ 0 (parity `22`): missing data renders `STALE`, never `OK` |
| **pending-approval** | Agent-drafted deploy/triage decisions carry the `PENDING` chip + Approvals (14) link; timeout returns the item with an `expired` receipt — never auto-approved |
| **conflict** | Two engineers editing one rule draft → conflict banner with both revisions, `Amend` / `Overwrite` (typed confirm); agent fix drafts create a new revision, never clobber; undo = `revert rule` new receipt |
| **offline** | Event-stream drop → `Offline` badge within `motion.duration.slow`; mutating buttons disabled; last data labeled with capture time |
| **long-text / i18n** | ES-EC/EN strings wrap at `spacing.4`; rule ids truncate + full value on focus (title + aria-label); locale dates (`14:32:08 UTC`) |

**Alert lifecycle (flow states):** `agent-triaged` (evidence + proposed severity) → `confirmed`
(human `Confirmar`) → `incident open` (timeline) → `closed` (human `Cerrar` — REJECT-SELF for the
agent) → undo = `reopen` (new receipt). Nothing auto-closes; nothing closes itself.

## 7. Permission & tenant matrix

| Action | Tenant admin | Detection engineer | SOC analyst | Auditor | Agent (API principal) |
|---|---|---|---|---|---|
| View sources / rules / queue / IOC / audit | ✔ | ✔ | ✔ | ✔ | ✔ read-only within grants |
| Author/edit rule drafts + tests | ✔ | ✔ | ✔ (draft only) | ✖ | ✔ draft via granted tools |
| `Deploy` rule | ✔ (`write:security`) | ✔ **if not the requester** (REJECT-SELF) | ✖ | ✖ | ✖ **never** (AC-AG-003; affordance hidden) |
| `Confirmar` triage | ✔ | ✔ | ✔ | ✖ | ✖ (proposes only) |
| `Cerrar` alert / incident | ✔ | ✔ **if not the requester** | ✔ **if not the requester** | ✖ | ✖ **never closes its own triage** |
| `Run hunt` / `Ver SQL` | ✔ | ✔ | ✔ | ✔ (read-only) | ✔ granted tool only, read-only |
| `Bloquear IOC` | ✔ | ✔ | ✔ | ✖ | ✖ **never** (enforcement is human-only) |
| `Conectar` / rotate credentials | **human-only** (`09 §6`) | ✖ | ✖ | ✖ | ✖ **never sees secrets** |
| `Exportar informe` / `Agendar` | ✔ | ✔ | ✔ | ✔ + export | ✔ draft only; execution gated |

Tenant rule: every route is tenant-scoped (`X-Tenant-ID` bound to JWT; mismatch 403, fail-closed).

## 8. AGENT CONTRACT (this screen)

- **Tools invocable here (via `POST /mcp-gateway/tools/call`):** `voyant.security.rule.draft|test`,
  `voyant.security.triage`, `voyant.security.hunt`, `voyant.security.severity.propose`,
  `voyant.security.ioc.propose`, `voyant.security.report.draft` (mockup-pinned card
  `voyant.security.triage`). Registry spellings are `[unverified]` and pinned at implementation from
  `GET /mcp-gateway/tools/list`. Unpermitted tools are **invisible** (fail-closed, `09 §1`).
- **Powers:** normalize events (OCSF-class targets), draft rules + tests, triage alerts with cited
  evidence, propose severity, propose IOC candidates, run read-only hunts within grants, draft
  compliance-report narratives.
- **Limits (normative):** **REJECT-SELF** — the agent never closes its own triage or incident, never
  presses `Deploy`, `Cerrar`, `Bloquear IOC` or `Conectar` (AC-AG-003): affordance hidden **and**
  service refuses fail-closed with a denial receipt. Hunts are read-only; a hunt that would touch
  sovereignty-blocked cells returns them blocked, not masked-as-empty.
- **Execution honesty:** `Tests` are isolated suite runs (no production write); `Run hunt` writes no
  rows; the UI never presents a proposal as a decision. DENY is terminal per call (no silent retry).
- **Forbidden moves:** never see/set/echo secrets; never close/assign on the human's behalf; never
  claim simulated execution as real; never mark a human's approval item done.
- **Receipts:** every gateway invocation returns `audit_id`; each draft, test, triage, deploy, hunt,
  IOC decision and export writes a receipt + lineage edge to ledger 15. Denied calls emit no lineage
  (the tool never ran) and are recorded as denial receipts. Undo = `reopen incident` / `revert rule` —
  a **new** receipt.

## 9. API bindings (`spec-only · gap` — no Security-Ops backend exists)

| Mount | Routes | Status | Used by |
|---|---|---|---|
| `/v1/security` (`spec-only · gap`) | GET `/sources` `/rules` `/alerts` `/incidents/{id}` `/iocs` · POST `/rules` `/rules/{id}/test` `/rules/{id}/deploy` `/alerts/{id}/triage` `/alerts/{id}/close` `/hunt` `/iocs/{id}/block` `/integrations/{id}/connect` `/reports/export` `/reports/schedule` | **`spec-only · gap` — designed, not built; nothing verified** | Entire screen |
| MCP gateway (`live` spine) | `voyant.security.*` tools (§8) via `POST /mcp-gateway/tools/call` | `live` gateway · tool naming `[unverified]` | Agent lane tool-cards |
| Governance | `/approvals` `/audit` `/lineage` (14/15/09) | `live` (governance spine) | Approval gates, receipts, observables lineage |
| Streaming/intake | event intake for sources (02/10 analogue) | `[unverified]` for this module | `D` telemetry ingestion rows |

**Gap register (honest):**
- **No SIEM backend:** ingestion, detection engine, hunt engine and IOC store are `spec-only · gap`
  end-to-end; the mockup's volumes (`1.24 B ev/24h`), ratios and timings are **illustrative**
  `[unverified]` and must not be read as measured.
- **`Agendar` has no runner:** scheduled compliance exports are storage-only until a scheduler exists
  (same gap family as `06e` cron storage-only).
- **Query translation** is designed for **LLM (configurable, System Settings)** with the SQL shown
  before execution; the translation quality gate is `[inferred]` — nothing claims verified accuracy.
- **OCSF normalization** ratios are design targets; the normalizer itself is `[unverified]`.

## 10. Honesty register

| Claim in UI/spec | Marker | Truth |
|---|---|---|
| Event volumes, lags, ratios (KPI + rows) | `[unverified]` | Illustrative mockup data — no telemetry backend |
| `dsl:` hunt translation shape | `[inferred]` | DSL design shape; engine unimplemented (`spec-only · gap`) |
| Rule `condition` syntax | `[inferred]` | Detection-as-Code convention pinned at implementation |
| `OCSF normalized 99.8%` | `spec-only · gap` | Normalizer not built |
| Connector classes SIEM/SOAR/EDR/XDR | `live` naming only | Generic classes — no vendor strings; no connector backend (`spec-only · gap`) |
| `Agendar` scheduled export | `spec-only · gap` | No scheduler runner |
| Governance receipts/approvals/lineage | `live` | Verified spine (2026-12-15 inventory) |
| Everything else on `/v1/security` | `spec-only · gap` | Designed surface, no verified backend — nothing invented as verified |

## 11. Benchmark traceability + why-we-differ

**Palantir must-clone (`08-PALANTIR-BENCHMARK.md` §8):** **#7** Branch → Proposal → Checks → Merge —
mapped to Detection-as-Code promotion: agent drafts on `draft/agent`, `Tests` prove it, the human
`Deploy` merges (REJECT-SELF enforced twice); **#8** health checks w/ severity escalation + auto-issues
— mapped to the triage queue with severity + evidence and auto-opened incidents; **#14** session
debugging timeline (events, raw context, trace, logs) — mapped to the incident timeline with linked
observables; **#12** typed agent tool picker + confirm-before-write + citations — mapped to
hunt translation shown before execution; **#18** Audit Explorer w/ self-logged searches — mapped to
hunt + query receipts (every search audit-logges itself).

**Databricks Lakewatch class (`research/leading-systems-benchmark.md` §2.1a row "Lakewatch SIEM ·
CustomerLake CDP"):** their words — "The agentic SIEM built for machine speed defense"; "Detection as
Code with automated testing and deployment"; agents automate "rule authoring, data normalization and
triage". Register status at 2026-12-16: **MISSING** for Voyant ("decision: CUT/pending — outside
current 28-screen scope"). **This screen reopens that row as a governed surface** and it is
`spec-only · gap` end-to-end (§9) — honest: we ship the *contract* first. Related §2.1 row: AI
governance class "detect anomalies like prompt injection, jailbreaks or unusual access patterns in
real time" — `partial` (09/22) — Voyant's agent-activity monitoring is an RFP item, not a claim here.

| Requirement ID | Screen surface | Benchmark anchor | Why we differ |
|---|---|---|---|
| VOY-29-001 | Telemetry ingestion status | §2.1a Lakewatch "data normalization" automation — `MISSING` → `spec-only · gap` | Normalization is shown with its honest ratio and drift; unknown ≠ 0 |
| VOY-29-002/003 | Detection rules as code + tests + `Deploy` | §2.1a "Detection as Code with automated testing and deployment" — `MISSING` → `spec-only · gap` | Tests gate the deploy and **deploy is human-only**; the agent's own rules never self-promote |
| VOY-29-004/005 | Triage queue + REJECT-SELF | §2.1a "rule authoring, data normalization and triage" agent automation — `MISSING` | Voyant's agent triages but a human confirms and only a human closes (AC-AG-003) |
| VOY-29-006 | Incident timeline + observables | §8 #14 session debugging timeline — CLONE+AGENTIC | Timeline events carry receipts and sovereignty impact |
| VOY-29-007 | Hunt NL → SQL + translation shown | §8 #12 confirm-before-write + citations — CLONE+AGENTIC | Translation is displayed before execution and every hunt is receipted |
| VOY-29-008/009 | IOC list + generic integrations | §2.1a "machine speed defense" class — `MISSING` | Enforcement and credentials stay human-only; connectors named as classes, never vendors |
| VOY-29-010 | Compliance exports | §2.1 System tables (audit) `partial` row | Exports are receipted and their scheduling gap is labeled |
| VOY-29-013 | Object chain datasources → rules → signals → alerts → cases | `research/2026-12-16-exceeds-register.md` §4 (CR6 Lakewatch agentic-SIEM parity rows) — MATCH | We match Lakewatch's shape and gate it: the case record is 22's (one incident lifecycle, O-27) and every stage link is receipted |
| VOY-29-014 | MITRE-tagged rule wizard | CR6 Lakewatch rule-authoring parity — MATCH | Tags render truthfully (`untagged` stays visible); drafts never self-deploy (VOY-29-003) |
| VOY-29-015 | Self-logging hunt | `08-PALANTIR-BENCHMARK.md` §8 **#18** self-logged searches — CLONE | The hunt observes itself: the query is an audit row, not just its results |
| VOY-29-016 | Log-access governance (logs governed like data) | Palantir adoption (log access governed as data, `research/competitive/vendor/palantir-aip-gotham.md`) — ADOPT | Log reads get the same AEGIS + sovereignty + receipt treatment as any dataset read |
| VOY-29-017 | Document citations (doc id + receipt only) | Adjudication O-40 (owner = 25) | One parser, one PII treatment in the product — this screen only cites |
| VOY-29-008/009 | `solo humano` marker inside the affordance | Exceeds-register §1.5 "Human-only typed-confirm deploys … human-only" (CR5) | The human-only rule is labeled where the hand goes, not buried in prose |

**Where Voyant exceeds:** forward-only receipts with undo-by-new-receipt on every triage/deploy/hunt ·
REJECT-SELF enforced in UI (hidden affordance) and service (fail-closed) · human-only deploy, close,
IOC enforcement and credentials, labeled instead of hidden · sovereignty/DSR cells blocked in hunts ·
fail-closed policy engine (DENY terminal). Lakewatch automates detection and triage; Voyant governs
who may decide. **Octoparse:** no row applies — web-data collection is out of this module's scope.

## 12. Flows — J4 dual-drive + Mermaid

**(a) COMPLETE ACTION FLOWCHART** — every module action, fail-closed + human-only gates labeled:

```mermaid
flowchart TD
  A[Entry - tool-sheet or row or inbox or YACHAQ.AI chat] --> B[New rule draft]
  B --> C[Rule draft v7 on branch draft/agent]
  C --> D[Tests - automated rule suite]
  D -->|12 of 12 pass| E[Deploy enabled]
  D -->|2 fail| F[Draft returns with evidence - fail-closed no deploy]
  F --> C
  E --> G{Deploy - HUMAN ONLY gate}
  G -->|reject| H[Reason recorded - draft kept]
  G -->|approve| I[Rule deployed - version pinned]
  I --> J[Receipt write - rule_deployed to ledger 15]
  A --> K[Ver flujo - telemetry source panel]
  K --> L[Source health + OCSF ratio + lag shown]
  L --> M[Receipt write - source_viewed read-only]
  A --> N[Triage alert - agent triage with evidence]
  N --> O[Propose severity - agent proposal CRIT]
  O --> P{Confirmar triage - human confirms severity}
  P -->|confirm| Q[Receipt write - triage_confirmed]
  P -->|reject| R[Alert back to queue - agent re-triages]
  Q --> S[Incident timeline - events + linked observables]
  S --> T[Asignar - owner set]
  T --> U[Receipt write - incident_assigned]
  S --> V{Cerrar incidente - HUMAN ONLY}
  V -->|agent attempts close| W[Fail-closed - denial receipt - affordance hidden]
  V -->|human closes| X[Receipt write - incident_closed - undo = reopen receipt]
  A --> RA[Cerrar alerta - HUMAN ONLY - REJECT-SELF]
  RA -->|agent| W
  RA -->|human| RB[Receipt write - alert_closed - undo = reopen receipt]
  A --> Y[Run hunt - NL query entered]
  Y --> Z[Translation shown - NL to DSL to SQL]
  Z --> AA{Execute hunt - read-only}
  AA -->|policy deny| AC[Fail-closed - no rows - denial receipt]
  AA -->|allow| AB[Hunt results - sovereignty cells blocked]
  AB --> AD[Receipt write - hunt_executed]
  Z --> AE[Ver SQL - full translated SQL shown]
  AE --> AD
  A --> AF[Bloquear IOC - HUMAN ONLY enforcement]
  AF -->|agent| W
  AF -->|human| AG[Receipt write - ioc_blocked - undo = unblock receipt]
  A --> AH[Conectar integracion - HUMAN ONLY credentials]
  AH -->|human| AI[Receipt write - integration_connected - secret never rendered]
  A --> AJ[Exportar informe - tool-sheet Export report - compliance export]
  AJ --> AK[Receipt write - report_exported]
  A --> AL[Agendar - schedule export]
  AL --> AM[Receipt write - report_scheduled - spec-only gap no runner]
```

- Lane rule (J4): draft → test → **human deploy**; triage → **human confirm** → **human close**;
  hunt → translation shown → read-only execution. Every human-only gate is fail-closed: an
  agent-issued `Deploy`/`Cerrar`/`Bloquear IOC`/`Conectar` is refused with a denial receipt (AC-AG-003).

**(b) AGENT-LANE** (YACHAQ.AI triages the mockup's SSH spike):

```mermaid
sequenceDiagram
  participant H as Human
  participant A as YACHAQ.AI agent
  participant G as MCP gateway
  participant S as Security Ops UI
  participant R as Receipts ledger
  H->>A: Picos de SSH en srv-billing-02 - triaguéalo
  A->>G: voyant.security.triage alert-9041
  G->>S: read-only evidence pull - 90 d window
  S-->>G: 47 events - 3 new IPs - rule v6
  G-->>A: triage result + audit_id
  A->>S: propose severity CRIT + runbook draft
  A->>R: RECEIPT triage proposed - human close required
  Note over A,H: REJECT-SELF — the agent cannot close its own triage
  H->>S: Confirmar triage then Cerrar incidente
  S->>R: incident_closed receipt - undo = reopen receipt
```

**(c) HUMAN-LANE** (parity: same rule schema + receipts, actor differs):

```mermaid
sequenceDiagram
  participant H as Human
  participant S as Security Ops UI
  participant W as Detection rules repo
  participant R as Receipts ledger
  H->>S: New rule draft - brute-force-ssh.det v7
  H->>W: Edit rule fields + author tests
  W-->>S: 12 of 12 tests pass
  H->>S: Deploy - HUMAN ONLY
  S->>W: version v7 pinned to main
  H->>S: Run hunt - NL query - then Ver SQL review
  S->>R: rule_deployed + hunt_executed receipts
  H->>S: Bloquear IOC + Exportar informe
  S->>R: ioc_blocked + report_exported receipts - undo = new receipt
```

## 13. Accessibility (WCAG 2.2 AA · EN 301 549)

- Focus ring: `border.width.focus-ring` (2px) `theme.light.border-focus` + 2px offset, always visible
  (2.4.7); alert rows, rule rows, hunt fields and inspector are reachable in §3 order.
- Color never the only signal (1.4.1): severity and states are icon + label + text (`CRIT` · `DEGRADED`
  · `12/12 PASS` as words/ratios); the DUAL-DRIVE and REJECT-SELF notes are text, not badges alone.
- Contrast: body text `theme.light.text-primary` on `theme.light.surface-card` (AA); brand via
  `theme.light.brand-text`.
- Live regions: triage results and deploys announce via `aria-live="polite"`; denials and fail-closed
  blocks announce via `role="alert"` when blocking.
- Icon-only controls (`Inbox` bell, `YACHAQ.AI` fab, pane-collapses) carry aria-labels; per-row buttons
  carry scoped labels (`Cerrar alerta alert-9041`) in the implementation spec.
- Motion: `motion.duration.*`; `prefers-reduced-motion: reduce` → `motion.duration.reduced` (2.3.3).
- Targets ≥24×24 CSS px on decision buttons (2.5.8); errors state cause + next action inline (3.3.1/3.3.3).
- Sensitive values (observables, host names) respect cell-level sovereignty masks for readers without
  clearance — masked cells show `blocked`, never an empty lie.

## 14. Telemetry + acceptance criteria

Telemetry (to `/alerting` + audit): `security.source_viewed`, `security.rule_drafted`,
`security.rule_tested`, `security.rule_deploy_requested`, `security.rule_deployed`,
`security.alert_triaged`, `security.alert_confirmed`, `security.alert_closed`,
`security.incident_assigned`, `security.incident_closed`, `security.hunt_translation_shown`,
`security.hunt_executed`, `security.ioc_block_requested`, `security.ioc_blocked`,
`security.report_exported`, `security.report_scheduled`, `security.policy_denied`. Every event
carries tenant, actor (user/agent), object id, `audit_id`.

| AC | Statement |
|---|---|
| AC-29-001 | The telemetry panel renders per-source volume, normalization ratio, lag and retention with `Ver flujo`; degraded sources render `DEGRADED` + text and unknown ≠ 0 (never `OK`). |
| AC-29-002 | The rules table shows repo-style rows (rule, branch, tests, version, state) and `Tests` renders `12/12 PASS` / `2 FAIL` truthfully before any deploy. |
| AC-29-003 | `Deploy` is human-only: an agent-issued deploy is hidden from the requester and refused fail-closed with a denial receipt (AC-AG-003). |
| AC-29-004 | Each triage-queue row shows the agent's evidence and proposed severity; `Confirmar` records the human confirmation as its own receipt. |
| AC-29-005 | REJECT-SELF holds twice for triage/incident close: the `Cerrar` affordance is hidden for the requester-agent and the service refuses fail-closed. |
| AC-29-006 | The incident inspector renders the timeline events and linked observables (IP/hash/domain) with lineage links to 04 and sovereignty masks honored. |
| AC-29-007 | `Run hunt` shows the NL → DSL → SQL translation before execution, runs read-only, blocks sovereignty cells visibly, and writes a `hunt_executed` receipt. |
| AC-29-008 | The IOC table shows indicator, type, feed provenance and hits; `Bloquear IOC` is human-only and the agent's attempt returns a denial receipt. |
| AC-29-009 | Integrations name connector classes generically (SIEM · SOAR · EDR · XDR); `Conectar` is human-only and no secret is rendered anywhere (AC-06-007 law). |
| AC-29-010 | `Exportar informe` produces a receipted compliance export and `Agendar` renders `spec-only · gap: no scheduler runner` instead of claiming a live schedule. |
| AC-29-011 | Every write emits a receipt to ledger 15 and undo is a new forward-only receipt (`reopen incident`, `revert rule`, `unblock ioc`). |
| AC-29-012 | Policy-store outage renders the fail-closed banner disabling `Deploy`, `Cerrar` and `Run hunt`; stream drop renders `Offline` and disables mutating controls. |
| AC-29-013 | The datasources → rules → signals → alerts → cases chain deep-links stage to stage, and the case header shows 22's incident id + deep link — no second incident store exists in this screen (O-27). |
| AC-29-014 | Every rule draft row and wizard shows its MITRE tactic · technique tags; a draft without tags renders `untagged` — never invented or hidden tags. |
| AC-29-015 | Each hunt writes a `hunt_query` audit row for the query itself (meta-audited) in addition to its results receipt — the search observes itself. |
| AC-29-016 | Log reads (source flows, hunt results, audit feeds) are permission-filtered under AEGIS classes + cell sovereignty and each log read writes a receipt; a masked log cell renders `blocked`, never an empty lie. |
| AC-29-017 | Any document in triage/hunt evidence renders as doc id + its receipt link only; no parse/extract/PII affordance exists on this screen (O-40). |
