# Playwright (FE) testy

Pytest kostra pro frontend MiniBank na `http://localhost:4001`. Používá přímo `playwright.sync_api` (bez `pytest-playwright` pluginu — žádný extra install).

## Co je k dispozici

- `conftest.py` — fixtures `base_url`, `api_token`, `browser`, `context`, `page`, `logged_in_page`.
- `pytest.ini` — minimální config.
- Žádné testy zatím nejsou — Claude je doplní podle průzkumu UI.

## Spuštění

```bash
# headless (default)
./scripts/run-fe-tests.sh

# headed (vidím browser během běhu)
HEADED=1 ./scripts/run-fe-tests.sh

# konkrétní soubor
./scripts/run-fe-tests.sh test_accounts.py

# filtr podle názvu
./scripts/run-fe-tests.sh -k login
```

Pre-req:
- `playwright` Python balíček — nainstalovaný.
- Chromium — pokud chybí: `playwright install chromium`.

## Konvence

- `test_<resource>.py` — happy path (`test_accounts.py`, `test_transactions.py`).
- `test_neg_<resource>_<scenario>.py` — negativní (`test_neg_login_invalid_token.py`).
- Vždy používat `data-testid` selektory přes `page.get_by_test_id(...)` — odolné vůči změnám textu/CSS.
- Testy, které vytváří data (POST), generují unikátní IBAN/owner, nebo se po sobě uklízí přes API.

## Příklad testu

```python
from playwright.sync_api import expect


def test_login_shows_accounts(page, base_url):
    page.goto(base_url)
    page.get_by_test_id("token-input").fill("dev-token")
    page.get_by_test_id("login-btn").click()
    expect(page.get_by_test_id("view-accounts")).to_be_visible()
    expect(page.get_by_test_id("account-card").first).to_be_visible()
```
