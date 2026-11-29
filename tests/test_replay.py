"""Replay of one past race: no leakage, every moment, a readable report. Offline."""
import warnings

import pytest

from pitwall.predict.replay import exceptions, find_race, render, replay, summarise
from synthetic_f1 import make_dataset

warnings.filterwarnings("ignore")


@pytest.fixture(scope="module")
def data():
    return make_dataset(seasons=(2023, 2024, 2025), races_per_season=8, n_drivers=10)


def test_find_race_by_round_and_name(data):
    rid = find_race(data, 2025, "3")
    name = data.loc[data["RaceId"] == rid, "EventName"].iloc[0]
    assert find_race(data, 2025, str(name)[:6].upper()) in data["RaceId"].unique()
    with pytest.raises(ValueError):
        find_race(data, 2025, "no such race")


def test_replay_every_moment_and_render(data):
    rid = find_race(data, 2025, "4")
    table = replay(data, rid, ["B0 grid slot", "U1 unified"])
    assert set(table["Moment"]) == {"pre", "practice", "quali"}
    for _, part in table.groupby(["Moment", "Model"]):
        assert part["P_win"].sum() == pytest.approx(1.0, abs=1e-6)
    text = render(table, "test race")
    assert "After qualifying" in text and "Race win log loss" in text


def test_replay_refuses_the_locked_season():
    data = make_dataset(seasons=(2025, 2026), races_per_season=6, n_drivers=8)
    rid = find_race(data, 2026, "3")
    with pytest.raises(Exception):
        replay(data, rid, ["B0 grid slot"])


def test_exceptions_lists_only_wins_from_far_back(data):
    races = exceptions(data, min_grid=3, years=(2024, 2025))
    quali = data[(data["Moment"] == "quali") & (data["Win"] == 1)]
    for r in races:
        row = quali[(quali["Year"] == r["year"]) & (quali["Round"] == r["round"])].iloc[0]
        assert row["grid"] >= 3 and r["winner"] == row["Driver"]
    assert all(r["year"] in (2024, 2025) for r in races)


def test_summary_over_several_replays(data):
    tables = [replay(data, find_race(data, 2025, str(k)), ["B0 grid slot"]) for k in (5, 6)]
    text = summarise(tables)
    assert "Averages over these races" in text and "2 races" in text
    assert text.count("| 2025 ") == 2
