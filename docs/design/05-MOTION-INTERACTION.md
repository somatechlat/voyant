# VOYANT-DESIGN-05 — Interaction & Motion Standard

**Compliance:** ISO/IEC/IEEE 29148:2018 · ISO 9241-11 · WCAG 2.2 AA
**Status:** Normative for every Voyant surface (26 live routes + `spec-only` screens). This doc
governs *how things move and respond*; it defines no visual constant of its own. Every duration,
easing, focus, spacing and z-layer value is referenced **by token name** from
`docs/design/tokens/voyant-tokens.json`; raw hex or numeric style values outside the token file are
a gate violation (`scripts/verification/check_design_tokens.py`). Behavior is normative, pixels are
not: where this doc says "behavior", `03-COMPONENTS.md` and `screens/*` own the rendering.

---

## 1. Scope, sources & supersession

| Source | What this doc takes from it |
|---|---|
| `tokens/voyant-tokens.json` → `motion.*`, `border.*`, `zIndex.*`, `layout.*`, `spacing.*`, `typography.*` | every constant below, by name |
| `02-UIUX-SPEC.md` §4 U-03/U-05, §5 N-02/N-09/N-10, §6 A-03…A-06 | interaction contracts, fail-closed posture, focus/reduced-motion requirements |
| `screens/00` §5–6 (shell state matrix, keyboard map) · `screens/01` (Freeze) · `screens/03` (drill-down, compare) · `screens/04`/`05` (canvas drag) · `screens/11` (drag-drop grid, cross-filter) · `screens/14` (approval re-order, countdown) · `screens/15` §10/§14 (undo, conflict gap register) | per-catalog behavior |
| `dashboard/src/lib/keyboard.ts` + `dashboard/src/styles/globals.css` | shipped behavior being superseded (below) |

### 1.1 Supersession map — shipped `--anim*` → tokens

`globals.css` ships a partial motion layer. It is **superseded** by `motion.*` tokens; the mapping is
lossless for durations and an upgrade for easings and coverage:

| Shipped (`globals.css`) | Superseding token | Note |
|---|---|---|
| `--anim-fast` (120ms) | `motion.duration.fast` | identical value |
| `--anim-normal` (200ms) | `motion.duration.normal` | identical value |
| `--anim-slow` (300ms) | `motion.duration.slow` | identical value |
| (no shipped equivalent) | `motion.duration.deliberate` (500ms) | large-surface tier required by theme flip / panel slide |
| (no shipped equivalent) | `motion.duration.reduced` (0ms) | reduced-motion tier; shipped CSS has no `prefers-reduced-motion` block |
| `--ease` | `motion.easing.standard` | shipped bezier is replaced by the token value |
| `--ease-bounce` | `motion.easing.bounce` | identical role (settle/overshoot) |
| (no shipped equivalent) | `motion.easing.emphasized` | entrance/decelerate (panels, palette) |
| `.animate-fade/.animate-slide-up/.animate-slide-right/.animate-pulse/.animate-spin` | catalog entries MI-08…MI-12 below | utility classes give way to named micro-interactions with fixed token bindings |

Rule: **no new `--anim*` or ad-hoc `transition:` values.** Every transition/animation binds a
`motion.duration.*` + `motion.easing.*` pair from §2.

## 2. Motion token vocabulary

| Token | Value | Role |
|---|---|---|
| `motion.duration.fast` | 120ms | direct-manipulation feedback: hover, press, focus, chips, toasts in |
| `motion.duration.normal` | 200ms | small component state change: menus, tooltips, toggles, rollback |
| `motion.duration.slow` | 300ms | contained transitions: drawers' inner content, data swaps, skeleton entrance |
| `motion.duration.deliberate` | 500ms | large surface transitions: panel slide, theme flip, palette, route canvas |
| `motion.duration.reduced` | 0ms | the only legal value under `prefers-reduced-motion: reduce` |
| `motion.easing.standard` | `motion.easing.standard` | default for state changes (color, opacity, small transforms) |
| `motion.easing.emphasized` | `motion.easing.emphasized` | entrances that arrive and settle (panels, palette, drill-down) |
| `motion.easing.bounce` | `motion.easing.bounce` | settle after direct manipulation (drop, undo-return, drag snap) |

