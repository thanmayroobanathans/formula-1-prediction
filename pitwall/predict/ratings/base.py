"""Rating systems (Phases 19-22, 28-29) and the model that turns any of them into a RaceModel.

A rating system keeps a running estimate of how good each driver (and car) is, updated
after every race. RatingModel walks through the training races IN DATE ORDER: before each
race it asks the system for every driver's rating (mean and uncertainty), stores them as
that race's features, and only then shows the system the result. So every training row
gets an honest one-step-ahead rating, exactly like M1's Kalman strengths.

The ratings join the moment's normal features in a linear Plackett-Luce model (as B1 and
M1), DNFs get their own logistic regression, and the rating uncertainty becomes the
score spread of the Monte Carlo.
"""
from __future__ import annotations

from collections.abc import Callable
from typing import Any, NamedTuple, Protocol

import numpy as np
import pandas as pd

from .._optional import require
from ..models.base import (
    N_SIMS, RaceScores, design_matrix, features_of, fit_binary, moment_of,
    predict_from_scores, standardise,
)
from ..models.logistic import fit_linear_plackett_luce

RATING_FEATURES = ["rating_mean", "rating_sd"]


class RaceContext(NamedTuple):
    """What a rating system may know about a race before it is run."""

    drivers: np.ndarray        # DriverId per row
    teams: np.ndarray          # TeamId per row
    circuit: str
    year: int
    index: int                 # 0, 1, 2, ... race counter in date order (time axis)


class RatingSystem(Protocol):
    """A running rating of drivers. Higher mean = faster."""

    name: str

    def predict(self, race: RaceContext) -> tuple[np.ndarray, np.ndarray]:
        """(mean, sd) per row of the race, BEFORE its result is known."""
        ...

    def update(self, race: RaceContext, result: np.ndarray) -> None:
        """Learn from the race. result = result_score() per row (NaN = did not finish)."""
        ...

    def params(self) -> dict[str, Any]:
        """Settings worth logging."""
        ...


def result_score(finish: np.ndarray) -> np.ndarray:
    """Finishing positions -> +1 (won) ... -1 (last classified); NaN for non-finishers.

    Ranks are taken among the classified finishers only, so a race with retirements
    still spans -1..+1 and races of different sizes are comparable.
    """
    finish = np.asarray(finish, float)
    out = np.full(len(finish), np.nan)
    ok = ~np.isnan(finish)
    m = int(ok.sum())
    if m == 0:
        return out
    ranks = np.argsort(np.argsort(finish[ok])).astype(float)  # 0 = best
    out[ok] = 0.0 if m == 1 else 1.0 - 2.0 * ranks / (m - 1)
    return out


def context_of(race: pd.DataFrame, index: int) -> RaceContext:
    """The RaceContext of one race's rows."""
    return RaceContext(race["DriverId"].astype(str).to_numpy(),
                       race["TeamId"].astype(str).to_numpy(),
                       str(race["CircuitId"].iloc[0]), int(race["Year"].iloc[0]), index)


def race_order(rows: pd.DataFrame) -> list[Any]:
    """RaceIds sorted by date (then id): the order a rating system sees them."""
    first = rows.groupby("RaceId", sort=False)["Date"].min().reset_index()
    return list(first.sort_values(["Date", "RaceId"])["RaceId"])


def rate_history(rows: pd.DataFrame, system: RatingSystem) -> tuple[pd.DataFrame, int]:
    """One-step-ahead ratings for every row (rating_mean, rating_sd), updating the system
    after each race. Returns the rows with the two columns and the next race index."""
    out = rows.copy()
    out["rating_mean"], out["rating_sd"] = np.nan, np.nan
    index = 0
    for race_id in race_order(rows):
        mask = (out["RaceId"] == race_id).to_numpy()
        race = out[mask]
        ctx = context_of(race, index)
        mean, sd = system.predict(ctx)
        out.loc[mask, "rating_mean"], out.loc[mask, "rating_sd"] = mean, sd
        system.update(ctx, result_score(race["Finish"].to_numpy(float)))
        index += 1
    return out, index


