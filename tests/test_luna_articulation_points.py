"""اختبارات luna_articulation_points — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_articulation_points import (
    articulation_points,
    bridges,
    build_adj,
    removal_splits,
)


def test_articulation():
    nodes = ["a", "b", "c"]
    edges = [("a", "b"), ("b", "c")]
    assert articulation_points(nodes, edges) == ["b"]


def test_no_articulation():
    nodes = ["a", "b"]
    edges = [("a", "b")]
    assert articulation_points(nodes, edges) == []


def test_bridge_graph():
    nodes = ["a", "b", "c"]
    edges = [("a", "b"), ("b", "c")]
    assert bridges(nodes, edges) == [("a", "b"), ("b", "c")]


def test_removal():
    nodes = ["a", "b", "c"]
    edges = [("a", "b"), ("b", "c")]
    assert removal_splits(nodes, edges, "b") is True
    assert removal_splits(nodes, edges, "a") is False


def test_adjacency():
    adjacency = build_adj(["a", "b"], [("a", "b")])
    assert adjacency == {"a": ["b"], "b": ["a"]}
