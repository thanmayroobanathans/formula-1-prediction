"""Adapter interface and registry.

An adapter turns one upstream source into canonical tables (see
``schemas.py``) and declares the licence those tables carry. Third-party
packages can add adapters through the ``pitwall_ingest.adapters`` entry-point
group without touching this repo.
"""

from __future__ import annotations

import re
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from importlib.metadata import entry_points
from typing import TYPE_CHECKING, ClassVar, Iterator, Literal

import pandas as pd

from pitwall_ingest.licensing import LicenseTag, apply_tag

if TYPE_CHECKING:  # pragma: no cover
    from pitwall_ingest.cache import HttpCache
    from pitwall_ingest.config import Config

AdapterKind = Literal["reference", "timing", "weather"]


@dataclass(frozen=True)
class SyncRequest:
    season: int
    rounds: tuple[int, ...] | None = None  # None = every round available
    sessions: tuple[str, ...] = ("R",)

    def wants(self, rnd: int) -> bool:
        return self.rounds is None or rnd in self.rounds


@dataclass
class AdapterContext:
    config: "Config"
    cache: "HttpCache"


@dataclass
class FetchResult:
    """Tables for one (season, round, session) partition."""

    season: int
    round: int
    session: str
    tables: dict[str, pd.DataFrame] = field(default_factory=dict)


class SourceAdapter(ABC):
    name: ClassVar[str]
    kind: ClassVar[AdapterKind]
    description: ClassVar[str] = ""

    def __init__(self, settings: dict, ctx: AdapterContext):
        self.settings = settings
        self.ctx = ctx

    @abstractmethod
    def license_tag(self) -> LicenseTag:
        """The licence attached to everything this adapter returns."""

    def fetch(self, req: SyncRequest) -> Iterator[FetchResult]:  # pragma: no cover - abstract-ish
        raise NotImplementedError

    def version_key(self) -> str:
        """Changes when upstream data may have changed (used in idempotency)."""
        return "v1"

    def tagged(self, df: pd.DataFrame) -> pd.DataFrame:
        return apply_tag(df, self.license_tag())


REGISTRY: dict[str, type[SourceAdapter]] = {}


def register(cls: type[SourceAdapter]) -> type[SourceAdapter]:
    if not getattr(cls, "name", None):
        raise TypeError(f"{cls.__name__} needs a `name`")
    REGISTRY[cls.name] = cls
    return cls


def load_plugins() -> None:
    for ep in entry_points(group="pitwall_ingest.adapters"):
        cls = ep.load()
        register(cls)


_SLUG = re.compile(r"[^a-z0-9]+")


def normalize_driver_id(raw: str) -> str:
    """'max_verstappen' / 'Max Verstappen' / 'max-verstappen' -> 'max-verstappen'."""
    return _SLUG.sub("-", str(raw).strip().lower()).strip("-")


def parse_laptime(s: object) -> float | None:
    """'1:35.123' -> 95.123 ; '35.1' -> 35.1 ; '1:02:03.4' -> 3723.4."""
    if s is None or (isinstance(s, float) and pd.isna(s)):
        return None
    txt = str(s).strip()
    if not txt:
        return None
    try:
        parts = [float(p) for p in txt.split(":")]
    except ValueError:
        return None
    total = 0.0
    for p in parts:
        total = total * 60 + p
    return total
