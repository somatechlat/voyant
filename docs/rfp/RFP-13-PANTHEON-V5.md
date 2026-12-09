# VOYANT-RFP-13 — PANTHEON, Application Spectrum

**Document ID:** VOYANT-RFP-13-PANTHEON-V5
**Status:** Active
**Version:** 5.0.0
**Date:** 2026-12-08
**Series:** Voyant v5 Module RFPs (RFP-13 … RFP-18)
**Compliance:** ISO/IEC/IEEE 29148:2018 (requirements engineering) · ISO/IEC 25010:2023 (quality model) · ISO/IEC 29119-x (test processes)
**Benchmark target:** Palantir Foundry Workshop / Slate / Object Views / OSDK
**Program plan:** `docs/plans/2026-12-08-VOYANT-V5-OPEN-PALANTIR-MASTER-PLAN.md` (M4 — App spectrum)

> **Truth discipline:** every "Voyant today" cell cites a real file path verified in the repo on 2026-12-08. Items removed in the M0 dead-code purge (dashboard fake widgets, Java SDK, `examples/`, CAPTCHA, CDC facade, pipeline execution facade) are **not** claimed and must not be reintroduced by this spec.

---

## 1. Module Charter

### 1.1 Mission

PANTHEON is the Voyant **application spectrum**: the single continuum through which humans and agents build applications over the ontology kernel — from zero-code object-aware views, through a low-code composition builder, to pro-code SDKs generated from the platform's OpenAPI contract. PANTHEON's defining requirement is that **every application, at every builder speed, writes back through the governed action path** (NOMOS RFP-02): an app is not a report, it is a decision surface that closes the operational loop (principle P6).

### 1.2 Codename rationale

In the Voyant sight/oracle naming strategy (Voyant = "seer"), PANTHEON — *pan*, all + *theos*, gods — is the assembly where every form of application-building deity convenes: the no-code artisan, the low-code builder, the pro-code engineer. It names the *spectrum* itself: one pantheon, three builder speeds, one ontology (principle P7).

### 1.3 Boundaries

| In scope (this RFP) | Out (delegated) |
|---|---|
| No-code object-aware app builder (widgets, variables, events) | Governed action semantics, submission criteria, undo → **NOMOS RFP-02** |
| Low-code customization surface (layout, styling, bindings, custom expressions) | Data branching / time-travel → **MNEMOSYNE RFP-06** |
| Pro-code SDK generation pipeline (OpenAPI → TS/Python/Go) and handwritten-client parity | Permission enforcement and markings → **AEGIS RFP-08** |
| Auto-generated object views (full + panel) with render hints | Ontology type system, render-hint schema ownership → **AUGUR RFP-01** |
| Workflow tools UI (event automations, workflow lineage, solution design) | Workflow runtime (Temporal) orchestration semantics → **CHRONOS RFP-03** |
| Documentation/knowledge surfaces feeding in-platform AI assist | Agent runtime & assist → **PYTHIA RFP-09**; evals → **CRUCIBLE RFP-10** |

---

### 1.4 Success metrics (module-level)

| Metric | Target | Gate |
|---|---|---|
| Demo app with governed write-back built by a non-engineer | < 2 hours | Master-plan M4 exit |
| SDK round-trip (read + governed action) in TS/Python/Go | All 3 green in CI | M4b |
| Widget catalog quality | 10 widgets, each with e2e coverage | M4a |
| Builder interaction latency | ≤ 100 ms p95 | NFR-001 |
| Cross-surface consistency | 0 type-ID translation bugs in integration suite | FR-014 |

---

## 2. Palantir Benchmark — Function-by-Function

