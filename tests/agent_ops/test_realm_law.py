"""VOY-ARCH-LAW-00 §7 — no invented realms on the spend ledger (gate class
``[tenant-fallback]``).

``record_spend`` stamps the metered fact's realm, and the limits gate reads the
ledger under :class:`~apps.core.models.RBACManager` realm scoping — a stamped
realm drives limit decisions. A blank realm cannot attribute a metered fact and
is REFUSED with a named reason; a stated realm proceeds verbatim.
"""

from __future__ import annotations

import pytest

from apps.agent_ops.limits_gate import record_spend
from apps.agent_ops.models import SpendEntry

pytestmark = pytest.mark.django_db


def test_record_spend_refuses_blank_realm_with_a_named_reason():
    with pytest.raises(ValueError, match="realm identity required"):
        record_spend("tenant-law", source="tests.realm_law")
    assert SpendEntry.objects.count() == 0


def test_record_spend_refuses_whitespace_realm():
    with pytest.raises(ValueError, match="realm identity required"):
        record_spend("tenant-law", source="tests.realm_law", realm="   ")
    assert SpendEntry.objects.count() == 0


def test_record_spend_stated_realm_proceeds_verbatim():
    entry = record_spend(
        "tenant-law",
        source="tests.realm_law",
        tokens=5,
        cost_usd="1.23",
        realm="realm-stated",
    )
    assert entry.realm == "realm-stated"
    assert SpendEntry.objects.get(pk=entry.pk).realm == "realm-stated"
