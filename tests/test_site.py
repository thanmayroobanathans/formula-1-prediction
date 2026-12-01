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
    assert "LATEST GRAND PRIX · FINAL FORECAST" in index and "POST-QUALI" in index
    assert "class=\"fill\" style=\"width:100.0%\"" in index      # the favourite's bar is full
    assert "| quali |" in index and "| pre |" in index           # every forecast still listed
    assert (tmp_path / "docs" / "replays" / "wet.md").exists()
    home = (tmp_path / "docs" / "index.md").read_text()
    assert "url=forecasts.html" in home and "forecasts.md" in home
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


def _four(moment="quali"):
    rec = _record(moment)
    rec["drivers"] = [{"Driver": c, "DriverId": c.lower(), "TeamId": "t", "P_win": w, "P_podium": 0.5,
                       "P_points": 0.8, "P_dnf": 0.05, "ExpectedPosition": 4.0}
                      for c, w in (("AAA", 0.4), ("BBB", 0.3), ("CCC", 0.2), ("DDD", 0.1))]
    return rec


def test_unrevealed_weekend_shows_top_three_and_no_full_page(tmp_path):
    import datetime as dt
    before = dt.datetime(2026, 11, 28, tzinfo=dt.timezone.utc)       # race is 2026-11-29
    docs = tmp_path / "docs"
    (docs / "predictions").mkdir(parents=True)
    (docs / "predictions" / "2026-22-quali.md").write_text("old full page DDD")
    index = write_docs([_four()], docs, tmp_path / "none.md", tmp_path / "r", now=before,
                       app_url="https://app.example").read_text()
    assert "NEXT GRAND PRIX · LIVE PITWALL MODEL" in index and "₹99" in index and "₹799" in index
    assert "AAA" in index and "CCC" in index and "DDD" not in index      # P4 never written
    assert not (docs / "predictions" / "2026-22-quali.md").exists()      # stale full page removed
    assert "https://app.example" in index


def test_revealed_weekend_publishes_the_full_page(tmp_path):
    import datetime as dt
    after = dt.datetime(2026, 11, 30, 16, tzinfo=dt.timezone.utc)     # 26h after 13:00 on race day
    docs = tmp_path / "docs"
    write_docs([_four()], docs, tmp_path / "none.md", tmp_path / "r", now=after)
    assert "DDD" in (docs / "predictions" / "2026-22-quali.md").read_text()


def test_reveal_boundary_and_unknown_date():
    import datetime as dt
    from pitwall.predict.records import is_revealed
    rec = _four()
    t = dt.datetime(2026, 11, 29, 13, tzinfo=dt.timezone.utc) + dt.timedelta(hours=26)
    assert not is_revealed(rec, t - dt.timedelta(minutes=1)) and is_revealed(rec, t)
    assert not is_revealed({**rec, "race_date": None}, t)


def test_track_record_becomes_receipts_with_the_tables_collapsed(tmp_path):
    import json
    docs = tmp_path / "docs"
    (docs / "data").mkdir(parents=True)
    card = {"gp": {"name": "Qatar Grand Prix", "race_date": "2026-11-29"},
            "scorecard": {"winner": "ANT", "podium": ["ANT", "RUS", "PIA"],
                          "result": [{"code": "ANT", "position": 1, "grid": 2}, {"code": "RUS", "position": 2, "grid": 1},
                                     {"code": "PIA", "position": 3, "grid": 4}],
                          "stages": {"quali": {"status": "POST-QUALI", "favourite": "RUS", "favourite_win": 0.49,
                                               "winner_win": 0.2, "winner_rank": 2, "podium_picks": ["RUS", "ANT", "NOR"],
                                               "podium_hits": 2}}}}
    (docs / "data" / "scorecards.json").write_text(json.dumps({"scorecards": [card]}))
    raw = tmp_path / "tr.md"
    raw.write_text("# Track record\n\n| Moment | Win LL |\n|---|---|\n| quali | 0.1186 |\n")
    write_docs([_four()], docs, raw, tmp_path / "r")
    page = (docs / "track-record.md").read_text()
    head, _, drawer = page.partition("ENGINE TELEMETRY")
    assert "class=\"receipt\"" in head and "2/3 podium picks right" in head and "winner ANT was ranked 2" in head
    assert "Win LL" not in head and "Win LL" in drawer          # log-loss tables only in the drawer
