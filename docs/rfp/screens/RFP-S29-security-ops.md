# RFP-S29 — Security Ops

**Chapter ID:** VOYANT-RFP-S29-2026-12-16 · **Bound spec (normative annex):**
`docs/design/screens/29-security-ops.md` · **Bound mockup:**
`docs/design/mockups/29-security-ops.html` · **Pillar:** RFP-SCOPE §1 Pillar 8 — Verticals B (SecOps
29: detection/triage/hunt, human-only triage-confirm/close/deploy, self-logging hunt, log-access
governance) · **Package/milestone:** PKG-V5 SecOps + CDP vertical · M6 (RFP-00 §5).
**Status:** `draft · pending user approval gate` (RFP-00 §7) · **Compliance:** ISO/IEC/IEEE 29148:2018
· **Laws:** VOY-EXC-LAW-01/02 · VOY-UIUX-D-01 dual-drive · VOY-UIUX-D-02 LLM-agnostic · fail-closed ·
receipts or it did not happen · honesty markers permanent. IDs agree with the annex (RFP-00 §0).

---

## §1 Scope binding

**Owns (per adjudication `docs/design/research/2026-12-16-overlap-adjudication.md` O-27/O-40 consumer
+ human-only triage).** This screen is a **detector**, never a second incident store: incidents are
created by **22**'s incident lifecycle from ANY detector (O-27) and this screen deep-links 22's
incident — one incident id, one lifecycle, one close action (one receipt id). The human-only rule
set stands unchanged: **triage confirm, close and rule deploy are human-only**; where 29 shows a
close affordance it invokes 22's single close action or deep-links it (G-13: incident ack/close/sign
= human-only on 22's lifecycle; 10 owns notification-ack). Documents in triage/hunt evidence are
**citations only** (doc id + its receipt): document parse/extraction/gold labels/PII treatment are
owned by **25** (O-40) — no parser, no extraction, no PII treatment on this screen (VOY-29-017).

**Deep links instead of duplicates.** 22 = incident/case lifecycle + incident ack/close (O-27/G-13) ·
25 = document parse/extraction (O-40) · 09 = AEGIS policy classes + cell sovereignty + policy
credentials (`09 §6`) · 14 = approvals queue for agent-drafted decisions · 15 = receipts ledger ·
24 = shared tool-call/policy-trace row (O-06) · 09-02 = audit-log explorer (O-14). The module's
object chain datasources → rules → signals → alerts → cases mirrors the Lakewatch parity shape and
deep-links stage to stage (VOY-29-013).

## §2 Functional requirements

