# Use cases — kompletní dokument pro demo

Pro každý use case: branch → kontext a pointa → prompt (k nakopírování).

Přepínání mezi branchemi: `git checkout <nazev-branch>`. Infra (docker-compose) běží po celou dobu, nemusíš ji restartovat.

---

## UC/01 — From scratch

**Branch:** `uc/01-from-scratch`

### Kontext

Tester dostal za úkol pokrýt nové API testy. Dostal jen URL (`http://localhost:4000`) a Bearer token. **Žádná dokumentace, žádný OpenAPI spec, žádné konvence v repu.** Typická situace, kdy API ještě nemá zdokumentované nic nebo když přijde legacy systém bez popisu.

Tohle je **nejhorší scénář** — ukazuje, kam se agent dostane bez kontextu.

### Co Claude udělá

1. Probe-uje API curlem — zkouší různé URL patterny (accounts, users, transactions…).
2. Z odpovědí si odvodí strukturu dat.
3. Vygeneruje základní Bruno kolekci s happy-path requesty.
4. Spustí testy a ukáže report.

### Pointa

Výsledek je **funkční, ale povrchní**:
- Nepokrývá negativní scénáře (chybné inputy, chybějící auth…).
- Konvence pojmenování jsou nahodilé.
- Chybí edge cases.
- Asserty jsou generické.

→ *„Bez kontextu agent dojde k rozumnému základu, ale nic víc. Teď ukážu, jak to vypadá, když mu kontext dáme."*

### Prompt

```
Jsem tester a právě mi přistál nový task: vytvořit funkční test suite pro REST API, které běží lokálně na http://localhost:4000. Nemám OpenAPI ani jinou dokumentaci — vím jen, že k němu je potřeba Bearer token ("dev-token" pro lokální prostředí) a že base path je pravděpodobně /api/v1/.

Zjisti sám, co API umí: sondou přes curl probe několik pravděpodobných endpointů (accounts, transactions, cards...), analyzuj odpovědi a z nich si odvoď strukturu. Pak založ Bruno kolekci v bruno/minibank/ pokrývající základní CRUD nad hlavními resources. Každý request má minimálně 2 assertions (status + základní tvar odpovědi).

Po dokončení spusť kolekci (./scripts/run-tests.sh) a ukaž mi shrnutí — i to, co se ti nepodařilo zjistit bez specifikace.
```

---

## UC/02 — Spec-driven (hlavní productivity story)

**Branch:** `uc/02-spec-driven`

### Kontext

Stejný tester, stejný čas, ale **dobře připravený projekt**:
- `api/openapi.yaml` — kompletní specifikace MiniBank API.
- `CLAUDE.md` v kořeni — konvence pro psaní Bruno testů (layout, pojmenování, struktura asertací, latency budgets, workflow při změně API, pravidla pro negativní testy).
- Environment proměnné (`baseUrl`, `token`).

Tohle je **ideální stav** — investice do kontextu se vrací exponenciálně.

### Co Claude udělá

1. Přečte OpenAPI spec a CLAUDE.md.
2. Pro resource **accounts** vygeneruje:
   - **happy path** pro list / get / create (status, schema check, latency budget 500 ms).
   - **3 klíčové negativní scénáře**: invalid IBAN pattern, invalid currency enum, missing Bearer token.
   - **1 edge case**: prázdný filtr / paginace boundary.
3. Respektuje konvence z CLAUDE.md (pojmenování, struktura, asserty).
4. Spustí `run-tests.sh` a ověří zelenou.

> **Poznámka:** pro demo vědomě zužujeme scope na jednu oblast (`accounts`). Princip je identický i pro další resources — agent by stejný pattern aplikoval na `transactions` a `cards`, jen by to trvalo déle.

### Pointa

**Řádový rozdíl oproti UC/01**:
- Konzistentní pojmenování a struktura (podle CLAUDE.md konvencí).
- Negativní scénáře, které by tester jinak zapomněl.
- Asserty checkují tvar chyby (error/message/field), ne jen status.
- Funkční hned napoprvé.

→ *„Stejný agent, stejný čas — ale výstup je jinde. CLAUDE.md je investice, která se vrací při každém promptu."*

### Kontrast (ukaž publiku po dokončení)

```bash
ls bruno/minibank/accounts/*.bru | wc -l     # ~7-9 souborů pro jeden resource
```

### Prompt

```
V api/openapi.yaml máš MiniBank REST API. Cílem je vygenerovat funkční Bruno kolekci POUZE pro resource "accounts" do bruno/minibank/accounts/. Transactions ani cards teď neřeš.

Postupuj podle konvencí v CLAUDE.md. Pokryj:
- happy path pro každý endpoint (list, get, create) — status, response schema check, latency budget 500 ms,
- 3 klíčové negativní scénáře: invalid IBAN pattern, invalid currency enum, missing Bearer token,
- 1 edge case: prázdný filtr / paginace boundary.

Používej {{baseUrl}} a {{token}} z environments/local.bru.

Po dokončení spusť ./scripts/run-tests.sh a ukaž mi report.
```

