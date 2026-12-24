"""Phase 22 - PF1: a particle filter with fat-tailed car-pace jumps.

M1's Kalman filter assumes pace changes are Gaussian: small steps, almost never a big
one. Real cars jump (a big upgrade, a new regulation, a broken floor). Here each team's
pace takes a random-walk step drawn from a Student-t distribution (df = `df`: heavy
tails, so occasional big jumps are expected), with an extra jump at a new season.
A Kalman filter cannot handle that, so the belief is a cloud of `n_particles` possible
paces: each race moves them, weighs them by how well they explain the team's result,
and resamples when too few carry the weight. The driver offset is an EwmaOffset.
"""
from __future__ import annotations

from typing import Any

import numpy as np

from .base import EwmaOffset, RaceContext, team_means


class ParticleFilterPace:
    """Per-team bootstrap particle filter with Student-t innovations."""

    name = "PF1 particle"

    def __init__(self, n_particles: int = 400, step_scale: float = 0.08, df: float = 3.0,
                 season_scale: float = 0.35, obs_sd: float = 0.35,
                 offset_decay: float = 0.85, seed: int = 0) -> None:
        self.n, self.step_scale, self.df = n_particles, step_scale, df
        self.season_scale, self.obs_sd, self.offset_decay = season_scale, obs_sd, offset_decay
        self.rng = np.random.default_rng(seed)
        self.seed = seed
        self.particles: dict[str, np.ndarray] = {}
        self.year: dict[str, int] = {}
        self.offsets = EwmaOffset(offset_decay)

    def params(self) -> dict[str, Any]:
        return {"system": "particle", "n_particles": self.n, "step_scale": self.step_scale,
                "df": self.df, "season_scale": self.season_scale, "obs_sd": self.obs_sd,
                "offset_decay": self.offset_decay, "seed": self.seed}

    def _moved(self, team: str, year: int, rng: np.random.Generator) -> np.ndarray:
        """The team's particles after one race's random step (not stored)."""
        cloud = self.particles.get(team)
        if cloud is None:
            return rng.normal(0.0, 0.5, self.n)
        step = self.step_scale * rng.standard_t(self.df, self.n)
        if self.year.get(team, year) != year:
            step = step + self.season_scale * rng.standard_t(self.df, self.n)
        return cloud + step

    def predict(self, race: RaceContext) -> tuple[np.ndarray, np.ndarray]:
        rng = np.random.default_rng([self.seed, race.index])  # predict never moves state
        means, sds = [], []
        cache: dict[str, tuple[float, float]] = {}
        for driver, team in zip(race.drivers, race.teams):
            team = str(team)
            if team not in cache:
                cloud = self._moved(team, race.year, rng)
                cache[team] = (float(cloud.mean()), float(cloud.std()))
            o_mean, o_var = self.offsets.get(str(driver))
            means.append(cache[team][0] + o_mean)
            sds.append(np.sqrt(cache[team][1] ** 2 + o_var))
        return np.asarray(means), np.asarray(sds)

    def update(self, race: RaceContext, result: np.ndarray) -> None:
        observed = team_means(race, result)
        for team in np.unique(race.teams):
            team = str(team)
            cloud = self._moved(team, race.year, self.rng)
            if team in observed:
                logw = -0.5 * ((observed[team] - cloud) / self.obs_sd) ** 2
                w = np.exp(logw - logw.max())
                w /= w.sum()
                # systematic resampling: equally weighted particles again
                positions = (self.rng.random() + np.arange(self.n)) / self.n
                cloud = cloud[np.minimum(np.searchsorted(np.cumsum(w), positions),
                                         self.n - 1)]
            self.particles[team], self.year[team] = cloud, race.year
        for driver, team, value in zip(race.drivers, race.teams, result):
            if not np.isnan(value) and str(team) in observed:
                self.offsets.update(str(driver), float(value) - observed[str(team)])
