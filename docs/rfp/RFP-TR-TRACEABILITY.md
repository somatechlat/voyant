# VOYANT RFP — TRACEABILITY ROLLUP (chapter → spec → mockup → evidence)

**Document ID:** VOYANT-RFP-TR-2026-12-16
**Status:** **FINAL** — closes the platform-RFP doc set (docs only · zero code · no git ops)
**Date:** 2026-12-16 · **Compliance:** ISO/IEC/IEEE 29148:2018
**Parents:** `docs/rfp/2026-12-16-RFP-00-MASTER.md` (framework, laws, delivery map, changelog) ·
`docs/rfp/screens/RFP-S*.md` (36 chapters) · `docs/design/screens/*.md` (36 normative annexes) ·
`docs/rfp/RFP-DM-DATA-MODELS.md` · `docs/rfp/RFP-CL-CODING-LAYER.md` · `docs/rfp/RFP-AS-AUDIT-SERIES.md` ·
`docs/design/research/2026-12-16-overlap-adjudication.md` · `docs/design/research/2026-12-16-SCREEN-PRUNE.md` ·
`docs/design/research/2026-12-16-exceeds-register.md` · `docs/design/research/leading-systems-benchmark.md` ·
`docs/design/research/competitive/CR1…CR7*.md` · VOY-DESIGN-08 (clone-anatomy benchmark) ·
`docs/plans/2026-12-16-IMPLEMENTATION-PLAN.md` · `docs/rfp/2026-12-16-RFP-SCOPE-APPROVED.md` (pillars).

**Method (read this first):** every count, ID range and mapping below was extracted **programmatically**
(python/grep sweeps over the parent files — §2 row counts per chapter file; VOY-\*/AC-\* register IDs per
annex with `…` range shorthand expanded, zero-padding normalized and the re-homed families 06A/06E→06 and
06F→21 included per SCREEN-PRUNE P-01/P-03; evidence tokens per chapter; O/G/T owner columns from
overlap-adjudication §2/§3/§4; layer-row chapters from the RFP-DM/CL/AS Binding columns; PLAN-M\* shalls from
IMPLEMENTATION-PLAN §7). **No ID was invented** — every ID cited here exists in its named source. Where
sources disagree, this rollup reports the disagreement (§5.3) and does not silently pick a winner except
where a recorded lead ruling decides it.

**Doc gates:** ≤650 lines · zero model-brand strings (D-02) · no raw hex · no mermaid · no TODO/stub text.

---

## §1 How to read this rollup

### §1.1 ID grammar

| ID shape | Meaning | Source of truth |
|---|---|---|
| `RFP-Snn-NNN` | Chapter requirement row (chapter §2) | `docs/rfp/screens/RFP-S*.md` |
| `VOY-UIUX-F-{nn}[-x]-NN` | Screen UX-feature register row (re-homed families: F-06A/F-06E live under chapter 06, F-06F under chapter 21) | `docs/design/screens/NN-*.md` |
| `VOY-{nn}-NNN` | Screen requirement register row (base) | annex `NN-*.md` |
| `VOY-{nn}-9NN` | 9xx extension-register rows (scheme per lead ruling `901…-907`) | annex `NN-*.md` |
| `AC-{nn}-NNN` / `AC-{nn}-9NN` | Acceptance criterion (twin obligation or gate proof) | annex `NN-*.md` |
| `AC-AG-001…007` | Shared agent-law ACs (AG family; chapters cross-reference 001/002/003/005) | `docs/design/09-AGENTIC-ADMIN.md` §9 + screen annexes (001/002/003/005/006) |
| `RFP-NF-NNN` | Cross-chapter non-functional row | chapters + RFP-DM/AS bindings |
| `PKG-*` · `M0–M7` · `PLAN-Mx-0y` | Delivery package · milestone · milestone shall | IMPLEMENTATION-PLAN §5/§7 |
| `O-NN` | Single-owner capability (one owner chapter; others deep-link or read-only) | overlap-adjudication §2 |
| `G-NN` | Gate/guard ruling (who may pass a gate, under what condition) | overlap-adjudication §3 |
| `T-NN` | Truth ruling (two artifacts disagree; one is wrong) | overlap-adjudication §4 |
| `CR1…CR7` | Competitive studies | `docs/design/research/competitive/` |
| `crn_NN[_slug]` | Finding ID inside CR2–CR7 (CR1 has none — cite CR1 by section) | CR docs |
| `benchmark §N` | leading-systems-benchmark sections: §0 · §1 · §2 · §2.1 · §2.1a · §2.2 · §3 · §4 · §5 · §6 | `leading-systems-benchmark.md` |
| `register §N` | exceeds-register sections: §0 · §1.1–§1.6 · §2 · §3 · §4 · §4.1 · §4.2 · §5 · §6 | `exceeds-register.md` |
| `08 §N` | VOY-DESIGN-08 clone-anatomy doc, section N (chapter shorthand) | VOY-DESIGN-08 |
| `mc#N` | Must-clone #1…#20 — VOY-DESIGN-08 §8 consolidated list (all 20 items verified) | VOY-DESIGN-08 §8 |
| `V1–V4` | Vendor evidence classes (canonical class names live in the register) | `register §4.2` |
| honesty markers | `spec-only · gap` · `[verified]` · `[unverified]` · `[inferred]` · `REQUIRED` — see §5.1 | RFP-DM §5 · chapters §4/§5 |

### §1.2 Evidence classes (§2 "evidence" column)

- `CRn` — the chapter cites the study **by section** (CR1 carries no `cr1_*` finding IDs; cite `CR1 §00/§0b/§01` style).
- `+cr*_NN` — the chapter cites **named finding IDs** (e.g. `cr3_14_cdc_verify`, `cr4_01`). All cited findings
  were verified to exist in their CR doc; densest registers are CR3 (cr3_01…cr3_17), CR4 (cr4_01…cr4_05),
  CR6 (cr6_01…cr6_25), CR7 (cr7_01…cr7_10).
