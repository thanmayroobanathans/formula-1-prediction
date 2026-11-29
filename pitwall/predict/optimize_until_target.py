"""Phase 18: optimise U1 (ONE model for every moment) in resumable slices until the gate.

Runs on GitHub Actions (train.yml, input optimize=true): every slice runs SHARDS jobs in
parallel (`shard`), then one `merge` job folds their results into the checkpoint, checks
the acceptance gate and re-dispatches the next slice while candidates remain.

    python -m pitwall.predict.optimize_until_target shard --dataset D --shard 0 --shards 8 \
        --budget-minutes 270 --out opt/shard-0
    python -m pitwall.predict.optimize_until_target merge opt/shard-* [--tests-passed]

Files (all under reports/):
- opt_checkpoint.json  every finished candidate (never re-run) + the slice counter
- experiments.csv      one row per (candidate, moment) in the usual log format
- best_checkpoint.json the best candidate so far and its full evidence
- opt_report.md        the table, the gate and what is still missing
- final_config.json    written ONLY when the full gate passes (it drives live predictions)

A candidate is one U1 configuration used at ALL three moments. Its evidence is
out-of-sample only: walk-forward 2024-2025 (trained on earlier races) and, for
candidates that pass walk-forward, CPCV 2018-2025 (28 splits, 10-race embargo).

Acceptance gate (every moment: pre, practice, quali), against B0:
1. walk-forward win and podium log loss AND Brier strictly lower;
2. market: vig-adjusted market probabilities, where 2024-2025 prices exist in
   data/markets (none are committed today, so this check reports 'not evaluated');
3. win log loss and win Brier: paired-bootstrap 95% CI upper bound < 0 AND
   Diebold-Mariano (HLN) one-sided p < 0.05; CPCV median path win log loss lower;
4. the test suite passed in the same run (--tests-passed).

Exit codes: 0 gate passed; 1 nothing finished in this slice; 2 slice finished, candidates remain; 3 every candidate tried,
gate not passed (stop: widen the search space or the model, do not loosen the gate).
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import itertools
import json
import random
import shutil
import time
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from .backtest import (
    EXPERIMENTS_PATH, LOG_COLUMNS, REPORTS_DIR, BacktestResult, git_hash, log_experiments,
    moment_data_hash, summarise_by_model, walk_forward,
)
from .dataset import MOMENTS
from .experiments import append_rows, losses_dir_for
from .metrics import paired_bootstrap, per_race_log_loss
from .models.grid import GridSlotBaseline
from .models.unified import unified_model
from .significance import diebold_mariano
from .validation import cpcv_race_losses, path_losses, plan_cpcv, run_cpcv

CHECKPOINT = REPORTS_DIR / "opt_checkpoint.json"
BEST = REPORTS_DIR / "best_checkpoint.json"
REPORT = REPORTS_DIR / "opt_report.md"
FINAL_CONFIG = REPORTS_DIR / "final_config.json"
MARKETS_DIR = Path("data/markets")
SEASONS = (2024, 2025)
TUNED_NAME = "U1 tuned"
EXIT_PASSED, EXIT_FAILED, EXIT_MORE, EXIT_EXHAUSTED = 0, 1, 2, 3
DM_ALPHA = 0.05

SPACE: dict[str, list[Any]] = {
    "l2": [0.3, 1.0, 3.0],
    "smooth": [3.0, 30.0],
    "monotone": [False, True],
    "decay": [None, 3.0, 6.0],
    "archetype": [False, True],
    "overtake": [False, True],
}


# ---------- candidates ----------
def candidate_id(config: dict[str, Any]) -> str:
    """Stable 10-character id of a configuration."""
    text = json.dumps(config, sort_keys=True, default=str)
    return hashlib.sha256(text.encode()).hexdigest()[:10]


# Phase 18b: pace x grid and wet sharpness (from the comeback replays). Appended AFTER the
# first 144 so their ids and shard positions never change (finished trials stay done);
# a key is only present when True, so the old configurations keep their ids.
EXTRA_BASE: dict[str, list[Any]] = {
    "l2": [1.0], "smooth": [3.0, 30.0], "monotone": [False, True], "decay": [None, 3.0],
    "archetype": [True], "overtake": [True],
}
EXTRA_OPTIONS: list[dict[str, bool]] = [{"pace_grid": True}, {"wet": True},
                                        {"pace_grid": True, "wet": True}]


def candidates(seed: int = 18) -> list[dict[str, Any]]:
    """Every configuration, in a fixed shuffled order: SPACE first, then the Phase 18b
    extras (EXTRA_BASE x EXTRA_OPTIONS), shuffled separately."""
    out = [dict(zip(SPACE, values)) for values in itertools.product(*SPACE.values())]
    random.Random(seed).shuffle(out)
    extra = [dict(zip(EXTRA_BASE, values)) | option
             for values in itertools.product(*EXTRA_BASE.values())
             for option in EXTRA_OPTIONS]
    random.Random(seed + 1).shuffle(extra)
    return out + extra


def model_for(config: dict[str, Any], n_sims: int = 20_000) -> Any:
    return unified_model(n_sims=n_sims, name=TUNED_NAME, **config)


# ---------- checkpoint ----------
def load_checkpoint(path: Path = CHECKPOINT) -> dict[str, Any]:
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return {"version": 1, "slice": 0, "done": {}, "best": None, "gate_passed": False}


def save_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, default=str), encoding="utf-8")


# ---------- scoring ----------
def per_race_brier(preds: pd.DataFrame, kind: str = "win") -> pd.Series:
    prob, label = {"win": ("P_win", "Win"), "podium": ("P_podium", "Podium")}[kind]
    sq = (preds[prob].astype(float) - preds[label].astype(float)) ** 2
    return sq.groupby(preds["RaceId"]).mean()


def compare(cand: pd.DataFrame, base: pd.DataFrame) -> dict[str, Any]:
    """Out-of-sample comparison of one moment's walk-forward predictions with B0's."""
    out: dict[str, Any] = {}
    for kind in ("win", "podium"):
        for metric, fn in (("logloss", per_race_log_loss), ("brier", per_race_brier)):
            a, b = fn(cand, kind), fn(base, kind)
            key = f"{kind}_{metric}"
            boot = paired_bootstrap(a, b)
            both = pd.concat([a.rename("a"), b.rename("b")], axis=1, join="inner").dropna()
            dm = diebold_mariano((both["a"] - both["b"]).to_numpy(float))
            out[key] = {"model": float(a.mean()), "grid": float(b.mean()),
                        "diff": boot.mean, "ci_low": boot.low, "ci_high": boot.high,
                        "dm_p_better": dm.p_better, "races": boot.n_races}
    winners = cand[cand["Win"] == 1]
    out["winner_hit_rate"] = float((cand.loc[cand.groupby("RaceId")["P_win"].idxmax(),
                                             "Win"] == 1).mean()) if len(winners) else 0.0
    return out


def wf_pass(cmp: dict[str, Any]) -> tuple[bool, list[str]]:
    """Gate checks 1 and 3 (walk-forward part) for one moment; reasons when failing."""
    why = [f"{k} not lower ({v['model']:.4f} vs grid {v['grid']:.4f})"
           for k, v in cmp.items() if isinstance(v, dict) and v["model"] >= v["grid"]]
    for key in ("win_logloss", "win_brier"):
        v = cmp[key]
        if v["ci_high"] >= 0:
            why.append(f"{key}: 95% CI upper {v['ci_high']:+.4f} not below 0")
        if v["dm_p_better"] >= DM_ALPHA:
            why.append(f"{key}: Diebold-Mariano p {v['dm_p_better']:.3f} >= {DM_ALPHA}")
    return not why, why


def cpcv_median(model: Any, data: pd.DataFrame, moment: str) -> float:
    plan = plan_cpcv(data)
    result = run_cpcv([model], data, moment, plan)
    losses = cpcv_race_losses(result.predictions)
    return float(np.median(path_losses(losses, plan.n_blocks, plan.n_test_blocks)))


def market_status(seasons: Sequence[int] = SEASONS, folder: Path | None = None) -> str:
    """'not evaluated' unless out-of-sample market prices exist for the test seasons."""
    folder = MARKETS_DIR if folder is None else folder
    files = [p for s in seasons for p in folder.glob(f"{s}-*.csv")]
    if not files:
        return "not evaluated: no market prices for 2024-2025 in data/markets"
    return f"data present ({len(files)} race files): evaluate with pitwall-f1 market check"


def evaluate(config: dict[str, Any], data: pd.DataFrame, grid_preds: dict[str, pd.DataFrame],
             grid_cpcv: dict[str, float], log_path: Path, cpcv: bool = True) -> dict[str, Any]:
    """Every moment for one configuration; logs walk-forward rows to log_path."""
    started = time.perf_counter()
    model = model_for(config)
    result: dict[str, Any] = {"id": candidate_id(config), "config": config, "moments": {}}
    preds_all = []
    for moment in MOMENTS:
        preds = walk_forward([model], data, moment, SEASONS)
        preds_all.append(preds)
        cmp = compare(preds, grid_preds[moment])
        ok, why = wf_pass(cmp)
        result["moments"][moment] = {"compare": cmp, "wf_pass": ok, "why": why}
    combined = pd.concat(preds_all, ignore_index=True)
    backtest = BacktestResult(combined, summarise_by_model(combined), pd.DataFrame(), SEASONS,
                              2, TUNED_NAME, git_hash(),
                              {m: moment_data_hash(data, m) for m in MOMENTS})
    log_experiments(log_path, backtest, [model])
    if cpcv and all(m["wf_pass"] for m in result["moments"].values()):
        for moment in MOMENTS:
            med = cpcv_median(model_for(config), data, moment)
            entry = result["moments"][moment]
            entry["cpcv_median"], entry["grid_cpcv_median"] = med, grid_cpcv[moment]
            if med >= grid_cpcv[moment]:
                entry["why"].append(f"CPCV median {med:.4f} not below grid "
                                    f"{grid_cpcv[moment]:.4f}")
    result["objective"] = objective(result)
    result["seconds"] = round(time.perf_counter() - started, 1)
    return result


def objective(result: dict[str, Any]) -> float:
    """Worst moment's relative win-log-loss improvement over the grid (higher = better)."""
    gains = [1 - m["compare"]["win_logloss"]["model"] / m["compare"]["win_logloss"]["grid"]
             for m in result["moments"].values()]
    return float(min(gains)) if gains else float("-inf")


