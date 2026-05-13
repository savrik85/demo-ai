#!/usr/bin/env bash
# Spustí lokální infra pro demo: MiniBank API, InfluxDB, Grafana.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
cd "$ROOT_DIR/infra"

echo "[start] docker compose up -d"
docker compose up -d

echo "[start] waiting for MiniBank API on :4000 ..."
for i in {1..30}; do
  if curl -fsS -H "Authorization: Bearer dev-token" http://localhost:4000/api/v1/accounts >/dev/null 2>&1; then
    echo "[start] API ready"
    break
  fi
  sleep 1
  [ "$i" = "30" ] && { echo "[start] API did not become ready in 30s" >&2; exit 1; }
done

echo "[start] waiting for InfluxDB on :8086 ..."
for i in {1..30}; do
  if curl -fsS http://localhost:8086/ping >/dev/null 2>&1 || \
     curl -fsS -o /dev/null -w "%{http_code}" http://localhost:8086/ping | grep -q "204"; then
    echo "[start] InfluxDB ready"
    break
  fi
  sleep 1
  [ "$i" = "30" ] && { echo "[start] InfluxDB did not become ready in 30s" >&2; exit 1; }
done

echo "[start] waiting for Grafana on :3010 ..."
for i in {1..30}; do
  if curl -fsS http://localhost:3010/api/health >/dev/null 2>&1; then
    echo "[start] Grafana ready"
    break
  fi
  sleep 1
  [ "$i" = "30" ] && { echo "[start] Grafana did not become ready in 30s" >&2; exit 1; }
done

echo "[start] waiting for Frontend on :4001 ..."
for i in {1..30}; do
  if curl -fsS -o /dev/null http://localhost:4001/; then
    echo "[start] Frontend ready"
    break
  fi
  sleep 1
  [ "$i" = "30" ] && { echo "[start] Frontend did not become ready in 30s" >&2; exit 1; }
done

cat <<EOF

  Infra running.
    MiniBank API:  http://localhost:4000   (Bearer dev-token)
    Frontend:      http://localhost:4001
    InfluxDB:      http://localhost:8086   (db: bruno)
    Grafana:       http://localhost:3010   (admin / admin)

EOF
