"""Fan-facing snapshots: one clean JSON contract per Grand Prix session.

    python -m pitwall.predict.fan_export build --records predictions --out export

Each prediction record becomes TWO payloads, so gated data never has to be hidden client-side:

- ``free``  : the teaser (top three, circuit brief, public methodology). Safe to publish anywhere.
- ``paid``  : the full driver matrix, stage-to-stage shifts, takeaways, the what-if inputs.
              Written to static JSON files for the public site (see the update-site-data workflow).

A finished race adds a ``scorecard`` (free): what each forecast said against what happened.

Nothing here exposes git hashes, config hashes or experiment ids. ``integrity.record_sha256``
is a commitment to the forecast CONTENT, so a record published after the race can be checked
against a hash committed before it.

Standard library only (a GitHub job runs it without installs). A snapshot that fails its own
probability checks (sum of win, podium, points, NaN) is refused, never exported.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import math
import re
import urllib.request
from collections.abc import Iterable, Mapping, Sequence
from pathlib import Path
from typing import Any

SCHEMA = "pitwall.fan-snapshot/1"
STAGES = ("pre", "practice", "quali")
SESSIONS = (*STAGES, "race")
STATUS = {"pre": "PRE-WEEKEND", "practice": "POST-FP2", "quali": "POST-QUALI",
          "race": "FINAL SCORECARD"}
N_SIMS = 20_000                     # Monte Carlo races behind every forecast (models/base.py)
MAX_TAKEAWAYS = 4
WEB_TAG = "u1"                       # extra records the website prefers (predict.yml)
DISCLAIMER = ("Statistical forecast for information only. Not betting advice. "
              "Not affiliated with Formula 1.")
UNDER_THE_HOOD_LIMITS = [
    "Intervals shown are Monte Carlo sampling error only. Model uncertainty is not estimated.",
    "A forecast is a probability, not a prediction of one result: 30% fails 7 times in 10.",
    "Tyre degradation is not yet produced by the pipeline, so no takeaway claims it.",
]
# What-if coefficients are ASSUMPTIONS until they are fitted on 2018-2025 (flagged in the UI).
WHATIF_ASSUMPTIONS = {"wet_sharpness": 0.60, "sc_sharpness": 0.50, "wet_dnf_add": 0.03,
                      "sc_dnf_add": 0.05, "calibration": "ASSUMED, NOT FITTED"}

TEAM_NAMES = {"red-bull": "Red Bull", "rb": "Racing Bulls", "racing-bulls": "Racing Bulls",
              "aston-martin": "Aston Martin", "mclaren": "McLaren", "haas": "Haas",
              "alpine": "Alpine", "audi": "Audi", "cadillac": "Cadillac", "ferrari": "Ferrari",
              "mercedes": "Mercedes", "williams": "Williams"}
MODEL_LABELS = {
    "B0 grid slot": "Grid-slot baseline (B0)",
    "B1 logistic": "Linear ranking model (B1)",
    "M1 strength": "Car and driver strength (M1)",
    "M1 stagewise": "Car and driver strength, sharper at the front (M1)",
    "B1 stagewise": "Linear ranking model, sharper at the front (B1)",
    "U1 tuned": "Unified pace and grid model (U1)",
}
# Sources behind a forecast and whether a PAID product may use them (see app/docs/licensing.md).
SOURCES = {
    "f1db": {"name": "f1db", "licence": "CC BY 4.0", "commercial": "yes",
             "note": "attribution required"},
    "jolpica": {"name": "Jolpica-F1", "licence": "CC BY-NC-SA 4.0 (API terms: non-commercial "
                "use only without an agreement)", "commercial": "no", "note": "results, laps"},
    "openf1": {"name": "OpenF1", "licence": "CC BY-NC-SA 4.0", "commercial": "no",
               "note": "practice pace, track temperature, safety-car history"},
    "open-meteo": {"name": "Open-Meteo", "licence": "free tier: non-commercial only",
                   "commercial": "no", "note": "weather forecast"},
}


class SnapshotError(ValueError):
    """A snapshot that must not be exported (failed checks, missing input)."""


# ---------- small helpers ----------
def pretty(slug: str) -> str:
    return " ".join(w.capitalize() for w in re.split(r"[-_ ]+", str(slug)) if w)


def team_name(team_id: str) -> str:
    return TEAM_NAMES.get(str(team_id), pretty(team_id))


def finite(value: Any) -> float | None:
    try:
        v = float(value)
    except (TypeError, ValueError):
        return None
    return v if math.isfinite(v) else None


def canonical_sha256(record: Mapping[str, Any]) -> str:
    """SHA-256 of the record as canonical JSON (sorted keys, no spaces): a commitment."""
    text = json.dumps(record, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def gp_key(record: Mapping[str, Any]) -> str:
    return f"{int(record['year'])}-{int(record['round'])}"


def official(records: Iterable[Mapping[str, Any]]) -> dict[str, Mapping[str, Any]]:
    """moment -> the official (untagged) record of one Grand Prix."""
    return {r["moment"]: r for r in records if not r.get("tag")}


def sources_used(record: Mapping[str, Any]) -> list[str]:
    avail, ctx = record.get("availability") or {}, record.get("context") or {}
    if record.get("licence_mode") == "clean":
        return list(record.get("sources") or ["f1db"])
    used = ["f1db", "jolpica"]
    if (avail.get("has_openf1") or avail.get("has_practice_pace") or avail.get("has_track_temp")
            or ctx.get("has_sc_history")):
        used.append("openf1")
    if avail.get("has_forecast"):
        used.append("open-meteo")
    return used


def source_meta(record: Mapping[str, Any], source: str) -> dict[str, Any]:
    """Licence facts of one source: the fixed table, or the record's own licence tag
    (business-edition feeds carry a pitwall-ingest LicenseTag). Unknown -> not commercial."""
    if source in SOURCES:
        return SOURCES[source]
    tag = (record.get("licence_tags") or {}).get(source)
    if not tag:
        return {"name": source, "licence": "unknown", "commercial": "no", "note": "no licence tag"}
    return {"name": tag.get("source_name", source), "licence": tag.get("license_type", "unknown"),
            "commercial": "yes" if tag.get("commercial_allowed") else "no",
            "note": tag.get("attribution_text", "")}


def licence_block(record: Mapping[str, Any]) -> dict[str, Any]:
    used = sources_used(record)
    meta = {s: source_meta(record, s) for s in used}
    blockers = [s for s in used if meta[s]["commercial"] == "no"]
    check = [s for s in used if meta[s]["commercial"] == "check"]
    return {"sources": [{"id": s, **meta[s]} for s in used],
            "noncommercial_sources": blockers, "check_sources": check,
            "commercial_ok": not blockers}


def driver_rows(record: Mapping[str, Any]) -> list[dict[str, Any]]:
    rows = []
    for d in record.get("drivers", []):
        rows.append({"code": str(d.get("Driver")), "id": str(d.get("DriverId")),
                     "team_id": str(d.get("TeamId")), "win": finite(d.get("P_win")),
                     "podium": finite(d.get("P_podium")), "points": finite(d.get("P_points")),
                     "dnf": finite(d.get("P_dnf")), "exp": finite(d.get("ExpectedPosition"))})
    return rows


def sanity(rows: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    n = len(rows)
    nan = sum(1 for r in rows for k in ("win", "podium", "points", "dnf", "exp")
              if r.get(k) is None)
    total = lambda k: sum(r[k] or 0.0 for r in rows)  # noqa: E731
    out = {"drivers": n, "sum_win": round(total("win"), 4), "sum_podium": round(total("podium"), 4),
           "sum_top10": round(total("points"), 4), "nan_count": nan}
    out["ok"] = (n >= 10 and nan == 0 and abs(out["sum_win"] - 1) < 1e-3
                 and abs(out["sum_podium"] - 3) < 3e-3 and abs(out["sum_top10"] - 10) < 1e-2)
    return out


def fan_features(rows: Iterable[Mapping[str, Any]]) -> dict[str, dict[str, Any]]:
    """Per-driver inputs a forecast used (grid, qualifying and practice gaps), keyed by code.
    Written next to a live prediction (``pitwall-f1 predict --features-out``): the permanent
    record stays unchanged, the takeaways and the what-if tool get what they need."""
    out = {}
    for r in rows:
        code = r.get("Driver")
        if not code:
            continue
        grid = finite(r.get("grid"))
        out[str(code)] = {
            "grid": int(grid) if grid is not None and not r.get("pit_lane_start") else None,
            "pit_lane": bool(r.get("pit_lane_start")),
            "quali_gap_pct": finite(r.get("quali_gap_pct")),
            "practice_gap_pct": finite(r.get("practice_pace_gap_pct")),
            "has_practice_pace": bool(r.get("has_practice_pace"))}
    return out


# ---------- takeaways: rule-based, only from data that exists ----------
def _pts(x: float) -> str:
    return f"{x * 100:+.1f} pts".replace("-", "−")


def takeaways(record: Mapping[str, Any], rows: list[dict[str, Any]],
              previous: Mapping[str, Any] | None, features: Mapping[str, Any] | None,
              session: str) -> tuple[list[dict[str, str]], list[str]]:
    """Up to MAX_TAKEAWAYS blunt observations and the kinds that could not be produced."""
    ctx = record.get("context") or {}
    by_code = {r["code"]: r for r in rows}
    found: dict[str, dict[str, str]] = {}

    gaps = sorted(((f["practice_gap_pct"], c) for c, f in (features or {}).items()
                   if f.get("has_practice_pace") and f.get("practice_gap_pct") is not None))
    if session in ("practice", "quali") and len(gaps) >= 3:
        lead, a, b = gaps[0][1], gaps[1], gaps[2]
        found["pace"] = {"kind": "pace", "text": f"LONG-RUN PACE: {lead} sets the reference; "
                         f"{a[1]} +{a[0]:.2f}%, {b[1]} +{b[0]:.2f}%."}

    if session == "quali":
        pole = next((c for c, f in (features or {}).items() if f.get("grid") == 1), None)
        applied = [n for n in record.get("notes", []) if n.startswith("Applied:")]
        parts = []
        if pole and pole in by_code:
            parts.append(f"{pole} on pole, {by_code[pole]['win'] * 100:.0f}% to win.")
        if applied:
            parts.append(f"{len(applied)} grid penalt{'y' if len(applied) == 1 else 'ies'} "
                         "applied: " + "; ".join(a.removeprefix("Applied: ").rstrip(".")
                                                 for a in applied) + ".")
        else:
            parts.append("No grid penalties parsed: check the official grid.")
        prev_by = {r["code"]: r for r in driver_rows(previous)} if previous else {}
        fallers = sorted(((by_code[c]["win"] - prev_by[c]["win"], c) for c in prev_by
                          if c in by_code and (features or {}).get(c, {}).get("grid", 0)
                          and (features or {})[c]["grid"] >= 6), key=lambda t: t[0])
        if fallers and fallers[0][0] <= -0.05:
            d, c = fallers[0]
            parts.append(f"OUT OF POSITION: {c} {prev_by[c]['win'] * 100:.0f}% to "
                         f"{by_code[c]['win'] * 100:.0f}% since practice, starts "
                         f"P{(features or {})[c]['grid']}.")
        found["grid"] = {"kind": "grid", "text": "GRID: " + " ".join(parts)}

    mm, temp = finite(ctx.get("rain_forecast_mm")), finite(ctx.get("air_temp_forecast"))
    rate = finite(ctx.get("circuit_sc_rate")) if ctx.get("has_sc_history") else None
    if (record.get("availability") or {}).get("has_forecast") and mm is not None:
        text = f"WEATHER: {mm:.1f} mm rain forecast, air {temp:.0f}°C." if temp is not None \
            else f"WEATHER: {mm:.1f} mm rain forecast."
        if rate is not None:
            text += f" Safety car, VSC or red flag in {rate * 100:.0f}% of races here (2023+)."
        found["weather"] = {"kind": "weather", "text": text}
    elif rate is not None:
        found["weather"] = {"kind": "weather", "text": "WEATHER: no forecast available. "
                            f"Safety car, VSC or red flag in {rate * 100:.0f}% of races here (2023+)."}

    if previous:
        prev_by = {r["code"]: r for r in driver_rows(previous)}
        moves = sorted(((by_code[c]["win"] - p["win"], c) for c, p in prev_by.items()
                        if c in by_code), key=lambda t: t[0])
        if moves and (moves[-1][0] >= 0.03 or moves[0][0] <= -0.03):
            up, down = moves[-1], moves[0]
            text = f"SHIFT SINCE {STATUS[previous['moment']]}: "
            text += f"{up[1]} {_pts(up[0])}" if up[0] >= 0.03 else ""
            text += ", " if up[0] >= 0.03 and down[0] <= -0.03 else ""
            text += f"{down[1]} {_pts(down[0])}" if down[0] <= -0.03 else ""
            found["shift"] = {"kind": "shift", "text": text + " win chance."}

    risky = sorted(rows, key=lambda r: -(r["dnf"] or 0.0))
    if risky and risky[0]["dnf"] is not None:
        mean = sum(r["dnf"] or 0.0 for r in rows) / len(rows)
        found["risk"] = {"kind": "risk", "text": f"RETIREMENT RISK: highest {risky[0]['code']} "
                         f"{risky[0]['dnf'] * 100:.0f}%, field average {mean * 100:.0f}%."}

    order = [k for k in ("pace", "grid", "weather", "shift", "risk") if k in found]
    chosen = [found[k] for k in order[:MAX_TAKEAWAYS]]
    missing = ["tyre_degradation"]
    if session in ("practice", "quali") and "pace" not in found:
        missing.append("practice_pace")
    if session == "quali" and not features:
        missing.append("grid_inputs")
    return chosen, missing


# ---------- what-if inputs (the browser recomputes; see app/web/src/whatif.js) ----------
def whatif_block(record: Mapping[str, Any], rows: list[dict[str, Any]],
                 features: Mapping[str, Any] | None, session: str) -> dict[str, Any]:
    """Plackett-Luce surrogate scores that reproduce the published win chances exactly
    (softmax of ln p), so scenario changes are deltas on top of the published numbers."""
    ctx = record.get("context") or {}
    mm = finite(ctx.get("rain_forecast_mm"))
    rate = finite(ctx.get("circuit_sc_rate")) if ctx.get("has_sc_history") else None
    base = {r["code"]: r["win"] for r in driver_rows(record.get("baseline") or {})}
    slot_prior: dict[str, float] | None = None
    if session == "quali" and features:
        pairs = {c: f["grid"] for c, f in features.items() if f.get("grid")}
        if len(pairs) >= len(rows) - 2 and all(c in base for c in pairs):
            slot_prior = {str(g): round(max(base[c], 1e-4), 5) for c, g in pairs.items()}
    return {
        "method": "Plackett-Luce surrogate; changes are applied to the published numbers",
        "neutral": {"rain_pct": 0 if (mm is None or mm < 1) else 50,
                    "sc_pct": round(rate * 100) if rate is not None else 30},
        "assumptions": dict(WHATIF_ASSUMPTIONS),
        "drivers": [{"code": r["code"], "score": round(math.log(max(r["win"] or 0.0, 1e-6)), 5),
                     "dnf": r["dnf"], "grid": (features or {}).get(r["code"], {}).get("grid")}
                    for r in rows],
        "slot_prior": slot_prior, "grid_penalty_available": slot_prior is not None,
        "n_sims": 12000, "seed": 20260101}


# ---------- snapshots ----------
def circuit_brief(record: Mapping[str, Any]) -> dict[str, Any]:
    ctx = record.get("context") or {}
    flags = [name for key, name in (("circuit_street", "street"), ("circuit_high_speed", "high-speed"),
                                    ("circuit_high_downforce", "high-downforce"))
             if finite(ctx.get(key))]
    return {"name": pretty(ctx.get("circuit_id", "")), "archetype": flags,
            "avg_places_moved": finite(ctx.get("circuit_places_moved")),
            "neutralisation_rate": finite(ctx.get("circuit_sc_rate")) if ctx.get("has_sc_history") else None,
            "neutralisation_note": "Safety car, VSC or red flag, share of races since 2023 (OpenF1)",
            "rain_mm": finite(ctx.get("rain_forecast_mm")), "air_temp_c": finite(ctx.get("air_temp_forecast")),
            "track_temp_c": finite(ctx.get("track_temp")) if ctx.get("has_track_temp") else None}


def header(record: Mapping[str, Any], session: str, kind: str, now: str) -> dict[str, Any]:
    ctx = record.get("context") or {}
    return {"schema": SCHEMA, "kind": kind, "snapshot_id": f"{int(record['year'])}-{int(record['round'])}-{session}",
            "revision": 1, "generated_at": now,
            "gp": {"id": gp_key(record), "season": int(record["year"]), "round": int(record["round"]),
                   "name": record.get("event"), "circuit": pretty(ctx.get("circuit_id", "")),
                   "race_date": record.get("race_date")},
            "session": session, "status": STATUS[session], "made_at": record.get("created_utc"),
            "disclaimer": DISCLAIMER}


def model_label(record: Mapping[str, Any]) -> str:
    models = (record.get("pipeline") or {}).get("moment", {}).get("models") or []
    labels = [MODEL_LABELS.get(m, m) for m in models]
    return " + ".join(labels) if labels else "Unknown model"


def hood(record: Mapping[str, Any], session: str, validation: Mapping[str, Any] | None) -> dict[str, Any]:
    models = (record.get("pipeline") or {}).get("moment", {}).get("models") or []
    rows = ((validation or {}).get("moments") or {}).get(session) or []
    return {"model_label": model_label(record), "models": list(models),
            "benchmark": "B0 = rank drivers by grid slot (after qualifying) or recent form (before)",
            "validation": {"metric": "win log loss, lower is better; WF = walk-forward 2024-25; "
                           "CV = cross-validated median 2018-25", "rows": rows},
            "intervals": {"method": "Monte Carlo sampling error only", "n_sims": N_SIMS,
                          "model_uncertainty": "NOT ESTIMATED"},
            "limits": list(UNDER_THE_HOOD_LIMITS),
            "inputs_available": {k: bool(v) for k, v in (record.get("availability") or {}).items()}}


def build_snapshot(records: Sequence[Mapping[str, Any]], session: str,
                   features: Mapping[str, Any] | None = None,
                   validation: Mapping[str, Any] | None = None,
                   now: str | None = None, tag: str = "") -> dict[str, dict[str, Any]]:
    """The free and the paid payload of one stage ('pre', 'practice' or 'quali').
    tag: use that stage's extra record (e.g. 'u1') instead of its official one."""
    if session not in STAGES:
        raise SnapshotError(f"{session!r} is not a forecast stage; use build_scorecard.")
    stamp = now or dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    recs = official(records)
    if tag:
        recs.pop(session, None)
        recs.update({session: r for r in records if r["moment"] == session and r.get("tag") == tag})
    if session not in recs:
        raise SnapshotError(f"No official '{session}' record.")
    record = recs[session]
    rows = driver_rows(record)
    checks = sanity(rows)
    if not checks["ok"]:
        raise SnapshotError(f"{header(record, session, 'paid', stamp)['snapshot_id']} failed its "
                            f"probability checks: {checks}")
    earlier = [m for m in STAGES[:STAGES.index(session)] if m in recs]
    previous = recs[earlier[-1]] if earlier else None
    prev_rows = {r["code"]: r for r in driver_rows(previous)} if previous else {}
    b0 = {r["code"]: r for r in driver_rows(record.get("baseline") or {})}
    by_stage = {m: {r["code"]: r["win"] for r in driver_rows(recs[m])} for m in (*earlier, session)}
    ranked = sorted(rows, key=lambda r: -r["win"])
    drivers = [{"code": r["code"], "name": pretty(r["id"]), "team": team_name(r["team_id"]),
                "win": r["win"], "podium": r["podium"], "points": r["points"], "dnf": r["dnf"],
                "exp_pos": r["exp"], "win_mc95": round(1.96 * math.sqrt(r["win"] * (1 - r["win"]) / N_SIMS), 5),
                "delta_prev": round(r["win"] - prev_rows[r["code"]]["win"], 5) if r["code"] in prev_rows else None,
                "delta_b0": round(r["win"] - b0[r["code"]]["win"], 5) if r["code"] in b0 else None,
                "grid": (features or {}).get(r["code"], {}).get("grid"),
                "stages": {m: by_stage[m].get(r["code"]) for m in by_stage}} for r in ranked]
    notes, missing = takeaways(record, rows, previous, features, session)
    common = header(record, session, "free", stamp)
    licence = licence_block(record)
    free = {**common, "model_label": model_label(record),
            "top3": [{"rank": i + 1, "code": d["code"], "name": d["name"], "team": d["team"],
                      "win": d["win"]} for i, d in enumerate(drivers[:3])],
            "circuit_brief": circuit_brief(record),
            # one line of the pitwall briefing is free; the rest (and every driver below P3) is not
            "teaser": ({"kind": notes[0]["kind"], "text": notes[0]["text"]} if notes else None),
            "locked": {"hidden_drivers": max(len(drivers) - 3, 0), "briefing_items": len(notes),
                       "includes": ["win", "podium", "points", "dnf", "exp_pos", "stage_shifts",
                                    "takeaways", "what_if"]},
            "hood": hood(record, session, validation), "licence": licence}
    paid = {**header(record, session, "paid", stamp), "model_label": model_label(record),
            "stages": [m for m in STAGES if m in by_stage], "drivers": drivers,
            "takeaways": notes, "coverage": {"missing": missing}, "checks": checks,
            "whatif": whatif_block(record, rows, features, session), "licence": licence,
            "integrity": {"record_sha256": canonical_sha256(record),
                          "note": "SHA-256 of the forecast record; compare with the record "
                                  "published after the race"}}
    return {"free": free, "paid": paid}


