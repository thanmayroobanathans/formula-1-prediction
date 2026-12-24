"""Phase 24 - E1: Hedge, the online "learning with expert advice" mixture.

Instead of picking one model, keep several experts and trust each in proportion to
exp(-eta * its cumulative loss): the classic Hedge / multiplicative-weights algorithm,
which is guaranteed to end up nearly as good as the best expert in hindsight
(regret <= sqrt(T ln N / 2)). The experts are fitted on the first `warmup` share of the
training races; Hedge then walks through the remaining training races in date order,
charging each expert the log loss of its winner and podium probabilities. The experts
are refitted on all the training races and their position matrices are averaged with
the final Hedge weights (a mixture of valid prediction tables is still valid).
"""
from __future__ import annotations

from collections.abc import Sequence
from typing import Any

import numpy as np
import pandas as pd

from .base import PODIUM, POSITION_PREFIX

DEFAULT_EXPERTS = ("B1 logistic", "H1 HMM regime", "R1 Glicko-2")


def hedge_weights(losses: np.ndarray, eta: float | None = None) -> np.ndarray:
    """Weights from a (rounds x experts) loss matrix. eta None = sqrt(8 ln N / T)."""
    losses = np.asarray(losses, float)
    t, n = losses.shape
    if n == 1:
        return np.ones(1)
    if t == 0:
        return np.full(n, 1.0 / n)
    eta = float(np.sqrt(8 * np.log(n) / t)) if eta is None else eta
    cum = eta * losses.sum(axis=0)
    w = np.exp(-(cum - cum.min()))
    return w / w.sum()


def race_loss(pred: pd.DataFrame, race: pd.DataFrame) -> float:
    """Win log loss of the actual winner + mean podium log loss (lower = better)."""
    finish = race.set_index("DriverId")["Finish"].reindex(pred["DriverId"]).to_numpy(float)
    win = np.clip(pred["P_win"].to_numpy(float), 1e-6, 1 - 1e-6)
    pod = np.clip(pred["P_podium"].to_numpy(float), 1e-6, 1 - 1e-6)
    loss = -float(np.log(win[finish == 1]).sum()) if (finish == 1).any() else 0.0
    on = finish <= PODIUM
    return loss - float(np.mean(np.where(on, np.log(pod), np.log(1 - pod))))


def mix_predictions(preds: Sequence[pd.DataFrame], weights: np.ndarray) -> pd.DataFrame:
    """Weighted average of prediction tables of the same race (aligned on DriverId)."""
    base = preds[0].reset_index(drop=True)
    numeric = [c for c in base.columns if c.startswith("P_") or c == "ExpectedPosition"
               or c.startswith(POSITION_PREFIX)]
    total = np.zeros((len(base), len(numeric)))
    for w, p in zip(weights, preds):
        aligned = p.set_index("DriverId").reindex(base["DriverId"])[numeric]
        total += w * np.nan_to_num(aligned.to_numpy(float))
    out = base.copy()
    out[numeric] = total
    return out


class HedgeModel:
    """E1: Hedge mixture of experts named as in pipeline.model_factories."""

    def __init__(self, experts: Sequence[str] = DEFAULT_EXPERTS, name: str = "E1 Hedge",
                 warmup: float = 0.6, eta: float | None = None) -> None:
        self.experts, self.name, self.warmup, self.eta = tuple(experts), name, warmup, eta

    def params(self) -> dict[str, Any]:
        return {"experts": list(self.experts), "warmup": self.warmup, "eta": self.eta}

    def _factories(self) -> dict[str, Any]:
        from ..pipeline import model_factories   # lazy: the pipeline imports the models
        factories = model_factories(1)
        unknown = [e for e in self.experts if e not in factories]
        if unknown:
            raise ValueError(f"Unknown experts {unknown}.")
        return factories

    def fit(self, train: pd.DataFrame) -> HedgeModel:
        factories = self._factories()
        dates = train.groupby("RaceId")["Date"].min().sort_values()
        cut = max(int(len(dates) * self.warmup), 1)
        losses: list[list[float]] = []
        if cut < len(dates):
            early = train[train["RaceId"].isin(dates.index[:cut])]
            fitted = [factories[e]().fit(early) for e in self.experts]
            for race_id in dates.index[cut:]:
                race = train[train["RaceId"] == race_id]
                visible = race.drop(columns=["Finish"])
                losses.append([race_loss(m.predict(visible), race) for m in fitted])
        self.losses_ = np.asarray(losses, float).reshape(-1, len(self.experts))
        self.weights_ = hedge_weights(self.losses_, self.eta)
        self.models_ = [factories[e]().fit(train) for e in self.experts]
        return self

    def predict(self, race: pd.DataFrame) -> pd.DataFrame:
        return mix_predictions([m.predict(race) for m in self.models_], self.weights_)
