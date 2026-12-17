# -*- coding: utf-8 -*-
"""اختبارات pytest النقية لفهرس الملصقات."""
import pytest

from modules.core.loky_link_sticker_catalog import StickerCatalog


def test_categories_and_grid_stable():
    c = StickerCatalog(per_category=6)
    assert c.categories() == ["ابتسامات", "تحية", "عمل", "أفكار", "حواديث"]
    g = c.grid("عمل")
    assert g[0] == "work_01" and g[-1] == "work_06"


def test_unknown_category_raises():
    c = StickerCatalog()
    with pytest.raises(KeyError):
        c.grid("لا يوجد")


def test_category_of_roundtrip():
    c = StickerCatalog()
    assert c.category_of("smile_03") == "ابتسامات"
    assert c.category_of("idea_12") == "أفكار"
    assert c.category_of("zzz_01") is None
    assert c.category_of("") is None


def test_search_by_category_and_id():
    c = StickerCatalog(per_category=4)
    by_cat = c.search("تحية")
    assert by_cat == [("hello_0" + str(i), "تحية") for i in range(1, 5)]
    by_id = c.search("work")
    assert ("work_02", "عمل") in by_id
    assert c.search("") == []


def test_recents_order_and_cap():
    c = StickerCatalog(recents_cap=3)
    c.mark_used("smile_01")
    c.mark_used("hello_01")
    c.mark_used("work_01")
    c.mark_used("smile_01")   # يتصدر
    assert c.recents() == ["smile_01", "work_01", "hello_01"]
    c.mark_used("idea_01")    # يطرد الأقدم hello_01
    assert "hello_01" not in c.recents()
    assert len(c.recents()) == 3


def test_mark_unknown_sticker_raises():
    c = StickerCatalog()
    with pytest.raises(KeyError):
        c.mark_used("nope_99")


def test_clear_recents_returns_count():
    c = StickerCatalog()
    c.mark_used("smile_01")
    c.mark_used("smile_02")
    assert c.clear_recents() == 2
    assert c.recents() == []


def test_validation():
    with pytest.raises(ValueError):
        StickerCatalog(recents_cap=0)
    with pytest.raises(ValueError):
        StickerCatalog(per_category=0)
