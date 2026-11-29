"""Engine vs the betting market, out of sample, on every 2024-2025 race with a market.

    python -m pitwall.market.backtest index --dataset D        # find + verify Polymarket events
    python -m pitwall.market.backtest run --dataset D [--models ...]

Market: Polymarket race-winner events (a prediction market: crowd prices, not bookmaker
odds). Each event is matched to a race by date (+-3 days) and verified by matching at
least MIN_MATCHED of its outcomes to that race's drivers; the verified slugs are written
to data/markets/polymarket.csv so anyone can audit them.

Fairness (all in the market's favour, never the engine's):
- the market price used is the last one STRICTLY before the moment's cutoff (pre: race
  start - 3 days; practice: start - 36 h; quali: start - 1 h, almost the closing price,
  when the market also knows penalties, late weather and the final grid);
- vig removed per book (Shin), then engine and market are renormalised over the same
  drivers; a race whose winner has no market price is skipped (and counted);
- engine probabilities are walk-forward: every model is trained only on earlier races.

Paper betting (no money): quarter Kelly with the project's StakePolicy at the moment's
price, settled on the result; closing line value = odds taken / closing odds - 1, with
the closing price the last one before the start.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import re
import unicodedata
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from ..predict.backtest import walk_forward
from ..predict.dataset import MOMENTS
from ..predict.metrics import paired_bootstrap
from ..predict.pipeline import model_factories
from ..predict.significance import diebold_mariano
from .compare import latest_prices
from .odds import devig
from .sources import GAMMA_URL, POLYMARKET_INDEX, PolymarketSource, Roster
from .staking import StakePolicy, stakes

SEASONS = (2024, 2025)
CUTOFF = {"pre": pd.Timedelta(days=3), "practice": pd.Timedelta(hours=36),
          "quali": pd.Timedelta(hours=1)}
CLOSE = pd.Timedelta(minutes=1)
WINDOW_BEFORE = dt.timedelta(days=5)   # price history fetched for this window (the CLOB
WINDOW_AFTER = dt.timedelta(hours=1)   # API needs startTs/endTs; prices after the cutoff
                                       # are fetched but never used: latest_prices guards it)
MIN_MATCHED = 10
SETTLED = 0.985              # a price this high before the cutoff: the market had settled
REPORT = Path("reports/market_backtest.md")
EPS = 1e-9
BEST_U1 = {"l2": 0.3, "smooth": 3.0, "monotone": True, "decay": None, "archetype": False,
           "overtake": False}       # reports/best_checkpoint.json (Phase 18 optimiser)
MODELS = ("U1 tuned", "M1 stagewise", "B0 grid slot")


# ---------- races and their markets ----------
def race_table(data: pd.DataFrame, seasons: Sequence[int] = SEASONS,
               starts: dict[tuple[int, int], pd.Timestamp] | None = None) -> pd.DataFrame:
    """One row per race: RaceId, Year, Round, EventName, Start (UTC).

    The real start time comes from `starts` ((year, round) -> UTC start, e.g.
    schedule_starts()); a race without one gets Start = NaT and is SKIPPED: guessing a time
    (the old 13:00 UTC default) put the cutoff after the finish of the Asian and Australian
    races and leaked the settled market price into the comparison.
    """
    races = (data[data["Year"].isin(list(seasons))]
             .drop_duplicates("RaceId").sort_values("Date").copy())
    known = starts or {}
    races["Start"] = [known.get((int(y), int(r)), pd.NaT)
                      for y, r in zip(races["Year"], races["Round"])]
    races["Start"] = pd.to_datetime(races["Start"], utc=True)
    return races[["RaceId", "Year", "Round", "EventName", "Start"]].reset_index(drop=True)


def schedule_starts(seasons: Sequence[int] = SEASONS,
                    client: Any = None) -> dict[tuple[int, int], pd.Timestamp]:
    """(year, round) -> race start in UTC, from Jolpica's schedule (date + time)."""
    if client is None:
        from ..sources.jolpica import JolpicaClient
        client = JolpicaClient()
    out = {}
    for year in seasons:
        for race in client.get_schedule(year):
            time = str(race.get("Time") or "")
            if race.get("Date") and re.match(r"^\d{1,2}:\d{2}", time):
                out[(int(year), int(race["Round"]))] = pd.Timestamp(
                    f"{race['Date']} {time.rstrip('Z')}", tz="UTC")
    return out


