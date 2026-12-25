"""VOY-ARCH-LAW-00 — a sink never invents an actor (the `or "system"` law).

Before the law (honest pre-fix record): three sinks silently replaced a
missing actor with ``"system"`` —
``ActionExecutor._request_approval`` (approval requester),
``action_handlers._side_effect_audit_log`` (AuditLog actor) and
``limits_gate._deny`` (denial-receipt actor) — forging receipts under an
identity the caller never stated. The law: the actor is explicit at the
SOURCE (a genuinely system-initiated call passes ``actor="system"`` itself);
a sink receiving an empty/missing actor RAISES (programming error).

Every removal ships with a test asserting the failure now FAILS — the empty
actor raises and writes nothing; the system label is recorded ONLY because the
caller passed it explicitly.
"""

from __future__ import annotations

import pytest

# ---------------------------------------------------------------------------
# Test-database isolation for this module (module import is collection time —
# before the first django_db fixture creates a connection). Mirrors
# tests/scraper/test_scheduler_read_api.py: the default test database is shared
# with other suites, so this module runs on its OWN test database.
# ---------------------------------------------------------------------------
_TEST_DB_NAME = "test_voyant_action_actor_law"
from django.conf import settings as _django_settings  # noqa: E402
from django.db import connections as _django_connections  # noqa: E402

_default_database = _django_settings.DATABASES.get("default", {})
_default_database.setdefault("TEST", {})["NAME"] = _TEST_DB_NAME
for _conn in _django_connections.all():
    _test_cfg = {**_conn.settings_dict.get("TEST", {}), **_default_database["TEST"]}
    _conn.settings_dict.update({**_default_database, "TEST": _test_cfg})

pytestmark = [
    pytest.mark.integration,
    pytest.mark.django_db,
]

from apps.approvals.models import ApprovalRequest  # noqa: E402
from apps.core.models import AuditLog  # noqa: E402
from apps.ontology.action_executor import (  # noqa: E402
    ActionExecution,
    ActionExecutor,
)
from apps.ontology.action_handlers import (  # noqa: E402
    ActorRequiredError,
    _side_effect_audit_log,
)
from apps.ontology.models import ActionType, Object  # noqa: E402
from apps.ontology.services import ObjectTypeService  # noqa: E402

TENANT = "test-tenant-actor-law"


@pytest.fixture
def executor():
    return ActionExecutor()


@pytest.fixture
def object_type(db):
    return ObjectTypeService.create(
        TENANT,
        name="Ticket",
        description="A support ticket",
        properties=[
            {"name": "title", "property_type": "string", "required": True},
            {
                "name": "status",
                "property_type": "string",
                "required": True,
                "default_value": "open",
            },
        ],
    )


@pytest.fixture
def ticket(object_type):
    return Object.objects.create(
        tenant_id=TENANT,
        object_type=object_type,
        properties={"title": "Fix login", "status": "open"},
        version=1,
    )


@pytest.fixture
def audited_action(object_type):
    """An action whose write path receipts an audit row (the audit sink)."""
    return ActionType.objects.create(
        tenant_id=TENANT,
        name="assign_ticket",
        status=ActionType.STATUS_ACTIVE,
        target_object_type=object_type,
        parameters=[{"name": "title", "type": "string", "required": True}],
        side_effects=[{"type": "audit_log"}],
    )


@pytest.fixture
def approval_action(object_type):
    """An action gated behind a human approval item (the approval sink)."""
    return ActionType.objects.create(
        tenant_id=TENANT,
        name="destroy_ticket",
        status=ActionType.STATUS_ACTIVE,
        target_object_type=object_type,
        parameters=[{"name": "reason", "type": "string", "required": True}],
        requires_approval=True,
    )


# =========================================================================
# (a) Empty actor at the sink / chain entry raises — the failure FAILS
# =========================================================================


def test_execute_with_empty_actor_raises_before_any_write(executor, audited_action, ticket):
    """The chain entry refuses an unnamed actor: no execution record, no
    audit row, no object mutation — the programming error FAILS loudly."""
    with pytest.raises(ActorRequiredError):
        executor.execute(
            TENANT,
            str(audited_action.id),
            str(ticket.id),
            {"title": "anonymous write"},
            actor="",
        )
    assert not ActionExecution.objects.filter(tenant_id=TENANT).exists()
    assert not AuditLog.objects.filter(tenant_id=TENANT).exists()
    ticket.refresh_from_db()
    assert ticket.properties["title"] == "Fix login"


def test_execute_with_whitespace_actor_raises(executor, audited_action, ticket):
    """Whitespace is not a named actor either (no `strip()` illusion)."""
    with pytest.raises(ActorRequiredError):
        executor.execute(
            TENANT, str(audited_action.id), str(ticket.id), {"title": "x"}, actor="   "
        )


def test_request_approval_sink_with_empty_actor_raises(approval_action, ticket):
    """The approval sink never invents a requester: an unattributed approval
    request is a forged receipt — it raises and NO item is created."""
    executor = ActionExecutor()
    with pytest.raises(ActorRequiredError):
        executor._request_approval(
            TENANT, approval_action, str(ticket.id), {"reason": "x"}, actor=""
        )
    assert not ApprovalRequest.objects.filter(tenant_id=TENANT).exists()


def test_audit_log_sink_with_empty_actor_raises_and_writes_nothing(audited_action, ticket):
    """The AuditLog sink never invents `actor="system"`: it raises and the
    forged row is NOT written."""
    with pytest.raises(ActorRequiredError):
        _side_effect_audit_log(
            effect={"type": "audit_log"},
            action_type=audited_action,
            obj=ticket,
            changes={},
            tenant_id=TENANT,
            actor="",
        )
    assert not AuditLog.objects.filter(tenant_id=TENANT).exists()


def test_execute_side_effects_with_empty_actor_raises_not_absorbed(
    executor, audited_action, ticket
):
    """The per-effect error log never absorbs the programming error — it
    propagates (a swallowed raise would hide the forged-actor path)."""
    with pytest.raises(ActorRequiredError):
        executor.execute_side_effects(audited_action, ticket, {}, tenant_id=TENANT, actor="")
    assert not AuditLog.objects.filter(tenant_id=TENANT).exists()


# =========================================================================
# (b) A system-initiated path records "system" as PASSED by its caller
# =========================================================================


def test_system_initiated_execution_records_the_explicit_system_actor(
    executor, audited_action, ticket
):
    """The shape a genuinely system-initiated caller uses: it states
    ``actor="system"`` at the SOURCE. The AuditLog row records exactly that
    label — source-attributed, nothing invented at the sink."""
    result = executor.execute(
        TENANT,
        str(audited_action.id),
        str(ticket.id),
        {"title": "sweep"},
        actor="system",
    )
    assert result.success is True
    (log,) = AuditLog.objects.filter(tenant_id=TENANT, action__startswith="action.")
    assert log.actor == "system"


def test_system_initiated_approval_request_records_the_explicit_system_actor(
    executor, approval_action, ticket
):
    """Same law at the approval sink: a system-initiated request passes
    ``actor="system"`` explicitly and the approval item's requester is that
    exact value — never a sink-side substitution."""
    result = executor.execute(
        TENANT,
        str(approval_action.id),
        str(ticket.id),
        {"reason": "policy-driven"},
        actor="system",
    )
    assert result.success is False  # deferred pending approval
    (request,) = ApprovalRequest.objects.filter(tenant_id=TENANT)
    assert request.requester_id == "system"
