"""ScrapeSchedule and ScrapeExport endpoints for the v4.0 scraper API.

Schedule writes carry the trigger-enable contract (VOY-19-013 · AC-19-015):
flows are created ``disabled: true``, enabling is a human approval item routed
through the ONE approvals queue (O-11) and only a granted, human-decided
approval enables a trigger — fail-closed with a denial receipt otherwise, and
the update response surfaces the refusal verdict (``enable_refused`` +
named code + ``enable_denial_receipt_id``) — never a swallowed denial
(VOY-ARCH-LAW-00).
Every schedule write path emits a receipt (PLAN-GOV-02).

Schedule reads serve the scheduler↔UI read contract (the timing contract in
``scheduler/__init__`` · AC-19-015 · AC-06E-007, previously prose only):
``GET /schedules/{id}/firings`` serves the ``ScheduleFiring`` ledger rows and
every schedule response carries ``next_fire_utc`` (computed by the real cron
parser — never guessed) and ``enable_approval`` (the ONE enable-approval
linkage, fail-closed). Response schemas never serialize secrets/credentials.
"""

from django.shortcuts import get_object_or_404
from ninja import Schema
from ninja.errors import HttpError

from apps.core.security.auth import require_permission
from apps.governance.models_receipts import Receipt
from apps.governance.receipts import ReceiptLedger

from .api_core import scraper_v2_router
from .scheduler.cron import CronExpression, CronExpressionError, InvalidTimezoneError
from .scheduler.read_state import enable_approval_state, firing_row, next_fire_utc
from .scheduler.service import (
    SCHEDULE_RESOURCE_TYPE,
    ScheduleEnableRefused,
    apply_enable,
    request_enable,
)
from .tenant_scope import require_tenant_id

# ---------------------------------------------------------------------------
# ScrapeSchedule Schemas & Endpoints
# ---------------------------------------------------------------------------


class ScheduleCreateSchema(Schema):
    task_id: str
    cron_expr: str
    timezone: str = "UTC"


class ScheduleUpdateSchema(Schema):
    cron_expr: str | None = None
    timezone: str | None = None
    enabled: bool | None = None
    sla_minutes: int | None = None


class ScheduleResponseSchema(Schema):
    """One schedule as the dashboard renders it — read contract included.

    ``next_fire_utc`` — the computed next cron slot (ISO-8601 UTC) or null
    when no next fire can be honestly promised (enable not in effect / no
    computable future slot); never a guessed value.
    ``enable_approval`` — the ONE enable-approval linkage state, fail-closed:
    ``none`` | ``pending`` | ``approved`` | ``rejected`` (``approved`` only
    for a live, applied, human-decided grant).
    """

    id: str
    task_id: str
    cron_expr: str
    timezone: str
    enabled: bool
    next_fire_utc: str | None
    next_evaluation_utc: str | None
    enable_approval: str
    sla_minutes: int
    created_at: str
    updated_at: str


class ScheduleUpdateResponseSchema(ScheduleResponseSchema):
    """The update response — the schedule PLUS this call's enable verdict.

    VOY-ARCH-LAW-00: the caller must always be able to tell "enable granted
    and applied" from "enable refused; the schedule is still disabled" — a
    refusal is NEVER swallowed. Shape follows the repo's frozen verdict
    contract pattern (a boolean verdict + a named reason, like the approvals
    serializer's ``can_decide``/``decide_block_reason``) and carries the
    denial receipt reference so the refusal is traceable in the ledger.
    The refusal travels as verdict fields on the 200 (not a 409): the same
    PUT may also apply non-enable field changes that DID succeed and are
    receipted ``schedule.updated`` — an error status would misreport those.

    *   ``enable_refused`` — true only when THIS call requested ``enabled:
        true`` and the enable was refused fail-closed (the schedule remains
        ``disabled``); false otherwise (no enable requested, or the enable
        was granted and applied).
    *   ``enable_refused_code`` — the service's named refusal code, verbatim
        (``no_approved_enable`` | ``human_only``); null when not refused.
    *   ``enable_refused_reason`` — the refusal message, verbatim (SR-08).
    *   ``enable_denial_receipt_id`` — the ``schedule.enable_denied`` denial
        receipt written by the service (PLAN-GOV-02); null when not refused.
    """

    enable_refused: bool
    enable_refused_code: str | None
    enable_refused_reason: str | None
    enable_denial_receipt_id: str | None


