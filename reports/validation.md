# pitwall validation (Phase 15)

Generated 2026-12-25 (git 67cd0b7). Data fingerprint(s): 068b0bc501f2, 1264e0ce8cbb, 1b99ba66e3d5, 40e791bea0de, 5ea64a7fcd96, 6f091d0bcf72, 857515c02cf8, 9b8652b5d9d6, a96f44977aff. 2026 is never used.

- **Walk-forward** (primary, time-honest): every race of 2024-2025 predicted by models trained only on earlier races. The gate season is 2025.
- **CPCV** (robustness check): races 2018-2025 in 8 time blocks, every pair of blocks as test (28 splits), 10-race embargo after each test block, assembled into 7 full backtest paths. Log loss = binary log loss over driver rows.
- Lower log loss is better. P5 / P95 are interpolated from the 7 path scores.

## Moment: pre

| Model | WF win LL 2024-25 | WF win LL 2025 | CPCV win mean | win P5 | win median | win P95 | CPCV podium mean | podium P5 | podium median | podium P95 |
|---|---|---|---|---|---|---|---|---|---|---|
| B0 grid slot | 0.1473 | 0.1394 | 0.1355 | 0.1345 | 0.1355 | 0.1363 | 0.2916 | 0.2911 | 0.2915 | 0.2925 |
| B1 logistic | 0.1439 | 0.1415 | 0.1293 | 0.1285 | 0.1292 | 0.1302 | 0.2713 | 0.2693 | 0.2714 | 0.2733 |
| B2 LightGBM | 0.1502 | 0.1469 | 0.1490 | 0.1445 | 0.1499 | 0.1510 | 0.3111 | 0.3052 | 0.3113 | 0.3159 |
| M1 strength | 0.1442 | 0.1407 | 0.1299 | 0.1278 | 0.1294 | 0.1324 | 0.2743 | 0.2696 | 0.2740 | 0.2797 |
| M1-pure strength | 0.1673 | 0.1630 | — | — | — | — | — | — | — | — |
| M3 simulator | 0.1681 | 0.1634 | — | — | — | — | — | — | — | — |
| B1 stagewise | 0.1382 | 0.1330 | 0.1167 | 0.1163 | 0.1166 | 0.1172 | 0.2590 | 0.2579 | 0.2594 | 0.2600 |
| M1 stagewise | 0.1343 | 0.1272 | 0.1159 | 0.1149 | 0.1157 | 0.1176 | 0.2589 | 0.2563 | 0.2585 | 0.2624 |
| M4 Bayesian | 0.1500 | 0.1489 | 0.1683 | 0.1654 | 0.1687 | 0.1716 | 0.3531 | 0.3448 | 0.3521 | 0.3611 |
| D1 reliability | 0.1434 | 0.1411 | 0.1302 | 0.1293 | 0.1303 | 0.1310 | 0.2727 | 0.2704 | 0.2724 | 0.2748 |
| E1 Hedge | 0.1437 | 0.1415 | 0.1300 | 0.1293 | 0.1301 | 0.1306 | 0.2736 | 0.2721 | 0.2737 | 0.2754 |
| G1 GP pace | 0.1465 | 0.1448 | 0.1342 | 0.1320 | 0.1347 | 0.1354 | 0.2784 | 0.2740 | 0.2787 | 0.2813 |
| H1 HMM regime | 0.1460 | 0.1449 | 0.1347 | 0.1315 | 0.1353 | 0.1371 | 0.2840 | 0.2770 | 0.2848 | 0.2891 |
| PF1 particle | 0.1447 | 0.1431 | 0.1356 | 0.1339 | 0.1355 | 0.1380 | 0.2840 | 0.2802 | 0.2844 | 0.2889 |
| R1 Glicko-2 | 0.1434 | 0.1417 | 0.1337 | 0.1311 | 0.1346 | 0.1352 | 0.2834 | 0.2773 | 0.2848 | 0.2872 |
| S1 circuit EB | 0.1445 | 0.1429 | 0.1324 | 0.1302 | 0.1329 | 0.1338 | 0.2798 | 0.2751 | 0.2796 | 0.2836 |
| T1 Thurstone | 0.1382 | 0.1354 | 0.1198 | 0.1177 | 0.1195 | 0.1222 | 0.2618 | 0.2586 | 0.2636 | 0.2638 |
| V1 GARCH | 0.1440 | 0.1423 | 0.1325 | 0.1303 | 0.1326 | 0.1344 | 0.2804 | 0.2755 | 0.2800 | 0.2855 |
| X1 M1sw+team | 0.1346 | 0.1280 | 0.1162 | 0.1151 | 0.1161 | 0.1180 | 0.2592 | 0.2566 | 0.2590 | 0.2626 |
| X2 M1sw+team+DNF | 0.1344 | 0.1277 | 0.1167 | 0.1156 | 0.1165 | 0.1184 | 0.2596 | 0.2568 | 0.2592 | 0.2633 |
| X3 Hedge stagewise | 0.1372 | 0.1329 | 0.1163 | 0.1150 | 0.1165 | 0.1176 | 0.2572 | 0.2544 | 0.2572 | 0.2594 |
| X4 Hedge grid | 0.1379 | 0.1345 | 0.1170 | 0.1151 | 0.1171 | 0.1190 | 0.2580 | 0.2542 | 0.2584 | 0.2606 |
| X5 M1sw fine | 0.1343 | 0.1272 | 0.1159 | 0.1149 | 0.1157 | 0.1176 | 0.2591 | 0.2565 | 0.2587 | 0.2627 |
| X6 stack M1+B1 | 0.1342 | 0.1273 | 0.1158 | 0.1148 | 0.1156 | 0.1175 | 0.2586 | 0.2561 | 0.2583 | 0.2621 |
| X7 slot sw | 0.1526 | 0.1421 | 0.1337 | 0.1333 | 0.1336 | 0.1339 | 0.2968 | 0.2964 | 0.2970 | 0.2974 |
| X8 stack M1+slot | 0.1340 | 0.1269 | 0.1158 | 0.1148 | 0.1156 | 0.1174 | 0.2588 | 0.2561 | 0.2585 | 0.2623 |

![CPCV paths, pre](validation_cpcv_pre.png)

## Moment: practice

| Model | WF win LL 2024-25 | WF win LL 2025 | CPCV win mean | win P5 | win median | win P95 | CPCV podium mean | podium P5 | podium median | podium P95 |
|---|---|---|---|---|---|---|---|---|---|---|
| B0 grid slot | 0.2044 | 0.2057 | 0.1770 | 0.1741 | 0.1775 | 0.1787 | 0.3669 | 0.3625 | 0.3669 | 0.3704 |
| B1 logistic | 0.1439 | 0.1415 | 0.1292 | 0.1283 | 0.1292 | 0.1301 | 0.2716 | 0.2695 | 0.2720 | 0.2735 |
| B2 LightGBM | 0.1525 | 0.1507 | 0.1489 | 0.1458 | 0.1492 | 0.1517 | 0.3105 | 0.3066 | 0.3099 | 0.3147 |
| M1 strength | 0.1442 | 0.1406 | 0.1297 | 0.1277 | 0.1293 | 0.1323 | 0.2744 | 0.2696 | 0.2742 | 0.2799 |
| M1-pure strength | 0.1675 | 0.1630 | — | — | — | — | — | — | — | — |
| M3 simulator | 0.1681 | 0.1635 | — | — | — | — | — | — | — | — |
| B1 stagewise | 0.1386 | 0.1327 | 0.1166 | 0.1162 | 0.1165 | 0.1171 | 0.2595 | 0.2583 | 0.2596 | 0.2605 |
| M1 stagewise | 0.1344 | 0.1267 | 0.1157 | 0.1146 | 0.1155 | 0.1174 | 0.2591 | 0.2563 | 0.2590 | 0.2627 |
| M4 Bayesian | 0.1504 | 0.1491 | 0.1683 | 0.1655 | 0.1687 | 0.1715 | 0.3532 | 0.3451 | 0.3521 | 0.3610 |
| D1 reliability | 0.1433 | 0.1409 | 0.1300 | 0.1291 | 0.1302 | 0.1309 | 0.2728 | 0.2706 | 0.2727 | 0.2749 |
| E1 Hedge | 0.1438 | 0.1413 | 0.1300 | 0.1292 | 0.1300 | 0.1305 | 0.2740 | 0.2725 | 0.2743 | 0.2756 |
| G1 GP pace | 0.1467 | 0.1447 | 0.1341 | 0.1319 | 0.1348 | 0.1353 | 0.2787 | 0.2742 | 0.2793 | 0.2816 |
| H1 HMM regime | 0.1462 | 0.1448 | 0.1346 | 0.1313 | 0.1351 | 0.1370 | 0.2841 | 0.2771 | 0.2848 | 0.2893 |
| PF1 particle | 0.1449 | 0.1430 | 0.1356 | 0.1337 | 0.1354 | 0.1379 | 0.2842 | 0.2803 | 0.2849 | 0.2889 |
| R1 Glicko-2 | 0.1435 | 0.1416 | 0.1336 | 0.1309 | 0.1344 | 0.1353 | 0.2836 | 0.2774 | 0.2848 | 0.2877 |
| S1 circuit EB | 0.1445 | 0.1429 | 0.1323 | 0.1301 | 0.1328 | 0.1338 | 0.2800 | 0.2752 | 0.2796 | 0.2839 |
| T1 Thurstone | 0.1376 | 0.1331 | 0.1208 | 0.1189 | 0.1204 | 0.1242 | 0.2629 | 0.2588 | 0.2637 | 0.2680 |
| V1 GARCH | 0.1441 | 0.1423 | 0.1324 | 0.1301 | 0.1324 | 0.1344 | 0.2806 | 0.2756 | 0.2800 | 0.2858 |
| X1 M1sw+team | 0.1346 | 0.1275 | 0.1161 | 0.1149 | 0.1159 | 0.1180 | 0.2595 | 0.2567 | 0.2592 | 0.2632 |
| X2 M1sw+team+DNF | 0.1341 | 0.1272 | 0.1164 | 0.1152 | 0.1162 | 0.1182 | 0.2597 | 0.2567 | 0.2594 | 0.2637 |
| X3 Hedge stagewise | 0.1369 | 0.1316 | 0.1165 | 0.1152 | 0.1164 | 0.1177 | 0.2581 | 0.2554 | 0.2586 | 0.2597 |
| X4 Hedge grid | 0.1371 | 0.1322 | 0.1176 | 0.1157 | 0.1175 | 0.1192 | 0.2593 | 0.2554 | 0.2597 | 0.2615 |
| X5 M1sw fine | 0.1344 | 0.1266 | 0.1157 | 0.1146 | 0.1155 | 0.1174 | 0.2593 | 0.2565 | 0.2592 | 0.2630 |
| X6 stack M1+B1 | 0.1343 | 0.1268 | 0.1156 | 0.1146 | 0.1154 | 0.1173 | 0.2589 | 0.2562 | 0.2587 | 0.2624 |
| X7 slot sw | 0.2038 | 0.2041 | 0.1732 | 0.1714 | 0.1735 | 0.1742 | 0.3663 | 0.3631 | 0.3666 | 0.3683 |
| X8 stack M1+slot | 0.1349 | 0.1266 | 0.1162 | 0.1149 | 0.1161 | 0.1181 | 0.2596 | 0.2563 | 0.2592 | 0.2637 |

![CPCV paths, practice](validation_cpcv_practice.png)

## Moment: quali

