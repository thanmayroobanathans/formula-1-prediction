"""Bring-your-own licensed timing feed.

This is the commercial path for lap-level data. Drop files exported from a
feed you hold a commercial licence for into a directory with a
``license.json`` manifest::

    licensed/timing/
      license.json                 # LicenseTag fields, incl. agreement_ref
      2026/r01_R.parquet           # canonical laps schema (csv also accepted)
      2026/r02_R.csv

``license.json`` example::

    {"source_name": "Acme Motorsport Data", "license_type": "proprietary-commercial",
     "commercial_allowed": true, "agreement_ref": "ACME-2026-0042",
     "attribution_text": "Timing data © Acme Motorsport Data, used under licence."}
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Iterator

import pandas as pd

from pitwall_ingest.adapters.base import FetchResult, SourceAdapter, SyncRequest, register
from pitwall_ingest.licensing import LicenseTag
from pitwall_ingest.schemas import LAPS_RAW, conform, validate

_PART = re.compile(r"r(\d+)_([A-Z0-9]+)$")


@register
class LicensedTimingAdapter(SourceAdapter):
    name = "licensed_timing"
    kind = "timing"
    description = "Local files from a timing feed you license; licence read from license.json"

    @property
    def root(self) -> Path:
        return self.ctx.config.resolve(self.settings.get("path", "licensed/timing"))

    def license_tag(self) -> LicenseTag:
        manifest = self.root / "license.json"
        if not manifest.exists():
            raise FileNotFoundError(f"{manifest} is required: every licensed feed must declare its terms")
        return LicenseTag.from_dict(json.loads(manifest.read_text()))

    def version_key(self) -> str:
        files = sorted(self.root.rglob("r*_*.*"))
        return ";".join(f"{p.name}:{p.stat().st_size}:{int(p.stat().st_mtime)}" for p in files)

    def fetch(self, req: SyncRequest) -> Iterator[FetchResult]:
        season_dir = self.root / str(req.season)
        if not season_dir.exists():
            return
        for f in sorted(season_dir.iterdir()):
            m = _PART.match(f.stem)
            if not m or f.suffix not in (".parquet", ".csv"):
                continue
            rnd, session = int(m.group(1)), m.group(2)
            if not req.wants(rnd) or session not in req.sessions:
                continue
            df = pd.read_parquet(f) if f.suffix == ".parquet" else pd.read_csv(f)
            df["season"], df["round"], df["session"] = req.season, rnd, session
            df = conform(self.tagged(df), LAPS_RAW)
            validate(df, LAPS_RAW)
            yield FetchResult(req.season, rnd, session, {"laps": df})
