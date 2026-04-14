# Setup (s internetem, PŘED demem)

Projdi tohle **jednou**, ideálně den předtím. Demo samotné pak běží offline.

## 1. Prereq na stroji

- Docker Desktop (Engine 25+).
- Node.js 20+ a npm.
- `git`, `jq`, `curl`.

## 2. Nainstalovat Bruno CLI

```bash
npm install -g @usebruno/cli
bru --version
```

## 3. Nainstalovat Grafana MCP server

Binary z GitHub releases. Zvol podle platformy (macOS ARM v tomto případě):

```bash
MCP_VERSION="v0.4.0"   # zkontroluj aktuální na https://github.com/grafana/mcp-grafana/releases
curl -sL -o /tmp/mcp-grafana \
  "https://github.com/grafana/mcp-grafana/releases/download/${MCP_VERSION}/mcp-grafana-darwin-arm64"
chmod +x /tmp/mcp-grafana
sudo mv /tmp/mcp-grafana /usr/local/bin/mcp-grafana
mcp-grafana --version
```

## 4. Stáhnout Docker images

```bash
cd /Users/savrik/Projects/csob/claude-demo
docker pull influxdb:1.8
docker pull grafana/grafana:11.3.0
docker pull node:20-alpine
docker compose -f infra/docker-compose.yml build   # vybuilduje minibank-api:local s npm install
```

## 5. Nastartovat infra a vygenerovat Grafana token

```bash
./scripts/start.sh

# V prohlížeči: http://localhost:3010
#   login: admin / admin (po prvním přihlášení nastaví heslo — klidně nech admin)
#   Administration → Users and access → Service accounts → Add service account
#     name: claude-mcp, role: Viewer
#   Add service account token → Copy token
```

```bash
cat > .env <<EOF
GRAFANA_SA_TOKEN=glsa_vloz_sem_svuj_token
EOF
```

## 6. Smoke test

```bash
# API sanity
curl -s -H "Authorization: Bearer dev-token" http://localhost:4000/api/v1/accounts | jq 'length'
# → 10

# Bruno smoke run proti referenční kolekci
git checkout demo/collection-ready
./scripts/run-tests.sh
# → mělo by být pass=~30 fail=0 a v Grafaně "API Health - MiniBank" se objeví body

# Vrátit na main
git checkout main
```

## 7. Offline test (validace closed ecosystem)

```bash
# Vypnout Wi-Fi (nebo aspoň proxy), ale Docker nech běžet.
./scripts/stop.sh
./scripts/start.sh
./scripts/run-tests.sh bruno/minibank
# → stále projde

# Zapnout Wi-Fi (Claude Code potřebuje internet pro API).
```

## 8. Hotovo

Demo je připravené. Viz `docs/demo-script.md` pro minutovku.
