"""Phase 35: vehicle dynamics - the linear bicycle model and load transfer.

The bicycle model folds each axle's two tyres into one. States: lateral velocity vy and
yaw rate r at constant forward speed vx. Tyre forces are linear in slip angle
(cornering stiffness C, N/rad):
    alpha_f = delta - (vy + a r) / vx,   alpha_r = -(vy - b r) / vx
    m (dvy/dt + vx r) = Fyf + Fyr,       Iz dr/dt = a Fyf - b Fyr
From it come the understeer gradient K = m (b / Cf - a / Cr) / L (rad per m/s^2 of
lateral acceleration; > 0 = understeer), the steady-state yaw-rate gain, the critical
speed of an oversteering car, and step-steer responses (integrated with RK4).
Load transfer: in a corner weight moves to the outside tyres, m ay h / track per axle,
and since grip grows less than load (tyre load sensitivity) the axle loses grip.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

G = 9.81


@dataclass(frozen=True)
class Vehicle:
    mass: float = 798.0
    iz: float = 1200.0        # yaw inertia (kg m^2)
    a: float = 1.85           # CG to front axle (m)
    b: float = 1.75           # CG to rear axle (m)
    cf: float = 120e3         # front cornering stiffness (N/rad, axle)
    cr: float = 150e3         # rear cornering stiffness (N/rad, axle)
    h: float = 0.28           # CG height (m)
    track_f: float = 1.6
    track_r: float = 1.55

    @property
    def wheelbase(self) -> float:
        return self.a + self.b


def understeer_gradient(v: Vehicle) -> float:
    """K (rad / (m/s^2)): > 0 understeer, < 0 oversteer, 0 neutral."""
    return v.mass * (v.b / v.cf - v.a / v.cr) / v.wheelbase


def yaw_rate_gain(v: Vehicle, speed: float) -> float:
    """Steady-state r / delta at forward speed `speed`."""
    return speed / (v.wheelbase + understeer_gradient(v) * speed ** 2)


def critical_speed(v: Vehicle) -> float:
    """Speed where an oversteering car becomes unstable (inf if it understeers)."""
    k = understeer_gradient(v)
    return float(np.sqrt(-v.wheelbase / k)) if k < 0 else float("inf")


def derivatives(state: np.ndarray, delta: float, speed: float, v: Vehicle) -> np.ndarray:
    vy, r = state
    alpha_f = delta - (vy + v.a * r) / speed
    alpha_r = -(vy - v.b * r) / speed
    fyf, fyr = v.cf * alpha_f, v.cr * alpha_r
    return np.array([(fyf + fyr) / v.mass - speed * r, (v.a * fyf - v.b * fyr) / v.iz])


def step_steer(v: Vehicle, speed: float, delta: float, t_end: float = 3.0,
               dt: float = 0.002) -> tuple[np.ndarray, np.ndarray]:
    """Time and (vy, r) response to a sudden steering input delta (rad), RK4."""
    steps = int(round(t_end / dt))
    out = np.zeros((steps + 1, 2))
    s = np.zeros(2)
    for i in range(steps):
        k1 = derivatives(s, delta, speed, v)
        k2 = derivatives(s + 0.5 * dt * k1, delta, speed, v)
        k3 = derivatives(s + 0.5 * dt * k2, delta, speed, v)
        k4 = derivatives(s + dt * k3, delta, speed, v)
        s = s + dt / 6 * (k1 + 2 * k2 + 2 * k3 + k4)
        out[i + 1] = s
    return np.linspace(0, steps * dt, steps + 1), out


def axle_loads(v: Vehicle, ay: float, downforce: tuple[float, float] = (0.0, 0.0)
               ) -> dict[str, tuple[float, float]]:
    """(inside, outside) wheel loads per axle (N) at lateral acceleration ay (m/s^2);
    downforce = (front, rear) aerodynamic load (N)."""
    w = v.mass * G
    static = {"front": w * v.b / v.wheelbase + downforce[0],
              "rear": w * v.a / v.wheelbase + downforce[1]}
    transfer = {"front": v.mass * ay * v.h * (v.b / v.wheelbase) / v.track_f,
                "rear": v.mass * ay * v.h * (v.a / v.wheelbase) / v.track_r}
    # a wheel cannot pull the road: past full transfer the inside wheel lifts (load 0)
    return {k: (max(static[k] / 2 - transfer[k], 0.0), min(static[k] / 2 + transfer[k], static[k]))
            for k in static}
