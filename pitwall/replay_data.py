"""Race replay data for the website, built from OpenF1's free historical endpoints.

The idea and the layout come from Tom Shaw's f1-race-replay (MIT licence,
github.com/IAmTomShaw/f1-race-replay): a track map with every car moving, a leaderboard
with gaps and tyres, safety-car periods and playback controls. That app is a desktop
program on FastF1; PITWALL's site is static, so this module turns one race into a compact
JSON file in CI, from OpenF1 only (free, no login, historical data from 2023).

It also feeds the Phase 32 in-race model (pitwall.predict.inrace) with the running order
at the end of every lap, so the replay can show win chances lap by lap. Each lap's
chances use only what was known at that moment: positions, gaps, tyres used so far.

File layout (version 1), times in seconds from the start of lap 1:
  meta     race id, name, laps, step (seconds between car samples), oddsLogLoss (mean
           -log P(winner) of the lap-by-lap odds), mapCoverage (share of the race with
           car positions: OpenF1's location feed has holes for some races)
  drivers  [{n, code, name, team, colour}]
  track    [x0, y0, x1, y1, ...] one lap of the winner's fastest lap (metres)
  cars     {n: {x: [...], y: [...]}} one sample per `step`; the first value and the one
           after a null are absolute, every other value is the change since the last one
  laps     {n: [start of lap 1, start of lap 2, ..., end of the last lap]}
  order    [[t, n, position], ...] every change in the running order
  gaps     {n: [...]} gap to the leader every `gapStep` s; negative = laps down; null = none
  tyres    {n: [[first lap, last lap, compound, age at start], ...]}
  pits     [[n, lap, pit lane seconds], ...]
  periods  [[start, end, "SC" | "VSC" | "RED"], ...]
  messages [[t, lap, text], ...] safety car, red flag, penalties, chequered flag
  odds     [[lap, t, {n: P(win)}], ...] in-race model after each lap
"""
from __future__ import annotations

import datetime as dt
import json
import math
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from .sources.openf1 import parse_utc

Record = dict[str, Any]
VERSION = 1
CREDIT = ("Data: OpenF1 (CC BY-NC-SA 4.0), not affiliated with Formula 1. Replay design "
          "after f1-race-replay by Tom Shaw (MIT).")
COMPOUND = {"SOFT": "S", "MEDIUM": "M", "HARD": "H", "INTERMEDIATE": "I", "WET": "W"}
MAX_HOLE = 4.0      # s without a location sample before a car is hidden
SCALE = 10.0        # OpenF1 map units are about 0.1 m; the file stores whole metres
MESSAGE_WORDS = ("SAFETY CAR", "RED FLAG", "PENALTY", "CHEQUERED")


@dataclass
class RaceData:
    """Everything OpenF1 has about one race (rows as the client returns them)."""
    session: Record
    drivers: list[Record]
    laps: list[Record]
    stints: list[Record] = field(default_factory=list)
    positions: list[Record] = field(default_factory=list)
    intervals: list[Record] = field(default_factory=list)
    pits: list[Record] = field(default_factory=list)
    control: list[Record] = field(default_factory=list)
    locations: dict[int, list[Record]] = field(default_factory=dict)


def fetch_race(client: Any, session: Record, locations: bool = True) -> RaceData:
    """Download one race session (about 28 requests: 8 tables + one per car's locations;
    locations=False skips the map, enough for the in-race lap table)."""
    drivers = client.get_drivers(session)
    numbers = sorted({int(d["Number"]) for d in drivers if d.get("Number") is not None})
    return RaceData(
        session=session, drivers=drivers, laps=client.get_laps(session),
        stints=client.get_stints(session), positions=client.get_positions(session),
        intervals=client.get_intervals(session), pits=client.get_pit(session),
        control=client.get_race_control(session),
        locations={n: client.get_locations(session, n) for n in numbers} if locations else {})


def race_sessions(client: Any, year: int, now: dt.datetime | None = None) -> list[Record]:
    """The season's Grand Prix races that have finished (sprints excluded), in date order."""
    now = now or dt.datetime.now(dt.timezone.utc)
    rows = [s for s in client.get_sessions(year)
            if s.get("Name") == "Race" and not s.get("Cancelled") and s.get("DateEnd")
            and parse_utc(s["DateEnd"]) + dt.timedelta(hours=2) < now]
    return sorted(rows, key=lambda s: str(s["DateStart"]))


