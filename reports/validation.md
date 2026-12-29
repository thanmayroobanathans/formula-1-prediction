# pitwall validation (Phase 15)

Generated 2026-12-29 (git 8b73e44). Data fingerprint(s): 068b0bc501f2, 1264e0ce8cbb, 1b99ba66e3d5, 40e791bea0de, 5ea64a7fcd96, 6f091d0bcf72, 857515c02cf8, 9b8652b5d9d6, a96f44977aff, afd9efb4e671, c7cf4c111017, cc48b6836798, ee773045a21c, ee9b3a315966, fef83897a80a. 2026 is never used.

- **Walk-forward** (primary, time-honest): every race of 2024-2025 predicted by models trained only on earlier races. The gate season is 2025.
- **CPCV** (robustness check): races 2018-2025 in 8 time blocks, every pair of blocks as test (28 splits), 10-race embargo after each test block, assembled into 7 full backtest paths. Log loss = binary log loss over driver rows.
- Lower log loss is better. P5 / P95 are interpolated from the 7 path scores.

## Moment: pre

| Model | WF win LL 2024-25 | WF win LL 2025 | CPCV win mean | win P5 | win median | win P95 | CPCV podium mean | podium P5 | podium median | podium P95 |
|---|---|---|---|---|---|---|---|---|---|---|
| B0 grid slot | 0.1472 | 0.1394 | 0.1355 | 0.1345 | 0.1355 | 0.1363 | 0.2916 | 0.2911 | 0.2915 | 0.2925 |
| F3 T1+ext | 0.1368 | 0.1277 | 0.1168 | 0.1142 | 0.1161 | 0.1200 | 0.2555 | 0.2533 | 0.2550 | 0.2585 |
| K1 stack M1ext+slot | 0.1320 | 0.1226 | 0.1136 | 0.1129 | 0.1134 | 0.1149 | 0.2568 | 0.2545 | 0.2564 | 0.2606 |
| L3 T1 on K1 stack | 0.1318 | 0.1201 | 0.1140 | 0.1130 | 0.1140 | 0.1154 | 0.2536 | 0.2514 | 0.2527 | 0.2564 |
| M1 stagewise | 0.1343 | 0.1272 | 0.1159 | 0.1149 | 0.1157 | 0.1176 | 0.2589 | 0.2563 | 0.2585 | 0.2624 |
| N2 T1 on N1 stack | 0.1330 | 0.1209 | 0.1143 | 0.1132 | 0.1141 | 0.1157 | 0.2528 | 0.2504 | 0.2524 | 0.2557 |
| N3 T1+ext3 | 0.1378 | 0.1289 | 0.1159 | 0.1142 | 0.1162 | 0.1177 | 0.2542 | 0.2522 | 0.2528 | 0.2570 |
| N4 L3 fine noise | 0.1336 | 0.1236 | 0.1145 | 0.1135 | 0.1141 | 0.1161 | 0.2538 | 0.2515 | 0.2536 | 0.2580 |
| N5 L3 podium tuned | 0.1318 | 0.1232 | 0.1140 | 0.1128 | 0.1137 | 0.1153 | 0.2536 | 0.2507 | 0.2536 | 0.2578 |
| B1 stagewise | 0.1382 | 0.1330 | 0.1167 | 0.1163 | 0.1166 | 0.1172 | 0.2590 | 0.2579 | 0.2594 | 0.2600 |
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
| B1 logistic | 0.1437 | 0.1415 | 0.1293 | 0.1285 | 0.1292 | 0.1302 | 0.2713 | 0.2693 | 0.2714 | 0.2733 |
| M1 strength | 0.1437 | 0.1410 | 0.1299 | 0.1278 | 0.1294 | 0.1324 | 0.2743 | 0.2696 | 0.2740 | 0.2797 |
| B2 LightGBM | 0.1502 | 0.1469 | 0.1490 | 0.1445 | 0.1499 | 0.1510 | 0.3111 | 0.3052 | 0.3113 | 0.3159 |
| N1 stack M1ext3+slot | 0.1328 | 0.1238 | 0.1139 | 0.1130 | 0.1141 | 0.1148 | 0.2559 | 0.2540 | 0.2563 | 0.2586 |
| P1 T1 on L1 stack | 0.1318 | 0.1200 | 0.1139 | 0.1130 | 0.1141 | 0.1145 | 0.2537 | 0.2519 | 0.2530 | 0.2561 |
| P2 L3 holdout 0.4 | 0.1328 | 0.1228 | 0.1160 | 0.1141 | 0.1153 | 0.1183 | 0.2568 | 0.2541 | 0.2574 | 0.2590 |
| P3 L3 tune 10k sims | 0.1323 | 0.1206 | 0.1140 | 0.1132 | 0.1140 | 0.1147 | 0.2535 | 0.2513 | 0.2526 | 0.2560 |
| Q1 P1 40k sims | 0.1318 | 0.1200 | 0.1138 | 0.1130 | 0.1140 | 0.1144 | 0.2538 | 0.2519 | 0.2531 | 0.2562 |
| Q2 P1 40k sims tune 10k | 0.1323 | 0.1205 | 0.1142 | 0.1131 | 0.1143 | 0.1155 | 0.2543 | 0.2530 | 0.2536 | 0.2561 |
| R1 mix P1+K1 | 0.1318 | 0.1212 | 0.1133 | 0.1127 | 0.1132 | 0.1142 | 0.2542 | 0.2517 | 0.2537 | 0.2573 |
| R2 mix P1 0.7+K1 | 0.1317 | 0.1207 | 0.1134 | 0.1127 | 0.1135 | 0.1142 | 0.2536 | 0.2512 | 0.2530 | 0.2565 |
| S1 mix P1+K1+F3 | 0.1330 | 0.1229 | 0.1137 | 0.1127 | 0.1136 | 0.1145 | 0.2529 | 0.2507 | 0.2532 | 0.2547 |
| S2 mix P1 0.5+K1+F3 | 0.1327 | 0.1221 | 0.1136 | 0.1127 | 0.1137 | 0.1142 | 0.2527 | 0.2503 | 0.2528 | 0.2546 |
| T1 mix P1 0.8+K1 | 0.1318 | 0.1205 | 0.1135 | 0.1128 | 0.1136 | 0.1142 | 0.2535 | 0.2511 | 0.2529 | 0.2562 |
| T2 mix L3 0.7+K1 | 0.1317 | 0.1208 | 0.1136 | 0.1127 | 0.1135 | 0.1147 | 0.2535 | 0.2510 | 0.2529 | 0.2565 |

![CPCV paths, pre](validation_cpcv_pre.png)

## Moment: practice

| Model | WF win LL 2024-25 | WF win LL 2025 | CPCV win mean | win P5 | win median | win P95 | CPCV podium mean | podium P5 | podium median | podium P95 |
|---|---|---|---|---|---|---|---|---|---|---|
| B0 grid slot | 0.2043 | 0.2058 | 0.1770 | 0.1741 | 0.1775 | 0.1787 | 0.3669 | 0.3625 | 0.3669 | 0.3704 |
| F3 T1+ext | 0.1366 | 0.1273 | 0.1167 | 0.1143 | 0.1158 | 0.1204 | 0.2556 | 0.2530 | 0.2554 | 0.2588 |
| K1 stack M1ext+slot | 0.1329 | 0.1223 | 0.1141 | 0.1133 | 0.1139 | 0.1155 | 0.2576 | 0.2547 | 0.2570 | 0.2620 |
| L3 T1 on K1 stack | 0.1325 | 0.1200 | 0.1151 | 0.1137 | 0.1149 | 0.1175 | 0.2548 | 0.2511 | 0.2556 | 0.2574 |
| M1 stagewise | 0.1344 | 0.1267 | 0.1157 | 0.1146 | 0.1155 | 0.1174 | 0.2591 | 0.2563 | 0.2589 | 0.2627 |
| N1 stack M1ext3+slot | 0.1334 | 0.1235 | 0.1144 | 0.1135 | 0.1146 | 0.1156 | 0.2568 | 0.2543 | 0.2569 | 0.2601 |
| N2 T1 on N1 stack | 0.1338 | 0.1209 | 0.1157 | 0.1139 | 0.1150 | 0.1186 | 0.2547 | 0.2510 | 0.2551 | 0.2571 |
| N3 T1+ext3 | 0.1363 | 0.1263 | 0.1169 | 0.1150 | 0.1160 | 0.1206 | 0.2552 | 0.2524 | 0.2543 | 0.2595 |
| N4 L3 fine noise | 0.1354 | 0.1230 | 0.1149 | 0.1133 | 0.1143 | 0.1174 | 0.2547 | 0.2502 | 0.2544 | 0.2594 |
| N5 L3 podium tuned | 0.1328 | 0.1232 | 0.1147 | 0.1129 | 0.1141 | 0.1175 | 0.2548 | 0.2503 | 0.2541 | 0.2597 |
| B1 stagewise | 0.1386 | 0.1327 | 0.1166 | 0.1162 | 0.1165 | 0.1171 | 0.2595 | 0.2583 | 0.2596 | 0.2605 |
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
| B1 logistic | 0.1437 | 0.1413 | 0.1292 | 0.1283 | 0.1292 | 0.1301 | 0.2716 | 0.2695 | 0.2720 | 0.2735 |
| M1 strength | 0.1437 | 0.1408 | 0.1297 | 0.1277 | 0.1293 | 0.1323 | 0.2744 | 0.2696 | 0.2742 | 0.2799 |
| B2 LightGBM | 0.1525 | 0.1507 | 0.1489 | 0.1458 | 0.1492 | 0.1517 | 0.3105 | 0.3066 | 0.3099 | 0.3147 |
| P1 T1 on L1 stack | 0.1325 | 0.1191 | 0.1151 | 0.1137 | 0.1148 | 0.1176 | 0.2548 | 0.2512 | 0.2554 | 0.2570 |
| P2 L3 holdout 0.4 | 0.1334 | 0.1219 | 0.1172 | 0.1146 | 0.1168 | 0.1210 | 0.2596 | 0.2564 | 0.2590 | 0.2633 |
| P3 L3 tune 10k sims | 0.1324 | 0.1202 | 0.1154 | 0.1141 | 0.1149 | 0.1177 | 0.2557 | 0.2516 | 0.2568 | 0.2589 |
| Q1 P1 40k sims | 0.1324 | 0.1191 | 0.1150 | 0.1137 | 0.1147 | 0.1175 | 0.2549 | 0.2513 | 0.2554 | 0.2571 |
| Q2 P1 40k sims tune 10k | 0.1331 | 0.1202 | 0.1152 | 0.1133 | 0.1156 | 0.1175 | 0.2559 | 0.2516 | 0.2567 | 0.2592 |
| R1 mix P1+K1 | 0.1326 | 0.1206 | 0.1141 | 0.1132 | 0.1139 | 0.1154 | 0.2550 | 0.2516 | 0.2556 | 0.2584 |
| R2 mix P1 0.7+K1 | 0.1325 | 0.1200 | 0.1144 | 0.1133 | 0.1143 | 0.1160 | 0.2545 | 0.2510 | 0.2553 | 0.2575 |
| S1 mix P1+K1+F3 | 0.1335 | 0.1224 | 0.1141 | 0.1130 | 0.1138 | 0.1160 | 0.2535 | 0.2504 | 0.2547 | 0.2554 |
| S2 mix P1 0.5+K1+F3 | 0.1332 | 0.1215 | 0.1142 | 0.1129 | 0.1140 | 0.1162 | 0.2534 | 0.2499 | 0.2550 | 0.2554 |
| T1 mix P1 0.8+K1 | 0.1325 | 0.1197 | 0.1145 | 0.1134 | 0.1145 | 0.1164 | 0.2544 | 0.2509 | 0.2553 | 0.2572 |
| T2 mix L3 0.7+K1 | 0.1325 | 0.1206 | 0.1144 | 0.1133 | 0.1143 | 0.1160 | 0.2546 | 0.2509 | 0.2555 | 0.2578 |

![CPCV paths, practice](validation_cpcv_practice.png)

## Moment: quali

