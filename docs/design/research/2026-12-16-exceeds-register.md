# VOYANT EXCEEDS REGISTER (2026-12-16) — every capability improved over Databricks · Palantir · Snowflake · Octoparse · the CDP market

Status: `active · RFP-phase input` · Purpose: the single inventory of **where Voyant is BETTER**
than each best-in-class competitor, where it must still MATCH, and the honesty corrections where
our own earlier claims were wrong. Compiled from the competitive studies of 2026-12-16
(`research/competitive/CR2…CR7` + `research/leading-systems-benchmark.md` + `08-PALANTIR-BENCHMARK.md`);
the vendor deep-dive wave (Palantir ×2 · Databricks ×2 · Kestra · Snowflake · MotherDuck/DuckDB ·
IOMETE — 15 studies total, 250+ screenshots viewed) is consolidated in §4 (all COMPLETE).

## 0. LAW — features are copied, CODE is never copied

- **VOY-EXC-LAW-01** Voyant studies competitors at the FEATURE level only. No competitor source
  code is copied, transpiled, or adapted. Every implementation is clean-room from our own specs
  (39 screen specs + RFP + `11-STACK-STANDARD.md`), and our code stays ours (open source).
- **VOY-EXC-LAW-02** Feature adoption from ANY vendor (including open-source ones such as Kestra
  or DuckDB) is recorded as `ADOPT / ADAPT / BUILD` in the vendor study with its license noted;
  embedding a licensed open-source ENGINE (e.g. Apache 2.0 Kestra) as a dependency is not code
  copying — it is dependency adoption, recorded explicitly in the RFP.
- **VOY-EXC-LAW-03** Every "better than" row below shall cite evidence (VOY/AC IDs + study doc §)
  in the RFP traceability matrix; a claim without evidence is deleted, never softened.

## 1. EXCEEDS register — Voyant is BETTER today (by design) than the named best-in-class

Format: capability | the vendor best we measured | why Voyant is better | evidence | source.

### 1.1 The platform laws (no competitor has these)

| Capability | Best measured | Voyant improvement | Evidence | Source |
|---|---|---|---|---|
| Dual-drive parity | Palantir AIP agents are agent-led; every other vendor is human-RBAC-only | EVERY feature is agent-driven AND human-driven at parity, one receipt shape both lanes | VOY-UIUX-D-01 · §1.1 table in all 39 specs | benchmark §0 · CR2–CR5 |
| REJECT-SELF (no self-approval) | Palantir "Requires AI Review" on Action Types is the nearest | enforced TWICE everywhere (affordance hidden from requester + service DENY with denial receipt); agents never approve their own merges, deploys, releases, tuning, guardrails | AC-AG-003 + per-screen gates | CR3 · CR5 ("no vendor hides the affordance or denies self-approval anywhere") |
| Receipts + forward-only undo | Palantir Action Log stores PKs only; revert is toast-only and dies after any later edit; Databricks audit has no before/after; CDP vendors receipt nothing | before/after + policy trace + lineage + undo handle per receipt; undo = INVERSE RECEIPT, never silent revert; conflict blocks undo | AC-15-003/006 · `15-receipts-ledger.md` | CR2 · CR3 · CR7 ("zero of 10 studied surfaces show a receipt ledger") |
| Fail-closed default | both Palantir & Databricks degrade per RBAC | policy-store outage → DENY (deny-overrides AEGIS), nothing optimistic-rendered, `unavailable` never fabricated | AC-09-002 · N-02 | CR3 · CR5 |
| Honest status semantics | vendors render optimistic defaults | `unavailable` / `STALE` / `unknown ≠ 0` / `desconocido` — stale never green, unknown never 0 | N-02 invariant | CR3 · CR5 |
| One codebase console+desktop+mobile | every vendor is web-SaaS only | Vue 3 + TS + Tauri 2, one codebase | `11-STACK-STANDARD.md` | benchmark §2.2 |
| LLM-agnostic | Adobe/Salesforce copilots locked to their models | zero model brands; "LLM (configurable, System Settings)" | VOY-UIUX-D-02 | CR7 |
| Sovereignty + statutory DSR clocks | nobody (CDPs delegate to OneTrust-class tools; Databricks/Palantir partial) | EC residency + cell-level sovereignty + LOPDP/GDPR clocks in the same screens, erasure human-only + per-destination receipts | AC-30-007/008 · 09-04 | benchmark §2.2 row · CR7 |

