"""U1: ONE model for every moment (before the weekend, after practice, after qualifying).

Why: B0 (the grid) wins after qualifying because the finishing position depends on the
slot in a very non-linear way (pole is worth far more than P2 over P3), while B1/M1
only had `grid` as one straight-line feature. M1 knows pace; B0 knows slots. U1 learns
both in one Plackett-Luce likelihood:

    score_i = features_i . w            (every moment feature + M1's car/driver strength)
            + slot_effect[slot_i]       (one free effect per slot, smoothed)

The slot is the order we believe in at that moment (as in B0): recent form before the
weekend, practice long-run pace after practice, the grid after qualifying. Slot effects
are penalised on their second differences (a smooth curve, but pole can still stand out)
plus a small ridge. Then the stagewise wrapper gives P1 | P2-3 | P4-10 | P11+ their own
sharpness, fitted out of fold. DNFs: logistic regression, as in M1.

Phase 18 options (all off = Phase 17 U1):
- decay: half-life in years; older races count less in the likelihood (cars change).
- archetype: car and driver strength interact with the circuit type (street, high
  downforce, high speed): a car can be quick at Monaco and slow at Monza.
- overtake: a second slot curve scaled by how many places cars usually gain or lose at
  this circuit (standardised `circuit_places_moved`): the grid matters more where
  overtaking is hard.
Phase 18b (from the comeback replays, e.g. Sao Paulo 2024: VER 35% before qualifying,
2% from P17, in the rain):
- pace_grid: car and driver strength x grid position (0 = pole, 1 = last) and x places
  moved at the circuit: a much faster car loses less from a bad slot, more so where
  cars pass easily. The slot curve alone treats a Red Bull and a Haas from P17 alike.
- wet: a separate sharpness for races with rain forecast (>= WET_MM) or a wet
  qualifying, fitted on the training races: wet races are more random.

Everything is fitted on rows dated before the race (the backtest's leakage checks apply).
"""
from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
from scipy import optimize

from .._optional import require
from ..strength_features import STRENGTH_FEATURES, StrengthFeatures
from .base import (
    N_SIMS, RaceScores, design_matrix, features_of, finish_tensor, fit_binary, fit_scale,
    moment_of, standardise,
)
from .grid import slots
from .strength_model import StrengthModel

MAX_SLOT = 22
SLOT_RIDGE = 1e-3
ARCHETYPES = ["circuit_street", "circuit_high_downforce", "circuit_high_speed"]
ARCHETYPE_FEATURES = [f"{s}_x_{c}" for s in ("car_mean", "skill_mean") for c in ARCHETYPES]
OVERTAKE = "circuit_places_moved"
PACE_GRID_FEATURES = ["car_mean_x_slot", "skill_mean_x_slot", "car_mean_x_slot_x_moved"]
WET_MM = 1.0                  # forecast rain (mm) from which a race counts as wet
WET_MIN_RACES = 3             # fewer wet training races: no separate wet sharpness
WET_BOUNDS = (0.25, 1.5)


def wet_races(rows: pd.DataFrame, moment: str) -> set[Any]:
    """RaceIds forecast wet (rain_forecast_mm >= WET_MM) or with a wet qualifying (rows of
    the quali moment only: the flag exists then). Information available at the moment."""
    flag = pd.Series(False, index=rows.index)
    if "rain_forecast_mm" in rows:
        flag |= rows["rain_forecast_mm"].fillna(0.0).astype(float) >= WET_MM
    if "wet_quali" in rows and moment == "quali":
        flag |= rows["wet_quali"].fillna(0.0).astype(float) > 0
    return set(rows.loc[flag, "RaceId"].unique())


