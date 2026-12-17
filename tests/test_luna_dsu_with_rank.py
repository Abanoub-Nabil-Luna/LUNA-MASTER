"""اختبارات luna_dsu_with_rank — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_dsu_with_rank import (
    DSURanked,
    accounts_merge,
    regions_by_slashes,
)


def test_union_find():
    dsu = DSURanked(["a", "b", "c"])
    assert dsu.union("a", "b") is True
    assert dsu.union("a", "b") is False
    assert dsu.connected("a", "b") is True
    assert dsu.connected("a", "c") is False
    assert dsu.components == 2


def test_component_size():
    dsu = DSURanked(["a", "b", "c"])
    dsu.union("a", "b")
    assert dsu.component_size("a") == 2
    assert dsu.component_size("c") == 1


def test_unknown():
    dsu = DSURanked(["a"])
    try:
        dsu.find("z")
        assert False
    except KeyError:
        pass


def test_accounts():
    accounts = [
        ["john", "a@x.com", "b@x.com"],
        ["john", "c@x.com"],
        ["mary", "d@x.com"],
    ]
    merged = accounts_merge(accounts)
    assert ["john", "a@x.com", "b@x.com", "c@x.com"] in merged
    assert ["mary", "d@x.com"] in merged


def test_regions():
    assert regions_by_slashes([" /", "/ "]) == 2
    assert regions_by_slashes(["  ", "  "]) == 1
    assert regions_by_slashes(["\\/", "/\\"]) == 4
