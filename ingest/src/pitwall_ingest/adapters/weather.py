"""Pluggable circuit-weather adapters.

No weather endpoint is hard-coded. Two built-ins:

* ``local`` — files you already hold (ERA5/ERA5-Land extracts from the
  Copernicus Climate Data Store, your own station logs, a paid provider's bulk
  export). ERA5 is CC BY 4.0 with Copernicus attribution, so it is a zero-cost
  commercial-safe option for historical alignment (~5-day latency, 0.25°).
* ``http`` — any paid/commercial HTTP API, configured by URL template, API
  key and field map. A key is mandatory and hosts known to be free-tier
  non-commercial are blocked (see ``endpoints.py``).

All adapters return the canonical ``weather_hourly`` schema.
"""

from __future__ import annotations

import os
from datetime import datetime
from typing import Callable, ClassVar

import numpy as np
import pandas as pd

from pitwall_ingest.adapters.base import AdapterContext
from pitwall_ingest.endpoints import assert_endpoint_allowed
from pitwall_ingest.licensing import LicenseTag, apply_tag

CANON = ["air_temp_c", "skin_temp_c", "solar_wm2", "wind_speed_ms", "wind_dir_deg", "precip_mm_h", "humidity_pct"]

TRANSFORMS: dict[str, Callable[[pd.Series], pd.Series]] = {
    "identity": lambda s: s,
    "K_to_C": lambda s: s - 273.15,
    "F_to_C": lambda s: (s - 32) * 5 / 9,
    "kmh_to_ms": lambda s: s / 3.6,
    "mph_to_ms": lambda s: s * 0.44704,
    "knots_to_ms": lambda s: s * 0.514444,
    "m_to_mm": lambda s: s * 1000,
    "in_to_mm": lambda s: s * 25.4,
    "J_per_m2_hour_to_W": lambda s: s / 3600,
    "fraction_to_pct": lambda s: s * 100,
}


def rh_from_dewpoint(t_c: pd.Series, td_c: pd.Series) -> pd.Series:
    a, b = 17.625, 243.04
    return (100 * np.exp(a * td_c / (b + td_c)) / np.exp(a * t_c / (b + t_c))).clip(0, 100)


def wind_from_uv(u: pd.Series, v: pd.Series) -> tuple[pd.Series, pd.Series]:
    speed = np.hypot(u, v)
    direction = (270 - np.degrees(np.arctan2(v, u))) % 360  # meteorological "from" direction
    return speed, direction


def era5_to_canonical(df: pd.DataFrame) -> pd.DataFrame:
    """Map an ERA5 single-levels extract (CDS variable short names) to canonical units.

    Expects any of: t2m, skt, d2m (K); u10, v10 (m/s); tp (m per hour);
    ssrd (J/m^2 accumulated over the hour). Time column: valid_time or time.
    """
    tcol = "valid_time" if "valid_time" in df else "time"
    out = pd.DataFrame({"time_utc": pd.to_datetime(df[tcol], utc=True)})
    out["lat"] = df.get("latitude", df.get("lat"))
    out["lon"] = df.get("longitude", df.get("lon"))
    if "t2m" in df:
        out["air_temp_c"] = df["t2m"] - 273.15
    if "skt" in df:
        out["skin_temp_c"] = df["skt"] - 273.15
    if "d2m" in df and "t2m" in df:
        out["humidity_pct"] = rh_from_dewpoint(df["t2m"] - 273.15, df["d2m"] - 273.15)
    if "u10" in df and "v10" in df:
        out["wind_speed_ms"], out["wind_dir_deg"] = wind_from_uv(df["u10"], df["v10"])
    if "tp" in df:
        out["precip_mm_h"] = (df["tp"] * 1000).clip(lower=0)
    if "ssrd" in df:
        out["solar_wm2"] = (df["ssrd"] / 3600).clip(lower=0)
    for c in CANON:
        if c not in out:
            out[c] = np.nan
    return out


