# Screen-overlap adjudication (2026-12-16) — single-owner map · HITL gate map · doc-truth fixes

Status: `active · lead adjudication — user may veto any row` · Basis: four read-only design
audits (2026-12-16) covering all 39 specs + code truth checks against `apps/core/api.py`.
Consumed by: the RFP (single-owner capability chapters) · `docs/plans/2026-12-16-IMPLEMENTATION-PLAN.md`
(build order) · every screen spec edit listed in §6.

Normative: **shall** = binding at implementation. Adjudications marked `LEAD` are proposed
resolutions of ambiguous ownership found by the audits; each becomes an RFP requirement and a
spec edit. Honesty markers (`spec-only · gap` / `[inferred]` / `[unverified]`) inherited.

## 1. Why this document exists

The audits found capabilities implemented 2–7× across screens: three divergent Freeze
semantics, four run forms over one endpoint, two secret-bearing LLM config forms, two clean-room
creation dialogs, three truth claims about what backend exists. Building from that would produce
exactly the "two Freeze buttons with different semantics" failure class. This document gives every
duplicated capability **one owner**, defines what the other screens show instead, and fixes every
factual contradiction before the RFP cites the specs.

## 2. Single-owner capability map (merged from Audits A–D)

Rule: one owner screen per capability. Non-owners show a **read-only view or deep link** to the
owner — never a second control with its own state machine. Shared components are named once and
used by all.

