"""Race dashboard data: one JSON file per race for docs/dashboard (a replay, not live).

    python pitwall/site/dashboard.py --year 2026 --round 22         # or --latest
    python pitwall/site/dashboard.py --index-only                   # rebuild the race list

Reads OpenF1's free historical API (available about an hour after a session; the live
feed is paid and never used) and this repository's own forecast records
(predictions/<year>-<round>-<moment>.json). Writes docs/data/race-<year>-<round>.json and
docs/data/index.json. Standard library only, so a GitHub job runs it without installs.

What the file holds (all small enough for a phone):
- drivers (number, code, name, team, team colour);
- the circuit outline (from the winner's fastest lap, downsampled);
- one frame per lap: running order, gap to leader, interval, lap and sector times with
  purple / green / yellow status, tyre, tyre age, pit stops, and each car's map position;
- race-control messages; the model's calls before the weekend / after practice / after
  qualifying and the result; telemetry of the fastest laps of the top two finishers.
"""
from __future__ import annotations

import argparse
import bisect
import datetime as dt
import json
import time
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

API = "https://api.openf1.org/v1"
DATA_DIR = Path("docs/data")
RECORDS_DIR = Path("predictions")
OUTLINE_POINTS = 360
TELEMETRY_POINTS = 420
SCALE = 1000.0
MOMENTS = ("pre", "practice", "quali")
USER_AGENT = "pitwall-f1 dashboard (educational, open source)"


# ---------- OpenF1 ----------
def get(endpoint: str, **params: Any) -> list[dict[str, Any]]:
    """GET /v1/<endpoint>; keys ending in '>=' / '<=' become OpenF1 range filters."""
    parts = []
    for key, value in params.items():
        op = "="
        for suffix in ("__gte", "__lte"):
            if key.endswith(suffix):
                key, op = key[: -len(suffix)], ">=" if suffix == "__gte" else "<="
        parts.append(f"{key}{op}{urllib.parse.quote(str(value), safe=':+-.T')}")
    url = f"{API}/{endpoint}?" + "&".join(parts)
    for attempt in range(4):
        try:
            request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(request, timeout=120) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            return data if isinstance(data, list) else []
        except Exception:  # noqa: BLE001 - network hiccups: retry, then give up loudly
            if attempt == 3:
                raise
            time.sleep(3 * (attempt + 1))
    return []


def ts(text: str | None) -> float | None:
    """ISO 8601 -> POSIX seconds."""
    if not text:
        return None
    return dt.datetime.fromisoformat(text.replace("Z", "+00:00")).timestamp()


def tf(text: str | None) -> float:
    """Like ts(), for a timestamp that must exist."""
    value = ts(text)
    if value is None:
        raise ValueError("missing timestamp in OpenF1 data")
    return value


def race_session(year: int, rnd: int | None) -> dict[str, Any]:
    """The Race session of a round (rnd counts the season's races in date order), or the
    latest finished race when rnd is None."""
    races = [s for s in get("sessions", year=year, session_name="Race")
             if not s.get("is_cancelled")]
    races.sort(key=lambda s: s["date_start"])
    now = time.time()
    done = [s for s in races if (ts(s.get("date_end")) or 0) + 3600 < now]
    if rnd is None:
        if not done:
            raise SystemExit(f"No finished {year} race on OpenF1 yet.")
        session = done[-1]
        session["round"] = races.index(session) + 1
        return session
    if not 1 <= rnd <= len(races):
        raise SystemExit(f"{year} has {len(races)} races on OpenF1; round {rnd} not found.")
    session = races[rnd - 1]
    session["round"] = rnd
    return session


# ---------- building blocks ----------
def downsample(points: list[Any], n: int) -> list[Any]:
    if len(points) <= n:
        return points
    step = (len(points) - 1) / (n - 1)
    return [points[round(i * step)] for i in range(n)]


