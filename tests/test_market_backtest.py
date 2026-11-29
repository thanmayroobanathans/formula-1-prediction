"""Engine vs market backtest: no price after the cutoff, fair renormalisation, paper
bets and the report. Offline (no Polymarket calls)."""
import pandas as pd
import pytest

from pitwall.market.backtest import compare_race, market_probs, paper_bets, render
from pitwall.market.staking import StakePolicy

T0 = pd.Timestamp("2024-11-03 15:00", tz="UTC")


def _prices():
    rows = []
    for t, prices in ((T0 - pd.Timedelta(days=4), {"ver": 0.30, "nor": 0.40, "lec": 0.25}),
                      (T0 - pd.Timedelta(hours=2), {"ver": 0.05, "nor": 0.60, "lec": 0.30}),
                      (T0 + pd.Timedelta(hours=1), {"ver": 0.90, "nor": 0.05, "lec": 0.05})):
        rows += [{"Timestamp": t, "Market": "win", "DriverId": d, "Odds": 1 / p,
                  "Source": "Polymarket", "Kind": "prediction_market"} for d, p in prices.items()]
    return pd.DataFrame(rows)


def _engine():
    return pd.DataFrame({"RaceId": 1, "DriverId": ["ver", "nor", "lec", "pia"],
                         "Driver": ["VER", "NOR", "LEC", "PIA"],
                         "P_win": [0.2, 0.5, 0.2, 0.1], "Win": [1, 0, 0, 0]})


def test_market_never_uses_a_price_after_the_cutoff():
    snap = market_probs(_prices(), T0 - pd.Timedelta(hours=1))
    ver = snap.set_index("DriverId").loc["ver"]
    assert ver["odds"] == pytest.approx(1 / 0.05)      # not the post-start 0.90
    assert snap["p_market"].sum() == pytest.approx(1.0)


def test_compare_renormalises_over_shared_drivers_and_scores():
    rows = compare_race(_engine(), _prices(), T0 - pd.Timedelta(hours=1),
                        T0 - pd.Timedelta(minutes=1))
    assert set(rows["DriverId"]) == {"ver", "nor", "lec"}       # PIA has no price
    assert rows["p_engine"].sum() == pytest.approx(1.0)
    assert rows["p_market"].sum() == pytest.approx(1.0)


def test_race_skipped_when_the_winner_has_no_price():
    engine = _engine().assign(Win=[0, 0, 0, 1])                  # PIA won, unpriced
    assert compare_race(engine, _prices(), T0 - pd.Timedelta(hours=1), T0) is None


def test_paper_bets_and_report():
    rows = compare_race(_engine(), _prices(), T0 - pd.Timedelta(days=3),
                        T0 - pd.Timedelta(minutes=1))
    bet = paper_bets(rows, StakePolicy())
    assert bet["staked"] >= 0 and bet["bets"] >= 0
    scores = pd.DataFrame([{"RaceId": 1, "Moment": "quali", "Model": "U1 tuned",
                            "Event": "2024 Test", "engine_binary": 0.2, "market_binary": 0.25,
                            "engine_winner": 1.6, "market_winner": 3.0, "engine_brier": 0.1,
                            "market_brier": 0.12, "engine_hit": 0.0, "market_hit": 0.0}])
    bets = pd.DataFrame([{"RaceId": 1, "Moment": "quali", "Model": "U1 tuned", **bet}])
    text = render(scores, bets, 24, 1)
    assert "Engine vs betting market" in text and "Paper betting" in text


def test_a_settled_market_is_never_used():
    rows = _prices()
    late = rows["Timestamp"] == T0 - pd.Timedelta(hours=2)
    rows.loc[late & (rows["DriverId"] == "ver"), "Odds"] = 1 / 0.99     # result known
    assert market_probs(rows, T0 - pd.Timedelta(hours=1)).empty
    assert not market_probs(rows, T0 - pd.Timedelta(days=3)).empty     # earlier: fine


def test_start_times_come_from_the_schedule_and_unknown_ones_are_skipped():
    from pitwall.market.backtest import race_table, schedule_starts

    class FakeJolpica:
        def get_schedule(self, year):
            return [{"Round": 1, "Date": f"{year}-03-16", "Time": "04:00:00Z"},
                    {"Round": 2, "Date": f"{year}-03-23", "Time": None}]

    starts = schedule_starts((2025,), FakeJolpica())
    assert starts == {(2025, 1): pd.Timestamp("2025-03-16 04:00", tz="UTC")}
    data = pd.DataFrame({"RaceId": [1, 2], "Year": 2025, "Round": [1, 2],
                         "EventName": ["Australian Grand Prix", "Chinese Grand Prix"],
                         "Date": pd.to_datetime(["2025-03-16", "2025-03-23"])})
    table = race_table(data, starts=starts)
    assert table.loc[0, "Start"] == pd.Timestamp("2025-03-16 04:00", tz="UTC")
    assert pd.isna(table.loc[1, "Start"])
