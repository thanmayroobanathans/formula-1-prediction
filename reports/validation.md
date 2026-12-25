# pitwall validation (Phase 15)

Generated 2026-12-25 (git a30f16c). Data fingerprint(s): 068b0bc501f2, 1264e0ce8cbb, 1b99ba66e3d5, 40e791bea0de, 5ea64a7fcd96, 6f091d0bcf72, 857515c02cf8, 9b8652b5d9d6, a96f44977aff, cc48b6836798, ee773045a21c, ee9b3a315966. 2026 is never used.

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
| B0 grid slot | 0.1472 | 0.1394 | 0.1355 | 0.1345 | 0.1355 | 0.1363 | 0.2916 | 0.2911 | 0.2915 | 0.2925 |
| L1 stack M1ext+B1ext+slot | 0.1321 | 0.1226 | 0.1136 | 0.1128 | 0.1134 | 0.1148 | 0.2568 | 0.2547 | 0.2564 | 0.2606 |
| L2 K1 fine | 0.1320 | 0.1226 | 0.1136 | 0.1129 | 0.1134 | 0.1149 | 0.2571 | 0.2548 | 0.2568 | 0.2609 |
| L3 T1 on K1 stack | 0.1318 | 0.1201 | 0.1141 | 0.1130 | 0.1140 | 0.1154 | 0.2536 | 0.2515 | 0.2527 | 0.2564 |
| M1 stagewise | 0.1343 | 0.1272 | 0.1159 | 0.1149 | 0.1157 | 0.1176 | 0.2589 | 0.2563 | 0.2586 | 0.2624 |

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
| B0 grid slot | 0.2043 | 0.2058 | 0.1770 | 0.1741 | 0.1775 | 0.1787 | 0.3669 | 0.3625 | 0.3669 | 0.3704 |
| L1 stack M1ext+B1ext+slot | 0.1329 | 0.1224 | 0.1139 | 0.1132 | 0.1138 | 0.1153 | 0.2574 | 0.2547 | 0.2568 | 0.2616 |
| L2 K1 fine | 0.1329 | 0.1223 | 0.1141 | 0.1133 | 0.1139 | 0.1155 | 0.2579 | 0.2550 | 0.2573 | 0.2623 |
| L3 T1 on K1 stack | 0.1325 | 0.1200 | 0.1151 | 0.1137 | 0.1149 | 0.1175 | 0.2548 | 0.2511 | 0.2556 | 0.2574 |
| M1 stagewise | 0.1344 | 0.1266 | 0.1157 | 0.1146 | 0.1155 | 0.1174 | 0.2591 | 0.2563 | 0.2589 | 0.2627 |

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
| B0 grid slot | 0.1111 | 0.0960 | 0.1189 | 0.1185 | 0.1190 | 0.1191 | 0.2395 | 0.2386 | 0.2397 | 0.2402 |
| L1 stack M1ext+B1ext+slot | 0.1065 | 0.0851 | 0.0997 | 0.0984 | 0.0998 | 0.1005 | 0.2194 | 0.2179 | 0.2194 | 0.2210 |
| L2 K1 fine | 0.1064 | 0.0853 | 0.0996 | 0.0984 | 0.0997 | 0.1005 | 0.2198 | 0.2180 | 0.2198 | 0.2215 |
| L3 T1 on K1 stack | 0.1073 | 0.0829 | 0.1005 | 0.0989 | 0.1006 | 0.1019 | 0.2178 | 0.2158 | 0.2180 | 0.2200 |
| M1 stagewise | 0.1163 | 0.0993 | 0.1017 | 0.1010 | 0.1017 | 0.1026 | 0.2214 | 0.2195 | 0.2215 | 0.2227 |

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

| Moment | Candidate | Trials | Gate |
|---|---|---|---|
| pre | F1 M1sw+ext | 2 | PASS |
| pre | F2 B1sw+ext | 2 | fail |
| pre | F3 T1+ext | 1 | fail |
| pre | F4 stack ext | 2 | PASS |
| pre | G1 M1sw+ext2 | 3 | fail |
| pre | G2 B1sw+ext2 | 2 | fail |
| pre | G3 LGBM+ext2 | 1 | fail |
| pre | G4 T1+ext2 | 1 | fail |
| pre | K1 stack M1ext+slot | 3 | PASS |
| pre | K2 stack M1ext2+slot | 2 | PASS |
| pre | K3 stack M1+B1+slot | 2 | fail |
| pre | K4 stack M1+slot fine | 2 | fail |
| pre | L1 stack M1ext+B1ext+slot | 2 | PASS |
| pre | L2 K1 fine | 2 | PASS |
| pre | L3 T1 on K1 stack | 1 | PASS |
| pre | M1 stagewise | 5 | fail |
| practice | F1 M1sw+ext | 2 | PASS |
| practice | F2 B1sw+ext | 2 | PASS |
| practice | F3 T1+ext | 1 | PASS |
| practice | F4 stack ext | 2 | PASS |
| practice | G1 M1sw+ext2 | 3 | PASS |
| practice | G2 B1sw+ext2 | 2 | PASS |
| practice | G3 LGBM+ext2 | 1 | PASS |
| practice | G4 T1+ext2 | 1 | PASS |
| practice | K1 stack M1ext+slot | 3 | PASS |
| practice | K2 stack M1ext2+slot | 2 | PASS |
| practice | K3 stack M1+B1+slot | 2 | PASS |
| practice | K4 stack M1+slot fine | 2 | PASS |
| practice | L1 stack M1ext+B1ext+slot | 2 | PASS |
| practice | L2 K1 fine | 2 | PASS |
| practice | L3 T1 on K1 stack | 1 | PASS |
| practice | M1 stagewise | 4 | PASS |
| quali | F1 M1sw+ext | 2 | fail |
| quali | F2 B1sw+ext | 2 | fail |
| quali | F3 T1+ext | 1 | fail |
| quali | F4 stack ext | 2 | fail |
| quali | G1 M1sw+ext2 | 3 | fail |
| quali | G2 B1sw+ext2 | 2 | fail |
| quali | G3 LGBM+ext2 | 1 | fail |
| quali | G4 T1+ext2 | 1 | fail |
| quali | K1 stack M1ext+slot | 3 | fail |
| quali | K2 stack M1ext2+slot | 2 | fail |
| quali | K3 stack M1+B1+slot | 2 | fail |
| quali | K4 stack M1+slot fine | 2 | fail |
| quali | L1 stack M1ext+B1ext+slot | 2 | fail |
| quali | L2 K1 fine | 2 | fail |
| quali | L3 T1 on K1 stack | 1 | fail |
| quali | M1 stagewise | 4 | fail |

