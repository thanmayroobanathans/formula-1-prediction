"""FIA grid penalties for the live 'quali' prediction.

Qualifying order is not always the starting grid: a driver can be sent back N places, to
the back of the grid, or to the pit lane. The historical rows the models train on use the
REAL starting grid, so a live prediction that uses the qualifying order is slightly
inconsistent. Two free sources are read:

1. OpenF1 race control messages of the qualifying and race sessions (2023+), parsed with
   `parse_race_control`: "5 PLACE GRID PENALTY FOR CAR 18 (STR)", "... START FROM THE PIT
   LANE", "... BACK OF THE GRID". Only penalties announced INSIDE a session window are in
   that feed; penalties published later in FIA documents (for example engine parts) are not.
2. A hand-typed file, data/penalties/grid_penalties.csv (Year, Round, DriverId, Places,
   Kind, Note), which always wins for the penalties it lists. Use it for the rest.

`apply_penalties` is a simplification of the sporting regulations: penalties are applied
one after another in qualifying order, each driver dropping N places in the order as it is
at that moment (the cars he passes each move up one place). Several different penalties
for one car are added up.
"""
from __future__ import annotations

import logging
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pandas as pd

from ..errors import PitwallError
from ..sources.base import Record

log = logging.getLogger(__name__)
PENALTY_FILE = Path("data/penalties/grid_penalties.csv")
CSV_COLUMNS = ["Year", "Round", "DriverId", "Places", "Kind", "Note"]
KINDS = ("places", "pit_lane", "back")
_PLACES = re.compile(r"(\d+)[\s-]*PLACES?\s+GRID\s+PENALTY\s+FOR\s+CAR\s+(\d+)")
_PIT_LANE = re.compile(r"CAR\s+(\d+)\b.*?\b(?:PIT\s*LANE\s+START|START\w*\s+FROM\s+THE\s+PIT\s*LANE)")
_BACK = re.compile(r"CAR\s+(\d+)\b.*?\b(?:BACK\s+OF\s+THE\s+GRID)")


class PenaltyFileError(PitwallError):
    """data/penalties/grid_penalties.csv has a bad row."""


@dataclass(frozen=True)
class GridPenalty:
    """One penalty for one car. `places` is used when kind == 'places'."""

    kind: str                  # 'places', 'pit_lane' or 'back'
    places: int = 0
    number: int | None = None  # car number (OpenF1 messages)
    driver_id: str | None = None  # f1db driver id (the CSV)
    source: str = "openf1"
    note: str = ""

    def describe(self) -> str:
        who = self.driver_id or f"car {self.number}"
        what = {"places": f"{self.places} places back", "pit_lane": "pit lane start",
                "back": "back of the grid"}[self.kind]
        return f"{who}: {what} ({self.source})"


def parse_race_control(rows: list[Record]) -> list[GridPenalty]:
    """Grid penalties found in race control messages (exact repeats counted once)."""
    seen: set[tuple[str, int, int]] = set()
    found: list[GridPenalty] = []
    for row in rows:
        text = str(row.get("Message") or "").upper()
        if "PENALTY" not in text and "START" not in text and "BACK OF THE GRID" not in text:
            continue
        for pattern, kind in ((_PLACES, "places"), (_PIT_LANE, "pit_lane"), (_BACK, "back")):
            match = pattern.search(text)
            if not match:
                continue
            number = int(match.group(2) if kind == "places" else match.group(1))
            places = int(match.group(1)) if kind == "places" else 0
            key = (kind, number, places)
            if key not in seen:
                seen.add(key)
                found.append(GridPenalty(kind, places, number=number, note=text[:120]))
            break
    return found


