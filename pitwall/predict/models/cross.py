"""Cross-target models: the best ideas of Phases 16-29 combined (the "X" families).

Phase 19-29 found one real gain, T1's team-mate correlation, on top of B1. The champion
is M1 stagewise (Phase 16). These models cross them:

- X1 (StagewiseTeamModel, base M1): M1's scores, the stagewise temperatures, and a
  Gaussian shock shared by team-mates in every simulated race. Its size team_sd is
  chosen on the same out-of-fold scores the stage multipliers are fitted on (win +
  podium log likelihood of those races), so nothing is tuned in-sample.
- X2: X1 with D1's empirical-Bayes retirement chances.
- X3 (Hedge): Hedge mixture of M1 stagewise, T1 Thurstone and B1 stagewise.
- X4 (Hedge): Hedge mixture of B0 grid slot, M1 stagewise and T1 (aimed at 'quali',
  where the grid is still the champion).
"""
from __future__ import annotations

from collections.abc import Callable
from typing import Any

import numpy as np
import pandas as pd

from .base import DEFAULT_STAGES, N_SIMS, prediction_frame, simulate_positions_staged
from .logistic import LogisticModel
from .reliability import ReliabilityModel
from .stagewise import FOLDS, StagewiseModel
from .thurstone import race_loglik

TEAM_SDS = (0.0, 0.25, 0.5, 0.75, 1.0)


class StagewiseTeamModel(StagewiseModel):
    """Stagewise Plackett-Luce + a team-shared shock fitted out of fold."""

    def __init__(self, base: Callable[[], Any], name: str,
                 stages: tuple[int, ...] = DEFAULT_STAGES, folds: int = FOLDS,
                 team_sds: tuple[float, ...] = TEAM_SDS, tune_sims: int = 2000,
                 reliability: bool = False, n_sims: int = N_SIMS, seed: int = 0) -> None:
        super().__init__(base, name, stages, folds, False, n_sims, seed)
        self.team_sds, self.tune_sims, self.reliability = tuple(team_sds), tune_sims, reliability

    def params(self) -> dict[str, Any]:
        out = super().params()
        out.update({"team_sds": list(self.team_sds), "tune_sims": self.tune_sims,
                    "reliability": self.reliability})
        if hasattr(self, "team_sd_"):
            out["team_sd"] = self.team_sd_
        return out

    def fit(self, train: pd.DataFrame) -> StagewiseTeamModel:
        super().fit(train)                       # base model + stage multipliers (OOF)
        self.dnf_ = ReliabilityModel(self.base).fit(train) if self.reliability else None
        scores, races, finish = self._oof_
        teams = self._oof_teams_
        best, self.team_sd_ = -np.inf, 0.0
        for sd in self.team_sds:
            total = 0.0
            for race_id in np.unique(races):
                m = races == race_id
                rng = np.random.default_rng([self.seed, int(race_id), 7])
                pos = simulate_positions_staged(scores[m], self._oof_dnf_[m], self.tune_sims,
                                                rng, self.multipliers_, self.stages,
                                                teams=teams[m], team_sd=sd)
                total += race_loglik(pos, finish[m])
            if total > best:
                best, self.team_sd_ = total, float(sd)
        return self

    def _out_of_fold(self, train: pd.DataFrame) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """As StagewiseModel, also keeping each row's team and P(DNF) for tuning team_sd."""
        race_ids = (train.drop_duplicates("RaceId").sort_values(["Date", "RaceId"])["RaceId"]
                    .to_numpy())
        groups = ([(train, race_ids)] if len(race_ids) < 2 * self.folds else
                  [(train[~train["RaceId"].isin(race_ids[k:: self.folds])],
                    race_ids[k:: self.folds]) for k in range(self.folds)])
        sc, rc, fn, tm, dn = [], [], [], [], []
        for fit_rows, held in groups:
            model = self.model_ if fit_rows is train else self.base().fit(fit_rows)
            for race_id in held:
                race = train[train["RaceId"] == race_id]
                s = model.race_scores(race)
                sc.append(s.scale * np.asarray(s.scores, float))
                rc.append(np.full(len(race), race_id))
                fn.append(race["Finish"].to_numpy(float))
                tm.append(race["TeamId"].astype(str).to_numpy())
                dn.append(np.asarray(s.p_dnf, float))
        self._oof_ = (np.concatenate(sc), np.concatenate(rc), np.concatenate(fn))
        self._oof_teams_, self._oof_dnf_ = np.concatenate(tm), np.concatenate(dn)
        return self._oof_

    def predict(self, race: pd.DataFrame) -> pd.DataFrame:
        s = self.model_.race_scores(race)
        p_dnf = self.dnf_.p_dnf(race) if self.dnf_ is not None else np.asarray(s.p_dnf, float)
        rng = np.random.default_rng([self.seed, int(race["RaceId"].iloc[0])])
        spread = None if s.spread is None else s.scale * np.asarray(s.spread, float)
        positions = simulate_positions_staged(
            s.scale * np.asarray(s.scores, float), p_dnf, self.n_sims, rng, self.multipliers_,
            self.stages, spread, teams=race["TeamId"].to_numpy(), team_sd=self.team_sd_)
        return prediction_frame(race, positions, p_dnf)


