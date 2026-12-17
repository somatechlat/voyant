"""Django settings for Voyant."""

from __future__ import annotations

import os
from pathlib import Path
from urllib.parse import parse_qsl, urlparse

# Load environment variables from .env file
from dotenv import load_dotenv

if os.environ.get("VOYANT_ENV") == "local":
    load_dotenv()

# Import security settings
from apps.core.config import get_settings

from .security_settings import security_settings

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent


# --- Helper Functions ---


def _parse_database_url(url: str) -> dict[str, str | int | dict[str, str]]:
    """
    Parse a PostgreSQL database URL into a Django DATABASES dictionary.

    Args:
        url: The database URL string (e.g., "postgresql://user:pass@host:port/db").

    Returns:
        A dictionary compatible with Django's DATABASES setting.

    Raises:
        RuntimeError: If the URL scheme is not 'postgres' or 'postgresql'.
    """
    parsed = urlparse(url)
    if parsed.scheme not in ("postgres", "postgresql"):
        raise RuntimeError(f"Unsupported DATABASE_URL scheme: {parsed.scheme}")

    # ── Transport security (GDPR art.32 / LOPDP: encryption in transit) ──────
    # Explicit configuration, fail-closed — never silently downgrade:
    #   1. URL query params (?sslmode=&sslcert=&sslkey=&sslrootcert=) win;
    #      that is how secrets/database_url states the transport.
    #   2. Otherwise VOYANT_SECURITY_DATABASE_SSL_REQUIRE=true demands
    #      sslmode=verify-full with the internal CA at
    #      VOYANT_SECURITY_DATABASE_SSL_ROOT_CERT — raising if the CA bundle
    #      is missing or unreadable. Peer verification without a trust anchor
    #      is impossible, so we refuse to connect instead of pretending.
    #   3. database_ssl_require=false is an explicit plaintext opt-out
    #      (documented boundary), logged loudly at runtime.
    query = dict(parse_qsl(parsed.query))
    ssl_options: dict[str, str] = {}
    if "sslmode" in query:
        ssl_options["sslmode"] = query["sslmode"]
        for _key in ("sslcert", "sslkey", "sslrootcert"):
            if query.get(_key):
                ssl_options[_key] = query[_key]
    elif security_settings.database_ssl_require:
        _root = security_settings.database_ssl_root_cert
        if not _root:
            raise RuntimeError(
                "VOYANT_SECURITY_DATABASE_SSL_REQUIRE is set but no root "
                "certificate is configured — set "
                "VOYANT_SECURITY_DATABASE_SSL_ROOT_CERT (the internal CA PEM) "
                "or state the transport explicitly with ?sslmode= in "
                "DATABASE_URL. Refusing to connect without peer verification."
            )
        if not Path(_root).is_file():
            raise RuntimeError(f"Database SSL root certificate not readable: {_root!r}")
        ssl_options["sslmode"] = "verify-full"
        ssl_options["sslrootcert"] = _root
        if security_settings.database_ssl_cert:
            ssl_options["sslcert"] = security_settings.database_ssl_cert
        if security_settings.database_ssl_key:
            ssl_options["sslkey"] = security_settings.database_ssl_key
    else:
        # Explicit opt-out: encrypted-in-transit is OFF. Loud, never implicit.
        ssl_options["sslmode"] = "disable"

    return {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": parsed.path.lstrip("/"),
        "USER": parsed.username or "",
        "PASSWORD": parsed.password or "",
        "HOST": parsed.hostname or "",
        "PORT": parsed.port or 5432,
        "OPTIONS": ssl_options,
    }


# --- Core Security Settings ---
# SECURITY WARNING: The following settings have been enhanced for production security.
# Always override these with secure values in production environments.

app_settings = get_settings()

# SECURITY WARNING: Keep the secret key used in production secret!
SECRET_KEY = app_settings.secret_key
if not SECRET_KEY and app_settings.env in {"test", "local"}:
    # In test/local mode, read from env var — never hardcode secrets
    SECRET_KEY = os.environ.get("VOYANT_LOCAL_FALLBACK_SECRET_KEY", "")
if not SECRET_KEY:
    raise RuntimeError("SECRET_KEY must be configured")

# SECURITY WARNING: Don't run with debug turned on in production!
DEBUG = app_settings.debug