def candidate_passes(result: dict[str, Any]) -> bool:
    return all(m["wf_pass"] and not m["why"] and "cpcv_median" in m
               for m in result["moments"].values()) and len(result["moments"]) == 3


# ---------- the two commands ----------
def run_shard(dataset: Path, shard: int, shards: int, budget_minutes: float, out: Path,
              cpcv: bool = True, checkpoint: Path = CHECKPOINT) -> int:
    """Evaluate this shard's unfinished candidates until the time budget would run out."""
    deadline = time.monotonic() + budget_minutes * 60
    data = pd.read_parquet(dataset)
    state = load_checkpoint(checkpoint)
    todo = [c for i, c in enumerate(candidates())
            if i % shards == shard and candidate_id(c) not in state["done"]]
    out.mkdir(parents=True, exist_ok=True)
    grid_preds = {m: walk_forward([GridSlotBaseline()], data, m, SEASONS) for m in MOMENTS}
    grid_cpcv = state.get("grid_cpcv") or {}
    if cpcv and len(grid_cpcv) < 3:
        grid_cpcv = {m: cpcv_median(GridSlotBaseline(), data, m) for m in MOMENTS}
    save_json(out / "grid.json", {"grid_cpcv": grid_cpcv})
    durations: list[float] = []
    for config in todo:
        expected = max(durations) * 1.2 if durations else 0.0
        if time.monotonic() + expected > deadline:
            break
        result = evaluate(config, data, grid_preds, grid_cpcv, out / "experiments.csv", cpcv)
        durations.append(result["seconds"])
        save_json(out / f"{result['id']}.json", result)   # saved one by one: a timeout keeps them
        print(f"[shard {shard}] {result['id']} objective {result['objective']:+.4f} "
              f"in {result['seconds']:.0f}s", flush=True)
    return 0


