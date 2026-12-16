# VOYANT-DESIGN-02 — UI/UX Master Specification (ISO-conformant)

**Compliance:** ISO/IEC/IEEE 29148:2018 (requirements engineering) · ISO 9241-11 (usability) ·
ISO 9241-210 (human-centred design) · ISO/IEC 25010:2023 (quality model) · WCAG 2.2 AA ·
EN 301 549 · GDPR + LOPDP (Ecuador) privacy-by-design
**Status:** Normative master for all `docs/design/screens/*` specs. Requirement style follows
ISO/IEC/IEEE 29148 §5.2: unique ID · **shall**-statement · rationale · acceptance criteria ·
bidirectional traceability. House template: `docs/rfp/RFP-16-ARTEMIS-V5.md`.

---

## 1. Scope & documentation map

This specification governs the Voyant **Agentic Operations Console**: the Lit 3 + TypeScript
console (`dashboard/`, 42 view modules / 26 live routes) and every forward screen. Governing
thesis: the agent is the operator, the human is the principal — screens exist to let humans
**see, trust, grant, correct, and revoke** agent work, and agents **explore, propose, execute,
explain**.

### 1.1 Dual-drive law (VOY-UIUX-D-01) — normative, owner mandate 2026-12-15

> **Every feature SHALL ship with BOTH an agent-driven path and a human-driven path, at parity.**

| Lane | Surface | Powers | Limits |
|---|---|---|---|
| Agent-driven | MCP tool via `/mcp-gateway` (`execute:tool:<name>`) + agent sheet | draft configs, workflows, templates, queries, comments; execute within grants | never approves its own request (AC-AG-003); unpermitted tools invisible (fail-closed); never sees secrets |
| Human-driven | Console UI (TS + Vue 3 + Tauri 2, all platforms) | author the same artifacts; approve / amend / reject / kill / undo | unattended agent drafts still pass approval gates (J4) |

Both lanes write the **same receipts** (`audit_id`, lineage edges, before/after) into one ledger —
one truth, two drivers. "Agent-only" or "human-only" surfaces are permitted **only** where security
demands (secrets/credentials/anti-bot assets = human-only) and MUST be labeled. Every screen spec
carries a DUAL-DRIVE subsection, and the quality bar is to **exceed** leading systems
(Palantir · Databricks · Octoparse) per `research/leading-systems-benchmark.md`. Product is
**open source**: no vendor marketing in surfaces; zero model branding anywhere — the product is
LLM-agnostic (**VOY-UIUX-D-02**, §12).

| Doc | Role | Owns |
|---|---|---|
| `01-COLOR.md` + `tokens/voyant-tokens.json` | Design SSOT | all visual constants (no hex elsewhere) |
| `02-UIUX-SPEC.md` (this) | Master | requirement registries, quality/usability model, process |
| `screens/00…15` + `screens/06a…06f` | Per-screen specs | `VOY-UIUX-F-<NN>-<nn>` functional requirements per screen (06 = Web Data suite 06a–06f) |
| `03-COMPONENTS.md` | Component library | component contracts, `data-testid` API |
| `04-ACCESSIBILITY.md` | WCAG 2.2 AA | SC-by-SC conformance matrix (55 SC, 48 applicable) |
| `05-MOTION-INTERACTION.md` | Motion/interaction | micro-interaction catalog |
| `06-TRACEABILITY.md` | Trace matrix | requirement → screen → component → WCAG SC → test |
| `07-CONTENT-I18N.md` | Voice/i18n/privacy | ES-EC/EN/Kichwa, LOPDP/ARCO content patterns |
| `08-PALANTIR-BENCHMARK.md` | Parity evidence | screen/feature/WHY benchmark + clone decisions |
| `09-AGENTIC-ADMIN.md` · `10-FLOWS.md` | Governance model · journeys | flows, swimlanes, permission model |
| `11-STACK-STANDARD.md` | UI stack standard | TS + Vue 3 + Tauri 2 one-code-all-platforms; budgets; migration |
| `mockups/` (index.html) | Visual contract | token-locked screen mockups presented for approval before build |
| `research/leading-systems-benchmark.md` | Competitive evidence | Octoparse · Databricks · catalogs/observability; dual-drive law §0; exceed matrix |

## 2. Requirement ID scheme (29148-conformant)