def read_manual(year: int, rnd: int, path: Path | str = PENALTY_FILE) -> list[GridPenalty]:
    """The rows of the hand-typed file for one race (PenaltyFileError on a bad row)."""
    target = Path(path)
    if not target.exists():
        return []
    table = pd.read_csv(target, comment="#", dtype=str, keep_default_na=False)
    missing = [c for c in CSV_COLUMNS[:5] if c not in table.columns]
    if missing:
        raise PenaltyFileError(f"{target}: missing columns {missing} (need {CSV_COLUMNS}).")
    out = []
    for i, row in enumerate(table.to_dict("records"), start=2):
        if not row["Year"].strip():
            continue
        try:
            y, r = int(row["Year"]), int(row["Round"])
            places = int(row["Places"] or 0)
        except ValueError as exc:
            raise PenaltyFileError(f"{target} line {i}: Year, Round and Places must be "
                                   f"whole numbers ({exc}).") from exc
        kind = row["Kind"].strip().lower() or "places"
        if kind not in KINDS:
            raise PenaltyFileError(f"{target} line {i}: Kind must be one of {KINDS}.")
        if kind == "places" and places < 1:
            raise PenaltyFileError(f"{target} line {i}: a 'places' penalty needs Places >= 1.")
        if not row["DriverId"].strip():
            raise PenaltyFileError(f"{target} line {i}: DriverId is empty.")
        if (y, r) == (year, rnd):
            out.append(GridPenalty(kind, places, driver_id=row["DriverId"].strip(),
                                   source="csv", note=row.get("Note", "")))
    return out


def collect(weekend: Any, sessions: dict[str, Record], year: int, rnd: int,
            path: Path | str = PENALTY_FILE) -> list[GridPenalty]:
    """Penalties from OpenF1 race control (qualifying and race sessions, whichever is
    readable) plus the hand-typed file."""
    found: list[GridPenalty] = []
    if weekend is not None and hasattr(weekend, "get_race_control"):
        for name in ("Qualifying", "Race"):
            session = sessions.get(name)
            if session is None:
                continue
            try:
                found += parse_race_control(weekend.get_race_control(session))
            except PitwallError as exc:  # a session still inside OpenF1's live window
                log.info("No race control for %s: %s", name, exc)
    return [*found, *read_manual(year, rnd, path)]


def apply_penalties(entries: list[Record], penalties: list[GridPenalty]
                    ) -> tuple[list[Record], list[str]]:
    """Entries (DriverId, Number, GridPosition = qualifying order) -> entries with the
    penalised starting grid, plus a readable line per penalty that was applied.

    Pit-lane starters get GridPosition None (the rest are renumbered 1..n). A manual (csv)
    penalty replaces any OpenF1 penalty for the same car. Unknown cars are reported.
    """
    ordered = sorted((e for e in entries if e.get("GridPosition")),
                     key=lambda e: int(e["GridPosition"]))
    lines: list[str] = []
    wanted: dict[str, list[GridPenalty]] = {}
    by_number = {e.get("Number"): e["DriverId"] for e in entries if e.get("Number")}
    known = {e["DriverId"] for e in entries}
    for penalty in penalties:
        driver = penalty.driver_id or by_number.get(penalty.number)
        if driver not in known:
            lines.append(f"ignored (not an entered car): {penalty.describe()}")
            continue
        wanted.setdefault(str(driver), []).append(penalty)
    for driver, items in list(wanted.items()):
        manual = [p for p in items if p.source == "csv"]
        wanted[driver] = manual or items
    pit_lane: list[str] = []
    for entry in list(ordered):                        # qualifying order
        items = wanted.get(entry["DriverId"], [])
        if not items:
            continue
        if any(p.kind == "pit_lane" for p in items):
            ordered.remove(entry)
            pit_lane.append(entry["DriverId"])
            lines.append(f"{entry['DriverId']}: starts from the pit lane")
        elif any(p.kind == "back" for p in items):
            ordered.remove(entry)
            ordered.append(entry)
            lines.append(f"{entry['DriverId']}: starts from the back of the grid")
        else:
            places = sum(p.places for p in items)
            at = ordered.index(entry)
            ordered.remove(entry)
            ordered.insert(min(at + places, len(ordered)), entry)
            lines.append(f"{entry['DriverId']}: {places} places back")
    new = {e["DriverId"]: i + 1 for i, e in enumerate(ordered)}
    out = []
    for entry in entries:
        copy = dict(entry)
        if entry["DriverId"] in new:
            copy["GridPosition"] = new[entry["DriverId"]]
        elif entry["DriverId"] in pit_lane:
            copy["GridPosition"] = None
        out.append(copy)
    return out, lines
