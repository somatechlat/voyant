# VOY-30 — Customer Data Platform (Customer 360 · identity resolution · audiences · activation · consent & DSR)

**Compliance:** ISO/IEC/IEEE 29148:2018 · ISO 9241-11 · ISO 9241-210 · ISO/IEC 25010:2023 ·
WCAG 2.2 AA · EN 301 549
**Status:** **Screen specification of record (this document)** for `30-customer-data-platform`.
Honesty markers used throughout: `live` / `partial` / `spec-only · gap` / `[inferred]` / `[unverified]`.
**There is no backend for this module**: every CDP endpoint below is `spec-only · gap` (§9) — nothing
is invented as verified. Only the governance spine (receipts 15 · approvals 14 · `/audit` ·
`/lineage` · cell-level sovereignty + DSR clocks) is cited where the 2026-12-15 inventory proves it.
**ID scheme:** requirements `VOY-30-<nnn>`; acceptance `AC-30-<nnn>`.
**Visual contract:** `docs/design/mockups/30-customer-data-platform.html` (source of truth for the UI
— every button, pill and Spanish copy string in this spec is quoted from it).
**Parent docs:** `02-UIUX-SPEC.md` (VOY-UIUX-D-01 dual-drive, VOY-UIUX-D-02 LLM-agnostic) ·
`09-AGENTIC-ADMIN.md` (§8 states, AC-AG-003 REJECT-SELF) · `10-FLOWS.md` (J4) ·
`15-receipts-ledger.md` (forward-only; undo = new receipt) · `screens/09-governance-lineage.md`
(consent/DSR + sovereignty deep-link target) · `08-PALANTIR-BENCHMARK.md` (§8 must-clone #2/#3/#10/#15/#16) ·
`research/leading-systems-benchmark.md` (§0 dual-drive law, §2.1/§2.1a CustomerLake rows).
**Tokens:** `docs/design/tokens/voyant-tokens.json` referenced **by name only** — raw hex is a gate
violation. The LLM behind YACHAQ.AI is **LLM (configurable, System Settings)** — VOY-UIUX-D-02.

---

## 1. Purpose + user stories

The CDP is the **customer-360 and activation surface**: unified profiles that never move or duplicate
source data, **identity resolution** with agent-proposed merges and human approval, audiences with
size and destinations, marketing/adtech activation connectors, a Real-Time Profile API, and a
**consent & DSR panel** running statutory clocks (LOPDP/GDPR). Sovereignty is **cell-level**: every
attribute declares provenance, freshness and consent, and a `REVOKED` cell leaves every activation and
export. Every merge, activation, consent change and erasure writes a receipt; undo is a new receipt
(`unmerge` = inverse receipt).

**Ownership (adjudication `research/2026-12-16-overlap-adjudication.md` O-40).** Documents cited on
this screen (identity evidence, DSR evidence) render as **doc id + its receipt only** — document
parse/extraction/gold labels are owned by 25 (O-40): no parser, no extraction and no PII treatment
of document content exists here.

- **US-30-A** *CRM/marketing analyst:* "As an analyst, I open `c-100245 · Ana Torres`, see each
  attribute's provenance, freshness and consent, and I never export a `REVOKED` cell."
- **US-30-B** *Data steward:* "As a steward, I review the agent's merge candidates with the evidence
  diff and press `Aprobar merge` — the agent proposed it, so only I can approve it (REJECT-SELF)."
- **US-30-C** *Agent (operator role):* "As an agent, I propose merges, segments and campaign drafts
  and scan consent; I never approve merges, enable activation, change consent or execute erasure."
- **US-30-D** *Privacy officer:* "As a privacy officer, I watch the LOPDP/GDPR clocks on `dsr-118`,
  execute erasure behind the human gate, and verify propagation receipts to every destination
  (deep-link `09`)."

### 1.1 DUAL-DRIVE (VOY-UIUX-D-01) — agent lane / human lane / meeting points

| Lane | Surface on this screen | Powers | Limits |
|---|---|---|---|
| Agent-driven | YACHAQ.AI chat + tool-call cards (`voyant.cdp.identity.propose` et al., §8) over the same profile/inspector; INBOX needs-you items | drafts merge candidates with evidence diff, proposes segments and campaign drafts, scans consent per cell, drafts DSR responses, marks stale fields as proposals | never approves its own merge (AC-AG-003 REJECT-SELF); never enables activation; never changes consent; never executes erasure; never creates/revokes API keys; never sees secrets; unpermitted tools invisible (fail-closed) |
| Human-driven | Tool-sheet (`New merge draft` · `Build audience` · `Draft campaign` · `Check consent` · `Run DSR`), profile actions (`Editar consentimiento` · `Solicitar DSR`), merge rows (`Aprobar merge` · `Rechazar` · `Unmerge`), audience rows (`Calcular` · `Activar`), `Conectar`, API (`Crear clave` · `Revocar`), DSR (`Ejecutar borrado` · `Ver 09`), inspector (`Ver lineage` · `Marcar stale`) | authors artifacts directly, approves merges, activates destinations, changes consent, executes erasure, manages keys | unattended agent drafts still pass the human gates (J4); credential secrets never rendered (AC-06-007 law) |

**Where the lanes meet:** (1) **the merge gate** — the agent writes the candidate + evidence diff
(`c-100245 ↔ c-204811 · email exact + tel 0.92 + device 3 compartidos`) and the human presses
`Aprobar merge`; the approve affordance is hidden from the requester-agent and the service refuses
fail-closed. The merge approval queues in 14 as an **`identity_merge`**-class item (§5 queue-enum
extension — `spec-only · gap` until the enum ships; interim rule: the item renders
`action_execution` + a visible `tipo pendiente` honesty chip, never silently mis-typed); (2) **the erasure gate** — the agent may prepare `dsr-118` and track the clock, but
`Ejecutar borrado` is **human-only**; (3) **shared receipts** — both lanes write the same receipt
shape (actor, lane, before/after, consent/sovereignty verdicts, undo handle) into the one forward-only
ledger (15). `Unmerge` is the inverse of a merge **as a new receipt** — never a silent revert.

**VOY-UIUX-D-02 (LLM-agnostic law):** the agent lane runs through an **LLM (configurable, System
Settings)** — no model branding appears on this screen, in receipts or in tool transcripts.

### 1.2 Requirement register (shall)

| ID | Requirement (shall) | AC |
|---|---|---|
| VOY-30-001 | Customer 360 shall render every attribute with provenance + freshness + consent status (cell-level sovereignty), `REVOKED` cells excluded from activation/exports | AC-30-001 |
| VOY-30-002 | Identity resolution shall list agent-proposed merge candidates with an evidence diff; `Aprobar merge` shall be human-only (REJECT-SELF) | AC-30-002 |
| VOY-30-003 | `Unmerge` shall be the inverse operation recorded as a new forward-only receipt | AC-30-003 |
| VOY-30-004 | Audiences shall render the segment rule, size, last computation and destinations; `Calcular` shall apply the consent filter | AC-30-004 |
| VOY-30-005 | Activation connectors shall be named as classes (email ESP · ads · CRM · webhook · SMS) and `Activar`/`Conectar` shall be human-only | AC-30-005 |
| VOY-30-006 | Real-Time Profile API keys shall be shown once, usage-metered, and `Crear clave`/`Revocar` shall be human-only | AC-30-006 |
| VOY-30-007 | The consent & DSR panel shall run statutory clocks (LOPDP/GDPR) with visible countdown and deep-link `09` | AC-30-007 |
| VOY-30-008 | `Ejecutar borrado` shall be human-only, propagate to all destinations and write a forward-only receipt **per destination** (per-destination erasure receipts) | AC-30-008 |
| VOY-30-009 | The agent lane shall propose merges/segments/campaigns within grants and never approve its own request (AC-AG-003 REJECT-SELF) | AC-30-009 |
| VOY-30-010 | Every write shall emit a receipt to the shared ledger (15); undo = new receipt | AC-30-010 |
| VOY-30-011 | Consent changes (`Editar consentimiento`) shall be human-only and propagate to every downstream destination | AC-30-011 |
| VOY-30-012 | Degraded/denied/offline states shall fail closed: no merge, no activation, no erasure without policy verdicts | AC-30-012 |
| VOY-30-013 | Audience criteria may include **predictive scores** (churn/propensity) computed via 26/08 — CR7 match; every score renders its model/version + freshness and is a criterion, never a decision | AC-30-013 |
| VOY-30-014 | Identity resolution shall render **identity-provenance UX**: per-identifier provenance (source + first/last seen), link provenance (the evidence behind each link) and a consolidation KPI — match rows (CR7) | AC-30-014 |
| VOY-30-015 | Documents cited as evidence (identity, DSR) shall render as doc id + its receipt only (O-40 owner = 25) — this screen never parses, extracts or treats document PII | AC-30-015 |

## 2. High-fidelity annotated mock (from `30-customer-data-platform.html`)

```
┌────────────────────────────────────────────────────────────────────────────────────────────┐
│ A TOPBAR · Customer Data Platform · [Menú][Inspector][YACHAQ.AI] · 🔔 Inbox · userchip       │
├──────────────┬───────────────────────────────────────────────────────────┬─────────────────┤
│ B SHELL NAV  │ C KPIs · 4.8 M perfiles · 97.2% match · 18 audiencias ·   │ K INSPECTOR     │
│  (canon      │  6 DSR abiertas · relojes LOPDP/GDPR                      │  campo email    │
│  20/22)      │───────────────────────────────────────────────────────────│  provenance     │
│  Ontology ◄  │ D CUSTOMER 360 · c-100245 Ana Torres                      │  freshness 2h   │
│  (anchor)    │  email  crm-ec · 2h · GRANTED                              │  consent grant. │
│  Approvals   │  phone  orders · 1d · PENDING                              │  sovereignty EC │
│  Receipts …  │  segment_tier gold · 6h · GRANTED                          │─────────────────│
│              │  birth_date · 120d · REVOKED                               │ propuesta agente│
│              │  [Editar consentimiento][Solicitar DSR]                    │ refresh phone   │
│              │  "una celda REVOKED sale de activación y de exports"       │ marcar stale    │
│              │───────────────────────────────────────────────────────────│ REJECT-SELF     │
│              │ E IDENTITY RESOLUTION · merge candidates                   │ [Ver lineage]   │
│              │  c-100245 ↔ c-204811 · diff 2 atributos [Aprobar merge]    │ [Marcar stale]  │
│              │  c-305512 ↔ c-305519 · fuzzy 0.81  [Rechazar]             │                 │
│              │  c-401233 MERGED · recibo r-8812 [Unmerge]                │                 │
│              │───────────────────────────────────────────────────────────│                 │
│              │ F AUDIENCES · churn-risk-30d 128 402 [Calcular][Activar]   │                 │
│              │  winback-ec 44 910 · consent.email = granted               │                 │
│              │───────────────────────────────────────────────────────────│                 │
│              │ G ACTIVATION · email ESP✓ ads✓ CRM✓ webhook○ SMS○          │                 │
│              │  [Conectar] · "credenciales nunca en pantalla"            │                 │
│              │ H REAL-TIME PROFILE API · GET /v1/profile/{id}            │                 │
│              │  cdp-live-…8f2 · 12.4 k requests/d  [Crear clave][Revocar] │                 │
│              │ I CONSENT & DSR · dsr-118 erasure GDPR 12/30 d             │                 │
│              │  [Ejecutar borrado] · dsr-117 LOPDP 4/15 d [Ver 09]       │                 │
├──────────────┴───────────────────────────────────────────────────────────┴─────────────────┤
│ L TOOL-SHEET · [New merge draft][Build audience][Draft campaign][Check consent][Run DSR]    │
│ M OVERLAYS · YACHAQ.AI chat (voyant.cdp.identity.propose + RECEIPT) · Inbox (Approve/…)     │
└────────────────────────────────────────────────────────────────────────────────────────────┘
```

## 3. Layout regions (→ tokens, by name only)

| Region | Purpose | Geometry / tokens |
|---|---|---|
| A Topbar | Title, 3 pane-toggles, INBOX bell, userchip | `layout.content-padding`, `theme.light.surface-elevated`, `zIndex.sticky` |
| B Shell nav | Canon sidebar byte-verbatim from 20/22; nearest anchor `Ontology` (profile = object page); deep link ⌘K `/customer-data` | `layout.sidebar-width` / `layout.sidebar-collapsed`, `theme.light.surface-sidebar` |
| C KPIs | 4 tiles: perfiles · match rate · audiencias · DSR abiertas | `.kpis`, `typography.display`, honest captions |
| D Customer 360 | Attribute table (Atributo · Valor · Provenance · Freshness · Consent) + consent/DSR actions | `typography.family.mono` values, `.indicator` GRANTED/PENDING/REVOKED + text |
| E Identity resolution | Merge candidates with evidence diff + `Aprobar merge`/`Rechazar`; merged pair + `Unmerge` | `layout.table-row-height` rows, `theme.light.brand-tint` on agent-proposed rows |
| F Audiences | Segment rule · size · computed · destinations + `Calcular`/`Activar` | dtable, `radius.full` pills for destinations |
| G Activation | Connector chips (classes) + `Conectar` + human-only note | `.chips` / `.chip.on`, `theme.light.border-default` |
| H Profile API | Endpoint + key (masked) + usage + `Crear clave`/`Revocar` | `typography.family.mono`, `theme.light.danger-bg` on revoke |
| I Consent & DSR | Requests with statutory clocks + `Ejecutar borrado` + `Ver 09` | countdown as text + ratio (`queda 12 d de 30`), `.indicator` warn/ok |
| K Inspector | Field-level provenance · freshness · consent · sovereignty + agent proposals | `layout.detail-panel-width` (400px) → 48px, `theme.light.surface-input` |
| L Tool-sheet | Five screen tools (same tools the agent drives via J4) | bottom sheet, `shadow.glass`, `radius.lg` corners |
| M Overlays | YACHAQ.AI chat + Inbox (shared controls) | `zIndex.modal`, `role="dialog"` pattern |

## 4. Buttons & controls (button-label parity with the mockup)

| Control | Class | Behavior |
|---|---|---|
| `Editar consentimiento` | primary xs | Opens the consent editor for the profile/field — **human-only**; propagation to all destinations is receipted |
| `Solicitar DSR` | ghost xs | Opens a DSR request (`dsr-119`) and starts the statutory clock (LOPDP/GDPR) |
| `Aprobar merge` (per candidate) | primary xs | Approves the agent-proposed merge — **human-only gate**; hidden from the requester-agent (REJECT-SELF) |
| `Rechazar` (per candidate) | ghost xs | Rejects the merge candidate with a reason → `merge_rejected` receipt |
| `Unmerge` | danger xs | Inverse of an applied merge — recorded as a **new** receipt (forward-only) |
| `Calcular` (per audience) | ghost xs | Computes segment size with the consent filter applied (`REVOKED` cells excluded) |
| `Activar` (per audience) | primary xs | Enables the audience at its destinations — **human-only**; agent attempt = denial receipt |
| `Conectar` (activation) | ghost xs | Binds a destination credential — **human-only**; no secret rendered |
| `Crear clave` (Profile API) | primary xs | Issues an API key shown **once** — human-only |
| `Revocar` (Profile API) | danger xs | Revokes the key immediately — human-only |
| `Ejecutar borrado` (DSR) | danger xs | Executes erasure + propagation — **human-only**; the agent only executes after the human gate; undo = restore receipt |
| `Ver 09` (DSR rows) | ghost xs | Deep-links the request to `09-governance-lineage` (case + lineage) |
| `Ver lineage` (inspector) | ghost xs | Opens the field's lineage graph (04/09) |
| `Marcar stale` (inspector) | ghost xs | Flags a stale field (proposal first when issued by the agent) → `field_marked_stale` receipt |
| `New merge draft` (tool-sheet) | sm | Drafts a merge candidate + evidence diff (agent lane parity) |
| `Build audience` (tool-sheet) | sm | Opens the segment builder (rule, size, destinations) |
| `Draft campaign` (tool-sheet) | sm | Drafts a campaign for an audience — activation still human-only |
| `Check consent` (tool-sheet) | sm | Runs the per-cell consent scan (read-only) |
| `Run DSR` (tool-sheet) | sm | Opens/tracks a DSR request + clock (execution gated) |
| `Menú` / `Inspector` / `YACHAQ.AI` | pane toggles | Collapse/expand shell nav, detail panel, chat (shell law `00`) |
| `Inbox` bell (aria-label `Inbox`) | icon button | Opens the shared inbox overlay (parity `14`) |
| Chat/inbox shared controls | overlay window | `js-min` · `js-max` · `js-close`; inbox rows `Approve` / `Reject` / `Open`; composer + `arrow_upward`; `YACHAQ.AI` fab (aria-label); sidebar/detail pane-collapses |

## 5. Forms & fields

**Profile attribute row (D + inspector K):**

| Field | Mockup value | Rule |
|---|---|---|
| `attribute` | `email` | `typography.family.mono`; ontology field id |
| `value` | `ana.t@…` | masked per clearance; cell-level sovereignty |
| `provenance` | `crm-ec · field src` / `orders · derived` / `audience engine` | source system + derivation (`derived` values keep lineage) |
| `freshness` | `2 h` / `120 d` | stale threshold `[inferred]` (default 90 d) — design constant |
| `consent` | `GRANTED` / `PENDING` / `REVOKED` | per-cell; `REVOKED` excludes activation + exports |
| `sovereignty` | `celda residencia EC · exports re-mascarados` | statutory jurisdiction; deep-link `09` |

**Merge candidate form (E):** `pair` (`c-100245 ↔ c-204811`) · `evidence` (`email exact + tel 0.92 +
device 3 compartidos`) · `diff` (`2 atributos`) · `origin` (`agent-proposed`) · `decision`
(`PENDING`). Fuzzy candidates carry the score (`dirección fuzzy 0.81`) and an `[inferred]` marker —
the agent never hides that a match is probabilistic. **Identity provenance UX (VOY-30-014, match
rows):** every identifier row shows per-identifier provenance (`crm-ec · primer visto 2026-03-02`),
every applied link shows its link provenance (the evidence above), and the resolver KPI strip shows
the **consolidation KPI** (`perfiles consolidados 68% · cobertura de match 97.2%`).

**Audience form (F):** `rule` (`orders.gap > 30d and tier = gold`) · `size` (`128 402`) ·
`computed_at` (`14:05`) · `destinations` (`email-esp · ads`) · consent filter enforced at compute
time. **Predictive criteria (VOY-30-013, CR7 match):** a rule may include churn/propensity scores
computed via 26/08 — each criterion renders the score's model/version + freshness (`score churn v3 ·
actualizado 6 h`) and is a criterion only; the agent never treats a score as a decision.

**Profile API (H):** `endpoint` (`GET /v1/profile/{id}` — `spec-only · gap`) · `key`
(`cdp-live-…8f2`, shown once) · `usage` (`12.4 k requests/d · top-1 campaña 61%`).

**DSR form (I):** `id` (`dsr-118`) · `type` (`erasure GDPR` / `acceso LOPDP` / `revocación consent`) ·
`clock` (`queda 12 d de 30`) · `status` (`IN PROGRESS` / `DONE`) · execution action. Clock defaults
`GDPR 30 d · LOPDP 15 d` are `[inferred]` design constants pending legal pinning (deep-link `09`).

## 6. State matrix (all states per `09 §8` + flow states)

| State | Rendering rule |
|---|---|
| **empty** | Editorial voice (`typography.family.editorial`, italic): "Sin candidatos de merge — el motor no propuso coincidencias"; no fabricated profiles or candidates |
| **loading** | Skeleton rows + `aria-live="polite"` (`motion.duration.slow` shimmer) |
| **denied (403/401)** | Hard denial card (reason, request id, "no data shown"); JWT↔`X-Tenant-ID` mismatch → 403 fail-closed |
| **degraded (policy-store down)** | Fail-closed banner `theme.light.warning-bg`: "Governance unavailable — merges, activation and erasure are denied"; all gates disabled; clocks keep running and are displayed as such |
| **partial-data** | Stale attributes render `warn` + age (`120 d`); unknown ≠ 0 — missing consent renders `UNKNOWN`, never `GRANTED` |
| **pending-approval** | Merge candidates and DSR executions carry `PENDING` chips + Approvals (14) link; timeout → `expired` receipt, never auto-approved |
| **conflict** | Two stewards editing one consent record → conflict banner with both revisions (`Amend`/`Overwrite` typed confirm); agent drafts create new revisions, never clobber |
| **offline** | Profile stream drop → `Offline` badge within `motion.duration.slow`; `Calcular`/`Activar`/`Ejecutar borrado` disabled; clocks continue server-side and re-render on reconnect |
| **long-text / i18n** | ES-EC/EN strings wrap at `spacing.4`; values truncate + full value on focus; locale dates; German-length labels wrap, never clip |

**Merge lifecycle:** `agent-proposed` (evidence diff) → `PENDING` → `approved` (human) → `MERGED` →
`unmerged` (inverse receipt). **DSR lifecycle:** `requested` (clock starts) → `in progress` →
`executed` (human gate) → `propagated` (receipts per destination) → undo = `restore` (new receipt).

## 7. Permission & tenant matrix

| Action | Tenant admin | Data steward | Marketing analyst | Privacy officer | Agent (API principal) |
|---|---|---|---|---|---|
| View profile / candidates / audiences / DSR | ✔ | ✔ | ✔ (masked per clearance) | ✔ | ✔ read-only within grants |
| Draft merges / segments / campaigns | ✔ | ✔ | ✔ | ✖ | ✔ draft via granted tools |
| `Aprobar merge` / `Unmerge` | ✔ | ✔ **if not the requester** (REJECT-SELF) | ✖ | ✖ | ✖ **never approves its own merge** |
| `Calcular` audience | ✔ | ✔ | ✔ | ✖ | ✔ granted tool (read-only compute) |
| `Activar` / `Conectar` | ✔ (`write:activation`) | ✔ | ✔ **if not the requester** | ✖ | ✖ **never** (human-only) |
| `Editar consentimiento` | ✔ | ✔ | ✖ | ✔ | ✖ **never changes consent** |
| `Ejecutar borrado` (DSR) | ✔ | ✖ | ✖ | ✔ **human-only** | ✖ executes only after the human gate |
| `Crear clave` / `Revocar` | **human-only** | ✖ | ✖ | ✖ | ✖ never sees keys |
| `Marcar stale` / proposals | ✔ | ✔ | ✔ | ✔ | ✔ propose only |

Tenant rule: every route is tenant-scoped (`X-Tenant-ID` bound to JWT; mismatch 403, fail-closed).
Cell-level sovereignty is enforced on reads and exports — masked cells show `blocked`, never empty lies.

## 8. AGENT CONTRACT (this screen)

- **Tools invocable here (via `POST /mcp-gateway/tools/call`):** `voyant.cdp.identity.propose`
  (mockup-pinned card), `voyant.cdp.identity.diff`, `voyant.cdp.audience.build|size`,
  `voyant.cdp.campaign.draft`, `voyant.cdp.consent.scan`, `voyant.cdp.dsr.prepare`. Registry spellings
  are `[unverified]` and pinned at implementation from `GET /mcp-gateway/tools/list`. Unpermitted
  tools are **invisible** (fail-closed, `09 §1`).
- **Powers:** propose merges with evidence diffs, propose segments and campaign drafts, scan consent
  per cell, prepare DSR responses, propose freshness flags.
- **Limits (normative):** **REJECT-SELF** — the agent never approves its own merge, never enables
  activation, never changes consent, never executes erasure, never issues/revokes keys (AC-AG-003):
  affordance hidden **and** service refuses fail-closed with a denial receipt.
- **Execution honesty:** proposals carry their evidence and their uncertainty (`[inferred]` on fuzzy
  matches); a proposal is never rendered as a decision; `Calcular` is compute-only and writes nothing
  to destinations. DENY is terminal per call.
- **Forbidden moves:** never see/set/echo keys or credentials; never touch `REVOKED` cells in drafts;
  never pause a statutory clock; never mark a human's approval item done on the human's behalf.
- **Receipts:** every gateway invocation returns `audit_id`; each proposal, approval, activation,
  consent change and erasure writes a receipt + lineage edge to ledger 15. Denied calls emit no
  lineage (the tool never ran). Undo = `unmerge` / `restore` — a **new** receipt, forward-only.

## 9. API bindings (`spec-only · gap` — no CDP backend exists)

| Mount | Routes | Status | Used by |
|---|---|---|---|
| `/v1/cdp` (`spec-only · gap`) | GET `/profiles/{id}` `/identity/candidates` `/audiences` `/dsr` · POST `/identity/candidates` `/identity/approve` `/identity/unmerge` `/audiences` `/audiences/{id}/compute` `/audiences/{id}/activate` `/activation/connectors/{id}/connect` `/consent` `/dsr` `/dsr/{id}/execute` `/apikeys` `/apikeys/{id}/revoke` | **`spec-only · gap` — designed, not built; nothing verified** | Entire screen |
| Real-Time Profile API | `GET /v1/profile/{id}` | **`spec-only · gap`** (latency target `< 50 ms` is a design goal, `[unverified]`) | Region H |
| MCP gateway (`live` spine) | `voyant.cdp.*` tools (§8) via `POST /mcp-gateway/tools/call` | `live` gateway · tool naming `[unverified]` | Agent lane tool-cards |
| Governance | `/approvals` `/audit` `/lineage` + DSR/sovereignty policy store | `live` (governance spine) | Merge/activation/erasure gates, clocks, receipts |

**Gap register (honest):**
- **No CDP backend:** identity resolution, audience engine, activation and DSR execution are
  `spec-only · gap` end-to-end; mockup counts (`4.8 M perfiles`, `97.2% match`, sizes) are
  **illustrative** `[unverified]`.
- **Statutory clocks** (`GDPR 30 d · LOPDP 15 d`) are `[inferred]` design constants pending legal
  pinning (deep-link `09`); the countdown UI is honest about which statute applies.
- **Fuzzy match scores** (`0.92`, `0.81`) are illustrative; the scoring method is `[inferred]`.
- **Propagation to destinations** (activation + erasure) is designed, not built — receipts will be
  per-destination once connectors exist (`spec-only · gap`).

## 10. Honesty register

| Claim in UI/spec | Marker | Truth |
|---|---|---|
| Profile counts, match rate, audience sizes | `[unverified]` | Illustrative mockup data |
| `tel 0.92` / `fuzzy 0.81` evidence scores | `[inferred]` | Probabilistic; never presented as certainty |
| `GET /v1/profile/{id}` + `< 50 ms` | `spec-only · gap` | No serving layer exists |
| DSR clock day counts | `[inferred]` | Legal defaults pending pinning in 09 |
| Connector classes (email ESP · ads · CRM · webhook · SMS) | naming only | Generic classes — no vendor strings; no connector backend |
| Consent propagation receipts | `spec-only · gap` | Designed; destination writes unimplemented |
| Governance receipts/approvals/lineage/sovereignty | `live` | Verified spine (2026-12-15 inventory) |
| Everything on `/v1/cdp` | `spec-only · gap` | Designed surface — nothing invented as verified |

## 11. Benchmark traceability + why-we-differ

**Palantir must-clone (`08-PALANTIR-BENCHMARK.md` §8):** **#2** Standard/Configured Object Views ×
Full/Panel form factors — the Customer 360 attribute table auto-renders from the object schema and the
inspector is the panel form; **#3** action-types spine (parameters → submission criteria → execution →
side effects → undo + action log) — mapped to merge/activate/erasure transitions with policy criteria
and inverse-receipt undo; **#10** inline action form / governed write-back — mapped to
`Editar consentimiento` with validation and propagation; **#15** access grants + request-access +
approvals inbox — mapped to the merge/activation/erasure approval rows; **#16** Markings w/ propagation
visibility (`stop_propagating`, simulation, security diffs) — mapped to consent/sovereignty propagation
with visible per-cell status.

**Databricks CustomerLake class (`research/leading-systems-benchmark.md` §2.1a row "Lakewatch SIEM ·
CustomerLake CDP"):** their words — "The Agentic CDP built in Databricks"; "without moving or
duplicating data"; Agentic Identity Resolution "AI-driven learning with existing rules"; Real-Time
Profile API; marketing agents "infinity campaigns". Register status at 2026-12-16: **MISSING** for
Voyant ("decision: CUT/pending"). **This screen reopens that row as a governed surface** — status
`spec-only · gap` end-to-end (§9); related §2.1 row "Unity Catalog grants/tags/classification"
(`partial`) is where auto-classification of customer attributes remains an RFP item.

| Requirement ID | Screen surface | Benchmark anchor | Why we differ |
|---|---|---|---|
| VOY-30-001 | Customer 360 provenance/freshness/consent | §2.1a "without moving or duplicating data" — `MISSING` → `spec-only · gap` | Profiles are views over source data with **cell-level sovereignty** — consent is per field, not per table |
| VOY-30-002/003 | Identity resolution + unmerge | §2.1a Agentic Identity Resolution "AI-driven learning with existing rules" — `MISSING` | Agent proposes with an evidence diff; the human approves (REJECT-SELF) and unmerge is an inverse receipt |
| VOY-30-004/005 | Audiences + activation | §2.1a marketing agents "infinity campaigns" — `MISSING` | `REVOKED` cells are excluded at compute time; activation enable is human-only |
| VOY-30-006 | Real-Time Profile API keys | §2.1a "Real-Time Profile API" — `MISSING` → `spec-only · gap` | Keys shown once, usage-metered, human-only lifecycle |
| VOY-30-007/008 | Consent & DSR panel | Sovereignty/DSR law (§4 exceed matrix: "EC residency + LOPDP/GDPR clocks") | Statutory clocks are first-class UI, erasure is human-only and propagates with receipts |
| VOY-30-009/010/011 | Agent drafts + receipts + consent write | §0 dual-drive law + `08 §8` #3/#10 | Both lanes share one artifact schema and one forward-only ledger |
| VOY-30-001 | Per-cell consent sovereignty | `research/2026-12-16-exceeds-register.md` §1.6 (CR7 EXCEED: "every attribute = provenance + freshness + consent; REVOKED cell leaves activation AND exports") | Per-category consent is the market's best; ours is per **cell** |
| VOY-30-002/003 | Merge approval + unmerge-as-inverse-receipt | Exceeds-register §1.6 (CR7: "unmatched by any mainstream CDP" — no merge gate anywhere, no unmerge) | Agent proposes with evidence diff → human approves (REJECT-SELF); unmerge = inverse receipt |
| VOY-30-007/008 | DSR statutory clocks + `Ejecutar borrado` + per-destination erasure receipts | Exceeds-register §1.6 (CR7: market shows status tables + explicit downstream non-guarantees) | Countdowns (LOPDP 15 d `[inferred]` / GDPR 30 d `[inferred]`) + human-only execution + a receipt per destination — the market's non-guarantee becomes our evidence |
| VOY-30-013 | Predictive scores as audience criteria | Exceeds-register §3 must-match row (CR7 delta 2: "scores via 26/08 as audience criteria") | We match CDP scoring and gate it: scores are criteria with model provenance, never decisions |
| VOY-30-014 | Identity provenance UX | Exceeds-register §3 must-match row (CR7 delta 5: per-identifier, link provenance, consolidation KPI) | Matched in the resolver/inspector with receipts behind every link |
| VOY-30-006 | Profile API SLO | Exceeds-register §3 must-match row (CR7 delta 3: "pin SLOs in RFP §5 non-functional") | `< 50 ms` stays `[unverified]` here and is pinned in RFP §5 non-functional — never claimed as measured |

**Where Voyant exceeds:** cell-level sovereignty with statutory DSR clocks (LOPDP/GDPR) ·
REJECT-SELF enforced on identity resolution · forward-only receipts incl. inverse-receipt `unmerge` ·
human-only activation/consent/erasure gates, labeled instead of hidden · fail-closed policy engine.
CustomerLake automates profiles and campaigns; Voyant governs who may decide about a person's data.
**Octoparse:** no row applies — web-data collection is out of this module's scope.

## 12. Flows — J4 dual-drive + Mermaid

**(a) COMPLETE ACTION FLOWCHART** — every module action, fail-closed + human-only gates labeled:

```mermaid
flowchart TD
  A[Entry - tool-sheet or row or inbox or YACHAQ.AI chat] --> B[New merge draft - agent evidence diff]
  B --> C[Merge candidate c-100245 and c-204811 - diff shown]
  C --> D{Aprobar merge - HUMAN ONLY - REJECT-SELF}
  D -->|agent attempts approve| E[Fail-closed - denial receipt - affordance hidden]
  D -->|human rejects| F[Rechazar - reason recorded]
  F --> G[Receipt write - merge_rejected]
  D -->|human approves| H[Merge applied - lineage updated]
  H --> I[Receipt write - merge_approved to ledger 15]
  H --> J[Unmerge - inverse operation]
  J --> K[Receipt write - unmerge_done - forward only]
  A --> L[Build audience - segment builder]
  L --> M[Calcular - size computed with consent filter]
  M --> N[Receipt write - audience_calculated]
  M --> O{Activar - HUMAN ONLY}
  O -->|agent| E
  O -->|human| P[Activation enabled - REVOKED cells excluded]
  P --> Q[Receipt write - activation_enabled]
  A --> R[Draft campaign - agent draft]
  R --> S[Receipt write - campaign_drafted]
  A --> T[Check consent - per-cell scan]
  T --> U[Editar consentimiento - HUMAN ONLY]
  U --> V[Consent propagated to all destinations]
  V --> W[Receipt write - consent_changed]
  A --> X[Run DSR or Solicitar DSR - request opened]
  X --> Y[Statutory clock LOPDP or GDPR starts - deep link 09]
  Y --> Z{Ejecutar borrado - HUMAN ONLY}
  Z -->|agent before gate| E
  Z -->|human gate passed| AA[Erasure executed + propagated]
  AA --> AB[Receipt write - erasure_executed - undo = restore receipt]
  A --> AC[Crear clave - HUMAN ONLY - shown once]
  AC --> AD[Receipt write - apikey_created]
  AC --> AE{Revocar - HUMAN ONLY}
  AE --> AF[Receipt write - apikey_revoked]
  A --> AG[Conectar - HUMAN ONLY credentials]
  AG --> AH[Receipt write - integration_connected - secret never rendered]
  A --> AI[Ver lineage - opens 09]
  A --> AJ[Marcar stale - freshness flag]
  AJ --> AK[Receipt write - field_marked_stale]
  A --> AL[Ver 09 - governance deep link]
```

- Lane rule (J4): draft → evidence diff → **human merge gate** → inverse-receipt `Unmerge`;
  segment → compute → **human activation gate**; DSR → statutory clock → **human erasure gate** →
  propagation receipts. Every human-only gate is fail-closed with a denial receipt (AC-AG-003).

**(b) AGENT-LANE** (YACHAQ.AI proposes the mockup's merges):

```mermaid
sequenceDiagram
  participant H as Human
  participant A as YACHAQ.AI agent
  participant G as MCP gateway
  participant C as CDP UI
  participant R as Receipts ledger
  H->>A: Revisa los candidatos de merge de Ana Torres
  A->>G: voyant.cdp.identity.propose c-100245
  G->>C: read-only evidence pull - sources + consent scan
  C-->>G: email exact + tel 0.92 + 3 devices - 1 cell REVOKED
  G-->>A: candidates + diff + audit_id
  A->>C: attach evidence diff - propose merge - flag REVOKED cell
  A->>R: RECEIPT merge proposed - human approval required
  Note over A,H: REJECT-SELF — the agent cannot approve its own merge
  H->>C: Aprobar merge - human gate
  C->>R: merge_approved receipt - undo = unmerge inverse receipt
```

**(c) HUMAN-LANE** (parity: same artifact schema + receipts, actor differs):

```mermaid
sequenceDiagram
  participant H as Human
  participant C as CDP UI
  participant P as Policy + DSR service
  participant R as Receipts ledger
  H->>C: Editar consentimiento - email marketing GRANTED
  C->>P: consent change + propagation to 3 destinations
  P-->>C: propagated - receipts per destination
  H->>C: Solicitar DSR - erasure GDPR dsr-118
  C->>P: statutory clock starts - 30 d countdown
  H->>C: Ejecutar borrado - human-only gate
  C->>P: erasure + propagation + sovereignty checks
  C->>R: erasure_executed + consent_changed receipts - undo = new receipt
```

## 13. Accessibility (WCAG 2.2 AA · EN 301 549)

- Focus ring: `border.width.focus-ring` (2px) `theme.light.border-focus` + 2px offset (2.4.7); attribute
  rows, merge candidates, DSR rows and inspector fields reachable in §3 order.
- Color never the only signal (1.4.1): consent states are text (`GRANTED`/`PENDING`/`REVOKED`), clocks
  are words + ratios (`queda 12 d de 30`); `human-only` / `REJECT-SELF` notes are textual.
- Contrast: `theme.light.text-primary` on `theme.light.surface-card` (AA); brand via `theme.light.brand-text`.
- Live regions: merge decisions and erasure outcomes announce via `aria-live="polite"`; denial and
  fail-closed outcomes use `role="alert"` when blocking.
- Clocks announce once per state change, not per tick (screen-reader noise guard); countdowns carry
  `aria-live="off"` during ticking and a summary on focus.
- Icon-only controls carry aria-labels (`Inbox`, `YACHAQ.AI`, pane-collapses); per-row actions carry
  scoped labels (`Aprobar merge c-100245`).
- Motion: `motion.duration.*`; `prefers-reduced-motion: reduce` → `motion.duration.reduced` (2.3.3).
- Targets ≥24×24 CSS px (2.5.8); errors state cause + next action inline (3.3.1/3.3.3); masked values
  are announced as `blocked por sovereignty`, never as empty.

## 14. Telemetry + acceptance criteria

Telemetry (to `/alerting` + audit): `cdp.profile_viewed`, `cdp.merge_proposed`, `cdp.merge_approved`,
`cdp.merge_rejected`, `cdp.merge_unmerged`, `cdp.audience_calculated`,
`cdp.audience_activated`, `cdp.activation_connected`, `cdp.campaign_drafted`, `cdp.consent_scanned`,
`cdp.consent_changed`, `cdp.dsr_opened`, `cdp.dsr_clock_warned`, `cdp.dsr_erasure_executed`,
`cdp.apikey_created`, `cdp.apikey_revoked`, `cdp.field_marked_stale`, `cdp.policy_denied`. Every event
carries tenant, actor (user/agent), object id, `audit_id`.

| AC | Statement |
|---|---|
| AC-30-001 | Every Customer 360 attribute renders provenance + freshness + consent; `REVOKED` cells are visibly excluded from activation and exports ("una celda REVOKED sale de activación y de exports"). |
| AC-30-002 | Merge candidates show the agent's evidence diff; `Aprobar merge` is hidden from the requester-agent and refused fail-closed (AC-AG-003 REJECT-SELF). |
| AC-30-003 | `Unmerge` reverses an applied merge as a **new** forward-only receipt (never a silent edit) and restores the pre-merge lineage. |
| AC-30-004 | Audiences render rule, size, `computed_at` and destinations; `Calcular` applies the consent filter and writes an `audience_calculated` receipt. |
| AC-30-005 | Activation connectors are named as classes only; `Activar` and `Conectar` are human-only and agent attempts return denial receipts. |
| AC-30-006 | API keys are shown once at creation, usage is metered per key, and `Crear clave`/`Revocar` are human-only with receipts. |
| AC-30-007 | The DSR panel shows the statutory clock per request (`queda 12 d de 30`) with the statute named and a `Ver 09` deep link; the clock never pauses. |
| AC-30-008 | `Ejecutar borrado` is human-only, propagates to all destinations and writes an `erasure_executed` receipt whose undo is a `restore` receipt. |
| AC-30-009 | The agent lane drafts merges/segments/campaigns within grants and never approves, activates, changes consent or executes erasure (REJECT-SELF, affordance hidden + service fail-closed). |
| AC-30-010 | Every write on this screen emits a receipt to ledger 15 with actor lane (user/agent) and undo handle. |
| AC-30-011 | `Editar consentimiento` is human-only and its propagation to downstream destinations is receipted per destination. |
| AC-30-012 | Policy-store outage renders the fail-closed banner disabling merges, activation and erasure while clocks continue; stream drop renders `Offline` without losing the profile. |
| AC-30-013 | A predictive-score criterion renders its score, model/version and freshness; the score never auto-targets anything — `Activar` stays human-only regardless of score. |
| AC-30-014 | The resolver/inspector renders per-identifier provenance, per-link evidence (link provenance) and the consolidation KPI; a missing provenance field renders `unknown`, never an invented source. |
| AC-30-015 | Documents in identity/DSR evidence render as doc id + receipt link only; no parse/extract/PII affordance exists on this screen (O-40). |
