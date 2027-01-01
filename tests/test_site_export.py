import json
from pathlib import Path

from pitwall.predict import site_export

SNAP = {
    "gp": {"id": "2026-23", "season": 2026, "round": 23, "name": "Abu Dhabi", "circuit": "Yas Marina", "race_date": "2026-12-06"},
    "generated_at": "2026-12-08T17:29:03+00:00", "made_at": "2026-12-04T05:17:00+00:00", "model_label": "M1", "disclaimer": "d",
    "whatif": {"n_sims": 12000},
    "drivers": [
        {"code": "AAA", "name": "A", "team": "T", "win": 0.6, "podium": 0.9, "dnf": 0.05, "exp_pos": 1.5, "grid": None},
        {"code": "BBB", "name": "B", "team": "T", "win": 0.4, "podium": 0.7, "dnf": 0.25, "exp_pos": 2.5, "grid": None},
    ],
}


def _write(tmp: Path) -> None:
    (tmp / "2026-23").mkdir(parents=True)
    (tmp / "index.json").write_text(json.dumps({"gps": [{"gp_id": "2026-23", "season": 2026, "round": 23}]}))
    (tmp / "2026-23" / "pre.paid.json").write_text(json.dumps(SNAP))


def test_latest_matches_the_site_schema_shape(tmp_path):
    src, out = tmp_path / "src", tmp_path / "out"
    _write(src)
    assert site_export.main(["--src", str(src), "--out", str(out), "--pdf-url", "https://x/y"]) == 0
    latest = json.loads((out / "predictions" / "latest.json").read_text())
    assert latest["raceDate"] == SNAP["gp"]["race_date"] and latest["session"] == "pre"
    assert latest["forecastAt"] == SNAP["made_at"]
    assert latest["raceId"] == "2026-23" and latest["sims"] == 12000 and latest["pdfUrl"] == "https://x/y"
    assert [d["code"] for d in latest["drivers"]] == ["AAA", "BBB"]
    assert all(0 <= d["winProb"] <= 1 for d in latest["drivers"])
    dossier = json.loads((out / "dossiers" / "2026-23.json").read_text())
    assert "BBB 25%" in dossier["safetyCar"]


def test_no_snapshot_is_not_an_error(tmp_path):
    (tmp_path / "index.json").write_text(json.dumps({"gps": []}))
    assert site_export.main(["--src", str(tmp_path), "--out", str(tmp_path / "o")]) == 0


def test_weather_text_uses_the_forecast_or_says_dry():
    from pitwall.predict.site_export import NO_WEATHER, weather_text
    assert weather_text({}) == NO_WEATHER
    assert weather_text({"_brief": {"rain_mm": None}}) == NO_WEATHER
    meteo = {"licence": {"sources": [{"id": "f1db"}, {"id": "open-meteo"}]}}
    assert weather_text({**meteo, "_brief": {"rain_mm": 0.2, "air_temp_c": 24.4}}) == \
        "Forecast 0.2 mm rain, air 24°C · model treats it as a dry race."
    assert "wet-race risk" in weather_text({**meteo, "circuit_brief": {"rain_mm": 6}})
    clean = {"licence": {"sources": [{"id": "f1db"}]}, "_brief": {"rain_mm": 0.0, "air_temp_c": 0.0}}
    assert weather_text(clean) == NO_WEATHER


def test_quali_snapshot_is_labelled_and_not_called_pre_weekend(tmp_path):
    src, out = tmp_path / "src", tmp_path / "out"
    _write(src)
    (src / "2026-23" / "quali.paid.json").write_text(json.dumps(SNAP))
    assert site_export.main(["--src", str(src), "--out", str(out)]) == 0
    assert json.loads((out / "predictions" / "latest.json").read_text())["session"] == "quali"
    dossier = json.loads((out / "dossiers" / "2026-23.json").read_text())
    assert "pre-weekend" not in dossier["gridToFinish"]


def test_site_prefers_u1_and_never_shows_the_grid_baseline(tmp_path):
    _write(tmp_path)
    folder = tmp_path / "2026-23"
    grid = {**SNAP, "model_label": site_export.BASELINE_LABEL}
    (folder / "quali.paid.json").write_text(json.dumps(grid))
    snap = site_export.pick_snapshot(tmp_path)
    assert (snap["_session"], snap["model_label"]) == ("pre", "M1")
    (folder / "quali-u1.paid.json").write_text(json.dumps({**SNAP, "model_label": "U1"}))
    snap = site_export.pick_snapshot(tmp_path)
    assert (snap["_session"], snap["model_label"]) == ("quali", "U1")


def test_fan_export_writes_the_u1_record_next_to_the_official_one(tmp_path):
    from pitwall.predict import fan_export as fe
    root = Path(__file__).resolve().parents[1] / "predictions"
    records = tmp_path / "records"
    records.mkdir()
    for stem in ("2026-23-pre", "2026-23-quali"):
        (records / f"{stem}.json").write_text((root / f"{stem}.json").read_text())
    u1 = json.loads((root / "2026-23-pre.json").read_text())
    u1.update(moment="quali", tag="u1", pipeline={"moment": {"models": ["U1 tuned"]}})
    (records / "2026-23-quali-u1.json").write_text(json.dumps(u1))
    fe.build_all(records, tmp_path / "out")
    official = json.loads((tmp_path / "out/2026-23/quali.paid.json").read_text())
    assert official["model_label"] == fe.MODEL_LABELS["B0 grid slot"]
    snap = site_export.pick_snapshot(tmp_path / "out")
    assert (snap["_session"], snap["model_label"]) == ("quali", fe.MODEL_LABELS["U1 tuned"])
    assert snap["integrity"]["record_sha256"] == fe.canonical_sha256(u1)