### 2.1 Duration/easing → transition usage table (normative)

| Transition | Duration | Easing |
|---|---|---|
| Hover color/shadow on controls, rows, cards | `motion.duration.fast` | `motion.easing.standard` |
| Press/active state (fill, shadow collapse) | `motion.duration.fast` | `motion.easing.standard` |
| Focus ring appearance | `motion.duration.fast` | `motion.easing.standard` |
| Dropdown / context menu open+close | `motion.duration.normal` | `motion.easing.emphasized` |
| Tooltip show/hide | `motion.duration.fast` | `motion.easing.standard` |
| Toast enter / exit | `motion.duration.normal` / `motion.duration.fast` | `motion.easing.emphasized` / `motion.easing.standard` |
| Chip/badge state flip (status → status) | `motion.duration.fast` | `motion.easing.standard` |
| Cross-filter selection highlight | `motion.duration.fast` | `motion.easing.standard` |
| Cross-filter dependent-widget data swap | `motion.duration.slow` | `motion.easing.standard` |
| Drill-down → detail drawer open | `motion.duration.slow` | `motion.easing.emphasized` |
| Detail drawer close | `motion.duration.normal` | `motion.easing.standard` |
| Panel slide (independent full panel) | `motion.duration.deliberate` | `motion.easing.emphasized` |
| Command palette open / close | `motion.duration.deliberate` / `motion.duration.normal` | `motion.easing.emphasized` / `motion.easing.standard` |
| Theme flip (color interpolation across surfaces) | `motion.duration.deliberate` | `motion.easing.standard` |
| Optimistic "pending" chip appear | `motion.duration.fast` | `motion.easing.standard` |
| Optimistic rollback (value snap-back) | `motion.duration.normal` | `motion.easing.standard` |
| Undo-toast countdown ring/linear drain | countdown window (constant, MI-06) | **none** (rate is semantic, never eased) |
| Determinate progress width updates | `motion.duration.slow` | `motion.easing.standard` (per update; the fill rate itself is linear) |
| Indeterminate loader loop | loop constant (MI-07) | `motion.easing.standard` |
| Skeleton entrance / sweep loop | `motion.duration.slow` / loop constant (MI-08) | `motion.easing.standard` |
| Drag lift (ghost + scale) | `motion.duration.fast` | `motion.easing.standard` |
| Drag drop settle / invalid-drop return | `motion.duration.normal` | `motion.easing.bounce` / `motion.easing.emphasized` |
| Agent-stream chunk reveal (per chunk opacity) | `motion.duration.fast` | `motion.easing.standard` |
| Freeze/kill state flip (safety status) | **none — immediate** (MI-13) | — |
| Route canvas swap | `motion.duration.deliberate` | `motion.easing.emphasized` |

## 3. `prefers-reduced-motion` posture (A-06, WCAG 2.3.3 / 2.2.2)

Under `prefers-reduced-motion: reduce`, **every duration in §2.1 resolves to
`motion.duration.reduced` (0ms)** — one token swap, no per-component exceptions. Behavioral
equivalents replace movement:

| Interaction | Reduced-motion replacement |
|---|---|
| Skeleton shimmer (MI-08) | static placeholder surface, no sweep |
| Indeterminate loader (MI-07) | static "working…" label + step list; no spin |
| Agent-stream reveal (MI-12) | complete message rendered at once |
| Panel slide / palette / drill-down (MI-09, MI-11, IC-02) | instant show/hide; focus still moves correctly |
| Theme flip (MI-10) | instant token swap |
| Drag (MI-02) | allowed; no lift scale/ghost animation — position updates on drop |
| Undo countdown (MI-06) | countdown text updates discretely; ring drains without transition |
| Freeze state flip (MI-13) | unchanged — it is already immediate |

Rules: (1) never encode meaning in motion alone (an entrance that carries status must also carry
text/glyph); (2) reduced motion removes *decoration*, never *feedback*; (3) the shipped
`globals.css` has no reduced-motion block — the posture is enforced at the token gate and at
component review until the generated `tokens.css` layer ships it.

## 4. Micro-interaction catalog (MI-01…MI-13)

One block each: **Trigger → Behavior → Tokens → A11y**. `spec-only` marks forward surfaces.

