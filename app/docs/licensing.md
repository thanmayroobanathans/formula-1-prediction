# Licensing: why this is a non-commercial preview

*Engineering notes, not legal advice. Talk to a lawyer and a CA before launch.*

**Status:** commercial use is NOT approved. This repo contains no payment, entitlement or paywall code, and none will be added without explicit permission.

## 1. Data licences block any commercial use today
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

## 2. Public by design
The preview publishes only the open-source engine's public records. The "preview pass" is a UI toggle, not a security boundary: do not treat the example `.paid.json` files as protected.

## 3. Honesty rules the product keeps
- After qualifying the live model is the grid-slot baseline (B0). The scorecard shows
  "same as the baseline" rather than hiding it. Do not market it as beating the grid.
- What-if coefficients are **assumed, not fitted** and are labelled as such in the UI.
- Tyre-degradation takeaways are not produced yet; the card lists them as "not yet measured".
- Intervals are Monte Carlo error only; model uncertainty is stated as not estimated.

## 4. If commercial use is ever pursued
Needs an explicit decision first: written data permissions, a lawyer/CA (tax, trademarks, payment-gateway KYC), and new code for payments and access control. `fan_publish.py` is the parked safety gate for that day. It fails closed unless `PITWALL_LICENCE_CLEARED` lists the sources. No betting content, ever.
