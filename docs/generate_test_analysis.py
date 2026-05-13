"""Generator test analyzy pro MiniBank API -> docs/test-analyza.docx"""
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH

doc = Document()

# --- Page setup ---
for section in doc.sections:
    section.top_margin = Cm(2)
    section.bottom_margin = Cm(2)
    section.left_margin = Cm(2.2)
    section.right_margin = Cm(2.2)

styles = doc.styles
normal = styles["Normal"]
normal.font.name = "Calibri"
normal.font.size = Pt(11)

def H1(text):
    p = doc.add_heading(text, level=1)
    return p

def H2(text):
    p = doc.add_heading(text, level=2)
    return p

def P(text, bold=False):
    p = doc.add_paragraph()
    run = p.add_run(text)
    run.bold = bold
    return p

def BULLET(items):
    for it in items:
        doc.add_paragraph(it, style="List Bullet")

def TABLE(headers, rows):
    t = doc.add_table(rows=1, cols=len(headers))
    t.style = "Light Grid Accent 1"
    hdr = t.rows[0].cells
    for i, h in enumerate(headers):
        hdr[i].text = h
        for run in hdr[i].paragraphs[0].runs:
            run.bold = True
    for row in rows:
        cells = t.add_row().cells
        for i, v in enumerate(row):
            cells[i].text = str(v)
    doc.add_paragraph()

# =========================================================
# TITULNI STRANA
# =========================================================
title = doc.add_paragraph()
title.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = title.add_run("Test analýza\nMiniBank REST API – verze v1")
r.bold = True
r.font.size = Pt(22)

meta = doc.add_paragraph()
meta.alignment = WD_ALIGN_PARAGRAPH.CENTER
meta.add_run(
    "Podklady pro funkční testování\n"
    "Autor: QA tým  |  Datum: 13. 5. 2026  |  Verze dokumentu: 1.0\n"
    "Cílový build: MiniBank API v1 (json-server + custom middleware)\n"
).italic = True

# =========================================================
# 1. UVOD A KONTEXT
# =========================================================
H1("1. Úvod a kontext")
P(
    "Tento dokument je vstupní analýzou pro funkční testování REST API služby "
    "MiniBank ve verzi v1. Cílem analýzy je popsat předmět testování, "
    "identifikovat rizika, navrhnout strategii pokrytí a připravit konkrétní "
    "podklady (testovací případy, datové sady, prostředí) pro automatizovanou "
    "implementaci v nástroji Bruno. Dokument vychází z přímého průzkumu "
    "běžící instance (probe API + analýza zdrojového kódu), protože k API "
    "v této fázi neexistuje veřejná OpenAPI specifikace ani závazná "
    "dokumentace."
)
P(
    "Testování probíhá v uzavřeném vývojovém prostředí bez přístupu na "
    "internet, na lokálně běžící instanci API. Výsledky testů jsou ukládány "
    "do InfluxDB a vizualizovány v Grafaně; report je tedy automaticky "
    "součástí stejné pipeline."
)

H2("1.1 Cíl testování")
BULLET([
    "Ověřit, že MiniBank API v1 splňuje funkční požadavky pro správu "
    "účtů, transakcí a karet.",
    "Pokrýt jak pozitivní (happy path), tak negativní scénáře "
    "(validace vstupů, autentizace, chybové stavy).",
    "Vytvořit udržovatelnou regresní sadu, kterou lze opakovaně spouštět "
    "v rámci CI a reportovat do Grafany.",
    "Zajistit, že případné rozdíly mezi v1 a budoucí v2 (měny, "
    "povinné parametry, zrušené endpointy) budou snadno detekovatelné.",
])

H2("1.2 Referenční prostředí")
TABLE(
    ["Parametr", "Hodnota"],
    [
        ["Base URL", "http://localhost:4000"],
        ["Base path", "/api/v1"],
        ["Autentizace", "HTTP header Authorization: Bearer dev-token"],
        ["Formát dat", "JSON (UTF-8)"],
        ["Backend", "json-server + custom middleware (Node.js)"],
        ["Trvalost dat", "soubor api/db.json (přežívá restart kontejneru)"],
        ["Testovací nástroj", "Bruno CLI (bru run)"],
        ["Reporting", "InfluxDB → Grafana dashboard"],
    ],
)

