"""Catalog browser endpoints (GOV-F-008)."""

from __future__ import annotations

import logging

from ninja.errors import HttpError

from admin.common.messages import get_message
from apps.core.api_utils import auth_guard
from apps.governance.api_base import governance_router
from apps.governance.schemas import (
    CatalogColumnItem,
    CatalogDatabaseItem,
    CatalogResponse,
    CatalogTableItem,
)

logger = logging.getLogger("apps.governance.api")

# ---------------------------------------------------------------------------
# Catalog Browser (GOV-F-008)
# ---------------------------------------------------------------------------


@governance_router.get("/catalog", response=CatalogResponse, auth=auth_guard)
def browse_catalog(request, schema: str | None = None, include_columns: bool = False):
    """Browse the data catalog: databases → tables → columns.

    Metadata comes from Trino (the deployed query engine). Failures surface as
    HTTP errors — there is no secondary-engine fallback.
    """
    from apps.core.lib.trino import get_trino_client

    try:
        client = get_trino_client()
        databases: list[CatalogDatabaseItem] = []

        result = client.execute("SHOW SCHEMAS")
        schemas = [row[0] for row in result.rows if row]

        target_schemas = [schema] if schema else schemas
        for sch in target_schemas:
            safe_schema = client._validate_identifier(sch)
            tables_result = client.execute(f"SHOW TABLES FROM {safe_schema}")
            table_items: list[CatalogTableItem] = []
            for row in tables_result.rows:
                tbl_name = row[0] if row else ""
                columns: list[CatalogColumnItem] = []
                if include_columns:
                    cols = client.get_columns(tbl_name, safe_schema)
                    columns = [
                        CatalogColumnItem(name=c["name"], type=c["type"])
                        for c in cols
                    ]
                table_items.append(
                    CatalogTableItem(
                        name=tbl_name,
                        column_count=len(columns),
                        columns=columns,
                    )
                )
            databases.append(
                CatalogDatabaseItem(
                    name=sch,
                    table_count=len(table_items),
                    tables=table_items,
                )
            )

        return CatalogResponse(databases=databases)

    except Exception as exc:
        logger.exception("Catalog browse failed")
        raise HttpError(500, get_message("ERR_SYSTEM", error=str(exc))) from exc