def pl_race_loglik_and_grad(u: np.ndarray, mask: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Per-race Plackett-Luce log-likelihoods (shape: races) and d(loglik_r)/du.

    log of "everyone still left" is a reverse cumulative log-sum-exp, so it stays finite
    however far apart the scores are (exp(u - max) would underflow to 0 for the back
    markers and give log 0 = -inf). Padded places contribute 0.
    """
    if mask.size == 0:
        return np.zeros(0), np.zeros_like(u)
    u = np.where(mask, u, -np.inf)
    with np.errstate(invalid="ignore"):
        log_left = np.flip(np.logaddexp.accumulate(np.flip(u, axis=1), axis=1), axis=1)
    safe_left = np.where(mask, log_left, 0.0)
    per_race = np.sum(np.where(mask, u - safe_left, 0.0), axis=1)
    # d/du_k = 1 - sum_{j <= k} P(k picked at place j) = 1 - sum_{j<=k} exp(u_k - L_j)
    n = u.shape[1]
    earlier = np.tril(np.ones((n, n), dtype=bool))            # [k, j]: j <= k
    with np.errstate(invalid="ignore", over="ignore"):
        expo = np.exp(np.where(mask[:, :, None] & mask[:, None, :] & earlier[None],
                               u[:, :, None] - safe_left[:, None, :], -np.inf))
    grad = np.where(mask, 1.0 - expo.sum(axis=2), 0.0)
    return per_race, grad


def race_weights(races: np.ndarray, finish: np.ndarray, dates: np.ndarray,
                 half_life_years: float | None) -> np.ndarray:
    """One weight per race in finish_tensor's order: 0.5 ** (age / half-life), newest = 1."""
    races, finish = np.asarray(races), np.asarray(finish, float)
    kept, when = [], []
    stamps = pd.to_datetime(pd.Series(dates)).to_numpy()
    for race in np.unique(races):
        idx = np.flatnonzero((races == race) & ~np.isnan(finish))
        if len(idx) >= 2:
            kept.append(race)
            when.append(stamps[idx[0]])
    if not kept:
        return np.zeros(0)
    if half_life_years is None:
        return np.ones(len(kept))
    age = (max(when) - np.array(when)) / np.timedelta64(1, "D") / 365.25
    return np.power(0.5, age / half_life_years)


def fit_penalised_plackett_luce(x: np.ndarray, races: np.ndarray, finish: np.ndarray,
                                penalty: np.ndarray,
                                weights: np.ndarray | None = None) -> np.ndarray:
    """Coefficients maximising sum_r w_r * PL loglik_r - 0.5 * c' P c (finishers only)."""
    tensor, mask = finish_tensor(x, races, finish)
    size = x.shape[1]
    if not mask.any():
        return np.zeros(size)
    w = np.ones(len(mask)) if weights is None else np.asarray(weights, float)
    if len(w) != len(mask):
        raise ValueError("One weight per race (in finish_tensor order) is needed.")

    def loss(c: np.ndarray) -> tuple[float, np.ndarray]:
        per_race, grad_u = pl_race_loglik_and_grad(tensor @ c, mask)
        grad_c = np.einsum("rn,rnd->d", grad_u * w[:, None], tensor)
        pc = penalty @ c
        return -float(w @ per_race) + 0.5 * float(c @ pc), -grad_c + pc

    result = optimize.minimize(loss, np.zeros(size), jac=True, method="L-BFGS-B")
    return np.asarray(result.x, float)


def slot_penalty(n_slots: int, smooth: float, ridge: float = SLOT_RIDGE) -> np.ndarray:
    """smooth * D2'D2 + ridge * I: neighbouring slots have similar effects."""
    d2 = np.diff(np.eye(n_slots), n=2, axis=0)
    return smooth * d2.T @ d2 + ridge * np.eye(n_slots)


class UnifiedModel(StrengthModel):
    """The U1 score model (wrap it in StagewiseModel for the stage sharpness)."""

    def __init__(self, l2: float = 1.0, smooth: float = 10.0, max_slot: int = MAX_SLOT,
                 dnf_c: float = 0.5, n_sims: int = N_SIMS, seed: int = 0,
                 maxiter: int = 60, decay: float | None = None, archetype: bool = False,
                 overtake: bool = False, pace_grid: bool = False, wet: bool = False) -> None:
        super().__init__(pure=False, l2=l2, dnf_c=dnf_c, n_sims=n_sims, seed=seed,
                         maxiter=maxiter)
        self.name = "U1 unified base"
        self.smooth = smooth
        self.max_slot = max_slot
        self.decay = decay
        self.archetype = archetype
        self.overtake = overtake
        self.pace_grid = pace_grid
        self.wet = wet

    def params(self) -> dict[str, Any]:
        out = super().params()
        out.update({"smooth": self.smooth, "max_slot": self.max_slot, "decay": self.decay,
                    "archetype": self.archetype, "overtake": self.overtake,
                    "pace_grid": self.pace_grid, "wet": self.wet})
        return out

    def fit(self, train: pd.DataFrame) -> UnifiedModel:
        preprocessing = require("sklearn.preprocessing", "U1 UnifiedModel")
        linear = require("sklearn.linear_model", "U1 UnifiedModel")
        self.moment_ = moment_of(train)
        self.strength_ = StrengthFeatures(self.fixed_params, self.maxiter)
        rows = self.strength_.fit(train)
        moved = rows[OVERTAKE].to_numpy(float) if OVERTAKE in rows else np.zeros(len(rows))
        self.moved_mean_ = float(np.nanmean(moved)) if len(moved) else 0.0
        self.moved_sd_ = float(np.nanstd(moved)) or 1.0
        rows = self._with_interactions(rows)
        self.params_, self.filter_ = self.strength_.params_, self.strength_.filter_
        self.features_ = (features_of(train) + STRENGTH_FEATURES
                          + (ARCHETYPE_FEATURES if self.archetype else [])
                          + (PACE_GRID_FEATURES if self.pace_grid else []))
        raw = design_matrix(rows, self.features_)
        self.scaler_ = preprocessing.StandardScaler().fit(raw)
        z = standardise(self.scaler_, raw)
        slots_x = self._slot_columns(rows)
        x = np.hstack([z, slots_x])
        d, k = z.shape[1], self.max_slot
        penalty = np.zeros((x.shape[1], x.shape[1]))
        penalty[:d, :d] = self.l2 * np.eye(d)
        penalty[d:d + k, d:d + k] = slot_penalty(k, self.smooth)
        if self.overtake:
            penalty[d + k:, d + k:] = slot_penalty(k, self.smooth) + self.l2 * np.eye(k)
        races, finish = rows["RaceId"].to_numpy(), rows["Finish"].to_numpy(float)
        weights = race_weights(races, finish, rows["Date"].to_numpy(), self.decay)
        coef = fit_penalised_plackett_luce(x, races, finish, penalty, weights)
        self.weights_, self.slot_effects_ = coef[:d], coef[d:d + k]
        self.overtake_effects_ = coef[d + k:] if self.overtake else np.zeros(k)
        self.scale_ = 1.0
        self.wet_scale_ = self._fit_wet_scale(x @ coef, rows, races, finish) if self.wet else 1.0
        dnf_model = linear.LogisticRegression(C=self.dnf_c, max_iter=2000)
        self.dnf_ = fit_binary(dnf_model, z, rows["DNF"].to_numpy())
        return self

    def race_scores(self, race: pd.DataFrame) -> RaceScores:
        if moment_of(race) != self.moment_:
            raise ValueError(f"{self.name} was fitted on '{self.moment_}' rows.")
        rows = self._with_interactions(self.strength_features(race))
        z = standardise(self.scaler_, design_matrix(rows, self.features_))
        coef = np.concatenate([self.slot_effects_] + ([self.overtake_effects_]
                                                      if self.overtake else []))
        scores = z @ self.weights_ + self._slot_columns(rows) @ coef
        if not np.all(np.isfinite(scores)):
            raise FloatingPointError(f"{self.name}: non-finite score for race "
                                     f"{race['RaceId'].iloc[0]}.")
        p_dnf = self.dnf_.predict_proba(z)[:, 1]
        scale = self.wet_scale_ if self.wet and wet_races(rows, self.moment_) else 1.0
        return RaceScores(scores, self._score_sd(rows), p_dnf, scale)

    def slot_curve(self) -> pd.Series:
        """The fitted effect of each slot (higher = better), for reading the model."""
        return pd.Series(self.slot_effects_, index=range(1, self.max_slot + 1), name="effect")

    def _fit_wet_scale(self, scores: np.ndarray, rows: pd.DataFrame, races: np.ndarray,
                       finish: np.ndarray) -> float:
        """Sharpness of wet races relative to dry ones (both in-sample, so the ratio is
        fair); 1.0 with too few wet training races."""
        wet = np.isin(races, list(wet_races(rows, self.moment_)))
        if len(np.unique(races[wet])) < WET_MIN_RACES or wet.all():
            return 1.0
        beta_wet = fit_scale(scores[wet], races[wet], finish[wet])
        beta_dry = fit_scale(scores[~wet], races[~wet], finish[~wet])
        return float(np.clip(beta_wet / beta_dry, *WET_BOUNDS)) if beta_dry > 0 else 1.0

    def _with_interactions(self, rows: pd.DataFrame) -> pd.DataFrame:
        """Add strength x circuit-type and strength x grid-position columns."""
        if not (self.archetype or self.pace_grid):
            return rows
        rows = rows.copy()
        if self.archetype:
            for strength in ("car_mean", "skill_mean"):
                for flag in ARCHETYPES:
                    circuit = rows[flag] if flag in rows else 0.0
                    rows[f"{strength}_x_{flag}"] = rows[strength] * circuit
        if self.pace_grid:
            slot = slots(rows, self.moment_).astype(float)
            size = rows.groupby("RaceId")["DriverId"].transform("size").to_numpy(float)
            position = (slot - 1) / np.maximum(size - 1, 1)       # 0 = pole, 1 = last
            moved = rows[OVERTAKE].to_numpy(float) if OVERTAKE in rows else np.zeros(len(rows))
            moved_z = np.nan_to_num((moved - self.moved_mean_) / self.moved_sd_)
            rows["car_mean_x_slot"] = rows["car_mean"].to_numpy(float) * position
            rows["skill_mean_x_slot"] = rows["skill_mean"].to_numpy(float) * position
            rows["car_mean_x_slot_x_moved"] = rows["car_mean_x_slot"] * moved_z
        return rows

    def _slot_columns(self, rows: pd.DataFrame) -> np.ndarray:
        """One-hot slot, plus (overtake) one-hot slot x standardised places moved."""
        onehot = self._onehot(rows)
        if not self.overtake:
            return onehot
        moved = rows[OVERTAKE].to_numpy(float) if OVERTAKE in rows else np.zeros(len(rows))
        scaled = np.nan_to_num((moved - self.moved_mean_) / self.moved_sd_)
        return np.hstack([onehot, onehot * scaled[:, None]])

    def _onehot(self, rows: pd.DataFrame) -> np.ndarray:
        slot = np.minimum(slots(rows, self.moment_), self.max_slot) - 1
        out = np.zeros((len(rows), self.max_slot))
        out[np.arange(len(rows)), slot] = 1.0
        return out


def unified_model(l2: float = 1.0, smooth: float = 10.0, monotone: bool = False,
                  max_slot: int = MAX_SLOT, n_sims: int = N_SIMS, decay: float | None = None,
                  archetype: bool = False, overtake: bool = False, pace_grid: bool = False,
                  wet: bool = False, name: str = "U1 unified") -> Any:
    """U1 as used everywhere: UnifiedModel + stagewise sharpness (one model, all moments)."""
    from .stagewise import StagewiseModel

    def base() -> UnifiedModel:
        return UnifiedModel(l2=l2, smooth=smooth, max_slot=max_slot, n_sims=n_sims,
                            decay=decay, archetype=archetype, overtake=overtake,
                            pace_grid=pace_grid, wet=wet)

    return StagewiseModel(base, name, monotone=monotone, n_sims=n_sims)
