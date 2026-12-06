"""Stint segmentation.

A new stint starts on a driver's first lap, on the lap after a pit-in, on a
pit-out lap, when the compound changes, when tyre life goes backwards, or when
the source's own stint counter changes. Whatever the source provides, the
output is always a consistent ``stint_id`` / ``stint_lap`` / ``tyre_age_laps``.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

GROUP = ["season", "round", "session", "driver"]


def segment_stints(laps: pd.DataFrame) -> pd.DataFrame:
    if laps.empty:
        out = laps.copy()
        for c in ("stint_id", "stint_lap", "tyre_age_laps"):
            out[c] = pd.Series(dtype="float64")
        return out
    df = laps.sort_values([*GROUP, "lap_number"]).reset_index(drop=True)
    g = df.groupby(GROUP, sort=False)

    first = g.cumcount() == 0
    prev_pit_in = g["pit_in"].shift(1, fill_value=False).astype(bool)
    pit_out = df["pit_out"].astype(bool)

    comp = df["compound"].astype("object")
    prev_comp = g["compound"].shift(1).astype("object")
    comp_change = comp.notna() & prev_comp.notna() & (comp != prev_comp)

    life = pd.to_numeric(df["tyre_life"], errors="coerce")
    prev_life = g["tyre_life"].shift(1)
    life_reset = life.notna() & prev_life.notna() & (life < prev_life)

    src = pd.to_numeric(df["stint"], errors="coerce")
    prev_src = g["stint"].shift(1)
    src_change = src.notna() & prev_src.notna() & (src != prev_src)

    boundary = first | prev_pit_in | pit_out | comp_change | life_reset | src_change
    df["stint_id"] = boundary.astype(int).groupby([df[c] for c in GROUP], sort=False).cumsum().astype(int)
    df["stint_lap"] = df.groupby([*GROUP, "stint_id"], sort=False).cumcount().astype(int) + 1
    df["tyre_age_laps"] = np.where(life.notna(), life, df["stint_lap"]).astype(float)
    return df


def stint_summary(df: pd.DataFrame) -> pd.DataFrame:
    """One row per (driver, stint) for diagnostics."""
    if df.empty:
        return pd.DataFrame(columns=["driver", "stint_id", "compound", "start_lap", "end_lap", "laps", "clean_laps"])
    agg = df.groupby([*GROUP, "stint_id"], sort=False).agg(
        compound=("compound", lambda s: s.dropna().iloc[0] if s.notna().any() else None),
        start_lap=("lap_number", "min"),
        end_lap=("lap_number", "max"),
        laps=("lap_number", "size"),
        clean_laps=("is_clean", "sum") if "is_clean" in df else ("lap_number", "size"),
    )
    return agg.reset_index()
