"""Jobs, Real Estate, News and Finance template definitions.

Structural slice of apps/scraper/templates/definitions.py (byte-verbatim).
"""

TEMPLATES_LISTINGS = [
    # ── Jobs (3) ─────────────────────────────────────────────────────────
    {
        "name": "Indeed Job Search",
        "category": "jobs",
        "site_pattern": "indeed.com",
        "description": "Search jobs on Indeed",
        "engine": "playwright",
        "selectors": {
            "title": ".jobTitle",
            "company": ".companyName",
            "location": ".companyLocation",
            "salary": ".salary-snippet",
            "summary": ".job-snippet",
        },
        "workflow": [
            {
                "action": "navigate",
                "url": "https://www.indeed.com/jobs?q={{search_query}}&l={{location}}",
            },
            {"action": "scroll", "times": 3},
            {"action": "extract"},
        ],
        "parameters": [
            {"name": "search_query", "type": "string", "required": True},
            {"name": "location", "type": "string", "required": False},
        ],
        "output_fields": ["title", "company", "location", "salary", "summary"],
    },
    {
        "name": "Indeed Job Details",
        "category": "jobs",
        "site_pattern": "indeed.com",
        "description": "Extract detailed job info from Indeed",
        "engine": "playwright",
        "selectors": {
            "title": ".jobsearch-JobInfoHeader-title",
            "company": ".css-1cxcq8a",
            "location": ".css-1b4ef20",
            "description": "#jobDescriptionText",
            "salary": ".css-1b4ef20",
        },
        "workflow": [
            {"action": "navigate", "url": "{{job_url}}"},
            {"action": "extract"},
        ],
        "parameters": [{"name": "job_url", "type": "string", "required": True}],
        "output_fields": ["title", "company", "location", "description", "salary"],
    },
    {
        "name": "LinkedIn Job Search",
        "category": "jobs",
        "site_pattern": "linkedin.com",
        "description": "Search LinkedIn jobs",
        "engine": "playwright",
        "selectors": {
            "title": ".job-card-list__title",
            "company": ".job-card-container__primary-description",
            "location": ".job-card-container__metadata-item",
        },
        "workflow": [
            {
                "action": "navigate",
                "url": "https://www.linkedin.com/jobs/search/?keywords={{search_query}}",
            },
            {"action": "scroll", "times": 3},
            {"action": "extract"},
        ],
        "parameters": [{"name": "search_query", "type": "string", "required": True}],
        "output_fields": ["title", "company", "location"],
    },
    # ── Real Estate (3) ──────────────────────────────────────────────────
    {
        "name": "Zillow Property Listings",
        "category": "realestate",
        "site_pattern": "zillow.com",
        "description": "Search Zillow property listings",
        "engine": "playwright",
        "selectors": {
            "address": ".property-card-data address",
            "price": ".PropertyCardWrapper span[data-test='property-card-price']",
            "beds": ".beds",
            "baths": ".baths",
            "sqft": ".sqft",
            "url": ".property-card-link[href]",
        },
        "workflow": [
            {
                "action": "navigate",
                "url": "https://www.zillow.com/homes/{{location}}_rb/",
            },
            {"action": "scroll", "times": 5},
            {"action": "extract"},
        ],
        "parameters": [{"name": "location", "type": "string", "required": True}],
        "output_fields": ["address", "price", "beds", "baths", "sqft", "url"],
    },
    {
        "name": "Zillow Property Details",
        "category": "realestate",
        "site_pattern": "zillow.com",
        "description": "Extract detailed property info from Zillow",
        "engine": "playwright",
        "selectors": {
            "price": ".ds-price .ds-value",
            "beds": "[data-testid='bed-bath-item']:nth-child(1)",
            "baths": "[data-testid='bed-bath-item']:nth-child(2)",
            "sqft": "[data-testid='bed-bath-item']:nth-child(3)",
            "year_built": ".ds-home-fact-list-item",
            "zestimate": ".zestimate",
        },
        "workflow": [
            {"action": "navigate", "url": "{{property_url}}"},
            {"action": "extract"},
        ],
        "parameters": [{"name": "property_url", "type": "string", "required": True}],
        "output_fields": ["price", "beds", "baths", "sqft", "year_built", "zestimate"],
    },
    {
        "name": "Realtor.com Property Listings",
        "category": "realestate",
        "site_pattern": "realtor.com",
        "description": "Search Realtor.com listings",
        "engine": "playwright",
        "selectors": {
            "address": ".card-address",
            "price": ".card-price",
            "beds": ".property-beds",
            "baths": ".property-baths",
        },
        "workflow": [
            {
                "action": "navigate",
                "url": "https://www.realtor.com/realestateandhomes-search/{{location}}",
            },
            {"action": "scroll", "times": 3},
            {"action": "extract"},
        ],
        "parameters": [{"name": "location", "type": "string", "required": True}],
        "output_fields": ["address", "price", "beds", "baths"],
    },
    # ── News (3) ─────────────────────────────────────────────────────────
    {
        "name": "Google News Article Search",
        "category": "news",
        "site_pattern": "news.google.com",
        "description": "Search Google News articles",
        "engine": "playwright",
        "selectors": {
            "title": "article h3",
            "source": "article .vr1PYe",
            "time": "article time",
            "url": "article a[href]",
        },
        "workflow": [
            {
                "action": "navigate",
                "url": "https://news.google.com/search?q={{search_query}}",
            },
            {"action": "scroll", "times": 3},
            {"action": "extract"},
        ],
        "parameters": [{"name": "search_query", "type": "string", "required": True}],
        "output_fields": ["title", "source", "time", "url"],
    },
    {
        "name": "Any News Site Article Content",
        "category": "news",
        "site_pattern": "*",
        "description": "Extract article content from any news site",
        "engine": "playwright",
        "selectors": {
            "title": "h1",
            "author": ".author, [rel='author']",
            "date": "time, .date, .published",
            "content": "article p, .article-body p",
        },
        "workflow": [
            {"action": "navigate", "url": "{{article_url}}"},
            {"action": "extract"},
        ],
        "parameters": [{"name": "article_url", "type": "string", "required": True}],
        "output_fields": ["title", "author", "date", "content"],
    },
    {
        "name": "Hacker News",
        "category": "news",
        "site_pattern": "news.ycombinator.com",
        "description": "Extract Hacker News front page",
        "engine": "httpx",
        "selectors": {
            "title": ".titleline a",
            "url": ".titleline a[href]",
            "score": ".score",
            "comments": ".subtext a:last-child",
        },
        "workflow": [
            {"action": "fetch", "url": "https://news.ycombinator.com/"},
            {"action": "extract"},
        ],
        "parameters": [],
        "output_fields": ["title", "url", "score", "comments"],
    },
    # ── Finance (2) ──────────────────────────────────────────────────────
    {
        "name": "Yahoo Finance Stock Data",
        "category": "finance",
        "site_pattern": "finance.yahoo.com",
        "description": "Extract stock data from Yahoo Finance",
        "engine": "playwright",
        "selectors": {
            "price": "[data-field='regularMarketPrice']",
            "change": "[data-field='regularMarketChange']",
            "volume": "[data-field='regularMarketVolume']",
            "market_cap": "[data-field='marketCap']",
        },
        "workflow": [
            {"action": "navigate", "url": "https://finance.yahoo.com/quote/{{ticker}}"},
            {"action": "extract"},
        ],
        "parameters": [{"name": "ticker", "type": "string", "required": True}],
        "output_fields": ["price", "change", "volume", "market_cap"],
    },
    {
        "name": "Crunchbase Company Data",
        "category": "finance",
        "site_pattern": "crunchbase.com",
        "description": "Extract company data from Crunchbase",
        "engine": "playwright",
        "selectors": {
            "name": ".profile-name",
            "description": ".description",
            "funding": ".funding-total",
            "employees": ".company-employees",
            "industry": ".industry-list",
        },
        "workflow": [
            {
                "action": "navigate",
                "url": "https://www.crunchbase.com/organization/{{company_slug}}",
            },
            {"action": "extract"},
        ],
        "parameters": [{"name": "company_slug", "type": "string", "required": True}],
        "output_fields": ["name", "description", "funding", "employees", "industry"],
    },
]