| Model | WF win LL 2024-25 | WF win LL 2025 | CPCV win mean | win P5 | win median | win P95 | CPCV podium mean | podium P5 | podium median | podium P95 |
|---|---|---|---|---|---|---|---|---|---|---|
| B0 grid slot | 0.1111 | 0.0960 | 0.1189 | 0.1185 | 0.1190 | 0.1191 | 0.2395 | 0.2386 | 0.2397 | 0.2402 |
| B1 logistic | 0.1298 | 0.1235 | 0.1198 | 0.1183 | 0.1204 | 0.1209 | 0.2392 | 0.2368 | 0.2390 | 0.2411 |
| B2 LightGBM | 0.1281 | 0.1172 | 0.1268 | 0.1242 | 0.1271 | 0.1284 | 0.2694 | 0.2652 | 0.2692 | 0.2740 |
| M1 strength | 0.1301 | 0.1234 | 0.1198 | 0.1177 | 0.1195 | 0.1217 | 0.2410 | 0.2368 | 0.2407 | 0.2447 |
| M1-pure strength | 0.1671 | 0.1625 | — | — | — | — | — | — | — | — |
| M3 simulator | 0.1375 | 0.1326 | — | — | — | — | — | — | — | — |
| B1 stagewise | 0.1171 | 0.1004 | 0.1019 | 0.1015 | 0.1018 | 0.1024 | 0.2203 | 0.2190 | 0.2204 | 0.2213 |
| M1 stagewise | 0.1163 | 0.0993 | 0.1017 | 0.1010 | 0.1017 | 0.1026 | 0.2214 | 0.2195 | 0.2215 | 0.2227 |
| M4 Bayesian | 0.1487 | 0.1468 | 0.1629 | 0.1604 | 0.1627 | 0.1655 | 0.3394 | 0.3352 | 0.3401 | 0.3431 |
| POOL-linear B0+B1 | 0.1181 | 0.1055 | 0.1145 | 0.1136 | 0.1144 | 0.1152 | 0.2322 | 0.2304 | 0.2323 | 0.2333 |
| POOL-log B0+B1 | 0.1173 | 0.1047 | 0.1138 | 0.1129 | 0.1140 | 0.1146 | 0.2300 | 0.2283 | 0.2301 | 0.2311 |
| POOL-linear B0+M1 | 0.1180 | 0.1054 | 0.1141 | 0.1130 | 0.1143 | 0.1149 | 0.2327 | 0.2299 | 0.2326 | 0.2349 |
| POOL-log B0+M1 | 0.1172 | 0.1046 | 0.1136 | 0.1124 | 0.1138 | 0.1144 | 0.2306 | 0.2279 | 0.2308 | 0.2327 |
| D1 reliability | 0.1295 | 0.1234 | 0.1206 | 0.1192 | 0.1209 | 0.1219 | 0.2409 | 0.2385 | 0.2415 | 0.2427 |
| E1 Hedge | 0.1298 | 0.1236 | 0.1203 | 0.1187 | 0.1208 | 0.1211 | 0.2409 | 0.2383 | 0.2411 | 0.2427 |
| G1 GP pace | 0.1316 | 0.1257 | 0.1231 | 0.1207 | 0.1235 | 0.1248 | 0.2430 | 0.2390 | 0.2435 | 0.2456 |
| H1 HMM regime | 0.1319 | 0.1265 | 0.1240 | 0.1207 | 0.1246 | 0.1258 | 0.2490 | 0.2427 | 0.2508 | 0.2528 |
| PF1 particle | 0.1308 | 0.1252 | 0.1229 | 0.1206 | 0.1229 | 0.1249 | 0.2455 | 0.2420 | 0.2445 | 0.2490 |
| R1 Glicko-2 | 0.1304 | 0.1248 | 0.1222 | 0.1197 | 0.1225 | 0.1241 | 0.2455 | 0.2402 | 0.2468 | 0.2491 |
| S1 circuit EB | 0.1308 | 0.1252 | 0.1217 | 0.1194 | 0.1224 | 0.1230 | 0.2442 | 0.2398 | 0.2455 | 0.2468 |
| T1 Thurstone | 0.1161 | 0.1019 | 0.1049 | 0.1027 | 0.1040 | 0.1084 | 0.2241 | 0.2214 | 0.2241 | 0.2276 |
| V1 GARCH | 0.1308 | 0.1253 | 0.1215 | 0.1195 | 0.1219 | 0.1229 | 0.2444 | 0.2400 | 0.2449 | 0.2476 |
| X1 M1sw+team | 0.1168 | 0.1001 | 0.1020 | 0.1011 | 0.1022 | 0.1028 | 0.2215 | 0.2196 | 0.2218 | 0.2228 |
| X2 M1sw+team+DNF | 0.1163 | 0.1005 | 0.1023 | 0.1016 | 0.1024 | 0.1031 | 0.2214 | 0.2197 | 0.2214 | 0.2230 |
| X3 Hedge stagewise | 0.1172 | 0.1011 | 0.1021 | 0.1014 | 0.1018 | 0.1034 | 0.2206 | 0.2190 | 0.2205 | 0.2221 |
| X4 Hedge grid | 0.1175 | 0.1019 | 0.1031 | 0.1014 | 0.1028 | 0.1057 | 0.2218 | 0.2201 | 0.2210 | 0.2245 |
| X5 M1sw fine | 0.1163 | 0.0993 | 0.1017 | 0.1010 | 0.1017 | 0.1026 | 0.2216 | 0.2196 | 0.2216 | 0.2229 |
| X6 stack M1+B1 | 0.1162 | 0.0993 | 0.1016 | 0.1008 | 0.1016 | 0.1024 | 0.2211 | 0.2192 | 0.2212 | 0.2224 |
| X7 slot sw | 0.1072 | 0.0905 | 0.1157 | 0.1156 | 0.1157 | 0.1159 | 0.2381 | 0.2376 | 0.2381 | 0.2385 |
| X8 stack M1+slot | 0.1078 | 0.0896 | 0.0988 | 0.0984 | 0.0986 | 0.0995 | 0.2160 | 0.2149 | 0.2162 | 0.2169 |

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
| pre | B1 logistic | 1 | fail |
| pre | B2 LightGBM | 1 | fail |
| pre | M1 strength | 2 | fail |
| pre | M1-pure strength | 2 | fail |
| pre | M3 simulator | 1 | fail |
| pre | B1 stagewise | 4 | fail |
| pre | M1 stagewise | 4 | fail |
| pre | M4 Bayesian | 2 | fail |
| pre | D1 reliability | 1 | fail |
| pre | E1 Hedge | 1 | fail |
| pre | G1 GP pace | 1 | fail |
| pre | H1 HMM regime | 1 | fail |
| pre | PF1 particle | 1 | fail |
| pre | R1 Glicko-2 | 1 | fail |
| pre | S1 circuit EB | 1 | fail |
| pre | T1 Thurstone | 1 | fail |
| pre | V1 GARCH | 1 | fail |
| pre | X1 M1sw+team | 2 | fail |
| pre | X2 M1sw+team+DNF | 2 | fail |
| pre | X3 Hedge stagewise | 1 | fail |
| pre | X4 Hedge grid | 1 | fail |
| pre | X5 M1sw fine | 2 | fail |
| pre | X6 stack M1+B1 | 2 | fail |
| pre | X7 slot sw | 2 | fail |
| pre | X8 stack M1+slot | 2 | fail |
| practice | B1 logistic | 1 | PASS |
| practice | B2 LightGBM | 1 | PASS |
| practice | M1 strength | 2 | PASS |
| practice | M1-pure strength | 2 | fail |
| practice | M3 simulator | 1 | fail |
| practice | B1 stagewise | 4 | PASS |
| practice | M1 stagewise | 4 | PASS |
| practice | M4 Bayesian | 2 | PASS |
| practice | D1 reliability | 1 | PASS |
| practice | E1 Hedge | 1 | PASS |
| practice | G1 GP pace | 1 | PASS |
| practice | H1 HMM regime | 1 | PASS |
| practice | PF1 particle | 1 | PASS |
| practice | R1 Glicko-2 | 1 | PASS |
| practice | S1 circuit EB | 1 | PASS |
| practice | T1 Thurstone | 1 | PASS |
| practice | V1 GARCH | 1 | PASS |
| practice | X1 M1sw+team | 2 | PASS |
| practice | X2 M1sw+team+DNF | 2 | PASS |
| practice | X3 Hedge stagewise | 1 | PASS |
| practice | X4 Hedge grid | 1 | PASS |
| practice | X5 M1sw fine | 2 | PASS |
| practice | X6 stack M1+B1 | 2 | PASS |
| practice | X7 slot sw | 2 | fail |
| practice | X8 stack M1+slot | 2 | PASS |
| quali | POOL-linear B0+B1 | 12 | fail |
| quali | POOL-log B0+B1 | 12 | fail |
| quali | POOL-linear B0+M1 | 12 | fail |
| quali | POOL-log B0+M1 | 12 | fail |
| quali | B1 logistic | 1 | fail |
| quali | B2 LightGBM | 1 | fail |
| quali | M1 strength | 2 | fail |
| quali | M1-pure strength | 2 | fail |
| quali | M3 simulator | 1 | fail |
| quali | B1 stagewise | 4 | fail |
| quali | M1 stagewise | 4 | fail |
| quali | M4 Bayesian | 2 | fail |
| quali | D1 reliability | 1 | fail |
| quali | E1 Hedge | 1 | fail |
| quali | G1 GP pace | 1 | fail |
| quali | H1 HMM regime | 1 | fail |
| quali | PF1 particle | 1 | fail |
| quali | R1 Glicko-2 | 1 | fail |
| quali | S1 circuit EB | 1 | fail |
| quali | T1 Thurstone | 1 | fail |
| quali | V1 GARCH | 1 | fail |
| quali | X1 M1sw+team | 2 | fail |
| quali | X2 M1sw+team+DNF | 2 | fail |
| quali | X3 Hedge stagewise | 1 | fail |
| quali | X4 Hedge grid | 1 | fail |
| quali | X5 M1sw fine | 2 | fail |
| quali | X6 stack M1+B1 | 2 | fail |
| quali | X7 slot sw | 2 | fail |
| quali | X8 stack M1+slot | 2 | fail |

### Gate: B1 logistic vs B0 grid slot (pre)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0021 [-0.0090, +0.0133] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0040 [-0.0093, +0.0164] over 24 races |
| win LL: deflated p < 0.05 | context | fail | per-race score -0.073 over 24 races; the best of 1 useless tries would reach about +0.000 by luck; deflated p = 0.637 (required once >= 10 trials; now 1) |
| win LL: CPCV median path better | required | pass | median 0.1292 vs 0.1355; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | fail | statistic +0.36, one-sided p = 0.638 (two-sided 0.723), 24 races |
| win LL: block bootstrap (3 races) | context | fail | +0.0021 [-0.0079, +0.0121] |

**Decision:** B1 logistic does NOT pass the gate against B0 grid slot at 'pre' (failed: win LL: 95% CI on 2025 entirely below 0; podium LL: 95% CI on 2025 entirely below 0). Keep the incumbent; move the candidate to lab/.

### Gate: B2 LightGBM vs B0 grid slot (pre)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0075 [-0.0062, +0.0215] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0332 [+0.0121, +0.0552] over 24 races |
| win LL: deflated p < 0.05 | context | fail | per-race score -0.212 over 24 races; the best of 1 useless tries would reach about +0.000 by luck; deflated p = 0.852 (required once >= 10 trials; now 1) |
| win LL: CPCV median path better | required | fail | median 0.1499 vs 0.1355; better on 0 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | fail | statistic +1.04, one-sided p = 0.846 (two-sided 0.309), 24 races |
| win LL: block bootstrap (3 races) | context | fail | +0.0075 [-0.0058, +0.0213] |

**Decision:** B2 LightGBM does NOT pass the gate against B0 grid slot at 'pre' (failed: win LL: 95% CI on 2025 entirely below 0; podium LL: 95% CI on 2025 entirely below 0; win LL: CPCV median path better). Keep the incumbent; move the candidate to lab/.

### Gate: M1 strength vs B0 grid slot (pre)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0013 [-0.0116, +0.0146] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0029 [-0.0129, +0.0175] over 24 races |
| win LL: deflated p < 0.05 | context | fail | per-race score -0.037 over 24 races; the best of 2 useless tries would reach about +0.108 by luck; deflated p = 0.759 (required once >= 10 trials; now 2) |
| win LL: CPCV median path better | required | pass | median 0.1294 vs 0.1355; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | fail | statistic +0.18, one-sided p = 0.571 (two-sided 0.858), 24 races |
| win LL: block bootstrap (3 races) | context | fail | +0.0013 [-0.0102, +0.0124] |

**Decision:** M1 strength does NOT pass the gate against B0 grid slot at 'pre' (failed: win LL: 95% CI on 2025 entirely below 0; podium LL: 95% CI on 2025 entirely below 0). Keep the incumbent; move the candidate to lab/.

