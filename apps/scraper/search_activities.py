import logging
import urllib.parse
from typing import Any

import httpx
from temporalio import activity

logger = logging.getLogger(__name__)


class SearchActivities:
    """
    Search activity that queries the internal SearXNG instance.
    Communicates strictly with the internal, sovereign SearXNG Docker container
    to execute bulk generic queries without API costs or tracking.
    """

    def __init__(self, base_url: str = ""):
        from apps.core.config import get_settings

        self.base_url = base_url or get_settings().searxng_url

    @activity.defn(name="execute_searxng_query")
    async def execute_searxng_query(self, params: dict[str, Any]) -> list[dict[str, str]]:
        """
        Executes a query against the sovereign internal engine.
        Returns a structured mathematical list of dictionaries [URL, Title, Snippet].
        """
        query = params.get("query", "")
        max_results = params.get("max_results", 10)
        # VOY-ARCH-LAW-00 §7 (no fallbacks): a tenant is never invented — the
        # search runs FOR a stated tenant and its egress log attributes it. A
        # blank tenant cannot attribute egress and is REFUSED with a named
        # reason (mirrors the deep-research search clients).
        tenant_id = str(params.get("tenant_id") or "")
        if not tenant_id.strip():
            raise ValueError(
                "execute_searxng_query: tenant identity required — state the "
                "caller's tenant claim; a tenant is never invented and a "
                "search is never run for an unclaimed tenant"
            )

        logger.info(f"[SEARCH_NODE] Executing Deep Research query for {tenant_id}: '{query}'")

        # Format the URL securely
        encoded_query = urllib.parse.quote(query)
        # We request JSON specifically
        search_url = f"{self.base_url}/search?q={encoded_query}&format=json"

        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                # Force specific headers to respect open-source engines
                response = await client.get(
                    search_url, headers={"User-Agent": "Voyant Search Node / 1.0"}
                )

                if response.status_code != 200:
                    logger.warning(
                        f"SearXNG failed {response.status_code}. Fallback to exact URL parsing if applicable."
                    )
                    return []

                data = response.json()
                results = data.get("results", [])

                extracted = []
                # Map structured data specifically ignoring tracking schemas
                for item in results[:max_results]:
                    extracted.append(
                        {
                            "url": item.get("url"),
                            "title": item.get("title"),
                            "snippet": item.get("content", item.get("snippet", "")),
                        }
                    )

                logger.info(f"[SEARCH_NODE] Yielded {len(extracted)} valid URLs for extraction.")
                return extracted

        except httpx.RequestError as e:
            # Container might be offline, throw explicit error rather than mocking
            raise RuntimeError(
                f"Sovereign Search Engine (SearXNG) connection failed: {e}. Is the Docker container running?"
            )
