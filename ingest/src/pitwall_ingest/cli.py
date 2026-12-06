"""Command-line interface.

    pitwall-ingest sources                         list adapters and their licences
    pitwall-ingest sync --season 2025 [--rounds 1 2] [--sources f1db jolpica] [--refresh]
    pitwall-ingest clean [--season 2025] [--commercial-only] [--force]
    pitwall-ingest export [--commercial-only] [--format parquet|json|both] [--out DIR]
    pitwall-ingest verify FILE [--allow-noncommercial]
    pitwall-ingest serve [--host 127.0.0.1] [--port 8077]
    pitwall-ingest predict commit FILE.json        store privately, publish hash
    pitwall-ingest predict reveal                  publish predictions past their embargo
    pitwall-ingest demo                            synthetic end-to-end run (offline)

Every data command is idempotent: re-running with unchanged inputs does nothing.
"""

from __future__ import annotations

import argparse
import json
import logging
import os
import sys
from pathlib import Path

from pitwall_ingest import __version__
from pitwall_ingest.config import Config


def _print(obj) -> None:
    print(json.dumps(obj, indent=2, default=str))


def _cfg(args) -> Config:
    overrides = {}
    if getattr(args, "data_dir", None):
        overrides["data_dir"] = str(Path(args.data_dir).resolve())
    return Config.load(args.config, overrides or None)


def cmd_sources(args) -> int:
    from pitwall_ingest.adapters import REGISTRY, AdapterContext, load_plugins
    from pitwall_ingest.cache import HttpCache

    cfg = _cfg(args)
    load_plugins()
    ctx = AdapterContext(cfg, HttpCache(cfg.cache_dir / "http"))
    rows = []
    for name, cls in sorted(REGISTRY.items()):
        settings = cfg["sources"].get(name, {})
        try:
            tag = cls(settings, ctx).license_tag().to_dict()
        except Exception as e:  # e.g. licensed feed without license.json
            tag = {"error": str(e)}
        rows.append({"name": name, "kind": cls.kind, "enabled": bool(settings.get("enabled")), "license": tag})
    rows.append({"name": "weather", "kind": "weather", "adapter": cfg["weather"].get("adapter")})
    _print(rows)
    return 0


def cmd_sync(args) -> int:
    from pitwall_ingest.runner import Runtime, sync

    rt = Runtime.create(_cfg(args))
    rep = sync(rt, args.season, args.rounds, args.sources, tuple(args.sessions), refresh=args.refresh)
    _print(rep.to_dict())
    return 1 if rep.errors and not (rep.written or rep.unchanged) else 0


def cmd_clean(args) -> int:
    from pitwall_ingest.runner import Runtime, clean

    rt = Runtime.create(_cfg(args))
    _print(clean(rt, args.season, commercial_only=args.commercial_only, force=args.force))
    return 0


def cmd_export(args) -> int:
    from pitwall_ingest.runner import Runtime, export

    rt = Runtime.create(_cfg(args))
    _print(export(rt, commercial_only=args.commercial_only, fmt=args.format,
                  out=Path(args.out) if args.out else None, force=args.force))
    return 0


def cmd_verify(args) -> int:
    from pitwall_ingest.runner import verify

    res = verify(Path(args.file), commercial_only=not args.allow_noncommercial)
    _print(res)
    return 0 if res["ok"] else 2


def cmd_serve(args) -> int:
    import uvicorn

    from pitwall_ingest.api import create_app

    if not os.environ.get("PITWALL_ADMIN_TOKEN") and args.host not in ("127.0.0.1", "localhost", "::1"):
        print("refusing to bind a non-local host without PITWALL_ADMIN_TOKEN set", file=sys.stderr)
        return 2
    uvicorn.run(create_app(_cfg(args)), host=args.host, port=args.port, log_level="info")
    return 0


def _vault(cfg: Config):
    from pitwall_ingest.predictions import PredictionVault, make_sink

    p = cfg["predictions"]
    public = cfg.resolve(p["public_history_dir"])
    return PredictionVault(make_sink(p, public), public, float(p["embargo_hours"]))


def cmd_predict(args) -> int:
    cfg = _cfg(args)
    vault = _vault(cfg)
    if args.action == "commit":
        pred = json.loads(Path(args.file).read_text())
        rec = vault.commit(pred)
        _print(rec)
        if args.delete_source:
            Path(args.file).unlink()
        return 0
    revealed = vault.reveal_due()
    _print({"revealed": revealed})
    return 0


