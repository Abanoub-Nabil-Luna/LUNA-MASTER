# -*- coding: utf-8 -*-
"""اختبارات pytest النقية لقاموس المستخدم."""
import pytest

from modules.core.loky_link_user_lexicon import UserLexicon


def test_add_and_knows():
    lx = UserLexicon()
    assert lx.add("أبانوب") is True
    assert lx.knows("أبانوب") is True
    assert lx.should_skip_suggestion("أبانوب") is True


def test_add_rules():
    lx = UserLexicon()
    assert lx.add("ا") is False          # قصيرة جدًا
    assert lx.add("و" * 31) is False     # طويلة جدًا
    assert lx.add("  كلمة  ") is True    # تنظيف فراغات
    assert lx.knows("كلمة") is True


def test_duplicate_add_counts_usage_not_size():
    lx = UserLexicon()
    lx.add("مصطلح")
    assert lx.add("مصطلح") is False
    assert lx.size() == 1
    assert lx.known_words()[0] == "مصطلح"


def test_lru_eviction_under_cap():
    lx = UserLexicon(max_words=10)
    for i in range(10):
        lx.add("كلمة" + str(i))
    lx.knows("كلمة0")       # تُرفع إحالتها
    lx.add("جديدة")
    assert lx.size() == 10
    assert not lx.knows("كلمة1")   # الأقل إحالة أُخرجت
    assert lx.knows("كلمة0")


def test_remove_and_clear():
    lx = UserLexicon()
    lx.add("أ")
    lx.add("ب")
    assert lx.remove("أ") is True
    assert lx.remove("أ") is False
    assert lx.clear() == 1
    assert lx.size() == 0


def test_known_words_sorted_by_usage():
    lx = UserLexicon()
    lx.add("نادر")
    lx.add("شائع")
    lx.knows("شائع")
    lx.knows("شائع")
    assert lx.known_words() == ["شائع", "نادر"]


def test_merge_bulk_counts_new_only():
    lx = UserLexicon()
    n = lx.merge_bulk(["واحد", "اثنان", "واحد"])
    assert n == 2
    assert lx.size() == 2


def test_min_cap_validation():
    with pytest.raises(ValueError):
        UserLexicon(max_words=5)
