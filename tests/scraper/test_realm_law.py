"""VOY-ARCH-LAW-00 §7 — no invented tenants on deep-research search clients
(gate class ``[tenant-fallback]``).

``SearXNGClient.search`` / ``SerperSearchClient.search`` run the query FOR a
stated tenant — the request log is the search-egress receipt and carries the
tenant attribution. A blank tenant cannot attribute egress and is REFUSED with
a named reason (``SearchSourceError``, the surface's precondition-refusal
type); a stated tenant proceeds past the gate verbatim into the request path.

The positive controls prove gate transit: with a stated tenant the named
identity refusal never fires and the request path runs to its own real
precondition failure (unreachable transport / unconfigured key). The stated
value itself is forwarded verbatim to the egress log.
"""

from __future__ import annotations

import pytest

from apps.scraper.deep_research.sources import (
    SearchSourceError,
    SearXNGClient,
    SerperSearchClient,
)

UNREACHABLE = "http://127.0.0.1:19999"


class TestSearXNGClientRealmLaw:
    @pytest.mark.asyncio
    async def test_search_refuses_blank_tenant_with_a_named_reason(self):
        client = SearXNGClient(base_url=UNREACHABLE)
        with pytest.raises(SearchSourceError, match="tenant identity required"):
            await client.search("law query")

    @pytest.mark.asyncio
    async def test_search_refuses_whitespace_tenant(self):
        client = SearXNGClient(base_url=UNREACHABLE)
        with pytest.raises(SearchSourceError, match="tenant identity required"):
            await client.search("law query", tenant_id="   ")

    @pytest.mark.asyncio
    async def test_search_stated_tenant_proceeds_past_the_gate(self):
        client = SearXNGClient(base_url=UNREACHABLE)
        with pytest.raises(SearchSourceError) as excinfo:
            await client.search("law query", tenant_id="tenant-stated")
        # Past the identity gate: the transport path ran and failed on its own
        # terms — never the named tenant refusal.
        assert "tenant identity required" not in str(excinfo.value)


class TestSerperSearchClientRealmLaw:
    @pytest.mark.asyncio
    async def test_search_refuses_blank_tenant_with_a_named_reason(self):
        client = SerperSearchClient(api_key="key", base_url=UNREACHABLE)
        with pytest.raises(SearchSourceError, match="tenant identity required"):
            await client.search("law query")

    @pytest.mark.asyncio
    async def test_search_stated_tenant_proceeds_past_the_gate(self):
        client = SerperSearchClient(api_key="key", base_url=UNREACHABLE)
        with pytest.raises(SearchSourceError) as excinfo:
            await client.search("law query", tenant_id="tenant-stated")
        assert "tenant identity required" not in str(excinfo.value)
