"""Fixes for the README's "known limitations": fuel-effect sensitivity, block bootstrap,
OpenF1 tyre stints and track status, FIA grid penalties, season-long Monte Carlo shocks."""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

import fake_world as fw
from pitwall import get_session, load_openf1_timing
from pitwall.analysis import (
    bootstrap_ci, fuel_sensitivity, pace_difference, pace_rank_sensitivity, resample,
    simulate_championship,
)
from pitwall.analysis.montecarlo import _season_shock, build_field_model
from pitwall.core import Laps, Session
from pitwall.errors import DataNotAvailableError
from pitwall.predict import penalties as pen
from pitwall.predict.live import build_live_rows
from pitwall.timing import (
    openf1_stint_laps, track_status_from_race_control,
)
from test_phase12 import clock, H
from test_phase3 import FakeFormSource, _pace_laps, _synthetic_laps
from test_phase4 import FakeRaceSource


# ---------- 1. the fuel effect ----------
def test_fuel_effect_shifts_every_slope_by_exactly_the_same_amount():
    table = fuel_sensitivity(_synthetic_laps(fuel=0.05), effects=(0.02, 0.05, 0.08))
    wide = table.pivot(index="Stint", columns="FuelEffect", values="DegSecondsPerLap")
    # the true degradation is 0.10 and 0.05 s/lap when the true fuel effect (0.05) is assumed
    assert wide[0.05].tolist() == pytest.approx([0.10, 0.05])
    assert (wide[0.08] - wide[0.05]).tolist() == pytest.approx([0.03, 0.03])
    assert (wide[0.02] - wide[0.05]).tolist() == pytest.approx([-0.03, -0.03])
    # so the DIFFERENCE between stints (compounds) never depends on the assumption
    assert (wide.loc[1] - wide.loc[2]).tolist() == pytest.approx([0.05] * 3)


def test_break_even_fuel_is_where_the_slope_crosses_zero():
    table = fuel_sensitivity(_synthetic_laps(fuel=0.05), effects=(0.03, 0.07))
    first = table[table["Stint"] == 1]
    assert first["BreakEvenFuel"].tolist() == pytest.approx([-0.05, -0.05])  # same at any f
    redone = fuel_sensitivity(_synthetic_laps(fuel=0.05), effects=(-0.05,))
    assert redone[redone["Stint"] == 1]["DegSecondsPerLap"].iloc[0] == pytest.approx(0.0)


def _two_drivers():
    """A retires after 10 laps, B runs 40. Both are exactly as fast per lap, fuel 0.05."""
    rows = []
    for code, laps in (("AAA", 10), ("BBB", 40)):
        for lap in range(1, laps + 1):
            rows.append({"Driver": code, "DriverId": code.lower(), "Team": "T", "TeamId": "t",
                         "LapNumber": lap, "LapTimeSeconds": 90.0 - 0.05 * (lap - 1),
                         "Stint": 1, "PitInLap": False, "PitOutLap": False})
    session = Session(2024, 1, source=None)
    session.laps = Laps(rows)
    session.results = pd.DataFrame({"Driver": ["BBB", "AAA"]})
    return session


def test_pace_ranking_can_flip_with_the_fuel_effect():
    table = pace_rank_sensitivity(_two_drivers(), effects=(0.02, 0.05, 0.08)).set_index("Driver")
    assert table.loc["BBB", "rank@0.02"] == 1 and table.loc["AAA", "rank@0.02"] == 2
    assert table.loc["BBB", "rank@0.08"] == 2 and table.loc["AAA", "rank@0.08"] == 1
    assert (table["RankRange"] > 0).all()
    assert table.loc["AAA", "rank@0.05"] == table.loc["BBB", "rank@0.05"] == 1  # a tie


# ---------- 2. bootstrap intervals that respect lap-to-lap correlation ----------
def test_resampled_blocks_are_runs_of_neighbouring_laps():
    out = resample(np.arange(50.0), 30, np.random.default_rng(0), block=5)
    assert out.shape == (30, 50)
    inside = out.reshape(30, 10, 5)
    assert ((inside[:, :, 1:] - inside[:, :, :-1]) % 50 == 1).all()  # circular runs


def test_block_one_is_the_ordinary_bootstrap():
    values = np.arange(20.0)
    a = resample(values, 7, np.random.default_rng(3), block=1)
    b = np.random.default_rng(3).choice(values, size=(7, 20))
    assert (a == b).all()


def _ar1(rng, n, phi):
    x = np.zeros(n)
    for i in range(1, n):
        x[i] = phi * x[i - 1] + rng.normal()
    return 90.0 + x


