"""
Search source clients for Deep Research v2.

Supports SearXNG (sovereign) and Serper (commercial). All clients return
normalized SearchResultItem lists and fail closed: ``search()`` returns ``[]``
only when the search genuinely ran and found nothing — every failure raises
SearchSourceError naming the source and the reason.
"""

from apps.scraper.deep_research.sources.errors import SearchSourceError
from apps.scraper.deep_research.sources.searxng_client import SearXNGClient
from apps.scraper.deep_research.sources.serper_search import SerperSearchClient

__all__ = ["SearchSourceError", "SearXNGClient", "SerperSearchClient"]