| RFP ID | Obligation (shall) | VOY-* | AC-* | Mockup element | Competitive evidence |
|---|---|---|---|---|---|
| RFP-S29-001 | The screen shall render telemetry ingestion status per source (volume/24h, normalization ratio, lag, retention) with `Ver flujo` detail | VOY-29-001 | AC-29-001 | 29 · region D · Telemetry ingestion rows + `Ver flujo` | benchmark §2.1a Lakewatch "data normalization" class **MISSING** → reopened here as governed surface |
| RFP-S29-002 | Detection rules shall be versioned drafts (repo-style list: rule, branch, tests, version, state) with per-rule `Tests` results shown pass/fail | VOY-29-002 | AC-29-002 | 29 · region E · Detection rules table + `Tests` | benchmark §2.1a "Detection as Code with automated testing and deployment" **MISSING** |
| RFP-S29-003 | `Deploy` shall be **human-only**; an agent-issued deploy shall be refused fail-closed with a denial receipt | VOY-29-003 | AC-29-003 | 29 · region E · `Deploy` + note `Deploy es human-only · jamás despliega su propia regla` | CR5 (human-only typed-confirm deploys; no vendor denies self-approval) · register §1.5 |
| RFP-S29-004 | The triage queue shall show agent-triaged alerts with severity + evidence, and `Confirmar` shall record the human confirmation of the agent's triage | VOY-29-004 | AC-29-004 | 29 · region F · Triage queue + `Confirmar` | benchmark §2.1a "rule authoring, data normalization and triage" agent automation **MISSING** (our delta = the gate) |
| RFP-S29-005 | The agent shall never close its own triage or incident (REJECT-SELF) — affordance hidden **and** service fail-closed with a denial receipt | VOY-29-005 | AC-29-005 | 29 · region F/K · `Cerrar` / `Cerrar incidente` | register §1.1 REJECT-SELF row (CR3 · CR5 — "no vendor hides the affordance or denies self-approval anywhere") |
| RFP-S29-006 | The incident inspector shall show a timeline of events with linked observables (IP, hash, domain) traceable to 04 | VOY-29-006 | AC-29-006 | 29 · region K · incident timeline + observables | 08-PALANTIR-BENCHMARK §8 must-clone #14 session debugging timeline (CLONE+AGENTIC) |
| RFP-S29-007 | `Run hunt` shall show the NL → DSL → SQL translation before execution, run read-only, and write a receipt | VOY-29-007 | AC-29-007 | 29 · region G · Hunt + `Run hunt` / `Ver SQL` | 08 §8 must-clone #12 confirm-before-write + citations (CLONE+AGENTIC) |
| RFP-S29-008 | IOC matching shall list indicators with feed provenance and hits; `Bloquear IOC` shall be **human-only** enforcement with the `human-only` marker rendered inside the affordance | VOY-29-008 | AC-29-008 | 29 · region H · `Bloquear IOC · solo humano` | register §1.5 human-only typed-confirm row (CR5) · benchmark §2.1a "machine speed defense" class **MISSING** |
| RFP-S29-009 | Integrations shall name connector classes generically (SIEM · SOAR · EDR · XDR) and credential binding shall be **human-only** (`Conectar · solo humano`) with no secret ever rendered | VOY-29-009 | AC-29-009 | 29 · region I · `Conectar · solo humano` | register §1.4 credentials-are-human-only row (CR4 class law, AC-06-007) · adjudication O-34 |
| RFP-S29-010 | Compliance exports shall be receipted (`Exportar informe`, `Agendar`) and `Agendar` shall disclose its runner gap (`spec-only · gap`) | VOY-29-010 | AC-29-010 | 29 · region J · `Exportar informe` / `Agendar` | benchmark §2.1 System tables (audit) `partial` row · O-23 scheduler-gap family |
| RFP-S29-011 | Every write on this screen shall emit a receipt to the shared ledger (15) and undo shall be a new forward-only receipt | VOY-29-011 | AC-29-011 | 29 · region K · receipt chain `r-9114…` | register §1.1 receipts + forward-only undo row (CR2 · CR3) · RFP-NF-002 |
| RFP-S29-012 | Degraded/denied/offline states shall fail closed: no deploy, no close, no hunt execution without policy-store verdicts | VOY-29-012 | AC-29-012 | 29 · region C · degraded banner (O-44 one shell component) | register §1.1 fail-closed-default row (CR3 · CR5) · RFP-NF-001 |
| RFP-S29-013 | The object chain datasources → rules → signals → alerts → cases shall deep-link stage to stage, with the incident/case record owned by 22 (O-27) | VOY-29-013 | AC-29-013 | 29 · regions D→E→F→K chain | CR6 Lakewatch agentic-SIEM parity rows (register §4) — MATCH shape, gated decision |
| RFP-S29-014 | The rule wizard shall carry MITRE ATT&CK tags (tactic · technique) on every draft, rendered in the rule row and wizard; untagged drafts render `untagged` | VOY-29-014 | AC-29-014 | 29 · region E · rule rows + `New rule draft` form | CR6 Lakewatch rule-authoring parity — MATCH (annex §11) |
| RFP-S29-015 | Hunts shall be self-logging: the hunt query itself shall write its audit row (meta-audited) in addition to its results receipt | VOY-29-015 | AC-29-015 | 29 · region G · hunt receipt + query audit row | 08 §8 must-clone #18 Audit Explorer w/ self-logged searches (CLONE) |
| RFP-S29-016 | Log access shall be governed like data: log reads shall pass the same AEGIS policy classes + cell sovereignty as datasets, be permission-filtered and be receipted themselves | VOY-29-016 | AC-29-016 | 29 · regions D/G/K · log reads + `blocked` cells | Palantir adoption (log access governed as data, `competitive/vendor/palantir-aip-gotham.md`) — ADOPT · register §4.2 permission-filtered audit views |
| RFP-S29-017 | Documents cited in triage/hunt evidence shall render as doc id + receipt only (O-40 owner = 25); this screen never parses, extracts or treats PII | VOY-29-017 | AC-29-017 | 29 · region K · evidence rows (doc id + receipt) | adjudication O-40 (one parser, one PII treatment in the product) |

