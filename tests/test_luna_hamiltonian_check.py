"""اختبارات luna_hamiltonian_check — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_hamiltonian_check import (
    build_adj,
    degree_condition_holds,
    find_hamiltonian_path,
    has_hamiltonian_path,
    path_is_hamiltonian,
)


def test_path_exists():
    nodes = ["a", "b", "c"]
    edges = [("a", "b"), ("b", "c")]
    assert has_hamiltonian_path(nodes, edges) is True
    path = find_hamiltonian_path(nodes, edges)
    assert path == ["a", "b", "c"]


def test_complete_graph():
    nodes = ["a", "b", "c"]
    edges = [("a", "b"), ("b", "c"), ("a", "c")]
    path = find_hamiltonian_path(nodes, edges)
    assert path is not None
    assert path_is_hamiltonian(nodes, edges, path) is True


def test_isolated_node():
    nodes = ["a", "b", "z"]
    edges = [("a", "b")]
    assert has_hamiltonian_path(nodes, edges) is False
    assert find_hamiltonian_path(nodes, edges) is None


def test_invalid_path():
    nodes = ["a", "b", "c"]
    edges = [("a", "b"), ("b", "c")]
    assert path_is_hamiltonian(nodes, edges, ["a", "b", "c"]) is True
    assert path_is_hamiltonian(nodes, edges, ["a", "c", "b"]) is False
    assert path_is_hamiltonian(nodes, edges, None) is False


def test_degree_condition():
    assert degree_condition_holds(["a", "b"], [("a", "b")]) is True
    assert degree_condition_holds(["a", "b", "z"], [("a", "b")]) is False
    assert degree_condition_holds(["solo"], []) is True


def test_adjacency():
    adjacency = build_adj(["a", "b"], [("a", "b")])
    assert adjacency == {"a": {"b"}, "b": {"a"}}
