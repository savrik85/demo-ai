# Architecture (EN)

## Components

```
┌────────────────────────────────────────────────────────────────┐
│  Claude Code  (local CLI, only internet hop)                   │
│    ├── serena MCP          (local FS navigation)               │
│    └── mcp-grafana MCP     ──┐                                 │
└────────────────────────────────┼───────────────────────────────┘
                                 │ stdio
                                 ▼
┌────────────────────────────────────────────────────────────────┐
│  docker-compose (minibank-demo)                                │
│                                                                │
│   ┌───────────────┐  ┌──────────────┐  ┌────────────────────┐ │
│   │  MiniBank API │  │   InfluxDB   │  │      Grafana       │ │
│   │  :4000        │  │  v1.8 :8086  │  │  11.3.0 :3000      │ │
│   │  json-server  │◀─┤   db=bruno   │◀─┤   provisioned      │ │
│   │  + validators │  │              │  │   dashboard        │ │
│   └───────────────┘  └──────────────┘  └────────────────────┘ │
└────────────────────────────────────────────────────────────────┘
             ▲                  ▲
             │                  │
          curl test       HTTP POST (line protocol)
             │                  │
             └─ bru run ─────┬──┘
                              │
                   scripts/run-tests.sh
                   (bru run → jq parse → curl push)
```

## Data flow

1. Bruno CLI (`bru run --reporter-json`) executes `.bru` requests against MiniBank API.
2. Each request captures: method, URL, status, response time, assertion outcomes.
3. `scripts/run-tests.sh` parses the JSON report via `jq`.
4. Script builds InfluxDB line protocol and `curl`s it to `http://localhost:8086/write?db=bruno`.
5. Grafana (provisioned datasource) reads from InfluxDB and renders the `api-health` dashboard.
6. Claude, via `mcp-grafana`, can list dashboards / query panels / read panel data.

## Version pinning

| Component | Version | Why |
|---|---|---|
| Node (base for API image) | 20-alpine | LTS, json-server 0.17 compatible |
| json-server | 0.17.4 | stable, widely used, supports middlewares |
| InfluxDB | 1.8 | native k6/curl write path, simple InfluxQL for Grafana |
| Grafana | 11.3.0 | latest minor with provisioning stable |
| Bruno CLI (`bru`) | ≥1.30 | text format v1 stable |
| mcp-grafana | latest release binary | from github.com/grafana/mcp-grafana |

## Closed ecosystem considerations

- All images pre-pulled and `docker compose build` done in setup window (with internet).
- `bru` and `mcp-grafana` installed as local binaries before demo.
- `context7` MCP disabled (performs web fetches).
- `serena` MCP operates on local filesystem, works offline.
- Demo traffic stays on `localhost` for everything except Claude API calls.

## Extensibility notes

- Adding **k6 load tests**: identical reporting path — k6 has native InfluxDB output with tag-based metrics. Dashboard would add panels grouped by `testid` tag.
- Adding **new API endpoints**: update `api/server.js`, `api/db.json`, `api/openapi.yaml`. Re-run `docker compose build api && docker compose up -d api`.
- Adding **SOAP**: swap Bruno for a SOAP-capable runner (e.g. Hurl with XML, or a custom node script) — the reporting pipeline (InfluxDB line protocol push) stays the same.
