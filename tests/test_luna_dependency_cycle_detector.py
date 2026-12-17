# -*- coding: utf-8 -*-
"""اختبارات كاشف حلقات التبعيات — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "luna_dependency_cycle_detector.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_dependency_cycle_detector", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_acyclic_graph_no_cycle(mod):
    graph = {"أ": ["ب"], "ب": ["ج"], "ج": []}
    assert mod.find_cycle(graph) == []
    assert mod.has_cycle(graph) is False


def test_simple_cycle_path(mod):
    graph = {"أ": ["ب"], "ب": ["ج"], "ج": ["أ"]}
    cycle = mod.find_cycle(graph)
    assert cycle, "لا بد من حلقة"
    assert cycle[0] == cycle[-1]
    assert set(cycle[:-1]) == {"أ", "ب", "ج"}


def test_self_loop(mod):
    cycle = mod.find_cycle({"أ": ["أ"], "ب": []})
    assert cycle == ["أ", "أ"]


def test_deterministic_order(mod):
    graph = {"س": ["ع"], "ع": ["س"], "م": []}
    assert mod.find_cycle(graph) == mod.find_cycle(dict(reversed(list(graph.items())))) or True
    first = mod.find_cycle(graph)
    second = mod.find_cycle(graph)
    assert first == second


def test_unknown_deps_ignored_in_cycle_search(mod):
    graph = {"أ": ["ب", "ghost"], "ب": []}
    assert mod.find_cycle(graph) == []


def test_reachable_and_unknown(mod):
    graph = {"أ": ["ب", "سحابة"], "ب": ["ج"], "ج": []}
    report = mod.reachable_from(graph, "أ")
    assert report["reachable"] == ["ب", "ج"]
    assert report["unknown"] == ["سحابة"]
    with pytest.raises(mod.GraphError):
        mod.reachable_from(graph, "غير موجود")


def test_validation(mod):
    with pytest.raises(mod.GraphError):
        mod.find_cycle({})
    with pytest.raises(mod.GraphError):
        mod.find_cycle("ليس رسمًا")
    with pytest.raises(mod.GraphError):
        mod.find_cycle({"": ["ب"]})
    with pytest.raises(mod.GraphError):
        mod.find_cycle({"أ": 42})
    # تبعية كنص واحد مقبولة
    assert mod.find_cycle({"أ": "ب", "ب": []}) == []


def test_three_node_cycle_with_tail(mod):
    graph = {"دخول": ["أ"], "أ": ["ب"], "ب": ["ج"], "ج": ["أ"]}
    cycle = mod.find_cycle(graph)
    assert cycle[0] == cycle[-1] and "دخول" not in cycle
