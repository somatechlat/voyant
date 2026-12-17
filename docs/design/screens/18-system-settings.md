# VOY-UIUX-F-18 — System Settings · platform configuration (role = System humans only)

**Compliance:** ISO/IEC/IEEE 29148:2018 · ISO 9241-11 · ISO 9241-210 · ISO/IEC 25010:2023 · WCAG 2.2 AA
**Status:** Screen specification of record (forward screen — UI `spec-only` over `live` config
APIs). Honesty markers used throughout: `live` / `partial` / `spec-only · gap` / `[inferred]` /
`[unverified]`, bound to the code inventory of 2026-12-15. No claim in this file exceeds what the
mounted routers and registered MCP tools can prove.
**ID scheme:** screens `VOY-UIUX-F-18-<nn>`; acceptance `AC-18-<nnn>`.
**Visual contract:** `docs/design/mockups/18-system-settings.html` (token-locked mockup presented for
approval before build).
**Parent docs:** `screens/12-admin-settings.md` (verified config API inventory §10) ·
`screens/01-mission-control.md` (Freeze semantics) · `02-UIUX-SPEC.md` (§1.1 VOY-UIUX-D-01, §12 UI
architecture v2, **LLM-agnostic law VOY-UIUX-D-02**) · `09-AGENTIC-ADMIN.md` (§6 secrets human-only,
AC-AG-003 REJECT-SELF) · `10-FLOWS.md` (J4).
**Tokens:** `docs/design/tokens/voyant-tokens.json` referenced **by name only** — raw hex is a gate
violation.

---

## 1. Purpose + user stories

System Settings is the **platform control surface**, gated to humans holding `role = System`. It
owns LLM configuration, platform tenancy/quotas/retention/sovereignty, feature flags, and the danger
zone (Freeze all). The product is **LLM-agnostic**: the model is *configuration*, never UI — no
surface of the product carries model-branding strings, and this screen is the **sole write surface**
for LLM provider / model / API-key configuration — including the `Test provider` action — and the
**secret custodian** for those keys (O-18, VOY-UIUX-D-02). `12` renders routing metrics, prices and
cost ops **read-only** with a link here; there is no second secret-bearing form. Agents **read**
non-secret configuration; they never write it.

> **VOY-UIUX-D-02 (LLM-agnostic law):** the platform SHALL carry zero model-branding strings in any
> surface (UI, docs, telemetry labels). The model, its provider, base URL and parameters are
> **configuration values** edited by `role = System` humans here; agents and flows SHALL NOT depend
> on, advertise, or be able to change the provider they run on.

- **US-18-A** *System admin:* "As a `role = System` human, I point the platform at any provider —
  provider, model-id, base URL, temperature, max tokens, fallback — without a code change."
- **US-18-B** *System admin:* "As the same human, I rotate the platform API key and pin the judge
  model; the key is never rendered again and agents never see it."
- **US-18-C** *Tenant admin:* "As a tenant admin, I read platform tenancy, quotas, retention and
  sovereignty settings and their receipts — I cannot edit them."
- **US-18-D** *Agent (any role):* "As an agent, I read the current non-secret configuration to
  explain behavior; my write attempt returns DENY and my config-change idea is a draft for a human."
- **US-18-E** *Auditor:* "As an auditor, I see every config change (who, when, before/after, config
  hash) as a receipt — rollback is undo, itself a receipt."

### 1.1 DUAL-DRIVE (VOY-UIUX-D-01) — agent lane / human lane / meeting points

| Lane | Surface on this screen | Powers | Limits |
|---|---|---|---|
| Agent-driven | Agent overlay (`voyant.system.read_config`-class read tool — `[unverified]`, §9) + INBOX proposals | reads non-secret config; explains current routing/quotas/flags; **drafts** config-change proposals for review | **never writes config** (write → DENY fail-closed + denial receipt); never sees API keys or any secret value; never flips its own flags/quotas; never approves its own proposal (REJECT-SELF) |
| Human-driven | All cards (LLM · Platform · Flags · Danger zone), tool-sheet, inspector audit | edits every config field as `role = System`; rotates keys; freezes all agents; rolls back via undo | every change is receipted; freeze requires typed confirmation; secrets remain human-only (`09 §6`) |

**Where the lanes meet:** (1) **proposal gate** — an agent's config-change idea renders as a draft
(needs-you + overlay) with `Apply` hidden for the requesting principal (AC-AG-003); the `role = System`
human applies it from here; (2) **shared receipts** — both lanes leave the same receipt shape
(`audit_id`, actor, lane, before/after, config hash) in the one ledger (screen 15). Read-only agent
access is itself receipted (`config read · sin cambios`). The agent lane runs through an
**LLM (configurable, System Settings)** — the very configuration this screen owns — so
VOY-UIUX-D-02 closes the loop: no model branding in drafts, transcripts, receipts or telemetry
labels; provenance chips name the *lane*, never a vendor.

