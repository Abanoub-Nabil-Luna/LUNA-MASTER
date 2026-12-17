"""اختبارات luna_warmup_routine — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_warmup_routine import (
    PHASES,
    phase_minutes,
    scale_for_intensity,
    sequence,
    total_minutes,
)


def test_phase_minutes():
    assert phase_minutes("mobility", 50) == 3
    assert phase_minutes("mobility", 100) == 6
    assert phase_minutes("pulse_raiser", 60) == 3
    try:
        phase_minutes("unknown", 60)
        assert False
    except KeyError:
        pass
    try:
        phase_minutes("mobility", 0)
        assert False
    except ValueError:
        pass


def test_total_minutes():
    total = total_minutes(60)
    assert total == sum(phase_minutes(p, 60) for p in PHASES)
    assert total_minutes(1) >= 9


def test_sequence():
    assert sequence() == ["pulse_raiser", "mobility", "movement_prep"]
    assert sequence() == list(PHASES)


def test_scale_for_intensity():
    assert scale_for_intensity(10, "moderate") == 10.0
    assert scale_for_intensity(10, "light") == 7.0
    assert scale_for_intensity(10, "hard") == 13.0
    try:
        scale_for_intensity(10, "extreme")
        assert False
    except ValueError:
        pass
