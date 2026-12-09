"""Shared Django Ninja router for the ontology API.

``ontology_router`` lives here so the ``api_*`` endpoint modules can register
routes without a circular import of :mod:`apps.ontology.api`. The router is
re-exported unchanged from ``apps.ontology.api`` under its original name.
"""

from ninja import Router

from apps.core.security.auth import require_permission

ontology_router = Router(tags=["ontology"], auth=require_permission("read:*"))
