"""DuckDB pipeline runner: real execution over declared I/O (M2.d/M2.e).

A run resolves its declared inputs to snapshots, materializes them as named
tables in a fresh in-memory DuckDB, executes the spec's transform and captures
each declared output as a new content-hashed snapshot — then records everything
on a :class:`apps.versioning.models.PipelineRun` row (input/output snapshot
bindings + spec hash + git SHA) and emits lineage from the declared I/O.

Lifecycle guarantees (fail-closed):

* **Checkpoints** at phase boundaries (``inputs-loaded`` / ``transform-done`` /
  ``outputs-saved``) plus per-output progress (``checkpoint.saved_outputs``).
* **Transactional outputs**: a snapshot either exists fully or not at all
  (temp-file + atomic rename in the store; DB record + ref fast-forward in one
  transaction). A run killed at any phase boundary leaves no partial commits.
* **Resume**: ``resume_run`` continues a ``killed`` run from its checkpoint,
  re-binding the *recorded* input snapshots and skipping already-committed
  outputs. Because snapshot content is deterministically hashed, a resumed run
  reproduces byte-identical output hashes.
* **Retries**: bounded attempts from ``spec.retries`` (default 0), every attempt
  recorded in ``run.attempts``; the final failure is persisted and re-raised as
  :class:`RunFailedError` — never swallowed.
* **Kill hooks**: ``on_phase(phase, run)`` fires at every boundary (and before
  each output commit) so tests can interrupt mid-run; raising
  :class:`RunInterrupted` (or ``KeyboardInterrupt``) persists ``killed`` and
  propagates.

The git SHA is read from env ``GIT_SHA`` verbatim when it is a real hex object
name, otherwise recorded as ``""`` ("not recorded") — never invented.

Output branches: each declared output commits onto a branch ref of its output
dataset (default branch name ``main``, override per run via ``output_refs``).
The branch must already exist — the runner never invents refs — and moves
fast-forward to the new snapshot as each output commits.
"""

from __future__ import annotations

import datetime as dt
import os
import uuid
from collections.abc import Callable, Mapping, Sequence

import duckdb
from django.db import transaction
from django.utils import timezone

from apps.versioning import lineage_bridge
from apps.versioning.errors import (
    InvalidVersioningRequest,
    RunFailedError,
    RunInterrupted,
    RunNotFound,
    RunStateError,
    UnbornRefError,
    UndeclaredIOError,
)
from apps.versioning.models import Dataset, DatasetSnapshot, PipelineRun
from apps.versioning.refs import move_ref, resolve_ref
from apps.versioning.specs import SpecRegistry, TransformSpec
from apps.versioning.store import SnapshotRecord, SnapshotStore
from apps.versioning.validators import validate_git_sha, validate_ref_name

#: Env knob carrying the build's git SHA (read verbatim; never faked).
GIT_SHA_ENV = "GIT_SHA"

PHASE_INPUTS_LOADED = "inputs-loaded"
PHASE_TRANSFORM_DONE = "transform-done"
PHASE_OUTPUTS_SAVED = "outputs-saved"

#: Default output branch name when a run does not bind outputs explicitly.
DEFAULT_OUTPUT_REF = "main"

#: Upper bound on generated backfill ranges (days).
MAX_BACKFILL_DAYS = 366

PhaseHook = Callable[[str, PipelineRun], None]


def read_git_sha() -> str:
    """Return env ``GIT_SHA`` if it is a real hex object name, else ``""``."""
    return validate_git_sha(os.environ.get(GIT_SHA_ENV) or None)


def _resolve_input_snapshots(
    tenant_id: str,
    spec: TransformSpec,
    input_refs: Mapping[str, str] | None,
) -> list[dict[str, str]]:
    """Bind every declared input to a snapshot through its ref (fail-closed)."""
    declared = {i.dataset: i.ref for i in spec.inputs}
    overrides = dict(input_refs or {})
    unknown = set(overrides) - set(declared)
    if unknown:
        raise UndeclaredIOError(
            f"run for spec {spec.name!r} was given input refs for undeclared datasets "
            f"{sorted(unknown)!r}; declared inputs are {sorted(declared)!r}"
        )
    bindings: list[dict[str, str]] = []
    for dataset_name, default_ref in declared.items():
        ref_name = overrides.get(dataset_name, default_ref)
        snapshot = resolve_ref(tenant_id, dataset_name, ref_name)
        bindings.append({"dataset": dataset_name, "snapshot_hash": snapshot.content_hash})
    return bindings


