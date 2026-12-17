# -*- coding: utf-8 -*-
"""اختبارات توحيد الذكريات — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "loky_memory_consolidation.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("loky_memory_consolidation", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def mem(mid, key, value="قيمة", ts="2026-12-01", weight=0):
    return {"memory_id": mid, "key": key, "value": value, "ts": ts, "weight": weight}


def test_normalize_key_prints_and_collapses_whitespace(mod):
    assert mod.normalize_key("  تاريخ   الميلاد  ") == "تاريخ الميلاد"
    with pytest.raises(mod.ConsolidationError):
        mod.normalize_key("   ")


def test_consolidate_keeps_highest_weight_then_newest(mod):
    memories = [
        mem("m1", "المدينة", "القاهرة", ts="2026-01-01", weight=1),
        mem("m2", "المدينة", "الإسكندرية", ts="2026-06-01", weight=5),
        mem("m3", "المدينة", "أسوان", ts="2026-06-01", weight=5),
    ]
    result = mod.consolidate_by_key(memories)
    assert len(result.kept) == 1
    winner = result.kept[0]
    assert winner["value"] == "الإسكندرية"  # وزن متساوٍ → الأحدث طابعًا ثم معرف أصغر
    assert winner["merged_from"] == ["m1", "m3"]
    assert result.merged_count == 2


def test_consolidate_groups_by_normalized_key(mod):
    memories = [mem("a", "  مفتاح  مشترك "), mem("b", "مفتاح مشترك")]
    result = mod.consolidate_by_key(memories)
    assert len(result.kept) == 1
    assert result.kept[0]["key"] == "مفتاح مشترك"


def test_distinct_keys_survive(mod):
    result = mod.consolidate_by_key([mem("a", "أ"), mem("b", "ب"), mem("c", "أ")])
    assert len(result.kept) == 2
    assert result.merged_count == 1


def test_invalid_memories_are_not_silently_dropped(mod):
    memories = [mem("good", "مفتاح"), {"key": "بلا معرف"}, "خيط", None]
    result = mod.consolidate_by_key(memories)
    assert len(result.kept) == 1
    assert result.merged_count == 0
    assert not any(m.get("memory_id") == "" for m in result.kept)


def test_empty_key_memories_excluded(mod):
    result = mod.consolidate_by_key([mem("a", ""), mem("b", "سليم")])
    assert len(result.kept) == 1 and result.kept[0]["memory_id"] == "b"


def test_merge_trail_is_auditable(mod):
    memories = [mem("old", "م", ts="2025-01-01", weight=9), mem("new", "م", ts="2026-01-01", weight=9)]
    result = mod.consolidate_by_key(memories)
    assert result.kept[0]["memory_id"] == "new"
    assert {m["memory_id"] for m in result.merged_away} == {"old"}


def test_kept_entries_are_copies(mod):
    original = mem("a", "مفتاح")
    result = mod.consolidate_by_key([original])
    result.kept[0]["value"] = "مُعدل"
    assert original["value"] == "قيمة"


def test_dedupe_values_report(mod):
    report = mod.dedupe_values(["نص واحد", "نص  واحد", "نصان", "", "نصان"])
    assert report["kept"] == 2
    assert report["dropped"] == 2
    assert report["unique"] == ["نص واحد", "نصان"]
    assert report["duplicates"][1]["index"] == 5


def test_dedupe_ignores_non_strings(mod):
    report = mod.dedupe_values(["سليم", 42, None, "سليم"])
    assert report["kept"] == 1 and report["dropped"] == 1
