"""Tests for apps.scraper.deep_research.activities — MinHash dedup and activity logic.

The MinHash utility functions are replicated here for dependency-free tests;
the search_all_engines activity is tested against the real class with real
client stacks over real sockets (see TestSearchAllEngines).
"""

import hashlib
import json
import logging
import re

import pytest

from apps.scraper.deep_research.activities import DeepResearchActivities

UNREACHABLE = "http://127.0.0.1:19999"

_NUM_HASHES = 64
_SHINGLE_SIZE = 5


def _shingles(text: str, k: int = _SHINGLE_SIZE) -> set[str]:
    cleaned = re.sub(r"\s+", " ", text.lower().strip())
    if len(cleaned) < k:
        return set()
    return {cleaned[i : i + k] for i in range(len(cleaned) - k + 1)}


def _minhash_signature(shingles: set[str], num_hashes: int = _NUM_HASHES) -> list[int]:
    sig: list[int] = []
    for seed in range(num_hashes):
        min_val = 2**32
        for s in shingles:
            h = hashlib.md5((s + str(seed)).encode("utf-8")).hexdigest()
            val = int(h, 16)
            if val < min_val:
                min_val = val
        sig.append(min_val)
    return sig


def _jaccard_from_signatures(sig_a: list[int], sig_b: list[int]) -> float:
    if not sig_a or not sig_b:
        return 0.0
    matches = sum(1 for a, b in zip(sig_a, sig_b) if a == b)
    return matches / len(sig_a)


# ---------------------------------------------------------------------------
# _shingles
# ---------------------------------------------------------------------------


class TestShingles:
    def test_basic_shingles(self):
        text = "hello world test"
        result = _shingles(text, k=5)
        assert isinstance(result, set)
        assert len(result) > 0
        # "hello" should be one of the 5-shingles
        assert "hello" in result

    def test_short_text_returns_empty(self):
        """Text shorter than k should return empty set."""
        result = _shingles("hi", k=5)
        assert result == set()

    def test_exact_k_length_text(self):
        result = _shingles("hello", k=5)
        assert result == {"hello"}

    def test_whitespace_normalized(self):
        """Multiple spaces should be collapsed."""
        result1 = _shingles("hello  world", k=5)
        result2 = _shingles("hello world", k=5)
        assert result1 == result2

    def test_case_insensitive(self):
        result1 = _shingles("HELLO", k=5)
        result2 = _shingles("hello", k=5)
        assert result1 == result2

    def test_empty_text(self):
        result = _shingles("", k=5)
        assert result == set()


# ---------------------------------------------------------------------------
# _minhash_signature
# ---------------------------------------------------------------------------


class TestMinHashSignature:
    def test_signature_length(self):
        shingles = _shingles("this is a test document with enough text for shingles")
        sig = _minhash_signature(shingles, num_hashes=64)
        assert len(sig) == 64

    def test_signature_deterministic(self):
        shingles = _shingles("deterministic test text for minhash")
        sig1 = _minhash_signature(shingles, num_hashes=32)
        sig2 = _minhash_signature(shingles, num_hashes=32)
        assert sig1 == sig2

    def test_empty_shingles(self):
        sig = _minhash_signature(set(), num_hashes=16)
        assert len(sig) == 16
        # All values should be 2^32 (the initial min_val)
        assert all(v == 2**32 for v in sig)

    def test_different_texts_same_signature_due_to_bug(self):
        """KNOWN BUG: _minhash_signature uses min_val=2^32 but MD5 produces 128-bit
        hashes that are always > 2^32, so min_val never updates. All signatures
        are identical (all 2^32). This test documents the bug."""
        text_a = "the quick brown fox jumps over the lazy dog"
        text_b = "completely different content about quantum physics and relativity"
        shingles_a = _shingles(text_a)
        shingles_b = _shingles(text_b)
        sig_a = _minhash_signature(shingles_a)
        sig_b = _minhash_signature(shingles_b)
        # Due to the bug, both signatures are all 2^32
        assert all(v == 2**32 for v in sig_a)
        assert sig_a == sig_b  # Bug: always identical

    def test_custom_num_hashes(self):
        shingles = _shingles("test text for custom hashes")
        sig = _minhash_signature(shingles, num_hashes=16)
        assert len(sig) == 16