### Gate: F1 M1sw+ext vs B0 grid slot (pre)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0166 [-0.0301, -0.0028] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0248 [-0.0418, -0.0082] over 24 races |
| win LL: deflated p < 0.05 | context | fail | per-race score +0.467 over 24 races; the best of 2 useless tries would reach about +0.108 by luck; deflated p = 0.055 (required once >= 10 trials; now 2) |
| win LL: CPCV median path better | required | pass | median 0.1136 vs 0.1355; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -2.29, one-sided p = 0.016 (two-sided 0.032), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0166 [-0.0301, -0.0045] |

**Decision:** F1 M1sw+ext PASSES the gate against B0 grid slot at 'pre': every required check passed.

### Gate: F2 B1sw+ext vs B0 grid slot (pre)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | fail | -0.0137 [-0.0276, +0.0004] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0246 [-0.0416, -0.0063] over 24 races |
| win LL: deflated p < 0.05 | context | fail | per-race score +0.377 over 24 races; the best of 2 useless tries would reach about +0.108 by luck; deflated p = 0.103 (required once >= 10 trials; now 2) |
| win LL: CPCV median path better | required | pass | median 0.1143 vs 0.1355; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -1.84, one-sided p = 0.039 (two-sided 0.078), 24 races |
| win LL: block bootstrap (3 races) | context | fail | -0.0137 [-0.0292, +0.0023] |

**Decision:** F2 B1sw+ext does NOT pass the gate against B0 grid slot at 'pre' (failed: win LL: 95% CI on 2025 entirely below 0). Keep the incumbent; move the candidate to lab/.

### Gate: F3 T1+ext vs B0 grid slot (pre)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | fail | -0.0116 [-0.0246, +0.0015] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | -0.0144 [-0.0330, +0.0068] over 24 races |
| win LL: deflated p < 0.05 | context | fail | per-race score +0.343 over 24 races; the best of 1 useless tries would reach about +0.000 by luck; deflated p = 0.055 (required once >= 10 trials; now 1) |
| win LL: CPCV median path better | required | pass | median 0.1161 vs 0.1355; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | fail | statistic -1.68, one-sided p = 0.053 (two-sided 0.106), 24 races |
| win LL: block bootstrap (3 races) | context | fail | -0.0116 [-0.0258, +0.0028] |

**Decision:** F3 T1+ext does NOT pass the gate against B0 grid slot at 'pre' (failed: win LL: 95% CI on 2025 entirely below 0; podium LL: 95% CI on 2025 entirely below 0). Keep the incumbent; move the candidate to lab/.

### Gate: F4 stack ext vs B0 grid slot (pre)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0165 [-0.0300, -0.0028] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0248 [-0.0416, -0.0082] over 24 races |
| win LL: deflated p < 0.05 | context | fail | per-race score +0.467 over 24 races; the best of 2 useless tries would reach about +0.108 by luck; deflated p = 0.054 (required once >= 10 trials; now 2) |
| win LL: CPCV median path better | required | pass | median 0.1135 vs 0.1355; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -2.29, one-sided p = 0.016 (two-sided 0.032), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0165 [-0.0301, -0.0043] |

**Decision:** F4 stack ext PASSES the gate against B0 grid slot at 'pre': every required check passed.

### Gate: G1 M1sw+ext2 vs B0 grid slot (pre)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | fail | -0.0154 [-0.0310, +0.0005] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0304 [-0.0497, -0.0107] over 24 races |
| win LL: deflated p < 0.05 | context | fail | per-race score +0.375 over 24 races; the best of 3 useless tries would reach about +0.178 by luck; deflated p = 0.181 (required once >= 10 trials; now 3) |
| win LL: CPCV median path better | required | pass | median 0.1161 vs 0.1355; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -1.84, one-sided p = 0.040 (two-sided 0.079), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0154 [-0.0291, -0.0022] |

**Decision:** G1 M1sw+ext2 does NOT pass the gate against B0 grid slot at 'pre' (failed: win LL: 95% CI on 2025 entirely below 0). Keep the incumbent; move the candidate to lab/.

### Gate: G2 B1sw+ext2 vs B0 grid slot (pre)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | fail | -0.0106 [-0.0272, +0.0062] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0279 [-0.0479, -0.0069] over 24 races |
| win LL: deflated p < 0.05 | context | fail | per-race score +0.248 over 24 races; the best of 2 useless tries would reach about +0.108 by luck; deflated p = 0.249 (required once >= 10 trials; now 2) |
| win LL: CPCV median path better | required | pass | median 0.1160 vs 0.1355; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | fail | statistic -1.21, one-sided p = 0.118 (two-sided 0.237), 24 races |
| win LL: block bootstrap (3 races) | context | fail | -0.0106 [-0.0266, +0.0064] |

**Decision:** G2 B1sw+ext2 does NOT pass the gate against B0 grid slot at 'pre' (failed: win LL: 95% CI on 2025 entirely below 0). Keep the incumbent; move the candidate to lab/.

### Gate: G3 LGBM+ext2 vs B0 grid slot (pre)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0166 [+0.0017, +0.0313] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0198 [-0.0053, +0.0442] over 24 races |
| win LL: deflated p < 0.05 | context | fail | per-race score -0.429 over 24 races; the best of 1 useless tries would reach about +0.000 by luck; deflated p = 0.975 (required once >= 10 trials; now 1) |
| win LL: CPCV median path better | required | fail | median 0.1467 vs 0.1355; better on 0 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | fail | statistic +2.10, one-sided p = 0.977 (two-sided 0.047), 24 races |
| win LL: block bootstrap (3 races) | context | fail | +0.0166 [-0.0016, +0.0332] |

**Decision:** G3 LGBM+ext2 does NOT pass the gate against B0 grid slot at 'pre' (failed: win LL: 95% CI on 2025 entirely below 0; podium LL: 95% CI on 2025 entirely below 0; win LL: CPCV median path better). Keep the incumbent; move the candidate to lab/.

### Gate: G4 T1+ext2 vs B0 grid slot (pre)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | fail | -0.0091 [-0.0243, +0.0065] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | -0.0153 [-0.0355, +0.0075] over 24 races |
| win LL: deflated p < 0.05 | context | fail | per-race score +0.230 over 24 races; the best of 1 useless tries would reach about +0.000 by luck; deflated p = 0.138 (required once >= 10 trials; now 1) |
| win LL: CPCV median path better | required | pass | median 0.1178 vs 0.1355; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | fail | statistic -1.13, one-sided p = 0.136 (two-sided 0.272), 24 races |
| win LL: block bootstrap (3 races) | context | fail | -0.0091 [-0.0247, +0.0073] |

**Decision:** G4 T1+ext2 does NOT pass the gate against B0 grid slot at 'pre' (failed: win LL: 95% CI on 2025 entirely below 0; podium LL: 95% CI on 2025 entirely below 0). Keep the incumbent; move the candidate to lab/.

