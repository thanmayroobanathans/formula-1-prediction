"""The final pipeline for Phase 12's CLI and the single 2026 run.

FinalPipeline(config) fits the chosen models on ALL rows of the moment dated before a
race, combines them with ensemble weights fitted on earlier backtest predictions
(`history`), optionally calibrates, and predicts that one race. 2026 races need
final=True. The config lives in reports/final_config.json.
"""
from __future__ import annotations

import datetime as dt
import json
from collections.abc import Callable
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from ..errors import DataNotAvailableError
from . import availability
from .backtest import REPORTS_DIR, check_lock, check_no_future, git_hash, strip_outcomes
from .calibration import apply_platt, fit_platt, fit_temperature, temper
from .ensemble import L2_TO_EQUAL, MIN_TRAIN_RACES, build_stacks, fit_weights, pool
from .models import (
    BayesianModel, CatBoostRanker, GridSlotBaseline, LightGBMRanker, LogisticModel,
    NeuralRanker, RaceSimulator, StagewiseModel, StrengthModel, XGBoostRanker, unified_model,
)
from .models.base import check_consistency, position_matrix, prediction_frame
from .models.cross import (
    FINE_STAGES, MixModel, SlotScores, StackedScores, StagewiseTeamModel,
)
from .models.hedge import HedgeModel
from .models.reliability import ReliabilityModel
from .models.thurstone import FINE_RHOS, FINE_SIGMAS, ThurstoneModel
from .ratings import RATING_MODELS, rating_model

CONFIG_PATH = REPORTS_DIR / "final_config.json"


@dataclass
class MomentChoice:
    """What to run at one moment."""

    models: list[str]
    method: str = "single"     # 'single', 'equal', 'linear' or 'log'
    calibrate: bool = False
    l2: float = L2_TO_EQUAL


@dataclass
class PipelineConfig:
    """The chosen pipeline per moment (saved as JSON)."""

    moments: dict[str, MomentChoice]
    n_seeds: int = 10
    note: str = ""
    extra: dict[str, Any] = field(default_factory=dict)

    def save(self, path: Path | str = CONFIG_PATH) -> Path:
        """Write the config (with a timestamp and git hash)."""
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        data = {"moments": {m: asdict(c) for m, c in self.moments.items()},
                "n_seeds": self.n_seeds, "note": self.note, "extra": self.extra,
                "created": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
                "git": git_hash()}
        target.write_text(json.dumps(data, indent=2), encoding="utf-8")
        return target

    @classmethod
    def load(cls, path: Path | str = CONFIG_PATH) -> PipelineConfig:
        """Read a saved config."""
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        moments = {m: MomentChoice(**c) for m, c in data["moments"].items()}
        return cls(moments, data.get("n_seeds", 10), data.get("note", ""),
                   data.get("extra", {}))


def default_config() -> PipelineConfig:
    """Used until a backtest has written reports/final_config.json: an equal-weight blend
    of B1 (logistic) and M1 (Kalman strength), both fast on a CPU."""
    choice = {m: MomentChoice(["B1 logistic", "M1 strength"], method="equal")
              for m in ("pre", "practice", "quali")}
    return PipelineConfig(choice, n_seeds=10,
                          note="default: no backtest has chosen a pipeline yet")


def load_config(path: Path | str = CONFIG_PATH) -> PipelineConfig:
    """The saved config if it exists, else default_config()."""
    return PipelineConfig.load(path) if Path(path).exists() else default_config()


def _tuned(name: str) -> dict[str, Any]:
    """Optuna settings for a boosted ranker (PITWALL_GBM_PARAMS), without bookkeeping keys."""
    from .tune_gbm import tuned_params
    return {k: v for k, v in tuned_params(name).items() if not k.startswith("_")}


def _P1() -> Any:
    """P1 T1 on L1 stack (cross-target round 8), for the round 10 mixes."""
    return ThurstoneModel(lambda: StackedScores(
        (lambda: StrengthModel(extended=1), lambda: LogisticModel(extended=1), SlotScores)),
        name="P1 T1 on L1 stack")


def _K1() -> Any:
    """K1 stack M1ext+slot (cross-target round 4), for the round 10 mixes."""
    return StagewiseModel(lambda: StackedScores(
        (lambda: StrengthModel(extended=1), SlotScores)), "K1 stack M1ext+slot")


def _L3() -> Any:
    """L3 T1 on K1 stack (cross-target round 6), for the round 12 mixes."""
    return ThurstoneModel(lambda: StackedScores(
        (lambda: StrengthModel(extended=1), SlotScores)), name="L3 T1 on K1 stack")


def _F3() -> Any:
    """F3 T1+ext (cross-target round 3), for the round 11 mixes."""
    return ThurstoneModel(lambda: LogisticModel(extended=True), name="F3 T1+ext")