def match_round(schedule: list[Record], session: Record) -> Record | None:
    """The schedule row (Round, EventName) whose race date is nearest the session's (<= 1 day)."""
    day = parse_utc(session["DateStart"]).date()
    best, best_gap = None, 2
    for row in schedule:
        try:
            gap = abs((dt.date.fromisoformat(str(row["Date"])[:10]) - day).days)
        except (KeyError, ValueError):
            continue
        if gap < best_gap:
            best, best_gap = row, gap
    return best


# ---------- small helpers ----------
def _secs(text: Any, t0: float) -> float | None:
    if not text:
        return None
    return parse_utc(str(text)).timestamp() - t0


def _r1(x: float) -> float:
    return round(float(x), 1)


def _lap_times(data: RaceData) -> tuple[float, dict[int, list[tuple[int, float, float | None]]]]:
    """Race start (epoch s) and each car's laps as (lap, start, seconds), times from start."""
    starts = [parse_utc(lap["DateStart"]).timestamp() for lap in data.laps
              if lap.get("DateStart") and lap.get("LapNumber") == 1]
    if not starts:
        starts = [parse_utc(lap["DateStart"]).timestamp() for lap in data.laps
                  if lap.get("DateStart")]
    t0 = min(starts) if starts else parse_utc(data.session["DateStart"]).timestamp()
    per: dict[int, list[tuple[int, float, float | None]]] = {}
    for lap in data.laps:
        if lap.get("DateStart") is None or lap.get("LapNumber") is None:
            continue
        start = parse_utc(lap["DateStart"]).timestamp() - t0
        secs = lap.get("LapSeconds")
        per.setdefault(int(lap["Number"]), []).append(
            (int(lap["LapNumber"]), start, float(secs) if secs else None))
    for rows in per.values():
        rows.sort()
    return t0, per


def _lap_ends(per: dict[int, list[tuple[int, float, float | None]]]) -> dict[int, float]:
    """When each car's last recorded lap ended (or about 2 min after it started)."""
    out = {}
    for n, rows in per.items():
        lap, start, secs = rows[-1]
        out[n] = start + (secs if secs else 120.0)
    return out


def _delta_encode(values: list[int | None]) -> list[int | None]:
    out: list[int | None] = []
    prev: int | None = None
    for v in values:
        if v is None:
            out.append(None)
        elif prev is None:
            out.append(v)
        else:
            out.append(v - prev)
        prev = v
    return out


def delta_decode(values: list[int | None]) -> list[int | None]:
    """Inverse of the encoding above (the site does the same in TypeScript)."""
    out: list[int | None] = []
    prev: int | None = None
    for v in values:
        if v is None:
            out.append(None)
            prev = None
            continue
        prev = v if prev is None else prev + v
        out.append(prev)
    return out


def _sample_car(rows: list[Record], t0: float, grid: np.ndarray) -> tuple[list, list]:
    """X and Y of one car on the time grid (linear between samples, hidden in holes)."""
    pts = [(parse_utc(r["Time"]).timestamp() - t0, float(r["X"]), float(r["Y"]))
           for r in rows if r.get("Time") and r.get("X") is not None and r.get("Y") is not None
           and not (r["X"] == 0 and r["Y"] == 0)]  # OpenF1 sends 0,0 when it has no fix
    if len(pts) < 2:
        return [None] * len(grid), [None] * len(grid)
    pts.sort()
    t = np.array([p[0] for p in pts])
    x = np.interp(grid, t, [p[1] for p in pts])
    y = np.interp(grid, t, [p[2] for p in pts])
    idx = np.clip(np.searchsorted(t, grid), 1, len(t) - 1)
    hole = np.minimum(np.abs(grid - t[idx - 1]), np.abs(t[idx] - grid))
    ok = (hole <= MAX_HOLE) & (grid >= t[0]) & (grid <= t[-1])
    xs = [int(round(v / SCALE)) if k else None for v, k in zip(x, ok)]
    ys = [int(round(v / SCALE)) if k else None for v, k in zip(y, ok)]
    return _delta_encode(xs), _delta_encode(ys)