### 1.2 Governance & admin (CR2 — 28 screenshots viewed)

| Capability | Best measured | Voyant improvement | Evidence | Source |
|---|---|---|---|---|
| Approvals inbox | Palantir Approvals (task-based, persisted decision log); Databricks RFA (access-grants-only) | ONE queue for ALL decision classes with 4-payload diff + blast radius + lineage impact + policy trace + pattern→rule promotion | F-14-05…09 | CR2 |
| Audit → undo chain | Palantir revert toast-only | receipts compose with the audit feed into a forensic chain an auditor can invert | F-15-02/03/04 | CR2 |
| LLM config-as-config | neither vendor: no LLM config, no config receipts found | 18 is the audited config surface with receipts + judge pin ("an agent may not choose its judge") | F-18-02/03/06/07 | CR2 ("uncontested white space") |
| Budget alarms vs agents | Databricks budgets best-in-class for humans | agent-proof alarms (agent may request, never mute) + fail-closed quotas | AC-12-* · VOY-24-002 | CR2 · Audit A |
| Receipted preferences + ARCO export | nobody receipts preferences | every preference change a receipt; Export-my-data ARCO/LOPDP | F-16 | CR2 |
| Tool-delta preview at session scoping | Palantir scoped sessions exist (match) | PLUS a preview of exactly which tools the scoped session REMOVES before minting | AC-13-004 | CR2 |

### 1.3 Data ops (CR3 — 13 screenshots viewed)

| Capability | Best measured | Voyant improvement | Evidence | Source |
|---|---|---|---|---|
| Drift/quality REMEDIATION cards | neither vendor ships a first-class human remediation surface | agent root-cause → plan → human approve → receipt (shared component O-29) | VOY-05-903/904 · VOY-02-902…905 | CR3 |
| HITL around Palantir "Requires AI Review" | Palantir is the bar | we match it AND extend: REJECT-SELF on every draft/fix/definition/`auto-apply` | AC-AG-003 | CR3 |
| Receipted schedule changes | Databricks Jobs best runs UX | every schedule create/enable is an approval item + receipt; human-only run-as | VOY-19-* | CR3 |
| Saved Explorations + Compare Sets + pivot-to-linked | Genie beats Quiver on NL→SQL | our SQL workbench persists explorations as governed objects with receipts | AC-03-012 | CR3 |

### 1.4 Web Data suite vs Octoparse (CR4 — 5 screenshots viewed)

| Capability | Best measured | Voyant improvement | Evidence | Source |
|---|---|---|---|---|
| Agent-built scrapers with HITL | Octoparse AI Assistant + Cloud Agent Beta (auto-starts first run, ZERO gates) | agent drafts plan → CHECKS panel (blast radius · cost · robots.txt) → human decision → receipts | 06c · J4 | CR4 |
| Unattended runs | Octoparse runs them | approval-gated (agent may request, never self-schedule) | AC-06-008 · 19 | CR4 |
| Credentials/stealth | Octoparse markets stealth | human-only credential binding; stealth honestly labeled (`spec-only · gap`) — no CAPTCHA solving BY DESIGN | 06e · 09 §6 | CR4 |
| Install as grant request | Octoparse N/A; Databricks Apps raw grants | installing a data app = grant request, unpermitted tools invisible | 06f · 21 | CR4 |

### 1.5 Expansion verticals (CR5 — 18 screenshots viewed)

