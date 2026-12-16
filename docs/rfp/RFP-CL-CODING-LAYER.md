# RFP-03 — CODING LAYER & MODULAR CODING LAW (2026-12-16)

**Document ID:** VOYANT-RFP-CL-CODING-LAYER-2026-12-16
**Status:** `draft · pending user approval gate` — docs only, NO CODE (`2026-12-16-RFP-00-MASTER.md` §7).
**Compliance:** ISO/IEC/IEEE 29148:2018 · ISO/IEC/IEEE 42010:2011 · ISO/IEC 25010:2023.
**Role in the set:** the programming/modular-coding layer named in `RFP-00-MASTER.md` §0. It
**binds `docs/design/12-ENGINEERING-STACK.md` as the normative stack annex**: that document is the
detail of record for the stack; this chapter turns its laws into verifiable SHALL rows and cites
its sections instead of duplicating its prose. Where both state one obligation, the IDs must agree.
**Parents:** `RFP-00-MASTER.md` (§2 conventions BINDING · §4 RFP-NF rows · §5 delivery map) ·
`12-ENGINEERING-STACK.md` (§0 laws · §1 stack · §2 module system · §3 features-in-code · §4 coding
rules · §5 verification gates) · `docs/plans/2026-12-16-IMPLEMENTATION-PLAN.md` (PKG order, PLAN-*
shalls) · `RULES.md` (coding law) · `docs/design/research/competitive/vendor/kestra-adoption-study.md`
(ADOPT/ADAPT/BUILD + license boundaries) · `docs/architecture/diagrams/architecture-map.json`
(package registry).

> **Convention note (RFP-00 §2):** rows are shall-style, single-idea, testable. Screen chapters own
> UI obligations; this chapter owns HOW everything is built. Verification column names the gate or
> audit (`RFP-AS-AUDIT-SERIES.md`, IDs A1–A4 and the sweeps listed there).

---

## 1. Normative stack annex — section map (cite, do not duplicate)

| Annex section | What it governs | How this chapter binds it |
|---|---|---|
| `12-ENGINEERING-STACK.md` §0 | VOY-ENG-LAW-01/02/03 (clean-room · adoption · claim-means-works) | RFP-CL-013 · RFP-CL-012 · RFP-CL-006 |
| §1.1 | Backend: Python ≥3.11 · Django 5 + Django Ninja · Channels · `django-mcp` at `/mcp` · Temporal · Kafka/Flink · Django ORM · Postgres/DuckDB/MinIO · Vault+OPA · Redis · OTEL · `uv`/`pyproject` · `cli/` · `sdk/` | RFP-CL-025 · RFP-CL-026 · RFP-CL-002 |
| §1.2 | Frontend: TypeScript 5 strict · Vue 3.5 Composition API · Vite 7 · Pinia · Vue Router 4 · Tauri 2 (one codebase → Web/Desktop/Mobile) · ECharts 6 + Monaco · tokens SSOT · es/en | RFP-CL-018 · RFP-CL-019 |
| §1.3 | Test toolchain: pytest harness · Vitest · Playwright · doc-truth scripts · two-party QC | RFP-CL-009 … RFP-CL-011 · RFP-CL-021 |
| §2 | Module system: one module = one bounded unit · API boundary · write law · REJECT-SELF law · honesty law · 31-package registry · frontend mirroring | RFP-CL-001 … RFP-CL-005 |
| §3 | Features-in-code registry per milestone ("work" = route/tool registered + behavior + passing test + measured doc claim) | RFP-CL-006 (registry rows M0–M7 are cited from there and from RFP-00 §5 — not restated) |
| §4 | Coding rules (RULES §4–§16 restated without drift) | RFP-CL-014 … RFP-CL-023 |
| §5 | Verification gates (code-vs-docs contract) | RFP-CL-027 · tooling chapter of `RFP-AS-AUDIT-SERIES.md` §5 |

Stack summary for orientation (each item = the annex row above, nothing new): backend Django 5 +
Django Ninja + Channels + `django-mcp` + Temporal + Kafka/Flink + Vault/OPA/OTEL; frontend Vue 3 +
TypeScript + Tauri 2; persistence Postgres / DuckDB / MinIO-S3 / Redis; one module = Django app +
router + tests + spec.

---