class FiringResponseSchema(Schema):
    """One ``ScheduleFiring`` ledger row (newest slot first from the list).

    ``slot_utc`` — the claimed cron slot; ``fired_at`` — when the firing
    reached its recorded outcome (null while the slot is still claimed and
    unexecuted); ``run_id`` — the per-firing ``ScrapeRun`` PK (null until a
    run record exists) travelling separately from ``job_id``, the stored
    ``ScrapeJob`` PK (identity law).
    """

    slot_utc: str
    status: str
    fired_at: str | None
    run_id: str | None
    job_id: str


def _serialize_schedule(schedule) -> dict:
    """The response object of ``ScheduleResponseSchema`` for one schedule."""
    next_slot = next_fire_utc(schedule)
    return {
        "id": str(schedule.id),
        "task_id": str(schedule.task_id),  # type: ignore[attr-defined]
        "cron_expr": schedule.cron_expr,
        "timezone": schedule.timezone,
        "enabled": schedule.enabled,
        "next_fire_utc": next_slot,
        # The next evaluation instant is the same cron slot the engine will
        # evaluate; null while the enable is not in effect (never guessed).
        "next_evaluation_utc": next_slot,
        "enable_approval": enable_approval_state(schedule),
        "sla_minutes": schedule.sla_minutes,
        "created_at": schedule.created_at.isoformat(),
        "updated_at": schedule.updated_at.isoformat(),
    }


def _actor(request) -> str:
    """The API principal (human/CLI surface; agent tools carry their own lane)."""
    return getattr(request.auth, "user_id", None) or "unknown-api-principal"


def _validate_schedule_config(cron_expr: str, timezone_name: str) -> None:
    """Fail-closed config check — the PKG-W1 cron parser is pinned (19 §10)."""
    try:
        CronExpression.parse(cron_expr, timezone_name)
    except (CronExpressionError, InvalidTimezoneError) as exc:
        from ninja.errors import HttpError

        raise HttpError(400, f"invalid schedule config: {exc}") from exc


def _kestra_client():
    """The ONE Kestra client for schedule sync (lazy import: no import cycle)."""
    from apps.kestra_adapter import KestraClient

    return KestraClient()


def _sync_flow_disabled(schedule, *, actor: str = "") -> dict:
    """Create/update the schedule's Kestra flow disabled; engine errors surface.

    Raises the adapter's KestraError unchanged so the caller can decide the
    HTTP status and rollback — never swallowed, never silent.
    """
    from apps.kestra_adapter import sync_scrape_schedule

    return sync_scrape_schedule(schedule, _kestra_client(), actor=actor)


@scraper_v2_router.post(
    "/schedules",
    response={201: ScheduleResponseSchema},
    auth=require_permission("write:jobs"),
)
def create_schedule(request, payload: ScheduleCreateSchema):
    from .models import ScrapeJob, ScrapeSchedule

    tenant_id = require_tenant_id(request)
    _validate_schedule_config(payload.cron_expr, payload.timezone)
    task = get_object_or_404(ScrapeJob, job_id=payload.task_id, tenant_id=tenant_id)
    # Flows are created `disabled: true` (VOY-19-013 · AC-19-015) — a new
    # schedule never fires until a human-approved enable is applied.
    schedule = ScrapeSchedule.objects.create(
        task=task,
        tenant_id=tenant_id,
        cron_expr=payload.cron_expr,
        timezone=payload.timezone,
        enabled=False,
    )
    # Kestra is the ONE execution engine (VOY-ARCH-LAW-00): the flow is
    # created disabled. A failed sync removes the row and surfaces 503 — the
    # caller never receives a stored schedule that has no engine artifact.
    try:
        synced = _sync_flow_disabled(schedule, actor=_actor(request))
    except Exception as exc:
        from apps.kestra_adapter import KestraError

        if not isinstance(exc, KestraError):
            raise
        schedule.delete()
        raise HttpError(503, f"Kestra flow sync failed: {exc}") from exc
    ReceiptLedger.write(
        tenant_id,
        kind=Receipt.Kind.MUTATION,
        action="schedule.created",
        actor=_actor(request),
        actor_lane=Receipt.Lane.USER,
        resource_type=SCHEDULE_RESOURCE_TYPE,
        resource_id=str(schedule.id),
        outcome=Receipt.Outcome.SUCCESS,
        before=None,
        after={
            "enabled": False,
            "cron_expr": schedule.cron_expr,
            "timezone": schedule.timezone,
        },
        details={
            "kestra_namespace": synced["namespace"],
            "kestra_flow_id": synced["flow_id"],
            "kestra_revision": synced["revision"],
            "kestra_trigger_disabled": synced["trigger_disabled"],
        },
        undo={"undoable": False},
    )
    return 201, _serialize_schedule(schedule)


