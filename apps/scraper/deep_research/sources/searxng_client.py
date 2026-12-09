"""
SearXNG sovereign search client.

Wraps the internal SearXNG Docker container with JSON output parsing.
No API keys required — this is the zero-cost, zero-tracking sovereign source.
"""

from __future__ import annotations

import logging
import urllib.parse

import httpx

from apps.scraper.deep_research.schemas import SearchResultItem
from apps.scraper.deep_research.sources.errors import SearchSourceError

logger = logging.getLogger(__name__)


class SearXNGClient:
    """Client for the sovereign SearXNG search engine node."""

    def __init__(self, base_url: str = "") -> None:
        from apps.core.config import get_settings

        self.base_url = (base_url or get_settings().searxng_url).rstrip("/")

    async def search(
        self,
        query: str,
        max_results: int = 10,
        tenant_id: str = "default",
    ) -> list[SearchResultItem]:
        """
        Execute a query against SearXNG and return normalized results.

        Args:
            query: The search query string.
            max_results: Maximum number of results to return.
            tenant_id: Tenant identifier for logging.

        Returns:
            List of SearchResultItem objects — ``[]`` only when the search ran
            successfully and SearXNG returned zero results.

        Raises:
            SearchSourceError: If SearXNG is not configured (empty base URL),
                the request fails, the response is not HTTP 200, or the
                response body is not the expected JSON. A failed search never
                masquerades as "no results".
        """
        if not self.base_url:
            raise SearchSourceError(
                "SearXNG search is not configured (searxng_url is empty) — "
                f"cannot run search for query: '{query}'"
            )

        logger.info(f"[SearXNG] query='{query}' tenant={tenant_id}")
        encoded = urllib.parse.quote(query)
        url = f"{self.base_url}/search?q={encoded}&format=json"

        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.get(
                    url,
                    headers={"User-Agent": "Voyant Search Node / 1.0"},
                )
        except httpx.RequestError as exc:
            raise SearchSourceError(
                f"[SearXNG] request error for query '{query}': {exc}"
            ) from exc

        if response.status_code != 200:
            raise SearchSourceError(
                f"[SearXNG] HTTP {response.status_code} for query "
                f"'{query}': {response.text[:200]}"
            )

        try:
            data = response.json()
        except Exception as exc:
            raise SearchSourceError(
                f"[SearXNG] JSON parse error for query '{query}': {exc}"
            ) from exc

        if not isinstance(data, dict):
            raise SearchSourceError(
                f"[SearXNG] unexpected response shape for query "
                f"'{query}': {type(data).__name__}"
            )

        raw_results = data.get("results", [])
        if not isinstance(raw_results, list):
            raise SearchSourceError(
                f"[SearXNG] unexpected 'results' shape for query "
                f"'{query}': {type(raw_results).__name__}"
            )
        extracted: list[SearchResultItem] = []
        for rank, item in enumerate(raw_results[:max_results], start=1):
            extracted.append(
                SearchResultItem(
                    url=item.get("url", ""),
                    title=item.get("title", ""),
                    snippet=item.get("content", item.get("snippet", "")),
                    engine="searxng",
                    rank=rank,
                )
            )

        logger.info(f"[SearXNG] returned {len(extracted)} results")
        return extracted

    async def healthcheck(self) -> bool:
        """Return True if the SearXNG node responds to a ping."""
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                resp = await client.get(f"{self.base_url}/healthz")
                return resp.status_code == 200
        except Exception:
            return False