### MI-01 Hover / focus / press
**Trigger** pointer hover, keyboard focus, pointer/key press on any interactive control.
**Behavior** hover raises contrast (border → `theme.*.border-hover`, surface → `theme.*.surface-card-hover`); press collapses `shadow.sm`→`shadow.xs` and fills with the state color; press never moves layout geometry. Focus always wins over hover.
**Tokens** `motion.duration.fast` + `motion.easing.standard`; `theme.*.border-focus`; `shadow.xs/sm`.
**A11y** every hover affordance has a focus + keyboard equivalent (WCAG 2.1.1); no hover-only information (`screens/00` §6).

### MI-02 Drag-and-drop (canvas nodes; approvals re-order)
**Trigger** pointer-down + move on a graph/pipeline node (`screens/04` "Drag to create link", `screens/05` `_dragNode`), a dashboard widget (`screens/11`), or an approval/queue row re-order.
**Behavior** lift: ghost + slight scale + `shadow.lg`; live drop-target outline on valid targets; invalid targets show refused affordance and the item returns to origin; drop settles into the grid/list slot; canvas-drag = pan, wheel = zoom, `Fit` resets (`screens/05` §5). Re-order commits only on drop and toasts the audit action.
**Tokens** lift `motion.duration.fast` + `motion.easing.standard`; settle `motion.duration.normal` + `motion.easing.bounce`; invalid return `motion.easing.emphasized`; `shadow.lg/md`.
**A11y** drag is **never the only path** (`screens/00` §6): keyboard alternatives are mandatory — `+` add / arrows move / `Shift+arrows` resize (`screens/11`), menu actions for node create/wire (`screens/05` §7), `screens/11` AC-11-013 requires keyboard-only parity.

### MI-03 Cross-filter selection
**Trigger** click/`Enter` on a chart mark, pivot cell, or filter pill (`screens/11` pivot cross-filter click — cross-chart filtering is `spec-only` Contour parity).
**Behavior** the selected mark/row highlights and becomes a visible, removable filter chip in the filter bar; linked widgets re-query and swap content; chip removal restores prior scope; selection is URL-addressable (deep link restores it).
**Tokens** highlight `motion.duration.fast`; data swap `motion.duration.slow`; `theme.*.brand` / `theme.*.brand-wash` for the selected mark, `theme.*.selection` for text selection.
**A11y** selection announced once via `aria-live="polite"` ("filter applied: …, N widgets updated"); chips are real buttons with labels; selected state carries text/shape, never color alone (WCAG 1.4.1).

### MI-04 Drill-down
**Trigger** `Enter`/click on a result row, lineage node, or failing sample (`screens/03` result drill-down — live; `screens/05` SQL drill).
**Behavior** detail drawer (`layout.detail-panel-width`) slides in over the canvas without losing canvas state; breadcrumb + URL update (evidence deep link); `Esc`/back closes and restores prior focus; nested drill pushes one level and the drawer header shows the return path.
**Tokens** open `motion.duration.slow` + `motion.easing.emphasized`; close `motion.duration.normal`; `shadow.lg`; `zIndex.overlay`.
**A11y** drawer is a labelled region; focus moves in on open and returns to the triggering row on close; row context is preserved for screen readers ("row 12 of 480").

### MI-05 Optimistic update + rollback
**Trigger** any reversible local mutation (toggled setting in a form, filter, column show/hide, local row pin).
**Behavior** the UI shows the post-state instantly with a **`pending` chip**; on server verdict the chip resolves; on failure the value snaps back to the server truth and an error toast names the failure and request id. **Contract bound:** never optimistic for grants, tool verdicts, approvals, run/status outcomes, or any fail-closed surface (N-02, AC-AG-005, `screens/14` AC-14-004) — those render only the API verdict.
**Tokens** chip `motion.duration.fast`; rollback `motion.duration.normal` + `motion.easing.standard`; `theme.*.warning`/`warning-bg` for pending, `theme.*.danger` for rollback notice.
**A11y** pending state carried by text + glyph; rollback announced `aria-live="polite"`; rollback never silently eats user input — the failed value stays recoverable (copy affordance in the toast).

