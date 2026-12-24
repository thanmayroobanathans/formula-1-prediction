# Phases 19-38 handoff

## What was built
- Nine new prediction candidates (families H1, R1, G1, PF1, T1, E1, D1, S1, V1), all
  registered in `pipeline.model_factories` and selectable with `--models`.
- Conformal ranges (25), CVaR risk (26), the 2026 final workflow and release (30),
  driver availability (31), in-race probabilities (32), the strategy Monte Carlo and
  its 7-billion-race workflow (33), and five physics models (34-38).

## How it is validated
- Offline: `tests/test_phase19_29.py` (including a leakage test: changing a race's
  result never changes that race's own ratings), `tests/test_phase25_33.py`,
  `tests/test_phase34_38_physics.py` (textbook answers).
- Real data: `train.yml` job `validate-p19` (27 jobs: 9 candidates x 3 moments, embargo 10,
  walk-forward 2024-2025 + CPCV), merged into `reports/validation.md` and gated with
  gate_v2 against the champion. Not run yet at the time of writing: the results arrive
  with the next scheduled or manual `train` run.

## Decision rule (unchanged)
A candidate goes into `reports/final_config.json` only if gate_v2 passes; otherwise write
it up in `lab/phase<N>_<name>.md` with the numbers and leave the champion alone.

## Order of operations from here
1. Merge, then run `train` (manual: phase19 = true) and read `reports/validation.md`.
2. Run `final-2026` once (type FINAL). This uses up 2026 as a test set and releases it.
3. Run `strategy-mc` for the Phase 33 report (default 7,000,000,000 races).

## Known limits
- The strategy simulator's tyre numbers are generic, not fitted per circuit; the Phase 36
  tyre model can supply per-stint deltas but is not fitted to real data yet.
- The in-race model needs a lap table (OpenF1 historical position + intervals after a
  race; the live feed is paid), so "live" means replay or a manual feed.
- Physics models are 2D/point-mass/linear where real teams use 3D CFD, multibody
  dynamics and full FE; they are for learning and quick what-ifs.
