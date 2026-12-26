# VOYANT-DESIGN-11 — UI Stack Standard (Code Truth)

**Compliance:** ISO/IEC/IEEE 29148:2018 · ISO/IEC 25010:2023 (performance · portability · maintainability)
**Status:** Normative standard of record for ALL Voyant UI/UX implementation. **Code is the source of truth** (user ruling 2026-12-25): the standard records the stack that is actually shipped and tested.
**Parent docs:** `02-UIUX-SPEC.md` · `03-COMPONENTS.md` · `tokens/voyant-tokens.json` (SSOT).

---

## 1. The decision in one page

> **TypeScript (strict) + Lit 3 web components + Vite 7 = ONE web console (`dashboard/`) → Web (all screen sizes: 1440 / 768 / 390).**

| Layer | Standard | Why (the short version) |
|---|---|---|
| Language | **TypeScript 5.x, `strict: true`** | The user mandate; contracts with the 505-endpoint API are typed end-to-end |
| UI framework | **Lit 3 web components** (`@customElement`, shadow DOM disabled app-wide) | ADR-004; shipped in `dashboard/`; framework ~5KB, custom canvases hand-built |
| Build | **Vite 7** | Instant HMR, native ESM |
| State | Component properties + `src/lib/` helpers | No external state library in code |
| Routing | **Hand-rolled router** (`src/lib/router.ts`) | 27 routes in `src/main.ts` + deep-link contract |
| Platform target | **Web console** (`dashboard/`) | Desktop/mobile shells are not in the code and are not claimed |
| API access | Typed client in `src/lib/api.ts` | Contract checked by Playwright e2e + pytest |
| i18n | `i18n` modules (ES-EC default · EN) | Per `07-CONTENT-I18N.md` SR-01…SR-14 |
| Charts | **Apache ECharts** (canvas) | XY/pivot/lineage/metric families; GPU-fast at 10k nodes (N-05) |
| Code/SQL editor | **Monaco** (already shipped in console) | SQL console, diffs, JSON viewers |
| Styling | **tokens.css** (generated from `voyant-tokens.json`) + scoped `<style>` | SSOT gate: zero raw hex in components (N-08) |
| Icons | Material Symbols Outlined | The Yachaq design language |
| Testing | **Playwright** (e2e + axe-core a11y) | Per `02 §9` test strategy |
| Lint/format | Ruff (Python) · `vite build` (frontend) | CI gate |
| Repo | Single repo (`dashboard/` + `apps/` + `tests/`) | `bun` for dashboard deps |

## 2. The one-code matrix

| Target | Artifact | From |
|---|---|---|
| Web (1440 / 768 / 390 breakpoints) | Single Vite bundle | `dashboard/` |

Desktop and mobile native shells are not in the code. They are not claimed here.

## 3. Why not the alternatives (rejected, recorded)

| Option | Verdict | Reason |
|---|---|---|
| React + React Flow + Sigma.js | REJECTED (ADR-004) | Larger bundles, framework churn, custom-canvas work is framework-independent |
| Vue 3 + Tauri 2 | REJECTED (code truth) | Not present in the code; the shipped and tested stack is Lit 3 + Vite |
| React Native / Expo | REJECTED | Not TypeScript web; two mental models |
| Flutter / Dart | REJECTED | Not TypeScript |

## 4. Repo layout (actual)

```
dashboard/               # Lit 3 + Vite console
  src/views/             # view-*.ts views (@customElement)
  src/components/        # shared components
  src/lib/               # router, api client, helpers
  e2e/                   # Playwright + axe (journeys)
docs/design/tokens/      # voyant-tokens.json → generated tokens
scripts/design/          # generate_design_tokens.py · check_design_tokens.py (gate)
```

## 5. Coding standards (enforced by lint + CI)

1. Lit 3 `@customElement` components; shadow DOM disabled app-wide (`createRenderRoot() { return this; }`).
2. `strict: true` TypeScript; no `any` without a justified comment.
3. Every component consumes tokens by name (`var(--theme-…)`) — raw hex = build failure (N-08).
4. Every interactive element ships the `data-testid` from `03-COMPONENTS.md` (Playwright contract).
5. Every async surface renders the 9-state matrix from the screen spec (empty → i18n).
6. Fail-closed rendering: DENY/degraded states show real API verdicts, never optimistic grants (N-02).
7. Components call the typed client in `src/lib/api.ts`; no raw fetch in views.
8. A11y is part of done: ARIA contract per component (`04-ACCESSIBILITY.md`), keyboard per `05`.

## 6. Design-token pipeline (single source of truth)

`docs/design/tokens/voyant-tokens.json` (DTCG) → `scripts/design/generate_design_tokens.py` →
generated CSS custom properties (never hand-edited) → consumed by `dashboard/src`.
Gate `check_design_tokens.py` fails CI on any raw hex outside the token file.

## 7. API contract layer

- Typed client in `dashboard/src/lib/api.ts` (516 REST endpoints pinned in `doc_counts.json`).
- Fail-closed parsing of **agent-facing** payloads (intent, mcp-gateway, approvals, receipts).
- WS/SSE client for `/ws/*` streams (screen 10/01 live feeds).
- The UI renders exactly the API verdict (N-02).

## 8. Migration plan

No migration is planned. The stack is the shipped `dashboard/` (Lit 3 + Vite).

## 9. Performance budgets (N-04/N-05 made concrete)

| Metric | Budget |
|---|---|
| P95 first-meaningful-render (4G) | ≤2.0s |
| Route switch | ≤300ms |
| Table virtualization | 100k rows scroll ≥55fps |
| Graph render | 10k nodes interactive |

## 10. Traceability

| Item | Binding |
|---|---|
| Component contracts | `03-COMPONENTS.md` `data-testid` API (stable across screens) |
| Screen specs | `screens/00…15` — mocks in `docs/design/mockups/` are the visual contract |
| Quality model | `02-UIUX-SPEC.md` §5 N-04/05/06/08/13/14 = this doc's budgets |
| Test slots | `06-TRACEABILITY.md` (unit-vitest slots unlock at M-0) |
| Change control | Stack changes require ADR in `docs/plans/` + lead approval; this doc updated in the same commit |