| # | Palantir implementation | Voyant today (file:line evidence) | Gap |
|---|---|---|---|
| 61 | Workshop: no-code object-aware app builder — widget tree, variables, event bindings, **embedded governed actions (write-back)** | WYSIWYG dashboard builder with drag/drop placement + persisted layout (`dashboard/src/views/view-dashboards.ts:216-245`, `saveWidgetLayout()` at :245); server-side `Dashboard`/`Widget` models with `WidgetType` enum (`apps/dashboard_builder/models.py:14,90-165`). Not object-aware; no variables/events; no embedded action forms | Partial |
| 62 | Slate/Sage-class low-code builder: full customization of any generated app (styling, logic, layout) | None. Builder emits fixed widget set onto a grid; no binding layer, no expression language, no "open generated app for edit" flow | Missing |
| 63 | OSDK: pro-code SDKs generated from OpenAPI (TypeScript, Python, Java) | Handwritten clients — Python 129 public methods (`sdk/python/voyant/*.py`), TS (`sdk/typescript/src`), Go 58 exported methods (`sdk/go/*.go`). Contract source: `docs/api/openapi.json` (170 paths, CI-enforced freshness at `.github/workflows/ci.yml:67-91`). No generation pipeline. **Java intentionally dead (removed M0) and stays dead** | Partial |
| 64 | Auto-generated object views (full + panel) with render hints; embeddable in Workshop and Slate | Manual detail panel component (`dashboard/src/components/voyant-detail-panel.ts`), graph/table/pivot components (`voyant-graph-view.ts`, `voyant-data-table.ts`, `voyant-pivot-table.ts`), ontology admin view (`dashboard/src/views/view-ontology.ts`). No render-hint-driven auto-generation, no object-type→view mapping, no embed protocol | Partial |
| 65 | Workflow tools: event automations UI, workflow lineage view, solution-design tooling | Real workflow runtime surface: Temporal client (`apps/core/lib/temporal_client.py`), workflow packages (`apps/workflows/`, `apps/streaming/workflow.py`), pipeline views (`dashboard/src/views/view-pipelines.ts`). No event-automation authoring UI, no workflow lineage view | Partial |
| 66 | Documentation/knowledge surfaces that feed AIP in-platform assist | Large static doc corpus (`docs/`, ~2,358-test-verified README claims per CI doc-truth gate) and MCP tool surface (`apps/mcp`). No indexed in-platform knowledge surface wired to assist | Partial |

**Tally: Have 0 · Partial 5 · Missing 1.**

### 2.1 Verified evidence inventory (2026-12-08)

- **Dashboard:** 27 view modules in `dashboard/src/views/` (`view-*.ts`, incl. `view-dashboards.ts` builder, `view-ontology.ts`, `view-pipelines.ts`, `view-approvals.ts`); shared element library in `dashboard/src/components/` — 9 shared elements verified (`saas-sidebar`, `voyant-browser-canvas`, `voyant-chart`, `voyant-data-table`, `voyant-detail-panel`, `voyant-graph-view`, `voyant-metric-card`, `voyant-monaco-editor`, `voyant-pivot-table`; the 2026-12-08 audit reports 20 components overall — the remainder are view-scoped elements, per audit). Playwright e2e in `dashboard/e2e/` (`smoke`, `interactions`, `wcag`, `wysiwyg` specs).
- **Builder backend:** `apps/dashboard_builder/models.py` — `Dashboard` (:14) with `Status` enum, `Widget` (:90) with `WidgetType` enum (:98); API in `apps/dashboard_builder/api.py`.
- **CLI:** `cli/` Click application — 9 command groups wired in `cli/main.py:53-62` (`auth`, `jobs`, `ontology`, `sql`, `scrape`, `pipelines`, `dashboards`, `status`, `config`), 26 registered commands across `cli/*.py`.
- **SDKs (handwritten):** `sdk/python/voyant/` (129 public methods), `sdk/typescript/src`, `sdk/go/` (58 exported client/service methods across `voyant.go`, `ontology.go`, `ml.go`, `scraper.go`).
- **Contract:** `docs/api/openapi.json` — 170 paths; freshness enforced in CI (`.github/workflows/ci.yml:85-91` regenerate + diff).

---

