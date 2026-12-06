"""Licence-carrying artifact storage (Parquet + JSON).

Each table is written as:

* ``<name>.parquet`` with the four licence columns on every row and a
  ``pitwall.license`` key in the Parquet schema metadata, and
* ``<name>.license.json`` sidecar (human-readable, also used by the
  dashboard without loading the table).

Layout under the data root::

    raw/<source>/<season>/r<round>_<session>/<table>.parquet
    clean/<mode>/<season>/r<round>_<session>/laps_clean.parquet   mode = all | commercial
    export/<mode>/{kalman_observations,plackett_luce_races}.{parquet,json}
    state/manifest.json, state/sync_log.jsonl
"""

from __future__ import annotations

import io
import json
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

from pitwall_ingest.cache import atomic_write_bytes, atomic_write_json
from pitwall_ingest.licensing import (
    LICENSE_COLUMNS,
    LicenseTag,
    LicenseViolation,
    merge_tags,
    tags_in_frame,
)

META_KEY = b"pitwall.license"


def tag_from_frame(df: pd.DataFrame) -> LicenseTag:
    """File-level tag = merge of every distinct row tag."""
    recs = tags_in_frame(df)
    if not recs:
        raise LicenseViolation("cannot derive a file-level licence from an empty table")
    return merge_tags(
        LicenseTag(
            source_name=r["source_name"],
            license_type=r["license_type"],
            commercial_allowed=bool(r["commercial_allowed"]),
            attribution_text=r["attribution_text"],
        )
        for r in recs
    )


@dataclass
class ArtifactStore:
    root: Path

    def __post_init__(self) -> None:
        self.root = Path(self.root)

    # paths ---------------------------------------------------------------
    def raw_dir(self, source: str, season: int, rnd: int, session: str) -> Path:
        return self.root / "raw" / source / str(season) / f"r{rnd:02d}_{session}"

    def clean_dir(self, mode: str, season: int, rnd: int, session: str) -> Path:
        return self.root / "clean" / mode / str(season) / f"r{rnd:02d}_{session}"

    def export_dir(self, mode: str) -> Path:
        return self.root / "export" / mode

    @property
    def state_dir(self) -> Path:
        return self.root / "state"

    # write ---------------------------------------------------------------
    def write_table(
        self,
        df: pd.DataFrame,
        path: Path,
        *,
        tag: LicenseTag | None = None,
        extra_meta: dict | None = None,
        fmt: str = "parquet",
    ) -> Path:
        missing = [c for c in LICENSE_COLUMNS if c not in df.columns]
        if missing:
            raise LicenseViolation(f"refusing to write untagged table {path}: missing {missing}")
        file_tag = tag or tag_from_frame(df)
        meta = {
            "license": file_tag.to_dict(),
            "row_tags": tags_in_frame(df),
            "rows": int(len(df)),
            "written_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            **(extra_meta or {}),
        }
        path = Path(path)
        if fmt == "parquet":
            table = pa.Table.from_pandas(df, preserve_index=False)
            md = dict(table.schema.metadata or {})
            md[META_KEY] = json.dumps(meta, default=str).encode()
            table = table.replace_schema_metadata(md)
            buf = io.BytesIO()
            pq.write_table(table, buf, compression="zstd")
            atomic_write_bytes(path, buf.getvalue())
        elif fmt == "json":
            payload = {
                "_license": meta,
                "rows": json.loads(df.to_json(orient="records", date_format="iso")),
            }
            atomic_write_json(path, payload)
        else:
            raise ValueError(fmt)
        atomic_write_json(path.with_name(path.stem + ".license.json"), meta)
        return path

    # read ----------------------------------------------------------------
    @staticmethod
    def read_meta(path: Path) -> dict:
        path = Path(path)
        side = path.with_name(path.stem + ".license.json")
        if path.suffix == ".parquet":
            md = pq.read_schema(path).metadata or {}
            if META_KEY in md:
                return json.loads(md[META_KEY])
        elif path.suffix == ".json" and path.exists():
            data = json.loads(path.read_text())
            if isinstance(data, dict) and "_license" in data:
                return data["_license"]
        if side.exists():
            return json.loads(side.read_text())
        raise LicenseViolation(f"{path} has no licence metadata")

    @staticmethod
    def read_table(path: Path) -> pd.DataFrame:
        path = Path(path)
        if path.suffix == ".parquet":
            return pd.read_parquet(path)
        data = json.loads(path.read_text())
        rows = data["rows"] if isinstance(data, dict) else data
        return pd.DataFrame(rows)

    def iter_tables(self, *parts: str, pattern: str = "*.parquet") -> Iterable[Path]:
        base = self.root.joinpath(*parts)
        if not base.exists():
            return []
        return sorted(p for p in base.rglob(pattern) if not p.name.startswith("."))
