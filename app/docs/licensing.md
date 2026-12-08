# Licensing: why this is a non-commercial preview

*Engineering notes, not legal advice. Talk to a lawyer and a CA before launch.*

**Status (2026-12-01):** the owner approved building the paid funnel. **Data-licence clearance is not granted**: nothing may be published commercially until `PITWALL_LICENCE_CLEARED` lists the cleared sources. `--commercial-safe` strips weather / OpenF1-derived display fields but does not clear a licence; the safe path is a model trained without those feeds.

## 1. Data licences block any commercial use today
| Source | Licence | Paid use |
|---|---|---|
| OpenF1 | CC BY-NC-SA 4.0 | **Non-commercial.** Needs written permission, or drop it. |
| Open-Meteo (free tier) | non-commercial | Needs their paid plan, or another weather source. |
| Jolpica / Ergast | check current terms | Verify before launch. |
| f1db | CC BY 4.0 | OK with attribution. |

`fan_publish` **fails closed**: it refuses to send anything until `PITWALL_LICENCE_CLEARED`
(repo variable) lists every source the snapshots depend on (`openf1`, `open-meteo`). Every
snapshot carries a `licence` block naming those sources. Do not set the variable until you
hold the permission in writing.

## 2. Public records leak the grid
`predictions/*.json` and `docs/data/briefing.json` are public. The Pages site reveals full pages only 26 hours after race day, but the raw files still expose the matrix. With the free model this is no longer a paywall concern. (Superseded: forecasts are now public by design.)

## 3. Honesty rules the product keeps
- After qualifying the live model is the grid-slot baseline (B0). The scorecard shows
  "same as the baseline" rather than hiding it. Do not market it as beating the grid.
- What-if coefficients are **assumed, not fitted** and are labelled as such in the UI.
- Tyre-degradation takeaways are not produced yet; the card lists them as "not yet measured".
- Intervals are Monte Carlo error only; model uncertainty is stated as not estimated.

## 4. Before launch
Written data permissions; a lawyer/CA if you ever take money beyond voluntary support (tax, trademarks). The site export only includes licence-clean records. No betting content, ever.


## Licence-clean mode (`--licence-clean`)

`pitwall-f1 predict ... --licence-clean` reads **only f1db (CC BY 4.0)**: calendar,
results and qualifying come from the f1db release (`pitwall/sources/f1db_results.py`),
and nothing is requested from Jolpica, OpenF1 or Open-Meteo. The model is refitted from
those rows each run, so no non-commercial data reaches it. The record carries
`licence_mode: "clean"`, `sources: ["f1db"]`, and the exporter then reports
`commercial_ok: true`. In the repository set the variable `LICENCE_CLEAN=true` and the
`predict` workflow uses it.

What you give up, honestly: no practice-pace stage (`practice` is unavailable), no weather
or safety-car inputs (neutral defaults), and f1db may lag a race by hours. The quali stage
already equals the grid-slot baseline, so it is unchanged. Remaining caveats: old records
and `reports/` backtests built with OpenF1/Open-Meteo/Jolpica stay non-clean and must not
be sold; the cached backtest parquet used for calibration was built with them, so re-run
`train` in clean mode before claiming accuracy numbers; this is a data-source change, not
legal advice - confirm f1db attribution is shown and get a lawyer to review.


## Update: free and open (no sales)

The site no longer sells anything. All forecasts are free, and an optional voluntary support link
(a gift that buys no access) may be shown. Only licence-clean records are exported to the site
(`fan_export build --clean-only`), and race results for the receipts come from f1db, so no
OpenF1, Open-Meteo or Jolpica data is used. Donations are still money received, so the safest rule
remains: do not add a non-commercial source (OpenF1, Open-Meteo free tier) back unless its owner
gives written permission. The f1db credit (CC BY 4.0) appears in the footer and on the
Non-affiliation and credits page.