## 3. Functional Requirements

Priority key: **P0** = ship-blocking for M4 exit; **P1** = required for GA; **P2** = post-GA.

| ID | Requirement | Acceptance Criteria (testable) | Pri |
|---|---|---|---|
| RFP-13-FR-001 | No-code builder composes object-aware widgets bound to ontology object types | Given a widget bound to an object type, when the builder canvas renders, then live object instances load via the ontology read API and display per the widget config; Playwright test in `dashboard/e2e/` proves binding round-trip | P0 |
| RFP-13-FR-002 | Builder supports variables and event bindings (click/change/timer) | A variable declared in the app scope can be set by an event handler and read by ≥2 widgets; interaction test proves state propagation without page reload | P0 |
| RFP-13-FR-003 | Governed write-back actions are embeddable as widgets/forms in apps | An action type from NOMOS RFP-02 renders as a form with its submission criteria; submitting a valid payload invokes the action API **under the caller's permissions** and the app reflects the write; an invalid payload is rejected with criteria-level errors and nothing is written | P0 |
| RFP-13-FR-004 | Apps persist as versioned definitions (declarative JSON) importable/exportable | An app authored in the builder exports to a checksummed bundle and re-imports byte-equivalently (definition hash equal) in a fresh tenant | P0 |
| RFP-13-FR-005 | Low-code customization: every auto-generated app can be opened and modified (layout, style, bindings) without code | "Open for edit" on a generated view produces an editable definition; saving yields the same definition format as FR-004; no fork of the metadata model | P1 |
| RFP-13-FR-006 | SDK generation pipeline: OpenAPI → TypeScript, Python, Go clients in CI | One command regenerates all three SDKs from `docs/api/openapi.json`; regenerated SDKs compile and pass the shared contract test-suite; drift vs. committed SDKs fails CI | P0 |
| RFP-13-FR-007 | Generated SDKs expose governed actions as typed methods returning action receipts | SDK action-call round-trips against a running instance; receipt carries action ID + lineage reference; ≥95% of the 170 documented paths covered per language | P0 |
| RFP-13-FR-008 | Auto-generated object views: full view + panel view per object type, driven by render hints | For each object type with render hints, one command renders full + panel views; removing hints falls back to a generic table; snapshots prove hint-driven layout in ≥3 hint families (table, map/timeline placeholder, form) | P0 |
| RFP-13-FR-009 | Object views embed in builder apps via a documented embed protocol | A panel view embedded in a Workshop-style app receives object context (ID + type) and renders; embed token enforces caller permissions (denied context renders a denial state, not data) | P1 |
| RFP-13-FR-010 | Event automations UI: users define when-event-then-action rules without code | A rule authored in UI fires when its event occurs (test with a synthetic object event) and invokes its governed action; rule state machine is inspectable (last N firings with outcomes) | P1 |
| RFP-13-FR-011 | Workflow lineage view shows run DAGs with per-node status and data diffs pointer | Given a recorded workflow run, the view renders nodes, edges, status, and links each node to its lineage entries (computed lineage, FATES RFP-07 / master-plan P4); matches runtime state for a seeded run | P1 |
| RFP-13-FR-012 | Knowledge surface: docs corpus is indexed and queryable by in-platform assist | An assist query over installed docs returns cited snippets with source paths; index rebuilds deterministically from `docs/` (hash-verified) | P1 |
| RFP-13-FR-013 | Solution-design scaffold: template packs generate a starter app + ontology bindings | Selecting a vertical template emits a runnable app definition bound to sample object types; generated scaffold passes FR-004 round-trip | P2 |
| RFP-13-FR-014 | All three builder speeds share one metadata model | A widget binding, an SDK call, and an object view reference the same object/action type IDs; cross-references resolve without translation tables (proven by an integration test using all three surfaces on one type) | P0 |

### 3.1 Principle traceability (master plan §2)

