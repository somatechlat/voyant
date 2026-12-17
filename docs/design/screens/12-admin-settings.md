# VOY-UIUX-F-12 — Admin & Settings (Tenancy, Quotas) + Model & Cost Ops (forward)

**Compliance:** ISO/IEC/IEEE 29148:2018 · ISO 9241-11 · ISO 9241-210 · ISO/IEC 25010:2023 · WCAG 2.2 AA
**Status:** `live` for System Settings (`dashboard/src/views/view-settings.ts`), Tenants (`view-tenants.ts`), Model Serving (`view-models.ts`), quotas and LLM provider routing (endpoints verified below). **Model & Cost Ops (token spend per agent/tenant/mission, budget alarms, routing policy editor) is `spec-only` (forward screen)** — model *routing visibility* is live; *spend aggregation* is not (gap G8). Every endpoint cited is verified against the mounted routers in `apps/core/api.py` (registry introspected 2026-12-15).
**Parent docs:** `docs/design/08-PALANTIR-BENCHMARK.md` (§5 Model Catalog, §7 Administration, §10) · `docs/design/09-AGENTIC-ADMIN.md` (§1, §8) · `docs/design/10-FLOWS.md` (§10, J3).
**ID scheme:** requirements `VOY-UIUX-F-12-01…-15`; acceptance criteria `AC-12-001…-15`.

---

## 1. Purpose & user stories

Admin & Settings is the **power surface of the principal**: tenancy, quotas, feature flags, model routing and (forward) cost. Everything an agent cannot govern itself is configured here — which is exactly why this screen is read-only to agents and destructive actions carry typed confirmations.

| # | User story |
|---|---|
| US-12-1 | As a **platform admin**, I edit system settings key-by-key with change receipts, and every change is auditable (`GET/PUT /admin/settings`). |
| US-12-2 | As a **tenant admin**, I see my tenant's realm, jobs, sources, artifacts and quota tier/usage in one place, and I can move tenants between quota tiers with a policy trace. |
| US-12-3 | As a **finops owner (forward)**, I see which model serves which purpose (routing visibility), token spend per agent/tenant/mission, and I set budget alarms that agents cannot silence (Model & Cost Ops). |
| US-12-4 | As an **auditor**, I can answer "who changed what setting, when, and did the agent try?" from `/admin/audit` linked off every row. |
| US-12-5 | As a **security owner**, tenant binding (JWT ↔ `X-Tenant-ID`) is visible and fail-closed: mismatches are hard 403s with reasons, never silent empty lists (`09 §1`). |

### 1.1 DUAL-DRIVE (VOY-UIUX-D-01) — agent lane / human lane / meeting points

| Lane | Surface on this screen | Powers | Limits |
|---|---|---|---|
| Agent-driven | Agent sheet via `/mcp-gateway` — LLM (configurable, System Settings): read tools `voyant.quotas.usage`, `voyant.quotas.limits`, `voyant.quotas.tiers`, `voyant.status`, `voyant.governance.schema` | answers quota/usage/tier questions from live reads; may *request* a tier change (`voyant.quotas.set_tier`) which lands as an approval item | never executes `voyant.quotas.set_tier`; never edits settings, providers, flags or alarms; never sees `api_key`/tokens; never raises its own quotas; **never mutes budget alarms — mute is `human-only` (G-14); an agent may only REQUEST a mute as a 14 `policy_change` item**; **never changes its own model routing** (an agent may not choose the model that judges it); **REJECT-SELF** — its tier request is only ever executed by a human (AC-AG-003) |
| Human-driven | Tool-sheet + settings rows `Edit`/`Save`, Tenancy `Change tier`, Model & Cost Ops ★, Danger zone | author every write directly: settings with reason, tier changes with policy trace (this screen is the **sole quota-tier write owner**, O-10), budgets/alarms/quotas policy (O-09), feature flags, danger-zone resets; provider/model/keys config writes live in **18** (O-18) — this screen deep-links there | destructive actions require typed confirmations; provider secrets are human-entered only in 18 (`09 §6`); every write is receipted and undo = inverse write + new receipt |

