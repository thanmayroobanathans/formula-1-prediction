# pitwall validation (Phase 15)

Generated 2026-12-25 (git fc6d746). Data fingerprint(s): 068b0bc501f2, 1264e0ce8cbb, 1b99ba66e3d5, 40e791bea0de, 5ea64a7fcd96, 6f091d0bcf72, 857515c02cf8, 9b8652b5d9d6, a96f44977aff, cc48b6836798, ee773045a21c, ee9b3a315966. 2026 is never used.

- **Walk-forward** (primary, time-honest): every race of 2024-2025 predicted by models trained only on earlier races. The gate season is 2025.
- **CPCV** (robustness check): races 2018-2025 in 8 time blocks, every pair of blocks as test (28 splits), 10-race embargo after each test block, assembled into 7 full backtest paths. Log loss = binary log loss over driver rows.
- Lower log loss is better. P5 / P95 are interpolated from the 7 path scores.

## Moment: pre

| Model | WF win LL 2024-25 | WF win LL 2025 | CPCV win mean | win P5 | win median | win P95 | CPCV podium mean | podium P5 | podium median | podium P95 |
|---|---|---|---|---|---|---|---|---|---|---|
| F1 M1sw+ext | 0.1327 | 0.1228 | 0.1139 | 0.1131 | 0.1136 | 0.1152 | 0.2577 | 0.2555 | 0.2573 | 0.2616 |
| F2 B1sw+ext | 0.1341 | 0.1256 | 0.1141 | 0.1134 | 0.1143 | 0.1147 | 0.2555 | 0.2538 | 0.2556 | 0.2569 |
| F3 T1+ext | 0.1368 | 0.1277 | 0.1168 | 0.1142 | 0.1161 | 0.1200 | 0.2555 | 0.2533 | 0.2550 | 0.2585 |
| F4 stack ext | 0.1327 | 0.1228 | 0.1138 | 0.1130 | 0.1135 | 0.1150 | 0.2574 | 0.2552 | 0.2569 | 0.2612 |
| G1 M1sw+ext2 | 0.1363 | 0.1239 | 0.1162 | 0.1149 | 0.1161 | 0.1178 | 0.2570 | 0.2543 | 0.2568 | 0.2608 |
| G2 B1sw+ext2 | 0.1381 | 0.1287 | 0.1160 | 0.1148 | 0.1160 | 0.1172 | 0.2550 | 0.2530 | 0.2552 | 0.2569 |
| G3 LGBM+ext2 | 0.1566 | 0.1559 | 0.1458 | 0.1438 | 0.1467 | 0.1478 | 0.3061 | 0.3027 | 0.3068 | 0.3090 |
| G4 T1+ext2 | 0.1404 | 0.1302 | 0.1180 | 0.1166 | 0.1178 | 0.1198 | 0.2549 | 0.2523 | 0.2560 | 0.2572 |
| K1 stack M1ext+slot | 0.1320 | 0.1226 | 0.1136 | 0.1129 | 0.1134 | 0.1149 | 0.2568 | 0.2545 | 0.2564 | 0.2606 |
| K2 stack M1ext2+slot | 0.1353 | 0.1235 | 0.1156 | 0.1145 | 0.1156 | 0.1171 | 0.2557 | 0.2531 | 0.2555 | 0.2594 |
| K3 stack M1+B1+slot | 0.1339 | 0.1269 | 0.1158 | 0.1148 | 0.1156 | 0.1175 | 0.2589 | 0.2563 | 0.2586 | 0.2624 |
| K4 stack M1+slot fine | 0.1340 | 0.1269 | 0.1158 | 0.1148 | 0.1156 | 0.1174 | 0.2590 | 0.2564 | 0.2587 | 0.2625 |

![CPCV paths, pre](validation_cpcv_pre.png)

## Moment: practice

