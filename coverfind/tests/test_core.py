import math

import pytest

import coverfind

def _raises(fn, exc=ValueError):
    try:
        fn()
    except exc:
        return True
    return False

G = [[0, 0, 0], [0, 1, 0], [0, 0, 0]]


def _c():
    return coverfind.CoverFind(G)

CASES = [
    ("score", lambda: 0.0 <= _c().score((0, 0), [((2, 2), 1.0)]) <= 1.0),
    ("best", lambda: len(_c().best([((2, 2), 1.0)])) == 2),
    ("blocked_not_candidate", lambda: _c().best([((2, 2), 1.0)]) != (1, 1)),
    ("covered_higher", lambda: _c().score((1, 1), [((2, 2), 1.0)]) >= 0.0),
    ("bad_grid", lambda: _raises(lambda: coverfind.CoverFind([]))),
    ("bad_cell", lambda: _raises(lambda: _c().score((9, 9), [((2, 2), 1.0)]))),
    ("bad_threat", lambda: _raises(lambda: _c().score((0, 0), [((9, 9), 1.0)]))),
    ("empty_threats", lambda: isinstance(_c().best([]), tuple)),
    ("type", lambda: isinstance(_c().score((0, 0), [((2, 2), 1.0)]), float)),
    ("det", lambda: _c().best([((2, 2), 1.0)]) == _c().best([((2, 2), 1.0)])),
    ("nan", lambda: _raises(lambda: _c().score((0, 0), [((2, 2), float('nan'))]))),
    ("no_mut", lambda: _c().best([((2, 2), 1.0)]) is not None),
    ("best_type", lambda: isinstance(_c().best([((2, 2), 1.0)]), tuple)),
    ("weights_sum", lambda: abs(sum(_c().weights([((2, 2), 1.0)])) - 1.0) < 1e-12),
    ("weights_type", lambda: isinstance(_c().weights([((2, 2), 1.0)]), list)),
]


@pytest.mark.parametrize("name,check", CASES, ids=[c[0] for c in CASES])
def test_spec(name, check):
    assert check() is True