### Gate: K1 stack M1ext+slot vs B0 grid slot (pre)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0168 [-0.0296, -0.0037] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0253 [-0.0411, -0.0096] over 24 races |
| win LL: deflated p < 0.05 | context | fail | per-race score +0.498 over 24 races; the best of 3 useless tries would reach about +0.178 by luck; deflated p = 0.077 (required once >= 10 trials; now 3) |
| win LL: CPCV median path better | required | pass | median 0.1134 vs 0.1355; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -2.44, one-sided p = 0.011 (two-sided 0.023), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0168 [-0.0297, -0.0053] |

**Decision:** K1 stack M1ext+slot PASSES the gate against B0 grid slot at 'pre': every required check passed.

### Gate: K2 stack M1ext2+slot vs B0 grid slot (pre)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0159 [-0.0307, -0.0008] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0311 [-0.0496, -0.0122] over 24 races |
| win LL: deflated p < 0.05 | context | fail | per-race score +0.407 over 24 races; the best of 2 useless tries would reach about +0.108 by luck; deflated p = 0.083 (required once >= 10 trials; now 2) |
| win LL: CPCV median path better | required | pass | median 0.1156 vs 0.1355; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -1.99, one-sided p = 0.029 (two-sided 0.058), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0159 [-0.0288, -0.0034] |

**Decision:** K2 stack M1ext2+slot PASSES the gate against B0 grid slot at 'pre': every required check passed.

### Gate: K3 stack M1+B1+slot vs B0 grid slot (pre)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | fail | -0.0125 [-0.0258, +0.0008] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0229 [-0.0356, -0.0100] over 24 races |
| win LL: deflated p < 0.05 | context | fail | per-race score +0.361 over 24 races; the best of 2 useless tries would reach about +0.108 by luck; deflated p = 0.123 (required once >= 10 trials; now 2) |
| win LL: CPCV median path better | required | pass | median 0.1156 vs 0.1355; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -1.77, one-sided p = 0.045 (two-sided 0.090), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0125 [-0.0226, -0.0029] |

**Decision:** K3 stack M1+B1+slot does NOT pass the gate against B0 grid slot at 'pre' (failed: win LL: 95% CI on 2025 entirely below 0). Keep the incumbent; move the candidate to lab/.

### Gate: K4 stack M1+slot fine vs B0 grid slot (pre)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | fail | -0.0125 [-0.0259, +0.0009] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0228 [-0.0354, -0.0101] over 24 races |
| win LL: deflated p < 0.05 | context | fail | per-race score +0.359 over 24 races; the best of 2 useless tries would reach about +0.108 by luck; deflated p = 0.125 (required once >= 10 trials; now 2) |
| win LL: CPCV median path better | required | pass | median 0.1156 vs 0.1355; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -1.76, one-sided p = 0.046 (two-sided 0.092), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0125 [-0.0226, -0.0027] |

**Decision:** K4 stack M1+slot fine does NOT pass the gate against B0 grid slot at 'pre' (failed: win LL: 95% CI on 2025 entirely below 0). Keep the incumbent; move the candidate to lab/.

### Gate: L1 stack M1ext+B1ext+slot vs B0 grid slot (pre)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0167 [-0.0295, -0.0036] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0252 [-0.0411, -0.0094] over 24 races |
| win LL: deflated p < 0.05 | context | pass | per-race score +0.497 over 24 races; the best of 2 useless tries would reach about +0.108 by luck; deflated p = 0.042 (required once >= 10 trials; now 2) |
| win LL: CPCV median path better | required | pass | median 0.1134 vs 0.1355; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -2.43, one-sided p = 0.012 (two-sided 0.023), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0167 [-0.0296, -0.0052] |

**Decision:** L1 stack M1ext+B1ext+slot PASSES the gate against B0 grid slot at 'pre': every required check passed.

### Gate: L2 K1 fine vs B0 grid slot (pre)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0168 [-0.0296, -0.0036] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0251 [-0.0410, -0.0094] over 24 races |
| win LL: deflated p < 0.05 | context | pass | per-race score +0.497 over 24 races; the best of 2 useless tries would reach about +0.108 by luck; deflated p = 0.042 (required once >= 10 trials; now 2) |
| win LL: CPCV median path better | required | pass | median 0.1134 vs 0.1355; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -2.43, one-sided p = 0.012 (two-sided 0.023), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0168 [-0.0297, -0.0052] |

**Decision:** L2 K1 fine PASSES the gate against B0 grid slot at 'pre': every required check passed.

### Gate: L3 T1 on K1 stack vs B0 grid slot (pre)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0192 [-0.0324, -0.0058] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0299 [-0.0476, -0.0103] over 24 races |
| win LL: deflated p < 0.05 | context | pass | per-race score +0.554 over 24 races; the best of 1 useless tries would reach about +0.000 by luck; deflated p = 0.007 (required once >= 10 trials; now 1) |
| win LL: CPCV median path better | required | pass | median 0.1140 vs 0.1355; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -2.71, one-sided p = 0.006 (two-sided 0.012), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0192 [-0.0320, -0.0076] |

**Decision:** L3 T1 on K1 stack PASSES the gate against B0 grid slot at 'pre': every required check passed.

### Gate: M1 stagewise vs B0 grid slot (pre)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | fail | -0.0122 [-0.0261, +0.0018] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0228 [-0.0360, -0.0093] over 24 races |
| win LL: deflated p < 0.05 | context | fail | per-race score +0.337 over 24 races; the best of 5 useless tries would reach about +0.249 by luck; deflated p = 0.342 (required once >= 10 trials; now 5) |
| win LL: CPCV median path better | required | pass | median 0.1157 vs 0.1355; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | fail | statistic -1.65, one-sided p = 0.056 (two-sided 0.112), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0122 [-0.0227, -0.0021] |

**Decision:** M1 stagewise does NOT pass the gate against B0 grid slot at 'pre' (failed: win LL: 95% CI on 2025 entirely below 0). Keep the incumbent; move the candidate to lab/.

### Gate: F1 M1sw+ext vs B0 grid slot (practice)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0836 [-0.1086, -0.0575] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | pass | -0.1725 [-0.2132, -0.1314] over 24 races |
| win LL: deflated p < 0.05 | context | pass | per-race score +1.267 over 24 races; the best of 2 useless tries would reach about +0.108 by luck; deflated p = 0.000 (required once >= 10 trials; now 2) |
| win LL: CPCV median path better | required | pass | median 0.1137 vs 0.1775; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -6.20, one-sided p = 0.000 (two-sided 0.000), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0836 [-0.1064, -0.0604] |

**Decision:** F1 M1sw+ext PASSES the gate against B0 grid slot at 'practice': every required check passed.