def _track(data: RaceData, t0: float, per: dict, winner: int | None) -> list[int]:
    """Outline from one clean lap: the winner's fastest, else any car's fastest."""
    pit_laps = {(int(p["Number"]), int(p["Lap"])) for p in data.pits
                if p.get("Number") is not None and p.get("Lap") is not None}
    order = ([winner] if winner in per else []) + [n for n in per if n != winner]
    for n in order:
        clean = [(secs, start) for lap, start, secs in per[n]
                 if secs and lap > 1 and (n, lap) not in pit_laps and (n, lap - 1) not in pit_laps]
        rows = data.locations.get(n) or []
        for secs, start in sorted(clean):  # fastest first; feeds can have holes
            pts = []
            for r in rows:
                if not r.get("Time") or r.get("X") is None or (r["X"] == 0 and r["Y"] == 0):
                    continue
                t = parse_utc(r["Time"]).timestamp() - t0
                if start <= t <= start + secs:
                    pts.append((t, int(round(float(r["X"]) / SCALE)),
                                int(round(float(r["Y"]) / SCALE))))
            if len(pts) >= 50:
                pts.sort()
                flat: list[int] = []
                for _, x, y in pts[::2]:
                    flat += [x, y]
                return flat
    return []


def _order_events(data: RaceData, t0: float) -> list[list]:
    """Position changes; everything before the start collapses to t = 0 (the grid)."""
    rows = sorted((max(_secs(p["Time"], t0) or 0.0, 0.0), int(p["Number"]), int(p["Position"]))
                  for p in data.positions
                  if p.get("Time") and p.get("Number") is not None and p.get("Position"))
    last: dict[int, int] = {}
    out = []
    for t, n, pos in rows:
        if last.get(n) == pos:
            continue
        last[n] = pos
        out.append([_r1(t), n, pos])
    return out


def _state_at(events: list[tuple[float, int, Any]], t: float) -> dict[int, Any]:
    """Latest value per car at or before t (events sorted by time)."""
    out: dict[int, Any] = {}
    for when, n, value in events:
        if when > t:
            break
        out[n] = value
    return out


def _interval_events(data: RaceData, t0: float) -> list[tuple[float, int, float]]:
    """(t, car, gap): seconds behind the leader, or -laps when lapped."""
    out = []
    for r in data.intervals:
        t = _secs(r.get("Time"), t0)
        if t is None or r.get("Number") is None:
            continue
        if r.get("LapsDown"):
            out.append((t, int(r["Number"]), -float(r["LapsDown"])))
        elif r.get("Gap") is not None:
            out.append((t, int(r["Number"]), float(r["Gap"])))
    out.sort()
    return out


def _gap_series(events: list[tuple[float, int, float]], numbers: list[int],
                end: float, step: float) -> dict[str, list]:
    grid = np.arange(0.0, end + step, step)
    out = {}
    for n in numbers:
        mine = [(t, g) for t, m, g in events if m == n]
        if not mine:
            out[str(n)] = [None] * len(grid)
            continue
        ts = np.array([t for t, _ in mine])
        gs = [g for _, g in mine]
        idx = np.searchsorted(ts, grid, side="right") - 1
        out[str(n)] = [None if i < 0 else _r1(gs[i]) for i in idx]
    return out


def _tyres(data: RaceData) -> dict[str, list]:
    out: dict[str, list] = {}
    for s in sorted(data.stints, key=lambda s: (s.get("Number") or 0, s.get("Stint") or 0)):
        if s.get("Number") is None or s.get("LapStart") is None:
            continue
        out.setdefault(str(int(s["Number"])), []).append(
            [int(s["LapStart"]), int(s["LapEnd"] or s["LapStart"]),
             COMPOUND.get(str(s.get("Compound")), "U"), int(s.get("TyreAgeAtStart") or 0)])
    return out


def _leader_laps(per: dict) -> tuple[list[float], float]:
    """Start time of every lap for the leader (the first car to start it) and a typical
    green-flag lap time."""
    starts: dict[int, float] = {}
    for rows in per.values():
        for lap, start, _ in rows:
            starts[lap] = min(starts.get(lap, math.inf), start)
    times = [starts[k] for k in sorted(starts)]
    laps = [b - a for a, b in zip(times, times[1:])]
    # a low quantile, not the median: a long safety car must not make slow laps "normal"
    return times, float(np.percentile(laps[1:], 30)) if len(laps) > 1 else 90.0


