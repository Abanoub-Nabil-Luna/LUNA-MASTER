"""اختبارات luna_nap_planner — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_nap_planner import (
    caffeine_cutoff,
    grogginess_risk,
    nap_length,
    nap_window,
    wake_time,
)


def test_nap_length():
    assert nap_length("power") == 20
    assert nap_length("full_cycle") == 90
    try:
        nap_length("siesta")
        assert False
    except KeyError:
        pass


def test_wake_time():
    assert wake_time(13 * 60, "power") == 13 * 60 + 20
    assert wake_time(23 * 60 + 50, "full_cycle") == 1 * 60 + 20
    try:
        wake_time(-5, "power")
        assert False
    except ValueError:
        pass


def test_nap_window():
    assert nap_window(14 * 60) is True
    assert nap_window(13 * 60) is True
    assert nap_window(12 * 60) is False
    assert nap_window(17 * 60) is False


def test_caffeine_cutoff():
    out = caffeine_cutoff(6 * 60, 23 * 60)
    assert out == 0
    out2 = caffeine_cutoff(7 * 60, 23 * 60)
    assert out2 == 1440 - 60
    try:
        caffeine_cutoff(-1, 1000)
        assert False
    except ValueError:
        pass


def test_grogginess_risk():
    assert grogginess_risk(20) == "low"
    assert grogginess_risk(45) == "high"
    assert grogginess_risk(90) == "medium"
    try:
        grogginess_risk(-1)
        assert False
    except ValueError:
        pass