- `b§N` — benchmark section · `r§N` — register section · `mc#N` — VOY-DESIGN-08 §8 must-clone item.
- `V1`–`V4` — vendor class evidence per `register §4.2` (class names not spelled out here: D-02 string gate).

### §1.3 Ranges and totals

- §2 range shorthand: `F-nn-…` = `VOY-UIUX-F-nn-…`; `nn-9nn` = `VOY-nn-9nn`. `(−16)` = that ID is
  retired/absent (lead ruling). `†` = PKG-X screens — package milestone **M7** per RFP-00 §8 v1.1.
- Corpus totals (programmatic, distinct numeric IDs, padding-normalized):
  **36 chapters · 551 §2 requirement rows · 467 VOY-\* register IDs · 572 AC-\* IDs** across the 36 annexes.
  **Every annex ID is cited by its chapter (0 uncovered).** 38 screen mockups exist (06 carries hub+cloud
  mocks, 21 carries marketplace+data-hub mocks) — PLAN-M7-01's "38 screens" reconciles to these 38 mocks.

---

## §2 Master index — 36 chapters (chapter → pillar → PKG/M → spec → mockup → evidence)

| Screen | Pillar | PKG/M | §2 rows | VOY range | AC range | Primary mockup anchor | Evidence classes |
|---|---|---|---|---|---|---|---|
| **00** shell-navigation | P10 (+P1, P9) | PKG-F · M0 | 12 | F-00-01…-12 | AC-00-001…-012 | `00-shell-navigation.html` | CR1+CR3+CR5 · b§2.1a/b§2.2 · r§1.1 · mc#12/18 · V1+V4 |
| **01** mission-control | P2 | PKG-A · M3 | 17 | F-01-01…-18 (−16) | AC-01-001…-017 | `01-mission-control.html` | CR1+CR3+CR5 · r§1.1/r§3 · mc#12/14/18 |
| **02** sources-jobs | P3 | PKG-D · M2 | 20 | 02-901…-907 · F-02-01…-14 | AC-02-001…-014 · AC-02-901…-907 | `02-sources-jobs.html` | CR3+CR5 · b§2.1a/b§2.2 · r§1.1/r§3/r§4 · mc#3/5/8/12/18/20 |
| **03** sql-search | P3 | PKG-D · M2 | 17 | 03-901…-902 · F-03-01…-04 | AC-03-001…-015 · AC-03-901…-902 | `03-sql-search.html` | CR1+CR3 · b§2.2 · r§1.1/r§1.3/r§3/r§4.1 · mc#1/3/5 |
| **04** ontology | P3 | PKG-D · M2 | 25 | 04-901…-905 · F-04-01…-05 | AC-04-001…-020 · AC-04-901…-905 | `04-ontology.html` | CR3 · b§2.1a · r§1.1/r§3 · mc#1/3/11/12 |
| **05** pipelines-versioning | P3 | PKG-D · M2 | 25 | 05-901…-907 · F-05-01…-04 | AC-05-001…-018 · AC-05-901…-907 | `05-pipelines-versioning.html` | CR3 · b§2.1a · r§1.1/r§3/r§4.1/r§4.2 · mc#3/11 |
| **06** scraper | P4 | PKG-W/W1 · M4 | 20 | F-06-01…-06 · F-06A-01…-06 · F-06E-01…-08 | AC-06-001…-009 · AC-06A-001…-010 · AC-06E-001…-010 | `06a-scraper-hub.html` + `06e-scraper-cloud.html` | CR2+CR3+CR4+CR5+CR7 · +cr*_NN · b§1/b§3 · r§1.1/r§1.2/r§1.4/r§4.2 |
| **06b** scraper-templates | P4 | PKG-W/W1 · M4 | 6 | F-06B-01…-06 | AC-06B-001…-009 | `06b-scraper-templates.html` | CR4+CR5 · b§1/b§3 · r§1.1/r§1.2/r§1.4/r§4.2 · V2 |
| **06c** scraper-web-agent | P4 (+P1) | PKG-W/W1 · M4 (+PKG-D · M2) | 7 | F-06C-01…-07 | AC-06C-001…-010 | `06c-scraper-web-agent.html` | CR2+CR3+CR4+CR5+CR7 · +cr*_NN · r§1.1/r§1.2/r§1.4/r§4.2 · V1+V2 |
| **06d** scraper-builder | P4 | PKG-W/W1 · M4 | 8 | F-06D-01…-08 | AC-06D-001…-012 | `06d-scraper-builder.html` | CR4 · +cr*_NN · b§3 · r§1.1/r§1.4/r§4.2 · mc#4/7 · V1 |
| **07** agents-mcp-capsules | P2 | PKG-A/Ax · M3 | 12 | F-07-01…-12 | AC-07-001…-015 | `07-agents-mcp-capsules.html` | CR3+CR5 · r§1.1/r§1.4/r§4.2 · V2 |
| **08** ml-evals | P2 | PKG-A/Ax · M3 | 13 | 08-901…-908 · F-08-01…-05 | AC-08-001…-009 · AC-08-901…-908 | `08-ml-evals.html` | CR3+CR5 · r§1.1/r§1.4/r§4.2 · V4 |
| **09** governance-lineage | P1 (+P6) | PKG-G · M1 | 23 | F-09-01…-07 | AC-09-001…-023 | `09-governance-lineage.html` | CR2+CR3+CR5+CR7 · b§2.1/b§2.2 · r§1.1/r§4.1/r§4.2 · V1+V2 |
| **10** streaming-alerting | P5 (+P6) | PKG-O · M5 | 21 | 10-901…-905 · F-10-01…-04 | AC-10-001…-015 · AC-10-901…-905 | `10-streaming-alerting.html` | CR2+CR5+CR6+CR7 · b§2.1/b§2.2 · r§1.1/r§4.1/r§4.2 · V2 |
| **11** workspaces-dashboards | P5 (+P6) | PKG-X · M7 † | 21 | 11-901…-907 · F-11-01…-03 | AC-11-001…-013 · AC-11-901…-907 | `11-workspaces-dashboards.html` | CR5+CR6+CR7 · b§2.1 · 08§4 · r§1.1/r§4.1/r§4.2 · V2 |
| **12** admin-settings | P6 | PKG-X · M7 † | 15 | F-12-01…-15 | AC-12-001…-015 | `12-admin-settings.html` | CR2+CR5+CR6+CR7 · b§2.1 · r§1.1/r§4.2 · V3+V4 |
| **13** auth-permissions | P1 (+P2, P6) | PKG-G · M1 | 15 | F-13-01…-13 | AC-13-001…-008 | `13-auth-permissions.html` | CR6+CR7 · b§2.2 · r§1.1/r§4.2 · V1+V2+V3+V4 |
| **14** approvals-inbox | P1 (+P2) | PKG-G · M1 | 17 | F-14-01…-13 | AC-14-001…-011 | `14-approvals-inbox.html` | CR2+CR5+CR7 · b§2.2 · r§1.1/r§4.2 · V2 |
| **15** receipts-ledger | P1 | PKG-G · M1 | 13 | F-15-01…-13 | AC-15-001…-011 | `15-receipts-ledger.html` | CR2+CR3+CR5+CR7 · r§1.1/r§4.2 |
| **16** profile-account | P6 | PKG-X · M7 † | 7 | F-16-01…-07 | AC-16-001…-010 | `16-profile-account.html` | CR2+CR7 · r§1.1/r§1.2/r§1.6 |
| **17** users-roles | P6 | PKG-X · M7 † | 10 | F-17-01…-10 | AC-17-001…-011 | `17-users-roles.html` | CR2+CR3+CR5 · b§0 · r§1.1/r§3 |
| **18** system-settings | P6 | PKG-X · M7 † | 10 | F-18-01…-10 | AC-18-001…-011 | `18-system-settings.html` | CR2+CR3+CR5 · r§1.1/r§1.2/r§1.5 |
| **19** workflows-scheduler | P5 | PKG-O · M5 (+PKG-W1 · M4 firing) | 13 | 19-001…-013 | AC-19-001…-015 | `19-workflows-scheduler.html` | CR3+CR4 · r§1.1/r§1.3/r§1.4/r§2/r§3 |
| **20** compute-runtime | P5 | PKG-O · M5 | 14 | 20-001…-014 | AC-20-001…-016 | `20-compute-runtime.html` | CR2+CR3+CR4+CR5 · r§1.1/r§1.2/r§1.4/r§1.5/r§3/r§4.2 · V3 |
| **21** data-sharing-marketplace | P9 | PKG-X · M7 | 23 | 21-001…-012 · 21-901…-903 · F-06F-01…-08 | AC-21-001…-012 · AC-21-901…-903 · AC-06F-001…-010 | `21-data-sharing-marketplace.html` + `06f-scraper-data-hub.html` | CR2+CR3+CR4+CR5+CR6+CR7 · +cr*_NN · b§0/b§2/b§2.1/b§2.1a · r§1.1/r§1.4/r§1.5/r§3/r§4/r§4.2 · V1+V2+V3+V4 |
| **22** monitoring-data-quality | P5 | PKG-O · M5 | 13 | 22-001…-013 | AC-22-001…-013 | `22-monitoring-data-quality.html` | CR2+CR3+CR5+CR6+CR7 · b§2/b§2.1/b§2.1a · r§0/r§1.1/r§3/r§4.2 · V1+V2+V3+V4 |
| **23** databases | P7 | PKG-V1 · M6 | 12 | 23-001…-012 | AC-23-001…-012 | `23-databases.html` | CR3+CR5+CR6 · b§2.1a · r§1.1 |
| **24** agent-ops | P2 (+P6, P10) | PKG-A · M3 | 15 | 24-001…-015 | AC-24-001…-015 | `24-agent-ops.html` | CR2+CR3+CR5+CR6+CR7 · b§2.1/b§2.1a · r§0/r§1.1/r§3/r§4.2 · mc#14 · V2+V3+V4 |
| **25** document-intelligence | P7 | PKG-V2 · M6 | 16 | 25-001…-016 | AC-25-001…-016 | `25-document-intelligence.html` | CR2+CR3+CR5+CR6+CR7 · b§2.1/b§2.1a · r§0/r§1.5/r§4/r§4.2 |
| **26** models-serving | P7 | PKG-V3 · M6 | 18 | 26-001…-013 · 26-901…-905 | AC-26-001…-013 · AC-26-901…-905 | `26-models-serving.html` | CR3+CR5 · b§2.1/b§2.1a · r§0/r§1.1 |
| **27** retrieval-ai-functions | P7 | PKG-V2 · M6 | 13 | 27-001…-013 | AC-27-001…-013 | `27-retrieval-ai-functions.html` | CR2+CR3+CR5+CR7 · b§2.1/b§2.1a · r§1.1/r§4.2 · mc#5/12 · V4 |
| **28** app-studio | P8 | PKG-V4 · M6 | 16 | 28-001…-016 | AC-28-001…-016 | `28-app-studio.html` | CR2+CR3+CR4+CR5 · b§2.1a/b§2.2 · r§1.1/r§1.4/r§1.5/r§4.2 · mc#10/11 · V2 |
| **29** security-ops | P8 | PKG-V5 · M6 | 17 | 29-001…-017 | AC-29-001…-017 | `29-security-ops.html` | CR2+CR3+CR4+CR5+CR6 · b§2.1/b§2.1a · r§1.1/r§1.4/r§1.5/r§4/r§4.2 · mc#12/14/18 |
| **30** customer-data-platform | P8 | PKG-V5 · M6 | 15 | 30-001…-015 | AC-30-001…-015 | `30-customer-data-platform.html` | CR2+CR3+CR5+CR7 · b§2.1a · r§1.1/r§1.4/r§1.6/r§3 · mc#16 |
| **31** clean-rooms | P8 | PKG-V6 · M6 | 16 | 31-001…-016 | AC-31-001…-016 | `31-clean-rooms.html` | CR2+CR3+CR5+CR6+CR7 · b§2.1a/b§2.2 · r§1.1/r§1.5/r§4/r§4.2 · mc#15/18 |
| **32** notebooks | P8 | PKG-V6 · M6 | 16 | 32-001…-016 | AC-32-001…-016 | `32-notebooks.html` | CR2+CR3+CR5 · r§1.1/r§1.5/r§4.2 · mc#3/4/7/12/14 · V4 |

