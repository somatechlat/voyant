"""Shared Django Ninja router for the ML Platform API.

``ml_router`` lives here so the ``api_*`` endpoint modules can register
routes without a circular import of :mod:`apps.ml_platform.api`. The router
is re-exported unchanged from ``apps.ml_platform.api`` under its original
name.
"""

from ninja import Router

from apps.core.security.auth import require_permission

ml_router = Router(tags=["ml"], auth=require_permission("read:*"))
