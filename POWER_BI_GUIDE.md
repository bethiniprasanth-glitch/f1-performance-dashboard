# Building the Power BI report, step by step

You will build a three-page report from the five CSV files in `data/`.
After each stage there is a **Check** with the exact numbers you should see. If a number is different, fix it before moving on.

Button names can vary slightly between Power BI versions.

## 1. Install and load the data

1. Install **Power BI Desktop** (free) from the Microsoft Store.
2. Open it, start a blank report, and choose **Home > Get data > Text/CSV**.
3. Pick `data/seasons.csv` and click **Transform Data** (not Load). The Power Query window opens.
4. In Power Query, use **New Source > Text/CSV** to add `drivers.csv`, `constructors.csv`, `races.csv` and `results.csv`.
5. Check that the five queries are named `seasons`, `drivers`, `constructors`, `races` and `results`.
6. Set these column types by clicking the icon beside each column name. If asked, choose **Replace current**.

| Table | Column | Type |
|---|---|---|
| results | race_points, sprint_points, total_points | Decimal Number |
| results | race_id, grid_position, finish_position, positions_gained, started, shared_car | Whole Number |
| results | result_text | Text |
| races | race_date | Date |
| seasons, races | year | Whole Number |

Points must be **Decimal Number**. Power BI guesses types from the first 200 rows, and half points appear later in the file.

7. Leave the `null` values in `grid_position`, `finish_position` and `positions_gained`. They mean "no grid slot" (for example a pit-lane start), "not classified" and "cannot be compared". Replacing them with 0 would make the averages wrong.
8. Click **Close & Apply**.

## 2. Build the data model

Open **Model view**. Power BI may already have created some relationships. You need exactly these four, each **One to many** with **Single** cross-filter direction. To create one, drag the first column onto the second.

| One side | Many side |
|---|---|
| seasons[year] | races[year] |
| races[race_id] | results[race_id] |
| drivers[driver_id] | results[driver_id] |
| constructors[constructor_id] | results[constructor_id] |

Delete any other relationship.

```
seasons 1──* races 1──* results *──1 drivers
                           *
                           │
                           1
                      constructors
```

`results` is the **fact table**: one row per driver entry in a race. The others are **dimension tables**, which describe and filter it.

Then select `seasons[year]` and set **Column tools > Summarization > Don't summarize**, so Power BI never adds years together. Do the same for `results[grid_position]`.

## 3. Create the measures

Right-click the `results` table, choose **New measure**, and paste one measure at a time.

```dax
Races = DISTINCTCOUNT(results[race_id])
```
```dax
Starts = CALCULATE(DISTINCTCOUNT(results[race_id]), results[started] = 1)
```
```dax
Wins = CALCULATE(DISTINCTCOUNT(results[race_id]), results[finish_position] = 1)
```
```dax
Win Rate = DIVIDE([Wins], [Starts])
```
```dax
Points = SUM(results[total_points])
```
```dax
Winning Drivers = CALCULATE(DISTINCTCOUNT(results[driver_id]), results[finish_position] = 1)
```
```dax
Wins From P1 % = DIVIDE(CALCULATE([Wins], results[grid_position] = 1), [Wins])
```
```dax
Grid Win Rate =
DIVIDE(
    CALCULATE(COUNTROWS(results), results[finish_position] = 1, results[shared_car] = 0),
    CALCULATE(COUNTROWS(results), results[started] = 1, results[shared_car] = 0)
)
```
```dax
Avg Positions Gained = AVERAGE(results[positions_gained])
```
```dax
Avg Grid = CALCULATE(AVERAGE(results[grid_position]), NOT ISBLANK(results[positions_gained]))
```
```dax
Avg Finish = CALCULATE(AVERAGE(results[finish_position]), NOT ISBLANK(results[positions_gained]))
```
```dax
Races Compared = COUNT(results[positions_gained])
```
```dax
Driver Champion = SELECTEDVALUE(seasons[driver_champion], "Select one season")
```
```dax
Constructor Champion = SELECTEDVALUE(seasons[constructor_champion], "Select one season")
```

Format `Win Rate`, `Wins From P1 %` and `Grid Win Rate` as **Percentage** with 1 decimal place. Format the three averages with 2 decimal places.

**What the main ones mean**

- `DISTINCTCOUNT(race_id)` counts each race once, even if a team has two cars in it.
- `CALCULATE` works out a value with an extra filter, such as "only rows where finish_position is 1".
- `DIVIDE` returns blank instead of an error when dividing by zero.

**Check.** On a blank page, put measures in Card visuals with no filters:

| Measure | Expected |
|---|---|
| Races | 1,172 |
| Wins From P1 % | 43.7% |
| Avg Positions Gained | 2.79 |

Now add a slicer on `seasons[year]` and choose only 2023:

| Measure | Expected |
|---|---|
| Races | 22 |
| Winning Drivers | 3 |
| Wins From P1 % | 63.6% |
| Avg Positions Gained | 0.79 |
| Driver Champion / Constructor Champion | Max Verstappen / Red Bull |

Keep 2023 selected and add a table with `drivers[driver_name]`, `Wins`, `Points`, `Avg Grid`, `Avg Finish` and `Avg Positions Gained`. Max Verstappen should show **19 wins, 575 points, 3.18, 1.27 and 1.91**.

Delete these test visuals when everything matches.

## 4. Build the pages

Put a slicer on `seasons[year]` at the top of every page, set to the **Between** style. When you copy it to another page, choose **Sync** so all pages share the same years.

