"""Writes the PITWALL website's JSON (site/public/data) from the fan snapshots.

latest.json:  { raceId, raceName, raceDate, session, forecastAt, generatedAt, sims, modelLabel, drivers[...] , pdfUrl? }
dossiers/<raceId>.json: the case file for that race.

Reads the already licence-clean snapshots under app/web/data (written by
`fan_export build --clean-only`), so nothing here touches a data source.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from .fan_export import MODEL_LABELS, WEB_TAG

BASELINE_LABEL = MODEL_LABELS["B0 grid slot"]


def _load(p: Path) -> dict:
    return json.loads(p.read_text(encoding="utf-8"))


def pick_snapshot(src: Path) -> dict | None:
    """Newest GP, latest session, best model: the extra U1 forecast when there is one, else
    the official one. The plain grid baseline is a benchmark, so it is never shown: after
    qualifying without a U1 forecast the site keeps the last model forecast before it."""
    index = _load(src / "index.json")
    for gp in sorted(index.get("gps", []), key=lambda g: (g["season"], g["round"]), reverse=True):
        names = [f"{s}{extra}.paid.json" for s in ("quali", "practice", "pre")
                 for extra in (f"-{WEB_TAG}", "")]
        for name in names:
            f = src / gp["gp_id"] / name
            if f.exists():
                snap = _load(f)
                if snap.get("model_label") == BASELINE_LABEL:
                    continue
                snap["_session"] = name.split(".")[0].split("-")[0]  # quali / practice / pre
                free = src / gp["gp_id"] / name.replace(".paid.", ".free.")
                if free.exists():  # the free payload of the same session carries the weather
                    snap["_brief"] = _load(free).get("circuit_brief") or {}
                return snap
    return None


NO_WEATHER = "Not in the forecast feed · model assumes a dry race."


def weather_text(snap: dict) -> str:
    """Real forecast (Open-Meteo, open mode) when the record has one, else the dry default."""
    brief = snap.get("_brief") or snap.get("circuit_brief") or {}
    mm, air = brief.get("rain_mm"), brief.get("air_temp_c")
    sources = {src.get("id") for src in (snap.get("licence") or {}).get("sources", [])}
    if mm is None or "open-meteo" not in sources:  # clean records carry zero placeholders
        return NO_WEATHER
    text = f"Forecast {float(mm):.1f} mm rain"
    if air is not None:
        text += f", air {float(air):.0f}°C"
    return text + (" · model treats it as a dry race." if float(mm) < 1 else " · wet-race risk.")


def to_latest(snap: dict, pdf_url: str | None = None) -> dict:
    gp = snap["gp"]
    drivers = [
        {
            "code": d["code"],
            "name": d["name"],
            **({"team": d["team"]} if d.get("team") else {}),
            "winProb": round(float(d["win"]), 6),
            "podiumProb": round(float(d["podium"]), 6),
        }
        for d in snap["drivers"]
    ]
    out: dict = {
        "raceId": gp["id"],
        "raceName": f'{gp["name"]} Grand Prix' if "Grand Prix" not in gp["name"] else gp["name"],
        "raceDate": gp.get("race_date"),
        "session": snap.get("_session"),
        "forecastAt": snap.get("made_at"),  # when the forecast was made; generatedAt is the export time
        "generatedAt": snap["generated_at"],
        "modelLabel": snap.get("model_label"),
        "drivers": sorted(drivers, key=lambda d: -d["winProb"]),
    }
    n = (snap.get("whatif") or {}).get("n_sims")
    if n:
        out["sims"] = int(n)
    if pdf_url:
        out["pdfUrl"] = pdf_url
    return {k: v for k, v in out.items() if v is not None}


def to_dossier(snap: dict, pdf_url: str | None = None) -> dict:
    gp = snap["gp"]
    ranked = sorted(snap["drivers"], key=lambda d: d.get("exp_pos", 99))
    podium = ", ".join(f'{d["code"]} ({d["podium"] * 100:.0f}%)' for d in sorted(snap["drivers"], key=lambda d: -d["podium"])[:3])
    dnf = max(snap["drivers"], key=lambda d: d["dnf"])
    field_dnf = sum(d["dnf"] for d in snap["drivers"]) / len(snap["drivers"])
    has_grid = snap.get("_session") == "quali" or any(d.get("grid") for d in snap["drivers"])
    out = {
        "raceId": gp["id"],
        "title": f'{gp["name"]}, {gp["race_date"]}',
        "car": f'{gp["circuit"]} · round {gp["round"]}, {gp["season"]}',
        "weather": weather_text(snap),
        "gridToFinish": (
            f'Best expected finish: {ranked[0]["code"]} (P{ranked[0]["exp_pos"]:.1f})'
            + ("" if has_grid else " · grid not set yet, pre-weekend strength only")
        ),
        "safetyCar": f'Highest retirement risk {dnf["code"]} {dnf["dnf"] * 100:.0f}% vs field {field_dnf * 100:.0f}%',
        "strategy": f"Podium picks: {podium}.",
        "notes": snap.get("disclaimer", ""),
    }
    if pdf_url:
        out["pdfUrl"] = pdf_url
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--src", default="app/web/data", help="fan snapshot folder")
    ap.add_argument("--out", default="site/public/data", help="site data folder")
    ap.add_argument("--pdf-url", default=None)
    a = ap.parse_args(argv)
    snap = pick_snapshot(Path(a.src))
    if snap is None:
        print("No snapshot found; site keeps its previous data.")
        return 0
    out = Path(a.out)
    (out / "predictions").mkdir(parents=True, exist_ok=True)
    (out / "dossiers").mkdir(parents=True, exist_ok=True)
    latest = to_latest(snap, a.pdf_url)
    (out / "predictions" / "latest.json").write_text(json.dumps(latest, indent=1) + "\n", encoding="utf-8")
    (out / "dossiers" / f'{latest["raceId"]}.json').write_text(json.dumps(to_dossier(snap, a.pdf_url), indent=1) + "\n", encoding="utf-8")
    print(f'Wrote {latest["raceId"]} ({len(latest["drivers"])} drivers) to {out}')
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
