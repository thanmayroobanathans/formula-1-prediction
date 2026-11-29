"""Ported from PR #8 (limitations-fixes): free OpenF1 tyre stints and track status, and the
season-long (correlated) shocks of the championship Monte Carlo."""
from __future__ import annotations

import numpy as np
import pytest

from pitwall import get_session, load_openf1_timing
from pitwall.analysis import simulate_championship
from pitwall.analysis.montecarlo import _season_shock, build_field_model
from pitwall.errors import DataNotAvailableError
from pitwall.timing import openf1_stint_laps, track_status_from_race_control
from test_phase3 import FakeFormSource
from test_phase4 import FakeRaceSource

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


def test_without_race_control_there_is_no_track_status(race):
    load_openf1_timing(race, client=FakeOpenF1Race(control=[]))
    assert "TrackStatus" not in race.laps.columns and "Compound" in race.laps.columns


def test_openf1_before_2023_and_without_a_race_say_so():
    old = get_session(2022, 1, source=FakeRaceSource()).load()
    with pytest.raises(DataNotAvailableError, match="2023"):
        load_openf1_timing(old, client=FakeOpenF1Race())
    new = get_session(2024, 1, source=FakeRaceSource()).load()
    with pytest.raises(DataNotAvailableError, match="no race session"):
        load_openf1_timing(new, client=FakeOpenF1Race(with_race=False))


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
