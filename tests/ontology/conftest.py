# Ontology tests conftest
"""Shared fixtures for the ontology test package.

Binding model of the installed django-ninja (1.6.x): every ``api.add_router``
mount builds a ``BoundRouter`` that **clones** the template's operations and
binds the clones to that API ("complete isolation between mounts"). A
``ninja.testing.TestClient`` mount therefore cannot leak its throwaway API
back-reference into the central ``apps/core/api.py`` mount.

The one piece of shared mutable state on the template router is its
``_frozen`` flag: generating ``api.urls`` freezes the template
(``mount.template._freeze()``) and a frozen router refuses later
modifications. This fixture snapshots and restores that flag around every
test so test order cannot leak freezes between tests.

(An earlier revision snapshotted ``portable_export_router.api`` — an attribute
of pre-1.6 django-ninja's ``set_api_instance()`` binding. That attribute no
longer exists and the fixture itself errored every test in this package.)
"""

from __future__ import annotations

import pytest

from apps.ontology.odl.api_portable import portable_export_router


@pytest.fixture(autouse=True)
def _restore_portable_export_router_binding():
    frozen_before = getattr(portable_export_router, "_frozen", False)
    yield
    portable_export_router._frozen = frozen_before
