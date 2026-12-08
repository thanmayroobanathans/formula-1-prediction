import json
from pathlib import Path

from pitwall.predict import site_export

SNAP = {
    "gp": {"id": "2026-23", "season": 2026, "round": 23, "name": "Abu Dhabi", "circuit": "Yas Marina", "race_date": "2026-12-06"},
    "generated_at": "2026-12-08T17:29:03+00:00", "model_label": "M1", "disclaimer": "d",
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
    assert latest["raceId"] == "2026-23" and latest["sims"] == 12000 and latest["pdfUrl"] == "https://x/y"
    assert [d["code"] for d in latest["drivers"]] == ["AAA", "BBB"]
    assert all(0 <= d["winProb"] <= 1 for d in latest["drivers"])
    dossier = json.loads((out / "dossiers" / "2026-23.json").read_text())
    assert "BBB 25%" in dossier["safetyCar"]


def test_no_snapshot_is_not_an_error(tmp_path):
    (tmp_path / "index.json").write_text(json.dumps({"gps": []}))
    assert site_export.main(["--src", str(tmp_path), "--out", str(tmp_path / "o")]) == 0