## 2. The module law (what one module is)

One feature lives in exactly ONE module (`12-ENGINEERING-STACK.md` §2.1), as a fixed bundle:

```
apps/<module>/                              models · services · api.py (Ninja router) · tasks
tests/<module>/                             pytest suite mirroring the module's ACs
docs/design/screens/NN-*.md                 the module's screen spec (annex of record)
docs/architecture/modules/doc_<module>.md   module reference
```

Verified against the repository 2026-12-16: `tests/` mirrors modules (`tests/approvals`,
`tests/versioning`, `tests/lineage`, `tests/ontology`, `tests/governance`, `tests/evals`, …) and the
harness count is pinned by `scripts/verification/verify_doc_counts.py` (3,583 test functions,
re-measured green 2026-12-16 — the live count is whatever CI measures).

- **API boundary:** a module exposes ONLY its `api.py` router(s) plus MCP tools registered in the
  gateway registry; cross-module calls go through typed service functions; read-only FK access to
  another module's models is allowed, writes are not.
- **Write law:** every mutating endpoint writes a receipt and, when a gate applies, an approvals
  item BEFORE the mutation executes. This plumbing is module-agnostic and centralized
  (`apps/approvals/` + `apps/versioning/`, PKG-G).
- **REJECT-SELF law:** the approval service (PKG-G) refuses self-approval fail-closed with a denial
  receipt; modules never reimplement gates. **Required fix: T-05** — the requester ≠ approver guard
  is NOT in `apps/approvals/services.py` today (verified 2026-12-16) and must be implemented before
  M1 exits (`RFP-AS-AUDIT-SERIES.md` §4).
- **Honesty law:** a module's doc and mockup claim only what its code does; gaps carry
  `spec-only · gap`; no TODOs, no stubs, no placeholder returns (RULES §5/§6).
- **Frontend mirror** (`12-ENGINEERING-STACK.md` §2.3): `src/shell/` · `src/stores/` (one Pinia
  store per domain module) · `src/screens/NN/` · `src/ui/`; a screen folder imports only its own
  components, `src/ui/`, shell chrome events and the typed SDK — **never raw fetch**.

---

## 3. SHALL rows (RFP-CL-*)