| Model | WF win LL 2024-25 | WF win LL 2025 | CPCV win mean | win P5 | win median | win P95 | CPCV podium mean | podium P5 | podium median | podium P95 |
|---|---|---|---|---|---|---|---|---|---|---|
| F1 M1sw+ext | 0.1328 | 0.1223 | 0.1138 | 0.1130 | 0.1137 | 0.1150 | 0.2579 | 0.2554 | 0.2575 | 0.2618 |
| F2 B1sw+ext | 0.1342 | 0.1252 | 0.1140 | 0.1134 | 0.1142 | 0.1146 | 0.2557 | 0.2541 | 0.2556 | 0.2569 |
| F3 T1+ext | 0.1366 | 0.1273 | 0.1167 | 0.1143 | 0.1158 | 0.1204 | 0.2556 | 0.2530 | 0.2554 | 0.2588 |
| F4 stack ext | 0.1327 | 0.1224 | 0.1137 | 0.1129 | 0.1136 | 0.1148 | 0.2576 | 0.2552 | 0.2571 | 0.2613 |
| G1 M1sw+ext2 | 0.1363 | 0.1236 | 0.1160 | 0.1147 | 0.1160 | 0.1177 | 0.2571 | 0.2543 | 0.2569 | 0.2608 |
| G2 B1sw+ext2 | 0.1383 | 0.1285 | 0.1159 | 0.1147 | 0.1160 | 0.1171 | 0.2551 | 0.2531 | 0.2552 | 0.2570 |
| G3 LGBM+ext2 | 0.1554 | 0.1547 | 0.1455 | 0.1423 | 0.1468 | 0.1475 | 0.3058 | 0.2994 | 0.3072 | 0.3098 |
| G4 T1+ext2 | 0.1394 | 0.1294 | 0.1188 | 0.1166 | 0.1178 | 0.1222 | 0.2558 | 0.2523 | 0.2566 | 0.2589 |
| K1 stack M1ext+slot | 0.1329 | 0.1223 | 0.1141 | 0.1133 | 0.1139 | 0.1155 | 0.2576 | 0.2547 | 0.2570 | 0.2620 |
| K2 stack M1ext2+slot | 0.1363 | 0.1237 | 0.1163 | 0.1151 | 0.1161 | 0.1182 | 0.2566 | 0.2534 | 0.2561 | 0.2608 |
| K3 stack M1+B1+slot | 0.1350 | 0.1267 | 0.1161 | 0.1148 | 0.1160 | 0.1180 | 0.2594 | 0.2562 | 0.2591 | 0.2633 |
| K4 stack M1+slot fine | 0.1349 | 0.1266 | 0.1162 | 0.1149 | 0.1161 | 0.1181 | 0.2598 | 0.2565 | 0.2594 | 0.2640 |

![CPCV paths, practice](validation_cpcv_practice.png)

## Moment: quali

| Model | WF win LL 2024-25 | WF win LL 2025 | CPCV win mean | win P5 | win median | win P95 | CPCV podium mean | podium P5 | podium median | podium P95 |
|---|---|---|---|---|---|---|---|---|---|---|
| F1 M1sw+ext | 0.1072 | 0.0850 | 0.0998 | 0.0986 | 0.1000 | 0.1005 | 0.2205 | 0.2187 | 0.2206 | 0.2219 |
| F2 B1sw+ext | 0.1071 | 0.0853 | 0.1005 | 0.0990 | 0.1006 | 0.1019 | 0.2197 | 0.2185 | 0.2199 | 0.2207 |
| F3 T1+ext | 0.1077 | 0.0822 | 0.1026 | 0.1000 | 0.1023 | 0.1048 | 0.2196 | 0.2181 | 0.2190 | 0.2221 |
| F4 stack ext | 0.1071 | 0.0850 | 0.0998 | 0.0986 | 0.1001 | 0.1006 | 0.2202 | 0.2185 | 0.2203 | 0.2216 |
| G1 M1sw+ext2 | 0.1108 | 0.0879 | 0.1017 | 0.0998 | 0.1020 | 0.1031 | 0.2203 | 0.2189 | 0.2210 | 0.2215 |
| G2 B1sw+ext2 | 0.1111 | 0.0886 | 0.1023 | 0.1001 | 0.1029 | 0.1039 | 0.2200 | 0.2187 | 0.2203 | 0.2210 |
| G3 LGBM+ext2 | 0.1321 | 0.1259 | 0.1292 | 0.1254 | 0.1297 | 0.1314 | 0.2712 | 0.2664 | 0.2717 | 0.2752 |
| G4 T1+ext2 | 0.1137 | 0.0875 | 0.1042 | 0.1013 | 0.1032 | 0.1075 | 0.2200 | 0.2181 | 0.2191 | 0.2235 |
| K1 stack M1ext+slot | 0.1064 | 0.0853 | 0.0996 | 0.0984 | 0.0997 | 0.1005 | 0.2194 | 0.2177 | 0.2193 | 0.2210 |
| K2 stack M1ext2+slot | 0.1099 | 0.0882 | 0.1016 | 0.0998 | 0.1020 | 0.1030 | 0.2192 | 0.2176 | 0.2196 | 0.2205 |
| K3 stack M1+B1+slot | 0.1078 | 0.0895 | 0.0989 | 0.0985 | 0.0987 | 0.0997 | 0.2163 | 0.2151 | 0.2166 | 0.2173 |
| K4 stack M1+slot fine | 0.1078 | 0.0896 | 0.0988 | 0.0984 | 0.0986 | 0.0995 | 0.2163 | 0.2152 | 0.2165 | 0.2173 |

