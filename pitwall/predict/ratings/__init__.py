"""Rating systems (Phases 19-22, 28, 29), each usable as a RaceModel through RatingModel."""
from .base import (
    RATING_FEATURES, EwmaOffset, RaceContext, RatingModel, RatingSystem, rate_history,
    result_score,
)
from .circuit import CircuitShrinkage
from .garch import GarchForm, fit_garch
from .glicko import Glicko2
from .gp import GaussianProcessForm, gp_posterior
from .hmm import HMMRegimes
from .particle import ParticleFilterPace

RATING_MODELS = {
    "H1 HMM regime": HMMRegimes,          # Phase 19
    "R1 Glicko-2": Glicko2,               # Phase 20
    "G1 GP pace": GaussianProcessForm,    # Phase 21
    "PF1 particle": ParticleFilterPace,   # Phase 22
    "S1 circuit EB": CircuitShrinkage,    # Phase 28
    "V1 GARCH": GarchForm,                # Phase 29
}


def rating_model(name: str, **kwargs: object) -> RatingModel:
    """The RatingModel for one of RATING_MODELS (kwargs go to the rating system)."""
    system = RATING_MODELS[name]
    return RatingModel(lambda: system(**kwargs), name)  # type: ignore[arg-type]


__all__ = ["RATING_FEATURES", "RATING_MODELS", "CircuitShrinkage", "EwmaOffset", "GarchForm",
           "GaussianProcessForm", "Glicko2", "HMMRegimes", "ParticleFilterPace",
           "RaceContext", "RatingModel", "RatingSystem", "fit_garch", "gp_posterior",
           "rate_history", "rating_model", "result_score"]