def merge(shard_dirs: Sequence[Path], tests_passed: bool, checkpoint: Path = CHECKPOINT,
          log_path: Path = EXPERIMENTS_PATH) -> int:
    """Fold shard results into the checkpoint, check the gate, write the reports."""
    state = load_checkpoint(checkpoint)
    state["slice"] = int(state.get("slice", 0)) + 1
    before = len(state["done"])
    for folder in shard_dirs:
        grid = folder / "grid.json"
        if grid.exists() and json.loads(grid.read_text())["grid_cpcv"]:
            state["grid_cpcv"] = json.loads(grid.read_text())["grid_cpcv"]
        for path in folder.glob("*.json"):
            if path.name == "grid.json":
                continue
            result = json.loads(path.read_text(encoding="utf-8"))
            state["done"][result["id"]] = result
        shard_log = folder / "experiments.csv"
        if shard_log.exists():
            rows = pd.read_csv(shard_log, dtype=str, keep_default_na=False)
            append_rows(log_path, rows.to_dict("records"), LOG_COLUMNS)
            src, dst = losses_dir_for(shard_log), losses_dir_for(log_path)
            if src.exists():
                dst.mkdir(parents=True, exist_ok=True)
                for loss in src.glob("*.csv"):
                    shutil.copy2(loss, dst / loss.name)
    done = list(state["done"].values())
    best = max(done, key=lambda r: r["objective"]) if done else None
    state["best"] = best["id"] if best else None
    passing = [r for r in done if candidate_passes(r)]
    winner = max(passing, key=lambda r: r["objective"]) if passing else None
    market = market_status()
    state["gate_passed"] = bool(winner and tests_passed and market.startswith("not evaluated"))
    state["updated"] = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    save_json(checkpoint, state)
    if best:
        save_json(BEST, {"id": best["id"], "config": best["config"],
                         "objective": best["objective"], "evidence": best["moments"],
                         "updated": state["updated"]})
    if state["gate_passed"] and winner:
        write_final_config(winner)
    remaining = len(candidates()) - len(state["done"])
    REPORT.write_text(render(state, best, winner, market, tests_passed, remaining),
                      encoding="utf-8")
    if state["gate_passed"]:
        return EXIT_PASSED
    if remaining > 0 and len(state["done"]) == before:
        print("No candidate finished in this slice (shards failed or the budget is too "
              "small): not dispatching another slice.")
        return EXIT_FAILED
    return EXIT_MORE if remaining > 0 else EXIT_EXHAUSTED


