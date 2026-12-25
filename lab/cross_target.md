# Cross-target: combining the best ideas of Phases 16-29

Goal: get closer to the 0.075 win log-loss target by crossing the champion (M1
stagewise) with what helped elsewhere. Every round is a `train` run with the `custom`
input on branch `cross-target`; numbers are walk-forward win log loss (2025 season, the
gate season) and CPCV mean (2018-2025). Lower is better.

## Round 1 (train run 51772589143, 2026-12-25)

| Model | pre WF 2025 | pre CPCV | practice WF 2025 | practice CPCV | quali WF 2025 | quali CPCV |
|---|---|---|---|---|---|---|
| Champion | **0.1272** (M1 sw) | 0.1159 | **0.1267** (M1 sw) | 0.1157 | **0.0960** (B0 grid) | 0.1189 |
| X1 M1sw + team shocks | 0.1280 | 0.1162 | 0.1275 | 0.1161 | 0.1001 | 0.1020 |
| X2 X1 + EB reliability | 0.1277 | 0.1167 | 0.1272 | 0.1164 | 0.1005 | 0.1023 |
| X3 Hedge (M1 sw, T1, B1 sw) | 0.1329 | 0.1163 | 0.1316 | 0.1165 | 0.1011 | 0.1021 |
| X4 Hedge (B0, M1 sw, T1) | 0.1345 | 0.1170 | 0.1322 | 0.1176 | 0.1019 | 0.1031 |

No round-1 model beats the champion. Team-mate shocks helped B1 (T1) but not M1
stagewise: M1's Kalman spread already carries most of that uncertainty, so the out-of-fold
fit picked a shock of 0.5 that adds noise. Hedge mixes dilute M1 with weaker experts.
Note the quali split: on CPCV every M1-based model (about 0.102) is far better than the
grid (0.119); only the 2025 walk-forward season favours the grid.

## Round 2 (train run 51784654056, 2026-12-25)

| Model | pre WF 2025 | pre CPCV | practice WF 2025 | practice CPCV | quali WF 2025 | quali CPCV |
|---|---|---|---|---|---|---|
| Champion | **0.1272** (M1 sw) | 0.1159 | **0.1267** (M1 sw) | 0.1157 | **0.0960** (B0 grid) | 0.1189 |
| X5 M1 sw, six stages | 0.1272 | 0.1159 | 0.1266 | 0.1157 | 0.0993 | 0.1017 |
| X6 stack M1 + B1 | 0.1273 | 0.1158 | 0.1268 | 0.1156 | 0.0993 | 0.1016 |
| X7 slot score, stagewise | 0.1421 | 0.1337 | 0.2041 | 0.1732 | 0.0905 | 0.1157 |
| **X8 stack M1 + slot** | 0.1269 | 0.1158 | 0.1266 | 0.1162 | **0.0896** | **0.0988** |

**X8 is the first real step after qualifying**: better than the grid on WF 2024-25
(0.1078 vs 0.1111), on the 2025 gate season (0.0896 vs 0.0960) and on every CPCV path
(median 0.0986 vs 0.1190, 7 of 7 paths). It still fails gate_v2: over 24 races the 95%
interval of the 2025 gain, -0.0064 [-0.0196, +0.0071], crosses 0, so the grid stays the
champion. Before the weekend and after practice the gains are 0.0001-0.0003: noise.
Why it works: M1 knows form and car pace, the slot score knows the starting order, and
the stack learns the mix; the stagewise temperatures then sharpen the front.

