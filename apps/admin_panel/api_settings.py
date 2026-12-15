"""
Admin panel endpoints — system settings & SQL console.

Extracted from api.py (650-line structural split — definitions moved
byte-verbatim; only module-level glue differs).
"""

from __future__ import annotations

import logging

from ninja.errors import HttpError

from apps.admin_panel.api_base import admin_router
from apps.admin_panel.schemas import (
    SqlExecuteRequest,
    SqlResult,
    SystemSettingItem,
    SystemSettingUpdate,
    TableInfo,
)
from apps.core.lib.trino import get_trino_client

logger = logging.getLogger("apps.admin_panel.api")


# ── System Settings ──────────────────────────────────────────────────────────


@admin_router.get("/settings", response=list[SystemSettingItem])
def list_settings(request):
    """List all system settings."""
    from apps.core.models import SystemSetting

    return [
        SystemSettingItem(
            key=s.key,
            value="***" if s.is_secret else s.value,
            value_type=s.value_type,
            description=s.description,
            is_secret=s.is_secret,
        )
        for s in SystemSetting.objects.order_by("key")
    ]


@admin_router.put("/settings/{key}")
def update_setting(request, key: str, payload: SystemSettingUpdate):
    """Update a system setting."""
    from apps.core.models import SystemSetting

    setting = SystemSetting.objects.filter(key=key).first()
    if not setting:
        raise HttpError(404, f"Setting '{key}' not found")

    setting.value = payload.value
    setting.save(update_fields=["value", "updated_at"])
    return {"key": key, "status": "updated"}


# ── SQL Console ──────────────────────────────────────────────────────────────


@admin_router.post("/sql/execute", response=SqlResult)
def execute_sql(request, payload: SqlExecuteRequest):
    """Execute a read-only SQL query via Trino."""
    try:
        client = get_trino_client()
        result = client.execute(payload.sql, limit=payload.limit)
        return SqlResult(
            columns=result.columns,
            rows=result.rows,
            row_count=result.row_count,
            truncated=result.truncated,
            execution_time_ms=result.execution_time_ms,
            query_id=result.query_id,
        )
    except ValueError as exc:
        raise HttpError(400, str(exc))
    except Exception as exc:
        logger.exception("SQL execution failed")
        raise HttpError(500, str(exc))


@admin_router.get("/sql/tables", response=list[TableInfo])
def list_tables(request, schema: str | None = None):
    """List all available tables."""
    try:
        client = get_trino_client()
        tables = client.get_tables(schema)
        return [
            TableInfo(name=t if isinstance(t, str) else t.get("name", str(t)))  # type: ignore[reportCallIssue]
            for t in tables
        ]
    except Exception as exc:
        logger.exception("Failed to list tables")
        raise HttpError(500, str(exc))
