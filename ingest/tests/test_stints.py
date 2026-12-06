"""Stint segmentation and lap filtering."""

from __future__ import annotations

import numpy as np
import pytest

from conftest import make_laps
from pitwall_ingest.pipeline import (
    CleaningConfig,
    FuelModel,
    clean_laps,
    exclusion_counts,
    process_laps,
    segment_stints,
)
from pitwall_ingest.pipeline.filters import REASON_ORDER


def laps_seq(n, **over):
    return [{"lap_number": i, "lap_time_s": 90.0 + 0.05 * i, **{k: v(i) if callable(v) else v for k, v in over.items()}}
            for i in range(1, n + 1)]


# ---------------------------------------------------------------- segmentation

def test_new_stint_after_pit_in_and_on_pit_out():
    rows = laps_seq(10)
    rows[3]["pit_in"] = True   # lap 4 in
    rows[4]["pit_out"] = True  # lap 5 out
    df = segment_stints(make_laps(rows))
    assert df["stint_id"].tolist() == [1] * 4 + [2] * 6
    assert df["stint_lap"].tolist() == [1, 2, 3, 4, 1, 2, 3, 4, 5, 6]


def test_pit_out_without_matching_pit_in_still_starts_stint():
    rows = laps_seq(6)
    rows[2]["pit_out"] = True  # source dropped the pit-in flag
    assert segment_stints(make_laps(rows))["stint_id"].tolist() == [1, 1, 2, 2, 2, 2]


def test_compound_change_and_tyre_life_reset():
    rows = laps_seq(8, compound=lambda i: "SOFT" if i <= 3 else "HARD", tyre_life=lambda i: i if i <= 6 else i - 6)
    df = segment_stints(make_laps(rows))
    assert df["stint_id"].tolist() == [1, 1, 1, 2, 2, 2, 3, 3]
    # tyre age prefers the source's tyre life
    assert df["tyre_age_laps"].tolist() == [1, 2, 3, 4, 5, 6, 1, 2]


def test_tyre_age_falls_back_to_stint_lap():
    rows = laps_seq(5)
    rows[1]["pit_in"] = True
    df = segment_stints(make_laps(rows))
    assert df["tyre_age_laps"].tolist() == [1, 2, 1, 2, 3]


def test_segmentation_is_per_driver_and_order_independent():
    a = laps_seq(4, driver="a")
    b = laps_seq(4, driver="b")
    b[0]["pit_in"] = True
    shuffled = make_laps(a + b).sample(frac=1, random_state=3)
    df = segment_stints(shuffled).sort_values(["driver", "lap_number"])
    assert df[df.driver == "a"]["stint_id"].tolist() == [1, 1, 1, 1]
    assert df[df.driver == "b"]["stint_id"].tolist() == [1, 2, 2, 2]


def test_empty_frame():
    df = segment_stints(make_laps([]) if False else make_laps(laps_seq(1)).iloc[0:0])
    assert df.empty and "stint_id" in df


# ---------------------------------------------------------------- filtering

def test_structural_exclusions(raw_laps):
    df = clean_laps(segment_stints(raw_laps))
    sc = df[df["track_status"].str.contains("4", na=False)]
    assert not sc["is_clean"].any()
    assert (sc["exclusion_reason"].isin(["safety_car", "pit_in", "pit_out", "deleted"])).all()
    assert not df.loc[df["track_status"].str.contains("6|7", na=False), "is_clean"].any()
    assert not df.loc[df["pit_in"] | df["pit_out"], "is_clean"].any()
    assert not df.loc[df["lap_number"] == 1, "is_clean"].any()
    assert df["is_clean"].mean() > 0.6


def test_reason_priority_pit_beats_safety_car():
    rows = laps_seq(6)
    rows[2].update(pit_in=True, track_status="4")
    df = clean_laps(segment_stints(make_laps(rows)))
    assert df.loc[df.lap_number == 3, "exclusion_reason"].item() == "pit_in"
    assert df.loc[df.lap_number == 3, "x_safety_car"].item()  # flag still recorded
    assert REASON_ORDER.index("pit_in") < REASON_ORDER.index("safety_car")


def test_restart_lap_after_neutralisation():
    rows = []
    for d in ("a", "b", "c"):
        rows += laps_seq(10, driver=d, track_status=lambda i: "4" if i in (4, 5) else "1")
    df = clean_laps(segment_stints(make_laps(rows)), CleaningConfig(sc_restart_buffer_laps=1))
    assert set(df.loc[df.exclusion_reason == "sc_restart", "lap_number"]) == {6}


def test_inferred_neutralisation_without_track_status():
    rows = []
    for d in ("a", "b", "c", "d"):
        rows += laps_seq(12, driver=d, track_status=None,
                         lap_time_s=lambda i: 130.0 if i in (7, 8) else 90.0 + 0.01 * i)
    df = clean_laps(segment_stints(make_laps(rows)))
    assert set(df.loc[df.exclusion_reason == "neutralized_inferred", "lap_number"]) == {7, 8}
    assert set(df.loc[df.exclusion_reason == "sc_restart", "lap_number"]) == {9}


def test_slow_outlier_vs_stint_median():
    rows = laps_seq(12)
    rows[6]["lap_time_s"] = 101.0  # ~11% slow -> traffic / mistake
    df = clean_laps(segment_stints(make_laps(rows)))
    assert df.loc[df.lap_number == 7, "exclusion_reason"].item() == "slow_outlier"
    assert df.loc[df.lap_number.between(2, 6), "is_clean"].all()


def test_missing_time_and_deleted():
    rows = laps_seq(6)
    rows[2]["lap_time_s"] = np.nan
    rows[3]["deleted"] = True
    df = clean_laps(segment_stints(make_laps(rows)))
    reasons = dict(zip(df.lap_number, df.exclusion_reason))
    assert reasons[3] == "missing_time" and reasons[4] == "deleted"


def test_counts_cover_every_lap(raw_laps):
    df = clean_laps(segment_stints(raw_laps))
    assert sum(exclusion_counts(df).values()) == len(df)


# ---------------------------------------------------------------- normalisation

def test_pipeline_recovers_degradation_and_fuel(raw_laps):
    df, deg = process_laps(raw_laps, cleaning=CleaningConfig(), fuel=FuelModel(100, 0.03), total_laps={(2099, 1, "R"): 52})
    slopes = dict(zip(deg.compound, deg.deg_s_per_lap))
    # generator truth: SOFT .085, MEDIUM .055, HARD .035 s/lap
    assert slopes["SOFT"] == pytest.approx(0.085, abs=0.015)
    assert slopes["MEDIUM"] == pytest.approx(0.055, abs=0.015)
    assert slopes["HARD"] == pytest.approx(0.035, abs=0.015)
    assert df.loc[df.lap_number == 1, "fuel_kg_est"].iloc[0] == pytest.approx(100)
    clean = df[df.is_clean]
    # normalised times should have far less within-driver spread than raw
    assert clean.groupby("driver")["normalized_s"].std().median() < clean.groupby("driver")["lap_time_s"].std().median()
    assert (df["obs_noise_s"] >= 0.05).all()


def test_non_race_sessions_get_no_fuel_correction():
    rows = laps_seq(5, session="Q")
    df, _ = process_laps(make_laps(rows), cleaning=CleaningConfig(), fuel=FuelModel())
    assert df["fuel_kg_est"].isna().all()
    assert (df["fuel_corrected_s"] == df["lap_time_s"]).all()
    assert df.loc[df.lap_number == 1, "x_lap1"].item() is False or not df.loc[df.lap_number == 1, "x_lap1"].item()