| Model | WF win LL 2024-25 | WF win LL 2025 | CPCV win mean | win P5 | win median | win P95 | CPCV podium mean | podium P5 | podium median | podium P95 |
|---|---|---|---|---|---|---|---|---|---|---|
| B0 grid slot | 0.1111 | 0.0960 | 0.1189 | 0.1185 | 0.1190 | 0.1191 | 0.2395 | 0.2386 | 0.2397 | 0.2402 |
| F3 T1+ext | 0.1077 | 0.0822 | 0.1026 | 0.1000 | 0.1023 | 0.1048 | 0.2196 | 0.2181 | 0.2190 | 0.2221 |
| K1 stack M1ext+slot | 0.1064 | 0.0853 | 0.0996 | 0.0984 | 0.0997 | 0.1005 | 0.2194 | 0.2177 | 0.2193 | 0.2210 |
| L3 T1 on K1 stack | 0.1073 | 0.0829 | 0.1005 | 0.0989 | 0.1006 | 0.1019 | 0.2178 | 0.2158 | 0.2180 | 0.2200 |
| M1 stagewise | 0.1163 | 0.0993 | 0.1017 | 0.1009 | 0.1017 | 0.1026 | 0.2214 | 0.2195 | 0.2215 | 0.2227 |
| N1 stack M1ext3+slot | 0.1071 | 0.0866 | 0.1007 | 0.0993 | 0.1012 | 0.1017 | 0.2197 | 0.2179 | 0.2199 | 0.2219 |
| N2 T1 on N1 stack | 0.1073 | 0.0832 | 0.1013 | 0.1001 | 0.1018 | 0.1020 | 0.2177 | 0.2152 | 0.2178 | 0.2200 |
| N3 T1+ext3 | 0.1094 | 0.0843 | 0.1042 | 0.1012 | 0.1049 | 0.1073 | 0.2209 | 0.2187 | 0.2203 | 0.2242 |
| N4 L3 fine noise | 0.1092 | 0.0838 | 0.1002 | 0.0990 | 0.1003 | 0.1018 | 0.2172 | 0.2154 | 0.2176 | 0.2186 |
| N5 L3 podium tuned | 0.1088 | 0.0854 | 0.0998 | 0.0987 | 0.0994 | 0.1013 | 0.2172 | 0.2155 | 0.2178 | 0.2187 |
| B1 stagewise | 0.1171 | 0.1004 | 0.1019 | 0.1015 | 0.1018 | 0.1024 | 0.2203 | 0.2190 | 0.2204 | 0.2213 |
| M4 Bayesian | 0.1487 | 0.1468 | 0.1629 | 0.1604 | 0.1627 | 0.1655 | 0.3394 | 0.3352 | 0.3401 | 0.3431 |
| D1 reliability | 0.1295 | 0.1234 | 0.1206 | 0.1192 | 0.1209 | 0.1219 | 0.2409 | 0.2385 | 0.2415 | 0.2427 |
| E1 Hedge | 0.1298 | 0.1236 | 0.1203 | 0.1187 | 0.1208 | 0.1211 | 0.2409 | 0.2383 | 0.2411 | 0.2427 |
| G1 GP pace | 0.1316 | 0.1257 | 0.1231 | 0.1207 | 0.1235 | 0.1248 | 0.2430 | 0.2390 | 0.2435 | 0.2456 |
| H1 HMM regime | 0.1319 | 0.1265 | 0.1240 | 0.1207 | 0.1246 | 0.1258 | 0.2490 | 0.2427 | 0.2508 | 0.2528 |
| PF1 particle | 0.1308 | 0.1252 | 0.1229 | 0.1206 | 0.1229 | 0.1249 | 0.2455 | 0.2420 | 0.2445 | 0.2490 |
| R1 Glicko-2 | 0.1304 | 0.1248 | 0.1222 | 0.1197 | 0.1225 | 0.1241 | 0.2455 | 0.2402 | 0.2468 | 0.2491 |
| S1 circuit EB | 0.1308 | 0.1252 | 0.1217 | 0.1194 | 0.1224 | 0.1230 | 0.2442 | 0.2398 | 0.2455 | 0.2468 |
| T1 Thurstone | 0.1161 | 0.1019 | 0.1049 | 0.1027 | 0.1040 | 0.1084 | 0.2241 | 0.2214 | 0.2241 | 0.2276 |
| V1 GARCH | 0.1308 | 0.1253 | 0.1215 | 0.1195 | 0.1219 | 0.1229 | 0.2444 | 0.2400 | 0.2449 | 0.2476 |
| B1 logistic | 0.1297 | 0.1234 | 0.1198 | 0.1183 | 0.1204 | 0.1209 | 0.2392 | 0.2368 | 0.2390 | 0.2411 |
| M1 strength | 0.1298 | 0.1233 | 0.1198 | 0.1177 | 0.1195 | 0.1217 | 0.2410 | 0.2368 | 0.2407 | 0.2447 |
| B2 LightGBM | 0.1281 | 0.1172 | 0.1268 | 0.1242 | 0.1271 | 0.1284 | 0.2694 | 0.2652 | 0.2692 | 0.2740 |
| POOL-linear B0+B1 | 0.1181 | 0.1055 | 0.1145 | 0.1136 | 0.1144 | 0.1152 | 0.2322 | 0.2304 | 0.2323 | 0.2333 |
| POOL-log B0+B1 | 0.1173 | 0.1047 | 0.1138 | 0.1129 | 0.1140 | 0.1146 | 0.2300 | 0.2283 | 0.2301 | 0.2311 |
| POOL-linear B0+M1 | 0.1180 | 0.1054 | 0.1141 | 0.1130 | 0.1143 | 0.1149 | 0.2327 | 0.2299 | 0.2326 | 0.2349 |
| POOL-log B0+M1 | 0.1172 | 0.1046 | 0.1136 | 0.1124 | 0.1138 | 0.1144 | 0.2306 | 0.2279 | 0.2308 | 0.2327 |
| P1 T1 on L1 stack | 0.1076 | 0.0827 | 0.1008 | 0.0991 | 0.1009 | 0.1025 | 0.2181 | 0.2162 | 0.2184 | 0.2205 |
| P2 L3 holdout 0.4 | 0.1067 | 0.0830 | 0.1005 | 0.0989 | 0.1004 | 0.1020 | 0.2179 | 0.2162 | 0.2175 | 0.2206 |
| P3 L3 tune 10k sims | 0.1065 | 0.0824 | 0.1004 | 0.0987 | 0.1004 | 0.1022 | 0.2176 | 0.2158 | 0.2174 | 0.2204 |
| Q1 P1 40k sims | 0.1070 | 0.0824 | 0.1005 | 0.0988 | 0.1003 | 0.1021 | 0.2181 | 0.2162 | 0.2184 | 0.2205 |
| Q2 P1 40k sims tune 10k | 0.1071 | 0.0819 | 0.1003 | 0.0986 | 0.1004 | 0.1020 | 0.2179 | 0.2161 | 0.2178 | 0.2206 |
| R1 mix P1+K1 | 0.1067 | 0.0839 | 0.0996 | 0.0982 | 0.0995 | 0.1008 | 0.2171 | 0.2152 | 0.2179 | 0.2185 |
| R2 mix P1 0.7+K1 | 0.1069 | 0.0834 | 0.0998 | 0.0983 | 0.0996 | 0.1012 | 0.2168 | 0.2149 | 0.2174 | 0.2187 |
| S1 mix P1+K1+F3 | 0.1068 | 0.0832 | 0.1001 | 0.0983 | 0.1000 | 0.1014 | 0.2169 | 0.2153 | 0.2169 | 0.2187 |
| S2 mix P1 0.5+K1+F3 | 0.1070 | 0.0831 | 0.1001 | 0.0983 | 0.1000 | 0.1015 | 0.2168 | 0.2151 | 0.2170 | 0.2188 |
| T1 mix P1 0.8+K1 | 0.1071 | 0.0832 | 0.1000 | 0.0984 | 0.0998 | 0.1015 | 0.2169 | 0.2149 | 0.2174 | 0.2190 |
| T2 mix L3 0.7+K1 | 0.1068 | 0.0835 | 0.0997 | 0.0983 | 0.0996 | 0.1010 | 0.2167 | 0.2147 | 0.2174 | 0.2184 |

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
| pre | F3 T1+ext | 1 | fail |
| pre | K1 stack M1ext+slot | 3 | PASS |
| pre | L3 T1 on K1 stack | 1 | PASS |
| pre | M1 stagewise | 5 | fail |
| pre | N2 T1 on N1 stack | 1 | PASS |
| pre | N3 T1+ext3 | 1 | fail |
| pre | N4 L3 fine noise | 1 | PASS |
| pre | N5 L3 podium tuned | 1 | PASS |
| pre | B1 stagewise | 5 | fail |
| pre | M4 Bayesian | 2 | fail |
| pre | D1 reliability | 1 | fail |
| pre | E1 Hedge | 1 | fail |
| pre | G1 GP pace | 3 | fail |
| pre | H1 HMM regime | 1 | fail |
| pre | PF1 particle | 1 | fail |
| pre | R1 Glicko-2 | 2 | fail |
| pre | S1 circuit EB | 2 | fail |
| pre | T1 Thurstone | 2 | fail |
| pre | V1 GARCH | 1 | fail |
| pre | B1 logistic | 1 | fail |
| pre | M1 strength | 2 | fail |
| pre | B2 LightGBM | 1 | fail |
| pre | N1 stack M1ext3+slot | 2 | PASS |
| pre | P1 T1 on L1 stack | 1 | PASS |
| pre | P2 L3 holdout 0.4 | 1 | PASS |
| pre | P3 L3 tune 10k sims | 1 | PASS |
| pre | Q1 P1 40k sims | 1 | PASS |
| pre | Q2 P1 40k sims tune 10k | 1 | PASS |
| pre | R1 mix P1+K1 | 2 | PASS |
| pre | R2 mix P1 0.7+K1 | 1 | PASS |
| pre | S1 mix P1+K1+F3 | 2 | PASS |
| pre | S2 mix P1 0.5+K1+F3 | 1 | PASS |
| pre | T1 mix P1 0.8+K1 | 2 | PASS |
| pre | T2 mix L3 0.7+K1 | 1 | PASS |
| practice | F3 T1+ext | 1 | PASS |
| practice | K1 stack M1ext+slot | 3 | PASS |
| practice | L3 T1 on K1 stack | 1 | PASS |
| practice | M1 stagewise | 4 | PASS |
| practice | N1 stack M1ext3+slot | 2 | PASS |
| practice | N2 T1 on N1 stack | 1 | PASS |
| practice | N3 T1+ext3 | 1 | PASS |
| practice | N4 L3 fine noise | 1 | PASS |
| practice | N5 L3 podium tuned | 1 | PASS |
| practice | B1 stagewise | 4 | PASS |
| practice | M4 Bayesian | 2 | PASS |
| practice | D1 reliability | 1 | PASS |
| practice | E1 Hedge | 1 | PASS |
| practice | G1 GP pace | 3 | PASS |
| practice | H1 HMM regime | 1 | PASS |
| practice | PF1 particle | 1 | PASS |
| practice | R1 Glicko-2 | 2 | PASS |
| practice | S1 circuit EB | 2 | PASS |
| practice | T1 Thurstone | 2 | PASS |
| practice | V1 GARCH | 1 | PASS |
| practice | B1 logistic | 1 | PASS |
| practice | M1 strength | 2 | PASS |
| practice | B2 LightGBM | 1 | PASS |
| practice | P1 T1 on L1 stack | 1 | PASS |
| practice | P2 L3 holdout 0.4 | 1 | PASS |
| practice | P3 L3 tune 10k sims | 1 | PASS |
| practice | Q1 P1 40k sims | 1 | PASS |
| practice | Q2 P1 40k sims tune 10k | 1 | PASS |
| practice | R1 mix P1+K1 | 2 | PASS |
| practice | R2 mix P1 0.7+K1 | 1 | PASS |
| practice | S1 mix P1+K1+F3 | 2 | PASS |
| practice | S2 mix P1 0.5+K1+F3 | 1 | PASS |
| practice | T1 mix P1 0.8+K1 | 2 | PASS |
| practice | T2 mix L3 0.7+K1 | 1 | PASS |
| quali | POOL-linear B0+B1 | 12 | fail |
| quali | POOL-log B0+B1 | 12 | fail |
| quali | POOL-linear B0+M1 | 12 | fail |
| quali | POOL-log B0+M1 | 12 | fail |
| quali | F3 T1+ext | 1 | fail |
| quali | K1 stack M1ext+slot | 3 | fail |
| quali | L3 T1 on K1 stack | 1 | fail |
| quali | M1 stagewise | 4 | fail |
| quali | N1 stack M1ext3+slot | 2 | fail |
| quali | N2 T1 on N1 stack | 1 | fail |
| quali | N3 T1+ext3 | 1 | fail |
| quali | N4 L3 fine noise | 1 | fail |
| quali | N5 L3 podium tuned | 1 | fail |
| quali | B1 stagewise | 4 | fail |
| quali | M4 Bayesian | 2 | fail |
| quali | D1 reliability | 1 | fail |
| quali | E1 Hedge | 1 | fail |
| quali | G1 GP pace | 3 | fail |
| quali | H1 HMM regime | 1 | fail |
| quali | PF1 particle | 1 | fail |
| quali | R1 Glicko-2 | 2 | fail |
| quali | S1 circuit EB | 2 | fail |
| quali | T1 Thurstone | 2 | fail |
| quali | V1 GARCH | 1 | fail |
| quali | B1 logistic | 1 | fail |
| quali | M1 strength | 2 | fail |
| quali | B2 LightGBM | 1 | fail |
| quali | P1 T1 on L1 stack | 1 | fail |
| quali | P2 L3 holdout 0.4 | 1 | fail |
| quali | P3 L3 tune 10k sims | 1 | fail |
| quali | Q1 P1 40k sims | 1 | fail |
| quali | Q2 P1 40k sims tune 10k | 1 | fail |
| quali | R1 mix P1+K1 | 2 | fail |
| quali | R2 mix P1 0.7+K1 | 1 | fail |
| quali | S1 mix P1+K1+F3 | 2 | fail |
| quali | S2 mix P1 0.5+K1+F3 | 1 | fail |
| quali | T1 mix P1 0.8+K1 | 2 | fail |
| quali | T2 mix L3 0.7+K1 | 1 | fail |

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

### Gate: L3 T1 on K1 stack vs B0 grid slot (pre)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0192 [-0.0324, -0.0058] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0299 [-0.0477, -0.0103] over 24 races |
| win LL: deflated p < 0.05 | context | pass | per-race score +0.553 over 24 races; the best of 1 useless tries would reach about +0.000 by luck; deflated p = 0.007 (required once >= 10 trials; now 1) |
| win LL: CPCV median path better | required | pass | median 0.1140 vs 0.1355; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -2.71, one-sided p = 0.006 (two-sided 0.013), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0192 [-0.0320, -0.0075] |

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

### Gate: N2 T1 on N1 stack vs B0 grid slot (pre)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0184 [-0.0324, -0.0040] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0278 [-0.0455, -0.0084] over 24 races |
| win LL: deflated p < 0.05 | context | pass | per-race score +0.498 over 24 races; the best of 1 useless tries would reach about +0.000 by luck; deflated p = 0.015 (required once >= 10 trials; now 1) |
| win LL: CPCV median path better | required | pass | median 0.1141 vs 0.1355; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -2.44, one-sided p = 0.011 (two-sided 0.023), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0184 [-0.0315, -0.0062] |

**Decision:** N2 T1 on N1 stack PASSES the gate against B0 grid slot at 'pre': every required check passed.

### Gate: N3 T1+ext3 vs B0 grid slot (pre)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | fail | -0.0104 [-0.0247, +0.0043] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | -0.0144 [-0.0332, +0.0061] over 24 races |
| win LL: deflated p < 0.05 | context | fail | per-race score +0.280 over 24 races; the best of 1 useless tries would reach about +0.000 by luck; deflated p = 0.096 (required once >= 10 trials; now 1) |
| win LL: CPCV median path better | required | pass | median 0.1162 vs 0.1355; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | fail | statistic -1.37, one-sided p = 0.092 (two-sided 0.184), 24 races |
| win LL: block bootstrap (3 races) | context | fail | -0.0104 [-0.0243, +0.0034] |

**Decision:** N3 T1+ext3 does NOT pass the gate against B0 grid slot at 'pre' (failed: win LL: 95% CI on 2025 entirely below 0; podium LL: 95% CI on 2025 entirely below 0). Keep the incumbent; move the candidate to lab/.

### Gate: N4 L3 fine noise vs B0 grid slot (pre)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0158 [-0.0286, -0.0028] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0253 [-0.0414, -0.0084] over 24 races |
| win LL: deflated p < 0.05 | context | pass | per-race score +0.473 over 24 races; the best of 1 useless tries would reach about +0.000 by luck; deflated p = 0.017 (required once >= 10 trials; now 1) |
| win LL: CPCV median path better | required | pass | median 0.1141 vs 0.1355; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -2.32, one-sided p = 0.015 (two-sided 0.030), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0158 [-0.0278, -0.0050] |

**Decision:** N4 L3 fine noise PASSES the gate against B0 grid slot at 'pre': every required check passed.

### Gate: N5 L3 podium tuned vs B0 grid slot (pre)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0161 [-0.0286, -0.0033] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0257 [-0.0417, -0.0089] over 24 races |
| win LL: deflated p < 0.05 | context | pass | per-race score +0.492 over 24 races; the best of 1 useless tries would reach about +0.000 by luck; deflated p = 0.015 (required once >= 10 trials; now 1) |
| win LL: CPCV median path better | required | pass | median 0.1137 vs 0.1355; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -2.41, one-sided p = 0.012 (two-sided 0.024), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0161 [-0.0279, -0.0059] |

**Decision:** N5 L3 podium tuned PASSES the gate against B0 grid slot at 'pre': every required check passed.

### Gate: B1 stagewise vs B0 grid slot (pre)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | fail | -0.0063 [-0.0204, +0.0084] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | -0.0160 [-0.0317, +0.0005] over 24 races |
| win LL: deflated p < 0.05 | context | fail | per-race score +0.171 over 24 races; the best of 5 useless tries would reach about +0.249 by luck; deflated p = 0.643 (required once >= 10 trials; now 5) |
| win LL: CPCV median path better | required | pass | median 0.1166 vs 0.1355; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | fail | statistic -0.84, one-sided p = 0.206 (two-sided 0.412), 24 races |
| win LL: block bootstrap (3 races) | context | fail | -0.0063 [-0.0188, +0.0080] |

