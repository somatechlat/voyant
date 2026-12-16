# RFP-S28 — App Studio

**Chapter ID:** VOYANT-RFP-S28-2026-12-16 · **Bound spec (normative annex):**
`docs/design/screens/28-app-studio.md` · **Bound mockup:**
`docs/design/mockups/28-app-studio.html` · **Pillar:** RFP-SCOPE §1 Pillar 8 — Verticals B (App
studio 28: env-separated release, governed bindings, OIDC, human-only deploy, deploy-stage log +
inspect-deployed-code) · **Package/milestone:** PKG-V4 App Studio vertical · M6 (RFP-00 §5 —
"vertical planes with their gates").
**Status:** `draft · pending user approval gate` (RFP-00 §7) · **Compliance:** ISO/IEC/IEEE 29148:2018
· **Laws:** VOY-EXC-LAW-01/02 · VOY-UIUX-D-01 dual-drive · VOY-UIUX-D-02 LLM-agnostic (the UI
frameworks are named generically: **Python UI frameworks (configurable)**) · fail-closed · receipts
or it did not happen · honesty markers permanent. IDs agree with the annex (RFP-00 §0).

---

## §1 Scope binding

**Owns (per adjudication `docs/design/research/2026-12-16-overlap-adjudication.md` O-34 app
credentials + env-separated release).** This screen is the **sole owner of app service-principal /
OIDC binding / rotation** — the credential-lifecycle type split is: connector-secret bind = **02**'s
surface (a human types the secret) · app service-principals/OIDC/rotation = **here** · policy
credentials = **09 §6**. **No other screen renders any credential surface** (VOY-28-015; a credential
affordance found elsewhere is a defect). Service-principal credentials are never rendered in any
state — the surface shows metadata + rotation policy only.

**Env-separated release.** Releases are environment-separated `dev` → `test` → `prod` (register §4.2
match row "Env-separated release mgmt: dev→test→prod promotion", Palantir Foundry): promotion is one
explicit human decision per stage, typed-confirmed and receipted; `prod` never takes an unpinned
build. Installing a published app/template is a **grant request** rendered by 21's install dialog
over 07's flow (O-32) — never a second install button or second approval queue.

**Deep links instead of duplicates.** 21 + 07 = install/grant-request flow (O-32) · 09 = AEGIS
policy classes behind every data binding · 14 = deploy-proposal + binding-grant gate (REJECT-SELF
enforced there) · 15 = receipts ledger · 18 = LLM provider/model/keys config (O-18 — 28 never holds
LLM config) · 02 = connector-secret binding · 12 = integration/sensor API keys (O-22 type split).

## §2 Functional requirements

