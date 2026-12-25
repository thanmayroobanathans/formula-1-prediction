"""Cross-target models (X1-X4): the best of Phases 16-29 combined."""
import warnings

import numpy as np
import pytest

from pitwall.predict.models import check_consistency
from pitwall.predict.models.base import simulate_positions_staged
from pitwall.predict.models.cross import TEAM_SDS, StagewiseTeamModel
from pitwall.predict.models.logistic import LogisticModel
from pitwall.predict.pipeline import model_factories
from synthetic_f1 import make_dataset

warnings.filterwarnings("ignore")


@pytest.fixture(scope="module")
def data():
    return make_dataset(seasons=(2023, 2024, 2025), races_per_season=6, n_drivers=10)


def test_team_shock_keeps_tables_valid_and_links_team_mates():
    scores, dnf = np.zeros(4), np.zeros(4)
    teams = np.array(["a", "a", "b", "b"])
    mult = np.ones(4)

    def together(sd):
        rng = np.random.default_rng(0)
        pos = simulate_positions_staged(scores, dnf, 20000, rng, mult, teams=teams, team_sd=sd)
        assert np.allclose(pos.sum(axis=1), 1) and np.allclose(pos.sum(axis=0), 1)
        return pos[0, :2].sum() * pos[1, :2].sum()

    plain = simulate_positions_staged(scores, dnf, 1000, np.random.default_rng(0), mult)
    same = simulate_positions_staged(scores, dnf, 1000, np.random.default_rng(0), mult,
                                     teams=teams, team_sd=0.0)
    assert np.allclose(plain, same)                    # team_sd 0 changes nothing
    assert together(2.0) == pytest.approx(together(0.0), abs=0.05)


def test_x1_fits_team_sd_out_of_fold_and_predicts(data):
    rows = data[data["Moment"] == "pre"]
    last = rows["RaceId"].max()
    train, race = rows[rows["RaceId"] != last], rows[rows["RaceId"] == last].drop(columns=["Finish"])
    model = StagewiseTeamModel(LogisticModel, "X-test", tune_sims=300, n_sims=2000).fit(train)
    assert model.team_sd_ in TEAM_SDS
    check_consistency(model.predict(race))
    assert model.params()["team_sd"] == model.team_sd_
    with_dnf = StagewiseTeamModel(LogisticModel, "X-dnf", tune_sims=300, n_sims=2000,
                                  reliability=True).fit(train)
    check_consistency(with_dnf.predict(race))


def test_cross_models_are_registered():
    names = model_factories(1)
    for n in ("X1 M1sw+team", "X2 M1sw+team+DNF", "X3 Hedge stagewise", "X4 Hedge grid"):
        assert n in names


@pytest.mark.parametrize("name", ["X5 M1sw fine", "X6 stack M1+B1", "X7 slot sw",
                                  "X8 stack M1+slot"])
@pytest.mark.parametrize("moment", ["pre", "quali"])
def test_round2_models_predict_valid_tables(data, name, moment):
    rows = data[data["Moment"] == moment]
    last = rows["RaceId"].max()
    train, race = rows[rows["RaceId"] != last], rows[rows["RaceId"] == last].drop(columns=["Finish"])
    model = model_factories(1)[name]().fit(train)
    check_consistency(model.predict(race))
    assert model.params()["stages"]


def test_stacked_scores_report_their_weights(data):
    from pitwall.predict.models.cross import SlotScores, StackedScores
    rows = data[data["Moment"] == "quali"]
    stack = StackedScores((LogisticModel, SlotScores)).fit(rows)
    assert len(stack.params()["weights"]) == 2
    s = stack.race_scores(rows[rows["RaceId"] == rows["RaceId"].max()])
    assert s.spread is None and ((s.p_dnf > 0) & (s.p_dnf < 1)).all()
