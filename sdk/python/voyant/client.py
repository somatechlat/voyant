"""
Voyant Python SDK Client — Full API client wrapping httpx.

Auto-generated pattern from OpenAPI spec. Covers all major API areas:
sources, jobs, sql, governance, scraper, ontology, ml, auth, capsules,
search, intent, llm, admin, ingestion, discovery.
"""

from __future__ import annotations

import logging
from typing import Any

import httpx

from .client_base import VoyantAPIError
from .client_base import _Resource as _Resource
from .client_resources_data import (
    ArtifactsResource,
    JobsResource,
    SourcesResource,
    SQLResource,
)
from .client_resources_knowledge import OntologyResource, ScraperResource
from .client_resources_platform import (
    AdminResource,
    AuthResource,
    CapsulesResource,
    DiscoveryResource,
    GovernanceResource,
    IntentResource,
    MLResource,
    SearchResource,
)

logger = logging.getLogger(__name__)

__all__ = ["VoyantClient"]

# Default timeout for API calls (seconds).
_DEFAULT_TIMEOUT = 60.0


# ===================================================================
# Main Client
# ===================================================================


class VoyantClient:
    """
    Voyant API client.

    Args:
        base_url: Base URL of the Voyant API (e.g. ``http://localhost:8000``).
        token: Bearer token for authentication.
        timeout: Default HTTP timeout in seconds.
        tenant_id: Optional tenant ID (sent as ``X-Tenant-ID`` header).

    Example::

        client = VoyantClient(
            base_url="http://localhost:8000",
            token="your-bearer-token",
        )
        sources = client.sources.list()
    """

    def __init__(
        self,
        base_url: str = "http://localhost:8000",
        token: str = "",
        timeout: float = _DEFAULT_TIMEOUT,
        tenant_id: str = "",
    ) -> None:
        self._base_url = base_url.rstrip("/")
        self._token = token
        self._tenant_id = tenant_id
        self._http = httpx.Client(
            base_url=self._base_url,
            timeout=timeout,
        )

        # Resource namespaces
        self.sources = SourcesResource(self)
        self.jobs = JobsResource(self)
        self.artifacts = ArtifactsResource(self)
        self.sql = SQLResource(self)
        self.ontology = OntologyResource(self)
        self.scraper = ScraperResource(self)
        self.ml = MLResource(self)
        self.governance = GovernanceResource(self)
        self.auth = AuthResource(self)
        self.search = SearchResource(self)
        self.intent = IntentResource(self)
        self.capsules = CapsulesResource(self)
        self.discovery = DiscoveryResource(self)
        self.admin = AdminResource(self)

    def _headers(self) -> dict[str, str]:
        """Build request headers."""
        headers: dict[str, str] = {"Content-Type": "application/json"}
        if self._token:
            headers["Authorization"] = f"Bearer {self._token}"
        if self._tenant_id:
            headers["X-Tenant-ID"] = self._tenant_id
        return headers

    def _handle_response(self, resp: httpx.Response) -> Any:
        """Handle API response, raising errors for non-2xx status codes."""
        if resp.status_code >= 400:
            try:
                detail = resp.json()
            except Exception:
                detail = resp.text
            raise VoyantAPIError(
                message=f"API error {resp.status_code}: {detail}",
                status_code=resp.status_code,
                detail=detail,
            )
        if resp.status_code == 204:
            return None
        return resp.json()

    def _get(self, path: str, *, params: dict | None = None) -> Any:
        resp = self._http.get(path, headers=self._headers(), params=params)
        return self._handle_response(resp)

    def _post(self, path: str, *, json: dict | None = None) -> Any:
        resp = self._http.post(path, headers=self._headers(), json=json)
        return self._handle_response(resp)

    def _put(self, path: str, *, json: dict | None = None) -> Any:
        resp = self._http.put(path, headers=self._headers(), json=json)
        return self._handle_response(resp)

    def _patch(self, path: str, *, json: dict | None = None) -> Any:
        resp = self._http.patch(path, headers=self._headers(), json=json)
        return self._handle_response(resp)

    def _delete(self, path: str) -> Any:
        resp = self._http.delete(path, headers=self._headers())
        return self._handle_response(resp)

    def close(self) -> None:
        """Close the underlying HTTP client."""
        self._http.close()

    def __enter__(self) -> VoyantClient:
        return self

    def __exit__(self, *args: Any) -> None:
        self.close()

    def health(self) -> dict:
        """Check API health."""
        resp = self._http.get("/health")
        resp.raise_for_status()
        return resp.json()
