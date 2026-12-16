# VOY-25 — Document Intelligence · parse · extracción · cola de revisión humana · PII

**Compliance:** ISO/IEC/IEEE 29148:2018 · ISO 9241-11 · ISO 9241-210 · ISO/IEC 25010:2023 · WCAG 2.2 AA · EN 301 549
**Status:** Screen specification of record (forward screen — UI `spec-only · gap` end-to-end). Honesty
markers used throughout: `live` / `partial` / `spec-only · gap` / `[inferred]` / `[unverified]`, bound
to the code inventory of 2026-12-15. **CRITICAL HONESTY:** no document-parse, extraction or review
route is mounted in the verified product (§10 gap register) — every endpoint below is a **proposed
contract** carrying `spec-only · gap`, and every confidence/PII figure in the mockup is
illustrative. This screen closes the `research/leading-systems-benchmark.md` §2.1a **Document
Intelligence** row (`MISSING`, RDP).
**ID scheme:** requirements `VOY-25-<nnn>`; acceptance `AC-25-<nnn>`.
**Visual contract:** `docs/design/mockups/25-document-intelligence.html` (source of truth for the UI
— every button, pill and Spanish copy string in this spec is quoted from it).
**Parent docs:** `screens/06-scraper.md` + `06d-scraper-builder.md` (intake + spec discipline) ·
`screens/04-ontology.md` (output routing to ontology elements) · `screens/08-ml-evals.md`
(evaluation systems labeled distinctly, AC-08-008) · `screens/09-governance-lineage.md` (PII
classifications, AEGIS) · `screens/14-approvals-inbox.md` + `screens/15-receipts-ledger.md` ·
`09-AGENTIC-ADMIN.md` (§8 states, AC-AG-003 REJECT-SELF) · `10-FLOWS.md` (J4) ·
`research/leading-systems-benchmark.md` (§2.1/§2.1a) · `08-PALANTIR-BENCHMARK.md` (§8 must-clone
#3, #4, #10, #12; §9 report-ingestion `[unverified]`).
**Tokens:** named only — `brand-500` · `surface` · `border` · `tint` · `ok` · `warn` · `danger` ·
`info` · `mono` · `display` · `body`. Raw hex is a gate violation. The LLM behind YACHAQ.AI is
**LLM (configurable, System Settings)** — VOY-UIUX-D-02.

---

## 1. Purpose + user stories

Document Intelligence is the **governed document-to-data surface**: document sources (upload · S3 ·
connector), **extraction schemas** (fields · types · validators) with human-only publish, **parse
jobs** (queue · progress · per-doc status · confidence), the **human review queue** where the agent
proposes field values with confidence badges and a human verifies or corrects them, **PII
detection/redaction** under a policy humans own, and **output routing** (dataset · ontology element ·
export). The governing asymmetry: the agent parses, classifies and proposes; **gold labels, schema
publish and PII policy changes are `human-only`** — and an agent never verifies its own extraction.

**Ownership (adjudication `research/2026-12-16-overlap-adjudication.md` O-40).** This screen is the
SOLE owner of document parse, extraction and gold labels — and of the PII treatment of document
content. Screens 29 and 30 **cite documents only** (doc id + its receipt): no second parser, no
second PII treatment, no re-extraction anywhere else in the product.

- **US-25-A** *Data engineer:* "As an engineer, I publish an extraction schema (fields, types,
  validators), point sources at it, and watch the parse queue — publish is my typed decision."
- **US-25-B** *Reviewer:* "As a reviewer, I work a queue of extracted fields with confidence badges;
  I verify high-confidence hits and correct the low ones — the agent's proposal is a draft, never a
  gold label."
- **US-25-C** *Agent (operator role):* "As an agent with granted `voyant.doc.*` tools, I parse,
  classify and propose field values with confidence — I never verify my own extraction for gold
  labels (REJECT-SELF) and I never change PII policy."
- **US-25-D** *Auditor:* "As an auditor, I trace every field from source doc to parse job to review
  decision to output routing receipt, and I see exactly which PII fields were redacted — never their
  values."

### 1.1 DUAL-DRIVE (VOY-UIUX-D-01) — agent lane / human lane / meeting points

| Lane | Surface on this screen | Powers | Limits |
|---|---|---|---|
| Agent-driven | YACHAQ.AI chat + tool-call cards (`voyant.doc.parse` et al., §9) over the same sources list, parse table, review queue and inspector | runs parse/classify jobs within grants, proposes field values with confidence, proposes extraction schemas and validators, drafts routing plans | **never** verifies its own extraction for gold labels (REJECT-SELF, AC-AG-003); never publishes a schema; never changes PII detection/redaction policy; never approves its own proposal; unpermitted tools invisible (fail-closed) |
| Human-driven | Tool-sheet (`Nuevo esquema` · `Parse` · `Clasificar` · `Verificar campo` · `Enrutar salida`), sources rows, review-queue rows (`Verificar` · `Corregir`), PII card, output routing card | authors/publishes schemas, runs parses, verifies/corrects fields into **gold labels**, owns PII policy, routes outputs to dataset/ontology/export, approves/rejects agent drafts, undoes (undo = new receipt) | `human-only` powers are labeled as such; every decision is receipted; secret/credential binding stays human-only (`09 §6`) |

**Where the lanes meet:** (1) **the review queue** — the agent's proposed value ("total = 1,204.50 ·
conf 0.71 · propuesto por agente") sits beside the human's `Verificar`/`Corregir` buttons; the human's
correction is the gold label and lands as a receipt that retrains nothing silently. (2) **the
schema** — the agent proposes `factura_ec v4 · + campo pais`; publishing is human-only and the
proposal stays `pending-approval` in the shared inbox (14) with `Approve` hidden for the requester.
(3) **shared receipts** — parse jobs, corrections, redactions and routes all write to the one ledger
(15) with `audit_id`, actor and lane. Gold-label and schema-publish decisions queue in 14 as
`data_release`-class items (§5 queue-enum extension — `spec-only · gap` until the enum ships;
interim rule: the item renders `action_execution` + a visible `tipo pendiente` honesty chip, never
silently mis-typed). VOY-UIUX-D-02 applies: lane labels, never model labels.