**Decision:** B1 stagewise does NOT pass the gate against B0 grid slot at 'pre' (failed: win LL: 95% CI on 2025 entirely below 0; podium LL: 95% CI on 2025 entirely below 0). Keep the incumbent; move the candidate to lab/.

### Gate: M4 Bayesian vs B0 grid slot (pre)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0096 [-0.0046, +0.0245] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0268 [+0.0031, +0.0484] over 24 races |
| win LL: deflated p < 0.05 | context | fail | per-race score -0.254 over 24 races; the best of 2 useless tries would reach about +0.108 by luck; deflated p = 0.968 (required once >= 10 trials; now 2) |
| win LL: CPCV median path better | required | fail | median 0.1687 vs 0.1355; better on 0 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | fail | statistic +1.24, one-sided p = 0.887 (two-sided 0.226), 24 races |
| win LL: block bootstrap (3 races) | context | fail | +0.0096 [-0.0058, +0.0266] |

**Decision:** M4 Bayesian does NOT pass the gate against B0 grid slot at 'pre' (failed: win LL: 95% CI on 2025 entirely below 0; podium LL: 95% CI on 2025 entirely below 0; win LL: CPCV median path better). Keep the incumbent; move the candidate to lab/.

### Gate: D1 reliability vs B0 grid slot (pre)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0017 [-0.0093, +0.0130] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0027 [-0.0100, +0.0148] over 24 races |
| win LL: deflated p < 0.05 | context | fail | per-race score -0.059 over 24 races; the best of 1 useless tries would reach about +0.000 by luck; deflated p = 0.612 (required once >= 10 trials; now 1) |
| win LL: CPCV median path better | required | pass | median 0.1303 vs 0.1355; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | fail | statistic +0.29, one-sided p = 0.613 (two-sided 0.773), 24 races |
| win LL: block bootstrap (3 races) | context | fail | +0.0017 [-0.0083, +0.0117] |

**Decision:** D1 reliability does NOT pass the gate against B0 grid slot at 'pre' (failed: win LL: 95% CI on 2025 entirely below 0; podium LL: 95% CI on 2025 entirely below 0). Keep the incumbent; move the candidate to lab/.

### Gate: E1 Hedge vs B0 grid slot (pre)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0022 [-0.0087, +0.0133] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0039 [-0.0093, +0.0165] over 24 races |
| win LL: deflated p < 0.05 | context | fail | per-race score -0.077 over 24 races; the best of 1 useless tries would reach about +0.000 by luck; deflated p = 0.643 (required once >= 10 trials; now 1) |
| win LL: CPCV median path better | required | pass | median 0.1301 vs 0.1355; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | fail | statistic +0.38, one-sided p = 0.645 (two-sided 0.711), 24 races |
| win LL: block bootstrap (3 races) | context | fail | +0.0022 [-0.0077, +0.0119] |

**Decision:** E1 Hedge does NOT pass the gate against B0 grid slot at 'pre' (failed: win LL: 95% CI on 2025 entirely below 0; podium LL: 95% CI on 2025 entirely below 0). Keep the incumbent; move the candidate to lab/.

### Gate: G1 GP pace vs B0 grid slot (pre)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0054 [-0.0050, +0.0161] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0087 [-0.0061, +0.0226] over 24 races |
| win LL: deflated p < 0.05 | context | fail | per-race score -0.198 over 24 races; the best of 3 useless tries would reach about +0.178 by luck; deflated p = 0.966 (required once >= 10 trials; now 3) |
| win LL: CPCV median path better | required | pass | median 0.1347 vs 0.1355; better on 5 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | fail | statistic +0.97, one-sided p = 0.828 (two-sided 0.343), 24 races |
| win LL: block bootstrap (3 races) | context | fail | +0.0054 [-0.0043, +0.0151] |

**Decision:** G1 GP pace does NOT pass the gate against B0 grid slot at 'pre' (failed: win LL: 95% CI on 2025 entirely below 0; podium LL: 95% CI on 2025 entirely below 0). Keep the incumbent; move the candidate to lab/.

### Gate: H1 HMM regime vs B0 grid slot (pre)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0055 [-0.0041, +0.0155] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0122 [-0.0048, +0.0281] over 24 races |
| win LL: deflated p < 0.05 | context | fail | per-race score -0.217 over 24 races; the best of 1 useless tries would reach about +0.000 by luck; deflated p = 0.854 (required once >= 10 trials; now 1) |
| win LL: CPCV median path better | required | pass | median 0.1353 vs 0.1355; better on 4 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | fail | statistic +1.06, one-sided p = 0.850 (two-sided 0.300), 24 races |
| win LL: block bootstrap (3 races) | context | fail | +0.0055 [-0.0042, +0.0144] |

**Decision:** H1 HMM regime does NOT pass the gate against B0 grid slot at 'pre' (failed: win LL: 95% CI on 2025 entirely below 0; podium LL: 95% CI on 2025 entirely below 0). Keep the incumbent; move the candidate to lab/.

### Gate: PF1 particle vs B0 grid slot (pre)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0038 [-0.0071, +0.0149] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0077 [-0.0080, +0.0224] over 24 races |
| win LL: deflated p < 0.05 | context | fail | per-race score -0.134 over 24 races; the best of 1 useless tries would reach about +0.000 by luck; deflated p = 0.743 (required once >= 10 trials; now 1) |
| win LL: CPCV median path better | required | fail | median 0.1355 vs 0.1355; better on 4 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | fail | statistic +0.66, one-sided p = 0.742 (two-sided 0.517), 24 races |
| win LL: block bootstrap (3 races) | context | fail | +0.0038 [-0.0067, +0.0139] |

**Decision:** PF1 particle does NOT pass the gate against B0 grid slot at 'pre' (failed: win LL: 95% CI on 2025 entirely below 0; podium LL: 95% CI on 2025 entirely below 0; win LL: CPCV median path better). Keep the incumbent; move the candidate to lab/.

### Gate: R1 Glicko-2 vs B0 grid slot (pre)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0023 [-0.0098, +0.0148] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0013 [-0.0145, +0.0161] over 24 races |
| win LL: deflated p < 0.05 | context | fail | per-race score -0.073 over 24 races; the best of 2 useless tries would reach about +0.108 by luck; deflated p = 0.810 (required once >= 10 trials; now 2) |
| win LL: CPCV median path better | required | pass | median 0.1346 vs 0.1355; better on 5 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | fail | statistic +0.36, one-sided p = 0.638 (two-sided 0.723), 24 races |
| win LL: block bootstrap (3 races) | context | fail | +0.0023 [-0.0103, +0.0148] |

**Decision:** R1 Glicko-2 does NOT pass the gate against B0 grid slot at 'pre' (failed: win LL: 95% CI on 2025 entirely below 0; podium LL: 95% CI on 2025 entirely below 0). Keep the incumbent; move the candidate to lab/.

### Gate: S1 circuit EB vs B0 grid slot (pre)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0036 [-0.0077, +0.0152] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0060 [-0.0091, +0.0201] over 24 races |
| win LL: deflated p < 0.05 | context | fail | per-race score -0.122 over 24 races; the best of 2 useless tries would reach about +0.108 by luck; deflated p = 0.867 (required once >= 10 trials; now 2) |
| win LL: CPCV median path better | required | pass | median 0.1329 vs 0.1355; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | fail | statistic +0.60, one-sided p = 0.721 (two-sided 0.557), 24 races |
| win LL: block bootstrap (3 races) | context | fail | +0.0036 [-0.0074, +0.0143] |

**Decision:** S1 circuit EB does NOT pass the gate against B0 grid slot at 'pre' (failed: win LL: 95% CI on 2025 entirely below 0; podium LL: 95% CI on 2025 entirely below 0). Keep the incumbent; move the candidate to lab/.

### Gate: T1 Thurstone vs B0 grid slot (pre)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | fail | -0.0039 [-0.0159, +0.0090] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | -0.0047 [-0.0205, +0.0117] over 24 races |
| win LL: deflated p < 0.05 | context | fail | per-race score +0.121 over 24 races; the best of 2 useless tries would reach about +0.108 by luck; deflated p = 0.476 (required once >= 10 trials; now 2) |
| win LL: CPCV median path better | required | pass | median 0.1195 vs 0.1355; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | fail | statistic -0.59, one-sided p = 0.279 (two-sided 0.558), 24 races |
| win LL: block bootstrap (3 races) | context | fail | -0.0039 [-0.0156, +0.0093] |

**Decision:** T1 Thurstone does NOT pass the gate against B0 grid slot at 'pre' (failed: win LL: 95% CI on 2025 entirely below 0; podium LL: 95% CI on 2025 entirely below 0). Keep the incumbent; move the candidate to lab/.

### Gate: V1 GARCH vs B0 grid slot (pre)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0030 [-0.0090, +0.0153] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0054 [-0.0092, +0.0191] over 24 races |
| win LL: deflated p < 0.05 | context | fail | per-race score -0.095 over 24 races; the best of 1 useless tries would reach about +0.000 by luck; deflated p = 0.677 (required once >= 10 trials; now 1) |
| win LL: CPCV median path better | required | pass | median 0.1326 vs 0.1355; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | fail | statistic +0.47, one-sided p = 0.677 (two-sided 0.646), 24 races |
| win LL: block bootstrap (3 races) | context | fail | +0.0030 [-0.0084, +0.0141] |

**Decision:** V1 GARCH does NOT pass the gate against B0 grid slot at 'pre' (failed: win LL: 95% CI on 2025 entirely below 0; podium LL: 95% CI on 2025 entirely below 0). Keep the incumbent; move the candidate to lab/.

### Gate: B1 logistic vs B0 grid slot (pre)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0021 [-0.0088, +0.0132] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0038 [-0.0094, +0.0164] over 24 races |
| win LL: deflated p < 0.05 | context | fail | per-race score -0.076 over 24 races; the best of 1 useless tries would reach about +0.000 by luck; deflated p = 0.641 (required once >= 10 trials; now 1) |
| win LL: CPCV median path better | required | pass | median 0.1292 vs 0.1355; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | fail | statistic +0.37, one-sided p = 0.643 (two-sided 0.714), 24 races |
| win LL: block bootstrap (3 races) | context | fail | +0.0021 [-0.0077, +0.0118] |

**Decision:** B1 logistic does NOT pass the gate against B0 grid slot at 'pre' (failed: win LL: 95% CI on 2025 entirely below 0; podium LL: 95% CI on 2025 entirely below 0). Keep the incumbent; move the candidate to lab/.

### Gate: M1 strength vs B0 grid slot (pre)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0016 [-0.0109, +0.0146] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0034 [-0.0131, +0.0182] over 24 races |
| win LL: deflated p < 0.05 | context | fail | per-race score -0.049 over 24 races; the best of 2 useless tries would reach about +0.108 by luck; deflated p = 0.777 (required once >= 10 trials; now 2) |
| win LL: CPCV median path better | required | pass | median 0.1294 vs 0.1355; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | fail | statistic +0.24, one-sided p = 0.593 (two-sided 0.814), 24 races |
| win LL: block bootstrap (3 races) | context | fail | +0.0016 [-0.0095, +0.0124] |

**Decision:** M1 strength does NOT pass the gate against B0 grid slot at 'pre' (failed: win LL: 95% CI on 2025 entirely below 0; podium LL: 95% CI on 2025 entirely below 0). Keep the incumbent; move the candidate to lab/.

### Gate: B2 LightGBM vs B0 grid slot (pre)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0076 [-0.0061, +0.0215] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0333 [+0.0123, +0.0552] over 24 races |
| win LL: deflated p < 0.05 | context | fail | per-race score -0.215 over 24 races; the best of 1 useless tries would reach about +0.000 by luck; deflated p = 0.854 (required once >= 10 trials; now 1) |
| win LL: CPCV median path better | required | fail | median 0.1499 vs 0.1355; better on 0 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | fail | statistic +1.05, one-sided p = 0.848 (two-sided 0.304), 24 races |
| win LL: block bootstrap (3 races) | context | fail | +0.0076 [-0.0057, +0.0214] |

**Decision:** B2 LightGBM does NOT pass the gate against B0 grid slot at 'pre' (failed: win LL: 95% CI on 2025 entirely below 0; podium LL: 95% CI on 2025 entirely below 0; win LL: CPCV median path better). Keep the incumbent; move the candidate to lab/.

### Gate: N1 stack M1ext3+slot vs B0 grid slot (pre)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0156 [-0.0290, -0.0019] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0232 [-0.0395, -0.0071] over 24 races |
| win LL: deflated p < 0.05 | context | fail | per-race score +0.441 over 24 races; the best of 2 useless tries would reach about +0.108 by luck; deflated p = 0.071 (required once >= 10 trials; now 2) |
| win LL: CPCV median path better | required | pass | median 0.1141 vs 0.1355; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -2.16, one-sided p = 0.021 (two-sided 0.041), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0156 [-0.0284, -0.0039] |

**Decision:** N1 stack M1ext3+slot PASSES the gate against B0 grid slot at 'pre': every required check passed.

### Gate: P1 T1 on L1 stack vs B0 grid slot (pre)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0193 [-0.0325, -0.0059] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0299 [-0.0476, -0.0102] over 24 races |
| win LL: deflated p < 0.05 | context | pass | per-race score +0.556 over 24 races; the best of 1 useless tries would reach about +0.000 by luck; deflated p = 0.007 (required once >= 10 trials; now 1) |
| win LL: CPCV median path better | required | pass | median 0.1141 vs 0.1355; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -2.73, one-sided p = 0.006 (two-sided 0.012), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0193 [-0.0320, -0.0076] |

**Decision:** P1 T1 on L1 stack PASSES the gate against B0 grid slot at 'pre': every required check passed.

### Gate: P2 L3 holdout 0.4 vs B0 grid slot (pre)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0165 [-0.0304, -0.0024] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0208 [-0.0404, -0.0007] over 24 races |
| win LL: deflated p < 0.05 | context | pass | per-race score +0.458 over 24 races; the best of 1 useless tries would reach about +0.000 by luck; deflated p = 0.020 (required once >= 10 trials; now 1) |
| win LL: CPCV median path better | required | pass | median 0.1153 vs 0.1355; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -2.24, one-sided p = 0.017 (two-sided 0.035), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0165 [-0.0310, -0.0038] |

**Decision:** P2 L3 holdout 0.4 PASSES the gate against B0 grid slot at 'pre': every required check passed.

### Gate: P3 L3 tune 10k sims vs B0 grid slot (pre)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0188 [-0.0321, -0.0053] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0297 [-0.0475, -0.0100] over 24 races |
| win LL: deflated p < 0.05 | context | pass | per-race score +0.540 over 24 races; the best of 1 useless tries would reach about +0.000 by luck; deflated p = 0.008 (required once >= 10 trials; now 1) |
| win LL: CPCV median path better | required | pass | median 0.1140 vs 0.1355; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -2.65, one-sided p = 0.007 (two-sided 0.014), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0188 [-0.0316, -0.0072] |

**Decision:** P3 L3 tune 10k sims PASSES the gate against B0 grid slot at 'pre': every required check passed.

