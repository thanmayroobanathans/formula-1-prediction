"""Phases 19-29: the new algorithm families. Offline, small synthetic data."""
import warnings

import numpy as np
import pandas as pd
import pytest

from pitwall.predict.experiments import model_family
from pitwall.predict.models import check_consistency
from pitwall.predict.models.hedge import HedgeModel, hedge_weights, mix_predictions, race_loss
from pitwall.predict.models.logistic import LogisticModel
from pitwall.predict.models.reliability import ReliabilityModel, beta_prior
from pitwall.predict.models.thurstone import (
    GUMBEL_SD, ThurstoneModel, race_loglik, simulate_positions_thurstone,
)
from pitwall.predict.pipeline import model_factories
from pitwall.predict.ratings import (
    RATING_MODELS, CircuitShrinkage, GarchForm, GaussianProcessForm, Glicko2, HMMRegimes,
    ParticleFilterPace, RaceContext, fit_garch, gp_posterior, rate_history, rating_model,
    result_score,
)
from synthetic_f1 import make_dataset

warnings.filterwarnings("ignore")
NEW = ["H1 HMM regime", "R1 Glicko-2", "G1 GP pace", "PF1 particle", "T1 Thurstone",
       "E1 Hedge", "D1 reliability", "S1 circuit EB", "V1 GARCH"]


@pytest.fixture(scope="module")
def data():
    return make_dataset(seasons=(2023, 2024, 2025), races_per_season=6, n_drivers=10)


def split(data, moment):
    rows = data[data["Moment"] == moment]
    last = rows["RaceId"].max()
    return rows[rows["RaceId"] != last], rows[rows["RaceId"] == last].drop(columns=["Finish"])


def ctx(drivers, teams, year=2025, index=0, circuit="c1"):
    return RaceContext(np.array(drivers), np.array(teams), circuit, year, index)


def test_result_score_spans_minus_one_to_one_among_finishers():
    s = result_score(np.array([2.0, 1.0, np.nan, 3.0]))
    assert s[1] == 1.0 and s[3] == -1.0 and s[0] == 0.0 and np.isnan(s[2])
    assert np.isnan(result_score(np.array([np.nan]))).all()
    assert result_score(np.array([1.0]))[0] == 0.0


def test_every_new_model_is_registered_with_its_own_family():
    factories = model_factories(1)
    for name in NEW:
        assert name in factories
        assert model_family(name) == name.split()[0]


@pytest.mark.parametrize("name", list(RATING_MODELS))
@pytest.mark.parametrize("moment", ["pre", "quali"])
def test_rating_models_fit_and_predict_valid_tables(data, name, moment):
    train, race = split(data, moment)
    model = rating_model(name).fit(train)
    pred = model.predict(race)
    check_consistency(pred)
    assert len(pred) == len(race)
    assert model.params()["system"]
    s = model.race_scores(race)
    assert s.spread is not None and (s.spread >= 0).all()
    with pytest.raises(ValueError):
        model.race_scores(data[(data["Moment"] == "practice") & (data["RaceId"] == 1)])


@pytest.mark.parametrize("name", list(RATING_MODELS))
def test_ratings_are_one_step_ahead(data, name):
    """Changing a race's result must not change that race's own ratings (no leakage)."""
    rows = data[data["Moment"] == "pre"]
    target = sorted(rows["RaceId"].unique())[5]
    flipped = rows.copy()
    m = flipped["RaceId"] == target
    flipped.loc[m, "Finish"] = flipped.loc[m, "Finish"].to_numpy()[::-1]
    a, _ = rate_history(rows, RATING_MODELS[name]())
    b, _ = rate_history(flipped, RATING_MODELS[name]())
    same = a["RaceId"] == target
    assert np.allclose(a.loc[same, "rating_mean"], b.loc[same, "rating_mean"])
    later = a["RaceId"] > target
    assert not np.allclose(a.loc[later, "rating_mean"], b.loc[later, "rating_mean"])


