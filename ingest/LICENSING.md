# Licensing: code vs. data

`pitwall-ingest` keeps two questions separate:

1. **What licence covers this code?** MIT. See [`LICENSE`](LICENSE).
2. **What licence covers the data it moves?** Whatever the *upstream source* says. The MIT licence on this repo
   grants you nothing over third-party data, and running the code does not change a dataset's terms.

> This document explains how the tool tracks licences. It is not legal advice. Terms change: check each source
> yourself before you charge money for anything built on it. Source terms below were checked in December 2026.

---

## 1. Code: MIT

All Python, HTML, CSS and JS in this repository is MIT-licensed. You may use it commercially, fork it, and ship it
inside paid products. Model code in `pitwall-f1` that imports this package can also stay MIT.

## 2. Data: every row carries its licence

Every table written by `pitwall-ingest` (raw, cleaned, exported) has four columns on **every row**:

| column               | meaning                                                                  |
| -------------------- | ------------------------------------------------------------------------ |
| `source_name`        | where the row came from (`F1DB`, `Jolpica-F1`, `Station + F1DB`, …)      |
| `license_type`       | SPDX-style id, or `composite:A+B` when several sources fed one row        |
| `commercial_allowed` | `true` only if **every** contributing source permits commercial use      |
| `attribution_text`   | the notices you must reproduce                                           |

The same information is stored as file-level metadata (`pitwall.license` in the Parquet schema, `_license` in
JSON) and in a `<file>.license.json` sidecar. Exports also include an `ATTRIBUTION.md` with every notice the data
requires.

### Rules the code enforces

- **Unknown means non-commercial.** A tag can only claim `commercial_allowed=true` for a licence listed in
  `KNOWN_LICENSES` (`licensing.py`). Anything else raises `LicenseConsistencyError`.
- **NC licences can't be relabelled.** A `CC-BY-NC-*`, `proprietary-noncommercial` or `personal-use-only` tag that
  claims commercial use is rejected when it is created.
- **Paid feeds need a paper trail.** `proprietary-commercial` requires an `agreement_ref` (contract, plan or
  invoice id).
- **Taint propagates.** Joining a commercial row with a non-commercial one (e.g. CC BY lap data + NC weather)
  produces a non-commercial row.
- **Untagged tables are refused** by the store and the gate.
- **Free-tier endpoints are blocked.** `endpoints.py` blocks hosts that are free only for non-commercial use
  (Open-Meteo's free API hosts, the OpenF1 public API). They appear in the code only on that blocklist; the package
  never calls them.

### Enforcing it downstream (`pitwall-f1`)

```python
from pitwall_ingest import load_artifact

# Raises LicenseViolation if the file metadata OR any row is non-commercial.
pl = load_artifact("data/export/commercial/plackett_luce_races.parquet", commercial_only=True)
```

In production, read only from `export/commercial/` through `load_artifact`, and run
`pitwall-ingest verify <file>` in CI (exit code 2 on violation).

---

## 3. Source by source

| Source | Data licence | Commercial? | Default tag in this tool |
| --- | --- | --- | --- |
| **F1DB** (github.com/f1db/f1db) | CC BY 4.0 | ✅ with attribution | `CC-BY-4.0`, commercial |
| **Jolpica-F1 API** (api.jolpi.ca) | CC BY-NC-SA 4.0; API free for non-commercial use only | ❌ unless you agree terms with the maintainers | `CC-BY-NC-SA-4.0`, non-commercial. Set `commercial_agreement_ref` only if you have an agreement |
| **FastF1** | Library: MIT. Data: Formula 1 live-timing service, no third-party commercial licence | ❌ | `proprietary-noncommercial` |
| **OpenF1 public API** | Personal / non-commercial | ❌ | blocked endpoint |
| **Open-Meteo free API** | Free tier non-commercial (data CC BY 4.0) | ❌ on free hosts; ✅ on paid `customer-*` hosts with a key | free hosts blocked; paid use via `weather.http` |
| **ERA5 / ERA5-Land (Copernicus C3S)** | CC BY 4.0 + Copernicus attribution | ✅ | `Copernicus-CC-BY-4.0` via `weather.local` |
| **Your licensed feed** | Your contract | per contract | read from `licensed/timing/license.json` |
| **Synthetic (this repo)** | CC0 | ✅ | `synthetic-CC0-1.0` |

### What this means in practice

**No free source of lap-by-lap timing allows commercial use.** F1DB gives commercially usable race-level data
(calendar, circuit coordinates, results, grid, pit stops), so a commercial Plackett-Luce model can be trained on
it at no cost. Lap-level features for the Kalman filter (stints, compounds, clean pace) need one of:

- a commercial agreement with Jolpica (then set `sources.jolpica.commercial_agreement_ref`), or
- a licensed timing feed dropped into `licensed/timing/` with a `license.json`.

Until then, `clean --commercial-only` produces race-level outputs and an empty `kalman_observations`. The
dashboard shows which sources were excluded and why. Jolpica and FastF1 still work for research, back-testing and
validating the cleaning pipeline in `all` mode.

For weather, ERA5 extracts from the Copernicus Climate Data Store are free and commercially usable with
attribution. The trade-off is latency (about 5 days) and resolution (0.25°), which is fine for historical
alignment but not for live race-day forecasts.

### Trade marks

F1, FORMULA ONE, FORMULA 1, GRAND PRIX and related marks are trade marks of Formula One Licensing B.V. A data
licence (even CC BY) grants no trade-mark rights. Don't use F1 logos or imply official endorsement. Product names
like "pitwall" are fine; "Official F1 Predictions" is not.

### CC BY-SA and share-alike

`CC-BY-SA-4.0` data counts as commercial, but derived *databases* must be shared under the same licence. Check
whether that suits your product before enabling a BY-SA source.

---

## 4. Predictions: open code, private outputs

Model code is public (MIT). Live pre-race predictions, the paid product, are **never** written to the public repo:

- `pitwall-ingest predict commit pred.json` writes the full prediction to a **private** sink (a local directory
  outside any repo marked public with `.pitwall-public`, an S3 bucket with Block Public Access fully on, or a
  GitHub repo confirmed private through the API). Only a SHA-256 hash goes to the public `commitments.jsonl`.
- `pitwall-ingest predict reveal` publishes a prediction after `session_end + embargo_hours`, checking its hash
  against the public commitment. Anyone can confirm a revealed prediction was made before the race.
- `.gitignore` excludes `predictions/`, and `scripts/check_no_predictions.py` (CI + pre-commit) fails if a
  non-revealed prediction file is ever tracked.

Revealed predictions are your own work. Publish them under any licence you choose. They are model outputs, but if
they embed rows of third-party data, that data keeps its own licence.
