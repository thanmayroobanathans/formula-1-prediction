"""Phase 25: conformal prediction - ranges and win sets with a coverage guarantee.

A probability like "VER 41%" says nothing about how wrong the engine tends to be.
Conformal prediction turns past mistakes into ranges that are right a chosen share of
the time, with no assumption about the model (only that the future races are like the
past ones, "exchangeable"):

- Finishing-position range. On past races (calibration set) the error is
  |actual position - expected position|. Its ceil((n+1)(1-alpha))-th smallest value, q,
  gives the range [E - q, E + q], which contains the actual result in at least 1 - alpha
  of races. Errors differ at the front and the back, so q is computed per band of
  expected position (Mondrian conformal).
- Win set. Sort a race's drivers by P_win and add them up until the actual winner is
  included; that running total is the race's score. With q the same quantile of past
  scores, the drivers whose running total reaches q form a set that contains the winner
  in at least 1 - alpha of races (adaptive prediction sets).
"""
from __future__ import annotations

import math

import numpy as np
import pandas as pd

BANDS = (0.0, 3.5, 8.5, 14.5, np.inf)     # expected position: podium | points | mid | back


def conformal_quantile(scores: np.ndarray, alpha: float) -> float:
    """The finite-sample-corrected (1 - alpha) quantile of calibration scores."""
    scores = np.sort(np.asarray(scores, float)[~np.isnan(scores)])
    n = len(scores)
    if n == 0:
        return float("inf")
    k = math.ceil((n + 1) * (1 - alpha))
    return float("inf") if k > n else float(scores[k - 1])


def band_of(expected: np.ndarray) -> np.ndarray:
    return np.searchsorted(np.asarray(BANDS[1:-1]), np.asarray(expected, float), side="right")


def fit_position_intervals(history: pd.DataFrame, alpha: float = 0.1) -> dict[int, float]:
    """q per expected-position band from past predictions with labels (ExpectedPosition,
    Finish; non-finishers are skipped: the range is for classified finishers)."""
    h = history.dropna(subset=["ExpectedPosition", "Finish"])
    err = (h["Finish"] - h["ExpectedPosition"]).abs().to_numpy(float)
    bands = band_of(h["ExpectedPosition"].to_numpy(float))
    return {b: conformal_quantile(err[bands == b], alpha) for b in range(len(BANDS) - 1)}


def position_intervals(pred: pd.DataFrame, q: dict[int, float]) -> pd.DataFrame:
    """Adds PosLow / PosHigh to a prediction table (clipped to 1..field size)."""
    out = pred.copy()
    n = len(out)
    expected = out["ExpectedPosition"].to_numpy(float)
    width = np.array([q.get(int(b), np.inf) for b in band_of(expected)])
    out["PosLow"] = np.clip(np.floor(expected - width), 1, n)
    out["PosHigh"] = np.clip(np.ceil(expected + width), 1, n)
    return out


def winner_scores(history: pd.DataFrame) -> np.ndarray:
    """Per past race: total P_win of drivers ranked at or above the actual winner."""
    scores = []
    for _, race in history.groupby("RaceId"):
        if not (race["Finish"] == 1).any():
            continue
        r = race.sort_values("P_win", ascending=False)
        cum = r["P_win"].cumsum().to_numpy(float)
        scores.append(cum[int(np.flatnonzero(r["Finish"].to_numpy(float) == 1)[0])])
    return np.asarray(scores, float)


def win_set(pred: pd.DataFrame, q: float) -> list[str]:
    """Drivers (best first) whose running P_win total first reaches q."""
    r = pred.sort_values("P_win", ascending=False)
    cum = r["P_win"].cumsum().to_numpy(float)
    k = int(np.searchsorted(cum, min(q, cum[-1]) - 1e-12, side="left")) + 1
    return r["Driver"].astype(str).tolist()[: max(k, 1)]


def coverage(history: pd.DataFrame, alpha: float = 0.1,
             calibration_share: float = 0.5) -> dict[str, float]:
    """Honest check: calibrate on the earlier races, measure coverage on the later ones."""
    ids = history.groupby("RaceId")["RaceId"].first().to_numpy()
    cut = max(int(len(ids) * calibration_share), 1)
    calib = history[history["RaceId"].isin(ids[:cut])]
    test = history[history["RaceId"].isin(ids[cut:])]
    q_pos, q_win = fit_position_intervals(calib, alpha), conformal_quantile(
        winner_scores(calib), alpha)
    hits, sizes, pos_hits, pos_n = 0, [], 0, 0
    for _, race in test.groupby("RaceId"):
        if (race["Finish"] == 1).any():
            chosen = win_set(race, q_win)
            sizes.append(len(chosen))
            hits += race.loc[race["Finish"] == 1, "Driver"].astype(str).iloc[0] in chosen
        iv = position_intervals(race, q_pos).dropna(subset=["Finish"])
        pos_n += len(iv)
        pos_hits += int(((iv["Finish"] >= iv["PosLow"]) & (iv["Finish"] <= iv["PosHigh"])).sum())
    races = max(len(sizes), 1)
    return {"win_set_coverage": hits / races, "mean_win_set_size": float(np.mean(sizes or [0])),
            "position_coverage": pos_hits / max(pos_n, 1), "target": 1 - alpha,
            "test_races": float(len(sizes))}
