"""اختبارات luna_dijkstra — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_dijkstra import (
    all_pairs_matrix,
    bellman_ford,
    dijkstra,
    eccentricity,
    graph_diameter,
    path_cost,
    reachable,
    shortest_path,
    validate_graph,
)


GRAPH = {
    "A": {"B": 1, "C": 4},
    "B": {"C": 2, "D": 5},
    "C": {"D": 1},
    "D": {},
}


def test_validate_ok():
    assert validate_graph(GRAPH) == GRAPH


def test_validate_negative():
    try:
        validate_graph({"A": {"B": -1}})
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_dijkstra_distances():
    distances, _ = dijkstra(GRAPH, "A")
    assert distances["A"] == 0
    assert distances["B"] == 1
    assert distances["C"] == 3
    assert distances["D"] == 4


def test_shortest_path():
    out = shortest_path(GRAPH, "A", "D")
    assert out == (4, ["A", "B", "C", "D"])


def test_shortest_path_same():
    assert shortest_path(GRAPH, "A", "A") == (0, ["A"])


def test_shortest_path_unreachable():
    graph = {"A": {}, "B": {"A": 1}}
    assert shortest_path(graph, "B", "A") is None


def test_dijkstra_unknown_source():
    try:
        dijkstra(GRAPH, "Z")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_reachable():
    assert reachable(GRAPH, "A") == ["A", "B", "C", "D"]
    assert reachable(GRAPH, "D") == ["D"]


def test_eccentricity():
    assert eccentricity(GRAPH, "A") == 4
    assert eccentricity(GRAPH, "C") == 1


def test_diameter():
    assert graph_diameter(GRAPH) == 4


def test_path_cost():
    assert path_cost(GRAPH, ["A", "B", "C"]) == 3
    assert path_cost(GRAPH, ["A"]) == 0


def test_path_cost_invalid_edge():
    try:
        path_cost(GRAPH, ["A", "D"])
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_all_pairs():
    matrix = all_pairs_matrix(GRAPH)
    assert matrix["A"]["D"] == 4
    assert matrix["C"]["D"] == 1


def test_bellman_ford():
    distances, _ = bellman_ford(GRAPH, "A")
    assert distances["D"] == 4


def test_bellman_ford_negative_ok():
    graph = {"A": {"B": 5, "C": 2}, "C": {"B": -4}, "B": {}}
    distances, _ = bellman_ford(graph, "A")
    assert distances["B"] == -2


def test_bellman_ford_negative_cycle():
    graph = {"A": {"B": 1}, "B": {"C": -5}, "C": {"A": 2}, "D": {}}
    try:
        bellman_ford(graph, "A")
        assert False, "expected ValueError"
    except ValueError:
        pass
