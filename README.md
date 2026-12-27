<div align="center">

# Moneyball Scout for Football Manager 27

**Find who can replace your best player, on your budget.**<br>
A free, open-source scouting and squad planning dashboard for Mac. It reads your save file: no mods, no memory reading, no cloud.

[![Tests](https://github.com/murilonavesb/fm27-moneyball-scout/actions/workflows/tests.yml/badge.svg)](https://github.com/murilonavesb/fm27-moneyball-scout/actions/workflows/tests.yml)
[![Release](https://img.shields.io/github/v/release/murilonavesb/fm27-moneyball-scout)](https://github.com/murilonavesb/fm27-moneyball-scout/releases/latest)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue)](LICENSE)
![Python 3.12+](https://img.shields.io/badge/python-3.12%2B-blue)
![macOS](https://img.shields.io/badge/macOS-Apple%20silicon-black)
[![Stars](https://img.shields.io/github/stars/murilonavesb/fm27-moneyball-scout?style=flat)](https://github.com/murilonavesb/fm27-moneyball-scout/stargazers)

[Install](#install) · [Features](#features) · [How it chooses](#how-it-chooses-a-replacement) · [FAQ](#faq) · [Contributing](CONTRIBUTING.md) · [Português](README.pt-BR.md)

<img src="docs/images/demo.gif" alt="Moneyball Scout showing the team, squad gaps, contracts, replacements, player search and scatter chart" width="900">

</div>

## Why

FM shows you thousands of players and very little help deciding. Moneyball Scout reads your career and answers the questions a small club really has:

- My striker leaves in December. **Who plays like him and fits my wage budget?**
- **Which positions have no backup**, and who in my squad is in the wrong slot?
- **Who should I renew**, for how long, and who can I let go?
- **Which youngsters can still grow**, and what training and game time do they need?

## Install

You need a Mac with Football Manager 27 and [Python 3.12 or later](https://www.python.org/downloads/).

```bash
git clone https://github.com/murilonavesb/fm27-moneyball-scout.git
cd fm27-moneyball-scout
./start.command
```

The first run sets up everything inside the folder, opens the dashboard in your browser and reads your latest save. After that, double-click `start.command`.

Saved in FM again? Click **Refresh Save**. A 235 MB save takes about 45 seconds on an M3 Pro.

<details>
<summary>Prefer a ZIP instead of git?</summary>

1. Download the source ZIP from the [latest release](https://github.com/murilonavesb/fm27-moneyball-scout/releases/latest) and unzip it.
2. In Terminal, type `bash ` (with the space), drag `start.command` into the window and press Return. macOS blocks a double-click on scripts downloaded from the internet, and this avoids that.

</details>

## Features

| | |
|---|---|
| **Replacements for every player**<br>Three players who do what yours does, plus two wonderkids, all within your money. One click opens the search with the same filters.<br><br><img src="docs/images/replacements.jpg" alt="Three replacements and two wonderkids compared with a striker, stat by stat"> | **Contracts and wage budget**<br>Who runs out, whether to renew, for how long, who covers and what is really spare in your budget, arrivals included.<br><br><img src="docs/images/contracts.jpg" alt="Contracts tab with renewal advice, spare wages and replacements"> |
| **Slots and swaps**<br>Scores each player in each slot of your real tactic, in and out of possession, and suggests swaps that work together.<br><br><img src="docs/images/needs.jpg" alt="Slot analysis for a defensive midfielder with suggested changes"> | **Team instructions**<br>Reads your instructions and says what to keep, what to test, which players support it and what it costs you.<br><br><img src="docs/images/instructions.jpg" alt="Team instructions with a suggestion and the reasons"> |
| **Search the whole world**<br>Filter by per-90 stats, attributes, percentiles, wage, contract, level and potential. Save views, export CSV.<br><br><img src="docs/images/search.jpg" alt="Player search table with role scores and league projection"> | **Charts**<br>Plot any two stats and see your players against everyone else.<br><br><img src="docs/images/chart.jpg" alt="Scatter chart of non-penalty xG and xA per 90 minutes"> |
| **Your squad at a glance**<br>Level, potential, form, contract and how much each player can still grow.<br><br><img src="docs/images/squad.jpg" alt="Squad table with level and potential stars and room to grow"> | **Training review**<br>Checks your week and suggests an individual focus for each player.<br><br><img src="docs/images/training.jpg" alt="Training tab with weekly review and individual focus"> |

Also inside: line-up on the pitch, player progress over time, who to promote from the youth team, mentoring, shortlist reports, wages by week or month, light and dark themes, English and Portuguese.

## How it chooses a replacement

1. **Characteristics first.** Three core stats for the position plus the two others where your player stands out. For a striker: goals, non-penalty goals and conversion, then the two he is best at.
2. **A minimum in each one**, close to what he does. It loosens them all equally until there are players to choose from.
3. **Your money.** His wage plus half of what is spare. With no transfer budget, only contracts ending within eight months.
4. **League strength is a weight, not a filter.** Players from weaker leagues lose points, so 20 goals in a much weaker division do not fool you.

No AI model and no black box: it is all arithmetic you can read in [`build_moneyball.py`](scouting/build_moneyball.py).

> [!TIP]
> Level and potential come from hidden values in the save, shown as stars relative to your league. If that spoils the game for you, untick **Show level and potential**, which also turns off the attribute filter. Recommendations still use them.

## FAQ

**Is it safe for my save?** Yes. It reads an instant copy and never writes to your save.

**Does it need BepInEx, a skin or an editor?** No. The dashboard only needs the save file. The repository also keeps an [optional in-game button](docs/in-game-plugin.md) from the original project, which does need BepInEx.

**Does my data leave my computer?** No. It runs at `127.0.0.1`, with no account and no telemetry. Installing downloads the Python packages.

**Every league shows as "Other".** The app could not find the game files with the league names. Set `FM27_INSTALL_DIR` to the folder that contains `fm.app` and refresh.

**What happens when a new season starts?** The finished season stays in the season menu. Until a player reaches 450 minutes in the new one, you see last season's numbers, marked with its year.

**It got slow.** Reading a save uses 2 to 3 GB of memory. Close heavy apps if your Mac is swapping.

**Windows or Linux?** Not yet. It is only tested on Apple silicon. [Help is welcome](CONTRIBUTING.md).

**Which FM version?** FM27, tested with save build 27.2.1. A game patch can change the save format; if reading fails, [open an issue](https://github.com/murilonavesb/fm27-moneyball-scout/issues/new/choose).

## Roadmap

- [ ] Windows and Linux support
- [ ] More currencies
- [ ] More interface languages
- [ ] Compare the same player across several saves of one career

Have a better idea? [Suggest it](https://github.com/murilonavesb/fm27-moneyball-scout/issues/new/choose) or [start a discussion](https://github.com/murilonavesb/fm27-moneyball-scout/discussions).

## Contributing

Bug reports, translations and pull requests are welcome, first-timers included. Start with [CONTRIBUTING.md](CONTRIBUTING.md).

If it helped you find a bargain, a star helps other managers find the project.

## Credits

- Built on [fm27-moneyball-mac](https://github.com/chilliesdev/fm27-moneyball-mac) by **Matthew Kayode**: the save importer, role scores, player search and in-game button started there.
- [fmsave](https://github.com/rhiever/fmsave) reads the FM save format.
- [Tabulator](https://tabulator.info) and [Apache ECharts](https://echarts.apache.org) draw the tables and charts.

## License

[MIT](LICENSE). This is a fan project. It is not affiliated with or endorsed by Sports Interactive or SEGA. Football Manager is a trademark of its owners.
