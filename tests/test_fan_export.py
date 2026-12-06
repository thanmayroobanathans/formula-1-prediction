"""Fan-facing snapshots: schema, the free/paid split, honesty checks. Offline."""
import copy
import json
import math
from pathlib import Path

import pytest

from pitwall.predict import fan_export as fe

ROOT = Path(__file__).resolve().parent.parent
SCHEMA = json.loads((ROOT / "app" / "schema" / "fan-snapshot.schema.json").read_text())
FIX = Path(__file__).parent / "fixtures"


def real_records():
    return [json.loads(p.read_text()) for p in sorted((ROOT / "predictions").glob("2026-22-*.json"))]


def _qatar_dir(tmp_path):
    import shutil
    d = tmp_path / "qatar_records"
    d.mkdir(exist_ok=True)
    for f in (ROOT / "predictions").glob("2026-22-*.json"):
        shutil.copy(f, d / f.name)
    return d


@pytest.fixture(scope="module")
def qatar():
    return real_records()


@pytest.fixture(scope="module")
def grid():
    return json.loads((FIX / "qatar_2026_22_quali_features.json").read_text())


def validate(payload):
    jsonschema = pytest.importorskip("jsonschema")
    jsonschema.Draft202012Validator(SCHEMA).validate(payload)


def test_every_real_snapshot_matches_the_schema(qatar, grid):
    for stage in fe.STAGES:
        snap = fe.build_snapshot(qatar, stage, grid if stage == "quali" else None, None, "t")
        validate(snap["free"])
        validate(snap["paid"])
    card = fe.build_scorecard(qatar, json.loads((FIX / "qatar_2026_22_result.json").read_text()), "t")
    validate(card)


def test_free_payload_cannot_carry_the_paid_matrix(qatar, grid):
    snap = fe.build_snapshot(qatar, "quali", grid, None, "t")
    free = snap["free"]
    assert len(free["top3"]) == 3 and "drivers" not in free and "whatif" not in free
    text = json.dumps(free)
    ranked = sorted(snap["paid"]["drivers"], key=lambda d: -d["win"])
    for hidden in ranked[3:]:
        assert f'"{hidden["code"]}"' not in text, hidden["code"]
    assert free["locked"]["hidden_drivers"] == len(ranked) - 3
    bad = copy.deepcopy(free)
    bad["drivers"] = snap["paid"]["drivers"]
    jsonschema = pytest.importorskip("jsonschema")
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.Draft202012Validator(SCHEMA).validate(bad)


def test_no_experiment_hashes_leak(qatar, grid):
    rec = next(r for r in qatar if r["moment"] == "quali")
    snap = fe.build_snapshot(qatar, "quali", grid, None, "t")
    blob = json.dumps(snap)
    for secret in (rec["git"], rec["config_hash"], rec["version"]):
        assert secret not in blob
    for word in ("params_hash", "experiment_id", "config_hash"):
        assert word not in blob


def test_bad_probabilities_are_refused(qatar):
    broken = copy.deepcopy(qatar)
    quali = next(r for r in broken if r["moment"] == "quali")
    quali["drivers"][0]["P_win"] += 0.2
    with pytest.raises(fe.SnapshotError, match="probability checks"):
        fe.build_snapshot(broken, "quali", None, None, "t")
    quali["drivers"][0]["P_win"] = float("nan")
    with pytest.raises(fe.SnapshotError):
        fe.build_snapshot(broken, "quali", None, None, "t")


def test_surrogate_scores_reproduce_the_published_win_chances(qatar, grid):
    paid = fe.build_snapshot(qatar, "quali", grid, None, "t")["paid"]
    scores = {d["code"]: d["score"] for d in paid["whatif"]["drivers"]}
    z = sum(math.exp(s) for s in scores.values())
    for d in paid["drivers"]:
        assert math.exp(scores[d["code"]]) / z == pytest.approx(d["win"], abs=2e-4)


def test_grid_penalty_inputs_only_after_qualifying(qatar, grid):
    quali = fe.build_snapshot(qatar, "quali", grid, None, "t")["paid"]["whatif"]
    pre = fe.build_snapshot(qatar, "pre", None, None, "t")["paid"]["whatif"]
    assert quali["grid_penalty_available"] and len(quali["slot_prior"]) == 22
    assert not pre["grid_penalty_available"] and pre["slot_prior"] is None
    assert quali["assumptions"]["calibration"].startswith("ASSUMED")


def test_licence_guard_marks_noncommercial_sources(qatar):
    block = fe.licence_block(next(r for r in qatar if r["moment"] == "quali"))
    # Jolpica's terms: CC BY-NC-SA 4.0, commercial use only by agreement -> not commercial
    assert set(block["noncommercial_sources"]) == {"openf1", "open-meteo", "jolpica"}
    assert not block["commercial_ok"] and block["check_sources"] == []
    no_extras = {"availability": {}, "context": {}}  # still f1db + Jolpica
    assert fe.licence_block(no_extras)["noncommercial_sources"] == ["jolpica"]
    clean = {"licence_mode": "clean", "sources": ["f1db"]}
    assert fe.licence_block(clean)["commercial_ok"]


