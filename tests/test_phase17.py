"""Phase 17: U1, one model for every moment (slot effects + strength + stage sharpness).
Offline, small synthetic data."""
import json
import warnings

import numpy as np
import pytest

from pitwall import cli
from pitwall.predict import unified_search
from pitwall.predict.experiments import model_family
from pitwall.predict.models import UnifiedModel, check_consistency, unified_model
from pitwall.predict.models.unified import slot_penalty
from pitwall.predict.pipeline import model_factories
from synthetic_f1 import make_dataset

warnings.filterwarnings("ignore")


def test_slot_penalty_is_smooth_and_positive_definite():
    p = slot_penalty(6, smooth=10.0)
    assert np.allclose(p, p.T)
    assert np.linalg.eigvalsh(p).min() > 0
    line = np.arange(6.0)                     # a straight line has no 2nd differences
    assert line @ (p - 1e-3 * np.eye(6)) @ line == pytest.approx(0.0, abs=1e-9)


@pytest.mark.parametrize("moment", ["pre", "practice", "quali"])
def test_unified_fits_and_predicts_every_moment(moment):
    data = make_dataset(seasons=(2023, 2024, 2025), races_per_season=8, n_drivers=10)
    rows = data[data["Moment"] == moment]
    train, race = rows[rows["Year"] < 2025], rows[rows["RaceId"] == rows["RaceId"].max()]
    model = unified_model(n_sims=3000).fit(train)
    pred = model.predict(race)
    check_consistency(pred)
    assert model.name == "U1 unified"
    base = model.model_
    assert isinstance(base, UnifiedModel) and len(base.slot_curve()) == base.max_slot
    assert "smooth" in model.params()["base"]


def test_unified_is_registered_and_its_own_family():
    assert "U1 unified" in model_factories(n_seeds=1) and "U1 unified" in cli.MODEL_CHOICES
    assert model_family("U1 unified") == "U1"


def test_search_configs_and_report(tmp_path, monkeypatch):
    assert len(unified_search.CONFIGS) == 18
    monkeypatch.setattr(unified_search, "BEST", tmp_path / "best.json")
    metrics = {"win_logloss": 0.048, "podium_logloss": 0.2, "dnf_logloss": 0.3,
               "winner_hit_rate": 0.6, "n_races": 24}
    result = {"moment": "quali", "config": unified_search.CONFIGS[0],
              "wf_2025": metrics, "wf_2024_25": metrics,
              "cpcv_win": {"Median": 0.1}, "cpcv_podium": {"Median": 0.2}}
    path = tmp_path / "r.json"
    path.write_text(json.dumps(result))
    text = unified_search.report([path])
    assert "2.000x the grid" in text and "goal 100x" in text
    assert json.loads((tmp_path / "best.json").read_text())["quali"] == result["config"]
