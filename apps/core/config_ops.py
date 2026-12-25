"""Operations/retention/limits settings for :class:`apps.core.config.Settings`.

Field declarations moved byte-verbatim out of ``apps/core/config.py`` (650-line
gate) into a mixin class; ``Settings`` composes it. No behavior change.
"""

from __future__ import annotations

from pydantic import Field


class OperationsSettingsMixin:
    """Retention, file-secrets, feature toggles, and API limits field group."""

    # --------------------------------------------------------------------------
    # Prune Scheduler — Retention Policy
    # --------------------------------------------------------------------------
    prune_enabled: bool = Field(
        default=True,
        alias="VOYANT_PRUNE_ENABLED",
        description="Enable the background prune scheduler.",
    )
    prune_interval_seconds: int = Field(
        default=3600,
        alias="VOYANT_PRUNE_INTERVAL_SECONDS",
        description="Interval in seconds between prune cycles.",
    )
    prune_max_job_age_days: int = Field(
        default=30,
        alias="VOYANT_PRUNE_MAX_JOB_AGE_DAYS",
        description="Delete jobs older than this many days.",
    )
    prune_max_artifact_age_days: int = Field(
        default=30,
        alias="VOYANT_PRUNE_MAX_ARTIFACT_AGE_DAYS",
        description="Delete artifacts older than this many days.",
    )
    prune_max_artifacts_per_tenant: int = Field(
        default=1000,
        alias="VOYANT_PRUNE_MAX_ARTIFACTS_PER_TENANT",
        description="Maximum number of artifacts per tenant before quota pruning.",
    )
    prune_dry_run: bool = Field(
        default=False,
        alias="VOYANT_PRUNE_DRY_RUN",
        description="If True, log pruning actions without deleting.",
    )

    # --------------------------------------------------------------------------
    # File Secrets Backend — Encryption
    # --------------------------------------------------------------------------
    udb_secret_key: str = Field(
        default="",
        alias="UDB_SECRET_KEY",
        description="Encryption key for the FileSecretsBackend. SECRET.",
    )

    # --------------------------------------------------------------------------
    # Pluggable & Feature Toggles
    # --------------------------------------------------------------------------
    secrets_backend: str = Field(
        default="vault",
        description=(
            "Secrets backend provider: 'vault' (production), 'k8s' (Kubernetes), "
            "or 'env' (local development ONLY). "
            "Vibe Rule: 'env' is FORBIDDEN in staging/production."
        ),
    )
    secrets_vault_url: str = Field(
        default="",
        description="Vault base URL used when secrets_backend='vault'.",
    )
    secrets_vault_token: str = Field(
        default="",
        description="Vault authentication token.",
    )
    secrets_vault_mount_point: str = Field(
        default="secret",
        description="Vault KV mount point for Voyant secrets.",
    )
    enable_quality: bool = Field(
        default=True, description="Enable data quality checks and endpoints."
    )
    enable_datahub: bool = Field(
        default=True, description="Enable DataHub integration for governance."
    )
    enable_mfa: bool = Field(
        default=False, description="Enable Multi-Factor Authentication requirements."
    )
    enable_charts: bool = Field(default=True, description="Enable chart generation capabilities.")
    enable_narrative: bool = Field(
        default=True, description="Enable narrative generation capabilities."
    )
    metrics_mode: str = Field(
        default="full",
        description="Metrics registration mode: 'off', 'basic', or 'full'.",
    )

    # LLM / Intent Engine behaviour and credentials live in
    # voyant_project/settings.py (LLM_* / INTENT_ENGINE_ENABLED / LLM_API_KEY) —
    # the single source of truth for the AI domain. Nothing here duplicates it.

    # --------------------------------------------------------------------------
    # API & Application Limits
    # --------------------------------------------------------------------------
    api_host: str = Field(default="0.0.0.0", description="Host for the API server.")
    api_port: int = Field(default=8000, description="Port for the API server.")
    mcp_host: str = Field(
        default="0.0.0.0",
        description="Host interface for the MCP server transport.",
    )
    mcp_port: int = Field(
        default=8001,
        description="Port for the MCP server transport.",
    )
    # NOTE: The MCP server binds mcp_host:mcp_port and its tools call Datahub via
    # datahub_gms_url / the Trino client directly. There is no "MCP→Voyant API"
    # caller, so the former mcp_api_url / mcp_api_token fields were aspirational
    # config and a dead provisioned secret. They were hard-removed — do not
    # reintroduce credentials for a non-existent caller (RULES §13 one source).
    api_workers: int = Field(
        default=4, description="Number of worker processes for the API server."
    )
    max_query_rows: int = Field(
        default=10000, description="Maximum number of rows to return from a SQL query."
    )
    max_upload_size_mb: int = Field(
        default=100, description="Maximum size for file uploads in megabytes."
    )
    session_ttl_hours: int = Field(default=8, description="Maximum session lifetime in hours.")
    session_idle_minutes: int = Field(default=30, description="Session idle timeout in minutes.")
    # VOY-ARCH-LAW-00: the `default_tenant_id` setting is GONE. There is no
    # default tenant: every consumer requires a stated tenant identity and
    # refuses without one (tenant_binding.require_request_tenant /
    # scraper tenant_scope.require_tenant_id). Do not reintroduce it.
    scraper_default_engine: str = Field(
        default="playwright",
        alias="SCRAPER_DEFAULT_ENGINE",
        description="Default scraper fetch engine.",
    )
    scraper_default_timeout_seconds: int = Field(
        default=30,
        alias="SCRAPER_DEFAULT_TIMEOUT_SECONDS",
        description="Default timeout for scraper network operations (seconds).",
    )
    scraper_allow_local_hosts: bool = Field(
        default=False,
        description=(
            "Whether to allow scraping of local/internal hostnames"
            " (e.g., localhost). Use with caution."
        ),
    )
    scraper_default_ocr_language: str = Field(
        default="spa+eng",
        alias="SCRAPER_DEFAULT_OCR_LANGUAGE",
        description="Default OCR language pack.",
    )
    scraper_default_transcribe_language: str = Field(
        default="es",
        alias="SCRAPER_DEFAULT_TRANSCRIBE_LANGUAGE",
        description="Default speech transcription language.",
    )
    scraper_http_user_agent: str = Field(
        default="Mozilla/5.0 (compatible; VoyantBot/1.0)",
        alias="SCRAPER_HTTP_USER_AGENT",
        description="User-Agent header for HTTP scraper engine.",
    )
    scraper_http_accept_language: str = Field(
        default="es-EC,es;q=0.9,en;q=0.8",
        alias="SCRAPER_HTTP_ACCEPT_LANGUAGE",
        description="Accept-Language header for HTTP scraper engine.",
    )
    scraper_tls_verify: bool = Field(
        default=True,
        alias="SCRAPER_TLS_VERIFY",
        description="Verify TLS certificates for scraper HTTP clients.",
    )
    scraper_tls_trust_store: str = Field(
        default="system",
        alias="SCRAPER_TLS_TRUST_STORE",
        description="TLS trust store for scraper HTTP clients: system|certifi.",
    )
    scraper_playwright_user_agent: str = Field(
        default="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        alias="SCRAPER_PLAYWRIGHT_USER_AGENT",
        description="User-Agent used by Playwright browser context.",
    )
    scraper_playwright_locale: str = Field(
        default="es-EC",
        alias="SCRAPER_PLAYWRIGHT_LOCALE",
        description="Locale used by Playwright browser context.",
    )
    scraper_playwright_wait_until: str = Field(
        default="domcontentloaded",
        alias="SCRAPER_PLAYWRIGHT_WAIT_UNTIL",
        description="Playwright wait_until strategy: load|domcontentloaded|networkidle|commit.",
    )
    scraper_playwright_capture_json_default: bool = Field(
        default=False,
        alias="SCRAPER_PLAYWRIGHT_CAPTURE_JSON_DEFAULT",
        description="Default setting for Playwright JSON/XHR capture in the fetch tool.",
    )
    scraper_playwright_capture_max_bytes: int = Field(
        default=524288,
        alias="SCRAPER_PLAYWRIGHT_CAPTURE_MAX_BYTES",
        description="Max bytes to read from a single captured JSON response body.",
    )
    scraper_playwright_capture_max_items: int = Field(
        default=25,
        alias="SCRAPER_PLAYWRIGHT_CAPTURE_MAX_ITEMS",
        description="Max number of captured JSON responses to attach to a fetch result.",
    )
    scraper_playwright_block_resources_default: bool = Field(
        default=True,
        alias="SCRAPER_PLAYWRIGHT_BLOCK_RESOURCES_DEFAULT",
        description="Default for Playwright fetch: block images/fonts/media to speed up loads.",
    )
    scraper_playwright_settle_ms_default: int = Field(
        default=2500,
        alias="SCRAPER_PLAYWRIGHT_SETTLE_MS_DEFAULT",
        description="Time (ms) to wait after navigation for XHR/fetch requests to finish.",
    )
    scraper_max_ocr_images: int = Field(
        default=10,
        alias="SCRAPER_MAX_OCR_IMAGES",
        description="Maximum number of images to OCR per request.",
    )
    scraper_max_transcribe_media: int = Field(
        default=5,
        alias="SCRAPER_MAX_TRANSCRIBE_MEDIA",
        description="Maximum number of media files to transcribe per request.",
    )
    scraper_enable_transcribe: bool = Field(
        default=False,
        alias="SCRAPER_ENABLE_TRANSCRIBE",
        description="Enable media transcription. Disabled: endpoints return structured error.",
    )
    scraper_whisper_model_name: str = Field(
        default="base",
        alias="SCRAPER_WHISPER_MODEL_NAME",
        description="Whisper model name to load when transcription is enabled.",
    )
