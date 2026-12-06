"""Orchestration behind the CLI: ``sync``, ``clean`` and ``export``.

All three are idempotent:

* ``sync`` only rewrites a raw table when its content hash changes (HTTP
  responses for finished sessions are cached forever), so repeated runs
  leave files and mtimes untouched.
* ``clean`` and ``export`` record a fingerprint of their inputs + config +
  code version in ``state/manifest.json`` and skip work when it matches.
"""

from __future__ import annotations

import hashlib
import io
import json
import logging
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pandas as pd

from pitwall_ingest import __version__
from pitwall_ingest.adapters import (
    REGISTRY,
    AdapterContext,
    SyncRequest,
    load_plugins,
    make_weather_adapter,
)
from pitwall_ingest.cache import HttpCache, Manifest, atomic_write_json, file_lock, fingerprint, sha256_file
from pitwall_ingest.config import Config
from pitwall_ingest.licensing import LicenseGate, LicenseTag, LicenseViolation
from pitwall_ingest.pipeline import (
    CleaningConfig,
    FuelModel,
    build_kalman_obs,
    build_pl_table,
    exclusion_counts,
    pl_rankings,
    process_laps,
    stint_summary,
)
from pitwall_ingest.schemas import (
    KALMAN_OBS,
    LAPS_CLEAN,
    LAPS_RAW,
    PIT_STOPS,
    PL_RACES,
    RACES,
    RESULTS,
    WEATHER_HOURLY,
    conform,
    validate,
)
from pitwall_ingest.storage import ArtifactStore

log = logging.getLogger("pitwall_ingest")

TABLE_SCHEMAS = {
    "laps": LAPS_RAW,
    "races": RACES,
    "results": RESULTS,
    "pit_stops": PIT_STOPS,
    "weather_hourly": WEATHER_HOURLY,
}

#: lap source preference when several are synced for the same session
TIMING_PRIORITY = ("licensed_timing", "fastf1", "jolpica", "synthetic")
REFERENCE_PRIORITY = ("f1db", "licensed_timing", "jolpica", "fastf1", "synthetic")


