"""اختبارات luna_connected_components — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_connected_components import (
    component_count,
    component_of,
    component_sizes,
    connected_components,
    is_connected,
)


def test_components():
    components = connected_components(
        ["a", "b", "c", "d"],
        [("a", "b"), ("c", "d")],
    )
    assert components == [["a", "b"], ["c", "d"]]
    assert component_count(["a", "b", "c", "d"], [("a", "b"), ("c", "d")]) == 2


def test_isolated_nodes():
    components = connected_components(["x", "y"], [])
    assert components == [["x"], ["y"]]
    assert component_count(["x", "y"], []) == 2


def test_connected():
    assert is_connected(["a", "b"], [("a", "b")]) is True
    assert is_connected(["a", "b", "c"], [("a", "b")]) is False
    assert is_connected([], []) is True


def test_component_of():
    comp = component_of(["a", "b", "c"], [("b", "c")], "b")
    assert comp == ["b", "c"]
    try:
        component_of(["a"], [], "z")
        assert False
    except KeyError:
        pass


def test_sizes():
    assert component_sizes(["a", "b", "c", "d"], [("a", "b"), ("c", "d")]) == [2, 2]
    assert component_sizes(["a", "b", "c"], [("a", "b")]) == [2, 1]
