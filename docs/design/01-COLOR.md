# VOYANT-DESIGN-01 — Brand & Color Standard ("Volcán")

**Compliance:** ISO/IEC/IEEE 29148:2018 · ISO/IEC 25010:2023 · WCAG 2.2 AA (SC 1.4.3, 1.4.11, 1.4.1) · EN 301 549
**Status:** Normative. Single source of truth for every color value is
`docs/design/tokens/voyant-tokens.json` (DTCG). This document specifies *how* those tokens are used;
it never defines a color that does not exist in the token file, and no code or mockup may contain a
hex value outside it (gate: `scripts/verification/check_design_tokens.py`).

---

## 1. Brand synthesis — yachaq.ai × somatech.dev

Both source brands share one DNA, verified from their live sites (2026-12): brand **ember orange
`#FF4D00`** (theme-color, `::selection`, scrollbars, CTAs), **ink `#050505`**, warm neutral surfaces
`#FAFAFA`/`#F5F5F5`, dark "section-inverse" impact bands, Geist Black display type (−0.06em tracking,
uppercase micro-labels), Inter body, JetBrains Mono data/code, and (somatech) Libre Baskerville
italic as an editorial voice. Voyant's shipped `globals.css` already centers on `#FF4D00` — the
fusion is a *systematization*, not a rebrand.

**Creative direction — "Volcán":** Andean volcanic elegance. Warm ember heat against cooled
obsidian and mist, with a gold-leaf accent and a deep quebrada (canyon) teal. Uniform OKLCH-derived
ramps give perceptual elegance; hairline rules, pill CTAs, and generous whitespace give simplicity.

## 2. Core palette (ramps in the token file)

| Token ramp | 50 → 900 voice | Role |
|---|---|---|
| `color.ember` | `#FFF3ED → #FF4D00 → #6E2000` | Brand: CTAs, active, selection, focus |
| `color.obsidiana` | `#F4F6F8 → #0B1220` | Cool neutral: dark surfaces, display ink |
| `color.niebla` | `#FAFAFA → #191817` | Warm neutral: light surfaces, body text |
| `color.latón` | `#FFF9EB → #3D280C` | Gold accent: highlights, annotations, eval badges |
| `color.quebrada` | `#E9F7F5 → #082B2A` | Deep teal: secondary series, lineage edges |
| `color.sangre` | `#FDECEC → #4A1310` | Danger (never brand; never sole signal) |
| `color.verde` / `color.azul` | calm green / info blue ramps | Success · informational |
| `color.ink` / `color.paper` | `#050505` / `#FFFFFF` | Literal source-brand ink & card base |

## 3. Semantic themes (what components actually consume)

Components consume **only** `theme.light.*` / `theme.dark.*` names (see token file). Key mappings:

| Semantic | Light | Dark | Note |
|---|---|---|---|
| brand / brand-hover | ember-500 / ember-600 | ember-400 / ember-300 | Dark theme lifts brand one step for ≥3:1 UI contrast |
| brand-text (links) | ember-700 | ember-300 | AA small text both themes |
| text-primary / secondary / muted | ink / niebla-600 / niebla-500 | #FAFAFA / #A8B2BD / #7C8794 | |
| surface-page / card / elevated | niebla-100 / paper / paper | #0A0B0D / #121417 / #1B1F24 | |
| surface-inverse | ink (`#050505`) | niebla-50 | The source-sites' dark impact bands |
| success / warning / danger / info | verde-500 / latón-500 / sangre-600 / azul-500 | lifted 300-steps | Each has a `-bg` wash |
| selection | ember-500 | ember-500 | `::selection` signature |
| border / border-focus | niebla-200 / ember-500 | #262B31 / ember-400 | Focus ring: 2px + 2px offset (WCAG 2.4.7) |

## 4. Contrast compliance matrix (WCAG 2.2 SC 1.4.3 / 1.4.11)

Verified pairs — ratios computed with the WCAG 2.x relative-luminance formula at token-frozen
values (2026-12-15); recompute on any token change and update this table in the same commit:

