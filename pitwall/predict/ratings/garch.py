"""Phase 29 - V1: GARCH(1,1) volatility of driver form.

Quant finance models how *volatile* a price is, not just its level: after a big
surprise, more big surprises tend to follow (volatility clustering). GARCH(1,1) says
the variance of the next surprise is  h = omega + alpha * (last surprise)^2 + beta * h_prev.
Here the "price" is a driver's result: his level is an EWMA, the surprise is result
minus level, and h is his current volatility. A driver in a chaotic spell gets a wider
score spread (less sure), a metronome a tight one. omega, alpha and beta are shared by
all drivers and can be fitted by maximum likelihood (`fit_garch`).
"""
from __future__ import annotations

from typing import Any

import numpy as np
from scipy import optimize

from .base import RaceContext


def garch_nll(theta: np.ndarray, series: list[np.ndarray]) -> float:
    """Gaussian negative log-likelihood of GARCH(1,1) over several residual series."""
    omega, alpha, beta = theta
    if omega <= 0 or alpha < 0 or beta < 0 or alpha + beta >= 0.999:
        return 1e12
    total = 0.0
    for e in series:
        if len(e) < 2:
            continue
        h = float(np.var(e)) or omega / (1 - alpha - beta)
        for x in e:
            total += 0.5 * (np.log(2 * np.pi * h) + x * x / h)
            h = omega + alpha * x * x + beta * h
    return total


def fit_garch(series: list[np.ndarray]) -> tuple[float, float, float]:
    """Pooled maximum-likelihood (omega, alpha, beta)."""
    result = optimize.minimize(garch_nll, np.array([0.05, 0.1, 0.7]), args=(series,),
                               method="Nelder-Mead", options={"maxiter": 2000})
    omega, alpha, beta = (float(v) for v in result.x)
    return omega, alpha, beta


class GarchForm:
    """EWMA level + GARCH(1,1) volatility per driver."""

    name = "V1 GARCH"

    def __init__(self, omega: float = 0.05, alpha: float = 0.1, beta: float = 0.7,
                 level_decay: float = 0.85) -> None:
        if alpha + beta >= 1:
            raise ValueError("alpha + beta must be below 1 (stationary variance).")
        self.omega, self.alpha, self.beta, self.level_decay = omega, alpha, beta, level_decay
        self.level: dict[str, float] = {}
        self.h: dict[str, float] = {}

    def params(self) -> dict[str, Any]:
        return {"system": "garch", "omega": self.omega, "alpha": self.alpha,
                "beta": self.beta, "level_decay": self.level_decay}

    @property
    def long_run_var(self) -> float:
        return self.omega / (1 - self.alpha - self.beta)

    def predict(self, race: RaceContext) -> tuple[np.ndarray, np.ndarray]:
        mean = np.array([self.level.get(str(d), 0.0) for d in race.drivers])
        var = np.array([self.h.get(str(d), self.long_run_var) for d in race.drivers])
        return mean, np.sqrt(var)

    def update(self, race: RaceContext, result: np.ndarray) -> None:
        for driver, value in zip(race.drivers, result):
            if np.isnan(value):
                continue
            d = str(driver)
            level = self.level.get(d, 0.0)
            surprise = float(value) - level
            h = self.h.get(d, self.long_run_var)
            self.h[d] = self.omega + self.alpha * surprise ** 2 + self.beta * h
            self.level[d] = self.level_decay * level + (1 - self.level_decay) * float(value)
