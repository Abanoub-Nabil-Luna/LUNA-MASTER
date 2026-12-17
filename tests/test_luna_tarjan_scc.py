"""اختبارات luna_tarjan_scc — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_tarjan_scc import (
    condensation_edges,
    is_scc_trivial,
    largest_scc,
    tarjan_scc,
)


def test_scc_basic():
    nodes = ["a", "b", "c", "d"]
    edges = [("a", "b"), ("b", "c"), ("c", "a"), ("c", "d")]
    components = tarjan_scc(nodes, edges)
    assert ["a", "b", "c"] in components
    assert ["d"] in components
    assert len(components) == 2


def test_no_cycles():
    nodes = ["a", "b"]
    edges = [("a", "b")]
    components = tarjan_scc(nodes, edges)
    assert components == [["a"], ["b"]]
    assert is_scc_trivial(components) is True


def test_is_scc_trivial_false():
    nodes = ["a", "b"]
    edges = [("a", "b"), ("b", "a")]
    components = tarjan_scc(nodes, edges)
    assert is_scc_trivial(components) is False


def test_condensation():
    nodes = ["a", "b", "c"]
    edges = [("a", "b"), ("b", "a"), ("b", "c")]
    condensed, components = condensation_edges(nodes, edges)
    assert len(condensed) == 1
    assert condensed[0][0] != condensed[0][1]


def test_largest():
    nodes = ["a", "b", "c", "d"]
    edges = [("a", "b"), ("b", "a"), ("c", "d")]
    assert largest_scc(nodes, edges) == ["a", "b"]


def test_errors():
    try:
        tarjan_scc(["a"], [("a", "z")])
        assert False
    except KeyError:
        pass
