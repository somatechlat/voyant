"""VOY-ARCH-LAW-00 §7 — no invented realms on notifications (gate class
``[tenant-fallback]``).

``NotificationService.create`` stamps the notification's realm; notification
rows are read under :class:`~apps.core.models.RBACManager` realm scoping. A
blank realm would address a notification invisible to every realm-scoped read
and is REFUSED with a named reason; a stated realm proceeds verbatim.
"""

from __future__ import annotations

import pytest

from apps.notifications.models import Notification
from apps.notifications.services import NotificationService

pytestmark = pytest.mark.django_db


def test_create_refuses_blank_realm_with_a_named_reason():
    with pytest.raises(ValueError, match="realm identity required"):
        NotificationService.create(
            tenant_id="tenant-law",
            user_id="user-law",
            title="law",
            message="law",
        )
    assert Notification.objects.count() == 0


def test_create_stated_realm_proceeds_verbatim():
    notification = NotificationService.create(
        tenant_id="tenant-law",
        user_id="user-law",
        title="law",
        message="law",
        realm="realm-stated",
    )
    assert notification.realm == "realm-stated"
    assert Notification.objects.get(pk=notification.pk).realm == "realm-stated"
