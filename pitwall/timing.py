"""Phase 4: enrich a race Session with F1 Live Timing data.

Adds Compound, TyreLife, FreshTyre and TrackStatus to session.laps, and replaces
the pit-stop-inferred Stint with F1's own stint numbers.
"""
from __future__ import annotations

import datetime as dt
import logging
from typing import Any

import pandas as pd

from .core import Laps, Session
from .errors import DataNotAvailableError
from .sources.base import Record, WeekendSource
from .sources.livetiming import (
    TRACK_STATUS, LiveTimingClient, parse_lap_starts, parse_stints, parse_track_status,
    track_status_by_lap,
)
from .sources.openf1 import FIRST_YEAR as OPENF1_FIRST_YEAR
from .sources.openf1 import OpenF1Client, parse_utc

log = logging.getLogger(__name__)
PER_LAP_COLUMNS = ["Number", "LapNumber", "Stint", "Compound", "TyreLife", "FreshTyre"]
STATUS_JITTER_S = 0.5  # status vs timing-line offset (Phase 18: boundary laps get both codes)


def load_live_timing(session: Session, client: LiveTimingClient | None = None) -> Session:
    """Add real tyre and track-status data to a loaded race session; returns the session."""
    if session.kind != "R" or session.laps.empty or session.event is None:
        raise ValueError("load_live_timing needs a loaded race: get_session(year, event).load()")
    client = client or LiveTimingClient()
    path = client.session_path(session.year, str(session.event["Date"]), session.kind)
    stints = pd.DataFrame(parse_stints(client.keyframe(path, "TimingAppData")))
    if stints.empty:
        raise DataNotAvailableError(f"No tyre data in Live Timing for {session.name}.")
    changes = parse_track_status(client.stream(path, "TrackStatus"))
    lap_starts = parse_lap_starts(client.stream(path, "LapCount"))

    laps = _attach_tyres(session.laps, session.results, stints)
    by_lap = track_status_by_lap(lap_starts, changes, STATUS_JITTER_S)
    laps["TrackStatus"] = laps["LapNumber"].map(by_lap).fillna("")  # '' = unknown
    session.laps = Laps(laps)
    session.track_status = pd.DataFrame(
        [(t, code, TRACK_STATUS.get(code, "Unknown")) for t, code in changes],
        columns=["SessionSeconds", "Status", "Meaning"])
    return session


def stint_laps(stints: pd.DataFrame) -> pd.DataFrame:
    """One row per lap from per-stint data: Number, LapNumber, Stint, Compound, TyreLife, FreshTyre."""
    rows = []
    for number, drv in stints.sort_values(["Number", "Stint"]).groupby("Number"):
        lap = 0
        for s in drv.itertuples():
            for k in range(1, int(s.StintLaps) + 1):
                lap += 1
                rows.append({"Number": number, "LapNumber": lap, "Stint": s.Stint,
                             "Compound": s.Compound, "TyreLife": s.StartLaps + k,
                             "FreshTyre": s.New})
    return pd.DataFrame(rows, columns=PER_LAP_COLUMNS)


def _attach_tyres(laps: Laps, results: pd.DataFrame, stints: pd.DataFrame) -> pd.DataFrame:
    """Merge per-lap tyre data onto the laps, matching car number -> driver code."""
    return _merge_per_lap(laps, results, stint_laps(stints))


def _car_number(value: Any) -> str:
    """'44', 44 and 44.0 are all the same car."""
    try:
        return str(int(float(value)))
    except (TypeError, ValueError):
        return str(value)


def _merge_per_lap(laps: Laps, results: pd.DataFrame, per_lap: pd.DataFrame) -> pd.DataFrame:
    """Per-lap tyre rows (Number, LapNumber, Stint, Compound, TyreLife, FreshTyre) onto the
    laps, matching car number -> driver code."""
    numbers = results[["Driver", "Number"]].copy()
    numbers["Number"] = numbers["Number"].map(_car_number)
    per_lap = per_lap.copy()
    per_lap["Number"] = per_lap["Number"].map(_car_number)
    per_lap = per_lap.merge(numbers, on="Number").drop(columns="Number")
    base = pd.DataFrame(laps).rename(columns={"Stint": "InferredStint"})
    merged = base.merge(per_lap, on=["Driver", "LapNumber"], how="left")
    missing = int(merged["Compound"].isna().sum())
    if missing:
        log.warning("%d laps have no Live Timing tyre data; using the pit-stop guess for "
                    "their stint.", missing)
    merged["Stint"] = merged["Stint"].fillna(merged["InferredStint"]).astype(int)
    merged["Compound"] = merged["Compound"].fillna("UNKNOWN")
    merged["FreshTyre"] = merged["FreshTyre"].astype("boolean")
    return merged.drop(columns="InferredStint")


# ---------- the free alternative for 2023 and later: OpenF1 (historical data only) ----------
SC_CODE, RED_CODE, VSC_CODE = "4", "5", "6"   # same codes as Live Timing's TrackStatus


