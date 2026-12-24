"""Phases 34-38: each physics model checked against a textbook answer."""
import numpy as np
import pytest

from pitwall.physics import aero, fea, laptime, tyre, vehicle


# ---------- Phase 34: lap time ----------
def test_circle_lap_matches_the_exact_answer():
    car = laptime.CarParams(cla=0.0, cda=0.0)
    t, v = laptime.simulate_lap(*laptime.circle_track(100.0), car)
    v_exact = np.sqrt(car.mu * 9.81 * 100.0)
    assert t == pytest.approx(2 * np.pi * 100.0 / v_exact, rel=1e-6)
    assert np.allclose(v, v_exact)


def test_downforce_makes_corners_faster_and_straights_hit_top_speed():
    ds, kappa = laptime.stadium_track()
    t_aero, v = laptime.simulate_lap(ds, kappa)
    t_none, _ = laptime.simulate_lap(ds, kappa, laptime.CarParams(cla=0.0))
    assert t_aero < t_none
    assert v.max() == pytest.approx(laptime.CarParams().v_max)
    assert laptime.corner_speed(np.array([0.0]), laptime.CarParams())[0] == 95.0
    t_open, _ = laptime.simulate_lap(ds, kappa, closed=False)
    assert t_open > t_aero        # a standing start is slower


def test_track_from_xy_recovers_a_circle():
    a = np.linspace(0, 2 * np.pi, 400, endpoint=False)
    ds, kappa = laptime.track_from_xy(50 * np.cos(a), 50 * np.sin(a))
    assert np.median(kappa) == pytest.approx(1 / 50, rel=0.01)
    assert ds.sum() == pytest.approx(2 * np.pi * 50, rel=0.01)
    ds2, k2 = laptime.track_from_xy(np.arange(10.0), np.zeros(10), closed=False)
    assert len(ds2) == len(k2) == 9 and np.allclose(k2, 0)


# ---------- Phase 35: vehicle dynamics ----------
def test_bicycle_model_steady_state_matches_the_formula():
    car = vehicle.Vehicle()
    _, states = vehicle.step_steer(car, 50.0, 0.02)
    assert states[-1, 1] == pytest.approx(vehicle.yaw_rate_gain(car, 50.0) * 0.02, rel=1e-4)
    assert vehicle.understeer_gradient(car) > 0
    assert vehicle.critical_speed(car) == np.inf
    loose = vehicle.Vehicle(cf=200e3, cr=80e3)
    assert vehicle.understeer_gradient(loose) < 0 and np.isfinite(vehicle.critical_speed(loose))


def test_load_transfer_conserves_load_and_lifts_the_inside_wheel():
    car = vehicle.Vehicle()
    loads = vehicle.axle_loads(car, 9.81)
    total = sum(sum(v) for v in loads.values())
    assert total == pytest.approx(car.mass * 9.81)
    inside, outside = loads["front"]
    assert outside > inside > 0
    lifted = vehicle.axle_loads(car, 6 * 9.81)
    assert lifted["front"][0] == 0.0


# ---------- Phase 36: tyres ----------
def test_magic_formula_shape_and_load_sensitivity():
    alpha = np.radians(np.linspace(0, 15, 61))
    fy = tyre.magic_formula(alpha, 4000.0)
    assert fy[0] == 0 and fy.max() <= tyre.mu_peak(4000.0) * 4000.0 + 1e-6
    assert np.argmax(fy) < len(fy) - 1             # peaks, then falls off
    assert tyre.mu_peak(8000.0) < tyre.mu_peak(4000.0)
    assert tyre.combined(0.0, 5000.0, 5000.0) == 5000.0
    assert tyre.combined(5000.0, 5000.0, 5000.0) == 0.0


def test_tyre_warms_up_then_degrades():
    deltas = tyre.stint_lap_deltas(30)
    best = int(np.argmin(deltas))
    assert 0 < best < 29 and deltas[0] > deltas[best] < deltas[-1]
    assert tyre.grip_factor(100.0, 0.0) == pytest.approx(1.0)
    assert tyre.grip_factor(100.0, 1.0) < tyre.grip_factor(100.0, 0.0)


# ---------- Phase 37: aero ----------
def test_symmetric_section_and_thin_airfoil_theory():
    assert abs(aero.wing_cl("0012", 0.0)) < 1e-6
    cl = aero.wing_cl("0012", 4.0)
    assert cl == pytest.approx(2 * np.pi * np.radians(4.0), rel=0.15)
    assert aero.wing_cl("2412", 0.0) > 0.15            # camber gives lift at 0 deg
    with pytest.raises(ValueError):
        aero.naca4("24A2")


def test_ground_effect_increases_downforce():
    far = aero.ground_effect_cl(height=1.0)
    near = aero.ground_effect_cl(height=0.2)
    assert near < far < 0
    up = aero.ground_effect_cl(invert=False, height=1.0)
    assert up > 0


# ---------- Phase 38: FEA ----------
def test_two_bar_truss_statics():
    nodes = np.array([[0, 0, 0], [1, 0, 0], [1, 1, 0]], float)
    res = fea.truss3d(nodes, [(0, 2, 1e-4, 2e11), (1, 2, 1e-4, 2e11)],
                      {0: (True, True, True), 1: (True, True, True), 2: (False, False, True)},
                      np.array([[0, 0, 0], [0, 0, 0], [0, -1000.0, 0]]))
    assert res.force[1] == pytest.approx(-1000.0) and abs(res.force[0]) < 1e-6
    assert res.reactions[1, 1] == pytest.approx(1000.0)
    with pytest.raises(ValueError):
        fea.truss3d(nodes, [(0, 0, 1e-4, 2e11)], {}, np.zeros((3, 3)))
    with pytest.raises(ValueError):
        fea.truss3d(nodes, [(0, 2, 1e-4, 2e11)], {0: (True, True, True)}, np.zeros((3, 3)))


def test_cantilever_matches_beam_theory():
    e, length = 2e11, 2.0
    area, inertia = fea.tube(0.05, 0.003)
    u, forces = fea.frame2d(np.array([[0, 0], [length, 0]], float), [(0, 1, e, area, inertia)],
                            {0: (True, True, True)}, np.array([[0, 0, 0], [0, -1000.0, 0]]))
    assert u[1, 1] == pytest.approx(-1000 * length ** 3 / (3 * e * inertia), rel=1e-9)
    assert forces[0, 2] == pytest.approx(1000 * length, rel=1e-9)   # root bending moment
    assert fea.euler_buckling(e, inertia, 1.0) == pytest.approx(np.pi ** 2 * e * inertia)


def test_double_wishbone_carries_the_load():
    res = fea.double_wishbone()
    assert len(res["members"]) == 6
    assert np.abs(res["force"]).max() > 1000
    assert (res["safety_factor"] > 1).all()
