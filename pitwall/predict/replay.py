"""Replay one past race as if it were live: what would each model have said?

    python -m pitwall.predict.replay --dataset D --year 2024 --event "Sao Paulo" \
        --models "B0 grid slot" "M1 stagewise" "U1 unified"

    python -m pitwall.predict.replay --dataset D --list-exceptions     # JSON for a matrix
    python -m pitwall.predict.replay --summary reports/replay_*.csv    # all replays

For each moment (before the weekend, after practice, after qualifying) every model is
fitted ONLY on rows dated before the race (check_no_future), the race is predicted with
its outcomes stripped, and only then is the real result attached. Writes
reports/replay_<year>_<round>.md. 2026 races are refused (the locked final season).
"""
from __future__ import annotations

import argparse
import csv
import json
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
EXCEPTION_GRID = 6            # "an exception": the winner started 6th or further back
EXCEPTION_YEARS = range(2019, 2026)   # 2018 has too little history to train on; 2026 locked
SUMMARY = Path("reports/replay_exceptions.md")
WET_MM = 1.0       # rain measured during the race (Open-Meteo) that makes it a "wet race"
KNOWN_WET = Path(__file__).with_name("known_wet_races.csv")


def known_wet_races(path: Path | None = None) -> list[tuple[int, str]]:
    """(year, name word stem) of races checked by hand as wet ('#' lines are comments)."""
    path = KNOWN_WET if path is None else path
    if not path.exists():
        return []
    lines = [ln for ln in path.read_text(encoding="utf-8").splitlines()
             if ln.strip() and not ln.lstrip().startswith("#")]
    return [(int(r["year"]), _plain(r["name"])) for r in csv.DictReader(lines)]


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


def exceptions(data: pd.DataFrame, min_grid: int = EXCEPTION_GRID,
               years: Sequence[int] = tuple(EXCEPTION_YEARS), max_grid: int | None = None,
               wet: bool = False) -> list[dict[str, object]]:
    """Races whose winner started between min_grid and max_grid (pit lane = 99), and with
    wet=True only wet races (intermediates / wets used, or >= WET_MM of rain measured
    during the race), in date order: Year, Round, EventName, Winner, Grid.

    The race's own rain is a DIAGNOSTIC: it picks which races to replay, it is never a
    feature a model sees."""
    rows = data[(data["Moment"] == "quali") & (data["Year"].isin(list(years)))
                & (data["Win"] == 1)]
    grid = rows["grid"].where(rows.get("pit_lane_start", 0) != 1, 99)
    keep = grid >= min_grid
    if max_grid is not None:
        keep &= grid <= max_grid
    if wet:
        tyres = rows["RaceWet"].fillna(0) > 0 if "RaceWet" in rows else False
        rain = rows["RaceRainMm"].fillna(0) >= WET_MM if "RaceRainMm" in rows else False
        listed = known_wet_races()
        by_hand = pd.Series([any(y == int(year) and word in _plain(str(name))
                                 for y, word in listed)
                             for year, name in zip(rows["Year"], rows["EventName"])],
                            index=rows.index)
        keep &= tyres | rain | by_hand
    hit = rows[keep].sort_values("Date")
    return [{"year": int(r.Year), "round": int(r.Round), "event": str(r.EventName),
             "winner": str(r.Driver), "grid": int(r.grid)} for r in hit.itertuples()]