# =========================================================
# 2. PREDMET TESTOVANI
# =========================================================
H1("2. Předmět testování")
P(
    "Z průzkumu zdrojového kódu (api/server.js) a obsahu databáze "
    "(api/db.json) vyplývá, že API exponuje tři hlavní zdroje: účty "
    "(accounts), transakce (transactions) a platební karty (cards). "
    "Níže je přehled identifikovaných endpointů a jejich známého chování."
)

H2("2.1 Endpointy ve scope")
TABLE(
    ["Metoda", "Cesta", "Popis", "Zdroj zjištění"],
    [
        ["GET", "/api/v1/accounts", "Seznam účtů (json-server default)", "rewriter v server.js"],
        ["GET", "/api/v1/accounts/:id", "Detail účtu", "rewriter v server.js"],
        ["POST", "/api/v1/accounts", "Vytvoření účtu + validace", "validateAccount middleware"],
        ["GET", "/api/v1/accounts/:id/transactions", "Seznam transakcí účtu, filtry from/to", "explicitní handler"],
        ["POST", "/api/v1/accounts/:id/transactions", "Založení transakce na účtu", "explicitní handler"],
        ["GET", "/api/v1/cards", "Seznam karet", "rewriter"],
        ["GET", "/api/v1/cards/:id", "Detail karty", "rewriter"],
        ["POST", "/api/v1/cards", "Vytvoření karty (jen v1, v v2 vrací 410)", "podmíněný handler"],
        ["GET", "/", "Servisní info (název služby a verze)", "fallback middleware"],
    ],
)

H2("2.2 Datový model (zjištěný z db.json)")
P(
    "Účet (Account): id, iban, owner, currency, balance, createdAt. "
    "Transakce (Transaction): id, accountId, amount, currency, "
    "counterpartyIban, purpose, createdAt. "
    "Karta (Card): id, accountId, holderName, type, createdAt."
)

H2("2.3 Validační pravidla (závazná pro v1)")
BULLET([
    "Účet – IBAN: musí odpovídat regexu ^[A-Z]{2}\\d{2}[A-Z0-9]{11,30}$.",
    "Účet – měna: pouze CZK, EUR nebo USD.",
    "Účet – zůstatek: typ number, hodnota ≥ 0.",
    "Účet – vlastník: povinný string.",
    "Transakce – částka: povinný number (může být záporná = výběr).",
    "Transakce – měna: pouze CZK, EUR, USD; v1 NEMÁ pole purpose jako povinné.",
    "Transakce – counterpartyIban: musí projít stejnou IBAN regex validací.",
    "Karta – vyžaduje accountId a holderName; typ defaultně DEBIT.",
    "Globálně – chybějící nebo nesprávný Bearer token → HTTP 401.",
])

# =========================================================
# 3. RIZIKA
# =========================================================
H1("3. Analýza rizik")
P(
    "Vzhledem k tomu, že MiniBank je demo API postavené na json-serveru, "
    "část obvyklých rizik (např. concurrent writes, retry, idempotence) "
    "není primárním cílem testování. Přesto identifikujeme oblasti, kde "
    "je třeba zvýšenou pozornost při návrhu testů a regresi."
)
TABLE(
    ["#", "Riziko", "Dopad", "Pravděp.", "Mitigace v testech"],
    [
        ["R1", "Mezera v validaci IBAN (např. lowercase písmena projdou jinak)", "Špatná data v DB", "Stř.", "Negativní testy s lowercase/short IBAN"],
        ["R2", "Tichý úspěch při neexistujícím účtu v transakci", "Ztracené tx", "Nízká", "Test POST tx na neexist. accountId → 404"],
        ["R3", "Změna kontraktu měn (v2 přidává GBP)", "Regrese v klientech", "Stř.", "Explicitní test, že GBP v1 vrací 400"],
        ["R4", "Odstranění POST /cards ve v2", "Klient padá", "Vys.", "Verzovaný test – v1: 201, v2: 410"],
        ["R5", "Filtr from/to v transakcích – v2 mění názvy na dateFrom/dateTo", "Nesprávné filtrované sady", "Stř.", "Test obou variant, soft-fail na neaktivní"],
        ["R6", "Autentizace povolí prázdný token, jen kontroluje prefix", "Bezp. díra", "Nízká", "Negativní testy: prázdný Bearer, jiný token, no header"],
        ["R7", "Záporný balance při založení účtu", "Inkonzistence", "Nízká", "Negativní test balance=-1 → 400"],
        ["R8", "Datový reset mezi run-y (db.json se mění)", "Nestabilita testů", "Vys.", "Reset přes scripts/reset-metrics.sh nebo unique IBAN per run"],
    ],
)

