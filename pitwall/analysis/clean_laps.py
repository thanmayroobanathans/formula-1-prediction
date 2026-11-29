"""Phase 18: honest racing laps, joint fuel + tyre fits, and correlated-lap bootstraps.

Why not the 107% rule? It is a QUALIFYING rule. In a race it keeps slow VSC/yellow laps
that happen to be within 7% (a VSC lap is often only 30-40% slower, a yellow-flag lap
3-6%), and on a short lap a long high-degradation stint can creep past it. Instead:

1. pit in-laps and out-laps are removed;
2. neutralised laps: with Live Timing, any lap whose status is not '1' (green) is removed,
   and so are the `buffer` laps after it (restart laps, and the ~0.2-0.5 s offset between
   status changes and the timing line); without it, a lap NUMBER is neutralised when the
   whole field's median time on that lap is > `sc_factor` x the field's clean median;
3. wet laps (INTERMEDIATE / WET compounds) are kept apart from dry pace;
4. lap 1 is dropped only when it is a slow outlier for that driver (start congestion);
5. outliers=True: one-sided robust check per driver-stint (rolling median + MAD), so
   traffic laps go but a steady degradation trend - which the rolling median follows - stays.

Fuel: lap time falls as fuel burns (alpha s/lap) while tyres wear (beta s/lap of tyre age).
Inside one stint age and lap number rise together, so alpha is only identified across
stints (and by used-tyre starts). `fit_fuel_tyre` therefore fits both with a Gaussian
prior on alpha and reports its posterior sd: a wide sd says "the data cannot tell, the
prior decides". `fuel_sensitivity` re-runs the conclusions over a range of slopes.

Bootstrap: laps of one driver are serially correlated (tyres, fuel, traffic), so i.i.d.
resampling makes intervals too narrow. `block_bootstrap_ci` resamples moving blocks of
consecutive laps inside each stint (stints are the clusters).
"""
from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd
from scipy import stats

from ..core import Laps

WET_COMPOUNDS = frozenset({"INTERMEDIATE", "WET"})
SC_FACTOR = 1.10        # field median lap > 110% of the clean median: neutralised lap
OUTLIER_Z = 3.5         # robust z-score (MAD) above which a lap is an outlier (slow side)
ROLLING = 5             # laps in the rolling median
STATUS_BUFFER = 1       # laps removed after a non-green lap (restart, timing offset)
FUEL_PRIOR = (0.035, 0.02)   # s/lap: mean and sd, a typical modern F1 car (assumption)
MAD_SCALE = 1.4826


# ---------- racing laps ----------
def racing_laps(laps: Laps, outliers: bool = True, keep_wet: bool = False,
                sc_factor: float = SC_FACTOR, z: float = OUTLIER_Z,
                buffer: int = STATUS_BUFFER) -> Laps:
    """Representative racing laps (see the module docstring for every rule)."""
    if laps.empty:
        return laps
    out = laps.pick_wo_box()
    out = out[np.isfinite(out["LapTimeSeconds"].astype(float))]
    neutral = neutralised_lap_numbers(laps, sc_factor, buffer)
    out = out[~out["LapNumber"].isin(neutral)]
    if not keep_wet and "Compound" in out.columns:
        out = out[~out["Compound"].astype(str).str.upper().isin(WET_COMPOUNDS)]
    keep = _robust_keep(out, z, lap_one_only=not outliers)
    return Laps(out[keep])


def neutralised_lap_numbers(laps: Laps, sc_factor: float = SC_FACTOR,
                            buffer: int = STATUS_BUFFER) -> set[int]:
    """Lap numbers to drop as SC / VSC / red / yellow laps (plus `buffer` after each)."""
    status = laps["TrackStatus"].astype(str) if "TrackStatus" in laps.columns else None
    if status is not None and (status != "").any():
        bad = laps.loc[(status != "") & (status != "1"), "LapNumber"].astype(int)
        flagged = set(bad.tolist())
    else:
        clean = laps.pick_wo_box()
        per_lap = clean.groupby("LapNumber")["LapTimeSeconds"].median()
        if per_lap.empty:
            return set()
        reference = float(np.median(per_lap.to_numpy(float)))
        flagged = set(per_lap.index[per_lap > sc_factor * reference].astype(int).tolist())
    return {lap + k for lap in flagged for k in range(0, buffer + 1)}


