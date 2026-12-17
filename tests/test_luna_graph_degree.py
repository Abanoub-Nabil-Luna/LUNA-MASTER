"""اختبارات luna_graph_degree — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_graph_degree import (
    all_even_degrees,
    degree_histogram,
    degree_map,
    degree_sequence,
    in_out_degrees,
    max_degree,
    min_degree,
)


def test_degree_map():
    degrees = degree_map(["a", "b", "c"], [("a", "b"), ("b", "c")])
    assert degrees == {"a": 1, "b": 2, "c": 1}


def test_in_out():
    in_deg, out_deg = in_out_degrees(["a", "b"], [("a", "b")])
    assert in_deg == {"a": 0, "b": 1}
    assert out_deg == {"a": 1, "b": 0}


def test_extremes():
    nodes = ["a", "b", "c"]
    edges = [("a", "b"), ("a", "c")]
    assert max_degree(nodes, edges) == 2
    assert min_degree(nodes, edges) == 1
    assert max_degree([], []) == 0


def test_sequence():
    nodes = ["a", "b", "c"]
    edges = [("a", "b"), ("a", "c")]
    assert degree_sequence(nodes, edges) == [2, 1, 1]


def test_even_degrees():
    assert all_even_degrees(["a", "b", "c"], [("a", "b"), ("b", "c"), ("a", "c")]) is True
    assert all_even_degrees(["a", "b"], [("a", "b")]) is False


def test_histogram():
    histogram = degree_histogram(["a", "b", "c"], [("a", "b"), ("a", "c")])
    assert histogram == {2: 1, 1: 2}
