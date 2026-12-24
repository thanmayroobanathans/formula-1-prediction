"""Phases 25 (conformal), 26 (risk), 30 (release of 2026), 31 (availability),
32 (in-race model) and 33 (strategy Monte Carlo). Offline."""
import json
import warnings

import numpy as np
import pandas as pd
import pytest

from pitwall import cli
from pitwall.market.risk import (
    cvar, cvar_limited_stakes, drawdown_probability, outcome_returns,
)
from pitwall.predict import availability, backtest
from pitwall.predict.backtest import LockedSeasonError, check_lock, released_seasons
from pitwall.predict.conformal import (
    conformal_quantile, coverage, fit_position_intervals, position_intervals, win_set,
    winner_scores,
)
from pitwall.predict.inrace import InRaceParams, race_timeline, win_probabilities
from pitwall.predict.models import check_consistency
from pitwall.predict.models.logistic import LogisticModel
from pitwall.predict.pipeline import FinalPipeline, MomentChoice, PipelineConfig
from pitwall.strategy import RaceConfig, Strategy, candidate_strategies, simulate, summarise
from pitwall.strategy.runner import merge, run_shard, table, write_report
from synthetic_f1 import make_dataset

warnings.filterwarnings("ignore")


# ---------- Phase 25: conformal ----------
def fake_history(n_races=200, n=10, seed=0):
    rng = np.random.default_rng(seed)
    rows = []
    for r in range(n_races):
        skill = rng.normal(0, 1, n)
        finish = np.argsort(np.argsort(-(skill + rng.normal(0, 1, n)))) + 1
        p = np.exp(skill * 1.2)
        p /= p.sum()
        expected = np.argsort(np.argsort(-skill)) + 1
        rows.append(pd.DataFrame({"RaceId": r, "Driver": [f"D{i}" for i in range(n)],
                                  "P_win": p, "ExpectedPosition": expected.astype(float),
                                  "Finish": finish.astype(float)}))
    return pd.concat(rows, ignore_index=True)


def test_conformal_quantile_finite_sample():
    assert conformal_quantile(np.arange(1, 10.0), 0.1) == 9.0
    assert conformal_quantile(np.arange(1, 5.0), 0.1) == np.inf
    assert conformal_quantile(np.array([]), 0.1) == np.inf


def test_conformal_coverage_meets_the_target():
    result = coverage(fake_history(), alpha=0.1)
    assert result["win_set_coverage"] >= 0.84
    assert result["position_coverage"] >= 0.86
    assert 1 <= result["mean_win_set_size"] < 10


def test_win_set_and_intervals():
    h = fake_history(50)
    q = conformal_quantile(winner_scores(h), 0.2)
    race = h[h["RaceId"] == 0]
    chosen = win_set(race, q)
    assert chosen[0] == race.sort_values("P_win").iloc[-1]["Driver"]
    iv = position_intervals(race, fit_position_intervals(h, 0.2))
    assert (iv["PosLow"] <= iv["ExpectedPosition"]).all()
    assert (iv["PosHigh"] <= len(race)).all()


# ---------- Phase 26: risk ----------
def test_cvar_of_a_single_bet_is_exact():
    # one ticket of 10% at odds 3 on a 40% driver: lose 10% with prob 0.6
    assert np.allclose(outcome_returns(np.array([0.1]), np.array([3.0])), [0.2, -0.1])
    assert cvar(np.array([0.1]), np.array([0.4]), np.array([3.0]), 0.05) == pytest.approx(0.1)
    assert cvar(np.array([0.0]), np.array([0.4]), np.array([3.0])) == pytest.approx(0.0)


def test_cvar_limit_scales_kelly_down():
    p, odds = np.array([0.5, 0.3]), np.array([3.0, 4.0])
    loose = cvar_limited_stakes(p, odds, max_cvar=1.0)
    tight = cvar_limited_stakes(p, odds, max_cvar=0.01)
    assert loose.sum() > tight.sum() > 0
    assert cvar(tight, p, odds) == pytest.approx(0.01, rel=1e-6)


def test_drawdown_probability_grows_with_stake():
    p, odds = np.array([0.5]), np.array([2.2])
    small = drawdown_probability(np.array([0.02]), p, odds, races=24, n_paths=4000)
    big = drawdown_probability(np.array([0.3]), p, odds, races=24, n_paths=4000)
    assert small < big and 0 <= small <= 1


# ---------- Phase 30: 2026 released after the final run ----------
def test_season_released_only_after_the_final_run(tmp_path, monkeypatch):
    with pytest.raises(LockedSeasonError):
        check_lock([2026], final=False)
    lock = tmp_path / "FINAL_RUN.json"
    assert released_seasons(lock) == frozenset()
    lock.write_text("not json")
    assert released_seasons(lock) == frozenset()
    lock.write_text(json.dumps({"season": 2026, "rerun": False}))
    assert released_seasons(lock) == frozenset({2026})
    monkeypatch.setattr(backtest, "RELEASE_LOCK", lock)
    check_lock([2026], final=False)        # no error any more


