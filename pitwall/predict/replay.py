"""Replay one past race as if it were live: what would each model have said?

    python -m pitwall.predict.replay --dataset D --year 2024 --event "Sao Paulo" \
        --models "B0 grid slot" "M1 stagewise" "U1 unified"

For each moment (before the weekend, after practice, after qualifying) every model is
fitted ONLY on rows dated before the race (check_no_future), the race is predicted with
its outcomes stripped, and only then is the real result attached. Writes
reports/replay_<year>_<round>.md. 2026 races are refused (the locked final season).
"""
from __future__ import annotations

import argparse
import unicodedata
from collections.abc import Sequence
from pathlib import Path

import numpy as np
import pandas as pd

from .backtest import check_lock, check_no_future, strip_outcomes
from .dataset import MOMENTS
from .metrics import row_log_loss
from .models import check_consistency
from .pipeline import model_factories

MOMENT_TEXT = {"pre": "Before the weekend", "practice": "After practice",
               "quali": "After qualifying (starting grid known)"}
DEFAULT_MODELS = ("B0 grid slot", "M1 stagewise", "U1 unified")
TOP = 10


def _plain(text: str) -> str:
    return unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().lower()


def find_race(data: pd.DataFrame, year: int, event: str) -> int:
    """RaceId of a race by round number or (accent-insensitive) name substring."""
    races = data[data["Year"] == year].drop_duplicates("RaceId")
    if event.isdigit():
        hit = races[races["Round"].astype(int) == int(event)]
    else:
        hit = races[races["EventName"].astype(str).map(_plain).str.contains(_plain(event))]
    if len(hit) != 1:
        names = ", ".join(f"R{r.Round} {r.EventName}" for r in races.itertuples())
        raise ValueError(f"{len(hit)} races match {event!r} in {year}. Races: {names}")
    return int(hit["RaceId"].iloc[0])


def replay(data: pd.DataFrame, race_id: int, models: Sequence[str],
           n_seeds: int = 2) -> pd.DataFrame:
    """One row per (moment, model, driver): probabilities, grid and the real result."""
    factories = model_factories(n_seeds)
    out = []
    for moment in MOMENTS:
        rows = data[data["Moment"] == moment]
        race = rows[rows["RaceId"] == race_id]
        date = pd.Timestamp(race["Date"].iloc[0])
        check_lock([int(race["Year"].iloc[0])], final=False)
        train = rows[rows["Date"] < date]
        check_no_future(train, date, moment)
        visible = strip_outcomes(race)
        for name in models:
            pred = factories[name]().fit(train).predict(visible)
            check_consistency(pred)
            truth = race[["DriverId", "TeamId", "grid", "Finish", "Win", "Podium", "DNF"]]
            merged = pred.merge(truth, on="DriverId", how="left")
            merged["Moment"], merged["Model"] = moment, name
            out.append(merged)
    return pd.concat(out, ignore_index=True)


def render(table: pd.DataFrame, title: str) -> str:
    """Markdown: per moment, the actual winner's chance under every model, the race's win
    log loss per model, and the top drivers' win / podium chances side by side."""
    models = list(dict.fromkeys(table["Model"]))
    winner = table.loc[table["Win"] == 1, "Driver"].iloc[0]
    lines = [f"# Replay: {title}", "",
             "Each model was trained only on races before this one and saw no result of "
             f"this race. Actual winner: **{winner}**. Lower log loss is better.", ""]
    for moment in MOMENTS:
        part = table[table["Moment"] == moment]
        if part.empty:
            continue
        lines += [f"## {MOMENT_TEXT[moment]}", "",
                  "| Model | P(win) for " + winner + " | Rank given to " + winner +
                  " | Race win log loss | Favourite (P win) |", "|---|---|---|---|---|"]
        for name in models:
            m = part[part["Model"] == name].sort_values("P_win", ascending=False)
            w = m[m["Win"] == 1].iloc[0]
            rank = int((m["P_win"] > w["P_win"]).sum()) + 1
            loss = float(np.mean(row_log_loss(m["P_win"], m["Win"])))
            fav = m.iloc[0]
            lines.append(f"| {name} | {w['P_win']:.1%} | {rank} | {loss:.4f} | "
                         f"{fav['Driver']} ({fav['P_win']:.1%}) |")
        base = part[part["Model"] == models[0]].sort_values("P_win", ascending=False)
        top = base.head(TOP)["DriverId"].tolist()
        top += [d for d in part.loc[part["Win"] == 1, "DriverId"].unique() if d not in top]
        head = "| Driver | Grid | Finish | " + " | ".join(
            f"{n} win / podium" for n in models) + " |"
        lines += ["", head, "|" + "---|" * (3 + len(models))]
        for driver in top:
            rows = part[part["DriverId"] == driver]
            first = rows.iloc[0]
            grid = "" if moment != "quali" else f"{int(first['grid'])}"
            finish = "DNF" if first["DNF"] == 1 else (
                "" if pd.isna(first["Finish"]) else f"{int(first['Finish'])}")
            cells = []
            for name in models:
                r = rows[rows["Model"] == name].iloc[0]
                cells.append(f"{r['P_win']:.1%} / {r['P_podium']:.0%}")
            lines.append(f"| {first['Driver']} | {grid} | {finish} | " + " | ".join(cells)
                         + " |")
        lines.append("")
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="replay")
    parser.add_argument("--dataset", type=Path, required=True)
    parser.add_argument("--year", type=int, required=True)
    parser.add_argument("--event", required=True, help="round number or name")
    parser.add_argument("--models", nargs="+", default=list(DEFAULT_MODELS))
    parser.add_argument("--out", type=Path, default=None)
    args = parser.parse_args(argv)
    data = pd.read_parquet(args.dataset)
    race_id = find_race(data, args.year, args.event)
    race = data[data["RaceId"] == race_id].iloc[0]
    table = replay(data, race_id, args.models)
    text = render(table, f"{args.year} {race['EventName']} (round {int(race['Round'])})")
    out = args.out or Path(f"reports/replay_{args.year}_{int(race['Round'])}.md")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8")
    table.to_csv(out.with_suffix(".csv"), index=False)
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
