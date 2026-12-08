# pitwall backtest

Seasons tested: **2024, 2025**. Walk-forward: every race is predicted by models trained only on earlier races, retrained every 2 races. Generated 2026-12-08 (git d850935).

- LL = binary log loss averaged over driver rows (comparable to the 0.075 / 0.191 targets). Winner LL = mean of -log P_win of the actual winner. Lower is better for LL, Brier, RPS and ECE; higher for Spearman, Winner hit and Podium overlap.
- Baseline: **B0 grid slot**. At the 'quali' moment it is the grid baseline.

## Moment: pre

| Model | Win LL | Podium LL | Points LL | DNF LL | Winner LL | Win Brier | RPS | Spearman | Winner hit | Podium overlap | Win ECE | Races |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| B0 grid slot (baseline) | 0.1472 | 0.2783 | 0.5453 | 0.3290 | 2.0046 | 0.0433 | 0.1336 | 0.5674 | 0.2708 | 0.5417 | 0.0162 | 48 |
| B1 logistic | 0.1437 | 0.2776 | 0.5120 | 0.3308 | 1.9739 | 0.0407 | 0.1277 | 0.6075 | 0.2917 | 0.6250 | 0.0182 | 48 |
| B2 LightGBM | 0.1502 | 0.3035 | 0.5127 | 0.3305 | 2.0952 | 0.0415 | 0.1303 | 0.6022 | 0.2500 | 0.4792 | 0.0111 | 48 |
| M1 strength | 0.1437 | 0.2783 | 0.5017 | 0.3305 | 1.9740 | 0.0406 | 0.1257 | 0.6189 | 0.3542 | 0.5972 | 0.0223 | 48 |
| M1-pure strength | 0.1673 | 0.3343 | 0.5620 | 0.3308 | 2.4070 | 0.0439 | 0.1403 | 0.5793 | 0.2708 | 0.5417 | 0.0212 | 48 |
| M3 simulator | 0.1681 | 0.3385 | 0.5738 | 0.3439 | 2.4227 | 0.0440 | 0.1440 | 0.5386 | 0.2708 | 0.5417 | 0.0184 | 48 |
| M2-full | 0.1478 | 0.3031 | 0.5875 | 0.5944 | 2.0520 | 0.0410 | 0.1405 | 0.6113 | 0.3542 | 0.5278 | 0.0174 | 48 |
| Target: best open model | 0.0750 | 0.1910 | — | — | — | — | — | — | — | — | — | — |

Difference vs baseline (model minus baseline; negative = better), mean per race with a 95% paired-bootstrap interval:

| Model | Win LL | Podium LL |
|---|---|---|
| B1 logistic | -0.0034 [-0.0137, +0.0065] (no clear difference) | -0.0006 [-0.0110, +0.0094] (no clear difference) |
| B2 LightGBM | +0.0030 [-0.0096, +0.0154] (no clear difference) | +0.0252 [+0.0096, +0.0402] (worse) |
| M1 strength | -0.0035 [-0.0153, +0.0080] (no clear difference) | +0.0000 [-0.0124, +0.0121] (no clear difference) |
| M1-pure strength | +0.0201 [+0.0036, +0.0376] (worse) | +0.0559 [+0.0328, +0.0805] (worse) |
| M3 simulator | +0.0209 [+0.0049, +0.0379] (worse) | +0.0602 [+0.0365, +0.0843] (worse) |
| M2-full | +0.0006 [-0.0119, +0.0130] (no clear difference) | +0.0248 [+0.0068, +0.0418] (worse) |

- B0 grid slot: win LL 0.1472 does NOT beat the 0.075 target; podium LL 0.2783 does NOT beat the 0.191 target.
- B1 logistic: win LL 0.1437 does NOT beat the 0.075 target; podium LL 0.2776 does NOT beat the 0.191 target.
- B2 LightGBM: win LL 0.1502 does NOT beat the 0.075 target; podium LL 0.3035 does NOT beat the 0.191 target.
- M1 strength: win LL 0.1437 does NOT beat the 0.075 target; podium LL 0.2783 does NOT beat the 0.191 target.
- M1-pure strength: win LL 0.1673 does NOT beat the 0.075 target; podium LL 0.3343 does NOT beat the 0.191 target.
- M3 simulator: win LL 0.1681 does NOT beat the 0.075 target; podium LL 0.3385 does NOT beat the 0.191 target.
- M2-full: win LL 0.1478 does NOT beat the 0.075 target; podium LL 0.3031 does NOT beat the 0.191 target.

