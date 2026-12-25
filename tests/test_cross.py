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


def test_extended_features_use_only_earlier_races():
    import pandas as pd

    from pitwall.predict.dataset import EXTENDED, feature_columns
    from pitwall.predict.features import add_extended_features
    rows = []
    for r in range(4):
        for d, (team, fin, grid) in enumerate([("t", 1, 1), ("t", 2, 3), ("u", 3, 2), ("u", 4, 4)]):
            rows.append({"RaceId": r, "Date": pd.Timestamp(2025, 3, 1) + pd.Timedelta(days=7 * r),
                         "DriverId": f"d{d}", "TeamId": team, "Finish": float(fin),
                         "FinishForAverage": float(fin), "Grid": float(grid)})
    df = add_extended_features(pd.DataFrame(rows))
    first = df[df["RaceId"] == 0]
    assert first["driver_win_rate_10"].isna().all()           # nothing known yet
    assert first["team_best_finish_3"].isna().all()
    later = df[(df["RaceId"] == 3) & (df["DriverId"] == "d0")].iloc[0]
    assert later["driver_win_rate_10"] == 1.0 and later["teammate_ahead_rate_10"] == 1.0
    assert later["driver_avg_grid_5"] == 1.0 and later["team_best_finish_3"] == 1.0
    flipped = pd.DataFrame(rows)
    flipped.loc[flipped["RaceId"] == 3, "Finish"] = flipped.loc[flipped["RaceId"] == 3, "Finish"][::-1].to_numpy()
    flipped["FinishForAverage"] = flipped["Finish"]
    again = add_extended_features(flipped)
    same = df["RaceId"] == 3
    assert df.loc[same, "driver_win_rate_10"].equals(again.loc[same, "driver_win_rate_10"])
    assert feature_columns("quali", extended=True)[-2:] == EXTENDED["quali"][-2:]
    assert "grid_log" not in feature_columns("pre", extended=True)


@pytest.mark.parametrize("name", ["F1 M1sw+ext", "F2 B1sw+ext", "F3 T1+ext", "F4 stack ext",
                                  "K1 stack M1ext+slot", "K2 stack M1ext2+slot",
                                  "K3 stack M1+B1+slot", "K4 stack M1+slot fine",
                                  "L1 stack M1ext+B1ext+slot", "L2 K1 fine", "L3 T1 on K1 stack"])
def test_extended_models_run(data, name):
    rows = data[data["Moment"] == "quali"]
    last = rows["RaceId"].max()
    train, race = rows[rows["RaceId"] != last], rows[rows["RaceId"] == last].drop(columns=["Finish"])
    check_consistency(model_factories(1)[name]().fit(train).predict(race))


def test_level2_features_are_past_only():
    import pandas as pd

    from pitwall.predict.dataset import feature_columns
    from pitwall.predict.features import add_extended_features
    rows = []
    for r in range(3):
        for d, (team, fin, grid) in enumerate([("t", 1, 3), ("u", 2, 1)]):
            rows.append({"RaceId": r, "Year": 2025, "Date": pd.Timestamp(2025, 3, 1 + 7 * r),
                         "DriverId": f"d{d}", "TeamId": team, "Finish": float(fin),
                         "FinishForAverage": float(fin), "Grid": float(grid),
                         "Points": 25.0 if fin == 1 else 18.0, "champ_points_before": 25.0 * r})
    df = add_extended_features(pd.DataFrame(rows))
    first = df[df["RaceId"] == 0]
    assert first["driver_places_gained_10"].isna().all() and (first["team_season_share"] == 0).all()
    d0 = df[(df["RaceId"] == 2) & (df["DriverId"] == "d0")].iloc[0]
    assert d0["driver_places_gained_10"] == 2.0
    assert d0["team_season_share"] == pytest.approx(50 / 86)
    assert "grid_x_overtaking" in feature_columns("quali", 2)
    assert "grid_x_overtaking" not in feature_columns("practice", 2)
