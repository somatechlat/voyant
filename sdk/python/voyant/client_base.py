"""Shared base for the Voyant SDK client: error type, resource base class, timeout default."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import httpx

if TYPE_CHECKING:
    from .client import VoyantClient


class VoyantAPIError(Exception):
    """Raised when the Voyant API returns an error response."""

    def __init__(
        self,
        message: str,
        status_code: int = 0,
        error_code: str = "",
        detail: Any = None,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.error_code = error_code
        self.detail = detail


class _Resource:
    """Base class for API resource namespaces."""

    def __init__(self, client: VoyantClient) -> None:
        self._client = client

    @property
    def _http(self) -> httpx.Client:
        return self._client._http