**Where the lanes meet:** (1) **approval gate** — an agent tier-change request lands in the Approvals Inbox
(screen 14); only a human decision runs `POST /governance/quotas/set-tier`; (2) **shared receipts** — both
lanes leave the same receipts-strip entry (audit row + before/after + Undo handle) in the one ledger
(screen 15). Editing LLM (configurable, System Settings) routing is strictly human-only: the agent reads
non-secret config and never writes it (`VOY-UIUX-D-02`). **O-18:** provider/model/keys config —
incl. `Test provider` and `Set default model` — has ONE write surface and secret custodian: screen
**18**; this screen renders read-only routing metrics, prices and cost ops, deep-linking to 18 for
every write.

## 2. High-fidelity annotated ASCII mock

```
┌──────────────────────────────────────────────────────────────────────────────────────────────┐
│ F · SHELL STRIP (screens/00)                    [tenant: acme-prod]  [ ⌘K ]  [◐]              │
├──────────────────────────────────────────────────────────────────────────────────────────────┤
│ A · HEADER — Admin & Settings                                                                  │
│  Tabs: [System Settings] [Tenancy] [Quotas] [Feature Flags] [Model & Cost Ops ★] [Integrations]│
│  [ ↻ Refresh ]   ● quota tier: GOLD · 62% jobs today · 41% storage         ★ = spec-only      │
├───────────────────────────────────┬──────────────────────────────────────────────────────────┤
│ B · SETTINGS / TENANT LIST         │ C · DETAIL CANVAS                                          │
│  ◉ system.locale      ES-EC       │  ┌ TENANT: acme-prod ──────────────────────────────────┐ │
│  ◉ system.theme       dark        │  │  realm: acme · tier: GOLD · members 24                │ │
│  ◉ intent.max_steps   12          │  │  QUOTAS: jobs/day 620/1000 ████████░░  storage 41%   │ │
│  ◉ llm.purpose.query  model-a     │  │  [ Change tier ▾ ]  [ View policy trace ]             │ │
│  ◉ llm.purpose.write  model-b     │  │  USAGE BY MISSION ★:                                   │ │
│  …                                  │  │   orders-reconcile  128k tok  $3.10                   │ │
│  ┌ Tenants ─────────────────────┐  │  │   lineage-sweep      412k tok  $9.80  [ ⚑ alarm 80% ] │ │
│  │ ◉ acme-prod   GOLD  24 users │  │  ├ MODEL ROUTING (live) ──────────────────────────────┤ │
│  │ ○ acme-staging SILVER 8      │  │  │  purpose:query → model-a (default)                   │ │
│  │ ○ sandbox     BRONZE 3       │  │  │  use_count 12 402 · avg_latency 843ms · P95 1.9s     │ │
│  └───────────────────────────────┘  │  │  prices: input/output per 1M tok (LLMModel)         │ │
│                                      │  └──────────────────────────────────────────────────────┘ │
│                                      │  DANGER ZONE ★: [ ⌗ Reset tenant data ] (typed confirm)    │
├──────────────────────────────────────┴──────────────────────────────────────────────────────────┤
│ E · RECEIPTS STRIP: ⌗ rcp_05d2 · write:settings · ALLOW · [Undo]                                │
└──────────────────────────────────────────────────────────────────────────────────────────────┘
```

## 3. Layout regions

| Region | Contents | Tokens used |
|---|---|---|
| **F — Shell strip** | Global shell (`screens/00`): tenant truth, degraded/offline banners | `theme.light.surface-inverse`, `theme.light.danger`, `theme.light.warning` |
| **A — Header** | Tabs (`System Settings · Tenancy · Quotas · Feature Flags · Model & Cost Ops ★ · Integrations`), quota summary pills | `theme.light.surface-card`, `theme.light.brand` (active tab indicator), `typography.family.display` (`typography.size.h3`), `radius.md` |
| **B — Object list** | Settings keys (value + dirty dot), tenant list with tier + size, search | `theme.light.surface-sidebar`, `theme.light.border`, `typography.family.mono` (setting keys), `spacing.3` |
| **C — Detail canvas** | Tenant panel (realm, members, quota meters), model routing table, spend charts ★, Danger zone | `theme.light.surface-card`, `theme.light.surface-elevated`, `theme.light.success`/`warning`/`danger` + `-bg` (meters/alarms), `viz.1`–`viz.3` (spend series), `shadow.sm` |
| **E — Receipts strip** | Undo handle for setting/quotas changes (J2 spine) | `theme.light.success`, `typography.size.micro`, `typography.family.mono` |