### Gate: Q1 P1 40k sims vs B0 grid slot (pre)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0194 [-0.0325, -0.0060] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0295 [-0.0472, -0.0097] over 24 races |
| win LL: deflated p < 0.05 | context | pass | per-race score +0.559 over 24 races; the best of 1 useless tries would reach about +0.000 by luck; deflated p = 0.007 (required once >= 10 trials; now 1) |
| win LL: CPCV median path better | required | pass | median 0.1140 vs 0.1355; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -2.74, one-sided p = 0.006 (two-sided 0.012), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0194 [-0.0321, -0.0078] |

**Decision:** Q1 P1 40k sims PASSES the gate against B0 grid slot at 'pre': every required check passed.

### Gate: Q2 P1 40k sims tune 10k vs B0 grid slot (pre)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0189 [-0.0321, -0.0053] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0292 [-0.0468, -0.0095] over 24 races |
| win LL: deflated p < 0.05 | context | pass | per-race score +0.542 over 24 races; the best of 1 useless tries would reach about +0.000 by luck; deflated p = 0.008 (required once >= 10 trials; now 1) |
| win LL: CPCV median path better | required | pass | median 0.1143 vs 0.1355; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -2.66, one-sided p = 0.007 (two-sided 0.014), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0189 [-0.0316, -0.0073] |

**Decision:** Q2 P1 40k sims tune 10k PASSES the gate against B0 grid slot at 'pre': every required check passed.

### Gate: R1 mix P1+K1 vs B0 grid slot (pre)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0181 [-0.0311, -0.0049] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0287 [-0.0449, -0.0118] over 24 races |
| win LL: deflated p < 0.05 | context | pass | per-race score +0.531 over 24 races; the best of 2 useless tries would reach about +0.108 by luck; deflated p = 0.031 (required once >= 10 trials; now 2) |
| win LL: CPCV median path better | required | pass | median 0.1132 vs 0.1355; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -2.60, one-sided p = 0.008 (two-sided 0.016), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0181 [-0.0309, -0.0065] |

**Decision:** R1 mix P1+K1 PASSES the gate against B0 grid slot at 'pre': every required check passed.

### Gate: R2 mix P1 0.7+K1 vs B0 grid slot (pre)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0186 [-0.0317, -0.0054] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0296 [-0.0460, -0.0120] over 24 races |
| win LL: deflated p < 0.05 | context | pass | per-race score +0.542 over 24 races; the best of 1 useless tries would reach about +0.000 by luck; deflated p = 0.008 (required once >= 10 trials; now 1) |
| win LL: CPCV median path better | required | pass | median 0.1135 vs 0.1355; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -2.66, one-sided p = 0.007 (two-sided 0.014), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0186 [-0.0314, -0.0069] |

**Decision:** R2 mix P1 0.7+K1 PASSES the gate against B0 grid slot at 'pre': every required check passed.

### Gate: S1 mix P1+K1+F3 vs B0 grid slot (pre)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0164 [-0.0290, -0.0037] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0256 [-0.0415, -0.0085] over 24 races |
| win LL: deflated p < 0.05 | context | pass | per-race score +0.499 over 24 races; the best of 2 useless tries would reach about +0.108 by luck; deflated p = 0.039 (required once >= 10 trials; now 2) |
| win LL: CPCV median path better | required | pass | median 0.1136 vs 0.1355; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -2.44, one-sided p = 0.011 (two-sided 0.023), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0164 [-0.0292, -0.0047] |

**Decision:** S1 mix P1+K1+F3 PASSES the gate against B0 grid slot at 'pre': every required check passed.

### Gate: S2 mix P1 0.5+K1+F3 vs B0 grid slot (pre)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0172 [-0.0299, -0.0043] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0270 [-0.0433, -0.0094] over 24 races |
| win LL: deflated p < 0.05 | context | pass | per-race score +0.517 over 24 races; the best of 1 useless tries would reach about +0.000 by luck; deflated p = 0.010 (required once >= 10 trials; now 1) |
| win LL: CPCV median path better | required | pass | median 0.1137 vs 0.1355; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -2.53, one-sided p = 0.009 (two-sided 0.019), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0172 [-0.0298, -0.0055] |

**Decision:** S2 mix P1 0.5+K1+F3 PASSES the gate against B0 grid slot at 'pre': every required check passed.

### Gate: T1 mix P1 0.8+K1 vs B0 grid slot (pre)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0188 [-0.0319, -0.0055] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0298 [-0.0466, -0.0117] over 24 races |
| win LL: deflated p < 0.05 | context | pass | per-race score +0.546 over 24 races; the best of 2 useless tries would reach about +0.108 by luck; deflated p = 0.027 (required once >= 10 trials; now 2) |
| win LL: CPCV median path better | required | pass | median 0.1136 vs 0.1355; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -2.68, one-sided p = 0.007 (two-sided 0.013), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0188 [-0.0316, -0.0072] |

**Decision:** T1 mix P1 0.8+K1 PASSES the gate against B0 grid slot at 'pre': every required check passed.

### Gate: T2 mix L3 0.7+K1 vs B0 grid slot (pre)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0186 [-0.0316, -0.0052] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0296 [-0.0461, -0.0120] over 24 races |
| win LL: deflated p < 0.05 | context | pass | per-race score +0.539 over 24 races; the best of 1 useless tries would reach about +0.000 by luck; deflated p = 0.009 (required once >= 10 trials; now 1) |
| win LL: CPCV median path better | required | pass | median 0.1135 vs 0.1355; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -2.64, one-sided p = 0.007 (two-sided 0.015), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0186 [-0.0313, -0.0069] |

**Decision:** T2 mix L3 0.7+K1 PASSES the gate against B0 grid slot at 'pre': every required check passed.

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

### Gate: K1 stack M1ext+slot vs B0 grid slot (practice)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0835 [-0.1084, -0.0577] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | pass | -0.1724 [-0.2131, -0.1314] over 24 races |
| win LL: deflated p < 0.05 | context | pass | per-race score +1.279 over 24 races; the best of 3 useless tries would reach about +0.178 by luck; deflated p = 0.000 (required once >= 10 trials; now 3) |
| win LL: CPCV median path better | required | pass | median 0.1139 vs 0.1775; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -6.27, one-sided p = 0.000 (two-sided 0.000), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0835 [-0.1061, -0.0605] |

**Decision:** K1 stack M1ext+slot PASSES the gate against B0 grid slot at 'practice': every required check passed.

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
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0792 [-0.1060, -0.0515] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | pass | -0.1703 [-0.2132, -0.1274] over 24 races |
| win LL: deflated p < 0.05 | context | pass | per-race score +1.117 over 24 races; the best of 4 useless tries would reach about +0.219 by luck; deflated p = 0.001 (required once >= 10 trials; now 4) |
| win LL: CPCV median path better | required | pass | median 0.1155 vs 0.1775; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -5.47, one-sided p = 0.000 (two-sided 0.000), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0792 [-0.1024, -0.0555] |

**Decision:** M1 stagewise PASSES the gate against B0 grid slot at 'practice': every required check passed.

### Gate: N1 stack M1ext3+slot vs B0 grid slot (practice)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0824 [-0.1074, -0.0563] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | pass | -0.1701 [-0.2105, -0.1300] over 24 races |
| win LL: deflated p < 0.05 | context | pass | per-race score +1.247 over 24 races; the best of 2 useless tries would reach about +0.108 by luck; deflated p = 0.000 (required once >= 10 trials; now 2) |
| win LL: CPCV median path better | required | pass | median 0.1146 vs 0.1775; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -6.11, one-sided p = 0.000 (two-sided 0.000), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0824 [-0.1047, -0.0597] |

**Decision:** N1 stack M1ext3+slot PASSES the gate against B0 grid slot at 'practice': every required check passed.

### Gate: N2 T1 on N1 stack vs B0 grid slot (practice)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0850 [-0.1108, -0.0581] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | pass | -0.1751 [-0.2203, -0.1288] over 24 races |
| win LL: deflated p < 0.05 | context | pass | per-race score +1.249 over 24 races; the best of 1 useless tries would reach about +0.000 by luck; deflated p = 0.000 (required once >= 10 trials; now 1) |
| win LL: CPCV median path better | required | pass | median 0.1150 vs 0.1775; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -6.12, one-sided p = 0.000 (two-sided 0.000), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0850 [-0.1079, -0.0616] |

**Decision:** N2 T1 on N1 stack PASSES the gate against B0 grid slot at 'practice': every required check passed.

### Gate: N3 T1+ext3 vs B0 grid slot (practice)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0796 [-0.1044, -0.0527] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | pass | -0.1609 [-0.2100, -0.1107] over 24 races |
| win LL: deflated p < 0.05 | context | pass | per-race score +1.201 over 24 races; the best of 1 useless tries would reach about +0.000 by luck; deflated p = 0.000 (required once >= 10 trials; now 1) |
| win LL: CPCV median path better | required | pass | median 0.1160 vs 0.1775; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -5.88, one-sided p = 0.000 (two-sided 0.000), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0796 [-0.1017, -0.0557] |

**Decision:** N3 T1+ext3 PASSES the gate against B0 grid slot at 'practice': every required check passed.

### Gate: N4 L3 fine noise vs B0 grid slot (practice)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0828 [-0.1066, -0.0578] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | pass | -0.1735 [-0.2155, -0.1309] over 24 races |
| win LL: deflated p < 0.05 | context | pass | per-race score +1.312 over 24 races; the best of 1 useless tries would reach about +0.000 by luck; deflated p = 0.000 (required once >= 10 trials; now 1) |
| win LL: CPCV median path better | required | pass | median 0.1143 vs 0.1775; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -6.43, one-sided p = 0.000 (two-sided 0.000), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0828 [-0.1046, -0.0603] |

**Decision:** N4 L3 fine noise PASSES the gate against B0 grid slot at 'practice': every required check passed.

### Gate: N5 L3 podium tuned vs B0 grid slot (practice)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0826 [-0.1065, -0.0576] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | pass | -0.1728 [-0.2162, -0.1285] over 24 races |
| win LL: deflated p < 0.05 | context | pass | per-race score +1.308 over 24 races; the best of 1 useless tries would reach about +0.000 by luck; deflated p = 0.000 (required once >= 10 trials; now 1) |
| win LL: CPCV median path better | required | pass | median 0.1141 vs 0.1775; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -6.41, one-sided p = 0.000 (two-sided 0.000), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0826 [-0.1044, -0.0602] |

**Decision:** N5 L3 podium tuned PASSES the gate against B0 grid slot at 'practice': every required check passed.

### Gate: B1 stagewise vs B0 grid slot (practice)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0731 [-0.1049, -0.0393] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | pass | -0.1634 [-0.2121, -0.1146] over 24 races |
| win LL: deflated p < 0.05 | context | pass | per-race score +0.863 over 24 races; the best of 4 useless tries would reach about +0.219 by luck; deflated p = 0.012 (required once >= 10 trials; now 4) |
| win LL: CPCV median path better | required | pass | median 0.1165 vs 0.1775; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -4.23, one-sided p = 0.000 (two-sided 0.000), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0731 [-0.1002, -0.0450] |

**Decision:** B1 stagewise PASSES the gate against B0 grid slot at 'practice': every required check passed.

### Gate: M4 Bayesian vs B0 grid slot (practice)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0567 [-0.0772, -0.0353] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | pass | -0.1204 [-0.1583, -0.0832] over 24 races |
| win LL: deflated p < 0.05 | context | pass | per-race score +1.039 over 24 races; the best of 2 useless tries would reach about +0.108 by luck; deflated p = 0.001 (required once >= 10 trials; now 2) |
| win LL: CPCV median path better | required | pass | median 0.1687 vs 0.1775; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -5.09, one-sided p = 0.000 (two-sided 0.000), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0567 [-0.0737, -0.0411] |

**Decision:** M4 Bayesian PASSES the gate against B0 grid slot at 'practice': every required check passed.

### Gate: D1 reliability vs B0 grid slot (practice)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0650 [-0.0889, -0.0396] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | pass | -0.1448 [-0.1869, -0.1044] over 24 races |
| win LL: deflated p < 0.05 | context | pass | per-race score +1.026 over 24 races; the best of 1 useless tries would reach about +0.000 by luck; deflated p = 0.000 (required once >= 10 trials; now 1) |
| win LL: CPCV median path better | required | pass | median 0.1302 vs 0.1775; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -5.03, one-sided p = 0.000 (two-sided 0.000), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0650 [-0.0855, -0.0442] |

**Decision:** D1 reliability PASSES the gate against B0 grid slot at 'practice': every required check passed.

### Gate: E1 Hedge vs B0 grid slot (practice)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0645 [-0.0888, -0.0389] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | pass | -0.1435 [-0.1860, -0.1030] over 24 races |
| win LL: deflated p < 0.05 | context | pass | per-race score +1.009 over 24 races; the best of 1 useless tries would reach about +0.000 by luck; deflated p = 0.000 (required once >= 10 trials; now 1) |
| win LL: CPCV median path better | required | pass | median 0.1300 vs 0.1775; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -4.94, one-sided p = 0.000 (two-sided 0.000), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0645 [-0.0851, -0.0437] |

**Decision:** E1 Hedge PASSES the gate against B0 grid slot at 'practice': every required check passed.

### Gate: G1 GP pace vs B0 grid slot (practice)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0612 [-0.0848, -0.0362] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | pass | -0.1385 [-0.1803, -0.0982] over 24 races |
| win LL: deflated p < 0.05 | context | pass | per-race score +0.983 over 24 races; the best of 3 useless tries would reach about +0.178 by luck; deflated p = 0.003 (required once >= 10 trials; now 3) |
| win LL: CPCV median path better | required | pass | median 0.1348 vs 0.1775; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -4.81, one-sided p = 0.000 (two-sided 0.000), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0612 [-0.0807, -0.0415] |

**Decision:** G1 GP pace PASSES the gate against B0 grid slot at 'practice': every required check passed.

### Gate: H1 HMM regime vs B0 grid slot (practice)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0611 [-0.0849, -0.0358] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | pass | -0.1353 [-0.1755, -0.0955] over 24 races |
| win LL: deflated p < 0.05 | context | pass | per-race score +0.960 over 24 races; the best of 1 useless tries would reach about +0.000 by luck; deflated p = 0.000 (required once >= 10 trials; now 1) |
| win LL: CPCV median path better | required | pass | median 0.1351 vs 0.1775; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -4.70, one-sided p = 0.000 (two-sided 0.000), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0611 [-0.0813, -0.0414] |

**Decision:** H1 HMM regime PASSES the gate against B0 grid slot at 'practice': every required check passed.

### Gate: PF1 particle vs B0 grid slot (practice)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0628 [-0.0860, -0.0381] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | pass | -0.1397 [-0.1802, -0.1001] over 24 races |
| win LL: deflated p < 0.05 | context | pass | per-race score +1.019 over 24 races; the best of 1 useless tries would reach about +0.000 by luck; deflated p = 0.000 (required once >= 10 trials; now 1) |
| win LL: CPCV median path better | required | pass | median 0.1354 vs 0.1775; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -4.99, one-sided p = 0.000 (two-sided 0.000), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0628 [-0.0825, -0.0428] |

**Decision:** PF1 particle PASSES the gate against B0 grid slot at 'practice': every required check passed.

### Gate: R1 Glicko-2 vs B0 grid slot (practice)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0643 [-0.0863, -0.0410] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | pass | -0.1459 [-0.1866, -0.1064] over 24 races |
| win LL: deflated p < 0.05 | context | pass | per-race score +1.100 over 24 races; the best of 2 useless tries would reach about +0.108 by luck; deflated p = 0.001 (required once >= 10 trials; now 2) |
| win LL: CPCV median path better | required | pass | median 0.1344 vs 0.1775; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -5.39, one-sided p = 0.000 (two-sided 0.000), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0643 [-0.0827, -0.0456] |

