# ADR 005: Computed Lineage Event Schema — OpenLineage-Aligned, Ontology-Extended (`apps/lineage`)

- **Status:** Proposed
- **Date:** 2026-12-09
- **Context:** The master plan (§3.4) makes computed lineage one of the four M1 subsystems. Today lineage is best-effort and scraped: `apps/governance/models.py` has `LineageNode` graph models fed ad hoc, and lineage hints sit in `apps/core/lib/events.py`, `apps/mcp/tools_catalog.py`, and `apps/intent/engine.py`. Nothing guarantees a write produced a lineage record. The M1 gate requires: *"100% of governed writes emit lineage (CI turns red otherwise)"*, with M1.b owning the event schema + log + CI instrumentation (12 ew) and M1.c the emitters (14 ew). The acceptance principle (§3.4) is: **if a write did not emit a lineage event, it did not happen.**
- **Decision Drivers:** (1) Interop — OpenLineage export is an M6 GA item and a kill-shot against lock-in; a proprietary envelope would need a lossy converter later. (2) Completeness — events must answer "what did this decision know, which code ran, which agent acted, did it pass its evals" in one query (§3.4), which OpenLineage core fields alone cannot express. (3) Provable coverage — the "untracked write = red build" gate must be mechanical (CI), not a review convention. (4) Fail-closed (PD-2) — lineage is not best-effort; a write whose lineage cannot be recorded must not commit. (5) Rebuildable truth (P4) — never scrape logs; the event log is the source of truth and the graph is a derived index. (6) Real infra (PD-4) — the CI gate runs against the real Postgres/Kafka stack, not a mock.

## Options Considered

1. **OpenLineage RunEvent envelope + custom facets (recommended).**
   - *Pros:* interop and export for free (M6 "OpenLineage export GA" becomes emit-and-forward); standard tooling can consume the core; the schema discipline of upstream review; extensions stay in facets, so core compatibility is preserved by construction.
   - *Cons:* custom facets are an extension point, not a standard — external consumers see only the core; the facet vocabulary is ours to govern; upstream spec drift must be tracked (mitigated: ODL is canonical internally, §6.7 pattern — the kernel never depends on an external schema for its own semantics).
2. **Fully custom event schema.**
   - *Pros:* exact fit to ontology semantics; no external spec to track.
   - *Cons:* the OpenLineage export becomes a separate translator project with permanent drift risk; loses the interchange story that underpins the portability thesis; rejected — this is the "fragmented formats" column of the competitive table, not ours.
3. **OpenLineage as-is, no extensions.**
   - *Pros:* maximum interop.
   - *Cons:* cannot carry ontology/agent/eval/markings facts without abusing core fields; "which agent acted / did the eval pass" becomes an unqueryable side table; rejected — the facets are the whole point.
4. **Log-scraping / ORM-scraping derived lineage (status quo, ad hoc).**
   - *Pros:* nothing to design.
   - *Cons:* P4 explicitly forbids it; incomplete by construction; unprovable; rejected and, per PD-9, the ad-hoc scrape hints are superseded by emitters (M1.c).

## Decision

1. **The event envelope is the OpenLineage `RunEvent`**, with core fields used verbatim and never redefined: `eventType` (`START` / `COMPLETE` / `FAIL` / `ABORT`), `eventTime`, `run` (UUID `runId` + facets), `job` (`namespace`, `name` + facets), `inputs` / `outputs` (datasets: `namespace`, `name` + facets), `producer`, `schemaURL`. Voyant-specific facts travel exclusively in custom facets following the OpenLineage custom-facet convention (distinct facet name + `_schemaURL`), never by overloading standard fields.