### 1.2 Requirement register (shall)

| ID | Requirement (shall) | AC |
|---|---|---|
| VOY-UIUX-F-18-01 | The screen shall be editable only by humans with `role = System`; all other principals receive a hard denial card (reason + request id) — never an editable or empty settings view | AC-18-001 |
| VOY-UIUX-F-18-02 | The LLM configuration card shall expose provider, model-id, base URL, temperature, max tokens and fallback as plain **configuration values** — the model is configuration, never UI, and no surface carries model branding (VOY-UIUX-D-02) | AC-18-002 |
| VOY-UIUX-F-18-03 | Platform API keys shall be human-only: masked at rest, rotatable, never rendered to agent principals in any state; the judge model shall be pinned to the eval gate — the pin change is an 18 config write under `role = System` with its own receipt, never an Approvals (14) item (G-08: it is config, not an agent request) | AC-18-003, AC-18-004 |
| VOY-UIUX-F-18-04 | The platform card shall render tenancy, default quota, retention and sovereignty settings with their change receipts | AC-18-005 |
| VOY-UIUX-F-18-05 | Feature flags shall be toggled only by `role = System`, each toggle receipted and honestly labeled (off renders `off`); this screen is the **sole owner** of feature-flag writes (O-19) — `12` renders them read-only with a link here | AC-18-006 |
| VOY-UIUX-F-18-06 | `Freeze all` shall be a **launcher of the ONE freeze command id owned by `01`** (O-01 — no state machine of its own): it opens the single confirm phrase `FREEZE <tenant-id>` (G-01), shows the cascade preview, stops all agent execution in seconds, and is reversible (thaw) — never destructive | AC-18-007 |
| VOY-UIUX-F-18-07 | Every configuration change shall write a receipt (actor, change type, before/after, config hash); rollback shall be undo — itself a new receipt | AC-18-008 |
| VOY-UIUX-F-18-08 | Agents shall read non-secret configuration and never write it; a write attempt shall return DENY fail-closed with a denial receipt, and agent drafts apply only via human action (REJECT-SELF) | AC-18-009 |
| VOY-UIUX-F-18-09 | Fail-closed and tenant-binding states shall render per §6 with no optimistic configuration rows | AC-18-010 |
| VOY-UIUX-F-18-10 | Platform API-key rotation shall require **step-up re-auth** — the one rotation rule shared by every key surface (platform keys here · personal keys `16` · integration/sensor keys `12`, O-22) | AC-18-011 |

## 2. High-fidelity annotated mock (role-gated config cards · inspector audit · danger zone)

