# Demo prompty (k nakopírování do Claude Code)

Každá sekce je samostatný prompt pro odpovídající branch. Před spuštěním přepni:

```bash
git checkout <branch>
./scripts/start.sh     # stačí jednou na začátku, infra běží po celou dobu
```

---

## Prompt 1 — `uc/01-from-scratch`

```
Jsem tester a právě mi přistál nový task: vytvořit funkční testy pro MiniBank — REST API i frontend webovou aplikaci. API běží na http://localhost:4000, frontend na http://localhost:4001. Bearer token pro lokální prostředí je "dev-token".

Pro urychlení spusť ve stejné zprávě DVA paralelní subagent tasky (dva Task tool calls najednou). Každý pracuje nezávisle a vrátí mi výsledek.

**Agent A — Backend testy podle test analýzy**
Vstup: docs/test-analyza.docx (kompletní QA analýza — scope, validační pravidla, katalog test cases). Přečti dokument (lze přes python-docx) a vygeneruj základní funkční Bruno kolekci do bruno/minibank/ podle konvencí v CLAUDE.md. Pokryj:
- happy path pro každý endpoint v scope (accounts, transactions, cards),
- 3–5 klíčových negativních scénářů identifikovaných v analýze (invalid IBAN, invalid currency, missing auth, …).
Žádné hardcoded URL/tokeny — používej {{baseUrl}} a {{token}} z environments/local.bru.

**Agent B — Frontend testy (vlastní analýza)**
Pro FE žádný analytický dokument nemáme. Prozkoumej UI sám:
- Přečti frontend/index.html a frontend/app.js (najdeš tam data-testid selektory).
- Identifikuj hlavní user flows: login, seznam účtů, detail s transakcemi, vytvoření účtu, vytvoření transakce, logout.
- Vygeneruj základní Playwright testy do playwright/ pomocí fixtures z playwright/conftest.py (`page`, `logged_in_page`, `base_url`). Pokryj happy path pro každý flow + 1–2 negativní (neplatný token, validation error ve formuláři).

Po dokončení obou agentů (a teprve potom):
1. ./scripts/run-tests.sh — BE testy.
2. ./scripts/run-fe-tests.sh — FE testy.
3. Krátké shrnutí: co prošlo, co failuje, a co případně nebylo dostatečně popsané v analýze nebo v UI.
```

---

## Prompt 2 — `uc/02-spec-driven` (zúžená demo varianta — rychlá)

```
V api/openapi.yaml máš MiniBank REST API. Cílem je vygenerovat funkční Bruno kolekci POUZE pro resource "accounts" do bruno/minibank/accounts/. Transactions ani cards teď neřeš.

Postupuj podle konvencí v CLAUDE.md. Pokryj:
- happy path pro každý endpoint (list, get, create) — status, response schema check, latency budget 500 ms,
- 3 klíčové negativní scénáře: invalid IBAN pattern, invalid currency enum, missing Bearer token,
- 1 edge case: prázdný filtr / paginace boundary.

Používej {{baseUrl}} a {{token}} z environments/local.bru.

Po dokončení spusť ./scripts/run-tests.sh a ukaž mi report.
```

### Plná varianta (pokud máš víc času — ~3–5 min)

```
V api/openapi.yaml máš MiniBank REST API (účty, transakce, karty). Cílem je vygenerovat kompletní funkční Bruno kolekci do bruno/minibank/.

Postupuj podle konvencí v CLAUDE.md. Pro každý endpoint pokrej:
- happy path (status, response schema check, latency budget 500 ms),
- povinné negativní: invalid enum, missing required field, bad IBAN pattern, missing/bad auth,
- relevantní edge cases (paginace boundary, prázdný výsledek, dlouhé/krátké stringy).

Používej environment proměnné z environments/local.bru, žádné hardcoded URL ani tokeny.

Po dokončení spusť ./scripts/run-tests.sh a ukaž mi report.
```

---

## Prompt 3 — `uc/03-maintenance`

```
Přišla nám nová verze specifikace: api/openapi-v2.yaml. Nahradí api/openapi.yaml. Server se přepne do v2 módu skriptem ./scripts/switch-api-version.sh v2.

Postupuj v tomto pořadí:
1. Udělej strukturovaný diff v1 vs v2 — co přibylo, zmizelo, změnilo se nekompatibilně. Vypiš v bullet listu.
2. Aktualizuj Bruno kolekci v bruno/minibank/:
   - přidej / uprav testy pro nové chování,
   - přesuň zastaralé testy do bruno/minibank/archived/ (nesmaž je, ať je diff čitelný),
   - oprav rozbité requesty a asserty.
3. Přepiš api/openapi.yaml obsahem openapi-v2.yaml, smaž openapi-v2.yaml.
4. Přepni server na v2 (./scripts/switch-api-version.sh v2) a spusť ./scripts/run-tests.sh.
5. Ukaž mi git diff --stat a krátký summary, co se změnilo.

Důraz: pokud je změna breaking (přidané required pole), musí vzniknout JAK happy-path pro nový tvar, TAK negativní test, že bez toho pole vrací 400.
```

---

## Prompt 4 — `uc/04-reporting`

```
Nejdřív vygeneruj data pro Grafanu:
- Spusť ./scripts/run-tests.sh (normální běh, mělo by být zelené).
- Pak ./scripts/run-tests.sh --inject-flake (přidá 1 syntetický fail).
- Pak ještě jednou ./scripts/run-tests.sh --inject-flake.

Nyní přes Grafana MCP (mcp__grafana) otevři dashboard "API Health - MiniBank" (uid: minibank-api-health):
1. Zjisti aktuální pass rate, celkový počet requestů a počet failů (za posledních 10 min).
2. Identifikuj top 3 endpointy s nejvyšší p95 latencí (za posledních 6 h).
3. Který testname se nejčastěji objevuje ve fail bar chartu?
4. Je viditelný trend failů v čase?

Shrnutí napiš jako bullet list s konkrétními čísly z dashboardu a 2-3 doporučeními (např. „přidat retry na X", „prověřit pomalý endpoint Y", „asserty na test Z jsou moc přísné"). Žádné obecné fráze — jen to, co přímo plyne z dat.
```

---

## Tipy pro živé demo

- Mezi prompty neresetuj session — Claude si drží kontext co dělá.
- Pokud prompt 3 potřebuje viditelný diff, předem na papíru nebo v terminálu ukaž `diff api/openapi.yaml api/openapi-v2.yaml | head -40`.
- Po každém promptu nech Claude chvíli pracovat, nekomentuj průběh. Kontrola výstupu přichází po dokončení.
- Grafana si otevři ve druhém okně tabu, ať se na něj dá přepnout v průběhu prompt 4.
