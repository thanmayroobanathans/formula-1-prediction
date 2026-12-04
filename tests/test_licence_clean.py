"""Licence-clean mode: f1db only, and the export says so."""
import pandas as pd

from pitwall.predict.fan_export import licence_block, sources_used
from pitwall.sources.f1db_results import F1dbResults


class FakeLoader:
    def __init__(self):
        self.t = {
            "races": pd.DataFrame([{"id": 9, "year": 2026, "round": 1, "date": "2026-03-01",
                                    "time": None, "grandPrixId": "x", "circuitId": "c",
                                    "sprintRaceDate": None}]),
            "grands-prix": pd.DataFrame([{"id": "x", "name": "X Grand Prix"}]),
            "circuits": pd.DataFrame([{"id": "c", "name": "C", "placeName": "Town",
                                       "countryId": "nl", "latitude": 1.5, "longitude": 2.5}]),
            "drivers": pd.DataFrame([{"id": "d", "abbreviation": "DDD", "name": "D Driver"}]),
            "constructors": pd.DataFrame([{"id": "t", "name": "Team"}]),
            "races-race-results": pd.DataFrame([{
                "raceId": 9, "driverId": "d", "constructorId": "t", "positionDisplayOrder": 1,
                "positionNumber": 1, "positionText": "1", "driverNumber": 7, "laps": 50,
                "reasonRetired": None, "points": 25, "gridPositionNumber": 2}]),
            "races-qualifying-results": pd.DataFrame([{
                "raceId": 9, "driverId": "d", "constructorId": "t", "positionDisplayOrder": 1,
                "positionNumber": 1, "driverNumber": 7, "q1Millis": 80000.0, "q2Millis": None,
                "q3Millis": 79000.0, "timeMillis": None}]),
        }

    def table(self, name):
        return self.t[name]


def test_f1db_results_follow_the_results_contract():
    src = F1dbResults(FakeLoader())
    sched = src.get_schedule(2026)
    assert sched[0]["Round"] == 1 and sched[0]["EventName"] == "X Grand Prix"
    assert sched[0]["Lat"] == 1.5 and sched[0]["HasSprint"] is False
    res = src.get_results(2026, 1)[0]
    assert res["DriverId"] == "d" and res["Position"] == 1 and res["GridPosition"] == 2
    q = src.get_qualifying(2026, 1)[0]
    assert q["Q1Seconds"] == 80.0 and q["Q2Seconds"] is None and q["Q3Seconds"] == 79.0
    assert src.get_results(2026, 5) == [] and src.get_sprint_results(2026, 1) == []


def test_clean_record_is_commercially_ok_and_dirty_one_is_not():
    clean = {"licence_mode": "clean", "sources": ["f1db"],
             "availability": {"has_forecast": 1, "has_openf1": 1}}
    assert sources_used(clean) == ["f1db"]
    block = licence_block(clean)
    assert block["commercial_ok"] and not block["noncommercial_sources"]
    dirty = {"availability": {"has_forecast": 1}}
    assert not licence_block(dirty)["commercial_ok"]


def test_clean_only_export_skips_old_non_clean_records(tmp_path):
    import json
    import shutil
    from pathlib import Path

    from pitwall.predict.fan_export import build_all

    root = Path(__file__).resolve().parent.parent / "predictions"
    src = tmp_path / "records"
    src.mkdir()
    for f in list(root.glob("2026-22-*.json")) + list(root.glob("2026-23-pre.json")):
        shutil.copy(f, src / f.name)
    out = tmp_path / "out"
    info = build_all(src, out, clean_only=True)
    index = json.loads((out / "index.json").read_text())
    assert [g["gp_id"] for g in index["gps"]] == ["2026-23"]
    assert info["scorecards"] == 0
    assert not (out / "2026-22").exists()
    free = json.loads((out / "2026-23" / "pre.free.json").read_text())
    assert free["licence"]["commercial_ok"] is True


def test_publisher_rows_match_the_supabase_columns(tmp_path):
    import re
    import shutil
    from pathlib import Path

    from pitwall.predict.fan_export import build_all
    from pitwall.predict.fan_publish import collect

    root = Path(__file__).resolve().parent.parent
    sql = (root / "app/supabase/migrations/0001_init.sql").read_text()

    def columns(table):
        body = re.search(rf"create table {table} \((.*?)\n\);", sql, re.S).group(1)
        return {ln.split()[0] for ln in body.splitlines()
                if ln.strip() and not ln.strip().startswith(("--", "primary", "unique", "check"))}

    src = tmp_path / "r"
    src.mkdir()
    shutil.copy(root / "predictions" / "2026-23-pre.json", src)
    build_all(src, tmp_path / "e", clean_only=True)
    gps, free, paid = collect(tmp_path / "e")
    gps[0]["race_start"] = "2026-12-06T13:00:00+00:00"
    assert set(gps[0]) <= columns("gps")
    assert set(free[0]) <= columns("snapshot_free")
    assert set(paid[0]) <= columns("snapshot_paid")
