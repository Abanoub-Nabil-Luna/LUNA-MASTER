# -*- coding: utf-8 -*-
"""اختبارات pytest النقية لتفضيلات الكثافة."""
import pytest

from modules.core.loky_link_chat_density import MODES, ChatDensityPrefs


def test_default_comfort():
    p = ChatDensityPrefs()
    assert p.mode == "comfort"
    assert p.bubble_gap_dp() == 6
    assert p.hide_inline_timestamps() is False


def test_set_and_values():
    p = ChatDensityPrefs()
    p.set_mode("compact")
    assert p.bubble_gap_dp() == 2
    assert p.thumbnail_max_dp() == 96
    assert p.hide_inline_timestamps() is True
    p.set_mode("roomy")
    assert p.bubble_gap_dp() == 12
    assert p.thumbnail_max_dp() == 180


def test_unknown_mode_rejected():
    p = ChatDensityPrefs()
    with pytest.raises(ValueError):
        p.set_mode("spacious")


def test_cycle_order():
    p = ChatDensityPrefs()
    assert p.cycle() == "roomy"
    assert p.cycle() == "compact"
    assert p.cycle() == "comfort"


def test_labels_arabic():
    p = ChatDensityPrefs()
    assert p.label_ar() == "مريح"
    p.set_mode("compact")
    assert p.label_ar() == "مضغوط"


def test_bubble_metrics():
    p = ChatDensityPrefs()
    m = p.bubble_metrics(120)
    assert m["max_width_dp"] == 300   # comfort: 140*2+20
    assert m["padding_dp"] == 10
    p.set_mode("roomy")
    assert p.bubble_metrics(5)["padding_dp"] == 14
    with pytest.raises(ValueError):
        p.bubble_metrics(-1)


def test_modes_tuple():
    assert MODES == ("compact", "comfort", "roomy")
