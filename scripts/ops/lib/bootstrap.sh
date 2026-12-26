#!/usr/bin/env bash
# =============================================================================
# VOYANT Ops — Bootstrap (zero to running, idempotent, timing-aware)
# =============================================================================
# shellcheck shell=bash
#
# Timing and restart contract:
#   * `compose up -d` is run WITHOUT a timeout: on a fresh machine it pulls or
#     builds images and can take many minutes. Errors are shown, never hidden.
#   * every health wait uses a generous timeout that covers the compose
#     healthcheck start_period (30-90s) plus first-boot JVM warm-up.
#   * failed health waits print the service logs and STOP the bootstrap with a
#     non-zero exit code (no silent "complete").
#   * streaming jobs have no healthcheck: they must stay running without a
#     restart for 15s (`wait_running_stable`) or the bootstrap fails.
#   * re-running bootstrap on a running stack skips running services, reseeds
#     Vault idempotently and applies only pending migrations.

cmd_bootstrap() {
  log "=== VOYANT BOOTSTRAP ==="
  log "This is fully idempotent — safe to re-run at any time."

  _bootstrap_secrets
  _bootstrap_docker
  _bootstrap_infra
  _bootstrap_databases
  _bootstrap_vault
  _bootstrap_app
  _bootstrap_migrate
  _bootstrap_remaining
  _bootstrap_verify

  log "=== BOOTSTRAP COMPLETE ==="
  log "API: https://localhost:45000 (or http with -k)"
  log "Temporal UI: http://localhost:45089"
  log "MinIO Console: http://localhost:45901"
  log "Keycloak: http://localhost:45180"
  log "Flink UI: http://localhost:45082"
}

_bootstrap_secrets() {
  log "Step 1/9: Secrets"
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
    kestra_callback_token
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
      generated=$((generated + 1))
    fi
  done
  if (( generated > 0 )); then
    log "  Generated $generated local integration placeholder secret(s)"
  fi
}

_bootstrap_docker() {
  log "Step 2/9: Docker"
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
  log "Step 3/9: Infrastructure services (first run may pull/build images — can take several minutes)"

  local infra_services=(
    voyant_postgres voyant_redis voyant_kafka voyant_vault
    voyant_temporal voyant_minio voyant_etcd voyant_milvus
    voyant_trino voyant_keycloak voyant_elasticsearch voyant_kestra
  )

  local svc state
  for svc in "${infra_services[@]}"; do
    state=$(docker inspect --format '{{.State.Status}}' "$svc" 2>/dev/null || echo "missing")
    if [[ "$state" == "running" ]]; then
      log "  $svc: already running"
      continue
    fi
    log "  $svc: starting (pull/build may take minutes)..."
    if ! compose up -d "$svc"; then
      die "  $svc: compose up failed — fix the error above, then re-run bootstrap"
    fi
  done

  # Health timeouts: compose healthcheck start_period (30-90s) + JVM warm-up.
  log "  Waiting for infrastructure health (generous timeouts for first boot)..."
  local timed=(
    "voyant_postgres 240" "voyant_redis 180" "voyant_minio 240"
    "voyant_kafka 300" "voyant_vault 180" "voyant_temporal 240"
    "voyant_etcd 120" "voyant_milvus 240" "voyant_trino 240"
    "voyant_keycloak 240" "voyant_elasticsearch 360" "voyant_kestra 420"
  )
  local pair name timeout
  for pair in "${timed[@]}"; do
    name="${pair% *}"
    timeout="${pair##* }"
    log "  Waiting for $name (timeout ${timeout}s)..."
    wait_healthy "$name" "$timeout" || die "$name failed to become healthy"
  done
  log "  Infrastructure ready"
}

