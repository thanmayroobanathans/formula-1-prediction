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

## Rounds 3 and 4 (train run 51788078180) and round 5 (51793357928)

| Model | pre WF 2025 | pre CPCV | practice WF 2025 | practice CPCV | quali WF 2025 | quali CPCV |
|---|---|---|---|---|---|---|
| Champion | 0.1272 (M1 sw) | 0.1159 | 0.1267 (M1 sw) | 0.1157 | 0.0960 (B0 grid) | 0.1189 |
| F1 M1 sw + features L1 | 0.1228 | 0.1139 | **0.1223** | 0.1138 | 0.0850 | 0.0998 |
| F2 B1 sw + L1 | 0.1256 | 0.1141 | 0.1252 | 0.1140 | 0.0853 | 0.1005 |
| F3 T1 + L1 | 0.1277 | 0.1168 | 0.1273 | 0.1167 | **0.0822** | 0.1026 |
| F4 stack M1+B1, L1 | 0.1228 | 0.1138 | 0.1224 | **0.1137** | 0.0850 | 0.0998 |
| G1 M1 sw + L2 | 0.1239 | 0.1162 | 0.1236 | 0.1160 | 0.0879 | 0.1017 |
| G2 B1 sw + L2 | 0.1287 | 0.1160 | 0.1285 | 0.1159 | 0.0886 | 0.1023 |
| G3 LightGBM + L2 | 0.1559 | 0.1458 | 0.1547 | 0.1455 | 0.1259 | 0.1292 |
| G4 T1 + L2 | 0.1302 | 0.1180 | 0.1294 | 0.1188 | 0.0875 | 0.1042 |
| **K1 stack M1 L1 + slot** | **0.1226** | **0.1136** | **0.1223** | 0.1141 | 0.0853 | **0.0996** |
| K2 stack M1 L2 + slot | 0.1235 | 0.1156 | 0.1237 | 0.1163 | 0.0882 | 0.1016 |
| K3 stack M1+B1+slot | 0.1269 | 0.1158 | 0.1267 | 0.1161 | 0.0895 | 0.0989 |
| K4 X8 with six stages | 0.1269 | 0.1158 | 0.1266 | 0.1162 | 0.0896 | 0.0988 |

- **The level-1 features are the biggest gain of the whole project so far**: about
  -0.0045 win LL before the weekend and after practice (0.1272 -> 0.1226) and -0.011
  after qualifying (0.0960 -> 0.0850), on both validations.
- Level 2 (places gained, consistency, season share, title gap, grid x passing) makes
  things worse than level 1 alone: too many weak columns for ~200 training races.
- LightGBM ranks far behind (0.156): the trees overfit at this data size.
- Gate not run: rounds 3+ use a rebuilt dataset (new columns, new data hash), so the
  B0 and M1 runs logged on the old dataset cannot be paired with them. Round 6 re-runs
  B0 grid slot and M1 stagewise on the same dataset so gate_v2 can judge K1/F1/F3.

## Round 6 (run 51819146268)
References B0 grid slot and M1 stagewise on the new dataset; L1 stack of M1 L1 + B1 L1 +
slot; L2 K1 with six stages; L3 T1 Thurstonian noise on the K1 stack.

| model | pre WF 2025 | pre CPCV | practice WF 2025 | practice CPCV | quali WF 2025 |
|---|---|---|---|---|---|
| L3 T1 on K1 stack | **0.1201** | 0.1141 | **0.1200** | 0.1151 | 0.0829 |
| K1 stack M1ext+slot | 0.1226 | 0.1136 | 0.1223 | | |
| F3 T1+ext (quali) | | | | | **0.0822** |
| champions (M1 stagewise / B0 grid slot) | 0.1272 | | 0.1267 | | 0.0960 |

gate_v2 (run locally from the logged per-race losses, same dataset hash):
- L3 vs M1 stagewise, pre: win CI -0.0071 [-0.0121, -0.0023] passes; podium CI
  -0.0072 [-0.0173, +0.0032] crosses 0, fails; CPCV better on 7 of 7 paths.
- L3 vs M1 stagewise, practice: win passes, podium fails, CPCV 5 of 7.
- F3 vs B0 grid slot, quali: win CI -0.0138 [-0.0227, -0.0047] passes; podium fails;
  CPCV 7 of 7. K1 quali: win passes, podium fails.
No promotion: the podium interval is the bottleneck.