def build_scorecard(records: Sequence[Mapping[str, Any]], result: Sequence[Mapping[str, Any]],
                    now: str | None = None) -> dict[str, Any]:
    """FINAL SCORECARD of one race: each official forecast graded against the result."""
    stamp = now or dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    recs = official(records)
    if not recs:
        raise SnapshotError("No official records to grade.")
    base = next(iter(recs.values()))
    pos = {str(r["code"]): int(r["position"]) for r in result if r.get("position") not in (None, "")}
    if not pos:
        raise SnapshotError("The result has no classified positions.")
    winner = min(pos, key=lambda c: pos[c])
    podium = sorted(pos, key=lambda c: pos[c])[:3]

    def ll(rows: Iterable[Mapping[str, Any]], key: str, hit: Any) -> float:
        rows = list(rows)
        return sum(-math.log(min(max((r[key] if hit(r["code"]) else 1 - r[key]), 1e-9), 1.0))
                   for r in rows) / len(rows)

    stages = {}
    for m in STAGES:
        if m not in recs:
            continue
        rows, b0rows = driver_rows(recs[m]), driver_rows(recs[m].get("baseline") or {})
        ranked = sorted(rows, key=lambda r: -r["win"])
        picks = [r["code"] for r in sorted(rows, key=lambda r: -r["podium"])[:3]]
        won = next((r for r in rows if r["code"] == winner), None)
        stages[m] = {"status": STATUS[m], "made_at": recs[m].get("created_utc"),
                     "model_label": model_label(recs[m]), "favourite": ranked[0]["code"],
                     "favourite_win": ranked[0]["win"], "winner_win": won["win"] if won else None,
                     "winner_rank": [r["code"] for r in ranked].index(winner) + 1 if won else None,
                     "podium_picks": picks, "podium_hits": len(set(picks) & set(podium)),
                     "win_logloss": round(ll(rows, "win", lambda c: c == winner), 4),
                     "podium_logloss": round(ll(rows, "podium", lambda c: c in podium), 4),
                     "b0_win_logloss": round(ll(b0rows, "win", lambda c: c == winner), 4) if b0rows else None,
                     "b0_podium_logloss": round(ll(b0rows, "podium", lambda c: c in podium), 4) if b0rows else None}
    return {**header(base, "race", "free", stamp),
            "scorecard": {"winner": winner, "podium": podium,
                          "result": [{"code": str(r["code"]), "position": pos.get(str(r["code"])),
                                      "grid": r.get("grid"), "status": r.get("status")}
                                     for r in sorted(result, key=lambda r: (r.get("position") in (None, ""),
                                                                            int(r.get("position") or 99)))],
                          "stages": stages,
                          "reading": "Log loss: lower is better. One race proves nothing; see the track record."}}


