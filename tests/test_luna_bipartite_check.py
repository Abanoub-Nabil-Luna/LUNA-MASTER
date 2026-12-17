"""اختبارات luna_bipartite_check — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_bipartite_check import (
    component_sizes,
    connected_components,
    is_bipartite,
    two_coloring,
)


def test_bipartite():
    assert is_bipartite({"A": ["B"], "B": ["A", "C"], "C": ["B"]}) is True
    assert is_bipartite({"A": ["B"], "B": ["A", "C"], "C": ["B", "A"]}) is False
    assert is_bipartite({}) is True
    assert is_bipartite({"A": []}) is True


def test_coloring():
    coloring = two_coloring({"A": ["B"], "B": ["A", "C"], "C": ["B"]})
    assert coloring == {"A": 0, "B": 1, "C": 0}
    assert two_coloring({"A": ["B"], "B": ["A", "C"], "C": ["B", "A"]}) is None


def test_components():
    graph = {
        "A": ["B"], "B": ["A"],
        "C": ["D"], "D": ["C"],
        "E": [],
    }
    assert connected_components(graph) == 3
    assert component_sizes(graph) == [2, 2, 1]
    assert connected_components({}) == 0


def test_disconnected_bipartite():
    graph = {"A": [], "B": []}
    assert is_bipartite(graph) is True


def test_bad():
    try:
        is_bipartite([1])
        assert False, "expected ValueError"
    except ValueError:
        pass
