# VOY-UIUX-F-21 — Sharing & Marketplace (outbound/inbound shares · clean rooms · capsules)

**Compliance:** ISO/IEC/IEEE 29148:2018 · ISO 9241-11 · ISO 9241-210 · ISO/IEC 25010:2023 ·
WCAG 2.2 AA · EN 301 549
**Status:** Screen specification of record (forward screen — UI `spec-only`). Honesty markers used
throughout: `live` / `partial` / `spec-only · gap` / `[inferred]` / `[unverified]`, bound to the code
inventory of 2026-12-15. No claim in this file exceeds what the mounted routers and registered MCP
tools can prove. Shares, clean rooms and the marketplace catalog are **NEW surfaces** — their
backends do not exist; every binding is `spec-only · gap` (§10).
**ID scheme:** requirements `VOY-21-<nnn>`; acceptance `AC-21-<nnn>`.
**Visual contract:** `docs/design/mockups/21-data-sharing-marketplace.html` (token-locked mockup
presented for approval before build).
**Parent docs:** `screens/06-scraper.md` (Hub/Runs tabs, ex-06a/06e — skeleton mirrored here; §10
gap-register style, cited verbatim in §10) · `screens/07-agents-mcp-capsules.md` (install = grant
request, `POST /capsules/install`) · `screens/17-users-roles.md` (REJECT-SELF + shared receipts facts)
· `screens/15-receipts-ledger.md` (forward-only ledger; undo = inverse receipt) ·
`08-PALANTIR-BENCHMARK.md` (§8 must-clone #15/#10/#3) · `research/leading-systems-benchmark.md`
(§0 dual-drive law, §2/§2.1 Databricks register, §2.2 peer coverage).
**Tokens:** `docs/design/tokens/voyant-tokens.json` referenced **by name only** (brand-500, surface,
border, tint, ok, warn, danger, info, mono, display, body) — raw hex is a gate violation.

---

## 1. Purpose + user stories

Sharing & Marketplace is the **cross-organization data-exchange surface**: the tenant shares governed
data products with named consumers (Delta-Streaming-class shares), runs privacy-preserving analysis
in clean rooms, and publishes/reuses capsules (UPTP schema). The screen is a *trust surface*: every
share states its masking, its row filters, its expiry and its policy trace; every consumer read is
audited; **installing a capsule never grants permissions** — it opens the grant-request flow (07).
Publishing, revoking and consumer credential issuance are **human-only** transitions.

- **US-21-A** *Data-sharing admin:* "As an admin, I review a drafted share (consumer, objects,
  masking, row filters, expiry) and either publish it or send it back — the policy trace shows me
  `pii.finance` masked and `jurisdiction(EC)` honored before I decide."
- **US-21-B** *Partner/consumer analyst:* "As a consumer-side analyst, I see only what the share
  exposes; my every read lands in the publisher's usage audit."
- **US-21-C** *Agent (operator role):* "As an agent with granted tools, I draft shares with mandatory
  masking and expiry, and I never publish, revoke or issue credentials myself (REJECT-SELF)."
- **US-21-D** *Auditor:* "As an auditor, I open the usage report and the receipts for every state
  transition (DRAFT → LIVE → REVOKED) and verify the masking claims against the policy trace."
- **US-21-E** *Tenant admin:* "As a tenant admin, I install a marketplace capsule only through the
  grant-request flow — the install button tells me exactly which tools it will ask for."

**Merged 2026-12-16 (SCREEN-PRUNE P-03):** this screen absorbs `06f-scraper-data-hub.md` — the
**Web-Data catalog** surface (Data Apps marketplace cards, MCP/REST panels, export form, lineage
notes). Every `VOY-UIUX-F-06F-*` / `AC-06F-*` ID is re-homed here **unchanged** (§1.2 register,
§14 ACs); ownership lines per overlap-adjudication **O-32** (install = *this* screen's dialog over
`07`'s grant-request flow) and **O-31** (export execution = *this* screen's export contract; the
scraper side keeps only CRUD records + the `06` evidence surface).
- **US-06F-A…E (re-homed, P-03):** consumer browses versioned Data Apps cards and installs via a human-approved grant request · owner reviews the agent-drafted package and publishes versioned (never the agent) · agent connects over MCP tenant-bound with exactly its granted tools and receipts per call · developer copies a working `curl` for `/v1/scrape/*` and pulls model-declared export formats · auditor replays installs as grant decisions and verifies lineage + receipts like any ingestion.

### 1.1 DUAL-DRIVE (VOY-UIUX-D-01) — agent lane / human lane / meeting points

| Lane | Surface on this screen | Powers | Limits |
|---|---|---|---|
| Agent-driven | Agent overlay (fab `Assistant`) + INBOX needs-you items; draft tool `voyant.share.draft` `[unverified] · pinned at implementation` (visual contract mock §2 overlay) | drafts shares with masking + row filters + expiry; proposes clean-room jobs; drafts usage-report narratives; coordinates clean-room jobs inside grants | **never publishes, never revokes, never issues consumer tokens/credentials** (human-only); never approves its own request (REJECT-SELF, AC-AG-003 — affordance hidden + service DENY, parity `17 §1.1`); never views raw clean-room rows; unpermitted tools invisible (fail-closed) |
| Human-driven | Tool-sheet (`New share`, `Revoke`, `Clean room`, `Publish capsule`, `Usage report`), share row actions (`Approve`, `Usage`, `Audit`), capsule `Install`, inspector policy trace | authors the identical share artifact directly; publishes, revokes, issues credentials, signs decisions | every agent-drafted share still passes the approval gate (J4); credential secrets never rendered (AC-06-007 law) |

**Where the lanes meet:** (1) **approval gate** — every agent-drafted share surfaces in the INBOX
"needs-you" group and in `/approvals` (screen 14); `Publish` is a **human transition** and the agent
may not perform it on the human's behalf; (2) **shared receipts** — both lanes write the same receipt
shape (actor, lane, before/after, policy verdicts, undo handle) into the one forward-only ledger
(screen 15); undo is always a **new (inverse) receipt**, never a silent revert (parity `15 §intro`,
`17 §1.1`).

**VOY-UIUX-D-02 (LLM-agnostic law):** the agent lane runs through an **LLM (configurable, System
Settings)** — no model branding appears on this screen, in receipts, or in tool transcripts; the
composer and provenance chips name the *lane*, never a vendor.

### 1.2 Requirement register (shall)