### MI-06 Undo toast w/ countdown
**Trigger** a reversible write completes (step removal `screens/06`, widget delete, comment, local reversible edits) or an undo single is offered (`screens/15` F-15-03, `spec-only` surface over the live engine).
**Behavior** toast at `zIndex.toast` enters with the action summary + `Undo` + a **10 s countdown** (constant defined here; the drain is linear — rate is semantic and must not be eased); `Undo` fires the inverse and the toast resolves to "undone — inverse receipt written"; expiry auto-dismisses without side effects; one toast stack, newest on top, max 3 visible, older collapse to a count. Undo flows stay two-step: inverse preview first, then confirm (`screens/15` §6).
**Tokens** enter `motion.duration.normal` + `motion.easing.emphasized`; exit `motion.duration.fast`; `zIndex.toast`; `theme.*.surface-inverse` band or `theme.*.surface-elevated`; countdown via `typography.family.mono`.
**A11y** the toast is keyboard-focusable and reachable (never hover-only); `Undo` is the first focus stop; countdown announced once at 5 s remaining, not per tick (WCAG 2.2.x); `Esc` dismisses without undoing.

### MI-07 Progress & determinate/indeterminate loaders
**Trigger** bounded work (run progress, import, workflow status) or unbounded work (query, stream connect).
**Behavior** determinate: fill bar or numeric percent bound to real progress; **never fake percent** — if the server cannot bound the work, use the indeterminate form. Indeterminate: loop bar/spinner with a step label ("resolving policy…"). Never a spinner inside a table body (tables use skeletons, `screens/00` §5).
**Tokens** update `motion.duration.slow` + `motion.easing.standard`; loop constant (indeterminate loop is a named constant of this standard, not a token); `theme.*.brand` fill on `theme.*.surface-input` track.
**A11y** `role="progressbar"` with `aria-valuenow/min/max` (determinate) or `aria-busy` (indeterminate); text alternative always present; under reduced motion the loop is replaced by static "working…" + step list.

### MI-08 Skeleton shimmer
**Trigger** any list/table/canvas enters the **loading** state (`screens/00` §5: "never spinners on tables").
**Behavior** placeholder rows/cards fade in on `theme.*.surface-card-hover` blocks; a single low-contrast sweep travels the block on a 1.2 s loop constant; skeleton layout mirrors the real layout (no content jump on resolve); content replaces the skeleton with `motion.duration.slow` opacity only.
**Tokens** entrance `motion.duration.slow`; sweep loop constant; `theme.*.surface-card-hover` / `theme.*.surface-input`.
**A11y** container `aria-busy="true"` + polite "Loading…"; skeleton rows are `aria-hidden`; reduced motion kills the sweep (static placeholders remain).

### MI-09 Panel slide (drawer / slide-over / detail panel)
**Trigger** opening the detail drawer, agent-rail expansion, config slide-over (`screens/11`), receipt drawer (`screens/15`).
**Behavior** panel translates in from its edge over the canvas; the underlying surface stays mounted and keeps scroll/state; close reverses the same path; stacking obeys `zIndex.overlay` (under `zIndex.modal`).
**Tokens** `motion.duration.deliberate` + `motion.easing.emphasized` (open); `motion.duration.normal` + `motion.easing.standard` (close); `shadow.lg`/`shadow.glass`; `layout.detail-panel-width`.
**A11y** focus trapped inside while open and restored to the invoker on close (`screens/11`: "slide-over traps focus and restores it"); `Esc` dispatches `voyant:escape` (shipped `keyboard.ts`); labelled with its title (`aria-labelledby`).

### MI-10 Theme flip
**Trigger** theme toggle in the shell governance strip (`screens/00` §3, region F).
**Behavior** `data-theme` flips on `<html>`; all semantic `theme.light.*`/`theme.dark.*` tokens cross-fade together (one interpolation pass — no per-widget stagger); persisted preference; charts re-resolve `viz.*` colors in the same pass.
**Tokens** `motion.duration.deliberate` + `motion.easing.standard`; colors strictly via `theme.*` names (`01-COLOR.md` §3).
**A11y** toggle is a labelled two-state control announcing "Dark theme on/off"; no flash of unthemed content on load (theme applied pre-paint); reduced motion = instant swap.

