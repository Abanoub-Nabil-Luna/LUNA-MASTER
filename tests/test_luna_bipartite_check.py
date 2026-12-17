"""اختبارات luna_bipartite_check — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_bipartite_check import (
    build_undirected,
    is_bipartite,
    max_bipartite_matching,
    odd_cycle_exists,
)


def test_bipartite_yes():
    ok, groups = is_bipartite(["1", "2", "3", "4"], [("1", "2"), ("2", "3"), ("3", "4")])
    assert ok is True
    assert groups[0] == ["1", "3"]
    assert groups[1] == ["2", "4"]


def test_bipartite_no():
    ok, groups = is_bipartite(["a", "b", "c"], [("a", "b"), ("b", "c"), ("a", "c")])
    assert ok is False
    assert groups is None
    assert odd_cycle_exists(["a", "b", "c"], [("a", "b"), ("b", "c"), ("a", "c")]) is True


def test_disjoint_and_empty():
    ok, _ = is_bipartite(["x", "y"], [])
    assert ok is True
    ok, _ = is_bipartite([], [])
    assert ok is True


def test_self_loop():
    try:
        build_undirected(["a"], [("a", "a")])
        assert False
    except ValueError:
        pass


def test_matching():
    count = max_bipartite_matching(["l1", "l2", "r1", "r2"], [("l1", "r1"), ("l2", "r2")])
    assert count == 2
