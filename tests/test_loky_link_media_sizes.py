# -*- coding: utf-8 -*-
"""اختبارات أحجام الوسائط — pytest محلي خالص."""

import pytest

from modules.core.loky_link_media_sizes import (
    MediaSizesError,
    is_uploadable,
    limit_for,
    limits_summary,
    reject_reason,
    to_unit,
)


def test_limits():
    assert limit_for("image") == 10 * 1024 * 1024
    assert limit_for("VIDEO") == 50 * 1024 * 1024  # تجاهل حالة الأحرف
    assert limit_for("hologram") is None
    assert limit_for("") is None


def test_uploadable():
    assert is_uploadable("image", 1024) is True
    assert is_uploadable("video", 50 * 1024 * 1024) is True  # حد بالضبط
    assert is_uploadable("video", 50 * 1024 * 1024 + 1) is False
    assert is_uploadable("image", 0) is False
    assert is_uploadable("image", -1) is False
    assert is_uploadable("ghost", 100) is False
    assert is_uploadable("audio", "كبير") is False
    assert is_uploadable("audio", True) is False  # منطقي مرفوض


def test_reject_reason():
    assert reject_reason("image", 100) is None
    assert "غير معروف" in reject_reason("exe", 100)
    assert "حجم غير صالح" in reject_reason("image", 0)
    assert "يتجاوز" in reject_reason("image", 11 * 1024 * 1024)


def test_units_and_summary():
    assert to_unit(2048, "kb") == 2.0
    assert to_unit(1024 * 1024, "mb") == 1.0
    assert to_unit(2 * 1024 * 1024 * 1024, "gb") == 2.0
    with pytest.raises(MediaSizesError):
        to_unit(100, "tb")
    s = limits_summary()
    assert s["صور"] == "10.0 ميغابايت"
    assert s["فيديو"] == "50.0 ميغابايت"
    assert len(s) == 4
