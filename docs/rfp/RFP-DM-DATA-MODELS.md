# RFP-DM — DATA & MODELS LAYER (2026-12-16)

**Document ID:** VOYANT-RFP-DM-DATA-MODELS-2026-12-16
**Status:** `draft · pending user approval gate` — docs only, NO CODE (`2026-12-16-RFP-00-MASTER.md` §7).
**Compliance:** ISO/IEC/IEEE 29148:2018 (shall-style, testable, traceable).
**Role in the set:** the data/models layer document named in `RFP-00-MASTER.md` §0. (The
`RFP-0n-*-V5.md` module series in this folder is a separate, earlier set — this file is the layer
chapter the master names.)
**Parents:** `RFP-00-MASTER.md` (§2 conventions BINDING here · §4 RFP-NF rows · §5 delivery map) ·
`2026-12-16-RFP-SCOPE-APPROVED.md` (scope + §2 audit record + §3 gaps register) ·
`docs/architecture/2026-12-16-SYSTEM-ARCHITECTURE.md` + `diagrams/architecture-map.json` ·
`docs/design/12-ENGINEERING-STACK.md` (code anchors) ·
`docs/design/research/competitive/vendor/kestra-adoption-study.md` (§5 ADOPT/ADAPT/BUILD + §3/§8 boundaries) ·
`docs/design/research/2026-12-16-overlap-adjudication.md` (46 O-rows · 16 G-rows · 7 T-rows).
**Laws honored here:** receipts-or-it-did-not-happen (RFP-00 §1.6) · fail-closed (§1.5) · honesty
markers permanent (§1.7) · Vault-only secrets (RFP-NF-003).

> **Convention note (RFP-00 §2 applied to layer rows):** every row below is shall-style, single-idea
> and testable. Screen chapters own UI obligations; this chapter **cross-links their ownership** and
> never restates their buttons, registers or mock regions. Verification column entries name the
> gate, test or audit that proves the row (`RFP-AS-AUDIT-SERIES.md` audit IDs A1–A4).

---

## 1. System of record per data class (boundary rules)

Exactly one system of record exists per data class. Everything else is a derived view, a cache or
an evidence feed — and must be labeled as such in code, docs and UI.

| Data class | System of record | Status (2026-12-16) | Boundary rule (binding) |
|---|---|---|---|
| Platform metadata + core state (tenants, sessions, approvals, policy definitions, lineage graph, dataset/version registry, agent definitions/grants, schedules, expectations) | **Postgres** (Django ORM) | live | Django ORM only for new work; raw-SQL stores only on documented engine planes (12-ENGINEERING-STACK §1.1; RULES §10) |
| Embedded/local analytics (desktop + local execution) | **DuckDB** | live · honesty: `voyant.duckdb` is dev-grade (12-ENGINEERING-STACK §1.1) | never a system of record for platform state; dual execution routing per the MotherDuck study |
| Object artifacts (snapshot bodies, exports, evidence packs, document payloads) | **MinIO/S3** | live | artifact bytes only; metadata stays in Postgres |
| Event streams (execution/SLA events, streaming + alerting surfaces 10 · 22) | **Kafka** (+ Flink processing) | live | streams are feeds; a stream record is never the mutation history of record |
| Secrets (credentials, API keys, provider keys) | **Vault** | live | sole system of record (RFP-NF-003). **Kestra OSS secrets are never system of record** — no encryption at rest, no audit, no ACL (`kestra-adoption-study.md` §3 finding 1, §8 R4) |
| Mutation history (what changed, when, under which authority) | **Receipts ledger** (forward-only) | live-partial · receipts VIEW `spec-only` (see §2.1) | **receipts are the ONLY mutation history of record.** Kestra execution history rides *behind* a receipt link (study §6); `AuditLog` rows and `ActionExecution` snapshots *compose* receipts — none of them replaces the receipt chain |

---

## 2. Core object model (RFP level)

Object ownership is single-owner per the adjudication; the owning screen chapter carries the full
UI contract. Code anchors below were verified against the repository on 2026-12-16.

### 2.1 Receipts (owner: screen 15 · O-13 · O-15)

