# VOYANT RFP SCOPE — APPROVED FEATURE SET (2026-12-16)

**Document ID:** VOYANT-RFP-SCOPE-2026-12-16
**Status:** **APPROVED by the user 2026-12-16** ("i say its approved") — feature set locked as the
basis of the full RFP. Screen pruning follows; the full RFP is authored from this scope.
**Compliance:** ISO/IEC/IEEE 29148:2018
**Parents:** `docs/design/research/2026-12-16-exceeds-register.md` (evidence) ·
`docs/architecture/2026-12-16-SYSTEM-ARCHITECTURE.md` + `diagrams/architecture-map.json` (shape) ·
`docs/design/12-ENGINEERING-STACK.md` (coding layer) ·
`docs/design/research/2026-12-16-overlap-adjudication.md` (ownership) ·
`docs/plans/2026-12-16-IMPLEMENTATION-PLAN.md` (delivery, M0–M7).
**Laws:** features are copied, CODE is never copied (VOY-EXC-LAW-01) · open-source engines adopted
as dependencies with license recorded (VOY-EXC-LAW-02) · dual-drive HITL (VOY-UIUX-D-01) ·
LLM-agnostic (VOY-UIUX-D-02) · **no code until the full RFP is approved**.

---

## 0. Evidence base (everything this scope rests on)

| Evidence | Where | Volume |
|---|---|---|
| Per-screen competitive studies CR1–CR7 | `research/competitive/CR1…CR7` | 7 studies · 123 screenshots viewed |
| Vendor deep-dives ×8 | `research/competitive/vendor/` | 8 dossiers · 134 screenshots viewed · 300+ URLs logged |
| Exceeds register | `research/2026-12-16-exceeds-register.md` | 30 exceeds rows · 6 honesty corrections · 10+21 must-match rows |
| Overlap adjudication | `research/2026-12-16-overlap-adjudication.md` | 46 single-owner rows · 16 HITL gate rulings · 7 code-truth fixes |
| Screen specs + mockups | `design/screens/` + `design/mockups/` | 39 specs · 38 YACHAQ mockups + index |
| Live spine (measured 2026-12-15/16) | `apps/` + verification scripts | 152,662 LOC Python (2026-12-16 `verify_doc_counts.py` measurement; supersedes the 2026-12-15 figure of 141,624) · 505 REST endpoints · 80 MCP tools · 3,583 test functions |

## 1. The approved feature set — 10 pillars

### Pillar 1 — Trust core (the moat)
- Unified approvals inbox: ONE queue for ALL decision classes, 4-payload diff + blast radius +
  lineage impact + policy trace + pattern→rule promotion (screens 14).
- REJECT-SELF enforced twice everywhere (affordance hidden + service DENY fail-closed with denial
  receipt) — AC-AG-003.
- Receipts ledger: before/after + policy trace + lineage + undo handle; undo = inverse receipt,
  conflicts block (screen 15). Audit→undo forensic chain.
- AEGIS policy engine, fail-closed (deny-overrides), plus NEW lane-aware policy class (adopted
  from Snowflake `IS_AGENT_ACTIVATED` pattern) so policies branch on human vs agent execution.
- Lineage incl. column-level (must-match Databricks/Palantir) + permission-filtered audit views.
- DSR statutory clocks (LOPDP 15 d / GDPR 30 d) + per-destination erasure receipts (30/09).
- Check-access + simulate (why-not) surfaces (13) — Palantir parity.

### Pillar 2 — Agent platform
- Agent sessions + leases + scoped sessions with tool-delta preview (13/07/24).
- MCP Grant Studio: tool grants with expiry/justification, unpermitted tools invisible; adopted
  Palantir grant-picker + IOMETE pre-flight risk rating (plan→execute split with confirmation).
- Confirm-before-write + adopted in-flight interrupt on guardrail verdict (Databricks `ASK` class).
- CRUCIBLE eval gates: hard activation gate both lanes, tune loop, tune-run immutability (08).
- YACHAQ dual-drive overlay (01) + mission control: freeze `FREEZE <tenant-id>`, suspend, session
  replay, evidence pack export.
- Agent-ops (24): spend/rate/guardrails incl. block-usage and per-agent budgets (no vendor has
  per-agent), standing anomaly feed with human-only closure, trace→data-version lineage,
  parked/durable runs display (Palantir-class).
- Live-bound MCP playground; workflow live debugger (adopted from Palantir Workflow Builder).

### Pillar 3 — Data ops
- Sources (02): CDC + drift remediation cards, schema-drift policy + receipted fix
  (VOY-02-902…905), pipe-health class panels (Snowflake), freshness contracts
  (target lag / current lag / last refresh), honest watermarks (`rezago`/`unavailable`).
- SQL workbench (03): Instant-SQL interaction (MotherDuck), saved Explorations + Compare Sets +
  pivot-to-linked, Quiver-class typed card canvas for composed analytics (Palantir).