## §3 HITL gates

Human-only verbs and the G-rows touching this screen (G-13 alert-ack vs incident-ack; AC-AG-003
REJECT-SELF global law):

| Gate | Human-only verb (solo humano) | REJECT-SELF site (×2) | Queue type (14) | Ruling source |
|---|---|---|---|---|
| Rule deploy | `Deploy` (region E) — promote a tested draft | UI: hidden for the requester · service: refused fail-closed + denial receipt | none — direct human promote + receipt; agent drafts land `pending-approval` | VOY-29-003 · AC-AG-003 |
| Triage confirm | `Confirmar` / `Confirmar triage` (regions F/K) — the human confirms the agent's severity + evidence | agent proposes severity only (`Propose severity`); never confirms | agent-drafted triage/deploy decisions queue in 14 as `action_execution` (live enum) + PENDING chip | VOY-29-004 |
| Alert close | `Cerrar` (region F) — human-only | hidden from requester-agent + service DENY | none — undo = `reopen` receipt | VOY-29-005 · AC-AG-003 |
| Incident close | `Cerrar incidente` (region K) — human-only; **invokes 22's single close action (one receipt id) or deep-links it** | hidden + fail-closed denial receipt | none — undo = `reopen incident` receipt | VOY-29-005 · G-13 (incident ack/close/sign = human-only on 22's lifecycle) |
| IOC enforcement | `Bloquear IOC · solo humano` (region H, in-affordance marker) | agent proposes IOC candidates only; attempt = denial receipt | none — undo = `unblock ioc` receipt | VOY-29-008 · register §1.5 (CR5) |
| Credential bind | `Conectar · solo humano` (region I, in-affordance marker) | agent never binds or sees secrets | `connector_credential`-class request (`spec-only · gap`) — the secret is typed on **02**'s surface per O-34 | VOY-29-009 · O-34 |
| Assignment | `Asignar` (region K) | agent never assigns on the human's behalf | none — `incident_assigned` receipt | annex §8 forbidden moves |

No adjudication G-row assigns 29 a gate beyond G-13; REJECT-SELF is enforced twice at every gate
above (AC-AG-003), and denied calls emit no lineage but do write denial receipts.

## §4 Dual-drive + honesty obligations

**Both lanes (VOY-UIUX-D-01).** Agent lane: normalizes events (OCSF-class targets), drafts rules +
tests, triages alerts with cited evidence, proposes severity/IOC candidates, runs read-only hunts
within grants, drafts report narratives. Human lane: the same artifacts plus the human-only power
set (deploy, confirm, close, block IOC, bind credentials, assign). Every action documents both lanes
or is labeled `solo humano` inside the affordance; both lanes write the same receipt shape into
ledger 15. Zero model-brand strings (VOY-UIUX-D-02): hunt translation runs on **LLM (configurable,
System Settings)** with the SQL shown before execution.

**Gap markers that MUST render verbatim** (RFP-00 §1.7; cleared only by the RFP-04 honesty audit):