def summarise(tables: Sequence[pd.DataFrame],
              title: str = f"comeback wins (winner started {EXCEPTION_GRID}th or further back)"
              ) -> str:
    """One report over many replays: the winner's chance and rank under every model."""
    rows = []
    for table in tables:
        for (moment, model), part in table.groupby(["Moment", "Model"], sort=False):
            w = part[part["Win"] == 1].iloc[0]
            rows.append({"Year": int(w["Year"]), "Round": int(w["Round"]),
                         "Event": w["EventName"], "Winner": w["Driver"],
                         "Grid": int(w["grid"]) if pd.notna(w["grid"]) else None,
                         "Moment": moment, "Model": model, "P_win": float(w["P_win"]),
                         "Rank": int((part["P_win"] > w["P_win"]).sum()) + 1,
                         "LogLoss": float(np.mean(row_log_loss(part["P_win"],
                                                               part["Win"])))})
    df = pd.DataFrame(rows)
    if df.empty:
        return f"# Replays of {title}\n\nNo replays.\n"
    models = list(dict.fromkeys(df["Model"]))
    n = df[["Year", "Round"]].drop_duplicates().shape[0]
    lines = [f"# Replays of {title}", "",
             f"{n} races, 2019-2025. Every model was trained only on races before each one "
             "and saw none of its results. These races are a hand-picked group, so a model "
             "that does well here can still lose on the others: read this next to the full "
             "48-race backtest (reports/opt_report.md, reports/validation.md), never "
             "instead of it.", "", "## Averages over these races", "",
             "| Moment | Model | Mean P(win) of the winner | Median rank of the winner "
             "| Winner in top 3 | Mean race win log loss |", "|---|---|---|---|---|---|"]
    for moment in MOMENTS:
        for model in models:
            part = df[(df["Moment"] == moment) & (df["Model"] == model)]
            if part.empty:
                continue
            lines.append(f"| {MOMENT_TEXT[moment]} | {model} | {part['P_win'].mean():.1%} | "
                         f"{part['Rank'].median():.0f} | {(part['Rank'] <= 3).mean():.0%} | "
                         f"{part['LogLoss'].mean():.4f} |")
    quali = df[df["Moment"] == "quali"]
    lines += ["", "## Race by race, after qualifying", "",
              "| Race | Winner | Grid | " + " | ".join(f"{m}: P(win) (rank)" for m in models)
              + " |", "|" + "---|" * (3 + len(models))]
    for (year, rnd), part in quali.groupby(["Year", "Round"], sort=True):
        first = part.iloc[0]
        cells = []
        for model in models:
            r = part[part["Model"] == model]
            cells.append("" if r.empty else f"{r['P_win'].iloc[0]:.1%} ({r['Rank'].iloc[0]})")
        lines.append(f"| {year} {first['Event']} | {first['Winner']} | {first['Grid']} | "
                     + " | ".join(cells) + " |")
    return "\n".join(lines) + "\n"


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
            truth = race[["DriverId", "TeamId", "grid", "Finish", "Win", "Podium", "DNF",
                          "Year", "Round", "EventName"]]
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
    parser.add_argument("--dataset", type=Path)
    parser.add_argument("--year", type=int)
    parser.add_argument("--event", help="round number or name")
    parser.add_argument("--models", nargs="+", default=list(DEFAULT_MODELS))
    parser.add_argument("--out", type=Path, default=None)
    parser.add_argument("--list-exceptions", action="store_true",
                        help=f"print the races won from grid >= {EXCEPTION_GRID} as JSON")
    parser.add_argument("--min-grid", type=int, default=EXCEPTION_GRID)
    parser.add_argument("--max-grid", type=int, default=None)
    parser.add_argument("--wet", action="store_true", help="only wet races")
    parser.add_argument("--name", default="exceptions",
                        help="summary file: reports/replay_<name>.md")
    parser.add_argument("--title", default=None, help="summary title")
    parser.add_argument("--summary", nargs="+", type=Path, metavar="CSV",
                        help="combine replay CSVs into reports/replay_exceptions.md")
    args = parser.parse_args(argv)
    if args.summary:
        tables = [pd.read_csv(p) for p in sorted(args.summary)]
        text = summarise(tables, args.title) if args.title else summarise(tables)
        target = SUMMARY.with_name(f"replay_{args.name}.md")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
        print(text)
        return 0
    if args.dataset is None:
        parser.error("--dataset is required")
    data = pd.read_parquet(args.dataset)
    if args.list_exceptions:
        print(json.dumps(exceptions(data, args.min_grid, max_grid=args.max_grid,
                                    wet=args.wet)))
        return 0
    if args.year is None or args.event is None:
        parser.error("--year and --event are required for one replay")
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
