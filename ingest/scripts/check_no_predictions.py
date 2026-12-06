#!/usr/bin/env python3
"""Fail if an unrevealed prediction is tracked in this (public) repo.

Run in CI and as a pre-commit hook. A file is a leak if it contains
"kind": "pitwall.prediction" anywhere outside the public history dir, or if it
sits under a predictions/ directory.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ALLOWED_PREFIX = "public/history/"


def tracked_files() -> list[str]:
    out = subprocess.run(["git", "ls-files", "-z"], capture_output=True, text=True, check=True).stdout
    return [f for f in out.split("\0") if f]


def main() -> int:
    leaks = []
    for f in tracked_files():
        if f.startswith(ALLOWED_PREFIX):
            continue
        if "/predictions/" in f"/{f}" and f.endswith(".json"):
            leaks.append(f"{f}: under a predictions/ directory")
            continue
        p = Path(f)
        if p.suffix == ".json" and p.is_file() and p.stat().st_size < 5_000_000:
            if '"kind":"pitwall.prediction"' in p.read_text(errors="ignore").replace(" ", ""):
                leaks.append(f"{f}: contains an unrevealed prediction")
    if leaks:
        print("Prediction leak check FAILED:\n  " + "\n  ".join(leaks), file=sys.stderr)
        return 1
    print("no unrevealed predictions tracked")
    return 0


if __name__ == "__main__":
    sys.exit(main())
