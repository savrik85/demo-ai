# Demo minutovka (15 min)

## Před demem

- [ ] Wi-Fi aktivní pouze pro Claude API (ostatní firewall/VPN dovnitř banky blokuje — ověřit).
- [ ] `./scripts/start.sh` běží, Grafana dashboard načtený v záložce prohlížeče.
- [ ] `docs/prompts.md` otevřený v editoru / druhém okně.
- [ ] `git checkout main` (výchozí bod).
- [ ] Claude Code spuštěný v terminálu v `/Users/savrik/Projects/csob/claude-demo`.

## Minutovka

| Čas | Branch | Co dělám | Co říkám |
|-----|--------|----------|----------|
| 0–1 min | `main` | `git log --oneline --all --decorate` | Úvod: „Demo repo, jeden json-server simuluje bankovní API, celá infra v docker-compose, všechno běží offline. Ukážu čtyři typické situace testera." |
| 1–4 min | `uc/01-from-scratch` | `git checkout uc/01-from-scratch && claude` + Prompt 1 | „Tester dostal URL a nic víc. Claude si API sám osahá a postaví první happy-path kolekci." → Výstup zhodnotíme: **funkční, ale chybí negativní testy a konvence.** Zelený report v terminálu. |
| 4–8 min | `uc/02-spec-driven` | `git checkout uc/02-spec-driven && claude` + Prompt 2 | „Tenhle tester už má OpenAPI i CLAUDE.md s konvencemi. Stejný čas agenta, ale výsledek je řádově širší." → Ukážu `ls bruno/minibank/**/` počet souborů, kontrast s #1. Spustím run-tests, zelený report. |
| 8–12 min | `uc/03-maintenance` | `git checkout uc/03-maintenance && claude` + Prompt 3 | „Po půl roce přijde nová verze specifikace. Ruční úprava kolekce trvá hodiny. Claude udělá diff, upraví testy, spustí a dá mi shrnutí." → Ukážu git diff --stat na konci. |
| 12–15 min | `uc/04-reporting` | `git checkout uc/04-reporting && claude` + Prompt 4 | „Testy neskončí v terminálu. Všechno jde do Grafany, a co víc — Claude se do té Grafany umí podívat sám." → Přepnu tab na Grafanu, ukážu naplněný dashboard. Vrátím se ke Claude, přečtu jeho interpretaci. |

## Po demu (1 min „co dál")

- **Security / fuzz testing** — Claude generuje negativní scénáře pro auth, injections, malformed payloads (relevantní pro compliance).
- **Load testy** — přidání k6, stejný reporting flow, trend výkonu v čase.
- **SOAP** — stejný pattern pro WSDL, jen jiný runner.
- **CI integrace** — `run-tests.sh` je bez interakce, pluží do pipeline 1:1.

## Známé slabé body (pro sebe, nezmiňovat pokud se nezeptají)

- Bruno CLI někdy na některých verzích zlobí s environment resolvingem — proto mix `{{token}}` v `local.bru`.
- json-server je mock — některé chování (rate limit, concurrent updates) mockuje naivně.
- `inject-flake` je „umělý" fail pro potřeby demo Grafany; v reálu by faily přišly organicky.
