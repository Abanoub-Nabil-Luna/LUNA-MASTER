# -*- coding: utf-8 -*-
"""اختبارات pytest النقية لماسح انتهاء الصلاحية."""
import pytest

from modules.core.loky_link_message_expiry import ExpirySweeper

H = 3_600_000
D = 24 * H


def test_arm_presets_and_off():
    s = ExpirySweeper()
    assert s.arm("m1", "hour", 0) == H
    assert s.arm("m2", "day", 0) == D
    assert s.arm("m3", "off", 0) is None
    assert s.armed_count() == 2


def test_unknown_preset_rejected():
    s = ExpirySweeper()
    with pytest.raises(ValueError):
        s.arm("m", "year", 0)


def test_expired_now_cleans():
    s = ExpirySweeper()
    s.arm("a", "hour", 0)
    s.arm("b", "day", 0)
    assert s.expired_now(H - 1) == []
    assert s.expired_now(H) == ["a"]
    assert s.expired_now(H + 1) == []
    assert s.armed_count() == 1


def test_batches_respect_cap():
    s = ExpirySweeper(batch_cap=3)
    for i in range(7):
        s.arm("m" + str(i), "hour", 0)
    batches = s.sweep_batches(H)
    assert [len(b) for b in batches] == [3, 3, 1]


def test_seconds_left_and_disarm():
    s = ExpirySweeper()
    s.arm("m", "hour", 0)
    assert s.seconds_left("m", 0) == 3600
    assert s.seconds_left("m", H // 2) == 1800
    assert s.seconds_left("ghost", 0) is None
    assert s.disarm("m") is True
    assert s.seconds_left("m", 0) is None


def test_report_tuple():
    s = ExpirySweeper()
    s.arm("a", "hour", 0)
    s.arm("b", "week", 0)
    swept, armed = s.report(H)
    assert swept == 1 and armed == 1


def test_validation():
    s = ExpirySweeper()
    with pytest.raises(ValueError):
        s.arm(" ", "hour", 0)
    with pytest.raises(ValueError):
        s.arm("m", "hour", -1)
    with pytest.raises(ValueError):
        ExpirySweeper(batch_cap=0)
