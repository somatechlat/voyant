#!/usr/bin/env bash
# =============================================================================
# VOYANT Ops — Backup & Restore
# =============================================================================
# shellcheck shell=bash

cmd_backup() {
  local ts
  ts=$(date +%Y%m%d_%H%M%S)
  local dest="$BACKUP_DIR/$ts"
  mkdir -p "$dest"

  log "=== BACKUP $ts ==="

  # 1. PostgreSQL
  log "Backing up PostgreSQL..."
  docker exec voyant_postgres pg_dump -U voyant -Fc voyant > "$dest/voyant.dump" 2>/dev/null
  log "  PostgreSQL: $(du -h "$dest/voyant.dump" | cut -f1)"

  # 2. Redis (BGSAVE + copy RDB)
  log "Backing up Redis..."
  docker exec voyant_redis redis-cli -a "$(cat "$SECRETS_DIR/redis_password")" BGSAVE >/dev/null 2>&1
  sleep 2
  docker cp voyant_redis:/data/dump.rdb "$dest/redis.rdb" 2>/dev/null || warn "  Redis RDB not available"
  log "  Redis: copied"

  # 3. MinIO artifacts
  log "Backing up MinIO artifacts..."
  docker exec voyant_minio mc alias set backup-src http://localhost:9000 \
    "$(cat "$SECRETS_DIR/minio_root_user")" \
    "$(cat "$SECRETS_DIR/minio_root_password")" 2>/dev/null || true
  docker exec voyant_minio mc cp --recursive backup-src/voyant-artifacts/ /tmp/backup-artifacts/ 2>/dev/null || true
  docker cp voyant_minio:/tmp/backup-artifacts "$dest/minio-artifacts" 2>/dev/null || warn "  MinIO: no artifacts to backup"
  log "  MinIO: copied"

  # 4. Vault (export all secrets)
  log "Backing up Vault..."
  local token
  token=$(cat "$VAULT_TOKEN_FILE")
  mkdir -p "$dest/vault"
  for key in secret_key minio_access_key minio_secret_key keycloak_client_secret \
    spicedb_grpc_preshared_key kestra_password; do
    local val
    val=$(curl -sf "$VAULT_ADDR/v1/secret/data/$key" \
      -H "X-Vault-Token: $token" | \
      python3 -c 'import sys,json; d=json.load(sys.stdin); print(d.get("data",{}).get("data",{}).get("value",""))' 2>/dev/null || echo "")
    if [[ -n "$val" ]]; then
      printf '%s' "$val" > "$dest/vault/$key"
    fi
  done
  log "  Vault: exported"

  # 5. DuckDB
  log "Backing up DuckDB..."
  docker cp voyant_api:/app/data/voyant.duckdb "$dest/voyant.duckdb" 2>/dev/null || warn "  DuckDB not found"
  log "  DuckDB: copied"

  # 6. Milvus (metadata export)
  log "Backing up Milvus metadata..."
  curl -sf "http://localhost:19532/v2/vectordb/collections/list" \
    -H "Accept: application/json" > "$dest/milvus_collections.json" 2>/dev/null || warn "  Milvus: not reachable"
  log "  Milvus: metadata exported"

  # 7. Secrets directory
  log "Backing up secrets..."
  cp -r "$SECRETS_DIR" "$dest/secrets" 2>/dev/null
  chmod -R 600 "$dest/secrets" 2>/dev/null
  log "  Secrets: copied"

  # 8. Configuration
  log "Backing up configuration..."
  cp "$ENV_FILE" "$dest/env" 2>/dev/null
  cp "$COMPOSE_FILE" "$dest/docker-compose.yml" 2>/dev/null
  log "  Config: copied"

  # Manifest
  cat > "$dest/MANIFEST.json" <<EOF
{
  "timestamp": "$ts",
  "voyant_version": "3.0.0",
  "backup_type": "full",
  "components": {
    "postgres": "$([ -f "$dest/voyant.dump" ] && echo 'ok' || echo 'missing')",
    "redis": "$([ -f "$dest/redis.rdb" ] && echo 'ok' || echo 'missing')",
    "vault": "$(ls "$dest/vault/" 2>/dev/null | wc -l | tr -d ' ') secrets",
    "duckdb": "$([ -f "$dest/voyant.duckdb" ] && echo 'ok' || echo 'missing')",
    "minio": "$([ -d "$dest/minio-artifacts" ] && echo 'ok' || echo 'empty')",
    "secrets": "$([ -d "$dest/secrets" ] && echo 'ok' || echo 'missing')"
  }
}
EOF

  log ""
  log "=== BACKUP COMPLETE ==="
  log "Location: $dest"
  log "Size: $(du -sh "$dest" | cut -f1)"
  log ""
  log "To restore: ./voyant.sh restore $ts"
}