| RFP ID | Obligation (shall) | VOY-* | AC-* | Mockup element | Competitive evidence |
|---|---|---|---|---|---|
| RFP-S28-001 | The apps list shall render owner, runtime, status, URL and cost per app with icon + text status (LIVE / DRAFT / PAUSED) | VOY-28-001 | AC-28-001 | 28 · region D · Apps rows + `Logs` / `Deploy` / `Rollback` | benchmark §2.1a Databricks Apps row ("managed serverless runtime with built-in auth and governance") **MISSING** → "RFP: app runtime for Data Apps" |
| RFP-S28-002 | App detail shall render the deploy pipeline Git commit → build → deploy with per-stage results, versions and rollback availability | VOY-28-002 | AC-28-002 | 28 · region E · Deploy pipeline (`a3f9c21 · build ok 2m14s`) | 08-PALANTIR-BENCHMARK §8 must-clone #11 publishing/versioning + changelog diffs (CLONE) |
| RFP-S28-003 | Runtime logs shall be viewable per app with timestamps and shall disclose `spec-only · gap` where the log stream is not wired | VOY-28-003 | AC-28-003 | 28 · region D · `Logs` / tool-sheet `View logs` | register §1.1 honest-status row (CR3 · CR5) — never a fabricated healthy log |
| RFP-S28-004 | The auth binding surface shall render OIDC/SSO binding and auto-managed service principals (rotation, no secrets in UI); auth changes are **human-only** | VOY-28-004 | AC-28-004 | 28 · region F · Auth binding (`rotación 90 d · sin secretos en UI`) | benchmark §2.1a Databricks Apps auth row **MISSING** · register §1.1 receipts/LLM-config white-space row (CR2) |
| RFP-S28-005 | Governed data bindings shall list each dataset/element with mode (read / read+write) and its AEGIS policy class; binding grants are **human-only** | VOY-28-005 | AC-28-005 | 28 · region G · Data bindings dtable + `Grant binding` | 08 §8 must-clone #10 Inline Action Form/Table (governed write-back, CLONE+AGENTIC) |
| RFP-S28-006 | Agent embedding slots shall show which apps host a YACHAQ.AI agent slot and the tools the slot may drive | VOY-28-006 | AC-28-006 | 28 · region H · Agent slots rows | register §1.1 dual-drive parity row (CR2–CR5) · VOY-UIUX-D-01 |
| RFP-S28-007 | The template gallery shall offer app templates over Python UI frameworks (configurable) and instantiate them as new drafts | VOY-28-007 | AC-28-007 | 28 · region H · template rows `tpl-ventas · tpl-datagrid · tpl-agent-chat` | benchmark §2.2 Octoparse Data Hub row ("install = grant request") · CR4 |
| RFP-S28-008 | Deploy to production, binding grants, auth changes and app delete shall be **human-only**; the agent drafts and proposes deploys only (AC-AG-003 REJECT-SELF ×2) | VOY-28-008 | AC-28-008 | 28 · region I · `Deploy production` | CR5 ("deploy/rollback/… = typed confirm + REJECT-SELF"; both vendors run on raw grants) · register §1.5 |
| RFP-S28-009 | Every draft, deploy, rollback and binding change shall write a receipt with `audit_id`; rollback shall be a new receipt (forward-only) | VOY-28-009 | AC-28-009 | 28 · region E · rollback note `undo = nuevo recibo` | register §1.1 receipts + forward-only undo row (CR2 · CR3) · RFP-NF-002 |
| RFP-S28-010 | Policy-store outage shall render the degraded fail-closed banner disabling deploy, binding and auth controls | VOY-28-010 | AC-28-010 | 28 · region C · degraded banner (O-44 one shell component) | register §1.1 fail-closed-default row (CR3 · CR5) · RFP-NF-001 |
| RFP-S28-011 | JWT↔`X-Tenant-ID` mismatch shall render the hard 403 denial card with request id and no app data | VOY-28-011 | AC-28-011 | 28 · region A · denial card | RFP-NF-008 permission-filtered views (Palantir match row) · annex §7 tenant rule |
| RFP-S28-012 | A dropped live channel shall set the `Offline` badge and disable mutating controls while keeping the last deploy stages readable and timestamped | VOY-28-012 | AC-28-012 | 28 · region E · stage rows + `Offline` badge | register §1.1 honest-status row (CR3 · CR5) · N-02 invariant (09 §8, cited not restated) |
| RFP-S28-013 | Releases shall be environment-separated (`dev` → `test` → `prod`): promotion is one explicit human decision per stage, typed-confirmed and receipted | VOY-28-013 | AC-28-013 | 28 · environment rows + `Promover` | register §4.2 "Env-separated release mgmt: dev→test→prod promotion" (Palantir Foundry) · V2 Palantir release mgmt (staged change approval) |
| RFP-S28-014 | App detail shall render a deploy-stage log (per-stage timestamps + outcomes) and a `Ver código desplegado` read-only view of the exact artifact/commit deployed | VOY-28-014 | AC-28-014 | 28 · region I · deploy-stage log + `Ver código desplegado` | register §4.2 Databricks deploy-approval w/ activity-log class (named versions) · benchmark §2.1a Apps row |
| RFP-S28-015 | This screen shall be the only credential surface for app service-principals/OIDC binding + rotation (O-34); connector-secret binding is 02's and policy credentials are 09 §6's | VOY-28-015 | AC-28-015 | 28 · region F · service-principals block | adjudication O-34 (one rotation owner) — closes the "second rotation owner" risk |
| RFP-S28-016 | Installing an app/template into a workspace shall be a **grant request** rendered through 21's install dialog over 07's flow (O-32), with unpermitted tools invisible (fail-closed) | VOY-28-016 | AC-28-016 | 28 · region H · `Use template` → 21 dialog | CR4 "install as grant request" (EXCEED vs Databricks Apps raw grants) · register §1.4 |

