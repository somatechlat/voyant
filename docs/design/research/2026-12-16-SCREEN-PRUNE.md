# SCREEN PRUNE — final screen set for the RFP (2026-12-16)

**Status:** `active · lead rulings — user may veto per §5` · docs only · NO CODE
**Authority:** the user mandate "screens will be pruned after the study" · inputs:
`2026-12-16-overlap-adjudication.md` §2 (single-owner rows) + `2026-12-16-exceeds-register.md`
§4.2 (must-match rows) + the 15 competitive studies (esp. CR4 Octoparse task-console evidence).
**Rule:** numbers are stable IDs — a merge moves CONTENT, never renumbers survivors. Everything a
merged screen owned is preserved under its new home with the same `VOY-*`/`AC-*` IDs.

---

## 1. Prune decisions (3 merges · 0 cuts · 0 additions)

| # | Decision | Rationale (evidence) | Content destination |
|---|---|---|---|
| P-01 | **MERGE 06a-scraper-hub → 06-scraper** (intake becomes the Hub tab) | Intake ("paste a URL or describe") is one surface of the task console in every competitor — CR4 verified it inside Octoparse's Custom Task console, not a separate screen. O-35 already makes 06 the canonical run form. | 06 gains Hub intake tab; `VOY-06a-*` IDs unchanged, now owned by 06 |
| P-02 | **MERGE 06e-scraper-cloud → 06-scraper** (cloud runs + schedules = the Runs/Schedules tabs) | CR4 screenshot `cr4_05`: Octoparse's ONE Task List carries cloud+desktop Run buttons, Status and Next Run together. O-23: scheduler authority is 19 — 06e's schedule part is already a thin summary + the gap string; its run-monitor part belongs in the console. Stealth/evidence honesty surface moves to 06 intact. | 06 gains Runs + Schedules tabs + evidence surface; `VOY-06e-*` IDs unchanged |
| P-03 | **MERGE 06f-scraper-data-hub → 21-data-sharing-marketplace** (catalog + install) | O-32: install = 21 dialog over 07's flow; 06f was already "catalog view rendering 21's dialog". One governed marketplace, one publish queue (O-38 stays 06b for templates; artifact marketplace = 21). | 21 gains the Web-Data catalog tab; `VOY-06f-*` IDs unchanged |

**Net:** 39 spec files → **36 screens**. The 06-suite goes 7 → 4 screens (06 console · 06b templates ·
06c web agent · 06d builder). No capability from the 15 studies requires a NEW screen: every
must-match row (register §4.2) is an EXTENSION of an existing screen (already mapped there).

## 2. Merges CONSIDERED and REJECTED (so we don't relitigate)

| Candidate | Verdict | Why not |
|---|---|---|
| 12 admin + 18 system settings | REJECT | Different owner capabilities per adjudication (12 = budgets/quotas/cost O-09/O-10; 18 = LLM config/flags O-18/O-19 + judge pin G-08). A merge recreates the Audit-B "one admin blob" ambiguity; 18's LLM-config white space deserves its own affordance register |
| 09 governance + 13 auth | REJECT | Policy AUTHORING (O-16) vs access VERDICTS (O-17) are different jobs; Palantir/Databricks keep them separate too |
| 10 streaming + 22 monitoring | REJECT | O-26/O-27 adjudicate the seams (notification-ack vs incident-ack; detector vs incident owner) without a merge |
| 01 mission + 24 agent-ops | REJECT | Runtime forensics (O-05) vs policy/spend class view (O-06/O-07) — CR1 showed both vendors ship both surfaces |
| 03 sql + 27 retrieval | REJECT | O-41 states one truth but the authoring surfaces differ (SQL workbench vs RAG/function catalog) |
| 08 evals + 26 models | REJECT | Evidence (O-04) vs deployment — the CRUCIBLE gate is cleaner across two surfaces (V4: Databricks also separates) |
| 16 profile into 00 shell | REJECT | Profile is a first-class dual-drive receipted surface (CR2: uncontested Voyant exceed) |
| 23/25/26/27/28/29/30/31/32 verticals | REJECT (keep all) | Each is a no-equivalent or must-match battleground per CR5/CR6/CR7 + vendor studies; no duplication remains after adjudication |

## 3. Final screen set (36) — the RFP chapter map

