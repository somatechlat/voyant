# RFP-S15 — Receipts & Undo Ledger

**Chapter ID:** RFP-S15 · 2026-12-16 · **Status:** `draft · pending user approval gate` (RFP-00 §7)
**Bound spec (normative annex):** `docs/design/screens/15-receipts-ledger.md`
**Bound mockup (visual contract):** `docs/design/mockups/15-receipts-ledger.html`
**Pillar:** RFP-SCOPE §1 · Pillar 1 — Trust core (receipts ledger · audit→undo forensic chain)
**PKG/M milestone:** RFP-00 §5 · M1 — PKG-G governance core (13 · 14 · 15 · 09)
**Compliance:** ISO/IEC/IEEE 29148:2018 (shall-style · verifiable · traceable) · annex: ISO 9241-11/210 · ISO/IEC 25010:2023 · WCAG 2.2 AA
**Laws binding this chapter:** VOY-EXC-LAW-01 (features copied, CODE never) · VOY-UIUX-D-01 dual-drive · VOY-UIUX-D-02 zero model-brand strings · fail-closed · receipts-or-it-did-not-happen (undo = inverse receipt, the original is never edited or deleted; no undo tool ever) · honesty markers permanent (RFP-NF-012)

---

## §1 Scope binding

**Owns (adjudication `research/2026-12-16-overlap-adjudication.md`):**

- **O-13 — receipts ledger + undo.** Sole owner of the forward-only receipt book and the undo
  contract: undo = INVERSE RECEIPT referencing its parent; the original is never edited or deleted;
  **no undo tool exists in the gateway catalog and none may ever be added**. Non-owners (12 · 18 ·
  16 · 17) expose Undo **handles** that emit this screen's contract — never a private revert path.
- **O-15 — evidence-pack export (J5).** Sole owner of the evidence pack (receipt + verbatim policy
  trace + lineage subgraph); the export itself lands as a receipt. 09's three sub-screens are
  **request entry points** (deep links), not second exporters.
- **G-15 — undo authority.** Human-only, per the canonical role set (O-20) and gated by a verifiable
  policy trace (AC-15-007) — see §3.

**Deep-links instead of owning (never a second state machine):** O-14 audit-log explorer is owned by
**09-02** — this screen renders receipt-diff/undo on the same feed only; O-11/O-12 decision verbs and
`Amend` composite are owned by **14** — `Force with approval` / `Amend instead` are entry points into
14's single queue; O-05 session replay / forensics is owned by **01**; O-28 run/replay semantics are
owned by **05-2**; O-45 (`unknown ≠ 0`, `stale ≠ green`) is invariant N-02 owned in `09 §8` — cited,
never restated.

**Live spine (annex §10, verified 2026-12-15):** `GET /v1/admin/audit` live · `GET /v1/lineage/{urn}/graph`
live · `POST /v1/versioning/snapshots/{content_hash}/verify` live · `ActionExecutor.undo`
(`apps/ontology/action_executor.py:356`) engine live but **no HTTP route and no MCP tool** exposes it.

## §2 Functional requirements

