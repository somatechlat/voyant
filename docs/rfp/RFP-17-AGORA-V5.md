# VOYANT-RFP-17 — AGORA, Marketplace & Distribution

**Document ID:** VOYANT-RFP-17-AGORA-V5
**Status:** Active
**Version:** 5.0.0
**Date:** 2026-12-08
**Series:** Voyant v5 Module RFPs (RFP-13 … RFP-18)
**Compliance:** ISO/IEC/IEEE 29148:2018 · ISO/IEC 25010:2023 · ISO/IEC 29119-x
**Benchmark target:** Palantir Foundry distribution/marketplace (function 67) + FDE bootcamp/vertical-pack tradecraft
**Program plan:** `docs/plans/2026-12-08-VOYANT-V5-OPEN-PALANTIR-MASTER-PLAN.md` (M6 — Ecosystem: packs, standards; principle P10 "encode the tradecraft")

> **Truth discipline:** "Voyant today" cells cite paths verified 2026-12-08. The capsule subsystem is real (registry, install/execute, import/export with checksums) and directly analogous to Foundry distribution — but its "signing" is a **SHA-256 content hash** (`apps/capsules/services/capsule_core.py:47-56`), i.e. integrity without authenticity. This RFP fixes that; it does not claim asymmetric signing exists today.

---

## 1. Module Charter

### 1.1 Mission

AGORA is the **exchange**: the mechanism by which applications, data assets, and ontology types move between organizations and installations — as signed, versioned, dependency-resolved packs — and the **vertical packs** ("bootcamp-in-a-box") that encode Palantir's FDE tradecraft as product: sample ontologies, industry datasets, evals, a demo app, and a 5-day playbook, so time-to-value is measured in days and does not require staffing (principle P10, kill-shot #5). Where the ontology is the kernel (P1), AGORA is how kernels *travel*.

### 1.2 Codename rationale

The Athenian agora was the marketplace *and* the civic commons: where goods, ideas, and reputations changed hands under public rules everyone could inspect. In the Voyant sight/oracle naming strategy, AGORA names distribution with public rules — open formats, signed provenance, published compatibility — the anti-lock-in marketplace.

### 1.3 Boundaries

| In scope | Out (delegated) |
|---|---|
| Pack format: apps + data assets + ontology types + evals + docs, versioned & dependency-resolved | Pack **execution** semantics (app runtime, action governance) → NOMOS RFP-02 / PANTHEON RFP-13 |
| Registry: publish, discover, install, upgrade, uninstall across organizations | Fleet signing primitives / update transport → **PHAROS RFP-14** (shared library) |
| Signed bundles: provenance, verification, trust policy | Identity & tenancy → **AEGIS RFP-08** |
| Vertical packs & 5-day playbooks (curriculum as artifacts) | Curriculum delivery/services (explicitly never staffed — P10) |
| Compatibility & migration declarations (schema/ontology versions) | Ontology schema evolution semantics → **AUGUR RFP-01** |
| Discovery surfaces in UI (browse/search packs) | Billing/revenue share → **FORTUNA RFP-18** (metering only) |

---

### 1.4 Success metrics (module-level)

| Metric | Target | Gate |
|---|---|---|
| Partner runs a vertical pack end-to-end | < 1 week | Master-plan M6 exit |
| Install → first governed write-back on pack contents | < 1 working day | NFR-006 |
| Tampered/untrusted pack installs | 0 of ≥ 15 variants | NFR-001 |
| Capsule-legacy parity regressions during migration | **0** | Migration locks |
| Third-party manifest reader conformance | Pass (open format proof) | NFR-004 |

---

## 2. Palantir Benchmark — Function-by-Function