@scraper_v2_router.get("/schedules")
def list_schedules(request, enabled: bool | None = None, limit: int = 100):
    from .models import ScrapeSchedule

    tenant_id = require_tenant_id(request)
    qs = ScrapeSchedule.objects.filter(tenant_id=tenant_id)
    if enabled is not None:
        qs = qs.filter(enabled=enabled)
    return [_serialize_schedule(s) for s in qs[:limit]]


@scraper_v2_router.get("/schedules/{schedule_id}", response=ScheduleResponseSchema)
def get_schedule(request, schedule_id: str):
    from .models import ScrapeSchedule

    tenant_id = require_tenant_id(request)
    schedule = get_object_or_404(ScrapeSchedule, id=schedule_id, tenant_id=tenant_id)
    return _serialize_schedule(schedule)


@scraper_v2_router.get(
    "/schedules/{schedule_id}/firings",
    response=list[FiringResponseSchema],
)
def list_schedule_firings(request, schedule_id: str, limit: int = 100):
    """The firing ledger of one schedule — newest claimed slot first.

    Tenant-scoped + owner-scoped: the schedule is resolved within the
    caller's tenant (a foreign schedule is a 404, the family refusal shape —
    never a hint that it exists elsewhere) and only that owner's ledger rows
    are served. An empty ledger is served as an empty list (honest empty —
    never a placeholder row).
    """
    from .models import ScheduleFiring, ScrapeSchedule

    tenant_id = require_tenant_id(request)
    schedule = get_object_or_404(ScrapeSchedule, id=schedule_id, tenant_id=tenant_id)
    firings = (
        ScheduleFiring.objects.filter(schedule=schedule, tenant_id=tenant_id)
        .select_related("schedule__task")
        .order_by("-due_at")[:limit]
    )
    return [firing_row(f) for f in firings]