def _mean_width(phi, block, series=40):
    rng = np.random.default_rng(1)
    widths = []
    for k in range(series):
        _, low, high = bootstrap_ci(_ar1(rng, 60, phi), np.mean, 400, seed=k, block=block)
        widths.append(high - low)
    return float(np.mean(widths))


def test_independent_bootstrap_is_too_narrow_for_correlated_laps():
    iid, blocked = _mean_width(0.85, 1), _mean_width(0.85, 5)
    assert blocked > 1.3 * iid               # honest interval is clearly wider
    assert 0.8 < _mean_width(0.0, 5) / _mean_width(0.0, 1) < 1.3   # ...but not for white noise


def test_pace_difference_defaults_to_blocks():
    laps = _pace_laps()
    wide = pace_difference(laps, "ALP", "CHA", n_boot=3000)
    narrow = pace_difference(laps, "ALP", "CHA", n_boot=3000, block=1)
    assert (wide.high - wide.low) > (narrow.high - narrow.low)


# ---------- 3. OpenF1 stints and track status ----------
def test_openf1_stints_become_laps_with_tyre_life():
    stints = [{"Number": 16, "Stint": 1, "Compound": "medium", "LapStart": 1, "LapEnd": 3,
               "TyreAgeAtStart": 0},
              {"Number": 16, "Stint": 2, "Compound": "HARD", "LapStart": 4, "LapEnd": None,
               "TyreAgeAtStart": 2}]
    table = openf1_stint_laps(stints, last_lap=6)
    assert table["LapNumber"].tolist() == [1, 2, 3, 4, 5, 6]
    assert table["Compound"].tolist() == ["MEDIUM"] * 3 + ["HARD"] * 3
    assert table["TyreLife"].tolist() == [1, 2, 3, 3, 4, 5]    # a used set starts above 1
    assert table["FreshTyre"].tolist() == [True] * 3 + [False] * 3


def _msg(lap, text, flag=None):
    return {"Time": f"2024-01-01T13:{lap:02d}:00", "Lap": lap, "Category": "x", "Flag": flag,
            "Message": text}


def test_track_status_from_race_control_messages():
    rows = [_msg(2, "SAFETY CAR DEPLOYED"), _msg(3, "SAFETY CAR IN THIS LAP"),
            _msg(4, "VIRTUAL SAFETY CAR DEPLOYED"), _msg(4, "VIRTUAL SAFETY CAR ENDING"),
            _msg(7, "RED FLAG", flag="RED"), _msg(8, "PIT EXIT OPEN"),
            _msg(11, "SAFETY CAR DEPLOYED"),            # never closed: runs to the end
            _msg(5, "CLEAR IN TRACK SECTOR 3", flag="CLEAR"),
            {"Time": "x", "Lap": None, "Category": "SafetyCar", "Flag": None,
             "Message": "SAFETY CAR DEPLOYED"}]         # no lap number: ignored
    status = track_status_from_race_control(rows, last_lap=13)
    assert [status[lap] for lap in range(1, 14)] == [
        "1", "4", "4", "46", "1", "1", "5", "5", "1", "1", "4", "4", "4"]


@pytest.fixture
def race():
    return get_session(2024, 1, source=FakeRaceSource()).load()


class FakeOpenF1Race:
    def __init__(self, control=None, with_race=True):
        self.control, self.with_race = control, with_race

    def get_sessions(self, year):
        if not self.with_race:
            return []
        return [{"SessionKey": 9, "MeetingKey": 1, "Name": "Race", "Type": "Race",
                 "DateStart": "2024-01-01T13:00:00+00:00",
                 "DateEnd": "2024-01-01T15:00:00+00:00", "Year": year, "Cancelled": False}]

    def get_stints(self, session):
        return [{"Number": 16, "Stint": 1, "Compound": "MEDIUM", "LapStart": 1, "LapEnd": 3,
                 "TyreAgeAtStart": 0},
                {"Number": 16, "Stint": 2, "Compound": "HARD", "LapStart": 4, "LapEnd": 6,
                 "TyreAgeAtStart": 0},
                {"Number": 44, "Stint": 1, "Compound": "MEDIUM", "LapStart": 1, "LapEnd": 4,
                 "TyreAgeAtStart": 0},
                {"Number": 44, "Stint": 2, "Compound": "HARD", "LapStart": 5, "LapEnd": 6,
                 "TyreAgeAtStart": 2}]

    def get_race_control(self, session):
        return self.control if self.control is not None else [
            _msg(3, "SAFETY CAR DEPLOYED"), _msg(4, "SAFETY CAR IN THIS LAP")]