| Capability | Best measured | Voyant improvement | Evidence | Source |
|---|---|---|---|---|
| Eval-gated deployment | **verified absence**: no hard eval gate in Palantir; Databricks ungated too | CRUCIBLE FAIL blocks deploy for BOTH lanes, fail-closed, no override | VOY-26-002 | CR5 |
| Human-only typed-confirm deploys | both vendors run on raw grants | deploy/rollback/traffic-split/merge/restore/gold-label/PII policy/publish = typed confirm + REJECT-SELF | per-screen §4 | CR5 |
| Document gold-label + PII policy gates | both vendors weak on exactly this layer | agent proposes with confidence; human gold-labels (never self-verifies); PII policy human-only | VOY-25-004/005/006 | CR5 |
| Branch/PITR gates on Lakebase-class | Databricks wins the RAW feature (agent branches) | we match the feature AND gate it: merge/restore human-only, agent branches isolated, prod-write DENY | VOY-23-009 | CR5 |

### 1.6 CDP market (CR7 — 10 screenshots viewed)

| Capability | Best measured | Voyant improvement | Evidence | Source |
|---|---|---|---|---|
| Identity-merge approval + unmerge | Segment/Salesforce/Adobe/mParticle all merge automatically; NO merge gate anywhere; no unmerge (mParticle logs only) | agent proposes with evidence diff → human approves (REJECT-SELF); unmerge = inverse receipt | VOY-30-002/003 | CR7 ("unmatched by any mainstream CDP") |
| Per-cell consent sovereignty | Segment per-category consent | every attribute = provenance + freshness + consent; REVOKED cell leaves activation AND exports | VOY-30-001 | CR7 |
| DSR statutory clocks + erasure receipts | market shows status tables, explicit downstream non-guarantees | countdowns (LOPDP/GDPR) + `Ejecutar borrado` human-only + per-destination propagation receipts | VOY-30-007/008 | CR7 |

## 2. HONESTY corrections (our earlier claims that were WRONG — do not repeat in the RFP)

| Wrong claim | Truth | Source |
|---|---|---|
| "Vendors lack approval inboxes" | Databricks RFA Review queue AND Palantir Approvals both ship (with deadlines, decline reasons, decision logs) | CR2 |
| "Octoparse has no agent lane" | it does (AI Assistant + Cloud Agent Beta) — zero HITL, auto-starts; our delta is the GATES not the agent | CR4 |
| 26 spec: "no model-registry/serving route is mounted" | `/ml` + `/features` routers ARE live (`apps/core/api.py:80,91`) | T-01 adjudication |
| 27 spec: "no vector engine exists in the repo" | `apps/search/api.py` semantic search + index live | T-02 adjudication |
| 19 mock: `cron`-triggered run shown | scheduler storage-only; no affordance may imply a firing cron | T-03 adjudication |
| Multi-approver UI shown | `required_approvers_count` = 1 enforced; never display as functional | T-04/G-04 |

## 3. MUST-MATCH register (vendors are ahead — the RFP closes these)

| Gap | Who is ahead | RFP action | Evidence row |
|---|---|---|---|
| Auto-classification / governed tags scan | Databricks + Palantir CBAC | classification scan + tag propagation (09) | benchmark §2.1 |
| Connector breadth (300+/700+ destinations) | Segment/Adobe/CDP class | adapter partner-program vs open-protocol decision (30/02) | CR7 delta 1 |
| Template catalog depth (690+) | Octoparse | template seeding + EC public-sector bundles | CR4 |
| NL→SQL + scheduled NL analytics | Databricks Genie | Genie-class NL→viz in 03/11 + agent digests | CR3 · benchmark §2.1 |
| Lakebase raw branching/PITR | Databricks | build 23 to parity + our gates (§1.5) | CR5 |
| Predictive scoring (churn/propensity) | all CDPs | scores via 26/08 as audience criteria (30) | CR7 delta 2 |
| Real-time scale proof (Profile API <50 ms) | Segment/Data Cloud | pin SLOs in RFP §5 non-functional (currently `[unverified]`) | CR7 delta 3 |
| Workflow runs matrix + Gantt + error taxonomy | Databricks Jobs | match in 19 | CR3 |
| Palantir OMA object-type admin + Action Log depth | Palantir | match object/action authoring UX in 04 | CR3 |
| Identity provenance UX (per-identifier, link provenance, consolidation KPI) | Segment/Adobe/Salesforce | match in 30 inspector | CR7 delta 5 |

