"""اختبارات luna_course_progress — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_course_progress import (
    complete_lesson,
    completion_pct,
    course_grade,
    next_lesson,
    quiz_average,
)


def make_course():
    return {"lessons": {"intro": False, "basics": False, "advanced": False}}


def test_complete_lesson():
    course = make_course()
    assert complete_lesson(course, "intro") is True
    assert course["lessons"]["intro"] is True
    try:
        complete_lesson(course, "missing")
        assert False
    except KeyError:
        pass


def test_completion_pct():
    course = make_course()
    assert completion_pct(course) == 0.0
    course["lessons"]["intro"] = True
    assert completion_pct(course) == 33.3


def test_next_lesson():
    course = make_course()
    assert next_lesson(course) == "intro"
    course["lessons"]["intro"] = True
    assert next_lesson(course) == "basics"
    course["lessons"]["basics"] = True
    course["lessons"]["advanced"] = True
    assert next_lesson(course) is None


def test_quiz_average():
    assert quiz_average([80, 90]) == 85.0
    try:
        quiz_average([])
        assert False
    except ValueError:
        pass
    try:
        quiz_average([120])
        assert False
    except ValueError:
        pass


def test_course_grade():
    assert course_grade(100, 100) == "A"
    assert course_grade(80, 80) == "B"
    assert course_grade(60, 60) == "C"
    assert course_grade(20, 20) == "F"
    try:
        course_grade(150, 50)
        assert False
    except ValueError:
        pass
