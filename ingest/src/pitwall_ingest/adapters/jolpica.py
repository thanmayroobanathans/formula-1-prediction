"""Jolpica-F1 (Ergast-compatible) timing adapter.

Licence reality (checked Dec 2026): the public API is free for
non-commercial use only and its data is CC BY-NC-SA 4.0. Commercial use needs
a separate agreement with the maintainers. This adapter therefore tags data
non-commercial unless ``commercial_agreement_ref`` is set in config.

Jolpica has lap times, positions, pit stops and results, but no tyre
compounds or track-status flags; the cleaning pipeline infers neutralised
laps for sources like this.
"""

from __future__ import annotations

from typing import Iterator

import numpy as np
import pandas as pd

from pitwall_ingest.adapters.base import (
    FetchResult,
    SourceAdapter,
    SyncRequest,
    normalize_driver_id,
    parse_laptime,
    register,
)
from pitwall_ingest.licensing import LicenseTag

PAGE = 100


@register
class JolpicaAdapter(SourceAdapter):
    name = "jolpica"
    kind = "timing"
    description = "Jolpica-F1 laps, pit stops, results (CC BY-NC-SA 4.0 unless you hold an agreement)"

    def license_tag(self) -> LicenseTag:
        ref = (self.settings.get("commercial_agreement_ref") or "").strip()
        attribution = "Lap and results data from the Jolpica-F1 API (https://github.com/jolpica/jolpica-f1)."
        if ref:
            return LicenseTag(
                source_name="Jolpica-F1",
                license_type="proprietary-commercial",
                commercial_allowed=True,
                attribution_text=attribution,
                agreement_ref=ref,
                notes="Commercial use under a separate agreement with the Jolpica maintainers.",
            )
        return LicenseTag(
            source_name="Jolpica-F1",
            license_type="CC-BY-NC-SA-4.0",
            commercial_allowed=False,
            attribution_text=attribution + " Licensed CC BY-NC-SA 4.0.",
            license_url="https://creativecommons.org/licenses/by-nc-sa/4.0/",
        )

    @property
    def base(self) -> str:
        return self.settings.get("base_url", "https://api.jolpi.ca/ergast/f1").rstrip("/")

    def _get(self, path: str, **params) -> dict:
        self.ctx.cache.min_interval_s = float(self.settings.get("min_interval_s", 0.3))
        return self.ctx.cache.get_json(f"{self.base}/{path}", params or None)["MRData"]

    def _paged(self, path: str, key_path: tuple[str, ...]) -> list[dict]:
        """Ergast pagination; returns the concatenated list at key_path."""
        out: list[dict] = []
        offset = 0
        while True:
            md = self._get(path, limit=PAGE, offset=offset)
            node = md
            for k in key_path:
                node = node.get(k, []) if isinstance(node, dict) else node
            out.append(node)
            total = int(md.get("total", 0))
            offset += PAGE
            if offset >= total:
                break
        return out

    def _schedule(self, season: int) -> list[dict]:
        return self._get(f"{season}.json")["RaceTable"]["Races"]

    def fetch(self, req: SyncRequest) -> Iterator[FetchResult]:
        for race in self._schedule(req.season):
            rnd = int(race["round"])
            if not req.wants(rnd):
                continue
            tables = self._race_tables(req.season, rnd, race)
            if tables:
                yield FetchResult(req.season, rnd, "R", {k: self.tagged(v) for k, v in tables.items()})

    def _race_tables(self, season: int, rnd: int, race: dict) -> dict[str, pd.DataFrame]:
        lap_pages = self._paged(f"{season}/{rnd}/laps.json", ("RaceTable", "Races"))
        rows = []
        for races in lap_pages:
            for r in races:
                for lap in r.get("Laps", []):
                    for t in lap.get("Timings", []):
                        rows.append(
                            {
                                "driver": normalize_driver_id(t["driverId"]),
                                "lap_number": int(lap["number"]),
                                "lap_time_s": parse_laptime(t.get("time")),
                                "position": float(t["position"]) if t.get("position") else np.nan,
                            }
                        )
        if not rows:
            return {}
        laps = pd.DataFrame(rows).drop_duplicates(["driver", "lap_number"])

        pit_rows = []
        for races in self._paged(f"{season}/{rnd}/pitstops.json", ("RaceTable", "Races")):
            for r in races:
                for p in r.get("PitStops", []):
                    pit_rows.append(
                        {
                            "driver": normalize_driver_id(p["driverId"]),
                            "stop": int(p["stop"]),
                            "lap": int(p["lap"]),
                            "duration_s": parse_laptime(p.get("duration")),
                        }
                    )
        pits = pd.DataFrame(pit_rows, columns=["driver", "stop", "lap", "duration_s"])

        res_md = self._get(f"{season}/{rnd}/results.json", limit=PAGE)
        res_rows = []
        for r in res_md["RaceTable"]["Races"]:
            for x in r.get("Results", []):
                pos_text = x.get("positionText", "")
                classified = pos_text.isdigit()
                res_rows.append(
                    {
                        "driver": normalize_driver_id(x["Driver"]["driverId"]),
                        "team": x["Constructor"]["constructorId"],
                        "grid": float(x.get("grid", np.nan) or np.nan) or np.nan,
                        "finish_position": float(x["position"]) if classified else np.nan,
                        "classified": classified,
                        "status": x.get("status", ""),
                        "points": float(x.get("points", 0) or 0),
                    }
                )
        results = pd.DataFrame(res_rows)
        team_of = dict(zip(results.get("driver", []), results.get("team", [])))

        # pit flags + stint index from stop laps
        stops = pits.groupby("driver")["lap"].apply(sorted).to_dict() if len(pits) else {}
        laps["pit_in"] = [ln in stops.get(d, []) for d, ln in zip(laps["driver"], laps["lap_number"])]
        laps["pit_out"] = [(ln - 1) in stops.get(d, []) for d, ln in zip(laps["driver"], laps["lap_number"])]
        laps["stint"] = [
            1 + sum(1 for s in stops.get(d, []) if s < ln) for d, ln in zip(laps["driver"], laps["lap_number"])
        ]
        laps["team"] = laps["driver"].map(team_of)
        laps["compound"] = None
        laps["tyre_life"] = np.nan
        laps["track_status"] = None  # not provided -> inferred during cleaning
        laps["deleted"] = False
        laps["is_accurate"] = True

        start = pd.to_datetime(f"{race['date']} {race.get('time', '')}".strip(), utc=True, errors="coerce")
        laps = laps.sort_values(["driver", "lap_number"])
        cum = laps.groupby("driver")["lap_time_s"].cumsum() - laps["lap_time_s"]
        laps["lap_start_utc"] = start + pd.to_timedelta(cum, unit="s") if pd.notna(start) else pd.NaT
        for df in (laps, pits, results):
            df["season"], df["round"] = season, rnd
        laps["session"] = "R"

        loc = race.get("Circuit", {}).get("Location", {})
        races = pd.DataFrame(
            [
                {
                    "season": season,
                    "round": rnd,
                    "race_date": race["date"],
                    "race_start_utc": start,
                    "circuit_id": race.get("Circuit", {}).get("circuitId"),
                    "circuit_lat": float(loc.get("lat", np.nan)),
                    "circuit_lon": float(loc.get("long", np.nan)),
                    "scheduled_laps": float(laps["lap_number"].max()),
                }
            ]
        )
        return {"laps": laps.reset_index(drop=True), "pit_stops": pits, "results": results, "races": races}
