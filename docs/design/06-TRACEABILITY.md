# VOYANT-DESIGN-06 — Bidirectional Traceability Matrix (requirement → screen → component → WCAG SC → test)

**Compliance:** ISO/IEC/IEEE 29148:2018 · ISO/IEC/IEE 29119 · ISO/IEC 25010:2023
**Status:** Trace document of record for the `docs/design/` set. Every row below is derived from an existing file in this repo (2026-12-15 read); no ID, AC, endpoint, or test is invented here. Parent registry: `02-UIUX-SPEC.md` §2/§10 · governance: `09-AGENTIC-ADMIN.md` §9–10 · journeys: `10-FLOWS.md`.
**Registries absent from the set (graceful skip):** `03-COMPONENTS.md` and `04-ACCESSIBILITY.md` are referenced by `02-UIUX-SPEC.md` §1 but do not exist yet. The **Component** column therefore binds to the component/view module named in the owning screen file, and the **WCAG SC** column to the SCs cited in each screen's own accessibility section plus the `02 §6` A-registry. When `03`/`04` are issued, this matrix is updated by appending their IDs — never by rewriting rows.

---

## 1. Trace model

| Link | Source of truth | Example |
|---|---|---|
| Requirement ID | `02 §2` scheme: `VOY-UIUX-F-<NN>-<nn>` per screen file; `N/U/A/P/AG` global | `VOY-UIUX-F-14-03` |
| Screen § | owning `docs/design/screens/<NN>.md` section | `14 §5` |
| Component | view/component module named in that screen (until `03-COMPONENTS.md` issues contracts) | `view-approvals.ts` |
| WCAG SC | SCs cited in the screen's accessibility section + `02 §6` | 1.4.1, 2.1.1 |
| Test slot | `e2e-<id>` / `unit-<id>` slot, or an existing real test file, cited verbatim | `e2e-F-14-03` `planned` |