### Gate: M1-pure strength vs B0 grid slot (pre)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0235 [+0.0044, +0.0436] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0606 [+0.0364, +0.0825] over 24 races |
| win LL: deflated p < 0.05 | context | fail | per-race score -0.466 over 24 races; the best of 2 useless tries would reach about +0.108 by luck; deflated p = 0.999 (required once >= 10 trials; now 2) |
| win LL: CPCV median path better | required | fail | no CPCV run logged for M1-pure strength: run pitwall-f1 validate |
| win LL: Diebold-Mariano (HLN) | context | fail | statistic +2.28, one-sided p = 0.984 (two-sided 0.032), 24 races |
| win LL: block bootstrap (3 races) | context | fail | +0.0235 [+0.0051, +0.0450] |

**Decision:** M1-pure strength does NOT pass the gate against B0 grid slot at 'pre' (failed: win LL: 95% CI on 2025 entirely below 0; podium LL: 95% CI on 2025 entirely below 0; win LL: CPCV median path better). Keep the incumbent; move the candidate to lab/.

### Gate: M3 simulator vs B0 grid slot (pre)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0240 [+0.0050, +0.0437] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0660 [+0.0397, +0.0903] over 24 races |
| win LL: deflated p < 0.05 | context | fail | per-race score -0.478 over 24 races; the best of 1 useless tries would reach about +0.000 by luck; deflated p = 0.992 (required once >= 10 trials; now 1) |
| win LL: CPCV median path better | required | fail | no CPCV run logged for M3 simulator: run pitwall-f1 validate |
| win LL: Diebold-Mariano (HLN) | context | fail | statistic +2.34, one-sided p = 0.986 (two-sided 0.028), 24 races |
| win LL: block bootstrap (3 races) | context | fail | +0.0240 [+0.0054, +0.0451] |

**Decision:** M3 simulator does NOT pass the gate against B0 grid slot at 'pre' (failed: win LL: 95% CI on 2025 entirely below 0; podium LL: 95% CI on 2025 entirely below 0; win LL: CPCV median path better). Keep the incumbent; move the candidate to lab/.

### Gate: B1 stagewise vs B0 grid slot (pre)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | fail | -0.0064 [-0.0205, +0.0083] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | -0.0161 [-0.0319, +0.0005] over 24 races |
| win LL: deflated p < 0.05 | context | fail | per-race score +0.172 over 24 races; the best of 4 useless tries would reach about +0.219 by luck; deflated p = 0.589 (required once >= 10 trials; now 4) |
| win LL: CPCV median path better | required | pass | median 0.1166 vs 0.1355; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | fail | statistic -0.84, one-sided p = 0.205 (two-sided 0.409), 24 races |
| win LL: block bootstrap (3 races) | context | fail | -0.0064 [-0.0189, +0.0081] |

**Decision:** B1 stagewise does NOT pass the gate against B0 grid slot at 'pre' (failed: win LL: 95% CI on 2025 entirely below 0; podium LL: 95% CI on 2025 entirely below 0). Keep the incumbent; move the candidate to lab/.

### Gate: M1 stagewise vs B0 grid slot (pre)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | fail | -0.0122 [-0.0261, +0.0017] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0229 [-0.0362, -0.0094] over 24 races |
| win LL: deflated p < 0.05 | context | fail | per-race score +0.339 over 24 races; the best of 4 useless tries would reach about +0.219 by luck; deflated p = 0.291 (required once >= 10 trials; now 4) |
| win LL: CPCV median path better | required | pass | median 0.1157 vs 0.1355; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | fail | statistic -1.66, one-sided p = 0.055 (two-sided 0.111), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0122 [-0.0228, -0.0021] |

**Decision:** M1 stagewise does NOT pass the gate against B0 grid slot at 'pre' (failed: win LL: 95% CI on 2025 entirely below 0). Keep the incumbent; move the candidate to lab/.

### Gate: M4 Bayesian vs B0 grid slot (pre)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0095 [-0.0048, +0.0245] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0267 [+0.0029, +0.0484] over 24 races |
| win LL: deflated p < 0.05 | context | fail | per-race score -0.251 over 24 races; the best of 2 useless tries would reach about +0.108 by luck; deflated p = 0.966 (required once >= 10 trials; now 2) |
| win LL: CPCV median path better | required | fail | median 0.1687 vs 0.1355; better on 0 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | fail | statistic +1.23, one-sided p = 0.885 (two-sided 0.231), 24 races |
| win LL: block bootstrap (3 races) | context | fail | +0.0095 [-0.0060, +0.0266] |

**Decision:** M4 Bayesian does NOT pass the gate against B0 grid slot at 'pre' (failed: win LL: 95% CI on 2025 entirely below 0; podium LL: 95% CI on 2025 entirely below 0; win LL: CPCV median path better). Keep the incumbent; move the candidate to lab/.

### Gate: D1 reliability vs B0 grid slot (pre)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0016 [-0.0094, +0.0129] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0026 [-0.0102, +0.0147] over 24 races |
| win LL: deflated p < 0.05 | context | fail | per-race score -0.057 over 24 races; the best of 1 useless tries would reach about +0.000 by luck; deflated p = 0.608 (required once >= 10 trials; now 1) |
| win LL: CPCV median path better | required | pass | median 0.1303 vs 0.1355; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | fail | statistic +0.28, one-sided p = 0.609 (two-sided 0.782), 24 races |
| win LL: block bootstrap (3 races) | context | fail | +0.0016 [-0.0085, +0.0117] |

**Decision:** D1 reliability does NOT pass the gate against B0 grid slot at 'pre' (failed: win LL: 95% CI on 2025 entirely below 0; podium LL: 95% CI on 2025 entirely below 0). Keep the incumbent; move the candidate to lab/.

### Gate: E1 Hedge vs B0 grid slot (pre)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0021 [-0.0088, +0.0132] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0038 [-0.0095, +0.0163] over 24 races |
| win LL: deflated p < 0.05 | context | fail | per-race score -0.074 over 24 races; the best of 1 useless tries would reach about +0.000 by luck; deflated p = 0.639 (required once >= 10 trials; now 1) |
| win LL: CPCV median path better | required | pass | median 0.1301 vs 0.1355; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | fail | statistic +0.36, one-sided p = 0.640 (two-sided 0.719), 24 races |
| win LL: block bootstrap (3 races) | context | fail | +0.0021 [-0.0078, +0.0119] |

**Decision:** E1 Hedge does NOT pass the gate against B0 grid slot at 'pre' (failed: win LL: 95% CI on 2025 entirely below 0; podium LL: 95% CI on 2025 entirely below 0). Keep the incumbent; move the candidate to lab/.

### Gate: G1 GP pace vs B0 grid slot (pre)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0054 [-0.0051, +0.0161] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0085 [-0.0063, +0.0225] over 24 races |
| win LL: deflated p < 0.05 | context | fail | per-race score -0.195 over 24 races; the best of 1 useless tries would reach about +0.000 by luck; deflated p = 0.828 (required once >= 10 trials; now 1) |
| win LL: CPCV median path better | required | pass | median 0.1347 vs 0.1355; better on 5 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | fail | statistic +0.95, one-sided p = 0.825 (two-sided 0.350), 24 races |
| win LL: block bootstrap (3 races) | context | fail | +0.0054 [-0.0044, +0.0151] |

**Decision:** G1 GP pace does NOT pass the gate against B0 grid slot at 'pre' (failed: win LL: 95% CI on 2025 entirely below 0; podium LL: 95% CI on 2025 entirely below 0). Keep the incumbent; move the candidate to lab/.

### Gate: H1 HMM regime vs B0 grid slot (pre)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0055 [-0.0043, +0.0155] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0120 [-0.0051, +0.0280] over 24 races |
| win LL: deflated p < 0.05 | context | fail | per-race score -0.213 over 24 races; the best of 1 useless tries would reach about +0.000 by luck; deflated p = 0.850 (required once >= 10 trials; now 1) |
| win LL: CPCV median path better | required | pass | median 0.1353 vs 0.1355; better on 4 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | fail | statistic +1.04, one-sided p = 0.846 (two-sided 0.307), 24 races |
| win LL: block bootstrap (3 races) | context | fail | +0.0055 [-0.0044, +0.0145] |

**Decision:** H1 HMM regime does NOT pass the gate against B0 grid slot at 'pre' (failed: win LL: 95% CI on 2025 entirely below 0; podium LL: 95% CI on 2025 entirely below 0). Keep the incumbent; move the candidate to lab/.

### Gate: PF1 particle vs B0 grid slot (pre)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0037 [-0.0072, +0.0149] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0075 [-0.0081, +0.0223] over 24 races |
| win LL: deflated p < 0.05 | context | fail | per-race score -0.132 over 24 races; the best of 1 useless tries would reach about +0.000 by luck; deflated p = 0.739 (required once >= 10 trials; now 1) |
| win LL: CPCV median path better | required | fail | median 0.1355 vs 0.1355; better on 4 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | fail | statistic +0.65, one-sided p = 0.738 (two-sided 0.524), 24 races |
| win LL: block bootstrap (3 races) | context | fail | +0.0037 [-0.0069, +0.0139] |

**Decision:** PF1 particle does NOT pass the gate against B0 grid slot at 'pre' (failed: win LL: 95% CI on 2025 entirely below 0; podium LL: 95% CI on 2025 entirely below 0; win LL: CPCV median path better). Keep the incumbent; move the candidate to lab/.

### Gate: R1 Glicko-2 vs B0 grid slot (pre)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0023 [-0.0100, +0.0148] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0012 [-0.0147, +0.0161] over 24 races |
| win LL: deflated p < 0.05 | context | fail | per-race score -0.071 over 24 races; the best of 1 useless tries would reach about +0.000 by luck; deflated p = 0.634 (required once >= 10 trials; now 1) |
| win LL: CPCV median path better | required | pass | median 0.1346 vs 0.1355; better on 5 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | fail | statistic +0.35, one-sided p = 0.635 (two-sided 0.731), 24 races |
| win LL: block bootstrap (3 races) | context | fail | +0.0023 [-0.0104, +0.0149] |

**Decision:** R1 Glicko-2 does NOT pass the gate against B0 grid slot at 'pre' (failed: win LL: 95% CI on 2025 entirely below 0; podium LL: 95% CI on 2025 entirely below 0). Keep the incumbent; move the candidate to lab/.

### Gate: S1 circuit EB vs B0 grid slot (pre)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0035 [-0.0078, +0.0151] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0059 [-0.0093, +0.0199] over 24 races |
| win LL: deflated p < 0.05 | context | fail | per-race score -0.119 over 24 races; the best of 1 useless tries would reach about +0.000 by luck; deflated p = 0.718 (required once >= 10 trials; now 1) |
| win LL: CPCV median path better | required | pass | median 0.1329 vs 0.1355; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | fail | statistic +0.58, one-sided p = 0.718 (two-sided 0.565), 24 races |
| win LL: block bootstrap (3 races) | context | fail | +0.0035 [-0.0075, +0.0143] |

**Decision:** S1 circuit EB does NOT pass the gate against B0 grid slot at 'pre' (failed: win LL: 95% CI on 2025 entirely below 0; podium LL: 95% CI on 2025 entirely below 0). Keep the incumbent; move the candidate to lab/.

### Gate: T1 Thurstone vs B0 grid slot (pre)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | fail | -0.0040 [-0.0160, +0.0089] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | -0.0048 [-0.0207, +0.0117] over 24 races |
| win LL: deflated p < 0.05 | context | fail | per-race score +0.123 over 24 races; the best of 1 useless tries would reach about +0.000 by luck; deflated p = 0.283 (required once >= 10 trials; now 1) |
| win LL: CPCV median path better | required | pass | median 0.1195 vs 0.1355; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | fail | statistic -0.60, one-sided p = 0.277 (two-sided 0.553), 24 races |
| win LL: block bootstrap (3 races) | context | fail | -0.0040 [-0.0157, +0.0093] |

**Decision:** T1 Thurstone does NOT pass the gate against B0 grid slot at 'pre' (failed: win LL: 95% CI on 2025 entirely below 0; podium LL: 95% CI on 2025 entirely below 0). Keep the incumbent; move the candidate to lab/.

### Gate: V1 GARCH vs B0 grid slot (pre)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0029 [-0.0091, +0.0153] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0053 [-0.0093, +0.0189] over 24 races |
| win LL: deflated p < 0.05 | context | fail | per-race score -0.093 over 24 races; the best of 1 useless tries would reach about +0.000 by luck; deflated p = 0.673 (required once >= 10 trials; now 1) |
| win LL: CPCV median path better | required | pass | median 0.1326 vs 0.1355; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | fail | statistic +0.46, one-sided p = 0.673 (two-sided 0.653), 24 races |
| win LL: block bootstrap (3 races) | context | fail | +0.0029 [-0.0086, +0.0141] |