## 4. Study wave results — 15 of 15 COMPLETE (2026-12-16)

| Study | Screens | Shots viewed | One-line verdict | Doc |
|---|---|---|---|---|
| CR1 agent & mission | 00/01/07/08/24 | 25 | eval-gated activation = confirmed exceed (zero vendor gates on eval); budget enforcement = must-match | competitive/CR1 |
| CR2 governance & admin | 09/12–18 | 28 | both vendors HAVE approval inboxes — our delta is ONE queue for all decisions + receipts | competitive/CR2 |
| CR3 data ops | 02–05/10/19/20/22 | 13 | remediation cards = open water; Palantir "Requires AI Review" is the bar we beat | competitive/CR3 |
| CR4 web data suite | 06 suite | 5 | Octoparse HAS agent lanes (zero HITL) — our gates are the delta | competitive/CR4 |
| CR5 expansion | 23/25–28 | 18 | no vendor eval-gates deploys — CRUCIBLE unique; Lakebase raw features = must-match | competitive/CR5 |
| CR6 collab & security | 11/21/29/30/31/32 | 24 | Databricks clean rooms gate CODE not OUTPUT — k-anonymity release wins | competitive/CR6 |
| CR7 CDP market | 30 | 10 | no CDP has merge approval, DSR clocks, or per-cell consent | competitive/CR7 |
| V1 Palantir Foundry core | 02/03/05/09/11/15/19/21/22/32 | 20 | Quiver card canvas · Pipeline Proposals tab · live workflow debugger = best authoring UX seen | vendor/palantir-foundry-core |
| V2 Palantir AIP + Gotham | 01/07/08/14/24/28/29 | 18 | staged actions · proposal-review screen · trace→lineage = adopt; our 14/15/29 have NO Palantir equivalent | vendor/palantir-aip-gotham |
| V3 Databricks platform core | 02/03/05/09–12/19–23/31/32 | 18 | RBAC-not-HITL except clean-room approval runs + listing requests; undo = snapshot/git never receipts | vendor/databricks-platform-core |
| V4 Databricks AI stack | 03/07/08/24–27 | 20 | ASK guardrail verdict · scorer UI · trace waterfall · budgets block-usage = adopt; HITL opt-in vs our constitutional | vendor/databricks-ai-stack |
| Kestra adoption | 19/06e/10/20 | 10 | **ADOPTED** — 10 ADOPT / 11 ADAPT / 4 BUILD; Apache-2.0 core verified | vendor/kestra-adoption-study |
| Snowflake platform | 02/05/19/21/25/31 | 20 | IS_AGENT_ACTIVATED agent-aware policy + freshness contracts + Pareto eval UI = adopt | vendor/snowflake-platform |
| MotherDuck + DuckDB | 03/11/19/20/23/27 | 16 | Flights scheduler that FIRES · Instant SQL · hypertenancy cost isolation; RBAC-lite gap register | vendor/motherduck-duckdb |
| IOMETE K8s lakehouse | 05/09/19/20/22 | 12 | admission-controlled scheduling · pre-flight risk rating · plan-level policy enforcement | vendor/iomete-k8s-lakehouse |

### 4.1 Adoption decisions (features, NEVER code — VOY-EXC-LAW-01/02)

| Decision | Source | Effect on the build |
|---|---|---|
| **Kestra Apache-2.0 execution plane ADOPTED as a Voyant dependency** | Kestra study | PKG-W1 becomes an adapter package; 19/06e schedules become REAL; trigger-enable = approval item; Vault-only secrets; Kestra UI never embedded (D-02) |
| DuckDB embedded engine for the Tauri desktop + dual-execution local/cloud routing | MotherDuck/DuckDB | 20/23 |
| Lane-aware AEGIS policy class (Snowflake `IS_AGENT_ACTIVATED` pattern) | Snowflake | 09 · makes D-01 enforceable at policy level |
| Admission-controlled scheduling + pre-flight risk rating + plan-level policy enforcement | IOMETE | 19/07/09 |
| In-flight agent interrupt on `ASK`-style guardrail verdict | V4 | 07/24 |
| Proposal-review screen + staged-by-default actions + graduated auto-close | V2 | 14/01 target shape |
| Quiver-style typed card canvas + Pipeline Proposals tab + workflow live debugger | V1 | 03/11 · 05 · 07/24 |
| `llms.txt` + `.md` screen-spec mirrors for agent-readable docs | Snowflake | docs |