# =========================================================
# 4. STRATEGIE TESTOVANI
# =========================================================
H1("4. Testovací strategie")

H2("4.1 Úrovně a typy testů")
BULLET([
    "Smoke – ověření základní dostupnosti API a autentizace (běží jako první v pipeline).",
    "Funkční – CRUD operace nad účty, transakcemi a kartami; pozitivní a negativní varianty.",
    "Kontraktové – kontrola HTTP statusů, povinných polí v odpovědi, struktur JSON.",
    "Regresní – kompletní sada spouštěná na každém PR; vstup do reportingu v Grafaně.",
    "Verzové – cílené srovnání chování v1 vs v2 (oddělené Bruno kolekce nebo env soubory).",
])

H2("4.2 Přístup k pokrytí")
P(
    "Pokrytí navrhujeme podle techniky ekvivalenčních tříd a hraničních "
    "hodnot. Pro každé validační pravidlo definujeme alespoň jeden "
    "pozitivní (uvnitř třídy) a jeden negativní (mimo třídu) případ; "
    "u numerických hodnot (balance, amount) přidáme hraniční hodnoty "
    "(0, -1, velmi velké číslo). Pro IBAN testujeme: validní CZ, validní DE, "
    "lowercase, příliš krátký, prázdný, jiný formát."
)

H2("4.3 Exit kritéria")
BULLET([
    "100 % testů ze smoke a kontraktové sady prochází.",
    "≥ 95 % funkčních testů prochází; všechny failury jsou ticketované.",
    "Žádný otevřený blocker proti R4 (verzování /cards) a R6 (autentizace).",
    "Dashboard v Grafaně ukazuje stabilní zelený trend ve 3 po sobě jdoucích runech.",
])

# =========================================================
# 5. TESTOVACI PRIPADY
# =========================================================
H1("5. Sada testovacích případů")
P(
    "Níže je výchozí katalog testů pro Bruno kolekci bruno/minibank/. "
    "Každý případ má unikátní ID, kterým bude označen i v Bruno test souboru "
    "(přes meta.name). Datové předpoklady odkazují na záznamy v db.json."
)

H2("5.1 Autentizace")
TABLE(
    ["ID", "Scénář", "Vstup", "Očekávaný stav"],
    [
        ["AUTH-01", "Validní token", "Authorization: Bearer dev-token", "200 OK"],
        ["AUTH-02", "Chybějící header", "(žádný Authorization)", "401, error=unauthorized"],
        ["AUTH-03", "Nesprávný token", "Bearer wrong", "401, error=unauthorized"],
        ["AUTH-04", "Bez prefixu Bearer", "Authorization: dev-token", "401, error=unauthorized"],
        ["AUTH-05", "Prázdný token", "Bearer (prázdný)", "401 (ověřit, že middleware nepustí)"],
    ],
)

