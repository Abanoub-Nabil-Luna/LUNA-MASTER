"""اختبارات luna_cravings_log — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_cravings_log import (
    average_intensity,
    intensity_trend,
    log_entry,
    stress_share,
    top_trigger,
)


def _log():
    return [
        log_entry(8 * 60, "stress", 7),
        log_entry(10 * 60, "boredom", 4),
        log_entry(15 * 60, "stress", 3),
        log_entry(20 * 60, "habit", 2),
    ]


def test_log_entry():
    entry = log_entry(600, "stress", 5)
    assert entry == {"time": 600.0, "trigger": "stress", "intensity": 5}
    try:
        log_entry(600, "magic", 5)
        assert False
    except KeyError:
        pass
    try:
        log_entry(600, "stress", 11)
        assert False
    except ValueError:
        pass


def test_top_trigger():
    assert top_trigger(_log()) == "stress"
    assert top_trigger([]) is None


def test_average_intensity():
    values = _log()
    assert average_intensity(values) == 4.0
    assert average_intensity([]) == 0.0


def test_stress_share():
    assert stress_share(_log()) == 50.0
    assert stress_share([]) == 0.0


def test_intensity_trend():
    assert intensity_trend(_log()) == "down"
    rising = [log_entry(i * 60, "stress", value) for i, value in enumerate([2, 3, 6, 7])]
    assert intensity_trend(rising) == "up"
    try:
        intensity_trend([])
        assert False
    except ValueError:
        pass
