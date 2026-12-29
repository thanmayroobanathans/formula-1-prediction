"""Race replay data: a tiny made-up race of three cars on a round track."""
from __future__ import annotations

import datetime as dt
import json
import math

import pytest

from pitwall.cli_extra import pick_rounds
from pitwall.replay_data import (
    RaceData, build_replay, delta_decode, lap_table, match_round, race_sessions, write_replay,
)
from pitwall.sources.openf1 import _interval_record

T0 = dt.datetime(2025, 5, 4, 13, 0, tzinfo=dt.timezone.utc)
LAP = 60.0
OFFSET = {1: 0.0, 2: 2.0, 3: 5.0}          # seconds behind the leader
LAST_LAP = {1: 5, 2: 5, 3: 3}               # car 3 retires after lap 3


def iso(seconds: float) -> str:
    return (T0 + dt.timedelta(seconds=seconds)).isoformat()


def fake_race() -> RaceData:
    laps, locs, intervals = [], {}, []
    for n, off in OFFSET.items():
        for lap in range(1, LAST_LAP[n] + 1):
            laps.append({"Number": n, "LapNumber": lap, "LapSeconds": LAP,
                         "PitOutLap": False, "DateStart": iso((lap - 1) * LAP + off)})
        end = LAST_LAP[n] * LAP + off
        rows = []
        t = 0.0
        while t <= end:
            a = 2 * math.pi * (t - off) / LAP
            rows.append({"Time": iso(t), "X": 1000 * math.cos(a), "Y": 1000 * math.sin(a)})
            t += 0.27
        locs[n] = rows
        for k in range(0, int(end), 4):
            intervals.append({"Time": iso(k), "Number": n, "Gap": off, "LapsDown": 0})
    return RaceData(
        session={"SessionKey": 9, "Name": "Race", "DateStart": iso(0), "DateEnd": iso(400),
                 "Year": 2025, "Circuit": "Round", "Location": "Testville"},
        drivers=[{"Number": n, "Driver": f"D{n}", "FullName": f"Driver {n}", "Team": "T",
                  "TeamColour": "3671C6"} for n in OFFSET],
        laps=laps,
        stints=[{"Number": 1, "Stint": 1, "Compound": "MEDIUM", "LapStart": 1, "LapEnd": 2,
                 "TyreAgeAtStart": 0},
                {"Number": 1, "Stint": 2, "Compound": "HARD", "LapStart": 3, "LapEnd": 5,
                 "TyreAgeAtStart": 0},
                {"Number": 2, "Stint": 1, "Compound": "MEDIUM", "LapStart": 1, "LapEnd": 5,
                 "TyreAgeAtStart": 3},
                {"Number": 3, "Stint": 1, "Compound": "SOFT", "LapStart": 1, "LapEnd": 3,
                 "TyreAgeAtStart": 0}],
        positions=[{"Time": iso(-300), "Number": n, "Position": n} for n in OFFSET],
        intervals=intervals,
        pits=[{"Number": 1, "Lap": 2, "LaneSeconds": 21.4, "StopSeconds": 2.3}],
        control=[{"Time": iso(130), "Lap": 3, "Category": "SafetyCar", "Flag": None,
                  "Message": "SAFETY CAR DEPLOYED"},
                 {"Time": iso(170), "Lap": 3, "Category": "SafetyCar", "Flag": None,
                  "Message": "SAFETY CAR IN THIS LAP"},
                 {"Time": iso(200), "Lap": 4, "Category": "Flag", "Flag": "GREEN",
                  "Message": "GREEN LIGHT - PIT EXIT OPEN"},
                 {"Time": iso(301), "Lap": 5, "Category": "Flag", "Flag": "CHEQUERED",
                  "Message": "CHEQUERED FLAG"}],
        locations=locs)


@pytest.fixture(scope="module")
def replay() -> dict:
    return build_replay(fake_race(), {"Round": 7, "EventName": "Test Grand Prix"}, n_sims=2000)


def test_meta_and_drivers(replay):
    m = replay["meta"]
    assert (m["id"], m["name"], m["laps"], m["winner"]) == ("2025-07", "Test Grand Prix", 5, 1)
    assert [d["code"] for d in replay["drivers"]] == ["D1", "D2", "D3"]
    assert replay["drivers"][0]["colour"] == "#3671C6"
    assert "OpenF1" in m["credit"] and "f1-race-replay" in m["credit"]
    assert 0 <= m["oddsLogLoss"] < 0.1   # the leader led all the way
    assert m["mapCoverage"] > 0.99