**Column notes.** Pillar names per `2026-12-16-RFP-SCOPE-APPROVED.md` §1: P1 Trust core · P2 Agent platform ·
P3 Data ops · P4 Web Data suite · P5 Ops · P6 Governance & admin · P7 Verticals A · P8 Verticals B ·
P9 Distribution & parity · P10 Non-functional + audit series. ⚠ = evidence pointer recorded but not
resolvable in its cited source (see §5.2-5 row 5). §2 row counts sum to **551**; VOY ranges cover **467**
distinct IDs; AC ranges cover **572** distinct IDs (the milestone partition in §6.1 reproduces both totals
exactly, which closes the index).

---

## §3 Layer-doc coverage (RFP-DM / RFP-CL / RFP-AS rows → chapters)

### §3.1 RFP-DM-DATA-MODELS — 30 rows (chapters from the Binding column; `all` = platform-wide row)

| Row | Chapters | Binding anchor (abridged) |
|---|---|---|
| RFP-DM-001 | all 36 | Postgres sole system of record — `12-ENGINEERING-STACK` §1.1 · RULES §10 |
| RFP-DM-002 | all 36 | DuckDB embedded-analytics-only, dev-grade labeled |
| RFP-DM-003 | all 36 | MinIO/S3 objects only — SYSTEM-ARCHITECTURE §1 |
| RFP-DM-004 | 10 · 22 | Kafka event streams, never mutation history |
| RFP-DM-005 | all 36 | Secrets only in Vault — RFP-NF-003 · kestra study §3/§8 R4 |
| RFP-DM-006 | 15 | Receipt rows, O-13 |
| RFP-DM-007 | all 36 | Object-model binding law (this doc §1) |
| RFP-DM-008 | 15 | Receipt write law — RFP-NF-002 · VOY-15-\* |
| RFP-DM-009 | 15 | Receipt immutability, O-13 |
| RFP-DM-010 | 15 · 09 | Receipt law ↔ audit explorer |
| RFP-DM-011 | 15 · 04 | Action-executor receipts (verified path) · 15 §1 gaps |
| RFP-DM-012 | 14 | Approval states (4 values verified) · VOY-UIUX-F-14-12 |
| RFP-DM-013 | 14 | AC-14-010 · 14 §5 |
| RFP-DM-014 | 14 | Multi-approver gap b — G-04 · O-43 |
| RFP-DM-015 | 14 | Self-approval guard — T-05 REQUIRED fix |
| RFP-DM-016 | 09 | Policy enforcement — RFP-NF-001 |
| RFP-DM-017 | 09 | ABAC builder — VOY-UIUX-F-09-06/AC-09-022 |
| RFP-DM-018 | all 36 | Engine adoption row — RFP-NF-004 |
| RFP-DM-019 | 09 | Lineage models, O-30 |
| RFP-DM-020 | 09 | trust.lineage extension (verified absent in code) |
| RFP-DM-021 | 09 · 13 | Session/credential model — RFP-NF-008 · 09/13 specs |
| RFP-DM-022 | 05 | Datasets/versions models, O-28 |
| RFP-DM-023 | 05 | Versions/runs API, O-28 |
| RFP-DM-024 | 05 | Release model · 05 spec |
| RFP-DM-025 | 07 · 13 · 24 | Agent sessions & grants — AC-AG-004 · gateway |
| RFP-DM-026 | 21 | Capsule install grant-request — O-32 |
| RFP-DM-027 | 19 (+06 family) | Schedule records — O-23 · T-03 |
| RFP-DM-028 | 30 · 09 | DSR clocks — PLAN-M1-04 · VOY-30-008 (erasure live) |
| RFP-DM-029 | 30 | Identity & consent per cell — VOY-30-001…003 |
| RFP-DM-030 | 08 | Eval outcomes — O-03 · O-04 |

