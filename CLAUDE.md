# Claude context

Nový task. API běží na `http://localhost:4000`. Frontend běží na `http://localhost:4001`. Bearer token `dev-token`. Base path pravděpodobně `/api/v1/`. Dokumentace ani OpenAPI spec nemáme — vše musíš zjistit sám.

## Co je k dispozici

- `./scripts/start.sh` / `./scripts/stop.sh` — infra.
- `./scripts/run-tests.sh bruno/<collection>` — spustí Bruno kolekci a pushne výsledek do InfluxDB.
- `./scripts/run-fe-tests.sh` — spustí Playwright (pytest) FE testy.
- Bruno CLI (`bru`), `curl`, `pytest-playwright` jsou nainstalované.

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

## Jak se píše Playwright (pytest) test

```python
def test_login(page, base_url):
    page.goto(base_url)
    page.get_by_test_id("token-input").fill("dev-token")
    page.get_by_test_id("login-btn").click()
    expect(page.get_by_test_id("view-accounts")).to_be_visible()
```

Testy patří do `playwright/`. Fixtures (`base_url`, `api_token`, `logged_in_page`) jsou v `playwright/conftest.py`. FE má `data-testid` atributy na klíčových elementech.