Quota meter colors: ≤70% `theme.light.success`, 70–90% `theme.light.warning`, >90% `theme.light.danger` — each band paired with a numeric label and icon (WCAG 1.4.1).

## 4. Buttons, controls, forms

**Live (labels match shipped `view-settings.ts`):** `Edit` · `Save` · `Cancel` on system settings rows; `Refresh`.

**Labels ours, spec-defined:** `Change tier ▾` · `View policy trace` · `Set budget alarm ★` · `Mute alarm (human) ★` · `Export spend report ★` · `Rotate token` (→ `POST /sensors/{external_id}/rotate-token`, live) · `Open provider settings` (deep link → screen **18** — the ONE provider/model/keys write surface incl. `Test provider` and `Set default model`, O-18) · Danger zone `Reset tenant data` / `Revoke API tokens` (typed confirmations).

**Forms & fields**

| Form | Fields (type · validation) | Status |
|---|---|---|
| System setting edit | `key (read-only)`, `value (type per setting)`, `reason (≤ 200 chars, required)` | live (value/reason: reason `spec-only` field addition) |
| Change quota tier | `tier: GOLD|SILVER|BRONZE (from GET /governance/quotas/tiers)`, `effective_from`, `reason` | live (API) / `spec-only` (form UX) |
| Provider config | `name`, `slug`, `base_url`, `api_key (password — human-only)`, `models[]` | **18-owned write form** (O-18) — 12 renders read-only provider rows; the secret field exists only in 18 (`09 §6`) |
| Model row | `name`, `context_window`, `max_output_tokens`, `input_price`, `output_price`, `supports_vision|function_calling|json_mode|reasoning`, `is_default` | **18-owned write form** (O-18) — 12 renders read-only routing metrics + prices |
| Budget alarm ★ | `scope: agent|tenant|mission`, `period: day|week|month`, **thresholds[]** (`threshold_pct (50–100)`, each with its own `recipients[]`/`channels[]`), `on_breach: block-usage|alert-only`, `webhook` (→ `/alerting/rules`, live) | `spec-only` form over live alerting (VOY-UIUX-F-12-13…-15) |
| Danger zone | `typed confirmation string`, `cascade preview` | `spec-only` UI (destructive backends partial) |

**Budget requirements (must-match register `research/2026-12-16-exceeds-register.md` §4.2 — adopted as requirements, O-09):**

| ID | Requirement (shall) | AC |
|---|---|---|
| VOY-UIUX-F-12-13 | Budget enforcement shall **block usage** at threshold (not merely alert) and fire a **webhook** notification; 24 enforces per-agent limits from this screen's policy — an alarm that blocks nothing is never labeled "protected" (~~gap G9 honesty until it ships~~ **RESOLVED 2026-12-16 (PLAN-M3-03)**: block-usage enforcement is live — the ONE limits gate `apps/agent_ops/limits_gate.py::evaluate_limits` DENY's over-budget dispatches fail-closed with a DENIAL receipt at `apps/mcp/gateway.py::invoke_tool`, per-agent via `LimitPolicy` (AC-12-015 one policy object); tests `tests/agent_ops/test_limits_gate.py::TestSpendLimits`, `tests/mcp_tools/test_gateway_limits.py`. Boundary law: the event landing **exactly at** the limit allows; strictly over blocks. Alarms themselves remain non-enforcing by design — "protected" is shown only where a policy row exists) | AC-12-013 |
| VOY-UIUX-F-12-14 | A budget shall support **multiple thresholds**, each with its **own recipient set/channels** (per-threshold recipients) — rendered as threshold rows, never one slider | AC-12-014 |
| VOY-UIUX-F-12-15 | Budgets shall be settable **per agent** as well as per tenant and per mission (per-user/agent thresholds), with spend attributed per agent/tenant/mission once G8 lands | AC-12-015 |

## 5. State matrix (all 9 states)

