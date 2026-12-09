#!/usr/bin/env bash
# =============================================================================
# VOYANT Ops — Common utilities (colors, logging, compose/vault helpers)
# =============================================================================
# Sourced by scripts/ops/voyant.sh. The caller must set VOYANT_ROOT, INFRA_DIR,
# COMPOSE_FILE, ENV_FILE, SECRETS_DIR, BACKUP_DIR, VAULT_ADDR and
# VAULT_TOKEN_FILE before sourcing this module.
# shellcheck shell=bash

# Colors
RED='\033[0;31m'; GREEN='\033[0;32m'; YELLOW='\033[1;33m'; BLUE='\033[0;34m'; NC='\033[0m'

log()  { echo -e "${GREEN}[voyant]${NC} $*"; }
warn() { echo -e "${YELLOW}[warn]${NC} $*"; }
err()  { echo -e "${RED}[error]${NC} $*" >&2; }
die()  { err "$*"; exit 1; }

compose() {
  docker compose -f "$COMPOSE_FILE" --env-file "$ENV_FILE" "$@"
}

wait_healthy() {
  local name="$1" timeout="${2:-120}"
  local deadline=$((SECONDS + timeout))
  while (( SECONDS < deadline )); do
    local status
    status=$(docker inspect --format '{{.State.Health.Status}}' "$name" 2>/dev/null || echo "missing")
    if [[ "$status" == "healthy" ]]; then return 0; fi
    if [[ "$status" == "missing" ]]; then return 1; fi
    sleep 3
  done
  return 1
}

check_port() {
  local host="${1:-localhost}" port="$2" timeout="${3:-5}"
  timeout "$timeout" bash -c "echo >/dev/tcp/$host/$port" 2>/dev/null
}
