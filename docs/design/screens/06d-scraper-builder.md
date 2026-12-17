# VOY-UIUX-F-06D — Scraper Builder (visual browser-canvas · pick-and-place steps · step-level test)

**Compliance:** ISO/IEC/IEEE 29148:2018 · ISO 9241-11 · ISO 9241-210 · ISO/IEC 25010:2023 · WCAG 2.2 AA
**Status:** **Screen specification of record (this document)** for `06d-scraper-builder`. Honesty
markers used throughout: `live` / `partial` / `spec-only · gap` / `[inferred]` / `[unverified]`,
bound to the code inventory of 2026-12-15. The builder was split out of `06-scraper.md`; this spec
supersedes the builder fragment there and reuses its verified API spine unchanged (§10).
**ID scheme:** screens `VOY-UIUX-F-06D-<nn>`; acceptance `AC-06D-<nnn>`.
**Visual contract:** `docs/design/mockups/06d-scraper-builder.html` (source of truth for the UI —
every button, pill and Spanish copy string in this spec is quoted from it).
**Parent docs:** `screens/06-scraper.md` (§5 `WorkflowStep` forms, §9–§10 VERIFIED API spine —
`/scrape` · `/scraper` · `/scraper/v2` + `ws/scraper/visual/`) · `screens/06-scraper.md` (Hub tab) /
`06c-scraper-web-agent.md` (sibling format, DUAL-DRIVE law) · `02-UIUX-SPEC.md` (VOY-UIUX-D-01
dual-drive, VOY-UIUX-D-02 LLM-agnostic) · `09-AGENTIC-ADMIN.md` (§8 states, AC-AG-003 REJECT-SELF) ·
`10-FLOWS.md` (J4) · `research/leading-systems-benchmark.md` (§1 Octoparse, §2/§2.1 Databricks) ·
`08-PALANTIR-BENCHMARK.md` (§8 must-clone #4, #7).
**Tokens:** `docs/design/tokens/voyant-tokens.json` referenced **by name only** — raw hex is a gate
violation. The LLM behind YACHAQ.AI is **LLM (configurable, System Settings)** — VOY-UIUX-D-02.

---

## 1. Purpose + user stories

The Scraper Builder is the **visual browser-canvas authoring surface**: a human (or an agent
proposing) loads a live page over `ws/scraper/visual/`, **picks elements** to generate selectors,
assembles **typed steps** (navigate · click · scroll · wait · extract · enter text · hover ·
paginate · screenshot · condition · loop), tests **each step in isolation**, and only then
validates, publishes and — behind a **human-only run approval gate (J4)** — runs the draft. Every
pick, test, fix proposal and publish writes a receipt.

- **US-06D-A** *Data engineer:* "As an engineer, I load `https://tienda-ejemplo.ec/ofertas`, click
  the price element, and the inspector fills `.price` for me — I edit typed fields, not code."
- **US-06D-B** *Analyst:* "As an analyst, I press `D` to auto-detect fields, review the extract
  pills (`title: h1`, `price: .price`), and test each step alone before saving."
- **US-06D-C** *Agent (operator role):* "As an agent with granted `voyant.scraper.*` tools, I
  diagnose a failing selector, draft a fix step, and re-test — I never publish or approve my own
  run; the human decides."
- **US-06D-D** *Auditor:* "As an auditor, I trace every step from pick overlay to selector guard to
  test result to run receipt, and I see honestly that export is clipboard-only today."

### 1.1 DUAL-DRIVE (VOY-UIUX-D-01) — agent lane / human lane / meeting points

| Lane | Surface on this screen | Powers | Limits |
|---|---|---|---|
| Agent-driven | YACHAQ.AI chat + tool-call cards (`voyant.scraper.step.test` et al., §9) over the same canvas/inspector; reuses pick-overlay selectors (same site, equivalent step) | drafts steps and selectors, diagnoses selector failure (e.g. lazy-load on page 2), proposes fixes, runs isolated step tests within grants | never approves or publishes its own work (AC-AG-003 REJECT-SELF); never sees secrets; never claims a test as a production run; unpermitted tools invisible (fail-closed) |
| Human-driven | Step palette `Add`, pick overlay, Step inspector editing, `Validate workflow`, `Test`/`Test step`, `Save workflow`, `Publicar workflow`, `Run draft` approval | authors and reorders steps, records selectors, validates, tests, publishes, approves/rejects the run gate, undoes (undo = new receipt — `revert step`) | unattended agent drafts still pass the approval gate (J4); secret binding stays human-only (`09 §6`) |

**Where the lanes meet:** (1) **selector reuse** — a selector recorded by a human pick overlay is
the artifact the agent reuses (`AGENT puede reusar este selector`), so both lanes edit the same step
schema and the same `ws/scraper/visual/` canvas; (2) **the run approval gate** — `Run draft`
"exige aprobación humana (J4) antes de tocar producción" and `Publicar workflow` is human-only;
(3) **shared receipts** — agent test calls, human publishes and approved runs all land in the one
receipts ledger (15) with `audit_id`, whether the actor was a person or the agent. Secrets never
appear in either lane.

### 1.2 Requirement register (shall)

| ID | Requirement (shall) | AC |
|---|---|---|
| VOY-UIUX-F-06D-01 | The builder shall render a live browser canvas over `ws/scraper/visual/` (screenshot stream + pick overlay) with URL field and Go · Reload · Screenshot · Detect controls | AC-06D-001 |
| VOY-UIUX-F-06D-02 | Clicking an element on the canvas shall record its selector into the step inspector and the step list ("pick elemento → selector") | AC-06D-002 |
| VOY-UIUX-F-06D-03 | The step palette shall offer all eleven typed actions with `Add`, inserting a typed step into the workflow list | AC-06D-003 |
| VOY-UIUX-F-06D-04 | Every step shall be testable in isolation (`Test` / `Test step`) with a last-test result block and no write to production data | AC-06D-004 |
| VOY-UIUX-F-06D-05 | The Selectors mapping and Selector guard shall show per-selector health (match ratio, stability, fallback) with icon + text, never color alone | AC-06D-005 |
| VOY-UIUX-F-06D-06 | `Validate workflow` shall run against fixtures and gate `Run draft`; publishing and run approval shall be human-only (J4) | AC-06D-006 |
| VOY-UIUX-F-06D-07 | Export/Import JSON shall round-trip shipped step fields, and the clipboard-only export limitation shall be disclosed (`spec-only · gap`) | AC-06D-007 |
| VOY-UIUX-F-06D-08 | The agent lane shall reuse recorded selectors via granted `voyant.scraper.*` tools and shall never approve its own run (AC-AG-003 REJECT-SELF) | AC-06D-008 |

## 2. High-fidelity annotated mock (from `06d-scraper-builder.html`)

```
┌──────────────────────────────────────────────────────────────────────────────────────────────┐
│ A SHELL TOP BAR · tenant switcher · X-Tenant-ID bound (403 on JWT mismatch) · Cmd+K · INBOX   │
├──────────────┬─────────────────────────────────────────────────────────┬─────────────────────┤
│ B SHELL NAV  │ C BUILDER HEADER — workflow "precios-ec" · 5 steps       │ I  STEP INSPECTOR   │
│ (saas-       │  [validate OK] [unpublished draft]                       │  (detail panel)     │
│  sidebar)    │  [Validate workflow] [Run draft]                         │  Selected · step 3  │
│  Mission     │  "validate corre contra fixtures · Run draft exige       │─────────────────────│
│  Control …   │   aprobación humana (J4) antes de tocar producción"     │ action    extract   │
│  Scraper ◄   │─────────────────────────────────────────────────────────│ selector  .price    │
│  Approvals   │ D STEP PALETTE        │ G BROWSER CANVAS                 │ label     Price     │
│  Receipts …  │ Navigate    [Add]     │ URL [https://tienda-ejemplo.ec/  │ wait_ms   1500      │
│              │ Click       [Add]     │      ofertas]                    │ on_missing skip_row │
│              │ Scroll      [Add]     │ [Go][Reload][Screenshot][Detect] │ timeout_ms 8000     │
│              │ Wait        [Add]     │ screenshot stream 14:32:08       │ max_retries 2       │
│              │ Extract  ●  [Add]     │ ws/scraper/visual connected ●    │  · backoff 1.5x     │
│              │ Enter text  [Add]     │ picked: .product-card:nth(1)     │─────────────────────│
│              │ Hover       [Add]     │ extract pills: [title: h1]       │ Selectors · mapeo   │
│              │ Paginate    [Add]     │              [price: .price]     │  title h1  ok 3/3   │
│              │ Screenshot  [Add]     │ hint pill [D · auto-detect]      │  price .price ok    │
│              │ Condition   [Add]     │──────────────────────────────────│   picked en canvas  │
│              │ Loop        [Add]     │ H WORKFLOW STEPS · 5 · precios-ec│  sku [data-sku]     │
│              │───────────────────────│  1 navigate · /ofertas     [Test]│   warn 2/3 · fb h2  │
│              │ E WORKFLOWS · este    │  2 click · .product-card a[Test]│─────────────────────│
│              │  sitio                │  3 extract · name, price ● [Test│ [Test step]         │
│              │  precios-ec editing   │  4 paginate · .next ×5     [Test│ Last test · step 3  │
│              │  ofertas-celulares    │  5 wait · 1500ms           [Test│  ran_at 14:32:08 UTC│
│              │   saved · job 8f17    │  each row: [↑][↓] (aria-labels) │  rows out 24 · 0    │
│              │  catalogo-hogar       │ [Export JSON][Import JSON]       │   missing           │
│              │   saved · tpl-7c10    │ [Save workflow]                  │  pass · 0.9s        │
│              │───────────────────────│──────────────────────────────────│ Selector guard      │
│              │ F CANVAS HINTS        │  "click un elemento del canvas → │  stability 0.94 ·   │
│              │  D auto-detect campos │   el inspector llena el selector"│   30 días           │
│              │  click pick elemento  │                                  │  pages matched 3/3  │
│              │   → selector          │                                  │  fallback .price-   │
│              │                       │                                  │   box span          │
├──────────────┴───────────────────────┴──────────────────────────────────┴─────────────────────┤
│ J TOOL-SHEET · Tools · Builder: [Añadir paso] [Grabar selección] [Validar workflow]           │
│    [Probar paso] [Publicar workflow] · "YACHAQ.AI drives the same tools via J4"               │
│ K OVERLAYS · YACHAQ.AI chat (tool-call voyant.scraper.step.test + RECEIPT) · Inbox            │
│    (Approve / Reject / Open · "the agent reads the same inbox")                               │
└──────────────────────────────────────────────────────────────────────────────────────────────┘
```

## 3. Layout regions (→ tokens, by name only)

| Region | Purpose | Geometry / tokens |
|---|---|---|
| A Shell top bar | Tenant switcher, command palette, INBOX trigger, i18n, WS status | `layout.content-padding`, `theme.light.surface-elevated`, `zIndex.sticky` |
| B Shell nav | Global navigation (shipped `saas-sidebar`) | `layout.sidebar-width` (240px) / `layout.sidebar-collapsed` (64px), `theme.light.surface-sidebar` |
| C Builder header | Workflow name field, `5 steps` pill, `validate OK` / `unpublished draft` pills, `Validate workflow` + `Run draft`, J4 hint line | `theme.light.surface-card`, pills `radius.full`, status = icon + label + text |
| D Step palette | Eleven typed actions, each with `Add` (Extract row shown active/brand) | `spacing.2` gaps, `radius.full` chips, `theme.light.brand-tint` on the active row |
| E Workflows list | "Workflows · este sitio": `precios-ec` editing · `ofertas-celulares` saved · `catalogo-hogar` saved | `layout.table-row-height` (40px) rows, `typography.family.mono` names |
| F Canvas hints | `D` auto-detect · click = pick element → selector | hint rows, `typography.family.mono` keys |
| G Browser canvas | URL field + Go · Reload · Screenshot · Detect; live page mock, picked element (dashed focus ring), extract pills, `ws/scraper/visual connected` indicator | `surface-inverse` backdrop, `border.width.focus-ring` on picked element |
| H Workflow steps list | 5 numbered typed steps, per-row ↑↓ + `Test`, then Export/Import/Save | `layout.table-row-height` rows, `typography.family.mono` selectors |
| I Step inspector | Selected step fields, Selectors mapping, `Test step`, Last test, Selector guard, receipt note | `layout.detail-panel-width` (400px) → 48px, `theme.light.surface-input`, `typography.family.mono` values |
| J Tool-sheet | Five screen tools (same tools the agent drives via J4) | bottom sheet, `shadow.glass`, `radius.lg` sheet corners |
| K Overlays | YACHAQ.AI chat window + Inbox window (shared controls) | `zIndex.modal`, `role="dialog"` pattern |

## 4. Buttons & controls (button-label parity with the mockup)

| Control | Class | Behavior |
|---|---|---|
| `Validate workflow` | ghost xs | Validates the draft against fixtures ("validate corre contra fixtures") → `GET /v1/scraper/templates/validate`-class verdict; flips the `validate OK` pill; `Run draft` stays gated on success (AC-06D-006). **O-36: the validation run-gate semantics are owned here** — 06/06b/06c cite this row, never restate it |
| `Run draft` | primary xs | Requests a run of the draft → **human approval gate (J4)** before anything touches production ("Run draft exige aprobación humana (J4)"); then `POST /v1/scrape/start` (`live`, Temporal) |
| `Add` ×11 palette rows | ghost xs (Extract row primary) | Navigate · Click · Scroll · Wait · Extract · Enter text · Hover · Paginate · Screenshot · Condition · Loop — appends the typed step to the workflow list (`_addStep` shipped) |
| `Go` | ghost xs | Navigate the canvas to the URL field value via `ws/scraper/visual/` action `navigate` |
| `Reload` | ghost xs | Reload the canvas page state (`page_state` event) |
| `Screenshot` (canvas) | ghost xs | Capture via WS `screenshot` — stream header shows capture time (`14:32:08`) |
| `Detect` | primary xs | Auto-detect lists/tables/pagination → WS `{"action": "detect"}` → `detected` event → extract pills (`title: h1`, `price: .price`) |
| `Move step N up` / `Move step N down` | icon buttons, aria-labels | Reorder steps (`_moveStep` shipped; drag reorder `spec-only`) |
| `Test` (per step row) | ghost xs (primary on selected row) | Isolated single-step test through `ws/scraper/visual/` — "test aislado del paso · corre en el browser harness y no escribe en prices_ec" |
| `Export JSON` | ghost xs | Export workflow JSON — **clipboard-only today** (`spec-only · gap`, §10) |
| `Import JSON` | ghost xs | Import workflow JSON — round-trip of shipped fields (AC-06D-007) |
| `Save workflow` | primary xs | Persist the draft → target `POST /v1/scraper/v2/workflows` — **`spec-only · gap`: not called by the UI today**. **O-37: this builder is THE workflow-persistence/Save authority of the suite** (06/06b/06c read-only + deep-link `Editar workflow → 06d`) |
| `Test step` (inspector) | ghost sm | Tests the selected step (step 3) and refreshes the Last test block |
| `Añadir paso` (tool-sheet) | sm | Same as palette `Add` — open palette picker |
| `Grabar selección` (tool-sheet) | sm | Record the current canvas pick into the selected step's selector |
| `Validar workflow` (tool-sheet) | sm | Same as `Validate workflow` (Spanish tool-sheet label parity) |
| `Probar paso` (tool-sheet) | sm | Same as `Test step` |
| `Publicar workflow` (tool-sheet) | sm | Publish the validated draft — **human-only**; agent-issued equivalent is refused (REJECT-SELF). Catalog publication semantics are `06b`'s (O-38) |
| `Menú` / `Inspector` / `YACHAQ.AI` (topbar) | pane toggles | Collapse/expand shell nav, detail panel, chat (shell law `00`) |
| `Inbox` bell (aria-label `Inbox`) | icon button | Opens the shared inbox overlay (parity `14`) |
| Chat/inbox shared controls | overlay window | `Minimize` · `Maximize` · `Close` window controls; inbox rows `Approve` / `Reject` / `Open`; composer input + `arrow_upward` send; `YACHAQ.AI` floating action button (aria-label `YACHAQ.AI`) |

## 5. Forms & fields

**Workflow name** (header input, 220px): `precios-ec` — editable; renaming updates the step-list
caption (`Workflow steps · 5 · precios-ec`). **URL field** (canvas): `https://tienda-ejemplo.ec/ofertas`
— submitted by `Go`; keyboard focusable.

**Step inspector** (selected step 3 — mirror `06 §5` `WorkflowStep`, extended honesty fields):

| Field | Mockup value | Rule |
|---|---|---|
| `action` | `extract` | enum: navigate, click, scroll, wait, extract, enter_text, hover, paginate, screenshot, condition, loop (parity `06 §5`; `login` implies human-only secret binding) |
| `selector` | `.price` | `typography.family.mono`; filled by pick overlay or `Grabar selección`; dashed brand focus ring on the canvas element |
| `label` | `Price` | Human-readable field name |
| `wait_ms` | `1500` | Wait before extraction (step 2 note: "1500ms wait after click") |
| `on_missing` | `skip_row` | Behavior when the selector misses; alternatives `fail_step` / `fallback` `[inferred]` — enum pinned at implementation |
| `timeout_ms` | `8000` | Per-step timeout in the browser harness |
| `max_retries` | `2 · backoff 1.5x` | Retry count + backoff factor |

**Selectors mapping** (per step): `title: h1` — text · "3/3 páginas con match" · `ok`; `price: .price` —
number · "picked en canvas" · `ok`; `sku: [data-sku]` — text · attr · "fallback h2" · `warn` `2/3`.
**Last test · step 3:** `ran_at` `14:32:08 UTC` · `rows out` `24 · 0 missing` · `result` `pass · 0.9s`.
**Selector guard:** `stability` `0.94 · 30 días` · `pages matched` `3 / 3` · `fallback` `.price-box span`.
**Receipt note (quoted):** "pick overlay → selector guardado · AGENT puede reusar este selector ·
gap honesto: el export es clipboard-only hoy: la UI todavía no persiste en /scraper/v2/workflows".

**Suite ownership seam (overlap-adjudication O-35/36/37/38 · O-23 · O-31):** this builder owns
workflow **persistence/Save authoring** (O-37) and the **validation run-gate semantics** (O-36).
The **run form** is THE one shared component defined in `06 §5` (O-35) — `Run draft`'s run dialog
embeds it, no second run form exists. The **template catalog + publish** semantics are owned by
`06b` (O-38): `Publicar workflow` versions + receipts the workflow here, while catalog publication
goes through 06b's publish flow (`Use template → 06b` is the suite's one catalog entry). **Data
exports** route through `21`'s export contract + the `06` Runs evidence surface (O-31) — workflow
JSON export above is an authoring artifact, not a data export. **Schedules** are not authored here;
screen `19` is the sole scheduler authority (O-23) with the shared scheduler label:
`implemented · in-repo runner (SchedulerRunner.tick · exactly-once via ScheduleFiring unique slot)`
(FLIP 2026-12-17, PKG-W1; pre-fix record kept at `06 §1.1`) + standard clause `target: Kestra via
PKG-W1 adapter (not shipped) · flows created disabled: true · trigger-enable = approval item`.

