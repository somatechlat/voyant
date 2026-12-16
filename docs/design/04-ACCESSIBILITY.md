# VOYANT-DESIGN-04 — Accessibility Conformance Specification (WCAG 2.2 AA)

**Compliance:** ISO/IEC/IEEE 29148:2018 · ISO 9241-171 · WCAG 2.2 AA · EN 301 549
**Status:** Normative. Expands `02-UIUX-SPEC.md` §6 (registry `VOY-UIUX-A-01…A-10` remains normative and is
never redefined here; this doc adds SC-level IDs `VOY-UIUX-A-SC-<nn>`). Verified facts only: shipped
behavior is cited with file evidence; everything else is tagged `planned` or listed in §8 known gaps.
Count note (doc-truth): WCAG 2.2 Level A + AA is **55** success criteria (31 A + 24 AA; 4.1.1 Parsing
removed), not 49 — the doc-map row in `02-UIUX-SPEC.md` §1 is superseded by the matrix in §2.

---

## 1. Conformance target & scope

| Item | Target |
|---|---|
| Standard | WCAG 2.2 Level AA (W3C Recommendation, ISO/IEC 40500) — all 55 A+AA SC |
| Regional mapping | EN 301 549: clause 9 mirrors WCAG SC numbering (e.g. SC 1.4.3 ↔ clause 9.1.4.3); clause 11.5.2.x programmatic name/role/value; clause 11.8 user preferences (accessibility settings preserved); clause 12.1.1/12.1.2 accessibility documentation |
| Standards posture | ISO/IEC/IEEE 29148 requirement form (ID · shall · verify); ISO 9241-171 design-for-all traceability |
| Product scope | Voyant Agentic Operations Console (`dashboard/`, 42 view modules / 26 live routes) + all `docs/design/screens/00–15` forward specs |
| AT matrix | VoiceOver + Safari (macOS), NVDA + Chrome/Firefox (Windows), forced-colors/Windows HCM |
| Claim scope | Only routes actually shipped and tested (the 27 routes of `dashboard/e2e/wcag.spec.ts`) may appear in a conformance statement; spec-only screens are excluded from claims until shipped |

**Partial-conformance honesty rules** (binding on every conformance statement, report, or RFP answer):

1. A claim names the exact route list, tool versions, date, and evidence slots (§9) behind it.
2. Automated axe results alone never support a claim — axe rules touch roughly 24 of the 55 SC; the
   rest require manual (MN) or screen-reader (SR) evidence.
