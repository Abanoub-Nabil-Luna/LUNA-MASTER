"""اختبارات luna_topological — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_topological import (
    connected_components,
    dependencies_of,
    dfs_order,
    has_cycle,
    in_degrees,
    levels_of,
    topological_sort,
)


DAG = {
    "أ": {"ب": 1},
    "ب": {"ج": 1},
    "ج": {},
    "د": {"ج": 1},
}


def test_in_degrees():
    assert in_degrees(DAG) == {"أ": 0, "ب": 1, "ج": 2, "د": 0}


def test_topological_sort():
    order = topological_sort(DAG)
    assert order.index("أ") < order.index("ب")
    assert order.index("ب") < order.index("ج")
    assert order.index("د") < order.index("ج")


def test_topological_cycle():
    cyclic = {"a": {"b": 1}, "b": {"c": 1}, "c": {"a": 1}}
    try:
        topological_sort(cyclic)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_has_cycle():
    assert has_cycle(DAG) is False
    assert has_cycle({"a": {"b": 1}, "b": {"a": 1}}) is True
    assert has_cycle({}) is False


def test_dfs_order():
    order = dfs_order(DAG, "أ")
    assert order[0] == "أ"
    assert order[-1] == "ج"


def test_dfs_unknown():
    try:
        dfs_order(DAG, "x")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_connected_components():
    graph = {"a": {"b": 1}, "b": {}, "c": {}, "d": {"c": 1}}
    components = connected_components(graph)
    assert sorted(sorted(c) for c in components) == [["a", "b"], ["c", "d"]]


def test_dependencies_of():
    assert dependencies_of(DAG, "أ") == ["ب", "ج"]
    assert dependencies_of(DAG, "ج") == []


def test_dependencies_unknown():
    try:
        dependencies_of(DAG, "x")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_levels_of():
    levels = levels_of(DAG)
    assert levels["أ"] == 0
    assert levels["د"] == 0
    assert levels["ب"] == 1
    assert levels["ج"] == 2


def test_levels_acyclic_only():
    try:
        levels_of({"a": {"b": 1}, "b": {"a": 1}})
        assert False, "expected ValueError"
    except ValueError:
        pass
