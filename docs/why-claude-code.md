# Proč Claude Code, když máme Copilot Agent v IDE?

> Kontext: Copilot je v bance dostupný jen v IDE (VS Code, JetBrains), včetně nové **Agent Mode**, která umí číst/psát soubory a spouštět terminálové příkazy. Otázka: kde je ještě přidaná hodnota Claude Code?

## TL;DR

Copilot Agent je silný nástroj **uvnitř IDE**. Claude Code je **infrastruktura**, nejen plugin — běží v terminálu, dá se pouštět v CI, volá lokální MCP servery (Grafana, interní systémy), má headless režim pro automatizaci. Pro demo, které jste právě viděli, by Copilot Agent UC/04 neuměl zvládnout vůbec.

---

## 1. Headless / CLI / automatizovatelnost

| | Copilot Agent | Claude Code |
|---|---|---|
| Běží v IDE | ✅ | ✅ (via VS Code extension) |
| Běží v terminálu | ❌ | ✅ |
| Běží v CI pipeline | ❌ (vyžaduje IDE session) | ✅ (`claude -p "prompt"`) |
| Prompty versionované jako artefakt | Omezeně | ✅ (`docs/prompts.md` v gitu) |
| Automatizovatelné jako cron job | ❌ | ✅ |

**Konkrétně pro banku:** Chceš nightly regenerate test kolekce po změně OpenAPI? S Claude Code to je `claude -p "$(cat docs/prompts/regen.md)"` v GitHub Actions / Jenkins. S Copilotem potřebuješ vývojáře, co to každý ráno manuálně spustí.

## 2. Headless MCP orchestrace v uzavřeném ekosystému

Tohle je **největší rozdíl** a přímo relevantní pro to, co jste viděli v UC/04.

### Jak UC/04 funguje právě teď

V `.claude/settings.json`:

```json
{
  "mcpServers": {
    "grafana": {
      "command": "mcp-grafana",
      "args": ["--transport", "stdio"],
      "env": {
        "GRAFANA_URL": "http://localhost:3010",
        "GRAFANA_API_KEY": "${GRAFANA_SA_TOKEN}"
      }
    }
  }
}
```

Claude Code spustí lokální binary `mcp-grafana`, komunikuje s ním přes stdin/stdout, a ten binary volá Grafana HTTP API na `localhost:3010`. **Nic neopouští stroj.**

### Copilot Agent a MCP

GitHub přidal podporu MCP v Copilot Agent (2025). Takže **technicky ano**, lze. Ale:

- **Menší ekosystém hotových serverů** (Claude má jako tvůrce protokolu větší náskok v dostupných toolech).
- **Konfigurace per-IDE**, ne per-projekt. Claude Code má `.claude/settings.json` v gitu, takže celý tým sdílí stejný setup. Copilot MCP config bývá v user-level nastavení IDE.
- **Méně testovaná integrace** v enterprise prostředí.

### MCP v uzavřeném bankovním prostředí — jak to funguje

**Ano, plně funguje.** MCP server je lokální proces. Stdio transport = žádná síť. I HTTP transport lze směrovat na localhost nebo do VPN.

Typická architektura v bance:

```
Claude Code (localhost)
    ├── MCP server „jira-internal"       → interní Jira přes VPN
    ├── MCP server „confluence-internal"  → interní wiki
    ├── MCP server „oracle-db"            → read-only connection na interní DB
    ├── MCP server „splunk"               → čtení production logů
    └── MCP server „grafana-obs"          → čtení monitoring dashboardů
```

Jediný network hop ven = **LLM call na Anthropic API** (stejně jako u Copilotu na Microsoft/OpenAI). **Data ze zmíněných interních systémů neopouštějí banku** — MCP server vytáhne jen to, co Claude explicitně volá, a pošle mu to jako kontext v jednom promptu.

### Audit trail

Každé volání MCP toolu se loguje: kdy, jaký tool, jaké parametry, jaká odpověď. Pro compliance je to ideální — žádná „magická" integrace.

## 3. Model quality pro multi-step tasky

Copilot používá GPT-4o / GPT-4.1 / Claude Sonnet (podle subscription). Claude Code volá Claude Opus nebo Sonnet přímo.

- **Pro dlouhé chain-of-thought úlohy** (UC/03 maintenance, UC/04 interpretace dat) Claude Opus / Sonnet 4+ má tendenci být lepší v udržení konzistence napříč mnoha file edits.
- Copilot často **agresivně zkracuje kontext** (optimalizace latence v IDE), což může vést k nekonzistentním změnám napříč soubory.

Subjektivní, ale pro agentic workflows to pozoruji opakovaně.

## 4. Kontext na úrovni projektu: CLAUDE.md

- **Claude Code:** `CLAUDE.md` v kořeni + `CLAUDE.md` v podadresářích = hierarchické, per-folder konvence automaticky nahrané do kontextu.
- **Copilot:** `.github/copilot-instructions.md` existuje, ale je méně flexibilní (typicky jeden soubor, menší velikost).

Pro banku, kde má každý modul svoje konvence, je hierarchická struktura velký benefit.

## 5. File operations at scale

UC/02 vygeneroval 20+ souborů v konzistentní struktuře **v jedné operaci**.

Copilot Agent to taky umí, ale:
- Má **tendenci dělat změny interaktivně** (ukaž diff, potvrď, aplikuj, další soubor).
- Pro hromadnou generaci typicky **spotřebuje víc tokenů** kvůli opakovanému nahrávání kontextu.
- Limit concurrent file operations nižší (empirické).

## 6. Prompty jako versionované artefakty

