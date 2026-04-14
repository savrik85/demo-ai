#!/usr/bin/env bash
# Vrátí api/db.json do původního stavu tím, že restartne kontejner (seed je součástí image).
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR/../infra"
docker compose restart api
echo "[reset] API kontejner restartován, db.json je znovu zaveden ze seedu v image."