| Prefix | Meaning | Owner | Range |
|---|---|---|---|
| `VOY-UIUX-F-<NN>-<nn>` | Functional requirement for screen file `<NN>` | screens/* | sequential per file |
| `VOY-UIUX-N-<nn>` | Non-functional (quality) requirement | this doc §5 | global |
| `VOY-UIUX-U-<nn>` | Usability metric (9241-11) | this doc §4 | global |
| `VOY-UIUX-A-<nn>` | Accessibility requirement | this doc §6 → 04 | global |
| `VOY-UIUX-P-<nn>` | Privacy/LOPDP requirement | this doc §7 | global |
| `VOY-UIUX-AG-<nn>` | Agentic governance requirement | `09-AGENTIC-ADMIN.md` §10 | global |
| `AC-<NN>-<nnn>` | Acceptance criteria (testable) | owning doc | per doc, 3-digit sequential |

Normative verbs: **shall** (requirement) · **should** (recommendation) · **may** (option).
Every requirement is testable; untestable statements are forbidden (29148 §6.4).

## 3. Design process (ISO 9241-210 conformity)

| 9241-210 principle | How this doc set satisfies it | Evidence |
|---|---|---|
| 1. Understand context of use | Personas & stories per screen; agentic context (human/agent/platform lanes) | screens/* §2, `10-FLOWS.md` |
| 2. Specify user requirements | F/N/U/A/P registries with measurable targets | this doc + screens |
| 3. Produce design solutions | Token-locked high-fidelity mocks + component specs | screens/* §3–5, `03-COMPONENTS.md` |
| 4. Evaluate against requirements | AC per requirement; Playwright + axe-core suites (M3 wave); contrast math verified | `06-TRACEABILITY.md` |
| Iterate & involve users | Reviews at UX-2/UX-5 gates; failure taxonomy feeds evals | plan phases (SOW) |

## 4. Usability requirements & metrics (ISO 9241-11)

| ID | Requirement (shall) | Metric | Target |
|---|---|---|---|
| VOY-UIUX-U-01 | A trained operator completes core missions (J1–J8) without documentation | task success rate | ≥95% |
| VOY-UIUX-U-02 | Core tasks complete within efficiency budget | time-on-task vs expert baseline | ≤1.5× baseline |
| VOY-UIUX-U-03 | Errors are recoverable without data loss | critical-error recovery rate | 100% (undo/receipts) |
| VOY-UIUX-U-04 | Operators trust agent actions | post-task satisfaction (SUS-style) | ≥75 |
| VOY-UIUX-U-05 | Discoverability: every primary action reachable ≤3 interactions | interaction count | ≤3 (Cmd+K ≤2) |
| VOY-UIUX-U-06 | Learnability: second session faster than first | time delta | ≥20% faster |
| VOY-UIUX-U-07 | Agentic transparency: every agent action shows policy decision + receipt affordance | % actions with visible trace | 100% |

## 5. Quality model — ISO/IEC 25010:2023 characteristic registry (VOY-UIUX-N)

| ID | Characteristic / sub | Requirement (shall) | Measure / threshold |
|---|---|---|---|
| N-01 | Functional suitability — completeness | All 26 live routes + spec-only screens carry complete state matrices (9 states) | 100% screens per `04`/screens template |
| N-02 | Functional suitability — correctness | UI renders exactly the API's verdict (no optimistic grant/tool rendering) | 0 divergences in e2e contract tests |
| N-03 | Functional suitability — appropriateness | Each screen supports its mission steps (J1–J8) | traceability `06` complete |
| N-04 | Performance — time behavior | p95 first-meaningful-render ≤2.0s (4G), route switch ≤300ms | synthetic + RUM |
| N-05 | Performance — capacity | Tables virtualize ≥100k rows; graphs render ≥10k nodes | benchmark suite |
| N-06 | Compatibility — co-existence | Browser matrix: Chromium/Firefox/Safari current-1 | Playwright projects |
| N-07 | Usability — operability | U-01…U-07 above | §4 |
| N-08 | Usability — UI aesthetics | Token-only styling (SSOT gate); no raw hex | `check_design_tokens` PASS |
| N-09 | Reliability — fault tolerance | Fail-closed surfaces render DENY/degraded, never fabricated data | outage simulation e2e |
| N-10 | Reliability — recoverability | Every write recoverable (undo where `undoable`; receipts always) | AC-15-* |
| N-11 | Security — confidentiality | Redaction/masking indicators on masked values; secrets never in UI/agent context | masking e2e |
| N-12 | Security — accountability | Every action audited with actor (human or agent principal) | `/audit` coverage 100% |
| N-13 | Maintainability — modularity | Component contracts (`03`) + `data-testid` API stable | contract tests |
| N-14 | Portability — adaptability | Light/dark themes + 3 breakpoints (1440/768/390) from one token set | visual QA mocks |

## 6. Accessibility registry (VOY-UIUX-A) — summary; full SC matrix in `04-ACCESSIBILITY.md`

| ID | Requirement (shall) | WCAG 2.2 SC | Verify |
|---|---|---|---|
| A-01 | Text contrast ≥4.5:1; large/UI ≥3:1 | 1.4.3, 1.4.11 | computed matrix `01-COLOR.md` §4 + axe |
| A-02 | Status never color-only (icon/label/pattern) | 1.4.1 | component review |
| A-03 | All interactive elements keyboard-reachable; logical order | 2.1.1, 2.4.3 | keyboard e2e |
| A-04 | Visible focus (2px ring + 2px offset) always | 2.4.7 | axe + visual |
| A-05 | ARIA roles/labels on all controls; live regions for async | 4.1.2, 4.1.3 | axe |
| A-06 | `prefers-reduced-motion` honored (durations → 0ms) | 2.3.3, 2.2.2 | token gate |
| A-07 | 200% zoom + reflow at 320px without loss | 1.4.4, 1.4.10 | manual script |
| A-08 | Errors identified + described in text | 3.3.1, 3.3.3 | form e2e |
| A-09 | Screen-reader scripts pass for 5 critical flows | 1.x–4.x | NVDA/VoiceOver scripts |
| A-10 | Forced-colors/Windows HCM functional | 1.4.11 ext | manual |

## 7. Privacy & LOPDP/GDPR requirements (VOY-UIUX-P)

| ID | Requirement (shall) | Basis |
|---|---|---|
| P-01 | Consent captured, versioned, revocable; revocation reflected within 1 request | GDPR Art.7 · LOPDP |
| P-02 | ARCO/DSR requests tracked as tickets with statutory clocks | GDPR Ch.III · LOPDP Arts.16–22 |
| P-03 | Data-subject actions (access/rectify/cancel/oppose) operable via Sovereignty Console (spec-only screen 09) | as above |
| P-04 | Masking/redaction visible (mask badges) on governed fields | AEGIS cell/column |
| P-05 | Residency + cross-border transfer approvals surfaced before transfer | GDPR Art.44–49 |
| P-06 | Retention clocks visible; deletion cascades audited (`/governance/gdpr/delete|status`) | accountability |

## 8. Agentic requirements pointer

Governance requirements `VOY-UIUX-AG-001…007` are normative in `09-AGENTIC-ADMIN.md` §9–10
(incl. verified gaps: self-approval enforcement AC-AG-003, undo scope AC-AG-002). Flows J1–J8 in
`10-FLOWS.md` are normative for mission-level behavior.

## 9. Verification & test strategy (ISO/IEC 29119-flavored)

| Level | Scope | Tooling | Gate |
|---|---|---|---|
| Unit (UI) | components per `03` | vitest (M3) | PR |
| Contract | UI ↔ API verdict parity (N-02) | Playwright + API fixtures | PR |
| Accessibility | axe-core + keyboard + SR scripts | `dashboard/e2e/wcag.spec.ts` (exists) → extend | PR + nightly |
| E2E journeys | J1–J8 | Playwright (M3 wave) | nightly |
| Visual | mockup gallery vs implementation | token-locked snapshots | release |
| Doc-truth | endpoints/claims/counts/tokens | `check_doc_truth`, `verify_doc_counts`, `check_design_tokens` | every commit |

## 10. Traceability model

Every requirement ID resolves through `06-TRACEABILITY.md`: ID → screen file § → component (`03`) →
WCAG SC (`04`) → test slot. Requirements without a trace row are non-conformant; tests without a
requirement ID are deleted. Forward screens carry `Status: spec-only` and trace to *planned* tests
(tagged), never to claimed existing ones.

## 11. Change control

Design tokens change only via `voyant-tokens.json` + generator re-run + contrast table update in
one commit. Registry IDs are append-only (never reused). Superseded UIUX content is moved to
`docs/archive/` per doc-truth rules (the v4.0 `VOYANT-MOD-UIUX-V4.0.md` is superseded by this set
at UX-6 sign-off).

---

## 12. UI architecture v2 (2026-12) — shell · panes · tool-sheet · overlays · agnosticism

**Status:** normative addendum (append-only; nothing in §§1–11 is rewritten). Requirement prefix
`VOY-UIUX-AR-<nn>` is introduced here and appended to the §2 registry. Visual contract:
`mockups/16-profile-account.html`, `17-users-roles.html`, `18-system-settings.html` +
`mockups/voyant-mockups.css` (`panes.js`, `agent-dock.js`, `theme-toggle.js`).

### 12.1 Requirement register (shall)

| ID | Requirement (shall) | Verify |
|---|---|---|
| VOY-UIUX-AR-01 | The console **shall** render as one full-screen shell that fills the viewport: no fake browser chrome, no fake window chrome, no decorative outer frame shall be drawn around the product | visual QA vs `mockups/*`; `16–18 §2` mocks |
| VOY-UIUX-AR-02 | The left sidebar **shall** be collapsible and **shall** be togglable from both the topbar toggle (`Menú`) and an in-panel collapse button; both controls **shall** bind to one state (persisted per user + device) | C-43 pane-collapse; `16–18 §3` region A |
| VOY-UIUX-AR-03 | The right detail panel (inspector) **shall** be collapsible and **shall** be togglable from both the topbar toggle (`Inspector`) and an in-panel collapse button; both controls **shall** bind to one state | C-43; `16–18 §3` region I/J |
| VOY-UIUX-AR-04 | A bottom tool-sheet **shall** present the current screen's per-screen tools; the same tools **shall** be drivable by the agent through its governed lane (J4 parity — one tool set, two drivers) | C-39 tool-sheet; `16–18 §4/§9` |
| VOY-UIUX-AR-05 | The agent **shall** appear as a floating draggable bubble; activating it **shall** open a big chat window **over** the current screen with MINIMIZE / MAXIMIZE / CLOSE controls; the background screen **shall** remain visible and live beneath it | C-40 agent-overlay + C-44 win-controls |
| VOY-UIUX-AR-06 | The inbox **shall** open from a topbar bell button as a **full inbox window over the screen** — never as floating cards; it **shall** group `needs-you` and `updates & receipts` | C-41 inbox-overlay; research §5 inbox discipline |
| VOY-UIUX-AR-07 | The topbar **shall** carry notifications (bell) + the logged-in user chip (avatar, name, **role**, tenant) on every screen | C-42 userchip; `16–18 §3` region B/C |
| VOY-UIUX-AR-08 | Every overlay window **shall** trap focus while open, restore focus on close, and keep its host screen's state intact (no navigation side effects) | `04-ACCESSIBILITY` SC-03/07; C-44 |
| VOY-UIUX-D-02 | **LLM-agnostic law:** zero model-branding strings **shall** appear on any surface (UI, docs, telemetry labels); the model, provider, base URL and parameters are **configuration**, never UI, and **shall** live only in System Settings (screen 18) behind `role = System`; agents **shall** read non-secret configuration and never write it | `18 §1`/`AC-18-002`/`AC-18-009`; doc-truth grep gate |

### 12.2 Screen inventory update (2026-12)

Screens of record: `00-shell-navigation` · `01-mission-control` · `02-sources-jobs` ·
`03-sql-search` · `04-ontology` · `05-pipelines-versioning` · `06-scraper` (Web Data spine) ·
`06a-scraper-hub` · `06b-scraper-templates` · `06c-scraper-web-agent` · `06d-scraper-builder`
(mockup only — `spec-only · gap`, no spec of record) · `06e-scraper-cloud` ·
`06f-scraper-data-hub` · `07-agents-mcp-capsules` · `08-ml-evals` · `09-governance-lineage` ·
`10-streaming-alerting` · `11-workspaces-dashboards` · `12-admin-settings` ·
`13-auth-permissions` · `14-approvals-inbox` · `15-receipts-ledger` · `16-profile-account` ·
`17-users-roles` · `18-system-settings`. Every screen spec carries a §1.1 DUAL-DRIVE subsection
(VOY-UIUX-D-01) and obeys VOY-UIUX-D-02.
