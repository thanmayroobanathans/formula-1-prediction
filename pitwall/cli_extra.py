"""Commands for Phases 25 and 31-38 (kept apart from cli.py so that file stays readable).

    pitwall-f1 conformal HISTORY.csv --alpha 0.1        # Phase 25 coverage check
    pitwall-f1 availability --date 2026-03-08            # Phase 31 active driver news
    pitwall-f1 inrace LAPS.csv --laps 57 [--prior P.csv] # Phase 32 lap-by-lap P(win)
    pitwall-f1 strategy run --sims 100000 --out s.json   # Phase 33 (one shard)
    pitwall-f1 strategy merge shards/*.json --report reports/strategy_mc.md
    pitwall-f1 physics lap|car|tyre|aero|wishbone        # Phases 34-38 demos
    pitwall-f1 replay-data 2025 --rounds last3           # race replays for the site (OpenF1)
"""
from __future__ import annotations

import argparse
import glob
import json
from pathlib import Path
from typing import Any

EXIT_OK = 0


def add_parsers(sub: Any) -> None:
    conf = sub.add_parser("conformal", help="Phase 25: conformal ranges and win sets")
    conf.add_argument("history", type=Path, help="CSV of past predictions with Finish")
    conf.add_argument("--alpha", type=float, default=0.1)

    avail = sub.add_parser("availability", help="Phase 31: driver news active on a date")
    avail.add_argument("--date", default=None, help="YYYY-MM-DD (default today)")
    avail.add_argument("--file", type=Path, default=None)

    inrace = sub.add_parser("inrace", help="Phase 32: in-race P(win) lap by lap")
    inrace.add_argument("laps_csv", type=Path)
    inrace.add_argument("--laps", type=int, required=True, help="race distance")
    inrace.add_argument("--prior", type=Path, help="CSV DriverId,P_win (pre-race)")
    inrace.add_argument("--out", type=Path, help="write the timeline CSV here")

    strat = sub.add_parser("strategy", help="Phase 33: Monte Carlo strategy simulation")
    ssub = strat.add_subparsers(dest="strategy_cmd", required=True)
    run = ssub.add_parser("run", help="simulate one shard")
    run.add_argument("--laps", type=int, default=57)
    run.add_argument("--target", type=int, default=3, help="grid slot of our car (1 = pole)")
    run.add_argument("--sims", type=int, default=100_000, help="TOTAL sims per strategy")
    run.add_argument("--shard", type=int, default=0)
    run.add_argument("--shards", type=int, default=1)
    run.add_argument("--batch", type=int, default=20_000)
    run.add_argument("--workers", type=int, default=None)
    run.add_argument("--budget-min", type=float, default=None, help="stop after N minutes")
    run.add_argument("--out", type=Path, required=True)
    merge = ssub.add_parser("merge", help="add shard results, write the report")
    merge.add_argument("files", nargs="+")
    merge.add_argument("--report", type=Path, default=Path("reports/strategy_mc.md"))
    merge.add_argument("--json", type=Path, default=Path("reports/strategy_mc.json"))

    rep = sub.add_parser("replay-data", help="race replay JSON for the site, from OpenF1")
    rep.add_argument("year", type=int)
    rep.add_argument("--rounds", default="all",
                     help="'all', 'lastN', or round numbers like '1,5,22' (default all)")
    rep.add_argument("--out", type=Path, default=Path("site/public/data/replays"))
    rep.add_argument("--sims", type=int, default=8000, help="in-race model sims per lap")
    rep.add_argument("--laps-out", type=Path, default=Path("reports/inrace_laps"),
                     help="also save each race's in-race lap table here (for tuning)")
    rep.add_argument("--tables-only", action="store_true",
                     help="only the lap tables (no car positions, no site file): fast")

    tune = sub.add_parser("inrace-tune", help="tune the in-race model on saved lap tables")
    tune.add_argument("--train", default="2023,2024,2025", help="seasons to tune on")
    tune.add_argument("--test", default="2026", help="seasons to report on (not tuned)")
    tune.add_argument("--laps-dir", type=Path, default=Path("reports/inrace_laps"))
    tune.add_argument("--out", type=Path, default=Path("reports/inrace_params.json"))
    tune.add_argument("--sims", type=int, default=3000)

    odds = sub.add_parser("replay-odds", help="recompute the win odds of built replays")
    odds.add_argument("--dir", type=Path, default=Path("site/public/data/replays"))
    odds.add_argument("--laps-dir", type=Path, default=Path("reports/inrace_laps"))
    odds.add_argument("--sims", type=int, default=8000)

    phys = sub.add_parser("physics", help="Phases 34-38: car physics demos")
    phys.add_argument("what", choices=["lap", "car", "tyre", "aero", "wishbone"])