def test_takeaways_are_data_driven_and_capped(qatar, grid):
    paid = fe.build_snapshot(qatar, "quali", grid, None, "t")["paid"]
    texts = [t["text"] for t in paid["takeaways"]]
    assert 3 <= len(texts) <= fe.MAX_TAKEAWAYS
    assert any("OUT OF POSITION: VER" in t and "P6" in t for t in texts)
    assert "tyre_degradation" in paid["coverage"]["missing"]       # never invented
    pre = fe.build_snapshot(qatar, "pre", None, None, "t")["paid"]
    assert all(t["kind"] != "grid" for t in pre["takeaways"])


def test_pace_takeaway_uses_practice_gaps(qatar):
    feats = {"RUS": {"grid": 1, "has_practice_pace": True, "practice_gap_pct": 0.0},
             "ANT": {"grid": 2, "has_practice_pace": True, "practice_gap_pct": 0.31},
             "NOR": {"grid": 3, "has_practice_pace": True, "practice_gap_pct": 0.62}}
    paid = fe.build_snapshot(qatar, "practice", feats, None, "t")["paid"]
    assert paid["takeaways"][0]["text"] == "LONG-RUN PACE: RUS sets the reference; ANT +0.31%, NOR +0.62%."


def test_scorecard_reproduces_the_repository_track_record(qatar):
    """The repo's own grading (reports/track_record.md) gave win LL 0.1133 / 0.1097 / 0.1186."""
    card = fe.build_scorecard(qatar, json.loads((FIX / "qatar_2026_22_result.json").read_text()), "t")
    sc = card["scorecard"]
    assert sc["winner"] == "ANT" and sc["podium"] == ["ANT", "RUS", "PIA"]
    assert sc["stages"]["pre"]["win_logloss"] == pytest.approx(0.1133, abs=6e-4)
    assert sc["stages"]["practice"]["win_logloss"] == pytest.approx(0.1097, abs=6e-4)
    assert sc["stages"]["quali"]["win_logloss"] == pytest.approx(0.1186, abs=6e-4)
    assert sc["stages"]["quali"]["winner_rank"] == 2 and sc["stages"]["quali"]["podium_hits"] == 2


def test_commitment_is_stable_and_content_sensitive(qatar):
    rec = qatar[0]
    shuffled = dict(reversed(list(rec.items())))
    assert fe.canonical_sha256(rec) == fe.canonical_sha256(shuffled)
    changed = copy.deepcopy(rec)
    changed["drivers"][0]["P_win"] += 1e-6
    assert fe.canonical_sha256(changed) != fe.canonical_sha256(rec)


def test_fan_features_skip_nan_and_pit_lane():
    rows = [{"Driver": "VER", "grid": 6, "pit_lane_start": 0, "quali_gap_pct": 0.4,
             "practice_pace_gap_pct": float("nan"), "has_practice_pace": 0},
            {"Driver": "GAS", "grid": 20, "pit_lane_start": 1, "quali_gap_pct": 1.1,
             "practice_pace_gap_pct": 0.9, "has_practice_pace": 1}]
    out = fe.fan_features(rows)
    assert out["VER"] == {"grid": 6, "pit_lane": False, "quali_gap_pct": 0.4,
                          "practice_gap_pct": None, "has_practice_pace": False}
    assert out["GAS"]["grid"] is None and out["GAS"]["pit_lane"]


def test_build_all_writes_the_files(qatar, tmp_path):
    out = tmp_path / "export"
    results = tmp_path / "results"
    results.mkdir()
    (results / "2026-22.json").write_text((FIX / "qatar_2026_22_result.json").read_text())
    info = fe.build_all(_qatar_dir(tmp_path), out, None, results, None, "t")
    assert info["gps"] == 1 and info["scorecards"] == 1
    index = json.loads((out / "index.json").read_text())
    assert index["gps"][0]["sessions"] == ["pre", "practice", "quali", "race"]
    assert (out / "2026-22" / "quali.paid.json").exists()


# ---------- publisher: the two gates ----------
def _export(tmp_path):
    results = tmp_path / "results"
    results.mkdir(exist_ok=True)
    (results / "2026-22.json").write_text((FIX / "qatar_2026_22_result.json").read_text())
    out = tmp_path / "export"
    fe.build_all(_qatar_dir(tmp_path), out, None, results, None, "t")
    return out


def _publisher():
    from pitwall.predict import fan_publish
    return fan_publish