Zásadní pro compliance a repeatability:

```
repo/
├── docs/
│   ├── prompts.md         ← verzované, auditovatelné prompty
│   └── use-cases.md
├── .claude/settings.json  ← MCP config, verzovaný s projektem
└── CLAUDE.md              ← konvence, verzované
```

Každý člen týmu dostane **identický setup** pouhým `git clone`. U Copilotu je MCP config + chat instrukce rozesetý po IDE nastaveních, harder to onboarding.

## 7. Cena / licence

- **Copilot:** per-seat flat fee, ~19 USD/user/měsíc Business.
- **Claude Code:** usage-based, API tokens. Pro intenzivní agentic práci může být dražší za jeden task, ale **neplatíš za neaktivní uživatele**.

Pro rutinního vývojáře Copilot levnější. Pro tester, který použije AI 5× týdně na větší task, Claude Code vychází podobně nebo lépe.

## 8. Ekonomika developera

Subjektivní, ale: Copilot v IDE je „co mi napovíš" nástroj. Claude Code je „co mi uděláš" nástroj. Pokud tester otevře IDE, naklikat si práci s Copilotem zabere stejně času jako to udělat sám. Pokud tester zadá Claude Code 5min prompt, může mezitím dělat review jiné PR, napsat ticket, jít na kávu.

---

## Co by Copilot v tomhle demu neuměl

1. **UC/04** — přečíst si sám Grafana dashboard a interpretovat. I kdybys přidal Grafana MCP do Copilot Agent, integrace v IDE je pro manažerský pitch ztracená (Copilot chce, abys seděl před kódem; Grafana nekouká do kódu).
2. **Headless běhy v CI.** `./scripts/run-tests.sh` by šlo, ale regenerace kolekce po změně OpenAPI přes Copilot nejde bez IDE session.
3. **Prompts.md jako sdílený zdroj pravdy.** Jde to obejít, ale ztrácí se komfort.

## Co Copilot zvládne líp

- **Inline autocomplete při psaní kódu** — tam nemá konkurenci.
- **Rychlé in-place edity** v jednom souboru.
- **Chat s kontextem aktivního souboru** při debugu.

---

## Co je MCP (Model Context Protocol)

Otevřený standard od Anthropic (listopad 2024) pro komunikaci mezi LLM klienty (Claude Code, Copilot, Cursor…) a externími systémy (DB, API, filesystem, monitoring).

### Analogie: USB pro AI

Před USB měla každá myš vlastní konektor. MCP dělá to samé pro AI integrace: **napiš konektor jednou, použij z libovolného klienta**.

### Technická esence

- **MCP server** = proces, který exposuje „tools" (funkce) a „resources" (read-only data).
- **MCP klient** (Claude Code) si při startu vyžádá seznam tools a může je volat jako funkce.
- **Transport:** stdio (localhost) nebo HTTP (remote).
- **Formát:** JSON-RPC 2.0, jednoduchý a auditovatelný.

### Co to znamená pro banku

1. **Lokální-first:** většina MCP serverů běží na localhost (stdio). Nic neopouští firewall bez explicitního rozhodnutí.
2. **Vendor-nezávislé:** napíšete MCP server pro interní systém (Jira, Splunk, Oracle…), funguje s Claude Code, Copilot, Cursor, Zed. Neuzamčeno na jednoho vendora.
3. **Granulární oprávnění:** každý tool MCP serveru má explicitní scope. Lze zalogovat/zakázat jednotlivé operace.
4. **Audit trail zdarma:** všechna volání jsou JSON-RPC na stdio/HTTP, triviálně logovatelné.
5. **Skladatelnost:** připojíte 5 MCP serverů a Claude si sám vybere ten pravý pro daný úkol (pro Jira ticket použije `jira-mcp`, pro metriky `grafana-mcp`, pro kód `filesystem`).

### Přidaná hodnota oproti „custom integraci"

Bez MCP:
```
Vyvíjíš custom wrapper okolo Grafany pro AI asistenta
→ vendor-specific (jen pro jeden AI produkt)
→ znovu napsat pro další nástroj
→ vlastní auth/audit layer
→ updatuješ když se API změní
```

S MCP:
```
Napíšeš MCP server jednou (třeba mcp-grafana existuje hotový)
→ funguje s Claude, Copilot, budoucí klienti
→ JSON-RPC standard = auditování zdarma
→ komunita aktualizuje oficiální servery
→ enterprise MCP registr (v plánu) = interní marketplace
```

### Příklady existujících MCP serverů (veřejných, open-source)

- `mcp-grafana` — to, co používáme v UC/04
- `mcp-atlassian` — Jira + Confluence
- `mcp-postgres` / `mcp-sqlite` — databáze
- `mcp-slack` — interní komunikace
- `mcp-github` — PRs, issues, diffs
- `mcp-filesystem` — standardní file operations
- desítky dalších v rejstříku modelcontextprotocol.io

Pro banku: většinu z nich lze forknout, upravit pro interní endpointy, a spustit v uzavřeném prostředí.

---

## Souhrn pro manažerský pitch

> Copilot je nástroj pro **vývojáře**, který zrychluje psaní kódu.
> Claude Code je **infrastruktura**, která zpřístupňuje agentic AI všem rolím v týmu — testerům, DevOps, analytikům — a integruje se s existujícími bankovními systémy přes MCP standard.
>
> V dnešním demu jste viděli MCP v akci: agent si **sám přečetl Grafana dashboard** a komentoval ho. Stejný pattern aplikujete na Jiru, Splunk, Confluence nebo cokoliv interního — a všechno zůstává za bankovním firewallem.
