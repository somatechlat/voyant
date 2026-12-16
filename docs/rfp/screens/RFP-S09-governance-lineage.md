# RFP-S09 — Governance, Audit & Lineage Console

**Chapter ID:** VOYANT-RFP-S09-2026-12-16 · `RFP-S09-001…-029`
**Bound spec (normative annex, detail of record):** `docs/design/screens/09-governance-lineage.md` — VOY-UIUX-F-09-01…-07 · AC-09-001…-023
**Bound mockup (visual contract):** `docs/design/mockups/09-governance-lineage.html` (Spanish UI canonical)
**Pillar (RFP-SCOPE §1):** Pillar 1 — Trust core (AEGIS fail-closed + lane-aware policy class, lineage incl. column-level, DSR statutory clocks) · Pillar 6 — Governance & admin (Audit-Explorer-class facets)
**PKG/M milestone (RFP-00 §5):** M1 · PKG-G governance core (screens 13 · 14 · 15 · 09 — "approvals + receipts + AEGIS + REJECT-SELF live")

Normative parents: `2026-12-16-RFP-00-MASTER.md` §1–§4 (laws, conventions) · `2026-12-16-overlap-adjudication.md` (ownership/gate rulings) · `2026-12-16-exceeds-register.md` (evidence) · `2026-12-16-RFP-SCOPE-APPROVED.md` (pillars). Where this chapter and the annex state the same obligation, the IDs agree; the annex carries the full text (state matrices, button registers, agent contracts, API bindings) and this chapter carries the verifiable shall-row.

---

## §1 Scope binding (what screen 09 owns per adjudication; what it deep-links instead)

**Owns (single-owner rows, adjudication §2):**
- **O-16 — Policy authoring / ABAC builder.** The policy lattice and the AEGIS layer editors (RLS, column masks, cell security, classifications, ABAC) are authored HERE and nowhere else. Screen 13.4 is verdict-only ("why can't X see this"); screen 14's pattern→rule promotion writes *this hub's* policy artifact (14 never authors policy).
- **Lane-aware AEGIS policy class** (register §4.1 adoption: Snowflake `IS_AGENT_ACTIVATED` pattern) — VOY-UIUX-F-09-06 / AC-09-022: every policy decision input carries the execution lane (human vs agent), so one policy may allow a human and deny, mask or escalate the same call from an agent.
- **O-30 — Lineage graph** (`/v1/lineage/{urn}`): the graph, traversal and impact console of record; 02/04/05/22 render ONE shared blast-radius panel referencing it (never a second renderer).
- **O-45 — N-02 invariant home** (`unknown ≠ 0` / stale ≠ green): owned at `09 §8`; every other screen CITES it (see §4).
- **O-14 (read role) — Audit Explorer list** (`/admin/audit` list + filters live); receipt-diff/undo rendering on the same feed is screen **15**'s (deep link, never a second renderer).
- Auto-classification scan (VOY-UIUX-F-09-07 / AC-09-023) — the must-match classification scan → tags → policy loop, bound to this hub's classifications.

