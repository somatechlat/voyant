#!/usr/bin/env bash
# =============================================================================
# VOYANT Ops — Bootstrap (zero to running, idempotent)
# =============================================================================
# shellcheck shell=bash

cmd_bootstrap() {
  log "=== VOYANT BOOTSTRAP ==="
  log "This is fully idempotent — safe to re-run at any time."

  # Step 1: Generate secrets (skip if already exist)
  _bootstrap_secrets

  # Step 2: Verify Docker daemon
  _bootstrap_docker

  # Step 3: Start infrastructure services
  _bootstrap_infra

  # Step 4: Initialize databases
  _bootstrap_databases

  # Step 5: Seed Vault
  _bootstrap_vault

  # Step 6: Start application services
  _bootstrap_app

  # Step 7: Run Django migrations
  _bootstrap_migrate

  # Step 8: Health verification
  _bootstrap_verify

  log "=== BOOTSTRAP COMPLETE ==="
  log "API: https://localhost:45000 (or http with -k)"
  log "Temporal UI: http://localhost:45089"
  log "MinIO Console: http://localhost:45901"
  log "Keycloak: http://localhost:45180"
  log "Flink UI: http://localhost:45082"
}

_bootstrap_secrets() {
  log "Step 1/8: Secrets"
  if [[ -d "$SECRETS_DIR" ]] && [[ -f "$SECRETS_DIR/secret_key" ]] && [[ -s "$SECRETS_DIR/secret_key" ]]; then
    log "  Secrets already exist — skipping generation"
  else
    log "  Generating secrets..."
    bash "$INFRA_DIR/scripts/bootstrap-env.sh"
  fi

  # Verify all required secret files exist and are non-empty
  local required=(
    secret_key database_url redis_url minio_access_key minio_secret_key
    keycloak_client_secret vault_token spicedb_grpc_preshared_key kestra_password
  )
  local missing=()
  for s in "${required[@]}"; do
    if [[ ! -s "$SECRETS_DIR/$s" ]]; then missing+=("$s"); fi
  done
  if (( ${#missing[@]} > 0 )); then
    die "Missing required secrets: ${missing[*]}"
  fi
  log "  All ${#required[@]} secrets present"

  # Integration provider credentials required by Vault fail-closed boot
  # (Settings.SECRET_KEYS). Local placeholder values when absent; a real
  # provider call fails loudly until a real key is written.
  local integration_keys=(
    motherduck_token unstructured_api_key oauth_google_client_secret
    oauth_github_client_secret oauth_microsoft_client_secret
    oauth_okta_client_secret oauth_generic_client_secret
    groq_api_key openai_api_key
  )
  local generated=0
  for s in "${integration_keys[@]}"; do
    if [[ ! -s "$SECRETS_DIR/$s" ]]; then
      printf '%s' "unconfigured-local-$(openssl rand -hex 24)" > "$SECRETS_DIR/$s"
      chmod 600 "$SECRETS_DIR/$s"
      ((generated++)) || true
    fi
  done
  if (( generated > 0 )); then
    log "  Generated $generated local integration placeholder secret(s)"
  fi
}

_bootstrap_docker() {
  log "Step 2/8: Docker"
  docker info >/dev/null 2>&1 || die "Docker daemon is not running"
  log "  Docker daemon OK"

  # Create required external volumes (idempotent)
  local volumes=(voyant_artifacts voyant_data voyant_logs voyant_vault_data)
  for v in "${volumes[@]}"; do
    docker volume create "$v" >/dev/null 2>&1 || true
  done
  log "  Volumes verified"
}

_bootstrap_infra() {
  log "Step 3/8: Infrastructure services"

  # Start infrastructure first (postgres, redis, kafka, vault, temporal, etc.)
  local infra_services=(
    voyant_postgres voyant_redis voyant_kafka voyant_vault
    voyant_temporal voyant_minio voyant_etcd voyant_milvus
    voyant_trino voyant_keycloak voyant_elasticsearch voyant_kestra
  )

  for svc in "${infra_services[@]}"; do
    local running
    running=$(docker inspect --format '{{.State.Running}}' "$svc" 2>/dev/null || echo "false")
    if [[ "$running" == "true" ]]; then
      log "  $svc: already running"
    else
      log "  $svc: starting..."
      compose up -d "$svc" 2>/dev/null || true
    fi
  done

  # Wait for critical infrastructure
  log "  Waiting for Postgres..."
  wait_healthy voyant_postgres 60 || die "Postgres failed to start"
  log "  Waiting for Redis..."
  wait_healthy voyant_redis 30 || die "Redis failed to start"
  log "  Waiting for MinIO..."
  wait_healthy voyant_minio 30 || die "MinIO failed to start"
  log "  Infrastructure ready"
}

_bootstrap_databases() {
  log "Step 4/8: Database initialization"

  # Create voyant database if it doesn't exist (idempotent)
  docker exec voyant_postgres psql -U voyant -tc \
    "SELECT 1 FROM pg_database WHERE datname = 'voyant'" | grep -q 1 || \
    docker exec voyant_postgres psql -U voyant -c "CREATE DATABASE voyant;" 2>/dev/null || true

  # Create the Kestra metadata database if it doesn't exist (idempotent)
  docker exec voyant_postgres psql -U voyant -tc \
    "SELECT 1 FROM pg_database WHERE datname = 'kestra'" | grep -q 1 || \
    docker exec voyant_postgres psql -U voyant -c \
    "CREATE DATABASE kestra OWNER voyant;" 2>/dev/null || true

  # Create voyant user if it doesn't exist (idempotent)
  local pg_pass
  pg_pass=$(cat "$SECRETS_DIR/postgres_password" 2>/dev/null || echo "")
  if [[ -n "$pg_pass" ]]; then
    docker exec voyant_postgres psql -U voyant -tc \
      "SELECT 1 FROM pg_roles WHERE rolname = 'voyant'" | grep -q 1 || \
      docker exec voyant_postgres psql -U voyant -c \
      "CREATE USER voyant WITH PASSWORD '$pg_pass'; GRANT ALL PRIVILEGES ON DATABASE voyant TO voyant;" 2>/dev/null || true
  fi

  # Initialize MinIO bucket (idempotent)
  docker exec voyant_minio mc alias set local http://localhost:9000 \
    "$(cat "$SECRETS_DIR/minio_root_user")" \
    "$(cat "$SECRETS_DIR/minio_root_password")" 2>/dev/null || true
  docker exec voyant_minio mc mb --ignore-existing local/voyant-artifacts 2>/dev/null || true

  # Kafka topics the streaming jobs subscribe to (idempotent; single broker
  # local profile -> replication factor 1). Without these the windowed job
  # exits with UNKNOWN_TOPIC_OR_PART on a fresh stack.
  for topic in voyant.sensor.readings voyant.sensor.cdc voyant.sensor.aggregates; do
    docker exec voyant_kafka /opt/kafka/bin/kafka-topics.sh \
      --bootstrap-server voyant-kafka:29092 \
      --command-config /run/secrets/kafka_admin_client_properties \
      --create --if-not-exists --topic "$topic" \
      --partitions 3 --replication-factor 1 >/dev/null 2>&1 || true
  done

  log "  Databases initialized"
}

_bootstrap_vault() {
  log "Step 5/8: Vault seeding"

  # Wait for Vault to be responsive
  local deadline=$((SECONDS + 30))
  while (( SECONDS < deadline )); do
    if curl -sf "$VAULT_ADDR/v1/sys/health" >/dev/null 2>&1; then break; fi
    sleep 2
  done

  # Enable KV v2 (idempotent)
  curl -sf -X POST "$VAULT_ADDR/v1/sys/mounts/secret" \
    -H "X-Vault-Token: $(cat "$VAULT_TOKEN_FILE")" \
    -d '{"type":"kv","options":{"version":"2"}}' 2>/dev/null || true

  # Seed each secret from files
  local token
  token=$(cat "$VAULT_TOKEN_FILE")
  local secrets=(
    secret_key minio_access_key minio_secret_key keycloak_client_secret
    spicedb_grpc_preshared_key kestra_password
    motherduck_token unstructured_api_key oauth_google_client_secret
    oauth_github_client_secret oauth_microsoft_client_secret
    oauth_okta_client_secret oauth_generic_client_secret
    groq_api_key openai_api_key
  )
  local seeded=0
  for s in "${secrets[@]}"; do
    if [[ -s "$SECRETS_DIR/$s" ]]; then
      local val
      val=$(cat "$SECRETS_DIR/$s")
      curl -sf -X POST "$VAULT_ADDR/v1/secret/data/$s" \
        -H "X-Vault-Token: $token" \
        -d "{\"data\":{\"value\":\"$val\"}}" >/dev/null 2>&1 && ((seeded++)) || true
    fi
  done
  log "  Seeded $seeded secrets into Vault"
}

_bootstrap_app() {
  log "Step 6/8: Application services"
  compose up -d voyant_api voyant_worker 2>/dev/null

  log "  Waiting for API..."
  wait_healthy voyant_api 90 || die "API failed to start"
  log "  Waiting for Worker..."
  wait_healthy voyant_worker 60 || warn "Worker not healthy yet (may still be starting)"
  log "  Application services started"
}

_bootstrap_migrate() {
  log "Step 7/8: Django migrations"
  docker exec voyant_api python manage.py migrate --noinput 2>/dev/null || warn "Migrations had warnings (non-fatal)"
  log "  Migrations complete"
}

_bootstrap_verify() {
  log "Step 8/8: Health verification"

  local checks=0
  local total=0

  # API health
  ((total++))
  if curl -sfk https://localhost:45000/health >/dev/null 2>&1 || curl -sf http://localhost:45000/healthz >/dev/null 2>&1; then
    ((checks++)); log "  API: OK"
  else
    warn "  API: FAILED"
  fi

  # Postgres
  ((total++))
  if docker exec voyant_postgres pg_isready -U voyant >/dev/null 2>&1; then
    ((checks++)); log "  Postgres: OK"
  else
    warn "  Postgres: FAILED"
  fi

  # Redis
  ((total++))
  if docker exec voyant_redis redis-cli --tls --cacert /run/secrets/internal_ca -a "$(cat "$SECRETS_DIR/redis_password")" ping 2>/dev/null | grep -q PONG; then
    ((checks++)); log "  Redis: OK"
  else
    warn "  Redis: FAILED"
  fi

  # Vault
  ((total++))
  if curl -sf "$VAULT_ADDR/v1/sys/health" >/dev/null 2>&1; then
    ((checks++)); log "  Vault: OK"
  else
    warn "  Vault: FAILED"
  fi

  # Temporal
  ((total++))
  if check_port localhost 45233 3; then
    ((checks++)); log "  Temporal: OK"
  else
    warn "  Temporal: FAILED"
  fi

  log "  Health: $checks/$total checks passed"
  if (( checks < total )); then
    warn "Some services are unhealthy — run './voyant.sh doctor' for details"
  fi
}