Object-owner subsections (DM §2): §2.1 Receipts → **15** · §2.2 Approvals → **14** · §2.3 Policy decisions →
**09** · §2.4 Lineage → **09** · §2.5 Datasets/versions/runs → **05** · §2.6 Agent sessions & grants →
**07/13/24** · §2.7 Schedules → **19** · §2.8 DSR clocks → **30/09** · §2.9 Identity & consent → **30** ·
§2.10 Eval outcomes → **08**. (DM §6 deep-link table agrees with this map.)

### §3.2 RFP-CL-CODING-LAYER — 28 rows (platform coding law; every chapter is in scope)

| Rows | Chapters | Law family |
|---|---|---|
| CL-001 · 002 · 025 | all 36 | Module anatomy + router/tool exposure + packaging (`12-ENGINEERING-STACK` §1.1) |
| CL-003 | all 36 (15 home) | Receipt on every mutating endpoint |
| CL-004 | all 36 (14 home) | REJECT-SELF enforced ONLY by the PKG-G approval service |
| CL-005 · 006 · 014 | all 36 | Honesty discipline: `spec-only · gap` labels · "works" definition · no shims/fakes/stubs |
| CL-007 · 008 | all 36 | Dual-drive parity: REST + MCP tool + CLI verb, same artifact + receipt shape |
| CL-009 · 010 · 011 | all 36 | Test laws: every AC → automated test (4,369-node harness) · Playwright gate sweeps · component states |
| CL-012 · 013 · 024 | all 36 | Licenses recorded · competitor code never copied (VOY-EXC-LAW-01) · ADR for stack deviation |
| CL-015 · 016 | all 36 | Fail-closed defaults, no silent degradation · migrations-first discipline |
| CL-017 | all 36 (18 home) | Zero model-brand strings in product surfaces/docs (D-02) |
| CL-018 · 019 · 020 | all 36 | Design tokens · Spanish-canonical copy · §4 button register 1:1 |
| CL-021 · 022 · 023 | all 36 | Two-party QC · zero AI attribution in commits · A2A claim discipline |
| CL-026 · 027 · 028 | all 36 | OTEL spans on receipts/traces · doc gates green at every merge · features-in-code registry |

