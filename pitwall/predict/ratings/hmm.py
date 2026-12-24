"""Phase 19 - H1: a hidden Markov model of each car's form.

A car is assumed to sit in one of K hidden "form regimes" (e.g. front-runner, midfield,
back-marker), each with its own typical result. The regime is sticky: after a race the
car stays in its regime with probability `stickiness`, otherwise it jumps to another
one. At a new season (new cars) the regime is mostly forgotten (`season_reset`).
The forward algorithm keeps P(regime | all results so far) per team; the rating is the
expected level under it, the uncertainty its spread. The driver's own offset from the
team is a slow exponentially weighted average (EwmaOffset).
"""
from __future__ import annotations

from typing import Any

import numpy as np

from .base import EwmaOffset, RaceContext, team_means


class HMMRegimes:
    """Per-team regime filter + per-driver offset."""

    name = "H1 HMM regime"

    def __init__(self, n_regimes: int = 5, stickiness: float = 0.85,
                 season_reset: float = 0.6, obs_sd: float = 0.35,
                 offset_decay: float = 0.85) -> None:
        if not 2 <= n_regimes <= 20:
            raise ValueError("n_regimes must be between 2 and 20.")
        self.k, self.stickiness, self.season_reset = n_regimes, stickiness, season_reset
        self.obs_sd, self.offset_decay = obs_sd, offset_decay
        self.levels = np.linspace(-0.9, 0.9, n_regimes)
        jump = (1 - stickiness) / (n_regimes - 1)
        self.transition = np.full((n_regimes, n_regimes), jump)
        np.fill_diagonal(self.transition, stickiness)
        self.belief: dict[str, np.ndarray] = {}
        self.year: dict[str, int] = {}
        self.offsets = EwmaOffset(offset_decay)

    def params(self) -> dict[str, Any]:
        return {"system": "hmm", "n_regimes": self.k, "stickiness": self.stickiness,
                "season_reset": self.season_reset, "obs_sd": self.obs_sd,
                "offset_decay": self.offset_decay}

    def _prior(self, team: str, year: int) -> np.ndarray:
        """P(regime) for this team before the race: one transition step (and a season
        reset if the year changed)."""
        uniform = np.full(self.k, 1.0 / self.k)
        belief = self.belief.get(team)
        if belief is None:
            return uniform
        prior = belief @ self.transition
        if self.year.get(team, year) != year:
            prior = (1 - self.season_reset) * prior + self.season_reset * uniform
        return prior / prior.sum()

    def team_rating(self, team: str, year: int) -> tuple[float, float]:
        p = self._prior(team, year)
        mean = float(p @ self.levels)
        return mean, float(np.sqrt(p @ (self.levels - mean) ** 2))

    def predict(self, race: RaceContext) -> tuple[np.ndarray, np.ndarray]:
        means, sds = [], []
        for driver, team in zip(race.drivers, race.teams):
            t_mean, t_sd = self.team_rating(str(team), race.year)
            o_mean, o_var = self.offsets.get(str(driver))
            means.append(t_mean + o_mean)
            sds.append(np.sqrt(t_sd ** 2 + o_var))
        return np.asarray(means), np.asarray(sds)

    def update(self, race: RaceContext, result: np.ndarray) -> None:
        observed = team_means(race, result)
        for team in np.unique(race.teams):
            team = str(team)
            prior = self._prior(team, race.year)
            if team in observed:
                like = np.exp(-0.5 * ((observed[team] - self.levels) / self.obs_sd) ** 2)
                post = prior * like
                prior = post / post.sum() if post.sum() > 0 else prior
            self.belief[team], self.year[team] = prior, race.year
        for driver, team, value in zip(race.drivers, race.teams, result):
            if not np.isnan(value) and str(team) in observed:
                self.offsets.update(str(driver), float(value) - observed[str(team)])
