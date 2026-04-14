# Claude Code — demo funkčního testování REST API

Uzavřené demo (bez internetu) ukazující, jak agentic AI pomáhá testerům v bance:

1. **From scratch** — z URL k první kolekci.
2. **Spec-driven** — z OpenAPI + konvencí ke kompletní kolekci včetně negativních testů.
3. **Maintenance** — aktualizace testů při změně API.
4. **Reporting** — výsledky do Grafany; Claude si je sám přečte přes MCP.

Všechno lokálně: Bruno (funkční testy) → InfluxDB → Grafana. Testované API je vlastní json-server "MiniBank" (účty, transakce, karty).

## Rychlý start

```bash
# 1. Prereq (provádí se jednou, s internetem):
#    - docker images pulled, bruno CLI + mcp-grafana nainstalováno.
#    - Grafana SA token vygenerován a uložen v .env (viz .env.example).

# 2. Spuštění infra
./scripts/start.sh

# 3. První ověření
curl -s -H "Authorization: Bearer dev-token" http://localhost:4000/api/v1/accounts | jq 'length'
./scripts/run-tests.sh bruno/minibank   # projde jen pokud branch má kolekci

# 4. Demo prompty
cat docs/prompts.md
```

## Struktura

- `api/` — MiniBank: `server.js` (json-server + validace + auth), `openapi.yaml`, `db.json`.
- `infra/` — docker-compose + Grafana provisioning.
- `bruno/minibank/` — test kolekce (na `main` jen kostra; naplní ji jednotlivé uc branche).
- `scripts/` — start/stop infra, reset dat, Bruno → InfluxDB pipeline, přepínač API verze.
- `docs/` — `prompts.md`, `demo-script.md`, `architecture.md`.
- `.claude/settings.json` — MCP servery (Grafana), permissions.

## Branch mapa

- `main` — baseline infra.
- `uc/01-from-scratch` — bez OpenAPI, bez bohaté CLAUDE.md. Agent probe-uje API.
- `uc/02-spec-driven` — plné konvence + OpenAPI. Agent generuje kompletní kolekci.
- `demo/collection-ready` — snapshot po uc/02 (vstup pro uc/03 a uc/04).
- `uc/03-maintenance` — z `demo/collection-ready` + openapi-v2.yaml.
- `uc/04-reporting` — z `demo/collection-ready`. Claude čte Grafanu přes MCP.

Viz `docs/demo-script.md` pro minutovku 15min pitche.

## Licence / sensitive data

- Žádná produkční data. `db.json` obsahuje smyšlené účty a transakce.
- Token `dev-token` je jen pro lokální dev; není to secret.
- `.env` a případné Grafana tokeny jsou v `.gitignore`.