H2("5.2 Účty")
TABLE(
    ["ID", "Scénář", "Očekávaný stav"],
    [
        ["ACC-01", "GET seznam účtů – min. 10 záznamů (acc_001…acc_010)", "200, array, length ≥ 10"],
        ["ACC-02", "GET detail existujícího acc_001", "200, owner = 'Alice Nováková'"],
        ["ACC-03", "GET detail neexistujícího acc_999", "404"],
        ["ACC-04", "POST – validní účet (CZK, IBAN CZ…, balance 0)", "201, vrácen objekt s id"],
        ["ACC-05", "POST – chybný IBAN (lowercase)", "400, field=iban"],
        ["ACC-06", "POST – chybný IBAN (krátký)", "400, field=iban"],
        ["ACC-07", "POST – nepodporovaná měna GBP (v1)", "400, field=currency"],
        ["ACC-08", "POST – záporný balance", "400, field=balance"],
        ["ACC-09", "POST – chybí owner", "400, field=owner"],
        ["ACC-10", "POST – minimální validní balance (0)", "201"],
    ],
)

H2("5.3 Transakce")
TABLE(
    ["ID", "Scénář", "Očekávaný stav"],
    [
        ["TX-01", "GET transakce existujícího účtu", "200, items + total"],
        ["TX-02", "GET transakce neexistujícího účtu", "404"],
        ["TX-03", "GET s filtrem from (v1) – v rozsahu", "200, all createdAt ≥ from"],
        ["TX-04", "GET s filtrem dateFrom (v2 klíč) – ve v1 musí být ignorováno", "200, vrátí celou množinu"],
        ["TX-05", "POST validní příjem", "201, amount > 0"],
        ["TX-06", "POST validní výběr (záporná částka)", "201, amount < 0"],
        ["TX-07", "POST – chybí amount", "400, field=amount"],
        ["TX-08", "POST – amount jako string", "400, field=amount"],
        ["TX-09", "POST – neplatný counterpartyIban", "400, field=counterpartyIban"],
        ["TX-10", "POST – v1 BEZ purpose – musí projít", "201"],
        ["TX-11", "POST na neexistující účet", "404"],
    ],
)

H2("5.4 Karty (jen v1)")
TABLE(
    ["ID", "Scénář", "Očekávaný stav"],
    [
        ["CARD-01", "GET seznam karet", "200, min. 3 karty"],
        ["CARD-02", "POST validní karta DEBIT", "201, type = DEBIT"],
        ["CARD-03", "POST validní karta CREDIT", "201, type = CREDIT"],
        ["CARD-04", "POST – chybí accountId", "400"],
        ["CARD-05", "POST – chybí holderName", "400"],
        ["CARD-06", "Kontrola pro v2: stejný request vrací 410", "410, error=gone"],
    ],
)

# =========================================================
# 6. DATA
# =========================================================
H1("6. Testovací data")
P(
    "Pro běh sady se spoléháme na statická data v api/db.json, ale POST "
    "operace mohou data postupně modifikovat. Strategie pro udržení "
    "stability:"
)
BULLET([
    "Smoke testy nikdy nemodifikují data, čtou pouze acc_001 a první transakce.",
    "POST testy generují unikátní IBANy/holderName s timestampem v Bruno pre-request skriptu.",
    "Mezi runy lze data resetovat skriptem ./scripts/reset-metrics.sh (vrátí db.json do baseline).",
    "Pro vyšší izolaci je možné spouštět API ve dvou instancích (v1/v2) přes přepínač API_VERSION.",
])

P(
    "Předdefinované sadové vzorky (vhodné jako Bruno proměnné):"
)
TABLE(
    ["Proměnná", "Hodnota", "Použití"],
    [
        ["accountIdValid", "acc_001", "GET detail, GET tx, POST tx"],
        ["accountIdMissing", "acc_999", "negativní 404 testy"],
        ["ibanValidCZ", "CZ6508000000192000145399", "vzor pro POST účet (lze upravit poslední cifrou)"],
        ["ibanInvalidShort", "CZ65", "negativní test"],
        ["currencyV1OK", "CZK / EUR / USD", "POST účet, POST tx"],
        ["currencyV2Only", "GBP", "negativní v1, pozitivní v2"],
    ],
)