### §3.3 RFP-AS-AUDIT-SERIES — 24 rows (audit gates; A1–A4 sweep the whole set)

| Rows | Chapters | Audit law |
|---|---|---|
| AS-001 | all 36 (§6 exits) | No milestone exits until A1–A4 are green with archived evidence |
| AS-002 · 003 | all 36 | A1 ownership audit: one owner per O-row; shared components O-06 · O-29 · O-44 · O-45 (24 · 02/05 · 00 · 02) |
| AS-004 · 005 | all 36 | A2 re-measures every numeric claim; lints the RFP set's own claims |
| AS-006 · 007 · 008 | all 36 | A3 seven gate classes + REJECT-SELF **both** enforcement sites + honesty-marker inventory |
| AS-009 · 010 · 011 | all 36 | AC sweep counts · end-to-end Playwright per HITL gate · UI↔spec button parity |
| AS-012 | all 36 | The 505 measured REST endpoints stay green at every merge |
| AS-013 · 014 | all 36 | Two-party QC PASS/FAIL/BLOCKED · runtime verifiers (benchmark · circuit-breakers · vault · discovery) |
| AS-015 · 016 · 017 | all 36 | Doc gates · model-brand string sweep fails builds · ID-uniqueness sweep over the full RFP set |
| AS-018 | 15 | Undo-tool-absence sweep: no gateway catalog entry is an undo tool |
| AS-019 | 19 (+06 family · 27 · 29 · 32) | Scheduler gap label held verbatim (see §5.2-1) |
| AS-020 | 16 (+30 · 11 · 22) | SLO claims: Profile API latency · audience recompute cadence (see §5.2-7) |
| AS-021 | all 36 | Marker cleanup / gate failures / unresolved ambiguities appended to the log |
| AS-022 | 14 | M1 does not exit while T-05 is unimplemented |
| AS-023 | 14 (12 · 09 via G-04/T-04) | Multi-approver must never appear functional while count = 1 |
| AS-024 | all 36 | Audit verdicts reproducible (command + counts stored) |

---

## §4 Adjudication register (O/G/T rows → chapters)

Owner chapter per overlap-adjudication §2/§3/§4 OWNER column. Non-owner chapters show a read-only view or
deep link — never a second control (single-owner rule). Full chapter fan-out for each row is in the
chapters' §6 ownership tables.

### §4.1 O-rows — single-owner capability map (46)

| Row | Owner | Capability | Row | Owner | Capability |
|---|---|---|---|---|---|
| O-01 | 01 | Global Freeze / Lift (tenant) | O-24 | 22 | Expectations / checks object |
| O-02 | 07 | Per-agent suspend/kill lifecycle | O-25 | 22 | Freshness signal |
| O-03 | 07 | Agent activation decision | O-26 | 10 | Notification-ack vs incident-ack |
| O-04 | 08 | Eval gate truth (CRUCIBLE) | O-27 | 22 | Detection → incident link |
| O-05 | 01 | Session replay / forensics | O-28 | 05 | Run record / replay semantics |
| O-06 | 24 | Tool-call / policy trace row | O-29 | 02 · 05 | Drift/remediation card (shared component) |
| O-07 | 24 | Spend measurement (agent/LLM dim.) | O-30 | 09 | Lineage graph |
| O-08 | 20 | Spend measurement (compute dim.) + cost attribution | O-31 | 21 | Governed outbound export |
| O-09 | 12 | Budgets / alarms / quotas policy | O-32 | 21 | Install / capsule grant-request flow |
| O-10 | 12 | Quota-tier write | O-33 | 31 | Clean-room creation |
| O-11 | 14 | Approvals queue + decision verbs | O-34 | 02 | Credential lifecycle UI (type split) |
| O-12 | 14 | `Amend` semantics | O-35 | 06 | Run form (scraper) |
| O-13 | 15 | Receipts ledger + undo | O-36 | 06d | Validation run-gate (scraper) |
| O-14 | 09 | Audit log explorer | O-37 | 06d | Workflow persistence/export (scraper) |
| O-15 | 15 | Evidence-pack export (J5) | O-38 | 06b | Template catalog + publish |
| O-16 | 09 | Policy authoring / ABAC builder | O-39 | 32 | Notebook cells/versions · dashboard artifact · saved queries |
| O-17 | 13 | Access verdict ("why can't X") | O-40 | 25 | Document parse/extraction/gold labels |
| O-18 | 18 | LLM provider/model/keys config (D-02 home) | O-41 | 03 | Search/doc indexing truth |
| O-19 | 18 | Feature flags | O-42 | 07 | Fleet/agent inventory |
| O-20 | 17 | Role taxonomy | O-43 | 14 | Multi-approver display |
| O-21 | 13 | Session lifecycle (human/console) | O-44 | 00 | Fail-closed degraded banner |
| O-22 | 16 | API keys (type split) | O-45 | 02 | `unknown ≠ 0` / stale ≠ green |
| O-23 | 19 | Scheduler / cron + runner gap | O-46 | 12 | Budget/spend denominators |