- A **receipt** is one immutable, forward-only record of one mutation: before/after values, the
  verbatim policy decision that allowed it, its lineage impact, the lane (human/agent) and an undo
  handle (RFP-NF-002).
- **Undo = inverse receipt** referencing its parent — never a silent revert. There is **no undo
  tool in the gateway catalog and none may ever be added** (O-13); the ledger exposes `Undo single`
  / `Undo cascade` as human-decided, receipt-writing verbs owned by 15.
- Code anchors (verified): `ActionExecution` with `previous_values`
  (`apps/ontology/action_executor.py:53`, `:80`) and the single-action undo engine
  (`apps/ontology/action_executor.py:356` — verified present; **no HTTP route or MCP tool exposes
  it today**, per `15-receipts-ledger.md` §1, re-verified 2026-12-16: only `undoable`/`undo_rules`
  metadata is routed in `apps/ontology/api_actions.py`). `AuditLog` (immutable trail,
  `apps/core/models.py:108`) is a composition source.
- Honesty: the receipts **view** (screen 15 surface) is `spec-only`; the engine and data sources are
  live. Cascade undo + conflict blocking are forward (`15-receipts-ledger.md` §1/§10).

### 2.2 Approvals (owner: screen 14 · O-11 · O-12)

- `ApprovalRequest` + `ApprovalRule` in `apps/approvals/models.py` (verified).
- **`request_type` enum = 4 live values** (verified 2026-12-16,
  `apps/approvals/models.py` `RequestType` lines 28–32; field at :40):
  `action_execution` · `model_deployment` · `policy_change` · `data_export`.
- **9 spec-only extensions** (VOY-UIUX-F-14-12, each `spec-only · gap` until the model ships them):
  `grant_change` · `connector_credential` · `schedule_registration` · `identity_merge` ·
  `data_release` · `training_run` · `config_change` · `user_admin` · `session_mint`.
- **`tipo pendiente` interim rule (binding):** an unmatched item renders `action_execution` plus a
  visible `tipo pendiente` honesty chip — never silently mis-typed (AC-14-010).
- Honest limits: **multi-approver count = 1, not functional** (`required_approvers_count` stored,
  one enforced — never displayed as functional; G-04/O-43) · **self-approval API guard is a
  REQUIRED fix (T-05)** — `ApprovalService.approve` (`apps/approvals/services.py`) does **not**
  compare `requester_id` vs `approver_id` (re-verified 2026-12-16; adjudication T-05). Amend =
  composite reject-with-reason + re-request, one receipt pair (G-05/O-12).

### 2.3 Policy decisions (owner: screen 09 · AEGIS)

- Policy definitions live in `apps/governance/` (verified): `RowSecurityPolicy` ·
  `ColumnMaskPolicy` · `ColumnMask` · `DataClassification` · `SecurityPolicy`
  (`apps/governance/models.py`) plus the **cell-level engine** (row×column intersection decisions,
  GOV-F-011, `apps/governance/cell_security.py`).
- Every allow/deny is recorded as a **policy decision with a re-resolvable trace** attached to the
  receipt it gated. Deny-overrides; `not-evaluated` = deny; policy-store outage = **DENY**
  (RFP-NF-001).
- **Lane-aware policy class** (branch on human vs agent execution, adopted from the Snowflake
  `IS_AGENT_ACTIVATED` pattern) is required (VOY-UIUX-F-09-06/AC-09-022).
- Plan-level enforcement (masks/RLS at compile time, unbeatable by client code) applies to data
  execution (RFP-NF-004, IOMETE adoption).

### 2.4 Lineage (owner: screen 09 · O-30)

- Lineage is a tenant-scoped directed graph of typed nodes and edges with URNs (verified:
  `LineageNode` `apps/lineage/models.py:34`, `LineageEdge` `:107`; dataset URN form
  `dataset:<name>` per `apps/versioning/models.py:80`).
- **Column-level lineage is an extension target** (`architecture-map.json` trust.lineage
  "extension: column-level") — `spec-only · gap` at code level today (no column-grain structures
  exist in `apps/lineage/`, verified 2026-12-16). Must-match obligation (Databricks/Palantir).
