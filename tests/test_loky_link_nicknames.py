# -*- coding: utf-8 -*-
"""اختبارات pytest النقية لفهرس الألقاب."""
import pytest

from modules.core.loky_link_nicknames import NicknameIndex


def test_set_rules():
    idx = NicknameIndex()
    assert idx.set_nickname("c1", " أبو فلان ") is True
    assert idx.set_nickname("c2", "س") is False        # قصير
    assert idx.set_nickname("c3", "ط" * 31) is False   # طويل
    assert idx.display_name("c1", "الأصلي") == "أبو فلان"


def test_display_fallback():
    idx = NicknameIndex()
    assert idx.display_name("ghost", "الأصلي") == "الأصلي"
    assert idx.nickname_of("ghost") is None


def test_clear_and_count():
    idx = NicknameIndex()
    idx.set_nickname("c1", "لقب")
    assert idx.clear_nickname("c1") is True
    assert idx.clear_nickname("c1") is False
    assert idx.count() == 0


def test_find_partial():
    idx = NicknameIndex()
    idx.set_nickname("c1", "Work-Ahmed")
    idx.set_nickname("c2", "family")
    assert idx.find("work") == ["c1"]
    assert idx.find("") == []


def test_cap_blocks_new_only():
    idx = NicknameIndex(max_nicknames=1)
    assert idx.set_nickname("a", "أول") is True
    assert idx.set_nickname("b", "ثاني") is False
    assert idx.set_nickname("a", "تحديث") is True
    assert idx.nickname_of("a") == "تحديث"


def test_blank_contact_rejected():
    idx = NicknameIndex()
    with pytest.raises(ValueError):
        idx.set_nickname(" ", "لقب")


def test_clear_all():
    idx = NicknameIndex()
    idx.set_nickname("c1", "أ")
    idx.set_nickname("c2", "ب")
    assert idx.clear_all() == 2
    assert idx.count() == 0


def test_cap_validation():
    with pytest.raises(ValueError):
        NicknameIndex(max_nicknames=5)