### Gate: F2 B1sw+ext vs B0 grid slot (practice)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0806 [-0.1067, -0.0525] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | pass | -0.1722 [-0.2174, -0.1263] over 24 races |
| win LL: deflated p < 0.05 | context | pass | per-race score +1.156 over 24 races; the best of 2 useless tries would reach about +0.108 by luck; deflated p = 0.001 (required once >= 10 trials; now 2) |
| win LL: CPCV median path better | required | pass | median 0.1142 vs 0.1775; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -5.66, one-sided p = 0.000 (two-sided 0.000), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0806 [-0.1037, -0.0558] |

**Decision:** F2 B1sw+ext PASSES the gate against B0 grid slot at 'practice': every required check passed.

### Gate: F3 T1+ext vs B0 grid slot (practice)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0785 [-0.1031, -0.0519] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | pass | -0.1620 [-0.2111, -0.1113] over 24 races |
| win LL: deflated p < 0.05 | context | pass | per-race score +1.196 over 24 races; the best of 1 useless tries would reach about +0.000 by luck; deflated p = 0.000 (required once >= 10 trials; now 1) |
| win LL: CPCV median path better | required | pass | median 0.1158 vs 0.1775; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -5.86, one-sided p = 0.000 (two-sided 0.000), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0785 [-0.0999, -0.0550] |

**Decision:** F3 T1+ext PASSES the gate against B0 grid slot at 'practice': every required check passed.

### Gate: F4 stack ext vs B0 grid slot (practice)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0835 [-0.1085, -0.0575] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | pass | -0.1724 [-0.2134, -0.1311] over 24 races |
| win LL: deflated p < 0.05 | context | pass | per-race score +1.265 over 24 races; the best of 2 useless tries would reach about +0.108 by luck; deflated p = 0.000 (required once >= 10 trials; now 2) |
| win LL: CPCV median path better | required | pass | median 0.1136 vs 0.1775; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -6.20, one-sided p = 0.000 (two-sided 0.000), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0835 [-0.1064, -0.0603] |

**Decision:** F4 stack ext PASSES the gate against B0 grid slot at 'practice': every required check passed.

### Gate: G1 M1sw+ext2 vs B0 grid slot (practice)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0822 [-0.1052, -0.0585] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | pass | -0.1782 [-0.2197, -0.1361] over 24 races |
| win LL: deflated p < 0.05 | context | pass | per-race score +1.364 over 24 races; the best of 3 useless tries would reach about +0.178 by luck; deflated p = 0.000 (required once >= 10 trials; now 3) |
| win LL: CPCV median path better | required | pass | median 0.1160 vs 0.1775; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -6.68, one-sided p = 0.000 (two-sided 0.000), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0822 [-0.1019, -0.0610] |

**Decision:** G1 M1sw+ext2 PASSES the gate against B0 grid slot at 'practice': every required check passed.

### Gate: G2 B1sw+ext2 vs B0 grid slot (practice)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0773 [-0.1023, -0.0510] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | pass | -0.1756 [-0.2221, -0.1287] over 24 races |
| win LL: deflated p < 0.05 | context | pass | per-race score +1.168 over 24 races; the best of 2 useless tries would reach about +0.108 by luck; deflated p = 0.000 (required once >= 10 trials; now 2) |
| win LL: CPCV median path better | required | pass | median 0.1160 vs 0.1775; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -5.72, one-sided p = 0.000 (two-sided 0.000), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0773 [-0.0985, -0.0538] |

**Decision:** G2 B1sw+ext2 PASSES the gate against B0 grid slot at 'practice': every required check passed.

### Gate: G3 LGBM+ext2 vs B0 grid slot (practice)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0511 [-0.0737, -0.0269] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | pass | -0.1192 [-0.1636, -0.0741] over 24 races |
| win LL: deflated p < 0.05 | context | pass | per-race score +0.847 over 24 races; the best of 1 useless tries would reach about +0.000 by luck; deflated p = 0.003 (required once >= 10 trials; now 1) |
| win LL: CPCV median path better | required | pass | median 0.1468 vs 0.1775; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -4.15, one-sided p = 0.000 (two-sided 0.000), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0511 [-0.0673, -0.0326] |

**Decision:** G3 LGBM+ext2 PASSES the gate against B0 grid slot at 'practice': every required check passed.

### Gate: G4 T1+ext2 vs B0 grid slot (practice)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0764 [-0.0998, -0.0513] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | pass | -0.1631 [-0.2123, -0.1126] over 24 races |
| win LL: deflated p < 0.05 | context | pass | per-race score +1.223 over 24 races; the best of 1 useless tries would reach about +0.000 by luck; deflated p = 0.000 (required once >= 10 trials; now 1) |
| win LL: CPCV median path better | required | pass | median 0.1178 vs 0.1775; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -5.99, one-sided p = 0.000 (two-sided 0.000), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0764 [-0.0975, -0.0534] |

**Decision:** G4 T1+ext2 PASSES the gate against B0 grid slot at 'practice': every required check passed.

### Gate: K1 stack M1ext+slot vs B0 grid slot (practice)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0835 [-0.1084, -0.0577] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | pass | -0.1724 [-0.2131, -0.1313] over 24 races |
| win LL: deflated p < 0.05 | context | pass | per-race score +1.279 over 24 races; the best of 3 useless tries would reach about +0.178 by luck; deflated p = 0.000 (required once >= 10 trials; now 3) |
| win LL: CPCV median path better | required | pass | median 0.1139 vs 0.1775; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -6.26, one-sided p = 0.000 (two-sided 0.000), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0835 [-0.1060, -0.0605] |

**Decision:** K1 stack M1ext+slot PASSES the gate against B0 grid slot at 'practice': every required check passed.

### Gate: K2 stack M1ext2+slot vs B0 grid slot (practice)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0821 [-0.1048, -0.0586] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | pass | -0.1781 [-0.2196, -0.1360] over 24 races |
| win LL: deflated p < 0.05 | context | pass | per-race score +1.376 over 24 races; the best of 2 useless tries would reach about +0.108 by luck; deflated p = 0.000 (required once >= 10 trials; now 2) |
| win LL: CPCV median path better | required | pass | median 0.1161 vs 0.1775; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -6.74, one-sided p = 0.000 (two-sided 0.000), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0821 [-0.1017, -0.0611] |

**Decision:** K2 stack M1ext2+slot PASSES the gate against B0 grid slot at 'practice': every required check passed.

### Gate: K3 stack M1+B1+slot vs B0 grid slot (practice)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0791 [-0.1061, -0.0515] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | pass | -0.1698 [-0.2131, -0.1268] over 24 races |
| win LL: deflated p < 0.05 | context | pass | per-race score +1.115 over 24 races; the best of 2 useless tries would reach about +0.108 by luck; deflated p = 0.000 (required once >= 10 trials; now 2) |
| win LL: CPCV median path better | required | pass | median 0.1160 vs 0.1775; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -5.46, one-sided p = 0.000 (two-sided 0.000), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0791 [-0.1023, -0.0553] |

