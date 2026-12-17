"""اختبارات luna_summary_ranges — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_summary_ranges import (
    longest_run,
    missing_ranges,
    summarize,
    summarize_pairs,
)


def test_summarize():
    assert summarize([0, 1, 2, 4, 5, 7]) == ["0->2", "4->5", "7"]
    assert summarize([]) == []
    assert summarize([5]) == ["5"]
    assert summarize([3, 1, 2]) == ["1->3"]


def test_pairs():
    assert summarize_pairs([1, 2, 5]) == [(1, 2), (5, 5)]
    assert summarize_pairs([]) == []


def test_missing():
    assert missing_ranges([0, 1, 3, 50, 75], 0, 99) == ["2", "4->49", "51->74", "76->99"]
    assert missing_ranges([], 0, 2) == ["0->2"]
    assert missing_ranges([0, 1, 2], 0, 2) == []


def test_longest():
    assert longest_run([100, 4, 200, 1, 3, 2]) == 4
    assert longest_run([]) == 0
    assert longest_run([7, 7, 7]) == 1
    assert longest_run([1, 2, 3, 4, 5]) == 5