def lap_ends(laps: list[dict[str, Any]]) -> dict[int, dict[int, float]]:
    """driver -> lap -> time the lap ended (next lap's start, else start + duration)."""
    by_driver: dict[int, dict[int, dict[str, Any]]] = {}
    for lap in laps:
        by_driver.setdefault(lap["driver_number"], {})[lap["lap_number"]] = lap
    out: dict[int, dict[int, float]] = {}
    for number, rows in by_driver.items():
        ends = {}
        for n, lap in rows.items():
            nxt = rows.get(n + 1)
            start = ts(nxt["date_start"]) if nxt and nxt.get("date_start") else None
            if start is None and lap.get("date_start") and lap.get("lap_duration"):
                start = tf(lap["date_start"]) + float(lap["lap_duration"])
            if start is not None:
                ends[n] = start
        out[number] = ends
    return out


def sector_status(laps: list[dict[str, Any]]) -> dict[tuple[int, int], list[str]]:
    """(driver, lap) -> ['p'|'g'|'y'|'' x3]: purple = best of the race so far, green =
    personal best so far, yellow = neither. Laps are processed in lap order."""
    best: list[float] = [float("inf")] * 3
    personal: dict[int, list[float]] = {}
    out: dict[tuple[int, int], list[str]] = {}
    for lap in sorted(laps, key=lambda r: (r["lap_number"], ts(r.get("date_start")) or 0)):
        mine = personal.setdefault(lap["driver_number"], [float("inf")] * 3)
        marks = []
        for i in range(3):
            value = lap.get(f"duration_sector_{i + 1}")
            if value is None:
                marks.append("")
                continue
            value = float(value)
            if value < best[i]:
                marks.append("p")
                best[i] = value
                mine[i] = value
            elif value < mine[i]:
                marks.append("g")
                mine[i] = value
            else:
                marks.append("y")
        out[(lap["driver_number"], lap["lap_number"])] = marks
    return out


def normaliser(points: list[tuple[float, float]]) -> Any:
    xs, ys = [p[0] for p in points], [p[1] for p in points]
    x0, y0 = min(xs), min(ys)
    span = max(max(xs) - x0, max(ys) - y0) or 1.0

    def norm(x: float, y: float) -> list[float]:
        return [round((x - x0) / span * SCALE, 1), round(SCALE - (y - y0) / span * SCALE, 1)]
    return norm


def forecast_calls(year: int, rnd: int, records: Path = RECORDS_DIR) -> dict[str, Any]:
    """The model's official forecasts for this race: top five by win chance per moment."""
    calls: dict[str, Any] = {}
    for moment in MOMENTS:
        path = records / f"{year}-{rnd:02d}-{moment}.json"
        if not path.exists():
            path = records / f"{year}-{rnd}-{moment}.json"
        if not path.exists():
            continue
        record = json.loads(path.read_text(encoding="utf-8"))
        ranked = sorted(record.get("drivers", []), key=lambda d: -float(d["P_win"]))[:5]
        calls[moment] = {
            "made": record.get("created_utc", ""),
            "model": ", ".join(record.get("pipeline", {}).get("moment", {}).get("models", [])),
            "top": [{"code": d["Driver"], "win": round(float(d["P_win"]), 4),
                     "podium": round(float(d["P_podium"]), 4)} for d in ranked]}
    return calls


def telemetry(session_key: int, number: int, lap: dict[str, Any], code: str) -> dict[str, Any]:
    """Speed / throttle / brake / gear / DRS against distance over one lap."""
    start = tf(lap["date_start"])
    end = start + float(lap["lap_duration"])
    iso = lambda t: dt.datetime.fromtimestamp(t, dt.timezone.utc).isoformat()  # noqa: E731
    rows = get("car_data", session_key=session_key, driver_number=number,
               date__gte=iso(start), date__lte=iso(end))
    points, distance, last = [], 0.0, None
    for row in rows:
        t = ts(row["date"])
        if last is not None and t is not None:
            distance += float(row.get("speed") or 0) / 3.6 * (t - last)
        last = t
        points.append([round(distance), row.get("speed") or 0, row.get("throttle") or 0,
                       1 if (row.get("brake") or 0) > 0 else 0, row.get("n_gear") or 0,
                       1 if (row.get("drs") or 0) >= 10 else 0])
    return {"code": code, "lap": lap["lap_number"], "time": float(lap["lap_duration"]),
            "points": downsample(points, TELEMETRY_POINTS)}