**Decision:** K3 stack M1+B1+slot PASSES the gate against B0 grid slot at 'practice': every required check passed.

### Gate: K4 stack M1+slot fine vs B0 grid slot (practice)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0792 [-0.1061, -0.0518] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | pass | -0.1697 [-0.2127, -0.1271] over 24 races |
| win LL: deflated p < 0.05 | context | pass | per-race score +1.123 over 24 races; the best of 2 useless tries would reach about +0.108 by luck; deflated p = 0.000 (required once >= 10 trials; now 2) |
| win LL: CPCV median path better | required | pass | median 0.1161 vs 0.1775; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -5.50, one-sided p = 0.000 (two-sided 0.000), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0792 [-0.1023, -0.0555] |

**Decision:** K4 stack M1+slot fine PASSES the gate against B0 grid slot at 'practice': every required check passed.

### Gate: L1 stack M1ext+B1ext+slot vs B0 grid slot (practice)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0834 [-0.1084, -0.0575] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | pass | -0.1724 [-0.2133, -0.1313] over 24 races |
| win LL: deflated p < 0.05 | context | pass | per-race score +1.273 over 24 races; the best of 2 useless tries would reach about +0.108 by luck; deflated p = 0.000 (required once >= 10 trials; now 2) |
| win LL: CPCV median path better | required | pass | median 0.1138 vs 0.1775; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -6.24, one-sided p = 0.000 (two-sided 0.000), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0834 [-0.1060, -0.0604] |

**Decision:** L1 stack M1ext+B1ext+slot PASSES the gate against B0 grid slot at 'practice': every required check passed.

### Gate: L2 K1 fine vs B0 grid slot (practice)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0835 [-0.1084, -0.0577] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | pass | -0.1723 [-0.2127, -0.1316] over 24 races |
| win LL: deflated p < 0.05 | context | pass | per-race score +1.279 over 24 races; the best of 2 useless tries would reach about +0.108 by luck; deflated p = 0.000 (required once >= 10 trials; now 2) |
| win LL: CPCV median path better | required | pass | median 0.1139 vs 0.1775; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -6.27, one-sided p = 0.000 (two-sided 0.000), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0835 [-0.1061, -0.0605] |

**Decision:** L2 K1 fine PASSES the gate against B0 grid slot at 'practice': every required check passed.

### Gate: L3 T1 on K1 stack vs B0 grid slot (practice)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0859 [-0.1112, -0.0594] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | pass | -0.1770 [-0.2225, -0.1299] over 24 races |
| win LL: deflated p < 0.05 | context | pass | per-race score +1.279 over 24 races; the best of 1 useless tries would reach about +0.000 by luck; deflated p = 0.000 (required once >= 10 trials; now 1) |
| win LL: CPCV median path better | required | pass | median 0.1149 vs 0.1775; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -6.27, one-sided p = 0.000 (two-sided 0.000), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0859 [-0.1088, -0.0621] |

**Decision:** L3 T1 on K1 stack PASSES the gate against B0 grid slot at 'practice': every required check passed.

### Gate: M1 stagewise vs B0 grid slot (practice)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0792 [-0.1061, -0.0516] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | pass | -0.1703 [-0.2133, -0.1275] over 24 races |
| win LL: deflated p < 0.05 | context | pass | per-race score +1.117 over 24 races; the best of 4 useless tries would reach about +0.219 by luck; deflated p = 0.001 (required once >= 10 trials; now 4) |
| win LL: CPCV median path better | required | pass | median 0.1155 vs 0.1775; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -5.47, one-sided p = 0.000 (two-sided 0.000), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0792 [-0.1024, -0.0555] |

**Decision:** M1 stagewise PASSES the gate against B0 grid slot at 'practice': every required check passed.

### Gate: F1 M1sw+ext vs B0 grid slot (quali)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0109 [-0.0213, -0.0004] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | -0.0079 [-0.0241, +0.0104] over 24 races |
| win LL: deflated p < 0.05 | context | fail | per-race score +0.407 over 24 races; the best of 2 useless tries would reach about +0.108 by luck; deflated p = 0.089 (required once >= 10 trials; now 2) |
| win LL: CPCV median path better | required | pass | median 0.1000 vs 0.1190; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -1.99, one-sided p = 0.029 (two-sided 0.058), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0109 [-0.0222, -0.0002] |

**Decision:** F1 M1sw+ext does NOT pass the gate against B0 grid slot at 'quali' (failed: podium LL: 95% CI on 2025 entirely below 0). Keep the incumbent; move the candidate to lab/.

### Gate: F2 B1sw+ext vs B0 grid slot (quali)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0107 [-0.0203, -0.0008] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | -0.0089 [-0.0256, +0.0099] over 24 races |
| win LL: deflated p < 0.05 | context | fail | per-race score +0.427 over 24 races; the best of 2 useless tries would reach about +0.108 by luck; deflated p = 0.080 (required once >= 10 trials; now 2) |
| win LL: CPCV median path better | required | pass | median 0.1006 vs 0.1190; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -2.09, one-sided p = 0.024 (two-sided 0.047), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0107 [-0.0202, -0.0016] |

**Decision:** F2 B1sw+ext does NOT pass the gate against B0 grid slot at 'quali' (failed: podium LL: 95% CI on 2025 entirely below 0). Keep the incumbent; move the candidate to lab/.

### Gate: F3 T1+ext vs B0 grid slot (quali)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0138 [-0.0227, -0.0047] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | -0.0058 [-0.0309, +0.0245] over 24 races |
| win LL: deflated p < 0.05 | context | pass | per-race score +0.592 over 24 races; the best of 1 useless tries would reach about +0.000 by luck; deflated p = 0.007 (required once >= 10 trials; now 1) |
| win LL: CPCV median path better | required | pass | median 0.1023 vs 0.1190; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -2.90, one-sided p = 0.004 (two-sided 0.008), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0138 [-0.0224, -0.0057] |

**Decision:** F3 T1+ext does NOT pass the gate against B0 grid slot at 'quali' (failed: podium LL: 95% CI on 2025 entirely below 0). Keep the incumbent; move the candidate to lab/.

### Gate: F4 stack ext vs B0 grid slot (quali)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0110 [-0.0212, -0.0006] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | -0.0082 [-0.0244, +0.0099] over 24 races |
| win LL: deflated p < 0.05 | context | fail | per-race score +0.415 over 24 races; the best of 2 useless tries would reach about +0.108 by luck; deflated p = 0.084 (required once >= 10 trials; now 2) |
| win LL: CPCV median path better | required | pass | median 0.1001 vs 0.1190; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -2.03, one-sided p = 0.027 (two-sided 0.054), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0110 [-0.0220, -0.0005] |

