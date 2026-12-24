"""Phase 26: risk limits for paper stakes - CVaR and drawdown (paper trading only).

Kelly staking (staking.kelly_multi) maximises long-run growth but is brutal on the way:
it accepts a 50% chance of halving the bankroll at some point. Quant desks cap the tail:

- CVaR (expected shortfall) at level alpha: the average loss in the worst alpha share of
  outcomes of ONE race. For a win market the outcomes are "driver i wins" (prob p_i) and
  the bankroll change is f_i (odds_i - 1) if i wins and -f_j for every other ticket j.
  CVaR is linear in the stake size, so scaling Kelly stakes by
  min(1, max_cvar / CVaR(stakes)) meets the limit exactly.
- Drawdown: Monte Carlo paths of many races give P(bankroll falls below `floor` of its
  peak), the number a cautious trader actually feels.
"""
from __future__ import annotations

import numpy as np

from .staking import kelly_multi


def outcome_returns(fractions: np.ndarray, odds: np.ndarray) -> np.ndarray:
    """Bankroll change (as a share) if driver i wins, for every i, plus 'nobody we bet
    on wins' as the last entry."""
    f = np.asarray(fractions, float)
    o = np.asarray(odds, float)
    staked = f.sum()
    wins = f * o - staked
    return np.append(wins, -staked)


def cvar(fractions: np.ndarray, p: np.ndarray, odds: np.ndarray, alpha: float = 0.05) -> float:
    """Expected loss (positive number) in the worst alpha tail of one race's outcomes."""
    p = np.asarray(p, float)
    probs = np.append(p, max(0.0, 1.0 - p.sum()))
    r = outcome_returns(fractions, odds)
    order = np.argsort(r)
    cum, tail = 0.0, 0.0
    for i in order:
        take = min(probs[i], alpha - cum)
        if take <= 0:
            break
        tail += take * r[i]
        cum += take
    return float(-tail / alpha) if cum > 0 else 0.0


def cvar_limited_stakes(p: np.ndarray, odds: np.ndarray, max_cvar: float = 0.02,
                        alpha: float = 0.05, kelly_fraction: float = 0.25) -> np.ndarray:
    """Fractional Kelly stakes, scaled down until CVaR_alpha <= max_cvar."""
    stakes = kelly_fraction * np.asarray(kelly_multi(p, odds), float)
    tail = cvar(stakes, p, odds, alpha)
    return stakes if tail <= max_cvar or tail <= 0 else stakes * (max_cvar / tail)


def drawdown_probability(fractions: np.ndarray, p: np.ndarray, odds: np.ndarray,
                         races: int = 24, floor: float = 0.5, n_paths: int = 20_000,
                         seed: int = 0) -> float:
    """P(the bankroll drops below floor x its running peak within `races` races), if every
    race looked like this one (a stress test, not a forecast)."""
    rng = np.random.default_rng(seed)
    p = np.asarray(p, float)
    probs = np.append(p, max(0.0, 1.0 - p.sum()))
    probs = probs / probs.sum()
    growth = np.maximum(1.0 + outcome_returns(fractions, odds), 1e-12)
    draws = rng.choice(len(probs), size=(n_paths, races), p=probs)
    wealth = np.cumprod(growth[draws], axis=1)
    peak = np.maximum.accumulate(np.concatenate([np.ones((n_paths, 1)), wealth], axis=1),
                                 axis=1)[:, 1:]
    return float(np.mean((wealth / peak < floor).any(axis=1)))
