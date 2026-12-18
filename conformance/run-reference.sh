#!/bin/sh
# Runs the conformance suite against the reference server: the personal
# context (with the work context as the second context), then the team
# context with a second principal, then the v0.4 checks: connections with the
# server's test hook, further partitions (also_in), and the change feed
# against a server started with the `changes` feature. Then it starts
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
TEAM="--endpoint $BASE/crew/mcp --second-login scout --private-partition private --profile team"
V04="--pcp-version 0.4 --allow-writes --allow-register"
CONN_HOOK="--connection-hook $BASE/dana/test/connections"
# Requirement ids new in v0.4, by the run that checks them.
CONN_IDS="CONN-01,CONN-02,CONN-03,CONN-04,CONN-05,CONN-06,CONN-07,CONN-08,CONN-09,CONN-11,CONN-13,CONN-17,CONN-26,CONN-28"
ALSO_IDS="SCOPE-08,SCOPE-09,SCOPE-10,SCOPE-11,SCOPE-12,SCOPE-13,SCOPE-14,SCOPE-15,SCOPE-16,SCOPE-17,SCOPE-18,MEM-23,MEM-24,AUD-07,KEY-23,KEY-24"
FEED_IDS="TOOL-21,MEM-25,MEM-26,MEM-27,MEM-28,MEM-29,MEM-30,MEM-31,MEM-32,MEM-33,MEM-34,MEM-35,MEM-36,MEM-37,MEM-39,MEM-40,MEM-41"

cd "$HERE"
"$PY" -m pcp_conformance self-check
echo "== personal context"
"$PY" -m pcp_conformance run $PERSONAL --allow-writes --allow-register --revocation-wait 10
echo "== work context"
"$PY" -m pcp_conformance run --endpoint "$BASE/acme-dana/mcp" --other-endpoint "$BASE/dana/mcp" \
  --profile personal --allow-writes --revocation-wait 10
echo "== team context"
"$PY" -m pcp_conformance run $TEAM --allow-writes --allow-register --allow-load --revocation-wait 10
echo "== connections (v0.4 checks, personal context, test connections from the hook)"
"$PY" -m pcp_conformance run $PERSONAL $V04 $CONN_HOOK --only "$CONN_IDS,DISC-15"
echo "== further partitions (v0.4 checks, team context: also_in and a partition's own encryption)"
"$PY" -m pcp_conformance run $TEAM $V04 --only "$ALSO_IDS"
echo "== no change feed (v0.4 checks, personal context: also_in without partitions; the feed is not declared)"
"$PY" -m pcp_conformance run $PERSONAL $V04 --only "SCOPE-13,TOOL-21,TOOL-22"
stop

# The change feed is a v0.4 feature that the 0.3 discovery schema does not know,
# so the server declares it only when asked to.
start --feature changes
echo "== change feed (v0.4 checks, personal context, with the connection and changes hooks)"
"$PY" -m pcp_conformance run $PERSONAL $V04 $CONN_HOOK --changes-hook "$BASE/dana/test/changes" --only "$FEED_IDS,CONN-33"
echo "== change feed (v0.4 checks, team context: partitions, review, a second principal)"
"$PY" -m pcp_conformance run $TEAM $V04 --changes-hook "$BASE/crew/test/changes" --only "$FEED_IDS"
stop

# Each deliberate violation must make the suite fail. A case is: the --break
# name, the requirement that must fail, the context (personal or team), and
# further options for the run.
OUT="$(mktemp)"
for case in "sensitive-leak SCOPE-02 personal" "audience AUTH-25 personal" "origin AUTH-06 personal" \
    "framing SEC-10 personal" \
    "conn-removal CONN-08 personal $V04 $CONN_HOOK" "conn-leak CONN-13 personal $V04 $CONN_HOOK" \
    "feed-removals MEM-34 personal $V04" "feed-leak MEM-30 personal $V04" \
    "alsoin-write SCOPE-09 team $V04" "alsoin-leak SCOPE-10 team $V04" \
    "partition-custody KEY-24 team $V04"; do
  set -- $case
  brk=$1 rid=$2 where=$3; shift 3
  case "$brk" in feed-*) feature="--feature changes" ;; *) feature="" ;; esac
  case "$where" in team) target="$TEAM" ;; *) target="$PERSONAL" ;; esac
  start --break "$brk" $feature
  echo "== broken server ($brk): expecting $rid to fail"
  if "$PY" -m pcp_conformance run $target --allow-writes --only "$rid" "$@" >"$OUT" 2>&1; then
    cat "$OUT"; echo "the suite did not catch --break $brk"; exit 1
  fi
  grep "^FAIL *$rid " "$OUT" || { cat "$OUT"; echo "--break $brk did not fail $rid"; exit 1; }
  stop
done
echo "all mutation cases caught"
