"""Optuna settings reach the model factories only through PITWALL_GBM_PARAMS."""
import json

from pitwall.predict.pipeline import model_factories
from pitwall.predict.tune_gbm import PARAMS_ENV, tuned_params


def test_tuned_params_are_read_from_env(tmp_path, monkeypatch):
    path = tmp_path / "tuned.json"
    path.write_text(json.dumps({"B3 XGBoost": {"max_depth": 3, "n_estimators": 120,
                                               "_win_logloss": 0.14}}))
    monkeypatch.setenv(PARAMS_ENV, str(path))
    assert tuned_params("B3 XGBoost")["max_depth"] == 3
    model = model_factories(1)["B3 XGBoost"]()
    assert (model.max_depth, model.n_estimators) == (3, 120)
    assert model_factories(1)["B4 CatBoost"]().max_depth == 4  # untouched default


def test_no_env_means_defaults(monkeypatch):
    monkeypatch.delenv(PARAMS_ENV, raising=False)
    assert tuned_params("B2 LightGBM") == {}
    assert model_factories(1)["B2 LightGBM"]().n_estimators == 300
