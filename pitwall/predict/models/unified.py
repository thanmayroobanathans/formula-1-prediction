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
    N_SIMS, RaceScores, design_matrix, features_of, finish_tensor, fit_binary, moment_of,
    pl_loglik_and_grad, standardise,
)
from .grid import slots
from .strength_model import StrengthModel

MAX_SLOT = 22
SLOT_RIDGE = 1e-3


def fit_penalised_plackett_luce(x: np.ndarray, races: np.ndarray, finish: np.ndarray,
                                penalty: np.ndarray) -> np.ndarray:
    """Coefficients maximising PL log-likelihood - 0.5 * c' P c (finishers only)."""
    tensor, mask = finish_tensor(x, races, finish)
    size = x.shape[1]
    if not mask.any():
        return np.zeros(size)

    def loss(c: np.ndarray) -> tuple[float, np.ndarray]:
        loglik, grad_u = pl_loglik_and_grad(tensor @ c, mask)
        grad_c = np.einsum("rn,rnd->d", grad_u, tensor)
        pc = penalty @ c
        return -loglik + 0.5 * float(c @ pc), -grad_c + pc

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
                 maxiter: int = 60) -> None:
        super().__init__(pure=False, l2=l2, dnf_c=dnf_c, n_sims=n_sims, seed=seed,
                         maxiter=maxiter)
        self.name = "U1 unified base"
        self.smooth = smooth
        self.max_slot = max_slot

    def params(self) -> dict[str, Any]:
        out = super().params()
        out.update({"smooth": self.smooth, "max_slot": self.max_slot})
        return out

    def fit(self, train: pd.DataFrame) -> UnifiedModel:
        preprocessing = require("sklearn.preprocessing", "U1 UnifiedModel")
        linear = require("sklearn.linear_model", "U1 UnifiedModel")
        self.moment_ = moment_of(train)
        self.strength_ = StrengthFeatures(self.fixed_params, self.maxiter)
        rows = self.strength_.fit(train)
        self.params_, self.filter_ = self.strength_.params_, self.strength_.filter_
        self.features_ = features_of(train) + STRENGTH_FEATURES
        raw = design_matrix(rows, self.features_)
        self.scaler_ = preprocessing.StandardScaler().fit(raw)
        z = standardise(self.scaler_, raw)
        x = np.hstack([z, self._onehot(rows)])
        d = z.shape[1]
        penalty = np.zeros((x.shape[1], x.shape[1]))
        penalty[:d, :d] = self.l2 * np.eye(d)
        penalty[d:, d:] = slot_penalty(self.max_slot, self.smooth)
        coef = fit_penalised_plackett_luce(x, rows["RaceId"].to_numpy(),
                                           rows["Finish"].to_numpy(float), penalty)
        self.weights_, self.slot_effects_ = coef[:d], coef[d:]
        self.scale_ = 1.0
        dnf_model = linear.LogisticRegression(C=self.dnf_c, max_iter=2000)
        self.dnf_ = fit_binary(dnf_model, z, rows["DNF"].to_numpy())
        return self

    def race_scores(self, race: pd.DataFrame) -> RaceScores:
        if moment_of(race) != self.moment_:
            raise ValueError(f"{self.name} was fitted on '{self.moment_}' rows.")
        rows = self.strength_features(race)
        z = standardise(self.scaler_, design_matrix(rows, self.features_))
        scores = z @ self.weights_ + self._onehot(rows) @ self.slot_effects_
        p_dnf = self.dnf_.predict_proba(z)[:, 1]
        return RaceScores(scores, self._score_sd(rows), p_dnf, 1.0)

    def slot_curve(self) -> pd.Series:
        """The fitted effect of each slot (higher = better), for reading the model."""
        return pd.Series(self.slot_effects_, index=range(1, self.max_slot + 1), name="effect")

    def _onehot(self, rows: pd.DataFrame) -> np.ndarray:
        slot = np.minimum(slots(rows, self.moment_), self.max_slot) - 1
        out = np.zeros((len(rows), self.max_slot))
        out[np.arange(len(rows)), slot] = 1.0
        return out


def unified_model(l2: float = 1.0, smooth: float = 10.0, monotone: bool = False,
                  max_slot: int = MAX_SLOT, n_sims: int = N_SIMS) -> Any:
    """U1 as used everywhere: UnifiedModel + stagewise sharpness, named 'U1 unified'."""
    from .stagewise import StagewiseModel

    return StagewiseModel(lambda: UnifiedModel(l2=l2, smooth=smooth, max_slot=max_slot,
                                               n_sims=n_sims),
                          "U1 unified", monotone=monotone, n_sims=n_sims)
