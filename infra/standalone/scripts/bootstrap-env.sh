#!/usr/bin/env bash
set -euo pipefail

# =============================================================================
# Bootstrap Secrets for Voyant Standalone Stack
# =============================================================================
# Generates secrets in ./secrets/ directory ONLY.
# Secrets NEVER go in .env files. They are:
#   1. Mounted as Docker secrets at /run/secrets/ for infrastructure containers
#   2. Seeded into Vault for application containers at runtime
# =============================================================================

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
STANDALONE_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
SECRETS_DIR="$STANDALONE_DIR/secrets"

if ! command -v openssl >/dev/null 2>&1; then
  echo "openssl is required" >&2
  exit 1
fi

mkdir -p "$SECRETS_DIR"

# ---------------------------------------------------------------------------
# Non-secret compose configuration in .env (idempotent; .env is gitignored so
# this script is the tracked source of truth for these values).
# COMPOSE_PROFILES must include every profile the full 28-service stack needs:
# datahub (metadata) + streaming-jobs (CDC / windowed aggregation).
# ---------------------------------------------------------------------------
ENV_FILE="$STANDALONE_DIR/.env"
ensure_env_var() {
  local key="$1" val="$2"
  if grep -qE "^${key}=" "$ENV_FILE" 2>/dev/null; then
    # Normalize any stale value to the required one.
    sed -i '' -E "s|^${key}=.*|${key}=${val}|" "$ENV_FILE"
  else
    printf '%s=%s\n' "$key" "$val" >> "$ENV_FILE"
  fi
}
touch "$ENV_FILE"
ensure_env_var "COMPOSE_PROFILES" "datahub,streaming-jobs"
# MinIO's S3 API is TLS-only in this stack (certs mounted from secrets/tls):
# normalize the internal URL so jobs and smoke checks never fall back to
# plaintext. External endpoints are unchanged (MINIO_ENDPOINT is host:port).
ensure_env_var "MINIO_INTERNAL_URL" "https://minio:9000"
# Client transport security (app-layer mTLS/TLS against the internal CA) —
# resolved by apps/core/lib/transport.py. Normalized on every run so no stale
# value can downgrade a client to plaintext or to public-root verification.
# Kafka runs every listener as SSL with REQUIRED client certificates.
ensure_env_var "KAFKA_SECURITY_PROTOCOL" "SSL"
ensure_env_var "KAFKA_SSL_CA_CERT" "/run/secrets/internal_ca"
ensure_env_var "KAFKA_SSL_CLIENT_CERT" "/run/secrets/app_kafka_client_cert"
ensure_env_var "KAFKA_SSL_CLIENT_KEY" "/run/secrets/app_kafka_client_key"
# MinIO S3 API: TLS with server-certificate verification against the CA.
ensure_env_var "MINIO_SECURE" "true"
ensure_env_var "MINIO_CA_CERT" "/run/secrets/internal_ca"
# Milvus gRPC 19530 runs tlsMode=1 (server TLS).
ensure_env_var "MILVUS_URI" "https://voyant_milvus:19530"
ensure_env_var "MILVUS_CA_CERT" "/run/secrets/internal_ca"
ensure_env_var "MILVUS_SERVER_NAME" "voyant_milvus"
# Dataset versioning snapshot store (apps/versioning/store.py) on the shared
# artifacts volume. The store root must pre-exist (fail-closed); it lives on
# the voyant_artifacts volume mounted at /app/artifacts.
ensure_env_var "VOYANT_VERSIONING_STORE_ROOT" "/app/artifacts/versioning-store"

rand_hex() {
  openssl rand -hex 24
}

rand_b64_urlsafe() {
  openssl rand -base64 48 | tr -d '\n=' | tr '/+' 'ab' | cut -c1-64
}

write_secret() {
  local name="$1"
  local value="$2"
  local file="$SECRETS_DIR/$name"
  # Only write if file doesn't exist or is empty
  if [ ! -s "$file" ]; then
    printf '%s' "$value" > "$file"
    chmod 600 "$file"
    echo "Generated: $name"
  else
    echo "Exists:    $name"
  fi
}

# Derived secrets are refreshed on every run: their content is computed from
# the write-once password secrets, and they carry transport parameters
# (sslmode / CA paths) that must stay in sync with the generated PKI.
write_derived_secret() {
  local name="$1"
  local value="$2"
  local file="$SECRETS_DIR/$name"
  printf '%s' "$value" > "$file"
  chmod 600 "$file"
  echo "Refresh:   $name"
}

# --- Generate secrets ---
SECRET_KEY="$(rand_b64_urlsafe)"
POSTGRES_PASSWORD="$(rand_b64_urlsafe)"
REDIS_PASSWORD="$(rand_b64_urlsafe)"
MINIO_ACCESS_KEY="$(rand_hex)"
MINIO_SECRET_KEY="$(rand_b64_urlsafe)"
MINIO_ROOT_USER="$(rand_hex)"
MINIO_ROOT_PASSWORD="$(rand_b64_urlsafe)"
KEYCLOAK_CLIENT_SECRET="$(rand_b64_urlsafe)"
KEYCLOAK_ADMIN_PASSWORD="$(rand_b64_urlsafe)"
SPICEDB_GRPC_PRESHARED_KEY="$(rand_b64_urlsafe)"
DATAHUB_SECRET="$(rand_b64_urlsafe)"
MQTT_PASSWORD="$(rand_b64_urlsafe)"
# Kestra basic-auth password: >=8 chars with uppercase, lowercase and a digit.
KESTRA_PASSWORD="Kestra-$(rand_hex)-9A"
KESTRA_CALLBACK_TOKEN="$(rand_hex)-$(rand_hex)"

