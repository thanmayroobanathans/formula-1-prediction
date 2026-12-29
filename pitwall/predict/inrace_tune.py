"""Tune the Phase 32 in-race model on saved lap tables from earlier seasons.

The replay builder (pitwall/replay_data.py) saves, for every race, the running order at
the end of each lap: reports/inrace_laps/<year>-<round>.csv. Here the model's settings are
chosen on the training seasons by the mean over laps of -log P(eventual winner), one
setting at a time (two passes of coordinate descent over small grids), then reported on
the test seasons, which are never used for choosing. The Winner column is the label: the
model itself never reads it.
"""
from __future__ import annotations

import json
import math
from dataclasses import asdict, replace
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from .inrace import InRaceParams, grid_prior, win_probabilities

GRID: dict[str, tuple] = {
    "lap_sd": (0.15, 0.25, 0.35, 0.6, 1.0, 1.5),
    "pace_shrink": (0.0, 0.25, 0.5),
    "pace_horizon": (3, 8, 15, None),
    "prior_weight": (0.3, 0.6, 0.9),
    "grid_power": (1.0, 1.6, 2.2, 3.0, 4.0),
    "sc_per_lap": (0.012, 0.03),
    "pit_loss": (21.0,),
}
FLOOR = 1e-3


def load_tables(folder: Path, years: set[int]) -> dict[str, pd.DataFrame]:
    """{race id: lap table} for the given seasons."""
    out = {}
    for path in sorted(folder.glob("*.csv")):
        if int(path.stem[:4]) in years:
            out[path.stem] = pd.read_csv(path, dtype={"DriverId": str})
    return out


def race_loss(table: pd.DataFrame, params: InRaceParams, every: int = 1) -> float | None:
    """Mean of -log P(winner) over the race's laps (every `every`-th lap)."""
    winners = table.loc[table["Winner"] == 1, "DriverId"].unique()
    if len(winners) != 1:
        return None
    winner = winners[0]
    total = int(table["TotalLaps"].iloc[0])
    first = table[table["Lap"] == table["Lap"].min()].set_index("DriverId")
    prior = grid_prior(first["Grid"], params.grid_power)
    laps = table.drop(columns=["Time", "Grid", "Winner", "TotalLaps"], errors="ignore")
    losses = []
    for lap in sorted(laps["Lap"].unique())[::every]:
        p = win_probabilities(laps, int(lap), total, prior, params)
        losses.append(-math.log(max(float(p.get(winner, 0.0)), FLOOR)))
    return float(np.mean(losses)) if losses else None


def score(tables: dict[str, pd.DataFrame], params: InRaceParams, every: int = 1) -> float:
    """Mean race loss over the races (lower is better)."""
    losses = [x for t in tables.values() if (x := race_loss(t, params, every)) is not None]
    return float(np.mean(losses)) if losses else float("nan")


def tune(train: dict[str, pd.DataFrame], test: dict[str, pd.DataFrame],
         n_sims: int = 3000, passes: int = 2, every: int = 2) -> dict[str, Any]:
    """Coordinate descent on the training races; the test races are only reported."""
    if not train:
        raise ValueError("No training lap tables: build replays for those seasons first.")
    default = InRaceParams(n_sims=n_sims)
    best, best_loss = default, score(train, default, every)
    start_loss = best_loss
    for _ in range(passes):
        for name, values in GRID.items():
            for value in values:
                cand = replace(best, **{name: value})
                if cand == best:
                    continue
                loss = score(train, cand, every)
                if loss < best_loss - 1e-6:
                    best, best_loss = cand, loss
    tuned = {k: v for k, v in asdict(best).items() if k not in ("n_sims", "seed")}
    result = {
        "params": tuned,
        "train_races": len(train), "test_races": len(test),
        "train_loss": {"default": round(start_loss, 4), "tuned": round(best_loss, 4)},
        "test_loss": {"default": round(score(test, default), 4) if test else None,
                      "tuned": round(score(test, best), 4) if test else None},
        "metric": "mean over laps of -log P(eventual winner), averaged over races",
    }
    result["summary"] = (
        f"In-race model tuned on {len(train)} races: {result['train_loss']['default']} -> "
        f"{result['train_loss']['tuned']}; held-out {len(test)} races: "
        f"{result['test_loss']['default']} -> {result['test_loss']['tuned']}.\n"
        f"Settings: {json.dumps(tuned)}")
    return result


def write(result: dict[str, Any], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(result, indent=1) + "\n")