| ID | Screen | Notes |
|---|---|---|
| 00 | shell-navigation | + O-44 degraded banner component |
| 01 | mission-control | owns Freeze (O-01), replay (O-05) |
| 02 | sources-jobs | + pipe-health class panels (Snowflake) |
| 03 | sql-search | + Instant SQL · Quiver-class card canvas |
| 04 | ontology | OMA parity + Promotion Review |
| 05 | pipelines-versioning | + Proposals-tab pattern |
| **06** | **web-data console** | **absorbs 06a Hub + 06e Runs/Schedules** (P-01/P-02) |
| 06b | scraper-templates | template catalog + publish (O-38) |
| 06c | scraper-web-agent | CHECKS panel + agent lane |
| 06d | scraper-builder | validation gate owner (O-36) |
| 07 | agents-mcp-capsules | fleet truth (O-42) + grant picker + live debugger |
| 08 | ml-evals | CRUCIBLE evidence (O-04) + scorer UI |
| 09 | governance-lineage | policy authoring (O-16) + lane-aware AEGIS class |
| 10 | streaming-alerting | detector role (O-27) |
| 11 | workspaces-dashboards | dashboard artifact (O-39) + publish gate |
| 12 | admin-settings | budgets/quotas/cost (O-09/O-10) + block-usage |
| 13 | auth-permissions | sessions (O-21) + verdicts (O-17) |
| 14 | approvals-inbox | sole queue (O-11) + Amend (O-12) + proposal-review shape |
| 15 | receipts-ledger | receipts + undo (O-13) + evidence packs (O-15) |
| 16 | profile-account | receipted preferences + ARCO |
| 17 | users-roles | canonical five roles (O-20) |
| 18 | system-settings | LLM config (O-18) + flags (O-19) + judge pin (G-08) |
| 19 | workflows-scheduler | sole scheduler authority (O-23) + Kestra-backed firing |
| 20 | compute-runtime | compute cost (O-08) + isolation |
| **21** | **data-sharing-marketplace** | **absorbs 06f catalog** (P-03); export contract (O-31) |
| 22 | monitoring-data-quality | expectations/incidents (O-24…O-27) |
| 23 | databases | branches/PITR + merge/restore gates |
| 24 | agent-ops | trace row (O-06) + agent spend (O-07) |
| 25 | document-intelligence | parser owner (O-40) + gold-label/PII gates |
| 26 | models-serving | registry + CRUCIBLE-gated deploy (T-01 rebind) |
| 27 | retrieval-ai-functions | RAG/AI functions (T-02 reword) |
| 28 | app-studio | app credentials (O-34) + env-separated release |
| 29 | security-ops | detection/triage/hunt + human-only deploy |
| 30 | customer-data-platform | identity merge/consent/DSR |
| 31 | clean-rooms | creation exclusive (O-33) + k-anonymity release |
| 32 | notebooks | cells/versions (O-39) + buffer restatement |

## 4. File-level prune worklist (docs only)

| Work | Files |
|---|---|
| P-01/P-02 merge | `06-scraper.md` absorbs `06a-scraper-hub.md` + `06e-scraper-cloud.md` (then those two files are deleted; their `VOY-*`/`AC-*` IDs preserved under 06) |
| P-03 merge | `21-data-sharing-marketplace.md` absorbs `06f-scraper-data-hub.md` (then deleted) |

**ID-mapping appendix (tombstone tables preserved here before deletion — IDs unchanged, statements
verbatim in the new homes):**

| Old ID family | New home |
|---|---|
| `VOY-UIUX-F-06A-01…06` | `06-scraper.md` §1.2 requirement register |
| `AC-06A-001…010` | `06-scraper.md` §14 AC table (AC-06A-006/010 carry the O-23 gap-wording update) |
| `US-06A-A…E` | `06-scraper.md` §1 (condensed, per P-01) |
| `VOY-UIUX-F-06E-01…08` | `06-scraper.md` §1.2 requirement register (06E-04 carries the O-23 gap-string update) |
| `AC-06E-001…010` | `06-scraper.md` §14 AC table (AC-06E-005 carries the O-23 gap-wording update) |
| `US-06E-A…F` | `06-scraper.md` §1 (condensed, per P-02) |
| `VOY-UIUX-F-06F-01…08` | `21-data-sharing-marketplace.md` §1.2 requirement register |
| `AC-06F-001…010` | `21-data-sharing-marketplace.md` §14 AC table |
| `US-06F-A…E` | `21-data-sharing-marketplace.md` §1 (condensed, per P-03) |

Nothing was renamed, renumbered or dropped; honesty markers from the old bodies survive in
`06-scraper.md` §10 gaps (h)(i) + stealth/KPI rows. Mockup visuals `mockups/06a|06e|06f-*.html`
remain as annex visuals (index rows say "merged into 06/21 (annex visual)").
| Mockups index | `mockups/index.html`: 06a/06e rows relabeled "merged into 06 (annex visual)"; 06f row → "merged into 21"; mockup HTML files kept as annex visuals (no deletion — visual review safety) |
| Traceability | `06-TRACEABILITY.md` appendix rows: owner column updated for 06a/06e/06f IDs |
| Adjudication §6 rows | applied per the spec-edit worklist (owns the same files — the merge agent applies BOTH) |

## 5. Change control

Any vetoed ruling is appended here (§6) and to `docs/plans/a2a/LEDGER.md` (append-only); the spec
edits follow the revision, never precede it. The RFP cites this document's screen IDs as its
chapter map; if the user vetoes a merge, the RFP chapter map changes in the same commit.

## 6. Changelog

- 2026-12-16 · v1 · created. 3 merges (P-01…P-03) · 8 rejected merges recorded · final set = 36
  screens. Grounded in adjudication O-23/O-32/O-35 + CR4 screenshots cr4_01/cr4_05 (Octoparse
  unifies intake + cloud runs + schedules in ONE task console).
