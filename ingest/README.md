# pitwall-ingest

License-tagged F1 timing, results and circuit-weather ingestion: the commercial-safe data layer for
[`pitwall-f1`](https://github.com/thanmayroobanathans/formula-1-prediction).

- **Pluggable adapters**: F1DB (CC BY 4.0), Jolpica-F1, FastF1, your own licensed timing feed, and weather from
  local datasets (ERA5) or any paid HTTP API. Free-tier non-commercial endpoints are blocked.
- **A licence on every row**: `source_name`, `license_type`, `commercial_allowed`, `attribution_text`, carried
  through every join, so `commercial_only=True` can be enforced downstream.
- **Stint-aware cleaning**: stint segmentation; SC / VSC / red-flag / pit-in / pit-out / lap-1 / restart and
  statistical outlier filtering; fuel and tyre-age normalisation; lap-level weather alignment.
- **Model-ready outputs**: `kalman_observations` (per-lap pace with noise estimates) and
  `plackett_luce_races` / `plackett_luce_rankings.json`, in Parquet and JSON.
- **Idempotent CLI** with HTTP caching and a fingerprint manifest.
- **Commit-reveal predictions**: paid pre-race outputs stay private; only hashes are public until the embargo ends.
- **Admin dashboard** showing data freshness, licence compliance per source and lap-cleaning diagnostics.

Code is MIT. Data keeps its upstream licence. **Read [`LICENSING.md`](LICENSING.md) before selling anything.**

## Quick start

```bash
pip install -e ".[dev]"          # add [fastf1] for research use, [s3] for a private prediction bucket
pitwall-ingest demo              # offline synthetic run: sync -> clean -> export, both modes
pitwall-ingest --data-dir demo-data serve     # http://127.0.0.1:8077
pytest
```

The demo deliberately includes one **non-commercial** weather source, so you can see the gate work: `all` outputs
use it and become non-commercial; `--commercial-only` outputs skip it.

## Real data

```bash
cp pitwall.example.toml pitwall.toml
pitwall-ingest sources                        # adapters and the licence each one applies
pitwall-ingest sync --season 2025             # F1DB release from GitHub, cached
pitwall-ingest clean --commercial-only        # only commercially licensed inputs
pitwall-ingest export --commercial-only       # data/export/commercial/*
pitwall-ingest verify data/export/commercial/plackett_luce_races.parquet
```

Run any command twice and the second run does nothing. Use `--force` (clean/export) or `--refresh` (sync) to
override.

> **Important:** there is no free, commercially licensed source of lap-by-lap timing. With F1DB alone,
> `--commercial-only` gives race-level Plackett-Luce data but an empty Kalman table. Add a licensed feed
> (`licensed/timing/` + `license.json`) or a Jolpica commercial agreement to get lap features. See LICENSING.md §3.

## Using it from pitwall-f1

```python
from pitwall_ingest import load_artifact

obs = load_artifact("data/export/commercial/kalman_observations.parquet", commercial_only=True)
pl  = load_artifact("data/export/commercial/plackett_luce_races.parquet", commercial_only=True)
```

`load_artifact` checks the file-level licence **and** every row's licence columns, and raises `LicenseViolation`
if either says non-commercial.

### Kalman table (`kalman_observations`)

One row per clean lap. `normalized_s` is the observation (lap time corrected to an empty tank on fresh tyres);
`obs_noise_s` is a robust per-stint noise estimate you can use as measurement noise *R*. Also includes `compound`,
`tyre_age_laps`, `fuel_kg_est` and aligned weather.

### Plackett-Luce tables

`plackett_luce_races` has one row per driver per race: finish position, classification, grid, clean-pace median
and rank, stint count, mean air temperature and rain fraction. `plackett_luce_rankings.json` lists each race's
classified order, the direct input to a Plackett-Luce likelihood.

## Cleaning pipeline

| step | what it does |
| --- | --- |
| stints | New stint after a pit-in, on a pit-out, on a compound change, when tyre life resets, or when the source's stint counter changes. Adds `stint_id`, `stint_lap`, `tyre_age_laps`. |
| filters | First-match `exclusion_reason`: missing_time, deleted, lap1, pit_in, pit_out, red_flag, safety_car, vsc, neutralized_inferred (whole field slow; for sources with no track status), sc_restart, inaccurate, fast_outlier, slow_outlier (>7% off stint median or >12% off session median). Every flag is also kept as an `x_*` column. |
| fuel | Linear burn from `fuel_start_kg` over the scheduled distance; `fuel_corrected_s = lap_time − k·fuel` (race/sprint only). |
| tyres | Per-compound degradation from a within-stint fixed-effects regression (car pace differences don't bias the slope), refitted once after trimming outliers beyond 3·MAD. |
| weather | Lap midpoint sampling. Temperature and humidity interpolated linearly; wind via u/v components; precipitation as the total for the hour ending at each reading; no values beyond `max_gap_hours`. `track_temp_proxy_c` = ERA5 skin temperature, or `air + 0.025·solar` as a stated heuristic. |

All thresholds live in `[cleaning]` in `pitwall.toml`.

## Writing an adapter

```python
from pitwall_ingest.adapters import SourceAdapter, FetchResult, register
from pitwall_ingest.licensing import LicenseTag

@register
class MyFeed(SourceAdapter):
    name, kind = "my_feed", "timing"
    def license_tag(self):
        return LicenseTag("My Feed", "proprietary-commercial", True,
                          "Timing © My Feed, used under licence.", agreement_ref="MF-001")
    def fetch(self, req):
        for rnd in ...:
            yield FetchResult(req.season, rnd, "R", {"laps": self.tagged(df)})
```

Third-party packages can register adapters through the `pitwall_ingest.adapters` entry-point group.

## Predictions: commit and reveal

```bash
pitwall-ingest predict commit pred.json --delete-source   # private sink + public hash
pitwall-ingest predict reveal                             # publishes anything past session_end + embargo
```

The private sink refuses any location inside a repo containing `.pitwall-public` (this repo has one). S3 sinks
need Block Public Access fully on, and git sinks must be confirmed private by the GitHub API.
`scripts/check_no_predictions.py` runs in CI and pre-commit. `.github/workflows/data-and-reveal.yml` runs sync
and reveal on a schedule.

## Dashboard

`pitwall-ingest serve` serves a read-only admin page and JSON API (`/api/freshness`, `/api/compliance`,
`/api/diagnostics`, docs at `/api/docs`). Set `PITWALL_ADMIN_TOKEN` to require a bearer token. Without a token
the server binds only to localhost. Predictions are never served.

## Layout

```
src/pitwall_ingest/
  licensing.py  gate.py  endpoints.py  schemas.py  storage.py  cache.py  config.py
  adapters/     f1db, jolpica, fastf1_adapter, licensed, synthetic_adapter, weather
  pipeline/     stints, filters, normalize, weather_align, features
  runner.py     sync / clean / export orchestration
  predictions.py  commit-reveal vault + private sinks
  api/          FastAPI app + static dashboard
tests/          64 pytest tests (stints, licence gate, schemas, predictions, CLI/API)
```