def _is_noise(text: str) -> bool:
    """Stewards' notes that mention the safety car or a red flag without changing it."""
    return any(w in text for w in ("INFRINGEMENT", "INVESTIGAT", "NOTED", "NO FURTHER",
                                   "OVERTAKE", "WILL USE", "LAPPED CARS"))


def _control(data: RaceData, t0: float, race_end: float,
             per: dict | None = None) -> tuple[list, list]:
    """Safety car, virtual safety car and red flag periods, plus the messages worth showing.

    Race control does not always say when a safety car comes in, so a period also ends at
    the start of the leader's first lap at racing speed (under 1.15 x the median lap)."""
    rows = sorted(((_secs(m.get("Time"), t0), m) for m in data.control if m.get("Time")),
                  key=lambda x: x[0])
    starts, median = _leader_laps(per or {})
    periods: list[list] = []
    messages: list[list] = []
    open_: dict[str, float] = {}

    def close(kind: str, t: float) -> None:
        if kind in open_:
            start = open_.pop(kind)
            if t > start:
                periods.append([_r1(max(start, 0.0)), _r1(max(t, 0.0)), kind])

    def racing_again(after: float) -> float:
        """Start of the first fast leader lap that begins after `after`."""
        for a, b in zip(starts, starts[1:]):
            if a > after + 1.0 and b - a < 1.15 * median:
                return a
        return race_end

    for t, m in rows:
        text = str(m.get("Message") or "").upper()
        flag = str(m.get("Flag") or "").upper()
        if t is None:
            continue
        noise = _is_noise(text)
        if not noise and "VIRTUAL SAFETY CAR" in text:
            if "DEPLOYED" in text:
                open_.setdefault("VSC", t)
            elif "ENDING" in text or "END" in text:
                close("VSC", t + 10.0)
        elif not noise and "SAFETY CAR" in text:
            if "DEPLOYED" in text or "LIGHTS ON" in text:
                close("RED", t)
                open_.setdefault("SC", t)
            elif "IN THIS LAP" in text and "SC" in open_:
                open_["SC_IN"] = t
        if not noise and (flag == "RED" or re.search(r"\bRED FLAG\b", text)):
            close("SC", t)
            close("VSC", t)
            open_.pop("SC_IN", None)
            open_.setdefault("RED", t)
        if flag == "GREEN" or "RESUME" in text or "RESTART" in text or "TRACK CLEAR" in text:
            if "SC_IN" in open_:
                open_.pop("SC_IN")
                close("SC", t)
            if flag == "GREEN" and "RED" in open_ and t - open_["RED"] > 60:
                close("RED", t)
        keep = any(w in text for w in MESSAGE_WORDS) and not noise and "LAPPED" not in text
        if keep and "PENALTY" in text and "SERVED" in text:
            keep = False
        if t >= -60 and keep:
            messages.append([_r1(max(t, 0.0)), m.get("Lap"), str(m.get("Message"))[:120]])
    open_.pop("SC_IN", None)
    for kind in ("SC", "VSC"):
        if kind in open_:
            close(kind, racing_again(open_[kind]))
    for kind in list(open_):
        close(kind, race_end)
    # a safety car that lasts past the next fast lap was really over by then
    fixed = []
    for a, b, kind in sorted(periods):
        if kind == "SC":
            b = min(b, _r1(racing_again(a)))
        fixed.append([a, b, kind])
    return fixed, messages


