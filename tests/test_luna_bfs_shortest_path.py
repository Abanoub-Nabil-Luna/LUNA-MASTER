"""اختبارات luna_bfs_shortest_path — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_bfs_shortest_path import (
    all_pairs_reachable,
    bfs_distances,
    connected_components,
    degree_centrality,
    eccentricity,
    is_connected,
    path_length,
    radius_diameter,
    shortest_path,
)


GRAPH = {
    "a": ["b", "c"],
    "b": ["a", "d"],
    "c": ["a", "d"],
    "d": ["b", "c", "e"],
    "e": ["d"],
}


def test_bfs_distances():
    dist = bfs_distances(GRAPH, "a")
    assert dist["a"] == 0
    assert dist["b"] == 1
    assert dist["d"] == 2
    assert dist["e"] == 3


def test_bfs_unknown_start():
    try:
        bfs_distances(GRAPH, "zz")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_shortest_path():
    path = shortest_path(GRAPH, "a", "e")
    assert path == ["a", "b", "d", "e"]
    assert path_length(GRAPH, "a", "e") == 3


def test_shortest_path_same():
    assert shortest_path(GRAPH, "a", "a") == ["a"]
    assert path_length(GRAPH, "a", "a") == 0


def test_shortest_path_unreachable():
    graph = {"a": ["b"], "b": ["a"], "x": ["y"], "y": ["x"]}
    assert shortest_path(graph, "a", "y") is None
    assert path_length(graph, "a", "y") is None


def test_shortest_path_chooses_shortest():
    path = shortest_path(GRAPH, "a", "d")
    assert len(path) == 3  # a-b-d أو a-c-d


def test_connected_components():
    graph = {"a": ["b"], "b": ["a"], "c": ["d"], "d": ["c"], "z": []}
    comps = connected_components(graph)
    assert len(comps) == 3
    assert ["a", "b"] in comps
    assert ["z"] in comps


def test_is_connected():
    assert is_connected(GRAPH) is True
    graph = {"a": ["b"], "b": ["a"], "c": []}
    assert is_connected(graph) is False
    assert is_connected({}) is True


def test_eccentricity():
    assert eccentricity(GRAPH, "d") == 2
    assert eccentricity(GRAPH, "a") == 3


def test_radius_diameter():
    radius, diameter = radius_diameter(GRAPH)
    assert radius == 2
    assert diameter == 3


def test_radius_diameter_empty():
    try:
        radius_diameter({})
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_degree_centrality():
    cent = degree_centrality(GRAPH)
    assert cent["d"] == 1.0
    assert cent["e"] == 1 / 4


def test_degree_centrality_single():
    assert degree_centrality({"a": []}) == {"a": 0.0}


def test_all_pairs_reachable():
    got = all_pairs_reachable(GRAPH)
    assert got["a"] == 5
    assert got["e"] == 5