class WeatherAdapter:
    name: ClassVar[str] = "none"

    def __init__(self, settings: dict, ctx: AdapterContext):
        self.settings = settings
        self.ctx = ctx

    def license_tag(self) -> LicenseTag | None:
        return None

    def hourly(self, circuit_id: str, lat: float, lon: float, start: datetime, end: datetime) -> pd.DataFrame:
        return pd.DataFrame(columns=["time_utc", "lat", "lon", *CANON])

    def _finish(self, df: pd.DataFrame, lat: float, lon: float, start, end) -> pd.DataFrame:
        df = df.copy()
        df["time_utc"] = pd.to_datetime(df["time_utc"], utc=True)
        df["lat"] = df["lat"].fillna(lat) if "lat" in df else lat
        df["lon"] = df["lon"].fillna(lon) if "lon" in df else lon
        for c in CANON:
            if c not in df:
                df[c] = np.nan
            df[c] = pd.to_numeric(df[c], errors="coerce").astype(float)
        lo, hi = pd.Timestamp(start), pd.Timestamp(end)
        lo = lo.tz_localize("UTC") if lo.tzinfo is None else lo
        hi = hi.tz_localize("UTC") if hi.tzinfo is None else hi
        df = df[(df["time_utc"] >= lo) & (df["time_utc"] <= hi)]
        df = df.sort_values("time_utc").drop_duplicates("time_utc")
        tag = self.license_tag()
        return apply_tag(df[["time_utc", "lat", "lon", *CANON]].reset_index(drop=True), tag) if tag else df


class NoWeather(WeatherAdapter):
    name = "none"


class LocalWeatherAdapter(WeatherAdapter):
    """Reads ``<path>/<circuit_id>.{parquet,csv}`` or a gridded ``<path>/grid.parquet``."""

    name = "local"

    def license_tag(self) -> LicenseTag:
        s = self.settings
        return LicenseTag(
            source_name=s["source_name"],
            license_type=s["license_type"],
            commercial_allowed=bool(s["commercial_allowed"]),
            attribution_text=s["attribution_text"],
            license_url=s.get("license_url", ""),
            agreement_ref=s.get("agreement_ref", ""),
        )

    def _load(self, circuit_id: str, lat: float, lon: float) -> pd.DataFrame | None:
        root = self.ctx.config.resolve(self.settings.get("path", "weather"))
        for name in (f"{circuit_id}.parquet", f"{circuit_id}.csv", "grid.parquet", "grid.csv"):
            p = root / name
            if not p.exists():
                continue
            df = pd.read_parquet(p) if p.suffix == ".parquet" else pd.read_csv(p)
            if self.settings.get("format", "era5") == "era5":
                df = era5_to_canonical(df)
            if name.startswith("grid") and "lat" in df:
                # nearest grid point, max 0.5 degrees away
                pts = df[["lat", "lon"]].drop_duplicates()
                d = np.hypot(pts["lat"] - lat, (pts["lon"] - lon) * np.cos(np.radians(lat)))
                if d.min() > 0.5:
                    continue
                best = pts.iloc[int(np.argmin(d.to_numpy()))]
                df = df[(df["lat"] == best["lat"]) & (df["lon"] == best["lon"])]
            return df
        return None

    def hourly(self, circuit_id, lat, lon, start, end) -> pd.DataFrame:
        df = self._load(circuit_id, lat, lon)
        if df is None or df.empty:
            return super().hourly(circuit_id, lat, lon, start, end)
        return self._finish(df, lat, lon, start, end)


