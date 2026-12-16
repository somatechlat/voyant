# VOYANT-DESIGN-11 — UI Stack Standard (One Code, All Platforms)

**Compliance:** ISO/IEC/IEEE 29148:2018 · ISO/IEC 25010:2023 (performance · portability · maintainability)
**Status:** Normative standard of record for ALL Voyant UI/UX implementation. Supersedes ad-hoc
stack choices. Decision date 2026-12-15. This is the only approved UI stack; deviations require a
recorded ADR + lead approval.
**Parent docs:** `02-UIUX-SPEC.md` · `03-COMPONENTS.md` · `tokens/voyant-tokens.json` (SSOT).

---

## 1. The decision in one page

> **TypeScript (strict) + Vue 3 + Vite + Tauri 2 = ONE codebase → Web · macOS · Windows · Linux · iOS · Android.**

| Layer | Standard | Why (the short version) |
|---|---|---|
| Language | **TypeScript 5.x, `strict: true`** | The user mandate; contracts with the 505-endpoint API are typed end-to-end |
| UI framework | **Vue 3.5+ — Composition API, `<script setup lang="ts">`** | The user mandate; fastest modern reactive UI; SFC = template+logic+style in one spec-mappable unit |
| Build | **Vite 7** | Instant HMR, native ESM, first-class Vue/Tauri integration |
| State | **Pinia** (setup stores) | Typed, devtools, SSR-ready; one store per domain (agents, approvals, receipts…) |
| Routing | **Vue Router 4** (typed routes) | 26 live routes + deep-link contract from screens/03 |
| **All-platform shell** | **Tauri 2** | ONE codebase → desktop (mac/win/linux) + mobile (iOS/Android); web = same app as PWA. ~10MB binaries, Rust core, capability permissions = fail-closed by default |
| Web target | Same Vue app, PWA (`vite-plugin-pwa`) | No separate web build |
| API access | **openapi-typescript** generated client + **ofetch** | Zero hand-typed endpoints; contract drift = compile error |
| Validation | **Zod** (shared schemas) | Runtime + type-level checks on every agent-facing payload |
| Server state | **@tanstack/vue-query** | Cache, refetch, optimistic updates + rollback (MI-05) |
| i18n | **Vue I18n** (ES-EC default · EN · Kichwa) | Per `07-CONTENT-I18N.md` SR-01…SR-14 |
| Charts | **Apache ECharts** (canvas) | XY/pivot/lineage/metric families; GPU-fast at 10k nodes (N-05) |
| Code/SQL editor | **Monaco** (already shipped in console) | SQL console, diffs, JSON viewers |
| Styling | **tokens.css** (generated from `voyant-tokens.json`) + scoped `<style>` | SSOT gate: zero raw hex in components (N-08) |
| Icons | Material Symbols Outlined | The Yachaq design language |
| Testing | **Vitest** (unit) · **Playwright** (e2e, web + Tauri) · **axe-core** (a11y) | Per `02 §9` test strategy |
| Lint/format | ESLint 9 flat + Prettier + `vue-tsc` | CI gate |
| Monorepo | **pnpm workspaces + Turborepo** | Shared packages across app + e2e + token pipeline |

## 2. The one-code matrix (what "all platforms" means)

| Target | Artifact | From |
|---|---|---|
| Web | PWA (same bundle) | `apps/console` |
| macOS / Windows / Linux | Tauri 2 desktop (≤10MB installer) | `apps/console` + `src-tauri` |
| iOS / Android | Tauri 2 mobile (native shells) | same `src-tauri` targets |
| Yachaq companion phone app | Same app, 390px breakpoint (tokens `layout.*`) | same codebase |

The console (1440px), tablet (768px) and companion phone UI (390px) are **breakpoints of one app**,
not three apps. The mockup gallery (`docs/design/mockups/`) is the visual contract for all of them.

## 3. Why not the alternatives (rejected, recorded)

| Option | Verdict | Reason |
|---|---|---|
| Electron + Vue | REJECTED | 150MB+ installers, 3–5× RAM of Tauri, no mobile targets |
| Capacitor + Quasar | REJECTED (close 2nd) | Good mobile story but desktop is Electron-shaped; Quasar's component set would fight our token SSOT + `03-COMPONENTS.md` contracts |
| Ionic + Vue | REJECTED | UI kit conflicts with the Yachaq design language; webview-perf ceilings |
| React Native / Expo | REJECTED | Not Vue; two mental models with our web code |
| Flutter / Dart | REJECTED | Not TypeScript; user mandate |
| Keep Lit 3 console + separate mobile app | REJECTED | Two codebases, two design systems — exactly the problem this standard kills |
| .NET MAUI / Kotlin Multiplatform | REJECTED | Not TS/Vue; no web parity |

