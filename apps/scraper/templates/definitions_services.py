"""Travel, Education and Developer template definitions.

Structural slice of apps/scraper/templates/definitions.py (byte-verbatim).
"""

TEMPLATES_SERVICES = [
    # ── Travel (3) ───────────────────────────────────────────────────────
    {
        "name": "Booking.com Hotel Search",
        "category": "travel",
        "site_pattern": "booking.com",
        "description": "Search hotels on Booking.com",
        "engine": "playwright",
        "selectors": {
            "name": "[data-testid='title']",
            "price": "[data-testid='price-and-discounted-price']",
            "rating": "[data-testid='review-score']",
            "address": "[data-testid='address']",
        },
        "workflow": [
            {
                "action": "navigate",
                "url": "https://www.booking.com/searchresults.html?ss={{destination}}&checkin={{checkin}}&checkout={{checkout}}",
            },
            {"action": "scroll", "times": 3},
            {"action": "extract"},
        ],
        "parameters": [
            {"name": "destination", "type": "string", "required": True},
            {"name": "checkin", "type": "string", "required": True},
            {"name": "checkout", "type": "string", "required": True},
        ],
        "output_fields": ["name", "price", "rating", "address"],
    },
    {
        "name": "Google Flights Search",
        "category": "travel",
        "site_pattern": "google.com/travel/flights",
        "description": "Search flights on Google Flights",
        "engine": "playwright",
        "selectors": {
            "airline": ".airline-name",
            "departure": ".departure-time",
            "arrival": ".arrival-time",
            "duration": ".duration",
            "price": ".price",
        },
        "workflow": [
            {
                "action": "navigate",
                "url": "https://www.google.com/travel/flights/search?tfs=CBwQAhoeagwIAhIIL20vMGpmcnoSCggCEgYvbS8wN20yGgJAAUABSAFwAYIBCwj___________8BQAFIAZgBAQ&hl=en&gl=us&curr=USD",
            },
            {"action": "extract"},
        ],
        "parameters": [],
        "output_fields": ["airline", "departure", "arrival", "duration", "price"],
    },
    {
        "name": "TripAdvisor Restaurant Reviews",
        "category": "travel",
        "site_pattern": "tripadvisor.com",
        "description": "Extract restaurant reviews from TripAdvisor",
        "engine": "playwright",
        "selectors": {
            "reviewer": ".info_text div",
            "rating": ".ui_bubble_rating",
            "title": ".noQuotes",
            "text": ".partial_entry",
            "date": ".ratingDate",
        },
        "workflow": [
            {"action": "navigate", "url": "{{restaurant_url}}"},
            {"action": "scroll", "times": 5},
            {"action": "extract"},
        ],
        "parameters": [{"name": "restaurant_url", "type": "string", "required": True}],
        "output_fields": ["reviewer", "rating", "title", "text", "date"],
    },
    # ── Education (2) ────────────────────────────────────────────────────
    {
        "name": "Coursera Course Search",
        "category": "education",
        "site_pattern": "coursera.org",
        "description": "Search Coursera courses",
        "engine": "playwright",
        "selectors": {
            "title": ".card-title",
            "partner": ".partner",
            "rating": ".ratings",
            "skills": ".skills",
        },
        "workflow": [
            {
                "action": "navigate",
                "url": "https://www.coursera.org/search?query={{search_query}}",
            },
            {"action": "scroll", "times": 3},
            {"action": "extract"},
        ],
        "parameters": [{"name": "search_query", "type": "string", "required": True}],
        "output_fields": ["title", "partner", "rating", "skills"],
    },
    {
        "name": "Google Scholar Research Papers",
        "category": "education",
        "site_pattern": "scholar.google.com",
        "description": "Search academic papers on Google Scholar",
        "engine": "playwright",
        "selectors": {
            "title": ".gs_rt a",
            "authors": ".gs_a",
            "abstract": ".gs_rs",
            "citations": ".gs_fl a:first-child",
            "url": ".gs_rt a[href]",
        },
        "workflow": [
            {
                "action": "navigate",
                "url": "https://scholar.google.com/scholar?q={{search_query}}",
            },
            {"action": "extract"},
        ],
        "parameters": [{"name": "search_query", "type": "string", "required": True}],
        "output_fields": ["title", "authors", "abstract", "citations", "url"],
    },
    # ── Developer (3) ────────────────────────────────────────────────────
    {
        "name": "GitHub Repository Search",
        "category": "developer",
        "site_pattern": "github.com",
        "description": "Search GitHub repositories",
        "engine": "httpx",
        "selectors": {},
        "workflow": [
            {
                "action": "api",
                "url": "https://api.github.com/search/repositories?q={{search_query}}&sort=stars",
            },
            {
                "action": "extract_json",
                "fields": [
                    "items[].full_name",
                    "items[].description",
                    "items[].stargazers_count",
                    "items[].language",
                ],
            },
        ],
        "parameters": [{"name": "search_query", "type": "string", "required": True}],
        "output_fields": ["name", "description", "stars", "language"],
    },
    {
        "name": "npm Package Search",
        "category": "developer",
        "site_pattern": "npmjs.com",
        "description": "Search npm packages",
        "engine": "httpx",
        "selectors": {},
        "workflow": [
            {
                "action": "api",
                "url": "https://registry.npmjs.org/-/v1/search?text={{search_query}}&size=20",
            },
            {
                "action": "extract_json",
                "fields": [
                    "objects[].package.name",
                    "objects[].package.description",
                    "objects[].package.version",
                ],
            },
        ],
        "parameters": [{"name": "search_query", "type": "string", "required": True}],
        "output_fields": ["name", "description", "version"],
    },
    {
        "name": "Stack Overflow Questions",
        "category": "developer",
        "site_pattern": "stackoverflow.com",
        "description": "Search Stack Overflow questions",
        "engine": "httpx",
        "selectors": {},
        "workflow": [
            {
                "action": "api",
                "url": "https://api.stackexchange.com/2.3/search?order=desc&sort=activity&intitle={{search_query}}&site=stackoverflow",
            },
            {
                "action": "extract_json",
                "fields": [
                    "items[].title",
                    "items[].link",
                    "items[].score",
                    "items[].answer_count",
                ],
            },
        ],
        "parameters": [{"name": "search_query", "type": "string", "required": True}],
        "output_fields": ["title", "url", "score", "answers"],
    },
]
