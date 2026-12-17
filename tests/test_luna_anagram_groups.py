"""اختبارات luna_anagram_groups — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_anagram_groups import (
    anagram_buckets,
    anagram_of_from_dict,
    count_anagram_groups,
    group_anagrams,
    largest_anagram_group,
)


def test_group():
    groups = group_anagrams(["eat", "tea", "tan", "ate", "nat", "bat"])
    assert len(groups) == 3
    flat = sorted(sorted(g) for g in groups)
    assert flat == [["ate", "eat", "tea"], ["bat"], ["nat", "tan"]]


def test_group_empty():
    assert group_anagrams([]) == []


def test_buckets():
    buckets = anagram_buckets(["ab", "ba", "cd"])
    assert buckets["ab"] == ["ab", "ba"]
    assert buckets["cd"] == ["cd"]
    assert len(buckets) == 2


def test_largest():
    words = ["eat", "tea", "bat", "tab", "x"]
    largest = largest_anagram_group(words)
    assert sorted(largest) == ["eat", "tea"]
    assert largest_anagram_group([]) == []


def test_count():
    assert count_anagram_groups(["a", "a", "b"]) == 2
    assert count_anagram_groups([]) == 0


def test_from_dict():
    matches = anagram_of_from_dict("silent", ["listen", "enlist", "google", "SILENT"])
    assert sorted(matches) == ["SILENT", "enlist", "listen"]
    assert anagram_of_from_dict("zzz", ["abc"]) == []
