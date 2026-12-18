"""اختبارات luna_pantry_staples — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_pantry_staples import (
    STAPLES,
    missing_staples,
    pantry_score,
    refill_plan,
    runs_out_in,
    shopping_list,
)


def test_missing_staples():
    missing = missing_staples(["rice", "oil"])
    assert "flour" in missing and "salt" in missing
    assert missing_staples(list(STAPLES)) == []
    try:
        missing_staples("rice")
        assert False
    except TypeError:
        pass


def test_shopping_list():
    items = shopping_list(["rice"])
    assert "pasta" in items
    assert items["pasta"] == 1
    custom = shopping_list(["rice"], {"pasta": 3})
    assert custom["pasta"] == 3


def test_pantry_score():
    assert pantry_score(list(STAPLES)) == 100
    assert pantry_score([]) == 0
    out = pantry_score(["rice", "pasta"])
    assert out == 25


def test_refill_plan():
    assert refill_plan([]) == ["rice", "pasta"]
    assert refill_plan(list(STAPLES)) == []
    try:
        refill_plan([], 0)
        assert False
    except ValueError:
        pass


def test_runs_out_in():
    counts = {"rice": 10, "pasta": 4}
    assert runs_out_in(counts, 2) == 2.0
    assert runs_out_in({}, 2) is None
    try:
        runs_out_in({"rice": 5}, 0)
        assert False
    except ValueError:
        pass
