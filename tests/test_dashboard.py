"""Race dashboard data (pitwall/site/dashboard.py). Offline: OpenF1 is faked."""
import json

import pytest

from pitwall.site import dashboard as dash


def _lap(n, lap, start, dur, s=(30.0, 30.0, 30.0), pit=False):
    return {"driver_number": n, "lap_number": lap, "date_start": start, "lap_duration": dur,
            "duration_sector_1": s[0], "duration_sector_2": s[1], "duration_sector_3": s[2],
            "is_pit_out_lap": pit}


T = "2026-11-29T16:0{}:00+00:00"


def test_lap_ends_use_the_next_lap_start_else_start_plus_duration():
    laps = [_lap(1, 1, T.format(0), 90.0), _lap(1, 2, T.format(1).replace("01:00", "01:31"), 89.0)]
    ends = dash.lap_ends(laps)
    assert ends[1][1] == dash.ts(laps[1]["date_start"])
    assert ends[1][2] == pytest.approx(dash.ts(laps[1]["date_start"]) + 89.0)


def test_sector_colours_purple_green_yellow():
    laps = [_lap(1, 1, T.format(0), 90, (30, 30, 30)), _lap(2, 1, T.format(0), 91, (31, 29, 31)),
            _lap(1, 2, T.format(2), 89, (29.5, 30.5, 31))]
    marks = dash.sector_status(laps)
    assert marks[(1, 1)] == ["p", "p", "p"]
    assert marks[(2, 1)] == ["g", "p", "g"]          # a first lap is a personal best
    assert marks[(1, 2)] == ["p", "y", "y"]


def test_downsample_keeps_the_ends():
    pts = list(range(1000))
    out = dash.downsample(pts, 10)
    assert len(out) == 10 and out[0] == 0 and out[-1] == 999
    assert dash.downsample([1, 2], 10) == [1, 2]


def test_forecast_calls_read_the_records(tmp_path):
    rec = {"created_utc": "x", "pipeline": {"moment": {"models": ["B0 grid slot"]}},
           "drivers": [{"Driver": "RUS", "P_win": 0.49, "P_podium": 0.7},
                       {"Driver": "ANT", "P_win": 0.2, "P_podium": 0.6}]}
    (tmp_path / "2026-22-quali.json").write_text(json.dumps(rec))
    calls = dash.forecast_calls(2026, 22, tmp_path)
    assert list(calls) == ["quali"] and calls["quali"]["top"][0] == {
        "code": "RUS", "win": 0.49, "podium": 0.7}


class FakeOpenF1:
    """Two cars, three laps on a square track; car 63 wins."""

    def __init__(self):
        self.calls = []

    def __call__(self, endpoint, **params):
        self.calls.append((endpoint, params))
        if endpoint == "sessions":
            return [{"session_key": 9, "date_start": "2026-11-29T16:00:00+00:00",
                     "date_end": "2026-11-29T17:00:00+00:00", "country_name": "Testland",
                     "circuit_short_name": "Ring", "is_cancelled": False}]
        if endpoint == "drivers":
            return [{"driver_number": 63, "name_acronym": "RUS", "full_name": "G R",
                     "team_name": "M", "team_colour": "00D2BE"},
                    {"driver_number": 12, "name_acronym": "ANT", "full_name": "K A",
                     "team_name": "M", "team_colour": "00D2BE"}]
        if endpoint == "laps":
            out = []
            for n, base in ((63, 0.0), (12, 2.0)):
                for lap in (1, 2, 3):
                    start = 1764432000 + 600 + base + (lap - 1) * 90
                    iso = dash.dt.datetime.fromtimestamp(start, dash.dt.timezone.utc).isoformat()
                    out.append(_lap(n, lap, iso, 90.0, (30, 30, 30)))
            return out
        if endpoint == "stints":
            return [{"driver_number": n, "stint_number": 1, "lap_start": 1, "lap_end": 3,
                     "compound": "MEDIUM", "tyre_age_at_start": 0} for n in (63, 12)]
        if endpoint == "race_control":
            return [{"lap_number": 1, "date": "2026-11-29T16:10:00+00:00", "flag": "GREEN",
                     "message": "GREEN LIGHT - PIT EXIT OPEN"}]
        if endpoint == "location":
            rows, t0 = [], 1764432000 + 600
            for k in range(0, 300 * 4):          # 4 Hz for 300 s, around a square
                t = t0 + k / 4
                f = (t - t0) % 90 / 90
                side, u = int(f * 4), (f * 4) % 1
                x, y = [(u, 0), (1, u), (1 - u, 1), (0, 1 - u)][side]
                rows.append({"date": dash.dt.datetime.fromtimestamp(
                    t, dash.dt.timezone.utc).isoformat(), "x": 1000 * x + 1, "y": 1000 * y + 1})
            return rows
        if endpoint == "car_data":
            return [{"date": dash.dt.datetime.fromtimestamp(1764432600 + k / 4,
                                                            dash.dt.timezone.utc).isoformat(),
                     "speed": 200, "throttle": 100, "brake": 0, "n_gear": 7, "drs": 0}
                    for k in range(360)]
        return []


def test_build_a_whole_race_from_fake_openf1(monkeypatch, tmp_path):
    monkeypatch.setattr(dash, "get", FakeOpenF1())
    monkeypatch.setattr(dash.time, "time", lambda: 1764432000 + 10 * 3600)
    data = dash.build(2026, 1, records=tmp_path)
    assert data["result"] == ["RUS", "ANT"] and data["meta"]["laps"] == 3
    last = data["frames"][-1]["order"]
    assert [r["pos"] for r in last] == [1, 2] and last[1]["gap"] == pytest.approx(2.0)
    assert all(r["xy"] for r in last) and len(data["track"]) > 10
    assert data["telemetry"][0]["points"][-1][0] > 0 and data["rc"][0]["flag"] == "GREEN"
    path = dash.write_race(data, tmp_path)
    index = json.loads(dash.write_index(tmp_path).read_text())
    assert path.name == "race-2026-01.json" and index["races"][0]["event"] == "Testland"
