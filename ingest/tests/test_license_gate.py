"""Licence tagging, propagation and commercial-only enforcement."""

from __future__ import annotations

import pandas as pd
import pytest

from conftest import CC0, CCBY, NC
from pitwall_ingest.adapters import AdapterContext
from pitwall_ingest.adapters.fastf1_adapter import FastF1Adapter
from pitwall_ingest.adapters.jolpica import JolpicaAdapter
from pitwall_ingest.adapters.weather import HttpWeatherAdapter
from pitwall_ingest.cache import HttpCache
from pitwall_ingest.config import Config
from pitwall_ingest.endpoints import BlockedEndpoint, assert_endpoint_allowed
from pitwall_ingest.gate import load_artifact
from pitwall_ingest.licensing import (
    LICENSE_COLUMNS,
    LicenseConsistencyError,
    LicenseGate,
    LicenseTag,
    LicenseViolation,
    apply_tag,
    combine_row_tags,
    merge_tags,
)
from pitwall_ingest.runner import Runtime, clean, export, sync
from pitwall_ingest.storage import ArtifactStore


# ------------------------------------------------------------ tag consistency

@pytest.mark.parametrize("lic", ["CC-BY-NC-4.0", "CC-BY-NC-SA-4.0", "proprietary-noncommercial", "personal-use-only"])
def test_noncommercial_licence_cannot_claim_commercial(lic):
    with pytest.raises(LicenseConsistencyError):
        LicenseTag("x", lic, True, "attr")


def test_unknown_licence_cannot_claim_commercial():
    with pytest.raises(LicenseConsistencyError):
        LicenseTag("x", "some-custom-terms", True, "attr")
    LicenseTag("x", "some-custom-terms", False, "attr")  # being strict is fine


def test_paid_feed_needs_agreement_reference():
    with pytest.raises(LicenseConsistencyError):
        LicenseTag("Acme", "proprietary-commercial", True, "attr")
    assert LicenseTag("Acme", "proprietary-commercial", True, "attr", agreement_ref="ACME-1").commercial_allowed


def test_attribution_required():
    with pytest.raises(LicenseConsistencyError):
        LicenseTag("x", "CC-BY-4.0", True, "  ")


def test_merge_is_commercial_only_if_all_inputs_are():
    assert merge_tags([CC0, CCBY]).commercial_allowed
    m = merge_tags([CCBY, NC])
    assert not m.commercial_allowed
    assert m.license_type == "composite:CC-BY-4.0+CC-BY-NC-SA-4.0"
    assert "F1DB" in m.attribution_text and "Jolpica" in m.attribution_text


def test_merge_flattens_composites():
    assert merge_tags([merge_tags([CC0, NC]), CC0]).license_type == merge_tags([CC0, NC]).license_type


def test_composite_with_nc_part_cannot_be_commercial():
    with pytest.raises(LicenseConsistencyError):
        LicenseTag("a + b", "composite:CC-BY-4.0+CC-BY-NC-4.0", True, "x")


def test_combine_row_tags_taints_rows():
    df = apply_tag(pd.DataFrame({"v": [1, 2]}), CCBY)
    out = combine_row_tags(df, NC)
    assert not out["commercial_allowed"].any()
    assert out["source_name"].iloc[0] == "F1DB + Jolpica-F1"


# ------------------------------------------------------------ gate

def test_gate_raise_and_drop():
    df = pd.concat([apply_tag(pd.DataFrame({"v": [1]}), CCBY), apply_tag(pd.DataFrame({"v": [2]}), NC)])
    with pytest.raises(LicenseViolation):
        LicenseGate(True, "raise").enforce(df)
    out, rep = LicenseGate(True, "drop").enforce(df)
    assert out["v"].tolist() == [1] and rep.rows_dropped == 1 and rep.dropped_sources == ["Jolpica-F1"]
    out, _ = LicenseGate(commercial_only=False).enforce(df)
    assert len(out) == 2


def test_gate_refuses_untagged_tables():
    with pytest.raises(LicenseViolation):
        LicenseGate(commercial_only=False).enforce(pd.DataFrame({"v": [1]}))


def test_store_refuses_untagged_write(tmp_path):
    with pytest.raises(LicenseViolation):
        ArtifactStore(tmp_path).write_table(pd.DataFrame({"v": [1]}), tmp_path / "x.parquet")


def test_load_artifact_checks_file_and_rows(tmp_path):
    store = ArtifactStore(tmp_path)
    ok = store.write_table(apply_tag(pd.DataFrame({"v": [1]}), CCBY), tmp_path / "ok.parquet")
    bad = store.write_table(apply_tag(pd.DataFrame({"v": [1]}), NC), tmp_path / "bad.json", fmt="json")
    assert len(load_artifact(ok)) == 1
    with pytest.raises(LicenseViolation):
        load_artifact(bad)
    assert len(load_artifact(bad, commercial_only=False)) == 1


def test_tampered_row_tags_are_caught(tmp_path):
    """File metadata says commercial, but a row was edited to NC: row check still fires."""
    store = ArtifactStore(tmp_path)
    df = apply_tag(pd.DataFrame({"v": [1, 2]}), CCBY)
    p = store.write_table(df, tmp_path / "t.parquet", tag=CCBY)
    df.loc[1, list(LICENSE_COLUMNS)] = [NC.source_name, NC.license_type, False, NC.attribution_text]
    store.write_table(df, p, tag=CCBY)  # lying file-level tag
    with pytest.raises(LicenseViolation):
        load_artifact(p)


