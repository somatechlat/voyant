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
export VOYANT_MCP_API_TOKEN_FILE="$SECRETS_DIR/mcp_api_token"
export VOYANT_SPICEDB_GRPC_PRESHARED_KEY_FILE="$SECRETS_DIR/spicedb_grpc_preshared_key"
export VOYANT_SECRETS_VAULT_TOKEN_FILE="$SECRETS_DIR/vault_token"

for var in $(compgen -v | grep '_FILE$'); do
  f="${!var}"
  if [ ! -f "$f" ]; then
    echo "FATAL: $var points at missing secret file: $f" >&2
    exit 1
  fi
done

# The stored URLs use Docker-internal hostnames. On the host, the same real
# credentials are reachable via the published ports (45432/45379). Translate
# after resolution by exporting the resolved values with host endpoints.
_db_url="$(cat "$DATABASE_URL_FILE")"
_db_url="${_db_url//voyant_postgres:5432/localhost:45432}"
export DATABASE_URL="$_db_url"
export VOYANT_DATABASE_URL="$_db_url"

_redis_url="$(cat "$REDIS_URL_FILE")"
_redis_url="${_redis_url//voyant_redis:6379/localhost:45379}"
export REDIS_URL="$_redis_url"
export VOYANT_REDIS_URL="$_redis_url"

exec "$@"
