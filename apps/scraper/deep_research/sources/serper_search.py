"""
Serper (google.serper.dev) web search client.

This module used to be a Brave Search API client constructed with
SERPER_API_KEY — a credential mix-up: Brave and Serper are different services
with different keys, and Brave would reject a Serper key. The single point of
secrets (voyant_project/settings.py) provisions only Serper credentials
(SERPER_API_KEY / SERPER_SEARCH_URL); no Brave credential exists anywhere in
the secrets store or settings. Per VOYANT-MOD-SCRAPE-V4.0 the commercial search
engine is the one "requiring serper_api_key", so the intended provider is
Serper: this client speaks the real Serper protocol (POST + X-API-KEY) against
SERPER_SEARCH_URL and is named accordingly.
"""

from __future__ import annotations

import logging
from typing import Any

import httpx
from django.conf import settings as django_settings

from apps.scraper.deep_research.schemas import SearchResultItem
from apps.scraper.deep_research.sources.errors import SearchSourceError

logger = logging.getLogger(__name__)


class SerperSearchClient:
    """Client for the Serper web search API (POST, X-API-KEY auth)."""

    def __init__(
        self,
        api_key: str | None = None,
        base_url: str | None = None,
    ) -> None:
        self.api_key = django_settings.SERPER_API_KEY if api_key is None else api_key
        self.base_url = django_settings.SERPER_SEARCH_URL if base_url is None else base_url

    async def search(
        self,
        query: str,
        max_results: int = 10,
        tenant_id: str = "",
    ) -> list[SearchResultItem]:
        """
        Execute a query against Serper and return normalized results.

        Args:
            query: The search query string.
            max_results: Maximum number of results (Serper caps 100 per call).
            tenant_id: Tenant identity for egress attribution (the request log
                is the search-egress receipt). The caller's stated tenant claim
                — never invented; blank is refused.

        Returns:
            List of SearchResultItem objects — ``[]`` only when the search ran
            successfully and Serper reported zero organic results.

        Raises:
            SearchSourceError: If the caller states no tenant identity, Serper
                is not configured (missing SERPER_API_KEY or
                SERPER_SEARCH_URL), the request fails, the response is not
                HTTP 200, or the response body is not the expected JSON. A
                failed search never masquerades as "no results".
        """
        # VOY-ARCH-LAW-00 §7 (no fallbacks): a tenant is never invented — the
        # search runs FOR a stated tenant and its egress is attributable to it.
        if not (tenant_id or "").strip():
            raise SearchSourceError(
                "SerperSearch: tenant identity required — state the caller's "
                "tenant claim; a tenant is never invented and a search is "
                "never run for an unclaimed tenant"
            )
        if not self.api_key:
            raise SearchSourceError(
                f"SERPER_API_KEY is not configured — cannot run Serper search for query: '{query}'"
            )
        if not self.base_url:
            raise SearchSourceError(
                "SERPER_SEARCH_URL is not configured — cannot run Serper "
                f"search for query: '{query}'"
            )

        logger.info(f"[SerperSearch] query='{query}' tenant={tenant_id}")
        payload: dict[str, Any] = {
            "q": query,
            "num": min(max(max_results, 1), 100),
        }
        headers = {"X-API-KEY": self.api_key, "Content-Type": "application/json"}

        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(self.base_url, headers=headers, json=payload)
        except httpx.RequestError as exc:
            raise SearchSourceError(
                f"[SerperSearch] request error for query '{query}': {exc}"
            ) from exc

        if response.status_code != 200:
            raise SearchSourceError(
                f"[SerperSearch] HTTP {response.status_code} for query "
                f"'{query}': {response.text[:200]}"
            )

        try:
            data = response.json()
        except Exception as exc:
            raise SearchSourceError(
                f"[SerperSearch] JSON parse error for query '{query}': {exc}"
            ) from exc

        if not isinstance(data, dict):
            raise SearchSourceError(
                f"[SerperSearch] unexpected response shape for query "
                f"'{query}': {type(data).__name__}"
            )
        organic = data.get("organic", [])
        if not isinstance(organic, list):
            raise SearchSourceError(
                f"[SerperSearch] unexpected 'organic' shape for query "
                f"'{query}': {type(organic).__name__}"
            )

        extracted: list[SearchResultItem] = []
        for rank, item in enumerate(organic[:max_results], start=1):
            extracted.append(
                SearchResultItem(
                    url=item.get("link", ""),
                    title=item.get("title", ""),
                    snippet=item.get("snippet", ""),
                    engine="serper",
                    rank=rank,
                )
            )

        logger.info(f"[SerperSearch] returned {len(extracted)} results")
        return extracted