# ---------- files and command line ----------
def load_records(folder: Path) -> list[dict[str, Any]]:
    return [json.loads(p.read_text(encoding="utf-8")) for p in sorted(folder.glob("*.json"))]


def fetch_result(season: int, rnd: int) -> list[dict[str, Any]]:
    """Race result from Jolpica (network): [{code, position, grid, status}]."""
    url = f"https://api.jolpi.ca/ergast/f1/{season}/{rnd}/results/?format=json"
    req = urllib.request.Request(url, headers={"User-Agent": "pitwall-f1 fan export"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        races = json.loads(resp.read().decode())["MRData"]["RaceTable"]["Races"]
    if not races:
        return []
    return [{"code": r["Driver"].get("code"), "position": int(r["position"]), "grid": int(r["grid"]),
             "status": r["status"]} for r in races[0]["Results"]]


def fetch_result_f1db(season: int, rnd: int) -> list[dict[str, Any]]:
    """Race result from f1db (CC BY 4.0, the licence-clean source): [{code, position, grid, status}].
    [] until f1db has published the race."""
    from ..sources.f1db_results import F1dbResults
    out = []
    for r in F1dbResults().get_results(season, rnd):
        if r.get("Position") is None:
            continue
        out.append({"code": r.get("Driver"), "position": int(r["Position"]),
                    "grid": int(r.get("GridPosition") or 0), "status": r.get("Status") or "Finished"})
    return out


def write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


def commercial_safe(payload: dict[str, Any]) -> dict[str, Any]:
    """Strip what a non-commercial feed supplies to the DISPLAY (weather forecast, OpenF1 safety-car
    rate). This does not clear the licence: probabilities may still be derived from those feeds, and
    ``licence.commercial_ok`` stays as computed, so the publisher still refuses until the source ids
    are listed in PITWALL_LICENCE_CLEARED. The genuinely safe path is a model trained without them."""
    out = json.loads(json.dumps(payload))
    brief = out.get("circuit_brief")
    if brief:
        for k in ("neutralisation_rate", "rain_mm", "air_temp_c", "track_temp_c"):
            brief[k] = None
        brief["neutralisation_note"] = "withheld in commercial-safe mode"
    if "takeaways" in out:
        out["takeaways"] = [t for t in out["takeaways"] if t.get("kind") != "weather"]
    wi = out.get("whatif")
    if wi:
        wi["neutral"] = {"rain_pct": 0, "sc_pct": 30}
    if "licence" in out:
        out["licence"]["display_stripped"] = True
    return out


def build_all(records_dir: Path, out: Path, features_dir: Path | None = None,
              results_dir: Path | None = None, validation: Mapping[str, Any] | None = None,
              now: str | None = None, fetch: bool = False,
              safe: bool = False, clean_only: bool = False,
              f1db_results: bool = False) -> dict[str, Any]:
    groups: dict[str, list[dict[str, Any]]] = {}
    for rec in load_records(records_dir):
        if clean_only and rec.get("licence_mode") != "clean":
            continue          # old records used non-commercial sources: never exported
        groups.setdefault(gp_key(rec), []).append(rec)
    index, scorecards = [], []
    for gp, recs in sorted(groups.items()):
        sessions = []
        for m in STAGES:
            if m not in official(recs):
                continue
            feats = None
            fpath = (features_dir or Path()) / f"{gp}-{m}.json" if features_dir else None
            if fpath and fpath.exists():
                feats = json.loads(fpath.read_text(encoding="utf-8"))
            snap = build_snapshot(recs, m, feats, validation, now)
            if safe:
                snap = {k: commercial_safe(v) for k, v in snap.items()}
            write_json(out / gp / f"{m}.free.json", snap["free"])
            write_json(out / gp / f"{m}.paid.json", snap["paid"])
            sessions.append(m)
            if any(r["moment"] == m and r.get("tag") == WEB_TAG for r in recs):
                extra = build_snapshot(recs, m, feats, validation, now, tag=WEB_TAG)
                for kind, payload in extra.items():
                    write_json(out / gp / f"{m}-{WEB_TAG}.{kind}.json",
                               commercial_safe(payload) if safe else payload)
        result = None
        rpath = results_dir / f"{gp}.json" if results_dir else None
        if rpath and rpath.exists():
            result = json.loads(rpath.read_text(encoding="utf-8"))
        elif fetch:
            season, rnd = (int(x) for x in gp.split("-"))
            result = (fetch_result_f1db(season, rnd) if f1db_results else fetch_result(season, rnd)) or None
        if result:
            card = build_scorecard(recs, result, now)
            write_json(out / gp / "race.free.json", card)
            scorecards.append(card)
            sessions.append("race")
        first = next(iter(official(recs).values()))
        index.append({"gp_id": gp, "season": int(first["year"]), "round": int(first["round"]),
                      "name": first.get("event"), "race_date": first.get("race_date"),
                      "sessions": sessions})
    write_json(out / "index.json", {"schema": SCHEMA, "gps": index})
    write_json(out / "scorecards.json", {"schema": SCHEMA, "scorecards": scorecards})
    return {"gps": len(index), "scorecards": len(scorecards)}


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="fan_export")
    sub = parser.add_subparsers(dest="command", required=True)
    build = sub.add_parser("build")
    build.add_argument("--records", type=Path, default=Path("predictions"))
    build.add_argument("--out", type=Path, default=Path("export"))
    build.add_argument("--features-dir", type=Path)
    build.add_argument("--results-dir", type=Path)
    build.add_argument("--validation-json", type=Path)
    build.add_argument("--fetch-results", action="store_true", help="read results from Jolpica")
    build.add_argument("--commercial-safe", action="store_true",
                       help="strip weather / OpenF1-derived display fields (does not clear the licence gate)")
    build.add_argument("--clean-only", action="store_true",
                       help="export only licence-clean records (f1db only); no Jolpica results, "
                            "no backtest validation context")
    args = parser.parse_args(argv)
    from ..data_mode import is_commercial
    if is_commercial():
        args.clean_only = True             # the paid edition exports licence-clean records only
    validation = None
    if args.clean_only:
        args.fetch_results = True          # results come from f1db, never Jolpica
        validation = None
    elif args.validation_json:
        validation = json.loads(args.validation_json.read_text(encoding="utf-8"))
    else:
        try:                       # the briefing builder parses reports/validation.md
            from ..site.briefing import validation as read_validation
            validation = read_validation(Path("."))
        except Exception:  # noqa: BLE001 - optional context only
            validation = None
    info = build_all(args.records, args.out, args.features_dir, args.results_dir, validation,
                     fetch=args.fetch_results, safe=args.commercial_safe, clean_only=args.clean_only,
                     f1db_results=args.clean_only)
    print(f"exported {info['gps']} Grand Prix, {info['scorecards']} scorecard(s) to {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