![CPCV paths, quali](validation_cpcv_quali.png)

## Embargo sensitivity (CPCV mean win log loss)

| Moment | Model | embargo 0 | embargo 1 | embargo 3 | embargo 10 | max - min |
|---|---|---|---|---|---|---|
| practice | B0 grid slot | 0.1768 | 0.1770 | 0.1770 | 0.1770 | 0.0002 |
| practice | B1 logistic | 0.1294 | 0.1296 | 0.1297 | 0.1292 | 0.0004 |
| practice | B2 LightGBM | 0.1439 | 0.1450 | 0.1456 | 0.1489 | 0.0050 |
| practice | M1 strength | 0.1298 | 0.1300 | 0.1302 | 0.1297 | 0.0004 |
| pre | B0 grid slot | 0.1349 | 0.1351 | 0.1353 | 0.1355 | 0.0005 |
| pre | B1 logistic | 0.1294 | 0.1297 | 0.1297 | 0.1293 | 0.0004 |
| pre | B2 LightGBM | 0.1438 | 0.1454 | 0.1463 | 0.1490 | 0.0052 |
| pre | M1 strength | 0.1298 | 0.1300 | 0.1302 | 0.1299 | 0.0004 |
| quali | B0 grid slot | 0.1184 | 0.1185 | 0.1187 | 0.1189 | 0.0005 |
| quali | B1 logistic | 0.1195 | 0.1197 | 0.1199 | 0.1198 | 0.0004 |
| quali | B2 LightGBM | 0.1229 | 0.1232 | 0.1238 | 0.1268 | 0.0039 |
| quali | M1 strength | 0.1195 | 0.1197 | 0.1200 | 0.1198 | 0.0005 |
| quali | POOL-linear B0+B1 | — | 0.1143 | — | 0.1145 | 0.0001 |
| quali | POOL-linear B0+M1 | — | 0.1139 | — | 0.1141 | 0.0002 |
| quali | POOL-log B0+B1 | — | 0.1139 | — | 0.1138 | 0.0001 |
| quali | POOL-log B0+M1 | — | 0.1136 | — | 0.1136 | 0.0000 |

Largest move: B2 LightGBM at 'pre', 0.0052 win LL (tolerance 0.002).
With embargo 0 the score is lower (looks better) than with embargo 10 for 9 of 12 model-moments: lower-with-less-embargo is the signature of leakage.
**Recommendation:** the scores move by more than 0.002, so use a larger default embargo (10 race weekends covers the 10-race rolling windows; championship points still carry a whole season, so no finite embargo removes everything).

![Embargo sensitivity](validation_embargo.png)

## Gate decisions (gate_v2, against B0 grid slot)

Required: the 95% paired-bootstrap CI of (candidate - B0) on 2025 entirely below 0 for win AND podium log loss; the deflated p < 0.05 once the family has >= 10 trials; the median CPCV path better than B0's. Diebold-Mariano and the 3-race block bootstrap are context.

No gate could be run (no matching experiments).

## Multiple testing

### Trials per family (distinct configurations, from reports/experiments.csv)

