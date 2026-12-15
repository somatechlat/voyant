"""Shared fixtures for the versioning test package.

ninja's ``TestClient(router)`` permanently binds a ``Router`` singleton to a
throwaway bare ``NinjaAPI`` via ``set_api_instance()`` (no unbind, no guard).
That poisons the whole pytest process: the central ``apps/core/api.py`` mounts
the same router object later (on the first ``django.test.Client`` request that
imports the URLconf) and ``Router.build_routers`` refuses an already-attached
router with ``ConfigError`` — killing every subsequent URL-based test.

Snapshot/restore the binding around every test so ``versioning_router`` is
pristine again once the test (or its TestClient) is done.
"""

from __future__ import annotations

import pytest

from apps.versioning.api import versioning_router


@pytest.fixture(autouse=True)
def _restore_versioning_router_binding():
    prior = versioning_router.api
    yield
    versioning_router.api = prior