**Decision:** V1 GARCH does NOT pass the gate against B0 grid slot at 'pre' (failed: win LL: 95% CI on 2025 entirely below 0; podium LL: 95% CI on 2025 entirely below 0). Keep the incumbent; move the candidate to lab/.

### Gate: X1 M1sw+team vs B0 grid slot (pre)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | fail | -0.0115 [-0.0253, +0.0023] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0222 [-0.0357, -0.0086] over 24 races |
| win LL: deflated p < 0.05 | context | fail | per-race score +0.321 over 24 races; the best of 2 useless tries would reach about +0.108 by luck; deflated p = 0.163 (required once >= 10 trials; now 2) |
| win LL: CPCV median path better | required | pass | median 0.1161 vs 0.1355; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | fail | statistic -1.57, one-sided p = 0.065 (two-sided 0.129), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0115 [-0.0219, -0.0016] |

**Decision:** X1 M1sw+team does NOT pass the gate against B0 grid slot at 'pre' (failed: win LL: 95% CI on 2025 entirely below 0). Keep the incumbent; move the candidate to lab/.

### Gate: X2 M1sw+team+DNF vs B0 grid slot (pre)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | fail | -0.0117 [-0.0253, +0.0019] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0225 [-0.0356, -0.0093] over 24 races |
| win LL: deflated p < 0.05 | context | fail | per-race score +0.333 over 24 races; the best of 2 useless tries would reach about +0.108 by luck; deflated p = 0.149 (required once >= 10 trials; now 2) |
| win LL: CPCV median path better | required | pass | median 0.1165 vs 0.1355; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | fail | statistic -1.63, one-sided p = 0.058 (two-sided 0.116), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0117 [-0.0222, -0.0020] |

**Decision:** X2 M1sw+team+DNF does NOT pass the gate against B0 grid slot at 'pre' (failed: win LL: 95% CI on 2025 entirely below 0). Keep the incumbent; move the candidate to lab/.

### Gate: X3 Hedge stagewise vs B0 grid slot (pre)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | fail | -0.0065 [-0.0196, +0.0070] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | -0.0145 [-0.0286, +0.0004] over 24 races |
| win LL: deflated p < 0.05 | context | fail | per-race score +0.190 over 24 races; the best of 1 useless tries would reach about +0.000 by luck; deflated p = 0.188 (required once >= 10 trials; now 1) |
| win LL: CPCV median path better | required | pass | median 0.1165 vs 0.1355; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | fail | statistic -0.93, one-sided p = 0.181 (two-sided 0.363), 24 races |
| win LL: block bootstrap (3 races) | context | fail | -0.0065 [-0.0190, +0.0076] |

**Decision:** X3 Hedge stagewise does NOT pass the gate against B0 grid slot at 'pre' (failed: win LL: 95% CI on 2025 entirely below 0; podium LL: 95% CI on 2025 entirely below 0). Keep the incumbent; move the candidate to lab/.

### Gate: X4 Hedge grid vs B0 grid slot (pre)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | fail | -0.0049 [-0.0171, +0.0083] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | -0.0092 [-0.0245, +0.0073] over 24 races |
| win LL: deflated p < 0.05 | context | fail | per-race score +0.149 over 24 races; the best of 1 useless tries would reach about +0.000 by luck; deflated p = 0.244 (required once >= 10 trials; now 1) |
| win LL: CPCV median path better | required | pass | median 0.1171 vs 0.1355; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | fail | statistic -0.73, one-sided p = 0.236 (two-sided 0.472), 24 races |
| win LL: block bootstrap (3 races) | context | fail | -0.0049 [-0.0175, +0.0088] |

**Decision:** X4 Hedge grid does NOT pass the gate against B0 grid slot at 'pre' (failed: win LL: 95% CI on 2025 entirely below 0; podium LL: 95% CI on 2025 entirely below 0). Keep the incumbent; move the candidate to lab/.

### Gate: X5 M1sw fine vs B0 grid slot (pre)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | fail | -0.0122 [-0.0262, +0.0017] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0227 [-0.0360, -0.0093] over 24 races |
| win LL: deflated p < 0.05 | context | fail | per-race score +0.338 over 24 races; the best of 2 useless tries would reach about +0.108 by luck; deflated p = 0.145 (required once >= 10 trials; now 2) |
| win LL: CPCV median path better | required | pass | median 0.1157 vs 0.1355; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | fail | statistic -1.66, one-sided p = 0.055 (two-sided 0.111), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0122 [-0.0228, -0.0021] |

**Decision:** X5 M1sw fine does NOT pass the gate against B0 grid slot at 'pre' (failed: win LL: 95% CI on 2025 entirely below 0). Keep the incumbent; move the candidate to lab/.

### Gate: X6 stack M1+B1 vs B0 grid slot (pre)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | fail | -0.0122 [-0.0260, +0.0017] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0228 [-0.0361, -0.0093] over 24 races |
| win LL: deflated p < 0.05 | context | fail | per-race score +0.338 over 24 races; the best of 2 useless tries would reach about +0.108 by luck; deflated p = 0.144 (required once >= 10 trials; now 2) |
| win LL: CPCV median path better | required | pass | median 0.1156 vs 0.1355; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | fail | statistic -1.66, one-sided p = 0.056 (two-sided 0.111), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0122 [-0.0227, -0.0020] |

**Decision:** X6 stack M1+B1 does NOT pass the gate against B0 grid slot at 'pre' (failed: win LL: 95% CI on 2025 entirely below 0). Keep the incumbent; move the candidate to lab/.

### Gate: X7 slot sw vs B0 grid slot (pre)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0027 [-0.0049, +0.0110] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0123 [-0.0005, +0.0251] over 24 races |
| win LL: deflated p < 0.05 | context | fail | per-race score -0.132 over 24 races; the best of 2 useless tries would reach about +0.108 by luck; deflated p = 0.886 (required once >= 10 trials; now 2) |
| win LL: CPCV median path better | required | pass | median 0.1336 vs 0.1355; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | fail | statistic +0.65, one-sided p = 0.738 (two-sided 0.525), 24 races |
| win LL: block bootstrap (3 races) | context | fail | +0.0027 [-0.0044, +0.0106] |

**Decision:** X7 slot sw does NOT pass the gate against B0 grid slot at 'pre' (failed: win LL: 95% CI on 2025 entirely below 0; podium LL: 95% CI on 2025 entirely below 0). Keep the incumbent; move the candidate to lab/.

### Gate: X8 stack M1+slot vs B0 grid slot (pre)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | fail | -0.0125 [-0.0259, +0.0008] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0232 [-0.0359, -0.0102] over 24 races |
| win LL: deflated p < 0.05 | context | fail | per-race score +0.360 over 24 races; the best of 2 useless tries would reach about +0.108 by luck; deflated p = 0.123 (required once >= 10 trials; now 2) |
| win LL: CPCV median path better | required | pass | median 0.1156 vs 0.1355; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -1.77, one-sided p = 0.045 (two-sided 0.091), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0125 [-0.0227, -0.0028] |

**Decision:** X8 stack M1+slot does NOT pass the gate against B0 grid slot at 'pre' (failed: win LL: 95% CI on 2025 entirely below 0). Keep the incumbent; move the candidate to lab/.

### Gate: B1 logistic vs B0 grid slot (practice)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0643 [-0.0885, -0.0388] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | pass | -0.1433 [-0.1861, -0.1023] over 24 races |
| win LL: deflated p < 0.05 | context | pass | per-race score +1.007 over 24 races; the best of 1 useless tries would reach about +0.000 by luck; deflated p = 0.000 (required once >= 10 trials; now 1) |
| win LL: CPCV median path better | required | pass | median 0.1292 vs 0.1775; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -4.93, one-sided p = 0.000 (two-sided 0.000), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0643 [-0.0850, -0.0433] |

**Decision:** B1 logistic PASSES the gate against B0 grid slot at 'practice': every required check passed.

### Gate: B2 LightGBM vs B0 grid slot (practice)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0550 [-0.0776, -0.0310] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | pass | -0.1181 [-0.1589, -0.0783] over 24 races |
| win LL: deflated p < 0.05 | context | pass | per-race score +0.923 over 24 races; the best of 1 useless tries would reach about +0.000 by luck; deflated p = 0.001 (required once >= 10 trials; now 1) |
| win LL: CPCV median path better | required | pass | median 0.1492 vs 0.1775; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -4.52, one-sided p = 0.000 (two-sided 0.000), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0550 [-0.0736, -0.0352] |

**Decision:** B2 LightGBM PASSES the gate against B0 grid slot at 'practice': every required check passed.

### Gate: M1 strength vs B0 grid slot (practice)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0651 [-0.0872, -0.0421] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | pass | -0.1443 [-0.1833, -0.1060] over 24 races |
| win LL: deflated p < 0.05 | context | pass | per-race score +1.118 over 24 races; the best of 2 useless tries would reach about +0.108 by luck; deflated p = 0.000 (required once >= 10 trials; now 2) |
| win LL: CPCV median path better | required | pass | median 0.1293 vs 0.1775; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -5.48, one-sided p = 0.000 (two-sided 0.000), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0651 [-0.0843, -0.0458] |

**Decision:** M1 strength PASSES the gate against B0 grid slot at 'practice': every required check passed.

### Gate: M1-pure strength vs B0 grid slot (practice)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0427 [-0.0624, -0.0224] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0864 [-0.1271, -0.0463] over 24 races |
| win LL: deflated p < 0.05 | context | pass | per-race score +0.828 over 24 races; the best of 2 useless tries would reach about +0.108 by luck; deflated p = 0.003 (required once >= 10 trials; now 2) |
| win LL: CPCV median path better | required | fail | no CPCV run logged for M1-pure strength: run pitwall-f1 validate |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -4.06, one-sided p = 0.000 (two-sided 0.000), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0427 [-0.0610, -0.0260] |

**Decision:** M1-pure strength does NOT pass the gate against B0 grid slot at 'practice' (failed: win LL: CPCV median path better). Keep the incumbent; move the candidate to lab/.

### Gate: M3 simulator vs B0 grid slot (practice)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0422 [-0.0618, -0.0217] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0841 [-0.1248, -0.0444] over 24 races |
| win LL: deflated p < 0.05 | context | pass | per-race score +0.812 over 24 races; the best of 1 useless tries would reach about +0.000 by luck; deflated p = 0.001 (required once >= 10 trials; now 1) |
| win LL: CPCV median path better | required | fail | no CPCV run logged for M3 simulator: run pitwall-f1 validate |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -3.98, one-sided p = 0.000 (two-sided 0.001), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0422 [-0.0607, -0.0252] |

**Decision:** M3 simulator does NOT pass the gate against B0 grid slot at 'practice' (failed: win LL: CPCV median path better). Keep the incumbent; move the candidate to lab/.

### Gate: B1 stagewise vs B0 grid slot (practice)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0730 [-0.1048, -0.0392] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | pass | -0.1634 [-0.2123, -0.1144] over 24 races |
| win LL: deflated p < 0.05 | context | pass | per-race score +0.863 over 24 races; the best of 4 useless tries would reach about +0.219 by luck; deflated p = 0.012 (required once >= 10 trials; now 4) |
| win LL: CPCV median path better | required | pass | median 0.1165 vs 0.1775; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -4.23, one-sided p = 0.000 (two-sided 0.000), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0730 [-0.1001, -0.0449] |

**Decision:** B1 stagewise PASSES the gate against B0 grid slot at 'practice': every required check passed.

### Gate: M1 stagewise vs B0 grid slot (practice)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0790 [-0.1059, -0.0514] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | pass | -0.1702 [-0.2136, -0.1272] over 24 races |
| win LL: deflated p < 0.05 | context | pass | per-race score +1.117 over 24 races; the best of 4 useless tries would reach about +0.219 by luck; deflated p = 0.001 (required once >= 10 trials; now 4) |
| win LL: CPCV median path better | required | pass | median 0.1155 vs 0.1775; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -5.47, one-sided p = 0.000 (two-sided 0.000), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0790 [-0.1023, -0.0554] |

**Decision:** M1 stagewise PASSES the gate against B0 grid slot at 'practice': every required check passed.