| family | moment | trials |
|---|---|---|
| B0 | practice | 1 |
| B0 | pre | 1 |
| B0 | quali | 1 |
| B1 | practice | 1 |
| B1 | pre | 1 |
| B1 | quali | 1 |
| B2 | practice | 1 |
| B2 | pre | 1 |
| B2 | quali | 1 |
| D1 | practice | 1 |
| D1 | pre | 1 |
| D1 | quali | 1 |
| E1 | practice | 1 |
| E1 | pre | 1 |
| E1 | quali | 1 |
| F1 | practice | 2 |
| F1 | pre | 2 |
| F1 | quali | 2 |
| F2 | practice | 2 |
| F2 | pre | 2 |
| F2 | quali | 2 |
| F3 | practice | 1 |
| F3 | pre | 1 |
| F3 | quali | 1 |
| F4 | practice | 2 |
| F4 | pre | 2 |
| F4 | quali | 2 |
| G1 | practice | 3 |
| G1 | pre | 3 |
| G1 | quali | 3 |
| G2 | practice | 2 |
| G2 | pre | 2 |
| G2 | quali | 2 |
| G3 | practice | 1 |
| G3 | pre | 1 |
| G3 | quali | 1 |
| G4 | practice | 1 |
| G4 | pre | 1 |
| G4 | quali | 1 |
| H1 | practice | 1 |
| H1 | pre | 1 |
| H1 | quali | 1 |
| K1 | practice | 2 |
| K1 | pre | 2 |
| K1 | quali | 2 |
| K2 | practice | 2 |
| K2 | pre | 2 |
| K2 | quali | 2 |
| K3 | practice | 2 |
| K3 | pre | 2 |
| K3 | quali | 2 |
| K4 | practice | 2 |
| K4 | pre | 2 |
| K4 | quali | 2 |
| M1 | practice | 2 |
| M1 | pre | 2 |
| M1 | quali | 2 |
| M3 | practice | 1 |
| M3 | pre | 1 |
| M3 | quali | 1 |
| M4 | practice | 2 |
| M4 | pre | 2 |
| M4 | quali | 2 |
| PF1 | practice | 1 |
| PF1 | pre | 1 |
| PF1 | quali | 1 |
| R1 | practice | 1 |
| R1 | pre | 1 |
| R1 | quali | 1 |
| S1 | practice | 1 |
| S1 | pre | 1 |
| S1 | quali | 1 |
| T1 | practice | 1 |
| T1 | pre | 1 |
| T1 | quali | 1 |
| U1 | practice | 168 |
| U1 | pre | 168 |
| U1 | quali | 168 |
| V1 | practice | 1 |
| V1 | pre | 1 |
| V1 | quali | 1 |
| X1 | practice | 2 |
| X1 | pre | 2 |
| X1 | quali | 2 |
| X2 | practice | 2 |
| X2 | pre | 2 |
| X2 | quali | 2 |
| X3 | practice | 1 |
| X3 | pre | 1 |
| X3 | quali | 1 |
| X4 | practice | 1 |
| X4 | pre | 1 |
| X4 | quali | 1 |
| X5 | practice | 2 |
| X5 | pre | 2 |
| X5 | quali | 2 |
| X6 | practice | 2 |
| X6 | pre | 2 |
| X6 | quali | 2 |
| X7 | practice | 2 |
| X7 | pre | 2 |
| X7 | quali | 2 |
| X8 | practice | 2 |
| X8 | pre | 2 |
| X8 | quali | 2 |
| pool | quali | 12 |
| stagewise PL | practice | 4 |
| stagewise PL | pre | 4 |
| stagewise PL | quali | 4 |

### Probability of Backtest Overfitting

| Family | Moment | Configs | Races | PBO | Reading |
|---|---|---|---|---|---|
| G1 | practice | 2 | 48 | 0.14 | best config holds up |
| G1 | pre | 2 | 48 | 0.14 | best config holds up |
| G1 | quali | 2 | 48 | 0.00 | best config holds up |
| M1 | practice | 2 | 48 | 0.00 | best config holds up |
| M1 | pre | 2 | 48 | 0.00 | best config holds up |
| M1 | quali | 2 | 48 | 0.00 | best config holds up |
| pool | quali | 12 | 43 | 0.14 | best config holds up |
| stagewise PL | practice | 2 | 48 | 0.03 | best config holds up |
| stagewise PL | pre | 2 | 48 | 0.03 | best config holds up |
| stagewise PL | quali | 2 | 48 | 0.69 | looks like luck |

## Why B1 / M1 lose to the grid on the winner (after qualifying)

Walk-forward predictions, 2025. 'Pole won' and 'Favourite won' are what happened; the P_win columns are what each model said on average.

| Model | Pole P_win | Pole won | Favourite P_win | Favourite won | P_win of winner | Races |
|---|---|---|---|---|---|---|
| B0 grid slot | 0.463 | 0.667 | 0.463 | 0.667 | 0.357 | 24 |
| B1 logistic | 0.211 | 0.667 | 0.242 | 0.458 | 0.208 | 24 |
| M1 strength | 0.210 | 0.667 | 0.240 | 0.500 | 0.207 | 24 |

Best Plackett-Luce temperature per group of places (scores fitted once on 2018-2023, measured on 2024-2025; beta = 1: the model's own scale is right for those places, beta > 1: the model is too flat there):

| Model | 1 | 2-3 | 4-10 | 11-30 |
|---|---|---|---|---|
| B1 logistic | 1.94 | 1.46 | 1.13 | 0.20 |
| M1 strength | 2.08 | 1.51 | 1.15 | 0.20 |

## Recommendation for reports/final_config.json (not changed in Phase 15)

No pool was gated.

## Run times (last validation run, this machine)

| validation | model | seconds |
|---|---|---|
| cpcv | K1 stack M1ext+slot | 5313 |
| cpcv | K2 stack M1ext2+slot | 4961 |
| cpcv | K3 stack M1+B1+slot | 3694 |
| cpcv | K4 stack M1+slot fine | 4027 |
| walk_forward | all | 7619 |
Total: 426.9 min.