# ---------- round 2: stacked scores, slot scores, finer stages ----------

class SlotScores:
    """B0's ordering as a score model: score = -log(slot), one weight fitted by linear
    Plackett-Luce, P(DNF) from the empirical-Bayes reliability tables (D1)."""

    name = "slot score"

    def __init__(self, l2: float = 1.0) -> None:
        self.l2 = l2

    def params(self) -> dict[str, Any]:
        return {"l2": self.l2}

    def _feature(self, rows: pd.DataFrame) -> np.ndarray:
        from .grid import slots   # local: grid imports base, like this module
        return -np.log(slots(rows, self.moment_).astype(float))[:, None]

    def fit(self, train: pd.DataFrame) -> SlotScores:
        from .base import moment_of
        from .logistic import fit_linear_plackett_luce
        self.moment_ = moment_of(train)
        self.weights_ = fit_linear_plackett_luce(
            self._feature(train), train["RaceId"].to_numpy(), train["Finish"].to_numpy(float),
            self.l2)
        self.dnf_ = ReliabilityModel(LogisticModel).fit(train)
        return self

    def race_scores(self, race: pd.DataFrame) -> Any:
        from .base import RaceScores
        return RaceScores(self._feature(race) @ self.weights_, None, self.dnf_.p_dnf(race), 1.0)


class StackedScores:
    """Several score models' (scaled) scores as features of one linear Plackett-Luce:
    the stack learns how much to trust each. Spreads add in quadrature."""

    name = "stacked scores"

    def __init__(self, bases: tuple[Callable[[], Any], ...], l2: float = 1.0) -> None:
        self.bases, self.l2 = tuple(bases), l2

    def params(self) -> dict[str, Any]:
        out: dict[str, Any] = {"l2": self.l2, "bases": [b().name for b in self.bases]}
        if hasattr(self, "weights_"):
            out["weights"] = [round(float(w), 4) for w in self.weights_]
        return out

    def _matrix(self, race: pd.DataFrame) -> tuple[np.ndarray, list[Any]]:
        parts = [m.race_scores(race) for m in self.models_]
        cols = [s.scale * np.asarray(s.scores, float) for s in parts]
        return np.column_stack(cols), parts

    def fit(self, train: pd.DataFrame) -> StackedScores:
        from .logistic import fit_linear_plackett_luce
        self.models_ = [b().fit(train) for b in self.bases]
        blocks, ids, fin = [], [], []
        for race_id, race in train.groupby("RaceId", sort=False):
            blocks.append(self._matrix(race)[0])
            ids.append(np.full(len(race), race_id))
            fin.append(race["Finish"].to_numpy(float))
        self.weights_ = fit_linear_plackett_luce(np.vstack(blocks), np.concatenate(ids),
                                                 np.concatenate(fin), self.l2)
        return self

    def race_scores(self, race: pd.DataFrame) -> Any:
        from .base import RaceScores
        x, parts = self._matrix(race)
        spread2 = np.zeros(len(race))
        has_spread = False
        for w, s in zip(self.weights_, parts):
            if s.spread is not None:
                has_spread = True
                spread2 += (w * s.scale * np.asarray(s.spread, float)) ** 2
        p_dnf = np.mean([np.asarray(s.p_dnf, float) for s in parts], axis=0)
        return RaceScores(x @ self.weights_, np.sqrt(spread2) if has_spread else None, p_dnf, 1.0)


FINE_STAGES = (1, 2, 3, 6, 10)   # 1st | 2nd | 3rd | 4th-6th | 7th-10th | 11th+


class MixModel:
    """A fixed-weight average of other models' prediction tables (cross-target round 10).

    Two good models from different families (Thurstone noise on a stack, and stagewise
    Plackett-Luce) make different mistakes; averaging their position matrices keeps a
    valid table and usually lowers log loss, the podium included.
    """

    def __init__(self, factories: tuple[Callable[[], Any], ...], weights: tuple[float, ...],
                 name: str) -> None:
        if len(factories) != len(weights) or not np.isclose(sum(weights), 1.0):
            raise ValueError("MixModel needs one weight per model, summing to 1.")
        self.factories, self.weights, self.name = factories, weights, name

    def params(self) -> dict[str, Any]:
        names = [getattr(f(), "name", "?") for f in self.factories]
        return {"models": names, "weights": list(self.weights)}

    def fit(self, train: pd.DataFrame) -> MixModel:
        self.models_ = [f().fit(train) for f in self.factories]
        return self

    def predict(self, race: pd.DataFrame) -> pd.DataFrame:
        from .hedge import mix_predictions
        preds = [m.predict(race) for m in self.models_]
        return mix_predictions(preds, np.asarray(self.weights, float))