def roster_for(data: pd.DataFrame, race_id: int) -> Roster:
    rows = data[(data["RaceId"] == race_id)].drop_duplicates("DriverId")
    return Roster(dict(zip(rows["DriverId"].astype(str), rows["Driver"].astype(str))))


def _plain(text: str) -> str:
    return unicodedata.normalize("NFKD", str(text)).encode("ascii", "ignore").decode().lower()


def find_slug(source: PolymarketSource, race: pd.Series, roster: Roster) -> str | None:
    """The race-winner event of this race, verified by date and driver names."""
    name = _plain(race["EventName"]).replace("grand prix", "").strip()
    found: dict[str, dict[str, Any]] = {}
    for query in (f"{race['EventName']} winner", f"F1 {name} Grand Prix winner"):
        hits = source.http.get(f"{GAMMA_URL}/public-search",
                               {"q": query, "events_status": "closed",
                                "limit_per_type": 20}, 86400.0) or {}
        for event in hits.get("events", []) if isinstance(hits, dict) else []:
            found.setdefault(str(event.get("slug")), event)
    best, best_n = None, 0
    for slug, event in found.items():
        end = pd.to_datetime(event.get("endDate"), utc=True, errors="coerce")
        title = _plain(event.get("title", "")) + " " + slug
        if (pd.isna(end) or abs((end - race["Start"]).days) > 3 or "winner" not in title
                or any(w in title for w in ("indy", "nascar", "chevrolet", "constructor",
                                            "pole", "sprint", "podium", "fastest"))):
            continue
        detail = source.http.get(f"{GAMMA_URL}/events/slug/{slug}", {}, 86400.0) or {}
        markets = detail.get("markets", []) if isinstance(detail, dict) else []
        names = [m.get("groupItemTitle") or m.get("question", "") for m in markets]
        matched = len({roster.match(_question_name(n)) for n in names} - {None})
        if matched > best_n:
            best, best_n = slug, matched
    return best if best_n >= MIN_MATCHED else None


def _question_name(text: str) -> str:
    hit = re.match(r"\s*Will\s+(.+?)\s+win\b", text or "", re.IGNORECASE)
    return hit.group(1) if hit else str(text)


def build_index(data: pd.DataFrame, path: Path = POLYMARKET_INDEX,
                source: PolymarketSource | None = None,
                starts: dict[tuple[int, int], pd.Timestamp] | None = None) -> pd.DataFrame:
    """Find and verify the event of every race; write the auditable index CSV."""
    source = source or PolymarketSource()
    rows = []
    for race in race_table(data, starts=starts).itertuples(index=False):
        if pd.isna(race.Start):
            continue
        series = pd.Series(race._asdict())
        slug = find_slug(source, series, roster_for(data, race.RaceId))
        rows.append({"year": race.Year, "round": race.Round, "event": race.EventName,
                     "event_slug": slug or ""})
    table = pd.DataFrame(rows)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        handle.write("# year,round,event_slug  (verified by date and >= "
                     f"{MIN_MATCHED} matched drivers: pitwall.market.backtest index)\n")
        writer = csv.writer(handle)
        writer.writerow(["year", "round", "event_slug"])
        for r in rows:
            if r["event_slug"]:
                writer.writerow([r["year"], r["round"], r["event_slug"]])
    return table


# ---------- the comparison ----------
def market_probs(prices: pd.DataFrame, cutoff: pd.Timestamp) -> pd.DataFrame:
    """DriverId, p_market (Shin de-vigged), odds (1 / price) from the last prices before
    the cutoff."""
    last = latest_prices(prices, "win", cutoff)
    if len(last) < 3 or (1.0 / last["Odds"]).max() >= SETTLED:
        # too few prices, or the market had already settled (the race was over): a price
        # that knows the result must never be compared with a forecast
        return pd.DataFrame(columns=["DriverId", "p_market", "odds"])
    fair = devig(last["Odds"].to_numpy(float), "shin", 1)
    return pd.DataFrame({"DriverId": last["DriverId"].to_numpy(), "p_market": fair,
                         "odds": last["Odds"].to_numpy(float)})


