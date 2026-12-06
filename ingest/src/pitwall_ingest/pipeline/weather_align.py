"""Align hourly circuit weather to individual laps.

Each lap is sampled at its midpoint (``lap_start_utc + lap_time/2``).
Continuous variables are linearly interpolated; wind is interpolated through
u/v components (so 350° and 10° average to 0°, not 180°); precipitation is
treated as the hourly total ending at each timestamp, so a lap takes the value
of the first observation at or after it. Laps further than ``max_gap_hours``
from any observation get NaN rather than an extrapolated guess.

``track_temp_proxy_c`` = skin (surface) temperature when the source has it
(ERA5 ``skt``), else ``air_temp + coeff · solar_W/m²`` — a documented
heuristic, not a measured track temperature.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from pitwall_ingest.licensing import LicenseTag, combine_row_tags

LINEAR = ["air_temp_c", "skin_temp_c", "solar_wm2", "humidity_pct"]
OUT_COLS = ["air_temp_c", "track_temp_proxy_c", "wind_speed_ms", "wind_dir_deg", "precip_mm_h", "humidity_pct"]


def _epoch_s(ts: pd.Series) -> np.ndarray:
    """Seconds since epoch, independent of the datetime unit (ns/us/s) pandas picked."""
    t = pd.to_datetime(ts, utc=True, errors="coerce")
    return ((t - pd.Timestamp(0, tz="UTC")) / pd.Timedelta(seconds=1)).to_numpy(dtype=float)


def lap_midpoints(laps: pd.DataFrame, race_start: pd.Timestamp | None = None) -> pd.Series:
    start = pd.to_datetime(laps["lap_start_utc"], utc=True, errors="coerce")
    if start.isna().any() and race_start is not None and pd.notna(race_start):
        order = laps.sort_values(["driver", "lap_number"])
        cum = order.groupby("driver")["lap_time_s"].cumsum() - order["lap_time_s"]
        derived = pd.Timestamp(race_start) + pd.to_timedelta(cum.reindex(laps.index), unit="s")
        start = start.fillna(derived)
    return start + pd.to_timedelta(laps["lap_time_s"].fillna(0) / 2, unit="s")


def align_weather(
    laps: pd.DataFrame,
    weather: pd.DataFrame | None,
    *,
    weather_tag: LicenseTag | None,
    race_start: pd.Timestamp | None = None,
    max_gap_hours: float = 1.5,
    solar_coeff: float = 0.025,
) -> pd.DataFrame:
    out = laps.copy()
    for c in OUT_COLS:
        out[c] = np.nan
    if out.empty or weather is None or weather.empty:
        return out
    w = weather.dropna(subset=["time_utc"]).sort_values("time_utc")
    wt = _epoch_s(w["time_utc"])
    t = lap_midpoints(out, race_start)
    lt = _epoch_s(t)
    valid_t = t.notna().to_numpy()

    # distance to nearest observation -> mask far-away laps
    idx = np.clip(np.searchsorted(wt, lt), 0, len(wt) - 1)
    near = np.minimum(np.abs(wt[idx] - lt), np.abs(wt[np.clip(idx - 1, 0, len(wt) - 1)] - lt))
    ok = valid_t & (near <= max_gap_hours * 3600)

    def interp(col: str) -> np.ndarray:
        v = pd.to_numeric(w[col], errors="coerce").to_numpy(float)
        m = np.isfinite(v)
        if m.sum() < 1:
            return np.full(len(out), np.nan)
        r = np.interp(lt, wt[m], v[m])
        return np.where(ok, r, np.nan)

    vals = {c: interp(c) for c in LINEAR}
    if w["wind_speed_ms"].notna().any():
        rad = np.radians(w["wind_dir_deg"].astype(float))
        u = -w["wind_speed_ms"] * np.sin(rad)
        v = -w["wind_speed_ms"] * np.cos(rad)
        tmp = w.assign(_u=u, _v=v)
        w = tmp
        ui, vi = interp("_u"), interp("_v")
        vals["wind_speed_ms"] = np.hypot(ui, vi)
        vals["wind_dir_deg"] = (np.degrees(np.arctan2(-ui, -vi)) + 360) % 360
    else:
        vals["wind_speed_ms"] = vals["wind_dir_deg"] = np.full(len(out), np.nan)

    p = pd.to_numeric(w["precip_mm_h"], errors="coerce").to_numpy(float)
    pidx = np.clip(np.searchsorted(wt, lt, side="left"), 0, len(wt) - 1)
    vals["precip_mm_h"] = np.where(ok, p[pidx], np.nan)

    out["air_temp_c"] = vals["air_temp_c"]
    out["humidity_pct"] = vals["humidity_pct"]
    out["wind_speed_ms"] = vals["wind_speed_ms"]
    out["wind_dir_deg"] = vals["wind_dir_deg"]
    out["precip_mm_h"] = vals["precip_mm_h"]
    proxy = np.where(
        np.isfinite(vals["skin_temp_c"]),
        vals["skin_temp_c"],
        vals["air_temp_c"] + solar_coeff * np.nan_to_num(vals["solar_wm2"], nan=0.0),
    )
    out["track_temp_proxy_c"] = proxy
    if np.isfinite(out["air_temp_c"]).any():
        out = combine_row_tags(out, weather_tag)
    return out
