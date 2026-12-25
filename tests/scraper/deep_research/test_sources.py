"""Tests for deep research search source clients — SearXNG and Serper.

Contract under test: ``search()`` returns ``[]`` ONLY when the search genuinely
ran and found zero results. Request errors, non-200 statuses, and JSON/response
parse failures must raise SearchSourceError — never mask as "no results".

Failure paths run the real client stack over real sockets: an unreachable port
for connection errors, and a real local HTTP server (conftest.http_server) for
status/JSON/normalization behavior. No mocks of the code under test.
"""

import json

import pytest
from django.conf import settings as django_settings

from apps.scraper.deep_research.schemas import SearchResultItem
from apps.scraper.deep_research.sources import (
    SearchSourceError,
    SearXNGClient,
    SerperSearchClient,
)

UNREACHABLE = "http://127.0.0.1:19999"


# ---------------------------------------------------------------------------
# SearXNGClient
# ---------------------------------------------------------------------------


class TestSearXNGClient:
    def test_init_default_url(self):
        """Client should initialize with settings URL."""
        client = SearXNGClient()
        assert client.base_url  # Should not be empty

    def test_init_custom_url(self):
        client = SearXNGClient(base_url="http://custom:8888")
        assert client.base_url == "http://custom:8888"

    def test_init_strips_trailing_slash(self):
        client = SearXNGClient(base_url="http://host:8888/")
        assert client.base_url == "http://host:8888"

    @pytest.mark.asyncio
    async def test_search_unreachable_raises(self):
        """When SearXNG is unreachable, the search cannot run — it must raise."""
        client = SearXNGClient(base_url=UNREACHABLE)
        with pytest.raises(SearchSourceError, match="SearXNG"):
            await client.search("test query", max_results=5, tenant_id="tenant-dr")

    @pytest.mark.asyncio
    async def test_search_http_error_raises(self, http_server):
        with http_server(503, b"unavailable") as (base_url, _):
            client = SearXNGClient(base_url=base_url)
            with pytest.raises(SearchSourceError, match="HTTP 503"):
                await client.search("test query", max_results=5, tenant_id="tenant-dr")

    @pytest.mark.asyncio
    async def test_search_invalid_json_raises(self, http_server):
        with http_server(200, b"this is not json") as (base_url, _):
            client = SearXNGClient(base_url=base_url)
            with pytest.raises(SearchSourceError, match="JSON"):
                await client.search("test query", max_results=5, tenant_id="tenant-dr")

    @pytest.mark.asyncio
    async def test_search_unexpected_shape_raises(self, http_server):
        with http_server(200, b"[1, 2, 3]") as (base_url, _):
            client = SearXNGClient(base_url=base_url)
            with pytest.raises(SearchSourceError, match="shape"):
                await client.search("test query", max_results=5, tenant_id="tenant-dr")

    @pytest.mark.asyncio
    async def test_search_genuine_zero_results_returns_empty(self, http_server):
        """A successful search with no matches is the ONLY way to get []."""
        with http_server(200, b'{"results": []}') as (base_url, _):
            client = SearXNGClient(base_url=base_url)
            results = await client.search("test query", max_results=5, tenant_id="tenant-dr")
            assert results == []

    @pytest.mark.asyncio
    async def test_search_normalizes_results(self, http_server):
        body = json.dumps(
            {
                "results": [
                    {"url": "https://a.com", "title": "A", "content": "first"},
                    {"url": "https://b.com", "title": "B", "snippet": "second"},
                ]
            }
        ).encode()
        with http_server(200, body) as (base_url, _):
            client = SearXNGClient(base_url=base_url)
            results = await client.search("test query", max_results=5, tenant_id="tenant-dr")
        assert [r.url for r in results] == ["https://a.com", "https://b.com"]
        assert results[0].snippet == "first"
        assert results[1].snippet == "second"
        assert all(r.engine == "searxng" for r in results)
        assert [r.rank for r in results] == [1, 2]

    @pytest.mark.asyncio
    async def test_search_unconfigured_raises(self, monkeypatch):
        """An empty base URL is misconfiguration — it must raise, not return []."""
        from apps.core.config import get_settings

        monkeypatch.setattr(get_settings(), "searxng_url", "")
        client = SearXNGClient()
        with pytest.raises(SearchSourceError, match="not configured"):
            await client.search("test query", tenant_id="tenant-dr")

    @pytest.mark.asyncio
    async def test_healthcheck_unreachable(self):
        client = SearXNGClient(base_url=UNREACHABLE)
        result = await client.healthcheck()
        assert result is False


# ---------------------------------------------------------------------------
# SerperSearchClient
# ---------------------------------------------------------------------------


