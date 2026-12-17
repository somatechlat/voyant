"""
Voyant MCP — Scraper AI tools (voyant.scraper.ai.*, tools 8-9) and their
natural-language parsing helpers.

Extracted from tools_scraper_ops.py (650-line structural split — definitions
moved byte-verbatim; only module-level glue differs).
"""

import json
import logging
from urllib.parse import urlparse

from django_mcp import mcp_app

from apps.mcp.tools_core import _tenant

logger = logging.getLogger("apps.mcp.tools_scraper_ops")


# ---------------------------------------------------------------------------
# 8. voyant.scraper.ai.generate
# ---------------------------------------------------------------------------


@mcp_app.tool(name="voyant.scraper.ai.generate")
def tool_scraper_ai_generate(
    description: str,
    tenant_id: str | None = None,
):
    """
    Generate a scraper task configuration from a natural language description.

    Parses the description to extract a target domain, keywords, and intent,
    then matches against existing templates to produce a complete,
    ready-to-execute task configuration.

    This is a deterministic, zero-LLM implementation that uses keyword
    extraction and template pattern matching.

    Args:
        description: Natural language description, e.g.
            "Scrape Amazon product prices for gaming laptops"
            "Get latest news articles from Reuters about AI"
        tenant_id: Tenant ID for data isolation.

    Returns:
        Dict with generated task config: urls, selectors, workflow, matched
        template (if any), and suggested parameters.
    """
    from apps.scraper.models import ScrapeTemplate

    tid = _tenant(tenant_id)
    try:
        desc_lower = description.lower()

        # Extract domain hints from description
        domain_keywords = _extract_domain_hints(desc_lower)

        # Find matching templates (tenant-scoped catalog only)
        matched_templates = []
        templates = ScrapeTemplate.objects.filter(tenant_id=tid, status="active")

        for t in templates:
            pattern = (t.site_pattern or "").lower()
            name = (t.name or "").lower()
            t_desc = (t.description or "").lower()

            score = 0
            for kw in domain_keywords:
                if kw in pattern:
                    score += 3
                if kw in name:
                    score += 2
                if kw in t_desc:
                    score += 1

            if score > 0:
                matched_templates.append((score, t))

        # Sort by score descending
        matched_templates.sort(key=lambda x: x[0], reverse=True)

        result: dict = {
            "description": description,
            "extracted_keywords": domain_keywords,
            "generated_config": None,
            "matched_template": None,
            "alternative_templates": [],
        }

        if matched_templates:
            best_score, best_template = matched_templates[0]
            # Resolve workflow with extracted search terms
            search_terms = _extract_search_terms(desc_lower)
            workflow = best_template.workflow or []
            resolved = json.dumps(workflow)
            if search_terms:
                primary_param = (
                    best_template.parameters[0]["name"] if best_template.parameters else "query"
                )
                resolved = resolved.replace(f"{{{{{primary_param}}}}}", search_terms)

            result["matched_template"] = {
                "template_id": str(best_template.id),
                "name": best_template.name,
                "category": best_template.category,
                "site_pattern": best_template.site_pattern,
                "match_score": best_score,
            }
            result["generated_config"] = {
                "urls": [best_template.site_pattern],
                "selectors": best_template.selectors,
                "workflow": json.loads(resolved),
                "parameters": best_template.parameters,
                "engine": best_template.engine,
                "suggested_values": (
                    {best_template.parameters[0]["name"]: search_terms}
                    if best_template.parameters and search_terms
                    else {}
                ),
            }
            result["alternative_templates"] = [
                {
                    "template_id": str(t.id),
                    "name": t.name,
                    "category": t.category,
                    "match_score": s,
                }
                for s, t in matched_templates[1:5]
            ]
        else:
            # No template matched — generate a generic config
            result["generated_config"] = _generate_generic_config(description, domain_keywords)

        return result
    except Exception as exc:
        logger.error("scraper.ai.generate failed: %s", exc)
        return {"error": str(exc)}


def _extract_domain_hints(text: str) -> list[str]:
    """Extract domain/brand keywords from natural language text."""
    # Common platform names and their domains
    platform_map = {
        "amazon": "amazon.com",
        "ebay": "ebay.com",
        "walmart": "walmart.com",
        "etsy": "etsy.com",
        "alibaba": "alibaba.com",
        "aliexpress": "aliexpress.com",
        "shopify": "shopify.com",
        "twitter": "twitter.com",
        "x.com": "x.com",
        "youtube": "youtube.com",
        "reddit": "reddit.com",
        "linkedin": "linkedin.com",
        "tiktok": "tiktok.com",
        "instagram": "instagram.com",
        "facebook": "facebook.com",
        "google": "google.com",
        "bing": "bing.com",
        "github": "github.com",
        "stackoverflow": "stackoverflow.com",
        "stack overflow": "stackoverflow.com",
        "npm": "npmjs.com",
        "indeed": "indeed.com",
        "zillow": "zillow.com",
        "realtor": "realtor.com",
        "booking": "booking.com",
        "tripadvisor": "tripadvisor.com",
        "yelp": "yelp.com",
        "coursera": "coursera.com",
        "scholar": "scholar.google.com",
        "hacker news": "news.ycombinator.com",
        "hn": "news.ycombinator.com",
        "reuters": "reuters.com",
        "cnn": "cnn.com",
        "bbc": "bbc.com",
        "nyt": "nytimes.com",
        "new york times": "nytimes.com",
        "crunchbase": "crunchbase.com",
        "yahoo finance": "finance.yahoo.com",
        "best buy": "bestbuy.com",
    }

    keywords = []
    for term, domain in platform_map.items():
        if term in text:
            keywords.append(domain)
            keywords.append(term)

    # Also extract any explicit URLs
    import re

    urls = re.findall(r"(?:https?://)?([\w.-]+\.\w{2,})", text)
    keywords.extend(urls)

    return list(dict.fromkeys(keywords))  # deduplicate preserving order


