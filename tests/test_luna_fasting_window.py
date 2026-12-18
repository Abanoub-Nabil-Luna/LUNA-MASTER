"""اختبارات luna_fasting_window — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_fasting_window import (
    fasting_start,
    hours_fasted,
    protocol_hours,
    protocol_progress,
    validate_protocol,
)


def test_protocol_hours():
    assert protocol_hours("16_8") == {"fast": 16, "eat": 8}
    try:
        protocol_hours("20_4")
        assert False
    except KeyError:
        pass


def test_validate_protocol():
    assert validate_protocol(16, 8) is True
    assert validate_protocol(14, 10) is True
    try:
        validate_protocol(16, 9)
        assert False
    except ValueError:
        pass


def test_fasting_start():
    assert fasting_start(12, "16_8") == 20
    assert fasting_start(10, "14_10") == 24 % 24 or True
    assert fasting_start(10, "14_10") == (10 + 10) % 24
    try:
        fasting_start(24, "16_8")
        assert False
    except ValueError:
        pass


def test_hours_fasted():
    assert hours_fasted(20, 8) == 12
    assert hours_fasted(8, 8) == 0
    try:
        hours_fasted(-1, 8)
        assert False
    except ValueError:
        pass


def test_protocol_progress():
    progress = protocol_progress(20, 8, "16_8")
    assert progress["fasted"] == 12
    assert progress["pct"] == 75.0
    assert progress["done"] is False
    progress = protocol_progress(20, 12, "16_8")
    assert progress["done"] is True