## Moment: practice

| Model | Win LL | Podium LL | Points LL | DNF LL | Winner LL | Win Brier | RPS | Spearman | Winner hit | Podium overlap | Win ECE | Races |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| B0 grid slot (baseline) | 0.2043 | 0.4300 | 0.6933 | 0.3263 | 3.0871 | 0.0491 | 0.1745 | 0.2193 | 0.1250 | 0.2500 | 0.0218 | 48 |
| B1 logistic | 0.1437 | 0.2780 | 0.5158 | 0.3349 | 1.9740 | 0.0407 | 0.1285 | 0.5978 | 0.3333 | 0.5972 | 0.0158 | 48 |
| B2 LightGBM | 0.1525 | 0.3047 | 0.5157 | 0.3321 | 2.1399 | 0.0417 | 0.1309 | 0.5907 | 0.2292 | 0.4931 | 0.0091 | 48 |
| M1 strength | 0.1437 | 0.2785 | 0.5052 | 0.3352 | 1.9742 | 0.0406 | 0.1265 | 0.6167 | 0.3750 | 0.5833 | 0.0205 | 48 |
| M1-pure strength | 0.1675 | 0.3344 | 0.5630 | 0.3349 | 2.4108 | 0.0439 | 0.1407 | 0.5765 | 0.2708 | 0.5417 | 0.0194 | 48 |
| M3 simulator | 0.1681 | 0.3365 | 0.5705 | 0.3439 | 2.4210 | 0.0440 | 0.1431 | 0.5463 | 0.2708 | 0.5417 | 0.0180 | 48 |
| M2-full | 0.1513 | 0.3113 | 0.5916 | 0.5760 | 2.1147 | 0.0416 | 0.1424 | 0.5892 | 0.2917 | 0.5556 | 0.0232 | 48 |
| Target: best open model | 0.0750 | 0.1910 | — | — | — | — | — | — | — | — | — | — |

Difference vs baseline (model minus baseline; negative = better), mean per race with a 95% paired-bootstrap interval:

| Model | Win LL | Podium LL |
|---|---|---|
| B1 logistic | -0.0606 [-0.0797, -0.0404] (better) | -0.1520 [-0.1826, -0.1208] (better) |
| B2 LightGBM | -0.0518 [-0.0725, -0.0307] (better) | -0.1254 [-0.1564, -0.0951] (better) |
| M1 strength | -0.0606 [-0.0792, -0.0411] (better) | -0.1515 [-0.1795, -0.1225] (better) |
| M1-pure strength | -0.0369 [-0.0537, -0.0200] (better) | -0.0957 [-0.1218, -0.0699] (better) |
| M3 simulator | -0.0363 [-0.0527, -0.0196] (better) | -0.0936 [-0.1192, -0.0688] (better) |
| M2-full | -0.0530 [-0.0683, -0.0370] (better) | -0.1187 [-0.1404, -0.0971] (better) |

- B0 grid slot: win LL 0.2043 does NOT beat the 0.075 target; podium LL 0.4300 does NOT beat the 0.191 target.
- B1 logistic: win LL 0.1437 does NOT beat the 0.075 target; podium LL 0.2780 does NOT beat the 0.191 target.
- B2 LightGBM: win LL 0.1525 does NOT beat the 0.075 target; podium LL 0.3047 does NOT beat the 0.191 target.
- M1 strength: win LL 0.1437 does NOT beat the 0.075 target; podium LL 0.2785 does NOT beat the 0.191 target.
- M1-pure strength: win LL 0.1675 does NOT beat the 0.075 target; podium LL 0.3344 does NOT beat the 0.191 target.
- M3 simulator: win LL 0.1681 does NOT beat the 0.075 target; podium LL 0.3365 does NOT beat the 0.191 target.
- M2-full: win LL 0.1513 does NOT beat the 0.075 target; podium LL 0.3113 does NOT beat the 0.191 target.

