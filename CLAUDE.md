# MiniBank — konvence projektu (čti před jakoukoli editací)

Tohle je demo repo pro předvedení, jak Claude Code pomáhá s funkčním testováním REST API v uzavřeném ekosystému banky. Každá branch `uc/*` demonstruje jiný use case.

## Rychlý přehled

- **Testované API:** MiniBank REST (lokální json-server) na `http://localhost:4000`. Base path `/api/v1`. Bearer token `dev-token`.
- **Specifikace:** `api/openapi.yaml` je zdroj pravdy. `api/openapi-v2.yaml` existuje jen pro maintenance use case (uc/03).
- **Test tool:** **Bruno** CLI (`bru`). Kolekce žije v `bruno/minibank/`.
- **Reporting:** `scripts/run-tests.sh` → InfluxDB → Grafana dashboard „API Health - MiniBank“ (`http://localhost:3000`).

## Infra

- `./scripts/start.sh` — zapne docker-compose (API, InfluxDB, Grafana), počká na healthy.
- `./scripts/stop.sh` — vypne.
- `./scripts/reset-data.sh` — restartuje API kontejner a tím vrátí `db.json` do seed stavu.
- `./scripts/switch-api-version.sh v1|v2` — přepne chování API mezi v1 a v2 (používá se v uc/03).
- `./scripts/run-tests.sh [collection]` — spustí Bruno kolekci + nahraje metriky do InfluxDB.
  - `--inject-flake` přidá syntetický fail událost (pro demo Grafany).

## Konvence pro Bruno testy

### Layout

```
bruno/minibank/
├── bruno.json                 # kolekce manifest
├── collection.bru             # sdílené auth a scripts
├── environments/
│   └── local.bru              # vars: baseUrl, token
├── accounts/                  # 1 složka = 1 resource
│   ├── list-accounts.bru
│   ├── get-account.bru
│   ├── create-account.bru
│   ├── neg-create-account-invalid-iban.bru
│   ├── neg-create-account-missing-auth.bru
│   └── ...
├── transactions/
└── cards/
```

### Pojmenování souborů

- `verb-resource.bru` — happy path (např. `list-accounts.bru`, `create-account.bru`).
- `neg-verb-resource-scenario.bru` — negativní/chybový (např. `neg-create-account-invalid-iban.bru`, `neg-get-account-missing-auth.bru`).
- `edge-verb-resource-scenario.bru` — edge case (např. `edge-list-accounts-empty.bru`).

### Struktura jednoho `.bru` souboru

```
meta {
  name: list accounts
  type: http
  seq: 1
}

get {
  url: {{baseUrl}}/accounts
  body: none
  auth: inherit
}

tests {
  test("status is 200", function() {
    expect(res.getStatus()).to.equal(200);
  });
  test("response is array", function() {
    expect(res.getBody()).to.be.an("array");
  });
  test("latency under 500ms", function() {
    expect(res.getResponseTime()).to.be.below(500);
  });
}
```

### Závazné requirements

1. **Žádné hardcoded URL ani tokeny.** Všechno přes `{{baseUrl}}` a `{{token}}` z `environments/local.bru`.
2. **Auth dědí z kolekce** (`auth: inherit`). Negativní testy na auth jsou výjimka — tam lokálně override nebo smaž Authorization header.
3. **Každý request má minimálně 3 asserty:**
   - status code,
   - alespoň jeden check struktury/obsahu odpovědi,
   - latency budget (happy path: 500 ms, negative: 1 000 ms).
4. **Response schema check:** pro happy path validuj klíčová pole odpovědi (typ, přítomnost). Není nutné full JSON Schema — dostatečné jsou cílené `expect(res.getBody().X).to.be.a('string')`.
5. **Negativní testy** kontrolují status i tvar chybového tělá (`{ error, message, field? }`).
6. **Idempotence:** Testy, které vytvářejí data (POST), nemají záviset na konkrétních ID. Generuj unikátní IBAN/owner, nebo resetuj data mezi běhy.
7. **Žádné skryté závislosti mezi requesty** uvnitř jedné složky. Pokud test potřebuje vytvořený zdroj, udělej to v jeho `pre-request` scriptu.

### Naming assertů

Popiš, co test tvrdí, ne *že* tvrdí. „status is 200" ✓, „test 1" ✗. Asserty čte člověk v Grafaně pod tagem `test_name`.

## Reporting — co skončí v InfluxDB

Skript `run-tests.sh` ukládá jeden bod na request do measurement `bruno_request`:

- **tags:** `endpoint` (např. `GET_/accounts/:id`), `method`, `result` (pass/fail), `test_name`, `run_id`.
- **fields:** `duration_ms` (float), `status` (integer).

Grafana dashboard (`minibank-api-health`) z toho počítá pass rate, p95 latence per endpoint, failure bar chart a pass/fail trend.

## Workflow při změně API

1. Agent **nejdřív** udělá diff specifikace (`api/openapi.yaml` vs nová verze).
2. Strukturovaně popíše přidané / odstraněné / změněné endpointy a pole.
3. Teprve pak upravuje `bruno/minibank/` — nejdřív přidá/upraví testy, potom smaže zastaralé (do `archived/`, ne přímý delete, kvůli přehlednosti v git diffu).
4. Po úpravách **spustí** `./scripts/run-tests.sh`. Pokud něco není zelené, rozhodne, jestli je to bug v testu nebo v API, a nahlásí.

## Důležité: uzavřený ekosystém

Demo běží **bez internetu** (kromě Claude samotného a localhost API). Nesmíš:
- stahovat balíčky za běhu (`npm install`, `brew install`…),
- volat `context7` ani jiný MCP, který fetchuje z webu,
- předpokládat dostupnost veřejných API (restful-api.dev atd.).

Všechno potřebné je pre-installed. Pokud narazíš na chybějící závislost, řekni — neinstaluj.
