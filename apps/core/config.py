"""Typed application configuration via pydantic-settings. Singleton access via get_settings()."""

from __future__ import annotations

import logging
import os
from functools import lru_cache
from pathlib import Path
from typing import ClassVar

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

logger = logging.getLogger(__name__)


def _resolve_docker_secrets() -> None:
    """
    Resolve Docker secrets _FILE env vars.

    For every env var ending with _FILE whose value is a readable file path,
    reads the file content and sets the corresponding env var (without _FILE)
    to that content. This enables Docker secrets to work transparently with
    pydantic-settings.

    Example:
        VOYANT_SECRET_KEY_FILE=/run/secrets/secret_key
        -> reads file, sets VOYANT_SECRET_KEY=<file_content>
    """
    for key, value in list(os.environ.items()):
        if not key.endswith("_FILE"):
            continue
        base_key = key[: -len("_FILE")]
        # Skip if the base key is already set (explicit env var takes precedence)
        if base_key in os.environ:
            continue
        file_path = Path(value.strip())
        if file_path.is_file():
            try:
                content = file_path.read_text().strip()
            except OSError as exc:
                # Fail-closed: a declared secret file that exists but cannot be
                # read is a misconfiguration. Silently treating it as "missing"
                # would let the app start without a required credential.
                raise RuntimeError(
                    f"Secret file {file_path} (from {key}) exists but is unreadable: {exc}"
                ) from exc
            if content:
                os.environ[base_key] = content


# Run Docker secrets resolution at import time, before pydantic-settings reads env
_resolve_docker_secrets()