| Requirement group | Principles served |
|---|---|
| FR-001…005 (builder spectrum) | P7 (one model, three builder speeds), P1 (ontology is the kernel) |
| FR-003 (embedded governed actions) | P6 (close the operational loop), P2 (semantics + kinetics) |
| FR-006, 007 (SDK generation) | P7, P4 (receipts emit lineage) |
| FR-008, 009 (object views + render hints) | P7, P5 (permissions travel with the embed context) |
| FR-010 (event automations) | P6, P2 |
| FR-011 (workflow lineage view) | P4 (lineage computed, not scraped) |
| FR-012, 013 (knowledge surfaces, templates) | P8 (AI grounded), P10 (tradecraft encoded) |
| FR-014 (one metadata model) | P7 anti-split rule: no parallel "lite" model |

---

## 4. Non-Functional Requirements (ISO/IEC 25010)

| ID | Quality characteristic (25010) | Target | Measurement |
|---|---|---|---|
| RFP-13-NFR-001 | Performance efficiency — time behavior | Builder canvas interaction ≤ 100 ms p95; object-view render of 1,000 objects ≤ 2 s p95 | Playwright trace + API latency histogram (`apps/core/lib/metrics.py`) |
| RFP-13-NFR-002 | Reliability — availability | Builder save path: no data loss on concurrent edits; last-write-wins with conflict notice; definition durability ≥ 99.99% | Concurrency test (two writers) + backup/restore drill |
| RFP-13-NFR-003 | Security | Embedded actions execute under caller permissions only; embed tokens are audience-scoped and expiring; no privilege escalation via app definitions | Permission fuzz tests (negative cases per action) per AEGIS RFP-08 harness |
| RFP-13-NFR-004 | Maintainability — modularity | SDK generation is deterministic: same OpenAPI input → byte-identical SDK output | CI regeneration diff gate (already patterned at `.github/workflows/ci.yml:85-91`) |
| RFP-13-NFR-005 | Functional suitability — interoperability | Generated SDKs pass a shared cross-language contract suite (same fixtures → same request/response shapes) | Contract suite executed per language in CI |
| RFP-13-NFR-006 | Usability | A competent analyst composes a write-back app in < 30 minutes unaided | Timed usability test (5 participants) at M4 exit |
| RFP-13-NFR-007 | Portability — adaptability | App definitions are plain JSON + OWL-referenced type IDs; import/export requires no Voyant services beyond the API | Export bundle inspection test |
| RFP-13-NFR-008 | Compatibility | Lit 3 + Vite dashboard stack preserved (26 views / 9 shared components); builder components reuse `dashboard/src/components/*` primitives | Component reuse audit in code review |

---

## 5. Technology Selection

| Concern | Selection | License / Foundation | Rationale |
|---|---|---|---|
| Builder UI runtime | Lit 3 + Vite (existing stack) | BSD-3 (OpenJS-adjacent) | Already the dashboard's runtime (26 views); no ASF component provides a comparable typed web-component toolchain. **Exception E13-1** |
| Chart/graph widgets | Reuse `voyant-chart.ts` / `voyant-graph-view.ts`; evaluate **Apache ECharts** for new widget types | ECharts: Apache-2.0, ASF TLP | ASF-first for new visualization capability |
| SDK generation | **openapi-generator** orchestrated by a thin in-repo pipeline | Apache-2.0 (project under OpenAPITools; not ASF) | No ASF tool generates high-quality TS+Python+Go clients from OpenAPI 3 (Apache CXF is Java-centric server-side). **Exception E13-2** |
| Definition format | JSON Schema + OpenAPI 3.1 (docs/api/openapi.json as contract source) | OpenJS / OpenAPI Initiative | Standards-based, CI-verifiable |
| Workflow runtime | Temporal (existing `apps/core/lib/temporal_client.py`) | MIT (CNCF-adjacent) | Pre-existing; Apache Airflow is batch-orchestration, not durable interactive workflows. **Exception E13-3** |
| Knowledge index | SQLite FTS / Postgres full-text first; vector option via existing Milvus | ASF-compatible (Postgres EPL/PostgreSQL) | Ships inside the existing 28-service footprint; no new dependency |