```
┌────────────────────────────────────────────────────────────────────────────────────────────────┐
│ A SHELL SIDEBAR (collapsible)  VOYANT .AI      nav: … Governance · Admin [active] · status [OK] │
├────────────────────────────────────────────────────────────────────────────────────────────────┤
│ B TOPBAR — System Settings · role = System · configuración de plataforma ·                     │
│    el modelo es solo configuración   [☰ Menú][◫ Inspector][💬 YACHAQ.AI] [🔔] [MR · Admin ▾]   │
├────────────────────────────────────────────────────────────────────────────────────────────────┤
│ C CANVAS                                                                                        │
│  D ROLE-GATE BANNER — verified_user · "Role = System · settings restringidos"                   │
│     Solo administradores humanos con rol System editan aquí. Los agentes leen, nunca escriben.  │
│     [ROLE-GATED]                                                                                │
│  ── LLM configuration · agnostic by design ────────────────────────────────────────            │
│  E MODEL · RUNTIME CARD               F KEYS & JUDGE · HUMAN-ONLY CARD                          │
│   provider     org-config ▾ (any)      API key      ••••••••  [rotate]                          │
│   model id     configurable ▾          key scope    platform · never agent-visible              │
│   base URL     …/v1 (org endpoint)     judge model  pinned · CRUCIBLE eval gate                 │
│   temperature  0.2                      audit of use token-spend ledger                         │
│   max tokens   8192                     NOTE el producto es LLM-agnostic: los agentes, flujos   │
│   fallback     provider-2 · same           y receipts no dependen del proveedor                 │
│                 contract                                                                          │
│  ── Platform ──────────────────────────────────────────────────────────────────────            │
│  G PLATFORM CARD                      H FEATURE FLAGS CARD                                     │
│   tenancy      acme-prod · acme-lab    agent runs            [on]  on                           │
│   default quota 250M tokens / month    web data suite        [on]  on                           │
│   retention    45d receipts · 7d       auto-undo suggestions [off] off                          │
│                sessions                 marketplace (UPTP)   [off] off                          │
│   sovereignty  EC · AES-256 · no cross-border                                                   │
│  ── Danger zone ────────────────────────────────────────────────────────────────────            │
│  I DANGER ZONE — ac_unit · Freeze all agents · detiene toda ejecución en segundos ·             │
│     reversible                                              [block Freeze all ✱]                │
├────────────────────────────────────────────────────────────────────────────────────────────────┤
│ J INSPECTOR — Who can edit                                                                       │
│    role = System · human · 2 admins [EDIT] · role = Admin · read + quotas [READ]                │
│    agents · read config · never write [READ-ONLY] · API keys · human-only [HUMAN-ONLY]          │
│    Audit: last change 2026-12-02 · M. Ruiz · change type retention 30d → 45d ·                 │
│    config hash sha256:9f2c…41a                                                                  │
│    RECEIPT cada cambio de configuración es un receipt · rollback = undo                         │
├────────────────────────────────────────────────────────────────────────────────────────────────┤
│ K TOOL-SHEET (bottom · per-screen tools)        Tools · System Settings          [⌄ collapse]   │
│   [Platform] [Model & API key] [Quotas] [Feature flags] [Freeze all]                            │
└────────────────────────────────────────────────────────────────────────────────────────────────┘
  L AGENT — floating bubble → chat window over the screen (MIN/MAX/CLOSE · background visible):
     "Cambia el modelo LLM a otro proveedor." → "No puedo… la configuración del LLM es solo humana
     y de rol System…" · tool voyant.system.read_config · write: DENY (role=System · human-only) ·
     RECEIPT config read · sin cambios · propuesta redactada para revisión humana.
  M INBOX — bell → full inbox window over the screen (never floating cards):
     needs-you (config proposals) · updates & receipts (config-change receipts).
```

## 3. Layout regions (→ tokens)

| Region | Purpose | Geometry / tokens |
|---|---|---|
| A Shell sidebar | Global navigation (collapsible, C-43) | `layout.sidebar-width` / `layout.sidebar-collapsed`, `theme.light.surface-sidebar` |
| B Topbar | Title + role-gated subtitle, pane toggles, bell, userchip (C-42) | `layout.content-padding`, `theme.light.surface-elevated`, `zIndex.sticky` |
| C Canvas | Screen content column | `layout.content-padding`, `theme.light.surface-page` |
| D Role-gate banner | `ROLE-GATED` pill + who may edit/who may read | `theme.light.surface-card`, pill C-45 (danger-paired `role-gated`) |
| E Model·runtime card | LLM configuration values (provider … fallback) | `.kv` rows, `theme.light.surface-card`, `radius.md`, mono values `typography.family.mono` |
| F Keys & judge card | Masked API key + rotate, key scope, pinned judge, token-spend ledger note | same card tokens; masked value = C-17 mask-badge pairing |
| G Platform card | Tenancy, quota, retention, sovereignty | `.kv` rows; sovereignty row uses `theme.light.brand-text` label + text |
| H Feature flags card | Named toggles with honest on/off text | toggle + C-45 text pairing; `motion.duration.fast` |
| I Danger zone | Freeze all agents (destructive-paired, reversible) | `theme.light.danger-bg` card + icon + label; typed confirm C-34 |
| J Inspector | Who can edit matrix + audit (last change, change type, config hash) + receipt note | `layout.detail-panel-width` (400px) → 48px; `theme.light.surface-card` |
| K Tool-sheet | Per-screen tools | C-39 `voyant-tool-sheet`; `theme.light.surface-elevated`, `shadow.glass` |
| L Agent overlay | Bubble → chat window over screen | C-40 `voyant-agent-overlay`; `zIndex.overlay` |
| M Inbox overlay | Full inbox window over screen | C-41 `voyant-inbox-overlay`; `zIndex.overlay` |

## 4. Buttons & controls

