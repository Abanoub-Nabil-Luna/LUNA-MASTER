# -*- coding: utf-8 -*-
"""اختبارات وسوم المحادثات — pytest محلي خالص."""

import pytest

from modules.core.loky_link_conversation_tags import (
    ConversationTags,
    ConversationTagsError,
)


def test_add_and_colors():
    t = ConversationTags()
    assert t.add("c1", "عمل", "red") is True
    assert t.add("c1", "عائلة") is True          # لون افتراضي
    assert t.color_of("c1", "عائلة") == "blue"
    assert t.add("c1", "ممنوع", "gold") is False  # لون غير معروف
    assert t.add("c1", "", "red") is False
    assert t.add("", "عمل") is False
    with pytest.raises(ConversationTagsError):
        t.add("x" * 65, "عمل")


def test_remove_rename():
    t = ConversationTags()
    t.add("c1", "عمل", "green")
    assert t.remove("c1", "عمل") is True
    assert t.remove("c1", "عمل") is False
    t.add("c1", "قديم", "purple")
    assert t.rename("c1", "قديم", "جديد") is True
    assert t.tags_of("c1") == ["جديد"]
    assert t.color_of("c1", "جديد") == "purple"  # اللون حُفظ
    assert t.rename("c1", "مفقود", "آخر") is False
    t.add("c1", "موجود")
    assert t.rename("c1", "جديد", "موجود") is False  # تعارض


def test_limits_and_lookup():
    t = ConversationTags()
    for i in range(6):
        assert t.add("c1", "وسم" + str(i)) is True
    assert t.add("c1", "سابع") is False       # حد 6
    assert t.add("c1", "وسم0") is True        # موجود مقبول
    t.add("c2", "عمل")
    assert t.convs_with_tag("عمل") == ["c2"]
    assert t.convs_with_tag("عمل2") == []
    assert t.forget_conv("c1") is True
    assert t.tags_of("c1") == []
    assert t.forget_conv("c1") is False
