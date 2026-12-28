"""External service-integration settings for :class:`apps.core.config.Settings`.

Field declarations moved byte-verbatim out of ``apps/core/config.py`` (650-line
gate) into a mixin class; ``Settings`` composes it. No behavior change: these
are plain pydantic fields consumed exactly as before (env aliases included).
"""

from __future__ import annotations

from pydantic import Field


class ServiceIntegrationsMixin:
    """Service-integration field group (Kafka, MinIO, Trino, Milvus, ...)."""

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
    kestra_url: str = Field(
        default="",
        alias="KESTRA_URL",
        description=(
            "Internal base URL of the adopted Kestra execution engine "
            "(e.g. http://voyant_kestra:8080). Internal callers only; agents "
            "never hold Kestra credentials."
        ),
    )
    kestra_user: str = Field(
        default="",
        alias="KESTRA_USER",
        description="Kestra basic-auth username (must be an email address).",
    )
    kestra_password: str = Field(
        default="",
        alias="KESTRA_PASSWORD",
        description="Kestra basic-auth password. SECRET (Vault in deployed mode).",
    )
    kestra_tenant: str = Field(
        default="main",
        alias="KESTRA_TENANT",
        description=("Kestra tenant path segment. Open-source Kestra runs one tenant: 'main'."),
    )
    kestra_callback_url: str = Field(
        default="http://voyant-api:8000",
        alias="KESTRA_CALLBACK_URL",
        description=(
            "Base URL that Kestra task flows use to call back into the Voyant API "
            "(the stack alias for the API container)."
        ),
    )
    kestra_callback_token: str = Field(
        default="",
        alias="VOYANT_KESTRA_CALLBACK_TOKEN",
        description=(
            "Shared secret Kestra task flows present as Bearer token when they call "
            "back into the Voyant API service route. SECRET (Vault in deployed mode)."
        ),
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
    trino_host: str = Field(default="", description="Hostname for the Trino SQL query engine.")
    trino_port: int = Field(default=45090, description="Port for Trino.")
    trino_user: str = Field(default="", description="Username for Trino.")
    trino_catalog: str = Field(default="postgresql", description="Default Trino catalog to query.")
    trino_schema: str = Field(default="public", description="Default Trino schema to query.")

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

    r_engine_host: str = Field(default="", description="Hostname for the R-Engine (pyRserve).")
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
