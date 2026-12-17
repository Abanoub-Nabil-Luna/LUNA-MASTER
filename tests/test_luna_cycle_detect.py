"""اختبارات luna_cycle_detect — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_cycle_detect import (
    count_cycles_edges,
    find_cycle_directed,
    has_cycle_directed,
    has_cycle_undirected,
)


def test_directed_cycle():
    assert has_cycle_directed({"A": ["B"], "B": ["C"], "C": ["A"]}) is True
    assert has_cycle_directed({"A": ["B"], "B": ["C"], "C": []}) is False
    assert has_cycle_directed({}) is False
    assert has_cycle_directed({"A": ["A"]}) is True


def test_find_cycle():
    cycle = find_cycle_directed({"A": ["B"], "B": ["C"], "C": ["A"]})
    assert cycle is not None
    assert set(cycle) == {"A", "B", "C"}
    assert find_cycle_directed({"A": ["B"], "B": []}) is None


def test_undirected():
    assert has_cycle_undirected({"A": ["B"], "B": ["A", "C"], "C": ["B", "A"]}) is True
    assert has_cycle_undirected({"A": ["B"], "B": ["A", "C"], "C": ["B"]}) is False
    assert has_cycle_undirected({}) is False


def test_extra_edges():
    assert count_cycles_edges({"A": ["B"], "B": ["A", "C"], "C": ["B"]}) == 0
    assert count_cycles_edges({"A": ["B"], "B": ["A"], "C": []}) == 0


def test_bad():
    try:
        has_cycle_directed([1, 2])
        assert False, "expected ValueError"
    except ValueError:
        pass