| ID | Requirement (shall) | AC |
|---|---|---|
| VOY-21-001 | The screen shall render outbound and inbound share cards carrying consumer, shared objects, masking (`customer_id` → hash, `email` → drop), row filters (`region = Sierra`), expiry date, and status `DRAFT` / `LIVE` / `REVOKED` | AC-21-001 |
| VOY-21-002 | The inspector shall render a per-share policy trace (e.g. `pii.finance → masked`, `jurisdiction(EC) ∧ export → no cross-border`) with per-rule verdict `PASS` / `FAIL` and the verifying component named | AC-21-002 |
| VOY-21-003 | The clean-room panel shall state its privacy guarantees (`k-anonymity ≥ 50`, aggregate-only outputs) and shall never render raw participant rows to any principal | AC-21-003 |
| VOY-21-004 | Marketplace capsules shall show UPTP schema status, publisher and tools count; `Install` shall open the grant-request flow (07) and shall **never** grant permissions by itself | AC-21-004 |
| VOY-21-005 | Every consumer read of a share shall be recorded in the usage audit and be reachable from `Usage` / `Audit` with actor, object and timestamp | AC-21-005 |
| VOY-21-006 | `Revoke` shall be a human-only transition with typed confirmation; publish and consumer credential/token issuance shall be human-only | AC-21-006 |
| VOY-21-007 | The agent lane shall draft shares with mandatory masking and a stated expiry; a draft without both shall be rejected at draft time | AC-21-007 |
| VOY-21-008 | All share, clean-room and marketplace backend bindings shall render `spec-only · gap` honesty labels (new surfaces, no verified backend); no affordance may imply a live share API | AC-21-008 |
| VOY-21-009 | Every state transition (`DRAFT → LIVE`, `LIVE → REVOKED`, draft deletion) shall write a receipt to the shared ledger (screen 15); undo is a new inverse receipt | AC-21-009 |
| VOY-21-010 | KPIs and usage counts shall be computed only from verified feeds; missing data renders `unknown` — never `0` and never a fabricated number | AC-21-010 |
| VOY-21-011 | REJECT-SELF shall be enforced twice for share publish/revoke/install approvals: affordance hidden for the requesting principal and the service refuses fail-closed with a denial receipt | AC-21-011 |
| VOY-21-012 | The nine-state matrix (§6) shall be honored; `unknown` and `stale` states shall be visually distinct from `empty` and from `complete` | AC-21-012 |
| VOY-21-901 | The Open protocol interop panel shall render the recorded open-protocol decision, the recipient connect string and the recipient usage audit; share exports shall be consumable without a Voyant account, both lanes may request them (agent tool + human control, same receipt shape) and every export shall write a receipt | AC-21-901 |
| VOY-21-902 | The open-protocol decision (adopt open protocol vs receipt-only export) shall be recorded as a human-only, receipted decision — agents may propose it, never record it (REJECT-SELF) — and the whole interop engine shall render `spec-only · gap` | AC-21-902 |
| VOY-21-903 | Partner Connect shall offer one-click integration setup that auto-provisions tokens/connections under a **human-only provisioning gate** (REJECT-SELF enforced twice) with one receipt per provisioned resource; undo = new inverse receipt | AC-21-903 |

**Re-homed from `06f` (P-03) — IDs unchanged, statements verbatim (Web-Data catalog):**

| ID | Requirement (shall) | AC |
|---|---|---|
| VOY-UIUX-F-06F-01 | The marketplace shall render Data Apps as versioned cards (dataset/scraper packaged as an app) with honest status; the marketplace as a whole is labeled a design target (`spec-only · gap`) | AC-06F-001 |
| VOY-UIUX-F-06F-02 | Install shall be a **grant request**: a human approves the requested tool grants before the app can act; agents never approve their own requests; revoke/uninstall is typed-confirmed and receipted | AC-06F-002, AC-06F-010 |
| VOY-UIUX-F-06F-03 | Publishing shall be agent-draft → **human publish**, versioned, with the draft's provenance lane visible | AC-06F-003 |
| VOY-UIUX-F-06F-04 | The MCP panel shall render exactly `GET /mcp-gateway/tools/list` (unpermitted tools invisible), bind the agent principal to the tenant, and render the agent model as governed configuration only (VOY-UIUX-D-02: no model branding in UI) | AC-06F-004 |
| VOY-UIUX-F-06F-05 | The REST panel shall present real `/v1/scrape/*` calls with Bearer auth + `X-Tenant-ID`, token names only (never a real token) | AC-06F-005 |
| VOY-UIUX-F-06F-06 | Exports shall offer the model-declared formats (JSON · CSV · Excel · XML · JSONL · Parquet) and label scheduled/auto delivery `spec-only · gap` (no executor exists) | AC-06F-006 |
| VOY-UIUX-F-06F-07 | Scraped data shall carry lineage edges + receipts like any ingestion, linkable from every app and export row | AC-06F-007 |
| VOY-UIUX-F-06F-08 | The screen shall render grant-pending, app-degraded, export-failed, denied-403 and empty-marketplace states per §6 with no optimistic rows | AC-06F-008, AC-06F-009 |

## 2. High-fidelity annotated mock (shell nav + canvas + inspector + overlays)

Derived from `21-data-sharing-marketplace.html`:

```
┌────────────────────────────────────────────────────────────────────────────────────────────────┐
│ A SHELL TOP BAR · Sharing & Marketplace                                                        │
│   mono subtitle: shares · clean rooms · capsules (UPTP) · consumidores · instalar = solicitud   │
│   [Menú][Inspector][YACHAQ.AI] [Inbox 🔔]  MR María Ruiz · Admin · acme-prod                   │
├──────────────┬─────────────────────────────────────────────────────────────┬───────────────────┤
│ B SHELL NAV  │ C CANVAS — KPI STRIP (E)                                    │ D INSPECTOR       │
│  Operations  │  7 outbound shares · 2 inbound shares ·                     │  · share          │
│   Mission    │  3 capsules publicadas · 0 breaches 90d                     │  andes-sales-agg  │
│   Sources    │─────────────────────────────────────────────────────────────│  · draft          │
│   SQL        │ F OUTBOUND SHARES                                           │───────────────────│
│   Ontology   │  andes-sales-agg · Andes Retail · 2 objetos · máscara       │ consumer          │
│   Pipelines  │   customer_id · expira 2026-03-31          DRAFT [Approve]  │  Andes Retail ·   │
│   Scraper    │  sierra-benchmarks · Sierra Foods · 1 objeto · agregado     │  contract v2      │
│   Streaming  │   mensual · sin PII                       LIVE   [Usage]    │ objects           │
│  Build       │  lab-feed · acme-lab · revocado por política                │  sales_agg_monthly│
│   Workspaces │   jurisdicción(EC)              REVOKED      [Audit]        │  · products_dim   │
│  Agents      │─────────────────────────────────────────────────────────────│ masking           │
│   Agents&MCP │ G CLEAN ROOMS · análisis sin exponer filas                  │  customer_id →    │
│   Approvals ●3│  room  cr-andes-01 · 2 partícipes                          │  hash · email →   │
│   Receipts   │  job   overlap de clientes · k-anon ≥ 50                    │  drop             │
│   Evals      │  output solo agregados · sin filas crudas                   │ row filter        │
│  Govern      │  NOTE el agente coordina el job · ver resultados sensibles  │  region = Sierra  │
│   Governance │   es humano                                                 │ expires           │
│   Admin      │─────────────────────────────────────────────────────────────│  2026-03-31 ·     │
│ [System      │ H MARKETPLACE · capsules (UPTP)                             │  renovación =     │
│  healthy OK] │  Ventas Ops · KPIs · publisher acme-prod · tools 3 ·        │  humano           │
│              │   uptp schema OK               PUBLISHED       [Install]    │───────────────────│
│              │  Talento Ops · headcount · publisher acme-lab ·             │ POLICY TRACE      │
│              │   install = grant request      PUBLISHED       [Install]    │  pii.finance →    │
│              │  mono note: instalar una capsule NUNCA otorga permisos por  │  masked    PASS   │
│              │   sí mismo · abre el flujo de grant request (07) con        │  jurisdicción(EC) │
│              │   aprobación humana                                         │  ∧ export  PASS   │
│              │                                                             │  RECEIPT publish  │
│              │                                                             │  es transición    │
│              │                                                             │  humana · cada    │
│              │                                                             │  lectura auditada │
├──────────────┴─┴───────────────────────────────────────────────────────────┴───────────────────┤
│ TOOL-SHEET · Tools · Sharing & Marketplace — the agent drives the same tools via J4             │
│  [add_link New share] [block Revoke] [groups Clean room] [storefront Publish capsule]           │
│  [monitoring Usage report] · collapse keyboard_arrow_down                                       │
└────────────────────────────────────────────────────────────────────────────────────────────────┘
```