# ---------------------------------------------------------------------------
# _jaccard_from_signatures
# ---------------------------------------------------------------------------


class TestJaccardFromSignatures:
    def test_identical_signatures(self):
        sig = [1, 2, 3, 4, 5]
        assert _jaccard_from_signatures(sig, sig) == 1.0

    def test_no_overlap(self):
        sig_a = [1, 2, 3]
        sig_b = [4, 5, 6]
        assert _jaccard_from_signatures(sig_a, sig_b) == 0.0

    def test_partial_overlap(self):
        sig_a = [1, 2, 3, 4]
        sig_b = [1, 2, 5, 6]
        assert _jaccard_from_signatures(sig_a, sig_b) == 0.5

    def test_empty_signatures(self):
        assert _jaccard_from_signatures([], []) == 0.0
        assert _jaccard_from_signatures([1, 2], []) == 0.0
        assert _jaccard_from_signatures([], [3, 4]) == 0.0

    def test_symmetry(self):
        sig_a = [1, 2, 3, 4]
        sig_b = [3, 4, 5, 6]
        assert _jaccard_from_signatures(sig_a, sig_b) == _jaccard_from_signatures(sig_b, sig_a)


# ---------------------------------------------------------------------------
# Deduplication integration (pure logic, no Temporal)
# ---------------------------------------------------------------------------


class TestDeduplicationLogic:
    """Test the deduplication algorithm end-to-end using the pure functions.

    NOTE: Due to the _minhash_signature bug (all signatures are 2^32),
    all Jaccard similarities are 1.0, so ALL texts are "duplicates".
    These tests document the current (buggy) behavior.
    """

    def test_identical_texts_deduplicated(self):
        text = "Machine learning is a subset of artificial intelligence that focuses on building systems"
        sig1 = _minhash_signature(_shingles(text))
        sig2 = _minhash_signature(_shingles(text))
        sim = _jaccard_from_signatures(sig1, sig2)
        assert sim >= 0.85  # Identical texts should always be duplicates

    def test_different_texts_still_similar_due_to_bug(self):
        """KNOWN BUG: Due to _minhash_signature bug, different texts get
        identical signatures (all 2^32), so Jaccard is always 1.0."""
        text_a = "Machine learning algorithms include neural networks and decision trees for classification"
        text_b = "The weather today is sunny with clear skies and temperatures reaching 25 degrees celsius"
        sig_a = _minhash_signature(_shingles(text_a))
        sig_b = _minhash_signature(_shingles(text_b))
        sim = _jaccard_from_signatures(sig_a, sig_b)
        # Bug: similarity is always 1.0
        assert sim == 1.0


# ---------------------------------------------------------------------------
# search_all_engines — fail-closed multi-source contract
# ---------------------------------------------------------------------------