- Ontology (04): OMA-parity object/action authoring, Expedition canvas, Promotion Review
  (REJECT-SELF), ODL export, `Requires AI Review`-class review flags.
- Pipelines (05): target-state authoring + compile + dry-run + human publish
  (VOY-05-901/902), Pipeline-Proposals-tab pattern (agent-proposed graph changes with
  review-before-apply), canvas⇄YAML parity, run policies.

### Pillar 4 — Web Data suite (06 · 06a–f)
- Hub intake (describe/URL → draft), templates + bundles (EC public-sector bundle),
  builder canvas (pick → typed action → undo, selector-guard health, Validate-gates-Run).
- Web agent with CHECKS panel (blast radius · cost · robots.txt) before every human decision.
- Cloud runs (06e): approval-gated schedules with REAL firing (Kestra); agents may only create
  flows `disabled: true`; trigger-enable = approval item (J4).
- Data hub (06f): versioned publish → draft → build → release; install = grant request;
  tenant-bound MCP (unpermitted tools invisible).
- Honesty: no CAPTCHA solving by design · stealth `spec-only · gap` labels.

### Pillar 5 — Ops
- Workflows (19): runs matrix + Gantt + error taxonomy + repair (Databricks match), receipted
  schedule changes, human-only run-as, version-pinned runs, next-fire REAL (Kestra).
- Streaming (10): honest lag (`rezago`/`unavailable`), serving feed, widget alerts; Kestra/Kafka
  events → dual-drive inbox (SLA labels).
- Monitoring (22): checks + one-click freshness/completeness anomaly detection (Databricks match),
  remediation cards, stale ≠ green.
- Compute (20): honest runtime status, fail-closed, sandbox leases, per-principal isolated compute
  + agent cost isolation (MotherDuck), storage-lifecycle byte categories.

### Pillar 6 — Governance & admin
- Users/roles/leases (17): canonical five roles, lane-parity invites, SCIM/federation (match
  Databricks), membership/markings approvals (match Palantir).
- Auth (13): scoped sessions, check-access, simulate, tool-delta preview (AC-13-004).
- Audit (15/29): Audit-Explorer-class facets (any-of/includes/is-not, sessions tab, category
  pills), logs governed like data (Palantir).
