"""Phase 20 - R1: Glicko-2 ratings for drivers.

Glicko-2 (Glickman, 2012) is Elo with two extra numbers per player: a rating deviation
(RD: how unsure we are) and a volatility (how erratic the player is). A race with m
classified finishers is treated as m-1 head-to-head games per driver (he beat everyone
behind him, lost to everyone ahead). Those games are not independent, so their weight is
scaled to `games_per_race` games in total. Between races the RD grows by the volatility,
and by `season_rd` more at a new season (new cars).
"""
from __future__ import annotations

import math
from typing import Any

import numpy as np

from .base import RaceContext

SCALE = 173.7178                     # Glicko-2 internal units <-> rating points


class Glicko2:
    """Glicko-2 for multi-driver races."""

    name = "R1 Glicko-2"

    def __init__(self, tau: float = 0.5, start_rd: float = 350.0, start_vol: float = 0.06,
                 games_per_race: float = 3.0, season_rd: float = 60.0,
                 max_rd: float = 350.0) -> None:
        self.tau, self.start_rd, self.start_vol = tau, start_rd, start_vol
        self.games_per_race, self.season_rd, self.max_rd = games_per_race, season_rd, max_rd
        self.mu: dict[str, float] = {}
        self.phi: dict[str, float] = {}
        self.vol: dict[str, float] = {}
        self.year: dict[str, int] = {}

    def params(self) -> dict[str, Any]:
        return {"system": "glicko2", "tau": self.tau, "start_rd": self.start_rd,
                "start_vol": self.start_vol, "games_per_race": self.games_per_race,
                "season_rd": self.season_rd}

    def _state(self, driver: str, year: int) -> tuple[float, float, float]:
        """(mu, phi, sigma) in Glicko-2 units, with the pre-race RD growth applied."""
        if driver not in self.mu:
            return 0.0, self.start_rd / SCALE, self.start_vol
        mu, phi, vol = self.mu[driver], self.phi[driver], self.vol[driver]
        phi = math.sqrt(phi ** 2 + vol ** 2)
        if self.year.get(driver, year) != year:
            phi = math.sqrt(phi ** 2 + (self.season_rd / SCALE) ** 2)
        return mu, min(phi, self.max_rd / SCALE), vol

    def predict(self, race: RaceContext) -> tuple[np.ndarray, np.ndarray]:
        states = [self._state(str(d), race.year) for d in race.drivers]
        return np.array([s[0] for s in states]), np.array([s[1] for s in states])

    def _new_volatility(self, phi: float, vol: float, v: float, delta: float) -> float:
        """Step 5 of Glickman's paper (Illinois algorithm)."""
        a = math.log(vol ** 2)
        tau2 = self.tau ** 2

        def f(x: float) -> float:
            ex = math.exp(x)
            return (ex * (delta ** 2 - phi ** 2 - v - ex) / (2 * (phi ** 2 + v + ex) ** 2)
                    - (x - a) / tau2)

        big_a = a
        if delta ** 2 > phi ** 2 + v:
            big_b = math.log(delta ** 2 - phi ** 2 - v)
        else:
            k = 1
            while f(a - k * self.tau) < 0:
                k += 1
            big_b = a - k * self.tau
        fa, fb = f(big_a), f(big_b)
        for _ in range(100):
            if abs(big_b - big_a) <= 1e-6:
                break
            c = big_a + (big_a - big_b) * fa / (fb - fa)
            fc = f(c)
            if fc * fb <= 0:
                big_a, fa = big_b, fb
            else:
                fa /= 2
            big_b, fb = c, fc
        return math.exp(big_a / 2)

    def update(self, race: RaceContext, result: np.ndarray) -> None:
        drivers = [str(d) for d in race.drivers]
        states = {d: self._state(d, race.year) for d in drivers}
        finished = [i for i, r in enumerate(result) if not np.isnan(r)]
        m = len(finished)
        new: dict[str, tuple[float, float, float]] = {}
        for i in finished:
            d = drivers[i]
            mu, phi, vol = states[d]
            if m < 2:
                new[d] = (mu, phi, vol)
                continue
            weight = self.games_per_race / (m - 1)
            inv_v, delta_sum = 0.0, 0.0
            for j in finished:
                if j == i:
                    continue
                mu_j, phi_j, _ = states[drivers[j]]
                g = 1.0 / math.sqrt(1 + 3 * phi_j ** 2 / math.pi ** 2)
                e = 1.0 / (1 + math.exp(-g * (mu - mu_j)))
                s = 1.0 if result[i] > result[j] else 0.0
                inv_v += weight * g ** 2 * e * (1 - e)
                delta_sum += weight * g * (s - e)
            v = 1.0 / max(inv_v, 1e-12)
            delta = v * delta_sum
            vol = self._new_volatility(phi, vol, v, delta)
            # phi already includes the pre-race growth (see _state), so it is phi*
            phi_new = 1.0 / math.sqrt(1 / phi ** 2 + 1 / v)
            new[d] = (mu + phi_new ** 2 * delta_sum, phi_new, vol)
        for d in drivers:  # non-finishers keep their (grown) RD
            mu, phi, vol = new.get(d, states[d])
            self.mu[d], self.phi[d], self.vol[d], self.year[d] = mu, phi, vol, race.year
