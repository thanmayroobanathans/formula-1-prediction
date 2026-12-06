"""Read-only views over the data directory, used by the admin dashboard."""

from __future__ import annotations

import json
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from pitwall_ingest.config import Config
from pitwall_ingest.endpoints import is_blocked
from pitwall_ingest.licensing import LicenseConsistencyError, LicenseTag
from pitwall_ingest.storage import ArtifactStore


def _age_h(iso: str | None) -> float | None:
    if not iso:
        return None
    t = datetime.fromisoformat(iso)
    return round((datetime.now(timezone.utc) - t).total_seconds() / 3600, 2)


def _sidecars(store: ArtifactStore, *parts: str) -> list[tuple[Path, dict]]:
    out = []
    for p in store.iter_tables(*parts, pattern="*.license.json"):
        try:
            out.append((p, json.loads(p.read_text())))
        except json.JSONDecodeError:
            continue
    return out


def freshness(cfg: Config) -> dict:
    store = ArtifactStore(cfg.data_dir)
    limits = cfg["dashboard"]["freshness_hours"]
    sources: dict[str, dict] = {}
    for p, meta in _sidecars(store, "raw"):
        src = p.relative_to(store.root / "raw").parts[0]
        s = sources.setdefault(src, {"source": src, "tables": 0, "rows": 0, "last_write": None,
                                     "partitions": set(), "license": meta["license"]})
        s["tables"] += 1
        s["rows"] += int(meta.get("rows", 0))
        part = p.parent.relative_to(store.root / "raw" / src)
        s["partitions"].add(str(part))
        if not s["last_write"] or meta["written_at"] > s["last_write"]:
            s["last_write"] = meta["written_at"]
    errors = defaultdict(list)
    last_sync: dict[str, str] = {}
    log_p = store.state_dir / "sync_log.jsonl"
    if log_p.exists():
        for line in log_p.read_text().splitlines()[-2000:]:
            ev = json.loads(line)
            if ev.get("kind") == "sync_error":
                errors[ev.get("source", "?")].append({"at": ev["at"], "error": ev.get("error", "")})
            if ev.get("kind") == "sync":
                last_sync[ev["source"]] = ev["at"]
    rows = []
    for src, s in sorted(sources.items()):
        age = _age_h(s["last_write"])
        parts = sorted(s.pop("partitions"))
        rows.append({
            **s,
            "partitions": len(parts),
            "latest_partition": parts[-1] if parts else None,
            "age_hours": age,
            "stale": age is not None and age > limits["raw"],
            "last_sync_event": last_sync.get(src),
            "recent_errors": errors.get(src, [])[-3:],
        })
    stages = {}
    for stage in ("clean", "export"):
        metas = _sidecars(store, stage)
        last = max((m["written_at"] for _, m in metas), default=None)
        age = _age_h(last)
        stages[stage] = {"files": len(metas), "last_write": last, "age_hours": age,
                         "stale": age is not None and age > limits[stage]}
    return {"sources": rows, "stages": stages, "data_dir": str(store.root),
            "now": datetime.now(timezone.utc).isoformat(timespec="seconds")}


def compliance(cfg: Config) -> dict:
    store = ArtifactStore(cfg.data_dir)
    per_source: dict[str, dict] = {}
    for p, meta in _sidecars(store, "raw"):
        src = p.relative_to(store.root / "raw").parts[0]
        lic = meta["license"]
        entry = per_source.setdefault(src, {"source": src, **lic, "valid": True, "problems": []})
        try:
            LicenseTag.from_dict(lic)
        except LicenseConsistencyError as e:
            entry["valid"] = False
            entry["problems"].append(str(e))

    exports = []
    for mode in ("commercial", "all"):
        for p, meta in _sidecars(store, "export", mode):
            nc_rows = sum(1 for t in meta.get("row_tags", []) if not t.get("commercial_allowed"))
            violation = mode == "commercial" and (nc_rows > 0 or not meta["license"]["commercial_allowed"])
            exports.append({
                "mode": mode, "file": str(p.relative_to(store.root)).replace(".license.json", ""),
                "rows": meta.get("rows"), "commercial_allowed": meta["license"]["commercial_allowed"],
                "noncommercial_tag_groups": nc_rows, "violation": violation,
                "sources": meta["license"]["source_name"],
            })

    config_warnings = []
    w = cfg["weather"]
    if w.get("adapter") == "http":
        url = w.get("http", {}).get("url_template", "")
        reason = is_blocked(url) if url else None
        if reason:
            config_warnings.append(f"weather.http.url_template is blocked: {reason}")
    jol = cfg["sources"]["jolpica"]
    if jol.get("enabled") and not jol.get("commercial_agreement_ref"):
        config_warnings.append("jolpica enabled without a commercial agreement: its data is CC BY-NC-SA 4.0 and "
                               "is excluded from --commercial-only outputs")
    if cfg["sources"]["fastf1"].get("enabled"):
        config_warnings.append("fastf1 enabled: F1 live-timing data is non-commercial and excluded from "
                               "--commercial-only outputs")
    pred = cfg["predictions"]
    if pred.get("sink") == "local" and not pred.get("local_dir"):
        config_warnings.append("predictions.local_dir is empty")

    sources = sorted(per_source.values(), key=lambda s: s["source"])
    status = "ok"
    if any(e["violation"] for e in exports) or any(not s["valid"] for s in sources):
        status = "violation"
    elif config_warnings:
        status = "warning"
    return {"status": status, "sources": sources, "exports": exports, "config_warnings": config_warnings}


def diagnostics_index(cfg: Config, mode: str = "all") -> list[dict]:
    store = ArtifactStore(cfg.data_dir)
    base = store.root / "clean" / mode
    out = []
    if not base.exists():
        return out
    for p in sorted(base.rglob("diagnostics.json")):
        d = json.loads(p.read_text())
        counts = d.get("counts", {})
        total = d.get("laps_total", 0)
        out.append({
            "season": d["season"], "round": d["round"], "session": d["session"],
            "laps_total": total, "clean": counts.get("clean", 0),
            "clean_pct": round(100 * counts.get("clean", 0) / total, 1) if total else 0.0,
            "lap_source": d.get("sources", {}).get("laps"), "weather_coverage": d.get("weather_coverage", 0.0),
            "skipped_sources": len(d.get("skipped_sources", [])),
        })
    return out


def diagnostics_detail(cfg: Config, season: int, rnd: int, session: str = "R", mode: str = "all") -> dict:
    store = ArtifactStore(cfg.data_dir)
    p = store.clean_dir(mode, season, rnd, session) / "diagnostics.json"
    if not p.exists():
        raise FileNotFoundError(str(p))
    d = json.loads(p.read_text())
    lp = p.parent / "laps_clean.parquet"
    if lp.exists():
        laps = pd.read_parquet(lp, columns=["driver", "lap_number", "lap_time_s", "normalized_s", "is_clean",
                                            "exclusion_reason", "stint_id", "compound"])
        d["lap_trace"] = json.loads(laps.to_json(orient="records"))
    return d
