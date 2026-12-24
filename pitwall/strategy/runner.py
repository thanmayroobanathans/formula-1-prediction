"""Phase 33: running billions of strategy simulations as GitHub Actions shards.

The work is split into `shards` independent jobs (a matrix in strategy-mc.yml). Each
shard runs batches of races on every CPU core (multiprocessing), each batch with its
own seed (seed, shard, batch), until it has done its share of `total_sims` or its time
budget runs out; it saves the finishing-position counts per strategy as JSON. The merge
step adds the counts of all shards and writes reports/strategy_mc.md. Counts add up
exactly, so nothing is lost by splitting the work.
"""
from __future__ import annotations

import json
import multiprocessing as mp
import time
from dataclasses import asdict
from pathlib import Path
from typing import Any

import numpy as np

from .sim import RaceConfig, Strategy, candidate_strategies, counts, simulate


def _batch(args: tuple[RaceConfig, int, list[Strategy], int, tuple[int, int, int]]
           ) -> np.ndarray:
    config, target, strategies, n, seed = args
    pos = simulate(config, target, strategies, n, seed=int(np.random.SeedSequence(
        list(seed)).generate_state(1)[0]))
    return counts(pos, len(config.base_pace))


def run_shard(config: RaceConfig, target: int, strategies: list[Strategy], total_sims: int,
              shard: int = 0, shards: int = 1, batch: int = 20_000, seed: int = 0,
              workers: int | None = None, budget_s: float | None = None) -> dict[str, Any]:
    """Simulate this shard's share of total_sims per strategy; returns counts + metadata."""
    share = total_sims // shards + (1 if shard < total_sims % shards else 0)
    n_batches = int(np.ceil(share / batch)) if share > 0 else 0
    workers = workers or mp.cpu_count()
    start = time.time()
    total = np.zeros((len(strategies), len(config.base_pace)), np.int64)
    done = 0
    jobs = [(config, target, strategies, min(batch, share - i * batch), (seed, shard, i))
            for i in range(n_batches)]
    ctx = mp.get_context("spawn") if workers > 1 else None
    pool = ctx.Pool(workers) if ctx else None
    try:
        results = pool.imap(_batch, jobs) if pool else map(_batch, jobs)
        for job, result in zip(jobs, results):
            total += result
            done += job[3]
            if budget_s is not None and time.time() - start > budget_s:
                break
    finally:
        if pool:
            pool.terminate()
    return {"shard": shard, "shards": shards, "sims_per_strategy": done,
            "strategies": [s.label() for s in strategies], "counts": total.tolist(),
            "seconds": round(time.time() - start, 1), "config": asdict(config),
            "target": target}


def merge(parts: list[dict[str, Any]]) -> dict[str, Any]:
    """Add the counts of several shards (they must share strategies and config)."""
    if not parts:
        raise ValueError("Nothing to merge.")
    labels = parts[0]["strategies"]
    if any(p["strategies"] != labels for p in parts):
        raise ValueError("Shards simulated different strategy lists.")
    total = np.sum([np.asarray(p["counts"], np.int64) for p in parts], axis=0)
    return {"strategies": labels, "counts": total.tolist(),
            "sims_per_strategy": int(sum(p["sims_per_strategy"] for p in parts)),
            "total_sims": int(sum(p["sims_per_strategy"] for p in parts)) * len(labels),
            "shards": len(parts), "cpu_seconds": float(sum(p["seconds"] for p in parts)),
            "config": parts[0]["config"], "target": parts[0]["target"]}


def table(merged: dict[str, Any]) -> list[dict[str, float | str]]:
    """Per strategy: mean position, P(win), P(podium), P(points), best first."""
    rows = []
    for label, c in zip(merged["strategies"], np.asarray(merged["counts"], float)):
        n = c.sum()
        if n == 0:
            continue
        pos = np.arange(1, len(c) + 1)
        rows.append({"strategy": label, "mean_position": float(c @ pos / n),
                     "p_win": float(c[0] / n), "p_podium": float(c[:3].sum() / n),
                     "p_points": float(c[:10].sum() / n)})
    return sorted(rows, key=lambda r: float(r["mean_position"]))


def write_report(merged: dict[str, Any], path: Path | str, top: int = 15) -> None:
    rows = table(merged)
    lines = ["# Phase 33: Monte Carlo strategy simulation", "",
             f"Simulated races: **{merged['total_sims']:,}** "
             f"({merged['sims_per_strategy']:,} per strategy, {len(merged['strategies'])} "
             f"strategies, {merged['shards']} shards, {merged['cpu_seconds'] / 3600:.1f} "
             "wall-hours summed over shards).", "",
             f"Target car: grid slot {merged['target'] + 1}, "
             f"{merged['config']['laps']} laps.", "",
             "| Strategy | Mean finish | P(win) | P(podium) | P(points) |",
             "|---|---|---|---|---|"]
    lines += [f"| {r['strategy']} | {float(r['mean_position']):.2f} | {float(r['p_win']):.3%} | "
              f"{float(r['p_podium']):.2%} | {float(r['p_points']):.2%} |" for r in rows[:top]]
    Path(path).write_text("\n".join(lines) + "\n", encoding="utf-8")


def save(result: dict[str, Any], path: Path | str) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(result), encoding="utf-8")


def default_strategies(laps: int) -> list[Strategy]:
    return candidate_strategies(laps, max_stops=2, step=6)