**Decision:** F4 stack ext does NOT pass the gate against B0 grid slot at 'quali' (failed: podium LL: 95% CI on 2025 entirely below 0). Keep the incumbent; move the candidate to lab/.

### Gate: G1 M1sw+ext2 vs B0 grid slot (quali)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | fail | -0.0081 [-0.0177, +0.0016] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | -0.0093 [-0.0266, +0.0096] over 24 races |
| win LL: deflated p < 0.05 | context | fail | per-race score +0.320 over 24 races; the best of 3 useless tries would reach about +0.178 by luck; deflated p = 0.247 (required once >= 10 trials; now 3) |
| win LL: CPCV median path better | required | pass | median 0.1020 vs 0.1190; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | fail | statistic -1.57, one-sided p = 0.065 (two-sided 0.130), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0081 [-0.0154, -0.0009] |

**Decision:** G1 M1sw+ext2 does NOT pass the gate against B0 grid slot at 'quali' (failed: win LL: 95% CI on 2025 entirely below 0; podium LL: 95% CI on 2025 entirely below 0). Keep the incumbent; move the candidate to lab/.

### Gate: G2 B1sw+ext2 vs B0 grid slot (quali)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | fail | -0.0074 [-0.0175, +0.0028] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | -0.0097 [-0.0274, +0.0097] over 24 races |
| win LL: deflated p < 0.05 | context | fail | per-race score +0.281 over 24 races; the best of 2 useless tries would reach about +0.108 by luck; deflated p = 0.208 (required once >= 10 trials; now 2) |
| win LL: CPCV median path better | required | pass | median 0.1029 vs 0.1190; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | fail | statistic -1.38, one-sided p = 0.091 (two-sided 0.182), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0074 [-0.0148, -0.0005] |

**Decision:** G2 B1sw+ext2 does NOT pass the gate against B0 grid slot at 'quali' (failed: win LL: 95% CI on 2025 entirely below 0; podium LL: 95% CI on 2025 entirely below 0). Keep the incumbent; move the candidate to lab/.

### Gate: G3 LGBM+ext2 vs B0 grid slot (quali)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0299 [+0.0160, +0.0440] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0344 [+0.0177, +0.0505] over 24 races |
| win LL: deflated p < 0.05 | context | fail | per-race score -0.837 over 24 races; the best of 1 useless tries would reach about +0.000 by luck; deflated p = 1.000 (required once >= 10 trials; now 1) |
| win LL: CPCV median path better | required | fail | median 0.1297 vs 0.1190; better on 0 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | fail | statistic +4.10, one-sided p = 1.000 (two-sided 0.000), 24 races |
| win LL: block bootstrap (3 races) | context | fail | +0.0299 [+0.0144, +0.0450] |

**Decision:** G3 LGBM+ext2 does NOT pass the gate against B0 grid slot at 'quali' (failed: win LL: 95% CI on 2025 entirely below 0; podium LL: 95% CI on 2025 entirely below 0; win LL: CPCV median path better). Keep the incumbent; move the candidate to lab/.

### Gate: G4 T1+ext2 vs B0 grid slot (quali)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | fail | -0.0085 [-0.0173, +0.0005] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | -0.0095 [-0.0344, +0.0208] over 24 races |
| win LL: deflated p < 0.05 | context | pass | per-race score +0.369 over 24 races; the best of 1 useless tries would reach about +0.000 by luck; deflated p = 0.043 (required once >= 10 trials; now 1) |
| win LL: CPCV median path better | required | pass | median 0.1032 vs 0.1190; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -1.81, one-sided p = 0.042 (two-sided 0.084), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0085 [-0.0140, -0.0027] |

**Decision:** G4 T1+ext2 does NOT pass the gate against B0 grid slot at 'quali' (failed: win LL: 95% CI on 2025 entirely below 0; podium LL: 95% CI on 2025 entirely below 0). Keep the incumbent; move the candidate to lab/.

### Gate: K1 stack M1ext+slot vs B0 grid slot (quali)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0106 [-0.0208, -0.0005] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | -0.0081 [-0.0242, +0.0097] over 24 races |
| win LL: deflated p < 0.05 | context | fail | per-race score +0.406 over 24 races; the best of 3 useless tries would reach about +0.178 by luck; deflated p = 0.148 (required once >= 10 trials; now 3) |
| win LL: CPCV median path better | required | pass | median 0.0997 vs 0.1190; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -1.99, one-sided p = 0.029 (two-sided 0.059), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0106 [-0.0216, -0.0003] |

**Decision:** K1 stack M1ext+slot does NOT pass the gate against B0 grid slot at 'quali' (failed: podium LL: 95% CI on 2025 entirely below 0). Keep the incumbent; move the candidate to lab/.

### Gate: K2 stack M1ext2+slot vs B0 grid slot (quali)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | fail | -0.0077 [-0.0174, +0.0019] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | -0.0098 [-0.0270, +0.0087] over 24 races |
| win LL: deflated p < 0.05 | context | fail | per-race score +0.307 over 24 races; the best of 2 useless tries would reach about +0.108 by luck; deflated p = 0.166 (required once >= 10 trials; now 2) |
| win LL: CPCV median path better | required | pass | median 0.1020 vs 0.1190; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | fail | statistic -1.51, one-sided p = 0.073 (two-sided 0.146), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0077 [-0.0151, -0.0005] |

**Decision:** K2 stack M1ext2+slot does NOT pass the gate against B0 grid slot at 'quali' (failed: win LL: 95% CI on 2025 entirely below 0; podium LL: 95% CI on 2025 entirely below 0). Keep the incumbent; move the candidate to lab/.

### Gate: K3 stack M1+B1+slot vs B0 grid slot (quali)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | fail | -0.0064 [-0.0196, +0.0071] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | -0.0112 [-0.0309, +0.0106] over 24 races |
| win LL: deflated p < 0.05 | context | fail | per-race score +0.187 over 24 races; the best of 2 useless tries would reach about +0.108 by luck; deflated p = 0.353 (required once >= 10 trials; now 2) |
| win LL: CPCV median path better | required | pass | median 0.0987 vs 0.1190; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | fail | statistic -0.92, one-sided p = 0.184 (two-sided 0.368), 24 races |
| win LL: block bootstrap (3 races) | context | fail | -0.0064 [-0.0211, +0.0069] |

**Decision:** K3 stack M1+B1+slot does NOT pass the gate against B0 grid slot at 'quali' (failed: win LL: 95% CI on 2025 entirely below 0; podium LL: 95% CI on 2025 entirely below 0). Keep the incumbent; move the candidate to lab/.

