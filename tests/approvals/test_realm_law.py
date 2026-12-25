"""VOY-ARCH-LAW-00 §7 — no invented realms on approval requests (gate class
``[tenant-fallback]``).

``ApprovalService.create_request`` (and its ``request_action_approval`` /
``request_deployment_approval`` wrappers) stamps the request's realm, and the
approval queue is read under :class:`~apps.core.models.RBACManager` realm
scoping. A blank realm cannot scope the queue and is REFUSED with a named
reason; a stated realm proceeds verbatim.
"""

from __future__ import annotations

import uuid

import pytest

from apps.approvals.models import ApprovalRequest
from apps.approvals.services import ApprovalService

pytestmark = pytest.mark.django_db


def _create(realm: str) -> ApprovalRequest:
    return ApprovalService.create_request(
        tenant_id="tenant-law",
        request_type=ApprovalRequest.RequestType.ACTION_EXECUTION,
        resource_type="ActionType",
        resource_id=str(uuid.uuid4()),
        requester_id="user-law",
        realm=realm,
    )


def test_create_request_refuses_blank_realm_with_a_named_reason():
    with pytest.raises(ValueError, match="realm identity required"):
        _create("")
    assert ApprovalRequest.objects.count() == 0


def test_create_request_stated_realm_proceeds_verbatim():
    request = _create("realm-stated")
    assert request.realm == "realm-stated"
    assert ApprovalRequest.objects.get(pk=request.pk).realm == "realm-stated"


def test_request_action_approval_refuses_blank_realm_with_a_named_reason():
    with pytest.raises(ValueError, match="realm identity required"):
        ApprovalService.request_action_approval(
            tenant_id="tenant-law",
            action_type_id=str(uuid.uuid4()),
            action_type_name="law-action",
            object_id=str(uuid.uuid4()),
            requester_id="user-law",
        )
    assert ApprovalRequest.objects.count() == 0


def test_request_action_approval_stated_realm_proceeds_verbatim():
    request = ApprovalService.request_action_approval(
        tenant_id="tenant-law",
        action_type_id=str(uuid.uuid4()),
        action_type_name="law-action",
        object_id=str(uuid.uuid4()),
        requester_id="user-law",
        realm="realm-stated",
    )
    assert request.realm == "realm-stated"


def test_request_deployment_approval_refuses_blank_realm_with_a_named_reason():
    with pytest.raises(ValueError, match="realm identity required"):
        ApprovalService.request_deployment_approval(
            tenant_id="tenant-law",
            model_version_id=str(uuid.uuid4()),
            model_name="law-model",
            version=1,
            requester_id="user-law",
        )
    assert ApprovalRequest.objects.count() == 0


def test_request_deployment_approval_stated_realm_proceeds_verbatim():
    request = ApprovalService.request_deployment_approval(
        tenant_id="tenant-law",
        model_version_id=str(uuid.uuid4()),
        model_name="law-model",
        version=1,
        requester_id="user-law",
        realm="realm-stated",
    )
    assert request.realm == "realm-stated"