**Honesty note:** the shipped console today is **Lit 3 + TS** (`dashboard/`, 16,674 LOC, 42 view
modules). This standard supersedes it; migration is strangler-style per §8 — every Lit view keeps
serving until its Vue replacement passes the same e2e + a11y gates. Nothing is deleted early.

## 4. Monorepo layout (target)

```
apps/console/            # Vue 3 app (all targets)
  src-tauri/             # Tauri 2 shell (desktop + iOS + Android)
packages/tokens/         # voyant-tokens.json → tokens.css / tokens.ts (generated)
packages/ui/             # component library per 03-COMPONENTS.md (data-testid contract)
packages/api-client/     # openapi-typescript generated client (505 endpoints)
packages/e2e/            # Playwright + axe (journeys J1–J8)
scripts/design/          # generate_design_tokens.py · check_design_tokens.py (gate)
```

## 5. Coding standards (enforced by lint + CI)

1. `<script setup lang="ts">` + Composition API only (Options API forbidden).
2. `strict: true`, `noUncheckedIndexedAccess: true`; no `any` without a justified `eslint-disable` + comment.
3. Every component consumes tokens by name (`var(--theme-…)`) — raw hex = build failure (N-08).
4. Every interactive element ships the `data-testid` from `03-COMPONENTS.md` (Playwright contract).
5. Every async surface renders the 9-state matrix from the screen spec (empty → i18n).
6. Fail-closed rendering: DENY/degraded states show real API verdicts, never optimistic grants (N-02).
7. Stores are domain-scoped Pinia setup stores; components never call `ofetch` directly (goes through `packages/api-client`).
8. A11y is part of done: ARIA contract per component (`04-ACCESSIBILITY.md`), keyboard per `05`.

## 6. Design-token pipeline (single source of truth)

`docs/design/tokens/voyant-tokens.json` (DTCG) → `scripts/design/generate_design_tokens.py` →
`packages/tokens/tokens.css` + `tokens.ts` (never hand-edited) → consumed by `packages/ui`.
Gate `check_design_tokens.py` fails CI on any raw hex outside the token file.
*UX-1 reconciliation: the token file is updated to the Yachaq design language
(brand `#FF4D00` · ink `#050505` · niebla grays · Geist/Inter/JetBrains Mono) before code unfreezes.*

## 7. API contract layer

- Generate `packages/api-client` from the OpenAPI/Django Ninja surface (505 endpoints pinned in `doc_counts.json`).
- Zod schemas for every **agent-facing** payload (intent, mcp-gateway, approvals, receipts) — fail-closed parsing.
- Typed WS client for `/ws/*` streams (screen 10/01 live feeds).
- The UI renders exactly the API verdict (N-02): contract tests assert parity.

## 8. Migration plan (Lit → Vue, strangler)

| Phase | Scope | Gate to proceed |
|---|---|---|
| M-0 | Monorepo scaffold + tokens pipeline + `packages/ui` skeleton + Tauri 2 shell boots | CI green |
| M-1 | Shell & nav + auth + agent rail (screens 00/13) around existing Lit views (mount as micro-frontends) | e2e smoke + axe |
| M-2 | P0 screens in Vue: Mission Control · Approvals · Agents/Grant Studio · Receipts (01/14/07/15) | J2/J3 journeys pass |
| M-3 | Remaining routes, one view at a time (route parity table in `06-TRACEABILITY.md`) | per-view e2e |
| M-4 | Tauri desktop targets → Tauri mobile targets (Yachaq companion breakpoints) | device matrix QA |
| M-5 | Delete Lit views (only when parity-certified) | doc-truth + count gates |

## 9. Performance budgets (N-04/N-05 made concrete)

| Metric | Budget |
|---|---|
| P95 first-meaningful-render (4G) | ≤2.0s |
| Route switch | ≤300ms |
| Tauri cold start (desktop) | ≤1.0s |
| Table virtualization | 100k rows scroll ≥55fps |
| Graph render | 10k nodes interactive |
| Desktop installer size | ≤15MB |

## 10. Traceability

| Item | Binding |
|---|---|
| Component contracts | `03-COMPONENTS.md` `data-testid` API (stable across Lit→Vue) |
| Screen specs | `screens/00…15` — mocks in `docs/design/mockups/` are the visual contract |
| Quality model | `02-UIUX-SPEC.md` §5 N-04/05/06/08/13/14 = this doc's budgets |
| Test slots | `06-TRACEABILITY.md` (unit-vitest slots unlock at M-0) |
| Change control | Stack changes require ADR in `docs/plans/` + lead approval; this doc updated in the same commit |
