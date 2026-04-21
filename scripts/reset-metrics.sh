#!/usr/bin/env bash
# Smaže metriky v InfluxDB (measurement bruno_request). Dashboard se vyprázdní.
# Použij mezi use cases během dema pro čistý start.
set -euo pipefail

INFLUX_URL="${INFLUX_URL:-http://localhost:8086}"
INFLUX_DB="${INFLUX_DB:-bruno}"

curl -s -X POST "$INFLUX_URL/query" \
  --data-urlencode "q=DROP MEASUREMENT bruno_request" \
  --data-urlencode "db=$INFLUX_DB" > /dev/null

echo "[reset-metrics] bruno_request smazán. Grafana dashboard je prázdný."