2. **Facet vocabulary (v1):**
   - `run.facets.code` — `{ gitSha, branch }` of the transform/action code.
   - `run.facets.ontology` — `{ branch, version }` of the ontology branch in effect (§3.3 co-branching; M2 fills the dataset ref).
   - `run.facets.markings` — `{ inputs: [...], result: [...] }` — the marking computation of ADR 006, carried on the event so propagation is *provable*, not assumed.
   - `job.facets.sql` — `{ query }` when the job is a SQL transform.
   - `job.facets.agent` — `{ session, tool, model, promptHash }` for agent tool calls (never the prompt text — hashes only; prompt content stays in the model broker's marking-aware store).
   - `job.facets.eval` — `{ suite, case, score }` for eval runs (M3 consumes this schema; M1 only reserves the field).
   - `dataset.facets.version` — `{ snapshotRef }` binding a dataset to its versioning-store ref (ADR 008; value convention fixed once the M2.a spike picks the ref format).
   - Column/property-level lineage uses the standard `columnLineage` facet; function-backed properties map their ODL `declared_inputs` / `declared_outputs` (ADR 007) onto it — **lineage by construction (P4)**.

3. **Identity conventions:** datasets are `(namespace, name)` pairs — lakehouse tables as `lakehouse.<schema>` / `<table>@<ref>`, ontology entities as `ontology` / `<ObjectType>:<objectId>#<property>`. Job namespaces partition producers (`voyant.pipelines`, `voyant.actions`, `voyant.ingestion`, `voyant.ml`, `voyant.agents`, `voyant.apps`, `voyant.webhooks`, `voyant.eval`). Names and IDs are stable and machine-generated; display names are not identifiers.

4. **Storage:** an append-only **lineage event log in Postgres** (the source of truth), with an optional Kafka mirror topic for streaming consumers. The lineage graph (datasets → transforms → objects → properties → actions → apps → agents) is a **derived index that can be rebuilt from the log at any time**. Never scrape logs (P4). The REST/GraphQL query API (M1.d) reads the graph index; the log answers forensic "as-of run X" questions.

5. **Emitters and atomicity (fail-closed):** every governed write path — ingestion, pipeline runs (declared I/O), `action_executor`, ML train/serve, agent tool calls, no-code app actions, webhook side effects — emits through one sanctioned outbox API. The event is written **in the same transaction as the write** (transactional outbox): if the event cannot be recorded, the write does not commit (PD-2). "Best-effort lineage" does not exist in this design.

6. **"Untracked write = red build" — the CI mechanism (M1.b exit criterion), two independent gates on the real stack:**
   - **Static gate (unregistered writer = red build):** an AST scan of `apps/` fails the build on raw write calls (`Model.save()`, `bulk_create`, `QuerySet.update()/delete()`, raw cursor `execute()` with DML, object-store/Iceberg commit helpers) outside an explicit allowlist of write-path modules. Each allowlist entry must map to a **registered emitter** in a checked-in registry (module → emitter → job namespace). A write path with no emitter entry, or an emitter entry with no implementation, fails the scan. New write paths cannot merge unnoticed.
   - **Dynamic gate (write without event = red build):** ORM write instrumentation (signals scoped to the test run) records every write into a test-scope ledger with its transaction ID; a scripted E2E scenario (ingest → action → transform → ML → webhook) then asserts **1:1 write↔event correspondence** — every recorded write has exactly one lineage event in the same transaction, and no event exists without a write. This runs against the real Postgres stack (PD-4), in CI, on every merge.
   - Neither gate may be skipped or downgraded to a warning; a red lineage gate blocks the M1 gate exactly like a failing test (PD-6).

7. **Export:** OpenLineage events out natively (M6 GA); lineage subgraphs export as JSON-LD to interoperate with the portable-ontology story (ADR 007). Standard fields survive the round trip by construction (Decision 1).

## Consequences

- **Positive:** interop and the M6 OpenLineage GA item are emit-and-forward, not a translator project; "one query" forensics (decision × code × agent × eval) falls out of the facet design; the coverage guarantee is mechanical and review-independent; propagation proof for markings (ADR 006) rides on the same events; the graph UI (Monocle-lite, M1.d) has a stable substrate.
- **Negative:** the facet vocabulary is ours to version and govern (mitigated: schemaURL per facet + additive-only rule; breaking changes require a new ADR per the Flightbook change-control rule); the transactional outbox adds one write per transaction on hot paths (write overhead is a measured number — record it from M1.b CI runs, never estimate it in docs, PD-3); raw-SQL and object-store writes need explicit emitter calls, which is deliberate friction — that friction is the feature.
- **Supersession:** the ad-hoc lineage hints in `core/lib/events.py`, `mcp/tools_catalog.py`, and `intent/engine.py` are replaced by emitters in M1.c (PD-9). The `governance.LineageNode` graph models may back the derived index until M1.d; the event log is the truth either way.

## Compliance

- **PD-1 (no fake):** every emitter either exists and is covered by the two CI gates or the build is red; no emitter may "best-effort swallow" (PD-2) — an unrecorded write aborts the write itself.
- **PD-3 (measured truth):** this ADR states no performance numbers. Event-log overhead, storage growth, and query latency are recorded only from M1.b/M1.d runs on real infra.
- **PD-4 / PD-5:** the gates run on the real Postgres stack; M1's "100% of governed writes emit lineage" claim is only made when QC re-runs both gates green (Flightbook §4, §5).
- **Flightbook §5 M1 gate** — "CI turns red otherwise" is implemented by Decisions 6a+6b and is the acceptance test for M1.b/M1.c.