# ------------------------------------------------------------ adapter tags + endpoints

def _ctx(tmp_path):
    cfg = Config.load(overrides={"data_dir": str(tmp_path)})
    return AdapterContext(cfg, HttpCache(tmp_path / "http"))


def test_adapter_default_tags(tmp_path):
    ctx = _ctx(tmp_path)
    assert not JolpicaAdapter({}, ctx).license_tag().commercial_allowed
    tag = JolpicaAdapter({"commercial_agreement_ref": "JOL-2026-7"}, ctx).license_tag()
    assert tag.commercial_allowed and tag.agreement_ref == "JOL-2026-7"
    assert not FastF1Adapter({}, ctx).license_tag().commercial_allowed


@pytest.mark.parametrize("url", [
    "https://api.open-meteo.com/v1/forecast?latitude=1",
    "https://archive-api.open-meteo.com/v1/archive",
    "https://api.openf1.org/v1/laps",
])
def test_noncommercial_endpoints_blocked(url, monkeypatch):
    monkeypatch.delenv("PITWALL_ALLOW_NONCOMMERCIAL_ENDPOINTS", raising=False)
    with pytest.raises(BlockedEndpoint):
        assert_endpoint_allowed(url)


def test_paid_hosts_allowed():
    assert_endpoint_allowed("https://customer-api.open-meteo.com/v1/forecast?apikey=x")
    assert_endpoint_allowed("https://api.jolpi.ca/ergast/f1/2024.json")


def test_http_weather_requires_key_and_blocks_free_tier(tmp_path, monkeypatch):
    monkeypatch.delenv("PITWALL_WEATHER_API_KEY", raising=False)
    import datetime as dt

    a = HttpWeatherAdapter({"url_template": "https://wx.example/h?lat={lat}&lon={lon}", "agreement_ref": "X",
                            "field_map": {"time_utc": "t"}}, _ctx(tmp_path))
    t = dt.datetime(2025, 1, 1, tzinfo=dt.timezone.utc)
    with pytest.raises(PermissionError):
        a.hourly("c", 0, 0, t, t)
    monkeypatch.setenv("PITWALL_WEATHER_API_KEY", "k")
    a.settings["url_template"] = "https://api.open-meteo.com/v1/archive?latitude={lat}"
    with pytest.raises(BlockedEndpoint):
        a.hourly("c", 0, 0, t, t)


# ------------------------------------------------------------ end to end

def _runtime(tmp_path, nc_weather: bool) -> Runtime:
    from pitwall_ingest.synthetic import SyntheticRace, generate

    wdir = tmp_path / "wx"
    wdir.mkdir()
    generate(SyntheticRace(season=2099, round=1, start_utc="2099-03-14T15:00:00Z"))["weather"].to_csv(
        wdir / "synthetic-park.csv", index=False)
    lic = ({"license_type": "CC-BY-NC-4.0", "commercial_allowed": False} if nc_weather
           else {"license_type": "CC-BY-4.0", "commercial_allowed": True})
    cfg = Config.load(overrides={
        "data_dir": str(tmp_path / "data"),
        "sources": {"f1db": {"enabled": False}, "synthetic": {"enabled": True}},
        "weather": {"adapter": "local", "local": {"path": str(wdir), "format": "canonical",
                                                   "source_name": "Station", "attribution_text": "Station data",
                                                   **lic}},
    })
    rt = Runtime.create(cfg)
    sync(rt, 2099, [1])
    return rt


def test_commercial_only_pipeline_excludes_nc_sources(tmp_path):
    rt = _runtime(tmp_path, nc_weather=True)
    clean(rt)
    clean(rt, commercial_only=True)
    a = export(rt)
    c = export(rt, commercial_only=True)
    assert a["kalman_rows"] == c["kalman_rows"] > 0

    all_pl = pd.read_parquet(rt.store.export_dir("all") / "plackett_luce_races.parquet")
    com_pl = load_artifact(rt.store.export_dir("commercial") / "plackett_luce_races.parquet")
    assert not all_pl["commercial_allowed"].any()  # NC weather tainted "all" mode
    assert com_pl["commercial_allowed"].all()
    assert "Station" not in " ".join(com_pl["source_name"])
    with pytest.raises(LicenseViolation):
        load_artifact(rt.store.export_dir("all") / "plackett_luce_races.parquet")

    import json

    diag = json.loads((rt.store.clean_dir("commercial", 2099, 1, "R") / "diagnostics.json").read_text())
    assert any(s["source"] == "Station" for s in diag["skipped_sources"])
    assert "Station data" not in (rt.store.export_dir("commercial") / "ATTRIBUTION.md").read_text()


def test_commercial_weather_is_used_and_attributed(tmp_path):
    rt = _runtime(tmp_path, nc_weather=False)
    clean(rt, commercial_only=True)
    export(rt, commercial_only=True)
    laps = pd.read_parquet(rt.store.clean_dir("commercial", 2099, 1, "R") / "laps_clean.parquet")
    assert laps["air_temp_c"].notna().mean() > 0.9
    assert "Station data" in (rt.store.export_dir("commercial") / "ATTRIBUTION.md").read_text()
