"""اختبارات luna_trie_prefix — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_trie_prefix import Trie, longest_common_prefix


def test_insert_contains():
    trie = Trie()
    trie.insert("قطة")
    trie.insert("كتاب")
    assert trie.contains("قطة") is True
    assert trie.contains("قط") is False
    assert trie.contains("كلب") is False


def test_insert_empty():
    trie = Trie()
    try:
        trie.insert("")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_starts_with():
    trie = Trie()
    trie.insert("hello")
    assert trie.starts_with("hel") is True
    assert trie.starts_with("hex") is False


def test_count_prefix():
    trie = Trie()
    trie.insert("car")
    trie.insert("card")
    trie.insert("care")
    assert trie.count_prefix("car") == 3
    assert trie.count_prefix("ca") == 3
    assert trie.count_prefix("x") == 0


def test_words_with_prefix():
    trie = Trie()
    for word in ("car", "card", "cat"):
        trie.insert(word)
    assert trie.words_with_prefix("car") == ["car", "card"]
    assert trie.words_with_prefix("c") == ["car", "card", "cat"]


def test_delete():
    trie = Trie()
    trie.insert("car")
    trie.insert("card")
    trie.delete("car")
    assert trie.contains("car") is False
    assert trie.contains("card") is True
    assert trie.word_count == 1


def test_delete_missing():
    trie = Trie()
    trie.insert("a")
    try:
        trie.delete("zz")
        assert False, "expected KeyError"
    except KeyError:
        pass


def test_longest_common_prefix():
    assert longest_common_prefix(["flower", "flow", "flight"]) == "fl"
    assert longest_common_prefix(["dog", "race"]) == ""
    assert longest_common_prefix([]) == ""
    assert longest_common_prefix(["alone"]) == "alone"