def _robust_keep(laps: pd.DataFrame, z: float, lap_one_only: bool) -> np.ndarray:
    """True for laps that are not slow outliers within their driver-stint."""
    keep = np.ones(len(laps), dtype=bool)
    if laps.empty:
        return keep
    position = {idx: i for i, idx in enumerate(laps.index)}
    for _, stint in laps.groupby(["DriverId", "Stint"], sort=False):
        ordered = stint.sort_values("LapNumber")
        t = ordered["LapTimeSeconds"].astype(float)
        if len(t) < 4:
            continue
        # robust linear trend first (degradation, fuel), so the rolling median of what is
        # left does not lag at the ends of a steep stint and flag its last laps as "slow"
        lap_no = ordered["LapNumber"].to_numpy(float)
        slope = float(stats.theilslopes(t.to_numpy(float), lap_no)[0])
        detrended = t - slope * lap_no
        trend = detrended.rolling(ROLLING, center=True, min_periods=2).median()
        resid = (detrended - trend).to_numpy(float)
        mad = float(np.median(np.abs(resid - np.median(resid)))) * MAD_SCALE
        spread = max(mad, 0.05)  # 0.05 s floor: identical laps must not flag noise
        slow = resid > z * spread
        for idx, is_slow, lap in zip(ordered.index, slow, ordered["LapNumber"]):
            if is_slow and (not lap_one_only or int(lap) == 1):
                keep[position[idx]] = False
    return keep


# ---------- joint fuel + tyre fit ----------
@dataclass(frozen=True)
class FuelTyreFit:
    """Posterior means (and sds) of the fuel slope and each driver-compound wear slope."""

    alpha: float            # s/lap gained per lap of fuel burnt (> 0 = lighter is faster)
    alpha_sd: float
    prior: tuple[float, float]
    wear: pd.DataFrame      # Driver, Compound, Wear (s per lap of tyre age), WearSd, Laps
    sigma: float            # residual lap-time noise (s)
    n_laps: int

    @property
    def identified(self) -> bool:
        """True when the data shrank the prior's sd by at least a third."""
        return self.alpha_sd < (2 / 3) * self.prior[1]


def fit_fuel_tyre(laps: Laps, prior: tuple[float, float] = FUEL_PRIOR,
                  wear_prior_sd: float = 0.2, iterations: int = 3) -> FuelTyreFit:
    """Bayesian linear model on racing laps (conjugate Gaussian, noise re-estimated):

        t = mu[driver, compound] + wear[driver, compound] * tyre_age - alpha * (lap - 1) + e
    """
    from .degradation import add_tyre_age

    clean = racing_laps(add_tyre_age(laps))
    if len(clean) < 5:
        raise ValueError("Too few racing laps to fit fuel and tyre slopes.")
    compound = (clean["Compound"].astype(str) if "Compound" in clean.columns
                else pd.Series("UNKNOWN", index=clean.index))
    groups = pd.Series(list(zip(clean["Driver"], compound)), index=clean.index)
    keys = list(dict.fromkeys(groups))
    g = groups.map({k: i for i, k in enumerate(keys)}).to_numpy(int)
    n, k = len(clean), len(keys)
    x = np.zeros((n, 2 * k + 1))
    x[np.arange(n), g] = 1.0                                         # intercepts
    x[np.arange(n), k + g] = clean["TyreAge"].to_numpy(float)        # wear slopes
    x[:, -1] = -(clean["LapNumber"].to_numpy(float) - 1)             # fuel
    y = clean["LapTimeSeconds"].to_numpy(float)
    prior_mean = np.zeros(2 * k + 1)
    prior_mean[-1] = prior[0]
    precision = np.zeros(2 * k + 1)
    precision[:k] = 1e-6                                             # ~flat intercepts
    precision[k:2 * k] = 1 / wear_prior_sd ** 2
    precision[-1] = 1 / prior[1] ** 2
    sigma2 = float(np.var(y - np.median(y))) or 1.0
    for _ in range(iterations):
        a = x.T @ x / sigma2 + np.diag(precision)
        cov = np.linalg.inv(a)
        mean = cov @ (x.T @ y / sigma2 + precision * prior_mean)
        resid = y - x @ mean
        sigma2 = max(float(resid @ resid) / max(n - 1, 1), 1e-6)
    sd = np.sqrt(np.diag(cov))
    counts = np.bincount(g, minlength=k)
    wear = pd.DataFrame({"Driver": [d for d, _ in keys], "Compound": [c for _, c in keys],
                         "Wear": mean[k:2 * k], "WearSd": sd[k:2 * k], "Laps": counts})
    return FuelTyreFit(float(mean[-1]), float(sd[-1]), prior, wear, float(np.sqrt(sigma2)), n)