### MI-11 Command palette open
**Trigger** `⌘K`/`Ctrl+K` chord (global — see §6.3), or palette affordance in the top bar.
**Behavior** overlay at `layout.command-palette-width`, groups **Navigate · Objects · Commands** (`screens/00` F-00-04, `spec-only`); type-ahead filters immediately (debounce 200 ms — `motion.duration.normal` family, `screens/03` §3 parity); `↑/↓` move, `Enter` executes, `Esc` closes restoring prior focus; destructive commands (e.g. `Freeze all agents`) never execute directly — they route to their typed confirmation (AC-00-004).
**Tokens** open `motion.duration.deliberate` + `motion.easing.emphasized`; scrim `shadow.glass`; `zIndex.modal`.
**A11y** combobox pattern (`aria-expanded`, `aria-activedescendant`, results count in a polite live region); input keeps focus for the palette's whole lifetime.

### MI-12 Agent-stream token-by-token reveal
**Trigger** the agent rail streams an answer (`screens/00` region D, `spec-only` surface).
**Behavior** text arrives in small chunks (token/phrase groups) with per-chunk opacity at `motion.duration.fast`; a streaming caret marks the live end; the stream **composes into the final message** — no layout jitter (reserved line box), scroll follows only when the user is already at the bottom; on completion the caret disappears and the receipt/citation badges resolve (`screens/09` F-09-05).
**Tokens** chunk `motion.duration.fast` + `motion.easing.standard`; rail `shadow.glass`; quotes `typography.family.editorial`.
**A11y** the live message region is `aria-live="off"` while streaming and flips to `aria-live="polite"` **once** on completion (never announce per token); under reduced motion the whole message renders at once (§3); streaming text is selectable and copyable throughout.

### MI-13 Kill-switch (Freeze) immediate-state feedback
**Trigger** `Freeze all agents` / `Freeze agent` / `Kill session` (`screens/01` F-01, `⌘⇧F` → typed confirmation `FREEZE <tenant-id>`).
**Behavior** on confirm, the control **flips state immediately — no transition, no easing theater**: fleet/agent status turns frozen, all write affordances disable, in-flight items stamp `frozen-before`/`frozen-after`, and the fail-closed banner appears in one state commit. Confirmation error (wrong typed token) keeps the dialog open. Lift-freeze requires its own typed reason (`screens/01`).
**Tokens** no motion tokens (immediate); `theme.*.danger`/`danger-bg` frozen band, `theme.*.warning` for in-flight markers; `zIndex.modal` for the typed confirm.
**A11y** after commit, **one** assertive announcement ("Fleet frozen — N sessions paused") plus persistent visible state (never rely on the announcement alone); focus moves to the frozen-state banner control so keyboard users land on the truth.

## 5. Interaction contracts

### IC-01 Cross-filtering model
A cross-filter is a **first-class, addressable selection object**: {source widget, dimension, value(s), URL}. Rules: (1) applying it updates every linked widget in one batch — no per-widget spinners, old data stays until new data swaps (MI-03); (2) the filter bar always shows the full active set as removable chips (no hidden state); (3) deep link restores the exact filter set; (4) shared links do **not** grant access — a recipient without rights sees masked rows + `Request access` (`screens/03`); (5) agents may set cross-filters within granted scopes and must cite the deep link in their receipt. Chart-to-chart cross-filtering is `spec-only` (Contour parity, `screens/11` §5); pivot cross-filter click is live.

### IC-02 Drill-down model
Drill-down = **push a level, keep the parent**: breadcrumb stack + URL, drawer over a preserved canvas, one visible return path. Rules: (1) every drill level is deep-linkable (evidence link contract, `screens/03` J8); (2) `Esc` unwinds exactly one level; (3) drilling never mutates the parent's data scope (it composes a child scope shown in the drawer header); (4) masked/undrillable data renders `■ redacted — no access` with the missing-permission reason — never a silent empty panel (`screens/09` §5.5).

### IC-03 Optimistic update + rollback
Optimism is licensed **only** for reversible, local, non-governed state (MI-05). Everything that a receipt, policy decision, grant, approval or run verdict touches renders the server truth only (N-02). A failed optimistic write rolls back visibly and toasts the failure with its request id; it never retries silently while offline ("queued-for-review, never silently retried" — `screens/00` §5).