SCHEDULE = {"2026-22": "2026-11-29T16:00:00+00:00"}


def test_publish_is_blocked_until_licences_are_cleared(tmp_path):
    fp, sent = _publisher(), []
    with pytest.raises(fp.PublishBlocked, match="open-meteo, openf1"):
        fp.publish(_export(tmp_path), "https://x.supabase.co", "KEY", set(), SCHEDULE,
                   post=lambda *a: sent.append(a))
    assert sent == []                                   # fail closed: nothing was sent
    with pytest.raises(fp.PublishBlocked, match="open-meteo"):
        fp.publish(_export(tmp_path), "https://x.supabase.co", "KEY", {"openf1"}, SCHEDULE,
                   post=lambda *a: sent.append(a))
    assert sent == []


def test_cleared_publish_sends_free_and_paid_to_separate_tables(tmp_path):
    fp, sent = _publisher(), []
    summary = fp.publish(_export(tmp_path), "https://x.supabase.co/", "SERVICE", {"openf1", "open-meteo", "jolpica"},
                         SCHEDULE, post=lambda url, headers, rows: sent.append((url, headers, rows)))
    assert summary == {"gps": 1, "free": 4, "paid": 3, "dry_run": False}
    urls = [u for u, _, _ in sent]
    assert urls == ["https://x.supabase.co/rest/v1/gps?on_conflict=id",
                    "https://x.supabase.co/rest/v1/snapshot_free?on_conflict=gp_id,session",
                    "https://x.supabase.co/rest/v1/snapshot_paid?on_conflict=gp_id,session"]
    assert sent[0][2][0]["race_start"] == "2026-11-29T16:00:00+00:00"
    assert sent[0][1]["Authorization"] == "Bearer SERVICE"
    free_rows, paid_rows = sent[1][2], sent[2][2]
    assert all("drivers" not in r["payload"] for r in free_rows)         # no matrix in the free table
    assert all(r["payload"]["kind"] == "paid" for r in paid_rows)
    assert {r["session"] for r in free_rows} == {"pre", "practice", "quali", "race"}


def test_dry_run_sends_nothing_and_a_commercially_clean_snapshot_needs_no_clearance(tmp_path):
    fp, sent = _publisher(), []
    out = _export(tmp_path)
    for path in out.rglob("*.json"):                    # pretend every source allows commercial use
        data = json.loads(path.read_text())
        if isinstance(data, dict) and "licence" in data:
            data["licence"]["noncommercial_sources"] = []
            path.write_text(json.dumps(data))
    summary = fp.publish(out, "u", "k", set(), SCHEDULE, post=lambda *a: sent.append(a), dry_run=True)
    assert summary["dry_run"] and sent == []


def test_a_free_payload_with_the_matrix_is_refused(tmp_path):
    fp = _publisher()
    out = _export(tmp_path)
    path = out / "2026-22" / "quali.free.json"
    data = json.loads(path.read_text())
    data["drivers"] = [{"code": "X"}]
    path.write_text(json.dumps(data))
    with pytest.raises(ValueError, match="must not carry"):
        fp.publish(out, "u", "k", {"openf1", "open-meteo"}, SCHEDULE, post=lambda *a: None)


def test_commercial_safe_strips_display_but_does_not_clear_the_licence(tmp_path):
    results = tmp_path / "results"
    results.mkdir()
    (results / "2026-22.json").write_text((FIX / "qatar_2026_22_result.json").read_text())
    out = tmp_path / "safe"
    fe.build_all(_qatar_dir(tmp_path), out, None, results, None, "t", safe=True)
    paid = json.loads((out / "2026-22" / "quali.paid.json").read_text())
    free = json.loads((out / "2026-22" / "quali.free.json").read_text())
    b = free["circuit_brief"]
    assert b["rain_mm"] is None and b["neutralisation_rate"] is None and b["air_temp_c"] is None
    for p in (paid, free):
        assert p["licence"]["display_stripped"] is True
    assert all(t["kind"] != "weather" for t in paid["takeaways"])
    assert paid["whatif"]["neutral"] == {"rain_pct": 0, "sc_pct": 30}
    # stripping the display must NOT make the snapshot publishable: the sources are still listed
    assert paid["licence"]["commercial_ok"] is False
    assert "openf1" in paid["licence"]["noncommercial_sources"]


def test_free_payload_carries_exactly_one_briefing_line(tmp_path):
    out = _export(tmp_path)
    free = json.loads((out / "2026-22" / "quali.free.json").read_text())
    paid = json.loads((out / "2026-22" / "quali.paid.json").read_text())
    assert free["teaser"]["text"] == paid["takeaways"][0]["text"]
    assert free["locked"]["briefing_items"] == len(paid["takeaways"]) >= 3
    blob = json.dumps(free)
    for t in paid["takeaways"][1:]:
        assert t["text"] not in blob