## §3 HITL gates

Checked adjudication §3 G-01…G-16: no G-row assigns screen 28 a dedicated gate; the binding gate law
is AC-AG-003 REJECT-SELF (global) + VOY-28-008. G-10 (double-enforcement class: "never 'done' until
the API guard ships") is the model for env promotion. Human-only verbs:

| Gate | Human-only verb (solo humano) | REJECT-SELF site (×2) | Queue type (14) | Ruling source |
|---|---|---|---|---|
| Production deploy | `Deploy production` (region I) | UI: hidden for the proposing agent · service: refused fail-closed with a denial receipt | deploy proposal = `action_execution` (live enum) | AC-AG-003 · VOY-28-008 |
| Env promotion | `Promover` — one typed-confirmed human decision per stage `dev` → `test` → `prod` | agent never promotes (same double-enforcement class as G-10) | proposal may queue; promotion itself is the human receipt | VOY-28-013 |
| Binding grant | `Grant binding` / revoke | agent-issued grants refused with denial receipt | `grant_change` (`spec-only · gap` per adjudication §5; interim `action_execution` + visible `tipo pendiente` chip — never silently mis-typed) | VOY-28-008 · adjudication §5 |
| Auth change | OIDC/SSO binding + service-principal rotation | agent never changes auth; secrets never rendered in any state | none — direct human config write + receipt | VOY-28-004 · O-34 |
| Rollback | `Rollback` (region D + tool-sheet) | agent never rolls back | none — rollback = NEW receipt | VOY-28-002/009 |
| App delete | typed confirm | agent never deletes | none — cascade preview + receipt | VOY-28-008 |
| Install | `Use template` / install → 21 dialog over 07 flow | grant request; unpermitted tools invisible | `grant_change` (`spec-only · gap`) | VOY-28-016 · O-32 |

A human deploying an agent-drafted build still passes the Approvals gate (14); the approving human is
never the requester (AC-AG-003).

## §4 Dual-drive + honesty obligations

**Both lanes (VOY-UIUX-D-01).** Agent lane: drafts app code/config and templates, checks build/deploy
status, reads granted runtime logs, proposes deploys with commit + binding diff, proposes binding
grants — never deploys, never self-grants, never touches auth/secrets. Human lane: the same artifacts
plus the human-only power set (production deploy, promotions, binding grants, auth changes, rollback,
delete). Every action documents both lanes or is labeled `solo humano` inside the affordance; every
mutation writes the same receipt shape into ledger 15. Zero model-brand strings (VOY-UIUX-D-02).

**Gap markers that MUST render verbatim** (RFP-00 §1.7; cleared only by the RFP-04 honesty audit):

| Marker (verbatim) | Where it renders | Truth basis |
|---|---|---|
| `spec-only · gap` (whole app-runtime plane: apps list/deploys/versions/runtime/logs module) | regions D/E + inspector `managed serverless · auth integrada [spec-only · gap]` | annex §9: **no backend API for this module**; register class **MISSING** ("managed serverless runtime…") |
| `spec-only · gap` (auth binding + service principals) | region F | annex §10 — auth integration absent; secrets never render |
| `spec-only · gap` (data-binding grant persistence over live AEGIS) | region G | annex §9 — policy classes map to live `/governance`; persistence is new |
| `spec-only · gap` (agent-slot embedding runtime) | region H | annex §10 — tool grants themselves are `live` (`07`) |
| `logs pendientes` (never "healthy") | deploy-stage log / `View logs` | annex §6 partial-data rule |
| `[inferred]` on stage values (`a3f9c21`, `ok · 2m14s`), URLs, costs (`12.40 USD/mes`), template names | regions D/E/H | annex §10 — illustrative; no CI runner, no cost telemetry |
| `spec-only · gap` on `Ver código desplegado` + `Promover` until the matching mockup pass lands | region I / environment rows | annex §4 note (mockup predates the adjudication additions) |

`[unverified]`/`[inferred]` never carry a requirement alone (§2 rows rest on register/benchmark/
adjudication evidence).

## §5 Screen-specific non-functional rows

| RFP ID | Non-functional obligation (shall) | Binding | Verification / evidence |
|---|---|---|---|
| RFP-S28-017 | Every app artifact promoted to `test` or `prod` SHALL be commit-pinned, and `prod` SHALL refuse an unpinned build | VOY-28-013 / AC-28-013 | annex §5 release-environments rule · register §4.2 env-separated-release row |
| RFP-S28-018 | All 28 routes SHALL be tenant-scoped (`X-Tenant-ID` bound to JWT; mismatch 403) and permission-filtered views SHALL never leak existence of unauthorized apps | RFP-NF-008 · annex §7 tenant rule | 13/09 specs · register §1.2 Palantir-match row |
| RFP-S28-019 | Degraded behavior SHALL fail closed: no deploy, no binding, no auth change without a policy verdict, and no optimistic stage checkmarks | VOY-28-010 / AC-28-010 · RFP-NF-001 | annex §6 state matrix · CR3/CR5 fail-closed evidence |
| RFP-S28-020 | Credential material SHALL never reach any client payload on this screen (metadata + rotation policy only), and agent principals SHALL never see secrets or service-principal credentials | VOY-28-004 / AC-28-004 · RFP-NF-003 (Vault-only secrets) | annex §7 matrix row "See secrets / SP credentials ✖ for everyone" |

## §6 Out of scope / owned elsewhere (O-row deep links — never a second state machine)

- **O-34** — credential lifecycle type split: connector-secret bind = **02** (human types the
  secret) · app service-principals/OIDC/rotation = **this screen (owner)** · policy credentials =
  **09 §6**. Every other screen has NO credential surface.
- **O-32** — install/capsule grant-request flow = **21's dialog over 07's flow** (`POST
  /capsules/install`); 28 renders the entry point only.
- **O-31** — governed outbound export (masking + expiry + usage audit) = **21**; the shared executor
  is `spec-only · gap` and named once there.
- **O-18** — LLM provider/model/keys config = **18** (sole write surface + secret custodian).
- **O-22** — API-key type split: personal = 16 · integration/sensor = 12 · platform = 18. App
  service-principal credentials are NOT API keys and live only here.
- **O-46** — app `cost` columns read 20's compute attribution / 24's spend ledger denominators
  (ONE spend model); 28 never composes its own cost truth.

## §7 Traceability completeness

Programmatic count of distinct `VOY-28-*` IDs in the annex (2026-12-16): **16** —
`VOY-28-001 … VOY-28-016` (each with its `AC-28-*` twin, 16 of 16).

**All 16 covered** (RFP-S28-001…016 bind VOY-28-001…016 one-to-one; zero uncovered). §5 NF rows add
screen-specific obligations on top of the annex register and bind to VOY-*/AC-* or RFP-NF-* IDs; no
§2 row lacks a VOY-* binding and no §2 row invents scope.
