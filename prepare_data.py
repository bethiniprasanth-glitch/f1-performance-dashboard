"""Download F1 history from F1DB, clean it, check it, and save it for SQL and Power BI.

Creates:  data/*.csv  (five clean tables for Power BI)
          f1.db       (the same tables in SQLite, for the SQL queries)
"""
import sqlite3
import urllib.request
import zipfile
from pathlib import Path

import pandas as pd

# A fixed release gives the same numbers on every run. To update, change this,
# delete the raw/ folder and run again.
VERSION = "v2026.23.0"
URL = f"https://github.com/f1db/f1db/releases/download/{VERSION}/f1db-csv.zip"

HERE = Path(__file__).parent
ZIP_FILE = HERE / "raw" / f"f1db-csv-{VERSION}.zip"
DATA = HERE / "data"

# The driver was entered but did not take part in the race.
NOT_STARTED = ["DNS", "DNQ", "DNPQ", "DNP", "EX"]

# Different teams that share a name. Power BI groups by name, so it would merge them.
RENAME_TEAMS = {"lotus-f1": "Lotus F1 (2012-15)", "ats-wheels": "ATS (Germany)"}


def load(name):
    """Read one CSV file from inside the downloaded zip."""
    with zipfile.ZipFile(ZIP_FILE) as z, z.open(f"f1db-{name}.csv") as f:
        return pd.read_csv(f, low_memory=False)


def champions(standings, id_column, names):
    """Return the champion's name for each year."""
    winners = standings[standings["championshipWon"]]
    return winners.set_index("year")[id_column].map(names)


# ---------- 1. Download (only the first time) ----------
if not ZIP_FILE.exists():
    print("Downloading", URL)
    content = urllib.request.urlopen(URL, timeout=60).read()
    ZIP_FILE.parent.mkdir(exist_ok=True)
    ZIP_FILE.write_bytes(content)

raw_drivers = load("drivers")
raw_constructors = load("constructors")
raw_races = load("races")
raw_results = load("races-race-results")
raw_sprints = load("races-sprint-race-results")
country = load("countries").set_index("id")["name"]
circuit = load("circuits").set_index("id")
grand_prix = load("grands-prix").set_index("id")["name"]

# ---------- 2. Lookup tables ----------
drivers = pd.DataFrame({
    "driver_id": raw_drivers["id"],
    "driver_name": raw_drivers["name"],
    "driver_country": raw_drivers["nationalityCountryId"].map(country),
    "date_of_birth": raw_drivers["dateOfBirth"],
})

constructors = pd.DataFrame({
    "constructor_id": raw_constructors["id"],
    "constructor_name": raw_constructors["id"].map(RENAME_TEAMS).fillna(raw_constructors["name"]),
    "constructor_country": raw_constructors["countryId"].map(country),
})

races = pd.DataFrame({
    "race_id": raw_races["id"],
    "year": raw_races["year"],
    "round": raw_races["round"],
    "race_date": raw_races["date"],
    "grand_prix": raw_races["grandPrixId"].map(grand_prix),
    "circuit": raw_races["circuitId"].map(circuit["name"]),
    "circuit_layout": raw_races["circuitLayoutId"],
    "circuit_country": raw_races["circuitId"].map(circuit["countryId"]).map(country),
})

# One row per season. Champions come from the official final standings.
seasons = races.groupby("year").size().rename("race_count").to_frame()
seasons["driver_champion"] = champions(
    load("seasons-driver-standings"), "driverId", drivers.set_index("driver_id")["driver_name"])
seasons["constructor_champion"] = champions(
    load("seasons-constructor-standings"), "constructorId",
    constructors.set_index("constructor_id")["constructor_name"])
seasons = seasons.reset_index()

