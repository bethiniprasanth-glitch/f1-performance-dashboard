# Formula 1 Performance Dashboard

Which drivers and teams win the most, how do seasons differ, and how much does starting position matter?
This project answers those questions with every Formula 1 World Championship race from 1950 to 2026: 1,172 races and 27,797 result rows.

**Tools:** Python (pandas, scikit-learn) to prepare the data and make predictions, SQL (SQLite) to analyse it, HTML and JavaScript for the web page, Excel for the query results.

## Try it

**[Open the live dashboard](https://f1-performance-dashboard.vercel.app)**, or open `docs/index.html` in any browser. No installation is needed.

- **Standings:** sortable driver and team records for any range of seasons
- **Compare:** two drivers or teams side by side, with wins per season
- **Starting grid:** how often each starting position wins
- **Predictions:** a driver's chance of a win or podium, and how past predictions turned out

SQL calculates the season totals and Python trains the model. The page adds up the seasons you choose.

## Screenshots

![Driver standings, 1950 to 2026](screenshots/standings.jpg)
![Two drivers compared](screenshots/compare.jpg)
![Win rate by starting position](screenshots/grid.jpg)
![Podium predictions](screenshots/predictions.jpg)

The same data can also be used in Power BI. [POWER_BI_GUIDE.md](POWER_BI_GUIDE.md) explains how to build a report from it.

## Findings

Figures come from the queries in `sql/`, and the prediction results from `predict.py`.

**Drivers and constructors**
- Lewis Hamilton has the most wins (106 from 403 starts), followed by Michael Schumacher (91) and Max Verstappen (76).
- Among drivers with at least 10 wins, Juan Manuel Fangio has the best win rate: 24 wins from 51 starts (47.1%).
- Ferrari has the most constructor wins (250), but Mercedes has the best win rate among teams with at least 10 wins (39.6%, against 21.8% for Ferrari).

**Seasons**
- The most one-sided season was 2023, when Red Bull won 21 of 22 races (95.5%).
- The most open was 1982, with 11 different winning drivers in 16 races.
- In 2026 Kimi Antonelli won the title with 10 wins and 442 points, and Mercedes won 13 of 23 races.

**Grid position and finishing position**
- Drivers starting first won 43.9% of the time. From second it was 23.8%, and from tenth 1.0%.
- The lowest starting position to produce a win is 22nd, once: John Watson at Long Beach in 1983.
- Winning from first on the grid ranged from 12.5% of races in 1982 to 75.0% in 1991. In 2026 it was 65.2%.
- From 2014 to 2026, among drivers with at least 50 comparable races, Marcus Ericsson gained the most places on average (2.89). He also started 16.6th on average, so he had plenty of room to gain.

**Prediction model**
- A logistic regression estimates the chance of a win and of a podium from three facts known before the race: grid position, the driver's average result over the last five races, and the team's.
- It was trained on 2014-2023 and tested on 71 later races.
- It picked 70.4% of podium finishers correctly. Simply choosing the first three on the grid gets 67.1%.
- For race winners it did not beat the grid: 57.7% against 59.2%.
- Its chances are realistic: podium chances above 70% averaged 84%, and those drivers reached the podium 83% of the time.
- It does not know about weather, crashes, tyres or strategy.

## How to run it

You need Python 3.10 or newer.

```
pip install -r requirements.txt
python prepare_data.py
python run_queries.py
python predict.py
python fetch_photos.py   # optional: driver photos, needs internet
```

The first script downloads the data (about 5 MB), cleans and checks it. The second runs every query and compares the results with known facts. The third trains and tests the prediction model. The first two stop with an error if a check fails.

| File | What it is |
|---|---|
| `prepare_data.py` | Downloads, cleans, checks and saves the data |
| `data/*.csv` | Five clean tables for Power BI |
| `sql/*.sql` | Eight commented queries, one question each |
| `run_queries.py` | Runs the queries and checks known facts |
| `predict.py` | Trains and tests the prediction model |
| `output/f1_query_results.xlsx` | Query results, one sheet per query |
| `docs/` | The interactive web page and its data |
| `fetch_photos.py` | Downloads the driver photos and their credits |
| `POWER_BI_GUIDE.md` | Steps to build a Power BI report from the data |

`f1.db` is a SQLite database created by the first script. You can open it with [DB Browser for SQLite](https://sqlitebrowser.org/) and run the queries by hand.

## The data

| Table | One row is | Rows |
|---|---|---|
| `seasons` | a year, with its champions | 77 |
| `races` | a Grand Prix | 1,172 |
| `drivers` | a driver | 921 |
| `constructors` | a team | 187 |
| `results` | a driver's entry in a race: grid, finish, points | 27,797 |

**How it was checked**
- Each driver's wins, starts and points equal the totals published by F1DB.
- Every race has results and a winner, and every result has a known driver and team.
- Nine well-known facts are tested on every run, such as McLaren winning 15 races in 1988.
- As a one-time check, the points and wins for 2004, 2025 and 2026 were compared with a second source, the [Jolpica F1 API](https://github.com/jolpica/jolpica-f1). All matched.

**Good to know**
- **Empty values are expected.** An empty finishing position means the driver was not classified. An empty grid position is a pit-lane start, a driver who did not start, or a missing record. There was no constructors' championship before 1958.
- **Points are not comparable across eras.** A win was worth 8 points in 1950 and 25 in 2026. Use wins or win rate over long periods.
- **Points here are all points scored, sprints included.** Before 1991 only a driver's best results counted for the title, so official totals can be lower. Team totals can also differ because of older rules and penalties, such as McLaren losing its 2007 points. Champions are taken from the official standings.
- **Positions gained covers classified finishers only.** Retirements move other cars up, so the average is above zero.
- **Teams are listed as F1DB lists them.** A team that changed its name is a separate team. Two pairs share a name, so one of each was relabelled: `Lotus F1 (2012-15)` and `ATS (Germany)`.
- The Indianapolis 500 counted towards the championship from 1950 to 1960, so it is included.

## Data source and licence

Data: [F1DB](https://github.com/f1db/f1db) by Marcel Overdijk and contributors, release `v2026.23.0` (6 December 2026), licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Changes made: columns were selected and renamed, sprint points were added to race results, two team names were relabelled, and `started` and `positions_gained` were calculated.

The track outlines in `docs/tracks/` are also from F1DB (CC BY 4.0), with a `viewBox` added so they can be resized.

Driver photos in `docs/drivers/` are from Wikimedia Commons, resized and cropped. The photographer and licence of each one are listed in `docs/credits.html`. Drivers without a freely licensed photo show their initials.

Photos in `docs/images/` are from Wikimedia Commons, resized, and cropped on the page. Each keeps its own licence:

| Photo | Photographer | Licence |
|---|---|---|
| `standings.jpg` | [Steffen Prößdorf](https://commons.wikimedia.org/wiki/File:2024-08-25_Motorsport,_Formel_1,_Gro%C3%9Fer_Preis_der_Niederlande_2024_STP_3912_by_Stepro.jpg) | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) |
| `compare.jpg` | [Jen Ross](https://commons.wikimedia.org/wiki/File:Lewis_Hamilton_2021_Silverstone_Win_%2851350286770%29.jpg) | [CC BY 2.0](https://creativecommons.org/licenses/by/2.0/) |
| `grid.jpg` | [F1almanah.mk](https://commons.wikimedia.org/wiki/File:Giancarlo_Fisichella_over_Kazuki_Nakajima_istanbul_2008.jpg) | [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/) |
| `predictions.jpg` | [emperornie](https://commons.wikimedia.org/wiki/File:2019_Chinese_Grand_Prix,_Champagne_Time_%2847553430762%29.jpg) | [CC BY-SA 2.0](https://creativecommons.org/licenses/by-sa/2.0/) |

This is an unofficial portfolio project and is not connected with Formula 1 or any team.