### Gate: M4 Bayesian vs B0 grid slot (practice)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0566 [-0.0770, -0.0352] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | pass | -0.1203 [-0.1585, -0.0829] over 24 races |
| win LL: deflated p < 0.05 | context | pass | per-race score +1.039 over 24 races; the best of 2 useless tries would reach about +0.108 by luck; deflated p = 0.001 (required once >= 10 trials; now 2) |
| win LL: CPCV median path better | required | pass | median 0.1687 vs 0.1775; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -5.09, one-sided p = 0.000 (two-sided 0.000), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0566 [-0.0737, -0.0410] |

**Decision:** M4 Bayesian PASSES the gate against B0 grid slot at 'practice': every required check passed.

### Gate: D1 reliability vs B0 grid slot (practice)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0649 [-0.0888, -0.0396] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | pass | -0.1447 [-0.1870, -0.1041] over 24 races |
| win LL: deflated p < 0.05 | context | pass | per-race score +1.026 over 24 races; the best of 1 useless tries would reach about +0.000 by luck; deflated p = 0.000 (required once >= 10 trials; now 1) |
| win LL: CPCV median path better | required | pass | median 0.1302 vs 0.1775; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -5.02, one-sided p = 0.000 (two-sided 0.000), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0649 [-0.0854, -0.0441] |

**Decision:** D1 reliability PASSES the gate against B0 grid slot at 'practice': every required check passed.

### Gate: E1 Hedge vs B0 grid slot (practice)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0644 [-0.0887, -0.0388] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | pass | -0.1435 [-0.1862, -0.1027] over 24 races |
| win LL: deflated p < 0.05 | context | pass | per-race score +1.009 over 24 races; the best of 1 useless tries would reach about +0.000 by luck; deflated p = 0.000 (required once >= 10 trials; now 1) |
| win LL: CPCV median path better | required | pass | median 0.1300 vs 0.1775; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -4.94, one-sided p = 0.000 (two-sided 0.000), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0644 [-0.0850, -0.0435] |

**Decision:** E1 Hedge PASSES the gate against B0 grid slot at 'practice': every required check passed.

### Gate: G1 GP pace vs B0 grid slot (practice)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0610 [-0.0846, -0.0361] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | pass | -0.1385 [-0.1805, -0.0980] over 24 races |
| win LL: deflated p < 0.05 | context | pass | per-race score +0.982 over 24 races; the best of 1 useless tries would reach about +0.000 by luck; deflated p = 0.000 (required once >= 10 trials; now 1) |
| win LL: CPCV median path better | required | pass | median 0.1348 vs 0.1775; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -4.81, one-sided p = 0.000 (two-sided 0.000), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0610 [-0.0806, -0.0413] |

**Decision:** G1 GP pace PASSES the gate against B0 grid slot at 'practice': every required check passed.

### Gate: H1 HMM regime vs B0 grid slot (practice)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0610 [-0.0848, -0.0358] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | pass | -0.1352 [-0.1757, -0.0953] over 24 races |
| win LL: deflated p < 0.05 | context | pass | per-race score +0.959 over 24 races; the best of 1 useless tries would reach about +0.000 by luck; deflated p = 0.000 (required once >= 10 trials; now 1) |
| win LL: CPCV median path better | required | pass | median 0.1351 vs 0.1775; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -4.70, one-sided p = 0.000 (two-sided 0.000), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0610 [-0.0812, -0.0413] |

**Decision:** H1 HMM regime PASSES the gate against B0 grid slot at 'practice': every required check passed.

### Gate: PF1 particle vs B0 grid slot (practice)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0627 [-0.0858, -0.0380] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | pass | -0.1397 [-0.1803, -0.0998] over 24 races |
| win LL: deflated p < 0.05 | context | pass | per-race score +1.018 over 24 races; the best of 1 useless tries would reach about +0.000 by luck; deflated p = 0.000 (required once >= 10 trials; now 1) |
| win LL: CPCV median path better | required | pass | median 0.1354 vs 0.1775; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -4.99, one-sided p = 0.000 (two-sided 0.000), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0627 [-0.0825, -0.0427] |

**Decision:** PF1 particle PASSES the gate against B0 grid slot at 'practice': every required check passed.

### Gate: R1 Glicko-2 vs B0 grid slot (practice)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0641 [-0.0862, -0.0409] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | pass | -0.1459 [-0.1868, -0.1062] over 24 races |
| win LL: deflated p < 0.05 | context | pass | per-race score +1.099 over 24 races; the best of 1 useless tries would reach about +0.000 by luck; deflated p = 0.000 (required once >= 10 trials; now 1) |
| win LL: CPCV median path better | required | pass | median 0.1344 vs 0.1775; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -5.39, one-sided p = 0.000 (two-sided 0.000), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0641 [-0.0826, -0.0455] |

**Decision:** R1 Glicko-2 PASSES the gate against B0 grid slot at 'practice': every required check passed.

### Gate: S1 circuit EB vs B0 grid slot (practice)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0628 [-0.0857, -0.0386] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | pass | -0.1412 [-0.1824, -0.1014] over 24 races |
| win LL: deflated p < 0.05 | context | pass | per-race score +1.039 over 24 races; the best of 1 useless tries would reach about +0.000 by luck; deflated p = 0.000 (required once >= 10 trials; now 1) |
| win LL: CPCV median path better | required | pass | median 0.1328 vs 0.1775; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -5.09, one-sided p = 0.000 (two-sided 0.000), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0628 [-0.0824, -0.0431] |

**Decision:** S1 circuit EB PASSES the gate against B0 grid slot at 'practice': every required check passed.

### Gate: T1 Thurstone vs B0 grid slot (practice)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0726 [-0.1008, -0.0427] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | pass | -0.1515 [-0.2045, -0.0985] over 24 races |
| win LL: deflated p < 0.05 | context | pass | per-race score +0.973 over 24 races; the best of 1 useless tries would reach about +0.000 by luck; deflated p = 0.001 (required once >= 10 trials; now 1) |
| win LL: CPCV median path better | required | pass | median 0.1204 vs 0.1775; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -4.77, one-sided p = 0.000 (two-sided 0.000), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0726 [-0.0973, -0.0463] |

**Decision:** T1 Thurstone PASSES the gate against B0 grid slot at 'practice': every required check passed.

### Gate: V1 GARCH vs B0 grid slot (practice)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0634 [-0.0862, -0.0393] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | pass | -0.1419 [-0.1831, -0.1018] over 24 races |
| win LL: deflated p < 0.05 | context | pass | per-race score +1.052 over 24 races; the best of 1 useless tries would reach about +0.000 by luck; deflated p = 0.000 (required once >= 10 trials; now 1) |
| win LL: CPCV median path better | required | pass | median 0.1324 vs 0.1775; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -5.15, one-sided p = 0.000 (two-sided 0.000), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0634 [-0.0831, -0.0435] |

**Decision:** V1 GARCH PASSES the gate against B0 grid slot at 'practice': every required check passed.

### Gate: X1 M1sw+team vs B0 grid slot (practice)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0782 [-0.1047, -0.0509] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | pass | -0.1696 [-0.2124, -0.1273] over 24 races |
| win LL: deflated p < 0.05 | context | pass | per-race score +1.121 over 24 races; the best of 2 useless tries would reach about +0.108 by luck; deflated p = 0.000 (required once >= 10 trials; now 2) |
| win LL: CPCV median path better | required | pass | median 0.1159 vs 0.1775; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -5.49, one-sided p = 0.000 (two-sided 0.000), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0782 [-0.1013, -0.0545] |

**Decision:** X1 M1sw+team PASSES the gate against B0 grid slot at 'practice': every required check passed.

### Gate: X2 M1sw+team+DNF vs B0 grid slot (practice)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0785 [-0.1045, -0.0516] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | pass | -0.1699 [-0.2126, -0.1277] over 24 races |
| win LL: deflated p < 0.05 | context | pass | per-race score +1.143 over 24 races; the best of 2 useless tries would reach about +0.108 by luck; deflated p = 0.000 (required once >= 10 trials; now 2) |
| win LL: CPCV median path better | required | pass | median 0.1162 vs 0.1775; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -5.60, one-sided p = 0.000 (two-sided 0.000), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0785 [-0.1011, -0.0551] |

**Decision:** X2 M1sw+team+DNF PASSES the gate against B0 grid slot at 'practice': every required check passed.

### Gate: X3 Hedge stagewise vs B0 grid slot (practice)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0741 [-0.1038, -0.0425] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | pass | -0.1620 [-0.2113, -0.1130] over 24 races |
| win LL: deflated p < 0.05 | context | pass | per-race score +0.940 over 24 races; the best of 1 useless tries would reach about +0.000 by luck; deflated p = 0.001 (required once >= 10 trials; now 1) |
| win LL: CPCV median path better | required | pass | median 0.1164 vs 0.1775; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -4.60, one-sided p = 0.000 (two-sided 0.000), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0741 [-0.0997, -0.0470] |

**Decision:** X3 Hedge stagewise PASSES the gate against B0 grid slot at 'practice': every required check passed.

### Gate: X4 Hedge grid vs B0 grid slot (practice)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0736 [-0.1017, -0.0435] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | pass | -0.1559 [-0.2078, -0.1035] over 24 races |
| win LL: deflated p < 0.05 | context | pass | per-race score +0.985 over 24 races; the best of 1 useless tries would reach about +0.000 by luck; deflated p = 0.001 (required once >= 10 trials; now 1) |
| win LL: CPCV median path better | required | pass | median 0.1175 vs 0.1775; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -4.83, one-sided p = 0.000 (two-sided 0.000), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0736 [-0.0981, -0.0469] |

**Decision:** X4 Hedge grid PASSES the gate against B0 grid slot at 'practice': every required check passed.

### Gate: X5 M1sw fine vs B0 grid slot (practice)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0791 [-0.1059, -0.0515] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | pass | -0.1701 [-0.2133, -0.1275] over 24 races |
| win LL: deflated p < 0.05 | context | pass | per-race score +1.117 over 24 races; the best of 2 useless tries would reach about +0.108 by luck; deflated p = 0.000 (required once >= 10 trials; now 2) |
| win LL: CPCV median path better | required | pass | median 0.1155 vs 0.1775; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -5.47, one-sided p = 0.000 (two-sided 0.000), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0791 [-0.1024, -0.0554] |

**Decision:** X5 M1sw fine PASSES the gate against B0 grid slot at 'practice': every required check passed.

### Gate: X6 stack M1+B1 vs B0 grid slot (practice)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0790 [-0.1059, -0.0513] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | pass | -0.1700 [-0.2134, -0.1270] over 24 races |
| win LL: deflated p < 0.05 | context | pass | per-race score +1.115 over 24 races; the best of 2 useless tries would reach about +0.108 by luck; deflated p = 0.000 (required once >= 10 trials; now 2) |
| win LL: CPCV median path better | required | pass | median 0.1154 vs 0.1775; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -5.46, one-sided p = 0.000 (two-sided 0.000), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0790 [-0.1022, -0.0553] |

**Decision:** X6 stack M1+B1 PASSES the gate against B0 grid slot at 'practice': every required check passed.

### Gate: X7 slot sw vs B0 grid slot (practice)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | fail | -0.0016 [-0.0083, +0.0045] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | -0.0053 [-0.0165, +0.0060] over 24 races |
| win LL: deflated p < 0.05 | context | fail | per-race score +0.099 over 24 races; the best of 2 useless tries would reach about +0.108 by luck; deflated p = 0.518 (required once >= 10 trials; now 2) |
| win LL: CPCV median path better | required | pass | median 0.1735 vs 0.1775; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | fail | statistic -0.49, one-sided p = 0.315 (two-sided 0.631), 24 races |
| win LL: block bootstrap (3 races) | context | fail | -0.0016 [-0.0087, +0.0049] |

**Decision:** X7 slot sw does NOT pass the gate against B0 grid slot at 'practice' (failed: win LL: 95% CI on 2025 entirely below 0; podium LL: 95% CI on 2025 entirely below 0). Keep the incumbent; move the candidate to lab/.

### Gate: X8 stack M1+slot vs B0 grid slot (practice)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0791 [-0.1059, -0.0516] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | pass | -0.1699 [-0.2133, -0.1269] over 24 races |
| win LL: deflated p < 0.05 | context | pass | per-race score +1.123 over 24 races; the best of 2 useless tries would reach about +0.108 by luck; deflated p = 0.000 (required once >= 10 trials; now 2) |
| win LL: CPCV median path better | required | pass | median 0.1161 vs 0.1775; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -5.50, one-sided p = 0.000 (two-sided 0.000), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0791 [-0.1022, -0.0554] |

