#!/usr/bin/env bash
set -Eeuo pipefail
umask 077
cd "$(dirname "$0")/../.."
report_dir="${1:-$(mktemp -d)}"
mkdir -p "$report_dir"
scratch=$(mktemp -d)
project="tbsmoke-$(basename "$scratch" | tr '[:upper:]' '[:lower:]' | tr -cd '[:alnum:]')"
restored="${project}-restore"
export TUTORBRIDGE_SMOKE_IMAGE="$project:local"
cat > "$scratch/isolated.yaml" <<'YAML'
services:
  app:
    image: ${TUTORBRIDGE_SMOKE_IMAGE}
    ports: !reset []
YAML
compose() {
  local target=$1
  shift
  docker compose -p "$target" -f compose.yaml -f "$scratch/isolated.yaml" "$@"
}
cleanup() {
  local result=$?
  trap - EXIT
  for target in "$project" "$restored"; do
    if [[ $result != 0 ]]; then
      compose "$target" logs --no-color app > "$report_dir/$target.log" 2>&1 || true
    fi
    compose "$target" down --volumes --remove-orphans >&2 || result=1
  done
  docker image rm "$TUTORBRIDGE_SMOKE_IMAGE" >/dev/null 2>&1 || true
  rm -rf "$scratch"
  exit "$result"
}
trap cleanup EXIT

probe() {
  local target=$1 phase=$2
  shift 2
  # All HTTP requests originate within this app container. The test publishes no ports.
  compose "$target" exec -T app sh -c 'cat >/tmp/tb-container-probe.py' < scripts/final/container_probe.py
  compose "$target" exec -T app python /tmp/tb-container-probe.py "$phase" "$@"
}
{
  echo "Source commit: $(git rev-parse HEAD)"
  docker compose version
  compose "$project" up --build --wait --wait-timeout 60
  before=$(compose "$project" ps -q app)
  [[ -z $(docker port "$before") ]]
  image=$(docker inspect --format '{{.Image}}' "$before")
  docker image inspect --format 'Image {{.Id}} ({{.Architecture}}): {{.Size}} bytes' "$image"
  probe "$project" seed > "$scratch/fixture.json"

  compose "$project" up --force-recreate --wait --wait-timeout 60
  after=$(compose "$project" ps -q app)
  [[ "$before" != "$after" && -z $(docker port "$after") ]]
  probe "$project" persistence < "$scratch/fixture.json"

  backup_start=$SECONDS
  compose "$project" exec -T app python /app/tools/sqlite_recovery.py backup > "$scratch/backup.sqlite3"
  echo "Backup duration (whole seconds): $((SECONDS - backup_start))"
  test -s "$scratch/backup.sqlite3"
  restore_start=$SECONDS
  # Use the tested image in the separate restore project without publishing a port.
  compose "$restored" run --rm --no-deps -T app python /app/tools/sqlite_recovery.py restore < "$scratch/backup.sqlite3"
  compose "$restored" up --no-build --wait --wait-timeout 60
  probe "$restored" restore < "$scratch/fixture.json"
  echo "Restore, readiness and verification duration (whole seconds): $((SECONDS - restore_start))"
  echo "PASS: build, readiness, recreation, backup and restore"
} 2>&1 | tee "$report_dir/summary.txt"