def _resolve_output_refs(
    spec: TransformSpec,
    output_refs: Mapping[str, str] | None,
) -> dict[str, str]:
    """Bind every declared output to a branch ref name (default ``main``)."""
    overrides = dict(output_refs or {})
    unknown = set(overrides) - {o.dataset for o in spec.outputs}
    if unknown:
        raise UndeclaredIOError(
            f"run for spec {spec.name!r} was given output refs for undeclared datasets "
            f"{sorted(unknown)!r}"
        )
    bindings: dict[str, str] = {}
    for out in spec.outputs:
        ref_name = overrides.get(out.dataset, DEFAULT_OUTPUT_REF)
        validate_ref_name(ref_name)
        bindings[out.dataset] = ref_name
    return bindings


def create_run(
    *,
    tenant_id: str,
    spec: TransformSpec,
    created_by: str,
    store: SnapshotStore,
    input_refs: Mapping[str, str] | None = None,
    output_refs: Mapping[str, str] | None = None,
    backfill_of: PipelineRun | None = None,
) -> PipelineRun:
    """Create a pending run with its declared inputs bound to concrete snapshots.

    Refs are resolved **here** so the run record states exactly which snapshot
    versions it ran on — resume and backfill replay those bindings, not whatever
    the refs point at later.
    """
    input_snapshots = _resolve_input_snapshots(tenant_id, spec, input_refs)
    output_bindings = _resolve_output_refs(spec, output_refs)
    for dataset_name in output_bindings:
        if not Dataset.objects.for_tenant(tenant_id).filter(name=dataset_name).exists():
            raise InvalidVersioningRequest(
                f"output dataset {dataset_name!r} is not registered in tenant "
                f"{tenant_id!r}; register it before triggering a run"
            )
    # Fail-closed early: every output branch must already exist (it may be
    # unborn — first commit — but the ref itself is never invented here).
    for dataset_name, ref_name in output_bindings.items():
        try:
            resolve_ref(tenant_id, dataset_name, ref_name)
        except UnbornRefError:
            pass
    run = PipelineRun(
        tenant_id=tenant_id,
        spec_name=spec.name,
        spec_hash=spec.spec_hash,
        input_snapshots=input_snapshots,
        git_sha=read_git_sha(),
        created_by=created_by,
        checkpoint={
            "phase": None,
            "saved_outputs": [],
            "output_refs": output_bindings,
        },
        backfill_of=backfill_of,
    )
    run.save()
    return run


def _load_spec(run: PipelineRun, registry: SpecRegistry) -> TransformSpec:
    spec = registry.get(run.spec_name)
    if spec.spec_hash != run.spec_hash:
        raise RunStateError(
            f"spec {run.spec_name!r} changed since run {run.run_id} was created "
            f"(recorded {run.spec_hash}, registered {spec.spec_hash}); register it "
            "under a new version/name instead of mutating a live spec"
        )
    return spec


def _fire(hook: PhaseHook | None, phase: str, run: PipelineRun) -> None:
    if hook is not None:
        hook(phase, run)


def _set_checkpoint(run: PipelineRun, phase: str, saved_outputs: list[str]) -> None:
    checkpoint = dict(run.checkpoint or {})
    checkpoint["phase"] = phase
    checkpoint["saved_outputs"] = list(saved_outputs)
    run.checkpoint = checkpoint
    run.save(update_fields=["checkpoint", "updated_at"])


def _record_attempt(
    run: PipelineRun, attempt: int, started_at: dt.datetime, status: str, error: str | None
) -> None:
    attempts = list(run.attempts)
    attempts.append(
        {
            "attempt": attempt,
            "started_at": started_at.isoformat(),
            "finished_at": timezone.now().isoformat(),
            "status": status,
            "error": error,
        }
    )
    run.attempts = attempts
    run.save(update_fields=["attempts", "updated_at"])