- Permission-filtered audit/lineage views never leak the existence of unauthorized objects
  (RFP-NF-008). Blast-radius rendering uses ONE shared panel (O-30).

### 2.5 Datasets, versions and runs (owner: screen 05 · O-28)

Verified in `apps/versioning/models.py` + `api.py`:
- `Dataset` (tenant-unique name, lineage URN) · **`DatasetSnapshot` — immutable, content-hashed
  (sha256 of canonical content)**, idempotent record with `parent_snapshot` · `DatasetRef`
  (branch/tag/hash pointers with head-snapshot validation) · `ReleaseManifest` (immutable-on-release
  binding of snapshots).
- **Runs are snapshot-pinned**: every run carries `spec_hash` + `git_sha`
  (`apps/versioning/api.py:236,241`; `lineage_bridge.py:30`) and binds input/output snapshots
  (replay guard). `Re-run` wording elsewhere means re-execute **the pin** (O-28).

### 2.6 Agent sessions & grants (owners: 07 fleet · 13 sessions · 24 policy-class view)

- Agent session/grant records bind: principal, tenant, granted tool set with expiry + justification,
  and the lane label (`agent-drafted` vs `human-authored` provenance — never a model name, D-02).
- Unpermitted tools are **invisible** (AC-AG-004); grants are enforced per caller in the gateway
  (`apps/mcp/gateway.py` — callers carry their own grants; verified). Grant Studio (screen 07) is
  the one write surface for grant changes (`grant_change` queue type is `spec-only · gap` until the
  enum ships, §2.2).
- Install = grant request through 21's dialog over 07's flow (O-32; live anchor
  `POST /capsules/install`).

### 2.7 Schedules (owner: screen 19 · O-23)

- `ScrapeSchedule` (`apps/scraper/models.py:291`, verified) stores `cron_expr` · `timezone` ·
  `enabled` — **storage-only**. Canonical gap label: `spec-only · gap: scheduler not implemented
  (storage-only)`.
- Screen 19 is the **sole** scheduling authority and gap authority; 02/05/27/06e show summaries
  with the SAME gap string (O-23). **No affordance anywhere may imply a cron fires** (adjudication
  T-03).
- Target model: `ScrapeSchedule` maps 1:1 to Kestra `Schedule` triggers behind the PKG-W1
  `kestra-adapter` (ADOPT matrix row 1). Trigger-enable = human approval item (14, REJECT-SELF ×2);
  agent-created flows ship `disabled: true`; agents hold no engine credentials (VOY-19-013,
  study §6/§8 R6). The gap label flips **only** on proven end-to-end firing (study §8 R7).

### 2.8 DSR clocks (owners: 30 CDP · 09 governance · PLAN-M1-04)

- Statutory clocks: LOPDP 15 d / GDPR 30 d — **`[inferred]`** statutory interpretation per
  30/09; erasure is **human-only** and writes per-destination erasure receipts (VOY-30-008).
- Live anchor (verified): GDPR Article 17 right-to-erasure endpoint exists
  (`apps/governance/api_gdpr.py`, GOV-F-010). The **clock model + per-destination receipt chain is
  `spec-only · gap`** (`architecture-map.json` trust.dsr = spec-only-gap).

### 2.9 Identity & consent — per-cell (owner: screen 30)

- Per-cell consent sovereignty + identity-merge approval + **unmerge-as-inverse-receipt** are
  required contracts (VOY-30-001…003) over the CDP identity plane.
- Honest boundary: the **CDP serving layer is `spec-only · gap`** (30 §10; gaps register §3). The
  live cell-security engine (`apps/governance/cell_security.py`) is an access-decision primitive in
  the governance plane — it is **not** the consent model and must not be cited as one.

### 2.10 Eval outcomes (owner: screen 08 · O-04)

- Verified anchors: `EvalSuite` · `EvalTestCase` · `Evaluator` · `EvalRun` · `EvalMetric`
  (`apps/evals/models.py:23,53,87,120,169`) and `EvalOutcome` (`apps/evals/registry.py:54`).
- **`not-evaluated` = deny** (fail-closed, RFP-NF-001): a missing eval verdict is a blocked
  activation, never a pass. CRUCIBLE verdict truth has ONE owner (08); the activation **decision**
  is 07's (O-03). Tune-run immutability: tuning runs and their outcomes are immutable evidence for
  the eval→tune loop (screen 08).