| Marker (verbatim) | Where it renders | Truth basis |
|---|---|---|
| `spec-only · gap` (whole `/v1/security` plane: ingestion, detection engine, hunt engine, IOC store) | every module region + inspector | annex §9: **no Security-Ops backend exists** — designed, not built; nothing verified |
| `[unverified]` on volumes/lags/ratios (`1.24 B ev/24h`, `OCSF 99.8%`) | regions C/D | annex §10 — illustrative mockup data; never read as measured |
| `[inferred]` on `dsl:` translation shape + rule `condition` syntax | regions G/E | annex §10 — design shapes pinned at implementation |
| `spec-only · gap` on `Agendar` (no scheduler runner) | region J | annex §9/§10 — same gap family as O-23; canonical string = `spec-only · gap: scheduler not implemented (storage-only)` + standard clause |
| `spec-only · gap` on the `solo humano` in-affordance markers + MITRE column until the mockup pass lands | regions E/H/I | annex §4 note (mockup predates the adjudication additions) |
| `live` only where the 2026-12-15 inventory proves it (receipts 15 · approvals 14 · `/audit` · `/lineage` · MCP gateway) | governance spine | annex §9 |

`[unverified]` is never the sole basis of a §2 row (all rows rest on benchmark/register/adjudication
evidence).

## §5 Screen-specific non-functional rows

| RFP ID | Non-functional obligation (shall) | Binding | Verification / evidence |
|---|---|---|---|
| RFP-S29-018 | Log reads SHALL be governed like data — every log read (source flows, hunt results, audit feeds) passes AEGIS policy classes + cell sovereignty, is permission-filtered and writes its own receipt; a masked log cell renders `blocked`, never an empty lie | VOY-29-016 / AC-29-016 | Palantir adoption (logs governed as data) · register §4.2 permission-filtered audit views (Databricks + Palantir) |
| RFP-S29-019 | All 29 routes SHALL be tenant-scoped (`X-Tenant-ID` bound to JWT; mismatch 403, fail-closed) and permission-filtered views SHALL never leak existence of unauthorized objects | RFP-NF-008 · annex §7 tenant rule | 13/09 specs · register §1.2 Palantir-match row |
| RFP-S29-020 | Degraded behavior SHALL fail closed: `Deploy`, `Cerrar` and `Run hunt` disabled without a policy verdict; a stream drop renders `Offline` and disables mutating controls; unknown ≠ 0 (missing data renders `STALE`, never `OK`) | VOY-29-012 / AC-29-012 · RFP-NF-001 · N-02 (09 §8, cited) | annex §6 state matrix · CR3/CR5 honest-status evidence |
| RFP-S29-021 | Sensitive values (observables, host names) SHALL respect cell-level sovereignty masks for readers without clearance — masked cells show `blocked`, never empty | VOY-29-006 / AC-29-006 · RFP-NF-008 | annex §13 sovereignty law · exceeds §1.1 sovereignty row |

## §6 Out of scope / owned elsewhere (O-row deep links — never a second state machine)

- **O-27** — detection → incident link: incidents are created by **22**'s lifecycle from ANY
  detector; 29 deep-links 22's incident id (one lifecycle, one close action, one receipt id).
- **G-13 / O-26** — notification-ack (agent may ack OWN notifications) = **10**; incident
  ack/close/sign = **22** (human-only). 29 never acks notifications and never closes outside 22's
  action.
- **O-40** — document parse/extraction/gold labels/PII treatment = **25**; 29 cites doc id + receipt
  only.
- **O-34** — credential lifecycle: connector-secret bind (human types the secret) = **02**; 29's
  `Conectar` is a request entry point and renders no secret; policy credentials = **09 §6**.
- **O-14** — audit-log explorer = **09-02**; 29's hunt self-logging writes audit rows but is not a
  second audit renderer.
- **O-06** — tool-call / policy-trace row = **24**'s shared read-only component; 29 embeds it.
- **O-31** — compliance-report exports route through **21**'s governed export contract (masking +
  expiry + usage audit); `Agendar` keeps the scheduler gap of **19** (O-23).

## §7 Traceability completeness

Programmatic count of distinct `VOY-29-*` IDs in the annex (2026-12-16): **17** —
`VOY-29-001 … VOY-29-017` (each with its `AC-29-*` twin, 17 of 17).

**All 17 covered** (RFP-S29-001…017 bind VOY-29-001…017 one-to-one; zero uncovered). §5 NF rows bind
to VOY-*/AC-* or RFP-NF-* IDs; no §2 row lacks a VOY-* binding and no obligation with a missing
binding ID was smuggled into §2.
