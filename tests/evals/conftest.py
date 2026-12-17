"""Shared fixtures for the CRUCIBLE (10) eval engine tests.

Loud, fail-closed setup: if the integrator has not registered the app, every
test errors immediately with the exact instruction instead of an obscure
model-loading traceback.
"""

from __future__ import annotations

import django
import pytest

django.setup()

from django.conf import settings  # noqa: E402

if "apps.evals" not in settings.INSTALLED_APPS:
    raise RuntimeError(
        "apps.evals is not in INSTALLED_APPS. Add 'apps.evals' to "
        "INSTALLED_APPS in voyant_project/settings.py (integrator step) before "
        "running tests/evals; the migration apps/evals/migrations/0001_initial.py "
        "already exists and is consistent."
    )

from tests.evals.support import ScriptedJudgeClient, verdict  # noqa: E402


@pytest.fixture
def judge_client() -> ScriptedJudgeClient:
    return ScriptedJudgeClient(verdict(0.9, True))
