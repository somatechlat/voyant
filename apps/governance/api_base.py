"""Shared Ninja router wiring for the governance API modules."""

from __future__ import annotations

from ninja import Router

from apps.core.security.auth import require_permission

governance_router = Router(tags=["governance"], auth=require_permission("read:*"))
