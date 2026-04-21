#!/usr/bin/env bash
# Vrátí api/db.json do seed stavu. Restart nestačí — json-server zapisuje do COW layeru,
# takže musíme kontejner smazat a vytvořit znovu ze zdrojového image.
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR/../infra"
docker compose rm -fsv api >/dev/null
docker compose up -d api
sleep 2
COUNT=$(curl -s -H "Authorization: Bearer dev-token" http://localhost:4000/api/v1/accounts | jq 'length' 2>/dev/null || echo "?")
echo "[reset] API recreated, počet účtů: $COUNT (seed = 10)"
