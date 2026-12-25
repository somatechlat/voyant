"""Shared fixtures for the pipelines test package (router freeze hygiene)."""

from __future__ import annotations

import pytest

from apps.pipelines.api import pipelines_router


@pytest.fixture(autouse=True)
def _restore_pipelines_router_binding():
    frozen_before = getattr(pipelines_router, "_frozen", False)
    yield
    pipelines_router._frozen = frozen_before