# Vault root token (matches VAULT_DEV_ROOT_TOKEN_ID in docker-compose.yml)
# Dev-mode only — production uses auto-unseal + AppRole/Kubernetes auth.
VAULT_TOKEN="voyant-root-token"

# --- Write secret files ---
write_secret "secret_key" "$SECRET_KEY"
write_secret "postgres_password" "$POSTGRES_PASSWORD"
write_secret "redis_password" "$REDIS_PASSWORD"
write_secret "minio_access_key" "$MINIO_ACCESS_KEY"
write_secret "minio_secret_key" "$MINIO_SECRET_KEY"
write_secret "minio_root_user" "$MINIO_ROOT_USER"
write_secret "minio_root_password" "$MINIO_ROOT_PASSWORD"
write_secret "keycloak_client_secret" "$KEYCLOAK_CLIENT_SECRET"
write_secret "keycloak_admin_password" "$KEYCLOAK_ADMIN_PASSWORD"
write_secret "spicedb_grpc_preshared_key" "$SPICEDB_GRPC_PRESHARED_KEY"
write_secret "datahub_secret" "$DATAHUB_SECRET"
write_secret "vault_token" "$VAULT_TOKEN"
write_secret "mqtt_password" "$MQTT_PASSWORD"
write_secret "kestra_password" "$KESTRA_PASSWORD"
write_secret "kestra_callback_token" "$KESTRA_CALLBACK_TOKEN"
# Integration provider credentials (VOYANT SECRET_KEYS, fail-closed in Vault).
# Local placeholder values: these external integrations are OFF locally; a real
# provider call fails loudly until the operator writes a real key here and
# re-seeds Vault. Never a claim of a working credential.
write_secret "motherduck_token" "unconfigured-local-$(rand_hex)"
write_secret "unstructured_api_key" "unconfigured-local-$(rand_hex)"
write_secret "oauth_google_client_secret" "unconfigured-local-$(rand_hex)"
write_secret "oauth_github_client_secret" "unconfigured-local-$(rand_hex)"
write_secret "oauth_microsoft_client_secret" "unconfigured-local-$(rand_hex)"
write_secret "oauth_okta_client_secret" "unconfigured-local-$(rand_hex)"
write_secret "oauth_generic_client_secret" "unconfigured-local-$(rand_hex)"
write_secret "groq_api_key" "unconfigured-local-$(rand_hex)"
write_secret "openai_api_key" "unconfigured-local-$(rand_hex)"

# Device bearer tokens for the MQTT -> HTTP ingest bridge ({external_id: token}).
# Starts empty (fail closed); provision device tokens here before sensors publish.
write_secret "mqtt_bridge_device_tokens" "{}"

# --- Write composite connection URLs (derived; refreshed every run) ---
# Values are re-read from the persisted write-once secrets so regenerated
# URLs always match them, even across bootstrap runs. Both URLs carry the
# transport policy: TLS is mandatory and the server certificate is verified
# against the internal CA mounted at /run/secrets/internal_ca.
POSTGRES_PASSWORD="$(cat "$SECRETS_DIR/postgres_password")"
REDIS_PASSWORD="$(cat "$SECRETS_DIR/redis_password")"
write_derived_secret "database_url" "postgresql://voyant:${POSTGRES_PASSWORD}@voyant_postgres:5432/voyant?sslmode=verify-full&sslrootcert=/run/secrets/internal_ca"
write_derived_secret "redis_url" "rediss://:${REDIS_PASSWORD}@voyant_redis:6379/0?ssl_ca_certs=/run/secrets/internal_ca&ssl_cert_reqs=required"

# Elasticsearch bootstrap password for the "elastic" user on the TLS-enabled
# node (consumed when the .security index is first created).
write_secret "elasticsearch_password" "$(rand_b64_urlsafe)"

# --- Internal TLS PKI (CA, server certs, client keystores) ---
"$SCRIPT_DIR/gen-internal-tls.sh"

# --- Trino catalog (derived) ---
# Trino 434 has no secret providers: the connection password must be in the
# catalog properties file itself. The tracked template in
# config/trino/catalog/postgresql.properties carries no password; the
# runtime file with the password is materialized here and mounted over the
# template at /etc/trino/catalog/postgresql.properties.
{
  cat "$STANDALONE_DIR/config/trino/catalog/postgresql.properties"
  printf 'connection-password=%s\n' "$POSTGRES_PASSWORD"
} > "$SECRETS_DIR/trino-postgresql.properties"
chmod 600 "$SECRETS_DIR/trino-postgresql.properties"
echo "Refresh:   trino-postgresql.properties"

# Iceberg lakehouse catalog: metadata in the dedicated 'lakehouse' Postgres DB,
# data files in the MinIO 'warehouse' bucket. Materialize credentials here.
{
  cat "$STANDALONE_DIR/config/trino/catalog/iceberg.properties"
  printf 'iceberg.jdbc-catalog.connection-password=%s\n' "$POSTGRES_PASSWORD"
  printf 's3.aws-access-key=%s\n' "$MINIO_ACCESS_KEY"
  printf 's3.aws-secret-key=%s\n' "$MINIO_SECRET_KEY"
} > "$SECRETS_DIR/trino-iceberg.properties"
chmod 600 "$SECRETS_DIR/trino-iceberg.properties"
echo "Refresh:   trino-iceberg.properties"

echo ""
echo "Secrets generated in $SECRETS_DIR"
echo "NO secrets written to .env files."
echo ""
echo "Next steps:"
echo "  docker compose up -d"
echo "  docker compose exec voyant_vault sh /vault/scripts/seed-vault.sh  # seed Vault with secrets"
