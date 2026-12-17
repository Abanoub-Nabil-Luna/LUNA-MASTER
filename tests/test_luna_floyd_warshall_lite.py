"""اختبارات luna_floyd_warshall_lite — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_floyd_warshall_lite import (
    center_node,
    floyd_warshall,
    graph_diameter,
    has_negative_cycle,
    pair_distance,
)


def test_floyd():
    nodes = ["a", "b", "c"]
    edges = [("a", "b", 1), ("b", "c", 2), ("a", "c", 5)]
    _, dist = floyd_warshall(nodes, edges)
    assert pair_distance(nodes, dist, "a", "c") == 3
    assert pair_distance(nodes, dist, "a", "a") == 0
    assert pair_distance(nodes, dist, "c", "a") == float("inf")


def test_negative_cycle():
    assert has_negative_cycle(["a"], [("a", "a", -1)]) is True
    nodes = ["a", "b"]
    edges = [("a", "b", 1), ("b", "a", 2)]
    assert has_negative_cycle(nodes, edges) is False


def test_diameter():
    nodes = ["a", "b", "c"]
    edges = [("a", "b", 1), ("b", "c", 2)]
    _, dist = floyd_warshall(nodes, edges)
    assert graph_diameter(nodes, dist) == 3


def test_center():
    nodes = ["a", "b", "c"]
    edges = [("a", "b", 1), ("b", "c", 1)]
    _, dist = floyd_warshall(nodes, edges)
    assert center_node(nodes, dist) == "b"


def test_unknown_node():
    nodes = ["a"]
    _, dist = floyd_warshall(nodes, [])
    try:
        pair_distance(nodes, dist, "a", "z")
        assert False
    except KeyError:
        pass
