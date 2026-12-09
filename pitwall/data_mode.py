"""DATA_MODE: 'open' (the free, non-commercial site; every openly licensed source) or
'commercial' (the paid edition; only sources whose registry entry says commercial=true).

The mode comes from the DATA_MODE environment variable (default 'open'). In commercial
mode the engine behaves as if --licence-clean / --clean-only were given (f1db only, plus
the pitwall-ingest commercial-only filter for this weekend's grid) and refuses any source
the registry (licences/registry.json) does not clear for commercial use.
"""
from __future__ import annotations

import json
import os
from functools import lru_cache
from pathlib import Path
from typing import Any

MODES = ("open", "commercial")
REGISTRY = Path(__file__).resolve().parent.parent / "licences" / "registry.json"


class LicenceError(RuntimeError):
    """A source or asset is not allowed in the current DATA_MODE."""


def data_mode() -> str:
    """The current mode, 'open' unless DATA_MODE says otherwise."""
    mode = os.environ.get("DATA_MODE", "open").strip().lower() or "open"
    if mode not in MODES:
        raise ValueError(f"DATA_MODE must be one of {MODES}, not {mode!r}.")
    return mode


def is_commercial() -> bool:
    return data_mode() == "commercial"


@lru_cache(maxsize=1)
def registry() -> dict[str, dict[str, Any]]:
    """Registry entries by id."""
    entries = json.loads(REGISTRY.read_text(encoding="utf-8"))["entries"]
    return {e["id"]: e for e in entries}


def check_sources(ids: list[str] | tuple[str, ...], mode: str | None = None) -> None:
    """Raise LicenceError if any id is unknown, or not commercial in commercial mode."""
    mode = mode or data_mode()
    table = registry()
    unknown = [i for i in ids if i not in table]
    if unknown:
        raise LicenceError(f"Not in licences/registry.json: {', '.join(unknown)}")
    if mode == "commercial":
        blocked = [i for i in ids if not table[i]["commercial"]]
        if blocked:
            raise LicenceError("DATA_MODE=commercial does not allow: " + ", ".join(
                f"{i} ({table[i]['licence']})" for i in blocked))