| State | Behavior |
|---|---|
| **empty** | "No system settings" (live empty text) / "No tenants found" (live) / "No models registered" (live) with `Register provider` CTA. |
| **loading** | Skeleton rows for key list and tenant list (`surface-card-hover`, `motion.duration.slow`); quota meters render as neutral bars, never fake percentages. |
| **denied (403/401)** | Hard card: "Setting `llm.purpose.write` requires `write:settings` (role `voyant-engineer`)" or tenant-mismatch 403 with request id; `Save` hidden for non-admins; provider `api_key` field never rendered to unauthorized roles. |
| **degraded (policy-store down)** | Fail-closed banner (shell F): `Save`, `Change tier`, `Set budget alarm`, `Mute alarm` disabled; values read-only marked "unverified"; quota writes DENY + audit (`09 §8`, `apps/core/lib/duckdb_governance.py` policy-store fail-closed); 18-owned provider writes surface their own disabled state on 18. |
| **partial-data** | Quota meter `partial` (usage collector lag); spend chart ★ shows "up to 15 min lag" watermark; model table pill `metrics stale`. |
| **pending-approval** | Setting changes awaiting approval show a single-approver `pending` chip with inline `Review` deep-linking to the item in screen 14 (sole queue, O-11). **No "awaiting co-approval" display anywhere** (G-04): `required_approvers_count` is enforced as 1 today — all multi-approver UI is removed until the API enforces >1. |
| **conflict** | "Value changed by mari@ 2 min ago" → before/after diff + `Reload` / `Overwrite (reason required)`; undo-vs-later-edit conflict lands in the receipts strip with `Resolve`. |
| **offline** | Read-only; Save disabled; forms keep typed values with `pending` marker. |
| **long-text / i18n** | Setting keys/values wrap in mono with copy buttons; tier names + ES-EC labels fit `layout.card-min-width` (WCAG 1.4.10); alarm names truncate middle with full value in `title`. |

## 6. Interactions & keyboard map

| Key | Action | Status |
|---|---|---|
| `⌘K` | Palette → `Open Model & Cost Ops`, `Change tier for <tenant>`, `Set budget alarm` | `spec-only` (palette from `screens/00`) |
| `e` | Edit selected setting | `spec-only` |
| `⌘Enter` | Save form | `spec-only` |
| `⌘Z` / receipts `Undo` | Undo last settings change (inverse write, new receipt — `10-FLOWS` J2) | `spec-only` UI over live write |
| `Escape` | Cancel edit / close drawer (live `voyant:escape`) | live wiring |
| `d` `z` | Jump to Danger zone (double chord; then typed confirmation required) | `spec-only` |

## 7. Permission & tenant matrix

| Action | voyant-admin | voyant-engineer | voyant-analyst | voyant-viewer | Agent (API principal) |
|---|---|---|---|---|---|
| View settings/tenants/quotas | ✔ | ✔ | ✔ (`read:*`) | limited | `voyant.quotas.usage/limits/tiers` (read) |
| Edit system settings (`write:settings`) | ✔ | ✖ 403 | ✖ | ✖ | ✖ (never) |
| Change quota tier | ✔ | ✖ | ✖ | ✖ | `voyant.quotas.set_tier` exists in catalog but is **admin-gated + approval-required** — agent may request, never execute |
| LLM provider/model CRUD (`write:settings`) — **18-owned write surface** (O-18); 12 renders read-only routing metrics/prices | deep link 18 | ✖ | ✖ | ✖ | ✖ (never sees `api_key`) |
| Set default model per purpose — **18-owned** (O-18) | deep link 18 | ✖ | ✖ | ✖ | ✖ |
| Set budget alarm ★ | ✔ | ✔ (own missions) | ✖ | ✖ | ✖ — **mute is `human-only`** (G-14): an agent may REQUEST a mute as a 14 `policy_change` item, never execute it |
| Feature flags (`write:features`) | ✔ | ✖ | ✖ | ✖ | ✖ |
| Danger-zone destructive | ✔ + typed confirm | ✖ | ✖ | ✖ | ✖ |
| Rotate sensor token | ✔ | ✔ (`write:sources`) | ✖ | ✖ | ✖ (never a credential) |

Tenant rule (shipped): JWT ↔ `X-Tenant-ID` mismatch → **403 hard denial** with reason (`apps/core/security/tenant_binding.py`, `apps/core/middleware.py`); quota calls resolve strictly to the bound tenant (`get_tenant_id(request)` in `apps/governance/api.py`).

## 8. AGENT CONTRACT (Admin & Settings)