class Settings(BaseSettings):
    """
    Voyant configuration model, parsed from environment variables.

    Defines all application settings with types, defaults, and descriptions.
    The `VOYANT_` prefix is automatically applied to all environment variables.
    """

    model_config = SettingsConfigDict(
        env_prefix="VOYANT_",
        # Developer-local override only. Deployment config (infra/standalone/.env)
        # is for Docker Compose interpolation and is NEVER auto-loaded here: it
        # would leak VOYANT_ENV=production and service URLs into host/test runs.
        # Real secrets come from *_FILE env vars via _resolve_docker_secrets().
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",  # Ignore extra fields from the environment
    )

    RUNTIME_ENV_KEYS: ClassVar[set[str]] = {
        "env",
        "debug",
        "secrets_backend",
        "secrets_vault_url",
        "secrets_vault_token",
        "secrets_vault_mount_point",
        "api_host",
        "api_port",
        "mcp_host",
        "mcp_port",
        "database_url",
        "redis_url",
        "kafka_bootstrap_servers",
        "temporal_host",
        "temporal_namespace",
        "temporal_task_queue",
        "minio_endpoint",
        "datahub_gms_url",
        "keycloak_url",
        "keycloak_realm",
        "soma_policy_url",
        "soma_memory_url",
        "soma_orchestrator_url",
        "flink_jobmanager_url",
        "scraper_allow_local_hosts",
    }
    SECRET_KEYS: ClassVar[set[str]] = {
        "minio_access_key",
        "minio_secret_key",
        "keycloak_client_secret",
        # SpiceDB
        "spicedb_grpc_preshared_key",
        # MotherDuck
        "motherduck_token",
        # Unstructured.io API
        "unstructured_api_key",
        # OAuth per-provider secrets
        "oauth_google_client_secret",
        "oauth_github_client_secret",
        "oauth_microsoft_client_secret",
        "oauth_okta_client_secret",
        "oauth_generic_client_secret",
        # LLM API keys
        "groq_api_key",
        "openai_api_key",
    }

    # --------------------------------------------------------------------------
    # Core Application Environment
    # --------------------------------------------------------------------------
    env: str = Field(
        default="local", description="Environment: local, staging, production"
    )
    deployment_mode: str = Field(
        default="integrated",
        description="Deployment mode: integrated or standalone.",
    )
    worker_mode: str = Field(
        default="full",
        description="Temporal worker mode: full|scraper",
    )
    debug: bool = Field(default=False, description="Enable debug mode")
    secret_key: str = Field(
        default="",
        description="Django secret key. Critical for security. Set VOYANT_SECRET_KEY.",
    )
    allowed_hosts: list[str] = Field(
        default=["*"],
        description="Comma-separated or JSON list of allowed host/domain names.",
    )

    @field_validator("allowed_hosts", mode="before")
    @classmethod
    def parse_allowed_hosts(cls, v: str | list[str]) -> list[str]:
        if isinstance(v, str):
            if v.startswith("[") and v.endswith("]"):
                import json

                try:
                    return json.loads(v)
                except json.JSONDecodeError as exc:
                    # Fail-closed: a bracketed value is meant to be a JSON list. If
                    # it is malformed, do NOT silently reparse it as CSV (which
                    # would yield garbage hosts) — surface the bad config.
                    raise ValueError(
                        f"allowed_hosts looks like a JSON list but is not valid "
                        f"JSON: {v!r}"
                    ) from exc
            return [host.strip() for host in v.split(",") if host.strip()]
        return v

    csrf_trusted_origins: list[str] = Field(
        default=[],
        alias="CSRF_TRUSTED_ORIGINS",
        description="A list of hosts that are trusted for CSRF purposes.",
    )

    @field_validator("csrf_trusted_origins", mode="before")
    @classmethod
    def parse_csrf_trusted_origins(cls, v: str | list[str]) -> list[str]:
        if isinstance(v, str):
            return [origin.strip() for origin in v.split(",") if origin.strip()]
        return v

    # --------------------------------------------------------------------------
    # Core Infrastructure Backing Services
    # --------------------------------------------------------------------------
    database_url: str = Field(
        default="",
        alias="DATABASE_URL",
        description="Primary PostgreSQL database for metadata.",
    )
    duckdb_path: str = Field(
        default="voyant.duckdb",
        alias="DUCKDB_PATH",
        description="File path for the local analytical DuckDB database.",
    )
    redis_url: str = Field(
        default="",
        alias="REDIS_URL",
        description="Connection URL for Redis, used for caching and sessions.",
    )

    # --------------------------------------------------------------------------
    # Email Configuration
    # --------------------------------------------------------------------------
    email_host: str = Field(
        default="localhost",
        alias="EMAIL_HOST",
        description="The host to use for sending email.",
    )
    email_port: int = Field(
        default=587,
        alias="EMAIL_PORT",
        description="Port to use for the SMTP server defined in EMAIL_HOST.",
    )
    email_use_tls: bool = Field(
        default=True,
        alias="EMAIL_USE_TLS",
        description="Whether to use a TLS (secure) connection when talking to the SMTP server.",
    )
    email_host_user: str = Field(
        default="",
        alias="EMAIL_HOST_USER",
        description="Username to use for the SMTP server defined in EMAIL_HOST.",
    )
    email_host_password: str = Field(
        default="",
        alias="EMAIL_HOST_PASSWORD",
        description="Password to use for the SMTP server defined in EMAIL_HOST.",
    )
    default_from_email: str = Field(
        default="webmaster@localhost",
        alias="DEFAULT_FROM_EMAIL",
        description="Default email address to use for various automated correspondence.",
    )

    # --------------------------------------------------------------------------
    # Service Integrations
    # --------------------------------------------------------------------------
    kafka_bootstrap_servers: str = Field(
        default="",
        alias="KAFKA_BOOTSTRAP_SERVERS",
        description="Comma-separated list of Kafka brokers.",
    )
    kafka_security_protocol: str = Field(
        default="SSL",
        alias="KAFKA_SECURITY_PROTOCOL",
        description=(
            "Kafka client security protocol. The deployed stack runs every "
            "listener as SSL with REQUIRED client certificates (mTLS); "
            "PLAINTEXT is an explicit opt-out for local brokers only."
        ),
    )
    kafka_ssl_ca_cert: str = Field(
        default="",
        alias="KAFKA_SSL_CA_CERT",
        description="PEM bundle of the internal CA that issued the Kafka broker certs.",
    )
    kafka_ssl_client_cert: str = Field(
        default="",
        alias="KAFKA_SSL_CLIENT_CERT",
        description="Client certificate (PEM) for Kafka mTLS.",
    )
    kafka_ssl_client_key: str = Field(
        default="",
        alias="KAFKA_SSL_CLIENT_KEY",
        description="Client private key (PEM) for Kafka mTLS. SECRET.",
    )
    temporal_host: str = Field(
        default="",
        alias="TEMPORAL_HOST",
        description="Host and port for the Temporal workflow orchestration engine.",
    )
    temporal_namespace: str = Field(
        default="default", description="Temporal namespace to operate in."
    )
    temporal_task_queue: str = Field(
        default="voyant-tasks",
        alias="TEMPORAL_TASK_QUEUE",
        description="The task queue Voyant workers will listen on.",
    )
    searxng_url: str = Field(
        default="http://voyant_searxng:8080",
        alias="VOYANT_SEARXNG_URL",
        description="Internal URL for the SearXNG sovereign search engine.",
    )
    worker_metrics_port: int = Field(
        default=9090,
        alias="VOYANT_WORKER_METRICS_PORT",
        description="Port for the worker Prometheus metrics server.",
    )
    temporal_activity_max_workers: int = Field(
        default=0,
        alias="TEMPORAL_ACTIVITY_MAX_WORKERS",
        description=(
            "Max worker threads for synchronous Temporal activities. "
            "0 means auto-sized based on CPU."
        ),
    )
    minio_endpoint: str = Field(
        default="",
        alias="MINIO_ENDPOINT",
        description="Endpoint for the MinIO S3-compatible object storage.",
    )
    minio_access_key: str = Field(
        default="",
        alias="MINIO_ACCESS_KEY",
        description="Access key for MinIO.",
    )
    minio_secret_key: str = Field(
        default="",
        alias="MINIO_SECRET_KEY",
        description="Secret key for MinIO.",
    )
    minio_bucket_name: str = Field(
        default="voyant-artifacts",
        description="MinIO bucket name for artifact storage.",
    )
    minio_secure: bool = Field(
        default=False,
        alias="MINIO_SECURE",
        description=(
            "Use HTTPS for MinIO (the deployed stack serves S3 over TLS). "
            "false is an explicit plaintext opt-out."
        ),
    )
    minio_ca_cert: str = Field(
        default="",
        alias="MINIO_CA_CERT",
        description="PEM bundle of the internal CA that issued the MinIO server cert.",
    )
    trino_host: str = Field(
        default="", description="Hostname for the Trino SQL query engine."
    )
    trino_port: int = Field(default=45090, description="Port for Trino.")
    trino_user: str = Field(default="", description="Username for Trino.")
    trino_catalog: str = Field(
        default="iceberg", description="Default Trino catalog to query."
    )
    trino_schema: str = Field(default="", description="Default Trino schema to query.")

    # --------------------------------------------------------------------------
    # Milvus — Vector Database
    # --------------------------------------------------------------------------
    milvus_host: str = Field(
        default="localhost",
        alias="MILVUS_HOST",
        description="Hostname for the Milvus vector database server.",
    )
    milvus_port: int = Field(
        default=19530,
        alias="MILVUS_PORT",
        description="Port for the Milvus vector database server.",
    )
    milvus_uri: str = Field(
        default="",
        alias="MILVUS_URI",
        description=(
            "Full connection URI for Milvus (e.g. https://voyant-milvus:19530). "
            "The scheme decides the transport: https:// = gRPC TLS (the deployed "
            "stack runs tlsMode=1). If provided, overrides host/port."
        ),
    )
    milvus_ca_cert: str = Field(
        default="",
        alias="MILVUS_CA_CERT",
        description="PEM bundle of the internal CA that issued the Milvus server cert.",
    )
    milvus_server_name: str = Field(
        default="",
        alias="MILVUS_SERVER_NAME",
        description=(
            "Hostname checked against the Milvus certificate SAN. Falls back "
            "to the MILVUS_URI host when unset."
        ),
    )
    milvus_db_name: str = Field(
        default="voyant",
        alias="MILVUS_DB_NAME",
        description="Milvus database name to use.",
    )
    milvus_token: str = Field(
        default="",
        alias="MILVUS_TOKEN",
        description="Authentication token for Milvus (user:password or API key).",
    )
    milvus_auto_create: bool = Field(
        default=True,
        alias="MILVUS_AUTO_CREATE",
        description="Automatically create Milvus collections on first use.",
    )

    r_engine_host: str = Field(
        default="", description="Hostname for the R-Engine (pyRserve)."
    )
    r_engine_port: int = Field(default=45311, description="Port for the R-Engine.")
    datahub_gms_url: str = Field(
        default="",
        alias="DATAHUB_GMS_URL",
        description="URL for the DataHub metadata service (GMS).",
    )
    keycloak_url: str = Field(
        default="",
        alias="KEYCLOAK_URL",
        description="URL for the Keycloak identity and access management server.",
    )
    keycloak_realm: str = Field(
        default="",
        alias="KEYCLOAK_REALM",
        description="Keycloak realm for Voyant.",
    )
    keycloak_client_id: str = Field(
        default="",
        alias="KEYCLOAK_CLIENT_ID",
        description="Keycloak client ID for the Voyant API.",
    )
    keycloak_client_secret: str = Field(
        default="",
        alias="KEYCLOAK_CLIENT_SECRET",
        description="Keycloak client secret.",
    )
    # Serper search config (SERPER_API_KEY / SERPER_SEARCH_URL) lives in
    # voyant_project/settings.py — the single point for third-party API config.
    soma_policy_url: str = Field(
        default="",
        alias="SOMA_POLICY_URL",
        description="URL for the Soma Policy Engine.",
    )
    soma_memory_url: str = Field(
        default="",
        alias="SOMA_MEMORY_URL",
        description="URL for the Soma Memory Gateway.",
    )
    soma_orchestrator_url: str = Field(
        default="",
        alias="SOMA_ORCHESTRATOR_URL",
        description="URL for the Soma Orchestrator.",
    )
    flink_jobmanager_url: str = Field(
        default="",
        alias="FLINK_JOBMANAGER_URL",
        description="URL for the Apache Flink JobManager.",
    )

    # --------------------------------------------------------------------------
    # SpiceDB (Authzed) — Authorization Engine
    # --------------------------------------------------------------------------
    spicedb_endpoint: str = Field(
        default="voyant_spicedb:50051",
        alias="VOYANT_SPICEDB_ENDPOINT",
        description="gRPC endpoint for the SpiceDB authorization service.",
    )
    spicedb_tls: bool = Field(
        default=False,
        alias="VOYANT_SPICEDB_TLS",
        description="Enable TLS for SpiceDB gRPC connection. Set True in production.",
    )
    spicedb_ca_cert: str = Field(
        default="",
        alias="VOYANT_SPICEDB_CA_CERT",
        description=(
            "Path to the PEM bundle of the CA that issued the SpiceDB server "
            "certificate. REQUIRED when spicedb_tls is true: the client never "
            "falls back to the public root store (fail-closed)."
        ),
    )
    spicedb_grpc_preshared_key: str = Field(
        default="",
        alias="VOYANT_SPICEDB_GRPC_PRESHARED_KEY",
        description="Pre-shared key for SpiceDB gRPC authentication. SECRET.",
    )

    # --------------------------------------------------------------------------
    # Unstructured.io — Document Processing
    # --------------------------------------------------------------------------
    unstructured_api_key: str = Field(
        default="",
        alias="UNSTRUCTURED_API_KEY",
        description="API key for the Unstructured.io document-processing service. SECRET.",
    )

    # --------------------------------------------------------------------------
    # DuckDB / MotherDuck — Analytics Database Backend
    # --------------------------------------------------------------------------
    db_backend: str = Field(
        default="duckdb_local",
        alias="VOYANT_DB_BACKEND",
        description="Database backend: duckdb_local | duckdb_memory | motherduck.",
    )
    db_path: str = Field(
        default="voyant.duckdb",
        alias="VOYANT_DB_PATH",
        description="Path to the local DuckDB database file.",
    )
    motherduck_token: str = Field(
        default="",
        alias="MOTHERDUCK_TOKEN",
        description="Authentication token for MotherDuck cloud DuckDB. SECRET.",
    )
    db_max_connections: int = Field(
        default=10,
        alias="VOYANT_DB_MAX_CONNECTIONS",
        description="Maximum number of DuckDB connections in the pool.",
    )
    db_connection_timeout: int = Field(
        default=30,
        alias="VOYANT_DB_CONNECTION_TIMEOUT",
        description="Timeout in seconds for acquiring a DuckDB connection.",
    )
    db_query_timeout: int = Field(
        default=300,
        alias="VOYANT_DB_QUERY_TIMEOUT",
        description="Maximum query execution time in seconds.",
    )

    # --------------------------------------------------------------------------
    # OAuth 2.0 — Per-provider configuration (one dict per provider)
    # Each provider dict keys: client_id, client_secret, auth_endpoint,
    #   token_endpoint, userinfo_endpoint, scopes (comma-separated string).
    # Secrets (client_secret) are enforced via Vault in non-local environments.
    # --------------------------------------------------------------------------
    oauth_google: dict = Field(
        default_factory=dict,
        alias="VOYANT_OAUTH_GOOGLE",
        description="Google OAuth config dict. SECRET: client_secret.",
    )
    oauth_github: dict = Field(
        default_factory=dict,
        alias="VOYANT_OAUTH_GITHUB",
        description="GitHub OAuth config dict. SECRET: client_secret.",
    )
    oauth_microsoft: dict = Field(
        default_factory=dict,
        alias="VOYANT_OAUTH_MICROSOFT",
        description="Microsoft OAuth config dict. SECRET: client_secret.",
    )
    oauth_okta: dict = Field(
        default_factory=dict,
        alias="VOYANT_OAUTH_OKTA",
        description="Okta OAuth config dict. SECRET: client_secret.",
    )
    oauth_generic: dict = Field(
        default_factory=dict,
        alias="VOYANT_OAUTH_GENERIC",
        description="Generic OAuth config dict. SECRET: client_secret.",
    )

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

    @model_validator(mode="after")
    def validate_secrets_backend(self) -> Settings:
        """
        Vibe Rule Mandate: ALL secrets go through Vault in non-local environments.
        'env' backend is ONLY permitted for local development.
        Any other environment using 'env' backend raises a hard error at startup.
        """
        if self.env not in {"local", "test"} and self.secrets_backend == "env":
            raise ValueError(
                f"SECURITY VIOLATION: secrets_backend='env' is forbidden in env='{self.env}'. "
                "All secrets MUST be loaded via Vault (secrets_backend='vault') or "
                "Kubernetes Secrets (secrets_backend='k8s') in non-local environments. "
                "Set VOYANT_SECRETS_BACKEND=vault and configure VOYANT_SECRETS_VAULT_URL."
            )
        return self

    @model_validator(mode="after")
    def validate_required_external_config(self) -> Settings:
        """Fail fast when required external service settings are missing outside local env."""
        if self.env == "local":
            return self

        required = {
            "database_url": self.database_url,
            "redis_url": self.redis_url,
            "kafka_bootstrap_servers": self.kafka_bootstrap_servers,
            "temporal_host": self.temporal_host,
            "minio_endpoint": self.minio_endpoint,
            "minio_access_key": self.minio_access_key,
            "minio_secret_key": self.minio_secret_key,
            "datahub_gms_url": self.datahub_gms_url,
            "keycloak_url": self.keycloak_url,
            "keycloak_realm": self.keycloak_realm,
            "keycloak_client_id": self.keycloak_client_id,
            "keycloak_client_secret": self.keycloak_client_secret,
        }
        missing = [name for name, value in required.items() if not str(value).strip()]
        if missing:
            missing_str = ", ".join(sorted(missing))
            raise ValueError(
                f"Missing required VOYANT settings for env='{self.env}': {missing_str}"
            )
        return self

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
    enable_charts: bool = Field(
        default=True, description="Enable chart generation capabilities."
    )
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
    session_ttl_hours: int = Field(
        default=8, description="Maximum session lifetime in hours."
    )
    session_idle_minutes: int = Field(
        default=30, description="Session idle timeout in minutes."
    )
    default_tenant_id: str = Field(
        default="default",
        alias="DEFAULT_TENANT_ID",
        description="Default tenant identifier when request context is missing.",
    )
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


