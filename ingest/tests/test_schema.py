"""Schema validation and adapter output shape."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from conftest import CC0, CCBY
from pitwall_ingest.adapters import AdapterContext, SyncRequest
from pitwall_ingest.adapters.base import normalize_driver_id, parse_laptime
from pitwall_ingest.adapters.f1db import F1dbAdapter
from pitwall_ingest.adapters.fastf1_adapter import FastF1Adapter
from pitwall_ingest.cache import HttpCache
from pitwall_ingest.config import Config
from pitwall_ingest.licensing import apply_tag
from pitwall_ingest.pipeline import CleaningConfig, FuelModel, build_kalman_obs, build_pl_table, process_laps
from pitwall_ingest.schemas import (
    KALMAN_OBS,
    LAPS_CLEAN,
    LAPS_RAW,
    PIT_STOPS,
    PL_RACES,
    RACES,
    RESULTS,
    SchemaError,
    conform,
    validate,
)


def test_synthetic_raw_laps_valid(raw_laps):
    assert validate(raw_laps, LAPS_RAW) == []


def test_missing_licence_column_is_an_error(raw_laps):
    with pytest.raises(SchemaError, match="commercial_allowed"):
        validate(raw_laps.drop(columns="commercial_allowed"), LAPS_RAW)


def test_range_dtype_choice_and_key_errors(raw_laps):
    bad = raw_laps.copy()
    bad.loc[0, "lap_time_s"] = 5.0
    bad.loc[1, "session"] = "XX"
    errs = validate(bad, LAPS_RAW, raise_on_error=False)
    assert any("lap_time_s" in e and "below" in e for e in errs)
    assert any("session" in e for e in errs)
    dup = pd.concat([raw_laps, raw_laps.iloc[:1]])
    assert any("duplicate" in e for e in validate(dup, LAPS_RAW, raise_on_error=False))
    wrong = raw_laps.assign(lap_number=raw_laps["lap_number"].astype(str))
    assert any("lap_number" in e for e in validate(wrong, LAPS_RAW, raise_on_error=False))


def test_conform_adds_nullable_columns_and_orders():
    df = apply_tag(pd.DataFrame({"season": [2026], "round": [1], "session": ["R"], "driver": ["x"],
                                 "lap_number": [3], "pit_in": [False], "pit_out": [False]}), CC0)
    out = conform(df, LAPS_RAW)
    assert list(out.columns[: len(LAPS_RAW.names)]) == LAPS_RAW.names
    assert validate(out, LAPS_RAW) == []


def test_pipeline_outputs_match_schemas(race, raw_laps):
    df, _ = process_laps(raw_laps, cleaning=CleaningConfig(), fuel=FuelModel())
    df = conform(df, LAPS_CLEAN)
    assert validate(df, LAPS_CLEAN) == []
    assert validate(build_kalman_obs(df), KALMAN_OBS) == []
    pl = build_pl_table(df, apply_tag(race["results"], CC0))
    assert validate(pl, PL_RACES) == []
    assert pl["classified"].sum() == 19 and (pl["n_clean_laps"] > 0).all()


def test_pl_table_without_lap_data_still_valid(race):
    """Commercial-only with f1db alone: results but no laps."""
    empty = conform(apply_tag(race["laps"].iloc[0:0], CC0), LAPS_CLEAN)
    pl = build_pl_table(empty, apply_tag(race["results"], CCBY))
    assert validate(pl, PL_RACES) == []
    assert (pl["n_clean_laps"] == 0).all() and pl["commercial_allowed"].all()


def test_helpers():
    assert normalize_driver_id("max_verstappen") == "max-verstappen" == normalize_driver_id("Max Verstappen")
    assert parse_laptime("1:35.123") == pytest.approx(95.123)
    assert parse_laptime("1:02:03.4") == pytest.approx(3723.4)
    assert parse_laptime(None) is None and parse_laptime("") is None


# ------------------------------------------------------------ adapters -> schemas

def _write_f1db_fixture(d):
    d.mkdir()
    pd.DataFrame({"id": [1, 2], "year": [2025, 2025], "round": [1, 2], "date": ["2025-03-16", "2025-03-23"],
                  "time": ["04:00:00", "07:00:00"], "circuitId": ["melbourne", "shanghai"],
                  "laps": [57, 56], "scheduledLaps": [58, 56]}).to_csv(d / "f1db-races.csv", index=False)
    pd.DataFrame({"id": ["melbourne", "shanghai"], "latitude": [-37.85, 31.34], "longitude": [144.97, 121.22]}
                 ).to_csv(d / "f1db-circuits.csv", index=False)
    pd.DataFrame({"raceId": [1, 1, 1], "year": [2025] * 3, "round": [1] * 3, "positionNumber": [1, 2, None],
                  "positionText": ["1", "2", "DNF"], "driverId": ["lando-norris", "max-verstappen", "x-y"],
                  "constructorId": ["mclaren", "red-bull", "z"], "gridPositionNumber": [1, 3, 5],
                  "reasonRetired": [None, None, "Accident"], "points": [25, 18, 0]}
                 ).to_csv(d / "f1db-races-race-results.csv", index=False)
    pd.DataFrame({"raceId": [1], "year": [2025], "round": [1], "driverId": ["lando-norris"], "stop": [1],
                  "lap": [34], "timeMillis": [23456]}).to_csv(d / "f1db-races-pit-stops.csv", index=False)


def test_f1db_adapter_outputs_valid_tagged_tables(tmp_path):
    _write_f1db_fixture(tmp_path / "f1db")
    cfg = Config.load(overrides={"data_dir": str(tmp_path)})
    ad = F1dbAdapter({"path": str(tmp_path / "f1db")}, AdapterContext(cfg, HttpCache(tmp_path / "h")))
    parts = list(ad.fetch(SyncRequest(2025)))
    assert [p.round for p in parts] == [1, 2]
    r1 = parts[0].tables
    for name, schema in (("races", RACES), ("results", RESULTS), ("pit_stops", PIT_STOPS)):
        assert validate(conform(r1[name], schema), schema) == []
        assert r1[name]["license_type"].eq("CC-BY-4.0").all() and r1[name]["commercial_allowed"].all()
    assert r1["races"]["race_start_utc"].iloc[0] == pd.Timestamp("2025-03-16T04:00:00Z")
    res = r1["results"].set_index("driver")
    assert res.loc["x-y", "classified"] == False and res.loc["x-y", "status"] == "Accident"  # noqa: E712
    assert set(parts[1].tables) == {"races"}  # no results yet -> calendar only


def test_fastf1_convert_is_schema_valid():
    td = pd.to_timedelta
    laps = pd.DataFrame({
        "Driver": ["VER", "VER", "NOR"], "Team": ["Red Bull Racing"] * 2 + ["McLaren"],
        "LapNumber": [1.0, 2.0, 1.0], "LapTime": [td("0:01:38.1"), td("0:01:35.2"), pd.NaT],
        "Position": [1.0, 1.0, 2.0], "Compound": ["MEDIUM", "MEDIUM", "SOFT"], "TyreLife": [1.0, 2.0, 1.0],
        "Stint": [1.0, 1.0, 1.0], "PitInTime": [pd.NaT, pd.NaT, pd.NaT], "PitOutTime": [pd.NaT, pd.NaT, td("0:55:00")],
        "TrackStatus": ["1", "12", "1"], "Deleted": [False, False, None], "IsAccurate": [False, True, False],
        "LapStartDate": pd.to_datetime(["2025-03-16 04:03:00", "2025-03-16 04:04:38", "2025-03-16 04:03:00"]),
    })
    results = pd.DataFrame({"Abbreviation": ["VER", "NOR"], "DriverId": ["max_verstappen", "norris"]})
    out = conform(apply_tag(FastF1Adapter.convert(laps, results, 2025, 1, "R"), CC0), LAPS_RAW)
    assert validate(out, LAPS_RAW) == []
    assert out["driver"].tolist() == ["max-verstappen", "max-verstappen", "norris"]
    assert out["pit_out"].tolist() == [False, False, True]
    assert np.isnan(out["lap_time_s"].iloc[2]) and out["lap_time_s"].iloc[1] == pytest.approx(95.2)
    assert str(out["lap_start_utc"].dt.tz) == "UTC"


def test_jolpica_adapter_parses_ergast_shapes(tmp_path):
    """Offline: feed Ergast-shaped JSON through the adapter (pagination, pits, stints, results)."""
    from pitwall_ingest.adapters.jolpica import JolpicaAdapter

    timings = [(lap, d, pos, f"1:3{lap % 10}.{100 + i}") for lap in range(1, 6)
               for i, (d, pos) in enumerate((("max_verstappen", 1), ("norris", 2)))]

    def md(total, races):
        return {"MRData": {"total": str(total), "RaceTable": {"Races": races}}}

    def fake(url, params=None, **_):
        off = int((params or {}).get("offset", 0))
        if url.endswith("/2025.json"):
            return md(1, [{"round": "1", "date": "2025-03-16", "time": "04:00:00Z",
                           "Circuit": {"circuitId": "albert_park", "Location": {"lat": "-37.84", "long": "144.96"}}}])
        if url.endswith("laps.json"):
            page = timings[off: off + 100]
            laps = {}
            for lap, d, pos, t in page:
                laps.setdefault(lap, []).append({"driverId": d, "position": str(pos), "time": t})
            return md(len(timings), [{"Laps": [{"number": str(k), "Timings": v} for k, v in laps.items()]}])
        if url.endswith("pitstops.json"):
            return md(1, [{"PitStops": [{"driverId": "norris", "stop": "1", "lap": "3", "duration": "22.9"}]}])
        if url.endswith("results.json"):
            return md(2, [{"Results": [
                {"position": "1", "positionText": "1", "grid": "1", "points": "25", "status": "Finished",
                 "Driver": {"driverId": "max_verstappen"}, "Constructor": {"constructorId": "red_bull"}},
                {"position": "2", "positionText": "R", "grid": "0", "points": "0", "status": "Engine",
                 "Driver": {"driverId": "norris"}, "Constructor": {"constructorId": "mclaren"}}]}])
        raise AssertionError(url)

    cfg = Config.load(overrides={"data_dir": str(tmp_path)})
    cache = HttpCache(tmp_path / "h")
    cache.get_json = fake  # type: ignore[method-assign]
    part = next(JolpicaAdapter({}, AdapterContext(cfg, cache)).fetch(SyncRequest(2025, (1,))))
    laps = conform(part.tables["laps"], LAPS_RAW)
    assert validate(laps, LAPS_RAW) == []
    assert not laps["commercial_allowed"].any() and laps["license_type"].eq("CC-BY-NC-SA-4.0").all()
    n = laps[laps.driver == "norris"].set_index("lap_number")
    assert n.loc[3, "pit_in"] and n.loc[4, "pit_out"] and n["stint"].tolist() == [1, 1, 1, 2, 2]
    assert n.loc[1, "lap_start_utc"] == pd.Timestamp("2025-03-16T04:00:00Z")
    res = conform(part.tables["results"], RESULTS).set_index("driver")
    assert validate(res.reset_index(), RESULTS) == []
    assert not res.loc["norris", "classified"] and np.isnan(res.loc["norris", "grid"])  # pit-lane start
