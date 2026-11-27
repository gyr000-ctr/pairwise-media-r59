import math

import pytest

import difficultycurve

def _raises(fn, exc=ValueError):
    try:
        fn()
    except exc:
        return True
    return False

P = [(1, 1.0), (5, 2.0), (10, 4.0)]


def _d():
    return difficultycurve.DifficultyCurve(P)

CASES = [
    ("through", lambda: abs(_d().value(5) - 2.0) < 1e-9),
    ("start", lambda: abs(_d().value(1) - 1.0) < 1e-9),
    ("end", lambda: abs(_d().value(10) - 4.0) < 1e-9),
    ("monotone", lambda: _d().value(2) <= _d().value(9)),
    ("slope", lambda: isinstance(_d().slope(5), float)),
    ("non_monotone", lambda: _raises(lambda: difficultycurve.DifficultyCurve([(1, 4.0), (5, 1.0)]))),
    ("too_few", lambda: _raises(lambda: difficultycurve.DifficultyCurve([(1, 1.0)]))),
    ("bad_level", lambda: _raises(lambda: _d().value(0))),
    ("type", lambda: isinstance(_d().value(3), float)),
    ("det", lambda: _d().value(3) == _d().value(3)),
    ("nan", lambda: _raises(lambda: _d().value(float('nan')))),
    ("no_mut", lambda: _d().value(7) is not None),
    ("slope_type", lambda: isinstance(_d().slope(3), float)),
    ("clamp", lambda: _d().value(100) >= _d().value(10) - 1e-9),
    ("float", lambda: isinstance(_d().value(4), float)),
]


@pytest.mark.parametrize("name,check", CASES, ids=[c[0] for c in CASES])
def test_spec(name, check):
    assert check() is True
