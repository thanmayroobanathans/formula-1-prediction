"""pitwall-ingest: license-tagged F1 data ingestion for pitwall-f1.

Code is MIT-licensed. Data keeps the licence of the source it came from;
every table this package writes carries that licence with it.
"""

from pitwall_ingest.licensing import (
    LICENSE_COLUMNS,
    LicenseGate,
    LicenseTag,
    LicenseViolation,
    merge_tags,
)
from pitwall_ingest.gate import load_artifact

__all__ = [
    "LICENSE_COLUMNS",
    "LicenseGate",
    "LicenseTag",
    "LicenseViolation",
    "load_artifact",
    "merge_tags",
]
__version__ = "0.1.0"