def load_openf1_timing(session: Session, client: WeekendSource | None = None) -> Session:
    """Add real tyre stints and safety car / VSC / red flag laps from OpenF1.

    The free replacement for load_live_timing for races from 2023 (OpenF1's historical
    tier; a race that ended less than an hour ago is refused). Adds Compound, TyreLife,
    FreshTyre and TrackStatus and replaces the pit-stop-inferred Stint with the real one.
    Before 2023 no free source has tyre data, so the stints stay inferred from pit stops.

    TrackStatus here knows only track-wide events (SC '4', red flag '5', VSC '6'; the
    lap on which the safety car comes in and the restart lap count as SC); local
    yellow flags are not tracked. If OpenF1 has no race control messages for the race,
    the column is left out and the 107% rule is used as before.
    """
    if session.kind != "R" or session.laps.empty or session.event is None:
        raise ValueError("load_openf1_timing needs a loaded race: "
                         "get_session(year, event).load()")
    if session.year < OPENF1_FIRST_YEAR:
        raise DataNotAvailableError(
            f"OpenF1 only has data from {OPENF1_FIRST_YEAR}; no free source has tyre data "
            f"for {session.year}, so stints stay inferred from pit stops.")
    client = client or OpenF1Client()
    race = _openf1_race(client.get_sessions(session.year), str(session.event["Date"]))
    stints = client.get_stints(race)
    if not stints:
        raise DataNotAvailableError(f"No tyre data in OpenF1 for {session.name}.")
    last_lap = int(session.laps["LapNumber"].max())
    laps = _merge_per_lap(session.laps, session.results, openf1_stint_laps(stints, last_lap))
    control = client.get_race_control(race)
    status = track_status_from_race_control(control, last_lap)
    if control:
        laps["TrackStatus"] = laps["LapNumber"].map(status).fillna("1")
    else:
        log.warning("No OpenF1 race control messages for %s: keeping the 107%% rule.",
                    session.name)
    session.laps = Laps(laps)
    meaning = {"4": "SafetyCar", "5": "Red", "6": "VSC"}
    session.track_status = pd.DataFrame(
        [(float("nan"), lap, code, "/".join(meaning[c] for c in code))
         for lap, code in sorted(status.items()) if code != "1"],
        columns=["SessionSeconds", "Lap", "Status", "Meaning"])
    return session


def _openf1_race(sessions: list[Record], race_date: str) -> Record:
    """The OpenF1 'Race' session within a day of the Jolpica race date."""
    day = dt.datetime.fromisoformat(race_date[:10]).replace(tzinfo=dt.timezone.utc)
    for item in sessions:
        if item.get("Name") != "Race" or item.get("Cancelled"):
            continue
        if abs(parse_utc(str(item["DateStart"])) - day) <= dt.timedelta(days=1, hours=12):
            return item
    raise DataNotAvailableError(f"OpenF1 has no race session on {race_date[:10]}.")


def openf1_stint_laps(stints: list[Record], last_lap: int) -> pd.DataFrame:
    """OpenF1 stints -> one row per lap: Number, LapNumber, Stint, Compound, TyreLife,
    FreshTyre. TyreLife counts the laps on that set of tyres (a used set starts above 1)."""
    rows = []
    for st in stints:
        if st.get("LapStart") is None:
            continue
        first = int(st["LapStart"])
        end = st.get("LapEnd")
        last = last_lap if end is None else min(int(end), last_lap)
        age = int(st.get("TyreAgeAtStart") or 0)
        for lap in range(first, last + 1):
            rows.append({"Number": st["Number"], "LapNumber": lap, "Stint": int(st["Stint"]),
                         "Compound": str(st["Compound"]).upper(),
                         "TyreLife": age + lap - first + 1, "FreshTyre": age == 0})
    return pd.DataFrame(rows, columns=PER_LAP_COLUMNS)


def track_status_from_race_control(rows: list[Record], last_lap: int) -> dict[int, str]:
    """Race control messages -> {lap: TrackStatus code} ('1' = green all lap).

    A small state machine over the track-wide messages, in lap order: safety car
    deployed ... in this lap (plus the restart lap), virtual safety car deployed ...
    ending, red flag ... resumed. Something still open at the end covers the rest of
    the race. Messages without a lap number are ignored. A lap in two states gets both
    codes, e.g. '45'.
    """
    events = sorted((r for r in rows if r.get("Lap") is not None),
                    key=lambda r: (int(r["Lap"]), str(r.get("Time") or "")))
    open_at: dict[str, int] = {}
    spans: list[tuple[str, int, int]] = []

    def close(kind: str, lap: int, extra: int = 0) -> None:
        if kind in open_at:
            spans.append((kind, open_at.pop(kind), min(lap + extra, last_lap)))

    for row in events:
        lap, text = int(row["Lap"]), str(row.get("Message") or "").upper()
        flag = str(row.get("Flag") or "").upper()
        if "VIRTUAL SAFETY CAR" in text or text.startswith("VSC"):
            if "DEPLOYED" in text:
                open_at.setdefault(VSC_CODE, lap)
            elif "ENDING" in text or "ENDED" in text:
                close(VSC_CODE, lap)
        elif "SAFETY CAR" in text:
            if "DEPLOYED" in text:
                open_at.setdefault(SC_CODE, lap)
            elif "IN THIS LAP" in text:
                close(SC_CODE, lap, extra=1)      # the restart lap is not green either
        elif flag == "RED" or "RED FLAG" in text:
            open_at.setdefault(RED_CODE, lap)
        elif RED_CODE in open_at and any(w in text for w in
                                         ("RESUM", "RESTART", "PIT EXIT OPEN")):
            close(RED_CODE, lap)
    for kind in list(open_at):
        close(kind, last_lap)
    status = {lap: "1" for lap in range(1, last_lap + 1)}
    for kind, start, end in spans:
        for lap in range(max(start, 1), min(end, last_lap) + 1):
            codes = set(status[lap]) - {"1"} | {kind}
            status[lap] = "".join(sorted(codes))
    return status