**Decision:** X8 stack M1+slot PASSES the gate against B0 grid slot at 'practice': every required check passed.

### Gate: POOL-linear B0+B1 vs B0 grid slot (quali)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0094 [+0.0004, +0.0180] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0069 [-0.0049, +0.0194] over 24 races |
| win LL: deflated p < 0.05 | required | fail | per-race score -0.414 over 24 races; the best of 12 useless tries would reach about +0.347 by luck; deflated p = 0.999 |
| win LL: CPCV median path better | required | pass | median 0.1144 vs 0.1190; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | fail | statistic +2.03, one-sided p = 0.973 (two-sided 0.054), 24 races |
| win LL: block bootstrap (3 races) | context | fail | +0.0094 [-0.0012, +0.0195] |

**Decision:** POOL-linear B0+B1 does NOT pass the gate against B0 grid slot at 'quali' (failed: win LL: 95% CI on 2025 entirely below 0; podium LL: 95% CI on 2025 entirely below 0; win LL: deflated p < 0.05). Keep the incumbent; move the candidate to lab/.

### Gate: POOL-log B0+B1 vs B0 grid slot (quali)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0087 [+0.0000, +0.0172] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0035 [-0.0073, +0.0149] over 24 races |
| win LL: deflated p < 0.05 | required | fail | per-race score -0.389 over 24 races; the best of 12 useless tries would reach about +0.347 by luck; deflated p = 0.999 |
| win LL: CPCV median path better | required | pass | median 0.1140 vs 0.1190; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | fail | statistic +1.90, one-sided p = 0.965 (two-sided 0.070), 24 races |
| win LL: block bootstrap (3 races) | context | fail | +0.0087 [-0.0019, +0.0188] |

**Decision:** POOL-log B0+B1 does NOT pass the gate against B0 grid slot at 'quali' (failed: win LL: 95% CI on 2025 entirely below 0; podium LL: 95% CI on 2025 entirely below 0; win LL: deflated p < 0.05). Keep the incumbent; move the candidate to lab/.

### Gate: POOL-linear B0+M1 vs B0 grid slot (quali)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0094 [+0.0008, +0.0174] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0066 [-0.0049, +0.0183] over 24 races |
| win LL: deflated p < 0.05 | required | fail | per-race score -0.432 over 24 races; the best of 12 useless tries would reach about +0.347 by luck; deflated p = 0.999 |
| win LL: CPCV median path better | required | pass | median 0.1143 vs 0.1190; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | fail | statistic +2.12, one-sided p = 0.977 (two-sided 0.045), 24 races |
| win LL: block bootstrap (3 races) | context | fail | +0.0094 [-0.0007, +0.0188] |

**Decision:** POOL-linear B0+M1 does NOT pass the gate against B0 grid slot at 'quali' (failed: win LL: 95% CI on 2025 entirely below 0; podium LL: 95% CI on 2025 entirely below 0; win LL: deflated p < 0.05). Keep the incumbent; move the candidate to lab/.

### Gate: POOL-log B0+M1 vs B0 grid slot (quali)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0085 [+0.0000, +0.0166] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0033 [-0.0073, +0.0142] over 24 races |
| win LL: deflated p < 0.05 | required | fail | per-race score -0.395 over 24 races; the best of 12 useless tries would reach about +0.347 by luck; deflated p = 0.999 |
| win LL: CPCV median path better | required | pass | median 0.1138 vs 0.1190; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | fail | statistic +1.94, one-sided p = 0.967 (two-sided 0.065), 24 races |
| win LL: block bootstrap (3 races) | context | fail | +0.0085 [-0.0015, +0.0180] |

**Decision:** POOL-log B0+M1 does NOT pass the gate against B0 grid slot at 'quali' (failed: win LL: 95% CI on 2025 entirely below 0; podium LL: 95% CI on 2025 entirely below 0; win LL: deflated p < 0.05). Keep the incumbent; move the candidate to lab/.

### Gate: B1 logistic vs B0 grid slot (quali)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0274 [+0.0092, +0.0456] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0256 [+0.0031, +0.0491] over 24 races |
| win LL: deflated p < 0.05 | context | fail | per-race score -0.580 over 24 races; the best of 1 useless tries would reach about +0.000 by luck; deflated p = 0.989 (required once >= 10 trials; now 1) |
| win LL: CPCV median path better | required | fail | median 0.1204 vs 0.1190; better on 2 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | fail | statistic +2.84, one-sided p = 0.995 (two-sided 0.009), 24 races |
| win LL: block bootstrap (3 races) | context | fail | +0.0274 [+0.0048, +0.0489] |

**Decision:** B1 logistic does NOT pass the gate against B0 grid slot at 'quali' (failed: win LL: 95% CI on 2025 entirely below 0; podium LL: 95% CI on 2025 entirely below 0; win LL: CPCV median path better). Keep the incumbent; move the candidate to lab/.

### Gate: B2 LightGBM vs B0 grid slot (quali)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0211 [+0.0048, +0.0371] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0359 [+0.0159, +0.0572] over 24 races |
| win LL: deflated p < 0.05 | context | fail | per-race score -0.506 over 24 races; the best of 1 useless tries would reach about +0.000 by luck; deflated p = 0.978 (required once >= 10 trials; now 1) |
| win LL: CPCV median path better | required | fail | median 0.1271 vs 0.1190; better on 0 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | fail | statistic +2.48, one-sided p = 0.990 (two-sided 0.021), 24 races |
| win LL: block bootstrap (3 races) | context | fail | +0.0211 [+0.0013, +0.0401] |

**Decision:** B2 LightGBM does NOT pass the gate against B0 grid slot at 'quali' (failed: win LL: 95% CI on 2025 entirely below 0; podium LL: 95% CI on 2025 entirely below 0; win LL: CPCV median path better). Keep the incumbent; move the candidate to lab/.

### Gate: M1 strength vs B0 grid slot (quali)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0274 [+0.0095, +0.0447] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0253 [+0.0037, +0.0474] over 24 races |
| win LL: deflated p < 0.05 | context | fail | per-race score -0.597 over 24 races; the best of 2 useless tries would reach about +0.108 by luck; deflated p = 0.997 (required once >= 10 trials; now 2) |
| win LL: CPCV median path better | required | fail | median 0.1195 vs 0.1190; better on 2 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | fail | statistic +2.92, one-sided p = 0.996 (two-sided 0.008), 24 races |
| win LL: block bootstrap (3 races) | context | fail | +0.0274 [+0.0058, +0.0476] |

**Decision:** M1 strength does NOT pass the gate against B0 grid slot at 'quali' (failed: win LL: 95% CI on 2025 entirely below 0; podium LL: 95% CI on 2025 entirely below 0; win LL: CPCV median path better). Keep the incumbent; move the candidate to lab/.

### Gate: M1-pure strength vs B0 grid slot (quali)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0664 [+0.0465, +0.0847] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | +0.1135 [+0.0837, +0.1414] over 24 races |
| win LL: deflated p < 0.05 | context | fail | per-race score -1.332 over 24 races; the best of 2 useless tries would reach about +0.108 by luck; deflated p = 1.000 (required once >= 10 trials; now 2) |
| win LL: CPCV median path better | required | fail | no CPCV run logged for M1-pure strength: run pitwall-f1 validate |
| win LL: Diebold-Mariano (HLN) | context | fail | statistic +6.53, one-sided p = 1.000 (two-sided 0.000), 24 races |
| win LL: block bootstrap (3 races) | context | fail | +0.0664 [+0.0425, +0.0882] |

**Decision:** M1-pure strength does NOT pass the gate against B0 grid slot at 'quali' (failed: win LL: 95% CI on 2025 entirely below 0; podium LL: 95% CI on 2025 entirely below 0; win LL: CPCV median path better). Keep the incumbent; move the candidate to lab/.

### Gate: M3 simulator vs B0 grid slot (quali)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0366 [+0.0207, +0.0517] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0478 [+0.0294, +0.0665] over 24 races |
| win LL: deflated p < 0.05 | context | fail | per-race score -0.904 over 24 races; the best of 1 useless tries would reach about +0.000 by luck; deflated p = 0.999 (required once >= 10 trials; now 1) |
| win LL: CPCV median path better | required | fail | no CPCV run logged for M3 simulator: run pitwall-f1 validate |
| win LL: Diebold-Mariano (HLN) | context | fail | statistic +4.43, one-sided p = 1.000 (two-sided 0.000), 24 races |
| win LL: block bootstrap (3 races) | context | fail | +0.0366 [+0.0163, +0.0551] |

**Decision:** M3 simulator does NOT pass the gate against B0 grid slot at 'quali' (failed: win LL: 95% CI on 2025 entirely below 0; podium LL: 95% CI on 2025 entirely below 0; win LL: CPCV median path better). Keep the incumbent; move the candidate to lab/.

### Gate: B1 stagewise vs B0 grid slot (quali)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0044 [-0.0159, +0.0257] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | -0.0021 [-0.0281, +0.0268] over 24 races |
| win LL: deflated p < 0.05 | context | fail | per-race score -0.081 over 24 races; the best of 4 useless tries would reach about +0.219 by luck; deflated p = 0.926 (required once >= 10 trials; now 4) |
| win LL: CPCV median path better | required | pass | median 0.1018 vs 0.1190; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | fail | statistic +0.40, one-sided p = 0.653 (two-sided 0.694), 24 races |
| win LL: block bootstrap (3 races) | context | fail | +0.0044 [-0.0195, +0.0267] |

**Decision:** B1 stagewise does NOT pass the gate against B0 grid slot at 'quali' (failed: win LL: 95% CI on 2025 entirely below 0; podium LL: 95% CI on 2025 entirely below 0). Keep the incumbent; move the candidate to lab/.

### Gate: M1 stagewise vs B0 grid slot (quali)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0033 [-0.0163, +0.0235] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | -0.0032 [-0.0273, +0.0229] over 24 races |
| win LL: deflated p < 0.05 | context | fail | per-race score -0.063 over 24 races; the best of 4 useless tries would reach about +0.219 by luck; deflated p = 0.911 (required once >= 10 trials; now 4) |
| win LL: CPCV median path better | required | pass | median 0.1017 vs 0.1190; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | fail | statistic +0.31, one-sided p = 0.620 (two-sided 0.759), 24 races |
| win LL: block bootstrap (3 races) | context | fail | +0.0033 [-0.0198, +0.0242] |

**Decision:** M1 stagewise does NOT pass the gate against B0 grid slot at 'quali' (failed: win LL: 95% CI on 2025 entirely below 0; podium LL: 95% CI on 2025 entirely below 0). Keep the incumbent; move the candidate to lab/.

### Gate: M4 Bayesian vs B0 grid slot (quali)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0507 [+0.0301, +0.0701] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0772 [+0.0459, +0.1071] over 24 races |
| win LL: deflated p < 0.05 | context | fail | per-race score -0.979 over 24 races; the best of 2 useless tries would reach about +0.108 by luck; deflated p = 1.000 (required once >= 10 trials; now 2) |
| win LL: CPCV median path better | required | fail | median 0.1627 vs 0.1190; better on 0 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | fail | statistic +4.79, one-sided p = 1.000 (two-sided 0.000), 24 races |
| win LL: block bootstrap (3 races) | context | fail | +0.0507 [+0.0259, +0.0741] |

**Decision:** M4 Bayesian does NOT pass the gate against B0 grid slot at 'quali' (failed: win LL: 95% CI on 2025 entirely below 0; podium LL: 95% CI on 2025 entirely below 0; win LL: CPCV median path better). Keep the incumbent; move the candidate to lab/.

### Gate: D1 reliability vs B0 grid slot (quali)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0273 [+0.0091, +0.0454] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0245 [+0.0019, +0.0481] over 24 races |
| win LL: deflated p < 0.05 | context | fail | per-race score -0.578 over 24 races; the best of 1 useless tries would reach about +0.000 by luck; deflated p = 0.988 (required once >= 10 trials; now 1) |
| win LL: CPCV median path better | required | fail | median 0.1209 vs 0.1190; better on 1 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | fail | statistic +2.83, one-sided p = 0.995 (two-sided 0.009), 24 races |
| win LL: block bootstrap (3 races) | context | fail | +0.0273 [+0.0047, +0.0490] |

