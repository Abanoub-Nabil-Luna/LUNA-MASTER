# -*- coding: utf-8 -*-
"""اختبارات مخزن العلامات المرجعية — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "veio_bookmark_store.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_bookmark_store", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture()
def store(mod):
    s = mod.BookmarkStore()
    s.add("كتاب-أ", 100, "فصل مهم")
    s.add("كتاب-أ", 50, "مقدمة")
    s.add("كتاب-ب", 7, "جدول الأرقام")
    return s


def test_ids_sequential(mod, store):
    assert store.for_document("كتاب-أ")[0]["id"] == 1  # الموضع 50 أولًا بالترتيب
    assert store.count() == 3


def test_for_document_sorted_by_position(mod, store):
    entries = store.for_document("كتاب-أ")
    assert [entry["position"] for entry in entries] == [50, 100]


def test_duplicate_position_rejected(mod, store):
    with pytest.raises(mod.BookmarkError) as exc:
        store.add("كتاب-أ", 100, "ملاحظة أخرى")
    assert "حدّثها" in str(exc.value)
    # نفس الموضع بمستند آخر مسموح
    store.add("كتاب-ج", 100)
    assert store.count() == 4


def test_note_truncation_with_ellipsis(mod):
    store = mod.BookmarkStore()
    bookmark = store.add("د", 0, "م" * 200)
    assert bookmark.note.endswith("…")
    assert len(bookmark.note) <= mod.MAX_NOTE_LENGTH + 1


def test_remove_and_positions_freed(mod, store):
    entries = store.for_document("كتاب-أ")
    target_id = entries[0]["id"]
    removed = store.remove(target_id)
    assert removed.doc_id == "كتاب-أ"
    assert store.count() == 2
    # الموضع تحرر — يمكن إضافة علامة جديدة هناك
    store.add("كتاب-أ", 50, "إعادة")
    assert store.count() == 3
    with pytest.raises(mod.BookmarkError):
        store.remove(999)


def test_search_notes_case_insensitive(mod, store):
    store.add("كتاب-د", 1, "المهام اليومية")
    results = store.search_notes("مهام")
    assert [entry["note"] for entry in results] == ["المهام اليومية"]
    with pytest.raises(mod.BookmarkError):
        store.search_notes("  ")


def test_add_validation(mod):
    store = mod.BookmarkStore()
    for bad_doc in ("", "   ", 42, None):
        with pytest.raises(mod.BookmarkError):
            store.add(bad_doc, 0)
    for bad_pos in (-1, "صفحة", True, 1.5, None):
        with pytest.raises(mod.BookmarkError):
            store.add("د", bad_pos)
    with pytest.raises(mod.BookmarkError):
        store.remove("ليس معرفًا")


def test_unknown_document_empty_list(mod, store):
    assert store.for_document("غير موجود") == []


def test_bookmark_dict_shape(mod, store):
    entry = store.for_document("كتاب-ب")[0]
    assert set(entry) == {"id", "doc_id", "position", "note"}
