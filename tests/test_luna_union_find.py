"""اختبارات luna_union_find — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_union_find import (
    UnionFind,
    accounts_merge,
    connected_components,
    has_cycle,
    kruskal_min_spanning_tree,
)


def test_union_and_connected():
    uf = UnionFind(5)
    assert uf.union(0, 1) is True
    assert uf.connected(0, 1) is True
    assert uf.connected(0, 2) is False


def test_union_same_component_false():
    uf = UnionFind(3)
    uf.union(0, 1)
    assert uf.union(1, 0) is False


def test_find_root_and_path_compression():
    uf = UnionFind(6)
    uf.union(0, 1)
    uf.union(1, 2)
    root = uf.find(0)
    assert uf.find(2) == root


def test_find_out_of_range():
    uf = UnionFind(3)
    try:
        uf.find(10)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_component_count():
    uf = UnionFind(5)
    assert uf.component_count() == 5
    uf.union(0, 1)
    uf.union(2, 3)
    assert uf.component_count() == 3


def test_component_size():
    uf = UnionFind(6)
    uf.union(0, 1)
    uf.union(1, 2)
    assert uf.component_size(0) == 3
    assert uf.component_size(3) == 1


def test_groups():
    uf = UnionFind(4)
    uf.union(0, 2)
    groups = uf.all_groups()
    assert sorted([sorted(g) for g in groups]) == [[0, 2], [1], [3]]


def test_has_cycle_true():
    assert has_cycle([(0, 1), (1, 2), (2, 0)], 3) is True


def test_has_cycle_false():
    assert has_cycle([(0, 1), (1, 2)], 3) is False


def test_has_cycle_out_of_range():
    try:
        has_cycle([(0, 9)], 3)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_connected_components():
    count, groups = connected_components(5, [(0, 1), (3, 4)])
    assert count == 3
    assert sorted([sorted(g) for g in groups]) == [[0, 1], [2], [3, 4]]


def test_kruskal_mst():
    edges = [
        (1, 0, 1),
        (2, 1, 2),
        (3, 0, 2),
        (4, 2, 3),
    ]
    total, picked = kruskal_min_spanning_tree(4, edges)
    assert total == 7
    assert len(picked) == 3


def test_accounts_merge():
    accounts = [
        ["ahmed", "a@x.com", "b@x.com"],
        ["ahmed", "b@x.com", "c@x.com"],
        ["sara", "s@y.com"],
    ]
    out = accounts_merge(accounts)
    ahmed = [r for r in out if r[0] == "ahmed"][0]
    assert ahmed == ["ahmed", "a@x.com", "b@x.com", "c@x.com"]
    assert ["sara", "s@y.com"] in out