def test_car_positions_round_trip(replay):
    xs = delta_decode(replay["cars"]["1"]["x"])
    ys = delta_decode(replay["cars"]["1"]["y"])
    step = replay["meta"]["step"]
    for i in (0, 15, 100, 250):
        a = 2 * math.pi * (i * step) / LAP
        assert xs[i] == pytest.approx(100 * math.cos(a), abs=4)
        assert ys[i] == pytest.approx(100 * math.sin(a), abs=4)
    # car 3 stops after its third lap: hidden from then on
    x3 = delta_decode(replay["cars"]["3"]["x"])
    assert x3[int(3 * LAP + 5 + 10)] is None and x3[100] is not None


def test_track_outline_is_one_lap(replay):
    pts = list(zip(replay["track"][::2], replay["track"][1::2]))
    assert len(pts) > 50
    assert all(abs(math.hypot(x, y) - 100) < 1.5 for x, y in pts)


def test_laps_tyres_pits(replay):
    assert replay["laps"]["1"] == [0.0, 60.0, 120.0, 180.0, 240.0, 300.0]
    assert replay["tyres"]["1"] == [[1, 2, "M", 0], [3, 5, "H", 0]]
    assert replay["pits"] == [[1, 2, 21.4]]
    assert replay["order"][:3] == [[0.0, 1, 1], [0.0, 2, 2], [0.0, 3, 3]]


def test_safety_car_period_and_messages(replay):
    # all laps of the made-up race are at full speed, so the period ends at the next lap start
    assert replay["periods"] == [[130.0, 180.0, "SC"]]
    texts = [m[2] for m in replay["messages"]]
    assert "SAFETY CAR DEPLOYED" in texts and "CHEQUERED FLAG" in texts
    assert not any("GREEN LIGHT" in t for t in texts)


def test_gap_series(replay):
    assert replay["gaps"]["2"][3] == 2.0
    assert replay["gaps"]["3"][0] == 5.0


def test_lap_table_uses_only_the_past():
    data = fake_race()
    rp = build_replay(data, None, n_sims=500)
    assert rp["meta"]["id"] == "2025-00"
    from pitwall.replay_data import _interval_events, _lap_times, _order_events
    t0, per = _lap_times(data)
    table = lap_table(data, per, _order_events(data, t0), _interval_events(data, t0), 5)
    lap1 = table[table["Lap"] == 1].set_index("DriverId")
    # after lap 1 car 1 has run only mediums: one stop still owed; car 2 likewise
    assert lap1.loc["1", "StopsLeft"] == 1 and lap1.loc["2", "StopsLeft"] == 1
    lap3 = table[table["Lap"] == 3].set_index("DriverId")
    assert lap3.loc["1", "StopsLeft"] == 0          # has used medium and hard
    assert lap3.loc["3", "Running"] == 1
    lap4 = table[table["Lap"] == 4].set_index("DriverId")
    assert lap4.loc["3", "Running"] == 0            # retired after lap 3
    # changing the future (car 2 pits on lap 5) must not change lap-1 inputs
    data.stints.append({"Number": 2, "Stint": 2, "Compound": "HARD", "LapStart": 5,
                        "LapEnd": 5, "TyreAgeAtStart": 0})
    again = lap_table(data, per, _order_events(data, t0), _interval_events(data, t0), 5)
    assert again[again["Lap"] == 1].equals(table[table["Lap"] == 1])


def test_win_odds(replay):
    odds = replay["odds"]
    assert [o[0] for o in odds] == [1, 2, 3, 4, 5]
    for _, _, p in odds:
        assert sum(p.values()) == pytest.approx(1.0, abs=0.01)
    assert odds[-1][2].get("1", 0) > 0.9            # the leader at the flag
    assert odds[0][2]["1"] > odds[0][2].get("3", 0)
    assert "3" not in odds[3][2]                    # retired car has no chance


def test_write_replay_index(tmp_path, replay):
    path = write_replay(replay, tmp_path)
    again = json.loads(path.read_text())
    assert again["meta"]["id"] == "2025-07"
    write_replay(replay, tmp_path)   # same race again: one index line
    index = json.loads((tmp_path / "index.json").read_text())
    assert [r["id"] for r in index["races"]] == ["2025-07"]
    assert index["races"][0]["winner"] == "D1"