## Round 7 (run 52499778106)
Two directions, one at a time on top of what works:
- Race pace (feature level 3 = level 1 + four features, F1DB CC BY 4.0, every season):
  driver_race_pace_5 (gap to the winner, % of race time; laps down x lap share),
  driver_fastlap_gap_5 (own fastest lap vs the race's), team_race_pace_5 and
  team_fastlap_gap_5 (best car). All past-only (tests/test_cross.py). Correlation with
  the finish on 2018-2026 rows: about 0.6. Idea from the race-replay work (lap times).
- Podium calibration of L3: N4 finer Thurstone noise grid (7 sigmas x 5 rhos), N5 the same
  with the podium log likelihood weighted 2x when tuning.
Models: N1 stack M1ext3+slot, N2 T1 on N1 stack, N3 T1+ext3, N4 L3 fine noise,
N5 L3 podium tuned; references B0 grid slot, M1 stagewise, K1, L3, F3 (new dataset hash).

Results, walk-forward 2025 win log loss (podium in brackets), CPCV win median:

| model | pre | pre CPCV | practice | quali |
|---|---|---|---|---|
| L3 T1 on K1 stack (round 6, rerun) | **0.1201** (0.2336) | 0.1140 | **0.1200** | 0.0829 |
| N2 T1 on N1 stack (level 3) | 0.1209 (0.2358) | 0.1143 | 0.1209 | 0.0832 |
| N5 L3 podium tuned | 0.1232 (0.2379) | 0.1140 | 0.1232 | 0.0854 |
| N4 L3 fine noise | 0.1236 (0.2382) | 0.1145 | 0.1230 | 0.0838 |
| N3 T1+ext3 | 0.1289 | 0.1159 | 0.1263 | 0.0843 |
| N1 stack M1ext3+slot | 0.1238 | 0.1139 | 0.1235 | 0.0866 |
| F3 T1+ext (quali best) | | | | **0.0822** |
| champions M1 stagewise / B0 grid slot | 0.1272 (0.2408) | 0.1159 | 0.1266 | 0.0960 |

- Race pace (level 3) did not help: N2 is a little worse than L3 at every moment. The
  four features are strongly tied to the finish (about 0.6) but say what level 1 already
  says (recent finishes and grids). Level 1 stays the feature set.
- A finer noise grid (N4) and podium-weighted tuning (N5) are worse on 2025: with 35
  settings the tuning on a quarter of the training races overfits.
- gate_v2 against the champions, same dataset hash: L3 passes the win CI (pre -0.0071
  [-0.0121, -0.0023], practice -0.0067 [-0.0121, -0.0017]) and CPCV (7/7, 5/7) but fails
  the podium CI again (pre -0.0071 [-0.0173, +0.0034]). N2 the same pattern. F3, L3 and N4
  at quali pass win and CPCV, fail podium. No promotion.

## Round 8 (run 52512119378)
The podium interval is what blocks L3. Steadier noise tuning, one change at a time:
P1 Thurstone on the wider L1 stack (M1 L1 + B1 L1 + slot); P2 L3 tuned on 40% of the
training races instead of 25%; P3 L3 with 10,000 tuning simulations instead of 3,000.
References L3, M1 stagewise, B0 grid slot (same dataset as round 7).

Results, walk-forward 2025 win log loss (podium), CPCV win median:

| model | pre | pre CPCV | practice | quali |
|---|---|---|---|---|
| P1 T1 on L1 stack | **0.1200** (0.2337) | 0.1139 | **0.1191** | 0.0827 |
| L3 T1 on K1 stack | 0.1201 (0.2336) | 0.1140 | 0.1200 | 0.0829 |
| P3 L3 tune 10k sims | 0.1206 (0.2339) | 0.1140 | 0.1202 | **0.0824** |
| P2 L3 holdout 0.4 | 0.1228 (0.2427) | 0.1160 | 0.1219 | 0.0830 |
| M1 stagewise / B0 grid slot | 0.1272 (0.2408) | 0.1159 | 0.1266 | 0.0960 |

gate_v2: P1 and P3 pass the win CI (P1 pre -0.0072 [-0.0122, -0.0024], practice -0.0076
[-0.0129, -0.0026]) and CPCV, and fail the podium CI exactly like L3 (P1 pre -0.0071
[-0.0171, +0.0032]). At quali, P3 and P1 pass win and CPCV, fail podium. No promotion.

What the last three rounds say: every Thurstone-on-stack model gains about 0.007 in
podium log loss on 2025, every time, and the 24-race interval is about +-0.010 wide.
The gain is steady but too small to clear a 95% interval on one season. Changing the
noise tuning moves nothing; only a clearly bigger podium gain would pass.

## Round 9 (run 52537384449)
Less Monte Carlo noise in P1's podium chances (team-shared noise is already in T1 via
rho): Q1 P1 with 40,000 final simulations instead of the default, Q2 the same plus 10,000
tuning simulations. References P1, M1 stagewise, B0 grid slot.

Results (WF 2025 win, podium in brackets; CPCV win median):

