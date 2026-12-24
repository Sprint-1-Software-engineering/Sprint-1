#!/usr/bin/env bash
# Build the real Docker app in a disposable Compose project, run the browser end-to-end tests against it, then
# remove the containers, network and data volume of that project (and only that project).
#
#   bash tests/e2e/run_docker.sh [report-directory]        (default: reports)
#
# Needs Docker Compose v2.24.4+, Python 3.12 with requirements-e2e.txt installed, and Chromium
# (`python -m playwright install chromium`). The developer's own Compose project and database are never used:
# the project name is generated (tbe2e-...), so its volume has a different name than the normal one.
set -Eeuo pipefail
cd "$(dirname "$0")/../.."
report_dir="${1:-reports}"
mkdir -p "$report_dir/e2e"
port="${TB_E2E_PORT:-$(python3 -c 'import socket; s = socket.socket(); s.bind(("127.0.0.1", 0)); print(s.getsockname()[1])')}"
project="tbe2e-$(date +%s)-${RANDOM}"
export TB_E2E_PORT="$port"
compose() { docker compose -p "$project" -f compose.yaml -f tests/e2e/compose.e2e.yaml "$@"; }

cleanup() {
  local result=$?
  trap - EXIT
  compose logs --no-color app > "$report_dir/e2e/service.log" 2>&1 || true
  compose down --volumes --remove-orphans >&2 || result=1
  exit "$result"
}
trap cleanup EXIT

{
  echo "Commit: $(git rev-parse HEAD)"
  echo "Pull request head: ${PR_HEAD_SHA:-none}"
  echo "Compose project: $project (disposable, removed with its volume at the end)"
  echo "Host port: $port"
  docker compose version
  python3 --version
} | tee "$report_dir/e2e/environment.txt"

compose up --build --wait --wait-timeout 120
# A database path left over in the shell must never be used for the container.
unset E2E_DATABASE_PATH
export BASE_URL="http://127.0.0.1:$port" E2E_COMPOSE_PROJECT="$project"
python3 tests/run_final_tests.py e2e --output "$report_dir"
