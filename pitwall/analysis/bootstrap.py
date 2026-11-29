"""Bootstrap: how sure can we be that one driver was really faster?"""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd

from ..core import Laps, Session
from .degradation import FUEL_EFFECT_S_PER_LAP, FUEL_EFFECTS, add_fuel_corrected

Statistic = Callable[..., Any]  # e.g. np.median or np.mean (must accept axis=)
DEFAULT_BLOCK = 5  # laps per resampled block: lap times in a run are correlated (tyres,
#                    fuel, traffic), so neighbouring laps are resampled together


@dataclass(frozen=True)
class PaceDifference:
    """How much slower B was than A in seconds per lap (negative = B faster)."""

    driver_a: str
    driver_b: str
    difference: float
    low: float
    high: float

    @property
    def is_clear(self) -> bool:
        """True if the whole interval is on one side of zero."""
        return self.low > 0 or self.high < 0


def clean_pace_laps(laps: Laps, driver: str,
                    fuel_effect: float = FUEL_EFFECT_S_PER_LAP) -> np.ndarray:
    """Fuel-corrected times of a driver's quick laps, pit laps removed, in lap order."""
    picked = laps.pick_drivers(driver).pick_wo_box().pick_quicklaps()
    if len(picked) < 2:
        raise ValueError(f"Fewer than 2 clean laps for {driver!r} (is this a loaded race?).")
    ordered = add_fuel_corrected(picked, fuel_effect).sort_values("LapNumber")
    return ordered["FuelCorrectedSeconds"].to_numpy(float)


def resample(values: np.ndarray, n_boot: int, rng: np.random.Generator,
             block: int = 1) -> np.ndarray:
    """n_boot resampled copies of a series, shape (n_boot, len(values)).

    block = 1: ordinary bootstrap (every value drawn on its own, as if independent).
    block > 1: circular moving-block bootstrap. Whole runs of `block` neighbouring
    values are drawn together (wrapping round the end), so the autocorrelation of the
    series survives and the interval comes out honestly wider than the independent one.
    """
    n = len(values)
    size = min(max(int(block), 1), n)
    if size <= 1:
        return rng.choice(values, size=(n_boot, n))
    n_blocks = -(-n // size)
    starts = rng.integers(0, n, size=(n_boot, n_blocks))
    index = (starts[:, :, None] + np.arange(size)[None, None, :]) % n
    return values[index.reshape(n_boot, n_blocks * size)[:, :n]]


def bootstrap_ci(values: Any, stat: Statistic = np.median, n_boot: int = 10_000,
                 ci: float = 0.95, seed: int = 0,
                 block: int = 1) -> tuple[float, float, float]:
    """(estimate, low, high): the statistic of the data and its bootstrap interval.

    `values` must be in time (lap) order when block > 1; see `resample`."""
    data = np.asarray(values, dtype=float)
    data = data[~np.isnan(data)]
    if len(data) < 2:
        raise ValueError("Need at least 2 values to bootstrap.")
    rng = np.random.default_rng(seed)
    boots = stat(resample(data, n_boot, rng, block), axis=1)
    low, high = _percentile_interval(boots, ci)
    return float(stat(data)), low, high


def pace_difference(laps: Laps, driver_a: str, driver_b: str, stat: Statistic = np.median,
                    n_boot: int = 10_000, ci: float = 0.95,
                    fuel_effect: float = FUEL_EFFECT_S_PER_LAP, seed: int = 0,
                    block: int = DEFAULT_BLOCK) -> PaceDifference:
    """Typical lap of B minus typical lap of A, with a block-bootstrap interval
    (block = 1 gives the old independent-laps interval, which is a little too narrow)."""
    times_a = clean_pace_laps(laps, driver_a, fuel_effect)
    times_b = clean_pace_laps(laps, driver_b, fuel_effect)
    rng = np.random.default_rng(seed)
    boot_a = stat(resample(times_a, n_boot, rng, block), axis=1)
    boot_b = stat(resample(times_b, n_boot, rng, block), axis=1)
    low, high = _percentile_interval(boot_b - boot_a, ci)
    estimate = float(stat(times_b) - stat(times_a))
    return PaceDifference(driver_a, driver_b, estimate, low, high)


def driver_pace_table(session: Session, top_n: int = 10, stat: Statistic = np.median,
                      n_boot: int = 10_000, fuel_effect: float = FUEL_EFFECT_S_PER_LAP,
                      seed: int = 0, block: int = DEFAULT_BLOCK) -> pd.DataFrame:
    """Typical fuel-corrected pace of the top N finishers with 95% intervals, fastest first."""
    rows = []
    for driver in session.results["Driver"].head(top_n):
        try:
            values = clean_pace_laps(session.laps, driver, fuel_effect)
        except ValueError:
            continue  # too few clean laps, e.g. an early retirement
        pace, low, high = bootstrap_ci(values, stat, n_boot, seed=seed, block=block)
        rows.append({"Driver": driver, "Team": session.get_driver(driver)["Team"],
                     "Pace": pace, "Low": low, "High": high, "Laps": len(values)})
    if not rows:
        raise ValueError(f"No driver in {session.name} has enough clean laps.")
    return pd.DataFrame(rows).sort_values("Pace").reset_index(drop=True)


def pace_rank_sensitivity(session: Session, effects: tuple[float, ...] = FUEL_EFFECTS,
                          top_n: int = 10, stat: Statistic = np.median) -> pd.DataFrame:
    """Does the pace ranking change if the fuel effect is different?

    One row per driver: their rank (1 = fastest typical lap) for every assumed fuel
    effect, and RankRange = worst rank - best rank. Unlike degradation slopes, a median
    pace comparison CAN change with the assumption (a driver who retired early has run
    only heavy-fuel laps), so rows with RankRange > 0 are the ones to be careful with.
    """
    ranks: dict[float, pd.Series] = {}
    for effect in effects:
        pace = {}
        for driver in session.results["Driver"].head(top_n):
            try:
                pace[driver] = float(stat(clean_pace_laps(session.laps, driver, effect)))
            except ValueError:
                continue
        ranks[float(effect)] = pd.Series(pace).rank(method="min")
    table = pd.DataFrame(ranks).dropna()
    table.columns = [f"rank@{e:g}" for e in table.columns]
    table["RankRange"] = table.max(axis=1) - table.min(axis=1)
    return table.rename_axis("Driver").reset_index().sort_values(
        [table.columns[len(effects) // 2], "Driver"]).reset_index(drop=True)


def _percentile_interval(samples: np.ndarray, ci: float) -> tuple[float, float]:
    tail = (1 - ci) / 2 * 100
    low, high = np.percentile(samples, [tail, 100 - tail])
    return float(low), float(high)