# ---------- the race file ----------
def build(year: int, rnd: int | None, records: Path = RECORDS_DIR,
          with_telemetry: bool = True) -> dict[str, Any]:
    session = race_session(year, rnd)
    key, rnd = session["session_key"], int(session["round"])
    race_start, race_end = tf(session["date_start"]), tf(session["date_end"])
    drivers = {d["driver_number"]: d for d in get("drivers", session_key=key)}
    laps = [lap for lap in get("laps", session_key=key) if lap.get("lap_number")]
    stints = get("stints", session_key=key)
    control = get("race_control", session_key=key)
    ends = lap_ends(laps)
    sectors = sector_status(laps)
    by_key = {(lap["driver_number"], lap["lap_number"]): lap for lap in laps}
    # laps that at least one car finished (OpenF1 can list a last lap with no time)
    total = max((n for rows in ends.values() for n in rows), default=0)

    # final order: most laps, then earliest finish
    order = sorted(ends, key=lambda n: (-max(ends[n], default=0),
                                        ends[n].get(max(ends[n], default=0), 1e18)))
    result = [drivers[n]["name_acronym"] for n in order if n in drivers]

    # map: outline from the winner's fastest clean lap, car positions at each lap end
    winner = order[0]
    clean = [lap for lap in laps if lap["driver_number"] == winner and lap.get("lap_duration")
             and not lap.get("is_pit_out_lap") and lap.get("date_start")]
    fastest = min(clean, key=lambda r: float(r["lap_duration"]))
    f0 = tf(fastest["date_start"])
    f1 = f0 + float(fastest["lap_duration"])
    positions: dict[int, tuple[list[float], list[tuple[float, float]]]] = {}
    lo = dt.datetime.fromtimestamp(race_start - 900, dt.timezone.utc).isoformat()
    hi = dt.datetime.fromtimestamp(race_end + 900, dt.timezone.utc).isoformat()
    for number in drivers:
        rows = get("location", session_key=key, driver_number=number, date__gte=lo,
                   date__lte=hi)
        pts = [(tf(r["date"]), (float(r["x"]), float(r["y"]))) for r in rows
               if r.get("x") is not None and (r["x"], r["y"]) != (0, 0)]
        pts.sort(key=lambda p: p[0])
        positions[number] = ([p[0] for p in pts], [p[1] for p in pts])
    times, xy = positions[winner]
    outline = [p for t, p in zip(times, xy) if f0 <= t <= f1]
    norm = normaliser(outline or [p for row in positions.values() for p in row[1]])
    track = [norm(*p) for p in downsample(outline, OUTLINE_POINTS)]

    def where(number: int, when: float) -> list[float] | None:
        t, p = positions.get(number, ([], []))
        if not t:
            return None
        i = min(bisect.bisect_left(t, when), len(t) - 1)
        if i and abs(t[i - 1] - when) < abs(t[i] - when):
            i -= 1
        return norm(*p[i]) if abs(t[i] - when) < 5 else None

    def tyre(number: int, lap_no: int) -> tuple[str, int, int]:
        mine = sorted((s for s in stints if s["driver_number"] == number),
                      key=lambda s: s["stint_number"])
        for s in mine:
            end = s.get("lap_end") or total
            if s["lap_start"] <= lap_no <= end:
                age = (s.get("tyre_age_at_start") or 0) + lap_no - s["lap_start"]
                return (s.get("compound") or "?")[:1], age, s["stint_number"] - 1
        return "?", 0, max(len(mine) - 1, 0)

    frames = []
    for lap_no in range(1, total + 1):
        done = [(ends[n][lap_no], n) for n in ends if lap_no in ends[n]]
        done.sort()
        lead = done[0][0] if done else None
        rows, prev = [], None
        for pos, (t_end, number) in enumerate(done, start=1):
            lap = by_key.get((number, lap_no), {})
            compound, age, pits = tyre(number, lap_no)
            rows.append({"n": number, "pos": pos,
                         "gap": round(t_end - lead, 3) if lead is not None else None,
                         "int": round(t_end - prev, 3) if prev is not None else None,
                         "lt": lap.get("lap_duration"),
                         "s": [lap.get(f"duration_sector_{i}") for i in (1, 2, 3)],
                         "sc": sectors.get((number, lap_no), ["", "", ""]),
                         "tyre": compound, "age": age, "pits": pits,
                         # every car where it was when the LEADER finished the lap
                         "xy": where(number, lead) if lead is not None else None})
            prev = t_end
        out = [{"n": n, "pos": None, "out": True, "xy": None} for n in drivers
               if n not in {r["n"] for r in rows}]
        frames.append({"lap": lap_no, "order": rows + out})

    messages = [{"lap": m.get("lap_number"), "time": (m.get("date") or "")[11:16],
                 "flag": m.get("flag") or m.get("category") or "", "msg": m.get("message", "")}
                for m in control if m.get("message")]

    tele = []
    if with_telemetry:
        for number in order[:2]:
            mine = [lap for lap in laps if lap["driver_number"] == number
                    and lap.get("lap_duration") and lap.get("date_start")
                    and not lap.get("is_pit_out_lap")]
            if mine:
                best = min(mine, key=lambda r: float(r["lap_duration"]))
                tele.append(telemetry(key, number, best, drivers[number]["name_acronym"]))

    return {"meta": {"year": year, "round": rnd, "event": session.get("country_name", ""),
                     "circuit": session.get("circuit_short_name", ""),
                     "date": (session.get("date_start") or "")[:10], "laps": total,
                     "session_key": key, "source": "OpenF1 (historical, CC BY-NC-SA 4.0)"},
            "drivers": [{"n": n, "code": d.get("name_acronym"), "name": d.get("full_name"),
                         "team": d.get("team_name"), "colour": "#" + (d.get("team_colour")
                                                                       or "888888")}
                        for n, d in sorted(drivers.items())],
            "track": track, "frames": frames, "rc": messages,
            "calls": forecast_calls(year, rnd, records), "result": result,
            "telemetry": tele}


