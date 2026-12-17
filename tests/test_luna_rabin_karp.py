"""اختبارات luna_rabin_karp — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_rabin_karp import (
        find_repeated_substring,
        rabin_karp_count,
        rabin_karp_find_all,
        rabin_karp_first,
        rolling_hashes,
)


def test_find_all():
        assert rabin_karp_find_all("abracadabra", "abra") == [0, 7]
        assert rabin_karp_find_all("aaaa", "aa") == [0, 1, 2]


def test_find_none_and_empty():
        assert rabin_karp_find_all("abc", "zz") == []
        assert rabin_karp_find_all("abc", "") == []
        assert rabin_karp_find_all("", "a") == []


def test_first():
        assert rabin_karp_first("hello world", "world") == 6
        assert rabin_karp_first("abc", "z") == -1


def test_count():
        assert rabin_karp_count("a b a b", "a") == 2


def test_rolling_hashes():
        hashes = rolling_hashes("abcd", 2)
        assert len(hashes) == 3
        assert all(isinstance(h, int) for h in hashes)


def test_rolling_bad():
        assert rolling_hashes("abc", 5) == []


def test_repeated_substring():
        assert find_repeated_substring("banana", 2) == "an"
        assert find_repeated_substring("abcdef", 2) is None
