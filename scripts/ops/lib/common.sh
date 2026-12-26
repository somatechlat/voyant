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

# Print the last container log lines, indented, for failure diagnostics.
_show_logs() {
  local name="$1" lines="${2:-12}"
  docker logs --tail "$lines" "$name" 2>&1 | sed 's/^/    /' || true
}

# Wait until a service is "healthy".
#
# Timing contract: healthchecks in compose use interval 30s, timeout 20s,
# retries 5 and a start_period of 30-90s, so a first boot can take several
# minutes (JVM services such as Kestra/Trino/Elasticsearch longer). Callers
# pass a timeout that covers build/pull (done synchronously by `compose up`)
# PLUS the healthcheck window. A timeout prints the service logs and fails.
wait_healthy() {
  local name="$1" timeout="${2:-180}"
  local deadline=$((SECONDS + timeout))
  local status="missing"
  while (( SECONDS < deadline )); do
    status=$(docker inspect --format '{{if .State.Health}}{{.State.Health.Status}}{{else}}none{{end}}' "$name" 2>/dev/null || echo "missing")
    if [[ "$status" == "healthy" ]]; then return 0; fi
    sleep 3
  done
  warn "$name did not become healthy within ${timeout}s (health: ${status})"
  _show_logs "$name"
  return 1
}

# Wait until a container without a healthcheck is running and stable: its
# state must be `running` and its RestartCount must not change for
# `stable_seconds`. This catches crash/restart loops that a one-shot
# `State.Status == running` check would miss.
wait_running_stable() {
  local name="$1" timeout="${2:-90}" stable_seconds="${3:-15}"
  local deadline=$((SECONDS + timeout))
  local state="missing" rc="0" last_rc="" since=$SECONDS
  while (( SECONDS < deadline )); do
    state=$(docker inspect --format '{{.State.Status}}' "$name" 2>/dev/null || echo "missing")
    rc=$(docker inspect --format '{{.RestartCount}}' "$name" 2>/dev/null || echo "0")
    if [[ "$state" == "running" && "$rc" == "$last_rc" ]]; then
      if (( SECONDS - since >= stable_seconds )); then return 0; fi
    else
      last_rc="$rc"
      since=$SECONDS
    fi
    sleep 3
  done
  warn "$name is not stable after ${timeout}s (state: $state, restarts: $rc)"
  _show_logs "$name"
  return 1
}

# One service is ready when:
#   * it is running AND (healthy when it has a healthcheck, or no healthcheck);
#   * OR it is a one-shot job (restart policy "no") that exited with code 0.
service_ready() {
  local name="$1" state health restart exitcode
  state=$(docker inspect --format '{{.State.Status}}' "$name" 2>/dev/null || echo "missing")
  if [[ "$state" == "running" ]]; then
    health=$(docker inspect --format '{{if .State.Health}}{{.State.Health.Status}}{{else}}none{{end}}' "$name" 2>/dev/null || echo "none")
    [[ "$health" == "healthy" || "$health" == "none" ]]
    return
  fi
  if [[ "$state" == "exited" ]]; then
    restart=$(docker inspect --format '{{.HostConfig.RestartPolicy.Name}}' "$name" 2>/dev/null || echo "")
    exitcode=$(docker inspect --format '{{.State.ExitCode}}' "$name" 2>/dev/null || echo "1")
    if [[ ( "$restart" == "no" || -z "$restart" ) && "$exitcode" == "0" ]]; then
      return 0
    fi
  fi
  return 1
}

# Wait until EVERY service resolved from compose config is ready (all
# profiles, including one-shot init jobs which must have exited 0). On
# timeout it prints state + recent logs for each service that is not ready.
# Exits 0/1; never kills containers.
wait_stack_ready() {
  local timeout="${1:-600}"
  local services=() not_ready="" s
  while IFS= read -r s; do services+=("$s"); done < <(compose config --services | sort)
  if (( ${#services[@]} == 0 )); then
    err "compose resolved no services — check $COMPOSE_FILE and $ENV_FILE"
    return 1
  fi
  local deadline=$((SECONDS + timeout))
  while (( SECONDS < deadline )); do
    not_ready=""
    for s in "${services[@]}"; do
      if ! service_ready "$s"; then not_ready+=" $s"; fi
    done
    if [[ -z "$not_ready" ]]; then return 0; fi
    sleep 5
  done
  err "stack not ready after ${timeout}s (${#services[@]} services):${not_ready}"
  for s in $not_ready; do
    warn "--- $s ---"
    docker inspect --format '  state={{.State.Status}} health={{if .State.Health}}{{.State.Health.Status}}{{else}}none{{end}} restarts={{.RestartCount}} exit={{.State.ExitCode}} restart_policy={{.HostConfig.RestartPolicy.Name}}' "$s" 2>/dev/null || true
    _show_logs "$s" 8
  done
  return 1
}

check_port() {
  local host="${1:-localhost}" port="$2" timeout="${3:-5}"
  timeout "$timeout" bash -c "echo >/dev/tcp/$host/$port" 2>/dev/null
}
