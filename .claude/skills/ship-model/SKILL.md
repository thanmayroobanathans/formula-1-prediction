---
name: ship-model
description: Validate a challenger model against the live model with the gate, and change reports/final_config.json only if it passes.
disable-model-invocation: true
---

# Ship a model

Arguments: the challenger model name (e.g. `B3 XGBoost`) and the moment (`pre`, `practice` or `quali`).

1. Read `reports/final_config.json`: the incumbent for that moment is `moments.<moment>.models`.
2. Validate both on the same data:
   `python -m pitwall.cli validate --models "<challenger>" "<incumbent>" --moments <moment>`
   (needs a dataset: `python -m pitwall.cli dataset build --from 2018` if none exists).
3. Gate: `python -m pitwall.cli gate "<challenger>" "<incumbent>" --moment <moment>`.
4. If the gate says FAIL: stop. Report the failed checks; `final_config.json` stays as it is.
5. If it says PASS: show the gate output and ask before editing. The protect hook blocks
   `reports/final_config.json` on purpose, so the change is made by the person (or with the
   hook temporarily disabled at their request), with a note naming the gate run.
6. Never touch 2026 results for tuning (LOCKED_SEASONS); never edit `predictions/*.json`.
