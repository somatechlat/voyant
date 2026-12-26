#!/usr/bin/env bash
# =============================================================================
# VOYANT Ops — Cluster lifecycle (up / down / status / test)
# =============================================================================
# shellcheck shell=bash

cmd_up() {
  log "Starting cluster (first run may pull/build images — can take several minutes)..."
  if ! compose up -d; then
    die "compose up failed — fix the error above, then retry"
  fi
  log "Waiting for all services to become ready (timeout ${VOYANT_UP_TIMEOUT:-600}s)..."
  if ! wait_stack_ready "${VOYANT_UP_TIMEOUT:-600}"; then
    die "Cluster did not become ready — see details above"
  fi
  log "Cluster up and ready. Run './voyant.sh status' to view."
}

cmd_down() {
  log "Stopping cluster..."
  compose down
  log "Cluster stopped."
}

cmd_status() {
  echo -e "${BLUE}=== VOYANT CLUSTER STATUS ===${NC}"
  echo ""

  # Container status
  printf "%-30s %-20s %-15s\n" "SERVICE" "STATUS" "HEALTH"
  printf "%-30s %-20s %-15s\n" "-------" "------" "------"

  for name in $(docker ps -a --format '{{.Names}}' | grep voyant | sort); do
    local state health
    state=$(docker inspect --format '{{.State.Status}}' "$name" 2>/dev/null || echo "missing")
    health=$(docker inspect --format '{{if .State.Health}}{{.State.Health.Status}}{{else}}N/A{{end}}' "$name" 2>/dev/null || echo "N/A")

    local color="$GREEN"
    if [[ "$state" != "running" ]]; then color="$RED"; fi
    if [[ "$health" == "unhealthy" ]]; then color="$YELLOW"; fi

    printf "${color}%-30s %-20s %-15s${NC}\n" "$name" "$state" "$health"
  done

  echo ""

  # Quick API check
  if curl -sfk https://localhost:45000/health -o /dev/null 2>&1; then
    echo -e "API: ${GREEN}HTTPS OK${NC}"
  elif curl -sf http://localhost:45000/healthz -o /dev/null 2>&1; then
    echo -e "API: ${GREEN}HTTP OK${NC} (HTTPS redirect active — use -k or reverse proxy)"
  else
    echo -e "API: ${RED}UNREACHABLE${NC}"
  fi
}

cmd_test() {
  log "Running full test suite..."
  docker exec voyant_api python -m pytest tests/ -v --tb=short "$@"
  log "Tests complete."
}