### §4.2 G-rows — gate rulings (16)

| Row | Owner | Ruling | Row | Owner | Ruling |
|---|---|---|---|---|---|
| G-01 | 01 | Global Freeze authority | G-09 | 09 | DSR reply send (09-04) |
| G-02 | 07 | Per-agent suspend | G-10 | 14 | 04-5 promote REJECT-SELF |
| G-03 | 07 | Activation | G-11 | 14 | 04-4 auto-allow policy |
| G-04 | 14 | Multi-approver (count = 1) | G-12 | 14 | 03 run gate (buffer restatement law) |
| G-05 | 14 | `Amend` | G-13 | 10 | Alert-ack vs incident-ack |
| G-06 | 13 | Scoped-session mint | G-14 | 12 | Budget alarm mute |
| G-07 | 17 | Operator approving invites (pure-membership only) | G-15 | 15 | Undo authority |
| G-08 | 18 | Judge pin | G-16 | 01 | Freeze authority role |

### §4.3 T-rows — truth rulings (7)

| Row | Owner | Disagreement → ruling |
|---|---|---|
| T-01 | 26 (+08) | 08 shows `/ml` + `/features` live (verified mounted); 26 banner proposed duplicate routes → 26 re-binds to the live routes; typed-confirm deploy gate becomes THE gate (VOY-26-013) |
| T-02 | 27 (+03) | 03 semantic search IS live; 27 reworded — `spec-only · gap` is the managed vector-index/RAG/AI-functions plane only (O-41) |
| T-03 | 19 (+06 family) | Runs table must not show `cron`-triggered runs while firing is API/CI only — mock row reworded `api`/`manual`; no affordance may imply a cron fires |
| T-04 | 14 | Multi-approver must never display (count = 1 enforced) — per G-04 |
| T-05 | 14 | Self-approval guard missing in `apps/approvals/services.py` — **REQUIRED** fix (class G-10); specs stop claiming "enforced API-side"; blocks M1 (AS-022) |
| T-06 | 14 | Queue enum has 4 live types (`action_execution` · `model_deployment` · `policy_change` · `data_export`) but 8 screens route unmatched items → enum extension, `spec-only · gap` (§5.2-6) |
| T-07 | 14 (+24) | Tool-list drift (approval-required sets differ 13 vs 14) → pin the catalog at implementation from `GET /mcp-gateway/tools/list`; one approval-required table owned by 14 |

### §4.4 Lead rulings applied (recorded, dated 2026-12-16)

1. **00 keyboard-map re-point** — annex map cells re-pointed to the AC table (the only complete 12↔12
   register): chords fold into F-00-04/AC-00-004 and F-00-05/AC-00-005; stale dual-bind on row 004 removed;
   binding rule recorded under the map (S00 §7 RESOLVED).
2. **01 F-01-16 retired** — 18 requirements vs 17 ACs; slot `-16` retired with an explicit scheme-line +
   §7 marker; no AC invented and nothing renumbered (S01 §7 RESOLVED).
3. **02 scheme `901…-907`** — wave-2 scheme line corrected (declared `901…-905`, register instantiates
   `906/907`) → `VOY-02-901…-907` (S02 §7 RESOLVED).
4. **P-01/P-03 re-homes + 06-family semantic re-binds** — 06a/06e content re-homed under **06** (06A/06E
   registers kept verbatim), 06f re-homed under **21** (F-06F/AC-06F kept); 06b/06c/06d lanes re-bound to
   owner verbs (O-35 run form → 06 · O-36 validation gate → 06d · O-37 workflow persistence → 06d ·
   O-38 template catalog → 06b); T-01 deploy-gate re-bind in 26.
5. **RFP-00 §8 v1.1** — (a) PKG-X placement pinned at **M7** (§5 + `architecture-map.json` corrected); (b)
   Python-LOC rebased to **152,662** (gate-script SNAPSHOT measurement; the earlier 141,624 figure is
   superseded, basis unreproducible); (c) `apps/mcp/tools.py` citations corrected to the live split registry
   `apps/mcp/tools_*.py`; (d) layer docs renamed `RFP-DM/CL/AS-*` (numbering collision with the V5 module
   series avoided).

---

## §5 Open gaps roll-up

### §5.1 Honesty markers — PERMANENT policy

Markers (`spec-only · gap` · `[unverified]` · `[inferred]` · `REQUIRED`) are **permanent fixtures** of the
spec surface until cleared with attached evidence, per AS-008/AS-021. They must never be softened,
renamed, or "tidied" during implementation waves. A marker is cleared only by an audit-attached proof —
the string itself is contract text (AS-019 makes the scheduler label mechanically checkable).

### §5.2 Gap classes (canonical wording preserved verbatim)

