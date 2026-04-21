#!/usr/bin/env bash
# Spustí Claude Code s exportovanými proměnnými z .env.
# Použití: ./scripts/claude.sh
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
cd "$ROOT_DIR"

if [ -f .env ]; then
  set -a
  # shellcheck disable=SC1091
  source .env
  set +a
fi

if [ -z "${GRAFANA_SA_TOKEN:-}" ]; then
  echo "[claude.sh] VAROVÁNÍ: GRAFANA_SA_TOKEN není nastaven — Grafana MCP nebude fungovat." >&2
fi

exec claude "$@"