## Moment: quali

| Model | Win LL | Podium LL | Points LL | DNF LL | Winner LL | Win Brier | RPS | Spearman | Winner hit | Podium overlap | Win ECE | Races |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| B0 grid slot (baseline) | 0.1111 | 0.2239 | 0.4809 | 0.3227 | 1.4418 | 0.0317 | 0.1149 | 0.6834 | 0.5625 | 0.7083 | 0.0132 | 48 |
| B1 logistic | 0.1297 | 0.2448 | 0.4492 | 0.3242 | 1.7280 | 0.0378 | 0.1126 | 0.7061 | 0.4167 | 0.6944 | 0.0305 | 48 |
| B2 LightGBM | 0.1281 | 0.2585 | 0.4491 | 0.3268 | 1.7036 | 0.0372 | 0.1147 | 0.7019 | 0.4167 | 0.6250 | 0.0283 | 48 |
| M1 strength | 0.1298 | 0.2451 | 0.4479 | 0.3241 | 1.7297 | 0.0378 | 0.1123 | 0.7079 | 0.4375 | 0.6875 | 0.0301 | 48 |
| M1-pure strength | 0.1671 | 0.3335 | 0.5591 | 0.3242 | 2.4028 | 0.0439 | 0.1394 | 0.5953 | 0.2917 | 0.5417 | 0.0216 | 48 |
| M3 simulator | 0.1375 | 0.2626 | 0.4727 | 0.3439 | 1.8667 | 0.0392 | 0.1178 | 0.6862 | 0.4583 | 0.6806 | 0.0351 | 48 |
| M2-full | 0.1414 | 0.2901 | 0.5504 | 0.5062 | 1.9425 | 0.0395 | 0.1318 | 0.6696 | 0.3958 | 0.6597 | 0.0361 | 48 |
| Target: best open model | 0.0750 | 0.1910 | — | — | — | — | — | — | — | — | — | — |

Difference vs baseline (model minus baseline; negative = better), mean per race with a 95% paired-bootstrap interval:

| Model | Win LL | Podium LL |
|---|---|---|
| B1 logistic | +0.0186 [+0.0043, +0.0324] (worse) | +0.0210 [+0.0054, +0.0368] (worse) |
| B2 LightGBM | +0.0170 [+0.0056, +0.0286] (worse) | +0.0348 [+0.0162, +0.0535] (worse) |
| M1 strength | +0.0187 [+0.0042, +0.0324] (worse) | +0.0213 [+0.0056, +0.0368] (worse) |
| M1-pure strength | +0.0560 [+0.0374, +0.0735] (worse) | +0.1097 [+0.0821, +0.1366] (worse) |
| M3 simulator | +0.0264 [+0.0122, +0.0400] (worse) | +0.0388 [+0.0207, +0.0557] (worse) |
| M2-full | +0.0303 [+0.0161, +0.0442] (worse) | +0.0663 [+0.0463, +0.0859] (worse) |

- B0 grid slot: win LL 0.1111 does NOT beat the 0.075 target; podium LL 0.2239 does NOT beat the 0.191 target.
- B1 logistic: win LL 0.1297 does NOT beat the 0.075 target; podium LL 0.2448 does NOT beat the 0.191 target.
- B2 LightGBM: win LL 0.1281 does NOT beat the 0.075 target; podium LL 0.2585 does NOT beat the 0.191 target.
- M1 strength: win LL 0.1298 does NOT beat the 0.075 target; podium LL 0.2451 does NOT beat the 0.191 target.
- M1-pure strength: win LL 0.1671 does NOT beat the 0.075 target; podium LL 0.3335 does NOT beat the 0.191 target.
- M3 simulator: win LL 0.1375 does NOT beat the 0.075 target; podium LL 0.2626 does NOT beat the 0.191 target.
- M2-full: win LL 0.1414 does NOT beat the 0.075 target; podium LL 0.2901 does NOT beat the 0.191 target.