**Decision:** R1 Glicko-2 PASSES the gate against B0 grid slot at 'practice': every required check passed.

### Gate: S1 circuit EB vs B0 grid slot (practice)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0630 [-0.0859, -0.0387] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | pass | -0.1413 [-0.1821, -0.1016] over 24 races |
| win LL: deflated p < 0.05 | context | pass | per-race score +1.040 over 24 races; the best of 2 useless tries would reach about +0.108 by luck; deflated p = 0.001 (required once >= 10 trials; now 2) |
| win LL: CPCV median path better | required | pass | median 0.1328 vs 0.1775; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -5.09, one-sided p = 0.000 (two-sided 0.000), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0630 [-0.0824, -0.0433] |

**Decision:** S1 circuit EB PASSES the gate against B0 grid slot at 'practice': every required check passed.

### Gate: T1 Thurstone vs B0 grid slot (practice)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0727 [-0.1009, -0.0428] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | pass | -0.1516 [-0.2043, -0.0989] over 24 races |
| win LL: deflated p < 0.05 | context | pass | per-race score +0.973 over 24 races; the best of 2 useless tries would reach about +0.108 by luck; deflated p = 0.003 (required once >= 10 trials; now 2) |
| win LL: CPCV median path better | required | pass | median 0.1204 vs 0.1775; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -4.77, one-sided p = 0.000 (two-sided 0.000), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0727 [-0.0974, -0.0465] |

**Decision:** T1 Thurstone PASSES the gate against B0 grid slot at 'practice': every required check passed.

### Gate: V1 GARCH vs B0 grid slot (practice)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0635 [-0.0864, -0.0394] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | pass | -0.1419 [-0.1829, -0.1021] over 24 races |
| win LL: deflated p < 0.05 | context | pass | per-race score +1.052 over 24 races; the best of 1 useless tries would reach about +0.000 by luck; deflated p = 0.000 (required once >= 10 trials; now 1) |
| win LL: CPCV median path better | required | pass | median 0.1324 vs 0.1775; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -5.15, one-sided p = 0.000 (two-sided 0.000), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0635 [-0.0832, -0.0436] |

**Decision:** V1 GARCH PASSES the gate against B0 grid slot at 'practice': every required check passed.

### Gate: B1 logistic vs B0 grid slot (practice)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0645 [-0.0889, -0.0389] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | pass | -0.1436 [-0.1861, -0.1029] over 24 races |
| win LL: deflated p < 0.05 | context | pass | per-race score +1.008 over 24 races; the best of 1 useless tries would reach about +0.000 by luck; deflated p = 0.000 (required once >= 10 trials; now 1) |
| win LL: CPCV median path better | required | pass | median 0.1292 vs 0.1775; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -4.94, one-sided p = 0.000 (two-sided 0.000), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0645 [-0.0853, -0.0436] |

**Decision:** B1 logistic PASSES the gate against B0 grid slot at 'practice': every required check passed.

### Gate: M1 strength vs B0 grid slot (practice)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0650 [-0.0870, -0.0422] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | pass | -0.1440 [-0.1823, -0.1063] over 24 races |
| win LL: deflated p < 0.05 | context | pass | per-race score +1.120 over 24 races; the best of 2 useless tries would reach about +0.108 by luck; deflated p = 0.000 (required once >= 10 trials; now 2) |
| win LL: CPCV median path better | required | pass | median 0.1293 vs 0.1775; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -5.49, one-sided p = 0.000 (two-sided 0.000), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0650 [-0.0843, -0.0457] |

**Decision:** M1 strength PASSES the gate against B0 grid slot at 'practice': every required check passed.

### Gate: B2 LightGBM vs B0 grid slot (practice)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0551 [-0.0777, -0.0311] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | pass | -0.1181 [-0.1586, -0.0784] over 24 races |
| win LL: deflated p < 0.05 | context | pass | per-race score +0.922 over 24 races; the best of 1 useless tries would reach about +0.000 by luck; deflated p = 0.001 (required once >= 10 trials; now 1) |
| win LL: CPCV median path better | required | pass | median 0.1492 vs 0.1775; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -4.52, one-sided p = 0.000 (two-sided 0.000), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0551 [-0.0737, -0.0352] |

**Decision:** B2 LightGBM PASSES the gate against B0 grid slot at 'practice': every required check passed.

### Gate: P1 T1 on L1 stack vs B0 grid slot (practice)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0867 [-0.1120, -0.0602] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | pass | -0.1771 [-0.2228, -0.1299] over 24 races |
| win LL: deflated p < 0.05 | context | pass | per-race score +1.297 over 24 races; the best of 1 useless tries would reach about +0.000 by luck; deflated p = 0.000 (required once >= 10 trials; now 1) |
| win LL: CPCV median path better | required | pass | median 0.1148 vs 0.1775; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -6.35, one-sided p = 0.000 (two-sided 0.000), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0867 [-0.1093, -0.0635] |

**Decision:** P1 T1 on L1 stack PASSES the gate against B0 grid slot at 'practice': every required check passed.

### Gate: P2 L3 holdout 0.4 vs B0 grid slot (practice)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0839 [-0.1080, -0.0590] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | pass | -0.1690 [-0.2124, -0.1250] over 24 races |
| win LL: deflated p < 0.05 | context | pass | per-race score +1.339 over 24 races; the best of 1 useless tries would reach about +0.000 by luck; deflated p = 0.000 (required once >= 10 trials; now 1) |
| win LL: CPCV median path better | required | pass | median 0.1168 vs 0.1775; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -6.56, one-sided p = 0.000 (two-sided 0.000), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0839 [-0.1061, -0.0620] |

**Decision:** P2 L3 holdout 0.4 PASSES the gate against B0 grid slot at 'practice': every required check passed.

### Gate: P3 L3 tune 10k sims vs B0 grid slot (practice)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0857 [-0.1110, -0.0592] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | pass | -0.1772 [-0.2226, -0.1300] over 24 races |
| win LL: deflated p < 0.05 | context | pass | per-race score +1.277 over 24 races; the best of 1 useless tries would reach about +0.000 by luck; deflated p = 0.000 (required once >= 10 trials; now 1) |
| win LL: CPCV median path better | required | pass | median 0.1149 vs 0.1775; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -6.25, one-sided p = 0.000 (two-sided 0.000), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0857 [-0.1088, -0.0619] |

**Decision:** P3 L3 tune 10k sims PASSES the gate against B0 grid slot at 'practice': every required check passed.

### Gate: Q1 P1 40k sims vs B0 grid slot (practice)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0868 [-0.1120, -0.0603] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | pass | -0.1763 [-0.2223, -0.1287] over 24 races |
| win LL: deflated p < 0.05 | context | pass | per-race score +1.297 over 24 races; the best of 1 useless tries would reach about +0.000 by luck; deflated p = 0.000 (required once >= 10 trials; now 1) |
| win LL: CPCV median path better | required | pass | median 0.1147 vs 0.1775; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -6.35, one-sided p = 0.000 (two-sided 0.000), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0868 [-0.1093, -0.0637] |

**Decision:** Q1 P1 40k sims PASSES the gate against B0 grid slot at 'practice': every required check passed.

### Gate: Q2 P1 40k sims tune 10k vs B0 grid slot (practice)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0856 [-0.1112, -0.0590] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | pass | -0.1765 [-0.2224, -0.1289] over 24 races |
| win LL: deflated p < 0.05 | context | pass | per-race score +1.269 over 24 races; the best of 1 useless tries would reach about +0.000 by luck; deflated p = 0.000 (required once >= 10 trials; now 1) |
| win LL: CPCV median path better | required | pass | median 0.1156 vs 0.1775; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -6.22, one-sided p = 0.000 (two-sided 0.000), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0856 [-0.1086, -0.0620] |

**Decision:** Q2 P1 40k sims tune 10k PASSES the gate against B0 grid slot at 'practice': every required check passed.

### Gate: R1 mix P1+K1 vs B0 grid slot (practice)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0852 [-0.1103, -0.0590] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | pass | -0.1760 [-0.2184, -0.1326] over 24 races |
| win LL: deflated p < 0.05 | context | pass | per-race score +1.289 over 24 races; the best of 2 useless tries would reach about +0.108 by luck; deflated p = 0.000 (required once >= 10 trials; now 2) |
| win LL: CPCV median path better | required | pass | median 0.1139 vs 0.1775; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -6.32, one-sided p = 0.000 (two-sided 0.000), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0852 [-0.1078, -0.0621] |

**Decision:** R1 mix P1+K1 PASSES the gate against B0 grid slot at 'practice': every required check passed.

### Gate: R2 mix P1 0.7+K1 vs B0 grid slot (practice)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0858 [-0.1110, -0.0595] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | pass | -0.1768 [-0.2205, -0.1320] over 24 races |
| win LL: deflated p < 0.05 | context | pass | per-race score +1.293 over 24 races; the best of 1 useless tries would reach about +0.000 by luck; deflated p = 0.000 (required once >= 10 trials; now 1) |
| win LL: CPCV median path better | required | pass | median 0.1143 vs 0.1775; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -6.33, one-sided p = 0.000 (two-sided 0.000), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0858 [-0.1084, -0.0627] |

**Decision:** R2 mix P1 0.7+K1 PASSES the gate against B0 grid slot at 'practice': every required check passed.

### Gate: S1 mix P1+K1+F3 vs B0 grid slot (practice)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0835 [-0.1079, -0.0574] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | pass | -0.1730 [-0.2173, -0.1278] over 24 races |
| win LL: deflated p < 0.05 | context | pass | per-race score +1.278 over 24 races; the best of 2 useless tries would reach about +0.108 by luck; deflated p = 0.000 (required once >= 10 trials; now 2) |
| win LL: CPCV median path better | required | pass | median 0.1138 vs 0.1775; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -6.26, one-sided p = 0.000 (two-sided 0.000), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0835 [-0.1054, -0.0606] |

**Decision:** S1 mix P1+K1+F3 PASSES the gate against B0 grid slot at 'practice': every required check passed.

### Gate: S2 mix P1 0.5+K1+F3 vs B0 grid slot (practice)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0843 [-0.1091, -0.0584] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | pass | -0.1743 [-0.2187, -0.1287] over 24 races |
| win LL: deflated p < 0.05 | context | pass | per-race score +1.285 over 24 races; the best of 1 useless tries would reach about +0.000 by luck; deflated p = 0.000 (required once >= 10 trials; now 1) |
| win LL: CPCV median path better | required | pass | median 0.1140 vs 0.1775; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -6.30, one-sided p = 0.000 (two-sided 0.000), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0843 [-0.1066, -0.0613] |

**Decision:** S2 mix P1 0.5+K1+F3 PASSES the gate against B0 grid slot at 'practice': every required check passed.

### Gate: T1 mix P1 0.8+K1 vs B0 grid slot (practice)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0861 [-0.1113, -0.0598] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | pass | -0.1771 [-0.2214, -0.1316] over 24 races |
| win LL: deflated p < 0.05 | context | pass | per-race score +1.294 over 24 races; the best of 2 useless tries would reach about +0.108 by luck; deflated p = 0.000 (required once >= 10 trials; now 2) |
| win LL: CPCV median path better | required | pass | median 0.1145 vs 0.1775; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -6.34, one-sided p = 0.000 (two-sided 0.000), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0861 [-0.1087, -0.0629] |

**Decision:** T1 mix P1 0.8+K1 PASSES the gate against B0 grid slot at 'practice': every required check passed.

### Gate: T2 mix L3 0.7+K1 vs B0 grid slot (practice)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0852 [-0.1104, -0.0590] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | pass | -0.1768 [-0.2204, -0.1321] over 24 races |
| win LL: deflated p < 0.05 | context | pass | per-race score +1.280 over 24 races; the best of 1 useless tries would reach about +0.000 by luck; deflated p = 0.000 (required once >= 10 trials; now 1) |
| win LL: CPCV median path better | required | pass | median 0.1143 vs 0.1775; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -6.27, one-sided p = 0.000 (two-sided 0.000), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0852 [-0.1081, -0.0617] |

**Decision:** T2 mix L3 0.7+K1 PASSES the gate against B0 grid slot at 'practice': every required check passed.

### Gate: POOL-linear B0+B1 vs B0 grid slot (quali)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0095 [+0.0004, +0.0181] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0071 [-0.0046, +0.0195] over 24 races |
| win LL: deflated p < 0.05 | required | fail | per-race score -0.415 over 24 races; the best of 12 useless tries would reach about +0.347 by luck; deflated p = 0.999 |
| win LL: CPCV median path better | required | pass | median 0.1144 vs 0.1190; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | fail | statistic +2.03, one-sided p = 0.973 (two-sided 0.054), 24 races |
| win LL: block bootstrap (3 races) | context | fail | +0.0095 [-0.0013, +0.0197] |

**Decision:** POOL-linear B0+B1 does NOT pass the gate against B0 grid slot at 'quali' (failed: win LL: 95% CI on 2025 entirely below 0; podium LL: 95% CI on 2025 entirely below 0; win LL: deflated p < 0.05). Keep the incumbent; move the candidate to lab/.

### Gate: POOL-log B0+B1 vs B0 grid slot (quali)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0088 [+0.0000, +0.0174] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0038 [-0.0070, +0.0150] over 24 races |
| win LL: deflated p < 0.05 | required | fail | per-race score -0.390 over 24 races; the best of 12 useless tries would reach about +0.347 by luck; deflated p = 0.999 |
| win LL: CPCV median path better | required | pass | median 0.1140 vs 0.1190; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | fail | statistic +1.91, one-sided p = 0.966 (two-sided 0.069), 24 races |
| win LL: block bootstrap (3 races) | context | fail | +0.0088 [-0.0019, +0.0189] |

**Decision:** POOL-log B0+B1 does NOT pass the gate against B0 grid slot at 'quali' (failed: win LL: 95% CI on 2025 entirely below 0; podium LL: 95% CI on 2025 entirely below 0; win LL: deflated p < 0.05). Keep the incumbent; move the candidate to lab/.

### Gate: POOL-linear B0+M1 vs B0 grid slot (quali)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0095 [+0.0008, +0.0176] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0068 [-0.0046, +0.0185] over 24 races |
| win LL: deflated p < 0.05 | required | fail | per-race score -0.433 over 24 races; the best of 12 useless tries would reach about +0.347 by luck; deflated p = 0.999 |
| win LL: CPCV median path better | required | pass | median 0.1143 vs 0.1190; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | fail | statistic +2.12, one-sided p = 0.978 (two-sided 0.045), 24 races |
| win LL: block bootstrap (3 races) | context | fail | +0.0095 [-0.0007, +0.0189] |

**Decision:** POOL-linear B0+M1 does NOT pass the gate against B0 grid slot at 'quali' (failed: win LL: 95% CI on 2025 entirely below 0; podium LL: 95% CI on 2025 entirely below 0; win LL: deflated p < 0.05). Keep the incumbent; move the candidate to lab/.

