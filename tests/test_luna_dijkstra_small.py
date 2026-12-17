"""اختبارات luna_dijkstra_small — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_dijkstra_small import (
    dijkstra_distances,
    dijkstra_path,
    graph_diameter_small,
    reachable_nodes,
)

GRAPH = {
    "A": {"B": 1, "C": 4},
    "B": {"C": 2, "D": 5},
    "C": {"D": 1},
    "D": {},
}


def test_distances():
    assert dijkstra_distances(GRAPH, "A") == {"A": 0, "B": 1, "C": 3, "D": 4}
    assert dijkstra_distances(GRAPH, "D")["A"] == float("inf")


def test_path():
    assert dijkstra_path(GRAPH, "A", "D") == ["A", "B", "C", "D"]
    assert dijkstra_path(GRAPH, "A", "A") == ["A"]


def test_unreachable():
    assert dijkstra_path(GRAPH, "D", "A") is None


def test_reachable():
    assert reachable_nodes(GRAPH, "A") == ["A", "B", "C", "D"]
    assert reachable_nodes(GRAPH, "D") == ["D"]


def test_diameter():
    assert graph_diameter_small(GRAPH) == 4


def test_bad():
    try:
        dijkstra_distances({"A": {"B": -1}}, "A")
        assert False, "expected ValueError"
    except ValueError:
        pass
    try:
        dijkstra_distances(GRAPH, "Z")
        assert False, "expected KeyError"
    except KeyError:
        pass
