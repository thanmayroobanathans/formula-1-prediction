"""FastF1 timing adapter (optional extra: ``pip install pitwall-ingest[fastf1]``).

FastF1 itself is MIT-licensed code, but the timing data it downloads comes
from Formula 1's live-timing service, which carries no commercial licence for
third parties. Everything from this adapter is therefore tagged
``proprietary-noncommercial`` and is dropped by ``--commercial-only``.
Useful for research, back-testing and validating the cleaning pipeline.
"""

from __future__ import annotations

from typing import Iterator

import pandas as pd

from pitwall_ingest.adapters.base import (
    FetchResult,
    SourceAdapter,
    SyncRequest,
    normalize_driver_id,
    register,
)
from pitwall_ingest.licensing import LicenseTag

SESSION_CODES = {"R": "R", "S": "S", "Q": "Q", "SQ": "SQ", "FP1": "FP1", "FP2": "FP2", "FP3": "FP3"}


def _secs(s: pd.Series) -> pd.Series:
    return pd.to_timedelta(s, errors="coerce").dt.total_seconds()


@register
class FastF1Adapter(SourceAdapter):
    name = "fastf1"
    kind = "timing"
    description = "FastF1 laps with compounds, tyre life, stints, track status (NON-commercial)"

    def license_tag(self) -> LicenseTag:
        return LicenseTag(
            source_name="FastF1 / F1 live timing",
            license_type="proprietary-noncommercial",
            commercial_allowed=False,
            attribution_text="Timing data originates from Formula 1's live-timing service, accessed "
            "via FastF1 (MIT). Unofficial; personal and non-commercial use only.",
            license_url="https://www.formula1.com/en/information/legal-notices",
        )

    def _ff1(self):
        try:
            import fastf1  # type: ignore
        except ImportError as e:  # pragma: no cover - depends on extra
            raise RuntimeError("FastF1 adapter needs `pip install pitwall-ingest[fastf1]`") from e
        cache = self.ctx.config.cache_dir / "fastf1"
        cache.mkdir(parents=True, exist_ok=True)
        fastf1.Cache.enable_cache(str(cache))
        return fastf1

    def fetch(self, req: SyncRequest) -> Iterator[FetchResult]:  # pragma: no cover - network
        ff1 = self._ff1()
        schedule = ff1.get_event_schedule(req.season, include_testing=False)
        sessions = tuple(self.settings.get("sessions") or req.sessions)
        for _, ev in schedule.iterrows():
            rnd = int(ev["RoundNumber"])
            if not req.wants(rnd):
                continue
            for code in sessions:
                try:
                    s = ff1.get_session(req.season, rnd, SESSION_CODES[code])
                    s.load(laps=True, telemetry=False, weather=False, messages=False)
                except Exception:  # session doesn't exist (e.g. no sprint) or not yet run
                    continue
                laps = self.convert(s.laps, s.results, req.season, rnd, code)
                if len(laps):
                    yield FetchResult(req.season, rnd, code, {"laps": self.tagged(laps)})

    @staticmethod
    def convert(laps: pd.DataFrame, results: pd.DataFrame | None, season: int, rnd: int, code: str) -> pd.DataFrame:
        """FastF1 ``Laps`` -> canonical laps table. Pure function, unit-tested offline."""
        idmap: dict[str, str] = {}
        if results is not None and len(results) and "DriverId" in results:
            idmap = {
                a: normalize_driver_id(i)
                for a, i in zip(results["Abbreviation"], results["DriverId"])
                if isinstance(i, str) and i
            }
        start = laps.get("LapStartDate")
        out = pd.DataFrame(
            {
                "season": season,
                "round": rnd,
                "session": code,
                "driver": laps["Driver"].map(lambda a: idmap.get(a, normalize_driver_id(a))),
                "team": laps.get("Team"),
                "lap_number": pd.to_numeric(laps["LapNumber"], errors="coerce"),
                "lap_time_s": _secs(laps["LapTime"]),
                "position": pd.to_numeric(laps.get("Position"), errors="coerce"),
                "compound": laps.get("Compound").astype("object").map(
                    lambda c: str(c).upper() if isinstance(c, str) and c else None
                ),
                "tyre_life": pd.to_numeric(laps.get("TyreLife"), errors="coerce"),
                "stint": pd.to_numeric(laps.get("Stint"), errors="coerce"),
                "pit_in": laps["PitInTime"].notna(),
                "pit_out": laps["PitOutTime"].notna(),
                "track_status": laps.get("TrackStatus").astype("object").map(
                    lambda v: str(v) if v is not None and v == v else None
                ),
                "deleted": laps.get("Deleted", pd.Series(False, index=laps.index)).fillna(False).astype(bool),
                "is_accurate": laps.get("IsAccurate", pd.Series(True, index=laps.index)).fillna(False).astype(bool),
                "lap_start_utc": pd.to_datetime(start, errors="coerce").dt.tz_localize("UTC")
                if start is not None
                else pd.NaT,
            }
        )
        out = out.dropna(subset=["lap_number"])
        out["lap_number"] = out["lap_number"].astype(int)
        return out.reset_index(drop=True)
