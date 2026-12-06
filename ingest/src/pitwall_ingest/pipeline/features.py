"""Model-ready feature tables.

* ``kalman_observations`` — one row per clean lap: the observation
  (``normalized_s``) plus a per-stint noise estimate (``obs_noise_s``) to use
  as the measurement variance R in a lap-by-lap Kalman filter of latent pace.
* ``plackett_luce_races`` — one row per driver per race with the observed
  finishing order and pace covariates. ``plackett_luce_rankings`` (JSON)
  lists the classified order per race, which is what a Plackett-Luce
  likelihood consumes directly.

Licence tags are carried per row: a driver's row is commercial only if every
input that fed it (results + that driver's laps + weather) was.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from pitwall_ingest.licensing import LICENSE_COLUMNS, LicenseTag, apply_tag, merge_tags
from pitwall_ingest.schemas import KALMAN_OBS, PL_RACES, conform

RACE = ["season", "round"]


def _row_tag(r: pd.Series) -> LicenseTag:
    return LicenseTag(
        source_name=str(r["source_name"]),
        license_type=str(r["license_type"]),
        commercial_allowed=bool(r["commercial_allowed"]),
        attribution_text=str(r["attribution_text"]),
    )


def build_kalman_obs(laps_clean: pd.DataFrame) -> pd.DataFrame:
    if laps_clean.empty:
        return conform(pd.DataFrame(columns=KALMAN_OBS.names), KALMAN_OBS)
    m = laps_clean["is_clean"] & laps_clean["normalized_s"].notna()
    keep = [*KALMAN_OBS.names, "air_temp_c", "track_temp_proxy_c", "wind_speed_ms", "precip_mm_h", "position"]
    cols = [c for c in keep if c in laps_clean.columns]
    out = laps_clean.loc[m, cols].sort_values(["season", "round", "session", "driver", "lap_number"])
    return conform(out.reset_index(drop=True), KALMAN_OBS)


def build_pl_table(laps_clean: pd.DataFrame, results: pd.DataFrame) -> pd.DataFrame:
    """Join classified results with per-driver pace summaries."""
    race_laps = laps_clean[laps_clean["session"] == "R"] if len(laps_clean) else laps_clean
    if len(race_laps):
        clean = race_laps[race_laps["is_clean"]]
        pace = clean.groupby([*RACE, "driver"]).agg(
            pace_median_s=("normalized_s", "median"),
            n_clean_laps=("normalized_s", "count"),
        )
        stints = race_laps.groupby([*RACE, "driver"])["stint_id"].max().rename("n_stints")
        wx = race_laps.groupby([*RACE, "driver"]).agg(
            mean_air_temp_c=("air_temp_c", "mean"),
            rain_fraction=("precip_mm_h", lambda s: float((s.fillna(0) > 0.1).mean())),
        )
        feats = pace.join(stints, how="outer").join(wx, how="outer").reset_index()
        feats["pace_rank"] = feats.groupby(RACE)["pace_median_s"].rank(method="min")
        lap_tags = {
            k: merge_tags(_row_tag(r) for _, r in g[list(LICENSE_COLUMNS)].drop_duplicates().iterrows())
            for k, g in race_laps.groupby([*RACE, "driver"])
        }
    else:
        feats = pd.DataFrame(columns=[*RACE, "driver"])
        lap_tags = {}

    if results.empty:
        base = feats.copy()
        for c in ("team", "grid", "finish_position", "status"):
            base[c] = np.nan
        base["classified"] = False
        base_tags = {}
    else:
        base = results.merge(feats, on=[*RACE, "driver"], how="left")
        base_tags = {
            (r["season"], r["round"], r["driver"]): _row_tag(r) for _, r in results.iterrows()
        }

    rows = []
    for _, r in base.iterrows():
        key = (r["season"], r["round"], r["driver"])
        tags = [t for t in (base_tags.get(key), lap_tags.get(key)) if t is not None]
        tag = merge_tags(tags)
        rec = r.drop(labels=[c for c in LICENSE_COLUMNS if c in r.index]).to_dict()
        rec.update({c: v for c, v in zip(LICENSE_COLUMNS, (tag.source_name, tag.license_type, tag.commercial_allowed, tag.attribution_text))})
        rows.append(rec)
    out = pd.DataFrame(rows)
    if out.empty:
        return conform(pd.DataFrame(columns=PL_RACES.names), PL_RACES)
    for c in ("n_clean_laps", "n_stints"):
        col = out[c] if c in out else pd.Series(0, index=out.index)
        out[c] = pd.to_numeric(col, errors="coerce").fillna(0).astype(int)
    out = out.sort_values([*RACE, "finish_position", "grid"], na_position="last")
    return conform(out.reset_index(drop=True), PL_RACES)


def pl_rankings(pl: pd.DataFrame) -> list[dict]:
    out = []
    for (season, rnd), g in pl.groupby(RACE):
        fin = g[g["classified"]].sort_values("finish_position")
        tag = merge_tags(_row_tag(r) for _, r in g[list(LICENSE_COLUMNS)].drop_duplicates().iterrows())
        out.append(
            {
                "season": int(season),
                "round": int(rnd),
                "ranking": fin["driver"].tolist(),
                "not_classified": g.loc[~g["classified"], "driver"].tolist(),
                "license": tag.to_dict(),
            }
        )
    return out


__all__ = ["build_kalman_obs", "build_pl_table", "pl_rankings", "apply_tag"]