**Overlay windows (from the same HTML):**

```
INBOX (Inbox 🔔 → window)                    ASSISTANT (fab auto_awesome → window)
▸ Needs you                                  TÚ: Comparte el dataset de ventas agregado
  · Grant request · explorador-01 ·            con el partner Andes.
    9→12 tools · REJECT-SELF          [Approve] V: Redacté el share andes-sales-agg: solo agregados
    expira 2026-12-31                 [Reject]    (sin PII), filtro región Sierra, expira
  · Invitation · carlos@acme.ec ·               2026-03-31, máscara en customer_id. La publicación
    Analyst · aprobación humana       [Approve]   y los secretos del consumidor son humanos.
                                    [Reject]   TOOL voyant.share.draft · 0.6s [unverified] · pinned at implementation
  · Mention · @maria en orders 1000-1099  [Open]  share andes-sales-agg · objects 2 · masking
▸ Updates & receipts                           customer_id hash · rows region=Sierra ·
  · Receipt r-8847 · agents.list · solo         expires 2026-03-31 · publish = human-only
    lectura · ALLOW · sin mutación        V: RECEIPT share borrador · publicación pendiente ·
  · Receipt r-8842 · ingest orders ·            undo = revoke share · usage auditable
    undo handle v1 · lineage edge activo
  · Policy stop · explorador-01 · run      COMPOSER: "Pide, propón o corrige — el agente
    detenido · revisa 06E                          opera con gobernanza…" [send arrow_upward]
  DUAL-DRIVE · mismo inbox para el agente ·
  voyant.inbox.list [unverified] · pinned at implementation ·
  cada decisión humana queda en el ledger
```

## 3. Layout regions (→ tokens)

| Region | Purpose | Geometry / tokens |
|---|---|---|
| A Shell top bar | Title, mono subtitle, pane toggles (`Menú`, `Inspector`, `YACHAQ.AI`), `Inbox` trigger, userchip | surface (elevated), sticky layer, display family for the title |
| B Shell nav | Global navigation (shipped sidebar; `Workspaces` is the active group on this screen) | sidebar 240px / collapsed 64px, surface (sidebar), body family |
| C Canvas | Scrollable content column | content padding, surface (page wash) |
| D Inspector | Selected share: consumer, objects, masking, row filter, expires + policy trace | detail panel 400px → 48px, surface (card), border (default) |
| E KPI strip | 4 stat tiles: outbound shares · inbound shares · capsules publicadas · breaches 90d | tile grid, surface (card), display family values, mono captions |
| F Outbound shares | Row list: name · consumer · mono descriptor · status indicator · one row action | row height 40px, border (divider), status pill = icon + label + text (never color-only) |
| G Clean rooms | Card: room, job, output guarantees + NOTE receipt | surface (card), mono values, tint (note) receipt band |
| H Marketplace | Capsule rows: name, publisher, tools count, UPTP schema status, `Install` | row height 40px; mono footnote under the list |
| Tool-sheet | Bottom sheet with the five screen tools; same tools drive the agent lane (J4) | sheet, surface (elevated), grip + collapse handle |
| Inbox overlay | Full window: needs-you / updates & receipts (shared with the agent) | overlay panel, surface (elevated), severity pills (ok/warn/danger/info) |
| YACHAQ.AI overlay | Agent chat window; tool transcript renders tool name + duration + payload summary | overlay panel, mono tool block, tint (receipt) bands |
| Agent fab | `YACHAQ.AI` launcher (official YACHAQ mark — `assets/logo-yachaq-clean.png`) | brand-500 fill, round target ≥ 24×24 CSS px |

## 4. BUTTON / FUNCTIONALITY REGISTER (every control in the HTML mock)