- System settings (18): LLM config-as-config with receipts + judge pin ("an agent may not choose
  its judge") — uncontested white space.
- Budgets (12): tag-scoped attribution, multi-threshold alerts with per-threshold recipients,
  block-usage/webhook, agent-proof alarms (agent may request, never mute).
- Profile (16): receipted preferences + ARCO/LOPDP export.

### Pillar 7 — Verticals A
- Databases (23): OLTP + branches + PITR + Schema Diff + Data API/RLS; human-only merge/restore,
  agent branches isolated, prod-write DENY (VOY-23-009); snapshot/PITR/UNDROP taxonomy
  (MotherDuck + Lakebase).
- Documents (25): IDP side-by-side + per-field citations + Generate Schema + Precision mode +
  human correction/review tables (Databricks/Snowflake match); gold-label + PII policy human-only
  (VOY-25-004/005/006).
- Retrieval (27): retrieval-quality eval loop (Databricks match), grounding w/ citations
  (Palantir match), function catalog shaped like DuckDB extensions (signed tiers, introspection).
- Models (26): registry alias chips + deployment-job approval w/ activity log (Databricks match),
  CRUCIBLE hard gate + human-only deploy/traffic-split (VOY-26-002/011), Pareto cost-vs-quality
  optimization UI (Snowflake), named versions + alias rollback.

### Pillar 8 — Verticals B
- App studio (28): env-separated release (dev→test→prod, Palantir match), governed bindings,
  OIDC, human-only deploy; Apps deploy-stage log + inspect-deployed-code (Databricks match).
- SecOps (29): detection/triage/hunt, human-only triage-confirm/close/deploy (Lakewatch parity on
  features, exceed on gates), self-logging hunt, log-access governance.
- CDP (30): identity-merge approval + unmerge-as-inverse-receipt, per-cell consent sovereignty,
  DSR statutory clocks + erasure receipts, predictive scores via 26/08 as audience criteria,
  connector strategy decision (adapter program vs open protocol), Profile API SLOs.
- Clean rooms (31): k-anonymity + raw-rows-never-leave + human-only output release,
  DP privacy-budget vocabulary (Snowflake), approval-based analyses as default (Databricks match),
  template security scans.
- Notebooks (32): buffer restatement law (agent cannot run unseen code), coauthoring + comment
  threads (Databricks match), agent propose→human accept, human-only version publish.

### Pillar 9 — Distribution & parity
- Sharing (21): release gates as reviewed PR-class flows (Palantir match), receipt export,
  listings lifecycle/monetization (Palantir Marketplace match), export semantic modes
  (mirror / incremental / truncate-on-snapshot).
- MCP / CLI / SDK parity: every console action has an agent verb and a CLI verb.
- `llms.txt` + `.md` screen-spec mirrors for agent-readable docs (Snowflake adoption).
- es/en i18n (Spanish canonical) · WCAG 2.2 AA.

### Pillar 10 — Non-functional + audit series
- SLOs: Profile API latency, audience recompute cadence, sync watermarks (pinned in RFP §5-class
  non-functional chapter; `< 50 ms` goal currently `[unverified]` until tested).
- Security: Vault-only secrets, plan-level policy enforcement (IOMETE adoption — masks/RLS at
  compile time, unbeatable by client code), fail-closed everywhere.
- Audit series (per milestone M0–M7 exit): overlap/single-owner audit · doc-truth audit (claims
  measured vs code) · gate sweeps (dual-drive, REJECT-SELF, fail-closed, strings) · honesty audit
  (`spec-only · gap` cleared only when the backend truly lands).
- Testing: every AC = automated test vs the 3,583-function harness; Playwright sweep of every HITL
  gate; two-party QC.

## 2. AUDIT RECORD (2026-12-16 — "audit again so you are correct and clear")

| Check | Result |
|---|---|
| Doc-truth gate (40 claims vs code) | **40/40 OK** (`check_doc_truth.py`) |
| Pinned counts gate | **OK** (`verify_doc_counts.py`) — 3,583 tests · 505 endpoints · 80 tools · 152,662 LOC (measured 2026-12-16) |
| Code truth: `/ml` `/features` `/search` routers live | **verified** `apps/core/api.py:70,80,91` — adjudication T-01/T-02 correct |
| Code truth: approvals `request_type` enum | **verified** `apps/approvals/models.py:40` — adjudication correct |
| Code truth: self-approval guard | **confirmed MISSING** in `apps/approvals/services.py` — the documented required fix (T-05) is real and stays visible |
| Screen/mockup inventory | **39 specs · 39 mockup HTMLs (38 screens + index)** — matches stated counts |
| Mockup gates (no `<style>`/`<img>`) | **clean** |
| Research docs ≤650 lines | **all 15 pass** (max 646) |
| Raw hex in research + new architecture docs | **none** |
| Model-brand strings in research + new architecture docs | **none** |
| Mermaid node labels (new docs: 12-ENGINEERING-STACK, SYSTEM-ARCHITECTURE, register) | **clean** |
| Mermaid node labels (legacy docs) | **141 violations in 4 legacy files** — see §2.1 |
| Runtime verifiers (benchmark/circuit-breakers/vault/…) | need the live Docker stack (CI) — offline they report connection errors, not doc defects |

### 2.1 Legacy findings (recorded, remediation decided)
| File | Finding | Remediation |
|---|---|---|
| `docs/VOYANT_EXECUTIVE_PRESENTATION.md` | 111 mermaid label violations + STALE content (says "~240 REST Endpoints", "38 Views", Lit 3, M1–M16 taxonomy) | **DEPRECATED 2026-12-16** — superseded by `2026-12-16-SYSTEM-ARCHITECTURE.md`; banner added; excluded from gates |
| `docs/plans/2026-12-08-VOYANT-V5-OPEN-PALANTIR-MASTER-PLAN.md` | 14 label violations incl. model-brand strings in a diagram | queued for label cleanup in the RFP doc sweep (content still active as roadmap) |
| `docs/design/10-FLOWS.md` | 9 label violations | queued for label cleanup in the RFP doc sweep |
| `docs/design/09-AGENTIC-ADMIN.md` | 7 label violations | queued for label cleanup in the RFP doc sweep |

## 3. Honest gaps that MUST stay visible in the RFP

`scheduler → closing via adopted Kestra (was storage-only)` · `self-approval API guard missing
(required fix)` · `multi-approver not functional (count = 1)` · `52 templates unseeded` ·
`stealth engines unwired` · `CAPTCHA deliberately absent` · `80-vs-82 tool catalog discrepancy
(24)` · new-module routes `spec-only · gap` (23/25/26-serving/27/28/29/30/31/32 planes) ·
`Profile API < 50 ms [unverified]` · `export route (11 §2.9) · notebook runtime (32 §10) ·
clean-room engine (31 §9) · interop engine (21 VOY-21-008) · Security-Ops backend (29 §9) ·
CDP serving layer (30 §10)`.

## 4. Next steps (order locked)

1. **Screen prune** (this scope + overlap adjudication + vendor no-equivalent rows) — docs only.
2. **Full RFP authoring**: per-screen chapters (functionality · shall-requirements · flowcharts ·
   dual-lane sequences · button registers) + module/data-model/coding layers (bind
   `12-ENGINEERING-STACK.md`) + audit series + full traceability (RFP req → VOY-* → AC-* →
   mockup element → competitive evidence).
3. **User approval gate** on the full RFP.
4. Only then: code, M0 → M7 per the implementation plan.

## 5. Changelog

- 2026-12-16 · v1 · scope approved by the user ("i say its approved") from the 10-pillar proposal;
  audit record added per the user request to verify all results and existing code; legacy doc
  findings recorded; diagrams packaged for agents (`docs/architecture/diagrams/`).