| Pair | Ratio | Requirement | Verdict |
|---|---|---|---|
| text-primary (ink) on surface-page (light) | 18.7:1 | ≥4.5:1 | PASS |
| text-secondary (niebla-600) on paper | 5.55:1 | ≥4.5:1 | PASS |
| text-muted (niebla-500) on paper | 3.62:1 | ≥3:1 large/UI only | PASS (never small body copy) |
| brand-text (ember-700) on paper | 5.5:1 | ≥4.5:1 | PASS |
| white on ember-500 fill | 3.33:1 | ≥3:1 large text (≥24px / ≥18.66px bold) | PASS for large CTA labels only |
| white on ember-700 fill | 5.5:1 | ≥4.5:1 | PASS (small text on brand fills uses ember-700 bg) |
| ink on ember-500 fill (alt CTA variant) | 6.13:1 | ≥4.5:1 | PASS |
| text-primary (#FAFAFA) on dark card | 17.7:1 | ≥4.5:1 | PASS |
| brand-text (ember-300) on dark card | 9.65:1 | ≥4.5:1 | PASS |
| danger (sangre-600) on paper | 6.54:1 | ≥4.5:1 | PASS |
| status badge text (700-steps on 50-washes) | verde 8.75 · latón 7.08 · sangre 7.69 · azul 8.28 | ≥4.5:1 | PASS |
| dark-theme status (300-steps on dark card) | verde 8.19 · latón 11.13 · sangre 6.67 · azul 7.52 | ≥4.5:1 | PASS |
| ember-700 on ember-50 wash | 5.09:1 | ≥4.5:1 | PASS |

**Rules derived from the measurements:** (1) small text on ember fills → ember-700 background with
white text (5.5:1); large display CTA labels may use white on ember-500 (3.33:1). (2) Status badges
use the **700-step on 50-wash** (light) and **300-step on dark card** (dark) — the 500-steps fail
4.5:1 on washes (e.g. latón-500 on latón-50 = 3.43:1). (3) Any *new* pair must be computed and
added here before use.

## 5. Data-visualization color grammar

- Categorical series use `viz.1…viz.12` **in order** (CVD-safe first three: ember/teal/gold).
- Sequential/heat scales derive from a single ramp (ember for emphasis, quebrada for volume).
- Diverging: quebrada ↔ sangre with niebla at zero.
- **WCAG 1.4.1:** color never encodes meaning alone — pair with icon, label, pattern, or shape
  (status badges carry glyphs; charts carry direct labels; lineage edges carry arrowheads + labels).
- Print/mono fallback: pattern fills + direct labels; `color.ink` hairlines.

## 6. Forbidden combinations & misuse

| Forbidden | Why |
|---|---|
| Raw hex outside `voyant-tokens.json` | SSOT gate violation |
| `color.sangre` as brand accent | Danger must stay meaningful |
| ember-500 small text on paper (<3:1) | Fails 1.4.3; use brand-text (ember-700) |
| Muted text for instructions/empty-state copy | Use editorial voice (Libre Baskerville italic) instead |
| Dark theme = simple inversion | Use the mapped dark tokens (brand lifts, washes re-tuned) |
| Purple `#6C5CE7` legacy accent (old `design/mockups`) | Deprecated; conflicts with brand — replaced by Volcán |

## 7. Theming & accessibility posture

- `data-theme="dark"` on `<html>`; both themes are first-class (the source sites' dark bands
  promoted to a full theme). Theme tokens resolve via generated `tokens.css`.
- Reduced motion: durations collapse to `0ms` (token `motion.duration.reduced`).
- 200% zoom, high-contrast/forced-colors: rely on system colors + `border` token hairlines.
- ES-EC / EN / Kichwa copy: see `07-CONTENT-I18N.md` (forthcoming) — color-independent status text.

## 8. Traceability

| Item | Location |
|---|---|
| Token SSOT (DTCG) | `docs/design/tokens/voyant-tokens.json` |
| Generated artifacts | `dashboard/src/styles/generated/tokens.css` + `tokens.ts` (never hand-edit) |
| Generator / drift gate | `scripts/design/generate_design_tokens.py` · `scripts/verification/check_design_tokens.py` |
| Component usage rules | `docs/design/03-COMPONENTS.md` (forthcoming) |
| Mockups consume tokens by name | `docs/design/screens/*` + `docs/design/mockups/` |
