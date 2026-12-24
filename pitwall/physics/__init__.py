"""Phases 34-38: car physics, at a student-engineering level of detail.

laptime (34) - quasi-steady-state point-mass lap-time simulation
vehicle (35) - linear bicycle model, understeer gradient, step steer, load transfer
tyre    (36) - Pacejka Magic Formula, two-node thermal model, wear, stint deltas
aero    (37) - Hess-Smith 2D panel method with ground effect (method of images)
fea     (38) - 3D truss and 2D frame finite elements, Euler buckling, a wishbone example
These are educational models, not team-grade CFD or FEA; each is checked against a
textbook answer in tests/test_phase34_38_physics.py.
"""
from . import aero, fea, laptime, tyre, vehicle

__all__ = ["aero", "fea", "laptime", "tyre", "vehicle"]