_bootstrap_databases() {
  log "Step 4/9: Database initialization"

  # The stack Postgres superuser is the compose POSTGRES_USER (here `voyant`);
  # connect through the maintenance database `postgres` for catalog checks.
  local pg="docker exec voyant_postgres psql -U voyant -d postgres -tAc"
  if ! $pg "SELECT 1 FROM pg_database WHERE datname = 'voyant'" | grep -q 1; then
    docker exec voyant_postgres psql -U voyant -d postgres -c "CREATE DATABASE voyant;" \
      || die "Could not create database voyant"
  fi
  if ! $pg "SELECT 1 FROM pg_database WHERE datname = 'kestra'" | grep -q 1; then
    docker exec voyant_postgres psql -U voyant -d postgres \
      -c "CREATE DATABASE kestra OWNER voyant;" \
      || die "Could not create database kestra"
  fi
  if ! $pg "SELECT 1 FROM pg_roles WHERE rolname = 'voyant'" | grep -q 1; then
    local pg_pass
    pg_pass=$(cat "$SECRETS_DIR/postgres_password")
    docker exec voyant_postgres psql -U voyant -d postgres \
      -c "CREATE USER voyant WITH PASSWORD '$pg_pass'; GRANT ALL PRIVILEGES ON DATABASE voyant TO voyant;" \
      || die "Could not create role voyant"
  fi

  # Object-store buckets (S3 over TLS; mc trusts the CA via $HOME/.mc/certs/CAs).
  if ! docker exec voyant_minio sh -c '
      mkdir -p "$HOME/.mc/certs/CAs"
      cp /run/secrets/internal_ca "$HOME/.mc/certs/CAs/ca.pem"
      mc alias set local https://localhost:9000 \
        "$(cat /run/secrets/minio_root_user)" \
        "$(cat /run/secrets/minio_root_password)" >/dev/null || exit 1
      for bucket in artifacts warehouse staging; do
        mc mb --ignore-existing "local/$bucket" >/dev/null || exit 1
      done
    '; then
    die "Object-store bucket initialization failed"
  fi

  # Kafka topics the streaming jobs subscribe to (idempotent; single broker
  # local profile -> replication factor 1). Retried until Kafka accepts them.
  local topic attempt created
  for topic in voyant.sensor.readings voyant.sensor.cdc voyant.sensor.aggregates; do
    created=0
    for attempt in $(seq 1 12); do
      if docker exec voyant_kafka /opt/kafka/bin/kafka-topics.sh \
          --bootstrap-server voyant-kafka:29092 \
          --command-config /run/secrets/kafka_admin_client_properties \
          --create --if-not-exists --topic "$topic" \
          --partitions 3 --replication-factor 1 >/dev/null 2>&1; then
        created=1
        break
      fi
      sleep 5
    done
    if (( created != 1 )); then
      die "Kafka topic $topic could not be created after 12 attempts"
    fi
  done

  log "  Databases initialized"
}

