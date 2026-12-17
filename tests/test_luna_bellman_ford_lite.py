"""اختبارات luna_bellman_ford_lite — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_bellman_ford_lite import (
    bellman_ford,
    edge_weight_sum,
    relaxable_after_cycle,
    shortest_path_exists,
)


def test_basic():
    nodes = ["a", "b", "c"]
    edges = [("a", "b", 4), ("a", "c", 1), ("c", "b", 2)]
    dist, negative = bellman_ford(nodes, edges, "a")
    assert negative is False
    assert dist == {"a": 0, "b": 3, "c": 1}


def test_negative_edges():
    nodes = ["a", "b", "c"]
    edges = [("a", "b", 1), ("b", "c", -3)]
    dist, negative = bellman_ford(nodes, edges, "a")
    assert negative is False
    assert dist["c"] == -2


def test_negative_cycle():
    nodes = ["a", "b"]
    edges = [("a", "b", 1), ("b", "a", -2)]
    dist, negative = bellman_ford(nodes, edges, "a")
    assert negative is True
    try:
        shortest_path_exists(nodes, edges, "a", "b")
        assert False
    except ValueError:
        pass


def test_unreachable():
    nodes = ["a", "b", "z"]
    edges = [("a", "b", 1)]
    dist, negative = bellman_ford(nodes, edges, "a")
    assert negative is False
    assert dist["z"] == float("inf")
    assert shortest_path_exists(nodes, edges, "a", "z") is False


def test_affected_nodes():
    nodes = ["a", "b"]
    edges = [("a", "b", 1), ("b", "a", -2)]
    affected = relaxable_after_cycle(nodes, edges, "a")
    assert "b" in affected


def test_weight_sum():
    assert edge_weight_sum([("a", "b", 2), ("b", "c", 3)]) == 5