@scraper_v2_router.put(
    "/schedules/{schedule_id}",
    response=ScheduleUpdateResponseSchema,
    auth=require_permission("write:jobs"),
)
def update_schedule(request, schedule_id: str, payload: ScheduleUpdateSchema):
    from .models import ScrapeSchedule

    tenant_id = require_tenant_id(request)
    schedule = get_object_or_404(ScrapeSchedule, id=schedule_id, tenant_id=tenant_id)
    changes = payload.model_dump(exclude_unset=True)
    enable = changes.pop("enabled", None)
    if "cron_expr" in changes or "timezone" in changes:
        _validate_schedule_config(
            changes.get("cron_expr", schedule.cron_expr),
            changes.get("timezone", schedule.timezone),
        )
    if "sla_minutes" in changes:
        sla = changes["sla_minutes"]
        if not isinstance(sla, int) or sla < 1 or sla > 10080:
            raise HttpError(400, "sla_minutes must be an integer between 1 and 10080")
    before = {
        "cron_expr": schedule.cron_expr,
        "timezone": schedule.timezone,
        "enabled": schedule.enabled,
        "sla_minutes": schedule.sla_minutes,
    }
    for field, value in changes.items():
        setattr(schedule, field, value)
    schedule.save()
    if enable is False and schedule.enabled:
        schedule.enabled = False
        schedule.save(update_fields=["enabled", "updated_at"])

    # Every update re-syncs the engine artifact disabled (the compiled flow
    # mirrors cron/timezone; a sync NEVER enables a trigger). On failure the
    # row is restored to its pre-call values and the API answers 503.
    try:
        synced = _sync_flow_disabled(schedule, actor=_actor(request))
    except Exception as exc:
        from apps.kestra_adapter import KestraError

        if not isinstance(exc, KestraError):
            raise
        for field, value in before.items():
            setattr(schedule, field, value)
        schedule.save()
        raise HttpError(503, f"Kestra flow sync failed: {exc}") from exc

    # This call's enable verdict (VOY-ARCH-LAW-00): surfaced to the caller,
    # never swallowed. None of these is invented — the code/message come from
    # the service's own refusal and the receipt id from the denial receipt it
    # wrote; absent a refusal they stay null.
    enable_refused = False
    enable_refused_code: str | None = None
    enable_refused_reason: str | None = None
    enable_denial_receipt_id: str | None = None

    if enable is True:
        # Trigger-enable is a human approval item (VOY-19-013): this opens
        # the ONE `action_execution` item in `/approvals` + inbox. The
        # schedule stays `disabled` until a human decision lands and is
        # applied — without a grant the enable is refused fail-closed with
        # a denial receipt (never a silent flip), and the refusal is part
        # of this response (the caller must SEE it). Applying the grant is
        # what flips the Kestra trigger (single approved path).
        request_enable(
            tenant_id,
            str(schedule.id),
            _actor(request),
            request_id=request.headers.get("X-Request-ID", ""),
        )
        try:
            apply_enable(
                tenant_id,
                str(schedule.id),
                actor=_actor(request),
                actor_lane=Receipt.Lane.USER,
                request_id=request.headers.get("X-Request-ID", ""),
            )
        except ScheduleEnableRefused as refusal:
            # Named error handling that SURFACES the failure (never a
            # swallow): the schedule stays disabled (honest) and the response
            # carries the refusal verdict + the denial receipt reference.
            enable_refused = True
            enable_refused_code = refusal.code
            enable_refused_reason = str(refusal)
            enable_denial_receipt_id = refusal.denial_receipt_id
        schedule.refresh_from_db()
    elif enable is None and schedule.enabled:
        # The re-sync above disabled the flow; a still-granted running
        # schedule is re-enabled through the same grant path.
        from apps.kestra_adapter import KestraError, TriggerEnableError, enable_trigger_from_grant
        from apps.scraper.scheduler.service import is_enable_granted

        if is_enable_granted(schedule):
            try:
                enable_trigger_from_grant(schedule, _kestra_client(), actor=_actor(request))
            except (KestraError, TriggerEnableError) as exc:
                raise HttpError(503, f"Kestra trigger enable failed: {exc}") from exc

    ReceiptLedger.write(
        tenant_id,
        kind=Receipt.Kind.MUTATION,
        action="schedule.updated",
        actor=_actor(request),
        actor_lane=Receipt.Lane.USER,
        resource_type=SCHEDULE_RESOURCE_TYPE,
        resource_id=str(schedule.id),
        outcome=Receipt.Outcome.SUCCESS,
        before=before,
        after={
            "cron_expr": schedule.cron_expr,
            "timezone": schedule.timezone,
            "enabled": schedule.enabled,
            "sla_minutes": schedule.sla_minutes,
        },
        request_id=request.headers.get("X-Request-ID", ""),
        details={
            "enable_requested": bool(enable is True),
            "enable_refused": enable_refused,
            "enable_refused_code": enable_refused_code,
            "kestra_namespace": synced["namespace"],
            "kestra_flow_id": synced["flow_id"],
            "kestra_revision": synced["revision"],
            "kestra_trigger_disabled": synced["trigger_disabled"],
        },
        undo={"undoable": False},
    )
    response = _serialize_schedule(schedule)
    response.update(
        {
            "enable_refused": enable_refused,
            "enable_refused_code": enable_refused_code,
            "enable_refused_reason": enable_refused_reason,
            "enable_denial_receipt_id": enable_denial_receipt_id,
        }
    )
    return response


@scraper_v2_router.delete(
    "/schedules/{schedule_id}",
    auth=require_permission("write:jobs"),
)
def delete_schedule(request, schedule_id: str):
    from .models import ScrapeSchedule

    tenant_id = require_tenant_id(request)
    schedule = get_object_or_404(ScrapeSchedule, id=schedule_id, tenant_id=tenant_id)
    before = {
        "cron_expr": schedule.cron_expr,
        "timezone": schedule.timezone,
        "enabled": schedule.enabled,
    }
    from apps.kestra_adapter import (
        KestraError,
        namespace_for_tenant,
        scrape_flow_id,
    )

    try:
        client = _kestra_client()
        namespace = namespace_for_tenant(str(schedule.tenant_id))
        flow_id = scrape_flow_id(schedule)
        if client.find_flow(namespace, flow_id) is not None:
            client.delete_flow(namespace, flow_id)
    except KestraError as exc:
        raise HttpError(503, f"Kestra flow delete failed: {exc}") from exc
    schedule.delete()
    # The receipt outlives the subject (forward-only ledger): the trigger
    # history of a deleted schedule stays readable (AC-19-013 family).
    ReceiptLedger.write(
        tenant_id,
        kind=Receipt.Kind.MUTATION,
        action="schedule.deleted",
        actor=_actor(request),
        actor_lane=Receipt.Lane.USER,
        resource_type=SCHEDULE_RESOURCE_TYPE,
        resource_id=schedule_id,
        outcome=Receipt.Outcome.SUCCESS,
        before=before,
        after=None,
        request_id=request.headers.get("X-Request-ID", ""),
        undo={"undoable": False},
    )
    return {"deleted": True, "id": schedule_id}


