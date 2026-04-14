#!/usr/bin/env bash
# Přepne MiniBank API mezi v1 a v2 (pro uc/03 maintenance use case).
set -euo pipefail

VERSION="${1:-v1}"
if [[ "$VERSION" != "v1" && "$VERSION" != "v2" ]]; then
  echo "usage: $0 v1|v2" >&2
  exit 1
fi

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR/../infra"

API_VERSION="$VERSION" docker compose up -d api
echo "[switch] API restartnuto jako $VERSION"
