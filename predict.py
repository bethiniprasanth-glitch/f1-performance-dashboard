"""Predict who wins and who finishes on the podium (top 3), and test how good the predictions are.

Model:    logistic regression, which turns a few numbers into a chance between 0 and 1.
Training: seasons 2014-2023.   Test: 2024 onwards, which the model never sees in training.
Creates:  docs/predictions.js for the web page.
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression

HERE = Path(__file__).parent
FIRST_YEAR, TEST_FROM = 2014, 2024
LAST_PLACE = 20  # used for retirements and for starts without a grid slot (pit lane)
FEATURES = ["log_grid", "driver_form", "team_form"]


def load(name):
    return pd.read_csv(HERE / "data" / f"{name}.csv")


data = (load("results").query("started == 1")
        .merge(load("races")).merge(load("drivers")).merge(load("constructors")))
data = data[data["year"] >= FIRST_YEAR - 1].sort_values(["race_id", "result_id"])

# ---------- 1. Facts known BEFORE the race ----------
data["grid"] = data["grid_position"].fillna(LAST_PLACE)
# The step from 1st to 2nd matters more than from 15th to 16th. A logarithm captures that.
data["log_grid"] = np.log(data["grid"])

# Form = average result over the previous 5 races. shift(1) leaves out the race being predicted,
# otherwise the model would already know the answer.
data["result"] = data["finish_position"].fillna(LAST_PLACE)


def recent_form(table, group):
    return table.groupby(group)["result"].transform(lambda s: s.shift(1).rolling(5, min_periods=1).mean())


data["driver_form"] = recent_form(data, "driver_id")
team_races = data.groupby(["race_id", "constructor_id"], as_index=False)["result"].mean()
team_races["team_form"] = recent_form(team_races, "constructor_id")
data = data.merge(team_races.drop(columns="result"), on=["race_id", "constructor_id"])
# New drivers and teams have no history, so assume a midfield result.
data[["driver_form", "team_form"]] = data[["driver_form", "team_form"]].fillna(12)

# ---------- 2. Train on the past, predict the later seasons ----------
train = data[data["year"].between(FIRST_YEAR, TEST_FROM - 1)]
test = data[data["year"] >= TEST_FROM].copy()
models = {}
for target, places in [("win", 1), ("podium", 3)]:
    model = LogisticRegression(max_iter=1000).fit(train[FEATURES], train["result"] <= places)
    test[target] = model.predict_proba(test[FEATURES])[:, 1]
    models[target] = [round(float(x), 5) for x in (model.intercept_[0], *model.coef_[0])]

# ---------- 3. How good is it? Compare with simply trusting the starting grid ----------
races = []
hits = {"model_win": 0, "grid_win": 0, "model_podium": 0, "grid_podium": 0}
for race_id, race in test.groupby("race_id"):
    actual = race.nsmallest(3, "result")["driver_name"].tolist()
    by_model = race.nlargest(3, "podium")
    by_grid = race.nsmallest(3, "grid")["driver_name"].tolist()
    favourite = race.loc[race["win"].idxmax(), "driver_name"]
    hits["model_win"] += favourite == actual[0]
    hits["grid_win"] += by_grid[0] == actual[0]
    hits["model_podium"] += len(set(by_model["driver_name"]) & set(actual))
    hits["grid_podium"] += len(set(by_grid) & set(actual))
    first = race.iloc[0]
    races.append([int(first["year"]), int(first["round"]), first["grand_prix"], favourite,
                  [[n, round(float(p), 3)] for n, p in zip(by_model["driver_name"], by_model["podium"])],
                  actual, first["circuit_layout"]])

accuracy = {name: round(100 * hit / (len(races) * (3 if "podium" in name else 1)), 1)
            for name, hit in hits.items()}
print(f"Tested on {len(races)} races from {TEST_FROM}. Percent correct: {accuracy}")
print("Model weights (intercept, log_grid, driver_form, team_form):", models)
# If the chances are honest, the average chance should be close to how often it happened.
bands = pd.cut(test["podium"], [0, .1, .3, .5, .7, 1])
calibration = test.assign(happened=test["result"] <= 3).groupby(bands, observed=True).agg(
    predicted=("podium", "mean"), happened=("happened", "mean"), drivers=("podium", "size"))
print(calibration.round(2))

# ---------- 4. Current form, for the "what if" predictor on the page ----------
latest = data[data["race_id"] == data["race_id"].max()]
last5 = data[data["year"] == data["year"].max()]
current = []
for row in latest.sort_values("driver_name").itertuples():
    driver_form = last5.loc[last5["driver_id"] == row.driver_id, "result"].tail(5).mean()
    team_form = team_races.loc[team_races["constructor_id"] == row.constructor_id, "result"].tail(5).mean()
    current.append([row.driver_name, row.constructor_name, round(driver_form, 2), round(team_form, 2)])

page_data = {"models": models, "accuracy": accuracy, "races": races, "current": current,
             "calibration": calibration.round(3).values.tolist()}
(HERE / "docs" / "predictions.js").write_text(
    "const PREDICTIONS = " + json.dumps(page_data, separators=(",", ":")) + ";\n", encoding="utf-8")
print("Saved docs/predictions.js")
