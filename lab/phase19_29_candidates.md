# Phases 19-29: nine new model families (none replaces the champion)

First real-data run: `train` run 51606369120 on branch `phases-19-38` (2026-12-24),
job `validate-p19`, walk-forward 2024-2025 (gate season 2025) and CPCV 2018-2025
(28 splits, 7 paths, embargo 10). Full tables: `reports/validation.md`.

## Numbers (walk-forward win log loss, 2025; lower is better)

| Model | pre | practice | quali |
|---|---|---|---|
| **Champion** (`final_config.json`) | **0.1272** (M1 stagewise) | **0.1267** (M1 stagewise) | **0.0960** (B0 grid slot) |
| B1 logistic (for reference) | 0.1415 | 0.1415 | 0.1235 |
| T1 Thurstone (23) | 0.1354 | 0.1331 | 0.1019 |
| D1 reliability (27) | 0.1411 | 0.1409 | 0.1234 |
| E1 Hedge (24) | 0.1415 | 0.1413 | 0.1236 |
| R1 Glicko-2 (20) | 0.1417 | 0.1416 | 0.1248 |
| V1 GARCH (29) | 0.1423 | 0.1423 | 0.1253 |
| S1 circuit EB (28) | 0.1429 | 0.1429 | 0.1252 |
| PF1 particle (22) | 0.1431 | 0.1430 | 0.1252 |
| G1 GP pace (21) | 0.1448 | 0.1447 | 0.1257 |
| H1 HMM regime (19) | 0.1449 | 0.1448 | 0.1265 |

gate_v2 (against B0 grid slot): every candidate PASSES after practice (as every model
except M1-pure and M3 does: B0 is weak there) and FAILS before the weekend and after
qualifying. None beats the champion of any moment, so `final_config.json` is unchanged.

## What we learned
- **T1 Thurstone is the one real gain.** Same B1 scores, only the race-day noise changed
  (Gaussian, team-mates sharing part of it): win log loss 0.1415 -> 0.1354 before the
  weekend, 0.1235 -> 0.1019 after qualifying, and the same on CPCV (0.1293 -> 0.1198
  pre). The noise model matters about as much as the stagewise change of Phase 16.
- **D1 and E1 tie B1.** Better DNF chances barely move win/podium loss; Hedge put most
  weight on B1, so the mixture behaves like B1.
- **The six rating systems lose to B1 by 0.0002-0.0035.** B1's rolling features already
  hold the information a rating adds; the extra columns cost a little variance.
  Glicko-2 is the best of them, HMM the worst (five levels are too coarse).

## What a later phase could try
1. **T1 on top of M1 stagewise** (`ThurstoneModel(base_factory=...)` with the
   stagewise model's scores) - the two gains may add up; this is the obvious next test.
2. Rating systems as *replacements* of B1's rolling features (not additions).
3. T1's sigma/rho grid finer, or fitted per moment on CPCV folds.
Each is a new trial in its family and counts towards the deflation rule.
