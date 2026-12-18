"""اختبارات luna_water_reminder — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_water_reminder import (
    daily_target_ml,
    glasses_needed,
    hydration_status,
    intake_schedule,
    progress_pct,
)


def test_daily_target_ml():
    assert daily_target_ml(60) == 1980.0
    assert daily_target_ml(70) == 2310.0
    try:
        daily_target_ml(0)
        assert False
    except ValueError:
        pass


def test_glasses_needed():
    assert glasses_needed(1980) == 8
    assert glasses_needed(500) == 2
    assert glasses_needed(0) == 0


def test_intake_schedule():
    times = intake_schedule(7, 23, 4)
    assert len(times) == 4
    assert times[0] == 7
    assert times[1] == 10
    assert times[2] == 13
    assert times[3] == 16
    try:
        intake_schedule(7, 23, 0)
        assert False
    except ValueError:
        pass


def test_progress_pct():
    assert progress_pct(990, 1980) == 50.0
    assert progress_pct(2500, 1980) == 100.0
    try:
        progress_pct(-1, 100)
        assert False
    except ValueError:
        pass


def test_hydration_status():
    assert hydration_status(100) == "done"
    assert hydration_status(60) == "on_track"
    assert hydration_status(20) == "behind"
    try:
        hydration_status(-5)
        assert False
    except ValueError:
        pass
