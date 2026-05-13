#!/usr/bin/env bash
# Spustí Playwright (pytest) FE testy proti běžícímu frontendu na :4001.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT/playwright"

export FE_BASE_URL="${FE_BASE_URL:-http://localhost:4001}"
export API_TOKEN="${API_TOKEN:-dev-token}"

# Sanity check that FE is reachable before launching browser
if ! curl -sf -o /dev/null "$FE_BASE_URL"; then
  echo "✖ FE není dostupný na $FE_BASE_URL — spusť ./scripts/start.sh"
  exit 1
fi

exec pytest "$@"
