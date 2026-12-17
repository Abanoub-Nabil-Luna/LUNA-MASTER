"""اختبارات luna_training_load — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_training_load import acwr, monotony, session_load, strain, weekly_load


def test_session_load():
    assert session_load(7, 60) == 420.0
    assert session_load(0, 60) == 0.0
    try:
        session_load(11, 30)
        assert False
    except ValueError:
        pass


def test_weekly_load():
    assert weekly_load([100, 200, 300]) == 600.0
    assert weekly_load([]) == 0.0


def test_monotony():
    assert monotony([100, 100, 100]) == 0.0
    out = monotony([100, 200, 300, 400])
    assert out > 0
    try:
        monotony([])
        assert False
    except ValueError:
        pass


def test_strain():
    assert strain(1000, 2.0) == 2000.0
    try:
        strain(-1, 2.0)
        assert False
    except ValueError:
        pass


def test_acwr():
    assert acwr(800, [400, 400, 400, 400]) == 2.0
    assert acwr(600, [0, 0, 0, 0]) == 0.0
    try:
        acwr(600, [100, 100])
        assert False
    except ValueError:
        pass