# =========================================================
# 7. AUTOMATIZACE
# =========================================================
H1("7. Implementace v Bruno")
P(
    "Každý testovací případ z kap. 5 odpovídá jednomu .bru souboru ve "
    "složce bruno/minibank/. Skupiny ID (AUTH, ACC, TX, CARD) tvoří "
    "podadresáře, díky čemuž je možné spouštět cíleně podmnožinu, např. "
    "bru run --folder accounts. Test bloky používají expect-based asserce, "
    "společné věci (token, baseUrl) jsou v environments/local.bru."
)
P(
    "Doporučená kostra testu pro POST účet (ACC-04):", bold=True
)
code = doc.add_paragraph()
code_run = code.add_run(
    'meta { name: ACC-04 valid account; type: http; seq: 4 }\n'
    'post { url: {{baseUrl}}/accounts; auth: bearer }\n'
    'auth:bearer { token: {{token}} }\n'
    'body:json { { "iban": "CZ6508000000192000145499",\n'
    '              "owner": "Test Owner",\n'
    '              "currency": "CZK",\n'
    '              "balance": 0 } }\n'
    'tests { test("status is 201", () => expect(res.getStatus()).to.equal(201));\n'
    '         test("id returned",  () => expect(res.getBody().id).to.exist); }'
)
code_run.font.name = "Consolas"
code_run.font.size = Pt(9)

# =========================================================
# 8. REPORTING
# =========================================================
H1("8. Reporting a monitorování")
P(
    "Výstup každého runu se pushuje do InfluxDB skriptem "
    "./scripts/run-tests.sh, který spočítá počet průchozích/failed/skipped "
    "testů a publikuje metriky s tagy collection a branch. Grafana dashboard "
    "(panel Failures) musí zobrazovat 0 i v případě, že daný run neobsahoval "
    "žádné failure (fix z commitu 0e275ec)."
)
BULLET([
    "Per-run zelený/červený status – panel Tests last run.",
    "Trend pass-rate v čase – panel Pass rate (7d).",
    "Top failing tests – tabulka, kterou QA prochází po neúspěšném runu.",
    "Alert: pokud 2 po sobě jdoucí runy mají failures > 0, ping do #qa.",
])

# =========================================================
# 9. HARMONOGRAM A DALSI KROKY
# =========================================================
H1("9. Harmonogram a další kroky")
TABLE(
    ["Fáze", "Výstup", "Termín"],
    [
        ["Schválení analýzy", "podepsaný dokument", "T+0"],
        ["Implementace AUTH + ACC testů", "bruno/minibank/auth, /accounts", "T+2 d"],
        ["Implementace TX a CARD testů", "bruno/minibank/transactions, /cards", "T+5 d"],
        ["Napojení na Grafana dashboard", "panely + alert pravidlo", "T+6 d"],
        ["Stabilizační run × 3", "zelený trend", "T+8 d"],
        ["Předání do regrese / CI", "scheduled run 1×denně", "T+10 d"],
    ],
)
P(
    "Po stabilizaci v1 sady přejdeme na use case uc/02-spec-driven, kde "
    "OpenAPI specifikace umožní rozšířit kolekci o systematicky generované "
    "negativní testy, a poté na uc/03-maintenance pro adaptaci na v2 "
    "(pole purpose povinné, měna GBP, /cards → 410, dateFrom/dateTo)."
)

# =========================================================
# 10. ZAVER
# =========================================================
H1("10. Závěr")
P(
    "MiniBank API v1 je z pohledu testování přehledná služba s jasně "
    "ohraničenou validační vrstvou. Navržená sada 30+ testovacích "
    "případů pokrývá všechny identifikované endpointy včetně negativních "
    "variant a verzových rozdílů. Po implementaci do Bruno kolekce a "
    "zapojení do InfluxDB/Grafana reportingu získá tým spolehlivý "
    "regresní signál, který bude přímo využitelný i pro následující "
    "use cases (spec-driven generování, maintenance při přechodu na v2)."
)

# --- Save ---
out = "/Users/mbabka/work/demo-ai/docs/test-analyza.docx"
doc.save(out)
print("OK", out)
