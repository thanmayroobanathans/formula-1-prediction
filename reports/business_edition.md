# Business edition: licence-clean predictions, measured

**Question.** Can the paid product run on commercially licensed data only (f1db, CC BY 4.0,
plus feeds you hold a licence for) without losing accuracy against the current engine,
which also reads Jolpica (CC BY-NC-SA 4.0), OpenF1 (non-commercial) and Open-Meteo's free
tier (non-commercial)?

**Answer: yes. On 2025 the licence-clean engine is on par, and slightly better before the weekend.**

## Walk-forward backtest, 2025 (24 races, win log-loss, lower is better)

Clean = dataset built from f1db only (`build_dataset(F1dbLoader(), None, None)`), the models
in production (`reports/final_config.json`), and the same walk-forward settings as
`reports/validation.md` (refit every 2 races, training from 2018).

| Moment | Production model | Current engine (`validation.md`) | Licence-clean | Difference |
|---|---|---|---|---|
| pre | M1 stagewise | 0.1272 | **0.1268** | -0.0004 |
| practice | M1 stagewise | 0.1266 | 0.1268 | +0.0002 |
| quali | B0 grid slot | 0.0960 | **0.0960** | 0.0000 |

Full clean run (B0 / B1 / M1 stagewise, all moments):

| Moment | Model | Win LL | Podium LL | Points LL | RPS | Winner hit | Podium overlap |
|---|---|---|---|---|---|---|---|
| pre | B0 grid slot | 0.1394 | 0.2636 | 0.5861 | 0.1401 | 29% | 60% |
| pre | B1 logistic | 0.1415 | 0.2674 | 0.5458 | 0.1328 | 21% | 67% |
| pre | **M1 stagewise** | **0.1268** | **0.2412** | 0.5345 | 0.1290 | 38% | 65% |
| practice | M1 stagewise | 0.1268 | 0.2412 | 0.5345 | 0.1290 | 38% | 65% |
| quali | **B0 grid slot** | **0.0960** | 0.2095 | 0.5044 | 0.1176 | 67% | 75% |
| quali | M1 stagewise | 0.0993 | **0.2061** | **0.4842** | **0.1154** | 54% | 72% |

**Why there is no loss.** As `reports/phase16_decision.md` already notes, the dataset used
in CI has very little OpenF1 practice data, and the after-qualifying champion (B0) only
needs the grid. The non-commercial sources were adding licence risk, not accuracy.

## The one real gap, and the fix

f1db publishes a race weekend *after the race*. On Saturday evening the licence-clean
engine therefore has no qualifying, so the most accurate moment ('quali', win LL 0.096 vs
0.127 before the weekend) could not run. `pitwall/sources/licensed_weekend.py` fills exactly
that gap from `weekend/`, licence-checked by the ingest layer (`ingest/`, pitwall-ingest):
no `license.json` or a non-commercial licence means no prediction. f1db takes over as soon
as it has the data. A dry run for 2026 round 23 (test grid, not saved) produced a quali
prediction with `sources = ["f1db", "weekend-feed"]` and `commercial_ok = true`.

## What this does not claim

- Not "the best engine" and not guaranteed profit. Against bookmaker or exchange prices,
  profit depends on the margin and the market; see `reports/market_backtest.md` and only
  trust paper trading over a full season. The gate (`reports/validation.md`) still decides
  every model change.
- Weather: the clean dataset has no forecast features (`has_forecast = 0`), and neither did
  the measured production run in effect. A commercial forecast (paid API or ERA5 history
  via `ingest/`) is a candidate for a later phase and must pass the gate first.
- Typing a grid in by hand from an official classification is a legal question; see
  `weekend/README.md`.

Reproduce: `python examples/backtest_clean_2025.py`.
