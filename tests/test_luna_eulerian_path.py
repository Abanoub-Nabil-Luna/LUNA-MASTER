"""اختبارات luna_eulerian_path — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_eulerian_path import (
    degree_map,
    edges_covered,
    eulerian_type,
    hierholzer_path,
)


def test_degrees():
    degrees = degree_map(["a", "b", "c"], [("a", "b"), ("a", "c")])
    assert degrees == {"a": 2, "b": 1, "c": 1}


def test_type_circuit():
    nodes = ["a", "b", "c"]
    edges = [("a", "b"), ("b", "c"), ("a", "c")]
    assert eulerian_type(nodes, edges) == "circuit"


def test_type_path():
    nodes = ["a", "b", "c"]
    edges = [("a", "b"), ("b", "c")]
    assert eulerian_type(nodes, edges) == "path"


def test_type_none():
    nodes = ["a", "b", "c", "d"]
    edges = [("a", "b"), ("a", "c"), ("a", "d")]
    assert eulerian_type(nodes, edges) == "none"


def test_path_covers():
    nodes = ["a", "b", "c"]
    edges = [("a", "b"), ("b", "c")]
    path = hierholzer_path(nodes, edges)
    assert path is not None
    assert edges_covered(nodes, edges, path) is True
    assert len(path) == 3


def test_circuit_covers():
    nodes = ["a", "b", "c"]
    edges = [("a", "b"), ("b", "c"), ("a", "c")]
    path = hierholzer_path(nodes, edges)
    assert path is not None
    assert edges_covered(nodes, edges, path) is True
    assert path[0] == path[-1]