## 6. State matrix (all nine states per `09 §8` + flow states)

| State | Rendering rule |
|---|---|
| **empty** | Editorial voice (`typography.family.editorial`, italic): palette enabled, canvas shows "Enter a URL above to load the browser preview" (shipped copy); no fabricated step rows |
| **loading** | Skeleton step rows (`theme.light.surface-card-hover`, `motion.duration.slow` shimmer) + `aria-live="polite"`; canvas spinner over `surface-inverse` |
| **denied (403/401)** | Hard denial card: reason (`execute:tool:…` / tenant binding), request id, "no data shown". JWT↔`X-Tenant-ID` mismatch → 403 card citing `tenant-binding` (parity `06 §6`) |
| **degraded (policy-store down)** | Fail-closed banner `theme.light.warning-bg`: "Governance unavailable — publish and runs are denied". No optimistic test results; `Run draft` disabled |
| **partial-data** | Selector match ratios below full coverage render `warn` with ratio (`2/3`) + fallback; stale test results carry `stale` badge + timestamp |
| **pending-approval** | A `Run draft` request awaiting the human gate carries the chip + Approvals (14) link; timeout returns it to draft with an `expired` receipt — never auto-approved |
| **conflict** | Two editors on one workflow → conflict banner with both revisions, `Amend` / `Overwrite` (typed confirm). Agent fix drafts during human edits create a new revision, never clobber. Undo = `revert step` as a **new receipt** |
| **offline** | `ws/scraper/visual/` drop → canvas `Offline` badge within `motion.duration.slow`, retries `motion.duration.deliberate`; all mutating buttons disabled; last screenshot labeled with capture time |
| **long-text / i18n** | ES-EC/EN strings wrap at `spacing.4`; selectors truncate + full value on focus (title + aria-label); locale dates (`14:32:08 UTC`); German-length labels wrap, never clip |

