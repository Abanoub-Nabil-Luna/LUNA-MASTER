# -*- coding: utf-8 -*-
"""اختبارات pytest النقية لمرشح المنتقي."""
import pytest

from modules.core.loky_link_picker_filters import MediaItem, PickerFilter

MB = 1024 * 1024


def img(iid: str, mb: float, at: int) -> MediaItem:
    return MediaItem(iid, "image/png", int(mb * MB), at)


def vid(iid: str, mb: float, at: int) -> MediaItem:
    return MediaItem(iid, "video/mp4", int(mb * MB), at)


def test_acceptable_by_type_and_size():
    f = PickerFilter()
    assert f.acceptable(img("a", 5, 1)) is True
    assert f.acceptable(vid("b", 40, 2)) is True
    assert f.acceptable(img("c", 20, 3)) is False
    assert f.acceptable(vid("d", 99, 4)) is False
    assert f.acceptable(MediaItem("e", "application/zip", 100, 5)) is False
    assert f.acceptable(img("f", 0, 6)) is False


def test_filter_sorts_and_caps():
    f = PickerFilter(display_cap=2)
    out = f.filter_items([img("old", 1, 100), img("new", 1, 300),
                          img("mid", 1, 200), vid("big", 99, 400)])
    assert [i.item_id for i in out] == ["new", "mid"]


def test_exclusion_reasons():
    f = PickerFilter()
    assert f.exclusion_reason(img("a", 20, 1)) == "صورة أكبر من الحد"
    assert f.exclusion_reason(vid("b", 99, 2)) == "فيديو أكبر من الحد"
    assert f.exclusion_reason(MediaItem("c", "text/plain", 10, 3)) == "نوع غير مدعوم"
    assert f.exclusion_reason(img("d", 0, 4)) == "ملف فارغ"
    assert f.exclusion_reason(img("e", 1, 5)) is None


def test_stats_counts():
    f = PickerFilter()
    items = [img("a", 1, 1), img("b", 20, 2), vid("c", 60, 3)]
    assert f.stats(items) == {"accepted": 1, "excluded": 2}


def test_stable_tiebreak_by_id():
    f = PickerFilter()
    out = f.filter_items([img("b", 1, 500), img("a", 1, 500)])
    assert [i.item_id for i in out] == ["a", "b"]


def test_validation():
    with pytest.raises(ValueError):
        PickerFilter(max_image_bytes=0)
    with pytest.raises(ValueError):
        PickerFilter(max_video_bytes=1024)
    with pytest.raises(ValueError):
        PickerFilter(display_cap=5)
