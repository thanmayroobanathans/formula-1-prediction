"""Phase 28 - S1: empirical-Bayes circuit effects (James-Stein shrinkage).

Some drivers and cars are better at some tracks (Monaco, Monza). But a driver has only
raced a track a few times, so his raw average there is mostly noise. Shrinkage fixes
that: the circuit effect is the average of his residuals there (result minus his general
level at the time) pulled towards 0 by n / (n + k). With few visits it stays near 0;
with many it is believed. `k` is estimated from the data (method of moments: the share
of the residual variance that is real between-circuit variance), or fixed.
"""
from __future__ import annotations

from typing import Any

import numpy as np

from .base import RaceContext


class CircuitShrinkage:
    """Driver level (EWMA) + shrunk driver-at-circuit and team-at-circuit effects."""

    name = "S1 circuit EB"

    def __init__(self, level_decay: float = 0.85, k: float | None = None,
                 min_k: float = 1.0) -> None:
        self.level_decay, self.k, self.min_k = level_decay, k, min_k
        self.level: dict[str, float] = {}
        self.sums: dict[tuple[str, str], tuple[float, int]] = {}
        self.team_sums: dict[tuple[str, str], tuple[float, int]] = {}
        self.residuals: list[float] = []

    def params(self) -> dict[str, Any]:
        return {"system": "circuit_eb", "level_decay": self.level_decay, "k": self.k,
                "min_k": self.min_k}

    def shrinkage_k(self) -> float:
        """k = noise variance / between-circuit variance (method of moments)."""
        if self.k is not None:
            return self.k
        cells = [s / n for s, n in self.sums.values() if n >= 2]
        if len(cells) < 5 or len(self.residuals) < 20:
            return 10.0
        total = float(np.var(self.residuals))
        between = max(float(np.var(cells)) - total / 2.0, 1e-6)
        return max(total / between, self.min_k)

    @staticmethod
    def _shrunk(cell: tuple[float, int] | None, k: float) -> tuple[float, float]:
        if cell is None:
            return 0.0, 1.0
        s, n = cell
        return s / (n + k), k / (n + k)    # shrunk mean, share still unknown

    def predict(self, race: RaceContext) -> tuple[np.ndarray, np.ndarray]:
        k = self.shrinkage_k()
        noise = float(np.std(self.residuals)) if len(self.residuals) > 5 else 0.5
        means, sds = [], []
        for driver, team in zip(race.drivers, race.teams):
            d_eff, d_unk = self._shrunk(self.sums.get((str(driver), race.circuit)), k)
            t_eff, t_unk = self._shrunk(self.team_sums.get((str(team), race.circuit)), k)
            means.append(self.level.get(str(driver), 0.0) + d_eff + 0.5 * t_eff)
            sds.append(noise * np.sqrt((d_unk + t_unk) / 2.0))
        return np.asarray(means), np.asarray(sds)

    def update(self, race: RaceContext, result: np.ndarray) -> None:
        for driver, team, value in zip(race.drivers, race.teams, result):
            if np.isnan(value):
                continue
            driver, team = str(driver), str(team)
            level = self.level.get(driver, 0.0)
            resid = float(value) - level
            self.residuals.append(resid)
            for table, key in ((self.sums, (driver, race.circuit)),
                               (self.team_sums, (team, race.circuit))):
                s, n = table.get(key, (0.0, 0))
                table[key] = (s + resid, n + 1)
            self.level[driver] = self.level_decay * level + (1 - self.level_decay) * float(value)