_bootstrap_vault() {
  log "Step 5/9: Vault seeding"

  local deadline=$((SECONDS + 120)) ready=0
  while (( SECONDS < deadline )); do
    if curl -sf "$VAULT_ADDR/v1/sys/health" >/dev/null 2>&1; then ready=1; break; fi
    sleep 2
  done
  if (( ready != 1 )); then
    die "Vault is not reachable at $VAULT_ADDR"
  fi

  # Enable KV v2 (idempotent: 400 when the mount already exists).
  curl -sf -X POST "$VAULT_ADDR/v1/sys/mounts/secret" \
    -H "X-Vault-Token: $(cat "$VAULT_TOKEN_FILE")" \
    -d '{"type":"kv","options":{"version":"2"}}' >/dev/null 2>&1 || true

  # Seed each secret from files
  local token
  token=$(cat "$VAULT_TOKEN_FILE")
  local secrets=(
    secret_key minio_access_key minio_secret_key keycloak_client_secret
    spicedb_grpc_preshared_key kestra_password kestra_callback_token
    motherduck_token unstructured_api_key oauth_google_client_secret
    oauth_github_client_secret oauth_microsoft_client_secret
    oauth_okta_client_secret oauth_generic_client_secret
    groq_api_key openai_api_key
  )
  local seeded=0 s val
  for s in "${secrets[@]}"; do
    if [[ -s "$SECRETS_DIR/$s" ]]; then
      val=$(cat "$SECRETS_DIR/$s")
      if curl -sf -X POST "$VAULT_ADDR/v1/secret/data/$s" \
          -H "X-Vault-Token: $token" \
          -d "{\"data\":{\"value\":\"$val\"}}" >/dev/null 2>&1; then
        seeded=$((seeded + 1))
      fi
    fi
  done
  log "  Seeded $seeded of ${#secrets[@]} secrets into Vault"
  if (( seeded != ${#secrets[@]} )); then
    die "Vault seeding incomplete: $seeded of ${#secrets[@]} keys written"
  fi
}

_bootstrap_app() {
  log "Step 6/9: Application services"
  if ! compose up -d voyant_api voyant_worker; then
    die "API/worker start failed — fix the error above, then re-run bootstrap"
  fi
  log "  Waiting for API (timeout 300s)..."
  wait_healthy voyant_api 300 || die "API failed to become healthy"
  log "  Waiting for Worker (timeout 180s)..."
  wait_healthy voyant_worker 180 || die "Worker failed to become healthy"
  log "  Application services started"
}

_bootstrap_migrate() {
  log "Step 7/9: Django migrations"
  if ! docker exec voyant_api python manage.py migrate --noinput; then
    die "Migrations failed — fix the error above, then re-run bootstrap"
  fi
  log "  Migrations complete"
}

_bootstrap_remaining() {
  log "Step 8/9: Remaining services (auth · edge · datahub · streaming jobs)"
  local remaining=(
    voyant_spicedb voyant_dashboard voyant_searxng voyant_flaresolverr
    voyant_browserless voyant_flink_jobmanager voyant_flink_taskmanager
    voyant_mqtt voyant_mqtt_bridge voyant_datahub_gms voyant_datahub_frontend
    voyant_cdc_capture voyant_windowed_aggregation
  )
  local svc state
  for svc in "${remaining[@]}"; do
    state=$(docker inspect --format '{{.State.Status}}' "$svc" 2>/dev/null || echo "missing")
    if [[ "$state" == "running" ]]; then
      log "  $svc: already running"
      continue
    fi
    log "  $svc: starting (pull/build may take minutes)..."
    if ! compose up -d "$svc"; then
      die "  $svc: compose up failed — fix the error above, then re-run bootstrap"
    fi
  done

  local timed=(
    "voyant_spicedb 180" "voyant_dashboard 180" "voyant_searxng 240"
    "voyant_flaresolverr 180" "voyant_browserless 240"
    "voyant_flink_jobmanager 240" "voyant_flink_taskmanager 240"
    "voyant_mqtt 180" "voyant_mqtt_bridge 240"
    "voyant_datahub_gms 480" "voyant_datahub_frontend 360"
  )
  local pair name timeout
  for pair in "${timed[@]}"; do
    name="${pair% *}"
    timeout="${pair##* }"
    log "  Waiting for $name (timeout ${timeout}s)..."
    wait_healthy "$name" "$timeout" || die "$name failed to become healthy"
  done

  # Streaming jobs have no healthcheck: they must stay up (no crash loop).
  log "  Waiting for streaming jobs to stay running..."
  wait_running_stable voyant_cdc_capture 90 15 || die "voyant_cdc_capture is crash-looping"
  wait_running_stable voyant_windowed_aggregation 90 15 \
    || die "voyant_windowed_aggregation is crash-looping"
  log "  Remaining services ready"
}

_bootstrap_verify() {
  log "Step 9/9: Health verification"

  local checks=0
  local total=0

  # API health
  total=$((total + 1))
  if curl -sf http://localhost:45000/healthz >/dev/null 2>&1 || curl -sfk https://localhost:45000/health >/dev/null 2>&1; then
    checks=$((checks + 1)); log "  API: OK"
  else
    warn "  API: FAILED"
  fi

  # Postgres
  total=$((total + 1))
  if docker exec voyant_postgres pg_isready -U voyant >/dev/null 2>&1; then
    checks=$((checks + 1)); log "  Postgres: OK"
  else
    warn "  Postgres: FAILED"
  fi

  # Redis (TLS-only server)
  total=$((total + 1))
  if docker exec voyant_redis redis-cli --tls --cacert /run/secrets/internal_ca -a "$(cat "$SECRETS_DIR/redis_password")" ping 2>/dev/null | grep -q PONG; then
    checks=$((checks + 1)); log "  Redis: OK"
  else
    warn "  Redis: FAILED"
  fi

  # Vault
  total=$((total + 1))
  if curl -sf "$VAULT_ADDR/v1/sys/health" >/dev/null 2>&1; then
    checks=$((checks + 1)); log "  Vault: OK"
  else
    warn "  Vault: FAILED"
  fi

  # Temporal
  total=$((total + 1))
  if check_port localhost 45233 3; then
    checks=$((checks + 1)); log "  Temporal: OK"
  else
    warn "  Temporal: FAILED"
  fi

  # Whole stack: every compose service ready (healthy, or one-shot exited 0).
  total=$((total + 1))
  if wait_stack_ready "${VOYANT_STACK_TIMEOUT:-300}"; then
    checks=$((checks + 1)); log "  Stack readiness: OK (all compose services ready)"
  else
    warn "  Stack readiness: FAILED"
  fi

  # Restart policy: every running service must restart automatically.
  local bad_policy=() svc state policy
  while IFS= read -r svc; do
    state=$(docker inspect --format '{{.State.Status}}' "$svc" 2>/dev/null || echo "missing")
    policy=$(docker inspect --format '{{.HostConfig.RestartPolicy.Name}}' "$svc" 2>/dev/null || echo "none")
    if [[ "$state" == "running" && "$policy" != "always" && "$policy" != "unless-stopped" ]]; then
      bad_policy+=("$svc")
    fi
  done < <(compose config --services | sort)
  total=$((total + 1))
  if (( ${#bad_policy[@]} == 0 )); then
    checks=$((checks + 1)); log "  Restart policy: OK (all running services restart automatically)"
  else
    warn "  Restart policy: FAILED for ${bad_policy[*]}"
  fi

  log "  Health: $checks/$total checks passed"
  if (( checks < total )); then
    die "Bootstrap health verification failed — see details above"
  fi
}
