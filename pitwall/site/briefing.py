"""Briefing data: every pitwall-f1 artifact the decision page needs, in one JSON file.

    python pitwall/site/briefing.py          # -> docs/data/briefing.json

Standard library only (a GitHub job runs it without installs). Reads, never writes, the
project's own outputs:
- predictions/*.json            every saved forecast (official and tagged), with B0;
- reports/validation.md         walk-forward / CPCV win log loss per model and moment,
                                gate decisions;
- reports/opt_checkpoint.json   the U1 optimiser: trials, gate, best candidate evidence;
- reports/final_config.json     which model is live at each moment; FINAL_RUN.json lock;
- reports/market_backtest.md    engine vs Polymarket;
- docs/data/why-<stem>.json     factor contributions, when a race report saved them.
Missing files become explicit "absent" markers, never invented numbers.
"""
from __future__ import annotations

import datetime as dt
import json
import re
from pathlib import Path
from typing import Any

ROOT = Path(".")
OUT = Path("docs/data/briefing.json")
MOMENTS = ("pre", "practice", "quali")
OPT_SPACE = 168          # candidates in pitwall/predict/optimize_until_target.py
N_SIMS = 20_000          # Monte Carlo races behind every forecast (models/base.py)


def md_tables(text: str) -> list[tuple[str, list[dict[str, str]]]]:
    """Every Markdown table with the heading it sits under: [(heading, rows)]."""
    out, heading, lines = [], "", text.splitlines()
    i = 0
    while i < len(lines):
        line = lines[i]
        if line.startswith("#"):
            heading = line.lstrip("#").strip()
        if line.startswith("|") and i + 1 < len(lines) and re.match(r"^\|[-| :]+\|$",
                                                                   lines[i + 1].strip()):
            head = [c.strip() for c in line.strip().strip("|").split("|")]
            rows, j = [], i + 2
            while j < len(lines) and lines[j].startswith("|"):
                cells = [c.strip() for c in lines[j].strip().strip("|").split("|")]
                rows.append(dict(zip(head, cells)))
                j += 1
            out.append((heading, rows))
            i = j
            continue
        i += 1
    return out


def num(text: str | None) -> float | None:
    try:
        return float(str(text).replace("%", "").strip())
    except (TypeError, ValueError):
        return None


