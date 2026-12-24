"""Phase 31: real-world driver availability (injury, illness, ban, substitute).

The models only know results; they cannot know that a driver broke his wrist on Tuesday.
`data/driver_status.csv` is where that news goes, one line per piece of news:

    driver_id,valid_from,valid_to,status,p_out,substitute_id,substitute_name,note,source
    sainz,2024-03-08,2024-03-10,out,1.0,bearman,Oliver Bearman,appendicitis,https://...

- status "out": he will not race (p_out = 1). If substitute_id is given the substitute
  takes his car (as a rookie: no driver history, the team's car features kept).
- status "doubt": he may not race, with probability p_out. The prediction is a mixture:
  (1 - p_out) x "he races" + p_out x "the substitute races".
- status "fit": cleared to race; overrides an earlier line (the latest line wins).
Only live predictions (races not run yet) use the file; backtests never do, because the
news was not in the data then either.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from .models.base import POSITION_PREFIX

STATUS_PATH = Path(__file__).resolve().parents[2] / "data" / "driver_status.csv"
STATUS_COLUMNS = ["driver_id", "valid_from", "valid_to", "status", "p_out", "substitute_id",
                  "substitute_name", "note", "source"]
STATUSES = ("out", "doubt", "fit")
# Driver-history features a substitute does not have (he starts as a rookie).
ROOKIE_VALUES = {"experience": 0.0, "driver_points_5": 0.0, "champ_points_before": 0.0,
                 "driver_dnf_rate_10": 0.1, "driver_avg_finish_circuit": 0.0}


@dataclass(frozen=True)
class Scenario:
    """One possible line-up and its probability."""

    weight: float
    rows: pd.DataFrame
    note: str


def load_status(path: Path | str = STATUS_PATH) -> pd.DataFrame:
    """The status file (empty table if it does not exist)."""
    path = Path(path)
    if not path.exists():
        return pd.DataFrame(columns=STATUS_COLUMNS)
    table = pd.read_csv(path, dtype=str).fillna("")
    missing = [c for c in STATUS_COLUMNS if c not in table.columns]
    if missing:
        raise ValueError(f"{path} is missing columns {missing}.")
    bad = sorted(set(table["status"]) - set(STATUSES))
    if bad:
        raise ValueError(f"Unknown status {bad}; use one of {STATUSES}.")
    return table


def active_status(table: pd.DataFrame, date: pd.Timestamp) -> pd.DataFrame:
    """The latest line per driver whose validity window contains the race date."""
    if table.empty:
        return table
    t = table.copy()
    start = pd.to_datetime(t["valid_from"].replace("", None))
    end = pd.to_datetime(t["valid_to"].replace("", None))
    day = pd.Timestamp(date).normalize()
    live = (start.isna() | (start <= day)) & (end.isna() | (end >= day))
    t = t[live.to_numpy()]
    return t.groupby("driver_id", sort=False).tail(1)


def substitute_row(row: pd.Series, sub_id: str, sub_name: str) -> pd.Series:
    """The absent driver's row, turned into his substitute (rookie history)."""
    new = row.copy()
    new["DriverId"], new["Driver"] = sub_id, sub_name or sub_id
    for col, value in ROOKIE_VALUES.items():
        if col in new.index:
            new[col] = value
    if "driver_avg_finish_5" in new.index:
        new["driver_avg_finish_5"] = np.nan
    return new


def scenarios(race: pd.DataFrame, status: pd.DataFrame) -> list[Scenario]:
    """Line-ups with probabilities (one scenario, weight 1, if nobody is affected)."""
    out = [Scenario(1.0, race.reset_index(drop=True), "as entered")]
    for _, s in status.iterrows():
        if s["status"] == "fit" or s["driver_id"] not in set(race["DriverId"].astype(str)):
            continue
        p_out = 1.0 if s["status"] == "out" else float(s["p_out"] or 0.5)
        p_out = float(np.clip(p_out, 0.0, 1.0))
        new: list[Scenario] = []
        for sc in out:
            rows = sc.rows
            hit = rows["DriverId"].astype(str) == s["driver_id"]
            replaced = rows[~hit]
            if s["substitute_id"]:
                sub = substitute_row(rows[hit].iloc[0], s["substitute_id"], s["substitute_name"])
                replaced = pd.concat([replaced, sub.to_frame().T], ignore_index=True)
                replaced = replaced.astype(rows.dtypes.to_dict(), errors="ignore")
            note = f"{s['driver_id']} out" + (f", {s['substitute_id']} in" if s["substitute_id"]
                                               else "")
            if p_out < 1.0:
                new.append(Scenario(sc.weight * (1 - p_out), sc.rows, sc.note))
            if p_out > 0.0:
                new.append(Scenario(sc.weight * p_out, replaced.reset_index(drop=True),
                                    note if sc.note == "as entered" else f"{sc.note}; {note}"))
        out = new
    return out


def mix(preds: list[pd.DataFrame], weights: list[float]) -> pd.DataFrame:
    """Mixture of prediction tables over line-ups (a driver absent from a line-up has
    probability 0 there). Every probability column stays consistent."""
    drivers = pd.concat([p[["RaceId", "DriverId", "Driver"]] for p in preds]).drop_duplicates(
        "DriverId").reset_index(drop=True)
    n_pos = max(sum(c.startswith(POSITION_PREFIX) for c in p.columns) for p in preds)
    pos_cols = [f"{POSITION_PREFIX}{k}" for k in range(1, n_pos + 1)]
    prob_cols = ["P_win", "P_podium", "P_points", "P_dnf", *pos_cols]
    total = np.zeros((len(drivers), len(prob_cols)))
    exp_sum = np.zeros(len(drivers))
    present = np.zeros(len(drivers))
    for w, p in zip(weights, preds):
        aligned = p.set_index("DriverId").reindex(drivers["DriverId"])
        here = aligned["P_win"].notna().to_numpy()
        vals = aligned.reindex(columns=prob_cols).to_numpy(float)
        total += w * np.nan_to_num(vals)
        exp_sum += w * np.nan_to_num(aligned["ExpectedPosition"].to_numpy(float))
        present += w * here
    out = drivers.copy()
    out[prob_cols] = total
    out["P_dnf"] = np.where(present > 0, total[:, 3] / np.maximum(present, 1e-12), 0.0)
    out["ExpectedPosition"] = np.where(present > 0, exp_sum / np.maximum(present, 1e-12),
                                       np.nan)
    out["P_race"] = present          # probability that this driver takes the start
    return out[["RaceId", "DriverId", "Driver", "P_win", "P_podium", "P_points", "P_dnf",
                "ExpectedPosition", "P_race", *pos_cols]]