## Gate: B1 logistic

Candidate minus the best previous model (chosen per moment by win log loss), 95% paired-bootstrap interval:

| Moment | Best previous | Win LL | Podium LL | Both clearly better? |
|---|---|---|---|---|
| pre | B0 grid slot | -0.0034 [-0.0137, +0.0065] (no clear difference) | -0.0006 [-0.0110, +0.0094] (no clear difference) | no |
| practice | B0 grid slot | -0.0606 [-0.0797, -0.0404] (better) | -0.1520 [-0.1826, -0.1208] (better) | yes |
| quali | B0 grid slot | +0.0186 [+0.0043, +0.0324] (worse) | +0.0210 [+0.0054, +0.0368] (worse) | no |

**Decision:** B1 logistic is KEPT: clearly better than the best previous model on both win and podium log loss at: practice.

## Gate: B2 LightGBM

Candidate minus the best previous model (chosen per moment by win log loss), 95% paired-bootstrap interval:

| Moment | Best previous | Win LL | Podium LL | Both clearly better? |
|---|---|---|---|---|
| pre | B0 grid slot | +0.0030 [-0.0096, +0.0154] (no clear difference) | +0.0252 [+0.0096, +0.0402] (worse) | no |
| practice | B0 grid slot | -0.0518 [-0.0725, -0.0307] (better) | -0.1254 [-0.1564, -0.0951] (better) | yes |
| quali | B0 grid slot | +0.0170 [+0.0056, +0.0286] (worse) | +0.0348 [+0.0162, +0.0535] (worse) | no |

**Decision:** B2 LightGBM is KEPT: clearly better than the best previous model on both win and podium log loss at: practice.

## Gate: M1 strength

Candidate minus the best previous model (chosen per moment by win log loss), 95% paired-bootstrap interval:

| Moment | Best previous | Win LL | Podium LL | Both clearly better? |
|---|---|---|---|---|
| pre | B0 grid slot | -0.0035 [-0.0153, +0.0080] (no clear difference) | +0.0000 [-0.0124, +0.0121] (no clear difference) | no |
| practice | B0 grid slot | -0.0606 [-0.0792, -0.0411] (better) | -0.1515 [-0.1795, -0.1225] (better) | yes |
| quali | B0 grid slot | +0.0187 [+0.0042, +0.0324] (worse) | +0.0213 [+0.0056, +0.0368] (worse) | no |

**Decision:** M1 strength is KEPT: clearly better than the best previous model on both win and podium log loss at: practice.

## Gate: M1-pure strength

Candidate minus the best previous model (chosen per moment by win log loss), 95% paired-bootstrap interval:

| Moment | Best previous | Win LL | Podium LL | Both clearly better? |
|---|---|---|---|---|
| pre | B0 grid slot | +0.0201 [+0.0036, +0.0376] (worse) | +0.0559 [+0.0328, +0.0805] (worse) | no |
| practice | B0 grid slot | -0.0369 [-0.0537, -0.0200] (better) | -0.0957 [-0.1218, -0.0699] (better) | yes |
| quali | B0 grid slot | +0.0560 [+0.0374, +0.0735] (worse) | +0.1097 [+0.0821, +0.1366] (worse) | no |

**Decision:** M1-pure strength is KEPT: clearly better than the best previous model on both win and podium log loss at: practice.

## Gate: M3 simulator

Candidate minus the best previous model (chosen per moment by win log loss), 95% paired-bootstrap interval:

| Moment | Best previous | Win LL | Podium LL | Both clearly better? |
|---|---|---|---|---|
| pre | B0 grid slot | +0.0209 [+0.0049, +0.0379] (worse) | +0.0602 [+0.0365, +0.0843] (worse) | no |
| practice | B0 grid slot | -0.0363 [-0.0527, -0.0196] (better) | -0.0936 [-0.1192, -0.0688] (better) | yes |
| quali | B0 grid slot | +0.0264 [+0.0122, +0.0400] (worse) | +0.0388 [+0.0207, +0.0557] (worse) | no |

