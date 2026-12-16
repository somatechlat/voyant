# RFP-S25 — Document Intelligence (sources · parse · extraction · review · PII · routing)

**Chapter ID:** RFP-S25 · **Bound spec (normative annex):** `docs/design/screens/25-document-intelligence.md`
**Bound mockup:** `docs/design/mockups/25-document-intelligence.html`
**Pillar:** Pillar 7 — Verticals A (RFP-SCOPE §1: "Documents (25): IDP side-by-side + per-field
citations + Generate Schema + Precision mode + human correction/review tables (Databricks/Snowflake
match); gold-label + PII policy human-only (VOY-25-004/005/006)").
**PKG/M milestone:** PKG-V2 (Docs + Retrieval vertical — 25 · 27) · **M6** per RFP-00 §5.
**Status:** `draft · pending user approval gate` — NO CODE before user approval (RFP-00 §1 law 8).
**Compliance:** ISO/IEC/IEEE 29148:2018 (shall-style, verifiable, traceable) · RFP-00 §2 conventions.

---

## §1 Scope binding (single-owner per adjudication)

This chapter owns, per `docs/design/research/2026-12-16-overlap-adjudication.md`:

- **O-40 — document parse/extraction/gold labels (single parser owner).** There is ONE document
  parser/extraction pipeline and ONE gold-label surface, specified HERE; 29/30 cite it (doc id +
  receipt) only — never a third parser or a third PII treatment (adjudication: "3 parsers, 3 PII
  treatments" resolved to 25 as owner).
- **Gold-label approval is `human-only` (VOY-25-005).** An agent that verifies its own extraction
  is refused `fail-closed` (REJECT-SELF) and the affordance is hidden too — the extraction worker
  can never certify its own work.
- **PII policy change is `human-only` (VOY-25-006).** Detection/redaction toggles are enforced on
  parse output; values are NEVER rendered anywhere (N-11) — redaction indicators render counts
  only. The parser executes policy; humans author it.
- **Schema publish is `human-only` (VOY-25-002/014):** `Generar esquema` drafts; a human publishes
  (typed confirm, `data_release`-class item in 14) — never auto-published.

What this screen does NOT own (deep links, §6): vector/RAG retrieval quality = **27** · ontology
promotion of routed elements = **04** · export contract semantics = **21** (O-31) · incident
lifecycle for parse failures = **22** (O-27) · receipt ledger = **15** (O-13) · approvals queue =
**14** · policy authoring / N-02 = **09** · SecOps/CDP document citations = **29/30** (they cite
doc id + receipt).

## §2 Functional requirements

| RFP ID | Obligation (shall) | VOY-* | AC-* | Mockup element | Competitive evidence |
|---|---|---|---|---|---|
| RFP-S25-001 | Document sources (upload · S3 · connector) shall render per-source kind, volume, sync state and a `Parse` entry — or `unavailable` with last-success timestamp on feed failure | VOY-25-001 | AC-25-001 | `25 · Fuentes de documentos · facturas-noviembre.zip · s3://acme-docs/contratos` | benchmark §2.1a **Document Intelligence** row — "parse, extract and classify enterprise documents at scale with built-in governance" — status **MISSING** (RDP) — CLONE target |
| RFP-S25-002 | Extraction schemas shall render fields, types and validators; **publishing a schema is `human-only`** with typed confirm (agent input arrives as a `pending-approval` proposal) | VOY-25-002 | AC-25-002 | `25 · Inspector · esquema factura_ec v3 · publicado por humano` | `08-PALANTIR-BENCHMARK.md` §8 **#4** typed transforms + expectations that fail builds — CLONE |
| RFP-S25-003 | Parse jobs shall render queue position, progress, per-doc status (`PARSE OK`/`REVISIÓN`/`FALLÓ`) and per-doc confidence; the agent may run parse/classify within grants | VOY-25-003 | AC-25-003 | `25 · Parse jobs · cola y progreso · 42 en cola` | benchmark §2.1a Document Intelligence row (MISSING) — CLONE target; per-doc truth never bypasses the review gate |
| RFP-S25-004 | The human review queue shall render extracted fields with confidence badges (`ALTO`/`BAJO` as text) and provenance (`propuesto por agente`); the agent proposes values and the human verifies (`Verificar`) or corrects (`Corregir`) | VOY-25-004 | AC-25-004 | `25 · Cola de revisión humana · [Verificar] [Corregir]` | `08-PALANTIR-BENCHMARK.md` §8 **#12** typed agent tool picker + confirm-before-write + citations — CLONE+AGENTIC |
| RFP-S25-005 | **Gold-label approval is `human-only`**; an agent that verifies its own extraction is refused `fail-closed` (REJECT-SELF) — the affordance is hidden too | VOY-25-005 | AC-25-005 | `25 · RECEIPT band · verificar la gold label es solo humano · REJECT-SELF` | register §1.5 "Document gold-label + PII policy gates" — EXCEED (`CR5`: both IDP vendors weak on exactly this layer) |
| RFP-S25-006 | PII detection/redaction toggles shall be enforced on parse output; **PII policy change is `human-only`**; redaction indicators render counts only — values never rendered anywhere | VOY-25-006 | AC-25-006 | `25 · PII · detección y redacción · 316 campos redactados` | benchmark §2.1 "Unity Catalog grants/tags/classification" (`partial`) + §2.1a AI-governance class — CLONE (restricted); N-11 |
| RFP-S25-007 | Output routing shall target a dataset, an ontology element or an export; each leg writes a receipt + lineage edge (undo = unroute) | VOY-25-007 | AC-25-007 | `25 · Rutas de salida · dataset facturas_ec · elemento Factura (04) · export` | `08-PALANTIR-BENCHMARK.md` §8 **#10** governed write-back with validation + **#3** action spine (undo + action log) — CLONE+AGENTIC |
| RFP-S25-008 | The agent lane may parse, classify, propose field values and propose schemas — and nothing else: no gold-verify, no schema publish, no PII policy change — each refused `fail-closed` | VOY-25-008 | AC-25-008 | `25 · agent lane ceiling · Proposal · agent-drafted` | register §0 dual-drive law; `CR5`/`CR6` |
| RFP-S25-009 | REJECT-SELF shall be enforced twice: `Verificar`/`Aplicar` affordances (incl. keyboard shortcuts) hidden for the requester (AC-AG-003) and service DENY `fail-closed` with denial receipt | VOY-25-009 | AC-25-009 | `25 · [Verificar] hidden for agent on own extraction` | register §4 exceed matrix "Self-approval ban for agents" — EXCEED |
| RFP-S25-010 | Every mutating action (parse, classify, propose, verify, correct, schema publish/reject, PII policy change, route) shall write exactly one receipt (actor, lane, before/after, undo handle); undo is a new receipt (forward-only) | VOY-25-010 | AC-25-010 | `25 · RECEIPT bands` + `Inbox · Updates & receipts` | register §4 exceed matrix "Receipts + undo ledger" — EXCEED (CR2/CR3/CR7: no receipt ledger anywhere) |
| RFP-S25-011 | Confidence and status shall render honestly: `0.62` → `REVISIÓN`, failed → `FALLÓ` with reason, missing → `unknown`/`—`, unverified feeds → `unavailable` — never fabricated numbers | VOY-25-011 | AC-25-011 | `25 · Parse jobs · 0.62 REVISIÓN · FALLÓ —` | `08-PALANTIR-BENCHMARK.md` §9 "report-ingestion wizard" `[unverified]` (no blind cloning); N-02 semantics |
| RFP-S25-012 | The screen shall enforce tenant binding (JWT↔`X-Tenant-ID` mismatch → hard 403 card), label every unverified claim (`spec-only · gap` / `[inferred]` / `[unverified]`) and carry no model-branding string (VOY-UIUX-D-02) | VOY-25-012 | AC-25-012 | `25 · 403 card · fail-closed banner` | honesty-markers law (RFP-00 §1 law 7); RFP-NF-008 |
| RFP-S25-013 | The review surface shall render document ↔ extracted fields **side-by-side**, and every field shall carry a **per-field citation** (page/region of the source doc) openable from the row; a missing citation renders `unknown`, never an invented location | VOY-25-013 | AC-25-013 | `25 · Inspector · documento side-by-side · per-field citation` | register §4.2 IDP match row (Databricks + Snowflake): "IDP side-by-side + per-field citations + Generate Schema + review tables" |
| RFP-S25-014 | `Generar esquema` (Generate Schema) shall draft an extraction schema from sampled documents; the draft is agent-proposable and the publish stays `human-only` (VOY-25-002) — never auto-published | VOY-25-014 | AC-25-014 | `25 · [Generar esquema] · esquema factura_ec v4 · propuesta` | register §4.2 IDP match row (Databricks + Snowflake); register §1.5 EXCEED (gate the match) |
| RFP-S25-015 | `Modo precisión` (Precision mode) shall run a stricter extraction pass prioritizing precision over recall; the mode is labeled on every affected row and confidence stays honest (`BAJO`/`unknown`, never fabricated `ALTO`) | VOY-25-015 | AC-25-015 | `25 · Modo precisión label · affected rows` | register §4.2 IDP match row; honest confidence vocabulary (N-02-class) |
| RFP-S25-016 | Human correction + review tables (per-field correction history and review decisions) shall render in the review surface, every row linked to its receipt; deleting or hiding a correction row is impossible (forward-only) | VOY-25-016 | AC-25-016 | `25 · review tables · correction history` | register §4.2 IDP match row ("review tables"); `08` #3 action spine — EXCEED on immutability |

## §3 HITL gates (gold labels + PII policy — solo humano)

| Gate | Human-only verb | REJECT-SELF site (hidden affordance + service DENY + denial receipt) | Queue type (14) | Binding |
|---|---|---|---|---|
| Gold-label approval | `Verificar` on an extracted field | hidden for the agent on its own extraction + service refuses `fail-closed` (AC-AG-003) | `data_release`-class (§5 enum, `spec-only · gap` + interim `tipo pendiente` chip) | VOY-25-005/009 · AC-25-005/009 |
| PII policy change | redaction/detection policy edit (toggles) | agent never authors the policy it executes; attempt → DENY | `policy_change`-class | VOY-25-006 · AC-25-006 · N-11 |
| Schema publish | `Aplicar`/publish on a `Generar esquema` draft (typed confirm) | draft stays `pending-approval`; agent publish attempt → DENY | `data_release`-class | VOY-25-002/014 · AC-25-002/014 |
| Field correction acceptance | `Corregir` → human correction recorded | agent corrections are proposals; acceptance is human | `data_release`-class | VOY-25-004/016 · AC-25-004/016 |
| Output routing release | `Enrutar salida` to dataset/ontology/export | agent routes only after human verification; unverified route attempt → DENY | `data_release`-class | VOY-25-007 · AC-25-007 |

Cross-cutting: **G-15** — undo authority is human per 15's matrix (AC-15-007); unroute = new inverse
receipt. **T-05** — the API-side requester≠approver compare is a REQUIRED implementation item; no
surface may claim "enforced API-side" as current fact.

## §4 Dual-drive + honesty obligations

**Both lanes (VOY-UIUX-D-01):** the agent lane parses, classifies, proposes field values with
confidence + provenance and drafts schemas (including `Generar esquema`); the human lane verifies
gold labels, corrects fields, publishes schemas and authors PII policy. One receipt shape both
lanes in ledger 15. REJECT-SELF enforced twice on every gate above. Unpermitted tools invisible
(fail-closed); DENY is terminal per call. **VOY-UIUX-D-02:** zero model-brand strings — extraction
quality is governed without a brand dependency.

**Gap markers that MUST render on this screen:**

- `spec-only · gap` on the document pipeline plane end-to-end (new plane; RFP-SCOPE §3 gaps
  register: 25 plane = `spec-only · gap`) — no affordance implies a live parser backend.
- `[unverified]` on the Palantir report-ingestion-wizard figures carried from `08` §9 — explicitly
  "no blind cloning" (VOY-25-011 evidence note).
- Confidence honesty: `0.62` renders `REVISIÓN`/`BAJO`, failed parses render `FALLÓ` with reason,
  missing values render `unknown`/`—`, unverified feeds render `unavailable` — never fabricated.
- **Never-render-PII (N-11) holds in every state:** redaction indicators render counts only
  (`2 campos redactados · cédula · teléfono`), never values — including in receipts, exports and
  citations.
- Per-field citations render `unknown` when the source location is not resolvable — never an
  invented page/region.
- Mock KPI exemplars (`1,284 docs procesados`, `0.91 confianza media`) never render as live metrics
  without a verified feed.

## §5 Screen-specific non-functional rows

| RFP ID | Non-functional row | VOY-* / anchor | Evidence / binding |
|---|---|---|---|
| RFP-S25-N01 | Fail-closed ceiling: gold-verify, schema publish and PII policy changes are denied to the agent lane at the service with zero result leakage; policy-store outage disables publish/gold/PII controls | VOY-25-005/006/008 · AC-25-012 | RFP-00 §1 law 5; register §1.5 EXCEED |
| RFP-S25-N02 | N-11 never-render-PII: PII values never appear on any surface (UI, receipts, exports, citations, traces) in any state; redaction renders counts only | VOY-25-006 · AC-25-006 | N-11 (09 policy layer); RFP-SCOPE §1 Pillar 7 |
| RFP-S25-N03 | Tenant binding on every route (`X-Tenant-ID` ↔ JWT; mismatch → 403 `tenant-binding` card; cross-tenant doc ids → 404/403, never a leak) | VOY-25-012 | RFP-NF-008; annex §8 |
| RFP-S25-N04 | Every console action here shall have a CLI verb and an agent (MCP) verb — parse, propose, route included (human-only verbs stay human in every lane) | VOY-25-008 | RFP-NF-009 parity law (Pillar 9) |
| RFP-S25-N05 | Exactly one receipt per mutating action with undo handle; undo = new receipt; correction rows are immutable (never deletable/hideable) | VOY-25-010/016 | receipts law (RFP-00 §1 law 6); `08` #3 |
| RFP-S25-N06 | Permission-filtered document views never leak unauthorized documents or their extracted fields; the review canvas respects per-role field visibility | VOY-25-012 | RFP-NF-008 permission-filtered views |
| RFP-S25-N07 | WCAG 2.2 AA: confidence/status badges = icon + label + text; side-by-side canvas is navigable by keyboard; citations openable without pointer precision | VOY-25-013 · AC-25-013 | RFP-NF-006 · annex §13 |

## §6 Out of scope / owned elsewhere (deep links, never a second state machine)

| Capability | Owner | This chapter shows |
|---|---|---|
| Vector/RAG retrieval quality (27) | **27** | retrieval evals are 27's; this screen produces the parsed corpus |
| Ontology promotion of routed elements | **04** | routed ontology elements deep-link 04's Promotion Review |
| Export semantic modes (O-31) | **21** | export legs consume 21's export contract + receipt shape |
| Parse-failure incidents (O-27) | **22** | `FALLÓ` docs deep-link the incident object 22 creates |
| SecOps/CDP document citations (O-40 cites) | **29/30** | they cite doc id + receipt only — never a second parser |
| Receipts ledger + undo (O-13/O-15) | **15** | receipts referenced, never re-rendered |
| Approvals queue + decisions (O-11) | **14** | `data_release`-class items (schema publish, gold labels) created here; 14 decides |
| Policy authoring + N-02 (O-16/O-45) | **09** | PII policy verdicts consumed (AEGIS `live`); N-02 cited never restated |

## §7 Traceability completeness

Programmatic count of the annex `docs/design/screens/25-document-intelligence.md`: **16
requirement-register VOY-\* IDs** (VOY-25-001…016) and **16 AC IDs** (AC-25-001…016). The annex also
cites the shared platform IDs VOY-UIUX-D-01 / VOY-UIUX-D-02 and VOY-DESIGN-10 (bound in §4 here and
in RFP-00 §1).

**All 16 covered** by §2 rows RFP-S25-001…016 (…; zero uncovered). Every row binds a VOY-* and its
AC-*; obligations without a VOY-* anchor are reported as flags in the REPORT, never silently added
as rows.