Rules (from `02 §10`, `02 §11`):
1. **Append-only.** IDs are never reused; superseded rows are annotated, not deleted.
2. **Untraced = non-conformant.** A requirement ID without a row here, or a test without a requirement ID, is non-conformant per `02 §10` and is registered in §5 until resolved.
3. **Test honesty.** Slots are tagged `planned` unless a real test file exists and is cited (file:line). Forward screens trace only to `planned` slots — never to claimed existing tests.
4. **Status vocabulary:** `live` (UI exists + API mounted) · `live-partial` · `spec-only` (forward; per-screen `Status:` line) · `un-issued` (ID reserved at a screen's `ID scheme` line but no statement issued — non-conformant, see §5) · `target` (N/U/P quality registries).
5. Verified real test assets today: `dashboard/e2e/smoke.spec.ts`, `wcag.spec.ts`, `interactions.spec.ts`, `wysiwyg.spec.ts` (Playwright). `tests/` contains no UI test (its `playwright` hits are scraper-engine tests). `scripts/verification/check_doc_truth.py` + `verify_doc_counts.py` exist; `check_design_tokens.py` does **not** (see §5).

## 2. Master matrix

### 2.1 Global registries (`02 §4–§7`, `09 §9–10`)

| ID | Statement (≤12 words) | Screen/§ | Component | Flows | WCAG SC | Test slot | Status |
|---|---|---|---|---|---|---|---|
| VOY-UIUX-U-01 | Trained operator completes J1–J8 missions without documentation | 02 §4 | all canvases + agent rail | J1–J8 | — | `unit-U-01` planned | target |
| VOY-UIUX-U-02 | Core tasks complete within efficiency budget vs expert baseline | 02 §4 | all canvases | J1–J8 | — | `unit-U-02` planned | target |
| VOY-UIUX-U-03 | Errors recoverable without data loss (undo/receipts) | 02 §4 | receipts strip, `15` ledger | J2 | — | `unit-U-03` planned | target |
| VOY-UIUX-U-04 | Operators trust agent actions (post-task satisfaction ≥75) | 02 §4 | agent rail, receipts | J2, J8 | — | `unit-U-04` planned | target |
| VOY-UIUX-U-05 | Primary actions reachable ≤3 interactions (Cmd+K ≤2) | 02 §4 | command palette `00 §6` | §10 | — | `unit-U-05` planned | target |
| VOY-UIUX-U-06 | Second session measurably faster than first (≥20%) | 02 §4 | all canvases | J1–J8 | — | `unit-U-06` planned | target |
| VOY-UIUX-U-07 | Every agent action shows policy decision + receipt affordance | 02 §4 | receipts strip `00 §3E` | J2 | — | `unit-U-07` planned | target |
| VOY-UIUX-N-01 | All 26 live routes + spec screens carry complete 9-state matrices | 02 §5 | state matrices per screen §5 | — | — | `unit-N-01` planned | target |
| VOY-UIUX-N-02 | UI renders exactly the API verdict; no optimistic grants | 02 §5 | API-bound views | J2 | — | `e2e-N-02` planned (contract) | target |
| VOY-UIUX-N-03 | Each screen supports its mission steps (J1–J8) | 02 §5 | this matrix | J1–J8 | — | `verify_doc_counts.py` real | target |
| VOY-UIUX-N-04 | p95 first-meaningful-render ≤2.0s; route switch ≤300ms | 02 §5 | `main.ts` router | — | — | `e2e-N-04` planned | target |
| VOY-UIUX-N-05 | Tables virtualize ≥100k rows; graphs render ≥10k nodes | 02 §5 | `voyant-data-table`, `voyant-graph-view.ts` | — | — | `unit-N-05` planned | target |
| VOY-UIUX-N-06 | Chromium/Firefox/Safari current-1 supported | 02 §5 | Playwright projects | — | — | `e2e-N-06` planned | target |
| VOY-UIUX-N-07 | Usability operability equals U-01…U-07 targets | 02 §5 | — | — | — | see U rows | target |
| VOY-UIUX-N-08 | Token-only styling; zero raw hex anywhere | 02 §5 | `voyant-tokens.json` | — | 1.4.3 | `check_design_tokens.py` **missing** (§5) | target |
| VOY-UIUX-N-09 | Fail-closed surfaces render DENY/degraded, never fabricated data | 02 §5 | degraded banners `09 §8` | J2, J5 | 4.1.3 | `e2e-N-09` planned (outage sim) | target |
| VOY-UIUX-N-10 | Every write recoverable: undo where `undoable`, receipts always | 02 §5 | `15` ledger, `00 §3E` | J2 | — | `e2e-N-10` planned | target |
| VOY-UIUX-N-11 | Masked values show indicators; secrets never in UI/agent context | 02 §5 | mask badges `09` | J2 | 1.4.1 | `e2e-N-11` planned | target |
| VOY-UIUX-N-12 | Every action audited with actor (human or agent principal) | 02 §5 | `/admin/audit` surface `09 §2` | J5 | — | `e2e-N-12` planned | target |
| VOY-UIUX-N-13 | Component contracts + `data-testid` API remain stable | 02 §5 | `03` (absent) | — | 4.1.2 | `unit-N-13` planned | target |
| VOY-UIUX-N-14 | Light/dark themes + 3 breakpoints from one token set | 02 §5 | `voyant-tokens.json` | — | 1.4.4, 1.4.10 | `unit-N-14` planned | target |
| VOY-UIUX-A-01 | Text contrast ≥4.5:1; large/UI ≥3:1 | 02 §6 | all surfaces | — | 1.4.3, 1.4.11 | `e2e/wcag.spec.ts` real (axe, partial) | target |
| VOY-UIUX-A-02 | Status never color-only (icon/label/pattern) | 02 §6 | state pills, glyphs | — | 1.4.1 | `unit-A-02` planned (review) | target |
| VOY-UIUX-A-03 | All interactive elements keyboard-reachable; logical order | 02 §6 | all controls | — | 2.1.1, 2.4.3 | `e2e-A-03` planned | target |
| VOY-UIUX-A-04 | Visible focus (2px ring + 2px offset) always | 02 §6 | `theme.border-focus` | — | 2.4.7 | `e2e-A-04` planned | target |
| VOY-UIUX-A-05 | ARIA roles/labels on controls; live regions for async | 02 §6 | all surfaces | — | 4.1.2, 4.1.3 | `e2e/wcag.spec.ts` real (axe, partial) | target |
| VOY-UIUX-A-06 | `prefers-reduced-motion` honored (durations → reduced) | 02 §6 | `motion.*` tokens | — | 2.3.3, 2.2.2 | `unit-A-06` planned (token gate) | target |
| VOY-UIUX-A-07 | 200% zoom + reflow at 320px without loss | 02 §6 | all layouts | — | 1.4.4, 1.4.10 | `e2e-A-07` planned (manual script) | target |
| VOY-UIUX-A-08 | Errors identified + described in text | 02 §6 | forms per screen §5 | — | 3.3.1, 3.3.3 | `e2e-A-08` planned | target |
| VOY-UIUX-A-09 | Screen-reader scripts pass for 5 critical flows | 02 §6 | J-critical screens | J2, J5, J8 | 1.x–4.x | `e2e-A-09` planned (NVDA/VO) | target |
| VOY-UIUX-A-10 | Forced-colors/Windows HCM functional | 02 §6 | all surfaces | — | 1.4.11 ext | `e2e-A-10` planned (manual) | target |
| VOY-UIUX-P-01 | Consent captured, versioned, revocable; revocation within 1 request | 02 §7 · `09 §4` | Sovereignty Console `F-09-04` | J2 | 3.3.1 | `e2e-P-01` planned | target |
| VOY-UIUX-P-02 | ARCO/DSR requests tracked with statutory clocks | 02 §7 · `09 §4` | Sovereignty Console `F-09-04` | J5 | 2.4.6 | `e2e-P-02` planned | target |
| VOY-UIUX-P-03 | Data-subject rights operable via Sovereignty Console | 02 §7 · `09 §4` | `F-09-04` stepper | J5 | 2.1.1 | `e2e-P-03` planned | target |
| VOY-UIUX-P-04 | Masking/redaction visible (mask badges) on governed fields | 02 §7 · `09 §1/§5` | mask chips, `■ redacted` | J8 | 1.4.1 | `e2e-P-04` planned | target |
| VOY-UIUX-P-05 | Residency + cross-border approvals surfaced before transfer | 02 §7 · `09 §4` | `F-09-04` | J5 | 3.3.1 | `e2e-P-05` planned | target |
| VOY-UIUX-P-06 | Retention clocks visible; deletion cascades audited | 02 §7 · `09 §4` | `F-09-04`, `15` ledger | J2, J5 | 2.4.6 | `e2e-P-06` planned | target |
| VOY-UIUX-AG-001 | Every grant change audited within 1 request; receipt matches | `09 §9–10` | Grant Studio `F-07-03` | J3 | 4.1.2 | `e2e-AG-001` planned | spec-only |
| VOY-UIUX-AG-002 | Agent delete revokes grants, kills sessions atomically; receipts persist | `09 §9` (AC-AG-002) | Agent Control `F-07-01`, ledger `15` | J3, J5 | 3.3.4 | `e2e-AG-002` planned | spec-only |
| VOY-UIUX-AG-003 | Agent can never approve its own grant (fail-closed) | `09 §9` (AC-AG-003) | Approvals `F-14-*`, `14 §8` | J2 | 4.1.2 | `e2e-AG-003` planned | spec-only |
| VOY-UIUX-AG-004 | Tool discovery returns only permitted tools; UI mirrors exactly | `09 §9` (AC-AG-004) | Tools tab `F-07-04`, `00 §8` | J3 | 4.1.2 | `e2e-AG-004` planned (parity AC-00-006) | live |
| VOY-UIUX-AG-005 | Policy-store outage → degraded banner + DENY, no optimistic rendering | `09 §9` (AC-AG-005) | degraded banners `09 §8` | J2, J5 | 4.1.3 | `e2e-AG-005` planned | live |
| VOY-UIUX-AG-006 | Amend supported; amended items re-enter flow with full trace | `09 §9` (AC-AG-006) | `F-14-03` Amend, `F-15-05` | J2 | 3.3.1 | `e2e-AG-006` planned | spec-only |
| VOY-UIUX-AG-007 | Multi-approver quorum honored; hidden until enforced | `09 §9` (AC-AG-007) | `F-14-08` rules modal | J2 | 4.1.2 | `e2e-AG-007` planned | spec-only |

### 2.2 `screens/00-shell-navigation.md` (declares `VOY-UIUX-F-00-01…-12`)

| ID | Statement (≤12 words) | Screen/§ | Component | Flows | WCAG SC | Test slot | Status |
|---|---|---|---|---|---|---|---|
| VOY-UIUX-F-00-01 | not issued (ID reserved) | 00 §ID scheme | `saas-sidebar.ts` regions A/B | J8, §10 | 2.4.3, 2.4.7 | `e2e-F-00-01` planned | un-issued |
| VOY-UIUX-F-00-02 | not issued (ID reserved) | 00 §ID scheme | governance strip (Region F) | §10 | 1.4.1, 4.1.3 | `e2e-F-00-02` planned | un-issued |
| VOY-UIUX-F-00-03 | not issued (ID reserved) | 00 §ID scheme | receipts strip (Region E) | J2 | 4.1.2 | `e2e-F-00-03` planned | un-issued |
| VOY-UIUX-F-00-04 | ⌘K opens command palette (Navigate · Objects · Commands) | 00 §6 | palette command bar | J8, §10 | 2.1.1, 2.4.7 | `e2e-F-00-04` planned | spec-only |
| VOY-UIUX-F-00-05 | ⌘⇧A focuses the agent rail composer | 00 §6 | agent rail composer | J8 | 2.1.1 | `e2e-F-00-05` planned | spec-only |
| VOY-UIUX-F-00-06 | ⌘⇧F Global Freeze opens typed confirmation, never one-stroke | 00 §6 | freeze dialog, Region F | J5 | 2.1.1, 3.3.4 | `e2e-F-00-06` planned | spec-only |
| VOY-UIUX-F-00-07 | ⌘⇧P pauses live streams on read-loud canvases | 00 §6 | object canvas | J8 | 2.2.2 | `e2e-F-00-07` planned | spec-only |
| VOY-UIUX-F-00-08 | `g` chords navigate Mission/Jobs/Approvals, input-safe | 00 §6 | sidebar nav | §10 | 2.1.1 | `e2e-F-00-08` planned | spec-only |
| VOY-UIUX-F-00-09 | not issued (ID reserved) | 00 §ID scheme | agent rail (Region D) | J8 | 4.1.3 | `e2e-F-00-09` planned | un-issued |
| VOY-UIUX-F-00-10 | not issued (ID reserved) | 00 §ID scheme | object canvas (Region C) | — | 1.4.10 | `e2e-F-00-10` planned | un-issued |
| VOY-UIUX-F-00-11 | not issued (ID reserved) | 00 §ID scheme | tenant switcher (Region F) | §10 | 3.3.1 | `e2e-F-00-11` planned | un-issued |
| VOY-UIUX-F-00-12 | not issued (ID reserved) | 00 §ID scheme | theme/locale toggles (Region F) | — | 1.4.3, 3.1.2 | `e2e-F-00-12` planned | un-issued |

### 2.3 `screens/01-mission-control.md` (declares `VOY-UIUX-F-01-01…-16`; **no per-ID statements issued** — all rows non-conformant per §1 rule 2)

| ID | Statement (≤12 words) | Screen/§ | Component | Flows | WCAG SC | Test slot | Status |
|---|---|---|---|---|---|---|---|
| VOY-UIUX-F-01-01…-16 | not issued (16 IDs reserved at `01 §ID scheme`; behavior of record today = `AC-01-001…-015`, §13) | 01 §ID scheme | `view-agents*.ts`, `view-dashboard.ts` | J5, J1, J2 | 2.1.1/2.1.2, 1.4.1, 1.4.3, 1.4.11, 2.2.2, 2.4.6, 4.1.3 | `e2e-F-01-*` planned (surface: `interactions.spec.ts:174`) | un-issued ×16 |

### 2.4 `screens/02-sources-jobs.md` (declares `VOY-UIUX-F-02-01…-14`; **no per-ID statements issued**)

| ID | Statement (≤12 words) | Screen/§ | Component | Flows | WCAG SC | Test slot | Status |
|---|---|---|---|---|---|---|---|
| VOY-UIUX-F-02-01…-14 | not issued (14 IDs reserved at `02 §ID scheme`; behavior of record = `AC-02-001…-014`, §13) | 02 §ID scheme | `view-sources.ts`, `view-jobs.ts`, `view-connectors.ts` | J4, J7 | 1.4.1, 1.4.3/1.4.11, 2.1.1, 2.4.6, 3.3.1, 1.4.13 | `e2e-F-02-*` planned (surface: `wysiwyg.spec.ts:42,56`) | un-issued ×14 |

### 2.5 `screens/03-sql-search.md`

| ID | Statement (≤12 words) | Screen/§ | Component | Flows | WCAG SC | Test slot | Status |
|---|---|---|---|---|---|---|---|
| VOY-UIUX-F-03-01 | SQL console: Monaco editor, run, save, share | 03 §03-1 | `view-sql.ts`, `voyant-monaco-editor`, `voyant-data-table` | J8 | 1.4.3, 2.1.1/2.1.2, 4.1.2/4.1.3, 1.4.11 | `e2e-F-03-01` planned (surface: `interactions.spec.ts:103`) | live |
| VOY-UIUX-F-03-02 | Search & Object Explorer: hybrid results, index, access requests | 03 §03-2 | `view-search.ts` | J8, J1 | 1.4.1, 2.4.3, 2.4.6, 4.1.2/4.1.3 | `e2e-F-03-02` planned | live-partial |
| VOY-UIUX-F-03-03 | Saved Explorations & Compare Sets | 03 §03-3 | compare grid (`spec-only`) | J8, J6 | 1.4.1, 2.4.6, 2.1.2, 4.1.3 | `e2e-F-03-03` planned | spec-only |
| VOY-UIUX-F-03-04 | Pivot-to-Linked & deep-link URL restore contract | 03 §03-4 | `voyant-pivot-table.ts`, `voyant-graph-view.ts` | J8 | 2.4.1, 2.4.7, 1.4.11, 4.1.2/4.1.3, 2.3.3 | `e2e-F-03-04` planned | live-partial |

### 2.6 `screens/04-ontology.md`

| ID | Statement (≤12 words) | Screen/§ | Component | Flows | WCAG SC | Test slot | Status |
|---|---|---|---|---|---|---|---|
| VOY-UIUX-F-04-01 | Ontology Explorer: graph/table/grid/code/schema modes | 04 §04-1 | `view-ontology*.ts` | J1, J6 | 1.4.1, 2.1.1, 2.4.3/2.4.7, 4.1.2/4.1.3, 1.4.4 | `e2e-F-04-01` planned (surface: `interactions.spec.ts:25`) | live-partial |
| VOY-UIUX-F-04-02 | Object Detail (Full/Panel) with governed actions + receipts | 04 §04-2 | `view-ontology-detail.ts` | J2 | 2.4.6, 3.3.2, 4.1.2, 1.4.3, 2.1.2 | `e2e-F-04-02` planned (surface: `interactions.spec.ts:78`) | live-partial |
| VOY-UIUX-F-04-03 | Schema modes, ODL export, versioning hooks | 04 §04-3 | `view-ontology-views.ts`, export panel | J6 | 4.1.3, 1.4.1, 2.4.7, 3.3.1 | `e2e-F-04-03` planned | live-partial |
| VOY-UIUX-F-04-04 | Ontology Expedition Canvas: plan, explore, per-element verdicts | 04 §04-4 | expedition canvas (spec-only) | J1 | 4.1.3, 1.4.1, 2.1.1, 2.4.7, 2.3.3, 1.4.11 | `e2e-F-04-04` planned | spec-only |
| VOY-UIUX-F-04-05 | Promotion Review: split diff, checks, versioned promote | 04 §04-5 | promotion review (spec-only) | J6 | 2.4.6, 4.1.2/4.1.3, 3.3.1, 1.4.3, 2.1.2 | `e2e-F-04-05` planned | spec-only |

### 2.7 `screens/05-pipelines-versioning.md`

| ID | Statement (≤12 words) | Screen/§ | Component | Flows | WCAG SC | Test slot | Status |
|---|---|---|---|---|---|---|---|
| VOY-UIUX-F-05-01 | Pipeline Builder: DAG canvas, nodes, validation | 05 §05-1 | `view-pipelines.ts` / `-base.ts` | J7 | 2.1.1, 2.4.7, 4.1.2/4.1.3, 1.4.1, 2.3.3 | `e2e-F-05-01` planned (surface: `interactions.spec.ts:278`) | live |
| VOY-UIUX-F-05-02 | Run History & Build Details with replay guards | 05 §05-2 | `view-jobs.ts`, run drawer | J7, J2 | 4.1.3, 1.4.1, 2.4.6, 1.4.4 | `e2e-F-05-02` planned | live-partial |
| VOY-UIUX-F-05-03 | Branch → Proposal → Checks → Merge (human merge) | 05 §05-3 | proposal surfaces (spec-only) | J7 | 2.4.6, 1.4.1, 3.3.1, 2.1.1, 4.1.3 | `e2e-F-05-03` planned | spec-only |
| VOY-UIUX-F-05-04 | Data Expectations authoring + FAIL/WARN verdicts | 05 §05-4 | expectation rows (spec-only) | J7 | 1.4.1, 3.3.1, 4.1.3, 2.4.6, 1.4.4 | `e2e-F-05-04` planned | spec-only |

### 2.8 `screens/06-scraper.md`

| ID | Statement (≤12 words) | Screen/§ | Component | Flows | WCAG SC | Test slot | Status |
|---|---|---|---|---|---|---|---|
| VOY-UIUX-F-06-01 | Template browser: template-first, agent-draftable catalog | 06 §11 | `view-scraper-tabs.ts` | J4 | 1.4.1, 2.4.7, 1.4.3 | `e2e-F-06-01` planned (surface: `interactions.spec.ts:219`) | live |
| VOY-UIUX-F-06-02 | Job monitor with per-step audit feed | 06 §11 | `view-scraper-base.ts` | J4 | 1.4.1, 4.1.2 | `e2e-F-06-02` planned | live-partial |
| VOY-UIUX-F-06-03 | Visual browser-canvas builder (steps as data) | 06 §11 | `voyant-browser-canvas.ts` | J4 | 2.4.7, 4.1.3, 2.5.8, 2.3.3 | `e2e-F-06-03` planned | live-partial |
| VOY-UIUX-F-06-04 | Results & artifacts linking lineage + receipts | 06 §11 | results tab | J4, J8 | 1.4.3, 2.1.1 | `e2e-F-06-04` planned | live-partial |
| VOY-UIUX-F-06-05 | Schedules, exports, agent-skills (v2), approval-gated | 06 §11 | `/scraper/v2` surfaces | J4 | 3.3.1, 4.1.2 | `e2e-F-06-05` planned | spec-only |
| VOY-UIUX-F-06-06 | Proxies & fingerprints admin (human-only, agents excluded) | 06 §11 | `/scraper/v2` surfaces | J4 | 3.3.1 | `e2e-F-06-06` planned | spec-only |

### 2.9 `screens/07-agents-mcp-capsules.md`

| ID | Statement (≤12 words) | Screen/§ | Component | Flows | WCAG SC | Test slot | Status |
|---|---|---|---|---|---|---|---|
| VOY-UIUX-F-07-01 | Agent Control Center: definitions, sessions, lifecycle | 07 §11 | `view-agents*.ts`, `view-capsules.ts` | J3, J5 | 1.4.1, 2.4.7, 3.3.4 | `e2e-F-07-01` planned (surface: `interactions.spec.ts:174`) | live-partial |
| VOY-UIUX-F-07-02 | Provisioning Studio (eval-gated activation) | 07 §11 | wizard (spec-only) | J3 | 1.4.1, 4.1.3, 2.4.7 | `e2e-F-07-02` planned | spec-only |
| VOY-UIUX-F-07-03 | Grant Studio with effective-permission simulator | 07 §11 | permission lattice (spec-only) | J3 | 4.1.2, 1.4.3, 2.4.7 | `e2e-F-07-03` planned | spec-only |
| VOY-UIUX-F-07-04 | Tools tab: governed 80-tool catalog, risk classes | 07 §11 | tool toggles (spec-only) | J3 | 1.4.1, 4.1.2 | `e2e-F-07-04` planned | spec-only |
| VOY-UIUX-F-07-05 | Approvals consumption (single-rejection, batch rules) | 07 §11 | `view-approvals.ts` | J3, J2 | 2.1.1, 4.1.2 | `e2e-F-07-05` planned | live |
| VOY-UIUX-F-07-06 | MCP Playground bound to real gateway | 07 §11 | `view-mcp.ts` (dead endpoints, §5) | J3 | 4.1.2, 3.3.1 | `e2e-F-07-06` planned | live-partial |
| VOY-UIUX-F-07-07 | Capsules + UPTP marketplace (install = grant request) | 07 §11 | `view-capsules.ts` registry | J3 | 3.3.4, 4.1.2 | `e2e-F-07-07` planned | spec-only |

### 2.10 `screens/08-ml-evals.md`

| ID | Statement (≤12 words) | Screen/§ | Component | Flows | WCAG SC | Test slot | Status |
|---|---|---|---|---|---|---|---|
| VOY-UIUX-F-08-01 | Model Serving: lifecycle, endpoints, rollback | 08 §11 | `view-models.ts` | J3 | 1.4.1, 2.4.7, 4.1.2 | `e2e-F-08-01` planned (surface: `interactions.spec.ts:254`) | live |
| VOY-UIUX-F-08-02 | Feature Store: entity query + group statistics | 08 §11 | `view-features.ts` | J3 | 2.4.6, 4.1.3 | `e2e-F-08-02` planned | live |
| VOY-UIUX-F-08-03 | CRUCIBLE suites/cases/evaluators (eval gate) | 08 §11 | eval surfaces (spec-only UI) | J3 | 1.4.1, 4.1.2/4.1.3 | `e2e-F-08-03` planned | spec-only |
| VOY-UIUX-F-08-04 | Runs + compare/diff (regressions first) | 08 §11 | compare composition (spec-only) | J3 | 1.4.1, 4.1.3, 2.4.6 | `e2e-F-08-04` planned | spec-only |
| VOY-UIUX-F-08-05 | Agent Scorecards: trust, drift, taxonomy | 08 §11 | scorecard screen (spec-only) | J3, J5 | 2.4.6, 1.4.1 | `e2e-F-08-05` planned | spec-only |

### 2.11 `screens/09-governance-lineage.md`

| ID | Statement (≤12 words) | Screen/§ | Component | Flows | WCAG SC | Test slot | Status |
|---|---|---|---|---|---|---|---|
| VOY-UIUX-F-09-01 | Governance Hub: policies, RLS, masking, quotas | 09 §1 | `view-governance.ts` | J2 | 1.4.1, 2.4.7, 4.1.2, 1.4.3 | `e2e-F-09-01` planned (surface: `interactions.spec.ts:138`) | live-partial |
| VOY-UIUX-F-09-02 | Audit Explorer: server rows, filters, drawer | 09 §2 | `view-audit.ts` | J2, J5 | 1.4.1, 2.4.6, 4.1.3 | `e2e-F-09-02` planned | live-partial |
| VOY-UIUX-F-09-03 | Lineage Graph Ops Console (33 color modes, impact) | 09 §3 | `voyant-graph-view.ts` | J8 | 1.4.1, 4.1.3, 2.1.1, 1.4.4 | `e2e-F-09-03` planned (surface: `interactions.spec.ts:161`) | live |
| VOY-UIUX-F-09-04 | Sovereignty Console: DSR/ARCO, erasure workflow, transfers | 09 §4 | sovereignty stepper (spec-only) | J5 | 2.4.6, 3.3.1, 4.1.2 | `e2e-F-09-04` planned | spec-only |
| VOY-UIUX-F-09-05 | Provenance/Source Ledger: badges + derivation chains | 09 §5 | provenance badges (spec-only) | J8 | 1.4.1, 4.1.3, 2.4.6 | `e2e-F-09-05` planned | spec-only |

### 2.12 `screens/10-streaming-alerting.md`

| ID | Statement (≤12 words) | Screen/§ | Component | Flows | WCAG SC | Test slot | Status |
|---|---|---|---|---|---|---|---|
| VOY-UIUX-F-10-01 | Streaming Ops: cluster health, jobs, submit/cancel | 10 §1 | `view-streaming.ts` | J5 | 1.4.1, 4.1.2, 1.4.3 | `e2e-F-10-01` planned (surface: `interactions.spec.ts:412`) | live |
| VOY-UIUX-F-10-02 | Streams, Consumers & Lag + Kafka mTLS posture | 10 §2 | topics surface (spec-only) | J5 | 2.4.6, 4.1.3 | `e2e-F-10-02` planned | spec-only |
| VOY-UIUX-F-10-03 | Alert Rules CRUD + evaluate-now | 10 §3 | `view-alerting.ts` | J5 | 1.4.1, 3.3.1, 4.1.2 | `e2e-F-10-03` planned | live-partial |
| VOY-UIUX-F-10-04 | Notifications Center + webhooks (secrets never shown) | 10 §4 | notifications route | J5 | 1.4.1, 4.1.2, 1.4.3 | `e2e-F-10-04` planned (surface: `interactions.spec.ts:325`) | live |

### 2.13 `screens/11-workspaces-dashboards.md`

| ID | Statement (≤12 words) | Screen/§ | Component | Flows | WCAG SC | Test slot | Status |
|---|---|---|---|---|---|---|---|
| VOY-UIUX-F-11-01 | Workspaces: members, assets, comments, activity | 11 §1 | `view-workspaces.ts` | J2 | 1.4.1, 2.4.6, 4.1.2 | `e2e-F-11-01` planned (surface: `interactions.spec.ts:302`) | live |
| VOY-UIUX-F-11-02 | Dashboards Builder: 12-col grid, widgets, publish | 11 §2 | `view-dashboards-editor.ts` | J8 | 1.4.1, 4.1.2, 2.1.1 | `e2e-F-11-02` planned (surface: `interactions.spec.ts:397`) | live-partial |
| VOY-UIUX-F-11-03 | Widget Library (10 widgets, Workshop parity) | 11 §3 | widget palette (spec-only M3) | J8, J2 | 2.1.1, 4.1.2, 1.4.1 | `e2e-F-11-03` planned | spec-only |

### 2.14 `screens/12-admin-settings.md` (declares `VOY-UIUX-F-12-01…-12`; **no per-ID statements issued**)

| ID | Statement (≤12 words) | Screen/§ | Component | Flows | WCAG SC | Test slot | Status |
|---|---|---|---|---|---|---|---|
| VOY-UIUX-F-12-01…-12 | not issued (12 IDs reserved at `12 §ID scheme`; behavior of record = `AC-12-001…-012`, §13) | 12 §ID scheme | `view-settings.ts`, `view-tenants.ts`, `view-models.ts` | J3 | 1.4.1, 1.4.3, 2.1.1/2.1.2, 3.3.1/3.3.2/3.3.3, 1.3.5, 4.1.3, 2.4.6 | `e2e-F-12-*` planned (surface: `smoke.spec.ts:41`) | un-issued ×12 |

### 2.15 `screens/13-auth-permissions.md`

| ID | Statement (≤12 words) | Screen/§ | Component | Flows | WCAG SC | Test slot | Status |
|---|---|---|---|---|---|---|---|
| VOY-UIUX-F-13-01 | `Sign In` submit with busy state | 13 §13.1 | `view-login.ts:32-53` | J3 | 3.3.1, 4.1.2/4.1.3 | `e2e-F-13-01` planned (real: `smoke.spec.ts:69`, `interactions.spec.ts:347`) | live |
| VOY-UIUX-F-13-02 | Error banner `role=alert` with server reason | 13 §13.1 | login error banner | J3 | 3.3.1, 4.1.3 | `e2e-F-13-02` planned | live |
| VOY-UIUX-F-13-03 | Agent credential mode toggle (client-credentials) | 13 §13.1 | login form toggle | J3 | 1.3.5, 3.3.2 | `e2e-F-13-03` planned | spec-only |
| VOY-UIUX-F-13-04 | Forgot/SSO redirect defers to Keycloak realm | 13 §13.1 | login link | J3 | 2.4.4 | `e2e-F-13-04` planned | spec-only |
| VOY-UIUX-F-13-05 | Marking checkboxes: held only; unknown never granted | 13 §13.2 | scoped-session console | J3, J5 | 1.4.1, 4.1.2 | `e2e-F-13-05` planned | spec-only |
| VOY-UIUX-F-13-06 | `Preview delta` of tools under candidate markings | 13 §13.2 | tool preview table | J3 | 4.1.2, 2.4.6 | `e2e-F-13-06` planned | spec-only |
| VOY-UIUX-F-13-07 | Scoped session start/end controls | 13 §13.2 | session console | J5 | 4.1.3 | `e2e-F-13-07` planned | spec-only |
| VOY-UIUX-F-13-08 | Tenants table from `GET /admin/tenants` | 13 §13.3 | `view-tenants.ts` | J3 | 2.4.6, 4.1.2 | `e2e-F-13-08` planned | live |
| VOY-UIUX-F-13-09 | User rows CRUD (Keycloak admin today) | 13 §13.3 | user table (spec-only) | J3 | 4.1.2 | `e2e-F-13-09` planned | spec-only |
| VOY-UIUX-F-13-10 | Principal picker: human or agent subject | 13 §13.4 | check-access panel | J5 | 4.1.2 | `e2e-F-13-10` planned | spec-only |
| VOY-UIUX-F-13-11 | `Check` returns ordered AEGIS layer verdicts | 13 §13.4 | check-access panel | J5 | 4.1.2, 2.4.6 | `e2e-F-13-11` planned | spec-only |
| VOY-UIUX-F-13-12 | `Export trace` as receipt attachment | 13 §13.4 | trace export | J5 | 2.1.1 | `e2e-F-13-12` planned | spec-only |
| VOY-UIUX-F-13-13 | Shell binding chip: bound vs MISMATCH states | 13 §13.4 | binding chip | J5 | 1.4.1, 4.1.2 | `e2e-F-13-13` planned | live-partial |

### 2.16 `screens/14-approvals-inbox.md`

| ID | Statement (≤12 words) | Screen/§ | Component | Flows | WCAG SC | Test slot | Status |
|---|---|---|---|---|---|---|---|
| VOY-UIUX-F-14-01 | `Approve` persists with reason; item exits queue | 14 §5 | `view-approvals.ts:133-135` | J2 | 2.1.1, 4.1.2 | `e2e-F-14-01` planned | live |
| VOY-UIUX-F-14-02 | `Reject` requires reason; audited rejection receipt | 14 §5 | reject dialog | J2 | 3.3.1, 4.1.3 | `e2e-F-14-02` planned | live |
| VOY-UIUX-F-14-03 | `Amend` returns item re-queued with full trace | 14 §5 | amend control | J2 | 3.3.1 | `e2e-F-14-03` planned | spec-only |
| VOY-UIUX-F-14-04 | `Request changes` comment-only amend variant | 14 §5 | comment box | J2 | 3.3.3 | `e2e-F-14-04` planned | spec-only |
| VOY-UIUX-F-14-05 | `View policy trace` renders ordered AEGIS verdicts | 14 §5 | policy trace `<ol>` | J2 | 4.1.2, 1.4.1 | `e2e-F-14-05` planned | spec-only |
| VOY-UIUX-F-14-06 | `Preview blast radius` from impact + counts | 14 §5 | blast radius panel | J2 | 2.4.6 | `e2e-F-14-06` planned | spec-only |
| VOY-UIUX-F-14-07 | Diff preview from `ActionExecution` or grant simulation | 14 §5 | diff panel | J2 | 1.4.1, 2.4.6 | `e2e-F-14-07` planned | spec-only |
| VOY-UIUX-F-14-08 | `Create Rule` modal (shipped fields) | 14 §5 | `view-approvals.ts:159-176` | J2 | 3.3.2, 4.1.2 | `e2e-F-14-08` planned | live |
| VOY-UIUX-F-14-09 | Create auto-allow rule from this pattern | 14 §5 | conditions builder | J2 | 3.3.1 | `e2e-F-14-09` planned | spec-only |
| VOY-UIUX-F-14-10 | Batch select + bulk approve (quorum-aware) | 14 §5 | queue selection | J2 | 2.1.1, 4.1.2 | `e2e-F-14-10` planned | spec-only |
| VOY-UIUX-F-14-11 | Destructive delete: typed confirm + cascade preview | 14 §5 | delete dialog | J5 | 3.3.4 | `e2e-F-14-11` planned | spec-only |

### 2.17 `screens/15-receipts-ledger.md`

| ID | Statement (≤12 words) | Screen/§ | Component | Flows | WCAG SC | Test slot | Status |
|---|---|---|---|---|---|---|---|
| VOY-UIUX-F-15-01 | Ledger filters over `/admin/audit` params | 15 §5 | filter bar | J2, J5 | 2.4.6, 4.1.2 | `e2e-F-15-01` planned | live-partial |
| VOY-UIUX-F-15-02 | Timeline row opens composed receipt drawer | 15 §5 | receipt drawer | J2 | 2.4.3, 4.1.2 | `e2e-F-15-02` planned | spec-only |
| VOY-UIUX-F-15-03 | `Undo single` writes inverse receipt; original untouched | 15 §5 | undo action | J2 | 3.3.4, 4.1.3 | `e2e-F-15-03` planned | spec-only |
| VOY-UIUX-F-15-04 | `Undo cascade` with oldest-first per-step preview | 15 §5 | cascade preview | J2 | 3.3.4, 2.4.6 | `e2e-F-15-04` planned | spec-only |
| VOY-UIUX-F-15-05 | `Amend instead` conflict exit via approvals Amend | 15 §5 | conflict banner | J2 | 4.1.3, 3.3.1 | `e2e-F-15-05` planned | spec-only |
| VOY-UIUX-F-15-06 | `Force with approval` queues destructive decision | 15 §5 | force action | J2, J5 | 3.3.4 | `e2e-F-15-06` planned | spec-only |
| VOY-UIUX-F-15-07 | `Export` evidence pack (receipt + trace + lineage) | 15 §5 | export action | J5 | 2.1.1 | `e2e-F-15-07` planned | spec-only |
| VOY-UIUX-F-15-08 | `Open lineage graph` from receipt | 15 §5 | `GET /lineage/{urn}/graph` link | J2 | 2.4.4 | `e2e-F-15-08` planned | live |
| VOY-UIUX-F-15-09 | `Verify integrity` for snapshot-backed receipts | 15 §5 | verify action | J5 | 4.1.3 | `e2e-F-15-09` planned | spec-only |
| VOY-UIUX-F-15-10 | Outcome filter "reverted" over undone executions | 15 §5 | filter chip | J2 | 4.1.2 | `e2e-F-15-10` planned | spec-only |

## 3. AC index (IDs per file, one-line purpose — full text stays in the owning file)

| File § | AC ID | Purpose (≤12 words) |
|---|---|---|
| 00 §13 | AC-00-001 | All 26 routes reachable and deep-link cold-loadable |
| 00 §13 | AC-00-002 | Tenant mismatch → hard denial with reason + request id |
| 00 §13 | AC-00-003 | Policy outage → fail-closed banner; writes disabled |
| 00 §13 | AC-00-004 | ⌘K palette; Freeze command always reaches typed confirmation |
| 00 §13 | AC-00-005 | `?`/Escape/⌘1–⌘5 match `keyboard.ts` exactly |
| 00 §13 | AC-00-006 | Rail tool list equals gateway list exactly |
| 00 §13 | AC-00-007 | Shell actions audited within 1 request |
| 00 §13 | AC-00-008 | Themes token-only; zero raw hex (`check_design_tokens`) |
| 00 §13 | AC-00-009 | Keyboard-only walkthrough with visible focus throughout |
| 00 §13 | AC-00-010 | ES-EC no overflow; IDs truncate middle with copy |
| 00 §13 | AC-00-011 | Offline timestamps last sync; writes queue, zero silent retries |
| 00 §13 | AC-00-012 | Agent never renders Freeze/settings affordances as own actions |
| 01 §13 | AC-01-001 | Fleet feed per agent×session matches metrics API |
| 01 §13 | AC-01-002 | Freeze typed-confirmed; tool calls stop; receipts marked frozen |
| 01 §13 | AC-01-003 | Global Freeze is one server-side transaction (close G4) |
| 01 §13 | AC-01-004 | Per-agent freeze = suspend API; lift-freeze reason audited |
| 01 §13 | AC-01-005 | Replay in order, never re-executes; keyboard scrubber |
| 01 §13 | AC-01-006 | Context panel shows captured window; secrets redacted |
| 01 §13 | AC-01-007 | Session snapshot immutable; survives agent archive/delete |
| 01 §13 | AC-01-008 | Evidence pack: audit+lineage+receipts+snapshots+hash manifest |
| 01 §13 | AC-01-009 | Kill session shows cascade preview + typed confirmation |
| 01 §13 | AC-01-010 | Denied states hide destructive affordances; reason + request id |
| 01 §13 | AC-01-011 | Outage: degraded banner, controls disabled, replay read-only |
| 01 §13 | AC-01-012 | Agent cannot freeze/snapshot/kill/export for itself (API-enforced) |
| 01 §13 | AC-01-013 | Partial metric streams badged; excluded from totals |
| 01 §13 | AC-01-014 | One-click controls keyboard-reachable and confirmable |
| 01 §13 | AC-01-015 | Actions audited with actor, tenant, target id |
| 02 §13 | AC-02-001 | Buttons map 1:1 to verified endpoints; shipped view behavior |
| 02 §13 | AC-02-002 | Failed sync: "aborted — no rows written", never partial success |
| 02 §13 | AC-02-003 | Dataset history lists runs, logs, receipt ids |
| 02 §13 | AC-02-004 | Ingestion creates lineage + arms health check |
| 02 §13 | AC-02-005 | Credential binding human-only; agent calls denied server-side |
| 02 §13 | AC-02-006 | Secrets never in agent context, audit, telemetry |
| 02 §13 | AC-02-007 | Connector review: diff + blast radius + lineage + trace |
| 02 §13 | AC-02-008 | Typed `DELETE <source_id>`; cancel leaves state unchanged |
| 02 §13 | AC-02-009 | Denied shows reason + request id; secrets form hidden |
| 02 §13 | AC-02-010 | Outage disables create/run/register; fail-closed banner |
| 02 §13 | AC-02-011 | Compare/Time Travel ship complete or are marked spec-only |
| 02 §13 | AC-02-012 | Agents cannot set schema-change `ignore`; warn/block only |
| 02 §13 | AC-02-013 | Governed actions audited within 1 request |
| 02 §13 | AC-02-014 | Keyboard-only walkthrough incl. connector draft→bind→register path |
| 03 §03-1 | AC-03-001 | Run returns columns/rows/truncated; row count + timing rendered |
| 03 §03-1 | AC-03-002 | Saved query persists and reloads with active id |
| 03 §03-1 | AC-03-003 | 403 renders hard denial card, never empty result |
| 03 §03-1 | AC-03-004 | Policy outage disables Run; fail-closed banner |
| 03 §03-1 | AC-03-005 | Agent-proposed SQL restated in buffer before execution |
| 03 §03-2 | AC-03-006 | Hybrid results render score + type + provenance |
| 03 §03-2 | AC-03-007 | Indexed doc retrievable by id |
| 03 §03-2 | AC-03-008 | Masked rows expose `Request access`, never raw payload |
| 03 §03-2 | AC-03-009 | Unreachable sources render partial-data strip |
| 03 §03-3 | AC-03-010 | Saved exploration re-runs with identical filters |
| 03 §03-3 | AC-03-011 | Diff counts (only-A/only-B/both) match sets |
| 03 §03-3 | AC-03-012 | Agent-drafted exploration never shared without human approval |
| 03 §03-4 | AC-03-013 | Pivot resolves linked objects within scope |
| 03 §03-4 | AC-03-014 | Pasted URL restores query, mode, selection exactly |
| 03 §03-4 | AC-03-015 | Recipient without access sees masked view + Request access |
| 04 §04-1 | AC-04-001 | All five modes share one selection context |
| 04 §04-1 | AC-04-002 | Filter builder narrows rows without reload |
| 04 §04-1 | AC-04-003 | Non-writer sees 403 card; no optimistic row |
| 04 §04-1 | AC-04-004 | Export hands off with current tenant + version |
| 04 §04-2 | AC-04-005 | Full and Panel render identical property data |
| 04 §04-2 | AC-04-006 | Action receipt carries before/after + policy trace |
| 04 §04-2 | AC-04-007 | Undo blocked-with-explanation when later edit depends on it |
| 04 §04-2 | AC-04-008 | Policy-requiring action queues approval before execution |
| 04 §04-3 | AC-04-009 | Export returns attachment with requested format + version |
| 04 §04-3 | AC-04-010 | Merge reflects in branch list; bumps version |
| 04 §04-3 | AC-04-011 | Released manifest immutable; later changes 4xx |
| 04 §04-4 | AC-04-012 | No tool call before plan approval (or auto-allow) |
| 04 §04-4 | AC-04-013 | Every candidate shows evidence badge with resolvable link |
| 04 §04-4 | AC-04-014 | Per-element verdicts persist and are reversible pre-promotion |
| 04 §04-4 | AC-04-015 | Partial results banner; fail-closed on permission errors |
| 04 §04-4 | AC-04-016 | Cost cap pauses at step boundary for approval |
| 04 §04-5 | AC-04-017 | Split diff shows accepted AND rejected with evidence |
| 04 §04-5 | AC-04-018 | Conflicting elements block promote until resolved |
| 04 §04-5 | AC-04-019 | Promote yields merge + semver + manifest + ODL + receipt |
| 04 §04-5 | AC-04-020 | Rejected candidates remain queryable in expedition record |
| 05 §05-1 | AC-05-001 | Saved DAG reloads identical steps, edges, order |
| 05 §05-1 | AC-05-002 | Validation output matches `DAGValidationOut` exactly |
| 05 §05-1 | AC-05-003 | Invalid DAG import rejected 400 with validator message |
| 05 §05-1 | AC-05-004 | Missing `write:pipelines` → hard 403; canvas read-only |
| 05 §05-1 | AC-05-005 | Agent-drafted steps stay unsaved draft; human Save required |
| 05 §05-2 | AC-05-006 | Run detail shows pinned snapshot + git/spec hashes |
| 05 §05-2 | AC-05-007 | Resume replays original bindings; hash equality asserted |
| 05 §05-2 | AC-05-008 | Backfill runs point `backfill_of` at parent run |
| 05 §05-2 | AC-05-009 | Artifacts download for permitted roles only |
| 05 §05-3 | AC-05-010 | Proposal shows split diff + checks before merge enabled |
| 05 §05-3 | AC-05-011 | FAIL expectations or conflicts disable Merge |
| 05 §05-3 | AC-05-012 | Merge fast-forward only; non-FF shows rebase card |
| 05 §05-3 | AC-05-013 | Rejection audited; branch remains inspectable |
| 05 §05-3 | AC-05-014 | Dataset branch exposes no Merge affordance |
| 05 §05-4 | AC-05-015 | Expectation persists with type/severity/target + last verdict |
| 05 §05-4 | AC-05-016 | Evaluation renders pass/fail/not-evaluated distinctly |
| 05 §05-4 | AC-05-017 | FAIL disables merge/build until resolved or downgraded |
| 05 §05-4 | AC-05-018 | Agent-drafted expectations never auto-activate |
| 06 §14 | AC-06-001 | Job rows link step audit; failed step shows error inline |
| 06 §14 | AC-06-002 | Invalid template cannot run; +New Run disabled with reason |
| 06 §14 | AC-06-003 | Builder JSON round-trips Import JSON (shipped fields only) |
| 06 §14 | AC-06-004 | Cancel flips row to cancelled + audit within one refresh |
| 06 §14 | AC-06-005 | Tenant mismatch → hard 403 card; no empty lists |
| 06 §14 | AC-06-006 | Outage: degraded banner, run creation blocked, no optimism |
| 06 §14 | AC-06-007 | Secrets never rendered in any state |
| 06 §14 | AC-06-008 | Agent-drafted schedules/exports pending-approval until human decision |
| 06 §14 | AC-06-009 | WS drop → Offline badge; mutations disabled; steps preserved |
| 07 §14 | AC-07-001 | Tool discovery renders exactly gateway list; denied never shown |
| 07 §14 | AC-07-002 | Grant changes audited within 1 request; receipt matches |
| 07 §14 | AC-07-003 | Agent never approves own grant/activation; API refuses |
| 07 §14 | AC-07-004 | Outage: degraded banner, mutations disabled, DENY+audit |
| 07 §14 | AC-07-005 | Delete/archive: cascade preview + typed confirm; receipts persist |
| 07 §14 | AC-07-006 | Activation blocked until CRUCIBLE suites pass |
| 07 §14 | AC-07-007 | Break-glass grants: expiry clock, reason, mandatory review |
| 07 §14 | AC-07-008 | Simulator diff equals governance evaluate/check endpoints |
| 07 §14 | AC-07-009 | Capsule install grants pending-approval; uninstall revokes them |
| 07 §14 | AC-07-010 | Secrets never appear, incl. policy traces and rail proposals |
| 08 §14 | AC-08-001 | Run matrix renders exactly metrics rows with explicit verdict |
| 08 §14 | AC-08-002 | Judge reasoning in drawer; unreachable judge = not-evaluated |
| 08 §14 | AC-08-003 | Compare lists regressions first; expected-vs-actual; flags mutations |
| 08 §14 | AC-08-004 | Cross-tenant access renders denial/404, never others' data |
| 08 §14 | AC-08-005 | Deployment pending-approval; rollback keeps history |
| 08 §14 | AC-08-006 | Feature stats/lookup timestamped; per-feature errors shown |
| 08 §14 | AC-08-007 | Scorecard: eval history, taxonomy, drift, human trust ratings |
| 08 §14 | AC-08-008 | Score provenance complete; two eval systems labeled distinctly |
| 08 §14 | AC-08-009 | Outage disables gated actions; no optimistic pass status |
| 09 §1 | AC-09-001 | Lattice shows exactly the API-returned policies |
| 09 §1 | AC-09-002 | Outage → degraded banner + DENY chips; no optimistic rows |
| 09 §1 | AC-09-003 | Writes audited within 1 request; toast cites audit action |
| 09 §1 | AC-09-004 | Simulate returns verdict with policy reference + reason |
| 09 §1 | AC-09-005 | Quota tier change blocked for non-admins; affordance hidden |
| 09 §2 | AC-09-006 | Rows are server `AuditLogItem`; no derived truth claims |
| 09 §2 | AC-09-007 | Filters map exactly to the five live query params |
| 09 §2 | AC-09-008 | Empty result always renders the freshness note |
| 09 §2 | AC-09-009 | Drawer shows raw JSON + resolving deep links |
| 09 §3 | AC-09-010 | Nodes/edges map 1:1 to graph API output |
| 09 §3 | AC-09-011 | 33 color modes reachable; each announced non-visually |
| 09 §3 | AC-09-012 | Impact counts rendered exactly as returned |
| 09 §3 | AC-09-013 | DataHub down → computed graph renders with degraded chip |
| 09 §4 | AC-09-014 | Erasure calls only verified endpoints; real workflow_id surfaced |
| 09 §4 | AC-09-015 | No "erased" claim before workflow report/certificate |
| 09 §4 | AC-09-016 | Agents cannot start erasure; affordance hidden; API denies |
| 09 §4 | AC-09-017 | Every DSR state change audited |
| 09 §5 | AC-09-018 | No figure without resolvable badge or `unsourced` label |
| 09 §5 | AC-09-019 | Badge resolves to one source record + query + chain |
| 09 §5 | AC-09-020 | Masked/denied evidence renders redacted — never fabricated |
| 09 §5 | AC-09-021 | Derivation chain equals `/lineage` traversal for the node |
| 10 §1 | AC-10-001 | Jobs table renders exactly `/streaming/jobs` payload |
| 10 §1 | AC-10-002 | Cluster unreachable → degraded banner + disabled writes |
| 10 §1 | AC-10-003 | Submit/cancel/savepoint audited; toast cites audit action |
| 10 §1 | AC-10-004 | Agent destructive actions need approval; `pending` until resolved |
| 10 §2 | AC-10-005 | Lag from API with as-of timestamp; `unknown` never zero |
| 10 §2 | AC-10-006 | mTLS card reports listeners as configured; divergence visible |
| 10 §2 | AC-10-007 | No topic/consumer destructive control exists in UI |
| 10 §3 | AC-10-008 | Rule CRUD on verified endpoints; live model values only |
| 10 §3 | AC-10-009 | Metric outage → stale markers, no greenwash, no auto-silence |
| 10 §3 | AC-10-010 | Evaluate now reflects server decision; never simulated |
| 10 §3 | AC-10-011 | Agent rule proposals need human approval before `active` |
| 10 §4 | AC-10-012 | Rows bind to real notification/delivery records |
| 10 §4 | AC-10-013 | Acknowledge/read/delete verified; optimistic rollback on non-2xx |
| 10 §4 | AC-10-014 | HMAC secrets never rendered, echoed, or exportable |
| 10 §4 | AC-10-015 | Empty inbox shows freshness note |
| 11 §1 | AC-11-001 | Rows/assets/comments exactly as API returned |
| 11 §1 | AC-11-002 | Role affordances match §1.7 and enforced server-side |
| 11 §1 | AC-11-003 | Degraded store → `unknown` stats, never zeros |
| 11 §1 | AC-11-004 | Agent writes require approval and are audited |
| 11 §2 | AC-11-005 | Widgets bind to real `/dashboards` records |
| 11 §2 | AC-11-006 | Publish/archive only via `PUT /dashboards/{id}` |
| 11 §2 | AC-11-007 | Missing export route surfaces honest "export unavailable" |
| 11 §2 | AC-11-008 | Auto-refresh polls with stated interval when WS route absent |
| 11 §3 | AC-11-009 | Library exposes exactly 10 widgets; escape-hatch distinct |
| 11 §3 | AC-11-010 | Widget config matches its §3.2 row; no undocumented fields |
| 11 §3 | AC-11-011 | Action Form writes traverse `/approvals` + governed actions |
| 11 §3 | AC-11-012 | Figure widgets render `unsourced`/`redacted` per F-09-05 contract |
| 11 §3 | AC-11-013 | Keyboard insertion/configuration equals drag-drop result |
| 12 §13 | AC-12-001 | Settings edit/save/cancel bind to verified settings endpoints |
| 12 §13 | AC-12-002 | Tenancy panel renders tenant fields + quota meters |
| 12 §13 | AC-12-003 | Tier change audited with before/after within 1 request |
| 12 §13 | AC-12-004 | Model routing shows active model + real metrics/prices |
| 12 §13 | AC-12-005 | Test-provider failure verbatim; success never logs `api_key` |
| 12 §13 | AC-12-006 | `api_key` fields admin-human only; excluded from agent payloads |
| 12 §13 | AC-12-007 | Denied shows reason + request id; admin controls hidden |
| 12 §13 | AC-12-008 | Outage disables writes; fail-closed banner; DENY+audit |
| 12 §13 | AC-12-009 | Conflict renders before/after diff; `Overwrite` + reason |
| 12 §13 | AC-12-010 | Spend charts labeled spec-only until G8; estimates ≠ measured |
| 12 §13 | AC-12-011 | Budget alarms map to alerting rules; agent mute denied |
| 12 §13 | AC-12-012 | Keyboard-only walkthrough; every step focus-visible |
| 13 §14 | AC-13-001 | Login stores tokens as shipped; failure in assertive region |
| 13 §14 | AC-13-002 | Tenant mismatch → hard 403 state, never empty list |
| 13 §14 | AC-13-003 | Check-access ordered layer trace; deny-overrides effect |
| 13 §14 | AC-13-004 | No unknown marking granted; preview equals tools/list set |
| 13 §14 | AC-13-005 | Tenant admin renders six fields; 403 hard state |
| 13 §14 | AC-13-006 | Keycloak outage message + retry; no dev fallback |
| 13 §14 | AC-13-007 | Secret settings never editable or revealed |
| 13 §14 | AC-13-008 | Exported traces carry verbatim deny reasons; export auditable |
| 14 §14 | AC-14-001 | Approve/Reject persist; item → History with approver + reason |
| 14 §14 | AC-14-002 | Decision surfaces render diff/blast/lineage/trace with fallbacks |
| 14 §14 | AC-14-003 | Agent never self-approves; UI hides; API refuses (guard absent) |
| 14 §14 | AC-14-004 | Policy down: degraded banner, Approve disabled, no optimism |
| 14 §14 | AC-14-005 | Amend re-enqueues with trace continuity (spec-only) |
| 14 §14 | AC-14-006 | Auto-allow rule writes conditions; matches pre-approved, in History |
| 14 §14 | AC-14-007 | Destructive delete: typed confirm + cascade preview + receipts retained |
| 14 §14 | AC-14-008 | Concurrent double-decision → 400 conflict card; no double-exec |
| 14 §14 | AC-14-009 | Full triage keyboard-only; input method telemetry per decision |
| 15 §14 | AC-15-001 | Receipt rows show before/after, policy, lineage (or "not recorded") |
| 15 §14 | AC-15-002 | Delete cascades keep receipts; ledger shows full history |
| 15 §14 | AC-15-003 | Undo writes inverse receipt; original untouched; flips exactly once |
| 15 §14 | AC-15-004 | Undo offered only when undoable + rules cover fields |
| 15 §14 | AC-15-005 | Cascade preview oldest-first; per-step inverses; own receipt each |
| 15 §14 | AC-15-006 | Undo blocked on later-edit collisions; Amend/Force only exits |
| 15 §14 | AC-15-007 | Policy down ⇒ receipts marked; undo disabled; ledger readable |
| 15 §14 | AC-15-008 | Ledger searches themselves audited (`audit.query`) |
| 15 §14 | AC-15-009 | Filters map 1:1 to audit params + deep-link URL |
| 15 §14 | AC-15-010 | Export = J5 evidence pack; export lands as receipt |
| 09-AGENTIC-ADMIN §9 | AC-AG-001 | Grant change audited within 1 request; UI receipt matches |
| 09-AGENTIC-ADMIN §9 | AC-AG-002 | Agent delete: grants revoked, sessions killed atomically; receipts persist |
| 09-AGENTIC-ADMIN §9 | AC-AG-003 | Agent can never approve its own grant (required fix) |
| 09-AGENTIC-ADMIN §9 | AC-AG-004 | Discovery returns only permitted tools (shipped in gateway) |
| 09-AGENTIC-ADMIN §9 | AC-AG-005 | Policy-store outage: degraded banner + DENY + audit (shipped) |
| 09-AGENTIC-ADMIN §9 | AC-AG-006 | Amend supported; full trace on re-entry (no endpoint) |
| 09-AGENTIC-ADMIN §9 | AC-AG-007 | Multi-approver quorum; not presented as functional until enforced |

## 4. Coverage summary

### 4.1 Counts per screen (requirement IDs issued vs reserved; ACs; spec-only share of F rows)

| Screen file | F IDs issued | F IDs reserved/un-issued | ACs | spec-only share of issued F rows |
|---|---|---|---|---|
| 00-shell-navigation | 5 | 7 | 12 | 5/5 (100%) |
| 01-mission-control | 0 | 16 | 15 | n/a (all un-issued) |
| 02-sources-jobs | 0 | 14 | 14 | n/a (all un-issued) |
| 03-sql-search | 4 | 0 | 15 | 1/4 (25%) |
| 04-ontology | 5 | 0 | 20 | 2/5 (40%) |
| 05-pipelines-versioning | 4 | 0 | 18 | 2/4 (50%) |
| 06-scraper | 6 | 0 | 9 | 2/6 (33%) |
| 07-agents-mcp-capsules | 7 | 0 | 10 | 4/7 (57%) |
| 08-ml-evals | 5 | 0 | 9 | 3/5 (60%) |
| 09-governance-lineage | 5 | 0 | 21 | 2/5 (40%) |
| 10-streaming-alerting | 4 | 0 | 15 | 1/4 (25%) |
| 11-workspaces-dashboards | 3 | 0 | 13 | 1/3 (33%) |
| 12-admin-settings | 0 | 12 | 12 | n/a (all un-issued) |
| 13-auth-permissions | 13 | 0 | 8 | 9/13 (69%) |
| 14-approvals-inbox | 11 | 0 | 9 | 8/11 (73%) |
| 15-receipts-ledger | 10 | 0 | 10 | 9/10 (90%) |
| **Totals** | **82** | **49** | **210** (+7 `AC-AG-*` = **217**) | **51/82 (62%)** |

Global registries traced: **N-01…14 (14) · U-01…07 (7) · A-01…10 (10) · P-01…06 (6) · AG-001…007 (7) = 44**. Total requirement IDs traced: **175**.

### 4.2 Quality requirements (VOY-UIUX-N) → metric → threshold → owner

| ID | Metric (`02 §5` measure) | Threshold | Owner |
|---|---|---|---|
| N-01 | screens with complete 9-state matrix | 100% of 26 routes + spec screens | `02 §5` registry |
| N-02 | UI↔API verdict divergences | 0 in e2e contract tests | `02 §5` registry |
| N-03 | mission-step coverage J1–J8 | trace matrix `06` complete | `02 §5` registry |
| N-04 | p95 first-meaningful-render / route switch | ≤2.0 s (4G) / ≤300 ms | `02 §5` registry |
| N-05 | table rows / graph nodes rendered | ≥100 000 / ≥10 000 | `02 §5` registry |
| N-06 | browser projects passing | Chromium/Firefox/Safari current-1 | `02 §5` registry |
| N-07 | U-01…U-07 usability metrics | per `02 §4` targets | `02 §5` registry |
| N-08 | raw color literals outside token set | 0 (`check_design_tokens` PASS) | `02 §5` registry |
| N-09 | fabricated-data renders during outage simulation | 0 (fail-closed only) | `02 §5` registry |
| N-10 | writes with undo handle or receipt | 100% | `02 §5` registry |
| N-11 | secrets visible in UI/agent context | 0 | `02 §5` registry |
| N-12 | actions audited with actor | 100% | `02 §5` registry |
| N-13 | component/`data-testid` contract breakages | 0 (contract tests) | `02 §5` registry |
| N-14 | themes × breakpoints from one token set | 2 × 3 | `02 §5` registry |

### 4.3 Unimplemented-gaps register (cross-referenced to each screen's gap register)

| # | Gap (verified in source) | Source § | Blocks / links |
|---|---|---|---|
| G-01 | Self-approval API guard absent (`requester_id == approver_id` unchecked) | `09 §9` AC-AG-003 · `14 §14 gap (a)` · `15 §14 (f)` | AG-003, AC-14-003, AC-07-003, AC-01-012 |
| G-02 | Delete-cascade contract (grants+sessions atomic) not proven in code | `09 §9` AC-AG-002 | AG-002, AC-07-005, AC-15-002, AC-14-007 |
| G-03 | Undo scope: per-action, in-process only — no HTTP/MCP route, no cascade, no conflict detection (blind `previous_values` revert) | `15 §14 gaps (a)-(c)` · `10 §3` edge cases | F-15-03/04/05, AC-15-003…006, AC-04-007 |
| G-04 | Amend endpoint missing (`PUT /approvals/{id}/amend`) | `09 §9` AC-AG-006 · `01 §9 G3` · `03 §13 gaps (4)` · `14 §14 (c)` | AG-006, F-14-03, F-15-05, AC-14-005 |
| G-05 | Tool pickers render static `MCP_TOOLS` array, not the gateway list | `07 §10 verified UI gaps` | F-07-04, AG-004, AC-07-001 |
| G-06 | `view-mcp.ts` calls `/admin/mcp/tools`, `/mcp/tools/{name}/invoke`, `/mcp/invoke` — none mounted | `07 §10` | F-07-06 |
| G-07 | `POST /dashboards/{id}/export` referenced in UI but no route registered | `11 §11 gaps (1)` | F-11-02, AC-11-007 |
| G-08 | `WS /ws/dashboards` unrouted (`routing.py` serves only ontology/jobs/agents/scraper) | `11 §11 gaps (2)` | F-11-02, AC-11-008 |
| G-09 | G1: no session persistence API (list/snapshot/replay/context) | `01 §9` | AC-01-005/006 |
| G-10 | G2: no evidence-pack composition/signature endpoint | `01 §9` | AC-01-008, F-15-07 |
| G-11 | G4: no global freeze endpoint (client fan-out only) | `01 §9` | AC-01-003, F-00-06 |
| G-12 | G5/G6/G7: no credential vault, no connector-draft entity, `/admin/sources` POST without PUT | `02 §9` | AC-02-005…007, F-06-05 |
| G-13 | G8/G9/G10: no spend aggregation, no LLM-spend quota, no token/OAuth admin | `12 §9` | AC-12-010/011 |
| G-14 | Expedition record resource missing (verdict persistence) | `04 §13 gaps (3)(5)` | AC-04-014/020, F-04-04/05 |
| G-15 | Proposal object and data-expectation CRUD have no backend resource | `05 §13 gaps (2)(3)` | F-05-03/04, AC-05-010…018 |
| G-16 | Scraper visual canvas opens `ws/scraper/` vs mounted `ws/scraper/visual/` | `06 §10 gap` | F-06-03 |
| G-17 | No `/evals/runs/compare`; no scorecard/trust/drift API; agent eval targets unregistered | `08 §10 gaps` | F-08-04/05, AC-08-003/007/008 |
| G-18 | Literal color literals in `view-governance.ts`; no AEGIS editor UI; audit reads unaudited | `09 §5.13 gaps` | N-08, F-09-01, AC-15-008 |
| G-19 | k8s `EXTERNAL:PLAINTEXT` vs compose mTLS; no Kafka admin API; channel schema free-JSON; sensors REST-only | `10 §4.13 gaps` | F-10-02/03 |
| G-20 | Scoped-session minting API absent; user CRUD absent; `view-login.ts` predates token system | `13 §14 gaps (a)-(c)` | F-13-05/06/07/09, N-08 |
| G-21 | `required_approvers_count` stores but only 1 enforced; no rule update/delete; no decision-payload endpoint | `14 §14 gaps (b)-(e)` | AG-007, F-14-08/10, AC-14-002 |
| G-22 | No receipts API (`ActionExecution` list/detail); audit-read self-logging unshipped | `15 §14 gaps (d)(e)` | F-15-01/02, AC-15-008 |
| G-23 | `03-COMPONENTS.md` + `04-ACCESSIBILITY.md` referenced by `02 §1` but absent from the set | `02 §1` | N-13, all Component/WCAG columns |
| G-24 | `check_design_tokens.py` gate (cited `02 §9`, AC-00-008) does not exist; only `scripts/design/generate_design_tokens.py` | `02 §9` · repo check | N-08, AC-00-008 |
| G-25 | Intent routes served as `/v1/intent/intent/query|execute` (doubled segment) vs cited `/intent/query` | `00 §9 path note` | J1, J8 bindings |
| G-26 | 49 requirement IDs reserved without statements (F-00-01…03/09…12, F-01-01…-16, F-02-01…-14, F-12-01…-12) | each screen `§ID scheme` | §2.2–2.4 rows marked `un-issued` |
| G-27 | Cross-ref mislabels: `00 §8` and `01 §9 G3`/AC-01-012 cite `AC-09-003`/`AC-09-006` where `AC-AG-003`/`AC-AG-006` is meant | `00 §8` · `01 §9` | AG-003, AG-006 |
| G-28 | `09 §10` trace row lists `VOY-UIUX-AG-001..006`, omitting AG-007 (declared `02 §8` …007) | `09 §10` vs `02 §8` | AG-007 |

## 5. Change control

1. **IDs are append-only.** A requirement or AC ID is never reused for different content (`02 §11`). New requirements take the next sequential number in their registry (`F-<NN>-<nn>`, `AC-<NN>-<nnn>`, `N/U/A/P/AG`).
2. **Deletion requires a ledger note.** Removing or superseding a row requires: (a) strike the row in place with `~~…~~` + a "superseded by" pointer, (b) append an entry to `docs/plans/a2a/LEDGER.md`, and (c) move superseded UIUX content to `docs/archive/` per doc-truth rules (`02 §11`). Rows are never silently removed from this matrix.
3. **Test-slot promotion.** When a `planned` slot becomes real, update the row to cite the real test file:line in the same commit; a slot may not claim `real` without a cited file.
4. **Gap register closure.** Closing a §4.3 gap requires the owning screen's gap register to be updated first (source of truth), then this matrix — never the reverse.
5. **Registry issuance.** Issuing statements for the 49 reserved IDs (G-26) or creating `03-COMPONENTS.md`/`04-ACCESSIBILITY.md` (G-23) extends this matrix by appending rows/columns; existing IDs keep their history.

---

**Evidence base (2026-12-15):** `docs/design/02-UIUX-SPEC.md` (registries, process) · `docs/design/09-AGENTIC-ADMIN.md` §9–10 (AC-AG-001…007) · `docs/design/10-FLOWS.md` (J1–J8, §10) · `docs/design/screens/00…15` (IDs, ACs, gap registers, a11y sections, status lines) · real tests: `dashboard/e2e/smoke.spec.ts`, `wcag.spec.ts`, `interactions.spec.ts`, `wysiwyg.spec.ts` · repo checks: `scripts/verification/check_doc_truth.py`, `verify_doc_counts.py` present; `check_design_tokens.py` absent. No product code or tests were modified in producing this document.

---

## Appendix A — AC index extension (2026-12): `AC-06A…F`, `AC-16-*`, `AC-17-*`, `AC-18-*` (append-only; no existing rows modified)

Mapping is AC → requirement ID(s) → owning screen file §14; `— (§…)` marks screen-level ACs bound to a state-matrix/contract clause instead of one F ID. `06d-scraper-builder` has a spec of record (`screens/06d-scraper-builder.md`, 2026-12-16) issuing AC-06D-001…012 in its own §14 register (rows appended in `06-TRACEABILITY-APPENDIX-B.md` Appendix D). Wave-2 screens `23`…`32` (2026-12-16) issue AC-23-*…AC-32-* in their own §14 registers — rows in `06-TRACEABILITY-APPENDIX-B.md` Appendix E.

| AC ID | Requirement ID(s) | Screen |
|---|---|---|
| AC-06A-001 | — (§6 empty state) | 06a |
| AC-06A-002 | VOY-UIUX-F-06A-04 | 06a |
| AC-06A-003 | — (§6 degraded) | 06a |
| AC-06A-004 | VOY-UIUX-F-06A-05 | 06a |
| AC-06A-005 | VOY-UIUX-F-06A-05 | 06a |
| AC-06A-006 | VOY-UIUX-F-06A-03 | 06a |
| AC-06A-007 | — (§6 denied) | 06a |
| AC-06A-008 | VOY-UIUX-F-06A-01, -02 | 06a |
| AC-06A-009 | — (§6 offline) | 06a |
| AC-06A-010 | VOY-UIUX-F-06A-06 | 06a |
| AC-06B-001 | VOY-UIUX-F-06B-01 | 06b |
| AC-06B-002 | VOY-UIUX-F-06B-02 | 06b |
| AC-06B-003 | VOY-UIUX-F-06B-03 | 06b |
| AC-06B-004 | VOY-UIUX-F-06B-04 | 06b |
| AC-06B-005 | VOY-UIUX-F-06B-05 | 06b |
| AC-06B-006 | VOY-UIUX-F-06B-06 | 06b |
| AC-06B-007 | — (§9/§10 tool honesty) | 06b |
| AC-06B-008 | — (§9 receipts) | 06b |
| AC-06B-009 | — (§6 denied/degraded) | 06b |
| AC-06C-001 | VOY-UIUX-F-06C-01 | 06c |
| AC-06C-002 | VOY-UIUX-F-06C-02 | 06c |
| AC-06C-003 | VOY-UIUX-F-06C-03 | 06c |
| AC-06C-004 | VOY-UIUX-F-06C-04 | 06c |
| AC-06C-005 | VOY-UIUX-F-06C-05 | 06c |
| AC-06C-006 | VOY-UIUX-F-06C-06 | 06c |
| AC-06C-007 | VOY-UIUX-F-06C-07 | 06c |
| AC-06C-008 | VOY-UIUX-F-06C-04 | 06c |
| AC-06C-009 | — (§10 gap: scheduler) | 06c |
| AC-06C-010 | — (§6 denied/degraded) | 06c |
| AC-06E-001 | VOY-UIUX-F-06E-01 | 06e |
| AC-06E-002 | VOY-UIUX-F-06E-02 | 06e |
| AC-06E-003 | VOY-UIUX-F-06E-02 | 06e |
| AC-06E-004 | VOY-UIUX-F-06E-03 | 06e |
| AC-06E-005 | VOY-UIUX-F-06E-04 | 06e |
| AC-06E-006 | VOY-UIUX-F-06E-05 | 06e |
| AC-06E-007 | VOY-UIUX-F-06E-06 | 06e |
| AC-06E-008 | VOY-UIUX-F-06E-07 | 06e |
| AC-06E-009 | VOY-UIUX-F-06E-08 | 06e |
| AC-06E-010 | VOY-UIUX-F-06E-08 | 06e |
| AC-06F-001 | VOY-UIUX-F-06F-01 | 06f |
| AC-06F-002 | VOY-UIUX-F-06F-02 | 06f |
| AC-06F-003 | VOY-UIUX-F-06F-03 | 06f |
| AC-06F-004 | VOY-UIUX-F-06F-04 | 06f |
| AC-06F-005 | VOY-UIUX-F-06F-05 | 06f |
| AC-06F-006 | VOY-UIUX-F-06F-06 | 06f |
| AC-06F-007 | VOY-UIUX-F-06F-07 | 06f |
| AC-06F-008 | VOY-UIUX-F-06F-08 | 06f |
| AC-06F-009 | VOY-UIUX-F-06F-08 | 06f |
| AC-06F-010 | VOY-UIUX-F-06F-02 | 06f |
| AC-16-001 | VOY-UIUX-F-16-01 | 16 |
| AC-16-002 | VOY-UIUX-F-16-02, -04 | 16 |
| AC-16-003 | VOY-UIUX-F-16-02 | 16 |
| AC-16-004 | VOY-UIUX-F-16-06 | 16 |
| AC-16-005 | VOY-UIUX-F-16-03 | 16 |
| AC-16-006 | VOY-UIUX-F-16-03 | 16 |
| AC-16-007 | VOY-UIUX-F-16-04 | 16 |
| AC-16-008 | VOY-UIUX-F-16-05 | 16 |
| AC-16-009 | VOY-UIUX-F-16-06 | 16 |
| AC-16-010 | VOY-UIUX-F-16-07 | 16 |
| AC-17-001 | VOY-UIUX-F-17-01 | 17 |
| AC-17-002 | VOY-UIUX-F-17-02 | 17 |
| AC-17-003 | VOY-UIUX-F-17-02 | 17 |
| AC-17-004 | VOY-UIUX-F-17-03 | 17 |
| AC-17-005 | VOY-UIUX-F-17-04 | 17 |
| AC-17-006 | VOY-UIUX-F-17-05 | 17 |
| AC-17-007 | VOY-UIUX-F-17-06 | 17 |
| AC-17-008 | VOY-UIUX-F-17-07 | 17 |
| AC-17-009 | VOY-UIUX-F-17-08 | 17 |
| AC-17-010 | VOY-UIUX-F-17-09 | 17 |
| AC-18-001 | VOY-UIUX-F-18-01 | 18 |
| AC-18-002 | VOY-UIUX-F-18-02 | 18 |
| AC-18-003 | VOY-UIUX-F-18-03 | 18 |
| AC-18-004 | VOY-UIUX-F-18-03 | 18 |
| AC-18-005 | VOY-UIUX-F-18-04 | 18 |
| AC-18-006 | VOY-UIUX-F-18-05 | 18 |
| AC-18-007 | VOY-UIUX-F-18-06 | 18 |
| AC-18-008 | VOY-UIUX-F-18-07 | 18 |
| AC-18-009 | VOY-UIUX-F-18-08 | 18 |
| AC-18-010 | VOY-UIUX-F-18-09 | 18 |

## Appendices B & C — `AC-19-*`…`AC-22-*` → `06-TRACEABILITY-APPENDIX-B.md` (≤650-line gate; rows moved intact)
