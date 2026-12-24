"""Phase 36: tyre physics - Pacejka 'Magic Formula', temperature and wear.

Grip. The lateral force of a tyre at slip angle alpha (rad) is Pacejka's Magic Formula
    Fy = D sin(C atan(B a - E (B a - atan(B a))))
with peak D = mu * Fz, where mu falls slowly with load (load sensitivity: a tyre pressed
twice as hard does not grip twice as much). Combined braking + cornering uses the
friction ellipse: (Fx / Fx_max)^2 + (Fy / Fy_max)^2 <= 1.

Temperature. A lumped two-node model: the surface heats with the sliding power
(force x slip speed) and loses heat to the air (more at speed) and to the core; the core
exchanges heat with the surface. Grip is best inside the working window: it falls as
a Gaussian of (T_surface - T_optimum).

Wear. Tread lost is proportional to the sliding energy; grip falls linearly with wear.
`stint_lap_deltas` runs a stint and returns the extra seconds per lap, the input the
strategy simulator's tyre model approximates.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class TyreParams:
    b: float = 10.0            # stiffness factor
    c: float = 1.9             # shape factor
    e: float = 0.97            # curvature factor
    mu0: float = 1.8           # peak friction at the nominal load
    fz0: float = 4000.0        # nominal load (N)
    load_sens: float = 0.12    # mu drop per extra nominal load
    t_opt: float = 100.0       # best surface temperature (C)
    t_width: float = 25.0      # working window half-width (C)
    wear_rate: float = 2.5e-9  # tread share lost per joule of sliding energy
    wear_grip: float = 0.25    # grip lost at fully worn tread


def mu_peak(fz: np.ndarray | float, p: TyreParams = TyreParams()) -> np.ndarray:
    """Peak friction coefficient at load fz (load sensitivity)."""
    dfz = (np.asarray(fz, float) - p.fz0) / p.fz0
    return np.maximum(p.mu0 * (1.0 - p.load_sens * dfz), 0.1)


def magic_formula(alpha: np.ndarray | float, fz: np.ndarray | float,
                  p: TyreParams = TyreParams(), grip: float = 1.0) -> np.ndarray:
    """Lateral force (N) at slip angle alpha (rad) and vertical load fz (N)."""
    a = np.asarray(alpha, float)
    d = grip * mu_peak(fz, p) * np.asarray(fz, float)
    ba = p.b * a
    return d * np.sin(p.c * np.arctan(ba - p.e * (ba - np.arctan(ba))))


def combined(fx_demand: float, fy_max: float, fx_max: float) -> float:
    """Lateral force still available while braking/accelerating with fx_demand."""
    ratio = min(abs(fx_demand) / max(fx_max, 1e-9), 1.0)
    return float(fy_max * np.sqrt(1.0 - ratio ** 2))


def grip_factor(t_surface: float, wear: float, p: TyreParams = TyreParams()) -> float:
    """Share of the fresh, warm tyre's grip at this temperature and wear (0..1)."""
    window = float(np.exp(-0.5 * ((t_surface - p.t_opt) / p.t_width) ** 2))
    return max(0.3 + 0.7 * window, 0.0) * (1.0 - p.wear_grip * min(max(wear, 0.0), 1.0))


@dataclass
class TyreState:
    t_surface: float = 70.0      # tyre blankets
    t_core: float = 70.0
    wear: float = 0.0


def step_thermal(state: TyreState, sliding_power: float, speed: float, dt: float,
                 t_air: float = 25.0, p: TyreParams = TyreParams()) -> TyreState:
    """Advance the two-node thermal model and the wear by dt seconds."""
    c_surf, c_core = 1.2e4, 6.0e4        # heat capacities (J/K)
    h_air = 20.0 + 2.5 * speed           # convection to the air (W/K), grows with speed
    k_sc = 150.0                         # surface <-> core conduction (W/K)
    q_in = 0.6 * sliding_power           # share of sliding power heating the tyre
    d_surf = (q_in - h_air * (state.t_surface - t_air) - k_sc * (state.t_surface - state.t_core))
    d_core = k_sc * (state.t_surface - state.t_core) - 10.0 * (state.t_core - t_air)
    return TyreState(state.t_surface + dt * d_surf / c_surf, state.t_core + dt * d_core / c_core,
                     state.wear + p.wear_rate * sliding_power * dt)


def stint_lap_deltas(laps: int, lap_energy_power: float = 22000.0, lap_time: float = 90.0,
                     mean_speed: float = 55.0, p: TyreParams = TyreParams(),
                     sensitivity: float = 3.0) -> np.ndarray:
    """Seconds per lap lost to temperature and wear over a stint (lap 1 = out-lap tyre).

    lap_energy_power: average sliding power (W) a lap puts through the tyre.
    sensitivity: seconds lost per lap for each 10% of grip lost.
    """
    state, out = TyreState(), []
    dt = 0.5
    best = grip_factor(p.t_opt, 0.0, p)
    for _ in range(laps):
        for _ in range(int(lap_time / dt)):
            state = step_thermal(state, lap_energy_power, mean_speed, dt, p=p)
        loss = 1.0 - grip_factor(state.t_surface, state.wear, p) / best
        out.append(sensitivity * loss / 0.1)
    return np.asarray(out)