3. Spec-only screens (`Status: spec-only` in screens/*) are claimed only after implementation plus
   their `planned` test slots pass; until then the claim is "partial conformance — forward screens
   not in scope."
4. Every open item in §8 is cited in the claim text until closed. "WCAG 2.2 AA conformant" with a
   silent §8 register is a false claim and is forbidden.
5. Third-party content (embedded browser frames in the scraper canvas, `voyant-browser-canvas`) is
   excluded per WCAG conformance requirement 3 (non-supported content) and labeled as such in-product.
6. `01-COLOR.md` §4 numbers are the only contrast evidence; any new pair is computed and added there
   before the pair may be claimed here.

## 2. SC-by-SC matrix (VOY-UIUX-A-SC-01…55)

ID `VOY-UIUX-A-SC-<nn>`: `nn` is the row's ordinal in strict WCAG 2.2 A+AA order (append-only; never
reused). **Screens:** S00 shell/nav · S01 mission control · S02 sources/jobs · S03 SQL/search ·
S04 ontology · S05 pipelines · S06 scraper · S07 agents/MCP/capsules · S08 ML/evals ·
S09 governance/audit/lineage · S10 streaming/alerting · S11 workspaces/dashboards · S12 admin ·
S13 auth/permissions · S14 approvals · S15 receipts. **Verify:** AX axe-core · KB keyboard e2e ·
SR §4 scripts · MN manual · TK token gate (`check_design_tokens`). "Appl." = A applicable / N/A with
reason.

### Perceivable

| ID | SC (level) | Appl. | Implementation pattern (tokens · components · screens) | Screens | Verify |
|---|---|---|---|---|---|
| VOY-UIUX-A-SC-01 | 1.1.1 Non-text Content | A | Icon buttons/glyphs carry `aria-label` or visible text; decorative glyphs `aria-hidden`; graph/canvas surfaces expose text summaries of nodes+edges (S04/S09 lineage) | All | AX, SR |
| VOY-UIUX-A-SC-02 | 1.2.1 Audio/Video-only (prerecorded) | N/A — no prerecorded audio or video in product scope (session replay is an event timeline, not media) | — | — | MN scope review |
| VOY-UIUX-A-SC-03 | 1.2.2 Captions (prerecorded) | N/A — no prerecorded audio/video | — | — | MN scope review |
| VOY-UIUX-A-SC-04 | 1.2.3 Audio Description or Media Alternative | N/A — no time-based media | — | — | MN scope review |
| VOY-UIUX-A-SC-05 | 1.2.4 Captions (live) | N/A — no live audio/video | — | — | MN scope review |
| VOY-UIUX-A-SC-06 | 1.2.5 Audio Description (prerecorded) | N/A — no time-based media | — | — | MN scope review |
| VOY-UIUX-A-SC-07 | 1.3.1 Info and Relationships | A | Real table semantics with row/column headers + `aria-sort` (permission lattice, S07 §13); list semantics for fleet/job lists (`role="list"` shipped in `view-dashboard.ts`); heading hierarchy per screens/* §3 regions; `role="tablist"/"tab"` + `aria-selected` (shipped: `view-ontology.ts`, `view-sources.ts`, `view-ontology-views.ts`) | S01–S05, S07, S09, S14, S15 | AX, SR |
| VOY-UIUX-A-SC-08 | 1.3.2 Meaningful Sequence | A | DOM order = visual order of shell regions A–F (screens/00 §3); drawers/modals appended at focus target, not mid-document | All | MN, KB |
| VOY-UIUX-A-SC-09 | 1.3.3 Sensory Characteristics | A | Instructions name controls and keys, never shape/position alone ("press ⌘K", not "click the pill at top") | S00, S04, S05 | MN |
| VOY-UIUX-A-SC-10 | 1.4.1 Use of Color | A | `VOY-UIUX-A-02`; non-color catalog §7 (status = icon+label+pattern; charts = direct labels; lineage = arrowheads+labels); `viz.1…viz.12` always paired with shape/label | All | AX (part), MN |
| VOY-UIUX-A-SC-11 | 1.4.2 Audio Control | N/A — no autoplay audio | — | — | MN scope review |
| VOY-UIUX-A-SC-12 | 1.3.4 Orientation | AA | Both orientations functional; no orientation lock; 3 breakpoints from one token set (`VOY-UIUX-N-14`) | All | MN |
| VOY-UIUX-A-SC-13 | 1.3.5 Identify Input Purpose | AA | Common fields identify purpose (`autocomplete` on auth fields S13; name/email/credential forms) | S13, S12 | AX, MN |
| VOY-UIUX-A-SC-14 | 1.4.3 Contrast (Minimum) | AA | `VOY-UIUX-A-01`; measured matrix `01-COLOR.md` §4: text-primary on page 18.7:1, text-secondary 5.55:1, brand-text 5.5:1, danger 6.54:1, status badges 8.75/7.08/7.69/8.28 (light) and 8.19/11.13/6.67/7.52 (dark); `text-muted` 3.62:1 is large/UI-only | All | AX, TK |
| VOY-UIUX-A-SC-15 | 1.4.4 Resize Text | AA | `VOY-UIUX-A-07`; text scales 200% without clipping (S04 Object View verified pattern); no fixed px text containers | All | MN |
| VOY-UIUX-A-SC-16 | 1.4.5 Images of Text | AA | Text is real text; brand marks excepted; chart labels are text | All | MN |
| VOY-UIUX-A-SC-17 | 1.4.10 Reflow | AA | `VOY-UIUX-A-07`; reflow at 320px (400% zoom); agent rail reflows to bottom sheet below 1024px (screens/00 §12) | All | MN |
| VOY-UIUX-A-SC-18 | 1.4.11 Non-text Contrast | AA | `VOY-UIUX-A-01`/`A-10`; focus ring `theme.*.border-focus` at `border.width.focus-ring` (2px + 2px offset); chart/graph strokes and control boundaries ≥3:1 (graph contrast on `theme.surface-page`, S04 §… accessibility note) | All | AX (part), TK, MN |
| VOY-UIUX-A-SC-19 | 1.4.12 Text Spacing | AA | Spacing tokens survive user overrides (screens/00 §12); no clipped text at overridden line-height/letter-spacing/word-spacing/margins | All | MN |
| VOY-UIUX-A-SC-20 | 1.4.13 Content on Hover or Focus | AA | Hover overlays (canvas element inspector, `voyant-browser-canvas` hover card) are dismissible (Esc), hoverable, persistent until dismissed; detail panels are focus-persistent | S03, S06 | MN, KB |
| VOY-UIUX-A-SC-21 | 2.1.1 Keyboard | A | `VOY-UIUX-A-03`; keymap §3; rows Enter/Space-activatable (shipped `view-approvals.ts:312-315`, `view-sources.ts:213`); graph/canvas keyboard path per S03/S04 specs (see gap G-06) | All | KB |
| VOY-UIUX-A-SC-22 | 2.1.2 No Keyboard Trap | A | Monaco exits via Esc then Tab (S03); palette traps intentionally with Esc exit (screens/00 §12); every drawer/modal closes on Esc (shipped `voyant:escape`) | S00, S03, S04 | KB |
| VOY-UIUX-A-SC-23 | 2.1.4 Character Key Shortcuts | A | Character shortcuts (`?`, `j/k`, `g` sequences) suppressed inside inputs (shipped guard `keyboard.ts:35-40`); remap/off mechanism `planned` (gap G-08) | All | KB, MN |
| VOY-UIUX-A-SC-24 | 2.2.1 Timing Adjustable | A | Auth session time limits (S13) allow extension with data preserved; no other user-facing timers | S13 | MN |
| VOY-UIUX-A-SC-25 | 2.2.2 Pause, Stop, Hide | A | `VOY-UIUX-A-06`; agent activity streams auto-update behind a pause control (⌘⇧P spec-only, S00 §6); live feed updates batched ≤1 announcement / 5 s (S01 §12); toasts are ephemeral but never block | S01, S08, S10 | KB, MN |
| VOY-UIUX-A-SC-26 | 2.3.1 Three Flashes or Below Threshold | A | No flashing content; ember accents are static fills; status change uses icon/text, not flash | All | MN |
| VOY-UIUX-A-SC-27 | 2.4.1 Bypass Blocks | A | Skip link `Skip to object canvas` (screens/00 §12) — not yet shipped (gap G-05) | All | AX, KB |
| VOY-UIUX-A-SC-28 | 2.4.2 Page Titled | A | Route-specific titles identifying screen + tenant context | All | AX |
| VOY-UIUX-A-SC-29 | 2.4.3 Focus Order | A | `VOY-UIUX-A-03`; tab order header → canvas → rails (S03); drawers move focus in and return on close (S15 §13); modal focus on open (`tabindex="-1"` containers shipped in `view-jobs.ts`, `view-approvals.ts`, `view-connectors.ts`, `view-streaming.ts`, `view-webhooks.ts`, `view-workspaces.ts`) | All | KB |
| VOY-UIUX-A-SC-30 | 2.4.4 Link Purpose (In Context) | A | Nav and action links named by destination/action; row-level links carry context in `aria-label` (shipped patterns in `view-agents-tabs.ts`) | All | AX, MN |
| VOY-UIUX-A-SC-31 | 2.5.1 Pointer Gestures | A | All path/multipoint gestures (canvas pan/zoom, lasso, edge drag, rail reorder, column drag) have single-pointer button alternatives (`+`, `−`, zoom-to-fit shipped in `voyant-graph-view.ts`) | S04, S05, S06 | KB, MN |
| VOY-UIUX-A-SC-32 | 2.5.2 Pointer Cancellation | A | Actions commit on up-event; drag-create-link cancels with Esc; no down-event-only destructive action | S04, S05 | MN |
| VOY-UIUX-A-SC-33 | 2.5.3 Label in Name | A | Accessible names contain visible label text (icon-only controls labeled to match their visible glyph/tooltip) | All | AX |
| VOY-UIUX-A-SC-34 | 2.5.4 Motion Actuation | N/A — no device-motion or sensor-triggered functionality | — | — | MN scope review |
| VOY-UIUX-A-SC-35 | 2.4.5 Multiple Ways | AA | Left nav + breadcrumbs + command palette (⌘K, spec-only) + global search; at least two routes to every screen | All | MN |
| VOY-UIUX-A-SC-36 | 2.4.6 Headings and Labels | AA | Headings identify object + type (S03 §2 accessibility note); diff panels labeled "Current v7"/"Proposed v8" (S04 §5) | All | SR, MN |
| VOY-UIUX-A-SC-37 | 2.4.7 Focus Visible | AA | `VOY-UIUX-A-04`; `theme.*.border-focus` ring, `border.width.focus-ring` 2px + 2px offset — always visible | All | AX, MN |
| VOY-UIUX-A-SC-38 | 2.4.11 Focus Not Obscured (Minimum) | AA | Sticky headers/drawers offset so focused items are never fully hidden; `2.4.11` posture in screens/00 §12 | All | MN, KB |
| VOY-UIUX-A-SC-39 | 2.5.7 Dragging Movements | AA | Every drag has a non-drag alternative (keyboard edge-create in S04 lattice, button column-move, menu rail-reorder) — spec-complete, partially shipped (gap G-06) | S04, S05, S11 | KB, MN |
| VOY-UIUX-A-SC-40 | 2.5.8 Target Size (Minimum) | AA | Interactive targets ≥24 CSS px (shipped 28px icon buttons in `voyant-browser-canvas`); spacing exceptions documented per SC | All | AX, MN |

### Understandable

| ID | SC (level) | Appl. | Implementation pattern (tokens · components · screens) | Screens | Verify |
|---|---|---|---|---|---|
| VOY-UIUX-A-SC-41 | 3.1.1 Language of Page | A | `lang` on document root per route | All | AX |
| VOY-UIUX-A-SC-42 | 3.1.2 Language of Parts | AA | ES-EC agent answers marked `lang="es-EC"` inside EN shell; Kichwa spans similarly (screens/00 §12; `07-CONTENT-I18N.md` vocabulary) | S01, S03, S04, S15 | SR, MN |
| VOY-UIUX-A-SC-43 | 3.2.1 On Focus | A | No focus-triggered context change; focus never auto-submits, auto-grants, or auto-navigates | All | KB |
| VOY-UIUX-A-SC-44 | 3.2.2 On Input | A | Input changes never auto-decide; search type-ahead updates only its own results region; grants require explicit confirm (`view-agents*` pattern) | All | KB, MN |
| VOY-UIUX-A-SC-45 | 3.2.3 Consistent Navigation | AA | Navigation regions repeat in the same relative order on every screen (shell A–F, screens/00 §3) | All | MN |
| VOY-UIUX-A-SC-46 | 3.2.4 Consistent Identification | AA | Same icon + label for the same function across screens (status pills, receipt/undo affordances per §7) | All | MN |
| VOY-UIUX-A-SC-47 | 3.2.6 Consistent Help | A | `?` shortcut overlay + help entry in the same relative shell position on every screen (S00 agent contract) | All | MN |
| VOY-UIUX-A-SC-48 | 3.3.1 Error Identification | A | `VOY-UIUX-A-08`; errors identified in text and tied via `aria-describedby`; error summary `role="alert"` (login error shipped `role="alert"`, `view-login.ts:91`) | All | KB, SR |
| VOY-UIUX-A-SC-49 | 3.3.2 Labels or Instructions | A | Every field labeled; typed-confirmations label the exact required string (S07 §13); parameter rows labeled (S04 §2) | S07, S12, S13 | AX, MN |
| VOY-UIUX-A-SC-50 | 3.3.3 Error Suggestion | AA | `VOY-UIUX-A-08`; validation suggests fixes where known (format hints, required-string echo) | All | KB |
| VOY-UIUX-A-SC-51 | 3.3.4 Error Prevention (Legal, Financial, Data) | AA | Reversible-or-confirmed for governed writes: typed confirmation for destructive actions (S07 confirmation law), undo + receipts (`VOY-UIUX-N-10`), "never optimistic grant" (`VOY-UIUX-N-02`) | S01, S07, S14, S15 | KB, SR |
| VOY-UIUX-A-SC-52 | 3.3.7 Redundant Entry | A | Wizard steps don't re-ask information already provided in the same process (auto-filled or selectable); `planned` M3 verification | S07, S13 | MN |
| VOY-UIUX-A-SC-53 | 3.3.8 Accessible Authentication (Minimum) | AA | No cognitive-function test in the auth path; password managers/paste not blocked (audit `planned`, gap G-09) | S13 | MN, AX |

### Robust

| ID | SC (level) | Appl. | Implementation pattern (tokens · components · screens) | Screens | Verify |
|---|---|---|---|---|---|
| VOY-UIUX-A-SC-54 | 4.1.2 Name, Role, Value | A | `VOY-UIUX-A-05`; names/roles/states on all controls; tabs expose `aria-selected` (shipped `view-ontology.ts:97-101`), drawers expose dialog semantics (shipped `role="dialog" aria-modal` in `view-jobs.ts:212`, `view-ontology-modals.ts`) — component layer is the open debt (gap G-02) | All | AX, SR |
| VOY-UIUX-A-SC-55 | 4.1.3 Status Messages | AA | `VOY-UIUX-A-05`; live-region policy §5; shipped: loading/status regions `role="status" aria-live="polite"` (e.g. `view-jobs.ts:179`, `view-ontology.ts:126`), receipt undo announcement pattern (S15 §13) | All | SR, AX |

**Matrix coverage:** 55 rows — 48 applicable, 7 not applicable (media/audio criteria 1.2.1–1.2.5,
1.4.2 and motion-actuation 2.5.4, each scoped out with reason above; re-validated per release).

## 3. Keyboard map (global + per surface)

**Shipped** (`dashboard/src/lib/keyboard.ts` — verified in code): `?` help overlay · `Escape` close
modal/panel (dispatches `voyant:escape`) · `⌘1` Dashboard · `⌘2` Ontology · `⌘3` SQL Console ·
`⌘4` Scraper · `⌘5` Agents. Suppression rule shipped: shortcuts do not fire while typing in
`INPUT`/`TEXTAREA`/contenteditable; only `Escape` passes through (`keyboard.ts:35-40`).

**Spec-only extensions** (defined in screens/00 §6 — `planned`, bind via `registerShortcut`):
`⌘K` command palette · `⌘⇧A` focus agent rail composer · `⌘⇧F` global Freeze (typed confirmation,
never one-stroke) · `⌘⇧P` pause live streams · `g`+`m`/`j`/`a` Mission/Jobs/Approvals.

| Surface | Shipped keys | Spec-only keys (source) |
|---|---|---|
| Global shell (S00) | keymap above, Esc | `⌘K`, `⌘⇧A`, `⌘⇧F`, `⌘⇧P`, `g`-sequences (screens/00 §6) |
| Mission Control (S01) | Esc (event wiring) | `j`/`k` fleet cards, `Enter` inspector, `←`/`→` replay scrub, `Space` pause replay, `s` snapshot, `x` kill + typed confirm (screens/01 §6) |
| SQL & Search (S03) | `Ctrl/⌘+Enter` run (shipped in `view-sql.ts`), Esc close | `⌘S` save, `/` focus search, `↑↓` results, `Enter` open, `Space` select, `C` compare, `⌘⇧C`/`⌘⇧L` compare/re-run, `P` pivot (screens/03) |
| Ontology (S04) | Esc (drawer), Enter open node | `⌘1…5` mode, `/` search, `F` filter, `G`/`T` graph-table, `⌘E` export, `D` diff, `B` branch, `⌘⇧F` full/panel, `A`/`U` actions/undo, `Space` pause expedition, `A`/`R` accept/reject, `⌘⏎` promotion review (screens/04) |
| Agents (S07) | Esc drawer/modal | `⌘⏎` confirm primary modal, `G`+`S`/`T`/`A` jumps, `↑↓` lattice rows, `Enter` inspector, `Space` tool-toggle request (screens/07 §7) |
| Approvals (S14) | Enter/Space rows (shipped `view-approvals.ts:312-315`), Esc drawer | `j`/`k` or `↓`/`↑`, `a` approve, `r` reject (focus reason first), `m` amend, `p` policy trace, `b` blast radius, `/` filter, `x` bulk select (screens/14 §7) |

Rules binding on all surfaces: every hover affordance has a focus + keyboard equivalent
(`VOY-UIUX-A-03`); drag is never the only path; destructive actions require typed confirmation;
no keyboard trap anywhere except intentional modal traps with Esc exit.

## 4. Screen-reader scripts (5 critical flows)

Format: SR announces (VoiceOver macOS / NVDA Windows); terse expected output. All scripts run at
default verbosity; ES-EC content must be announced with Spanish voice via `lang="es-EC"`.

**J1 — Explore org data → bring back full ontology** (S01 → S04)
1. Load Mission Control: title "Mission Control · Voyant"; landmarks nav/main/agent-rail announced; skip link first tab stop.
2. Type mission in rail composer: label "Ask the agent"; submitting announces nothing yet.
3. Agent activity stream: polite live region, batched — "Agent plan: 3 steps" ≤1 msg/5 s (S01 §12); never interrupts.
4. Open session inspector: focus moves to drawer heading "Session sess_…"; Esc returns focus to the fleet card.
5. Navigate to Ontology (⌘2): tabs "Table / Grid / Graph / Builders" with selected state; mode change announced (S04 §1 accessibility note).
6. Expedition candidates: "3 new candidates found" polite announcement; each verdict (accept/reject) reads state as text+icon, not color.
7. Promotion Review: diff panes "Current v7" / "Proposed v8" read as regions; validation summary announced.

**J2 — Agent transaction → approval → receipt → undo** (S14 → S15)
1. Approvals queue: table semantics; row announced "Action execution … requester … policy ALLOW" with button role.
2. Decision keys/buttons: "Approve" reads as button; reject focuses the required reason field first ("Reason, required, edit text").
3. Decision announcement: assertive only if denied — "Denied: policy rule …"; approval is polite — "Approved by you; receipt rcp_… written".
4. Receipt Ledger: timeline rows are focusable list items whose name summarizes "type · resource · actor · outcome" (S15 §13); Enter opens drawer, focus returns on close.
5. Undo: announces "receipt rcp_… undone; inverse receipt rcp_… written" (shipped pattern spec, S15 §13); focus lands on the inverse receipt row.

**J3 — Agent provisioning** (S07)
1. Wizard opens: step rail read as list with `aria-current="step"`; "Step 2 of 5: Tools, current" (S07 §13).
2. Progress changes announced politely; done/todo state read as text ("done"/"todo"), never color alone.
3. Permission lattice: real table — "row: voyant.sql, column: read, checkbox, not checked"; `aria-sort` on sortable headers; simulator diff read as inserted/removed (`ins`/`del` semantics).
4. Grant tool toggle: Space creates a *request* — announcement "Grant requested, pending approval" (never "granted").
5. Typed confirmation: dialog label names the exact string required; error text tied via `aria-describedby`; success announced "Agent … activated".

**J5 — Incident: freeze / kill / forensics** (S01 → S09)
1. `⌘⇧F` global freeze: dialog "Freeze all agents — type FREEZE to confirm", focus on the confirm input; no one-stroke destructive path.
2. Freeze commit: assertive announcement "All agents frozen"; status pills read "frozen — icon+label".
3. `x` kill session: typed confirmation dialog ("type DELETE sess_…"); cascade preview read as list of affected sessions/grants/capsules (S07 confirmation law).
4. Forensics: replay scrubber is a keyboard-operable slider announced "step 4 of 17"; `Space` pauses replay transport.
5. Audit/lineage handoff (S09): audit entries read "actor human-or-agent-principal; action; verdict"; lineage edges read "dataset → transformation → dataset" with direction (arrowheads + labels, §7).

**J8 — Report ask → sourced answer** (global rail → S09 Provenance / S15)
1. Composer submit: polite "Working…" status; stream batches ≤1 msg/5 s.
2. Answer renders: region "Answer" with citations as a list — each citation reads "Source …, retrieved …, derivation …"; `lang="es-EC"` switches voice for Spanish answers.
3. Policy decision line: "Policy decision: ALLOW, rule …" or "DENY …" announced per §5 rules.
4. Receipt affordance: "View receipt rcp_…" button; activating opens S15 drawer, focus in, Esc back to citation.
5. Fail-closed case: "No verified source; answer withheld" asserted — never fabricate (matches `VOY-UIUX-N-09`).

## 5. Agentic-specific accessibility

**Live-region policy (activity streams, receipts, policy decisions):**

| Event class | Polarity | Rule |
|---|---|---|
| Agent plan/step progress, stream telemetry | `aria-live="polite"` | Batched ≤1 announcement / 5 s (S01 §12); coalesce bursts; never interrupt |
| Agent completed a read-only task | `aria-live="polite"` | One summary line; receipt pointer included |
| Receipt written / undone (J2) | `aria-live="polite"` | Template: "receipt <id> <verb>; inverse receipt <id> written" (S15 §13) |
| Policy decision shown to user | `aria-live="polite"` | Template: "Policy decision: <ALLOW|DENY>, rule <name>" — the decision text, not a badge color |
| Denial / fail-closed / destructive alert | `role="alert"` (assertive) | Only class allowed to interrupt; used sparingly (login errors, denials, freezes) |
| Mode/tab/view change | `aria-live="polite"` | Announce new mode name; tabs already expose `aria-selected` |

**Receipt & policy-decision announcements:** every agent write surfaces two lines of text (decision
+ receipt) and both are in the accessibility tree as text — never only a toast. Toasts
(`view-approvals.ts` pattern) are ephemeral duplicates; the durable, announced record is History +
Receipts Ledger. Denied decisions always carry the rule name and a plain-language reason
(`VOY-UIUX-U-07`).

**Focus management when the agent rail acts on canvas objects:**
- *User-initiated* rail action affecting the current canvas (e.g. "select matching objects"): move
  focus to the first affected object and announce the count ("3 nodes selected", matching the
  shipped multi-select chip in `voyant-graph-view.ts`).
- *Agent-initiated* (autonomous) background action: never steal focus; announce politely and expose
  the changed object in the stream; the operator's caret/focus stays put.
- Destructive agent proposals move focus to their confirmation dialog (typed confirm) and return
  focus on cancel.
- Undo restores focus to the affected object's list row (receipt row per J2 script).

## 6. Reduced motion · zoom/reflow · forced colors · text spacing

| Topic | Requirement | Evidence / mechanism |
|---|---|---|
| Reduced motion | `prefers-reduced-motion: reduce` collapses all durations to `motion.duration.reduced` (0 ms); node choreography, panel slides, theme flips disabled | `01-COLOR.md` §7; token `motion.*` (`duration.fast/normal/slow/deliberate` → 0); M3 token gate (`planned`, gap G-04) |
| Pause (2.2.2) | Stream auto-update has an explicit pause (`⌘⇧P` spec-only + per-surface pause); replay transport `Space` pauses | screens/00 §6, screens/01 §6 |
| 200% zoom (1.4.4) | Text-only zoom 200% without loss or clipping | S04 Object View pattern; manual script `A11Y-MN-02` |
| Reflow (1.4.10) | Usable at 320px width (≈400% zoom); no two-dimensional scrolling except data tables/graphs (allowed by SC) | Rail → bottom sheet <1024px (screens/00 §12); breakpoints 1440/768/390 (`VOY-UIUX-N-14`) |
| Forced colors / HCM (1.4.11 ext) | Windows forced-colors functional: rely on system colors + `border` hairline tokens; focus ring remains visible; charts degrade to patterns + direct labels | `01-COLOR.md` §7; print/mono fallback (patterns + `color.ink` hairlines) |
| Text spacing (1.4.12) | User overrides of line-height 1.5×, paragraph spacing 2×, letter-spacing 0.12em, word-spacing 0.16em lose no content | screens/00 §12; manual script `A11Y-MN-04` |

## 7. Non-color encodings catalog (1.4.1 companion)

| Encoding | Color channel | Non-color channel (normative) |
|---|---|---|
| Status pill (live / degraded / pending / frozen) | `theme.*.success/warning/danger/info` | Icon glyph + text label + pattern (S00 §12; `color.sangre` never the only signal) |
| Status badge (700-step on 50-wash) | e.g. `color.verde.700` on `color.verde.50` | Glyph + worded status; measured ratios 8.75/7.08/7.69/8.28 (`01-COLOR.md` §4) |
| Chart series | `viz.1…viz.12` in order (first three CVD-safe) | Direct labels at series ends; print/mono = pattern fills + direct labels |
| Lineage edges | `color.quebrada` edges | Arrowheads + edge labels ("dataset → transformation") |
| Graph node type | node fill color (S09 lineage) | Shape + type label in the node/summary text |
| Diff grids / compare sets | hue | Text markers `only-A` / `only-B` / `both` + row headers (S03 §3) |
| Verdict states (accept/reject) | accent fills | Icon + worded verdict (S04 expedition) |
| Connection state (canvas) | green/red dot | `● Connected` / `○ Disconnected` glyph + text (shipped `voyant-browser-canvas`) |
| Wizard progress | accent rail | `aria-current="step"` + "done/todo" text (S07 §13) |

## 8. Known gaps (honest register — cite in any conformance claim until closed)

| ID | Gap | Evidence | SC hit | Plan |
|---|---|---|---|---|
| G-01 | `view-governance.ts` lineage nodes use a literal-hex palette outside the token SSOT | `view-governance.ts:341` (node color ternary) | 1.4.1/1.4.11 claim basis; SSOT gate | Replace with `viz.*` tokens; M3 |
| G-02 | **All 12 shipped components carry zero `aria-*`/`role` attributes** (`saas-sidebar`, `voyant-browser-canvas`, `voyant-chart`, `voyant-data-table`, `voyant-detail-panel`, `voyant-graph-view(+interact/sim)`, `voyant-metric-card`, `voyant-monaco-editor`, `voyant-pivot-table`); e.g. detail-panel close button has no accessible name | grep of `dashboard/src/components` | 1.1.1, 1.3.1, 4.1.2 | Component a11y pass per `03-COMPONENTS.md`; M3 |
| G-03 | Pre-token inline styling with literal hex across shipped views/components (`voyant-metric-card` trend colors, `voyant-monaco-editor` theme, `voyant-graph-view` selection/status colors, `voyant-pivot-table`, `view-ontology-views.ts:391` chart palette, `view-ontology-modals.ts:337` error block, `view-login.ts:91` error text) | grep `dashboard/src` | 1.4.3/1.4.11 evidence integrity | Token migration per N-08; M3 |
| G-04 | `prefers-reduced-motion` not honored in shipped code (transitions declared inline, e.g. `view-ontology-views.ts:408`) though `motion.duration.reduced` exists | grep `dashboard/src` (no `prefers-reduced-motion`) | 2.3.3 posture, 2.2.2 | Wire token + media query; M3 |
| G-05 | Skip link "Skip to object canvas" specified (screens/00 §12) but not present in shipped `dashboard/src` | grep (no skip-link) | 2.4.1 | Shell work item; M3 |
| G-06 | Canvas/pointer surfaces shipped keyboard-incomplete: graph lasso/edge-drag, browser canvas scroll buttons only; keyboard graph nav promised in S03/S04 is spec-only | `voyant-graph-view-interact.ts`, `voyant-browser-canvas.ts` | 2.1.1, 2.5.1, 2.5.7 | Roving-tabindex node model; M3 |
| G-07 | `role="tab"` tablists have no arrow-key/roving-tabindex support (tabs are plain buttons) | `view-ontology.ts:97-101`, `view-sources.ts:247-250`, `view-ontology-views.ts:272-277` | 2.1.1, 1.3.1 | Tablist keyboard contract; M3 |
| G-08 | No remap/disable mechanism for character-key shortcuts (`?`, `j/k`, …) although input suppression exists | `keyboard.ts:35-40` | 2.1.4 | Settings toggle in S12; M3 |
| G-09 | Auth form accessibility unaudited: no `autocomplete` evidence on S13 login fields; paste/manager behavior unverified | `view-login.ts` | 3.3.8, 1.3.5 | Form audit slot `A11Y-MN-06`; M3 |
| G-10 | `dashboard/e2e/wcag.spec.ts` is audit-only: axe run with `wcag2a/wcag2aa/wcag21aa` tags (no 2.2 rules), assertion commented out ("log but don't fail"), API calls aborted so states beyond first paint are never scanned | `wcag.spec.ts:49-73` | all AX-verified SC | Promote to gating + `wcag22aa` tags + state fixtures; M3 |
| G-11 | Spec-only keymaps (§3) and live-region templates (§5) are documentation-only until bound | screens/00 §6, §5 above | 2.1.1, 4.1.3 | M3 wave, tracked in §9 slots |

## 9. Test plan slot table

Slot IDs are the trace endpoints for `06-TRACEABILITY.md`. Status `planned` = M3 wave; `existing` =
artifact exists today (possibly non-gating).

| Slot ID | Method | SC covered | Scope | Status |
|---|---|---|---|---|
| A11Y-AX-01 | axe-core, tags `wcag2a/wcag2aa/wcag21aa` | SC subset automatable by axe (≈24 of 55) | 27 routes of `wcag.spec.ts` (login + 26 authed) | existing (log-only; G-10) |
| A11Y-AX-02 | axe-core + `wcag22aa` tags, open states (modals, drawers, menus) | 1.4.x, 2.4.7, 2.5.3, 2.5.8, 3.3.x, 4.1.2 subset | All routes + interactive states | planned |
| A11Y-KB-01 | Playwright keyboard journey — global keymap + Esc contract | 2.1.1, 2.1.2, 2.4.3 | S00 shell | planned |
| A11Y-KB-02 | Keyboard journey — tables, drawers, modal focus in/return | 2.1.1, 2.4.3, 2.4.11 | S02, S14, S15 | planned |
| A11Y-KB-03 | Keyboard journey — canvas/graph/table nav (incl. roving tabindex) | 2.1.1, 2.5.1, 2.5.7 | S04, S05, S06 | planned |
| A11Y-KB-04 | Keyboard journey — typed confirmations & undo | 3.3.1, 3.3.4, 4.1.3 | S01, S07, S14, S15 | planned |
| A11Y-SR-01 | VoiceOver+NVDA script — J1 explore → ontology | 1.1.1, 1.3.1, 2.4.6, 3.1.2, 4.1.2, 4.1.3 | S01, S04 | planned (§4) |
| A11Y-SR-02 | VoiceOver+NVDA script — J2 approval → receipt → undo | 3.3.1, 3.3.4, 4.1.2, 4.1.3 | S14, S15 | planned (§4) |
| A11Y-SR-03 | VoiceOver+NVDA script — J3 agent provisioning | 1.3.1, 3.3.2, 4.1.2, 4.1.3 | S07 | planned (§4) |
| A11Y-SR-04 | VoiceOver+NVDA script — J5 incident freeze/kill | 2.1.2, 3.3.1, 3.3.4, 4.1.3 | S01, S09 | planned (§4) |
| A11Y-SR-05 | VoiceOver+NVDA script — J8 sourced answer | 1.3.1, 3.1.2, 4.1.3 | rail, S09, S15 | planned (§4) |
| A11Y-MN-01 | Manual — contrast spot check vs `01-COLOR.md` §4 pairs (both themes) | 1.4.3, 1.4.11 | All routes | planned |
| A11Y-MN-02 | Manual — text zoom 200% | 1.4.4 | All routes | planned |
| A11Y-MN-03 | Manual — reflow at 320px / 400% zoom | 1.4.10 | All routes | planned |
| A11Y-MN-04 | Manual — text-spacing user stylesheet overrides | 1.4.12 | All routes | planned |
| A11Y-MN-05 | Manual — Windows HCM / forced-colors run | 1.4.11 posture (A-10) | S00, S01, S04, S14 | planned |
| A11Y-MN-06 | Manual — auth & form accessibility (autocomplete, paste, errors) | 1.3.5, 3.3.1–3.3.8 | S12, S13 | planned (G-09) |
| A11Y-TK-01 | Token gate `check_design_tokens` (no raw hex; `motion.duration.reduced` wiring) | 1.4.3/1.4.11 evidence, 2.3.3 posture | repo-wide | existing (drift gate) |

**Closure rule:** a gap in §8 closes only when its listed slots pass; the conformance claim in §1 is
re-issued with the new evidence set. No slot is deleted; superseded slots are marked `superseded`.