| # | Palantir implementation | Voyant today (file:line evidence) | Gap |
|---|---|---|---|
| 67a | Marketplace/distribution of **apps** across organizations | Capsule subsystem real and analogous: registry discovery/install (`apps/capsules/services/capsule_registry.py:25` `discover_capsules`, :127 `install_capsule`), execution (`capsule_execution.py`), structural + signature validation (`capsule_core.py:30-56`), UI (`dashboard/src/views/view-capsules.ts`). Single-registry, no cross-org distribution model | Partial |
| 67b | Distribution of **data assets** with schema + samples | None. No pack-type for datasets; dataset versioning itself lands in MNEMOSYNE RFP-06 | Missing |
| 67c | Distribution of **ontology types** (objects/links/actions) across orgs | Capsule bundles carry capsule "soul/body/governance" export schemas (`capsule_export.py:23-77`) but no ontology-type pack contract or cross-version mapping | Partial |
| 67d | Vertical packs / bootcamp-in-a-box (sample ontologies, industry data, playbooks) | None. `examples/` was removed in M0 dead-code purge; no pack corpus, no curriculum artifacts | Missing |
| 67e | Cross-organization exchange: export/import with integrity verification | Real: `import_capsule` (`capsule_import.py:41`), `import_tenant_capsules` (:135), `export_capsule` (`capsule_export.py:85`), `verify_export_checksum` (:143), bundle checksum `_compute_checksum` (:218). Integrity yes; authenticity no (hash only) | Partial |
| 67f | Signed bundles with provenance (who published, what changed) | Hash-as-signature only (`capsule_core.py:47-51` compares `registry_signature` to SHA-256 content hash); no keypair, no provenance record, no trust policy | Partial |
| 67g | Discovery surface: browse/search installable assets | App-level service registry real (`apps/discovery/models.py:10` `ServiceDefinition`, `apps/discovery/api.py:221` `register_service`) + capsule discovery (`capsule_registry.py:25`); no pack catalog/search UI | Have (registry layer) |

**Tally: Have 1 · Partial 4 · Missing 2.**

### 2.1 Verified evidence inventory (2026-12-08)

- **Capsule registry (`apps/capsules/services/capsule_registry.py`):** `discover_capsules` (:25), `list_installed_capsules` (:69), `load_system_capsules` (:95), `validate_capsule_definition` (:118), `install_capsule` (:127), `load_capsule_by_id` (:176).
- **Execution & validation:** `capsule_execution.py`; `capsule_core.py` — structural + signature validation (:30), SHA-256 content-hash check against `registry_signature` (:47-56), certification postcondition sets the hash as signature (:71, :95-97).
- **Import/export:** `capsule_import.py` — `import_capsule` (:41), `import_tenant_capsules` (:135); `capsule_export.py` — export schemas `CapsuleSoulExport`/`CapsuleBodyExport`/`CapsuleGovernanceExport` (:23-51), `export_capsule` (:85), `verify_export_checksum` (:143), `_compute_checksum` (:218); dedicated `capsule_signing.py`.
- **Discovery:** `apps/discovery/models.py:10` `ServiceDefinition`; `apps/discovery/api.py:205-221` `ServiceRegisterRequest` / `register_service`.
- **UI:** `dashboard/src/views/view-capsules.ts` (list/activate/suspend/archive flows).
- **Honest limitation:** "signing" today = SHA-256 integrity hash, **not** asymmetric authenticity (see benchmark row 67f).

---

## 3. Functional Requirements

| ID | Requirement | Acceptance Criteria (testable) | Pri |
|---|---|---|---|
| RFP-17-FR-001 | Pack format: a signed archive carrying apps, data samples/assets, ontology types, evals, docs, and a manifest with dependencies/compatibility | Manifest schema validates; a pack with all five payload kinds round-trips (publish → install → export) with identical content hash; unknown payload kinds rejected | P0 |
| RFP-17-FR-002 | Asymmetric signing + provenance: each pack version signed by a publisher key; verification uses a trust policy | Install of a pack signed by an untrusted key is refused (policy: allowlist/TOFU configurable); provenance record shows publisher, key fingerprint, timestamp, parent version | P0 |
| RFP-17-FR-003 | Registry: publish, list, search, fetch pack metadata across organizations | A pack published in org A is discoverable by org B per sharing policy and installable; search by name/type/version/industry works; access denials audited | P0 |
| RFP-17-FR-004 | Dependency resolution + compatibility gates (platform version, ontology schema version) | Installing a pack with unsatisfiable deps fails cleanly with actionable errors; installing across an incompatible ontology schema version is blocked with a migration pointer | P0 |
| RFP-17-FR-005 | Upgrade/uninstall with impact analysis | Upgrading a pack reports affected apps/types before commit; uninstall blocks (or cascades with explicit consent) when dependent artifacts exist; all state changes audited | P0 |
| RFP-17-FR-006 | Vertical packs: industry pack ships sample ontology + datasets + evals + demo app + 5-day playbook | First vertical pack (EU utilities — master-plan design-partner walkthrough) installs on a fresh instance and the demo app executes a governed write-back within one working session | P0 |
| RFP-17-FR-007 | Playbook artifacts: day-by-day curriculum, scripts, and validation checkpoints as pack content | Playbook renders in-platform (docs surface, PANTHEON RFP-13 FR-012); each checkpoint is an executable validation (CLI or eval) that passes on the installed pack | P1 |
| RFP-17-FR-008 | Ontology-type packs: objects/links/actions install with version mapping and non-destructive merge | Installing an overlapping type set merges per AUGUR RFP-01 rules; conflicts reported pre-install; removal never destroys data (orphaned data policy documented and tested) | P1 |
| RFP-17-FR-009 | Data-asset packs: schema + profile + sample (≤ 100 MB) + optional full dataset reference | Sample installs and is queryable; full datasets referenced via MNEMOSYNE RFP-06 version pointers (never fat-attached); checksums verify | P1 |
| RFP-17-FR-010 | Cross-installation exchange: air-gapped export/import of packs via media | A pack exported from a connected instance installs on an air-gapped instance from media; signatures verify offline (trust policy pre-provisioned per PHAROS RFP-14) | P1 |
| RFP-17-FR-011 | Evals in packs: eval suites travel with apps and run against the installing instance | Pack-shipped eval suite executes post-install and reports green/red against the target instance's ontology; failures block "certified" status | P1 |
| RFP-17-FR-012 | Marketplace UI: browse, preview (manifest, provenance, changelog), install/upgrade flows | Playwright e2e: browse → preview → install → app appears; refusal path (untrusted key) visible and explained | P1 |
| RFP-17-FR-013 | Publisher tooling: `voyant pack` CLI (init, validate, sign, publish, diff) | CLI round-trip: a developer builds and publishes a pack without touching the registry internals; `diff` between versions renders human-readable changelog | P1 |
| RFP-17-FR-014 | Ratings/usage telemetry for packs (popularity, install success) | Install outcomes aggregate into registry metadata; consumed by FORTUNA RFP-18 reporting; privacy: no cross-org content leakage (negative test) | P2 |