def handlers() -> dict[str, Any]:
    return {"conformal": _conformal, "availability": _availability, "inrace": _inrace,
            "strategy": _strategy, "physics": _physics, "replay-data": _replay_data,
            "inrace-tune": _inrace_tune, "replay-odds": _replay_odds}


def _conformal(args: argparse.Namespace) -> tuple[str, int]:
    import pandas as pd

    from .predict.conformal import coverage
    result = coverage(pd.read_csv(args.history), args.alpha)
    return "\n".join(f"{k}: {v:.3f}" for k, v in result.items()), EXIT_OK


def pick_rounds(spec: str, rounds: list[int]) -> list[int]:
    """'all' | 'lastN' | '1,5,22' -> the chosen rounds, in order."""
    spec = spec.strip().lower()
    if spec == "all":
        return rounds
    if spec.startswith("last"):
        return rounds[-int(spec[4:] or 1):]
    wanted = {int(x) for x in spec.split(",") if x.strip()}
    return [r for r in rounds if r in wanted]


def _replay_data(args: argparse.Namespace) -> tuple[str, int]:
    from .replay_data import build_replay, fetch_race, match_round, race_sessions, write_replay
    from .sources.jolpica import JolpicaClient
    from .sources.openf1 import OpenF1Client
    client = OpenF1Client()
    client.http.timeout = 120.0  # a whole race of one car's locations is a few MB
    schedule = JolpicaClient().get_schedule(args.year)
    chosen = []
    for session in race_sessions(client, args.year):
        race = match_round(schedule, session)
        if race is not None:
            chosen.append((int(race["Round"]), race, session))
    keep = set(pick_rounds(args.rounds, [r for r, _, _ in chosen]))
    lines = []
    for rnd, race, session in chosen:
        if rnd not in keep:
            continue
        try:
            data = fetch_race(client, session, locations=not args.tables_only)
            replay = build_replay(data, race, n_sims=args.sims, laps_out=args.laps_out)
        except Exception as exc:  # one bad race must not lose the others
            lines.append(f"{race['EventName']}: skipped ({type(exc).__name__}: {exc})")
            continue
        if args.tables_only:
            lines.append(f"{race['EventName']}: lap table only "
                         f"(in-race odds log loss {replay['meta']['oddsLogLoss']})")
            continue
        path = write_replay(replay, args.out)
        lines.append(f"{race['EventName']}: {path} ({path.stat().st_size / 1e6:.1f} MB, "
                     f"in-race odds log loss {replay['meta']['oddsLogLoss']})")
    return "\n".join(lines) or "No finished races matched.", EXIT_OK


def _inrace_tune(args: argparse.Namespace) -> tuple[str, int]:
    from .predict.inrace_tune import load_tables, tune, write
    years = lambda text: {int(y) for y in text.split(",") if y.strip()}  # noqa: E731
    train = load_tables(args.laps_dir, years(args.train))
    test = load_tables(args.laps_dir, years(args.test))
    result = tune(train, test, n_sims=args.sims)
    write(result, args.out)
    return result["summary"], EXIT_OK


def _replay_odds(args: argparse.Namespace) -> tuple[str, int]:
    import pandas as pd

    from .replay_data import load_params, odds_log_loss, win_odds
    params = load_params(n_sims=args.sims)
    lines = []
    for path in sorted(args.dir.glob("[0-9]*.json")):
        laps = args.laps_dir / path.name.replace(".json", ".csv")
        if not laps.exists():
            continue
        replay = json.loads(path.read_text())
        table = pd.read_csv(laps, dtype={"DriverId": str})
        total = int(table["TotalLaps"].iloc[0])
        replay["odds"] = win_odds(table.drop(columns=["TotalLaps"]), total, params=params)
        replay["meta"]["oddsLogLoss"] = odds_log_loss(replay["odds"], replay["meta"]["winner"])
        path.write_text(json.dumps(replay, separators=(",", ":")), encoding="utf-8")
        lines.append(f"{path.stem}: in-race odds log loss {replay['meta']['oddsLogLoss']}")
    return "\n".join(lines) or "No replays with lap tables found.", EXIT_OK


