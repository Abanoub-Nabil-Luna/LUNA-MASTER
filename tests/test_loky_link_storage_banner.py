# -*- coding: utf-8 -*-
"""اختبارات pytest النقية لحالة شريط التخزين."""
import pytest

from modules.core.loky_link_storage_banner import StorageBannerState


def test_levels():
    s = StorageBannerState()
    assert s.level(50) == "ok"
    assert s.level(90) == "warn"
    assert s.level(96) == "critical"


def test_show_once_per_change():
    s = StorageBannerState()
    assert s.should_show(90) is True
    assert s.should_show(92) is False
    assert s.should_show(97) is True    # تصاعد
    assert s.should_show(50) is False   # طبيعي: إخفاء وضبط
    assert s.should_show(90) is True    # تحذير من جديد


def test_texts():
    s = StorageBannerState()
    assert s.text(10) == ""
    assert "تنخفض" in s.text(90)
    assert "نظّف" in s.text(97)


def test_cleanup_suggestion():
    s = StorageBannerState()
    assert s.cleanup_suggestion(10) is None
    assert "45 يومًا" in s.cleanup_suggestion(45)
    with pytest.raises(ValueError):
        s.cleanup_suggestion(-1)


def test_snapshot_tuple():
    s = StorageBannerState()
    lvl, show, txt = s.snapshot(90)
    assert lvl == "warn" and show is True and "تنخفض" in txt
    lvl2, show2, txt2 = s.snapshot(92)
    assert lvl2 == "warn" and show2 is False


def test_validation():
    with pytest.raises(ValueError):
        StorageBannerState(warn_percent=0)
    with pytest.raises(ValueError):
        StorageBannerState(warn_percent=96, critical_percent=95)
    s = StorageBannerState()
    with pytest.raises(ValueError):
        s.level(150)
