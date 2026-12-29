"""Phase 32: real-time, in-race win probabilities from the live running order.

Before the race the engine gives P(win). During the race the order and the gaps are
known, so the question becomes: from here, who is first after the remaining laps?

Model (per lap of the feed):
- Each running car's gap to the leader moves like a random walk with a drift: its recent
  pace relative to the leader (gap change over the last `pace_window` laps, shrunk
  towards 0) plus noise of `lap_sd` seconds per lap (sd grows with sqrt(laps left)).
- Pit stops still owed cost `pit_loss` seconds each (column StopsLeft, optional).
- A safety car may come out (`sc_per_lap` chance per lap left); if it does, the gaps
  shrink to `sc_squeeze` of their size (the field bunches up).
- Each car may still retire (`dnf_per_lap` chance per lap left).
Monte Carlo over `n_sims` futures gives P(win) per car. Early in the race it is blended
with the pre-race prediction: weight on the prior = prior_weight * share of laps left.

Input: one row per (Lap, DriverId) with Position, GapToLeader (seconds; 0 for the
leader), Running (1/0) and optional StopsLeft. OpenF1's free historical `position` and
`intervals` endpoints give exactly this after a race (its live feed is paid).
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

REQUIRED = ["Lap", "DriverId", "Position", "GapToLeader", "Running"]


@dataclass(frozen=True)
class InRaceParams:
    lap_sd: float = 0.35          # random lap-to-lap variation of a gap (s per lap)
    pace_window: int = 5          # laps used to estimate each car's current pace
    pace_shrink: float = 0.5      # 0 = ignore recent pace, 1 = trust it fully
    pit_loss: float = 21.0        # seconds lost per pit stop still to make
    sc_per_lap: float = 0.012     # chance of a safety car, per lap left
    sc_squeeze: float = 0.15      # gaps keep this share of their size after a safety car
    dnf_per_lap: float = 0.0008   # retirement chance per car per lap left
    prior_weight: float = 0.6     # weight of the pre-race prediction at the start
    pace_horizon: int | None = None  # extrapolate recent pace this many laps at most
    grid_power: float = 1.6       # prior from the grid when none is given: P ~ slot^-power
    n_sims: int = 20_000
    seed: int = 0


def check_laps(laps: pd.DataFrame) -> None:
    missing = [c for c in REQUIRED if c not in laps.columns]
    if missing:
        raise ValueError(f"Lap table is missing columns {missing}.")


def recent_pace(laps: pd.DataFrame, lap: int, window: int) -> pd.Series:
    """Gap change per lap over the last `window` laps (negative = catching the leader)."""
    now = laps[laps["Lap"] == lap].set_index("DriverId")["GapToLeader"]
    then = laps[laps["Lap"] == max(lap - window, laps["Lap"].min())].set_index(
        "DriverId")["GapToLeader"]
    span = max(min(window, lap - int(laps["Lap"].min())), 1)
    return ((now - then.reindex(now.index)) / span).fillna(0.0)


def win_probabilities(laps: pd.DataFrame, lap: int, total_laps: int,
                      prior: pd.Series | None = None,
                      params: InRaceParams = InRaceParams()) -> pd.Series:
    """P(win) per DriverId given the running order at the end of `lap`."""
    check_laps(laps)
    now = laps[laps["Lap"] == lap].set_index("DriverId")
    if now.empty:
        raise ValueError(f"No rows for lap {lap}.")
    left = max(total_laps - lap, 0)
    running = now["Running"].astype(bool).to_numpy()
    gap = now["GapToLeader"].to_numpy(float)
    drift = params.pace_shrink * recent_pace(laps, lap, params.pace_window).reindex(
        now.index).to_numpy(float)
    stops = now["StopsLeft"].to_numpy(float) if "StopsLeft" in now else np.zeros(len(now))
    rng = np.random.default_rng([params.seed, lap])
    n, k = params.n_sims, len(now)
    ahead = left if params.pace_horizon is None else min(left, params.pace_horizon)
    final = gap[None, :] + drift[None, :] * ahead + params.pit_loss * stops[None, :]
    final = final + params.lap_sd * np.sqrt(left) * rng.standard_normal((n, k))
    sc = rng.random(n) < 1.0 - (1.0 - params.sc_per_lap) ** left
    lead = final.min(axis=1, keepdims=True)
    final = np.where(sc[:, None], lead + params.sc_squeeze * (final - lead), final)
    out = rng.random((n, k)) < 1.0 - (1.0 - params.dnf_per_lap) ** left
    final = np.where(out | ~running[None, :], np.inf, final)
    winners = np.argmin(final, axis=1)
    valid = np.isfinite(final.min(axis=1))
    p = np.bincount(winners[valid], minlength=k) / max(int(valid.sum()), 1)
    result = pd.Series(p, index=now.index, name="P_win")
    if prior is not None and total_laps > 0:
        w = params.prior_weight * left / total_laps
        base = prior.reindex(result.index).fillna(0.0)
        base = base * running
        base = base / base.sum() if base.sum() > 0 else result
        result = (1 - w) * result + w * base
        result = result / result.sum()
    return result


def grid_prior(grid: pd.Series, power: float) -> pd.Series:
    """A pre-race P(win) from the starting grid alone: proportional to slot^-power."""
    slots = pd.to_numeric(grid, errors="coerce").clip(lower=1)
    p = slots.pow(-power).fillna(0.0)
    return p / p.sum() if p.sum() > 0 else p


def race_timeline(laps: pd.DataFrame, total_laps: int, prior: pd.Series | None = None,
                  params: InRaceParams = InRaceParams()) -> pd.DataFrame:
    """P(win) after every lap of the feed: rows = laps, columns = drivers."""
    check_laps(laps)
    rows = {int(lap): win_probabilities(laps, int(lap), total_laps, prior, params)
            for lap in sorted(laps["Lap"].unique())}
    return pd.DataFrame(rows).T.fillna(0.0).rename_axis("Lap")