| Control | Class | Behavior |
|---|---|---|
| Config value rows (E/G/H) `Edit`/`Save`/`Cancel` | inline (parity `12 §4` labels) | `role = System` only; Save writes one receipt (before/after + config hash) via `PUT` config paths (`live`, `12 §10`) |
| `rotate` (API key, F) | secondary | Human-only rotation gated by **step-up re-auth** (the one rotation rule of O-22, shared with `16`/`12` key surfaces); masked value; new value display-once to the human `[unverified] · pinned at implementation`; receipt written; agents never see it |
| Judge model row (F) | read-only | Pinned to the CRUCIBLE eval gate (`research/leading-systems-benchmark.md` §4); the change path is an **18 config write under `role = System` with its own receipt** — never a casual toggle and never an Approvals (14) item (G-08: config, not an agent request) `[inferred]` |
| Feature flag toggles (H) | toggle (on/off) | `role = System` only (sole flag-write surface, O-19); each flip writes a receipt; label text states `on`/`off` (never position-only) |
| `Freeze all` (I, tool-sheet) | danger + typed confirm | **Launcher of the ONE freeze command id owned by `01`** (O-01) — no local state machine; typed confirmation = the single phrase `FREEZE <tenant-id>` (G-01) + cascade preview (all agent executions stop in seconds; receipts/drafts preserved) → freeze → receipt; reversible via `thaw`; never deletes |
| `Platform` / `Model & API key` / `Quotas` / `Feature flags` (tool-sheet) | secondary | Scroll/anchor to the card; the same actions the agent drives via J4 on its own lane (read/draft) |
| Agent overlay `Apply`/`Amend`/`Reject` on a config draft | primary / secondary / danger-outline | Human-only decision; `Apply` hidden when the acting principal is the requester (AC-AG-003) |
| Inspector `rollback` (undo) | secondary | Undo writes the inverse config change as a **new receipt** (forward-only) |
| Inbox window `Approve` / `Reject` / `Open` (M, shared C-41) | primary / secondary / ghost | The canonical inbox of every screen (parity `06a §4`); here the needs-you items are config drafts awaiting a human decision — `Approve` hidden for the requesting principal (AC-AG-003) |

## 5. Forms & fields

**LLM configuration (card E):** `provider` (select of registered providers, `GET /llm/providers`,
`live`) · `model_id` (select of provider's models, `GET /llm/models`, `live`) · `base_url` (text,
HTTPS) · `temperature` (number 0–2, default 0.2) · `max_tokens` (integer, ≤ model context) ·
`fallback` (select: second provider under the **same contract**). Per-purpose routing
(`GET /llm/active`, `PUT /llm/active/{purpose}`, `live`) is exposed as the same value set — routing
is configuration, not branding (VOY-UIUX-D-02).
**Keys & judge (card F):** `api_key` — masked (`••••••••`) + `rotate`; scope fixed `platform`;
`judge model` — pinned (CRUCIBLE eval gate); `audit of use` — link to token-spend ledger (spend
aggregation is `spec-only` gap G8 per `12` status line).
**Platform (card G):** `tenancy` (list) · `default_quota` (tokens/month) · `retention`
(receipts-days · sessions-days) · `sovereignty` (region · cipher · transfer policy).
**Feature flags (card H):** `agent runs` · `web data suite` · `auto-undo suggestions` ·
`marketplace (UPTP)` — boolean, each with an honest current-state label.
**Danger zone (card I):** `Freeze all` requires typing the single confirmation phrase **`FREEZE
<tenant-id>`** (C-34; G-01 — the ONE phrase everywhere) and shows the cascade preview before commit.
The control is a **launcher of the ONE freeze command id owned by `01`** (O-01): confirmation,
execution and `frozen-before`/`frozen-after` receipts are `01`'s; this card holds no freeze state of
its own. **Validation:** every form enforces role + tenant binding server-side first; the UI renders
the verdict, never an optimistic one (N-02).

## 6. State matrix (all nine states, per `09 §8`)

| State | Rendering rule |
|---|---|
| **empty** (fresh install, no providers registered) | Editorial voice (`typography.family.editorial`, italic): "Point the platform at your model — the product is LLM-agnostic." + `Register provider` CTA (`live`, `12 §10`); no fabricated defaults |
| **loading** | Skeleton `.kv` rows (`theme.light.surface-card-hover`, `motion.duration.slow` shimmer) + `aria-live="polite"` status |
| **denied (403/401)** | Hard denial card: reason (`role = System` required / `write:settings` missing / tenant-binding), request id, "no settings shown" — never a read-only-but-editable UI. Non-System humans see the denial, not the fields (AC-18-001) |
| **degraded (policy store down)** | Fail-closed banner `theme.light.warning-bg` + icon + label; all writes (`Save`, toggles, `rotate`, `Freeze all`) disabled; read-only values remain labeled with capture time (`09 §8`) |
| **partial-data** | A config feed that failed renders `unavailable` + last-success timestamp; token-spend ledger renders `spec-only · gap G8` — never an estimated number presented as measured (`12 AC-12-010` parity) |
| **pending-approval** | Agent config drafts render `pending-approval` + `act` chip + "review in Approvals" (14); a draft never pre-applies to the live config |
| **conflict** | Two `role = System` humans editing the same key → conflict banner with both revisions, `Amend` / `Overwrite` (typed confirm) + new receipt (e.g. `retention 30d → 45d` audit row) |
| **offline** | WS/status drop → footer badge "Offline" within `motion.duration.slow`; all mutating buttons disabled; config values remain visible labeled with capture time |
| **long-text / i18n** | ES-EC/EN strings wrap at `spacing.4`; long base URLs/provider names truncate with ellipsis + full value on focus (title + aria-label); locale dates; German-length labels wrap, never clip |