@dataclass
class Runtime:
    config: Config
    store: ArtifactStore
    cache: HttpCache
    manifest: Manifest

    @classmethod
    def create(cls, config: Config) -> "Runtime":
        store = ArtifactStore(config.data_dir)
        cache = HttpCache(config.cache_dir / "http")
        manifest = Manifest(store.state_dir / "manifest.json")
        load_plugins()
        return cls(config, store, cache, manifest)

    @property
    def ctx(self) -> AdapterContext:
        return AdapterContext(self.config, self.cache)

    def log_event(self, **event) -> None:
        p = self.store.state_dir / "sync_log.jsonl"
        p.parent.mkdir(parents=True, exist_ok=True)
        event["at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
        with open(p, "a") as f:
            f.write(json.dumps(event, default=str) + "\n")


def _frame_hash(df: pd.DataFrame) -> str:
    buf = io.BytesIO()
    df.reset_index(drop=True).to_parquet(buf, index=False)
    return hashlib.sha256(buf.getvalue()).hexdigest()


# ---------------------------------------------------------------------------
# sync
# ---------------------------------------------------------------------------

@dataclass
class SyncReport:
    written: list[str] = field(default_factory=list)
    unchanged: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {"written": len(self.written), "unchanged": len(self.unchanged), "errors": self.errors}


def enabled_sources(cfg: Config, only: list[str] | None = None) -> list[str]:
    names = [n for n, s in cfg["sources"].items() if s.get("enabled")]
    if only:
        unknown = set(only) - set(cfg["sources"]) - set(REGISTRY)
        if unknown:
            raise ValueError(f"unknown sources: {sorted(unknown)}")
        names = list(only)
    return [n for n in names if n in REGISTRY]


def sync(rt: Runtime, season: int, rounds: list[int] | None = None, sources: list[str] | None = None,
         sessions: tuple[str, ...] = ("R",), refresh: bool = False) -> SyncReport:
    report = SyncReport()
    req = SyncRequest(season, tuple(rounds) if rounds else None, sessions)
    if refresh:
        rt.cache.default_ttl_s = 0
    with file_lock(rt.store.state_dir / "sync.lock"):
        for name in enabled_sources(rt.config, sources):
            adapter = REGISTRY[name](rt.config["sources"].get(name, {}), rt.ctx)
            try:
                for res in adapter.fetch(req):
                    _store_partition(rt, name, res, report)
            except Exception as e:  # keep other sources going; surface in report + dashboard
                log.error("sync %s failed: %s", name, e, exc_info=log.isEnabledFor(logging.DEBUG))
                report.errors.append(f"{name}: {e}")
                rt.log_event(kind="sync_error", source=name, season=season, error=str(e))
        _sync_weather(rt, season, rounds, report)
    return report


def _store_partition(rt: Runtime, source: str, res, report: SyncReport) -> None:
    d = rt.store.raw_dir(source, res.season, res.round, res.session)
    for table, df in res.tables.items():
        schema = TABLE_SCHEMAS.get(table)
        if schema is not None:
            df = conform(df, schema)
            validate(df, schema)
        path = d / f"{table}.parquet"
        step = f"raw:{path.relative_to(rt.store.root)}"
        h = _frame_hash(df)
        if rt.manifest.is_current(step, h, [path]):
            report.unchanged.append(str(path))
            continue
        rt.store.write_table(df, path, extra_meta={"source": source, "table": table})
        rt.manifest.record(step, h, [path], source=source, rows=len(df))
        report.written.append(str(path))
        rt.log_event(kind="sync", source=source, table=table, season=res.season,
                     round=res.round, session=res.session, rows=len(df))


def _sync_weather(rt: Runtime, season: int, rounds: list[int] | None, report: SyncReport) -> None:
    wcfg = rt.config["weather"]
    if wcfg.get("adapter", "none") == "none":
        return
    wa = make_weather_adapter(wcfg, rt.ctx)
    races = _collect_races(rt, season)
    for _, r in races.iterrows():
        if rounds and int(r["round"]) not in rounds:
            continue
        if pd.isna(r["race_start_utc"]) or pd.isna(r["circuit_lat"]):
            continue
        start = pd.Timestamp(r["race_start_utc"]).to_pydatetime() - timedelta(hours=3)
        end = start + timedelta(hours=8)
        if wcfg.get("adapter") == "http" and end > datetime.now(timezone.utc):
            continue  # not happened yet; forecasts belong to the prediction side, not history
        try:
            wx = wa.hourly(str(r["circuit_id"]), float(r["circuit_lat"]), float(r["circuit_lon"]), start, end)
        except Exception as e:
            report.errors.append(f"weather r{int(r['round'])}: {e}")
            rt.log_event(kind="sync_error", source="weather", season=season, round=int(r["round"]), error=str(e))
            continue
        if wx is None or wx.empty:
            continue
        from pitwall_ingest.adapters.base import FetchResult

        _store_partition(rt, "weather", FetchResult(season, int(r["round"]), "R", {"weather_hourly": wx}), report)


def _collect_races(rt: Runtime, season: int) -> pd.DataFrame:
    frames = []
    for src in REFERENCE_PRIORITY:
        for p in rt.store.iter_tables("raw", src, str(season), pattern="races.parquet"):
            frames.append(pd.read_parquet(p))
    if not frames:
        return pd.DataFrame(columns=RACES.names)
    df = pd.concat(frames, ignore_index=True)
    return df.drop_duplicates(["season", "round"], keep="first")


# ---------------------------------------------------------------------------
# clean
# ---------------------------------------------------------------------------

def _mode(commercial_only: bool) -> str:
    return "commercial" if commercial_only else "all"


def _partitions(rt: Runtime, season: int | None) -> list[tuple[int, int, str]]:
    seen = set()
    for p in rt.store.iter_tables("raw", pattern="*.parquet"):
        rel = p.relative_to(rt.store.root / "raw").parts  # source, season, rNN_S, file
        if len(rel) != 4:
            continue
        s = int(rel[1])
        rnd, sess = rel[2][1:].split("_", 1)
        if season is None or s == season:
            seen.add((s, int(rnd), sess))
    return sorted(seen)


def _pick(rt: Runtime, gate: LicenseGate, priority: tuple[str, ...], season: int, rnd: int,
          sess: str, table: str, skipped: list[dict]) -> tuple[pd.DataFrame | None, LicenseTag | None, str | None]:
    names = list(priority) + sorted(set(REGISTRY) - set(priority)) + ["weather"]
    for src in names:
        p = rt.store.raw_dir(src, season, rnd, sess) / f"{table}.parquet"
        if not p.exists():
            continue
        meta = rt.store.read_meta(p)
        tag = LicenseTag.from_dict(meta["license"])
        if not gate.allows(tag):
            skipped.append({"table": table, "source": tag.source_name, "license": tag.license_type,
                            "reason": "not licensed for commercial use"})
            continue
        df = pd.read_parquet(p)
        df, _ = gate.enforce(df, table=str(p))  # row-level double check
        return df, tag, src
    return None, None, None


def clean(rt: Runtime, season: int | None = None, commercial_only: bool = False, force: bool = False) -> dict:
    mode = _mode(commercial_only)
    gate = LicenseGate(commercial_only=commercial_only, mode="raise")
    c = rt.config["cleaning"]
    ccfg = CleaningConfig.from_dict(c)
    fuel = FuelModel(start_kg=float(c["fuel_start_kg"]), effect_s_per_kg=float(c["fuel_effect_s_per_kg"]))
    summary = {"mode": mode, "partitions": [], "skipped": 0}
    for season_, rnd, sess in _partitions(rt, season):
        if sess != "R" and not any(
            (rt.store.raw_dir(s, season_, rnd, sess) / "laps.parquet").exists() for s in REGISTRY
        ):
            continue
        inputs = sorted(
            str(p) for src in [*REGISTRY, "weather"]
            for p in rt.store.raw_dir(src, season_, rnd, sess).glob("*.parquet")
        )
        fp = fingerprint({
            "inputs": {i: sha256_file(Path(i)) for i in inputs},
            "cleaning": c,
            "weather": {k: rt.config["weather"].get(k) for k in ("max_gap_hours",)},
            "mode": mode,
            "code": __version__,
        })
        out_dir = rt.store.clean_dir(mode, season_, rnd, sess)
        step = f"clean:{mode}:{season_}:{rnd}:{sess}"
        if not force and rt.manifest.is_current(step, fp):
            summary["skipped"] += 1
            continue
        diag = _clean_partition(rt, gate, ccfg, fuel, season_, rnd, sess, out_dir)
        written = [p for p in out_dir.glob("*") if p.is_file()]
        rt.manifest.record(step, fp, written)
        summary["partitions"].append({"season": season_, "round": rnd, "session": sess, **diag["counts"]})
        rt.log_event(kind="clean", mode=mode, season=season_, round=rnd, session=sess,
                     clean_laps=diag["counts"].get("clean", 0))
    return summary


def _clean_partition(rt, gate, ccfg, fuel, season, rnd, sess, out_dir: Path) -> dict:
    skipped: list[dict] = []
    laps, lap_tag, lap_src = _pick(rt, gate, TIMING_PRIORITY, season, rnd, sess, "laps", skipped)
    races, _, _ = _pick(rt, gate, REFERENCE_PRIORITY, season, rnd, "R", "races", skipped)
    results, _, res_src = _pick(rt, gate, REFERENCE_PRIORITY, season, rnd, "R", "results", skipped)
    weather, wtag, wx_src = _pick(rt, gate, ("weather", *TIMING_PRIORITY), season, rnd, "R", "weather_hourly", skipped)

    race_start = None
    total = {}
    if races is not None and len(races):
        race_start = races["race_start_utc"].iloc[0]
        if pd.notna(races["scheduled_laps"].iloc[0]):
            total[(season, rnd, "R")] = float(races["scheduled_laps"].iloc[0])

    out_dir.mkdir(parents=True, exist_ok=True)
    diag: dict = {
        "season": season, "round": rnd, "session": sess, "mode": "commercial" if gate.commercial_only else "all",
        "sources": {"laps": lap_src, "results": res_src, "weather": wx_src},
        "skipped_sources": skipped,
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    if laps is not None and len(laps):
        df, deg = process_laps(
            conform(laps, LAPS_RAW), cleaning=ccfg, fuel=fuel, total_laps=total,
            weather=weather, weather_tag=wtag, race_start=race_start,
            max_gap_hours=float(rt.config["weather"].get("max_gap_hours", 1.5)),
            solar_coeff=float(rt.config["cleaning"].get("track_temp_solar_coeff", 0.025)),
        )
        df = conform(df, LAPS_CLEAN)
        validate(df, LAPS_CLEAN)
        gate.enforce(df, table="laps_clean")
        rt.store.write_table(df, out_dir / "laps_clean.parquet")
        if len(deg):
            deg_t = deg.assign(source_name=lap_tag.source_name, license_type=lap_tag.license_type,
                               commercial_allowed=lap_tag.commercial_allowed, attribution_text=lap_tag.attribution_text)
            rt.store.write_table(deg_t, out_dir / "degradation.parquet")
        counts = exclusion_counts(df)
        per_driver = (
            df.groupby("driver").agg(laps=("lap_number", "size"), clean=("is_clean", "sum"))
            .assign(clean_pct=lambda x: (100 * x["clean"] / x["laps"]).round(1))
            .reset_index().to_dict(orient="records")
        )
        diag.update({
            "counts": counts,
            "laps_total": int(len(df)),
            "per_driver": per_driver,
            "degradation": deg.to_dict(orient="records"),
            "stints": stint_summary(df)[["driver", "stint_id", "compound", "start_lap", "end_lap", "laps", "clean_laps"]]
            .to_dict(orient="records"),
            "weather_coverage": float(df["air_temp_c"].notna().mean()) if len(df) else 0.0,
        })
    else:
        diag.update({"counts": {}, "laps_total": 0, "per_driver": [], "degradation": [], "stints": [],
                     "weather_coverage": 0.0,
                     "note": "no lap-level timing available for this mode" if skipped else "no lap data synced"})
    if results is not None and len(results):
        rt.store.write_table(results, out_dir / "results.parquet")
    if races is not None and len(races):
        rt.store.write_table(races, out_dir / "races.parquet")
    atomic_write_json(out_dir / "diagnostics.json", json.loads(json.dumps(diag, default=_json_default)))
    return diag


def _json_default(o):
    if isinstance(o, (pd.Timestamp, datetime)):
        return o.isoformat()
    try:
        import numpy as np

        if isinstance(o, np.generic):
            return o.item()
    except Exception:  # pragma: no cover
        pass
    if o is pd.NA or o is pd.NaT:
        return None
    return str(o)


# ---------------------------------------------------------------------------
# export
# ---------------------------------------------------------------------------

def export(rt: Runtime, commercial_only: bool = False, fmt: str = "both", out: Path | None = None,
           force: bool = False) -> dict:
    mode = _mode(commercial_only)
    base = rt.store.root / "clean" / mode
    if not base.exists():
        raise FileNotFoundError(
            f"no cleaned data for mode '{mode}'. Run: pitwall-ingest clean"
            + (" --commercial-only" if commercial_only else "")
        )
    lap_files = sorted(base.rglob("laps_clean.parquet"))
    res_files = sorted(base.rglob("results.parquet"))
    out_dir = Path(out) if out else rt.store.export_dir(mode)
    fp = fingerprint({"inputs": {str(p): sha256_file(p) for p in [*lap_files, *res_files]}, "fmt": fmt,
                      "code": __version__})
    step = f"export:{mode}:{out_dir}"
    if not force and rt.manifest.is_current(step, fp):
        return {"mode": mode, "skipped": True, "out": str(out_dir)}

    laps = pd.concat([pd.read_parquet(p) for p in lap_files], ignore_index=True) if lap_files else pd.DataFrame(columns=LAPS_CLEAN.names)
    results = pd.concat([pd.read_parquet(p) for p in res_files], ignore_index=True) if res_files else pd.DataFrame(columns=RESULTS.names)

    gate = LicenseGate(commercial_only=commercial_only, mode="raise")
    kalman = build_kalman_obs(laps)
    pl = build_pl_table(laps, results)
    for name, df, schema in (("kalman_observations", kalman, KALMAN_OBS), ("plackett_luce_races", pl, PL_RACES)):
        validate(df, schema)
        if len(df):
            gate.enforce(df, table=name)

    written: list[Path] = []
    for name, df in (("kalman_observations", kalman), ("plackett_luce_races", pl)):
        if df.empty:
            continue
        if fmt in ("parquet", "both"):
            written.append(rt.store.write_table(df, out_dir / f"{name}.parquet"))
        if fmt in ("json", "both"):
            written.append(rt.store.write_table(df, out_dir / f"{name}.json", fmt="json"))
    if len(pl):
        rk = out_dir / "plackett_luce_rankings.json"
        atomic_write_json(rk, {"mode": mode, "races": pl_rankings(pl)})
        written.append(rk)
    attr = _attribution_md(pd.concat([kalman, pl], ignore_index=True), mode)
    (out_dir / "ATTRIBUTION.md").write_text(attr)
    written.append(out_dir / "ATTRIBUTION.md")
    rt.manifest.record(step, fp, written)
    rt.log_event(kind="export", mode=mode, kalman_rows=len(kalman), pl_rows=len(pl))
    return {"mode": mode, "skipped": False, "out": str(out_dir), "kalman_rows": len(kalman),
            "pl_rows": len(pl), "files": [str(p) for p in written]}


def _attribution_md(df: pd.DataFrame, mode: str) -> str:
    lines = [f"# Data attribution ({mode} export)", "",
             "Generated by pitwall-ingest. Redistribute these notices with any product built on this data.", ""]
    seen = set()
    if len(df):
        for txt in df["attribution_text"].dropna().unique():
            for part in str(txt).split(" | "):
                if part not in seen:
                    seen.add(part)
                    lines.append(f"- {part}")
    return "\n".join(lines) + "\n"


def verify(path: Path, commercial_only: bool = True) -> dict:
    from pitwall_ingest.gate import load_artifact

    try:
        df = load_artifact(path, commercial_only=commercial_only)
        return {"ok": True, "rows": len(df), "path": str(path)}
    except LicenseViolation as e:
        return {"ok": False, "error": str(e), "path": str(path)}
