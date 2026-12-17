# -*- coding: utf-8 -*-
"""اختبارات علامة التقدم (pytest)."""

import pytest

from modules.core.loky_link_watermark import SyncWatermark


def test_advance_and_read():
    w = SyncWatermark()
    assert w.advance("d1", 10, 1.0) is True
    assert w.last_seq("d1") == 10
    assert w.advance("d1", 5, 2.0) is False   # رجعي
    assert w.last_seq("d1") == 10
    assert w.advance("d1", 11, 3.0) is True


def test_equal_seq_rejected():
    w = SyncWatermark()
    w.advance("d", 7, 0.0)
    assert w.advance("d", 7, 1.0) is False


def test_should_process():
    w = SyncWatermark()
    w.advance("d", 100, 0.0)
    assert w.should_process("d", 101) is True
    assert w.should_process("d", 100) is False
    assert w.should_process("d", 99) is False
    assert w.should_process("جديد", 1) is True


def test_unknown_device_zero():
    assert SyncWatermark().last_seq("ghost") == 0


def test_state_snapshot():
    w = SyncWatermark()
    w.advance("d", 5, 42.0)
    s = w.state_of("d")
    assert s is not None and s.last_seq == 5 and s.updated_at == 42.0
    assert w.state_of("ghost") is None


def test_cap_evicts_least_recent():
    w = SyncWatermark(max_devices=2)
    w.advance("a", 1, 1.0)
    w.advance("b", 1, 2.0)
    w.advance("c", 1, 3.0)  # a (الأقدم تحديثًا) يُطرد
    assert w.devices() == ["b", "c"]
    assert w.last_seq("a") == 0


def test_reset_device():
    w = SyncWatermark()
    w.advance("d", 9, 0.0)
    assert w.reset_device("d") is True
    assert w.reset_device("d") is False
    assert w.last_seq("d") == 0


def test_validation():
    with pytest.raises(ValueError):
        SyncWatermark().advance("", 1, 0.0)
    with pytest.raises(ValueError):
        SyncWatermark().advance("d", -1, 0.0)
    with pytest.raises(ValueError):
        SyncWatermark(max_devices=0)