# ---------- Phase 31: availability ----------
@pytest.fixture(scope="module")
def data():
    return make_dataset(seasons=(2024, 2025), races_per_season=6, n_drivers=12)


def status_file(tmp_path, lines):
    path = tmp_path / "driver_status.csv"
    head = ",".join(availability.STATUS_COLUMNS)
    path.write_text(head + "\n" + "\n".join(lines) + "\n")
    return path


def test_status_file_rules(tmp_path):
    assert availability.load_status(tmp_path / "missing.csv").empty
    bad = tmp_path / "bad.csv"
    bad.write_text("driver_id,status\nd01,out\n")
    with pytest.raises(ValueError):
        availability.load_status(bad)
    worse = status_file(tmp_path, ["d01,,,injured,1,,,,"])
    with pytest.raises(ValueError):
        availability.load_status(worse)
    path = status_file(tmp_path, ["d01,2025-01-01,2025-01-31,out,1,,,,",
                                  "d01,2025-01-10,,fit,0,,,,"])
    table = availability.load_status(path)
    assert availability.active_status(table, pd.Timestamp("2025-01-05"))["status"].iloc[0] == "out"
    assert availability.active_status(table, pd.Timestamp("2025-01-20"))["status"].iloc[0] == "fit"
    assert availability.active_status(table, pd.Timestamp("2024-12-01")).empty


def test_scenarios_substitute_and_doubt(data, tmp_path):
    race = data[(data["Moment"] == "pre") & (data["RaceId"] == data["RaceId"].max())]
    race = race.drop(columns=["Finish"])
    table = availability.load_status(status_file(tmp_path, [
        "d01,,,out,1,sub,Sub Driver,wrist,news",
        "d02,,,doubt,0.3,,,,",
        "nobody,,,out,1,,,,"]))
    plan = availability.scenarios(race, table)
    assert np.isclose(sum(s.weight for s in plan), 1.0) and len(plan) == 2
    assert all("d01" not in set(s.rows["DriverId"]) for s in plan)
    assert all("sub" in set(s.rows["DriverId"]) for s in plan)
    sub = plan[0].rows[plan[0].rows["DriverId"] == "sub"].iloc[0]
    assert sub["experience"] == 0.0
    train = data[(data["Moment"] == "pre") & (data["RaceId"] != race["RaceId"].iloc[0])]
    model = LogisticModel(n_sims=2000).fit(train)
    mixed = availability.mix([model.predict(s.rows) for s in plan], [s.weight for s in plan])
    check_consistency(mixed)
    d02 = mixed[mixed["DriverId"] == "d02"].iloc[0]
    assert d02["P_race"] == pytest.approx(0.7)


def test_live_pipeline_uses_the_status_file(data, tmp_path):
    config = PipelineConfig({"pre": MomentChoice(["B1 logistic"])})
    pipe = FinalPipeline(config)
    pipe.status_path = status_file(tmp_path, ["d03,,,out,1,,,,"])
    live = data.copy()
    last = live["RaceId"].max()
    for col in ("Finish", "FinishOrder", "Win", "Podium", "PointsFinish", "DNF", "MechDNF",
                "Points"):
        live.loc[live["RaceId"] == last, col] = np.nan
    live.loc[live["RaceId"] == last, "Year"] = 2025
    out = pipe.predict(live, int(last), "pre", live=True)
    assert "d03" not in set(out["DriverId"]) or out.loc[out["DriverId"] == "d03",
                                                         "P_win"].iloc[0] == 0
    check_consistency(out)


# ---------- Phase 32: in-race ----------
def lap_table(gaps_by_lap, stops=None):
    rows = []
    for lap, gaps in gaps_by_lap.items():
        for i, g in enumerate(gaps):
            rows.append({"Lap": lap, "DriverId": f"d{i}", "Position": i + 1,
                         "GapToLeader": g, "Running": 1,
                         "StopsLeft": 0 if stops is None else stops[i]})
    return pd.DataFrame(rows)


def test_big_late_lead_is_almost_certain():
    laps = lap_table({50: [0.0, 25.0, 30.0], 55: [0.0, 25.0, 31.0]})
    p = win_probabilities(laps, 55, 57, params=InRaceParams(n_sims=5000))
    assert p["d0"] > 0.97 and np.isclose(p.sum(), 1)