def test_openf1_replaces_inferred_stints_and_marks_safety_car_laps(race):
    load_openf1_timing(race, client=FakeOpenF1Race())
    alp, bra = race.laps.pick_drivers("ALP"), race.laps.pick_drivers("BRA")
    assert alp["Compound"].tolist() == ["MEDIUM"] * 3 + ["HARD"] * 3
    assert alp["TyreLife"].tolist() == [1, 2, 3, 1, 2, 3]
    assert bra["Stint"].tolist() == [1, 1, 1, 1, 2, 2]  # Jolpica alone would say all 1
    assert bra["TyreLife"].tolist() == [1, 2, 3, 4, 3, 4]
    assert alp["TrackStatus"].tolist() == ["1", "1", "4", "4", "4", "1"]
    assert len(race.laps.pick_green()) == 6
    assert race.track_status["Meaning"].tolist() == ["SafetyCar"] * 3


def test_without_race_control_the_107_percent_rule_stays(race):
    load_openf1_timing(race, client=FakeOpenF1Race(control=[]))
    assert "TrackStatus" not in race.laps.columns and "Compound" in race.laps.columns


def test_openf1_before_2023_and_without_a_race_say_so():
    old = get_session(2022, 1, source=FakeRaceSource()).load()
    with pytest.raises(DataNotAvailableError, match="2023"):
        load_openf1_timing(old, client=FakeOpenF1Race())
    new = get_session(2024, 1, source=FakeRaceSource()).load()
    with pytest.raises(DataNotAvailableError, match="no race session"):
        load_openf1_timing(new, client=FakeOpenF1Race(with_race=False))


# ---------- 4. FIA grid penalties ----------
def _entries(n=6):
    return [{"DriverId": c, "Number": i + 1, "GridPosition": i + 1}
            for i, c in enumerate("ABCDEFGH"[:n])]


def _grid(entries):
    return {e["DriverId"]: e["GridPosition"] for e in entries}


def test_race_control_messages_are_parsed_once_each():
    rows = [{"Message": "FIA STEWARDS: 5 PLACE GRID PENALTY FOR CAR 4 (NOR) - IMPEDING"},
            {"Message": "FIA STEWARDS: 5 PLACE GRID PENALTY FOR CAR 4 (NOR) - IMPEDING"},
            {"Message": "FIA STEWARDS: CAR 18 (STR) WILL START FROM THE PIT LANE"},
            {"Message": "FIA STEWARDS: CAR 55 (SAI) TO START FROM THE BACK OF THE GRID"},
            {"Message": "FIA STEWARDS: 10 SECOND TIME PENALTY FOR CAR 1 (VER)"},
            {"Message": "NO FURTHER INVESTIGATION"}, {"Message": None}]
    found = pen.parse_race_control(rows)
    assert [(p.kind, p.number, p.places) for p in found] == [
        ("places", 4, 5), ("pit_lane", 18, 0), ("back", 55, 0)]


def test_a_places_penalty_moves_the_cars_it_passes_up():
    out, lines = pen.apply_penalties(_entries(), [pen.GridPenalty("places", 3, number=1)])
    assert _grid(out) == {"B": 1, "C": 2, "D": 3, "A": 4, "E": 5, "F": 6}
    assert lines == ["A: 3 places back"]


def test_several_penalties_pit_lane_back_and_overflow():
    out, _ = pen.apply_penalties(_entries(), [
        pen.GridPenalty("places", 3, number=1), pen.GridPenalty("back", number=3)])
    assert _grid(out) == {"B": 1, "D": 2, "A": 3, "E": 4, "F": 5, "C": 6}
    out, _ = pen.apply_penalties(_entries(), [pen.GridPenalty("pit_lane", number=2)])
    assert _grid(out) == {"A": 1, "B": None, "C": 2, "D": 3, "E": 4, "F": 5}
    out, _ = pen.apply_penalties(_entries(), [pen.GridPenalty("places", 20, number=1)])
    assert out[0]["GridPosition"] == 6                       # cannot drop below last
    out, _ = pen.apply_penalties(_entries(), [pen.GridPenalty("places", 2, number=5),
                                              pen.GridPenalty("places", 1, number=5)])
    assert _grid(out)["E"] == 6                              # different penalties add up