def _attempt(
    run: PipelineRun,
    spec: TransformSpec,
    store: SnapshotStore,
    on_phase: PhaseHook | None,
) -> None:
    """One execution attempt: load inputs → transform → commit outputs."""
    checkpoint = run.checkpoint or {}
    saved_outputs: list[str] = list(checkpoint.get("saved_outputs", []))
    output_refs: dict[str, str] = checkpoint["output_refs"]
    con = duckdb.connect(":memory:")
    try:
        for index, binding in enumerate(run.input_snapshots):
            relation = store.attach(con, binding["snapshot_hash"], alias=f"in_{index}")
            con.execute(
                f'CREATE VIEW "{binding["dataset"]}" AS SELECT * FROM {relation}'
            )
        _set_checkpoint(run, PHASE_INPUTS_LOADED, saved_outputs)
        _fire(on_phase, PHASE_INPUTS_LOADED, run)

        transform = spec.resolve_transform()
        produced = transform(con)
        validated = spec.validate_transform_result(produced)
        _set_checkpoint(run, PHASE_TRANSFORM_DONE, saved_outputs)
        _fire(on_phase, PHASE_TRANSFORM_DONE, run)

        for index, out in enumerate(spec.outputs):
            if out.dataset in saved_outputs:
                continue
            _fire(on_phase, f"output-saving:{out.dataset}", run)
            scratch = f"__out_{index}"
            con.execute(f'CREATE TABLE "{scratch}" AS {validated[out.dataset]}')
            result = con.execute(f'SELECT * FROM "{scratch}"')
            columns = [item[0] for item in result.description]
            rows = result.fetchall()
            record = store.write(out.dataset, columns, rows)
            snapshot = _commit_output(
                run=run,
                dataset_name=out.dataset,
                ref_name=output_refs[out.dataset],
                record=record,
            )
            saved_outputs.append(out.dataset)
            bindings = list(run.output_snapshots)
            bindings.append(
                {"dataset": out.dataset, "snapshot_hash": snapshot.content_hash}
            )
            run.output_snapshots = bindings
            run.save(update_fields=["output_snapshots", "updated_at"])
            # The checkpoint tracks committed outputs one by one so a kill
            # between commits resumes without re-committing (idempotent anyway).
            _set_checkpoint(run, PHASE_TRANSFORM_DONE, saved_outputs)
        _set_checkpoint(run, PHASE_OUTPUTS_SAVED, saved_outputs)
        _fire(on_phase, PHASE_OUTPUTS_SAVED, run)
    finally:
        con.close()


def _commit_output(
    *,
    run: PipelineRun,
    dataset_name: str,
    ref_name: str,
    record: SnapshotRecord,
) -> DatasetSnapshot:
    """Record the output snapshot and fast-forward its branch — one transaction."""
    dataset = Dataset.objects.for_tenant(run.tenant_id).get(name=dataset_name)
    with transaction.atomic():
        try:
            head = resolve_ref(run.tenant_id, dataset_name, ref_name)
        except UnbornRefError:
            # An unborn output branch is a legitimate state: the first committed
            # output becomes its head, with no parent snapshot.
            head = None
        snapshot, created = DatasetSnapshot.record(
            tenant_id=run.tenant_id,
            dataset=dataset,
            content_hash=record.content_hash,
            ref_name=ref_name,
            created_by=str(run.run_id),
            row_count=record.row_count,
            byte_size=record.byte_size,
            storage_uri=record.storage_uri,
            parent_snapshot=head,
        )
        if created:
            # New content always fast-forwards the branch: the snapshot's
            # parent is the head recorded above, so the move is a strict FF.
            # Identical (already-recorded) content leaves the branch alone —
            # the run's output_snapshots binding is the reproducibility record.
            move_ref(
                tenant_id=run.tenant_id,
                dataset_name=dataset_name,
                name=ref_name,
                new_snapshot=snapshot,
                actor=f"run:{run.run_id}",
                force=False,
            )
        return snapshot


def execute_run(
    run: PipelineRun,
    *,
    store: SnapshotStore,
    registry: SpecRegistry,
    on_phase: PhaseHook | None = None,
) -> PipelineRun:
    """Execute (or resume) a run: bounded attempts, checkpoints, lineage.

    Raises :class:`RunInterrupted` after persisting ``killed``, and
    :class:`RunFailedError` after persisting ``failed`` — failures always
    surface with the run row recording what happened.
    """
    if run.status not in ("pending", "killed"):
        raise RunStateError(
            f"run {run.run_id} is {run.status!r}; only pending runs execute and "
            "only killed runs resume"
        )
    spec = _load_spec(run, registry)
    run.transition_to("running")
    if run.started_at is None:
        run.started_at = timezone.now()
    run.error = None
    run.save()
    lineage_bridge.emit_run_started(run.tenant_id, run)

    attempts_before = len(run.attempts)
    max_attempts = spec.retries + 1
    for attempt_no in range(1, max_attempts + 1):
        started_at = timezone.now()
        try:
            _attempt(run, spec, store, on_phase)
        except (RunInterrupted, KeyboardInterrupt) as exc:
            _record_attempt(
                run, attempts_before + attempt_no, started_at, "killed", str(exc) or None
            )
            run.transition_to("killed")
            run.error = f"run interrupted: {exc or type(exc).__name__}"
            run.save()
            raise
        except Exception as exc:
            _record_attempt(
                run, attempts_before + attempt_no, started_at, "failed", str(exc)
            )
            if attempt_no >= max_attempts:
                run.transition_to("failed")
                run.error = f"{type(exc).__name__}: {exc}"
                run.finished_at = timezone.now()
                run.save()
                raise RunFailedError(
                    f"run {run.run_id} failed after {attempt_no} attempt(s): {exc}",
                    run_id=str(run.run_id),
                ) from exc
            continue
        else:
            _record_attempt(
                run, attempts_before + attempt_no, started_at, "succeeded", None
            )
            break

    run.transition_to("succeeded")
    run.finished_at = timezone.now()
    run.error = None
    run.save()
    lineage_bridge.emit_run_completed(run.tenant_id, run)
    return run


