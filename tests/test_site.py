"""The GitHub Pages site: latest-forecast panel, forecast table, replay pages. Offline."""
from pitwall.predict.records import latest_official, write_docs


def _record(moment, rnd=22, tag=None, fav="VER", p=0.4):
    rec = {"year": 2026, "round": rnd, "moment": moment, "event": "Qatar Grand Prix",
           "created_utc": f"2026-11-2{MOMENT_DAY[moment]}T04:00:00+00:00", "git": "x",
           "config_hash": "y", "version": "z", "race_date": "2026-11-29",
           "drivers": [{"Driver": fav, "DriverId": fav.lower(), "TeamId": "t", "P_win": p,
                        "P_podium": 0.7, "P_points": 0.9, "P_dnf": 0.05,
                        "ExpectedPosition": 3.0},
                       {"Driver": "NOR", "DriverId": "nor", "TeamId": "m", "P_win": 0.2,
                        "P_podium": 0.5, "P_points": 0.9, "P_dnf": 0.05,
                        "ExpectedPosition": 4.0}],
           "_stem": f"2026-{rnd}-{moment}" + (f"-{tag}" if tag else "")}
    if tag:
        rec["tag"] = tag
    return rec


MOMENT_DAY = {"pre": 5, "practice": 7, "quali": 8}


def test_latest_official_forecast_is_the_newest_untagged_one():
    records = [_record("pre"), _record("practice"), _record("pre", tag="extra"),
               _record("quali", fav="RUS", p=0.49)]
    assert latest_official(records)["moment"] == "quali"
    assert latest_official([_record("pre", tag="extra")]) is None
    assert latest_official([]) is None


def test_home_page_has_the_panel_and_the_full_table(tmp_path):
    reports = tmp_path / "reports"
    reports.mkdir()
    (reports / "replay_wet.md").write_text("# Replays of wet races\n\nbody\n")
    records = [_record("pre"), _record("quali", fav="RUS", p=0.49)]
    index = write_docs(records, tmp_path / "docs", tmp_path / "none.md", reports).read_text()
    assert "Latest forecast · After qualifying" in index
    assert "class=\"fill\" style=\"width:100.0%\"" in index      # the favourite's bar is full
    assert "| quali |" in index and "| pre |" in index           # every forecast still listed
    assert (tmp_path / "docs" / "replays" / "wet.md").exists()
    home = (tmp_path / "docs" / "index.md").read_text()
    assert "url=dashboard/" in home and "forecasts.md" in home
    listing = (tmp_path / "docs" / "replays.md").read_text()
    assert "[Replays of wet races](replays/wet.md)" in listing


def test_driver_names_are_escaped(tmp_path):
    rec = _record("pre", fav="<b>X</b>")
    index = write_docs([rec], tmp_path / "docs", tmp_path / "none.md",
                       tmp_path / "no-reports").read_text()
    assert "<b>X</b>" not in index.split("## Every forecast")[0]
    assert "&lt;b&gt;X&lt;/b&gt;" in index


def test_empty_site(tmp_path):
    index = write_docs([], tmp_path / "docs", tmp_path / "none.md",
                       tmp_path / "no-reports").read_text()
    assert "No forecast yet" in index and "_no predictions yet_" in index
