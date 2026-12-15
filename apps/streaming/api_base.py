"""
Shared Ninja router wiring for the streaming API modules.
"""

from __future__ import annotations

from ninja import Router

from apps.core.security.auth import require_permission

streaming_router = Router(tags=["streaming"], auth=require_permission("read:*"))
