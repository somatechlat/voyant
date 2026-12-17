"""Regression lock: ``GET /v1/openapi.json`` must build and serialize.

A live-API audit (2026-12-16) found the OpenAPI contract endpoint returning
HTTP 500 — the API's machine-readable contract was broken at 4 operations
while the endpoints themselves answered. Two defect classes, both locked
here:

1. Ninja schema classes defined *inside* ``get_alerting_router()`` while the
   module carries ``from __future__ import annotations``: every annotation is
   a string, and Ninja/Pydantic resolve schema references against module
   globals, so the forward references stayed unresolvable
   (``QueryParams / NinjaResponseSchema is not fully defined``). Law: Ninja
   schemas live at module scope.

2. ``Field(default=dict)`` in ``SavedQueryIn`` (``apps/sql/api.py``): the
   ``dict`` *class* became a field default and Ninja's ``default_schema``
   crashed serializing it (``Unable to serialize unknown type: <class 'type'>``).
   Law: class callables go in ``default_factory``, never ``default``.

Neither defect needs a server: ``api.get_openapi_schema()`` is the exact code
path behind the endpoint.
"""

import json

from apps.core.api import api


def test_openapi_schema_builds_and_serializes():
    """The full contract must generate and be JSON-serializable end to end."""
    schema = api.get_openapi_schema()
    # Serializing the whole document is the real proof: a non-serializable
    # default anywhere in any operation's schema raises here.
    json.dumps(schema)
    paths = schema.get("paths", {})
    assert paths, "contract must declare paths"


def test_openapi_covers_the_regression_surfaces():
    """The four operations that 500'd must be present with their methods."""
    paths = api.get_openapi_schema().get("paths", {})
    assert sorted(paths["/v1/alerting/rules"].keys()) == ["get", "post"]
    assert "put" in paths["/v1/alerting/rules/{rule_id}"]
    assert "post" in paths["/v1/alerting/notifications/{notification_id}/acknowledge"]
    assert sorted(paths["/v1/sql/saved"].keys()) == ["get", "post"]