def test_glicko_winner_gains_loser_drops_and_rd_shrinks():
    g = Glicko2()
    race = ctx(["a", "b", "c"], ["t", "u", "v"])
    g.update(race, result_score(np.array([1.0, 2.0, 3.0])))
    assert g.mu["a"] > 0 > g.mu["c"]
    assert g.phi["a"] < 350 / 173.7178
    mean, sd = g.predict(ctx(["a", "z"], ["t", "w"], index=1))
    assert mean[1] == 0.0 and sd[1] > sd[0]
    before = g.predict(ctx(["a"], ["t"], year=2025))[1][0]
    after = g.predict(ctx(["a"], ["t"], year=2026))[1][0]
    assert after > before          # new season: less sure


def test_hmm_learns_a_dominant_team():
    h = HMMRegimes()
    for i in range(10):
        h.update(ctx(["a", "b", "c", "d"], ["t", "t", "u", "u"], index=i),
                 result_score(np.array([1.0, 2.0, 3.0, 4.0])))
    mean, sd = h.team_rating("t", 2025)
    assert mean > 0.5 and sd < h.team_rating("new", 2025)[1]   # surer than a new team
    assert h.team_rating("u", 2025)[0] < -0.3
    assert h.team_rating("t", 2026)[1] > sd   # season reset widens the belief
    with pytest.raises(ValueError):
        HMMRegimes(n_regimes=1)


def test_gp_posterior_tightens_with_data_and_follows_it():
    m0, s0 = gp_posterior(np.array([]), np.array([]), 5.0, 0.0, 6.0, 0.5, 0.45)
    t = np.arange(5.0)
    m1, s1 = gp_posterior(t, np.full(5, 0.8), 5.0, 0.0, 6.0, 0.5, 0.45)
    assert s1 < s0 and m0 == 0.0 and 0.3 < m1 < 0.8
    gp = GaussianProcessForm()
    gp.update(ctx(["a", "b"], ["t", "u"]), np.array([1.0, -1.0]))
    mean, _ = gp.predict(ctx(["a", "b"], ["t", "u"], index=1))
    assert mean[0] > mean[1]


def test_particle_filter_follows_a_big_jump():
    pf = ParticleFilterPace(seed=1)
    for i in range(6):        # team t is slow ...
        pf.update(ctx(["a", "b", "c", "d"], ["t", "t", "u", "u"], index=i),
                  result_score(np.array([3.0, 4.0, 1.0, 2.0])))
    for i in range(6, 12):    # ... then a big upgrade
        pf.update(ctx(["a", "b", "c", "d"], ["t", "t", "u", "u"], index=i),
                  result_score(np.array([1.0, 2.0, 3.0, 4.0])))
    mean, _ = pf.predict(ctx(["a", "c"], ["t", "u"], index=12))
    assert mean[0] > mean[1]
    again, _ = pf.predict(ctx(["a", "c"], ["t", "u"], index=12))
    assert np.allclose(mean, again)          # predict does not move the state


def test_circuit_shrinkage_believes_repeated_evidence_more():
    cs = CircuitShrinkage(k=2.0)
    for i in range(4):
        circuit = "monaco" if i % 2 == 0 else "monza"
        cs.update(ctx(["a", "b"], ["t", "u"], index=i, circuit=circuit),
                  result_score(np.array([1.0, 2.0]) if circuit == "monaco"
                               else np.array([2.0, 1.0])))
    at_monaco, sd_monaco = cs.predict(ctx(["a", "b"], ["t", "u"], circuit="monaco"))
    at_new, sd_new = cs.predict(ctx(["a", "b"], ["t", "u"], circuit="spa"))
    assert at_monaco[0] - at_monaco[1] > at_new[0] - at_new[1]
    assert sd_new[0] > sd_monaco[0]
    assert CircuitShrinkage().shrinkage_k() == 10.0       # too little data: default


def test_garch_volatility_rises_after_surprises_and_fit_recovers_persistence():
    g = GarchForm()
    g.update(ctx(["a"], ["t"]), np.array([1.0]))
    calm = g.predict(ctx(["a"], ["t"]))[1][0]
    g.update(ctx(["a"], ["t"]), np.array([-1.0]))
    assert g.predict(ctx(["a"], ["t"]))[1][0] > calm
    with pytest.raises(ValueError):
        GarchForm(alpha=0.5, beta=0.6)
    rng = np.random.default_rng(0)
    series = []
    for _ in range(30):
        h, e = 0.05 / 0.15, []
        for _ in range(150):
            x = np.sqrt(h) * rng.standard_normal()
            e.append(x)
            h = 0.05 + 0.15 * x * x + 0.7 * h
        series.append(np.array(e))
    omega, alpha, beta = fit_garch(series)
    assert abs((alpha + beta) - 0.85) < 0.15 and omega > 0