def _named(model: Any, name: str) -> Any:
    """Give a model instance its own name (a class-level name stays shared)."""
    model.name = name
    return model


def model_factories(n_seeds: int, extra: dict[str, Any] | None = None
                    ) -> dict[str, Callable[[], Any]]:
    """Model name (as in the backtest) -> a fresh, unfitted model. `extra` is the config's
    extra block: 'U1 tuned' takes its settings from extra['u1'] (Phase 18 optimiser)."""
    tuned = dict((extra or {}).get("u1", {}))
    return {"B0 grid slot": GridSlotBaseline, "B1 logistic": LogisticModel,
            "B2 LightGBM": lambda: LightGBMRanker(**_tuned("B2 LightGBM")),
            "B3 XGBoost": lambda: XGBoostRanker(**_tuned("B3 XGBoost")),
            "B4 CatBoost": lambda: CatBoostRanker(**_tuned("B4 CatBoost")),
            "M1 strength": StrengthModel,
            "M1-pure strength": lambda: StrengthModel(pure=True),
            "M2-full": lambda: NeuralRanker(n_seeds=n_seeds), "M3 simulator": RaceSimulator,
            # Phase 16: one Plackett-Luce temperature per stage of the order
            "B1 stagewise": lambda: StagewiseModel(LogisticModel, "B1 stagewise"),
            "M1 stagewise": lambda: StagewiseModel(StrengthModel, "M1 stagewise"),
            # Phase 16: the hierarchical Bayesian car/driver model (needs the bayes extra)
            "M4 Bayesian": BayesianModel,
            "M4 stagewise": lambda: StagewiseModel(BayesianModel, "M4 stagewise"),
            # Phase 17: ONE model for every moment (slot effects + strength + stages)
            "U1 unified": unified_model,
            "U1 tuned": lambda: unified_model(name="U1 tuned", **tuned),
            # Phases 19-29: new algorithm families (each gated by gate_v2 before use)
            **{name: (lambda n=name: rating_model(n)) for name in RATING_MODELS},
            "T1 Thurstone": ThurstoneModel,                       # Phase 23
            "E1 Hedge": HedgeModel,                               # Phase 24
            "D1 reliability": ReliabilityModel,                   # Phase 27
            # cross-target: the best of Phases 16-29 combined (models/cross.py)
            "X1 M1sw+team": lambda: StagewiseTeamModel(StrengthModel, "X1 M1sw+team"),
            "X2 M1sw+team+DNF": lambda: StagewiseTeamModel(StrengthModel, "X2 M1sw+team+DNF",
                                                           reliability=True),
            "X3 Hedge stagewise": lambda: HedgeModel(
                ("M1 stagewise", "T1 Thurstone", "B1 stagewise"), name="X3 Hedge stagewise"),
            "X4 Hedge grid": lambda: HedgeModel(
                ("B0 grid slot", "M1 stagewise", "T1 Thurstone"), name="X4 Hedge grid"),
            # cross-target round 2
            "X5 M1sw fine": lambda: StagewiseModel(StrengthModel, "X5 M1sw fine",
                                                   stages=FINE_STAGES),
            "X6 stack M1+B1": lambda: StagewiseModel(
                lambda: StackedScores((StrengthModel, LogisticModel)), "X6 stack M1+B1"),
            "X7 slot sw": lambda: StagewiseModel(SlotScores, "X7 slot sw"),
            "X8 stack M1+slot": lambda: StagewiseModel(
                lambda: StackedScores((StrengthModel, SlotScores)), "X8 stack M1+slot"),
            # cross-target round 3: the extended feature set (dataset.EXTENDED)
            "F1 M1sw+ext": lambda: StagewiseModel(lambda: StrengthModel(extended=True),
                                                  "F1 M1sw+ext"),
            "F2 B1sw+ext": lambda: StagewiseModel(lambda: LogisticModel(extended=True),
                                                  "F2 B1sw+ext"),
            "F3 T1+ext": lambda: ThurstoneModel(lambda: LogisticModel(extended=True),
                                                name="F3 T1+ext"),
            "F4 stack ext": lambda: StagewiseModel(lambda: StackedScores(
                (lambda: StrengthModel(extended=True), lambda: LogisticModel(extended=True))),
                "F4 stack ext"),
            # cross-target round 4: feature level 2 (dataset.EXTENDED2)
            "G1 M1sw+ext2": lambda: StagewiseModel(lambda: StrengthModel(extended=2),
                                                   "G1 M1sw+ext2"),
            "G2 B1sw+ext2": lambda: StagewiseModel(lambda: LogisticModel(extended=2),
                                                   "G2 B1sw+ext2"),
            "G3 LGBM+ext2": lambda: _named(LightGBMRanker(**_tuned("B2 LightGBM"), extended=2),
                                            "G3 LGBM+ext2"),
            "G4 T1+ext2": lambda: ThurstoneModel(lambda: LogisticModel(extended=2),
                                                 name="G4 T1+ext2"),
            # cross-target round 5: build on X8 (M1 + slot scores stacked, stagewise)
            "K1 stack M1ext+slot": lambda: StagewiseModel(lambda: StackedScores(
                (lambda: StrengthModel(extended=1), SlotScores)), "K1 stack M1ext+slot"),
            "K2 stack M1ext2+slot": lambda: StagewiseModel(lambda: StackedScores(
                (lambda: StrengthModel(extended=2), SlotScores)), "K2 stack M1ext2+slot"),
            "K3 stack M1+B1+slot": lambda: StagewiseModel(lambda: StackedScores(
                (StrengthModel, LogisticModel, SlotScores)), "K3 stack M1+B1+slot"),
            "K4 stack M1+slot fine": lambda: StagewiseModel(
                lambda: StackedScores((StrengthModel, SlotScores)), "K4 stack M1+slot fine",
                stages=FINE_STAGES),
            # cross-target round 6: around K1 (feature level 1 + slot stack, the best so far)
            "L1 stack M1ext+B1ext+slot": lambda: StagewiseModel(lambda: StackedScores(
                (lambda: StrengthModel(extended=1), lambda: LogisticModel(extended=1),
                 SlotScores)), "L1 stack M1ext+B1ext+slot"),
            "L2 K1 fine": lambda: StagewiseModel(lambda: StackedScores(
                (lambda: StrengthModel(extended=1), SlotScores)), "L2 K1 fine",
                stages=FINE_STAGES),
            "L3 T1 on K1 stack": lambda: ThurstoneModel(lambda: StackedScores(
                (lambda: StrengthModel(extended=1), SlotScores)), name="L3 T1 on K1 stack"),
            # cross-target round 7: race-pace features (level 3) and podium calibration of L3
            "N1 stack M1ext3+slot": lambda: StagewiseModel(lambda: StackedScores(
                (lambda: StrengthModel(extended=3), SlotScores)), "N1 stack M1ext3+slot"),
            "N2 T1 on N1 stack": lambda: ThurstoneModel(lambda: StackedScores(
                (lambda: StrengthModel(extended=3), SlotScores)), name="N2 T1 on N1 stack"),
            "N3 T1+ext3": lambda: ThurstoneModel(lambda: LogisticModel(extended=3),
                                                 name="N3 T1+ext3"),
            "N4 L3 fine noise": lambda: ThurstoneModel(lambda: StackedScores(
                (lambda: StrengthModel(extended=1), SlotScores)), name="N4 L3 fine noise",
                sigmas=FINE_SIGMAS, rhos=FINE_RHOS),
            "N5 L3 podium tuned": lambda: ThurstoneModel(lambda: StackedScores(
                (lambda: StrengthModel(extended=1), SlotScores)), name="N5 L3 podium tuned",
                sigmas=FINE_SIGMAS, rhos=FINE_RHOS, podium_weight=2.0),
            # cross-target round 8: steadier noise tuning for L3, and a wider stack under it
            "P1 T1 on L1 stack": lambda: ThurstoneModel(lambda: StackedScores(
                (lambda: StrengthModel(extended=1), lambda: LogisticModel(extended=1),
                 SlotScores)), name="P1 T1 on L1 stack"),
            "P2 L3 holdout 0.4": lambda: ThurstoneModel(lambda: StackedScores(
                (lambda: StrengthModel(extended=1), SlotScores)), name="P2 L3 holdout 0.4",
                holdout=0.4),
            "P3 L3 tune 10k sims": lambda: ThurstoneModel(lambda: StackedScores(
                (lambda: StrengthModel(extended=1), SlotScores)), name="P3 L3 tune 10k sims",
                tune_sims=10_000),
            # cross-target round 9: less Monte Carlo noise in P1's podium chances
            "Q1 P1 40k sims": lambda: ThurstoneModel(lambda: StackedScores(
                (lambda: StrengthModel(extended=1), lambda: LogisticModel(extended=1),
                 SlotScores)), name="Q1 P1 40k sims", n_sims=40_000),
            "Q2 P1 40k sims tune 10k": lambda: ThurstoneModel(lambda: StackedScores(
                (lambda: StrengthModel(extended=1), lambda: LogisticModel(extended=1),
                 SlotScores)), name="Q2 P1 40k sims tune 10k", n_sims=40_000,
                tune_sims=10_000),
            # cross-target round 10: average two families (Thurstone stack + stagewise PL)
            "R1 mix P1+K1": lambda: MixModel((_P1, _K1), (0.5, 0.5), "R1 mix P1+K1"),
            "R2 mix P1 0.7+K1": lambda: MixModel((_P1, _K1), (0.7, 0.3), "R2 mix P1 0.7+K1"),
            # cross-target round 11: a third family member (T1 on the logistic L1 base)
            "S1 mix P1+K1+F3": lambda: MixModel((_P1, _K1, _F3), (1 / 3, 1 / 3, 1 / 3),
                                                "S1 mix P1+K1+F3"),
            "S2 mix P1 0.5+K1+F3": lambda: MixModel((_P1, _K1, _F3), (0.5, 0.25, 0.25),
                                                    "S2 mix P1 0.5+K1+F3"),
            # cross-target round 12: two-family mixes, a lighter K1 share and L3 as the T1 side
            "T1 mix P1 0.8+K1": lambda: MixModel((_P1, _K1), (0.8, 0.2), "T1 mix P1 0.8+K1"),
            "T2 mix L3 0.7+K1": lambda: MixModel((_L3, _K1), (0.7, 0.3), "T2 mix L3 0.7+K1")}


