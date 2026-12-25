#!/usr/bin/env bash
# =============================================================================
# Host-side secrets loader.
#
# The Docker stack mounts secrets from infra/standalone/secrets/ and points the
# application at them via *_FILE environment variables (see the `environment:`
# block in infra/standalone/docker-compose.yml). apps.core.config's
# _resolve_docker_secrets() then materialises the real variables at import.
#
# Host-side tooling (manage.py, pytest outside conftest, the CLI) must use the
# SAME secret material through the SAME resolution path. This wrapper exports
# the identical *_FILE contract, pointing at the generated secret files, and
# execs the given command.
#
# Usage:
#   scripts/host-secrets.sh .venv/bin/python manage.py check
#   scripts/host-secrets.sh .venv/bin/python -m pytest tests/unit -q
#
# There is no fallback: if the secrets directory is missing, this fails loudly.
# Generate secrets with: infra/standalone/scripts/bootstrap-env.sh
# =============================================================================
set -euo pipefail

SECRETS_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../infra/standalone/secrets" && pwd)"
REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

if [ ! -d "$SECRETS_DIR" ]; then
  echo "FATAL: $SECRETS_DIR does not exist." >&2
  echo "Run infra/standalone/scripts/bootstrap-env.sh to generate secrets." >&2
  exit 1
fi

# Mirror the compose *_FILE contract exactly (base names match the pydantic
# field aliases in apps/core/config.py).
export VOYANT_SECRET_KEY_FILE="$SECRETS_DIR/secret_key"
export DATABASE_URL_FILE="$SECRETS_DIR/database_url"
export REDIS_URL_FILE="$SECRETS_DIR/redis_url"
export MINIO_ACCESS_KEY_FILE="$SECRETS_DIR/minio_access_key"
export MINIO_SECRET_KEY_FILE="$SECRETS_DIR/minio_secret_key"
export KEYCLOAK_CLIENT_SECRET_FILE="$SECRETS_DIR/keycloak_client_secret"
export VOYANT_SPICEDB_GRPC_PRESHARED_KEY_FILE="$SECRETS_DIR/spicedb_grpc_preshared_key"
export VOYANT_SECRETS_VAULT_TOKEN_FILE="$SECRETS_DIR/vault_token"
# Adopted execution engine (PKG-Kestra-adapter). Kestra is published on
# 127.0.0.1:45410 only; the password comes from the same docker secret.
export KESTRA_URL="${KESTRA_URL:-http://127.0.0.1:45410}"
export KESTRA_USER="${KESTRA_USER:-kestra@voyant.local}"
export KESTRA_PASSWORD_FILE="$SECRETS_DIR/kestra_password"

for var in $(compgen -v | grep '_FILE$'); do
  f="${!var}"
  if [ ! -f "$f" ]; then
    echo "FATAL: $var points at missing secret file: $f" >&2
    exit 1
  fi
done

# The stored URLs use Docker-internal hostnames. On the host, the same real
# credentials are reachable via the published ports (45432/45379). Translate
# after resolution by exporting the resolved values with host endpoints —
# including the CA path in ?sslrootcert= so host-side connections verify the
# Postgres server certificate against the internal CA exactly as in-container
# (server cert is SAN'd for localhost too). No transport downgrade on the host.
_db_url="$(cat "$DATABASE_URL_FILE")"
_db_url="${_db_url//voyant_postgres:5432/localhost:45432}"
_db_url="${_db_url//\/run\/secrets\/internal_ca/$SECRETS_DIR/tls/ca/ca.crt}"
export DATABASE_URL="$_db_url"
export VOYANT_DATABASE_URL="$_db_url"

_redis_url="$(cat "$REDIS_URL_FILE")"
_redis_url="${_redis_url//voyant_redis:6379/localhost:45379}"
export REDIS_URL="$_redis_url"
export VOYANT_REDIS_URL="$_redis_url"

# Verified-transport config — same trust anchor as in-container (GDPR/LOPDP).
# pytest-env's DATABASE_URL (pyproject.toml) carries no transport params and is
# active when voyant_project.settings is first imported, so the explicit
# security env is what resolves the connection to sslmode=verify-full against
# the internal CA. SpiceDB gRPC is TLS-only in the stack; wire the client too.
_ca_cert="$SECRETS_DIR/tls/ca/ca.crt"
if [ ! -f "$_ca_cert" ]; then
  echo "FATAL: internal CA bundle missing: $_ca_cert" >&2
  echo "Run infra/standalone/gen-internal-tls.sh to generate TLS material." >&2
  exit 1
fi
export VOYANT_SECURITY_DATABASE_SSL_REQUIRE="true"
export VOYANT_SECURITY_DATABASE_SSL_ROOT_CERT="$_ca_cert"
export VOYANT_SPICEDB_TLS="true"
export VOYANT_SPICEDB_CA_CERT="$_ca_cert"
# Kafka mTLS + MinIO/Milvus TLS — same material and endpoints as the compose
# stack (published host ports), verified against the internal CA.
export KAFKA_SECURITY_PROTOCOL="SSL"
export KAFKA_SSL_CA_CERT="$_ca_cert"
export KAFKA_SSL_CLIENT_CERT="$SECRETS_DIR/tls/app-kafka/client.crt"
export KAFKA_SSL_CLIENT_KEY="$SECRETS_DIR/tls/app-kafka/client.key"
export MINIO_SECURE="true"
export MINIO_CA_CERT="$_ca_cert"
export MINIO_ENDPOINT="localhost:45900"
export MILVUS_URI="https://localhost:19530"
export MILVUS_CA_CERT="$_ca_cert"
export MILVUS_SERVER_NAME="localhost"
# Dataset versioning snapshot store (apps/versioning/store.py). The store root
# is created explicitly here — the operator entry point — because the store
# itself never creates its root implicitly (fail-closed).
export VOYANT_VERSIONING_STORE_ROOT="$REPO_ROOT/artifacts/versioning-store"
mkdir -p "$VOYANT_VERSIONING_STORE_ROOT"

exec "$@"
