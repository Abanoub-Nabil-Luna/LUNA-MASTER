# -*- coding: utf-8 -*-
"""اختبارات مخطط الترتيب الطوبولوجي — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "luna_topo_sort_planner.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_topo_sort_planner", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_linear_chain_order(mod):
    graph = {"أ": ["ب"], "ب": ["ج"], "ج": []}
    order = mod.topological_order(graph)
    assert order.index("ج") < order.index("ب") < order.index("أ")


def test_deterministic_smallest_first(mod):
    graph = {"ب": [], "أ": [], "ج": []}
    assert mod.topological_order(graph) == ["أ", "ب", "ج"]


def test_cycle_rejected_with_members(mod):
    graph = {"أ": ["ب"], "ب": ["أ"]}
    with pytest.raises(mod.TopoError) as exc:
        mod.topological_order(graph)
    assert "أ" in str(exc.value) and "ب" in str(exc.value)


def test_parallel_levels_shapes(mod):
    graph = {"واجهة": ["نواة"], "نواة": [], "سجل": [], "تحليل": ["واجهة", "سجل"]}
    levels = mod.parallel_levels(graph)
    assert levels[0]["nodes"] == ["نواة", "سجل"]
    assert levels[1]["nodes"] == ["واجهة"]
    assert levels[2]["nodes"] == ["تحليل"]
    assert [entry["level"] for entry in levels] == [0, 1, 2]


def test_levels_cover_all_nodes(mod):
    graph = {"أ": [], "ب": ["أ"], "ج": ["أ"], "د": ["ب", "ج"]}
    levels = mod.parallel_levels(graph)
    flattened = [node for entry in levels for node in entry["nodes"]]
    assert sorted(flattened) == ["أ", "ب", "ج", "د"]


def test_validate_execution_accepts_valid_plan(mod):
    graph = {"أ": ["ب"], "ب": []}
    report = mod.validate_execution(graph, ["ب", "أ"])
    assert report["valid"] is True and report["violations"] == []


def test_validate_execution_flags_inversion(mod):
    graph = {"أ": ["ب"], "ب": []}
    report = mod.validate_execution(graph, ["أ", "ب"])
    assert report["valid"] is False
    assert any("قبل تبعيته" in v for v in report["violations"])


def test_validate_execution_rejects_incomplete(mod):
    graph = {"أ": [], "ب": []}
    with pytest.raises(mod.TopoError):
        mod.validate_execution(graph, ["أ"])
    with pytest.raises(mod.TopoError):
        mod.validate_execution(graph, ["أ", "أ", "ب"])


def test_empty_graph_rejected(mod):
    with pytest.raises(ValueError):
        mod.topological_order({})
    with pytest.raises(ValueError):
        mod.parallel_levels({})


def test_unknown_deps_treated_ready(mod):
    # تبعية مجهولة تُسقط من الرسم فتصبح العقدة جاهزة فورًا — سلوك موثق
    graph = {"أ": ["سحابة"], "ب": []}
    order = mod.topological_order(graph)
    assert sorted(order) == ["أ", "ب"]