def resume_run(
    *,
    tenant_id: str,
    run_id: str | uuid.UUID,
    store: SnapshotStore,
    registry: SpecRegistry,
    on_phase: PhaseHook | None = None,
) -> PipelineRun:
    """Resume a killed run from its checkpoint (identical output hashes)."""
    run = PipelineRun.objects.for_tenant(tenant_id).filter(run_id=run_id).first()
    if run is None:
        raise RunNotFound(f"run {run_id!r} does not exist in tenant {tenant_id!r}")
    if run.status != "killed":
        raise RunStateError(
            f"run {run_id!r} is {run.status!r}; only killed runs can be resumed"
        )
    return execute_run(run, store=store, registry=registry, on_phase=on_phase)


def daily_ref_maps(
    date_range: tuple[str, str], ref_template: str, spec: TransformSpec
) -> list[dict[str, str]]:
    """One input-ref map per day in ``date_range`` (inclusive, ISO dates).

    ``ref_template`` must contain ``{date}``; each declared input dataset is
    bound to the templated ref name for that day.
    """
    if "{date}" not in ref_template:
        raise InvalidVersioningRequest(
            f"backfill ref_template {ref_template!r} must contain '{{date}}'"
        )
    try:
        start = dt.date.fromisoformat(date_range[0])
        end = dt.date.fromisoformat(date_range[1])
    except (TypeError, ValueError) as exc:
        raise InvalidVersioningRequest(
            f"backfill date_range {date_range!r} must be two ISO dates (YYYY-MM-DD)"
        ) from exc
    if end < start:
        raise InvalidVersioningRequest(
            f"backfill date_range {date_range!r} ends before it starts"
        )
    span = (end - start).days + 1
    if span > MAX_BACKFILL_DAYS:
        raise InvalidVersioningRequest(
            f"backfill date_range spans {span} days; the cap is {MAX_BACKFILL_DAYS}"
        )
    maps: list[dict[str, str]] = []
    for offset in range(span):
        day = (start + dt.timedelta(days=offset)).isoformat()
        maps.append(
            {
                i.dataset: ref_template.format(date=day)
                for i in spec.inputs
            }
        )
    return maps


def create_backfill_runs(
    *,
    tenant_id: str,
    spec: TransformSpec,
    backfill_of: PipelineRun,
    created_by: str,
    store: SnapshotStore,
    ref_maps: Sequence[Mapping[str, str]] | None = None,
    date_range: tuple[str, str] | None = None,
    ref_template: str = "{date}",
) -> list[PipelineRun]:
    """Create pending child runs (``backfill_of``) for a ref list or a date range.

    Exactly one of ``ref_maps`` (one input-ref map per child) or ``date_range``
    (daily children via ``ref_template``) must be given. Children are created
    with their input snapshots bound now and executed separately — creating a
    backfill never silently runs anything.
    """
    if (ref_maps is None) == (date_range is None):
        raise InvalidVersioningRequest(
            "create_backfill_runs needs exactly one of ref_maps= or date_range="
        )
    if date_range is not None:
        maps = daily_ref_maps(date_range, ref_template, spec)
    elif ref_maps:
        maps = [dict(m) for m in ref_maps]
    else:
        raise InvalidVersioningRequest("create_backfill_runs ref_maps must not be empty")
    children: list[PipelineRun] = []
    for ref_map in maps:
        children.append(
            create_run(
                tenant_id=tenant_id,
                spec=spec,
                created_by=created_by,
                store=store,
                input_refs=ref_map,
                backfill_of=backfill_of,
            )
        )
    return children