| Control (label · icon) | Class | Enabled / disabled | Click behavior → resulting state change | Permission | Receipt written | Undo |
|---|---|---|---|---|---|---|
| `New share` (add_link) · tool-sheet | secondary | Enabled for Admin/Operator/Analyst with `write:shares` `[unverified] · pinned at implementation`; disabled offline | Opens the share form (§5) empty; submit creates a `DRAFT` share row + inspector selection | `write:shares` | `share-created` receipt (actor, lane) | Draft delete = inverse receipt |
| `Revoke` (block) · tool-sheet | danger-outline | Enabled only on `LIVE` shares, **human-only** (Admin); disabled on `DRAFT`/`REVOKED` | Typed confirm ("revoke") → status `REVOKED`, consumer reads denied, row action becomes `Audit` | Admin (human-only) | `share-revoked` receipt (before/after + policy verdicts) | Re-enable = new share (no un-revoke; forward-only ledger) |
| `Clean room` (groups) · tool-sheet | secondary | Enabled with `write:shares`; disabled when policy store degraded | Opens clean-room create dialog (§5): participants, job, `k-anonymity ≥ 50`, aggregate-only flag (fixed on) | `write:shares` | `cleanroom-created` receipt | Delete room = inverse receipt |
| `Publish capsule` (storefront) · tool-sheet | primary | Enabled on a validated UPTP draft; **human-only** transition | Publishes capsule → row status `PUBLISHED`, appears in marketplace list | Admin (human-only) | `capsule-published` receipt | Unpublish = new receipt |
| `Usage report` (monitoring) · tool-sheet | secondary | Enabled when ≥1 `LIVE` share exists; else disabled with tooltip | Opens usage report (per-consumer reads, actors, timestamps) — every read audited | `read:shares` | `usage-report-exported` receipt on export | Export is immutable (no undo) |
| Row `Approve` (task_alt) · share `DRAFT` | primary xs | Enabled for human approver; **hidden/disabled when REJECT-SELF applies** (actor == drafter) | Publishes the draft: `DRAFT → LIVE` after policy-trace `PASS` gate | Admin/Operator (not the requesting principal) | `share-published` receipt + approval item resolved | Revoke (human-only) |
| Row `Usage` (monitoring) · share `LIVE` | ghost xs | Enabled for `read:shares` | Opens the consumer-read audit view for that share | `read:shares` | read-only (invocation `audit_id`) | — |
| Row `Audit` (history) · share `REVOKED` | ghost xs | Enabled for all roles (read) | Opens the receipt chain of the share (create → publish → revoke) | `read:audit` | read-only | — |
| Row `Install` (download) · capsule | ghost xs | Enabled with `install:capsule`; disabled when the capsule's UPTP schema check fails | **Install = grant request** (07) — **O-32: the dialog on *this* screen is the suite's one install surface**; it creates the installation record *and* an approval item for the tools it needs — **never auto-grants** | `install:capsule` + human approval | `capsule-install-requested` receipt + grant-request item | Reject request = inverse receipt |
| `Colapsar menú` (chevron_left) · pane-collapse | icon button | Always | Collapses the sidebar 240px → 64px (shell behavior, screen 00) | any | none | re-expand |
| `Menú` (menu) · pane-toggle | ghost | Always | Toggles the mobile/overlay menu pane (shell, screen 00) | any | none | — |
| `Inspector` (view_sidebar) · pane-toggle | ghost | Always | Toggles the detail panel 400px ↔ 48px | any | none | — |
| `YACHAQ.AI` (forum) · pane-toggle | ghost | Always | Opens/closes the YACHAQ.AI overlay on this screen | any | none | — |
| `Inbox` (notifications) · btn-icon | icon button | Always | Opens the Inbox overlay window (needs-you / updates & receipts) | any | ack writes receipts (below) | ack undo = new receipt |
| `Colapsar inspector` (chevron_right) · detail-head | icon button | Always | Collapses the inspector to 48px rail | any | none | re-expand |
| `Approve` (task_alt) · inbox grant-request item | primary xs | **Hidden when REJECT-SELF applies** (requester == approver) | Approves the grant request (9 → 12 tools) → item leaves needs-you | human approver | `grant-approved` receipt | Revoke grant = new receipt |
| `Reject` (close) · inbox grant-request item | ghost xs | Enabled for human approver | Rejects the draft → `rejected` receipt; draft stays queryable | human approver | `grant-rejected` receipt | re-draft |
| `Approve` (task_alt) · inbox invitation item | primary xs | **Hidden when REJECT-SELF applies** | Approves the invitation (screen 17 flow) | human approver | `invitation-approved` receipt | revoke invite = new receipt |
| `Reject` (close) · inbox invitation item | ghost xs | Enabled for human approver | Rejects the invitation draft | human approver | `invitation-rejected` receipt | re-draft |
| `Open` (open_in_new) · inbox mention item | ghost xs | Always | Deep-links the comment thread (screen 04/14) | `read:comments` | read-only | — |
| `Minimize` (remove · js-min) · inbox/assistant windows | icon button | Always | Minimizes the overlay window to its trigger | any | none | restore |
| `Close` (close · js-close) · inbox/assistant windows | icon button | Always | Closes the overlay window | any | none | re-open |
| `Maximize` (open_in_full · js-max) · assistant window | icon button | Always | Toggles the assistant window between docked and full width | any | none | restore |
| `Send` (arrow_upward) · composer | primary (round) | Enabled when input non-empty; disabled offline | Sends the prompt to the agent lane → tool transcript + drafted artifact (`pending-approval`) | granted tools only | `audit_id` per tool invocation | — |
| `Assistant` (auto_awesome) · agent-fab | primary (round) | Always | Opens the Assistant overlay (agent lane at parity) | any | per tool invocation | — |
| Tool-sheet collapse (keyboard_arrow_down) | icon handle | Always | Collapses/expands the tool-sheet | any | none | — |
| KPI tile (stat link, not a button in the mock) | link | Always | Drills to the filtered list (shares / capsules) | `read:shares` | read-only | — |
| `Exportar share` (share) · interop panel | ghost xs | Enabled with `write:shares` only when the open-protocol decision is recorded; else disabled fail-closed | Exports the share in open protocol — consumable without a Voyant account; connect string issued + usage audit on | `write:shares` + recorded decision | `interop-export` receipt | undo = inverse receipt |
| `Conectar partner` (link) · Partner Connect mini-panel | ghost xs | **human-only** (Admin); hidden/disabled for the agent principal | One-click integration setup — auto-provisions tokens/connections via the human-only provisioning gate | Admin (human-only, REJECT-SELF) | `partner-provisioned` receipt per token/connection | Revoke connection = new receipt |

**Mock button inventory (verbatim render strings from the HTML, HTML order — one row per `<button>`;
icon token + label as rendered): `chevron_left` (aria `Colapsar menú`) · `menu Menú` ·
`view_sidebar Inspector` · `forum YACHAQ.AI` · `notifications` (aria `Inbox`) · `task_alt Approve` ·
`monitoring Usage` · `history Audit` · `download Install` · `chevron_right` (aria
`Colapsar inspector`) · `remove` (window `Minimize`) · `close` (window `Close`) · `task_alt Approve`
(inbox grant request) · `close Reject` (inbox grant request) · `task_alt Approve` (inbox invitation) ·
`close Reject` (inbox invitation) · `open_in_new Open` · `add_link New share` · `block Revoke` ·
`groups Clean room` · `storefront Publish capsule` · `monitoring Usage report` · `remove` (assistant
`Minimize`) · `open_in_full` (assistant `Maximize`) · `close` (assistant `Close`) · `auto_awesome`
(aria `YACHAQ.AI`). Non-button interactive nodes rendered by the mock (composer `Send` = icon
`arrow_upward`, tool-sheet collapse = icon `keyboard_arrow_down`, userchip `expand_more`) are
specified in the register above for behavior parity. Additive 2026-12-16 (open protocol interop
panel + Partner Connect mini-panel): `share Exportar share` · `link Conectar partner`.

## 5. Forms & fields

**Share form** (`New share` / agent draft — identical schema both lanes, parity `17 §1.1`):
`name` (slug, mono), `consumer` (partner identity + contract version), `objects` (multi-select of
ontology objects), `masking` (per-column: `customer_id → hash`, `email → drop` — **required, ≥1 rule**;
none-per-column requires explicit `raw` justification + Admin), `row_filter` (predicate, e.g.
`region = Sierra`), `expires` (**required**, future date; renewal is human-only), `jurisdiction`
(default `EC`; cross-border requires policy `PASS`). Validation: masking and expiry mandatory for
agent drafts (VOY-21-007); expiry must be a future date; at least one object; name unique per tenant.
Validation failure blocks submit with inline reason (`danger` + text, never color-only).

**Clean-room dialog:** `room` name, `participants` (≥2), `job` description, `k-anonymity threshold`
(default 50, minimum 50 — cannot be lowered), `output` fixed to aggregate-only (not editable). Raw
row inspection is not a form field for any principal (VOY-21-003).

**Capsule install dialog:** read-only summary (publisher, tools count, UPTP schema verdict) + tool
list the capsule will *request*; submit creates the grant request — the dialog states "installar
una capsule NUNCA otorga permisos por sí mismo" in editorial voice. No credential fields exist here;
consumer secrets are human-only (`09 §6`) and are never rendered on this screen.

**Inbox filters:** group (needs-you / updates & receipts), actor (human/agent), severity.
**Usage report filters:** consumer, object, date range; export = immutable artifact + receipt.

## 6. State matrix (all nine states)