### Exceptions & why no ASF option qualifies

- **E13-1 (Lit 3 + Vite):** no ASF project delivers a typed web-component reactive framework with a modern build toolchain; rewriting the existing 27-view dashboard would burn weeks for zero capability gain. Re-evaluate at M6 if an ASF-adjacent standard emerges.
- **E13-2 (openapi-generator):** the ASF has no OpenAPI 3 multi-language client generator at production quality; the alternative — writing our own code emitter — is strictly slower and lower quality than adopting the Apache-2.0-licensed generator behind an in-repo wrapper that we control. The wrapper keeps the *pipeline* (our IP) independent of the tool.
- **E13-3 (Temporal):** already in production use in the repo; Apache Airflow/DolphinScheduler model batch DAG scheduling, not durable execution with timers/sagas required by governed actions and approvals.

---

## 6. Deliverables & Milestones

| Milestone | Deliverable | EW | Dependencies |
|---|---|---|---|
| M4a | Builder core: object-aware widgets, variables, events, versioned app definitions (FR-001…004) | 16 | AUGUR RFP-01 (type registry), NOMOS RFP-02 (action forms API) |
| M4b | SDK generation pipeline + regenerated TS/Python/Go + contract suite (FR-006, 007) | 12 | OpenAPI freshness gate (exists), AEGIS RFP-08 (auth model) |
| M4c | Object views engine: render hints, full+panel generation, embed protocol (FR-008, 009) | 10 | AUGUR RFP-01 (render-hint schema) |
| M4d | Write-back embedding hardening: permission inheritance, receipts, conflict UX (FR-003, 014) | 6 | NOMOS RFP-02 (action executor + undo), AEGIS RFP-08 |
| M5 | Workflow tools UI + knowledge surface (FR-010…012) | 8 | CHRONOS RFP-03 (run catalog), PYTHIA RFP-09 (assist retrieval) |
| M6 | Solution-design templates & vertical scaffold (FR-013) | 3 | AGORA RFP-17 (pack format) |

**Total: ≈ 55 engineer-weeks**, inside the master-plan M4 app-spectrum budget (62 ew incl. write-back integration shared with NOMOS RFP-02) + 11 ew in M5/M6.

**Dependency graph (text form):** AUGUR RFP-01 (type registry + render-hint schema) → M4a/M4c; NOMOS RFP-02 (action forms API) → M4a and gates M4d; AEGIS RFP-08 (embed tokens, permission probes) → M4b/M4d; M4b is independent of the builder track and can start at M4 kickoff; M5 items consume CHRONOS RFP-03 (run catalog) and PYTHIA RFP-09 (assist retrieval); M6 consumes AGORA RFP-17 pack format. **Critical path:** AUGUR render-hint schema → M4c → PANTHEON demo-app build (master-plan M4 exit gate: demo app with write-back built < 2 h).

---

## 7. Acceptance Test Plan (ISO/IEC 29119-flavored)

| Element | Definition |
|---|---|
| Levels | Unit (component state machines), integration (API round-trips), system (Playwright e2e in `dashboard/e2e/`, incl. `wysiwyg.spec.ts`), acceptance (timed write-back app build, FR-003/006 demo) |
| Techniques | Requirements-based (one test-minimum per FR), boundary values (permission fuzz: owner/inherited/denied), state-transition (builder edit conflicts), data-flow (definition export→import round-trip) |
| Traceability | Each FR row maps to ≥1 named test ID in the test catalog; CI doc-truth gate extends to RFP traceability table |
| Entry criteria | M0 test suite green (2,358 baseline), NOMOS RFP-02 action API available in a branch sandbox |
| Exit criteria | All P0 FRs pass; P1 FRs pass or carry a dated waiver; contract suite green in 3 languages; no permission-fuzz escape (0 unlogged denials) |
| Regression | Builder definition snapshots + SDK regeneration diff gate run on every PR |