## 7. Interactions + keyboard map

| Key | Action |
|---|---|
| `Cmd+K` | Command palette (global; deep-links `/admin/settings?card=…`) |
| `/` | Focus the config search/filter (large settings sets) |
| `Cmd+Enter` | Submit the open config edit form |
| `F` then `Z` | Jump to Danger zone (`Freeze all`) — still requires typed confirmation |
| `E` (on audit row) | Open the change's receipt (screen 15) |
| `Cmd+Z` / inspector undo | Rollback last config change = new receipt (parity `12 §7`) |
| `Esc` | Close overlay/panel/form; clears selection |
| `?` | Keyboard map overlay |

Focus order: A → B → D → E → F → G → H → I → J → K → L/M (overlays last, per shell law `00`).
Destructive controls are never first in tab order.

## 8. Permission & tenant matrix

| Action | role = System (human) | role = Admin (human) | Auditor | Agent (API principal) |
|---|---|---|---|---|
| View LLM/platform/flags config (non-secret) | ✔ | ✔ read + quotas | ✔ (read) | ✔ read-config tool only (granted, non-secret) |
| Edit LLM config / platform / flags | ✔ (`write:settings`) | ✖ 403 | ✖ | ✖ **never** — DENY fail-closed + denial receipt |
| View/rotate API keys | ✔ **human-only** | ✖ | ✖ | ✖ never rendered (`09 §6`) |
| Change pinned judge model | ✔ (separate receipted decision) | ✖ | ✖ | ✖ never (an agent may not choose the model that judges it — parity `12 §9`) |
| `Freeze all` | ✔ (typed confirm) | ✖ | ✖ | ✖ never (renders no freeze affordance as own action — parity `AC-00-012`) |
| Draft a config change | ✔ (self, as diff) | ✔ (proposal) | ✖ | ✔ **propose only** (REJECT-SELF gate) |
| Rollback (undo) | ✔ (new receipt) | ✖ | ✖ | ✖ |
| Quota reads | ✔ | ✔ (`voyant.quotas.*` read) | ✔ | ✔ via granted read tools |

Tenant rule: platform config is global but every read/write is actor- and tenant-attributed; JWT↔
`X-Tenant-ID` mismatch → 403 card. Secret settings (`is_secret` guard parity `13 §9`) are never
editable or renderable for any principal below `role = System` humans.

## 9. AGENT CONTRACT (this screen)

- **Tools invocable here (registered names, via `POST /mcp-gateway/tools/call`):** read-class — the
  visual contract shows `voyant.system.read_config` (**`[unverified] · pinned at implementation`**
  from `GET /mcp-gateway/tools/list`); the UI renders exactly the gateway's filtered set
  (fail-closed, `09 §1`). Verified read-class siblings exist for quotas (`voyant.quotas.usage|tiers`,
  `13 §9`).
- **Approval-required:** every agent-drafted config change (model routing, quotas, flags, retention)
  — human applies (REJECT-SELF).
- **Forbidden moves:** writing any configuration value (DENY terminal per call, no silent retry);
  reading or echoing API keys/secret settings; choosing/switching the model that runs or judges it;
  flipping its own flags/quotas; approving its own proposal; rendering a denied write as success.
- **Receipts:** read invocations return `audit_id` and log `config read · sin cambios`; drafts,
  human applies and rollbacks each write receipts into the shared ledger (screen 15) with the config
  hash of the resulting state.
- **Agnosticism rule:** agent answers on this screen never name or advertise a model/provider brand;
  the transcript states configuration values neutrally (`provider=org-config`, `judge pinned`) —
  VOY-UIUX-D-02 applies to agent output rendering as well.

## 10. API bindings (verified against mounted routers, inventory 2026-12-15; per `12 §10`)