### 1.2 Requirement register (shall)

| ID | Requirement (shall) | AC |
|---|---|---|
| VOY-25-001 | Document sources (upload · S3 · connector) shall render per-source volume, sync state and a `Parse` entry — or `unavailable` on feed failure | AC-25-001 |
| VOY-25-002 | Extraction schemas shall render fields, types and validators; **publishing a schema is `human-only`** (agent = proposal only) | AC-25-002 |
| VOY-25-003 | Parse jobs shall render queue position, progress, per-doc status and per-doc confidence; the agent may run parse/classify within grants | AC-25-003 |
| VOY-25-004 | The human review queue shall render extracted fields with confidence badges; the agent proposes values and the human verifies (`Verificar`) or corrects (`Corregir`) | AC-25-004 |
| VOY-25-005 | **Gold-label approval is `human-only`**; an agent that verifies its own extraction is refused `fail-closed` (REJECT-SELF) — the affordance is hidden too | AC-25-005 |
| VOY-25-006 | PII detection/redaction toggles shall be enforced on parse output; **PII policy change is `human-only`** and values are never rendered | AC-25-006 |
| VOY-25-007 | Output routing shall target a dataset, an ontology element or an export, each leg receipted and lineage-linked | AC-25-007 |
| VOY-25-008 | The agent lane may parse, classify, propose field values and propose schemas — never gold-verify, publish or change PII policy | AC-25-008 |
| VOY-25-009 | REJECT-SELF shall be enforced twice: affordance hidden for the requester (AC-AG-003) and service DENY `fail-closed` with denial receipt | AC-25-009 |
| VOY-25-010 | Every mutating action shall write exactly one receipt (actor, lane, before/after, undo handle); undo is a new receipt (forward-only) | AC-25-010 |
| VOY-25-011 | Confidence and PII values shall render honestly: low confidence as `BAJO`, failed parse as `FALLÓ`, unverified feeds as `unavailable` — never fabricated | AC-25-011 |
| VOY-25-012 | The screen shall enforce tenant binding, label every unverified claim (`spec-only · gap` / `[inferred]` / `[unverified]`) and carry no model-branding string (VOY-UIUX-D-02) | AC-25-012 |
| VOY-25-013 | The review surface shall render document ↔ extracted fields **side-by-side**, and every field shall carry a **per-field citation** (page/region of the source doc) openable from the row — Databricks/Snowflake IDP match | AC-25-013 |
| VOY-25-014 | `Generar esquema` (Generate Schema, IDP match) shall draft an extraction schema from sampled documents; the draft is agent-proposable, the publish stays `human-only` (VOY-25-002) — never auto-published | AC-25-014 |
| VOY-25-015 | `Modo precisión` (Precision mode) shall run a stricter extraction pass prioritizing precision over recall; the mode is labeled on every affected row and confidence stays honest (`BAJO`/`unknown`, never fabricated) | AC-25-015 |
| VOY-25-016 | Human correction + review tables (per-field correction history and review decisions) shall render in the review surface, every row linked to its receipt | AC-25-016 |

## 2. High-fidelity annotated mock (from `25-document-intelligence.html`)

```
┌────────────────────────────────────────────────────────────────────────────────────┐
│ A TOP BAR · Document Intelligence · [Menú][Inspector][YACHAQ.AI] 🔔 (MR ▾)         │
├──────────────┬───────────────────────────────────────────────────┬─────────────────┤
│ B SHELL NAV  │ C KPI · 1,284 docs/7d · 42 en cola · conf 0.91 ·   │ I INSPECTOR ·   │
│  Operations  │   316 campos PII redactados                        │  documento      │
│  Sources     │─────────────────────────────────────────────────────│ F001-000892.pdf │
│  SQL · Onto  │ D FUENTES · upload COLA [Parse] · s3 OK [Parse] · │ parse OK · conf │
│  Pipelines   │   correo compras AUTO [Ver]                        │  0.87 · PII 2   │
│  Scraper ◄   │─────────────────────────────────────────────────────│ esquema v3 ·    │
│  Agents(3)   │ E PARSE JOBS (tabla) · doc · tipo · estado ·       │  ruta salida    │
│  Receipts    │   confianza · revisión (PARSE OK · REVISIÓN ·      │─────────────────│
│  Governance  │   FALLÓ honestos)                                  │ Proposal ·      │
│  Admin       │─────────────────────────────────────────────────────│  agent-drafted  │
│  (status OK) │ F COLA DE REVISIÓN HUMANA ·                        │  total PEND     │
│              │   proveedor 0.96 ALTO [Verificar][Corregir] ·       │  esquema PEND   │
│              │   total 0.71 BAJO [Verificar][Corregir] ·          │  [Verificar]    │
│              │   fecha_emisión 0.99 ALTO [Verificar][Corregir]     │  [Rechazar]     │
│              │   RECEIPT · gold label = solo humano · REJECT-SELF  │ RECEIPT la gold │
│              │─────────────────────────────────────────────────────│  label la firma │
│              │ G PII · detección ON · redacción ON · política     │  un humano      │
│              │   human-only · gold labels human-only               │                 │
│              │─────────────────────────────────────────────────────│                 │
│              │ H RUTAS DE SALIDA · dataset · ontología · export   │                 │
├──────────────┴─────────────────────────────────────────────────────┴─────────────────┤
│ J TOOL-SHEET · [Nuevo esquema] [Parse] [Clasificar] [Verificar campo] [Enrutar salida]│
│ K OVERLAYS · YACHAQ.AI chat (voyant.doc.parse + RECEIPT) · Inbox (Approve/Reject/Open)│
└────────────────────────────────────────────────────────────────────────────────────┘
```

## 3. Layout regions (→ tokens, by name only)

