"""اختبارات luna_directed_graph — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_directed_graph import DirectedGraph, build_from_edges, topological_order


def test_add_edge_creates_nodes():
    g = DirectedGraph()
    g.add_edge("a", "b")
    assert g.order() == 2
    assert g.size() == 1


def test_add_edge_no_duplicates():
    g = DirectedGraph()
    g.add_edge("a", "b")
    g.add_edge("a", "b")
    assert g.size() == 1


def test_add_node():
    g = DirectedGraph()
    g.add_node("lonely")
    assert "lonely" in g.nodes()


def test_has_and_remove_edge():
    g = build_from_edges([("a", "b")])
    assert g.has_edge("a", "b") is True
    assert g.remove_edge("a", "b") is True
    assert g.has_edge("a", "b") is False
    assert g.remove_edge("a", "b") is False


def test_remove_node_cleans_edges():
    g = build_from_edges([("a", "b"), ("b", "c"), ("c", "a")])
    assert g.remove_node("b") is True
    assert g.has_edge("a", "b") is False
    assert g.has_edge("b", "c") is False
    assert "b" not in g.nodes()


def test_direction_matters():
    g = build_from_edges([("a", "b")])
    assert g.has_edge("a", "b") is True
    assert g.has_edge("b", "a") is False


def test_degrees():
    g = build_from_edges([("a", "b"), ("c", "b"), ("b", "d")])
    assert g.in_degree("b") == 2
    assert g.out_degree("b") == 1
    assert g.in_degree("a") == 0


def test_reachable():
    g = build_from_edges([("a", "b"), ("b", "c"), ("d", "a")])
    assert g.successors_reachable("a") == {"b", "c"}
    assert g.successors_reachable("c") == set()


def test_has_cycle_true():
    g = build_from_edges([("a", "b"), ("b", "c"), ("c", "a")])
    assert g.has_cycle() is True


def test_has_cycle_false():
    g = build_from_edges([("a", "b"), ("b", "c")])
    assert g.has_cycle() is False


def test_cycle_path():
    g = build_from_edges([("a", "b"), ("b", "c"), ("c", "a")])
    path = g.cycle_path()
    assert path is not None
    assert path[0] == path[-1]


def test_reverse():
    g = build_from_edges([("a", "b")])
    r = g.reverse()
    assert r.has_edge("b", "a") is True
    assert r.has_edge("a", "b") is False


def test_sources_sinks():
    g = build_from_edges([("a", "b"), ("b", "c")])
    assert g.sources() == ["a"]
    assert g.sinks() == ["c"]


def test_topological_order():
    g = build_from_edges([("a", "b"), ("b", "c"), ("a", "c")])
    assert topological_order(g) == ["a", "b", "c"]


def test_topological_with_cycle_none():
    g = build_from_edges([("a", "b"), ("b", "a")])
    assert topological_order(g) is None


def test_to_dot():
    g = build_from_edges([("a", "b")])
    dot = g.to_dot()
    assert dot.startswith("digraph g {")
    assert '"a" -> "b";' in dot


def test_empty_graph():
    g = DirectedGraph()
    assert g.order() == 0
    assert g.has_cycle() is False
    assert topological_order(g) == []
