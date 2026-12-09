"""Optuna tuning for the gradient-boosted rankers (B2 LightGBM, B3 XGBoost, B4 CatBoost).

Tuning uses the 2024 walk-forward ONLY (the tuning season). 2025 stays the test season
for `pitwall-f1 validate` / gate_v2, and 2026 stays locked, so the tuned settings are
never chosen on the races they are judged on. The best settings are written as JSON;
model_factories() picks them up from PITWALL_GBM_PARAMS (a path) when it is set.

    python -m pitwall.predict.tune_gbm --dataset artifacts/dataset.parquet \
        --model "B3 XGBoost" --moment pre --trials 20 --out artifacts/tuned.json
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
from typing import Any

from ._optional import require

TUNE_SEASON = 2024
PARAMS_ENV = "PITWALL_GBM_PARAMS"


def tuned_params(name: str) -> dict[str, Any]:
    """Settings for `name` from the JSON file named by PITWALL_GBM_PARAMS, else {}."""
    path = os.environ.get(PARAMS_ENV)
    if not path or not Path(path).exists():
        return {}
    table = json.loads(Path(path).read_text())
    return dict(table.get(name, {}))


def _space(trial: Any, name: str) -> dict[str, Any]:
    params = {"n_estimators": trial.suggest_int("n_estimators", 80, 500, step=20),
              "learning_rate": trial.suggest_float("learning_rate", 0.01, 0.2, log=True)}
    if name == "B2 LightGBM":
        params["num_leaves"] = trial.suggest_int("num_leaves", 4, 31)
        params["min_child_samples"] = trial.suggest_int("min_child_samples", 5, 60)
    else:
        params["max_depth"] = trial.suggest_int("max_depth", 2, 6)
    return params


def tune(data: Any, name: str, moment: str, trials: int, seed: int = 0) -> dict[str, Any]:
    """Minimise 2024 walk-forward win log loss at one moment; return the best settings."""
    optuna = require("optuna", "GBM tuning", extra="bakeoff")
    from .backtest import run_backtest
    from .models import CatBoostRanker, LightGBMRanker, XGBoostRanker

    classes = {"B2 LightGBM": LightGBMRanker, "B3 XGBoost": XGBoostRanker,
               "B4 CatBoost": CatBoostRanker}

    def objective(trial: Any) -> float:
        model = classes[name](n_sims=2000, **_space(trial, name))
        result = run_backtest([model], data, seasons=(TUNE_SEASON,), moments=(moment,),
                              retrain_every=4, log_path=None)
        return float(result.summary["win_logloss"].iloc[0])

    optuna.logging.set_verbosity(optuna.logging.WARNING)
    study = optuna.create_study(direction="minimize",
                                sampler=optuna.samplers.TPESampler(seed=seed))
    study.optimize(objective, n_trials=trials)
    return {**study.best_params, "_tune_season": TUNE_SEASON, "_moment": moment,
            "_win_logloss": round(study.best_value, 5), "_trials": trials}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--dataset", type=Path, required=True)
    parser.add_argument("--model", required=True,
                        choices=["B2 LightGBM", "B3 XGBoost", "B4 CatBoost"])
    parser.add_argument("--moment", default="pre", choices=["pre", "practice", "quali"])
    parser.add_argument("--trials", type=int, default=20)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    from .dataset import load_dataset

    best = tune(load_dataset(args.dataset), args.model, args.moment, args.trials)
    table = json.loads(args.out.read_text()) if args.out.exists() else {}
    table[args.model] = best
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(table, indent=2) + "\n")
    print(json.dumps({args.model: best}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
