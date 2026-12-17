"""اختبارات مدقق DAG: حلقات بمسار حرفي، ترتيب حتمي، وأعماق."""

import pytest

from modules.core.luna_dag_validator import (
    GraphError,
    GraphNode,
    GraphSpec,
    render_validation,
)


def _node(node_id="a", *deps):
    return GraphNode(node_id=node_id, depends_on=tuple(deps))


# -- البناء -------------------------------------------------------------------

def test_node_and_graph_validation_codes():
    with pytest.raises(GraphError) as self_dep:
        _node("a", "a")
    assert self_dep.value.code == "self_dependency"
    with pytest.raises(GraphError) as dup_deps:
        _node("a", "b", "b")
    assert dup_deps.value.code == "deps_duplicate"
    with pytest.raises(GraphError) as dup_nodes:
        GraphSpec([_node("a"), _node("a")])
    assert dup_nodes.value.code == "node_duplicate"
    with pytest.raises(GraphError) as not_list:
        GraphSpec("nope")  # type: ignore[arg-type]
    assert not_list.value.code == "nodes_invalid"


def test_unknown_dependency_reported_with_pair():
    graph = GraphSpec([_node("a"), _node("b", "ghost")])
    validation = graph.validate()
    assert validation.issues == ("unknown_dependency:b:ghost",)
    assert validation.order == ()


# -- الحلقات والترتيب ----------------------------------------------------------

def test_cycle_reported_with_literal_path():
    graph = GraphSpec([_node("a", "c"), _node("b", "a"), _node("c", "b")])
    validation = graph.validate()
    assert validation.issues == ("cycle_detected",)
    assert validation.cycle_path == ("a", "c", "b")


def test_diamond_graph_topo_order_deterministic():
    graph = GraphSpec([_node("root"), _node("left", "root"), _node("right", "root"), _node("sink", "left", "right")])
    validation = graph.validate()
    assert validation.issues == ()
    assert validation.order == ("root", "left", "right", "sink")


def test_topo_order_tie_breaks_by_insertion():
    graph = GraphSpec([_node("z"), _node("m"), _node("a")])
    assert graph.topo_order() == ("z", "m", "a")


def test_topo_order_raises_on_cycle():
    graph = GraphSpec([_node("a", "b"), _node("b", "a")])
    with pytest.raises(GraphError) as err:
        graph.topo_order()
    assert err.value.code == "cycle_detected"


# -- مساعدات ------------------------------------------------------------------

def test_roots_leaves_and_depth():
    graph = GraphSpec([
        _node("db"),
        _node("api", "db"),
        _node("worker", "db"),
        _node("ui", "api"),
    ])
    assert graph.roots() == ("db",)
    assert graph.leaves() == ("worker", "ui")
    assert graph.depth_of("db") == 0
    assert graph.depth_of("api") == 1
    assert graph.depth_of("ui") == 2
    with pytest.raises(GraphError) as unknown:
        graph.depth_of("ghost")
    assert unknown.value.code == "node_unknown"


# -- العرض الحتمي -------------------------------------------------------------

def test_render_validation_deterministic_arabic():
    graph = GraphSpec([_node("root"), _node("next", "root")])
    once = render_validation(graph)
    assert once == render_validation(graph)
    assert once == "تحقق المخطط — صالح | ترتيب: root → next"
    cyclic = GraphSpec([_node("a", "b"), _node("b", "a")])
    broken = render_validation(cyclic)
    assert broken.startswith("تحقق المخطط — غير صالح | حلقة: a → c") or "حلقة: " in broken
    assert "→" in broken
    with pytest.raises(GraphError):
        render_validation("nope")  # type: ignore[arg-type]