### Gate: POOL-log B0+M1 vs B0 grid slot (quali)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0086 [+0.0001, +0.0168] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0035 [-0.0068, +0.0143] over 24 races |
| win LL: deflated p < 0.05 | required | fail | per-race score -0.397 over 24 races; the best of 12 useless tries would reach about +0.347 by luck; deflated p = 0.999 |
| win LL: CPCV median path better | required | pass | median 0.1138 vs 0.1190; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | fail | statistic +1.94, one-sided p = 0.968 (two-sided 0.064), 24 races |
| win LL: block bootstrap (3 races) | context | fail | +0.0086 [-0.0015, +0.0182] |

**Decision:** POOL-log B0+M1 does NOT pass the gate against B0 grid slot at 'quali' (failed: win LL: 95% CI on 2025 entirely below 0; podium LL: 95% CI on 2025 entirely below 0; win LL: deflated p < 0.05). Keep the incumbent; move the candidate to lab/.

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
| win LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0034 [-0.0162, +0.0235] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | -0.0029 [-0.0269, +0.0230] over 24 races |
| win LL: deflated p < 0.05 | context | fail | per-race score -0.065 over 24 races; the best of 4 useless tries would reach about +0.219 by luck; deflated p = 0.913 (required once >= 10 trials; now 4) |
| win LL: CPCV median path better | required | pass | median 0.1017 vs 0.1190; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | fail | statistic +0.32, one-sided p = 0.623 (two-sided 0.753), 24 races |
| win LL: block bootstrap (3 races) | context | fail | +0.0034 [-0.0199, +0.0244] |

**Decision:** M1 stagewise does NOT pass the gate against B0 grid slot at 'quali' (failed: win LL: 95% CI on 2025 entirely below 0; podium LL: 95% CI on 2025 entirely below 0). Keep the incumbent; move the candidate to lab/.

### Gate: N1 stack M1ext3+slot vs B0 grid slot (quali)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | fail | -0.0094 [-0.0199, +0.0018] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | -0.0068 [-0.0237, +0.0123] over 24 races |
| win LL: deflated p < 0.05 | context | fail | per-race score +0.332 over 24 races; the best of 2 useless tries would reach about +0.108 by luck; deflated p = 0.159 (required once >= 10 trials; now 2) |
| win LL: CPCV median path better | required | pass | median 0.1012 vs 0.1190; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | fail | statistic -1.62, one-sided p = 0.059 (two-sided 0.118), 24 races |
| win LL: block bootstrap (3 races) | context | fail | -0.0094 [-0.0213, +0.0022] |

**Decision:** N1 stack M1ext3+slot does NOT pass the gate against B0 grid slot at 'quali' (failed: win LL: 95% CI on 2025 entirely below 0; podium LL: 95% CI on 2025 entirely below 0). Keep the incumbent; move the candidate to lab/.

### Gate: N2 T1 on N1 stack vs B0 grid slot (quali)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0127 [-0.0235, -0.0017] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | -0.0045 [-0.0304, +0.0286] over 24 races |
| win LL: deflated p < 0.05 | context | pass | per-race score +0.450 over 24 races; the best of 1 useless tries would reach about +0.000 by luck; deflated p = 0.025 (required once >= 10 trials; now 1) |
| win LL: CPCV median path better | required | pass | median 0.1018 vs 0.1190; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -2.20, one-sided p = 0.019 (two-sided 0.038), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0127 [-0.0250, -0.0009] |

**Decision:** N2 T1 on N1 stack does NOT pass the gate against B0 grid slot at 'quali' (failed: podium LL: 95% CI on 2025 entirely below 0). Keep the incumbent; move the candidate to lab/.

### Gate: N3 T1+ext3 vs B0 grid slot (quali)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0116 [-0.0212, -0.0016] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | -0.0049 [-0.0307, +0.0266] over 24 races |
| win LL: deflated p < 0.05 | context | pass | per-race score +0.460 over 24 races; the best of 1 useless tries would reach about +0.000 by luck; deflated p = 0.028 (required once >= 10 trials; now 1) |
| win LL: CPCV median path better | required | pass | median 0.1049 vs 0.1190; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -2.25, one-sided p = 0.017 (two-sided 0.034), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0116 [-0.0216, -0.0022] |

**Decision:** N3 T1+ext3 does NOT pass the gate against B0 grid slot at 'quali' (failed: podium LL: 95% CI on 2025 entirely below 0). Keep the incumbent; move the candidate to lab/.

### Gate: N4 L3 fine noise vs B0 grid slot (quali)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0122 [-0.0222, -0.0023] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | -0.0070 [-0.0305, +0.0240] over 24 races |
| win LL: deflated p < 0.05 | context | pass | per-race score +0.475 over 24 races; the best of 1 useless tries would reach about +0.000 by luck; deflated p = 0.013 (required once >= 10 trials; now 1) |
| win LL: CPCV median path better | required | pass | median 0.1003 vs 0.1190; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -2.33, one-sided p = 0.015 (two-sided 0.029), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0122 [-0.0236, -0.0008] |

**Decision:** N4 L3 fine noise does NOT pass the gate against B0 grid slot at 'quali' (failed: podium LL: 95% CI on 2025 entirely below 0). Keep the incumbent; move the candidate to lab/.

### Gate: N5 L3 podium tuned vs B0 grid slot (quali)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0105 [-0.0208, -0.0005] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | -0.0028 [-0.0275, +0.0287] over 24 races |
| win LL: deflated p < 0.05 | context | pass | per-race score +0.406 over 24 races; the best of 1 useless tries would reach about +0.000 by luck; deflated p = 0.025 (required once >= 10 trials; now 1) |
| win LL: CPCV median path better | required | pass | median 0.0994 vs 0.1190; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -1.99, one-sided p = 0.029 (two-sided 0.059), 24 races |
| win LL: block bootstrap (3 races) | context | fail | -0.0105 [-0.0220, +0.0005] |

**Decision:** N5 L3 podium tuned does NOT pass the gate against B0 grid slot at 'quali' (failed: podium LL: 95% CI on 2025 entirely below 0). Keep the incumbent; move the candidate to lab/.

### Gate: B1 stagewise vs B0 grid slot (quali)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0045 [-0.0159, +0.0258] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | -0.0019 [-0.0277, +0.0268] over 24 races |
| win LL: deflated p < 0.05 | context | fail | per-race score -0.083 over 24 races; the best of 4 useless tries would reach about +0.219 by luck; deflated p = 0.927 (required once >= 10 trials; now 4) |
| win LL: CPCV median path better | required | pass | median 0.1018 vs 0.1190; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | fail | statistic +0.41, one-sided p = 0.655 (two-sided 0.689), 24 races |
| win LL: block bootstrap (3 races) | context | fail | +0.0045 [-0.0195, +0.0267] |

**Decision:** B1 stagewise does NOT pass the gate against B0 grid slot at 'quali' (failed: win LL: 95% CI on 2025 entirely below 0; podium LL: 95% CI on 2025 entirely below 0). Keep the incumbent; move the candidate to lab/.

### Gate: M4 Bayesian vs B0 grid slot (quali)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0508 [+0.0300, +0.0702] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0774 [+0.0460, +0.1073] over 24 races |
| win LL: deflated p < 0.05 | context | fail | per-race score -0.977 over 24 races; the best of 2 useless tries would reach about +0.108 by luck; deflated p = 1.000 (required once >= 10 trials; now 2) |
| win LL: CPCV median path better | required | fail | median 0.1627 vs 0.1190; better on 0 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | fail | statistic +4.79, one-sided p = 1.000 (two-sided 0.000), 24 races |
| win LL: block bootstrap (3 races) | context | fail | +0.0508 [+0.0258, +0.0743] |

**Decision:** M4 Bayesian does NOT pass the gate against B0 grid slot at 'quali' (failed: win LL: 95% CI on 2025 entirely below 0; podium LL: 95% CI on 2025 entirely below 0; win LL: CPCV median path better). Keep the incumbent; move the candidate to lab/.

### Gate: D1 reliability vs B0 grid slot (quali)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0274 [+0.0091, +0.0456] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0247 [+0.0021, +0.0483] over 24 races |
| win LL: deflated p < 0.05 | context | fail | per-race score -0.578 over 24 races; the best of 1 useless tries would reach about +0.000 by luck; deflated p = 0.988 (required once >= 10 trials; now 1) |
| win LL: CPCV median path better | required | fail | median 0.1209 vs 0.1190; better on 1 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | fail | statistic +2.83, one-sided p = 0.995 (two-sided 0.009), 24 races |
| win LL: block bootstrap (3 races) | context | fail | +0.0274 [+0.0047, +0.0492] |

**Decision:** D1 reliability does NOT pass the gate against B0 grid slot at 'quali' (failed: win LL: 95% CI on 2025 entirely below 0; podium LL: 95% CI on 2025 entirely below 0; win LL: CPCV median path better). Keep the incumbent; move the candidate to lab/.

### Gate: E1 Hedge vs B0 grid slot (quali)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0276 [+0.0094, +0.0457] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0257 [+0.0032, +0.0493] over 24 races |
| win LL: deflated p < 0.05 | context | fail | per-race score -0.584 over 24 races; the best of 1 useless tries would reach about +0.000 by luck; deflated p = 0.989 (required once >= 10 trials; now 1) |
| win LL: CPCV median path better | required | fail | median 0.1208 vs 0.1190; better on 1 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | fail | statistic +2.86, one-sided p = 0.996 (two-sided 0.009), 24 races |
| win LL: block bootstrap (3 races) | context | fail | +0.0276 [+0.0050, +0.0491] |

**Decision:** E1 Hedge does NOT pass the gate against B0 grid slot at 'quali' (failed: win LL: 95% CI on 2025 entirely below 0; podium LL: 95% CI on 2025 entirely below 0; win LL: CPCV median path better). Keep the incumbent; move the candidate to lab/.

### Gate: G1 GP pace vs B0 grid slot (quali)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0298 [+0.0116, +0.0478] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0287 [+0.0065, +0.0518] over 24 races |
| win LL: deflated p < 0.05 | context | fail | per-race score -0.634 over 24 races; the best of 3 useless tries would reach about +0.178 by luck; deflated p = 0.999 (required once >= 10 trials; now 3) |
| win LL: CPCV median path better | required | fail | median 0.1235 vs 0.1190; better on 0 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | fail | statistic +3.11, one-sided p = 0.998 (two-sided 0.005), 24 races |
| win LL: block bootstrap (3 races) | context | fail | +0.0298 [+0.0074, +0.0512] |

**Decision:** G1 GP pace does NOT pass the gate against B0 grid slot at 'quali' (failed: win LL: 95% CI on 2025 entirely below 0; podium LL: 95% CI on 2025 entirely below 0; win LL: CPCV median path better). Keep the incumbent; move the candidate to lab/.

### Gate: H1 HMM regime vs B0 grid slot (quali)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0306 [+0.0119, +0.0490] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0321 [+0.0090, +0.0564] over 24 races |
| win LL: deflated p < 0.05 | context | fail | per-race score -0.634 over 24 races; the best of 1 useless tries would reach about +0.000 by luck; deflated p = 0.993 (required once >= 10 trials; now 1) |
| win LL: CPCV median path better | required | fail | median 0.1246 vs 0.1190; better on 0 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | fail | statistic +3.11, one-sided p = 0.998 (two-sided 0.005), 24 races |
| win LL: block bootstrap (3 races) | context | fail | +0.0306 [+0.0076, +0.0522] |

**Decision:** H1 HMM regime does NOT pass the gate against B0 grid slot at 'quali' (failed: win LL: 95% CI on 2025 entirely below 0; podium LL: 95% CI on 2025 entirely below 0; win LL: CPCV median path better). Keep the incumbent; move the candidate to lab/.

### Gate: PF1 particle vs B0 grid slot (quali)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0292 [+0.0109, +0.0473] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0284 [+0.0069, +0.0508] over 24 races |
| win LL: deflated p < 0.05 | context | fail | per-race score -0.618 over 24 races; the best of 1 useless tries would reach about +0.000 by luck; deflated p = 0.992 (required once >= 10 trials; now 1) |
| win LL: CPCV median path better | required | fail | median 0.1229 vs 0.1190; better on 0 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | fail | statistic +3.03, one-sided p = 0.997 (two-sided 0.006), 24 races |
| win LL: block bootstrap (3 races) | context | fail | +0.0292 [+0.0065, +0.0508] |

**Decision:** PF1 particle does NOT pass the gate against B0 grid slot at 'quali' (failed: win LL: 95% CI on 2025 entirely below 0; podium LL: 95% CI on 2025 entirely below 0; win LL: CPCV median path better). Keep the incumbent; move the candidate to lab/.

### Gate: R1 Glicko-2 vs B0 grid slot (quali)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0289 [+0.0114, +0.0459] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0265 [+0.0062, +0.0474] over 24 races |
| win LL: deflated p < 0.05 | context | fail | per-race score -0.641 over 24 races; the best of 2 useless tries would reach about +0.108 by luck; deflated p = 0.997 (required once >= 10 trials; now 2) |
| win LL: CPCV median path better | required | fail | median 0.1225 vs 0.1190; better on 0 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | fail | statistic +3.14, one-sided p = 0.998 (two-sided 0.005), 24 races |
| win LL: block bootstrap (3 races) | context | fail | +0.0289 [+0.0074, +0.0492] |

**Decision:** R1 Glicko-2 does NOT pass the gate against B0 grid slot at 'quali' (failed: win LL: 95% CI on 2025 entirely below 0; podium LL: 95% CI on 2025 entirely below 0; win LL: CPCV median path better). Keep the incumbent; move the candidate to lab/.

### Gate: S1 circuit EB vs B0 grid slot (quali)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0293 [+0.0116, +0.0466] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0281 [+0.0071, +0.0497] over 24 races |
| win LL: deflated p < 0.05 | context | fail | per-race score -0.642 over 24 races; the best of 2 useless tries would reach about +0.108 by luck; deflated p = 0.998 (required once >= 10 trials; now 2) |
| win LL: CPCV median path better | required | fail | median 0.1224 vs 0.1190; better on 1 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | fail | statistic +3.15, one-sided p = 0.998 (two-sided 0.005), 24 races |
| win LL: block bootstrap (3 races) | context | fail | +0.0293 [+0.0075, +0.0500] |

**Decision:** S1 circuit EB does NOT pass the gate against B0 grid slot at 'quali' (failed: win LL: 95% CI on 2025 entirely below 0; podium LL: 95% CI on 2025 entirely below 0; win LL: CPCV median path better). Keep the incumbent; move the candidate to lab/.

### Gate: T1 Thurstone vs B0 grid slot (quali)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0060 [-0.0128, +0.0252] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0050 [-0.0247, +0.0380] over 24 races |
| win LL: deflated p < 0.05 | context | fail | per-race score -0.122 over 24 races; the best of 2 useless tries would reach about +0.108 by luck; deflated p = 0.864 (required once >= 10 trials; now 2) |
| win LL: CPCV median path better | required | pass | median 0.1040 vs 0.1190; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | fail | statistic +0.60, one-sided p = 0.722 (two-sided 0.556), 24 races |
| win LL: block bootstrap (3 races) | context | fail | +0.0060 [-0.0164, +0.0270] |

**Decision:** T1 Thurstone does NOT pass the gate against B0 grid slot at 'quali' (failed: win LL: 95% CI on 2025 entirely below 0; podium LL: 95% CI on 2025 entirely below 0). Keep the incumbent; move the candidate to lab/.

