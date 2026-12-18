"""اختبارات luna_wake_light — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_wake_light import (
    alarm_vs_light,
    brightness_at,
    light_steps,
    lux_advice,
    season_sunrise,
)


def test_light_steps():
    steps = light_steps(30)
    assert steps == [(0, 10), (15.0, 40), (30.0, 100)]
    try:
        light_steps(0)
        assert False
    except ValueError:
        pass


def test_brightness_at():
    assert brightness_at(0, 30) == 10.0
    assert brightness_at(15, 30) == 55.0
    assert brightness_at(30, 30) == 100.0
    assert brightness_at(45, 30) == 100.0
    try:
        brightness_at(-1, 30)
        assert False
    except ValueError:
        pass


def test_alarm_vs_light():
    assert alarm_vs_light(420, 400) == 20
    assert alarm_vs_light(400, 420) == -20
    assert alarm_vs_light(420, 420) == 0
    try:
        alarm_vs_light(-5, 400)
        assert False
    except ValueError:
        pass


def test_lux_advice():
    assert lux_advice(20) == "close"
    assert lux_advice(50) == "medium"
    assert lux_advice(100) == "far"
    try:
        lux_advice(-1)
        assert False
    except ValueError:
        pass


def test_season_sunrise():
    assert season_sunrise(6) == 300
    assert season_sunrise(12) == 420
    assert season_sunrise(3) == 360
    try:
        season_sunrise(0)
        assert False
    except ValueError:
        pass
