"""Shared setup for the Agent Ops (24) limits-enforcement tests.

Loud, fail-closed setup: if the integrator has not registered the app, every
test errors immediately with the exact instruction instead of an obscure
model-loading traceback (the tests/evals convention).
"""

from __future__ import annotations

import django
import pytest

django.setup()

from django.conf import settings  # noqa: E402

if "apps.agent_ops" not in settings.INSTALLED_APPS:
    raise RuntimeError(
        "apps.agent_ops is not in INSTALLED_APPS. Add 'apps.agent_ops' to "
        "INSTALLED_APPS in voyant_project/settings.py (integrator step) before "
        "running tests/agent_ops; the migration apps/agent_ops/migrations/"
        "0001_initial.py already exists and is consistent."
    )


@pytest.fixture
def tenant() -> str:
    return "tenant-agent-ops"
