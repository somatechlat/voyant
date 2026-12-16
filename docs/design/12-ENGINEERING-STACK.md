# VOYANT-DESIGN-12 — Full Programming Stack & Modular Coding Standard

**Compliance:** ISO/IEC/IEEE 29148:2018 · ISO/IEC/IEEE 42010:2011 · ISO/IEC 25010:2023
**Status:** Normative standard of record for ALL Voyant engineering implementation (backend,
frontend, data, agents, tests). Companion to `11-STACK-STANDARD.md` (which governs the UI stack
in depth; this document governs the FULL stack + module boundaries + features-in-code). Decision
date 2026-12-16. Deviations require a recorded ADR + lead approval.
**Parent docs:** `RULES.md` (non-negotiable rules) · `11-STACK-STANDARD.md` (UI stack) ·
`docs/plans/2026-12-16-IMPLEMENTATION-PLAN.md` (PKG build order) ·
`docs/architecture/modules/` (per-module references).
**RFP binding:** this document is the **coding layer** of the Voyant RFP — the RFP's screen and
module requirements are implemented exactly as specified here.

---

## 0. The law (from the user mandate)

- **VOY-ENG-LAW-01 — features are copied, CODE is never copied.** Competitor capability is
  studied at the feature level (see `research/2026-12-16-exceeds-register.md` §0) and reimplemented
  clean-room from our own specs. No competitor source is copied, transpiled, or adapted.
- **VOY-ENG-LAW-02 — dependencies are adoption, not copying.** Licensed open-source engines may be
  embedded as dependencies (e.g. Apache-2.0 orchestrators) when the adoption study records
  `ADOPT/ADAPT/BUILD` + license. Vendored code is never forked into our tree.
- **VOY-ENG-LAW-03 — every feature that is claimed must WORK in code.** A feature exists only if:
  route/tool registered + behavior implemented + automated test passing + doc claim measured by
  `scripts/verification/`. Anything else is marked `spec-only · gap` — never demoed as working.

---

## 1. The full programming stack (normative)

### 1.1 Backend (Python 3.11+ · Django 5)

| Concern | Standard | Binding rule |
|---|---|---|
| Language | Python ≥3.11 (`pyproject.toml`), type-hinted | RULES §10 |
| Web/API | **Django 5 + Django Ninja** (one route style: `@router.*` decorators) | 505 live endpoints today |
| ASGI/realtime | Django Channels (WS/SSE) | only where realtime is required |
| MCP | `django-mcp` mounted at `/mcp`; tool registry SSOT = `apps/mcp/tools_*.py` (split registry) | one MCP implementation path, ever |
| Orchestration | **Temporal** (workflows/activities) | scheduler runner PKG-W1 wraps or replaces per the Kestra adoption study |
| Streaming | Kafka + Flink | streaming/alerting surfaces 10 · 22 |
| ORM | Django ORM only for new work | no raw-SQL stores except documented engine planes (23/26/27 verticals) |
| Persistence | Postgres (system) · DuckDB (local analytics) · MinIO/S3 (objects) | honesty: `voyant.duckdb` is dev-grade |
| Secrets/policy | Vault + OPA (AEGIS policy engine) | fail-closed: policy-store outage = DENY |
| Cache/queue | Redis | — |
| Observability | OTEL · Prometheus · Grafana · Loki · Tempo | every receipt/trace emits OTEL spans |
| Packaging | `uv`/`pyproject.toml` + `requirements.txt` (dual-tracked) | Django project root `voyant_project/` |
| CLI | `cli/` package | human + agent parity: every console action has a CLI verb |
| SDK | `sdk/` | typed client for the 505 endpoints; agent-lane entry point |

### 1.2 Frontend (per `11-STACK-STANDARD.md` — summary)

TypeScript 5 strict · Vue 3.5 Composition API · Vite 7 · Pinia · Vue Router 4 · Tauri 2 =
one codebase → Web · macOS · Windows · Linux · iOS · Android. ECharts 6 + Monaco where charts/editors
are required. Tokens SSOT = `docs/design/tokens/voyant-tokens.json` (no raw hex in code — token
references only). i18n es/en (Spanish UI copy is canonical).

Legacy note (honest): `dashboard/` is the shipped v4.x Lit 3 dashboard, described by superseded
ADR-004. It is NOT the standard for new work; the Vue 3 console in `docs/design/mockups/` is.

