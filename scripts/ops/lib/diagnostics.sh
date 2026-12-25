#!/usr/bin/env bash
# =============================================================================
# VOYANT Ops — Diagnostics (logs / db / vault / doctor)
# =============================================================================
# shellcheck shell=bash

cmd_logs() {
  local service="${1:-voyant_api}"
  compose logs -f --tail=100 "$service"
}

cmd_db() {
  local subcmd="${1:-shell}"
  case "$subcmd" in
    shell)
      docker exec -it voyant_postgres psql -U voyant -d voyant
      ;;
    migrate)
      docker exec voyant_api python manage.py migrate --noinput
      ;;
    makemigrations)
      docker exec voyant_api python manage.py makemigrations
      ;;
    *)
      die "Unknown db subcommand: $subcmd (use: shell, migrate, makemigrations)"
      ;;
  esac
}

cmd_vault() {
  local subcmd="${1:-status}"
  case "$subcmd" in
    status)
      curl -sf "$VAULT_ADDR/v1/sys/health" | python3 -m json.tool 2>/dev/null || echo "Vault unreachable"
      ;;
    ui)
      log "Vault UI: http://localhost:45820/ui"
      log "Token: $(cat "$VAULT_TOKEN_FILE")"
      ;;
    *)
      die "Unknown vault subcommand: $subcmd (use: status, ui)"
      ;;
  esac
}

cmd_doctor() {
  echo -e "${BLUE}=== VOYANT DOCTOR ===${NC}"
  echo ""

  local issues=0

  # 1. Docker
  echo -n "Docker daemon: "
  if docker info >/dev/null 2>&1; then echo -e "${GREEN}OK${NC}"; else echo -e "${RED}FAIL${NC}"; ((issues++)); fi

  # 2. Containers
  echo "Containers:"
  for name in voyant_api voyant_worker voyant_postgres voyant_redis voyant_kafka \
    voyant_vault voyant_temporal voyant_minio voyant_etcd voyant_milvus \
    voyant_trino voyant_keycloak; do
    local state
    state=$(docker inspect --format '{{.State.Status}}' "$name" 2>/dev/null || echo "missing")
    local health
    health=$(docker inspect --format '{{if .State.Health}}{{.State.Health.Status}}{{else}}-{{end}}' "$name" 2>/dev/null || echo "-")
    if [[ "$state" == "running" ]]; then
      echo -e "  $name: ${GREEN}$state${NC} ($health)"
    else
      echo -e "  $name: ${RED}$state${NC}"
      ((issues++))
    fi
  done

  # 3. Secrets
  echo "Secrets:"
  local required_secrets=(
    secret_key database_url redis_url minio_access_key minio_secret_key
    keycloak_client_secret vault_token spicedb_grpc_preshared_key kestra_password
  )
  for s in "${required_secrets[@]}"; do
    if [[ -s "$SECRETS_DIR/$s" ]]; then
      echo -e "  $s: ${GREEN}OK${NC}"
    else
      echo -e "  $s: ${RED}MISSING${NC}"
      ((issues++))
    fi
  done

  # 4. Vault connectivity
  echo -n "Vault connectivity: "
  if curl -sf "$VAULT_ADDR/v1/sys/health" >/dev/null 2>&1; then
    echo -e "${GREEN}OK${NC}"
  else
    echo -e "${RED}FAIL${NC}"
    ((issues++))
  fi

  # 5. Database connectivity
  echo -n "PostgreSQL: "
  if docker exec voyant_postgres pg_isready -U voyant >/dev/null 2>&1; then
    echo -e "${GREEN}OK${NC}"
  else
    echo -e "${RED}FAIL${NC}"
    ((issues++))
  fi

  # 6. Django deploy check
  echo -n "Django deploy check: "
  local deploy_out
  deploy_out=$(docker exec voyant_api python manage.py check --deploy 2>&1)
  if echo "$deploy_out" | grep -q "no issues"; then
    echo -e "${GREEN}PASS${NC}"
  else
    echo -e "${YELLOW}WARNINGS${NC}"
    echo "$deploy_out" | grep -E "WARNING|ERROR" | head -5
  fi

  # 7. Disk space
  echo -n "Disk space: "
  local disk_pct
  disk_pct=$(df -h / | awk 'NR==2{print $5}' | tr -d '%')
  if (( disk_pct > 90 )); then
    echo -e "${RED}${disk_pct}% used${NC} — CRITICAL"
    ((issues++))
  elif (( disk_pct > 80 )); then
    echo -e "${YELLOW}${disk_pct}% used${NC} — warning"
  else
    echo -e "${GREEN}${disk_pct}% used${NC}"
  fi

  # 8. Docker volumes
  echo "Docker volumes:"
  for v in voyant_artifacts voyant_data voyant_logs voyant_vault_data; do
    local exists
    exists=$(docker volume inspect "$v" --format '{{.Mountpoint}}' 2>/dev/null || echo "")
    if [[ -n "$exists" ]]; then
      local size
      size=$(du -sh "$exists" 2>/dev/null | cut -f1 || echo "?")
      echo -e "  $v: ${GREEN}OK${NC} ($size)"
    else
      echo -e "  $v: ${RED}MISSING${NC}"
      ((issues++))
    fi
  done

  echo ""
  if (( issues == 0 )); then
    echo -e "${GREEN}=== SYSTEM HEALTHY — 0 issues ===${NC}"
  else
    echo -e "${RED}=== $issues ISSUES FOUND ===${NC}"
  fi
}
