"""اختبارات luna_cycle_detect_directed — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_cycle_detect_directed import (
    back_edges_count,
    build_directed,
    find_cycle_directed,
    has_cycle,
    is_dag,
)


def test_cycle_yes():
    nodes = ["a", "b"]
    edges = [("a", "b"), ("b", "a")]
    assert has_cycle(nodes, edges) is True
    assert find_cycle_directed(nodes, edges) in ("a", "b")
    assert is_dag(nodes, edges) is False


def test_cycle_no():
    nodes = ["a", "b", "c"]
    edges = [("a", "b"), ("b", "c")]
    assert has_cycle(nodes, edges) is False
    assert is_dag(nodes, edges) is True
    assert find_cycle_directed(nodes, edges) is None


def test_self_loop():
    assert has_cycle(["a"], [("a", "a")]) is True


def test_back_edges():
    nodes = ["a", "b"]
    edges = [("a", "b"), ("b", "a")]
    assert back_edges_count(nodes, edges) == 1
    assert back_edges_count(["a", "b"], [("a", "b")]) == 0


def test_adjacency_errors():
    try:
        build_directed(["a"], [("a", "z")])
        assert False
    except KeyError:
        pass