### 1.3 Test & quality toolchain

| Layer | Tool | Obligation |
|---|---|---|
| Backend unit/integration | pytest (3,583 test functions today; live count = CI) | every AC = ≥1 automated test |
| Frontend unit | Vitest + Vue Test Utils | every component state in the screen spec = test |
| E2E | Playwright (`dashboard/e2e` pattern → Vue app `e2e/`) | every HITL gate exercised end-to-end |
| Doc truth | `scripts/verification/check_doc_truth.py` + `verify_doc_counts.py` | every numeric doc claim measured against code |
| Doc gates | ID/section/line-cap/hex/mermaid sweeps | ≤650 lines per file, no raw hex, honest markers |
| Independent QC | two-party verification | RULES §16 — a change is done when a second party verifies |

---

## 2. The module system (modular coding law)

### 2.1 One module = one bounded unit

Every feature lives in exactly ONE module. A module is a bundle with a fixed anatomy:

```
apps/<module>/            Django app: models · services · api.py (Ninja router) · tasks
tests/<module>/           pytest suite mirroring the module's ACs
docs/design/screens/NN-*.md   the module's screen spec (requirements + ACs)
docs/architecture/modules/doc_<module>.md   module reference
```

- **API boundary:** a module exposes ONLY its `api.py` router(s) (plus MCP tools if registered in
  `apps/mcp/tools_*.py`). Cross-module calls go through service functions with typed contracts —
  never another module's models directly (read-only FK access is allowed; writes are not).
- **Write law:** every mutating endpoint writes a **receipt** (receipts ledger, screen 15) and,
  when a gate applies, an **approvals** item (screen 14) BEFORE the mutation executes. Undo =
  inverse receipt. This is module-agnostic plumbing in `apps/approvals/` + `apps/versioning/`.
- **REJECT-SELF law:** the approval service (PKG-G) refuses self-approval fail-closed with a
  denial receipt. Modules never reimplement gates — they call the service.
- **Honesty law:** a module's doc and mockup may only claim what its code does. Gaps carry
  `spec-only · gap`. No TODOs, no stubs, no placeholder returns (RULES §5, §6).

### 2.2 The 31 backend packages (28 in INSTALLED_APPS) — registry

| Module family | Django apps under `apps/` | PKG | Screens owned | Module reference |
|---|---|---|---|---|
| Core framework | core · workspaces · notifications · webhooks | PKG-F/G | 00 · 12 | doc_core_framework · doc_core_foundations |
| Governance/trust | approvals · governance · lineage · versioning · uptp_core | PKG-G | 09 · 13 · 14 · 15 | doc_core_foundations |
| Data ops | ingestion · sql · ontology · pipelines · sensors | PKG-D | 02 · 03 · 04 · 05 | doc_data_engines · doc_data_lifecycle |
| Agents & ML | mcp · ml_platform · evals · features · llm_providers · intent | PKG-A | 07 · 08 · 18 · 24 | doc_mcp_bridge · doc_workflows_and_execution |
| Web Data suite | scraper · discovery · capsules | PKG-W | 06 · 06a–f · 06d | doc_dashboard_and_scripts |
| Ops | workflows · streaming · worker | PKG-O · PKG-W1 | 10 · 19 · 20 · 22 | doc_workflows_and_execution · doc_streaming_and_workers |
| Search & analytics | search · analysis · dashboard_builder · graphql | PKG-D/X | 03 · 11 | doc_search_and_sql · doc_dashboard_and_scripts |
| Verticals (new) | (to be created per PKG-V1…V6) | PKG-V1…V6 | 23 · 25–27 · 29 · 30 · 31 · 32 | per vertical module doc |

Rule: **a screen's feature never spans two owning modules** — the overlap adjudication
(`research/2026-12-16-overlap-adjudication.md`, 46 single-owner rows O-01…O-46) is the binding
ownership map. Shared components (trace row, remediation card) are built once and imported.

### 2.3 Frontend modularity (mirror of the backend)

```
src/shell/        00 chrome · palette · command-k · panes · inbox · agent fab
src/stores/       one Pinia store per domain module (typed to the SDK)
src/screens/NN/   one folder per screen: components · stores slice · i18n keys · tests
src/ui/           design-system components (from 03-COMPONENTS, tokens only)
```

