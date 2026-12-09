"""B3 XGBoost and B4 CatBoost rankers: drop-in siblings of B2 LightGBM.

Same recipe as B2 (see lgbm.py): a learning-to-rank model on one row per driver, a
temperature fitted out-of-fold by Plackett-Luce likelihood, a DNF classifier, then the
shared Monte Carlo. Only the boosting library differs, so the bake-off compares the
libraries and not the feature set.
"""
from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

from .._optional import require
from .base import (
    N_SIMS, design_matrix, features_of, fit_binary, moment_of, out_of_fold_scale,
    predict_from_scores,
)
from .lgbm import MONOTONE


def _ranking_frame(rows: pd.DataFrame) -> tuple[pd.DataFrame, np.ndarray, np.ndarray]:
    """Rows sorted by race, relevance = drivers beaten, and an integer group id per row."""
    ordered = rows.sort_values(["RaceId", "FinishOrder"])
    field = ordered.groupby("RaceId")["FinishOrder"].transform("max")
    relevance = (field - ordered["FinishOrder"]).to_numpy(int)
    group_ids = pd.factorize(ordered["RaceId"])[0]
    return ordered, relevance, group_ids


class _BoostedRanker:
    """Shared fit/predict; subclasses build the library-specific ranker and classifier."""

    name = "abstract"
    library = ""

    def __init__(self, n_estimators: int = 300, learning_rate: float = 0.05,
                 max_depth: int = 4, folds: int = 3, n_sims: int = N_SIMS,
                 seed: int = 0) -> None:
        self.n_estimators = n_estimators
        self.learning_rate = learning_rate
        self.max_depth = max_depth
        self.folds = folds
        self.n_sims = n_sims
        self.seed = seed

    def params(self) -> dict[str, Any]:
        """Settings logged with each experiment."""
        return {"n_estimators": self.n_estimators, "learning_rate": self.learning_rate,
                "max_depth": self.max_depth, "folds": self.folds, "n_sims": self.n_sims,
                "seed": self.seed}

    def fit(self, train: pd.DataFrame) -> _BoostedRanker:
        """Ranker on all rows, temperature out-of-fold, then the DNF classifier."""
        require(self.library, f"{self.name}")
        self.moment_ = moment_of(train)
        self.features_ = features_of(train)
        self.ranker_ = self._fit_ranker(train)
        self.scale_ = out_of_fold_scale(train, self._fit_and_score, self.folds, self.seed)
        self.dnf_ = fit_binary(self._classifier(), design_matrix(train, self.features_),
                               train["DNF"].to_numpy())
        return self

    def predict(self, race: pd.DataFrame) -> pd.DataFrame:
        """Probabilities for one race of the moment the model was fitted on."""
        if moment_of(race) != self.moment_:
            raise ValueError(f"{self.name} was fitted on '{self.moment_}' rows.")
        features = design_matrix(race, self.features_)
        scores = np.asarray(self.ranker_.predict(features), float)
        p_dnf = self.dnf_.predict_proba(features)[:, 1]
        return predict_from_scores(race, scores, p_dnf, self.scale_, self.n_sims, self.seed)

    def _fit_and_score(self, fit_rows: pd.DataFrame, score_rows: pd.DataFrame) -> np.ndarray:
        ranker = self._fit_ranker(fit_rows)
        return np.asarray(ranker.predict(design_matrix(score_rows, self.features_)), float)

    def _monotone(self) -> list[int]:
        return [MONOTONE.get(f, 0) for f in self.features_]

    def _fit_ranker(self, rows: pd.DataFrame) -> Any:  # pragma: no cover - abstract
        raise NotImplementedError

    def _classifier(self) -> Any:  # pragma: no cover - abstract
        raise NotImplementedError


class XGBoostRanker(_BoostedRanker):
    """B3: XGBoost pairwise ranker with the same monotone constraints as B2."""

    name = "B3 XGBoost"
    library = "xgboost"

    def _fit_ranker(self, rows: pd.DataFrame) -> Any:
        xgb = require("xgboost", self.name)
        ordered, relevance, qid = _ranking_frame(rows)
        ranker = xgb.XGBRanker(
            objective="rank:pairwise", n_estimators=self.n_estimators,
            learning_rate=self.learning_rate, max_depth=self.max_depth, subsample=0.8,
            colsample_bytree=0.8, monotone_constraints=tuple(self._monotone()),
            random_state=self.seed, n_jobs=1, tree_method="hist")
        ranker.fit(design_matrix(ordered, self.features_), relevance, qid=qid)
        return ranker

    def _classifier(self) -> Any:
        xgb = require("xgboost", self.name)
        return xgb.XGBClassifier(n_estimators=150, max_depth=3, learning_rate=self.learning_rate,
                                 subsample=0.8, random_state=self.seed, n_jobs=1,
                                 tree_method="hist", eval_metric="logloss")


class CatBoostRanker(_BoostedRanker):
    """B4: CatBoost YetiRank ranker (ordered boosting, robust on small data)."""

    name = "B4 CatBoost"
    library = "catboost"

    def _fit_ranker(self, rows: pd.DataFrame) -> Any:
        cb = require("catboost", self.name)
        ordered, relevance, group_id = _ranking_frame(rows)
        ranker = cb.CatBoostRanker(
            loss_function="YetiRank", iterations=self.n_estimators,
            learning_rate=self.learning_rate, depth=self.max_depth,
            random_seed=self.seed, thread_count=1, verbose=False, allow_writing_files=False)
        ranker.fit(design_matrix(ordered, self.features_), relevance, group_id=group_id)
        return ranker

    def _classifier(self) -> Any:
        cb = require("catboost", self.name)
        return cb.CatBoostClassifier(iterations=150, depth=3, learning_rate=self.learning_rate,
                                     random_seed=self.seed, thread_count=1, verbose=False,
                                     allow_writing_files=False)
