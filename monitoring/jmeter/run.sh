#!/usr/bin/env bash
# Dockerized JMeter runner for the LEDGR load test plan.
#
# Usage:
#   LEDGR_GROUP_ID=<uuid> ./run.sh baseline
#   LEDGR_GROUP_ID=<uuid> ./run.sh optimized
#
# LEDGR_GROUP_ID defaults to the contents of group_id.txt (written by
# scripts/seed_bulk.py) if not set. Requires the app stack's docker-compose
# network to already be up (docker compose up -d) so the backend/frontend
# hostnames resolve.
set -euo pipefail

# Prevents Git Bash on Windows from mangling the /tests container path and
# the -v host:container mount into a bogus Windows path. No-op elsewhere.
export MSYS_NO_PATHCONV=1

SCENARIO="${1:?Usage: run.sh <baseline|optimized>}"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

GROUP_ID="${LEDGR_GROUP_ID:-$(cat "$SCRIPT_DIR/group_id.txt" 2>/dev/null || true)}"
if [ -z "$GROUP_ID" ]; then
  echo "ERROR: set LEDGR_GROUP_ID or run scripts/seed_bulk.py first (needs group_id.txt)." >&2
  exit 1
fi

NETWORK="${LEDGR_NETWORK:-ledgr-api_default}"

OUT_DIR="$SCRIPT_DIR/results/$SCENARIO"
rm -rf "$OUT_DIR/report"
rm -f "$OUT_DIR/results.csv"
mkdir -p "$OUT_DIR"

docker run --rm \
  --network "$NETWORK" \
  -v "$SCRIPT_DIR:/tests" \
  -w /tests \
  justb4/jmeter:5.5 \
  -n -t ledgr-test-plan.jmx \
  -l "results/$SCENARIO/results.csv" \
  -e -o "results/$SCENARIO/report" \
  -JgroupId="$GROUP_ID" \
  -JbackendHost="${LEDGR_BACKEND_HOST:-backend}" \
  -JbackendPort="${LEDGR_BACKEND_PORT:-8000}" \
  -JfrontendHost="${LEDGR_FRONTEND_HOST:-frontend}" \
  -JfrontendPort="${LEDGR_FRONTEND_PORT:-80}" \
  "${@:2}"

echo "Done. Results in $OUT_DIR"
