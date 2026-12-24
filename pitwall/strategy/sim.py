"""Phase 33: Monte Carlo race-strategy simulation (the 'Red Bull-style' strategy sim).

Every simulated race runs lap by lap for the whole field at once (numpy arrays of
sims x cars), so one batch of 100,000 races takes a few seconds on one CPU core.

Lap time of a car = its base pace
                  + tyre: compound offset + linear wear + a quadratic 'cliff' after cliff_lap
                  - fuel burn: fuel_effect x laps completed (the car gets lighter)
                  + random noise (lap_sd)
                  + pit loss on the lap it stops (less under a safety car).
Safety cars start with a chance per lap; while one is out everybody laps at sc_pace and
the field closes up behind the leader (gaps of sc_gap seconds). Overtaking: a car that
ends a lap less than `min_gap` behind the car in front stays behind it unless it was
`overtake_delta` seconds a lap faster (dirty air); otherwise it is held min_gap behind.
The target car's candidate strategies are compared on the same random numbers (common
random numbers), so differences between strategies are not noise.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

COMPOUNDS = {  # offset to the medium (s/lap), wear (s/lap per lap of age), cliff lap
    "soft": (-0.6, 0.085, 18), "medium": (0.0, 0.055, 28), "hard": (0.45, 0.035, 40),
}


@dataclass(frozen=True)
class Strategy:
    """Stints as (compound, laps); the laps must add up to the race distance."""

    stints: tuple[tuple[str, int], ...]

    def label(self) -> str:
        return " / ".join(f"{c[0].upper()}{n}" for c, n in self.stints)

    def plan(self, laps: int) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """Per lap: compound index, tyre age, and 1 on the laps that end with a pit stop."""
        if sum(n for _, n in self.stints) != laps:
            raise ValueError(f"{self.label()} does not add up to {laps} laps.")
        names = list(COMPOUNDS)
        comp, age, pit = np.empty(laps, int), np.empty(laps, int), np.zeros(laps, int)
        lap = 0
        for i, (c, n) in enumerate(self.stints):
            comp[lap:lap + n], age[lap:lap + n] = names.index(c), np.arange(n)
            lap += n
            if i < len(self.stints) - 1:
                pit[lap - 1] = 1
        return comp, age, pit

    def legal(self) -> bool:
        """Dry-race rule: at least two different compounds."""
        return len({c for c, _ in self.stints}) >= 2


@dataclass(frozen=True)
class RaceConfig:
    laps: int = 57
    base_pace: tuple[float, ...] = field(
        default_factory=lambda: tuple(90.0 + 0.06 * i for i in range(20)))
    field_strategy: Strategy | None = None   # None: medium for 40% of the race, then hard
    fuel_effect: float = 0.035
    lap_sd: float = 0.35
    pit_loss: float = 22.0
    sc_pit_loss: float = 12.0
    sc_per_lap: float = 0.008
    sc_laps: int = 4
    sc_gap: float = 0.8
    min_gap: float = 0.4
    overtake_delta: float = 0.9
    start_gap: float = 0.6

    def field(self) -> Strategy:
        if self.field_strategy is not None:
            return self.field_strategy
        first = round(0.4 * self.laps)
        return Strategy((("medium", first), ("hard", self.laps - first)))


def tyre_delta(comp: np.ndarray, age: np.ndarray) -> np.ndarray:
    table = np.array(list(COMPOUNDS.values()), float)
    offset, wear, cliff = table[comp, 0], table[comp, 1], table[comp, 2]
    return offset + wear * age + 0.02 * np.maximum(age - cliff, 0) ** 2


def simulate(config: RaceConfig, target: int, strategies: list[Strategy], n_sims: int,
             seed: int = 0) -> np.ndarray:
    """Finishing positions (1 = win) of the target car: array strategies x n_sims."""
    n_cars, laps = len(config.base_pace), config.laps
    f_comp, f_age, f_pit = config.field().plan(laps)
    base = np.asarray(config.base_pace, np.float32)
    sc_lap = float(base.min()) * 1.4
    out = np.empty((len(strategies), n_sims), np.int16)
    for s, strat in enumerate(strategies):
        t_comp, t_age, t_pit = strat.plan(laps)
        total = np.broadcast_to(np.arange(n_cars, dtype=np.float32) * config.start_gap,
                                (n_sims, n_cars)).copy()
        sc_left = np.zeros(n_sims, int)
        for lap in range(laps):
            # the same random numbers for every strategy (common random numbers)
            lap_rng = np.random.default_rng([seed, lap])
            noise = config.lap_sd * lap_rng.standard_normal((n_sims, n_cars), dtype=np.float32)
            sc_start = lap_rng.random(n_sims) < config.sc_per_lap
            comp = np.full(n_cars, f_comp[lap])
            age = np.full(n_cars, f_age[lap])
            pit = np.full(n_cars, f_pit[lap], np.float32)
            comp[target], age[target], pit[target] = t_comp[lap], t_age[lap], t_pit[lap]
            pace = (base + tyre_delta(comp, age).astype(np.float32)
                    - config.fuel_effect * lap)[None, :] + noise
            sc_left = np.where((sc_left == 0) & sc_start, config.sc_laps, sc_left)
            under_sc = sc_left > 0
            loss = np.where(under_sc[:, None], config.sc_pit_loss, config.pit_loss)
            before = total.copy()
            total = total + pace + pit[None, :] * loss
            if under_sc.any():  # bunch up behind the leader, keeping the order
                b = before[under_sc]
                rank = np.argsort(np.argsort(b, axis=1), axis=1)
                total[under_sc] = (b.min(axis=1, keepdims=True) + sc_lap + config.sc_gap * rank
                                   + pit[None, :] * loss[under_sc])
            sc_left = np.maximum(sc_left - 1, 0)
            # dirty air: hold a car behind unless it was much faster this lap
            order = np.argsort(before, axis=1)
            ahead_t = np.take_along_axis(total, order, axis=1)
            gained = np.take_along_axis(before - total, order, axis=1)
            for k in range(1, n_cars):
                limit = ahead_t[:, k - 1] + config.min_gap
                faster = gained[:, k] - gained[:, k - 1] >= config.overtake_delta
                ahead_t[:, k] = np.where((ahead_t[:, k] < limit) & ~faster,
                                         limit, ahead_t[:, k])
            np.put_along_axis(total, order, ahead_t, axis=1)
        place = np.argsort(np.argsort(total, axis=1), axis=1)
        out[s] = place[:, target] + 1
    return out


def candidate_strategies(laps: int, max_stops: int = 2, step: int = 4) -> list[Strategy]:
    """Legal 1- and 2-stop strategies on a grid of stint lengths."""
    names = list(COMPOUNDS)
    found: list[Strategy] = []
    for first in range(8, laps - 7, step):
        for a in names:
            for b in names:
                s = Strategy(((a, first), (b, laps - first)))
                if s.legal():
                    found.append(s)
    if max_stops >= 2:
        for first in range(8, laps - 15, step):
            for second in range(8, laps - first - 7, step):
                third = laps - first - second
                for combo in (("medium", "hard", "soft"), ("soft", "hard", "medium"),
                              ("soft", "medium", "soft"), ("medium", "hard", "hard")):
                    found.append(Strategy(tuple(zip(combo, (first, second, third)))))
    return [s for s in found if s.legal()]


def summarise(positions: np.ndarray, strategies: list[Strategy]) -> list[dict[str, float | str]]:
    """Per strategy: mean finishing position, P(win), P(podium), sims."""
    rows = []
    for strat, pos in zip(strategies, positions):
        rows.append({"strategy": strat.label(), "mean_position": float(pos.mean()),
                     "p_win": float((pos == 1).mean()), "p_podium": float((pos <= 3).mean()),
                     "sims": float(len(pos))})
    return sorted(rows, key=lambda r: float(r["mean_position"]))


def counts(positions: np.ndarray, n_cars: int) -> np.ndarray:
    """Histogram of finishing positions per strategy (for merging shards)."""
    return np.stack([np.bincount(p - 1, minlength=n_cars) for p in positions.astype(int)])
