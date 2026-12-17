"""اختبارات luna_prim_lite — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_prim_lite import (
    build_weighted,
    cheapest_edge,
    is_forest_complete,
    mst_total_weight,
    prim_mst,
)


def test_prim():
    nodes = ["a", "b", "c", "d"]
    edges = [("a", "b", 1), ("b", "c", 2), ("a", "c", 3), ("c", "d", 4)]
    picked, total = prim_mst(nodes, edges, start="a")
    assert total == 7
    assert is_forest_complete(nodes, picked) is True
    assert mst_total_weight(nodes, edges) == 7


def test_empty():
    picked, total = prim_mst([], [])
    assert picked == []
    assert total == 0
    assert mst_total_weight([], []) == 0


def test_unknown_start():
    try:
        prim_mst(["a"], [("a", "a", 1)], start="z")
        assert False
    except KeyError:
        pass


def test_weighted_adjacency():
    adjacency = build_weighted(["a", "b"], [("a", "b", 5)])
    assert adjacency == {"a": [("b", 5)], "b": [("a", 5)]}


def test_cheapest():
    edges = [("a", "b", 5), ("b", "c", 2)]
    assert cheapest_edge(edges) == ("b", "c", 2)
    assert cheapest_edge([]) is None
