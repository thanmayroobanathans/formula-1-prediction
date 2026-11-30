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
    assert len(cands) == 144 + 24
    assert cands == opt.candidates()                   # fixed order: shards agree
    assert len({opt.candidate_id(c) for c in cands}) == len(cands)
    first = [c for c in cands[:144]]
    assert all("pace_grid" not in c and "wet" not in c for c in first)   # old ids kept
    assert all(c.get("pace_grid") or c.get("wet") for c in cands[144:])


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


# ---------- Phase 18 data fixes: racing laps, fuel + tyre, bootstrap, explanations ----------
from pitwall.analysis import (  # noqa: E402
    block_bootstrap_samples, bootstrap_ci, degradation_table, fit_fuel_tyre, fuel_sensitivity,
    racing_laps,
)
from pitwall.core import Laps  # noqa: E402
from pitwall.sources.livetiming import track_status_by_lap  # noqa: E402


def _field(n_laps=20, deg=0.05, slow_laps=(), slow=1.4, status=None, extra=None):
    rows = []
    for d, base in (("ALP", 90.0), ("BRA", 90.5), ("CHA", 91.0)):
        for lap in range(1, n_laps + 1):
            t = base + deg * lap
            if lap in slow_laps:
                t *= slow
            row = {"Driver": d, "DriverId": d.lower(), "Team": "T", "TeamId": "t",
                   "LapNumber": lap, "LapTimeSeconds": t, "Stint": 1,
                   "PitInLap": False, "PitOutLap": False}
            if status is not None:
                row["TrackStatus"] = status.get(lap, "1")
            if extra:
                row.update(extra(d, lap, row))
            rows.append(row)
    return Laps(rows)


def test_safety_car_laps_go_without_live_timing():
    laps = racing_laps(_field(slow_laps=(8, 9)))
    assert not set(laps["LapNumber"]) & {8, 9, 10}      # SC laps + 1 restart lap


def test_long_high_degradation_stint_is_kept_unlike_the_107_rule():
    laps = _field(n_laps=25, deg=0.4)
    assert laps.pick_quicklaps()["LapNumber"].max() < 25  # the 107% rule cuts the stint
    assert racing_laps(laps)["LapNumber"].max() == 25


def test_yellow_flag_lap_within_107_percent_is_removed_with_track_status():
    laps = _field(slow_laps=(5,), slow=1.04, status={5: "12"})
    assert 5 in set(laps.pick_quicklaps()["LapNumber"])   # 107% keeps it
    kept = set(racing_laps(laps)["LapNumber"])
    assert 5 not in kept and 6 not in kept and 4 in kept


def test_traffic_lap_is_an_outlier_only_for_pace():
    def traffic(d, lap, row):
        return {"LapTimeSeconds": row["LapTimeSeconds"] + 1.5} if (d, lap) == ("ALP", 7) else {}
    laps = _field(extra=traffic)
    alp = racing_laps(laps).pick_drivers("ALP")
    assert 7 not in set(alp["LapNumber"])
    assert 7 in set(racing_laps(laps, outliers=False).pick_drivers("ALP")["LapNumber"])


def test_wet_laps_and_a_slow_first_lap_are_set_apart():
    def wet(d, lap, row):
        out = {"Compound": "INTERMEDIATE" if lap > 15 else "MEDIUM"}
        if lap == 1:
            out["LapTimeSeconds"] = row["LapTimeSeconds"] + 4.0
        return out
    kept = set(racing_laps(_field(extra=wet), outliers=False)["LapNumber"])
    assert 1 not in kept and not kept & set(range(16, 21)) and 2 in kept


def test_status_change_near_a_lap_boundary_marks_both_laps():
    starts = {1: 0.0, 2: 100.0, 3: 200.0}
    changes = [(0.0, "1"), (99.7, "4"), (150.0, "1")]
    assert track_status_by_lap(starts, changes) == {1: "14", 2: "41", 3: "1"}
    changes = [(0.0, "1"), (100.3, "4"), (150.0, "1")]
    assert track_status_by_lap(starts, changes)[1] == "1"
    assert track_status_by_lap(starts, changes, jitter=0.5)[1] == "14"


def _fuel_laps(alpha=0.06, wear=0.08, used_start=0):
    """One driver, two stints on the SAME compound, the second on used tyres."""
    rows = []
    for lap in range(1, 41):
        stint = 1 if lap <= 20 else 2
        age = lap if stint == 1 else lap - 20 + used_start
        t = 90.0 + wear * age - alpha * (lap - 1)
        rows.append({"Driver": "ALP", "DriverId": "alp", "Team": "T", "TeamId": "t",
                     "LapNumber": lap, "LapTimeSeconds": t, "Stint": stint,
                     "PitInLap": lap == 20, "PitOutLap": lap == 21, "Compound": "HARD",
                     "TyreLife": float(age)})
    return Laps(rows)


