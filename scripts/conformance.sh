#!/usr/bin/env bash
# Run the official MCP conformance suite against OpsDesk over Streamable HTTP.
# It runs once for each spec revision OpsDesk speaks: 2026-07-28, and 2025-11-25 for older
# clients. Scenarios that need the suite's own fixture tools (images, sampling, ...) are not
# applicable to a domain server and are skipped. Four checks inside server-stateless fail
# for lack of one; tests/conformance/expected-failures.yml names them.
set -euo pipefail

CONFORMANCE_VERSION="0.2.0"
PORT="${PORT:-18765}"
URL="http://localhost:${PORT}/mcp"
SCENARIOS_2025_11_25=(
  server-initialize
  server-session-lifecycle
  server-sse-multiple-streams
  ping
  tools-list
  resources-list
  prompts-list
  dns-rebinding-protection
)
SCENARIOS_2026_07_28=(
  server-stateless
  server-sse-multiple-streams
  http-header-validation
  caching
  sep-2164-resource-not-found
  input-required-result-unsupported-methods
  tools-list
  resources-list
  prompts-list
  dns-rebinding-protection
)

if nc -z 127.0.0.1 "$PORT" 2>/dev/null; then
  echo "port ${PORT} is already in use; stop that process or set PORT" >&2
  exit 1
fi

uv run opsdesk-server --transport http --port "$PORT" &
SERVER_PID=$!
# `uv run` spawns the server as a child process, so stop the children before uv itself.
trap 'pkill -P "$SERVER_PID" 2>/dev/null || true; kill "$SERVER_PID" 2>/dev/null || true' EXIT

# Check the server is still alive on every poll: a server that died at startup fails at once, and
# a stray process already listening on the port is not mistaken for OpsDesk.
started=0
for _ in $(seq 1 50); do
  if ! kill -0 "$SERVER_PID" 2>/dev/null; then
    wait "$SERVER_PID" || status=$?
    echo "server exited during startup (exit code ${status:-0}) before listening on port ${PORT}" >&2
    exit 1
  fi
  if nc -z 127.0.0.1 "$PORT" 2>/dev/null; then
    started=1
    break
  fi
  sleep 0.2
done
if [ "$started" -ne 1 ]; then
  echo "server did not start on port ${PORT}" >&2
  exit 1
fi

# run_scenarios SPEC_VERSION SCENARIO...
run_scenarios() {
  local spec_version="$1" scenario
  shift
  for scenario in "$@"; do
    echo "== ${spec_version} ${scenario}"
    npx -y "@modelcontextprotocol/conformance@${CONFORMANCE_VERSION}" server \
      --url "$URL" --spec-version "$spec_version" --scenario "$scenario" \
      --expected-failures tests/conformance/expected-failures.yml -o tests/conformance/results
  done
}

mkdir -p tests/conformance/results
run_scenarios 2025-11-25 "${SCENARIOS_2025_11_25[@]}"
run_scenarios 2026-07-28 "${SCENARIOS_2026_07_28[@]}"
