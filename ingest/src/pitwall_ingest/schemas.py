"""Canonical table schemas and a small, dependency-free validator.

Every adapter maps its source into these shapes, so the pipeline and the
downstream models never see source-specific column names.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

import numpy as np
import pandas as pd

from pitwall_ingest.licensing import LICENSE_COLUMNS

Kind = Literal["int", "float", "str", "bool", "datetime"]


class SchemaError(ValueError):
    def __init__(self, schema: str, errors: list[str]):
        self.schema = schema
        self.errors = errors
        super().__init__(f"{schema}: " + "; ".join(errors))


@dataclass(frozen=True)
class Col:
    name: str
    kind: Kind
    nullable: bool = True
    min: float | None = None
    max: float | None = None
    choices: tuple | None = None


@dataclass(frozen=True)
class Schema:
    name: str
    columns: tuple[Col, ...]
    key: tuple[str, ...] = ()
    licensed: bool = True  # require the four licence columns
    extra_allowed: bool = True

    @property
    def names(self) -> list[str]:
        return [c.name for c in self.columns]


LICENSE_COLS = (
    Col("source_name", "str", nullable=False),
    Col("license_type", "str", nullable=False),
    Col("commercial_allowed", "bool", nullable=False),
    Col("attribution_text", "str", nullable=False),
)

SESSION_KEY = (
    Col("season", "int", nullable=False, min=1950, max=2100),
    Col("round", "int", nullable=False, min=1, max=40),
    Col("session", "str", nullable=False, choices=("R", "S", "Q", "SQ", "FP1", "FP2", "FP3")),
)

LAPS_RAW = Schema(
    "laps_raw",
    (
        *SESSION_KEY,
        Col("driver", "str", nullable=False),
        Col("team", "str"),
        Col("lap_number", "int", nullable=False, min=1, max=200),
        Col("lap_time_s", "float", min=30, max=1200),
        Col("position", "float", min=1, max=40),
        Col("compound", "str"),
        Col("tyre_life", "float", min=0, max=120),
        Col("stint", "float", min=1, max=20),
        Col("pit_in", "bool", nullable=False),
        Col("pit_out", "bool", nullable=False),
        Col("track_status", "str"),
        Col("deleted", "bool"),
        Col("is_accurate", "bool"),
        Col("lap_start_utc", "datetime"),
        *LICENSE_COLS,
    ),
    key=("season", "round", "session", "driver", "lap_number"),
)

LAPS_CLEAN = Schema(
    "laps_clean",
    (
        *LAPS_RAW.columns,
        Col("stint_id", "int", nullable=False, min=1, max=20),
        Col("stint_lap", "int", nullable=False, min=1),
        Col("tyre_age_laps", "float", min=0, max=120),
        Col("fuel_kg_est", "float", min=0, max=200),
        Col("fuel_corrected_s", "float"),
        Col("normalized_s", "float"),
        Col("is_clean", "bool", nullable=False),
        Col("exclusion_reason", "str"),
        Col("air_temp_c", "float", min=-30, max=60),
        Col("track_temp_proxy_c", "float", min=-30, max=90),
        Col("wind_speed_ms", "float", min=0, max=80),
        Col("wind_dir_deg", "float", min=0, max=360),
        Col("precip_mm_h", "float", min=0, max=300),
        Col("humidity_pct", "float", min=0, max=100),
    ),
    key=LAPS_RAW.key,
)

WEATHER_HOURLY = Schema(
    "weather_hourly",
    (
        Col("time_utc", "datetime", nullable=False),
        Col("lat", "float", nullable=False, min=-90, max=90),
        Col("lon", "float", nullable=False, min=-180, max=180),
        Col("air_temp_c", "float", min=-60, max=60),
        Col("skin_temp_c", "float", min=-60, max=90),
        Col("solar_wm2", "float", min=0, max=1500),
        Col("wind_speed_ms", "float", min=0, max=80),
        Col("wind_dir_deg", "float", min=0, max=360),
        Col("precip_mm_h", "float", min=0, max=300),
        Col("humidity_pct", "float", min=0, max=100),
        *LICENSE_COLS,
    ),
    key=("time_utc", "lat", "lon"),
)

RACES = Schema(
    "races",
    (
        Col("season", "int", nullable=False, min=1950, max=2100),
        Col("round", "int", nullable=False, min=1, max=40),
        Col("race_date", "str"),
        Col("race_start_utc", "datetime"),
        Col("circuit_id", "str"),
        Col("circuit_lat", "float", min=-90, max=90),
        Col("circuit_lon", "float", min=-180, max=180),
        Col("scheduled_laps", "float", min=1, max=200),
        *LICENSE_COLS,
    ),
    key=("season", "round"),
)

RESULTS = Schema(
    "results",
    (
        Col("season", "int", nullable=False),
        Col("round", "int", nullable=False),
        Col("driver", "str", nullable=False),
        Col("team", "str"),
        Col("grid", "float", min=0, max=40),
        Col("finish_position", "float", min=1, max=40),
        Col("classified", "bool", nullable=False),
        Col("status", "str"),
        Col("points", "float", min=0),
        *LICENSE_COLS,
    ),
    key=("season", "round", "driver"),
)

PIT_STOPS = Schema(
    "pit_stops",
    (
        Col("season", "int", nullable=False),
        Col("round", "int", nullable=False),
        Col("driver", "str", nullable=False),
        Col("stop", "int", nullable=False, min=1),
        Col("lap", "int", nullable=False, min=0),
        Col("duration_s", "float", min=0),
        *LICENSE_COLS,
    ),
    key=("season", "round", "driver", "stop"),
)

KALMAN_OBS = Schema(
    "kalman_observations",
    (
        *SESSION_KEY,
        Col("driver", "str", nullable=False),
        Col("lap_number", "int", nullable=False),
        Col("stint_id", "int", nullable=False),
        Col("compound", "str"),
        Col("tyre_age_laps", "float"),
        Col("fuel_kg_est", "float"),
        Col("lap_time_s", "float", nullable=False),
        Col("fuel_corrected_s", "float", nullable=False),
        Col("normalized_s", "float", nullable=False),
        Col("obs_noise_s", "float", nullable=False, min=0),
        *LICENSE_COLS,
    ),
    key=("season", "round", "session", "driver", "lap_number"),
)

PL_RACES = Schema(
    "plackett_luce_races",
    (
        Col("season", "int", nullable=False),
        Col("round", "int", nullable=False),
        Col("driver", "str", nullable=False),
        Col("team", "str"),
        Col("grid", "float"),
        Col("finish_position", "float"),
        Col("classified", "bool", nullable=False),
        Col("pace_median_s", "float"),
        Col("pace_rank", "float"),
        Col("n_clean_laps", "int", nullable=False, min=0),
        Col("n_stints", "int", nullable=False, min=0),
        Col("mean_air_temp_c", "float"),
        Col("rain_fraction", "float", min=0, max=1),
        *LICENSE_COLS,
    ),
    key=("season", "round", "driver"),
)

ALL_SCHEMAS = {s.name: s for s in (LAPS_RAW, LAPS_CLEAN, WEATHER_HOURLY, RACES, RESULTS, PIT_STOPS, KALMAN_OBS, PL_RACES)}


def _kind_ok(series: pd.Series, kind: Kind) -> bool:
    s = series.dropna()
    if s.empty:
        return True
    if kind == "datetime":
        return pd.api.types.is_datetime64_any_dtype(series)
    if kind == "bool":
        return pd.api.types.is_bool_dtype(series) or s.map(lambda v: isinstance(v, (bool, np.bool_))).all()
    if kind == "int":
        if pd.api.types.is_integer_dtype(series):
            return True
        return pd.api.types.is_numeric_dtype(series) and bool((s == np.floor(s)).all())
    if kind == "float":
        return pd.api.types.is_numeric_dtype(series) and not pd.api.types.is_bool_dtype(series)
    if kind == "str":
        return s.map(lambda v: isinstance(v, str)).all()
    return False


def validate(df: pd.DataFrame, schema: Schema, *, raise_on_error: bool = True) -> list[str]:
    errors: list[str] = []
    for col in schema.columns:
        if col.name not in df.columns:
            if not col.nullable or col.name in LICENSE_COLUMNS:
                errors.append(f"missing required column {col.name!r}")
            continue
        series = df[col.name]
        if not col.nullable and series.isna().any():
            errors.append(f"{col.name}: {int(series.isna().sum())} nulls in non-nullable column")
        if not _kind_ok(series, col.kind):
            errors.append(f"{col.name}: expected {col.kind}, got {series.dtype}")
            continue
        if col.kind in ("int", "float") and len(series.dropna()):
            s = series.dropna().astype(float)
            if col.min is not None and (s < col.min).any():
                errors.append(f"{col.name}: {(s < col.min).sum()} values below {col.min}")
            if col.max is not None and (s > col.max).any():
                errors.append(f"{col.name}: {(s > col.max).sum()} values above {col.max}")
        if col.choices is not None:
            bad = set(series.dropna().unique()) - set(col.choices)
            if bad:
                errors.append(f"{col.name}: unexpected values {sorted(map(str, bad))[:5]}")
    if schema.key and all(k in df.columns for k in schema.key):
        dup = df.duplicated(list(schema.key)).sum()
        if dup:
            errors.append(f"{int(dup)} duplicate rows on key {schema.key}")
    if not schema.extra_allowed:
        extra = set(df.columns) - set(schema.names)
        if extra:
            errors.append(f"unexpected columns {sorted(extra)}")
    if errors and raise_on_error:
        raise SchemaError(schema.name, errors)
    return errors


def conform(df: pd.DataFrame, schema: Schema) -> pd.DataFrame:
    """Add missing nullable columns and coerce dtypes so files are stable."""
    out = df.copy()
    for col in schema.columns:
        if col.name not in out.columns:
            out[col.name] = pd.NA if col.kind in ("str",) else (pd.NaT if col.kind == "datetime" else np.nan)
        if col.kind == "datetime":
            out[col.name] = pd.to_datetime(out[col.name], utc=True, errors="coerce")
        elif col.kind == "float":
            out[col.name] = pd.to_numeric(out[col.name], errors="coerce").astype("float64")
        elif col.kind == "int" and not col.nullable:
            out[col.name] = pd.to_numeric(out[col.name], errors="coerce").astype("int64")
        elif col.kind == "bool" and not col.nullable:
            out[col.name] = out[col.name].fillna(False).astype(bool)
        elif col.kind == "str":
            out[col.name] = out[col.name].astype("object").where(out[col.name].notna(), None)
    front = [c for c in schema.names if c in out.columns]
    rest = [c for c in out.columns if c not in front]
    return out[front + rest]
