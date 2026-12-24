"""Phase 27 - D1: empirical-Bayes reliability for retirement chances.

A retirement is either the car (engine, gearbox, hydraulics: MechDNF) or the race
(crash, damage). B1 predicts both with one logistic regression on rolling rates. Here
each is a beta-binomial with an empirical-Bayes prior:
- car: the team's mechanical retirements, recent races weighted more (`decay` per race),
  shrunk towards the field's rate by a Beta(a, b) prior fitted to all teams;
- driver: the same for his non-mechanical retirements.
P(DNF) = 1 - (1 - P(car fails)) (1 - P(driver retires otherwise)). The finishing-order
scores come unchanged from the base model.
"""
from __future__ import annotations

from collections.abc import Callable
from typing import Any

import numpy as np
import pandas as pd

from .base import N_SIMS, RaceScores, predict_from_scores
from .logistic import LogisticModel


def beta_prior(successes: np.ndarray, trials: np.ndarray,
               min_strength: float = 4.0) -> tuple[float, float]:
    """Method-of-moments Beta(a, b) for rates successes / trials across groups."""
    ok = trials > 0
    if ok.sum() < 2:
        return 1.0, 9.0
    rates = successes[ok] / trials[ok]
    mean = float(np.clip(np.average(rates, weights=trials[ok]), 1e-3, 0.999))
    var = float(np.average((rates - mean) ** 2, weights=trials[ok]))
    strength = mean * (1 - mean) / var - 1 if var > 0 else 50.0
    strength = float(np.clip(strength, min_strength, 500.0))
    return mean * strength, (1 - mean) * strength


def decayed_counts(rows: pd.DataFrame, key: str, event: pd.Series,
                   decay: float) -> pd.DataFrame:
    """Per key: decayed number of events and of starts (most recent race = weight 1)."""
    order = rows.groupby("RaceId")["Date"].min().rank(method="first", ascending=False)
    age = rows["RaceId"].map(order).to_numpy(float) - 1.0
    w = decay ** age
    frame = pd.DataFrame({key: rows[key].astype(str).to_numpy(),
                          "events": w * event.to_numpy(float), "starts": w})
    return frame.groupby(key)[["events", "starts"]].sum()


class ReliabilityModel:
    """Base model's scores + empirical-Bayes P(DNF)."""

    def __init__(self, base_factory: Callable[[], Any] = LogisticModel,
                 name: str = "D1 reliability", decay: float = 0.93,
                 n_sims: int = N_SIMS, seed: int = 0) -> None:
        self.base_factory, self.name, self.decay = base_factory, name, decay
        self.n_sims, self.seed = n_sims, seed

    def params(self) -> dict[str, Any]:
        return {"base": getattr(self.base_factory(), "name", "?"), "decay": self.decay,
                "n_sims": self.n_sims, "seed": self.seed}

    def fit(self, train: pd.DataFrame) -> ReliabilityModel:
        self.base_ = self.base_factory().fit(train)
        dnf = train["DNF"].astype(float).fillna(0.0)
        mech = train["MechDNF"].astype(float).fillna(0.0) if "MechDNF" in train else 0 * dnf
        other = (dnf - mech).clip(lower=0.0)
        self.team_ = decayed_counts(train, "TeamId", mech, self.decay)
        self.driver_ = decayed_counts(train, "DriverId", other, self.decay)
        self.team_prior_ = beta_prior(self.team_["events"].to_numpy(),
                                      self.team_["starts"].to_numpy())
        self.driver_prior_ = beta_prior(self.driver_["events"].to_numpy(),
                                        self.driver_["starts"].to_numpy())
        return self

    @staticmethod
    def _rate(table: pd.DataFrame, keys: pd.Series, prior: tuple[float, float]) -> np.ndarray:
        a, b = prior
        got = table.reindex(keys.astype(str).to_numpy()).fillna(0.0)
        return ((a + got["events"]) / (a + b + got["starts"])).to_numpy(float)

    def p_dnf(self, race: pd.DataFrame) -> np.ndarray:
        car = self._rate(self.team_, race["TeamId"], self.team_prior_)
        driver = self._rate(self.driver_, race["DriverId"], self.driver_prior_)
        return 1.0 - (1.0 - car) * (1.0 - driver)

    def race_scores(self, race: pd.DataFrame) -> RaceScores:
        s = self.base_.race_scores(race)
        return RaceScores(s.scores, s.spread, self.p_dnf(race), s.scale)

    def predict(self, race: pd.DataFrame) -> pd.DataFrame:
        s = self.race_scores(race)
        return predict_from_scores(race, s.scores, s.p_dnf, s.scale, self.n_sims, self.seed,
                                   score_sd=s.spread)