**Decision:** D1 reliability does NOT pass the gate against B0 grid slot at 'quali' (failed: win LL: 95% CI on 2025 entirely below 0; podium LL: 95% CI on 2025 entirely below 0; win LL: CPCV median path better). Keep the incumbent; move the candidate to lab/.

### Gate: E1 Hedge vs B0 grid slot (quali)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0275 [+0.0093, +0.0456] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0255 [+0.0029, +0.0490] over 24 races |
| win LL: deflated p < 0.05 | context | fail | per-race score -0.584 over 24 races; the best of 1 useless tries would reach about +0.000 by luck; deflated p = 0.989 (required once >= 10 trials; now 1) |
| win LL: CPCV median path better | required | fail | median 0.1208 vs 0.1190; better on 1 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | fail | statistic +2.86, one-sided p = 0.996 (two-sided 0.009), 24 races |
| win LL: block bootstrap (3 races) | context | fail | +0.0275 [+0.0051, +0.0490] |

**Decision:** E1 Hedge does NOT pass the gate against B0 grid slot at 'quali' (failed: win LL: 95% CI on 2025 entirely below 0; podium LL: 95% CI on 2025 entirely below 0; win LL: CPCV median path better). Keep the incumbent; move the candidate to lab/.

### Gate: G1 GP pace vs B0 grid slot (quali)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0297 [+0.0116, +0.0477] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0285 [+0.0063, +0.0516] over 24 races |
| win LL: deflated p < 0.05 | context | fail | per-race score -0.634 over 24 races; the best of 1 useless tries would reach about +0.000 by luck; deflated p = 0.993 (required once >= 10 trials; now 1) |
| win LL: CPCV median path better | required | fail | median 0.1235 vs 0.1190; better on 0 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | fail | statistic +3.11, one-sided p = 0.998 (two-sided 0.005), 24 races |
| win LL: block bootstrap (3 races) | context | fail | +0.0297 [+0.0074, +0.0510] |

**Decision:** G1 GP pace does NOT pass the gate against B0 grid slot at 'quali' (failed: win LL: 95% CI on 2025 entirely below 0; podium LL: 95% CI on 2025 entirely below 0; win LL: CPCV median path better). Keep the incumbent; move the candidate to lab/.

### Gate: H1 HMM regime vs B0 grid slot (quali)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0305 [+0.0119, +0.0489] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0319 [+0.0087, +0.0562] over 24 races |
| win LL: deflated p < 0.05 | context | fail | per-race score -0.634 over 24 races; the best of 1 useless tries would reach about +0.000 by luck; deflated p = 0.994 (required once >= 10 trials; now 1) |
| win LL: CPCV median path better | required | fail | median 0.1246 vs 0.1190; better on 0 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | fail | statistic +3.11, one-sided p = 0.998 (two-sided 0.005), 24 races |
| win LL: block bootstrap (3 races) | context | fail | +0.0305 [+0.0077, +0.0521] |

**Decision:** H1 HMM regime does NOT pass the gate against B0 grid slot at 'quali' (failed: win LL: 95% CI on 2025 entirely below 0; podium LL: 95% CI on 2025 entirely below 0; win LL: CPCV median path better). Keep the incumbent; move the candidate to lab/.

### Gate: PF1 particle vs B0 grid slot (quali)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0291 [+0.0109, +0.0472] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0282 [+0.0067, +0.0507] over 24 races |
| win LL: deflated p < 0.05 | context | fail | per-race score -0.618 over 24 races; the best of 1 useless tries would reach about +0.000 by luck; deflated p = 0.992 (required once >= 10 trials; now 1) |
| win LL: CPCV median path better | required | fail | median 0.1229 vs 0.1190; better on 0 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | fail | statistic +3.03, one-sided p = 0.997 (two-sided 0.006), 24 races |
| win LL: block bootstrap (3 races) | context | fail | +0.0291 [+0.0066, +0.0507] |

**Decision:** PF1 particle does NOT pass the gate against B0 grid slot at 'quali' (failed: win LL: 95% CI on 2025 entirely below 0; podium LL: 95% CI on 2025 entirely below 0; win LL: CPCV median path better). Keep the incumbent; move the candidate to lab/.

### Gate: R1 Glicko-2 vs B0 grid slot (quali)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0288 [+0.0113, +0.0457] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0262 [+0.0059, +0.0472] over 24 races |
| win LL: deflated p < 0.05 | context | fail | per-race score -0.641 over 24 races; the best of 1 useless tries would reach about +0.000 by luck; deflated p = 0.992 (required once >= 10 trials; now 1) |
| win LL: CPCV median path better | required | fail | median 0.1225 vs 0.1190; better on 0 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | fail | statistic +3.14, one-sided p = 0.998 (two-sided 0.005), 24 races |
| win LL: block bootstrap (3 races) | context | fail | +0.0288 [+0.0074, +0.0491] |

**Decision:** R1 Glicko-2 does NOT pass the gate against B0 grid slot at 'quali' (failed: win LL: 95% CI on 2025 entirely below 0; podium LL: 95% CI on 2025 entirely below 0; win LL: CPCV median path better). Keep the incumbent; move the candidate to lab/.

### Gate: S1 circuit EB vs B0 grid slot (quali)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0292 [+0.0116, +0.0464] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0279 [+0.0069, +0.0496] over 24 races |
| win LL: deflated p < 0.05 | context | fail | per-race score -0.643 over 24 races; the best of 1 useless tries would reach about +0.000 by luck; deflated p = 0.992 (required once >= 10 trials; now 1) |
| win LL: CPCV median path better | required | fail | median 0.1224 vs 0.1190; better on 1 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | fail | statistic +3.15, one-sided p = 0.998 (two-sided 0.005), 24 races |
| win LL: block bootstrap (3 races) | context | fail | +0.0292 [+0.0074, +0.0498] |

**Decision:** S1 circuit EB does NOT pass the gate against B0 grid slot at 'quali' (failed: win LL: 95% CI on 2025 entirely below 0; podium LL: 95% CI on 2025 entirely below 0; win LL: CPCV median path better). Keep the incumbent; move the candidate to lab/.

### Gate: T1 Thurstone vs B0 grid slot (quali)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0059 [-0.0128, +0.0250] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0048 [-0.0251, +0.0381] over 24 races |
| win LL: deflated p < 0.05 | context | fail | per-race score -0.120 over 24 races; the best of 1 useless tries would reach about +0.000 by luck; deflated p = 0.717 (required once >= 10 trials; now 1) |
| win LL: CPCV median path better | required | pass | median 0.1040 vs 0.1190; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | fail | statistic +0.59, one-sided p = 0.719 (two-sided 0.561), 24 races |
| win LL: block bootstrap (3 races) | context | fail | +0.0059 [-0.0163, +0.0268] |

**Decision:** T1 Thurstone does NOT pass the gate against B0 grid slot at 'quali' (failed: win LL: 95% CI on 2025 entirely below 0; podium LL: 95% CI on 2025 entirely below 0). Keep the incumbent; move the candidate to lab/.

### Gate: V1 GARCH vs B0 grid slot (quali)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0292 [+0.0115, +0.0465] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0278 [+0.0067, +0.0496] over 24 races |
| win LL: deflated p < 0.05 | context | fail | per-race score -0.641 over 24 races; the best of 1 useless tries would reach about +0.000 by luck; deflated p = 0.992 (required once >= 10 trials; now 1) |
| win LL: CPCV median path better | required | fail | median 0.1219 vs 0.1190; better on 1 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | fail | statistic +3.14, one-sided p = 0.998 (two-sided 0.005), 24 races |
| win LL: block bootstrap (3 races) | context | fail | +0.0292 [+0.0074, +0.0499] |

**Decision:** V1 GARCH does NOT pass the gate against B0 grid slot at 'quali' (failed: win LL: 95% CI on 2025 entirely below 0; podium LL: 95% CI on 2025 entirely below 0; win LL: CPCV median path better). Keep the incumbent; move the candidate to lab/.

### Gate: X1 M1sw+team vs B0 grid slot (quali)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0041 [-0.0153, +0.0241] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | -0.0029 [-0.0267, +0.0227] over 24 races |
| win LL: deflated p < 0.05 | context | fail | per-race score -0.079 over 24 races; the best of 2 useless tries would reach about +0.108 by luck; deflated p = 0.814 (required once >= 10 trials; now 2) |
| win LL: CPCV median path better | required | pass | median 0.1022 vs 0.1190; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | fail | statistic +0.39, one-sided p = 0.650 (two-sided 0.701), 24 races |
| win LL: block bootstrap (3 races) | context | fail | +0.0041 [-0.0191, +0.0250] |

**Decision:** X1 M1sw+team does NOT pass the gate against B0 grid slot at 'quali' (failed: win LL: 95% CI on 2025 entirely below 0; podium LL: 95% CI on 2025 entirely below 0). Keep the incumbent; move the candidate to lab/.

### Gate: X2 M1sw+team+DNF vs B0 grid slot (quali)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0044 [-0.0147, +0.0241] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | -0.0030 [-0.0266, +0.0225] over 24 races |
| win LL: deflated p < 0.05 | context | fail | per-race score -0.087 over 24 races; the best of 2 useless tries would reach about +0.108 by luck; deflated p = 0.824 (required once >= 10 trials; now 2) |
| win LL: CPCV median path better | required | pass | median 0.1024 vs 0.1190; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | fail | statistic +0.43, one-sided p = 0.664 (two-sided 0.672), 24 races |
| win LL: block bootstrap (3 races) | context | fail | +0.0044 [-0.0185, +0.0253] |

**Decision:** X2 M1sw+team+DNF does NOT pass the gate against B0 grid slot at 'quali' (failed: win LL: 95% CI on 2025 entirely below 0; podium LL: 95% CI on 2025 entirely below 0). Keep the incumbent; move the candidate to lab/.

### Gate: X3 Hedge stagewise vs B0 grid slot (quali)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0051 [-0.0144, +0.0253] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | -0.0007 [-0.0270, +0.0284] over 24 races |
| win LL: deflated p < 0.05 | context | fail | per-race score -0.098 over 24 races; the best of 1 useless tries would reach about +0.000 by luck; deflated p = 0.682 (required once >= 10 trials; now 1) |
| win LL: CPCV median path better | required | pass | median 0.1018 vs 0.1190; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | fail | statistic +0.48, one-sided p = 0.683 (two-sided 0.634), 24 races |
| win LL: block bootstrap (3 races) | context | fail | +0.0051 [-0.0180, +0.0264] |

**Decision:** X3 Hedge stagewise does NOT pass the gate against B0 grid slot at 'quali' (failed: win LL: 95% CI on 2025 entirely below 0; podium LL: 95% CI on 2025 entirely below 0). Keep the incumbent; move the candidate to lab/.

### Gate: X4 Hedge grid vs B0 grid slot (quali)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0058 [-0.0127, +0.0248] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0036 [-0.0251, +0.0356] over 24 races |
| win LL: deflated p < 0.05 | context | fail | per-race score -0.120 over 24 races; the best of 1 useless tries would reach about +0.000 by luck; deflated p = 0.716 (required once >= 10 trials; now 1) |
| win LL: CPCV median path better | required | pass | median 0.1028 vs 0.1190; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | fail | statistic +0.59, one-sided p = 0.719 (two-sided 0.562), 24 races |
| win LL: block bootstrap (3 races) | context | fail | +0.0058 [-0.0163, +0.0264] |

**Decision:** X4 Hedge grid does NOT pass the gate against B0 grid slot at 'quali' (failed: win LL: 95% CI on 2025 entirely below 0; podium LL: 95% CI on 2025 entirely below 0). Keep the incumbent; move the candidate to lab/.

### Gate: X5 M1sw fine vs B0 grid slot (quali)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0033 [-0.0163, +0.0234] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | -0.0033 [-0.0274, +0.0227] over 24 races |
| win LL: deflated p < 0.05 | context | fail | per-race score -0.063 over 24 races; the best of 2 useless tries would reach about +0.108 by luck; deflated p = 0.794 (required once >= 10 trials; now 2) |
| win LL: CPCV median path better | required | pass | median 0.1017 vs 0.1190; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | fail | statistic +0.31, one-sided p = 0.620 (two-sided 0.760), 24 races |
| win LL: block bootstrap (3 races) | context | fail | +0.0033 [-0.0198, +0.0242] |