**Workflow lifecycle (flow states, pills in region C):** `unpublished draft` (default, warn pill) →
`validate OK` (ok pill, after `Validate workflow`) → `testing` (per-step, transient) →
`published` (after human `Publicar workflow`) → `running` (after approved `Run draft`; job +
receipts). Any failure returns to `unpublished draft` with a receipt; nothing auto-publishes.

## 7. Interactions + keyboard map

| Key | Action |
|---|---|
| `Cmd+K` | Command palette (global; deep-links `/admin/scraper?tab=builder`) |
| `Cmd+Enter` | Run draft — **absent when REJECT-SELF applies** (agent session that is the requester) |
| `D` | Auto-detect fields on the canvas ("D · auto-detect") → `{"action": "detect"}` → extract pills |
| click (canvas) | Pick element → overlay → inspector fills `selector` ("pick elemento → selector") |
| `Esc` | Close modal / clear picked element / exit pick overlay |
| `↑` / `↓` (on step row) | Reorder step (buttons ship first — `Move step N up`/`down` aria-labels) |
| `T` (on step row) | Test this step in isolation |
| `E` (on step row) | Focus the Step inspector for this step |
| `Backspace` (on step row) | Remove step with undo toast (`motion.duration.fast`) |
| `P` | Screenshot (canvas) |
| `?` | Keyboard map overlay |

