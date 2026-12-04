"""PARKED commercial-publishing safety gate. Standard library only.

The open-source preview does not use this: it reads static files. It is kept so that, if commercial
publishing is ever approved, the licence gate already exists and fails closed. No database schema
or payment code ships in this repo; the target tables must be created by whoever takes that step.

    python -m pitwall.predict.fan_publish --export export [--dry-run]

Environment: SUPABASE_URL, SUPABASE_SERVICE_KEY (never the anon key), PITWALL_LICENCE_CLEARED.

Two gates, both fail-closed:

1. LICENCE. Every snapshot lists the data sources behind it. A source that forbids commercial
   use (OpenF1 CC BY-NC-SA, Open-Meteo free tier) blocks publishing until its id is listed in
   PITWALL_LICENCE_CLEARED, which you set only after obtaining a commercial licence or written
   permission. One uncleared source anywhere and NOTHING is published.
2. GATED DATA. The paid payload goes to the ``snapshot_paid`` table (row level security) and
   is never written to git: ``export/`` is git-ignored.
"""
from __future__ import annotations

import argparse
import json
import os
import urllib.request
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import Any

Post = Callable[[str, Mapping[str, str], list[dict[str, Any]]], None]
SESSIONS = ("pre", "practice", "quali", "race")


class PublishBlocked(RuntimeError):
    """Publishing refused (uncleared data licence). Nothing was sent."""


def uncleared(payloads: Sequence[Mapping[str, Any]], cleared: set[str]) -> list[str]:
    """Non-commercial sources used by any payload that are not in ``cleared``."""
    need: set[str] = set()
    for p in payloads:
        need |= set((p.get("licence") or {}).get("noncommercial_sources", []))
    return sorted(need - cleared)


def collect(export: Path) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
    """(gps, free rows, paid rows) from an export folder."""
    gps: list[dict[str, Any]] = []
    free: list[dict[str, Any]] = []
    paid: list[dict[str, Any]] = []
    index = json.loads((export / "index.json").read_text(encoding="utf-8"))
    for g in index["gps"]:
        folder = export / g["gp_id"]
        gps.append({"id": g["gp_id"], "season": g["season"], "round": g["round"],
                    "name": g["name"], "circuit": None, "race_date": g["race_date"]})
        for s in SESSIONS:
            for kind, bucket in (("free", free), ("paid", paid)):
                path = folder / f"{s}.{kind}.json"
                if path.exists():
                    payload = json.loads(path.read_text(encoding="utf-8"))
                    if kind == "paid" and payload.get("kind") != "paid":
                        raise ValueError(f"{path} is not a paid payload")
                    if kind == "free" and "drivers" in payload:
                        raise ValueError(f"{path}: a free payload must not carry the driver matrix")
                    bucket.append({"gp_id": g["gp_id"], "session": s,
                                   "revision": payload.get("revision", 1), "payload": payload})
                    if payload.get("gp", {}).get("circuit"):
                        gps[-1]["circuit"] = payload["gp"]["circuit"]
    return gps, free, paid


def fetch_schedule(season: int) -> dict[str, str]:
    """gp_id -> race start (ISO, UTC) from Jolpica."""
    url = f"https://api.jolpi.ca/ergast/f1/{season}/races/?format=json"
    req = urllib.request.Request(url, headers={"User-Agent": "pitwall-f1 publisher"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        races = json.loads(resp.read().decode())["MRData"]["RaceTable"]["Races"]
    return {f"{season}-{int(r['round'])}": f"{r['date']}T{(r.get('time') or '13:00:00Z').replace('Z', '+00:00')}"
            for r in races}


def fetch_schedule_f1db(season: int) -> dict[str, str]:
    """gp_id -> race start (ISO, UTC) from f1db (CC BY 4.0): the licence-clean timetable."""
    from ..sources.f1db_results import F1dbResults
    out = {}
    for r in F1dbResults().get_schedule(season):
        time = str(r.get("Time") or "13:00:00Z").replace("Z", "")
        if len(time) == 5:
            time += ":00"
        out[f"{season}-{int(r['Round'])}"] = f"{r['Date']}T{time}+00:00"
    return out


def http_post(url: str, headers: Mapping[str, str], rows: list[dict[str, Any]]) -> None:
    req = urllib.request.Request(url, data=json.dumps(rows).encode("utf-8"), method="POST",
                                 headers=dict(headers))
    with urllib.request.urlopen(req, timeout=60) as resp:
        if resp.status >= 300:
            raise RuntimeError(f"{url}: HTTP {resp.status}")


def publish(export: Path, supabase_url: str, service_key: str, cleared: set[str],
            schedule: Mapping[str, str] | None = None, post: Post = http_post,
            dry_run: bool = False) -> dict[str, Any]:
    gps, free, paid = collect(export)
    blockers = uncleared([r["payload"] for r in (*free, *paid)], cleared)
    if blockers:
        raise PublishBlocked(
            "Not published: data licence not cleared for commercial use: " + ", ".join(blockers)
            + ". Obtain a commercial licence or written permission, then set "
              "PITWALL_LICENCE_CLEARED=" + ",".join(sorted(cleared | set(blockers))) + ".")
    for g in gps:
        start = (schedule or {}).get(g["id"])
        if not start:
            raise ValueError(f"No race start time for {g['id']}: pass the Jolpica schedule.")
        g["race_start"] = start
    summary = {"gps": len(gps), "free": len(free), "paid": len(paid), "dry_run": dry_run}
    if dry_run:
        return summary
    base = supabase_url.rstrip("/") + "/rest/v1"
    headers = {"apikey": service_key, "Authorization": f"Bearer {service_key}",
               "Content-Type": "application/json",
               "Prefer": "resolution=merge-duplicates,return=minimal"}
    post(f"{base}/gps?on_conflict=id", headers, gps)                       # parents first
    if free:
        post(f"{base}/snapshot_free?on_conflict=gp_id,session", headers, free)
    if paid:
        post(f"{base}/snapshot_paid?on_conflict=gp_id,session", headers, paid)
    return summary


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="fan_publish")
    parser.add_argument("--export", type=Path, default=Path("export"))
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--clean", action="store_true",
                        help="take the race timetable from f1db instead of Jolpica")
    args = parser.parse_args(argv)
    cleared = {s.strip() for s in os.environ.get("PITWALL_LICENCE_CLEARED", "").split(",") if s.strip()}
    url, key = os.environ.get("SUPABASE_URL", ""), os.environ.get("SUPABASE_SERVICE_KEY", "")
    if not args.dry_run and not (url and key):
        print("SUPABASE_URL and SUPABASE_SERVICE_KEY are required.")
        return 2
    index = json.loads((args.export / "index.json").read_text(encoding="utf-8"))
    schedule: dict[str, str] = {}
    for season in sorted({g["season"] for g in index["gps"]}):
        schedule.update(fetch_schedule_f1db(season) if args.clean else fetch_schedule(season))
    try:
        print(publish(args.export, url, key, cleared, schedule, dry_run=args.dry_run))
    except PublishBlocked as exc:
        print(f"BLOCKED: {exc}")
        return 3
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
