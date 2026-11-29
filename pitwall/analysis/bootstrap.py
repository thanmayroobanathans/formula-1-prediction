"""Bootstrap: how sure can we be that one driver was really faster?"""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd

from ..core import Laps, Session
from .clean_laps import block_bootstrap_samples, default_block, racing_laps
from .degradation import FUEL_EFFECT_S_PER_LAP, FuelEffect, add_fuel_corrected

Statistic = Callable[..., Any]  # e.g. np.median or np.mean (must accept axis=)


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
                    fuel_effect: FuelEffect = FUEL_EFFECT_S_PER_LAP) -> np.ndarray:
    """Fuel-corrected times of a driver's racing laps (clean_laps.racing_laps: no pit,
    neutralised, wet or slow-outlier laps), in lap order."""
    values, _ = _pace_laps_with_stints(laps, driver, fuel_effect)
    return values


def _pace_laps_with_stints(laps: Laps, driver: str,
                           fuel_effect: FuelEffect) -> tuple[np.ndarray, np.ndarray]:
    """Racing-lap times of a driver (fuel-corrected, lap order) and their stint numbers.
    Neutralised laps are detected on the WHOLE field, then the driver is picked."""
    picked = racing_laps(laps).pick_drivers(driver).sort_values("LapNumber")
    if len(picked) < 2:
        raise ValueError(f"Fewer than 2 clean laps for {driver!r} (is this a loaded race?).")
    fixed = add_fuel_corrected(Laps(picked), fuel_effect)
    return (fixed["FuelCorrectedSeconds"].to_numpy(float), fixed["Stint"].to_numpy())


def bootstrap_ci(values: Any, stat: Statistic = np.median, n_boot: int = 10_000,
                 ci: float = 0.95, seed: int = 0, block: int | None = 1,
                 groups: Any = None) -> tuple[float, float, float]:
    """(estimate, low, high): the statistic of the data and its bootstrap interval.

    block=1: the classic i.i.d. bootstrap (for independent values). For consecutive laps
    pass block=None (n^(1/3)) or a length, and the stint of each lap as `groups`: moving
    blocks inside each stint keep the laps' serial correlation (wider, honest intervals).
    """
    data = np.asarray(values, dtype=float)
    keep = ~np.isnan(data)
    data = data[keep]
    if len(data) < 2:
        raise ValueError("Need at least 2 values to bootstrap.")
    rng = np.random.default_rng(seed)
    size = default_block(len(data)) if block is None else block
    labels = None if groups is None else np.asarray(groups)[keep]
    boots = block_bootstrap_samples(data, labels, stat, n_boot, size, rng)
    low, high = _percentile_interval(boots, ci)
    return float(stat(data)), low, high


def pace_difference(laps: Laps, driver_a: str, driver_b: str, stat: Statistic = np.median,
                    n_boot: int = 10_000, ci: float = 0.95,
                    fuel_effect: FuelEffect = FUEL_EFFECT_S_PER_LAP, seed: int = 0,
                    block: int | None = None) -> PaceDifference:
    """Typical lap of B minus typical lap of A, with a stint-aware moving-block bootstrap
    interval (block=None: n^(1/3) laps; block=1: the old i.i.d. bootstrap)."""
    times_a, stints_a = _pace_laps_with_stints(laps, driver_a, fuel_effect)
    times_b, stints_b = _pace_laps_with_stints(laps, driver_b, fuel_effect)
    rng = np.random.default_rng(seed)
    size_a = default_block(len(times_a)) if block is None else block
    size_b = default_block(len(times_b)) if block is None else block
    boot_a = block_bootstrap_samples(times_a, stints_a, stat, n_boot, size_a, rng)
    boot_b = block_bootstrap_samples(times_b, stints_b, stat, n_boot, size_b, rng)
    low, high = _percentile_interval(boot_b - boot_a, ci)
    estimate = float(stat(times_b) - stat(times_a))
    return PaceDifference(driver_a, driver_b, estimate, low, high)


def driver_pace_table(session: Session, top_n: int = 10, stat: Statistic = np.median,
                      n_boot: int = 10_000, fuel_effect: FuelEffect = FUEL_EFFECT_S_PER_LAP,
                      seed: int = 0, block: int | None = None) -> pd.DataFrame:
    """Typical fuel-corrected pace of the top N finishers with 95% intervals, fastest first."""
    rows = []
    for driver in session.results["Driver"].head(top_n):
        try:
            values, stints = _pace_laps_with_stints(session.laps, driver, fuel_effect)
        except ValueError:
            continue  # too few clean laps, e.g. an early retirement
        pace, low, high = bootstrap_ci(values, stat, n_boot, seed=seed, block=block,
                                       groups=stints)
        rows.append({"Driver": driver, "Team": session.get_driver(driver)["Team"],
                     "Pace": pace, "Low": low, "High": high, "Laps": len(values)})
    if not rows:
        raise ValueError(f"No driver in {session.name} has enough clean laps.")
    return pd.DataFrame(rows).sort_values("Pace").reset_index(drop=True)


def _percentile_interval(samples: np.ndarray, ci: float) -> tuple[float, float]:
    tail = (1 - ci) / 2 * 100
    low, high = np.percentile(samples, [tail, 100 - tail])
    return float(low), float(high)
