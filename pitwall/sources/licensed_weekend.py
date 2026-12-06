"""Business edition: this weekend's qualifying from a source you are licensed to use.

f1db (CC BY 4.0) is the licence-clean backbone, but its release for a race weekend comes
out after the race, so on Saturday evening it has no qualifying for the coming race and
the 'quali' prediction (the most accurate moment) cannot run in licence-clean mode.

`LicensedWeekendResults` wraps `F1dbResults` and fills that one gap from a folder:

    weekend/
      license.json                  who the data is from and on what terms (required)
      2026-r23-qualifying.csv       position,driver,q1,q2,q3   (driver: f1db id or 3-letter code)

The CSV can be exported from a commercial timing feed (pitwall-ingest `licensed_timing`)
or typed in from the official classification, IF your licence/legal review allows it.
`license.json` uses the pitwall-ingest LicenseTag fields; in licence-clean mode a tag
that does not allow commercial use is refused. f1db data always wins when it exists.
"""
from __future__ import annotations

import csv
import json
import os
from pathlib import Path
from typing import Any

from ..errors import PitwallError
from .base import Record, parse_time_to_seconds
from .f1db_results import F1dbResults

DEFAULT_DIR = Path(os.environ.get("PITWALL_WEEKEND_DIR", "weekend"))
SOURCE_ID = "weekend-feed"


class WeekendLicenceError(PitwallError):
    """The weekend folder's licence does not allow this use."""


def load_tag(directory: Path) -> dict[str, Any]:
    """Validated licence tag of the weekend folder (pitwall-ingest rules)."""
    path = directory / "license.json"
    if not path.exists():
        raise WeekendLicenceError(f"{path} is missing: every weekend feed must declare its licence")
    raw = json.loads(path.read_text())
    try:
        from pitwall_ingest.licensing import LicenseTag
    except ImportError as exc:  # the ingest layer is the single source of licence rules
        raise WeekendLicenceError("install the ingest layer: pip install -e ./ingest") from exc
    return LicenseTag.from_dict(raw).to_dict()  # raises if the tag contradicts its licence


class LicensedWeekendResults:
    """ResultsSource: f1db, plus this weekend's qualifying from the licensed folder."""

    def __init__(self, base: F1dbResults, directory: Path | str = DEFAULT_DIR,
                 commercial_only: bool = True) -> None:
        self.base = base
        self.directory = Path(directory)
        self.commercial_only = commercial_only
        self.used: set[str] = set()
        self._tag: dict[str, Any] | None = None

    # ---- licence ----
    @property
    def tag(self) -> dict[str, Any]:
        if self._tag is None:
            self._tag = load_tag(self.directory)
            if self.commercial_only and not self._tag["commercial_allowed"]:
                raise WeekendLicenceError(
                    f"{self.directory}/license.json: {self._tag['license_type']} from "
                    f"{self._tag['source_name']} does not allow commercial use")
        return self._tag

    def sources_used(self) -> list[str]:
        return ["f1db", *sorted(self.used)]

    def licence_tags(self) -> dict[str, dict[str, Any]]:
        return {SOURCE_ID: self.tag} if SOURCE_ID in self.used else {}

    # ---- ResultsSource ----
    def get_qualifying(self, year: int, rnd: int) -> list[Record]:
        rows = self.base.get_qualifying(year, rnd)
        if rows:
            return rows
        path = self.directory / f"{year}-r{int(rnd):02d}-qualifying.csv"
        if not path.exists():
            return []
        _ = self.tag  # licence check before any row is used
        rows = self._read_qualifying(path, year, rnd)
        if rows:
            self.used.add(SOURCE_ID)
        return rows

    def __getattr__(self, name: str) -> Any:
        return getattr(self.base, name)

    # ---- parsing ----
    def _entrants(self, year: int) -> dict[str, dict[str, Any]]:
        """f1db id and 3-letter code -> {DriverId, Driver, FullName, TeamId, Team, Number}
        for drivers who raced this season (latest team wins)."""
        known: dict[str, dict[str, Any]] = {}
        for race in self.base.get_schedule(year):
            for r in self.base.get_results(year, int(race["Round"])):
                info = {k: r.get(k) for k in ("DriverId", "Driver", "FullName", "TeamId",
                                              "Team", "Number")}
                known[str(r["DriverId"]).lower()] = info
                if r.get("Driver"):
                    known[str(r["Driver"]).lower()] = info
        return known

    def _read_qualifying(self, path: Path, year: int, rnd: int) -> list[Record]:
        entrants = self._entrants(year)
        rows: list[Record] = []
        with open(path, newline="") as f:
            for line in csv.DictReader(f):
                key = str(line.get("driver", "")).strip().lower()
                info = entrants.get(key)
                if info is None:
                    raise PitwallError(f"{path}: unknown driver {line.get('driver')!r} "
                                       "(use the f1db id, e.g. 'max-verstappen', or the code)")
                rows.append({
                    "Round": int(rnd), **info,
                    "Team": line.get("team") or info["Team"],
                    "Position": float(line["position"]),
                    "Q1Seconds": parse_time_to_seconds(line.get("q1") or None),
                    "Q2Seconds": parse_time_to_seconds(line.get("q2") or None),
                    "Q3Seconds": parse_time_to_seconds(line.get("q3") or None),
                })
        positions = sorted(int(r["Position"]) for r in rows)
        if positions != list(range(1, len(rows) + 1)):
            raise PitwallError(f"{path}: positions must be 1..{len(rows)} with no gaps")
        if len({r["DriverId"] for r in rows}) != len(rows):
            raise PitwallError(f"{path}: a driver appears twice")
        return sorted(rows, key=lambda r: r["Position"])


__all__ = ["LicensedWeekendResults", "WeekendLicenceError", "SOURCE_ID", "DEFAULT_DIR"]