A screen folder may only import: its own components, `src/ui/`, `src/shell/` chrome events, and
the SDK (never raw fetch — every call goes through the typed SDK client).

---

## 3. Features-in-code registry — what MUST work per milestone

"Work" = VOY-ENG-LAW-03: registered route/tool + real behavior + passing test + measured doc claim.
Live spine (measured 2026-12-16): 152,662 LOC Python · 505 REST endpoints · 80 MCP tools · 3,583 test functions
(measured 2026-12-15, pinned by verification scripts).

| Milestone | Features that MUST work in code (exit = tests green + doc-truth green) |
|---|---|
| **M0 Foundation** | tokens/themes/i18n render; shell + panes + command palette; session/tenant + 403 fail-closed; SDK typed client for all live endpoints |
| **M1 Trust engine** | auth + scoped sessions (tool-delta preview); receipts ledger write/undo-invoice; approvals + REJECT-SELF service (denial receipts verified); AEGIS policy evaluation fail-closed; lineage + DSR clocks |
| **M2 Data ops** | sources CRUD + CDC/drift policy; SQL workbench + saved explorations; ontology objects/actions; pipelines compile + drift remediation cards |
| **M3 Agent platform** | agent sessions + MCP tool grants; confirm-before-write; CRUCIBLE eval gate blocks activation on FAIL; YACHAQ overlay dual-drive parity; agent-ops spend/rate/guardrails + anomaly feed |
| **M4 Web Data suite** | 06d builder loop (canvas → typed actions → undo); hub intake; template gallery + VALIDATED/INVALID gates; cloud schedules via PKG-W1 runner (real firing — closing the storage-only gap); data-hub publish + install-as-grant |
| **M5 Ops & admin** | workflows runs matrix + Gantt; streaming lag honesty; monitoring checks + remediation; compute fail-closed; budgets + alarms (agent-proof); users/roles/leases; system settings + LLM-config receipts |
| **M6 Verticals** | per PKG-V1…V6 contracts: databases branches/PITR gates; document pipeline + gold-label gates; models registry + CRUCIBLE-gated serving; app-studio runtime + governed bindings; SecOps triage + CDP identity/consent/DSR; clean rooms k-anonymity release; notebooks buffer-restatement law |
| **M7 Hardening** | full E2E Playwright sweep of every HITL gate; doc-truth 100%; performance SLOs measured; audit-series first full pass green |

Every row's features are decomposed into `VOY-*` shall-requirements and `AC-*` acceptance criteria
in the screen specs; the RFP traceability matrix binds RFP req → VOY → AC → mockup element → code
module → test file.

---

## 4. Coding rules (binding, from RULES.md — no restatement drift)

1. Production-grade implementations only; real data and real systems (RULES §5, §8).
2. Fail-closed everywhere — no fallbacks, no silent defaults (RULES §14).
3. Minimal necessary change; full context before coding (RULES §4, §7).
4. Test after every development step — the anti-fake mechanism (RULES §15).
5. Documentation must match reality; every claim measured (RULES §6).
6. Two-party verification before completion (RULES §16).
7. No AI attribution in commits; user git identity only (global rule).
8. Migration posture per RULES §11: schema changes are migrations-first, reversible, tested.

## 5. Verification gates (the code-vs-docs contract)

| Gate | Command | What it proves |
|---|---|---|
| Doc truth | `python scripts/verification/check_doc_truth.py` | every numeric claim = measured code |
| Doc counts | `python scripts/verification/verify_doc_counts.py` | pinned snapshot counts still true |
| Test suite | pytest (Docker stack) | 3,583+ functions green; AC coverage grows with every feature |
| Frontend | vitest + playwright | component states + HITL gates |
| Doc gates | ID · sections · ≤650 lines · hex · mermaid sweeps | ISO hygiene of every spec |

Exit rule per milestone (M0–M7): ALL gates green + independent QC sign-off, then the honesty sweep
(`spec-only · gap` markers cleared only where the backend truly landed).

---

## 6. Changelog

- 2026-12-16 · v1 · created. Consolidates (does not replace) RULES.md §10, 11-STACK-STANDARD,
  docs/architecture/modules/*, and the implementation plan's PKG model into one coding-layer
  standard for the RFP. Live-spine numbers pinned 2026-12-15 via verification scripts.