### IC-04 Conflict UX — undo vs later edit (spec-required)
When a revert/undo target was changed by a later transaction, the UI **blocks and explains** — it never silently clobbers (`screens/15` state `conflict`, `10-FLOWS §3` edge case):
1. **Blocked banner**: "UNDO BLOCKED — {object} edited at {time} by {actor} after this receipt."
2. **Collision list**: the specific colliding fields + the later receipt ids (forward-only ledger, no editing).
3. **Two exits**: `Amend instead` (re-run with corrected params via the approvals Amend flow, `screens/14` F-14-03) or `Force with approval` (an approval item itself; typed confirm `UNDO <n> STEPS` for cascade).
4. **Cascade preview first**: every dependent later receipt listed oldest-first with its per-step inverse before any confirm (`screens/15` F-15-04).
5. Concurrent-edit conflicts (optimistic lock) use the same blocked-banner grammar: diff banner + `Reload` / `Save as copy` (`screens/03`, `screens/11`), never last-writer-wins.

**Status of the surface:** behavior is normative here and in `screens/15`; shipped code has **no conflict detection** (the engine restores `previous_values` blindly — gap register `screens/15` §14) and the undo engine has no HTTP/MCP surface, so this contract is `spec-only` forward.

### IC-05 Error recovery & fail-closed surfaces (behavior)
| Surface | Behavior contract |
|---|---|
| **Denial 403/401** | hard card in place of data: reason (`role lacks permission`, `JWT ↔ X-Tenant-ID mismatch`), tenant id, request id, `View policy trace` deep link; nav stays usable for permitted routes; **never** an empty timeline/table pretending "no data" (`screens/15` §9, `screens/00` §5) |
| **Tenant mismatch** | 403 hard denial per `tenant_binding.py` semantics — the copy names the mismatch, not a generic "Forbidden" |
| **Policy-store down (degraded)** | fail-closed banner "Governance unavailable — actions are DENIED and audited"; all write affordances disabled; reads carry an "unverified" marker; no optimistic grant/tool rendering (AC-AG-005); receipts stay readable but Undo is disabled where policy cannot be re-resolved (`screens/15` §9) |
| **Affordance leakage** | actions a role cannot perform are **hidden, not disabled**, for emergency/destructive sets (`screens/01` §5); where discoverability matters more than secrecy, disabled controls must name the missing permission |
| **Partial data** | per-panel `◔ partial`/`◔ stale` pill with age + `Refresh`; freshness note ("receipts up to HH:MM") — empty ≠ no activity |
| **Unknown ≠ zero** | unavailable metrics render `◆ unknown` / `▲ incomplete chain`, never `0` or a fabricated value (`screens/10`, `screens/09` §5.5) |
| **Offline** | cached rows + "as of" timestamp; all writes disabled or queued-for-review; undo actions disabled ("undo requires the ledger") |
| **Transient failure retry** | user-initiated retry button with preserved context; automatic retry only for idempotent reads |

### IC-06 Two-step destructive grammar
Every destructive-class action (typed delete, Freeze, kill, cascade undo) = preview/typed-confirm, never one stroke (AC-00-004, `screens/01` AC-01-002). The typed token is the exact object id or verb (`FREEZE <tenant-id>`, `DELETE <policy-id>`, `UNDO <n> STEPS`).

## 6. Keyboard & focus model

### 6.1 Focus ring contract (A-04, WCAG 2.4.7 / 2.4.11)
- Ring: **`border.width.focus-ring` (2px)** outline in `theme.*.border-focus`, **2px offset** (per the `border.width.focus-ring` token contract). Never removed, never `outline: none` without a replacement ring.
- Focus beats hover visually; the ring is visible on every theme and on `theme.*.surface-inverse` bands.
- Forced-colors/HCM: rely on system `Highlight` + `border.width.default` hairlines (A-10).
- Focus order follows visual/DOM order (WCAG 2.4.3); route changes move focus to the page heading.