def _availability(args: argparse.Namespace) -> tuple[str, int]:
    import pandas as pd

    from .predict.availability import STATUS_PATH, active_status, load_status
    date = pd.Timestamp(args.date) if args.date else pd.Timestamp.today()
    table = active_status(load_status(args.file or STATUS_PATH), date)
    if table.empty:
        return f"No driver news active on {date.date()}.", EXIT_OK
    return table.to_string(index=False), EXIT_OK


def _inrace(args: argparse.Namespace) -> tuple[str, int]:
    import pandas as pd

    from .predict.inrace import race_timeline
    laps = pd.read_csv(args.laps_csv)
    prior = None
    if args.prior:
        prior = pd.read_csv(args.prior).set_index("DriverId")["P_win"]
    timeline = race_timeline(laps, args.laps, prior)
    if args.out:
        timeline.to_csv(args.out)
    last = timeline.iloc[-1].sort_values(ascending=False).head(5)
    return (f"After lap {timeline.index[-1]}:\n"
            + "\n".join(f"  {d}: {p:.1%}" for d, p in last.items())), EXIT_OK


def _strategy(args: argparse.Namespace) -> tuple[str, int]:
    from .strategy.runner import (
        default_strategies, merge, run_shard, save, table, write_report,
    )
    from .strategy.sim import RaceConfig
    if args.strategy_cmd == "run":
        config = RaceConfig(laps=args.laps)
        strategies = default_strategies(args.laps)
        budget = None if args.budget_min is None else 60.0 * args.budget_min
        result = run_shard(config, args.target - 1, strategies, args.sims, args.shard,
                           args.shards, args.batch, workers=args.workers, budget_s=budget)
        save(result, args.out)
        return (f"Shard {args.shard + 1}/{args.shards}: {result['sims_per_strategy']:,} races x "
                f"{len(strategies)} strategies in {result['seconds']:.0f} s -> {args.out}"), EXIT_OK
    parts = [json.loads(Path(f).read_text()) for pattern in args.files
             for f in sorted(glob.glob(pattern))]
    merged = merge(parts)
    args.json.parent.mkdir(parents=True, exist_ok=True)
    args.json.write_text(json.dumps({**merged, "table": table(merged)}), encoding="utf-8")
    write_report(merged, args.report)
    best = table(merged)[0]
    return (f"{merged['total_sims']:,} simulated races. Best: {best['strategy']} "
            f"(mean finish {float(best['mean_position']):.2f})"), EXIT_OK


def _physics(args: argparse.Namespace) -> tuple[str, int]:
    from .physics import aero, fea, laptime, tyre, vehicle
    if args.what == "lap":
        t, v = laptime.simulate_lap(*laptime.stadium_track())
        return f"Stadium test track: {t:.2f} s, {v.min() * 3.6:.0f}-{v.max() * 3.6:.0f} km/h", 0
    if args.what == "car":
        car = vehicle.Vehicle()
        k = vehicle.understeer_gradient(car)
        return (f"Understeer gradient {k * 1000:.3f} mrad/(m/s^2) "
                f"({'understeer' if k > 0 else 'oversteer'}), yaw gain at 50 m/s "
                f"{vehicle.yaw_rate_gain(car, 50):.2f} 1/s"), 0
    if args.what == "tyre":
        deltas = tyre.stint_lap_deltas(30)
        return "Stint lap deltas (s): " + " ".join(f"{d:.2f}" for d in deltas), 0
    if args.what == "aero":
        rows = [f"  h/c = {h:.1f}: Cl = {aero.ground_effect_cl(height=h):+.2f}"
                for h in (1.0, 0.5, 0.3, 0.2, 0.1)]
        return "Inverted NACA 4412, 4 deg, in ground effect:\n" + "\n".join(rows), 0
    res = fea.double_wishbone()
    rows = [f"  {m}: {f / 1000:+7.2f} kN  SF {s:5.1f}" if s < 1000 else f"  {m}: {f / 1000:+7.2f} kN  (unloaded)"
            for m, f, s in zip(res["members"], res["force"], res["safety_factor"])]
    return "Front corner at 4 g (tension +):\n" + "\n".join(rows), EXIT_OK
