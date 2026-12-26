"""Typed application configuration via pydantic-settings. Singleton access via get_settings()."""

from __future__ import annotations

import logging
import os
from functools import lru_cache
from pathlib import Path
from typing import ClassVar

# REQUIRED dependencies (requirements.txt) — imported unconditionally so a
# broken install fails at import/boot, never degrades silently (VOY-ARCH-LAW-00 §7).
import hvac
from hvac.exceptions import InvalidPath
from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from apps.core.config_ops import OperationsSettingsMixin
from apps.core.config_services import ServiceIntegrationsMixin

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


class Settings(ServiceIntegrationsMixin, OperationsSettingsMixin, BaseSettings):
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
        # Kestra basic-auth password (adopted execution engine, PKG-Kestra-adapter)
        "kestra_password",
        # Kestra -> API callback token (service-auth route, machine principal)
        "kestra_callback_token",
    }

    # --------------------------------------------------------------------------
    # Core Application Environment
    # --------------------------------------------------------------------------
    env: str = Field(default="local", description="Environment: local, staging, production")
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
                        f"allowed_hosts looks like a JSON list but is not valid JSON: {v!r}"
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


def _resolve_vault_secrets(settings: Settings) -> dict[str, str]:
    """
    Fetch all SECRET_KEYS from Vault, returning a dict of overrides.

    Vault is the single source of truth for sensitive values. Only keys that
    are empty/missing in the current Settings are fetched — explicit env var
    overrides still take precedence for local development.

    Backend-aware fail-closed contract (VOY-ARCH-LAW-00 §7):
    - secrets_backend == 'vault': Vault IS the single source of truth for every
      SECRET_KEY. A key absent from (or empty in) Vault is a masked absence —
      boot FAILS with a named error listing the key(s). Env values never stand
      in silently for a secret Vault does not provide.
    - secrets_backend != 'vault' ('k8s' / 'local' / 'env'): Vault is NOT the
      source for SECRET_KEYS — Kubernetes Secrets, docker secrets (_FILE) and
      env legitimately provide them and nothing is fetched here. The load-order
      contract of get_settings() is unchanged: a Vault value that IS present
      wins (last writer wins).

    Real Vault errors (network, permissions) surface loudly per key and are
    never reclassified as "secret not present".
    """
    if settings.secrets_backend != "vault" or not settings.secrets_vault_url:
        # k8s/local/env: Vault is not the source for SECRET_KEYS (contract
        # above) — their values legitimately come from K8s/docker-secrets/env.
        return {}

    overrides: dict[str, str] = {}
    unresolved: list[str] = []
    client = hvac.Client(
        url=settings.secrets_vault_url,
        token=settings.secrets_vault_token,
    )
    if not client.is_authenticated():
        # VOY-ARCH-LAW-00 §7.2 — the vault backend declares Vault the single
        # source of truth: an authentication failure is a BOOT FAILURE, never a
        # quiet downgrade to env values.
        raise ValueError(
            "SECURITY VIOLATION: secrets_backend='vault' but Vault "
            f"authentication failed ({settings.secrets_vault_url}) — refusing "
            "to boot on unverified secrets."
        )

    mount = settings.secrets_vault_mount_point

    for key in sorted(settings.SECRET_KEYS):
        # Vault paths match the field name directly (flat key structure)
        try:
            result = client.secrets.kv.v2.read_secret_version(
                path=key,
                mount_point=mount,
            )
            value = result["data"]["data"].get("value", "")
            if value:
                overrides[key] = value
            else:
                # The Vault entry carries no value: under the vault backend
                # that is a masked absence — never backfilled from env
                # (VOY-ARCH-LAW-00 §7). Collected, boot fails below.
                unresolved.append(key)
        except InvalidPath:
            # Key missing from Vault. Under the vault backend Vault is the
            # single source of truth: env must NOT silently stand in, so the
            # key is collected and boot fails below. The k8s/local backends
            # never reach this site — Vault is not their source (contract
            # above); when a Vault value IS present it wins (load order).
            unresolved.append(key)
        except Exception as exc:
            # A real Vault error (network, permissions) is a BOOT FAILURE
            # under the vault backend — the declared single source of truth is
            # unreadable, so no env value may stand in for this key
            # (VOY-ARCH-LAW-00 §7.2). Named per key with the cause chained.
            raise ValueError(
                f"SECURITY VIOLATION: secrets_backend='vault' but Vault could "
                f"not provide SECRET_KEY {key!r}: {exc}"
            ) from exc

    if overrides:
        logger.info("Loaded %d secrets from Vault", len(overrides))

    if unresolved:
        # Fail-closed boot (VOY-ARCH-LAW-00 §7.2 — Boot/secrets seam): Vault is
        # the declared single source of truth and these SECRET_KEYS have no
        # Vault value. Named so the operator can fix exactly these keys.
        # Raised OUTSIDE the handler above so no real Vault error can ever
        # swallow it.
        raise ValueError(
            "SECURITY VIOLATION: secrets_backend='vault' but Vault does not "
            f"provide these SECRET_KEYS (absent or empty): {', '.join(unresolved)}. "
            "Vault is the single source of truth — write every secret key there; "
            "env values never stand in silently."
        )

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
        logger.debug("Could not load ORM settings overrides (DB may not be ready): %s", exc)
    if overrides:
        settings = settings.model_copy(update=overrides)

    return settings
