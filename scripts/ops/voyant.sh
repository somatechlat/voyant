#!/usr/bin/env bash
# =============================================================================
# VOYANT v3.0.0 — Master Operations CLI
# =============================================================================
# Single entrypoint for all cluster operations.
# Every command is IDEMPOTENT — safe to run multiple times.
#
# Implementation lives in scripts/ops/lib/*.sh (one module per concern so no
# file exceeds the 650-line limit). This file wires them together and dispatches.
#
# Usage:
#   ./voyant.sh bootstrap          Full zero-to-running setup
#   ./voyant.sh up                 Start cluster
#   ./voyant.sh down               Stop cluster
#   ./voyant.sh status             Health check all services
#   ./voyant.sh test               Run full test suite
#   ./voyant.sh backup             Backup all stateful data
#   ./voyant.sh restore <ts>       Restore from backup timestamp
#   ./voyant.sh secrets rotate     Rotate all secrets
#   ./voyant.sh logs [service]     Tail logs
#   ./voyant.sh db shell           PostgreSQL shell
#   ./voyant.sh db migrate         Run Django migrations
#   ./voyant.sh vault status       Vault health
#   ./voyant.sh doctor             Full system diagnostics
# =============================================================================
set -euo pipefail

VOYANT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
INFRA_DIR="$VOYANT_ROOT/infra/standalone"
COMPOSE_FILE="$INFRA_DIR/docker-compose.yml"
ENV_FILE="$INFRA_DIR/.env"
SECRETS_DIR="$INFRA_DIR/secrets"
BACKUP_DIR="${VOYANT_BACKUP_DIR:-$VOYANT_ROOT/backups}"
VAULT_ADDR="${VAULT_ADDR:-http://localhost:45820}"
VAULT_TOKEN_FILE="$SECRETS_DIR/vault_token"

# -----------------------------------------------------------------------------
# Command modules — sourced into this shell so functions share one scope and can
# call each other (e.g. cmd_secrets→cmd_backup, cmd_secrets→_bootstrap_vault).
# -----------------------------------------------------------------------------
_OPS_LIB="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/lib"
. "$_OPS_LIB/common.sh"
. "$_OPS_LIB/bootstrap.sh"
. "$_OPS_LIB/lifecycle.sh"
. "$_OPS_LIB/backup.sh"
. "$_OPS_LIB/secrets.sh"
. "$_OPS_LIB/diagnostics.sh"

# =============================================================================
# DISPATCHER
# =============================================================================

cmd="${1:-help}"
shift 2>/dev/null || true

case "$cmd" in
  bootstrap)    cmd_bootstrap "$@" ;;
  up)           cmd_up "$@" ;;
  down)         cmd_down "$@" ;;
  status)       cmd_status "$@" ;;
  test)         cmd_test "$@" ;;
  backup)       cmd_backup "$@" ;;
  restore)      cmd_restore "$@" ;;
  secrets)      cmd_secrets "$@" ;;
  logs)         cmd_logs "$@" ;;
  db)           cmd_db "$@" ;;
  vault)        cmd_vault "$@" ;;
  doctor)       cmd_doctor "$@" ;;
  help|*)
    echo "Voyant v3.0.0 Operations CLI"
    echo ""
    echo "Usage: ./voyant.sh <command> [args]"
    echo ""
    echo "Commands:"
    echo "  bootstrap          Full idempotent zero-to-running setup"
    echo "  up                 Start cluster"
    echo "  down               Stop cluster"
    echo "  status             Health check all services"
    echo "  test [args]        Run full test suite"
    echo "  backup             Backup all stateful data"
    echo "  restore <ts>       Restore from backup timestamp"
    echo "  secrets status     Show secret status"
    echo "  secrets rotate     Rotate all secrets"
    echo "  logs [service]     Tail logs"
    echo "  db shell           PostgreSQL shell"
    echo "  db migrate         Run Django migrations"
    echo "  vault status       Vault health"
    echo "  vault ui           Show Vault UI info"
    echo "  doctor             Full system diagnostics"
    ;;
esac