### 3.1 Principle traceability (master plan §2)

| Requirement group | Principles served |
|---|---|
| FR-001…005 (packs, signing, registry, resolution, lifecycle) | Anti-lock-in: open formats + portable artifacts; P10 (packs are the vehicle) |
| FR-002 (provenance, trust policy) | P5 (governance is explicit and inspectable), P9 (works air-gapped) |
| FR-006, 007 (vertical packs, playbooks) | **P10** (sell outcomes on the customer's data in days; tradecraft encoded, not staffed) — kill-shot #5 |
| FR-008 (ontology type packs) | P1 (ontology kernel travels), P7 (apps bind to installed types) |
| FR-009 (data-asset packs) | P3 (data referenced by version, never detached copies) |
| FR-011 (evals in packs) | P8 (every agent/app behavior ships with its eval suite) |
| FR-013 (`voyant pack` CLI) | P7 (pro-code speed on the same model) |

---

## 4. Non-Functional Requirements (ISO/IEC 25010)

| ID | Characteristic | Target | Measurement |
|---|---|---|---|
| RFP-17-NFR-001 | Security — authenticity | 0 unverified-payload installs in tamper suite (≥ 15 variants: repack, key swap, manifest edit, payload swap) | Tamper test results |
| RFP-17-NFR-002 | Performance | Pack install ≤ 2 min for a 100 MB sample pack; registry search p95 ≤ 500 ms | Bench in CI |
| RFP-17-NFR-003 | Reliability | Install/upgrade is transactional: failed install leaves instance byte-identical (state hash before/after) | Fault-injection installs |
| RFP-17-NFR-004 | Interoperability | Pack format is documented, content-addressed, and readable without Voyant services (tar + JSON manifest + signatures) | Third-party tool reads manifest in conformance test |
| RFP-17-NFR-005 | Maintainability | Registry core ≤ 15 KLOC target; capsule subsystem retained as first-class pack payload (no rewrite of real code) | Code-size budget + migration tests |
| RFP-17-NFR-006 | Usability | A new operator installs a vertical pack and reaches first governed write-back in < 1 working day | Timed onboarding test (3 participants) |
| RFP-17-NFR-007 | Auditability | Every publish/install/upgrade/uninstall audited with actor + key fingerprint + content hash | Audit completeness check |
| RFP-17-NFR-008 | Portability | Packs install on docker-compose, k8s, and air-gap targets (PHAROS triad) | Tri-environment pack conformance |

---

## 5. Technology Selection

| Concern | Selection | Foundation | Rationale |
|---|---|---|---|
| Pack distribution transport | **OCI artifacts** (registry + `oras`-style push/pull) | CNCF (OCI spec) | **Exception E17-1**; content-addressed, air-gap-friendly, industry-standard |
| Signing | Shared Sigstore/TUF signing library with PHAROS RFP-14 | CNCF | One trust story platform-wide (see RFP-14 Exceptions E14-2) |
| Pack format | Custom manifest (JSON Schema) over OCI layers | — | Thin layer; fully documented; conformance-testable (NFR-004) |
| Registry service | In-repo registry API over Postgres metadata + MinIO/OCI blobs (existing services) | — | Reuses the 28-service footprint; no new daemon |
| Dependency resolution | Custom resolver (semver ranges + compatibility gates) | — | Small, auditable, domain-specific (ontology compatibility is not npm semantics) |
| Search/catalog | Postgres FTS first (existing `apps/search` patterns) | PostgreSQL license | No new dependency for v1 |
| Pack execution substrate | Existing capsule subsystem (`apps/capsules/services/*`) as reference implementation | — | Real code preserved and generalized — capsules become the first pack type |

### Exceptions & why no ASF option qualifies

- **E17-1 (OCI artifacts / CNCF registry):** the ASF has no generic artifact registry for signed, multi-kind, cross-org distribution. Apache Archiva is Maven-centric **and retired to the Attic** (retired 2024-02, per attic.apache.org tracking); Apache Ivy is a build-time resolver, not a distribution marketplace. OCI Distribution is an open specification (not a product) — using it is the lock-in-free choice even though the reference implementations live at CNCF. Rolling our own blob transport would be strictly worse: content addressing, resumable pull, and offline mirroring are solved problems.
- **Sigstore/TUF signing:** shared justification with PHAROS RFP-14 E14-2 (no ASF signing/update-metadata framework; custom crypto is never the faster/better option). AGORA consumes the shared library rather than choosing independently.
- **Custom registry + resolver:** no ASF project models "governed ontology types + evals + playbooks" as distributable units; the domain semantics (compatibility with ontology schema versions, non-destructive type merge) cannot be delegated to a generic package manager. The resolver is deliberately small (NFR-005).

---

## 6. Deliverables & Milestones

| Milestone | Deliverable | EW | Dependencies |
|---|---|---|---|
| M5a | Pack manifest schema + capsule-as-first-pack migration (FR-001) | 6 | AUGUR RFP-01 (type pack semantics) |
| M5b | Signing + provenance + trust policy on top of PHAROS shared library (FR-002) | 4 | PHAROS RFP-14 M5a |
| M6a | Registry API: publish/discover/fetch + dependency resolution + gates (FR-003, 004) | 7 | M5a; AEGIS RFP-08 (cross-org sharing policy) |
| M6b | Install/upgrade/uninstall transactions + impact analysis (FR-005) | 5 | M6a |
| M6c | Vertical pack #1 (EU utilities): ontology + data + evals + demo app + 5-day playbook (FR-006, 007, 011) | 8 | PANTHEON RFP-13 M4a (demo app with write-back), MNEMOSYNE RFP-06 (data pointers) |
| M6d | Marketplace UI + `voyant pack` CLI + air-gap exchange (FR-010, 012, 013) | 6 | M6a/M6b; PHAROS RFP-14 air-gap media |
| M6e | Ontology/data pack types + ratings telemetry (FR-008, 009, 014) | 5 | AUGUR RFP-01 merge rules, MNEMOSYNE RFP-06 (data refs) |

**Total: ≈ 41 engineer-weeks** (10 in M5, 31 in M6). *M6 budget in the master plan is 42 ew for the ecosystem milestone shared with governance/standards work; AGORA's share is the largest single item — vertical-pack content authoring (M6c) may partially shift to community/partner contributors, which is itself the P10 thesis.*

**Dependency graph (text form):** M5a (manifest + capsule migration) is independent; M5b (signing) waits on PHAROS RFP-14 M5a shared library (interface frozen early); M6a (registry) needs M5a + AEGIS RFP-08 sharing policy; M6b follows M6a; M6c (vertical pack #1) needs PANTHEON RFP-13 M4a for the demo app and MNEMOSYNE RFP-06 for data pointers — it is the longest-lead item and should start content design at M5; M6d needs air-gap media from PHAROS M5d. **Critical path to the P10 gate:** M6c → design-partner walkthrough (master plan §6: partner runs a pack in < 1 week).

---

## 7. Acceptance Test Plan (ISO 29119-flavored)

| Element | Definition |
|---|---|
| Levels | Unit (manifest validation, resolver, trust policy), integration (registry API round-trips, capsule migration parity), system (pack lifecycle on full stack incl. air-gap), acceptance (5-day playbook executed by a non-engineer participant) |
| Techniques | Requirements-based (per FR), tamper/forgery suite (≥15 variants, NFR-001), state-transition (install/upgrade/uninstall transactions), interoperability (third-party manifest reader), usability (timed onboarding) |
| Traceability | FR → test IDs; capsule legacy behaviors locked by parity tests so migration cannot regress real code |
| Entry criteria | PHAROS signing library available (or stubbed behind interface with recorded vectors); AUGUR RFP-01 merge rules drafted |
| Exit criteria | All P0 FRs pass; tamper suite fully refused; vertical pack #1 completes the design-partner walkthrough (master plan §6 scenario) end-to-end; air-gap exchange drill signed off |
| Regression | Pack conformance suite runs in CI on format changes; registry API contract tests on every PR |

**Test ID conventions (examples):** `T17-001-03` five-payload-kind round-trip hash equality (FR-001); `T17-002-02` untrusted-key refusal under TOFU policy (FR-002, NFR-001); `T17-004-01` unsatisfiable-dependency clean failure (FR-004); `T17-005-04` uninstall cascade-with-consent path (FR-005); `T17-006-01` design-partner walkthrough: pack install → governed write-back in one session (FR-006, NFR-006); `T17-010-02` air-gap media exchange offline signature verification (FR-010); `T17-parity-*` capsule-legacy parity locks (migration safety).

---

## 8. Out of Scope (Explicit)

- **Public commercial marketplace** (payments, revenue share, billing) — AGORA is a distribution mechanism; FORTUNA RFP-18 meters usage. A hosted public catalog is a post-GA business decision.
- Building a general package manager (npm/pip semantics, arbitrary code hooks).
- Curating third-party pack quality (community packs ship with provenance + evals; certification is opt-in and later).
- Data-privacy review of shared datasets (publishers own compliance; pack metadata declares jurisdiction hints only).
- Services-led bootcamps — P10 anti-principle: the tradecraft ships as artifacts, never as billable FTE.
- Java/mobile clients for pack tooling (PANTHEON RFP-13 out-of-scope inherits).

---

## 9. Appendix A — Interfaces

| Interface | Direction | Contract |
|---|---|---|
| Signing + transport | AGORA ↔ PHAROS RFP-14 | Shared Sigstore/TUF library; offline trust provisioning for air-gap |
| Ontology type packs + merge | AGORA ↔ AUGUR RFP-01 | Type/link/action schema versions, non-destructive merge rules, conflict reports |
| Pack execution (apps, actions) | AGORA → NOMOS RFP-02 / PANTHEON RFP-13 | Pack-shipped apps bind to local governed actions; receipts remain local |
| Data pointers | AGORA ↔ MNEMOSYNE RFP-06 | Dataset version refs in manifests (never fat-attached data) |
| Evals in packs | AGORA ↔ CRUCIBLE RFP-10 | Eval suite format + execution harness reused |
| Usage telemetry | AGORA → FORTUNA RFP-18 | Pack install/success/popularity aggregates |
| Existing capsule APIs | Preserved | `apps/capsules/services/*` (registry, import/export, execution) remain supported through migration |
| Discovery registry | Reused | `apps/discovery/` (`ServiceDefinition`, `register_service`) pattern extended to pack catalog |

## 10. Appendix B — Open Questions

1. **Trust bootstrap** — TOFU vs. curated allowlist for the first publisher keys? Proposal: TOFU for community packs + signed key transparency log later; curated list for Voyant-shipped vertical packs.
2. **Capsule → pack migration** — keep capsules as a deprecated alias for one minor cycle, or hard-cut? Proposal: alias + parity tests for one cycle (real code preserved either way).
3. **Playbook interactivity** — is a 5-day playbook static docs + executable checkpoints (FR-007 v1), or an interactive guided mode? Proposal: static + checkpoints v1; guided mode is PANTHEON RFP-13 M6 surface if design partners demand it.
4. **Cross-org sharing policy** — governed by AEGIS RFP-08 markings? Proposal: pack visibility inherits marking lattice; unmarked packs are org-private by default.
5. **Vertical pack ownership** — pack #1 (EU utilities) content authored by core team or design partner? Proposal: co-authored; the playbook quality bar is the P10 gate either way.

---

*End of VOYANT-RFP-17-AGORA-V5. Related: RFP-14 PHAROS (signing/transport), RFP-01 AUGUR (type packs), RFP-06 MNEMOSYNE (data refs), RFP-13 PANTHEON (apps/UX), RFP-10 CRUCIBLE (evals), RFP-18 FORTUNA (usage).*
