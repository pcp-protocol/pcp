#!/bin/sh
# Runs the conformance suite against the reference server: the personal
# context (with the work context as the second context), then the team
# context with a second principal, then the v0.4 connection checks with the
# server's test hook. Exits non-zero on any failure.
# Usage: conformance/run-reference.sh [python]
set -eu
PY="${1:-python3}"
HERE="$(cd "$(dirname "$0")" && pwd)"
PORT="${PCP_REF_PORT:-8765}"
BASE="http://127.0.0.1:$PORT/pcp"

start() {  # start [extra server args...]
  "$PY" "$HERE/reference/server.py" --port "$PORT" --test-mode "$@" &
  SERVER=$!
  i=0
  until curl -fsS "http://127.0.0.1:$PORT/.well-known/pcp.json" >/dev/null 2>&1; do
    i=$((i + 1)); [ "$i" -gt 50 ] && { echo "reference server did not start"; exit 1; }
    sleep 0.2
  done
}
SERVER=
trap 'kill $SERVER 2>/dev/null || true' EXIT INT TERM
start

cd "$HERE"
"$PY" -m pcp_conformance self-check
echo "== personal context"
"$PY" -m pcp_conformance run --endpoint "$BASE/dana/mcp" --other-endpoint "$BASE/acme-dana/mcp" \
  --profile personal --allow-writes --allow-register --revocation-wait 10
echo "== work context"
"$PY" -m pcp_conformance run --endpoint "$BASE/acme-dana/mcp" --other-endpoint "$BASE/dana/mcp" \
  --profile personal --allow-writes --revocation-wait 10
echo "== team context"
"$PY" -m pcp_conformance run --endpoint "$BASE/crew/mcp" --second-login scout --private-partition private \
  --profile team --allow-writes --allow-register --allow-load --revocation-wait 10
echo "== connections (v0.4 checks, personal context, test connections from the hook)"
CONN_IDS="CONN-01,CONN-02,CONN-03,CONN-04,CONN-05,CONN-06,CONN-07,CONN-08,CONN-09,CONN-11,CONN-13,CONN-17,CONN-26,CONN-28"
"$PY" -m pcp_conformance run --endpoint "$BASE/dana/mcp" --other-endpoint "$BASE/acme-dana/mcp" \
  --pcp-version 0.4 --profile personal --allow-writes --allow-register \
  --connection-hook "$BASE/dana/test/connections" --only "$CONN_IDS,DISC-15"
kill $SERVER; wait $SERVER 2>/dev/null || true

# Each deliberate violation must make the suite fail.
HOOK="--pcp-version 0.4 --allow-register --connection-hook $BASE/dana/test/connections"
OUT="$(mktemp)"
for case in "sensitive-leak SCOPE-02" "audience AUTH-25" "origin AUTH-06" "framing SEC-10" \
    "conn-removal CONN-08 $HOOK" "conn-leak CONN-13 $HOOK"; do
  set -- $case
  brk=$1 rid=$2; shift 2
  start --break "$brk"
  echo "== broken server ($brk): expecting $rid to fail"
  if "$PY" -m pcp_conformance run --endpoint "$BASE/dana/mcp" --other-endpoint "$BASE/acme-dana/mcp" \
      --allow-writes --only "$rid" "$@" >"$OUT" 2>&1; then
    cat "$OUT"; echo "the suite did not catch --break $brk"; exit 1
  fi
  grep "^FAIL *$rid " "$OUT" || { cat "$OUT"; echo "--break $brk did not fail $rid"; exit 1; }
  kill $SERVER; wait $SERVER 2>/dev/null || true
done
echo "all mutation cases caught"
