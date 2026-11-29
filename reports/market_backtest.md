# Engine vs betting market (Polymarket), out of sample

2024-2025: 48 races, 17 with a verified Polymarket race-winner market (data/markets/polymarket.csv). Engine = walk-forward (trained only on earlier races). Market = last price before the moment's cutoff (before the weekend: start - 3 days; after practice: start - 36 h; after qualifying: start - 1 h, almost the closing line), Shin de-vigged. Both renormalised over the same drivers. Polymarket is a prediction market, not a bookmaker. Lower log loss / Brier is better. Start times from Jolpica's schedule (UTC); 0 race(s) without one were skipped; a market whose top price was already >= 98.5% at the cutoff (settled) is never used.

## Accuracy

| Moment | Model | Races | Win LL (engine / market) | Winner LL (engine / market) | Brier (engine / market) | Favourite won (engine / market) | Win LL diff 95% CI | DM p (engine better) |
|---|---|---|---|---|---|---|---|---|
| pre | B0 grid slot | 17 | 0.1550 / 0.1271 | 2.011 / 1.559 | 0.0465 / 0.0394 | 24% / 35% | [+0.0018, +0.0521] | 0.971 |
| pre | M1 stagewise | 17 | 0.1375 / 0.1271 | 1.749 / 1.559 | 0.0411 / 0.0394 | 29% / 35% | [-0.0082, +0.0291] | 0.844 |
| pre | U1 tuned | 17 | 0.1424 / 0.1271 | 1.831 / 1.559 | 0.0421 / 0.0394 | 29% / 35% | [-0.0038, +0.0344] | 0.925 |
| practice | B0 grid slot | 17 | 0.2200 / 0.1258 | 3.176 / 1.542 | 0.0537 / 0.0388 | 0% / 35% | [+0.0664, +0.1210] | 1.000 |
| practice | M1 stagewise | 17 | 0.1371 / 0.1258 | 1.741 / 1.542 | 0.0411 / 0.0388 | 29% / 35% | [-0.0112, +0.0325] | 0.826 |
| practice | U1 tuned | 17 | 0.1364 / 0.1258 | 1.740 / 1.542 | 0.0402 / 0.0388 | 41% / 35% | [-0.0135, +0.0337] | 0.796 |
| quali | B0 grid slot | 17 | 0.1011 / 0.0870 | 1.215 / 0.971 | 0.0294 / 0.0276 | 65% / 53% | [-0.0028, +0.0302] | 0.937 |
| quali | M1 stagewise | 17 | 0.1097 / 0.0870 | 1.313 / 0.971 | 0.0342 / 0.0276 | 47% / 53% | [+0.0065, +0.0397] | 0.990 |
| quali | U1 tuned | 17 | 0.0967 / 0.0870 | 1.145 / 0.971 | 0.0292 / 0.0276 | 65% / 53% | [-0.0088, +0.0294] | 0.826 |

## Paper betting (quarter Kelly, StakePolicy defaults; no money)

| Moment | Model | Races bet | Bets | Staked (bankroll units) | Profit | ROI | Mean CLV |
|---|---|---|---|---|---|---|---|
| pre | B0 grid slot | 17 | 46 | 0.707 | +0.472 | +66.8% | +25.0% |
| pre | M1 stagewise | 17 | 42 | 0.577 | +0.168 | +29.0% | +46.1% |
| pre | U1 tuned | 17 | 48 | 0.651 | +0.164 | +25.2% | +32.4% |
| practice | B0 grid slot | 9 | 12 | 0.193 | -0.193 | -100.0% | -17.3% |
| practice | M1 stagewise | 17 | 42 | 0.635 | -0.160 | -25.2% | +37.9% |
| practice | U1 tuned | 17 | 39 | 0.629 | -0.154 | -24.5% | +26.5% |
| quali | B0 grid slot | 16 | 21 | 0.377 | -0.117 | -31.1% | +1.1% |
| quali | M1 stagewise | 17 | 36 | 0.567 | -0.332 | -58.7% | +2.2% |
| quali | U1 tuned | 17 | 34 | 0.518 | -0.161 | -31.1% | +1.5% |

Positive CLV = the odds taken were better than the closing odds (the usual sign of a real edge); ROI over a few dozen races is mostly luck.

## Race by race (after qualifying, U1)

| Race | Winner LL (engine / market) |
|---|---|
| 2025 Australia | 0.80 / 0.98 |
| 2025 China | 0.79 / 0.76 |
| 2025 Japan | 0.76 / 1.24 |
| 2025 Bahrain | 0.77 / 0.38 |
| 2025 Saudi Arabia | 1.57 / 0.88 |
| 2025 Miami | 3.21 / 1.84 |
| 2025 Emilia Romagna | 1.55 / 1.59 |
| 2025 Monaco | 0.78 / 0.60 |
| 2025 Canada | 0.78 / 1.49 |
| 2025 Austria | 0.76 / 0.40 |
| 2025 Great Britain | 2.29 / 1.61 |
| 2025 Belgium | 1.55 / 1.00 |
| 2025 Hungary | 2.24 / 1.26 |
| 2025 Netherlands | 0.77 / 0.51 |
| 2025 Azerbaijan | 0.53 / 0.41 |
| 2025 Singapore | 0.76 / 1.05 |
| 2025 United States | 0.74 / 0.50 |