def compare_race(engine: pd.DataFrame, prices: pd.DataFrame, cutoff: pd.Timestamp,
                 close: pd.Timestamp) -> pd.DataFrame | None:
    """Engine vs market for one race at one moment, over the drivers both price."""
    snap = market_probs(prices, cutoff)
    if snap.empty:
        return None
    closing = market_probs(prices, close)[["DriverId", "odds"]].rename(
        columns={"odds": "close_odds"})
    rows = engine[["RaceId", "DriverId", "Driver", "P_win", "Win"]].merge(snap, on="DriverId")
    if rows.empty or rows["Win"].sum() != 1:
        return None                          # the winner had no market price: skipped
    rows = rows.merge(closing, on="DriverId", how="left")
    rows["p_engine"] = rows["P_win"] / rows["P_win"].sum()
    rows["p_market"] = rows["p_market"] / rows["p_market"].sum()
    return rows


def paper_bets(rows: pd.DataFrame, policy: StakePolicy) -> dict[str, float]:
    """Quarter-Kelly paper stakes on one race: staked, profit, stake-weighted CLV."""
    stake = stakes(rows["p_engine"].to_numpy(float), rows["p_market"].to_numpy(float),
                   rows["odds"].to_numpy(float), policy)
    won = rows["Win"].to_numpy(float)
    profit = float(np.sum(stake * (won * rows["odds"].to_numpy(float) - 1.0)))
    close = rows["close_odds"].fillna(rows["odds"]).to_numpy(float)
    clv = (rows["odds"].to_numpy(float) / close - 1.0)
    return {"staked": float(stake.sum()), "profit": profit, "bets": int((stake > 0).sum()),
            "clv": float(np.sum(stake * clv) / stake.sum()) if stake.sum() > 0 else 0.0}


def _losses(rows: pd.DataFrame, column: str) -> dict[str, float]:
    p = np.clip(rows[column].to_numpy(float), EPS, 1 - EPS)
    y = rows["Win"].to_numpy(float)
    return {"binary": float(np.mean(-(y * np.log(p) + (1 - y) * np.log(1 - p)))),
            "winner": float(-np.log(p[y == 1][0])), "brier": float(np.mean((p - y) ** 2)),
            "hit": float(rows.loc[rows[column].idxmax(), "Win"] == 1)}