class FinalPipeline:
    """Fit-and-predict for one race at one moment, using only information before it."""

    def __init__(self, config: PipelineConfig, history: pd.DataFrame | None = None) -> None:
        self.config = config
        self.history = history  # backtest predictions with labels, for weights/calibration
        self.status_path = availability.STATUS_PATH  # Phase 31 (tests point it elsewhere)

    def predict(self, data: pd.DataFrame, race_id: int, moment: str,
                final: bool = False, live: bool = False) -> pd.DataFrame:
        """The prediction table for one race. 2026 (locked) needs final=True.

        live=True is for a race that has NOT been run (no labels at all): forecasting it
        is not an evaluation on the locked season, so the lock does not apply.
        """
        if moment not in self.config.moments:
            raise ValueError(f"No pipeline configured for moment '{moment}'.")
        rows = data[data["Moment"] == moment]
        race = rows[rows["RaceId"] == race_id]
        if race.empty:
            raise DataNotAvailableError(f"Race {race_id} has no '{moment}' rows.")
        date = pd.Timestamp(race["Date"].iloc[0])
        if live and "Finish" in race and race["Finish"].notna().any():
            raise ValueError("live=True is only for races without results.")
        check_lock([int(race["Year"].iloc[0])], final or live)
        train = rows[rows["Date"] < date]
        check_no_future(train, date, moment)
        choice = self.config.moments[moment]
        factories = model_factories(self.config.n_seeds, self.config.extra)
        unknown = [m for m in choice.models if m not in factories]
        if unknown:
            raise ValueError(f"Unknown models {unknown}. Known: {', '.join(factories)}.")
        visible = strip_outcomes(race)
        if live:  # Phase 31: injuries, illness, substitutes from data/driver_status.csv
            status = availability.active_status(availability.load_status(self.status_path),
                                                date)
            plan = availability.scenarios(visible, status)
            if len(plan) > 1 or plan[0].note != "as entered":
                out = availability.mix(
                    [self._predict_visible(train, sc.rows, moment, date, choice, factories)
                     for sc in plan], [sc.weight for sc in plan])
                check_consistency(out)
                return out
        out = self._predict_visible(train, visible, moment, date, choice, factories)
        check_consistency(out)
        return out

    def _predict_visible(self, train: pd.DataFrame, visible: pd.DataFrame, moment: str,
                         date: pd.Timestamp, choice: MomentChoice,
                         factories: dict[str, Callable[[], Any]]) -> pd.DataFrame:
        """Fit the configured models on train and predict one line-up."""
        preds = [factories[m]().fit(train).predict(visible) for m in choice.models]
        if len(preds) == 1 or choice.method == "single":
            return preds[0]
        return self._combine(preds, visible, moment, date, choice)

    def _combine(self, preds: list[pd.DataFrame], race: pd.DataFrame, moment: str,
                 date: pd.Timestamp, choice: MomentChoice) -> pd.DataFrame:
        n = len(race)
        matrices = np.stack([position_matrix(p)[:, :n] for p in preds])
        dnf = np.stack([p["P_dnf"].to_numpy(float) for p in preds])
        past = ([] if self.history is None else
                [s for s in build_stacks(self.history, moment, choice.models) if s.date < date])
        weights = (fit_weights(past, choice.method, choice.l2) if past
                   else np.full(len(preds), 1.0 / len(preds)))
        positions, p_dnf = pool(matrices, weights, choice.method), weights @ dnf
        if choice.calibrate and len(past) >= MIN_TRAIN_RACES:
            pooled = [pool(s.matrices, weights, choice.method) for s in past]
            positions = temper(positions, fit_temperature(pooled, [s.order for s in past]))
            a, b = fit_platt(np.concatenate([weights @ s.dnf for s in past]),
                             np.concatenate([s.frame["DNF"].to_numpy(float) for s in past]))
            p_dnf = apply_platt(p_dnf, a, b)
        return prediction_frame(race, positions, p_dnf)
