from pitwall_ingest.pipeline.features import build_kalman_obs, build_pl_table, pl_rankings
from pitwall_ingest.pipeline.filters import CleaningConfig, clean_laps, exclusion_counts
from pitwall_ingest.pipeline.normalize import FuelModel, add_fuel, add_normalized, degradation_table
from pitwall_ingest.pipeline.stints import segment_stints, stint_summary
from pitwall_ingest.pipeline.weather_align import align_weather

__all__ = [
    "CleaningConfig",
    "FuelModel",
    "add_fuel",
    "add_normalized",
    "align_weather",
    "build_kalman_obs",
    "build_pl_table",
    "clean_laps",
    "degradation_table",
    "exclusion_counts",
    "pl_rankings",
    "segment_stints",
    "stint_summary",
]


def process_laps(laps, *, cleaning: CleaningConfig, fuel: FuelModel, total_laps=None,
                 weather=None, weather_tag=None, race_start=None, max_gap_hours=1.5, solar_coeff=0.025):
    """Full lap pipeline: stints -> filters -> fuel -> tyre deg -> weather. Returns (laps, deg)."""
    df = segment_stints(laps)
    df = clean_laps(df, cleaning)
    df = add_fuel(df, total_laps, fuel)
    deg = degradation_table(df)
    df = add_normalized(df, deg)
    df = align_weather(df, weather, weather_tag=weather_tag, race_start=race_start,
                       max_gap_hours=max_gap_hours, solar_coeff=solar_coeff)
    return df, deg
