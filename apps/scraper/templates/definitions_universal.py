"""Search Engines, Directory, Social, Universal and additional template definitions.

Structural slice of apps/scraper/templates/definitions.py (byte-verbatim).
"""

TEMPLATES_UNIVERSAL = [
    # ── Search Engines (2) ───────────────────────────────────────────────
    {
        "name": "Google Search Results",
        "category": "search",
        "site_pattern": "google.com",
        "description": "Extract Google search results",
        "engine": "playwright",
        "selectors": {
            "title": "h3",
            "url": "a[href]",
            "snippet": ".VwiC3b",
        },
        "workflow": [
            {
                "action": "navigate",
                "url": "https://www.google.com/search?q={{search_query}}",
            },
            {"action": "extract"},
        ],
        "parameters": [{"name": "search_query", "type": "string", "required": True}],
        "output_fields": ["title", "url", "snippet"],
    },
    {
        "name": "Bing Search Results",
        "category": "search",
        "site_pattern": "bing.com",
        "description": "Extract Bing search results",
        "engine": "playwright",
        "selectors": {
            "title": "h2 a",
            "url": "h2 a[href]",
            "snippet": ".b_caption p",
        },
        "workflow": [
            {
                "action": "navigate",
                "url": "https://www.bing.com/search?q={{search_query}}",
            },
            {"action": "extract"},
        ],
        "parameters": [{"name": "search_query", "type": "string", "required": True}],
        "output_fields": ["title", "url", "snippet"],
    },
    # ── Directory (2) ────────────────────────────────────────────────────
    {
        "name": "Yellow Pages Business Directory",
        "category": "directory",
        "site_pattern": "yellowpages.com",
        "description": "Extract business listings from Yellow Pages",
        "engine": "playwright",
        "selectors": {
            "name": ".business-name",
            "phone": ".phones",
            "address": ".street-address",
            "categories": ".categories",
        },
        "workflow": [
            {
                "action": "navigate",
                "url": "https://www.yellowpages.com/search?search_terms={{search_query}}&geo_location_terms={{location}}",
            },
            {"action": "scroll", "times": 3},
            {"action": "extract"},
        ],
        "parameters": [
            {"name": "search_query", "type": "string", "required": True},
            {"name": "location", "type": "string", "required": True},
        ],
        "output_fields": ["name", "phone", "address", "categories"],
    },
    {
        "name": "Clutch.co Professional Directory",
        "category": "directory",
        "site_pattern": "clutch.co",
        "description": "Extract company listings from Clutch",
        "engine": "playwright",
        "selectors": {
            "name": ".company-name",
            "rating": ".rating",
            "reviews": ".reviews-count",
            "services": ".services-list",
            "location": ".location",
        },
        "workflow": [
            {
                "action": "navigate",
                "url": "https://clutch.co/search?query={{search_query}}",
            },
            {"action": "scroll", "times": 3},
            {"action": "extract"},
        ],
        "parameters": [{"name": "search_query", "type": "string", "required": True}],
        "output_fields": ["name", "rating", "reviews", "services", "location"],
    },
    # ── Social (additional) ──────────────────────────────────────────────
    {
        "name": "TikTok Video Search",
        "category": "social",
        "site_pattern": "tiktok.com",
        "description": "Search TikTok videos",
        "engine": "playwright",
        "selectors": {
            "description": "[data-e2e='search-card-desc']",
            "author": "[data-e2e='search-card-user-link']",
            "likes": "[data-e2e='search-card-like-count']",
            "url": "a[href*='/video/']",
        },
        "workflow": [
            {
                "action": "navigate",
                "url": "https://www.tiktok.com/search?q={{search_query}}",
            },
            {"action": "scroll", "times": 5},
            {"action": "extract"},
        ],
        "parameters": [{"name": "search_query", "type": "string", "required": True}],
        "output_fields": ["description", "author", "likes", "url"],
    },
    {
        "name": "Instagram Post Search",
        "category": "social",
        "site_pattern": "instagram.com",
        "description": "Search Instagram posts by hashtag",
        "engine": "playwright",
        "selectors": {
            "image": "article img[src]",
            "likes": "section span",
            "comments": "section span:nth-child(2)",
            "url": "a[href*='/p/']",
        },
        "workflow": [
            {
                "action": "navigate",
                "url": "https://www.instagram.com/explore/tags/{{hashtag}}",
            },
            {"action": "scroll", "times": 5},
            {"action": "extract"},
        ],
        "parameters": [{"name": "hashtag", "type": "string", "required": True}],
        "output_fields": ["image", "likes", "comments", "url"],
    },
    {
        "name": "Facebook Post Search",
        "category": "social",
        "site_pattern": "facebook.com",
        "description": "Search Facebook posts",
        "engine": "playwright",
        "selectors": {
            "text": "[data-ad-preview='message']",
            "author": ".nc684nl6 a",
            "url": "a[href*='/posts/']",
        },
        "workflow": [
            {
                "action": "navigate",
                "url": "https://www.facebook.com/search/posts/?q={{search_query}}",
            },
            {"action": "scroll", "times": 5},
            {"action": "extract"},
        ],
        "parameters": [{"name": "search_query", "type": "string", "required": True}],
        "output_fields": ["text", "author", "url"],
    },
    # ── Universal ────────────────────────────────────────────────────────
    {
        "name": "Any Page to Markdown",
        "category": "universal",
        "site_pattern": "*",
        "description": "Convert any webpage to clean Markdown text",
        "engine": "httpx",
        "selectors": {},
        "workflow": [
            {"action": "fetch", "url": "{{target_url}}"},
            {"action": "extract_markdown"},
        ],
        "parameters": [{"name": "target_url", "type": "string", "required": True}],
        "output_fields": ["markdown", "title", "url"],
    },
    # ── Additional (1) ───────────────────────────────────────────────────────
    {
        "name": "X/Twitter Trending Topics",
        "category": "social",
        "site_pattern": "x.com",
        "description": "Extract trending topics and hashtags from X/Twitter Explore",
        "engine": "playwright",
        "selectors": {
            "trend_name": "[data-testid='trend']",
            "tweet_count": "[data-testid='trend'] + div",
            "category": "[data-testid='trend-category']",
        },
        "workflow": [
            {"action": "navigate", "url": "https://x.com/explore/tabs/trending"},
            {"action": "scroll", "times": 3},
            {"action": "extract"},
        ],
        "parameters": [],
        "output_fields": ["trend_name", "tweet_count", "category"],
    },
]