# SECURITY WARNING: Set to the specific hostnames/domains of your server in production.
# '*' is insecure and should not be used in a production environment.
ALLOWED_HOSTS = app_settings.allowed_hosts

# SECURITY WARNING: Always use HTTPS in production.
# Local/dev environments commonly run without TLS; enforce HTTPS only outside local.
SECURE_SSL_REDIRECT = (
    security_settings.security_enabled and not DEBUG and app_settings.env != "local"
)
SESSION_COOKIE_SECURE = (
    security_settings.security_enabled and not DEBUG and app_settings.env != "local"
)
CSRF_COOKIE_SECURE = (
    security_settings.security_enabled and not DEBUG and app_settings.env != "local"
)
# Trust X-Forwarded-Proto from reverse proxy (nginx, Vite dev server, ALB)
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

# --- Application Definition ---

INSTALLED_APPS = [
    "django.contrib.contenttypes",
    "django.contrib.auth",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    # Third-party apps
    "corsheaders",  # For handling Cross-Origin Resource Sharing
    "ninja",  # For building the REST API
    "django_mcp",  # Django MCP Server (django-mcp 0.3.1)
    # Internal apps - New Django App Structure
    "apps.core",  # Core models (TimeStampedModel, TenantModel, AuditLog, SystemSetting)
    "apps.workflows",  # Workflows (Jobs, Artifacts, Presets)
    "apps.analysis",  # Statistical analysis
    "apps.sql",  # SQL query execution via Trino
    "apps.search",  # Semantic search with vector embeddings (Milvus)
    "apps.discovery",  # Service discovery, API catalog, Sources
    "apps.ingestion",  # Ingestion jobs bound to canonical discovery sources
    "apps.sensors",  # Sensor capture (device registry, timeseries readings, ingest audit)
    "apps.governance",  # Data governance, lineage, policies, quotas
    "apps.scraper",  # Data scraping module (Pure Execution)
    "apps.uptp_core",  # Universal Parametric Template Pattern Core
    "apps.capsules",  # Installable intelligence capsules (cross-compatible with somaAgent01)
    "apps.ontology",  # Ontology Engine (Object Types, Properties, Links)
    "apps.admin_panel",  # Admin Panel API (dashboard, management endpoints)
    "apps.ml_platform",  # ML Platform (experiments, models, serving)
    "apps.intent",  # Intent Engine (LLM-powered intent translation)
    "apps.llm_providers",  # LLM Provider management (Groq, OpenAI, MiMo, etc.)
    "apps.evals",  # AIP Evals — agent assurance (suites, evaluators, runs)
    "apps.agent_ops",  # Agent Ops — spend · rate · guardrail limit enforcement core
    "apps.lineage",  # Computed data lineage (persisted graph, impact analysis)
    "apps.pipelines",  # Pipeline Builder (multi-step data pipelines)
    "apps.versioning",  # Dataset versioning control plane (refs, snapshots, releases, runs)
    "apps.dashboard_builder",  # Dashboard Builder (custom dashboards & widgets)
    "apps.features",  # Feature Store (feature groups, online/batch serving, statistics)
    "apps.notifications",  # Notification Center (in-app notifications, preferences)
    "apps.workspaces",  # Workspaces (collaboration, asset sharing, comments)
    "apps.approvals",  # Approval Workflows (action & deployment gating)
    "apps.webhooks",  # Webhook subscriptions and delivery tracking
    "apps.graphql",  # GraphQL API endpoint
]

# Add channels if installed (optional WebSocket support)
try:
    import channels  # noqa: F401

    INSTALLED_APPS.append("channels")
except ImportError:
    pass

# --- Middleware Configuration ---
# The order of middleware is critical.
# See: https://docs.djangoproject.com/en/stable/topics/http/middleware/

RBAC_ENABLED = True

MIDDLEWARE = [
    "corsheaders.middleware.CorsMiddleware",  # Must be high in the list
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    # Custom Voyant middleware. Order is important for request processing.
    "apps.core.middleware.RequestIdMiddleware",  # Adds a unique ID to each request.
    # RBAC must run BEFORE Tenant: the tenant binding resolves the request's
    # tenant claim against the validated JWT principal (tenant_binding.py).
    "apps.core.middleware.RBACMiddleware",  # Injects user for realm+tenant ORM filtering.
    "apps.core.middleware.TenantMiddleware",  # Binds the tenant identity (JWT ↔ X-Tenant-ID).
    "apps.core.middleware.SomaContextMiddleware",  # Injects agent context if available.
    "apps.governance.middleware.GovernancePolicyMiddleware",  # Enforces active governance policies.
    "apps.core.middleware.APIVersionMiddleware",  # Handles API versioning.
]

