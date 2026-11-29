"""Phase 17: search U1's settings on GitHub Actions, one (settings, moment) per job.

    python -m pitwall.predict.unified_search run --dataset D --moment quali --config 3 --out x.json
    python -m pitwall.predict.unified_search report results/*.json

`run` scores one configuration: walk-forward over 2024-2025 (trained only on earlier
races) and CPCV over 2018-2025 (8 blocks, 28 splits, 10-race embargo). 2026 is never
used. `report` writes reports/unified_search.md and reports/unified_best.json.

The goal set for this phase is a win log loss 100 times lower than the grid's. The
report prints that target and the honest factor reached; nothing here looks at a race's
result before predicting it (walk_forward and run_cpcv raise LeakageError otherwise).
"""
from __future__ import annotations

import argparse
import itertools
import json
import time
from pathlib import Path
from typing import Any

import pandas as pd

from .backtest import walk_forward
from .metrics import summarise
from .models.unified import unified_model
from .validation import cpcv_race_losses, distribution, path_losses, plan_cpcv, run_cpcv

GRID: dict[str, list[Any]] = {"l2": [0.3, 1.0, 3.0], "smooth": [1.0, 10.0, 100.0], "monotone": [False, True]}
CONFIGS: list[dict[str, Any]] = [dict(zip(GRID, values))
                                 for values in itertools.product(*GRID.values())]
# The grid model's published win log loss (reports/validation.md, 2026-11-25), so the
# report can state "how many times lower" without retraining B0 in every job.
GRID_WIN_LL = {"pre": {"wf_2025": 0.1394, "wf_2024_25": 0.1472, "cpcv_median": 0.1355},
               "practice": {"wf_2025": 0.2058, "wf_2024_25": 0.2043, "cpcv_median": 0.1775},
               "quali": {"wf_2025": 0.0960, "wf_2024_25": 0.1111, "cpcv_median": 0.1190}}
TARGET_FACTOR = 100.0
REPORT = Path("reports/unified_search.md")
BEST = Path("reports/unified_best.json")


def score_config(data: pd.DataFrame, moment: str, config: dict[str, Any],
                 cpcv: bool = True, n_sims: int = 20_000) -> dict[str, Any]:
    """Walk-forward (and CPCV) scores of one U1 configuration at one moment."""
    started = time.perf_counter()
    model = unified_model(n_sims=n_sims, **config)
    wf = walk_forward([model], data, moment, (2024, 2025))
    out: dict[str, Any] = {"moment": moment, "config": config}
    for label, part in (("wf_2024_25", wf), ("wf_2025", wf[wf["Year"] == 2025])):
        metrics = summarise(part)
        out[label] = {k: metrics[k] for k in ("win_logloss", "podium_logloss",
                                              "dnf_logloss", "winner_hit_rate", "n_races")}
    if cpcv:
        plan = plan_cpcv(data)
        result = run_cpcv([model], data, moment, plan)
        losses = cpcv_race_losses(result.predictions)
        out["cpcv_win"] = distribution(path_losses(losses, plan.n_blocks, plan.n_test_blocks))
        out["cpcv_podium"] = distribution(path_losses(losses, plan.n_blocks,
                                                      plan.n_test_blocks, "podium"))
    out["seconds"] = round(time.perf_counter() - started, 1)
    return out


def factor(grid: float, model: float) -> float:
    """How many times lower the model's log loss is than the grid's (>1 = better)."""
    return grid / model if model > 0 else float("inf")


def report(paths: list[Path]) -> str:
    """Markdown summary of every job's JSON, best configuration per moment first."""
    results = [json.loads(p.read_text(encoding="utf-8")) for p in paths]
    lines = ["# U1 unified: settings search (Phase 17)", "",
             "One model for every moment. Lower log loss is better. 'x grid' = the grid's "
             f"win log loss divided by U1's (the goal was {TARGET_FACTOR:.0f}x; 1.0x = equal, "
             ">1 = better). Walk-forward = 2024-2025 predicted from earlier races only; "
             "CPCV = 7 paths over 2018-2025, median shown.", ""]
    best: dict[str, dict[str, Any]] = {}
    for moment in ("pre", "practice", "quali"):
        rows = [r for r in results if r["moment"] == moment]
        if not rows:
            continue
        ref = GRID_WIN_LL[moment]
        rows.sort(key=lambda r: r.get("cpcv_win", {}).get("Median", r["wf_2024_25"]["win_logloss"]))
        best[moment] = rows[0]
        lines += [f"## {moment}", "",
                  "| l2 | smooth | monotone | WF win 2025 | x grid | WF win 2024-25 | x grid "
                  "| CPCV win median | x grid | WF podium 2025 | winner hit 2025 |",
                  "|---|---|---|---|---|---|---|---|---|---|---|"]
        for r in rows:
            c, w25, w2 = r["config"], r["wf_2025"], r["wf_2024_25"]
            med = r.get("cpcv_win", {}).get("Median", float("nan"))
            lines.append(
                f"| {c['l2']} | {c['smooth']} | {c['monotone']} | {w25['win_logloss']:.4f} | "
                f"{factor(ref['wf_2025'], w25['win_logloss']):.3f}x | {w2['win_logloss']:.4f} | "
                f"{factor(ref['wf_2024_25'], w2['win_logloss']):.3f}x | {med:.4f} | "
                f"{factor(ref['cpcv_median'], med):.3f}x | {w25['podium_logloss']:.4f} | "
                f"{w25['winner_hit_rate']:.3f} |")
        top = rows[0]
        reached = factor(ref["wf_2025"], top["wf_2025"]["win_logloss"])
        lines += ["", f"Best ({moment}): {top['config']}. 2025 win log loss "
                      f"{top['wf_2025']['win_logloss']:.4f} = {reached:.3f}x the grid "
                      f"(goal {TARGET_FACTOR:.0f}x would be "
                      f"{ref['wf_2025'] / TARGET_FACTOR:.5f}).", ""]
    BEST.parent.mkdir(parents=True, exist_ok=True)
    BEST.write_text(json.dumps({m: r["config"] for m, r in best.items()}, indent=2),
                    encoding="utf-8")
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="unified_search")
    sub = parser.add_subparsers(dest="command", required=True)
    run = sub.add_parser("run")
    run.add_argument("--dataset", type=Path, required=True)
    run.add_argument("--moment", choices=["pre", "practice", "quali"], required=True)
    run.add_argument("--config", type=int, required=True, help=f"0..{len(CONFIGS) - 1}")
    run.add_argument("--no-cpcv", action="store_true")
    run.add_argument("--out", type=Path, required=True)
    rep = sub.add_parser("report")
    rep.add_argument("results", nargs="+", type=Path)
    args = parser.parse_args(argv)
    if args.command == "run":
        data = pd.read_parquet(args.dataset)
        result = score_config(data, args.moment, CONFIGS[args.config], not args.no_cpcv)
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(result, indent=2, default=str), encoding="utf-8")
        print(json.dumps(result, indent=2, default=str))
        return 0
    text = report(sorted(args.results))
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(text, encoding="utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