### Gate: K4 stack M1+slot fine vs B0 grid slot (quali)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | fail | -0.0063 [-0.0196, +0.0072] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | -0.0113 [-0.0311, +0.0104] over 24 races |
| win LL: deflated p < 0.05 | context | fail | per-race score +0.184 over 24 races; the best of 2 useless tries would reach about +0.108 by luck; deflated p = 0.359 (required once >= 10 trials; now 2) |
| win LL: CPCV median path better | required | pass | median 0.0986 vs 0.1190; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | fail | statistic -0.90, one-sided p = 0.189 (two-sided 0.378), 24 races |
| win LL: block bootstrap (3 races) | context | fail | -0.0063 [-0.0211, +0.0070] |

**Decision:** K4 stack M1+slot fine does NOT pass the gate against B0 grid slot at 'quali' (failed: win LL: 95% CI on 2025 entirely below 0; podium LL: 95% CI on 2025 entirely below 0). Keep the incumbent; move the candidate to lab/.

### Gate: L1 stack M1ext+B1ext+slot vs B0 grid slot (quali)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0108 [-0.0209, -0.0007] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | -0.0084 [-0.0244, +0.0095] over 24 races |
| win LL: deflated p < 0.05 | context | fail | per-race score +0.417 over 24 races; the best of 2 useless tries would reach about +0.108 by luck; deflated p = 0.081 (required once >= 10 trials; now 2) |
| win LL: CPCV median path better | required | pass | median 0.0998 vs 0.1190; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -2.04, one-sided p = 0.026 (two-sided 0.053), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0108 [-0.0216, -0.0006] |

**Decision:** L1 stack M1ext+B1ext+slot does NOT pass the gate against B0 grid slot at 'quali' (failed: podium LL: 95% CI on 2025 entirely below 0). Keep the incumbent; move the candidate to lab/.

### Gate: L2 K1 fine vs B0 grid slot (quali)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0106 [-0.0208, -0.0005] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | -0.0081 [-0.0242, +0.0095] over 24 races |
| win LL: deflated p < 0.05 | context | fail | per-race score +0.406 over 24 races; the best of 2 useless tries would reach about +0.108 by luck; deflated p = 0.086 (required once >= 10 trials; now 2) |
| win LL: CPCV median path better | required | pass | median 0.0997 vs 0.1190; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -1.99, one-sided p = 0.029 (two-sided 0.059), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0106 [-0.0216, -0.0003] |

**Decision:** L2 K1 fine does NOT pass the gate against B0 grid slot at 'quali' (failed: podium LL: 95% CI on 2025 entirely below 0). Keep the incumbent; move the candidate to lab/.

### Gate: L3 T1 on K1 stack vs B0 grid slot (quali)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0130 [-0.0234, -0.0030] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | -0.0060 [-0.0310, +0.0258] over 24 races |
| win LL: deflated p < 0.05 | context | pass | per-race score +0.498 over 24 races; the best of 1 useless tries would reach about +0.000 by luck; deflated p = 0.011 (required once >= 10 trials; now 1) |
| win LL: CPCV median path better | required | pass | median 0.1006 vs 0.1190; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -2.44, one-sided p = 0.011 (two-sided 0.023), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0130 [-0.0244, -0.0026] |

**Decision:** L3 T1 on K1 stack does NOT pass the gate against B0 grid slot at 'quali' (failed: podium LL: 95% CI on 2025 entirely below 0). Keep the incumbent; move the candidate to lab/.

### Gate: M1 stagewise vs B0 grid slot (quali)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0033 [-0.0162, +0.0235] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | -0.0030 [-0.0269, +0.0230] over 24 races |
| win LL: deflated p < 0.05 | context | fail | per-race score -0.065 over 24 races; the best of 4 useless tries would reach about +0.219 by luck; deflated p = 0.912 (required once >= 10 trials; now 4) |
| win LL: CPCV median path better | required | pass | median 0.1017 vs 0.1190; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | fail | statistic +0.32, one-sided p = 0.623 (two-sided 0.754), 24 races |
| win LL: block bootstrap (3 races) | context | fail | +0.0033 [-0.0199, +0.0244] |

**Decision:** M1 stagewise does NOT pass the gate against B0 grid slot at 'quali' (failed: win LL: 95% CI on 2025 entirely below 0; podium LL: 95% CI on 2025 entirely below 0). Keep the incumbent; move the candidate to lab/.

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
| K1 | practice | 3 |
| K1 | pre | 3 |
| K1 | quali | 3 |
| K2 | practice | 2 |
| K2 | pre | 2 |
| K2 | quali | 2 |
| K3 | practice | 2 |
| K3 | pre | 2 |
| K3 | quali | 2 |
| K4 | practice | 2 |
| K4 | pre | 2 |
| K4 | quali | 2 |
| L1 | practice | 2 |
| L1 | pre | 2 |
| L1 | quali | 2 |
| L2 | practice | 2 |
| L2 | pre | 2 |
| L2 | quali | 2 |
| L3 | practice | 1 |
| L3 | pre | 1 |
| L3 | quali | 1 |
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
| stagewise PL | pre | 5 |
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

### Benjamini-Hochberg over every gate of this phase (q = 0.05)

p = one-sided paired-bootstrap p-value (win LL, 2025) that the candidate is better than B0.