---

## 3. Versioning + provenance contracts (binding on every plane)

1. **Forward-only receipts.** History is append-only; destructive deletes keep receipts.
2. **Undo = inverse receipt** referencing its parent receipt; the parent chain must remain
   verifiable; no silent revert exists on any lane.
3. **Dataset snapshots are immutable** and content-addressed; refs are validated pointers
   (branch/tag/hash); `ReleaseManifest` is immutable once released.
4. **Runs are pinned** to input/output snapshots + `spec_hash` + `git_sha`; a replayed run reuses
   the pin and writes its own receipt.
5. **Tune-run immutability** (CRUCIBLE): eval runs, metrics and tune runs are never edited.
6. **Provenance labels** on every agent artifact: `agent-drafted` vs `human-authored` (D-02 — a
   lane label, never a model name).

---

## 4. SHALL rows (RFP-DM-*)

| RFP ID | Obligation (shall) | Binding (VOY-* / code module / spec) | Verification |
|---|---|---|---|
| RFP-DM-001 | Postgres shall be the sole system of record for platform metadata and core state | 12-ENGINEERING-STACK §1.1 · RULES §10 · `apps/*/models.py` | A2 doc-truth + A3 code sweep: no undocumented raw-SQL store |
| RFP-DM-002 | DuckDB shall serve embedded/local analytics only and shall never hold platform state; its dev-grade status shall stay labeled | 12-ENGINEERING-STACK §1.1 honesty row | A4 honesty audit |
| RFP-DM-003 | MinIO/S3 shall be the system of record for object artifacts only | SYSTEM-ARCHITECTURE §1 storage row | A1 ownership audit |
| RFP-DM-004 | Kafka shall be the system of record for event streams; stream records shall never be presented as mutation history | SYSTEM-ARCHITECTURE §1 · screens 10 · 22 (owners) | A1 + A3 surface sweep |
| RFP-DM-005 | Secrets shall live only in Vault; no adopted engine secret store shall ever be system of record | RFP-NF-003 · kestra study §3/§8 R4 · `apps/core/lib/secrets.py` | A3 sweep + `scripts/verification/verify_vault.py` (CI, live stack) |
| RFP-DM-006 | The receipts ledger shall be the only mutation history of record; every other feed (engine history, audit rows) shall be rendered behind or composed into receipts | O-13 · `15-receipts-ledger.md` §1 | A1 audit + AC-15-* sweep |
| RFP-DM-007 | Every data class shall declare exactly one system of record; derived stores shall be labeled derived/cache in code and docs | this doc §1 | A2 doc-truth audit |
| RFP-DM-008 | Every mutation shall write a forward-only receipt carrying before/after, policy trace, lineage impact, lane and undo handle | RFP-NF-002 · VOY-15-* · `apps/approvals/` + `apps/versioning/` (write law) | A3 gate sweep + AC-15-* |
| RFP-DM-009 | Undo shall be an inverse receipt referencing its parent; no gateway catalog entry shall ever be an undo tool | O-13 · `15-receipts-ledger.md` | A3 new-gate sweep "undo-tool absence" (§5, RFP-AS) |
| RFP-DM-010 | Receipt rows shall be immutable for everyone; destructive deletes shall keep receipts | `15-receipts-ledger.md` receipt law · 09 §1/§4 | AC-15-* + A3 |
| RFP-DM-011 | The single-action undo engine shall remain the only inverse executor; its route/tool surface shall exist only as specified in 15 | `apps/ontology/action_executor.py:356` (verified) · 15 §1 gaps | A4 honesty audit (engine live vs surface `spec-only`) |
| RFP-DM-012 | `ApprovalRequest.request_type` shall carry exactly the 4 live values until the enum extension ships; the 9 extension types shall stay `spec-only · gap` | `apps/approvals/models.py` (verified 4 values) · VOY-UIUX-F-14-12 | A2 doc-truth + A4 |
| RFP-DM-013 | Until the enum ships, an unmatched approval item shall render `action_execution` plus a visible `tipo pendiente` chip — never silently mis-typed | AC-14-010 · 14 §5 | Playwright HITL sweep + AC-14-010 |
| RFP-DM-014 | Multi-approver shall never be displayed or claimed as functional while `required_approvers_count` = 1 is the enforced ceiling | G-04 · O-43 · 14 gap b | A3 honesty/string sweep across 12/09/14 |
| RFP-DM-015 | The self-approval guard (requester ≠ approver) shall be implemented service-side fail-closed with a denial receipt before M1 exits | **T-05 RESOLVED 2026-12-16** · implemented `apps/approvals/decision_gate.py::gate_decision` (the ONE gate per RFP-CL-004), invoked by `ApprovalService.approve`/`reject`; refusal → 403 + denial receipt (guard verified MISSING in `apps/approvals/services.py` 2026-12-16, before the fix) · AC-AG-003 | M1 exit gate met 2026-12-16: `test_ac_14_003_*` denial-receipt tests green (PKG-G suite 115 passed / 13 xfailed) · UI affordance-hide remains a tracked frontend item (annex 14 AC-14-003 UI clause) |
| RFP-DM-016 | Every policy decision shall be stored with a re-resolvable trace (verdict, rules, lane) and shall fail closed to DENY on store outage | RFP-NF-001 · `apps/governance/enforcement*.py` | AC-09-* + `verify_circuit_breakers.py` (CI) |
| RFP-DM-017 | AEGIS shall evaluate a lane-aware policy class branching on human vs agent execution | VOY-UIUX-F-09-06/AC-09-022 · Snowflake-pattern adoption | AC-09-022 + A1 |
| RFP-DM-018 | Data execution shall enforce masks/RLS/policy at plan compile time, unbeatable by client code | RFP-NF-004 · IOMETE adoption | A3 security sweep (RLS/masking wired on all data paths) |
| RFP-DM-019 | Lineage shall be a tenant-scoped graph of typed nodes/edges with stable URNs | `apps/lineage/models.py` (verified) · O-30 | AC-09-* + `/v1/lineage/{urn}` tests |
| RFP-DM-020 | Column-level lineage shall exist as the must-match extension target and shall stay `spec-only · gap` until shipped | arch-map trust.lineage extension · `apps/lineage/` (verified absent) | A4 honesty audit |
| RFP-DM-021 | Permission-filtered lineage and audit views shall never leak existence of unauthorized objects | RFP-NF-008 · 09/13 specs | AC-09/13-* + A3 |
| RFP-DM-022 | Dataset snapshots shall be immutable and content-hashed; refs shall validate head-snapshot consistency | `apps/versioning/models.py` (verified) · O-28 | `tests/versioning/` + AC-05-* |
| RFP-DM-023 | Every run shall pin input/output snapshots + `spec_hash` + `git_sha`; replay shall reuse the pin and write its own receipt | `apps/versioning/api.py` (verified) · O-28 | AC-05-* + A2 |
| RFP-DM-024 | A release manifest shall be immutable once released | `apps/versioning/models_release.py` · 05 spec | AC-05-* |
| RFP-DM-025 | Agent session/grant records shall carry principal, tenant, tool set with expiry + justification and lane label; unpermitted tools shall be invisible | AC-AG-004 · 07/13/24 specs · `apps/mcp/gateway.py` | AC-07/13/24-* + tool-catalog sweep |
| RFP-DM-026 | Install-as-grant-request shall route through 21's dialog over 07's flow — one flow, one approval queue | O-32 · `POST /capsules/install` | A1 audit + AC-21-* |
| RFP-DM-027 | `ScrapeSchedule` shall remain storage-only with 19 as the sole scheduling/gap authority; no affordance may imply a cron fires until end-to-end firing is proven | O-23 · T-03 · `apps/scraper/models.py:291` (verified) | A1 + A3 affordance sweep; firing proof per RFP-AS AS-022 |
| RFP-DM-028 | DSR requests shall start statutory clocks (LOPDP 15 d / GDPR 30 d — `[inferred]`) with human-only erasure and per-destination erasure receipts; the clock model stays `spec-only · gap` until shipped | PLAN-M1-04 · VOY-30-008 · `apps/governance/api_gdpr.py` (erasure live, verified) | AC-30/09-* + A4 |
| RFP-DM-029 | Per-cell consent sovereignty, identity-merge approval and unmerge-as-inverse-receipt shall hold on the CDP plane — `spec-only · gap` until that plane lands | VOY-30-001…003 · 30 §10 gap | A4 honesty audit (see §5) |
| RFP-DM-030 | CRUCIBLE eval verdicts shall have ONE truth owner (08) with `not-evaluated` = deny; activation decisions stay with 07; tune runs and outcomes shall be immutable | O-03 · O-04 · `apps/evals/registry.py:54` (verified) | AC-08-* + M3 exit gate |