**Test ID conventions (examples):** `T13-001-01` widget-binding round-trip (FR-001); `T13-003-04` permission-fuzz deny case on embedded action (FR-003, NFR-003); `T13-004-02` definition export→import hash equality (FR-004); `T13-006-01` SDK regeneration byte-diff gate (FR-006, NFR-004); `T13-008-03` render-hint fallback to generic table (FR-008); `T13-014-01` cross-surface type-ID resolution (FR-014). Full catalog lives with the test suite and is exported into release evidence (PHAROS RFP-14 FR-010).

---

## 8. Out of Scope (Explicit)

- **Java SDK** — removed in M0; stays removed. Palantir #63 includes Java; Voyant ships TS/Python/Go only. A community-contributed Java client generated by the same pipeline is welcome but not planned work.
- Workshop-parity widget catalog (Palantir ships dozens); Voyant ships **10 widgets, done well** (master-plan decision).
- Mobile/native SDKs; offline mobile apps.
- A separate "low-code tier" product — the spectrum is builder + views + SDKs against one model (master plan: a third tier triples surface for zero strategic gain).
- BI-authoring parity (pixel-perfect reporting/print layouts).
- Real-time multi-user co-editing (CRDT); v1 uses last-write-wins + conflict notice.
- Agent authoring UX (PYTHIA RFP-09 owns assist; this RFP only supplies the knowledge surface).

---

## 9. Appendix A — Interfaces

| Interface | Direction | Contract |
|---|---|---|
| Governed actions | PANTHEON → NOMOS RFP-02 | Action-type discovery, submission-criteria evaluation, submit/undo, receipts with lineage refs |
| Ontology types + render hints | PANTHEON ↔ AUGUR RFP-01 | Object/link type read API; render-hint schema (owned by AUGUR, consumed here) |
| Permissions & markings | PANTHEON → AEGIS RFP-08 | Embed-token issuance; per-view permission probe; denial rendering |
| Workflow run catalog | PANTHEON → CHRONOS RFP-03 | Run DAG, per-node status, data-diff pointers |
| Assist retrieval | PANTHEON → PYTHIA RFP-09 | Indexed doc chunks with citations |
| Pack manifests | PANTHEON ↔ AGORA RFP-17 | App definitions as signed pack payloads |
| API contract | PANTHEON ↔ `docs/api/openapi.json` | Single source of truth; CI regeneration gate (`.github/workflows/ci.yml:85-91`) |

## 10. Appendix B — Open Questions

1. **Render-hint schema ownership** — proposed owned by AUGUR RFP-01; this RFP consumes. Confirm at M4a kickoff.
2. **Widget event model scope** — v1 timer events risk scope creep into event automations (FR-010). Proposal: v1 = click/change only; timer events land with FR-010.
3. **Expression language depth** — FR-005 "custom expressions" needs a sandboxed mini-language; reuse `apps/core/lib/python_sandbox.py` (restricted eval) vs. a small dedicated expression evaluator? ADR at M4a.
4. **SDK coverage target** — 95% of 170 paths leaves ~8 paths ungenerated (webhooks/streaming may not suit static clients). Enumerate exclusions explicitly in the generator config.
5. **Definition versioning** — tie app-definition versions to MNEMOSYNE RFP-06 branches (co-branching, principle P3) or keep independent semver? Default: co-branch, decide at M4a.

---

*End of VOYANT-RFP-13-PANTHEON-V5. Related: RFP-02 NOMOS (governed actions), RFP-01 AUGUR (ontology), RFP-08 AEGIS (security), RFP-03 CHRONOS (durable execution), RFP-06 MNEMOSYNE (versioning/co-branching), RFP-07 FATES (lineage), RFP-09 PYTHIA (agents), RFP-10 CRUCIBLE (evals), RFP-17 AGORA (packs).*
