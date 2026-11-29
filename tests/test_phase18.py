"""Phase 18: U1 options (decay, circuit archetype, overtaking slot curve), the resumable
optimiser and its acceptance gate, leakage and normalisation. Offline, synthetic data."""
import json
import warnings

import numpy as np
import pandas as pd
import pytest

from pitwall.predict import optimize_until_target as opt
from pitwall.predict.backtest import strip_outcomes, walk_forward
from pitwall.predict.models import check_consistency, unified_model
from pitwall.predict.models.base import finish_tensor, pl_loglik_and_grad
from pitwall.predict.models.unified import (
    ARCHETYPE_FEATURES, fit_penalised_plackett_luce, pl_race_loglik_and_grad, race_weights,
)
from pitwall.predict.pipeline import FinalPipeline, PipelineConfig, model_factories
from synthetic_f1 import make_dataset

warnings.filterwarnings("ignore")
FULL = {"l2": 1.0, "smooth": 3.0, "monotone": False, "decay": 3.0, "archetype": True,
        "overtake": True}


@pytest.fixture(scope="module")
def data():
    return make_dataset(seasons=(2023, 2024, 2025), races_per_season=8, n_drivers=10)


# ---------- the maths ----------
def test_per_race_loglik_sums_to_the_plain_one():
    rng = np.random.default_rng(0)
    u = rng.normal(size=(4, 6))
    mask = np.ones_like(u, bool)
    mask[2, 4:] = False
    per_race, grad = pl_race_loglik_and_grad(u, mask)
    total, grad_plain = pl_loglik_and_grad(u, mask)
    assert per_race.sum() == pytest.approx(total)
    assert np.allclose(grad, grad_plain)
    assert np.all(per_race <= 0)                       # log-probabilities


def test_per_race_loglik_is_stable_for_huge_scores():
    u = np.array([[1e4, 0.0, -1e4]])
    per_race, grad = pl_race_loglik_and_grad(u, np.ones_like(u, bool))
    assert np.all(np.isfinite(per_race)) and np.all(np.isfinite(grad))


def test_race_weights_halve_every_half_life():
    races = np.repeat([1, 2], 3)
    finish = np.tile([1.0, 2.0, 3.0], 2)
    dates = np.repeat(pd.to_datetime(["2021-03-01", "2024-03-01"]).to_numpy(), 3)
    w = race_weights(races, finish, dates, half_life_years=3.0)
    assert w[1] == pytest.approx(1.0) and w[0] == pytest.approx(0.5, abs=0.01)
    assert np.allclose(race_weights(races, finish, dates, None), 1.0)


def test_unit_weights_match_unweighted_fit():
    rng = np.random.default_rng(1)
    x = rng.normal(size=(60, 3))
    races, finish = np.repeat(np.arange(10), 6), np.tile(np.arange(1.0, 7.0), 10)
    penalty = np.eye(3)
    a = fit_penalised_plackett_luce(x, races, finish, penalty)
    tensor, mask = finish_tensor(x, races, finish)
    b = fit_penalised_plackett_luce(x, races, finish, penalty, np.ones(len(mask)))
    assert np.allclose(a, b)
    with pytest.raises(ValueError):
        fit_penalised_plackett_luce(x, races, finish, penalty, np.ones(3))


# ---------- the model, every moment ----------
@pytest.mark.parametrize("moment", ["pre", "practice", "quali"])
def test_full_u1_predicts_normalised_probabilities(data, moment):
    rows = data[data["Moment"] == moment]
    train, race = rows[rows["Year"] < 2025], rows[rows["RaceId"] == rows["RaceId"].max()]
    model = unified_model(n_sims=3000, **FULL).fit(train)
    pred = model.predict(strip_outcomes(race))
    check_consistency(pred)
    assert pred["P_win"].sum() == pytest.approx(1.0, abs=1e-6)
    assert pred["P_podium"].sum() == pytest.approx(3.0, abs=1e-6)
    assert ((pred["P_dnf"] >= 0) & (pred["P_dnf"] <= 1)).all()
    base = model.model_
    assert all(f in base.features_ for f in ARCHETYPE_FEATURES)
    assert base.overtake_effects_.shape == base.slot_effects_.shape


def test_prediction_does_not_depend_on_the_race_result(data):
    """Leakage: corrupting THIS race's labels and observations changes nothing."""
    rows = data[data["Moment"] == "quali"]
    train, race = rows[rows["Year"] < 2025], rows[rows["RaceId"] == rows["RaceId"].max()]
    model = unified_model(n_sims=3000, **FULL).fit(train)
    clean = model.predict(strip_outcomes(race))
    poisoned = race.copy()
    poisoned["Finish"] = poisoned["Finish"].to_numpy()[::-1]
    poisoned["Win"] = poisoned["Win"].to_numpy()[::-1]
    again = model.predict(strip_outcomes(poisoned))
    assert np.allclose(clean["P_win"], again["P_win"])


def test_walk_forward_ignores_the_future(data):
    """Leakage: changing every result AFTER a race leaves that race's prediction alone."""
    first_test = data[(data["Year"] == 2024)]["Date"].min()
    changed = data.copy()
    later = changed["Date"] > first_test
    for col in ("Finish", "FinishOrder", "Win", "Podium", "Points"):
        changed.loc[later, col] = changed.loc[later, col].sample(
            frac=1.0, random_state=0).to_numpy()
    model = lambda: unified_model(n_sims=2000, **FULL)  # noqa: E731
    a = walk_forward([model()], data, "quali", (2024,), retrain_every=50)
    b = walk_forward([model()], changed, "quali", (2024,), retrain_every=50)
    first = a["Date"] == first_test
    assert np.allclose(a.loc[first, "P_win"].to_numpy(), b.loc[first, "P_win"].to_numpy())


