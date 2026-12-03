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