### 6.2 Focus trap rules (modals, dialogs, slide-overs)
1. **One trap per top layer** keyed to `zIndex` (`zIndex.modal` traps over `zIndex.overlay`); background is `inert`/`aria-hidden` while trapped.
2. Open → focus the dialog title (destructive dialogs: the **typed-confirm input**); close → restore focus to the invoking control, always.
3. `Tab`/`Shift+Tab` cycle within the trap; nothing behind the scrim is reachable.
4. `Esc` closes non-destructive layers via the shipped `voyant:escape` event (`keyboard.ts`); destructive dialogs require explicit cancel — `Esc` equals `Cancel`, never confirm.
5. Nested layers close innermost-first; closing a parent closes children and restores focus one level at a time.
6. Toasts (MI-06) and tooltips (MI-01) are **not** traps: they are transient layers reachable by keyboard but never holding focus hostage.

### 6.3 Command palette behavior (`⌘K` / `Ctrl+K`)
- Opens over any app state; width `layout.command-palette-width`; groups **Navigate · Objects · Commands**; commands always include `Freeze all agents`, `Open Approvals`, `Open Mission Control` (`screens/00` US-00-3).
- The palette chord **must work inside text inputs** (the shipped `keyboard.ts` suppresses shortcuts in inputs except `Escape`; modifier chords are exempted from that guard — bare-key shortcuts stay input-safe). This exemption is a required change when the palette lands (`spec-only` today).
- Results: type-ahead (debounce `motion.duration.normal`), arrows + `Enter`, `Esc` closes and restores focus; result count announced politely.
- Every primary action ≤ 2 interactions via the palette (VOY-UIUX-U-05).
- Destructive commands route to typed confirmation — the palette is never the final destructive step (AC-00-004).

### 6.4 Global shortcut map (live vs forward)
| Key | Action | Status |
|---|---|---|
| `?` | Help overlay of all registered shortcuts | live (`keyboard.ts`) |
| `Escape` | Close modal/panel (`voyant:escape`) | live |
| `⌘1…⌘5` | Dashboard · Ontology · SQL · Scraper · Agents | live |
| `⌘K` | Command palette | `spec-only` (VOY-UIUX-F-00-04) |
| `⌘⇧A` | Focus agent rail composer | `spec-only` (F-00-05) |
| `⌘⇧F` | Global Freeze → typed confirmation | `spec-only` (F-00-06) |
| `⌘⇧P` | Pause live streams on canvas | `spec-only` (F-00-07) |
| `g m` / `g j` / `g a` | Mission Control / Jobs / Approvals (vim-style, input-safe) | `spec-only` (F-00-08) |

Registration goes through `registerShortcut` in `keyboard.ts` so the `?` overlay stays complete; a shortcut missing from the registry is a defect (U-01 discoverability).

## 7. Verification hooks

| Contract | Verify |
|---|---|
| §2.1 token bindings | `check_design_tokens` gate + component review; no raw timing values in code |
| §3 reduced motion | axe + emulation test: every catalog entry renders its §3 replacement |
| MI-02/IC-01 keyboard parity | keyboard e2e (drag-free path reaches identical result, AC-11-013) |
| MI-05/IC-03 no-optimistic-grant | contract test: grant/tool verdict renders only API truth (N-02) |
| IC-04 conflict UX | `spec-only` → planned e2e tagged with `screens/15` gap register IDs |
| IC-05 fail-closed | outage simulation e2e (N-09): denial/degraded/tenant-mismatch render as specified |
| §6.1 focus ring | axe (2.4.7) + forced-colors manual (A-10) |
| §6.2 traps | keyboard e2e: trap, restore, `Esc` semantics per layer |

## 8. Traceability

| Item | Location |
|---|---|
| Motion/focus/z tokens (SSOT) | `docs/design/tokens/voyant-tokens.json` |
| Usability/quality/privacy parents | `02-UIUX-SPEC.md` §4 U-03/U-05 · §5 N-02/N-09/N-10 · §6 A-03…A-06 |
| Per-screen interaction tables | `docs/design/screens/*` (each carries its own keyboard + state matrix) |
| Shipped keyboard layer | `dashboard/src/lib/keyboard.ts` (live) |
| Shipped anim layer (superseded §1.1) | `dashboard/src/styles/globals.css` |
| Conflict/undo gap register | `screens/15-receipts-ledger.md` §10/§14 · `10-FLOWS.md` §3 |
| Content/voice of all feedback strings | `07-CONTENT-I18N.md` §5 (error grammar), §7 (state copy) |
