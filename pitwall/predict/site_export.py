"""Writes the PITWALL website's JSON (site/public/data) from the fan snapshots.

latest.json:  { raceId, raceName, generatedAt, sims, modelLabel, drivers[...] , pdfUrl? }
dossiers/<raceId>.json: the case file for that race.

Reads the already licence-clean snapshots under app/web/data (written by
`fan_export build --clean-only`), so nothing here touches a data source.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path


def _load(p: Path) -> dict:
    return json.loads(p.read_text(encoding="utf-8"))


def pick_snapshot(src: Path) -> dict | None:
    """Newest GP, preferring the full-grid payload of its latest pre-race session."""
    index = _load(src / "index.json")
    for gp in sorted(index.get("gps", []), key=lambda g: (g["season"], g["round"]), reverse=True):
        for name in ("quali.paid.json", "practice.paid.json", "pre.paid.json"):
            f = src / gp["gp_id"] / name
            if f.exists():
                return _load(f)
    return None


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
    has_grid = any(d.get("grid") for d in snap["drivers"])
    out = {
        "raceId": gp["id"],
        "title": f'{gp["name"]}, {gp["race_date"]}',
        "car": f'{gp["circuit"]} · round {gp["round"]}, {gp["season"]}',
        "weather": "Weather is not part of the licence-clean data feed; model assumes a dry race.",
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