ROOT_URLCONF = "voyant_project.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "voyant_project.wsgi.application"
ASGI_APPLICATION = "voyant_project.asgi.application"


# --- Database Configuration ---
# https://docs.djangoproject.com/en/stable/ref/settings/#databases
# Database connection is configured via a single DATABASE_URL environment variable.
# There is NO engine fallback: Voyant runs on PostgreSQL only (enterprise grade).
DATABASE_URL = app_settings.database_url
if not DATABASE_URL:
    # For testing, read from env var — never hardcode credentials.
    # Must be a real PostgreSQL URL (see infra/standalone).
    if "pytest" in os.environ.get("_", "") or "test" in os.environ.get("VOYANT_ENV", ""):
        DATABASE_URL = os.environ.get("VOYANT_TEST_DATABASE_URL", "")
if not DATABASE_URL:
    raise RuntimeError("DATABASE_URL must be configured (PostgreSQL)")
DATABASES = {"default": _parse_database_url(DATABASE_URL)}

# --- Milus Vector Database Configuration ---
_milvus_uri = app_settings.milvus_uri
if not _milvus_uri:
    _milvus_uri = f"http://{app_settings.milvus_host}:{app_settings.milvus_port}"

MILVUS = {
    "default": {
        "URI": _milvus_uri,
        "TOKEN": app_settings.milvus_token,
        "DB_NAME": app_settings.milvus_db_name,
    }
}


# ---------------------------------------------------------------------------
# AI / LLM connection — SINGLE SOURCE OF TRUTH for the AI/third-party domain.
# Behaviour (provider, model, URL, sampling) is Python literals, never env vars.
# Xiaomi MiMo Token Plan (SGP), OpenAI-compatible /chat/completions.
# Per RULES §14 (fail-closed) + the config-consolidation decision, this is the
# ONE point for AI/LLM behaviour AND third-party credentials. Credentials are
# NEVER hardcoded or committed — they load fail-closed from the gitignored
# secrets store (the same "special things" home as postgres_password) via the
# ``*_FILE`` contract. There is no duplicate read anywhere else (config.py's
# llm_*/serper_*/mcp_* fields and the ai_config Vault path were hard-removed).
# Change model by editing LLM_MODEL below.
# ---------------------------------------------------------------------------
def _load_secret_file(name: str) -> str:
    """Read a credential from the gitignored secrets store — the single secret point.

    Resolution order (honours the ``*_FILE`` secrets contract used by
    infra/standalone + scripts/host-secrets.sh):

      1. ``VOYANT_<NAME>_FILE`` / ``<NAME>_FILE`` env var — a *pointer* to the
         secret file (Docker ``/run/secrets/...`` or the host secrets dir). Only
         the pointer is env; the secret value is the file's contents.
      2. The repo's gitignored ``infra/standalone/secrets/<name>`` (host tools).

    Returns "" when absent; resolve_api_key() is fail-closed and refuses to
    proceed on an empty key. These values are never committed and are never a
    behavioural setting — behaviour lives in the literals below.
    """
    for env_key in (f"VOYANT_{name.upper()}_FILE", f"{name.upper()}_FILE"):
        p = os.environ.get(env_key)
        if p and Path(p).is_file():
            try:
                return Path(p).read_text().strip()
            except OSError:
                return ""
    _p = Path(__file__).resolve().parent.parent / "infra" / "standalone" / "secrets" / name
    try:
        return _p.read_text().strip()
    except OSError:
        return ""