Always take names from the `drivers` and `constructors` tables, and years from `seasons`.

To show a top 10, select the visual, open the **Filters** pane, expand the name field, choose **Top N**, enter 10, and drag the measure into **By value**.

### Page 1: Overview

```
┌──────────────────────────────────────────────────────────┐
│ Formula 1 Performance Dashboard            [Year slicer] │
├──────────┬───────────────┬──────────────┬────────────────┤
│ Races    │ Winning       │ Driver       │ Constructor    │
│          │ Drivers       │ Champion     │ Champion       │
├──────────┴───────────────┼──────────────┴────────────────┤
│ Top 10 drivers by wins   │ Top 10 constructors by wins   │
├──────────────────────────┴───────────────────────────────┤
│ Winning drivers per season                               │
└──────────────────────────────────────────────────────────┘
```

| Visual | Fields |
|---|---|
| 4 cards | `Races`, `Winning Drivers`, `Driver Champion`, `Constructor Champion` |
| Clustered bar | Y: driver_name, X: `Wins`, Top 10 by `Wins` |
| Clustered bar | Y: constructor_name, X: `Wins`, Top 10 by `Wins` |
| Line chart | X: seasons[year], Y: `Winning Drivers` |

### Page 2: Drivers and constructors by season

```
┌──────────────────────────────────────────────────────────┐
│ Season comparison                          [Year slicer] │
├──────────────────────────┬───────────────────────────────┤
│ Points by driver         │ Points by constructor         │
├──────────────────────────┼───────────────────────────────┤
│ Driver table             │ Constructor wins per season   │
└──────────────────────────┴───────────────────────────────┘
```

| Visual | Fields |
|---|---|
| Clustered bar | Y: driver_name, X: `Points`, Top 10 by `Points` |
| Clustered bar | Y: constructor_name, X: `Points`, Top 10 by `Points` |
| Table | driver_name, `Starts`, `Wins`, `Win Rate`, `Points` |
| Stacked column | X: seasons[year], Y: `Wins`, Legend: constructor_name, Top 5 by `Wins` |

Set the slicer to one season, or a short range such as 2010 to 2026. The points system has changed many times, so do not compare points across distant years. Use wins or win rate for that.

### Page 3: Grid to finish

```
┌──────────────────────────────────────────────────────────┐
│ Does starting position decide the race?    [Year slicer] │
├──────────────────┬───────────────────────────────────────┤
│ Wins From P1 %   │ Win rate by grid position             │
│ Avg Pos. Gained  │                                       │
├──────────────────┴───────┬───────────────────────────────┤
│ Average grid vs finish   │ Positions gained by driver    │
└──────────────────────────┴───────────────────────────────┘
```

| Visual | Fields |
|---|---|
| 2 cards | `Wins From P1 %`, `Avg Positions Gained` |
| Clustered column | X: grid_position, Y: `Grid Win Rate`. In the Filters pane set grid_position **is less than or equal to** 20 **and is not blank** |
| Scatter | Values: driver_name, X: `Avg Grid`, Y: `Avg Finish`. Filter `Races Compared` >= 50 |
| Clustered bar | Y: driver_name, X: `Avg Positions Gained`, Top 10 by `Avg Positions Gained`. Filter `Races Compared` >= 50 |

**Check.** With all years selected, the first column of the win-rate chart should be **43.9%** and the second **23.8%**. With 2014 to 2026 selected, the longest bar in the last chart should be Marcus Ericsson at **2.89**.

If the 50-race filter leaves a visual empty because you picked a short period, lower it.

## 5. Finish the design

- Use one main colour and grey. Use red only to highlight something.
- Give every chart a plain title that says what it shows.
- Turn on data labels for the bar charts, then remove the gridlines.
- Select each visual and add **Format > General > Alt text**.
- Add this small text at the bottom of page 1: `Data: F1DB (CC BY 4.0), 1950-2026. Unofficial project.`

## 6. Use Excel to double-check

`output/f1_query_results.xlsx` holds the answer to each SQL query on its own sheet.

1. Open the sheet `03_driver_by_season`, click inside the table and choose **Insert > PivotTable**.
2. Put `driver_name` in Rows, `year` in Filters, and `wins` and `points` in Values (as Sum).
3. Filter to one season and compare it with page 2 of your report. The numbers must match.

Try two more seasons. If someone asks how you know the dashboard is right, this is your answer.

## 7. Save and share

1. Save the report as `f1_dashboard.pbix` in this project folder.
2. Save a screenshot of each page in `screenshots/` as `overview.png`, `seasons.png` and `grid_vs_finish.png`.
3. Add them under **Screenshots** in `README.md`, the same way as the web page images, and add Power BI to the **Tools** line.

## Be ready to explain

| Question | Short answer |
|---|---|
| Why not one big table? | Names are stored once, files stay small, and one slicer can filter everything. This is a star-style model. |
| Why count races with DISTINCT? | A team has several cars in a race, and in the 1950s drivers could share a car. Counting rows would count some races twice. |
| Why are some finishing positions empty? | The driver was not classified, for example because of a retirement. `result_text` gives the reason. |
| Why is the average positions gained above zero? | Retired cars are left out, and everyone behind them moves up. So it is a comparison between drivers, not a pure measure of overtaking. |
| What was hard about the data? | Sprint points. Some drivers scored in the sprint but did not start the Grand Prix, so filtering to starters lost their points. Comparing with the source totals caught it. |