| RFP ID | Obligation (shall) | Binding (VOY-* / code module / spec) | Verification |
|---|---|---|---|
| RFP-CL-001 | Every feature shall live in exactly one module with the fixed anatomy: app (models·services·api.py·tasks) + tests + screen spec + module reference | `12-ENGINEERING-STACK.md` §2.1 | A1 overlap audit (one owner per capability, 46 O-rows) |
| RFP-CL-002 | A module shall expose only its Ninja router(s) and its registered MCP tools; cross-module writes shall go through typed service functions — never another module's models | §2.1 API boundary | A3 import-boundary sweep + code review gate |
| RFP-CL-003 | Every mutating endpoint shall write a receipt and, where a gate applies, an approvals item BEFORE the mutation executes — via the centralized PKG-G plumbing (`apps/approvals/`, `apps/versioning/`) | §2.1 write law · RFP-NF-002 | AC sweep + A3 |
| RFP-CL-004 | REJECT-SELF shall be enforced ONLY by the PKG-G approval service (affordance hidden + service DENY fail-closed + denial receipt); no module may implement its own gate; the T-05 requester ≠ approver guard shall ship before M1 exits | §2.1 REJECT-SELF law · AC-AG-003 · T-05 (verified gap) | REJECT-SELF ×2-site sweep + denial-receipt tests (RFP-04) |
| RFP-CL-005 | No module shall claim more than its code does: gaps carry `spec-only · gap`; no TODOs, stubs, fakes or placeholder returns shall exist in product paths | §2.1 honesty law · RULES §2/§5/§6/§14 | A4 honesty audit + fake-scan of every diff (RULES §16) |
| RFP-CL-006 | "Works" shall mean exactly: route/tool registered + behavior implemented + automated test passing + doc claim measured by `scripts/verification/` — per the features-in-code registry milestones (`12-ENGINEERING-STACK.md` §3) | VOY-ENG-LAW-03 · §3 registry | A2 doc-truth + per-milestone AC sweep counts |
| RFP-CL-007 | Every console action shall exist as REST + MCP tool + CLI verb (dual-drive parity at API level); the typed SDK shall be the only client path for the frontend | RFP-NF-009 · §1.1 CLI/SDK rows · PLAN-GOV | parity sweep: console action ↔ REST ↔ MCP ↔ CLI registry diff |
| RFP-CL-008 | Both lanes shall produce the same artifact and the same receipt shape (dual-lane parity test) | PLAN §3 definitions · D-01 | dual-lane parity tests per screen (A3) |
| RFP-CL-009 | Every AC-* shall exist as at least one automated test in the harness (3,583 functions measured 2026-12-16 via `verify_doc_counts.py`; live count = CI) | §1.3 · PLAN-VV-01 · `tests/<module>/` (verified layout) | AC↔test coverage sweep + `verify_doc_counts.py` |
| RFP-CL-010 | Every HITL gate shall be exercised end-to-end by Playwright (the `dashboard/e2e` pattern → Vue app `e2e/`) | §1.3 · PLAN-VV-02 | Playwright HITL sweep per milestone (RFP-04) |
| RFP-CL-011 | Every component state declared in a screen spec shall have a frontend unit test (Vitest + Vue Test Utils) | §1.3 | frontend unit counts in the audit record |
| RFP-CL-012 | Every adopted engine shall ship with its license recorded and its boundary written down before adoption (ADOPT/ADAPT/BUILD recorded); plugin licenses shall be checked per repo | VOY-EXC-LAW-02 · kestra study §3/§5 matrix | A2: license/boundary record exists per adopted dependency |
| RFP-CL-013 | Competitor code shall never be copied, transpiled or adapted; only feature-level clean-room reimplementation from our own specs | VOY-EXC-LAW-01 · §0 law | A4 + code review gate |
| RFP-CL-014 | Shims, mocks, fakes and stubs shall be absent from product paths; incomplete code is fixed or deleted, never wrapped (`delete, don't decorate`) | RULES §5 · §14 | fake-scan per diff (RULES §16) |
| RFP-CL-015 | Defaults shall be fail-closed: no silent degradation, no fallback paths (no engine switching on outage, no masking a dead primary, no `except: pass`); a security control that exists but is not wired counts as missing | RULES §14 · RFP-NF-001 | fallback-scan per diff + fail-closed sweep (A3) |
| RFP-CL-016 | Schema changes shall follow migration discipline: migrations-first, reversible, tested; legacy surfaces are removed only after parity is implemented and verified | RULES §11 · §4 rule 8 | migration review gate + `manage.py check` (RULES §12) |
| RFP-CL-017 | Product surfaces and product docs shall contain zero model-brand strings; builds shall fail the string sweep otherwise | VOY-UIUX-D-02 · RFP-NF-005 · PLAN-GOV-04 | model-brand string sweep (A3) |
| RFP-CL-018 | Styling shall reference tokens from `docs/design/tokens/voyant-tokens.json` only (no raw hex); diagrams shall obey the mermaid label law (node labels free of `( ) : " ' §`) | §1.2 · RFP-00 §2 mermaid rule | hex sweep + mermaid label sweep (A3) |
| RFP-CL-019 | UI copy shall be Spanish-canonical (es-ES in mocks/specs); English shall exist only as i18n keys | RFP-00 §2 · §1.2 | i18n sweep + two-party QC |
| RFP-CL-020 | UI shall mirror its screen spec §4 button register 1:1; drift is a defect | PLAN-GOV-05 · PLAN-VV-03 | mechanical UI↔spec parity check per merge |
| RFP-CL-021 | A change is complete only after an independent QC pass verifies it (author ≠ verifier); verdicts PASS / FAIL / BLOCKED, and FAIL is not negotiable | RULES §16 · §1.3 | two-party QC record per milestone (RFP-04) |
| RFP-CL-022 | Commits shall carry zero AI attribution and shall use the project owner's git identity only | PLAN-GOV-08 · global rule | commit-scan at milestone audit |
| RFP-CL-023 | Work shall respect A2A claims (`docs/plans/a2a/CLAIMS.md`) and log commits in `docs/plans/a2a/LEDGER.md` (append-only) | PLAN-GOV-07 | A2A ledger review |
| RFP-CL-024 | Any deviation from the normative stack annex shall require a recorded ADR + lead approval before code lands | `12-ENGINEERING-STACK.md` status block | ADR record check at milestone audit |
| RFP-CL-025 | Packaging shall be `uv`/`pyproject.toml` + `requirements.txt` dual-tracked, Django project root `voyant_project/`, CLI in `cli/`, SDK in `sdk/` | §1.1 packaging rows | repo layout sweep |
| RFP-CL-026 | Every receipt and trace shall emit OTEL spans; observability backends stay OTEL · Prometheus · Grafana · Loki · Tempo | §1.1 observability row | `scripts/verification/verify_observability.py` (CI, live stack) |
| RFP-CL-027 | Doc gates shall stay green at every merge: ID sweep · section sweep · ≤650 lines (`scripts/check_file_length.py`) · hex sweep · mermaid sweep · doc-truth (`check_doc_truth.py`) · pinned counts (`verify_doc_counts.py`) | §5 · PLAN-VV-05 | gate output attached to the milestone audit record |
| RFP-CL-028 | Every milestone's features-in-code registry rows shall be delivered as real code before the milestone exits; anything not delivered stays `spec-only · gap`, never demoed as working | §3 · VOY-ENG-LAW-03 · RFP-NF-012 | M0–M7 exit table (`RFP-AS-AUDIT-SERIES.md` §4) |