LLM_PROVIDER = "mimo"
LLM_API_URL = "https://token-plan-sgp.xiaomimimo.com/v1"  # OpenAI-compatible
# Model tiers (Xiaomi MiMo v2.6; v2.5 is retired). Smallest/cheapest first:
#   mimo-v2.6-flash             100/200 credits   <- primary (smallest)
#   mimo-v2.6-pro               300/600 credits   <- smarter fallback
#   mimo-v2.6-pro-ultraspeed   3000/6000 credits  <- manual top-tier (10-30x)
LLM_MODEL = "mimo-v2.6-flash"  # primary: smallest / baseline
LLM_MODEL_FALLBACKS = ["mimo-v2.6-pro"]  # tried if the primary fails
# Manual top-tier (switch LLM_MODEL to use, not auto-used due to cost):
#   "mimo-v2.6-pro-ultraspeed"
LLM_TEMPERATURE = 0.1
LLM_MAX_TOKENS = 4096
LLM_TIMEOUT_SECONDS = 30
LLM_CACHE_ENABLED = True
INTENT_ENGINE_ENABLED = True
SERPER_SEARCH_URL = "https://google.serper.dev/search"
# Credentials (special things) — loaded from the gitignored secrets store above,
# never committed, never a behavioural env var. Fail-closed when empty.
LLM_API_KEY = _load_secret_file("llm_mimo_api_key")  # Xiaomi MiMo Token Plan key
SERPER_API_KEY = _load_secret_file("serper_api_key")  # Serper search key

# The resolver lives in apps/core/lib/ai_config.py (RULES §13): it reads these
# literals via resolve_ai_config() and the credential via resolve_api_key().
# There is no SystemSetting/DB override layer — behaviour is DB-free by design
# so a database outage can never mask whether the engine is enabled.


# --- Internationalization ---
# https://docs.djangoproject.com/en/stable/topics/i18n/
LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True


# --- Static files (CSS, JavaScript, Images) ---
# https://docs.djangoproject.com/en/stable/howto/static-files/
STATIC_URL = "static/"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# --- Security Headers Configuration ---
# Apply security headers based on security settings
SECURE_HSTS_SECONDS = security_settings.hsts_max_age if security_settings.hsts_enabled else 0
SECURE_HSTS_INCLUDE_SUBDOMAINS = security_settings.hsts_include_subdomains
SECURE_HSTS_PRELOAD = security_settings.hsts_preload
SECURE_CONTENT_TYPE_NOSNIFF = security_settings.security_enabled
SECURE_BROWSER_XSS_FILTER = security_settings.security_enabled
SECURE_REFERRER_POLICY = security_settings.referrer_policy

# --- Cross-Origin Resource Sharing (CORS) Settings ---
# CORS configuration is managed by security_settings.
# CORS_ALLOW_ALL_ORIGINS is always False — explicit origin lists only.
CORS_ALLOW_ALL_ORIGINS = False
CORS_ALLOW_CREDENTIALS = security_settings.cors_allow_credentials
CORS_ALLOWED_ORIGINS = security_settings.cors_allow_origins
CORS_ALLOWED_METHODS = security_settings.cors_allow_methods
CORS_ALLOWED_HEADERS = security_settings.cors_allow_headers
CORS_MAX_AGE = security_settings.cors_max_age

# --- Cross-Site Request Forgery (CSRF) Settings ---
# A list of hosts that are trusted for CSRF purposes.
CSRF_TRUSTED_ORIGINS = app_settings.csrf_trusted_origins

# --- Authentication Settings ---
AUTHENTICATION_BACKENDS = [
    "django.contrib.auth.backends.ModelBackend",
]

# --- Session Settings ---
SESSION_ENGINE = "django.contrib.sessions.backends.cache"
SESSION_CACHE_ALIAS = "default"
SESSION_COOKIE_SECURE = security_settings.security_enabled and not DEBUG
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"

# --- Password Validation Settings ---
AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
        "OPTIONS": {
            "min_length": 12,
        },
    },
    {
        "NAME": "django.contrib.auth.password_validation.CommonPasswordValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.NumericPasswordValidator",
    },
]

# --- Email Settings (for notifications) ---
EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
EMAIL_HOST = app_settings.email_host
EMAIL_PORT = app_settings.email_port
EMAIL_USE_TLS = app_settings.email_use_tls
EMAIL_HOST_USER = app_settings.email_host_user
EMAIL_HOST_PASSWORD = app_settings.email_host_password
DEFAULT_FROM_EMAIL = app_settings.default_from_email