class TestSerperSearchClient:
    def test_init_defaults_from_settings(self):
        """Without explicit args, credentials come from settings (single point)."""
        client = SerperSearchClient()
        assert client.api_key == django_settings.SERPER_API_KEY
        assert client.base_url == django_settings.SERPER_SEARCH_URL

    def test_init_explicit_credentials(self):
        client = SerperSearchClient(api_key="key123", base_url="http://serper:8080")
        assert client.api_key == "key123"
        assert client.base_url == "http://serper:8080"

    @pytest.mark.asyncio
    async def test_search_no_api_key_raises(self):
        """Missing key is misconfiguration — never silently 'no results'."""
        client = SerperSearchClient(api_key="", base_url="http://serper:8080")
        with pytest.raises(SearchSourceError, match="SERPER_API_KEY"):
            await client.search("test", max_results=5, tenant_id="tenant-dr")

    @pytest.mark.asyncio
    async def test_search_no_base_url_raises(self):
        client = SerperSearchClient(api_key="key", base_url="")
        with pytest.raises(SearchSourceError, match="SERPER_SEARCH_URL"):
            await client.search("test", max_results=5, tenant_id="tenant-dr")

    @pytest.mark.asyncio
    async def test_search_unreachable_raises(self):
        client = SerperSearchClient(api_key="test-key", base_url=UNREACHABLE)
        with pytest.raises(SearchSourceError, match="SerperSearch"):
            await client.search("test", max_results=5, tenant_id="tenant-dr")

    @pytest.mark.asyncio
    async def test_search_http_error_raises(self, http_server):
        with http_server(401, b'{"message": "invalid key"}') as (base_url, _):
            client = SerperSearchClient(api_key="test-key", base_url=base_url)
            with pytest.raises(SearchSourceError, match="HTTP 401"):
                await client.search("test", max_results=5, tenant_id="tenant-dr")

    @pytest.mark.asyncio
    async def test_search_invalid_json_raises(self, http_server):
        with http_server(200, b"<html>gateway error</html>") as (base_url, _):
            client = SerperSearchClient(api_key="test-key", base_url=base_url)
            with pytest.raises(SearchSourceError, match="JSON"):
                await client.search("test", max_results=5, tenant_id="tenant-dr")

    @pytest.mark.asyncio
    async def test_search_unexpected_shape_raises(self, http_server):
        with http_server(200, b"[1, 2, 3]") as (base_url, _):
            client = SerperSearchClient(api_key="test-key", base_url=base_url)
            with pytest.raises(SearchSourceError, match="shape"):
                await client.search("test", max_results=5, tenant_id="tenant-dr")

    @pytest.mark.asyncio
    async def test_search_genuine_zero_results_returns_empty(self, http_server):
        with http_server(200, b'{"organic": []}') as (base_url, _):
            client = SerperSearchClient(api_key="test-key", base_url=base_url)
            results = await client.search("test", max_results=5, tenant_id="tenant-dr")
            assert results == []

    @pytest.mark.asyncio
    async def test_search_missing_organic_returns_empty(self, http_server):
        """A valid Serper response without 'organic' is a real zero-result search."""
        with http_server(200, b'{"searchParameters": {"q": "test"}}') as (base_url, _):
            client = SerperSearchClient(api_key="test-key", base_url=base_url)
            results = await client.search("test", max_results=5, tenant_id="tenant-dr")
            assert results == []

    @pytest.mark.asyncio
    async def test_search_sends_real_serper_request(self, http_server):
        """Regression for the credential mix-up: the client must speak the real
        Serper protocol — POST with the configured key in X-API-KEY."""
        with http_server(200, b'{"organic": []}') as (base_url, captured):
            client = SerperSearchClient(api_key="test-key-123", base_url=base_url)
            await client.search("payments api", max_results=7, tenant_id="tenant-dr")
        assert len(captured) == 1
        req = captured[0]
        assert req["method"] == "POST"
        assert req["headers"].get("X-API-KEY") == "test-key-123"
        payload = json.loads(req["body"])
        assert payload == {"q": "payments api", "num": 7}

    @pytest.mark.asyncio
    async def test_search_normalizes_results(self, http_server):
        body = json.dumps(
            {
                "organic": [
                    {"link": "https://a.com", "title": "A", "snippet": "first"},
                    {"link": "https://b.com", "title": "B", "snippet": "second"},
                ]
            }
        ).encode()
        with http_server(200, body) as (base_url, _):
            client = SerperSearchClient(api_key="test-key", base_url=base_url)
            results = await client.search("test", max_results=5, tenant_id="tenant-dr")
        assert [r.url for r in results] == ["https://a.com", "https://b.com"]
        assert [r.title for r in results] == ["A", "B"]
        assert all(r.engine == "serper" for r in results)
        assert [r.rank for r in results] == [1, 2]


# ---------------------------------------------------------------------------
# SearchResultItem schema
# ---------------------------------------------------------------------------


class TestSearchResultItem:
    def test_basic_creation(self):
        item = SearchResultItem(url="https://example.com", title="Test", snippet="A snippet")
        assert item.url == "https://example.com"
        assert item.title == "Test"
        assert item.snippet == "A snippet"
        assert item.engine == ""
        assert item.rank == 0

    def test_with_engine_and_rank(self):
        item = SearchResultItem(url="https://a.com", engine="searxng", rank=1)
        assert item.engine == "searxng"
        assert item.rank == 1

    def test_model_dump(self):
        item = SearchResultItem(url="https://a.com", title="T")
        d = item.model_dump(mode="json")
        assert isinstance(d, dict)
        assert d["url"] == "https://a.com"