### 4.2 Consolidated best-of-each picks (RFP must-match rows added to §3)

| Pick | Source | Target |
|---|---|---|
| Real firing-scheduler semantics: next-fire, runs history, version-pinned runs | Kestra + Snowflake Tasks + Flights + IOMETE (4 vendors agree) | 19/06e |
| Runs matrix + Gantt + error taxonomy + repair semantics | Databricks + Kestra | 19 |
| Budget enforcement: block-usage, per-user/agent thresholds, webhooks | Databricks + MotherDuck | 12/24 |
| Column-level lineage + permission-filtered audit views | Databricks + Palantir | 09/15 |
| Auto-classification scan → tags → policy loop | Databricks + Snowflake + IOMETE | 09 |
| Plan-before-execute agent contract w/ risk rating | IOMETE + Databricks ASK | 07 |
| Scorer dialog + built-in judges + pass/fail scorecards + Pareto cost-vs-quality | Databricks + Snowflake | 08/26 |
| Trace waterfall + feedback column + trace→data-version lineage | Databricks + Palantir | 24 |
| IDP side-by-side + per-field citations + Generate Schema + review tables | Databricks + Snowflake | 25 |
| Registry alias chips + deploy approval w/ activity log + named versions | Databricks + Snowflake | 26 |
| Retrieval-quality eval loop | Databricks | 27 |
| Marketplace packaging: versioned products, drafts, install counts, multi-store | Palantir Foundry | 21/06f |
| Export semantic modes: mirror / incremental / truncate-on-snapshot | Palantir Foundry | 02/21 |
| Freshness-contract vocabulary: target lag / current lag / last refresh | Snowflake | 05/10 |
| Pipe health page: copy history, success rates, missed-file reload | Snowflake | 02 |
| Instant SQL as-you-type w/ CTE click-through | MotherDuck | 03/32 |
| Per-principal isolated compute + agent cost isolation | MotherDuck | 20/24 |
| Snapshot / PITR / UNDROP taxonomy | MotherDuck + Databricks Lakebase | 23 |
| Clean-room policy vocabulary: DP budgets, template security scans | Snowflake | 31 (keep raw-rows-never-leave) |
| Env-separated release mgmt: dev→test→prod promotion | Palantir Foundry | 05/21 |
| Live workflow debugger: preview on a real object, watch its path | Palantir Foundry | 07/19/24 |

## 5. Screen-prune note (user mandate: screens are PRUNED after the study)

When §4 completes, the 38-screen set is pruned against (a) the overlap adjudication
(`2026-12-16-overlap-adjudication.md` §2 single-owner rows — merge candidates like the 06-suite
shared components), (b) this register's must-match rows (anything requiring a NEW surface vs an
extension of an existing screen), and (c) the vendor studies' no-equivalent rows. Prune happens
in the docs only, before the RFP is finalized. **No code.**

## 6. Changelog

- 2026-12-16 · v2 · CONSOLIDATED: all 15 studies complete. §4 rewritten as the study-wave results
  (15 rows), §4.1 adoption decisions (Kestra execution plane ADOPTED per user mandate "use what
  they already built"), §4.2 consolidated best-of-each picks (21 must-match rows). Benchmark §2.1
  dead-path sync recorded (6 paths → live replacements).
- 2026-12-16 · v1 · created (sources: CR2/CR3/CR4/CR5/CR7 + benchmark §2.1/§2.1a/§2.2 + Palantir
  §8 + Audits A–D). 30 exceeds rows · 6 honesty corrections · 10 must-match rows · 9 pending
  studies. Law §0 recorded per user mandate ("we copy the FEATURES, we do not copy the CODE").