---

## 4. Delivery engineering — M0–M7 mapped to PKG packages

The milestone table (milestones · packages · screens · gates) **already exists in RFP-00 §5 and is
not duplicated here**. Binding delivery references:

- **Build order + WBS:** `docs/plans/2026-12-16-IMPLEMENTATION-PLAN.md` §5 (packages PKG-F · PKG-G ·
  PKG-D/Dx · PKG-A/Ax · PKG-W/W1 · PKG-O · PKG-X · PKG-V1…V6) and §6 (dependency model: an arrow
  `X → Y` means Y shall not start before X's exit criteria pass; everything unconnected is
  parallelizable after PKG-G).
- **Package registry (machine-readable):** `diagrams/architecture-map.json` → `packages`
  (PKG→screens→milestone). The milestone features that must *work in code* are the §3 registry rows
  of `12-ENGINEERING-STACK.md` (M0 foundation … M7 hardening).
- **Module families per PKG:** `12-ENGINEERING-STACK.md` §2.2 (31 backend packages; 28 in
  INSTALLED_APPS — re-measured green 2026-12-16 via `verify_doc_counts.py`).
- **Delivery law inherited here:** every package delivers its ACs as automated tests
  (PLAN-GOV-01) · every write path emits a receipt (PLAN-GOV-02) · every agent capability ships
  REJECT-SELF enforcement with a denial-receipt test (PLAN-GOV-03) · milestone exit only through
  the RFP-04 audit series (RFP-00 §5 last row).
- **Honest flag (not resolved here):** RFP-00 §5 places PKG-X admin/distribution screens
  (11·12·16·17·18·21) in **M5**, while the implementation plan §7/§9 schedules PKG-X at **M7**.
  This discrepancy is recorded, not silently reconciled — the delivery authority is the
  implementation plan per PLAN-CC-01; the reconciliation is a lead decision flagged in
  `RFP-AS-AUDIT-SERIES.md` §4.

---

## 5. Deviation & change control

- Deviations from `12-ENGINEERING-STACK.md` require a recorded ADR + lead approval (annex status
  block; RFP-CL-024). Scope changes are append-only (PLAN-CC-01…03).
- Migrations, dependency adoption and module boundaries are review-gated per RULES §11 / §7 —
  full context (data flow, callers, side effects) before any edit.

---

## 6. Traceability completeness + changelog

- SHALL-row count: **RFP-CL-001…028 = 28 rows**, unique IDs, non-duplicative of RFP-NF-001…012
  (RFP-00 §4) and of RFP-DM-* (data contracts). Where a row restates a PLAN-GOV-* or RULES §-law,
  it cites it as the binding rather than paraphrasing its text.
- Changelog: 2026-12-16 · v1 · authored from `12-ENGINEERING-STACK.md` (bound as normative annex),
  the implementation plan, RULES.md and code verified in `apps/`, `tests/`, `apps/mcp/` and
  `scripts/verification/` (harness count 3,583 re-measured green 2026-12-16).