# ---------- 3. Results: one row per driver entry in a race ----------
results = pd.DataFrame({
    "race_id": raw_results["raceId"],
    "driver_id": raw_results["driverId"],
    "constructor_id": raw_results["constructorId"],
    # Empty grid = pit-lane start, did not start, or not recorded.
    "grid_position": raw_results["gridPositionNumber"].astype("Int64"),
    # Empty finish = not classified. result_text then says why (DNF, DSQ, ...).
    "finish_position": raw_results["positionNumber"].astype("Int64"),
    "result_text": raw_results["positionText"],
    "started": (~raw_results["positionText"].isin(NOT_STARTED)).astype(int),
    # In the 1950s drivers could swap cars mid-race and share a result.
    "shared_car": raw_results["sharedCar"].astype(int),
    "race_points": raw_results["points"].fillna(0),
})

# Sprint points count towards the championship, so add them to the same race weekend.
sprints = raw_sprints[["raceId", "driverId", "points"]].fillna({"points": 0})
sprints.columns = ["race_id", "driver_id", "sprint_points"]
results = results.merge(sprints, on=["race_id", "driver_id"], how="left")
results["sprint_points"] = results["sprint_points"].fillna(0)
results["total_points"] = results["race_points"] + results["sprint_points"]

# Positive = finished higher than they started. Left empty when it cannot be compared fairly.
gained = results["grid_position"] - results["finish_position"]
results["positions_gained"] = gained.where(results["shared_car"] == 0)

results.insert(0, "result_id", range(1, len(results) + 1))

# ---------- 4. Checks: stop here if something is wrong ----------
assert len(results) == len(raw_results), "The sprint merge added or lost rows"
assert results["sprint_points"].sum() == raw_sprints["points"].sum(), "Sprint points were lost"
assert set(results["race_id"]) == set(races["race_id"]), "A race has no results"
assert results["driver_id"].isin(drivers["driver_id"]).all(), "Unknown driver in results"
assert results["constructor_id"].isin(constructors["constructor_id"]).all(), "Unknown constructor"

assert drivers["driver_name"].is_unique, "Two drivers share a name"
assert constructors["constructor_name"].is_unique, "Two constructors share a name"

winners = results[results["finish_position"] == 1]
assert winners["race_id"].nunique() == len(races), "A race has no winner"

# Our wins, starts and points per driver must equal the totals that F1DB publishes.
source = raw_drivers.set_index("id")
starters = results[results["started"] == 1]
for label, rows, column in [("wins", winners, "totalRaceWins"),
                            ("starts", starters, "totalRaceStarts")]:
    ours = rows.groupby("driver_id")["race_id"].nunique().reindex(source.index, fill_value=0)
    wrong = source.index[ours != source[column]].tolist()
    assert not wrong, f"Driver {label} differ from F1DB: {wrong}"
points = results.groupby("driver_id")["total_points"].sum().reindex(source.index, fill_value=0)
wrong = source.index[(points - source["totalPoints"]).abs() > 0.01].tolist()
assert not wrong, f"Driver points differ from F1DB: {wrong}"

tables = {"seasons": seasons, "drivers": drivers, "constructors": constructors,
          "races": races, "results": results}
# These gaps are expected and explained in the README. Any other gap is an error.
expected_gaps = {"constructor_champion", "grid_position", "finish_position", "positions_gained"}
for name, table in tables.items():
    assert table.iloc[:, 0].is_unique, f"Duplicate key in {name}"
    missing = table.isna().sum()
    missing = missing[missing > 0].to_dict()
    print(f"{name:13} {len(table):6} rows   missing: {missing or 'none'}")
    assert set(missing) <= expected_gaps, f"Unexpected missing values in {name}"

# ---------- 5. Save ----------
DATA.mkdir(exist_ok=True)
db = sqlite3.connect(HERE / "f1.db")
for name, table in tables.items():
    # utf-8-sig lets Excel show accents such as "Pérez" correctly.
    table.to_csv(DATA / f"{name}.csv", index=False, encoding="utf-8-sig")
    table.to_sql(name, db, index=False, if_exists="replace")
db.close()
print(f"Saved data/*.csv and f1.db (seasons {races['year'].min()}-{races['year'].max()})")