---

## 5. Honesty register — model planes that are `spec-only · gap`

Per `2026-12-16-RFP-SCOPE-APPROVED.md` §3 and RFP-00 §6; every marker stays until the RFP-AS
honesty audit (A4) clears it against a landed backend (RFP-NF-012):

- **CDP serving layer** (30 §10) — identity/consent/audience serving models are not built.
- **Clean-room engine** (31 §9) — k-anonymity release engine not built; thresholds `spec-only`,
  release human-only, never auto-release.
- **Notebook runtime** (32 §10) — no execution runtime; buffer-restatement law governs whatever
  lands.
- **Interop engine** (21 VOY-21-008) + **export route** (11 §2.9) — shared outbound-export executor
  named once (O-31), not built.
- **Security-Ops backend** (29 §9).
- **Column-level lineage** (§2.4) · **DSR clock model** (§2.8) · **receipts view + cascade undo**
  (§2.1) · **`request_type` 9 extensions + `tipo pendiente` interim rule** (§2.2) ·
  **scheduler firing** (`spec-only · gap: scheduler not implemented (storage-only)`) ·
  **multi-approver (count = 1)** · **52 templates unseeded** · **stealth engines unwired** ·
  **CAPTCHA deliberately absent (by design)** · **80-vs-82 tool catalog discrepancy** (pin at
  implementation from `GET /mcp-gateway/tools/list`) · **Profile API `< 50 ms` `[unverified]`** ·
  **new-module routes** (23/25/26-serving/27/28/29/30/31/32 planes).

