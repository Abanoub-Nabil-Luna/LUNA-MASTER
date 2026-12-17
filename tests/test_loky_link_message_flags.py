# -*- coding: utf-8 -*-
"""اختبارات أعلام الرسائل — pytest محلي خالص."""

import pytest

from modules.core.loky_link_message_flags import MessageFlags, MessageFlagsError


def test_set_get_defaults():
    f = MessageFlags()
    assert f.get("m1", "starred") is False  # غير موجودة
    assert f.set("m1", "starred", True) is True
    assert f.get("m1", "starred") is True
    assert f.get("m1", "pinned") is False
    assert f.set("m1", "bogus", True) is False
    with pytest.raises(MessageFlagsError):
        f.get("m1", "bogus")


def test_validation():
    f = MessageFlags()
    with pytest.raises(MessageFlagsError):
        f.set("", "starred", True)
    with pytest.raises(MessageFlagsError):
        f.set("x" * 65, "starred", True)
    with pytest.raises(MessageFlagsError):
        f.get("", "starred")


def test_lists_and_counts():
    f = MessageFlags()
    f.set("a", "starred", True)
    f.set("b", "starred", True)
    f.set("c", "pinned", True)
    f.set("d", "edited", True)
    assert f.starred_ids() == ["a", "b"]
    assert f.pinned_ids() == ["c"]
    assert f.edited_count() == 1


def test_clear():
    f = MessageFlags()
    f.set("a", "starred", True)
    assert f.clear_all("a") is True
    assert f.get("a", "starred") is False
    assert f.clear_all("ghost") is False
    # قيمة غير منطقية تُحوَّل منطقيًا
    assert f.set("b", "pinned", "نعم") is True
    assert f.get("b", "pinned") is True