| Moment | Candidate | p | BH-adjusted | Result |
|---|---|---|---|---|
| pre | F1 M1sw+ext | 0.0094 | 0.0188 | discovery |
| pre | F2 B1sw+ext | 0.0286 | 0.0423 | discovery |
| pre | F3 T1+ext | 0.0425 | 0.0551 | no |
| pre | F4 stack ext | 0.0094 | 0.0188 | discovery |
| pre | G1 M1sw+ext2 | 0.0291 | 0.0423 | discovery |
| pre | G2 B1sw+ext2 | 0.1038 | 0.1186 | no |
| pre | G3 LGBM+ext2 | 0.9850 | 1.0000 | no |
| pre | G4 T1+ext2 | 0.1218 | 0.1359 | no |
| pre | K1 stack M1ext+slot | 0.0061 | 0.0135 | discovery |
| pre | K2 stack M1ext2+slot | 0.0204 | 0.0320 | discovery |
| pre | K3 stack M1+B1+slot | 0.0346 | 0.0464 | discovery |
| pre | K4 stack M1+slot fine | 0.0348 | 0.0464 | discovery |
| pre | L1 stack M1ext+B1ext+slot | 0.0062 | 0.0135 | discovery |
| pre | L2 K1 fine | 0.0061 | 0.0135 | discovery |
| pre | L3 T1 on K1 stack | 0.0020 | 0.0053 | discovery |
| pre | M1 stagewise | 0.0446 | 0.0563 | no |
| practice | F1 M1sw+ext | 0.0001 | 0.0003 | discovery |
| practice | F2 B1sw+ext | 0.0001 | 0.0003 | discovery |
| practice | F3 T1+ext | 0.0001 | 0.0003 | discovery |
| practice | F4 stack ext | 0.0001 | 0.0003 | discovery |
| practice | G1 M1sw+ext2 | 0.0001 | 0.0003 | discovery |
| practice | G2 B1sw+ext2 | 0.0001 | 0.0003 | discovery |
| practice | G3 LGBM+ext2 | 0.0001 | 0.0003 | discovery |
| practice | G4 T1+ext2 | 0.0001 | 0.0003 | discovery |
| practice | K1 stack M1ext+slot | 0.0001 | 0.0003 | discovery |
| practice | K2 stack M1ext2+slot | 0.0001 | 0.0003 | discovery |
| practice | K3 stack M1+B1+slot | 0.0001 | 0.0003 | discovery |
| practice | K4 stack M1+slot fine | 0.0001 | 0.0003 | discovery |
| practice | L1 stack M1ext+B1ext+slot | 0.0001 | 0.0003 | discovery |
| practice | L2 K1 fine | 0.0001 | 0.0003 | discovery |
| practice | L3 T1 on K1 stack | 0.0001 | 0.0003 | discovery |
| practice | M1 stagewise | 0.0001 | 0.0003 | discovery |
| quali | F1 M1sw+ext | 0.0203 | 0.0320 | discovery |
| quali | F2 B1sw+ext | 0.0170 | 0.0320 | discovery |
| quali | F3 T1+ext | 0.0015 | 0.0042 | discovery |
| quali | F4 stack ext | 0.0189 | 0.0320 | discovery |
| quali | G1 M1sw+ext2 | 0.0530 | 0.0652 | no |
| quali | G2 B1sw+ext2 | 0.0776 | 0.0908 | no |
| quali | G3 LGBM+ext2 | 1.0000 | 1.0000 | no |
| quali | G4 T1+ext2 | 0.0328 | 0.0463 | discovery |
| quali | K1 stack M1ext+slot | 0.0207 | 0.0320 | discovery |
| quali | K2 stack M1ext2+slot | 0.0597 | 0.0716 | no |
| quali | K3 stack M1+B1+slot | 0.1769 | 0.1928 | no |
| quali | K4 stack M1+slot fine | 0.1808 | 0.1928 | no |
| quali | L1 stack M1ext+B1ext+slot | 0.0188 | 0.0320 | discovery |
| quali | L2 K1 fine | 0.0207 | 0.0320 | discovery |
| quali | L3 T1 on K1 stack | 0.0047 | 0.0119 | discovery |
| quali | M1 stagewise | 0.6376 | 0.6654 | no |

## Why B1 / M1 lose to the grid on the winner (after qualifying)

Walk-forward predictions, 2025. 'Pole won' and 'Favourite won' are what happened; the P_win columns are what each model said on average.

| Model | Pole P_win | Pole won | Favourite P_win | Favourite won | P_win of winner | Races |
|---|---|---|---|---|---|---|
| B0 grid slot | 0.463 | 0.667 | 0.463 | 0.667 | 0.357 | 24 |

Best Plackett-Luce temperature per group of places (scores fitted once on 2018-2023, measured on 2024-2025; beta = 1: the model's own scale is right for those places, beta > 1: the model is too flat there):

| Model | 1 | 2-3 | 4-10 | 11-30 |
|---|---|---|---|---|
| B1 logistic | 1.94 | 1.46 | 1.13 | 0.20 |
| M1 strength | 2.08 | 1.51 | 1.15 | 0.20 |

## Recommendation for reports/final_config.json (not changed in Phase 15)

No pool was gated.
Re-check: F1 M1sw+ext passes gate_v2 against B0 at 'pre'; worth a dedicated phase before any config change.
Re-check: F4 stack ext passes gate_v2 against B0 at 'pre'; worth a dedicated phase before any config change.
Re-check: K1 stack M1ext+slot passes gate_v2 against B0 at 'pre'; worth a dedicated phase before any config change.
Re-check: K2 stack M1ext2+slot passes gate_v2 against B0 at 'pre'; worth a dedicated phase before any config change.
Re-check: L1 stack M1ext+B1ext+slot passes gate_v2 against B0 at 'pre'; worth a dedicated phase before any config change.
Re-check: L2 K1 fine passes gate_v2 against B0 at 'pre'; worth a dedicated phase before any config change.
Re-check: L3 T1 on K1 stack passes gate_v2 against B0 at 'pre'; worth a dedicated phase before any config change.
Re-check: F1 M1sw+ext passes gate_v2 against B0 at 'practice'; worth a dedicated phase before any config change.
Re-check: F2 B1sw+ext passes gate_v2 against B0 at 'practice'; worth a dedicated phase before any config change.
Re-check: F3 T1+ext passes gate_v2 against B0 at 'practice'; worth a dedicated phase before any config change.
Re-check: F4 stack ext passes gate_v2 against B0 at 'practice'; worth a dedicated phase before any config change.
Re-check: G1 M1sw+ext2 passes gate_v2 against B0 at 'practice'; worth a dedicated phase before any config change.
Re-check: G2 B1sw+ext2 passes gate_v2 against B0 at 'practice'; worth a dedicated phase before any config change.
Re-check: G3 LGBM+ext2 passes gate_v2 against B0 at 'practice'; worth a dedicated phase before any config change.
Re-check: G4 T1+ext2 passes gate_v2 against B0 at 'practice'; worth a dedicated phase before any config change.
Re-check: K1 stack M1ext+slot passes gate_v2 against B0 at 'practice'; worth a dedicated phase before any config change.
Re-check: K2 stack M1ext2+slot passes gate_v2 against B0 at 'practice'; worth a dedicated phase before any config change.
Re-check: K3 stack M1+B1+slot passes gate_v2 against B0 at 'practice'; worth a dedicated phase before any config change.
Re-check: K4 stack M1+slot fine passes gate_v2 against B0 at 'practice'; worth a dedicated phase before any config change.
Re-check: L1 stack M1ext+B1ext+slot passes gate_v2 against B0 at 'practice'; worth a dedicated phase before any config change.
Re-check: L2 K1 fine passes gate_v2 against B0 at 'practice'; worth a dedicated phase before any config change.
Re-check: L3 T1 on K1 stack passes gate_v2 against B0 at 'practice'; worth a dedicated phase before any config change.
Re-check: M1 stagewise passes gate_v2 against B0 at 'practice'; worth a dedicated phase before any config change.

## Run times (last validation run, this machine)

| validation | model | seconds |
|---|---|---|
| cpcv | B0 grid slot | 23 |
| cpcv | F1 M1sw+ext | 2715 |
| cpcv | F3 T1+ext | 175 |
| cpcv | K1 stack M1ext+slot | 4624 |
| cpcv | L1 stack M1ext+B1ext+slot | 3352 |
| cpcv | L2 K1 fine | 5099 |
| cpcv | L3 T1 on K1 stack | 2129 |
| cpcv | M1 stagewise | 3548 |
| walk_forward | all | 7966 |
Total: 493.9 min.

