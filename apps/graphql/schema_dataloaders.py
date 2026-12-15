"""GraphQL DataLoaders — per-request batching (N+1 prevention).

Module split from apps/graphql/schema.py; every name is re-exported
unchanged from ``apps.graphql.schema``.
"""

from __future__ import annotations

from typing import Any

# ---------------------------------------------------------------------------
# DataLoaders (N+1 prevention)
# ---------------------------------------------------------------------------


class DataLoaders:
    """Container for per-request DataLoaders to batch DB queries."""

    def __init__(self, tenant_id: str | None = None) -> None:
        self._tenant_id = tenant_id
        self._cache: dict[str, Any] = {}

    def _get_queryset(self, model: Any) -> Any:
        qs = model.objects.all()
        if self._tenant_id and hasattr(model, "tenant_id"):
            qs = qs.filter(tenant_id=self._tenant_id)
        return qs


def get_dataloaders(info: Any) -> DataLoaders:
    """Get or create DataLoaders for the current request."""
    if not hasattr(info.context, "_dataloaders"):
        tenant_id = getattr(info.context, "tenant_id", None)
        info.context._dataloaders = DataLoaders(tenant_id=tenant_id)
    return info.context._dataloaders


