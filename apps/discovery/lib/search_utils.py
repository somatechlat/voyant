"""Serper-based web search for API documentation discovery."""

import logging
from typing import Any

import requests
from django.conf import settings as django_settings

from apps.core.lib.circuit_breaker import (
    CircuitBreakerConfig,
    CircuitBreakerOpenError,
    get_circuit_breaker,
)

logger = logging.getLogger(__name__)


class SearchClient:
    """
    A client for searching the web for API documentation and specifications using the Serper API.

    This client is designed to discover new services by querying public search engines
    for relevant API definitions (e.g., OpenAPI, Swagger). It incorporates a circuit
    breaker pattern for resilience against external API failures.
    """

    def __init__(self, api_key: str | None = None):
        """
        Initializes the SearchClient.

        Args:
            api_key (Optional[str]): The API key for the Serper search engine. If None,
                                     it defaults to the SERPER_API_KEY setting
                                     (loaded from the gitignored secrets store).
        """
        self.api_key = api_key or django_settings.SERPER_API_KEY
        self.base_url = django_settings.SERPER_SEARCH_URL

    def search_apis(self, query: str, limit: int = 10) -> list[dict[str, str]]:
        """
        Searches for external API documentation matching a given query.

        This method leverages the Serper API to perform web searches and parses
        the results to identify potential API documentation links.

        Args:
            query (str): The search query string (e.g., "payments api documentation").
            limit (int, optional): The maximum number of search results to return. Defaults to 10.

        Returns:
            List[Dict[str, str]]: A list of dictionaries, where each dictionary
                                  contains "title", "link", and "snippet" of a search result.

        Raises:
            RuntimeError: If Serper is not configured (missing base URL or API key)
                or the search cannot be executed. Fail-closed: a search that cannot
                run reports failure instead of pretending "no results".
        """
        if not self.base_url:
            raise RuntimeError(
                "SERPER_SEARCH_URL is not configured — cannot run external API "
                f"search for query: '{query}'"
            )

        # Ensure that the Serper API key is available.
        if not self.api_key:
            raise RuntimeError(
                "SERPER_API_KEY is not configured — cannot run external API "
                f"search for query: '{query}'"
            )

        # Configure a circuit breaker for the external Serper API to enhance resilience.
        # This prevents repeated calls to a failing external service.
        cb = get_circuit_breaker(
            "serper_api", CircuitBreakerConfig(failure_threshold=5, recovery_timeout=30)
        )

        def _perform_search_request():
            """Internal function to perform the actual HTTP request to the Serper API."""
            params = f"API documentation {query} OpenAPI Swagger"
            payload = {"q": params, "num": limit}
            headers = {"X-API-KEY": self.api_key, "Content-Type": "application/json"}

            response = requests.post(
                self.base_url, headers=headers, json=payload, timeout=10
            )
            response.raise_for_status()  # Raise an exception for HTTP errors (4xx or 5xx).

            data = response.json()
            return self._parse_serper_results(data)

        try:
            # Execute the search request through the circuit breaker.
            return cb.call(_perform_search_request)
        except CircuitBreakerOpenError:
            logger.error(
                "Serper API circuit breaker is open for query '%s' — search unavailable.",
                query,
            )
            # Fail-closed: the circuit is open because Serper kept failing. Do not
            # pretend "no results" — surface that the search is unavailable.
            raise
        except Exception as e:
            logger.error(
                f"External API search (Serper) failed for query '{query}': {e}"
            )
            raise

    def _parse_serper_results(self, data: dict[str, Any]) -> list[dict[str, str]]:
        """
        Internal method: Parses the raw JSON response from the Serper API.

        Args:
            data (Dict[str, Any]): The raw JSON response received from the Serper API.

        Returns:
            List[Dict[str, str]]: A list of dictionaries, each containing "title", "link", and "snippet"
                                  extracted from the organic search results.
        """
        results = []
        if "organic" in data:
            for item in data["organic"]:
                results.append(
                    {
                        "title": item.get("title", ""),
                        "link": item.get("link", ""),
                        "snippet": item.get("snippet", ""),
                    }
                )
        return results
