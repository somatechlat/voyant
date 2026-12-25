"""Queue scoping — who sees which pending items (lead ruling 2026-12-16).

Binding rule against ``docs/design/screens/14-approvals-inbox.md`` — **O-11
"this screen is the sole approvals queue of record"** and the mockup
policy-trace row ``queued: write:approvals, 1 approver required``:

    Ruled scope: **admins see all** · **principals holding
    `write:approvals` see pending items they may decide** (the
    queued-for-permission set — permission-gated queue per the mockup
    annotation) · **requesters see their own items** regardless of
    permission (status visibility) · union semantics where roles overlap.
    Cross-tenant scoping unchanged (never leak across tenants — assert
    explicitly).

The endpoint stays the PENDING queue (``list_pending_approvals``; resolved
items remain in ``list_approval_history``). These tests call the real
endpoint body with the tenant/user bindings stubbed at the auth seam
(``get_tenant_id`` / ``get_current_user``) — the queryset rule under test is
the shipped one. Registry-reportable nodes (reported to the lead; this round
does NOT touch ``tests/ac_registry/**`` or ``scripts/verification/**``).
"""

from __future__ import annotations

import pytest

from apps.approvals import api as approvals_api
from apps.approvals.decision_gate import WRITE_APPROVALS
from apps.approvals.models import ApprovalRequest
from apps.approvals.services import ApprovalService
from apps.core.security.auth import User

TENANT = "t-queue"
OTHER_TENANT = "t-queue-other"

pytestmark = pytest.mark.django_db


def _user(
    user_id: str,
    *,
    tenant: str = TENANT,
    permissions: list[str] | None = None,
    roles: list[str] | None = None,
) -> User:
    return User(
        user_id=user_id,
        email=f"{user_id}@example.com",
        username=user_id,
        tenant_id=tenant,
        realm="default",
        roles=roles or [],
        permissions=permissions or [],
        token="",
    )


def _item(requester: str, tenant: str = TENANT) -> ApprovalRequest:
    return ApprovalService.create_request(
        tenant_id=tenant,
        request_type=ApprovalRequest.RequestType.ACTION_EXECUTION,
        resource_type="ActionType",
        resource_id="at-0001",
        requester_id=requester,
        reason="needs approval",
        # Explicit test data (VOY-ARCH-LAW-00: test data may state any realm,
        # including "default"): mirrors the realm claim of this file's principals.
        realm="default",
    )


def _queue_ids(monkeypatch, user: User, tenant: str = TENANT) -> set[str]:
    """Run the real endpoint body for one principal; return visible item ids."""
    monkeypatch.setattr(approvals_api, "get_tenant_id", lambda request=None: tenant)
    monkeypatch.setattr(approvals_api, "get_current_user", lambda request: user)
    items = approvals_api.list_pending_approvals(object())
    return {item["id"] for item in items}


def test_approver_with_permission_sees_foreign_pending_items(monkeypatch):
    """`write:approvals` holders see the queued-for-permission set — pending
    items they may decide (`queued: write:approvals, 1 approver required`)."""
    foreign = _item(requester="requester-1")
    approver = _user("approver-1", permissions=[WRITE_APPROVALS])
    assert str(foreign.id) in _queue_ids(monkeypatch, approver)


def test_requester_sees_own_items_without_permission(monkeypatch):
    """Requesters see their own items regardless of permission (status
    visibility)."""
    own = _item(requester="requester-1")
    requester = _user("requester-1")  # no permissions at all
    assert str(own.id) in _queue_ids(monkeypatch, requester)


def test_permissionless_non_admin_sees_only_own(monkeypatch):
    own = _item(requester="requester-1")
    foreign = _item(requester="requester-2")
    viewer = _user("requester-1")
    visible = _queue_ids(monkeypatch, viewer)
    assert str(own.id) in visible
    assert str(foreign.id) not in visible, (
        "a principal without write:approvals must never see another requester's pending items"
    )


def test_admin_sees_all(monkeypatch):
    first = _item(requester="requester-1")
    second = _item(requester="requester-2")
    admin = _user("root", roles=["voyant-admin"], permissions=["*"])
    visible = _queue_ids(monkeypatch, admin)
    assert {str(first.id), str(second.id)} <= visible


def test_union_semantics_holding_requester_sees_own_and_foreign(monkeypatch):
    """Roles overlap → union: a `write:approvals` holder sees their own items
    (requester branch) AND the items they may decide (permission branch)."""
    own = _item(requester="approver-1")
    foreign = _item(requester="requester-1")
    hybrid = _user("approver-1", permissions=[WRITE_APPROVALS])
    visible = _queue_ids(monkeypatch, hybrid)
    assert {str(own.id), str(foreign.id)} <= visible


def test_cross_tenant_isolation_never_leaks(monkeypatch):
    """Cross-tenant scoping unchanged: for EVERY role, another tenant's items
    never appear."""
    mine = _item(requester="requester-1", tenant=TENANT)
    theirs = _item(requester="requester-1", tenant=OTHER_TENANT)
    roles = {
        "admin": _user("root", roles=["voyant-admin"], permissions=["*"]),
        "approver": _user("approver-1", permissions=[WRITE_APPROVALS]),
        "requester": _user("requester-1"),
    }
    for label, user in roles.items():
        visible = _queue_ids(monkeypatch, user, tenant=TENANT)
        assert str(theirs.id) not in visible, f"{label}: cross-tenant leak"
        if label != "admin":
            assert str(mine.id) in visible, f"{label}: own-tenant item lost"
        # and the other tenant's own queue never shows mine either
        other_visible = _queue_ids(
            monkeypatch,
            _user(
                user.user_id, tenant=OTHER_TENANT, permissions=user.permissions, roles=user.roles
            ),
            tenant=OTHER_TENANT,
        )
        assert str(mine.id) not in other_visible, f"{label}: reverse leak"


def test_every_queue_item_carries_the_server_verdict(monkeypatch):
    """The parallel frontend round consumes `can_decide` + `decide_block_reason`
    on every serialized item — the queue is no exception."""
    foreign = _item(requester="requester-1")
    approver = _user("approver-1", permissions=[WRITE_APPROVALS])
    monkeypatch.setattr(approvals_api, "get_tenant_id", lambda request=None: TENANT)
    monkeypatch.setattr(approvals_api, "get_current_user", lambda request: approver)
    items = approvals_api.list_pending_approvals(object())
    rendered = next(i for i in items if i["id"] == str(foreign.id))
    assert rendered["can_decide"] is True
    assert rendered["decide_block_reason"] is None


def test_resolved_items_stay_out_of_the_pending_queue(monkeypatch):
    """The endpoint remains the pending queue — O-11's queue of record for
    decisions; resolved items live in `list_approval_history`."""
    request = _item(requester="requester-1")
    ApprovalService.approve(
        tenant_id=TENANT,
        request_id=str(request.id),
        approver_id="approver-1",
    )
    approver = _user("approver-1", permissions=[WRITE_APPROVALS])
    assert str(request.id) not in _queue_ids(monkeypatch, approver)