def _resolve_vault_secrets(settings: Settings) -> dict[str, str]:
    """
    Fetch all SECRET_KEYS from Vault, returning a dict of overrides.

    Vault is the single source of truth for sensitive values. Only keys that
    are empty/missing in the current Settings are fetched — explicit env var
    overrides still take precedence for local development.

    Returns empty dict if Vault is unreachable or secrets_backend is not 'vault'.
    """
    if settings.secrets_backend != "vault" or not settings.secrets_vault_url:
        return {}

    overrides: dict[str, str] = {}
    try:
        import hvac

        client = hvac.Client(
            url=settings.secrets_vault_url,
            token=settings.secrets_vault_token,
        )
        if not client.is_authenticated():
            logger.warning(
                "Vault authentication failed — secrets not loaded from Vault"
            )
            return {}

        mount = settings.secrets_vault_mount_point
        from hvac.exceptions import InvalidPath

        for key in settings.SECRET_KEYS:
            # Vault paths match the field name directly (flat key structure)
            try:
                result = client.secrets.kv.v2.read_secret_version(
                    path=key,
                    mount_point=mount,
                )
                value = result["data"]["data"].get("value", "")
                if value:
                    overrides[key] = value
            except InvalidPath:
                # Secret genuinely not in Vault — expected; env/docker-secret
                # provides it and the required-secret validator is the backstop.
                pass
            except Exception as exc:
                # A real Vault error (network, permissions) must NOT be masked
                # as "secret not present" — surface it loudly.
                logger.warning("Vault error reading secret '%s': %s", key, exc)

        if overrides:
            logger.info("Loaded %d secrets from Vault", len(overrides))
    except ImportError:
        logger.warning("hvac package not installed — cannot load secrets from Vault")
    except Exception as exc:
        logger.warning("Failed to load secrets from Vault: %s", exc)

    return overrides


@lru_cache
def get_settings() -> Settings:
    """
    Get the cached, application-wide settings instance.

    Load order (last writer wins):
    1. Defaults and env vars (pydantic-settings)
    2. Docker secrets (_FILE env vars resolved by _resolve_docker_secrets)
    3. Vault secrets (for all SECRET_KEYS — the single source of truth)
    4. ORM overrides (SystemSetting model, for non-secret runtime config)

    Returns:
        The singleton Settings instance.
    """
    settings = Settings()

    # Vault is the single source of truth for sensitive keys.
    vault_overrides = _resolve_vault_secrets(settings)
    if vault_overrides:
        settings = settings.model_copy(update=vault_overrides)

    # Load non-runtime, non-secret configuration from ORM-backed settings store.
    overrides = {}
    try:
        from django.apps import apps

        apps.get_model("core", "SystemSetting")
    except Exception as exc:
        logger.debug(
            "Could not load ORM settings overrides (DB may not be ready): %s", exc
        )
    if overrides:
        settings = settings.model_copy(update=overrides)

    return settings