class EwmaOffset:
    """Exponentially weighted driver offset from his team's level (used by H1 and PF1).

    offset <- decay * offset + (1 - decay) * (driver score - team score); its variance
    is tracked the same way, so a new driver starts uncertain.
    """

    def __init__(self, decay: float = 0.85, prior_sd: float = 0.4) -> None:
        self.decay, self.prior_sd = decay, prior_sd
        self.mean: dict[str, float] = {}
        self.var: dict[str, float] = {}

    def get(self, driver: str) -> tuple[float, float]:
        return self.mean.get(driver, 0.0), self.var.get(driver, self.prior_sd ** 2)

    def update(self, driver: str, residual: float) -> None:
        m, v = self.get(driver)
        d = self.decay
        new_m = d * m + (1 - d) * residual
        self.mean[driver] = new_m
        self.var[driver] = d * v + (1 - d) * (residual - new_m) ** 2


def team_means(race: RaceContext, result: np.ndarray) -> dict[str, float]:
    """Average result score of each team's finishers in this race."""
    out: dict[str, float] = {}
    for team in np.unique(race.teams):
        vals = result[(race.teams == team) & ~np.isnan(result)]
        if len(vals):
            out[str(team)] = float(vals.mean())
    return out


class RatingModel:
    """Any RatingSystem as a RaceModel (see the module docstring)."""

    def __init__(self, system_factory: Callable[[], RatingSystem], name: str,
                 l2: float = 1.0, dnf_c: float = 0.5, n_sims: int = N_SIMS, seed: int = 0,
                 use_spread: bool = True) -> None:
        self.system_factory, self.name = system_factory, name
        self.l2, self.dnf_c, self.n_sims, self.seed = l2, dnf_c, n_sims, seed
        self.use_spread = use_spread

    def params(self) -> dict[str, Any]:
        """Settings logged with each experiment (including the rating system's)."""
        return {"l2": self.l2, "dnf_c": self.dnf_c, "n_sims": self.n_sims, "seed": self.seed,
                "use_spread": self.use_spread, **self.system_factory().params()}

    def fit(self, train: pd.DataFrame) -> RatingModel:
        """Rate the past one race at a time, then learn how ratings turn into results."""
        preprocessing = require("sklearn.preprocessing", self.name)
        linear = require("sklearn.linear_model", self.name)
        self.moment_ = moment_of(train)
        self.system_ = self.system_factory()
        rows, self.next_index_ = rate_history(train, self.system_)
        self.features_ = features_of(train) + RATING_FEATURES
        raw = design_matrix(rows, self.features_)
        self.scaler_ = preprocessing.StandardScaler().fit(raw)
        z = standardise(self.scaler_, raw)
        self.weights_ = fit_linear_plackett_luce(
            z, rows["RaceId"].to_numpy(), rows["Finish"].to_numpy(float), self.l2)
        dnf_model = linear.LogisticRegression(C=self.dnf_c, max_iter=2000)
        self.dnf_ = fit_binary(dnf_model, z, rows["DNF"].to_numpy())
        return self

    def rated(self, race: pd.DataFrame) -> pd.DataFrame:
        """The race's rows with the system's current ratings (no update)."""
        rows = race.copy()
        mean, sd = self.system_.predict(context_of(race, self.next_index_))
        rows["rating_mean"], rows["rating_sd"] = mean, sd
        return rows

    def race_scores(self, race: pd.DataFrame) -> RaceScores:
        """Raw scores, the spread from rating uncertainty, DNF chances, temperature 1."""
        if moment_of(race) != self.moment_:
            raise ValueError(f"{self.name} was fitted on '{self.moment_}' rows.")
        rows = self.rated(race)
        z = standardise(self.scaler_, design_matrix(rows, self.features_))
        scores = z @ self.weights_
        i = self.features_.index("rating_mean")
        per_unit = abs(self.weights_[i]) / max(float(self.scaler_.scale_[i]), 1e-9)
        spread = per_unit * rows["rating_sd"].to_numpy(float) if self.use_spread else None
        return RaceScores(scores, spread, self.dnf_.predict_proba(z)[:, 1], 1.0)

    def predict(self, race: pd.DataFrame) -> pd.DataFrame:
        """Probabilities for one race of the moment the model was fitted on."""
        s = self.race_scores(race)
        return predict_from_scores(race, s.scores, s.p_dnf, s.scale, self.n_sims, self.seed,
                                   score_sd=s.spread)
