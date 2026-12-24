"""Phase 21 - G1: Gaussian-process form curves.

Each driver's results over time are treated as a smooth unknown curve plus noise. A
Gaussian process with a squared-exponential kernel says: two races `lengthscale` races
apart are strongly linked, races far apart are not. Conditioning on the driver's last
`window` results gives the curve's value at the next race (the rating) and how sure we
are (its posterior standard deviation). The prior mean is the driver's team-mates'
recent level, so a new driver starts near his car.
"""
from __future__ import annotations

from typing import Any

import numpy as np

from .base import RaceContext, team_means


def gp_posterior(t: np.ndarray, y: np.ndarray, t_new: float, prior_mean: float,
                 lengthscale: float, signal_sd: float, noise_sd: float) -> tuple[float, float]:
    """Posterior mean and sd at t_new of a zero-mean (after prior_mean) RBF Gaussian process."""
    if len(t) == 0:
        return prior_mean, signal_sd
    d = t[:, None] - t[None, :]
    k = signal_sd ** 2 * np.exp(-0.5 * (d / lengthscale) ** 2)
    k[np.diag_indices_from(k)] += noise_sd ** 2
    k_star = signal_sd ** 2 * np.exp(-0.5 * ((t - t_new) / lengthscale) ** 2)
    chol = np.linalg.cholesky(k)
    alpha = np.linalg.solve(chol.T, np.linalg.solve(chol, y - prior_mean))
    v = np.linalg.solve(chol, k_star)
    mean = prior_mean + float(k_star @ alpha)
    var = max(signal_sd ** 2 - float(v @ v), 1e-9)
    return mean, float(np.sqrt(var))


class GaussianProcessForm:
    """Per-driver RBF Gaussian process over the race counter."""

    name = "G1 GP pace"

    def __init__(self, lengthscale: float = 6.0, signal_sd: float = 0.5,
                 noise_sd: float = 0.45, window: int = 24, team_decay: float = 0.8) -> None:
        self.lengthscale, self.signal_sd, self.noise_sd = lengthscale, signal_sd, noise_sd
        self.window, self.team_decay = window, team_decay
        self.history: dict[str, list[tuple[float, float]]] = {}
        self.team_level: dict[str, float] = {}

    def params(self) -> dict[str, Any]:
        return {"system": "gp", "lengthscale": self.lengthscale, "signal_sd": self.signal_sd,
                "noise_sd": self.noise_sd, "window": self.window, "team_decay": self.team_decay}

    def predict(self, race: RaceContext) -> tuple[np.ndarray, np.ndarray]:
        means, sds = [], []
        for driver, team in zip(race.drivers, race.teams):
            past = self.history.get(str(driver), [])[-self.window:]
            t = np.array([p[0] for p in past], float)
            y = np.array([p[1] for p in past], float)
            prior = self.team_level.get(str(team), 0.0)
            m, s = gp_posterior(t, y, float(race.index), prior, self.lengthscale,
                                self.signal_sd, self.noise_sd)
            means.append(m)
            sds.append(s)
        return np.asarray(means), np.asarray(sds)

    def update(self, race: RaceContext, result: np.ndarray) -> None:
        for driver, value in zip(race.drivers, result):
            if not np.isnan(value):
                self.history.setdefault(str(driver), []).append((float(race.index), float(value)))
        for team, level in team_means(race, result).items():
            old = self.team_level.get(team, level)
            self.team_level[team] = self.team_decay * old + (1 - self.team_decay) * level