def test_joint_fuel_and_tyre_fit_recovers_both_slopes():
    fit = fit_fuel_tyre(_fuel_laps(used_start=5))
    assert fit.alpha == pytest.approx(0.06, abs=3 * fit.alpha_sd + 1e-3)
    assert fit.identified
    assert fit.wear["Wear"].iloc[0] == pytest.approx(0.08, abs=0.01)


def test_fuel_is_not_identified_from_one_stint_and_says_so():
    laps = _fuel_laps()
    one = Laps(laps[laps["Stint"] == 1])
    fit = fit_fuel_tyre(one)
    assert not fit.identified                          # the prior decides, honestly


def test_fuel_sensitivity_reports_stability():
    table = fuel_sensitivity(_field(n_laps=20, deg=0.05), slopes=(0.02, 0.05, 0.08))
    assert len(table) == 3
    assert (table["PaceOrderSpearman"] > 0.99).all()   # the pace order does not depend on it
    assert degradation_table(_fuel_laps(), "estimate").shape[0] >= 1


def test_block_bootstrap_is_wider_for_correlated_laps():
    rng = np.random.default_rng(0)
    x = np.zeros(200)
    for i in range(1, 200):
        x[i] = 0.9 * x[i - 1] + rng.normal(0, 0.1)
    iid = block_bootstrap_samples(x, None, np.mean, 4000, 1, np.random.default_rng(1))
    blocks = block_bootstrap_samples(x, None, np.mean, 4000, 10, np.random.default_rng(1))
    assert blocks.std() > 1.5 * iid.std()
    assert bootstrap_ci([90.0] * 10, block=None) == (90.0, 90.0, 90.0)


def test_factor_table_signs_and_sum_reconcile(data):
    from pitwall.predict.models import LogisticModel
    from pitwall.report.build import explain_scores
    rows = data[data["Moment"] == "quali"]
    model = LogisticModel(n_sims=1000).fit(rows[rows["Year"] < 2025])
    race = rows[rows["RaceId"] == rows["RaceId"].max()]
    table = explain_scores(model, race)
    parts, total = table["rows"][:-1], table["rows"][-1]
    assert sum(r["value"] for r in parts) == pytest.approx(total["value"], abs=1e-9)
    for r in table["rows"]:
        if abs(r["value"]) >= 5e-3:
            assert r["direction"] == ("helps" if r["value"] > 0 else "hurts")
    assert total["value"] >= 0                         # the favourite is above the field


# ---------- Phase 18b: pace x grid, wet sharpness ----------
@pytest.mark.parametrize("moment", ["pre", "practice", "quali"])
def test_pace_grid_and_wet_options_fit_and_predict(data, moment):
    from pitwall.predict.models.unified import PACE_GRID_FEATURES
    rows = data[data["Moment"] == moment].copy()
    wet_ids = rows["RaceId"].drop_duplicates().iloc[::3]
    rows.loc[rows["RaceId"].isin(wet_ids), "rain_forecast_mm"] = 5.0
    train, race = rows[rows["Year"] < 2025], rows[rows["RaceId"] == rows["RaceId"].max()]
    model = unified_model(n_sims=2000, **FULL, pace_grid=True, wet=True).fit(train)
    base = model.model_
    assert all(f in base.features_ for f in PACE_GRID_FEATURES)
    assert 0.25 <= base.wet_scale_ <= 1.5
    pred = model.predict(strip_outcomes(race))
    check_consistency(pred)


def test_wet_race_detection_uses_only_moment_information():
    from pitwall.predict.models.unified import wet_races
    rows = pd.DataFrame({"RaceId": [1, 1, 2, 2, 3, 3],
                         "rain_forecast_mm": [0.0, 0.0, 2.0, 2.0, 0.5, 0.5],
                         "wet_quali": [0, 0, 0, 0, 1, 1]})
    assert wet_races(rows, "pre") == {2}                # wet_quali is ignored before quali
    assert wet_races(rows, "quali") == {2, 3}


def test_factor_table_reconciles_for_every_driver(data):
    from pitwall.predict.models import LogisticModel
    from pitwall.report.build import factor_table
    rows = data[data["Moment"] == "quali"]
    model = LogisticModel(n_sims=1000).fit(rows[rows["Year"] < 2025])
    race = rows[rows["RaceId"] == rows["RaceId"].max()]
    table = factor_table(model, race)
    assert len(table["drivers"]) == len(race) and len(table["features"]) == len(table["weights"])
    for d in table["drivers"]:
        assert sum(d["parts"]) + d["other"] == pytest.approx(d["total"], abs=1e-3)
    totals = [d["total"] for d in table["drivers"]]
    assert totals == sorted(totals, reverse=True)           # strongest first
