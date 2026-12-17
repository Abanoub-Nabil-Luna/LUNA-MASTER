"""اختبارات luna_rolling_hash — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_rolling_hash import (
    count_pattern,
    poly_hash,
    rabin_karp,
    rolling_hashes,
)


def test_poly_hash():
    assert poly_hash("") == 0
    assert poly_hash("a") == ord("a")
    assert poly_hash("ab") == ord("a") * 256 + ord("b")


def test_rolling_hashes():
    text = "abcdef"
    hashes = rolling_hashes(text, 3)
    assert len(hashes) == 4
    direct = [poly_hash(text[i:i + 3]) for i in range(4)]
    assert hashes == direct


def test_rolling_errors():
    assert rolling_hashes("abc", 5) == []
    try:
        rolling_hashes("abc", 0)
        assert False
    except ValueError:
        pass


def test_rabin_karp():
    assert rabin_karp("hello world", "world") == 6
    assert rabin_karp("aaaa", "ab") == -1
    assert rabin_karp("abc", "") == 0
    assert rabin_karp("ab", "abc") == -1
    assert rabin_karp("ababab", "ab") == 0


def test_count_pattern():
    assert count_pattern("ababab", "ab") == 3
    assert count_pattern("mississippi", "iss") == 2
    assert count_pattern("abc", "xyz") == 0
    assert count_pattern("abc", "") == 0