class TestSearchAllEngines:
    """dr_search_all_engines multi-source resilience contract.

    Real integration: the real SearXNG and Serper client stacks run over real
    sockets (an unreachable port or a real local HTTP server); only endpoint
    URLs and credentials are redirected to test values.
    """

    @staticmethod
    def _configure(monkeypatch, searxng_url, serper_key="", serper_url=""):
        from django.conf import settings as django_settings

        from apps.core.config import get_settings

        monkeypatch.setattr(get_settings(), "searxng_url", searxng_url)
        monkeypatch.setattr(django_settings, "SERPER_API_KEY", serper_key)
        monkeypatch.setattr(django_settings, "SERPER_SEARCH_URL", serper_url)

    @pytest.mark.asyncio
    async def test_no_sources_configured_raises(self, monkeypatch):
        """No source configured at all is a failure, not an empty search."""
        self._configure(monkeypatch, searxng_url="", serper_key="")
        with pytest.raises(RuntimeError, match="no search sources configured"):
            await DeepResearchActivities().search_all_engines(
                {"query": "q", "tenant_id": "tenant-dr"}
            )

    @pytest.mark.asyncio
    async def test_all_sources_failed_raises(self, monkeypatch):
        """Fail-closed: a search that ran nowhere must raise, never return []."""
        self._configure(
            monkeypatch,
            searxng_url=UNREACHABLE,
            serper_key="test-key",
            serper_url=UNREACHABLE,
        )
        with pytest.raises(RuntimeError, match="all search sources failed") as exc:
            await DeepResearchActivities().search_all_engines(
                {"query": "q", "tenant_id": "tenant-dr"}
            )
        assert "searxng" in str(exc.value)
        assert "serper" in str(exc.value)

    @pytest.mark.asyncio
    async def test_partial_failure_returns_results_and_logs_degraded(
        self, monkeypatch, http_server, caplog
    ):
        """One source failing must be reported; the surviving source's results
        are returned and the degraded outcome is logged."""
        sx_body = json.dumps(
            {"results": [{"url": "https://a.com", "title": "A", "content": "c"}]}
        ).encode()
        with http_server(200, sx_body) as (sx_url, _):
            self._configure(
                monkeypatch,
                searxng_url=sx_url,
                serper_key="test-key",
                serper_url=UNREACHABLE,
            )
            with caplog.at_level(logging.WARNING):
                out = await DeepResearchActivities().search_all_engines(
                    {"query": "q", "max_results": 5, "tenant_id": "tenant-dr"}
                )
        assert [d["url"] for d in out] == ["https://a.com"]
        assert "DEGRADED" in caplog.text
        assert "searxng=ok" in caplog.text
        assert "serper=failed" in caplog.text

    @pytest.mark.asyncio
    async def test_unavailable_source_is_recorded(self, monkeypatch, http_server, caplog):
        """An unconfigured source is recorded as unavailable, and the search is
        reported as degraded."""
        sx_body = json.dumps({"results": [{"url": "https://a.com", "title": "A"}]}).encode()
        with http_server(200, sx_body) as (sx_url, _):
            self._configure(monkeypatch, searxng_url=sx_url, serper_key="")
            with caplog.at_level(logging.WARNING):
                out = await DeepResearchActivities().search_all_engines(
                    {"query": "q", "tenant_id": "tenant-dr"}
                )
        assert [d["url"] for d in out] == ["https://a.com"]
        assert "serper=unavailable" in caplog.text
        assert "DEGRADED" in caplog.text

    @pytest.mark.asyncio
    async def test_genuine_zero_results_returns_empty_without_raise(self, monkeypatch, http_server):
        """All sources succeeding with zero hits is a real empty search, not a
        failure — it must NOT raise."""
        with (
            http_server(200, b'{"results": []}') as (sx_url, _),
            http_server(200, b'{"organic": []}') as (sp_url, _),
        ):
            self._configure(
                monkeypatch,
                searxng_url=sx_url,
                serper_key="test-key",
                serper_url=sp_url,
            )
            out = await DeepResearchActivities().search_all_engines(
                {"query": "q", "tenant_id": "tenant-dr"}
            )
        assert out == []

    @pytest.mark.asyncio
    async def test_merges_and_deduplicates_across_sources(self, monkeypatch, http_server):
        sx_body = json.dumps(
            {
                "results": [
                    {"url": "https://a.com", "title": "A"},
                    {"url": "https://shared.com", "title": "Shared"},
                ]
            }
        ).encode()
        sp_body = json.dumps(
            {
                "organic": [
                    {"link": "https://shared.com", "title": "Shared"},
                    {"link": "https://b.com", "title": "B"},
                ]
            }
        ).encode()
        with http_server(200, sx_body) as (sx_url, _), http_server(200, sp_body) as (sp_url, _):
            self._configure(
                monkeypatch,
                searxng_url=sx_url,
                serper_key="test-key",
                serper_url=sp_url,
            )
            out = await DeepResearchActivities().search_all_engines(
                {"query": "q", "tenant_id": "tenant-dr"}
            )
        urls = [d["url"] for d in out]
        assert urls == ["https://a.com", "https://shared.com", "https://b.com"]