# ---------------------------------------------------------------------------
# ScrapeExport Schemas & Endpoints
# ---------------------------------------------------------------------------


class ExportCreateSchema(Schema):
    task_id: str
    format: str = "json"
    destination: str
    auto_export: bool = False


class ExportUpdateSchema(Schema):
    format: str | None = None
    destination: str | None = None
    auto_export: bool | None = None


class ExportResponseSchema(Schema):
    id: str
    task_id: str
    format: str
    destination: str
    auto_export: bool
    created_at: str
    updated_at: str


@scraper_v2_router.post(
    "/exports",
    response={201: ExportResponseSchema},
    auth=require_permission("write:jobs"),
)
def create_export(request, payload: ExportCreateSchema):
    from .models import ScrapeExport, ScrapeJob

    tenant_id = require_tenant_id(request)
    task = get_object_or_404(ScrapeJob, job_id=payload.task_id, tenant_id=tenant_id)
    export = ScrapeExport.objects.create(
        task=task,
        tenant_id=tenant_id,
        format=payload.format,
        destination=payload.destination,
        auto_export=payload.auto_export,
    )
    return 201, {
        "id": str(export.id),
        "task_id": str(export.task_id),  # type: ignore[attr-defined]
        "format": export.format,
        "destination": export.destination,
        "auto_export": export.auto_export,
        "created_at": export.created_at.isoformat(),
        "updated_at": export.updated_at.isoformat(),
    }


@scraper_v2_router.get("/exports")
def list_exports(request, task_id: str | None = None, limit: int = 100):
    from .models import ScrapeExport

    tenant_id = require_tenant_id(request)
    qs = ScrapeExport.objects.filter(tenant_id=tenant_id)
    if task_id:
        qs = qs.filter(task_id=task_id)
    return [
        {
            "id": str(e.id),
            "task_id": str(e.task_id),  # type: ignore[attr-defined]
            "format": e.format,
            "destination": e.destination,
            "auto_export": e.auto_export,
            "created_at": e.created_at.isoformat(),
            "updated_at": e.updated_at.isoformat(),
        }
        for e in qs[:limit]
    ]


@scraper_v2_router.get("/exports/{export_id}", response=ExportResponseSchema)
def get_export(request, export_id: str):
    from .models import ScrapeExport

    tenant_id = require_tenant_id(request)
    export = get_object_or_404(ScrapeExport, id=export_id, tenant_id=tenant_id)
    return {
        "id": str(export.id),
        "task_id": str(export.task_id),  # type: ignore[attr-defined]
        "format": export.format,
        "destination": export.destination,
        "auto_export": export.auto_export,
        "created_at": export.created_at.isoformat(),
        "updated_at": export.updated_at.isoformat(),
    }


@scraper_v2_router.put(
    "/exports/{export_id}",
    response=ExportResponseSchema,
    auth=require_permission("write:jobs"),
)
def update_export(request, export_id: str, payload: ExportUpdateSchema):
    from .models import ScrapeExport

    tenant_id = require_tenant_id(request)
    export = get_object_or_404(ScrapeExport, id=export_id, tenant_id=tenant_id)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(export, field, value)
    export.save()
    return {
        "id": str(export.id),
        "task_id": str(export.task_id),  # type: ignore[attr-defined]
        "format": export.format,
        "destination": export.destination,
        "auto_export": export.auto_export,
        "created_at": export.created_at.isoformat(),
        "updated_at": export.updated_at.isoformat(),
    }


@scraper_v2_router.delete(
    "/exports/{export_id}",
    auth=require_permission("write:jobs"),
)
def delete_export(request, export_id: str):
    from .models import ScrapeExport

    tenant_id = require_tenant_id(request)
    export = get_object_or_404(ScrapeExport, id=export_id, tenant_id=tenant_id)
    export.delete()
    return {"deleted": True, "id": export_id}
