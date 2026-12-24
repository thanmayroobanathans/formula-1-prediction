"""Phase 34: a quasi-steady-state lap-time simulation (point-mass car).

The track is a centre line cut into short pieces of length ds with curvature kappa
(1 / corner radius). At every point the car is limited by grip:
- cornering: m v^2 |kappa| <= mu (m g + downforce),  downforce = 0.5 rho ClA v^2,
  which gives the highest corner speed v_max(s) (unlimited if downforce grows faster
  than the corner needs: then the engine and drag set the limit);
- accelerating: engine power / v, minus drag, inside the friction circle left over by
  cornering; braking: the friction circle plus drag.
Forward pass (accelerate as hard as possible out of every corner), backward pass (brake
as late as possible into every corner), take the lower of the two speeds, and integrate
ds / v for the lap time. Validated in the tests against the exact answer for a circle.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

G, RHO = 9.81, 1.2


@dataclass(frozen=True)
class CarParams:
    mass: float = 798.0           # kg, with driver (2026 rules minimum-ish)
    power: float = 750e3          # W at the wheels
    cla: float = 4.0              # downforce coefficient x area (m^2)
    cda: float = 1.1              # drag coefficient x area (m^2)
    mu: float = 1.7               # tyre friction coefficient
    v_max: float = 95.0           # m/s top speed cap (gearing)


def track_from_xy(x: np.ndarray, y: np.ndarray, closed: bool = True
                  ) -> tuple[np.ndarray, np.ndarray]:
    """Segment lengths and curvature from centre-line points (e.g. telemetry X/Y)."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    if closed:
        x, y = np.append(x, x[:2]), np.append(y, y[:2])
    dx, dy = np.gradient(x), np.gradient(y)
    ddx, ddy = np.gradient(dx), np.gradient(dy)
    kappa = (dx * ddy - dy * ddx) / np.maximum((dx ** 2 + dy ** 2) ** 1.5, 1e-12)
    ds = np.hypot(np.diff(x), np.diff(y))
    if closed:
        return ds[:-1], kappa[:-2]
    return ds, kappa[:-1]


def circle_track(radius: float, n: int = 400) -> tuple[np.ndarray, np.ndarray]:
    ds = np.full(n, 2 * np.pi * radius / n)
    return ds, np.full(n, 1.0 / radius)


def stadium_track(straight: float = 800.0, radius: float = 60.0, n: int = 600
                  ) -> tuple[np.ndarray, np.ndarray]:
    """Two straights joined by two half circles (a simple test circuit)."""
    total = 2 * straight + 2 * np.pi * radius
    ds = np.full(n, total / n)
    s = (np.arange(n) + 0.5) * total / n
    half = np.pi * radius
    kappa = np.where(((s > straight) & (s < straight + half)) | (s > 2 * straight + half),
                     1.0 / radius, 0.0)
    return ds, kappa


def corner_speed(kappa: np.ndarray, car: CarParams) -> np.ndarray:
    """Grip-limited speed at each point (capped at v_max)."""
    k = np.abs(np.asarray(kappa, float))
    aero = car.mu * 0.5 * RHO * car.cla / car.mass
    denom = k - aero
    with np.errstate(divide="ignore", invalid="ignore"):
        v = np.where(denom > 1e-12, np.sqrt(car.mu * G / np.maximum(denom, 1e-12)), car.v_max)
    return np.minimum(v, car.v_max)


def _long_accel(v: float, kappa: float, car: CarParams, braking: bool) -> float:
    """Longitudinal acceleration left in the friction circle at speed v."""
    down = 0.5 * RHO * car.cla * v * v
    drag = 0.5 * RHO * car.cda * v * v
    grip = car.mu * (car.mass * G + down)
    lateral = car.mass * v * v * abs(kappa)
    left = np.sqrt(max(grip ** 2 - lateral ** 2, 0.0))
    if braking:
        return (left + drag) / car.mass
    return (min(car.power / max(v, 1.0), left) - drag) / car.mass


def simulate_lap(ds: np.ndarray, kappa: np.ndarray, car: CarParams = CarParams(),
                 closed: bool = True) -> tuple[float, np.ndarray]:
    """Lap time (s) and the speed trace (m/s) of the fastest possible lap."""
    ds, kappa = np.asarray(ds, float), np.asarray(kappa, float)
    n = len(ds)
    limit = corner_speed(kappa, car)
    v_start = float(limit.min()) if closed else 0.1
    fwd = np.empty(n)
    v = v_start
    for i in range(n):
        v = min(v, limit[i])
        fwd[i] = v
        v = np.sqrt(max(v * v + 2 * _long_accel(v, kappa[i], car, False) * ds[i], 0.0))
    bwd = np.empty(n)
    v = float(fwd[-1]) if closed else limit[-1]
    for i in range(n - 1, -1, -1):
        v = min(v, limit[i])
        bwd[i] = v
        v = np.sqrt(max(v * v + 2 * _long_accel(v, kappa[i], car, True) * ds[i], 0.0))
    speed = np.minimum(fwd, bwd)
    return float(np.sum(ds / np.maximum(speed, 0.1))), speed