def test_tuned_factory_reads_the_config_extra():
    tuned = model_factories(1, {"u1": FULL})["U1 tuned"]()
    assert tuned.name == "U1 tuned" and tuned.base().decay == 3.0
    assert model_factories(1)["U1 tuned"]().base().decay is None


def test_pipeline_runs_u1_tuned_at_every_moment(data):
    config = PipelineConfig({m: opt_choice() for m in ("pre", "practice", "quali")},
                            extra={"u1": FULL})
    for moment in ("pre", "practice", "quali"):
        rows = data[(data["Moment"] == moment) & (data["Year"] == 2025)]
        race_id = int(rows["RaceId"].max())
        out = FinalPipeline(config).predict(data[data["Year"] < 2026], race_id, moment)
        check_consistency(out)


def opt_choice():
    from pitwall.predict.pipeline import MomentChoice
    return MomentChoice(["U1 tuned"])


# ---------- the optimiser ----------
def test_candidate_space_is_complete_stable_and_unique():
    cands = opt.candidates()
    assert len(cands) == 144
    assert cands == opt.candidates()                   # fixed order: shards agree
    assert len({opt.candidate_id(c) for c in cands}) == 144


def _cmp(model, grid, high=-0.01, p=0.01):
    v = {"model": model, "grid": grid, "diff": model - grid, "ci_low": high - 0.01,
         "ci_high": high, "dm_p_better": p, "races": 48}
    return {k: dict(v) for k in ("win_logloss", "win_brier", "podium_logloss",
                                  "podium_brier")} | {"winner_hit_rate": 0.5}


def test_walk_forward_gate_needs_every_check():
    assert opt.wf_pass(_cmp(0.09, 0.10))[0]
    ok, why = opt.wf_pass(_cmp(0.11, 0.10))
    assert not ok and any("not lower" in w for w in why)
    ok, why = opt.wf_pass(_cmp(0.09, 0.10, high=0.002))
    assert not ok and any("CI upper" in w for w in why)
    ok, why = opt.wf_pass(_cmp(0.09, 0.10, p=0.2))
    assert not ok and any("Diebold" in w for w in why)


def _result(config, gain, passing):
    grid = 0.10
    moments = {}
    for m in ("pre", "practice", "quali"):
        entry = {"compare": _cmp(grid * (1 - gain), grid), "wf_pass": passing, "why": []}
        if passing:
            entry["cpcv_median"], entry["grid_cpcv_median"] = 0.09, 0.10
        else:
            entry["why"] = ["win_logloss not lower"]
        moments[m] = entry
    r = {"id": opt.candidate_id(config), "config": config, "moments": moments}
    r["objective"] = opt.objective(r)
    return r


@pytest.fixture
def paths(tmp_path, monkeypatch):
    monkeypatch.setattr(opt, "BEST", tmp_path / "best_checkpoint.json")
    monkeypatch.setattr(opt, "REPORT", tmp_path / "opt_report.md")
    monkeypatch.setattr(opt, "FINAL_CONFIG", tmp_path / "final_config.json")
    monkeypatch.setattr(opt, "MARKETS_DIR", tmp_path / "markets")
    return tmp_path


def _shard(folder, results):
    folder.mkdir(parents=True)
    (folder / "grid.json").write_text(json.dumps({"grid_cpcv": {"pre": 0.1}}))
    for r in results:
        (folder / f"{r['id']}.json").write_text(json.dumps(r))


def test_merge_resumes_and_never_touches_final_config_before_the_gate(paths):
    cands = opt.candidates()
    _shard(paths / "s0", [_result(cands[0], 0.02, False), _result(cands[1], 0.05, False)])
    ckpt, log = paths / "opt_checkpoint.json", paths / "experiments.csv"
    assert opt.merge([paths / "s0"], True, ckpt, log) == opt.EXIT_MORE
    state = json.loads(ckpt.read_text())
    assert state["slice"] == 1 and len(state["done"]) == 2
    assert state["best"] == opt.candidate_id(cands[1])
    assert (paths / "best_checkpoint.json").exists()
    assert not (paths / "final_config.json").exists()
    # an empty next slice is an error, not an endless loop
    assert opt.merge([], True, ckpt, log) == opt.EXIT_FAILED
    assert "not yet" in (paths / "opt_report.md").read_text()


def test_merge_writes_final_config_only_when_everything_passes(paths):
    cands = opt.candidates()
    ckpt, log = paths / "opt_checkpoint.json", paths / "experiments.csv"
    _shard(paths / "s0", [_result(cands[0], 0.08, True)])
    assert opt.merge([paths / "s0"], False, ckpt, log) != opt.EXIT_PASSED  # tests failed
    assert not (paths / "final_config.json").exists()
    assert opt.merge([paths / "s0"], True, ckpt, log) == opt.EXIT_PASSED
    final = json.loads((paths / "final_config.json").read_text())
    assert final["extra"]["u1"] == cands[0]
    assert {c["models"][0] for c in final["moments"].values()} == {"U1 tuned"}


def test_market_status_is_honest_about_missing_prices(tmp_path):
    assert opt.market_status(folder=tmp_path).startswith("not evaluated")
    (tmp_path / "2025-24.csv").write_text("x")
    assert opt.market_status(folder=tmp_path).startswith("data present")


def test_per_race_brier_matches_by_hand():
    preds = pd.DataFrame({"RaceId": [1, 1, 2, 2], "P_win": [0.8, 0.2, 0.5, 0.5],
                          "Win": [1, 0, 0, 1], "P_podium": [1, 1, 1, 1],
                          "Podium": [1, 1, 1, 1]})
    b = opt.per_race_brier(preds)
    assert b.loc[1] == pytest.approx(0.04) and b.loc[2] == pytest.approx(0.25)
