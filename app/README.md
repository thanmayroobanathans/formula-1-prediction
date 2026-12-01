# Pitwall fan preview (open source, non-commercial)

A static, no-backend fan UI over the open-source engine's snapshots. **There are no payments,
accounts or paywall.** The "preview pass" is a local toggle (`?pass=1` or the badge in the top bar)
so the full fan experience can be explored. Commercial features need explicit permission and
data-licence clearance first; see `docs/licensing.md`.

```
pitwall predict ──records──▶ fan_export ──▶ app/web/data/example/<gp>/<session>.{free,paid}.json
                             (JSON Schema,                         │
                              no experiment hashes)                ▼
                                                        app/web (static HTML/JS/CSS)
```
In the free view the browser never requests `*.paid.json`; only the preview pass does.

| Piece | Where |
|---|---|
| Snapshot contract `pitwall.fan-snapshot/1` | `schema/fan-snapshot.schema.json`, `pitwall/predict/fan_export.py` |
| Official starting-grid fixture input | `--features-dir` (`<gp>-quali.json`), `pitwall predict --features-out` |
| Licence gate (parked publisher) | `pitwall/predict/fan_publish.py`: refuses unless `PITWALL_LICENCE_CLEARED` lists every source |
| UI | `web/` (no build step); what-if engine `web/src/whatif.js` |
| Design system | `docs/design-system.md` |

## Run
```bash
cd app && npm test                        # Node: what-if parity, contrast, UI rendering (UI needs playwright)
python3 -m http.server 8765 -d web        # http://localhost:8765/ (free) or /?pass=1 (preview pass)
pytest tests/test_fan_export.py           # Python: schema, leakage, scorecard, licence gate
python -m pitwall.predict.fan_export build --records predictions --out app/web/data/example
```

## Honest limits
What-if coefficients are assumed, not fitted (labelled on screen). After qualifying the model is the
grid-slot baseline, and the scorecard says "same as the baseline". Tyre degradation is "not yet measured".
Intervals are Monte Carlo error only.
