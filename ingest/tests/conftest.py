from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from pitwall_ingest.licensing import LicenseTag, apply_tag
from pitwall_ingest.schemas import LAPS_RAW, conform
from pitwall_ingest.synthetic import SyntheticRace, generate

CC0 = LicenseTag("pitwall synthetic", "synthetic-CC0-1.0", True, "Synthetic (CC0).")
CCBY = LicenseTag("F1DB", "CC-BY-4.0", True, "F1DB, CC BY 4.0.")
NC = LicenseTag("Jolpica-F1", "CC-BY-NC-SA-4.0", False, "Jolpica, CC BY-NC-SA 4.0.")


@pytest.fixture
def race():
    return generate(SyntheticRace(seed=11))


@pytest.fixture
def raw_laps(race):
    return conform(apply_tag(race["laps"], CC0), LAPS_RAW)


def make_laps(rows: list[dict], tag: LicenseTag = CC0) -> pd.DataFrame:
    """Small hand-written lap tables; defaults fill the boring columns."""
    base = {
        "season": 2026, "round": 1, "session": "R", "driver": "d1", "team": "t",
        "position": np.nan, "compound": None, "tyre_life": np.nan, "stint": np.nan,
        "pit_in": False, "pit_out": False, "track_status": "1", "deleted": False,
        "is_accurate": True, "lap_start_utc": pd.NaT,
    }
    df = pd.DataFrame([{**base, **r} for r in rows])
    return conform(apply_tag(df, tag), LAPS_RAW)