| | Contract |
|---|---|
| **May invoke** | Read-only: `voyant.quotas.usage`, `voyant.quotas.limits`, `voyant.quotas.tiers`, `voyant.status`, `voyant.governance.schema`. Request-only: `voyant.quotas.set_tier` (lands as an approval item — never self-executed). |
| **Human approval required** | Every setting write, tier change, provider/model change, feature-flag flip, danger-zone action; provider secrets are entered by a human and never appear in any agent payload. |
| **May never** | Read or set `api_key`/tokens; change its own model routing (an agent may not choose the model that judges it); raise its own quotas; **mute budget alarms — mute is `human-only` (G-14); request-only via a 14 `policy_change` item**; edit `/admin/audit`; flip feature flags; use `voyant.quotas.set_tier` as an executed action (only as a request). |
| **Fail-closed** | During policy-store outage the agent's admin-adjacent calls are DENY + audit, and the screen mirrors that posture (no optimistic rendering). |

## 9. API bindings (verified — `apps/core/api.py` registry, prefix `/v1`)

**Ownership (adjudication 2026-12-16):** quota-tier writes are owned by this screen (**O-10** —
`POST /governance/quotas/set-tier`; 09 renders a read-only tab, 18 shows default quota rows only);
budgets / alarms / quotas policy is owned here (**O-09** — 20 never sets cost-caps; 24 enforces
per-agent limits from this screen's policy); LLM provider/model/keys config is owned by **18**
(**O-18**) and this screen renders read-only routing metrics, prices and cost ops.

| Endpoint (method · path) | Use | Status |
|---|---|---|
| `GET /admin/settings` · `PUT /admin/settings/{key}` | System settings list/edit (`apps/admin_panel/api_settings.py`) | live |
| `GET /admin/tenants` | Tenancy list (realm, jobs, sources, artifacts, last activity) | live |
| `GET /admin/governance/quotas` · `GET /admin/governance/policies` · `GET /admin/governance/contracts` | Admin quota/policy/contract panels (`apps/admin_panel/api_governance.py`) | live |
| `GET /governance/quotas/tiers` · `GET /governance/quotas/usage` · `GET /governance/quotas/limits` · `POST /governance/quotas/set-tier` | Quota tiers + per-tenant usage/limits + tier change (`apps/governance/api.py`) | live |
| `GET /llm/providers` · `POST /llm/providers` · `PUT/DELETE /llm/providers/{provider_id}` | Provider config (`apps/llm_providers/api.py`) | live — GET read-only here; writes **18-owned** (O-18) |
| `GET /llm/models` · `POST /llm/providers/{provider_id}/models` | Model catalog incl. `input_price`, `output_price`, `use_count`, `avg_latency_ms`, `context_window`, `is_default` | live — GET read-only here (metrics/prices); POST **18-owned** (O-18) |
| `GET /llm/active` · `PUT /llm/active/{purpose}` · `POST /llm/test` | **Model routing visibility** (per-purpose active model, failover chain per `apps/intent/engine.py`) | live — GET read-only here; `PUT`/`POST` **18-owned** (O-18) |
| `GET /ml/models` · `POST /ml/models` · `GET/PUT /ml/models/{model_id}` · `POST /ml/models/{model_id}/versions` · `PUT /ml/model-versions/{version_id}/stage` · `POST /ml/models/{model_id}/deploy` · `POST /ml/deployments/{id}/rollback` · `GET /ml/endpoints` · `GET /ml/deployments/{id}/metrics` | Model Serving panel (`view-models.ts`) | live |
| `GET /features/groups` · `POST/PUT/DELETE /features/groups…` · `GET/POST /features…` | Feature flags | live |
| `GET/PUT /notifications/preferences` | Notification channels for alarms | live |
| `GET /webhooks/` · `GET /webhooks/{id}/deliveries` | Integrations tab deliveries | live |
| `POST /sensors/{external_id}/rotate-token` | Credential rotation (human) | live |
| `GET /admin/audit` | Change receipts per setting row | live |
| `POST /auth/token` · `POST /auth/login|refresh|logout` · `GET /auth/me` | API token/session truth (`apps/core/auth_api.py`) | live |
| `POST /alerting/rules` · `GET /alerting/rules` · `GET /alerting/notifications` · `POST /alerting/notifications/{id}/acknowledge` | Budget alarms ★ ride live alerting | live (alarms `spec-only` as UI) |
| **Token-spend aggregation** (per agent/tenant/mission, time-series) | Model & Cost Ops spend charts | **`spec-only` — gap G8** |
| **Budget/quota enforcement for LLM spend** (today quotas cover jobs/storage/workflows only) | Budget alarms that actually block | **`partial` — G9 enforcement RESOLVED 2026-12-16** (PLAN-M3-03: dispatch-time block-usage over the ONE `LimitPolicy` object — `apps/agent_ops/limits_gate.py::evaluate_limits`, tests `tests/agent_ops/test_limits_gate.py`) · budget **management REST surface** stays `spec-only · gap` (pre-fix record: "**`spec-only` — gap G9**") |
| **Personal tokens / OAuth apps admin** (08 §7 Users/Groups/Tokens) | API token management UI | **`spec-only` — gap G10** |

**Live API gaps found while verifying:**
- **G8 — no spend aggregation endpoint.** `LLMModel` stores `input_price`/`output_price`/`use_count`/`avg_latency_ms` (routing visibility is real), and `apps/intent/engine.py:446` only *estimates* tokens from plan JSON size. There is no per-agent/tenant/mission token-ledger endpoint; Model & Cost Ops spend views are `spec-only` until one ships.
- **G9 — quota tiers cover jobs/day, artifacts GB, sources (workflows), concurrent jobs** (`QuotaTierInfo`, `apps/governance/api.py:269`) — **no LLM-spend quota tier** exists (unchanged). Pre-fix record (kept): "Budget alarms block nothing today; the spec requires enforcement before alarms show 'protected'" — **enforcement half RESOLVED 2026-12-16 (PLAN-M3-03):** LLM-spend *enforcement* now exists at dispatch — `apps/agent_ops.models.LimitPolicy` (`tokens_per_day` · `budget_usd`) + `apps/agent_ops/limits_gate.py::evaluate_limits` DENY over-budget dispatches fail-closed with a DENIAL receipt (`apps/mcp/gateway.py::invoke_tool`), per tenant + purpose and per-agent (AC-12-013/015; tests `tests/agent_ops/test_limits_gate.py::TestSpendLimits` + `tests/mcp_tools/test_gateway_limits.py::TestGatewayLimitsEnforcement::test_over_budget_dispatch_denied_while_alarm_only_allows`). Budget *alarms* remain non-enforcing by design (alarm-only ≠ enforcement) and the quota-tier system still has no LLM dimension; spend metering depends on billing telemetry (G8) — nothing claims "protected" outside a policy row.
- **G10 — no personal-token/OAuth-app admin endpoints** (parity `08 §7`); only `POST /auth/token` exists.

## 10. Palantir benchmark traceability

| This spec | `VOY-DESIGN-08` | Decision | Why we differ |
|---|---|---|---|
| System settings + tenants + quota meters | §7 Control Panel + Resource Management (Budgets, Monitors, usage & limits) | `SIMPLIFY` | One admin surface; quotas are tenant-tier policies with receipts, not resource-queue engineering |
| Model routing table (read-only metrics/prices; provider writes incl. `Test provider` are 18-owned, O-18) | §5 Model Catalog (lifecycle, comparison, Control Panel enable/disable) | `CLONE` | Routing is per-purpose with visible failover chain (our `/llm/active/{purpose}`), read-only here |
| Model & Cost Ops ★ | §7 Budgets / anomaly detection; §5 Model Catalog pricing | `SPEC-ONLY` | Honest delta: Palantir shows usage & limits; our per-mission token ledger needs G8 before we can claim parity |
| Danger zone + typed confirmations | §7 Users/Groups/Tokens "Danger zone" | `CLONE` | Parity; ours adds cascade preview + receipts-retained-forever |
| Policy trace on quota/tier changes | §7 Check access / granular policy builder | `CLONE+AGENTIC` | Every admin change shows the governance trace an agent would have been judged by |
| Feature flags | §7 org settings/announcements | `SIMPLIFY` | Flags are gates for `spec-only` regions (honest shipping) |

**`08 §8` must-clone numbers this screen implements:** **#3** action types spine + undo + action log (every admin write is a governed action — parameters → execution → side effects → undo — surfaced as the receipts strip with an Undo handle) and **#15** access grants + Approvals inbox (an agent's `voyant.quotas.set_tier` request is an approval item in screen 14 before any tier changes).
**`research/leading-systems-benchmark.md` register (both anchors):** §2.1 rows — "Budgets & cluster policies" = `partial` (12 cost ops + quotas; enforcement is fail-closed *spec* — honest note: alarms block nothing until gap G9 closes → **note RESOLVED 2026-12-16, PLAN-M3-03**: budget policy is enforced block-usage at dispatch by `apps/agent_ops/limits_gate.py::evaluate_limits`; alarms stay non-enforcing by design) and "System tables (audit · billing · lineage)" = `partial` (per-setting audit rows live; no SQL-queryable spend tables — gap G8); §2.2 peer capability class — "Cost/quotas/budget policies — Databricks budget policies-class" → screen 12 = `partial`, honesty note: Model & Cost Ops spend aggregation is `spec-only` (G8) and budget enforcement ~~`spec-only` (G9)~~ **live at dispatch since 2026-12-16** (G9 enforcement half; management REST surface + spend aggregation stay gaps). **Where we exceed (true today):** agents can never silence budget alarms or re-route their own LLM (configurable, System Settings) — REJECT-SELF and the self-routing ban are enforced contract laws (§8) — and every admin write carries an undo handle (new receipt), which no budget-policy surface in the register ships [inferred].

## 11. Flows touched

`VOY-DESIGN-10` **J3** (provisioning → grants → evals gate; quotas model its admin tail) and **§10** cost/latency telemetry (Model & Cost Ops). Model routing feeds every mission in **J1/J8**.

```mermaid
flowchart LR
  A[Human edit setting or change tier via tool-sheet] --> B[PUT admin settings key or POST governance quotas set-tier]
  B --> C[Receipt + audit row + Undo handle - ledger 15]
  C --> D{Later review}
  D -->|Undo| E[Inverse write + new receipt - forward-only]
  M[Feature flag edit - human-only] --> B
  TP[Provider and default-model writes live in 18 - deep link human-only]
  T[Danger zone reset - typed confirm human-only] --> B
  S[Set budget alarm via alerting rules] --> B
  AG[Agent reads quotas or status via gateway] --> Q{Write needed}
  Q -->|tier change| R[Request voyant.quotas.set_tier - approval item 14]
  Q -->|setting or flag or secret| X[DENY - forbidden - audit]
  R --> H{Human decision}
  H -->|approve - not the requester| B
  H -->|reject| Z[Rejection receipt]
  U[Agent tries mute alarm or change own routing] --> V[DENY + audit - mute is request-only via 14 policy_change]
  G[Policy store down] --> W[writes disabled + DENY + audit - fail-closed]
  C -.->|spend feeds| M2[Model and Cost Ops spend - spec-only gap G8]
```

**Dual-lane sequence diagrams (parity — same artifact, same receipt shape):**

Agent lane (flagship agent-driven interaction):
```mermaid
sequenceDiagram
  actor H as Human FinOps owner
  participant A as Agent — LLM (configurable, System Settings)
  participant G as MCP gateway
  participant S as Screen 12 admin
  participant L as Receipts ledger 15
  H->>A: which tenant is closest to its quota ceiling?
  A->>G: voyant.quotas.usage + voyant.quotas.tiers
  G-->>A: usage 62% jobs 41% storage + tier table
  A->>G: voyant.quotas.set_tier request for acme-prod
  G-->>A: approval item queued - request only - never self-executed
  Note over A,H: REJECT-SELF — the agent can never approve its own request or raise its own quotas
  H->>S: Approve in Approvals Inbox 14
  S->>G: POST governance quotas set-tier
  S->>L: tier_change receipt - before GOLD after SILVER - Undo handle
```

Human lane (parity):
```mermaid
sequenceDiagram
  actor H as Human platform admin
  participant S as Screen 12 admin
  participant P as Settings + governance API
  participant L as Receipts ledger 15
  H->>S: tool-sheet Edit setting - key system.locale - value ES-EC + reason
  H->>S: Save
  S->>P: PUT admin settings system.locale
  P-->>S: updated value
  S->>L: write:settings receipt - before/after + reason - Undo handle
  H->>S: Change tier GOLD to SILVER - human-only
  S->>P: POST governance quotas set-tier + policy trace
  S->>L: tier_change receipt - same shape as agent lane
  Note over S,L: undo = inverse write + new receipt - history is never edited
```

## 12. Accessibility notes (WCAG 2.2 AA)

- **1.4.1:** quota meter bands pair color with numeric % and a `⚑`/`✓` glyph; tiers (GOLD/SILVER/BRONZE) are text labels — never hue-only.
- **1.4.3:** setting keys/values in `typography.family.mono` at AA contrast on `surface-card`; `theme.light.brand-text` for links.
- **2.1.1 / 2.1.2:** every editable row reachable by keyboard; `⌘Enter` saves, `Escape` cancels (matches live `voyant:escape`).
- **3.3.1 / 3.3.2 / 3.3.3:** destructive confirmations spell the exact target id; errors identify the field and suggest the fix (e.g. valid tier ids).
- **1.3.5:** cost/threshold inputs use `autocomplete="off"` and correct input purposes; currency/token units in persistent text (not placeholder).
- **4.1.3:** spend/alarm updates announced via polite live region; threshold crossings get `role="alert"` once.
- **2.4.6:** tabs implement `role="tablist"` with `aria-selected`; meters expose `role="meter"` + `aria-valuenow/min/max`.

## 13. Telemetry & acceptance criteria

**Telemetry:** `voyant.admin.setting_save` `{key, has_reason}` (never raw secrets) · `voyant.admin.tier_change` `{tenant, from_tier, to_tier}` · `voyant.admin.provider_change` `{provider_id, action}` · `voyant.admin.default_model` `{purpose, model}` · `voyant.admin.flag_flip` `{flag, enabled}` · `voyant.admin.danger_zone` `{target, typed_confirmed}` · `voyant.cost.alarm_set` `{scope, threshold_pct}` · `voyant.cost.alarm_fire` `{scope, threshold_pct}` · `voyant.admin.denied` `{action, role}` · `voyant.admin.degraded` `{service}`.

| AC | Acceptance criterion (testable) |
|---|---|
| AC-12-001 | `Edit`/`Save`/`Cancel` on System Settings behave as shipped `view-settings.ts` and bind to `GET /admin/settings` + `PUT /admin/settings/{key}`. |
| AC-12-002 | Tenancy panel renders realm, tier, member count, jobs/sources/artifacts from `GET /admin/tenants` and quota meters from `GET /governance/quotas/usage`. |
| AC-12-003 | `Change tier` writes via `POST /governance/quotas/set-tier` and the change appears in `GET /admin/audit` within 1 request with before/after tier. |
| AC-12-004 | Model routing tab shows the per-purpose active model from `GET /llm/active` with `use_count`, `avg_latency_ms`, and prices from `GET /llm/models` — no invented metrics. |
| AC-12-005 | Provider testing (`Test provider`, `POST /llm/test`) lives in screen **18** (O-18 — the ONE write surface + secret custodian); 12 deep-links to it and never renders `api_key` or token material in any state. |
| AC-12-006 | `api_key`/token fields render only to `voyant-admin` humans and are excluded from every agent-readable payload and telemetry event. |
| AC-12-007 | Denied (403/401) shows reason + request id; `Save`/`Change tier`/`Mute alarm` are hidden for non-admin roles and provider/default-model writes appear only as an 18 deep link (no affordance leakage). |
| AC-12-008 | Policy-store outage disables all writes with the fail-closed banner and DENY+audit behavior (no optimistic saving). |
| AC-12-009 | Conflict state (concurrent edit) renders before/after diff and requires `Overwrite` + reason. |
| AC-12-010 | Spend charts are labeled `spec-only`/not shipped until G8 lands; the UI must never display estimated numbers as measured spend. |
| AC-12-011 | Budget alarms created here map to `POST /alerting/rules`; an agent call to mute/raise them is denied server-side and shows the audit trace. |
| AC-12-012 | Keyboard-only walkthrough: edit setting → save → change tier → view policy trace → open Model & Cost Ops; every step focus-visible. |
| AC-12-013 | A budget at threshold blocks usage (fail-closed) and fires a webhook; while gap G9 is open the UI never labels an alert-only alarm "protected". |
| AC-12-014 | Each budget threshold row renders its own recipients/channels; adding, editing or removing a threshold is one receipted write each (undo = new receipt). |
| AC-12-015 | Budgets render and edit per agent as well as per tenant/mission; 24's per-agent enforcement consumes the same policy object (O-09) — never a divergent copy. |

---

**Traceability:** `VOY-DESIGN-08` §5/§7/§10 · `VOY-DESIGN-09` §1/§8 · `VOY-DESIGN-10` §10/J3 · tokens `docs/design/tokens/voyant-tokens.json` · live UI `dashboard/src/views/view-settings.ts`, `view-tenants.ts`, `view-models.ts` · endpoints verified in `apps/core/api.py` registry (2026-12-15). Gaps G8–G10 are live-API findings.
