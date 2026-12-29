"""Phase 23 - T1: Thurstonian race noise with team-mate correlation.

Plackett-Luce adds independent Gumbel noise to every driver's score. But team-mates
share a car: a bad strategy call, a wrong set-up or a car failing in the heat hits both.
Here the race-day noise is Gaussian (Thurstone's model) and split in two: a part shared
by the two cars of a team (share rho of the variance) and a personal part. sigma (the
total noise size) and rho are chosen on the last `holdout` share of the training races
(the base model is fitted on the rest), by the win + podium log likelihood of those
races; then the base model is refitted on everything.
"""
from __future__ import annotations

from collections.abc import Callable
from typing import Any

import numpy as np
import pandas as pd

from .base import N_SIMS, SMOOTHING, PODIUM, RaceScores, prediction_frame
from .logistic import LogisticModel

GUMBEL_SD = float(np.pi / np.sqrt(6.0))   # the noise size Plackett-Luce implies
SIGMAS = (0.8, GUMBEL_SD, 1.6)
RHOS = (0.0, 0.25, 0.5)
FINE_SIGMAS = (0.6, 0.8, 1.0, GUMBEL_SD, 1.45, 1.6, 1.9)   # cross-target round 7
FINE_RHOS = (0.0, 0.15, 0.3, 0.45, 0.6)


def simulate_positions_thurstone(scores: np.ndarray, p_dnf: np.ndarray, n_sims: int,
                                 rng: np.random.Generator, sigma: float, rho: float,
                                 teams: np.ndarray,
                                 score_sd: np.ndarray | None = None) -> np.ndarray:
    """matrix[i, k] = P(driver i finishes k+1) with correlated Gaussian race noise."""
    n = len(scores)
    codes = np.unique(np.asarray(teams).astype(str), return_inverse=True)[1]
    shared = rng.standard_normal((n_sims, int(codes.max()) + 1))[:, codes]
    own = rng.standard_normal((n_sims, n))
    keys = np.asarray(scores, float)[None, :] + sigma * (
        np.sqrt(rho) * shared + np.sqrt(1.0 - rho) * own)
    if score_sd is not None:
        keys = keys + np.asarray(score_sd, float)[None, :] * rng.standard_normal((n_sims, n))
    retired = rng.random((n_sims, n)) < np.asarray(p_dnf, float)[None, :]
    keys = np.where(retired, keys - 1e9, keys)
    order = np.argsort(-keys, axis=1)
    place = np.empty_like(order)
    np.put_along_axis(place, order, np.arange(n)[None, :], axis=1)
    cells = np.arange(n)[None, :] * n + place
    counts = np.bincount(cells.ravel(), minlength=n * n).reshape(n, n)
    return (counts + SMOOTHING) / (n_sims + SMOOTHING * n)


def race_loglik(positions: np.ndarray, finish: np.ndarray, podium_weight: float = 1.0) -> float:
    """Win + podium log likelihood of one race's result under a position matrix
    (podium_weight > 1 tunes the noise more for the podium calls)."""
    finish = np.asarray(finish, float)
    win = np.clip(positions[:, 0], 1e-6, 1 - 1e-6)
    pod = np.clip(positions[:, :PODIUM].sum(axis=1), 1e-6, 1 - 1e-6)
    is_win = finish == 1
    is_pod = finish <= PODIUM
    total = float(np.log(win[is_win]).sum()) if is_win.any() else 0.0
    return total + podium_weight * float(np.sum(np.where(is_pod, np.log(pod), np.log(1 - pod))))


class ThurstoneModel:
    """Wraps any model with race_scores(): same scores, Thurstonian correlated noise."""

    def __init__(self, base_factory: Callable[[], Any] = LogisticModel,
                 name: str = "T1 Thurstone", holdout: float = 0.25, n_sims: int = N_SIMS,
                 tune_sims: int = 3000, seed: int = 0,
                 sigmas: tuple[float, ...] | None = None, rhos: tuple[float, ...] | None = None,
                 podium_weight: float = 1.0) -> None:
        self.base_factory, self.name, self.holdout = base_factory, name, holdout
        self.n_sims, self.tune_sims, self.seed = n_sims, tune_sims, seed
        self.sigmas, self.rhos, self.podium_weight = sigmas, rhos, podium_weight

    def params(self) -> dict[str, Any]:
        base = self.base_factory()
        out = {"base": getattr(base, "name", "?"), "holdout": self.holdout,
               "n_sims": self.n_sims, "tune_sims": self.tune_sims, "seed": self.seed}
        # logged only when set, so older experiments keep their parameters
        if self.sigmas is not None:
            out["sigmas"] = list(self.sigmas)
        if self.rhos is not None:
            out["rhos"] = list(self.rhos)
        if self.podium_weight != 1.0:
            out["podium_weight"] = self.podium_weight
        return out

    def _noise(self, s: RaceScores) -> tuple[np.ndarray, np.ndarray | None]:
        spread = None if s.spread is None else s.scale * np.asarray(s.spread, float)
        return s.scale * np.asarray(s.scores, float), spread

    def fit(self, train: pd.DataFrame) -> ThurstoneModel:
        dates = train.groupby("RaceId")["Date"].min().sort_values()
        cut = int(len(dates) * (1 - self.holdout))
        self.sigma_, self.rho_ = GUMBEL_SD, 0.0
        if 3 <= cut < len(dates):
            early = train[train["RaceId"].isin(dates.index[:cut])]
            late = train[train["RaceId"].isin(dates.index[cut:])]
            base = self.base_factory().fit(early)
            best = -np.inf
            for sigma in self.sigmas or SIGMAS:
                for rho in self.rhos or RHOS:
                    total = 0.0
                    for race_id, race in late.groupby("RaceId"):
                        s = base.race_scores(race)
                        scores, spread = self._noise(s)
                        rng = np.random.default_rng([self.seed, int(race_id)])
                        pos = simulate_positions_thurstone(
                            scores, s.p_dnf, self.tune_sims, rng, sigma, rho,
                            race["TeamId"].to_numpy(), spread)
                        total += race_loglik(pos, race["Finish"].to_numpy(float),
                                             self.podium_weight)
                    if total > best:
                        best, self.sigma_, self.rho_ = total, sigma, rho
        self.base_ = self.base_factory().fit(train)
        return self

    def race_scores(self, race: pd.DataFrame) -> RaceScores:
        return self.base_.race_scores(race)

    def predict(self, race: pd.DataFrame) -> pd.DataFrame:
        s = self.base_.race_scores(race)
        scores, spread = self._noise(s)
        rng = np.random.default_rng([self.seed, int(race["RaceId"].iloc[0])])
        positions = simulate_positions_thurstone(scores, s.p_dnf, self.n_sims, rng,
                                                 self.sigma_, self.rho_,
                                                 race["TeamId"].to_numpy(), spread)
        return prediction_frame(race, positions, np.asarray(s.p_dnf, float))