Mouse: palette `Add` inserts after the selected step; editing inspector fields reflects to the
canvas instantly via `ws/scraper/visual` ("editar aquí refleja el canvas al instante"). Focus order:
A → B → C → D → F → G (canvas focusable) → H → I → J → K (overlays last, shell law `00`).

## 8. Permission & tenant matrix

| Action | Tenant admin | Agent owner | Auditor | Agent (API principal) |
|---|---|---|---|---|
| Palette `Add` / pick / edit steps | ✔ | ✔ | ✖ (read-only) | ✔ draft via granted tools (`voyant.scraper.workflow.create`, `voyant.scraper.step.test`) |
| `Validate workflow` / `Test` / `Test step` | ✔ | ✔ | read-only | ✔ granted tool only (`voyant.scraper.step.test`) |
| `Save workflow` / `Export JSON` | ✔ (`write:scraper`) | ✔ own tenant scope | ✔ + export | request only (draft) |
| `Publicar workflow` | ✔ | ✔ **if not the requester** (REJECT-SELF) | ✖ | ✖ **never** (AC-AG-003; affordance hidden) |
| `Run draft` approval gate (J4) | ✔ (`write:jobs`) | ✔ **if not the requester** | ✖ | ✖ **never approves its own run** |
| Bind credentials / login secrets | **human-only** (`09 §6`) | ✖ | ✖ | ✖ **never sees secrets** |
| Proxies / fingerprints admin | ✔ | ✖ | ✖ | ✖ (never: anti-bot assets, `06 §8`) |