def test_sessions_and_rounds():
    class Client:
        def get_sessions(self, year):
            return [{"Name": "Race", "DateStart": iso(0), "DateEnd": iso(7200),
                     "Cancelled": False},
                    {"Name": "Sprint", "DateStart": iso(-86400), "DateEnd": iso(-80000),
                     "Cancelled": False},
                    {"Name": "Race", "DateStart": iso(86400 * 30), "DateEnd": iso(86400 * 30),
                     "Cancelled": False}]
    got = race_sessions(Client(), 2025, now=T0 + dt.timedelta(days=1))
    assert [s["DateStart"] for s in got] == [iso(0)]
    sched = [{"Round": 6, "Date": "2025-04-27", "EventName": "A"},
             {"Round": 7, "Date": "2025-05-04", "EventName": "B"}]
    assert match_round(sched, got[0])["Round"] == 7
    assert pick_rounds("all", [1, 2, 3]) == [1, 2, 3]
    assert pick_rounds("last2", [1, 2, 3]) == [2, 3]
    assert pick_rounds("1,3", [1, 2, 3]) == [1, 3]


def test_interval_record_lapped():
    assert _interval_record({"date": "x", "driver_number": 4, "gap_to_leader": "+1 LAP"}) == {
        "Time": "x", "Number": 4, "Gap": None, "LapsDown": 1}
    assert _interval_record({"date": "x", "driver_number": 4, "gap_to_leader": 3.2})["Gap"] == 3.2


def test_control_periods_follow_the_laps():
    from pitwall.replay_data import _control
    # leader laps: 90 s, then three slow safety-car laps of 130 s, then 90 s again
    starts = [0, 90, 220, 350, 480, 570, 660]
    per = {1: [(i + 1, float(t), None) for i, t in enumerate(starts)]}
    data = fake_race()

    def msg(t, text, flag=None):
        return {"Time": iso(t), "Lap": 0, "Message": text, "Flag": flag}

    data.control = [msg(100, "SAFETY CAR DEPLOYED"),
                    msg(200, "INCIDENT INVOLVING CAR 6 NOTED - SAFETY CAR INFRINGEMENT"),
                    msg(600, "RED FLAG - RACE SUSPENDED", "RED"),
                    msg(700, "CAR 4 (NOR) - RED FLAG INFRINGEMENT"),
                    msg(900, "SAFETY CAR LIGHTS ON"),
                    msg(990, "GREEN LIGHT - PIT EXIT OPEN", "GREEN"),
                    msg(1000, "CHEQUERED FLAG", "CHEQUERED")]
    periods, messages = _control(data, T0.timestamp(), 1100.0, per)
    # no "in this lap" message: the SC ends when the leader laps at speed again (t = 480)
    assert periods[0] == [100.0, 480.0, "SC"]
    assert [600.0, 900.0, "RED"] in periods
    assert not any(p[2] == "RED" and p[0] == 1000.0 for p in periods)   # chequered is not red
    assert all("INFRINGEMENT" not in m[2] for m in messages)


def test_locations_are_fetched_in_parts():
    from pitwall.sources.openf1 import OpenF1Client

    calls = []
    rows = [{"date": f"2025-05-04T13:{m:02d}:{s:02d}+00:00", "x": m, "y": s}
            for m in range(40) for s in range(60)]                 # 2400 rows

    class Client(OpenF1Client):
        def _session_rows(self, endpoint, session, **extra):
            calls.append(extra)
            after = extra.get("date>")
            rest = [r for r in rows if after is None or r["date"] >= after]
            return rest[:1000]                                       # the server's cut

    got = Client().get_locations({"SessionKey": 1}, 4)
    assert len(got) == 2400 and got[-1]["X"] == 39
    assert calls[0] == {"driver_number": 4} and "date>" in calls[1]


def test_lap_tables_and_tuning(tmp_path, monkeypatch):
    from pitwall.predict import inrace_tune
    build_replay(fake_race(), {"Round": 7, "EventName": "T"}, n_sims=500, laps_out=tmp_path)
    table = (tmp_path / "2025-07.csv").read_text().splitlines()
    assert table[0].split(",")[-3:] == ["Time", "Winner", "TotalLaps"]
    tables = inrace_tune.load_tables(tmp_path, {2025})
    assert list(tables) == ["2025-07"] and inrace_tune.load_tables(tmp_path, {2024}) == {}
    monkeypatch.setattr(inrace_tune, "GRID", {"lap_sd": (0.35, 2.2), "grid_power": (1.0, 3.0)})
    result = inrace_tune.tune(tables, tables, n_sims=500, passes=1, every=1)
    assert result["train_loss"]["tuned"] <= result["train_loss"]["default"]
    assert set(result["params"]) >= {"lap_sd", "grid_power", "pace_horizon"}
    out = tmp_path / "params.json"
    inrace_tune.write(result, out)
    from pitwall.replay_data import load_params
    assert load_params(out, n_sims=123).n_sims == 123
