"""Comeback watch in the after-qualifying PDF: likely winners earlier in the weekend who
start far back. Offline (no second-opinion model fit)."""
import json
from types import SimpleNamespace

import pandas as pd

from pitwall.report.build import comeback_watch


def _record(moment, chances, tag=None):
    rec = {"year": 2024, "round": 21, "moment": moment,
           "drivers": [{"DriverId": d, "Driver": d.upper(), "P_win": p}
                       for d, p in chances.items()]}
    if tag:
        rec["tag"] = tag
    return rec


def _live(grid, pit=()):
    race = pd.DataFrame({"DriverId": list(grid), "grid": list(grid.values()),
                         "pit_lane_start": [int(d in pit) for d in grid]})
    return SimpleNamespace(race=race, data=race, date=pd.Timestamp("2024-11-03"))


def test_fast_driver_starting_far_back_is_flagged(tmp_path):
    (tmp_path / "2024-21-practice.json").write_text(json.dumps(
        _record("practice", {"ver": 0.35, "nor": 0.25, "lec": 0.12, "oco": 0.01})))
    quali = _record("quali", {"ver": 0.02, "nor": 0.70, "lec": 0.10, "oco": 0.04})
    out = comeback_watch(quali, _live({"ver": 17, "nor": 1, "lec": 6, "oco": 4}), tmp_path,
                         second_opinion=False)
    rows = {r["driver"]: r for r in out["rows"]}
    assert set(rows) == {"VER", "LEC"}                 # NOR on pole, OCO never likely
    assert rows["VER"]["before"] == 0.35 and rows["VER"]["grid"] == "17"
    assert rows["VER"]["before_rank"] == 1 and rows["VER"]["now"] == 0.02
    assert out["before_moment"] == "after practice"


def test_pit_lane_start_counts_and_tagged_records_are_ignored(tmp_path):
    (tmp_path / "2024-21-pre.json").write_text(json.dumps(
        _record("pre", {"ver": 0.4, "nor": 0.3})))
    (tmp_path / "2024-21-practice-extra.json").write_text(json.dumps(
        _record("practice", {"ver": 0.01, "nor": 0.9}, tag="extra")))
    quali = _record("quali", {"ver": 0.01, "nor": 0.8})
    out = comeback_watch(quali, _live({"ver": 20, "nor": 1}, pit={"ver"}), tmp_path,
                         second_opinion=False)
    assert [r["grid"] for r in out["rows"]] == ["pit lane"]
    assert out["rows"][0]["before"] == 0.4            # from 'pre': the tagged one is skipped


def test_nothing_before_qualifying_or_without_earlier_records(tmp_path):
    assert comeback_watch(_record("practice", {"ver": 0.3}), _live({"ver": 10}), tmp_path,
                          second_opinion=False)["rows"] == []
    assert comeback_watch(_record("quali", {"ver": 0.3}), _live({"ver": 10}), tmp_path,
                          second_opinion=False)["rows"] == []
