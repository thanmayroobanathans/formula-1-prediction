"""Fuel and tyre-age normalisation.

* Fuel: linear burn from ``fuel_start_kg`` at lap 1 to ~0 at the scheduled
  distance; ``fuel_corrected_s = lap_time - k * fuel_kg`` (k ≈ 0.03 s/kg) gives
  an empty-tank-equivalent time. Only applied to race / sprint sessions.
* Tyres: per (session, compound) degradation slope estimated with a
  within-stint fixed-effects regression (each driver-stint gets its own
  intercept, so pace differences between cars don't leak into the slope),
  then one robust re-fit after trimming |residual| > 3·MAD.
  ``normalized_s = fuel_corrected_s - slope * (tyre_age - 1)`` is the
  fresh-tyre, empty-tank pace the Kalman filter consumes.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

SESSION = ["season", "round", "session"]
STINT = [*SESSION, "driver", "stint_id"]


@dataclass(frozen=True)
class FuelModel:
    start_kg: float = 100.0
    effect_s_per_kg: float = 0.03


def add_fuel(df: pd.DataFrame, total_laps: dict[tuple, float] | None, fm: FuelModel) -> pd.DataFrame:
    out = df.copy()
    if out.empty:
        out["fuel_kg_est"] = pd.Series(dtype=float)
        out["fuel_corrected_s"] = pd.Series(dtype=float)
        return out
    total_laps = total_laps or {}
    max_lap = out.groupby(SESSION)["lap_number"].transform("max")
    key = list(zip(out["season"], out["round"], out["session"]))
    sched = pd.Series([total_laps.get(k, np.nan) for k in key], index=out.index, dtype=float)
    n = sched.fillna(max_lap).clip(lower=1)
    racing = out["session"].isin(["R", "S"])
    burn_share = ((out["lap_number"] - 1) / n).clip(0, 1)
    out["fuel_kg_est"] = np.where(racing, fm.start_kg * (1 - burn_share), np.nan)
    out["fuel_corrected_s"] = out["lap_time_s"] - np.where(racing, fm.effect_s_per_kg * out["fuel_kg_est"], 0.0)
    return out


def _fe_slope(sub: pd.DataFrame) -> tuple[float, int]:
    """Within-stint OLS slope of fuel_corrected_s on tyre_age."""
    y = sub["fuel_corrected_s"].to_numpy(float)
    x = sub["tyre_age_laps"].to_numpy(float)
    gid = sub.groupby(STINT, sort=False).ngroup().to_numpy()
    ok = np.isfinite(x) & np.isfinite(y)
    x, y, gid = x[ok], y[ok], gid[ok]
    if len(x) < 4:
        return np.nan, len(x)
    xm = pd.Series(x).groupby(gid).transform("mean").to_numpy()
    ym = pd.Series(y).groupby(gid).transform("mean").to_numpy()
    xd, yd = x - xm, y - ym
    den = float((xd**2).sum())
    if den <= 1e-9:
        return np.nan, len(x)
    slope = float((xd * yd).sum() / den)
    resid = yd - slope * xd
    mad = float(np.median(np.abs(resid - np.median(resid)))) * 1.4826 or 1e-9
    keep = np.abs(resid) <= 3 * mad
    if keep.sum() >= 4 and (xd[keep] ** 2).sum() > 1e-9:
        slope = float((xd[keep] * yd[keep]).sum() / (xd[keep] ** 2).sum())
    return slope, int(keep.sum())


def degradation_table(df: pd.DataFrame) -> pd.DataFrame:
    clean = df[df["is_clean"] & ~df.get("short_stint", False)]
    rows = []
    for (season, rnd, sess), sub in clean.groupby(SESSION):
        comp = sub["compound"].fillna("UNKNOWN")
        for c, part in sub.groupby(comp):
            slope, n = _fe_slope(part)
            rows.append({"season": season, "round": rnd, "session": sess, "compound": c,
                         "deg_s_per_lap": slope, "n_laps": n})
    return pd.DataFrame(rows, columns=["season", "round", "session", "compound", "deg_s_per_lap", "n_laps"])


def add_normalized(df: pd.DataFrame, deg: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    if out.empty:
        out["normalized_s"] = pd.Series(dtype=float)
        out["obs_noise_s"] = pd.Series(dtype=float)
        out["deg_s_per_lap"] = pd.Series(dtype=float)
        return out
    out["_comp"] = out["compound"].fillna("UNKNOWN")
    d = deg.rename(columns={"compound": "_comp"})[[*SESSION, "_comp", "deg_s_per_lap"]]
    out = out.merge(d, on=[*SESSION, "_comp"], how="left").drop(columns="_comp")
    slope = out["deg_s_per_lap"].fillna(0.0).clip(lower=-0.05)  # negative deg = track evolution; cap it
    out["normalized_s"] = out["fuel_corrected_s"] - slope * (out["tyre_age_laps"] - 1)

    # per-stint observation noise (robust), fallback to session level, floor 50 ms
    clean = out["normalized_s"].where(out["is_clean"])
    def _mad(s: pd.Series) -> float:
        s = s.dropna()
        return float(np.median(np.abs(s - s.median())) * 1.4826) if len(s) >= 3 else np.nan
    stint_noise = clean.groupby([out[c] for c in STINT]).transform(_mad)
    sess_noise = clean.groupby([out[c] for c in SESSION]).transform(_mad)
    out["obs_noise_s"] = stint_noise.fillna(sess_noise).fillna(0.5).clip(lower=0.05)
    return out
