"""اختبارات luna_trie — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_trie import Trie, build_trie


def test_add_and_contains():
    t = Trie()
    assert t.add("book") is True
    assert t.add("book") is False
    assert t.contains("book") is True
    assert t.contains("boo") is False


def test_add_empty_raises():
    t = Trie()
    try:
        t.add("")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_prefix_queries():
    t = build_trie(["car", "card", "care", "dog"])
    assert t.has_prefix("car") is True
    assert t.has_prefix("caz") is False
    assert t.words_with_prefix("car") == ["car", "card", "care"]


def test_prefix_limit():
    t = build_trie(["ab1", "ab2", "ab3"])
    assert t.words_with_prefix("ab", limit=2) == ["ab1", "ab2"]


def test_words_with_prefix_empty_prefix():
    t = build_trie(["b", "a"])
    assert t.all_words() == ["a", "b"]


def test_remove():
    t = build_trie(["car", "card"])
    assert t.remove("car") is True
    assert t.contains("car") is False
    assert t.contains("card") is True
    assert len(t) == 1


def test_remove_missing():
    t = build_trie(["a"])
    assert t.remove("zzz") is False


def test_remove_then_children_gone():
    t = build_trie(["hello"])
    t.remove("hello")
    assert t.has_prefix("hel") is False


def test_len():
    t = build_trie(["x", "y", "x"])
    assert len(t) == 2


def test_longest_common_prefix():
    assert build_trie(["flower", "flow", "flight"]).longest_common_prefix() == "fl"
    assert build_trie(["dog", "cat"]).longest_common_prefix() == ""
    assert Trie().longest_common_prefix() == ""


def test_autocomplete():
    t = build_trie(["كتاب", "كاتب", "بيت"])
    assert t.autocomplete("كا", limit=5) == ["كتاب", "كاتب"]


def test_count_prefix():
    t = build_trie(["ab", "ac", "bc"])
    assert t.count_prefix("a") == 2
    assert t.count_prefix("z") == 0


def test_arabic_words():
    t = build_trie(["مدرسة", "مدرس", "قلم"])
    assert t.contains("مدرسة") is True
    assert t.words_with_prefix("مدر") == ["مدرس", "مدرسة"]