| State | Rendering rule |
|---|---|
| **empty** (no shares yet) | Editorial voice (display family, italic): "Comparte tu primer dataset gobernado" + `New share` CTA; share list replaced by the voice, not a bare empty grid; KPI tiles render `0` **only** when the feed confirms zero rows |
| **loading** | Skeleton rows/tiles with slow shimmer + `aria-live="polite"` status; row actions disabled |
| **partial** | Share list renders while the usage feed lags: `Usage` shows "usage up to hh:mmZ" freshness note (parity `15` partial-data); one failing tile never blanks the strip |
| **error** | Feed failure → tile `unavailable` + last-success timestamp; share mutation failure → toast with request id and the prior state restored — never a half-transitioned row |
| **permission-denied (403/401)** | Hard denial card: reason (`read:shares` / `install:capsule` / tenant binding), request id, "no data shown" — never an empty list. JWT ↔ `X-Tenant-ID` mismatch → 403 card citing `tenant-binding` |
| **stale** | Usage counts or policy traces older than their freshness SLO carry a `stale` badge + capture time; stale ≠ green and stale ≠ zero |
| **unknown** | Missing feeds render `unknown` (never `0`, never `OK`); `breaches 90d` renders `unknown` if the policy feed is unreachable (VOY-21-010) |
| **optimistic** | **Not used for share state transitions.** `DRAFT → LIVE` and `REVOKED` render only after the 2xx + receipt; row shows `pending-approval` chip meanwhile (no optimistic publish, ever) |
| **complete** | All shares `LIVE`/`REVOKED` with fresh policy traces: quiet state, status pills resolve to `LIVE`/`REVOKED` text + icon; inspector shows the full trace with `PASS` verdicts |

## 7. Keyboard & focus map

| Key | Action |
|---|---|
| `Cmd+K` | Command palette: "new share", "revoke …", "open capsule …" (deep links) |
| `Cmd+Enter` | Submit the focused form/dialog (New share / clean room / install request) |
| `/` | Focus the list filter |
| `G` then `S` / `G` then `A` / `G` then `R` | Go to Shares / Approvals (14) / Receipts (15) |
| `I` | Toggle the Inbox overlay |
| `↑` / `↓` | Traverse share/capsule rows and inbox items |
| `P` / `U` / `T` (on a share row) | Publish (draft, human-only) / Usage / audiT |
| `A` / `R` (on an inbox item) | Approve / Reject — **absent when REJECT-SELF applies** |
| `Esc` | Close overlay / dialog; second `Esc` returns focus to the invoking control |
| `?` | Keyboard-map overlay |

Focus order: A → B → C (E → F → G → H) → tool-sheet → D (inspector) → overlays; the agent fab is
last (shell law `00`). Focus ring: 2px brand-500 ring + 2px offset, always visible (2.4.7).

## 8. Permission & tenant matrix

| Action | Admin | Operator | Analyst | Viewer | Service-account |
|---|---|---|---|---|---|
| View shares, clean rooms, marketplace | ✔ | ✔ | ✔ | ✔ (own tenant) | ✔ if `read:shares` + permitted tool |
| Draft share (form or agent tool) | ✔ | ✔ | ✔ | ✖ | ✔ **propose only** (draft tool, granted) |
| Publish (`DRAFT → LIVE`) / revoke / issue consumer token | ✔ **human-only** | ✔ publish own drafts, not revoke | ✖ | ✖ | ✖ **never** (AC-AG-003; hidden + service DENY) |
| Approve an agent-drafted share | ✔ **if not the drafter** (REJECT-SELF) | ✔ if not the drafter | ✖ | ✖ | ✖ **never** |
| Create clean room / run its job | ✔ | ✔ | ✔ propose | ✖ | ✔ coordinate job within grants; **raw results human-only** |
| View clean-room raw rows | ✖ (none — aggregate-only output, VOY-21-003) | ✖ | ✖ | ✖ | ✖ |
| Install capsule (grant request) | ✔ (`install:capsule`) | ✔ request | ✔ request | ✖ | ✔ request via granted tool; approval human |
| Usage report / audit read | ✔ | ✔ | ✔ | ✔ (read) | ✔ read via granted tools |
| Export usage report | ✔ | ✔ | ✔ | ✖ | ✖ (approval-routed) |

Tenant rule: every route is tenant-scoped (`X-Tenant-ID` bound to JWT; mismatch 403). Cross-tenant
share/capsule ids → 404/403, never a leak. Consumer reads are scoped by the share's masking +
row filters at read time, and every read is audited (VOY-21-005).

## 9. AGENT CONTRACT (this screen)

- **Tools invocable here (registered via `POST /mcp-gateway/tools/call`):**
  `voyant.share.draft` `[unverified] · pinned at implementation` (mock transcript — drafts share +
  masking + expiry), `voyant.shares.list|get|create` `[unverified] · pinned at implementation`
  (draft-only), `voyant.usage.report` `[unverified] · pinned at implementation` (read),
  `voyant.cleanroom.propose` `[unverified] · pinned at implementation` (job coordination),
  `voyant.capsule.install` `[unverified] · pinned at implementation` (creates the *grant request*
  only), `voyant.inbox.list` `[unverified] · pinned at implementation` (mock),
  `voyant.audit.query` `[unverified] · pinned at implementation` (read).
  **All spellings `[unverified] · pinned at implementation`** — exact names pinned from
  `GET /mcp-gateway/tools/list` at build time. Unpermitted tools are **invisible** (fail-closed,
  `09 §1`) and DENY is terminal per call.
- **Grant model:** `execute:tool:<name>` scoped leases (subject, resource, tenant, expiry,
  justification) per `07 §3`; the agent executes only within active leases.
- **Approval-required:** every share the agent drafts (publish gate), every clean-room job that would
  expose a new output, capsule installs (grant requests), usage-report exports.
- **Forbidden moves (human-only):** `Publish capsule`, `Revoke`, consumer token/credential issuance,
  approving/rejecting its own request (**REJECT-SELF** — hidden affordance + service DENY + denial
  receipt, parity `17 §9`); viewing raw clean-room rows; seeing secrets; acting on another tenant's
  identifiers; silently retrying a DENY.
- **Receipts:** every gateway invocation returns `audit_id`; share create/publish/revoke, install
  requests and usage exports all write receipts to the shared ledger (screen 15) with before/after
  and the policy verdicts that gated them.
- **Plan provenance / VOY-UIUX-D-02:** agent artifacts on this screen are labeled with their lane
  ("agent draft") and the model behind the lane is **LLM (configurable, System Settings)** — receipts
  and tool transcripts never carry a vendor name.

## 10. API bindings + GAP REGISTER

**Gap register (honest, per inventory 2026-12-15 — style parity: `screens/06a` §10 ·
`screens/06e` §10):** shares, clean rooms and the marketplace catalog are **NEW surfaces**. No share,
clean-room or marketplace-catalog router exists in the mounted inventory today. Every binding below
is `spec-only · gap` unless a verified anchor is named.

