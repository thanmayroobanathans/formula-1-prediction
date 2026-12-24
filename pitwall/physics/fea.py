"""Phase 38: finite-element analysis - 3D pin-jointed trusses and 2D beam frames.

Direct stiffness method: every member contributes a small stiffness matrix k (how hard
it pushes back when its ends move); these are added into one big matrix K for the whole
structure, the supported degrees of freedom are removed, and K u = F is solved for the
displacements u. Member forces and stresses follow from u.

- truss3d: members only carry tension/compression (suspension wishbones, push-rods and
  track rods are pin-jointed, so this is the right model for them).
- frame2d: Euler-Bernoulli beams that also bend (a roll hoop, a chassis rail).
- euler_buckling: the load at which a slender compressed member snaps sideways.
- double_wishbone: a ready example, loads from a cornering wheel into a front corner.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

STEEL_E, STEEL_YIELD = 205e9, 700e6        # 4130-ish chromoly (Pa)


@dataclass(frozen=True)
class TrussResult:
    displacement: np.ndarray    # nodes x 3 (m)
    force: np.ndarray           # per member, + tension / - compression (N)
    stress: np.ndarray          # per member (Pa)
    reactions: np.ndarray       # nodes x 3 (N)


def _solve(k: np.ndarray, f: np.ndarray, fixed: np.ndarray) -> np.ndarray:
    free = ~fixed
    if np.linalg.matrix_rank(k[np.ix_(free, free)]) < free.sum():
        raise ValueError("The structure is a mechanism (not enough members or supports).")
    u = np.zeros(len(f))
    u[free] = np.linalg.solve(k[np.ix_(free, free)], f[free])
    return u


def truss3d(nodes: np.ndarray, members: list[tuple[int, int, float, float]],
            supports: dict[int, tuple[bool, bool, bool]], loads: np.ndarray) -> TrussResult:
    """members: (node_i, node_j, area m^2, E Pa); supports: node -> fixed x, y, z."""
    nodes = np.asarray(nodes, float)
    n = len(nodes)
    k = np.zeros((3 * n, 3 * n))
    geo = []
    for i, j, area, e in members:
        d = nodes[j] - nodes[i]
        length = float(np.linalg.norm(d))
        if length == 0:
            raise ValueError(f"Member {i}-{j} has zero length.")
        c = d / length
        ke = e * area / length * np.outer(c, c)
        dofs = np.r_[3 * i:3 * i + 3, 3 * j:3 * j + 3]
        k[np.ix_(dofs, dofs)] += np.block([[ke, -ke], [-ke, ke]])
        geo.append((i, j, area, e, length, c))
    fixed = np.zeros(3 * n, bool)
    for node, flags in supports.items():
        fixed[3 * node:3 * node + 3] = flags
    f = np.asarray(loads, float).reshape(-1)
    u = _solve(k, f, fixed)
    forces = np.array([e * area / length * float(c @ (u[3 * j:3 * j + 3] - u[3 * i:3 * i + 3]))
                       for i, j, area, e, length, c in geo])
    return TrussResult(u.reshape(n, 3), forces, forces / np.array([g[2] for g in geo]),
                       (k @ u - f).reshape(n, 3))


def frame2d(nodes: np.ndarray, elements: list[tuple[int, int, float, float, float]],
            supports: dict[int, tuple[bool, bool, bool]], loads: np.ndarray
            ) -> tuple[np.ndarray, np.ndarray]:
    """elements: (i, j, E, A, I); loads: nodes x (Fx, Fy, Mz). Returns displacements
    (nodes x (ux, uy, rotation)) and element end forces in local axes (elements x 6)."""
    nodes = np.asarray(nodes, float)
    n = len(nodes)
    k = np.zeros((3 * n, 3 * n))
    stored = []
    for i, j, e, area, inertia in elements:
        dx, dy = nodes[j] - nodes[i]
        length = float(np.hypot(dx, dy))
        c, s = dx / length, dy / length
        ea, ei = e * area / length, e * inertia
        l2, l3 = length ** 2, length ** 3
        kl = np.array([
            [ea, 0, 0, -ea, 0, 0],
            [0, 12 * ei / l3, 6 * ei / l2, 0, -12 * ei / l3, 6 * ei / l2],
            [0, 6 * ei / l2, 4 * ei / length, 0, -6 * ei / l2, 2 * ei / length],
            [-ea, 0, 0, ea, 0, 0],
            [0, -12 * ei / l3, -6 * ei / l2, 0, 12 * ei / l3, -6 * ei / l2],
            [0, 6 * ei / l2, 2 * ei / length, 0, -6 * ei / l2, 4 * ei / length]])
        t = np.zeros((6, 6))
        t[:3, :3] = t[3:, 3:] = [[c, s, 0], [-s, c, 0], [0, 0, 1]]
        dofs = np.r_[3 * i:3 * i + 3, 3 * j:3 * j + 3]
        k[np.ix_(dofs, dofs)] += t.T @ kl @ t
        stored.append((dofs, kl, t))
    fixed = np.zeros(3 * n, bool)
    for node, flags in supports.items():
        fixed[3 * node:3 * node + 3] = flags
    u = _solve(k, np.asarray(loads, float).reshape(-1), fixed)
    end_forces = np.array([kl @ (t @ u[dofs]) for dofs, kl, t in stored])
    return u.reshape(n, 3), end_forces


def euler_buckling(e: float, inertia: float, length: float, k: float = 1.0) -> float:
    """Critical compressive load pi^2 E I / (k L)^2 (k = 1: pinned both ends)."""
    return float(np.pi ** 2 * e * inertia / (k * length) ** 2)


def tube(outer_d: float, wall: float) -> tuple[float, float]:
    """Area and second moment of area of a round tube (m)."""
    inner = outer_d - 2 * wall
    return (np.pi / 4 * (outer_d ** 2 - inner ** 2),
            np.pi / 64 * (outer_d ** 4 - inner ** 4))


def double_wishbone(lateral_g: float = 4.0, corner_load: float = 6000.0,
                    outer_d: float = 0.019, wall: float = 0.0012) -> dict[str, np.ndarray]:
    """Member forces, stresses and safety factors of a front corner (simplified geometry,
    x forward, y outward, z up; chassis pick-ups pinned). Pushrod and track rod included.
    """
    nodes = np.array([
        [0.15, 0.20, 0.10], [-0.25, 0.20, 0.10],     # 0,1 lower wishbone chassis points
        [0.15, 0.25, 0.32], [-0.20, 0.25, 0.32],     # 2,3 upper wishbone chassis points
        [0.00, 0.70, 0.12], [0.00, 0.68, 0.38],      # 4 lower ball joint, 5 upper ball joint
        [0.10, 0.25, 0.45], [0.12, 0.22, 0.14],      # 6 rocker (pushrod top), 7 track-rod inner
        [0.12, 0.70, 0.20],                           # 8 steering arm
        [0.00, 0.78, -0.18]])                         # 9 tyre contact patch
    area, inertia = tube(outer_d, wall)
    pairs = [(0, 4), (1, 4), (2, 5), (3, 5), (4, 6), (7, 8),          # the six links
             (4, 5), (4, 8), (5, 8), (9, 4), (9, 5), (9, 8)]       # upright + wheel: rigid
    members = [(i, j, area * (50.0 if k >= 6 else 1.0), STEEL_E) for k, (i, j) in enumerate(pairs)]
    supports = {node: (True, True, True) for node in (0, 1, 2, 3, 6, 7)}
    loads = np.zeros((len(nodes), 3))
    loads[9] = [0.0, -lateral_g / 4.0 * corner_load, corner_load]   # at the contact patch
    res = truss3d(nodes, members, supports, loads)
    lengths = np.array([np.linalg.norm(nodes[j] - nodes[i]) for i, j in pairs])
    buckle = np.array([euler_buckling(STEEL_E, inertia, L) for L in lengths])
    stress_sf = STEEL_YIELD / np.maximum(np.abs(res.stress), 1.0)
    buckle_sf = np.where(res.force < 0, buckle / np.maximum(-res.force, 1.0), np.inf)
    links = slice(0, 6)   # report the six links (the upright is a stiff stand-in)
    return {"members": np.array([f"{i}-{j}" for i, j in pairs])[links],
            "force": res.force[links], "stress": res.stress[links],
            "safety_factor": np.minimum(stress_sf, buckle_sf)[links]}
