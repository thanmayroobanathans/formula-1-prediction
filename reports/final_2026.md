# pitwall final evaluation: 2026

Seasons tested: **2026**. Walk-forward: every race is predicted by models trained only on earlier races, retrained every 1 races. Generated 2026-12-24 (git b2b238e).

- LL = binary log loss averaged over driver rows (comparable to the 0.075 / 0.191 targets). Winner LL = mean of -log P_win of the actual winner. Lower is better for LL, Brier, RPS and ECE; higher for Spearman, Winner hit and Podium overlap.
- Baseline: **B0 grid slot**. At the 'quali' moment it is the grid baseline.

## Moment: pre

| Model | Win LL | Podium LL | Points LL | DNF LL | Winner LL | Win Brier | RPS | Spearman | Winner hit | Podium overlap | Win ECE | Races |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Final pipeline | 0.1280 | 0.2509 | 0.4711 | 0.4609 | 1.8936 | 0.0385 | 0.1216 | 0.6518 | 0.1304 | 0.4928 | 0.0110 | 23 |
| B0 grid slot (baseline) | 0.1520 | 0.3103 | 0.5271 | 0.4517 | 2.3823 | 0.0414 | 0.1319 | 0.6233 | 0.1739 | 0.4058 | 0.0207 | 23 |
| Target: best open model | 0.0750 | 0.1910 | — | — | — | — | — | — | — | — | — | — |

Difference vs baseline (model minus baseline; negative = better), mean per race with a 95% paired-bootstrap interval:

| Model | Win LL | Podium LL |
|---|---|---|
| Final pipeline | -0.0239 [-0.0414, -0.0074] (better) | -0.0593 [-0.0900, -0.0314] (better) |

- Final pipeline: win LL 0.1280 does NOT beat the 0.075 target; podium LL 0.2509 does NOT beat the 0.191 target.
- B0 grid slot: win LL 0.1520 does NOT beat the 0.075 target; podium LL 0.3103 does NOT beat the 0.191 target.

## Moment: practice

| Model | Win LL | Podium LL | Points LL | DNF LL | Winner LL | Win Brier | RPS | Spearman | Winner hit | Podium overlap | Win ECE | Races |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Final pipeline | 0.1288 | 0.2515 | 0.4707 | 0.4634 | 1.9037 | 0.0390 | 0.1217 | 0.6472 | 0.1304 | 0.4783 | 0.0114 | 23 |
| B0 grid slot (baseline) | 0.1956 | 0.4134 | 0.6662 | 0.4763 | 3.3044 | 0.0450 | 0.1676 | 0.2687 | 0.0870 | 0.1449 | 0.0215 | 23 |
| Target: best open model | 0.0750 | 0.1910 | — | — | — | — | — | — | — | — | — | — |

Difference vs baseline (model minus baseline; negative = better), mean per race with a 95% paired-bootstrap interval:

| Model | Win LL | Podium LL |
|---|---|---|
| Final pipeline | -0.0667 [-0.0898, -0.0413] (better) | -0.1619 [-0.1947, -0.1287] (better) |

- Final pipeline: win LL 0.1288 does NOT beat the 0.075 target; podium LL 0.2515 does NOT beat the 0.191 target.
- B0 grid slot: win LL 0.1956 does NOT beat the 0.075 target; podium LL 0.4134 does NOT beat the 0.191 target.

## Moment: quali

| Model | Win LL | Podium LL | Points LL | DNF LL | Winner LL | Win Brier | RPS | Spearman | Winner hit | Podium overlap | Win ECE | Races |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Final pipeline | 0.0978 | 0.2284 | 0.5054 | 0.4615 | 1.4171 | 0.0261 | 0.1225 | 0.6448 | 0.6522 | 0.5942 | 0.0208 | 23 |
| B0 grid slot (baseline) | 0.0978 | 0.2284 | 0.5054 | 0.4615 | 1.4171 | 0.0261 | 0.1225 | 0.6448 | 0.6522 | 0.5942 | 0.0208 | 23 |
| Target: best open model | 0.0750 | 0.1910 | — | — | — | — | — | — | — | — | — | — |

Difference vs baseline (model minus baseline; negative = better), mean per race with a 95% paired-bootstrap interval:

| Model | Win LL | Podium LL |
|---|---|---|
| Final pipeline | +0.0000 [+0.0000, +0.0000] (no clear difference) | +0.0000 [+0.0000, +0.0000] (no clear difference) |

- Final pipeline: win LL 0.0978 does NOT beat the 0.075 target; podium LL 0.2284 does NOT beat the 0.191 target.
- B0 grid slot: win LL 0.0978 does NOT beat the 0.075 target; podium LL 0.2284 does NOT beat the 0.191 target.

## Final verdicts

- pre: win log loss 0.1280 does NOT beat the 0.075 target.
- pre: podium log loss 0.2509 does NOT beat the 0.191 target.
- practice: win log loss 0.1288 does NOT beat the 0.075 target.
- practice: podium log loss 0.2515 does NOT beat the 0.191 target.
- quali: win log loss 0.0978 does NOT beat the 0.075 target.
- quali: podium log loss 0.2284 does NOT beat the 0.191 target.
- pre: win_logloss is clearly better than B0 (-0.0239, 95% CI [-0.0414, -0.0074], 23 races).
- pre: podium_logloss is clearly better than B0 (-0.0593, 95% CI [-0.0900, -0.0314], 23 races).
- practice: win_logloss is clearly better than B0 (-0.0667, 95% CI [-0.0898, -0.0413], 23 races).
- practice: podium_logloss is clearly better than B0 (-0.1619, 95% CI [-0.1947, -0.1287], 23 races).
- quali: win_logloss is not clearly different from B0 (+0.0000, 95% CI [+0.0000, +0.0000], 23 races).
- quali: podium_logloss is not clearly different from B0 (+0.0000, 95% CI [+0.0000, +0.0000], 23 races).

Ablation: 'Final pipeline without X' drops one model; if dropping X makes things worse, X earned its place.

Frozen config: {"pre": {"models": ["M1 stagewise"], "method": "single", "calibrate": false, "l2": 0.05}, "practice": {"models": ["M1 stagewise"], "method": "single", "calibrate": false, "l2": 0.05}, "quali": {"models": ["B0 grid slot"], "method": "single", "calibrate": false, "l2": 0.05}}

## Calibration

![pre](final_2026_calibration_pre.png)

![practice](final_2026_calibration_practice.png)

![quali](final_2026_calibration_quali.png)

