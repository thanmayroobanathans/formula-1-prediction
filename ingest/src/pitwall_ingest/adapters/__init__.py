from pitwall_ingest.adapters.base import (
    REGISTRY,
    AdapterContext,
    FetchResult,
    SourceAdapter,
    SyncRequest,
    load_plugins,
    normalize_driver_id,
    register,
)

# Importing registers the built-ins.
from pitwall_ingest.adapters import f1db, fastf1_adapter, jolpica, licensed, synthetic_adapter  # noqa: F401,E402
from pitwall_ingest.adapters.weather import WEATHER_ADAPTERS, make_weather_adapter  # noqa: E402

__all__ = [
    "REGISTRY",
    "WEATHER_ADAPTERS",
    "AdapterContext",
    "FetchResult",
    "SourceAdapter",
    "SyncRequest",
    "load_plugins",
    "make_weather_adapter",
    "normalize_driver_id",
    "register",
]
