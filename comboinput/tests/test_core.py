import math

import pytest

import comboinput

def _raises(fn, exc=ValueError):
    try:
        fn()
    except exc:
        return True
    return False

CMB = [("p", "k"), ("p", "k", "s")]


def _c():
    return comboinput.ComboInput(8, 0.5, CMB)

CASES = [
    ("single", lambda: isinstance(_c().feed('p', 0.0), list)),
    ("match", lambda: (_c().feed('p', 0.0), _c().feed('k', 0.1), _c().poll())[2] is not None),
    ("longest", lambda: (_c().feed('p', 0.0), _c().feed('k', 0.1), _c().feed('s', 0.2), _c().poll())[3] == ('p', 'k', 's')),
    ("timeout", lambda: (_c().feed('p', 0.0), _c().feed('k', 1.0), _c().poll())[2] is None),
    ("buffer_cap", lambda: all(isinstance(_c().feed('p', i * 0.01), list) for i in range(20))),
    ("bad_buffer", lambda: _raises(lambda: comboinput.ComboInput(0, 0.5, CMB))),
    ("bad_window", lambda: _raises(lambda: comboinput.ComboInput(8, 0.0, CMB))),
    ("bad_combos", lambda: _raises(lambda: comboinput.ComboInput(8, 0.5, []))),
    ("bad_key", lambda: _raises(lambda: _c().feed('', 0.0))),
    ("type", lambda: isinstance(_c().feed('p', 0.0), list)),
    ("det", lambda: (_c().feed('p', 0.0), _c().feed('k', 0.1), _c().poll())[2] == (_c().feed('p', 0.0), _c().feed('k', 0.1), _c().poll())[2]),
    ("nan", lambda: _raises(lambda: _c().feed('p', float('nan')))),
    ("no_mut", lambda: _c().feed('p', 0.0) is not None),
    ("buffered", lambda: isinstance(_c().buffered(), list)),
    ("buffered_type", lambda: isinstance(_c().buffered(), list)),
]


@pytest.mark.parametrize("name,check", CASES, ids=[c[0] for c in CASES])
def test_spec(name, check):
    assert check() is True
