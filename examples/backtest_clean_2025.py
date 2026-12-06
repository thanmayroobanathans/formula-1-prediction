"""Business edition: walk-forward 2025 backtest on the licence-clean (f1db-only) dataset.

Run:  python examples/backtest_clean_2025.py
Builds the dataset from f1db alone (CC BY 4.0, ~10 s), then backtests the production
models (B0 grid slot, B1 logistic, M1 stagewise) at every moment. ~5 min on a laptop CPU.
Numbers are in reports/business_edition.md. Nothing is logged to experiments.csv.
"""
import logging

from pitwall.predict import build_dataset, run_backtest
from pitwall.predict.pipeline import model_factories
from pitwall.sources import F1dbLoader

COLUMNS = ["Moment", "Model", "win_logloss", "podium_logloss", "points_logloss", "rps",
           "winner_hit_rate", "podium_overlap", "n_races"]


def main() -> None:
    logging.basicConfig(level=logging.WARNING, format="%(message)s")
    data = build_dataset(F1dbLoader(), None, None, first_year=2018)
    make = model_factories(n_seeds=3)
    models = [make[n]() for n in ("B0 grid slot", "B1 logistic", "M1 stagewise")]
    result = run_backtest(models, data, seasons=(2025,), log_path=None)
    print(result.summary[[c for c in COLUMNS if c in result.summary]].round(4).to_string(index=False))


if __name__ == "__main__":
    main()
