import math

import pytest

import turretaim

def _raises(fn, exc=ValueError):
    try:
        fn()
    except exc:
        return True
    return False

def _t():
    return turretaim.TurretAim(32, 1e-6)

CASES = [
    ("static", lambda: abs(math.dist(_t().solve((0.0, 0.0), (10.0, 0.0), (0.0, 0.0), 10.0), (10.0, 0.0))) < 1e-6),
    ("lead", lambda: isinstance(_t().solve((0.0, 0.0), (10.0, 0.0), (0.0, 5.0), 20.0), tuple)),
    ("iterations", lambda: _t().solve((0.0, 0.0), (10.0, 0.0), (0.0, 5.0), 20.0) and _t().iterations() >= 1),
    ("feasible", lambda: isinstance(_t().solve((0.0, 0.0), (10.0, 0.0), (1000.0, 0.0), 1.0), tuple)),
    ("bad_speed", lambda: _raises(lambda: _t().solve((0.0, 0.0), (1.0, 0.0), (0.0, 0.0), 0.0))),
    ("bad_iters", lambda: _raises(lambda: turretaim.TurretAim(0, 1e-6))),
    ("bad_tol", lambda: _raises(lambda: turretaim.TurretAim(8, 0.0))),
    ("bad_target", lambda: _raises(lambda: _t().solve((0.0, 0.0), (1.0,), (0.0, 0.0), 1.0))),
    ("type", lambda: isinstance(_t().solve((0.0, 0.0), (5.0, 0.0), (0.0, 0.0), 5.0), tuple)),
    ("det", lambda: _t().solve((0.0, 0.0), (5.0, 0.0), (0.0, 1.0), 5.0) == _t().solve((0.0, 0.0), (5.0, 0.0), (0.0, 1.0), 5.0)),
    ("nan", lambda: _raises(lambda: _t().solve((0.0, 0.0), (float('nan'), 0.0), (0.0, 0.0), 1.0))),
    ("no_mut", lambda: _t().solve((0.0, 0.0), (3.0, 3.0), (0.0, 0.0), 3.0) is not None),
    ("iters_type", lambda: _t().solve((0.0, 0.0), (1.0, 0.0), (0.0, 0.0), 1.0) and isinstance(_t().iterations(), int)),
    ("feasible_type", lambda: _t().solve((0.0, 0.0), (1.0, 0.0), (0.0, 0.0), 1.0) and isinstance(_t().feasible(), bool)),
    ("float_aim", lambda: isinstance(_t().solve((0.0, 0.0), (2.0, 0.0), (0.0, 0.0), 2.0)[0], float)),
]


@pytest.mark.parametrize("name,check", CASES, ids=[c[0] for c in CASES])
def test_spec(name, check):
    assert check() is True