| RFP ID | Obligation (shall) | VOY-* | AC-* | Mockup element | Competitive evidence |
|---|---|---|---|---|---|
| RFP-S15-001 | The filter rail shall map agent / tenant / object / action / outcome 1:1 to `GET /v1/admin/audit` params (action, actor, resource_type, tenant_id) and reflect them in the deep-link URL | VOY-UIUX-F-15-01 | AC-15-009 | 15 · C · filter chips (`agent: svc-ingest` · `tenant: acme-prod` · `object: orders` · `action: execute` · `outcome: all` · `Reset`) | v-01 · palantir-foundry-core — Audit Explorer filter sidebar + query-param deep links (match row, annex §11) |
| RFP-S15-002 | Opening a timeline row shall render the receipt drawer with before/after values, the verbatim policy decision and the lineage edge (or an explicit "not recorded" chip per artifact) — never a bare action string | VOY-UIUX-F-15-02 | AC-15-001 | 15 · D · `Global timeline` row `r-8842` + E · `Receipt detail · r-8842 (drawer 400px)` (`Before → after` · `Policy decision · lineage edge`) | CR2 — Palantir Action Log stores PKs only and Databricks audit carries no before/after; register §1.1 receipts+undo row |
| RFP-S15-003 | `Undo single` shall be offered only when the action is undoable and `undo_rules` cover the changed fields, and on confirm shall write an inverse receipt referencing the parent while flipping the execution to `undone` exactly once | VOY-UIUX-F-15-03 | AC-15-003, AC-15-004 | 15 · D · `[Undo single (u)]` + inverse-preview popover (`el inverso primero, confirmación después`) | register §1.1 — undo = INVERSE RECEIPT; CR2 · CR3 · CR7 ("zero of 10 studied surfaces show a receipt ledger") |
| RFP-S15-004 | `Undo cascade` shall preview every dependent later receipt oldest-first with its per-step inverse, require typed confirmation (`UNDO <n> STEPS`), and emit one receipt per chained inverse | VOY-UIUX-F-15-04 | AC-15-005 | 15 · D/E · `[Undo cascade (c)]` · `Undo & cascade` | v-01 — Action types undo/revert + action log (`08 §2`); register §1.1 (no studied vendor chains inverse receipts) |
| RFP-S15-005 | On a later-edit collision the `Amend instead` path shall execute 14's composite (reject-with-reason + re-request, one receipt pair) and never overwrite the colliding fields behind the user's back | VOY-UIUX-F-15-05 | AC-15-006 | 15 · J · conflict banner `undo blocked — conflict` · `[Amend instead (a)]` | CR2 — Palantir Approvals decline-reason + re-request loop (match); adjudication G-05/O-12 |
| RFP-S15-006 | `Force with approval` shall queue the destructive-class decision to the 14 queue as a typed-confirmation item and freeze the target receipt from undo while the item is pending | VOY-UIUX-F-15-06 | AC-15-006 (nearest — annex binds no dedicated AC; flagged) | 15 · J · `[Force w/ approval]` · `[shield_person Force w/ approval]` | CR5 — human-only typed-confirm + REJECT-SELF decision class; CR2 — persisted decision log (match) |
| RFP-S15-007 | `Export` shall produce the J5 evidence pack (receipts + verbatim policy traces + lineage subgraph) and the export shall itself land as a receipt | VOY-UIUX-F-15-07 | AC-15-010 | 15 · E · `[Export (e)]` · `[inventory_2 Export (e)]` | v-01 — receipts/audit evidence packs (Action Log + Audit Explorer depth); annex P1 · v-02 (`our 14 / 15 / 29 have NO Palantir equivalent`) |
| RFP-S15-008 | The drawer's lineage edge shall deep-link the live lineage graph (`GET /v1/lineage/{urn}/graph`) for the receipt's resource | VOY-UIUX-F-15-08 | — (no AC bound in annex; flagged) | 15 · E · `[Open lineage graph]` · `[schema Open lineage graph]` | register §4.2 #4 — column-level lineage + permission-filtered audit views (Databricks + Palantir) |
| RFP-S15-009 | `Verify integrity` shall verify snapshot-backed receipts via `POST /v1/versioning/snapshots/{content_hash}/verify` and render the verdict, never an assumed pass | VOY-UIUX-F-15-09 | — (no AC bound in annex; flagged) | 15 · E · `[verified Verify integrity]` | v-01 — Dataset History / Time Travel SIMPLIFY (`08 §2/#5`): snapshot verify instead of a full Time Travel UI |
| RFP-S15-010 | The outcome filter `reverted` shall narrow the timeline over `ActionExecution.status == undone` once exposed, and render `unavailable` until it is | VOY-UIUX-F-15-10 | AC-15-009 (nearest — covers the filter rail) | 15 · C · `outcome: all` chip → `reverted` | v-01 — Audit Explorer facets + outcome filtering (`08 §7`) |
| RFP-S15-011 | Every facet (actor, action, resource, outcome) shall offer explicit `any-of` / `includes` / `is-not` operators as rendered controls — never hidden gestures — and every facet query shall be meta-audited (`audit.query`) | VOY-UIUX-F-15-11 | AC-15-011 | 15 · C · facet operator menu on each chip | v-01 — Audit Explorer right-click include/exclude parity (annex §11 match row) |
| RFP-S15-012 | Category pills (actor class · action class · receipt type · outcome) shall narrow the timeline and render as removable chips above the feed | VOY-UIUX-F-15-12 | AC-15-011 | 15 · C · category pill row (removable chips) | v-01 — Audit Explorer category pills (`08 §7`) |
| RFP-S15-013 | A Sessions tab shall group the SAME feed by session id, read-only — no second renderer and no second data source | VOY-UIUX-F-15-13 | AC-15-011 | 15 · tabs · `Timeline` / `By agent` / `Conflicts` → Sessions tab | v-01 — Audit Explorer sessions tab (`08 §7`) |