---

## 6. Out of scope / owned elsewhere (deep links — never a second state machine)

| Object/plane | Owner chapter (sole writer) | This chapter does NOT |
|---|---|---|
| Approvals queue + decision verbs + Amend | **14** (O-11/O-12) | define queue UI or decision verb semantics |
| Receipts ledger surface + undo UX + evidence pack | **15** (O-13/O-15) | define the timeline, drawers or export UX |
| Policy authoring / ABAC builder · lineage graph UX | **09** (O-16/O-30) | author policy-building flows |
| Expectations/incidents · freshness truth | **22** (O-24/O-25) | define check vocabularies |
| Scheduler semantics + gap wording | **19** (O-23) | render next-fire or run matrices |
| Spend/budget/compute cost models | **24/12/20** (O-07/O-08/O-09/O-46) | define cost denominators |
| Identity merge / consent / DSR screens | **30** | define CDP UI contracts |
| UI obligations of any screen | the 36 `RFP-S*` chapters + their annex specs | restate buttons, registers or mock regions |

---

## 7. Traceability completeness + changelog

- Data-object coverage check: §2 covers the object classes enumerated in the RFP-DM brief
  (receipts · approvals · policy decisions · lineage · datasets/versions · agent sessions/grants ·
  schedules · DSR clocks · identity/consent · eval outcomes) — **10/10 covered**, each with a code
  anchor or an explicit `spec-only · gap`.
- SHALL-row count: **RFP-DM-001…030 = 30 rows**, unique IDs, no overlap with RFP-NF-001…012
  (those stay in RFP-00 §4; this chapter extends, never duplicates).
- Changelog: 2026-12-16 · v1 · authored from the approved scope, the adjudication, the Kestra
  adoption study and code verified in `apps/approvals`, `apps/ontology`, `apps/versioning`,
  `apps/lineage`, `apps/evals`, `apps/governance`, `apps/scraper`, `apps/mcp`, `apps/core`.
