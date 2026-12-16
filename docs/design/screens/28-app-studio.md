# VOY-UIUX-F-28 — App Studio (managed app runtime · Git→build→deploy · auth binding · governed data bindings · agent slots)

**Compliance:** ISO/IEC/IEEE 29148:2018 · ISO 9241-11 · ISO 9241-210 · ISO/IEC 25010:2023 · WCAG 2.2 AA
**Status:** **Screen specification of record (this document)** for `28-app-studio`. Honesty markers
used throughout: `live` / `partial` / `spec-only · gap` / `[inferred]` / `[unverified]`. **There is
no backend API for this module today** (§9): app runtime, deploys, auth binding, data bindings and
agent slots are `spec-only · gap` — the benchmark register records this class as **MISSING**
("managed serverless runtime with built-in auth and governance", §11). Nothing invented is claimed
verified.
**ID scheme:** requirements `VOY-28-<nnn>`; acceptance `AC-28-<nnn>`.
**Visual contract:** `docs/design/mockups/28-app-studio.html` (source of truth for the UI — every
button, pill and Spanish copy string in this spec is quoted from it).
**Parent docs:** `screens/07-agents-mcp-capsules.md` (agent contract patterns, verified MCP spine) ·
`screens/09-governance-lineage.md` (AEGIS) · `screens/15-receipts-ledger.md` ·
`screens/21-data-sharing-marketplace.md` (Web-Data catalog tab, ex-06f — Data Apps adjacency) ·
`09-AGENTIC-ADMIN.md` (§8 states, AC-AG-003 REJECT-SELF) · `02-UIUX-SPEC.md`
(VOY-UIUX-D-01/02) · `08-PALANTIR-BENCHMARK.md` (§8 must-clone #10, #11) ·
`research/leading-systems-benchmark.md` (§2.1a Databricks Apps row, §2.1 Notebooks row, §2.2 Octoparse row).
**Tokens:** `docs/design/tokens/voyant-tokens.json` referenced **by name only** — raw hex is a gate
violation. The LLM behind YACHAQ.AI is **LLM (configurable, System Settings)** — VOY-UIUX-D-02. UI
frameworks are named generically: **Python UI frameworks (configurable)**.

---

## 1. Purpose + user stories

App Studio is where governed data apps are built and shipped: an **apps list** (owner, runtime,
status, URL, cost), **app detail** with a **Git → build → deploy** pipeline (versions, deploys,
rollback), **runtime logs**, an **auth binding** (OIDC/SSO with auto-managed service principals),
**governed data bindings** (which datasets/ontology elements the app may read/write, each with an
AEGIS policy), **agent embedding slots** (an app can host a YACHAQ.AI agent) and a **template
gallery** over Python UI frameworks. Deploying to production, granting bindings, changing auth and
deleting an app are **human-only**; the agent drafts code/config and proposes deploys as approvals.

**Ownership (adjudication `research/2026-12-16-overlap-adjudication.md` O-34 · O-32).** This screen
owns the **app service-principal / OIDC binding / rotation** surface — the credential-lifecycle type
split is: connector-secret bind = `02` (a human types the secret), app service-principals/OIDC/
rotation = **here**, policy credentials = `09 §6`. Every other screen has **NO credential surface**.
Installing a published app is a **grant request** rendered by 21's install dialog over 07's flow
(O-32) — never a second install button or a second approval queue.

- **US-28-A** *App owner:* "As an owner, I see every app's owner, runtime, URL and cost, and I ship
  v12 to staging via Git commit → build → deploy — production is my signature, not the agent's."
- **US-28-B** *Data steward:* "As a steward, I grant `prices_ec` read+write under AEGIS cell-level
  policy to one app, and I see the binding pending until I approve it."
- **US-28-C** *Agent (operator role):* "As an agent with granted `voyant.apps.*` tools, I draft app
  code/config, check deploy status and propose deploys with a binding diff — I never deploy my own
  app and never grant my own bindings."
- **US-28-D** *Auditor:* "As an auditor, I follow each deploy from commit to receipt and each
  binding to its policy class, and I read honestly that the managed runtime and runtime logs are
  `spec-only · gap`."

### 1.1 DUAL-DRIVE (VOY-UIUX-D-01) — agent lane / human lane / meeting points

| Lane | Surface on this screen | Powers | Limits |
|---|---|---|---|
| Agent-driven | YACHAQ.AI chat + tool-call cards (`voyant.apps.deploy_status`, `voyant.apps.config.draft` et al., §9) over the same canvas/inspector | drafts app code/config and templates, checks build/deploy status, reads runtime logs (granted), proposes deploys with binding diff, proposes binding grants | never deploys its own app (AC-AG-003 REJECT-SELF — hidden affordance + fail-closed service); never grants its own data bindings; never changes auth; never deletes apps; never sees secrets/service-principal credentials; unpermitted tools invisible |
| Human-driven | Apps rows (`Logs` · `Deploy` · `Rollback`), inspector (`Deploy production`), tool-sheet (New app · Use template · Propose deploy · View logs · Rollback · Grant binding) | creates apps from templates, edits config, grants/revokes data bindings, changes auth, deploys to production, rolls back, deletes apps (typed confirm) | every mutation writes a receipt; policy-store outage blocks binding/auth/deploy fail-closed; a human deploying an agent-drafted build still passes the Approvals gate (14) |

**Where the lanes meet:** (1) **the deploy proposal** — the agent's proposal carries the same commit
(`a3f9c21`), build result and binding diff the human reviews, and lands `pending-approval` in the
shared inbox with the requester's approve affordance absent (REJECT-SELF); (2) **the same binding
artifact** — a binding granted by a human is the exact policy row the agent's app executes under,
AEGIS-enforced in both lanes; (3) **shared receipts** — agent drafts, human deploys and rollbacks
all write into the one ledger (15), and rollback is a **new** receipt (forward-only undo). Secrets
and service-principal credentials never appear in either lane.

### 1.2 Requirement register (shall)

| ID | Requirement (shall) | AC |
|---|---|---|
| VOY-28-001 | The apps list shall render owner, runtime, status, URL and cost per app with icon + text status (LIVE / DRAFT / PAUSED) | AC-28-001 |
| VOY-28-002 | App detail shall render the deploy pipeline Git commit → build → deploy stages with per-stage results, versions and rollback availability | AC-28-002 |
| VOY-28-003 | Runtime logs shall be viewable per app with timestamps and shall disclose the `spec-only · gap` where the log stream is not wired | AC-28-003 |
| VOY-28-004 | The auth binding surface shall render OIDC/SSO binding and auto-managed service principals (rotation, no secrets in UI); auth changes are **human-only** | AC-28-004 |
| VOY-28-005 | Governed data bindings shall list each dataset/element with mode (read / read+write) and its AEGIS policy class; binding grants are **human-only** | AC-28-005 |
| VOY-28-006 | Agent embedding slots shall show which apps host a YACHAQ.AI agent slot and the tools the slot may drive | AC-28-006 |
| VOY-28-007 | The template gallery shall offer app templates over Python UI frameworks (configurable) and instantiate them as new drafts | AC-28-007 |
| VOY-28-008 | Deploy to production, binding grants, auth changes and app delete shall be **human-only**; the agent drafts and proposes deploys only (AC-AG-003 REJECT-SELF) | AC-28-008 |
| VOY-28-009 | Every draft, deploy, rollback and binding change shall write a receipt with `audit_id`; rollback shall be a new receipt (forward-only) | AC-28-009 |
| VOY-28-010 | Policy-store outage shall render the degraded fail-closed banner disabling deploy, binding and auth controls | AC-28-010 |
| VOY-28-011 | JWT↔`X-Tenant-ID` mismatch shall render the hard 403 denial card with request id | AC-28-011 |
| VOY-28-012 | A dropped live channel shall set the `Offline` badge and disable mutating controls while keeping the last deploy stages readable and timestamped | AC-28-012 |
| VOY-28-013 | Releases shall be **environment-separated** (`dev` → `test` → `prod`): promotion is one explicit human decision per stage, typed-confirmed and receipted — Palantir Foundry match (env-separated release mgmt) | AC-28-013 |
| VOY-28-014 | App detail shall render a **deploy-stage log** (per-stage timestamps + outcomes) and a `Ver código desplegado` (inspect-deployed-code) read-only view of the exact artifact/commit deployed — Databricks match | AC-28-014 |
| VOY-28-015 | This screen owns app service-principals/OIDC binding + rotation (O-34): connector-secret binding is `02`'s surface and policy credentials are `09 §6`'s; no other screen renders any credential surface | AC-28-015 |
| VOY-28-016 | Installing an app/template into a workspace shall be a **grant request** — rendered through 21's install dialog over 07's flow (O-32), with unpermitted tools invisible (fail-closed) | AC-28-016 |

## 2. High-fidelity annotated mock (from `28-app-studio.html`, abridged)

```
┌───────────────────────────────────────────────────────────────────────────┐
│ TOPBAR · 3 pane-toggles · Inbox bell · userchip "María Ruiz · Admin"       │
├──────────────┬─────────────────────────────────────────┬──────────────────┤
│ B SHELL NAV  │ C CANVAS                                │ I INSPECTOR      │
│  Workspaces ◄│ KPIs · 7 apps · 14 deploys/7d · 9       │ · app detail     │
│  (active)    │  bindings · 2 agent slots               │  v12 · LIVE      │
│              │ D Apps [Logs][Deploy][Rollback] ×3      │  runtime gap     │
│              │ E Deploy pipeline commit→build→deploy    │ Deploy stages    │
│              │   a3f9c21 · build ok 2m14s · prod gate   │  commit ✓ build ✓│
│              │ F Auth binding OIDC/SSO · sp auto        │  prod [Deploy    │
│              │ G Data bindings [GRANTED][PENDING]       │   production]    │
│              │ H Agent slots + template gallery         │  REJECT-SELF     │
├──────────────┴─────────────────────────────────────────┴──────────────────┤
│ J TOOL-SHEET · Tools · App Studio: [New app] [Use template]                │
│    [Propose deploy] [View logs] [Rollback] [Grant binding]                 │
│ K OVERLAYS · YACHAQ.AI chat (voyant.apps.deploy_status + RECEIPT) · Inbox  │
└───────────────────────────────────────────────────────────────────────────┘
```

## 3. Layout regions (→ tokens, by name only)

| Region | Purpose | Geometry / tokens |
|---|---|---|
| A Topbar | Title + mono subtitle, 3 pane-toggles, Inbox bell, userchip | `layout.content-padding`, `theme.light.surface-elevated`, `zIndex.sticky` |
| B Shell nav | Global nav, `Workspaces` active (canon block from `20`/`22`) | `layout.sidebar-width` / `layout.sidebar-collapsed`, `theme.light.surface-sidebar` |
| C Canvas | KPI strip + five module sections | `layout.content-max`, `theme.light.surface-card`, `radius.lg` |
| D Apps list | app rows + `Logs` / `Deploy` / `Rollback` | `layout.table-row-height` (40px), `typography.family.mono` URLs |
| E Deploy pipeline | commit · build · staging · production gate · rollback rows | `theme.light.surface-card`, stage icons + text |
| F Auth binding | OIDC/SSO + service principals + REJECT-SELF receipt | `theme.light.surface-input`, `typography.family.mono` values |
| G Data bindings | 4-column `dtable`: Dataset · Mode · Policy · Status | `theme.light.info-bg` PENDING rows (icon + text) |
| H Agent slots + gallery | slot rows + template rows | `radius.full` template chips |
| I Inspector | app detail + deploy stages + `Deploy production` gate | `layout.detail-panel-width` (400px) → 48px, `theme.light.surface-input` |
| J Tool-sheet | 6 screen tools (same tools the agent drives via J4) | bottom sheet, `shadow.glass`, `radius.lg` |
| K Overlays | YACHAQ.AI chat + shared Inbox | `zIndex.modal`, `role="dialog"` pattern |

## 4. Buttons & controls (button-label parity with the mockup)

(`Ver código desplegado` and `Promover` are additions from the 2026-12-16 adjudication/competitive
rows — **the visual-contract mockup predates them and needs a matching mockup pass**; until then
they carry `spec-only · gap` like the rest of the module.)

| Control | Class | Behavior |
|---|---|---|
| `Logs` (app row ×3) | ghost xs | Open runtime logs for `app-ventas-andes` / `app-precios-ec` / `app-extract-hub` (§5) — `spec-only · gap` where the stream is not wired |
| `Deploy` (app row ×2) | primary xs | Propose a deploy of the row's app → staging deploys for the owner, production deploy requests the **human-only** gate (inspector `Deploy production`) |
| `Rollback` (app row, `app-extract-hub`) | ghost xs | Roll back to the prior version (`v12 → v11`) — **human-only**; rollback is a **new** receipt, never a silent revert |
| `Deploy production` (inspector) | primary xs | Approve the production deploy of `a3f9c21` v12 — **human-only**; hidden + refused fail-closed for the proposing agent (AC-AG-003) |
| `New app` (tool-sheet) | sm | Create an empty app draft (name, owner, runtime) → draft receipt |
| `Use template` (tool-sheet) | sm | Instantiate `tpl-ventas` / `tpl-datagrid` / `tpl-agent-chat` over Python UI frameworks (configurable) |
| `Propose deploy` (tool-sheet) | sm | Draft a deploy proposal with commit + binding diff → `pending-approval` (agent lane uses the same artifact) |
| `View logs` (tool-sheet) | sm | Same as row `Logs` scoped to the inspected app |
| `Rollback` (tool-sheet) | sm | Same gate as row `Rollback` — **human-only** |
| `Promover` (environment, dev → test → prod) | primary xs | Promote the release one environment at a time — **human-only**, typed confirm, one receipt per promotion (Palantir env-separated release-mgmt match) |
| `Ver código desplegado` (inspector) | ghost xs | Open the read-only inspect-deployed-code view: exact artifact + commit deployed (Databricks match) — `spec-only · gap` until the runtime ships; never editable from here |
| `Grant binding` (tool-sheet) | sm | Grant a governed data binding (dataset + mode + AEGIS policy) — **human-only**; agent-issued grants refused with denial receipt |
| `Menú` / `Inspector` / `YACHAQ.AI` (topbar) | pane toggles | Collapse/expand shell nav, detail panel, chat (shell law `00`) |
| `Inbox` bell (aria-label `Inbox`) | icon button | Opens the shared inbox overlay (parity `14`) |
| Chat/inbox shared controls | overlay window | `js-min` · `js-max` · `js-close`; inbox rows `Approve` / `Reject` / `Open`; composer + `arrow_upward` send; `YACHAQ.AI` fab (aria-label `YACHAQ.AI`) |
| Sidebar/detail `pane-collapse` | icon buttons | `js-side` / `js-detail` collapse (shell canon) |

## 5. Forms & fields

**App row schema:** name (`app-ventas-andes`) · framework class (`Python UI`) · owner (`María Ruiz`)
· runtime (`managed serverless`) · URL (`ventas.andes.acme.ec`) · cost (`12.40 USD/mes`) · status
(`LIVE` / `DRAFT` / `PAUSED`).

**Deploy pipeline fields (app-ventas-andes · a3f9c21):** `commit` `a3f9c21 · fix binding policy ·
main` · `build` `ok · 2m14s · Python UI frameworks (configurable)` · `deploy staging` `ok · v12 ·
smoke 6/6` · `deploy production` `human-only · propuesta pendiente` · `rollback` `v12 → v11 · undo =
nuevo recibo`.

**Release environments (Palantir env-separated release-mgmt match):** every app carries separated
environments `dev` → `test` → `prod`; promotion is one explicit human decision per stage (typed
confirm + receipt) and an artifact promoted to `test` is pinned to its exact commit — `prod` never
takes an unpinned build. **Deploy-stage log (Databricks match):** each deploy exposes a per-stage log
(`commit` · `build` · `deploy` · `smoke`) with timestamps and outcomes, honest about missing streams
(`logs pendientes`, never "healthy"). **Ver código desplegado (inspect-deployed-code, Databricks
match):** a read-only view of the exact artifact/commit deployed per environment, linked to its
deploy receipt.

**Auth binding fields:** `OIDC / SSO` `acme-ec · dominio verificado` · `service principals`
`auto-gestión · rotación 90 d · sin secretos en UI` · `session` `user-level permissions ·
on-behalf-of` · `auth changes` `human-only · fail-closed si el policy store cae`. Service-principal
credentials are never rendered — auto-managed means the UI shows metadata only.

**Governed data bindings table:** `orders-mart` read `AEGIS row-level` GRANTED · `prices_ec`
read+write `AEGIS cell-level` PENDING · `customers` read `AEGIS mask email` GRANTED. Binding grant
form: dataset · mode · AEGIS policy class · justification · expiry `[inferred]` (pinned at
implementation).

**Agent slots + templates:** `app-ventas-andes` `slot YACHAQ.AI habilitado · 9 tools · voyant.inbox` ·
`app-extract-hub` `slot sin habilitar` · `templates` `tpl-ventas · tpl-datagrid · tpl-agent-chat ·
Python UI frameworks`. **Inspector runtime note (quoted):** `managed serverless · auth integrada
[spec-only · gap]` and `runtime logs 14:32:08 · 3 errores 401 · spec-only · gap`.
**Receipt note (quoted):** "propuesta de deploy v12 registrada · producción lo firma un humano · undo
= rollback v11 como nuevo recibo".

## 6. State matrix

| State | Rendering rule |
|---|---|
| **empty** | Editorial voice (`typography.family.editorial`, italic): "Sin apps aún · crea una desde la galería de templates"; never fabricate app rows or URLs |
| **loading** | Skeleton rows (`theme.light.surface-card-hover`, `motion.duration.slow` shimmer) + `aria-live="polite"`; stage markers render after data, never animated to fake success |
| **denied (403/401)** | Hard denial card: reason (`execute:tool:…` / tenant binding), request id, "no data shown"; deploy/binding affordances hidden for unauthorized roles |
| **error / degraded (policy-store down)** | Fail-closed banner `theme.light.warning-bg`: "Governance unavailable — deploys, bindings and auth changes are denied". All mutating buttons disabled; no optimistic stage checkmarks (AC-28-010) |
| **partial-data** | Runtime logs render `spec-only · gap` where the stream is not wired; a build without logs carries `logs pendientes` + timestamp, never "healthy" |
| **pending-approval** | Deploy proposals and binding grants carry `pending-approval` chip + Approvals (14) link; timeout → `expired` receipt — never auto-deployed |
| **conflict** | Two deploys of one app → conflict banner with both commits; a rollback during a pending deploy cancels it with a receipt. Undo = new receipt |
| **offline** | Live channel drop → `Offline` badge within `motion.duration.slow`, mutating controls disabled, last deploy stages labeled with capture time; retries `motion.duration.deliberate` |
| **long-text / i18n** | ES-EC/EN; URLs and commits mono + truncate with full value on focus; template names wrap; German-length labels wrap, never clip |

**App lifecycle (pills):** `DRAFT` (no URL) → `LIVE` (after human production deploy) → `PAUSED` →
`DELETED` (typed confirm, cascade preview). A failed build returns to `DRAFT`/previous version with
a receipt; nothing auto-deploys to production.

## 7. Permission & tenant matrix

| Action | Tenant admin | App owner | Auditor | Agent (API principal) |
|---|---|---|---|---|
| Read apps / stages / logs / bindings | ✔ | ✔ own apps | ✔ read-only | ✔ granted `voyant.apps.*` only |
| `New app` / `Use template` | ✔ | ✔ own tenant scope | ✖ | ✔ draft only |
| `Propose deploy` (staging) | ✔ | ✔ own app | ✖ | ✔ propose only (`pending-approval`) |
| `Deploy production` / row `Deploy` to prod | ✔ **human-only** | ✔ **if not the proposer** (REJECT-SELF) | ✖ | ✖ **never** (AC-AG-003; affordance hidden) |
| `Rollback` | ✔ **human-only** | ✔ own app | ✖ | ✖ never |
| `Grant binding` / revoke binding | ✔ **human-only** | ✔ request only | ✖ | ✖ never self-grant |
| Auth changes (OIDC/SSO, service principals) | ✔ **human-only** | ✖ | ✖ | ✖ never |
| App delete | ✔ **human-only** (typed confirm) | ✖ | ✖ | ✖ never |
| See secrets / SP credentials | ✖ (metadata only) | ✖ | ✖ | ✖ never |

Tenant rule: every route is tenant-scoped (`X-Tenant-ID` bound to JWT; mismatch 403). Cross-tenant
app ids → 404/403, never a leak.

## 8. AGENT CONTRACT (this screen)

- **Tools invocable here (via `POST /mcp-gateway/tools/call`):** `voyant.apps.deploy_status`,
  `voyant.apps.deploy.propose`, `voyant.apps.config.draft`, `voyant.apps.logs.read`
  `[unverified]` registry spellings — pinned at implementation from `GET /mcp-gateway/tools/list`
  (80-tool verified catalog, `07 §9`). Unpermitted tools are **invisible** (fail-closed).
- **Powers:** draft app code/config and templates; check build/deploy status; read granted runtime
  logs; propose deploys with commit + binding diff; propose binding grants and agent-slot changes.
- **Limits (normative):** the agent never deploys its own app (REJECT-SELF), never grants its own
  bindings, never changes auth, never deletes apps, never sees secrets or service-principal
  credentials, and never renders a staging deploy as a production one. DENY is terminal per call.
- **REJECT-SELF (AC-AG-003):** `Deploy production` is **human-only** — hidden for the proposing
  agent and refused fail-closed server-side with a denial receipt. The same applies to binding
  grants and auth changes on its own app.
- **Execution honesty:** every stage result shown (build `ok · 2m14s`, smoke `6/6`) comes from a
  real pipeline run; the managed runtime and runtime-log stream are `spec-only · gap` and labeled so
  (§10) — the UI never claims a runtime it does not have.
- **Receipts:** every gateway invocation returns `audit_id`; each draft, proposal, deploy, rollback
  and binding change writes a receipt + lineage edge; denied calls emit no lineage. Undo = a **new**
  receipt (rollback is a new deploy record, forward-only).

## 9. API bindings (honest — no module API exists today)

| Mount | Routes | Status | Used by |
|---|---|---|---|
| `/mcp-gateway` | GET `/tools/list` · POST `/tools/call` | `live` (`07 §10`) | All agent-lane drafts/proposals/status reads |
| `/approvals` | GET `""`; PUT `/{id}/approve|reject` | `live` (`07 §10`) | Deploy-proposal + binding-grant gate (REJECT-SELF enforced here) |
| `/governance` | `abac-policies` · `rls/*` · `cell-security/*` · `masks` | `live` (`07 §10`) | AEGIS policy classes behind every data binding |
| App module (apps list, deploys, versions, runtime, logs) | — | **`spec-only · gap` — no backend API for this module** | Regions D/E + inspector |
| Auth binding module (OIDC/SSO, service principals) | — | **`spec-only · gap`** | Region F |
| Data-binding grants persistence | — | **`spec-only · gap`** over live AEGIS enforcement | Region G |
| Agent embedding slot runtime | — | **`spec-only · gap`** | Region H |

**Gap register (honest):** the whole app-runtime class is **MISSING** in the register ("Databricks
Apps | 'managed serverless runtime with built-in auth and governance' (Python UIs) | **MISSING** |
06f / 11 | RFP: app runtime for Data Apps"). Git CI/CD staging is modeled on the §2.1
"Notebooks + repos + jobs-as-code" class — our editor status is `partial — Monaco SQL/editor; no
notebook runtime`. App names, URLs, commits and costs in the mockup are illustrative `[inferred]`.

## 10. Honesty register

| Claim | Marker | Truth |
|---|---|---|
| Managed serverless runtime + auth integrada | `spec-only · gap` | No app runtime exists; the inspector renders `[spec-only · gap]` literally |
| Runtime logs stream (`14:32:08 · 3 errores 401`) | `spec-only · gap` | No log pipeline wired; `View logs` renders the gap honestly |
| Git → build → deploy stages (`a3f9c21`, `ok · 2m14s`) | `[inferred]` | Stage model is spec'd; mock values illustrative; no CI runner exists |
| OIDC/SSO + service principal auto-gestión | `spec-only · gap` | Auth integration absent; secrets never render in any state |
| Data bindings rows (GRANTED/PENDING) | `spec-only · gap` over live AEGIS | Policy classes map to live `/governance` classes; grant persistence is new |
| Agent slot "9 tools · voyant.inbox" | `spec-only · gap` | Embedding runtime absent; tool grants themselves are live (`07`) |
| Cost `12.40 USD/mes` per app | `spec-only · gap` | No cost telemetry for apps |
| Template names `tpl-ventas · tpl-datagrid · tpl-agent-chat` | `[inferred]` | Placeholder gallery; "Python UI frameworks (configurable)" keeps the stack generic |

## 11. Benchmark traceability + why-we-differ

| Requirement ID | Screen surface | Benchmark anchor | Why we differ |
|---|---|---|---|
| VOY-28-001/004 | Apps list + auth binding | `research/leading-systems-benchmark.md` §2.1a Databricks Apps: "managed serverless runtime with built-in auth and governance" (Python UIs) — **MISSING** (action "RFP: app runtime for Data Apps") | Auth binding is a governed surface: OIDC/SSO + auto-managed principals with **human-only** changes and zero secrets in any state |
| VOY-28-002/003 | Deploy pipeline + rollback | `08-PALANTIR-BENCHMARK.md` §8 must-clone **#11** publishing/versioning + changelog diffs for live apps — CLONE | Every stage writes a receipt; rollback is a **new** receipt (forward-only) instead of a silent revert |
| VOY-28-005 | Governed data bindings | §8 must-clone **#10** Inline Action Form/Table (governed write-back with validation) — CLONE+AGENTIC | Bindings carry AEGIS policy classes as data; grants are human-only and the agent never grants its own |
| VOY-28-002 | Git CI/CD authoring lane | §2.1 "Notebooks + repos + jobs-as-code | engineering workflow" — `partial — Monaco SQL/editor; no notebook runtime` | We commit to Git → build → deploy receipts and state the notebook gap honestly |
| VOY-28-007 | Template gallery | §2.2 "Data apps / marketplace add-to-agent | Octoparse Data Hub | 06f + 07 | partial | install = grant request" | Instantiating a template creates a **draft + receipts**, never an unreviewed live app |
| VOY-28-013 | Env-separated release mgmt (dev → test → prod) | `research/2026-12-16-exceeds-register.md` §4.2 match row "Env-separated release mgmt: dev→test→prod promotion" (Palantir Foundry) | We match the promotion shape AND gate it: each promotion is a human decision with typed confirm + receipt, and the agent can never promote (REJECT-SELF) |
| VOY-28-014 | Deploy-stage log + `Ver código desplegado` | `research/2026-12-16-exceeds-register.md` §4.2 match rows (Databricks: deploy activity/inspect-deployed-code class) | We match the deploy forensics AND bind it to the receipts ledger — every stage and inspected artifact links its deploy receipt |
| VOY-28-015 | App service-principals/OIDC/rotation owner | Adjudication O-34 credential-lifecycle type split | One rotation owner, one place any secret metadata is ever shown; no other screen has a credential surface |
| VOY-28-016 | Install = grant request | Adjudication O-32 (21 dialog over 07's flow) + CR4 "install as grant request" (EXCEED vs raw grants) | Installing a data app writes grants through the one 21 dialog and the one 07 approval flow — unpermitted tools invisible |

**Where Voyant exceeds:** agent-authored apps that can never self-approve their production deploy
(REJECT-SELF enforced twice) · data bindings with AEGIS policy classes and human-only grants ·
forward-only receipts incl. rollback-as-new-receipt · zero-secret auth surfaces. Databricks Apps
ships the runtime; Voyant ships the governance of who may put the app in production and proves every
step in the ledger.

## 12. Flows — `VOY-DESIGN-10` J4 + Mermaid

**(a) COMPLETE ACTION FLOWCHART** — every module action, fail-closed + human-only gates labeled:

```mermaid
flowchart TD
  T1[New app tool chip] --> DR[App draft created + draft receipt]
  T2[Use template tool chip] --> DR
  T3[Logs button - app row] --> LG[Runtime logs panel - spec-only gap rendered]
  T4[View logs tool chip] --> LG
  T5[Propose deploy tool chip] --> DP[Deploy proposal - commit + binding diff]
  T6[Deploy button - app row] --> DP
  DP --> G1{Production actor is the proposing agent}
  G1 -->|yes| RS[REJECT-SELF - affordance hidden + service refuses fail-closed]
  G1 -->|no - human| PG[Deploy production - HUMAN ONLY gate]
  T7[Deploy production button - inspector] --> G1
  PG -->|reject| RJ[Proposal refused - receipt kept]
  PG -->|approve| ST[Stages - commit - build - deploy - smoke]
  ST -->|build fail| BF[Back to previous version + failure receipt]
  ST -->|pass| LV[App LIVE v12 + deploy receipt]
  T8[Grant binding tool chip] --> G2{Binding grant actor is the owning agent}
  G2 -->|yes| RS
  G2 -->|no - human| BD[Binding granted under AEGIS policy + receipt]
  T9[Rollback button - app row] --> G3{Human-only gate}
  G3 -->|agent| RS
  G3 -->|human| RB[Rollback v12 to v11 as NEW receipt - forward-only]
  T10[App delete - typed confirm] --> G3
  T11[Auth changes] --> G4{Human-only gate}
  G4 -->|agent| RS
  G4 -->|human| AU[OIDC or service-principal change + receipt]
  PS{Policy store reachable} -.->|no - fail-closed| DN[Deploys bindings and auth denied - degraded banner]
  LV --> LED[Receipts ledger 15 - audit_id + before/after]
  BD --> LED
  RB --> LED
  AU --> LED
  RJ --> LED
  BF --> LED
  DN --> LED
```

- Lane rule (J4): draft/propose are agent-executable within grants; **production deploy, binding
  grant, auth change, rollback and delete are human-only gates**; REJECT-SELF branches fail closed
  with denial receipts; every terminal node is a named receipt write into ledger 15.

**(b) AGENT-LANE** (YACHAQ.AI checks readiness and proposes a deploy):

```mermaid
sequenceDiagram
  participant H as Human - app owner
  participant A as YACHAQ.AI agent
  participant G as MCP gateway
  participant S as App Studio service
  participant R as Receipts ledger 15
  H->>A: ¿Listo app-ventas-andes para producción
  A->>G: voyant.apps.deploy_status
  G-->>A: v12 build ok 2m14s - smoke 6 6 - prices_ec PENDING + audit_id
  A->>S: propose deploy a3f9c21 + binding diff
  S-->>A: proposal pending-approval - REJECT-SELF applies
  Note over A,H: REJECT-SELF — the agent never deploys its own app nor grants its own bindings AC-AG-003
  H->>S: Deploy production + Grant binding prices_ec - human decides
  S->>R: deploy + binding receipts - rollback recorded as new receipt
```

**(c) HUMAN-LANE** (parity: same artifacts + receipts, actor differs):

```mermaid
sequenceDiagram
  participant H as Human - tenant admin
  participant UI as Screen 28
  participant S as App Studio service + AEGIS
  participant R as Receipts ledger 15
  H->>UI: Use template tpl-ventas - New app draft
  H->>UI: Grant binding - orders-mart read under AEGIS row-level
  UI->>S: binding evaluated + persisted
  H->>UI: Deploy production - HUMAN ONLY
  UI->>S: Git commit a3f9c21 - build 2m14s - deploy v12 - smoke 6 6
  H->>UI: Rollback v12 to v11 when metrics regress
  UI->>R: draft + binding + deploy + rollback receipts - identical shape to agent lane
```

## 13. Accessibility (WCAG 2.2 AA · EN 301 549)

- Focus ring: `border.width.focus-ring` (2px) `theme.light.border-focus` + 2px offset, always
  visible (2.4.7); app rows, bindings table, inspector and tool-sheet reachable in §3 order.
- Color never the only signal (1.4.1): app status and binding status are icon + text (`LIVE` /
  `DRAFT` / `PAUSED` / `GRANTED` / `PENDING`); stage state renders ✓/text, not color alone.
- The bindings table is a real `<table>` with header semantics (`dtable`); deploy stages are an
  ordered list readable in sequence.
- Contrast AA on both themes (`theme.light.brand-text` / `theme.dark.brand-text` for accent text).
- Live regions: stage completion announces via `aria-live="polite"`; refused deploys and degraded
  banners via `role="alert"` when blocking.
- Icon-only controls (inbox bell, chat fab, pane-collapse) carry aria-labels (`Inbox`, `YACHAQ.AI`).
- Motion: `motion.duration.*`; `prefers-reduced-motion: reduce` → `motion.duration.reduced` (2.3.3).
- Targets ≥24×24 CSS px on `Logs` / `Deploy` / `Rollback` and tool chips (2.5.8).
- Errors identified + described in text (3.3.1/3.3.3): failed builds, refused deploys and binding
  denials state cause + next action inline.

## 14. Telemetry + acceptance criteria

Telemetry (to `/alerting` + audit): `appstudio.app.created|deleted`, `appstudio.template.used`,
`appstudio.deploy.proposed|approved|rejected|completed|failed`, `appstudio.rollback.requested|completed`,
`appstudio.binding.granted|revoked|pending`, `appstudio.auth.changed`, `appstudio.logs.viewed` (+
`gap_rendered`), `appstudio.agent_slot.enabled|disabled`, `appstudio.reject_self`,
`policy_store.unavailable`. Every event carries tenant, actor (human/agent), app id, `audit_id`;
zero model-brand strings (VOY-UIUX-D-02).

| AC | Statement |
|---|---|
| AC-28-001 | The apps list renders owner, runtime, status, URL and cost per app with icon + text status (`LIVE` / `DRAFT` / `PAUSED`) for `app-ventas-andes`, `app-precios-ec`, `app-extract-hub`. |
| AC-28-002 | App detail renders Git commit → build → deploy stages (`a3f9c21` · `ok · 2m14s` · `deploy staging ok · v12 · smoke 6/6`) with versions and `rollback v12 → v11` availability. |
| AC-28-003 | `Logs` / `View logs` open the runtime-log surface and render `spec-only · gap` where the stream is not wired — never a fabricated healthy log. |
| AC-28-004 | The auth binding surface renders OIDC/SSO and auto-managed service principals (`rotación 90 d · sin secretos en UI`); no credential material appears in any state and auth changes are human-only. |
| AC-28-005 | The data-bindings table lists each dataset with mode and AEGIS policy class (`orders-mart` read row-level GRANTED · `prices_ec` read+write cell-level PENDING · `customers` read mask email), and `Grant binding` is human-only. |
| AC-28-006 | Agent slots render per app (`slot YACHAQ.AI habilitado · 9 tools · voyant.inbox` / `slot sin habilitar`) with the tools the slot may drive. |
| AC-28-007 | `Use template` instantiates `tpl-ventas` / `tpl-datagrid` / `tpl-agent-chat` over Python UI frameworks (configurable) as a new draft with a draft receipt — never as a live app. |
| AC-28-008 | Deploy to production, binding grants, auth changes and app delete are human-only; the agent lane proposes only, and REJECT-SELF is enforced twice — affordance hidden AND service fail-closed with a denial receipt (AC-AG-003). |
| AC-28-009 | Every draft, deploy, rollback and binding change writes a receipt with `audit_id` + before/after to ledger 15; rollback is recorded as a new receipt (forward-only). |
| AC-28-010 | Policy-store outage renders the degraded fail-closed banner disabling deploy, binding and auth controls with no optimistic stage checkmarks. |
| AC-28-011 | JWT↔`X-Tenant-ID` mismatch renders the hard 403 denial card with reason + request id and shows no app data. |
| AC-28-012 | A dropped live channel sets the `Offline` badge within `motion.duration.slow`, disables mutating controls, and keeps the last deploy stages readable with their capture timestamp. |
| AC-28-013 | Environments are separated `dev` → `test` → `prod`; each promotion is one human typed-confirmed decision with its own receipt, artifacts are commit-pinned, and no affordance lets an agent promote. |
| AC-28-014 | The deploy-stage log renders per-stage timestamps + outcomes (missing streams render `logs pendientes`), and `Ver código desplegado` shows the exact deployed artifact/commit read-only with its deploy receipt link. |
| AC-28-015 | Only this screen renders any credential surface: app service-principal/OIDC metadata + rotation (human-only). A credential affordance found on any other screen is a defect (O-34). |
| AC-28-016 | Install renders the 21 grant-request dialog over 07's flow (one queue, one receipt chain); no second install control and no second approval queue exists anywhere (O-32). |