def write_race(data: dict[str, Any], folder: Path = DATA_DIR) -> Path:
    meta = data["meta"]
    target = folder / f"race-{meta['year']}-{meta['round']:02d}.json"
    target.write_text(json.dumps(data, separators=(",", ":")), encoding="utf-8")
    print(f"wrote {target} ({target.stat().st_size // 1024} KB, {meta['laps']} laps)")
    return target


def write_index(folder: Path = DATA_DIR) -> Path:
    """docs/data/index.json: every race file, newest first."""
    races = []
    for path in sorted(folder.glob("race-*.json")):
        meta = json.loads(path.read_text(encoding="utf-8"))["meta"]
        races.append({"file": path.name, "year": meta["year"], "round": meta["round"],
                      "event": meta["event"], "date": meta["date"]})
    races.sort(key=lambda r: (r["year"], r["round"]), reverse=True)
    target = folder / "index.json"
    target.write_text(json.dumps({"races": races}, indent=1), encoding="utf-8")
    return target


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="dashboard")
    parser.add_argument("--year", type=int, default=dt.date.today().year)
    parser.add_argument("--round", type=int, default=None)
    parser.add_argument("--latest", action="store_true", help="the latest finished race")
    parser.add_argument("--all", action="store_true",
                        help="every finished race of --year (skips files that exist)")
    parser.add_argument("--no-telemetry", action="store_true")
    parser.add_argument("--index-only", action="store_true")
    parser.add_argument("--out", type=Path, default=DATA_DIR)
    args = parser.parse_args(argv)
    args.out.mkdir(parents=True, exist_ok=True)
    if args.all:
        races = [s for s in get("sessions", year=args.year, session_name="Race")
                 if not s.get("is_cancelled")]
        races.sort(key=lambda s: s["date_start"])
        for rnd, session in enumerate(races, start=1):
            target = args.out / f"race-{args.year}-{rnd:02d}.json"
            if target.exists() or (ts(session.get("date_end")) or 0) + 3600 > time.time():
                continue
            try:
                write_race(build(args.year, rnd, with_telemetry=not args.no_telemetry),
                           args.out)
            except Exception as exc:  # noqa: BLE001 - one bad race must not stop a season
                print(f"skipped {args.year} round {rnd}: {exc}")
    elif not args.index_only:
        write_race(build(args.year, None if args.latest else args.round,
                         with_telemetry=not args.no_telemetry), args.out)
    print(f"wrote {write_index(args.out)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
