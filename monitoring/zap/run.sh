#!/usr/bin/env bash
# Dockerized OWASP ZAP headless scan runner.
#
# Usage:
#   ./run.sh before   # scan before remediation
#   ./run.sh after    # scan after remediation
#
# Requires the app stack to already be up (docker compose up -d) so
# backend/frontend hostnames resolve on the shared docker network.
set -euo pipefail
export MSYS_NO_PATHCONV=1

SCENARIO="${1:?Usage: run.sh <before|after>}"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
NETWORK="${LEDGR_NETWORK:-ledgr-api_default}"

rm -f "$SCRIPT_DIR/reports/zap-report.html" "$SCRIPT_DIR/reports/zap-report.json"

docker run --rm \
  --network "$NETWORK" \
  -v "$SCRIPT_DIR:/zap/wrk:rw" \
  -t zaproxy/zap-stable \
  zap.sh -cmd -autorun /zap/wrk/automation.yaml

OUT_DIR="$SCRIPT_DIR/reports/$SCENARIO"
mkdir -p "$OUT_DIR"
mv "$SCRIPT_DIR/reports/zap-report.html" "$OUT_DIR/zap-report.html"
mv "$SCRIPT_DIR/reports/zap-report.json" "$OUT_DIR/zap-report.json"

echo "Done. Reports in $OUT_DIR"
