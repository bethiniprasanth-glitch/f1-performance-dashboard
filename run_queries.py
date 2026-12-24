"""Run every query in sql/, check known F1 facts, and save the results
to one Excel workbook and to docs/data.js for the web page."""
import json
import sqlite3
from pathlib import Path

import pandas as pd

HERE = Path(__file__).parent
db = sqlite3.connect(f"{(HERE / 'f1.db').as_uri()}?mode=ro", uri=True)  # fails if prepare_data.py was not run
answers = {}
for sql_file in sorted((HERE / "sql").glob("*.sql")):
    answers[sql_file.stem] = pd.read_sql(sql_file.read_text(encoding="utf-8"), db)
db.close()


def value(query, column, **filters):
    """Look up one number, e.g. value("03_driver_by_season", "wins", year=2023, ...)."""
    table = answers[query]
    for name, wanted in filters.items():
        table = table[table[name] == wanted]
    return table[column].item()


# (what we know, what the query says, what it should be)
facts = [
    ("Michael Schumacher career wins",
     value("01_driver_wins_points", "wins", driver_name="Michael Schumacher"), 91),
    ("Ayrton Senna career wins",
     value("01_driver_wins_points", "wins", driver_name="Ayrton Senna"), 41),
    ("Max Verstappen 2023 wins",
     value("03_driver_by_season", "wins", year=2023, driver_name="Max Verstappen"), 19),
    ("Max Verstappen 2023 points, with sprints",
     value("03_driver_by_season", "points", year=2023, driver_name="Max Verstappen"), 575),
    ("Max Verstappen 2021 points, with the half-points Belgian GP",
     value("03_driver_by_season", "points", year=2021, driver_name="Max Verstappen"), 395.5),
    ("McLaren 1988 wins (of 16)",
     value("04_constructor_by_season", "wins", year=1988, constructor_name="McLaren"), 15),
    ("Red Bull 2023 wins (of 22)",
     value("04_constructor_by_season", "wins", year=2023, constructor_name="Red Bull"), 21),
    ("Different winning drivers in 1982",
     value("05_season_trends", "different_winning_drivers", year=1982), 11),
    ("Wins from 22nd on the grid (John Watson, Long Beach 1983)",
     value("06_result_by_grid_position", "wins", grid_position=22), 1),
]
for fact, got, expected in facts:
    print("OK  " if got == expected else "FAIL", f"{fact}: {got}")
assert all(got == expected for _, got, expected in facts), "A known fact does not match"

(HERE / "output").mkdir(exist_ok=True)
with pd.ExcelWriter(HERE / "output" / "f1_query_results.xlsx") as workbook:
    for name, table in answers.items():
        table.to_excel(workbook, sheet_name=name, index=False, freeze_panes=(1, 0))
        print(f"{name:30} {len(table):5} rows")
print("Saved output/f1_query_results.xlsx")

# The web page adds up season rows, so season rows must add up to the all-time results.
for seasonal, all_time, name in [
    ("03_driver_by_season", "01_driver_wins_points", "driver_name"),
    ("04_constructor_by_season", "02_constructor_wins_points", "constructor_name"),
    ("08_grid_by_season", "06_result_by_grid_position", "grid_position"),
]:
    total = answers[seasonal].groupby(name)["wins"].sum()
    expected = answers[all_time].set_index(name)["wins"]
    assert (total.reindex(expected.index) == expected).all(), f"{seasonal} does not add up"

web_columns = {
    "drivers": ("03_driver_by_season", ["year", "driver_name", "starts", "wins", "points", "podiums", "teams"]),
    "teams": ("04_constructor_by_season", ["year", "constructor_name", "races_started", "wins", "points"]),
    "grid": ("08_grid_by_season", ["year", "grid_position", "starts", "wins"]),
    "seasons": ("05_season_trends", ["year", "race_count", "driver_champion", "constructor_champion"]),
}
web_data = {key: json.loads(answers[query][columns].to_json(orient="values"))
            for key, (query, columns) in web_columns.items()}
(HERE / "docs" / "data.js").write_text(
    "const DATA = " + json.dumps(web_data, separators=(",", ":")) + ";\n", encoding="utf-8")
print("Saved docs/data.js")