### Gate: V1 GARCH vs B0 grid slot (quali)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0293 [+0.0116, +0.0466] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0280 [+0.0069, +0.0498] over 24 races |
| win LL: deflated p < 0.05 | context | fail | per-race score -0.641 over 24 races; the best of 1 useless tries would reach about +0.000 by luck; deflated p = 0.992 (required once >= 10 trials; now 1) |
| win LL: CPCV median path better | required | fail | median 0.1219 vs 0.1190; better on 1 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | fail | statistic +3.14, one-sided p = 0.998 (two-sided 0.005), 24 races |
| win LL: block bootstrap (3 races) | context | fail | +0.0293 [+0.0074, +0.0501] |

**Decision:** V1 GARCH does NOT pass the gate against B0 grid slot at 'quali' (failed: win LL: 95% CI on 2025 entirely below 0; podium LL: 95% CI on 2025 entirely below 0; win LL: CPCV median path better). Keep the incumbent; move the candidate to lab/.

### Gate: B1 logistic vs B0 grid slot (quali)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0274 [+0.0092, +0.0456] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0254 [+0.0028, +0.0491] over 24 races |
| win LL: deflated p < 0.05 | context | fail | per-race score -0.579 over 24 races; the best of 1 useless tries would reach about +0.000 by luck; deflated p = 0.988 (required once >= 10 trials; now 1) |
| win LL: CPCV median path better | required | fail | median 0.1204 vs 0.1190; better on 2 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | fail | statistic +2.84, one-sided p = 0.995 (two-sided 0.009), 24 races |
| win LL: block bootstrap (3 races) | context | fail | +0.0274 [+0.0048, +0.0490] |

**Decision:** B1 logistic does NOT pass the gate against B0 grid slot at 'quali' (failed: win LL: 95% CI on 2025 entirely below 0; podium LL: 95% CI on 2025 entirely below 0; win LL: CPCV median path better). Keep the incumbent; move the candidate to lab/.

### Gate: M1 strength vs B0 grid slot (quali)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0274 [+0.0095, +0.0447] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0253 [+0.0036, +0.0475] over 24 races |
| win LL: deflated p < 0.05 | context | fail | per-race score -0.596 over 24 races; the best of 2 useless tries would reach about +0.108 by luck; deflated p = 0.997 (required once >= 10 trials; now 2) |
| win LL: CPCV median path better | required | fail | median 0.1195 vs 0.1190; better on 2 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | fail | statistic +2.92, one-sided p = 0.996 (two-sided 0.008), 24 races |
| win LL: block bootstrap (3 races) | context | fail | +0.0274 [+0.0057, +0.0476] |

**Decision:** M1 strength does NOT pass the gate against B0 grid slot at 'quali' (failed: win LL: 95% CI on 2025 entirely below 0; podium LL: 95% CI on 2025 entirely below 0; win LL: CPCV median path better). Keep the incumbent; move the candidate to lab/.

### Gate: B2 LightGBM vs B0 grid slot (quali)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0212 [+0.0048, +0.0373] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | +0.0361 [+0.0161, +0.0574] over 24 races |
| win LL: deflated p < 0.05 | context | fail | per-race score -0.508 over 24 races; the best of 1 useless tries would reach about +0.000 by luck; deflated p = 0.978 (required once >= 10 trials; now 1) |
| win LL: CPCV median path better | required | fail | median 0.1271 vs 0.1190; better on 0 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | fail | statistic +2.49, one-sided p = 0.990 (two-sided 0.021), 24 races |
| win LL: block bootstrap (3 races) | context | fail | +0.0212 [+0.0012, +0.0402] |

**Decision:** B2 LightGBM does NOT pass the gate against B0 grid slot at 'quali' (failed: win LL: 95% CI on 2025 entirely below 0; podium LL: 95% CI on 2025 entirely below 0; win LL: CPCV median path better). Keep the incumbent; move the candidate to lab/.

### Gate: P1 T1 on L1 stack vs B0 grid slot (quali)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0133 [-0.0232, -0.0034] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | -0.0041 [-0.0306, +0.0302] over 24 races |
| win LL: deflated p < 0.05 | context | pass | per-race score +0.519 over 24 races; the best of 1 useless tries would reach about +0.000 by luck; deflated p = 0.010 (required once >= 10 trials; now 1) |
| win LL: CPCV median path better | required | pass | median 0.1009 vs 0.1190; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -2.54, one-sided p = 0.009 (two-sided 0.018), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0133 [-0.0242, -0.0031] |

**Decision:** P1 T1 on L1 stack does NOT pass the gate against B0 grid slot at 'quali' (failed: podium LL: 95% CI on 2025 entirely below 0). Keep the incumbent; move the candidate to lab/.

### Gate: P2 L3 holdout 0.4 vs B0 grid slot (quali)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0130 [-0.0230, -0.0030] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | -0.0056 [-0.0307, +0.0262] over 24 races |
| win LL: deflated p < 0.05 | context | pass | per-race score +0.500 over 24 races; the best of 1 useless tries would reach about +0.000 by luck; deflated p = 0.012 (required once >= 10 trials; now 1) |
| win LL: CPCV median path better | required | pass | median 0.1004 vs 0.1190; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -2.45, one-sided p = 0.011 (two-sided 0.022), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0130 [-0.0241, -0.0028] |

**Decision:** P2 L3 holdout 0.4 does NOT pass the gate against B0 grid slot at 'quali' (failed: podium LL: 95% CI on 2025 entirely below 0). Keep the incumbent; move the candidate to lab/.

### Gate: P3 L3 tune 10k sims vs B0 grid slot (quali)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0136 [-0.0236, -0.0035] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | -0.0054 [-0.0304, +0.0265] over 24 races |
| win LL: deflated p < 0.05 | context | pass | per-race score +0.528 over 24 races; the best of 1 useless tries would reach about +0.000 by luck; deflated p = 0.010 (required once >= 10 trials; now 1) |
| win LL: CPCV median path better | required | pass | median 0.1004 vs 0.1190; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -2.59, one-sided p = 0.008 (two-sided 0.017), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0136 [-0.0245, -0.0035] |

**Decision:** P3 L3 tune 10k sims does NOT pass the gate against B0 grid slot at 'quali' (failed: podium LL: 95% CI on 2025 entirely below 0). Keep the incumbent; move the candidate to lab/.

### Gate: Q1 P1 40k sims vs B0 grid slot (quali)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0135 [-0.0233, -0.0038] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | -0.0041 [-0.0302, +0.0287] over 24 races |
| win LL: deflated p < 0.05 | context | pass | per-race score +0.535 over 24 races; the best of 1 useless tries would reach about +0.000 by luck; deflated p = 0.009 (required once >= 10 trials; now 1) |
| win LL: CPCV median path better | required | pass | median 0.1003 vs 0.1190; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -2.62, one-sided p = 0.008 (two-sided 0.015), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0135 [-0.0243, -0.0034] |

**Decision:** Q1 P1 40k sims does NOT pass the gate against B0 grid slot at 'quali' (failed: podium LL: 95% CI on 2025 entirely below 0). Keep the incumbent; move the candidate to lab/.

### Gate: Q2 P1 40k sims tune 10k vs B0 grid slot (quali)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0141 [-0.0238, -0.0044] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | -0.0041 [-0.0298, +0.0284] over 24 races |
| win LL: deflated p < 0.05 | context | pass | per-race score +0.560 over 24 races; the best of 1 useless tries would reach about +0.000 by luck; deflated p = 0.007 (required once >= 10 trials; now 1) |
| win LL: CPCV median path better | required | pass | median 0.1004 vs 0.1190; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -2.74, one-sided p = 0.006 (two-sided 0.012), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0141 [-0.0247, -0.0043] |

**Decision:** Q2 P1 40k sims tune 10k does NOT pass the gate against B0 grid slot at 'quali' (failed: podium LL: 95% CI on 2025 entirely below 0). Keep the incumbent; move the candidate to lab/.

### Gate: R1 mix P1+K1 vs B0 grid slot (quali)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0120 [-0.0220, -0.0021] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | -0.0100 [-0.0280, +0.0103] over 24 races |
| win LL: deflated p < 0.05 | context | fail | per-race score +0.470 over 24 races; the best of 2 useless tries would reach about +0.108 by luck; deflated p = 0.052 (required once >= 10 trials; now 2) |
| win LL: CPCV median path better | required | pass | median 0.0995 vs 0.1190; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -2.30, one-sided p = 0.015 (two-sided 0.031), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0120 [-0.0229, -0.0019] |

**Decision:** R1 mix P1+K1 does NOT pass the gate against B0 grid slot at 'quali' (failed: podium LL: 95% CI on 2025 entirely below 0). Keep the incumbent; move the candidate to lab/.

### Gate: R2 mix P1 0.7+K1 vs B0 grid slot (quali)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0125 [-0.0225, -0.0027] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | -0.0098 [-0.0293, +0.0126] over 24 races |
| win LL: deflated p < 0.05 | context | pass | per-race score +0.491 over 24 races; the best of 1 useless tries would reach about +0.000 by luck; deflated p = 0.014 (required once >= 10 trials; now 1) |
| win LL: CPCV median path better | required | pass | median 0.0996 vs 0.1190; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -2.41, one-sided p = 0.012 (two-sided 0.024), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0125 [-0.0234, -0.0025] |

**Decision:** R2 mix P1 0.7+K1 does NOT pass the gate against B0 grid slot at 'quali' (failed: podium LL: 95% CI on 2025 entirely below 0). Keep the incumbent; move the candidate to lab/.

### Gate: S1 mix P1+K1+F3 vs B0 grid slot (quali)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0127 [-0.0222, -0.0032] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | -0.0101 [-0.0293, +0.0119] over 24 races |
| win LL: deflated p < 0.05 | context | pass | per-race score +0.518 over 24 races; the best of 2 useless tries would reach about +0.108 by luck; deflated p = 0.037 (required once >= 10 trials; now 2) |
| win LL: CPCV median path better | required | pass | median 0.1000 vs 0.1190; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -2.54, one-sided p = 0.009 (two-sided 0.018), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0127 [-0.0228, -0.0033] |

**Decision:** S1 mix P1+K1+F3 does NOT pass the gate against B0 grid slot at 'quali' (failed: podium LL: 95% CI on 2025 entirely below 0). Keep the incumbent; move the candidate to lab/.

### Gate: S2 mix P1 0.5+K1+F3 vs B0 grid slot (quali)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0129 [-0.0225, -0.0033] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | -0.0098 [-0.0297, +0.0133] over 24 races |
| win LL: deflated p < 0.05 | context | pass | per-race score +0.521 over 24 races; the best of 1 useless tries would reach about +0.000 by luck; deflated p = 0.011 (required once >= 10 trials; now 1) |
| win LL: CPCV median path better | required | pass | median 0.1000 vs 0.1190; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -2.55, one-sided p = 0.009 (two-sided 0.018), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0129 [-0.0232, -0.0034] |

**Decision:** S2 mix P1 0.5+K1+F3 does NOT pass the gate against B0 grid slot at 'quali' (failed: podium LL: 95% CI on 2025 entirely below 0). Keep the incumbent; move the candidate to lab/.

### Gate: T1 mix P1 0.8+K1 vs B0 grid slot (quali)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0128 [-0.0227, -0.0030] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | -0.0093 [-0.0299, +0.0145] over 24 races |
| win LL: deflated p < 0.05 | context | pass | per-race score +0.501 over 24 races; the best of 2 useless tries would reach about +0.108 by luck; deflated p = 0.039 (required once >= 10 trials; now 2) |
| win LL: CPCV median path better | required | pass | median 0.0998 vs 0.1190; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -2.46, one-sided p = 0.011 (two-sided 0.022), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0128 [-0.0237, -0.0027] |

**Decision:** T1 mix P1 0.8+K1 does NOT pass the gate against B0 grid slot at 'quali' (failed: podium LL: 95% CI on 2025 entirely below 0). Keep the incumbent; move the candidate to lab/.

### Gate: T2 mix L3 0.7+K1 vs B0 grid slot (quali)

| Check | Role | Result | Detail |
|---|---|---|---|
| win LL: 95% CI on 2025 entirely below 0 | required | pass | -0.0124 [-0.0225, -0.0024] over 24 races |
| podium LL: 95% CI on 2025 entirely below 0 | required | fail | -0.0103 [-0.0295, +0.0118] over 24 races |
| win LL: deflated p < 0.05 | context | pass | per-race score +0.479 over 24 races; the best of 1 useless tries would reach about +0.000 by luck; deflated p = 0.014 (required once >= 10 trials; now 1) |
| win LL: CPCV median path better | required | pass | median 0.0996 vs 0.1190; better on 7 of 7 paths |
| win LL: Diebold-Mariano (HLN) | context | pass | statistic -2.35, one-sided p = 0.014 (two-sided 0.028), 24 races |
| win LL: block bootstrap (3 races) | context | pass | -0.0124 [-0.0236, -0.0022] |

**Decision:** T2 mix L3 0.7+K1 does NOT pass the gate against B0 grid slot at 'quali' (failed: podium LL: 95% CI on 2025 entirely below 0). Keep the incumbent; move the candidate to lab/.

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
| N1 | practice | 2 |
| N1 | pre | 2 |
| N1 | quali | 2 |
| N2 | practice | 1 |
| N2 | pre | 1 |
| N2 | quali | 1 |
| N3 | practice | 1 |
| N3 | pre | 1 |
| N3 | quali | 1 |
| N4 | practice | 1 |
| N4 | pre | 1 |
| N4 | quali | 1 |
| N5 | practice | 1 |
| N5 | pre | 1 |
| N5 | quali | 1 |
| P1 | practice | 1 |
| P1 | pre | 1 |
| P1 | quali | 1 |
| P2 | practice | 1 |
| P2 | pre | 1 |
| P2 | quali | 1 |
| P3 | practice | 1 |
| P3 | pre | 1 |
| P3 | quali | 1 |
| PF1 | practice | 1 |
| PF1 | pre | 1 |
| PF1 | quali | 1 |
| Q1 | practice | 1 |
| Q1 | pre | 1 |
| Q1 | quali | 1 |
| Q2 | practice | 1 |
| Q2 | pre | 1 |
| Q2 | quali | 1 |
| R1 | practice | 2 |
| R1 | pre | 2 |
| R1 | quali | 2 |
| R2 | practice | 1 |
| R2 | pre | 1 |
| R2 | quali | 1 |
| S1 | practice | 2 |
| S1 | pre | 2 |
| S1 | quali | 2 |
| S2 | practice | 1 |
| S2 | pre | 1 |
| S2 | quali | 1 |
| T1 | practice | 2 |
| T1 | pre | 2 |
| T1 | quali | 2 |
| T2 | practice | 1 |
| T2 | pre | 1 |
| T2 | quali | 1 |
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
| R1 | practice | 2 | 48 | 0.09 | best config holds up |
| R1 | pre | 2 | 48 | 0.03 | best config holds up |
| R1 | quali | 2 | 48 | 0.00 | best config holds up |
| S1 | practice | 2 | 48 | 0.09 | best config holds up |
| S1 | pre | 2 | 48 | 0.09 | best config holds up |
| S1 | quali | 2 | 48 | 0.00 | best config holds up |
| T1 | practice | 2 | 48 | 0.46 | looks like luck |
| T1 | pre | 2 | 48 | 0.23 | best config holds up |
| T1 | quali | 2 | 48 | 0.11 | best config holds up |
| pool | quali | 12 | 43 | 0.14 | best config holds up |
| stagewise PL | practice | 2 | 48 | 0.03 | best config holds up |
| stagewise PL | pre | 2 | 48 | 0.03 | best config holds up |
| stagewise PL | quali | 2 | 48 | 0.69 | looks like luck |

