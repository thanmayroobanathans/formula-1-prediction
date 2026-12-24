"""Phase 37: aerodynamics with a 2D panel method (Hess-Smith), including ground effect.

Not full CFD (no viscosity, no turbulence, no 3D), but the classic engineering first
step and exact for its assumptions (inviscid, incompressible potential flow). The wing
section's surface is cut into N straight panels. Each panel carries a constant source
strength and every panel of a body shares one vortex strength. Unknowns are fixed by
"no flow through the surface" at every panel's mid-point plus the Kutta condition
(the flow leaves the trailing edge smoothly) for each body. Pressure follows from
Bernoulli, Cp = 1 - (V / V_inf)^2, and lift from integrating the pressure.

Ground effect uses the method of images: a mirror copy of the wing below the road makes
the road a streamline. An inverted wing close to the ground makes more downforce, the
effect a 2022-era floor and a front wing rely on.
"""
from __future__ import annotations

import numpy as np

Body = tuple[np.ndarray, np.ndarray]


def naca4(code: str, n: int = 120) -> Body:
    """NACA 4-digit section (chord 1), nodes clockwise from the trailing edge: lower
    surface to the leading edge, then the upper surface back (closed trailing edge)."""
    if len(code) != 4 or not code.isdigit():
        raise ValueError("NACA code must be 4 digits, e.g. '2412'.")
    m, p, t = int(code[0]) / 100, int(code[1]) / 10, int(code[2:]) / 100
    beta = np.linspace(0, np.pi, n // 2 + 1)
    x = 0.5 * (1 - np.cos(beta))                     # cosine spacing: fine at the nose
    yt = 5 * t * (0.2969 * np.sqrt(x) - 0.1260 * x - 0.3516 * x ** 2 + 0.2843 * x ** 3
                  - 0.1036 * x ** 4)
    if m > 0 and p > 0:
        yc = np.where(x < p, m / p ** 2 * (2 * p * x - x ** 2),
                      m / (1 - p) ** 2 * ((1 - 2 * p) + 2 * p * x - x ** 2))
        dyc = np.where(x < p, 2 * m / p ** 2 * (p - x), 2 * m / (1 - p) ** 2 * (p - x))
    else:
        yc, dyc = np.zeros_like(x), np.zeros_like(x)
    th = np.arctan(dyc)
    xu, yu = x - yt * np.sin(th), yc + yt * np.cos(th)
    xl, yl = x + yt * np.sin(th), yc - yt * np.cos(th)
    return np.concatenate([xl[::-1], xu[1:]]), np.concatenate([yl[::-1], yu[1:]])


def place(body: Body, alpha_deg: float = 0.0, chord: float = 1.0,
          x0: float = 0.0, y0: float = 0.0, invert: bool = False) -> Body:
    """Scale, flip (upside down) and pitch nose-up by alpha about the quarter chord."""
    x, y = body
    if invert:            # mirror, then reverse to keep the clockwise order
        x, y = x[::-1], -y[::-1]
    x, y = (x - 0.25) * chord, y * chord
    a = np.radians(alpha_deg)
    xr = x * np.cos(a) + y * np.sin(a)
    yr = -x * np.sin(a) + y * np.cos(a)
    return xr + x0, yr + y0


def mirror(body: Body, ground_y: float = 0.0) -> Body:
    """Image of a body below the ground line (order reversed: stays clockwise)."""
    x, y = body
    return x[::-1].copy(), (2 * ground_y - y)[::-1]


def _panels(bodies: list[Body]) -> tuple[np.ndarray, ...]:
    xs, ys, xe, ye, owner = [], [], [], [], []
    for k, (x, y) in enumerate(bodies):
        xs.append(x[:-1])
        ys.append(y[:-1])
        xe.append(x[1:])
        ye.append(y[1:])
        owner.append(np.full(len(x) - 1, k))
    return (np.concatenate(xs), np.concatenate(ys), np.concatenate(xe), np.concatenate(ye),
            np.concatenate(owner))


def solve(bodies: list[Body], alpha_deg: float = 0.0) -> dict[str, list]:
    """Hess-Smith solution. Returns per body: Cp per panel, panel mid-points, Cl and Cm
    (pressure lift/moment coefficient per unit reference chord 1, about x = 0)."""
    x1, y1, x2, y2, owner = _panels(bodies)
    n, nb = len(x1), len(bodies)
    theta = np.arctan2(y2 - y1, x2 - x1)
    xm, ym = 0.5 * (x1 + x2), 0.5 * (y1 + y2)
    length = np.hypot(x2 - x1, y2 - y1)
    nx, ny = -np.sin(theta), np.cos(theta)
    tx, ty = np.cos(theta), np.sin(theta)
    # influence of panel j (columns) at control point i (rows)
    dx1, dy1 = xm[:, None] - x1[None, :], ym[:, None] - y1[None, :]
    dx2, dy2 = xm[:, None] - x2[None, :], ym[:, None] - y2[None, :]
    r1, r2 = np.hypot(dx1, dy1), np.hypot(dx2, dy2)
    beta = np.arctan2(dx1 * dy2 - dy1 * dx2, dx1 * dx2 + dy1 * dy2)
    np.fill_diagonal(beta, np.pi)
    log = np.log(np.maximum(r2, 1e-12) / np.maximum(r1, 1e-12))
    np.fill_diagonal(log, 0.0)
    c, s = np.cos(theta)[None, :], np.sin(theta)[None, :]
    # unit source: local (u, v) = (-log, beta) / 2pi ; unit vortex: (beta, log) / 2pi
    us, vs = -log / (2 * np.pi), beta / (2 * np.pi)
    uv, vv = beta / (2 * np.pi), log / (2 * np.pi)
    sx, sy = us * c - vs * s, us * s + vs * c
    vx, vy = uv * c - vv * s, uv * s + vv * c
    a_src_n = sx * nx[:, None] + sy * ny[:, None]
    a_src_t = sx * tx[:, None] + sy * ty[:, None]
    a_vor_n = np.stack([(vx * (owner[None, :] == k)).sum(1) * nx +
                        (vy * (owner[None, :] == k)).sum(1) * ny for k in range(nb)], 1)
    a_vor_t = np.stack([(vx * (owner[None, :] == k)).sum(1) * tx +
                        (vy * (owner[None, :] == k)).sum(1) * ty for k in range(nb)], 1)
    a = np.radians(alpha_deg)
    vinf = np.array([np.cos(a), np.sin(a)])
    matrix = np.zeros((n + nb, n + nb))
    rhs = np.zeros(n + nb)
    matrix[:n, :n], matrix[:n, n:] = a_src_n, a_vor_n
    rhs[:n] = -(vinf[0] * nx + vinf[1] * ny)
    for k in range(nb):
        idx = np.flatnonzero(owner == k)
        first, last = idx[0], idx[-1]
        matrix[n + k, :n] = a_src_t[first] + a_src_t[last]
        matrix[n + k, n:] = a_vor_t[first] + a_vor_t[last]
        rhs[n + k] = -(vinf[0] * (tx[first] + tx[last]) + vinf[1] * (ty[first] + ty[last]))
    sol = np.linalg.solve(matrix, rhs)
    vt = a_src_t @ sol[:n] + a_vor_t @ sol[n:] + vinf[0] * tx + vinf[1] * ty
    cp = 1.0 - vt ** 2
    out: dict[str, list] = {"cp": [], "x": [], "y": [], "cl": [], "cm": []}
    lift_dir = np.array([-np.sin(a), np.cos(a)])
    for k in range(nb):
        m = owner == k
        fx = np.sum(-cp[m] * length[m] * nx[m])
        fy = np.sum(-cp[m] * length[m] * ny[m])
        mz = np.sum(-cp[m] * length[m] * (xm[m] * ny[m] - ym[m] * nx[m]))
        out["cp"].append(cp[m])
        out["x"].append(xm[m])
        out["y"].append(ym[m])
        out["cl"].append(float(fx * lift_dir[0] + fy * lift_dir[1]))
        out["cm"].append(float(-mz))
    return out


def wing_cl(code: str = "0012", alpha_deg: float = 4.0, n: int = 120) -> float:
    """Lift coefficient of an isolated section in free air."""
    return solve([place(naca4(code, n), alpha_deg)])["cl"][0]


def ground_effect_cl(code: str = "4412", attack_deg: float = 4.0, height: float = 0.5,
                     invert: bool = True, n: int = 100) -> float:
    """Lift coefficient (negative = downforce) of a wing whose lowest point is `height`
    chords above the road, using a mirror image below the road. For an inverted wing
    attack_deg > 0 means nose DOWN (more downforce)."""
    wing = place(naca4(code, n), -attack_deg if invert else attack_deg, invert=invert)
    wing = (wing[0], wing[1] - wing[1].min() + height)
    return solve([wing, mirror(wing, 0.0)])["cl"][0]