| Surface | Binding | Status | Used by |
|---|---|---|---|
| Shares CRUD / publish / revoke | `POST|GET /v1/shares…` (route spellings `[unverified] · pinned at implementation`) | **`spec-only · gap` — no verified backend** | Share list, inspector, row actions |
| Share policy trace | `GET /v1/shares/{id}/policy-trace` `[unverified]` | **`spec-only · gap`**; verdicts today come from the AEGIS policy engine (`live` evaluation, `09`) whose trace feed is `[inferred]` | Inspector policy trace |
| Consumer usage audit | `GET /v1/shares/{id}/usage` `[unverified]` | **`spec-only · gap`**; per-call `audit_id` auditing is `live` at the gateway | `Usage`, `Usage report` |
| Clean rooms | `POST /v1/cleanrooms…` `[unverified]` | **`spec-only · gap` — no verified backend** | Clean-room card/dialog |
| Marketplace catalog | `GET /v1/marketplace/capsules` `[unverified]` | **`spec-only · gap`** | Marketplace list |
| Capsule install (grant request) | `POST /capsules/install` (permission `install:capsule`) | `live` **anchor per `07 §4`**; approval wiring `spec-only` | `Install` row action (O-32: this screen's dialog drives `07`'s flow) |
| Web-Data catalog (merged 06f) | Data Apps cards + `Publish`/`Install` over the marketplace catalog above; MCP panel = `GET /mcp-gateway/tools/list` (`live`, gateway: 82 tools / 27 scraper as of 2026-12-15); REST panel = real `/v1/scrape/*` (`live`) | catalog `spec-only · gap` (docs-mentions-only); MCP/REST panels `live` | Marketplace section (annex visual in `mockups/06f-scraper-data-hub.html`) |
| Export execution (O-31) | this screen's export contract (`share.interop-export`, `usage.report_exported`, `capsule.export` `[unverified]` route names) + model-declared formats JSON · CSV · Excel · XML · JSONL · Parquet | `spec-only · gap` — **no executor**; scraper-side `/v1/scraper/v2/exports` is CRUD-only records (`06 §10`) and the `06` Runs evidence surface is the read path | `Export` actions + 06 evidence surface |
| `ingest.web.archive` (UPTP) | payload defect carried from 06f: adapter sends `{url}` where the tool expects a `urls` list | `spec-only · gap` (defect, unshipped) | capsule tool transcript honesty |
| Open-protocol interop engine (export + connect string) | `POST /v1/shares/{id}/interop-export` `[unverified]` | **`spec-only · gap` — no verified backend**; the decision record is human-only + receipted (VOY-21-902) | `Exportar share` panel |
| Partner Connect auto-provisioning | `POST /v1/partners/connect` `[unverified]` | **`spec-only · gap`**; provisioning gate human-only + receipted (VOY-21-903) | `Conectar partner` mini-panel |
| UPTP schema validation | `/uptp` spine (per `07`) | `live` spine `[unverified]` route spellings pinned at implementation | `uptp schema OK` badge |
| Governance / approvals / audit | `/governance`, `/approvals`, `/audit` (per `09`/`14`/`15`) | `[inferred]` — feed routes pinned at implementation | Inbox grouping, policy verdicts, receipts |
| Agent tool gateway | `GET /mcp-gateway/tools/list`, `POST /mcp-gateway/tools/call` | `live` | Agent lane (§9) |

Additional honesty rules: no affordance on this screen may imply an executing share pipeline; the
`breaches 90d` KPI is computed from policy-feed events `[inferred]` and renders `unknown` when that
feed fails; "instalar = solicitud" is rendered in the subtitle so the grant semantics are visible at
all times. The interop engine and Partner Connect provisioning are `spec-only · gap` end-to-end
(VOY-21-901…903) and their mockup figures are illustrative `[unverified]`. Merged 06f honesty
(marketplace is docs-mentions-only `spec-only · gap`; capsule tool names `[unverified]`; exports
CRUD-only on the scraper side) survives verbatim above — `templates.run` is a resolver NO-OP,
`skill.execute` is `[partial]`, and `ai.generate|match` is deterministic keyword scoring with zero
LLM.

## 11. Benchmark traceability (`08-PALANTIR-BENCHMARK.md` §8 · `research/leading-systems-benchmark.md` §2, §2.1, §2.2)

**Palantir must-clone (`08-PALANTIR-BENCHMARK.md` §8):** **#15** access grants + request-access-
computing-everything + approvals inbox — implemented by `Install` = grant request (07) and the
REJECT-SELF approval rows at the meeting points (§1.1); **#10** inline action form / governed
write-back with validation — implemented by the §5 share form (mandatory masking + expiry, submit
blocked with inline reason); **#3** action-types spine (parameters → submission criteria → execution
→ side effects → undo + action log) — implemented by the publish/revoke transitions (policy-trace
criteria, consumer-read side effects, inverse-receipt undo). Clone decision: **CLONE+AGENTIC** — the
grant/approval spine is cloned; the agent draft lane and the receipts law are Voyant's additions.

| Requirement ID | Screen surface | Benchmark anchor | Why we differ |
|---|---|---|---|
| VOY-21-001 | Outbound/inbound share cards | §2.1 Databricks "Delta Sharing / OpenSharing" row (`MISSING` in the register, RFP: "share-by-receipt export or full Delta-Sharing analogue") + §2.2 coverage row "Cross-org data sharing, masking, expiry" — status `gap (spec-only · gap)`, this screen is its spec of record. Honesty note: NEW surface, no verified backend (§10) | Every share carries masking, row filters, expiry and a receipt chain; sharing is governed, not a URL |
| VOY-21-002 | Policy trace (`pii.finance` masked, `jurisdiction(EC)`) | §2 Unity Catalog governance + peer masking/policy surfaces (Immuta/Collibra-class, §2.2) | Verdicts are shown *before* the human decision, per rule, with the verifying component named |
| VOY-21-003 | Clean rooms (k-anon ≥ 50, aggregate-only) | §2.1 Databricks "Clean rooms + identity resolution" row — `CUT` by decision, reintroduced here as a governed surface; status `spec-only · gap` (§2.2 coverage row "Clean rooms") | Divergence (honest): clean rooms return as a governed surface, not a data-platform feature; backend `spec-only · gap` (§10), no raw-row output for any principal |
| VOY-21-004 | Marketplace capsules + `Install` | §2.1 "Marketplace / Partner Connect" (`spec-only`; RFP: "install = grant request") | Install never grants: it opens the 07 grant-request flow with human approval (REJECT-SELF enforced) |
| VOY-21-005 | Usage auditing | §2.1 System tables (audit) — `partial` | Per-consumer reads are first-class audited events, reachable from the share row |
| VOY-21-006 | Human-only revoke/publish/credentials | §0 dual-drive law (secrets/irreversible = human-only) | The screen *labels* the human-only transitions instead of hiding the asymmetry |
| VOY-21-007 | Agent drafts (masking + expiry mandatory) | §0 dual-drive + `17` invite-draft pattern | Same artifact schema in both lanes; a draft without masking/expiry is rejected at draft time |
| VOY-21-901 | Open protocol interop panel | §2.1a "OpenSharing interop (Linux Foundation)" row — `gap`: share "data, models, agents"; "No Databricks account or license is required to consume"; decision "adopt open protocol vs receipt-only export" — `spec-only · gap` end-to-end (§10) | Receipt governance stays: consumption without an account never bypasses masking, expiry or the usage audit |
| VOY-21-903 | Partner Connect mini-panel | §2.1 "Marketplace / Partner Connect" row (`spec-only`; RFP: "marketplace, install = grant request") | One-click setup never auto-grants: provisioning is human-only + receipted and install stays a grant request |

