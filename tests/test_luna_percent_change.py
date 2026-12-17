"""اختبارات luna_percent_change — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_percent_change import (
        apply_percent,
        change_direction,
        cumulative_growth,
        percent_change,
        percent_difference,
        percent_of,
        reverse_percent,
        series_changes,
)


def test_percent_of():
        assert percent_of(25, 200) == 12.5
        assert percent_of(1, 3) == 33.3333


def test_percent_of_zero():
        try:
                percent_of(1, 0)
                assert False, "expected ValueError"
        except ValueError:
                pass


def test_percent_change():
        assert percent_change(100, 150) == 50.0
        assert percent_change(-100, -50) == 50.0
        assert percent_change(80, 40) == -50.0


def test_change_direction():
        assert change_direction(10, 11) == "up"
        assert change_direction(10, 9) == "down"
        assert change_direction(10, 10) == "flat"
        assert change_direction(10, 10.5, tolerance=1) == "flat"


def test_apply_reverse():
        assert apply_percent(200, 10) == 220.0
        assert reverse_percent(220, 10) == 200.0


def test_percent_difference():
        assert percent_difference(100, 120) == 18.1818


def test_series_changes():
        out = series_changes([100, 110, 0, 20])
        assert out[0] == 10.0
        assert out[1] is None
        assert out[2] == 100.0


def test_cumulative_growth():
        out = cumulative_growth([100, 150, 75])
        assert out == [0.0, 50.0, -25.0]


def test_cumulative_bad():
        try:
                cumulative_growth([0, 1])
                assert False, "expected ValueError"
        except ValueError:
                pass
