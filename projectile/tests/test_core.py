import math

import pytest

import projectile

def _raises(fn, exc=ValueError):
    try:
        fn()
    except exc:
        return True
    return False

P0 = (0.0, 0.0)
V0 = (10.0, 10.0)


def _p():
    return projectile.Projectile(9.8)

CASES = [
    ("at", lambda: len(_p().at(P0, V0, 0.5)) == 2),
    ("t0", lambda: abs(math.dist(_p().at(P0, V0, 0.0), P0)) < 1e-9),
    ("y", lambda: abs(_p().at(P0, V0, 1.0)[1] - (10.0 - 4.9)) < 1e-9),
    ("time", lambda: abs(_p().time_to_height(P0, V0, 5.0) - 0.5) < 1e-6),
    ("apex", lambda: abs(_p().apex(V0)[1] - (100.0 / 19.6)) < 1e-9),
    ("bad_gravity", lambda: _raises(lambda: projectile.Projectile(0.0))),
    ("bad_v0", lambda: _raises(lambda: _p().at(P0, (0.0,), 1.0))),
    ("bad_t", lambda: _raises(lambda: _p().at(P0, V0, -1.0))),
    ("type", lambda: isinstance(_p().at(P0, V0, 0.5), tuple)),
    ("det", lambda: _p().at(P0, V0, 0.5) == _p().at(P0, V0, 0.5)),
    ("nan", lambda: _raises(lambda: _p().at(P0, V0, float('nan')))),
    ("no_mut", lambda: _p().apex(V0) is not None),
    ("apex_type", lambda: isinstance(_p().apex(V0), tuple)),
    ("unreachable", lambda: _p().time_to_height(P0, V0, 1000.0) is None),
    ("float_time", lambda: isinstance(_p().time_to_height(P0, V0, 5.0), float)),
]


@pytest.mark.parametrize("name,check", CASES, ids=[c[0] for c in CASES])
def test_spec(name, check):
    assert check() is True