**Where we exceed:** no benchmark peer pairs an open share surface with forward-only receipts,
REJECT-SELF enforcement, statutory-jurisdiction policy traces (`jurisdiction(EC)` no cross-border)
and an install = grant-request rule on one screen — while publish, revoke and consumer credential
issuance remain **human-only**, labeled on the surface and enforced fail-closed server-side
(AC-21-006/011) instead of hiding the asymmetry behind an admin toggle.

## 12. Flows — J4 dual-drive (agent lane AND human lane at parity)

**Agent lane:**

```mermaid
sequenceDiagram
  actor H as Human (Admin)
  participant S as Screen 21
  participant A as Agent (LLM — configurable, System Settings)
  participant G as MCP gateway
  participant L as Receipts ledger (15)
  H->>A: "Comparte el dataset de ventas agregado con Andes"
  A->>G: voyant.share.draft [unverified] · pinned at implementation (objects, masking, row filter, expiry)
  G-->>A: audit_id + draft share andes-sales-agg
  A->>S: draft rendered + needs-you item (pending-approval)
  Note over A,H: REJECT-SELF — the agent can never hit Publish on its own draft
  H->>S: row Approve (policy trace PASS gate)
  S->>L: share-published receipt (before/after, verdicts)
  Note over S: every consumer read → usage audit (audited)
```

**Human lane (parity):**

```mermaid
sequenceDiagram
  actor H as Human (Operator)
  participant S as Screen 21
  participant P as Policy engine (AEGIS)
  participant L as Receipts ledger (15)
  H->>S: tool-sheet New share → same form schema
  H->>S: fill consumer, objects, masking, row filter, expires
  S->>P: evaluate pii.finance / jurisdiction(EC)
  P-->>S: PASS / FAIL verdicts (rendered in inspector)
  H->>S: Publish capsule / Approve row (human-only transition)
  S->>L: share-published receipt (actor=human, same shape)
  Note over S,L: undo = revoke share (new inverse receipt — forward-only ledger)
```

Lane rule: both lanes produce the **identical artifact schema and receipt shape** (parity
`17 §1.1`); only the actor field differs. Revoke and credential issuance exist solely in the human
lane and are labeled as such (VOY-21-006).

**Complete action flowchart — every §4 module action, entry points → decision points → human-only
gates (label `human-only`) → fail-closed branches (label `fail-closed`) → receipt writes:**

```mermaid
flowchart TD
  E1[Entry - tool-sheet New share]
  E2[Entry - tool-sheet Clean room]
  E3[Entry - tool-sheet Publish capsule]
  E4[Entry - tool-sheet Revoke on a LIVE share]
  E5[Entry - tool-sheet Usage report]
  E6[Entry - row Approve on a DRAFT share]
  E7[Entry - row Install on a capsule]
  E9[Entry - agent lane - Assistant composer send]
  E10[Entry - INBOX Approve or Reject]
  ES[Entry - read-only and shell affordances - row Usage - row Audit - KPI drill - pane toggles - window controls - no receipt]
  D1{Actor is the agent principal}
  D2{Agent draft has masking and a future expiry}
  F1[fail-closed - draft rejected at draft time with a stated reason - nothing persisted]
  A1[Agent drafts share or clean-room job or usage narrative - pending-approval]
  M1[Meeting point - INBOX needs-you and approvals 14 - human decision required]
  H1[Share form - identical schema both lanes - consumer objects masking row filter expiry]
  R1[Write share-created receipt to ledger 15]
  P1[Policy trace evaluated - pii.finance masked - jurisdiction EC blocks export]
  D3{All policy verdicts PASS}
  F2[fail-closed - publish BLOCKED on any FAIL verdict - shown in inspector]
  D4{Blast radius shows a draft incident on the shared objects}
  F3[fail-closed - share BLOCK - NO publicar hasta resolver - deep-link screen 22]
  D5{Human approver is not the requesting principal}
  F4[fail-closed - REJECT-SELF - affordance hidden - service DENY - denial receipt]
  G1[human-only - Publish DRAFT to LIVE]
  R2[Write share-published receipt - before after verdicts]
  G3[human-only - issue consumer token or credential - secret never rendered]
  R4[Write credential receipt - secret never rendered]
  D6{Share is LIVE and actor is human Admin}
  G2[human-only - Revoke with typed confirmation]
  R3[Write share-revoked receipt - consumer reads denied]
  D7{Policy store reachable}
  F5[fail-closed - Clean room disabled while the policy store is degraded]
  C1[Clean-room dialog - participants job k-anon 50 - aggregate-only fixed]
  D8{Raw participant rows requested}
  F6[fail-closed - raw rows denied to every principal - aggregate-only output]
  D9{Job exposes a new output}
  G4[human-only - approve clean-room job]
  R5[Write cleanroom-created receipt]
  D10{UPTP schema check passes for the draft capsule}
  F7[fail-closed - Publish capsule disabled - schema check fails]
  G5[human-only - Publish capsule]
  R6[Write capsule-published receipt]
  D11{UPTP schema check passes for the catalog capsule}
  F8[fail-closed - Install disabled - schema check fails]
  I1[Install = grant request - approval item created - never auto-grants]
  R7[Write capsule-install-requested receipt]
  D12{Human approver is not the requester}
  R8[Write grant-approved or grant-rejected receipt]
  D13{At least one LIVE share}
  F9[fail-closed - Usage report disabled with tooltip]
  U1[Usage audit - every consumer read recorded with actor object timestamp]
  R9[Write usage-report-exported receipt - immutable]
  UNDO[Undo is a new inverse receipt - forward-only ledger - never a silent revert]
  E1 --> D1
  E9 --> D1
  D1 --> D2
  D1 --> H1
  D2 --> F1
  D2 --> A1
  A1 --> M1
  M1 --> P1
  H1 --> R1
  R1 --> P1
  E6 --> P1
  P1 --> D3
  D3 --> F2
  D3 --> D4
  D4 --> F3
  D4 --> D5
  D5 --> F4
  D5 --> G1
  G1 --> R2
  R2 --> G3
  G3 --> R4
  E4 --> D6
  D6 --> F4
  D6 --> G2
  G2 --> R3
  E2 --> D7
  D7 --> F5
  D7 --> C1
  C1 --> D8
  D8 --> F6
  D8 --> D9
  D9 --> G4
  D9 --> R5
  G4 --> R5
  E3 --> D10
  D10 --> F7
  D10 --> G5
  G5 --> R6
  E7 --> D11
  D11 --> F8
  D11 --> I1
  I1 --> R7
  R7 --> D12
  E10 --> D12
  D12 --> F4
  D12 --> R8
  E5 --> D13
  D13 --> F9
  D13 --> U1
  U1 --> R9
  R2 -.-> UNDO
  R3 -.-> UNDO
  R8 -.-> UNDO
  E11[Entry - tool-sheet Exportar share]
  E12[Entry - tool-sheet Conectar partner]
  D14{Open-protocol decision recorded}
  F10[fail-closed - export disabled until the decision is recorded]
  XI[Open-protocol export - connect string issued - consumable without Voyant account]
  R10[Write interop-export receipt - usage audit on]
  D15{Provisioning gate is human-only}
  F11[fail-closed - REJECT-SELF - agent cannot provision tokens or connections]
  PC[Partner Connect auto-provision - tokens and connections created]
  R11[Write partner-provisioned receipt - one per resource]
  E11 --> D14
  D14 --> F10
  D14 --> XI
  XI --> R10
  E12 --> D15
  D15 --> F11
  D15 --> PC
  PC --> R11
  R10 -.-> UNDO
  R11 -.-> UNDO
```

