# How good is it?

**In plain words.** Before the weekend and after practice, the model's win odds have been measurably
better than the simple "follow the grid" rule over 48 past races. After qualifying, the grid is very
hard to beat, so the model follows it and says so. Every live forecast is saved before the race and
graded afterwards: see [the receipts](track-record.md). One race proves nothing; the record grows
each weekend, misses included.

<details class="hood" markdown="1"><summary>ENGINE TELEMETRY / UNDER THE HOOD</summary>

The honest answer, as of 30 November 2026. Scores are **log loss** (lower is better; see the
[fan guide](fan-guide.md)). "× grid" compares each model with the simple *follow the grid*
rule: above 1.00 is better.

## On 48 races of 2024–2025, each predicted using only earlier races

| Moment | Best model | Its score | Simple rule | × grid | Clearly better? |
|---|---|---|---|---|---|
| Before the weekend | M1 stagewise | 0.134 | 0.147 | 1.10× | Nearly |
| After practice | M1 stagewise | 0.134 | 0.204 | 1.52× | **Yes** |
| After qualifying | U1 | 0.105 | 0.111 | 1.06× | Not yet |

After qualifying the starting grid is very hard to beat: the best model is about 6% better on
average, but over 48 races that cannot yet be told apart from luck, so the official
after-qualifying forecast still follows the grid.

## Against the betting market

Compared with Polymarket's race-winner prices on 17 races of 2025 (the market's last price
before each forecast; at qualifying, an hour before the start), the market was a little sharper
at every moment — but no gap was large enough to be clear over so few races.

| Moment | pitwall-f1 (U1) | Market |
|---|---|---|
| Before the weekend | 0.142 | 0.127 |
| After practice | 0.136 | 0.126 |
| After qualifying | 0.097 | 0.087 |

## Why not "100 times better"?

Because races contain real chance — collisions, failures, safety cars, rain. Even a perfect
forecaster would sometimes give the winner 10% or less. The realistic aim is honest odds and a
steady edge over simple rules, not certainty.

Full figures with confidence intervals: [validation](https://github.com/thanmayroobanathans/formula-1-prediction/blob/main/reports/validation.md),
[single-model search](https://github.com/thanmayroobanathans/formula-1-prediction/blob/main/reports/opt_report.md),
[market comparison](https://github.com/thanmayroobanathans/formula-1-prediction/blob/main/reports/market_backtest.md).

</details>