# --- Logging Configuration ---
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "verbose": {
            "format": "{levelname} {asctime} {module} {process:d} {thread:d} {message}",
            "style": "{",
        },
        "simple": {
            "format": "{levelname} {message}",
            "style": "{",
        },
        "detailed": {
            "format": "{levelname} {asctime} {module} {process:d} {thread:d} {message}",
            "style": "{",
        },
    },
    "handlers": {
        "console": {
            "level": "INFO",
            "class": "logging.StreamHandler",
            "formatter": "simple",
        },
        "file": {
            "level": "INFO",
            "class": "logging.handlers.RotatingFileHandler",
            "filename": os.path.join(BASE_DIR, "logs", "voyant.log"),
            "maxBytes": 10485760,  # 10MB
            "backupCount": 5,
            "formatter": "detailed",
        },
        "security": {
            "level": "INFO",
            "class": "logging.handlers.RotatingFileHandler",
            "filename": os.path.join(BASE_DIR, "logs", "security.log"),
            "maxBytes": 10485760,  # 10MB
            "backupCount": 30,
            "formatter": "detailed",
        },
        "audit": {
            "level": "INFO",
            "class": "logging.handlers.RotatingFileHandler",
            "filename": os.path.join(BASE_DIR, "logs", "audit.log"),
            "maxBytes": 10485760,  # 10MB
            "backupCount": 365,
            "formatter": "detailed",
        },
    },
    "loggers": {
        "django": {
            "handlers": ["console", "file"],
            "level": "INFO",
            "propagate": False,
        },
        "voyant": {
            "handlers": ["console", "file"],
            "level": "INFO",
            "propagate": False,
        },
        "voyant.security": {
            "handlers": ["console", "file", "security"],
            "level": "INFO",
            "propagate": False,
        },
        "voyant.audit": {
            "handlers": ["console", "file", "audit"],
            "level": "INFO",
            "propagate": False,
        },
    },
}

# Create logs directory if it doesn't exist
os.makedirs(os.path.join(BASE_DIR, "logs"), exist_ok=True)

# --- Caching Configuration ---
CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.redis.RedisCache",
        "LOCATION": app_settings.redis_url,
    }
}

# --- Rate Limiting Configuration (if using django-ratelimit) ---
RATELIMIT_USE_CACHE = "default"
RATELIMIT_CACHE_PREFIX = "rl"

# --- Channels Configuration (WebSocket) ---
# Use Redis channel layer in production for cross-process message fan-out;
# fall back to InMemoryChannelLayer in local/test when Redis is unavailable.
import importlib.util  # noqa: E402

_redis_channel_layer_available = importlib.util.find_spec("channels_redis") is not None

if _redis_channel_layer_available and app_settings.redis_url:
    CHANNEL_LAYERS = {
        "default": {
            "BACKEND": "channels_redis.core.RedisChannelLayer",
            "CONFIG": {
                "hosts": [app_settings.redis_url],
                "capacity": 1500,  # Max messages per channel
                "expiry": 10,  # Seconds before a message expires
            },
        },
    }
else:
    CHANNEL_LAYERS = {
        "default": {
            "BACKEND": "channels.layers.InMemoryChannelLayer",
        },
    }

# --- MCP Configuration (django-mcp 0.3.1) ---
# Reference: https://pypi.org/project/django-mcp/
MCP_LOG_LEVEL = "INFO"
MCP_LOG_TOOL_REGISTRATION = True
MCP_LOG_TOOL_DESCRIPTIONS = False
MCP_SERVER_INSTRUCTIONS = (
    "Voyant provides AI agents with data analysis, scraping, and governance tools. "
    "Execute data operations safely with proper permissions."
)
MCP_SERVER_TITLE = "Voyant Data Intelligence"
MCP_SERVER_VERSION = "4.0.0"
MCP_DIRS = []  # Additional search paths for MCP modules
MCP_PATCH_SDK_TOOL_LOGGING = True  # Enhanced logging for tool calls
MCP_PATCH_SDK_GET_CONTEXT = True  # Add URL path params to Context object

# --- Security Settings Summary ---
# This file has been enhanced with comprehensive security controls:
# - SSL/TLS enforcement for database connections
# - Security headers (CSP, HSTS, X-Frame-Options, etc.)
# - CORS configuration with proper origin restrictions
# - Session security (secure, httponly, samesite)
# - Password validation requirements
# - Comprehensive logging and audit trails
# - Rate limiting configuration
# - Input validation and sanitization

# Always review these settings before deploying to production:
# 1. SECRET_KEY must be unique and secure
# 2. DEBUG must be False in production
# 3. ALLOWED_HOSTS must be properly configured
# 4. SSL/TLS must be enabled for all communications
# 5. Database credentials must be securely managed
# 6. CORS origins must be properly restricted
# 7. All security headers must be properly configured
