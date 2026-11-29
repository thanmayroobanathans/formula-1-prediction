# U1 optimisation (Phase 18)

Slice 1, 144 candidates finished, 24 left. Updated 2026-11-29T11:48:38+00:00. Out-of-sample only: walk-forward 2024-2025; CPCV 2018-2025 for walk-forward passers. Lower loss is better.

## Gate

- Every moment beats the grid on win/podium log loss and Brier, with bootstrap CI < 0 and DM p < 0.05, and CPCV median lower: **not yet**
- Market: not evaluated: no market prices for 2024-2025 in data/markets
- Tests in this run: passed
- **Overall: not passed**

## Best so far: d87b4d4057 (worst-moment win log loss gain +5.33%)

`{"l2": 0.3, "smooth": 3.0, "monotone": true, "decay": null, "archetype": false, "overtake": false}`

| Moment | win LL (U1 / grid) | x grid | win Brier (U1 / grid) | podium LL (U1 / grid) | win LL diff 95% CI | DM p | still missing |
|---|---|---|---|---|---|---|---|
| pre | 0.1366 / 0.1472 | 1.077x | 0.0400 / 0.0433 | 0.2612 / 0.2784 | [-0.0242, +0.0028] | 0.066 | win_logloss: 95% CI upper +0.0028 not below 0; win_logloss: Diebold-Mariano p 0.066 >= 0.05; win_brier: 95% CI upper +0.0010 not below 0; win_brier: Diebold-Mariano p 0.070 >= 0.05 |
| practice | 0.1372 / 0.2044 | 1.490x | 0.0397 / 0.0491 | 0.2635 / 0.4301 | [-0.0938, -0.0386] | 0.000 | - |
| quali | 0.1052 / 0.1111 | 1.056x | 0.0311 / 0.0317 | 0.2251 / 0.2239 | [-0.0161, +0.0057] | 0.147 | podium_logloss not lower (0.2251 vs grid 0.2239); podium_brier not lower (0.0686 vs grid 0.0654); win_logloss: 95% CI upper +0.0057 not below 0; win_logloss: Diebold-Mariano p 0.147 >= 0.05; win_brier: 95% CI upper +0.0029 not below 0; win_brier: Diebold-Mariano p 0.369 >= 0.05 |

## Top candidates

| id | worst-moment gain | config |
|---|---|---|
| d87b4d4057 | +5.33% | `{"l2": 0.3, "smooth": 3.0, "monotone": true, "decay": null, "archetype": false, "overtake": false}` |
| ff666ce5b5 | +4.80% | `{"l2": 3.0, "smooth": 30.0, "monotone": true, "decay": 6.0, "archetype": false, "overtake": false}` |
| 7ce34f076e | +4.80% | `{"l2": 3.0, "smooth": 30.0, "monotone": false, "decay": null, "archetype": false, "overtake": false}` |
| 99e01e079d | +4.74% | `{"l2": 1.0, "smooth": 30.0, "monotone": false, "decay": null, "archetype": false, "overtake": false}` |
| 4a222990a4 | +4.74% | `{"l2": 1.0, "smooth": 30.0, "monotone": true, "decay": 6.0, "archetype": false, "overtake": false}` |
| 99e5d67598 | +4.72% | `{"l2": 0.3, "smooth": 30.0, "monotone": false, "decay": null, "archetype": false, "overtake": false}` |
| 26ce9e4a21 | +4.71% | `{"l2": 3.0, "smooth": 30.0, "monotone": false, "decay": 6.0, "archetype": false, "overtake": false}` |
| ceac533c07 | +4.65% | `{"l2": 1.0, "smooth": 30.0, "monotone": false, "decay": 6.0, "archetype": false, "overtake": false}` |
| fd03093cda | +4.64% | `{"l2": 1.0, "smooth": 3.0, "monotone": true, "decay": null, "archetype": false, "overtake": false}` |
| deba90479a | +4.61% | `{"l2": 0.3, "smooth": 30.0, "monotone": false, "decay": 6.0, "archetype": false, "overtake": false}` |
| fa0743a365 | +4.61% | `{"l2": 3.0, "smooth": 30.0, "monotone": false, "decay": 3.0, "archetype": false, "overtake": true}` |
| fb8fbc9fa1 | +4.49% | `{"l2": 3.0, "smooth": 30.0, "monotone": false, "decay": 3.0, "archetype": false, "overtake": false}` |
| b50194028e | +4.48% | `{"l2": 3.0, "smooth": 30.0, "monotone": false, "decay": 6.0, "archetype": false, "overtake": true}` |
| 86ce92d11d | +4.44% | `{"l2": 3.0, "smooth": 30.0, "monotone": true, "decay": null, "archetype": false, "overtake": false}` |
| 0d25040cc5 | +4.43% | `{"l2": 1.0, "smooth": 30.0, "monotone": false, "decay": 3.0, "archetype": false, "overtake": true}` |