Every `human-only` node above is unreachable by the agent principal (AC-21-006/011) and every
`fail-closed` node denies with a receipt, never a silent skip; every `R*` node writes into the one
forward-only ledger of screen 15 (VOY-21-009).

## 13. Accessibility (WCAG 2.2 AA · EN 301 549)

- Focus ring 2px brand-500 + 2px offset, always visible (2.4.7); §7 order is the DOM order.
- Color never the only signal (1.4.1): status = icon + label + text (`DRAFT` / `LIVE` / `REVOKED`,
  `PASS` / `FAIL`); severity pills carry text.
- Contrast: body text (body family) on surface (card) AA; brand text uses the AA text step of the
  brand ramp (never the core fill for small text).
- Live regions: KPI refresh and inbox arrivals `aria-live="polite"`; denial and revoke-confirmation
  dialogs `role="alert"`.
- Dialogs: `role="dialog"` `aria-modal="true"` + focus trap + `Esc`; tables `role="table"` with
  `aria-label`; the mono policy-trace lines expose full text to screen readers (no truncation without
  accessible full value).
- Motion: `prefers-reduced-motion: reduce` honored (2.3.3 / 2.2.2); targets ≥ 24×24 CSS px
  (2.5.8). Long partner/object names wrap at comfortable spacing; truncation always offers the full
  value on focus (title + `aria-label`).
- Language: ES-EC / EN strings mirror the mock; dates localized; German-length labels wrap, never clip.

## 14. Telemetry + acceptance criteria

Telemetry (to `/alerting` + audit): `share.draft_created`, `share.published`, `share.revoked`,
`share.install_requested`, `cleanroom.created`, `capsule.published`, `usage.report_exported`,
`share.policy_trace_viewed`, `inbox.decision`. Every event carries tenant, actor (user/agent) and
lane; agent events carry `audit_id` (VOY-UIUX-D-01 receipts law).

| AC | Statement |
|---|---|
| AC-21-001 | Share cards render consumer, objects, masking (`customer_id` → hash, `email` → drop), row filter (`region = Sierra`), expiry and status `DRAFT`/`LIVE`/`REVOKED` — exactly as recorded, no inferred fields shown as fact. |
| AC-21-002 | The inspector policy trace shows `pii.finance → masked` and `jurisdiction(EC) ∧ export → no cross-border` with per-rule `PASS`/`FAIL` and the verifying component; a `FAIL` verdict blocks publish. |
| AC-21-003 | Clean-room outputs render aggregate-only results with `k-anonymity ≥ 50` stated; no principal (including Admin and agents) can view raw participant rows on this screen. |
| AC-21-004 | `Install` opens the 07 grant-request flow and creates an approval item; the capsule receives **no** permission until a human approves (REJECT-SELF enforced). |
| AC-21-005 | Every consumer read appears in `Usage`/`Audit` with actor, object and timestamp; a missing audit feed renders `unknown`, never an empty "no reads". |
| AC-21-006 | `Revoke`, `Publish capsule` and consumer credential issuance are human-only: hidden/disabled for agents with a service-side DENY + denial receipt. |
| AC-21-007 | An agent draft without masking rules or without a future expiry is rejected at draft time with a stated reason; nothing is persisted. |
| AC-21-008 | Every share/clean-room/marketplace binding renders `spec-only · gap`; no UI affordance implies a live share API (subtitle keeps "instalar = solicitud"). |
| AC-21-009 | `DRAFT → LIVE`, `LIVE → REVOKED` and draft deletion each write a receipt (actor, lane, before/after, policy verdicts) to the ledger; undo is a new inverse receipt (forward-only). |
| AC-21-010 | KPIs render `unknown` (never `0`, never `OK`) when their feed is missing or fails; `breaches 90d` follows the same rule. |
| AC-21-011 | REJECT-SELF is enforced twice on share publish/revoke/install approvals: the affordance is hidden for the requesting principal and the service refuses fail-closed with a denial receipt (parity `17 AC-17-002/003`). |
| AC-21-012 | All nine states (§6) render per spec; `unknown`, `stale`, `empty` and `complete` are visually and textually distinct; no share transition renders optimistically. |
| AC-21-901 | The interop panel renders decision, connect string and usage audit exactly as recorded; an export without a recorded decision is disabled fail-closed; every export writes an `interop-export` receipt and the recipient's reads land in the usage audit. |
| AC-21-902 | The open-protocol decision gate is human-only (agent affordance hidden + service DENY + denial receipt) and the interop engine renders `spec-only · gap` everywhere — no affordance implies live open-protocol delivery. |
| AC-21-903 | Partner Connect provisioning is human-only: the agent prepares the integration but cannot provision tokens/connections (REJECT-SELF enforced twice); each provisioned resource writes a receipt and undo is a new inverse receipt. |

**Re-homed from `06f` (P-03) — IDs unchanged, statements verbatim (Web-Data catalog):**

| AC | Statement |
|---|---|
| AC-06F-001 | Every marketplace surface renders its honest status (`spec-only · gap` where the marketplace glue is missing); the empty state is editorial + `Publish` CTA — never placeholder apps (N-02). |
| AC-06F-002 | Clicking `Install` creates a grant request rendered `grant pending`; the app cannot act until a human approves the requested `execute:tool:<name>` grants; an agent principal cannot approve its own request (AC-AG-003). |
| AC-06F-003 | An agent-drafted package lands as `pending publish`; only a human `Publish` creates a version, and the draft's provenance lane + receipt are visible on the version. |
| AC-06F-004 | The MCP panel renders exactly `GET /mcp-gateway/tools/list` (unpermitted tools invisible, never greyed), binds the principal to the tenant (mismatch 403), and renders the agent model as governed configuration data from System Settings (no branding anywhere in the panel — VOY-UIUX-D-02). |
| AC-06F-005 | The REST panel's `curl` works against `/v1/scrape/start\|status\|result` with Bearer auth + `X-Tenant-ID`; docs/UI show token **names** only, and a JWT↔tenant mismatch demonstrates the 403 card. |
| AC-06F-006 | The export form offers JSON · CSV · Excel · XML · JSONL · Parquet (model-declared enum) and labels scheduled/auto delivery `spec-only · gap`; a failed export shows `failed` + inline error + `Retry` writing a new receipt — never a false "delivered" claim. |
| AC-06F-007 | Every app and export row links its lineage edges + receipts ("like any ingestion"); a missing edge renders an explicit "not recorded" chip, never silence. |
| AC-06F-008 | Policy-store outage renders the fail-closed banner and denies installs, grants and MCP calls; no optimistic grant/tool rows (`09 AC-AG-005`). |
| AC-06F-009 | JWT↔`X-Tenant-ID` mismatch renders the hard denial state (403 card with reason) — no empty grid (parity `06 AC-06-005`). |
| AC-06F-010 | Uninstall/revoke shows typed confirmation + cascade preview (grants, activities) and states "receipts are retained"; revoked grants cut agent access with a receipt (`07 AC-07-009`). |