| model | pre | pre CPCV | practice | quali |
|---|---|---|---|---|
| Q1 P1 40k sims | 0.1200 (0.2341) | 0.1138 | 0.1191 | 0.0824 |
| P1 T1 on L1 stack | 0.1200 (0.2337) | 0.1139 | 0.1191 | 0.0827 |
| Q2 P1 40k sims tune 10k | 0.1205 (0.2344) | 0.1142 | 0.1202 | **0.0819** |

More simulations change nothing: the Monte Carlo noise was already small. Gates as before:
win CI and CPCV pass, podium CI fails (Q1 pre -0.0067 [-0.0169, +0.0037]). No promotion.

## Round 10 (run 52568841722)
A different kind of change: average two model families that make different mistakes.
R1 is a 50/50 mix of P1 (Thurstone noise on the L1 stack) and K1 (stagewise
Plackett-Luce on the K1 stack); R2 the same at 70/30. References P1, K1, M1 stagewise,
B0 grid slot.

Results (WF 2025 win, podium in brackets; CPCV win median):

| model | pre | pre CPCV | practice | quali |
|---|---|---|---|---|
| R2 mix P1 0.7+K1 | 0.1208 (0.2340) | 0.1134 | 0.1200 | 0.0834 (0.1997) |
| R1 mix P1+K1 | 0.1212 (0.2348) | **0.1133** | 0.1207 | 0.0839 (**0.1995**) |
| P1 T1 on L1 stack | **0.1200** (0.2337) | 0.1139 | **0.1191** | **0.0827** (0.2054) |
| K1 stack M1ext+slot | 0.1226 (0.2383) | 0.1136 | 0.1223 | 0.0853 |

Mixing two families did what it should for the gate: the podium interval got narrower
(R1 pre -0.0060 [-0.0135, +0.0009], R2 pre -0.0068 [-0.0151, +0.0011]; before about
+-0.010) and the best CPCV so far; the mean gain is a little smaller. Still a fail on the
podium CI, by a hair. No promotion.

## Round 11 (run 52593965813)
A third family member in the mix: F3 (Thurstone on the logistic L1 base). S1 equal
thirds of P1, K1, F3; S2 half P1, a quarter each K1 and F3. References P1, R1, M1
stagewise, B0 grid slot.

Results (WF 2025 win, podium in brackets; CPCV win median):

| model | pre | pre CPCV | practice | quali |
|---|---|---|---|---|
| S2 mix P1 0.5+K1+F3 | 0.1221 (0.2365) | 0.1136 | 0.1215 | 0.0831 (0.1998) |
| S1 mix P1+K1+F3 | 0.1229 (0.2379) | 0.1137 | 0.1224 | 0.0832 (**0.1994**) |
| R1 mix P1+K1 (round 10) | 0.1212 (0.2348) | **0.1133** | 0.1206 | 0.0839 (0.1995) |
| P1 T1 on L1 stack | **0.1200** (0.2337) | 0.1139 | **0.1191** | **0.0827** |

F3 is the weakest member before qualifying, and adding it pulls the mixes back: S1/S2 now
fail the win CI too at pre and practice (S2 pre -0.0051 [-0.0107, +0.0005]). At quali the
three-way mixes pass win and CPCV, fail podium as before. No promotion.

## Round 12 (run 52620650331)
Back to two families, which worked best: T1 = 0.8 P1 + 0.2 K1 (lighter K1 share than R2),
T2 = 0.7 L3 + 0.3 K1 (L3 instead of P1 on the Thurstone side). References P1, R2,
M1 stagewise, B0 grid slot. If neither clears the podium CI, the remaining ideas are
small; the next real step would be more evidence (2026 enters the gate once it unlocks).

Results (WF 2025 win, podium in brackets; CPCV win median):

| model | pre | pre CPCV | practice | quali |
|---|---|---|---|---|
| T1 mix P1 0.8+K1 | 0.1205 (0.2337) | 0.1135 | 0.1197 | 0.0832 (0.2002) |
| T2 mix L3 0.7+K1 | 0.1208 (0.2339) | 0.1136 | 0.1206 | 0.0835 (**0.1992**) |
| R2 mix P1 0.7+K1 | 0.1207 (0.2340) | **0.1134** | 0.1200 | 0.0834 |
| P1 T1 on L1 stack | **0.1200** (0.2337) | 0.1139 | **0.1191** | **0.0827** |

Same picture: win CI and CPCV pass everywhere, podium CI fails by 0.001-0.002 before the
weekend (T2 pre -0.0069 [-0.0152, +0.0011]) and by more after quali. No promotion.

## Where the loop stands (after 12 rounds)
The best models beat the champions by about 0.007 win log loss before the weekend and
0.013 after quali, steadily, on every check except the podium interval, which a 24-race
season cannot narrow enough. What is left to try is small (more weights, more mixes) and
each try raises the number of trials the deflated test has to allow for. Paused here,
waiting for the owner to decide whether to keep going.