# ---------- in-race model ----------
def lap_table(data: RaceData, per: dict, order_events: list[list],
              gap_events: list[tuple[float, int, float]], total_laps: int) -> pd.DataFrame:
    """Running order at the end of each lap, the input of pitwall.predict.inrace.

    The snapshot for lap L is taken when the leader starts lap L+1 (or finishes). Only data
    up to that moment is used: StopsLeft is 1 when a car has so far run a single dry compound
    in a dry race (the rules require two), else 0. Future stints are never looked at.
    """
    starts: dict[int, float] = {}
    for rows in per.values():
        for lap, start, _ in rows:
            starts[lap] = min(starts.get(lap, math.inf), start)
    ends = _lap_ends(per)
    finish = min((ends[n] for n, rows in per.items() if rows[-1][0] >= total_laps),
                 default=max(ends.values(), default=0.0))
    clean = [secs for rows in per.values() for lap, _, secs in rows if secs and lap > 1]
    lap_s = float(np.median(clean)) if clean else 90.0
    pos_ev = [(float(t), int(n), int(p)) for t, n, p in order_events]
    grid = _state_at(pos_ev, 0.0)
    final = _state_at(pos_ev, math.inf)
    winner = min(final, key=final.get) if final else None
    stints = sorted(data.stints, key=lambda s: (s.get("LapStart") or 0))
    out = []
    for lap in range(1, total_laps + 1):
        t = starts.get(lap + 1, finish if lap == total_laps else None)
        if t is None:
            continue
        pos = _state_at(pos_ev, t + 1.0)
        gap = _state_at(gap_events, t + 2.0)
        wet = any(COMPOUND.get(str(s.get("Compound"))) in ("I", "W")
                  for s in stints if (s.get("LapStart") or 99) <= lap)
        for n in per:
            if n not in pos:
                continue
            g = gap.get(n, 0.0 if pos[n] == 1 else None)
            if g is None:
                continue
            seconds = -g * lap_s if g < 0 else g
            used = {COMPOUND.get(str(s.get("Compound"))) for s in stints
                    if s.get("Number") == n and (s.get("LapStart") or 99) <= lap}
            owes = int(not wet and len(used & {"S", "M", "H"}) == 1 and lap < total_laps)
            out.append({"Lap": lap, "DriverId": str(n), "Position": pos[n],
                        "GapToLeader": 0.0 if pos[n] == 1 else seconds,
                        "Running": int(t <= ends.get(n, 0.0) + 10.0), "StopsLeft": owes,
                        "Grid": grid.get(n), "Time": t,
                        "Winner": int(n == winner)})  # label for tuning; the model never reads it
    return pd.DataFrame(out)


PARAMS_PATH = Path("reports/inrace_params.json")


def load_params(path: Path = PARAMS_PATH, n_sims: int = 8000) -> Any:
    """In-race model settings tuned on earlier seasons (pitwall.predict.inrace_tune), else
    the Phase 32 defaults."""
    from .predict.inrace import InRaceParams
    tuned = json.loads(path.read_text())["params"] if path.exists() else {}
    return InRaceParams(**{**tuned, "n_sims": n_sims})


def win_odds(table: pd.DataFrame, total_laps: int, n_sims: int = 8000,
             params: Any = None) -> list[list]:
    """[[lap, t, {car: P(win)}], ...] from the Phase 32 model (chances under 0.1% dropped).

    The pre-race prior is the starting grid (P ~ slot^-grid_power), known before the start."""
    if table.empty:
        return []
    from .predict.inrace import grid_prior, race_timeline
    params = params or load_params(n_sims=n_sims)
    first = table[table["Lap"] == table["Lap"].min()].set_index("DriverId")
    prior = grid_prior(first["Grid"], params.grid_power) if "Grid" in first else None
    timeline = race_timeline(table.drop(columns=["Time", "Grid", "Winner"], errors="ignore"),
                             total_laps, prior, params)
    when = table.groupby("Lap")["Time"].first()
    out = []
    for lap, row in timeline.iterrows():
        probs = {str(k): round(float(v), 3) for k, v in row.items() if v >= 0.001}
        out.append([int(lap), _r1(when.get(lap, 0.0)), probs])
    return out


def odds_log_loss(odds: list[list], winner: int | None) -> float | None:
    """How well the lap-by-lap odds named the winner: mean of -log P(winner) over laps."""
    if not odds or winner is None:
        return None
    losses = [-math.log(max(p.get(str(winner), 0.0), 1e-3)) for _, _, p in odds]
    return round(float(np.mean(losses)), 4)


