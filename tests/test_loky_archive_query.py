# -*- coding: utf-8 -*-
"""اختبارات استعلام أرشيف الذاكرة — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "memory" / "loky_archive_query.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("loky_archive_query", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def entry(eid="e1", title="عنوان", body="متن", tags=(), ts="2026-12-17",
          sensitivity="internal"):
    return {"entry_id": eid, "title": title, "body": body, "tags": list(tags),
            "ts": ts, "sensitivity": sensitivity}


ENTRIES = [
    entry("a", "ملاحظات الاجتماع", "قرارات الميزانية", tags=("work",), ts="2026-12-01"),
    entry("b", "بحث عميق", "نتائج البحث في الشبكة", tags=("search", "work"), ts="2026-12-05"),
    entry("c", "مفتاح خاص", "pin 1234", tags=("secret",), ts="2026-12-07", sensitivity="private"),
    entry("d", "قراءة كتاب", "ملخص الفصل الأول", tags=("study",), ts="2026-12-10"),
]


def test_query_validation(mod):
    assert mod.validate_query(mod.ArchiveQuery(text="x")) == []
    assert mod.validate_query(mod.ArchiveQuery(tags=(" ", "")))
    with pytest.raises(mod.ArchiveQueryError):
        mod.ArchiveQuery(limit=0)
    with pytest.raises(mod.ArchiveQueryError):
        mod.ArchiveQuery(offset=-1)


def test_search_filters_private_by_default(mod):
    result = mod.search_entries(ENTRIES, mod.ArchiveQuery(text=""))
    assert result.gated_count == 1
    assert all(e["sensitivity"] != "private" for e in result.entries)


def test_private_unlocked_with_explicit_gate(mod):
    result = mod.search_entries(ENTRIES, mod.ArchiveQuery(text="", include_private=True))
    assert result.gated_count == 0
    assert any(e["entry_id"] == "c" for e in result.entries)


def test_search_text_matches_title_and_body(mod):
    result = mod.search_entries(ENTRIES, mod.ArchiveQuery(text="الميزانية"))
    ids = [e["entry_id"] for e in result.entries]
    assert "a" in ids and "d" not in ids


def test_tag_filter_and_ranking(mod):
    result = mod.search_entries(ENTRIES, mod.ArchiveQuery(text="", tags=("work",)))
    ids = [e["entry_id"] for e in result.entries]
    assert set(ids) == {"a", "b"}
    ranked = mod.search_entries(ENTRIES, mod.ArchiveQuery(text="بحث", tags=("work",)))
    assert ranked.entries[0]["entry_id"] == "b"  # وسم مطابق + تطابق عنوان


def test_recency_breaks_ties(mod):
    result = mod.search_entries(ENTRIES, mod.ArchiveQuery(text="", tags=("work",)))
    assert result.entries[0]["entry_id"] == "b"  # أحدث


def test_pagination_window(mod):
    result = mod.search_entries(ENTRIES, mod.ArchiveQuery(text="", limit=2, offset=1))
    assert result.returned == 2
    assert len(result.entries) == 2


def test_result_counters_consistent(mod):
    result = mod.search_entries(ENTRIES, mod.ArchiveQuery(text=""))
    assert result.total_scanned == 4
    assert result.gated_count + result.returned <= result.total_scanned


def test_invalid_query_raises(mod):
    with pytest.raises(mod.ArchiveQueryError):
        mod.search_entries(ENTRIES, mod.ArchiveQuery(limit=0))


def test_non_mapping_entries_ignored(mod):
    result = mod.search_entries([entry("x"), "قيمة خاطئة", None],
                                mod.ArchiveQuery(text=""))
    assert result.returned == 1
    assert result.total_scanned == 3


def test_unknown_sensitivity_treated_internal(mod):
    weird = entry("w", "دخيل", "نص", sensitivity="سري جدا")
    result = mod.search_entries([weird], mod.ArchiveQuery(text="نص"))
    assert result.returned == 1


def test_privacy_report_counts(mod):
    report = mod.privacy_report(ENTRIES + [{"sensitivity": "دخيل"}, "تالف"])
    assert report["private"] == 1 and report["internal"] == 3
    assert report["public"] == 0 and report["unknown"] == 2


def test_result_entries_are_copies(mod):
    result = mod.search_entries(ENTRIES, mod.ArchiveQuery(text=""))
    result.entries[0]["title"] = "مُعَّدل"
    assert ENTRIES[0]["title"] == "ملاحظات الاجتماع"
