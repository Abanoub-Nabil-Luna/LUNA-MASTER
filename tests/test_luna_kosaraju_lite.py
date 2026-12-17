"""اختبارات luna_kosaraju_lite — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_kosaraju_lite import (
    is_strongly_connected,
    reverse_graph,
    scc_components,
    scc_count,
)


def test_reverse():
    reversed_adj = reverse_graph({"a": ["b"], "b": []})
    assert reversed_adj == {"a": [], "b": ["a"]}


def test_scc():
    adjacency = {
        "a": ["b"],
        "b": ["c"],
        "c": ["a"],
        "d": ["e"],
        "e": [],
    }
    components = scc_components(adjacency)
    assert sorted(components, key=len) == [["e"], ["d"], ["a", "b", "c"]]
    assert scc_count(adjacency) == 3
    assert is_strongly_connected(adjacency) is False


def test_strongly_connected():
    adjacency = {"a": ["b"], "b": ["c"], "c": ["a"]}
    assert is_strongly_connected(adjacency) is True


def test_isolated():
    adjacency = {"x": [], "y": []}
    assert scc_count(adjacency) == 2


def test_empty():
    assert scc_count({}) == 0
    assert is_strongly_connected({}) is True