def test_pit_stop_owed_changes_the_picture():
    laps = lap_table({40: [0.0, 10.0]}, stops=[1, 0])
    p = win_probabilities(laps, 40, 57, params=InRaceParams(n_sims=5000, dnf_per_lap=0))
    assert p["d1"] > p["d0"]


def test_timeline_and_prior():
    laps = lap_table({1: [0.0, 0.5, 1.0], 2: [0.0, 0.6, 1.5]})
    prior = pd.Series({"d0": 0.2, "d1": 0.7, "d2": 0.1})
    tl = race_timeline(laps, 57, prior, InRaceParams(n_sims=2000))
    assert list(tl.index) == [1, 2] and np.allclose(tl.sum(axis=1), 1)
    no_prior = win_probabilities(laps, 2, 57, params=InRaceParams(n_sims=2000))
    assert tl.loc[2, "d1"] > no_prior["d1"]
    with pytest.raises(ValueError):
        win_probabilities(laps.drop(columns=["Running"]), 1, 57)
    with pytest.raises(ValueError):
        win_probabilities(laps, 9, 57)


# ---------- Phase 33: strategy ----------
def test_strategy_plan_checks():
    s = Strategy((("medium", 20), ("hard", 37)))
    comp, age, pit = s.plan(57)
    assert pit.sum() == 1 and pit[19] == 1 and age[20] == 0 and s.legal()
    assert not Strategy((("soft", 57),)).legal()
    with pytest.raises(ValueError):
        s.plan(50)
    assert all(c.legal() for c in candidate_strategies(57, step=8))


def test_simulate_is_reproducible_and_common_random_numbers():
    cfg = RaceConfig(laps=20, base_pace=tuple(90.0 + 0.1 * i for i in range(6)),
                     field_strategy=Strategy((("medium", 10), ("hard", 10))))
    s = [Strategy((("soft", 8), ("hard", 12))), Strategy((("soft", 8), ("hard", 12)))]
    a = simulate(cfg, 2, s, 500, seed=3)
    b = simulate(cfg, 2, s, 500, seed=3)
    assert (a == b).all() and (a[0] == a[1]).all()
    assert a.min() >= 1 and a.max() <= 6
    rows = summarise(a, s)
    assert 1 <= float(rows[0]["mean_position"]) <= 6


def test_shards_merge_exactly(tmp_path):
    cfg = RaceConfig(laps=16, base_pace=tuple(90.0 + 0.1 * i for i in range(5)),
                     field_strategy=Strategy((("medium", 8), ("hard", 8))))
    strategies = [Strategy((("soft", 6), ("hard", 10))), Strategy((("medium", 8), ("hard", 8)))]
    parts = [run_shard(cfg, 1, strategies, 300, shard=k, shards=2, batch=100, workers=1)
             for k in range(2)]
    merged = merge(parts)
    assert merged["sims_per_strategy"] == 300 and merged["total_sims"] == 600
    assert np.asarray(merged["counts"]).sum() == 600
    write_report(merged, tmp_path / "r.md")
    assert "Simulated races" in (tmp_path / "r.md").read_text()
    assert len(table(merged)) == 2
    with pytest.raises(ValueError):
        merge([])
    other = dict(parts[1], strategies=["x", "y"])
    with pytest.raises(ValueError):
        merge([parts[0], other])


# ---------- CLI ----------
def test_cli_commands(tmp_path, capsys):
    h = tmp_path / "h.csv"
    fake_history(30).to_csv(h, index=False)
    assert cli.main(["conformal", str(h)]) == 0
    assert cli.main(["availability", "--file", str(tmp_path / "none.csv"),
                     "--date", "2025-01-01"]) == 0
    sf = status_file(tmp_path, ["d01,,,out,1,,,,"])
    assert cli.main(["availability", "--file", str(sf)]) == 0
    laps = tmp_path / "laps.csv"
    lap_table({1: [0.0, 2.0], 2: [0.0, 3.0]}).to_csv(laps, index=False)
    prior = tmp_path / "prior.csv"
    pd.DataFrame({"DriverId": ["d0", "d1"], "P_win": [0.6, 0.4]}).to_csv(prior, index=False)
    assert cli.main(["inrace", str(laps), "--laps", "10", "--prior", str(prior),
                     "--out", str(tmp_path / "tl.csv")]) == 0
    out = tmp_path / "s.json"
    assert cli.main(["strategy", "run", "--laps", "20", "--sims", "200", "--batch", "100",
                     "--workers", "1", "--out", str(out)]) == 0
    assert cli.main(["strategy", "merge", str(out), "--report", str(tmp_path / "s.md"),
                     "--json", str(tmp_path / "m.json")]) == 0
    for what in ("lap", "car", "tyre", "aero", "wishbone"):
        assert cli.main(["physics", what]) == 0
    text = capsys.readouterr().out
    assert "simulated races" in text and "Cl =" in text
