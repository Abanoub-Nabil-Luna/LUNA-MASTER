"""اختبارات luna_kruskal_lite — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_kruskal_lite import (
    DisjointSet,
    component_edges_needed,
    kruskal_mst,
    mst_is_spanning,
    total_edge_weight,
)


def test_dsu():
    dsu = DisjointSet([1, 2, 3])
    assert dsu.union(1, 2) is True
    assert dsu.union(1, 2) is False
    assert dsu.find(1) == dsu.find(2)
    assert dsu.find(3) != dsu.find(1)


def test_dsu_unknown():
    dsu = DisjointSet(["a"])
    try:
        dsu.find("z")
        assert False
    except KeyError:
        pass


def test_kruskal():
    nodes = ["a", "b", "c", "d"]
    edges = [("a", "b", 1), ("b", "c", 2), ("a", "c", 3), ("c", "d", 4)]
    picked, total = kruskal_mst(nodes, edges)
    assert total == 7
    assert sorted(picked) == [("a", "b", 1), ("b", "c", 2), ("c", "d", 4)]
    assert mst_is_spanning(nodes, picked) is True


def test_disconnected_mst():
    nodes = ["a", "b", "x"]
    edges = [("a", "b", 1)]
    picked, total = kruskal_mst(nodes, edges)
    assert total == 1
    assert mst_is_spanning(nodes, picked) is False


def test_helpers():
    edges = [("a", "b", 2), ("b", "c", 3)]
    assert total_edge_weight(edges) == 5
    assert component_edges_needed(["a", "b", "c"], edges) == 2
