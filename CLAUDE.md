# Claude context

Nový task. API běží na `http://localhost:4000`. Bearer token `dev-token`. Base path pravděpodobně `/api/v1/`. Dokumentace ani OpenAPI spec nemáme — vše musíš zjistit sám.

## Co je k dispozici

- `./scripts/start.sh` / `./scripts/stop.sh` — infra.
- `./scripts/run-tests.sh bruno/<collection>` — spustí Bruno kolekci a pushne výsledek do InfluxDB.
- Bruno CLI (`bru`) a `curl` jsou nainstalované.

## Jak se píše Bruno test

```
meta {
  name: nazev pozadavku
  type: http
  seq: 1
}

get {
  url: {{baseUrl}}/accounts
}

tests {
  test("status is 200", function() {
    expect(res.getStatus()).to.equal(200);
  });
}
```

Kolekce jsou v `bruno/`. Environment proměnné (`baseUrl`, `token`) jsou v `bruno/<collection>/environments/local.bru`.
