# Pitwall design system

Lauda-style: precise, calm, no decoration. A 1970s timing sheet, not a fan page.

## Tokens (`web/tokens.css`)
| Token | Light | Dark | Use |
|---|---|---|---|
| canvas | `#F4F1EA` parchment | `#111214` | page |
| surface | `#EAE6DC` chalk | `#181A1E` | boards, cards |
| ink | `#111214` | `#EAE6DC` | text |
| rule | `#D5CFC2` | `#2A2D34` | 1px hairlines |
| accent | `#D9231B` vermilion | `#FF5148` | preview-pass badge, win bars, critical alerts |
| amber | `#E08A1E` | same | tachometer: marks, "ASSUMED" labels. Never body text |

Dark vermilion is lifted to `#FF5148` so it clears 4.5:1 on carbon; `tests/tokens.test.mjs` enforces contrast.
No gradients except the hatch used for locked rows.

## Type
- Headers: Barlow Condensed 700, uppercase (condensed grotesque).
- Body: Barlow 400.
- **Every probability, delta, lap time, score:** JetBrains Mono, tabular figures (`.num`), so columns align.

## Components
1. **Hero pit-board card** (`.board`): GP, status pill (`PRE-WEEKEND`, `POST-FP2`, `POST-QUALI`, `FINAL SCORECARD`), stage buttons, top-3 win chance with vermilion bar, then 3–4 takeaways.
2. **Driver probability telemetry table**: Pos, Drv, Win (with bar), Podium, Points, DNF, Exp pos, Δ prev, Pre→FP2→Q. Free view: 3 real rows + hatched LOCKED rows with no data behind them.
3. **What-if panel**: rain, safety-car sliders; grid-penalty steppers post-quali; amber ASSUMED strip; Reset.
4. **Historical scorecard**: per stage favourite, winner's chance, podium hits, log loss vs grid-slot baseline, honest verdict.
5. **Preview-pass note**, and the **Under the hood** `<details>` drawer (model, benchmark, intervals, limits, checks).

```
┌ QATAR GRAND PRIX [POST-QUALI] 2026-11-29 ───────────┐
│ [PRE] [FP2] [QUALI] [SCORECARD]                      │
│ P1 RUS 48.6% │ P2 ANT 19.8% │ P3 NOR 9.3%            │
│ GRID …  WEATHER …  SHIFT …  RETIREMENT RISK …        │
└──────────────────────────────────────────────────────┘
```

## Voice
Direct, numeric, no hype. "RUS +39.0 pts, VER −38.7 pts win chance." Always state what is not known.