| # | Gap class | Canonical marker / wording | Chapters | Closure path |
|---|---|---|---|---|
| 1 | Scheduler storage-only (O-23) | `spec-only · gap: scheduler not implemented (storage-only)` + clause `target: Kestra via PKG-W1 adapter (not shipped) · flows created disabled: true · trigger-enable = approval item` | 02 · 05 · 06 · 06b · 06c · 06d · 19 · 27 · 29 · 32 (clause: 06 · 06b · 06c · 06d · 19 · 27 · 32) | PLAN-M5-02 runner fires stored cron |
| 2 | T-05 self-approval guard | **REQUIRED** (never "enforced"); "enforced API-side" is not current fact | 14 (+ all gated queues) | Implementation item, blocks M1 (AS-022) |
| 3 | Stealth unwired | Real stealth exists only in external fetch paths; STEALTH POSTURE card renders honest per-element status | 06 | Wires or stays labeled (PLAN-M4-01) |
| 4 | CAPTCHA absent by design | `CAPTCHA solving NOT IMPLEMENTED` — "deliberately removed per v4.0" | 06 | **Permanent by design decision** |
| 5 | Tool-catalog drift | `80-vs-82 tool catalog discrepancy honesty (RFP-00 §6)` | 21 · 24 | T-07 pins catalog from `GET /mcp-gateway/tools/list` |
| 6 | `request_type` extensions (T-06) | 9 new types `spec-only · gap`: `grant_change` · `connector_credential` · `schedule_registration` · `identity_merge` · `data_release` · `training_run` · `config_change` · `user_admin` · `session_mint`; interim rule: unmatched items render `action_execution` + visible `tipo pendiente` chip — never silently mis-typed | owner 14; routed from 07 · 09/13 · 06f/21 · 02 · 10 · 19/06c/06e · 30 · 31/25 · 26 · 18/12 · 17 | Enum ships in the approvals model |
| 7 | SLO claims | Profile API `< 50 ms [unverified]`; audience recompute cadence `[inferred]` | 16 · 30 (+11 · 22 per AS-020) | Measured in audit wave |
| 8 | DSR clocks | LOPDP 15 d / GDPR 30 d `[inferred]`; erasure human-only (erasure route verified live) | 30 · 09 | PLAN-M1-04 statutory-clock wiring |
| 9 | Vertical backplanes | Backend planes `spec-only · gap` (databases/serving/documents/retrieval-RAG/app-studio/security/CDP/clean-rooms/notebooks planes) | 23 · 25 · 26 · 27 · 28 · 29 · 30 · 31 · 32 | PLAN-M6-01 `spec-only` → `live` with evidence |
| 10 | S19/S20 unverified APIs | Scheduler/cost-attribution API + cron parser `[unverified] · pinned at implementation`; lease/clock API `[unverified]` — countdown renders `—`/`unavailable`; quota counters/cost aggregation `[inferred]` | 19 · 20 | Pinned at implementation |
| 11 | 06-family wiring | 52 templates unseeded (gallery empty on fresh install); `voyant.scraper.templates.run` resolver NO-OP; WS/playground wiring incomplete | 06 family | PLAN-M4-01 wired or honestly labeled |
| 12 | Multi-approver illusion | count = 1 enforced; must never appear functional (AS-023) | 14 · 12 · 09 | G-04/T-04 — display law only |
| 13 | Retrieval-quality eval loop | FLAGGED — no VOY-\* obligation exists in the annex (nothing fabricated) | 27 | Spec-edit wave may add one |

### §5.3 Source inconsistencies found during this rollup (reported, NOT fixed)

| # | Inconsistency | Where |
|---|---|---|
| 1 | Last physical line carries literal `\nEOF\necho appended"` glued to a row's tail (pre-existing corruption) | `docs/plans/a2a/CLAIMS.md` line 97 |
| 2 | A claim row names layer docs `RFP-02-DATA-MODELS.md`/`RFP-03-CODING-LAYER.md`/`RFP-04-AUDIT-SERIES.md`; disk names are `RFP-DM/CL/AS-*` and the layer docs' H1s still read RFP-02/03/04 despite the v1.1(d) rename ruling | CLAIMS row · layer-doc H1s |
| 3 | RFP-CL §4 still flags PKG-X M5-vs-M7 unresolved while RFP-00 §8 v1.1 + RFP-AS §6 record it RESOLVED (PKG-X = M7) — this rollup uses M7 (†) | `RFP-CL-CODING-LAYER.md` §4 |
| 4 | Peer claim row states S27–S32 §2 rows = 12/16/17/15/16/16 = 92; direct count shows S27 §2 holds **13** rows (RFP-S27-001…-013; `-014/-015` are §5 rows) → 93 | CLAIMS S27–S32 row vs `RFP-S27-retrieval-ai-functions.md` |
| 5 | `benchmark §2.4` cited twice with a widget-parity quote, but `leading-systems-benchmark.md` has no §2.3/§2.4 (sections: §0 · §1 · §2 · §2.1 · §2.1a · §2.2 · §3 · §4 · §5 · §6) and the quoted phrase appears only in the design trace + the chapter — **RESOLVED 2026-12-16**: citations re-pointed to `08 §4` + annex `11 §3.2`, unsourced "5/10" score removed | `RFP-S11-workspaces-dashboards.md` lines 42/46 |
| 6 | `leading-systems-benchmark.md` §2.2 heading physically follows §6 (file-order anomaly) | benchmark doc |
| 7 | CR registers are not uniformly ID-dense: CR1 has no `cr1_*` findings (cite by section), CR5 labels only `cr5_01`/`cr5_10`/`cr5_18` — chapter citations are compliant but finding-level addressing is partial | `docs/design/research/competitive/` |
| 8 | AC-08-004 is bound via §5 row RFP-S08-014 (tenant-scoping NF), not a §2 row — coverage complete, 1:1 §2 pattern deviates for this one ID | `RFP-S08-ml-evals.md` |

---

## §6 Milestone exit map (PLAN-M0-01…M7-02 → chapters → AC ranges)

### §6.1 Milestone partitions (exact — sums reproduce the corpus totals)

