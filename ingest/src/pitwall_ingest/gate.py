"""Single entry point the prediction engine should use to read artifacts.

    from pitwall_ingest import load_artifact
    df = load_artifact("data/export/commercial/plackett_luce_races.parquet",
                       commercial_only=True)        # raises on any NC row

Two independent checks are applied: the file-level licence metadata and the
per-row licence columns. Both must pass.
"""

from __future__ import annotations

from pathlib import Path
from typing import Literal

import pandas as pd

from pitwall_ingest.licensing import LicenseGate, LicenseTag, LicenseViolation
from pitwall_ingest.storage import ArtifactStore


def load_artifact(
    path: str | Path,
    *,
    commercial_only: bool = True,
    mode: Literal["raise", "drop"] = "raise",
) -> pd.DataFrame:
    path = Path(path)
    meta = ArtifactStore.read_meta(path)
    file_tag = LicenseTag.from_dict(meta["license"])  # re-validates consistency
    if commercial_only and not file_tag.commercial_allowed and mode == "raise":
        raise LicenseViolation(
            f"{path.name}: file licence {file_tag.license_type} from {file_tag.source_name} "
            "is not commercial"
        )
    df = ArtifactStore.read_table(path)
    out, _ = LicenseGate(commercial_only=commercial_only, mode=mode).enforce(df, table=path.name)
    return out
