"""f1db (https://github.com/f1db/f1db) — CC BY 4.0, commercial use allowed with attribution.

Provides race calendar + circuit coordinates, classified results, starting
grid and pit stops. f1db does **not** contain lap-by-lap times, so for
commercial lap-level features you need a licensed timing feed
(see ``licensed_timing``).
"""

from __future__ import annotations

import io
import re
import zipfile
from pathlib import Path
from typing import Iterator

import numpy as np
import pandas as pd

from pitwall_ingest.adapters.base import (
    FetchResult,
    SourceAdapter,
    SyncRequest,
    normalize_driver_id,
    register,
)
from pitwall_ingest.licensing import LicenseTag

RELEASE_URL = "https://github.com/f1db/f1db/releases/{path}/f1db-csv.zip"

_CAMEL = re.compile(r"(?<!^)(?=[A-Z])")


def snake(name: str) -> str:
    return _CAMEL.sub("_", name).lower()


class F1dbSource:
    """Reads the f1db CSV release from a zip file or an extracted directory."""

    def __init__(self, path: Path):
        self.path = Path(path)

    def read(self, table: str) -> pd.DataFrame:
        fname = f"f1db-{table}.csv"
        if self.path.is_dir():
            df = pd.read_csv(self.path / fname, low_memory=False)
        else:
            with zipfile.ZipFile(self.path) as z:
                with z.open(fname) as f:
                    df = pd.read_csv(io.BytesIO(f.read()), low_memory=False)
        df.columns = [snake(c) for c in df.columns]
        return df


@register
class F1dbAdapter(SourceAdapter):
    name = "f1db"
    kind = "reference"
    description = "f1db CSV release: calendar, circuits, results, grid, pit stops (CC BY 4.0)"

    def license_tag(self) -> LicenseTag:
        return LicenseTag(
            source_name="F1DB",
            license_type="CC-BY-4.0",
            commercial_allowed=True,
            attribution_text="Formula 1 data from F1DB (https://github.com/f1db/f1db), "
            "© F1DB contributors, licensed CC BY 4.0.",
            license_url="https://creativecommons.org/licenses/by/4.0/",
            notes="F1, FORMULA ONE and related marks are trade marks of Formula One Licensing B.V.; "
            "data licence does not grant trade-mark rights.",
        )

    # -- source location -----------------------------------------------------
    def _source(self) -> F1dbSource:
        local = self.settings.get("path") or ""
        if local:
            return F1dbSource(self.ctx.config.resolve(local))
        release = self.settings.get("release", "latest")
        path = "latest/download" if release == "latest" else f"download/{release}"
        dest = self.ctx.config.cache_dir / "f1db" / release / "f1db-csv.zip"
        ttl = 6 * 3600 if release == "latest" else None
        self.ctx.cache.get_file(RELEASE_URL.format(path=path), dest, ttl_s=ttl)
        return F1dbSource(dest)

    def version_key(self) -> str:
        src = self._source()
        st = src.path.stat()
        return f"{src.path.name}:{st.st_size}:{int(st.st_mtime)}"

    # -- tables --------------------------------------------------------------
    def load_tables(self, season: int) -> dict[str, pd.DataFrame]:
        src = self._source()
        races = src.read("races")
        races = races[races["year"] == season].copy()
        circuits = src.read("circuits")[["id", "latitude", "longitude"]].rename(
            columns={"id": "circuit_id", "latitude": "circuit_lat", "longitude": "circuit_lon"}
        )
        races = races.merge(circuits, on="circuit_id", how="left")
        start = pd.to_datetime(
            races["date"].astype(str) + " " + races["time"].fillna("").astype(str),
            utc=True,
            errors="coerce",
        )
        races_out = pd.DataFrame(
            {
                "season": races["year"].astype(int),
                "round": races["round"].astype(int),
                "race_date": races["date"].astype(str),
                "race_start_utc": start,
                "circuit_id": races["circuit_id"].astype(str),
                "circuit_lat": races["circuit_lat"].astype(float),
                "circuit_lon": races["circuit_lon"].astype(float),
                "scheduled_laps": pd.to_numeric(
                    races.get("scheduled_laps", races["laps"]), errors="coerce"
                ).fillna(pd.to_numeric(races["laps"], errors="coerce")),
            }
        )

        res = src.read("races-race-results")
        res = res[res["year"] == season]
        pos = pd.to_numeric(res["position_number"], errors="coerce")
        results = pd.DataFrame(
            {
                "season": res["year"].astype(int),
                "round": res["round"].astype(int),
                "driver": res["driver_id"].map(normalize_driver_id),
                "team": res["constructor_id"].astype(str),
                "grid": pd.to_numeric(res["grid_position_number"], errors="coerce"),
                "finish_position": pos,
                "classified": pos.notna(),
                "status": np.where(pos.notna(), "Finished", res["reason_retired"].fillna(res["position_text"]).astype(str)),
                "points": pd.to_numeric(res["points"], errors="coerce").fillna(0.0),
            }
        )
        # shared cars (1950s) can duplicate a driver within one race; keep best result
        results = results.sort_values("finish_position").drop_duplicates(["season", "round", "driver"])

        ps = src.read("races-pit-stops")
        ps = ps[ps["year"] == season]
        pits = pd.DataFrame(
            {
                "season": ps["year"].astype(int),
                "round": ps["round"].astype(int),
                "driver": ps["driver_id"].map(normalize_driver_id),
                "stop": pd.to_numeric(ps["stop"], errors="coerce").astype("Int64"),
                "lap": pd.to_numeric(ps["lap"], errors="coerce").astype("Int64"),
                "duration_s": pd.to_numeric(ps["time_millis"], errors="coerce") / 1000.0,
            }
        ).dropna(subset=["stop", "lap"])
        pits["stop"] = pits["stop"].astype(int)
        pits["lap"] = pits["lap"].astype(int)
        pits = pits.drop_duplicates(["season", "round", "driver", "stop"])
        return {"races": races_out, "results": results, "pit_stops": pits}

    def fetch(self, req: SyncRequest) -> Iterator[FetchResult]:
        tables = self.load_tables(req.season)
        for rnd in sorted(tables["races"]["round"].unique()):
            if not req.wants(int(rnd)):
                continue
            part = {k: self.tagged(v[v["round"] == rnd].reset_index(drop=True)) for k, v in tables.items()}
            if part["results"].empty:  # future race: calendar only
                part = {"races": part["races"]}
            yield FetchResult(req.season, int(rnd), "R", part)