| Milestone | PKG | Chapters | AC ranges | ACs | VOYs |
|---|---|---|---|---|---|
| M0 Foundation | PKG-F | 00 | AC-00-001…-012 | 12 | 12 |
| M1 Trust engine | PKG-G | 09 · 13 · 14 · 15 | AC-09-001…-023 · AC-13-001…-008 · AC-14-001…-011 · AC-15-001…-011 | 53 | 46 |
| M2 Data ops | PKG-D (+Dx) | 02 · 03 · 04 · 05 | AC-02-001…-014 + 901…-907 · AC-03-001…-015 + 901…-902 · AC-04-001…-020 + 901…-905 · AC-05-001…-018 + 901…-907 | 88 | 48 |
| M3 Agentic | PKG-A (+Ax) | 01 · 07 · 08 · 24 | AC-01-001…-017 · AC-07-001…-015 · AC-08-001…-009 + 901…-908 · AC-24-001…-015 | 64 | 57 |
| M4 Web Data | PKG-W (+W1) | 06 · 06b · 06c · 06d | AC-06-001…-009 · AC-06A-001…-010 · AC-06B-001…-009 · AC-06C-001…-010 · AC-06D-001…-012 · AC-06E-001…-010 | 60 | 41 |
| M5 Ops | PKG-O | 10 · 19 · 20 · 22 | AC-10-001…-015 + 901…-905 · AC-19-001…-015 · AC-20-001…-016 · AC-22-001…-013 | 64 | 49 |
| M6 Expansion | PKG-V1…V6 | 23 · 25 · 26 · 27 · 28 · 29 · 30 · 31 · 32 | AC-23-001…-012 · AC-25-001…-016 · AC-26-001…-013 + 901…-905 · AC-27-001…-013 · AC-28-001…-016 · AC-29-001…-017 · AC-30-001…-015 · AC-31-001…-016 · AC-32-001…-016 | 139 | 139 |
| M7 Complete | PKG-X † | 11 · 12 · 16 · 17 · 18 · 21 | AC-11-001…-013 + 901…-907 · AC-12-001…-015 · AC-16-001…-010 · AC-17-001…-011 · AC-18-001…-011 · AC-21-001…-012 + 901…-903 · AC-06F-001…-010 | 92 | 75 |

**Σ ACs = 572** · **Σ VOYs = 467** — equals the §2 corpus totals (every annex ID sits in exactly one
milestone's chapter set; 12+53+88+64+60+64+139+92 and 12+46+48+57+41+49+139+75).

### §6.2 PLAN-M\* shalls → chapters / AC ranges

| Shall | Exit requirement (abridged from IMPLEMENTATION-PLAN §7) | Chapters | AC ranges |
|---|---|---|---|
| PLAN-M0-01 | App runs in the Lit 3 + Vite console: login → shell → theme → language | 00 | AC-00-001…-012 |
| PLAN-M0-02 | Every [R4] chrome region exists: sidebar · topbar + 3 pane-toggles · detail · inbox · tool-sheet · agent-fab | 00 | AC-00-001…-012 |
| PLAN-M0-03 | Tenant binding sends `X-Tenant-ID`; mismatch renders the 403 card | 00 (+08) | AC-00-\* · AC-08-004 |
| PLAN-M1-01 | REJECT-SELF refused service-side with denial receipt (tested) | 14 (+09 · 13) | AC-14-001…-011 |
| PLAN-M1-02 | Undo writes an inverse receipt; ledger stays forward-only | 15 | AC-15-001…-011 |
| PLAN-M1-03 | Policy-store outage fails closed to DENY | 09 | AC-09-001…-023 |
| PLAN-M1-04 | DSR requests start statutory clocks (LOPDP/GDPR); erasure human-only | 30 (+09) | AC-30-001…-015 · AC-09-\* |
| PLAN-M2-01 | Screens 02–05 bind only to live [R7] endpoints | 02 · 03 · 04 · 05 | §6.1 M2 ranges |
| PLAN-M2-02 | Agents never see secrets; credential bind human-only | 02 (+06 family) | AC-02-001…-014 · AC-02-901…-907 |
| PLAN-M2-03 | Buffer restatement law holds in 03/32 (no unobserved results) | 03 · 32 | AC-03-001…-015 · AC-32-001…-016 |
| PLAN-M3-01 | Every screen's tool-sheet maps to registered MCP tools | all 36 (07 home) | AC-07-001…-015 (+ per-screen) |
| PLAN-M3-02 | No agent activates without a passing CRUCIBLE gate | 08 (+07 · 01) | AC-08-001…-009 · AC-08-901…-908 |
| PLAN-M3-03 | Spend/rate/guardrail limits fail closed when exceeded | 24 (+12) | AC-24-001…-015 · AC-12-001…-015 |
| PLAN-M4-01 | Every §4 control of 06a–f/06d wired or honestly labeled | 06 · 06b · 06c · 06d | §6.1 M4 ranges |
| PLAN-M4-02 | Scheduler gaps stay visible until PKG-W1 lands | 06 family · 19 | §5.2-1 label held |
| PLAN-M4-03 | Proxy/fingerprint/credential surfaces stay human-only | 06 (+02) | AC-06-001…-009 · AC-06A-001…-010 · AC-06E-001…-010 |
| PLAN-M5-01 | `unknown` never renders `0`; stale never renders green | 20 · 22 (+02 · 05) | AC-20-001…-016 · AC-22-001…-013 |
| PLAN-M5-02 | Scheduler runner fires stored cron — closes the gap label | 19 | AC-19-001…-015 |
| PLAN-M6-01 | Each vertical's [R6] rows flip `spec-only` → `live` with evidence | 23 · 25 · 26 · 27 · 28 · 29 · 30 · 31 · 32 | §6.1 M6 ranges |
| PLAN-M6-02 | Raw rows never leave a clean room; release gates human-only | 31 (+25) | AC-31-001…-016 · AC-25-001…-016 |
| PLAN-M6-03 | Identity merges, training starts, deploys, releases human-approved (REJECT-SELF) | 30 · 26 · 23 · 25 · 31 | AC-30-001…-015 · AC-26-001…-013 · AC-26-901…-905 · AC-23-001…-012 · AC-31-001…-016 |
| PLAN-M7-01 | All 38 screens pass the full gate suite (38 = screen mockups; 36 chapters — see §1.3) | all 36 | §3 AS-006/007 gate suite |
| PLAN-M7-02 | [R3] shows every AC `pass` | all 36 | all 572 ACs |

---

*End of rollup. Extraction method and per-section counts are recorded above; every count in this document
is reproducible from the named parent files. Honesty markers referenced in §5.1/§5.2 are contract text and
travel with the specs into implementation.*