| # | Capability | OWNER | Non-owners become | Closes the risk of |
|---|---|---|---|---|
| O-01 | Global Freeze / Lift (tenant) | **01** (semantics + `frozen-before/after` receipts + the missing global-freeze transaction, gap G4) | 00 palette `⌘⇧F` + 18 danger zone + 20 kill switch = launchers of ONE command id, one confirm phrase `FREEZE <tenant-id>`; 24 read-only frozen pill | 3 divergent freeze semantics in an emergency |
| O-02 | Per-agent suspend/kill lifecycle | **07** (state machine + `POST /capsules/{id}/suspend`) | 01/24 = same action (one receipt id) or deep link | same endpoint behind 3 racing buttons |
| O-03 | Agent activation decision | **07** (J3 ends at human activation approval) | 08 = gate EVIDENCE only (never the decision); 01 = status badge | perceived gate bypass |
| O-04 | Eval gate truth (CRUCIBLE) | **08** (runs, `EvalOutcome`, `not-evaluated` fail-closed) | 07/01/26 consume verdicts | two evaluators disagreeing per agent |
| O-05 | Session replay / forensics | **01** (context window, snapshots, redaction, evidence pack) | 07 = session list + "Open in Mission Control" | two redaction code paths |
| O-06 | Tool-call / policy trace row | **24** (per-call row: verdict, on-behalf-of, tokens/cost, receipt link) — **one shared read-only component** (to be specified; missing today) | 00/01/07 embed it | 3 trace renderers with 3 field sets |
| O-07 | Spend measurement (agent/LLM dim.) | **24** spend ledger | 01/00 KPIs read 24; 12 spends-charts consume 24 | "three truths about spend" (tokens/day vs USD/month) |
| O-08 | Spend measurement (compute dim.) + cost attribution | **20** | 26 endpoint cost = slice of 20; 19/04 render `unavailable` per N-02 | 3 client-side cost composers |
| O-09 | Budgets / alarms / quotas policy | **12** (alarms + thresholds + tier) | 20 never sets cost-caps (already stated); 24 enforces per-agent limits from 12's policy | G8 built 2–3× |
| O-10 | Quota-tier write | **12** (`POST /governance/quotas/set-tier`) | 09 = read-only tab; 18 = default quota rows only | two writers on one endpoint |
| O-11 | Approvals queue + decision verbs | **14** (sole queue; `Approve`/`Reject`/`Amend`) | 16/17 inline chips → read-only `pending` + deep link; 00 rail = in-context view of the SAME item id | double-decision race |
| O-12 | `Amend` semantics | **14** — composite = reject-with-reason + re-request (one receipt pair), as 03 already describes | 02/04/05/19 offer the same composite | an Amend with no backend |
| O-13 | Receipts ledger + undo | **15** (forward-only; undo = inverse receipt; no undo tool ever) | 12/18/16/17 expose Undo *handles* that emit 15's contract | private undo breaking the parent-receipt chain |
| O-14 | Audit log explorer | **09-02** | 15 renders receipt-diff/undo on the same feed; 12/17 deep links only | two full renderers of `/admin/audit` |
| O-15 | Evidence-pack export (J5) | **15** (receipt + policy trace + lineage subgraph) | 09's three sub-screens = request entry points | 4 export specs, 1 gap |
| O-16 | Policy authoring / ABAC builder | **09** | 13 = verdict-only ("why can't X see this"); 14 rule-promotion writes 09's artifact | two builders over one CRUD |
| O-17 | Access verdict ("why can't X") | **13.4** | 09/15 link | verdict vs audit conflation |
| O-18 | LLM provider/model/keys config (D-02 home) | **18** — the ONE write surface and secret custodian (incl. `Test provider`) | 12 = read-only routing metrics + prices + cost ops | two secret-bearing forms; "single place" claim true again |
| O-19 | Feature flags | **18** | 12 read-only + link | two toggles, two permission verbs |
| O-20 | Role taxonomy | **17** canonical five (Admin · Operator · Analyst · Viewer · Service-account) + `role = System` platform tier; one `[inferred]` mapping table to Keycloak realm roles | 09/12/13/15/16/18 matrices reference the canonical set | every permission matrix ambiguous |
| O-21 | Session lifecycle (human/console) | **13.2** (scoped mint/end) | 16 revoke-own; 17 suspend cascade; 09-02 read-only | 3 revocation paths |
| O-22 | API keys (type split — state it) | personal = **16** · integration/sensor = **12** · platform = **18**; one step-up rule for rotation (required everywhere) | 13 states the invariant only | inconsistent step-up rules |
| O-23 | Scheduler / cron + runner gap | **19** (sole gap authority + `ScrapeSchedule` semantics) | 02/05/27/06e = schedule summaries + the SAME gap string linking 19 | 3 writers on `ScrapeSchedule`; two "next-fire" renderings |
| O-24 | Expectations / checks object | **22** (expectation + incident lifecycle) | 05-4 consumes as build gates; 02 "Run checks" = 22 rule instances; 10 routes breaches | 2 engines, 2 vocabularies (WARN/FAIL vs PASS/FAIL/STALE/DROP) |
| O-25 | Freshness signal | **22** (the expectation) | 10 alert rule routes its breach only | two freshness truth sources |
| O-26 | Notification-ack vs incident-ack | **10** = notification ack (agent may ack OWN notifications) · **22** = incident ack/close (human-only) | spec both names in both files | "agent never acks" vs "agent acks own" contradiction |
| O-27 | Detection → incident link | **22** creates incidents from ANY detector (10 rules · 02 drift · 05 failures) | detectors deep-link the incident | 4 detection surfaces converging ungoverned |
| O-28 | Run record / replay semantics | **05-2** (snapshot-pinned `/v1/versioning/runs`) | 19 `Re-run` wording aligned to pin semantics; 02/10 deep link | two replay semantics (pinned vs "reuse failed inputs") |
| O-29 | Drift/remediation card | ONE shared component (agent root-cause → plan → human approve → receipt) | 02 = connector-schema drift instance; 05 = run/data drift instance | 2 remediation engines, 2 receipt types |
| O-30 | Lineage graph | **09** (`/v1/lineage/{urn}`) | 02/04/05/22 render one shared blast-radius panel | 4 blast-radius renderers with 4 scopes |
| O-31 | Governed outbound export | **21** (masking + expiry + usage audit is the platform export contract; the shared executor is `spec-only · gap` and named once) | 03/11/25/30/31/32 exporters route through it; scraper evidence surface = **06e** | data export without masking/expiry/audit |
| O-32 | Install / capsule grant-request flow | **21 dialog over 07's flow** (live anchor `POST /capsules/install`) | 06f = catalog view rendering 21's dialog | two install buttons, two approval queues |
| O-33 | Clean-room creation | **31** exclusive | 21 = read-only guarantee card + deep link | two room stores, two k-anon defaults |
| O-34 | Credential lifecycle UI (type split) | connector secrets bind = **02** (human types the secret) · app service-principals/OIDC/rotation = **28** · policy = **09 §6** | every other screen: NO credential surface | second rotation owner |
| O-35 | Run form (scraper) | **06** canonical (`06 §5`); 06a/06b/06e embed the one shared component | — | 4 divergent forms over one `POST /templates/{id}/run` |
| O-36 | Validation run-gate (scraper) | **06d** (route shared; semantics spec'd once) | 06/06b/06c cite 06d | contradictory fail-closed rules |
| O-37 | Workflow persistence/export (scraper) | **06d** (authoring) | 06/06b read-only | two "Save" semantics = data-loss illusion |
| O-38 | Template catalog + publish | **06b** | others deep-link "Use template → 06b" | two publish queues |
| O-39 | Notebook cells/versions · dashboard artifact · saved queries | **32** cells · **11** dashboard + publish gate · **03** saved queries | 32→11 one-directional convert link | second cell layer or second dashboard builder |
| O-40 | Document parse/extraction/gold labels | **25** | 29/30 cite (doc id + receipt) only | 3 parsers, 3 PII treatments |
| O-41 | Search/doc indexing truth | **03** (live `apps/search` semantic + index) + **27** (retrieval/RAG/AI-functions, `spec-only · gap`) — one truth statement, §4 | 02 `Index Document` defers to 03 | doc-truth contradiction (found, §4) |
| O-42 | Fleet/agent inventory | **07** (definitions + lifecycle truth) | 01 = runtime view; 24 = policy-class view | 3 agent lists, 3 column sets |
| O-43 | Multi-approver display | **14's rule is law**: NOT functional today → never displayed as functional | 12/09 remove "awaiting co-approval" displays until the API ships | false trust signal |
| O-44 | Fail-closed degraded banner | ONE shell component (**00** strip) | screens supply copy only | 8 divergent renderings of one kernel state |
| O-45 | `unknown ≠ 0` / stale ≠ green | invariant **N-02** owned in `09 §8`; screens CITE, never restate | — | 6 paraphrases drifting |
| O-46 | Budget/spend denominators | ONE spend model: 12 policy · 24 agent/LLM · 20 compute · one shared definition doc `[to write]` | — | incompatible denominators |

## 3. HITL gate adjudications (LEAD decisions on the ambiguous gates)

REJECT-SELF law stands everywhere (AC-AG-003): agent never approves its own request; enforced
TWICE (affordance hidden from requester + service refusal with denial receipt). The audits found
gates whose OWNER was ambiguous or whose enforcement claims were inconsistent. Adjudications:

| # | Gate | Adjudication (LEAD) | Notes |
|---|---|---|---|
| G-01 | Global Freeze | Owner **01**; freeze authority = **tenant admin**; one confirm phrase `FREEZE <tenant-id>` everywhere (18's generic phrase is replaced) | 18 `role = System` claim demoted: System role governs CONFIG, not emergency freeze |
| G-02 | Per-agent suspend | Owner **07**; 01/24 buttons invoke the same command id | 01's incident context keeps the button |
| G-03 | Activation | Decision **07**; evidence **08**. 08's "activation stays pending-approval" line shall be reworded to "routes to 07" | closes 07↔08 contradiction |
| G-04 | Multi-approver | NOT functional (`required_approvers_count` = 1 enforced, 14 gap b) → all "awaiting co-approval" UI removed until the API enforces >1 | 12/09 edits |
| G-05 | `Amend` | 14 owns; composite = reject-with-reason + re-request (two receipts) | removes "no amend endpoint" limbo |
| G-06 | Scoped-session mint | **Human-bound, period.** 13 §2.1 "proposed on the agent lane" reworded: an agent may REQUEST a scoped session (approval item), never activate | resolves 13 self-contradiction |
| G-07 | Operator approving invites (17) | Operator may approve invites ONLY when the invite carries no derived role grants (pure membership); anything role-bearing escalates to Admin | new 17 row |
| G-08 | Judge pin (18) | The decision is an 18 config write under `role = System` with its own receipt (already "separate receipted decision") — NOT a 14 item (it is config, not an agent request) | keeps "agent may not choose its judge" |
| G-09 | DSR reply send (09-04) | Owner 09-04; routes through 14 as `data_export`-class item (reply package contains data) | fills the missing queue type |
| G-10 | 04-5 promote REJECT-SELF | The API-side requester≠approver guard ("not shipped") becomes a REQUIRED implementation item (same class as 14 gap a); until it ships the promote affordance stays human-only anyway | all specs shall claim "double enforcement REQUIRED at implementation", never "done" |
| G-11 | 04-4 auto-allow policy | Auto-allow may skip the plan gate ONLY for tool calls matching a human-authored 14-rule; the rule write itself is human-only and receipted | states the bypass law explicitly |
| G-12 | 03 run gate | Buffer restatement law is THE gate: the human runs or approves the exact buffer text; policy `approval_required` adds a 14 item for that same text | two mechanisms, one law |
| G-13 | Alert-ack vs incident-ack | 10: agent may ack OWN notifications; 22: incident ack/close/sign = human-only | both texts updated |
| G-14 | Budget alarm mute | Mute = human-only (12); agents may REQUEST (14 item, `policy_change`) | "may not silence" restated as one verb |
| G-15 | Undo authority | Undo decision = human per 15's matrix, gated by verifiable policy trace (AC-15-007); "any" in 15's permission row replaced by the canonical role set (O-20) | closes 09-vs-17 role gap |
| G-16 | Freeze authority role | Tenant admin (O-01/G-01) — one role name from the canonical taxonomy | 12/20 texts aligned |

## 4. Doc-truth fixes required (factual contradictions — code-checked 2026-12-16)

| # | Contradiction | Code truth | Fix |
|---|---|---|---|
| T-01 | 08 says `/ml` + `/features` live; 26 banner says "no model-registry/serving route is mounted" and proposes duplicate `/v1/models` | `api.add_router("/ml", …)` `("/features", …)` `apps/core/api.py:80,91` — **live** | 26 re-binds to `/ml` + `/features`; drop duplicate route proposals; adopt 26's typed-confirm deploy gate as THE gate (08 aligned) |
| T-02 | 03 claims live semantic search; 27 claims "no vector engine exists in the repo" | `apps/search/api.py` live: `POST …/query` (`SemanticSearchResult`) + `…/index` (`apps/core/api.py:70`) | 27 reworded: search/indexing IS live (03/27 O-41); what is `spec-only · gap` is the managed vector-index/RAG/AI-functions plane |
| T-03 | 19 runs table shows a `cron`-triggered run while AC-19-004 says next-fire `—` and firing is API/CI only | scheduler storage-only (verified inventory) | 19 mock row reworded to `api`/`manual` trigger (same width); no affordance anywhere may imply a cron fires |
| T-04 | Multi-approver displayed in 12/09 while 14 says "must never be displayed" | `required_approvers_count` = 1 enforced (14 gap b) | per G-04 |
| T-05 | 14 gap a: `ApprovalService.approve` does not compare `requester_id` vs `approver_id` | `apps/approvals/services.py:109-166` | REQUIRED implementation item (class G-10); specs stop claiming "enforced API-side" as current fact |
| T-06 | 14 queue enum = 4 types (`action_execution`, `model_deployment`, `policy_change`, `data_export`; `apps/approvals/models.py:25-30`) but 8 screens route unmatched items | model verified | Extend the enum (§5) — new types are `spec-only · gap` until the model ships them |
| T-07 | Tool-list drift: 13 marks `voyant.ontology.types.create`/`objects.batch_create` approval-required; 14 omits them | not code-checked (gateway catalog dynamic) | Pin the catalog at implementation from `GET /mcp-gateway/tools/list` (flagged 24); one approval-required table owned by **14** |

## 5. `request_type` enum extension (for T-06) — `spec-only · gap` until shipped

Existing (live): `action_execution` · `model_deployment` · `policy_change` · `data_export`.
New types the queue SHALL accept (each mapped from the screens that route them):

| New `request_type` | Routed from |
|---|---|
| `grant_change` | 07 grants · 09/13 grants · 06f/21 installs |
| `connector_credential` | 02 credential bind · 10 HMAC |
| `schedule_registration` | 19/06c/06e unattended firing |
| `identity_merge` | 30 merge approve |
| `data_release` | 31 output release · 25 gold-label/schema |
| `training_run` | 26 training start |
| `config_change` | 18 config drafts · 12 tier/quota |
| `user_admin` | 17 invites/role changes |
| `session_mint` | 13 scoped-session activation (G-06) |

Interim rule until the model ships these: unmatched items render `action_execution` + a visible
`tipo pendiente` honesty chip — never silently mis-typed.

## 6. Spec-edit worklist (implementation of this adjudication — docs only)

| File | Edits (from §2/§3/§4) |
|---|---|
| `26-models-serving.md` | T-01 rebind; deploy gate becomes the canonical one |
| `27-retrieval-ai-functions.md` | T-02 reword (O-41) |
| `19-workflows-scheduler.md` | T-03 (mock row + no-firing-affordance law) |
| `12-admin-settings.md` | G-04 remove co-approval display · O-10 owner · O-18 read-only rebind · O-09 owner |
| `09-governance-lineage.md` | O-10 read-only tab · G-04 · G-09 queue type · O-14/15 deep links |
| `14-approvals-inbox.md` | §5 enum extension · G-05 Amend composite · T-05 required-fix restated · O-12 |
| `13-auth-permissions.md` | G-06 reword · O-16 verdict-only · O-20 taxonomy |
| `17-users-roles.md` | G-07 Operator rule · O-20 canonical roles |
| `18-system-settings.md` | G-01 phrase · G-08 stated · O-18 sole write surface · O-22 |
| `01-mission-control.md` | O-01/05 owner · G-01 |
| `00-shell-navigation.md` | O-01 launcher (one command id) · O-44 banner component |
| `07-agents-mcp-capsules.md` | O-02/03/42 owner · remove "global kill" row |
| `08-ml-evals.md` | G-03 reword · gate evidence-only |
| `24-agent-ops.md` | O-06 component spec · O-07 owner · freeze pill read-only |
| `20-compute-runtime.md` | O-08 owner · O-01 launcher · G-16 |
| `02-sources-jobs.md` | O-23/24/29/34 instance roles |
| `05-pipelines-versioning.md` | O-28/29/24 consumer roles |
| `10-streaming-alerting.md` | O-25/26/27 detector role · G-13 |
| `22-monitoring-data-quality.md` | O-24/25/26/27 owner restated |
| `03-sql-search.md` | G-12 · O-31/39/41 |
| `04-ontology.md` | G-10/G-11 · O-29/30 |
| `15-receipts-ledger.md` | O-13/15 owner · G-15 |
| `16-profile-account.md` | O-11 read-only chips · O-22 personal keys |
| `11-workspaces-dashboards.md` | O-31/39 roles |
| `21-data-sharing-marketplace.md` | O-31/32/33 roles (31 exclusive creation) |
| `06*-suite (7 files)` | O-35/36/37/38 shared-component refs · O-23 link 19 · O-31 export via 06e/21 |
| `25-document-intelligence.md` | O-40 owner · `data_release` queue type |
| `28-app-studio.md` | O-34 app-credential owner |
| `29-security-ops.md` | O-27 consumer · O-40 cites only |
| `30-customer-data-platform.md` | `identity_merge` queue type · O-40 cites |
| `31-clean-rooms.md` | O-33 owner · `data_release` |
| `32-notebooks.md` | O-39 roles · O-31 export routing |

## 7. Change control

- PLAN-CC style: any vetoed or revised adjudication is appended to §8 (append-only changelog) and
  to `docs/plans/a2a/LEDGER.md`; the owning spec edits follow the revision, never precede it.
- Competitive-study deltas (CR1–CR7, in flight) land as §9 additions; they may add capabilities
  but SHALL NOT silently re-own a row of §2.

## 8. Changelog

- 2026-12-16 · v1 · created from Audits A–D (all 39 specs read) + code truth checks (T-01/02/05/06
  verified against `apps/core/api.py`, `apps/search/api.py`, `apps/approvals/models.py`,
  `apps/approvals/services.py`). 46 ownership rows · 16 gate adjudications · 7 doc-truth fixes ·
  9 new queue types proposed.
