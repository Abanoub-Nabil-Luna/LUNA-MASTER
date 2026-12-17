"""اختبارات luna_in_degree_sort — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_in_degree_sort import (
    compute_in_degree,
    degree_balance,
    peel_layers,
    sources_and_sinks,
    zero_in_degree_nodes,
)


def test_in_degree():
    in_deg = compute_in_degree(["a", "b", "c"], [("a", "b"), ("a", "c")])
    assert in_deg == {"a": 0, "b": 1, "c": 1}


def test_zero_in_degree():
    assert zero_in_degree_nodes(["a", "b", "c"], [("a", "b"), ("a", "c")]) == ["a"]
    assert zero_in_degree_nodes(["x"], []) == ["x"]


def test_sources_sinks():
    sources, sinks = sources_and_sinks(["a", "b", "c"], [("a", "b"), ("b", "c")])
    assert sources == ["a"]
    assert sinks == ["c"]


def test_peel_layers():
    layers = peel_layers(["a", "b", "c"], [("a", "b"), ("a", "c")])
    assert layers == ["a", "b", "c"]
    try:
        peel_layers(["a", "b"], [("a", "b"), ("b", "a")])
        assert False
    except ValueError:
        pass


def test_balance():
    balance = degree_balance(["a", "b"], [("a", "b")])
    assert balance == {"a": 1, "b": -1}


def test_unknown_node():
    try:
        compute_in_degree(["a"], [("a", "z")])
        assert False
    except KeyError:
        pass