def cmd_demo(args) -> int:
    from pitwall_ingest.runner import Runtime, clean, export, sync

    from pitwall_ingest.synthetic import SyntheticRace, generate

    data = Path(args.data_dir or "demo-data").resolve()
    # A deliberately NON-commercial weather file, to show the licence gate at work:
    # "all" outputs use it (and become non-commercial), "--commercial-only" skips it.
    wdir = data / "demo-weather"
    wdir.mkdir(parents=True, exist_ok=True)
    frames = [generate(SyntheticRace(season=2099, round=r, start_utc=f"2099-03-{7 + r * 7:02d}T15:00:00Z"))["weather"]
              for r in (1, 2, 3)]
    import pandas as pd

    wx = pd.concat(frames, ignore_index=True)
    wx["air_temp_c"] += 1.5  # different station, slightly warmer
    wx.to_csv(wdir / "synthetic-park.csv", index=False)
    cfg = Config.load(args.config, {
        "data_dir": str(data),
        "sources": {"f1db": {"enabled": False}, "synthetic": {"enabled": True}},
        "weather": {"adapter": "local", "local": {
            "path": str(wdir), "format": "canonical", "source_name": "Demo club weather station",
            "license_type": "CC-BY-NC-4.0", "commercial_allowed": False,
            "attribution_text": "Demo weather station data, CC BY-NC 4.0 (illustrative).", "license_url": ""}},
    })
    rt = Runtime.create(cfg)
    out = {"sync": sync(rt, 2099, [1, 2, 3]).to_dict()}
    out["clean_all"] = clean(rt)["partitions"].__len__()
    out["clean_commercial"] = clean(rt, commercial_only=True)["partitions"].__len__()
    out["export_all"] = export(rt)
    out["export_commercial"] = export(rt, commercial_only=True)
    out["next"] = f"pitwall-ingest serve --data-dir {data}"
    _print(out)
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="pitwall-ingest", description="License-tagged F1 data ingestion")
    p.add_argument("--version", action="version", version=__version__)
    p.add_argument("-c", "--config", default=None, help="path to pitwall.toml (default ./pitwall.toml or $PITWALL_CONFIG)")
    p.add_argument("--data-dir", default=None, help="override data_dir")
    p.add_argument("-v", "--verbose", action="store_true")
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("sources", help="list adapters and licences")
    s.set_defaults(fn=cmd_sources)

    s = sub.add_parser("sync", help="fetch raw data from enabled sources")
    s.add_argument("--season", type=int, required=True)
    s.add_argument("--rounds", type=int, nargs="*")
    s.add_argument("--sources", nargs="*", help="limit to these adapters")
    s.add_argument("--sessions", nargs="*", default=["R"])
    s.add_argument("--refresh", action="store_true", help="ignore HTTP cache")
    s.set_defaults(fn=cmd_sync)

    s = sub.add_parser("clean", help="stint segmentation, filtering, normalisation, weather alignment")
    s.add_argument("--season", type=int)
    s.add_argument("--commercial-only", action="store_true", help="use only commercially licensed inputs")
    s.add_argument("--force", action="store_true")
    s.set_defaults(fn=cmd_clean)

    s = sub.add_parser("export", help="write Kalman / Plackett-Luce feature tables")
    s.add_argument("--commercial-only", action="store_true")
    s.add_argument("--format", choices=["parquet", "json", "both"], default="both")
    s.add_argument("--out")
    s.add_argument("--force", action="store_true")
    s.set_defaults(fn=cmd_export)

    s = sub.add_parser("verify", help="licence-check an artifact (exit 2 on violation)")
    s.add_argument("file")
    s.add_argument("--allow-noncommercial", action="store_true")
    s.set_defaults(fn=cmd_verify)

    s = sub.add_parser("serve", help="admin dashboard")
    s.add_argument("--host", default="127.0.0.1")
    s.add_argument("--port", type=int, default=8077)
    s.set_defaults(fn=cmd_serve)

    s = sub.add_parser("predict", help="commit-reveal for paid predictions")
    s.add_argument("action", choices=["commit", "reveal"])
    s.add_argument("file", nargs="?")
    s.add_argument("--delete-source", action="store_true", help="remove the input file after committing")
    s.set_defaults(fn=cmd_predict)

    s = sub.add_parser("demo", help="offline synthetic end-to-end run")
    s.set_defaults(fn=cmd_demo)
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    logging.basicConfig(level=logging.DEBUG if args.verbose else logging.WARNING, format="%(levelname)s %(message)s")
    if args.cmd == "predict" and args.action == "commit" and not args.file:
        print("predict commit needs a FILE", file=sys.stderr)
        return 2
    return int(args.fn(args) or 0)


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
