#!/usr/bin/env bash
# =============================================================================
# VOYANT Ops — Secrets (status / rotate)
# =============================================================================
# shellcheck shell=bash

cmd_secrets() {
  local subcmd="${1:-status}"
  case "$subcmd" in
    status)
      log "Secret files:"
      for f in "$SECRETS_DIR"/*; do
        local name
        name=$(basename "$f")
        local size
        size=$(wc -c < "$f" 2>/dev/null || echo 0)
        local status="OK"
        if (( size == 0 )); then status="EMPTY"; fi
        printf "  %-35s %6s bytes  %s\n" "$name" "$size" "$status"
      done
      echo ""
      log "Vault secrets:"
      local token
      token=$(cat "$VAULT_TOKEN_FILE")
      for key in secret_key minio_access_key minio_secret_key keycloak_client_secret \
        spicedb_grpc_preshared_key; do
        local ok
        ok=$(curl -sf "$VAULT_ADDR/v1/secret/data/$key" \
          -H "X-Vault-Token: $token" | \
          python3 -c 'import sys,json; d=json.load(sys.stdin); print("OK" if d.get("data",{}).get("data",{}).get("value") else "MISSING")' 2>/dev/null || echo "ERROR")
        printf "  %-35s %s\n" "$key" "$ok"
      done
      ;;
    rotate)
      log "Rotating secrets..."
      # Backup first
      cmd_backup

      # Regenerate secrets
      rm -f "$SECRETS_DIR/secret_key" "$SECRETS_DIR/minio_access_key" \
        "$SECRETS_DIR/minio_secret_key" "$SECRETS_DIR/keycloak_client_secret" \
        "$SECRETS_DIR/spicedb_grpc_preshared_key"
      bash "$INFRA_DIR/scripts/bootstrap-env.sh"

      # Re-seed Vault
      _bootstrap_vault

      # Restart services
      compose restart voyant_api voyant_worker 2>/dev/null
      wait_healthy voyant_api 90 || die "API failed after secret rotation"

      log "Secrets rotated. Old backup preserved."
      ;;
    *)
      die "Unknown secrets subcommand: $subcmd (use: status, rotate)"
      ;;
  esac
}