def test_manual_rows_win_and_unknown_cars_are_reported():
    both = [pen.GridPenalty("places", 3, number=1),
            pen.GridPenalty("places", 1, driver_id="A", source="csv")]
    out, _ = pen.apply_penalties(_entries(), both)
    assert _grid(out)["A"] == 2
    out, lines = pen.apply_penalties(_entries(), [pen.GridPenalty("places", 2, number=99)])
    assert _grid(out) == {c: i + 1 for i, c in enumerate("ABCDEF")}
    assert "not an entered car" in lines[0]
    assert _entries()[0]["GridPosition"] == 1                # the input is never changed


def test_manual_file_is_validated(tmp_path):
    path = tmp_path / "p.csv"
    assert pen.read_manual(2026, 1, path) == []              # no file: nothing
    head = "Year,Round,DriverId,Places,Kind,Note\n"
    path.write_text("# comment\n" + head + "2026,22,A,5,places,engine\n"
                    "2026,22,B,0,pit_lane,\n2026,21,C,3,places,other race\n")
    rows = pen.read_manual(2026, 22, path)
    assert [(p.driver_id, p.kind, p.places) for p in rows] == [("A", "places", 5),
                                                               ("B", "pit_lane", 0)]
    for bad, text in (("2026,22,A,0,places,\n", "Places >= 1"),
                      ("2026,22,A,2,sideways,\n", "Kind"),
                      ("2026,22,,2,places,\n", "DriverId"),
                      ("2026,x,A,2,places,\n", "whole numbers")):
        path.write_text(head + bad)
        with pytest.raises(pen.PenaltyFileError, match=text):
            pen.read_manual(2026, 22, path)
    path.write_text("Year,Round\n1,2\n")
    with pytest.raises(pen.PenaltyFileError, match="missing columns"):
        pen.read_manual(2026, 22, path)


def test_live_quali_rows_use_the_penalised_grid(tmp_path, monkeypatch):
    class Penalised(fw.FakeOpenF1):
        def get_race_control(self, session):
            if session["Name"] == "Qualifying":
                return [{"Time": "t", "Lap": None, "Category": "Other", "Flag": None,
                         "Message": "FIA STEWARDS: 3 PLACE GRID PENALTY FOR CAR 1 (ALP)"}]
            return super().get_race_control(session)

    monkeypatch.setattr(pen, "PENALTY_FILE", tmp_path / "none.csv")  # no manual file
    s = fw.sources(quali_upto=6)
    when = clock(fw.at(2026, 6, "Qualifying", 3 * H))
    plain = build_live_rows(2026, 6, "quali", s.history, s.jolpica, s.weekend, s.weather,
                            s.live_forecast, first_year=2024, history_from=2024, now=when)
    hit = build_live_rows(2026, 6, "quali", s.history, s.jolpica, Penalised(), s.weather,
                          s.live_forecast, first_year=2024, history_from=2024, now=when)
    before = dict(zip(plain.race["DriverId"], plain.race["grid"]))
    after = dict(zip(hit.race["DriverId"], hit.race["grid"]))
    car1 = fw.DRIVERS[0]
    assert after[car1] == min(before[car1] + 3, 10)
    assert any("Grid penalties applied" in n and "3 places back" in n for n in hit.notes)
    assert sorted(after.values()) == sorted(before.values())   # still a valid 1..n grid


# ---------- 5. the title Monte Carlo is no longer made of independent races ----------
def _season(done=(1, 2)):
    from pitwall.season import Season
    return Season(2025, source=FakeFormSource(done_rounds=done)).load()


def test_teammates_share_a_car_shock():
    model = build_field_model(_season())
    shock = _season_shock(model, 40_000, np.random.default_rng(0), car_sd=0.30, driver_sd=0.15)
    i, j, k = (model.drivers.index(d) for d in ("ALP", "CHA", "BRA"))   # ALP, CHA: same team
    corr = np.corrcoef(shock.T)
    assert corr[i, j] == pytest.approx(0.09 / (0.09 + 0.0225), abs=0.03)   # 0.8
    assert abs(corr[i, k]) < 0.03
    assert not _season_shock(model, 5, np.random.default_rng(0), 0.0, 0.0).any()


def test_season_long_shocks_widen_the_title_race():
    season = _season()
    independent = simulate_championship(season, 60_000, car_sd=0.0, driver_sd=0.0)
    shocked = simulate_championship(season, 60_000)
    chance = lambda t: t.set_index("Driver")["TitleChance"]  # noqa: E731
    assert chance(shocked).sum() == pytest.approx(1.0)
    assert chance(shocked)["ALP"] < chance(independent)["ALP"]       # the leader is less sure
    assert chance(shocked)["BRA"] > chance(independent)["BRA"]       # the chaser more
    again = simulate_championship(season, 2000, seed=4)
    assert again.equals(simulate_championship(season, 2000, seed=4))
