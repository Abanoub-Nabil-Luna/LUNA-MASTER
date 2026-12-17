"""اختبارات luna_topo_sort_alt — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_topo_sort_alt import (
    build_adjacency,
    has_cycle_directed,
    in_degree_map,
    topo_levels,
    topo_sort_kahn,
)


def test_kahn():
    nodes = ["a", "b", "c", "d"]
    edges = [("a", "b"), ("b", "c"), ("a", "d")]
    assert topo_sort_kahn(nodes, edges) == ["a", "b", "d", "c"]


def test_cycle():
    nodes = ["a", "b"]
    edges = [("a", "b"), ("b", "a")]
    assert has_cycle_directed(nodes, edges) is True
    assert has_cycle_directed(nodes, [("a", "b")]) is False


def test_adjacency():
    adjacency = build_adjacency(["a", "b"], [("a", "b")], directed=False)
    assert adjacency == {"a": ["b"], "b": ["a"]}


def test_in_degree():
    in_deg = in_degree_map(["a", "b", "c"], [("a", "b"), ("a", "c")])
    assert in_deg == {"a": 0, "b": 1, "c": 1}


def test_levels():
    levels = topo_levels(["a", "b", "c"], [("a", "b"), ("a", "c")])
    assert levels == [["a"], ["b", "c"]]
    try:
        topo_levels(["a", "b"], [("a", "b"), ("b", "a")])
        assert False
    except ValueError:
        pass