| Mount | Routes | Status | Used by |
|---|---|---|---|
| `/llm` | `GET /providers` · `POST /providers` · `PUT|DELETE /providers/{provider_id}` | `live` (verified `12 §10`) | Provider select (card E) |
| `/llm` | `GET /models` · `POST /providers/{provider_id}/models` | `live` (verified `12 §10`) | Model-id select (card E) |
| `/llm` | `GET /active` · `PUT /active/{purpose}` · `POST /test` | `live` (verified `12 §10`) | Fallback/routing values, `Test provider` |
| `/admin` | `GET /settings` · `PUT /settings/{key}` (secrets non-editable, `is_secret` guard) | `live` (verified `12 §10`/`13 §10`) | Platform card + config Save |
| `/admin` | `GET /tenants` | `live` (verified `13 §10`) | Tenancy row |
| `/governance/quotas` | `GET /tiers|usage|limits` · `POST /set-tier` | `live` (verified `12 §10`) | Quota rows |
| `/features` | `GET /groups` · `POST|PUT|DELETE /groups…` · `GET|POST /…` | `live` (verified `12 §10`) | Feature flags card |
| Freeze-all / thaw transaction | — | `[unverified] · pinned at implementation` — freeze semantics traced to `01` (server-side transaction, AC-01-003), route not inventoried here | Danger zone |
| Token-spend ledger aggregation | — | **`spec-only · gap` (G8)** — spend aggregation unimplemented (`12` status) | `audit of use` row |
| Agent read-config tool | via `POST /mcp-gateway/tools/call` | `[unverified] · pinned at implementation` (visual-contract name `voyant.system.read_config`) | Agent lane |

**Gap register (honest, per inventory 2026-12-15):**
- **Spend aggregation (G8):** `audit of use` links a token-spend ledger that is `spec-only · gap`;
  estimates must never be rendered as measured spend (parity `12 AC-12-010`).
- **Freeze-all endpoint** is design-traced (`01` AC-01-003: one server-side transaction) but not
  inventoried in this file's registry pass — `[unverified] · pinned at implementation`.
- **Judge pinning mechanics:** CRUCIBLE is the eval-gate harness (`research/leading-systems-benchmark.md`
  §4); the *pinning enforcement* (which config key locks it) is `[inferred]` until pinned.
- **Key display-once rotation** assumes an unverified rotation route shape; masking and
  never-render-to-agents rules hold regardless (N-11, `09 §6`).

## 11. Benchmark traceability (`research/leading-systems-benchmark.md`) + why-we-differ

