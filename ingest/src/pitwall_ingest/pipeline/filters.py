"""Lap outlier filtering: SC / VSC / red flag, pit in/out, lap 1, restarts, slow/fast outliers.

FastF1-style ``track_status`` strings list every status seen during the lap:
``1`` green, ``2`` yellow, ``4`` safety car, ``5`` red, ``6`` VSC deployed,
``7`` VSC ending. Sources without track status (e.g. Jolpica) get neutralised
laps inferred from the whole field slowing down together.

Each lap gets boolean flag columns plus ``is_clean`` and the first matching
``exclusion_reason`` (order below), so diagnostics can count why laps went.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

SESSION = ["season", "round", "session"]

REASON_ORDER = (
    "missing_time",
    "deleted",
    "lap1",
    "pit_in",
    "pit_out",
    "red_flag",
    "safety_car",
    "vsc",
    "neutralized_inferred",
    "sc_restart",
    "inaccurate",
    "fast_outlier",
    "slow_outlier",
)


@dataclass(frozen=True)
class CleaningConfig:
    exclude_lap1: bool = True
    slow_lap_factor: float = 1.07  # vs the driver's stint median
    session_slow_factor: float = 1.12  # hard cap vs session median of candidates
    neutralized_factor: float = 1.15  # field median vs session reference
    neutral_field_share: float = 0.3  # share of cars flagged for a lap to count as neutralised
    sc_restart_buffer_laps: int = 1
    min_stint_laps: int = 3
    exclude_inaccurate: bool = True

    @classmethod
    def from_dict(cls, d: dict) -> "CleaningConfig":
        fields = cls.__dataclass_fields__  # type: ignore[attr-defined]
        return cls(**{k: v for k, v in d.items() if k in fields})


def _has(status: pd.Series, code: str) -> pd.Series:
    return status.fillna("").astype(str).str.contains(code, regex=False)


def flag_track_status(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    ts = out["track_status"]
    out["flag_sc"] = _has(ts, "4")
    out["flag_vsc"] = _has(ts, "6") | _has(ts, "7")
    out["flag_red"] = _has(ts, "5")
    out["flag_yellow"] = _has(ts, "2")
    return out


def infer_neutralized(df: pd.DataFrame, factor: float) -> pd.Series:
    """Laps where the whole field was slow; only for rows without track status."""
    res = pd.Series(False, index=df.index)
    no_status = df["track_status"].isna()
    if not no_status.any():
        return res
    for _, sess in df[no_status].groupby(SESSION):
        lap_med = sess.groupby("lap_number")["lap_time_s"].median()
        ref = lap_med[lap_med.index > 1].median()
        if not np.isfinite(ref):
            continue
        slow = set(lap_med[(lap_med > factor * ref) & (lap_med.index > 1)].index)
        res.loc[sess.index] = sess["lap_number"].isin(slow)
    return res


def _restart_laps(df: pd.DataFrame, neutral: pd.Series, share: float, buffer: int) -> pd.Series:
    res = pd.Series(False, index=df.index)
    if buffer <= 0:
        return res
    for _, sess in df.groupby(SESSION):
        frac = neutral.loc[sess.index].groupby(sess["lap_number"]).mean()
        nlaps = set(frac[frac >= share].index)
        restart = set()
        for lap in nlaps:
            for k in range(1, buffer + 1):
                if lap + k not in nlaps:
                    restart.add(lap + k)
        res.loc[sess.index] = sess["lap_number"].isin(restart)
    return res


def clean_laps(df: pd.DataFrame, cfg: CleaningConfig = CleaningConfig()) -> pd.DataFrame:
    """Requires stint columns (run ``segment_stints`` first)."""
    if df.empty:
        out = df.copy()
        out["is_clean"] = pd.Series(dtype=bool)
        out["exclusion_reason"] = pd.Series(dtype=object)
        return out
    out = flag_track_status(df)
    lt = pd.to_numeric(out["lap_time_s"], errors="coerce")

    flags: dict[str, pd.Series] = {}
    flags["missing_time"] = lt.isna()
    flags["deleted"] = out["deleted"].fillna(False).astype(bool)
    flags["lap1"] = (out["lap_number"] == 1) & cfg.exclude_lap1 & (out["session"].isin(["R", "S"]))
    flags["pit_in"] = out["pit_in"].astype(bool)
    flags["pit_out"] = out["pit_out"].astype(bool)
    flags["red_flag"] = out["flag_red"]
    flags["safety_car"] = out["flag_sc"]
    flags["vsc"] = out["flag_vsc"]
    flags["neutralized_inferred"] = infer_neutralized(out, cfg.neutralized_factor)
    neutral_any = flags["safety_car"] | flags["vsc"] | flags["red_flag"] | flags["neutralized_inferred"]
    flags["sc_restart"] = _restart_laps(out, neutral_any, cfg.neutral_field_share, cfg.sc_restart_buffer_laps)
    flags["inaccurate"] = (~out["is_accurate"].fillna(True).astype(bool)) & cfg.exclude_inaccurate

    # statistical outliers among laps that survived the structural filters
    cand = ~pd.concat(flags.values(), axis=1).any(axis=1)
    stint_med = lt.where(cand).groupby([out[c] for c in (*SESSION, "driver", "stint_id")]).transform("median")
    sess_med = lt.where(cand).groupby([out[c] for c in SESSION]).transform("median")
    sess_p05 = lt.where(cand).groupby([out[c] for c in SESSION]).transform(lambda s: s.quantile(0.05))
    flags["slow_outlier"] = cand & ((lt > cfg.slow_lap_factor * stint_med) | (lt > cfg.session_slow_factor * sess_med))
    flags["fast_outlier"] = cand & (lt < 0.97 * sess_p05)

    reason = pd.Series(None, index=out.index, dtype=object)
    for name in reversed(REASON_ORDER):  # earliest in REASON_ORDER wins
        reason = reason.mask(flags[name], name)
    for name in REASON_ORDER:
        out[f"x_{name}"] = flags[name].astype(bool)
    out["is_clean"] = reason.isna()
    out["exclusion_reason"] = reason

    # stints too short to say anything about pace stay flagged but are kept
    clean_per_stint = out.groupby([*SESSION, "driver", "stint_id"])["is_clean"].transform("sum")
    out["short_stint"] = clean_per_stint < cfg.min_stint_laps
    return out


def exclusion_counts(df: pd.DataFrame) -> dict[str, int]:
    if df.empty:
        return {}
    c = df["exclusion_reason"].fillna("clean").value_counts()
    return {str(k): int(v) for k, v in c.items()}
