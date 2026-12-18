"""اختبارات luna_mindful_bites — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_mindful_bites import (
    chew_score,
    pace_rating,
    pauses_needed,
    session_summary,
    water_sips,
)


def test_pace_rating():
    assert pace_rating(20, 20) == "slow"
    assert pace_rating(10, 30) == "balanced"
    assert pace_rating(10, 100) == "rushed"
    assert pace_rating(10, 0) == "no_food"
    try:
        pace_rating(-1, 10)
        assert False
    except ValueError:
        pass


def test_chew_score():
    assert chew_score(20) == 100.0
    assert chew_score(10) == 50.0
    assert chew_score(40) == 100.0
    assert chew_score(0, 20) == 0.0
    try:
        chew_score(-1)
        assert False
    except ValueError:
        pass


def test_pauses_needed():
    assert pauses_needed(20) == 4
    assert pauses_needed(19) == 3
    assert pauses_needed(4) == 0
    try:
        pauses_needed(10, 0)
        assert False
    except ValueError:
        pass


def test_water_sips():
    assert water_sips(25) == 2
    assert water_sips(9) == 0
    assert water_sips(0) == 0


def test_session_summary():
    summary = session_summary(15, 30, 20)
    assert summary["pace"] == "slow"
    assert summary["chew_pct"] == 100.0
    assert summary["pauses"] == 3
