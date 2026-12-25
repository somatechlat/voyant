"""Lineage bridge: pipeline runs emit lineage through ``apps.lineage``.

Declared I/O is the only source of lineage here — a run's input/output snapshot
bindings are mapped onto the emitter's node/URN shapes and recorded with
:func:`apps.lineage.emitter.emit_build`:

* **run start** emits ``input dataset -> job`` (consumes) edges,
* **run complete** emits ``job -> output dataset`` (produced_by) edges.

The job node is ``action:pipeline.<spec_name>`` (one node per transform spec)
and every edge/run carries ``run_id``, ``spec_hash`` and ``git_sha`` metadata.
Input/output datasets carry their ``snapshot_hash`` so a lineage edge states
exactly which snapshot version flowed where.

The import is a **normal import** (fail-closed, per project law): if
``apps.lineage`` is not installed, this module fails loudly at import time —
lineage is never silently skipped.
"""

from __future__ import annotations

from typing import Any

from apps.lineage.emitter import EmitResult, emit_build
from apps.lineage.urns import NodeSpec

#: Origin label stamped on every edge this bridge emits.
LINEAGE_ORIGIN = "apps.versioning.runner"

RUN_METADATA_KEYS = ("run_id", "spec_name", "spec_hash", "git_sha", "phase")


def dataset_urn(dataset_name: str) -> str:
    """The lineage URN of a versioned dataset (validated by NodeSpec)."""
    return f"dataset:{dataset_name}"


def job_urn(spec_name: str) -> str:
    """The lineage URN of a transform spec (the run's 'job' node)."""
    return f"action:pipeline.{spec_name}"


def _run_metadata(run: Any, *, phase: str) -> dict[str, Any]:
    metadata: dict[str, Any] = {"phase": phase}
    for key in ("run_id", "spec_name", "spec_hash", "git_sha"):
        value = getattr(run, key, None)
        if key == "run_id":
            value = str(value) if value is not None else ""
        metadata[key] = value or ""
    return metadata


def _snapshot_specs(run: Any, bindings: list[dict[str, Any]], *, phase: str) -> list[NodeSpec]:
    specs: list[NodeSpec] = []
    for entry in bindings:
        specs.append(
            NodeSpec(
                urn=dataset_urn(entry["dataset"]),
                name=entry["dataset"],
                metadata={
                    "snapshot_hash": entry["snapshot_hash"],
                    "run_id": str(run.run_id),
                    "phase": phase,
                },
            )
        )
    return specs


def emit_run_started(tenant_id: str, run: Any) -> EmitResult:
    """Emit run-start lineage: every declared input is consumed by the job."""
    if not run.input_snapshots:
        raise ValueError(
            f"run {run.run_id} has no declared input snapshots — lineage is emitted "
            "from declared I/O only"
        )
    return emit_build(
        tenant_id=tenant_id,
        # Realm identity (VOY-ARCH-LAW-00 §7 — no fallbacks): the run's own
        # realm claim is the stated source in chain (the run IS the entity the
        # fact is about) — stated verbatim, never invented; a blank claim is
        # REFUSED by the emitter with a named reason.
        realm=run.realm,
        inputs=_snapshot_specs(run, run.input_snapshots, phase="start"),
        outputs=[],
        process=NodeSpec(
            urn=job_urn(run.spec_name),
            name=run.spec_name,
            metadata=_run_metadata(run, phase="start"),
        ),
        origin=LINEAGE_ORIGIN,
        metadata=_run_metadata(run, phase="start"),
    )


def emit_run_completed(tenant_id: str, run: Any) -> EmitResult:
    """Emit run-complete lineage: the job produced every declared output.

    Only ``job -> output`` (produced_by) edges are emitted here — the
    ``input -> job`` (consumes) edges were already recorded at run start and
    re-emitting them would inflate the emission counts.
    """
    if not run.output_snapshots:
        raise ValueError(
            f"run {run.run_id} has no output snapshots — a completed run must bind "
            "its declared outputs before lineage is emitted"
        )
    return emit_build(
        tenant_id=tenant_id,
        # Realm identity (VOY-ARCH-LAW-00 §7 — no fallbacks): the run's own
        # realm claim, stated verbatim — a blank claim is REFUSED by the
        # emitter with a named reason (never invented).
        realm=run.realm,
        inputs=[],
        outputs=_snapshot_specs(run, run.output_snapshots, phase="complete"),
        process=NodeSpec(
            urn=job_urn(run.spec_name),
            name=run.spec_name,
            metadata=_run_metadata(run, phase="complete"),
        ),
        origin=LINEAGE_ORIGIN,
        metadata=_run_metadata(run, phase="complete"),
    )
