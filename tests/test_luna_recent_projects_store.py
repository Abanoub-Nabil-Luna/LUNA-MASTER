# -*- coding: utf-8 -*-
"""اختبارات مخزن المشاريع الأخيرة — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "luna_recent_projects_store.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_recent_projects_store", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_mru_order_newest_first(mod):
    store = mod.RecentProjectsStore()
    store.open("C:/work/alpha", 100)
    store.open("C:/work/beta", 200)
    store.open("C:/work/gamma", 300)
    paths = [item["path"] for item in store.items()]
    assert paths == ["C:/work/gamma", "C:/work/beta", "C:/work/alpha"]


def test_reopen_promotes_and_counts(mod):
    store = mod.RecentProjectsStore()
    store.open("C:/a", 10)
    store.open("C:/b", 20)
    store.open("C:/a", 30)
    paths = [item["path"] for item in store.items()]
    assert paths == ["C:/a", "C:/b"]
    promoted = store.find("C:/a")
    assert promoted["open_count"] == 2
    assert promoted["stamp"] == 30


def test_limit_trims_oldest(mod):
    store = mod.RecentProjectsStore(limit=3)
    for index in range(5):
        store.open(f"C:/p{index}", index)
    assert store.count() == 3
    paths = [item["path"] for item in store.items()]
    assert paths == ["C:/p4", "C:/p3", "C:/p2"]


def test_normalize_path(mod):
    assert mod.RecentProjectsStore.normalize_path("  C:\\x\\y  ") == "C:/x/y"
    with pytest.raises(mod.StoreError):
        mod.RecentProjectsStore.normalize_path("ab")
    with pytest.raises(mod.StoreError):
        mod.RecentProjectsStore.normalize_path("C:/x\u0007y")
    with pytest.raises(mod.StoreError):
        mod.RecentProjectsStore.normalize_path(42)


def test_open_invalid_path_raises_and_counts(mod):
    store = mod.RecentProjectsStore()
    with pytest.raises(mod.StoreError):
        store.open("x", 1)
    assert store.skipped() == 1
    assert store.count() == 0


def test_open_invalid_stamp(mod):
    store = mod.RecentProjectsStore()
    for bad in (-1, True, "وقت", 1.5, None):
        with pytest.raises(mod.StoreError):
            store.open("C:/valid/path", bad)


def test_find_case_insensitive(mod):
    store = mod.RecentProjectsStore()
    store.open("C:/Projects/Luna", 5)
    assert store.find("c:/projects/luna")["path"] == "C:/Projects/Luna"
    assert store.find("C:/missing") is None
    assert store.find("") is None


def test_clear_returns_count(mod):
    store = mod.RecentProjectsStore()
    store.open("C:/a", 1)
    store.open("C:/b", 2)
    assert store.clear() == 2
    assert store.count() == 0


def test_limit_validation(mod):
    for bad in (0, 101, -1, True, "عشرة", 2.5):
        with pytest.raises(mod.StoreError):
            mod.RecentProjectsStore(limit=bad)


def test_item_dict_shape(mod):
    store = mod.RecentProjectsStore()
    store.open("C:/shape/test", 7)
    item = store.items()[0]
    assert set(item) == {"path", "stamp", "open_count"}