## §3 HITL gates

| G-row | Gate | Human-only verb | REJECT-SELF site | Queue type |
|---|---|---|---|---|
| G-15 | Undo authority is human-only and granted per the annex §8 matrix over the canonical roles (O-20): Admin any receipt · Operator own agents' receipts (cascade **preview** only — confirm = Admin) · Analyst/Viewer never · `role = System` never · agents never. Every undo is gated by a verifiable policy trace (AC-15-007): unresolvable trace ⇒ undo disabled fail-closed | `Undo single (u)` · `Undo cascade (c)` typed confirm (`UNDO <n> STEPS`) — labeled `solo humano` inside the affordance | `Force with approval` item in 14: the requesting agent principal never sees `Approve` (AC-AG-003, enforced twice — affordance hidden incl. keyboard shortcut + service DENY with denial receipt) | `action_execution` (live enum) for the destructive-class item in 14; until the enum extension ships, unmatched classes render `action_execution` + visible `tipo pendiente` chip (T-06 interim rule) |
| AC-AG-003 (standing) | No self-approval anywhere on this screen's decision paths | `Force with approval` confirm · cascade confirm | Approve hidden for the requester + denial receipt (`users.reject_self_blocked`-class telemetry) | as above |
| O-13 (standing) | Undo exists ONLY in the human lane — the gateway catalog holds no undo tool and none may ever be added; inverse *execution* may only run under an approved human plan | all undo confirms | agent "manual inverse to fake an undo" is a forbidden move (service DENY + denial receipt) | `action_execution` (approved-plan path only) |

## §4 Dual-drive + honesty obligations

| # | Obligation | Agent lane | Human lane | Marker / citation |
|---|---|---|---|---|
| 1 | Both lanes shall write the identical receipt shape into ONE forward-only ledger | creates receipts via `voyant.ontology.actions.execute` (records `ActionExecution` + `previous_values`), `voyant.ontology.objects.update`, `voyant.ontology.links.create|delete`, `voyant.ontology.objects.batch_create` | tool-sheet governed actions — same artifact schema | VOY-UIUX-D-01 · AC-15-001 |
| 2 | Undo is `solo humano`: labeled inside the affordance and enforced twice (affordance hidden from agent + service DENY with denial receipt) | **never invokes undo**; explains its own receipts; reverts feed `/evals` + charter revision | undo single/cascade/force after inverse preview | O-13 · G-15 · `no undo tool ever` |
| 3 | `Undo single` HTTP/MCP surface | may not call it | UI is `spec-only` until a route ships | `spec-only` — engine live (`apps/ontology/action_executor.py:356`) but no route/tool (gap a) |
| 4 | Cascade + inverse-receipt reference chain | — | contract, not shipped | `spec-only · gap` — no cascade logic, nothing links an inverse to its parent (gap b) |
| 5 | Conflict-blocked undo (`AC-15-006`) | — | blocked banner + Amend/Force exits | REQUIRED hardening, **not shipped** — `_undo_field_revert` restores `previous_values` blindly (gap c) |
| 6 | Composed receipts list/detail | — | reads composition over `GET /admin/audit` | `spec-only · gap` — no receipts API; `details` payload is per-writer free-form (gap d) |
| 7 | Meta-audited ledger searches (`audit.query`) | read tools explain searches | facet/search queries self-log | parity-forward — Palantir ships self-logged searches, we do not yet (gap e; AC-15-008/AC-15-011) |
| 8 | Self-approval guard on 14 items this screen queues | never approved by requester | decider ≠ requester | T-05 — API guard **REQUIRED fix**, never claimed "enforced API-side" (gap f cross-ref) |
| 9 | Honest rendering of missing artifacts | never fabricates a diff or edge | same | `no before/after recorded` chip · `no lineage edge recorded` chip · `policy store unavailable` on the trace panel · freshness note (`receipts up to 09:30Z`) |

