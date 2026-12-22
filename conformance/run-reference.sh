#!/bin/sh
# Runs the conformance suite against the reference server, a v0.4 server.
# Three full runs for PCP v0.4, each with every option and test hook the
# context supports: the personal context (with the work context as the
# second context), the work context (the one context without the change
# feed), and the team context with a second principal. Then it starts
# deliberately broken builds, each of which the suite must catch. Exits
# non-zero on any failure.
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
stop() {
  kill $SERVER; wait $SERVER 2>/dev/null || true
}
SERVER=
trap 'kill $SERVER 2>/dev/null || true' EXIT INT TERM
start

PERSONAL="--endpoint $BASE/dana/mcp --other-endpoint $BASE/acme-dana/mcp --profile personal"
WORK="--endpoint $BASE/acme-dana/mcp --other-endpoint $BASE/dana/mcp --profile personal"
TEAM="--endpoint $BASE/crew/mcp --other-endpoint $BASE/dana/mcp --second-login scout --private-partition private --profile team"
FULL="--allow-writes --allow-register --allow-load --revocation-wait 10"
hooks() {  # hooks <context>: the test hooks of that context
  echo "--connection-hook $BASE/$1/test/connections --changes-hook $BASE/$1/test/changes"
}

cd "$HERE"
"$PY" -m pcp_conformance self-check
echo "== personal context"
"$PY" -m pcp_conformance run $PERSONAL $FULL $(hooks dana)
echo "== work context (no change feed)"
"$PY" -m pcp_conformance run $WORK $FULL --connection-hook "$BASE/acme-dana/test/connections"
echo "== team context"
"$PY" -m pcp_conformance run $TEAM $FULL $(hooks crew)
stop

# Each deliberate violation must make the suite fail. A case is: the --break
# name, the requirement that must fail, and the context (personal or team).
OUT="$(mktemp)"
for case in "sensitive-leak SCOPE-02 personal" "audience AUTH-25 personal" "origin AUTH-06 personal" \
    "framing SEC-10 personal" \
    "conn-removal CONN-08 personal" "conn-leak CONN-13 personal" \
    "feed-removals MEM-34 personal" "feed-leak MEM-30 personal" \
    "alsoin-write SCOPE-09 team" "alsoin-leak SCOPE-10 team" \
    "partition-custody KEY-24 team" \
    "review-leak SCOPE-02 team" "review-reopen MEM-04 team" \
    "style-proposal MEM-21 team"; do
  set -- $case
  brk=$1 rid=$2 where=$3
  case "$where" in team) target="$TEAM $(hooks crew)" ;; *) target="$PERSONAL $(hooks dana)" ;; esac
  start --break "$brk"
  echo "== broken server ($brk): expecting $rid to fail"
  if "$PY" -m pcp_conformance run $target --allow-writes --only "$rid" >"$OUT" 2>&1; then
    cat "$OUT"; echo "the suite did not catch --break $brk"; exit 1
  fi
  grep "^FAIL *$rid " "$OUT" || { cat "$OUT"; echo "--break $brk did not fail $rid"; exit 1; }
  stop
done
echo "all mutation cases caught"
