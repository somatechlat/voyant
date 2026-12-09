# RFP-06 — MNEMOSYNE, Data Foundation — Build Specification

**Document ID:** VOYANT-RFP-06-MNEMOSYNE-V5
**Version:** 5.0.0
**Date:** 2026-12-08
**Status:** Active
**Owner:** Voyant Platform Team
**Compliance:** ISO/IEC/IEEE 29148:2018 (requirements) · ISO/IEC 25010:2011 (quality) · ISO/IEC/IEEE 29119-1:2013 (testing)
**Series:** Voyant v5 Build Specifications (RFP-06 of 06). Companion docs: RFP-04 HERMES (integration), RFP-05 HEPHAESTUS (pipelines/build), RFP-07 FATES (lineage), RFP-08 AEGIS (security). CHRONOS = RFP-03 (durable execution).
**Program spine:** `docs/plans/2026-12-08-VOYANT-V5-OPEN-PALANTIR-MASTER-PLAN.md` (VOYANT-V5-MASTER-PLAN-5.0.0)

| Rev | Date | Author | Change |
|-----|------|--------|--------|
| 5.0.0 | 2026-12-08 | Voyant Platform Team | Initial issue. Post-cleanup baseline (2026-12-08 audit). |

**Evidence convention:** every "Voyant today" claim cites `file:line` verified by reading the repository on 2026-12-08 (post-cleanup working tree). Function numbers (#) continue the Palantir function list used across this RFP series (#25–26 are assigned in RFP-05's scope table and owned here; #30–33 continue the list pending reconciliation with RFP-01–03 numbering).

---

## 1. Module Charter

**Codename — MNEMOSYNE.** In the Voyant sight/oracle naming strategy, MNEMOSYNE is the Titaness of memory — mother of the Muses, keeper of remembrance of all things. The Data Foundation is exactly the platform's memory: every version of every dataset, remembered, branchable, and answerable to "what did this know, and when?"

**Mission.** Give Voyant **transactional, versioned, branchable data** — commit history over datasets, Git-like branches over transaction history, data+code co-branching through one build system, Global Branching extended to the ontology (AI-generated ontology edits as reviewable diffs), merge semantics for data+logic, a lakehouse storage layer — and the **open-formats portability contract**: everything exportable (Parquet/Iceberg/OWL/JSON-LD). Voyant's anti-lock-in thesis lives or dies in this module.

**Boundaries.**
- MNEMOSYNE owns: the dataset transaction engine (commits, snapshots, refs), dataset branching + branch-fallback resolution, co-branching/release manifests, ontology-branch durability (extending `apps/ontology/branching.py`), data+logic merge semantics, lakehouse storage (Iceberg tables + catalog), and the portability export/import contract.
- MNEMOSYNE does **not** own: pipeline execution semantics (HEPHAESTUS RFP-05 — it consumes our commit/branch APIs), ingestion (HERMES RFP-04 — it *lands* data through our commits), lineage graph (FATES RFP-07 — commit metadata feeds it), policy enforcement (AEGIS RFP-08).
- MNEMOSYNE does **not** build: a custom transaction protocol on raw object storage (Iceberg provides it), a full temporal knowledge-graph (master plan §3.2), or cross-cloud replication.

---

## 2. Palantir Benchmark — Function-by-Function

Gap values: **Have** / **Partial** / **Missing**.

| # | Palantir implementation | Voyant today (file:line evidence, verified 2026-12-08) | Gap |
|---|---|---|---|
| 25 | **Transactional dataset versioning** — commit history over data (Foundry transactions/dataset-versioning; builds on Foundry's dataset model) | Read-side time travel is real: `apps/ontology/time_travel.py:92` `TimeTravelService` — `query_by_version :147`, `query_by_timestamp :190`, `diff_versions :236`, `list_versions :312` (Trino `$snapshots` metadata table; the former Iceberg REST client was removed 2026-12-09 as unbacked). **No write-side transaction engine**: no commit API, no Voyant-managed snapshot creation, no transaction log of record. Content-addressable blobs exist (`apps/core/lib/artifact_store.py:138` `ArtifactStore`, `store :182`, `verify :291`, `gc :405`) but that is artifact storage, not dataset transactions. | Partial |
| 26 | **Dataset branches** — Git-like pointers over transaction history; branch-fallback build resolution | Nothing at dataset level. No dataset refs/branches anywhere (verified by search). The only branching is ontology-level and **in-memory**: `apps/ontology/branching.py:188-198` (`_branches: dict[...]` class dict; module docstring admits "Branches are stored as in-memory change logs… in a production deployment, these would be persisted to a Django model"). | Missing |
| 30 | **Global Branching** extended to the ontology — AI-generated ontology edits as reviewable diffs | Partial, non-durable: `branching.py:211` `create_branch`, `:262` `apply_change`, `:289` `diff_branches` (SchemaDiff `:83`), `:344` `merge_branch` (MergeResult `:148`); scenario sandbox `apps/ontology/scenarios.py:164` `ScenarioService` (`create_scenario :247`, `compare_with_base :319`, `merge_to_main :419`) — also in-memory (`scenarios.py:196`). API surface: `apps/ontology/branching_api.py`. Reviewable-diff mechanics exist; durability, audit, and AI-edit provenance do not. | Partial |
| 31 | **Merge semantics for data + logic** (three-way merge across dataset, code, ontology) | Ontology-only merge (`branching.py:344`, `scenarios.py:419`), in-memory, no data merge, no logic merge, no three-way semantics, no conflict persistence. | Partial |
| 32 | **Lakehouse storage** (Foundry dataset storage + compute pushdown) | Real pieces, no lakehouse layer: PostgreSQL (Django ORM), DuckDB (`voyant.duckdb`, sync path `apps/ingestion/api.py:250` `sync_readings_to_duckdb`), MinIO/S3 (`infra/standalone/k8s/voyant-core.yaml:107` et al.), Iceberg **read path** (Trino connector via `apps/ontology/time_travel.py:312`), Trino federation with governance (`apps/core/lib/trino.py:34` `TrinoClient`, `execute_with_governance :219`). No Voyant-managed Iceberg tables, no catalog of record, no snapshot→object binding. | Partial |
| 33 | **Open-formats portability contract** — everything exportable (Parquet/Iceberg/OWL/JSON-LD) | Nothing export-shaped. No OWL/JSON-LD code in `apps/ontology` (verified by search — exporters are M1 new build per master plan §3.2/§5.2); no Parquet/Arrow *export* paths (only ingestion *of* Parquet: `apps/ingestion/lib/direct_utils.py:62`). The content-addressable artifact store (`artifact_store.py`) stores opaque blobs — no structured open-format egress. | Missing |

**Counts: Have 0 · Partial 4 · Missing 2.**

---

## 3. Functional Requirements

Priority: **P0** = module acceptance (v5 GA); **P1** = design-partner GA; **P2** = roadmap.

### 3.1 Transactional Dataset Versioning (#25)

- **RFP-06-FR-001 (P0) — Dataset transaction engine over Iceberg.** Every governed write to a dataset SHALL be an atomic Iceberg snapshot commit (or multi-table commit) with a Voyant transaction record: author, code SHA, parent snapshot, lineage correlation ID, and optional message. No in-place mutation of committed data, ever.
  - AC1: Concurrent writers to one dataset serialize at commit; neither observes the other's uncommitted data (snapshot isolation proven by a race test).
  - AC2: A failed run commits nothing (atomicity): kill between steps → zero partial snapshots.
- **RFP-06-FR-002 (P0) — Commit history API.** `list_commits`, `get_commit`, `diff(commitA, commitB)`, `checkout(dataset@commit|timestamp)` — extending `apps/ontology/time_travel.py` from read-only snapshot queries to first-class history over Voyant-committed data.
  - AC1: History is append-only; rollback creates a **new** commit that restores prior state (never rewrites history).
  - AC2: `diff` returns row-level added/removed/changed counts plus sampled rows for 1M-row datasets within 5 s (DuckDB path).
- **RFP-06-FR-003 (P0) — Snapshot binding for builds.** Snapshot refs (`snapshotRef`) are the unit consumed by HEPHAESTUS run records and FATES lineage; refs are stable, content-verified, and resolve identically from any engine (DuckDB, Trino).
  - AC1: A ref recorded in a run record resolves to the exact input bytes (hash-verified) after a compaction/GC cycle within the retention window.

### 3.2 Dataset Branching & Co-Branching (#26, #30)

- **RFP-06-FR-004 (P0) — Dataset branches.** Git-like refs over transaction history: `branch`, `tag`, `hash`. Branch create/merge/delete/list API + `voyant branch` CLI. Branch storage = Iceberg native branches/tags + a Voyant ref catalog in PostgreSQL (control plane) — see §5 for the Nessie decision.
  - AC1: Write to `feature/x` does not affect `main`; merge applies or reports conflicts (FR-008).
  - AC2: Tag pins a snapshot immutably (attempted write through a tag ref is rejected).
- **RFP-06-FR-005 (P1) — Branch-fallback build resolution.** Dataset ref resolution order on a branch: branch-local snapshot → nearest ancestor branch → `main`; the resolved ref is recorded in the consuming run record (HEPHAESTUS FR-009).
  - AC1: Resolution is deterministic and unit-tested across a 3-level branch stack.
- **RFP-06-FR-006 (P0) — Data + code co-branching.** One command (`voyant branch create feature/x`) creates the paired **dataset branch + Git branch + ontology branch**, and one **release manifest** binds (dataset snapshot set, git SHA, ontology version) per build. Merge = data merge + logic merge + ontology merge under one command with conflict checks (FR-008).
  - AC1: From a release manifest alone, a fresh environment reproduces the exact dataset state (hash-equal, HEPHAESTUS reproducibility gate).
  - AC2: A manifest with a dangling ref (deleted branch) is rejected at build time with a precise error.
- **RFP-06-FR-007 (P0) — Global Branching durability (ontology).** Ontology branching/scenarios (`branching.py`, `scenarios.py`) SHALL be persisted (Django models + audit), including **AI-generated ontology edits staged as reviewable diffs**: proposed changes arrive as structured change sets, render as diffs, and merge only through review (link to approvals/HITL, master plan §3.6).
  - AC1: In-memory store is gone: branches survive process restart (the current `branching.py:188-198` limitation is closed and asserted by a restart test).
  - AC2: An AI-proposed change set cannot merge without an approval record (AEGIS audit).

### 3.3 Merge Semantics (#31)

- **RFP-06-FR-008 (P0) — Three-way merge for data + logic + ontology.** Merge SHALL implement: data merge (Iceberg snapshot merge with row-level conflict detection on concurrent edits to the same keys), logic merge (Git semantics for pipeline specs/code — delegated to HEPHAESTUS FR-011), ontology merge (type/instance/property change sets with breaking-change detection, building on `scenarios.py:116` `has_breaking_changes`).
  - AC1: Concurrent edits to disjoint keys auto-merge; edits to the same key surface as named conflicts.
  - AC2: Breaking ontology change (dropped property) blocks merge of dependent pipelines until reconciled (cross-artifact conflict).
- **RFP-06-FR-009 (P1) — Merge review + conflict persistence.** Conflicts are durable records (not transient errors) with resolution choices, resolvable across sessions.

### 3.4 Lakehouse Storage (#32)

- **RFP-06-FR-010 (P0) — Iceberg table layer.** Voyant datasets SHALL be Apache Iceberg tables on MinIO/S3-compatible object storage, cataloged by Apache Polaris (REST catalog; see §5), with PostgreSQL as the control plane for refs/manifests/tenancy. DuckDB (dev/edge) and Trino (scale) both read the same tables (build the MNEMOSYNE Iceberg client for full lifecycle; today's read path is Trino `$snapshots` — the former read-only REST client was removed 2026-12-09 as unbacked).
  - AC1: A table written via the DuckDB runner is readable via Trino and vice versa (cross-engine conformance).
  - AC2: ACID commit under concurrent writers on MinIO (FR-001 AC1) and on S3 target config.
- **RFP-06-FR-011 (P1) — Object-property materialization.** Ontology object/property values may materialize from versioned tables (dataset backing per master plan §3.3-1), with the binding recorded in lineage.
  - AC1: A materialized property is queryable at `dataset@commit` and equals the table value at that commit.
- **RFP-06-FR-012 (P1) — Retention, GC, audit.** Snapshot expiration policy per branch/tag; GC never deletes tagged or manifest-referenced snapshots (reuses/extends `artifact_store.py:405` GC semantics); every commit/merge/GC is audited.
  - AC1: GC under a concurrent build never breaks a manifest (race test).

### 3.5 Open-Formats Portability Contract (#33)

- **RFP-06-FR-013 (P0) — Export everything.** Every MNEMOSYNE-managed asset SHALL export to open formats with documented fidelity: datasets → **Parquet + Iceberg metadata** (the table files *are* the export); ontology → **OWL (TTL/RDF/XML) + JSON-LD** (consumers of the ODL exporters from master plan M1.g — this RFP owns the *contract and dataset-side*); lineage → OpenLineage events (FATES). Export is a supported API/CLI, not a support ticket.
  - AC1: `voyant export dataset <ref> --format parquet` produces self-describing Parquet readable by DuckDB, pandas, and Trino with zero Voyant code present.
  - AC2: Export of a branch exports full commit history + manifests as portable JSON.
- **RFP-06-FR-014 (P0) — Import + round-trip guarantee.** Import from Parquet/Iceberg (and the ODL formats for ontology) into a fresh Voyant deployment; **round-trip fidelity is a release gate** (master plan §3.2-4): export→import→export is semantically identical (golden-file tests).
  - AC1: Round-trip tests on a non-trivial ontology (≥ 20 object types with policies/actions) and on multi-commit dataset branches.
- **RFP-06-FR-015 (P0) — No proprietary persistence of record.** Conformance test asserts: with exports available, no Voyant-unique format holds irreplaceable state (the metadata that *is* Voyant-specific — ref catalog, manifests — is exported as documented JSON schemas).
  - AC1: A cold-start reconstruction drill: rebuild dataset+branch state in a vanilla Iceberg/Trino/DuckDB environment from exports alone.
- **RFP-06-FR-016 (P1) — Portability dashboard/API.** Per-dataset and per-tenant "export readiness" view (formats, sizes, last verified export), scheduled export verification.

### 3.6 Cross-Cutting Data-Foundation Requirements

- **RFP-06-FR-017 (P0) — Tenant isolation of data.** Datasets, branches, commits, and exports SHALL be tenant-scoped (reuse `apps/workspaces` primitives); cross-tenant ref resolution or export is denied and audited (AEGIS).
  - AC1: Negative suite: tenant A cannot resolve, diff, or export tenant B's refs (all denied + audited).
- **RFP-06-FR-018 (P0) — Schema evolution policies.** Dataset schema changes SHALL follow declared policies: `add-column` (default allowed), `rename` (mapped, audited), `drop`/`type-change` (breaking — requires branch + review per FR-007/008). Evolution is versioned; readers see stable schema per commit.
  - AC1: Breaking evolution on `main` is refused; on a branch it produces a reviewable diff and blocks dependent pipeline merges (FR-008 AC2).
- **RFP-06-FR-019 (P1) — Branch protection rules.** Protected refs (`main`, release tags): direct writes refused, merges require review record; tag deletion requires privileged role and is audited.
  - AC1: Attempted force-write to protected ref denied; policy bypass attempts appear in audit.
- **RFP-06-FR-020 (P1) — Export metering & quotas.** Export volume/size SHALL feed metering (master plan §3.8-3) and per-tenant quotas; portability is free of lock-in friction but not of honest cost accounting.
  - AC1: Export usage reconciles ±1% with ground truth in the shared metering test.

---

## 4. Non-Functional Requirements (ISO/IEC 25010)

| Subcharacteristic | Requirement | Concrete target |
|---|---|---|
| Performance efficiency — time behavior | Commit latency | Snapshot commit p95 ≤ 2 s for 1M-row/1-GB batches on MinIO (measured in the scale suite) |
| Performance efficiency — capacity | Scale | 100 GB-class dataset with ≥ 100 commits: history listing ≤ 5 s; `diff` ≤ 60 s (Trino path) |
| Reliability — recoverability | Durability | Committed snapshots survive loss of any single storage node (MinIO erasure coding / S3 durability); control-plane Postgres backed up with PITR |
| Reliability — consistency | Isolation | Snapshot isolation under concurrency (FR-001 AC1); no dirty reads across branches |
| Security — accountability | Audit | Every commit, branch, merge, declassification-adjacent export is an immutable audit record (AEGIS) |
| Security — confidentiality | Export gating | Exports obey markings/RLS policy (AEGIS RFP-08): a caller without clearance cannot export uncleared rows — enforced test |
| Compatibility — interoperability | Open formats | Iceberg + Parquet + JSON manifests readable by non-Voyant engines (FR-013/015 drills) |
| Maintainability — recoverability of the codebase | Control plane | Ref catalog and manifests in PostgreSQL with documented JSON schemas — rebuildable from exports |
| Portability — replaceability | Anti-lock-in | Cold-start reconstruction drill (FR-015 AC1) in CI at module GA and every release |
| Functional suitability — accuracy | Reproducibility | Release manifest rebuild is hash-equal on the DuckDB runner (HEPHAESTUS gate; shared test) |

---

## 5. Technology Selection (ASF-first)

| Component | Chosen | Foundation status | Justification |
|---|---|---|---|
| Table format + transactional snapshots | **Apache Iceberg** | ASF **top-level** (graduated 2020) | ACID commits, snapshot isolation, time travel, branch/tag refs — the transaction engine we would otherwise have to invent; already read today via Trino's `$snapshots` metadata tables |
| Catalog (REST) | **Apache Polaris** | ASF **top-level** (graduated 2026-02-18) | Implements the Iceberg REST catalog standard; governance-ready; multi-engine (Trino/DuckDB/Spark) — verified top-level 2026-02 |
| Git-for-data refs | **Iceberg native branches/tags + Voyant ref catalog (PostgreSQL)** | ASF (Iceberg) + our control plane | Nessie's foundation status verified: **not ASF** (independent project, Dremio-origin, Apache-2.0, `projectnessie` org). Iceberg natively supports snapshot refs (branches/tags); we implement cross-table ref semantics in a small Postgres catalog. Avoids non-ASF dependency on the critical path; Nessie remains adoptable behind the ref-catalog interface (Exception E-1) |
| Object storage | **MinIO / S3-compatible** (existing) | MinIO: not ASF — **Exception E-2** | RULES.md §10 mandates MinIO/S3 as core infra; S3 API is the de-facto standard. **Apache Ozone** (ASF top-level) documented as the supported ASF-first alternative deployment target for on-prem/air-gap stores |
| Columnar files / interchange | **Apache Parquet + Apache Arrow** | ASF **top-level** both | The export contract (FR-013) and engine interchange (HEPHAESTUS) |
| Federated query | **Trino** (existing `apps/core/lib/trino.py`) | Trino Software Foundation — **Exception E-2b** | RULES-mandated; governance hooks already built (`execute_with_governance :219`) |
| Local/embedded engine | **DuckDB** (existing) | DuckDB Labs, MIT — **Exception E-2b** | Dev/edge/air-gap engine; parity with Trino via conformance suite |
| RDF/OWL serialization (ontology export) | **Apache Jena** (TTL/RDF/XML) + Python `rdflib` in-process | Jena: ASF **top-level**; rdflib: not ASF — **Exception E-3** | Jena is the ASF reference for RDF/OWL; rdflib is the practical in-process Python serializer for the ODL exporters (owned with master plan M1.g) |

### Exceptions & why no ASF option qualifies

- **E-1 Project Nessie (git-for-data).** Considered for dataset refs; **not an ASF project** (independent, Dremio-governed, Apache-2.0 — verified 2026-12-08). Iceberg's native branch/tag refs plus a ~small Postgres ref catalog cover the branching semantics we need (per-branch pointers, tags, merge records) without a non-ASF service on the critical path. If benchmarks show cross-table transactions are needed at quality, Nessie slots behind the ref-catalog interface — decision captured in the M2.a-style spike ADR (master plan §5.3 already mandates this evidence-driven spike; this RFP's default is the ASF-first side).
- **E-2/E-2b MinIO and Trino/DuckDB.** Pre-existing RULES.md §10 stack (MinIO/S3, Postgres, Trino); MinIO's S3 API is a protocol standard and Ozone is supported as the ASF alternative; Trino/DuckDB have no ASF peer that matches the existing governance integration (Apache Drill is the only ASF federated engine and is materially less active). These exceptions are inherited from the repo's mandated stack, not new selections.
- **E-3 rdflib (RDF/OWL serialization).** Apache Jena is ASF but JVM-side; the ODL exporters are Python (master plan §3.2). rdflib (BSD-3, independent) is the mature in-process serializer; Jena remains the conformance oracle in tests (round-trip validated against both). Qualifies on velocity while keeping an ASF validator in the loop.
- **Non-exception (deliberately ASF):** Iceberg, Polaris, Parquet, Arrow cover the load-bearing storage/format layer entirely with top-level ASF projects — the anti-lock-in thesis (§3.5) is implemented on ASF formats wherever possible.

---

## 6. Deliverables & Milestones

Effort in engineer-weeks (ew), P90 basis ±25%.

| # | Deliverable | ew | Depends on | Exit gate |
|---|---|---|---|---|
| N1 | Iceberg table layer + Polaris catalog + Postgres ref/manifest control plane (FR-010) | 14 | AEGIS (RFP-08) tenancy/policy hooks | Cross-engine conformance AC green (DuckDB↔Trino) |
| N2 | Transaction/commit engine + commit history API (FR-001/002/003) | 10 | N1 | Concurrency + atomicity ACs green |
| N3 | Dataset branches/tags + ref API + `voyant branch` core (FR-004) | 10 | N2 | Branch isolation + tag immutability ACs green |
| N4 | Co-branching + release manifest + branch-fallback (FR-005/006) | 12 | N3, Git integration (HEPHAESTUS FR-014) | Manifest reproduction (hash-equal) AC green |
| N5 | Global Branching durability: persist `branching.py`/`scenarios.py`, AI-edit reviewable diffs (FR-007) | 10 | N3, approvals (HITL, master plan §3.6) | Restart-survival + review-required ACs green |
| N6 | Three-way merge semantics + conflict persistence (FR-008/009) | 10 | N4, N5 | Disjoint-auto-merge + cross-artifact conflict ACs green |
| N7 | Portability: export/import (Parquet/Iceberg/JSON manifests) + round-trip harness + ODL exporter integration (FR-013/014/015) | 12 | N2–N4; ODL exporters (master plan M1.g) | Round-trip golden files + cold-start drill green |
| N8 | Retention/GC + audit + portability readiness API + tests/docs (FR-012/016) | 8 | N2–N7 | GC race test + §7 exit criteria |
| **Total** | | **86 ew** | | |

Sequencing: N1→N2→N3→{N4, N5}→N6→N7→N8. N7's exporter integration parallelizes with N6 once N2 lands.

**Internal sub-milestones (dependency-driven order):**

| # | Content | ew | Exit check |
|---|---|---|---|
| N1.a | Polaris + Iceberg table lifecycle (create/commit/inspect) on MinIO | 6 | Cross-engine read AC green |
| N1.b | Postgres ref/manifest control plane (documented JSON schemas) | 4 | Schema docs + CRUD tests green |
| N1.c | S3 target config + cross-engine conformance suite | 4 | DuckDB↔Trino conformance green |
| N2.a | Commit engine (atomic, append-only, multi-table aware) | 5 | T-MNEMOSYNE-01, 02 green |
| N2.b | Commit history API + diff/checkout (extends `time_travel.py`) | 5 | 1M-row diff ≤ 5 s measured |
| N3.a | Branch/tag refs + API + `voyant branch` core | 6 | T-MNEMOSYNE-03 green |
| N3.b | Ref-catalog GC pinning (tags/manifests immune) | 4 | GC race warm-up tests green |
| N4.a | Co-branching: one-command dataset+git+ontology branch | 6 | Paired-branch AC green |
| N4.b | Release manifest + hash-equal reproduction | 4 | T-MNEMOSYNE-04 green |
| N4.c | Branch-fallback resolution + run-record binding | 2 | T-MNEMOSYNE-05 green |
| N5.a | Persist `branching.py`/`scenarios.py` (Django models + audit) | 5 | T-MNEMOSYNE-06 green |
| N5.b | AI-edit reviewable diffs + approval binding | 5 | Review-required AC green |
| N6.a | Data three-way merge + conflict detection | 5 | T-MNEMOSYNE-07 green |
| N6.b | Cross-artifact conflicts (data/logic/ontology) + persistence | 5 | Breaking-change block AC green |
| N7.a | Dataset export/import (Parquet + Iceberg + JSON history/refs) | 5 | Round-trip green |
| N7.b | ODL exporter integration + Jena/rdflib conformance | 4 | OWL/JSON-LD golden files green |
| N7.c | Cold-start reconstruction drill + export-gating | 3 | T-MNEMOSYNE-09, 11 green |
| N8 | Retention/GC + audit + readiness API + tests/docs | 8 | §7 exit criteria |

---

## 7. Acceptance Test Plan (ISO/IEC/IEEE 29119-flavored)

- **Test levels:** unit (ref math, merge rules, manifest validation), integration (engine ↔ Iceberg ↔ Polaris ↔ MinIO/Postgres), system (co-branching drills across the full stack), acceptance (partner reproducibility and exit-drill scenarios).
- **Traceability:** every P0/P1 FR AC → ≥1 test (`tests/mnemosyne/test_frNNN_*`); FR→test matrix generated in CI (doc-truth gate).
- **Entry criteria:** baseline suite green; ODL exporter interface available (or contract-tested stub-free double per master plan M1.g); HEPHAESTUS run-record contract stable.
- **Exit criteria (module GA):** all P0 ACs green; **release-manifest reproducibility drill** (hash-equal) green; **cold-start portability drill** green (rebuild in a vanilla engine stack from exports); concurrency race tests green; GC-under-load race green; export-gating (markings) test green with AEGIS.
- **Named system tests:** `T-MNEMOSYNE-01` concurrent-commit isolation; `T-MNEMOSYNE-02` kill-between-steps atomicity; `T-MNEMOSYNE-03` branch isolation + tag immutability; `T-MNEMOSYNE-04` release-manifest hash-equal reproduction; `T-MNEMOSYNE-05` branch-fallback resolution (3-level); `T-MNEMOSYNE-06` ontology branch survives restart (closes `branching.py:188` limitation); `T-MNEMOSYNE-07` three-way merge conflict surfacing; `T-MNEMOSYNE-08` export→import→export round-trip (datasets + ontology); `T-MNEMOSYNE-09` cold-start reconstruction; `T-MNEMOSYNE-10` GC vs. concurrent build race; `T-MNEMOSYNE-11` markings-gated export denial.
- **Regression:** existing `tests/` for ontology (`branching`, `scenarios`, `time_travel`) migrate from in-memory assumptions to durable-store tests — behavioral parity where semantics are preserved, deliberate diffs documented where the in-memory store's behavior (e.g. loss on restart) was a defect, not a feature.

---

## 8. Out of Scope

1. **Cross-cloud replication / multi-region control plane** (master plan §3.8).
2. **A custom transaction protocol, MVCC engine, or Nessie fork** — Iceberg provides transactions; Nessie is only adopted behind the interface if the spike (§5 E-1) proves necessity.
3. **Pipeline execution semantics and notebook runtimes** — HEPHAESTUS (RFP-05).
4. **Lineage graph construction** — FATES (RFP-07); MNEMOSYNE supplies commit/manifest metadata as lineage input.
5. **Full temporal knowledge-graph querying** — time travel + branches cover decision-reproducibility (master plan §3.2).
6. **Warehouse migration services / heterogeneous engine federation beyond Trino** (e.g. BigQuery/Snowflake write paths) — read-only federation via Trino connectors where configured is sufficient in v5.
7. **Resurrection of removed dead code** (deleted CDC workflow/API/models etc.) — STAY DELETED (master plan §8.2).

---

## 9. Appendix A — Interfaces

**Consumed:**
- HERMES (RFP-04): lands ingested batches through `commit(dataset, batch) → snapshotRef`; supplies schema baselines/drift metadata.
- HEPHAESTUS (RFP-05): reads snapshot refs for builds, writes run outputs via commits, uses branch-fallback resolution and snapshot compare (per-node diffs).
- CHRONOS (RFP-03): durable execution for long merges/backfills/GC jobs.
- AEGIS (RFP-08): markings on datasets/branches, export gating, audit sink, approvals for AI-ontology merges.
- ODL exporters (master plan M1.g / ontology kernel): OWL/JSON-LD serialization consumed by FR-013/014.

**Provided:**
- Commit/ref API: `commit`, `list_commits`, `diff`, `checkout`, `branch`, `tag`, `merge`, `manifest`, `resolve(branch-fallback)`.
- REST: `/v1/datasets/*` (history, branches, merges, manifests, exports); CLI: `voyant branch|commit|diff|merge|export|import|manifest`.
- Events: commit/merge/branch events → FATES lineage; conflict records → notifications/approvals.
- Storage: Iceberg tables (MinIO/S3 + Polaris), Postgres control-plane schemas (documented JSON: manifests, ref catalog) — exported as part of FR-013/015.
- Concurrency contract: snapshot isolation; tag immutability; manifest refs pin snapshots against GC.

**Open questions:**
1. Ref catalog placement: pure Iceberg refs vs. Postgres-mediated cross-table refs — resolved by the N1/N3 spike ADR (master plan M2.a pattern); default here is Postgres-mediated (cross-table co-branching needs it).
2. Ontology-instance versioning depth: version object-type schemas (v5 default) vs. versioning every object instance row-by-row (expensive; likely out of scope — confirm with design partners).
3. Merge policy for concurrent ontology property changes on function-backed properties — recompute at merge or invalidate? (Coordinate with ontology kernel M1.)
4. Export size tiering: streaming export for TB-class datasets (v5 ships bounded exports + documented paths; confirm design-partner data sizes).
5. Polaris operational burden for single-node/air-gap installs — evaluate a "catalog-lite" mode (Iceberg JDBC catalog or filesystem catalog) for the edge profile (master plan §3.8-2) before M5.

---

## 10. Appendix B — Normative Sketches (shapes, not contracts)

*Final schemas ratified by the N1/N4 ADRs; sketches fix the information content the FRs require. The metadata that is Voyant-specific (commit record, manifest, ref catalog) is exported as documented JSON — that is FR-015's guarantee.*

```yaml
# Release manifest (FR-006) — the co-branching atom
release:
  id: rel_2026-12-08_001
  branch: feature/sla-v3
  created_by: alice
  code:    { git_sha: 9f3ab12, git_branch: feature/sla-v3 }
  ontology: { branch: onto/feature-sla-v3, version: 1.4.0, odl_hash: sha256:… }
  datasets:
    - { dataset: lakehouse.ops.incidents, snapshotRef: iceberg:ops/incidents@s-42 }
    - { dataset: lakehouse.ops.sla_policies, snapshotRef: iceberg:ops/sla_policies@s-7 }
  resolved_via: { incidents: branch-local, sla_policies: fallback:main }   # FR-005
  builds: [ { run: run_01H…, runner: duckdb, outputs: [ … ] } ]
  signature: { scheme: cosign, artifact: manifest.json }
```

```yaml
# Commit record (FR-001/002) — append-only history of record
commit:
  id: c_9f2…
  dataset: lakehouse.ops.incidents
  parent: c_8a1…
  snapshot_ref: iceberg:ops/incidents@s-42
  author: { principal: alice, agent_session: null }
  code: { git_sha: 9f3ab12 }
  lineage_event_ids: [ ol_run_01H… ]
  message: "ingest: postgres-cdc 2026-12-08 batch"
  marks: { row_delta: +12043, schema_version: 5 }
```

```json
// Portability export bundle (FR-013/014/015) — one dataset branch
{"voyant_export": "v1",
 "dataset": "lakehouse.ops.incidents",
 "branch": "feature/sla-v3",
 "data":   {"format": "parquet", "files": ["part-0000.parquet", "…"], "iceberg_metadata": "./metadata/v5.metadata.json"},
 "history": {"commits": "./history/commits.jsonl", "manifests": "./history/manifests.jsonl"},
 "refs":   {"catalog": "./refs/catalog.json"},
 "ontology_binding": {"odl": "./ontology/incidents.odl.yaml", "export": ["owl.ttl", "jsonld.json"]}}
```

---

## 11. Appendix C — Requirement Traceability Matrix (summary)

| FR | Benchmark # | Priority | Deliverable | Primary tests |
|----|-------------|----------|-------------|---------------|
| FR-001/002/003 | 25 | P0 | N2 | T-MNEMOSYNE-01, 02 |
| FR-004 | 26 | P0 | N3 | T-MNEMOSYNE-03 |
| FR-005/006 | 26 | P1/P0 | N4 | T-MNEMOSYNE-04, 05 |
| FR-007 | 30 | P0 | N5 | T-MNEMOSYNE-06 |
| FR-008/009 | 31 | P0/P1 | N6 | T-MNEMOSYNE-07 |
| FR-010/011/012 | 32 | P0/P1/P1 | N1, N8 | cross-engine + GC race |
| FR-013/014/015 | 33 | P0 | N7 | T-MNEMOSYNE-08, 09 |
| FR-016 | 33 | P1 | N8 | readiness API tests |
| FR-017…020 | cross-cutting | P0–P1 | N1–N8 | tenancy negatives, metering |

---

## 12. Appendix D — Risk Register

| Risk | Likelihood | Impact | Mitigation |
|------|-----------|--------|------------|
| Iceberg native refs insufficient for cross-table co-branching | Medium | High | Postgres-mediated ref catalog (default) covers it; Nessie behind interface if spike proves otherwise (E-1) |
| Polaris ops weight breaks laptop/air-gap story | Medium | Medium | Catalog-lite mode study (Open Question 5); filesystem catalog for dev profile |
| Ontology branching rewrite (in-memory → durable) regresses existing behavior | Medium | Medium | Behavioral-parity test suite before/after; documented intentional diffs (§7 regression) |
| Round-trip fidelity for OWL/JSON-LD is a rabbit hole (master plan gates ≥99.9% semantic fidelity) | Medium | Medium | Golden-file gate scoped to ODL feature set; Jena conformance oracle (E-3); no custom reasoner |
| Merge conflict UX under-specified → partners fear merging data | Medium | High | Conflict persistence (FR-009) + review UI in N6; design-partner usability drill in acceptance |
| Export at TB scale impractical in v5 | Medium | Medium | Documented size tiering (Open Question 4); streaming export explicitly deferred and stated |

---

## 13. Appendix E — Glossary

| Term | Definition in this module |
|------|---------------------------|
| Commit | Append-only transaction record binding one dataset snapshot to author, code, and lineage (FR-001) |
| Snapshot ref | Stable pointer to an Iceberg snapshot (`…@s-N`); the currency of runs and lineage (FR-003) |
| Dataset branch | Git-like ref over commit history; writes isolated per branch (FR-004) |
| Ref catalog | Postgres control plane mapping branch/tag names → snapshot refs across tables (§5) |
| Release manifest | One record binding dataset snapshots + git SHA + ontology version per build (FR-006) |
| Global Branching | Foundry analog: ontology edits (incl. AI-proposed) as reviewable diffs on branches (FR-007) |
| Branch-fallback resolution | Deterministic ref resolution chain (branch → ancestor → main) recorded in run records (FR-005) |
| Cold-start reconstruction drill | CI acceptance test: rebuild state in a vanilla engine stack from exports alone (FR-015) |
| Portability contract | The rule that every managed asset exports to open formats with verified fidelity (FR-013/014) |