def record_rows(drivers: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [{"code": d.get("Driver"), "id": d.get("DriverId"), "team": d.get("TeamId"),
             "win": d.get("P_win"), "podium": d.get("P_podium"), "points": d.get("P_points"),
             "dnf": d.get("P_dnf"), "exp": d.get("ExpectedPosition")} for d in drivers]


def records(folder: Path) -> list[dict[str, Any]]:
    out = []
    for path in sorted((folder / "predictions").glob("*.json")):
        r = json.loads(path.read_text(encoding="utf-8"))
        pipe = r.get("pipeline", {})
        out.append({
            "stem": path.stem, "year": r.get("year"), "round": r.get("round"),
            "event": r.get("event"), "moment": r.get("moment"), "tag": r.get("tag"),
            "created": r.get("created_utc"), "race_date": r.get("race_date"),
            "git": r.get("git"), "config_hash": r.get("config_hash"),
            "version": r.get("version"),
            "models": pipe.get("moment", {}).get("models", []), "note": pipe.get("note", ""),
            "availability": r.get("availability", {}), "warnings": r.get("warnings", []),
            "notes": r.get("notes", []), "drivers": record_rows(r.get("drivers", [])),
            "b0": record_rows((r.get("baseline") or {}).get("drivers", []))})
    return out


def validation(folder: Path) -> dict[str, Any]:
    path = folder / "reports" / "validation.md"
    if not path.exists():
        return {"absent": True}
    moments: dict[str, list[dict[str, Any]]] = {}
    gates = []
    for heading, rows in md_tables(path.read_text(encoding="utf-8")):
        hit = re.match(r"Moment: (\w+)", heading)
        if hit and rows and "Model" in rows[0] and "WF win LL 2024-25" in rows[0]:
            moments[hit.group(1)] = [{
                "model": r["Model"], "wf_2024_25": num(r.get("WF win LL 2024-25")),
                "wf_2025": num(r.get("WF win LL 2025")),
                "cpcv_median": num(r.get("win median")),
                "cpcv_p5": num(r.get("win P5")), "cpcv_p95": num(r.get("win P95")),
                "podium_cpcv_median": num(r.get("podium median"))} for r in rows]
        if heading.startswith("Gate decisions"):
            gates = [{"moment": r["Moment"], "candidate": r["Candidate"],
                      "trials": int(num(r["Trials"]) or 0), "gate": r["Gate"]} for r in rows]
    return {"moments": moments, "gates": gates}


def optimiser(folder: Path) -> dict[str, Any]:
    path = folder / "reports" / "opt_checkpoint.json"
    if not path.exists():
        return {"absent": True}
    state = json.loads(path.read_text(encoding="utf-8"))
    done = state.get("done", {})
    best = done.get(state.get("best") or "", {})
    passed = bool(state.get("gate_passed"))
    exit_code = 0 if passed else (3 if len(done) >= OPT_SPACE else 2)
    moments = {}
    for moment, m in (best.get("moments") or {}).items():
        c = m.get("compare", {})
        moments[moment] = {k: c.get(k) for k in ("win_logloss", "win_brier", "podium_logloss",
                                                  "podium_brier")}
        moments[moment]["wf_pass"] = m.get("wf_pass")
        moments[moment]["why"] = m.get("why", [])
        moments[moment]["cpcv_median"] = m.get("cpcv_median")
    return {"slices": state.get("slice"), "done": len(done), "space": OPT_SPACE,
            "gate_passed": passed, "exit": exit_code, "updated": state.get("updated"),
            "best": {"id": best.get("id"), "config": best.get("config"),
                     "objective": best.get("objective"), "moments": moments}}


def final_config(folder: Path) -> dict[str, Any]:
    path = folder / "reports" / "final_config.json"
    lock = folder / "reports" / "FINAL_RUN.json"
    out: dict[str, Any] = {"absent": not path.exists()}
    if path.exists():
        cfg = json.loads(path.read_text(encoding="utf-8"))
        out.update({"moments": {m: c.get("models", []) for m, c in cfg.get("moments", {}).items()},
                    "note": cfg.get("note", ""), "created": cfg.get("created", ""),
                    "git": cfg.get("git", "")})
    out["final_run"] = json.loads(lock.read_text(encoding="utf-8")) if lock.exists() else None
    return out


def market(folder: Path) -> dict[str, Any]:
    path = folder / "reports" / "market_backtest.md"
    if not path.exists():
        return {"absent": True}
    text = path.read_text(encoding="utf-8")
    races = re.search(r"(\d+) with a verified Polymarket", text)
    rows = []
    for heading, table in md_tables(text):
        if heading == "Accuracy":
            for r in table:
                e, m = (r.get("Win LL (engine / market)") or "/").split("/")
                lo, hi = re.findall(r"[-+]?\d*\.\d+", r.get("Win LL diff 95% CI", "")) or [None, None]
                rows.append({"moment": r["Moment"], "model": r["Model"],
                             "races": int(num(r["Races"]) or 0), "engine": num(e),
                             "market": num(m), "ci_low": num(lo), "ci_high": num(hi),
                             "dm_p": num(r.get("DM p (engine better)"))})
    return {"races": int(races.group(1)) if races else 0, "rows": rows}


def factors(folder: Path) -> dict[str, Any]:
    out = {}
    for path in sorted((folder / "docs" / "data").glob("why-*.json")):
        out[path.stem.removeprefix("why-")] = json.loads(path.read_text(encoding="utf-8"))
    return out


def build(folder: Path = ROOT) -> dict[str, Any]:
    return {"generated": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
            "n_sims": N_SIMS, "records": records(folder), "validation": validation(folder),
            "optimiser": optimiser(folder), "final_config": final_config(folder),
            "market": market(folder), "factors": factors(folder)}


SNAPSHOT = Path("docs/briefing/sample.js")


def main(argv: list[str] | None = None) -> int:
    import sys
    args = sys.argv[1:] if argv is None else argv
    data = build()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(data, separators=(",", ":")), encoding="utf-8")
    print(f"wrote {OUT} ({OUT.stat().st_size // 1024} KB, {len(data['records'])} records)")
    if "--snapshot" in args:   # the page's fallback when the live file cannot be loaded
        SNAPSHOT.parent.mkdir(parents=True, exist_ok=True)
        SNAPSHOT.write_text("/* Dated snapshot of docs/data/briefing.json: shown, labelled, only when "
                            "the live file cannot be loaded. Regenerate: python "
                            "pitwall/site/briefing.py --snapshot */\nwindow.PITWALL_SNAPSHOT = "
                            + json.dumps(data, separators=(",", ":")) + ";\n", encoding="utf-8")
        print(f"wrote {SNAPSHOT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
