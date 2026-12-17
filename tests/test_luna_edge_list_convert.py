"""اختبارات luna_edge_list_convert — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_edge_list_convert import (
    adj_to_edge_list,
    adj_to_matrix,
    edge_count,
    edge_list_to_adj,
    matrix_to_edges,
)


def test_edges_to_adj():
    adjacency = edge_list_to_adj(["a", "b"], [("a", "b")], directed=False)
    assert adjacency == {"a": ["b"], "b": ["a"]}
    directed = edge_list_to_adj(["a", "b"], [("a", "b")], directed=True)
    assert directed == {"a": ["b"], "b": []}


def test_adj_round_trip():
    adjacency = {"a": ["b"], "b": ["a"], "c": []}
    edges = adj_to_edge_list(adjacency)
    assert edges == [("a", "b")]


def test_matrix():
    nodes, matrix = adj_to_matrix({"a": ["b"], "b": []})
    assert nodes == ["a", "b"]
    assert matrix == [[0, 1], [0, 0]]
    assert matrix_to_edges(nodes, matrix) == [("a", "b")]


def test_edge_count():
    assert edge_count(["a", "b"], [("a", "b"), ("b", "a")]) == 1
    assert edge_count(["a", "b"], [("a", "b"), ("b", "a")], directed=True) == 2


def test_unknown_node():
    try:
        edge_list_to_adj(["a"], [("a", "z")])
        assert False
    except KeyError:
        pass
