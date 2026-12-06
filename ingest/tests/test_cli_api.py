"""CLI idempotency, weather alignment and dashboard API."""

from __future__ import annotations

import json

import numpy as np
import pandas as pd
import pytest
from fastapi.testclient import TestClient

from conftest import CCBY, make_laps
from pitwall_ingest.adapters.weather import era5_to_canonical
from pitwall_ingest.api import create_app
from pitwall_ingest.cli import main
from pitwall_ingest.config import Config
from pitwall_ingest.licensing import apply_tag
from pitwall_ingest.pipeline import align_weather


def _mtimes(root):
    return {p: p.stat().st_mtime_ns for p in root.rglob("*.parquet")}


def test_demo_runs_and_is_idempotent(tmp_path, capsys):
    data = tmp_path / "demo"
    assert main(["--data-dir", str(data), "demo"]) == 0
    first = json.loads(capsys.readouterr().out)
    assert first["sync"]["written"] > 0 and first["export_commercial"]["kalman_rows"] > 0
    before = _mtimes(data)
    assert main(["--data-dir", str(data), "demo"]) == 0
    second = json.loads(capsys.readouterr().out)
    assert second["sync"]["written"] == 0
    assert second["clean_all"] == 0 and second["clean_commercial"] == 0
    assert second["export_all"]["skipped"] and second["export_commercial"]["skipped"]
    assert _mtimes(data) == before  # nothing rewritten

    assert main(["verify", str(data / "export/commercial/plackett_luce_races.parquet")]) == 0
    assert main(["verify", str(data / "export/all/plackett_luce_races.parquet")]) == 2
    capsys.readouterr()


def test_clean_force_rebuilds(tmp_path, capsys):
    data = tmp_path / "d"
    main(["--data-dir", str(data), "demo"])
    capsys.readouterr()
    main(["--data-dir", str(data), "clean", "--force"])
    out = json.loads(capsys.readouterr().out)
    assert len(out["partitions"]) == 3


def test_export_requires_clean_mode(tmp_path):
    with pytest.raises(FileNotFoundError):
        main(["--data-dir", str(tmp_path), "export", "--commercial-only"])


# ------------------------------------------------------------ weather

def _wx(times, **cols):
    df = pd.DataFrame({"time_utc": pd.to_datetime(times, utc=True), "lat": 0.0, "lon": 0.0, **cols})
    for c in ("air_temp_c", "skin_temp_c", "solar_wm2", "wind_speed_ms", "wind_dir_deg", "precip_mm_h", "humidity_pct"):
        if c not in df:
            df[c] = np.nan
    return apply_tag(df, CCBY)


def test_weather_interpolation_wind_and_precip():
    laps = make_laps([{"lap_number": 1, "lap_time_s": 0.0, "lap_start_utc": pd.Timestamp("2025-01-01T12:30Z")},
                      {"lap_number": 2, "lap_time_s": 0.0, "lap_start_utc": pd.Timestamp("2025-01-01T20:00Z")}])
    wx = _wx(["2025-01-01T12:00Z", "2025-01-01T13:00Z"], air_temp_c=[20.0, 22.0], wind_speed_ms=[4.0, 4.0],
             wind_dir_deg=[350.0, 10.0], precip_mm_h=[0.0, 1.2], solar_wm2=[400.0, 400.0])
    out = align_weather(laps, wx, weather_tag=CCBY, max_gap_hours=1.5)
    r = out.iloc[0]
    assert r["air_temp_c"] == pytest.approx(21.0)
    assert min(r["wind_dir_deg"], 360 - r["wind_dir_deg"]) < 1.0  # 350° and 10° average to north
    assert r["precip_mm_h"] == pytest.approx(1.2)  # hour ending 13:00
    assert r["track_temp_proxy_c"] == pytest.approx(21.0 + 0.025 * 400)
    assert out.iloc[1][["air_temp_c", "precip_mm_h"]].isna().all()  # 7h from data -> no guess
    assert out.iloc[0]["source_name"] == "pitwall synthetic + F1DB"


def test_era5_conversion():
    df = pd.DataFrame({"valid_time": ["2025-01-01T12:00"], "latitude": [1.0], "longitude": [2.0],
                       "t2m": [293.15], "d2m": [283.15], "skt": [303.15], "u10": [0.0], "v10": [-5.0],
                       "tp": [0.0012], "ssrd": [3.6e6]})
    out = era5_to_canonical(df).iloc[0]
    assert out["air_temp_c"] == pytest.approx(20.0) and out["skin_temp_c"] == pytest.approx(30.0)
    assert out["wind_speed_ms"] == pytest.approx(5.0) and out["wind_dir_deg"] == pytest.approx(0.0)
    assert out["precip_mm_h"] == pytest.approx(1.2) and out["solar_wm2"] == pytest.approx(1000.0)
    assert 50 < out["humidity_pct"] < 55


# ------------------------------------------------------------ API

@pytest.fixture
def demo_cfg(tmp_path, capsys):
    data = tmp_path / "demo"
    main(["--data-dir", str(data), "demo"])
    capsys.readouterr()
    return Config.load(overrides={"data_dir": str(data)})


def test_api_endpoints(demo_cfg, monkeypatch):
    monkeypatch.delenv("PITWALL_ADMIN_TOKEN", raising=False)
    c = TestClient(create_app(demo_cfg))
    assert c.get("/healthz").json()["ok"]
    assert "pitwall-ingest" in c.get("/").text
    fresh = c.get("/api/freshness").json()
    assert {s["source"] for s in fresh["sources"]} == {"synthetic", "weather"}
    comp = c.get("/api/compliance").json()
    assert comp["status"] == "ok"
    assert {s["source"]: s["commercial_allowed"] for s in comp["sources"]} == {"synthetic": True, "weather": False}
    assert all(not e["violation"] for e in comp["exports"])
    idx = c.get("/api/diagnostics?mode=commercial").json()
    assert len(idx) == 3 and idx[0]["skipped_sources"] == 1
    det = c.get("/api/diagnostics/2099/1").json()
    assert det["counts"]["clean"] > 0 and len(det["lap_trace"]) == det["laps_total"]
    assert c.get("/api/diagnostics/2099/9").status_code == 404
    assert "Content-Security-Policy" in c.get("/").headers


def test_api_requires_token_when_configured(demo_cfg, monkeypatch):
    monkeypatch.setenv("PITWALL_ADMIN_TOKEN", "s3cret")
    c = TestClient(create_app(demo_cfg))
    assert c.get("/api/compliance").status_code == 401
    assert c.get("/api/compliance", headers={"Authorization": "Bearer nope"}).status_code == 401
    assert c.get("/api/compliance", headers={"Authorization": "Bearer s3cret"}).status_code == 200
    assert c.get("/healthz").status_code == 200


def test_compliance_flags_violation(demo_cfg, monkeypatch):
    """A hand-edited commercial export containing NC rows is reported."""
    from conftest import NC
    from pitwall_ingest.storage import ArtifactStore

    monkeypatch.delenv("PITWALL_ADMIN_TOKEN", raising=False)
    store = ArtifactStore(demo_cfg.data_dir)
    store.write_table(apply_tag(pd.DataFrame({"v": [1]}), NC), store.export_dir("commercial") / "rogue.parquet")
    comp = TestClient(create_app(demo_cfg)).get("/api/compliance").json()
    assert comp["status"] == "violation"
    assert any(e["violation"] and "rogue" in e["file"] for e in comp["exports"])