| Region | Purpose | Geometry / tokens |
|---|---|---|
| A Shell top bar | Title (`display`), subtitle (`mono`), 3 pane toggles, Inbox bell, userchip | `surface`, `border`; title `display` |
| B Shell nav | Global navigation (shipped sidebar), `Scraper` active for this screen | `surface`, `border`, active item `brand-500` + `tint` |
| C KPI strip | 4 tiles: docs procesados / 7d, cola de parse, confianza media, campos PII redactados | `surface` tiles, values `display`, detail `body`/`mono` |
| D Sources list | Row per source: kind icon (upload · S3 · connector), name+path (`mono`), volume/sync line, state pill, `Parse`/`Ver` | `surface` rows, `border` dividers; pills `warn` COLA · `ok` OK · `info` AUTO |
| E Parse jobs table | Per doc: id (`mono`), tipo, estado (`PARSE OK`/`REVISIÓN`/`FALLÓ`), confianza, revisión | `dtable` in `surface`; status = icon + text, never color alone |
| F Review queue | Field rows: name + proposed value, confidence + badge (`ALTO`/`BAJO`), provenance `propuesto por agente`, `Verificar`/`Corregir`, REJECT-SELF receipt strip | `surface` rows; badges `ok`/`warn` with words; receipt strip `tint` |
| G PII card | Detection/redaction toggles (ON), policy ownership (`human-only`), gold-label rule | `surface`; key `body` semibold, value `mono`; words `human-only` visible |
| H Output routing | dataset · ontology element · export targets with lineage notes | `surface`; values `mono` |
| I Inspector | Selected doc: parse result, confidence spread, PII count, schema version, route + agent proposals (`Verificar`/`Rechazar`) + receipt strip | `surface`, key-values `body`/`mono`; proposals `warn` `PENDING` |
| J Tool-sheet | Five screen tools + collapse; "YACHAQ.AI drives the same tools via J4" | bottom sheet `surface`; buttons `border` secondary |
| K Overlays | YACHAQ.AI chat + Inbox (shared controls) | `zIndex.modal`, `role="dialog"` pattern |

## 4. Button register (every control in the visual contract)

Columns: label exactly as in the mock · icon · states · click behavior → state change ·
permission · receipt · undo. (`Generar esquema` and `Modo precisión` are additions from the
2026-12-16 adjudication/IDP-match rows — **the visual-contract mockup predates them and needs a
matching mockup pass**; until then these two rows carry `spec-only · gap` like the rest of the
screen.)

### 4.1 Tool-sheet (screen tools)

| Label | Icon | States | Click behavior → state change | Permission | Receipt | Undo |
|---|---|---|---|---|---|---|
| `Nuevo esquema` | `rule` | enabled Admin/Operator; hidden Analyst/Viewer; disabled `degraded` | Opens the schema form (§5); agent-issued opens the same form pre-filled as a **proposal** | `write:schemas` (human publish) | `doc.schema.published` (human) / `doc.schema.proposed` (agent) | `Undo = revert schema version` (new receipt) |
| `Generar esquema` | `auto_fix` | enabled Admin/Operator on sources with parsed docs; hidden Analyst/Viewer | Drafts an extraction schema from sampled documents (IDP Generate-Schema parity) into the `Nuevo esquema` form as a **proposal**; publish stays `human-only` (VOY-25-002) | `write:schemas` (human publish) | `doc.schema.proposed` (agent draft) / `doc.schema.published` (human) | `Undo = revert schema version` |
| `Modo precisión` | `center_focus_strong` | toggle on the parse/classify run; disabled `degraded` | Runs the stricter precision-over-recall pass; mode is stamped on every resulting row | `write:documents` / granted `voyant.doc.parse` | `doc.parse` (mode field) | `Undo = re-run parse` |
| `Parse` | `play_arrow` | enabled on sources with pending docs | Runs parse for the selected source; rows move `COLA` → per-doc status with confidence | `write:documents` (human) / granted `voyant.doc.parse` (agent) | `doc.parse` | `Undo = re-run parse` (new receipt; never a silent overwrite) |
| `Clasificar` | `category` | enabled | Classifies parsed docs into types (factura · contrato · remisión); classification is a proposal when agent-issued | `write:documents` | `doc.classified` | `Undo = re-classify` (new receipt) |
| `Verificar campo` | `task_alt` | **hidden** when actor == requester and the field is agent-proposed (REJECT-SELF); **human-only** for gold labels | Verifies the selected field as a gold label | **human-only** | `doc.gold.approved` | `Undo = revert gold label` (new receipt) |
| `Enrutar salida` | `alt_route` | enabled after ≥1 verified field | Opens the routing form (§5): dataset · ontology element · export | `write:documents` | `doc.route` | `Undo = unroute` (new receipt) |
| sheet collapse | `keyboard_arrow_down` | always enabled | Collapses the tool-sheet to its handle | any | none | n/a |

### 4.2 Source rows · review queue rows · inspector

