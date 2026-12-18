"""اختبارات luna_reading_list — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_reading_list import (
    finish_date,
    mark_finished,
    reading_hours,
    unfinished,
    year_plan,
)


def test_reading_hours():
    assert reading_hours(300) == 10.0
    assert reading_hours(0) == 0.0
    try:
        reading_hours(-1)
        assert False
    except ValueError:
        pass


def test_finish_date():
    assert finish_date(300, 30) == 10
    assert finish_date(301, 30) == 11
    assert finish_date(0, 30) == 0
    try:
        finish_date(100, 0)
        assert False
    except ValueError:
        pass


def test_mark_finished():
    books = {"clean_code": {"done": False}}
    mark_finished(books, "clean_code")
    assert books["clean_code"]["done"] is True
    try:
        mark_finished(books, "unknown")
        assert False
    except KeyError:
        pass


def test_unfinished():
    books = {
        "a": {"done": False},
        "b": {"done": True},
        "c": {},
    }
    assert unfinished(books) == ["a", "c"]


def test_year_plan():
    plan = year_plan(2)
    assert plan == {"year": 24, "pages": 6000}
    assert year_plan(0) == {"year": 0, "pages": 0}