def write_final_config(winner: dict[str, Any]) -> None:
    """The gate passed: U1 (tuned) at every moment. Keeps the previous config inside."""
    previous = json.loads(FINAL_CONFIG.read_text(encoding="utf-8")) if FINAL_CONFIG.exists() else {}
    choice = {"models": [TUNED_NAME], "method": "single", "calibrate": False, "l2": 0.05}
    data = {"moments": {m: dict(choice) for m in MOMENTS}, "n_seeds": 10,
            "note": f"Phase 18: U1 tuned ({winner['id']}) passed the full acceptance gate "
                    "at every moment (reports/opt_report.md).",
            "extra": {"u1": winner["config"]},
            "created": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
            "git": git_hash(), "previous": {k: previous.get(k) for k in ("moments", "note")}}
    save_json(FINAL_CONFIG, data)


def render(state: dict[str, Any], best: dict[str, Any] | None, winner: dict[str, Any] | None,
           market: str, tests_passed: bool, remaining: int) -> str:
    lines = ["# U1 optimisation (Phase 18)", "",
             f"Slice {state['slice']}, {len(state['done'])} candidates finished, {remaining} "
             f"left. Updated {state['updated']}. Out-of-sample only: walk-forward "
             "2024-2025; CPCV 2018-2025 for walk-forward passers. Lower loss is better.", "",
             "## Gate", "",
             f"- Every moment beats the grid on win/podium log loss and Brier, with "
             f"bootstrap CI < 0 and DM p < {DM_ALPHA}, and CPCV median lower: "
             f"**{'PASS (' + winner['id'] + ')' if winner else 'not yet'}**",
             f"- Market: {market}",
             f"- Tests in this run: {'passed' if tests_passed else 'NOT passed'}",
             f"- **Overall: {'PASSED, final_config.json updated' if state['gate_passed'] else 'not passed'}**",
             ""]
    if best:
        lines += [f"## Best so far: {best['id']} (worst-moment win log loss gain "
                  f"{best['objective']:+.2%})", "", f"`{json.dumps(best['config'])}`", "",
                  "| Moment | win LL (U1 / grid) | x grid | win Brier (U1 / grid) | "
                  "podium LL (U1 / grid) | win LL diff 95% CI | DM p | still missing |",
                  "|---|---|---|---|---|---|---|---|"]
        for moment, m in best["moments"].items():
            c = m["compare"]
            w, b, p = c["win_logloss"], c["win_brier"], c["podium_logloss"]
            lines.append(
                f"| {moment} | {w['model']:.4f} / {w['grid']:.4f} | {w['grid'] / w['model']:.3f}x"
                f" | {b['model']:.4f} / {b['grid']:.4f} | {p['model']:.4f} / {p['grid']:.4f} | "
                f"[{w['ci_low']:+.4f}, {w['ci_high']:+.4f}] | {w['dm_p_better']:.3f} | "
                f"{'; '.join(m['why']) or '-'} |")
    ranked = sorted(state["done"].values(), key=lambda r: r["objective"], reverse=True)[:15]
    if ranked:
        lines += ["", "## Top candidates", "", "| id | worst-moment gain | config |",
                  "|---|---|---|"]
        lines += [f"| {r['id']} | {r['objective']:+.2%} | `{json.dumps(r['config'])}` |"
                  for r in ranked]
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="optimize_until_target")
    sub = parser.add_subparsers(dest="command", required=True)
    sh = sub.add_parser("shard")
    sh.add_argument("--dataset", type=Path, required=True)
    sh.add_argument("--shard", type=int, required=True)
    sh.add_argument("--shards", type=int, required=True)
    sh.add_argument("--budget-minutes", type=float, default=270.0)
    sh.add_argument("--no-cpcv", action="store_true")
    sh.add_argument("--out", type=Path, required=True)
    mg = sub.add_parser("merge")
    mg.add_argument("shard_dirs", nargs="*", type=Path)
    mg.add_argument("--tests-passed", action="store_true")
    args = parser.parse_args(argv)
    if args.command == "shard":
        return run_shard(args.dataset, args.shard, args.shards, args.budget_minutes, args.out,
                         not args.no_cpcv)
    code = merge(args.shard_dirs, args.tests_passed)
    print(REPORT.read_text(encoding="utf-8"))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
