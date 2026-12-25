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
