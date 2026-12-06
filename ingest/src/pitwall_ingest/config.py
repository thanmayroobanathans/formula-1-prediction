"""Configuration: ``pitwall.toml`` deep-merged over safe defaults.

Defaults are deliberately conservative: only f1db (CC BY 4.0) is enabled, and
no weather endpoint is configured, so a fresh checkout cannot accidentally
pull non-commercial data.
"""

from __future__ import annotations

import copy
import os
import tomllib
from dataclasses import dataclass
from pathlib import Path
from typing import Any

DEFAULTS: dict[str, Any] = {
    "data_dir": "data",
    "cache_dir": "",  # default: <data_dir>/cache
    "sources": {
        "f1db": {"enabled": True, "path": "", "release": "latest"},
        "jolpica": {
            "enabled": False,
            "base_url": "https://api.jolpi.ca/ergast/f1",
            "commercial_agreement_ref": "",
            "min_interval_s": 0.3,
        },
        "fastf1": {"enabled": False, "sessions": ["R"]},
        "licensed_timing": {"enabled": False, "path": "licensed/timing"},
        "synthetic": {"enabled": False, "seed": 7},
    },
    "weather": {
        "adapter": "none",  # none | local | http
        "max_gap_hours": 1.5,
        "local": {
            "path": "weather",
            "format": "era5",  # era5 | canonical
            "source_name": "ERA5 hourly (Copernicus C3S)",
            "license_type": "Copernicus-CC-BY-4.0",
            "commercial_allowed": True,
            "attribution_text": (
                "Generated using Copernicus Climate Change Service information. Neither the "
                "European Commission nor ECMWF is responsible for any use that may be made of "
                "the Copernicus information or data it contains."
            ),
            "license_url": "https://creativecommons.org/licenses/by/4.0/",
        },
        "http": {
            "source_name": "",
            "url_template": "",
            "api_key_env": "PITWALL_WEATHER_API_KEY",
            "api_key_param": "apikey",
            "api_key_header": "",
            "response_path": "hourly",
            "layout": "columnar",  # columnar | records
            "time_format": "iso",  # iso | epoch
            "field_map": {},
            "license_type": "proprietary-commercial",
            "commercial_allowed": True,
            "agreement_ref": "",
            "attribution_text": "",
            "license_url": "",
        },
    },
    "cleaning": {
        "exclude_lap1": True,
        "slow_lap_factor": 1.07,
        "neutralized_factor": 1.15,
        "sc_restart_buffer_laps": 1,
        "min_stint_laps": 3,
        "fuel_start_kg": 100.0,
        "fuel_effect_s_per_kg": 0.03,
        "track_temp_solar_coeff": 0.025,
    },
    "predictions": {
        "sink": "local",  # local | s3 | git
        "local_dir": "~/.pitwall/private/predictions",
        "s3_bucket": "",
        "s3_prefix": "predictions/",
        "git_repo_dir": "",
        "public_history_dir": "public/history",
        "embargo_hours": 2.0,
    },
    "dashboard": {"freshness_hours": {"raw": 24 * 8, "clean": 24 * 8, "export": 24 * 8}},
}


def _deep_merge(base: dict, over: dict) -> dict:
    out = copy.deepcopy(base)
    for k, v in over.items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = _deep_merge(out[k], v)
        else:
            out[k] = v
    return out


@dataclass
class Config:
    raw: dict
    path: Path | None = None

    @classmethod
    def load(cls, path: str | Path | None = None, overrides: dict | None = None) -> "Config":
        data: dict = {}
        p = Path(path) if path else None
        if p is None:
            env = os.environ.get("PITWALL_CONFIG")
            p = Path(env) if env else Path("pitwall.toml")
        if p.exists():
            data = tomllib.loads(p.read_text())
        else:
            p = None
        merged = _deep_merge(DEFAULTS, data)
        if overrides:
            merged = _deep_merge(merged, overrides)
        return cls(merged, p)

    def __getitem__(self, k: str) -> Any:
        return self.raw[k]

    @property
    def base_dir(self) -> Path:
        return self.path.parent if self.path else Path.cwd()

    def resolve(self, p: str) -> Path:
        q = Path(os.path.expanduser(p))
        return q if q.is_absolute() else self.base_dir / q

    @property
    def data_dir(self) -> Path:
        env = os.environ.get("PITWALL_DATA_DIR")
        return self.resolve(env or self.raw["data_dir"])

    @property
    def cache_dir(self) -> Path:
        return self.resolve(self.raw["cache_dir"]) if self.raw["cache_dir"] else self.data_dir / "cache"
