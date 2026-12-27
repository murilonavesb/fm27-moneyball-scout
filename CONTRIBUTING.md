# Contributing

Thanks for helping. Issues and pull requests are welcome in English or Portuguese.

## Good ways to start

- **Report a bug** with the [issue form](https://github.com/murilonavesb/fm27-moneyball-scout/issues/new/choose). Your FM version, league and what you expected help a lot.
- **Fix a translation.** Interface text lives in `scouting/app/`: `L("Português", "English")` in the scripts, `data-en` in the pages, and `i18n/pt.js` / `i18n/pt-dados.js` for the search page.
- **Pick a roadmap item** from the [README](README.md#roadmap). Open an issue first for anything large.

## Set up

```bash
git clone https://github.com/murilonavesb/fm27-moneyball-scout.git
cd fm27-moneyball-scout
./start.command --setup
.venv/bin/python -m unittest discover -s tests/unit
```

## How it fits together

| Path | What it does |
|---|---|
| `scouting/build_moneyball.py` | Entry point: reads the save and writes the JSON |
| `scouting/moneyball/` | Each step of that: `snapshot` (reading), `leagues`, `player_stats`, `metrics`, `projection`, `scoring`, `club` (recommendations), `training`, `growth`, `archive` (writing) |
| `scouting/server.py` | Local server for the dashboard and club or player images |
| `scouting/app/` | The dashboard: plain HTML, CSS and JavaScript, no build step |
| `scouting/app/team/` | My team: tactic fit, training, contracts and replacements |
| `scouting/app/squad/` | My squad: player development and recommendations |
| `scouting/app/search/` | Player search: `core`, `scoring`, `filters`, `table`, `player` and `charts` |
| `scouting/app/shared/` | Used by every page: side menu, currency, levels, attribute names |
| `scouting/app/i18n/`, `styles/`, `vendor/` | Portuguese text, stylesheets and third-party libraries |
| `tests/unit/` | Fast tests that do not need the game |
| `mod/`, `installer/` | Optional in-game button from the original project |

Some code comments are in Portuguese. Either language is fine.

## Before you open a pull request

- Run the unit tests, and add one for any rule you change.
- Show new text in both English and Portuguese.
- When you change a script or stylesheet, bump its `?v=` number in the HTML pages, so browsers load it.
- Never treat missing data as zero. See [AGENTS.md](AGENTS.md).
- Do not commit saves, face packs, club logos or other game files.
