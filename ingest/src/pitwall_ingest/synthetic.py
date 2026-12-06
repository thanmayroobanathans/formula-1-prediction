"""Deterministic synthetic race generator (CC0) for demos and tests.

Produces a race with the awkward bits real data has: lap-1 chaos, pit in/out
laps, a safety-car window, a VSC window, deleted and inaccurate laps, traffic
outliers, tyre degradation, fuel burn and a weather trace.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

COMPOUNDS = {"SOFT": (-0.6, 0.085), "MEDIUM": (0.0, 0.055), "HARD": (0.45, 0.035)}  # offset, deg s/lap
DRIVERS = [
    ("max-verstappen", "red-bull"), ("lando-norris", "mclaren"), ("oscar-piastri", "mclaren"),
    ("charles-leclerc", "ferrari"), ("lewis-hamilton", "ferrari"), ("george-russell", "mercedes"),
    ("andrea-kimi-antonelli", "mercedes"), ("fernando-alonso", "aston-martin"),
    ("lance-stroll", "aston-martin"), ("pierre-gasly", "alpine"), ("franco-colapinto", "alpine"),
    ("alexander-albon", "williams"), ("carlos-sainz-jr", "williams"), ("nico-hulkenberg", "sauber"),
    ("gabriel-bortoleto", "sauber"), ("esteban-ocon", "haas"), ("oliver-bearman", "haas"),
    ("liam-lawson", "racing-bulls"), ("isack-hadjar", "racing-bulls"), ("yuki-tsunoda", "red-bull"),
]


@dataclass
class SyntheticRace:
    season: int = 2099
    round: int = 1
    laps: int = 52
    base_lap_s: float = 92.0
    seed: int = 7
    sc_window: tuple[int, int] = (18, 21)
    vsc_window: tuple[int, int] = (37, 38)
    start_utc: str = "2099-03-08T15:00:00Z"
    circuit_id: str = "synthetic-park"
    lat: float = 26.03
    lon: float = 50.51
    fuel_start_kg: float = 100.0
    fuel_effect: float = 0.03


def generate(cfg: SyntheticRace = SyntheticRace()) -> dict[str, pd.DataFrame]:
    rng = np.random.default_rng(cfg.seed + cfg.round * 101 + cfg.season)
    start = pd.Timestamp(cfg.start_utc)
    rows = []
    pit_rows = []
    totals = {}
    for i, (drv, team) in enumerate(DRIVERS):
        skill = rng.normal(0, 0.35) + i * 0.045
        n_stops = 1 if rng.random() < 0.55 else 2
        stop_laps = sorted(rng.choice(np.arange(12, cfg.laps - 8), size=n_stops, replace=False).tolist())
        plan = ["MEDIUM", "HARD"] if n_stops == 1 else ["SOFT", "MEDIUM", "HARD"]
        t = start
        stint, age = 1, 1 if rng.random() < 0.8 else 3
        for lap in range(1, cfg.laps + 1):
            comp = plan[stint - 1]
            off, deg = COMPOUNDS[comp]
            fuel = cfg.fuel_start_kg * (1 - (lap - 1) / cfg.laps)
            lt = cfg.base_lap_s + skill + off + deg * age + cfg.fuel_effect * fuel + rng.normal(0, 0.18)
            status = "1"
            if lap == 1:
                lt += 6 + rng.normal(0, 1.5)
            if cfg.sc_window[0] <= lap <= cfg.sc_window[1]:
                lt = cfg.base_lap_s * 1.42 + rng.normal(0, 1.0)
                status = "4" if lap > cfg.sc_window[0] else "14"
            if cfg.vsc_window[0] <= lap <= cfg.vsc_window[1]:
                lt = cfg.base_lap_s * 1.30 + rng.normal(0, 0.6)
                status = "6" if lap == cfg.vsc_window[0] else "67"
            pit_in = lap in stop_laps
            pit_out = (lap - 1) in stop_laps
            if pit_in:
                lt += 4.5 + rng.normal(0, 0.4)
            if pit_out:
                lt += 18.5 + rng.normal(0, 0.8)
            if rng.random() < 0.015:  # traffic / mistake
                lt += rng.uniform(2.5, 7.0)
            rows.append(
                {
                    "season": cfg.season, "round": cfg.round, "session": "R", "driver": drv, "team": team,
                    "lap_number": lap, "lap_time_s": round(float(lt), 3), "position": np.nan,
                    "compound": comp, "tyre_life": float(age), "stint": float(stint),
                    "pit_in": pit_in, "pit_out": pit_out, "track_status": status,
                    "deleted": bool(rng.random() < 0.004), "is_accurate": bool(rng.random() > 0.01),
                    "lap_start_utc": t,
                }
            )
            t = t + pd.to_timedelta(lt, unit="s")
            age += 1
            if pit_in:
                pit_rows.append({"season": cfg.season, "round": cfg.round, "driver": drv,
                                 "stop": len([p for p in pit_rows if p["driver"] == drv]) + 1,
                                 "lap": lap, "duration_s": round(float(rng.normal(23.0, 0.8)), 3)})
                stint += 1
                age = 1
        totals[drv] = (t - start).total_seconds()

    laps = pd.DataFrame(rows)
    # positions from cumulative time at end of each lap
    laps["_cum"] = laps.groupby("driver")["lap_time_s"].cumsum()
    laps["position"] = laps.groupby("lap_number")["_cum"].rank(method="first").astype(float)
    laps = laps.drop(columns="_cum")

    order = sorted(totals, key=totals.get)
    dnf = order[-1]  # last car retires for realism
    results = pd.DataFrame(
        [
            {
                "season": cfg.season, "round": cfg.round, "driver": d, "team": dict(DRIVERS)[d],
                "grid": float(i + 1), "finish_position": np.nan if d == dnf else float(order.index(d) + 1),
                "classified": d != dnf, "status": "Retired" if d == dnf else "Finished",
                "points": float([25, 18, 15, 12, 10, 8, 6, 4, 2, 1][order.index(d)]) if order.index(d) < 10 else 0.0,
            }
            for i, d in enumerate(_grid_order(rng))
        ]
    )
    races = pd.DataFrame(
        [{
            "season": cfg.season, "round": cfg.round, "race_date": str(start.date()),
            "race_start_utc": start, "circuit_id": cfg.circuit_id, "circuit_lat": cfg.lat,
            "circuit_lon": cfg.lon, "scheduled_laps": float(cfg.laps),
        }]
    )
    hours = pd.date_range(start.floor("h") - pd.Timedelta(hours=3), periods=9, freq="h")
    weather = pd.DataFrame(
        {
            "time_utc": hours, "lat": cfg.lat, "lon": cfg.lon,
            "air_temp_c": 27.0 - 0.6 * np.arange(len(hours)) + rng.normal(0, 0.2, len(hours)),
            "skin_temp_c": np.nan,
            "solar_wm2": np.clip(700 - 120 * np.arange(len(hours)), 0, None).astype(float),
            "wind_speed_ms": 3.0 + rng.normal(0, 0.3, len(hours)),
            "wind_dir_deg": (300 + rng.normal(0, 10, len(hours))) % 360,
            "precip_mm_h": [0, 0, 0, 0, 0.4, 0.8, 0, 0, 0],
            "humidity_pct": 45.0 + rng.normal(0, 2, len(hours)),
        }
    )
    return {"laps": laps, "pit_stops": pd.DataFrame(pit_rows), "results": results, "races": races, "weather": weather}


def _grid_order(rng: np.random.Generator) -> list[str]:
    names = [d for d, _ in DRIVERS]
    noise = rng.normal(0, 2.0, len(names)) + np.arange(len(names))
    return [n for _, n in sorted(zip(noise, names))]