**Decision:** X5 M1sw fine does NOT pass the gate against B0 grid slot at 'quali' (failed: win LL: 95% CI on 2025 entirely below 0; podium LL: 95% CI on 2025 entirely below 0). Keep the incumbent; move the candidate to lab/.

### Gate: X6 stack M1+B1 vs B0 grid slot (quali)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0033 [-0.0163, +0.0235] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | -0.0031 [-0.0272, +0.0231] over 24 races |
| win LL: deflated p < 0.05 | context | fail | per-race score -0.063 over 24 races; the best of 2 useless tries would reach about +0.108 by luck; deflated p = 0.793 (required once >= 10 trials; now 2) |
| win LL: CPCV median path better | required | pass | median 0.1016 vs 0.1190; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | fail | statistic +0.31, one-sided p = 0.620 (two-sided 0.760), 24 races |
| win LL: block bootstrap (3 races) | context | fail | +0.0033 [-0.0199, +0.0243] |

**Decision:** X6 stack M1+B1 does NOT pass the gate against B0 grid slot at 'quali' (failed: win LL: 95% CI on 2025 entirely below 0; podium LL: 95% CI on 2025 entirely below 0). Keep the incumbent; move the candidate to lab/.

### Gate: X7 slot sw vs B0 grid slot (quali)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | fail | -0.0055 [-0.0115, +0.0008] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0039 [-0.0081, +0.0168] over 24 races |
| win LL: deflated p < 0.05 | context | fail | per-race score +0.351 over 24 races; the best of 2 useless tries would reach about +0.108 by luck; deflated p = 0.156 (required once >= 10 trials; now 2) |
| win LL: CPCV median path better | required | pass | median 0.1157 vs 0.1190; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -1.72, one-sided p = 0.049 (two-sided 0.099), 24 races |
| win LL: block bootstrap (3 races) | context | fail | -0.0055 [-0.0123, +0.0017] |

**Decision:** X7 slot sw does NOT pass the gate against B0 grid slot at 'quali' (failed: win LL: 95% CI on 2025 entirely below 0; podium LL: 95% CI on 2025 entirely below 0). Keep the incumbent; move the candidate to lab/.

### Gate: X8 stack M1+slot vs B0 grid slot (quali)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | fail | -0.0064 [-0.0196, +0.0071] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | -0.0113 [-0.0314, +0.0110] over 24 races |
| win LL: deflated p < 0.05 | context | fail | per-race score +0.187 over 24 races; the best of 2 useless tries would reach about +0.108 by luck; deflated p = 0.354 (required once >= 10 trials; now 2) |
| win LL: CPCV median path better | required | pass | median 0.0986 vs 0.1190; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | fail | statistic -0.91, one-sided p = 0.185 (two-sided 0.370), 24 races |
| win LL: block bootstrap (3 races) | context | fail | -0.0064 [-0.0210, +0.0069] |

**Decision:** X8 stack M1+slot does NOT pass the gate against B0 grid slot at 'quali' (failed: win LL: 95% CI on 2025 entirely below 0; podium LL: 95% CI on 2025 entirely below 0). Keep the incumbent; move the candidate to lab/.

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
| G1 | practice | 1 |
| G1 | pre | 1 |
| G1 | quali | 1 |
| H1 | practice | 1 |
| H1 | pre | 1 |
| H1 | quali | 1 |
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
| pre | B1 logistic | 0.6432 | 1.0000 | no |
| pre | B2 LightGBM | 0.8561 | 1.0000 | no |
| pre | M1 strength | 0.5655 | 1.0000 | no |
| pre | M1-pure strength | 0.9923 | 1.0000 | no |
| pre | M3 simulator | 0.9931 | 1.0000 | no |
| pre | B1 stagewise | 0.1945 | 0.4519 | no |
| pre | M1 stagewise | 0.0440 | 0.1206 | no |
| pre | M4 Bayesian | 0.9022 | 1.0000 | no |
| pre | D1 reliability | 0.6124 | 1.0000 | no |
| pre | E1 Hedge | 0.6443 | 1.0000 | no |
| pre | G1 GP pace | 0.8430 | 1.0000 | no |
| pre | H1 HMM regime | 0.8612 | 1.0000 | no |
| pre | PF1 particle | 0.7456 | 1.0000 | no |
| pre | R1 Glicko-2 | 0.6351 | 1.0000 | no |
| pre | S1 circuit EB | 0.7268 | 1.0000 | no |
| pre | T1 Thurstone | 0.2619 | 0.5747 | no |
| pre | V1 GARCH | 0.6763 | 1.0000 | no |
| pre | X1 M1sw+team | 0.0538 | 0.1371 | no |
| pre | X2 M1sw+team+DNF | 0.0458 | 0.1206 | no |
| pre | X3 Hedge stagewise | 0.1717 | 0.4238 | no |
| pre | X4 Hedge grid | 0.2249 | 0.5076 | no |
| pre | X5 M1sw fine | 0.0445 | 0.1206 | no |
| pre | X6 stack M1+B1 | 0.0445 | 0.1206 | no |
| pre | X7 slot sw | 0.7414 | 1.0000 | no |
| pre | X8 stack M1+slot | 0.0338 | 0.1068 | no |
| practice | B1 logistic | 0.0001 | 0.0003 | discovery |
| practice | B2 LightGBM | 0.0001 | 0.0003 | discovery |
| practice | M1 strength | 0.0001 | 0.0003 | discovery |
| practice | M1-pure strength | 0.0001 | 0.0003 | discovery |
| practice | M3 simulator | 0.0001 | 0.0003 | discovery |
| practice | B1 stagewise | 0.0001 | 0.0003 | discovery |
| practice | M1 stagewise | 0.0001 | 0.0003 | discovery |
| practice | M4 Bayesian | 0.0001 | 0.0003 | discovery |
| practice | D1 reliability | 0.0001 | 0.0003 | discovery |
| practice | E1 Hedge | 0.0001 | 0.0003 | discovery |
| practice | G1 GP pace | 0.0001 | 0.0003 | discovery |
| practice | H1 HMM regime | 0.0001 | 0.0003 | discovery |
| practice | PF1 particle | 0.0001 | 0.0003 | discovery |
| practice | R1 Glicko-2 | 0.0001 | 0.0003 | discovery |
| practice | S1 circuit EB | 0.0001 | 0.0003 | discovery |
| practice | T1 Thurstone | 0.0001 | 0.0003 | discovery |
| practice | V1 GARCH | 0.0001 | 0.0003 | discovery |
| practice | X1 M1sw+team | 0.0001 | 0.0003 | discovery |
| practice | X2 M1sw+team+DNF | 0.0001 | 0.0003 | discovery |
| practice | X3 Hedge stagewise | 0.0001 | 0.0003 | discovery |
| practice | X4 Hedge grid | 0.0001 | 0.0003 | discovery |
| practice | X5 M1sw fine | 0.0001 | 0.0003 | discovery |
| practice | X6 stack M1+B1 | 0.0001 | 0.0003 | discovery |
| practice | X7 slot sw | 0.3110 | 0.6640 | no |
| practice | X8 stack M1+slot | 0.0001 | 0.0003 | discovery |
| quali | POOL-linear B0+B1 | 0.9795 | 1.0000 | no |
| quali | POOL-log B0+B1 | 0.9754 | 1.0000 | no |
| quali | POOL-linear B0+M1 | 0.9829 | 1.0000 | no |
| quali | POOL-log B0+M1 | 0.9756 | 1.0000 | no |
| quali | B1 logistic | 0.9981 | 1.0000 | no |
| quali | B2 LightGBM | 0.9937 | 1.0000 | no |
| quali | M1 strength | 0.9985 | 1.0000 | no |
| quali | M1-pure strength | 1.0000 | 1.0000 | no |
| quali | M3 simulator | 1.0000 | 1.0000 | no |
| quali | B1 stagewise | 0.6638 | 1.0000 | no |
| quali | M1 stagewise | 0.6338 | 1.0000 | no |
| quali | M4 Bayesian | 1.0000 | 1.0000 | no |
| quali | D1 reliability | 0.9981 | 1.0000 | no |
| quali | E1 Hedge | 0.9981 | 1.0000 | no |
| quali | G1 GP pace | 0.9991 | 1.0000 | no |
| quali | H1 HMM regime | 0.9990 | 1.0000 | no |
| quali | PF1 particle | 0.9987 | 1.0000 | no |
| quali | R1 Glicko-2 | 0.9989 | 1.0000 | no |
| quali | S1 circuit EB | 0.9989 | 1.0000 | no |
| quali | T1 Thurstone | 0.7367 | 1.0000 | no |
| quali | V1 GARCH | 0.9989 | 1.0000 | no |
| quali | X1 M1sw+team | 0.6661 | 1.0000 | no |
| quali | X2 M1sw+team+DNF | 0.6800 | 1.0000 | no |
| quali | X3 Hedge stagewise | 0.6968 | 1.0000 | no |
| quali | X4 Hedge grid | 0.7352 | 1.0000 | no |
| quali | X5 M1sw fine | 0.6337 | 1.0000 | no |
| quali | X6 stack M1+B1 | 0.6340 | 1.0000 | no |
| quali | X7 slot sw | 0.0420 | 0.1206 | no |
| quali | X8 stack M1+slot | 0.1773 | 0.4244 | no |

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

No B0 + B1 / B0 + M1 pool passes gate_v2 after qualifying. Recommendation: keep the plain grid baseline (B0) at the quali moment, as final_config.json already does.
Re-check: B1 logistic passes gate_v2 against B0 at 'practice'; worth a dedicated phase before any config change.
Re-check: B2 LightGBM passes gate_v2 against B0 at 'practice'; worth a dedicated phase before any config change.
Re-check: M1 strength passes gate_v2 against B0 at 'practice'; worth a dedicated phase before any config change.
Re-check: B1 stagewise passes gate_v2 against B0 at 'practice'; worth a dedicated phase before any config change.
Re-check: M1 stagewise passes gate_v2 against B0 at 'practice'; worth a dedicated phase before any config change.
Re-check: M4 Bayesian passes gate_v2 against B0 at 'practice'; worth a dedicated phase before any config change.
Re-check: D1 reliability passes gate_v2 against B0 at 'practice'; worth a dedicated phase before any config change.
Re-check: E1 Hedge passes gate_v2 against B0 at 'practice'; worth a dedicated phase before any config change.
Re-check: G1 GP pace passes gate_v2 against B0 at 'practice'; worth a dedicated phase before any config change.
Re-check: H1 HMM regime passes gate_v2 against B0 at 'practice'; worth a dedicated phase before any config change.
Re-check: PF1 particle passes gate_v2 against B0 at 'practice'; worth a dedicated phase before any config change.
Re-check: R1 Glicko-2 passes gate_v2 against B0 at 'practice'; worth a dedicated phase before any config change.
Re-check: S1 circuit EB passes gate_v2 against B0 at 'practice'; worth a dedicated phase before any config change.
Re-check: T1 Thurstone passes gate_v2 against B0 at 'practice'; worth a dedicated phase before any config change.
Re-check: V1 GARCH passes gate_v2 against B0 at 'practice'; worth a dedicated phase before any config change.
Re-check: X1 M1sw+team passes gate_v2 against B0 at 'practice'; worth a dedicated phase before any config change.
Re-check: X2 M1sw+team+DNF passes gate_v2 against B0 at 'practice'; worth a dedicated phase before any config change.
Re-check: X3 Hedge stagewise passes gate_v2 against B0 at 'practice'; worth a dedicated phase before any config change.
Re-check: X4 Hedge grid passes gate_v2 against B0 at 'practice'; worth a dedicated phase before any config change.
Re-check: X5 M1sw fine passes gate_v2 against B0 at 'practice'; worth a dedicated phase before any config change.
Re-check: X6 stack M1+B1 passes gate_v2 against B0 at 'practice'; worth a dedicated phase before any config change.
Re-check: X8 stack M1+slot passes gate_v2 against B0 at 'practice'; worth a dedicated phase before any config change.

## Run times (last validation run, this machine)

| validation | model | seconds |
|---|---|---|
| cpcv | X5 M1sw fine | 3414 |
| cpcv | X6 stack M1+B1 | 3710 |
| cpcv | X7 slot sw | 303 |
| cpcv | X8 stack M1+slot | 2870 |
| walk_forward | all | 3503 |
Total: 230.0 min.

