# Before you take money: licensing and risk

*Engineering notes, not legal advice. Talk to a lawyer and a CA before launch.*

## 1. Data licences block a paid launch today
| Source | Licence | Paid use |
|---|---|---|
| OpenF1 | CC BY-NC-SA 4.0 | **Non-commercial.** Needs written permission, or drop it. |
| Open-Meteo (free tier) | non-commercial | Needs their paid plan, or another weather source. |
| Jolpica / Ergast | check current terms | Verify before launch. |
| f1db | CC BY 4.0 | OK with attribution. |

`fan_publish` **fails closed**: it refuses to send anything until `PITWALL_LICENCE_CLEARED`
(repo variable) lists every source the snapshots depend on (`openf1`, `open-meteo`). Every
snapshot carries a `licence` block naming those sources. Do not set the variable until you
hold the permission in writing.

## 2. Paid content is public in this repo
`predictions/*.json` and the GitHub Pages site are public. Anyone can read the same numbers a
pass sells. Options (pick before launch):
- **Commit–reveal (built in):** the paid snapshot goes to Supabase only; the free snapshot carries
  `integrity.record_sha256`. The public record appears after the race (Supabase reveals paid rows
  a day after `race_start`; the public repo stays the post-race archive). What you sell is the
  *pre-race* view, the what-if tool and convenience.
- Move prediction records for the current weekend to a private repo until race day.
Until one is done, a pass sells convenience, not exclusivity. Say so in the sales copy.

## 3. Honesty rules the product keeps
- After qualifying the live model is the grid-slot baseline (B0). The scorecard shows
  "same as the baseline" rather than hiding it. Do not market it as beating the grid.
- What-if coefficients are **assumed, not fitted** and are labelled as such in the UI.
- Tyre-degradation takeaways are not produced yet; the card lists them as "not yet measured".
- Intervals are Monte Carlo error only; model uncertainty is stated as not estimated.

## 4. India / business checklist
- **No betting content.** Real-money betting on outcomes is restricted in India; the repo's
  market and paper-trading modules are deliberately excluded from this app. Keep odds-comparison,
  "value bet" and bookmaker language out.
- Razorpay needs business KYC; GST registration/collection depends on your turnover and
  digital-service rules: ask a CA.
- "Formula 1", team and driver names/logos are trademarks. The app uses names descriptively and
  says it is unaffiliated; use no logos. Get advice if you grow.
- Privacy policy, terms, refund policy pages are required by payment gateways.