**Decision:** M3 simulator is KEPT: clearly better than the best previous model on both win and podium log loss at: practice.

## Gate: M2-full

Candidate minus the best previous model (chosen per moment by win log loss), 95% paired-bootstrap interval:

| Moment | Best previous | Win LL | Podium LL | Both clearly better? |
|---|---|---|---|---|
| pre | B0 grid slot | +0.0006 [-0.0119, +0.0130] (no clear difference) | +0.0248 [+0.0068, +0.0418] (worse) | no |
| practice | B0 grid slot | -0.0530 [-0.0683, -0.0370] (better) | -0.1187 [-0.1404, -0.0971] (better) | yes |
| quali | B0 grid slot | +0.0303 [+0.0161, +0.0442] (worse) | +0.0663 [+0.0463, +0.0859] (worse) | no |

**Decision:** M2-full is KEPT: clearly better than the best previous model on both win and podium log loss at: practice.

## Verdicts

- B0 grid slot: win LL 0.1472 does NOT beat the 0.075 target; podium LL 0.2783 does NOT beat the 0.191 target.
- B1 logistic: win LL 0.1437 does NOT beat the 0.075 target; podium LL 0.2776 does NOT beat the 0.191 target.
- B2 LightGBM: win LL 0.1502 does NOT beat the 0.075 target; podium LL 0.3035 does NOT beat the 0.191 target.
- M1 strength: win LL 0.1437 does NOT beat the 0.075 target; podium LL 0.2783 does NOT beat the 0.191 target.
- M1-pure strength: win LL 0.1673 does NOT beat the 0.075 target; podium LL 0.3343 does NOT beat the 0.191 target.
- M3 simulator: win LL 0.1681 does NOT beat the 0.075 target; podium LL 0.3385 does NOT beat the 0.191 target.
- B0 grid slot: win LL 0.2043 does NOT beat the 0.075 target; podium LL 0.4300 does NOT beat the 0.191 target.
- B1 logistic: win LL 0.1437 does NOT beat the 0.075 target; podium LL 0.2780 does NOT beat the 0.191 target.
- B2 LightGBM: win LL 0.1525 does NOT beat the 0.075 target; podium LL 0.3047 does NOT beat the 0.191 target.
- M1 strength: win LL 0.1437 does NOT beat the 0.075 target; podium LL 0.2785 does NOT beat the 0.191 target.
- M1-pure strength: win LL 0.1675 does NOT beat the 0.075 target; podium LL 0.3344 does NOT beat the 0.191 target.
- M3 simulator: win LL 0.1681 does NOT beat the 0.075 target; podium LL 0.3365 does NOT beat the 0.191 target.
- B0 grid slot: win LL 0.1111 does NOT beat the 0.075 target; podium LL 0.2239 does NOT beat the 0.191 target.
- B1 logistic: win LL 0.1297 does NOT beat the 0.075 target; podium LL 0.2448 does NOT beat the 0.191 target.
- B2 LightGBM: win LL 0.1281 does NOT beat the 0.075 target; podium LL 0.2585 does NOT beat the 0.191 target.
- M1 strength: win LL 0.1298 does NOT beat the 0.075 target; podium LL 0.2451 does NOT beat the 0.191 target.
- M1-pure strength: win LL 0.1671 does NOT beat the 0.075 target; podium LL 0.3335 does NOT beat the 0.191 target.
- M3 simulator: win LL 0.1375 does NOT beat the 0.075 target; podium LL 0.2626 does NOT beat the 0.191 target.
- M2-full: win LL 0.1478 does NOT beat the 0.075 target; podium LL 0.3031 does NOT beat the 0.191 target.
- M2-full: win LL 0.1513 does NOT beat the 0.075 target; podium LL 0.3113 does NOT beat the 0.191 target.
- M2-full: win LL 0.1414 does NOT beat the 0.075 target; podium LL 0.2901 does NOT beat the 0.191 target.

