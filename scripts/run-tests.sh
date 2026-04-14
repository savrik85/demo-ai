#!/usr/bin/env bash
# Spustí Bruno kolekci, parsuje JSON výsledek a pushne metriky do InfluxDB.
#
# Usage:
#   ./scripts/run-tests.sh                       # spustí bruno/minibank
#   ./scripts/run-tests.sh bruno/minibank        # explicitní cesta ke kolekci
#   ./scripts/run-tests.sh --inject-flake        # k reálnému běhu přidá syntetický fail (pro demo)

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"

INJECT_FLAKE=0
COLLECTION="bruno/minibank"

for arg in "$@"; do
  case "$arg" in
    --inject-flake) INJECT_FLAKE=1 ;;
    -h|--help)
      sed -n '2,7p' "$0"
      exit 0
      ;;
    -*)
      echo "Unknown flag: $arg" >&2; exit 1 ;;
    *)
      COLLECTION="$arg" ;;
  esac
done

COLLECTION_DIR="$ROOT_DIR/$COLLECTION"
if [ ! -d "$COLLECTION_DIR" ]; then
  echo "[run-tests] Kolekce nenalezena: $COLLECTION_DIR" >&2
  exit 1
fi

REPORT="/tmp/bruno-result-$$.json"
RUN_ID="run_$(date +%s)"
INFLUX_URL="${INFLUX_URL:-http://localhost:8086}"
INFLUX_DB="${INFLUX_DB:-bruno}"

command -v bru >/dev/null 2>&1 || { echo "[run-tests] 'bru' CLI chybí. npm i -g @usebruno/cli" >&2; exit 1; }
command -v jq  >/dev/null 2>&1 || { echo "[run-tests] 'jq' chybí. brew install jq" >&2; exit 1; }

echo "[run-tests] bru run → $REPORT"
pushd "$COLLECTION_DIR" >/dev/null

BRU_EXIT=0
bru run --env local --reporter-json "$REPORT" || BRU_EXIT=$?

popd >/dev/null

if [ ! -s "$REPORT" ]; then
  echo "[run-tests] Bruno nevytvořil žádný report (exit=$BRU_EXIT). Fallback: collection je pravděpodobně prázdná." >&2
  rm -f "$REPORT"
  exit "$BRU_EXIT"
fi

echo "[run-tests] parsuji výsledek…"

# Normalize path: nahradit /acc_XXX, /tx_XXX, /card_XXX placeholderem :id
normalize_path() {
  echo "$1" \
    | sed -E 's#/(acc|tx|card)_[A-Za-z0-9_]+#/:id#g' \
    | sed -E 's#\?.*$##' \
    | sed -E 's#^https?://[^/]+##'
}

# Escape InfluxDB line-protocol tag value (commas, spaces, equals → backslash-prefix)
escape_tag() {
  echo "$1" | sed -E 's/([, =])/\\\1/g'
}

LINES_FILE=$(mktemp)
TS_NS=$(( $(date +%s) * 1000000000 ))

# Bruno 3.x JSON: top-level je pole iterací, každá má .results[].
# Zploštíme přes [.[].results[]] pro jednotný přístup.
FLAT=$(mktemp)
jq '[.[].results[]]' "$REPORT" > "$FLAT"
RESULTS_COUNT=$(jq -r 'length' "$FLAT")
echo "[run-tests] results: $RESULTS_COUNT"

for i in $(seq 0 $((RESULTS_COUNT - 1))); do
  METHOD=$(jq -r ".[$i].request.method // \"GET\"" "$FLAT")
  URL=$(jq -r    ".[$i].request.url    // \"\""    "$FLAT")
  STATUS=$(jq -r ".[$i].response.status // 0"      "$FLAT")
  RT=$(jq -r     ".[$i].response.responseTime // .[$i].runtime // 0" "$FLAT")
  TEST_NAME=$(jq -r ".[$i].test.filename // .[$i].suitename // \"unknown\"" "$FLAT")

  REQ_FAILED=$(jq -r  ".[$i].assertionResults[]? | select(.status==\"fail\") | .status" "$FLAT" | head -n1)
  TEST_FAILED=$(jq -r ".[$i].testResults[]?      | select(.status==\"fail\") | .status" "$FLAT" | head -n1)
  ERROR=$(jq -r       ".[$i].error // empty" "$FLAT")

  RESULT="pass"
  if [ -n "$REQ_FAILED" ] || [ -n "$TEST_FAILED" ] || [ -n "$ERROR" ]; then
    RESULT="fail"
  fi

  PATH_NORM=$(normalize_path "$URL")
  ENDPOINT="${METHOD}_${PATH_NORM}"
  ENDPOINT_ESC=$(escape_tag "$ENDPOINT")
  TEST_ESC=$(escape_tag "$(basename "$TEST_NAME" .bru)")

  # TS: ns_timestamp unique per request
  THIS_TS=$((TS_NS + i * 1000))

  printf 'bruno_request,endpoint=%s,method=%s,result=%s,test_name=%s,run_id=%s duration_ms=%s,status=%si %s\n' \
    "$ENDPOINT_ESC" "$METHOD" "$RESULT" "$TEST_ESC" "$RUN_ID" "$RT" "$STATUS" "$THIS_TS" \
    >> "$LINES_FILE"
done

if [ "$INJECT_FLAKE" = "1" ]; then
  FLAKE_TS=$((TS_NS + (RESULTS_COUNT + 1) * 1000))
  echo "[run-tests] --inject-flake: přidávám syntetický fail do InfluxDB"
  printf 'bruno_request,endpoint=GET_/api/v1/accounts/:id/transactions,method=GET,result=fail,test_name=synthetic-flake,run_id=%s duration_ms=820,status=500i %s\n' \
    "$RUN_ID" "$FLAKE_TS" >> "$LINES_FILE"
fi

# Push do InfluxDB (curl s retry)
if [ -s "$LINES_FILE" ]; then
  HTTP=$(curl -sS -o /tmp/influx-resp-$$.txt -w "%{http_code}" \
    -X POST "$INFLUX_URL/write?db=$INFLUX_DB&precision=ns" \
    --data-binary @"$LINES_FILE" || echo "000")
  if [ "$HTTP" != "204" ]; then
    echo "[run-tests] InfluxDB write failed (HTTP $HTTP):" >&2
    cat /tmp/influx-resp-$$.txt >&2 || true
    rm -f "$LINES_FILE" /tmp/influx-resp-$$.txt
    exit 1
  fi
  rm -f /tmp/influx-resp-$$.txt
fi

PASS=$(grep -c ',result=pass' "$LINES_FILE" || true)
FAIL=$(grep -c ',result=fail' "$LINES_FILE" || true)

rm -f "$LINES_FILE" "$FLAT"
rm -f "$REPORT"

echo
echo "  Run $RUN_ID: pass=$PASS fail=$FAIL"
echo "  Grafana: http://localhost:3010/d/minibank-api-health"
echo

exit $BRU_EXIT