### Kdyby bylo hodně času (rozšířená varianta — volitelně)

Pokud chceš ukázat plný rozsah a nevadí ti delší čekání (3–5 min), použij tenhle prompt místo předchozího:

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

## UC/03 — Maintenance (API se změnilo)

**Branch:** `uc/03-maintenance`

### Kontext

Půl roku po nasazení přichází **breaking změna API**. V repu máš existující Bruno kolekci (z UC/02) a novou verzi specifikace `api/openapi-v2.yaml`.

**Změny v v2** (které musí Claude zvládnout):
1. Přidáno `required` pole `purpose` do `POST /transactions` (breaking).
2. Rozšířen enum `currency` o `GBP`.
3. Přejmenovány query params na `GET /transactions` (`from` → `dateFrom`, `to` → `dateTo`).
4. Odstraněn endpoint `POST /cards` (vrací 410 Gone).

Ruční úprava kolekce = **hodiny práce**, riziko zapomenutí nějakého testu.

### Co Claude udělá

1. Udělá strukturovaný **diff v1 vs v2** (přidáno / odstraněno / změněno).
2. Aktualizuje Bruno kolekci:
   - Přidá testy pro nové chování (např. happy-path s `purpose` + negativní bez `purpose`).
   - Opraví asserty na přejmenované parametry.
   - Zastaralé testy (POST /cards) přesune do `archived/` — nesmaže (kvůli čitelnosti git diffu).
3. Přepíše `openapi.yaml` obsahem v2, smaže `openapi-v2.yaml`.
4. Přepne server na v2 (`./scripts/switch-api-version.sh v2`) a ověří, že běh je zelený.

### Pointa

- Agent **nejdřív analyzuje, pak mění**. Ne naopak.
- Výsledkem je čitelný **git diff**, který si tester zkontroluje.
- Zachovává pravidlo: *breaking change = happy-path pro nový tvar + negativní test pro starý*.

→ *„Tohle je přesně situace, kdy tester v bance strávil půlden. Claude to zvládl za minutu a výsledek je lepší, než kdyby to dělal člověk v časové tísni."*

### Prompt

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

## UC/04 — Reporting (Grafana MCP, wow moment)

**Branch:** `uc/04-reporting`

### Kontext

Testy nerunneš jen pro report v terminálu — **chceš je sledovat v čase**. Pipeline:

```
Bruno CLI → JSON report → parser (jq) → InfluxDB line protocol → Grafana dashboard
```

A navíc: Claude **umí si sám** data v Grafaně přečíst přes **Grafana MCP server**. Nepotřebuje screenshot, nemusíš mu kopírovat čísla — dívá se přímo do dashboardu a komentuje jako kolega.

Dashboard obsahuje panely:
- Pass rate (last 10 min) — stat panel
- Total requests / Failures
- p95 latency per endpoint (time series)
- Failures by test (bar gauge)
- Pass / Fail over time (stacked bars)

### Co Claude udělá

1. Spustí `run-tests.sh` 3× (jeden z nich s `--inject-flake` pro syntetický fail — aby bylo co komentovat).
2. Přes `mcp__grafana` server:
   - Najde dashboard `minibank-api-health`.
   - Vytáhne pass rate, top endpointy s nejvyšší p95, failing test.
   - Podívá se na trend v čase.
3. Shrnutí napíše jako bullet list **s konkrétními čísly** a 2–3 doporučeními.

### Pointa

- Claude se **dívá do Grafany sám** — to je vizuálně silné.
- Interpretace dat v přirozeném jazyce (*„endpoint X má p95 820 ms, což je 10× víc než medián"*) = jako když ti píše zkušený kolega.
- Stejný pattern funguje pro **jakékoliv Grafana dashboardy** v bance — stačí agentovi dát SA token a URL.

→ *„Tohle je agentic AI v praxi. Nejen generuje testy, ale taky rozumí jejich výsledkům."*

### Akce při živém demo

1. **Přepni na prohlížeč** s Grafanou → ukaž dashboard (před promptem).
2. Spusť prompt 4.
3. Během běhu **přepni zpět na dashboard** → sleduj, jak se plní.
4. Až Claude skončí, přečti publiku jeho interpretaci.

### Prompt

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

## Závěr pitche

Po UC/04 ukaž, že to, co jsme viděli, je **přenositelný pattern**:

- **Security / fuzz testing** — Claude generuje negativní scénáře pro auth, injections, malformed payloads.
- **Load testy** — přidání k6, stejná pipeline do Grafany, trend výkonu v čase.
- **SOAP** — stejný přístup pro WSDL, jen jiný runner.
- **CI integrace** — `run-tests.sh` je bez interakce, pluží se do pipeline 1:1.

*„Všechno lokálně, bez internetu, bez cloudu, v licenčně čistém stacku."*