Tenant rule: every route is tenant-scoped (`X-Tenant-ID` bound to JWT; mismatch 403). Cross-tenant
workflow ids → 404/403, never a leak.

## 9. AGENT CONTRACT (this screen)

- **Tools invocable here (via `POST /mcp-gateway/tools/call`):** `voyant.scraper.step.test`
  (mockup-pinned), `voyant.scraper.workflow.create|run`, `voyant.scraper.templates.validate`,
  `voyant.scraper.ai.generate|match` (deterministic keyword scoring, **zero LLM**), `voyant.scraper.export`,
  `scrape.fetch|extract`. Exact registry spellings are `[unverified]` and pinned at implementation
  from `GET /mcp-gateway/tools/list` (parity `06c §9`). Unpermitted tools are **invisible**
  (fail-closed, `09 §1`).
- **Selector reuse rule (normative):** a selector recorded by the human pick overlay ("pick overlay →
  selector guardado · AGENT puede reusar este selector") is reusable by the agent **only for the
  same site and an equivalent step**; reuse is recorded on the step receipt. The agent never invents
  a selector it did not test — every proposed fix carries a `voyant.scraper.step.test` result.
- **REJECT-SELF:** the agent never approves its own run draft and never presses the `Publicar
  workflow` equivalent — service-enforced fail-closed **and** the affordance is hidden
  (AC-AG-003). Publishing and run approval are human-only.
- **Execution honesty:** `Test` / `Test step` are isolated harness runs that **do not write** to
  production tables ("no escribe en prices_ec"); the UI never presents a test as a production run.
  Real runs dispatch via `POST /v1/scrape/start` or `POST /v1/scraper/templates/{id}/run` (Temporal;
  only navigate URL + selectors execute today — §10 gap register).
- **Forbidden moves:** never see/set/echo secrets; never claim autonomous browser control; never
  present simulated skill execution as real (parity `06c §9`); DENY is terminal per call (no silent
  retry); never mark a human's approval item done on the human's behalf.
- **Receipts:** every gateway invocation returns `audit_id`; each pick, test, fix proposal, publish
  and approved run writes a receipt + lineage edge (`action:mcp-tool.<name>` → `app:mcp-session.<session>`);
  denied calls emit no lineage (the tool never ran). Undo = `revert step` — a **new** receipt.

## 10. API bindings (verified against the F-06 spine — `06 §9/§10`, inventory 2026-12-15)

Mount note: scraper routers mount under the `/v1/` prefix (`06c §10`); `06 §10` lists them without it.

| Mount | Verified routes | Status | Used by |
|---|---|---|---|
| `/v1/scrape` (`scrape_router`) | POST `/start` `/cancel`; GET `/status/{job_id}` `/result/{job_id}` `/metrics/{job_id}` | `live` | Run draft execution after the J4 gate, cancel, job metrics |
| `/v1/scraper` (`template_router`) | GET `/templates/validate` `/jobs/{job_id}/audit` `/jobs/{job_id}/audit/live` `/jobs/{job_id}/results`; POST `/templates/{template_id}/run` | `live` (run executes, Temporal) | `Validate workflow` verdicts, run audit + receipts |
| `/v1/scraper/v2` (`scraper_v2_router`) | `/workflows` ×5 + `/steps` ×4 CRUD (plus `/runs` ×5) | `live` storage · **UI export/Save wiring `spec-only · gap`** | Intended persistence for `Save workflow` |
| WebSocket | `ws/scraper/visual/` (`ScraperConsumer`: navigate, click, scroll, screenshot, extract, hover, enter_text, detect; events: page_state, elements, extracted, detected, error) | `live` | Canvas stream, pick overlay, `Detect`, per-step `Test` (`partial`) |
| MCP gateway | `voyant.scraper.step.test` + §9 tool list | `[unverified]` naming reconciliation | Agent lane tool-calls (chat card `voyant.scraper.step.test`) |
| Governance | `/approvals` `/audit` `/lineage` (per `09`/14/15) | `live` (governance) | Run approval gate, receipts, lineage |

**Gap register (honest):**
- **Export is clipboard-only today:** "el export es clipboard-only hoy: la UI todavía no persiste en
  /scraper/v2/workflows" — persistence into `/scraper/v2/workflows` is `spec-only · gap`. `Save
  workflow` renders the gap label until the wiring lands; the button never claims a saved draft.
- **WS mount mismatch (verified in `06 §10`):** `voyant-browser-canvas.ts` opens `ws/scraper/` while
  `ScraperConsumer` mounts `ws/scraper/visual/` — the builder must speak to `ws/scraper/visual/`
  (`partial`; the mockup shows `ws/scraper/visual connected`).
- **Stored-not-executed steps:** the Temporal `ScrapeWorkflow` executes navigate URL + selectors;
  click/scroll/pagination steps are stored but not executed — step rows carry execution-scope
  honesty (parity `06C AC-06C-002`) `[inferred]` for builder rendering.
- **Per-step test** runs in the browser harness over `ws/scraper/visual/` (`partial`); it writes no
  production rows and no success receipt for production data.

## 11. Benchmark traceability + why-we-differ

| Requirement ID | Screen surface | Benchmark anchor | Why we differ |
|---|---|---|---|
| VOY-UIUX-F-06D-01 | Live browser canvas + pick overlay | `research/leading-systems-benchmark.md` §1 Octoparse "Build scrapers without code": NL chat **or** visual builder — CLONE+AGENTIC | The same canvas serves both lanes: the agent reuses human-picked selectors and never approves its own run |
| VOY-UIUX-F-06D-02/03 | Typed palette + pick → selector | §1 Octoparse "Auditable step-by-step workflow" — CLONE | Steps are typed data (JSON) with a Selector guard (stability · pages matched · fallback) no visual builder publishes |
| VOY-UIUX-F-06D-04/05 | Per-step test + selector health | §2/§2.1 Databricks "Pipeline Builder typed transforms"-class row — 05-parity CLONE (typed transforms + per-node preview analogue: our per-step test preview) | Per-step isolation proves what runs before the workflow runs — honest `2/3` warns instead of green-by-default |
| VOY-UIUX-F-06D-06 | Validate → publish → run gate | `08-PALANTIR-BENCHMARK.md` §8 must-clone #4 — typed transforms + per-node preview + expectations that fail builds | Validate runs against fixtures and **fails builds/runs closed**; publish + run approval are human-only |
| VOY-UIUX-F-06D-08 | Agent fix proposal → human publish | `08-PALANTIR-BENCHMARK.md` §8 must-clone #7 — Branch → Proposal → Checks → Merge parity | Agent drafts a fix branch-equivalent, checks (`Test step` + validate) prove it, the human merges (publish) — REJECT-SELF enforced twice |
| VOY-UIUX-F-06D-07 | Export/Import JSON round-trip | §1 Octoparse open REST API + exports — EXCEED (ours) | We disclose the clipboard-only gap on the receipt instead of implying server persistence |

**Where we exceed:** receipts + undo-by-new-receipt (`revert step`) on every pick/test/publish ·
approval-gated runs · selector-reuse provenance (human pick → agent reuse) · REJECT-SELF enforcement ·
fail-closed policy engine. Octoparse automates collection and Databricks augments pipelines; only
Voyant gates the authoring-to-run transition itself and labels what is stored versus executed.

## 12. Flows — `VOY-DESIGN-10` J4 + Mermaid

**(a) COMPLETE ACTION FLOWCHART** — every module action, fail-closed + human-only gates labeled:

```mermaid
flowchart TD
  A[Palette Add - typed step inserted] --> B[Canvas pick element - overlay]
  B --> C[Selector saved to step inspector + selector guard]
  C --> D[Edit step fields - action selector label wait_ms on_missing timeout_ms max_retries]
  D --> E[Validate workflow - against fixtures]
  E -->|fail| D
  E -->|validate OK| F[Test step - isolated harness run]
  F -->|fail| G[Selector guard review + agent fix proposal]
  G -->|fix drafted via voyant.scraper.step.test| D
  F -->|pass - rows out + result| H[Save workflow - draft - clipboard export gap today]
  H --> I[Publish workflow - HUMAN ONLY gate]
  I -->|reject| K[Terminal - reason + receipt retained]
  I -->|publish| J[Run draft - approval gate J4 HUMAN ONLY]
  J -->|reject| K
  J -->|approve| L[Job run - /v1/scrape/start Temporal]
  L --> M[Step audit + receipts + lineage + INBOX]
  M --> N[Undo available - revert step = new receipt]
```

- Lane rule (J4): palette/pick → edit → validate → test → save → **human publish** → **human run
  approval** → job + receipts. Both human-only gates are fail-closed: an agent-issued publish or run
  approval is refused with a denial receipt (AC-AG-003).

**(b) AGENT-LANE** (YACHAQ.AI diagnoses the mockup's page-2 selector failure):

```mermaid
sequenceDiagram
  participant H as Human
  participant A as YACHAQ.AI agent
  participant G as MCP gateway
  participant B as Builder UI
  participant R as Receipts ledger
  H->>A: El selector del precio falla en la página 2
  A->>G: voyant.scraper.step.test step 2 selector .price-final
  G->>B: ws/scraper/visual extract test
  B-->>G: fails page 2 - cause lazy-load [inferred]
  G-->>A: result + audit_id
  A->>B: propose fix - scroll-into-view + wait + re-test
  A->>R: RECEIPT fix propuesto en el paso 2 - publicar workflow = humano
  Note over A,H: REJECT-SELF — the agent cannot approve its own run
  H->>B: Publicar workflow + approve Run draft
  B->>R: job receipts - undo = revert step
```

**(c) HUMAN-LANE** (parity: same step schema + receipts, actor differs):

```mermaid
sequenceDiagram
  participant H as Human
  participant B as Builder UI
  participant W as ws/scraper/visual
  participant R as Receipts ledger
  H->>B: Grabar selección - pick element on canvas
  B->>W: extract test for selected step
  W-->>B: rows out 24 - 0 missing - pass
  H->>B: Edit step fields + reorder with up down
  H->>B: Validar workflow - fixtures
  H->>B: Publicar workflow - HUMAN ONLY
  H->>B: Run draft - approval gate J4
  B->>R: job receipts + lineage - undo = revert step
```

## 13. Accessibility (WCAG 2.2 AA · EN 301 549)

- Focus ring: `border.width.focus-ring` (2px) `theme.light.border-focus` + 2px offset, always
  visible (2.4.7); canvas is keyboard-focusable; step rows, inspector fields and tool-sheet are
  reachable in §7 order.
- Color never the only signal (1.4.1): selector health and pills are icon + label + text (`ok` /
  `warn` / `2/3` as words and ratios); `validate OK` / `unpublished draft` carry text labels.
- Contrast: body text `theme.light.text-primary` on `theme.light.surface-card` (AA); brand text via
  `theme.light.brand-text` / `theme.dark.brand-text`.
- Live regions: picks announce selector + element text via `aria-live="polite"`; test results and
  validation failures announce via `role="alert"` when blocking.
- Move buttons carry explicit aria-labels (`Move step 1 up` … per row); icon-only controls
  (inbox bell, chat fab) carry aria-labels (`Inbox`, `YACHAQ.AI`).
- Motion: `motion.duration.*`; `prefers-reduced-motion: reduce` → `motion.duration.reduced`
  (2.3.3 / 2.2.2). Screenshot stream pauses when the tab is hidden.
- Targets ≥24×24 CSS px on palette `Add`, step controls and decision buttons (2.5.8).
- Errors identified + described in text (3.3.1/3.3.3): invalid step fields, failed tests and
  validation errors state cause + next action inline.

## 14. Telemetry + acceptance criteria

Telemetry (to `/alerting` + audit): `scraper.builder.step_added`, `scraper.builder.element_picked`,
`scraper.builder.selector_saved`, `scraper.builder.fields_detected`, `scraper.builder.workflow_validated`,
`scraper.builder.step_tested` (+ `isolated=true`), `scraper.builder.workflow_published`,
`scraper.builder.run_draft_requested`, `scraper.builder.export_clipboard`, `scraper.builder.agent_fix_proposed`,
`scraper.ws.disconnected`. Every event carries tenant, actor (user/agent), workflow id, `audit_id`.

| AC | Statement |
|---|---|
| AC-06D-001 | The browser canvas loads and streams over `ws/scraper/visual/` with the `ws/scraper/visual connected` indicator; Go · Reload · Screenshot · Detect act on the URL field value and `Detect` renders extract pills from the `detected` event. |
| AC-06D-002 | Clicking a canvas element opens the pick overlay, saves the selector into the inspector and the step ("pick elemento → selector"), and the receipt note states the agent may reuse it for the same site and an equivalent step. |
| AC-06D-003 | All eleven palette rows (Navigate · Click · Scroll · Wait · Extract · Enter text · Hover · Paginate · Screenshot · Condition · Loop) each offer `Add` and insert a typed step into the workflow list with its fields editable in the inspector. |
| AC-06D-004 | `Test` / `Test step` run one step in isolation in the browser harness, render `ran_at` / `rows out` / `result` in the Last test block, and never write to production tables ("no escribe en prices_ec"). |
| AC-06D-005 | The Selectors mapping shows per-selector health (type, match ratio like `3/3` / `2/3`, origin `picked en canvas`, fallback) and the Selector guard shows `stability`, `pages matched` and `fallback` — icon + text, never color alone. |
| AC-06D-006 | `Validate workflow` runs against fixtures and flips the `validate OK` pill; `Run draft` cannot execute before the human approval gate (J4) approves, and `Publicar workflow` is human-only. |
| AC-06D-007 | `Export JSON` / `Import JSON` round-trip shipped step fields (action/url/selector/text/times/wait_ms/amount/direction) identically, and the export surface renders `spec-only · gap: clipboard-only — not persisted in /scraper/v2/workflows` (parity `06 AC-06-003`). |
| AC-06D-008 | REJECT-SELF is enforced twice for the agent lane: publish and run-approval affordances are hidden for the requester-agent (AC-AG-003) and the service refuses the calls fail-closed with a denial receipt. |
| AC-06D-009 | Step reorder works via the `Move step N up` / `Move step N down` aria-labeled buttons (and `↑`/`↓`), and `Backspace` removes a step with an undo toast whose undo is recorded as a new receipt (`revert step`). |
| AC-06D-010 | Workflow lifecycle pills render `unpublished draft` → `validate OK` → `published` → `running` truthfully; a failure returns to draft with a receipt and nothing auto-publishes. |
| AC-06D-011 | JWT↔`X-Tenant-ID` mismatch renders the hard 403 denial card and policy-store outage renders the degraded fail-closed banner disabling `Run draft` and `Publicar workflow` (parity `06 AC-06-005/006`). |
| AC-06D-012 | `ws/scraper/visual/` drop sets the canvas `Offline` badge within `motion.duration.slow`, disables mutating controls, and restores without losing the current step list (parity `06 AC-06-009`). |