| Label | Icon | States | Click behavior → state change | Permission | Receipt | Undo |
|---|---|---|---|---|---|---|
| `Parse` (facturas-noviembre.zip row — primary) | `play_arrow` | enabled when `COLA` | Queues the 42 pending docs into the parse job table | `write:documents` | `doc.parse` | `Undo = re-run parse` |
| `Parse` (s3://acme-docs/contratos row) | `play_arrow` | enabled (resync) | Re-syncs the connector source; per-doc rows update | `write:documents` | `doc.parse` | `Undo = re-run parse` |
| `Ver` (correo compras row) | `visibility` | always enabled | Opens the source detail (filter/sync settings, read-only for Viewer) | `read:documents` | none | n/a |
| `Verificar` (proveedor · total · fecha_emisión rows) | `task_alt` | **hidden** when actor == requester for its own proposal (REJECT-SELF); `human-only` for gold labels | Marks the proposed value as verified gold label (`ALTO`/`BAJO` notwithstanding) | **human-only** | `doc.gold.approved` | `Undo = revert gold label` |
| `Corregir` (same rows) | `draw` | enabled for reviewers | Opens the correction input (§5); corrected value becomes the gold label with provenance | **human-only** | `doc.field.corrected` | `Undo = revert correction` (new receipt) |
| `Verificar` (inspector proposal: `total = 1,204.50`) | `task_alt` | hidden for the proposing agent | Same gold-label path from the inspector | **human-only** | `doc.gold.approved` | `Undo = revert gold label` |
| `Verificar` (inspector proposal: `esquema factura_ec v4`) | `task_alt` | hidden for the proposing agent | Accepts the schema proposal → routed to `Nuevo esquema` publish flow (**human-only** publish) | human, not the requester | `doc.schema.published` | `Undo = revert schema version` |
| `Rechazar` (inspector proposals) | `close` | enabled for deciders; hidden for the proposing agent | Marks proposal `REJECTED` with reason; drafts are never deleted silently | human Admin/Operator | `doc.schema.rejected` | `Undo = re-open draft` (new receipt) |
| `Colapsar inspector` | `chevron_right` | always enabled | Collapses/restores the detail panel | any | none | n/a |

### 4.3 Inbox overlay + shell chrome + agent dock

| Label | Icon | States | Click behavior → state change | Permission | Receipt | Undo |
|---|---|---|---|---|---|---|
| `Approve` (Gold-label review · Schema publish items) | `task_alt` | **hidden** when actor == requester (AC-AG-003) | Same decisions as `Verificar` / schema publish from the shared inbox (14) | human, not the requester | `doc.gold.approved` / `doc.schema.published` | as above |
| `Reject` (inbox items) | `close` | enabled for deciders | Rejects with reason → `doc.schema.rejected` / `doc.field.rejected` | human Admin/Operator | `doc.schema.rejected` | `Undo = re-open draft` |
| `Open` (inbox mention) | `open_in_new` | always enabled | Deep-links the doc review thread; no mutation | any | none | n/a |
| Inbox minimize / close · chat minimize / maximize / close · `Menú` · `Inspector` · `YACHAQ.AI` · bell · userchip · `Colapsar menú` · send · `agent-fab` | shell chrome | always enabled | Shell law `00`: panes toggle, overlays open/close, composer sends prompt (tool calls grant-gated) | any | per action | per action |

## 5. Forms & inspector fields

**Source form:** `name` (`facturas-noviembre.zip`) · `kind` (upload · s3 · connector) · `path`
(`s3://acme-docs/contratos`, `mono`) · `sync` (manual · cada 1h) · `filter` (adjuntos filtrados).
**Schema form (`Nuevo esquema`):** `name` (`factura_ec`) · `version` (`v3` → `v4`) · `fields[]`
(`proveedor` text · `total` number · `fecha_emisión` date · `pais` text [new in v4]) · `validators[]`
(required · regex · range · cross-field `[inferred]` — enum pinned at implementation) · `publish`
(**human-only**, typed confirm). **Parse job fields (table):** `Documento` (`F001-000892.pdf`) ·
`Tipo` (factura · contrato · remisión) · `Estado` (`PARSE OK` · `REVISIÓN` · `FALLÓ`) · `Confianza`
(`0.94` / `0.62` / `—`) · `Revisión` (pendiente · humano asignado · reintento). **Review field
row:** `campo` (proveedor · total · fecha_emisión) · `valor propuesto` (`"Distribuidora Andes SA"` ·
`"1,204.50"` · `"2026-11-28"`) · `confianza` (`0.96` ALTO · `0.71` BAJO · `0.99` ALTO) · provenance
(`propuesto por agente` / `OCR doble`). **PII card:** `detección` (cédula · RUC · email · teléfono ·
ON) · `redacción` (máscara parcial · hash reversible · ON) · `política` (`cambio human-only`) ·
`gold labels` (`aprobación human-only · agente nunca verifica lo suyo`). **Output routing form:**
`dataset` (`facturas_ec` · upsert por doc_id) · `ontología` (elemento `Factura` (04) · provenance) ·
`export` (CSV/JSONL · recibo por corrida). **Inspector (selected `F001-000892.pdf`):** `parse`
(`OK · 2.1s · OCR doble · 1 página`) · `confianza` (`0.87 media · 8 campos · 2 bajo 0.75`) · `PII`
(`2 campos redactados · cédula · teléfono` — **indicators only, never values**) · `esquema`
(`factura_ec v3 · publicado por humano`) · `ruta salida` (`facturas_ec + elemento Factura`).
**Receipt strip (quoted):** "el agente propone valores · verificar la gold label es solo humano ·
REJECT-SELF".

**IDP review surface (side-by-side, Databricks/Snowflake match):** the review canvas renders the
source document beside its extracted fields (`Documento` ↔ `Campos`); every field row opens a
**per-field citation** — the page/region of the source doc the value came from (`cita: p.1 · región
4`, `mono`) — and **correction + review tables** list, per field, who corrected what when and which
review decision applied, each row linked to its receipt (undo = new receipt).
**Schema draft from `Generar esquema`:** same `Schema form` fields (`name` · `version` · `fields[]` ·
`validators[]`), prefilled from samples, marked `propuesto` until a human publishes.
**Precision mode:** a run-level toggle stamped on affected rows (`modo precisión`) — stricter
extraction (precision over recall) with the same honest confidence vocabulary (`ALTO`/`BAJO`/
`unknown`).

## 6. State matrix (all nine states per `09 §8`)

| State | Rendering rule |
|---|---|
| **empty** | No sources yet: editorial voice (`display` italic): "Sin documentos todavía — sube un archivo o conecta una fuente." + `Parse` hint; review queue renders zero with an honest `0`, never ghost fields |
| **loading** | Skeleton rows (`surface` + `tint` shimmer) + `aria-live="polite"`; parse progress renders real queue position, never a fabricated percentage |
| **partial** | A doc without confidence (`—`) renders `unknown`, not `0`; a failed connector leaves its rows `unavailable` + last-success timestamp; the KPI strip never blanks entirely |
| **error** | Parse failure renders `FALLÓ` + reason + `reintento` action (mock: `remisión-771.pdf · OCR ilegible`); validator failures name the failing rule in text |
| **permission-denied (403/401)** | Hard denial card: reason (`write:schemas` / tenant binding), request id, "no data shown"; JWT↔`X-Tenant-ID` mismatch → 403 card citing `tenant-binding` |
| **degraded (policy-store down)** | Fail-closed banner `warn`: "Governance unavailable — schema publish, gold labels and PII changes are denied"; agent proposals stop landing as approvable |
| **pending-approval** | Agent proposals (values, schema v4) carry the chip + Approvals (14) link; timeout → `expired` receipt, back to draft — never auto-verified |
| **offline** | Upload/connector drop → `Offline` badge within `motion.duration.slow`; mutating buttons disabled; the queue keeps last state labeled with capture time |
| **stale / unknown** | Confidence older than the freshness window carries `stale`; unverified PII counts/estimates render `[unverified]` / `spec-only · gap` — never a simulated number |

**Document lifecycle (flow states):** `received` → `parsing` → `PARSE OK` / `REVISIÓN` / `FALLÓ` →
`proposed fields` → `verified (gold)` / `corrected` → `routed` (dataset · ontology · export).
Gold verification is human-only; nothing routes without ≥1 verified field.

## 7. Permission & tenant matrix

| Action | Admin | Operator | Reviewer | Viewer | Agent (API principal) |
|---|---|---|---|---|---|
| View sources, jobs, queue, PII indicators | ✔ | ✔ | ✔ (own tenant) | ✔ masked | ✔ granted tools (`read`) |
| `Parse` / `Clasificar` | ✔ | ✔ | ✔ (assigned docs) | ✖ | ✔ via granted `voyant.doc.parse` |
| `Nuevo esquema` (draft) | ✔ | ✔ | ✖ | ✖ | ✔ **proposal only** |
| Publish schema | ✔ **typed confirm** | ✔ typed confirm | ✖ | ✖ | ✖ **never** (`human-only`) |
| `Verificar` gold label | ✔ | ✔ | ✔ (assigned queue) | ✖ | ✖ **never** — own extraction refused `fail-closed` (REJECT-SELF) |
| `Corregir` field value | ✔ | ✔ | ✔ (assigned queue) | ✖ | ✖ (may propose a correction draft) |
| PII policy change (detección/redacción) | ✔ **human-only** | ✖ | ✖ | ✖ | ✖ **never** |
| `Enrutar salida` | ✔ | ✔ | ✔ (verified docs) | ✖ | ✔ drafts routing plan (proposal) |
| `Rechazar` proposal | ✔ **if not the requester** | ✔ same rule | ✔ own queue | ✖ | ✖ never approves/rejects its own |
| Bind credentials / connector secrets | **human-only** (`09 §6`) | ✖ | ✖ | ✖ | ✖ never sees secrets |

Tenant rule: every route tenant-scoped (`X-Tenant-ID` ↔ JWT; mismatch 403). Cross-tenant doc ids →
404/403, never a leak. Row actions a principal may not perform are **hidden, never disabled**.

## 8. AGENT CONTRACT (this screen)

- **Tools invocable here (all names `[unverified] · pinned at implementation` from
  `GET /mcp-gateway/tools/list`):** `voyant.doc.parse`, `voyant.doc.classify`,
  `voyant.doc.field.propose`, `voyant.doc.schema.propose`, `voyant.doc.route.propose`,
  `voyant.inbox.list`, `voyant.receipts.get`. The mockup transcript pins `voyant.doc.parse`.
  Unpermitted tools are **invisible** (fail-closed, `09 §1`).
- **Powers (exhaustive):** run parse/classify within grants; propose field values **with
  confidence** and provenance; propose extraction schemas/validators; propose routing plans; read
  redaction indicators (never PII values).
- **Limits (exhaustive, fail-closed):** never verifies its own extraction for gold labels — the
  service refuses with a denial receipt and the affordance is hidden (REJECT-SELF, AC-AG-003);
  never publishes a schema; never changes PII detection/redaction policy; never renders or exfiltrates
  PII values (redaction is enforced server-side, `fail-closed`); never marks a human's review item
  done on the human's behalf; DENY is terminal per call.
- **Confidence honesty (normative):** a proposed value always ships with its confidence and source
  (`propuesto por agente · conf 0.71`); low confidence renders `BAJO`, missing renders `unknown` —
  the agent never upgrades its own confidence and never fabricates a gold label.
- **Receipts:** every gateway invocation returns `audit_id`; parse, classify, proposals,
  verifications, corrections, redactions and routes all write receipts to the shared ledger (15).
  Undo is always a new receipt (e.g. `undo = revert gold label`).
- **Provenance + VOY-UIUX-D-02:** proposals render lane + actor; LLM-dependent labels read "LLM
  (configurable, System Settings)" — never a model name. Where quality evidence appears, the two
  evaluation systems stay labeled distinctly (`08` AC-08-008).

## 9. API bindings + GAP REGISTER (do NOT invent verified endpoints)

**No route below exists in the mounted routers (inventory 2026-12-15). All rows are the proposed
contract, `spec-only · gap`:**

| Proposed mount | Proposed routes | Status | Used by |
|---|---|---|---|
| `/v1/documents` | GET `/sources`; POST `/sources`; GET `/jobs`; POST `/jobs` (parse); GET `/jobs/{id}` | `spec-only · gap` | Sources list, `Parse`, parse jobs table |
| `/v1/documents/schemas` | GET `/`; POST `/` (draft); POST `/{id}/publish` (**human-only**) | `spec-only · gap` | `Nuevo esquema`, schema publish |
| `/v1/documents/review` | GET `/queue`; POST `/fields/{id}/verify`; POST `/fields/{id}/correct` | `spec-only · gap` | Review queue, `Verificar`, `Corregir` |
| `/v1/documents/pii` | GET `/policy`; POST `/policy` (**human-only**) | `spec-only · gap` | PII card toggles |
| `/v1/documents/routing` | GET `/`; POST `/` (dataset · ontology · export) | `spec-only · gap` | `Enrutar salida`, output routing card |
| MCP gateway | `voyant.doc.*` (§8) | `[unverified] · pinned at implementation` | Agent lane tool-calls (`voyant.doc.parse` in the mockup) |
| Governance | `/approvals` `/audit` `/v1/auth` `/lineage` | `live` (governance spine) | Approval gate, receipts, REJECT-SELF actor compare, routing lineage |

**Gap register (honest):**
- **No document pipeline verified:** sources, parse, extraction, review and routing have no mounted
  routes; the module is an RFP contract. Mockup figures (1,284 docs · 0.91 conf · 316 PII fields) are
  **illustrative** and must render `unavailable`/`unknown` until a verified feed exists (AC-25-011).
- **Confidence scoring `[inferred]`:** no scorer is verified; badges (`ALTO`/`BAJO`, thresholds 0.75 /
  0.90) are design constants pinned at implementation.
- **OCR/parse engines `spec-only · gap`:** engine choice is LLM-agnostic configuration ("LLM
  (configurable, System Settings)") and never rendered as a brand (VOY-UIUX-D-02).
- **PII detection/redaction enforcement `spec-only · gap`:** policy storage maps to AEGIS
  classifications (09, `partial`); server-side redaction enforcement is designed-forward.
- **Output routing execution `spec-only · gap`:** `facturas_ec` and ontology element `Factura` (04)
  are illustrative targets; upsert semantics `[inferred]`.
- **Palantir §9 honesty:** "report-ingestion wizard" is recorded there as `[unverified]` / out of
  clone scope — we do not claim to clone any unverified ingestion wizard either.

## 10. Honesty register

| Claim in UI/spec | Marker | Note |
|---|---|---|
| Docs processed · queue · confidence · PII counts | `spec-only · gap` | no verified feed — render `unavailable`/`unknown` at runtime |
| Confidence badges `ALTO`/`BAJO` + thresholds | `[inferred]` | design constants until a scorer is pinned |
| Parse/OCR engine behavior (2.1s, OCR doble) | `[unverified]` | illustrative run stats |
| Redaction `máscara parcial · hash reversible` | `spec-only · gap` | policy design; enforcement unpinned |
| Schema validators (required · regex · range) | `[inferred]` | enum pinned at implementation |
| Routing targets (`facturas_ec`, elemento `Factura`) | `spec-only · gap` | illustrative destinations |
| Gold-label rule "el agente nunca verifica lo suyo" | enforced twice (UI + service) | REJECT-SELF is the verified spine (`09` AC-AG-003) |
| Proposal values (`1,204.50` · `Distribuidora Andes SA`) | mock sample | rendered as agent proposals with confidence, never as facts |

## 11. Benchmark traceability + why-we-differ

| Requirement ID | Screen surface | Benchmark anchor | Why we differ |
|---|---|---|---|
| VOY-25-001/003 | Sources + parse jobs (queue, per-doc status, confidence) | `research/leading-systems-benchmark.md` §2.1a **Document Intelligence** row — their words: **"parse, extract and classify enterprise documents at scale with built-in governance"** — status **MISSING** (RDP) — CLONE target | We render per-doc truth (`PARSE OK`/`REVISIÓN`/`FALLÓ`) with honest confidence; nothing "at scale" bypasses the review gate |
| VOY-25-002 | Extraction schemas + validators, human-only publish | `08-PALANTIR-BENCHMARK.md` §8 **#4** typed transforms + expectations that fail builds — CLONE | Validators fail parses closed; publishing a schema is a typed-confirm human decision with undo |
| VOY-25-004/005 | Human review queue, agent proposes, human verifies | `08-PALANTIR-BENCHMARK.md` §8 **#12** typed agent tool picker + confirm-before-write + citations — CLONE+AGENTIC | Every proposal carries confidence + provenance; **gold labels are human-only** and REJECT-SELF blocks the agent from verifying its own work — no benchmark rows this |
| VOY-25-006 | PII detection/redaction, policy human-only | `research/leading-systems-benchmark.md` §2.1 "Unity Catalog grants/tags/classification" (`partial`) + §2.1a AI-governance class — CLONE (restricted) | Policy changes are `human-only`; redaction is enforced `fail-closed` and values are never rendered anywhere |
| VOY-25-007 | Output routing (dataset · ontology · export) | `08-PALANTIR-BENCHMARK.md` §8 **#10** governed write-back with validation + **#3** action spine (undo + action log) — CLONE+AGENTIC | Every routed row-set carries a receipt and lineage edge; undo = new receipt, never a rewrite |
| VOY-25-009/010 | REJECT-SELF + receipts | §4 exceed matrix "Self-approval ban for agents" + "Receipts + undo ledger" — EXCEED | Double-enforced REJECT-SELF on gold labels; forward-only receipts on every parse/correct/route |
| VOY-25-011 | Honest states (`FALLÓ` · `BAJO` · `unknown`) | `08-PALANTIR-BENCHMARK.md` §9 "report-ingestion wizard" `[unverified]` (no blind cloning) | Unknown ≠ 0; a failed doc stays failed and labeled until a human resolves it |
| VOY-25-013/014/015/016 | Side-by-side doc ↔ fields · per-field citations · `Generar esquema` · `Modo precisión` · correction/review tables | `research/2026-12-16-exceeds-register.md` §4.2 match row "IDP side-by-side + per-field citations + Generate Schema + review tables" (Databricks + Snowflake) | We match the IDP authoring shape AND gate it: gold labels + PII policy stay `human-only` (VOY-25-004/005/006), every citation/review row is receipted, and PII values are never rendered — the market's review tables show what ours never puts on screen |
| VOY-25-002/004/005/006 | Schema publish · gold labels · PII policy `human-only` | `research/2026-12-16-exceeds-register.md` §1.5 "Document gold-label + PII policy gates" — EXCEED (CR5: both vendors weak on exactly this layer) | Agent proposes with confidence; human gold-labels (never self-verifies); PII policy human-only; the never-render-PII rule holds in every state (N-11) |

**Where Voyant exceeds:** the extraction-to-gold transition itself is governed (proposal → confidence
→ human verify → receipt), agents are structurally banned from grading their own work, PII policy
ownership is human-only and rendered as such, and every unverified figure says so. Databricks
parses at scale; Voyant governs what becomes truth.

## 12. Flows — `VOY-DESIGN-10` J4 dual-drive + Mermaid

**(a) COMPLETE ACTION FLOWCHART** — every §4 button → decisions → `human-only` gates → `fail-closed`
branches → named receipt writes:

```mermaid
flowchart TD
  E1[Entry - tool-sheet tools] --> DI[Document Intelligence screen]
  E2[Entry - source and review rows] --> DI
  E3[Entry - inspector proposals] --> DI
  E4[Entry - inbox bell overlay] --> DI
  E5[Entry - agent chat YACHAQ] --> DI
  E6[Entry - shell chrome - panes toggle - no receipt] --> DI
  DI --> NS[Nuevo esquema - form]
  NS --> NV{Publisher}
  NV -->|agent draft| NP[Schema proposal pending-approval]
  NV -->|human publish| NH{HUMAN ONLY typed confirm}
  NH -->|confirm| NSP[Schema published - receipt doc.schema.published - undo = revert version]
  DI --> PA[Parse - source row or tool]
  PA --> PJ[Parse job queued - progress rendered]
  PJ --> PS{Per-doc status}
  PS -->|ok| POK[PARSE OK - confidence rendered]
  PS -->|low confidence| PLW[REVISIÓN - review queue - badge BAJO]
  PS -->|fail| PFL[FALLÓ - reason + reintento - never fabricated]
  POK --> RQ[Review queue]
  PLW --> RQ
  DI --> CL[Clasificar]
  CL --> CLR[Type assigned - factura contrato remisión - receipt doc.classified]
  DI --> RQ
  RQ --> VP[Agent field proposal - value + confidence]
  VP --> VF{Actor == requester}
  VF -->|yes| HD[Verify hidden - REJECT-SELF - service DENY fail-closed]
  VF -->|no| VD{Human decision}
  VD -->|Verificar| VG[Gold label approved - receipt doc.gold.approved - undo = revert]
  VD -->|Corregir| VC[Correction input - corrected gold label - receipt doc.field.corrected]
  VD -->|Rechazar| VR[Proposal rejected - receipt doc.schema.rejected - draft kept]
  DI --> VC
  DI --> SP[Schema proposal in inspector]
  SP --> VF
  DI --> PS2[PII card]
  PS2 --> PT[Policy change request]
  PT --> PTH{HUMAN ONLY}
  PTH -->|agent call| PTD[DENY fail-closed - receipt doc.pii_policy.denied]
  PTH -->|human confirm| PTR[Policy changed - receipt doc.pii_policy.changed]
  PS2 --> PRD[Redaction on parse output - values never rendered - fail-closed]
  DI --> ER[Enrutar salida - form]
  ER --> ERV{Has verified fields}
  ERV -->|no| ERN[Blocked - needs at least one gold label]
  ERV -->|yes| ERT{Target}
  ERT -->|dataset| ERD[Routed to dataset - receipt doc.route - lineage edge]
  ERT -->|ontology| ERO[Routed to ontology element - receipt doc.route - lineage edge]
  ERT -->|export| ERE[Export with receipt - governed destination]
  DI --> IA[Inbox Approve Reject Open]
  IA --> IV{Decision}
  IV -->|Approve| VG
  IV -->|Reject| VR
  IV -->|Open| DI
  NP --> HD
  NSP --> L[Shared ledger 15]
  VG --> L
  VC --> L
  PTR --> L
  ERD --> L
  ERO --> L
  ERE --> L
  DI -.-> DEG[Degraded policy store - publish gold and PII denied fail-closed]
  DI -.-> TEN[JWT vs X-Tenant-ID mismatch - hard 403 card]
  DI -.-> OFL[Offline - mutating controls disabled - queue state labeled]
```

**(b) AGENT-LANE** (YACHAQ.AI parses and proposes values):

```mermaid
sequenceDiagram
  autonumber
  actor AG as Agent (granted tools)
  participant UI as Screen 25
  participant GW as MCP gateway
  participant DP as Document pipeline (spec-only · gap)
  participant HU as Human (Reviewer)
  participant LED as Receipts ledger (15)
  AG->>GW: voyant.doc.parse (facturas-noviembre.zip · 42 docs)
  GW->>DP: parse job queued
  DP-->>GW: 39 ok · 2 low-confidence · 1 failed
  GW-->>AG: result + audit_id
  AG->>UI: field proposals (total 1,204.50 conf 0.71 · proveedor conf 0.96)
  Note over AG,HU: REJECT-SELF — the agent cannot verify its own extraction for gold labels
  AG->>GW: voyant.doc.field.verify attempt on own proposal
  GW-->>AG: DENY fail-closed — denial receipt (gold labels are human-only)
  HU->>UI: Verificar proveedor / Corregir total (human decision — not the requester)
  UI->>DP: gold label stored with provenance
  UI->>LED: doc.gold.approved + doc.field.corrected (undo = new receipt)
  AG->>UI: schema proposal (factura_ec v4 + campo pais) → pending-approval
  HU->>UI: publish via Nuevo esquema (typed confirm · human-only)
  UI->>LED: doc.schema.published (undo = revert schema version)
```

**(c) HUMAN-LANE** (parity: same schema and receipts, actor differs):

```mermaid
sequenceDiagram
  autonumber
  actor HU as Human (Engineer/Reviewer)
  participant UI as Screen 25
  participant DP as Document pipeline (spec-only · gap)
  participant LED as Receipts ledger (15)
  HU->>UI: Nuevo esquema (factura_ec v4) → publish (typed confirm · human-only)
  UI->>DP: schema version stored
  UI->>LED: doc.schema.published (undo = revert schema version)
  HU->>UI: Parse (facturas-noviembre.zip)
  UI->>DP: parse job · per-doc status + confidence rendered
  UI->>LED: doc.parse (before/after · audit_id)
  HU->>UI: PII policy change (detección/redacción) — human-only
  UI->>LED: doc.pii_policy.changed (values never rendered)
  HU->>UI: Verificar / Corregir fields → gold labels
  UI->>LED: doc.gold.approved + doc.field.corrected (undo = revert)
  HU->>UI: Enrutar salida → dataset facturas_ec + elemento Factura
  UI->>LED: doc.route (lineage edge · undo = unroute)
```

- Parity rule: both lanes produce identical artifact schemas (parse job, field proposal, schema
  draft) and identical receipt shapes (AC-25-010); the asymmetry is the human-only power set (gold
  labels, schema publish, PII policy) and the double-enforced REJECT-SELF guard. Honest edges: every
  pipeline edge is `spec-only · gap` until the document service exists (§9). J1/J8 coupling: parse
  health surfaces in Mission Control (01)/Monitoring (22) and every route lands in the audit trail
  (09/15).

## 13. Accessibility (WCAG 2.2 AA · EN 301 549)

- **Keyboard & focus:** `Cmd+K` command palette · `Cmd+Enter` submit focused form/send composer ·
  `/` focus the review filter · `P` `Parse` on selected source · `C` `Clasificar` · `V` / `X`
  `Verificar` / `Corregir` on the selected field (**absent when REJECT-SELF applies**) · `R`
  `Enrutar salida` · `↑`/`↓` move between rows · `A`/`J` `Aplicar`/`Rechazar` equivalents on
  proposals (**absent when REJECT-SELF applies**) · `Esc` close overlay/cancel · `?` keyboard map.
  Focus order: A → B → C → D → E → F → G → H → J (tool-sheet) → K (overlays last, shell law `00`).
  Focus ring `border.width.focus-ring` (2px) `border-focus` + 2px offset, always visible (2.4.7).
- Color never the only signal (1.4.1): status and confidence are icon + label + text
  (`PARSE OK`/`REVISIÓN`/`FALLÓ`, `ALTO`/`BAJO`); `human-only` and `fail-closed` appear as words.
- Contrast: `body` on `surface` ≥4.5:1; large/UI text ≥3:1 (1.4.3/1.4.11); `mono` values share the floor.
- Live regions: parse progress and queue changes announce via `aria-live="polite"`; parse failures,
  denials and PII-policy errors use `role="alert"` (4.1.3).
- Tables `role="table"` with `aria-label`; PII rows render indicators ("2 campos redactados"), never
  values (N-11) — screen readers included.
- Motion: `motion.duration.*`, `prefers-reduced-motion: reduce` → `motion.duration.reduced`
  (2.3.3/2.2.2). Targets ≥24×24 CSS px (2.5.8). Typed confirms show the exact phrase, never guessed.
- i18n: ES-EC/EN strings wrap at `spacing.4`; long doc names truncate with full value on focus
  (`title` + `aria-label`); locale dates (`2026-11-28`). EN 301 549 clause 9.1 aligned; 11.3.2
  preserved (no audio-only content).

## 14. Telemetry + acceptance criteria

Telemetry (to `/alerting` + audit): `doc.source.created`, `doc.parse.queued`, `doc.parse.completed`,
`doc.parse.failed`, `doc.classified`, `doc.field.proposed`, `doc.gold.approved`,
`doc.field.corrected`, `doc.schema.proposed`, `doc.schema.published`, `doc.schema.rejected`,
`doc.pii_policy.changed`, `doc.pii_policy.denied`, `doc.route`, `doc.feed.unavailable`. Every event
carries tenant, actor (user/agent principal), lane (human/agent) and `audit_id` for agent events. No
model names in telemetry labels (VOY-UIUX-D-02).

| AC | Statement |
|---|---|
| AC-25-001 | Sources render per-source kind (upload · S3 · connector), volume, sync state and `Parse`/`Ver` actions — or `unavailable` with last-success timestamp on feed failure (N-02). |
| AC-25-002 | Extraction schemas render fields, types and validators; publishing is `human-only` with typed confirm, and agent input arrives as a `pending-approval` proposal. |
| AC-25-003 | Parse jobs render queue position, progress, per-doc status (`PARSE OK`/`REVISIÓN`/`FALLÓ`) and confidence; the agent may run parse/classify only via granted tools. |
| AC-25-004 | The review queue renders each extracted field with its proposed value, confidence badge (`ALTO`/`BAJO` as text) and provenance (`propuesto por agente`), with `Verificar`/`Corregir` actions. |
| AC-25-005 | Gold-label approval is `human-only`: the verify affordance is hidden for the agent on its own extraction and the service refuses the call `fail-closed` with a denial receipt (REJECT-SELF). |
| AC-25-006 | PII detection/redaction toggles are enforced on parse output and PII policy change is `human-only`; redaction indicators render counts only — never values (N-11). |
| AC-25-007 | `Enrutar salida` routes verified output to a dataset, an ontology element or an export, and each leg writes a receipt + lineage edge (undo = unroute). |
| AC-25-008 | The agent lane can parse, classify, propose field values and propose schemas, and can do nothing else: no gold-verify, no schema publish, no PII policy change — each refused `fail-closed`. |
| AC-25-009 | REJECT-SELF is enforced twice: `Verificar`/`Aplicar` affordances (incl. keyboard shortcuts) are hidden for the requester (AC-AG-003) and the service refuses `fail-closed`. |
| AC-25-010 | Every mutating action (parse, classify, propose, verify, correct, schema publish/reject, PII policy change, route) writes exactly one receipt with actor, lane, before/after and undo handle; undo is a new receipt. |
| AC-25-011 | Confidence and status render honestly: `0.62` → `REVISIÓN`, failed → `FALLÓ` with reason, missing → `unknown`/`—`, unverified feeds → `unavailable` — never fabricated numbers (AC-23 parity, N-02). |
| AC-25-012 | JWT↔`X-Tenant-ID` mismatch renders the hard 403 card; policy-store outage renders the degraded fail-closed banner disabling publish, gold labels and PII changes; every unverified claim carries `spec-only · gap` / `[inferred]` / `[unverified]`; no surface carries a model-branding string (VOY-UIUX-D-02). |
| AC-25-013 | The review canvas renders document and extracted fields side-by-side and every field row opens its per-field citation (page/region of the source doc); a missing citation renders `unknown`, never an invented location. |
| AC-25-014 | `Generar esquema` produces a schema **proposal** (fields, types, validators) prefilled from samples; it never publishes itself — publish remains a typed-confirm `human-only` decision (VOY-25-002, `data_release`-class item in 14). |
| AC-25-015 | `Modo precisión` runs are labeled on every affected row and the strict pass never relaxes the honest confidence vocabulary — no fabricated `ALTO`, no `unknown` rendered as `0`. |
| AC-25-016 | Correction + review tables show per-field correction history and review decisions with actor, timestamp and receipt link; deleting or hiding a correction row is impossible (forward-only). |