def fuel_sensitivity(laps: Laps, slopes: Sequence[float] = (0.02, 0.03, 0.04, 0.05, 0.06,
                                                            0.07, 0.08),
                     min_laps: int = 6) -> pd.DataFrame:
    """Degradation and pace order under each fuel slope: are the conclusions stable?

    One row per slope: median absolute change of every stint's degradation vs the middle
    slope, and the Spearman correlation of the drivers' median-pace order with it.
    """
    from .degradation import degradation_table

    slopes = list(slopes)
    middle = slopes[len(slopes) // 2]
    tables = {s: degradation_table(laps, s, min_laps) for s in slopes}
    pace = {s: _median_pace(laps, s) for s in slopes}
    rows = []
    for s in slopes:
        merged = tables[s].merge(tables[middle], on=["Driver", "Stint"], suffixes=("", "_ref"))
        change = (merged["DegSecondsPerLap"] - merged["DegSecondsPerLap_ref"]).abs()
        both = pd.concat([pace[s], pace[middle]], axis=1, join="inner")
        rho = (float(stats.spearmanr(both.iloc[:, 0], both.iloc[:, 1]).statistic)
               if len(both) > 2 else float("nan"))
        rows.append({"FuelSlope": s, "MedianDegChange": float(change.median())
                     if len(change) else float("nan"), "PaceOrderSpearman": rho,
                     "Stints": len(merged)})
    return pd.DataFrame(rows)


def _median_pace(laps: Laps, slope: float) -> pd.Series:
    from .degradation import add_fuel_corrected

    clean = add_fuel_corrected(racing_laps(laps), slope)
    return clean.groupby("Driver")["FuelCorrectedSeconds"].median()


# ---------- correlated-lap bootstrap ----------
def block_bootstrap_samples(values: np.ndarray, groups: np.ndarray | None,
                            stat: Callable[..., Any], n_boot: int, block: int,
                            rng: np.random.Generator) -> np.ndarray:
    """Statistic of n_boot resamples built from moving blocks of consecutive laps.

    Blocks never cross a group boundary (stint). Block length 1 = the i.i.d. bootstrap.
    """
    values = np.asarray(values, float)
    groups = np.zeros(len(values), int) if groups is None else np.asarray(groups)
    starts = [i for i in range(len(values))
              if i + block <= len(values) and len(set(groups[i:i + block])) == 1]
    if not starts:                       # every stint shorter than a block: whole stints
        starts, block = list(range(len(values))), 1
    need = int(np.ceil(len(values) / block))
    picks = rng.choice(starts, size=(n_boot, need))
    index = (picks[:, :, None] + np.arange(block)[None, None, :]).reshape(n_boot, -1)
    return np.asarray(stat(values[index[:, :len(values)]], axis=1), float)


def default_block(n: int) -> int:
    """n^(1/3) (the usual rate for the moving-block bootstrap), at least 1."""
    return max(1, int(round(n ** (1 / 3))))
