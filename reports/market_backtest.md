# Engine vs betting market (Polymarket), out of sample

2024-2025: 48 races, 17 with a verified Polymarket race-winner market (data/markets/polymarket.csv). Engine = walk-forward (trained only on earlier races). Market = last price before the moment's cutoff (before the weekend: start - 3 days; after practice: start - 36 h; after qualifying: start - 1 h, almost the closing line), Shin de-vigged. Both renormalised over the same drivers. Polymarket is a prediction market, not a bookmaker. Lower log loss / Brier is better.

## Accuracy

| Moment | Model | Races | Win LL (engine / market) | Winner LL (engine / market) | Brier (engine / market) | Favourite won (engine / market) | Win LL diff 95% CI | DM p (engine better) |
|---|---|---|---|---|---|---|---|---|
| pre | B0 grid slot | 17 | 0.1550 / 0.1272 | 2.011 / 1.560 | 0.0465 / 0.0394 | 24% / 35% | [+0.0013, +0.0524] | 0.970 |
| pre | M1 stagewise | 17 | 0.1375 / 0.1272 | 1.749 / 1.560 | 0.0411 / 0.0394 | 29% / 35% | [-0.0085, +0.0293] | 0.839 |
| pre | U1 tuned | 17 | 0.1424 / 0.1272 | 1.831 / 1.560 | 0.0421 / 0.0394 | 29% / 35% | [-0.0042, +0.0346] | 0.921 |
| practice | B0 grid slot | 17 | 0.2200 / 0.1245 | 3.176 / 1.518 | 0.0537 / 0.0387 | 0% / 41% | [+0.0688, +0.1216] | 1.000 |
| practice | M1 stagewise | 17 | 0.1371 / 0.1245 | 1.741 / 1.518 | 0.0411 / 0.0387 | 29% / 41% | [-0.0095, +0.0337] | 0.855 |
| practice | U1 tuned | 17 | 0.1364 / 0.1245 | 1.740 / 1.518 | 0.0402 / 0.0387 | 41% / 41% | [-0.0119, +0.0346] | 0.827 |
| quali | B0 grid slot | 17 | 0.1011 / 0.0705 | 1.215 / 0.787 | 0.0294 / 0.0224 | 65% / 59% | [+0.0126, +0.0469] | 0.998 |
| quali | M1 stagewise | 17 | 0.1097 / 0.0705 | 1.313 / 0.787 | 0.0342 / 0.0224 | 47% / 59% | [+0.0176, +0.0626] | 0.998 |
| quali | U1 tuned | 17 | 0.0967 / 0.0705 | 1.145 / 0.787 | 0.0292 / 0.0224 | 65% / 59% | [+0.0076, +0.0460] | 0.990 |

## Paper betting (quarter Kelly, StakePolicy defaults; no money)

| Moment | Model | Races bet | Bets | Staked (bankroll units) | Profit | ROI | Mean CLV |
|---|---|---|---|---|---|---|---|
| pre | B0 grid slot | 17 | 46 | 0.705 | +0.489 | +69.4% | +30.6% |
| pre | M1 stagewise | 17 | 43 | 0.586 | +0.174 | +29.8% | +54.1% |
| pre | U1 tuned | 17 | 47 | 0.634 | +0.183 | +28.8% | +33.6% |
| practice | B0 grid slot | 10 | 15 | 0.251 | -0.251 | -100.0% | -53.9% |
| practice | M1 stagewise | 17 | 43 | 0.642 | +0.451 | +70.2% | +77.9% |
| practice | U1 tuned | 17 | 45 | 0.661 | +0.377 | +57.0% | +63.2% |
| quali | B0 grid slot | 13 | 18 | 0.311 | -0.171 | -55.0% | +3.3% |
| quali | M1 stagewise | 14 | 29 | 0.470 | -0.299 | -63.5% | +3.3% |
| quali | U1 tuned | 14 | 28 | 0.429 | -0.192 | -44.7% | +3.7% |

Positive CLV = the odds taken were better than the closing odds (the usual sign of a real edge); ROI over a few dozen races is mostly luck.

## Race by race (after qualifying, U1)

| Race | Winner LL (engine / market) |
|---|---|
| 2025 Australia | 0.80 / 0.00 |
| 2025 China | 0.79 / 0.00 |
| 2025 Japan | 0.76 / 0.00 |
| 2025 Bahrain | 0.77 / 0.38 |
| 2025 Saudi Arabia | 1.57 / 0.82 |
| 2025 Miami | 3.21 / 1.74 |
| 2025 Emilia Romagna | 1.55 / 1.59 |
| 2025 Monaco | 0.78 / 0.60 |
| 2025 Canada | 0.78 / 1.47 |
| 2025 Austria | 0.76 / 0.40 |
| 2025 Great Britain | 2.29 / 1.66 |
| 2025 Belgium | 1.55 / 1.00 |
| 2025 Hungary | 2.24 / 1.26 |
| 2025 Netherlands | 0.77 / 0.51 |
| 2025 Azerbaijan | 0.53 / 0.43 |
| 2025 Singapore | 0.76 / 1.04 |
| 2025 United States | 0.74 / 0.48 |