# ---------- the whole file ----------
def build_replay(data: RaceData, race: Record | None = None, step: float = 1.0,
                 gap_step: float = 5.0, n_sims: int = 8000, params: Any = None,
                 laps_out: Path | None = None) -> dict[str, Any]:
    """The replay JSON for one race (see the module docstring for the layout). With
    laps_out, the in-race model's lap table is also saved there as <id>.csv."""
    t0, per = _lap_times(data)
    if not per:
        raise ValueError("OpenF1 has no laps for this session.")
    ends = _lap_ends(per)
    end = max(ends.values()) + 20.0
    total_laps = max(rows[-1][0] for rows in per.values())
    order = _order_events(data, t0)
    final = _state_at([(float(t), int(n), int(p)) for t, n, p in order], math.inf)
    winner = min(final, key=final.get) if final else None
    grid = np.arange(0.0, end + step, step)
    numbers = sorted(per)
    cars = {}
    for n in numbers:
        xs, ys = _sample_car(data.locations.get(n) or [], t0, grid)
        cars[str(n)] = {"x": xs, "y": ys}
    win_x = cars.get(str(winner), {}).get("x", [])
    win_end = int(ends.get(winner, end) / step) if winner is not None else len(win_x)
    seen = sum(v is not None for v in win_x[:win_end + 1])
    coverage = round(seen / max(min(win_end + 1, len(win_x)), 1), 3) if win_x else 0.0
    gap_ev = _interval_events(data, t0)
    periods, messages = _control(data, t0, end, per)
    table = lap_table(data, per, order, gap_ev, total_laps)
    odds = win_odds(table, total_laps, n_sims, params)
    year = int(data.session.get("Year") or parse_utc(data.session["DateStart"]).year)
    rnd = int(race["Round"]) if race else 0
    name = (race or {}).get("EventName") or f"{data.session.get('Location') or ''} {year}".strip()
    drivers = []
    for d in data.drivers:
        if d.get("Number") is None or int(d["Number"]) not in per:
            continue
        colour = str(d.get("TeamColour") or "8A929C").lstrip("#")
        drivers.append({"n": int(d["Number"]), "code": d.get("Driver") or str(d["Number"]),
                        "name": d.get("FullName") or "", "team": d.get("Team") or "",
                        "colour": f"#{colour[:6]}"})
    laps = {str(n): [_r1(s) for _, s, _ in rows] + [_r1(ends[n])] for n, rows in per.items()}
    if laps_out is not None:
        laps_out.mkdir(parents=True, exist_ok=True)
        table.assign(TotalLaps=total_laps).to_csv(laps_out / f"{year}-{rnd:02d}.csv",
                                                  index=False)
    return {
        "version": VERSION,
        "meta": {"id": f"{year}-{rnd:02d}", "year": year, "round": rnd, "name": name,
                 "circuit": data.session.get("Circuit") or "", "date":
                 str(data.session.get("DateStart"))[:10], "laps": total_laps,
                 "start": dt.datetime.fromtimestamp(t0, dt.timezone.utc).isoformat(),
                 "duration": _r1(end), "step": step, "gapStep": gap_step,
                 "winner": winner, "oddsLogLoss": odds_log_loss(odds, winner),
                 "mapCoverage": coverage,
                 "credit": CREDIT},
        "drivers": drivers,
        "track": _track(data, t0, per, winner),
        "cars": cars,
        "laps": laps,
        "order": order,
        "gaps": _gap_series(gap_ev, numbers, end, gap_step),
        "tyres": _tyres(data),
        "pits": [[int(p["Number"]), int(p["Lap"]),
                  None if p.get("LaneSeconds") is None else _r1(p["LaneSeconds"])]
                 for p in data.pits if p.get("Number") is not None and p.get("Lap") is not None],
        "periods": periods,
        "messages": messages,
        "odds": odds,
    }


def write_replay(replay: dict[str, Any], out_dir: Path) -> Path:
    """Write <id>.json and add or refresh its line in index.json (newest first)."""
    out_dir.mkdir(parents=True, exist_ok=True)
    meta = replay["meta"]
    path = out_dir / f"{meta['id']}.json"
    path.write_text(json.dumps(replay, separators=(",", ":")), encoding="utf-8")
    index_path = out_dir / "index.json"
    index = json.loads(index_path.read_text()) if index_path.exists() else {"races": []}
    races = [r for r in index["races"] if r["id"] != meta["id"]]
    winner = next((d["code"] for d in replay["drivers"] if d["n"] == meta["winner"]), None)
    races.append({"id": meta["id"], "name": meta["name"], "date": meta["date"],
                  "laps": meta["laps"], "winner": winner})
    races.sort(key=lambda r: r["date"], reverse=True)
    index_path.write_text(json.dumps({"races": races, "credit": CREDIT}, indent=1) + "\n")
    return path
