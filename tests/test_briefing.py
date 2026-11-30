"""Briefing data (pitwall/site/briefing.py): every artifact read, nothing invented. Offline."""
import json

from pitwall.site import briefing as br

VALIDATION = """# Validation

## Moment: quali

| Model | WF win LL 2024-25 | WF win LL 2025 | CPCV win mean | win P5 | win median | win P95 | CPCV podium mean | podium P5 | podium median | podium P95 |
|---|---|---|---|---|---|---|---|---|---|---|
| B0 grid slot | 0.1111 | 0.0960 | 0.1189 | 0.1185 | 0.1190 | 0.1191 | 0.2395 | 0.2386 | 0.2397 | 0.2402 |
| M1 stagewise | 0.1163 | 0.0993 | 0.1017 | 0.1010 | 0.1017 | 0.1026 | 0.2214 | 0.2195 | 0.2215 | 0.2227 |

## Gate decisions (gate_v2, against B0 grid slot)

| Moment | Candidate | Trials | Gate |
|---|---|---|---|
| quali | M1 stagewise | 3 | fail |
"""

MARKET = """# Engine vs betting market

2024-2025: 48 races, 17 with a verified Polymarket race-winner market.

## Accuracy

| Moment | Model | Races | Win LL (engine / market) | Winner LL (engine / market) | Brier (engine / market) | Favourite won (engine / market) | Win LL diff 95% CI | DM p (engine better) |
|---|---|---|---|---|---|---|---|---|
| quali | U1 tuned | 17 | 0.0967 / 0.0870 | 1.145 / 0.971 | 0.0292 / 0.0276 | 65% / 53% | [-0.0088, +0.0294] | 0.826 |
"""


def _world(tmp_path, with_reports=True):
    (tmp_path / "predictions").mkdir()
    driver = {"Driver": "RUS", "DriverId": "russell", "TeamId": "mercedes", "P_win": 1.0,
              "P_podium": 1.0, "P_points": 1.0, "P_dnf": 0.0, "ExpectedPosition": 1.0}
    rec = {"year": 2026, "round": 22, "event": "Qatar Grand Prix", "moment": "quali",
           "created_utc": "t", "race_date": "2026-11-29", "git": "g", "config_hash": "c",
           "version": "v", "pipeline": {"moment": {"models": ["B0 grid slot"]}, "note": "n"},
           "availability": {"has_qualifying": 1}, "warnings": [], "notes": ["penalties NOT parsed"],
           "drivers": [driver], "baseline": {"model": "B0", "drivers": [driver]}}
    (tmp_path / "predictions" / "2026-22-quali.json").write_text(json.dumps(rec))
    if with_reports:
        rep = tmp_path / "reports"
        rep.mkdir()
        (rep / "validation.md").write_text(VALIDATION)
        (rep / "market_backtest.md").write_text(MARKET)
        (rep / "final_config.json").write_text(json.dumps(
            {"moments": {"quali": {"models": ["B0 grid slot"]}}, "note": "x"}))
        (rep / "opt_checkpoint.json").write_text(json.dumps(
            {"slice": 2, "gate_passed": False, "best": "abc",
             "done": {f"c{i}": {} for i in range(167)} | {"abc": {
                 "id": "abc", "config": {"l2": 1}, "objective": 0.05,
                 "moments": {"quali": {"wf_pass": False, "why": ["CI upper"],
                                       "compare": {"win_logloss": {"model": 0.105}}}}}}}))
    return tmp_path


def test_markdown_tables_with_their_headings():
    tables = br.md_tables(VALIDATION)
    assert [h for h, _ in tables] == ["Moment: quali", "Gate decisions (gate_v2, against B0 grid slot)"]
    assert tables[0][1][1]["Model"] == "M1 stagewise"


def test_build_reads_every_artifact(tmp_path):
    data = br.build(_world(tmp_path))
    rec = data["records"][0]
    assert rec["stem"] == "2026-22-quali" and rec["drivers"][0]["code"] == "RUS"
    assert rec["b0"][0]["win"] == 1.0 and rec["models"] == ["B0 grid slot"]
    quali = data["validation"]["moments"]["quali"]
    assert quali[1]["cpcv_median"] == 0.1017 and quali[0]["wf_2024_25"] == 0.1111
    assert data["validation"]["gates"] == [{"moment": "quali", "candidate": "M1 stagewise",
                                            "trials": 3, "gate": "fail"}]
    opt = data["optimiser"]
    assert opt["exit"] == 3 and opt["done"] == 168 and opt["best"]["moments"]["quali"]["why"]
    assert data["final_config"]["moments"] == {"quali": ["B0 grid slot"]}
    assert data["final_config"]["final_run"] is None
    m = data["market"]
    assert m["races"] == 17 and m["rows"][0]["ci_low"] == -0.0088 and m["rows"][0]["dm_p"] == 0.826


def test_missing_reports_are_marked_absent_not_invented(tmp_path):
    data = br.build(_world(tmp_path, with_reports=False))
    assert data["validation"] == {"absent": True} and data["optimiser"] == {"absent": True}
    assert data["market"] == {"absent": True} and data["final_config"]["absent"] is True
    assert data["factors"] == {}