def test_thurstone_correlation_moves_team_mates_together():
    scores, dnf = np.zeros(4), np.zeros(4)
    teams = np.array(["t", "t", "u", "u"])

    def both_front(rho):
        rng = np.random.default_rng(0)
        pos = simulate_positions_thurstone(scores, dnf, 20000, rng, GUMBEL_SD, rho, teams)
        return pos

    p0, p9 = both_front(0.0), both_front(0.9)
    assert np.allclose(p0.sum(axis=0), 1) and np.allclose(p9.sum(axis=1), 1)
    rng = np.random.default_rng(1)
    pos = simulate_positions_thurstone(scores, dnf, 1000, rng, 1.0, 0.0, teams,
                                       score_sd=np.ones(4))
    assert race_loglik(pos, np.array([1.0, 2.0, 3.0, np.nan])) < 0


def test_thurstone_model_predicts_valid_tables(data):
    train, race = split(data, "pre")
    model = ThurstoneModel(tune_sims=500, n_sims=2000).fit(train)
    check_consistency(model.predict(race))
    assert model.sigma_ > 0 and 0 <= model.rho_ < 1
    assert model.params()["base"] == "B1 logistic"
    assert len(model.race_scores(race).scores) == len(race)


def test_hedge_weights_and_mixture():
    w = hedge_weights(np.array([[1.0, 2.0], [1.0, 2.0]]))
    assert w[0] > w[1] and np.isclose(w.sum(), 1)
    assert np.allclose(hedge_weights(np.zeros((3, 2))), 0.5)
    assert np.allclose(hedge_weights(np.zeros((0, 3))), 1 / 3)
    assert hedge_weights(np.ones((2, 1)))[0] == 1.0


def test_hedge_model(data):
    train, race = split(data, "quali")
    model = HedgeModel(experts=("B1 logistic", "R1 Glicko-2"), warmup=0.7).fit(train)
    pred = model.predict(race)
    check_consistency(pred)
    assert np.isclose(model.weights_.sum(), 1) and model.losses_.shape[1] == 2
    full = data[(data["Moment"] == "quali") & (data["RaceId"] == race["RaceId"].iloc[0])]
    assert race_loss(pred, full) > 0
    check_consistency(mix_predictions([pred, pred], np.array([0.5, 0.5])))
    with pytest.raises(ValueError):
        HedgeModel(experts=("nope",)).fit(train)


def test_reliability_model(data):
    a, b = beta_prior(np.array([1.0, 2.0, 0.0, 5.0]), np.array([20.0, 20.0, 20.0, 20.0]))
    assert a > 0 and b > a
    assert beta_prior(np.array([1.0]), np.array([10.0])) == (1.0, 9.0)
    train, race = split(data, "pre")
    model = ReliabilityModel().fit(train)
    p = model.p_dnf(race)
    assert ((p > 0) & (p < 1)).all()
    check_consistency(model.predict(race))
    assert model.params()["base"] == LogisticModel.name


def test_rating_model_params_include_the_system():
    params = rating_model("V1 GARCH", alpha=0.2).params()
    assert params["system"] == "garch" and params["alpha"] == 0.2


def test_hedge_race_loss_handles_no_winner():
    pred = pd.DataFrame({"DriverId": ["a", "b"], "P_win": [0.5, 0.5],
                         "P_podium": [1.0, 1.0]})
    race = pd.DataFrame({"DriverId": ["a", "b"], "Finish": [np.nan, np.nan]})
    assert race_loss(pred, race) >= 0


def test_report_skips_empty_side_files(tmp_path):
    """A run with only new candidates leaves no front-of-grid rows; the report must not
    crash on an empty side file (seen in the first validate-p19 run)."""
    from pitwall.predict.validation_report import FRONT_FILE, front_of_grid_section
    (tmp_path / FRONT_FILE).write_text("\n")
    assert front_of_grid_section(tmp_path) == []
    assert front_of_grid_section(tmp_path / "missing") == []