## §5 Non-functional rows (IDs continue the chapter sequence)

| RFP ID | Non-functional obligation (shall) | Binding / evidence |
|---|---|---|
| RFP-S15-014 | Policy-store outage shall disable undo on affected receipts with `policy store unavailable` while the ledger stays readable — you may not invert an authorization you cannot verify | AC-15-007 · RFP-NF-001 (fail-closed) · annex §6 degraded |
| RFP-S15-015 | The timeline shall be forward-only for every principal, including `role = System`: no edit, no delete affordance anywhere; destructive deletes keep receipts | RFP-NF-002 · AC-15-002 · annex §8 ("nobody — receipts are immutable") |
| RFP-S15-016 | Every ledger read shall pass the `get_tenant_id` binding; cross-tenant receipts shall be unreachable (403), not merely hidden | annex §8 tenant scoping · RFP-NF-008 |
| RFP-S15-017 | Permission-filtered ledger views shall never leak the existence of unauthorized receipts; 403 renders the hard reason card, never an empty timeline | RFP-NF-008 · annex §6 denied |
| RFP-S15-018 | Every ledger console action shall have a CLI verb and an agent (MCP) verb — except undo, which is `solo humano` (D-01) and whose inverse execution runs only under an approved human plan | RFP-NF-009 · O-13 |
| RFP-S15-019 | The screen shall meet WCAG 2.2 AA: diff −/＋/~ glyphs paired with words, conflict banner `role=alert` receiving focus, keyboard-only undo completion, live region announcing "receipt … undone; inverse receipt … written" | RFP-NF-006 · annex §13 |

## §6 Out of scope / owned elsewhere (O-row deep links)

| Capability | Owner (deep link) | This chapter shows |
|---|---|---|
| Audit log explorer (full renderer of `/admin/audit`) | 09-02 (O-14) | receipt-diff/undo on the SAME feed + deep link — never a second full renderer |
| Approve / Reject / Amend decision verbs | 14 (O-11 · O-12 · G-05) | `Force with approval` / `Amend instead` entry points emitting 14's composite (two receipts) |
| Session replay / forensics / redaction | 01 (O-05) | deep link from receipt context |
| Run record / replay semantics (snapshot-pinned) | 05-2 (O-28) | run receipts only; replay semantics quoted from 05-2 |
| Tool-call / policy trace row component | 24 (O-06) | embedded read-only component |
| Spend measurement (agent/LLM · compute) | 24 (O-07) · 20 (O-08) | cost fields render from those feeds or `unavailable` |
| `unknown ≠ 0` / `stale ≠ green` invariant | 09 §8 (O-45, N-02) | cited, never restated |

## §7 Traceability completeness

Programmatic count of the annex's screen-requirement IDs —
`grep -oE 'VOY-UIUX-F-15-[0-9]+' docs/design/screens/15-receipts-ledger.md | sort -u | wc -l` → **13**.
**All 13 covered (VOY-UIUX-F-15-01 … VOY-UIUX-F-15-13; zero uncovered)** — rows RFP-S15-001…013 map
1:1 in order. The annex's remaining `VOY-*` tokens are cross-references (VOY-UIUX-D-01 dual-drive law ·
VOY-DESIGN-08/10 parent docs · the `VOY-UIUX-F-15-` scheme header), not screen requirement IDs.
AC bindings: the annex AC table binds AC-15-001…011; AC-15-002/007/008 bind external acceptance tests
(`09` AC-AG-002/AC-AG-005, `08 §7`) and are carried by §3/§4/§5 rows; F-15-06/08/09/10 have no
dedicated AC in the annex — flagged in the REPORT (rows cite the nearest AC or `—`, never invented).
