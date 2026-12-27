# Changelog

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and versions follow [Semantic Versioning](https://semver.org).

## [Unreleased]

### Added

- **Search:** an optional filter for the chance of a player coming, from his reputation and his club's against your squad. It is off by default and never changes scores or suggestions.
- **Search:** filter by attributes, from 1 to 20 (for example, heading of at least 11 and finishing of at least 16). Refresh the save once to load them.
- **My squad:** a switch between first team, youth team and everyone, opening on the first team.
- **My squad:** who to promote and who to send down, with the reasons.
- Early in a new season, players with under 450 minutes keep last season's numbers, clearly marked, so search and replacements still work.

### Changed

- The dashboard code is grouped by screen and subject (`team`, `squad`, `search`, `shared`, `i18n`, `styles`) instead of one folder. Page addresses are the same.
- The code that reads the save is split by subject in `scouting/moneyball/`. `build_moneyball.py` is still the command to run, and the results are the same.

### Fixed

- **Refresh Save:** switching pages while a save is being read no longer looks like it was cancelled. Every page shows the reading in progress and loads the new data when it ends.
- **Contracts:** players whose contract has no end date in the save now appear first instead of being left out.
- Early in a season, players whose numbers come from another division (after promotion, relegation or a transfer) are projected from that division, your own squad included. The comparison now says where the numbers come from and warns when the stronger player today is the other one.
- Replacements for a player below your league's level are never weaker than him.
- After promotion or relegation, leagues that follow the calendar year use the new division from January, so stars and projections compare you with the right league.
- Attribute names in Portuguese now match FM ("Finta", "Sem Bola", "Primeiro Toque"). Search also accepts the Brazilian names. Long throws, free kicks, penalties and eccentricity can be filtered too.
- The average, minimum and maximum for level and potential now show stars, like the rest of the column.
- Seasons follow the calendar of your league. Where a season fits in one year, as in Brazil, it is saved as "2027" and no longer overwritten in January.
- Youngsters with very low potential no longer show as able to grow a lot. They now show "Low ceiling".

## [1.0.0] - 2026-12-26

First public release, built on [fm27-moneyball-mac](https://github.com/chilliesdev/fm27-moneyball-mac).

### Added

- **My team:** real tactic from the save, slot scores, suggested swaps, team instructions, training and contracts.
- **My squad:** level and potential, room to grow, progress over time, suggested training focus and mentoring.
- Three replacements and two wonderkids for each player, chosen by characteristics and budget.
- Search filters by any stat, a filter for your wage budget, column totals and shortlist reports.
- English and Portuguese, values in pounds or reais, and light and dark themes.
- `start.command`, which sets up and opens the app.

### Changed

- Reading a save is about 30% faster and no longer fails if FM saves at the same time.
- The game folder is found in any Steam library.

[1.0.0]: https://github.com/murilonavesb/fm27-moneyball-scout/releases/tag/v1.0.0
