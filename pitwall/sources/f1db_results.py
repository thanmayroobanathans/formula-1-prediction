"""f1db as a ResultsSource: the licence-clean replacement for Jolpica.

f1db (CC BY 4.0, commercial use allowed with attribution) carries the season calendar,
race results and qualifying results of the current season. Nothing here touches the
network beyond the f1db release the loader already downloads. Per-lap data and
championship standings are not needed by the model and are returned empty.
"""
from __future__ import annotations

from typing import Any

import pandas as pd

from .base import Record
from .f1db import F1dbLoader, _records


def _num(value: Any) -> float | None:
    try:
        v = float(value)
    except (TypeError, ValueError):
        return None
    return None if v != v else v


class F1dbResults:
    """Follows ResultsSource, backed by the f1db CSV release."""

    def __init__(self, loader: F1dbLoader | None = None) -> None:
        self.loader = loader or F1dbLoader()

    def _race(self, year: int, rnd: int) -> pd.Series | None:
        races = self.loader.table("races")
        hit = races[(races["year"] == year) & (races["round"] == rnd)]
        return hit.iloc[0] if len(hit) else None

    def get_schedule(self, year: int) -> list[Record]:
        races = self.loader.table("races")
        races = races[races["year"] == year].sort_values("round")
        gps = self.loader.table("grands-prix").set_index("id")
        circuits = self.loader.table("circuits").set_index("id")
        out = []
        for r in races.itertuples(index=False):
            c = circuits.loc[r.circuitId] if r.circuitId in circuits.index else None
            out.append({
                "Round": int(r.round), "EventName": str(gps["name"].get(r.grandPrixId, "")),
                "Date": str(r.date), "Time": None if pd.isna(r.time) else str(r.time),
                "CircuitId": r.circuitId,
                "Circuit": None if c is None else c.get("name"),
                "Locality": None if c is None else c.get("placeName"),
                "Country": None if c is None else c.get("countryId"),
                "Lat": None if c is None else _num(c.get("latitude")),
                "Long": None if c is None else _num(c.get("longitude")),
                "HasSprint": bool(pd.notna(r.sprintRaceDate)),
            })
        return out

    def get_results(self, year: int, rnd: int) -> list[Record]:
        race = self._race(year, rnd)
        if race is None:
            return []
        df = self.loader.table("races-race-results")
        df = df[df["raceId"] == race["id"]].sort_values("positionDisplayOrder")
        drivers = self.loader.table("drivers").set_index("id")
        teams = self.loader.table("constructors").set_index("id")
        rows = []
        for r in df.itertuples(index=False):
            d = drivers.loc[r.driverId] if r.driverId in drivers.index else None
            pos = r.positionText
            rows.append({
                "Round": rnd, "DriverId": r.driverId,
                "Driver": None if d is None else d.get("abbreviation"),
                "Number": _num(r.driverNumber),
                "FullName": None if d is None else d.get("name"),
                "TeamId": r.constructorId,
                "Team": teams["name"].get(r.constructorId, r.constructorId),
                "GridPosition": _num(r.gridPositionNumber) or 0,
                "Position": _num(r.positionNumber), "ClassifiedPosition": str(pos),
                "Status": "" if pd.isna(r.reasonRetired) else str(r.reasonRetired),
                "Points": _num(r.points) or 0.0, "LapsCompleted": _num(r.laps),
                "FastestLapSeconds": None,
            })
        return rows

    def get_sprint_results(self, year: int, rnd: int) -> list[Record]:
        return []

    def get_qualifying(self, year: int, rnd: int) -> list[Record]:
        race = self._race(year, rnd)
        if race is None:
            return []
        df = self.loader.table("races-qualifying-results")
        df = df[df["raceId"] == race["id"]].sort_values("positionDisplayOrder")
        drivers = self.loader.table("drivers").set_index("id")
        teams = self.loader.table("constructors").set_index("id")
        rows = []
        for r in df.itertuples(index=False):
            d = drivers.loc[r.driverId] if r.driverId in drivers.index else None
            q1 = r.q1Millis if pd.notna(r.q1Millis) else r.timeMillis
            rows.append({
                "Round": rnd, "DriverId": r.driverId,
                "Driver": None if d is None else d.get("abbreviation"),
                "Number": _num(r.driverNumber),
                "FullName": None if d is None else d.get("name"),
                "TeamId": r.constructorId,
                "Team": teams["name"].get(r.constructorId, r.constructorId),
                "Position": _num(r.positionNumber),
                "Q1Seconds": None if pd.isna(q1) else q1 / 1000,
                "Q2Seconds": None if pd.isna(r.q2Millis) else r.q2Millis / 1000,
                "Q3Seconds": None if pd.isna(r.q3Millis) else r.q3Millis / 1000,
            })
        return rows

    def get_laps(self, year: int, rnd: int) -> list[Record]:
        return []

    def get_pitstops(self, year: int, rnd: int) -> list[Record]:
        race = self._race(year, rnd)
        if race is None:
            return []
        df = self.loader.table("races-pit-stops")
        df = df[df["raceId"] == race["id"]]
        return _records(pd.DataFrame({
            "DriverId": df["driverId"], "LapNumber": df["lap"], "Stop": df["stop"],
            "DurationSeconds": df["timeMillis"] / 1000}))

    def get_season_results(self, year: int, sprint: bool = False) -> list[Record]:
        if sprint:
            return []
        out: list[Record] = []
        for race in self.get_schedule(year):
            out += self.get_results(year, int(race["Round"]))
        return out

    def get_driver_standings(self, year: int, rnd: int | None = None) -> list[Record]:
        return []

    def get_constructor_standings(self, year: int, rnd: int | None = None) -> list[Record]:
        return []