def _extract_search_terms(text: str) -> str:
    """Extract likely search/query terms from natural language."""
    # Remove common stop words and action phrases
    stopwords = {
        "scrape",
        "get",
        "fetch",
        "find",
        "search",
        "for",
        "the",
        "a",
        "an",
        "and",
        "or",
        "of",
        "from",
        "about",
        "on",
        "in",
        "at",
        "to",
        "with",
        "latest",
        "recent",
        "top",
        "best",
        "all",
        "list",
        "data",
        "information",
        "prices",
        "price",
        "products",
        "articles",
        "posts",
        "reviews",
        "please",
        "can",
        "you",
        "i",
        "want",
        "need",
        "like",
        "me",
    }
    platform_names = {
        "amazon",
        "ebay",
        "walmart",
        "etsy",
        "twitter",
        "youtube",
        "reddit",
        "linkedin",
        "tiktok",
        "instagram",
        "facebook",
        "google",
        "github",
        "indeed",
        "zillow",
        "reuters",
        "cnn",
        "bbc",
        "yahoo",
    }

    words = text.split()
    filtered = [
        w
        for w in words
        if w.lower() not in stopwords and w.lower() not in platform_names and len(w) > 1
    ]
    return " ".join(filtered[:5]) or "data"


def _generate_generic_config(description: str, keywords: list[str]) -> dict:
    """Generate a generic scraper config when no template matches."""
    urls = []
    for kw in keywords:
        if "." in kw and not kw.startswith("http"):
            urls.append(f"https://{kw}")

    if not urls:
        urls = ["https://example.com"]

    return {
        "urls": urls,
        "selectors": {},
        "workflow": [
            {"action": "navigate", "url": urls[0]},
            {"action": "scroll", "times": 3},
            {"action": "extract"},
        ],
        "parameters": [],
        "engine": "playwright",
        "note": "No matching template found. Generated generic config — refine selectors manually.",
    }


# ---------------------------------------------------------------------------
# 9. voyant.scraper.ai.match
# ---------------------------------------------------------------------------


@mcp_app.tool(name="voyant.scraper.ai.match")
def tool_scraper_ai_match(
    url: str,
    tenant_id: str | None = None,
):
    """
    Match a URL to the best available scraper template.

    Analyzes the URL's domain and path to find the most suitable template
    from the template registry. Uses domain matching, path pattern matching,
    and template success rates for ranking.

    Args:
        url: Target URL to match against templates.
        tenant_id: Tenant ID for data isolation.

    Returns:
        Dict with best match, confidence score, and up to 5 alternatives.
    """
    from apps.scraper.models import ScrapeTemplate

    tid = _tenant(tenant_id)
    try:
        parsed = urlparse(url)
        domain = parsed.netloc.replace("www.", "").lower()
        _path = parsed.path.lower()

        templates = ScrapeTemplate.objects.filter(tenant_id=tid, status="active")
        scored = []

        for t in templates:
            pattern = (t.site_pattern or "").lower()
            score = 0.0

            # Exact domain match
            if domain == pattern or domain.endswith(f".{pattern}"):
                score = 10.0
            # Pattern contained in domain
            elif pattern in domain:
                score = 7.0
            # Domain contained in pattern
            elif domain in pattern:
                score = 5.0
            # Partial word match
            else:
                domain_parts = set(domain.replace(".", " ").split())
                pattern_parts = set(pattern.replace(".", " ").split())
                overlap = domain_parts & pattern_parts
                if overlap:
                    score = 3.0 * len(overlap) / max(len(domain_parts), len(pattern_parts))

            if score > 0:
                # Boost by success rate
                score += (t.success_rate or 0) * 2
                # Boost by usage count (logarithmic)
                import math

                score += math.log1p(t.use_count or 0) * 0.5

                scored.append((score, t))

        scored.sort(key=lambda x: x[0], reverse=True)

        if not scored:
            return {
                "url": url,
                "domain": domain,
                "matched": False,
                "message": "No matching template found for this URL.",
                "suggestion": "Use voyant.scraper.ai.generate with a description, or voyant.scraper.templates.create to build a new template.",
            }

        best_score, best = scored[0]
        return {
            "url": url,
            "domain": domain,
            "matched": True,
            "best_match": {
                "template_id": str(best.id),
                "name": best.name,
                "category": best.category,
                "site_pattern": best.site_pattern,
                "description": best.description,
                "engine": best.engine,
                "confidence": round(min(best_score / 12.0, 1.0), 3),
                "use_count": best.use_count,
                "success_rate": best.success_rate,
                "parameters": best.parameters,
            },
            "alternatives": [
                {
                    "template_id": str(t.id),
                    "name": t.name,
                    "category": t.category,
                    "site_pattern": t.site_pattern,
                    "confidence": round(min(s / 12.0, 1.0), 3),
                }
                for s, t in scored[1:5]
            ],
        }
    except Exception as exc:
        logger.error("scraper.ai.match failed: %s", exc)
        return {"error": str(exc)}