**Deep-links instead of owning:**
- **O-10 quota-tier WRITE** → screen 12 (`POST /governance/quotas/set-tier`); 09's Quotas tab is read-only with `Edit tier` deep link.
- **O-15 evidence-pack export** → screen 15 (receipt + policy trace + lineage subgraph); F-09-02/03/05 export affordances are request entry points only (`spec-only` until 15's pack ships).
- **O-17 access verdict** ("why can't X") → screen 13.4; 09 links out.
- **O-21 session lifecycle** → screen 13.2 (scoped mint/end); 09-02 renders sessions read-only.
- **G-09 DSR reply send** → screen 14 as a `data_export`-class item (the reply package contains subject data); 09 drafts, 14 decides.
- **O-20 role taxonomy** → screen 17 (canonical five + `role = System`); 09's matrices reference it, never redefine it.
- **O-34 credential surfaces** — connector-secret bind = 02, app service-principals/OIDC/rotation = 28, policy frame = `09-AGENTIC-ADMIN §6`; **no credential surface on this screen** (secret material is human-only elsewhere).
- **O-31 governed outbound export** → screen 21 (masking + expiry + usage audit is 21's contract).

## §2 Functional requirements (traceability rows)

Evidence key — `CRn` = `research/competitive/CRn` · `V1…V4` = vendor deep-dives in `research/competitive/vendor/` · `register §x` = `research/2026-12-16-exceeds-register.md` · `register §4.2 #n` = nth row of that table (row-position citation) · `08 §8 #n` = Palantir benchmark must-clone row · `benchmark` = `research/leading-systems-benchmark.md`.

| RFP ID | Obligation (shall) | VOY-* | AC-* | Mockup element | Competitive evidence |
|---|---|---|---|---|---|
| RFP-S09-001 | The Policy lattice SHALL render exactly the policy rows the governance API returned — no client-invented rows — with layer, effect, level and coverage per row | VOY-UIUX-F-09-01 | AC-09-001 | 09 · Policy lattice — rows `pii-mask-01` … `classification-default` | `V1` Foundry OMA/policy-admin depth (`08 §7` #17); register §1.1 "Fail-closed default" (deny-overrides beats vendor RBAC degradation) |
| RFP-S09-002 | On policy-store outage the hub SHALL render the fail-closed degraded banner and DENY chips within one request and SHALL NOT render optimistic rows | VOY-UIUX-F-09-01 | AC-09-002 | 09 · legend/footer strip — "policy-store health OK · last eval 14:31:02 UTC · DENY 3 / 24h" | register §1.1 "Fail-closed default" (CR3 · CR5: both vendors degrade per RBAC); N-02 |
| RFP-S09-003 | Every policy/quota write SHALL produce a matching `/admin/audit` entry within one request, and the toast SHALL cite the audit action string | VOY-UIUX-F-09-01 | AC-09-003 | 09 · receipt line — "RECEIPT r-8852 · simulación ABAC · …" | register §1.1 "Receipts + forward-only undo" (CR7: zero of 10 studied surfaces show a receipt ledger) |
| RFP-S09-004 | `Simulate` SHALL return the engine verdict with the policy reference and the reason for one subject | VOY-UIUX-F-09-01 | AC-09-004 | 09 · Inspector — "Policy verdict trace" (`verdict: MASK · reason: jurisdiction(EC) ∧ ¬transfer`) | `08 §8` #17 check-access panel + access graph; CR2 |
| RFP-S09-005 | Quota tier SHALL render read-only in this hub with `Edit tier` deep link to screen 12; the write affordance and `POST /governance/quotas/set-tier` live only in 12 | VOY-UIUX-F-09-01 | AC-09-005 | 09 · Tools sheet — no tier write control; deep link `Edit tier` → 12 | adjudication O-10; register §4.2 #3 (budget enforcement — Databricks + MotherDuck) |
| RFP-S09-006 | Every audit row SHALL be a server-returned `AuditLogItem`; the UI SHALL add no derived truth claims | VOY-UIUX-F-09-02 | AC-09-006 | 09 · Audit explorer — rows `r-8851`…`r-8848` (Time · Actor · Action · Resource · Outcome · Receipt) | `V1` Audit Explorer facets (`08 §7` #18); CR2 |
| RFP-S09-007 | Audit filters SHALL map exactly to the five live query params (action · actor · resource_type · tenant_id · limit); unknown params SHALL NOT be sent | VOY-UIUX-F-09-02 | AC-09-007 | 09 · Audit explorer filter row | `V1` Audit Explorer filter sidebar (100 rows/page parity) |
| RFP-S09-008 | An empty audit result SHALL always render the freshness note ("log ingested up to …") | VOY-UIUX-F-09-02 | AC-09-008 | 09 · Audit explorer empty state + freshness note | `08 §7` "empty ≠ no activity" honesty row; N-02 cite |
| RFP-S09-009 | The audit detail drawer SHALL show raw JSON plus deep links that resolve to real routes | VOY-UIUX-F-09-02 | AC-09-009 | 09 · Inspector — "Audit evidence · sales_fact" | `V1` Audit Explorer detail drawer (spec parity depth) |
| RFP-S09-010 | Every rendered lineage node/edge SHALL map 1:1 to `/lineage/{urn}/graph` output; synthetic nodes are forbidden | VOY-UIUX-F-09-03 | AC-09-010 | 09 · Lineage canvas — nodes `raw:pg.orders` … `bi.exec_kpi` | register §4.2 #4 (column-level lineage — Databricks + Palantir); `08 §3` #6 |
| RFP-S09-011 | All 33 node-coloring modes SHALL be reachable from the color-by dropdown and each SHALL be announced non-visually | VOY-UIUX-F-09-03 | AC-09-011 | 09 · color-by selector — "33 modos de color" + kinds legend `●dataset ◆object ▲action ■app` | `08 §3` "30+ node-coloring modes" parity (Foundry Build status/Data Health/Permissions…); `V1` |
| RFP-S09-012 | The impact view SHALL show `summary` counts exactly as returned by `/lineage/{urn}/impact` | VOY-UIUX-F-09-03 | AC-09-012 | 09 · toolbar — "Impact: 3 roots → 2 terminals" | register §4.2 #4; `benchmark §2.2` "Lineage, impact-before-change — `partial`" |
| RFP-S09-013 | With the connector overlay down, the computed lineage graph SHALL still render with a degraded chip | VOY-UIUX-F-09-03 | AC-09-013 | 09 · Lineage canvas degraded chip | IOMETE pre-flight/plan-policy honesty (register §4.1); fail-closed law RFP-NF-001 |
| RFP-S09-014 | Erasure SHALL call only `POST /governance/gdpr/delete` and surface the real `workflow_id`; status polling SHALL read only `/governance/gdpr/status/{workflow_id}` | VOY-UIUX-F-09-04 | AC-09-014 | 09 · Sovereignty — DSR-0141 row "workflow wf-77c1 · 3/5 stores" | register §1.1 "Sovereignty + statutory DSR clocks" (CR7); `08 §9` gap register (no DSR product surface in Foundry) |
| RFP-S09-015 | No screen state SHALL claim "erased" before the workflow report/certificate returns | VOY-UIUX-F-09-04 | AC-09-015 | 09 · DSR-0140 row — "cert ✓" | CR7 ("market shows status tables, explicit downstream non-guarantees" — we ship per-store outcomes + certificate) |
| RFP-S09-016 | Agents SHALL NOT start erasure: the affordance is hidden from agent lanes and the API denies (double enforcement) | VOY-UIUX-F-09-04 | AC-09-016 | 09 · Tools sheet — `Exportar DSR` entry only; `Start erasure` human-only (DPO) | register §1.1 REJECT-SELF row (CR5: "no vendor hides the affordance or denies self-approval anywhere") |
| RFP-S09-017 | Every DSR state change SHALL appear in `/admin/audit` (accountability, GDPR Art. 5(2)) | VOY-UIUX-F-09-04 | AC-09-017 | 09 · Sovereignty footer — "todo cambio de estado escribe /admin/audit" | CR7 DSR statutory clocks + erasure receipts row |
| RFP-S09-018 | No figure SHALL render without either a resolvable source badge or an explicit `unsourced` label | VOY-UIUX-F-09-05 | AC-09-018 | 09 · Inspector evidence fields + "RECEIPT r-8852" (badge → record + query) | `V2` AIP citations subsystem (`08 §5`); our exceed: platform-wide sourcing contract, not a chatbot feature |
| RFP-S09-019 | Each provenance badge SHALL resolve to exactly one source record + query text + ordered derivation chain | VOY-UIUX-F-09-05 | AC-09-019 | 09 · derivation chain (spec §5.2 stepper; HTML inspector evidence fields) | `V2` citation click-through parity; lineage computed at write time (register §1.1) |
| RFP-S09-020 | Masked or denied evidence SHALL render `■ redacted` — never a fabricated row, never an existence leak | VOY-UIUX-F-09-05 | AC-09-020 | 09 · "Mask badges · AEGIS" — `cliente.cedula · dato protegido` | RFP-NF-008 (Palantir match row); register §1.1 fail-closed honesty |
| RFP-S09-021 | The derivation chain shown SHALL equal the `/lineage` traversal for the figure's node | VOY-UIUX-F-09-05 | AC-09-021 | 09 · Inspector — "Consumers · lineage" (producers · consumers · impact) | `V1` trace→lineage depth; O-30 single renderer |
| RFP-S09-022 | Every `/abac/evaluate` · `/rls/check` · `/cell-security/check` verdict rendered SHALL show the execution lane it was computed for; a lane-aware policy SHALL render its branch, and an agent-lane verdict SHALL never be inferred from a human-lane simulation | VOY-UIUX-F-09-06 | AC-09-022 | 09 · Policy lattice — `abac-agent-scope` row ("ABAC · combiner deny-overrides · sujeto agent:* · monitor") | Snowflake `IS_AGENT_ACTIVATED` pattern (register §4.1; `snowflake-platform §12`); D-01 made enforceable at policy level |
| RFP-S09-023 | The classifications surface SHALL render auto-tag state (`proposed`/`confirmed`/`rejected`) and per-class exposure counts per scan; a scan result SHALL never render as a confirmed classification without a human confirmation receipt | VOY-UIUX-F-09-07 | AC-09-023 | 09 · "Catalog classification · auto-tagging" cards (`customers.email → pii.email`) + NOTE "el agente propone tags · la clasificación final y las exenciones son humanas" | register §4.2 #5 (auto-classification scan — Databricks + Snowflake + IOMETE); `benchmark §2.1` "Unity Catalog grants/tags/classification — `partial` — no auto-classification scan" |

## §3 HITL gates (G-row rulings touching this screen)

| Gate | Human-only verb | REJECT-SELF site (hidden affordance + service DENY) | Queue request_type (screen 14) |
|---|---|---|---|
| Policy authoring write (ABAC/RLS/mask/cell/classification create/update, incl. flipping `enforce`) | `Nueva política` / `Edit policy` execution is human (`write:governance`); the agent lane only DRAFTS the same artifact | The approving agent's `Approve` on its own policy draft; any agent flip of `enforce` on its own scope | `policy_change` (live enum) |
| Policy delete | typed confirm `DELETE <policy-id>` — human-only | agent never deletes (affordance absent) | not queued (human-only act) |
| Quota-tier change (O-10 write lives in 12) | `Change tier` execution on screen 12 — human-only; 09 renders read-only + deep link | `voyant.quotas.set_tier` draft may never be self-executed or self-approved (self-elevation IMPOSSIBLE) | `config_change` (adjudication §5 — `spec-only · gap` until the model ships it; interim chip rule in RFP-S14 §3) |
| DSR reply send (G-09) | `Approve send` — human approves the agent-drafted reply package | the drafting agent may never approve its own send | `data_export` (live enum — G-09 ruling: the reply contains subject data) |
| Erasure execution (GDPR Art. 17) | `Start erasure` — **human-only (solo humano)**, DPO/`write:governance` (AC-09-016) | double: affordance hidden from agent lanes + API DENY with denial receipt | none — never queued to an agent path |
| Cross-border transfer exception | `Request exception` → human `Approve transfer exception` — single approver, **no co-approval display** (G-04) | agent never approves | unmatched by the §5 enum → interim `action_execution` + visible `tipo pendiente` chip (flagged in report) |
| Evidence-pack export (O-15) | human export on screen 15; 09 offers request entry points only | agent is request-only | `data_export` (live enum) |

**G-04 binding (T-04):** `required_approvers_count` is enforced as 1 today; **no "awaiting co-approval" display anywhere on this screen** — approval rows render a single `pending`/`◔` chip and deep-link to the item in screen 14 (O-11 sole queue). Display of multi-approver state is forbidden until the API enforces > 1.

## §4 Dual-drive + honesty obligations

**Both lanes (VOY-UIUX-D-01), annex F-09-01…05 dual-drive tables:** the agent lane drafts policy/quota changes, simulates its own scope, explains lineage paths (J8), drafts DSR reply packages and pins evidence figures; the human lane authors the same artifacts with the same receipts. Every action row above states both lanes or `human-only (solo humano)`. Agent analysis runs on **LLM (configurable, System Settings)** — zero model-brand strings (VOY-UIUX-D-02 / RFP-NF-005).

**Gap markers that MUST render on this screen:**
- **N-02 cite (O-45):** `unknown ≠ 0` / stale ≠ green is owned at `09 §8` and rendered here via the legend/status encodings (`● ○ ◌ ▲` + text) and the fail-closed footer; the annex cites `02 §5` as its statement of record — the citation is preserved, the invariant is never restated (O-45: screens CITE, never restate).
- `spec-only · gap` markers (verified absent — RFP-NF-012, cleared only by the RFP-04 honesty audit): sovereignty DSR ticket store/queue, consent ledger, retention-clock scheduler, transfer register/ROPA/DPIA, residency map; provenance badge store + recompute engine; auto-classification scan is specified forward (VOY-UIUX-F-09-07), never claimed shipped.
- `spec-only` rendering depth: audit charts / sessions tab / self-logged searches; policy version history/diff UI; 33-mode join rendering families 3–8 (`spec-only (M3)` — the data they read is live).
- **Markings-propagation visibility** (`stop_propagating`, simulation) = tracked **never-cut gap** (`08 §8` #16); blast radius is `partial` (benchmark §2.2) — never rendered as complete.
- Evidence-export affordances render `spec-only` until screen 15's pack ships (O-15); they are entry points, never a second export contract.
- Known defect to fix at implementation (annex gap 1): lineage node coloring with literal hex in `view-governance.ts` is a `check_design_tokens.py` gate violation — token names only (RFP-00 §2 tokens law).

## §5 Non-functional rows specific to this screen

| RFP ID | Obligation | Evidence / binding |
|---|---|---|
| RFP-S09-024 | Policy/permission decisions on this screen SHALL fail closed: policy-store outage ⇒ DENY + audit + banner; missing policy = DENY; deny-overrides combiner | RFP-NF-001 · `apps/governance/enforcement*.py` · AC-09-002 · `09 §8` |
| RFP-S09-025 | Tenant binding SHALL be enforced per request: JWT ↔ `X-Tenant-ID` mismatch ⇒ hard 403 with reason; permission-filtered views SHALL never leak existence of unauthorized objects (masked cells `■ redacted`) | RFP-NF-008 · `apps/core/middleware.get_tenant_id` · AC-09-020 |
| RFP-S09-026 | Audit events SHALL be immutable for everyone: no delete affordance exists in any state; receipts append-only (undo = inverse receipt, owned by 15) | adjudication O-13/G-15 · `09 §2.7` "forbidden for everyone" · RFP-NF-002 |
| RFP-S09-027 | Status encodings SHALL carry glyph + text redundancy (never color-only) and contrast ≥ 4.5:1; SLA clocks always carry numeric text | RFP-NF-006 · WCAG 2.2 AA (annex §1.12/§2.12/§3.13/§4.12/§5.12) |
| RFP-S09-028 | Every console action on this screen SHALL have a CLI verb and an agent (MCP) verb at parity; agent tool discovery is permission-filtered and unpermitted tools are invisible | RFP-NF-009 · `GET /v1/mcp-gateway/tools/list` · annex agent contracts |
| RFP-S09-029 | Legal wording (rights, clauses) SHALL never be silently truncated; every DSR state change writes an audit entry and every mutation writes a forward-only receipt with policy trace + lineage | RFP-NF-002 · GDPR Art. 5(2) · LOPDP Arts. 16–22 · AC-09-017 |

## §6 Out of scope / owned elsewhere (O-row deep links — never a second state machine)

- **O-10** quota-tier write → screen 12 (09 = read-only tab + deep link) · **O-15** evidence pack → screen 15 (09 = request entry points) · **O-14** receipt-diff/undo on the audit feed → screen 15 · **O-17** access verdict → screen 13.4 · **O-21** session lifecycle → screen 13.2 · **O-20** role taxonomy → screen 17 · **O-31** governed export → screen 21 · **O-34** credential surfaces → 02 / 28 / `09-AGENTIC-ADMIN §6` (none here) · **G-15** undo authority → screen 15's matrix (canonical roles, O-20).
- **O-16 exception note:** 14's pattern→rule promotion writes THIS hub's policy artifact; 14 owns the queue, 09 owns the artifact.
- **O-43/G-04:** multi-approver is not functional (count = 1) — screen 12/09 display rules are the same rule; 14's rule is law.
- Incidents/alerts (detector role, notification-ack) → screens 22 / 10 (G-13); budgets/spend policy → screens 12 / 24 / 20 (O-09/O-07/O-08); receipts/undo ledger → screen 15.

## §7 Traceability completeness

Programmatic count (method: `grep -oE 'VOY-[A-Z0-9]+-[A-Z0-9-]+' docs/design/screens/09-governance-lineage.md | sort -u`, complete IDs only): **7 VOY-\* requirement IDs** — VOY-UIUX-F-09-01, -02, -03, -04, -05, -06, -07.

**All 7 covered** (rows RFP-S09-001…-023: -01 → 001–005 · -02 → 006–009 · -03 → 010–013 · -04 → 014–017 · -05 → 018–021 · -06 → 022 · -07 → 023; **zero uncovered**). **All 23 AC-\* covered** (AC-09-001…-023, one row each). The annex also references framework/doc IDs — VOY-UIUX-D-01, VOY-UIUX-D-02, VOY-DESIGN-08, VOY-DESIGN-10 — which are laws and parent documents, not requirements; they are bound via the master laws (§4 above) and are outside the N = 7 requirement count. No requirement of this annex lacks a row; no row lacks a VOY-\* ID.