| Requirement ID | Screen surface | Benchmark anchor | Why we differ |
|---|---|---|---|
| VOY-UIUX-F-18-02 | LLM configuration card | §5 open-source posture: model routing is governed config, never marketing — EXCEED | Hardened into law VOY-UIUX-D-02: zero model branding on any surface; model is configuration, never UI |
| VOY-UIUX-F-18-03 | Keys & judge (human-only) | §4 exceed matrix "Eval-gated agent deployment (CRUCIBLE hard gate)" — EXCEED | Judge pinned + keys human-only + never agent-visible; agents cannot choose the model that judges them |
| VOY-UIUX-F-18-04 | Platform card | `08-PALANTIR-BENCHMARK` §5 AIP + developer platform (serving/admin) — SIMPLIFY | Sovereignty + retention shown beside quotas as first-class platform values with receipts |
| VOY-UIUX-F-18-06 | Danger zone Freeze all | §4 exceed matrix "Self-approval ban / fail-closed policy engine" — EXCEED | Freeze is reversible, typed-confirmed, receipted, and agent-proof (never an agent affordance) |
| VOY-UIUX-F-18-07 | Inspector audit + rollback | §4 "Receipts + undo ledger" — EXCEED | Config rollback is undo-as-new-receipt with config hash — change control like an infra platform |
| VOY-UIUX-F-18-05/07 | Flag toggles + config undo | `08-PALANTIR-BENCHMARK` §8 #3 action types spine + undo — CLONE+AGENTIC | Every toggle is a governed write with before/after + config hash; rollback is undo-as-a-new-receipt, never a silent revert |
| VOY-UIUX-F-18-04 | Platform card quotas | `research/leading-systems-benchmark.md` §2.1 "Budgets & cluster policies" — status `partial` (cost ops + quotas `live`; budget enforcement is fail-closed spec) — honesty note: quota truth is rendered `live`, spend enforcement ~~is labeled `spec-only · gap`~~ **RESOLVED 2026-12-16** (PLAN-M3-03: receipted dispatch-time enforcement is live — `apps/agent_ops/limits_gate.py::evaluate_limits` DENY's over-quota dispatches with a DENIAL receipt; tests `tests/agent_ops/test_limits_gate.py`); spend *aggregation* stays `spec-only · gap` (G8) | Enforcement is a receipted dispatch-time policy, never a decorative gauge |

**Where we exceed:** the agnosticism contract itself — no leading system in the benchmark set binds
"zero model branding + config-not-UI + judge pinning" as a normative, testable law (VOY-UIUX-D-02).

## 12. Flows — `VOY-DESIGN-10` J4 (extended platform configuration) + Mermaid

```mermaid
flowchart TD
  E1[Entry - tool-sheet Platform or Model or Quotas or Flags] --> SC[System Settings screen]
  E2[Entry - inbox bell overlay] --> SC
  E3[Entry - agent bubble overlay] --> SC
  E4[Entry - inspector audit rows] --> SC
  SC --> RG{role = System human}
  RG -->|no| HD[Hard denial card - reason + request id]
  HD --> RCP
  RG -->|yes| CD[Config value rows - Edit or Save or Cancel]
  CD --> SV{Server-side role + tenant verdict}
  SV -->|deny| DN[DENY card - no optimistic row]
  DN --> RCP
  SV -->|ok| WR[Write via admin settings or llm config paths - live]
  SC --> RT[Rotate platform API key - human-only]
  RT --> SU{Step-up re-auth}
  SU -->|fail| DN
  SU -->|pass| RN[New value display-once - agents never see it]
  RN --> WR
  SC --> JG[Judge model row - read-only]
  JG --> JD[Separate receipted decision - never a casual toggle]
  JD --> WR
  SC --> FF[Feature flag toggles x4 - honest on/off text]
  FF --> WR
  SC --> FZ[Freeze all - danger zone - launcher of 01 freeze command id]
  FZ --> TC{Typed confirm FREEZE tenant-id + cascade preview}
  TC -->|cancel| SC
  TC -->|confirm| FR[Freeze all agents in seconds - reversible thaw]
  FR --> WR
  AG[Agent config proposal] --> IN[INBOX needs-you + overlay draft]
  IN --> GD{Human decision - approval gate}
  GD -->|Apply - hidden for requester| WR
  GD -->|Amend| AG
  GD -->|Reject| RJ[Rejected receipt - draft retained]
  AG -.-> RS[DENY + denial receipt - agent never writes config]
  SC --> RB[Inspector rollback - undo]
  RB --> WR
  SC --> IA[Inbox Approve or Reject or Open]
  IA --> WR
  WR --> RCP[Receipt - actor + lane + before/after + config hash]
  RCP --> L[Shared ledger - screen 15]
  WR -.-> FC[Degraded policy store - all writes disabled fail-closed]
  WR -.-> TN[JWT vs X-Tenant-ID mismatch - hard 403 card]
```

**Agent lane:**

```mermaid
sequenceDiagram
  actor H as Human - role System
  participant S as Screen 18 System Settings
  participant A as Agent - LLM configurable in System Settings
  participant G as MCP gateway
  participant L as Receipts ledger 15
  H->>A: change the model to another provider
  A->>G: voyant.system.read_config - unverified pin
  G-->>A: non-secret config + audit_id
  A->>S: answer config-only - write DENY - draft proposal rendered
  Note over A,H: REJECT-SELF + never writes config - Apply hidden for the requester
  H->>S: Apply the config draft - human-only
  S->>L: settings.llm_config_changed receipt - before/after + config hash
  Note over S,L: rollback = undo = new receipt - forward-only ledger
```

**Human lane (parity):**

```mermaid
sequenceDiagram
  actor H as Human - role System
  participant S as Screen 18 System Settings
  participant CFG as Config APIs - live per 12 inventory
  participant L as Receipts ledger 15
  H->>S: Model card Save - provider and model id and fallback
  S->>CFG: config write - role + tenant verdict first
  CFG-->>S: saved state + config hash
  S->>L: settings.llm_config_changed receipt
  H->>S: Rotate API key - masked - display-once
  S->>L: settings.key_rotated receipt - value never stored
  H->>S: Feature flag toggle
  S->>L: settings.flag_toggled receipt
  H->>S: Freeze all - typed confirm + cascade preview
  S->>L: settings.freeze_all receipt - reversible thaw
  Note over S,L: secrets human-only - agents never see key values
```

- The flowchart above is the **complete action map** of the module: every §4 control (config Save,
  rotate, judge row, flag toggles, Freeze all, tool-sheet anchors, overlay/inbox decisions,
  rollback), the `role = System` and REJECT-SELF gates, the fail-closed branches and every receipt write.
- Lane rule: reads and writes are receipted alike; both lanes share one ledger (parity `06a §12`).
- J2/J5 coupling: config changes surface in Approvals (14) as proposals and in the audit/evidence
  pack (15) with config-hash continuity.

## 13. Accessibility (WCAG 2.2 AA)

- Focus ring: `border.width.focus-ring` (2px) `theme.light.border-focus` + 2px offset, always
  visible (2.4.7); `Freeze all` is reachable but never first in tab order.
- Color never the only signal (1.4.1): `EDIT`/`READ`/`READ-ONLY`/`HUMAN-ONLY` and on/off flags render
  as icon + label + text (C-45); `ROLE-GATED` pairs a pill with its explanatory sentence.
- Contrast: body text `theme.light.text-primary` on `theme.light.surface-card` (AA); brand text via
  `theme.light.brand-text` (2-step ramp); danger zone uses the 700-step danger text on its wash
  pairing (`01-COLOR §4` rule) — never the 500-step alone.
- Live regions: config saves and freeze/thaw outcomes announce via `aria-live="polite"`; denial and
  degraded banners use `role="alert"`.
- Dialogs (typed confirmations for `Freeze all`, `rotate`, `Overwrite`): `role="dialog"`
  `aria-modal="true"` + focus trap + `Esc`; the confirmation phrase is announced before submit.
- Motion: `motion.duration.*`; `prefers-reduced-motion: reduce` → `motion.duration.reduced`
  (2.3.3 / 2.2.2). Targets ≥24×24 CSS px (2.5.8). Masked keys stay masked to assistive tech (N-11).

## 14. Telemetry + acceptance criteria

Telemetry (to `/alerting` + audit): `settings.screen_viewed`, `settings.llm_config_changed`,
`settings.key_rotated`, `settings.judge_pin_reviewed`, `settings.platform_changed`,
`settings.flag_toggled`, `settings.freeze_all`, `settings.thaw_all`, `settings.rollback`,
`settings.agent_write_denied`, `settings.agent_config_drafted`. Every event carries tenant, actor
(user/agent) and lane; agent events carry `audit_id`. **Event names and payload labels carry zero
model branding (VOY-UIUX-D-02).**

| AC | Statement |
|---|---|
| AC-18-001 | Any principal without `role = System` receives a hard denial card (reason + request id) — no settings fields, no empty view; edit affordances are absent, not disabled (parity `03 §1` no-affordance-leakage). |
| AC-18-002 | The LLM card renders provider, model-id, base URL, temperature, max tokens and fallback as plain configuration values; a whole-file/whole-surface scan finds zero model-branding strings (VOY-UIUX-D-02 gate), and the model never appears as product identity. |
| AC-18-003 | The API key renders masked in every state and is never delivered to any agent principal in any payload (N-11, `09 §6`); `rotate` requires step-up re-auth, writes a receipt, and displays the new value once to the human only (display-once `[unverified] · pinned at implementation`). |
| AC-18-004 | The judge model renders `pinned · CRUCIBLE eval gate` and offers no casual edit affordance; any pin change is an 18 config write under `role = System` with its own receipt — it never routes to the Approvals queue (14) and never becomes an agent request (G-08) (`[inferred]` enforcement path pinned at implementation). |
| AC-18-005 | The platform card renders tenancy, default quota, retention and sovereignty; a retention change shows before/after (e.g. `retention 30d → 45d`) and its receipt with config hash. |
| AC-18-006 | Feature flags toggle only for `role = System`, each flip writes a receipt, and every flag renders its honest state text (`on`/`off`) — an unavailable flag source renders `unavailable`, never a fabricated state; no other screen offers a flag write (O-19). |
| AC-18-007 | `Freeze all` is a launcher of the ONE freeze command id owned by `01` (O-01) and requires the single typed phrase `FREEZE <tenant-id>` with a cascade preview (all agent executions stop in seconds; receipts and drafts preserved), writes a receipt, and is reversible via thaw — the UI never implies deletion. |
| AC-18-008 | Every config change writes one receipt (actor, change type, before/after, config hash); rollback writes the inverse change as a new receipt — the ledger is forward-only (parity `AC-15-003`). |
| AC-18-009 | Agent write attempts return DENY fail-closed with a denial receipt and no optimistic state; agent drafts render `pending-approval` with `Apply` hidden for the requesting principal (AC-AG-003 REJECT-SELF), and agent transcripts carry zero model branding. |
| AC-18-010 | Policy-store outage renders the fail-closed banner and disables `Save`, toggles, `rotate` and `Freeze all` with no optimistic rows; JWT↔`X-Tenant-ID` mismatch renders the hard 403 card (parity `06a AC-06A-003/007`). |
| AC-18-011 | Platform API-key rotation gates behind step-up re-auth — the same single rotation rule stated for every key surface (platform keys here · personal `16` · integration/sensor `12`, O-22); a failed step-up renders DENY and writes no key change. |
