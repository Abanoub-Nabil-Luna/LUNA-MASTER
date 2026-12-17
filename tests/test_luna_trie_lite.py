"""اختبارات luna_trie_lite — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_trie_lite import (
    Trie,
    autocomplete,
    build_trie,
)


def test_insert_and_contains():
    trie = Trie()
    trie.insert("قط")
    trie.insert("قطة")
    assert trie.contains("قط") is True
    assert trie.contains("قطة") is True
    assert trie.contains("قطط") is False


def test_contains_missing():
    assert build_trie(["a"]).contains("ab") is False


def test_starts_with():
    trie = build_trie(["سلام", "سلامة"])
    assert trie.starts_with("سلا") is True
    assert trie.starts_with("ز") is False


def test_insert_empty():
    try:
        Trie().insert("")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_delete():
    trie = build_trie(["قط", "قطة"])
    assert trie.delete("قط") is True
    assert trie.contains("قط") is False
    assert trie.contains("قطة") is True
    assert trie.delete("قط") is False


def test_words_with_prefix():
    trie = build_trie(["كتاب", "كتب", "كلمة", "قلم"])
    assert trie.words_with_prefix("كت") == ["كتاب", "كتب", "كلمة"]


def test_words_with_prefix_limit():
    trie = build_trie(["ك1", "ك2", "ك3"])
    assert trie.words_with_prefix("ك", limit=2) == ["ك1", "ك2"]


def test_all_words_sorted():
    trie = build_trie(["ب", "أ", "ج"])
    assert trie.all_words() == ["أ", "ب", "ج"]


def test_count():
    assert build_trie(["a", "a", "b"]).count() == 2


def test_longest_common_prefix():
    assert build_trie(["inter", "internal", "internet"]).longest_common_prefix() == "inter"
    assert build_trie(["a", "b"]).longest_common_prefix() == ""
    assert build_trie([]).longest_common_prefix() == ""


def test_autocomplete():
    trie = build_trie(["command", "commit", "common"])
    assert autocomplete(trie, "com", 2) == ["command", "commit"]


def test_build_trie_empty():
    trie = build_trie([])
    assert trie.count() == 0
    assert trie.starts_with("x") is False
