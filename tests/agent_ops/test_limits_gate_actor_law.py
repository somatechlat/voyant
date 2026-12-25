"""VOY-ARCH-LAW-00 — the limits-gate denial sink never invents an actor.

Before the law (honest pre-fix record): ``_deny`` wrote its DENIAL receipt as
``actor=agent_id or "system"`` — a missing dispatch subject was silently
receipted under an identity the caller never stated. The law: the receipt's
actor is what the CALLER passed at the source (a genuinely system-initiated
dispatch passes its system label explicitly — the gateway's ``Caller`` even
rejects empty subjects); an empty/missing actor RAISES (programming error) and
is never disguised as a limits denial.

Every removal ships with a test asserting the failure now FAILS.
"""

from __future__ import annotations

import pytest
from django.utils import timezone as tz  # noqa: F401

# ---------------------------------------------------------------------------
# Test-database isolation for this module (module import is collection time —
# before the first django_db fixture creates a connection). Mirrors
# tests/scraper/test_scheduler_read_api.py: the default test database is shared
# with other suites, so this module runs on its OWN test database.
# ---------------------------------------------------------------------------
_TEST_DB_NAME = "test_voyant_limits_actor_law"
from django.conf import settings as _django_settings  # noqa: E402
from django.db import connections as _django_connections  # noqa: E402

_default_database = _django_settings.DATABASES.get("default", {})
_default_database.setdefault("TEST", {})["NAME"] = _TEST_DB_NAME
for _conn in _django_connections.all():
    _test_cfg = {**_conn.settings_dict.get("TEST", {}), **_default_database["TEST"]}
    _conn.settings_dict.update({**_default_database, "TEST": _test_cfg})

from apps.agent_ops.limits_gate import (  # noqa: E402
    CODE_RATE_EXCEEDED,
    LIMITS_DENY_ACTION,
    ActorRequiredError,
    evaluate_limits,
    require_actor,
)
from apps.agent_ops.models import LimitPolicy  # noqa: E402
from apps.governance.models_receipts import Receipt  # noqa: E402

pytestmark = pytest.mark.django_db

TENANT = "tenant-actor-law-limits"


def deny_receipts():
    return Receipt.objects.filter(
        tenant_id=TENANT, kind=Receipt.Kind.DENIAL, action=LIMITS_DENY_ACTION
    )


# =========================================================================
# (a) Empty actor raises — the failure FAILS (and writes nothing)
# =========================================================================


def test_evaluate_limits_with_empty_agent_raises_and_writes_no_receipt():
    """The programming error is raised BEFORE any policy state is read — it is
    never converted into a state-unresolvable denial receipt under an invented
    ``"system"`` identity."""
    LimitPolicy.objects.create(tenant_id=TENANT, agent_id="agent-42", calls_per_minute=0)

    with pytest.raises(ActorRequiredError):
        evaluate_limits(TENANT, agent_id="", tool_name="voyant.sources.list", arguments={})
    assert not deny_receipts().exists()


def test_evaluate_limits_with_whitespace_agent_raises():
    """Whitespace is not a named actor either."""
    with pytest.raises(ActorRequiredError):
        evaluate_limits(TENANT, agent_id="   ", tool_name="voyant.sources.list", arguments={})


def test_deny_sink_with_empty_agent_raises_and_writes_no_forged_receipt():
    """The sink law stands on its own: `_deny` with an unnamed actor raises and
    the forged receipt row is NOT written."""
    from apps.agent_ops.limits_gate import KIND_RATE, _deny

    with pytest.raises(ActorRequiredError):
        _deny(
            tenant_id=TENANT,
            agent_id="",
            tool_name="voyant.sources.list",
            code=CODE_RATE_EXCEEDED,
            limit_kind=KIND_RATE,
            message="denied",
            observed=1,
            limit=0,
            actor_lane=Receipt.Lane.AGENT,
            request_id="",
        )
    assert not deny_receipts().exists()


def test_require_actor_returns_the_named_actor_unchanged():
    """The source's own label travels verbatim — the helper validates, it
    never rewrites the identity."""
    assert require_actor("agent:bot") == "agent:bot"
    assert require_actor("system") == "system"


# =========================================================================
# (b) A system-initiated dispatch records "system" as PASSED by its caller
# =========================================================================


def test_system_principal_dispatch_records_the_explicit_system_actor():
    """A genuinely system-initiated dispatch carries its system subject —
    passed explicitly at the source (``Caller(subject=...)`` / ``evaluate_limits
    (agent_id=...)``; the gateway rejects empty subjects). The DENIAL receipt
    records exactly that label: source-attributed, never sink-invented."""
    LimitPolicy.objects.create(tenant_id=TENANT, agent_id="system", calls_per_minute=0)

    decision = evaluate_limits(
        TENANT, agent_id="system", tool_name="voyant.sources.list", arguments={}
    )

    assert decision.allowed is False
    assert decision.code == CODE_RATE_EXCEEDED
    (denial,) = deny_receipts()
    assert denial.actor == "system"
    assert decision.receipt_id == str(denial.id)