cmd_restore() {
  local ts="${1:-}"
  if [[ -z "$ts" ]]; then
    # List available backups
    echo "Available backups:"
    ls -1 "$BACKUP_DIR" 2>/dev/null || echo "  (none)"
    echo ""
    echo "Usage: ./voyant.sh restore <timestamp>"
    return 1
  fi

  local src="$BACKUP_DIR/$ts"
  if [[ ! -d "$src" ]]; then
    die "Backup not found: $src"
  fi

  log "=== RESTORE from $ts ==="
  log "WARNING: This will overwrite current data."
  log ""

  # 1. Stop application services (keep infra running)
  log "Stopping application services..."
  compose stop voyant_api voyant_worker 2>/dev/null || true

  # 2. Restore PostgreSQL
  if [[ -f "$src/voyant.dump" ]]; then
    log "Restoring PostgreSQL..."
    docker exec voyant_postgres pg_restore -U voyant -d voyant --clean --if-exists \
      < "$src/voyant.dump" 2>/dev/null || warn "  PostgreSQL restore had warnings"
    log "  PostgreSQL restored"
  fi

  # 3. Restore Redis
  if [[ -f "$src/redis.rdb" ]]; then
    log "Restoring Redis..."
    compose stop voyant_redis 2>/dev/null
    docker cp "$src/redis.rdb" voyant_redis:/data/dump.rdb
    compose start voyant_redis 2>/dev/null
    wait_healthy voyant_redis 30 || warn "  Redis not healthy after restore"
    log "  Redis restored"
  fi

  # 4. Restore Vault secrets
  if [[ -d "$src/vault" ]]; then
    log "Restoring Vault secrets..."
    local token
    token=$(cat "$VAULT_TOKEN_FILE")
    for key in "$src/vault/"*; do
      local name
      name=$(basename "$key")
      local val
      val=$(cat "$key")
      if [[ -n "$val" ]]; then
        curl -sf -X POST "$VAULT_ADDR/v1/secret/data/$name" \
          -H "X-Vault-Token: $token" \
          -d "{\"data\":{\"value\":\"$val\"}}" >/dev/null 2>&1 || true
      fi
    done
    log "  Vault restored"
  fi

  # 5. Restore DuckDB
  if [[ -f "$src/voyant.duckdb" ]]; then
    log "Restoring DuckDB..."
    docker cp "$src/voyant.duckdb" voyant_api:/app/data/voyant.duckdb 2>/dev/null || true
    log "  DuckDB restored"
  fi

  # 6. Restore secrets files
  if [[ -d "$src/secrets" ]]; then
    log "Restoring secret files..."
    cp -r "$src/secrets/"* "$SECRETS_DIR/" 2>/dev/null
    chmod -R 600 "$SECRETS_DIR" 2>/dev/null
    log "  Secrets restored"
  fi

  # 7. Restart application services
  log "Restarting application services..."
  compose up -d voyant_api voyant_worker 2>/dev/null
  wait_healthy voyant_api 90 || die "API failed to start after restore"

  log ""
  log "=== RESTORE COMPLETE ==="
}
