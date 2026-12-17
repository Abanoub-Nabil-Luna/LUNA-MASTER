"""اختبارات luna_dijkstra_lite — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_dijkstra_lite import (
    dijkstra,
    eccentricity,
    reachable_nodes,
    shortest_path,
)


GRAPH = {
    "a": [("b", 1), ("c", 4)],
    "b": [("c", 2), ("d", 5)],
    "c": [("d", 1)],
    "d": [],
}


def test_dijkstra():
    distances = dijkstra(GRAPH, "a")
    assert distances == {"a": 0, "b": 1, "c": 3, "d": 4}


def test_shortest_path():
    distance, path = shortest_path(GRAPH, "a", "d")
    assert distance == 4
    assert path == ["a", "b", "c", "d"]


def test_unreachable():
    graph = {"x": [], "y": [("x", 1)]}
    distances = dijkstra(graph, "y")
    assert distances["x"] == float("inf")
    assert reachable_nodes(graph, "y") == {"y"}
    assert shortest_path(graph, "x", "y") == (None, [])


def test_errors():
    try:
        dijkstra(GRAPH, "zz")
        assert False
    except KeyError:
        pass
    try:
        dijkstra({"a": [("a", -1)]}, "a")
        assert False
    except ValueError:
        pass


def test_eccentricity():
    assert eccentricity(GRAPH, "a") == 4