### Benjamini-Hochberg over every gate of this phase (q = 0.05)

p = one-sided paired-bootstrap p-value (win LL, 2025) that the candidate is better than B0.

| Moment | Candidate | p | BH-adjusted | Result |
|---|---|---|---|---|
| pre | F3 T1+ext | 0.0425 | 0.0644 | no |
| pre | K1 stack M1ext+slot | 0.0061 | 0.0113 | discovery |
| pre | L3 T1 on K1 stack | 0.0020 | 0.0054 | discovery |
| pre | M1 stagewise | 0.0446 | 0.0666 | no |
| pre | N2 T1 on N1 stack | 0.0063 | 0.0115 | discovery |
| pre | N3 T1+ext3 | 0.0788 | 0.1144 | no |
| pre | N4 L3 fine noise | 0.0085 | 0.0143 | discovery |
| pre | N5 L3 podium tuned | 0.0059 | 0.0112 | discovery |
| pre | B1 stagewise | 0.1964 | 0.2813 | no |
| pre | M4 Bayesian | 0.9047 | 1.0000 | no |
| pre | D1 reliability | 0.6171 | 0.8474 | no |
| pre | E1 Hedge | 0.6475 | 0.8474 | no |
| pre | G1 GP pace | 0.8468 | 1.0000 | no |
| pre | H1 HMM regime | 0.8645 | 1.0000 | no |
| pre | PF1 particle | 0.7507 | 0.9253 | no |
| pre | R1 Glicko-2 | 0.6398 | 0.8474 | no |
| pre | S1 circuit EB | 0.7287 | 0.9196 | no |
| pre | T1 Thurstone | 0.2650 | 0.3745 | no |
| pre | V1 GARCH | 0.6810 | 0.8698 | no |
| pre | B1 logistic | 0.6471 | 0.8474 | no |
| pre | M1 strength | 0.5856 | 0.8168 | no |
| pre | B2 LightGBM | 0.8589 | 1.0000 | no |
| pre | N1 stack M1ext3+slot | 0.0137 | 0.0217 | discovery |
| pre | P1 T1 on L1 stack | 0.0020 | 0.0054 | discovery |
| pre | P2 L3 holdout 0.4 | 0.0100 | 0.0166 | discovery |
| pre | P3 L3 tune 10k sims | 0.0027 | 0.0070 | discovery |
| pre | Q1 P1 40k sims | 0.0020 | 0.0054 | discovery |
| pre | Q2 P1 40k sims tune 10k | 0.0029 | 0.0071 | discovery |
| pre | R1 mix P1+K1 | 0.0033 | 0.0074 | discovery |
| pre | R2 mix P1 0.7+K1 | 0.0030 | 0.0071 | discovery |
| pre | S1 mix P1+K1+F3 | 0.0064 | 0.0115 | discovery |
| pre | S2 mix P1 0.5+K1+F3 | 0.0050 | 0.0098 | discovery |
| pre | T1 mix P1 0.8+K1 | 0.0025 | 0.0066 | discovery |
| pre | T2 mix L3 0.7+K1 | 0.0030 | 0.0071 | discovery |
| practice | F3 T1+ext | 0.0001 | 0.0003 | discovery |
| practice | K1 stack M1ext+slot | 0.0001 | 0.0003 | discovery |
| practice | L3 T1 on K1 stack | 0.0001 | 0.0003 | discovery |
| practice | M1 stagewise | 0.0001 | 0.0003 | discovery |
| practice | N1 stack M1ext3+slot | 0.0001 | 0.0003 | discovery |
| practice | N2 T1 on N1 stack | 0.0001 | 0.0003 | discovery |
| practice | N3 T1+ext3 | 0.0001 | 0.0003 | discovery |
| practice | N4 L3 fine noise | 0.0001 | 0.0003 | discovery |
| practice | N5 L3 podium tuned | 0.0001 | 0.0003 | discovery |
| practice | B1 stagewise | 0.0001 | 0.0003 | discovery |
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
| practice | B1 logistic | 0.0001 | 0.0003 | discovery |
| practice | M1 strength | 0.0001 | 0.0003 | discovery |
| practice | B2 LightGBM | 0.0001 | 0.0003 | discovery |
| practice | P1 T1 on L1 stack | 0.0001 | 0.0003 | discovery |
| practice | P2 L3 holdout 0.4 | 0.0001 | 0.0003 | discovery |
| practice | P3 L3 tune 10k sims | 0.0001 | 0.0003 | discovery |
| practice | Q1 P1 40k sims | 0.0001 | 0.0003 | discovery |
| practice | Q2 P1 40k sims tune 10k | 0.0001 | 0.0003 | discovery |
| practice | R1 mix P1+K1 | 0.0001 | 0.0003 | discovery |
| practice | R2 mix P1 0.7+K1 | 0.0001 | 0.0003 | discovery |
| practice | S1 mix P1+K1+F3 | 0.0001 | 0.0003 | discovery |
| practice | S2 mix P1 0.5+K1+F3 | 0.0001 | 0.0003 | discovery |
| practice | T1 mix P1 0.8+K1 | 0.0001 | 0.0003 | discovery |
| practice | T2 mix L3 0.7+K1 | 0.0001 | 0.0003 | discovery |
| quali | POOL-linear B0+B1 | 0.9795 | 1.0000 | no |
| quali | POOL-log B0+B1 | 0.9753 | 1.0000 | no |
| quali | POOL-linear B0+M1 | 0.9833 | 1.0000 | no |
| quali | POOL-log B0+M1 | 0.9762 | 1.0000 | no |
| quali | F3 T1+ext | 0.0015 | 0.0045 | discovery |
| quali | K1 stack M1ext+slot | 0.0207 | 0.0318 | discovery |
| quali | L3 T1 on K1 stack | 0.0047 | 0.0094 | discovery |
| quali | M1 stagewise | 0.6382 | 0.8474 | no |
| quali | N1 stack M1ext3+slot | 0.0494 | 0.0727 | no |
| quali | N2 T1 on N1 stack | 0.0113 | 0.0184 | discovery |
| quali | N3 T1+ext3 | 0.0116 | 0.0186 | discovery |
| quali | N4 L3 fine noise | 0.0069 | 0.0120 | discovery |
| quali | N5 L3 podium tuned | 0.0187 | 0.0291 | discovery |
| quali | B1 stagewise | 0.6663 | 0.8614 | no |
| quali | M4 Bayesian | 1.0000 | 1.0000 | no |
| quali | D1 reliability | 0.9981 | 1.0000 | no |
| quali | E1 Hedge | 0.9982 | 1.0000 | no |
| quali | G1 GP pace | 0.9991 | 1.0000 | no |
| quali | H1 HMM regime | 0.9990 | 1.0000 | no |
| quali | PF1 particle | 0.9987 | 1.0000 | no |
| quali | R1 Glicko-2 | 0.9989 | 1.0000 | no |
| quali | S1 circuit EB | 0.9989 | 1.0000 | no |
| quali | T1 Thurstone | 0.7400 | 0.9229 | no |
| quali | V1 GARCH | 0.9989 | 1.0000 | no |
| quali | B1 logistic | 0.9981 | 1.0000 | no |
| quali | M1 strength | 0.9985 | 1.0000 | no |
| quali | B2 LightGBM | 0.9936 | 1.0000 | no |
| quali | P1 T1 on L1 stack | 0.0035 | 0.0077 | discovery |
| quali | P2 L3 holdout 0.4 | 0.0045 | 0.0094 | discovery |
| quali | P3 L3 tune 10k sims | 0.0033 | 0.0074 | discovery |
| quali | Q1 P1 40k sims | 0.0028 | 0.0071 | discovery |
| quali | Q2 P1 40k sims tune 10k | 0.0019 | 0.0054 | discovery |
| quali | R1 mix P1+K1 | 0.0082 | 0.0140 | discovery |
| quali | R2 mix P1 0.7+K1 | 0.0056 | 0.0108 | discovery |
| quali | S1 mix P1+K1+F3 | 0.0041 | 0.0087 | discovery |
| quali | S2 mix P1 0.5+K1+F3 | 0.0037 | 0.0080 | discovery |
| quali | T1 mix P1 0.8+K1 | 0.0046 | 0.0094 | discovery |
| quali | T2 mix L3 0.7+K1 | 0.0067 | 0.0118 | discovery |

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

No B0 + B1 / B0 + M1 pool passes gate_v2 after qualifying. Recommendation: keep the plain grid baseline (B0) at the quali moment, as final_config.json already does.
Re-check: K1 stack M1ext+slot passes gate_v2 against B0 at 'pre'; worth a dedicated phase before any config change.
Re-check: L3 T1 on K1 stack passes gate_v2 against B0 at 'pre'; worth a dedicated phase before any config change.
Re-check: N2 T1 on N1 stack passes gate_v2 against B0 at 'pre'; worth a dedicated phase before any config change.
Re-check: N4 L3 fine noise passes gate_v2 against B0 at 'pre'; worth a dedicated phase before any config change.
Re-check: N5 L3 podium tuned passes gate_v2 against B0 at 'pre'; worth a dedicated phase before any config change.
Re-check: N1 stack M1ext3+slot passes gate_v2 against B0 at 'pre'; worth a dedicated phase before any config change.
Re-check: P1 T1 on L1 stack passes gate_v2 against B0 at 'pre'; worth a dedicated phase before any config change.
Re-check: P2 L3 holdout 0.4 passes gate_v2 against B0 at 'pre'; worth a dedicated phase before any config change.
Re-check: P3 L3 tune 10k sims passes gate_v2 against B0 at 'pre'; worth a dedicated phase before any config change.
Re-check: Q1 P1 40k sims passes gate_v2 against B0 at 'pre'; worth a dedicated phase before any config change.
Re-check: Q2 P1 40k sims tune 10k passes gate_v2 against B0 at 'pre'; worth a dedicated phase before any config change.
Re-check: R1 mix P1+K1 passes gate_v2 against B0 at 'pre'; worth a dedicated phase before any config change.
Re-check: R2 mix P1 0.7+K1 passes gate_v2 against B0 at 'pre'; worth a dedicated phase before any config change.
Re-check: S1 mix P1+K1+F3 passes gate_v2 against B0 at 'pre'; worth a dedicated phase before any config change.
Re-check: S2 mix P1 0.5+K1+F3 passes gate_v2 against B0 at 'pre'; worth a dedicated phase before any config change.
Re-check: T1 mix P1 0.8+K1 passes gate_v2 against B0 at 'pre'; worth a dedicated phase before any config change.
Re-check: T2 mix L3 0.7+K1 passes gate_v2 against B0 at 'pre'; worth a dedicated phase before any config change.
Re-check: F3 T1+ext passes gate_v2 against B0 at 'practice'; worth a dedicated phase before any config change.
Re-check: K1 stack M1ext+slot passes gate_v2 against B0 at 'practice'; worth a dedicated phase before any config change.
Re-check: L3 T1 on K1 stack passes gate_v2 against B0 at 'practice'; worth a dedicated phase before any config change.
Re-check: M1 stagewise passes gate_v2 against B0 at 'practice'; worth a dedicated phase before any config change.
Re-check: N1 stack M1ext3+slot passes gate_v2 against B0 at 'practice'; worth a dedicated phase before any config change.
Re-check: N2 T1 on N1 stack passes gate_v2 against B0 at 'practice'; worth a dedicated phase before any config change.
Re-check: N3 T1+ext3 passes gate_v2 against B0 at 'practice'; worth a dedicated phase before any config change.
Re-check: N4 L3 fine noise passes gate_v2 against B0 at 'practice'; worth a dedicated phase before any config change.
Re-check: N5 L3 podium tuned passes gate_v2 against B0 at 'practice'; worth a dedicated phase before any config change.
Re-check: B1 stagewise passes gate_v2 against B0 at 'practice'; worth a dedicated phase before any config change.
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
Re-check: B1 logistic passes gate_v2 against B0 at 'practice'; worth a dedicated phase before any config change.
Re-check: M1 strength passes gate_v2 against B0 at 'practice'; worth a dedicated phase before any config change.
Re-check: B2 LightGBM passes gate_v2 against B0 at 'practice'; worth a dedicated phase before any config change.
Re-check: P1 T1 on L1 stack passes gate_v2 against B0 at 'practice'; worth a dedicated phase before any config change.
Re-check: P2 L3 holdout 0.4 passes gate_v2 against B0 at 'practice'; worth a dedicated phase before any config change.
Re-check: P3 L3 tune 10k sims passes gate_v2 against B0 at 'practice'; worth a dedicated phase before any config change.
Re-check: Q1 P1 40k sims passes gate_v2 against B0 at 'practice'; worth a dedicated phase before any config change.
Re-check: Q2 P1 40k sims tune 10k passes gate_v2 against B0 at 'practice'; worth a dedicated phase before any config change.
Re-check: R1 mix P1+K1 passes gate_v2 against B0 at 'practice'; worth a dedicated phase before any config change.
Re-check: R2 mix P1 0.7+K1 passes gate_v2 against B0 at 'practice'; worth a dedicated phase before any config change.
Re-check: S1 mix P1+K1+F3 passes gate_v2 against B0 at 'practice'; worth a dedicated phase before any config change.
Re-check: S2 mix P1 0.5+K1+F3 passes gate_v2 against B0 at 'practice'; worth a dedicated phase before any config change.
Re-check: T1 mix P1 0.8+K1 passes gate_v2 against B0 at 'practice'; worth a dedicated phase before any config change.
Re-check: T2 mix L3 0.7+K1 passes gate_v2 against B0 at 'practice'; worth a dedicated phase before any config change.

## Run times (last validation run, this machine)

| validation | model | seconds |
|---|---|---|
| cpcv | B0 grid slot | 137 |
| cpcv | B1 logistic | 360 |
| cpcv | B1 stagewise | 248 |
| cpcv | B2 LightGBM | 714 |
| cpcv | D1 reliability | 81 |
| cpcv | E1 Hedge | 579 |
| cpcv | G1 GP pace | 131 |
| cpcv | H1 HMM regime | 110 |
| cpcv | M1 stagewise | 6186 |
| cpcv | M1 strength | 5557 |
| cpcv | M4 Bayesian | 1588 |
| cpcv | P1 T1 on L1 stack | 2148 |
| cpcv | PF1 particle | 120 |
| cpcv | POOL-linear B0+B1 | 157 |
| cpcv | POOL-linear B0+M1 | 893 |
| cpcv | POOL-log B0+B1 | 157 |
| cpcv | POOL-log B0+M1 | 189 |
| cpcv | R1 Glicko-2 | 127 |
| cpcv | R2 mix P1 0.7+K1 | 5262 |
| cpcv | S1 circuit EB | 90 |
| cpcv | T1 Thurstone | 140 |
| cpcv | T1 mix P1 0.8+K1 | 5110 |
| cpcv | T2 mix L3 0.7+K1 | 5782 |
| cpcv | V1 GARCH | 104 |
| walk_forward | all | 12494 |
Total: 807.7 min.