class HttpWeatherAdapter(WeatherAdapter):
    """Generic paid-API adapter. Example (pitwall.toml)::

        [weather]
        adapter = "http"
        [weather.http]
        source_name   = "MyWeatherCo Historical API"
        url_template  = "https://api.myweather.example/v2/history?lat={lat}&lon={lon}&start={start}&end={end}"
        api_key_env   = "PITWALL_WEATHER_API_KEY"
        api_key_param = "apikey"
        response_path = "data.hourly"
        layout        = "records"
        agreement_ref = "MWC-PRO-1234"
        attribution_text = "Weather data © MyWeatherCo, used under commercial licence."
        [weather.http.field_map]
        time_utc      = "timestamp"
        air_temp_c    = "temp"
        wind_speed_ms = "wind_kmh:kmh_to_ms"
    """

    name = "http"

    def license_tag(self) -> LicenseTag:
        s = self.settings
        return LicenseTag(
            source_name=s.get("source_name") or "HTTP weather provider",
            license_type=s.get("license_type", "proprietary-commercial"),
            commercial_allowed=bool(s.get("commercial_allowed", True)),
            attribution_text=s.get("attribution_text") or "Weather data from configured provider.",
            license_url=s.get("license_url", ""),
            agreement_ref=s.get("agreement_ref", ""),
        )

    def hourly(self, circuit_id, lat, lon, start, end) -> pd.DataFrame:
        s = self.settings
        tmpl = s.get("url_template") or ""
        if not tmpl:
            raise ValueError("weather.http.url_template is not configured")
        key = os.environ.get(s.get("api_key_env", "PITWALL_WEATHER_API_KEY"), "")
        if not key:
            raise PermissionError(
                f"weather.http needs an API key in ${s.get('api_key_env')}: keyless tiers are "
                "typically non-commercial, so pitwall-ingest refuses to call them"
            )
        url = tmpl.format(lat=f"{lat:.4f}", lon=f"{lon:.4f}", start=start.strftime("%Y-%m-%d"),
                          end=end.strftime("%Y-%m-%d"), circuit_id=circuit_id)
        assert_endpoint_allowed(url)
        params, headers = {}, {}
        if s.get("api_key_header"):
            headers[s["api_key_header"]] = key
        else:
            params[s.get("api_key_param", "apikey")] = key
        # The key is sent but never part of the cache key or the cached record.
        body = self._fetch(url, params, headers)
        node = body
        for part in filter(None, str(s.get("response_path", "")).split(".")):
            node = node[part]
        raw = pd.DataFrame(node) if s.get("layout", "columnar") == "columnar" else pd.DataFrame.from_records(node)
        return self._finish(self.map_fields(raw), lat, lon, start, end)

    def _fetch(self, url: str, params: dict, headers: dict):
        # Cache under the URL without the key.
        import httpx

        cache = self.ctx.cache
        path = cache._key(url, None)
        if path.exists():
            import json

            return json.loads(path.read_text())["body"]
        with httpx.Client(timeout=cache.timeout_s) as c:
            r = c.get(url, params=params, headers=headers)
            r.raise_for_status()
            body = r.json()
        from pitwall_ingest.cache import _now, atomic_write_json

        atomic_write_json(path, {"url": url, "fetched_at": _now(), "body": body})
        return body

    def map_fields(self, raw: pd.DataFrame) -> pd.DataFrame:
        fmap: dict = self.settings.get("field_map") or {}
        if "time_utc" not in fmap:
            raise ValueError("weather.http.field_map must map time_utc")
        out = pd.DataFrame()
        for canon, spec in fmap.items():
            src, _, fn = str(spec).partition(":")
            if src not in raw:
                continue
            col = raw[src]
            if canon == "time_utc":
                unit = self.settings.get("time_format", "iso")
                out[canon] = pd.to_datetime(col, unit="s", utc=True) if unit == "epoch" else pd.to_datetime(col, utc=True)
            else:
                out[canon] = TRANSFORMS[fn or "identity"](pd.to_numeric(col, errors="coerce"))
        return out


WEATHER_ADAPTERS: dict[str, type[WeatherAdapter]] = {
    "none": NoWeather,
    "local": LocalWeatherAdapter,
    "http": HttpWeatherAdapter,
}


def make_weather_adapter(cfg_weather: dict, ctx: AdapterContext) -> WeatherAdapter:
    kind = cfg_weather.get("adapter", "none")
    if kind not in WEATHER_ADAPTERS:
        raise ValueError(f"unknown weather adapter {kind!r}; choose from {sorted(WEATHER_ADAPTERS)}")
    return WEATHER_ADAPTERS[kind](cfg_weather.get(kind, {}), ctx)
