# -*- coding: utf-8 -*-
"""اختبارات pytest النقية لبناء الأوصاف البديلة."""
import pytest

from modules.core.loky_link_alt_text import AltTextBuilder


def test_image_description():
    b = AltTextBuilder()
    d = b.describe("image", "1200×800", 500_000)
    assert d.startswith("صورة 1200×800")
    assert "488 كيلوبايت" in d


def test_kinds_and_fallback():
    b = AltTextBuilder()
    assert b.describe("audio", "0:45", 100).startswith("مقطع صوتي 0:45")
    assert b.describe("video", "", 100).startswith("مقطع مرئي")
    assert b.describe("pdf", "تقرير", 100).startswith("ملف تقرير")
    assert b.describe("weird", "", 10).startswith("مرفق")


def test_human_size_stages():
    b = AltTextBuilder()
    assert b.human_size(512) == "512 بايت"
    assert b.human_size(1024) == "1 كيلوبايت"
    assert b.human_size(1536) == "1.5 كيلوبايت"
    assert b.human_size(2 * 1024 * 1024) == "2 ميجابايت"


def test_cap_ellipsis():
    b = AltTextBuilder(cap=25)
    d = b.describe("image", "طويل جدًا " * 6, 100)
    assert len(d) <= 25
    assert d.endswith("…")


def test_needs_user_and_merge():
    b = AltTextBuilder()
    assert b.needs_user_input(None) is True
    assert b.needs_user_input("  ") is True
    assert b.needs_user_input("وصف كافٍ") is False
    assert b.merge_user_text("مولّد", "  كلمة المستخدم ") == "كلمة المستخدم"
    assert b.merge_user_text("مولّد", "") == "مولّد"
    long_user = "س" * 100
    out = b.merge_user_text("مولّد", long_user)
    assert len(out) == b._cap and out.endswith("…")


def test_validation():
    b = AltTextBuilder()
    with pytest.raises(ValueError):
        b.describe("", "تفصيل", 10)
    with pytest.raises(ValueError):
        b.describe("image", "d", -1)
    with pytest.raises(ValueError):
        b.human_size(-5)
    with pytest.raises(ValueError):
        AltTextBuilder(cap=5)
