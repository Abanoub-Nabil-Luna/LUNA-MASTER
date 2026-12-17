# -*- coding: utf-8 -*-
"""اختبارات مدير سجل البحث — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "veio_search_history_manager.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_search_history_manager", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def TS(minute, second=0):
    return f"2026-12-17T10:{minute:02d}:{second:02d}"


def test_add_and_snapshot_order(mod):
    manager = mod.HistoryManager()
    manager.add("سعر البيتكوين", TS(1))
    manager.add("أخبار التقنية", TS(2))
    snap = manager.snapshot()
    assert [entry["query"] for entry in snap] == ["سعر البيتكوين", "أخبار التقنية"]


def test_normalization_dedupes_variant_whitespace_case(mod):
    manager = mod.HistoryManager()
    assert manager.add("  سعر   البيتكوين  ", TS(1))["added"] is True
    consecutive = manager.add("سعر بيتكوين", TS(2))
    assert consecutive["added"] is False and "تكرار متتالٍ" in consecutive["reason"]


def test_non_consecutive_duplicates_kept(mod):
    manager = mod.HistoryManager()
    manager.add("س", TS(1))
    manager.add("ص", TS(2))
    manager.add("س", TS(3))
    assert len(manager.snapshot()) == 3


def test_search_by_prefix_newest_first(mod):
    manager = mod.HistoryManager()
    manager.add("سعر الذهب", TS(1))
    manager.add("سعر البيتكوين", TS(2))
    manager.add("أخبار", TS(3))
    matches = manager.search("سعر")
    assert [entry["query"] for entry in matches] == ["سعر البيتكوين", "سعر الذهب"]


def test_clear_one_counts_removals(mod):
    manager = mod.HistoryManager()
    manager.add("س", TS(1))
    manager.add("ص", TS(2))
    manager.add("س", TS(3))
    removed = manager.clear_one("  س  ")
    assert removed == 2 and len(manager.snapshot()) == 1


def test_clear_before(mod):
    manager = mod.HistoryManager()
    manager.add("قديم", TS(1))
    manager.add("حديث", TS(5))
    removed = manager.clear_before(TS(3))
    assert removed == 1
    assert [entry["query"] for entry in manager.snapshot()] == ["حديث"]


def test_clear_all(mod):
    manager = mod.HistoryManager()
    manager.add("أ", TS(1))
    manager.add("ب", TS(2))
    assert manager.clear_all() == 2 and manager.snapshot() == []


def test_limit_trims_oldest_and_counts(mod):
    manager = mod.HistoryManager(limit=5)
    for index in range(7):
        manager.add(f"س{index}", TS(index))
    queries = [entry["query"] for entry in manager.snapshot()]
    assert queries == ["س2", "س3", "س4", "س5", "س6"]
    assert manager.trimmed_count() == 2


def test_validation(mod):
    manager = mod.HistoryManager()
    for bad in ("", "   ", 42, None):
        with pytest.raises(mod.HistoryError):
            manager.add(bad, TS(1))
    with pytest.raises(mod.HistoryError):
        manager.add("س", "تالف")
    with pytest.raises(mod.HistoryError):
        manager.search("  ")
    with pytest.raises(mod.HistoryError):
        manager.clear_one("")
    with pytest.raises(mod.HistoryError):
        manager.clear_before("ليس طابعًا")
    for bad_limit in (0, 4, 501, True, "خمسمئة"):
        with pytest.raises(mod.HistoryError):
            mod.HistoryManager(limit=bad_limit)


def test_empty_query_after_normalize_rejected(mod):
    manager = mod.HistoryManager()
    with pytest.raises(mod.HistoryError):
        manager.add("   ", TS(1))