def run(data: pd.DataFrame, models: Sequence[str] = MODELS,
        source: PolymarketSource | None = None, policy: StakePolicy | None = None,
        starts: dict[tuple[int, int], pd.Timestamp] | None = None
        ) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Per (race, moment, model) scores, and the paper-betting rows."""
    source = source or PolymarketSource()
    policy = policy or StakePolicy()
    factories = model_factories(2, {"u1": BEST_U1})
    races = race_table(data, starts=starts)
    prices = {}
    for race in races.itertuples(index=False):
        if pd.notna(race.Start) and source.slug_for(int(race.Year), int(race.Round)):
            start = race.Start.to_pydatetime()
            prices[race.RaceId] = source.get_prices(
                int(race.Year), int(race.Round), roster_for(data, race.RaceId),
                start=start - WINDOW_BEFORE, end=start + WINDOW_AFTER)
    starts = dict(zip(races["RaceId"], races["Start"]))
    scores, bets = [], []
    for moment in MOMENTS:
        preds = walk_forward([factories[m]() for m in models], data, moment, SEASONS)
        for (model, race_id), engine in preds.groupby(["Model", "RaceId"]):
            book = prices.get(race_id)
            if book is None or book.empty:
                continue
            start = starts[race_id]
            rows = compare_race(engine, book, start - CUTOFF[moment], start - CLOSE)
            if rows is None:
                continue
            base = {"RaceId": race_id, "Moment": moment, "Model": model,
                    "Event": f"{engine['Year'].iloc[0]} {engine['EventName'].iloc[0]}"}
            e, mk = _losses(rows, "p_engine"), _losses(rows, "p_market")
            scores.append(base | {f"engine_{k}": v for k, v in e.items()}
                          | {f"market_{k}": v for k, v in mk.items()})
            bets.append(base | paper_bets(rows, policy))
    return pd.DataFrame(scores), pd.DataFrame(bets)


def render(scores: pd.DataFrame, bets: pd.DataFrame, n_races: int, n_markets: int,
           no_start: int = 0) -> str:
    lines = ["# Engine vs betting market (Polymarket), out of sample", "",
             f"2024-2025: {n_races} races, {n_markets} with a verified Polymarket race-winner "
             "market (data/markets/polymarket.csv). Engine = walk-forward (trained only on "
             "earlier races). Market = last price before the moment's cutoff (before the "
             "weekend: start - 3 days; after practice: start - 36 h; after qualifying: "
             "start - 1 h, almost the closing line), Shin de-vigged. Both renormalised over "
             "the same drivers. Polymarket is a prediction market, not a bookmaker. Lower "
             "log loss / Brier is better. Start times from Jolpica's schedule (UTC); "
             f"{no_start} race(s) without one were skipped; a market whose top price was "
             f"already >= {SETTLED:.1%} at the cutoff (settled) is never used.", ""]
    if scores.empty:
        return "\n".join(lines + ["No race had usable market prices."]) + "\n"
    lines += ["## Accuracy", "",
              "| Moment | Model | Races | Win LL (engine / market) | Winner LL (engine / "
              "market) | Brier (engine / market) | Favourite won (engine / market) | "
              "Win LL diff 95% CI | DM p (engine better) |",
              "|---|---|---|---|---|---|---|---|---|"]
    for moment in MOMENTS:
        for model, part in scores[scores["Moment"] == moment].groupby("Model", sort=False):
            a = part.set_index("RaceId")["engine_binary"]
            b = part.set_index("RaceId")["market_binary"]
            boot = paired_bootstrap(a, b)
            dm = diebold_mariano((a - b).to_numpy(float)) if len(part) > 2 else None
            lines.append(
                f"| {moment} | {model} | {len(part)} | {a.mean():.4f} / {b.mean():.4f} | "
                f"{part['engine_winner'].mean():.3f} / {part['market_winner'].mean():.3f} | "
                f"{part['engine_brier'].mean():.4f} / {part['market_brier'].mean():.4f} | "
                f"{part['engine_hit'].mean():.0%} / {part['market_hit'].mean():.0%} | "
                f"[{boot.low:+.4f}, {boot.high:+.4f}] | "
                f"{'' if dm is None else f'{dm.p_better:.3f}'} |")
    lines += ["", "## Paper betting (quarter Kelly, StakePolicy defaults; no money)", "",
              "| Moment | Model | Races bet | Bets | Staked (bankroll units) | Profit | ROI | "
              "Mean CLV |", "|---|---|---|---|---|---|---|---|"]
    for moment in MOMENTS:
        for model, part in bets[bets["Moment"] == moment].groupby("Model", sort=False):
            staked, profit = part["staked"].sum(), part["profit"].sum()
            used = part[part["staked"] > 0]
            clv = (np.average(used["clv"], weights=used["staked"]) if len(used) else 0.0)
            lines.append(f"| {moment} | {model} | {len(used)} | {int(part['bets'].sum())} | "
                         f"{staked:.3f} | {profit:+.3f} | "
                         f"{(profit / staked if staked else 0):+.1%} | {clv:+.1%} |")
    lines += ["", "Positive CLV = the odds taken were better than the closing odds (the "
              "usual sign of a real edge); ROI over a few dozen races is mostly luck.", "",
              "## Race by race (after qualifying, U1)", "",
              "| Race | Winner LL (engine / market) |", "|---|---|"]
    q = scores[(scores["Moment"] == "quali") & (scores["Model"] == scores["Model"].iloc[0])]
    lines += [f"| {r.Event} | {r.engine_winner:.2f} / {r.market_winner:.2f} |"
              for r in q.itertuples(index=False)]
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="pitwall.market.backtest")
    sub = parser.add_subparsers(dest="command", required=True)
    idx = sub.add_parser("index")
    idx.add_argument("--dataset", type=Path, required=True)
    rn = sub.add_parser("run")
    rn.add_argument("--dataset", type=Path, required=True)
    rn.add_argument("--models", nargs="+", default=list(MODELS))
    args = parser.parse_args(argv)
    data = pd.read_parquet(args.dataset)
    starts = schedule_starts()
    if args.command == "index":
        table = build_index(data, starts=starts)
        print(table.to_string(index=False))
        print(f"\n{(table['event_slug'] != '').sum()} of {len(table)} races matched.")
        return 0
    scores, bets = run(data, args.models, starts=starts)
    races = race_table(data, starts=starts)
    n_markets = sum(bool(PolymarketSource().slug_for(int(r.Year), int(r.Round)))
                    for r in races.itertuples())
    text = render(scores, bets, len(races), n_markets, int(races["Start"].isna().sum()))
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(text, encoding="utf-8")
    scores.to_csv(REPORT.with_suffix(".csv"), index=False)
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
